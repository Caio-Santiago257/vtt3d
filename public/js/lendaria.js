// Ação lendária: os efeitos de tela no estilo "S-Break" da série Trails.
//  sbreak(): a faixa vermelha atravessando a tela ("INIMIGO · AÇÃO LENDÁRIA!") quando o mestre decide usar.
//  cutin():  o corte dos olhos do monstro numa faixa inclinada com bordas neon e o nome da ação embaixo.
// Os dois aparecem em todas as telas (jogadores, mestre e a visão do monstro). Sem som de arquivo: o som é sintetizado.
import { setPortrait } from './combate-ui.js';

let LEND = null;
export async function carregarLendarias() {
  if (LEND) return LEND;
  try { LEND = await (await fetch('/assets/lendarias.json', { cache: 'no-cache' })).json(); } catch { LEND = { modelos: {}, generico: [] }; }
  return LEND;
}
carregarLendarias();
export const acoesDoModelo = (model) => (LEND && LEND.modelos[model] && LEND.modelos[model].acoes) || (LEND && LEND.generico) || [];
const olhosDe = (model) => (LEND && LEND.modelos[model] && LEND.modelos[model].olhos) || `/assets/olhos/${model}.webp`;

function camada() {
  let el = document.querySelector('.lend-camada');
  if (!el) { el = document.createElement('div'); el.className = 'lend-camada'; document.body.appendChild(el); }
  return el;
}

// ---------------------------------------------------------------- som (sintetizado na hora)
let ac = null;
function audio() { try { if (!ac) ac = new (window.AudioContext || window.webkitAudioContext)(); if (ac.state === 'suspended') ac.resume(); } catch {} return ac; }
function ruido(a, dur) {
  const b = a.createBuffer(1, Math.floor(a.sampleRate * dur), a.sampleRate), d = b.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / d.length);
  const s = a.createBufferSource(); s.buffer = b; return s;
}
export function somLendaria(tipo = 'break') {
  const a = audio(); if (!a) return;
  const t = a.currentTime, out = a.createGain(); out.gain.value = 0.32; out.connect(a.destination);
  // golpe grave que desce
  const o = a.createOscillator(), g = a.createGain(); o.type = 'sawtooth';
  o.frequency.setValueAtTime(tipo === 'break' ? 180 : 320, t); o.frequency.exponentialRampToValueAtTime(38, t + 0.55);
  g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.9, t + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.7);
  const lp = a.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 900;
  o.connect(lp); lp.connect(g); g.connect(out); o.start(t); o.stop(t + 0.75);
  // rasgo de ar (whoosh) e um brilho metálico
  const n = ruido(a, 0.6), bp = a.createBiquadFilter(), gn = a.createGain();
  bp.type = 'bandpass'; bp.Q.value = 0.9; bp.frequency.setValueAtTime(600, t); bp.frequency.exponentialRampToValueAtTime(5000, t + 0.35);
  gn.gain.setValueAtTime(0.0001, t); gn.gain.exponentialRampToValueAtTime(0.7, t + 0.08); gn.gain.exponentialRampToValueAtTime(0.0001, t + 0.55);
  n.connect(bp); bp.connect(gn); gn.connect(out); n.start(t);
  for (const [f, d] of (tipo === 'break' ? [[1320, 0.05], [1980, 0.12]] : [[880, 0.0], [1760, 0.06], [2640, 0.1]])) {
    const s = a.createOscillator(), sg = a.createGain(); s.type = 'triangle'; s.frequency.value = f;
    sg.gain.setValueAtTime(0.0001, t + d); sg.gain.exponentialRampToValueAtTime(0.18, t + d + 0.01); sg.gain.exponentialRampToValueAtTime(0.0001, t + d + 0.9);
    s.connect(sg); sg.connect(out); s.start(t + d); s.stop(t + d + 1);
  }
}

// ---------------------------------------------------------------- "INIMIGO · AÇÃO LENDÁRIA!"
export function sbreak({ name = '', oculto = false } = {}) {
  const el = document.createElement('div'); el.className = 'lend-break';
  el.innerHTML = '<div class="lb-flash"></div><div class="lb-faixa"><div class="lb-raios"><i></i><i></i><i></i><i></i><i></i><i></i></div>'
    + '<div class="lb-texto"><span class="lb-pre">INIMIGO</span><b>AÇÃO LENDÁRIA!</b></div><div class="lb-brilho"></div></div><div class="lb-quem"></div>';
  el.querySelector('.lb-quem').textContent = oculto ? '⚜ ???' : '⚜ ' + name;
  camada().appendChild(el);
  document.body.classList.add('lend-tremor'); setTimeout(() => document.body.classList.remove('lend-tremor'), 520);
  somLendaria('break');
  try { navigator.vibrate && navigator.vibrate([60, 40, 140]); } catch {}
  if (window.__lendHold) return el;   // conferência: a faixa fica parada na tela
  setTimeout(() => el.classList.add('sai'), 2300);
  setTimeout(() => el.remove(), 2900);
}

// ---------------------------------------------------------------- corte dos olhos + nome da ação
export function cutin({ model = '', acao = '', oculto = false, nota = '' } = {}) {
  const el = document.createElement('div'); el.className = 'lend-cutin';
  el.innerHTML = '<div class="lc-fundo"></div><div class="lc-faixa"><div class="lc-borda a"></div><div class="lc-janela"><img alt=""><div class="lc-luz"></div><div class="lc-scan"></div></div><div class="lc-borda b"></div>'
    + '<div class="lc-raios"><i></i><i></i><i></i><i></i><i></i></div></div><div class="lc-faiscas"><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div>'
    + '<div class="lc-placa"><span></span><small></small></div>';
  const img = el.querySelector('img');
  if (oculto) { img.remove(); el.classList.add('oculto'); }
  else {
    img.src = olhosDe(model);
    // sem faixa própria: usa o retrato do monstro, ampliado na altura dos olhos
    img.onerror = () => { img.onerror = null; el.classList.add('retrato'); setPortrait(img, model); };
  }
  el.querySelector('.lc-placa span').textContent = acao || 'Ação lendária';
  el.querySelector('.lc-placa small').textContent = nota;
  camada().appendChild(el);
  somLendaria('acao');
  if (window.__lendHold) return el;
  setTimeout(() => el.classList.add('sai'), 2500);
  setTimeout(() => el.remove(), 3100);
}
