"""Uma tela de jogador lança uma magia no jogo de verdade (servidor) e grava quadros. Uso:
python3 ferramentas/prova/jogo_magia.py HEROI EN MAPA HORA SAIDA.jpg"""
import asyncio, json, os, subprocess, sys
from playwright.async_api import async_playwright
U = f"http://localhost:{os.environ.get('PORT','3111')}"; H, EN, MAPA, HORA, OUT = sys.argv[1:6]
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox']
GM = os.path.join(os.path.dirname(__file__), 'gm.mjs')
async def main():
    subprocess.run(['curl', '-s', '-X', 'POST', f'{U}/api/pronto?id={MAPA}'], capture_output=True)
    subprocess.run(['node', GM, json.dumps({'t': 'mesa', 'modo': 'cena'}), json.dumps({'t': 'hora', 'hora': HORA})])
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=ARGS)
        pg = await b.new_page(viewport={'width': 800, 'height': 450}); pg.set_default_timeout(300000); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:300])); pg.on('console', lambda m: errs.append(m.text[:300]) if m.type == 'error' else None)
        await pg.goto(U + '/'); await pg.wait_for_timeout(600)
        await pg.fill('#nome', H); await pg.click(f'button[data-id="{H}"]'); await pg.click('#entrar')
        for _ in range(800):
            if await pg.evaluate("!!(window.__session&&__session.world&&__magias.cat&&Object.keys(__magias.cat).length&&!document.querySelector('.cg-tela.cg-visivel'))"): break
            await pg.wait_for_timeout(250)
        await pg.wait_for_timeout(2500)
        if os.environ.get('TERCEIRA'): await pg.evaluate("document.getElementById('vista').click()")
        await pg.evaluate(f"__dbg.setYaw({os.environ.get('YAW','0')}); __dbg.setPitch(-0.18)")
        await pg.wait_for_timeout(1200); await pg.screenshot(path='/tmp/jg_antes.jpg', type='jpeg', quality=80)
        x, z = json.loads(await pg.evaluate('JSON.stringify([__dbg.pos.x, __dbg.pos.z])'))
        envio = {'Fireball': f"__session.send({{t:'aoe', area:{{forma:'esfera', nome:'Bola de Fogo', tam:6, alcance:45, ox:{x}, oz:{z}, cx:{x}+(-Math.sin({os.environ.get('YAW','0')})*14), cz:{z}-Math.cos({os.environ.get('YAW','0')})*14, y:Math.max(__session.world.groundAt({x}-Math.sin({os.environ.get('YAW','0')})*14,{z}-Math.cos({os.environ.get('YAW','0')})*14,__dbg.self.position.y+0.5),__session.world.waterTop?__session.world.waterTop({x}-Math.sin({os.environ.get('YAW','0')})*14,{z}-Math.cos({os.environ.get('YAW','0')})*14):-999), cor:0xff8a3a, dono:'p'+__session.myId}}, conj:'jg'+Date.now().toString(36), en:'Fireball', circ:3}})",
                 'Cure Wounds': "__session.send({t:'magia', alvo:'p'+__session.myId, conj:'jg'+Date.now().toString(36), en:'Cure Wounds', circ:1})",
                 'Rage': "__session.send({t:'magia', conj:'jg'+Date.now().toString(36), en:'Rage', circ:0})",
                 'Lightning Bolt': f"__session.send({{t:'aoe', area:{{forma:'linha', nome:'Relâmpago', tam:30, larg:1.5, alcance:0, ox:{x}, oz:{z}, dir:{os.environ.get('YAW','0')}+Math.PI, y:__session.world.groundAt({x},{z}), cor:0x7fd8ff, dono:'p'+__session.myId}}, conj:'jg'+Date.now().toString(36), en:'Lightning Bolt', circ:3}})"}.get(EN) or f"__session.send({{t:'magia', conj:'jg'+Date.now().toString(36), en:{json.dumps(EN)}, circ:{os.environ.get('CIRC','3')}}})"   # outras: sem área, em si
        if os.environ.get('CAM'):   # grava a câmera a cada quadro (o print de tela é lento demais no swiftshader)
            await pg.evaluate("window.__rec=[];(function f(){const c=__dbg.cam.position,p=__magias.poseCamera();__rec.push([+c.x.toFixed(2),+c.y.toFixed(2),+c.z.toFixed(2),+__camMag.w.toFixed(2),p?p.fase:'-',p?[p.olha.x,p.olha.y,p.olha.z].map(v=>+v.toFixed(1)):0,__camMag.esc?[__camMag.esc.x,__camMag.esc.y,__camMag.esc.z].map(v=>+v.toFixed(1)):0]);if(__rec.length<4000)requestAnimationFrame(f)})()")
        if os.environ.get('LENTO'): await pg.evaluate(f"__magias.lento={os.environ['LENTO']}")
        await pg.evaluate(envio)
        fs = []
        camAntes = await pg.evaluate("JSON.stringify([__dbg.pos.x,__dbg.pos.z])")
        for i, ms in enumerate([int(x) for x in os.environ.get('QUADROS', '300,500,500,700,1500').split(',')]):
            await pg.wait_for_timeout(ms); f = f'/tmp/jg_{i}.jpg'; await pg.screenshot(path=f, type='jpeg', quality=80); fs.append(f)
            if os.environ.get('CAM'): print('quadro', i, await pg.evaluate("JSON.stringify({w:+(window.__camMag?__camMag.w:0).toFixed(2), fase:(__magias.poseCamera()||{}).fase||null, ev:__magias.diag.eventos.slice(-1).map(e=>e.fase)[0]})"), flush=True)
        if os.environ.get('CAM'):
            await pg.wait_for_timeout(4000)
            print('depois', await pg.evaluate("JSON.stringify({w:__camMag.w, pos:[__dbg.pos.x,__dbg.pos.z]})"), 'antes', camAntes, flush=True)
            rec = json.loads(await pg.evaluate("JSON.stringify(__rec)"))
            json.dump(rec, open('/tmp/camrec.json', 'w'))
            fases = []; 
            for r in rec:
                if not fases or fases[-1][0] != r[4]: fases.append([r[4], 0, r[:3]])
                fases[-1][1] += 1
            print('fases da câmera', [(f, n, p) for f, n, p in fases], flush=True)
        diag = await pg.evaluate("JSON.stringify({rec: __magias.diag.recebidas, ev: __magias.diag.eventos.map(e=>e.fase), efk: !!__magias.efk, q: __magias.ctx({r:()=>0}).qual})")
        await b.close()
    from PIL import Image
    W = Image.new('RGB', (len(fs) * 480, 270))
    for i, f in enumerate(fs): W.paste(Image.open(f).resize((480, 270)), (i * 480, 0))
    W.save(OUT, quality=82); print(diag, 'erros', errs[:5])
asyncio.run(main())
