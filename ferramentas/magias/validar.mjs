// Validador do catálogo das magias (roda em segundos):  node ferramentas/magias/validar.mjs [--estrito]
// Falha se: faltar alguma das magias da Kaira e do Guy; um gesto, efeito, som ou arquivo do Effekseer citado não
// existir; ou duas magias do mesmo personagem tiverem a mesma combinação de gesto, efeito, cor e ritmo.
// Sem --estrito, as entradas marcadas "fase" (ainda na reserva) são contadas mas não reprovam; com --estrito, reprovam.
import fs from 'fs'; import path from 'path'; import url from 'url';
const ROOT = path.resolve(path.dirname(url.fileURLToPath(import.meta.url)), '..', '..');
const L = (p) => fs.readFileSync(path.join(ROOT, p), 'utf8');
const estrito = process.argv.includes('--estrito');
const erros = [], avisos = [];
const cat = JSON.parse(L('public/assets/magias/catalogo.json'));
const gestos = JSON.parse(L('public/assets/magias/gestos.json'));
// o visual do Effekseer (pacote do Caio) entra por cima, como no jogo (Magias.carregar)
const visual = JSON.parse(L('public/assets/magias/catalogo-efk.json'));
for (const [en, v] of Object.entries(visual)) { if (!cat[en]) erros.push(`catalogo-efk: ${en} não está no catálogo`); else cat[en] = { ...cat[en], ...v }; }
const efkArq = (f) => path.join(ROOT, 'public/assets/magias/efk/vtt', f + '.efk');
// grimórios
const area = L('public/js/area.js'), i = area.indexOf('GRIMORIO_FEITICEIRO = ['), j = area.indexOf('\n];', i);
const kaira = new Set([...area.slice(i, j).matchAll(/F\(\d+, '[^']*', (?:'([^']*)'|"([^"]*)")/g)].map((x) => x[1] || x[2]));
const guy = new Set(JSON.parse(L('public/js/dnd-dados.js').match(/MAGIAS_CLERIGO = (\[.*?\]);\n/s)[1]).map((x) => x.en));
const todas = new Set([...kaira, ...guy]);
for (const en of todas) if (!cat[en]) erros.push(`falta no catálogo: ${en}`);
if (!cat.Rage) erros.push('falta no catálogo: Rage (Fúria do Ghult\'ok)');
// recursos que existem
const efeitos = new Set([...L('public/js/magias/efeitos.js').matchAll(/^EFEITOS\.(\w+) =/gm)].map((x) => x[1]));
for (const n of ['efk_carga', 'efk_projetil', 'efk_impacto', 'efk_permanece']) efeitos.add(n);   // efk-receitas.js
const sons = new Set([...L('public/js/magias/som.js').matchAll(/^  (\w+): \(a, o, t\)/gm)].map((x) => x[1]));
function clipesGLB(arq) {
  const f = path.join(ROOT, 'public', arq); if (!fs.existsSync(f)) return null;
  const b = fs.readFileSync(f), n = b.readUInt32LE(12), j = JSON.parse(b.slice(20, 20 + n).toString());
  return new Set((j.animations || []).map((a) => a.name));
}
const clipes = {}; for (const [h, g] of Object.entries(gestos)) if (!h.startsWith('_')) clipes[h] = clipesGLB(g.arquivo);
// cada entrada
const assin = {};
for (const [en, e] of Object.entries(cat)) {
  if (en.startsWith('__')) continue;
  const pend = !!e.fase;
  const falha = (msg) => (pend && !estrito ? avisos : erros).push(`${en}: ${msg}`);
  for (const k of ['carga', 'projetil', 'fio', 'impacto', 'permanece']) if (e[k] && !efeitos.has(e[k].efeito)) falha(`efeito "${e[k].efeito}" (${k}) não existe`);
  if (e.leve && e.leve.impacto && !efeitos.has(e.leve.impacto)) falha(`efeito leve "${e.leve.impacto}" não existe`);
  for (const k of ['carga', 'lanca', 'impacto']) if (e.som && e.som[k] && !sons.has(e.som[k])) falha(`som "${e.som[k]}" não existe`);
  for (const [k, x] of [...['carga', 'projetil', 'impacto', 'permanece'].map((k) => [k, e[k]]), ...Object.entries(e.porHeroi || {}).flatMap(([h, v]) => Object.entries(v).map(([k, x]) => [h + '.' + k, x]))]) { if (!x || !String(x.efeito).startsWith('efk_')) continue;
    if (x.reserva && !efeitos.has(x.reserva)) falha(`reserva "${x.reserva}" (${k}) não existe`);
    if (!(x.lista || []).length) falha(`${k}: lista do Effekseer vazia`);
    for (const i of x.lista || []) for (const f of [i.f, i.fLeve].filter(Boolean)) if (!fs.existsSync(efkArq(f))) falha(`arquivo do Effekseer ${f}.efk não existe`);
    for (const n of x.junto || []) if (!efeitos.has(n)) falha(`junto "${n}" (${k}) não existe`);
  }
  for (const u of e.efk || []) if (!fs.existsSync(path.join(ROOT, 'public', u))) falha(`arquivo do Effekseer ${u} não existe`);
  for (const [h, clip] of Object.entries(e.gesto || {})) {
    const meta = gestos[h] && gestos[h].clipes[clip];
    if (!meta) { falha(`gesto ${h}/${clip} não está em gestos.json`); continue; }
    if (!clipes[h] || !clipes[h].has(clip)) falha(`gesto ${h}/${clip} não está em ${gestos[h].arquivo}`);
    if (!(meta.soltar > 0 && meta.dur > 0 && meta.soltar / meta.dur >= 0.3 && meta.soltar / meta.dur <= 0.75)) falha(`gesto ${h}/${clip}: soltura ${meta.soltar}/${meta.dur} fora de 30–75%`);
  }
  if (pend && !estrito) continue;
  for (const h of e.de || []) {
    const fam = (e.familia && e.familia[h]) || '';
    const sig = [(e.gesto || {})[h] || fam, ['carga', 'projetil', 'impacto', 'permanece'].map((k) => e[k] && (e[k].efeito + (e[k].lista ? ':' + e[k].lista.map((i) => i.f).join(',') : ''))).join('+'), e.luz, (e.gesto || {})[h] ? (gestos[h].clipes[(e.gesto || {})[h]] || {}).dur : e.ritmo].join('|');
    const k = h + '#' + sig; if (assin[k]) erros.push(`${en} e ${assin[k]} (${h}) são iguais: ${sig}`); else assin[k] = en;
  }
}
const pend = Object.entries(cat).filter(([en, e]) => !en.startsWith('__') && e.fase).length;
console.log(`magias: ${todas.size} (+ Fúria) · no catálogo: ${Object.keys(cat).length - 1} · ainda na reserva: ${pend}${estrito ? ' (estrito)' : ''}`);
if (avisos.length) console.log(`avisos (${avisos.length}, só das pendentes):\n  ` + avisos.slice(0, 8).join('\n  ') + (avisos.length > 8 ? '\n  …' : ''));
if (erros.length) { console.log(`REPROVADO (${erros.length}):\n  ` + erros.join('\n  ')); process.exit(1); }
console.log('ok');
