// Envia mensagens como mestre: node ferramentas/prova/gm.mjs '{"t":"..."}' ... (PORT, padrão 3111)
import WebSocket from 'ws';
const ws = new WebSocket(`ws://localhost:${process.env.PORT || 3111}`);
await new Promise((r) => ws.on('open', r)); ws.send(JSON.stringify({ t: 'hello', role: 'gm' }));
await new Promise((r) => setTimeout(r, 300));
for (const s of process.argv.slice(2)) { ws.send(s); await new Promise((r) => setTimeout(r, 200)); }
await new Promise((r) => setTimeout(r, 300)); process.exit(0);
