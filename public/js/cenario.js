// Mapas prontos com relevo (ex.: Covil do Dragão Negro): terreno em 3D com texturas misturadas,
// água em níveis (rio e salas inundadas), vegetação, ruínas modeladas, borda natural e fundo panorâmico.
// Os dados vêm de /assets/maps/<id>/ (gerados por fontes/mapas/<id>_gerar.py e fontes/blender/<id>_cenario.py).
import * as THREE from 'three';
import { Carregando } from './carregando.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { toonSoft, addRimSpec } from './gfx.js';
import { plantGroup } from './terreno.js';
import { loadKit, instanceKit, kitWind } from './kit.js';
import { criarNavio } from './navio.js';
import { carregarDetalhe } from './cenario-detalhe.js';

const G = 2;
const texLoader = new THREE.TextureLoader();
const gltfLoader = new GLTFLoader();

function decodeHeights(b64) {
  const bin = atob(b64), buf = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i);
  const raw = new Int16Array(buf.buffer), out = new Float32Array(raw.length);
  for (let i = 0; i < raw.length; i++) out[i] = raw[i] / 100;
  return out;
}

// ---------------------------------------------------------------- tempo compartilhado dos materiais que ondulam
const ondaTempo = { value: 0 };
// estandartes e bandeiras: a ponta solta ondula ao vento (eixo 'v': pendurado pelo alto; 'u': preso no mastro)
function ondula(m, amp, eixo) {
  const prev = m.onBeforeCompile;
  m.onBeforeCompile = (sh, r) => {
    prev && prev(sh, r);
    sh.uniforms.uOndaT = ondaTempo;
    sh.vertexShader = 'uniform float uOndaT;\n' + sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      {
        #ifdef USE_UV
        float wq = ${eixo === 'u' ? 'uv.x' : '(1.0 - uv.y)'};
        #else
        float wq = 0.5;
        #endif
        float ph = uOndaT * 2.3 + position.x * 1.7 + position.y * 1.3 + position.z * 1.1;
        transformed += objectNormal * (sin(ph) * 0.7 + sin(ph * 2.1 + 1.3) * 0.3) * ${amp.toFixed(3)} * wq;
      }`);
  };
  const k0 = m.customProgramCacheKey; m.customProgramCacheKey = function () { return k0.call(this) + 'onda' + amp + eixo; };
}
// folhas: balançam de leve (mais no alto)
function balancaFolha(m, amp) {
  const prev = m.onBeforeCompile;
  m.onBeforeCompile = (sh, r) => {
    prev && prev(sh, r);
    sh.uniforms.uOndaT = ondaTempo;
    sh.vertexShader = 'uniform float uOndaT;\n' + sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      {
        vec4 wp = modelMatrix * vec4(position, 1.0);
        float ph = uOndaT * 1.6 + wp.x * 0.35 + wp.z * 0.27;
        transformed.x += sin(ph) * ${amp.toFixed(3)};
        transformed.z += cos(ph * 0.8) * ${amp.toFixed(3)} * 0.7;
      }`);
  };
  const k0 = m.customProgramCacheKey; m.customProgramCacheKey = function () { return k0.call(this) + 'folha' + amp; };
}
function softDot() {
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const g = c.getContext('2d'), gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.45, 'rgba(255,255,255,0.45)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
// V: { gaivotas: {n, c:[x,z], r:[min,max], y:[min,max]}, fumaca: [[x,y,z,'chamine'|'vapor'|'nevoa'], ...] }
function makeVida(V, { cx, cz }) {
  const group = new THREE.Group(); group.name = 'vida';
  const birds = [];
  // gaivota: corpo e duas asas (triângulos); as asas batem e às vezes planam
  const G0 = V.gaivotas || { n: 0 };
  const bodyGeo = new THREE.BufferGeometry();
  bodyGeo.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0.45, -0.09, 0, -0.35, 0.09, 0, -0.35, 0, 0.1, -0.2, 0, 0, 0.45, 0, 0.1, -0.2], 3));
  bodyGeo.computeVertexNormals();
  const wingGeo = new THREE.BufferGeometry();
  wingGeo.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0.2, 0, 0, -0.18, 0.75, 0.02, -0.05, 0.75, 0.02, -0.05, 0, 0, -0.18, 1.25, -0.04, -0.25], 3));
  wingGeo.computeVertexNormals();
  const bmat = new THREE.MeshBasicMaterial({ color: 0xf4f4f0, side: THREE.DoubleSide }), tip = new THREE.MeshBasicMaterial({ color: 0x9aa0a8, side: THREE.DoubleSide });
  for (let i = 0; i < (G0.n || 0); i++) {
    const b = new THREE.Group();
    b.add(new THREE.Mesh(bodyGeo, bmat));
    const wl = new THREE.Mesh(wingGeo, tip), wr = new THREE.Mesh(wingGeo, tip); wr.scale.x = -1;
    b.add(wl, wr); b.scale.setScalar(1.1 + Math.random() * 0.5);
    birds.push({ b, wl, wr, r: G0.r[0] + Math.random() * (G0.r[1] - G0.r[0]), y: G0.y[0] + Math.random() * (G0.y[1] - G0.y[0]), w: (0.05 + Math.random() * 0.06) * (Math.random() < 0.5 ? -1 : 1), a: Math.random() * 6.28, ph: Math.random() * 10 });
    group.add(b);
  }
  // fumaça e névoa: bolinhas que sobem, crescem e somem
  const puffs = [], tex = softDot();
  const CF = { chamine: [0xbdbdbd, 0.42, 0.9, 1.6, 5.5], vapor: [0x9fe8b0, 0.35, 0.6, 1.2, 3.0], nevoa: [0xffffff, 0.3, 1.5, 3.2, 2.6], nevoa_mata: [0x8fa8c4, 0.16, 3.0, 6.5, 11] };
  for (const [x, y, z, tipo] of V.fumaca || []) {
    const [cor, op, s0, s1, life] = CF[tipo] || CF.chamine;
    const nP = tipo === 'nevoa' ? 10 : tipo === 'nevoa_mata' ? 4 : 8;
    for (let k = 0; k < nP; k++) {
      const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, color: cor, transparent: true, depthWrite: false, opacity: 0, fog: true }));
      sp.renderOrder = 3; group.add(sp);
      puffs.push({ sp, x, y, z, tipo, op, s0, s1, life, t: (k / nP) * life, dx: (Math.random() - 0.5) * 0.6, dz: (Math.random() - 0.5) * 0.6 });
    }
  }
  // ---- Poço da Lua: partículas mágicas, runas flutuando, vaga-lumes e esporos (uma chamada de desenho por sistema)
  const sistemas = [];
  const nuvem = (n, size, blending = THREE.AdditiveBlending) => {
    const geo = new THREE.BufferGeometry(), pos = new Float32Array(n * 3), col = new Float32Array(n * 3);
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
    const pts = new THREE.Points(geo, new THREE.PointsMaterial({ size, map: tex, vertexColors: true, transparent: true, depthWrite: false, blending, fog: false, sizeAttenuation: true }));
    pts.frustumCulled = false; pts.renderOrder = 4; group.add(pts);
    return { pts, pos, col, geo };
  };
  const cor3 = (h) => new THREE.Color(h);
  let luzVida = 1;   // de dia as luzes mágicas ficam fracas; à noite, fortes
  if (V.magia) {   // faíscas subindo do poço em espiral
    const M = V.magia, N = M.n || 100, P = nuvem(N, 0.16), cs = (M.cores || [0x9fefff]).map(cor3);
    const it = Array.from({ length: N }, (_, i) => ({ t: Math.random() * 8, life: 4 + Math.random() * 5, r: M.r[0] + Math.random() * (M.r[1] - M.r[0]), a: Math.random() * 6.283, w: (0.35 + Math.random() * 0.6) * (i % 2 ? 1 : -1), c: cs[i % cs.length], s: 0.6 + Math.random() * 0.8 }));
    sistemas.push((dt) => {
      it.forEach((p, i) => {
        p.t += dt; if (p.t > p.life) { p.t = 0; p.r = M.r[0] + Math.random() * (M.r[1] - M.r[0]); p.a = Math.random() * 6.283; }
        const k = p.t / p.life, a = p.a + p.w * p.t, r = p.r * (1 + k * 0.9);
        P.pos[i * 3] = M.c[0] + Math.cos(a) * r; P.pos[i * 3 + 1] = M.y + k * (M.alto || 8); P.pos[i * 3 + 2] = M.c[1] + Math.sin(a) * r;
        const f = Math.sin(Math.PI * k) * luzVida * (0.7 + 0.3 * Math.sin(p.t * 9 + i));
        P.col[i * 3] = p.c.r * f; P.col[i * 3 + 1] = p.c.g * f; P.col[i * 3 + 2] = p.c.b * f;
      });
      P.geo.attributes.position.needsUpdate = true; P.geo.attributes.color.needsUpdate = true;
    });
  }
  if (V.vagalumes) {   // vaga-lumes vagando pela mata (piscam devagar); evitam a praça do santuário
    const Vg = V.vagalumes, N = Vg.n || 80, P = nuvem(N, 0.2), cs = (Vg.cores || [0xb8ff8a]).map(cor3), [x0, z0, x1, z1] = Vg.area;
    const it = [];
    while (it.length < N) {
      const x = x0 + Math.random() * (x1 - x0), z = z0 + Math.random() * (z1 - z0);
      if (Vg.evita && Math.hypot(x - Vg.evita[0], z - Vg.evita[1]) < Vg.evita[2]) continue;
      it.push({ x, z, y: Vg.y[0] + Math.random() * (Vg.y[1] - Vg.y[0]), ph: Math.random() * 50, sp: 0.2 + Math.random() * 0.35, c: cs[it.length % cs.length] });
    }
    sistemas.push((dt, t) => {
      it.forEach((p, i) => {
        const u = t * p.sp + p.ph;
        P.pos[i * 3] = p.x + Math.sin(u) * 1.6 + Math.sin(u * 2.3) * 0.5; P.pos[i * 3 + 1] = p.y + Math.sin(u * 1.7) * 0.5; P.pos[i * 3 + 2] = p.z + Math.cos(u * 0.8) * 1.6;
        const f = Math.max(0, Math.sin(t * 1.3 + p.ph * 3)) ** 2 * (noite ? 1 : tarde ? 0.4 : 0);
        P.col[i * 3] = p.c.r * f; P.col[i * 3 + 1] = p.c.g * f; P.col[i * 3 + 2] = p.c.b * f;
      });
      P.geo.attributes.position.needsUpdate = true; P.geo.attributes.color.needsUpdate = true;
    });
  }
  if (V.brilho_mae) {   // esporos roxos caindo devagar da copa da Árvore-Mãe
    const Bm = V.brilho_mae, N = Bm.n || 40, P = nuvem(N, 0.14), c = cor3(Bm.cor || 0xc07cff);
    const it = Array.from({ length: N }, () => ({ a: Math.random() * 6.283, r: Bm.r[0] + Math.random() * (Bm.r[1] - Bm.r[0]), t: Math.random() * 12, life: 8 + Math.random() * 6, ph: Math.random() * 6 }));
    sistemas.push((dt) => {
      it.forEach((p, i) => {
        p.t += dt; if (p.t > p.life) { p.t = 0; p.a = Math.random() * 6.283; }
        const k = p.t / p.life;
        P.pos[i * 3] = Bm.c[0] + Math.cos(p.a + k) * p.r + Math.sin(p.t + p.ph) * 0.4; P.pos[i * 3 + 1] = Bm.y[1] - k * (Bm.y[1] - Bm.y[0]); P.pos[i * 3 + 2] = Bm.c[1] + Math.sin(p.a + k) * p.r;
        const f = Math.sin(Math.PI * k) * luzVida;
        P.col[i * 3] = c.r * f; P.col[i * 3 + 1] = c.g * f; P.col[i * 3 + 2] = c.b * f;
      });
      P.geo.attributes.position.needsUpdate = true; P.geo.attributes.color.needsUpdate = true;
    });
  }
  const runas = [];
  if (V.runas) {   // símbolos arcanos girando em volta do poço (desenhados aqui: traços e arcos inventados)
    const R = V.runas, N = R.n || 12;
    const glifo = (seed) => {
      const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
      let sd = seed * 9301 + 49297; const rnd = () => ((sd = (sd * 9301 + 49297) % 233280) / 233280);
      g.strokeStyle = '#fff'; g.lineCap = 'round'; g.lineJoin = 'round'; g.shadowColor = '#fff'; g.shadowBlur = 14; g.lineWidth = 7;
      for (let pass = 0; pass < 2; pass++) {
        g.beginPath(); g.arc(64, 64, 50, 0, Math.PI * 2); g.lineWidth = pass ? 3 : 4; g.stroke(); g.lineWidth = 7;
        sd = seed * 9301 + 49297;
        const k = 3 + Math.floor(rnd() * 3); g.beginPath();
        for (let i = 0; i < k; i++) { const x = 34 + rnd() * 60, y = 30 + rnd() * 68; i ? g.lineTo(x, y) : g.moveTo(x, y); }
        g.stroke();
        if (rnd() < 0.7) { g.beginPath(); g.arc(64, 64, 14 + rnd() * 16, rnd() * 3, 3 + rnd() * 3); g.stroke(); }
        if (rnd() < 0.6) { g.beginPath(); g.arc(40 + rnd() * 48, 40 + rnd() * 48, 5, 0, 7); g.fillStyle = '#fff'; g.fill(); }
      }
      const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
    };
    const texs = Array.from({ length: 7 }, (_, i) => glifo(i + 3));
    for (let i = 0; i < N; i++) {
      const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: texs[i % texs.length], color: R.cor || 0x8fe6ff, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }));
      sp.scale.setScalar(R.tam || 0.9); sp.renderOrder = 4; group.add(sp);
      runas.push({ sp, a: (i / N) * Math.PI * 2, y: R.y + (i % 3) * 0.55, ph: Math.random() * 6, r: R.r * (0.9 + (i % 2) * 0.18) });
    }
    sistemas.push((dt, t) => {
      for (const u of runas) {
        const a = u.a + t * (R.vel || 0.12) * (u.r > R.r ? -1 : 1);
        u.sp.position.set(R.c[0] + Math.cos(a) * u.r, u.y + Math.sin(t * 0.9 + u.ph) * 0.25, R.c[1] + Math.sin(a) * u.r);
        u.sp.material.opacity = (0.55 + 0.45 * Math.sin(t * 1.4 + u.ph)) * luzVida;
        u.sp.material.rotation = Math.sin(t * 0.5 + u.ph) * 0.3;
      }
    });
  }
  let noite = false, tarde = false;
  return {
    group,
    setHora(h) { noite = h === 'noite'; tarde = h === 'tarde'; luzVida = noite ? 1 : tarde ? 0.7 : 0.4; for (const b of birds) b.b.visible = !noite; },   // gaivotas dormem à noite
    update(dt, t) {
      for (const f of sistemas) f(dt, t);
      for (const g of birds) {
        if (!g.b.visible) continue;
        g.a += g.w * dt;
        const x = cx + Math.cos(g.a) * g.r, z = cz + Math.sin(g.a) * g.r, y = g.y + Math.sin(t * 0.5 + g.ph) * 2.5;
        g.b.position.set(x, y, z);
        const sg = Math.sign(g.w), tx = -Math.sin(g.a) * sg, tz = Math.cos(g.a) * sg;   // direção do voo (tangente ao círculo)
        g.b.rotation.set(0, Math.atan2(tx, tz), sg * 0.3, 'YXZ');                         // inclina para dentro da curva
        const plana = Math.sin(t * 0.3 + g.ph) > 0.3;
        const f = plana ? 0.15 : Math.sin(t * 9 + g.ph) * 0.55;
        g.wl.rotation.z = f; g.wr.rotation.z = -f;
      }
      for (const p of puffs) {
        p.t += dt; if (p.t > p.life) p.t -= p.life;
        const k = p.t / p.life;
        const up = p.tipo === 'nevoa' ? 1.2 : p.tipo === 'nevoa_mata' ? 0.5 : 3.2;
        p.sp.position.set(p.x + p.dx * k * 3 + k * 0.8, p.y + k * up * (p.tipo === 'nevoa' ? 1 : 1.4), p.z + p.dz * k * 3);
        const s = p.s0 + (p.s1 - p.s0) * k; p.sp.scale.set(s, s, s);
        p.sp.material.opacity = p.op * Math.sin(Math.PI * k) * (noite && p.tipo === 'chamine' ? 0.5 : 1);
      }
    },
  };
}

export async function buildCenario(map, { topDown = false } = {}) {
  const base = `/assets/maps/${map.cenario}/`;
  const D = await (await fetch(base + 'dados.json')).json();
  const n = D.n, x0 = D.x0, res = D.res, span = (n - 1) * res;
  const H = decodeHeights(D.relevo);
  const group = new THREE.Group();
  const W = map.w * G, Hh = map.h * G;
  const NAV = !!(D.navio && !topDown);   // navio: mar com ondas, balanço e conveses separados (navio.js)

  // ---- consultas de altura e água (usadas pelo jogo todo)
  // Vários pisos no mesmo ponto (v45, o navio de conveses empilhados): D.camadas traz, por célula, todos os pisos de
  // baixo para cima. groundAt(x, z, yRef) = o piso mais alto que fica abaixo de yRef (+ um degrau); sem yRef, o de cima.
  const CAM = (D.camadas || []).map(decodeHeights), MULTI = CAM.length > 0, DEGRAU = 0.75, VAZIO = -327;
  const topo = (x, z) => {
    const fx = Math.min(n - 1.001, Math.max(0, (x - x0) / res)), fz = Math.min(n - 1.001, Math.max(0, (z - x0) / res));
    const i = Math.floor(fx), j = Math.floor(fz), tx = fx - i, tz = fz - j, k = j * n + i;
    return (H[k] * (1 - tx) + H[k + 1] * tx) * (1 - tz) + (H[k + n] * (1 - tx) + H[k + n + 1] * tx) * tz;
  };
  const pisoNo = (k, ref) => { let b = -Infinity; for (const L of CAM) { const h = L[k]; if (h > VAZIO && h <= ref && h > b) b = h; } return b; };
  const groundAt = (x, z, yRef) => {
    if (!MULTI || yRef === undefined || yRef === null || !isFinite(yRef)) return topo(x, z);
    const fx = Math.min(n - 1.001, Math.max(0, (x - x0) / res)), fz = Math.min(n - 1.001, Math.max(0, (z - x0) / res));
    const i = Math.floor(fx), j = Math.floor(fz), tx = fx - i, tz = fz - j, k = j * n + i, ref = yRef + DEGRAU;
    const c = [pisoNo(k, ref), pisoNo(k + 1, ref), pisoNo(k + n, ref), pisoNo(k + n + 1, ref)];
    let h0 = c[(tz < 0.5 ? 0 : 2) + (tx < 0.5 ? 0 : 1)];
    if (!isFinite(h0)) h0 = Math.max(...c);
    if (!isFinite(h0)) return topo(x, z);
    for (let q = 0; q < 4; q++) if (!isFinite(c[q]) || Math.abs(c[q] - h0) > 0.9) c[q] = h0;   // beira de escotilha: não mistura pisos
    return (c[0] * (1 - tx) + c[1] * tx) * (1 - tz) + (c[2] * (1 - tx) + c[3] * tx) * tz;
  };
  // teto em cima de quem está em y (o piso de cima mais perto); Infinity = céu aberto
  const ceilingAt = (x, z, y) => {
    if (!MULTI) return Infinity;
    const fx = Math.min(n - 1, Math.max(0, Math.round((x - x0) / res))), fz = Math.min(n - 1, Math.max(0, Math.round((z - x0) / res)));
    const k = fz * n + fx; let t = Infinity;
    for (const L of CAM) { const h = L[k]; if (h > VAZIO && h > y + 1.2 && h < t) t = h; }
    return t;
  };
  // dentro do casco do navio não há mar (os conveses de baixo ficam abaixo da linha d'água)
  const NV = D.navio, casco = NV && NV.casco ? NV.casco : null;
  const dentroCasco = (x, z) => {
    if (!casco) return false;
    const u = x - NV.pivo[0], v = Math.abs(z - NV.pivo[2]);
    if (u < casco[0][0] || u > casco[casco.length - 1][0]) return false;
    let a = casco[0]; for (const b of casco) { if (b[0] >= u) { const t = (u - a[0]) / Math.max(1e-6, b[0] - a[0]); return v < a[1] + (b[1] - a[1]) * t; } a = b; }
    return false;
  };
  const rooms = D.agua.salas || [];
  const inLab = (x, z) => rooms.some(([a, b, c, d]) => x >= a && x <= c && z >= b && z <= d);
  // poças (mapas de mata): cada uma com o seu nível; fora delas não há água
  const pocas = D.agua.pocas || null;
  const pondAt = (x, z) => { for (const p of pocas) { const dx = x - p[0], dz = z - p[1]; if (dx * dx + dz * dz < p[2] * p[2]) return p[3]; } return -999; };
  // fundo do casco num ponto (a quilha no meio, subindo até perto da linha d'água no costado); null fora do casco
  const fundoCasco = (x, z) => {
    if (!casco || !dentroCasco(x, z)) return null;
    const u = x - NV.pivo[0], v = Math.abs(z - NV.pivo[2]);
    let a = casco[0], b = casco[casco.length - 1];
    for (let i = 1; i < casco.length; i++) if (casco[i][0] >= u) { a = casco[i - 1]; b = casco[i]; break; }
    const t = (u - a[0]) / Math.max(1e-6, b[0] - a[0]);
    const hw = a[1] + (b[1] - a[1]) * t, k = (a[2] ?? -4.6) + ((b[2] ?? -4.6) - (a[2] ?? -4.6)) * t;
    const r = Math.min(1, v / Math.max(0.01, hw));
    const sobe = r < 0.62 ? 0 : r < 0.86 ? 0.35 * (r - 0.62) / 0.24 : r < 0.97 ? 0.35 + 0.35 * (r - 0.86) / 0.11 : 0.7 + 0.3 * (r - 0.97) / 0.03;
    return k + (-0.3 - k) * sobe - 0.25;
  };
  // no navio: dentro do casco não há mar, a não ser por baixo dele (yRef = os pés de quem pergunta)
  const waterAt = pocas ? pondAt : (x, z, yRef) => {
    if (inLab(x, z)) return D.agua.lab;
    if (casco && dentroCasco(x, z)) { const f = fundoCasco(x, z); return yRef !== undefined && yRef !== null && f !== null && yRef < f ? D.agua.rio : -999; }
    return D.agua.rio;
  };
  // onde a criatura fica de pé: no chão, ou boiando com o peito para fora quando a água é funda (size = quadrados)
  // superfície da água com as ondas (no navio, o mar mexe; nos outros mapas é o nível parado)
  let waterTop = waterAt;
  const standAt = (x, z, size = 1, yRef) => {
    const g = groundAt(x, z, yRef), wl = waterAt(x, z), deep = 1.85 * size;
    return wl - g > deep ? wl - deep : g;
  };

  // ---- texturas
  const T = {};
  const load = (name, { srgb = true, rep = true } = {}) => texLoader.loadAsync(base + 'tex/' + name).then((t) => {
    if (srgb) t.colorSpace = THREE.SRGBColorSpace;
    if (rep) t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.anisotropy = 4; T[name.replace(/\.(jpg|png|webp)$/, '')] = t; return t;
  });
  const splat = (name) => texLoader.loadAsync(base + name).then((t) => { t.colorSpace = THREE.NoColorSpace; t.flipY = false; return t; }); // linha 0 da imagem = norte
  // o chão usa 5 papéis (lama, musgo, caverna, piso, rocha); cada mapa diz qual arquivo faz cada papel
  const TX = D.texturas || {};
  const role = { lama: TX.lama || 'lama.jpg', musgo: TX.musgo || 'musgo.jpg', caverna: TX.caverna || 'caverna.jpg', piso: TX.piso || 'piso.jpg', rocha: TX.rocha || 'rocha.jpg' };
  const loadRole = (r) => texLoader.loadAsync(base + 'tex/' + role[r]).then((t) => { t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; T['@' + r] = t; T[role[r].replace(/\.(jpg|png)$/, '')] = t; return t; });
  const FD = D.fundo || {};
  const CEU = D.ceu || null;
  const extra = D.tex_glb ? D.tex_glb.map((f) => load(f, { srgb: !/_n\./.test(f) })) : D.kit ? [] : [...['tijolo.jpg', 'ossuario.jpg', 'madeira.jpg', 'metal.jpg', 'ouro.jpg', 'agua.jpg'].map((f) => load(f)),
    ...['tijolo_n.png', 'piso_n.png', 'rocha_n.png', 'ossuario_n.png'].map((f) => load(f, { srgb: false }))];
  const [splatA, splatB] = await Promise.all([splat('mistura_a.png'), splat('mistura_b.png'),
    ...['lama', 'musgo', 'caverna', 'piso', 'rocha'].map(loadRole), ...extra,
    load('agua_n.png', { srgb: false }), ...(NAV ? [load('espuma.png', { srgb: false })] : []), ...(CEU ? [] : [load(FD.img || 'fundo.jpg')])]);
  T.fundo = CEU ? null : T[(FD.img || 'fundo.jpg').replace(/\.(jpg|png|webp)$/, '')];
  // fase 3: texturas novas, relevo, variação de grande escala e sombra de contato (fase3.json do mapa)
  const DET = await carregarDetalhe(D, base, texLoader);
  if (DET) { for (const [k, t] of Object.entries(DET.T)) if (!T[k]) T[k] = t; for (const r of ['lama', 'musgo', 'caverna', 'piso', 'rocha']) { const t = DET.papel(r); if (t) T['@' + r] = t; } }
  const ESC = TX.escalas || [7, 6, 6, 8], LIMO = TX.limo || [0.13, 0.22, 0.08], SOMBRA = TX.sombra ?? 0.35, MOLHADO = TX.molhado !== false;

  // ---- terreno: grade de alturas, mistura de 5 texturas; encostas íngremes viram rocha (projeção nos 3 eixos)
  const geo = new THREE.BufferGeometry();
  const pos = new Float32Array(n * n * 3);
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const k = (j * n + i) * 3; pos[k] = x0 + i * res; pos[k + 1] = H[j * n + i]; pos[k + 2] = x0 + j * res; }
  const idx = new Uint32Array((n - 1) * (n - 1) * 6);
  let q = 0;
  for (let j = 0; j < n - 1; j++) for (let i = 0; i < n - 1; i++) {
    const a = j * n + i, b = a + 1, c = a + n, d = c + 1;
    idx[q++] = a; idx[q++] = c; idx[q++] = b; idx[q++] = b; idx[q++] = c; idx[q++] = d;
  }
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setIndex(new THREE.BufferAttribute(idx, 1));
  geo.computeVertexNormals(); geo.computeBoundingSphere();
  const tmat = toonSoft({ color: 0xffffff });
  tmat.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, {
      tMusgo: { value: T['@musgo'] }, tLama: { value: T['@lama'] }, tCaverna: { value: T['@caverna'] }, tPiso: { value: T['@piso'] }, tRocha: { value: T['@rocha'] },
      tSplatA: { value: splatA }, tSplatB: { value: splatB }, uX0: { value: x0 }, uSpan: { value: span },
      uEsc: { value: new THREE.Vector4(...ESC) }, uLimo: { value: new THREE.Vector3(...LIMO) }, uSombra: { value: SOMBRA }, uMolhado: { value: MOLHADO ? 1 : 0 },
    });
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vWPos; varying vec3 vWNorm;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvWPos = (modelMatrix * vec4(transformed, 1.0)).xyz; vWNorm = normalize(mat3(modelMatrix) * objectNormal);');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
varying vec3 vWPos; varying vec3 vWNorm;
uniform sampler2D tMusgo, tLama, tCaverna, tPiso, tRocha, tSplatA, tSplatB; uniform float uX0, uSpan, uSombra, uMolhado; uniform vec4 uEsc; uniform vec3 uLimo;`)
      .replace('#include <map_fragment>', `
vec2 w = vWPos.xz;
vec2 suv = (w - uX0) / uSpan;
vec3 sa = texture2D(tSplatA, suv).rgb, sb = texture2D(tSplatB, suv).rgb;
// duas escalas de cada textura misturadas: some o padrão repetido quando se olha de longe
vec3 cMusgo = mix(texture2D(tMusgo, w / uEsc.y).rgb, texture2D(tMusgo, w / (uEsc.y * 3.8) + 0.37).rgb, 0.45);
vec3 cLama = mix(texture2D(tLama, w / uEsc.x).rgb, texture2D(tLama, w / (uEsc.x * 3.7) + 0.21).rgb, 0.45);
vec3 cCav = mix(texture2D(tCaverna, w / uEsc.z).rgb, texture2D(tCaverna, w / (uEsc.z * 2.8) + 0.5).rgb, 0.3);
vec3 cPiso = texture2D(tPiso, w / uEsc.w).rgb;
float s = sa.r + sa.g + sa.b + 1e-4;
vec3 col = (cLama * sa.r + cMusgo * sa.g + cCav * sa.b) / s;
col = mix(col, cPiso, sb.r);
col *= 1.0 - uSombra * sb.g;
col = mix(col, uLimo, sb.b * 0.5);
vec3 nn = normalize(vWNorm), an = abs(nn); an /= (an.x + an.y + an.z);
vec3 rock = texture2D(tRocha, vWPos.zy / 9.0).rgb * an.x + texture2D(tRocha, vWPos.xz / 9.0).rgb * an.y + texture2D(tRocha, vWPos.xy / 9.0).rgb * an.z;
col = mix(col, rock, smoothstep(0.40, 0.62, 1.0 - nn.y));
col *= mix(mix(0.7, 1.0, smoothstep(-0.45, 0.2, vWPos.y)), 1.0, 1.0 - uMolhado);        // chão molhado perto da água (covil)
diffuseColor.rgb *= col;`);
  };
  if (DET) DET.terreno(tmat);
  const terrainMesh = new THREE.Mesh(geo, tmat);
  terrainMesh.name = 'cenario_terreno';
  group.add(terrainMesh);
  if (NAV) terrainMesh.visible = false;   // navio: os pisos são do modelo; o relevo só serve para andar

  // ---- água: um quadrado por célula da grade onde o chão fica abaixo do nível; cor e transparência pela profundidade
  T.agua_n.repeat.set(0.6, 0.6);
  if (!NAV) {
    const P = [], C = [], I = [];
    const AC = (D.agua && D.agua.cor) || null, AF = (D.agua && D.agua.fundo) || null;
    const add = (x, z, wl, lab) => {
      const b = P.length / 3;
      for (const [dx, dz] of [[0, 0], [res, 0], [0, res], [res, res]]) {
        const depth = Math.max(0, wl - groundAt(x + dx, z + dz)), t = Math.min(1, depth / 2.6);
        P.push(x + dx, wl, z + dz);
        if (AC) { const k = Math.min(1, depth / 0.9); C.push(AC[0] + (AF[0] - AC[0]) * k, AC[1] + (AF[1] - AC[1]) * k, AC[2] + (AF[2] - AC[2]) * k, 0.55 + 0.4 * k); }
        else if (lab) C.push(0.24 - 0.17 * t, 0.36 - 0.22 * t, 0.15 - 0.09 * t, 0.6 + 0.27 * Math.min(1, depth / 1.6));
        else C.push(0.22 - 0.15 * t, 0.33 - 0.2 * t, 0.2 - 0.11 * t, 0.5 + 0.38 * Math.min(1, depth / 1.6));
      }
      I.push(b, b + 2, b + 1, b + 1, b + 2, b + 3);
    };
    const step = pocas ? res / 2 : res;     // poças pequenas: grade mais fina para a borda ficar redonda
    const cellsN = Math.round((n - 1) * res / step);
    for (let j = 0; j < cellsN; j++) for (let i = 0; i < cellsN; i++) {
      const x = x0 + i * step, z = x0 + j * step, cx = x + step / 2, cz = z + step / 2;
      if (pocas) {
        const wl = pondAt(cx, cz); if (wl < -900) continue;
        if (Math.min(groundAt(x, z), groundAt(x + step, z), groundAt(x, z + step), groundAt(x + step, z + step)) < wl - 0.01) {
          const b = P.length / 3;
          for (const [dx, dz] of [[0, 0], [step, 0], [0, step], [step, step]]) {
            const depth = Math.max(0, wl - groundAt(x + dx, z + dz)), k = Math.min(1, depth / 0.8);
            P.push(x + dx, wl, z + dz);
            C.push(AC[0] + (AF[0] - AC[0]) * k, AC[1] + (AF[1] - AC[1]) * k, AC[2] + (AF[2] - AC[2]) * k, 0.45 + 0.5 * k);
          }
          I.push(b, b + 2, b + 1, b + 1, b + 2, b + 3);
        }
        continue;
      }
      if (step !== res) continue;
      const lab = inLab(cx, cz), wl = lab ? D.agua.lab : D.agua.rio;
      if (!lab && D.agua.lab_area) { const [a, b, c, d] = D.agua.lab_area; if (cx > a && cx < c && cz > b && cz < d) continue; }
      const k = j * n + i;
      if (Math.min(H[k], H[k + 1], H[k + n], H[k + n + 1]) < wl - 0.02) add(x, z, wl, lab);
    }
    const wg = new THREE.BufferGeometry();
    wg.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
    wg.setAttribute('color', new THREE.Float32BufferAttribute(C, 4));
    wg.setAttribute('uv', new THREE.Float32BufferAttribute(P.filter((_, i) => i % 3 !== 1).map((v) => v / 7), 2));
    wg.setIndex(I); wg.computeVertexNormals();
    // água parada: lisa, escura e com brilho de céu nas ondulações (o relevo da textura só mexe no brilho)
    T.agua_n.repeat.set(0.6, 0.6);
    const wmat = new THREE.MeshPhongMaterial({ vertexColors: true, transparent: true, depthWrite: false, normalMap: T.agua_n, normalScale: new THREE.Vector2(0.35, 0.35), shininess: 140,
      specular: topDown ? 0x2a3328 : (pocas ? 0x9fb4c8 : 0x8fa88a), emissive: pocas ? 0x050a12 : 0x0b140d }); // vista de cima: menos brilho, para ler o fundo
    const water = new THREE.Mesh(wg, wmat); water.renderOrder = 1; water.name = 'cenario_agua';
    group.add(water);
    if (D.ceu && !topDown && !pocas) {
      // mar aberto: a mesma água continua do fim do relevo até perto do céu (um anel com o quadrado do relevo vazado)
      const R = (D.ceu.raio || 360) * 0.985, mx = (map.w * G) / 2, mz = (map.h * G) / 2;
      const sh = new THREE.Shape(); sh.absarc(mx, mz, R, 0, Math.PI * 2, false);
      const hole = new THREE.Path(); hole.moveTo(x0, x0); hole.lineTo(x0, x0 + span); hole.lineTo(x0 + span, x0 + span); hole.lineTo(x0 + span, x0); hole.lineTo(x0, x0);
      sh.holes.push(hole);
      const sg = new THREE.ShapeGeometry(sh, 64), sp = sg.attributes.position, cnt = sp.count;
      const P2 = new Float32Array(cnt * 3), C2 = new Float32Array(cnt * 4), U2 = new Float32Array(cnt * 2);
      for (let i = 0; i < cnt; i++) {
        const x = sp.getX(i), z = sp.getY(i);
        P2.set([x, D.agua.rio, z], i * 3); C2.set([AF[0], AF[1], AF[2], 0.95], i * 4); U2.set([x / 7, z / 7], i * 2);
      }
      const og = new THREE.BufferGeometry();
      og.setAttribute('position', new THREE.BufferAttribute(P2, 3)); og.setAttribute('color', new THREE.BufferAttribute(C2, 4)); og.setAttribute('uv', new THREE.BufferAttribute(U2, 2));
      const idx = Array.from(sg.index.array); for (let i = 0; i < idx.length; i += 3) { const t = idx[i + 1]; idx[i + 1] = idx[i + 2]; idx[i + 2] = t; }   // de frente para cima
      og.setIndex(idx); og.computeVertexNormals(); sg.dispose();
      const oceano = new THREE.Mesh(og, wmat); oceano.renderOrder = 1; oceano.name = 'cenario_oceano'; group.add(oceano);
    }
    group.userData.water = water;
  }

  // ---- vegetação (árvores, juncos, ninfeias, pedras) e as ruínas modeladas
  if (D.vegetacao && D.vegetacao.length) group.add(plantGroup(D.vegetacao, { topDown }));
  const mats = new Map();
  if (D.kit) {
    const kits = [base + D.kit, ...(D.kit_extra || []).map((f) => base + f)];
    const kit = await loadKit(kits, { texBase: base + 'tex/', topDown });
    const kitGroup = instanceKit(kit, D.instancias || {}, { topDown, origin: x0 }); kitGroup.name = 'cenario_kit';
    group.add(kitGroup);
  }
  const glbName = D.glb || (D.kit ? null : 'covil.glb');
  const gltf = glbName ? await gltfLoader.loadAsync(base + glbName, Carregando.onProgress(base + glbName)) : null;
  const conv = (src) => {
    if (mats.has(src)) return mats.get(src);
    const ex = DET ? DET.extras(src.name, src.userData || {}) : (src.userData || {});
    let m;
    if (ex.glow) {
      m = new THREE.MeshBasicMaterial({ color: ex.tex ? new THREE.Color(1, 1, 1) : src.color.clone(), map: ex.tex ? T[ex.tex] : null });
      // brilho > 1: à noite a janela acesa passa de 1 e a passada da noite não escurece (luz própria)
      if (ex.brilho) glowMats.push({ m, base: m.color.clone(), brilho: ex.brilho, dia: ex.tex ? T[ex.tex] : null, noite: ex.tex_noite ? T[ex.tex_noite] : null });
    } else if (ex.aditivo) {
      // luz pintada (runas, brilho da água, raio de luar): soma cor, preto = transparente; não grava profundidade
      m = new THREE.MeshBasicMaterial({ map: ex.tex ? T[ex.tex] : null, color: src.color.clone(), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false });
      if (ex.tex) { const c = m.color; const mx = Math.max(c.r, c.g, c.b) || 1; c.multiplyScalar(1 / mx); }
      glowMats.push({ m, base: m.color.clone(), brilho: ex.brilho || 1, dia: null, noite: null, aditivo: true });
    } else if (ex.recorte) {
      // folhas e flores: cartões com recorte (sem ordenar transparência)
      m = toonSoft({ map: T[ex.tex], alphaTest: 0.45, side: THREE.DoubleSide, color: src.color.clone() });
      if (ex.vento) balancaFolha(m, ex.vento);
    } else if (ex.cascata) {
      // água que corre: a textura desliza ao longo da faixa
      const t = T[ex.tex].clone(); t.needsUpdate = true; flowTex.push({ t, v: ex.cascata });
      m = new THREE.MeshBasicMaterial({ map: t, color: 0xf2fbff, transparent: true, opacity: Math.min(1, (ex.opacity || 0.85) * 1.1), depthWrite: false, side: THREE.DoubleSide });
    } else if (ex.glass) m = new THREE.MeshPhongMaterial({ color: src.color.clone(), map: ex.tex ? T[ex.tex] : null, transparent: true, opacity: ex.opacity || 0.35, depthWrite: false, side: THREE.DoubleSide, shininess: 90, specular: 0x667766 });
    else {
      m = toonSoft({ color: ex.tex ? 0xffffff : src.color.clone(), map: ex.tex ? T[ex.tex] : null, normalMap: ex.normal ? T[ex.normal] : null });
      if (ex.tex && ex.cor) m.color.setRGB(...ex.cor);   // textura tingida
      addRimSpec(m, { rim: ex.rim || 0, spec: ex.spec || 0, specSize: ex.spec ? 0.86 : 0.9 });
      if (ex.dupla) m.side = THREE.DoubleSide;
      if (ex.onda) ondula(m, ex.onda, ex.onda_eixo || 'v');
      if (DET) DET.aplicar(m, ex, T);
    }
    if (!m.name) m.name = src.name || '';   // o nome do material do GLB (ajuda a achar a peça nas ferramentas)
    mats.set(src, m); return m;
  };
  const glowMats = [], flowTex = [], spinners = [], telhados = [], bobbers = [], pendulos = [];
  if (gltf) {
    gltf.scene.traverse((o) => {
      const ud = o.userData || {};
      // TELHADO_*: telhados, andar de cima e cúpula (somem na visão de cima); gira_eixo: peças que giram
      if (/^TELHADO/.test(o.name) || ud.telhado) { telhados.push(o); if (topDown) o.visible = false; }
      if (ud.balanca) bobbers.push({ o, y0: o.position.y, rz: o.rotation.z, rx: o.rotation.x, a: ud.balanca, f: 0.7 + Math.random() * 0.3 });
      if (ud.pendulo && !(NAV && ud.navio_balanca)) pendulos.push({ o, rz: o.rotation.z, a: ud.pendulo });
      if (ud.gira_eixo) spinners.push({ o, ax: new THREE.Vector3(ud.gira_eixo === 'x' ? 1 : 0, ud.gira_eixo === 'y' ? 1 : 0, ud.gira_eixo === 'z' ? 1 : 0), v: ud.gira_vel || 0.3 });
      if (!o.isMesh) return;
      o.material = Array.isArray(o.material) ? o.material.map(conv) : conv(o.material);
      if (o.isInstancedMesh) o.computeBoundingSphere();
    });
    group.add(gltf.scene);
  }

  // ---- fundo: pântano distante num cilindro em volta de tudo, e um chão longe da cor da névoa
  const backdrop = new THREE.Group();
  if (!topDown && CEU) {
    // céu aberto: esfera com o panorama do horário (estrelas à noite), o mar distante já pintado nele
    const ceuTex = {};
    const loadCeu = (h) => ceuTex[h] || (ceuTex[h] = texLoader.loadAsync(base + CEU[h]).then((t) => { t.colorSpace = THREE.SRGBColorSpace; return t; }));
    const ceuMat = new THREE.MeshBasicMaterial({ map: await loadCeu('dia'), side: THREE.BackSide, fog: false, depthWrite: false });
    const sph = new THREE.Mesh(new THREE.SphereGeometry(CEU.raio || 360, 96, 48), ceuMat);
    sph.scale.x = -1;   // vista de dentro: desespelha o panorama
    sph.position.set(W / 2, CEU.y ?? 0, Hh / 2); sph.renderOrder = -1; sph.frustumCulled = false; sph.name = 'ceu';
    const AFc = (D.agua && D.agua.fundo) || FD.chao || [0.02, 0.05, 0.1];
    const far = new THREE.Mesh(new THREE.CircleGeometry((CEU.raio || 360) * 0.985, 64), new THREE.MeshBasicMaterial({ color: new THREE.Color(...AFc) }));
    far.rotation.x = -Math.PI / 2; far.position.set(W / 2, (D.agua.rio ?? 0) - 0.6, Hh / 2);
    if (NAV) backdrop.add(sph); else backdrop.add(sph, far);   // no navio o mar com ondas vai até o céu (sem o disco de fundo)
    group.add(backdrop);
    let pedida = 'dia';
    backdrop.userData.setHora = (h) => {
      const k = h === 'noite' ? 'noite' : h === 'tarde' ? 'tarde' : 'dia'; pedida = k;
      loadCeu(k).then((t) => { if (pedida === k) { ceuMat.map = t; ceuMat.needsUpdate = true; } }).catch(() => {});
    };
  } else if (!topDown) {
    // cilindro alto: a imagem ocupa só a faixa de baixo (130 unidades); acima, a cor do céu da própria imagem continua
    // até bem alto, para a borda do cilindro não aparecer contra o céu
    const RAD = FD.raio || 230, BASE = FD.base ?? -35, IMG = FD.faixa || 130, CH = Math.max(420, IMG * 2.6);
    const cyl = new THREE.Mesh(new THREE.CylinderGeometry(RAD, RAD, CH, 96, 1, true),
      new THREE.MeshBasicMaterial({ map: T.fundo, side: THREE.BackSide, fog: false, depthWrite: false, transparent: /\.(png|webp)$/.test(FD.img || '') }));  // a parte de cima some no céu do jogo
    T.fundo.wrapS = THREE.RepeatWrapping; T.fundo.wrapT = THREE.ClampToEdgeWrapping; T.fundo.repeat.set(FD.repetir || 2, CH / IMG);
    cyl.position.set(W / 2, BASE + CH / 2, Hh / 2); cyl.renderOrder = -1;
    const far = new THREE.Mesh(new THREE.CircleGeometry(RAD * 2.3, 48), new THREE.MeshBasicMaterial({ color: FD.chao ? new THREE.Color(...FD.chao) : 0x3c4a38 }));
    far.rotation.x = -Math.PI / 2; far.position.set(W / 2, FD.chao_y ?? -1.6, Hh / 2);
    backdrop.add(cyl, far);
    group.add(backdrop);
  }

  // ---- navio: o mar, o balanço e os conveses (o céu entra no mundo de fora, que balança ao contrário)
  const nav = NAV ? criarNavio(D, { group, gltfScene: gltf ? gltf.scene : null, T, base }) : null;
  if (nav) waterTop = (x, z, yRef) => { const wl = waterAt(x, z, yRef); return wl < -900 ? wl : nav.superficie(x, z); };
  if (nav) nav.externo.add(backdrop);

  // ---- vida do mapa: gaivotas voando em volta, fumaça das chaminés, névoa da cascata
  let vida = null;
  if (D.vida && !topDown) {
    try { vida = makeVida(await (await fetch(base + D.vida)).json(), { cx: W / 2, cz: Hh / 2 }); group.add(vida.group); } catch (e) { vida = null; }
  }

  // ---- NPCs do mapa (o common.js monta os modelos; aqui só a rotina)
  let npcSpec = null;
  if (D.npcs) { try { npcSpec = await (await fetch(base + D.npcs)).json(); } catch (e) { npcSpec = null; } }

  // ---- dados de jogo
  // trechos de parede: top/bot = alturas absolutas (bot: só nos mapas de vários pisos)
  const segments = D.colisao.map(([x1, z1, x2, z2, top, bot]) => ({ x1, z1, x2, z2, top, bot: bot === undefined ? -999 : bot }));
  let cells = (map.terrain && map.terrain.cells) || '';
  const W2 = map.w;
  const charAt = (x, z) => { const i = Math.floor(x / G), j = Math.floor(z / G); return i < 0 || j < 0 || i >= W2 || j >= map.h ? '' : cells[j * W2 + i]; };
  const DIFF = new Set(['a', 'l', 'b', 'm']), SLOW = { a: 0.55, l: 0.8, b: 0.75 };
  let tWater = 0;
  const terrain = {
    obstacles: D.obstaculos.map(([x, z, r, bot, top]) => ({ x, z, r, bot: bot === undefined ? -999 : bot, top: top === undefined ? 999 : top })), biome: { id: D.bioma },
    charAt, costAt: (x, z) => (DIFF.has(charAt(x, z)) ? 2 : 1), isDifficult: (x, z) => DIFF.has(charAt(x, z)), slowAt: (x, z) => SLOW[charAt(x, z)] || 1,
    // o mestre pode repintar o custo dos quadrados; o visual do cenário continua o mesmo
    set(c) { if (typeof c === 'string' && c.length === cells.length) cells = c; },
    update(dt, foco) {
      tWater += dt; kitWind.value = tWater; T.agua_n.offset.set(-tWater * 0.006 + (nav ? tWater * (D.navio.velocidade || 0) * 0.6 / 7 : 0), tWater * 0.009);
      if (nav) nav.update(dt, foco);
      for (const f of flowTex) f.t.offset.y = (f.t.offset.y - dt * f.v) % 1;
      for (const s of spinners) s.o.rotateOnAxis(s.ax, s.v * dt);
      ondaTempo.value = tWater;
      for (const b of bobbers) { b.o.position.y = b.y0 + Math.sin(tWater * b.f) * b.a; b.o.rotation.z = b.rz + Math.sin(tWater * b.f * 0.8 + 1) * b.a * 0.35; b.o.rotation.x = b.rx + Math.sin(tWater * b.f * 0.6 + 2) * b.a * 0.25; }
      for (const p of pendulos) p.o.rotation.z = p.rz + Math.sin(tWater * 2.6) * p.a;
      if (vida) vida.update(dt, tWater);
    },
    dispose() {
      geo.dispose(); tmat.dispose();
      for (const t of new Set(Object.values(T))) if (t) t.dispose();
      for (const f of flowTex) f.t.dispose(); splatA.dispose(); splatB.dispose();
      for (const m of mats.values()) m.dispose();
      group.traverse((o) => { if (o.userData && o.userData.dispose) o.userData.dispose(); if (o.geometry) o.geometry.dispose(); });
    },
    group: new THREE.Group(),
  };
  // horário: troca o céu e acende as janelas à noite
  const setHora = (h) => {
    if (backdrop.userData.setHora) backdrop.userData.setHora(h);
    for (const g of glowMats) {
      g.m.color.copy(g.base).multiplyScalar(g.aditivo ? (h === 'noite' ? g.brilho : h === 'tarde' ? 0.75 : 0.45) : h === 'noite' ? g.brilho : g.dia ? 1 : 0.85);
      if (g.noite) { const want = h === 'noite' ? g.noite : g.dia; if (g.m.map !== want) { g.m.map = want; g.m.needsUpdate = true; } }
    }
    if (vida) vida.setHora(h);
    if (nav) nav.setNoite(h === 'noite' ? 1 : h === 'tarde' ? 0.3 : 0);
  };
  // telhados: o jogador os esconde na visão tática (olhando de cima)
  const setTelhados = (v) => { for (const o of telhados) o.visible = v && !topDown; };
  return { group, segments, doors: [], terrain, cenario: map.cenario, groundAt, ceilingAt, andares: MULTI, conveses: NV && NV.conveses ? NV.conveses : null, standAt, waterAt, fundoCasco, waterTop: (x, z, yRef) => waterTop(x, z, yRef), backdrop, bounds: { w: W, h: Hh },
    setHora, setTelhados, temTelhados: telhados.length > 0, luar: CEU ? CEU.luar || 0 : 0, ceuAberto: !!CEU, npcSpec, navio: nav, ceuRaio: CEU ? CEU.raio || 360 : 0 };
}
