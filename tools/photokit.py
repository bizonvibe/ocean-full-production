"""Набор фотореалистичных фонов и объектов (поверх tools/photolib.py): вода, дно, горы, Земля, аппараты, существа, облака пепла/мути."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from photolib import *
from svglib import Scene

SH = 'paint-order="stroke" stroke="#000" stroke-opacity="0.45" stroke-width="6"'
GLOW = ('<filter id="glow" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="6" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')


class Sc:
    """Сцена: слои + автоматическое зерно в конце."""
    def __init__(self, root, name):
        self.s = Scene(root, name)
    def L(self, name, body, defs=''):
        self.s.layer(name, body, defs); return self
    def save(self):
        self.s.layer('95_grain', f'<g id="film-grain"><rect width="{W}" height="{H}" filter="url(#grain)"/></g>', f_grain('grain', 0.05))
        self.s.save()


def T(x, y, s, size=40, fill='#fff', weight=800, anchor='middle', sh=True):
    return text(x, y, s, size, fill, weight, anchor, SH if sh else '')


def box(gid, x, y, w, h, title, sub='', color='#ffd27a', tsize=48, ssize=28, anchor='middle'):
    tx = x + w / 2 if anchor == 'middle' else x + 30
    out = (f'<g id="{gid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="#05080c" fill-opacity="0.82" stroke="{color}" stroke-opacity="0.6" stroke-width="2"/>'
           + text(tx, y + (h / 2 + tsize * 0.35 if not sub else h * 0.48), title, tsize, color, 800, anchor))
    if sub:
        out += text(tx, y + h * 0.48 + ssize * 1.4, sub, ssize, '#e8eef2', 600, anchor)
    return out + '</g>'


def label(gid, x, y, title, sub='', color='#ffffff', size=48, anchor='middle', subcolor='#cfe6f4'):
    return (f'<g id="{gid}">' + T(x, y, title, size, color, 800, anchor)
            + (T(x, y + size * 0.95, sub, size * 0.62, subcolor, 600, anchor) if sub else '') + '</g>')


def vign(L, a=0.8):
    L('80_vignette', f'<g id="vignette"><rect width="{W}" height="{H}" fill="url(#vig)"/></g>',
      grad('vig', [(0.55, '#000', 0), (1, '#000', a)], kind='radial', cx=0.5, cy=0.5, r=0.75))


def deep_tint(id_, y0=0, y1=1080, top=('#0e4a70', 0.35), mid=('#04182a', 0.6), bot=('#000306', 0.9)):
    return (f'<linearGradient id="{id_}" gradientUnits="userSpaceOnUse" x1="0" y1="{y0}" x2="0" y2="{y1}">'
            f'<stop offset="0" stop-color="{top[0]}" stop-opacity="{top[1]}"/><stop offset="0.45" stop-color="{mid[0]}" stop-opacity="{mid[1]}"/>'
            f'<stop offset="1" stop-color="{bot[0]}" stop-opacity="{bot[1]}"/></linearGradient>')


def rock_defs(pref, seed=3, rock='#6b6156', y0=0, y1=1080, light='#cfe6f2', az=250, el=55):
    return (f_mountain(pref + 'Rock', seed, rock, az=az, el=el, dome=40, kd=0.6, kr=0.5, scale=26, light=light)
            + deep_tint(pref + 'Deep', y0, y1))


def rock_path(gid, d, pref, tint=True, rim=True):
    return (f'<g id="{gid}"><path d="{d}" fill="#000" filter="url(#{pref}Rock)"/>'
            + (f'<path d="{d}" fill="url(#{pref}Deep)"/>' if tint else '')
            + (f'<path d="{d}" fill="none" stroke="#9fd8ff" stroke-opacity="0.25" stroke-width="3"/>' if rim else '') + '</g>')


def snow(gid, n, seed, box_=(0, 0, W, H), color='#cfe6f4', op=0.35):
    return f'<g id="{gid}">' + particles(n, seed, box_, 1.8, color, op) + particles(10, seed + 1, box_, 9, color, op * 0.4, 'bsn') + '</g>', f_blur('bsn', 4)


# ===================== ФОНЫ =====================
def bg_deep(sc, top='#0b3550', mid='#05192a', bot='#000306', rays=True, floor=None, seed=1, rock='#5f574e'):
    """Толща воды + лучи + (опц.) неровное дно на высоте floor."""
    sc.L('00_water', f'<g id="water"><rect width="{W}" height="{H}" fill="url(#dw)"/></g>', grad('dw', [(0, top, 1), (0.5, mid, 1), (1, bot, 1)]))
    if rays:
        sc.L('05_light-rays', '<g id="light-rays" style="mix-blend-mode:screen">' + ''.join(
            f'<polygon points="{x-50},-20 {x+50},-20 {x+220},700 {x-140},700" fill="url(#rayS)" filter="url(#b30)"/>' for x in (300, 760, 1240, 1640)) + '</g>',
            grad('rayS', [(0, '#d9f1ff', 0.22), (1, '#d9f1ff', 0)]) + f_blur('b30', 30))
    if floor:
        d = poly(jag(-40, floor, 1960, floor - 20, 7, 30, seed)) + ' L1960,1120 L-40,1120 Z'
        sc.L('10_seafloor', rock_path('seafloor', d, 'fl', rim=False), rock_defs('fl', seed, rock))
    b, d = snow('marine-snow', 160, seed + 7)
    sc.L('70_snow', b, d)


def bg_dark_abyss(sc, seed=1, floor=860, glow=None):
    """Тёмное дно хадали, освещённое прожектором сверху-слева (кадры «с аппарата»)."""
    sc.L('00_water', f'<g id="water"><rect width="{W}" height="{H}" fill="url(#dw)"/></g>', grad('dw', [(0, '#02090f', 1), (0.6, '#031019', 1), (1, '#000204', 1)]))
    sc.L('05_beam', '<g id="beam" style="mix-blend-mode:screen"><polygon points="-100,-100 500,-100 1900,1000 300,1100" fill="url(#beamG)" filter="url(#b40)"/></g>',
         '<linearGradient id="beamG" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="1500" y2="900"><stop offset="0" stop-color="#fff6dc" stop-opacity="0.35"/><stop offset="1" stop-color="#cfe8ff" stop-opacity="0.02"/></linearGradient>' + f_blur('b40', 40))
    d = poly(jag(-40, floor, 1960, floor + 20, 7, 28, seed)) + ' L1960,1120 L-40,1120 Z'
    sc.L('10_seafloor', f'<g id="seafloor"><path d="{d}" fill="#000" filter="url(#flRock)"/>'
         f'<rect x="0" y="{floor-60}" width="{W}" height="{H-floor+60}" fill="#000" opacity="0.85" mask="url(#poolM)"/></g>',
         rock_defs('fl', seed, '#6b6358') + grad('poolG', [(0, '#000', 1), (0.55, '#555', 1), (1, '#fff', 1)], kind='radial', cx=0.5, cy=0.5, r=0.5)
         + f'<mask id="poolM" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="#fff"/>'
           f'<ellipse cx="{glow[0] if glow else 960}" cy="{glow[1] if glow else floor+90}" rx="720" ry="200" fill="url(#poolG)"/></mask>')
    b, d = snow('marine-snow', 200, seed + 9, color='#e6f4ff', op=0.55)
    sc.L('70_snow', b, d)


def bg_studio(sc, top='#26323e', bot='#05080b', table=820):
    sc.L('00_studio', f'<g id="studio"><rect width="{W}" height="{H}" fill="url(#stG)"/><rect y="{table-20}" width="{W}" height="{H-table+20}" fill="url(#stT)"/></g>',
         grad('stG', [(0, top, 1), (1, bot, 1)], kind='radial', cx=0.5, cy=0.35, r=0.8) + grad('stT', [(0, '#2a2f35', 1), (1, '#0a0c0e', 1)]))
    sc.L('05_key-light', '<g id="key-light" style="mix-blend-mode:screen"><ellipse cx="960" cy="520" rx="780" ry="430" fill="url(#lampG)"/></g>',
         grad('lampG', [(0, '#fff6e6', 0.22), (1, '#fff6e6', 0)], kind='radial', cx=0.5, cy=0.5, r=0.5))


def bg_space(sc, seed=4):
    sc.L('00_space', f'<g id="space"><rect width="{W}" height="{H}" fill="url(#spaceG)"/>{stars(600, seed)}</g>',
         grad('spaceG', [(0, '#07101f', 1), (1, '#000003', 1)], kind='radial', cx=0.5, cy=0.5, r=0.8))


def globe(sc, lon, lat, R, cx=960, cy=540, sun=(-0.5, -0.45), seed=11, extra=None):
    d, L, g = earth(lon, lat, R, cx, cy, sun=sun, clouds_seed=seed, extra=extra)
    sc.L('10_earth', L['10_ocean'] + L['20_land'], d)
    sc.L('20_clouds', L['30_clouds'])
    sc.L('30_light', L['40_light'] + L['50_atmosphere'])
    return g


def bg_sky(sc, top='#16365f', mid='#6c98c2', bot='#d6e4ee'):
    sc.L('00_sky', f'<g id="sky"><rect width="{W}" height="{H}" fill="url(#skyG)"/></g>', grad('skyG', [(0, top, 1), (0.6, mid, 1), (1, bot, 1)]))


# ===================== ГОРЫ =====================
def mountain(gid, cx, base_y, height, half, seed, pref, snow_thr=1.05, shoulder=None, rock='#7a6d62', underwater=False, rough=1.6):
    top = base_y - height
    rnd = random.Random(seed)
    def edge(x0, y0, x1, y1, k):
        # крупные уступы и плечи: 2 промежуточные точки со смещением, затем мелкая «рваность»
        pts = [(x0, y0)]
        for t in (0.33, 0.66):
            pts.append((x0 + (x1 - x0) * t + rnd.uniform(-1, 1) * height * 0.07 * rough, y0 + (y1 - y0) * t + rnd.uniform(-1, 1) * height * 0.05 * rough))
        pts.append((x1, y1)); out = [pts[0]]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            out += jag(ax, ay, bx, by, 6, height * 0.03 * rough, seed + k)[1:]; k += 1
        return out
    Lp = edge(cx - half, base_y, cx - 10, top, 0)
    sh = shoulder or (cx + half * 0.35, top + height * 0.16)
    Rp = edge(cx - 10, top, sh[0], sh[1], 10) + edge(sh[0], sh[1], cx + half, base_y, 20)[1:]
    d = poly(Lp + Rp[1:]) + ' Z'
    defs = (f_mountain(pref + 'M', seed, rock, dome=40, kd=0.75, kr=0.45, scale=30) + f_snow(pref + 'S', seed, snow_thr)
            + f'<linearGradient id="{pref}Alt" gradientUnits="userSpaceOnUse" x1="0" y1="{top:.0f}" x2="0" y2="{base_y}"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            + (deep_tint(pref + 'T', 130, H, ('#0e4a70', 0.45), ('#05223a', 0.6), ('#000306', 0.85)) if underwater else
               grad(pref + 'T', [(0, '#cfe0ec', 0), (0.6, '#cfe0ec', 0.1), (1, '#dfeaf2', 0.6)])))
    body = (f'<g id="{gid}"><path d="{d}" fill="#000" filter="url(#{pref}M)"/><path d="{d}" fill="url(#{pref}Alt)" filter="url(#{pref}S)"/>'
            f'<path d="{d}" fill="url(#{pref}T)"/></g>')
    return body, defs, top


def clouds_band(gid, x, y, w, h, seed=41, op=0.8):
    return (f'<g id="{gid}" opacity="{op}" mask="url(#{gid}M)"><rect x="{x}" y="{y}" width="{w}" height="{h}" filter="url(#{gid}F)"/></g>',
            f_clouds(gid + 'F', seed, '0.004 0.016', 1.2, 3)
            + f'<filter id="{gid}B" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="40"/></filter>'
            + f'<mask id="{gid}M" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><rect x="{x+60}" y="{y+60}" width="{w-120}" height="{h-120}" rx="40" fill="#fff" filter="url(#{gid}B)"/></mask>')


def climbers(gid, pts, seed=3, scale=1.0):
    """Цепочка альпинистов в ярких куртках (мелкий план: фигурки 14–20 px)."""
    rnd = random.Random(seed); out = ''
    cols = ['#ff5a2a', '#ffd23a', '#2a8cff', '#e8312f', '#28c76f', '#ff8a00']
    for x, y in pts:
        s = scale * rnd.uniform(0.85, 1.1); c = rnd.choice(cols)
        out += (f'<g transform="translate({x:.0f},{y:.0f}) scale({s:.2f})"><ellipse cx="0" cy="1" rx="6" ry="2" fill="#000" opacity="0.3"/>'
                f'<path d="M-3,0 L-2,-9 M3,0 L2,-9" stroke="#1d2228" stroke-width="2.6"/><rect x="-4.5" y="-19" width="9" height="11" rx="3" fill="{c}"/>'
                f'<rect x="-6" y="-18" width="4" height="8" rx="1.5" fill="#20252b"/><circle cx="0" cy="-22" r="3.2" fill="#2b2f33"/></g>')
    return f'<g id="{gid}">{out}</g>'


# ===================== РАЗРЕЗЫ =====================
def section_bg(sc, surf=130, sky=True):
    sc.L('00_water', f'<g id="water-column">' + (f'<rect width="{W}" height="{surf}" fill="url(#skyS)"/>' if sky else '')
         + f'<rect y="{surf}" width="{W}" height="{H-surf}" fill="url(#colG)"/>'
         f'<path d="M0,{surf} ' + ' '.join(f'L{x},{surf + 3*math.sin(x/37):.1f}' for x in range(0, W + 1, 20)) + '" fill="none" stroke="#e9f7ff" stroke-width="3" opacity="0.8"/></g>',
         grad('skyS', [(0, '#7fb3d9', 1), (1, '#d8e9f3', 1)]) + grad('colG', [(0, '#3aa0d0', 1), (0.06, '#1a6c9c', 1), (0.3, '#0a3656', 1), (0.65, '#041a2c', 1), (1, '#01070e', 1)]))
    sc.L('05_light-rays', '<g id="light-rays" style="mix-blend-mode:screen">' + ''.join(
        f'<polygon points="{x-50},{surf} {x+50},{surf} {x+200},{surf+520} {x-120},{surf+520}" fill="url(#rayS)" filter="url(#b30)"/>' for x in (300, 760, 1240, 1640)) + '</g>',
        grad('rayS', [(0, '#d9f1ff', 0.3), (1, '#d9f1ff', 0)]) + f_blur('b30', 30))


def trench_pts(cx, yb, ys, half_top=430, half_bot=40, seed=1, rough=1.0):
    return (jag(cx - 960, ys + 10, cx - half_top, ys, 5, 18 * rough, seed)
            + jag(cx - half_top, ys, cx - half_bot, yb, 7, 40 * rough, seed + 1)[1:]
            + jag(cx - half_bot, yb, cx + half_bot, yb, 3, 4 * rough, seed + 2)[1:]
            + jag(cx + half_bot, yb, cx + half_top, ys + 20, 7, 40 * rough, seed + 3)[1:]
            + jag(cx + half_top, ys + 20, cx + 960, ys, 5, 18 * rough, seed + 4)[1:])


# ===================== ОБЪЕКТЫ =====================
def place(gid, x, y, s, inner, rot=0, flip=False):
    fx = f' scale(-1,1)' if flip else ''
    r = f' rotate({rot})' if rot else ''
    return f'<g id="{gid}"><g transform="translate({x},{y}){r} scale({s}){fx}">{inner}</g></g>'


HULL = 'M-360,-40 C-360,-110 -300,-140 -200,-140 L260,-140 C340,-140 400,-90 400,-10 L400,60 C400,110 360,130 300,130 L-300,130 C-345,130 -360,100 -360,60 Z'
def sub_defs():
    return (grad('hullG', [(0, '#c4ccd3', 1), (0.25, '#e2e7ec', 1), (0.6, '#7e8992', 1), (1, '#262b30', 1)])
            + grad('hullShade', [(0, '#000', 0.7), (0.45, '#000', 0.15), (0.85, '#000', 0), (1, '#000', 0.2)], x2=1, y2=0)
            + grad('foamG', [(0, '#e08a3c', 1), (0.5, '#b8561a', 1), (1, '#5e2608', 1)])
            + grad('metalDark', [(0, '#5c636a', 1), (0.5, '#2c3035', 1), (1, '#121416', 1)])
            + grad('sphereG', [(0, '#c4ccd3', 1), (1, '#3a4148', 1)], kind='radial', cx=0.35, cy=0.3, r=0.8)
            + grad('portG', [(0, '#4a98c8', 1), (0.6, '#0e3452', 1), (1, '#03111c', 1)], kind='radial', cx=0.4, cy=0.35, r=0.7)
            + f_rock('hullTex', 77, '0.05', 2, 300, 50, '#ffffff') + GLOW)

def submersible(gid, x, y, s=1.0, flip=False):
    b = (
        '<rect x="-330" y="150" width="620" height="18" rx="9" fill="url(#metalDark)"/>'
        '<rect x="-260" y="100" width="14" height="60" fill="url(#metalDark)"/><rect x="200" y="100" width="14" height="60" fill="url(#metalDark)"/>'
        f'<path d="{HULL}" fill="url(#hullG)"/><path d="{HULL}" fill="#000" filter="url(#hullTex)" opacity="0.35" style="mix-blend-mode:multiply"/><path d="{HULL}" fill="url(#hullShade)"/>'
        '<path d="M-300,-140 C-300,-185 -260,-200 -200,-200 L230,-200 C290,-200 320,-180 320,-140 Z" fill="url(#foamG)"/>'
        '<path d="M-330,-140 L-390,-260 L-300,-260 L-250,-140 Z" fill="url(#foamG)"/><path d="M-330,-140 L-390,-260 L-300,-260 L-250,-140 Z" fill="#000" opacity="0.35"/>'
        '<circle cx="300" cy="10" r="78" fill="url(#sphereG)"/><circle cx="300" cy="10" r="78" fill="none" stroke="#3c434a" stroke-width="10"/>'
        '<circle cx="300" cy="10" r="46" fill="url(#portG)"/><ellipse cx="284" cy="-6" rx="14" ry="8" fill="#fff" opacity="0.45"/>'
        '<path d="M-200,-60 L200,-60 M-200,40 L200,40 M-40,-140 L-40,130" stroke="#000" stroke-opacity="0.22" stroke-width="3"/>'
        '<rect x="-410" y="-30" width="70" height="70" rx="12" fill="url(#metalDark)"/><circle cx="-412" cy="5" r="30" fill="#0a0c0e"/>'
        + ''.join(f'<rect x="{lx-26}" y="{ly-14}" width="52" height="28" rx="6" fill="#1d2024"/><circle cx="{lx+22}" cy="{ly}" r="11" fill="#fffbe8" filter="url(#glow)"/>'
                  for lx, ly in ((360, -150), (380, 120), (180, -170))))
    return place(gid, x, y, s, b, flip=flip)


def trieste(gid, x, y, s=1.0):
    """Батискаф «Триест»: длинный поплавок с бензином, снизу стальная сфера (вид сбоку)."""
    b = ('<path d="M-560,-60 C-560,-140 -480,-170 -380,-170 L420,-170 C520,-170 580,-130 600,-60 C580,10 520,40 420,40 L-380,40 C-480,40 -560,10 -560,-60 Z" fill="url(#floatG)"/>'
         '<path d="M-560,-60 C-560,-140 -480,-170 -380,-170 L420,-170 C520,-170 580,-130 600,-60 C580,10 520,40 420,40 L-380,40 C-480,40 -560,10 -560,-60 Z" fill="#000" filter="url(#hullTex)" opacity="0.4" style="mix-blend-mode:multiply"/>'
         '<path d="M-470,-120 L520,-120" stroke="#fff" stroke-opacity="0.25" stroke-width="5"/>'
         + ''.join(f'<path d="M{xx},-170 L{xx},40" stroke="#000" stroke-opacity="0.18" stroke-width="3"/>' for xx in range(-380, 460, 120))
         + '<rect x="-80" y="-250" width="200" height="82" rx="8" fill="url(#metalDark)"/><rect x="-40" y="-300" width="18" height="52" fill="#2a2f35"/>'
         '<rect x="-180" y="40" width="70" height="90" fill="url(#metalDark)"/><rect x="200" y="40" width="70" height="90" fill="url(#metalDark)"/>'
         '<rect x="-20" y="40" width="80" height="40" fill="url(#metalDark)"/>'
         '<circle cx="20" cy="190" r="110" fill="url(#sphereSteel)"/><circle cx="20" cy="190" r="110" fill="#000" filter="url(#hullTex)" opacity="0.4" style="mix-blend-mode:multiply"/>'
         '<circle cx="118" cy="190" r="18" fill="url(#portG)"/><circle cx="118" cy="190" r="24" fill="none" stroke="#2a2f35" stroke-width="8"/>'
         '<path d="M-60,110 L100,110" stroke="#000" stroke-opacity="0.3" stroke-width="4"/>'
         '<text x="0" y="-60" font-family="Inter, Arial, sans-serif" font-size="56" font-weight="800" fill="#1d2833" opacity="0.7" text-anchor="middle" letter-spacing="8">TRIESTE</text>')
    return place(gid, x, y, s, b)

def trieste_defs():
    return (grad('floatG', [(0, '#e9eef2', 1), (0.3, '#c9d3db', 1), (0.7, '#7d8a96', 1), (1, '#2c343c', 1)])
            + grad('sphereSteel', [(0, '#a7b0b8', 1), (0.6, '#4a535c', 1), (1, '#15191d', 1)], kind='radial', cx=0.35, cy=0.3, r=0.75) + sub_defs())


def snailfish(gid, x, y, s=1.0, rot=0, flip=False):
    """Хадальный морской слизень: крупная округлая голова, тело сужается в длинный хвост с непрерывным плавником,
    полупрозрачная розово-белая «желейная» кожа, маленький тёмный глаз, просвечивают печень и хорда."""
    body = ('M-300,0 C-300,-82 -238,-122 -150,-120 C-62,-116 20,-92 100,-62 C200,-30 320,-14 470,-4 L476,4 '
            'C320,16 200,40 100,66 C20,92 -60,110 -150,110 C-240,110 -300,80 -300,0 Z')
    fin_d = 'M-120,-118 C0,-150 160,-90 300,-30 C380,-12 440,-6 480,-2 L470,-4 C320,-14 200,-30 100,-58 C20,-88 -60,-112 -120,-116 Z'
    fin_v = 'M-80,106 C40,140 180,90 300,34 C380,14 440,8 480,4 L470,6 C320,18 200,42 100,66 C20,92 -40,104 -80,104 Z'
    b = (f'<path d="{fin_d}" fill="#f6dcd8" opacity="0.45"/><path d="{fin_v}" fill="#f6dcd8" opacity="0.42"/>'
         f'<path d="{body}" fill="url(#snG)"/>'
         f'<path d="{body}" fill="#000" filter="url(#gelTex)" opacity="0.12" style="mix-blend-mode:multiply"/>'
         '<ellipse cx="-110" cy="20" rx="110" ry="52" fill="#d98c86" opacity="0.35"/>'          # печень/органы
         '<path d="M-210,-6 C-60,-4 120,-2 460,0" stroke="#e8b0ac" stroke-opacity="0.45" stroke-width="5" fill="none"/>'
         '<path d="M-190,30 C-150,110 -110,160 -70,190 C-110,130 -130,80 -140,40 Z" fill="#fbe6e4" opacity="0.4"/>'  # грудной плавник
         '<path d="M-260,-60 C-170,-100 -40,-90 100,-52" stroke="#ffffff" stroke-opacity="0.3" stroke-width="8" fill="none"/>'
         '<circle cx="-222" cy="-34" r="11" fill="#20161a" opacity="0.8"/><circle cx="-225" cy="-37" r="2.5" fill="#fff" opacity="0.5"/>'
         '<path d="M-298,14 C-282,24 -258,26 -238,20" stroke="#c98a8a" stroke-width="3" fill="none"/>')
    return place(gid, x, y, s, b, rot, flip)

def snail_defs():
    return (grad('snG', [(0, '#fff3f1', 0.92), (0.45, '#f2c8c4', 0.82), (1, '#c98a88', 0.85)])
            + '<filter id="gelTex" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.03 0.06" numOctaves="3" seed="4"/>'
              '<feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1.4 -0.5"/><feComposite in2="SourceAlpha" operator="in"/></filter>')


def amphipod(gid, x, y, s=1.0, rot=0, flip=False):
    """Гигантский амфипод (бокоплав), вид сбоку: дугой изогнутое тело из пластин, ножки, усики. Длина ≈ 600 ед."""
    C = (0, 230); R1, R2 = 320, 215; n = 13
    ang = [math.radians(165 - 150 * i / n) for i in range(n + 1)]
    P = lambda a, r: (C[0] + r * math.cos(a), C[1] - r * math.sin(a))
    segs = ''
    for i in range(n):
        a0, a1 = ang[i], ang[i + 1] - 0.02
        d0, d1, v1, v0 = P(a0, R1 + 6 * math.sin(i)), P(a1, R1), P(a1, R2 - 30), P(a0, R2 - 30)
        segs += (f'<path d="M{d0[0]:.0f},{d0[1]:.0f} Q{P((a0+a1)/2, R1+14)[0]:.0f},{P((a0+a1)/2, R1+14)[1]:.0f} {d1[0]:.0f},{d1[1]:.0f} L{v1[0]:.0f},{v1[1]:.0f} '
                 f'Q{P((a0+a1)/2, R2-50)[0]:.0f},{P((a0+a1)/2, R2-50)[1]:.0f} {v0[0]:.0f},{v0[1]:.0f} Z" fill="url(#ampG)" stroke="#8a6a4e" stroke-opacity="0.55" stroke-width="3"/>')
        if 1 <= i <= 7:   # боковые (коксальные) пластины
            m = P((a0 + a1) / 2, R2 - 30)
            segs += f'<ellipse cx="{m[0]:.0f}" cy="{m[1]+22:.0f}" rx="24" ry="34" fill="url(#ampG)" stroke="#8a6a4e" stroke-opacity="0.5" stroke-width="2"/>'
    legs = ''
    for i in range(2, 11):
        m = P((ang[i] + ang[i + 1]) / 2, R2 - 40)
        legs += f'<path d="M{m[0]:.0f},{m[1]:.0f} l{-10 + i*2},50 l{14 - i*3},55" stroke="#cdb196" stroke-width="7" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
    h = P(ang[0], (R1 + R2) / 2)
    b = (legs + segs
         + f'<ellipse cx="{h[0]-20:.0f}" cy="{h[1]+10:.0f}" rx="52" ry="60" fill="url(#ampG)" stroke="#8a6a4e" stroke-opacity="0.55" stroke-width="3"/>'
         + f'<path d="M{h[0]-50:.0f},{h[1]-20:.0f} C{h[0]-140:.0f},{h[1]-90:.0f} {h[0]-220:.0f},{h[1]-90:.0f} {h[0]-300:.0f},{h[1]-40:.0f} M{h[0]-55:.0f},{h[1]:.0f} C{h[0]-150:.0f},{h[1]+10:.0f} {h[0]-230:.0f},{h[1]+60:.0f} {h[0]-290:.0f},{h[1]+120:.0f}" stroke="#cdb196" stroke-width="6" fill="none"/>'
         + f'<ellipse cx="{h[0]-34:.0f}" cy="{h[1]-6:.0f}" rx="10" ry="16" fill="#6a3a2a" opacity="0.45"/>'
         + ''.join(f'<path d="M{P(ang[-1], R1-40)[0]:.0f},{P(ang[-1], R1-40)[1]:.0f} l{30 + k*10},{40 + k*25}" stroke="#cdb196" stroke-width="8" stroke-linecap="round"/>' for k in range(3)))
    return place(gid, x, y, s, f'<g transform="translate(0,-130)">{b}</g>', rot, flip)

def amph_defs():
    return grad('ampG', [(0, '#fff8ee', 0.95), (0.45, '#ead6bd', 0.92), (1, '#a8805e', 0.95)])


def whale_carcass(gid, x, y, s=1.0, rot=0, skeleton=False):
    """Туша горбатого кита (≈ 40 т), вид сбоку; skeleton=True — объеденный скелет."""
    body = ('M-620,0 C-600,-90 -480,-150 -300,-160 C-60,-170 200,-140 380,-90 C460,-66 520,-40 560,-20 '
            'L640,-70 L700,-60 L660,0 L700,60 L640,70 L560,20 C500,50 440,70 360,90 C160,140 -120,160 -340,140 C-500,126 -620,90 -620,0 Z')
    if not skeleton:
        b = (f'<path d="{body}" fill="url(#whG)"/>'
             f'<path d="{body}" fill="url(#whBelly)"/>'                                        # светлое брюхо (противотень)
             f'<path d="{body}" fill="#000" filter="url(#whTex)" opacity="0.45" style="mix-blend-mode:multiply"/>'
             + ''.join(f'<path d="M{-580 + i*10},{40 + i*9} C{-420 + i*8},{80 + i*8} {-260 + i*10},{100 + i*7} {-120 + i*12},{110 + i*6}" stroke="#e8e2da" stroke-opacity="0.22" stroke-width="3" fill="none"/>' for i in range(7))
             + '<path d="M-300,-150 C-60,-170 200,-140 380,-90" stroke="#9fb4c6" stroke-opacity="0.35" stroke-width="6" fill="none"/>'   # блик спины
             + '<path d="M-200,80 C-140,180 -60,240 20,260 C-40,190 -80,130 -100,90 Z" fill="url(#whFin)"/>'
             + '<circle cx="-470" cy="-10" r="7" fill="#0c0e10"/>'
             + '<path d="M-610,20 C-540,40 -500,40 -460,30" stroke="#1a1f24" stroke-width="4" fill="none"/>')
    else:
        verts = ''.join(f'<rect x="{-420 + i*44}" y="{-20 - 8*math.sin(i/3)}" width="34" height="30" rx="8" fill="url(#boneG)"/>' for i in range(24))
        ribs = ''.join(f'<path d="M{-300 + i*46},{-10} C{-320 + i*46},70 {-300 + i*48},130 {-270 + i*46},150" stroke="url(#boneG)" stroke-width="12" fill="none" stroke-linecap="round"/>' for i in range(12))
        b = ('<path d="M-440,-36 C-500,-44 -620,-26 -720,-4 C-620,14 -500,30 -440,38 Z" fill="url(#boneG)"/>'          # череп-рострум
             '<path d="M-430,-30 C-410,-50 -380,-40 -390,0 C-380,40 -410,50 -430,36 Z" fill="url(#boneG)"/>'
             '<path d="M-720,12 C-620,60 -500,64 -430,48" stroke="url(#boneG)" stroke-width="14" fill="none" stroke-linecap="round"/>'   # нижняя челюсть
             + ribs + verts)
    return place(gid, x, y, s, b, rot)

def whale_defs():
    return (grad('whG', [(0, '#4a5560', 1), (0.5, '#2a323a', 1), (1, '#14181c', 1)])
            + grad('whBelly', [(0, '#000', 0), (0.55, '#000', 0), (0.8, '#d8d4cc', 0.35), (1, '#e8e4dc', 0.55)])
            + grad('whFin', [(0, '#c9ccd0', 1), (1, '#3a4148', 1)], x2=1, y2=1)
            + grad('boneG', [(0, '#f6efe0', 1), (1, '#bdb09a', 1)])
            + f_rock('whTex', 21, '0.05 0.02', 4, 300, 45, '#ffffff'))


def plastic_bag(gid, x, y, s=1.0, rot=0):
    d = 'M-120,-160 L-60,-200 L-40,-150 L40,-150 L60,-200 L120,-160 L110,40 C120,120 60,170 0,160 C-70,170 -120,120 -110,40 Z'
    b = (f'<path d="{d}" fill="url(#bagG)" opacity="0.75"/><path d="{d}" fill="none" stroke="#ffffff" stroke-opacity="0.6" stroke-width="2"/>'
         '<path d="M-80,-120 C-60,-20 -90,60 -60,140 M20,-140 C40,-40 10,60 40,150 M70,-110 C90,0 60,80 80,130" stroke="#ffffff" stroke-opacity="0.35" stroke-width="3" fill="none"/>'
         '<g fill="#5f8f3a" opacity="0.6">' + ''.join(f'<circle cx="{random.Random(i).uniform(-100, 100):.0f}" cy="{random.Random(i+50).uniform(-100, 150):.0f}" r="{random.Random(i+9).uniform(3, 9):.0f}"/>' for i in range(30)) + '</g>')
    return place(gid, x, y, s, b, rot)

def bag_defs():
    return grad('bagG', [(0, '#f4f7f9', 0.7), (1, '#c9d6de', 0.5)], x2=1, y2=1)


def speedometer(gid, cx, cy, r, frac, ticks_lbl=None, unit='', value=''):
    a0, a1 = 210, -30
    t = ''
    for i in range(0, 11):
        a = math.radians(a0 - (a0 - a1) * i / 10)
        t += f'<line x1="{cx + r*0.8*math.cos(a):.1f}" y1="{cy - r*0.8*math.sin(a):.1f}" x2="{cx + r*0.92*math.cos(a):.1f}" y2="{cy - r*0.92*math.sin(a):.1f}" stroke="#e8eef2" stroke-width="{5 if i % 2 == 0 else 2}"/>'
        if ticks_lbl and i % 2 == 0:
            rt = r * 0.64
            t += text(f'{cx + rt*math.cos(a):.0f}', f'{cy - rt*math.sin(a) + 10:.0f}', ticks_lbl[i // 2], r * 0.11, '#cfe6f4', 700)
    an = a0 - (a0 - a1) * frac
    needle = (f'<g id="{gid}-needle"><g transform="translate({cx},{cy}) rotate({-an:.1f})"><path d="M0,-{r*0.04:.0f} L{r*0.86:.0f},0 L0,{r*0.04:.0f} Z" fill="#ff4a2a" filter="url(#glow)"/>'
              f'<circle r="{r*0.08:.0f}" fill="#20252b" stroke="#9aa3ab" stroke-width="3"/></g></g>')
    return (f'<g id="{gid}"><circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#spdG)" stroke="url(#bezelS)" stroke-width="{r*0.08:.0f}"/>{t}'
            + text(cx, cy + r * 0.45, value, r * 0.2, '#ffffff', 800) + text(cx, cy + r * 0.62, unit, r * 0.09, '#9fd3f0', 600) + f'</g>{needle}')

def spd_defs():
    return (grad('spdG', [(0, '#1b232c', 1), (1, '#05080b', 1)], kind='radial', cx=0.5, cy=0.4, r=0.7)
            + grad('bezelS', [(0, '#f3f5f7', 1), (0.5, '#5d666e', 1), (1, '#c9d0d6', 1)], x2=1, y2=1) + GLOW)


def archive_frame(gid, x, y, w, h, title, sub=''):
    """Рамка под архивный кадр (подставляется монтажёром), внутри — тонированная плёнка-заглушка."""
    return (f'<g id="{gid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#141414"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#000" filter="url(#filmGrainA)" opacity="0.9"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#e8e2d2" stroke-opacity="0.5" stroke-width="3"/>'
            + ''.join(f'<rect x="{x - 34}" y="{y + 20 + i*60}" width="20" height="34" rx="4" fill="#e8e2d2" opacity="0.25"/><rect x="{x + w + 14}" y="{y + 20 + i*60}" width="20" height="34" rx="4" fill="#e8e2d2" opacity="0.25"/>' for i in range(int(h / 60)))
            + text(x + w / 2, y + h / 2 - 10, 'АРХИВ', 28, '#e8e2d2', 700, 'middle', 'opacity="0.55" letter-spacing="6"')
            + text(x + w / 2, y + h / 2 + 34, title, 34, '#ffffff', 800) + (text(x + w / 2, y + h / 2 + 74, sub, 24, '#cfc8b8', 600) if sub else '') + '</g>')

def archive_defs():
    return ('<filter id="filmGrainA" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.7" numOctaves="2" seed="5"/>'
            '<feColorMatrix type="matrix" values="0 0 0 0 0.55  0 0 0 0 0.53  0 0 0 0 0.5  0 0 0 0.7 0"/></filter>')


def plume(gid, x, base, top, w0, w1, seed=9, color=(0.12, 0.1, 0.09), op=1.0):
    """Столб дыма/пепла: шумовая фактура, расширяется кверху."""
    d = f'M{x-w0},{base} C{x-w0},{base*0.6+top*0.4} {x-w1*0.7},{top+60} {x-w1},{top} L{x+w1},{top} C{x+w1*0.7},{top+60} {x+w0},{base*0.6+top*0.4} {x+w0},{base} Z'
    r, g, b = color
    defs = (f'<filter id="{gid}F" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency="0.01 0.006" numOctaves="6" seed="{seed}"/>'
            f'<feColorMatrix type="matrix" values="0 0 0 0 {r}  0 0 0 0 {g}  0 0 0 0 {b}  2.4 0 0 0 -0.7"/><feComposite in2="SourceGraphic" operator="in"/></filter>'
            + grad(gid + 'M', [(0, '#fff', 0.7), (1, '#fff', 1)]))
    return f'<g id="{gid}" opacity="{op}"><path d="{d}" fill="url(#{gid}M)" filter="url(#{gid}F)"/></g>', defs


def lightning(seed, x, y, length=220):
    rnd = random.Random(seed); pts = jag(x, y, x + rnd.uniform(-80, 80), y + length, 5, 30, seed)
    return f'<path d="{poly(pts)}" stroke="#eaf3ff" stroke-width="3" fill="none" filter="url(#glow)"/>'


# ===================== ТЕКТОНИКА =====================
def subduction(sc, fire=0.0, slab_label=True, magma=False, quake=False):
    """Разрез зоны субдукции: вода, океаническая плита (слева) ныряет под плиту Тонга (справа), мантия.
    fire 0…1 — яркость трения на контакте плит."""
    SEA, TR = 250, 430
    sc.L('00_sky', f'<g id="sky"><rect width="{W}" height="{SEA}" fill="url(#skyT)"/></g>', grad('skyT', [(0, '#0f1f33', 1), (1, '#4f7396', 1)]))
    mantle = f'M0,400 L1920,400 L1920,1080 L0,1080 Z'
    sc.L('05_mantle', f'<g id="mantle"><path d="{mantle}" fill="url(#mantG)"/><path d="{mantle}" fill="#000" filter="url(#mantTex)" opacity="0.55" style="mix-blend-mode:multiply"/></g>',
         grad('mantG', [(0, '#7a2a10', 1), (0.5, '#c2491a', 1), (1, '#ff9a3a', 1)])
         + '<filter id="mantTex" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.004 0.008" numOctaves="5" seed="8"/>'
           '<feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.6 0 0 0 -0.4"/><feComposite in2="SourceAlpha" operator="in"/></filter>')
    sc.L('10_water', f'<g id="ocean"><path d="M0,{SEA} L1920,{SEA} L1920,560 L1010,{TR+20} L900,{TR} L0,380 Z" fill="url(#seaT)"/>'
         f'<path d="M0,{SEA} ' + ' '.join(f'L{x},{SEA + 3*math.sin(x/37):.1f}' for x in range(0, W + 1, 20)) + '" stroke="#e9f7ff" stroke-width="3" fill="none"/></g>',
         grad('seaT', [(0, '#2a8fc0', 1), (1, '#062236', 1)]))
    # океаническая плита: горизонтально, затем изгиб вниз под правую плиту
    slab = 'M0,380 L860,410 C960,420 1060,470 1180,560 L1700,1080 L1460,1080 L1060,690 C980,620 900,560 760,540 L0,520 Z'
    over = f'M1920,560 L1010,{TR+20} C1080,480 1160,520 1220,560 C1320,610 1400,640 1500,650 L1920,650 Z'
    sc.L('20_pacific-plate', f'<g id="pacific-plate"><path d="{slab}" fill="#000" filter="url(#pRock)"/><path d="{slab}" fill="url(#slabShade)"/>'
         '<path d="M0,380 L860,410 C960,420 1060,470 1180,560 L1700,1080" stroke="#d9c7b2" stroke-opacity="0.35" stroke-width="3" fill="none"/></g>',
         f_mountain('pRock', 41, '#5c5a58', az=250, el=40, dome=30, kd=0.4, kr=0.6, scale=22, light='#e8e0d8')
         + grad('slabShade', [(0, '#000', 0), (0.6, '#000', 0.15), (1, '#3a0d00', 0.55)]))
    sc.L('30_tonga-plate', f'<g id="tonga-plate"><path d="{over}" fill="#000" filter="url(#oRock)"/><path d="{over}" fill="url(#overShade)"/>'
         f'<path d="M1010,{TR+20} C1080,480 1160,520 1220,560 C1320,610 1400,640 1500,650" stroke="#d9c7b2" stroke-opacity="0.35" stroke-width="3" fill="none"/></g>',
         f_mountain('oRock', 43, '#6b5d50', az=250, el=40, dome=30, kd=0.4, kr=0.6, scale=22, light='#e8e0d8') + grad('overShade', [(0, '#000', 0), (1, '#000', 0.3)]))
    if fire > 0:
        sc.L('40_friction', f'<g id="friction" style="mix-blend-mode:screen" opacity="{fire}"><path d="M1010,{TR+30} C1080,490 1160,530 1220,570 C1320,620 1400,650 1500,660" stroke="#ff7a2a" stroke-width="26" fill="none" filter="url(#b14f)"/>'
             f'<path d="M1010,{TR+30} C1080,490 1160,530 1220,570 C1320,620 1400,650 1500,660" stroke="#ffe0a0" stroke-width="5" fill="none"/></g>', f_blur('b14f', 14))
    if magma:
        blobs = ''.join(f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r*1.3:.0f}" fill="url(#magG)"/>' for x, y, r in ((1380, 760, 40), (1460, 620, 30), (1520, 470, 22)))
        sc.L('45_magma', f'<g id="magma-rise" style="mix-blend-mode:screen">{blobs}<path d="M1380,760 C1420,640 1480,540 1540,300" stroke="#ff8a2a" stroke-width="10" fill="none" opacity="0.7" filter="url(#b14f)"/></g>'
             f'<g id="volcano"><path d="M1400,640 L1525,{SEA+40} L1565,{SEA+40} L1700,650 Z" fill="#000" filter="url(#oRock)"/><path d="M1400,640 L1525,{SEA+40} L1565,{SEA+40} L1700,650 Z" fill="#2a1a12" opacity="0.4"/><ellipse cx="1545" cy="{SEA+40}" rx="22" ry="8" fill="#ff8a2a" filter="url(#glow)"/></g>',
             grad('magG', [(0, '#fff0b0', 1), (0.5, '#ff8a2a', 0.9), (1, '#c23a10', 0)], kind='radial', cx=0.5, cy=0.5, r=0.5) + f_blur('b14f', 14) + GLOW)
    if quake:
        rings = ''.join(f'<circle cx="1220" cy="570" r="{r}" fill="none" stroke="#ffd27a" stroke-width="{6 - i}" opacity="{0.8 - i*0.15:.2f}"/>' for i, r in enumerate((60, 130, 210, 300, 400)))
        sc.L('50_quake', f'<g id="quake-waves">{rings}</g><g id="hypocenter"><circle cx="1220" cy="570" r="14" fill="#fff" filter="url(#glow)"/></g>', GLOW)


def grinding_rocks(sc, glow=1.0, cracks=0):
    """Крупный план: две каменные массы трутся по диагональному шву; шов светится, сыплются искры."""
    top = 'M0,0 L1920,0 L1920,300 L0,820 Z'
    bot = 'M0,860 L1920,340 L1920,1080 L0,1080 Z'
    sc.L('00_dark', f'<g id="dark"><rect width="{W}" height="{H}" fill="#050302"/></g>')
    sc.L('10_upper-rock', f'<g id="upper-rock"><path d="{top}" fill="#000" filter="url(#uR)"/><path d="{top}" fill="url(#uShade)"/></g>',
         f_mountain('uR', 61, '#5a4e46', az=260, el=35, dome=60, kd=0.3, kr=0.7, scale=30, light='#ffc89a') + grad('uShade', [(0, '#000', 0.6), (1, '#3a0d00', 0.2)]))
    sc.L('20_lower-rock', f'<g id="lower-rock"><path d="{bot}" fill="#000" filter="url(#lR)"/><path d="{bot}" fill="url(#lShade)"/></g>',
         f_mountain('lR', 62, '#4e4640', az=80, el=35, dome=60, kd=0.3, kr=0.7, scale=30, light='#ffc89a') + grad('lShade', [(0, '#3a0d00', 0.2), (1, '#000', 0.7)]))
    seam = 'M0,840 L1920,320'
    cr = ''
    rnd = random.Random(4)
    for i in range(cracks):
        x0 = rnd.uniform(100, 1800); y0 = 840 - (840 - 320) * x0 / 1920
        pts = jag(x0, y0, x0 + rnd.uniform(-200, 200), y0 + rnd.choice([-1, 1]) * rnd.uniform(120, 320), 5, 25, 50 + i)
        cr += f'<path d="{poly(pts)}" stroke="#ffb066" stroke-width="{rnd.uniform(2, 5):.1f}" fill="none" filter="url(#glowS)"/>'
    sc.L('30_seam', f'<g id="seam" style="mix-blend-mode:screen" opacity="{glow}"><path d="{seam}" stroke="#ff5a1a" stroke-width="60" filter="url(#b30s)"/>'
         f'<path d="{seam}" stroke="#ffd08a" stroke-width="8" filter="url(#glowS)"/></g><g id="stress-cracks">{cr}</g>'
         f'<g id="sparks">' + particles(120, 7, (200, 300, 1800, 860), 2.5, '#ffc070', 0.9) + '</g>',
         f_blur('b30s', 30) + '<filter id="glowS" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')


def volcano_cone(gid, cx, base, h, w, seed, vent=True):
    d = poly(jag(cx - w, base, cx - w * 0.12, base - h, 5, h * 0.06, seed) + [(cx + w * 0.12, base - h)] + jag(cx + w * 0.12, base - h, cx + w, base, 5, h * 0.06, seed + 1)) + ' Z'
    out = f'<g id="{gid}"><path d="{d}" fill="#000" filter="url(#vR)"/><path d="{d}" fill="url(#vShade)"/>'
    if vent:
        out += (f'<ellipse cx="{cx}" cy="{base-h}" rx="{w*0.14:.0f}" ry="{h*0.04:.0f}" fill="#ffb050" filter="url(#glow)"/>'
                f'<path d="M{cx-w*0.05:.0f},{base-h+4} L{cx-w*0.2:.0f},{base-h*0.55:.0f}" stroke="#ff7a2a" stroke-width="5" filter="url(#glow)"/>')
    return out + '</g>'

def volcano_defs():
    return (f_mountain('vR', 71, '#3a3330', az=250, el=45, dome=30, kd=0.5, kr=0.5, scale=24, light='#ffcfa0')
            + grad('vShade', [(0, '#3a0d00', 0.1), (1, '#000', 0.65)]) + GLOW)


def eruption_column(gid, x, base, top, w0=60, w1=520, seed=21, night=False):
    """Мощный эруптивный столб с грибовидным «зонтиком» (клубы пепла) и раскалённым основанием."""
    col, cd = billows(gid + '-col', x, base, x, top + 60, w0 * 2, w1 * 0.5, seed, 'night' if night else 'ash', umbrella=w1)
    body = (f'<g id="{gid}">{col}<ellipse cx="{x}" cy="{base-10}" rx="{w0*2.5}" ry="{w0*0.7}" fill="#ff7a2a" opacity="0.55" filter="url(#glow)"/></g>')
    return body, cd + GLOW


def billows(gid, x0, y0, x1, y1, w0, w1, seed=1, tone='ash', n=None, op=1.0, umbrella=0, ps=1.0, disk=0):
    """Клубящееся облако (пепел/пар/муть) из перекрывающихся «пухлых» клубов с объёмным светом.
    Ось от (x0,y0) к (x1,y1), ширина w0→w1. umbrella>0 — грибовидная шляпа такой ширины наверху."""
    rnd = random.Random(seed)
    pal = {'ash': ('#e8e2da', '#8a827a', '#2a2622'), 'steam': ('#ffffff', '#d6dde2', '#8a959e'),
           'night': ('#5a5462', '#2a2630', '#0c0a10'), 'mud': ('#b8a48a', '#6a5a48', '#2a2018'), 'dark': ('#6a625a', '#3a3430', '#141210')}[tone]
    L = math.hypot(x1 - x0, y1 - y0); n = n or int(L / 18) + 20
    puffs = []
    for i in range(n):
        t = (i / n) ** 0.9
        w = w0 + (w1 - w0) * t
        cx = x0 + (x1 - x0) * t + rnd.uniform(-0.5, 0.5) * w; cy = y0 + (y1 - y0) * t + rnd.uniform(-0.3, 0.3) * w
        puffs.append((cx, cy, rnd.uniform(0.22, 0.62) * w * ps))
    if disk:   # вид сверху: клубы в круге радиуса disk
        puffs = []
        for i in range(n):
            a = rnd.uniform(0, 2 * math.pi); rr = disk * math.sqrt(rnd.uniform(0, 1))
            puffs.append((x0 + rr * math.cos(a), y0 + rr * math.sin(a), rnd.uniform(0.12, 0.22) * disk * (1.3 - rr / disk * 0.6)))
    if umbrella:
        for i in range(70):
            a = rnd.uniform(0, 1); cx = x1 + (a - 0.5) * umbrella * 2 * rnd.uniform(0.6, 1)
            cy = y1 + 40 - 80 * math.cos((a - 0.5) * math.pi) + rnd.uniform(-20, 30)
            puffs.append((cx, cy, rnd.uniform(0.07, 0.13) * umbrella))
    puffs.sort(key=lambda p: -p[1])     # нижние раньше → верхние перекрывают
    body = ''.join(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r:.0f}" fill="url(#{gid}P)"/>' for cx, cy, r in puffs)
    defs = (f'<radialGradient id="{gid}P" cx="0.38" cy="0.32" r="0.7"><stop offset="0" stop-color="{pal[0]}"/><stop offset="0.55" stop-color="{pal[1]}"/>'
            f'<stop offset="0.95" stop-color="{pal[2]}"/><stop offset="1" stop-color="{pal[2]}" stop-opacity="0"/></radialGradient>'
            f'<filter id="{gid}N" x="-10%" y="-10%" width="120%" height="120%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="4" seed="{seed}" result="n"/>'
            f'<feDisplacementMap in="SourceGraphic" in2="n" scale="26" xChannelSelector="R" yChannelSelector="G" result="d"/>'
            f'<feTurbulence type="fractalNoise" baseFrequency="0.09" numOctaves="3" seed="{seed+1}" result="n2"/>'
            f'<feColorMatrix in="n2" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 0.5 -0.15" result="sh"/>'
            f'<feComposite in="sh" in2="d" operator="in" result="shd"/><feMerge><feMergeNode in="d"/><feMergeNode in="shd"/></feMerge></filter>')
    return f'<g id="{gid}" opacity="{op}" filter="url(#{gid}N)">{body}</g>', defs


def sepia_bg(sc):
    sc.L('00_sepia', f'<g id="sepia"><rect width="{W}" height="{H}" fill="url(#sep)"/><rect width="{W}" height="{H}" fill="#000" filter="url(#filmGrainA)" opacity="0.35"/></g>',
         grad('sep', [(0, '#3a2e22', 1), (1, '#0f0b08', 1)], kind='radial', cx=0.5, cy=0.45, r=0.8) + archive_defs())


def newspaper(gid, x, y, w, h, headline, sub, big=True, rot=0, seed=1):
    rnd = random.Random(seed)
    cols = ''.join(f'<rect x="{x + 30 + c*(w-60)/3:.0f}" y="{y + h*0.5 + r*16:.0f}" width="{(w-60)/3 - 20:.0f}" height="6" fill="#3a352c" opacity="{rnd.uniform(0.35, 0.6):.2f}"/>'
                   for c in range(3) for r in range(int(h * 0.45 / 16)))
    return (f'<g id="{gid}"><g transform="rotate({rot} {x + w/2} {y + h/2})"><rect x="{x+10}" y="{y+14}" width="{w}" height="{h}" fill="#000" opacity="0.5" filter="url(#b12n)"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#paperG)"/><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#000" filter="url(#paperTex)" opacity="0.25" style="mix-blend-mode:multiply"/>'
            + text(x + w / 2, y + 60, 'ВЕЧЕРНИЙ ВЕСТНИК', 36, '#1a1712', 800, 'middle', 'letter-spacing="6"')
            + f'<line x1="{x+20}" y1="{y+80}" x2="{x+w-20}" y2="{y+80}" stroke="#1a1712" stroke-width="3"/>'
            + text(x + w / 2, y + (170 if big else 140), headline, (64 if big else 34), '#14110c', 800)
            + text(x + w / 2, y + (230 if big else 180), sub, 28, '#3a352c', 600) + cols + '</g></g>')

def paper_defs():
    return (grad('paperG', [(0, '#efe6d0', 1), (1, '#d2c6a8', 1)], x2=1, y2=1) + f_blur('b12n', 12)
            + '<filter id="paperTex" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.6" numOctaves="3" seed="3"/>'
              '<feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 -0.3"/><feComposite in2="SourceAlpha" operator="in"/></filter>')


def money_stack(gid, x, base, n, w=240):
    out = ''
    for i in range(n):
        y = base - (i + 1) * 26
        out += (f'<rect x="{x}" y="{y}" width="{w}" height="24" rx="3" fill="url(#billG)" stroke="#2e4a2a" stroke-width="1.5"/>'
                f'<rect x="{x + w*0.4:.0f}" y="{y}" width="{w*0.2:.0f}" height="24" fill="#e9e2c8" opacity="0.85"/>')
    return f'<g id="{gid}">{out}</g>'

def money_defs():
    return grad('billG', [(0, '#a9c79a', 1), (0.5, '#7fa070', 1), (1, '#4e6e44', 1)])


def rocket(gid, x, base, h=520):
    w = h * 0.12
    b = (f'<path d="M{x-w},{base} L{x-w},{base-h*0.75} C{x-w},{base-h*0.9} {x},{base-h} {x},{base-h} C{x},{base-h} {x+w},{base-h*0.9} {x+w},{base-h*0.75} L{x+w},{base} Z" fill="url(#rktG)"/>'
         f'<rect x="{x-w}" y="{base-h*0.5:.0f}" width="{2*w:.0f}" height="{h*0.06:.0f}" fill="#1d1d1d"/>'
         f'<path d="M{x-w},{base-h*0.12:.0f} L{x-w*2.2:.0f},{base} L{x-w},{base} Z M{x+w},{base-h*0.12:.0f} L{x+w*2.2:.0f},{base} L{x+w},{base} Z" fill="#3a3a3a"/>')
    return f'<g id="{gid}">{b}</g>'

def rocket_defs():
    return grad('rktG', [(0, '#5a5a5a', 1), (0.35, '#f2f2f2', 1), (0.7, '#b9b9b9', 1), (1, '#3a3a3a', 1)], x2=1, y2=0)


def sputnik(gid, cx, cy, r=70):
    ant = ''.join(f'<path d="M{cx - r*0.5*s:.0f},{cy + r*0.3:.0f} L{cx - r*3.2*s:.0f},{cy + r*(1.6 + 0.5*k):.0f}" stroke="#d8dde2" stroke-width="3"/>' for s in (1, -1) for k in (0, 1))
    return f'<g id="{gid}">{ant}<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#spkG)"/><ellipse cx="{cx - r*0.35:.0f}" cy="{cy - r*0.4:.0f}" rx="{r*0.3:.0f}" ry="{r*0.18:.0f}" fill="#fff" opacity="0.7"/></g>'

def sputnik_defs():
    return grad('spkG', [(0, '#ffffff', 1), (0.35, '#c9ced3', 1), (0.8, '#5a636b', 1), (1, '#1c2024', 1)], kind='radial', cx=0.35, cy=0.3, r=0.75)


def ship(gid, x, wl, s=1.0, crane=True):
    b = ('<path d="M-520,0 L-480,70 L470,70 L560,-10 Z" fill="url(#shipG)"/><rect x="-420" y="-70" width="300" height="70" fill="#d8dde2"/>'
         '<rect x="-400" y="-130" width="160" height="60" fill="#c9ced3"/>' + ''.join(f'<rect x="{-390 + i*30}" y="-115" width="18" height="14" fill="#2a3a4a"/>' for i in range(5))
         + ('<path d="M200,0 L260,-320 L520,-260" stroke="#c9b26a" stroke-width="14" fill="none"/><path d="M500,-262 L500,40" stroke="#222" stroke-width="3"/>' if crane else ''))
    return place(gid, x, wl, s, b)

def ship_defs():
    return grad('shipG', [(0, '#3a4a5a', 1), (1, '#121a22', 1)])


def porthole(gid, cx, cy, r, inner='', crack=False):
    """Иллюминатор изнутри аппарата: толстое кольцо, стекло, (опц.) трещины."""
    cr = ''
    if crack:
        rnd = random.Random(3)
        for i in range(9):
            a = rnd.uniform(0, 2 * math.pi)
            pts = jag(cx + r * 0.1 * math.cos(a), cy + r * 0.1 * math.sin(a), cx + r * 0.95 * math.cos(a + rnd.uniform(-0.3, 0.3)), cy + r * 0.95 * math.sin(a + rnd.uniform(-0.3, 0.3)), 4, r * 0.06, 20 + i)
            cr += f'<path d="{poly(pts)}" stroke="#eaf6ff" stroke-width="{rnd.uniform(1.5, 3.5):.1f}" fill="none" opacity="0.9"/>'
    return (f'<g id="{gid}"><circle cx="{cx}" cy="{cy}" r="{r*1.35:.0f}" fill="url(#ringG)"/>'
            + ''.join(f'<circle cx="{cx + r*1.2*math.cos(a):.0f}" cy="{cy + r*1.2*math.sin(a):.0f}" r="{r*0.05:.0f}" fill="url(#boltG)"/>' for a in [k * math.pi / 6 for k in range(12)])
            + f'<clipPath id="{gid}C"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath><g clip-path="url(#{gid}C)">{inner}</g>'
            + f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#glassP)"/>{cr}'
            + f'<ellipse cx="{cx - r*0.4:.0f}" cy="{cy - r*0.45:.0f}" rx="{r*0.3:.0f}" ry="{r*0.12:.0f}" fill="#fff" opacity="0.25" transform="rotate(-35 {cx - r*0.4:.0f} {cy - r*0.45:.0f})"/></g>')

def porthole_defs():
    return (grad('ringG', [(0, '#5a636b', 1), (0.7, '#2a2f34', 1), (1, '#0c0e10', 1)], kind='radial', cx=0.4, cy=0.35, r=0.7)
            + grad('boltG', [(0, '#d8dde2', 1), (1, '#3a4047', 1)], kind='radial', cx=0.35, cy=0.3, r=0.7)
            + grad('glassP', [(0, '#ffffff', 0), (0.8, '#bfe6ff', 0.05), (1, '#000', 0.6)], kind='radial', cx=0.5, cy=0.5, r=0.5))


def moon(gid, cx, cy, r):
    rnd = random.Random(7); cr = ''
    for i in range(40):
        a = rnd.uniform(0, 2 * math.pi); d = r * math.sqrt(rnd.uniform(0, 0.85)); cr_r = rnd.uniform(0.02, 0.09) * r
        x, y = cx + d * math.cos(a), cy + d * math.sin(a)
        cr += (f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{cr_r:.0f}" fill="#000" opacity="0.09"/>'
               f'<path d="M{x - cr_r*0.9:.0f},{y + cr_r*0.3:.0f} A{cr_r:.0f},{cr_r:.0f} 0 0 0 {x + cr_r*0.6:.0f},{y + cr_r*0.8:.0f}" stroke="#fff" stroke-opacity="0.22" stroke-width="2" fill="none"/>')
    return (f'<g id="{gid}"><circle cx="{cx}" cy="{cy}" r="{r}" fill="#000" filter="url(#moonTex)"/><g clip-path="url(#{gid}C)">{cr}</g><clipPath id="{gid}C"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#moonShade)"/></g>')

def moon_defs():
    return ('<filter id="moonTex" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">'
            '<feTurbulence type="fractalNoise" baseFrequency="0.012" numOctaves="6" seed="17" result="n"/>'
            '<feDiffuseLighting in="n" surfaceScale="3" diffuseConstant="1.4" lighting-color="#f4f2ec" result="l"><feDistantLight azimuth="200" elevation="50"/></feDiffuseLighting>'
            '<feTurbulence type="fractalNoise" baseFrequency="0.004" numOctaves="3" seed="18" result="m"/>'
            '<feColorMatrix in="m" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -1.4 0 0 0 1.2" result="mare"/>'
            '<feComposite in="l" in2="mare" operator="arithmetic" k1="0.6" k2="0.55" k4="0.08"/><feComposite in2="SourceAlpha" operator="in"/></filter>'
            + grad('moonShade', [(0, '#000', 0), (0.55, '#000', 0.05), (1, '#000', 0.85)], kind='radial', cx=0.35, cy=0.35, r=0.75))


def plane(gid, x, y, s=1.0):
    """Винтовой самолёт 1950-х, вид сбоку (обобщённый)."""
    b = ('<path d="M-420,0 C-420,-40 -360,-60 -260,-60 L300,-50 C380,-48 430,-30 440,0 C430,30 380,40 300,40 L-260,40 C-360,40 -420,30 -420,0 Z" fill="url(#plG)"/>'
         '<path d="M-380,-50 L-430,-170 L-360,-170 L-300,-55 Z" fill="url(#plG)"/>'
         '<path d="M-60,10 L60,10 L300,90 L230,90 Z" fill="url(#plG)" opacity="0.9"/>'
         + ''.join(f'<rect x="{-220 + i*60}" y="-38" width="30" height="22" rx="6" fill="#1c2630"/>' for i in range(8))
         + '<rect x="440" y="-6" width="12" height="12" fill="#333"/><ellipse cx="452" cy="0" rx="8" ry="70" fill="#555" opacity="0.6"/>'
         '<path d="M-100,40 L-110,110 M180,40 L190,110" stroke="#2a2a2a" stroke-width="10"/><circle cx="-110" cy="118" r="18" fill="#111"/><circle cx="190" cy="118" r="18" fill="#111"/>')
    return place(gid, x, y, s, b)

def plane_defs():
    return grad('plG', [(0, '#dfe3e6', 1), (0.4, '#a9b0b6', 1), (1, '#4a5056', 1)])


def tv_set(gid, x, y, w, h, inner):
    return (f'<g id="{gid}"><rect x="{x-30}" y="{y-30}" width="{w+60}" height="{h+60}" rx="30" fill="url(#tvWood)"/>'
            f'<clipPath id="{gid}C"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="40"/></clipPath><g clip-path="url(#{gid}C)">{inner}'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#000" filter="url(#filmGrainA)" opacity="0.35"/>'
            + ''.join(f'<rect x="{x}" y="{y + i*6}" width="{w}" height="2" fill="#000" opacity="0.09"/>' for i in range(int(h / 6))) + '</g>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="40" fill="url(#tvGlass)"/>'
            f'<path d="M{x + w*0.3},{y+h+30} L{x + w*0.25},{y+h+120} M{x + w*0.7},{y+h+30} L{x + w*0.75},{y+h+120}" stroke="#2a1a10" stroke-width="12"/></g>')

def tv_defs():
    return (grad('tvWood', [(0, '#7a4a26', 1), (1, '#3a2010', 1)], x2=1, y2=1) + archive_defs()
            + grad('tvGlass', [(0, '#fff', 0.15), (0.4, '#fff', 0), (1, '#000', 0.45)], kind='radial', cx=0.35, cy=0.3, r=0.8))
