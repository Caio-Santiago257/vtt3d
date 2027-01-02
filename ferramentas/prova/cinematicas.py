"""Teste das cinemáticas de assinatura em várias telas: mestre (deitado) + Kaira e Guy (celular em pé).
Fora de combate: Curar Ferimentos (não pode ter vídeo), Bola de Fogo, Revelação Celestial e Raio Guia.
Em combate: Curar Ferimentos (vídeo na 1ª vez, sem vídeo na 2ª). Grava, em cada tela, quando o vídeo começou e acabou,
qual arquivo tocou, quando a magia começou (fase 'preparar') e se a câmera da magia entrou depois.
Uso: PORT=3111 python3 ferramentas/prova/cinematicas.py [mapa] [saida]"""
import asyncio, json, os, subprocess, sys, time
from playwright.async_api import async_playwright
U = f"http://localhost:{os.environ.get('PORT','3111')}"
MAPA = sys.argv[1] if len(sys.argv) > 1 else 'poco-da-lua'; OUT = sys.argv[2] if len(sys.argv) > 2 else '/tmp/cine'
os.makedirs(OUT, exist_ok=True)
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--autoplay-policy=no-user-gesture-required']
GM = os.path.join(os.path.dirname(__file__), 'gm.mjs')
def gm(*m): subprocess.run(['node', GM, *[json.dumps(x) for x in m]], check=False)

# em cada tela: registra os vídeos (início, fim, arquivo) e a câmera da magia
GANCHO = """(() => {
  const c = window.__cine; window.__reg = { cine: [], cam: [] };
  const tocar = c.tocar.bind(c);
  c.tocar = (cine, o) => { const v = cine && Object.values(c.lista).find((x) => x.id === cine.id), f = v && c.arquivo(v, o && o.voando);
    const r = { id: cine && cine.id, f, ini: Date.now(), fim: 0, ok: null }; __reg.cine.push(r);
    return tocar(cine, o).then((ok) => { r.fim = Date.now(); r.ok = ok; return ok; }); };
  setInterval(() => { const m = window.__camMag; if (m && m.w > 0.05) __reg.cam.push([Date.now(), m.id]); }, 100);
})()"""

async def jogador(b, heroi, tk):
    ctx = await b.new_context(viewport={'width': 360, 'height': 640}, is_mobile=True, has_touch=True); pg = await ctx.new_page(); pg.set_default_timeout(240000); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:200])); pg.on('console', lambda m: errs.append(m.text[:200]) if m.type == 'error' else None)
    await pg.add_init_script(f"localStorage.setItem('vtt.token','{tk}')")
    await pg.goto(U + '/'); await pg.wait_for_timeout(600)
    await pg.fill('#nome', heroi); await pg.click(f'button[data-id="{heroi}"]'); await pg.click('#entrar')
    for _ in range(600):
        if await pg.evaluate("!!(window.__session&&__session.world&&__magias.cat&&Object.keys(__magias.cat).length&&window.__cine)"): break
        await pg.wait_for_timeout(250)
    print('entrou', heroi, flush=True)
    return pg, errs

async def esperar_videos(pgs, n, limite=40):
    t = time.time()
    while time.time() - t < limite:
        feitos = [await pg.evaluate("__reg.cine.filter(r=>r.fim).length") for pg in pgs]
        if all(x >= n for x in feitos): return True
        await asyncio.sleep(0.5)
    return False

async def main():
    post = lambda p: subprocess.run(['curl', '-s', '-X', 'POST', U + p], capture_output=True)
    post(f'/api/pronto?id={MAPA}'); gm({'t': 'mesa', 'modo': 'cena'}, {'t': 'c_end'})
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=ARGS)
        k, ek = await jogador(b, 'Kaira', 'cine-kaira'); gy, eg = await jogador(b, 'Guy', 'cine-guy')
        ctx = await b.new_context(viewport={'width': 640, 'height': 360}); m = await ctx.new_page(); m.set_default_timeout(240000); em = []
        m.on('pageerror', lambda e: em.append(str(e)[:200])); m.on('console', lambda x: em.append(x.text[:200]) if x.type == 'error' else None)
        await m.goto(U + '/mestre.html')
        for _ in range(600):
            if await m.evaluate("!!(window.__magias&&__magias.session&&__magias.session.world&&window.__cine)"): break
            await m.wait_for_timeout(250)
        print('telas abertas', flush=True)
        telas = (('kaira', k), ('guy', gy), ('mestre', m))
        for _, pg in telas: await pg.evaluate(GANCHO)
        await k.wait_for_timeout(9000)   # pré-carga dos vídeos (preparar a cada 8 s)
        pre = {n: await pg.evaluate("JSON.stringify([...__cine.videos].map(([f,v])=>[f,v.readyState]))") for n, pg in telas}
        kid = await k.evaluate('__session.myId'); gid = await gy.evaluate('__session.myId')
        kx, kz = json.loads(await k.evaluate('JSON.stringify([__dbg.pos.x, __dbg.pos.z])'))
        gm({'t': 'player_move', 'id': gid, 'x': kx + 1.2, 'z': kz + 0.6})
        await k.wait_for_timeout(1500)
        conj = lambda: 'cn' + format(int(time.time() * 1000), 'x')
        passos = []
        async def passo(nome, quem, js, espera_video):
            print('passo', nome, flush=True)
            antes = [await pg.evaluate("__reg.cine.length") for _, pg in telas]
            t = int(time.time() * 1000); await quem.evaluate(js)
            ok = await esperar_videos([pg for _, pg in telas], antes[0] + 1) if espera_video else None
            await k.wait_for_timeout(6000 if espera_video else 7000)
            passos.append({'passo': nome, 't': t, 'video_esperado': espera_video, 'terminou': ok})
            for n, pg in telas: await pg.screenshot(path=f'{OUT}/{nome}_{n}.jpg', type='jpeg', quality=70)
        # 1. fora de combate: Curar Ferimentos não tem vídeo
        await passo('cura_fora', gy, f"__session.send({{t:'magia', alvo:'p{kid}', conj:'{conj()}', en:'Cure Wounds', circ:1}})", False)
        # 2. Bola de Fogo (só a versão deitada foi aprovada: em pé aparece com faixas)
        ax, az = kx, kz - 12
        await passo('bola', k, f"__session.send({{t:'aoe', area:{{forma:'esfera', nome:'Bola de Fogo', tam:6, alcance:45, ox:{kx}, oz:{kz}, cx:{ax}, cz:{az}, y:__session.world.groundAt({ax},{az}), cor:0xff8a3a, dono:'p'+__session.myId}}, conj:'{conj()}', en:'Fireball', circ:3}})", True)
        # 3. Revelação Celestial (fluxo próprio)
        await passo('revelacao', k, "__session.send({t:'revelacao', on:true})", True)
        # 4. Raio Guia do Guy na direção da Kaira
        await passo('raio', gy, f"__session.send({{t:'magia', alvo:'p{kid}', conj:'{conj()}', en:'Guiding Bolt', circ:1}})", True)
        # 5. em combate (a Kaira na ordem; o Guy fora dela pode conjurar pela mensagem 'magia'): cura com vídeo, depois sem
        await k.evaluate("__session.send({t:'revelacao', on:false})")
        gm({'t': 'c_add', 'kind': 'player', 'ref': kid, 'init': 10}, {'t': 'c_start'})
        await k.wait_for_timeout(1500)
        await passo('cura_combate1', gy, f"__session.send({{t:'magia', alvo:'p{kid}', conj:'{conj()}', en:'Cure Wounds', circ:1}})", True)
        await passo('cura_combate2', gy, f"__session.send({{t:'magia', alvo:'p{kid}', conj:'{conj()}', en:'Cure Wounds', circ:1}})", False)
        gm({'t': 'c_end'})
        res = {'pre': pre, 'passos': passos, 'erros': {'kaira': ek, 'guy': eg, 'mestre': em}}
        for n, pg in telas:
            res[n] = json.loads(await pg.evaluate("JSON.stringify({cine: __reg.cine, cam: __reg.cam, ev: __magias.diag.eventos.map(e=>[e.fase, e.relogio, e.en||'']), pos: window.__dbg ? [__dbg.pos.x, __dbg.pos.z] : null})"))
        res['kaira_pos_antes'] = [kx, kz]
        await b.close()
    json.dump(res, open(f'{OUT}/res.json', 'w'), indent=1)
    print(json.dumps({'pre': pre, 'passos': passos, 'erros': res['erros']}, indent=1)[:3000])

asyncio.run(main())
