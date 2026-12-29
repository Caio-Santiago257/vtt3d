// Qualidade gráfica: 'alta', 'media' ou 'leve'. Automática por padrão (pelo aparelho e, depois, pelo FPS medido);
// manual em localStorage 'vtt.qualidade'. Hoje decide o tamanho das magias (partículas, Effekseer, versão leve);
// os mapas (fase 3) vão usar a mesma escolha.
const CHAVE = 'vtt.qualidade';
let auto = null, ouvintes = [];

function doAparelho() {
  const tela = Math.min(screen.width, screen.height) * (devicePixelRatio || 1);
  const toque = matchMedia('(pointer: coarse)').matches;
  const nucleos = navigator.hardwareConcurrency || 4, mem = navigator.deviceMemory || 4;
  if (toque && (nucleos <= 4 || mem <= 3)) return 'leve';
  if (toque) return 'media';
  return 'alta';
}
export function escolhaManual() { try { const v = localStorage.getItem(CHAVE); return ['alta', 'media', 'leve'].includes(v) ? v : ''; } catch { return ''; } }
export function qualidade() { const m = escolhaManual(); if (m) return m; if (!auto) auto = doAparelho(); return auto; }
export function setQualidade(v) { try { if (v) localStorage.setItem(CHAVE, v); else localStorage.removeItem(CHAVE); } catch { /* */ } ouvintes.forEach((f) => f(qualidade())); }
export function aoMudar(f) { ouvintes.push(f); }

// medidor de FPS: média dos últimos ~2 s e o pior quadro; com a escolha automática, desce um nível se ficar baixo
export class MedidorFPS {
  constructor() { this.q = []; this.pior = 0; this.baixo = 0; }
  quadro(dt) {
    this.q.push(dt); if (this.q.length > 120) this.q.shift();
    this.pior = Math.max(this.pior * 0.995, dt);
    if (!escolhaManual() && this.q.length >= 120) {
      const fps = this.fps();
      this.baixo = fps < 28 ? this.baixo + dt : 0;
      if (this.baixo > 4 && auto !== 'leve') { auto = auto === 'alta' ? 'media' : 'leve'; this.baixo = 0; ouvintes.forEach((f) => f(qualidade())); }
    }
  }
  fps() { const s = this.q.reduce((a, b) => a + b, 0); return s > 0 ? this.q.length / s : 0; }
}
