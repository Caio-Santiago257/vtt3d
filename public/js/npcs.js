// NPCs de um mapa pronto: pessoas que vivem no lugar (não são inimigos nem peças do mestre).
// Cada um repete uma rotina (npcs.json, gerada por fontes/mapas/<mapa>_npcs.py): anda por rotas e para um tempo
// fazendo alguma coisa (ler, olhar, conversar, mexer o caldeirão...).
// A posição sai só do relógio do servidor: todas as telas veem cada NPC no mesmo lugar, sem mensagens pela rede.
import * as THREE from 'three';

const TURN = 5;        // velocidade de giro (rad/s, suavizado)
const LONGE = 80;      // além disso a animação para de ser atualizada (o NPC continua andando)

// em que ponto da rotina o NPC está no instante T (segundos)
export function estadoNPC(n, T) {
  const t = (((T + (n.fase || 0)) % n.ciclo) + n.ciclo) % n.ciclo;
  let p = n.passos[n.passos.length - 1];
  for (const q of n.passos) if (t >= q.t && t < q.t + q.d) { p = q; break; }
  if (p.tipo === 'ir') {
    const k = Math.min(1, Math.max(0, (t - p.t) / (p.d || 1)));
    const dx = p.x2 - p.x, dz = p.z2 - p.z;
    const fy = p.y === undefined ? undefined : p.y + ((p.y2 === undefined ? p.y : p.y2) - p.y) * k;   // piso (navio: sobe e desce escadas)
    return { x: p.x + dx * k, z: p.z + dz * k, fy, ry: Math.atan2(dx, dz), anim: n.andar || 'walk', vel: Math.hypot(dx, dz) / (p.d || 1), anda: true };
  }
  const o = p.olhar;
  return { x: p.x, z: p.z, fy: p.y, ry: o ? Math.atan2(o[0] - p.x, o[1] - p.z) : null, anim: p.anim || n.parado || 'idle', vel: 0, anda: false };
}

// spec: conteúdo do npcs.json; world: o mapa (groundAt); makeCharacter/makeLabel/registerChar vêm do common.js
export async function makeNPCs(spec, world, { makeCharacter, makeLabel, registerChar, M, rotulos = false }) {
  const group = new THREE.Group(); group.name = 'npcs';
  const list = [];
  await Promise.all((spec.npcs || []).map(async (n) => {
    const id = 'npc_' + n.id;
    registerChar({ id, nome: n.nome, url: n.url, scale: M });
    let c;
    try { c = await makeCharacter(id); } catch (e) { console.warn('NPC sem modelo:', n.id, e); return; }
    const root = new THREE.Group(); root.name = id; root.add(c.obj);
    root.userData.npc = n;
    if (rotulos) {   // na tela do mestre: nome e função em cima da cabeça
      const lb = makeLabel(`${n.nome} · ${n.titulo}`, '#ffe6a8'); lb.position.y = 3.4; lb.scale.set(4.2, 1.05, 1); root.add(lb);
    }
    group.add(root);
    list.push({ n, c, root, x: 0, z: 0, ry: 0, init: false, anim: '' });
  }));
  const tmp = new THREE.Vector3();
  return {
    group, list,
    update(dt, T, cam) {
      for (const it of list) {
        const e = estadoNPC(it.n, T);
        it.x = e.x; it.z = e.z;
        const y = world.groundAt ? world.groundAt(e.x, e.z, e.fy) : 0;
        it.root.position.set(e.x, y, e.z); it.fy = y;
        if (e.ry !== null) {
          if (!it.init) it.ry = e.ry;
          let d = e.ry - it.ry; d = Math.atan2(Math.sin(d), Math.cos(d));
          it.ry += d * Math.min(1, dt * TURN);
        }
        it.init = true;
        it.root.rotation.y = it.ry;
        if (it.anim !== e.anim) { it.c.play(e.anim); it.anim = e.anim; }
        it.c.mixer.timeScale = e.anda ? Math.max(0.5, Math.min(1.8, e.vel / (it.n.vel_anim || 1.4))) : 1;
        const perto = !cam || tmp.set(e.x, y, e.z).distanceTo(cam) < LONGE;
        if (perto) it.c.mixer.update(dt);
      }
    },
  };
}
