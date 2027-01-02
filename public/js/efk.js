// Effekseer dentro da cena three.js, como módulo ES (versão própria do spell-fx.js da skill effekseer-vfx).
// O motor (MIT) fica em /vendor/effekseer e só é baixado quando a primeira magia precisa dele (ou na tela de
// carregamento, por precarregar()). Os efeitos são os .efkefc de exemplo do Effekseer (CC-0), que o motor web
// lê direto, com as texturas ao lado: /assets/magias/efk/<pasta>/<arquivo>.efkefc.
//
// Cuidados (v. LEIAME, Magias):
//   - desenhar DEPOIS da passada final do horário (NightPass), que agora grava a profundidade da cena na tela:
//     assim paredes e personagens escondem o efeito, e a noite não apaga a luz da magia;
//   - restaurar o estado do renderer (resetState) depois de cada desenho;
//   - nenhuma luz é criada aqui (a luz das magias é uma só, reaproveitada, em magias-fx.js).
import * as THREE from 'three';

const BASE = '/vendor/effekseer/';
let carregando = null;

function script(src) {
  return new Promise((ok, no) => {
    if (window.effekseer) return ok();
    const s = document.createElement('script'); s.src = src; s.async = true;
    s.onload = () => ok(); s.onerror = () => no(new Error('não baixou ' + src));
    document.head.appendChild(s);
  });
}

// promessa com prazo: o motor do Effekseer, quando falha no wasm, às vezes nunca chama nem o ok nem o erro
// (QA 1: a tela ficava para sempre em "Preparando as magias…")
export function comPrazo(p, ms, nome) {
  return Promise.race([p, new Promise((_, no) => setTimeout(() => no(new Error('tempo esgotado: ' + nome)), ms))]);
}

export class Efk {
  /** baixa o script e prepara o wasm (sem tocar no WebGL): a primeira magia só cria o contexto */
  static async preparar() {
    const r = await comPrazo(fetch(BASE + 'effekseer.wasm', { method: 'HEAD' }), 6000, 'effekseer.wasm');
    if (!r.ok) throw new Error('effekseer.wasm: HTTP ' + r.status);
    await comPrazo(script(BASE + 'effekseer.min.js'), 10000, 'effekseer.min.js');
    if (!carregando) carregando = comPrazo(new Promise((ok, no) => window.effekseer.initRuntime(BASE + 'effekseer.wasm', ok, no)), 12000, 'initRuntime');
    await carregando;
  }
  /** cria (uma vez por renderer) o contexto do Effekseer. Devolve null se o motor não carregar: o jogo segue sem ele. */
  static async criar(renderer) {
    try {
      // o wasm é conferido antes: se faltar (404) ou o servidor recusar, nem chama o motor (que aborta com erro de página)
      const r = await comPrazo(fetch(BASE + 'effekseer.wasm', { method: 'HEAD' }), 6000, 'effekseer.wasm');
      if (!r.ok) throw new Error('effekseer.wasm: HTTP ' + r.status);
      await comPrazo(script(BASE + 'effekseer.min.js'), 10000, 'effekseer.min.js');
      if (!carregando) carregando = comPrazo(new Promise((ok, no) => window.effekseer.initRuntime(BASE + 'effekseer.wasm', ok, no)), 12000, 'initRuntime');
      await carregando;
      const e = new Efk();
      e.R = renderer; e.x = window.effekseer.createContext();
      e.x.init(renderer.getContext(), { instanceMaxCount: 2400, squareMaxCount: 6000 });
      e.x.setRestorationOfStatesFlag(false);
      e.ef = new Map(); e.vivos = new Set();
      renderer.resetState();   // o init mexe no estado do WebGL; o three.js precisa saber
      return e;
    } catch (err) { console.warn('[magias] Effekseer indisponível:', err.message); return null; }
  }
  /** carrega um .efkefc (url) uma vez; devolve true se deu certo */
  carregar(url) {
    if (this.ef.has(url)) return this.ef.get(url).pronto;
    const reg = { efeito: null };
    reg.pronto = new Promise((ok) => {
      const ef = this.x.loadEffect(url, 1, () => { reg.efeito = ef; ok(true); }, (m, p) => { console.warn('[magias] efeito', url, m, p); this.ef.delete(url); ok(false); });   // falhou: pode tentar de novo
      if (!ef) { this.ef.delete(url); ok(false); }
    });
    this.ef.set(url, reg);
    return reg.pronto;
  }
  /** solta o contexto e os efeitos (a rasterização volta à de antes; v. Magias.update) */
  liberar() {
    try { this.pararTudo(); for (const r of this.ef.values()) if (r.efeito) this.x.releaseEffect(r.efeito); window.effekseer.releaseContext(this.x); } catch (err) { console.warn('[magias] liberar Effekseer', err.message); }
    this.ef.clear(); this.R.resetState();
  }
  pronto(url) { const r = this.ef.get(url); return !!(r && r.efeito); }
  /** toca um efeito já carregado; o: { escala, velocidade, giro (rad em y), cor: [r,g,b,a] 0..255 } */
  tocar(url, p, o = {}) {
    const r = this.ef.get(url); if (!r || !r.efeito) return null;
    const h = this.x.play(r.efeito, p.x, p.y, p.z); if (!h) return null;
    const s = o.escala || 1; h.setScale(s, s, s);
    if (o.velocidade) h.setSpeed(o.velocidade);
    if (o.giro || o.inclina) h.setRotation(o.inclina || 0, o.giro || 0, 0);
    if (o.cor) h.setAllColor(o.cor[0], o.cor[1], o.cor[2], o.cor[3] ?? 255);
    this.vivos.add(h);
    return h;
  }
  parar(h) { if (h) { try { h.stop(); } catch { /* já acabou */ } this.vivos.delete(h); } }
  pararTudo() { for (const h of this.vivos) try { h.stop(); } catch { /* */ } this.vivos.clear(); }
  /** dt em segundos (o Effekseer conta em quadros de 60 por segundo) */
  update(dt) {
    this.x.update(Math.min(dt, 0.05) * 60);
    for (const h of this.vivos) if (!h.exists) this.vivos.delete(h);
  }
  desenhar(camera) {
    if (!this.vivos.size) return;
    this.x.setProjectionMatrix(camera.projectionMatrix.elements);
    this.x.setCameraMatrix(camera.matrixWorldInverse.elements);
    this.x.draw();
    this.R.resetState();
  }
}

/** posição de um vetor three como objeto simples */
export const P = (v) => ({ x: v.x, y: v.y, z: v.z });
export { THREE };
