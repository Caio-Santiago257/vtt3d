// Diretor de magias: recebe a mensagem magia_fx do servidor (a mesma em todas as telas) e conduz a linha do tempo
//   preparar -> carregar -> soltar -> viajar -> impacto -> permanecer -> encerrar
// O efeito nasce no quadro em que o gesto SOLTA (tempo 'soltar' gravado junto do clipe, em gestos.json), e o
// projétil sai da posição atual do socket da mão (ou da cabeça). O efeito nunca decide regra: se algo faltar
// (catálogo, gesto, efeito, Effekseer), a magia vale do mesmo jeito; no pior caso toca o 'cast' de reserva.
//
// Uso (jogador.js, mestre.js, galeria.js):
//   const magias = new Magias({ renderer, cenaJogo: scene, cam: () => camera, session, night, eu: () => ({ key, char, holder }) });
//   await magias.carregar(progresso);            // na tela de carregamento
//   session.on.magia = (m) => magias.receber(m); // e as do init (atrasado = true)
//   por quadro: magias.update(dt); ...render da cena e da noite...; magias.desenhar(camera)
//   câmera: const o = magias.tremorCamera(dt) (soma na posição da câmera)
import * as THREE from 'three';
import { EFEITOS } from './magias/efeitos.js';
import { Efk, comPrazo } from './efk.js';
import { registrarEfk, urlsEfk, comElemento } from './magias/efk-receitas.js';
import * as Som from './magias/som.js';
import { qualidade } from './magias/qualidade.js';

const CATALOGO = '/assets/magias/catalogo.json', GESTOS = '/assets/magias/gestos.json';
const M2U = 4 / 3;
registrarEfk(EFEITOS);
const CATALOGO_EFK = '/assets/magias/catalogo-efk.json';   // o visual Effekseer entra por cima do catálogo gerado
const _v = new THREE.Vector3();

// semente -> números iguais em todas as telas
function rng(seed) { let s = (seed >>> 0) || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }
const reduzMovimento = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches || localStorage.getItem('vtt.tremor') === '0'; } catch { return false; } };

const ESCALA_HEROI = { Guy: 0.55 };

export class Magias {
  constructor({ renderer, cenaJogo, cam, session, night = null, eu = () => null, galeria = false, herois = () => [] }) {
    Object.assign(this, { renderer, cenaJogo, cam, session, night, eu, galeria, herois });
    this.cena = new THREE.Scene();      // só efeitos: desenhada depois da cena e da noite
    this.cat = {}; this.gestos = {}; this.efk = null;
    this.vivos = [];                    // conjurações em andamento
    this.trauma = 0; this.tt = 0; this.pausaAte = 0; this.escala = 1;
    // uma luz só, criada aqui (nunca durante o jogo: luz nova recompila os shaders)
    this.luzP = new THREE.PointLight(0xffffff, 0, 10, 1.2); this.luzP.name = 'luz_magia'; cenaJogo.add(this.luzP);
    this.pedidoLuz = null; this.encerrados = new Set();
    this.ondeGestos = new Map();        // herói -> promessa dos gestos carregados
    this.diag = { recebidas: 0, ultima: null, eventos: [] };   // para os testes (window.__magias)
  }

  async carregar(progresso = () => {}) {
    const j = async (u) => { try { const r = await fetch(u); return r.ok ? await r.json() : {}; } catch { return {}; } };
    let visual; [this.cat, this.gestos, visual] = await Promise.all([j(CATALOGO), j(GESTOS), j(CATALOGO_EFK)]);
    for (const [en, v] of Object.entries(visual)) if (this.cat[en]) this.cat[en] = { ...this.cat[en], ...v };
    progresso(0.3);
    // nada aqui pode travar a tela de carregamento: o Effekseer tem prazo e, se falhar, o jogo segue sem ele
    // (os efeitos próprios em three.js não dependem dele)
    // Effekseer: a base visual das magias (pedido do Caio, 2026-12-29); os shaders three.js complementam e são a reserva
    // (qualidade leve, wasm que não carregou, ou localStorage vtt.efk = '0').
    // QA 1 (2ª repetição) viu a rasterização ~2x mais lenta com o contexto. Medido de novo na mesma página, com e sem o
    // contexto (2026-12-29, depois do resetState do Efk.criar): 3,7/3,0 · 3,5/3,6 · 5,0/3,9 ms, sem diferença.
    // Criar o contexto só na primeira magia levava 6–12 s aqui (arquivos e texturas), e a primeira magia sairia
    // diferente em cada tela: por isso ele nasce na tela de carregamento, com todos os arquivos.
    let desligado = false; try { desligado = localStorage.getItem('vtt.efk') === '0'; } catch { /* sem armazenamento */ }
    this.efkPode = !desligado && qualidade() !== 'leve';
    // fase 2: só os arquivos das magias de quem está na mesa (herois()); quem chega depois baixa os dele ao entrar
    // (prepararPersonagem) e uma magia de fora da lista baixa os dela na hora (reserva three.js nessa primeira vez).
    this.efkCarregados = new Set(); this.efkHerois = new Set();
    let herois = null; if (!this.galeria) { try { herois = [...new Set(this.herois().filter(Boolean))]; } catch { herois = []; } }
    this.efkUrls = this.urlsDe(herois);
    if (herois) for (const h of herois) this.efkHerois.add(h);
    if (this.efkPode) {
      try { await Efk.preparar(); progresso(0.4); await this.ligarEfk((k) => progresso(0.4 + 0.6 * k)); }
      catch (err) { console.warn('[magias] seguindo sem Effekseer:', err.message); this.efkPode = false; }
    }
    progresso(1);
  }

  /** arquivos do Effekseer das magias de uma lista de heróis (null = todas) */
  urlsDe(herois) {
    const u = new Set(), base = (h) => String(h).replace(/_Asas$/, '');
    for (const e of Object.values(this.cat)) {
      if (herois && !(e.de || []).some((d) => herois.map(base).includes(d))) continue;
      for (const x of [...(e.efk || []), ...urlsEfk(e)]) u.add(x);
    }
    return [...u];
  }
  /** baixa o que falta (depois da carga: herói que chegou, magia de fora da lista) */
  baixarEfk(urls) {
    if (!this.efk) return Promise.resolve();
    const falta = urls.filter((u) => !this.efkCarregados.has(u)); if (!falta.length) return Promise.resolve();
    for (const u of falta) this.efkCarregados.add(u);
    const x = this.efk;   // o que falhar sai da lista: a próxima magia tenta de novo
    return Promise.all(falta.map((u) => comPrazo(x.carregar(u), 8000, u).catch(() => false).then(() => { if (!x.pronto(u)) this.efkCarregados.delete(u); })));
  }
  /** contexto do Effekseer sob demanda (uma promessa por vez); this.efk só fica pronto depois dos arquivos */
  ligarEfk(progresso) {
    if (!this.efkPode) return null;
    if (this.efk || this._efkP) return this._efkP || Promise.resolve(this.efk);
    const t0 = performance.now();
    this._efkP = (async () => {
      const x = await Efk.criar(this.renderer);
      if (!x) { this.efkPode = false; return null; }
      for (const u of this.efkUrls) this.efkCarregados.add(u);
      let n = 0; await Promise.all(this.efkUrls.map((u) => comPrazo(x.carregar(u), 8000, u).catch(() => false).finally(() => progresso && progresso(++n / this.efkUrls.length))));
      this.efkFalhou = this.efkUrls.filter((u) => !x.pronto(u)); for (const u of this.efkFalhou) this.efkCarregados.delete(u); if (this.efkFalhou.length) console.warn('[magias] Effekseer sem', this.efkFalhou);
      this.efk = x; this.diag.efkLigar = Math.round(performance.now() - t0);
      return x;
    })().catch((err) => { console.warn('[magias] Effekseer:', err.message); this.efkPode = false; return null; }).finally(() => { this._efkP = null; });
    return this._efkP;
  }
  /** carrega os gestos do herói no personagem (uma vez por modelo) */
  prepararPersonagem(heroi, char) {
    const h = String(heroi || '').replace(/_Asas$/, '');
    if (h && this.efkHerois && !this.efkHerois.has(h)) { this.efkHerois.add(h); this.baixarEfk(this.urlsDe([h])); }
    const g = this.gestos[heroi]; if (!g || !char || !char.carregarGestos || char._gestos) return;
    if (!Object.keys(g.clipes || {}).length) return;   // herói ainda sem gestos gravados: nada para baixar
    char._gestos = char.carregarGestos(g.arquivo);
  }

  // ---------------------------------------------------------------- quem conjura, onde está a mão
  ator(key) { return this.visivel(this.atorBruto(key)); }
  /** QA 1: com a Revelação, o modelo que aparece é o form.char (as asas); o resto do jogo guarda o de chão em char */
  visivel(a) {
    if (!a) return a;
    const f = a.form, voando = !!(f && (f.on || f.state === 'asas' || f.state === 'subindo'));
    return f && f.char && f.char !== a.char ? { ...a, char: f.char, charBase: a.char, voando } : { ...a, voando };
  }
  atorBruto(key) {
    const eu = this.eu();
    if (eu && eu.key === key) return eu;
    if (!this.session) return null;
    if (key[0] === 'p') { const p = this.session.players.get(Number(key.slice(1))); return p ? { key, char: p.char, holder: p.holder, hero: p.data && p.data.hero, form: p.form } : null; }
    if (key[0] === 'm') { const e = this.session.ents.get(Number(key.slice(1))); return e ? { key, char: e.char, holder: e.holder } : null; }
    return null;
  }
  socket(ator, saida) {
    if (saida && typeof saida === 'object') saida = saida[ator && ator.hero] || saida._ || 'mao_d';   // saída por herói
    const o = ator && ator.char && ator.char.obj, h = ator && ator.holder;
    const nomes = { mao_d: ['socket_hand_r'], mao_e: ['socket_hand_l'], duas_maos: ['socket_hand_l', 'socket_hand_r'], cabeca: ['socket_head'], peito: ['Spine2'], pes: [] }[saida] || ['socket_hand_r'];
    const pts = [];
    if (o && o.visible !== false) for (const n of nomes) { const b = o.getObjectByName(n); if (b) { b.updateWorldMatrix(true, false); pts.push(b.getWorldPosition(new THREE.Vector3())); } }
    if (pts.length) return pts.reduce((a, b) => a.add(b), new THREE.Vector3()).multiplyScalar(1 / pts.length);
    // sem socket (Kaira com asas, primeira pessoa): diante do peito
    const base = h ? h.getWorldPosition(new THREE.Vector3()) : new THREE.Vector3();
    const ry = h ? h.rotation.y : 0, alt = saida === 'pes' ? 0.1 : saida === 'cabeca' ? 2.2 : 1.6;
    return base.add(new THREE.Vector3(Math.sin(ry) * 0.55, alt, Math.cos(ry) * 0.55));
  }
  pes(ator) { return ator && ator.holder ? ator.holder.getWorldPosition(new THREE.Vector3()) : null; }
  posAlvo(a) {   // a posição de um alvo agora nesta tela (ou a do servidor, se a tela não conhece)
    const at = this.ator(a.key);
    if (at && at.holder) return at.holder.getWorldPosition(new THREE.Vector3());
    return new THREE.Vector3(a.x, a.y || 0, a.z);
  }
  chao(x, z, yRef) { const w = this.session && this.session.world; return w && w.groundAt ? w.groundAt(x, z, yRef) : 0; }

  // ---------------------------------------------------------------- uma conjuração
  receber(m, atrasado = false) {
    this.diag.recebidas++; this.diag.ultima = m;
    if (this.encerrados.has(m.id) || this.vivos.some((c) => c.m.id === m.id)) return;   // a mesma magia não toca duas vezes
    // cinemática de assinatura: o vídeo toca primeiro (só em quem vê a conjuração agora, não em quem entrou no meio);
    // gesto, projétil, som e impacto começam depois dele. O t0 do servidor já conta a espera do vídeo.
    if (m.cine && !atrasado && this.cinematica) {
      if (this.cineEsperando && this.cineEsperando.has(m.id)) return;
      (this.cineEsperando = this.cineEsperando || new Set()).add(m.id);
      const aC = this.ator(m.por.key), fC = aC && aC.form, voandoC = !!(fC && (fC.state === 'asas' || fC.state === 'subindo' || fC.on));
      this.cinematica.tocar(m.cine, { voando: voandoC }).then(() => { this.cineEsperando.delete(m.id); this.receber({ ...m, cine: null }, false); });
      return;
    }
    if (this.efk && this.cat[m.en]) this.baixarEfk([...(this.cat[m.en].efk || []), ...urlsEfk(this.cat[m.en])]);
    let e = this.cat[m.en] || this.cat.__reserva || {};
    if (e.porTipo && e.porTipo[m.tipo]) e = comElemento(e, e.porTipo[m.tipo]);   // sopro do dragão: fogo, frio, ácido…
    const ator = this.ator(m.por.key);
    const heroi = (ator && ator.hero) || m.por.hero;
    if (e.porHeroi && e.porHeroi[heroi]) e = { ...e, ...e.porHeroi[heroi] };   // QA 2: a Chama do Altar do Guy é fogo sagrado
    const voando = !!(ator && ator.voando);
    const g = this.escolherGesto(e, heroi, voando, ator);
    const c = { m, e, ator, heroi, g, t: 0, fase: 'preparar', fx: [], soltou: false, ok: true, r: rng(m.seed), charInicio: ator && ator.char };
    if (ator && ator.char && !ator.char._magiaHit) {   // QA 1: dano ou morte no meio do gesto cancelam a magia que ainda não saiu
      ator.char._magiaHit = true; ator.char.aoInterromper = () => { for (const x of this.vivos) if (x.charInicio === ator.char && !x.soltou) this.interromperC(x); };
    }
    c.leve = this.vivos.filter((x) => x.grande && !x.fim).length >= 3;
    c.grande = !!(e.impacto && (e.impacto.efeito || '').match(/explosao|coluna|tempestade/));
    if (atrasado) {   // quem entrou no meio (ou trocou de mapa): só o que dura
      if (!e.permanece) return;
      c.soltou = true; c.fase = 'permanecer'; this.iniciarPermanencia(c);
      if (m.ate && this.session && this.session.agora) c.ateFim = Math.max(0, (m.ate - this.session.agora() * 1000) / 1000);   // o tempo que ainda falta
      this.vivos.push(c); return;
    }
    // gesto (camada) e carga
    if (ator && ator.char) {
      const ch = ator.char;
      // QA 1: corpo inteiro só parado de pé; andando, nadando ou voando o gesto fica no tronco (as pernas seguem o clipe)
      const est = ch.estado ? ch.estado() : 'Idle';
      const parado = est === 'Idle';
      const camada = g.camada === 'corpo' && parado ? 'corpo' : 'tronco';
      c.acao = g.clip && ch.gesto ? ch.gesto(g.clip, { camada }) : null;
      if (!c.acao && ch.once && ch.has && ch.has('cast')) { ch.once(['cast']); c.reserva = true; }
    }
    c.soltar = c.acao ? g.soltar : g.soltar || 0.5;
    // QA 1: tela que recebeu atrasada (rede, carga) adianta a magia pelo relógio do servidor (session.agora)
    if (m.t0 && this.session && this.session.agora && this.session.clockOff !== undefined) {
      const atraso = this.session.agora() - m.t0 / 1000;
      if (atraso > 0.12 && atraso < 5) { c.t = Math.min(atraso, c.soltar); if (c.acao) c.acao.time = Math.min(c.acao.time + c.t, c.acao.getClip().duration); }
    }
    if (e.som && e.som.carga) Som.tocar(e.som.carga, this.socket(ator, e.saida));
    const criarCarga = () => { if (!c.soltou && !c.fim && e.carga && EFEITOS[e.carga.efeito]) c.fx.push(c.carga = this.efeito(c, e.carga.efeito, { ...e.carga, p: () => this.socket(c.ator, e.saida), dur: Math.max(0.2, c.soltar - c.t) })); };
    // a carga do Effekseer espera o contexto (até 0,35 s; depois sai a reserva three.js, só na primeira magia)
    const espera = !this.efk && this.ligarEfk();
    if (espera && String(e.carga && e.carga.efeito).startsWith('efk_')) {
      let feito = false; const vai = () => { if (!feito) { feito = true; criarCarga(); } };
      espera.then(vai); setTimeout(vai, 350);
    } else criarCarga();
    this.vivos.push(c);
    this.marcar(c, 'preparar');
    if (this.onCamera && e.nivel === 'A' && m.por.key === (this.eu() || {}).key) this.onCamera(g.dur || c.soltar + 0.8);
  }
  escolherGesto(e, heroi, voando, ator) {
    const tab = Object.assign({}, (this.gestos[heroi] && this.gestos[heroi].clipes) || {}, voando ? ((this.gestos[heroi + '_Asas'] || {}).clipes || {}) : {});
    let nome = e.gesto && (voando ? e.gesto[heroi + '_Asas'] || e.gesto[heroi] : e.gesto[heroi]);
    const ch = ator && ator.char;
    if (nome && ch && ch.has && !ch.has(nome)) nome = null;   // gestos ainda não chegaram: reserva
    const meta = (nome && tab[nome]) || {};
    return { clip: nome, soltar: meta.soltar || 0.5, dur: meta.dur || 1.2, camada: meta.camada || 'tronco' };
  }
  efeito(c, nome, op) {
    const ctx = this.ctx(c);
    // QA 1: o Guy tem 1 m; a bola na mão e o projétil do tamanho da Kaira cobriam o corpo dele
    const k = ESCALA_HEROI[c.heroi]; if (k && op && op.tam && (nome.endsWith('_carga') || nome.endsWith('_bola') || nome === 'efk_projetil')) op = { ...op, tam: op.tam * k };
    try { const f = EFEITOS[nome](ctx, op); f.nome = nome; return f; } catch (err) { console.warn('[magias] efeito', nome, err); return { update: () => false, parar() {} }; }
  }
  ctx(c) {
    const self = this;
    return {
      cena: this.cena, cam: this.cam, efk: this.efk, qual: qualidade(), rng: c.r, leve: c.leve,
      luz: (p, cor, forca, raio) => { if (!self.pedidoLuz || forca > self.pedidoLuz.forca) self.pedidoLuz = { p: p.clone ? p.clone() : p, cor, forca, raio }; },
      tremor: (v) => { if (!reduzMovimento()) self.trauma = Math.min(1, self.trauma + v); },
      pausa: (s) => { self.pausaAte = Math.max(self.pausaAte, performance.now() + s * 1000); },
      chao: (x, z) => self.chao(x, z, c.m.origem ? c.m.origem.y + 1 : undefined),
      alturaTela: () => self.renderer.domElement.height,
    };
  }
  destino(c) {
    const m = c.m, a = m.area;
    if (a) {
      const centro = ['esfera', 'cilindro', 'cubo'].includes(a.forma) ? new THREE.Vector3(a.cx, a.y || 0, a.cz) : new THREE.Vector3(a.ox, a.y || 0, a.oz);
      return { p: centro, raio: (a.tam || 1.5) * M2U, area: a };
    }
    if (m.alvos && m.alvos.length) return { p: this.posAlvo(m.alvos[0]), alvos: m.alvos.map((x) => this.posAlvo(x)), raio: 0 };
    const o = this.pes(c.ator) || new THREE.Vector3(m.origem.x, m.origem.y, m.origem.z);
    return { p: o, raio: 0, proprio: true };
  }
  soltar(c) {
    c.soltou = true; this.marcar(c, 'soltar');
    const e = c.e, d = this.destino(c), de = this.socket(c.ator, e.saida);
    if (c.carga && c.carga.soltar) c.carga.soltar();
    if (e.som && e.som.lanca) Som.tocar(e.som.lanca, de);
    c.de = de;
    const impacto = (p) => this.impacto(c, d, p);
    if (e.projetil && EFEITOS[e.projetil.efeito] && !d.proprio) {
      const ate = d.p.clone(); if (!d.area) ate.y += 1.4;
      else ate.y = (d.area.y || 0) + 0.6;
      // câmera da magia: o mesmo voo do efk_projetil (duração, curva e arco), calculado aqui
      const dist = de.distanceTo(ate); c.voo = { de: de.clone(), ate: ate.clone(), t0: c.t, dur: e.projetil.dur || 0.28 + dist * 0.012, arco: (e.projetil.arco ?? 1.1) * Math.min(1, dist / 10) };
      c.fx.push(this.efeito(c, e.projetil.efeito, { ...e.projetil, de, ate, chegou: (p) => impacto(p) }));
      this.marcar(c, 'viajar');
    } else if (e.fio && EFEITOS[e.fio.efeito] && !d.proprio) {
      const ate = d.p.clone(); ate.y += 1.2;
      c.fx.push(this.efeito(c, e.fio.efeito, { ...e.fio, de: () => this.socket(c.ator, e.saida), ate }));
      this.agendar(c, (e.fio.dur || 0.35), () => impacto(d.p));
    } else impacto(d.p);
  }
  impacto(c, d, ponto) {
    this.marcar(c, 'impacto');
    c.imp = { p: (ponto && ponto.x !== undefined ? new THREE.Vector3(ponto.x, ponto.y, ponto.z) : d.p.clone()), raio: d.raio || 2, t0: c.t };
    const e = c.e, i = c.leve && e.leve && e.leve.impacto ? { ...e.impacto, efeito: e.leve.impacto } : e.impacto;
    if (e.som && e.som.impacto) Som.tocar(e.som.impacto, d.p);
    if (i && EFEITOS[i.efeito]) {
      const alvos = d.alvos && i.porAlvo ? d.alvos : [d.p];
      for (const p of alvos) {
        const op = { ...i, p: p.clone(), raio: i.escalaPeloRaio && d.raio ? (i.efeito === 'reserva_pulso' && d.area && !['esfera', 'cilindro', 'cubo'].includes(d.area.forma) ? 3 : d.raio) : i.raio, tremor: (c.leve && e.leve ? e.leve.tremor : null) ?? e.tremor, pausa: e.pausa, marca: e.marca === 'queimado' ? 25 : e.marca ? 15 : 0, alt: 2.4 };
        const o = this.pes(c.ator) || new THREE.Vector3(c.m.origem.x, c.m.origem.y, c.m.origem.z);
        op.de = c.de; op.origem = o; op.dir = d.area && d.area.dir !== undefined ? d.area.dir : Math.atan2(p.x - o.x, p.z - o.z);
        op.chaoY = d.area ? d.area.y : this.chao(p.x, p.z, p.y + 1);
        c.fx.push(this.efeito(c, i.efeito, op));
      }
    }
    if (e.permanece) this.iniciarPermanencia(c);
  }
  iniciarPermanencia(c) {
    const e = c.e, f = e.permanece; if (!f || !EFEITOS[f.efeito] || c.encerrada || this.encerrados.has(c.m.id)) return;
    this.marcar(c, 'permanecer');
    const segue = f.segue !== false;
    // QA 2: a Muralha de Fogo não tem área (alvo a 36 m): fica no ponto do alvo, atravessada à linha de quem conjura
    const d = this.destino(c), fixo = !segue && !d.proprio ? new THREE.Vector3(d.p.x, d.area ? d.area.y || 0 : this.chao(d.p.x, d.p.z, d.p.y + 1), d.p.z) : null;
    const o = c.m.origem || { x: 0, z: 0 }, dirP = d.area && d.area.dir !== undefined ? d.area.dir : fixo ? Math.atan2(fixo.x - o.x, fixo.z - o.z) : undefined;
    const fx = this.efeito(c, f.efeito, { ...f, raio: d.raio, dir: dirP, p: () => fixo || (segue && this.pes(this.ator(c.m.por.key))) || new THREE.Vector3(c.m.origem.x, c.m.origem.y, c.m.origem.z), alt: f.alt || 2.6 });
    c.perm = fx; c.fx.push(fx);
    c.ateFim = f.dur ? f.dur : 600;   // segundos (ou até encerrar)
  }
  /** a magia que dura acabou (mensagem do servidor ou troca de mapa) */
  encerrar(id) {
    this.encerrados.add(id); if (this.encerrados.size > 200) this.encerrados.delete(this.encerrados.values().next().value);
    for (const c of this.vivos) if (c.m.id === id && !c.perm) c.encerrada = true;   // o fim chegou antes da permanência começar
    for (const c of this.vivos) if (c.m.id === id && c.perm) { c.perm.encerrar ? c.perm.encerrar() : (c.perm.dead = true); this.marcar(c, 'encerrar'); } }
  /** dano, morte, troca de modelo: o gesto e a carga somem sem deixar nada na mão */
  interromper(key) { for (const c of this.vivos) if (c.m.por.key === key && !c.soltou) this.interromperC(c); }
  interromperC(c) {
    // QA 1 (2ª repetição): o servidor já aceitou a magia, então ela não pode sumir numa tela e aparecer noutra.
    // Interromper = o gesto para e a magia sai na hora (de onde a mão estiver), igual em todas as telas.
    const ch = c.charInicio || (c.ator && c.ator.char); if (ch && ch.pararGesto) ch.pararGesto(0.1);
    this.marcar(c, 'interrompida');
    if (!c.soltou) this.soltar(c);
  }
  /** fn daqui a s segundos do tempo da magia (anda junto com a câmera lenta e com a pausa de impacto) */
  agendar(c, s, fn) { (c.agenda = c.agenda || []).push({ t: (c.ta || 0) + s, fn }); }
  /** magias que duram e acompanham uma pessoa (Fúria): sobrevivem à troca de mapa (QA 1: sumiam só em algumas telas) */
  pessoais() { return this.vivos.filter((c) => c.perm && !c.fim && !c.cancelada && !c.m.area && c.e.permanece && c.e.permanece.segue !== false && !(c.perm.encerrou)).map((c) => c.m); }
  limpar() { for (const c of this.vivos) for (const f of c.fx) f.parar(); this.vivos = []; if (this.efk) this.efk.pararTudo(); }
  marcar(c, fase) { c.fase = fase; this.diag.eventos.push({ id: c.m.id, en: c.m.en, fase, t: performance.now(), relogio: Date.now() }); if (this.diag.eventos.length > 60) this.diag.eventos.shift(); }

  // ---------------------------------------------------------------- por quadro
  update(dt) {
    dt *= this.lento || 1;   // só para teste (ferramentas/prova): câmera lenta da magia inteira
    const agora = performance.now();
    this.escala = agora < this.pausaAte ? 0.06 : 1;   // pausa de impacto: só os efeitos param, o jogo não
    const dts = dt * this.escala;
    this.pedidoLuz = null;
    for (const c of this.vivos) {
      c.t += dt;
      if (!c.soltou && c.m.por) { const a = this.ator(c.m.por.key); if (a) c.ator = a; }
      if (!c.soltou) {
        // QA 1: o tempo é o da própria conjuração (duas conjurações seguidas dividem a mesma ação do mixer)
        if (c.ator && c.ator.char && c.charInicio && c.ator.char !== c.charInicio) { this.interromperC(c); continue; }   // trocou de modelo (Revelação)
        if (c.t >= c.soltar) this.soltar(c);
      }
      if (c.ateFim !== undefined && c.t > c.ateFim && c.perm && !c.perm.encerrou) { c.perm.encerrou = true; c.perm.encerrar && c.perm.encerrar(); }
      // efeitos que nascem durante este passo (o impacto nasce quando o projétil chega) entram no fim da lista
      const lista = c.fx; c.fx = [];
      const vivos = lista.filter((f) => { const vivo = !f.dead && f.update(dts); if (!vivo) f.parar(); return vivo; });
      c.fx = vivos.concat(c.fx);
      if (c.agenda) { c.ta = (c.ta || 0) + dts; for (const a of c.agenda) if (!a.feito && c.ta >= a.t) { a.feito = true; a.fn(); } c.agenda = c.agenda.filter((a) => !a.feito); if (!c.agenda.length) c.agenda = null; }
      if (c.soltou && !c.fx.length && !c.agenda) c.fim = true;
    }
    this.vivos = this.vivos.filter((c) => !c.fim);
    if (this.efk) {
      this.efk.update(dts);
    }
    // luz: o pedido mais forte do quadro
    const L = this.pedidoLuz;
    if (L) { this.luzP.position.copy(L.p); this.luzP.color.set(L.cor); this.luzP.intensity = L.forca; this.luzP.distance = L.raio * 2.2; }
    else this.luzP.intensity = 0;
    if (this.night) this.night.luzMagia(L ? L.p : null, L ? L.raio * 1.6 : 1, L ? this.luzP.color : null, L ? Math.min(1.0, L.forca / 110) : 0);
    const eu = this.eu(); if (eu && eu.holder) Som.setOuvinte(eu.holder.getWorldPosition(_v));
  }
  /** câmera da magia (cinemáticas de assinatura): pose desejada para a magia com 'camera' no catálogo, ou null.
   *  Só diz para onde olhar; quem aplica (jogador.js) suaviza, não atravessa parede nem chão e não mexe no personagem. */
  poseCamera() {
    const c = this.vivos.find((x) => x.e && x.e.camera && !x.fim && !x.camFim);
    if (!c) return null;
    const o = c.m.origem ? new THREE.Vector3(c.m.origem.x, c.m.origem.y || 0, c.m.origem.z) : this.pes(c.ator) || new THREE.Vector3();
    const d = this.destino(c), alvo = d.p || o, f = new THREE.Vector3(alvo.x - o.x, 0, alvo.z - o.z);
    if (f.lengthSq() < 1e-4) f.set(0, 0, -1); f.normalize();
    const dir = new THREE.Vector3(-f.z, 0, f.x), up = new THREE.Vector3(0, 1, 0);
    const pos = new THREE.Vector3(), olha = new THREE.Vector3();
    const SEGURA = 1.1;   // segura na explosão ~1 s
    if (c.e.camera === 'furia') {                  // Fúria: meia-volta em volta do Ghult'ok enquanto a aura acende
      const a = this.pes(c.ator) || o, k = Math.min(1, c.t / 2.2), ang = k * Math.PI;
      const fr = f.clone().multiplyScalar(Math.cos(ang)).addScaledVector(dir, Math.sin(ang));
      olha.copy(a).addScaledVector(up, 1.7);
      pos.copy(a).addScaledVector(fr, 4.2).addScaledVector(up, 1.9);
      if (c.t > 2.4) c.camFim = true;
      return { pos, olha, fase: 'furia', id: c.m.id };
    }
    if (c.imp && c.e.camera === 'cura') {           // Curar Ferimentos: das mãos para o aliado; em si mesmo, meia-volta
      const a = this.pes(c.ator) || o, P = c.imp.p.clone(), em = a.distanceTo(P) < 0.6, k = Math.min(1, (c.t - c.imp.t0) / 1.6);
      if (em) {
        const ang = k * Math.PI, fr = f.clone().multiplyScalar(-Math.cos(ang)).addScaledVector(dir, Math.sin(ang));
        olha.copy(a).addScaledVector(up, 1.1);
        pos.copy(a).addScaledVector(fr, 2.6).addScaledVector(up, 1.6);
      } else {
        const g = P.clone().sub(a).setY(0); if (g.lengthSq() < 1e-4) g.copy(f); g.normalize();
        const lado = new THREE.Vector3(-g.z, 0, g.x);
        olha.copy(P).addScaledVector(up, 1.1);
        pos.copy(P).addScaledVector(g, -(2.4 - k * 0.5)).addScaledVector(up, 1.5).addScaledVector(lado, 1.1);
      }
      if (c.t - c.imp.t0 > 1.8) c.camFim = true;
      return { pos, olha, fase: em ? 'cura_si' : 'cura', id: c.m.id };
    }
    if (c.imp && c.e.camera === 'raio') {           // Raio Guia: por cima do ombro, vendo o raio chegar no alvo
      const a = this.pes(c.ator) || o, P = c.imp.p.clone();
      olha.copy(a).lerp(P, 0.75).addScaledVector(up, 1.1);
      const cand = [[-2.6, 1.8, 0.9], [-2.6, 1.8, -0.9], [-1.6, 3.2, 0], [-3.4, 2.6, 0]]
        .map(([b, h, l]) => a.clone().addScaledVector(f, b).addScaledVector(up, h).addScaledVector(dir, l));
      pos.copy(cand[0]);
      if (c.t - c.imp.t0 > SEGURA) c.camFim = true;
      return { pos, olha, cand, fase: 'raio', id: c.m.id };
    }
    if (c.imp) {                                    // abre para mostrar a explosão inteira
      const R = Math.max(2, c.imp.raio), P = c.imp.p.clone(); P.y = d.area ? d.area.y || P.y : P.y - 1;
      olha.copy(P).addScaledVector(up, Math.min(R * 0.4, 2));
      // candidatas, da preferida à última: quem aplica fica com a primeira de onde se vê o centro (árvore, casco…)
      const cand = [[-(R * 1.5 + 4), R * 0.8 + 2.5, R * 0.35], [-(R * 1.2 + 3), R * 0.8 + 2.5, R * 1.1], [-(R * 1.2 + 3), R * 0.8 + 2.5, -R * 1.1],
        [-(R * 0.9 + 2), R * 1.6 + 5, 0], [-(R + 2), R * 0.5 + 1.5, R * 0.6], [-(R * 0.6 + 1), R * 2.2 + 7, 0]]
        .map(([a, b, l]) => P.clone().addScaledVector(f, a).addScaledVector(up, b).addScaledVector(dir, l));
      pos.copy(cand[0]);
      if (c.t - c.imp.t0 > SEGURA) c.camFim = true;
      return { pos, olha, cand, fase: 'impacto', id: c.m.id };
    }
    if (c.voo) {                                    // segue o projétil por trás
      const v = c.voo, k = Math.min(1, (c.t - v.t0) / v.dur), e = k * k * (2 - k), sn = Math.sin(k * Math.PI);
      const p = v.de.clone().lerp(v.ate, e); p.y += sn * v.arco;
      const fv = v.ate.clone().sub(v.de).setY(0).normalize();
      pos.copy(p).addScaledVector(fv, -2.6).addScaledVector(up, 0.9).addScaledVector(dir, 0.35);
      olha.copy(p).addScaledVector(fv, 1.5);
      return { pos, olha, fase: 'viajar', id: c.m.id };
    }
    const mao = this.socket(c.ator, c.e.saida) || o.clone().add(new THREE.Vector3(0, 1.3, 0));   // começa na mão
    pos.copy(mao).addScaledVector(f, -1.5).addScaledVector(up, 0.35).addScaledVector(dir, 0.9);
    olha.copy(mao).addScaledVector(f, 0.6);
    return { pos, olha, fase: 'preparar', id: c.m.id };
  }
  /** deslocamento da câmera pelo tremor (trauma²), em tempo real; zera sozinho */
  tremorCamera(dt) {
    if (this.trauma <= 0) return null;
    this.trauma = Math.max(0, this.trauma - dt * 1.3); this.tt += dt * 30;
    const s = this.trauma * this.trauma * 0.22;
    return new THREE.Vector3(s * Math.sin(this.tt * 1.7), s * Math.sin(this.tt * 2.3) * 0.8, s * Math.sin(this.tt * 1.1) * 0.5);
  }
  desenhar(camera) {
    const r = this.renderer, ac = r.autoClear;
    if (this.cena.children.length) { r.autoClear = false; r.render(this.cena, camera); r.autoClear = ac; }
    if (this.efk && this.efk.vivos && this.efk.vivos.size) this.efk.desenhar(camera);   // sem efeito no ar, não desenha (QA 1: custo)
  }
  ativas() { return this.vivos.length; }
}
