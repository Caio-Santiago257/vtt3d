// Aura Fervente (tartaruga-dragão, v46): a ação lendária cria uma emanação com fx 'aura'. Enquanto ela existir
// (até o início do próximo turno da tartaruga), sai da criatura um calor visível: uma onda de choque quente ao ligar,
// um disco de ar fervendo na água com ondas que correm para fora, uma parede de ar tremido na borda e brasas e vapor
// subindo. Nada disso mexe na regra: a área de verdade é a emanação desenhada pelo sistema de áreas.
import * as THREE from 'three';

const M2U = 4 / 3;
const ativas = new Map();   // id da área -> visual
let texBola = null;

function bola() {
  if (texBola) return texBola;
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const g = c.getContext('2d'), gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.35, 'rgba(255,255,255,0.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
  texBola = new THREE.CanvasTexture(c); return texBola;
}

// disco de calor: ondas concêntricas que correm para fora, borda acesa, tremor
const DISCO_V = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`;
const DISCO_F = `
uniform float uT, uK, uOn; varying vec2 vUv;
float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7))) * 43758.5453); }
float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
  return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
void main(){
  vec2 p = vUv * 2.0 - 1.0; float r = length(p);
  if (r > 1.0) discard;
  float a = atan(p.y, p.x);
  float tre = n(vec2(a * 3.0, r * 6.0 - uT * 1.5)) * 0.08;
  float onda = pow(0.5 + 0.5 * sin((r + tre) * 26.0 - uT * 4.5), 8.0);
  float borda = smoothstep(0.86, 0.985, r) * (1.0 - smoothstep(0.985, 1.0, r));
  float miolo = (1.0 - r) * 0.35;
  float bolhas = smoothstep(0.82, 0.98, n(p * 9.0 + vec2(0.0, uT * 0.8))) * (1.0 - r);
  float al = (0.07 + 0.22 * onda * (0.4 + 0.6 * r) + 0.95 * borda + miolo * 0.4 + bolhas * 0.5) * uK;
  // choque ao ligar: um anel branco que corre do centro até a borda
  float choque = uOn < 1.0 ? exp(-pow((r - uOn) * 9.0, 2.0)) * (1.0 - uOn) * 1.6 : 0.0;
  vec3 c = mix(vec3(1.0, 0.33, 0.06), vec3(1.0, 0.78, 0.42), onda * 0.6 + borda * 0.5);
  c = mix(c, vec3(1.0, 0.95, 0.85), clamp(choque, 0.0, 1.0));
  gl_FragColor = vec4(c, clamp(al + choque, 0.0, 1.0));
}`;
// parede de ar tremido na borda: listras que sobem e somem no alto
const PAREDE_V = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`;
const PAREDE_F = `
uniform float uT, uK; varying vec2 vUv;
void main(){
  float y = vUv.y;
  float listras = pow(0.5 + 0.5 * sin(vUv.x * 6.2832 * 28.0 + sin(y * 5.0 + uT * 2.0) * 1.3 - uT * 0.7), 3.0);
  float sobe = 0.5 + 0.5 * sin(y * 14.0 - uT * 6.0 + vUv.x * 40.0);
  float al = (1.0 - y) * (1.0 - y) * (0.10 + 0.28 * listras * sobe) * uK;
  gl_FragColor = vec4(mix(vec3(1.0, 0.42, 0.1), vec3(1.0, 0.85, 0.6), y), al);
}`;
const PTS_V = `
attribute float aSize; attribute float aAlpha; attribute float aHot; varying float vA; varying float vH; uniform float uH;
void main(){ vec4 mv = modelViewMatrix * vec4(position,1.0); gl_Position = projectionMatrix * mv;
  bool orto = projectionMatrix[3][3] > 0.5;
  gl_PointSize = aSize * projectionMatrix[1][1] * uH / (orto ? 1.0 : max(0.5, -mv.z)); vA = aAlpha; vH = aHot; }`;
const PTS_F = `
uniform sampler2D uTex; varying float vA; varying float vH;
void main(){ vec4 t = texture2D(uTex, gl_PointCoord);
  vec3 c = mix(vec3(0.92, 0.9, 0.88), mix(vec3(1.0, 0.35, 0.05), vec3(1.0, 0.85, 0.4), vH * vH), vH);
  gl_FragColor = vec4(c, t.a * vA); if (gl_FragColor.a < 0.004) discard; }`;

const N = 170;
function criar(scene, d, session, eu) {
  const R = (d.tam || 6) * M2U + (d.half || 1);
  const g = new THREE.Group(); g.renderOrder = 22;
  const comum = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false };
  const disco = new THREE.Mesh(new THREE.CircleGeometry(R, 72), new THREE.ShaderMaterial({ ...comum, side: THREE.DoubleSide,
    uniforms: { uT: { value: 0 }, uK: { value: 0 }, uOn: { value: 0 } }, vertexShader: DISCO_V, fragmentShader: DISCO_F }));
  disco.rotation.x = -Math.PI / 2; disco.position.y = 0.5;   // acima das ondas (no mar a superfície sobe e desce) disco.renderOrder = 22; g.add(disco);
  const H = Math.min(4.5, 1.6 + R * 0.18);
  const parede = new THREE.Mesh(new THREE.CylinderGeometry(R * 0.97, R, H, 72, 1, true), new THREE.ShaderMaterial({ ...comum, side: THREE.DoubleSide,
    uniforms: { uT: { value: 0 }, uK: { value: 0 } }, vertexShader: PAREDE_V, fragmentShader: PAREDE_F }));
  parede.position.y = H / 2; parede.renderOrder = 23; g.add(parede);
  // brasas (pequenas, rápidas, quentes) e vapor (grande, lento, pálido)
  const geo = new THREE.BufferGeometry();
  const pos = new Float32Array(N * 3), size = new Float32Array(N), alpha = new Float32Array(N), hot = new Float32Array(N);
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('aSize', new THREE.BufferAttribute(size, 1));
  geo.setAttribute('aAlpha', new THREE.BufferAttribute(alpha, 1)); geo.setAttribute('aHot', new THREE.BufferAttribute(hot, 1));
  const pts = new THREE.Points(geo, new THREE.ShaderMaterial({ ...comum, uniforms: { uTex: { value: bola() }, uH: { value: 400 } }, vertexShader: PTS_V, fragmentShader: PTS_F }));
  pts.frustumCulled = false; pts.renderOrder = 24; g.add(pts);
  const P = [];
  for (let i = 0; i < N; i++) {
    const brasa = i < N * 0.55;
    P.push({ brasa, a: Math.random() * Math.PI * 2, r: R * Math.sqrt(Math.random()) * (brasa ? 1 : 0.95), fase: Math.random(),
      vida: brasa ? 1.1 + Math.random() * 1.1 : 2.2 + Math.random() * 1.8, sobe: brasa ? 2.2 + Math.random() * 2.4 : 0.9 + Math.random() * 0.9,
      giro: (Math.random() - 0.5) * 1.6, s: brasa ? 0.09 + Math.random() * 0.12 : 0.9 + Math.random() * 1.2 });
  }
  scene.add(g);
  // a tartaruga solta o calor (clipe de magia)
  let char = null;
  if (eu && eu.key === d.dono) char = eu.char;
  else if (d.dono && d.dono[0] === 'm') { const e = session.ents.get(Number(d.dono.slice(1))); if (e) char = e.char; }
  if (char && char.once) try { char.once(['cast']); } catch { /* sem o clipe */ }
  return { g, disco, parede, pts, P, R, H, t: 0, saindo: 0, data: d };
}

const _c = new THREE.Vector3();
function centro(V, session) {
  const d = V.data, id = d.dono && d.dono[0] === 'm' ? Number(d.dono.slice(1)) : 0, e = id && session.ents.get(id);
  if (e && e.holder) _c.set(e.holder.position.x, 0, e.holder.position.z); else _c.set(d.cx, 0, d.cz);
  const w = session.world;
  let y = d.y || 0;
  if (w && w.waterTop) { const wt = w.waterTop(_c.x, _c.z); if (wt > -900 && wt > y - 0.6) y = wt; }   // no mar: na superfície
  _c.y = y; return _c;
}

function atualizar(V, dt, session) {
  V.t += dt;
  if (V.saindo) V.saindo += dt / 0.7;
  const c = centro(V, session);
  V.g.position.x += (c.x - V.g.position.x) * (V.t < 0.05 ? 1 : Math.min(1, dt * 12));
  V.g.position.z += (c.z - V.g.position.z) * (V.t < 0.05 ? 1 : Math.min(1, dt * 12));
  V.g.position.y = c.y;
  const liga = Math.min(1, V.t / 0.55), ease = 1 - Math.pow(1 - liga, 3);
  const k = (V.saindo ? Math.max(0, 1 - V.saindo) : 1) * (0.85 + 0.15 * Math.sin(V.t * 3.1));
  const dm = V.disco.material.uniforms; dm.uT.value = V.t; dm.uK.value = k * Math.min(1, V.t / 0.3); dm.uOn.value = Math.min(1.0001, V.t / 0.6);
  V.disco.scale.setScalar(0.25 + 0.75 * ease);
  const pm = V.parede.material.uniforms; pm.uT.value = V.t; pm.uK.value = k * ease;
  V.parede.scale.set(0.25 + 0.75 * ease, ease, 0.25 + 0.75 * ease); V.parede.position.y = V.H * ease / 2;
  const cv = document.querySelector('canvas'); V.pts.material.uniforms.uH.value = (cv ? cv.height : 800) / 2;
  const geo = V.pts.geometry, pos = geo.attributes.position.array, size = geo.attributes.aSize.array, alpha = geo.attributes.aAlpha.array, hot = geo.attributes.aHot.array;
  for (let i = 0; i < V.P.length; i++) {
    const p = V.P[i];
    const u = ((V.t / p.vida) + p.fase) % 1;
    const a = p.a + p.giro * u * 2;
    const r = p.r * (0.25 + 0.75 * ease) * (p.brasa ? 1 + u * 0.12 : 1 + u * 0.25);
    pos[i * 3] = Math.cos(a) * r; pos[i * 3 + 2] = Math.sin(a) * r;
    pos[i * 3 + 1] = p.sobe * u * (p.brasa ? 1 : 0.9) + (p.brasa ? Math.sin(V.t * 7 + i) * 0.05 : 0);
    const nasce = Math.min(1, u / 0.12), morre = Math.pow(1 - u, p.brasa ? 1.2 : 1.6);
    alpha[i] = nasce * morre * k * ease * (p.brasa ? 0.95 : 0.16);
    size[i] = p.brasa ? p.s * (1 - u * 0.5) : p.s * (0.6 + u * 1.1);
    hot[i] = p.brasa ? 1 - u * 0.6 : 0.25 * (1 - u);
  }
  geo.attributes.position.needsUpdate = geo.attributes.aSize.needsUpdate = geo.attributes.aAlpha.needsUpdate = geo.attributes.aHot.needsUpdate = true;
}

function remover(V) {
  V.g.parent && V.g.parent.remove(V.g);
  for (const o of [V.disco, V.parede, V.pts]) { o.geometry.dispose(); o.material.dispose(); }
}

/**
 * A cada quadro: acha as áreas com fx 'aura' na sessão, cria o efeito das novas, acompanha a criatura e apaga
 * (com fade) as que sumiram. eu = { key, char } de quem está jogando (na visão do monstro).
 */
export function tickAura(dt, session, scene, eu = null) {
  if (!session) return;
  const vivas = new Set();
  if (session.aoes) for (const [id, A] of session.aoes) {
    if (!A || !A.data || A.data.fx !== 'aura' || A.dying) continue;
    vivas.add(id);
    let V = ativas.get(id);
    if (!V) { V = criar(scene, A.data, session, eu); ativas.set(id, V); }
    V.data = A.data;
  }
  for (const [id, V] of ativas) {
    if (!vivas.has(id) && !V.saindo) V.saindo = 0.0001;
    atualizar(V, dt, session);
    if (V.saindo >= 1) { remover(V); ativas.delete(id); }
  }
}
