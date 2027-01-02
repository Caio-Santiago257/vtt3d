// VTT 3D em primeira pessoa — servidor local do protótipo.
// Uso: node server.js   (porta padrão 3000; mude com a variável PORT)
'use strict';
const http = require('http');
const fs = require('fs');
const path = require('path');
const os = require('os');
const { WebSocketServer } = require('ws');
const QRCode = require('qrcode');

const PORT = Number(process.env.PORT) || 3000;
const PUBLIC = path.join(__dirname, 'public');
const DATA = path.join(__dirname, 'data');
const G = 2; // unidades de mundo por quadrado do grid
fs.mkdirSync(DATA, { recursive: true });

// ---------------------------------------------------------------- estado
let map = null;      // mapa normalizado (sem a imagem)
let ents = [];       // monstros e objetos colocados pelo mestre
let doors = [];      // true = fechada
let frozen = false;
let nextId = 1;
// ao trocar de mapa os números das peças recomeçam, mas nunca abaixo dos jogadores já conhecidos (senão dois teriam o mesmo número)
const primeiroId = () => { try { return 1 + Math.max(0, ...[...known.values()].map((p) => p.id)); } catch { return 1; } };
const players = new Map(); // ws -> jogador

const MAP_FILE = path.join(DATA, 'map.json');
const SCENE_FILE = path.join(DATA, 'scene.json');

function imageFile() {
  for (const ext of ['png', 'jpg', 'webp']) {
    const f = path.join(DATA, 'map-image.' + ext);
    if (fs.existsSync(f)) return f;
  }
  return null;
}

function saveScene() {
  try {
    fs.writeFileSync(MAP_FILE, JSON.stringify(map));
    fs.writeFileSync(SCENE_FILE, JSON.stringify({ ents, doors, nextId }));
  } catch (e) { console.error('Não consegui salvar a cena:', e.message); }
}
let saveTimer = null;
function saveSoon() { clearTimeout(saveTimer); saveTimer = setTimeout(saveScene, 800); }

// Centro de quadrado livre de paredes mais próximo do meio do mapa (em unidades de mundo).
function freeSpot(walls, w, h) {
  const dist = (px, py, s) => {
    const vx = s[2] - s[0], vy = s[3] - s[1];
    const t = Math.max(0, Math.min(1, ((px - s[0]) * vx + (py - s[1]) * vy) / (vx * vx + vy * vy || 1)));
    return Math.hypot(px - (s[0] + vx * t), py - (s[1] + vy * t));
  };
  let best = { x: w / 2, y: h / 2 }, bestScore = Infinity;
  for (let i = 0; i < Math.ceil(w); i++) for (let j = 0; j < Math.ceil(h); j++) {
    const x = i + 0.5, y = j + 0.5;
    if (walls.some((s) => dist(x, y, s) < 0.9)) continue; // 0.9 quadrado de folga
    const score = Math.hypot(x - w / 2, y - h / 2);
    if (score < bestScore) { bestScore = score; best = { x, y }; }
  }
  return { x: best.x * G, z: best.y * G };
}

// Converte um arquivo Universal VTT (.dd2vtt / .uvtt / .df2vtt) no formato interno.
function normalizeUVTT(j, name) {
  const res = j.resolution || {};
  const o = res.map_origin || { x: 0, y: 0 };
  const size = res.map_size || { x: 20, y: 20 };
  const num = (v) => (Number.isFinite(Number(v)) ? Number(v) : 0);
  const walls = [];
  const addPoly = (poly) => {
    if (!Array.isArray(poly)) return;
    for (let i = 0; i + 1 < poly.length; i++) {
      const a = poly[i], b = poly[i + 1];
      const w = [num(a.x) - o.x, num(a.y) - o.y, num(b.x) - o.x, num(b.y) - o.y];
      if (Math.hypot(w[2] - w[0], w[3] - w[1]) > 0.02) walls.push(w);
    }
  };
  (j.line_of_sight || []).forEach(addPoly);
  const doorList = [];
  for (const p of j.portals || []) {
    const b = p.bounds || [];
    if (b.length < 2) continue;
    doorList.push({
      x1: num(b[0].x) - o.x, y1: num(b[0].y) - o.y,
      x2: num(b[1].x) - o.x, y2: num(b[1].y) - o.y,
      closed: p.closed !== false,
    });
  }
  const lights = [];
  for (const l of j.lights || []) {
    if (!l.position) continue;
    let c = String(l.color || 'ffffcc88').replace('#', '');
    if (c.length === 8) c = c.slice(2); // AARRGGBB -> RRGGBB
    if (!/^[0-9a-fA-F]{6}$/.test(c)) c = 'ffcc88';
    lights.push({
      x: num(l.position.x) - o.x, y: num(l.position.y) - o.y,
      range: num(l.range) || 4, intensity: num(l.intensity) || 1, color: '#' + c,
    });
  }
  let image = null;
  if (typeof j.image === 'string' && j.image.length > 100) {
    image = Buffer.from(j.image.replace(/^data:[^,]*,/, ''), 'base64');
  }
  const w = Math.max(1, num(size.x)), h = Math.max(1, num(size.y));
  return {
    map: {
      version: Date.now(), name: name || 'mapa', w, h, walls, doors: doorList, lights,
      hasImage: !!image, floorMode: 'tiles',
      terrain: { biome: 'masmorra', cells: 'p'.repeat(Math.ceil(w) * Math.ceil(h)) },
      spawn: freeSpot(walls, w, h),
    },
    image,
  };
}

function setMap(norm) {
  for (const ext of ['png', 'jpg', 'webp']) fs.rmSync(path.join(DATA, 'map-image.' + ext), { force: true });
  if (norm.image) {
    const b = norm.image;
    const ext = b[0] === 0x89 ? 'png' : b[0] === 0xff ? 'jpg' : 'webp';
    fs.writeFileSync(path.join(DATA, 'map-image.' + ext), b);
  }
  map = norm.map;
  doors = map.doors.map((d) => d.closed);
}

function loadSample() {
  const j = JSON.parse(fs.readFileSync(path.join(__dirname, 'mapas', 'masmorra-exemplo.dd2vtt'), 'utf8'));
  setMap(normalizeUVTT(j, 'Masmorra de exemplo'));
  map.spawn = { x: 5 * G, z: 5 * G };
  const sample = JSON.parse(fs.readFileSync(path.join(__dirname, 'mapas', 'masmorra-exemplo.cena.json'), 'utf8'));
  nextId = primeiroId();
  ents = sample.map((e) => ({ id: nextId++, scale: 1, ry: 0, ...e }));
}

// ---------------------------------------------------------------- mapas salvos
const SAVES = path.join(__dirname, 'mapas-salvos');
fs.mkdirSync(SAVES, { recursive: true });
const saveName = (n) => String(n || '').replace(/[^\p{L}\p{N} _-]/gu, '').trim().slice(0, 60);
const saveFile = (n) => path.join(SAVES, saveName(n) + '.json');
function listSaves() {
  return fs.readdirSync(SAVES).filter((f) => f.endsWith('.json'))
    .map((f) => ({ name: f.slice(0, -5), when: fs.statSync(path.join(SAVES, f)).mtimeMs }))
    .sort((a, b) => b.when - a.when);
}
function writeSave(name) {
  const img = imageFile();
  const data = { formato: 'vtt3d-mapa', versao: 1, map: { ...map, name }, ents, doors, nextId,
    image: img ? { ext: path.extname(img).slice(1), base64: fs.readFileSync(img).toString('base64') } : null };
  fs.writeFileSync(saveFile(name), JSON.stringify(data));
  map.name = name;
}
function readSave(name) {
  const d = JSON.parse(fs.readFileSync(saveFile(name), 'utf8'));
  if (!d.map || !Array.isArray(d.map.walls)) throw new Error('arquivo de mapa inválido');
  for (const ext of ['png', 'jpg', 'webp']) fs.rmSync(path.join(DATA, 'map-image.' + ext), { force: true });
  if (d.image && d.image.base64) fs.writeFileSync(path.join(DATA, 'map-image.' + (d.image.ext || 'png')), Buffer.from(d.image.base64, 'base64'));
  map = d.map; map.version = Date.now();
  ents = d.ents || []; doors = d.doors || map.doors.map((x) => x.closed); nextId = d.nextId || ents.reduce((m, e) => Math.max(m, e.id), 0) + 1;
}
function blankMap(w, h, name) {
  for (const ext of ['png', 'jpg', 'webp']) fs.rmSync(path.join(DATA, 'map-image.' + ext), { force: true });
  map = { version: Date.now(), name: name || 'Mapa novo', w, h, walls: [], doors: [], lights: [], hasImage: false, floorMode: 'tiles',
    terrain: { biome: 'masmorra', cells: 'p'.repeat(w * h) }, spawn: { x: w * G / 2, z: h * G / 2 } };
  ents = []; doors = []; nextId = primeiroId();
}
function listProntos() {
  const dir = path.join(__dirname, 'mapas', 'prontos');
  if (!fs.existsSync(dir)) return [];
  return fs.readdirSync(dir).filter((f) => f.endsWith('.json')).map((f) => {
    try { const d = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')); return { id: f.slice(0, -5), nome: d.map.name, w: d.map.w, h: d.map.h }; } catch { return null; }
  }).filter(Boolean);
}
function loadPronto(file) {
  const d = JSON.parse(fs.readFileSync(file, 'utf8'));
  for (const ext of ['png', 'jpg', 'webp']) fs.rmSync(path.join(DATA, 'map-image.' + ext), { force: true });
  map = { ...d.map, version: Date.now() };
  nextId = primeiroId(); ents = (d.ents || []).map((e) => ({ id: nextId++, scale: 1, ry: 0, ...e }));
  doors = map.doors.map((x) => !!x.closed);
}
function mapChanged() { saveScene(); relocatePlayers(); resetCanhoes(); broadcast({ t: 'map', version: map.version, ents, doors }); }

// ---------------------------------------------------------------- pontos de vida do navio (v46)
// O navio é um alvo: a tartaruga-dragão (ou outro monstro) pode atacá-lo. O mestre lança o dano; os jogadores veem
// quanto o navio perdeu e, quando ele passa de um nível de avaria, um aviso — nunca o total nem o máximo.
const NAVIO_FILE = path.join(DATA, 'navio.json'), NAVIO_MAX = 300;
let navioPV = NAVIO_MAX;
try { navioPV = Math.max(0, Math.min(NAVIO_MAX, Number(JSON.parse(fs.readFileSync(NAVIO_FILE, 'utf8')).pv))); if (!Number.isFinite(navioPV)) navioPV = NAVIO_MAX; } catch { navioPV = NAVIO_MAX; }
const temNavio = () => map.cenario === 'navio';
const nivelNavio = (pv) => (pv <= 0 ? 4 : pv <= NAVIO_MAX * 0.25 ? 3 : pv <= NAVIO_MAX * 0.5 ? 2 : pv <= NAVIO_MAX * 0.75 ? 1 : 0);
function salvarNavio() { try { fs.writeFileSync(NAVIO_FILE, JSON.stringify({ pv: navioPV })); } catch (e) { console.error('navio.json:', e.message); } }
const sendNavioGM = () => broadcastGM({ t: 'navio_pv', pv: navioPV, max: NAVIO_MAX, nivel: nivelNavio(navioPV), ativo: temNavio() });
function danoNavio(dano, por) {
  dano = Math.round(Number(dano) || 0); if (!temNavio() || !dano) return;
  const antes = nivelNavio(navioPV);
  navioPV = Math.max(0, Math.min(NAVIO_MAX, navioPV - dano)); salvarNavio();
  const nivel = nivelNavio(navioPV);
  if (dano > 0) broadcast({ t: 'navio_dano', dano, nivel, novoNivel: nivel > antes, por: String(por || '').slice(0, 40) });
  else broadcast({ t: 'navio_reparo', cura: -dano, nivel });
  if (combat.active) addLog({ cid: 0, who: por || 'Mestre', slot: 'navio', id: dano > 0 ? 'navio_dano' : 'navio_reparo', nota: dano > 0 ? `o navio perde ${dano} PV (${navioPV}/${NAVIO_MAX})` : `o navio recupera ${-dano} PV (${navioPV}/${NAVIO_MAX})` });
  sendNavioGM();
}

// ---------------------------------------------------------------- canhões e passagens (mapas prontos como o navio)
// map.canhoes: { nome, op: [x, z] onde fica o artilheiro, boca: [x, y, z], ry (direção do tiro), arco (graus), alcance [normal, longo] (m) }
// Canhão do Guia do Mestre 2024: carregar (ação Usar Objeto), mirar (outra ação Usar Objeto), disparar (ação de ataque):
// +6 para acertar, alcance 180/720 m (600/2.400 pés), 44 (8d10) de dano contundente.
// map.passagens: { x, z, r, nome, custo (m, em combate), para: { x, z, ry } } — escadas e escotilhas entre os conveses.
let canhoes = [];
function resetCanhoes() { canhoes = (map.canhoes || []).map(() => ({ carregado: false, mira: null, por: '' })); broadcast({ t: 'canhoes', list: canhoes }); }
const sendCanhoes = () => broadcast({ t: 'canhoes', list: canhoes });
// quem está agindo: o jogador, ou o monstro que o mestre controla pela visão dele
function atorDe(ws, m) {
  const me = players.get(ws);
  if (me) return { x: me.x, z: me.z, fy: me.fy, nome: me.name, it: inCombat(me) ? itemOfPlayer(me) : null, player: me };
  if (ws.role === 'gm' && m.id) {
    const e = ents.find((q) => q.id === Number(m.id) && q.kind === 'monster'); if (!e) return null;
    const it = itemOfEnt(e.id);
    return { x: e.x, z: e.z, fy: e.fy, nome: it ? it.name : e.model, it, ent: e };
  }
  return null;
}
function usaAcao(a, deny, rotulo) {
  if (!a.it || !combat.active) return true;
  if (curItem() !== a.it) { deny('Em combate, só no seu turno.'); return false; }
  if (combat.gap && !combat.lend) { deny('Espere: o mestre está decidindo uma ação lendária.'); return false; }
  if (combat.cur.action) { deny(`${rotulo} gasta a sua ação, e ela já foi usada neste turno.`); return false; }
  combat.cur.action = true; return true;
}
function canhaoMsg(ws, m) {
  const deny = (msg) => send(ws, { t: 'deny', msg });
  const i = m.i | 0, c = (map.canhoes || [])[i], st = canhoes[i];
  if (!c || !st) return;
  if (ws.role === 'comp') return deny('A Luna não sabe usar canhões.');
  const a = atorDe(ws, m); if (!a) return;
  if (a.player && frozen) return deny('O mestre congelou a mesa.');
  if (Math.hypot(a.x - c.op[0], a.z - c.op[1]) > 3.4 || (c.y !== undefined && a.fy !== undefined && Math.abs(a.fy - c.y) > 1.6)) return deny('Chegue perto do canhão para usá-lo.');
  const fmt = (v) => fmtM(Math.round(v));
  if (m.op === 'carregar') {
    if (st.carregado) return deny('O canhão já está carregado.');
    if (!usaAcao(a, deny, 'Carregar o canhão')) return;
    st.carregado = true; st.mira = null; st.por = a.nome;
    logCanhao(a, 'utilize', 'Canhão: carregar', '', 'pólvora, bucha e bala');
  } else if (m.op === 'mirar') {
    if (!st.carregado) return deny('Carregue o canhão antes de mirar.');
    const x = Number(m.x), z = Number(m.z);
    if (!Number.isFinite(x) || !Number.isFinite(z)) return;
    const dx = x - c.boca[0], dz = z - c.boca[2], d = Math.hypot(dx, dz) / M2U;
    let da = Math.atan2(dx, dz) - c.ry; da = Math.atan2(Math.sin(da), Math.cos(da));
    if (d < 3) return deny('Perto demais para o canhão.');
    if (d > c.alcance[1] + 1) return deny(`Longe demais: o alcance máximo é ${c.alcance[1]} m.`);
    if (Math.abs(da) > (c.arco + 1) * Math.PI / 180) return deny('Fora do arco da portinhola: o canhão não vira tanto.');
    if (!usaAcao(a, deny, 'Mirar o canhão')) return;
    st.mira = { x, z }; st.por = a.nome;
    logCanhao(a, 'utilize', 'Canhão: mirar', '', `a ${fmt(d)}${d > c.alcance[0] ? ' (alcance longo)' : ''}`);
  } else if (m.op === 'disparar') {
    if (!st.carregado) return deny('O canhão não está carregado.');
    if (!st.mira) return deny('Mire antes de disparar.');
    if (a.it && combat.active && curItem() === a.it && combat.cur.action) return deny('Disparar gasta a sua ação, e ela já foi usada neste turno.');
    if (!usaAcao(a, deny, 'Disparar')) return;
    const { x, z } = st.mira, d = Math.hypot(x - c.boca[0], z - c.boca[2]) / M2U, longo = d > c.alcance[0];
    // quem está no ponto de impacto (até 1,5 m)
    let alvo = null, best = 2.4;
    for (const e of ents) if (e.kind === 'monster') { const q = Math.hypot(e.x - x, e.z - z); if (q < best) { best = q; alvo = e; } }
    for (const p of known.values()) { const q = Math.hypot(p.x - x, p.z - z); if (q < best) { best = q; alvo = p; } }
    const nomeAlvo = alvo ? (alvo.name || (combat.list.find((q) => q.kind === 'monster' && q.ref === alvo.id) || {}).name || alvo.model || '') : '';
    const nota = `+${c.bonus} para acertar${longo ? ' com desvantagem (alcance longo)' : ''} · ${c.media} (${c.dano}) ${c.tipo} · a ${fmt(d)}`;
    broadcast({ t: 'cfx', fx: 'canhao', i, de: c.boca, para: [x, alvo ? (alvo.y || 0) : 0, z], alvo: nomeAlvo, quem: a.nome, nota, longo });
    logCanhao(a, 'attack', 'Bala de canhão', nomeAlvo, nota);
    st.carregado = false; st.mira = null; st.por = a.nome;
  } else return;
  sendCanhoes(); if (a.it && combat.active) sendCombat();
}
function logCanhao(a, id, spell, target, nota) {
  if (!a.it || !combat.active) return;
  const entry = { cid: a.it.cid, who: a.it.name, slot: 'action', id, target: target || '', tcid: 0, spell, nota };
  addLog(entry); broadcast({ t: 'clog', ...entry });
}
function passagemMsg(ws, m) {
  const deny = (msg) => send(ws, { t: 'deny', msg });
  const p = (map.passagens || [])[m.i | 0]; if (!p) return;
  if (ws.role === 'comp') return deny('A Luna desce e sobe pelas escadas com você: use as escadas pela visão dela andando até lá.');
  const a = atorDe(ws, m); if (!a) return;
  if (a.player && frozen) return deny('O mestre congelou a mesa.');
  if (Math.hypot(a.x - p.x, a.z - p.z) > p.r + 0.9) return deny('Chegue mais perto da escada.');
  if (a.it && combat.active) {
    if (curItem() !== a.it) return deny('Em combate, só no seu turno.');
    if (combat.gap && !combat.lend) return deny('Espere: o mestre está decidindo uma ação lendária.');
    const c = combat.cur, lim = budget(false);
    if (c.used + p.custo > lim + 0.05) return deny(`Falta deslocamento: a escada custa ${fmtM(p.custo)} e restam ${fmtM(Math.max(0, lim - c.used))}.`);
    c.gasto = (c.gasto || 0) + c.used + p.custo; c.used = 0; c.sx = p.para.x; c.sz = p.para.z; c.sy = 0;
  }
  const q = p.para;
  if (a.player) {
    a.player.x = q.x; a.player.z = q.z; a.player.y = 0; a.player.mv = 0;
    for (const c of socketsOf(a.player)) send(c, { t: 'teleport', x: q.x, z: q.z, y: 0, ry: q.ry });
    refreshNear();
  } else if (a.ent) {
    a.ent.x = q.x; a.ent.z = q.z; a.ent.y = 0; a.ent.mv = 0;
    broadcast({ t: 'ent', ent: a.ent }); saveSoon();
    send(ws, { t: 'pteleport', id: a.ent.id, x: q.x, z: q.z, y: 0, ry: q.ry });
  }
  if (a.it && combat.active) sendCombat();
}

function boot() {
  try {
    if (fs.existsSync(MAP_FILE) && fs.existsSync(SCENE_FILE)) {
      map = JSON.parse(fs.readFileSync(MAP_FILE, 'utf8'));
      const s = JSON.parse(fs.readFileSync(SCENE_FILE, 'utf8'));
      if (!map.terrain) map.terrain = { biome: 'masmorra', cells: 'p'.repeat(Math.ceil(map.w) * Math.ceil(map.h)) };
      ents = s.ents || []; doors = s.doors || map.doors.map((d) => d.closed); nextId = s.nextId || 1;
      return;
    }
  } catch (e) { console.error('Cena salva ilegível, carregando o exemplo:', e.message); }
  loadSample();
  saveScene();
}
boot();
canhoes = (map.canhoes || []).map(() => ({ carregado: false, mira: null, por: '' }));

// ---------------------------------------------------------------- rede local
function lanAddresses() {
  const out = [];
  for (const list of Object.values(os.networkInterfaces())) {
    for (const i of list || []) if (i.family === 'IPv4' && !i.internal) out.push(i.address);
  }
  // redes domésticas primeiro
  out.sort((a, b) => Number(b.startsWith('192.168.')) - Number(a.startsWith('192.168.')));
  return out;
}
const playerUrl = (ip) => `http://${ip}:${PORT}/`;

// ---------------------------------------------------------------- mesa: o que os jogadores veem
// modo 'mundo' (mapa de Faerûn), 'cena' (mapa 3D de batalha) ou 'imagem' (teatro da mente: uma imagem que o mestre mostra).
// Rotas de viagem desenhadas no mapa do mundo ficam salvas junto, em data/mesa.json. Imagens enviadas ficam em data/imagens/.
const IMG_DIR = path.join(DATA, 'imagens');
fs.mkdirSync(IMG_DIR, { recursive: true });
const MESA_FILE = path.join(DATA, 'mesa.json');
let mesa = { modo: 'mundo', imagem: null, legenda: '', hora: 'manha' };
let rotas = [], nextRota = 1;
try {
  const j = JSON.parse(fs.readFileSync(MESA_FILE, 'utf8'));
  if (['mundo', 'cena', 'imagem'].includes(j.modo)) mesa.modo = j.modo;
  if (['manha', 'tarde', 'noite'].includes(j.hora)) mesa.hora = j.hora;
  if (j.imagem && fs.existsSync(path.join(IMG_DIR, path.basename(j.imagem)))) { mesa.imagem = j.imagem; mesa.legenda = String(j.legenda || ''); }
  else if (mesa.modo === 'imagem') mesa.modo = 'mundo';
  rotas = Array.isArray(j.rotas) ? j.rotas : [];
  nextRota = rotas.reduce((m, r) => Math.max(m, r.id + 1), 1);
} catch {}
function saveMesa() {
  try { fs.writeFileSync(MESA_FILE, JSON.stringify({ ...mesa, rotas })); } catch (e) { console.error('Não consegui salvar a mesa:', e.message); }
}
const IMG_EXT = { 'image/png': '.png', 'image/jpeg': '.jpg', 'image/webp': '.webp', 'image/gif': '.gif' };
function listImagens() {
  return fs.readdirSync(IMG_DIR).filter((f) => /\.(png|jpe?g|webp|gif)$/i.test(f))
    .map((f) => ({ f, t: fs.statSync(path.join(IMG_DIR, f)).mtimeMs }))
    .sort((a, b) => b.t - a.t).map(({ f }) => ({ url: '/imagens/' + f, nome: f.replace(/^[a-z0-9]+-/, '').replace(/\.[a-z]+$/i, '').replace(/_/g, ' ') }));
}
const ptList = (v, n) => (Array.isArray(v) ? v.slice(0, n).map((q) => [num(q && q[0], -1e5, 1e5), num(q && q[1], -1e5, 1e5)]) : []);

// ---------------------------------------------------------------- HTTP
const TYPES = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.json': 'application/json', '.webmanifest': 'application/manifest+json', '.glb': 'model/gltf-binary', '.png': 'image/png', '.jpg': 'image/jpeg',
  '.webp': 'image/webp', '.svg': 'image/svg+xml', '.txt': 'text/plain; charset=utf-8', '.gif': 'image/gif', '.jpeg': 'image/jpeg',
  '.mp4': 'video/mp4', '.wasm': 'application/wasm',
};

// Assets ficam guardados no navegador, mas ele confere a cada carga se o arquivo mudou (resposta 304 se não mudou).
// Antes era max-age de 1 dia, e um modelo atualizado com o mesmo nome só aparecia no dia seguinte.
function sendFile(res, file, cache, req) {
  fs.stat(file, (err, st) => {
    if (err || !st.isFile()) { res.writeHead(404); res.end('Não encontrado'); return; }
    const etag = `"${st.size.toString(36)}-${Math.floor(st.mtimeMs).toString(36)}"`;
    if (cache && req && req.headers['if-none-match'] === etag) { res.writeHead(304, { ETag: etag }); res.end(); return; }
    // vídeo (cinemáticas): o Safari do iPhone só toca com pedidos por partes (Range → 206)
    const rg = req && req.headers.range && /^bytes=(\d*)-(\d*)$/.exec(req.headers.range);
    if (rg && (rg[1] || rg[2])) {
      let a = rg[1] ? Number(rg[1]) : Math.max(0, st.size - Number(rg[2])), b = rg[1] && rg[2] ? Math.min(Number(rg[2]), st.size - 1) : st.size - 1;
      if (a >= st.size || a > b) { res.writeHead(416, { 'Content-Range': `bytes */${st.size}` }); res.end(); return; }
      res.writeHead(206, { 'Content-Type': TYPES[path.extname(file).toLowerCase()] || 'application/octet-stream', 'Content-Length': b - a + 1,
        'Content-Range': `bytes ${a}-${b}/${st.size}`, 'Accept-Ranges': 'bytes', 'Cache-Control': 'no-cache', ...(cache ? { ETag: etag } : {}) });
      fs.createReadStream(file, { start: a, end: b }).pipe(res); return;
    }
    res.writeHead(200, {
      'Accept-Ranges': 'bytes',
      'Content-Type': TYPES[path.extname(file).toLowerCase()] || 'application/octet-stream',
      'Content-Length': st.size,
      'Cache-Control': 'no-cache',
      ...(cache ? { ETag: etag } : {}),
    });
    fs.createReadStream(file).pipe(res);
  });
}
function sendJSON(res, obj, code = 200) {
  const s = JSON.stringify(obj);
  res.writeHead(code, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' });
  res.end(s);
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x');
  const p = decodeURIComponent(url.pathname);
  try {
    if (p === '/api/map' && req.method === 'GET') return sendJSON(res, map);
    if (p === '/api/map-image') {
      const f = imageFile();
      if (!f) { res.writeHead(404); return res.end(); }
      return sendFile(res, f, false);
    }
    if (p === '/api/info') {
      const ips = lanAddresses();
      return sendJSON(res, { urls: ips.map(playerUrl), port: PORT });
    }
    if (p === '/qr.svg') {
      const ips = lanAddresses();
      const target = url.searchParams.get('u') || (ips[0] ? playerUrl(ips[0]) : `http://localhost:${PORT}/`);
      const svg = await QRCode.toString(target, { type: 'svg', margin: 1 });
      res.writeHead(200, { 'Content-Type': 'image/svg+xml', 'Cache-Control': 'no-store' });
      return res.end(svg);
    }
    if (p === '/api/map' && req.method === 'POST') {
      const chunks = []; let total = 0;
      for await (const c of req) {
        total += c.length;
        if (total > 400 * 1024 * 1024) return sendJSON(res, { error: 'Arquivo grande demais (limite de 400 MB).' }, 413);
        chunks.push(c);
      }
      let j;
      try { j = JSON.parse(Buffer.concat(chunks).toString('utf8')); }
      catch { return sendJSON(res, { error: 'O arquivo não é um Universal VTT válido (esperava JSON).' }, 400); }
      if (!j.resolution || !Array.isArray(j.line_of_sight)) {
        return sendJSON(res, { error: 'Não encontrei os dados de grid e paredes. Exporte como Universal VTT (.dd2vtt).' }, 400);
      }
      const norm = normalizeUVTT(j, url.searchParams.get('name') || 'mapa importado');
      setMap(norm);
      ents = []; nextId = primeiroId();
      saveScene();
      relocatePlayers();
      broadcast({ t: 'map', version: map.version, ents, doors });
      return sendJSON(res, { ok: true, walls: map.walls.length, doors: map.doors.length, lights: map.lights.length, hasImage: map.hasImage });
    }
    if (p === '/api/saves' && req.method === 'GET') return sendJSON(res, { saves: listSaves(), current: map.name });
    if (p === '/api/saves' && req.method === 'POST') {
      const name = saveName(url.searchParams.get('name'));
      if (!name) return sendJSON(res, { error: 'Dê um nome ao mapa.' }, 400);
      writeSave(name); saveScene();
      return sendJSON(res, { ok: true, name });
    }
    if (p === '/api/saves/load' && req.method === 'POST') {
      const name = saveName(url.searchParams.get('name'));
      if (!name || !fs.existsSync(saveFile(name))) return sendJSON(res, { error: 'Mapa salvo não encontrado.' }, 404);
      readSave(name); mapChanged();
      return sendJSON(res, { ok: true, name });
    }
    if (p === '/api/saves' && req.method === 'DELETE') {
      const name = saveName(url.searchParams.get('name'));
      if (name) fs.rmSync(saveFile(name), { force: true });
      return sendJSON(res, { ok: true });
    }
    if (p === '/api/blank' && req.method === 'POST') {
      const w = Math.max(4, Math.min(80, parseInt(url.searchParams.get('w'), 10) || 30));
      const h = Math.max(4, Math.min(80, parseInt(url.searchParams.get('h'), 10) || 20));
      blankMap(w, h, saveName(url.searchParams.get('name')));
      mapChanged();
      return sendJSON(res, { ok: true });
    }
    // mapas prontos (mapas/prontos/*.json): cenário com relevo, já com monstros posicionados
    if (p === '/api/prontos' && req.method === 'GET') return sendJSON(res, { prontos: listProntos() });
    if (p === '/api/pronto' && req.method === 'POST') {
      const id = String(url.searchParams.get('id') || '').replace(/[^a-z0-9-]/g, '');
      const file = path.join(__dirname, 'mapas', 'prontos', id + '.json');
      if (!id || !fs.existsSync(file)) return sendJSON(res, { error: 'Mapa pronto não encontrado.' }, 404);
      loadPronto(file); mapChanged();
      if (id === 'navio') { navioPV = NAVIO_MAX; salvarNavio(); } sendNavioGM();
      // mapas pensados para uma hora do dia (o Poço da Lua é à noite) já abrem nela; o mestre pode trocar depois
      if (['manha', 'tarde', 'noite'].includes(map.hora) && mesa.hora !== map.hora) { mesa.hora = map.hora; saveMesa(); broadcast({ t: 'mesa', ...mesa }); }
      return sendJSON(res, { ok: true, name: map.name });
    }
    if (p === '/api/sample' && req.method === 'POST') {
      loadSample(); saveScene(); relocatePlayers();
      broadcast({ t: 'map', version: map.version, ents, doors });
      return sendJSON(res, { ok: true });
    }
    // imagens do teatro da mente
    if (p === '/api/imagens' && req.method === 'GET') return sendJSON(res, { imagens: listImagens() });
    if (p === '/api/imagens' && req.method === 'POST') {
      const ext = IMG_EXT[String(req.headers['content-type'] || '').split(';')[0].trim()];
      if (!ext) return sendJSON(res, { error: 'Envie uma imagem PNG, JPG, WEBP ou GIF.' }, 400);
      const chunks = []; let total = 0;
      for await (const c of req) {
        total += c.length;
        if (total > 40 * 1024 * 1024) return sendJSON(res, { error: 'Imagem grande demais (limite de 40 MB).' }, 413);
        chunks.push(c);
      }
      const nome = String(url.searchParams.get('nome') || 'imagem').normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/\.[a-z0-9]+$/i, '').replace(/[^A-Za-z0-9 _-]/g, '').trim().replace(/ +/g, '_').slice(0, 50) || 'imagem';
      const f = Date.now().toString(36) + '-' + nome + ext;
      fs.writeFileSync(path.join(IMG_DIR, f), Buffer.concat(chunks));
      broadcastGM({ t: 'imagens', list: listImagens() });
      return sendJSON(res, { ok: true, url: '/imagens/' + f });
    }
    if (p === '/api/imagens' && req.method === 'DELETE') {
      const f = path.basename(String(url.searchParams.get('f') || ''));
      if (f) fs.rmSync(path.join(IMG_DIR, f), { force: true });
      if (mesa.imagem === '/imagens/' + f) { mesa = { modo: 'mundo', imagem: null, legenda: '', hora: mesa.hora }; saveMesa(); broadcast({ t: 'mesa', ...mesa }); }
      broadcastGM({ t: 'imagens', list: listImagens() });
      return sendJSON(res, { ok: true });
    }
    if (p.startsWith('/imagens/')) return sendFile(res, path.join(IMG_DIR, path.basename(p)), true, req);
    // arquivos estáticos
    let rel = p === '/' ? '/jogador.html' : p === '/mestre' ? '/mestre.html' : p === '/galeria' ? '/galeria.html' : p;
    const file = path.normalize(path.join(PUBLIC, rel));
    if (!file.startsWith(PUBLIC + path.sep)) { res.writeHead(403); return res.end(); }
    return sendFile(res, file, rel.startsWith('/assets/') || rel.startsWith('/vendor/'), req);
  } catch (e) {
    console.error(e);
    if (!res.headersSent) sendJSON(res, { error: 'Erro interno: ' + e.message }, 500);
  }
});

// ---------------------------------------------------------------- WebSocket
const wss = new WebSocketServer({ server });
function send(ws, msg) { if (ws.readyState === 1) ws.send(JSON.stringify(msg)); }
function broadcast(msg, except) {
  const s = JSON.stringify(msg);
  for (const c of wss.clients) if (c !== except && c.readyState === 1) c.send(s);
}
function broadcastGM(msg) {
  const s = JSON.stringify(msg);
  for (const c of wss.clients) if (c.role === 'gm' && c.readyState === 1) c.send(s);
}
const clamp = (v, a, b) => Math.min(b, Math.max(a, Number(v) || 0));

// ---- jogadores com identidade fixa: o celular que bloqueia a tela volta como o mesmo personagem
const known = new Map(); // token -> registro do jogador
const online = (rec) => [...players.values()].includes(rec);
// ---- áreas de magia: o jogador posiciona e confirma; todos veem; somem sozinhas depois de AOE_MS (o mestre pode fixar ou apagar)
const AOE_FORMAS = new Set(['esfera', 'cilindro', 'cubo', 'cone', 'linha', 'emanacao']);
const AOE_MS = Number(process.env.AOE_MS) || 15000;
let aoes = [], nextAoe = 1;
const num = (v, lo, hi, d = 0) => { const n = Number(v); return Number.isFinite(n) ? Math.max(lo, Math.min(hi, n)) : d; };

// ---------------------------------------------------------------- fichas dos personagens
// Uma ficha por herói (Guy, Kaira, Ghult'ok), salva em fichas/<herói>.json na pasta do projeto.
// Quem joga com o herói edita; todos recebem as fichas (o mestre vê na aba Fichas).
const FICHAS_DIR = path.join(__dirname, 'fichas');
fs.mkdirSync(FICHAS_DIR, { recursive: true });
const FICHA_HEROIS = new Set(['Guy', 'Kaira', 'Ghultok', 'Luna']);   // Luna: a mascote do grupo (ficha de criatura)
const fichas = {};
for (const h of FICHA_HEROIS) {
  try { fichas[h] = JSON.parse(fs.readFileSync(path.join(FICHAS_DIR, h + '.json'), 'utf8')); } catch {}
}
const strList = (v, n, len = 40) => (Array.isArray(v) ? v.slice(0, n).map((x) => String(x).slice(0, len)) : []);
// ficha da Luna: os números fixos ficam no cliente (public/js/luna.js); aqui só o que muda na mesa
const LUNA = { pvMax: 51, nivel: 7, usos: { instinto: 2, latido: 1 } };
const profDe = (nivel) => 2 + Math.floor((nivel - 1) / 4);   // bônus de proficiência pelo nível (D&D 2024)
function normLuna(f) {
  f = f && typeof f === 'object' ? f : {};
  return {
    hero: 'Luna', pvMax: Math.round(num(f.pvMax, 1, 999, LUNA.pvMax)), pv: Math.round(num(f.pv, -999, 999, LUNA.pvMax)), pvTemp: Math.round(num(f.pvTemp, 0, 999, 0)),
    usos: { instinto: Math.round(num(f.usos && f.usos.instinto, 0, LUNA.usos.instinto, LUNA.usos.instinto)), latido: Math.round(num(f.usos && f.usos.latido, 0, LUNA.usos.latido, LUNA.usos.latido)) },
    notas: String(f.notas || '').slice(0, 4000), salvoEm: Date.now(),
  };
}
function normFicha(hero, f) {
  if (hero === 'Luna') return normLuna(f);
  f = f && typeof f === 'object' ? f : {};
  const atr = {};
  for (const k of ['for', 'des', 'con', 'int', 'sab', 'car']) atr[k] = Math.round(num(f.atr && f.atr[k], 1, 30, 10));
  const usos = {};
  for (const k of ['canalizar', 'furias', 'pontos', 'inata', 'intervencao']) usos[k] = Math.round(num(f.usos && f.usos[k], 0, 99, 0));
  return {
    hero, nivel: Math.round(num(f.nivel, 1, 20, 1)), atr,
    sub: String(f.sub || '').slice(0, 20), ordem: f.ordem === 'taumaturgo' ? 'taumaturgo' : 'protetor',
    pericias: strList(f.pericias, 18, 20), salvExtra: strList(f.salvExtra, 6, 4),
    pvMax: Math.round(num(f.pvMax, 0, 999, 0)), pv: Math.round(num(f.pv, -999, 999, 0)), pvTemp: Math.round(num(f.pvTemp, 0, 999, 0)),
    ca: Math.round(num(f.ca, 0, 40, 10)), deslocamento: num(f.deslocamento, 0, 60, 9),
    truques: strList(f.truques, 12), preparadas: strList(f.preparadas, 40),
    slotsUsados: Array.from({ length: 9 }, (_, i) => Math.round(num(f.slotsUsados && f.slotsUsados[i], 0, 9, 0))),
    usos, notas: String(f.notas || '').slice(0, 4000), salvoEm: Date.now(),
    visaoEscuro: num(f.visaoEscuro, 0, 60, hero === 'Kaira' ? 18 : hero === 'Ghultok' ? 36 : 0),
    itens: { tochas: Math.round(num(f.itens && f.itens.tochas, 0, 99, 5)), velas: Math.round(num(f.itens && f.itens.velas, 0, 99, 2)),
      oleo: Math.round(num(f.itens && f.itens.oleo, 0, 99, 2)), lanterna: !!(f.itens && f.itens.lanterna) },
  };
}
let fichaTimer = {};
function saveFicha(hero) {
  clearTimeout(fichaTimer[hero]);
  fichaTimer[hero] = setTimeout(() => {
    const file = path.join(FICHAS_DIR, hero + '.json'), tmp = file + '.tmp';
    try { fs.writeFileSync(tmp, JSON.stringify(fichas[hero], null, 2)); fs.renameSync(tmp, file); }
    catch (e) { console.error('Não consegui salvar a ficha de ' + hero + ':', e.message); }
  }, 300);
}
// ---- fôlego debaixo d'água (D&D 2024, Asfixia): prende a respiração por 1 + modificador de Constituição minutos
// (mínimo 30 s). Sem fôlego, ganha 1 nível de Exaustão no fim de cada turno dele (fora de combate: a cada 6 s);
// quando volta a respirar, perde os níveis que ganhou assim. Regra da mesa: cada vez que toma dano debaixo d'água
// perde FOLEGO_DANO segundos de fôlego (padrão 6 s = 1 rodada). Em combate o fôlego anda 6 s no fim de cada turno
// do herói; fora de combate, 1 s por segundo. Quem está debaixo d'água é o cliente que diz (cabeça abaixo da onda).
const FOLEGO_DANO = Number(process.env.FOLEGO_DANO) || 6;
const folego = {};   // por herói: { max, resta, exaust, sub, semAr }
const conMod = (hero) => { const f = fichas[hero]; return f && f.atr ? Math.floor((f.atr.con - 10) / 2) : 0; };
const folegoMax = (hero) => Math.max(30, 60 * (1 + conMod(hero)));
const fmtSeg = (s) => (s >= 60 ? `${Math.floor(s / 60)} min${s % 60 ? ' ' + Math.round(s % 60) + ' s' : ''}` : `${Math.max(0, Math.round(s))} s`);
function folegoDe(hero) {
  if (!hero || !FICHA_HEROIS.has(hero) || hero === 'Luna') return null;
  return folego[hero] || (folego[hero] = { max: folegoMax(hero), resta: folegoMax(hero), exaust: 0, sub: false, semAr: 0 });
}
function exaustaoDe(it) {
  if (!it || it.kind !== 'player') return 0;
  const p = playerById(it.ref), F = p && folego[p.hero]; return F ? F.exaust : 0;
}
const sendFolego = () => broadcast({ t: 'folego', f: folego });
function avisoFolego(hero, msg, nivel = 'info') {
  broadcast({ t: 'folego_aviso', hero, msg, nivel });
  if (combat.active) { const p = [...known.values()].find((x) => x.hero === hero); const it = p && itemOfPlayer(p); if (it) { const entry = { cid: it.cid, who: it.name, slot: 'free', id: 'folego', target: '', tcid: 0, nota: msg }; addLog(entry); broadcast({ t: 'clog', ...entry }); } }
}
function folegoMove(p, sub) {
  const F = folegoDe(p && p.hero); if (!F) return;
  if (sub && !F.sub) {
    F.sub = true; F.max = folegoMax(p.hero); if (F.resta > F.max) F.resta = F.max;
    avisoFolego(p.hero, `mergulhou: prende a respiração (${fmtSeg(F.resta)} de fôlego)`);
    sendFolego();
  } else if (!sub && F.sub) {
    const tinha = F.exaust;
    F.sub = false; F.max = folegoMax(p.hero); F.resta = F.max; F.exaust = 0; F.semAr = 0;
    avisoFolego(p.hero, tinha ? `voltou à tona e respira de novo (perde ${tinha} ${tinha > 1 ? 'níveis' : 'nível'} de Exaustão da asfixia)` : 'voltou à tona e respira de novo');
    sendFolego();
  }
}
function perderFolego(hero, F, seg, motivo) {
  const antes = F.resta;
  F.resta = Math.max(0, F.resta - seg);
  if (antes > 0 && F.resta <= 0) avisoFolego(hero, `ficou sem fôlego${motivo ? ' (' + motivo + ')' : ''}: ganha 1 nível de Exaustão no fim de cada turno até respirar`, 'perigo');
  else if (antes > 12 && F.resta <= 12 && F.resta > 0) avisoFolego(hero, `quase sem fôlego: ${fmtSeg(F.resta)}`, 'alerta');
}
function ganharExaustao(hero, F) {
  if (F.exaust >= 6) return;
  F.exaust++;
  avisoFolego(hero, F.exaust >= 6 ? 'Exaustão 6: morre afogado' : `asfixia: Exaustão ${F.exaust} (−${2 * F.exaust} nos testes de d20, −${(1.5 * F.exaust).toLocaleString('pt-BR')} m de deslocamento)`, 'perigo');
}
// dano debaixo d'água (a ficha perdeu PV): o susto e o golpe tiram fôlego
function folegoDano(hero, dano) {
  const F = folego[hero]; if (!F || !F.sub || dano <= 0) return;
  perderFolego(hero, F, FOLEGO_DANO, `tomou ${dano} de dano`);
  avisoFolego(hero, `tomou dano debaixo d'água: −${FOLEGO_DANO} s de fôlego (resta ${fmtSeg(F.resta)})`, 'alerta');
  sendFolego();
}
// fim do turno de um herói em combate: passa uma rodada (6 s)
function folegoFimDoTurno(it) {
  if (!it || it.kind !== 'player') return;
  const p = playerById(it.ref), F = p && folego[p.hero]; if (!F || !F.sub) return;
  perderFolego(p.hero, F, 6);
  if (F.resta <= 0) ganharExaustao(p.hero, F);
  sendFolego();
}
// fora de combate (ou herói fora da ordem de combate): o relógio anda de verdade
setInterval(() => {
  let mudou = false;
  for (const hero of Object.keys(folego)) {
    const F = folego[hero]; if (!F.sub) continue;
    // um herói por vez (mesmo que haja registros antigos do mesmo herói); quem caiu da conexão fica parado
    const ps = [...known.values()].filter((p) => p.hero === hero);
    if (!ps.some((p) => online(p)) || ps.some((p) => inCombat(p))) continue;
    if (F.resta > 0) { perderFolego(hero, F, 1); mudou = true; }
    else { F.semAr++; mudou = true; if (F.semAr % 6 === 0) ganharExaustao(hero, F); }
  }
  if (mudou) sendFolego();
}, 1000);
const sendAoes = () => { broadcast({ t: 'aoes', list: aoes }); fimDasMagias(); };
// QA 1: a magia que dura acaba nas telas quando a área some (antes só quem entrava depois deixava de ver) ou quando
// passa o tempo dela (Fúria: 10 minutos; uma Fúria nova do mesmo bárbaro troca a anterior)
const DURA_SEM_AREA = { Rage: 600, 'Spiritual Weapon': 60 };   // QA 2: a Arma Espiritual (1 minuto) também chega para quem entra no meio
function fimDasMagias() {
  if (typeof magiasVivas === 'undefined') return;
  const agora = Date.now();
  const fica = magiasVivas.filter((g) => (g.area ? aoes.some((a) => a.id === g.area.id) : agora < g.ate));
  for (const g of magiasVivas) if (!fica.includes(g)) broadcast({ t: 'magia_fim', id: g.id });
  magiasVivas = fica;
}
setInterval(fimDasMagias, 5000);

// ---------------------------------------------------------------- magia_fx (fase 1 das magias animadas)
// Uma conjuração = uma mensagem para todas as telas, montada só com o que o servidor já aceitou (act e aoe).
// O cliente manda junto do act e do aoe um id de conjuração (conj) e o "en" da magia; o servidor confere se a magia
// é do personagem, espera ~90 ms para juntar as duas partes e manda magia_fx com origem, alvos, área, tipo, semente e
// instante. O efeito nunca decide regra: se a tela não tiver o efeito, a magia vale do mesmo jeito.
const MAGIAS_DE = (() => {
  const de = {};
  try {
    const area = fs.readFileSync(path.join(__dirname, 'public', 'js', 'area.js'), 'utf8');
    const i = area.indexOf('GRIMORIO_FEITICEIRO = ['), j = area.indexOf('\n];', i);
    de.Kaira = new Set([...area.slice(i, j).matchAll(/F\(\d+, '[^']*', (?:'([^']*)'|"([^"]*)")/g)].map((x) => x[1] || x[2]));
    const dd = fs.readFileSync(path.join(__dirname, 'public', 'js', 'dnd-dados.js'), 'utf8');
    de.Guy = new Set(JSON.parse(dd.match(/MAGIAS_CLERIGO = (\[.*?\]);\n/s)[1]).map((x) => x.en));
  } catch (e) { console.error('magias: não li os grimórios', e.message); }
  de.Ghultok = new Set(['Rage']);   // Fúria: não é magia, mas tem gesto e efeito próprios
  return de;
})();
// ---------------------------------------------------------------- cinemáticas de assinatura (vídeos aprovados pelo Caio)
// public/assets/cinematicas/cinematicas.json lista só os vídeos APROVADOS: "Heroi:Magia" -> { id, dur }.
// O servidor decide se a conjuração tem vídeo e manda em magia_fx, para todas as telas concordarem: só a primeira
// vez de cada habilidade por combate (fora de combate, a primeira da cena); Curar Ferimentos fora de combate, nunca;
// o mestre pode desligar tudo. O vídeo é só visual: nunca muda regra, dano, cura ou turno.
const CINE = (() => { try { return JSON.parse(fs.readFileSync(path.join(__dirname, 'public', 'assets', 'cinematicas', 'cinematicas.json'), 'utf8')).videos || {}; } catch { return {}; } })();
let cineLigado = true, cineCena = 'm0', cineSeq = 0;
const cineVistas = new Set();
function cinematica(r) {
  const c = CINE[r.por.hero + ':' + r.en];
  if (!c || !cineLigado) return null;
  if (c.soEmCombate && !combat.active) return null;
  const k = cineCena + ':' + r.por.hero + ':' + r.en;
  if (cineVistas.has(k)) return null;
  cineVistas.add(k); if (cineVistas.size > 400) cineVistas.delete(cineVistas.values().next().value);
  return { id: c.id, dur: c.dur };
}
const TIPOS_DANO = new Set(['acido', 'frio', 'fogo', 'eletrico', 'trovao', 'veneno', 'psiquico', 'necrotico', 'radiante', 'energia']);
const conjs = new Map();          // conj -> rascunho enquanto as partes chegam
let magiasVivas = [];             // magia_fx que duram (com área que ainda existe): quem entra no meio recebe
let nextMagia = 1;
function magiaParte(me, m, parte) {
  if (!me || !m || typeof m.conj !== 'string' || !/^[a-z0-9]{4,24}$/i.test(m.conj)) return;
  const en = String(m.en || '').slice(0, 60), lista = MAGIAS_DE[me.hero];
  if (!lista || !lista.has(en)) return;
  let r = conjs.get(m.conj);
  if (!r) {
    r = { id: nextMagia++, conj: m.conj, por: { key: 'p' + me.id, id: me.id, hero: me.hero, nome: me.name }, en,
      circ: Math.max(0, Math.min(9, Math.round(Number(m.circ) || 0))), tipo: TIPOS_DANO.has(m.tipo) ? m.tipo : '',
      origem: { x: me.x, y: (me.fy || 0) + (me.y || 0), z: me.z }, alvos: [], area: null, seed: (Math.random() * 2 ** 31) | 0 };
    conjs.set(m.conj, r);
    r.timer = setTimeout(() => emitirMagia(r), 90);
  }
  if (parte.alvo && !r.alvos.some((a) => a.key === parte.alvo.key)) r.alvos.push(parte.alvo);
  if (parte.area) r.area = parte.area;
}
function emitirMagia(r) {
  conjs.delete(r.conj);
  const msg = { t: 'magia_fx', id: r.id, por: r.por, en: r.en, circ: r.circ, tipo: r.tipo, origem: r.origem, alvos: r.alvos,
    area: r.area ? { id: r.area.id, forma: r.area.forma, tam: r.area.tam, larg: r.area.larg, cx: r.area.cx, cz: r.area.cz, ox: r.area.ox, oz: r.area.oz, vx: r.area.vx, vz: r.area.vz, y: r.area.y, dir: r.area.dir, half: r.area.half, dono: r.area.dono, cor: r.area.cor } : null,
    seed: r.seed, t0: Date.now() };
  const cine = cinematica(r);
  // com vídeo, a magia começa depois dele: t0 já conta a espera, para ela não ser tratada como atraso da tela
  if (cine) { msg.cine = cine; msg.t0 += Math.round(cine.dur * 1000); }
  if (!msg.area && DURA_SEM_AREA[msg.en]) msg.ate = msg.t0 + DURA_SEM_AREA[msg.en] * 1000;   // antes do envio: todas as telas contam o mesmo tempo
  broadcast(msg);
  if (msg.area) { magiasVivas.push(msg); if (magiasVivas.length > 16) magiasVivas.shift(); }
  else if (DURA_SEM_AREA[msg.en]) {
    for (const g of magiasVivas) if (!g.area && g.en === msg.en && g.por.key === msg.por.key) g.ate = 0;   // a nova troca a anterior
    magiasVivas.push(msg); fimDasMagias();
  }
}
// as que duram ficam enquanto a área existir
const magiasAtivas = () => (magiasVivas = magiasVivas.filter((g) => (g.area ? aoes.some((a) => a.id === g.area.id) : Date.now() < g.ate)));
// alvo de um act: a posição do participante agora
function alvoDe(it) {
  if (!it) return null;
  if (it.kind === 'player') { const p = playerById(it.ref); return p ? { key: 'p' + p.id, x: p.x, y: (p.fy || 0) + (p.y || 0), z: p.z } : null; }
  const e = ents.find((x) => x.id === it.ref); return e ? { key: 'm' + e.id, x: e.x, y: (e.fy || 0) + (e.y || 0), z: e.z } : null;
}
// a aura (emanação com fx 'aura') anda junto com a criatura
function seguirAura(e) {
  if (!e) return;
  let mudou = false;
  for (const a of aoes) {
    if (a.fx !== 'aura' || a.dono !== 'm' + e.id) continue;
    if (Math.hypot(a.cx - e.x, a.cz - e.z) < 0.25) continue;
    a.cx = a.ox = a.vx = e.x; a.cz = a.oz = a.vz = e.z; mudou = true;
  }
  if (mudou) sendAoes();
}
setInterval(() => {
  const now = Date.now(), n = aoes.length;
  aoes = aoes.filter((a) => a.fixa || now < a.at + a.ttl);
  if (aoes.length !== n) sendAoes();
}, 500);
const playerList = () => [...known.values()].map((p) => ({ ...p, off: !online(p) }));
const playerById = (id) => [...known.values()].find((p) => p.id === id);
const socketsOf = (rec) => [...players].filter(([, p]) => p === rec).map(([c]) => c);

// mapa novo: todo mundo volta ao ponto de entrada
function relocatePlayers() {
  for (const pl of known.values()) {
    pl.x = map.spawn.x + (Math.random() - 0.5) * 1.5; pl.z = map.spawn.z + (Math.random() - 0.5) * 1.5;
    pl.fy = map.spawn.fy; pl.y = 0;   // fy: piso (mapas de vários pisos, como o navio)
    for (const c of socketsOf(pl)) send(c, { t: 'teleport', x: pl.x, z: pl.z, y: 0, fy: pl.fy === undefined ? null : pl.fy });
  }
}

// ---------------------------------------------------------------- combate (D&D 2024)
// 1 quadrado = 1,5 m = 2 unidades de mundo, então 1 m = 4/3 de unidade.
const M2U = G / 1.5;
const DIFFICULT = new Set(['a', 'l', 'b', 'm']); // água, lama, brejo e mata custam o dobro
const ACTIONS = {
  action: ['attack', 'magic', 'dash', 'disengage', 'dodge', 'help', 'hide', 'influence', 'ready', 'search', 'study', 'utilize', 'mordida', 'lendaria'],
  bonus: ['offhand', 'spell', 'potion', 'dash', 'disengage', 'hide', 'class', 'revelacao', 'luna', 'latido', 'other'],
  reaction: ['opportunity', 'spell', 'readied', 'instinto', 'other'],
};
// estados que ficam marcados no retrato até o começo do próximo turno de quem os usou
const FLAGS = { dodge: 'Esquivando', disengage: 'Desengajado', hide: 'Escondido', ready: 'Preparado' };

let combat = { active: false, round: 0, turn: 0, n: 0, list: [], cur: null, log: [], oa: {} };

// Tamanho de cada criatura em quadrados (Média = 1, Enorme = 3), lido do catálogo de assets.
const SIZES = {}, SPEEDS = {}, FLY = {}, NADO = {};   // NADO: deslocamento de natação (m)   // deslocamento em metros (D&D: dragão negro adulto anda 12 m)
try {
  for (const a of JSON.parse(fs.readFileSync(path.join(PUBLIC, 'assets', 'manifest.json'), 'utf8'))) {
    if (a.tamanho) SIZES[a.id] = Number(a.tamanho) || 1;
    if (a.deslocamento) SPEEDS[a.id] = Number(a.deslocamento) || 9;
    if (a.voo) FLY[a.id] = Number(a.voo) || 0;
    if (a.nado) NADO[a.id] = Number(a.nado) || 0;
  }
} catch (e) { console.error('Não li os tamanhos do manifest:', e.message); }
function sizeOf(it) {
  if (it.kind === 'player') return 1;
  const e = ents.find((x) => x.id === it.ref);
  return (e && SIZES[e.model]) || 1;
}
// Distância de combate em metros, contada em quadrados como no tabuleiro (diagonal vale 1),
// de borda a borda: dois personagens Médios lado a lado estão a 1,5 m; um Enorme ocupa 3 x 3.
function reachDist(a, b) {
  const pa = posOf(a), pb = posOf(b); if (!pa || !pb) return Infinity;
  const sa = sizeOf(a), sb = sizeOf(b);
  const gapH = Math.max(Math.abs(pa.x - pb.x), Math.abs(pa.z - pb.z)) - (sa + sb) * G / 2;
  // na vertical cada criatura é tão alta quanto larga: quem voa por cima também conta a altura
  const gapV = pa.y > pb.y ? pa.y - (pb.y + sb * G) : pb.y - (pa.y + sa * G);
  return Math.max(1.5, (Math.max(gapH, gapV) + G) / M2U);
}
const REACH = 1.5, REACH_TOL = 0.45;           // folga: no mapa livre ninguém fica exatamente no centro do quadrado
const inReach = (a, b) => reachDist(a, b) <= REACH + REACH_TOL;
// lado: jogadores e as criaturas deles (a Luna) contra os monstros do mestre
const ladoHeroi = (it) => it.kind === 'player' || !!((ents.find((e) => e.id === it.ref) || {}).dono);
const hostile = (a, b) => ladoHeroi(a) !== ladoHeroi(b);
const MELEE = { action: ['attack', 'mordida'], bonus: ['offhand'], reaction: ['opportunity'] };
// ações que só uma criatura tem
const SO_DE = { mordida: 'Luna', latido: 'Luna', instinto: 'Luna', luna: 'Kaira', revelacao: 'Kaira' };
const fmtM = (m) => (Math.round(m * 10) / 10).toLocaleString('pt-BR') + ' m';
let nextCid = 1;

function terrainCost(x, z) {
  const t = map.terrain; if (!t) return 1;
  const W = Math.ceil(map.w), i = Math.floor(x / G), j = Math.floor(z / G);
  if (i < 0 || j < 0 || i >= W || j >= Math.ceil(map.h)) return 1;
  return DIFFICULT.has(t.cells[j * W + i]) ? 2 : 1;
}
function posOf(it) {
  if (it.kind === 'player') { const p = playerById(it.ref); return p ? { x: p.x, z: p.z, y: p.y || 0 } : null; }
  const e = ents.find((x) => x.id === it.ref); return e ? { x: e.x, z: e.z, y: e.y || 0 } : null;
}

// ---- voo
// Deslocamento de voo em metros (0 = não voa). Monstro: o do catálogo, ou o que o mestre puser no combate.
// Jogador: o mestre libera na tela dele (vale dentro e fora do combate).
const MAX_ALT = 30 * M2U;          // teto de voo: 30 m
// ---- Revelação Celestial (aasimar; aqui, só a Kaira): ação bônus; por 1 minuto (10 rodadas) ganha asas
// e deslocamento de voo igual ao deslocamento. Fora de combate, ela liga e desliga pelo botão e dura 60 s.
const REV_HEROES = new Set(['Kaira']);
const REV_ROUNDS = 10, REV_MS = Number(process.env.REV_MS) || 60000;   // REV_MS: só para testes lentos
function playerFly(p) {
  if (!p) return 0;
  const it = combat.list.find((x) => x.kind === 'player' && x.ref === p.id);
  return Math.max(p.fly || 0, p.rev ? (it ? it.speed : 9) : 0);
}
function setRevelacao(p, on, inCombat) {
  if (!p) return;
  if (on && !p.rev) {   // cinemática: a Revelação tem fluxo próprio (não passa por magia_fx); o vídeo é só visual, a regra não espera
    const cine = cinematica({ por: { hero: p.hero }, en: 'Celestial Revelation' });
    if (cine) broadcast({ t: 'cine_fx', id: 'rev' + (++cineSeq), cine, por: { key: 'p' + p.id, id: p.id, hero: p.hero }, t0: Date.now() });
  }
  if (on) { p.rev = true; p.revAte = inCombat ? combat.round + REV_ROUNDS : 0; p.revFim = inCombat ? 0 : Date.now() + REV_MS; }
  else {
    p.rev = false; p.revAte = 0; p.revFim = 0;
    if (!playerFly(p) && p.y > 0) { p.y = 0; for (const s of socketsOf(p)) send(s, { t: 'teleport', x: p.x, z: p.z, y: 0 }); }
  }
  sendCombat();
}
setInterval(() => {   // fim da revelação: 10 rodadas depois, ou 60 s fora de combate
  for (const p of known.values()) {
    if (!p.rev) continue;
    const it = combat.active && combat.list.find((x) => x.kind === 'player' && x.ref === p.id);
    if (p.revAte && !combat.active) { p.revFim = Date.now() + Math.max(1, p.revAte - combat.round) * 6000; p.revAte = 0; continue; }   // o combate acabou: o resto do minuto segue no relógio
    if ((p.revAte && combat.round > p.revAte) || (!p.revAte && p.revFim && !it && Date.now() > p.revFim)) {
      setRevelacao(p, false);
      for (const s of socketsOf(p)) send(s, { t: 'deny', msg: 'A Revelação Celestial terminou: as asas se desfazem.' });
    }
  }
}, 1000);
function flyOf(it) {
  if (it.kind === 'player') return playerFly(playerById(it.ref));
  if (it.fly !== undefined) return it.fly;
  const e = ents.find((x) => x.id === it.ref); return (e && FLY[e.model]) || 0;
}
const entFly = (e) => { const it = itemOfEnt(e.id); return it ? flyOf(it) : FLY[e.model] || 0; };
// durante uma ação lendária quem age é o monstro lendário (o turno de verdade fica guardado em combat.turn)
const curItem = () => (combat.active ? (combat.lend ? combat.list.find((x) => x.cid === combat.lend.cid) || null : combat.list[combat.turn]) : null);
const turnItem = () => (combat.active ? combat.list[combat.turn] : null);
// no chão vale o deslocamento a pé; no ar, o de voo. O que já andou conta para os dois (regra de trocar de deslocamento).
// nadando (nado = 1 sem deslocamento de natação, 2 com): quem nada usa o de natação; quem não tem paga o dobro (costFrom)
const swimOf = (it) => { if (!it || it.kind === 'player') return 0; const e = ents.find((x) => x.id === it.ref); return (e && NADO[e.model]) || 0; };
const budget = (air = false, nado = 0) => {
  const c = combat.cur, it = curItem(); if (!c || !it) return 0;
  if (c.lend) return Math.max(0, c.lendMov + c.extra - (c.gasto || 0));   // ação lendária: só anda o que a ação deixa
  // gasto: o que já foi andado antes de uma escada/escotilha (passagem entre conveses); o círculo recomeça do outro lado
  // exaustão (asfixia): -1,5 m por nível
  const base = Math.max(0, (air ? flyOf(it) : nado === 2 ? swimOf(it) : it.speed) - exaustaoDe(it) * 1.5);
  return Math.max(0, base * (1 + c.dash) + c.extra - (c.gasto || 0));
};
const isTurnOf = (rec) => { const it = curItem(); return !!(it && it.kind === 'player' && it.ref === rec.id); };
const inCombat = (rec) => combat.active && combat.list.some((x) => x.kind === 'player' && x.ref === rec.id);

function combatView(gm) {
  const c = combat, it = curItem();
  const list = c.list.filter((x) => gm || !x.hidden).map((x) => (gm ? { ...x }
    : { cid: x.cid, kind: x.kind, ref: x.ref, name: x.name, model: x.model, flags: x.flags, reac: x.reac }));
  for (const x of list) x.fly = flyOf(c.list.find((y) => y.cid === x.cid));
  for (const x of list) {
    const o = c.list.find((y) => y.cid === x.cid);
    x.lendaria = !!(o.lend && o.lend.on);
    if (gm) x.lend = o.lend ? { ...o.lend, usadas: [...o.lend.usadas] } : null; else delete x.lend;
  }
  const cur = it && c.cur ? { cid: it.cid, n: c.n, used: c.cur.used, budget: budget(), fbudget: budget(true), nbudget: budget(false, swimOf(it) > 0 ? 2 : 1), nmul: swimOf(it) > 0 ? 1 : 2, dash: c.cur.dash, action: c.cur.action, bonus: c.cur.bonus, sx: c.cur.sx, sz: c.cur.sz, sy: c.cur.sy || 0 } : null;
  if (cur && c.cur.lend) {
    const L = it.lend || { rest: 0, max: 0, usadas: [] };
    cur.lend = { acao: c.cur.lendAcao || '', nome: c.cur.lendNome || '', tipo: c.cur.lendTipo || '', mov: c.cur.lendMov, semAdO: c.cur.semAdONado ? 'nado' : !!c.cur.semAdO, rest: L.rest, max: L.max, usadas: [...L.usadas], acoes: gm ? acoesDe(it) : undefined };
  }
  const gap = c.gap && !c.lend ? { ate: c.gap.ate, n: c.gap.cids.length } : null;
  return { t: 'combat', active: c.active, round: c.round, cur, gap, list, log: gm ? c.log.slice(-40) : undefined };
}
function sendCombat() { for (const c of wss.clients) if (c.role) send(c, combatView(c.role === 'gm')); }

function beginTurn() {
  const it = curItem(); if (!it) return;
  it.flags = []; it.reac = false;
  if (it.lend) { it.lend.rest = it.lend.max; it.lend.usadas = []; }   // ações lendárias voltam no início do turno dele
  if (it.kind === 'monster') { const k = 'm' + it.ref, n = aoes.length; aoes = aoes.filter((a) => a.ateTurno !== k); if (aoes.length !== n) sendAoes(); }   // a Aura Fervente acaba
  const p = posOf(it) || { x: 0, z: 0 };
  combat.n++;
  combat.cur = { used: 0, extra: 0, dash: 0, action: false, bonus: false, sx: p.x, sz: p.z, sy: p.y || 0 };
  combat.oa = {};
  combat.cur.near = nearSet(it);
}

// ---- ataque de oportunidade
// Quem está agindo anda; toda criatura hostil que o tinha ao alcance e deixa de ter ganha a chance de reagir.
function nearSet(mover) {
  return new Set(combat.list.filter((x) => x !== mover && hostile(x, mover) && inReach(x, mover)).map((x) => x.cid));
}
// o mestre arrastou alguém para perto de quem está agindo: passa a contar para a oportunidade
function refreshNear() {
  const it = curItem(); if (!it || !combat.cur) return;
  for (const cid of nearSet(it)) combat.cur.near.add(cid);
}
function checkOpportunity(mover) {
  const c = combat.cur; if (!c || !mover || curItem() !== mover) return;
  const now = nearSet(mover);
  for (const cid of c.near) {
    if (now.has(cid)) continue;
    const r = combat.list.find((x) => x.cid === cid);
    if (!r || r.reac || mover.flags.includes(FLAGS.disengage) || c.semAdO) continue;
    if (c.semAdONado && mover.kind === 'monster' && (ents.find((e) => e.id === mover.ref) || {}).nd) continue;   // nadando
    combat.oa[r.cid] = { target: mover.cid, until: Date.now() + 30000 };
    const msg = { t: 'oa', cid: r.cid, rname: r.name, target: mover.cid, name: mover.name, model: mover.model };
    if (r.kind === 'player') { const pl = playerById(r.ref); if (pl) for (const s of socketsOf(pl)) send(s, msg); }
    else if (donoDe(r.ref)) for (const s of socketsDaLuna(r.ref)) send(s, msg);   // a Luna reage pela tela de quem a controla
    else for (const s of wss.clients) if (s.role === 'gm') send(s, msg);
  }
  c.near = now;
}
function endCombat() {
  limparLend();
  combat = { active: false, round: 0, turn: 0, n: combat.n, list: [], cur: null, log: [], oa: {} };
}
function advance(dir) {
  limparLend();
  if (!combat.active || !combat.list.length) return;
  if (dir > 0) folegoFimDoTurno(turnItem());
  combat.turn += dir;
  if (combat.turn >= combat.list.length) { combat.turn = 0; combat.round++; }
  if (combat.turn < 0) { combat.turn = combat.list.length - 1; combat.round = Math.max(1, combat.round - 1); }
  beginTurn();
}
function removeCombatant(pred) {
  if (combat.lend) { const L = combat.list.find((x) => x.cid === combat.lend.cid); if (L && pred(L)) { combat.cur = combat.lend.salvo; combat.lend = null; } }
  if (combat.gap) { combat.gap.cids = combat.gap.cids.filter((cid) => { const x = combat.list.find((y) => y.cid === cid); return x && !pred(x); }); }
  const curCid = turnItem() && turnItem().cid;
  const before = combat.list.length;
  const idx = combat.list.findIndex(pred);
  if (idx < 0) return false;
  combat.list.splice(idx, 1);
  if (!combat.active) return true;
  if (!combat.list.length) { endCombat(); return true; }
  if (idx < combat.turn) combat.turn--;
  if (curCid === undefined || combat.list.every((x) => x.cid !== curCid)) {
    if (combat.turn >= combat.list.length) { combat.turn = 0; combat.round++; }
    beginTurn();
  }
  return before !== combat.list.length;
}
function addLog(entry) { combat.log.push({ ...entry, at: Date.now(), round: combat.round }); if (combat.log.length > 80) combat.log.shift(); }

// ---- ações lendárias (estilo "S-Break" de Trails): no fim do turno de cada criatura, o mestre tem alguns segundos
// para usar uma ação lendária de um monstro lendário. Aceitando, o monstro age na hora (vai para o topo da ordem),
// escolhe UMA ação da lista dele, faz e conclui; depois o turno segue. Os usos voltam no início do turno do monstro.
// Os dados ficam em public/assets/lendarias.json (por modelo, ou a lista genérica).
let LEND = { tempo: 12, modelos: {}, generico: [] };
try { LEND = { ...LEND, ...JSON.parse(fs.readFileSync(path.join(__dirname, 'public', 'assets', 'lendarias.json'), 'utf8')) }; } catch (e) { console.log('lendarias.json:', e.message); }
const novoLend = (n) => ({ on: true, max: n, rest: n, usadas: [] });
const acoesDe = (it) => ((LEND.modelos[it.model] && LEND.modelos[it.model].acoes) || LEND.generico);
const gmSockets = () => [...wss.clients].filter((s) => s.role === 'gm');
function limparLend() {
  if (combat.gap && combat.gap.timer) clearTimeout(combat.gap.timer);
  combat.gap = null; combat.lend = null;
}
// fim do turno de alguém: antes de passar a vez, oferece as ações lendárias (se houver quem possa)
function proximoTurno() {
  const ended = turnItem();
  if (ended && ofertarLendaria(ended, null)) return;
  advance(1);
}
function ofertarLendaria(ended, jaPerguntados) {
  const asked = jaPerguntados || new Set();
  const cids = combat.list.filter((x) => x.kind === 'monster' && x.lend && x.lend.on && x.lend.rest > 0 && x !== ended && !asked.has(x.cid)
    && ents.some((e) => e.id === x.ref) && acoesDe(x).some((a) => (a.custo || 1) <= x.lend.rest && !(a.umaPorRodada && x.lend.usadas.includes(a.id)))).map((x) => x.cid);
  if (!cids.length) return false;
  const T = clamp(Number(LEND.tempo) || 12, 4, 60);
  for (const c of cids) asked.add(c);
  combat.gap = { ended: ended.cid, cids, asked, ate: Date.now() + T * 1000, timer: setTimeout(() => expirarOferta(), T * 1000 + 300) };
  const ofertas = cids.map((cid) => { const x = combat.list.find((y) => y.cid === cid); return { cid, name: x.name, model: x.model, rest: x.lend.rest, max: x.lend.max }; });
  for (const s of gmSockets()) send(s, { t: 'lend_oferta', ofertas, ate: combat.gap.ate, segundos: T, depois: ended.name });
  return true;
}
function expirarOferta() {
  if (!combat.gap || combat.lend) return;
  for (const s of gmSockets()) send(s, { t: 'lend_fim_oferta', perdeu: true });
  combat.gap.timer = null; combat.gap = null;
  advance(1); sendCombat();
}
function aceitarLendaria(cid) {
  const g = combat.gap; if (!g || combat.lend || !g.cids.includes(cid)) return;
  const it = combat.list.find((x) => x.cid === cid); if (!it || !it.lend || it.lend.rest <= 0) return;
  if (g.timer) clearTimeout(g.timer); g.timer = null;
  const p = posOf(it) || { x: 0, z: 0 };
  combat.lend = { cid, salvo: combat.cur };
  combat.cur = { used: 0, extra: 0, dash: 0, action: true, bonus: true, sx: p.x, sz: p.z, sy: p.y || 0, lend: true, lendAcao: '', lendNome: '', lendTipo: '', lendMov: 0, semAdO: false };
  combat.cur.near = nearSet(it);
  combat.oa = {};
  for (const s of gmSockets()) send(s, { t: 'lend_fim_oferta' });
  broadcast({ t: 'cfx', fx: 'lendaria', cid, name: it.name, model: it.model, ref: it.ref });
  addLog({ cid, who: it.name, slot: 'lend', id: 'lend_inicio' });
}
function usarLendaria(id) {
  const c = combat.cur, it = curItem(); if (!combat.lend || !c || !it || !it.lend) return 'Nenhuma ação lendária em andamento.';
  if (c.lendAcao) return 'Esta ação lendária já foi escolhida.';
  const a = acoesDe(it).find((x) => x.id === id); if (!a) return 'Ação desconhecida.';
  const custo = a.custo || 1;
  if (custo > it.lend.rest) return `${a.nome} custa ${custo} e só restam ${it.lend.rest}.`;
  if (a.umaPorRodada && it.lend.usadas.includes(a.id)) return `${a.nome} só volta no início do próximo turno de ${it.name}.`;
  it.lend.rest -= custo; it.lend.usadas.push(a.id);
  c.lendAcao = a.id; c.lendNome = a.nome; c.lendTipo = a.tipo || 'ataque';
  // nadando, conta o deslocamento de natação (a tartaruga-dragão nada 15 m)
  const entL = ents.find((x) => x.id === it.ref), nadando = !!(entL && entL.nd), vel = nadando && swimOf(it) ? swimOf(it) : it.speed;
  c.lendMov = a.mover === 'metade' ? vel / 2 : a.mover === 'inteiro' ? vel : Number(a.mover) || 0;
  c.semAdO = a.semAdO === 'nado' ? false : !!a.semAdO;
  c.semAdONado = a.semAdO === 'nado';   // 'nado': não provoca oportunidade enquanto estiver nadando
  c.action = !['ataque', 'alvo', 'area', 'magia', 'mover_ataque'].includes(c.lendTipo);
  const p = posOf(it); if (p) { c.sx = p.x; c.sz = p.z; c.sy = p.y || 0; }
  c.near = nearSet(it);
  broadcast({ t: 'cfx', fx: 'lend_acao', cid: it.cid, name: it.name, model: it.model, acao: a.nome, custo, rest: it.lend.rest, semAdO: c.semAdONado ? 'nado' : c.semAdO, mov: c.lendMov });
  addLog({ cid: it.cid, who: it.name, slot: 'lend', id: 'lend_acao', spell: a.nome, nota: `custo ${custo} · restam ${it.lend.rest}${c.lendMov ? ` · anda até ${fmtM(c.lendMov)}${c.semAdO ? ' sem provocar oportunidade' : c.semAdONado ? ' (nadando, sem provocar oportunidade)' : ''}` : ''}` });
  return '';
}
function fimLend() {
  if (!combat.lend) return;
  const it = curItem(), asked = combat.gap ? combat.gap.asked : new Set();
  combat.cur = combat.lend.salvo; combat.lend = null; combat.gap = null; combat.oa = {};
  if (it) addLog({ cid: it.cid, who: it.name, slot: 'lend', id: 'lend_fim' });
  broadcast({ t: 'cfx', fx: 'lend_fim' });
  // outro monstro lendário ainda pode agir depois do mesmo turno; senão a vez passa
  const ended = turnItem();
  if (ended && ofertarLendaria(ended, asked)) return;
  advance(1);
}
function recusarLendaria() {
  if (!combat.gap || combat.lend) return;
  if (combat.gap.timer) clearTimeout(combat.gap.timer);
  combat.gap = null;
  for (const s of gmSockets()) send(s, { t: 'lend_fim_oferta' });
  advance(1);
}

function handleCombatGM(m) {
  const find = (cid) => combat.list.find((x) => x.cid === cid);
  switch (m.t) {
    case 'cine_liga':   // o mestre liga ou desliga todas as cinemáticas
      cineLigado = !!m.on; broadcast({ t: 'cine_estado', on: cineLigado });
      return true;
    case 'c_add': {
      const kind = m.kind === 'player' ? 'player' : 'monster', ref = Number(m.ref);
      if (combat.list.some((x) => x.kind === kind && x.ref === ref)) return true;
      let name = String(m.name || '').slice(0, 30), model = String(m.model || '').replace(/[^\w]/g, '');
      if (kind === 'player') { const p = playerById(ref); if (!p) return true; name = p.name; model = p.hero; }
      else if (!ents.some((e) => e.id === ref)) return true;
      const init = m.init === null || m.init === undefined || m.init === '' ? null : clamp(m.init, -10, 99);
      const it = { cid: nextCid++, kind, ref, name: name || 'Criatura', model, init, hidden: false, speed: SPEEDS[model] || 9, reac: false, flags: [] };
      if (kind === 'monster' && LEND.modelos[model]) it.lend = novoLend(LEND.modelos[model].usos);
      if (combat.active) {
        // entra na posição da iniciativa sem mudar de quem é a vez
        let at = combat.list.findIndex((x) => (x.init ?? -99) < (init ?? -99));
        if (at < 0) at = combat.list.length;
        combat.list.splice(at, 0, it);
        if (at <= combat.turn) combat.turn++;
      } else combat.list.push(it);
      // a Kaira entra com a Luna, se ela já estiver no mapa: mesma iniciativa, logo depois dela
      if (kind === 'player' && model === 'Kaira') {
        const lu = ents.find((e) => e.model === 'Luna' && e.dono === ref);
        if (lu && !combat.list.some((x) => x.kind === 'monster' && x.ref === lu.id)) {
          const li = { cid: nextCid++, kind: 'monster', ref: lu.id, name: 'Luna', model: 'Luna', init, hidden: false, speed: SPEEDS.Luna || 12, reac: false, flags: [] };
          const at = combat.list.indexOf(it) + 1;
          combat.list.splice(at, 0, li);
          if (combat.active && at <= combat.turn) combat.turn++;
        }
      }
      return true;
    }
    case 'c_remove': removeCombatant((x) => x.cid === m.cid); return true;
    case 'c_set': {
      const it = find(m.cid); if (!it) return true;
      if ('init' in m) it.init = m.init === null || m.init === '' ? null : clamp(m.init, -10, 99);
      if ('name' in m) it.name = String(m.name || '').slice(0, 30) || it.name;
      if ('hidden' in m) it.hidden = !!m.hidden;
      if ('lend' in m && it.kind === 'monster') {   // o mestre liga, desliga ou muda o número de usos
        if (!m.lend) it.lend = null;
        else { const n = clamp(Number(m.lend) || 3, 1, 9); if (!it.lend) it.lend = novoLend(n); else { it.lend.max = n; it.lend.rest = Math.min(it.lend.rest, n); } }
      }
      if ('lendRest' in m && it.lend) it.lend.rest = clamp(Number(m.lendRest) || 0, 0, it.lend.max);
      if ('speed' in m) it.speed = clamp(m.speed, 0, 60);
      if ('fly' in m) {
        const v = clamp(m.fly, 0, 60);
        if (it.kind === 'player') setPlayerFly(playerById(it.ref), v); else it.fly = v;
      }
      return true;
    }
    case 'c_swap': {
      const i = combat.list.findIndex((x) => x.cid === m.cid), j = i + (m.dir > 0 ? 1 : -1);
      if (i < 0 || j < 0 || j >= combat.list.length) return true;
      const cur = combat.turn;
      [combat.list[i], combat.list[j]] = [combat.list[j], combat.list[i]];
      if (combat.active) { if (cur === i) combat.turn = j; else if (cur === j) combat.turn = i; }
      return true;
    }
    case 'c_sort': {
      // reordena sem tirar a vez de quem está agindo
      const cur = turnItem();
      combat.list.sort((a, b) => (b.init ?? -99) - (a.init ?? -99));
      if (cur) combat.turn = combat.list.indexOf(cur);
      return true;
    }
    case 'c_start':
      if (!combat.list.length) return true;
      combat.list.sort((a, b) => (b.init ?? -99) - (a.init ?? -99));
      combat.active = true; combat.round = 1; combat.turn = 0; combat.log = [];
      cineCena = 'c' + (++cineSeq);   // cinemáticas: cada combate conta de novo
      beginTurn();
      broadcast({ t: 'cfx', fx: 'start' });
      return true;
    case 'c_next':   // "próximo" do mestre: na ação lendária encerra; na pergunta, passa; senão encerra o turno
      if (combat.lend) fimLend(); else if (combat.gap) recusarLendaria(); else proximoTurno();
      return true;
    case 'c_prev': advance(-1); return true;
    case 'lend_sim': aceitarLendaria(Number(m.cid)); return true;
    case 'lend_nao': recusarLendaria(); return true;
    case 'lend_fim': fimLend(); return true;
    case 'c_end':
      cineCena = 'm' + (++cineSeq);   // fora de combate: a primeira da cena de novo
      if (combat.active) broadcast({ t: 'cfx', fx: 'end' });
      endCombat(); return true;
    case 'c_extra':
      if (combat.cur) combat.cur.extra = clamp(combat.cur.extra + Number(m.m || 0), -60, 120);
      return true;
    case 'c_restore': {
      const c = combat.cur, it = curItem(); if (!c || !it) return true;
      if (m.what === 'action') c.action = false;
      if (m.what === 'bonus') c.bonus = false;
      if (m.what === 'move') { c.used = 0; const p = posOf(it); if (p) { c.sx = p.x; c.sz = p.z; } }
      if (m.what === 'reaction') { const t = find(m.cid) || it; t.reac = false; }
      return true;
    }
  }
  return false;
}

// ---- Luna, a mascote do grupo (ficha em public/js/luna.js): a Kaira invoca com a ação bônus, até 9 m dela
const LUNA_PODE = new Set(['mordida', 'latido', 'dash', 'disengage', 'dodge', 'help', 'hide', 'search', 'instinto', 'opportunity', 'readied', 'other']);
const modelOf = (it) => (it.kind === 'player' ? (playerById(it.ref) || {}).hero : (ents.find((e) => e.id === it.ref) || {}).model);
const donoDe = (entId) => (ents.find((e) => e.id === entId) || {}).dono || 0;
function socketsDaLuna(entId) {
  const out = [...wss.clients].filter((s) => s.role === 'comp' && s.comp === entId);
  const p = playerById(donoDe(entId)); if (p) out.push(...socketsOf(p));
  return out;
}
function investida(it, target, c) {
  const p = posOf(it), t = posOf(target); if (!p || !t || !c) return 0;
  const andou = Math.hypot(p.x - c.sx, p.z - c.sz) / M2U;
  if (andou < 3 - 0.15) return 0;
  // a linha andada aponta para o alvo: chegou mais perto dele e o ângulo é pequeno
  const ax = p.x - c.sx, az = p.z - c.sz, bx = t.x - c.sx, bz = t.z - c.sz;
  const cos = (ax * bx + az * bz) / (Math.hypot(ax, az) * Math.hypot(bx, bz) || 1);
  const perto = Math.hypot(bx, bz) - Math.hypot(t.x - p.x, t.z - p.z);
  return cos > 0.6 && perto / M2U > 2 ? andou : 0;
}
function invocarLuna(p, x, z) {
  if (!p) return;
  let e = ents.find((q) => q.kind === 'monster' && q.model === 'Luna');
  const ry = Math.atan2(x - p.x, z - p.z);
  if (e) { e.x = x; e.z = z; e.y = 0; e.ry = ry; e.dono = p.id; e.mv = 0; }
  else { e = { id: nextId++, kind: 'monster', model: 'Luna', x, z, ry, scale: 1, dono: p.id }; ents.push(e); }
  broadcast({ t: 'fx', tipo: 'invocar', x, z, por: p.name });
  setTimeout(() => { broadcast({ t: 'ent', ent: e }); saveSoon(); }, 550);   // ela surge no meio do brilho
  for (const s of wss.clients) if (s.role === 'comp' && s.comp === e.id) send(s, { t: 'pteleport', id: e.id, x, z, y: 0 });
  // em combate ela tem o próprio turno, logo depois da Kaira
  if (combat.active && !itemOfEnt(e.id)) {
    const k = combat.list.findIndex((q) => q.kind === 'player' && q.ref === p.id);
    const it = { cid: nextCid++, kind: 'monster', ref: e.id, name: 'Luna', model: 'Luna', init: k >= 0 ? combat.list[k].init : null, hidden: false, speed: SPEEDS.Luna || 12, reac: false, flags: [] };
    const at = k >= 0 ? k + 1 : combat.list.length;
    combat.list.splice(at, 0, it);
    if (at <= combat.turn) combat.turn++;
  }
  sendCombat();
}

// ação declarada por um jogador no celular, ou pelo mestre na visão de um monstro
function handleAct(it, m, ws) {
  const slot = m.slot, id = String(m.id || '');
  if (!combat.active || !it || !ACTIONS[slot] || !ACTIONS[slot].includes(id)) return;
  const c = combat.cur, isTurn = curItem() === it;
  const target = combat.list.find((x) => x.cid === m.target);
  const deny = (msg) => send(ws, { t: 'deny', msg });
  const noNavio = m.target === 'navio';
  if (noNavio && (!temNavio() || ladoHeroi(it))) return deny('Só os monstros atacam o navio.');
  if (slot !== 'reaction' && combat.gap && !combat.lend) return deny('Espere: o mestre está decidindo uma ação lendária.');
  if (id === 'lendaria' && !(c && c.lend && isTurn)) return deny('Isso só vale durante uma ação lendária.');
  if (c && c.lend && isTurn && slot !== 'reaction') {
    if (!c.lendAcao) return deny('Escolha primeiro qual ação lendária usar.');
    const ok = id === 'lendaria' || (id === 'attack' && (c.lendTipo === 'ataque' || c.lendTipo === 'mover_ataque'));
    if (!ok) return deny('Na ação lendária só vale o que ela permite.');
  }
  // ataque básico (corpo a corpo) só em quem está a até 1,5 m
  if (MELEE[slot] && MELEE[slot].includes(id) && target) {
    const offer = id === 'opportunity' && combat.oa[it.cid] && combat.oa[it.cid].target === target.cid && combat.oa[it.cid].until > Date.now();
    if (!offer && !inReach(it, target)) return deny(`${target.name} está a ${fmtM(reachDist(it, target))}. O ataque básico só alcança até 1,5 m.`);
  }
  if (SO_DE[id] && modelOf(it) !== SO_DE[id]) return deny('Essa ação não é desta criatura.');
  if (!SO_DE[id] && modelOf(it) === 'Luna' && !LUNA_PODE.has(id)) return deny('A Luna não tem essa ação.');
  const extra = {};
  if (id === 'luna') {   // Kaira invoca a Luna num ponto a até 9 m
    const p = playerById(it.ref), x = Number(m.x), z = Number(m.z);
    if (!p || !Number.isFinite(x) || !Number.isFinite(z)) return deny('Escolha onde a Luna vai aparecer.');
    if (Math.hypot(x - p.x, z - p.z) / M2U > 9 + 0.8) return deny('A Luna só aparece a até 9 m de você.');
    if (c && c.bonus && curItem() === it) return deny('Já foi usada neste turno.');
    extra.x = x; extra.z = z;
  }
  if (id === 'latido' || id === 'instinto') {
    const f = fichas.Luna || normLuna({}), k = id === 'latido' ? 'latido' : 'instinto';
    if (!(f.usos[k] > 0)) return deny(id === 'latido' ? 'Latido Heroico já foi usado hoje. Volta no descanso longo.' : 'Instinto Protetor não tem mais usos. Volta no descanso longo.');
  }
  if (id === 'instinto' && target && (hostile(it, target) || !inReach(it, target))) return deny('Instinto Protetor: só um aliado a até 1,5 m da Luna.');
  if (id === 'revelacao') {
    const p = it.kind === 'player' ? playerById(it.ref) : null;
    if (!p || !REV_HEROES.has(p.hero)) return deny('Só a Kaira tem a Revelação Celestial.');
    if (p.rev) return deny('A Revelação Celestial já está ativa.');
  }
  if (slot === 'reaction') { if (it.reac) return deny('A reação desta rodada já foi usada.'); it.reac = true; delete combat.oa[it.cid]; }
  else {
    if (!isTurn) return deny('Só dá para usar isso no próprio turno.');
    if (c[slot]) return deny('Já foi usada neste turno.');
    c[slot] = true;
    if (id === 'dash') c.dash++;
    if (FLAGS[id] && !it.flags.includes(FLAGS[id])) it.flags.push(FLAGS[id]);
  }
  if (id === 'revelacao') setRevelacao(playerById(it.ref), true, true);
  const entry = { cid: it.cid, who: it.name, slot, id, target: noNavio ? 'o navio' : target ? target.name : '', tcid: target ? target.cid : 0, spell: m.spell ? String(m.spell).slice(0, 40) : '' };
  // magia com efeito próprio (magia_fx): as telas não tocam o 'cast' genérico
  if (m.conj && it.kind === 'player') { const p = playerById(it.ref); if (p && MAGIAS_DE[p.hero] && MAGIAS_DE[p.hero].has(String(m.en || ''))) entry.fx = 1; }
  // só para a animação (1.3 das magias): número do golpe deste combatente (os heróis alternam os clipes de ataque) e se
  // ele declarou Fúria neste combate (o Ghult'ok usa o golpe em fúria). Não muda nenhuma regra.
  if (id === 'attack' || id === 'offhand' || id === 'opportunity') { it.golpes = (it.golpes || 0) + 1; entry.golpe = it.golpes; if (it.furia) entry.furia = 1; }
  if (id === 'class' && String(m.en || '') === 'Rage') it.furia = 1;
  if (noNavio) broadcastGM({ t: 'navio_ataque', who: it.name, acao: entry.spell || id });
  if (c && c.lend && isTurn && slot !== 'reaction') { entry.lendaria = true; if (!entry.spell) entry.spell = c.lendNome; }
  if (id === 'luna') invocarLuna(playerById(it.ref), extra.x, extra.z);
  if (id === 'mordida' && target) {
    // Investida da Companheira: andou pelo menos 3 m em linha reta neste turno, na direção do alvo, e mordeu
    const inv = investida(it, target, c);
    if (inv) { entry.investida = true; entry.nota = `INVESTIDA (${fmtM(inv)}): se acertar, ${target.name} faz teste de Força CD 14 ou fica Caído`; }
  }
  if (id === 'latido' || id === 'instinto') {
    const f = fichas.Luna = fichas.Luna || normLuna({});
    f.usos[id] -= 1; f.salvoEm = Date.now(); saveFicha('Luna');
    if (id === 'latido') {
      // só personagens dos jogadores, aliados, a até 9 m: 5 + proficiência da Luna em PV temporários (fica o maior,
      // sem somar) e vantagem na próxima rolagem. Monstros e criaturas do mestre ficam de fora, mesmo no alcance.
      const pvt = 5 + profDe(LUNA.nivel), quem = [];
      for (const x of combat.list) {
        if (x === it || x.kind !== 'player' || hostile(it, x) || reachDist(it, x) > 9 + REACH_TOL) continue;
        quem.push(x.name);
        const h = (playerById(x.ref) || {}).hero;
        if (h && fichas[h]) { fichas[h].pvTemp = Math.max(fichas[h].pvTemp || 0, pvt); saveFicha(h); }
      }
      entry.nota = quem.length ? `+${pvt} PV temporários e vantagem na próxima rolagem: ${quem.join(', ')}` : 'nenhum aliado (personagem de jogador) a até 9 m';
    } else entry.nota = `reduz o dano em 1d8 + 3 (restam ${f.usos.instinto})`;
    broadcast({ t: 'fichas', fichas });
  }
  addLog(entry);
  broadcast({ t: 'clog', ...entry });
  sendCombat();
  return true;
}

// Movimento de quem está em combate: só no próprio turno e até o limite de deslocamento.
// Devolve false quando o passo não vale (o cliente volta para onde estava).
// ---- deslocamento no combate: um círculo a partir de onde a criatura começou o turno (como em Trails in the Sky)
// O gasto não é o caminho percorrido: é a distância em linha reta do ponto de início até onde ela está agora.
// Andar para um lado e voltar não gasta nada; dá para se reposicionar à vontade dentro do círculo.
// Terreno difícil continua custando o dobro no trecho da linha que passa por ele; no ar, conta a distância 3D.
// O ataque de oportunidade não muda: sair do alcance de alguém dispara a reação na hora, mesmo voltando depois.
function costFrom(sx, sy, sz, x, y, z, nado = 0) {
  if (nado) return Math.hypot(x - sx, z - sz, y - sy) * (nado === 1 ? 2 : 1) / M2U;   // nadando: distância 3D (mergulho conta)
  const air = sy > 0.05 || y > 0.05;
  const d = Math.hypot(x - sx, z - sz, air ? y - sy : 0);
  if (air || d < 0.01) return d / M2U;
  const n = Math.max(1, Math.ceil(d / 0.25)); let c = 0;
  for (let i = 0; i < n; i++) { const k = (i + 0.5) / n; c += terrainCost(sx + (x - sx) * k, sz + (z - sz) * k); }
  return (d * c / n) / M2U;
}
function combatStep(it, ox, oz, nx, nz, oy = 0, ny = 0, nd = 0) {
  const d = Math.hypot(nx - ox, nz - oz, ny - oy);
  if (!combat.active || !it || d <= 0.01) return true;
  if (curItem() !== it) return false;
  if (combat.gap && !combat.lend) return false;   // o mestre está decidindo uma ação lendária
  const c = combat.cur;
  const nado = nd ? (swimOf(it) > 0 ? 2 : 1) : 0;
  const air = !nado && (oy > 0.05 || ny > 0.05 || (c.sy || 0) > 0.05);
  const used = costFrom(c.sx, c.sy || 0, c.sz, nx, ny, nz, nado), lim = budget(air, nado);
  // fora do círculo só pode voltar para dentro (a folga de 0,3 m cobre o atraso do celular)
  if (used > lim + 0.3 && used > c.used + 0.01) return false;
  c.used = used;
  return true;
}
// o mestre dá (ou tira) deslocamento de voo a um jogador; sem voo, quem estava no ar desce ao chão
function setPlayerFly(p, v) {
  if (!p) return;
  p.fly = v;
  if (!playerFly(p) && p.y > 0) { p.y = 0; for (const s of socketsOf(p)) send(s, { t: 'teleport', x: p.x, z: p.z, y: 0 }); }
}
// altura em relação à base: positiva = voando; negativa = mergulhando (o cliente não deixa passar do fundo)
const MAX_DIVE = 60 * M2U;
const altOf = (v, fly) => clamp(Number(v) || 0, -MAX_DIVE, fly > 0 ? MAX_ALT : 0);
const itemOfPlayer = (rec) => combat.list.find((x) => x.kind === 'player' && x.ref === rec.id);
const itemOfEnt = (id) => combat.list.find((x) => x.kind === 'monster' && x.ref === id);

wss.on('connection', (ws) => {
  ws.role = null;
  ws.on('message', (raw) => {
    let m; try { m = JSON.parse(raw); } catch { return; }
    if (m.t === 'hello') {
      ws.role = m.role === 'gm' ? 'gm' : m.role === 'comp' ? 'comp' : 'player';
      let me = null;
      if (ws.role === 'comp') {   // a Luna controlada pela tela de quem a invocou (abre numa moldura dentro do celular)
        const dono = known.get(String(m.token || '').slice(0, 64)), e = ents.find((q) => q.id === Number(m.comp) && q.kind === 'monster');
        if (!dono || !e || e.dono !== dono.id) { ws.role = null; send(ws, { t: 'kicked' }); return; }
        ws.comp = e.id; ws.dono = dono;
      }
      if (ws.role === 'player') {
        const token = String(m.token || '').slice(0, 64) || 'anon-' + Math.random();
        me = known.get(token);
        const jitter = () => (Math.random() - 0.5) * 1.5;
        if (!me) {
          me = { id: nextId++, x: map.spawn.x + jitter(), z: map.spawn.z + jitter(), fy: map.spawn.fy, ry: 0, mv: 0 };
          known.set(token, me);
        }
        me.name = String(m.name || 'Aventureiro').slice(0, 20);
        me.hero = String(m.hero || 'Knight').slice(0, 30);
        for (const it of combat.list) if (it.kind === 'player' && it.ref === me.id) { it.name = me.name; it.model = me.hero; }
        players.set(ws, me);
      }
      send(ws, { t: 'init', id: me ? me.id : 0, me, version: map.version, ents, doors, frozen, players: playerList(), aoes, magias: magiasAtivas(), agora: Date.now(), cine: cineLigado });
      send(ws, combatView(ws.role === 'gm'));
      send(ws, { t: 'fichas', fichas });
      send(ws, { t: 'folego', f: folego });
      send(ws, { t: 'mesa', ...mesa });
      send(ws, { t: 'rotas', list: rotas });
      if (ws.role === 'gm') send(ws, { t: 'navio_pv', pv: navioPV, max: NAVIO_MAX, nivel: nivelNavio(navioPV), ativo: temNavio() });
      send(ws, { t: 'canhoes', list: canhoes });
      if (ws.role === 'gm') send(ws, { t: 'imagens', list: listImagens() });
      return;
    }
    if (!ws.role) return;
    const me = players.get(ws);
    switch (m.t) {
      case 'move': {
        if (!me) break;
        const nx = Number(m.x) || 0, nz = Number(m.z) || 0, oy = me.y || 0, ny = altOf(m.y, playerFly(me));
        me.ry = Number(m.ry) || 0;
        const d = Math.hypot(nx - me.x, nz - me.z, ny - oy);
        // em combate só anda quem está no próprio turno, até o limite de deslocamento
        let ok = !frozen || d < 0.01;
        const it = inCombat(me) ? itemOfPlayer(me) : null;
        if (ok && it) ok = combatStep(it, me.x, me.z, nx, nz, oy, ny, m.nd ? 1 : 0);
        if (ok) { me.x = nx; me.z = nz; me.y = ny; me.mv = m.mv ? 1 : 0; me.nd = m.nd ? 1 : 0; { const f = (Number.isFinite(Number(m.fy)) ? clamp(Number(m.fy), -200, 400) : undefined); if (f !== undefined) me.fy = f; } if (it && d > 0.01) checkOpportunity(it); }
        else { me.mv = 0; send(ws, { t: 'teleport', x: me.x, z: me.z, y: oy }); }
        folegoMove(me, !!m.sub);
        break;
      }
      case 'door': {
        // em combate, um jogador só mexe em porta no próprio turno
        if (me && combat.active && inCombat(me) && !isTurnOf(me)) break;
        const i = m.i | 0;
        if (i >= 0 && i < doors.length) { doors[i] = !doors[i]; broadcast({ t: 'door', i, closed: doors[i] }); saveSoon(); }
        break;
      }
      case 'aoe': {
        const a = m.area || {};
        if (!AOE_FORMAS.has(a.forma)) break;
        const W = 2000;
        const area = {
          id: nextAoe++, forma: a.forma, nome: String(a.nome || '').slice(0, 40), por: me ? me.name : String(m.por || 'Mestre').slice(0, 30),
          tam: num(a.tam, 0.5, 150, 1.5), larg: num(a.larg, 0.5, 30, 1.5), alcance: num(a.alcance, 0, 500), dir: num(a.dir, -10, 10),
          ox: num(a.ox, -W, W), oz: num(a.oz, -W, W), vx: num(a.vx, -W, W, num(a.ox, -W, W)), vz: num(a.vz, -W, W, num(a.oz, -W, W)), cx: num(a.cx, -W, W), cz: num(a.cz, -W, W), y: num(a.y, -100, 200),
          half: num(a.half, 0.5, 8, 1), dono: String(a.dono || '').slice(0, 12), cor: num(a.cor, 0, 0xffffff, 0xb58cff),
          fx: ['vapor', 'aura'].includes(a.fx) ? a.fx : '',   // efeito especial (sopro de vapor e aura fervente da tartaruga-dragão)
          at: Date.now(), ttl: AOE_MS, fixa: false,
        };
        // Aura Fervente: fica até o início do próximo turno de quem a criou e acompanha a criatura
        if (area.fx === 'aura') { area.fixa = true; area.ateTurno = area.dono; aoes = aoes.filter((x) => !(x.fx === 'aura' && x.dono === area.dono)); }
        aoes.push(area); if (aoes.length > 12) aoes.shift();
        sendAoes();
        if (me && m.conj) magiaParte(me, m, { area });
        break;
      }
      case 'revelacao': {
        if (!me || !REV_HEROES.has(me.hero)) break;
        const inC = combat.active && combat.list.some((x) => x.kind === 'player' && x.ref === me.id);
        if (m.on && inC) { send(ws, { t: 'deny', msg: 'Em combate, a Revelação Celestial é a sua ação bônus (menu AÇÃO BÔNUS).' }); break; }
        setRevelacao(me, !!m.on, false);
        break;
      }
      // ---- mesa, mapa do mundo e teatro da mente
      case 'mesa': {
        if (ws.role !== 'gm') break;
        const modo = ['mundo', 'cena', 'imagem'].includes(m.modo) ? m.modo : mesa.modo;
        const img = typeof m.imagem === 'string' && m.imagem.startsWith('/imagens/') && fs.existsSync(path.join(IMG_DIR, path.basename(m.imagem))) ? m.imagem : mesa.imagem;
        if (modo === 'imagem' && !img) break;
        mesa = { modo, imagem: img, legenda: m.legenda !== undefined ? String(m.legenda).slice(0, 120) : mesa.legenda, hora: mesa.hora };
        saveMesa(); broadcast({ t: 'mesa', ...mesa });
        break;
      }
      case 'hora': {   // manhã, tarde ou noite: só o mestre muda
        if (ws.role !== 'gm' || !['manha', 'tarde', 'noite'].includes(m.hora)) break;
        mesa.hora = m.hora; saveMesa(); broadcast({ t: 'mesa', ...mesa });
        break;
      }
      case 'luz_pessoal': {   // tocha, lanterna, vela ou magia de luz que o personagem carrega
        if (!me) break;
        const ok = ['tocha', 'lanterna', 'lanterna_baixa', 'vela', 'luz', 'dia'];
        me.luz = ok.includes(m.luz) ? m.luz : '';
        broadcast({ t: 'players', list: playerList(), tu: combat.cur ? combat.cur.used : 0 });
        break;
      }
      case 'ping': {   // marca um ponto no mapa do mundo; o do mestre leva a tela dos jogadores até lá
        const gm = ws.role === 'gm';
        broadcast({ t: 'ping', x: num(m.x, -1e5, 1e5), y: num(m.y, -1e5, 1e5), por: me ? me.name : 'Mestre', hero: me ? me.hero : '', gm, leva: gm && !!m.leva }, ws);
        break;
      }
      case 'traco': {   // régua ou rota sendo desenhada agora (ao vivo para todos); pts vazio apaga
        const id = me ? 'p' + me.id : 'gm';
        ws.traco = id;
        broadcast({ t: 'traco', id, ctx: m.ctx === 'cena' ? 'cena' : 'mundo', tipo: m.tipo === 'rota' ? 'rota' : 'regua', pts: ptList(m.pts, 80), por: me ? me.name : 'Mestre', hero: me ? me.hero : '' }, ws);
        break;
      }
      case 'rota_add': {
        const pts = ptList(m.pts, 120);
        if (pts.length < 2) break;
        rotas.push({ id: nextRota++, nome: String(m.nome || 'Rota').slice(0, 60), pts, por: me ? me.name : 'Mestre', hero: me ? me.hero : '', dono: me ? 'p' + me.id : 'gm', em: Date.now() });
        if (rotas.length > 60) rotas.shift();
        saveMesa(); broadcast({ t: 'rotas', list: rotas });
        break;
      }
      case 'rota_del': {
        const r = rotas.find((x) => x.id === m.id);
        if (!r || !(ws.role === 'gm' || (me && r.dono === 'p' + me.id))) break;
        rotas = rotas.filter((x) => x !== r); saveMesa(); broadcast({ t: 'rotas', list: rotas });
        break;
      }
      case 'rotas_limpar': if (ws.role === 'gm') { rotas = []; saveMesa(); broadcast({ t: 'rotas', list: rotas }); } break;
      case 'ficha': {
        // o jogador edita a ficha do próprio herói; o mestre pode editar qualquer uma
        const hero = ws.role === 'gm' ? String(m.hero || '')
          : (ws.role === 'comp' || (me && me.hero === 'Kaira' && m.hero === 'Luna')) && m.hero === 'Luna' ? 'Luna' : me && me.hero;   // a ficha da Luna fica com quem joga de Kaira
        if (!FICHA_HEROIS.has(hero)) break;
        const antes = fichas[hero];
        fichas[hero] = normFicha(hero, m.ficha);
        if (antes && (fichas[hero].pv + fichas[hero].pvTemp) < (antes.pv + antes.pvTemp)) folegoDano(hero, (antes.pv + antes.pvTemp) - (fichas[hero].pv + fichas[hero].pvTemp));
        saveFicha(hero);
        broadcast({ t: 'fichas', fichas });
        break;
      }
      case 'luna_invocar': {   // fora de combate: sem ação bônus, só o alcance de 9 m
        if (!me || me.hero !== 'Kaira') break;
        const inC = combat.active && combat.list.some((x) => x.kind === 'player' && x.ref === me.id);
        if (inC) { send(ws, { t: 'deny', msg: 'Em combate, invocar a Luna é a sua ação bônus (menu AÇÃO BÔNUS).' }); break; }
        const x = Number(m.x), z = Number(m.z);
        if (!Number.isFinite(x) || !Number.isFinite(z) || Math.hypot(x - me.x, z - me.z) / M2U > 9 + 0.8) { send(ws, { t: 'deny', msg: 'A Luna só aparece a até 9 m de você.' }); break; }
        invocarLuna(me, x, z);
        break;
      }
      case 'pmove': {   // a Luna andando pela tela de quem a controla: mesmas regras de turno e deslocamento
        if (ws.role !== 'comp' || m.id !== ws.comp) break;
        const e = ents.find((x) => x.id === ws.comp); if (!e) break;
        const nx = Number(m.x) || 0, nz = Number(m.z) || 0, it = itemOfEnt(e.id);
        e.ry = Number(m.ry) || 0;
        let ok = !frozen || Math.hypot(nx - e.x, nz - e.z) < 0.01;
        if (ok && it) ok = combatStep(it, e.x, e.z, nx, nz, 0, 0);
        if (!ok) { e.mv = 0; send(ws, { t: 'pteleport', id: e.id, x: e.x, z: e.z, y: 0 }); broadcast({ t: 'ent', ent: e }); break; }
        const moved = Math.hypot(nx - e.x, nz - e.z) > 0.01;
        e.x = nx; e.z = nz; e.y = 0; e.mv = m.mv ? 1 : 0; { const f = (Number.isFinite(Number(m.fy)) ? clamp(Number(m.fy), -200, 400) : undefined); if (f !== undefined) e.fy = f; }
        broadcast({ t: 'ent', ent: e }, ws); saveSoon();
        if (it && moved) checkOpportunity(it);
        seguirAura(e);
        break;
      }
      case 'act': {
        // o mestre age por um monstro (visão do monstro): "as" é o participante do combate
        const it = me ? itemOfPlayer(me) : ws.role === 'comp' ? itemOfEnt(ws.comp) : ws.role === 'gm' ? combat.list.find((x) => x.cid === m.as && x.kind === 'monster') : null;
        if (handleAct(it, m, ws) && me && m.conj) magiaParte(me, m, { alvo: alvoDe(combat.list.find((x) => x.cid === m.target)) });
        break;
      }
      case 'canhao': canhaoMsg(ws, m); break;
      case 'magia': {   // conjuração fora de combate sem área (em combate, a ação passa por act)
        if (!me || (combat.active && combat.list.some((x) => x.kind === 'player' && x.ref === me.id))) break;
        let alvo = null;
        if (typeof m.alvo === 'string' && /^[pm]\d+$/.test(m.alvo)) {
          const id = Number(m.alvo.slice(1));
          if (m.alvo[0] === 'p') { const p = playerById(id); if (p) alvo = { key: 'p' + p.id, x: p.x, y: (p.fy || 0) + (p.y || 0), z: p.z }; }
          else { const e = ents.find((x) => x.id === id); if (e) alvo = { key: 'm' + e.id, x: e.x, y: (e.fy || 0) + (e.y || 0), z: e.z }; }
          if (alvo && Math.hypot(alvo.x - me.x, alvo.z - me.z) > 200) alvo = null;   // 150 m + folga
        }
        magiaParte(me, m, { alvo });
        break;
      }
      case 'passagem': passagemMsg(ws, m); break;
      case 'end_turn': {
        const cur = curItem();
        const mine = cur && (me ? cur.kind === 'player' && cur.ref === me.id : ws.role === 'comp' ? cur.kind === 'monster' && cur.ref === ws.comp : ws.role === 'gm' && cur.cid === m.as);
        if (mine && combat.lend) { fimLend(); sendCombat(); break; }   // na ação lendária, "fim do turno" encerra a ação
        if (mine && !combat.gap) { addLog({ cid: cur.cid, who: cur.name, slot: 'end', id: 'end' }); proximoTurno(); sendCombat(); }
        break;
      }
    }
    if (ws.role !== 'gm') return;
    if (m.t === 'lend_usar') { const err = usarLendaria(String(m.id || '')); if (err) send(ws, { t: 'deny', msg: err }); sendCombat(); return; }
    if (handleCombatGM(m)) { sendCombat(); return; }
    switch (m.t) {
      case 'aoe_del': aoes = aoes.filter((a) => a.id !== m.id); sendAoes(); break;
      case 'navio_dano': danoNavio(Math.max(-NAVIO_MAX, Math.min(NAVIO_MAX, Number(m.dano) || 0)), m.por || 'Mestre'); break;
      case 'navio_reset': navioPV = NAVIO_MAX; salvarNavio(); broadcast({ t: 'navio_reparo', cura: 0, nivel: 0, total: true }); sendNavioGM(); break;
      case 'aoe_fixar': { const a = aoes.find((x) => x.id === m.id); if (a) { a.fixa = !!m.on; if (!a.fixa) a.at = Date.now(); sendAoes(); } break; }
      case 'ent_add': {
        const e = {
          id: nextId++, kind: m.kind === 'prop' || m.kind === 'luz' ? m.kind : 'monster', model: String(m.model || '').replace(/[^\w]/g, ''),
          x: Number(m.x) || 0, z: Number(m.z) || 0, ry: Number(m.ry) || 0, scale: clamp(m.scale || 1, 0.3, 4),
        };
        { const f = (Number.isFinite(Number(m.fy)) ? clamp(Number(m.fy), -200, 400) : undefined); if (f !== undefined) e.fy = f; }   // piso (vários pisos: o convés que o mestre está vendo)
        ents.push(e); broadcast({ t: 'ent', ent: e }); saveSoon();
        break;
      }
      case 'pmove': {
        // o mestre anda com um monstro pela visão dele (WASD): mesmas regras de turno e deslocamento dos jogadores
        const e = ents.find((x) => x.id === m.id && x.kind === 'monster');
        if (!e) break;
        const nx = Number(m.x) || 0, nz = Number(m.z) || 0, it = itemOfEnt(e.id), oy = e.y || 0, ny = altOf(m.y, entFly(e));
        e.ry = Number(m.ry) || 0;
        if (it && !combatStep(it, e.x, e.z, nx, nz, oy, ny, m.nd ? 1 : 0)) { e.mv = 0; send(ws, { t: 'pteleport', id: e.id, x: e.x, z: e.z, y: oy }); broadcast({ t: 'ent', ent: e }); break; }
        const moved = Math.hypot(nx - e.x, nz - e.z, ny - oy) > 0.01;
        e.x = nx; e.z = nz; e.y = ny; e.mv = m.mv ? 1 : 0; e.nd = m.nd ? 1 : 0; { const f = (Number.isFinite(Number(m.fy)) ? clamp(Number(m.fy), -200, 400) : undefined); if (f !== undefined) e.fy = f; }
        broadcast({ t: 'ent', ent: e }, ws); saveSoon();
        if (it && moved) checkOpportunity(it);
        seguirAura(e);
        break;
      }
      case 'ent_update': {
        const e = ents.find((x) => x.id === m.id);
        if (!e) break;
        if (m.x !== undefined) e.x = Number(m.x) || 0;
        if (m.z !== undefined) e.z = Number(m.z) || 0;
        { const f = (Number.isFinite(Number(m.fy)) ? clamp(Number(m.fy), -200, 400) : undefined); if (f !== undefined) e.fy = f; }
        if (m.ry !== undefined) e.ry = Number(m.ry) || 0;
        if (m.scale !== undefined) e.scale = clamp(m.scale, 0.3, 4);
        if (m.aceso !== undefined && e.kind === 'luz') e.aceso = !!m.aceso;
        e.mv = 0;
        broadcast({ t: 'ent', ent: e }, ws); saveSoon();
        // arrastar o monstro da vez no mapa também conta como ele se mexendo (pode provocar oportunidade)
        { const it = itemOfEnt(e.id); if (it && curItem() === it) checkOpportunity(it); else refreshNear(); }
        break;
      }
      case 'ent_del':
        ents = ents.filter((x) => x.id !== m.id); broadcast({ t: 'ent_del', id: m.id }); saveSoon();
        for (const c of wss.clients) if (c.role === 'comp' && c.comp === m.id) { send(c, { t: 'kicked' }); c.close(); }
        if (removeCombatant((x) => x.kind === 'monster' && x.ref === m.id)) sendCombat();
        break;
      case 'terrain': {
        // o mestre manda o terreno inteiro: uma letra por quadrado
        const n = Math.ceil(map.w) * Math.ceil(map.h);
        const cells = String(m.cells || '');
        if (cells.length !== n || !/^[pgmtlbasrnve]*$/.test(cells)) break;
        map.terrain = { biome: String(m.biome || 'masmorra').replace(/[^a-z]/g, '').slice(0, 20), cells };
        broadcast({ t: 'terrain', terrain: map.terrain }, ws); saveSoon();
        break;
      }
      case 'walls': {
        const ok = (v) => Number.isFinite(v) && v > -5 && v < 500;
        const walls = (Array.isArray(m.walls) ? m.walls : []).slice(0, 5000)
          .map((w) => (Array.isArray(w) ? w.slice(0, 4).map(Number) : [])).filter((w) => w.length === 4 && w.every(ok));
        const newDoors = (Array.isArray(m.doors) ? m.doors : []).slice(0, 500)
          .map((d) => ({ x1: Number(d.x1), y1: Number(d.y1), x2: Number(d.x2), y2: Number(d.y2), closed: d.closed !== false }))
          .filter((d) => [d.x1, d.y1, d.x2, d.y2].every(ok));
        map.walls = walls; map.doors = newDoors; doors = newDoors.map((d) => d.closed);
        map.version = Date.now(); saveSoon();
        broadcast({ t: 'map', version: map.version, ents, doors });
        break;
      }
      case 'freeze':
        frozen = !!m.on; broadcast({ t: 'frozen', on: frozen });
        break;
      case 'floor':
        map.floorMode = m.mode === 'image' && map.hasImage ? 'image' : 'tiles';
        map.version = Date.now(); saveSoon();
        broadcast({ t: 'map', version: map.version, ents, doors });
        break;
      case 'spawn':
        map.spawn = { x: Number(m.x) || 0, z: Number(m.z) || 0, fy: (Number.isFinite(Number(m.fy)) ? clamp(Number(m.fy), -200, 400) : undefined) }; saveSoon();
        broadcast({ t: 'spawn', spawn: map.spawn });
        break;
      case 'player_move': {
        // o mestre pode arrastar qualquer jogador, mesmo em combate (não gasta deslocamento)
        const pl = playerById(m.id);
        if (pl) {
          pl.x = Number(m.x) || 0; pl.z = Number(m.z) || 0;
          { const f = (Number.isFinite(Number(m.fy)) ? clamp(Number(m.fy), -200, 400) : undefined); if (f !== undefined) { pl.fy = f; pl.y = 0; } }   // o mestre escolheu o convés (vários pisos)
          for (const c of socketsOf(pl)) send(c, { t: 'teleport', x: pl.x, z: pl.z, y: pl.y || 0, fy: pl.fy === undefined ? null : pl.fy }); refreshNear();
        }
        break;
      }
      case 'player_set': {
        // deslocamento de voo do jogador (metros; 0 tira o voo)
        const pl = playerById(m.id);
        if (pl && 'fly' in m) { setPlayerFly(pl, clamp(m.fly, 0, 60)); sendCombat(); }
        break;
      }
      case 'player_del': {
        // tira da sessão um jogador que saiu de vez
        for (const [tok, pl] of known) if (pl.id === m.id) {
          known.delete(tok);
          for (const c of socketsOf(pl)) { players.delete(c); send(c, { t: 'kicked' }); c.close(); }
        }
        if (removeCombatant((x) => x.kind === 'player' && x.ref === m.id)) sendCombat();
        break;
      }
    }
  });
  ws.on('close', () => { players.delete(ws); if (ws.traco) broadcast({ t: 'traco', id: ws.traco, pts: [] }); });
  ws.on('error', () => {});
});

// posições dos jogadores, 10 vezes por segundo (com o deslocamento já usado no turno)
setInterval(() => {
  if (wss.clients.size) broadcast({ t: 'players', list: playerList(), tu: combat.cur ? combat.cur.used : 0 });
}, 100);

server.listen(PORT, '0.0.0.0', () => {
  const ips = lanAddresses();
  console.log('\n  VTT 3D — protótipo\n');
  console.log(`  Tela do mestre (neste PC):  http://localhost:${PORT}/mestre`);
  if (ips.length) {
    console.log('  Jogadores (celular, mesmo Wi-Fi):');
    for (const ip of ips) console.log('     ' + playerUrl(ip));
  } else {
    console.log('  Não encontrei rede local. Conecte o PC ao Wi-Fi para os celulares entrarem.');
  }
  console.log('\n  Deixe esta janela aberta durante a sessão. Ctrl+C encerra.\n');
});
