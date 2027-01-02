"""Fase 3: medidas e capturas nos mesmos ângulos, para comparar antes e depois das texturas e da física.
Para cada ponto de vista (mapa, hora, pose): entra a Kaira, o mestre a leva até a pose, a câmera fica fixa em 1ª pessoa,
tira a captura e mede 8 s de quadros (tempo de desenho com gl.finish, chamadas de desenho, triângulos) e o download.
O tempo aqui é de navegador sem placa de vídeo (swiftshader): serve só para comparar versões, não é FPS de celular.
Uso: PORT=3111 python3 ferramentas/prova/fase3_medir.py <pasta_saida> [filtro]   (filtro: parte do nome da pose)"""
import asyncio, json, os, statistics, subprocess, sys, urllib.request
from playwright.async_api import async_playwright
U = f"http://localhost:{os.environ.get('PORT', '3111')}"
OUT = sys.argv[1]; FILTRO = sys.argv[2] if len(sys.argv) > 2 else ''
os.makedirs(OUT, exist_ok=True)
ARGS = ['--disable-gpu-vsync', '--disable-frame-rate-limit', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox']
GM = os.path.join(os.path.dirname(__file__), 'gm.mjs')
def gm(*m): subprocess.run(['node', GM, *[json.dumps(x) for x in m]], check=False, capture_output=True)
def post(p): urllib.request.urlopen(urllib.request.Request(U + p, method='POST')).read()

# poses (unidades do jogo; yaw 0 = olhando para -z). Os pilotos: praça do Poço e o convés principal do Navio.
POSES = [
  # Poço: da borda sul da praça olhando o poço e os arcos; do lado leste, rente às lajes e a um menir
  ('poco_praca', 'poco-da-lua', 40.0, 53.5, None, 0.0, -0.12),
  ('poco_lajes', 'poco-da-lua', 52.5, 45.0, None, 1.15, -0.32),
  # Navio: meia-nau olhando para a proa pelo convés; rente às tábuas e ao pé do mastro
  ('navio_conves', 'navio', 64.0, 80.0, 4.4, -1.5708, -0.10),
  ('navio_tabuas', 'navio', 74.0, 84.5, 4.4, -2.2, -0.38),
  ('navio_meia', 'navio', 68.0, 83.0, 4.4, -1.5708, -0.2),
]
FRAMES = """() => new Promise((ok) => {
  const R = __dbg.gl, gl = R.getContext(), orig = R.render.bind(R); const ts = []; let cur = 0;
  R.info.autoReset = false; R.info.reset();
  R.render = (s, c) => { const t = performance.now(); orig(s, c); gl.finish(); cur += performance.now() - t; };
  let n = 0; const t0 = performance.now();
  function f() { if (n++ > 0) ts.push(cur); cur = 0; if (performance.now() - t0 < 8000) requestAnimationFrame(f); else {
    const calls = R.info.render.calls / n, tris = R.info.render.triangles / n; R.render = orig; R.info.autoReset = true; ok({ ts, calls, tris }); } }
  requestAnimationFrame(f); })"""

async def vista(b, nome, mid, x, z, fy, yaw, pitch, hora, combate=False):
    post(f'/api/pronto?id={mid}'); gm({'t': 'mesa', 'modo': 'cena'}, {'t': 'c_end'}, {'t': 'hora', 'hora': hora})
    ctx = await b.new_context(viewport={'width': 960, 'height': 540})
    pg = await ctx.new_page(); pg.set_default_timeout(240000); by = [0]; errs = []
    pg.on('response', lambda r: by.__setitem__(0, by[0] + int(r.headers.get('content-length', '0') or 0)))
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    await pg.add_init_script("localStorage.setItem('vtt.token','f3-kaira'); localStorage.setItem('vtt.cine','0')")
    await pg.goto(U + '/'); await pg.wait_for_timeout(800)
    await pg.fill('#nome', 'Kaira'); await pg.click('button[data-id="Kaira"]'); await pg.click('#entrar')
    for _ in range(600):
        if await pg.evaluate("!!(window.__session&&__session.world&&window.__dbg)"): break
        await pg.wait_for_timeout(250)
    for _ in range(800):   # a tela de carregamento precisa sumir
        if await pg.evaluate("!document.querySelector('.cg-visivel')"): break
        await pg.wait_for_timeout(250)
    kid = await pg.evaluate('__session.myId')
    mv = {'t': 'player_move', 'id': kid, 'x': x, 'z': z}
    if fy is not None: mv['fy'] = fy
    gm(mv)
    if combate: gm({'t': 'c_add', 'kind': 'player', 'ref': kid, 'init': 10}, {'t': 'c_start'})
    await pg.wait_for_timeout(5000)
    await pg.evaluate(f"__dbg.setYaw({yaw}); __dbg.setPitch({pitch})")
    await pg.wait_for_timeout(2500)
    await pg.evaluate(f"__dbg.setYaw({yaw}); __dbg.setPitch({pitch})")
    chave = f'{nome}_{hora}' + ('_combate' if combate else '')
    await pg.screenshot(path=f'{OUT}/{chave}.jpg', type='jpeg', quality=88)
    r = await pg.evaluate(FRAMES); ft = r['ts']
    res = {'download_MB': round(by[0] / 1048576, 1), 'render_ms_mediana': round(statistics.median(ft), 1), 'render_ms_p95': round(sorted(ft)[int(len(ft) * .95)], 1),
           'desenhos_quadro': round(r['calls']), 'triangulos_quadro': round(r['tris']), 'quadros': len(ft), 'erros': errs[:3]}
    if combate: gm({'t': 'c_end'})
    await ctx.close()
    return chave, res

async def main():
    rel = json.load(open(f'{OUT}/medidas.json')) if os.path.exists(f'{OUT}/medidas.json') else {}
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=ARGS)
        for (nome, mid, x, z, fy, yaw, pitch) in POSES:
            if FILTRO and FILTRO not in nome: continue
            for hora in ('manha', 'noite'):
                k, r = await vista(b, nome, mid, x, z, fy, yaw, pitch, hora); rel[k] = r; print(k, r, flush=True)
            if nome == 'navio_conves':
                k, r = await vista(b, nome, mid, x, z, fy, yaw, pitch, 'manha', combate=True); rel[k] = r; print(k, r, flush=True)
        await b.close()
    json.dump(rel, open(f'{OUT}/medidas.json', 'w'), ensure_ascii=False, indent=1)
asyncio.run(main())
