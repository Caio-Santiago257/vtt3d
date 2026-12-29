// Som das magias, gerado por código (como o chiado do sopro): carga, lançamento e impacto, no mesmo instante da
// imagem. Volume geral e liga/desliga ficam no aparelho (localStorage 'vtt.somMagias' = 0..1; 0 = desligado).
// Distância: quanto mais longe de quem ouve, mais baixo e mais abafado.

let ac = null, mestre = null, ruido = null;
const ouvinte = { x: 0, y: 0, z: 0 };

export function volume() { try { const v = localStorage.getItem('vtt.somMagias'); return v === null ? 0.8 : Math.max(0, Math.min(1, Number(v))); } catch { return 0.8; } }
export function setVolume(v) { try { localStorage.setItem('vtt.somMagias', String(v)); } catch { /* sem armazenamento */ } if (mestre) mestre.gain.value = v; }
export function setOuvinte(p) { ouvinte.x = p.x; ouvinte.y = p.y; ouvinte.z = p.z; }

function ctx() {
  if (volume() <= 0) return null;
  try {
    if (!ac) {
      ac = new (window.AudioContext || window.webkitAudioContext)();
      mestre = ac.createGain(); mestre.gain.value = volume();
      const comp = ac.createDynamicsCompressor(); comp.threshold.value = -14; comp.ratio.value = 4;
      mestre.connect(comp).connect(ac.destination);
      const len = ac.sampleRate * 2; ruido = ac.createBuffer(1, len, ac.sampleRate);
      const d = ruido.getChannelData(0); for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    }
    if (ac.state === 'suspended') ac.resume();
    return ac;
  } catch { return null; }
}

// saída com distância: ganho e filtro passa-baixa
function saida(a, p, ganho = 1) {
  const d = p ? Math.hypot(p.x - ouvinte.x, p.y - ouvinte.y, p.z - ouvinte.z) : 0;
  const g = a.createGain(); g.gain.value = ganho / (1 + d * 0.045);
  const f = a.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = Math.max(900, 16000 / (1 + d * 0.08));
  g.connect(f).connect(mestre);
  return g;
}
function fonteRuido(a) { const s = a.createBufferSource(); s.buffer = ruido; s.loop = true; return s; }
function env(param, t0, pts) { param.setValueAtTime(pts[0][1], t0 + pts[0][0]); for (const [t, v] of pts.slice(1)) param.linearRampToValueAtTime(v, t0 + t); }

// ---- peças
function sopro(a, out, t0, dur, f0, f1, q = 1.2, pico = 0.6) {   // ruído filtrado que varre de f0 a f1
  const n = fonteRuido(a), bp = a.createBiquadFilter(), g = a.createGain();
  bp.type = 'bandpass'; bp.Q.value = q; bp.frequency.setValueAtTime(f0, t0); bp.frequency.exponentialRampToValueAtTime(Math.max(40, f1), t0 + dur);
  env(g.gain, t0, [[0, 0.0001], [dur * 0.3, pico], [dur, 0.0001]]);
  n.connect(bp).connect(g).connect(out); n.start(t0); n.stop(t0 + dur + 0.05);
}
function tom(a, out, t0, dur, f0, f1, tipo = 'sine', pico = 0.3, ataque = 0.01) {
  const o = a.createOscillator(), g = a.createGain(); o.type = tipo;
  o.frequency.setValueAtTime(f0, t0); o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t0 + dur);
  env(g.gain, t0, [[0, 0.0001], [ataque, pico], [dur, 0.0001]]);
  o.connect(g).connect(out); o.start(t0); o.stop(t0 + dur + 0.05);
}
function estalos(a, out, t0, dur, n = 24, pico = 0.25) {   // crepitar de fogo: cliques curtos espalhados
  for (let i = 0; i < n; i++) {
    const t = t0 + Math.random() * dur, s = fonteRuido(a), hp = a.createBiquadFilter(), g = a.createGain();
    hp.type = 'highpass'; hp.frequency.value = 1800 + Math.random() * 3000;
    env(g.gain, t, [[0, 0.0001], [0.003, pico * (0.4 + Math.random() * 0.6) * (1 - (t - t0) / dur)], [0.04, 0.0001]]);
    s.connect(hp).connect(g).connect(out); s.start(t, Math.random()); s.stop(t + 0.06);
  }
}
function sino(a, out, t0, freqs, dur = 1.6, pico = 0.12) {
  freqs.forEach((f, i) => { tom(a, out, t0 + i * 0.07, dur, f, f * 0.998, 'sine', pico, 0.006); tom(a, out, t0 + i * 0.07, dur * 0.6, f * 2.01, f * 2.0, 'sine', pico * 0.35, 0.004); });
}

// ---- receitas: nome -> fn(a, out, t0)
const RECEITAS = {
  // carga
  carga_fogo: (a, o, t) => { sopro(a, o, t, 1.0, 300, 1400, 0.8, 0.35); estalos(a, o, t + 0.2, 0.8, 18, 0.12); tom(a, o, t, 1.0, 70, 110, 'sine', 0.18, 0.4); },
  carga_luz: (a, o, t) => { sino(a, o, t, [660, 990], 1.2, 0.05); sopro(a, o, t, 0.8, 2000, 4000, 2, 0.08); },
  carga_furia: (a, o, t) => { tom(a, o, t, 0.18, 70, 45, 'sine', 0.8, 0.005); tom(a, o, t + 0.32, 0.18, 70, 45, 'sine', 0.8, 0.005); sopro(a, o, t, 0.3, 200, 90, 1, 0.3); sopro(a, o, t + 0.32, 0.3, 200, 90, 1, 0.3); },
  carga_arcana: (a, o, t) => { tom(a, o, t, 0.8, 220, 440, 'triangle', 0.06, 0.3); sopro(a, o, t, 0.8, 800, 2400, 3, 0.1); },
  // lançamento
  lanca_fogo: (a, o, t) => { sopro(a, o, t, 0.6, 1800, 220, 0.7, 0.55); tom(a, o, t, 0.4, 160, 60, 'sawtooth', 0.06, 0.02); },
  lanca_luz: (a, o, t) => { sopro(a, o, t, 0.5, 3000, 1200, 1.5, 0.12); sino(a, o, t, [880], 0.9, 0.06); },
  lanca_arcana: (a, o, t) => { sopro(a, o, t, 0.4, 2600, 600, 2, 0.3); },
  // impacto
  fogo_grande: (a, o, t) => {
    tom(a, o, t, 1.6, 90, 28, 'sine', 1.0, 0.005);        // estrondo grave
    sopro(a, o, t, 1.4, 900, 90, 0.6, 1.0);                 // rajada
    sopro(a, o, t, 0.25, 4000, 1500, 0.8, 0.6);             // estalo inicial
    estalos(a, o, t + 0.15, 2.4, 60, 0.3);                  // fogo crepitando depois
  },
  fogo_leve: (a, o, t) => { tom(a, o, t, 0.8, 110, 40, 'sine', 0.6, 0.005); sopro(a, o, t, 0.7, 1200, 120, 0.7, 0.6); estalos(a, o, t + 0.1, 1.0, 20, 0.2); },
  cura: (a, o, t) => { sino(a, o, t, [523.25, 659.25, 783.99, 1046.5], 2.2, 0.09); sopro(a, o, t, 1.6, 2500, 6000, 4, 0.05); },
  furia: (a, o, t) => {
    // urro: serra filtrada por formantes que abrem e fecham, sobre um baque grave da pisada
    tom(a, o, t, 0.5, 60, 30, 'sine', 1.0, 0.004); sopro(a, o, t, 0.5, 400, 80, 0.8, 0.8);
    const r = a.createOscillator(), f1 = a.createBiquadFilter(), f2 = a.createBiquadFilter(), g = a.createGain(), m = a.createGain();
    r.type = 'sawtooth'; r.frequency.setValueAtTime(110, t + 0.25); r.frequency.linearRampToValueAtTime(150, t + 0.6); r.frequency.linearRampToValueAtTime(95, t + 1.6);
    const lfo = a.createOscillator(); lfo.frequency.value = 28; const lg = a.createGain(); lg.gain.value = 9; lfo.connect(lg).connect(r.frequency);
    f1.type = 'bandpass'; f1.frequency.setValueAtTime(500, t + 0.25); f1.frequency.linearRampToValueAtTime(780, t + 0.7); f1.Q.value = 4;
    f2.type = 'bandpass'; f2.frequency.value = 1250; f2.Q.value = 5;
    env(g.gain, t + 0.25, [[0, 0.0001], [0.12, 0.5], [1.0, 0.4], [1.45, 0.0001]]);
    r.connect(f1).connect(g); r.connect(f2).connect(m); m.gain.value = 0.5; m.connect(g); g.connect(o);
    const n = fonteRuido(a), nb = a.createBiquadFilter(), ng = a.createGain(); nb.type = 'bandpass'; nb.frequency.value = 900; nb.Q.value = 0.8;
    env(ng.gain, t + 0.25, [[0, 0.0001], [0.15, 0.25], [1.4, 0.0001]]); n.connect(nb).connect(ng).connect(o);
    for (const x of [r, lfo, n]) { x.start(t + 0.25); x.stop(t + 1.8); }
  },
  arcano: (a, o, t) => { tom(a, o, t, 0.6, 600, 200, 'triangle', 0.2, 0.005); sopro(a, o, t, 0.5, 3000, 500, 1.5, 0.4); },
  // 1.5: resto das assinaturas
  trovao: (a, o, t) => { sopro(a, o, t, 0.08, 6000, 2000, 0.6, 0.9); estalos(a, o, t, 0.25, 30, 0.35); tom(a, o, t + 0.05, 1.6, 70, 30, 'sine', 0.7, 0.01); sopro(a, o, t + 0.1, 1.8, 300, 60, 0.5, 0.5); },
  gelo: (a, o, t) => { sino(a, o, t, [1568, 2093, 2637], 0.9, 0.05); sopro(a, o, t, 0.4, 5000, 2500, 3, 0.15); estalos(a, o, t + 0.1, 0.4, 10, 0.12); },
  granizo: (a, o, t) => { estalos(a, o, t, 2.4, 140, 0.25); tom(a, o, t, 2.0, 90, 50, 'sine', 0.25, 0.3); sopro(a, o, t, 2.4, 900, 300, 0.6, 0.25); },
  sopro_elemental: (a, o, t) => { sopro(a, o, t, 0.9, 600, 2600, 0.6, 0.6); sopro(a, o, t + 0.1, 0.8, 300, 900, 0.8, 0.3); estalos(a, o, t + 0.1, 0.8, 30, 0.12); },
  muralha: (a, o, t) => { sopro(a, o, t, 1.6, 200, 1800, 0.6, 0.45); estalos(a, o, t + 0.3, 1.6, 40, 0.15); tom(a, o, t, 1.4, 55, 90, 'sine', 0.3, 0.3); },
  fenda: (a, o, t) => { sopro(a, o, t, 0.5, 4000, 400, 4, 0.35); tom(a, o, t, 0.6, 880, 220, 'triangle', 0.08, 0.01); },
  dardo: (a, o, t) => { tom(a, o, t, 0.25, 1200, 600, 'triangle', 0.08, 0.005); sopro(a, o, t, 0.2, 4000, 1500, 3, 0.1); },
  trama: (a, o, t) => { for (let i = 0; i < 4; i++) tom(a, o, t + i * 0.3, 1.4, 330 * (1 + i * 0.25), 330 * (1 + i * 0.25) * 1.02, 'sine', 0.04, 0.3); },
  sino_luz: (a, o, t) => { sino(a, o, t, [987.77, 1318.5], 1.4, 0.08); },
  coluna_luz: (a, o, t) => { sino(a, o, t, [440, 659.25, 880], 1.6, 0.07); sopro(a, o, t, 0.6, 5000, 800, 1.2, 0.3); },
  coluna_fogo: (a, o, t) => { sopro(a, o, t, 1.2, 4000, 200, 0.6, 0.7); tom(a, o, t, 1.6, 90, 35, 'sine', 0.7, 0.01); estalos(a, o, t + 0.2, 1.4, 40, 0.2); sino(a, o, t, [440, 659.25], 1.2, 0.05); },
  espiritos: (a, o, t) => { sopro(a, o, t, 2.0, 700, 1400, 6, 0.15); sino(a, o, t + 0.2, [523.25, 783.99], 2.0, 0.05); },
  arma_luz: (a, o, t) => { sino(a, o, t, [698.46, 1046.5], 1.0, 0.07); sopro(a, o, t, 0.3, 3000, 1200, 1.5, 0.2); },
  revive: (a, o, t) => { sopro(a, o, t, 1.0, 300, 3000, 2, 0.15); sino(a, o, t + 1.0, [523.25, 659.25, 783.99, 1046.5, 1318.5], 2.4, 0.1); },
};

/** toca uma receita agora (ou daqui a 'atraso' s), na posição p (para a distância) */
export function tocar(nome, p = null, atraso = 0, ganho = 1) {
  const fn = RECEITAS[nome]; if (!fn) return false;
  const a = ctx(); if (!a) return false;
  try { fn(a, saida(a, p, ganho), a.currentTime + 0.01 + atraso); return true; } catch { return false; }
}
export const SONS = Object.keys(RECEITAS);
