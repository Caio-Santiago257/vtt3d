"""Teste no jogo de verdade (1.3): o herói anda para a frente e o teste lê qual clipe toca e com que ritmo, e se a
tela teve erro. Uso: python3 ferramentas/prova/passo_jogo.py HEROI [MAPA]"""
import asyncio, json, os, subprocess, sys
from playwright.async_api import async_playwright
U = f"http://localhost:{os.environ.get('PORT','3111')}"; H = sys.argv[1]; MAPA = sys.argv[2] if len(sys.argv) > 2 else 'poco'
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox']
GM = os.path.join(os.path.dirname(__file__), 'gm.mjs')
async def main():
    subprocess.run(['curl', '-s', '-X', 'POST', f'{U}/api/pronto?id={MAPA}'], capture_output=True)
    subprocess.run(['node', GM, json.dumps({'t': 'mesa', 'modo': 'cena'}), json.dumps({'t': 'hora', 'hora': 'manha'})])
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=ARGS)
        pg = await b.new_page(viewport={'width': 640, 'height': 360}); pg.set_default_timeout(300000); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:300])); pg.on('console', lambda m: errs.append(m.text[:300]) if m.type == 'error' else None)
        await pg.goto(U + '/'); await pg.wait_for_timeout(600)
        await pg.fill('#nome', H); await pg.click(f'button[data-id="{H}"]'); await pg.click('#entrar')
        for _ in range(800):
            if await pg.evaluate("!!(window.__session&&__session.world&&window.__dbg&&__dbg.char()&&!document.querySelector('.cg-tela.cg-visivel'))"): break
            await pg.wait_for_timeout(250)
        await pg.wait_for_timeout(1500)
        await pg.evaluate("document.getElementById('vista') && document.getElementById('vista').click()")
        x0 = json.loads(await pg.evaluate('JSON.stringify([__dbg.pos.x, __dbg.pos.z, performance.now()])'))
        await pg.keyboard.down('w'); await pg.wait_for_timeout(2500)
        leit = await pg.evaluate("""(() => { const c = __dbg.char(); const a = c.mixer._actions.filter(a => a.isRunning() && a.getEffectiveWeight() > 0.5).map(a => [a.getClip().name, +a.timeScale.toFixed(2)]);
            return JSON.stringify({ativos: a, pos: [__dbg.pos.x, __dbg.pos.z, performance.now()]}); })()""")
        await pg.screenshot(path=f'/tmp/passo_{H}.jpg', type='jpeg', quality=80)
        await pg.keyboard.up('w'); await pg.wait_for_timeout(600)
        await b.close()
    L = json.loads(leit); dx = ((L['pos'][0] - x0[0]) ** 2 + (L['pos'][1] - x0[1]) ** 2) ** 0.5; dt = (L['pos'][2] - x0[2]) / 1000
    print(H, 'clipes tocando', L['ativos'], 'velocidade média %.2f u/s' % (dx / dt), 'erros', errs[:5])
asyncio.run(main())
