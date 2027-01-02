# Teste: Fúria do Ghult'ok e Bola de Fogo da Kaira voando (vídeos e câmera) em 3 telas. Rode o servidor com REV_MS=900000 (Revelação longa). Uso: PORT=3111 python3 ferramentas/prova/cine_voo_furia.py
import asyncio, json, subprocess, os
from playwright.async_api import async_playwright
U='http://localhost:'+os.environ.get('PORT','3111')
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox']
async def jog(b,heroi,tk):
    pg=await (await b.new_context(viewport={'width':360,'height':640},is_mobile=True,has_touch=True)).new_page(); e=[]
    pg.on('pageerror',lambda x: e.append(str(x)[:200])); pg.on('console',lambda x: e.append(x.text[:200]) if x.type=='error' else None)
    await pg.add_init_script(f"localStorage.setItem('vtt.token','{tk}')")
    await pg.goto(U+'/'); await pg.wait_for_timeout(600)
    await pg.fill('#nome',heroi); await pg.click(f'button[data-id="{heroi}"]'); await pg.click('#entrar')
    for _ in range(600):
        if await pg.evaluate("!!(window.__session&&__session.world&&__magias.cat&&Object.keys(__magias.cat).length&&window.__cine)"): break
        await pg.wait_for_timeout(250)
    await pg.evaluate("window.__vis=[];setInterval(()=>{const v=document.querySelector('.cine-tela video');if(v&&v.currentSrc){const f=v.currentSrc.split('/').pop();if(__vis[__vis.length-1]!==f)__vis.push(f)}},150);window.__cm=[];setInterval(()=>{const m=window.__camMag;if(m&&m.w>0.05&&__cm[__cm.length-1]!==m.id)__cm.push(m.id)},100)")
    return pg,e
async def main():
    subprocess.run(['curl','-s','-X','POST',U+'/api/pronto?id=poco-da-lua'],capture_output=True)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=ARGS)
        k,ek=await jog(b,'Kaira','vf-kaira'); g,eg=await jog(b,'Ghultok','vf-ghultok')
        m=await (await b.new_context(viewport={'width':640,'height':360})).new_page(); em=[]
        m.on('pageerror',lambda x: em.append(str(x)[:200]))
        await m.goto(U+'/mestre.html')
        for _ in range(600):
            if await m.evaluate("!!(window.__magias&&__magias.session&&__magias.session.world&&window.__cine)"): break
            await m.wait_for_timeout(250)
        await m.evaluate("window.__vis=[];setInterval(()=>{const v=document.querySelector('.cine-tela video');if(v&&v.currentSrc){const f=v.currentSrc.split('/').pop();if(__vis[__vis.length-1]!==f)__vis.push(f)}},150)")
        await k.wait_for_timeout(9000)
        # Fúria do Ghult'ok
        await g.evaluate("__session.send({t:'magia', conj:'vf'+Date.now().toString(36), en:'Rage', circ:0})")
        await g.wait_for_timeout(22000)
        gpos0=await g.evaluate('JSON.stringify([__dbg.pos.x,__dbg.pos.z])')
        # Kaira: Revelação, depois voa e lança a Bola de Fogo
        await k.evaluate("__session.send({t:'revelacao', on:true})")
        await k.wait_for_timeout(16000)
        await k.evaluate("document.body.focus()")
        await k.keyboard.down('Space'); await k.wait_for_timeout(5000); await k.keyboard.up('Space')
        estado=await k.evaluate("JSON.stringify({y:__dbg.posY(), st: __dbg.form()&&__dbg.form().state, on: __dbg.form()&&__dbg.form().on})")
        kx,kz=json.loads(await k.evaluate('JSON.stringify([__dbg.pos.x,__dbg.pos.z])')); ax,az=kx,kz-12
        await k.evaluate(f"__session.send({{t:'aoe', area:{{forma:'esfera', nome:'Bola de Fogo', tam:6, alcance:45, ox:{kx}, oz:{kz}, cx:{ax}, cz:{az}, y:__session.world.groundAt({ax},{az}), cor:0xff8a3a, dono:'p'+__session.myId}}, conj:'vf'+Date.now().toString(36), en:'Fireball', circ:3}})")
        await k.wait_for_timeout(22000)
        out={'estado_voo':json.loads(estado),'ghult_pos_depois_furia':json.loads(gpos0),'ghult_pos_fim':json.loads(await g.evaluate('JSON.stringify([__dbg.pos.x,__dbg.pos.z])'))}
        for n,pg in (('kaira',k),('ghultok',g),('mestre',m)):
            out[n]=json.loads(await pg.evaluate("JSON.stringify({vis:__vis, cam:window.__cm||null, ev:__magias.diag.eventos.map(e=>[e.fase,e.en])})"))
        out['erros']={'kaira':ek,'ghultok':eg,'mestre':em}
        print(json.dumps(out))
        await b.close()
asyncio.run(main())
