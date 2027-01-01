"""Fase 2: visual, gesto, mão e som das magias de nível B (família) e C (discreta) da Kaira e do Guy.

Base: a biblioteca do pacote Effekseer do Caio (public/assets/magias/efk/vtt/, tabela em LEIAME-EFFEKSEER.md).
Cada magia recebe um molde (projétil, feixe, área, cone, cura, escudo…) escolhido pela forma, pelo alvo, pela
escola e pelo texto do efeito, no elemento do dano. Nada é criado do zero: só tamanho, cor, tempo e posição.
O three.js fica como reserva de cada parte (campo 'reserva' das receitas efk_*).
Usado por gerar_catalogo.py.
"""
import colorsys, hashlib, re

M2U = 4 / 3

# ---------------------------------------------------------------- elemento
ELEM_TXT = [('ácido', 'acido'), ('acido', 'acido'), ('fogo', 'fogo'), ('frio', 'gelo'), ('elétrico', 'raio'), ('eletrico', 'raio'),
            ('relâmpago', 'raio'), ('trovão', 'trovao'), ('trovao', 'trovao'), ('radiante', 'radiante'), ('necrótico', 'necrotico'),
            ('necrotico', 'necrotico'), ('psíquico', 'psiquico'), ('psiquico', 'psiquico'), ('veneno', 'veneno'), ('envenenado', 'veneno'),
            ('energia', 'arcano'), ('força', 'arcano')]
ESCOLA_EL = {'Necromancia': 'necrotico', 'Encantamento': 'psiquico', 'Ilusão': 'psiquico', 'Abjuração': 'radiante', 'Adivinhação': 'radiante',
             'Transmutação': 'arcano', 'Conjuração': 'arcano', 'Evocação': 'radiante'}
COR_EL = {'fogo': '#ff8a3c', 'gelo': '#8fdcff', 'acido': '#9bff4a', 'veneno': '#c8ff5a', 'raio': '#7fb8ff', 'arcano': '#b58cff',
          'radiante': '#ffe9a0', 'necrotico': '#a070d8', 'psiquico': '#ff7ad8', 'trovao': '#c8d8ff'}
GOLPE = {'psiquico': 'andrew/golpe_rosa', 'trovao': 'tktk/golpe_raio'}          # os outros: tktk/golpe_<el>
FEIXE = {'gelo', 'radiante', 'arcano', 'acido', 'raio', 'fogo'}
FORCA = {'radiante': 'radiante', 'arcano': 'arcano', 'psiquico': 'arcano', 'necrotico': 'arcano', 'gelo': 'azul', 'raio': 'azul', 'trovao': 'azul',
         'acido': 'verde', 'veneno': 'verde', 'fogo': 'radiante'}
DOMO = {'radiante': 'radiante', 'arcano': 'arcana', 'psiquico': 'arcana', 'gelo': 'azul', 'raio': 'azul', 'trovao': 'azul', 'acido': 'verde',
        'veneno': 'verde', 'fogo': 'vermelha', 'necrotico': 'arcana'}
PORTAL = {'radiante': 'radiante', 'arcano': 'arcano', 'psiquico': 'arcano', 'necrotico': 'arcano', 'gelo': 'azul', 'raio': 'azul', 'trovao': 'azul',
          'acido': 'verde', 'veneno': 'verde', 'fogo': 'radiante'}
NEVOA = {'psiquico': 'nevoa_rosa', 'arcano': 'nevoa_arcana', 'necrotico': 'nevoa_cosmica', 'radiante': 'nevoa_arcana'}
REDEMOINHO = {'necrotico': 'redemoinho_necrotico', 'gelo': 'redemoinho_azul', 'raio': 'redemoinho_azul', 'trovao': 'redemoinho_azul'}

def elemento(d, quem):
    t = (d.get('efeito') or '').lower()
    for k, el in ELEM_TXT:
        if k in t: return el
    if d.get('escola') in ESCOLA_EL: return ESCOLA_EL[d['escola']]
    return 'radiante' if quem == 'Guy' else 'arcano'

def golpe(el): return GOLPE.get(el, 'tktk/golpe_' + el)

def h8(s): return int(hashlib.md5(s.encode()).hexdigest()[:8], 16)

def gira(cor, graus):
    c = cor.lstrip('#'); r, g, b = (int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hh, ll, ss = colorsys.rgb_to_hls(r, g, b); hh = (hh + graus / 360) % 1
    r, g, b = colorsys.hls_to_rgb(hh, ll, ss); return '#%02x%02x%02x' % (round(r * 255), round(g * 255), round(b * 255))

def cor_de(en, d, el):
    """a cor da luz: a da regra (grimório) ou a do elemento, com um pequeno giro de matiz próprio da magia."""
    return gira((d.get('cor') or COR_EL[el]).strip(), (h8(en) % 21) - 10)
    c = COR_EL[el].lstrip('#'); r, g, b = (int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hh, ll, ss = colorsys.rgb_to_hls(r, g, b); hh = (hh + ((h8(en) % 21) - 10) / 360) % 1
    r, g, b = colorsys.hls_to_rgb(hh, ll, ss); return '#%02x%02x%02x' % (round(r * 255), round(g * 255), round(b * 255))

def rgba(cor, a=255):
    c = cor.lstrip('#'); return [int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a]

# ---------------------------------------------------------------- categoria
# magias sem forma no grimório que são, de fato, coisas no chão ou condições
OVERRIDE = {'Geas': 'condicao', 'Bane': 'condicao', 'Earthquake': 'invocar', 'Control Water': 'invocar', 'Blade Barrier': 'invocar', 'Death Ward': 'escudo', 'Vampiric Touch': 'alvo', 'Beacon of Hope': 'melhoria', 'Vitriolic Sphere': 'area'}
CURA = re.compile(r'Cure|Heal|Regenerate|Restoration|Revivify|Raise Dead|Resurrection|Aid$|Prayer of Healing|Mass Heal|Reincarnate|Lesser|Greater Restoration|Spare the Dying|Aura of Vitality|Aura of Life', re.I)
ESCUDO = re.compile(r'Shield|Sanctuary|Protection|Warding|Armor|Globe|Resilient|Stoneskin|Death Ward|Freedom of Movement|Resistance|Holy Aura|Circle|Antimagic|Mind Blank|Aura of Purity|Forbiddance', re.I)
TELEPORTE = re.compile(r'Misty Step|Teleport|Word of Recall|Plane Shift|Etherealness|Gate|Dimension|Transport|Far Step|Thunder Step|Gaseous|Passwall|Blink', re.I)
INVOCAR = re.compile(r'Summon|Conjure|Animate|Create Undead|Find|Guardian of Faith|Spiritual|Planar Ally|Mordenkainen|Tiny Servant|Unseen Servant|Familiar|Steed', re.I)
ZONA = re.compile(r'Cloud of Daggers|Cloudkill|Sleet Storm|Insect Plague|Spike Growth|Moonbeam|Incendiary Cloud|Storm of Vengeance|Wall of|Create Bonfire|Hunger of Hadar', re.I)   # áreas com dano que ficam
BUFF = re.compile(r'Bless|Heroism|Aid|Haste|Enhance|Enlarge|Invisib|Fly|Jump|Longstrider|Bane|Beacon|Guidance|Barkskin|Pass without|Water Breathing|Spider Climb|Magic Weapon|Crusader|Elemental Weapon|Holy Weapon|Foresight|Sanctuary|Warding Bond|Divine Favor|Shining Smite|Emboldening|Tenser', re.I)

def categoria(en, d, nivel):
    f, ef, esc = d.get('forma'), (d.get('efeito') or ''), d.get('escola') or ''
    dano = bool(re.search(r'\d+d\d+', ef)) and not re.search(r'recupera|cura|\+\d*d\d', ef)
    if nivel == 'C': return 'discreta'
    if en in OVERRIDE: return OVERRIDE[en]
    if CURA.search(en) or re.search(r'recupera|cura \d|PV', ef) and not dano: return 'cura'
    if TELEPORTE.search(en): return 'teleporte'
    if f == 'cone': return 'cone'
    if f == 'linha': return 'linha'
    if f in ('esfera', 'cubo', 'cilindro', 'emanacao') and (ZONA.search(en) or not dano):
        return 'emanacao_zona' if f == 'emanacao' else 'zona'
    if f == 'cilindro': return 'cilindro'
    if f == 'emanacao': return 'emanacao'
    if f in ('esfera', 'cubo'): return 'area'
    if INVOCAR.search(en): return 'invocar'
    if ESCUDO.search(en): return 'escudo'
    if re.search(r'Touch|Inflict|Steel Wind', en) and dano: return 'alvo'
    if 'ataque' in ef and dano and not re.search(r'\bBane\b', en): return 'feixe' if re.search(r'Ray|Beam|Lance|Eldritch', en) else 'projetil'
    if dano: return 'alvo'
    if 'TR' in ef: return 'condicao'
    if BUFF.search(en) or esc in ('Abjuração', 'Transmutação') or d.get('toque') or d.get('pessoal'): return 'melhoria'
    return 'condicao'

# ---------------------------------------------------------------- moldes (listas para efk-receitas.js)
def carga(el, esc=0.07):
    return {'efeito': 'efk_carga', 'reserva': 'reserva_carga', 'tam': 1, 'lista': [{'f': 'pierre/bola_' + el, 'esc': esc}]}

def luz(cor, forca, raio, dur=1.0, **k):
    return {'cor': cor, 'forca': forca, 'raio': raio, 'dur': dur, **k}

def molde(cat, el, cor, circ, d):
    """devolve {carga, projetil, impacto, permanece} com as listas do Effekseer e a reserva three.js."""
    big = 1 + min(circ, 9) * 0.06                 # um pouco maior nos círculos altos
    tam = d.get('tam') or 0
    R = {}
    if cat == 'discreta':
        R['carga'] = {'efeito': 'efk_carga', 'reserva': 'reserva_carga', 'tam': 0.6, 'lista': [{'f': 'basico/relampago_carga' if el in ('raio', 'arcano', 'trovao') else 'pierre/bola_' + el, 'esc': 0.045}]}
        # no jogo, a forca_* perto da câmera de terceira pessoa cobria meia tela: uma faísca na mão e um clarão pequeno
        R['impacto'] = {'efeito': 'efk_impacto', 'reserva': 'reserva_pulso', 'raio': 1.5, 'lista': [
            {'f': 'pierre/explosao_leve_' + el, 'esc': 0.018, 'em': 'mao', 'vel': 1.6, 'cor': rgba(cor, 200), 'luz': luz(cor, 6, 3, 0.8)}]}
        return R
    R['carga'] = carga(el, 0.07 * big)
    if cat == 'projetil':
        R['projetil'] = {'efeito': 'efk_projetil', 'reserva': 'reserva_pulso', 'arco': 0.6, 'tam': 1,
                         'lista': [{'f': 'pierre/bola_' + el, 'esc': 0.2 * big, 'luz': luz(cor, 12, 5)}]}
        R['impacto'] = {'efeito': 'efk_impacto', 'reserva': 'reserva_pulso', 'lista': [
            {'f': golpe(el), 'esc': 0.18 * big, 'y': 1.2, 'vel': 1.5, 'luz': luz(cor, 20, 6, 0.6)},
            {'f': 'pierre/explosao_leve_' + el, 'esc': 0.06 * big, 'y': 1.2, 't': 0.08}]}
    elif cat == 'feixe':
        fx = el if el in FEIXE else 'arcano'
        R['impacto'] = {'efeito': 'efk_impacto', 'reserva': 'reserva_pulso', 'lista': [
            {'f': 'basico/feixe_' + fx, 'esc': 0.16 * big, 'em': 'mao', 'eixo': 'alvo', 'frente': 'z', 'comp': 20, 'vel': 1.4, 'cor': rgba(cor)},
            {'f': golpe(el), 'esc': 0.18 * big, 'y': 1.3, 'vel': 1.5, 't': 0.12, 'luz': luz(cor, 22, 6, 0.6)}]}
    elif cat == 'alvo':     # TR num alvo: o efeito nasce nele
        R['impacto'] = {'efeito': 'efk_impacto', 'reserva': 'reserva_pulso', 'porAlvo': True, 'lista': [
            {'f': 'pierre/explosao_leve_' + el, 'esc': 0.09 * big, 'y': 1.1, 'luz': luz(cor, 18, 6, 0.8)},
            {'f': golpe(el), 'esc': 0.2 * big, 'y': 1.4, 'vel': 1.4, 't': 0.06}]}
    elif cat == 'condicao':   # encantar, amaldiçoar, cegar: névoa no alvo
        R['impacto'] = {'efeito': 'efk_impacto', 'reserva': 'reserva_pulso', 'porAlvo': True, 'lista': [
            {'f': 'pierre/' + NEVOA.get(el, 'nevoa_arcana'), 'esc': 0.11, 'y': 1.5, 'vel': 1.3, 'cor': rgba(cor, 200), 'luz': luz(cor, 10, 5, 1.2)},
            {'f': 'nextsoft/forca_' + FORCA[el], 'esc': 0.8, 'vel': 1.4, 't': 0.1, 'cor': rgba(cor, 220)}]}
    elif cat == 'melhoria':
        R['impacto'] = {'efeito': 'efk_impacto', 'reserva': 'reserva_pulso', 'porAlvo': True, 'lista': [
            {'f': 'nextsoft/forca_' + FORCA[el], 'esc': 1.0, 'vel': 1.3, 'cor': rgba(cor, 230), 'luz': luz(cor, 12, 5, 1.2)},
            {'f': 'nextsoft/cura_circulo_branco', 'esc': 0.26, 'vel': 1.9, 't': 0.05, 'cor': rgba(cor)}]}
    elif cat == 'cura':
        R['carga'] = carga('radiante', 0.06)
        R['impacto'] = {'efeito': 'efk_impacto', 'reserva': 'cura_luz', 'porAlvo': True, 'lista': [
            {'f': 'nextsoft/cura_circulo_verde' if circ % 2 else 'nextsoft/cura_circulo_branco', 'esc': 0.28 * big, 'vel': 1.8, 'cor': rgba(cor), 'luz': luz(cor, 14, 6, 1.8)},
            {'f': 'tktk/pilar_luz_ja', 'esc': 0.35 * big, 'vel': 1.3, 't': 0.1}]}
    elif cat == 'escudo':
        R['impacto'] = {'efeito': 'efk_impacto', 'reserva': 'reserva_pulso', 'porAlvo': True, 'lista': [
            {'f': 'v16/domo_' + DOMO[el], 'esc': 0.14 * big, 'vel': 1.4, 'luz': luz(cor, 12, 5, 1.2)},
            {'f': 'nextsoft/forca_' + FORCA[el], 'esc': 0.9, 'vel': 1.5, 't': 0.15, 'cor': rgba(cor, 220)}]}
    elif cat == 'teleporte':
        R['impacto'] = {'efeito': 'efk_impacto', 'reserva': 'reserva_pulso', 'lista': [
            {'f': 'basico/portal_' + PORTAL[el], 'esc': 0.34, 'em': 'origem', 'eixo': 'dir', 'frente': 'z', 'fim': 1.2},
            {'f': 'pierre/nevoa_cosmica', 'esc': 0.08, 'y': 1.2, 't': 0.2, 'em': 'origem', 'cor': rgba(cor, 200), 'luz': luz(cor, 14, 6, 1.4)}]}
    elif cat == 'invocar':
        R['impacto'] = {'efeito': 'efk_impacto', 'reserva': 'reserva_pulso', 'lista': [
            {'f': 'andrew/selo_conjuracao', 'esc': 0.5 * big, 'vel': 1.3, 'cor': rgba(cor)},
            {'f': 'andrew/estouro_chao', 'esc': 0.4 * big, 'vel': 1.2, 't': 0.45, 'cor': rgba(cor), 'luz': luz(cor, 16, 7, 1.2)}]}
    elif cat == 'cone':
        R['impacto'] = {'efeito': 'efk_impacto', 'reserva': 'reserva_pulso', 'lista': [
            {'f': 'nextsoft/jato_loop_' + el, 'esc': 0.8 * big, 'em': 'mao', 'eixo': 'dir', 'frente': 'x', 'frenteU': 0.7, 'leque': {'n': 3, 'graus': 40}, 'fim': 0.5,
             'luz': luz(cor, 6, 8, 1.1, frente=0.8)},
            {'f': 'pierre/explosao_leve_' + el, 'esc': 0.08, 't': 0.12, 'frenteU': 3.2, 'em': 'mao', 'vel': 1.7}]}
    elif cat == 'linha':
        comp = max(8.0, (tam or 30) * M2U)
        if el in ('raio', 'trovao') or el not in FEIXE:
            R['impacto'] = {'efeito': 'efk_impacto', 'reserva': 'reserva_pulso', 'lista': [
                {'f': 'nextsoft/raio_linha', 'esc': 0.35, 'em': 'mao', 'eixo': 'dir', 'frente': 'y', 'comp': 30, 'compU': comp, 'frenteU': comp / 2 + 0.5,
                 'cor': rgba(cor, 170), 'luz': luz(cor, 12, 12, 0.5, frente=0.5)}]}
        else:
            R['impacto'] = {'efeito': 'efk_impacto', 'reserva': 'reserva_pulso', 'lista': [
                {'f': 'basico/feixe_' + el, 'esc': 0.3, 'em': 'mao', 'eixo': 'dir', 'frente': 'z', 'comp': 20, 'compU': comp, 'frenteU': 0.6, 'vel': 1.2,
                 'luz': luz(cor, 16, 12, 0.8, frente=0.5)}]}
    elif cat == 'area':
        R['impacto'] = {'efeito': 'efk_impacto', 'reserva': 'reserva_pulso', 'escalaPeloRaio': True, 'lista': [
            {'f': 'pierre/explosao_' + el, 'fLeve': 'pierre/explosao_leve_' + el, 'escR': 0.065, 'escMax': 0.6, 'y': 1.0, 'luz': luz(cor, 30, 12, 1.0)},
            {'f': golpe(el), 'escR': 0.06, 'escMax': 0.55, 'y': 1.6, 'vel': 1.3, 't': 0.05}]}
    elif cat == 'cilindro':
        lst = ([{'f': 'nextsoft/raio_queda', 'escR': 0.08, 'vel': 1.3}] if el in ('raio', 'trovao') else
               [{'f': 'tktk/pilar_luz', 'escR': 0.12, 'vel': 1.3}] if el == 'radiante' else
               [{'f': 'nextsoft/neve_chao', 'esc': 0.6, 'vel': 1.5, 'espalha': {'n': 6, 'dt': 0.12, 'dentro': 0.75}}] if el == 'gelo' else
               [{'f': 'tktk/coluna_' + ('fogo' if el == 'fogo' else 'acido' if el in ('acido', 'veneno') else 'agua'), 'escR': 0.09, 'vel': 1.5, 'cor': rgba(cor)}])
        lst.append({'f': 'pierre/explosao_leve_' + el, 'escR': 0.05, 'escMax': 0.5, 'y': 0.8, 't': 0.35, 'luz': luz(cor, 30, 14, 1.0)})
        R['impacto'] = {'efeito': 'efk_impacto', 'reserva': 'reserva_pulso', 'escalaPeloRaio': True, 'lista': lst}
    elif cat == 'emanacao':   # explode em volta de quem conjura
        R['impacto'] = {'efeito': 'efk_impacto', 'reserva': 'reserva_pulso', 'escalaPeloRaio': True, 'lista': [
            {'f': 'pierre1/onda_choque', 'escR': 0.02, 'em': 'origem', 'vel': 1.3, 'cor': rgba(cor, 170)},
            {'f': 'pierre/explosao_leve_' + el, 'escR': 0.025, 'em': 'origem', 'y': 0.4, 't': 0.05, 'cor': rgba(cor, 200), 'luz': luz(cor, 8, 6, 0.8)}]}
    elif cat in ('zona', 'emanacao_zona'):   # fica enquanto a área existir (o servidor manda magia_fim)
        arq = 'nextsoft/trevas' if re.search(r'escuridão|Darkness', d.get('efeito', '') + d.get('en', ''), re.I) else 'nextsoft/' + REDEMOINHO.get(el, 'redemoinho_branco_leve')
        R['impacto'] = {'efeito': 'efk_impacto', 'reserva': 'reserva_pulso', 'escalaPeloRaio': True, 'lista': [
            {'f': 'pierre/explosao_leve_' + el, 'escR': 0.045, 'y': 0.6, 'luz': luz(cor, 12, 10, 1.0)}]}
        R['permanece'] = {'efeito': 'efk_permanece', 'reserva': 'reserva_pulso', 'escalaPeloRaio': True, 'segue': cat == 'emanacao_zona',
                          'lista': [{'f': arq, 'escR': 0.085, 'escMax': 1.2, 'achata': 0.4, 'cor': rgba(cor, 90)}]}
    return R

# ---------------------------------------------------------------- gesto, mão, som
# A Kaira não tem escola no grimório (area.js): as famílias dela são escolhidas à mão, para espalhar as 38 magias
# por 10 famílias e pelas duas variações (a curta, b longa). (família, variação)
FAM_KAIRA = {
    'Fire Bolt': ('projetar', 'a'), 'Sorcerous Burst': ('projetar', 'a'), 'Chromatic Orb': ('projetar', 'a'), 'Scorching Ray': ('projetar', 'b'),
    'Vitriolic Sphere': ('projetar', 'b'), 'Vampiric Touch': ('tocar', 'b'), 'Blight': ('tocar', 'b'), 'Ice Knife': ('tocar', 'a'),
    'Thunderclap': ('emanar', 'a'), 'Thunderwave': ('emanar', 'a'), 'Slow': ('emanar', 'b'), 'Shatter': ('emanar', 'b'),
    'Cloud of Daggers': ('invocar_do_ceu', 'a'), 'Acid Splash': ('invocar_do_ceu', 'a'), 'Sleet Storm': ('invocar_do_ceu', 'b'),
    'Grease': ('erguer_do_chao', 'a'), 'Web': ('erguer_do_chao', 'a'), 'Stinking Cloud': ('erguer_do_chao', 'b'),
    'Mind Sliver': ('comandar', 'a'), 'Hold Person': ('comandar', 'a'), 'Mind Spike': ('comandar', 'a'), 'Dominate Beast': ('comandar', 'b'),
    'Charm Monster': ('comandar', 'b'), 'Banishment': ('comandar', 'b'),
    'Darkness': ('selar', 'a'), 'Counterspell': ('selar', 'b'), 'Dispel Magic': ('selar', 'b'), 'Stoneskin': ('selar', 'b'),
    'Gust of Wind': ('canalizar', 'a'), 'Color Spray': ('canalizar', 'a'), 'Fear': ('canalizar', 'b'),
    'Sleep': ('ilusao', 'a'), 'Fog Cloud': ('ilusao', 'a'), 'Confusion': ('ilusao', 'b'), 'Greater Invisibility': ('ilusao', 'b'), 'Polymorph': ('ilusao', 'b'),
    'Haste': ('abencoar', 'b'), 'Fly': ('abencoar', 'b'),
}

ASAS = {'projetar': 'asas_projetar', 'tocar': 'asas_projetar', 'comandar': 'asas_projetar', 'canalizar': 'asas_projetar',
        'invocar_do_ceu': 'asas_erguer', 'erguer_do_chao': 'asas_erguer', 'abencoar': 'asas_erguer',
        'emanar': 'asas_varrer', 'selar': 'asas_varrer', 'ilusao': 'asas_varrer', 'discreta': 'asas_varrer'}
SAIDA = {'projetar': 'mao_d', 'comandar': 'mao_d', 'tocar': 'mao_d', 'discreta': 'mao_d', 'invocar_do_ceu': 'mao_d', 'erguer_do_chao': 'mao_d',
         'abencoar': 'duas_maos', 'emanar': 'duas_maos', 'selar': 'duas_maos', 'canalizar': 'duas_maos', 'ilusao': 'mao_e'}

def som(cat, el, circ):
    c = {'fogo': 'carga_fogo', 'radiante': 'carga_luz'}.get(el, 'carga_arcana')
    l = {'fogo': 'lanca_fogo', 'radiante': 'lanca_luz'}.get(el, 'lanca_arcana')
    imp = {'fogo': 'fogo_grande' if circ >= 3 else 'fogo_leve', 'gelo': 'granizo' if cat == 'cilindro' else 'gelo', 'raio': 'trovao', 'trovao': 'trovao',
           'radiante': 'coluna_luz' if cat == 'cilindro' else 'sino_luz', 'necrotico': 'espiritos', 'psiquico': 'trama', 'acido': 'sopro_elemental',
           'veneno': 'sopro_elemental', 'arcano': 'arcano'}[el]
    imp = {'cura': 'cura', 'teleporte': 'fenda', 'escudo': 'muralha' if circ >= 3 else 'sino_luz', 'invocar': 'espiritos', 'discreta': 'sino_luz',
           'condicao': 'trama', 'zona': 'trama' if el in ('psiquico', 'arcano') else imp}.get(cat, imp)
    if cat == 'discreta': return {'carga': c, 'impacto': imp}
    if cat == 'cura': return {'carga': 'carga_luz', 'impacto': 'cura'}
    return {'carga': c, 'lanca': l, 'impacto': imp} if cat in ('projetil', 'feixe') else {'carga': c, 'impacto': imp}

def entrada(en, d, quem, nivel, fam):
    """campos do catálogo para uma magia B/C de quem (sem o gesto dos outros heróis)."""
    el = elemento(d, quem); cor = cor_de(en, d, el); cat = categoria(en, {**d, 'en': en}, nivel)
    v = 'a' if d['circ'] <= 2 else 'b'
    if quem == 'Kaira' and en in FAM_KAIRA: fam, v = FAM_KAIRA[en]
    R = molde(cat, el, cor, d['circ'], {**d, 'en': en})
    return {'familia_' + quem: fam, 'elemento': el, 'visual': cat, 'luz': cor, 'gesto_' + quem: ('kaira' if quem == 'Kaira' else 'guy') + '_fam_%s_%s' % (fam, v),
            'asas': ASAS[fam] if quem == 'Kaira' else None, 'saida': SAIDA[fam], 'som': som(cat, el, d['circ']),
            'tremor': 0.3 if cat in ('area', 'cilindro') and d['circ'] >= 3 else 0, 'pausa': 0, **R}
