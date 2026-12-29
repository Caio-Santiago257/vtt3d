"""Diagnóstico de referência (passo 1.1): capturas dos protagonistas e dos mapas, tempo de quadro, memória e download.
Uso: com o servidor rodando em PORT (padrão 3111): python3 ferramentas/prova/diagnostico.py [pasta_saida]
O tempo de quadro aqui é de navegador sem placa de vídeo (swiftshader): serve só para comparar versões."""
import asyncio, json, subprocess, sys, os, statistics, urllib.request
from playwright.async_api import async_playwright
PORT = os.environ.get('PORT', '3111'); U = f'http://localhost:{PORT}'
OUT = sys.argv[1] if len(sys.argv) > 1 else 'docs/capturas/v46'
ARGS = ['--disable-gpu-vsync', '--disable-frame-rate-limit', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox']
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
os.makedirs(OUT, exist_ok=True)
rel = {}

def post(path):
    urllib.request.urlopen(urllib.request.Request(U + path, method='POST')).read()

# custo de desenho: mede cada renderer.render com gl.finish() (no swiftshader isso é o trabalho real de rasterizar),
# mais chamadas de desenho e triângulos por quadro. Serve para comparar versões, não para dizer FPS de celular.
FRAMES = """() => new Promise((ok) => {
  const R = __dbg.gl, gl = R.getContext(), orig = R.render.bind(R); const ts = []; let cur = 0;
  R.info.autoReset = false; R.info.reset();
  R.render = (s, c) => { const t = performance.now(); orig(s, c); gl.finish(); cur += performance.now() - t; };
  let n = 0; const t0 = performance.now();
  function f() { if (n++ > 0) ts.push(cur); cur = 0; if (performance.now() - t0 < 8000) requestAnimationFrame(f); else {
    const calls = R.info.render.calls / n, tris = R.info.render.triangles / n; R.render = orig; R.info.autoReset = true; ok({ ts, calls, tris }); } }
  requestAnimationFrame(f); })"""

async def entra(b, heroi):
    ctx = await b.new_context(viewport={'width': 960, 'height': 540})
    if os.environ.get('EFK'): await ctx.add_init_script(f"try{{localStorage.setItem('vtt.efk','{os.environ['EFK']}')}}catch(e){{}}")   # EFK=0 desliga o Effekseer
    pg = await ctx.new_page(); pg.set_default_timeout(240000); bytes_ = [0]; errs = []
    pg.on('response', lambda r: bytes_.__setitem__(0, bytes_[0] + int(r.headers.get('content-length', '0') or 0)))
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    await pg.goto(U + '/'); await pg.wait_for_timeout(800)
    await pg.fill('#nome', heroi); await pg.click(f'button[data-id="{heroi}"]'); await pg.click('#entrar')
    for _ in range(600):
        if await pg.evaluate("!!(window.__session&&__session.world)"): break
        await pg.wait_for_timeout(250)
    await pg.wait_for_timeout(4000)
    return ctx, pg, bytes_, errs

async def mapa(b, mid, hora):
    post(f'/api/pronto?id={mid}')
    subprocess.run(['node', os.path.join(os.path.dirname(__file__), 'gm.mjs'), json.dumps({'t': 'mesa', 'modo': 'cena'}), json.dumps({'t': 'hora', 'hora': hora})], check=False)
    ctx, pg, by, errs = await entra(b, 'Kaira')
    await pg.screenshot(path=f'{OUT}/mapa_{mid}_{hora}.jpg', type='jpeg', quality=80)
    r = await pg.evaluate(FRAMES); ft = r['ts']
    mem = await pg.evaluate("performance.memory ? Math.round(performance.memory.usedJSHeapSize/1048576) : -1")
    rel[f'{mid}_{hora}'] = {'download_MB': round(by[0] / 1048576, 1), 'render_ms_mediana': round(statistics.median(ft), 1),
                           'render_ms_p95': round(sorted(ft)[int(len(ft) * .95)], 1), 'pior_ms': round(max(ft), 1), 'desenhos_quadro': round(r['calls']), 'triangulos_quadro': round(r['tris']), 'heap_MB': mem, 'erros': errs[:3]}
    await ctx.close()

async def herois(b):
    ctx = await b.new_context(viewport={'width': 1100, 'height': 700}); pg = await ctx.new_page(); pg.set_default_timeout(240000)
    for hid in ['Kaira', 'Kaira_Asas', 'Guy', 'Ghultok']:
        await pg.goto(f'{U}/galeria.html?a={hid}&luz=estudio')
        for _ in range(400):
            if await pg.evaluate('!!window.__ready'): break
            await pg.wait_for_timeout(250)
        await pg.wait_for_timeout(1500)
        clips = await pg.evaluate("__galeria.item && document.querySelector('#g-anim') ? [...document.querySelectorAll('#g-anim option')].map(o=>o.value) : []")
        rel[f'clipes_{hid}'] = clips
        await pg.screenshot(path=f'{OUT}/heroi_{hid}.jpg', type='jpeg', quality=82)
        if 'cast' in clips:
            await pg.evaluate("__setAnim('cast', 0.5)"); await pg.wait_for_timeout(600)
            await pg.screenshot(path=f'{OUT}/heroi_{hid}_cast.jpg', type='jpeg', quality=82)
    await ctx.close()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=ARGS)
        if not os.environ.get('SO_MAPAS'): await herois(b)
        pares = [x.split(':') for x in os.environ['MAPAS'].split(',')] if os.environ.get('MAPAS') else [(m, h) for m in ('poco-da-lua', 'navio') for h in ('manha', 'noite')]
        for mid, hora in pares: await mapa(b, mid, hora)   # MAPAS=poco-da-lua:manha,navio:noite para medir só alguns
        await b.close()
    if os.path.exists(f'{OUT}/medidas.json'): rel.update({k: v for k, v in json.load(open(f'{OUT}/medidas.json')).items() if k not in rel})
    json.dump(rel, open(f'{OUT}/medidas.json', 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(rel, ensure_ascii=False))
asyncio.run(main())
