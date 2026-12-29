"""Closes dos protagonistas na galeria: python3 ferramentas/prova/closes.py pasta  (cada close: id, alvo xyz, câmera xyz)"""
import asyncio, sys, os
from playwright.async_api import async_playwright
U = f"http://localhost:{os.environ.get('PORT','3111')}"; OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox']
CLOSES = [
 ('Kaira', 'rosto', (0, 2.25, 0), (0, 2.3, 1.1)), ('Kaira', 'pernas', (0, 0.9, 0), (0.4, 1.0, 2.2)), ('Kaira', 'saia_lado', (0, 1.2, 0), (2.2, 1.3, 0.3)),
 ('Kaira_Asas', 'rosto', (0, 2.25, 0), (0, 2.3, 1.4)), ('Kaira_Asas', 'corpo', (0, 1.5, 0), (0, 1.6, 4.2)), ('Guy', 'rosto', (0, 1.15, 0), (0, 1.2, 0.8)), ('Guy', 'mao', (0.35, 0.6, 0), (0.6, 0.7, 0.9)),
 ('Ghultok', 'rosto', (0, 2.45, 0), (0, 2.5, 1.2)), ('Ghultok', 'mao_esq', (0.62, 1.25, -0.15), (1.0, 1.45, 1.4)), ('Ghultok', 'mao_dir', (-0.62, 1.25, -0.15), (-1.0, 1.45, 1.4)),
 ('Ghultok', 'corpo', (0, 1.5, 0), (0, 1.7, 3.6)), ('Kaira', 'corpo', (0, 1.2, 0), (0, 1.35, 3.2)), ('Guy', 'corpo', (0, 0.7, 0), (0, 0.8, 2.0)),
]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=ARGS)
        pg = await (await b.new_context(viewport={'width': 900, 'height': 700})).new_page(); pg.set_default_timeout(240000)
        atual = None
        for hid, nome, alvo, cam in [c for c in CLOSES if not os.environ.get('SO') or c[0] in os.environ['SO'].split(',')]:
            if hid != atual:
                await pg.goto(f'{U}/galeria.html?a={hid}&luz=estudio')
                for _ in range(400):
                    if await pg.evaluate('!!window.__ready'): break
                    await pg.wait_for_timeout(250)
                atual = hid
            await pg.evaluate(f"__setAnim('{ 'fly_idle' if hid=='Kaira_Asas' else 'idle'}', 0.0); __cam.controls.target.set({alvo[0]},{alvo[1]},{alvo[2]}); __cam.cam.position.set({cam[0]},{cam[1]},{cam[2]}); __cam.controls.update()")
            await pg.evaluate("document.querySelector('#g-lista') && (document.querySelector('#g-lista').style.display='none')")
            await pg.wait_for_timeout(700)
            await pg.screenshot(path=f'{OUT}/close_{hid}_{nome}.jpg', type='jpeg', quality=85)
        await b.close()
asyncio.run(main())
