#!/usr/bin/env python3
"""Gera os efeitos do pacote a partir dos samples CC-0 do Effekseer. uso: build.py [nome ...]"""
import os,re,sys,shutil,subprocess,importlib.util,types
import xml.etree.ElementTree as X
B='/home/claude/fxpack';S=B+'/src/Sample';OUT=B+'/out';W='/home/claude/clean1/efk'
sp=importlib.util.spec_from_file_location('efk','/home/claude/skill-fx/effekseer-vfx/scripts/efk.py');efk=importlib.util.module_from_spec(sp);sp.loader.exec_module(efk)
G={'P':('pierre','01_Pierre02'),'Q':('pierre1','01_Pierre01'),'N':('nextsoft','01_NextSoft01'),'A':('andrew','01_AndrewFM01'),'T':('tktk','02_Tktk03'),'V':('v16','00_Version16'),'L':('basico','00_Basic')}
# nome: (grupo, base, hue, sat, opcoes)
D={}
def add(n,g,base,hue=0,sat=1,**o): D[n]=(g,base,hue,sat,o)
EL={'fogo':(0,1),'gelo':(180,1),'acido':(100,1),'veneno':(75,.9),'raio':(200,.8),'arcano':(250,1),'radiante':(18,.62),'necrotico':(258,.72),'psiquico':(300,1),'trovao':(190,.35)}
for e,(h,s) in EL.items():
    add('bola_'+e,'P','bola.efkproj',h,s)
    add('explosao_'+e,'P','explosao.efkproj',h,s)
    add('explosao_leve_'+e,'P','explosao_leve.efkproj',h,s)
    add('jato_'+e,'N','MagicFire2.efkproj',h,s)
    add('jato_loop_'+e,'N','MagicFire2.efkproj',h,s,inf=['Node'])
for e,h,s in(('fogo',0,1),('gelo',172,1),('raio',200,1),('arcano',245,1),('radiante',25,.8),('acido',90,1),('veneno',60,.9),('necrotico',262,.6)): add('golpe_'+e,'T','ToonHit.efkefc',h,s)
for e,h,s in(('gelo',58,1),('radiante',-95,.75),('arcano',130,1),('acido',-30,1),('raio',85,1),('fogo',-120,1)): add('feixe_'+e,'L','Laser01.efkefc',h,s)
add('raio_queda','N','MagicThunder.efkproj')
add('raio_linha','N','MagicThunder.efkproj',drop=['爆発','パーティクル'],reto=True)
add('relampago_carga','L','Laser02.efkefc',0,1,drop=['Core','Burst','Exp'],escala=True)
add('neve_chao','N','MagicCold.efkproj')
add('nevasca','../','01_Suzuki01/003_snowstorm_effect/snowstorm11.efkproj',ja=['variation1','variation2'])
add('espada_luz','N','MagicSword.efkproj')
add('meteoros','N','MagicMeteo.efkproj')
add('trevas','N','MagicDark.efkproj')
for e,h,s in(('azul',0,1),('branco',0,0),('branco_leve',0,0),('necrotico',50,.8)): add('redemoinho_'+e,'N','MagicTornade.efkproj',h,s,inf=['上昇君'])
add('cura_circulo_branco','N','MagicHeal2.efkproj',0,0)
add('cura_circulo_verde','N','MagicHeal2.efkproj')
for e,h,s in(('radiante',20,1),('arcano',250,1),('verde',110,1),('azul',190,1)): add('forca_'+e,'N','PowerUp.efkproj',h,s)
add('pilar_luz','T','Light.efkefc')
add('pilar_luz_ja','T','Light.efkefc',drop=['Omen'],start=['Main'])
add('coluna_agua','T','ToonWater.efkefc'); add('coluna_fogo','T','ToonWater.efkefc',180); add('coluna_acido','T','ToonWater.efkefc',280)
add('bencao_luz','P','Benediction.efkproj')
add('nevoa_cosmica','P','CosmicMist.efkproj'); add('nevoa_arcana','P','CosmicMist.efkproj',85); add('nevoa_rosa','P','CosmicMist.efkproj',130)
add('penas','P','FeatherBomb.efkproj',escala=True)
add('lancas_sangue','P','BloodLance.efkproj')
add('onda_choque','Q','SonicBoom.efkproj')
add('chama_nasce','Q','Flame.efkproj')
add('raio_gigante','Q','LightningStrike.efkproj')
add('meteoro_fantasma','Q','PhantasmMeteor_Single.efkproj')
for e,h,s in(('verde',0,1),('furia',-88,1.25),('arcana',150,1),('radiante',-75,.8),('azul',85,1)): add('aura_'+e,'V','Aura01.efkefc',h,s)
for e,h,s in(('azul',0,1),('arcana',90,1),('radiante',-140,.8),('verde',-50,1),('vermelha',175,1)): add('domo_'+e,'V','Barrior01.efkefc',h,s)
add('pele_pedra','V','Barrior03.efkefc')
add('coluna_poeira','V','ForceFieldTornado.efkefc')
for e,h,s in(('verde',0,1),('arcano',130,1),('azul',55,1),('radiante',-100,.8)): add('portal_'+e,'L','Simple_Distortion.efkefc',h,s,drop=['Distortion'])
add('tunel_neon','A','drill.efkproj'); add('galaxia','A','electric_dust.efkproj'); add('estouro_chao','A','fire.efkproj'); add('selo_conjuracao','A','magic_circle.efkproj'); add('golpe_rosa','A','hit_eff.efkproj')
def make(n):
    g,base,h,s,o=D[n]
    if g=='../': grp,d,base='suzuki',S+'/'+os.path.dirname(base),os.path.basename(base)
    else: grp,d=G[g];d=S+'/'+d
    tmp=f'{d}/zz_{n}.efkproj'
    efk.edit(types.SimpleNamespace(IN=f'{d}/{base}',OUT=tmp,drop=o.get('drop',[]),keep=[],start_now=o.get('start',[]),count=[],no_path=False,follow=False,endless=False,hue=h,sat=s))
    t=X.parse(tmp);r=t.getroot().find('Root')
    for k,_ in efk.walk(r):
        if efk.name(k) in o.get('inf',[]): efk.put(k,'CommonValues/MaxGeneration/Infinite','True')
    for k,_ in efk.walk(r):
        if efk.name(k) in o.get('ja',[]): efk.const(k,'CommonValues/GenerationTimeOffset',0)
    if 'redemoinho_branco' in n:        # faixas sorteadas por canal davam arco-iris
        for e in r.iter():
            if {'R','G','B'}<={c.tag for c in e} and not e.tag=='Keys':
                for c in e:
                    if c.tag in 'RGB':
                        if len(c)==0: c.text='255'
                        for q in c:
                            if q.tag in('Center','Max','Min'): q.text='255'
    for k,_ in efk.walk(r):
        if o.get('escala'): efk.put(k,'CommonValues/ScaleEffectType',2)          # tamanho segue a escala do jogo
        if o.get('reto'):
            for q in('Velocity','Acceleration'): efk.const(k,f'ScalingValues/PVA/{q}/Y',0)
        if n=='redemoinho_branco_leve' and efk.name(k)=='上昇君': k.find('CommonValues/GenerationTime').text=None; efk.put(k,'CommonValues/GenerationTime',2.6)
    for e in list(t.getroot().iter('SoundValues')):
        for c in list(e): e.remove(c)
    t.write(tmp,'utf-8',xml_declaration=True)
    od=f'{OUT}/{grp}';os.makedirs(od,exist_ok=True);out=f'{d}/zz_{n}.efk'
    for i in range(4):
        try: efk.editor(W,'-in',tmp,'-e',efk.fresh(out));break
        except SystemExit as x:
            if i==3: return print('FALHOU',n,str(x)[-200:])
    shutil.copy(out,f'{od}/{n}.efk')
    for q in efk.deps(out):
        q=q.replace('\\','/');src=f'{d}/{q}'
        if not os.path.exists(src): print('  falta',n,q);continue
        os.makedirs(os.path.dirname(f'{od}/{q}'),exist_ok=True);shutil.copy(src,f'{od}/{q}')
    print('ok',grp,n,os.path.getsize(out))
if __name__=='__main__':
    ns=sys.argv[1:] or list(D)
    if len(ns)==1: make(ns[0])
    else:
        from concurrent.futures import ThreadPoolExecutor
        # recolorir em serie dentro de cada processo; 3 editores por vez
        with ThreadPoolExecutor(3) as ex:
            for r in ex.map(lambda n:subprocess.run([sys.executable,'-W','ignore',__file__,n],capture_output=True,text=True),ns): print((r.stdout+r.stderr[-300:]).strip())
