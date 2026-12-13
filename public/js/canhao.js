// Canhões do navio: chegar perto e "usar o canhão" leva a câmera para a visão de cima (isométrica), olhando o mar
// na direção da portinhola, com o arco de tiro e os dois alcances do Guia do Mestre 2024 (180 m normal / 720 m longo,
// com desvantagem). Carregar e mirar gastam uma ação Usar Objeto cada; disparar é o ataque (+6, 44 = 8d10 contundente).
// O tiro (fumaça, clarão, bala em arco e o splash ou a explosão) aparece em todas as telas.
import * as THREE from 'three';

const M2U = 4 / 3;
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const h = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt !== undefined) e.textContent = txt; return e; };
const fmtM = (m) => `${Math.round(m).toLocaleString('pt-BR')} m`;

function rotulo(txt, cor = '#ffffff') {
  const c = document.createElement('canvas'); c.width = 256; c.height = 64;
  const g = c.getContext('2d'); g.font = 'bold 34px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.lineWidth = 7; g.strokeStyle = 'rgba(0,0,0,0.8)'; g.strokeText(txt, 128, 32); g.fillStyle = cor; g.fillText(txt, 128, 32);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, depthTest: false, depthWrite: false, transparent: true, fog: false }));
  s.renderOrder = 40; return s;
}

export class CanhaoTool {
  // ctx: { scene, camera, canvas, session: () => session, emCombate: () => bool, enviar(msg), toast(msg, tipo) }
  constructor(ctx) {
    this.ctx = ctx; this.phase = 'off'; this.t = 0; this.zoom = 1; this.c = null; this.i = -1; this.alvo = null;
    this.from = { p: new THREE.Vector3(), q: new THREE.Quaternion() }; this.top = { p: new THREE.Vector3(), q: new THREE.Quaternion() };
    this.ray = new THREE.Raycaster(); this.plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
    this.ptrs = new Map(); this.g = null; this.painel = null;
    const cv = ctx.canvas;
    cv.addEventListener('pointerdown', (e) => this.down(e), true);
    cv.addEventListener('pointermove', (e) => this.moveP(e), true);
    cv.addEventListener('pointerup', (e) => this.up(e), true);
    cv.addEventListener('pointercancel', (e) => this.up(e), true);
    cv.addEventListener('wheel', (e) => { if (this.phase === 'mira') { e.preventDefault(); this.zoomBy(e.deltaY > 0 ? 1.15 : 1 / 1.15); } }, { passive: false });
  }
  get busy() { return this.phase !== 'off'; }
  get dir() { return new THREE.Vector3(Math.sin(this.c.ry), 0, Math.cos(this.c.ry)); }

  start(i) {
    const s = this.ctx.session(); const c = s && s.map && s.map.canhoes ? s.map.canhoes[i] : null;
    if (!c || this.busy) return;
    this.c = c; this.i = i; this.alvo = null; this.zoom = 1; this.zv = 1; this.desl = 0; this.seg = null; this.t = 0; this.phase = 'entrando';
    this.from.p.copy(this.ctx.camera.position); this.from.q.copy(this.ctx.camera.quaternion);
    this.far0 = this.ctx.camera.far; this.ctx.camera.far = 4200; this.ctx.camera.updateProjectionMatrix();
    const nav = s.world && s.world.navio; if (nav) { nav.forcarNivel('A'); nav.setBalanco(0); }
    this.montar(); this.abrirPainel();
    document.body.classList.add('modo-tatico', 'modo-canhao');
  }
  // ---- arco de tiro: faixa do alcance normal (dourada) e do longo (laranja, desvantagem), bordas e marcas
  montar() {
    const c = this.c, g = new THREE.Group(); g.name = 'canhao_mira'; g.renderOrder = 30;
    const [bx, , bz] = c.boca, A = (c.arco * Math.PI) / 180, th0 = c.ry - Math.PI / 2 - A;
    const R1 = c.alcance[0] * M2U, R2 = c.alcance[1] * M2U;
    const faixa = (r0, r1, cor, op) => {
      const m = new THREE.Mesh(new THREE.RingGeometry(r0, r1, 64, 1, th0, 2 * A), new THREE.MeshBasicMaterial({ color: cor, transparent: true, opacity: op, depthTest: false, depthWrite: false, side: THREE.DoubleSide, fog: false }));
      m.rotation.x = -Math.PI / 2; m.position.set(bx, 0.4, bz); m.renderOrder = 30; g.add(m); return m;
    };
    this.fNormal = faixa(3 * M2U, R1, 0xffd36a, 0.26); this.fLongo = faixa(R1, R2, 0xff8a2a, 0.2);
    const linha = (pts, cor, op = 0.95, tracejada = false) => {
      const geo = new THREE.BufferGeometry().setFromPoints(pts.map(([x, z]) => new THREE.Vector3(x, 0.5, z)));
      const mt = tracejada ? new THREE.LineDashedMaterial({ color: cor, dashSize: 6, gapSize: 4, transparent: true, opacity: op, depthTest: false, fog: false })
        : new THREE.LineBasicMaterial({ color: cor, transparent: true, opacity: op, depthTest: false, fog: false });
      const l = new THREE.Line(geo, mt); if (tracejada) l.computeLineDistances(); l.renderOrder = 31; g.add(l); return l;
    };
    const arco = (r) => { const p = []; for (let k = 0; k <= 48; k++) { const a = c.ry - A + (2 * A * k) / 48; p.push([bx + Math.sin(a) * r, bz + Math.cos(a) * r]); } return p; };
    linha(arco(R1), 0xffe39a); linha(arco(R2), 0xffa060);
    for (const s of [-1, 1]) { const a = c.ry + s * A; linha([[bx, bz], [bx + Math.sin(a) * R2, bz + Math.cos(a) * R2]], 0xffffff, 0.6, true); }
    linha([[bx, bz], [bx + Math.sin(c.ry) * R2, bz + Math.cos(c.ry) * R2]], 0xffffff, 0.35, true);
    for (const [r, t, cor] of [[R1, `${c.alcance[0]} m`, '#ffe39a'], [R2, `${c.alcance[1]} m · desvantagem`, '#ffb070']]) {
      const w = r > 500 ? 190 : 80, s = rotulo(t, cor); s.position.set(bx + Math.sin(c.ry) * r * 0.92, 6, bz + Math.cos(c.ry) * r * 0.92); s.scale.set(w, w / 4, 1); g.add(s);
    }
    // mira (o ponto escolhido) e a trajetória
    this.mira = new THREE.Group();
    const anel = new THREE.Mesh(new THREE.RingGeometry(2.6, 3.4, 40), new THREE.MeshBasicMaterial({ color: 0xff4040, transparent: true, depthTest: false, side: THREE.DoubleSide, fog: false }));
    anel.rotation.x = -Math.PI / 2; anel.renderOrder = 33; this.mira.add(anel);
    for (const a of [0, Math.PI / 2]) { const b = new THREE.Mesh(new THREE.PlaneGeometry(9, 0.5), anel.material); b.rotation.set(-Math.PI / 2, 0, a); b.renderOrder = 33; this.mira.add(b); }
    this.mira.visible = false; g.add(this.mira);
    this.traj = linha([[bx, bz], [bx, bz]], 0xff6050, 0.9, true); this.traj.visible = false;
    this.miraServ = new THREE.Mesh(new THREE.RingGeometry(3.8, 4.4, 40), new THREE.MeshBasicMaterial({ color: 0x6fe39a, transparent: true, depthTest: false, side: THREE.DoubleSide, fog: false }));
    this.miraServ.rotation.x = -Math.PI / 2; this.miraServ.renderOrder = 32; this.miraServ.visible = false; g.add(this.miraServ);
    this.ctx.scene.add(g); this.g = g;
    this.atualizaMiraServ();
  }
  atualizaMiraServ() {
    const s = this.ctx.session(), st = s && s.canhoes ? s.canhoes[this.i] : null;
    if (!this.miraServ) return;
    this.miraServ.visible = !!(st && st.mira);
    if (st && st.mira) this.miraServ.position.set(st.mira.x, 0.6, st.mira.z);
  }
  // ---- painel embaixo: estado do canhão e os três passos (carregar, mirar, disparar)
  abrirPainel() {
    const c = this.c;
    const p = h('div', 'canhao-painel');
    const topo = h('div', 'cp-topo');
    topo.append(h('b', '', '🎯 ' + c.nome.toUpperCase()), h('span', '', `+${c.bonus} para acertar · ${c.media} (${c.dano}) ${c.tipo} · alcance ${c.alcance[0]}/${c.alcance[1]} m`));
    const est = h('div', 'cp-estado'); const dist = h('div', 'cp-dist', 'Toque no mar para escolher o ponto');
    const bts = h('div', 'cp-bts');
    const bt = (rot, sub, fn, cls = '') => { const b = h('button', 'cp-bt ' + cls); b.append(h('b', '', rot), h('small', '', sub)); b.onclick = (e) => { e.stopPropagation(); fn(); }; bts.append(b); return b; };
    this.bCarregar = bt('1 · CARREGAR', 'pólvora e bala', () => this.ctx.enviar({ t: 'canhao', i: this.i, op: 'carregar' }));
    this.bMirar = bt('2 · MIRAR', 'no ponto escolhido', () => {
      if (!this.alvo) return this.ctx.toast('Toque no mar (dentro do arco) para escolher onde mirar.', 'neg');
      this.ctx.enviar({ t: 'canhao', i: this.i, op: 'mirar', x: this.alvo.x, z: this.alvo.z });
    });
    this.bFogo = bt('3 · FOGO!', 'disparar', () => this.ctx.enviar({ t: 'canhao', i: this.i, op: 'disparar' }), 'fogo');
    const zm = h('div', 'cp-zoom');
    const z1 = h('button', '', '＋'), z2 = h('button', '', '－'), z3 = h('button', '', 'ver 720 m'), z4 = h('button', '', 'ver 180 m');
    z1.onclick = () => this.zoomBy(1 / 1.4); z2.onclick = () => this.zoomBy(1.4); z3.onclick = () => { this.zoom = 1; }; z4.onclick = () => { this.zoom = 0.21; };
    const sair = h('button', 'cp-sair', '✕ SAIR'); sair.onclick = () => this.finish();
    zm.append(z4, z3, z1, z2, sair);
    const linha = h('div', 'cp-linha'); linha.append(est, dist);
    p.append(topo, linha, bts, zm);
    document.body.append(p); this.painel = p; this.est = est; this.dist = dist;
    this.atualizaPainel();
  }
  atualizaPainel() {
    if (!this.painel) return;
    const s = this.ctx.session(), st = s && s.canhoes ? s.canhoes[this.i] : null;
    const comb = this.ctx.emCombate();
    const sufixo = comb ? ' · gasta a ação' : '';
    this.est.textContent = !st ? '' : !st.carregado ? '○ Descarregado' : st.mira ? `● Carregado e mirado${st.por ? ' (' + st.por + ')' : ''}` : `● Carregado${st.por ? ' por ' + st.por : ''} · falta mirar`;
    this.est.className = 'cp-estado ' + (!st || !st.carregado ? 'vazio' : st.mira ? 'pronto' : 'carregado');
    this.bCarregar.disabled = !!(st && st.carregado); this.bMirar.disabled = !(st && st.carregado); this.bFogo.disabled = !(st && st.carregado && st.mira);
    this.bCarregar.querySelector('small').textContent = 'pólvora e bala' + sufixo;
    this.bMirar.querySelector('small').textContent = 'no ponto escolhido' + sufixo;
    this.bFogo.querySelector('small').textContent = comb ? 'ataque · gasta a ação' : 'disparar';
    this.atualizaMiraServ();
  }
  // ---- câmera: atrás e acima da boca do canhão, olhando o mar na direção do tiro (o zoom sobe e afasta)
  // câmera inclinada 50° para baixo, olhando na direção do tiro: no zoom 1 enquadra do navio até o alcance máximo
  // (a faixa vista no mar vai de 0,07·h a 4·h à frente da câmera); seguir: desloca o enquadramento até onde a bala cai
  pose(dt = 0) {
    const c = this.c, d = this.dir;
    if (this.seg) {
      this.seg.t += dt;
      const ida = Math.min(1, this.seg.t / this.seg.voo);
      this.zv += (0.16 - this.zv) * Math.min(1, dt * 2.5);
      this.desl += ((this.seg.dist - 2.04 * 264 * this.zv + 58.5 * this.zv) * ease(ida) - this.desl) * Math.min(1, dt * 3);
      if (this.seg.t > this.seg.voo + 3.2) this.seg = null;
    } else {
      this.zv += (this.zoom - this.zv) * Math.min(1, dt * 3 || 1);
      this.desl += (0 - this.desl) * Math.min(1, dt * 2 || 1);
    }
    const z = this.zv, hgt = Math.max(9, 264 * z), cc = -58.5 * z + this.desl;
    const b = new THREE.Vector3(c.boca[0], 0, c.boca[2]);
    this.top.p.copy(b).addScaledVector(d, cc); this.top.p.y = hgt;
    const olha = this.top.p.clone().addScaledVector(d, Math.cos(0.87)).add(new THREE.Vector3(0, -Math.sin(0.87), 0));
    this.top.q.setFromRotationMatrix(new THREE.Matrix4().lookAt(this.top.p, olha, new THREE.Vector3(0, 1, 0)));
  }
  seguir(m) {   // o tiro saiu deste canhão: a câmera acompanha a bala até o ponto de impacto e depois volta
    const dist = Math.hypot(m.para[0] - this.c.boca[0], m.para[2] - this.c.boca[2]);
    this.seg = { t: 0, voo: 0.7 + dist / 260, dist };
  }
  zoomBy(f) { this.zoom = Math.max(0.04, Math.min(1.2, this.zoom * f)); }
  apply(dt) {
    if (this.phase === 'off') return false;
    const cam = this.ctx.camera;
    this.pose(this.phase === 'mira' ? dt : 0);
    if (this.phase === 'entrando' || this.phase === 'saindo') {
      this.t += dt / 1.3;
      const k = ease(Math.min(1, this.t)), w = this.phase === 'entrando' ? k : 1 - k;
      const nP = this.phase === 'entrando' ? this.from.p : cam.position.clone(), nQ = this.phase === 'entrando' ? this.from.q : cam.quaternion.clone();
      cam.position.copy(nP).lerp(this.top.p, w); cam.position.y += Math.sin(w * Math.PI) * 10;
      cam.quaternion.copy(nQ).slerp(this.top.q, w);
      if (this.g) this.g.traverse((o) => { if (o.material) o.material.opacity = (o.material.userData.op0 ?? (o.material.userData.op0 = o.material.opacity)) * w; });
      if (this.t >= 1) {
        if (this.phase === 'entrando') this.phase = 'mira';
        else { this.phase = 'off'; this.limpar(); }
      }
    } else { cam.position.copy(this.top.p); cam.quaternion.copy(this.top.q); }
    // a mira acompanha a onda; a trajetória é um arco tracejado
    // seguindo a bala: as faixas quase somem para o splash aparecer
    if (this.fNormal && this.phase === 'mira') { const f = this.seg ? 0.2 : 1; this.fNormal.material.opacity = 0.26 * f; this.fLongo.material.opacity = 0.2 * f; }
    const esc = Math.max(1, (264 * (this.zv || 1)) / 45);
    if (this.mira) this.mira.scale.setScalar(esc); if (this.miraServ) this.miraServ.scale.setScalar(esc);
    if (this.alvo && this.mira) {
      this.mira.visible = true; this.mira.position.set(this.alvo.x, 0.6, this.alvo.z);
      const pc = this.mira.children[0].material; pc.opacity = 0.75 + 0.25 * Math.sin(performance.now() / 160);
      const c = this.c, P = [], d = Math.hypot(this.alvo.x - c.boca[0], this.alvo.z - c.boca[2]);
      for (let k = 0; k <= 32; k++) { const t = k / 32; P.push(new THREE.Vector3(c.boca[0] + (this.alvo.x - c.boca[0]) * t, c.boca[1] + Math.sin(Math.PI * t) * d * 0.09 + (0.5 - c.boca[1]) * t, c.boca[2] + (this.alvo.z - c.boca[2]) * t)); }
      this.traj.geometry.setFromPoints(P); this.traj.computeLineDistances(); this.traj.visible = true;
    }
    return true;
  }
  finish() {
    if (this.phase !== 'mira' && this.phase !== 'entrando') return;
    this.phase = 'saindo'; this.t = 0;
    document.body.classList.remove('modo-tatico', 'modo-canhao');
    if (this.painel) { this.painel.remove(); this.painel = null; }
    const s = this.ctx.session(), nav = s && s.world && s.world.navio; if (nav) { nav.forcarNivel(null); nav.setBalanco(1); }
  }
  limpar() {
    if (this.g) { this.ctx.scene.remove(this.g); this.g.traverse((o) => { if (o.geometry) o.geometry.dispose(); if (o.material) { if (o.material.map) o.material.map.dispose(); o.material.dispose(); } }); this.g = null; }
    this.ctx.camera.far = this.far0 || this.ctx.camera.far; this.ctx.camera.updateProjectionMatrix();
    this.mira = null; this.traj = null; this.miraServ = null;
  }
  // ---- dedo/mouse: toque escolhe o ponto (preso ao arco e ao alcance); dois dedos aproximam
  pick(e) {
    const r = this.ctx.canvas.getBoundingClientRect();
    const v = new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    this.ray.setFromCamera(v, this.ctx.camera); this.plane.constant = 0;
    const p = new THREE.Vector3(); return this.ray.ray.intersectPlane(this.plane, p) ? p : null;
  }
  down(e) {
    if (this.phase !== 'mira') { if (this.busy) { e.stopImmediatePropagation(); e.preventDefault(); } return; }
    e.stopImmediatePropagation(); e.preventDefault();
    this.ctx.canvas.setPointerCapture(e.pointerId);
    this.ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (this.ptrs.size === 1) this.aim(e); else this.pinch0 = { d: this.pinchDist(), z: this.zoom };
  }
  moveP(e) {
    if (!this.busy) return;
    e.stopImmediatePropagation();
    if (!this.ptrs.has(e.pointerId)) return;
    this.ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (this.ptrs.size >= 2 && this.pinch0) { const d = this.pinchDist(); if (d > 10) this.zoom = Math.max(0.035, Math.min(1.25, this.pinch0.z * (this.pinch0.d / d))); }
    else if (this.ptrs.size === 1) this.aim(e);
  }
  up(e) { if (!this.busy) return; e.stopImmediatePropagation(); this.ptrs.delete(e.pointerId); if (this.ptrs.size < 2) this.pinch0 = null; }
  pinchDist() { const [a, b] = [...this.ptrs.values()]; return Math.hypot(a.x - b.x, a.y - b.y); }
  aim(e) { const p = this.pick(e); if (p) this.aimAt(p.x, p.z); }
  aimAt(x, z) {
    const c = this.c, bx = c.boca[0], bz = c.boca[2];
    let dx = x - bx, dz = z - bz, d = Math.hypot(dx, dz);
    let a = Math.atan2(dx, dz) - c.ry; a = Math.atan2(Math.sin(a), Math.cos(a));
    const A = (c.arco * Math.PI) / 180; a = Math.max(-A, Math.min(A, a));
    d = Math.max(3.2 * M2U, Math.min(c.alcance[1] * M2U, d));
    const aa = c.ry + a; this.alvo = { x: bx + Math.sin(aa) * d, z: bz + Math.cos(aa) * d };
    const m = d / M2U;
    this.dist.textContent = `Mira: ${fmtM(m)}` + (m > c.alcance[0] ? ' · alcance longo (desvantagem)' : ' · alcance normal');
    this.dist.className = 'cp-dist ' + (m > c.alcance[0] ? 'longo' : 'normal');
  }
}

// ---------------------------------------------------------------- o tiro (em todas as telas)
const fx = [];
let audio = null;
function som(tipo, dist = 0) {
  try {
    audio = audio || new (window.AudioContext || window.webkitAudioContext)();
    const ac = audio, t0 = ac.currentTime + 0.01;
    const n = ac.createBufferSource(), len = ac.sampleRate * (tipo === 'tiro' ? 1.6 : 1.1);
    const buf = ac.createBuffer(1, len, ac.sampleRate), d = buf.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, tipo === 'tiro' ? 2.2 : 1.4);
    n.buffer = buf;
    const f = ac.createBiquadFilter(); f.type = 'lowpass'; f.frequency.setValueAtTime(tipo === 'tiro' ? 900 : 1800, t0); f.frequency.exponentialRampToValueAtTime(120, t0 + 1.2);
    const g = ac.createGain(); const vol = Math.max(0.08, 0.9 - dist / 900);
    g.gain.setValueAtTime(vol, t0); g.gain.exponentialRampToValueAtTime(0.001, t0 + (tipo === 'tiro' ? 1.5 : 1.0));
    n.connect(f).connect(g).connect(ac.destination); n.start(t0);
    if (tipo === 'tiro') {   // estrondo grave
      const o = ac.createOscillator(), og = ac.createGain(); o.type = 'sine'; o.frequency.setValueAtTime(70, t0); o.frequency.exponentialRampToValueAtTime(28, t0 + 0.5);
      og.gain.setValueAtTime(vol, t0); og.gain.exponentialRampToValueAtTime(0.001, t0 + 0.6); o.connect(og).connect(ac.destination); o.start(t0); o.stop(t0 + 0.7);
    }
  } catch (e) { /* sem som */ }
}
let dotTex = null;
function bolinha() {
  if (dotTex) return dotTex;
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const g = c.getContext('2d'), gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.5, 'rgba(255,255,255,0.5)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64); dotTex = new THREE.CanvasTexture(c); return dotTex;
}
function puff(scene, p, cor, s0, s1, vida, vel, op = 0.8, aditivo = false) {
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: bolinha(), color: cor, transparent: true, opacity: op, depthWrite: false, blending: aditivo ? THREE.AdditiveBlending : THREE.NormalBlending, fog: !aditivo }));
  sp.position.copy(p); sp.scale.setScalar(s0); scene.add(sp);
  fx.push({ tipo: 'puff', sp, t: 0, vida, s0, s1, vel: vel.clone(), op });
}
// m: { de: [x, y, z], para: [x, y, z], alvo, longo }; onde: posição de quem olha (para o volume)
export function disparo(scene, m, { mundo = null, ouvinte = null } = {}) {
  const de = new THREE.Vector3(...m.de); const para = new THREE.Vector3(m.para[0], m.para[1] || 0, m.para[2]);
  // no navio o mar balança: o splash cai na superfície de verdade (mundo de fora)
  const nav = mundo && mundo.navio;
  const naAgua = !m.alvo;
  const dir = para.clone().sub(de).setY(0).normalize();
  const dist = de.distanceTo(para);
  som('tiro', ouvinte ? ouvinte.distanceTo(de) : 0);
  // clarão e fumaça na boca
  const luz = new THREE.PointLight(0xffa040, 60, 40, 1.6); luz.position.copy(de).addScaledVector(dir, 1.2); scene.add(luz);
  fx.push({ tipo: 'luz', o: luz, t: 0, vida: 0.35 });
  puff(scene, de.clone().addScaledVector(dir, 1.0), 0xffd080, 1.2, 4.5, 0.25, dir.clone().multiplyScalar(6), 1, true);
  for (let k = 0; k < 14; k++) {
    const v = dir.clone().multiplyScalar(2 + Math.random() * 7).add(new THREE.Vector3((Math.random() - 0.5) * 2, 0.6 + Math.random() * 1.6, (Math.random() - 0.5) * 2));
    puff(scene, de.clone().addScaledVector(dir, 0.8 + Math.random()), k % 3 ? 0xd8d6d0 : 0xa8a49c, 1.0 + Math.random(), 5 + Math.random() * 4, 3 + Math.random() * 2.5, v, 0.75);
  }
  // a bala
  const bala = new THREE.Mesh(new THREE.SphereGeometry(0.22, 10, 8), new THREE.MeshLambertMaterial({ color: 0x1a1a1a }));
  bala.position.copy(de); scene.add(bala);
  const voo = 0.7 + dist / 260;
  fx.push({ tipo: 'bala', o: bala, t: 0, vida: voo, de, para, arco: dist * 0.09, nav, naAgua, scene, ouvinte });
}
function impacto(f) {
  const scene = f.scene; let p = f.para.clone();
  if (f.naAgua && f.nav) {
    const q = new THREE.Vector3(p.x, f.nav.altura(p.x, p.z), p.z).applyMatrix4(f.nav.externo.matrix); p.y = q.y;
  }
  som(f.naAgua ? 'agua' : 'tiro', f.ouvinte ? f.ouvinte.distanceTo(p) : 0);
  if (f.naAgua) {
    for (let k = 0; k < 22; k++) {
      const v = new THREE.Vector3((Math.random() - 0.5) * 3, 9 + Math.random() * 10, (Math.random() - 0.5) * 3);
      puff(scene, p.clone().add(new THREE.Vector3((Math.random() - 0.5) * 2.5, 0.3, (Math.random() - 0.5) * 2.5)), 0xf4fbff, 1.6, 5 + Math.random() * 3, 1.6 + Math.random() * 0.9, v.multiplyScalar(1.3), 0.95);
    }
    const anel = new THREE.Mesh(new THREE.RingGeometry(0.8, 1.6, 32), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.85, side: THREE.DoubleSide, depthWrite: false }));
    anel.rotation.x = -Math.PI / 2; anel.position.copy(p).setY(p.y + 0.25); scene.add(anel);
    fx.push({ tipo: 'anel', o: anel, t: 0, vida: 2.2 });
  } else {
    const luz = new THREE.PointLight(0xff8a30, 50, 30, 1.6); luz.position.copy(p).setY(p.y + 1.5); scene.add(luz);
    fx.push({ tipo: 'luz', o: luz, t: 0, vida: 0.5 });
    puff(scene, p.clone().setY(p.y + 1), 0xffb050, 2, 7, 0.45, new THREE.Vector3(0, 3, 0), 1, true);
    for (let k = 0; k < 16; k++) {
      const v = new THREE.Vector3((Math.random() - 0.5) * 9, 3 + Math.random() * 6, (Math.random() - 0.5) * 9);
      puff(scene, p.clone().setY(p.y + 0.8), k % 2 ? 0x6a5a4a : 0x3a3430, 1, 4 + Math.random() * 3, 1.5 + Math.random() * 2, v, 0.85);
    }
  }
}
export function tickCanhao(dt) {
  for (let i = fx.length - 1; i >= 0; i--) {
    const f = fx[i]; f.t += dt; const k = Math.min(1, f.t / f.vida);
    if (f.tipo === 'puff') {
      f.sp.position.addScaledVector(f.vel, dt); f.vel.multiplyScalar(Math.max(0, 1 - dt * 1.6)); f.vel.y -= f.s1 < 4 ? 0 : 0;
      const s = f.s0 + (f.s1 - f.s0) * (1 - Math.pow(1 - k, 2)); f.sp.scale.setScalar(s); f.sp.material.opacity = f.op * (1 - k) * (k < 0.08 ? k / 0.08 : 1);
      if (k >= 1) { f.sp.parent && f.sp.parent.remove(f.sp); f.sp.material.dispose(); fx.splice(i, 1); }
    } else if (f.tipo === 'luz') {
      f.o.intensity *= Math.max(0, 1 - dt * 9);
      if (k >= 1) { f.o.parent && f.o.parent.remove(f.o); f.o.dispose && f.o.dispose(); fx.splice(i, 1); }
    } else if (f.tipo === 'anel') {
      f.o.scale.setScalar(1 + k * 6); f.o.material.opacity = 0.85 * (1 - k);
      if (k >= 1) { f.o.parent.remove(f.o); f.o.geometry.dispose(); f.o.material.dispose(); fx.splice(i, 1); }
    } else if (f.tipo === 'bala') {
      f.o.position.lerpVectors(f.de, f.para, k); f.o.position.y = f.de.y + (f.para.y - f.de.y) * k + Math.sin(Math.PI * k) * f.arco;
      if (Math.random() < 0.5) puff(f.scene, f.o.position.clone(), 0xcfcac2, 0.4, 1.4, 0.8, new THREE.Vector3(0, 0.3, 0), 0.4);
      if (k >= 1) { impacto(f); f.o.parent.remove(f.o); f.o.geometry.dispose(); f.o.material.dispose(); fx.splice(i, 1); }
    }
  }
}
export function textoDisparo(m) { return `💥 ${m.quem} disparou o canhão${m.alvo ? ' em ' + m.alvo : ''} · ${m.nota}`; }
