// Cinemáticas de assinatura: vídeo curto em tela cheia antes da magia (estilo limit break de JRPG).
// Só vídeos APROVADOS pelo Caio entram em public/assets/cinematicas/ e em cinematicas.json.
// O servidor decide se uma conjuração tem vídeo (magia_fx.cine); esta tela só toca, e a magia começa depois.
// - Só visual: se o vídeo não carregar a tempo, ou a tela pular, a magia segue sem ele.
// - Pré-carrega só os vídeos dos heróis que estão na mesa.
// - Sem som (o jogo toca o som da magia depois): 'muted' + 'playsinline' deixam tocar sozinho no iPhone e no Android.
// - Cada jogador pode pular (botão) ou desligar (localStorage vtt.cine = '0'); redução de movimento desliga.
// - Versões (campo 'arquivos'): 'em_pe' (9:16, nativa) para tela em pé, 'deitado' (16:9) para tela deitada,
//   e as mesmas com 'voando_' quando quem conjura está voando (Revelação Celestial). Falta uma, usa a mais próxima;
//   o vídeo aparece inteiro (com faixas quando a tela não tem o mesmo formato).
const BASE = '/assets/cinematicas/';

export class Cinematica {
  constructor({ herois = () => [] } = {}) {
    this.herois = herois; this.ligado = true; this.lista = {}; this.videos = new Map(); this.tocando = false;
    this.pronto = fetch(BASE + 'cinematicas.json').then((r) => (r.ok ? r.json() : { videos: {} })).then((j) => { this.lista = j.videos || {}; this.preparar(); }).catch(() => { this.lista = {}; });
  }
  desligadoAqui() {
    try { if (localStorage.getItem('vtt.cine') === '0') return true; if (matchMedia('(prefers-reduced-motion: reduce)').matches) return true; } catch { /* sem armazenamento */ }
    return false;
  }
  emPe() { return innerHeight > innerWidth; }
  /** o arquivo para esta tela: em pé ou deitada, voando ou não */
  arquivo(v, voando) {
    const a = v.arquivos || { deitado: v.arquivo }, o = this.emPe() ? ['em_pe', 'deitado'] : ['deitado', 'em_pe'];
    const ordem = voando ? [...o.map((x) => 'voando_' + x), ...o] : o;
    for (const k of ordem) if (a[k]) return a[k];
    return null;
  }
  /** pré-carrega os vídeos dos heróis na mesa (chame de novo quando alguém entrar); só a versão desta tela */
  preparar() {
    let hs = []; try { hs = this.herois().filter(Boolean); } catch { /* */ }
    for (const [k, v] of Object.entries(this.lista)) {
      const heroi = k.split(':')[0];
      if (!hs.includes(heroi)) continue;
      for (const voando of (v.arquivos && (v.arquivos.voando_em_pe || v.arquivos.voando_deitado) ? [false, true] : [false])) {
        const f = this.arquivo(v, voando); if (!f || this.videos.has(f)) continue;
        const el = document.createElement('video');
        el.muted = true; el.defaultMuted = true; el.playsInline = true; el.setAttribute('playsinline', ''); el.setAttribute('webkit-playsinline', '');
        el.preload = 'auto'; el.src = BASE + f; el.load();
        this.videos.set(f, el);
      }
    }
  }
  /** toca o vídeo da conjuração; resolve quando acabar (no clarão), for pulado ou não puder tocar */
  tocar(cine, { voando = false } = {}) {
    this.preparar();
    const v = cine && Object.values(this.lista).find((x) => x.id === cine.id), f = v && this.arquivo(v, voando);
    const el = f && this.videos.get(f);
    if (!el || !this.ligado || this.desligadoAqui() || this.tocando) return Promise.resolve(false);
    return new Promise((fim) => {
      let acabou = false;
      const cx = document.createElement('div'); cx.className = 'cine-tela';
      const flash = document.createElement('div'); flash.className = 'cine-flash';
      const pular = document.createElement('button'); pular.className = 'cine-pular'; pular.type = 'button'; pular.textContent = 'Pular ▸';
      cx.append(el, flash, pular); document.body.appendChild(cx);
      this.tocando = true; document.body.classList.add('cine-on');
      const sair = (ok) => {
        if (acabou) return; acabou = true;
        flash.classList.add('on');   // o clarão esconde o corte para o jogo
        fim(ok);
        setTimeout(() => { el.pause(); cx.classList.add('some'); document.body.classList.remove('cine-on'); this.tocando = false; }, 120);
        setTimeout(() => { cx.remove(); try { el.currentTime = 0; } catch { /* */ } }, 520);
      };
      pular.onclick = (ev) => { ev.stopPropagation(); sair(false); };
      el.onended = () => sair(true);
      el.onerror = () => sair(false);
      // não carregou a tempo: segue sem o vídeo
      const espera = setTimeout(() => { if (el.readyState < 3) sair(false); }, 700);
      try { el.currentTime = 0; } catch { /* */ }
      const p = el.play();
      if (p && p.catch) p.then(() => clearTimeout(espera)).catch(() => { clearTimeout(espera); sair(false); });
      // segurança: nunca prende a magia além da duração do vídeo
      setTimeout(() => sair(true), Math.round(((cine && cine.dur) || 8) * 1000) + 1500);
    });
  }
}
