
// ================================================================ 1.5: resto das assinaturas
// Formas da regra: o diretor passa op.area (a mesma área do servidor: forma, tam em metros, ox/oz origem, cx/cz centro,
// dir em radianos, y do chão) e op.de (o ponto de saída na mão ou na cabeça). Tamanhos em metros viram unidades (M2U).
const M2U_ = 4 / 3;
const dirDe = (a) => { const d = a && Number.isFinite(a.dir) ? a.dir : 0; return V(Math.sin(d), 0, Math.cos(d)); };

// feixe reto entre dois pontos, sempre virado para a câmera (raios, relâmpago)
function feixe(ctx, cor, largura = 0.3) {
  const q = quadro(ctx.cena, RUIDO + `uniform float uT, uK; uniform vec3 uCor; varying vec2 vUv;
    void main(){ float y = abs(vUv.y * 2.0 - 1.0); float n = vn(vec3(vUv.x * 30.0 - uT * 20.0, 0.0, uT));
      float miolo = smoothstep(0.35, 0.0, y), borda = smoothstep(1.0, 0.2, y) * (0.5 + 0.5 * n);
      float a = max(miolo, borda * 0.6) * uK * smoothstep(0.0, 0.03, vUv.x) * smoothstep(1.0, 0.97, vUv.x);
      gl_FragColor = vec4(mix(uCor, vec3(1.0), miolo * 0.7) * a, a); }`, { uCor: { value: C(cor) } }, { ordem: 33 });
  const meio = V(), d = V(), vis = V(), lado = V(), m4 = new THREE.Matrix4();
  return {
    q,
    set(de, ate, t) {
      meio.addVectors(de, ate).multiplyScalar(0.5); d.subVectors(ate, de); const L = d.length() || 0.001; d.multiplyScalar(1 / L);
      vis.subVectors(ctx.cam().position, meio).normalize(); lado.crossVectors(d, vis).normalize(); const n = V().crossVectors(lado, d);
      m4.makeBasis(d, lado, n); q.quaternion.setFromRotationMatrix(m4); q.position.copy(meio); q.scale.set(L, largura, 1); q.material.uniforms.uT.value = t;
    },
    remover() { remover(q); },
  };
}
const FRAG_CONE = RUIDO + `
uniform float uT, uK; uniform vec3 uA, uB, uF; varying vec2 vUv;
void main(){ float x = vUv.x; float y = vUv.y;                  // y: 0 na boca, 1 na ponta da área
  float n = fbm(vec3(x * 6.0, y * 4.0 - uT * 5.0, uT * 0.8));
  float corpo = smoothstep(0.0, 0.25, 1.0 - abs(x * 2.0 - 1.0) + (n - 0.5) * 0.6) * smoothstep(1.05, 0.55, y + (n - 0.5) * 0.4);
  float t = clamp(1.0 - y * 0.9 + (n - 0.5) * 0.6, 0.0, 1.0);
  vec3 c = mix(uF, mix(uB, uA, smoothstep(0.45, 0.95, t)), smoothstep(0.1, 0.5, t));
  float a = corpo * uK * (0.55 + 0.45 * n);
  gl_FragColor = vec4(c, a); }`;

// leque/cone que sai de op.de na direção da área (Mãos Flamejantes, Sopro do Dragão)
EFEITOS.cone_elemental = (ctx, op) => {
  const a = op.area || {}, comp = (a.tam || 4.5) * M2U_, dir = dirDe(a), base = op.de ? op.de.clone() : op.p.clone();
  const cores = op.cores || [0xfff0a0, 0xff6a18, 0x3a1408];
  const mats = [], planos = [];
  for (let i = 0; i < (ctx.qual === 'leve' ? 2 : 3); i++) {   // folhas cruzadas formam o volume do cone
    const q = quadro(ctx.cena, FRAG_CONE, { uA: { value: C(cores[0]) }, uB: { value: C(cores[1]) }, uF: { value: C(cores[2]) } }, { aditiva: !!op.aditivo, ordem: 28 });
    q.geometry.translate(0, 0.5, 0); planos.push(q); mats.push(q.material);
  }
  const brasas = new Particulas(ctx.cena, 160, { forma: 0, gravidade: op.baixo ? 1.5 : -0.6, arrasto: 1.2 });
  const fumo = new Particulas(ctx.cena, 60, { forma: 2, aditiva: false, gravidade: -0.8, arrasto: 1.0 });
  const larg = comp * 1.0;   // cone da regra: a largura na ponta é igual ao comprimento
  let t = 0; const dur = op.dur || 0.9;
  return {
    update(dt) {
      t += dt; const kIn = ease.saida(Math.min(1, t / 0.18)), kOut = Math.max(0, Math.min(1, (dur - t) / 0.35));
      const giro = Math.atan2(dir.x, dir.z);
      planos.forEach((q, i) => {
        q.position.copy(base); if (op.baixo) q.position.y -= 0.5;
        q.rotation.set(Math.PI / 2, 0, 0); q.rotateOnWorldAxis(V(0, 1, 0), giro);
        q.rotateOnAxis(V(0, 1, 0), (i - 1) * 0.9);
        q.scale.set(larg * (op.baixo ? 1.0 : 0.8), comp * kIn, 1);
        q.material.uniforms.uT.value = t + i; q.material.uniforms.uK.value = kIn * kOut * (op.baixo ? 0.9 : 0.8);
      });
      const n = t < dur ? quantos(ctx, 90) * dt : 0;
      for (let i = 0; i < n; i++) {
        const ang = (ctx.rng() - 0.5) * 0.95, v = dir.clone().applyAxisAngle(V(0, 1, 0), ang).multiplyScalar(comp / 0.55 * (0.7 + 0.4 * ctx.rng()));
        v.y = (ctx.rng() - 0.4) * (op.baixo ? 0.8 : 2.0);
        brasas.emitir(base, v, 0.5 + ctx.rng() * 0.2, 0.18 + ctx.rng() * 0.2, C(cores[0]), C(cores[1]));
        if (i % 3 === 0) fumo.emitir(base.clone().addScaledVector(dir, comp * 0.5), V(v.x * 0.15, 0.8, v.z * 0.15), 1.2, 0.8 + ctx.rng() * 0.6, C(0x2a1c18), C(0x0c0808));
      }
      brasas.update(dt, ctx.alturaTela()); fumo.update(dt, ctx.alturaTela());
      ctx.luz(base.clone().addScaledVector(dir, comp * 0.4), cores[1], 30 * kIn * kOut, comp * 1.2);
      if (t < 0.05 && op.tremor) ctx.tremor(op.tremor);
      return t < dur + 1.4;
    },
    parar() { remover(...planos); brasas.remover(); fumo.remover(); },
  };
};

// Relâmpago: linha instantânea de 30 m, com ramos, clarão e marca no chão
EFEITOS.raio_linha = (ctx, op) => {
  const a = op.area || {}, comp = (a.tam || 30) * M2U_, dir = dirDe(a), base = op.de ? op.de.clone() : op.p.clone();
  const lado = V(dir.z, 0, -dir.x), linhas = [];
  const mat = new THREE.LineBasicMaterial({ color: 0xdff4ff, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false });
  const traco = (de, para, segs, amp) => {
    const pts = []; for (let i = 0; i <= segs; i++) {
      const k = i / segs, p = de.clone().lerp(para, k);
      if (i > 0 && i < segs) p.addScaledVector(lado, (ctx.rng() - 0.5) * amp).add(V(0, (ctx.rng() - 0.5) * amp * 0.6, 0));
      pts.push(p);
    }
    const g = new THREE.BufferGeometry().setFromPoints(pts); const l = new THREE.Line(g, mat); l.renderOrder = 34; l.frustumCulled = false; ctx.cena.add(l); linhas.push(l); return pts;
  };
  const fimP = base.clone().addScaledVector(dir, comp);
  let pts = []; const refaz = () => { for (const l of linhas) { ctx.cena.remove(l); l.geometry.dispose(); } linhas.length = 0;
    pts = traco(base, fimP, 34, 0.9);
    for (let r = 0; r < (ctx.qual === 'leve' ? 3 : 7); r++) { const p0 = pts[3 + Math.floor(ctx.rng() * (pts.length - 6))]; traco(p0, p0.clone().addScaledVector(dir, 2 + ctx.rng() * 3).addScaledVector(lado, (ctx.rng() - 0.5) * 5).add(V(0, -ctx.rng() * 1.5, 0)), 6, 0.6); } };
  refaz();
  // núcleo grosso: uma fita clara ao longo da linha
  const fita = feixe(ctx, 0x9fdcff, 0.6);
  const marca = chao(ctx.cena, 1, FRAG_QUEIMADO, { uFrio: { value: 0 } }, false, 24);
  marca.scale.set(0.9, comp / 2, 1); marca.position.copy(base.clone().addScaledVector(dir, comp / 2)); marca.position.y = (op.chaoY ?? base.y - 1.2) + 0.04;
  marca.rotation.z = -Math.atan2(dir.x, dir.z);
  let t = 0;
  return {
    update(dt) {
      t += dt; if (t < 0.25 && Math.floor(t / 0.05) !== Math.floor((t - dt) / 0.05)) refaz();   // tremula nos primeiros quadros
      mat.opacity = t < 0.3 ? 1 : Math.max(0, 1 - (t - 0.3) * 4);
      fita.set(base, fimP, t); fita.q.material.uniforms.uK.value = Math.max(0, 1 - t * 3);
      marca.material.uniforms.uT.value = t; marca.material.uniforms.uFrio.value = Math.min(1, t / 6); marca.material.uniforms.uK.value = Math.min(1, t / 0.1) * Math.max(0, Math.min(1, (12 - t) / 3));
      ctx.luz(base.clone().addScaledVector(dir, comp * 0.3), 0xbfe8ff, 120 * Math.exp(-t * 7), comp * 0.8);
      if (t < 0.03) { if (op.tremor) ctx.tremor(op.tremor); if (op.pausa) ctx.pausa(op.pausa); }
      return t < 12;
    },
    parar() { for (const l of linhas) { ctx.cena.remove(l); l.geometry.dispose(); } mat.dispose(); fita.remover(); remover(marca); },
  };
};

// Mísseis Mágicos: um dardo por toque, cada um numa curva diferente, até o alvo (op.alvos ou op.p)
EFEITOS.dardos = (ctx, op) => {
  const n = op.n || 3, alvos = op.alvos && op.alvos.length ? op.alvos : [op.ate || op.p], dardos = [];
  for (let i = 0; i < n; i++) dardos.push({ t: -i * (op.passo || 0.12), r: new Rastro(ctx.cena, 14, 0.22, C(0xc8a0ff)), cab: quadro(ctx.cena, FRAG_CLARAO, { uCor: { value: C(0xd8b8ff) } }, { ordem: 33 }), lado: (i - (n - 1) / 2) * 1.8, sobe: 0.6 + ctx.rng() * 1.2, alvo: alvos[i % alvos.length].clone(), chegou: false });
  const de0 = op.de ? op.de.clone() : V();
  return {
    update(dt) {
      let vivos = false;
      for (const d of dardos) {
        d.t += dt; if (d.t < 0) { d.cab.visible = false; vivos = true; continue; }
        const k = Math.min(1, d.t / 0.55), de = op.deFn ? op.deFn() : de0, ate = d.alvo.clone(); ate.y += 1.3;
        const dir = ate.clone().sub(de), lado = V(dir.z, 0, -dir.x).normalize();
        const p = de.clone().lerp(ate, ease.suave(k)).addScaledVector(lado, Math.sin(k * Math.PI) * d.lado).add(V(0, Math.sin(k * Math.PI) * d.sobe, 0));
        d.cab.visible = k < 1; d.cab.position.copy(p); virar(d.cab, ctx.cam()); d.cab.scale.setScalar(0.5); d.cab.material.uniforms.uK.value = 1;
        d.r.update(p, ctx.cam(), dt); d.r.mat.uniforms.uK.value = k < 1 ? 1 : Math.max(0, 1 - (d.t - 0.55) * 4);
        if (k >= 1 && !d.chegou) { d.chegou = true; op.chegou && op.chegou(ate, d); ctx.luz(ate, 0xc8a0ff, 30, 4); }
        if (d.t < 1.0) vivos = true;
      }
      return vivos;
    },
    parar() { for (const d of dardos) { d.r.remover(); remover(d.cab); } },
  };
};

// Raio de Gelo: feixe fino da mão ao alvo e cristais no alvo
EFEITOS.feixe_gelo = (ctx, op) => {
  const de = op.de.clone(), ate = (op.ate || op.p).clone(); if (!op.ate) ate.y += 1.3;
  const f = feixe(ctx, 0xbfeaff, 0.28);
  const cristais = new Particulas(ctx.cena, 60, { forma: 1, gravidade: 3, arrasto: 2 });
  for (let i = 0; i < quantos(ctx, 40); i++) cristais.emitir(ate, V((ctx.rng() - 0.5) * 3, ctx.rng() * 2.5, (ctx.rng() - 0.5) * 3), 0.7 + ctx.rng() * 0.4, 0.16 + ctx.rng() * 0.12, C(0xffffff), C(0x7fc8ff), ctx.rng() * 6);
  let t = 0;
  return {
    update(dt) {
      t += dt; f.set(de, ate, t); f.q.material.uniforms.uK.value = t < 0.35 ? 1 : Math.max(0, 1 - (t - 0.35) * 5);
      cristais.update(dt, ctx.alturaTela()); ctx.luz(ate, 0x9fdcff, 18 * Math.max(0, 1 - t * 2), 4);
      return t < 1.3;
    },
    parar() { f.remover(); cristais.remover(); },
  };
};

// Tempestade de Gelo: granizo pesado no cilindro e chão com gelo (terreno difícil até o fim do próximo turno)
EFEITOS.granizo = (ctx, op) => {
  const a = op.area || {}, R = (a.tam || 6) * M2U_, p = op.p.clone(), y0 = op.chaoY ?? p.y;
  const pedras = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(0.16, 0), new THREE.MeshBasicMaterial({ color: 0xe8f6ff }), quantos(ctx, 140));
  pedras.frustumCulled = false; ctx.cena.add(pedras);
  const est = []; const m4 = new THREE.Matrix4();
  for (let i = 0; i < pedras.count; i++) { const an = ctx.rng() * 6.28, r = Math.sqrt(ctx.rng()) * R; est.push({ x: p.x + Math.cos(an) * r, z: p.z + Math.sin(an) * r, y: y0 + 14 + ctx.rng() * 10, v: -18 - ctx.rng() * 8, s: 0.6 + ctx.rng() * 1.2, quebrou: false }); }
  const gelo = chao(ctx.cena, R, RUIDO + `uniform float uT, uK; varying vec2 vUv;
    void main(){ vec2 q = vUv * 2.0 - 1.0; float r = length(q); float n = fbm(vec3(q * 5.0, 1.0));
      float borda = smoothstep(1.0, 0.85, r + (n - 0.5) * 0.25); float bri = smoothstep(0.55, 0.8, fbm(vec3(q * 14.0, 4.0)));
      vec3 c = mix(vec3(0.72, 0.86, 0.95), vec3(1.0), bri); gl_FragColor = vec4(c, borda * (0.55 + 0.3 * n) * uK); }`, {}, false, 24);
  gelo.position.set(p.x, y0 + 0.04, p.z);
  const nevoa = new Particulas(ctx.cena, 80, { forma: 2, aditiva: false, gravidade: -0.2, arrasto: 0.8 });
  let t = 0;
  return {
    update(dt) {
      t += dt;
      for (let i = 0; i < est.length; i++) {
        const e = est[i];
        if (!e.quebrou) { e.y += e.v * dt; if (e.y <= y0) { e.quebrou = true; e.y = y0; if (i % 4 === 0) nevoa.emitir(V(e.x, y0 + 0.2, e.z), V(0, 0.4, 0), 1.6, 1.2, C(0xdfefff), C(0xb8d0e0)); if (i % 9 === 0) ctx.tremor(0.04); } }
        m4.makeScale(e.s, e.s, e.s).setPosition(e.x, e.quebrou ? -999 : e.y, e.z); pedras.setMatrixAt(i, m4);
      }
      pedras.instanceMatrix.needsUpdate = true; nevoa.update(dt, ctx.alturaTela());
      gelo.material.uniforms.uK.value = Math.min(1, Math.max(0, t - 0.6) / 0.8) * Math.max(0, Math.min(1, (op.duraGelo || 12) - t) / 3);
      ctx.luz(V(p.x, y0 + 3, p.z), 0xbfe3ff, 16 * Math.min(1, t * 2) * Math.max(0, 1 - (t - 1.5) / 1.5), R * 1.4);
      return t < (op.duraGelo || 12);
    },
    parar() { ctx.cena.remove(pedras); pedras.geometry.dispose(); pedras.material.dispose(); remover(gelo); nevoa.remover(); },
  };
};

// Padrão Hipnótico: trama de cores dentro do cubo, lenta, enquanto a área existir
EFEITOS.trama = (ctx, op) => {
  const a = op.area || {}, L = (a.tam || 9) * M2U_, p = typeof op.p === 'function' ? op.p() : op.p.clone(), y0 = op.chaoY ?? (a.y || p.y);
  const planos = [];
  for (let i = 0; i < (ctx.qual === 'leve' ? 2 : 4); i++) {
    const q = quadro(ctx.cena, RUIDO + `uniform float uT, uK, uF; varying vec2 vUv;
      void main(){ vec2 q = vUv * 2.0 - 1.0; float n = fbm(vec3(q * 2.0, uT * 0.25 + uF));
        float fios = smoothstep(0.42, 0.5, abs(sin((q.x + q.y + n) * 9.0 + uT * 0.8))) * smoothstep(0.42, 0.5, abs(sin((q.x - q.y - n) * 7.0 - uT * 0.6)));
        vec3 c = 0.5 + 0.5 * cos(6.28 * (n + uT * 0.05 + vec3(0.0, 0.33, 0.67)));
        float borda = smoothstep(1.0, 0.7, max(abs(q.x), abs(q.y)));
        float a = (0.18 + 0.5 * fios) * borda * uK; gl_FragColor = vec4(c * a, a); }`, { uF: { value: i * 1.7 } }, { ordem: 27 });
    planos.push(q);
  }
  let t = 0, k = 0, fim = false;
  return {
    update(dt) {
      t += dt; k += ((fim ? 0 : 1) - k) * Math.min(1, dt * 1.5);
      planos.forEach((q, i) => { q.position.set(p.x, y0 + L / 2, p.z); q.rotation.set(0, i * Math.PI / planos.length + t * 0.05, 0); q.scale.set(L * 0.98, L * 0.98, 1); q.material.uniforms.uT.value = t; q.material.uniforms.uK.value = k * 0.55; });
      ctx.luz(V(p.x, y0 + L / 2, p.z), 0xff9ae6, 6 * k, L);
      return !(fim && k < 0.01);
    },
    encerrar() { fim = true; },
    parar() { remover(...planos); },
  };
};

// Muralha de Fogo: chamas crescendo ao longo de uma linha de 18 m (no ponto escolhido, de frente para quem lançou)
EFEITOS.muralha = (ctx, op) => {
  const p = typeof op.p === 'function' ? op.p() : op.p.clone(), y0 = op.chaoY ?? p.y, comp = (op.comp || 18) * M2U_;
  const de = op.de ? op.de.clone() : p.clone().add(V(0, 0, 1)), olhar = p.clone().sub(de); olhar.y = 0; olhar.normalize();
  const lado = V(olhar.z, 0, -olhar.x), n = ctx.qual === 'alta' ? 16 : ctx.qual === 'media' ? 11 : 7, chamas = [];
  for (let i = 0; i < n; i++) {
    const q = quadro(ctx.cena, FRAG_LABAREDA, { uCor: { value: C(0xd0300a) }, uMiolo: { value: C(0xffc860) } }, { ordem: 26 });
    q.userData.u = (i / (n - 1) - 0.5) * comp; q.userData.f = ctx.rng() * 10; chamas.push(q);
  }
  const brasas = new Particulas(ctx.cena, 160, { forma: 0, gravidade: -2.0, arrasto: 1.4 });
  let t = 0, k = 0, fim = false; const alt = 6 * M2U_ * 0.9;
  return {
    update(dt) {
      t += dt; k += ((fim ? 0 : 1) - k) * Math.min(1, dt * (fim ? 2 : 3));
      const cam = ctx.cam(), giro = Math.atan2(cam.position.x - p.x, cam.position.z - p.z);
      for (const q of chamas) {
        const cresce = Math.min(1, Math.max(0, t * 2.2 - Math.abs(q.userData.u) / comp * 1.2));   // nasce no meio e corre para as pontas
        q.position.copy(p).addScaledVector(lado, q.userData.u); q.position.y = y0 + alt * 0.45 * cresce;
        q.rotation.set(0, giro, 0); q.scale.set(comp / n * 2.2, alt * cresce + 0.01, 1);
        q.material.uniforms.uT.value = t + q.userData.f; q.material.uniforms.uK.value = k * 0.85 * cresce;
      }
      if (Math.random() < dt * 40 * k) { const u = (ctx.rng() - 0.5) * comp; brasas.emitir(p.clone().addScaledVector(lado, u).add(V(0, ctx.rng() * alt, 0)), V(0, 2, 0), 1.0, 0.1, C(0xffd080), C(0xa02000)); }
      brasas.update(dt, ctx.alturaTela());
      ctx.luz(V(p.x, y0 + alt * 0.5, p.z), 0xff6a20, 26 * k, comp * 0.8);
      return !(fim && k < 0.01);
    },
    encerrar() { fim = true; },
    parar() { remover(...chamas); brasas.remover(); },
  };
};

// Porta Dimensional e Piscar: fenda que rasga o ar na origem (e outra no destino, se houver)
const FRAG_FENDA = RUIDO + `uniform float uT, uK, uAbre; varying vec2 vUv;
void main(){ vec2 q = vUv * 2.0 - 1.0; float n = fbm(vec3(q * 3.0, uT * 1.5));
  float w = uAbre * (0.18 + 0.1 * n) * (1.0 - q.y * q.y);
  float d = abs(q.x + (n - 0.5) * 0.25 * (1.0 - q.y * q.y));
  float borda = smoothstep(w + 0.06, w, d) - smoothstep(w, max(w - 0.04, 0.0), d) * 0.85;
  float dentro = smoothstep(w, w * 0.4, d);
  vec3 c = mix(vec3(0.75, 0.5, 1.0), vec3(1.0), borda); c = mix(c, vec3(0.08, 0.02, 0.18), dentro * 0.85);
  float a = max(borda, dentro * 0.9) * uK * smoothstep(1.0, 0.85, abs(q.y)); gl_FragColor = vec4(c, a); }`;
EFEITOS.fenda = (ctx, op) => {
  const lugares = [op.p.clone()].concat(op.destino ? [op.destino.clone()] : []);
  const fendas = lugares.map(() => quadro(ctx.cena, FRAG_FENDA, { uAbre: { value: 0 } }, { aditiva: false, ordem: 32 }));
  const motas = new Particulas(ctx.cena, 80, { forma: 0, gravidade: 0, arrasto: 2 });
  let t = 0; const alt = op.alt || 2.4;
  return {
    update(dt) {
      t += dt; const abre = ease.saida(Math.min(1, t / 0.25)) * Math.max(0, Math.min(1, (1.4 - t) / 0.4));
      fendas.forEach((f, i) => { const l = lugares[i]; f.position.set(l.x, l.y + alt * 0.55, l.z); const cam = ctx.cam(); f.rotation.set(0, Math.atan2(cam.position.x - l.x, cam.position.z - l.z), 0);
        f.scale.set(alt * 0.7, alt * 1.15, 1); f.material.uniforms.uT.value = t; f.material.uniforms.uAbre.value = abre; f.material.uniforms.uK.value = abre > 0.01 ? 1 : 0; });
      if (t < 1.0 && Math.random() < dt * 40) for (const l of lugares) motas.emitir(V(l.x + (ctx.rng() - 0.5) * 0.4, l.y + ctx.rng() * alt, l.z + (ctx.rng() - 0.5) * 0.4), V((ctx.rng() - 0.5), (ctx.rng() - 0.5), (ctx.rng() - 0.5)), 0.6, 0.08, C(0xe8d8ff), C(0x8040ff));
      motas.update(dt, ctx.alturaTela()); ctx.luz(V(lugares[0].x, lugares[0].y + alt * 0.5, lugares[0].z), 0xb890ff, 14 * abre, 4);
      return t < 1.8;
    },
    parar() { remover(...fendas); motas.remover(); },
  };
};

// ---------------------------------------------------------------- Guy
// selo pequeno que viaja da mão ao alvo e se abre nele (Palavra Curativa)
EFEITOS.selo_viajante = (ctx, op) => {
  const s = quadro(ctx.cena, FRAG_SELO, { uCor: { value: C(op.cor || 0xffd77a) } }, { ordem: 33 }); let t = 0; const dur = op.dur || 0.5;
  const ate = (op.ate || op.p).clone();
  return {
    update(dt) { t += dt; const k = Math.min(1, t / dur), de = op.de ? op.de() || op.de : ate;
      const p = (de.clone ? de.clone() : V(de.x, de.y, de.z)).lerp(ate, ease.suave(k)); p.y += Math.sin(k * Math.PI) * 0.6;
      s.position.copy(p); virar(s, ctx.cam()); s.rotateZ(t * 4); s.scale.setScalar(0.6 + 0.3 * Math.sin(k * Math.PI)); s.material.uniforms.uT.value = t; s.material.uniforms.uK.value = k < 1 ? 1 : 0;
      if (k >= 1 && op.chegou && !s.userData.ok) { s.userData.ok = true; op.chegou(ate); }
      return k < 1; },
    parar() { remover(s); },
  };
};

// coluna fina de luz que cai sobre o alvo (Chama Sagrada) ou pilar de fogo e luz no cilindro (Coluna de Chamas)
EFEITOS.coluna_luz = (ctx, op) => {
  const p = op.p.clone(), y0 = op.chaoY ?? p.y, R = op.area ? (op.area.tam || 3) * M2U_ : op.raio || 0.6, alt = op.alt || 14;
  const fogo = !!op.fogo;
  const col = quadro(ctx.cena, RUIDO + `uniform float uT, uK, uF; varying vec2 vUv;
    void main(){ float x = abs(vUv.x * 2.0 - 1.0); float n = fbm(vec3(vUv.x * 4.0, vUv.y * 6.0 + uT * 6.0, uT));
      float a = smoothstep(1.0, 0.15, x + (n - 0.5) * 0.5) * smoothstep(0.0, 0.06, vUv.y);
      vec3 luz = vec3(1.0, 0.95, 0.78), fogo = mix(vec3(0.95, 0.3, 0.05), vec3(1.0, 0.85, 0.4), smoothstep(0.4, 1.0, 1.0 - x));
      vec3 c = mix(luz, fogo, uF * smoothstep(0.2, 0.7, x + n * 0.3));
      a *= uK; gl_FragColor = vec4(c * a, a); }`, { uF: { value: fogo ? 1 : 0 } }, { ordem: 30 });
  col.geometry.translate(0, 0.5, 0);
  const anel = chao(ctx.cena, R * 1.2, FRAG_ONDA, { uR: { value: 0 }, uCor: { value: C(fogo ? 0xff8a30 : 0xffe9a0) } }); anel.position.set(p.x, y0 + 0.05, p.z);
  const marca = fogo ? chao(ctx.cena, R, FRAG_QUEIMADO, { uFrio: { value: 0 } }, false, 24) : null; if (marca) marca.position.set(p.x, y0 + 0.04, p.z);
  const faisca = new Particulas(ctx.cena, 120, { forma: 0, gravidade: fogo ? -2 : 0.5, arrasto: 1.5 });
  let t = 0; const dur = op.dur || (fogo ? 1.4 : 0.9);
  return {
    update(dt) {
      t += dt; const desce = ease.entrada(Math.min(1, t / 0.18)), kOut = Math.max(0, Math.min(1, (dur - t) / 0.5));
      const cam = ctx.cam(); col.rotation.set(0, Math.atan2(cam.position.x - p.x, cam.position.z - p.z), 0);
      col.position.set(p.x, y0 + alt * (1 - desce), p.z); col.scale.set(R * 2 * (fogo ? 1 : 0.7), alt * desce + 0.01, 1);
      col.material.uniforms.uT.value = t; col.material.uniforms.uK.value = kOut * (fogo ? 0.95 : 0.8);
      anel.material.uniforms.uR.value = Math.min(1, ease.saida(Math.max(0, t - 0.16) / 0.5)); anel.material.uniforms.uK.value = t > 0.16 ? Math.max(0, 1 - (t - 0.16) / 0.8) : 0;
      if (marca) { marca.material.uniforms.uT.value = t; marca.material.uniforms.uFrio.value = Math.min(1, t / 8); marca.material.uniforms.uK.value = Math.min(1, t / 0.3) * Math.max(0, Math.min(1, (16 - t) / 3)); }
      if (t > 0.16 && t < dur && Math.random() < dt * quantos(ctx, 80)) { const an = ctx.rng() * 6.28, r = ctx.rng() * R; faisca.emitir(V(p.x + Math.cos(an) * r, y0 + 0.2, p.z + Math.sin(an) * r), V(Math.cos(an) * 1.5, 1 + ctx.rng() * 3, Math.sin(an) * 1.5), 0.8, 0.12, C(fogo ? 0xffc060 : 0xfff6d0), C(fogo ? 0xc02000 : 0xffc860)); }
      faisca.update(dt, ctx.alturaTela());
      if (t > 0.16 && t - dt <= 0.16) { if (op.tremor) ctx.tremor(op.tremor); if (op.pausa) ctx.pausa(op.pausa); }
      ctx.luz(V(p.x, y0 + 2, p.z), fogo ? 0xff7a28 : 0xfff0c0, (fogo ? 60 : 24) * desce * kOut, R * 3 + 3);
      return t < (marca ? 16 : dur + 1);
    },
    parar() { remover(col, anel, marca); faisca.remover(); },
  };
};

// brilho que fica no alvo até o próximo turno (Raio Guia)
EFEITOS.brilho_alvo = (ctx, op) => {
  const g = quadro(ctx.cena, FRAG_CLARAO, { uCor: { value: C(0xfff0b0) } }, { ordem: 31 }); let t = 0; const dur = op.dur || 6;
  return { update(dt) { t += dt; const p = op.p.clone(); g.position.set(p.x, p.y + 1.3, p.z); virar(g, ctx.cam()); g.scale.setScalar(1.6 + 0.2 * Math.sin(t * 4)); g.material.uniforms.uK.value = Math.min(1, t * 3) * Math.max(0, Math.min(1, (dur - t) / 1)) * 0.5; return t < dur; },
    parar() { remover(g); } };
};

// fios de luz até cada aliado e um halo breve neles (Bênção)
EFEITOS.fios_bencao = (ctx, op) => {
  const de = op.de ? op.de.clone() : op.p.clone(), alvos = op.alvos && op.alvos.length ? op.alvos : [op.p];
  const fios = alvos.map(() => new Rastro(ctx.cena, 16, 0.12, C(0xffe9a0))), halos = alvos.map(() => chao(ctx.cena, 0.6, FRAG_SELO, { uCor: { value: C(0xffe9a0) } }));
  let t = 0;
  return {
    update(dt) {
      t += dt; const k = Math.min(1, t / 0.45);
      alvos.forEach((a, i) => {
        const ate = a.clone(); ate.y += 1.2; const p = de.clone().lerp(ate, ease.suave(k)); p.y += Math.sin(k * Math.PI) * 0.8;
        fios[i].update(p, ctx.cam(), dt); fios[i].mat.uniforms.uK.value = t < 0.6 ? 1 : Math.max(0, 1 - (t - 0.6) * 3);
        const h = halos[i]; h.position.set(a.x, a.y + 2.3, a.z); h.material.uniforms.uT.value = t; h.material.uniforms.uK.value = t > 0.45 ? Math.max(0, 1 - (t - 0.45) / 1.2) : 0;
      });
      return t < 1.8;
    },
    parar() { for (const f of fios) f.remover(); remover(...halos); },
  };
};

// Guardiões Espirituais: espíritos girando no raio de 4,5 m, acompanham o Guy enquanto durar
EFEITOS.espiritos = (ctx, op) => {
  const R = (op.raioM || 4.5) * M2U_, n = ctx.qual === 'alta' ? 7 : ctx.qual === 'media' ? 5 : 3, esp = [];
  for (let i = 0; i < n; i++) {
    const q = quadro(ctx.cena, RUIDO + `uniform float uT, uK, uF; varying vec2 vUv;
      void main(){ vec2 q = vUv * 2.0 - 1.0; float n = fbm(vec3(q * 2.5, uT * 1.2 + uF));
        float corpo = smoothstep(0.9, 0.2, length(q * vec2(1.4, 0.9) + vec2(0.0, 0.2)) + (n - 0.5) * 0.6);
        float cauda = smoothstep(0.0, 0.8, -q.y) * smoothstep(0.6, 0.0, abs(q.x + sin(q.y * 4.0 + uT * 3.0) * 0.2));
        float a = max(corpo, cauda * 0.6) * uK; gl_FragColor = vec4(mix(vec3(0.75, 0.92, 1.0), vec3(1.0), corpo) * a, a); }`, { uF: { value: i * 2.1 } }, { ordem: 29 });
    q.userData.a = i / n * Math.PI * 2; esp.push(q);
  }
  const borda = chao(ctx.cena, R, `uniform float uT, uK; varying vec2 vUv; void main(){ vec2 q = vUv * 2.0 - 1.0; float r = length(q);
    float a = exp(-pow((r - 0.97) / 0.02, 2.0)) * (0.6 + 0.4 * sin(atan(q.y, q.x) * 24.0 + uT * 2.0)) * uK; gl_FragColor = vec4(vec3(0.8, 0.93, 1.0) * a, a); }`);
  let t = 0, k = 0, fim = false;
  return {
    update(dt) {
      t += dt; k += ((fim ? 0 : 1) - k) * Math.min(1, dt * 2.5);
      const p = op.p(), cam = ctx.cam();
      esp.forEach((q, i) => { const a = q.userData.a + t * 0.9, r = R * (0.55 + 0.3 * Math.sin(t * 0.7 + i));
        q.position.set(p.x + Math.cos(a) * r, p.y + 1.2 + 0.4 * Math.sin(t * 2 + i), p.z + Math.sin(a) * r);
        q.rotation.set(0, Math.atan2(cam.position.x - q.position.x, cam.position.z - q.position.z), 0); q.scale.set(0.9, 1.4, 1);
        q.material.uniforms.uT.value = t; q.material.uniforms.uK.value = k * 0.75; });
      borda.position.set(p.x, p.y + 0.06, p.z); borda.material.uniforms.uT.value = t; borda.material.uniforms.uK.value = k * 0.6;
      ctx.luz(V(p.x, p.y + 1.5, p.z), 0xcfe8ff, 5 * k, R);
      return !(fim && k < 0.01);
    },
    encerrar() { fim = true; },
    parar() { remover(...esp, borda); },
  };
};

// Arma Espiritual: uma maça de luz surge no ponto, golpeia uma vez e fica flutuando
EFEITOS.arma_luz = (ctx, op) => {
  const p = op.p.clone(), y0 = op.chaoY ?? p.y;
  const g = new THREE.Group();
  const mat = new THREE.MeshBasicMaterial({ color: 0xfff2c8, transparent: true, opacity: 0.85, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false });
  const cabo = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.06, 1.1, 8), mat); cabo.position.y = 0.55;
  const cabeca = new THREE.Mesh(new THREE.IcosahedronGeometry(0.22, 1), mat); cabeca.position.y = 1.15;
  g.add(cabo, cabeca); ctx.cena.add(g);
  const brilho = quadro(ctx.cena, FRAG_CLARAO, { uCor: { value: C(0xfff0b0) } }, { ordem: 33 });
  let t = 0, k = 0, fim = false;
  return {
    update(dt) {
      t += dt; k += ((fim ? 0 : 1) - k) * Math.min(1, dt * 4);
      const golpe = t < 0.6 ? Math.sin(Math.min(1, t / 0.6) * Math.PI) : 0;
      g.position.set(p.x + 0.6, y0 + 1.6 + 0.15 * Math.sin(t * 2), p.z); g.rotation.set(0, t * 0.6, -0.4 - golpe * 1.6);
      g.scale.setScalar(1.4 * ease.saida(Math.min(1, t / 0.3)) * k + 0.001);
      mat.opacity = 0.85 * k; brilho.position.copy(g.position).add(V(0, 1.2, 0)); virar(brilho, ctx.cam()); brilho.scale.setScalar(1.2); brilho.material.uniforms.uK.value = k * (0.4 + 0.6 * golpe);
      if (t > 0.3 && t - dt <= 0.3) ctx.luz(p, 0xfff0b0, 30, 4);
      return !(fim && k < 0.01);
    },
    encerrar() { fim = true; },
    parar() { ctx.cena.remove(g); cabo.geometry.dispose(); cabeca.geometry.dispose(); mat.dispose(); remover(brilho); },
  };
};

// Revivificar: luz que se junta de fora para dentro no aliado e um pulso final
EFEITOS.convergir = (ctx, op) => {
  const p = op.p.clone(), y0 = op.chaoY ?? p.y;
  const motas = new Particulas(ctx.cena, 160, { forma: 0, gravidade: 0, arrasto: 0 });
  for (let i = 0; i < quantos(ctx, 140); i++) {
    const a = ctx.rng() * 6.28, r = 3 + ctx.rng() * 3, h = ctx.rng() * 3;
    const de = V(p.x + Math.cos(a) * r, y0 + h, p.z + Math.sin(a) * r), v = V(p.x - de.x, y0 + 1.2 - de.y, p.z - de.z).multiplyScalar(1 / 1.0);
    motas.emitir(de, v, 1.0, 0.1 + ctx.rng() * 0.08, C(0xfffbe8), C(0xffc860));
  }
  const pulso = chao(ctx.cena, 3, FRAG_ONDA, { uR: { value: 0 }, uCor: { value: C(0xffe9a0) } }); pulso.position.set(p.x, y0 + 0.05, p.z);
  const clarao = quadro(ctx.cena, FRAG_CLARAO, { uCor: { value: C(0xfff4d0) } }, { ordem: 34 });
  let t = 0;
  return {
    update(dt) {
      t += dt; motas.update(dt, ctx.alturaTela());
      const kp = Math.max(0, t - 1.0);
      pulso.material.uniforms.uR.value = Math.min(1, ease.saida(kp / 0.6)); pulso.material.uniforms.uK.value = t > 1.0 ? Math.max(0, 1 - kp / 0.9) : 0;
      clarao.position.set(p.x, y0 + 1.2, p.z); virar(clarao, ctx.cam()); clarao.scale.setScalar(2.5); clarao.material.uniforms.uK.value = t > 1.0 ? Math.max(0, 1 - kp / 0.4) * 0.9 : Math.min(0.4, t * 0.4);
      ctx.luz(V(p.x, y0 + 1.4, p.z), 0xffe9b0, t < 1 ? 6 * t : 30 * Math.max(0, 1 - kp / 0.6), 6);
      return t < 2.2;
    },
    parar() { motas.remover(); remover(pulso, clarao); },
  };
};
