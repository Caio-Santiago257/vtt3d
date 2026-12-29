// Tela de carregamento (mestre e jogadores): aparece quando um mapa demora a montar e some num esmaecer suave.
// Mostra o que está acontecendo de verdade: etapa, arquivos baixados, megabytes, tempo e uma barra de progresso.
//
// O progresso vem de três fontes:
//  - o LoadingManager padrão do three.js (toda textura e modelo .glb passa por ele): cada arquivo é um item;
//  - o andamento em bytes dos modelos grandes (os .glb avisam enquanto baixam), que dá peso a eles na barra;
//  - as etapas da montagem (buscar o mapa, montar o cenário, chamar os NPCs, preparar a luz).
// O tamanho baixado vem da Resource Timing API do navegador (vale para tudo: imagens, modelos, json).
import * as THREE from 'three';

const DICAS = [
  'Segure o dedo no mapa do mundo para marcar um ping que todos veem.',
  'A régua mede em metros: cada quadrado do grid tem 1,5 m.',
  'Na visão tática os telhados somem e dá para ver quem está lá dentro.',
  'À noite, só enxerga no escuro quem tem visão no escuro (e só até o alcance dela).',
  'O mestre escolhe a hora do dia: manhã, tarde ou noite mudam o céu e a luz.',
  'Tochas e a magia Luz iluminam em volta de quem as carrega.',
  'Na ficha, o Guy prepara as magias do dia fora do combate.',
  'Os NPCs dos mapas prontos seguem a própria rotina; todos os veem no mesmo lugar.',
  'A área de magia mostra quem será atingido antes de lançar.',
  'O botão MAPA abre Faerûn; ⚔ BATALHA volta para o grid.',
];
const ETAPAS = {   // fatia da barra que cada etapa ocupa
  mapa: [0, 0.06], arquivos: [0.06, 0.84], npcs: [0.84, 0.89], magias: [0.89, 0.95], preparar: [0.95, 0.99], pronto: [1, 1],
};
const TEXTO = {
  mapa: 'Buscando o mapa na mesa…', arquivos: 'Baixando o cenário…', npcs: 'Chamando os moradores…',
  magias: 'Preparando as magias…', preparar: 'Acendendo as luzes e preparando a cena…', pronto: 'Pronto!',
};

const fmtMB = (b) => (b / 1048576).toLocaleString('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + ' MB';
const fmtS = (ms) => (ms / 1000).toLocaleString('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + ' s';

function astrolabio() {
  // emblema: anéis que giram em velocidades diferentes, estrela de oito pontas no meio e pontos de constelação
  const raio = (r, w, cls, dash = '') => `<circle class="${cls}" cx="60" cy="60" r="${r}" fill="none" stroke-width="${w}" ${dash ? `stroke-dasharray="${dash}"` : ''}/>`;
  let marcas = '';
  for (let k = 0; k < 24; k++) {
    const a = (k / 24) * Math.PI * 2, r1 = k % 2 ? 49 : 46, r2 = 52;
    marcas += `<line x1="${60 + Math.cos(a) * r1}" y1="${60 + Math.sin(a) * r1}" x2="${60 + Math.cos(a) * r2}" y2="${60 + Math.sin(a) * r2}"/>`;
  }
  let estrela = '';
  for (let k = 0; k < 8; k++) {
    const a = (k / 8) * Math.PI * 2, R = k % 2 ? 11 : 19;
    const p = [[60, 60], [60 + Math.cos(a - 0.22) * 4.5, 60 + Math.sin(a - 0.22) * 4.5], [60 + Math.cos(a) * R, 60 + Math.sin(a) * R], [60 + Math.cos(a + 0.22) * 4.5, 60 + Math.sin(a + 0.22) * 4.5]];
    estrela += `<polygon points="${p.map((q) => q.join(',')).join(' ')}" class="${k % 2 ? 'cg-st2' : 'cg-st1'}"/>`;
  }
  return `<svg viewBox="0 0 120 120" class="cg-emblema" aria-hidden="true">
    <g class="cg-r1">${raio(54, 1.2, 'cg-ouro')}<g class="cg-marcas">${marcas}</g></g>
    <g class="cg-r2">${raio(40, 0.8, 'cg-ouro2', '2 3')}<circle cx="60" cy="20" r="2.6" class="cg-pl"/><circle cx="100" cy="60" r="1.8" class="cg-pl2"/></g>
    <g class="cg-r3"><ellipse cx="60" cy="60" rx="31" ry="12" fill="none" class="cg-ouro" stroke-width="0.9"/><circle cx="91" cy="60" r="2.2" class="cg-pl"/></g>
    <g class="cg-r4"><ellipse cx="60" cy="60" rx="12" ry="31" fill="none" class="cg-ouro2" stroke-width="0.7"/></g>
    <g class="cg-estrela">${estrela}<circle cx="60" cy="60" r="3.2" class="cg-nucleo"/></g>
  </svg>`;
}

class TelaCarregando {
  constructor() {
    this.el = null; this.token = 0; this.ativo = false;
    this.itens = new Map();   // url -> { w, p }
    this.max = 0; this.mostrada = false;
    this._instalarManager();
  }

  _montar() {
    if (this.el) return;
    const el = document.createElement('div');
    el.className = 'cg-tela'; el.setAttribute('role', 'progressbar'); el.setAttribute('aria-valuemin', '0'); el.setAttribute('aria-valuemax', '100');
    el.innerHTML = `
      <div class="cg-ceu"></div><div class="cg-ceu cg-ceu2"></div><div class="cg-brilho"></div>
      <div class="cg-centro">
        ${astrolabio()}
        <div class="cg-sub">PREPARANDO A MESA</div>
        <div class="cg-titulo">Carregando</div>
        <div class="cg-barra"><div class="cg-fill"><div class="cg-shine"></div></div><div class="cg-pct">0%</div></div>
        <div class="cg-etapa">—</div>
        <div class="cg-det">&nbsp;</div>
        <div class="cg-erro" hidden><span></span><button type="button">Tentar de novo</button></div>
      </div>
      <div class="cg-dica"><b>Dica</b><span></span></div>`;
    document.body.appendChild(el);
    this.el = el;
    this.$ = (s) => el.querySelector(s);
  }

  // ------- integração com o three.js: cada textura/modelo é um item da barra
  _instalarManager() {
    const m = THREE.DefaultLoadingManager;
    const ini = m.itemStart.bind(m), fim = m.itemEnd.bind(m), err = m.itemError.bind(m);
    m.itemStart = (url) => { ini(url); if (this.ativo && !this.itens.has(url)) this.itens.set(url, { w: 1, p: 0 }); };
    m.itemEnd = (url) => { fim(url); const it = this.itens.get(url); if (it) it.p = 1; };
    m.itemError = (url) => { err(url); const it = this.itens.get(url); if (it) it.p = 1; };
  }
  // andamento em bytes de um arquivo grande (os .glb avisam enquanto baixam)
  bytes(url, loaded, total) {
    const it = this.itens.get(url);
    if (!it || !total) return;
    it.w = Math.max(1, total / 400000);   // um modelo de 6 MB pesa como ~15 texturas na barra
    it.p = Math.min(0.99, loaded / total);
  }
  onProgress(url) { return (e) => this.bytes(url, e.loaded, e.total); }

  // ------- ciclo de vida
  inicio(titulo = '') {
    const tk = ++this.token;
    this.ativo = true; this.itens.clear(); this.max = 0; this.etapaAtual = 'mapa'; this.t0 = performance.now(); this.erroMsg = '';
    this.titulo = titulo;
    // só aparece se demorar: recarga rápida (uma parede editada) não pisca a tela
    clearTimeout(this._mostrarTimer);
    this._mostrarTimer = setTimeout(() => { if (this.ativo && this.token === tk) this._mostrar(); }, 280);
    if (!this._loop) { const loop = () => { this._loop = this.ativo || this.mostrada ? requestAnimationFrame(loop) : 0; this._desenhar(); }; this._loop = requestAnimationFrame(loop); }
    return tk;
  }
  setTitulo(t) { this.titulo = t || ''; }
  etapa(nome) { if (ETAPAS[nome]) { this.etapaAtual = nome; this.parcialF = 0; } }
  /** andamento (0..1) dentro da etapa atual, para etapas sem arquivos do three (as magias) */
  parcial(f) { this.parcialF = Math.max(this.parcialF || 0, Math.min(1, f)); }
  erro(msg, retry) {
    this._mostrar(); this.erroMsg = msg;
    const e = this.$('.cg-erro'); e.hidden = false; e.querySelector('span').textContent = msg;
    e.querySelector('button').onclick = () => { e.hidden = true; this.erroMsg = ''; retry && retry(); };
  }
  async fim(tk) {
    if (tk !== this.token) return;          // outro carregamento já começou
    this.etapaAtual = 'pronto'; this.ativo = false;
    clearTimeout(this._mostrarTimer);
    if (!this.mostrada) return;
    this._desenhar();
    await new Promise((r) => setTimeout(r, 320));                         // deixa ver o 100%
    if (tk !== this.token || this.ativo) return;
    // transição: a tela se dissolve e a cena aparece saindo do escuro
    document.body.classList.add('cg-revelando');
    this.el.classList.add('cg-saindo');
    await new Promise((r) => setTimeout(r, 950));
    if (tk !== this.token || this.ativo) { this.el.classList.remove('cg-saindo'); return; }
    this.el.classList.remove('cg-visivel', 'cg-saindo');
    this.mostrada = false;
    setTimeout(() => document.body.classList.remove('cg-revelando'), 1300);
  }

  _mostrar() {
    this._montar();
    if (this.mostrada) return;
    this.mostrada = true;
    this.el.classList.remove('cg-saindo');
    document.body.classList.remove('cg-revelando');
    this.el.classList.add('cg-visivel');
    this._dica(); clearInterval(this._dicaTimer); this._dicaTimer = setInterval(() => this.mostrada ? this._dica() : clearInterval(this._dicaTimer), 6000);
  }
  _dica() {
    const s = this.$('.cg-dica span'); s.classList.remove('cg-in'); void s.offsetWidth;
    s.textContent = DICAS[Math.floor(Math.random() * DICAS.length)]; s.classList.add('cg-in');
  }

  // fração de 0 a 1 do carregamento inteiro (nunca volta)
  fracao() {
    const [a, b] = ETAPAS[this.etapaAtual] || [0, 0];
    let f = a;
    if (this.etapaAtual === 'arquivos' || this.etapaAtual === 'npcs') {
      let W = 0, D = 0; for (const it of this.itens.values()) { W += it.w; D += it.w * it.p; }
      const arq = W ? D / W : 0;
      f = this.etapaAtual === 'arquivos' ? a + (b - a) * arq : a + (b - a) * Math.min(1, arq);
    } else if (this.etapaAtual === 'preparar') {
      f = a + (b - a) * Math.min(1, (performance.now() - (this._tPrep || (this._tPrep = performance.now()))) / 900);
    } else if (this.etapaAtual === 'magias') { f = a + (b - a) * (this.parcialF || 0);
    } else if (this.etapaAtual === 'pronto') f = 1;
    if (this.etapaAtual !== 'preparar') this._tPrep = 0;
    // suaviza: anda rápido quando há salto, mas nunca para de todo enquanto espera
    this.max = Math.max(this.max, f);
    return this.max;
  }

  _baixado() {
    let n = 0, b = 0;
    for (const e of performance.getEntriesByType('resource')) {
      if (e.startTime < this.t0) continue;
      n++; b += e.transferSize || e.encodedBodySize || e.decodedBodySize || 0;
    }
    return { n, b };
  }

  _desenhar() {
    if (!this.el || !this.mostrada) return;
    const alvo = this.fracao();
    this._shown = this._shown === undefined ? alvo : this._shown + (alvo - this._shown) * 0.18;
    if (alvo >= 1) this._shown = Math.max(this._shown, 0.995);
    const pct = Math.round(Math.min(1, this._shown) * 100);
    this.$('.cg-fill').style.width = (this._shown * 100).toFixed(2) + '%';
    this.$('.cg-pct').textContent = pct + '%';
    this.el.setAttribute('aria-valuenow', String(pct));
    this.$('.cg-titulo').textContent = this.titulo || 'Carregando';
    this.$('.cg-etapa').textContent = this.erroMsg ? 'Algo deu errado' : TEXTO[this.etapaAtual] || '';
    const tot = this.itens.size, ok = [...this.itens.values()].filter((i) => i.p >= 1).length;
    const { b } = this._baixado();
    const tempo = fmtS((this.ativo ? performance.now() : this._tFim || performance.now()) - this.t0);
    if (!this.ativo && !this._tFim) this._tFim = performance.now();
    if (this.ativo) this._tFim = 0;
    this.$('.cg-det').textContent = `${ok}/${tot} arquivos · ${fmtMB(b)} · ${tempo}`;
  }
}

export const Carregando = new TelaCarregando();
