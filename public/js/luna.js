// Luna, a mascote do grupo: golden retriever de armadura, "Cavaleira da Companhia" (ficha caseira, nível 7, D&D 2024).
// - A Kaira invoca a Luna com a ação bônus, num ponto a até 9 m (visão tática para escolher o lugar).
// - Quem joga de Kaira pode passar para a visão da Luna e jogar o turno dela (moldura dentro do celular).
// - Investida da Companheira: se a Luna andou pelo menos 3 m em linha reta na direção do alvo e morde, vira Investida
//   sozinha (o servidor confere e avisa todo mundo).
// Aqui ficam os números fixos da ficha, o painel da ficha e o brilho da invocação.
import * as THREE from 'three';
import { glowTexture } from './gfx.js';

const h = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt !== undefined) e.textContent = txt; return e; };

export const LUNA = {
  nome: 'Luna', titulo: 'Cavaleira da Companhia', nivel: 7, tamanho: 'Médio', tipo: 'Fera', tendencia: 'Leal e Boa',
  papel: 'Combatente, protetora e companheira', deslocamento: 12, idiomas: 'Compreende comandos simples dos companheiros; não fala',
  atr: { for: 16, des: 14, con: 15, int: 6, sab: 14, car: 12 },
  ca: 16, pvMax: 51, dv: '7d8 + 14', prof: 3, iniciativa: 2, percPassiva: 15, cd: 14,
  salv: 'Força +6, Constituição +5', pericias: 'Atletismo +6, Percepção +5, Sobrevivência +5',
  sentidos: 'Faro e audição aguçados · visão normal (sem visão no escuro)',
  usos: { instinto: { max: 2, nome: 'Instinto Protetor', volta: 'descanso longo' }, latido: { max: 1, nome: 'Latido Heroico', volta: 'descanso longo (1 por dia)' } },
  tracos: [
    ['Faro e Audição Aguçados', 'Vantagem em Sabedoria (Percepção) que dependa do olfato ou da audição, e em Sabedoria (Sobrevivência) para rastrear uma criatura pelo cheiro. Reconhece cheiros familiares e segue rastros recentes.'],
    ['Lealdade Inabalável', 'Consciente e a até 9 m de um aliado consciente: vantagem nos testes de resistência para evitar ou encerrar a condição Amedrontado.'],
  ],
  acoes: [
    { id: 'mordida', tipo: 'Ação', nome: 'Mordida', resumo: '+6 para acertar · 1d8 + 3 perfurante · alcance 1,5 m',
      texto: 'Ataque corpo a corpo: +6 para acertar, alcance 1,5 m, um alvo. Acerto: 1d8 + 3 de dano perfurante.' },
    { id: 'investida', tipo: 'Ação (automática)', nome: 'Investida da Companheira', resumo: 'Andou 3 m ou mais em linha reta até o alvo e mordeu: o alvo pode cair',
      texto: 'A Luna avança até 6 m em linha reta na direção de uma criatura e morde. Se ela andou pelo menos 3 m em linha reta logo antes e acertar, o alvo faz teste de resistência de Força CD 14; se falhar, fica Caído. Substitui a Mordida (não é um ataque a mais) e usa o deslocamento do turno. No app é automática: ande 3 m ou mais na direção do alvo e use Mordida.' },
    { id: 'latido', tipo: 'Ação bônus · 1 por dia (volta no descanso longo)', nome: 'Latido Heroico', resumo: 'Personagens aliados a até 9 m ganham 5 + proficiência (hoje 8) PV temporários e vantagem na próxima rolagem',
      texto: 'Um latido que encoraja os companheiros: cada personagem de jogador aliado a até 9 m da Luna recebe 5 + o bônus de proficiência da Luna em pontos de vida temporários (no nível 7: 5 + 3 = 8; sobe com o nível dela) e tem vantagem na PRIMEIRA rolagem que fizer depois do latido, qualquer que seja (ataque, teste ou resistência). Inimigos e criaturas do mestre no alcance não são afetados. PV temporários não somam: fica o maior. O app escolhe sozinho quem está no alcance e aplica os PV nas fichas; a vantagem fica no registro do combate para a mesa lembrar.' },
    { id: 'instinto', tipo: 'Reação · 2 por descanso longo', nome: 'Instinto Protetor', resumo: 'Reduz em 1d8 + 3 o dano de um ataque num aliado a até 1,5 m',
      texto: 'Quando uma criatura que a Luna vê, a até 1,5 m dela, sofre dano de um ataque, a Luna intervém e reduz esse dano em 1d8 + 3. A redução vem depois de saber o dano e antes de aplicá-lo. Precisa estar consciente; gasta a reação da rodada.' },
  ],
  equip: 'Armadura da Companhia: feita sob medida para a anatomia quadrúpede dela; placas douradas e de bronze, gravações e o símbolo de uma pata no peitoral. Já está na CA 16; não reduz o deslocamento nem dá desvantagem nas perícias.',
  regras: [
    'Tem o próprio turno na iniciativa (logo depois da Kaira) e age normalmente nele: uma ação e, quando a habilidade permitir, a reação.',
    'Instinto Protetor gasta a reação: não dá para usar de novo até o começo do próximo turno dela.',
    'Investida da Companheira substitui a Mordida e não dá um segundo ataque.',
    'Latido Heroico é ação bônus, 1 vez por dia: dá PV temporários (não cura PV perdidos) e vantagem na primeira rolagem seguinte de cada aliado alcançado.',
    'Se a Luna cair a 0 pontos de vida, ela volta para o totem mágico em que fica guardada. Para voltar à luta, a Kaira a invoca de novo.',
    'A Luna não é montaria.',
  ],
};
export const LUNA_ACAO = { mordida: 'Mordida', latido: 'Latido Heroico', instinto: 'Instinto Protetor', luna: 'Invocar Luna' };
const mod = (v) => Math.floor((v - 10) / 2), fmtMod = (n) => (n >= 0 ? '+' : '−') + Math.abs(n);
const ATR = [['for', 'FOR'], ['des', 'DES'], ['con', 'CON'], ['int', 'INT'], ['sab', 'SAB'], ['car', 'CAR']];
export const novaFichaLuna = () => ({ hero: 'Luna', pvMax: LUNA.pvMax, pv: LUNA.pvMax, pvTemp: 0, usos: { instinto: 2, latido: 1 }, notas: '' });

// ---------------------------------------------------------------- painel da ficha (mesmo visual da ficha dos heróis)
export class FichaLuna {
  // opts: { session: () => Session, toast(msg, cls) }
  constructor(opts) {
    this.o = opts; this.tab = 'ficha'; this.local = null; this.dirty = 0;
    const el = this.el = h('div', 'ficha-painel ficha-luna'); el.hidden = true; el.dataset.classe = 'Luna';
    el.innerHTML = '<div class="fp-topo"><div class="fp-tit"><b>LUNA</b><small></small></div><button class="fp-fechar" aria-label="Fechar">✕</button></div><div class="fp-abas"></div><div class="fp-corpo"></div>';
    el.querySelector('.fp-fechar').onclick = () => this.close();
    document.body.appendChild(el);
  }
  get f() {
    const s = this.o.session(), srv = s && s.fichas && s.fichas.Luna;
    if (this.local && (this.dirty > performance.now() || !srv)) return this.local;
    this.local = srv ? JSON.parse(JSON.stringify(srv)) : novaFichaLuna();
    return this.local;
  }
  save() {
    const f = this.local; if (!f) return;
    this.dirty = performance.now() + 1500; clearTimeout(this.tm);
    this.tm = setTimeout(() => { const s = this.o.session(); if (s) s.send({ t: 'ficha', hero: 'Luna', ficha: f }); }, 250);
  }
  change(fn) { const f = this.f; fn(f); this.save(); this.render(); }
  open(tab) { if (tab) this.tab = tab; this.el.hidden = false; document.body.classList.add('ficha-aberta'); this.render(); }
  close() { this.el.hidden = true; document.body.classList.remove('ficha-aberta'); }
  get isOpen() { return !this.el.hidden; }
  onServer() { if (this.isOpen && this.dirty < performance.now()) this.render(); }
  sec(body, t) { body.appendChild(h('div', 'fp-sec', t)); }
  render() {
    const f = this.f;
    this.el.querySelector('.fp-tit small').textContent = `${LUNA.titulo} · nível ${LUNA.nivel} · ${LUNA.tamanho}, ${LUNA.tipo}`;
    const abas = this.el.querySelector('.fp-abas'); abas.textContent = '';
    for (const [id, nome] of [['ficha', 'FICHA'], ['acoes', 'AÇÕES'], ['recursos', 'RECURSOS']]) {
      const b = h('button', id === this.tab ? 'sel' : '', nome); b.onclick = () => { this.tab = id; this.render(); this.el.querySelector('.fp-corpo').scrollTop = 0; };
      abas.appendChild(b);
    }
    const body = this.el.querySelector('.fp-corpo'), top = body.scrollTop; body.textContent = '';
    if (this.tab === 'ficha') this.renderFicha(body, f);
    else if (this.tab === 'acoes') this.renderAcoes(body, f);
    else this.renderRecursos(body, f);
    body.scrollTop = top;
  }
  renderFicha(body, f) {
    const L = LUNA;
    const box = h('div', 'fp-grandes');
    for (const [k, v] of [['CA', L.ca], ['PV', `${f.pv}/${f.pvMax}` + (f.pvTemp ? ` +${f.pvTemp}` : '')], ['DESLOC.', '12 m'], ['INICIATIVA', fmtMod(L.iniciativa)], ['PROF.', '+' + L.prof], ['CD', L.cd]]) {
      const c = h('div', 'fp-grande'); c.append(h('small', '', k), h('b', '', String(v))); box.appendChild(c);
    }
    body.appendChild(box);
    this.pvRapido(body, f);
    this.sec(body, 'ATRIBUTOS');
    const atr = h('div', 'fp-atrs');
    for (const [k, nome] of ATR) { const c = h('div', 'fp-atr'); c.append(h('small', '', nome), h('b', '', fmtMod(mod(L.atr[k]))), h('em', '', String(L.atr[k]))); atr.appendChild(c); }
    body.appendChild(atr);
    const lin = (rot, txt) => { const p = h('p', 'fp-linha'); p.append(h('b', '', rot + ' '), document.createTextNode(txt)); body.appendChild(p); };
    lin('Testes de resistência:', L.salv);
    lin('Perícias:', L.pericias);
    lin('Sentidos:', `${L.sentidos} · Percepção passiva ${L.percPassiva}`);
    lin('Dados de vida:', L.dv);
    lin('Idiomas:', L.idiomas);
    lin('Tendência:', `${L.tendencia} · ${L.papel}`);
    this.sec(body, 'TRAÇOS');
    for (const [n, t] of L.tracos) { const d = h('div', 'fp-car liberada'); d.append(h('b', '', n), h('p', '', t)); body.appendChild(d); }
    this.sec(body, 'EQUIPAMENTO');
    body.appendChild(h('p', 'fp-linha', L.equip));
    this.sec(body, 'REGRAS DE USO');
    const ul = h('ul', 'fp-regras'); for (const r of L.regras) ul.appendChild(h('li', '', r)); body.appendChild(ul);
  }
  renderAcoes(body, f) {
    body.appendChild(h('p', 'fp-nota', 'No combate, estas opções ficam no menu da Luna (AÇÃO, AÇÃO BÔNUS e REAÇÃO). Dados e acertos continuam na mesa.'));
    for (const a of LUNA.acoes) {
      const d = h('div', 'fp-car liberada luna-acao');
      const topo = h('div', 'la-topo'); topo.append(h('b', '', a.nome), h('span', 'la-tipo', a.tipo));
      d.append(topo, h('small', 'la-resumo', a.resumo), h('p', '', a.texto));
      const u = LUNA.usos[a.id];
      if (u) { const n = f.usos[a.id] ?? u.max; d.appendChild(h('span', 'la-usos' + (n ? '' : ' zero'), n ? `${n} de ${u.max} ${n === 1 ? 'uso' : 'usos'} · volta no ${u.volta}` : `sem usos · volta no ${u.volta}`)); }
      body.appendChild(d);
    }
  }
  // − / + direto na ficha: um toque muda 1 PV (ou 5). Dano gasta primeiro os PV temporários; nunca passa do máximo
  pvRapido(body, f) {
    const r = h('div', 'fp-pv-rapido');
    const mexe = (d) => this.change((g) => {
      if (d < 0) { let x = -d; const t = Math.min(g.pvTemp || 0, x); g.pvTemp -= t; x -= t; g.pv = Math.max(0, g.pv - x); }
      else g.pv = Math.min(g.pvMax, Math.max(0, g.pv) + d);
      if (g.pv <= 0 && this.o.toast) this.o.toast('A Luna caiu a 0 PV: ela volta para o totem mágico.', 'neg');
    });
    for (const d of [-5, -1]) { const b = h('button', 'menos', String(d).replace('-', '−')); b.onclick = () => mexe(d); r.appendChild(b); }
    const n = h('div', 'fp-pv-rapido-n'); n.append(h('small', '', 'PONTOS DE VIDA'), h('b', '', `${f.pv} / ${f.pvMax}`)); if (f.pvTemp) n.appendChild(h('em', '', `+${f.pvTemp} temp.`)); r.appendChild(n);
    for (const d of [1, 5]) { const b = h('button', 'mais', '+' + d); b.onclick = () => mexe(d); r.appendChild(b); }
    body.appendChild(r);
  }
  renderRecursos(body, f) {
    this.sec(body, 'PONTOS DE VIDA');
    this.pvRapido(body, f);
    const pv = h('div', 'fp-pv');
    const big = h('div', 'fp-pv-n'); big.append(h('b', '', String(f.pv)), h('span', '', ' / ' + f.pvMax)); if (f.pvTemp) big.appendChild(h('em', '', ` +${f.pvTemp} temp.`));
    pv.appendChild(big);
    const bar = h('div', 'fp-pv-bar'); const fill = h('i'); fill.style.width = Math.max(0, Math.min(100, f.pv / f.pvMax * 100)) + '%'; bar.appendChild(fill); pv.appendChild(bar);
    const row = h('div', 'fp-pv-bt');
    const num = h('input'); num.type = 'number'; num.min = 0; num.value = 5; num.className = 'fp-pv-in';
    const val = () => Math.max(0, Math.round(Number(num.value) || 0));
    const dano = h('button', 'dano', 'DANO'); dano.onclick = () => this.change((g) => { let d = val(); const t = Math.min(g.pvTemp, d); g.pvTemp -= t; d -= t; g.pv = Math.max(0, g.pv - d); });
    const cura = h('button', 'cura', 'CURA'); cura.onclick = () => this.change((g) => { g.pv = Math.min(g.pvMax, Math.max(0, g.pv) + val()); });
    const temp = h('button', '', 'PV TEMP.'); temp.onclick = () => this.change((g) => { g.pvTemp = Math.max(g.pvTemp, val()); });
    row.append(num, dano, cura, temp); pv.appendChild(row);
    if (f.pv <= 0) pv.appendChild(h('p', 'fp-nota alerta', 'A Luna caiu a 0 PV: ela voltou para o totem mágico em que fica guardada. A Kaira pode invocá-la de novo.'));
    body.appendChild(pv);
    this.sec(body, 'USOS');
    for (const [k, u] of Object.entries(LUNA.usos)) {
      const n = f.usos[k] ?? u.max;
      const r = h('div', 'fp-uso'); r.append(h('span', '', u.nome));
      const dots = h('div', 'fp-dots');
      for (let i = 0; i < u.max; i++) {
        const d = h('button', 'fp-dot' + (i < n ? ' on' : '')); d.title = i < n ? 'Disponível (toque para gastar)' : 'Gasto (toque para recuperar)';
        d.onclick = () => this.change((g) => { g.usos[k] = i < n ? n - 1 : n + 1; });
        dots.appendChild(d);
      }
      r.append(dots, h('small', '', `volta no ${u.volta}`)); body.appendChild(r);
    }
    this.sec(body, 'DESCANSO');
    const db = h('div', 'fp-descanso');
    const curto = h('button', '', 'DESCANSO CURTO'); curto.onclick = () => { this.o.toast && this.o.toast('Descanso curto: nada da Luna volta (o Latido Heroico é 1 por dia, volta no descanso longo).'); };
    let conf = 0;
    const longo = h('button', 'longo', 'DESCANSO LONGO');
    longo.onclick = () => {
      if (performance.now() > conf) { conf = performance.now() + 2500; longo.textContent = 'CONFIRMAR?'; setTimeout(() => { longo.textContent = 'DESCANSO LONGO'; }, 2600); return; }
      this.change((g) => { g.pv = g.pvMax; g.pvTemp = 0; g.usos = { instinto: 2, latido: 1 }; });
      this.o.toast && this.o.toast('Descanso longo: PV e usos da Luna recuperados.');
    };
    db.append(curto, longo); body.appendChild(db);
    this.sec(body, 'ANOTAÇÕES');
    const ta = h('textarea', 'fp-notas'); ta.value = f.notas || ''; ta.rows = 4;
    ta.oninput = () => { const g = this.f; g.notas = ta.value; this.save(); };
    body.appendChild(ta);
  }
}

// ---------------------------------------------------------------- brilho da invocação
// Um anel dourado se abre no chão com a marca de uma pata, uma coluna de luz sobe, faíscas giram e um clarão
// branco cobre a chegada da Luna (o modelo aparece ~0,55 s depois do começo, no meio do clarão).
let pawTex = null;
function pawTexture() {
  if (pawTex) return pawTex;
  const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
  g.translate(128, 128);
  const glow = g.createRadialGradient(0, 0, 10, 0, 0, 128); glow.addColorStop(0, 'rgba(255,236,170,0.55)'); glow.addColorStop(1, 'rgba(255,200,90,0)');
  g.fillStyle = glow; g.fillRect(-128, -128, 256, 256);
  g.strokeStyle = 'rgba(255,240,190,1)'; g.lineWidth = 6; g.beginPath(); g.arc(0, 0, 112, 0, Math.PI * 2); g.stroke();
  g.lineWidth = 2; g.beginPath(); g.arc(0, 0, 98, 0, Math.PI * 2); g.stroke();
  for (let i = 0; i < 24; i++) { const a = i / 24 * Math.PI * 2; g.beginPath(); g.moveTo(Math.cos(a) * 100, Math.sin(a) * 100); g.lineTo(Math.cos(a) * 110, Math.sin(a) * 110); g.stroke(); }
  g.fillStyle = 'rgba(255,248,220,1)';
  g.beginPath(); g.ellipse(0, 22, 34, 28, 0, 0, Math.PI * 2); g.fill();
  for (const [x, y, r] of [[-38, -18, 14], [-14, -42, 15], [14, -42, 15], [38, -18, 14]]) { g.beginPath(); g.ellipse(x, y, r * 0.85, r, 0, 0, Math.PI * 2); g.fill(); }
  pawTex = new THREE.CanvasTexture(c); pawTex.colorSpace = THREE.SRGBColorSpace;
  return pawTex;
}
const FX = new Set();
export function fxInvocar(scene, x, y, z) {
  const g = new THREE.Group(); g.position.set(x, y, z); scene.add(g);
  const add = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending };
  const gold = new THREE.Color(0xffd98a);
  const disc = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 2.6), new THREE.MeshBasicMaterial({ map: pawTexture(), color: gold, ...add, opacity: 0, side: THREE.DoubleSide }));
  disc.rotation.x = -Math.PI / 2; disc.position.y = 0.06; disc.renderOrder = 5;
  const col = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.9, 6, 20, 1, true), new THREE.MeshBasicMaterial({ color: gold, ...add, opacity: 0, side: THREE.DoubleSide }));
  col.position.y = 3; col.renderOrder = 5;
  const flash = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture(), color: 0xfff6e0, ...add, opacity: 0 })); flash.position.y = 0.9; flash.renderOrder = 6;
  const N = 46, geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 3), 3));
  const sparks = new THREE.Points(geo, new THREE.PointsMaterial({ map: glowTexture(), color: gold, size: 0.2, sizeAttenuation: true, ...add })); sparks.renderOrder = 6;
  const seed = Array.from({ length: N }, () => [Math.random() * Math.PI * 2, Math.random(), 0.4 + Math.random() * 1.2]);
  const light = new THREE.PointLight(0xffd890, 0, 10, 1.6); light.position.y = 1.2;
  g.add(disc, col, flash, sparks, light);
  FX.add({ g, disc, col, flash, sparks, seed, light, t: 0 });
}
export function tickFx(dt) {
  for (const f of FX) {
    f.t += dt; const t = f.t;
    const ease = (a, b) => Math.max(0, Math.min(1, (t - a) / (b - a)));
    const k = ease(0, 0.35), out = 1 - ease(1.3, 2.2);
    f.disc.material.opacity = k * out; f.disc.scale.setScalar(0.4 + 0.6 * k + 0.08 * Math.sin(t * 6)); f.disc.rotation.z = t * 0.8;
    f.col.material.opacity = 0.5 * ease(0.1, 0.45) * (1 - ease(0.7, 1.5)); f.col.scale.set(1 - 0.3 * ease(0.5, 1.2), 0.3 + 0.7 * ease(0.1, 0.5), 1 - 0.3 * ease(0.5, 1.2));
    const fl = Math.exp(-(((t - 0.55) / 0.16) ** 2)); f.flash.material.opacity = fl; f.flash.scale.setScalar(1.2 + 3.2 * fl);
    f.light.intensity = 30 * (fl + 0.35 * k * out);
    const p = f.sparks.geometry.attributes.position;
    f.seed.forEach(([a, h0, r], i) => {
      const u = (t * 0.7 + h0) % 1, ang = a + t * 2.4;
      p.setXYZ(i, Math.cos(ang) * r * (1 - u * 0.5), u * 2.6, Math.sin(ang) * r * (1 - u * 0.5));
    });
    p.needsUpdate = true; f.sparks.material.opacity = k * out;
    if (t > 2.3) { f.g.removeFromParent(); f.g.traverse((o) => { if (o.geometry) o.geometry.dispose(); if (o.material) o.material.dispose(); }); FX.delete(f); }
  }
}
