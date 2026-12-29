#!/usr/bin/env python3
"""Edit and export Effekseer effects without the GUI. Run setup.sh first.

  efk.py tree   IN                                      node tree: name, count, life, delay, texture
  efk.py edit   IN OUT.efkproj [options]                IN is .efkproj or .efkefc; options apply in the order listed here
        --drop NAME ...      remove nodes with these names (all depths)
        --keep NAME ...      keep only these children of the first node
        --no-path            remove the fixed path of the first node, so the game moves the effect
        --follow             first node follows its origin every frame (projectiles, weapon auras)
        --endless            first node never expires (stop it with handle.stop())
        --start-now NAME ... set the start delay of these nodes to 0 and remove their own path
        --count NAME=N ...   maximum number of instances of a node (lower it for phones)
        --hue DEG            rotate all colours (fire: 200 = blue, 100 = green, 250 = violet)
        --sat K              multiply saturation (0 = grey)
  efk.py --work DIR export IN OUT.efk                   runtime file, from .efkproj or .efkefc
  efk.py pack   OUT.js NAME=FILE.efk ...                JS file: window.EFK = effects, textures, models, materials (base64)
OUT.efkproj must stay in the same folder as IN: texture paths are relative.
"""
import argparse,base64,colorsys,glob,os,re,struct,subprocess,sys,zlib
import xml.etree.ElementTree as X

def editor(work,*args):
    exe=glob.glob(os.path.join(work,'editor/*/Tool/Effekseer'))
    if not exe: sys.exit('editor not found: run setup.sh and pass --work DIR')
    r=subprocess.run(['xvfb-run','-a','-s','-screen 0 1280x800x24',exe[0],'-cui',*args],capture_output=True,text=True,timeout=180,
                     env={**os.environ,'LIBGL_ALWAYS_SOFTWARE':'1'})
    out=args[-1]
    if not os.path.exists(out) or os.path.getsize(out)==0: sys.exit('editor wrote nothing:\n'+(r.stdout+r.stderr)[-1500:])
def load(path):
    d=open(path,'rb').read()
    if d[:4]!=b'EFKE': return X.fromstring(d)
    p=8;edit=None                                    # .efkefc: chunks; EDIT holds the project as packed XML
    while p<len(d):
        n=struct.unpack_from('<I',d,p+4)[0]
        if d[p:p+4]==b'EDIT': edit=zlib.decompress(d[p+8:p+8+n])
        p+=8+n
    if edit is None: sys.exit(f'{path} has no editable project inside')
    at=0
    def num(f='<h'):
        nonlocal at
        v=struct.unpack_from(f,edit,at)[0];at+=struct.calcsize(f);return v
    def table():
        nonlocal at
        out={}
        for _ in range(num()):
            n=num('<H');s=edit[at:at+n].decode('utf-8');at+=n;out[num()]=s
        return out
    keys,vals=table(),table()
    def read(parent):
        for _ in range(num()):
            e=X.SubElement(parent,keys[num()])
            if num('<i'): e.text=vals[num()]
            if num('<i'): read(e)
    top=X.Element('top');read(top);return top[0]
def fresh(p):
    if os.path.exists(p): os.remove(p)
    return os.path.abspath(p)

kids=lambda n:n.findall('Children/Node')
name=lambda n:n.findtext('Name') or ''
def walk(n,d=0):
    for k in kids(n):
        yield k,d; yield from walk(k,d+1)
def put(n,path,v):
    for k in path.split('/'):
        c=n.find(k)
        n=X.SubElement(n,k) if c is None else c
    n.text=str(v)
def const(n,path,v):
    for k in('Center','Max','Min'): put(n,f'{path}/{k}',v)
def unpath(n):
    for l in n.findall('LocationValues'): n.remove(l)

def tree(root):
    for n,d in walk(root):
        g=lambda p,z='':n.findtext(p) or z
        c='inf' if g('CommonValues/MaxGeneration/Infinite')=='True' else g('CommonValues/MaxGeneration/Value','1')
        print('  '*d+f"{name(n)}  x{c}  life {g('CommonValues/Life/Center','100')}  delay {g('CommonValues/GenerationTimeOffset/Center','0')}  {g('RendererCommonValues/ColorTexture')}")

def shift(rgb,deg,sat):
    h,s,v=colorsys.rgb_to_hsv(*[x/255 for x in rgb])
    return [round(x*255) for x in colorsys.hsv_to_rgb((h+deg/360)%1,min(1,s*sat),v)]
def recolor(root,deg,sat):
    for e in root.iter('FCurveColor'):               # animated colours: one curve per channel, an absent channel is 255
        keys=e.find('Keys')
        if keys is None: continue
        cur={}
        for c in 'RGB':
            n=keys.find(c)
            cur[c]=sorted((float(k.findtext('Frame') or 0),float(k.findtext('Value') or 0)) for k in n if k.tag.startswith('Key')) if n is not None else []
        frames=sorted({f for c in cur.values() for f,_ in c})
        if not frames: continue
        def at(c,f):
            v=cur[c]
            if not v: return 255.
            if f<=v[0][0]: return v[0][1]
            for (a,x),(b,y) in zip(v,v[1:]):
                if f<=b: return x+(y-x)*(f-a)/max(b-a,1e-6)
            return v[-1][1]
        new=[shift([min(255,max(0,at(c,f))) for c in 'RGB'],deg,sat) for f in frames]
        for i,c in enumerate('RGB'):                 # rewritten with straight handles
            n=keys.find(c)
            if n is None: n=X.SubElement(keys,c)
            for k in [k for k in n if k.tag.startswith('Key')]: n.remove(k)
            for k,f in enumerate(frames):
                y=new[k][i];l=max(k-1,0);r=min(k+1,len(frames)-1);q=X.SubElement(n,f'Key{k}')
                lx=(f-frames[l])/3 or 1;rx=(frames[r]-f)/3 or 1
                for tag,v in(('Frame',int(f)),('Value',y),('LeftX',f-lx),('LeftY',y+(new[l][i]-y)/3),('RightX',f+rx),('RightY',y+(new[r][i]-y)/3),('InterpolationType',0)): put(q,tag,v)
    inside=[(e,c) for e in root.iter() if e.tag.startswith(('ColorAll','Color_','ColorLeft','ColorRight','ColorCenter','InnerColor','OuterColor','CenterColor')) for c in e.iter()]
    for top,e in {id(c):(e,c) for e,c in inside}.values():
        ch={c.tag:c for c in e}
        if not set(ch)&{'R','G','B'} or not set(ch)<={'R','G','B','A','ColorSpace','DrawnAs'}: continue
        hsv='1' in(e.findtext('ColorSpace'),top.findtext('ColorSpace'))          # HSV colours: R holds hue on a 0-252 scale, G saturation, B value
        def val(t,k):
            c=ch.get(t)
            if c is None: return 255.
            if len(c)==0: return float(c.text or 255)
            return float(c.findtext(k) or c.findtext('Center') or 255)
        simple=all(len(ch[t])==0 for t in 'RGB' if t in ch)
        new={}
        for k in('Center',) if simple else('Center','Max','Min'):
            rgb=[val(t,k) for t in 'RGB']
            new[k]=[round((rgb[0]+deg*252/360)%252),min(255,round(rgb[1]*sat)),rgb[2]] if hsv else shift(rgb,deg,sat)
        for i,t in enumerate('RGB'):
            if simple: put(e,t,int(new['Center'][i]))
            else:
                lo,mid,hi=sorted(int(new[k][i]) for k in new)
                put(e,t+'/Center',mid);put(e,t+'/Max',hi);put(e,t+'/Min',lo)

def retexture(root,folder,deg,sat):
    """Coloured textures (gradients, painted flames) get a rotated copy next to the original. Noise and normal maps are data: skipped."""
    from PIL import Image
    import numpy as np
    done={}
    for e in root.iter():
        q=(e.text or '').strip().replace('\\','/')
        if len(e) or not q.lower().endswith('.png') or re.search('noise|normal|distort|flow',q,re.I): continue
        if q not in done:
            src=os.path.join(folder,q);done[q]=q
            if os.path.exists(src):
                im=Image.open(src).convert('RGBA');x=np.asarray(im).astype(int);c=x[...,:3].max(-1)-x[...,:3].min(-1)
                if (c*(x[...,3]>8)).mean()>6:
                    h=np.asarray(im.convert('RGB').convert('HSV')).copy()
                    h[...,0]=(h[...,0].astype(int)+round(deg*256/360))%256;h[...,1]=np.clip(h[...,1]*sat,0,255)
                    n=Image.fromarray(h,'HSV').convert('RGB');n.putalpha(im.getchannel('A'))
                    done[q]=q[:-4]+f'_h{int(deg)}s{int(sat*100)}.png';n.save(os.path.join(folder,done[q]));print('recoloured texture',done[q])
        e.text=done[q]
def edit(a):
    top=load(a.IN);r=top.find('Root');first=kids(r)[0];every=[n for n,_ in walk(r)]
    known={name(n) for n in every}
    for want in [*a.drop,*a.keep,*a.start_now,*[c.rsplit('=',1)[0] for c in a.count]]:
        if want not in known: sys.exit(f'no node named {want!r}. Nodes: {sorted(known)}')
    def prune(n):
        c=n.find('Children')
        for k in list(c) if c is not None else []:
            if name(k) in a.drop: c.remove(k)
            else: prune(k)
    prune(r)
    if a.keep:
        c=first.find('Children')
        for k in list(c):
            if name(k) not in a.keep: c.remove(k)
    if a.no_path: unpath(first)
    if a.follow:
        for k in('Location','Rotation','Scale'): put(first,f'CommonValues/{k}EffectType',2)   # 0 no, 1 only when created, 2 always
    if a.endless: const(first,'CommonValues/Life',1000000)
    counts=dict(c.rsplit('=',1) for c in a.count)
    for n,_ in walk(r):
        if name(n) in a.start_now: const(n,'CommonValues/GenerationTimeOffset',0);unpath(n)
        if name(n) in counts: put(n,'CommonValues/MaxGeneration/Value',int(counts[name(n)]));put(n,'CommonValues/MaxGeneration/Infinite','False')
    if a.hue or a.sat!=1: recolor(r,a.hue,a.sat);retexture(r,os.path.dirname(a.IN) or '.',a.hue,a.sat)
    X.ElementTree(top).write(a.OUT,'utf-8',xml_declaration=True)

EXT=r'\.(?:png|jpg|efkmat|efkmodel|efkcurve|wav|mp3|ogg)'
def deps(efk):
    d=open(efk,'rb').read()                          # resource paths are UTF-16 strings
    return sorted({m.group().decode('utf-16le') for m in re.finditer(rb'(?:[\x20-\x7e]\x00){5,}',d) if re.search(EXT+'$',m.group().decode('utf-16le'))})
def pack(a):
    items={}
    for p in a.effects:
        n,f=p.split('=',1);items[n+'.efk']=open(f,'rb').read()
        for q in deps(f):
            src=os.path.normpath(os.path.join(a.assets or os.path.dirname(f) or '.',q));key=q.replace('\\','/')
            if not os.path.exists(src): print('missing, skipped:',q,file=sys.stderr);continue
            data=open(src,'rb').read()
            if items.get(key,data)!=data: sys.exit(f'two effects use different files both named {key}: pack them into separate JS files')
            items[key]=data
    with open(a.OUT,'w') as o:
        o.write('// Effekseer effects and resources in base64 (made by efk.py pack)\nwindow.EFK=Object.assign(window.EFK||{},{\n')
        for k,v in items.items(): o.write(f"'{k}':'{base64.b64encode(v).decode()}',\n")
        o.write('});\n')
    print(f'{a.OUT}: {len(items)} files, {os.path.getsize(a.OUT)//1024} KB')

p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);p.add_argument('--work',default='efk')
s=p.add_subparsers(dest='cmd',required=True)
q=s.add_parser('export');q.add_argument('IN');q.add_argument('OUT')
s.add_parser('tree').add_argument('IN')
q=s.add_parser('edit');q.add_argument('IN');q.add_argument('OUT')
for o in('drop','keep','start-now','count'): q.add_argument('--'+o,nargs='+',default=[])
for o in('no-path','follow','endless'): q.add_argument('--'+o,action='store_true')
q.add_argument('--hue',type=float,default=0);q.add_argument('--sat',type=float,default=1)
q=s.add_parser('pack');q.add_argument('OUT');q.add_argument('effects',nargs='+');q.add_argument('--assets',help='folder that the texture paths start from')
if __name__=='__main__':
    a=p.parse_args()
    if a.cmd=='export':
        if not os.path.exists(a.IN): sys.exit('no such file: '+a.IN)   # the editor would silently export a white square
        editor(a.work,'-in',os.path.abspath(a.IN),'-e',fresh(a.OUT));print(a.OUT,os.path.getsize(a.OUT),'bytes; uses',deps(a.OUT))
    elif a.cmd=='tree': tree(load(a.IN).find('Root'))
    elif a.cmd=='edit': edit(a);print('wrote',a.OUT)
    else: pack(a)
