"""Folha de quadros das magias (galeria ▸ Magias): cada magia em preparação, soltura, viagem, impacto e fim, vista de
frente/lado/3ª pessoa. Uso: python3 ferramentas/prova/folha.py SAIDA.jpg 'Kaira:Fireball' 'Guy:Cure Wounds' ...
Opções por variável de ambiente: VISTAS=tras,lado  TEMPOS=0.2,0.6,1.0,1.4,2.0,3.0  NOITE=1  DIST=12  LARG=480"""
import asyncio, base64, io, json, os, sys
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw
U = f"http://localhost:{os.environ.get('PORT','3111')}"
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox']
OUT, ITENS = sys.argv[1], sys.argv[2:]
VISTAS = os.environ.get('VISTAS', 'tras,lado').split(','); TEMPOS = [float(x) for x in os.environ.get('TEMPOS', '0.2,0.6,1.0,1.4,2.0,3.0').split(',')]
LARG = int(os.environ.get('LARG', '480')); ALT = LARG * 9 // 16
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=ARGS)
        pg = await b.new_page(viewport={'width': LARG + 240, 'height': ALT}); pg.set_default_timeout(600000); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:300])); pg.on('console', lambda m: errs.append(m.text[:300]) if m.type == 'error' else None)
        await pg.goto(U + '/galeria.html?aba=magias')
        for _ in range(800):
            if await pg.evaluate('!!window.__ready'): break
            await pg.wait_for_timeout(250)
        linhas = []
        for it in ITENS:
            h, en = it.split(':', 1)
            r = await pg.evaluate(f"__folha({{ en: {json.dumps(en)}, h: {json.dumps(h)}, vistas: {json.dumps(VISTAS)}, tempos: {json.dumps(TEMPOS)}, noiteF: {str(os.environ.get('NOITE') == '1').lower()}, dist: {os.environ.get('DIST', '12')} }})")
            for v in VISTAS: linhas.append((f'{h} · {en} · {v}', [x for x in r if x['vista'] == v]))
        await b.close()
    W = Image.new('RGB', (len(TEMPOS) * LARG, len(linhas) * (ALT + 18)), (20, 20, 26)); d = ImageDraw.Draw(W)
    for i, (nome, qs) in enumerate(linhas):
        for j, q in enumerate(qs):
            im = Image.open(io.BytesIO(base64.b64decode(q['url'].split(',')[1]))).convert('RGB').resize((LARG, ALT))
            W.paste(im, (j * LARG, i * (ALT + 18) + 18)); d.text((j * LARG + 4, i * (ALT + 18) + 3), f"{nome}  t={q['t']}s  {q['fase']}", fill=(255, 220, 140))
    W.save(OUT, quality=84); print('folha', OUT, 'erros:', errs[:5])
asyncio.run(main())
