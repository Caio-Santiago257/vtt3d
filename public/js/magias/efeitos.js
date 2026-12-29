// Receitas dos efeitos das magias. Cada receita é uma função (ctx, op) que devolve um objeto com:
//   update(dt) -> true enquanto estiver vivo;   parar() -> encerra já (interrupção);   mover(p) (opcional)
// ctx (dado pelo diretor, magias-fx.js): cena (cena de efeitos), cam(), efk (Effekseer ou null), qual ('alta'|'media'|'leve'),
//   rng() (semente da conjuração: todas as telas sorteiam igual), luz(p, cor, forca, raio), tremor(v), pausa(s), chao(x, z),
//   alturaTela(), leve (true quando já há 3 efeitos grandes no ar: usar a versão leve).
import * as THREE from 'three';
import { Particulas, quadro, virar, remover, esferaExplosao, chao, Rastro, ease, FRAG_BOLA_FOGO, FRAG_CLARAO, FRAG_ONDA, FRAG_QUEIMADO, FRAG_SELO, FRAG_LABAREDA } from './pecas.js';

const C = (h) => new THREE.Color(h);
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const EFK = '/assets/magias/efk/';
const quantos = (ctx, alta) => Math.round(alta * (ctx.leve ? 0.35 : ctx.qual === 'alta' ? 1 : ctx.qual === 'media' ? 0.6 : 0.35));

export const EFEITOS = {};

// ================================================================ FOGO
// carga: o fogo nasce entre as palmas e cresce (op.p() devolve o ponto entre as mãos a cada quadro)
EFEITOS.fogo_carga = (ctx, op) => {
  const bola = quadro(ctx.cena, FRAG_BOLA_FOGO, { uSobe: { value: 1 } });
  const faiscas = new Particulas(ctx.cena, 96, { forma: 0, gravidade: -1.2, arrasto: 2 });
  let t = 0, fim = false; const dur = op.dur || 0.9, tamF = op.tam || 0.75;
  const cA = C(0xffd27a), cB = C(0xff4a10);
  return {
    update(dt) {
      t += dt; const k = Math.min(1, t / dur), p = op.p();
      bola.position.copy(p); virar(bola, ctx.cam());
      const s = tamF * (0.15 + 0.85 * ease.saida(k)) * (1 + 0.06 * Math.sin(t * 22)); bola.scale.setScalar(s);
      bola.material.uniforms.uT.value = t; bola.material.uniforms.uK.value = fim ? Math.max(0, bola.material.uniforms.uK.value - dt * 8) : 1;
      // faíscas que são puxadas para dentro da bola
      const n = Math.random() < (fim ? 0 : quantos(ctx, 70) * dt) ? 1 : 0;
      for (let i = 0; i < n + (quantos(ctx, 70) * dt > 1 ? Math.floor(quantos(ctx, 70) * dt) : 0); i++) {
        const d = V(ctx.rng() - 0.5, ctx.rng() - 0.3, ctx.rng() - 0.5).normalize().multiplyScalar(0.8 + ctx.rng() * 0.6);
        faiscas.emitir(V(p.x + d.x, p.y + d.y, p.z + d.z), d.clone().multiplyScalar(-2.2), 0.4, 0.07 + ctx.rng() * 0.05, cA, cB);
      }
      faiscas.update(dt, ctx.alturaTela());
      ctx.luz(p, 0xff8a3c, 1.0 + 2.2 * k, 4);   // QA 1: 4 + 10k estourava quem conjura (a luz nasce colada no corpo)
      return !(fim && bola.material.uniforms.uK.value <= 0 && t > 0);
    },
    soltar() { fim = true; },
    parar() { remover(bola); faiscas.remover(); },
  };
};

// projétil: a bola sai da mão e voa em arco até o ponto, com rastro e luz; chama op.chegou() na chegada
EFEITOS.fogo_bola = (ctx, op) => {
  const bola = quadro(ctx.cena, FRAG_BOLA_FOGO, { uSobe: { value: 0.4 } });
  const rastro = new Rastro(ctx.cena, ctx.qual === 'leve' ? 16 : 32, 1.1 * (op.tam || 1), C(0xff7a20), { pintado: true });
  const brasas = new Particulas(ctx.cena, 160, { forma: 0, gravidade: 3, arrasto: 1.2 });
  const de = op.de.clone(), ate = op.ate.clone(), dist = de.distanceTo(ate);
  const dur = op.dur || 0.28 + dist * 0.012, arco = op.arco ?? 1.1, tam = op.tam || 0.9;
  const p = de.clone(); let t = 0, chegou = false, depois = 0;
  const cA = C(0xffc060), cB = C(0xff3a08);
  return {
    update(dt) {
      if (!chegou) {
        t += dt; const k = Math.min(1, t / dur);
        p.lerpVectors(de, ate, k * k * (2 - k)); p.y += Math.sin(k * Math.PI) * arco * Math.min(1, dist / 10);
        bola.position.copy(p); virar(bola, ctx.cam()); bola.scale.setScalar(tam * (0.8 + 0.4 * Math.min(1, k * 3)));
        bola.material.uniforms.uT.value += dt;
        rastro.update(p, ctx.cam(), dt);
        for (let i = 0; i < quantos(ctx, 3); i++) brasas.emitir(p.clone(), V((ctx.rng() - 0.5) * 2, (ctx.rng() - 0.2) * 1.5, (ctx.rng() - 0.5) * 2), 0.5 + ctx.rng() * 0.4, 0.08 + ctx.rng() * 0.06, cA, cB);
        ctx.luz(p, 0xff8a3c, 22 * Math.min(1, p.distanceTo(op.de) / 4), 7);   // QA 1: cresce ao se afastar da mão (colada, estourava quem lança)
        if (k >= 1) { chegou = true; bola.visible = false; op.chegou && op.chegou(p.clone()); }
      } else depois += dt;
      rastro.mat.uniforms.uK.value = chegou ? Math.max(0, 1 - depois * 5) : 1;
      if (chegou) rastro.update(p, ctx.cam(), dt);
      brasas.update(dt, ctx.alturaTela());
      return !(chegou && depois > 1.0);
    },
    pos: () => p,
    parar() { remover(bola); rastro.remover(); brasas.remover(); },
  };
};

// explosão no raio certo (op.raio em unidades): clarão, bola que cresce até o raio e se desfaz, onda no chão, faíscas
// pesadas que caem e quicam, fumaça que sobe e a marca de queimado (fica op.marca s, 25 por padrão)
EFEITOS.fogo_explosao = (ctx, op) => {
  const R = op.raio || 8, p = op.p.clone(), y0 = op.chaoY ?? ctx.chao(p.x, p.z);
  const leve = ctx.leve || ctx.qual === 'leve';
  const esfera = esferaExplosao(ctx.cena, 1); esfera.position.set(p.x, y0 + R * 0.25, p.z);
  const clarao = quadro(ctx.cena, FRAG_CLARAO, { uCor: { value: C(0xffb05a) } }, { ordem: 34 });
  const onda = chao(ctx.cena, R, FRAG_ONDA, { uR: { value: 0 }, uCor: { value: C(0xff7a2a) } }); onda.position.set(p.x, y0 + 0.06, p.z);
  const queimado = chao(ctx.cena, R * 0.75, FRAG_QUEIMADO, { uFrio: { value: 0 } }, false, 24); queimado.position.set(p.x, y0 + 0.04, p.z); queimado.rotation.z = ctx.rng() * 6.28;
  const faiscas = new Particulas(ctx.cena, 260, { forma: 0, gravidade: 14, arrasto: 0.6 });
  const fumaca = new Particulas(ctx.cena, 48, { forma: 2, aditiva: false, gravidade: -1.0, arrasto: 0.8, ordem: 28 });
  const fogoBaixo = new Particulas(ctx.cena, 120, { forma: 0, gravidade: -4, arrasto: 2.5 });
  const cA = C(0xfff0b0), cB = C(0xff3a0a), cF = C(0x2a2422), cF2 = C(0x5a4a40);
  // entulho pesado: conta simples de queda com quique (CPU), pedrinhas escuras em brasa
  const entulho = [];
  for (let i = 0; i < (leve ? 0 : quantos(ctx, 26)); i++) {
    const a = ctx.rng() * 6.28, v = 6 + ctx.rng() * 9;
    entulho.push({ p: V(p.x, y0 + 0.3, p.z), v: V(Math.cos(a) * v * 0.6, 6 + ctx.rng() * 8, Math.sin(a) * v * 0.6), vida: 1.6 + ctx.rng() });
  }
  const gEnt = new THREE.InstancedMesh(new THREE.DodecahedronGeometry(0.09, 0), new THREE.MeshBasicMaterial({ color: 0x3a2a22, toneMapped: false }), Math.max(1, entulho.length));
  gEnt.count = entulho.length; gEnt.frustumCulled = false; ctx.cena.add(gEnt);
  const brasaEnt = new Particulas(ctx.cena, 120, { forma: 0, gravidade: 0, arrasto: 4 });
  const nF = quantos(ctx, 200);
  for (let i = 0; i < nF; i++) {
    const d = V(ctx.rng() - 0.5, ctx.rng() * 0.9 + 0.1, ctx.rng() - 0.5).normalize(), v = R * (0.8 + ctx.rng() * 1.4);
    faiscas.emitir(V(p.x, y0 + 0.5, p.z), d.multiplyScalar(v), 0.7 + ctx.rng() * 0.9, 0.09 + ctx.rng() * 0.12, cA, cB);
  }
  for (let i = 0; i < quantos(ctx, 90); i++) {
    const a = ctx.rng() * 6.28, r = Math.sqrt(ctx.rng()) * R * 0.85;
    fogoBaixo.emitir(V(p.x + Math.cos(a) * r, y0 + 0.2, p.z + Math.sin(a) * r), V(0, 0.5 + ctx.rng(), 0), 0.6 + ctx.rng() * 1.3, 0.7 + ctx.rng() * 0.9, C(0xffc050), C(0xd02808));
  }
  // efeito Effekseer por cima, se houver (impacto anime): só na qualidade alta e fora da versão leve
  let toon = null;
  if (ctx.efk && ctx.qual === 'alta' && !leve && op.toon) toon = ctx.efk.tocar(EFK + '02_Tktk03/ToonHit.efkefc', V(p.x, y0 + R * 0.35, p.z), { escala: R * 0.07, cor: [255, 150, 70, 200] });
  ctx.tremor(op.tremor ?? 0.8); ctx.pausa(op.pausa ?? 0.07);
  let t = 0; const marcaDur = op.marca ?? 25; const fumacaFeita = { n: 0 };
  const m4 = new THREE.Matrix4();
  return {
    update(dt) {
      t += dt;
      // bola: cresce até o raio em 0,4 s, ferve e queima até 1,6 s
      const kc = ease.saida(Math.min(1, t / 0.4));
      esfera.scale.setScalar(Math.max(0.05, R * 0.82 * (0.2 + 0.8 * kc)) * (leve ? 0.9 : 1));   // com a deformação (até +16%) fica dentro do raio
      esfera.position.y = y0 + R * (0.18 + 0.12 * kc) + Math.min(R * 0.12, Math.max(0, t - 0.4) * 1.2);   // sobe pouco: não passa da área
      const u = esfera.material.uniforms; u.uT.value = t; u.uQueima.value = Math.min(1.05, Math.max(0, (t - 0.35) / 1.3)); u.uK.value = 1;
      esfera.visible = u.uQueima.value < 1.04;
      // clarão de abertura
      clarao.position.set(p.x, y0 + R * 0.35, p.z); virar(clarao, ctx.cam()); clarao.scale.setScalar(R * 0.95 * (0.6 + 0.6 * Math.min(1, t / 0.08)));
      clarao.material.uniforms.uK.value = Math.max(0, 1 - t / 0.3) * 0.9;
      // onda no chão
      onda.material.uniforms.uR.value = Math.min(1, ease.saida(Math.min(1, t / 0.55)));
      onda.material.uniforms.uK.value = Math.max(0, 1 - t / 0.9); onda.material.uniforms.uT.value = t;
      // queimado: aparece por baixo do fogo, esfria e some no fim
      queimado.material.uniforms.uT.value = t; queimado.material.uniforms.uFrio.value = Math.min(1, t / (marcaDur * 0.5));
      queimado.material.uniforms.uK.value = Math.min(1, t / 0.3) * Math.max(0, Math.min(1, (marcaDur - t) / 3));
      // fumaça: escura, sobe depois da bola
      if (t > 0.35 && fumacaFeita.n < quantos(ctx, 34)) {
        for (let i = 0; i < 3 && fumacaFeita.n < quantos(ctx, 34); i++, fumacaFeita.n++) {
          const a = ctx.rng() * 6.28, r = ctx.rng() * R * 0.6;
          fumaca.emitir(V(p.x + Math.cos(a) * r, y0 + R * 0.25 + ctx.rng() * R * 0.3, p.z + Math.sin(a) * r), V(Math.cos(a) * 0.9, 1.0 + ctx.rng(), Math.sin(a) * 0.9), 2.4 + ctx.rng() * 1.6, R * (0.32 + ctx.rng() * 0.25), cF2, cF);
        }
      }
      // entulho: cai, quica uma vez e para; deixa brasa
      for (let i = 0; i < entulho.length; i++) {
        const e = entulho[i]; if (e.vida <= 0) { m4.makeScale(0, 0, 0); gEnt.setMatrixAt(i, m4); continue; }
        e.vida -= dt; e.v.y -= 22 * dt; e.p.addScaledVector(e.v, dt);
        const yc = ctx.chao(e.p.x, e.p.z);
        if (e.p.y < yc + 0.05) { e.p.y = yc + 0.05; if (e.v.y < -2) { e.v.y *= -0.32; e.v.x *= 0.5; e.v.z *= 0.5; } else e.v.set(0, 0, 0); }
        if (Math.random() < 0.5) brasaEnt.emitir(e.p.clone(), V(0, 0.2, 0), 0.4, 0.12, C(0xffa040), C(0xa01800));
        m4.makeRotationFromEuler(new THREE.Euler(t * 7 + i, t * 5, 0)); m4.setPosition(e.p); gEnt.setMatrixAt(i, m4);
      }
      gEnt.instanceMatrix.needsUpdate = true;
      for (const s of [faiscas, fumaca, fogoBaixo, brasaEnt]) s.update(dt, ctx.alturaTela());
      // luz: forte no clarão, cai devagar
      ctx.luz(V(p.x, y0 + R * 0.5, p.z), 0xff8a3c, 140 * Math.exp(-t * 2.8) + 14 * Math.max(0, 1 - t / 2.5), R * 2.6);
      return t < Math.max(marcaDur, 4);
    },
    parar() { remover(esfera, clarao, onda, queimado, gEnt); for (const s of [faiscas, fumaca, fogoBaixo, brasaEnt]) s.remover(); if (toon) ctx.efk.parar(toon); },
  };
};

// ================================================================ LUZ DE CURA (Curar Ferimentos)
// brilho na mão de quem cura: um sol pequeno que pulsa (op.p() a cada quadro)
EFEITOS.cura_mao = (ctx, op) => {
  const g = quadro(ctx.cena, FRAG_CLARAO, { uCor: { value: C(0xffd77a) } }, { ordem: 33 });
  const brilho = new Particulas(ctx.cena, 48, { forma: 0, gravidade: -0.8, arrasto: 2 });
  let t = 0, fim = false, k = 0;
  return {
    update(dt) {
      t += dt; k = fim ? Math.max(0, k - dt * 4) : Math.min(1, k + dt * 3);
      const p = op.p(); g.position.copy(p); virar(g, ctx.cam()); g.scale.setScalar(0.9 + 0.2 * Math.sin(t * 9)); g.material.uniforms.uK.value = k;
      if (!fim && Math.random() < dt * 24) brilho.emitir(p.clone(), V((ctx.rng() - 0.5) * 0.5, 0.4, (ctx.rng() - 0.5) * 0.5), 0.7, 0.06, C(0xfff2c0), C(0xffb030));
      brilho.update(dt, ctx.alturaTela());
      ctx.luz(p, 0xffd77a, 0.8 * k, 2.0);   // perto do corpo a luz estoura (cai com o quadrado da distância)
      return !(fim && k <= 0 && t > 0.8);
    },
    soltar() { fim = true; },
    parar() { remover(g); brilho.remover(); },
  };
};
// fio de luz da mão até o alvo (cura de toque a distância curta / palavra): op.de(), op.ate
EFEITOS.cura_fio = (ctx, op) => {
  const r = new Rastro(ctx.cena, 18, 0.18, C(0xffd77a)); const p = V(); let t = 0; const dur = op.dur || 0.35;
  return {
    update(dt) { t += dt; const k = Math.min(1, t / dur); p.lerpVectors(op.de(), op.ate, ease.suave(k)); p.y += Math.sin(k * Math.PI) * 0.25;
      r.update(p, ctx.cam(), dt); r.mat.uniforms.uK.value = t < dur ? 1 : Math.max(0, 1 - (t - dur) * 4); return t < dur + 0.3; },
    parar() { r.remover(); },
  };
};
// luz dourada que sobe do alvo, pétalas de luz e um selo no chão; sem explosão (op.p = pés do alvo, op.alt = altura)
EFEITOS.cura_luz = (ctx, op) => {
  const p = op.p.clone(), alt = op.alt || 2.4, y0 = op.chaoY ?? p.y;
  const selo = chao(ctx.cena, 0.9, FRAG_SELO, { uCor: { value: C(0xffcf6a) } }); selo.position.set(p.x, y0 + 0.05, p.z);
  const petalas = new Particulas(ctx.cena, 90, { forma: 1, gravidade: -0.35, arrasto: 1.1 });
  const motas = new Particulas(ctx.cena, 120, { forma: 0, gravidade: -1.6, arrasto: 1.5 });
  const coluna = quadro(ctx.cena, `uniform float uT, uK; varying vec2 vUv;
    void main(){ float x = abs(vUv.x * 2.0 - 1.0); float a = smoothstep(1.0, 0.0, x) * smoothstep(0.0, 0.15, vUv.y) * smoothstep(1.0, 0.35, vUv.y);
      a *= 0.55 + 0.45 * sin(vUv.y * 18.0 - uT * 7.0); a *= uK * 0.6; gl_FragColor = vec4(vec3(1.0, 0.86, 0.5) * a, a); }`, {}, { ordem: 30 });
  coluna.scale.set(2.0, alt * 2.0, 1);
  let pilar = null;
  if (ctx.efk && ctx.qual !== 'leve') pilar = ctx.efk.tocar(EFK + '02_Tktk03/Light.efkefc', V(p.x, y0, p.z), { escala: 0.5, velocidade: 1.25 });
  let t = 0, n = 0; const dur = 2.4;
  return {
    update(dt) {
      t += dt; const kIn = ease.saida(Math.min(1, t / 0.4)), kOut = Math.max(0, Math.min(1, (dur - t) / 0.8));
      selo.scale.setScalar(0.4 + 0.6 * kIn); selo.material.uniforms.uT.value = t; selo.material.uniforms.uK.value = kIn * kOut * 0.95;
      coluna.position.set(p.x, y0 + alt * 0.8, p.z); const cam = ctx.cam(); coluna.rotation.set(0, Math.atan2(cam.position.x - p.x, cam.position.z - p.z), 0);
      coluna.material.uniforms.uT.value = t; coluna.material.uniforms.uK.value = Math.min(1, t / 0.25) * kOut;
      // pétalas sobem em espiral em volta do corpo (nascem só no primeiro segundo e meio)
      const alvoN = Math.min(quantos(ctx, 70), Math.floor(t / 1.5 * quantos(ctx, 70)));
      for (; n < alvoN; n++) {
        const a = ctx.rng() * 6.28, r = 0.45 + ctx.rng() * 0.5;
        petalas.emitir(V(p.x + Math.cos(a) * r, y0 + ctx.rng() * 0.6, p.z + Math.sin(a) * r), V(-Math.sin(a) * 0.9, 1.1 + ctx.rng() * 0.8, Math.cos(a) * 0.9), 1.3 + ctx.rng() * 0.8, 0.26 + ctx.rng() * 0.14, C(0xfff4d0), C(0xffb840), ctx.rng() * 6.28);
        if (n % 2 === 0) motas.emitir(V(p.x + (ctx.rng() - 0.5) * 1.2, y0 + ctx.rng() * alt, p.z + (ctx.rng() - 0.5) * 1.2), V(0, 0.6, 0), 0.9 + ctx.rng() * 0.6, 0.09 + ctx.rng() * 0.07, C(0xffffff), C(0xffc860));
      }
      petalas.update(dt, ctx.alturaTela()); motas.update(dt, ctx.alturaTela());
      ctx.luz(V(p.x, y0 + alt * 0.6, p.z), 0xffd78a, 14 * Math.min(1, t / 0.3) * kOut, 6);
      return t < dur + 1.4;
    },
    parar() { remover(selo, coluna); petalas.remover(); motas.remover(); if (pilar) ctx.efk.parar(pilar); },
  };
};

// ================================================================ FÚRIA (Ghult'ok)
// pancada no chão: anel de poeira e rachadura, terra que sobe (op.p = pés)
EFEITOS.furia_pisada = (ctx, op) => {
  const p = op.p.clone(), y0 = op.chaoY ?? p.y;
  // QA 1: a Fúria não tem área, então não desenha anel no chão (fica a poeira e as pedras)
  const poeira = new Particulas(ctx.cena, 90, { forma: 2, aditiva: false, gravidade: -0.4, arrasto: 2.4, ordem: 27 });
  const pedras = new Particulas(ctx.cena, 60, { forma: 0, aditiva: false, gravidade: 18, arrasto: 0.5, ordem: 27 });
  for (let i = 0; i < quantos(ctx, 50); i++) {
    const a = ctx.rng() * 6.28, v = 3 + ctx.rng() * 3;
    poeira.emitir(V(p.x + Math.cos(a) * 0.4, y0 + 0.12, p.z + Math.sin(a) * 0.4), V(Math.cos(a) * v, 0.25 + ctx.rng() * 0.5, Math.sin(a) * v), 0.9 + ctx.rng() * 0.7, 0.5 + ctx.rng() * 0.45, C(0xd8c4a8), C(0xb8a68e));
  }
  for (let i = 0; i < quantos(ctx, 34); i++) {
    const a = ctx.rng() * 6.28, v = 1.5 + ctx.rng() * 3;
    pedras.emitir(V(p.x + Math.cos(a) * 0.5, y0 + 0.1, p.z + Math.sin(a) * 0.5), V(Math.cos(a) * v, 4 + ctx.rng() * 4, Math.sin(a) * v), 0.7 + ctx.rng() * 0.3, 0.1 + ctx.rng() * 0.07, C(0x4a3a2e), C(0x3a2e24));
  }
  ctx.tremor(op.tremor ?? 0.45); ctx.pausa(op.pausa ?? 0.05);
  let t = 0;
  return {
    update(dt) {
      t += dt;
      poeira.update(dt, ctx.alturaTela()); pedras.update(dt, ctx.alturaTela());
      return t < 2.2;
    },
    parar() { poeira.remover(); pedras.remover(); },
  };
};
// aura vermelha no corpo: labaredas em volta, calor subindo; op.p() = pés a cada quadro, op.alt, op.forte (0..1)
EFEITOS.furia_aura = (ctx, op) => {
  const n = ctx.qual === 'alta' ? 7 : 5, chamas = [];
  for (let i = 0; i < n; i++) {
    const q = quadro(ctx.cena, FRAG_LABAREDA, { uCor: { value: C(0xc0140a) }, uMiolo: { value: C(0xff8a30) } }, { ordem: 26 });
    q.userData.a = (i / n) * Math.PI * 2; q.userData.f = ctx.rng() * 10; chamas.push(q);
  }
  const brasas = new Particulas(ctx.cena, 120, { forma: 0, gravidade: -2.4, arrasto: 1.5 });
  let t = 0, k = 0, fim = false; const alt = op.alt || 2.8;
  return {
    update(dt) {
      t += dt; const alvo = fim ? 0 : (op.forte ? op.forte() : 1); k += (alvo - k) * Math.min(1, dt * (fim ? 3 : 5));
      const p = op.p(), cam = ctx.cam(), giro = Math.atan2(cam.position.x - p.x, cam.position.z - p.z);
      // as chamas ficam atrás do corpo (do ponto de vista de cada tela): o corpo tapa o meio e a aura aparece em
      // volta da silhueta, como nos animes, em vez de cobrir o personagem
      // QA 1: atrás do corpo a aura sumia para quem está atrás dele (a 3ª pessoa de quem usa a Fúria). Agora as chamas
      // ficam nos lados da silhueta, vistos de cada tela (e um pouco atrás), e uma sobre a cabeça: não cobrem o corpo
      // e aparecem de qualquer ângulo
      const ax = p.x - cam.position.x, az = p.z - cam.position.z, al = Math.hypot(ax, az) || 1, lx = az / al, lz = -ax / al, atras = alt * 0.08;
      const perto = Math.min(1, Math.max(0.15, (al - alt * 0.5) / (alt * 0.8)));   // câmera colada (quem está ao lado): a aura esmaece
      chamas.forEach((q, i) => {
        const u = n > 1 ? (i / (n - 1)) * 2 - 1 : 0, ond = Math.sin(t * 2.1 + q.userData.f) * 0.05 * alt;
        const lado = i === Math.floor(n / 2) ? 0 : Math.sign(u) * (alt * 0.17 + Math.abs(u) * alt * 0.06) + ond;
        const topo = i === Math.floor(n / 2);
        q.position.set(p.x + lx * lado + (ax / al) * atras, p.y + (topo ? alt * 0.92 : alt * (0.38 + 0.1 * Math.abs(u))), p.z + lz * lado + (az / al) * atras);
        q.rotation.set(0, giro, 0); q.scale.set(topo ? alt * 0.28 : alt * 0.2, topo ? alt * 0.45 : alt * (0.75 + 0.15 * (1 - Math.abs(u))), 1);
        q.material.uniforms.uT.value = t + q.userData.f; q.material.uniforms.uK.value = k * 0.55 * perto;
      });
      if (k > 0.2 && Math.random() < dt * 30 * k) brasas.emitir(V(p.x + (ctx.rng() - 0.5) * 1.2, p.y + ctx.rng() * alt, p.z + (ctx.rng() - 0.5) * 1.2), V(0, 1.2, 0), 0.8, 0.07, C(0xffb050), C(0xa01000));
      brasas.update(dt, ctx.alturaTela());
      ctx.luz(V(p.x, p.y + alt * 0.6, p.z), 0xff3a1a, 1.2 * k, 3.0);   // fraca: a luz vermelha forte pintava o corpo inteiro de laranja (QA 1)
      return !(fim && k < 0.01);
    },
    soltar() { /* a aura já está acesa */ },
    encerrar() { fim = true; },
    parar() { remover(...chamas); brasas.remover(); },
  };
};

// ================================================================ reserva (magias ainda sem efeito próprio: fase 2)
// brilho na mão e um pulso na cor da magia, no alvo ou na área; nunca sugere acerto ou dano
EFEITOS.reserva_carga = (ctx, op) => {
  const g = quadro(ctx.cena, FRAG_CLARAO, { uCor: { value: C(op.cor || 0xb58cff) } }, { ordem: 33 }); let t = 0, fim = false, k = 0;
  return { update(dt) { t += dt; k = fim ? Math.max(0, k - dt * 5) : Math.min(1, k + dt * 3); const p = op.p(); g.position.copy(p); virar(g, ctx.cam()); g.scale.setScalar(0.8); g.material.uniforms.uK.value = k; return !(fim && k <= 0); },
    soltar() { fim = true; }, parar() { remover(g); } };
};
EFEITOS.reserva_pulso = (ctx, op) => {
  const R = op.raio || 1.5, p = op.p.clone(), y0 = op.chaoY ?? p.y;
  const onda = chao(ctx.cena, R * 1.1, FRAG_ONDA, { uR: { value: 0 }, uCor: { value: C(op.cor || 0xb58cff) } }); onda.position.set(p.x, y0 + 0.05, p.z);
  let t = 0;
  return { update(dt) { t += dt; onda.material.uniforms.uR.value = ease.saida(Math.min(1, t / 0.6)); onda.material.uniforms.uK.value = Math.max(0, 1 - t / 1.0); ctx.luz(V(p.x, y0 + 1, p.z), op.cor || 0xb58cff, 5 * Math.max(0, 1 - t), Math.min(R * 2, 8)); return t < 1.1; },
    parar() { remover(onda); } };
};

export const NOMES_EFEITOS = Object.keys(EFEITOS);

// Arma Espiritual (do rascunho do 1.5): a maça de luz que fica flutuando depois da espada do Effekseer (pacote do Caio)
EFEITOS.arma_luz = (ctx, op) => {
  const p = (typeof op.p === 'function' ? op.p() : op.p).clone(), y0 = op.chaoY ?? p.y;   // permanência passa p() (QA 2)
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
