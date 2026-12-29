// Peças dos efeitos das magias (three.js). Tudo é desenhado numa cena própria (cena de efeitos), por cima da cena
// do jogo e depois da passada do horário, respeitando a profundidade (v. NightPass.gl_FragDepth). Por isso nada aqui
// usa luz da cena: são shaders sem iluminação, com cor própria (a magia é a luz).
// Estilo: pintado, de JRPG anime (formas fortes, núcleo claro, borda colorida, poucos ruídos), sem textura de foto.
import * as THREE from 'three';

export const RUIDO = `
float h31(vec3 p){ p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float vn(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(h31(i), h31(i + vec3(1,0,0)), f.x), mix(h31(i + vec3(0,1,0)), h31(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(h31(i + vec3(0,0,1)), h31(i + vec3(1,0,1)), f.x), mix(h31(i + vec3(0,1,1)), h31(i + vec3(1,1,1)), f.x), f.y), f.z); }
float fbm(vec3 p){ float s = 0.0, a = 0.5; for (int i = 0; i < 4; i++){ s += a * vn(p); p = p * 2.03 + vec3(1.7, 9.2, 3.1); a *= 0.5; } return s; }
`;
// rampa de fogo pintada: branco quente -> amarelo -> laranja -> vermelho -> fumaça
export const RAMPA_FOGO = `
vec3 rampaFogo(float t){
  vec3 c = mix(vec3(0.35, 0.05, 0.02), vec3(0.95, 0.25, 0.04), smoothstep(0.0, 0.35, t));
  c = mix(c, vec3(1.0, 0.62, 0.12), smoothstep(0.3, 0.62, t));
  c = mix(c, vec3(1.0, 0.93, 0.62), smoothstep(0.6, 0.9, t));
  return mix(c, vec3(1.25, 1.2, 1.05), smoothstep(0.9, 1.0, t));
}`;

// cor na saída: o renderer escreve em sRGB, e ShaderMaterial não converte sozinho (sem isto, tudo sai escuro)
export const cs = (frag) => frag.replace(/\}\s*$/, '\n  #include <colorspace_fragment>\n}');

const aditivo = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false };
const normal = { transparent: true, depthWrite: false, blending: THREE.NormalBlending, fog: false, toneMapped: false };
export { aditivo, normal };

const ease = { saida: (t) => 1 - Math.pow(1 - t, 3), entrada: (t) => t * t * t, suave: (t) => t * t * (3 - 2 * t), volta: (t) => { const c = 1.7; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); } };
export { ease };

// ---------------------------------------------------------------- partículas: uma nuvem de pontos com física simples
// Cada ponto nasce com posição, velocidade, vida e tamanho; a conta é feita no shader (queda, arrasto), então soltar
// 200 faíscas custa só escrever 200 posições uma vez.
const P_VERT = `
attribute vec3 aVel; attribute vec4 aDado; attribute vec3 aCor0; attribute vec3 aCor1;
uniform float uT, uH, uG, uArr; varying float vU; varying vec3 vCor; varying float vGiro;
void main(){
  float nasc = aDado.x, vida = aDado.y, tam = aDado.z;
  float t = uT - nasc; vU = t / vida;
  float k = max(uArr, 0.0001); float d = (1.0 - exp(-k * t)) / k;
  vec3 p = position + aVel * d + vec3(0.0, -0.5 * uG * t * t, 0.0);
  vCor = mix(aCor0, aCor1, clamp(vU, 0.0, 1.0)); vGiro = aDado.w;
  vec4 mv = modelViewMatrix * vec4(p, 1.0); gl_Position = projectionMatrix * mv;
  bool orto = projectionMatrix[3][3] > 0.5;
  float vivo = step(0.0, t) * step(vU, 1.0);
  gl_PointSize = vivo * tam * (1.0 - 0.6 * vU) * projectionMatrix[1][1] * uH / (orto ? 1.0 : max(0.3, -mv.z));
}`;
const P_FRAG = `
uniform float uForma, uK; varying float vU; varying vec3 vCor; varying float vGiro;
void main(){
  vec2 q = gl_PointCoord * 2.0 - 1.0;
  float a;
  if (uForma < 0.5) a = smoothstep(1.0, 0.0, length(q));                         // brilho redondo
  else if (uForma < 1.5) { float c = cos(vGiro), s = sin(vGiro); vec2 r = vec2(c*q.x - s*q.y, s*q.x + c*q.y);
    a = smoothstep(1.0, 0.2, length(r * vec2(1.0, 2.4))); }                       // pétala (elipse girada)
  else { float r = length(q); a = smoothstep(1.0, 0.0, r) * smoothstep(1.0, 0.3, r) * 0.55; }   // fumaça macia
  a *= smoothstep(1.0, 0.75, vU) * smoothstep(0.0, 0.06, vU) * uK;
  if (a < 0.004) discard;
  gl_FragColor = vec4(vCor * (uForma > 1.5 ? 1.0 : 1.0 + (1.0 - vU)), a);
}`;
export class Particulas {
  constructor(cena, n = 256, { forma = 0, aditiva = true, gravidade = 0, arrasto = 1.5, ordem = 30 } = {}) {
    this.n = n; this.i = 0; this.t = 0;
    const g = new THREE.BufferGeometry();
    const A = (k, w) => { const a = new THREE.BufferAttribute(new Float32Array(n * w), w); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); return a; };
    this.pos = A('position', 3); this.vel = A('aVel', 3); this.dado = A('aDado', 4); this.c0 = A('aCor0', 3); this.c1 = A('aCor1', 3);
    for (let k = 0; k < n; k++) this.dado.array[k * 4 + 1] = 0.0001, this.dado.array[k * 4] = -99;
    this.mat = new THREE.ShaderMaterial({ ...(aditiva ? aditivo : normal), vertexShader: P_VERT, fragmentShader: cs(P_FRAG),
      uniforms: { uT: { value: 0 }, uH: { value: 400 }, uG: { value: gravidade }, uArr: { value: arrasto }, uForma: { value: forma }, uK: { value: 1 } } });
    this.pts = new THREE.Points(g, this.mat); this.pts.frustumCulled = false; this.pts.renderOrder = ordem;
    cena.add(this.pts); this.cena = cena;
  }
  /** p, v: Vector3 (ou {x,y,z}); vida s; tam unidades; c0, c1: Color */
  emitir(p, v, vida, tam, c0, c1 = c0, giro = 0) {
    const k = this.i++ % this.n;
    this.pos.array.set([p.x, p.y, p.z], k * 3); this.vel.array.set([v.x, v.y, v.z], k * 3);
    this.dado.array.set([this.t, vida, tam, giro], k * 4);
    this.c0.array.set([c0.r, c0.g, c0.b], k * 3); this.c1.array.set([c1.r, c1.g, c1.b], k * 3);
    for (const a of [this.pos, this.vel, this.dado, this.c0, this.c1]) a.needsUpdate = true;
  }
  update(dt, alturaTela) { this.t += dt; this.mat.uniforms.uT.value = this.t; this.mat.uniforms.uH.value = alturaTela / 2; }
  remover() { this.cena.remove(this.pts); this.pts.geometry.dispose(); this.mat.dispose(); }
}

// ---------------------------------------------------------------- quadro virado para a câmera (bola, clarão, chama)
export function quadro(cena, frag, uniforms = {}, { aditiva = true, ordem = 32, lado = 1 } = {}) {
  const mat = new THREE.ShaderMaterial({ ...(aditiva ? aditivo : normal), side: THREE.DoubleSide,
    uniforms: { uT: { value: 0 }, uK: { value: 1 }, ...uniforms },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: cs(frag) });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(lado, lado), mat); m.renderOrder = ordem; m.frustumCulled = false;
  cena.add(m); return m;
}
export function virar(m, camera) { m.quaternion.copy(camera.quaternion); }
export function remover(...objs) { for (const o of objs) if (o) { o.parent && o.parent.remove(o); o.geometry && o.geometry.dispose(); o.material && o.material.dispose(); } }

// bola de fogo vista de qualquer lado: núcleo branco, labaredas que giram, borda que lambe para fora
export const FRAG_BOLA_FOGO = RUIDO + RAMPA_FOGO + `
uniform float uT, uK, uSobe; varying vec2 vUv;
void main(){
  vec2 q = vUv * 2.0 - 1.0; float r = length(q); float ang = atan(q.y, q.x);
  float n = fbm(vec3(q * 2.6 + vec2(0.0, -uT * 1.7 * uSobe), uT * 0.9));
  float lamb = fbm(vec3(ang * 1.6, r * 3.0 - uT * 3.2, uT * 0.5));
  float corpo = smoothstep(0.78, 0.22, r + (n - 0.5) * 0.55 - (lamb - 0.5) * 0.35 * smoothstep(0.3, 0.8, r));
  float t = clamp(corpo * 1.08 + (1.0 - r) * 0.25, 0.0, 1.0);
  vec3 c = rampaFogo(t) * (1.0 + 0.5 * smoothstep(0.65, 1.0, t));
  float a = smoothstep(0.02, 0.35, corpo) * uK;
  float halo = smoothstep(1.0, 0.35, r) * 0.18 * uK;
  gl_FragColor = vec4(c * (a + halo * 0.6) + vec3(1.0, 0.45, 0.1) * halo, clamp(a + halo, 0.0, 1.0));
}`;
// clarão: estrela de 4 pontas + disco macio
export const FRAG_CLARAO = `
uniform float uT, uK; uniform vec3 uCor; varying vec2 vUv;
void main(){ vec2 q = vUv * 2.0 - 1.0; float r = length(q);
  float disco = exp(-r * r * 6.0); float raios = exp(-abs(q.x) * 28.0) * exp(-abs(q.y) * 2.2) + exp(-abs(q.y) * 28.0) * exp(-abs(q.x) * 2.2);
  float borda = 1.0 - smoothstep(0.7, 1.0, max(abs(q.x), abs(q.y)));   // QA 1: os raios chegavam à borda do quadro e o desenhavam
  float a = (disco + raios * 0.7) * borda * uK; gl_FragColor = vec4(mix(uCor, vec3(1.0), disco) * a, a); }`;

// ---------------------------------------------------------------- esfera de explosão: cresce, ferve e se desfaz
const EXP_VERT = RUIDO + `
uniform float uT, uDesl; varying vec3 vN; varying vec3 vP; varying float vRuido; varying vec3 vO;
void main(){
  vec3 n = normalize(position); vO = n;
  float r = fbm(n * 2.2 + vec3(0.0, -uT * 1.4, uT * 0.6));
  vRuido = r;
  vec3 p = position * (1.0 + (r - 0.5) * uDesl);
  vN = normalize(normalMatrix * n); vP = (modelViewMatrix * vec4(p, 1.0)).xyz;
  gl_Position = projectionMatrix * vec4(vP, 1.0);
}`;
const EXP_FRAG = RUIDO + RAMPA_FOGO + `
uniform float uT, uK, uQueima; varying vec3 vN; varying vec3 vP; varying float vRuido; varying vec3 vO;
void main(){
  float fres = 1.0 - abs(dot(normalize(vN), normalize(-vP)));
  // ruído preso à bola (não à tela), subindo: bolsões quentes, línguas de fogo e fuligem que se move
  vec3 q = vO * 3.2 + vec3(0.0, -uT * 1.6, uT * 0.4);
  float n = fbm(q) * 0.65 + vRuido * 0.35;
  float corte = n - uQueima;                // erosão: a bola se desfaz em fiapos de fogo
  if (corte < 0.0) discard;
  float quente = smoothstep(0.42, 0.78, fbm(q * 1.7 + 4.0));                      // bolsões claros
  float fuligem = smoothstep(0.5, 0.72, fbm(vO * 6.5 + vec3(2.0, -uT * 2.2, 0.0))) * (0.35 + 0.65 * uQueima);
  float t = 0.22 + 0.55 * n + 0.45 * quente;
  t = clamp(t * (1.0 - fres * 0.45) - uQueima * 0.85, 0.0, 1.0);
  float borda = smoothstep(0.0, 0.08, corte);
  // corpo de fogo opaco e pintado (de dia, fogo aditivo vira um véu branco): vermelho e laranja, bolsões amarelos,
  // fuligem escura que cresce enquanto a bola esfria
  vec3 c = mix(vec3(0.5, 0.06, 0.02), rampaFogo(min(t, 0.95)), borda);
  c = mix(c, vec3(0.12, 0.06, 0.05), clamp(fuligem * (1.0 - quente * 0.7), 0.0, 0.85));
  c = mix(c, vec3(0.16, 0.08, 0.06), smoothstep(0.55, 1.0, uQueima) * (1.0 - borda * 0.5));
  float a = uK * (0.7 + 0.3 * borda) * (1.0 - fres * 0.5) * (1.0 - smoothstep(0.75, 1.05, uQueima));
  gl_FragColor = vec4(c, a);
}`;
export function esferaExplosao(cena, raio) {
  const mat = new THREE.ShaderMaterial({ ...normal, uniforms: { uT: { value: 0 }, uK: { value: 1 }, uQueima: { value: 0 }, uDesl: { value: 0.32 } }, vertexShader: EXP_VERT, fragmentShader: cs(EXP_FRAG) });
  const m = new THREE.Mesh(new THREE.IcosahedronGeometry(raio, 4), mat); m.renderOrder = 31; m.frustumCulled = false; cena.add(m); return m;
}

// ---------------------------------------------------------------- marcas no chão (onda de choque, queimado, selo)
export function chao(cena, raio, frag, uniforms = {}, aditiva = true, ordem = 25) {
  const mat = new THREE.ShaderMaterial({ ...(aditiva ? aditivo : normal), side: THREE.DoubleSide,
    uniforms: { uT: { value: 0 }, uK: { value: 1 }, ...uniforms },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', fragmentShader: cs(frag) });
  mat.polygonOffset = true; mat.polygonOffsetFactor = -2; mat.polygonOffsetUnits = -4;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(raio * 2, raio * 2), mat); m.rotation.x = -Math.PI / 2; m.renderOrder = ordem; m.frustumCulled = false;
  cena.add(m); return m;
}
export const FRAG_ONDA = RUIDO + `
uniform float uT, uK, uR; uniform vec3 uCor; varying vec2 vUv;
void main(){ vec2 q = vUv * 2.0 - 1.0; float r = length(q); float a = atan(q.y, q.x);
  if (r > 1.0 || uR < 0.005) discard;   // QA 1: com uR = 0 o smoothstep de baixo acendia o quadrado inteiro
  float w = 0.06 + 0.05 * (1.0 - uR); float anel = exp(-pow((r - uR) / w, 2.0)) * (0.7 + 0.6 * vn(vec3(a * 6.0, uT * 4.0, 0.0)));
  float poeira = smoothstep(uR, uR * 0.4, r) * smoothstep(0.0, 0.3, r) * 0.25 * (1.0 - uR);
  float al = (anel + poeira) * uK; gl_FragColor = vec4(mix(uCor, vec3(1.0, 0.95, 0.8), anel * 0.5) * al, al); }`;
// queimado: chão escuro com brasas que piscam e esfriam
export const FRAG_QUEIMADO = RUIDO + `
uniform float uT, uK, uFrio; varying vec2 vUv;
void main(){ vec2 q = vUv * 2.0 - 1.0; float r = length(q);
  float n = fbm(vec3(q * 3.0, 0.0)); float borda = smoothstep(1.0, 0.45, r + (n - 0.5) * 0.45);
  if (borda <= 0.001) discard;
  float brasa = smoothstep(0.62, 0.8, fbm(vec3(q * 7.0, 3.0))) * (0.6 + 0.4 * sin(uT * 3.0 + n * 20.0)) * (1.0 - uFrio) * smoothstep(0.9, 0.3, r);
  vec3 c = mix(vec3(0.04, 0.025, 0.02), vec3(1.0, 0.35, 0.05) * 2.0, brasa);
  gl_FragColor = vec4(c, (borda * 0.78 + brasa * 0.4) * uK); }`;
// selo de luz no chão (cura): círculo duplo, marcas regulares, pétalas que giram devagar
export const FRAG_SELO = `
uniform float uT, uK; uniform vec3 uCor; varying vec2 vUv;
float anel(float r, float c, float w){ return exp(-pow((r - c) / w, 2.0)); }
void main(){ vec2 q = vUv * 2.0 - 1.0; float r = length(q); float a = atan(q.y, q.x) + uT * 0.35;
  float s = anel(r, 0.92, 0.025) + anel(r, 0.78, 0.015) * 0.8;
  float marcas = anel(r, 0.85, 0.04) * smoothstep(0.75, 0.95, abs(sin(a * 12.0)));
  float petala = smoothstep(0.08, 0.0, abs(r - (0.45 + 0.22 * abs(cos(a * 3.0))))) * smoothstep(0.75, 0.2, r);
  float miolo = exp(-r * r * 10.0) * 0.6;
  float al = (s + marcas * 0.8 + petala * 0.7 + miolo) * uK;
  gl_FragColor = vec4(mix(uCor, vec3(1.0, 0.98, 0.9), miolo + s * 0.3) * al, al); }`;

// ---------------------------------------------------------------- rastro (fita que segue um ponto)
export class Rastro {
  // pintado = mistura normal (fogo de dia não vira um risco branco no céu claro); o padrão soma luz (fio de cura)
  constructor(cena, n = 24, largura = 0.6, cor = new THREE.Color(1, 0.5, 0.15), { pintado = false } = {}) {
    this.n = n; this.l = largura; this.pts = [];
    const g = new THREE.BufferGeometry();
    this.p = new THREE.BufferAttribute(new Float32Array(n * 2 * 3), 3); this.p.setUsage(THREE.DynamicDrawUsage);
    const u = new Float32Array(n * 2 * 2); for (let i = 0; i < n; i++) { u.set([i / (n - 1), 0, i / (n - 1), 1], i * 4); }
    g.setAttribute('position', this.p); g.setAttribute('uv', new THREE.BufferAttribute(u, 2));
    const idx = []; for (let i = 0; i < n - 1; i++) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } g.setIndex(idx);
    const vert = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }';
    this.mat = pintado
      ? new THREE.ShaderMaterial({ ...normal, side: THREE.DoubleSide, uniforms: { uCor: { value: cor }, uK: { value: 1 }, uT: { value: 0 } }, vertexShader: vert,
        // cauda de fumaça escura, meio de brasa, cabeça amarela; borda recortada pelo ruído
        fragmentShader: cs(RUIDO + `uniform vec3 uCor; uniform float uK, uT; varying vec2 vUv;
          void main(){ float cab = vUv.x; float lado = 1.0 - abs(vUv.y * 2.0 - 1.0);
            float n = vn(vec3(vUv.x * 9.0 - uT * 12.0, vUv.y * 3.0, uT));
            float forma = smoothstep(0.05, 0.75, lado - (1.0 - cab) * 0.5 + (n - 0.5) * 0.35);   // borda macia (QA 1: fitas chapadas)
            vec3 fumo = vec3(0.16, 0.1, 0.08), brasa = uCor * 0.9, miolo = vec3(1.0, 0.78, 0.32);
            vec3 c = mix(mix(fumo, brasa, smoothstep(0.15, 0.55, cab)), miolo, smoothstep(0.7, 1.0, cab) * lado);
            float a = forma * smoothstep(0.0, 0.35, cab) * (0.55 + 0.45 * cab) * uK;
            gl_FragColor = vec4(c, a); }`) })
      : new THREE.ShaderMaterial({ ...aditivo, side: THREE.DoubleSide, uniforms: { uCor: { value: cor }, uK: { value: 1 }, uT: { value: 0 } }, vertexShader: vert,
        fragmentShader: cs(RUIDO + `uniform vec3 uCor; uniform float uK, uT; varying vec2 vUv;
          void main(){ float cab = vUv.x; float lado = 1.0 - abs(vUv.y * 2.0 - 1.0);
            float n = vn(vec3(vUv.x * 9.0 - uT * 12.0, vUv.y * 3.0, uT));
            float a = pow(cab, 1.6) * smoothstep(0.0, 0.7, lado) * (0.55 + 0.6 * n) * uK;
            gl_FragColor = vec4(mix(uCor, vec3(1.0, 0.95, 0.75), pow(cab, 3.0) * lado) * a, a); }`) });
    this.m = new THREE.Mesh(g, this.mat); this.m.frustumCulled = false; this.m.renderOrder = 29; cena.add(this.m);
  }
  update(ponto, camera, dt) {
    this.mat.uniforms.uT.value += dt;
    this.pts.push(ponto.clone()); if (this.pts.length > this.n) this.pts.shift();
    const A = this.p.array, cp = camera.position, N = this.pts.length;
    for (let i = 0; i < this.n; i++) {
      const k = Math.max(0, Math.min(N - 1, i - (this.n - N)));
      const a = this.pts[k], b = this.pts[Math.min(N - 1, k + 1)] || a;
      const dir = new THREE.Vector3().subVectors(b, a); if (dir.lengthSq() < 1e-6) dir.set(1, 0, 0);
      const vis = new THREE.Vector3().subVectors(cp, a);
      const lado = new THREE.Vector3().crossVectors(dir, vis).normalize().multiplyScalar(this.l * (i / (this.n - 1)) * 0.5);
      A.set([a.x - lado.x, a.y - lado.y, a.z - lado.z, a.x + lado.x, a.y + lado.y, a.z + lado.z], i * 6);
    }
    this.p.needsUpdate = true;
  }
  remover() { remover(this.m); }
}

// ---------------------------------------------------------------- labaredas em volta de um corpo (Fúria)
export const FRAG_LABAREDA = RUIDO + `
uniform float uT, uK; uniform vec3 uCor, uMiolo; varying vec2 vUv;
void main(){ vec2 q = vUv; float x = q.x * 2.0 - 1.0;
  float n = fbm(vec3(x * 2.2, q.y * 2.4 - uT * 2.6, uT * 0.7));
  float forma = smoothstep(1.0, 0.25, abs(x) + q.y * 0.55 + (n - 0.5) * 0.9 - 0.15) * smoothstep(1.0, 0.55, q.y + (n - 0.5) * 0.5);
  forma *= smoothstep(0.0, 0.12, q.y);
  float t = forma * (1.1 - q.y * 0.6);
  vec3 c = mix(uCor, uMiolo, smoothstep(0.55, 0.95, t)) * (0.8 + t);
  float a = smoothstep(0.05, 0.5, forma) * uK;
  gl_FragColor = vec4(c * a, a); }`;
