"""Teste dos protagonistas (passo 1.3 das magias): compara os GLB atuais com os da v46 (lidos do Git) e falha se algo
que o resto do jogo usa mudou ou se passou do orçamento.

    python3 ferramentas/prova/personagens.py [commit-da-v46]      (padrão: 6523a4e)

Confere, por personagem: nomes e hierarquia dos ossos, sockets, clipes (os da v46 continuam; os novos existem),
altura em repouso (até 1%), triângulos (até +30%), tamanho do arquivo (até +60%; a Kaira com asas não cresce),
relevo (normal map), máscara de material e passo gravados; na Kaira com asas, que só a imagem de cor mudou;
e que, com o ritmo que o jogo aplica, o pé de apoio não escorrega na velocidade de andar dos heróis.
Só lê os arquivos (não abre o Blender nem o navegador)."""
import hashlib, json, os, struct, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
V46 = sys.argv[1] if len(sys.argv) > 1 else '6523a4e'
P = 'public/assets/characters/'
HEROIS = {
    'Kaira': (P + 'kaira/char_kaira_modelo.glb', ['attack']),
    'Guy': (P + 'guy/char_guy.glb', []),
    'Ghultok': (P + 'ghultok/char_ghultok.glb', ['attack2', 'attack3', 'attack_furia']),
    'Kaira_Asas': (P + 'kaira/char_kaira_asas.glb', []),
}
M2U = 4 / 3          # 1 m = 4/3 u
VEL_ANDAR = 4.2      # u/s (jogador.js, SPEED)


def glb(b):
    n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
    o = 20 + n; bl = struct.unpack('<I', b[o:o + 4])[0]
    return j, b[o + 8:o + 8 + bl]


def info(b):
    j, binario = glb(b)
    nodes = j['nodes']; skin = j['skins'][0]
    ossos = {nodes[i]['name'] for i in skin['joints']}
    pai = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []): pai[nodes[c].get('name')] = n.get('name')
    hier = {o: pai.get(o) for o in ossos}
    todos = {n.get('name') for n in nodes}
    sockets = {n for n in todos if n and n.startswith('socket_')}
    clipes = {a['name'] for a in j.get('animations', [])}
    tri = 0; ymin, ymax = 1e9, -1e9
    for m in j['meshes']:
        for p in m['primitives']:
            tri += j['accessors'][p['indices']]['count'] // 3
            a = j['accessors'][p['attributes']['POSITION']]; ymin = min(ymin, a['min'][1]); ymax = max(ymax, a['max'][1])
    mat = j['materials'][0]
    passo = next((n.get('extras', {}).get('passo') for n in nodes if n.get('extras', {}).get('passo')), None)
    imagens = {j['images'][j['textures'][t]['source']]['bufferView'] for t in range(len(j.get('textures', [])))}
    resto = hashlib.sha1()
    for i, bv in enumerate(j['bufferViews']):
        if i in imagens: continue
        o = bv.get('byteOffset', 0); resto.update(binario[o:o + bv['byteLength']])
    return dict(ossos=ossos, hier=hier, sockets=sockets, clipes=clipes, tri=tri, alt=ymax - ymin, tam=len(b),
                normal='normalTexture' in mat, mascara=bool(mat.get('extras', {}).get('mascara')),
                passo=passo, sem_imagem=resto.hexdigest())


def main():
    falhas = []; linhas = []
    for nome, (caminho, novos) in HEROIS.items():
        antes = info(subprocess.run(['git', 'show', f'{V46}:{caminho}'], cwd=ROOT, capture_output=True, check=True).stdout)
        agora = info(open(os.path.join(ROOT, caminho), 'rb').read())
        def f(ok, msg):
            if not ok: falhas.append(f'{nome}: {msg}')
        f(antes['ossos'] == agora['ossos'], f"ossos mudaram: {sorted(antes['ossos'] ^ agora['ossos'])}")
        f(antes['hier'] == agora['hier'], 'hierarquia dos ossos mudou')
        f(antes['sockets'] <= agora['sockets'], f"faltam sockets: {sorted(antes['sockets'] - agora['sockets'])}")
        f(antes['clipes'] <= agora['clipes'], f"faltam clipes: {sorted(antes['clipes'] - agora['clipes'])}")
        f(set(novos) <= agora['clipes'], f"faltam clipes novos: {sorted(set(novos) - agora['clipes'])}")
        f(abs(agora['alt'] / antes['alt'] - 1) < 0.01, f"altura {antes['alt']:.3f} -> {agora['alt']:.3f}")
        f(agora['tri'] <= antes['tri'] * 1.3, f"triângulos {antes['tri']} -> {agora['tri']}")
        lim = 1.0 if nome == 'Kaira_Asas' else 1.6
        f(agora['tam'] <= antes['tam'] * lim, f"arquivo {antes['tam']} -> {agora['tam']} (limite x{lim})")
        f(agora['normal'], 'sem normal map')
        if nome == 'Kaira_Asas':
            f(agora['sem_imagem'] == antes['sem_imagem'], 'malha, ossos ou animações mudaram (só a imagem de cor podia mudar)')
        else:
            f(agora['mascara'], 'sem máscara de material')
            ps = agora['passo'] or {}
            f(bool(ps.get('walk')), 'sem passo gravado')
            # o jogo escolhe walk ou run e acerta o ritmo entre 0,65 e 1,5; dentro disso o pé não escorrega
            import math
            esc = min((v for v in ps.values() if v), key=lambda v: abs(math.log(VEL_ANDAR / (v * M2U))), default=None)
            ok = esc is not None and 0.65 <= VEL_ANDAR / (esc * M2U) <= 1.5   # o mesmo critério do jogo (common.js, ritmo)
            f(ok, f'pé escorrega: {VEL_ANDAR} u/s com passo {ps}')
        linhas.append(f"{nome:11s} tri {antes['tri']:6d} -> {agora['tri']:6d} | arquivo {antes['tam'] / 1e6:5.2f} -> {agora['tam'] / 1e6:5.2f} MB"
                      f" | altura {agora['alt']:.3f} m | clipes novos {sorted(agora['clipes'] - antes['clipes'])} | passo {agora['passo']}")
    print('\n'.join(linhas))
    if falhas:
        print('FALHOU:\n  ' + '\n  '.join(falhas)); sys.exit(1)
    print('personagens ok')


if __name__ == '__main__':
    main()
