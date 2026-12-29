// Teste do servidor: um jogador (Kaira) lança Bola de Fogo fora de combate (aoe com conj) e Curar Ferimentos (magia sem área);
// confere que chega UMA magia_fx por conjuração, com origem, área, semente e instante. node ferramentas/prova/ws_magia.mjs
import WebSocket from 'ws';
const U = `ws://localhost:${process.env.PORT || 3111}`;
const conecta = (hello) => new Promise((ok) => { const ws = new WebSocket(U); const msgs = []; ws.on('message', (d) => msgs.push(JSON.parse(d))); ws.on('open', () => { ws.send(JSON.stringify({ t: 'hello', ...hello })); setTimeout(() => ok({ ws, msgs }), 500); }); });
const k = await conecta({ role: 'player', name: 'Kaira', hero: 'Kaira', token: 'teste-kaira-1' });
const g = await conecta({ role: 'player', name: 'Guy', hero: 'Guy', token: 'teste-guy-1' });
const init = k.msgs.find((m) => m.t === 'init'); const me = init.me;
k.ws.send(JSON.stringify({ t: 'aoe', area: { forma: 'esfera', tam: 6, alcance: 45, ox: me.x, oz: me.z, cx: me.x + 10, cz: me.z, y: 0, cor: 0xff8a3a, dono: 'p' + me.id }, conj: 'abc12345', en: 'Fireball', circ: 3 }));
g.ws.send(JSON.stringify({ t: 'magia', alvo: 'p' + me.id, conj: 'cura0001', en: 'Cure Wounds', circ: 1 }));
g.ws.send(JSON.stringify({ t: 'magia', conj: 'falsa001', en: 'Fireball', circ: 3 }));   // o Guy tem Bola de Fogo (domínio)?
k.ws.send(JSON.stringify({ t: 'magia', conj: 'falsa002', en: 'Cure Wounds' }));          // a Kaira não tem Curar Ferimentos: recusa
await new Promise((r) => setTimeout(r, 500));
const fx = g.msgs.filter((m) => m.t === 'magia_fx');
console.log(JSON.stringify(fx.map((m) => ({ id: m.id, por: m.por.hero, en: m.en, circ: m.circ, alvos: m.alvos.length, area: m.area && m.area.forma, seed: typeof m.seed, t0: typeof m.t0 }))));
const ok = fx.length === 3 && fx.some((m) => m.en === 'Fireball' && m.por.hero === 'Kaira' && m.area) && fx.some((m) => m.en === 'Cure Wounds' && m.alvos.length === 1) && !fx.some((m) => m.por.hero === 'Kaira' && m.en === 'Cure Wounds');
console.log(ok ? 'ok' : 'FALHOU'); process.exit(ok ? 0 : 1);
