"""Teste com várias telas: mestre + Kaira + Guy abertos juntos. A Kaira lança uma magia (padrão: Bola de Fogo) e as três
telas gravam quando cada fase aconteceu (relógio de parede) e uma folha de quadros. Confere mesma origem/destino e
atraso entre telas <= 150 ms. Uso: python3 ferramentas/prova/telas.py [en] [mapa] [hora] [saida]"""
import asyncio, json, os, subprocess, sys
from playwright.async_api import async_playwright
U = f"http://localhost:{os.environ.get('PORT','3111')}"
EN = sys.argv[1] if len(sys.argv) > 1 else 'Fireball'; MAPA = sys.argv[2] if len(sys.argv) > 2 else 'poco-da-lua'
HORA = sys.argv[3] if len(sys.argv) > 3 else 'noite'; OUT = sys.argv[4] if len(sys.argv) > 4 else '/tmp/telas'
os.makedirs(OUT, exist_ok=True)
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox']
GM = os.path.join(os.path.dirname(__file__), 'gm.mjs')
def gm(*m): subprocess.run(['node', GM, *[json.dumps(x) for x in m]], check=False)

async def jogador(b, heroi, tk):
    ctx = await b.new_context(viewport={'width': 640, 'height': 360}); pg = await ctx.new_page(); pg.set_default_timeout(240000); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:200])); pg.on('console', lambda m: errs.append(m.text[:200]) if m.type == 'error' else None)
    await pg.add_init_script(f"localStorage.setItem('vtt.token','{tk}')")
    await pg.goto(U + '/'); await pg.wait_for_timeout(600)
    await pg.fill('#nome', heroi); await pg.click(f'button[data-id="{heroi}"]'); await pg.click('#entrar')
    for _ in range(600):
        if await pg.evaluate("!!(window.__session&&__session.world&&__magias.cat&&Object.keys(__magias.cat).length)"): break
        await pg.wait_for_timeout(250)
    return pg, errs

async def main():
    post = lambda p: subprocess.run(['curl', '-s', '-X', 'POST', U + p], capture_output=True)
    post(f'/api/pronto?id={MAPA}'); gm({'t': 'mesa', 'modo': 'cena'}, {'t': 'hora', 'hora': HORA})
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=ARGS)
        k, ek = await jogador(b, 'Kaira', 'telas-kaira'); gy, eg = await jogador(b, 'Guy', 'telas-guy')
        ctx = await b.new_context(viewport={'width': 640, 'height': 360}); m = await ctx.new_page(); m.set_default_timeout(240000); em = []
        m.on('pageerror', lambda e: em.append(str(e)[:200]))
        await m.goto(U + '/mestre.html')
        for _ in range(600):
            if await m.evaluate("!!(window.__magias&&__magias.session&&__magias.session.world)"): break
            await m.wait_for_timeout(250)
        await k.wait_for_timeout(3000)
        # Guy fica ao lado; a Kaira olha para ele e lança no ponto 10 m à frente
        kid = await k.evaluate('__session.myId'); gid = await gy.evaluate('__session.myId')
        kp = await k.evaluate('JSON.stringify([__dbg.pos.x, __dbg.pos.z])'); kx, kz = json.loads(kp)
        gm({'t': 'player_move', 'id': gid, 'x': kx + 3, 'z': kz + 3})
        await k.evaluate("document.getElementById('vista').click(); __dbg.setYaw(0); __dbg.setPitch(-0.25)")
        await gy.evaluate("document.getElementById('vista').click(); __dbg.setYaw(0.6); __dbg.setPitch(-0.2)")
        await k.wait_for_timeout(1500)
        alvo = {'x': kx, 'z': kz - 12}
        envio = {'Fireball': f"__session.send({{t:'aoe', area:{{forma:'esfera', nome:'Bola de Fogo', tam:6, alcance:45, ox:{kx}, oz:{kz}, cx:{alvo['x']}, cz:{alvo['z']}, y:__session.world.groundAt({alvo['x']},{alvo['z']}), cor:0xff8a3a, dono:'p'+__session.myId}}, conj:'tl'+Date.now().toString(36), en:'Fireball', circ:3}})",
                 'Cure Wounds': f"__session.send({{t:'magia', alvo:'p{kid}', conj:'tl'+Date.now().toString(36), en:'Cure Wounds', circ:1}})",
                 'Rage': "__session.send({t:'magia', conj:'tl'+Date.now().toString(36), en:'Rage', circ:0})"}[EN]
        quem = gy if EN == 'Cure Wounds' else k
        if EN == 'Rage': quem = None
        if quem: await quem.evaluate(envio)
        tiles = []
        for i, ms in enumerate([150, 350, 300, 350, 500, 900]):
            await k.wait_for_timeout(ms)
            for nome, pg in (('kaira', k), ('guy', gy), ('mestre', m)):
                f = f'{OUT}/{EN}_{i}_{nome}.jpg'; await pg.screenshot(path=f, type='jpeg', quality=78); tiles.append(f)
        res = {}
        for nome, pg in (('kaira', k), ('guy', gy), ('mestre', m)):
            res[nome] = await pg.evaluate("JSON.stringify({ev: __magias.diag.eventos.map(e=>[e.fase, e.relogio]), ult: __magias.diag.ultima && {o: __magias.diag.ultima.origem, a: __magias.diag.ultima.area && [__magias.diag.ultima.area.cx, __magias.diag.ultima.area.cz], alvos: __magias.diag.ultima.alvos}})")
        await b.close()
    R = {k2: json.loads(v) for k2, v in res.items()}
    fases = {}
    for nome, r in R.items():
        for f, t in r['ev']: fases.setdefault(f, {})[nome] = t
    print('erros', ek[:3], eg[:3], em[:3])
    for f, d in fases.items(): print(f, 'diferença entre telas (ms):', max(d.values()) - min(d.values()), d.keys())
    print('mesma origem/destino:', len({json.dumps(r['ult'], sort_keys=True) for r in R.values()}) == 1)
    # folha: linhas = quadros, colunas = telas
    from PIL import Image
    W = Image.new('RGB', (3 * 400, 6 * 225))
    for i, f in enumerate(tiles): im = Image.open(f).resize((400, 225)); W.paste(im, ((i % 3) * 400, (i // 3) * 225))
    W.save(f'{OUT}/folha_{EN}.jpg', quality=82); print('folha', f'{OUT}/folha_{EN}.jpg')
asyncio.run(main())
