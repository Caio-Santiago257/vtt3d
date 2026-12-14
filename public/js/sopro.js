// Sopro de vapor (tartaruga-dragão, v44): quando o mestre confirma a área do sopro (cone com fx 'vapor'),
// a tartaruga toca o clipe 'cast' (antecipação de 0,9 s), e da boca dela sai um jato de vapor escaldante que enche o
// cone e se abre em nuvem; depois fica uma névoa quente que sobe e se desfaz devagar.
// Partículas calculadas na CPU (posição analítica: velocidade que perde força na água/no ar, sobe com o calor).
import * as THREE from 'three';

const M2U = 4 / 3;
const ativos = [];
const KD = 2.6;   // perda de força do jato
let tex = null, audio = null;

function textura() {
  if (tex) return tex;
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const g = c.getContext('2d');
  // uma bola macia com "grumos" (o vapor não é um disco liso)
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, 'rgba(255,255,255,0.9)'); gr.addColorStop(0.45, 'rgba(255,255,255,0.45)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
  g.globalCompositeOperation = 'destination-out';
  let s = 7;
  const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  for (let i = 0; i < 26; i++) {
    const x = 20 + rnd() * 88, y = 20 + rnd() * 88, r = 6 + rnd() * 16;
    const h = g.createRadialGradient(x, y, 0, x, y, r); h.addColorStop(0, 'rgba(0,0,0,0.35)'); h.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = h; g.fillRect(x - r, y - r, 2 * r, 2 * r);
  }
  tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

const VERT = `
attribute float aSize; attribute float aAlpha; attribute float aHot;
varying float vAlpha; varying float vHot;
uniform float uH;
void main() {
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  gl_Position = projectionMatrix * mv;
  // tamanho em pixels: perspectiva (jogador) ou ortográfica (mesa do mestre, vista de cima)
  bool orto = projectionMatrix[3][3] > 0.5;
  gl_PointSize = aSize * projectionMatrix[1][1] * uH / (orto ? 1.0 : max(0.5, -mv.z));
  vAlpha = aAlpha; vHot = aHot;
}`;
const FRAG = `
uniform sampler2D uTex; uniform vec3 uCold; uniform vec3 uHot;
varying float vAlpha; varying float vHot;
void main() {
  vec4 t = texture2D(uTex, gl_PointCoord);
  vec3 c = mix(uCold, uHot, vHot);
  gl_FragColor = vec4(c, t.a * vAlpha);
  if (gl_FragColor.a < 0.004) discard;
}`;

function sistema(scene, n) {
  const geo = new THREE.BufferGeometry();
  const pos = new Float32Array(n * 3), size = new Float32Array(n), alpha = new Float32Array(n), hot = new Float32Array(n);
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('aSize', new THREE.BufferAttribute(size, 1));
  geo.setAttribute('aAlpha', new THREE.BufferAttribute(alpha, 1));
  geo.setAttribute('aHot', new THREE.BufferAttribute(hot, 1));
  const mat = new THREE.ShaderMaterial({
    uniforms: { uTex: { value: textura() }, uH: { value: 400 }, uCold: { value: new THREE.Color(0xdfe7ec) }, uHot: { value: new THREE.Color(0xfff1d8) } },
    vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthWrite: false,
  });
  const pts = new THREE.Points(geo, mat); pts.frustumCulled = false; pts.renderOrder = 5;
  scene.add(pts);
  return { pts, geo, pos, size, alpha, hot };
}

function chiado(dist = 0) {
  try {
    audio = audio || new (window.AudioContext || window.webkitAudioContext)();
    const ac = audio, t0 = ac.currentTime + 0.02, dur = 1.9, len = Math.floor(ac.sampleRate * dur);
    const buf = ac.createBuffer(1, len, ac.sampleRate), d = buf.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    const n = ac.createBufferSource(); n.buffer = buf;
    const f = ac.createBiquadFilter(); f.type = 'bandpass'; f.Q.value = 0.7;
    f.frequency.setValueAtTime(1800, t0); f.frequency.linearRampToValueAtTime(3400, t0 + 0.25); f.frequency.exponentialRampToValueAtTime(900, t0 + dur);
    const g = ac.createGain(), vol = Math.max(0.05, 0.5 - dist / 1200);
    g.gain.setValueAtTime(0.0001, t0); g.gain.exponentialRampToValueAtTime(vol, t0 + 0.12); g.gain.setValueAtTime(vol, t0 + 1.1); g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
    n.connect(f).connect(g).connect(ac.destination); n.start(t0);
    // ronco grave da garganta
    const o = ac.createOscillator(), og = ac.createGain(); o.type = 'sawtooth'; o.frequency.setValueAtTime(46, t0); o.frequency.linearRampToValueAtTime(38, t0 + 1.3);
    const lp = ac.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 180;
    og.gain.setValueAtTime(0.0001, t0); og.gain.exponentialRampToValueAtTime(vol * 0.5, t0 + 0.15); og.gain.exponentialRampToValueAtTime(0.0001, t0 + 1.5);
    o.connect(lp).connect(og).connect(ac.destination); o.start(t0); o.stop(t0 + 1.6);
  } catch (e) { /* sem som */ }
}

/**
 * origem: () => Vector3 (a boca agora; acompanha a cabeça durante o sopro)
 * dir: direção do cone (Vector3 no plano), alcance: comprimento do cone em unidades do jogo
 */
export function soprar(scene, origem, dir, alcance, { atraso = 0.9, duracao = 1.45, ouvinte = null } = {}) {
  const NJ = 760, NN = 70;            // jato + névoa
  const S = sistema(scene, NJ + NN);
  const d = dir.clone().setY(0).normalize(), lado = new THREE.Vector3(-d.z, 0, d.x);
  const P = [];
  const meia = Math.atan(0.5);       // cone do D&D: a largura na ponta é igual ao comprimento (meio ângulo ≈ 26,6°)
  for (let i = 0; i < NJ; i++) {
    const a = (Math.random() * 2 - 1) * meia * Math.sqrt(Math.random()), v = (Math.random() * 2 - 1) * 0.22 - 0.05;
    const vida = 0.75 + Math.random() * 0.6;
    const dirP = d.clone().multiplyScalar(Math.cos(a)).addScaledVector(lado, Math.sin(a)); dirP.y = v;
    // velocidade para chegar à ponta do cone (com a perda de força): x(vida) = v/k·(1 - e^(-k·vida)) ≈ alcance
    const alvo = alcance * (0.85 + Math.random() * 0.25), vel = alvo * KD / (1 - Math.exp(-KD * vida));
    P.push({ t0: atraso + Math.pow(Math.random(), 0.9) * duracao, vida, dir: dirP.normalize(), vel, seed: Math.random(), o: null, s0: 0.7 + Math.random() * 0.5, s1: alcance * (0.22 + Math.random() * 0.16) });
  }
  for (let i = 0; i < NN; i++) {   // névoa: nasce espalhada no cone quando o jato chega, e fica
    const a = (Math.random() * 2 - 1) * meia * 0.95, r = alcance * (0.25 + 0.75 * Math.sqrt(Math.random()));
    P.push({ nevoa: true, t0: atraso + 0.35 + Math.random() * duracao * 0.9, vida: 2.8 + Math.random() * 1.6, a, r, seed: Math.random(), s0: alcance * 0.12, s1: alcance * (0.32 + Math.random() * 0.15) });
  }
  const o0 = origem().clone();
  ativos.push({ S, P, t: 0, origem, o0, d, lado, alcance, fim: atraso + duracao + 4.6, som: false, atraso, ouvinte });
}

export function tickSopro(dt) {
  for (let k = ativos.length - 1; k >= 0; k--) {
    const A = ativos[k]; A.t += dt;
    if (!A.som && A.t >= A.atraso - 0.05) { A.som = true; chiado(A.ouvinte ? A.ouvinte().distanceTo(A.o0) : 0); }
    const agora = A.origem();
    const { pos, size, alpha, hot } = A.S;
    const cv = document.querySelector('canvas'); A.S.pts.material.uniforms.uH.value = (cv ? cv.height : 800) / 2;
    for (let i = 0; i < A.P.length; i++) {
      const p = A.P[i], age = A.t - p.t0, j = i * 3;
      if (age < 0 || age > p.vida) { alpha[i] = 0; size[i] = 0; continue; }
      const u = age / p.vida;
      if (p.nevoa) {
        // a névoa fica onde o jato passou, sobe e se espalha
        const base = A.o0.clone().addScaledVector(A.d, Math.cos(p.a) * p.r).addScaledVector(A.lado, Math.sin(p.a) * p.r);
        pos[j] = base.x + Math.sin(p.seed * 20 + A.t * 0.4) * 0.6; pos[j + 1] = base.y - 1.2 + age * 0.55 + p.seed; pos[j + 2] = base.z + Math.cos(p.seed * 17 + A.t * 0.3) * 0.6;
        size[i] = p.s0 + (p.s1 - p.s0) * Math.sqrt(u);
        alpha[i] = 0.42 * Math.min(1, age / 0.5) * (1 - u) * (1 - u);
        hot[i] = 0.15 * (1 - u);
        continue;
      }
      // a partícula nasce na boca de AGORA (a cabeça varre o cone) e perde força: x(t) = v·(1 - e^(-k t))/k
      if (!p.o) p.o = agora.clone();
      const dist = p.vel * (1 - Math.exp(-KD * age)) / KD;
      const sobe = 0.9 * age * age + 0.25 * age;
      pos[j] = p.o.x + p.dir.x * dist + Math.sin(p.seed * 30 + age * 6) * 0.15 * dist / A.alcance;
      pos[j + 1] = p.o.y + p.dir.y * dist + sobe;
      pos[j + 2] = p.o.z + p.dir.z * dist + Math.cos(p.seed * 23 + age * 5) * 0.15 * dist / A.alcance;
      size[i] = p.s0 + (p.s1 - p.s0) * Math.pow(u, 0.7);
      alpha[i] = Math.min(1, age / 0.05) * Math.pow(1 - u, 1.3) * (0.85 - 0.3 * u);
      hot[i] = Math.max(0, 1 - u * 2.2);
    }
    A.S.geo.attributes.position.needsUpdate = true; A.S.geo.attributes.aSize.needsUpdate = true;
    A.S.geo.attributes.aAlpha.needsUpdate = true; A.S.geo.attributes.aHot.needsUpdate = true;
    if (A.t > A.fim) {
      A.S.pts.parent && A.S.pts.parent.remove(A.S.pts); A.S.geo.dispose(); A.S.pts.material.dispose();
      ativos.splice(k, 1);
    }
  }
}

/**
 * Uma área nova chegou do servidor: se for o sopro de vapor, a criatura dona dela sopra.
 * eu: { key, char, holder } de quem está jogando (na visão do monstro o modelo dele não fica em session.ents)
 */
const _o = new THREE.Vector3();
export function soproDaArea(session, scene, a, eu = null, ouvinte = null) {
  if (!a || a.fx !== 'vapor') return false;
  let char = null;
  if (eu && eu.key === a.dono) char = eu.char;
  else if (a.dono && a.dono[0] === 'm') { const e = session.ents.get(Number(a.dono.slice(1))); if (e) char = e.char; }
  if (char) char.once(['cast']);
  const sock = char && char.obj.getObjectByName('socket_mouth');
  const reserva = new THREE.Vector3(a.ox, (a.y || 0) + 2.5, a.oz);
  const origem = () => { if (sock) { sock.getWorldPosition(_o); return _o; } return reserva; };
  soprar(scene, origem, new THREE.Vector3(Math.sin(a.dir || 0), 0, Math.cos(a.dir || 0)), (a.tam || 18) * M2U, { ouvinte });
  return true;
}
