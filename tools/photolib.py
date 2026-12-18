"""Фотореалистичные материалы на чистом SVG (feTurbulence / feDiffuseLighting): камень, горы, снег, суша, облака, Земля из космоса.
Земля использует tools/geo/globe.js (нужен один раз: npm install --prefix tools/geo)."""
import json, math, random, subprocess, os
_HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1920, 1080
FONT = 'Inter, Arial, sans-serif'


def svg(body, defs=''):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<defs>{defs}</defs>{body}</svg>')


def text(x, y, s, size=40, fill='#fff', weight=700, anchor='middle', extra=''):
    return f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'


def grad(id_, stops, x2=0, y2=1, kind='linear', **kw):
    st = ''.join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops)
    if kind == 'linear':
        return f'<linearGradient id="{id_}" x1="0" y1="0" x2="{x2}" y2="{y2}">{st}</linearGradient>'
    a = ' '.join(f'{k}="{v}"' for k, v in kw.items())
    return f'<radialGradient id="{id_}" {a}>{st}</radialGradient>'


# ---------- фильтры-материалы ----------
def f_rock(id_, seed=3, freq='0.018', scale=5, az=315, el=38, light='#e8eef2'):
    """Рельефный камень: шум → диффузный свет → умножение на цвет заливки."""
    return (f'<filter id="{id_}" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">'
            f'<feTurbulence type="fractalNoise" baseFrequency="{freq}" numOctaves="6" seed="{seed}" result="n"/>'
            f'<feDiffuseLighting in="n" surfaceScale="{scale}" diffuseConstant="1.15" lighting-color="{light}" result="l">'
            f'<feDistantLight azimuth="{az}" elevation="{el}"/></feDiffuseLighting>'
            f'<feComposite in="l" in2="SourceGraphic" operator="arithmetic" k1="1.25" k2="0" k3="0" k4="0" result="m"/>'
            f'<feComposite in="m" in2="SourceAlpha" operator="in"/></filter>')


def f_land(id_, seed=7):
    """Суша со спутника: пятна зелени/пустынь + рельеф."""
    return (f'<filter id="{id_}" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">'
            f'<feTurbulence type="fractalNoise" baseFrequency="0.012" numOctaves="5" seed="{seed}" result="n"/>'
            '<feColorMatrix in="n" type="matrix" values="0.75 0 0 0 0.08  0.45 0 0 0 0.2  0.28 0 0 0 0.1  0 0 0 0 1" result="c"/>'
            f'<feTurbulence type="fractalNoise" baseFrequency="0.045" numOctaves="4" seed="{seed+1}" result="n2"/>'
            '<feDiffuseLighting in="n2" surfaceScale="2.2" diffuseConstant="1.05" lighting-color="#ffffff" result="l"><feDistantLight azimuth="300" elevation="45"/></feDiffuseLighting>'
            '<feComposite in="c" in2="l" operator="arithmetic" k1="1.25" k2="0" k3="0" k4="0" result="m"/>'
            '<feComposite in="m" in2="SourceAlpha" operator="in"/></filter>')


def f_clouds(id_, seed=11, freq='0.0045 0.009', cover=1.1, soft=2.6):
    return (f'<filter id="{id_}" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">'
            f'<feTurbulence type="fractalNoise" baseFrequency="{freq}" numOctaves="6" seed="{seed}" result="n"/>'
            f'<feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  {soft} 0 0 0 -{cover}"/></filter>')


def f_ocean(id_, seed=5):
    return (f'<filter id="{id_}" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">'
            f'<feTurbulence type="fractalNoise" baseFrequency="0.008" numOctaves="4" seed="{seed}" result="n"/>'
            '<feColorMatrix in="n" type="matrix" values="0 0 0 0 0.05  0 0 0 0 0.25  0 0 0 0 0.45  0.9 0 0 0 -0.25"/></filter>')


def f_blur(id_, s):
    return f'<filter id="{id_}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="{s}"/></filter>'


def f_grain(id_, op=0.06):
    """Плёночное зерно для реализма (накладывается сверху)."""
    return (f'<filter id="{id_}" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="2"/>'
            f'<feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 {op} 0"/></filter>')


# ---------- частицы ----------
def particles(n, seed, box, rmax=2.4, color='#d8f0ff', op=0.6, blur_id=None):
    rnd = random.Random(seed); x0, y0, x1, y1 = box
    c = ''.join(f'<circle cx="{rnd.uniform(x0, x1):.0f}" cy="{rnd.uniform(y0, y1):.0f}" r="{rnd.uniform(0.6, rmax):.1f}" fill="{color}" opacity="{rnd.uniform(0.2, 1)*op:.2f}"/>' for _ in range(n))
    f = f' filter="url(#{blur_id})"' if blur_id else ''
    return f'<g{f}>{c}</g>'


def stars(n, seed, op=0.8):
    rnd = random.Random(seed)
    return ''.join(f'<circle cx="{rnd.uniform(0, W):.0f}" cy="{rnd.uniform(0, H):.0f}" r="{rnd.uniform(0.3, 1.5):.2f}" fill="#fff" opacity="{rnd.uniform(0.2, 1)*op:.2f}"/>' for _ in range(n))


# ---------- Земля ----------
def globe_paths(lon, lat, sc, cx=960, cy=540, extra=None):
    """extra: {'имя': {'line'|'poly': [[lon,lat],…]} | {'pt': [lon,lat]} | {'circle': [lon,lat,радиус°]}} → пути/точки в ответе."""
    args = ['node', os.path.join(_HERE, 'geo', 'globe.js'), str(lon), str(lat), str(sc), str(cx), str(cy)] + ([json.dumps(extra)] if extra else [])
    out = subprocess.check_output(args, cwd=os.path.join(_HERE, 'geo'))
    return json.loads(out)


def earth(lon, lat, sc, cx=960, cy=540, sun=(-0.55, -0.45), clouds_seed=11, extra=None):
    """Возвращает (defs, слои{имя: body}) фотореалистичной Земли."""
    g = globe_paths(lon, lat, sc, cx, cy, extra)
    sx, sy = sun
    defs = (f'<clipPath id="disc"><circle cx="{cx}" cy="{cy}" r="{sc}"/></clipPath>'
            + grad('oceanG', [(0, '#1d6fa3', 1), (0.55, '#0b3a66', 1), (1, '#04152b', 1)], kind='radial', cx=0.5 + sx * 0.35, cy=0.5 + sy * 0.35, r=0.75)
            + f_ocean('oceanTex') + f_land('landTex') + f_clouds('cloudTex', clouds_seed) + f_blur('b6', 6) + f_blur('b18', 18) + f_blur('b2', 1.2)
            + grad('nightG', [(0, '#000', 0), (0.45, '#000', 0), (0.8, '#000', 0.75), (1, '#000', 0.95)], kind='radial', cx=0.5 + sx * 0.6, cy=0.5 + sy * 0.6, r=0.95, fx=0.5 + sx * 0.6, fy=0.5 + sy * 0.6)
            + grad('glintG', [(0, '#ffffff', 0.55), (0.3, '#cfe9ff', 0.18), (1, '#cfe9ff', 0)], kind='radial', cx=0.5, cy=0.5, r=0.5)
            + grad('atmoG', [(0.86, '#6fc3ff', 0), (0.93, '#6fc3ff', 0.55), (0.97, '#bfe6ff', 0.25), (1, '#6fc3ff', 0)], kind='radial', cx=0.5, cy=0.5, r=0.5)
            + grad('limbG', [(0.82, '#9fd8ff', 0), (1, '#9fd8ff', 0.35)], kind='radial', cx=0.5, cy=0.5, r=0.5))
    R = sc
    layers = {
        '10_ocean': (f'<g id="ocean"><circle cx="{cx}" cy="{cy}" r="{R}" fill="url(#oceanG)"/>'
                     f'<g clip-path="url(#disc)"><rect x="{cx-R}" y="{cy-R}" width="{2*R}" height="{2*R}" filter="url(#oceanTex)"/></g>'
                     f'<path d="{g["grat"]}" fill="none" stroke="#7fc3ee" stroke-width="0.6" stroke-opacity="0.08"/></g>'),
        '20_land': (f'<g id="land"><path d="{g["land"]}" fill="#000" filter="url(#landTex)"/>'
                    f'<path d="{g["land"]}" fill="none" stroke="#e8f4ff" stroke-width="0.6" stroke-opacity="0.15"/></g>'),
        '30_clouds': (f'<g id="clouds" clip-path="url(#disc)" opacity="0.85"><rect x="{cx-R}" y="{cy-R}" width="{2*R}" height="{2*R}" filter="url(#cloudTex)"/></g>'),
        '40_light': (f'<g id="sunlight"><circle cx="{cx + sx*R*0.45:.0f}" cy="{cy + sy*R*0.45:.0f}" r="{R*0.35:.0f}" fill="url(#glintG)" style="mix-blend-mode:screen"/>'
                     f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="url(#limbG)"/>'
                     f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="url(#nightG)"/></g>'),
        '50_atmosphere': (f'<g id="atmosphere"><circle cx="{cx}" cy="{cy}" r="{R*1.08:.0f}" fill="url(#atmoG)" filter="url(#b6)"/>'
                          f'<circle cx="{cx}" cy="{cy}" r="{R+1}" fill="none" stroke="#9fdcff" stroke-width="3" stroke-opacity="0.55" filter="url(#b2)"/></g>'),
    }
    return defs, layers, g


# ---------- рельеф ----------
def jag(x0, y0, x1, y1, n, amp, seed):
    """Неровная линия (горный хребет / кромка скалы) методом сдвига середины."""
    rnd = random.Random(seed); pts = [(x0, y0), (x1, y1)]
    a = amp
    for _ in range(n):
        new = [pts[0]]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            mx, my = (ax + bx) / 2, (ay + by) / 2
            dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy) or 1
            off = rnd.uniform(-a, a)
            new += [(mx - dy / L * off, my + dx / L * off), (bx, by)]
        pts = new; a *= 0.55
    return pts


def poly(pts):
    return 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)


# ---------- гора / скала с настоящей картой высот ----------
def f_mountain(id_, seed=7, rock='#7a6d62', az=215, el=28, dome=70, kd=0.75, kr=0.45, scale=38, light='#fff4e6'):
    """Высота = размытая форма (купол) + рёбра турбулентности → feDiffuseLighting × цвет породы."""
    return (f'<filter id="{id_}" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">'
            f'<feGaussianBlur in="SourceAlpha" stdDeviation="{dome}" result="dome"/>'
            f'<feTurbulence type="turbulence" baseFrequency="0.016 0.005" numOctaves="7" seed="{seed}" result="t"/>'
            '<feColorMatrix in="t" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -1.6 0 0 0 1" result="ridges"/>'
            f'<feComposite in="dome" in2="ridges" operator="arithmetic" k1="0" k2="{kd}" k3="{kr}" k4="0" result="hgt"/>'
            f'<feDiffuseLighting in="hgt" surfaceScale="{scale}" diffuseConstant="1.25" lighting-color="{light}" result="lit"><feDistantLight azimuth="{az}" elevation="{el}"/></feDiffuseLighting>'
            f'<feFlood flood-color="{rock}"/><feComposite in2="lit" operator="arithmetic" k1="1.35"/>'
            '<feComposite in2="SourceAlpha" operator="in"/></filter>')


def f_snow(id_, seed=7, thr=1.0, az=215, el=28, light='#ffffff'):
    """Снег: заливка фигуры вертикальным градиентом альфы («высота над уровнем»).
    Снег лежит там, где высота + гребни > порога; освещён рельефом тех же гребней."""
    return (f'<filter id="{id_}" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">'
            f'<feTurbulence type="turbulence" baseFrequency="0.016 0.005" numOctaves="7" seed="{seed}" result="t"/>'
            '<feColorMatrix in="t" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -1.6 0 0 0 1" result="ridges"/>'
            f'<feDiffuseLighting in="ridges" surfaceScale="22" diffuseConstant="1.15" lighting-color="{light}" result="lit"><feDistantLight azimuth="{az}" elevation="{el+8}"/></feDiffuseLighting>'
            '<feColorMatrix in="t" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -4 0 0 0 1" result="crest"/>'
            f'<feComposite in="SourceAlpha" in2="crest" operator="arithmetic" k1="1.4" k2="2.6" k4="-{thr}" result="sm"/>'
            '<feFlood flood-color="#f2f6fb"/><feComposite in2="lit" operator="arithmetic" k1="1.1"/>'
            '<feComposite in2="sm" operator="in"/></filter>')
