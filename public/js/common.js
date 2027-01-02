// Código compartilhado entre a tela do mestre e a do jogador:
// carregamento dos modelos, construção do mapa 3D, entidades e rede.
import { buildCenario } from './cenario.js';
import { makeNPCs } from './npcs.js';
import { Carregando } from './carregando.js';
import { buildMesh as buildAreaMesh, disposeMesh as disposeAreaMesh, hits as areaHits, visibleParts } from './area.js';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { Terrain, biomeById } from './terreno.js';
import { makeLightToken, LUZES, LUZ_PESSOAL, M2U as LM2U } from './luzes.js';
import { toon, toonSoft, toonAnime, addRimSpec, addMascara, addOutline, glowTexture, wind } from './gfx.js';

export const G = 2;            // unidades de mundo por quadrado do grid
export const WALL_H = 4;       // altura das paredes do kit
export const WALL_HALF = 0.5;  // meia espessura da parede

// ---------------------------------------------------------------- catálogo
// url e scale: assets novos ficam em /assets/<categoria>/ e são exportados em metros (1 m = 4/3 de unidade)
export const M = 4 / 3;
export const HEROES = [
  { id: 'Kaira', nome: 'Kaira', url: '/assets/characters/kaira/char_kaira_modelo.glb', scale: M, hide: [] },
  // Guy: halfling clérigo, com 1 m de altura (os olhos da câmera em 1ª pessoa ficam mais baixos)
  // Ghult'ok: orc bárbaro, 2,1 m (olhos mais altos)
  { id: 'Ghultok', nome: "Ghult'ok", url: '/assets/characters/ghultok/char_ghultok.glb', scale: M, hide: [], eye: 2.05 },
  { id: 'Guy', nome: 'Guy', url: '/assets/characters/guy/char_guy.glb', scale: M, hide: [], eye: 1.15 },
  { id: 'Knight', nome: 'Cavaleiro', hide: ['1H_Sword_Offhand', 'Badge_Shield', 'Rectangle_Shield', 'Spike_Shield', '2H_Sword'] },
  { id: 'Barbarian', nome: 'Bárbaro', hide: ['1H_Axe_Offhand', 'Barbarian_Round_Shield', '1H_Axe', 'Mug'] },
  { id: 'Mage', nome: 'Mago', hide: ['Spellbook', 'Spellbook_open', '1H_Wand'] },
  { id: 'Rogue', nome: 'Ladino', hide: ['Knife_Offhand', '1H_Crossbow', '2H_Crossbow', 'Throwable'] },
  { id: 'Rogue_Hooded', nome: 'Ladino encapuzado', hide: ['Knife_Offhand', '1H_Crossbow', '2H_Crossbow', 'Throwable'] },
];
export const MONSTERS = [
  // size: quantos quadrados o monstro ocupa de cada lado (Enorme = 3); o servidor lê o mesmo número do manifest
  { id: 'Dragao_Negro', nome: 'Dragão do Véu Corrompido', url: '/assets/characters/dragao_negro/char_dragao_negro.glb', scale: M, size: 3, fly: 24 },
  // Kobold: Pequeno, 1,2 m; pernas digitígradas e cauda (fontes/blender/kobold_*.py)
  { id: 'Kobold', nome: 'Kobold', url: '/assets/characters/kobold/char_kobold.glb', scale: M },
  // Troll Corrompido: Grande (2 quadrados), 2,8 m; pelagem de musgo com ossos próprios que respiram (fontes/blender/troll_*.py)
  { id: 'Troll', nome: 'Troll Corrompido', url: '/assets/characters/troll/char_troll.glb', scale: M, size: 2 },
  // Luna: a mascote do grupo (golden retriever de armadura); a Kaira invoca. Andando, ela corre (galope).
  { id: 'Luna', nome: 'Luna', url: '/assets/characters/luna/char_luna.glb', scale: M, corre: true },
  // Tartaruga-dragão: Imensa (4 quadrados), ~10 m; nada (swim/swim_idle), boia com o casco fora d'água (boia = quanto
  // a origem do modelo fica abaixo da superfície, em m; fundo = água mínima para nadar) e solta um Sopro de Vapor
  // (fontes/blender/tartaruga_*.py). Livro dos Monstros 2024: anda 6 m, nada 15 m; anfíbia.
  { id: 'Tartaruga_Dragao', nome: 'Tartaruga-Dragão', url: '/assets/characters/tartaruga_dragao/char_tartaruga_dragao.glb', scale: M, size: 4,
    nado: { boia: 1.45, fundo: 1.9 }, anfibio: true,
    sopro: { nome: 'Sopro de Vapor', forma: 'cone', tam: 18, alcance: 0, fx: 'vapor', cor: 0x9fd6e6, recarga: '5–6',
      efeito: 'TR Con CD 19 · falha: 56 (16d6) fogo · sucesso: metade · debaixo d\'água não dá resistência' } },
  { id: 'Skeleton_Warrior', nome: 'Esqueleto guerreiro' },
  { id: 'Skeleton_Minion', nome: 'Esqueleto lacaio' },
  { id: 'Skeleton_Rogue', nome: 'Esqueleto ladino' },
  { id: 'Skeleton_Mage', nome: 'Esqueleto mago' },
];
export const PROPS = [
  { id: 'table_medium', nome: 'Mesa', r: 1.1 }, { id: 'table_long', nome: 'Mesa longa', r: 1.2 },
  { id: 'chair', nome: 'Cadeira', r: 0.5 }, { id: 'stool', nome: 'Banco', r: 0.4 },
  { id: 'barrel_large', nome: 'Barril grande', r: 0.9 }, { id: 'barrel_small', nome: 'Barril pequeno', r: 0.6 },
  { id: 'crates_stacked', nome: 'Caixotes', r: 1.0 }, { id: 'box_large', nome: 'Caixa', r: 0.8 },
  { id: 'chest', nome: 'Baú', r: 0.9 }, { id: 'chest_gold', nome: 'Baú com ouro', r: 0.9 },
  { id: 'bed_floor', nome: 'Cama de chão', r: 0.9 }, { id: 'bed_decorated', nome: 'Cama', r: 1.2 },
  { id: 'shelf_large', nome: 'Estante', r: 0.9 }, { id: 'keg', nome: 'Tonel', r: 0.8 },
  { id: 'pillar', nome: 'Pilar', r: 0.8 }, { id: 'column', nome: 'Coluna baixa', r: 0.4 },
  { id: 'rubble_large', nome: 'Entulho', r: 1.0 }, { id: 'torch_lit', nome: 'Tocha', r: 0.2 },
  { id: 'coin_stack_large', nome: 'Pilha de moedas', r: 0.4 }, { id: 'sword_shield', nome: 'Espada e escudo', r: 0.5 },
  { id: 'stairs', nome: 'Escada', r: 1.5 }, { id: 'banner_red', nome: 'Estandarte', r: 0.3 },
];
const COVER = new Set(['barrel_large', 'barrel_small', 'crates_stacked', 'box_large', 'shelf_large', 'keg', 'pillar', 'rubble_large']);
// versões alternativas que só aparecem na galeria (não na escolha de personagem)
export const ALT_CHARS = [
  { id: 'Kaira_script', nome: 'Kaira (feita por script)', url: '/assets/characters/kaira/char_kaira_script.glb', scale: M },
  { id: 'Kaira_Asas', nome: 'Kaira com asas (Revelação Celestial)', url: '/assets/characters/kaira/char_kaira_asas.glb', scale: M },
];
// quantos quadrados a criatura ocupa de cada lado (Média = 1, Enorme = 3)
export const sizeOf = (model) => { const m = MONSTERS.find((x) => x.id === model); return (m && m.size) || 1; };
const EXTRA_CHARS = new Map();   // modelos registrados em tempo de execução (NPCs dos mapas prontos)
export function registerChar(e) { EXTRA_CHARS.set(e.id, e); }
const findChar = (id) => HEROES.find((h) => h.id === id) || MONSTERS.find((m) => m.id === id) || ALT_CHARS.find((a) => a.id === id) || EXTRA_CHARS.get(id);
const CHAR_URL = (id) => {
  const e = findChar(id);
  return e && e.url ? e.url : `/assets/legacy/kaykit/chars/${id}.glb`;
};
const CHAR_SCALE = (id) => { const e = findChar(id); return (e && e.scale) || 1; };
// nomes de animação padronizados nos assets novos; os antigos continuam funcionando
export const ACT_CLIPS = {
  attack: ['1H_Melee_Attack_Chop', 'Spellcast_Shoot'], offhand: ['1H_Melee_Attack_Chop', 'Spellcast_Shoot'], opportunity: ['1H_Melee_Attack_Chop', 'Spellcast_Shoot'],
  magic: ['Spellcast_Shoot'], spell: ['Spellcast_Shoot'],
  mordida: ['attack'], latido: ['bark'],   // Luna
  lendaria: ['1H_Melee_Attack_Chop', 'Spellcast_Shoot'],   // ação lendária (efeito, área ou magia)
};
// heróis com mais de um golpe (1.3 das magias): attack, attack2, attack3 se alternam pelo número do golpe que o
// servidor manda (igual em todas as telas); quem declarou Fúria usa attack_furia. Sem esses clipes, nada muda.
export function golpeDe(c, clips, m) {
  if (!m || !m.golpe || clips[0] !== '1H_Melee_Attack_Chop' || !c.has('attack2')) return clips;
  if (m.furia && c.has('attack_furia')) return ['attack_furia', ...clips];
  const seq = ['attack', 'attack2', 'attack3'].filter((n) => c.has(n));
  return [seq[(m.golpe - 1) % seq.length], ...clips];
}
const CLIP_ALIAS = {
  Fly: 'fly', Fly_Idle: 'fly_idle', Idle_Air: 'fly_idle', Idle: 'idle', Walking_A: 'walk', Running_A: 'run', Hit_A: 'hit', Death_A: 'death', Spellcast_Shoot: 'cast', '1H_Melee_Attack_Chop': 'attack' };
const propRadius = (id) => (PROPS.find((p) => p.id === id) || { r: 0.7 }).r;

// ---------------------------------------------------------------- modelos
const loader = new GLTFLoader();
const cache = new Map();
export function loadGLB(url) {
  if (!cache.has(url)) cache.set(url, loader.loadAsync(url, Carregando.onProgress(url)));
  return cache.get(url);
}
const matCache = new Map();
// Material em faixas de luz (estilo anime) no lugar do PBR do arquivo; também é mais leve em celular.
// Aproveita do arquivo: cor, textura, normal map, emissão, transparência e lado duplo.
// Propriedades extras gravadas no material do GLB (extras): ramp 'soft', rim, spec, specSize, noOutline.
function lambert(src) {
  if (!matCache.has(src)) {
    const ex = src.userData || {};
    const o = { map: src.map || null, color: src.color ? src.color.clone() : 0xffffff, side: src.side };
    if (src.normalMap) { o.normalMap = src.normalMap; o.normalScale = src.normalScale.clone(); }
    if (src.emissiveMap || (src.emissive && src.emissive.getHex())) { o.emissive = src.emissive.clone(); o.emissiveMap = src.emissiveMap || null; o.emissiveIntensity = src.emissiveIntensity; }
    if (src.transparent) { o.transparent = true; o.opacity = src.opacity; o.depthWrite = false; }
    if (src.alphaTest) o.alphaTest = src.alphaTest;
    if (src.vertexColors) o.vertexColors = true;
    const m = (ex.ramp === 'anime' ? toonAnime : ex.ramp === 'soft' ? toonSoft : toon)(o);
    addRimSpec(m, { rim: ex.rim || 0, spec: ex.spec || 0, specSize: ex.specSize || 0.9 });
    if (ex.mascara) addMascara(m, src.metalnessMap || src.roughnessMap);
    m.userData.noOutline = !!ex.noOutline || !!src.transparent || !!src.alphaTest;
    if (ex.outline) m.userData.outline = ex.outline;
    m.name = src.name;
    matCache.set(src, m);
  }
  return matCache.get(src);
}
function simplify(root) {
  root.traverse((o) => {
    if (o.isMesh) {
      o.material = Array.isArray(o.material) ? o.material.map(lambert) : lambert(o.material);
      o.frustumCulled = !o.isSkinnedMesh; // esqueleto animado sai da caixa original
    }
  });
  return root;
}

let _Celestial = null;   // revelacao.js importa este módulo; carrega sob demanda para não criar ciclo
export async function makeCharacter(model) {
  const gltf = await loadGLB(CHAR_URL(model));
  const obj = simplify(SkeletonUtils.clone(gltf.scene));
  obj.scale.multiplyScalar(CHAR_SCALE(model));
  const hero = HEROES.find((h) => h.id === model);
  if (hero) obj.traverse((o) => { if (hero.hide.includes(o.name)) o.visible = false; });
  addOutline(obj);
  const mixer = new THREE.AnimationMixer(obj);
  let current = null, currentName = '', locked = false, wanted = 'Idle';
  const extras = [];   // clipes carregados depois do modelo (gestos das magias: char_<herói>_gestos.glb)
  const find = (n) => THREE.AnimationClip.findByName(gltf.animations, n) || THREE.AnimationClip.findByName(gltf.animations, CLIP_ALIAS[n] || '') || THREE.AnimationClip.findByName(extras, n);
  // passo (1.3 das magias): os heróis trazem no GLB a velocidade do pé de apoio de "walk" e "run" (m/s, extras do
  // esqueleto). Com a velocidade real (mover), o jogo escolhe o clipe mais perto e acerta o ritmo, para o pé não
  // escorregar. Quem não tem "passo" (monstros, NPCs, Luna, kit antigo) continua como antes.
  let passo = null; obj.traverse((o) => { if (!passo && o.userData && o.userData.passo) passo = o.userData.passo; });
  let vel = -1, velS = 0;
  function mover(v, dt) { if (!passo) return; velS += (v - velS) * Math.min(1, dt * 10); vel = velS; }
  function ritmo(name) {
    if (!passo || vel < 0 || (name !== 'Walking_A' && name !== 'Running_A')) return name;
    const k = obj.scale.x, w = (passo.walk || 0) * k, r = (passo.run || 0) * k;
    if (!w && !r) return name;
    let nome = name;
    if (w && r) {   // o clipe cujo passo fica mais perto da velocidade; a folga evita ficar trocando
      const dw = Math.abs(Math.log(Math.max(vel, 0.05) / w)) - (currentName === 'Walking_A' ? 0.1 : 0);
      const dr = Math.abs(Math.log(Math.max(vel, 0.05) / r)) - (currentName === 'Running_A' ? 0.1 : 0);
      nome = dr < dw ? 'Running_A' : 'Walking_A';
    }
    return nome;
  }
  function ajustaRitmo() {
    if (!passo || vel < 0 || !current || (currentName !== 'Walking_A' && currentName !== 'Running_A')) return;
    const nat = (currentName === 'Running_A' ? passo.run : passo.walk) * obj.scale.x;
    if (nat > 0) current.timeScale = Math.min(1.5, Math.max(0.65, vel / nat));
  }
  function play(name) {
    name = ritmo(name);
    wanted = name;
    if (locked || name === currentName) { if (!locked) ajustaRitmo(); return; }
    const clip = find(name) || find('Idle');
    if (!clip) return;
    const next = mixer.clipAction(clip);
    next.reset().play();
    if (current) current.crossFadeTo(next, 0.25, false);
    current = next; currentName = name;
    ajustaRitmo();
  }
  // toca um clipe uma vez (ataque, magia, dano) e volta ao que o jogo pedir depois; com hold, fica parado no fim (morte)
  function once(names, hold = false) {
    pararGesto(0.08);   // dano, morte: o gesto da magia acaba na hora
    if (/hit|death/i.test(String([].concat(names)[0])) && api.aoInterromper) api.aoInterromper();   // e a magia que ainda não saiu
    const clip = [].concat(names).map(find).find(Boolean);
    if (!clip) return false;
    const next = mixer.clipAction(clip);
    next.reset(); next.setLoop(THREE.LoopOnce, 1); next.clampWhenFinished = true; next.play();
    if (current && current !== next) current.crossFadeTo(next, 0.15, false);
    current = next; currentName = clip.name; locked = true;
    if (!hold) {
      const done = (ev) => {
        if (ev.action !== next) return;
        mixer.removeEventListener('finished', done);
        locked = false; const w = wanted; currentName = ''; play(w);
      };
      mixer.addEventListener('finished', done);
    }
    return true;
  }
  // ---- camadas (magias): o gesto toca por cima do que o corpo já está fazendo.
  // 'tronco': só a coluna para cima (Spine e tudo o que pende dela: braços, mãos, cabeça, cabelo, mangas); as pernas
  // continuam andando, nadando ou voando. 'corpo': o clipe inteiro (magias fortes, com o personagem parado).
  // O peso alto faz o gesto mandar nos ossos dele sem desligar o clipe de baixo; ao fim, ele sai devagar.
  const PESO_GESTO = 14;
  let tronco = null, gestoAtual = null;
  function ossosTronco() {
    if (tronco) return tronco;
    tronco = new Set(); const sp = obj.getObjectByName('Spine');
    if (sp) sp.traverse((o) => tronco.add(o.name));
    return tronco;
  }
  const mascaras = new Map();
  function clipTronco(clip) {
    if (!mascaras.has(clip)) {
      const T = ossosTronco();
      const tr = clip.tracks.filter((k) => T.has(k.name.slice(0, k.name.lastIndexOf('.'))));
      mascaras.set(clip, new THREE.AnimationClip(clip.name + '#tronco', clip.duration, tr.length ? tr : clip.tracks));
    }
    return mascaras.get(clip);
  }
  function gesto(nome, { camada = 'tronco', entra = 0.12, velocidade = 1 } = {}) {
    let clip = find(nome); if (!clip) return null;
    if (camada !== 'corpo') clip = clipTronco(clip);
    pararGesto(0.06);
    const a = mixer.clipAction(clip);
    a.reset(); a.setLoop(THREE.LoopOnce, 1); a.clampWhenFinished = true; a.timeScale = velocidade;
    a.weight = PESO_GESTO; a.fadeIn(entra); a.play();
    gestoAtual = a;
    return a;
  }
  function pararGesto(sai = 0.25) { if (gestoAtual) { const a = gestoAtual; gestoAtual = null; a.fadeOut(sai); setTimeout(() => { if (gestoAtual !== a) a.stop(); }, sai * 1000 + 60); } }
  mixer.addEventListener('finished', (ev) => { if (ev.action === gestoAtual) pararGesto(0.28); });
  async function carregarGestos(url) {
    try { const g = await loadGLB(url); for (const a of g.animations) if (!extras.some((x) => x.name === a.name)) extras.push(a); return true; }
    catch (e) { console.warn('[magias] gestos não carregaram', url, e.message); return false; }
  }
  play('Idle');
  mixer.update(Math.random() * 3); // dessincroniza os idles
  const corre = !!(MONSTERS.find((m) => m.id === model) || {}).corre;   // quadrúpede: anda correndo
  // nado: com os clipes swim/swim_idle, a origem do modelo vai para a superfície da água (o pescoço fica na linha
  // d'água; ver fontes/blender/heroi_v2.py). pescoco = água mínima para nadar (abaixo disso, anda no fundo)
  let nado = null;
  if (find('swim')) {
    const cat = findChar(model) || {}, nd = cat.nado || {};
    obj.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(obj), alt = Math.max(0.5, box.max.y - box.min.y);
    nado = { pescoco: nd.fundo !== undefined ? nd.fundo * M : alt * 0.8, boia: (nd.boia || 0) * M, altura: alt };
  }
  const api = { obj, mixer, play, once, mover, estado: () => currentName, corre, nado, has: (n) => !!find(n), clips: gltf.animations.map((a) => a.name), gesto, pararGesto, carregarGestos, gestoAtivo: () => gestoAtual, model };
  return api;
}

export async function makeProp(model) {
  const gltf = await loadGLB(`/assets/legacy/kaykit/dungeon/${model}.glb`);
  return simplify(gltf.scene.clone(true));
}

export function makeLabel(text, color = '#ffffff') {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 64;
  const g = c.getContext('2d');
  g.font = 'bold 30px system-ui, sans-serif';
  g.textAlign = 'center'; g.textBaseline = 'middle';
  g.lineWidth = 6; g.strokeStyle = 'rgba(0,0,0,.85)';
  g.strokeText(text, 128, 32); g.fillStyle = color; g.fillText(text, 128, 32);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthTest: false, fog: false, transparent: true }));
  s.scale.set(3, 0.75, 1);
  s.renderOrder = 10;
  return s;
}

// animação conforme o estado: no ar usa os clipes de voo, se o modelo tiver (o dragão tem); sem eles, paira parado
export function animFor(c, air, moving, swim = false) {
  if (swim && c.has('swim')) return moving ? 'swim' : 'swim_idle';   // nadando (heróis e a tartaruga-dragão)
  if (air) return c.has('Fly') ? (moving ? 'Fly' : 'Fly_Idle') : 'Idle';
  return moving ? (c.corre ? 'Running_A' : 'Walking_A') : 'Idle';
}

// marca de quem está voando: sombra no chão, fio até o corpo e, na tela do mestre, a altura em metros
const AIR_SHADOW = new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.35, depthWrite: false });
const AIR_LINE = new THREE.MeshBasicMaterial({ color: 0x9fe8ff, transparent: true, opacity: 0.55, depthWrite: false });
function makeAirMark(size = 1) {
  const g = new THREE.Group();
  const sh = new THREE.Mesh(new THREE.CircleGeometry(size > 1 ? size * 0.9 : 0.7, 28), AIR_SHADOW);
  sh.rotation.x = -Math.PI / 2; sh.position.y = 0.04; g.add(sh);
  const line = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 1, 6), AIR_LINE);
  line.position.y = 0.5; g.add(line);
  g.userData = { line, shadow: sh, label: null, txt: '' };
  return g;
}
export function updateAirMark(owner, scene, x, z, alt, topDown, size, gy = 0) {
  const on = alt > 0.15;
  if (!owner.air && !on) return;
  if (!owner.air) { owner.air = makeAirMark(size); scene.add(owner.air); }
  const m = owner.air, u = m.userData;
  m.visible = on; if (!on) return;
  m.position.set(x, gy, z);
  u.line.visible = !topDown; u.line.scale.y = Math.max(0.01, alt); u.line.position.y = alt / 2;
  u.shadow.material.opacity = 0.35;
  const txt = '▲ ' + (Math.round((alt / (4 / 3)) * 2) / 2).toLocaleString('pt-BR') + ' m';
  if (txt !== u.txt) {
    u.txt = txt;
    if (u.label) { u.label.material.map.dispose(); u.label.removeFromParent(); }
    u.label = makeLabel(txt, '#9fe8ff'); m.add(u.label);
  }
  u.label.position.y = topDown ? 6.2 : alt + 0.4;
  u.label.scale.set(topDown ? 4.2 : 2.4, topDown ? 1.05 : 0.6, 1);
}

// ---------------------------------------------------------------- mapa 3D
class Kit {
  constructor() { this.batches = new Map(); }
  add(name, matrix) {
    if (!this.batches.has(name)) this.batches.set(name, []);
    this.batches.get(name).push(matrix.clone());
  }
  async flush(group) {
    const tmp = new THREE.Matrix4();
    await Promise.all([...this.batches].map(async ([name, mats]) => {
      const gltf = await loadGLB(`/assets/legacy/kaykit/dungeon/${name}.glb`);
      gltf.scene.updateMatrixWorld(true);
      gltf.scene.traverse((o) => {
        if (!o.isMesh) return;
        const im = new THREE.InstancedMesh(o.geometry, lambert(o.material), mats.length);
        mats.forEach((m, i) => im.setMatrixAt(i, tmp.multiplyMatrices(m, o.matrixWorld)));
        im.instanceMatrix.needsUpdate = true;
        group.add(im);
      });
    }));
  }
}

function mulberry(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

const _p = new THREE.Vector3(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _m = new THREE.Matrix4();
const Y = new THREE.Vector3(0, 1, 0);
function trs(x, y, z, ry, sx = 1, sy = 1, sz = 1) {
  return _m.compose(_p.set(x, y, z), _q.setFromAxisAngle(Y, ry), _s.set(sx, sy, sz));
}

// Constrói o cenário a partir do mapa normalizado pelo servidor.
// Retorna { group, segments, doors, lights, bounds }.
export async function buildWorld(map, { topDown = false } = {}) {
  // mapa pronto com relevo: o cenário inteiro vem pronto da pasta do mapa
  if (map.cenario) {
    const c = await buildCenario(map, { topDown });
    const lights = (map.lights || []).map((l) => ({ x: l.x * G, z: l.y * G, y: c.groundAt(l.x * G, l.y * G) + 2.2, color: new THREE.Color(l.color), range: Math.max(6, l.range * G), intensity: l.intensity }));
    return { ...c, lights, imageFloor: false };
  }
  const group = new THREE.Group();
  const kit = new Kit();
  const rnd = mulberry(1234);
  const W = map.w * G, H = map.h * G;

  // ---- paredes: cada trecho é preenchido com peças do kit esticadas para caber
  const segments = [];
  const verts = new Map();
  const vkey = (x, z) => `${Math.round(x * 20)},${Math.round(z * 20)}`;
  const addVert = (x, z, dx, dz) => {
    const k = vkey(x, z);
    if (!verts.has(k)) verts.set(k, { x, z, dirs: [] });
    verts.get(k).dirs.push([dx, dz]);
  };
  for (const w of map.walls) {
    const x1 = w[0] * G, z1 = w[1] * G, x2 = w[2] * G, z2 = w[3] * G;
    const L = Math.hypot(x2 - x1, z2 - z1);
    if (L < 0.05) continue;
    segments.push({ x1, z1, x2, z2 });
    const dx = (x2 - x1) / L, dz = (z2 - z1) / L;
    addVert(x1, z1, dx, dz); addVert(x2, z2, -dx, -dz);
    const ry = -Math.atan2(dz, dx);
    const halves = Math.max(1, Math.round(L / 2));
    const s = L / (halves * 2);
    let done = 0; // em "metades" (2 unidades cada)
    while (done < halves) {
      if (halves - done >= 2) {
        const c = (done + 1) * 2 * s; // centro da peça inteira
        kit.add(rnd() < 0.1 ? 'wall_cracked' : 'wall', trs(x1 + dx * c, 0, z1 + dz * c, ry, s));
        done += 2;
      } else {
        const a = done * 2 * s; // a meia parede começa na origem e segue em +x
        kit.add('wall_half', trs(x1 + dx * a, 0, z1 + dz * a, ry, s));
        done += 1;
      }
    }
  }
  // pilares nas pontas e quinas, para esconder as emendas
  for (const v of verts.values()) {
    let need = v.dirs.length !== 2;
    if (!need) {
      const [a, b] = v.dirs;
      need = Math.abs(a[0] * b[1] - a[1] * b[0]) > 0.3 || a[0] * b[0] + a[1] * b[1] > 0;
    }
    if (need) kit.add('pillar', trs(v.x, 0, v.z, 0, 0.8, 1, 0.8));
  }

  // ---- chão: o terreno pintável cuida do piso; aqui só a imagem do mapa, quando o mestre escolhe usá-la
  const imageFloor = map.floorMode === 'image' && map.hasImage;
  if (imageFloor) {
    const tex = await new THREE.TextureLoader().loadAsync('/api/map-image?v=' + map.version);
    tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(W, H), new THREE.MeshLambertMaterial({ map: tex }));
    floor.rotation.x = -Math.PI / 2; floor.position.set(W / 2, 0.05, H / 2);
    group.add(floor);
  }
  await kit.flush(group);

  // ---- portas
  const doorGltf = await loadGLB('/assets/legacy/kaykit/dungeon/wall_doorway.glb');
  let doorSrc = null;
  doorGltf.scene.traverse((o) => { if (o.name === 'wall_doorway_door') doorSrc = o; });
  const doorBox = new THREE.Box3();
  if (doorSrc) {
    const probe = doorSrc.clone(true); probe.position.set(0, 0, 0); probe.rotation.set(0, 0, 0); probe.updateMatrixWorld(true);
    doorBox.setFromObject(probe);
  }
  const stone = new THREE.MeshLambertMaterial({ color: 0x5d6068 });
  const doors = map.doors.map((d, i) => {
    const x1 = d.x1 * G, z1 = d.y1 * G, x2 = d.x2 * G, z2 = d.y2 * G;
    const L = Math.hypot(x2 - x1, z2 - z1) || 1;
    const dx = (x2 - x1) / L, dz = (z2 - z1) / L;
    const pivot = new THREE.Group();
    pivot.position.set(x1, 0, z1);
    const base = -Math.atan2(dz, dx);
    pivot.rotation.y = base;
    const DOOR_H = 3;
    if (doorSrc) {
      const leaf = simplify(doorSrc.clone(true));
      leaf.rotation.set(0, 0, 0);
      const dw = doorBox.max.x - doorBox.min.x || 1, dh = doorBox.max.y - doorBox.min.y || 1;
      const sx = L / dw;
      leaf.scale.set(sx, DOOR_H / dh, 1);
      leaf.position.set(-doorBox.min.x * sx, -doorBox.min.y * (DOOR_H / dh), 0);
      pivot.add(leaf);
    }
    // verga de pedra sobre a porta
    const lintel = new THREE.Mesh(new THREE.BoxGeometry(L, WALL_H - DOOR_H, 1), stone);
    lintel.position.set((x1 + x2) / 2, DOOR_H + (WALL_H - DOOR_H) / 2, (z1 + z2) / 2);
    lintel.rotation.y = base;
    group.add(pivot, lintel);
    return { i, x1, z1, x2, z2, mx: (x1 + x2) / 2, mz: (z1 + z2) / 2, pivot, base, closed: true, angle: 0 };
  });

  // ---- luzes do mapa: uma chama visível para cada uma; as luzes de verdade vêm de um conjunto fixo
  const lights = map.lights.map((l) => ({ x: l.x * G, z: l.y * G, color: new THREE.Color(l.color), range: Math.max(6, l.range * G), intensity: l.intensity }));
  if (lights.length && !topDown) {
    const flames = new THREE.InstancedMesh(new THREE.SphereGeometry(0.14, 8, 6), new THREE.MeshBasicMaterial({ fog: false }), lights.length);
    lights.forEach((l, i) => { flames.setMatrixAt(i, trs(l.x, 2.6, l.z, 0)); flames.setColorAt(i, l.color); });
    group.add(flames);
    for (const l of lights) { // halo em volta de cada chama
      const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture(), color: l.color, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0.8 }));
      halo.position.set(l.x, 2.6, l.z); halo.scale.setScalar(2.6); group.add(halo);
    }
  }
  // ---- terreno
  const tilePiece = async (name) => {
    const gltf = await loadGLB(`/assets/legacy/kaykit/dungeon/${name}.glb`);
    gltf.scene.updateMatrixWorld(true);
    let found = null;
    gltf.scene.traverse((o) => { if (o.isMesh && !found) found = { geometry: o.geometry, material: lambert(o.material), matrix: o.matrixWorld.clone() }; });
    return found;
  };
  const tiles = { large: await tilePiece('floor_tile_large'), small: await tilePiece('floor_tile_small') };
  const terrain = new Terrain({ W: Math.ceil(map.w), H: Math.ceil(map.h), segments, doors, topDown, tiles });
  const tr = map.terrain || {};
  terrain.set(tr.cells, tr.biome, { imageFloor, spawn: map.spawn });
  group.add(terrain.group);
  return { group, segments, doors, lights, terrain, imageFloor, bounds: { w: W, h: H }, groundAt: () => 0, standAt: () => 0, waterAt: () => -Infinity };
}

export function disposeGroup(group) {
  group.traverse((o) => {
    if (o.isInstancedMesh) o.dispose();
    if (o.geometry && (o.geometry.type === 'PlaneGeometry' || o.geometry.type === 'BoxGeometry' || o.geometry.type === 'SphereGeometry')) o.geometry.dispose();
  });
  group.removeFromParent();
}

// ---------------------------------------------------------------- sessão
// Mantém a cena sincronizada com o servidor (mapa, portas, monstros, objetos, jogadores).
// criaturas no mapa para as áreas de magia (self: posição local de quem está jogando, mais nova que a do servidor)
export function areaCreatures(s, self) {
  const out = [];
  for (const p of s.players.values()) {
    const d = p.data; if (d.off) continue;
    const me = self && self.key === 'p' + d.id;
    out.push({ key: 'p' + d.id, name: d.name, x: me ? self.x : d.x, z: me ? self.z : d.z, size: 1, ally: true });
  }
  for (const e of s.ents.values()) {
    const d = e.data; if (d.kind !== 'monster') continue;
    const it = s.combat.list.find((x) => x.kind === 'monster' && x.ref === d.id);
    const mon = MONSTERS.find((m) => m.id === d.model);
    const me = self && self.key === 'm' + d.id;
    out.push({ key: 'm' + d.id, name: it ? it.name : mon ? mon.nome : d.model, x: me ? self.x : d.x, z: me ? self.z : d.z, size: sizeOf(d.model), ally: !!d.dono });
  }
  return out;
}
export class Session {
  constructor({ scene, role, topDown = false, hello = {}, on = {}, cam = null, preparar = null, magias = null }) {
    if (preparar) on.preparar = preparar;
    if (magias) on.magias = magias;   // carrega as magias (magias-fx.js) na tela de carregamento
    this.cam = cam;   // câmera de quem olha (NPCs longe não atualizam a animação)
    this.scene = scene; this.role = role; this.topDown = topDown; this.hello = hello; this.on = on;
    this.world = null; this.map = null; this.mapVersion = 0;
    this.ents = new Map(); this.players = new Map();
    this.doorState = []; this.frozen = false; this.myId = 0; this.connected = false;
    this.combat = { active: false, list: [], cur: null, round: 0 }; this.turnUsed = 0; this.kicked = false; this.fichas = {}; this.mesa = { modo: 'cena' }; this.rotas = []; this.imagens = [];
    this.lightPool = [];
    this.aoes = new Map(); this._hitRings = []; this._aoeTimer = 0;
    if (!topDown) {
      for (let i = 0; i < 5; i++) {
        const l = new THREE.PointLight(0xffb066, 0, 16, 1.6);
        l.position.set(0, 2.6, 0); scene.add(l); this.lightPool.push(l);
      }
    }
    this._lightTimer = 0;
    this.connect();
  }

  connect() {
    const proto = location.protocol === 'https:' ? 'wss' : 'ws';
    const ws = new WebSocket(`${proto}://${location.host}`);
    this.ws = ws;
    ws.onopen = () => {
      this.connected = true;
      ws.send(JSON.stringify({ t: 'hello', role: this.role, ...(typeof this.hello === 'function' ? this.hello() : this.hello) }));
      this.on.status && this.on.status(true);
    };
    ws.onclose = () => {
      this.connected = false;
      this.on.status && this.on.status(false);
      if (!this.kicked) setTimeout(() => this.connect(), 1500);
    };
    ws.onmessage = (ev) => { try { this.handle(JSON.parse(ev.data)); } catch (e) { console.error(e); } };
  }
  send(msg) { if (this.ws && this.ws.readyState === 1) this.ws.send(JSON.stringify(msg)); }

  async handle(m) {
    switch (m.t) {
      case 'init':
        this.myId = m.id; this.frozen = m.frozen; this.doorState = m.doors;
        if (m.agora) this.clockOff = m.agora - Date.now();   // relógio do servidor (rotina dos NPCs igual em todas as telas)
        if (m.aoes) this.syncAoes(m.aoes);
        this.syncEnts(m.ents); this.syncPlayers(m.players);
        // avisa a tela antes de carregar o mapa: mensagens que chegam durante a carga não podem ser desfeitas depois
        this.on.init && this.on.init(m);
        if ('cine' in m && this.on.cineEstado) this.on.cineEstado(m.cine);
        this.on.frozen && this.on.frozen(this.frozen);
        this.magiasIniciais = m.magias || [];   // magias que duram (quem entrou no meio): a tela toca depois do mapa
        if (m.version !== this.mapVersion) await this.loadMap();
        else { this.applyDoors(true); if (this.magiasIniciais.length && this.on.magiasTardias) this.on.magiasTardias(); }   // fase 2: mapa já carregado, as magias que duram chegam mesmo assim
        break;
      case 'map':
        this.doorState = m.doors; this.syncEnts(m.ents);
        await this.loadMap();
        break;
      case 'ent': this.upsertEnt(m.ent); this.on.ents && this.on.ents(m.ent); break;
      case 'ent_del': this.removeEnt(m.id); this.on.ents && this.on.ents(); break;
      case 'players': this.turnUsed = m.tu || 0; this.syncPlayers(m.list); break;
      case 'combat': this.combat = m; this.on.combat && this.on.combat(m); break;
      case 'clog': this.animateAct(m); this.on.clog && this.on.clog(m); break;
      case 'cfx': this.on.cfx && this.on.cfx(m.fx, m); break;
      case 'canhoes': this.canhoes = m.list || []; this.on.canhoes && this.on.canhoes(m); break;
      case 'lend_oferta': this.on.lendOferta && this.on.lendOferta(m); break;
      case 'lend_fim_oferta': this.on.lendFimOferta && this.on.lendFimOferta(m); break;
      case 'kicked': this.kicked = true; this.on.kicked && this.on.kicked(); break;
      case 'door':
        this.doorState[m.i] = m.closed;
        if (this.world && this.world.doors[m.i]) this.world.doors[m.i].closed = m.closed;
        break;
      case 'terrain': this.setTerrain(m.terrain); break;
      case 'frozen': this.frozen = m.on; this.on.frozen && this.on.frozen(m.on); break;
      case 'teleport': this.on.teleport && this.on.teleport(m); break;
      case 'pteleport': this.on.pteleport && this.on.pteleport(m); break;
      case 'oa': this.on.oa && this.on.oa(m); break;
      case 'deny': this.on.deny && this.on.deny(m.msg); break;
      case 'aoes': this.syncAoes(m.list); break;
      case 'fichas': this.fichas = m.fichas || {}; this.on.fichas && this.on.fichas(this.fichas); break;
      case 'folego': this.folego = m.f || {}; this.on.folego && this.on.folego(this.folego); break;   // fôlego debaixo d'água (por herói)
      case 'folego_aviso': this.on.folegoAviso && this.on.folegoAviso(m); break;
      case 'mesa': this.mesa = m; this.on.mesa && this.on.mesa(m); break;
      case 'rotas': this.rotas = m.list || []; this.on.rotas && this.on.rotas(this.rotas); break;
      case 'ping': this.on.ping && this.on.ping(m); break;
      case 'navio_pv': this.navio = m; this.on.navioPV && this.on.navioPV(m); break;           // só o mestre recebe
      case 'magia_fx': this.on.magia && this.on.magia(m); break;                                 // magias animadas (magias-fx.js)
      case 'magia_fim': this.on.magiaFim && this.on.magiaFim(m); break;
      case 'cine_fx': this.on.cineFx && this.on.cineFx(m); break;             // cinemática fora de magia_fx (Revelação Celestial)
      case 'cine_estado': this.on.cineEstado && this.on.cineEstado(m.on); break;   // o mestre ligou/desligou as cinemáticas
      case 'navio_ataque': this.on.navioAtaque && this.on.navioAtaque(m); break;
      case 'navio_dano': case 'navio_reparo': this.on.navio && this.on.navio(m); break;
      case 'traco': this.on.traco && this.on.traco(m); break;
      case 'imagens': this.imagens = m.list || []; this.on.imagens && this.on.imagens(this.imagens); break;
      case 'fx': this.on.fx && this.on.fx(m); break;
      case 'spawn': if (this.map) this.map.spawn = m.spawn; this.on.spawn && this.on.spawn(m.spawn); break;
    }
  }

  async loadMap() {
    const token = (this._mapToken = (this._mapToken || 0) + 1);
    const tk = Carregando.inicio(this.map ? this.map.name : '');
    try { await this._loadMap(token, tk); }
    catch (e) {
      console.error('mapa não carregou', e);
      if (token === this._mapToken) Carregando.erro('Não deu para carregar o mapa (' + (e && e.message ? e.message : e) + ').', () => this.loadMap());
    }
  }
  async _loadMap(token, tk) {
    Carregando.etapa('mapa');
    const map = await (await fetch('/api/map', { cache: 'no-store' })).json();
    Carregando.setTitulo(map.name || 'Mapa'); Carregando.etapa('arquivos');
    const world = await buildWorld(map, { topDown: this.topDown });
    if (world.npcSpec) {
      Carregando.etapa('npcs');   // NPCs que vivem no mapa pronto (andam e param pela rotina, no relógio do servidor)
      try {
        world.npcs = await makeNPCs(world.npcSpec, world, { makeCharacter, makeLabel, registerChar, M, rotulos: this.topDown });
        world.group.add(world.npcs.group);
      } catch (e) { console.warn('NPCs não carregaram', e); }
    }
    if (token !== this._mapToken) { world.terrain.dispose(); disposeGroup(world.group); return; }
    if (this.world) { this.world.terrain.dispose(); disposeGroup(this.world.group); }
    this.map = map; this.mapVersion = map.version; this.world = world;
    this.scene.add(world.group);
    this.applyDoors(true);
    this._lightTimer = 0;
    this.on.map && this.on.map(map, world);
    this.on.atmos && this.on.atmos(biomeById(map.terrain && map.terrain.biome));
    // compila os materiais antes de tirar a tela (senão o primeiro quadro trava)
    if (this.on.magias) { Carregando.etapa('magias'); try { await this.on.magias((f) => Carregando.parcial(f)); } catch (e) { /* segue sem as magias */ } }
    Carregando.etapa('preparar');
    if (this.on.preparar) { try { await this.on.preparar(); } catch (e) { /* segue sem pré-compilar */ } }
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));   // a cena já desenhada atrás
    Carregando.fim(tk);
  }

  // troca o terreno sem reconstruir paredes e portas
  setTerrain(terrain) {
    if (!this.map || !this.world) return;
    const changedBiome = !this.map.terrain || this.map.terrain.biome !== terrain.biome;
    this.map.terrain = terrain;
    this.world.terrain.set(terrain.cells, terrain.biome, { imageFloor: this.world.imageFloor, spawn: this.map.spawn });
    if (changedBiome) this.on.atmos && this.on.atmos(biomeById(terrain.biome));
    this.on.terrain && this.on.terrain(terrain);
  }

  applyDoors(snap) {
    if (!this.world) return;
    this.world.doors.forEach((d, i) => {
      d.closed = this.doorState[i] !== false;
      if (snap) { d.angle = d.closed ? 0 : 1; d.pivot.rotation.y = d.base + d.angle * 1.75; }
    });
  }

  // ---- monstros e objetos
  syncEnts(list) {
    const ids = new Set(list.map((e) => e.id));
    for (const id of [...this.ents.keys()]) if (!ids.has(id)) this.removeEnt(id);
    list.forEach((e) => this.upsertEnt(e));
    this.on.ents && this.on.ents();
  }
  upsertEnt(data) {
    let e = this.ents.get(data.id);
    if (e && e.data.model !== data.model) { this.removeEnt(data.id); e = null; }
    if (!e) {
      e = { data: { ...data }, holder: new THREE.Group(), char: null, radius: 0.6 };
      this.ents.set(data.id, e);
      this.scene.add(e.holder);
      const done = (obj) => { if (this.ents.get(data.id) === e) e.holder.add(obj); };
      if (data.kind === 'monster' && this.topDown) {
        // na vista de cima, um disco vermelho ajuda a achar o monstro
        const sz = sizeOf(data.model), r0 = sz > 1 ? sz - 0.25 : 0.62, r1 = sz > 1 ? sz : 0.8;
        const disc = new THREE.Mesh(new THREE.RingGeometry(r0, r1, sz > 1 ? 4 : 28, 1, Math.PI / 4), new THREE.MeshBasicMaterial({ color: data.dono ? 0x6fe39a : 0xff5a4a, depthTest: false }));   // verde: criatura de um jogador (Luna)
        disc.rotation.x = -Math.PI / 2; disc.position.y = 4.1; disc.renderOrder = 3; e.holder.add(disc);
      }
      if (data.kind === 'monster') makeCharacter(data.model).then((c) => { e.char = c; done(c.obj); }).catch(console.error);
      else if (data.kind === 'luz') done(makeLightToken(data.model, { top: this.topDown }));
      else makeProp(data.model).then(done).catch(console.error);
    }
    const fresh = !e.seen; e.seen = true;
    Object.assign(e.data, data);
    const size = data.kind === 'monster' ? sizeOf(data.model) : 1;
    e.size = size;
    e.radius = (data.kind === 'monster' ? (size > 1 ? size * 0.85 : 0.6) : data.kind === 'luz' ? 0.2 : propRadius(data.model)) * data.scale;
    // monstro andando (visão do monstro) desliza até a posição; o resto vai direto
    if (fresh || !data.mv || this.topDown) { e.holder.position.set(data.x, this.baseAt(data.x, data.z, data.kind === 'monster' ? sizeOf(data.model) : 1, e.char, data.fy) + (this.topDown ? 0 : data.y || 0), data.z); e.holder.rotation.y = data.ry; }
    e.holder.scale.setScalar(data.scale);
    // fonte de luz apagada: some a chama e o brilho (a peça continua)
    if (data.kind === 'luz') e.holder.traverse((o) => { if (o.isSprite || (o.material && (o.material.blending === THREE.AdditiveBlending || o.material.isShaderMaterial))) o.visible = data.aceso !== false; });
  }
  removeEnt(id) {
    const e = this.ents.get(id);
    if (!e) return;
    e.holder.traverse((o) => o.userData.dispose && o.userData.dispose());
    e.holder.removeFromParent(); if (e.air) e.air.removeFromParent(); this.ents.delete(id);
  }

  // ---- outros jogadores
  syncPlayers(list) {
    const ids = new Set(list.map((p) => p.id));
    for (const [id, p] of this.players) if (!ids.has(id)) { p.holder.removeFromParent(); if (p.air) p.air.removeFromParent(); this.players.delete(id); }
    let changed = false;
    for (const d of list) {
      let p = this.players.get(d.id);
      if (!p) {
        changed = true;
        p = { data: d, holder: new THREE.Group(), char: null };
        p.holder.position.set(d.x, 0, d.z); p.holder.rotation.y = d.ry;
        this.players.set(d.id, p);
        if (d.id !== this.myId) {
          this.scene.add(p.holder);
          const label = makeLabel(d.name, '#ffe9a8');
          label.position.y = this.topDown ? 4.5 : 2.9;
          if (this.topDown) label.scale.multiplyScalar(1.6);
          p.holder.add(label);
          makeCharacter(d.hero).then(async (c) => {
            p.char = c; p.holder.add(c.obj);
            if (d.hero === 'Kaira') {   // Revelação Celestial: forma alada
              _Celestial = _Celestial || (await import('./revelacao.js')).CelestialForm;
              p.form = new _Celestial(p.holder, c, this.scene); if (p.data.rev) p.form.preload();
            }
          }).catch(console.error);
        }
      }
      p.data = d;
    }
    const sig = list.map((p) => p.id + p.name + p.hero + (p.off ? 0 : 1) + ':' + (p.fly || 0) + (p.rev ? 'R' : '')).join('|');
    if (changed || sig !== this._lastSig) { this._lastSig = sig; this.on.players && this.on.players(list); }
  }

  // quem atacou toca o golpe; quem conjurou toca a magia (o próprio personagem do jogador é animado pela tela dele)
  animateAct(m) {
    const it = this.combat.list.find((x) => x.cid === m.cid); if (!it) return;
    const holder = it.kind === 'player' ? this.players.get(it.ref) : this.ents.get(it.ref);
    const c = holder && holder.char; if (!c) return;
    if (m.fx) return;   // magia com gesto e efeito próprios: quem anima é o diretor de magias (magia_fx)
    const clips = ACT_CLIPS[m.id]; if (clips) c.once(golpeDe(c, clips, m));
  }

  // posição atual de um participante do combate
  combatantPos(it) {
    if (!it) return null;
    if (it.kind === 'player') {
      if (it.ref === this.myId && this.myPos) return this.myPos;
      const p = this.players.get(it.ref); return p ? p.holder.position : null;
    }
    const e = this.ents.get(it.ref); return e ? e.holder.position : null;
  }

  // ---- por quadro
  update(dt, focus) {
    wind.value += dt;
    const k = 1 - Math.exp(-dt * 12);
    // navio: quem está em outro convés (B, C ou o de cima) não aparece (os conveses ficam em lugares diferentes do mapa)
    const nav = !this.topDown && this.world && this.world.navio ? this.world.navio : null;
    for (const e of this.ents.values()) {
      const alt = e.data.y || 0;
      if (e.hidden) { e.holder.visible = false; if (e.air) e.air.visible = false; continue; }
      const h = e.holder;
      if (e.data.mv && !this.topDown) {
        h.position.x += (e.data.x - h.position.x) * k; h.position.z += (e.data.z - h.position.z) * k;
        let dr = e.data.ry - h.rotation.y; dr = Math.atan2(Math.sin(dr), Math.cos(dr)); h.rotation.y += dr * k;
      }
      const ag = this.agua(h.position.x, h.position.z, e.char, e.size || 1, e.data.fy), gy = ag.base;
      // mergulhando: não passa do fundo
      const altE = ag.nada ? Math.max(alt, ag.fundo + 0.3 - gy) : alt;
      if (e.data.kind === 'monster') h.position.y += (gy + (this.topDown ? 0 : altE) - h.position.y) * k;
      if (e.data.kind === 'monster') updateAirMark(e, this.scene, h.position.x, h.position.z, alt, this.topDown, e.size || 1, gy);
      if (e.char) {
        if (e.data.kind === 'monster') e.char.play(animFor(e.char, alt > 0.15, !!e.data.mv, ag.nada && alt < 0.15));
        e.char.mixer.update(dt);
      }
    }
    for (const p of this.players.values()) {
      if (p.data.id === this.myId) continue;
      if (p.dragging) continue;
      const h = p.holder;
      h.position.x += (p.data.x - h.position.x) * k;
      h.position.z += (p.data.z - h.position.z) * k;
      const cP = p.form ? p.form.char || p.char : p.char;
      const ag = this.agua(h.position.x, h.position.z, cP, 1, p.data.fy), gy = ag.base;
      const alt = ag.nada ? Math.max(p.data.y || 0, ag.fundo + 0.3 - gy) : p.data.y || 0;
      h.position.y += (gy + (this.topDown ? 0 : alt + (alt > 0.15 ? Math.sin(performance.now() / 400 + p.data.id) * 0.08 : 0)) - h.position.y) * k;
      updateAirMark(p, this.scene, h.position.x, h.position.z, alt, this.topDown, 1, gy);
      let dr = p.data.ry - h.rotation.y;
      dr = Math.atan2(Math.sin(dr), Math.cos(dr));
      h.rotation.y += dr * k;
      if (p.char) {
        const air = alt > 0.15;   // na visão de cima do mestre o token não sobe, mas as asas aparecem igual
        const c = p.form ? p.form.update(dt, !!p.data.rev && air) : p.char;
        if (c.mover && dt > 0) {   // velocidade real do boneco na tela (para o passo não escorregar)
          const vx = h.position.x - (p._px ?? h.position.x), vz = h.position.z - (p._pz ?? h.position.z);
          p._px = h.position.x; p._pz = h.position.z; c.mover(Math.hypot(vx, vz) / dt, dt);
        }
        c.play(animFor(c, air, !!p.data.mv, ag.nada && !air)); c.mixer.update(dt * (p.form ? p.form.timeScale : 1));
      }
    }
    this.updateAoes(dt);
    this.updateHeldLights();
    if (this.world) {
      this.world.terrain.update(dt, focus || (this.cam ? this.cam.position : null));
      if (this.world.npcs) this.world.npcs.update(dt, this.agora(), this.cam ? this.cam.position : null);
      for (const d of this.world.doors) {
        const target = d.closed ? 0 : 1;
        if (d.angle !== target) {
          d.angle += Math.sign(target - d.angle) * Math.min(Math.abs(target - d.angle), dt * 2.5);
          d.pivot.rotation.y = d.base + d.angle * 1.75;
        }
      }
      // as luzes de verdade acompanham as chamas mais próximas de quem olha
      if (focus && this.lightPool.length) {
        this._lightTimer -= dt;
        if (this._lightTimer <= 0) {
          this._lightTimer = 0.4;
          const near = this.world.lights.concat(this.dynPool || [])
            .map((l) => ({ l, d: (l.x - focus.x) ** 2 + (l.z - focus.z) ** 2 }))
            .sort((a, b) => a.d - b.d).slice(0, this.lightPool.length);
          this.lightPool.forEach((pl, i) => {
            const n = near[i];
            if (!n) { pl.intensity = 0; return; }
            pl.position.set(n.l.x, n.l.y !== undefined ? n.l.y : 2.6, n.l.z); pl.color.copy(n.l.color);
            pl.distance = n.l.range * 1.6; pl.baseIntensity = 14 * n.l.intensity;
          });
        }
        const t = performance.now() / 1000;
        this.lightPool.forEach((pl, i) => { if (pl.baseIntensity) pl.intensity = pl.baseIntensity * (0.9 + 0.1 * Math.sin(t * 9 + i * 2.1) * Math.sin(t * 5.3 + i)); });
      }
    }
  }

  // ---- iluminação: todas as fontes de luz da cena, em unidades do mundo
  // (luzes do mapa importado, fontes que o mestre espalhou e a luz que cada personagem carrega)
  // self: { id, x, z, y, luz } para usar a posição local do próprio jogador, que é mais nova que a do servidor
  // piso: só as luzes deste andar (mapas de vários pisos: o lampião do porão não ilumina o convés)
  allLights(self, piso = null) {
    const out = [], w = this.world; if (!w) return out;
    const mesmo = (y) => piso === null || piso === undefined || !w.andares || Math.abs(y - piso) < 2.5;
    (w.lights || []).forEach((l, i) => out.push({ key: 'm' + i, x: l.x, z: l.z, y: l.y, plena: l.range * 0.5, penumbra: l.range * 0.5, cor: l.color, fogo: 1 }));
    for (const e of this.ents.values()) {
      if (e.data.kind !== 'luz' || e.data.aceso === false) continue;
      const L = LUZES[e.data.model]; if (!L || !mesmo(e.holder.position.y)) continue;
      out.push({ key: 'e' + e.data.id, x: e.data.x, z: e.data.z, y: e.holder.position.y + 2, plena: L.plena * LM2U, penumbra: L.penumbra * LM2U, cor: new THREE.Color(L.cor), fogo: L.fogo });
    }
    for (const p of this.players.values()) {
      const me = self && p.data.id === self.id, tipo = me ? self.luz : p.data.luz;
      const L = LUZ_PESSOAL[tipo]; if (!L || (!me && p.data.off) || (!me && !mesmo(p.holder.position.y))) continue;
      const x = me ? self.x : p.holder.position.x, z = me ? self.z : p.holder.position.z;
      out.push({ key: 'p' + p.data.id, x, z, y: (me ? self.y : p.holder.position.y) + 1.6, plena: L.plena * LM2U, penumbra: L.penumbra * LM2U, cor: new THREE.Color(L.cor), fogo: L.fogo });
    }
    return out;
  }
  // segmentos que bloqueiam a luz: paredes mais altas que uma pessoa e portas fechadas
  lightBlockers(piso = null) {
    const w = this.world; if (!w) return [];
    if (w.andares && piso !== null && piso !== undefined) {   // vários pisos: as paredes deste andar
      const segs = w.segments.filter((s) => s.bot < piso + 1.0 && s.top > piso + 2.0);
      for (const d of w.doors || []) if (d.angle < 0.6) segs.push(d);
      return segs;
    }
    // a altura do trecho é absoluta: compara com o chão (mapas com relevo); grades e muretas baixas não cortam a luz
    const alto = (s) => s.top - (w.groundAt ? w.groundAt((s.x1 + s.x2) / 2, (s.z1 + s.z2) / 2) : 0) > 2.4;
    const segs = w.segments.filter((s) => s.top === undefined || s.top > 900 || alto(s));
    for (const d of w.doors || []) if (d.angle < 0.6) segs.push(d);
    return segs;
  }
  // tocha, lanterna ou luz mágica na mão de quem carrega
  updateHeldLights() {
    for (const p of this.players.values()) {
      const tipo = p.data.off ? '' : p.data.luz || '';
      if (p.luzTipo === tipo || !p.char) continue;
      if (p.luzObj) { p.luzObj.traverse((o) => o.userData.dispose && o.userData.dispose()); p.luzObj.removeFromParent(); p.luzObj = null; }
      p.luzTipo = tipo;
      const L = LUZ_PESSOAL[tipo]; if (!L) continue;
      const sock = p.char.obj.getObjectByName('socket_hand_l');
      const o = makeLightToken(L.peca); p.luzObj = o;
      if (sock) { sock.add(o); o.userData.upright = true; } else { o.position.set(0.35, 1.0, 0.15); p.holder.add(o); }
    }
    // a luz na mão fica de pé mesmo com o braço balançando
    for (const p of this.players.values()) {
      const o = p.luzObj; if (!o || !o.userData.upright || !o.parent) continue;
      const q = new THREE.Quaternion(), sc = new THREE.Vector3(), ps = new THREE.Vector3();
      o.parent.matrixWorld.decompose(ps, q, sc);
      o.quaternion.copy(q.invert()); o.scale.set(1 / sc.x, 1 / sc.y, 1 / sc.z);
    }
  }
  // ---- colisão: empurra um círculo para fora de paredes, portas fechadas, objetos e monstros
  // altura de quem está de pé (no chão, ou boiando em água funda); 0 em mapas planos
  // ---- áreas de magia vindas do servidor: aparecem com um brilho, piscam a borda e somem devagar
  syncAoes(list) {
    const ids = new Set(list.map((a) => a.id));
    for (const [id, a] of this.aoes) if (!ids.has(id)) a.dying = true;
    for (const d of list) {
      const old = this.aoes.get(d.id);
      if (old) {
        if (d.fx === 'aura' && (old.data.cx !== d.cx || old.data.cz !== d.cz)) { old.mesh.position.x += d.cx - old.data.cx; old.mesh.position.z += d.cz - old.data.cz; }   // a aura anda com a criatura
        old.data = d; old.dying = false; continue;
      }
      const parts = visibleParts(d, this.areaBlockers(d.y || 0));   // paredes e objetos cortam a área
      const mesh = buildAreaMesh(d, { top: this.topDown, y: (d.y || 0) + 0.02, parts });
      mesh.userData.setAlpha(0); this.scene.add(mesh);
      this.aoes.set(d.id, { data: d, mesh, parts, k: 0, dying: false, born: performance.now() });
      this.on.aoeNew && this.on.aoeNew(d);
    }
    this._aoeTimer = 0;
    this.on.aoes && this.on.aoes();
  }
  creatures() { return areaCreatures(this); }
  aoeHits(d) { const a = this.aoes.get(d.id); return areaHits(d, this.creatures(), a && a.parts); }
  // o que bloqueia uma área: paredes (nos cenários, só as mais altas que uma pessoa), portas fechadas e objetos sólidos
  areaBlockers(y0 = 0) {
    const w = this.world; if (!w) return null;
    const segs = [];
    for (const s of w.segments) if ((s.top === undefined || s.top > 900 || s.top > y0 + 1.6) && (s.bot === undefined || s.bot < y0 + 1.0)) segs.push(s);
    for (const d of w.doors || []) if (d.angle < 0.6) segs.push(d);
    const circles = ((w.terrain && w.terrain.obstacles) || []).filter((o) => o.r > 0.15 && (o.bot === undefined || (o.bot < y0 + 1.0 && o.top > y0 + 0.5)));
    // objetos altos dão cobertura total (mesas, baús, camas e cadeiras são baixos: a área passa por cima)
    for (const e of this.ents.values()) if (e.data.kind !== 'monster' && COVER.has(e.data.model)) circles.push({ x: e.data.x, z: e.data.z, r: e.radius * 0.8 });
    return { segs, circles };
  }
  updateAoes(dt) {
    const t = performance.now() / 1000;
    for (const [id, a] of this.aoes) {
      a.k = a.dying ? Math.max(0, a.k - dt / 0.7) : Math.min(1, a.k + dt / 0.45);
      const flash = Math.max(0, 1 - (performance.now() - a.born) / 900);   // brilho ao aparecer
      a.mesh.userData.setAlpha(a.k * (0.85 + 0.15 * Math.sin(t * 4)) + flash * 1.2);
      if (a.dying && a.k <= 0) { this.scene.remove(a.mesh); disposeAreaMesh(a.mesh); this.aoes.delete(id); this._aoeTimer = 0; }
    }
    // anel em quem está dentro de alguma área (vermelho = inimigo, verde = aliado)
    this._aoeTimer -= dt;
    if (this._aoeTimer <= 0) {
      this._aoeTimer = 0.25;
      const hit = new Map();
      for (const a of this.aoes.values()) if (!a.dying) for (const c of areaHits(a.data, this.creatures(), a.parts)) hit.set(c.key, c);
      const list = [...hit.values()];
      while (this._hitRings.length < list.length) {
        const m = new THREE.Mesh(new THREE.RingGeometry(0.85, 1.08, 40), new THREE.MeshBasicMaterial({ color: 0xff5050, transparent: true, depthTest: !this.topDown, depthWrite: false, side: THREE.DoubleSide, fog: false }));
        m.rotation.x = -Math.PI / 2; m.renderOrder = 23; this.scene.add(m); this._hitRings.push(m);
      }
      this._hitRings.forEach((m, i) => {
        const c = list[i]; m.visible = !!c; if (!c) return;
        m.scale.setScalar(c.size || 1); m.position.set(c.x, this.baseAt(c.x, c.z, c.size || 1) + 0.15, c.z);
        m.material.color.set(c.ally ? 0x6fe39a : 0xff5050);
      });
    }
    for (const m of this._hitRings) if (m.visible) m.material.opacity = 0.65 + 0.35 * Math.sin(t * 6);
  }
  // yRef: altura do piso de referência (vários pisos no mesmo ponto: o navio); sem ela, o piso de cima
  baseAt(x, z, size = 1, c = null, yRef) { return this.agua(x, z, c, size, yRef).base; }
  // água num ponto, para uma criatura: nada = está nadando (água funda); base = altura da origem do modelo (no fundo,
  // ou boiando: quem tem clipe de nado fica com o pescoço na superfície; quem não tem boia em pé, como antes);
  // top = superfície (com as ondas, no navio); fundo = chão debaixo d'água
  agua(x, z, c = null, size = 1, yRef) {
    const w = this.world;
    if (!w || !w.standAt) return { nada: false, base: 0, top: -Infinity, fundo: 0 };
    const g = w.groundAt(x, z, yRef), wl = w.waterAt(x, z, yRef);
    if (!(wl > -900) || wl <= g + 0.02) return { nada: false, base: g, top: -Infinity, fundo: g };
    const top = w.waterTop ? w.waterTop(x, z, yRef) : wl;
    const teto = w.fundoCasco ? w.fundoCasco(x, z) : null;   // embaixo do navio: o fundo do casco
    if (c && c.nado) return top - g > c.nado.pescoco ? { nada: true, base: top - c.nado.boia, top, fundo: g, teto } : { nada: false, base: g, top, fundo: g };
    const deep = 1.85 * size;
    return top - g > deep ? { nada: true, semClipe: true, base: top - deep, top, fundo: g, teto } : { nada: false, base: g, top, fundo: g };
  }

  // pe: altura absoluta dos pés (mapas de vários pisos); sem ela, o chão de cima + y
  collide(pos, radius = 0.45, skip = 0, y = 0, pe = null, alt = 1.6) {
    if (!this.world) return;
    const abs = pe !== null && pe !== undefined ? pe : this.baseAt(pos.x, pos.z) + y;
    const over = y > WALL_H - 0.2;   // voando acima das paredes
    const naAltura = (bot, top) => abs + alt > bot && abs < top - 0.15;   // a parede/objeto está na altura do corpo
    const push = (cx, cz, minD) => {
      const dx = pos.x - cx, dz = pos.z - cz;
      const d = Math.hypot(dx, dz);
      if (d < minD && d > 1e-5) { const f = (minD - d) / d; pos.x += dx * f; pos.z += dz * f; }
    };
    const seg = (s, half) => {
      const vx = s.x2 - s.x1, vz = s.z2 - s.z1;
      const len2 = vx * vx + vz * vz || 1;
      let t = ((pos.x - s.x1) * vx + (pos.z - s.z1) * vz) / len2;
      t = Math.max(0, Math.min(1, t));
      push(s.x1 + vx * t, s.z1 + vz * t, radius + half);
    };
    for (let it = 0; it < 3; it++) {
      for (const s of this.world.segments) if (s.top !== undefined && (s.top > 900 || abs < s.top) && (s.bot === undefined || naAltura(s.bot, s.top))) seg(s, WALL_HALF); // trechos com altura própria (mapas prontos)
      if (!over) {
        for (const s of this.world.segments) if (s.top === undefined) seg(s, WALL_HALF);
        for (const d of this.world.doors) if (d.angle < 0.6) seg(d, 0.15);
        for (const o of this.world.terrain.obstacles) if (o.bot === undefined || naAltura(o.bot, o.top)) push(o.x, o.z, radius + o.r);
        // v45: os NPCs (marujos, moradores) não bloqueiam ninguém
      }
      // monstros e objetos do mestre bloqueiam: não se atravessa um inimigo, só se contorna (se houver espaço)
      for (const e of this.ents.values()) {
        if (e.data.id === skip || e.data.kind === 'luz') continue;   // fontes de luz não bloqueiam a passagem
        const ey = e.holder.position.y, top = ey + (e.size > 1 ? e.size * 2 : 2.4) * (e.data.scale || 1);
        if (abs > top - 0.2 || ey > abs + 2.4) continue; // passa por cima (ou por baixo) de quem não está na mesma altura
        push(e.holder.position.x, e.holder.position.z, radius + e.radius * 0.9);
      }
    }
  }

  // segundos no relógio do servidor
  agora() { return (Date.now() + (this.clockOff || 0)) / 1000; }

  nearestDoor(pos, maxDist = 2.6) {
    if (!this.world) return null;
    let best = null, bd = maxDist;
    for (const d of this.world.doors) {
      const dist = Math.hypot(d.mx - pos.x, d.mz - pos.z);
      if (dist < bd) { bd = dist; best = d; }
    }
    return best;
  }
}

export function makeRenderer(canvas, mobile) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, mobile ? 1.5 : 2));
  renderer.setSize(window.innerWidth, window.innerHeight, false);
  return renderer;
}
