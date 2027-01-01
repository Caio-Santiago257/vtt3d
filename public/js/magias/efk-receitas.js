// Receitas que tocam efeitos do Effekseer a partir de listas do catálogo. Sem dependências: só usa ctx.efk (public/js/efk.js).
//
//   import { registrarEfk, urlsEfk } from './magias/efk-receitas.js';
//   registrarEfk(EFEITOS);            // cria EFEITOS.efk_carga, efk_projetil, efk_impacto e efk_permanece
//   urlsEfk(entradaDoCatalogo)        // lista de arquivos da magia, para precarregar
//
// O diretor passa em op, além dos campos do catálogo:
//   carga:     p() ponto da mão a cada quadro, dur (s até soltar), tam (1 = Kaira; menor para o Guy)
//   projetil:  de, ate, chegou(ponto)
//   impacto:   p (chão do alvo ou centro da área), chaoY, raio (unidades), de (ponto da mão na soltura), dir (rad, só cone, linha e muro), alvos
//   permanece: p() pés de quem conjurou ou centro da área, raio, dir
// Direção: dir em radianos, para onde aponta o vetor (sen dir, 0, cos dir), igual a holder.rotation.y.
//
// Campos de cada item da lista:
//   f      arquivo, sem extensão, dentro de /assets/magias/efk/vtt/     fLeve  troca na qualidade média ou com muitos efeitos no ar
//   t      atraso (s)      esc  escala      escR  escala por unidade de raio (escMax: teto)      vel  velocidade      cor  [r,g,b,a] multiplica
//   em     'alvo' (padrão) | 'mao' | 'origem' (chão de quem conjura)        y  altura somada
//   eixo   'baixo' | 'cima' | 'dir' | 'alvo': vira o eixo do efeito (campo frente: 'x', 'y' ou 'z') para lá
//   comp   comprimento natural do efeito no eixo da frente: estica até o alvo (eixo 'alvo') ou até compU unidades
//   frenteU  distância à frente, na direção (unidades)      achata  escala só da altura
//   leque  { n, graus, dt }     linha { n, comp, dt } atravessada à direção      espalha { n, dt }  sorteados dentro do raio
//   luz.frente  fração do raio à frente, na direção (cone e linha: a luz não fica em cima de quem conjura)
//   repete (s) toca de novo, para efeitos que acabam      fim (s) para de emitir e deixa as partículas morrerem
//   luz    { cor, forca, raio, dur }
const BASE = '/assets/magias/efk/vtt/';
export const urlEfk = (f) => BASE + f + '.efk';
export function urlsEfk(e) {
  const s = new Set();
  if (e && e.porHeroi) for (const h of Object.values(e.porHeroi)) for (const u of urlsEfk({ ...e, ...h, porHeroi: null })) s.add(u);   // visual por herói (Chama do Altar do Guy)
  if (e && e.porTipo) for (const el of new Set(Object.values(e.porTipo))) for (const u of urlsEfk({ ...comElemento(e, el), porTipo: null })) s.add(u);
  for (const k of ['carga', 'projetil', 'impacto', 'permanece']) for (const i of (e && e[k] && e[k].lista) || []) { s.add(urlEfk(i.f)); if (i.fLeve) s.add(urlEfk(i.fLeve)); }
  return [...s];
}
const v = (x, y, z) => ({ x, y, z });
const sub = (a, b) => v(a.x - b.x, a.y - b.y, a.z - b.z), tam = (a) => Math.hypot(a.x, a.y, a.z);
const uni = (a) => { const t = tam(a) || 1; return v(a.x / t, a.y / t, a.z / t); };
const cruz = (a, b) => v(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x);

// matriz (por colunas) com o eixo 'frente' do efeito apontado para d; esc na largura, comp no comprimento
function matriz(p, d, frente, esc, comp) {
  const f = uni(d), a = Math.abs(f.y) > 0.95 ? v(0, 0, 1) : v(0, 1, 0), l = uni(cruz(a, f)), c = cruz(f, l);
  const [X, Y, Z] = frente === 'x' ? [f, c, v(-l.x, -l.y, -l.z)] : frente === 'y' ? [l, f, cruz(l, f)] : [l, c, f];
  const sx = frente === 'x' ? comp : esc, sy = frente === 'y' ? comp : esc, sz = frente === 'z' ? comp : esc;
  return new Float32Array([X.x * sx, X.y * sx, X.z * sx, 0, Y.x * sy, Y.y * sy, Y.z * sy, 0, Z.x * sz, Z.y * sz, Z.z * sz, 0, p.x, p.y, p.z, 1]);
}

// condutor de uma lista: agenda os toques, move o que acompanha, apaga e solta a luz
function conduzir(ctx, op, { ponto, segue = false }) {
  const E = ctx.efk, leve = ctx.leve || ctx.qual !== 'alta', fila = [], vivos = [], luzes = [];
  let t = 0, parando = false;
  const dirV = () => v(Math.sin(op.dir || 0), 0, Math.cos(op.dir || 0));
  for (const i of op.lista || []) {
    const t0 = i.t || 0, R = op.raio || 0;
    if (i.luz) luzes.push({ ...i.luz, t: t0, y: i.y || 0 });
    const alvos = i.porAlvo && op.alvos && op.alvos.length ? op.alvos : [null];
    alvos.forEach((alvo, ia) => {
      const por = (dt, ex) => fila.push({ i, alvo, t: t0 + dt + ia * (i.dtAlvo || 0), ...ex });
      if (i.leque) for (let k = 0, n = i.leque.n; k < n; k++) por((i.leque.dt || 0) * k, { giro: ((n > 1 ? k / (n - 1) : 0.5) - 0.5) * i.leque.graus * Math.PI / 180 });
      else if (i.linha) { const n = leve ? Math.ceil(i.linha.n * 0.6) : i.linha.n, d = dirV(); for (let k = 0; k < n; k++) { const s = ((n > 1 ? k / (n - 1) : 0.5) - 0.5) * i.linha.comp; por((i.linha.dt || 0) * k, { off: v(d.z * s, 0, -d.x * s) }); } }
      else if (i.espalha) { const n = leve ? Math.ceil(i.espalha.n * 0.5) : i.espalha.n; for (let k = 0; k < n; k++) { const a = ctx.rng() * 6.2832, r = Math.sqrt(ctx.rng()) * R * (i.espalha.dentro ?? 0.7); por((i.espalha.dt || 0) * k, { off: v(Math.cos(a) * r, 0, Math.sin(a) * r) }); } }
      else por(0, {});
    });
  }
  const lugar = (q) => {
    const i = q.i, b = i.em === 'mao' && op.de ? op.de : i.em === 'origem' && op.origem ? op.origem : q.alvo || ponto();
    const f = i.frenteU || 0, D = f ? dirV() : v(0, 0, 0);
    return v(b.x + D.x * f + (q.off ? q.off.x : 0), b.y + (i.y || 0), b.z + D.z * f + (q.off ? q.off.z : 0));
  };
  const por = (q, h) => {
    const i = q.i, p = lugar(q), esc = i.escR ? Math.min(i.escR * (op.raio || 1), i.escMax || Infinity) : i.esc || 1;   // escMax: áreas enormes (Explosão Solar) não cobrem a tela
    if (!i.eixo) { h.setScale(esc, esc * (i.achata || 1), esc); h.setLocation(p.x, p.y, p.z); return; }
    let d = i.eixo === 'baixo' ? v(0, -1, 0) : i.eixo === 'cima' ? v(0, 1, 0) : i.eixo === 'alvo' && op.de ? sub(v(ponto().x, ponto().y + (i.alvoY ?? 1.2), ponto().z), p) : dirV();
    const dist = i.eixo === 'alvo' ? tam(d) : i.compU;
    if (q.giro) d = v(d.x * Math.cos(q.giro) + d.z * Math.sin(q.giro), d.y, d.z * Math.cos(q.giro) - d.x * Math.sin(q.giro));
    h.setMatrix(matriz(p, d, i.frente || 'z', esc, i.comp && dist ? dist / i.comp : esc));
  };
  const tocar = (q) => {
    const i = q.i, h = E.tocar(urlEfk(leve && i.fLeve ? i.fLeve : i.f), lugar(q), { velocidade: i.vel, cor: i.cor });
    if (!h) return; por(q, h); vivos.push({ h, q, t });
  };
  return {
    update(dt) {
      t += dt;
      for (const q of fila) if (!q.feito && t >= q.t && !parando) { q.feito = true; tocar(q); if (q.i.repete) { q.feito = false; q.t = t + q.i.repete; } }
      for (const x of vivos) { if (segue) por(x.q, x.h); if (x.q.i.fim && !x.solto && t - x.t > x.q.i.fim) { x.solto = true; x.h.stopRoot(); } }
      for (let k = vivos.length - 1; k >= 0; k--) if (!vivos[k].h.exists) vivos.splice(k, 1);
      for (const L of luzes) { const s = t - L.t; if (s < 0 || parando) continue; const dur = L.dur || 0.6, k = L.fixa ? Math.min(1, s * 3) : Math.min(1, s / 0.06) * Math.max(0, 1 - s / dur) ** 1.6; if (k > 0) { const p = ponto(), f = (L.frente || 0) * (op.raio || 0), D = dirV(); ctx.luz({ x: p.x + D.x * f, y: p.y + (L.y || 1), z: p.z + D.z * f }, L.cor, L.forca * k, L.raio); } }
      const falta = !parando && (fila.some((q) => !q.feito) || luzes.some((L) => !L.fixa && t < L.t + (L.dur || 0.6)));
      return falta || vivos.length > 0;
    },
    encerrar() { parando = true; for (const x of vivos) x.h.stopRoot(); },          // some aos poucos
    parar() { parando = true; for (const x of vivos) E.parar(x.h); vivos.length = 0; },   // some já
  };
}

export function registrarEfk(EFEITOS) {
  // op.reserva: nome do efeito three.js usado quando não há Effekseer (qualidade leve, wasm que não carregou)
  // op.junto: efeitos three.js que tocam ao mesmo tempo (marca no chão, entulho)
  const com = (nome, fn) => {
    EFEITOS[nome] = (ctx, op) => {
      const extra = (op.junto || []).filter((n) => EFEITOS[n]).map((n) => EFEITOS[n](ctx, op));
      // sem Effekseer, ou com algum arquivo ainda não baixado (a carga é por herói na mesa): a reserva three.js
      const prontos = ctx.efk && (op.lista || []).every((i) => ctx.efk.pronto(urlEfk(i.f)) && (!i.fLeve || ctx.efk.pronto(urlEfk(i.fLeve))));
      if (!prontos) return EFEITOS[op.reserva] ? EFEITOS[op.reserva](ctx, op) : extra[0] || { update: () => (op.chegou && op.chegou(op.ate), false), parar() {} };
      const m = fn(ctx, op); if (!extra.length) return m;
      let vm = true; const vx = extra.map(() => true);
      return { ...m, update(dt) { if (vm) vm = m.update(dt); extra.forEach((x, i) => { if (vx[i] && !(vx[i] = x.update(dt))) x.parar(); }); return vm || vx.some(Boolean); },
        soltar() { m.soltar && m.soltar(); extra.forEach((x) => x.soltar && x.soltar()); }, encerrar() { m.encerrar && m.encerrar(); extra.forEach((x) => x.encerrar && x.encerrar()); },
        parar() { m.parar(); extra.forEach((x, i) => vx[i] && x.parar()); } };
    };
  };
  // na mão, enquanto o gesto prepara: segue a mão e cresce
  com('efk_carga', (ctx, op) => {
    const base = (op.lista || []).map((i) => ({ ...i })), c = conduzir(ctx, { ...op, lista: base }, { ponto: op.p, segue: true }); let t = 0, fim = false;
    return { update(dt) { t += dt; const k = Math.min(1, t / (op.dur || 0.8)); base.forEach((i, n) => { i.esc = op.lista[n].esc * (op.tam || 1) * (0.3 + 0.7 * k); }); return c.update(dt) && !fim; }, soltar() { fim = true; c.parar(); }, parar() { c.parar(); } };
  });
  // da mão ao alvo: op.n projéteis em curvas diferentes; o impacto toca quando o primeiro chega
  com('efk_projetil', (ctx, op) => {
    const i = op.lista[0], n = op.n || 1, dist = tam(sub(op.ate, op.de)), dur = op.dur || 0.28 + dist * 0.012, voo = [];
    const lado = uni(cruz(v(0, 1, 0), sub(op.ate, op.de)));
    for (let k = 0; k < n; k++) voo.push({ k, t: -k * (op.dt || 0.14), lado: n > 1 ? (k - (n - 1) / 2) * 1.6 : 0, arco: (op.arco ?? 1.1) * (n > 1 ? 0.6 + ctx.rng() * 0.9 : 1) });
    let chegou = false;
    return {
      update(dt) {
        for (const x of voo) {
          x.t += dt; if (x.t < 0 || x.fim) continue;
          const k = Math.min(1, x.t / dur), e = k * k * (2 - k), s = Math.sin(k * Math.PI), a = Math.min(1, dist / 10);
          const p = v(op.de.x + (op.ate.x - op.de.x) * e + lado.x * x.lado * s, op.de.y + (op.ate.y - op.de.y) * e + s * x.arco * a, op.de.z + (op.ate.z - op.de.z) * e + lado.z * x.lado * s);
          if (!x.h) { x.h = ctx.efk.tocar(urlEfk(i.f), p, { velocidade: i.vel, cor: i.cor }); x.h || (x.nada = true); }
          if (x.h) { const c = i.esc * (op.tam || 1) * (0.35 + 0.65 * Math.min(1, k * 2)); x.h.setLocation(p.x, p.y, p.z); x.h.setScale(c, c, c); }
          if (i.luz) ctx.luz(p, i.luz.cor, i.luz.forca * Math.min(1, k * 4), i.luz.raio);
          if (k >= 1) { x.fim = true; if (x.h) ctx.efk.parar(x.h); if (n > 1 && op.cada) x.golpe = ctx.efk.tocar(urlEfk(op.cada.f), op.ate, { escala: op.cada.esc, velocidade: op.cada.vel }); if (!chegou) { chegou = true; op.chegou && op.chegou({ ...op.ate }); } }
        }
        return voo.some((x) => !x.fim);
      },
      parar() { for (const x of voo) if (x.h && !x.fim) ctx.efk.parar(x.h); },
    };
  });
  com('efk_impacto', (ctx, op) => { if (op.tremor) ctx.tremor(op.tremor); if (op.pausa) ctx.pausa(op.pausa); const p = v(op.p.x, op.chaoY ?? op.p.y, op.p.z); return conduzir(ctx, op, { ponto: () => p }); });
  com('efk_permanece', (ctx, op) => conduzir(ctx, op, { ponto: op.p, segue: true }));
}

/** a mesma magia em outro elemento: troca os arquivos '..._fogo' por '..._gelo', '_acido', '_raio', '_veneno'… e a cor da luz */
export const COR_ELEMENTO = { fogo: '#ff8a3c', gelo: '#8fdcff', acido: '#9bff4a', veneno: '#c8ff5a', raio: '#7fb8ff', arcano: '#b58cff', radiante: '#ffe9a0', necrotico: '#a070d8', psiquico: '#ff7ad8', trovao: '#c8d8ff' };
export function comElemento(entrada, el) {
  return JSON.parse(JSON.stringify(entrada), (k, x) => (k === 'f' || k === 'fLeve') ? x.replace(/_fogo$/, '_' + el) : k === 'luz' && x && x.cor ? { ...x, cor: COR_ELEMENTO[el] || x.cor } : x);
}
