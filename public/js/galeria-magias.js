// Galeria ▸ Magias: escolher personagem, magia, qualidade e câmera; lançar, repetir, câmera lenta, quadro a quadro,
// dia ou noite, e medidor de FPS. A magia passa pelo MESMO diretor do jogo (magias-fx.js), com uma magia_fx de mentira
// (sem servidor). Para os testes: window.__folha(...) gera a folha de quadros (preparação, soltura, viagem, impacto, fim).
import * as THREE from 'three';
import { makeCharacter, M } from './common.js';
import { wind } from './gfx.js';
import { NightPass } from './luzes.js';
import { Magias } from './magias-fx.js';
import { qualidade, setQualidade, MedidorFPS, escolhaManual } from './magias/qualidade.js';
import * as Som from './magias/som.js';

const $ = (id) => document.getElementById(id);
const SIDE = 240, M2U = 4 / 3;
const canvas = $('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x9ec6e4); scene.fog = new THREE.Fog(0x9ec6e4, 30, 90);
const cam = new THREE.PerspectiveCamera(50, 1, 0.05, 300);
const hemi = new THREE.HemisphereLight(0xe6f1ff, 0x4a5a3a, 1.4), sun = new THREE.DirectionalLight(0xfff0cc, 1.9); sun.position.set(-6, 10, 5);
scene.add(hemi, sun);
// chão de pedra com uma grade de 1,5 m e um muro (para ver o efeito sumir atrás dele)
const chao = new THREE.Mesh(new THREE.CircleGeometry(60, 64), new THREE.MeshLambertMaterial({ color: 0x6f6a5c })); chao.rotation.x = -Math.PI / 2; scene.add(chao);
const grade = new THREE.GridHelper(48, 24, 0x8a8478, 0x5e5a50); grade.material.transparent = true; grade.material.opacity = 0.35; grade.position.y = 0.01; scene.add(grade);
const muro = new THREE.Mesh(new THREE.BoxGeometry(6, 3, 0.6), new THREE.MeshLambertMaterial({ color: 0x7d7466 })); muro.position.set(7, 1.5, -6); scene.add(muro);
const night = new NightPass(renderer, {});
const medidor = new MedidorFPS();

// ---- estado: quem conjura e um alvo (outro herói, parado)
const HEROIS = [['Kaira', 'Kaira'], ['Kaira_Asas', 'Kaira com asas'], ['Guy', 'Guy'], ['Ghultok', "Ghult'ok"]];
let heroi = 'Kaira', conj = null, alvoC = null, cat = {}, magia = 'Fireball', repetir = false, lento = 1, pausado = false, noite = false, vista = 'tras';
const holder = new THREE.Group(); scene.add(holder);
const alvoH = new THREE.Group(); scene.add(alvoH);
let distAlvo = 12;
const magias = new Magias({ renderer, cenaJogo: scene, cam: () => cam, session: null, night, galeria: true,
  eu: () => ({ key: 'p1', char: conj, holder, hero: heroi === 'Kaira_Asas' ? 'Kaira' : heroi, form: heroi === 'Kaira_Asas' ? { on: true } : null }) });
// a galeria não tem mapa: o alvo é o 'p2' (o boneco à frente)
magias.ator = function (key) { if (key === 'p1') return this.eu(); if (key === 'p2') return { key, char: alvoC, holder: alvoH, hero: 'Guy' }; return null; };
magias.chao = () => 0;
window.__magias = magias;

async function carregarHeroi(h) {
  heroi = h; holder.clear(); conj = await makeCharacter(h); holder.add(conj.obj);
  magias.prepararPersonagem(h === 'Kaira_Asas' ? 'Kaira_Asas' : h, conj);
  if (conj._gestos) await conj._gestos;
  conj.play(h === 'Kaira_Asas' ? 'fly_idle' : 'Idle');
  listarMagias(); posicionar();
}
async function carregarAlvo() { alvoC = await makeCharacter('Guy'); alvoH.add(alvoC.obj); alvoC.play('Idle'); }
function posicionar() { holder.position.set(0, heroi === 'Kaira_Asas' ? 1.2 : 0, 0); holder.rotation.y = Math.PI; alvoH.position.set(0, 0, -distAlvo); alvoH.rotation.y = 0; }

// ---- interface
const lista = $('g-lista');
const sec = document.createElement('div'); lista.appendChild(sec);
function listarMagias() {
  sec.innerHTML = '<h2>Personagem</h2>';
  const sh = document.createElement('select'); sh.style.width = '100%';
  for (const [id, n] of HEROIS) { const o = document.createElement('option'); o.value = id; o.textContent = n; sh.appendChild(o); }
  sh.value = heroi; sh.onchange = () => carregarHeroi(sh.value); sec.appendChild(sh);
  const h2 = document.createElement('h2'); h2.textContent = 'Magias'; sec.appendChild(h2);
  const box = document.createElement('div'); box.id = 'gm-lista'; sec.appendChild(box);
  const quem = heroi === 'Kaira_Asas' ? 'Kaira' : heroi;
  const lst = Object.entries(cat).filter(([en, e]) => !en.startsWith('__') && (e.de || []).includes(quem)).sort((a, b) => (a[1].circulo - b[1].circulo) || a[1].nome.localeCompare(b[1].nome));
  if (!lst.some(([en]) => en === magia) && lst.length) magia = lst[0][0];
  for (const [en, e] of lst) {
    const b = document.createElement('button'); b.dataset.en = en; b.title = en;
    b.innerHTML = `<span></span><span class="nv ${e.nivel}"></span>`; b.firstChild.textContent = `${e.circulo ? e.circulo + 'º' : 'tr'} · ${e.nome}`;
    b.lastChild.textContent = e.nivel + (e.fase ? ' · reserva' : '');
    b.classList.toggle('sel', en === magia);
    b.onclick = () => { magia = en; box.querySelectorAll('button').forEach((x) => x.classList.toggle('sel', x === b)); lancar(); };
    box.appendChild(b);
  }
}
const barra = $('g-barra');
function bt(txt, fn, id) { const b = document.createElement('button'); b.className = 'gm'; b.textContent = txt; if (id) b.id = id; b.onclick = () => fn(b); barra.appendChild(b); return b; }
function sl(opcoes, val, fn, titulo) { const s = document.createElement('select'); s.className = 'gm'; s.title = titulo; for (const [v, t] of opcoes) { const o = document.createElement('option'); o.value = v; o.textContent = t; s.appendChild(o); } s.value = val; s.onchange = () => fn(s.value); barra.appendChild(s); return s; }
bt('▶ Lançar', () => lancar());
bt('↻ Repetir', (b) => { repetir = !repetir; b.classList.toggle('on', repetir); });
bt('Lento ¼', (b) => { lento = lento === 1 ? 0.25 : 1; b.classList.toggle('on', lento !== 1); });
bt('⏸ Pausar', (b) => { pausado = !pausado; b.classList.toggle('on', pausado); });
bt('Quadro ▸', () => { pausado = true; passo(1 / 30); });
sl([['tras', '3ª pessoa'], ['frente', 'De frente'], ['lado', 'De lado'], ['alto', 'De cima'], ['alvo', 'Do alvo'], ['olhos', '1ª pessoa']], vista, (v) => { vista = v; }, 'Câmera');
sl([['', 'Qualidade automática'], ['alta', 'Alta'], ['media', 'Média'], ['leve', 'Leve']], escolhaManual(), (v) => setQualidade(v), 'Qualidade');
sl([['12', 'Alvo a 9 m'], ['20', 'Alvo a 15 m'], ['40', 'Alvo a 30 m'], ['4', 'Alvo a 3 m']], '12', (v) => { distAlvo = Number(v); posicionar(); }, 'Distância do alvo');
bt('☾ Noite', (b) => { noite = !noite; b.classList.toggle('on', noite); });
bt('🔊 Som', (b) => { const v = Som.volume() > 0 ? 0 : 0.8; Som.setVolume(v); b.classList.toggle('on', v > 0); }).classList.toggle('on', Som.volume() > 0);
const fpsEl = document.createElement('span'); fpsEl.id = 'gm-fps'; fpsEl.className = 'gm'; barra.appendChild(fpsEl);

// ---- uma magia_fx de mentira, igual à do servidor
let nId = 1;
function msgDe(en, seed = 12345) {
  const e = cat[en] || {}, area = {}, raio = (forma) => (e.tam || (forma === 'cone' ? 4.5 : 6));
  const m = { t: 'magia_fx', id: nId++, por: { key: 'p1', id: 1, hero: heroi === 'Kaira_Asas' ? 'Kaira' : heroi, nome: heroi }, en, circ: e.circulo || 0, tipo: '', origem: { x: 0, y: 0, z: 0 }, alvos: [], area: null, seed, t0: Date.now() };
  const forma = e.forma || formaDe(en);
  if (forma) {
    const longe = ['esfera', 'cilindro', 'cubo'].includes(forma);
    m.area = { id: 900 + nId, forma, tam: tamDe(en), cx: 0, cz: longe ? -distAlvo : 0, ox: 0, oz: 0, vx: 0, vz: -1, y: 0, dir: Math.PI, half: 1, dono: 'p1', cor: 0xff8a3a };
  } else if (!['Rage'].includes(en) && !/pessoal/.test(e.alcance || '')) m.alvos = [{ key: 'p2', x: 0, y: 0, z: -distAlvo }];
  return m;
}
// forma e tamanho das magias de área, pelos grimórios (o catálogo não guarda regra)
let REGRAS = {};
const formaDe = (en) => (REGRAS[en] || {}).forma, tamDe = (en) => (REGRAS[en] || {}).tam || 6;
async function lerRegras() {
  const [{ GRIMORIO_FEITICEIRO }, { MAGIAS_CLERIGO }] = await Promise.all([import('./area.js'), import('./dnd-dados.js')]);
  for (const x of [...GRIMORIO_FEITICEIRO, ...MAGIAS_CLERIGO]) if (!REGRAS[x.en] || x.forma) REGRAS[x.en] = { forma: x.forma, tam: x.tam };
}
function lancar(seed) { magias.limpar(); magias.receber(msgDe(magia, seed)); }

// ---- câmera
const vAlvo = new THREE.Vector3();
function poeCamera() {
  const h = heroi === 'Ghultok' ? 2.8 : heroi === 'Guy' ? 1.35 : 2.4, d = distAlvo;
  vAlvo.set(0, h * 0.6, -d * 0.45);
  const P = { tras: [2.2, h * 1.35, 5.2], frente: [1.5, h * 0.75, -4.5], lado: [9 + d * 0.35, h * 1.1, -d * 0.45], alto: [0.01, 14 + d * 0.6, -d * 0.45], alvo: [1.2, 2.2, -d - 3.5], olhos: [0, h * 0.93, -0.2], perto: [h * 0.55, h * 0.7, -h * 1.5] }[vista];
  cam.position.set(...P);
  if (vista === 'frente' || vista === 'perto') cam.lookAt(0, h * 0.55, 0); else if (vista === 'olhos') cam.lookAt(0, h * 0.8, -d); else if (vista === 'alvo') cam.lookAt(0, 1.4, 0); else cam.lookAt(vAlvo);
}
function resize() {
  const w = Math.max(1, innerWidth - SIDE), h = innerHeight;
  renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix();
}
addEventListener('resize', resize); resize();

// ---- um passo do mundo (o laço e a folha de quadros usam o mesmo)
function passo(dt) {
  wind.value += dt;
  if (conj) conj.mixer.update(dt); if (alvoC) alvoC.mixer.update(dt);
  magias.update(dt);
  poeCamera();
  const tr = magias.tremorCamera(dt); if (tr) cam.position.add(tr);
  scene.background.setHex(noite ? 0x05070e : 0x9ec6e4); scene.fog.color.copy(scene.background);
  night.render(scene, cam, noite ? 'noite' : 'manha', null, { amb: 0.06 });
  magias.desenhar(cam);
}
const relogio = new THREE.Timer(); let livre = true;
function loop() {
  requestAnimationFrame(loop);
  relogio.update(); const dt = Math.min(relogio.getDelta(), 0.1);
  medidor.quadro(dt);
  fpsEl.textContent = `${medidor.fps().toFixed(0)} FPS · pior ${(medidor.pior * 1000).toFixed(0)} ms · ${qualidade()} · ${magias.ativas()} no ar`;
  if (!livre || pausado) return;
  passo(dt * lento);
  if (repetir && !magias.ativas()) lancar();
}

/**
 * folha de quadros (testes): para o laço, lança a magia e grava quadros nos tempos pedidos, em cada vista.
 * Devolve [{ t, vista, url }]. tempos em segundos depois do lançamento (passo fixo de 1/30 s).
 */
window.__folha = async ({ en = magia, h = heroi, vistas = ['tras', 'lado'], tempos = [0.2, 0.6, 1.0, 1.4, 2.0, 3.0], noiteF = false, seed = 777, dist = distAlvo } = {}) => {
  livre = false;
  if (h !== heroi) await carregarHeroi(h);
  distAlvo = dist; posicionar(); noite = noiteF;
  if (magias.ligarEfk) await magias.ligarEfk();   // o contexto do Effekseer nasce na primeira magia; a folha espera por ele
  const out = [];
  for (const v of vistas) {
    vista = v; magia = en; magias.limpar(); conj.pararGesto && conj.pararGesto(0); conj.mixer.update(0.5);
    lancar(seed); let t = 0;
    for (const alvoT of tempos) {
      while (t + 1e-6 < alvoT) { passo(1 / 30); t += 1 / 30; }
      passo(0); out.push({ t: alvoT, vista: v, fase: (magias.vivos[0] || {}).fase || 'fim', url: renderer.domElement.toDataURL('image/jpeg', 0.82) });
    }
  }
  livre = true; return out;
};
window.__galeriaMagias = { lancar, carregarHeroi, get magias() { return magias; } };

(async () => {
  cat = await (await fetch('/assets/magias/catalogo.json', { cache: 'no-store' })).json();
  await Promise.all([lerRegras(), magias.carregar(), carregarAlvo()]);
  const q = new URLSearchParams(location.search);
  if (q.get('m')) magia = q.get('m');
  await carregarHeroi(q.get('h') || 'Kaira');
  $('g-titulo').textContent = 'Magias';
  loop();
  window.__ready = true;
})();
