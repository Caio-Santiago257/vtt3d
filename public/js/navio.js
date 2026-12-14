// Navio: o mar com ondas, a espuma no casco e a esteira, o balanço e os conveses (A, B, C).
//
// O navio e quem está nele não se mexem no mundo do jogo (a física, a colisão e a rede continuam iguais):
// quem balança é o mundo de fora — o mar e o céu giram ao contrário em volta do navio. De dentro, é a mesma coisa
// que ver o navio jogar no mar. Na visão tática e no canhão o balanço some devagar (mapa parado para mirar).
// Os conveses de baixo (B e C) ficam longe, embaixo do mar: quando a câmera entra num deles, o mar, o céu e os
// outros conveses somem (dados.json → navio.regioes).
import * as THREE from 'three';

const NW = 4;                       // ondas somadas
export function criarNavio(D, { group, gltfScene, T, base }) {
  const NV = D.navio;
  const [px, , pz] = NV.pivo;
  const R = (D.ceu && D.ceu.raio ? D.ceu.raio : 1000) * 0.985;
  const externo = new THREE.Group(); externo.name = 'navio_externo';
  externo.matrixAutoUpdate = false;
  group.add(externo);

  // ---- ondas (iguais no shader e na conta da altura, para a espuma e os efeitos caírem no lugar certo)
  const ondas = (NV.ondas || []).slice(0, NW);
  while (ondas.length < NW) ondas.push([0, 10, 0, 1]);
  const V = NV.velocidade || 0;
  const W4 = ondas.map(([A, L, ang, sp]) => {
    const k = (2 * Math.PI) / L, w = Math.sqrt(9.8 * 0.75 * k) * sp * 0.55;   // dispersão de águas fundas (unidades do jogo), mais calma
    return { A, k, w, dx: Math.cos(ang), dz: Math.sin(ang) };
  });
  const uOnd = W4.map((o) => new THREE.Vector4(o.dx, o.dz, o.k, o.w));
  const uAmp = new THREE.Vector4(...W4.map((o) => o.A));
  const tempo = { value: 0 };
  const altura = (x, z, t) => {
    let h = 0;
    for (const o of W4) h += o.A * Math.sin(o.k * (o.dx * (x + V * t) + o.dz * z) - o.w * t);
    return h;
  };

  // ---- malha do mar: anéis em volta do navio (densos perto, ralos longe)
  const NR = 150, NS = 256;
  const P = new Float32Array((NR + 1) * NS * 3), UV = new Float32Array((NR + 1) * NS * 2);
  for (let i = 0; i <= NR; i++) {
    const r = R * Math.pow(i / NR, 2.15);
    for (let j = 0; j < NS; j++) {
      const a = (j / NS) * Math.PI * 2, x = px + Math.cos(a) * r, z = pz + Math.sin(a) * r, q = i * NS + j;
      P[q * 3] = x; P[q * 3 + 1] = 0; P[q * 3 + 2] = z; UV[q * 2] = x / 7; UV[q * 2 + 1] = z / 7;
    }
  }
  const idx = [];
  for (let i = 0; i < NR; i++) for (let j = 0; j < NS; j++) {
    const a = i * NS + j, b = i * NS + ((j + 1) % NS), c = (i + 1) * NS + j, d = (i + 1) * NS + ((j + 1) % NS);
    idx.push(a, b, c, b, d, c);   // de frente para cima
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(P, 3)); geo.setAttribute('uv', new THREE.BufferAttribute(UV, 2));
  geo.setIndex(idx); geo.computeVertexNormals();
  geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(px, 0, pz), R + 5);

  // casco na linha d'água (meia boca por u) para a espuma
  const casco = NV.casco || [];
  const NC = 54;
  const hwArr = new Float32Array(NC); const u0 = NV.u0, u1 = NV.u1;
  for (let i = 0; i < NC; i++) {
    const u = u0 + ((u1 - u0) * i) / (NC - 1);
    let w = 0;
    for (let k = 0; k < casco.length - 1; k++) if (u >= casco[k][0] && u <= casco[k + 1][0]) { const t = (u - casco[k][0]) / (casco[k + 1][0] - casco[k][0] || 1); w = casco[k][1] + (casco[k + 1][1] - casco[k][1]) * t; break; }
    hwArr[i] = w;
  }
  const espuma = T.espuma || null;
  if (espuma) { espuma.wrapS = espuma.wrapT = THREE.RepeatWrapping; }
  const AF = (D.agua && D.agua.fundo) || [0.01, 0.06, 0.12], AC = (D.agua && D.agua.cor) || [0.05, 0.19, 0.29];
  const nmap = T.agua_n;
  const mat = new THREE.MeshPhongMaterial({ color: new THREE.Color(AC[0] * 0.5, AC[1] * 0.52, AC[2] * 0.6), specular: 0x7890a4, shininess: 80, normalMap: nmap,
    normalScale: new THREE.Vector2(0.45, 0.45), emissive: new THREE.Color(AF[0] * 0.7, AF[1] * 0.7, AF[2] * 0.7) });
  const U = { uT: tempo, uOnd: { value: uOnd }, uAmp: { value: uAmp }, uV: { value: V }, uPiv: { value: new THREE.Vector2(px, pz) },
    uHw: { value: hwArr }, uU0: { value: u0 }, uU1: { value: u1 }, uEsp: { value: espuma }, uFundo: { value: new THREE.Color(...AF) },
    uCeu: { value: new THREE.Color(0.36, 0.5, 0.62) }, uNoite: { value: 0 } };
  mat.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, U);
    sh.vertexShader = `uniform float uT; uniform vec4 uOnd[${NW}]; uniform vec4 uAmp; uniform float uV; uniform vec2 uPiv;
      varying vec3 vWP; varying float vCrista;\n` + sh.vertexShader
      .replace('#include <beginnormal_vertex>', `
        vec3 wDisp = vec3(0.0); float dhx = 0.0, dhz = 0.0; vCrista = 0.0;
        {
          float r = length(position.xz - uPiv);
          float longe = 1.0 - smoothstep(260.0, 1000.0, r);
          float amps[${NW}]; amps[0] = uAmp.x; amps[1] = uAmp.y; amps[2] = uAmp.z; amps[3] = uAmp.w;
          for (int i = 0; i < ${NW}; i++) {
            vec4 o = uOnd[i];
            float A = amps[i] * (i > 1 ? longe * longe : longe);
            float ph = o.z * (o.x * (position.x + uV * uT) + o.y * position.z) - o.w * uT;
            float s = sin(ph), c = cos(ph);
            wDisp.y += A * s;
            wDisp.xz -= o.xy * (A * 0.55) * c;          // crista mais fina (Gerstner)
            dhx += A * o.z * o.x * c; dhz += A * o.z * o.y * c;
            vCrista += A * s;
          }
        }
        vec3 objectNormal = normalize(vec3(-dhx, 1.0, -dhz));
        #ifdef USE_TANGENT
        vec3 objectTangent = vec3(tangent.xyz);
        #endif`)
      .replace('#include <begin_vertex>', 'vec3 transformed = position + wDisp;')
      .replace('#include <project_vertex>', '#include <project_vertex>\n vWP = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = `uniform float uT; uniform float uV; uniform vec2 uPiv; uniform float uHw[${NC}]; uniform float uU0; uniform float uU1;
      uniform sampler2D uEsp; uniform vec3 uFundo; uniform vec3 uCeu; uniform float uNoite; varying vec3 vWP; varying float vCrista;
      float hwAt(float u) {
        float f = clamp((u - uU0) / (uU1 - uU0), 0.0, 1.0) * ${NC - 1}.0;
        int i = int(floor(f)); float t = fract(f);
        return mix(uHw[i], uHw[min(i + 1, ${NC - 1})], t);
      }\n` + sh.fragmentShader
      .replace('#include <color_fragment>', `#include <color_fragment>
        {
          // espuma: em volta do casco (mais na proa), a onda da proa e a esteira que fica para trás
          float u = vWP.x - uPiv.x, v = vWP.z - uPiv.y;
          float perto = step(abs(v), 45.0) * step(uU0 - 260.0, u) * step(u, uU1 + 25.0);   // longe do navio não há espuma (poupa o celular)
          if (perto > 0.5) {
          float dentro = step(uU0, u) * step(u, uU1);
          float d = abs(v) - hwAt(u);
          float casco = dentro * (1.0 - smoothstep(0.0, 1.5 + 1.2 * smoothstep(uU1 - 14.0, uU1, u), d));
          float proa = smoothstep(uU1 + 3.0, uU1 - 6.0, u) * step(uU1 - 14.0, u) * (1.0 - smoothstep(0.0, 3.5, abs(d - 0.8)));
          float tras = max(0.0, uU0 - u);
          float esteira = step(u, uU0 + 1.0) * (1.0 - smoothstep(1.5 + tras * 0.14, 3.2 + tras * 0.24, abs(v))) * exp(-tras / 38.0) * (0.55 + 0.45 * smoothstep(0.0, 6.0, abs(v) - tras * 0.05));
          vec2 q = vec2(vWP.x + uV * uT, vWP.z) / 9.0;
          float n1 = texture2D(uEsp, q).a, n2 = texture2D(uEsp, q * 2.3 + vec2(0.37, uT * 0.02)).a;
          float padrao = clamp(n1 * 0.7 + n2 * 0.6, 0.0, 1.0);
          float esp = clamp(max(casco * 0.85, max(proa * 0.9, esteira * 0.6)) * (0.2 + padrao) + smoothstep(0.5, 0.68, vCrista) * padrao * 0.18, 0.0, 1.0);
          vec3 Vd = normalize(cameraPosition - vWP);
          float fr = pow(1.0 - clamp(Vd.y, 0.0, 1.0), 5.0);
          diffuseColor.rgb = mix(diffuseColor.rgb, uCeu * (1.0 - uNoite * 0.85), fr * 0.4);
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.93, 0.96, 0.98) * (1.0 - uNoite * 0.6), esp * 0.85);
          diffuseColor.a = max(mix(0.6, 0.97, pow(1.0 - clamp(Vd.y, 0.0, 1.0), 2.0)), esp);
          } else {
            vec3 Vd = normalize(cameraPosition - vWP);
            float fr = pow(1.0 - clamp(Vd.y, 0.0, 1.0), 5.0);
            diffuseColor.rgb = mix(diffuseColor.rgb, uCeu * (1.0 - uNoite * 0.85), fr * 0.4);
            diffuseColor.a = mix(0.6, 0.97, pow(1.0 - clamp(Vd.y, 0.0, 1.0), 2.0));
          }
          // v44: dá para ver quem nada (e o casco) debaixo da superfície; de longe e rasante a água fica opaca
          diffuseColor.a = mix(diffuseColor.a, 1.0, smoothstep(40.0, 140.0, length(cameraPosition - vWP)));
          if (!gl_FrontFacing) { diffuseColor.rgb = vec3(0.12, 0.34, 0.42) * (1.0 - uNoite * 0.7); diffuseColor.a = 0.8; }   // vista de baixo (mergulhando)
        }`);
  };
  mat.customProgramCacheKey = () => 'navio_mar';
  mat.transparent = true; mat.side = THREE.DoubleSide;
  const mar = new THREE.Mesh(geo, mat); mar.name = 'navio_mar'; mar.frustumCulled = false; mar.renderOrder = 1;
  externo.add(mar);
  // o fundo do mar (v44): um disco escuro abaixo da superfície, para a água transparente mostrar profundidade
  const abismo = new THREE.Mesh(new THREE.CircleGeometry(R, 64).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: new THREE.Color(AF[0] * 0.9, AF[1] * 0.9, AF[2] * 0.9), fog: true }));
  abismo.position.set(px, -7, pz); abismo.name = 'navio_abismo';
  externo.add(abismo);

  // ---- conveses: separa os objetos do GLB por nível (extra "nivel") em grupos que somem juntos
  const niveis = {};
  const pendulos = [];
  if (gltfScene) {
    const lista = [];
    gltfScene.traverse((o) => { if (o.userData && o.userData.nivel && o.parent === gltfScene) lista.push(o); });
    for (const o of lista) {
      const nv = o.userData.nivel;
      if (!niveis[nv]) { niveis[nv] = new THREE.Group(); niveis[nv].name = 'nivel_' + nv; gltfScene.add(niveis[nv]); }
      niveis[nv].add(o);
      if (o.userData.navio_balanca) pendulos.push({ o, rx: o.rotation.x, rz: o.rotation.z, k: 1 });
    }
  }
  const reg = NV.regioes || {};
  const nivelDe = (x, z) => {
    for (const k of Object.keys(reg)) { const [a, b, c, d] = reg[k]; if (x >= a && x <= c && z >= b && z <= d) return k; }
    return 'A';
  };

  // ---- balanço (rolagem em volta de x, arfagem em volta de z, subida); amortecido para mirar
  const BL = NV.balanco || { rolagem: 2, arfagem: 0.7, subida: 0.15 };
  const deg = Math.PI / 180;
  let k = 1, alvoK = 1, t = 0;
  const estado = { rol: 0, arf: 0, sub: 0 };
  const mShip = new THREE.Matrix4(), tmp = new THREE.Matrix4(), piv = new THREE.Vector3(px, 0, pz);
  let atual = 'A', forca = null, extVisivel = true;
  const _v = new THREE.Vector3();
  const api = {
    externo, mar, altura: (x, z) => altura(x, z, t), nivelDe, niveis,
    // altura da superfície do mar num ponto do mundo (com as ondas e o balanço): quem nada boia aqui
    superficie(x, z) {
      _v.set(x, 0, z).applyMatrix4(mShip);
      _v.y = altura(_v.x, _v.z, t);
      return _v.applyMatrix4(externo.matrix).y;
    },
    get nivel() { return atual; },
    forcarNivel(n) { forca = n || null; },
    setBalanco(v) { alvoK = Math.max(0, Math.min(1, v)); },
    estado,
    setNoite(n) { U.uNoite.value = n; },
    update(dt, foco) {
      t += dt; tempo.value = t;
      k += (alvoK - k) * Math.min(1, dt * 1.2);
      // movimento suave: duas senoides de períodos diferentes em cada eixo (nunca repete igual)
      estado.rol = k * BL.rolagem * deg * (Math.sin(t * 0.84) * 0.8 + Math.sin(t * 0.53 + 1.1) * 0.35);
      estado.arf = k * BL.arfagem * deg * (Math.sin(t * 1.12 + 0.4) * 0.75 + Math.sin(t * 0.71 + 2.0) * 0.35);
      estado.sub = k * BL.subida * (Math.sin(t * 0.95 + 0.7) * 0.8 + Math.sin(t * 0.6) * 0.3);
      mShip.makeTranslation(piv.x, piv.y + estado.sub, piv.z)
        .multiply(tmp.makeRotationX(estado.rol)).multiply(tmp.makeRotationZ(estado.arf))
        .multiply(tmp.makeTranslation(-piv.x, -piv.y, -piv.z));
      externo.matrix.copy(mShip).invert(); externo.matrixWorldNeedsUpdate = true;
      // o que pende do teto (redes, lustre) fica de prumo: em relação ao navio balança ao contrário
      for (const p of pendulos) { p.o.rotation.x = p.rx - estado.rol; p.o.rotation.z = p.rz + estado.arf * 0.6; }
      // nível da câmera: mostra só o convés onde ela está (e o mar só no de cima)
      const n = forca || (foco ? nivelDe(foco.x, foco.z) : 'A');
      if (n !== atual) atual = n;
      for (const key of Object.keys(niveis)) niveis[key].visible = key === atual;
      const ext = atual === 'A';
      if (ext !== extVisivel) { externo.visible = ext; extVisivel = ext; }
    },
  };
  return api;
}
