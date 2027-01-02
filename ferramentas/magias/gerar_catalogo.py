"""Gera public/assets/magias/catalogo.json: uma entrada por magia (chave = 'en'), para a Kaira, o Guy e a Fúria do Ghult'ok.
As de assinatura (nível A) têm entrada escrita à mão em ASSINATURAS; as outras recebem nível (B família / C discreta) e
família de gesto pela forma, pela escola e pelo efeito. Entradas que ainda usam a reserva levam "fase": 2.
Rodar de novo sempre que um grimório mudar:  python3 ferramentas/magias/gerar_catalogo.py"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import visual_fase2 as V2
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
EFK = '/assets/magias/efk/'

def kaira():
    s = open(os.path.join(ROOT, 'public/js/area.js'), encoding='utf8').read()
    i = s.index('GRIMORIO_FEITICEIRO = ['); j = s.index('\n];', i); out = {}
    for l in s[i:j].split('\n')[1:]:
        m = re.match(r"\s*F\((\d+), '([^']*)', (?:'([^']*)'|\"([^\"]*)\"), \{(.*)\}\)", l)
        if not m: continue
        en = m.group(3) or m.group(4); props = m.group(5)
        g = lambda k: (re.search(k + r": ([^,}]+)", props) or [None, None])[1]
        d = {'nome': m.group(2), 'circ': int(m.group(1)), 'forma': (g('forma') or '').strip("' ") or None,
             'alvo': g('alvo'), 'tempo': (g('tempo') or "'action'").strip("' "), 'efeito': (re.search(r"efeito: '([^']*)'", props) or [None, ''])[1]}
        cor = (g('cor') or '').strip(); d['cor'] = '#' + cor[2:].rjust(6, '0') if cor and cor.startswith('0x') else None
        out.setdefault(en, d)
    return out

def guy():
    t = open(os.path.join(ROOT, 'public/js/dnd-dados.js'), encoding='utf8').read()
    L = json.loads(re.search(r'MAGIAS_CLERIGO = (\[.*?\]);\n', t, re.S).group(1))
    return {x['en']: {'nome': x['nome'], 'circ': x['circ'], 'forma': x.get('forma'), 'alvo': x.get('alvo'), 'escola': x.get('escola'), 'tempo': x.get('tempo'),
                      'efeito': x.get('efeito', ''), 'toque': x.get('toque'), 'pessoal': x.get('pessoal'), 'cor': '#%06x' % x['cor'] if x.get('cor') else None} for x in L}

FOGO = {'carga': {'carga': 'carga_fogo', 'lanca': 'lanca_fogo', 'impacto': 'fogo_grande'}}
# ---------------------------------------------------------------- nível A (assinatura): escritas à mão
ASSINATURAS = {
  'Fireball': {'gesto': {'Kaira': 'kaira_bola_de_fogo', 'Kaira_Asas': 'asas_projetar', 'Guy': 'guy_chama_do_altar'}, 'saida': {'Kaira': 'mao_d', 'Guy': 'duas_maos', '_': 'mao_d'},   # QA 1: a Kaira arremessa com a direita
               'carga': {'efeito': 'fogo_carga', 'tam': 0.8}, 'projetil': {'efeito': 'fogo_bola', 'arco': 1.1, 'tam': 1.0},
               'impacto': {'efeito': 'fogo_explosao', 'escalaPeloRaio': True}, 'luz': '#ff8a3c', 'tremor': 0.8, 'pausa': 0.07, 'marca': 'queimado',
               'som': {'carga': 'carga_fogo', 'lanca': 'lanca_fogo', 'impacto': 'fogo_grande'}, 'leve': {'impacto': 'fogo_explosao', 'tremor': 0.4},
               'efk': [EFK + '02_Tktk03/ToonHit.efkefc']},
  'Cure Wounds': {'gesto': {'Guy': 'guy_curar_ferimentos'}, 'saida': 'mao_d', 'carga': {'efeito': 'cura_mao'}, 'fio': {'efeito': 'cura_fio', 'dur': 0.3},
                  'impacto': {'efeito': 'cura_luz', 'porAlvo': True}, 'luz': '#ffd77a', 'tremor': 0, 'pausa': 0,
                  'som': {'carga': 'carga_luz', 'impacto': 'cura'}, 'efk': [EFK + '02_Tktk03/Light.efkefc']},
  'Rage': {'gesto': {'Ghultok': 'ghultok_furia'}, 'saida': 'pes', 'impacto': {'efeito': 'furia_pisada'},
           'permanece': {'efeito': 'furia_aura', 'dur': 600, 'alt': 2.9}, 'luz': '#ff3a1a', 'tremor': 0.45, 'pausa': 0.05,
           'som': {'carga': 'carga_furia', 'impacto': 'furia'}},
}
# as outras de assinatura da tabela (passo 1.5): por enquanto com a reserva, marcadas para fazer
A_PENDENTES = {
  'Kaira': ["Dragon's Breath", 'Burning Hands', 'Lightning Bolt', 'Magic Missile', 'Ray of Frost', 'Ice Storm', 'Hypnotic Pattern', 'Wall of Fire', 'Dimension Door', 'Blink'],
  'Guy': ['Healing Word', 'Sacred Flame', 'Guiding Bolt', 'Bless', 'Spirit Guardians', 'Spiritual Weapon', 'Flame Strike', 'Revivify'],
}
DISCRETAS = re.compile(r'Augury|Tongues|Comprehend|Detect|Divination|Commune|Sending|Legend Lore|Identify|Locate|Speak with|Purify|Gentle Repose|Nondetection|Find Traps|Clairvoyance|Create Food|Hallow|Mending|Thaumaturgy|Guidance|Light$|Arcane Eye|Find the Path|True Seeing|Forbiddance|Scrying|Planar Binding|Ceremony|Continual Flame|Water Walk|Create or Destroy Water|Zone of Truth|See Invisibility|Gate|Etherealness|Plane Shift|Word of Recall|Demiplane|Contingency')

def familia(d):
    f, esc, ef, al = d.get('forma'), d.get('escola') or '', d.get('efeito') or '', d.get('alvo')
    if f == 'emanacao': return 'emanar'
    if f in ('cone', 'linha'): return 'canalizar'
    if f in ('cilindro',) or (f == 'esfera' and al): return 'invocar_do_ceu'
    if f in ('esfera', 'cubo'): return 'invocar_do_ceu' if 'Evoca' in esc else 'erguer_do_chao' if 'Conjura' in esc or 'Transmuta' in esc else 'emanar'
    if d.get('toque'): return 'tocar'
    if 'Ilus' in esc: return 'ilusao'
    if 'ataque' in ef: return 'projetar'
    if 'Encant' in esc: return 'comandar'
    if 'Abjura' in esc and ('cura' in ef or 'PV' in ef): return 'abencoar'
    if 'Abjura' in esc: return 'selar'
    if 'Necro' in esc: return 'tocar'
    if 'TR' in ef: return 'comandar'
    return 'canalizar' if 'Evoca' in esc else 'abencoar'

V2_familia = lambda d: familia(d)

def reserva(d, quem):
    cor = d.get('cor') or '#b58cff'
    return {'gesto': {}, 'saida': 'mao_d', 'carga': {'efeito': 'reserva_carga', 'cor': cor}, 'impacto': {'efeito': 'reserva_pulso', 'cor': cor, 'escalaPeloRaio': True},
            'luz': cor, 'tremor': 0, 'pausa': 0, 'som': {'carga': 'carga_arcana', 'impacto': 'arcano'}}

GESTOS = json.load(open(os.path.join(ROOT, 'public/assets/magias/gestos.json'), encoding='utf8'))
# 1.5: gesto, saída e som das assinaturas que faltavam. Os efeitos esperam os .efkefc do Caio (direção de 2026-12-29):
# até lá elas usam o efeito de reserva, com o gesto e o som próprios.
GESTOS_15 = {
  "Dragon's Breath": ({'Kaira': 'kaira_sopro', 'Kaira_Asas': 'asas_varrer'}, 'cabeca', {'carga': 'carga_fogo', 'impacto': 'sopro_elemental'}),
  'Burning Hands': ({'Kaira': 'kaira_maos_flamejantes', 'Kaira_Asas': 'asas_varrer'}, 'duas_maos', {'carga': 'carga_fogo', 'impacto': 'sopro_elemental'}),
  'Lightning Bolt': ({'Kaira': 'kaira_relampago', 'Kaira_Asas': 'asas_varrer'}, 'mao_d', {'carga': 'carga_arcana', 'impacto': 'trovao'}),
  'Magic Missile': ({'Kaira': 'kaira_misseis', 'Kaira_Asas': 'asas_projetar'}, 'mao_d', {'carga': 'carga_arcana', 'impacto': 'dardo'}),
  'Ray of Frost': ({'Kaira': 'kaira_raio_gelo', 'Kaira_Asas': 'asas_projetar'}, 'mao_d', {'carga': 'carga_arcana', 'impacto': 'gelo'}),
  'Ice Storm': ({'Kaira': 'kaira_tempestade_gelo', 'Kaira_Asas': 'asas_erguer'}, 'duas_maos', {'carga': 'carga_arcana', 'impacto': 'granizo'}),
  'Hypnotic Pattern': ({'Kaira': 'kaira_padrao', 'Kaira_Asas': 'asas_erguer'}, 'duas_maos', {'carga': 'carga_arcana', 'impacto': 'trama'}),
  'Wall of Fire': ({'Kaira': 'kaira_muralha_fogo', 'Kaira_Asas': 'asas_erguer'}, 'mao_d', {'carga': 'carga_fogo', 'impacto': 'muralha'}),
  'Dimension Door': ({'Kaira': 'kaira_porta'}, 'mao_d', {'carga': 'carga_arcana', 'impacto': 'fenda'}),
  'Blink': ({'Kaira': 'kaira_porta'}, 'mao_d', {'carga': 'carga_arcana', 'impacto': 'fenda'}),
  'Healing Word': ({'Guy': 'guy_palavra_curativa'}, 'mao_d', {'carga': 'carga_luz', 'impacto': 'sino_luz'}),
  'Sacred Flame': ({'Guy': 'guy_chama_sagrada'}, 'mao_e', {'carga': 'carga_luz', 'impacto': 'coluna_luz'}),
  'Guiding Bolt': ({'Guy': 'guy_raio_guia'}, 'mao_e', {'carga': 'carga_luz', 'lanca': 'lanca_luz', 'impacto': 'sino_luz'}),
  'Bless': ({'Guy': 'guy_bencao'}, 'duas_maos', {'carga': 'carga_luz', 'impacto': 'cura'}),
  'Spirit Guardians': ({'Guy': 'guy_guardioes'}, 'mao_e', {'carga': 'carga_luz', 'impacto': 'espiritos'}),
  'Spiritual Weapon': ({'Guy': 'guy_arma_espiritual'}, 'mao_d', {'carga': 'carga_luz', 'impacto': 'arma_luz'}),
  'Flame Strike': ({'Guy': 'guy_coluna_chamas'}, 'duas_maos', {'carga': 'carga_luz', 'impacto': 'coluna_fogo'}),
  'Revivify': ({'Guy': 'guy_revivificar'}, 'duas_maos', {'carga': 'carga_luz', 'impacto': 'revive'}),
}

VISUAL_EFK = set(json.load(open(os.path.join(ROOT, 'public/assets/magias/catalogo-efk.json'), encoding='utf8')))

def gestos_prontos(e):   # todos os gestos citados já gravados (estão em gestos.json); os da Kaira com asas entram no 1.5
    return all(c in GESTOS.get(h, {}).get('clipes', {}) for h, c in (e.get('gesto') or {}).items() if not h.endswith('_Asas'))

def main():
    K, G = kaira(), guy(); cat = {}
    for quem, lista in (('Kaira', K), ('Guy', G)):
        for en, d in lista.items():
            e = cat.get(en) or {'nome': d['nome'], 'circulo': d['circ'], 'de': []}
            e['de'] = sorted(set(e['de'] + [quem]))
            if en in ASSINATURAS:
                e.update({'nivel': 'A', **json.loads(json.dumps(ASSINATURAS[en]))})
                # gesto da Kaira com asas só entra no catálogo quando estiver gravado (1.5); até lá ela usa a reserva
                for h_, c_ in list((e.get('gesto') or {}).items()):
                    if h_.endswith('_Asas') and c_ not in GESTOS.get(h_, {}).get('clipes', {}): del e['gesto'][h_]; e['asas'] = 1.5
                if not gestos_prontos(e): e['fase'] = 1.4
            else:
                nivel = 'A' if en in A_PENDENTES.get(quem, []) else 'C' if DISCRETAS.search(en) else 'B'
                if e.get('nivel') != 'A': e['nivel'] = nivel
                e.setdefault('familia', {})[quem] = familia(d)
                if e['nivel'] != 'A':   # fase 2: família de gesto, visual da biblioteca Effekseer, mão e som
                    fam = 'discreta' if e['nivel'] == 'C' else e['familia'][quem]
                    e['familia'][quem] = fam
                    v = V2.entrada(en, d, quem, e['nivel'], fam)
                    e['familia'][quem] = v.pop('familia_' + quem)
                    g_ = e.setdefault('gesto', {}); g_[quem] = v.pop('gesto_' + quem)
                    asas = v.pop('asas')
                    if asas: g_['Kaira_Asas'] = asas
                    if 'elemento' not in e:   # magia dos dois: o visual é o do primeiro; o gesto é de cada um
                        for k in ('carga', 'projetil', 'impacto', 'permanece', 'fio'): e.pop(k, None)
                        e.update(v)
                    e.pop('fase', None)
                    cat[en] = e; continue
                e.update({k: v for k, v in reserva(d, quem).items() if k not in e}); e['fase'] = 1.5
                if en in GESTOS_15 and quem in GESTOS_15[en][0]:
                    g15, sai, som = GESTOS_15[en]
                    for h_, c_ in g15.items():
                        if (h_ == quem or h_ == quem + '_Asas') and c_ in GESTOS.get(h_, {}).get('clipes', {}): e['gesto'][h_] = c_
                    e['saida'] = sai if not isinstance(e.get('saida'), dict) else e['saida']; e['som'] = dict(som)
                    if en in VISUAL_EFK: e.pop('fase', None)   # o visual vem do Effekseer (catalogo-efk.json, mesclado na carga)
                    else: e['fase'] = '1.5-efeito'
            cat[en] = e
    cat['Rage'] = {'nome': 'Fúria', 'circulo': 0, 'de': ['Ghultok'], 'nivel': 'A', **ASSINATURAS['Rage']}
    if not gestos_prontos(cat['Rage']): cat['Rage']['fase'] = 1.4
    for en, e in cat.items():   # fase 2: nas assinaturas dos outros (domínio do Guy), o gesto da família dele
        for quem in e.get('de', []):
            if quem in ('Kaira', 'Guy') and not (e.get('gesto') or {}).get(quem):
                d = (K if quem == 'Kaira' else G).get(en); fam = V2_familia(d) if d else 'projetar'
                e.setdefault('gesto', {})[quem] = ('kaira' if quem == 'Kaira' else 'guy') + '_fam_%s_%s' % (fam, 'a' if e.get('circulo', 0) <= 2 else 'b')
    for en in VISUAL_EFK:   # visual do Effekseer pronto: o Guy usa nelas o gesto da família (domínio)
        if en in cat and cat[en].get('fase') != 1.4: cat[en].pop('fase', None)
    # fase 2: duas magias do mesmo herói não podem ser iguais (gesto, efeito, cor e ritmo): gira a cor da segunda
    def sig(e, h):
        g_ = (e.get('gesto') or {}).get(h, '')
        return '|'.join([g_, '+'.join(':'.join([x.get('efeito', '')] + [i['f'] for i in x.get('lista', [])]) for x in (e.get(k) or {} for k in ('carga', 'projetil', 'impacto', 'permanece'))), str(e.get('luz'))])
    for h in ('Kaira', 'Guy'):
        vistos = set()
        for en, e in sorted(cat.items(), key=lambda kv: (kv[1].get('nivel') != 'A', kv[0])):
            if h not in e.get('de', []): continue
            n = 0
            while sig(e, h) in vistos and n < 30 and e.get('nivel') != 'A':
                e['luz'] = V2.gira(e['luz'], 13); n += 1
                for k in ('carga', 'projetil', 'impacto', 'permanece'):
                    for i in (e.get(k) or {}).get('lista', []):
                        if 'luz' in i: i['luz']['cor'] = e['luz']
                        if 'cor' in i and isinstance(i['cor'], list): i['cor'] = V2.rgba(e['luz'], i['cor'][3])
            vistos.add(sig(e, h))
    cat['__reserva'] = {'nome': 'reserva', 'nivel': 'C', **reserva({}, '')}
    out = os.path.join(ROOT, 'public/assets/magias/catalogo.json')
    json.dump(cat, open(out, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    n = {k: sum(1 for e in cat.values() if e.get('nivel') == k and e['nome'] != 'reserva') for k in 'ABC'}
    print('catálogo:', len(cat) - 1, 'entradas', n, '· pendentes', sum(1 for e in cat.values() if e.get('fase')))
main()
