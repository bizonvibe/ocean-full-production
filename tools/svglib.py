"""Общие функции для генерации послойных SVG (1920x1080)."""
import os, random

W, H = 1920, 1080
FONT = 'Inter, Arial, sans-serif'


def doc(body, defs=''):
    d = f'<defs>{defs}</defs>\n' if defs else ''
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
            f'viewBox="0 0 {W} {H}">\n{d}{body}\n</svg>\n')


class Scene:
    """Набор слоёв. Каждый слой: (имя, defs, body). preview = все слои вместе."""
    def __init__(self, root, name):
        self.dir = os.path.join(root, name)
        self.layers = []

    def layer(self, name, body, defs='', preview=True):
        """preview=False — слой стартового состояния: сохраняется, но не входит в preview.svg."""
        self.layers.append((name, defs, body, preview))

    def save(self):
        os.makedirs(os.path.join(self.dir, 'layers'), exist_ok=True)
        for name, defs, body, _ in self.layers:
            with open(os.path.join(self.dir, 'layers', name + '.svg'), 'w') as f:
                f.write(doc(body, defs))
        vis = [l for l in self.layers if l[3]]
        alld = ''.join(d for _, d, _, _ in vis)
        allb = '\n'.join(f'<!-- {n} -->\n{b}' for n, _, b, _ in vis)
        with open(os.path.join(self.dir, 'preview.svg'), 'w') as f:
            f.write(doc(allb, alld))


def text(x, y, s, size=48, fill='#ffffff', weight=700, anchor='middle', extra=''):
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{extra}>{s}</text>')


def lingrad(id_, stops, x1=0, y1=0, x2=0, y2=1):
    s = ''.join(f'<stop offset="{o}" stop-color="{c}"' + (f' stop-opacity="{a}"' if a is not None else '') + '/>'
                for o, c, a in [(st + (None,))[:3] for st in stops])
    return f'<linearGradient id="{id_}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{s}</linearGradient>'


def radgrad(id_, stops, cx=0.5, cy=0.5, r=0.5):
    s = ''.join(f'<stop offset="{o}" stop-color="{c}"' + (f' stop-opacity="{a}"' if a is not None else '') + '/>'
                for o, c, a in [(st + (None,))[:3] for st in stops])
    return f'<radialGradient id="{id_}" cx="{cx}" cy="{cy}" r="{r}">{s}</radialGradient>'


def snow(id_, n, seed, box=(0, 0, W, H), rmax=2.6, opacity=0.5, color='#cfe8ff'):
    rnd = random.Random(seed)
    x0, y0, x1, y1 = box
    dots = ''.join(
        f'<circle cx="{rnd.uniform(x0, x1):.0f}" cy="{rnd.uniform(y0, y1):.0f}" r="{rnd.uniform(0.8, rmax):.1f}" '
        f'opacity="{rnd.uniform(0.25, 1):.2f}"/>' for _ in range(n))
    return f'<g id="{id_}" fill="{color}" opacity="{opacity}">{dots}</g>'


# ---------- КАШАЛОТ (вид сбоку, морда вправо, длина 1000 ед., центр тела ~ (500,0)) ----------
WHALE_BODY = ('M1000,-60 C1000,-100 985,-112 950,-112 L700,-116 C640,-116 600,-102 560,-93 '
              'C500,-85 462,-80 432,-88 C416,-101 396,-101 384,-86 C352,-72 330,-70 312,-64 '
              'C300,-70 290,-70 282,-60 C262,-52 246,-50 232,-44 C222,-50 214,-50 206,-40 '
              'C170,-30 140,-20 112,-16 C84,-14 62,-34 34,-76 C24,-90 8,-94 0,-90 '
              'C18,-52 38,-22 56,0 C38,22 18,52 0,90 C8,94 24,90 34,76 C62,34 84,14 112,16 '
              'C150,22 200,40 262,60 C340,86 430,100 520,100 C600,100 660,92 704,84 '
              'L900,72 C924,70 940,64 946,57 C960,54 976,50 988,40 C998,28 1000,0 1000,-60 Z')
WHALE_FIN = 'M640,86 C620,120 600,150 570,165 C585,140 598,112 610,90 Z'
WHALE_MOUTH = 'M946,57 C900,60 820,64 760,66'
WHALE_WRINKLES = ('M520,-70 C510,-40 515,0 525,40 M470,-66 C460,-30 466,10 478,60 '
                  'M420,-60 C412,-20 418,30 430,80 M370,-52 C364,-10 370,40 380,80 '
                  'M320,-44 C316,-5 320,30 330,64 M270,-34 C266,0 270,30 278,52')


def whale(gid, x, y, scale=1.0, rot=0, body='#4a5059', belly='#6d737c', detail=True,
          stroke=None, sw=3, eye=True, extra_inner=''):
    """Анимируемая группа id=gid БЕЗ transform; позиция — во внутренней группе."""
    st = f' stroke="{stroke}" stroke-width="{sw/scale:.2f}"' if stroke else ''
    inner = f'<path d="{WHALE_BODY}" fill="{body}"{st}/>'
    if detail:
        inner += (f'<path d="M262,60 C340,86 430,100 520,100 C600,100 660,92 704,84 L900,72 '
                  f'C860,60 700,62 600,70 C480,78 360,70 262,60 Z" fill="{belly}" opacity="0.55"/>'
                  f'<path d="{WHALE_WRINKLES}" fill="none" stroke="#000" stroke-opacity="0.10" stroke-width="3"/>'
                  f'<path d="{WHALE_MOUTH}" fill="none" stroke="#1b1e23" stroke-width="3"/>')
    inner += f'<path d="{WHALE_FIN}" fill="{body}"{st}/>'
    if eye:
        inner += '<ellipse cx="742" cy="18" rx="7" ry="5" fill="#0d0f12"/>'
    inner += extra_inner
    return (f'<g id="{gid}"><g transform="translate({x},{y}) rotate({rot}) scale({scale})">'
            f'{inner}</g></g>')


# ---------- ШКОЛЬНЫЙ АВТОБУС (вид сбоку, длина L px, слева задняя часть, справа капот) ----------
def school_bus(gid, x, y, L):
    k = L / 1220.0  # 12,2 м -> 1220 ед.
    win = ''.join(f'<rect x="{110 + i*92}" y="40" width="74" height="70" rx="6" fill="#20313f"/>'
                  for i in range(9))
    inner = (
        '<rect x="0" y="0" width="1060" height="290" rx="22" fill="#f5b800"/>'
        '<path d="M1060,110 L1180,120 C1205,122 1220,140 1220,165 L1220,290 L1060,290 Z" fill="#f5b800"/>'
        '<rect x="1000" y="30" width="56" height="200" rx="4" fill="#20313f"/>'
        '<rect x="0" y="150" width="1220" height="14" fill="#1b1b1b"/>'
        '<rect x="0" y="200" width="1220" height="10" fill="#1b1b1b"/>'
        f'{win}'
        '<rect x="1205" y="180" width="18" height="30" rx="4" fill="#fff3b0"/>'
        '<rect x="-6" y="40" width="14" height="40" rx="4" fill="#d43a2f"/>'
        '<rect x="-10" y="270" width="1240" height="26" rx="8" fill="#2a2a2a"/>'
        '<circle cx="240" cy="300" r="62" fill="#1a1a1a"/><circle cx="240" cy="300" r="26" fill="#9aa0a6"/>'
        '<circle cx="990" cy="300" r="62" fill="#1a1a1a"/><circle cx="990" cy="300" r="26" fill="#9aa0a6"/>'
    )
    return f'<g id="{gid}"><g transform="translate({x},{y}) scale({k:.4f})">{inner}</g></g>'


# ---------- ГИГАНТСКИЙ КАЛЬМАР (вид сбоку, мантия слева, длина 1200 ед. = 12 м) ----------
def giant_squid(gid, x, y, L, color='#b5483c', dark='#7a2a23', flip=False):
    k = L / 1200.0
    arms = ''.join(
        f'<path d="M300,{dy*0.3:.0f} C420,{dy*0.6:.0f} 470,{dy:.0f} 560,{dy*0.8:.0f} C600,{dy*0.7:.0f} 620,{dy*0.9:.0f} 640,{dy*1.1:.0f}" '
        f'fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round"/>'
        for dy, w in [(-44, 11), (-22, 12), (0, 12), (22, 12), (44, 11), (-33, 10), (33, 10), (11, 10)])
    tent = (f'<path d="M320,-6 C500,-30 700,-10 900,-24 C1000,-30 1080,-20 1140,-30" fill="none" stroke="{color}" stroke-width="9" stroke-linecap="round"/>'
            f'<path d="M320,6 C520,30 720,16 900,30 C1010,38 1080,30 1140,40" fill="none" stroke="{color}" stroke-width="9" stroke-linecap="round"/>'
            f'<path d="M1110,-34 C1140,-44 1180,-40 1200,-30 C1180,-20 1140,-20 1110,-26 Z" fill="{color}"/>'
            f'<path d="M1110,36 C1140,28 1180,32 1200,42 C1180,52 1140,50 1110,44 Z" fill="{color}"/>')
    mantle = (f'<path d="M0,0 C20,-30 60,-44 120,-46 L250,-42 C285,-40 300,-24 300,0 C300,24 285,40 250,42 '
              f'L120,46 C60,44 20,30 0,0 Z" fill="{color}"/>'
              f'<path d="M0,0 C10,-60 40,-90 70,-92 C70,-50 60,-20 40,0 C60,20 70,50 70,92 C40,90 10,60 0,0 Z" fill="{dark}"/>'
              f'<ellipse cx="300" cy="0" rx="34" ry="40" fill="{color}"/>'
              f'<circle cx="300" cy="-8" r="16" fill="#f2e6c9"/><circle cx="303" cy="-8" r="9" fill="#111"/>')
    return (f'<g id="{gid}"><g transform="translate({x},{y}) scale({-k if flip else k:.4f},{k:.4f})">'
            f'<g id="{gid}-tentacles">{tent}</g><g id="{gid}-arms">{arms}</g><g id="{gid}-body">{mantle}</g>'
            f'</g></g>')


# ---------- общий хвост (лопасти) для китообразных, длина 1000 ед., морда вправо ----------
FLUKES_TOP = 'C84,-12 62,-32 34,-72 C24,-86 8,-90 0,-86 C18,-50 38,-22 56,0 C38,22 18,50 0,86 C8,90 24,86 34,72 C62,32 84,12 112,14'


def _place(gid, x, y, scale, rot, inner, flip=False):
    sx = -scale if flip else scale
    return (f'<g id="{gid}"><g transform="translate({x},{y}) rotate({rot}) scale({sx},{scale})">'
            f'{inner}</g></g>')


# ---------- СИНИЙ КИТ (стройный, плоская голова, складки горла, крошечный спинной плавник) ----------
def blue_whale(gid, x, y, scale=1.0, rot=0, body='#5d7a92', belly='#8ea6b8', detail=True, flip=False, extra=''):
    path = ('M1000,-4 C996,-22 975,-34 940,-40 C880,-48 800,-52 720,-56 C600,-62 450,-58 320,-46 '
            'L290,-44 C276,-58 262,-66 248,-67 C254,-56 256,-46 250,-40 C200,-30 150,-18 112,-14 '
            + FLUKES_TOP +
            ' C180,26 260,40 360,54 C480,68 600,74 700,70 C820,64 920,42 975,22 C990,14 1000,8 1000,-4 Z')
    inner = f'<path d="{path}" fill="{body}"/>'
    if detail:
        pleats = ''.join(f'<path d="M985,{14+i*7} C900,{40+i*7} 760,{58+i*4} {560-i*10},{56+i*2}" fill="none" stroke="{belly}" stroke-width="3" opacity="0.8"/>' for i in range(5))
        spots = ''.join(f'<ellipse cx="{x_}" cy="{y_}" rx="14" ry="6" fill="#ffffff" opacity="0.08"/>' for x_, y_ in
                        [(820, -30), (700, -40), (600, -30), (520, -44), (430, -30), (360, -36), (640, -10), (480, -12)])
        inner += (spots + pleats +
                  '<path d="M1000,2 C950,6 860,8 800,4" fill="none" stroke="#2a3a48" stroke-width="3"/>'
                  '<ellipse cx="792" cy="-2" rx="6" ry="4" fill="#0d1318"/>')
    inner += f'<path d="M700,62 C680,96 650,120 615,128 C632,108 650,86 664,64 Z" fill="{body}"/>' + extra
    return _place(gid, x, y, scale, rot, inner, flip)


# ---------- ГОРБАТЫЙ КИТ (массивнее, длинные белые грудные плавники, шишки на голове) ----------
def humpback(gid, x, y, scale=1.0, rot=0, body='#2f3a44', fin='#dfe6ea', detail=True, flip=False):
    path = ('M1000,0 C995,-18 975,-30 945,-36 C880,-48 800,-62 700,-74 C600,-84 500,-82 420,-70 '
            'C390,-66 372,-80 352,-84 C348,-72 342,-62 332,-58 C260,-40 180,-24 112,-14 '
            + FLUKES_TOP +
            ' C200,30 300,52 400,72 C520,90 640,90 740,80 C840,70 920,50 965,30 C988,20 1000,12 1000,0 Z')
    inner = f'<path d="{path}" fill="{body}"/>'
    if detail:
        knobs = ''.join(f'<circle cx="{x_}" cy="{y_}" r="5" fill="#46525d"/>' for x_, y_ in
                        [(975, -24), (950, -32), (925, -38), (900, -42), (960, -10), (935, -18)])
        inner += (knobs + '<path d="M300,52 C420,80 560,92 700,84 L860,62 C700,70 520,72 300,52 Z" fill="#cfd8de" opacity="0.5"/>'
                  '<path d="M1000,6 C940,22 860,28 800,24" fill="none" stroke="#151b20" stroke-width="3"/>'
                  '<ellipse cx="790" cy="10" rx="6" ry="4" fill="#0d1318"/>')
    inner += f'<path d="M730,62 C670,140 570,220 450,252 C470,232 560,160 655,70 Z" fill="{fin}"/>'
    return _place(gid, x, y, scale, rot, inner, flip)


# ---------- КОСАТКА (8 м; длина 1000 ед.) ----------
def orca(gid, x, y, scale=1.0, rot=0, flip=False):
    path = ('M1000,10 C995,-20 960,-50 900,-70 C800,-98 680,-108 570,-106 '
            'C548,-170 528,-250 505,-290 C494,-230 478,-160 455,-102 C340,-80 220,-48 112,-14 '
            + FLUKES_TOP +
            ' C220,44 360,82 520,90 C700,96 860,80 950,50 C985,38 1000,25 1000,10 Z')
    inner = (f'<path d="{path}" fill="#101215"/>'
             '<path d="M990,30 C940,60 840,80 700,84 C600,86 520,78 470,70 C560,96 720,100 860,82 C930,72 975,52 990,30 Z" fill="#f2f4f5"/>'
             '<ellipse cx="850" cy="-34" rx="58" ry="17" transform="rotate(-8 850 -34)" fill="#f2f4f5"/>'
             '<path d="M520,-96 C480,-90 450,-80 430,-70 C470,-74 510,-84 520,-96 Z" fill="#7c858c"/>'
             '<path d="M760,70 C740,120 700,160 660,170 C680,140 700,100 720,72 Z" fill="#101215"/>')
    return _place(gid, x, y, scale, rot, inner, flip)


# ---------- БЕЛАЯ АКУЛА (6 м; длина 1000 ед.) ----------
def white_shark(gid, x, y, scale=1.0, rot=0, flip=False):
    path = ('M1000,10 C990,-20 950,-50 880,-70 C780,-95 670,-100 590,-98 '
            'C566,-160 540,-220 515,-240 C514,-190 500,-130 470,-94 C360,-80 240,-50 150,-22 '
            'L80,-120 C60,-150 40,-170 18,-184 C38,-120 50,-60 66,-10 L36,58 C26,80 18,98 8,112 '
            'C60,80 100,50 150,20 C260,50 400,80 540,86 C700,88 860,74 950,46 C985,36 1000,22 1000,10 Z')
    inner = (f'<path d="{path}" fill="#7d8b96"/>'
             '<path d="M995,22 C900,50 760,70 600,74 C450,76 300,52 150,20 C300,60 450,84 600,86 C760,88 900,70 995,22 Z" fill="#f2f4f5"/>'
             '<path d="M720,70 L640,190 L780,80 Z" fill="#6d7a85"/>'
             + ''.join(f'<path d="M{770-i*14},-30 C{766-i*14},-5 {766-i*14},20 {772-i*14},40" stroke="#4e5a64" stroke-width="3" fill="none"/>' for i in range(5))
             + '<circle cx="905" cy="-24" r="7" fill="#0b0d0f"/>'
             '<path d="M995,20 C960,30 920,34 880,30" stroke="#3b444b" stroke-width="3" fill="none"/>')
    return _place(gid, x, y, scale, rot, inner, flip)


# ---------- ЧЕЛОВЕК (рост 1000 ед. = 1,8 м; точка (0,0) — у ног, по центру) ----------
def human(gid, x, y, height_px, color='#e8edf1'):
    k = height_px / 1000.0
    inner = (f'<g fill="{color}"><circle cx="0" cy="-905" r="88"/>'
             '<path d="M-120,-790 L120,-790 C150,-790 165,-770 165,-740 L165,-420 L110,-420 L110,-700 L95,-700 L95,0 L15,0 L15,-420 L-15,-420 L-15,0 L-95,0 L-95,-700 L-110,-700 L-110,-420 L-165,-420 L-165,-740 C-165,-770 -150,-790 -120,-790 Z"/></g>')
    return _place(gid, x, y, k, 0, inner)


# ---------- КРИЛЬ (длина 1000 ед. ≈ 5 см) ----------
def krill(gid, x, y, scale=0.1, rot=0, color='#ff8a5c'):
    inner = (f'<path d="M0,0 C80,-70 300,-90 600,-60 C780,-40 900,-20 1000,-40 C960,0 900,20 760,30 C500,50 200,60 0,0 Z" fill="{color}"/>'
             + ''.join(f'<line x1="{200+i*80}" y1="40" x2="{180+i*80}" y2="140" stroke="{color}" stroke-width="18"/>' for i in range(6))
             + f'<path d="M980,-40 C1100,-120 1250,-150 1400,-140" stroke="{color}" stroke-width="10" fill="none"/>'
             '<circle cx="900" cy="-40" r="34" fill="#111"/>')
    return _place(gid, x, y, scale, rot, inner)


# ---------- ЗУБ КАШАЛОТА (длина 1000 ед. = 20 см, остриё вправо) ----------
def sw_tooth(gid, x, y, scale=1.0, rot=0):
    inner = ('<path d="M0,-46 C150,-92 400,-108 620,-96 C820,-82 940,-40 1000,4 C940,34 820,66 620,78 '
             'C400,90 150,78 0,42 C-16,20 -16,-24 0,-46 Z" fill="#efe6d2"/>'
             '<path d="M640,-95 C830,-80 945,-38 1000,4 C945,32 830,64 640,77 C690,40 690,-50 640,-95 Z" fill="#fffaf0"/>'
             + ''.join(f'<path d="M{90+i*85},{-80+i*2} C{80+i*85},-20 {80+i*85},30 {90+i*85},{70-i*1}" fill="none" stroke="#c9b993" stroke-width="5"/>' for i in range(7)))
    return _place(gid, x, y, scale, rot, inner)


# ---------- НОЖ ДЛЯ СТЕЙКА (длина 1000 ед. = 23 см, лезвие вправо) ----------
def steak_knife(gid, x, y, scale=1.0, rot=0):
    inner = ('<rect x="0" y="-40" width="440" height="80" rx="30" fill="#5a3825"/>'
             '<circle cx="90" cy="0" r="12" fill="#c9c9c9"/><circle cx="220" cy="0" r="12" fill="#c9c9c9"/><circle cx="350" cy="0" r="12" fill="#c9c9c9"/>'
             '<rect x="430" y="-34" width="30" height="70" fill="#b8bec4"/>'
             '<path d="M460,-30 L940,-30 C980,-30 1000,-10 1000,-4 L460,34 Z" fill="#d8dde2"/>'
             + ''.join(f'<path d="M{480+i*40},{33-i*2.4:.1f} l20,-6 l20,4" fill="none" stroke="#9aa3ab" stroke-width="3"/>' for i in range(12)))
    return _place(gid, x, y, scale, rot, inner)


# ---------- фоны и атмосфера ----------
def bg(id_, stops):
    return (f'<rect id="{id_}" width="{W}" height="{H}" fill="url(#{id_}-g)"/>', lingrad(id_ + '-g', stops))


def vignette(id_='vignette', strength=0.85):
    return (f'<rect id="{id_}" width="{W}" height="{H}" fill="url(#{id_}-g)"/>',
            radgrad(id_ + '-g', [(0, '#000', 0), (0.55, '#000', 0), (1, '#000', strength)], r=0.75))


def rays(id_, xs, top=-20, length=900, color='#bfe6ff', op=0.18):
    polys = ''.join(f'<polygon id="{id_}-{i+1}" points="{x-w},{top} {x+w},{top} {x+tilt+w*3},{top+length} {x+tilt-w*3},{top+length}" '
                    f'fill="url(#{id_}-g)"/>' for i, (x, w, tilt) in enumerate(xs))
    return (f'<g id="{id_}" opacity="{op}">{polys}</g>', lingrad(id_ + '-g', [(0, color, 1), (1, color, 0)]))


def ruler(id_, x0, y, px_per_unit, n, step_label, unit, color='#9fc3dc', minor=1):
    t = f'<line x1="{x0}" y1="{y}" x2="{x0+n*px_per_unit:.1f}" y2="{y}" stroke="{color}" stroke-width="3"/>'
    for i in range(0, n + 1, minor):
        x = x0 + i * px_per_unit; big = i % step_label == 0
        t += f'<line x1="{x:.1f}" y1="{y}" x2="{x:.1f}" y2="{y + (26 if big else 14)}" stroke="{color}" stroke-width="{3 if big else 2}"/>'
        if big:
            t += text(f'{x:.1f}', y + 62, f'{i} {unit}', 30, color, 600)
    return f'<g id="{id_}">{t}</g>'


def arrow(x1, y1, x2, y2, c, w=8, head=26):
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    p1 = (x2 - head * math.cos(a - 0.45), y2 - head * math.sin(a - 0.45))
    p2 = (x2 - head * math.cos(a + 0.45), y2 - head * math.sin(a + 0.45))
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2 - head*0.7*math.cos(a):.0f}" y2="{y2 - head*0.7*math.sin(a):.0f}" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>'
            f'<polygon points="{x2},{y2} {p1[0]:.0f},{p1[1]:.0f} {p2[0]:.0f},{p2[1]:.0f}" fill="{c}"/>')


# ---------- ДЕЛЬФИН (афалина, длина 1000 ед., морда вправо) ----------
def dolphin(gid, x, y, scale=1.0, rot=0, body='#7b8f9e', flip=False):
    path = ('M1000,10 C985,2 960,-4 930,-6 C900,-30 850,-56 760,-70 C650,-86 560,-86 500,-80 '
            'C480,-130 450,-170 420,-180 C425,-140 425,-100 410,-74 C320,-60 220,-36 112,-14 '
            + FLUKES_TOP +
            ' C220,40 360,70 500,78 C640,84 780,70 880,40 C920,28 960,22 1000,10 Z')
    inner = (f'<path d="{path}" fill="{body}"/>'
             '<path d="M990,14 C900,40 760,64 600,70 C500,72 380,60 300,44 C420,74 560,82 700,76 C840,68 940,44 990,14 Z" fill="#dfe6ea"/>'
             '<path d="M680,60 C660,100 630,130 590,140 C610,110 630,84 640,62 Z" fill="#6b7f8e"/>'
             '<circle cx="880" cy="-18" r="7" fill="#0d1318"/><path d="M1000,10 C970,18 940,20 920,16" stroke="#3b4a55" stroke-width="3" fill="none"/>')
    return _place(gid, x, y, scale, rot, inner, flip)


# ---------- МОЗГ (иконка, ~200×150 ед., центр (0,0)) ----------
def brain(gid, x, y, scale=1.0, fill='#f2a7b8', line='#c56f86'):
    inner = (f'<path d="M-100,10 C-110,-50 -60,-80 -20,-70 C0,-90 50,-90 70,-60 C110,-55 120,-10 100,20 C110,60 60,80 30,65 '
             f'C10,85 -40,85 -55,60 C-95,60 -110,40 -100,10 Z" fill="{fill}"/>'
             f'<path d="M-70,-20 C-50,-40 -30,-10 -10,-30 C10,-50 30,-20 50,-40 M-80,20 C-60,0 -40,30 -20,10 C0,-10 20,20 40,0 C60,-20 80,10 90,0 '
             f'M-50,50 C-30,30 -10,55 10,40 C30,25 50,50 60,40 M0,-75 L0,70" fill="none" stroke="{line}" stroke-width="6" stroke-linecap="round"/>')
    return _place(gid, x, y, scale, 0, inner)


# ---------- ВОДОЛАЗ (горизонтально, лицом вправо, длина 1000 ед. ≈ 1,8 м + ласты) ----------
def diver(gid, x, y, scale=1.0, rot=0, suit='#1d2a35', accent='#f5b800'):
    inner = (f'<path d="M80,-40 L640,-60 C700,-62 760,-50 800,-30 L800,30 C760,50 700,58 640,56 L80,40 Z" fill="{suit}"/>'
             f'<rect x="300" y="-110" width="300" height="60" rx="28" fill="{accent}"/>'
             f'<circle cx="860" cy="-4" r="70" fill="{suit}"/><rect x="880" y="-40" width="70" height="44" rx="12" fill="#8fd0ff" stroke="#ccc" stroke-width="6"/>'
             f'<path d="M80,-40 L-80,-90 L-60,-20 Z M80,40 L-80,90 L-60,20 Z" fill="{accent}"/>'
             f'<path d="M620,40 L760,110 L780,90 L650,20 Z" fill="{suit}"/>')
    return _place(gid, x, y, scale, rot, inner)


# ---------- РЫБА с плавательным пузырём (длина 1000 ед., морда вправо) ----------
def fish(gid, x, y, scale=1.0, body='#8aa1b1', bladder=True):
    inner = (f'<path d="M1000,0 C960,-80 820,-150 600,-150 C380,-150 220,-90 140,-20 L0,-120 L30,0 L0,120 L140,20 '
             f'C220,90 380,150 600,150 C820,150 960,80 1000,0 Z" fill="{body}"/>'
             '<circle cx="870" cy="-30" r="20" fill="#fff"/><circle cx="876" cy="-30" r="10" fill="#111"/>'
             '<path d="M760,-110 C730,-40 730,40 760,110" stroke="#6f8796" stroke-width="8" fill="none"/>')
    if bladder:
        inner += '<ellipse cx="520" cy="-10" rx="200" ry="60" fill="#e8f7ff" stroke="#5fd3ff" stroke-width="8"/>'
    return _place(gid, x, y, scale, 0, inner)


# ---------- НОСОРОГ (вид сбоку, морда вправо, длина 1000 ед., (0,0) — у земли под задними ногами) ----------
def rhino(gid, x, y, scale=1.0, color='#8c8f94'):
    inner = (f'<path d="M190,-160 L200,0 L280,0 L290,-160 Z M660,-170 L680,0 L760,0 L760,-190 Z" fill="#6e7176"/>'
             f'<path d="M40,-300 C40,-420 160,-500 360,-510 C520,-520 650,-500 740,-440 C800,-470 860,-460 900,-420 '
             f'L960,-470 C970,-430 965,-400 950,-380 L1000,-330 C1010,-300 990,-270 950,-262 C900,-250 860,-260 820,-270 '
             f'C790,-230 760,-200 720,-190 L720,0 L620,0 L610,-150 C500,-140 360,-140 260,-160 L250,0 L150,0 L130,-190 '
             f'C70,-210 40,-250 40,-300 Z" fill="{color}"/>'
             f'<path d="M905,-420 C915,-480 930,-520 950,-540 C952,-500 945,-460 935,-420 Z" fill="#e6e1d6"/>'
             f'<path d="M850,-440 C855,-470 865,-490 875,-500 C878,-480 875,-460 868,-440 Z" fill="#e6e1d6"/>'
             f'<path d="M760,-470 L740,-520 L790,-480 Z" fill="{color}"/><circle cx="850" cy="-380" r="9" fill="#222"/>'
             f'<path d="M40,-320 C10,-300 0,-260 10,-230" stroke="{color}" stroke-width="14" fill="none"/>')
    return _place(gid, x, y, scale, 0, inner)


# ---------- ХВОСТ КАШАЛОТА (вид сзади, поднят над водой; ширина 1000 ед. ≈ 4 м; (0,0) — основание хвостового стебля) ----------
FLUKE_EDGE = ('M-60,0 C-50,-150 -40,-250 -30,-300 C-120,-310 -300,-330 -440,-380 C-480,-395 -505,-420 -500,-450 '
              'C-420,-462 -300,-452 -180,-442 L-170,-456 L-158,-440 C-90,-434 -30,-432 0,-410 '
              'C30,-432 90,-434 158,-440 L170,-456 L180,-442 C300,-452 420,-462 500,-450 '
              'C505,-420 480,-395 440,-380 C300,-330 120,-310 30,-300 C40,-250 50,-150 60,0 Z')
def fluke(gid, x, y, scale=1.0, color='#3d434b', scars=True):
    inner = f'<path d="{FLUKE_EDGE}" fill="{color}"/>'
    if scars:
        inner += ('<path d="M-320,-400 l40,10 M-200,-410 l30,-12 M220,-405 l-30,14 M340,-415 l-24,-10 M-20,-200 l14,30 M20,-120 l-12,24" '
                  'stroke="#c9ced3" stroke-width="7" stroke-linecap="round"/>')
    return _place(gid, x, y, scale, 0, inner)


# ---------- РУКА (ладонь к зрителю, (0,0) — запястье; высота ~510 ед. ≈ 19 см) ----------
HAND_PATH = ('M0,0 C-40,-10 -60,-60 -50,-160 L-40,-420 C-38,-460 10,-460 12,-420 L20,-220 L30,-470 C32,-510 82,-510 84,-470 L84,-220 '
             'L100,-450 C104,-490 152,-488 152,-448 L144,-210 L170,-380 C176,-418 220,-414 218,-376 L200,-120 C190,-30 140,10 80,10 Z')
def hand(gid, x, y, scale=1.0, color='#e9b99c'):
    return _place(gid, x, y, scale, 0, f'<path d="{HAND_PATH}" fill="{color}"/>')


# ---------- КЛЮВ КАЛЬМАРА (длина 1000 ед.; «попугайный» клюв из двух половин) ----------
def squid_beak(gid, x, y, scale=1.0, rot=0, color='#3a2418'):
    inner = ('<path d="M0,0 C-60,40 -80,140 -40,220 C20,260 100,230 150,170 Z" fill="#a77a52" opacity="0.55"/>'
             '<path d="M150,170 C300,110 480,100 600,130 C680,150 720,190 730,230 C640,250 560,300 470,360 C360,420 220,400 150,320 Z" fill="#5a3a26"/>'
             f'<path d="M0,0 C40,-160 220,-260 420,-250 C620,-240 760,-120 800,60 C820,140 810,240 760,330 C740,200 690,130 620,100 C480,60 300,80 160,140 C90,170 30,120 0,0 Z" fill="{color}"/>'
             '<path d="M420,-250 C620,-240 760,-120 800,60" fill="none" stroke="#7a5236" stroke-width="12"/>')
    return _place(gid, x, y, scale, rot, inner)


# ---------- КОЛОССАЛЬНЫЙ КАЛЬМАР (толстая мантия, короткие руки с крючьями; длина 1000 ед., мантия слева) ----------
def colossal_squid(gid, x, y, scale=1.0, color='#c7543f', flip=False, hooks=True):
    arms = ''.join(f'<path d="M560,{dy*0.3:.0f} C700,{dy*0.7:.0f} 800,{dy:.0f} 900,{dy*0.8:.0f} C940,{dy*0.75:.0f} 970,{dy*0.9:.0f} 1000,{dy:.0f}" '
                   f'fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round"/>'
                   for dy, w in [(-90, 26), (-50, 30), (-15, 30), (20, 30), (55, 30), (95, 26)])
    hk = ''
    if hooks:
        for i in range(7):
            for dy in (-50, 20):
                hx = 650 + i * 45
                hk += f'<path d="M{hx},{dy*0.8:.0f} c6,-14 18,-18 26,-10 c-10,0 -16,6 -18,14 Z" fill="#f4efe6"/>'
    mantle = (f'<path d="M0,0 C30,-90 120,-150 260,-160 L440,-150 C520,-140 560,-80 560,0 C560,80 520,140 440,150 L260,160 C120,150 30,90 0,0 Z" fill="{color}"/>'
              '<path d="M0,0 C20,-110 60,-170 110,-180 C100,-110 80,-40 60,0 C80,40 100,110 110,180 C60,170 20,110 0,0 Z" fill="#8e3326"/>'
              '<circle cx="540" cy="-20" r="40" fill="#f2e6c9"/><circle cx="548" cy="-20" r="22" fill="#111"/>')
    return _place(gid, x, y, scale, 0, f'{arms}{hk}{mantle}', flip)


# ---------- РОЯЛЬ (вид сбоку, ширина ~1000 ед.; (0,0) — пол слева) ----------
def grand_piano(gid, x, y, scale=1.0):
    inner = ('<path d="M0,-260 L620,-260 C800,-260 900,-320 1000,-300 L1000,-200 L0,-200 Z" fill="#141414"/>'
             '<path d="M40,-262 L700,-470 L1000,-302 L960,-262 Z" fill="#232323"/><line x1="560" y1="-262" x2="600" y2="-430" stroke="#555" stroke-width="8"/>'
             '<rect x="-40" y="-230" width="60" height="40" fill="#f2f2f2"/>'
             '<rect x="60" y="-200" width="30" height="200" fill="#141414"/><rect x="880" y="-200" width="30" height="200" fill="#141414"/>'
             '<rect x="440" y="-200" width="24" height="170" fill="#141414"/>')
    return _place(gid, x, y, scale, 0, inner)


# ---------- АМБРА (кусок, ~ 300×200 ед., центр (0,0)) ----------
def ambergris(gid, x, y, scale=1.0, color='#b8ab92', layers=True):
    inner = (f'<path d="M-150,10 C-160,-70 -80,-110 -10,-100 C60,-130 150,-90 150,-20 C170,50 110,110 20,100 C-60,120 -140,80 -150,10 Z" fill="{color}"/>')
    if layers:
        inner += ''.join(f'<path d="M{-120+i*14},{10} C{-120+i*14},{-60+i*10} {120-i*14},{-70+i*10} {120-i*14},{0} C{120-i*14},{60-i*8} {-120+i*14},{70-i*8} {-120+i*14},{10} Z" '
                         f'fill="none" stroke="#7d7058" stroke-width="3" opacity="0.6"/>' for i in range(5))
    return _place(gid, x, y, scale, 0, inner)


# ---------- ФЛАКОН ДУХОВ ----------
def perfume(gid, x, y, scale=1.0):
    inner = ('<rect x="-90" y="-180" width="180" height="200" rx="30" fill="#f3d9a6" fill-opacity="0.75" stroke="#d9b36a" stroke-width="6"/>'
             '<rect x="-70" y="-100" width="140" height="110" rx="18" fill="#e7b85a" opacity="0.7"/>'
             '<rect x="-24" y="-230" width="48" height="50" fill="#d9b36a"/><rect x="-50" y="-290" width="100" height="64" rx="14" fill="#2a2a2a"/>')
    return _place(gid, x, y, scale, 0, inner)


# ---------- ЛЕГКОВОЙ АВТОМОБИЛЬ (длина 1000 ед.; (0,0) — пол слева) ----------
def car(gid, x, y, scale=1.0, color='#5fa8e0'):
    inner = (f'<path d="M20,-120 L180,-130 L320,-250 L700,-250 L840,-140 L980,-120 C1000,-118 1000,-90 1000,-60 L1000,-40 L0,-40 L0,-100 Z" fill="{color}"/>'
             '<path d="M350,-230 L500,-230 L500,-140 L250,-140 Z M530,-230 L680,-230 L790,-140 L530,-140 Z" fill="#cfe8f7"/>'
             '<circle cx="220" cy="-40" r="80" fill="#1a1a1a"/><circle cx="220" cy="-40" r="34" fill="#9aa0a6"/>'
             '<circle cx="800" cy="-40" r="80" fill="#1a1a1a"/><circle cx="800" cy="-40" r="34" fill="#9aa0a6"/>')
    return _place(gid, x, y, scale, 0, inner)


# ---------- КАШАЛОТ, ВИД СВЕРХУ (длина 1000 ед., морда вправо, дыхало слева = сверху) ----------
WHALE_TOP = ('M1000,-110 C1010,-60 1010,60 1000,110 L700,120 C560,125 420,110 300,80 C200,55 140,30 110,16 '
             'C80,30 50,70 20,110 C10,120 0,118 2,104 C14,60 34,20 54,0 C34,-20 14,-60 2,-104 C0,-118 10,-120 20,-110 '
             'C50,-70 80,-30 110,-16 C140,-30 200,-55 300,-80 C420,-110 560,-125 700,-120 Z')
WHALE_TOP_FINS = ('M640,120 C620,170 580,200 540,210 C560,180 580,150 600,120 Z '
                  'M640,-120 C620,-170 580,-200 540,-210 C560,-180 580,-150 600,-120 Z')
def whale_top(gid, x, y, scale=1.0, rot=0, body='#4a5059'):
    inner = (f'<path d="{WHALE_TOP}" fill="{body}"/><path d="{WHALE_TOP_FINS}" fill="{body}" opacity="0.85"/>'
             '<ellipse cx="975" cy="-60" rx="14" ry="7" fill="#1b1e23" transform="rotate(-30 975 -60)"/>')
    return _place(gid, x, y, scale, rot, inner)


# ---------- ПАРУСНИК XIX века (вид сбоку, длина 1000 ед.; (0,0) — ватерлиния слева) ----------
def sailing_ship(gid, x, y, scale=1.0, line='#3b2a1a', hull='#6b4a2e', sail='#f3ead6'):
    inner = (f'<path d="M0,-60 L1000,-80 L930,40 L80,40 Z" fill="{hull}" stroke="{line}" stroke-width="6"/>'
             + ''.join(f'<line x1="{mx}" y1="-70" x2="{mx}" y2="{-70-h}" stroke="{line}" stroke-width="10"/>'
                       f'<path d="M{mx-90},{-90-h*0.15:.0f} L{mx+90},{-90-h*0.15:.0f} L{mx+100},{-90-h*0.5:.0f} L{mx-100},{-90-h*0.5:.0f} Z M{mx-80},{-100-h*0.55:.0f} L{mx+80},{-100-h*0.55:.0f} L{mx+90},{-100-h*0.85:.0f} L{mx-90},{-100-h*0.85:.0f} Z" '
                       f'fill="{sail}" stroke="{line}" stroke-width="4"/>' for mx, h in [(250, 520), (520, 600), (780, 480)])
             + f'<line x1="1000" y1="-80" x2="1160" y2="-200" stroke="{line}" stroke-width="8"/>')
    return _place(gid, x, y, scale, 0, inner)


# ---------- ЗДАНИЕ (этажей n, этаж = 3 м; (0,0) — низ слева; ширина w) ----------
def building(gid, x, y, floors, px_per_m, w=160, color='#c7d3dc'):
    fh = 3 * px_per_m
    inner = f'<rect x="0" y="{-floors*fh:.0f}" width="{w}" height="{floors*fh:.0f}" fill="{color}"/>'
    for f in range(floors):
        yy = -(f + 1) * fh + fh * 0.25
        inner += ''.join(f'<rect x="{14+i*(w-28)/3:.0f}" y="{yy:.0f}" width="{(w-28)/3-12:.0f}" height="{fh*0.45:.0f}" fill="#5d7a92"/>' for i in range(3))
    return f'<g id="{gid}"><g transform="translate({x},{y})">{inner}</g></g>'


# ---------- ПЛОВЕЦ у поверхности (вид сбоку, лицом вправо; (0,0) — ватерлиния у головы) ----------
def swimmer(gid, x, y, scale=1.0, skin='#e9b99c', suit='#2a3a4a'):
    inner = (f'<path d="M-40,10 L-560,40 C-580,42 -600,30 -600,18 L-600,0 L-40,-12 Z" fill="{suit}" opacity="0.85"/>'
             f'<path d="M-600,8 L-700,-10 L-690,20 Z M-600,24 L-700,50 L-680,60 Z" fill="{skin}" opacity="0.8"/>'
             f'<path d="M-120,-4 C-90,-90 -20,-140 60,-150 L70,-130 C0,-120 -60,-80 -80,-4 Z" fill="{skin}"/>'
             f'<circle cx="20" cy="-30" r="46" fill="{skin}"/><path d="M-26,-50 C-10,-90 40,-90 60,-56 C30,-70 0,-66 -26,-50 Z" fill="#3a2a1c"/>')
    return _place(gid, x, y, scale, 0, inner)


# ---------- КОСАТКА, ВИД СНИЗУ (силуэт брюхом к зрителю; длина 1000 ед., морда вправо) ----------
def orca_below(gid, x, y, scale=1.0, rot=0):
    inner = ('<path d="M1000,0 C990,-60 930,-110 820,-125 C650,-140 450,-120 300,-80 C200,-50 150,-25 112,-14 '
             'C84,-12 62,-32 34,-72 C24,-86 8,-90 0,-86 C18,-50 38,-22 56,0 C38,22 18,50 0,86 C8,90 24,86 34,72 '
             'C62,32 84,12 112,14 C150,25 200,50 300,80 C450,120 650,140 820,125 C930,110 990,60 1000,0 Z" fill="#0f1114"/>'
             '<path d="M960,0 C930,-50 860,-70 760,-62 C640,-50 560,-30 520,0 C560,30 640,50 760,62 C860,70 930,50 960,0 Z" fill="#eef1f3"/>'
             '<path d="M520,0 C460,-30 380,-34 330,-20 C380,0 380,0 330,20 C380,34 460,30 520,0 Z" fill="#eef1f3"/>'
             '<path d="M700,-120 C660,-200 600,-250 540,-260 C560,-210 590,-160 620,-125 Z M700,120 C660,200 600,250 540,260 C560,210 590,160 620,125 Z" fill="#0f1114"/>')
    return _place(gid, x, y, scale, rot, inner)


# ---------- АФРИКАНСКИЙ СЛОН (вид сбоку, хобот вправо; (0,0) — земля под задними ногами; длина ~1000 ед.) ----------
def elephant(gid, x, y, scale=1.0, color='#9aa3ab'):
    inner = (f'<path d="M80,-620 C80,-780 260,-860 480,-850 C640,-845 740,-800 790,-720 C860,-760 950,-720 960,-620 '
             f'C970,-520 950,-420 930,-300 C925,-240 950,-180 990,-150 L975,-120 C900,-150 870,-230 870,-320 '
             f'C860,-380 830,-420 790,-440 L780,0 L660,0 L650,-330 C560,-310 420,-310 330,-330 L320,0 L200,0 '
             f'L190,-380 C120,-420 80,-500 80,-620 Z" fill="{color}"/>'
             f'<path d="M790,-720 C740,-700 700,-620 710,-520 C720,-460 760,-430 800,-450 C840,-520 840,-640 790,-720 Z" fill="#838c94"/>'
             f'<path d="M880,-470 C920,-450 960,-440 1000,-460" stroke="#f2ede2" stroke-width="18" fill="none" stroke-linecap="round"/>'
             f'<circle cx="880" cy="-610" r="10" fill="#222"/>'
             f'<path d="M230,-360 L240,0 L300,0 L300,-340 Z M690,-330 L700,0 L760,0 L770,-360 Z" fill="#838c94" opacity="0.6"/>')
    return _place(gid, x, y, scale, 0, inner)


# ---------- ТЮЛЕНЬ (вид сбоку, морда вправо; длина 1000 ед.) ----------
def seal(gid, x, y, scale=1.0, color='#7d858c'):
    inner = (f'<path d="M1000,-20 C990,-70 940,-100 880,-100 C760,-110 600,-120 420,-100 C260,-80 140,-40 60,-10 '
             f'L0,-60 L10,0 L0,60 L60,20 C140,50 260,90 420,100 C600,110 760,90 880,70 C950,60 995,30 1000,-20 Z" fill="{color}"/>'
             '<path d="M700,60 C680,110 640,140 600,150 C620,120 640,90 650,62 Z" fill="#6a7178"/>'
             '<circle cx="900" cy="-40" r="12" fill="#111"/><circle cx="985" cy="-10" r="8" fill="#222"/>'
             + ''.join(f'<circle cx="{x_}" cy="{y_}" r="10" fill="#5f666c" opacity="0.6"/>' for x_, y_ in [(300, -40), (450, -60), (560, -20), (380, 10), (650, -50)]))
    return _place(gid, x, y, scale, 0, inner)


# ---------- ЗУБ КОСАТКИ (конический, остриё вверх; высота 1000 ед. ≈ 10 см) ----------
def orca_tooth(gid, x, y, scale=1.0):
    inner = ('<path d="M-130,0 C-140,-300 -90,-650 -20,-960 C-5,-1000 5,-1000 20,-960 C90,-650 140,-300 130,0 Z" fill="#f1ebdc"/>'
             '<path d="M20,-960 C90,-650 140,-300 130,0 L60,0 C70,-300 50,-650 20,-960 Z" fill="#d9cfb6"/>'
             '<path d="M-130,-420 C-40,-400 40,-400 130,-420" stroke="#c9bc9b" stroke-width="10" fill="none"/>')
    return _place(gid, x, y, scale, 0, inner)


# ---------- КОСАТКА и СИНИЙ КИТ вид сверху, ВИХРЬ ----------
def orca_top(gid, x, y, scale=1.0, rot=0):
    inner = ('<path d="M1000,0 C995,-50 950,-90 860,-100 C700,-115 500,-105 330,-70 C220,-46 150,-24 112,-14 '
             'C84,-12 62,-32 34,-72 C24,-86 8,-90 0,-86 C18,-50 38,-22 56,0 C38,22 18,50 0,86 C8,90 24,86 34,72 '
             'C62,32 84,12 112,14 C150,24 220,46 330,70 C500,105 700,115 860,100 C950,90 995,50 1000,0 Z" fill="#101215"/>'
             '<path d="M520,-30 C470,-40 430,-30 400,0 C430,30 470,40 520,30 C500,10 500,-10 520,-30 Z" fill="#7c858c"/>'
             '<path d="M720,-100 C680,-170 620,-210 560,-215 C590,-170 620,-130 640,-102 Z M720,100 C680,170 620,210 560,215 C590,170 620,130 640,102 Z" fill="#101215"/>'
             '<ellipse cx="850" cy="-70" rx="50" ry="14" fill="#eef1f3"/><ellipse cx="850" cy="70" rx="50" ry="14" fill="#eef1f3"/>')
    return f'<g id="{gid}"><g transform="translate({x},{y}) rotate({rot}) scale({scale})">{inner}</g></g>'


def blue_whale_top(gid, x, y, scale=1.0, rot=0):
    inner = ('<path d="M1000,0 C998,-40 980,-70 930,-80 C800,-95 600,-100 400,-80 C260,-60 170,-30 112,-14 '
             'C84,-12 62,-32 34,-72 C24,-86 8,-90 0,-86 C18,-50 38,-22 56,0 C38,22 18,50 0,86 C8,90 24,86 34,72 '
             'C62,32 84,12 112,14 C170,30 260,60 400,80 C600,100 800,95 930,80 C980,70 998,40 1000,0 Z" fill="#5d7a92"/>'
             '<path d="M720,-90 C700,-140 660,-170 620,-175 C640,-140 660,-110 670,-92 Z M720,90 C700,140 660,170 620,175 C640,140 660,110 670,92 Z" fill="#5d7a92"/>'
             '<ellipse cx="880" cy="0" rx="12" ry="20" fill="#2a3a48"/>'
             + ''.join(f'<ellipse cx="{x_}" cy="{y_}" rx="16" ry="8" fill="#ffffff" opacity="0.1"/>' for x_, y_ in [(700, -40), (560, 30), (430, -20), (300, 20), (620, -60)]))
    return f'<g id="{gid}"><g transform="translate({x},{y}) rotate({rot}) scale({scale})">{inner}</g></g>'


def vortex(gid, cx, cy, r=120, color='#bfe6ff'):
    rings = ''.join(f'<path d="M{cx + r*k:.0f},{cy} A{r*k:.0f},{r*k*0.55:.0f} 0 1,1 {cx - r*k*0.2:.0f},{cy - r*k*0.5:.0f}" fill="none" stroke="{color}" stroke-width="{7 - i}" opacity="{0.9 - i*0.15:.2f}" stroke-linecap="round"/>'
                    for i, k in enumerate([0.4, 0.65, 0.9, 1.15]))
    return f'<g id="{gid}">{rings}</g>'


