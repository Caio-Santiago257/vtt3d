// Pontos de vida do navio (v46): avisos na tela de todos e o cartão do mestre para lançar o dano.
// Os jogadores nunca veem o total nem o máximo: só quanto o navio perdeu e, ao passar de um nível de avaria, um aviso.

export const NIVEIS_NAVIO = [
  '',
  'O casco range: o navio está avariado.',
  'Água entrando no porão: o navio está muito avariado!',
  'NÍVEL CRÍTICO: o navio pode afundar!',
  'O NAVIO ESTÁ AFUNDANDO!',
];

let fila = Promise.resolve();
function faixa(titulo, sub, nivel) {
  fila = fila.then(() => new Promise((ok) => {
    const d = document.createElement('div');
    d.className = 'navio-aviso n' + (nivel || 0);
    const b = document.createElement('b'); b.textContent = titulo; d.appendChild(b);
    if (sub) { const s = document.createElement('small'); s.textContent = sub; d.appendChild(s); }
    document.body.appendChild(d);
    requestAnimationFrame(() => d.classList.add('on'));
    if (nivel >= 3 && navigator.vibrate) try { navigator.vibrate([120, 60, 120]); } catch { /* sem vibração */ }
    const tempo = sub ? 4200 : 2800;
    setTimeout(() => { d.classList.remove('on'); setTimeout(() => { d.remove(); ok(); }, 450); }, tempo);
  }));
}

/** mensagem do servidor: navio_dano { dano, nivel, novoNivel, por } ou navio_reparo { cura, nivel, total } */
export function avisoNavio(m) {
  if (m.t === 'navio_dano') {
    const sub = m.novoNivel ? NIVEIS_NAVIO[m.nivel] : m.nivel >= 3 ? NIVEIS_NAVIO[m.nivel] : '';
    faixa(`⚓ O NAVIO SOFREU ${m.dano} DE DANO`, sub, m.nivel);
  } else if (m.t === 'navio_reparo') {
    faixa(m.total ? '⚓ O navio foi reparado' : `⚓ O navio foi consertado (+${m.cura})`, '', 0);
  }
}

/** cartão do mestre: quanto de dano o navio sofreu. onOk(dano) */
export function cartaoDanoNavio({ titulo, onOk }) {
  document.querySelector('.navio-cartao')?.remove();
  const c = document.createElement('div'); c.className = 'navio-cartao';
  c.innerHTML = '<b></b><label>Dano no navio <input type="number" min="0" max="300" step="1" inputmode="numeric"></label><div class="bts"><button class="ok">APLICAR</button><button class="nao">ERROU / NADA</button></div>';
  c.querySelector('b').textContent = titulo;
  const inp = c.querySelector('input');
  const fecha = () => c.remove();
  const aplica = () => { const v = Math.round(Number(inp.value) || 0); fecha(); if (v) onOk(v); };
  c.querySelector('.ok').onclick = aplica;
  c.querySelector('.nao').onclick = fecha;
  inp.addEventListener('keydown', (e) => { e.stopPropagation(); if (e.key === 'Enter') aplica(); if (e.key === 'Escape') fecha(); });
  document.body.appendChild(c);
  setTimeout(() => inp.focus(), 50);
  return c;
}
