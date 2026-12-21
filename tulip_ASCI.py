import math
import random
import time

# Bouquet de tulipes en ASCII, rendu en 3D, uniquement avec la bibliotheque standard.
#
#   python tulip_3d.py            ouvre la fenetre
#
# Comment ca marche :
#   1. on construit des nuages de points (tulipes, tiges, feuilles, ruban, petites fleurs)
#   2. a chaque image on les tourne, on les projette et on garde le plus proche (z-buffer)
#   3. chaque groupe de 2x4 points devient un caractere, avec sa couleur

K = 1                    # finesse des points

SX, SY = 2, 4            # points par caractere (largeur, hauteur)
DIST = 9.0               # distance de la camera
HALF = 2.62              # demi-hauteur visible
CENTER_Y = 0.25
AMBIENT = 0.62
RAMP = " .'`:;-~=+*xo%#&8@"
LIGHT = (-0.55, 0.62, -0.56)      # lumiere principale (repere camera)
FILL = (0.75, 0.10, -0.45)        # lumiere d'appoint, a droite


# ---------- petits outils ----------
def normalize(v):
    m = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if m == 0:
        return (0.0, 0.0, 0.0)
    return (v[0] / m, v[1] / m, v[2] / m)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def mix(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def smooth(a, b, x):
    t = (x - a) / (b - a)
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def point_and_normal(f, u, v, ref):
    # f(u, v) donne un point ; la normale vient de deux petits decalages
    p = f(u, v)
    pu = f(u + 0.001, v)
    pv = f(u, v + 0.001)
    n = normalize(cross(sub(pu, p), sub(pv, p)))
    if dot(n, ref) < 0:
        n = (-n[0], -n[1], -n[2])
    return p, n


# ---------- couleurs des tulipes ----------
FOOT = (0.96, 0.89, 0.67)                          # pied creme
ANTHER, PISTIL = (0.36, 0.24, 0.16), (0.87, 0.85, 0.52)


def rgb(*c):
    return (c[0] / 255, c[1] / 255, c[2] / 255)


# (bord pale, couleur du petale, coeur fonce) : meme recette que tulip_bouquet.py
HUES = [
    (rgb(255, 230, 226), rgb(246, 112, 146), rgb(206, 30, 86)),     # 0 rose
    (rgb(255, 200, 190), rgb(236, 60, 60), rgb(160, 10, 30)),       # 1 rouge
    (rgb(255, 248, 200), rgb(255, 208, 70), rgb(240, 150, 20)),     # 2 jaune
    (rgb(255, 224, 180), rgb(255, 140, 50), rgb(210, 70, 10)),      # 3 orange
    (rgb(240, 226, 250), rgb(170, 110, 220), rgb(100, 30, 150)),    # 4 violet
    (rgb(255, 255, 248), rgb(250, 236, 236), rgb(214, 232, 196)),   # 5 blanc
    (rgb(255, 236, 220), rgb(255, 130, 110), rgb(220, 60, 60)),     # 6 corail
    (rgb(240, 190, 200), rgb(150, 20, 60), rgb(80, 0, 30)),         # 7 bordeaux
    (rgb(255, 244, 240), rgb(255, 176, 196), rgb(236, 100, 140)),   # 8 rose clair
    (rgb(255, 240, 250), rgb(200, 60, 160), rgb(120, 10, 90)),      # 9 pourpre
    (rgb(255, 240, 180), rgb(255, 190, 50), rgb(220, 30, 30)),      # 10 jaune et rouge
    (rgb(255, 240, 225), rgb(255, 160, 130), rgb(230, 90, 80)),     # 11 saumon
    (rgb(255, 225, 240), rgb(236, 60, 160), rgb(170, 10, 110)),     # 12 fuchsia
    (rgb(255, 250, 235), rgb(255, 235, 190), rgb(240, 200, 130)),   # 13 creme
]
NU, NV = 24, 20          # nombre de nuances (longueur, largeur)
WAVE = 1.3


def make_ramp(hue):
    pale, mid, deep = HUES[hue]
    ramp = []
    for outer in (1, 0):
        for iu in range(NU):
            s = iu / (NU - 1)
            for iv in range(NV):
                u = iv / (NV - 1)                                               # 0 = milieu du petale, 1 = bord
                border = 0.70 + 0.07 * math.sin(17 * s + WAVE) + 0.05 * math.sin(31 * s + 2 * WAVE) - 0.30 * smooth(0.55, 1.0, s)
                flame = 1 - smooth(border - 0.22, border + 0.20, u)
                c = mix(pale, mid, flame * (0.55 + 0.45 * (1 - smooth(0.6, 1.0, s))))
                heart = math.exp(-(u / (0.48 - 0.22 * s)) ** 2) * (1 - smooth(0.40, 0.98, s))
                c = mix(c, deep, min(1.0, 0.72 * heart))
                vein = (0.5 + 0.5 * math.cos(u * 14 * (1 - 0.2 * s) + 0.5 * math.sin(5 * s + WAVE))) ** 3
                c = mix(c, deep, 0.30 * vein * flame)
                c = mix(c, pale, 0.35 * math.exp(-(u / 0.07) ** 2) * (1 - smooth(0.5, 0.95, s)) * smooth(0.1, 0.3, s))
                c = mix(c, FOOT, 0.80 * (1 - smooth(0.02, 0.13, s)))
                if outer:
                    c = mix(c, (0.62, 0.78, 0.45), 0.55 * (1 - smooth(0.0, 0.16, s)))      # pied un peu vert
                if not outer:
                    k = 0.92 - 0.34 * smooth(0.35, 0.95, u) * (1 - smooth(0.70, 0.98, s))
                    c = (c[0] * k, c[1] * k, c[2] * k)
                ramp.append(c)
    ramp.append(ANTHER)
    ramp.append(PISTIL)
    return ramp


RAMPS = [make_ramp(h) for h in range(len(HUES))]


# ---------- forme d'une tulipe (axe = y, pied en 0) ----------
HEIGHT, WIDTH = 1.15, 1.08
CLOSED = (0.04, 0.25, 0.35, 0.27, 0.08)               # rayon selon la hauteur (0, .14, .42, .75, 1)
OPENED = (0.04, 0.29, 0.43, 0.41, 0.35)
KNOTS = (0.0, 0.14, 0.42, 0.75, 1.0)


def profile(table, s):
    for i in range(4):
        if s <= KNOTS[i + 1]:
            t = (s - KNOTS[i]) / (KNOTS[i + 1] - KNOTS[i])
            t = t * t * (3 - 2 * t)
            return table[i] + (table[i + 1] - table[i]) * t
    return table[4]


def radius(u, o):
    # tulipe en coupe : ventre rond, le haut se referme ou s'ouvre selon o
    return (profile(CLOSED, u) + o * 0.9 * (profile(OPENED, u) - profile(CLOSED, u))) * WIDTH


def petal_width(u):
    # contour arrondi du petale (comme tulip_bouquet.py)
    return math.sin(math.pi * (0.15 + 0.62 * u)) ** 0.65 * max(0.0, 1 - u ** 6) ** 0.55


def petal_point(phi, outer, o, u, v, pv=(1.0, 0.0, 0.0, 0.0)):
    tall, turn, lean, wave = pv
    layer = 1.07 if outer else 0.90
    angle = phi + turn + v * 1.30 * petal_width(u)
    r = radius(u, o) * (layer + 0.06 * v - 0.07 * v * v) + 0.05 * o * (1 - v * v) * u ** 5
    r += lean * o * u ** 2
    r += (0.020 * math.exp(-(v / 0.10) ** 2) + 0.010 * math.cos(v * 11)) * math.sin(math.pi * u)   # nervure du milieu et sillons
    r += 0.012 * math.sin(5 * v + wave) * abs(v) * u ** 4                                          # bord ondule
    y = HEIGHT * tall * u * (1.0 if outer else 1.04) - 0.035 * o * u ** 6
    y -= 0.03 * u ** 6 * (0.5 + 0.5 * math.sin(7 * v + wave))                                       # bout du petale irregulier
    return (r * math.cos(angle), y, r * math.sin(angle))


LEVELS = 14
HEAD_CACHE = {}


def head_points(level, var=0):
    # points d'une tulipe pour un niveau d'ouverture (calcules une seule fois)
    if (level, var) in HEAD_CACHE:
        return HEAD_CACHE[level, var]
    rnd = random.Random(31 * var + 5)
    o = level / (LEVELS - 1)
    pts = []
    for k in range(6):
        outer = (k % 2 == 0)
        phi = k * math.tau / 6
        ref = (math.cos(phi), 0.0, math.sin(phi))
        pv = (rnd.uniform(0.93, 1.06), rnd.uniform(-0.10, 0.10), rnd.uniform(-0.03, 0.05), rnd.uniform(0, math.tau))

        def f(u, v):
            return petal_point(phi, outer, o, u, v, pv)

        rows = 26 * K
        for i in range(rows):
            u = 0.02 + 0.965 * i / (rows - 1)
            nv = max(2, int(20 * K * (0.3 + 0.7 * petal_width(u)) + 0.5))
            for j in range(nv):
                v = -1 + 2 * (j + 0.5) / nv
                p, n = point_and_normal(f, u, v, ref)
                ci = min(NU - 1, int(u * NU)) * NV + min(NV - 1, int(abs(v) * NV))
                if not outer:
                    ci += NU * NV
                ao = 0.88 + 0.12 * smooth(0.0, 0.55, u)
                pts.append((p[0], p[1], p[2], n[0], n[1], n[2], ci, ao, k, u * u))
    # pistil et etamines au centre
    for j in range(7):
        ang = math.tau * j / 6
        ox, oz = (0.0, 0.0) if j == 6 else (0.13 * math.cos(ang), 0.13 * math.sin(ang))
        tall = 0.46 if j == 6 else 0.50
        rad = 0.05 if j == 6 else 0.02
        for i in range(8 * K):
            t = i / (8 * K - 1)
            for w in range(4 * K):
                b = math.tau * w / (4 * K)
                px = ox * (0.4 + 0.75 * t) + rad * math.cos(b)
                pz = oz * (0.4 + 0.75 * t) + rad * math.sin(b)
                pts.append((px, 0.04 + tall * t * HEIGHT / 1.15, pz, math.cos(b), 0.0, math.sin(b),
                            2 * NU * NV + (1 if (j == 6 or t < 0.45) else 0), 0.8, 6, 0.0))
    HEAD_CACHE[level, var] = pts
    return pts


# ---------- decor fixe : ruban et feuilles ----------
Y_BIND = -0.85          # hauteur du ruban autour des tiges
R_BIND = 0.17           # rayon du paquet de tiges
PINK = (0.98, 0.50, 0.66)
DARK_PINK = (0.80, 0.26, 0.44)
STATIC = []        # (x, y, z, nx, ny, nz, r, g, b, une_face)


def add(p, n, c, one_side):
    STATIC.append((p[0], p[1], p[2], n[0], n[1], n[2], c[0], c[1], c[2], one_side))


def build_ribbon():
    # bande autour des tiges
    count = 70 * K
    width = 8 * K
    for i in range(count):
        a = math.tau * i / count
        for w in range(width):
            y = Y_BIND + (w - (width - 1) / 2) * 0.24 / width
            r = R_BIND + 0.012
            n = (math.cos(a), 0.0, math.sin(a))
            c = mix(DARK_PINK, PINK, w / (width - 1))
            add((r * math.cos(a), y, r * math.sin(a)), n, c, 1)
    bz = -(R_BIND + 0.05)
    # noeud
    for i in range(8 * K):
        for j in range(14 * K):
            th = math.pi * (i + 0.5) / (8 * K)
            ph = math.tau * j / (14 * K)
            n = (math.sin(th) * math.cos(ph), math.cos(th), -abs(math.sin(th) * math.sin(ph)) - 0.15)
            p = (0.09 * n[0], Y_BIND + 0.08 * n[1], bz + 0.07 * n[2])
            add(p, normalize(n), mix(DARK_PINK, PINK, 0.5 + 0.5 * n[1]), 0)
    # deux boucles
    for side in (-1, 1):
        ang = side * 0.35
        ca, sa = math.cos(ang), math.sin(ang)
        rings = 3 * K
        for ring in range(rings):
            scale = 0.78 + 0.22 * ring / (rings - 1)
            for i in range(60 * K):
                th = math.tau * i / (60 * K)
                ex = 0.26 * scale * math.cos(th)
                ey = 0.15 * scale * math.sin(th)
                x = ex * ca - ey * sa + side * 0.28
                y = ex * sa + ey * ca + 0.05
                n = normalize((ex * 0.8 * side, ey * 0.8, -1.0))
                c = mix(DARK_PINK, PINK, ring / (rings - 1) * (0.5 + 0.5 * math.cos(th)))
                add((x, Y_BIND + y, bz - 0.02 - 0.02 * ring / K), n, c, 0)
    # deux pans qui pendent
    for side in (-1, 1):
        steps = 50 * K
        width = 7 * K
        for k in range(steps):
            s = k / (steps - 1)
            cx = side * (0.04 + 0.16 * s * s)
            y = Y_BIND - 0.05 - 0.75 * s
            for w in range(width):
                x = cx + (w - (width - 1) / 2) * 0.12 / width
                z = bz - 0.02 + 0.04 * math.sin(s * 3 + side)
                n = normalize((0.3 * side * s, 0.0, -1.0))
                add((x, y, z), n, mix(DARK_PINK, PINK, 0.35 + 0.4 * (1 - s)), 0)


def build_leaves(rng):
    for k in range(10):
        al = math.tau * (k + 0.3 * rng.random()) / 7
        out = (math.cos(al), 0.0, math.sin(al))
        side = normalize(cross(out, (0.0, 1.0, 0.0)))
        r0 = 0.04 + 0.08 * rng.random()
        length = 1.7 + 0.8 * rng.random()
        lean = 0.7 + 0.6 * rng.random()
        wmax = 0.14 + 0.04 * rng.random()
        base = (out[0] * r0, Y_BIND + 0.1, out[2] * r0)

        def center(s):
            d = length * lean * s * s * 1.05
            h = length * (s - 0.52 * s * s)
            return (base[0] + out[0] * d, base[1] + h, base[2] + out[2] * d)

        def f(s, v):
            c0 = center(s)
            t = normalize(sub(center(s + 0.001), c0))
            up = normalize(cross(side, t))
            wd = wmax * (0.55 + 0.45 * math.sin(min(s * 3, 1) * math.pi / 2)) * max(0.0, 1 - s ** 2.3)
            fold = 0.30 * wd * v * v
            return (c0[0] + side[0] * v * wd + up[0] * fold,
                    c0[1] + side[1] * v * wd + up[1] * fold,
                    c0[2] + side[2] * v * wd + up[2] * fold)

        rows, cols = 48 * K, 9 * K
        for i in range(rows):
            s = 0.02 + 0.95 * i / (rows - 1)
            for j in range(cols):
                v = -1 + 2 * (j + 0.5) / cols
                p, n = point_and_normal(f, s, v, (out[0] * 0.4, 0.9, out[2] * 0.4))
                c = mix((0.10, 0.34, 0.12), (0.36, 0.70, 0.26), s ** 0.8)
                c = mix(c, (0.58, 0.82, 0.42), 0.35 * (1 - abs(v)) ** 4)
                add(p, n, c, 0)


# ---------- les fleurs ----------
HEADS = []


def build_sprays(rng):
    # fines branches avec de petites fleurs blanches et roses entre les tulipes
    for _ in range(14):
        a = rng.uniform(0, math.tau)
        out = rng.uniform(0.7, 1.5)                      # a quelle distance la branche s'ecarte
        top = rng.uniform(1.0, 1.9)
        for i in range(22):
            t = i / 21
            p = (out * t * math.cos(a) * 0.9, Y_BIND + 0.1 + top * t - 0.25 * t * t, out * t * math.sin(a) * 0.9)
            add(p, (math.cos(a), 0.3, math.sin(a)), (0.45, 0.62, 0.28), 0)
            if t > 0.45 and i % 3 == 0:
                tint = rng.choice(((1.0, 0.97, 0.92), (1.0, 0.97, 0.92), (0.98, 0.78, 0.84)))
                for k in range(14):                      # une petite boule de points
                    th, ph = math.pi * (k % 4 + 0.5) / 4, math.tau * k / 7
                    n = (math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph))
                    add((p[0] + 0.05 * n[0], p[1] + 0.05 * n[1], p[2] + 0.05 * n[2]), n, tint, 0)


def butterfly(t):
    # un papillon qui tourne autour du bouquet en battant des ailes
    ang = 0.55 * t
    cx, cz = 2.0 * math.cos(ang), 2.0 * math.sin(ang)
    cy = 1.5 + 0.35 * math.sin(0.9 * t)
    head = -ang - math.pi / 2                       # il regarde dans le sens du deplacement
    ch, sh = math.cos(head), math.sin(head)
    flap = 0.25 + 0.9 * abs(math.sin(9 * t))
    cf, sf = math.cos(flap), math.sin(flap)
    pts = []
    for side in (-1, 1):
        for i in range(7):
            for j in range(7):
                u, v = i / 6, j / 6 * 2 - 1
                x0 = side * (0.03 + 0.30 * u)
                z0 = 0.21 * v * (1 - 0.4 * u) + (0.05 if v > 0.1 else 0)
                x, y, z = x0 * cf, abs(x0) * sf, z0
                n = (-side * sf, cf, 0.0)
                color = mix((1.0, 0.55, 0.12), (0.35, 0.10, 0.05), smooth(0.7, 1.0, u))
                if abs(v) < 0.2 and 0.4 < u < 0.6:
                    color = (1.0, 0.95, 0.85)           # petite tache claire
                pts.append((cx + x * ch + z * sh, cy + y, cz - x * sh + z * ch,
                            n[0] * ch, n[1], -n[0] * sh, color[0], color[1], color[2], 0))
    return pts


def build_heads(rng):
    base = (0.0, Y_BIND, 0.0)
    layout = [(0.0, 0.0, 2.20, 1.0, 0)]                            # (inclinaison, angle, longueur, taille, teinte)
    for i in range(5):
        layout.append((0.46, math.tau * i / 5 + 0.3, 2.15 + 0.20 * (i % 2), 0.92, [3, 4, 2, 6, 7][i]))
    for i in range(9):
        layout.append((0.92 + 0.10 * (i % 2), math.tau * i / 9 + 0.7, 1.70 + 0.28 * (i % 3), 0.86, [0, 5, 10, 8, 1, 9, 11, 12, 13][i]))
    for tilt, a, length, size, hue in layout:
        d = normalize((math.sin(tilt) * math.cos(a), math.cos(tilt), math.sin(tilt) * math.sin(a)))
        end = (base[0] + d[0] * length, base[1] + d[1] * length, base[2] + d[2] * length)
        HEADS.append({
            "axis": d, "end": end, "size": size * 0.96, "hue": hue,
            "phase": rng.random(), "roll": math.tau * rng.random(), "period": 9 + 5 * rng.random(),
            "var": len(HEADS) % 3,
            "start": (0.06 * math.cos(a * 3), -1.80, 0.06 * math.sin(a * 3)),
        })


def init():
    if HEADS:
        return
    rng = random.Random(7)
    build_ribbon()
    build_leaves(rng)
    build_sprays(rng)
    build_heads(rng)
    for level in range(LEVELS):
        for var in range(3):
            head_points(level, var)


def head_axes(d, roll):
    # trois axes perpendiculaires, le deuxieme est l'axe de la fleur
    ref = (1.0, 0.0, 0.0)
    if abs(d[0]) > 0.9:
        ref = (0.0, 0.0, 1.0)
    e1 = normalize(cross(ref, d))
    e2 = cross(d, e1)
    c, s = math.cos(roll), math.sin(roll)
    x = (e1[0] * c + e2[0] * s, e1[1] * c + e2[1] * s, e1[2] * c + e2[2] * s)
    return x, d, cross(x, d)


# ---------- dessin ----------
ZB = []
CB = []
SW = SH = 0
OFFS = ()


def put(px, py, z, c):
    # un point = petit carre 3x3, le plus proche gagne
    if 1 <= px < SW - 1 and 1 <= py < SH - 1:
        i = (py - 1) * SW + px - 1
        for o in OFFS:
            if z < ZB[i + o]:
                ZB[i + o] = z
                CB[i + o] = c


def draw_surface(points, m, t3, f_scale, cx0, cy0, light, fill, view):
    # papier, ruban, feuilles, petales : points avec normale
    m00, m01, m02, m10, m11, m12, m20, m21, m22 = m
    tx, ty, tz = t3
    lx, ly, lz = light
    fx, fy, fz = fill
    vx, vy, vz = view
    for x, y, z, nx, ny, nz, r, g, b, one_side in points:
        facing = nx * vx + ny * vy + nz * vz
        if facing < 0 and one_side:
            continue
        depth = m20 * x + m21 * y + m22 * z + tz
        inv = f_scale / depth
        px = int(cx0 + (m00 * x + m01 * y + m02 * z + tx) * inv)
        py = int(cy0 - (m10 * x + m11 * y + m12 * z + ty) * inv)
        d = nx * lx + ny * ly + nz * lz
        d2 = nx * fx + ny * fy + nz * fz
        if facing < 0:
            d = -d * 0.6
            d2 = -d2 * 0.6
        if d < 0:
            d = 0.0
        if d2 < 0:
            d2 = 0.0
        k = AMBIENT + 0.50 * d + 0.10 * d2 + 0.08 * (1 - abs(facing)) ** 2
        k = k * (1 + (DIST - depth) * 0.02)
        put(px, py, depth, (r * k, g * k, b * k))


def scene(cols, rows, t):
    global ZB, CB, SW, SH, OFFS
    SW, SH = cols * SX, rows * SY
    ZB = [1e9] * (SW * SH)
    CB = [None] * (SW * SH)
    OFFS = (0, 1, 2, SW, SW + 1, SW + 2, 2 * SW, 2 * SW + 1, 2 * SW + 2)
    f_scale = SH * 0.5 / HALF * DIST
    cx0, cy0 = SW / 2.0, SH / 2.0

    # camera
    yaw = 0.35                                      # camera fixe
    pitch = 0.20
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    m = (cy, 0.0, sy,
         sp * sy, cp, -sp * cy,
         -cp * sy, sp, cp * cy)
    m00, m01, m02, m10, m11, m12, m20, m21, m22 = m
    t3 = (-m01 * CENTER_Y, -m11 * CENTER_Y, -m21 * CENTER_Y + DIST)

    # lumieres et direction de vue dans le repere du bouquet
    def to_bouquet(v):
        return (m00 * v[0] + m10 * v[1] + m20 * v[2],
                m01 * v[0] + m11 * v[1] + m21 * v[2],
                m02 * v[0] + m12 * v[1] + m22 * v[2])

    light = to_bouquet(normalize(LIGHT))
    fill = to_bouquet(normalize(FILL))
    view = to_bouquet((0.0, 0.0, -1.0))

    draw_surface(STATIC, m, t3, f_scale, cx0, cy0, light, fill, view)

    # le papillon
    loose = butterfly(t)
    draw_surface(loose, m, t3, f_scale, cx0, cy0, light, fill, view)

    # tiges et tetes
    grow = min(t / 3.5, 1.0)
    grow = grow * grow * (3 - 2 * grow)
    lx, ly, lz = light
    fx, fy, fz = fill
    vx, vy, vz = view
    for h in HEADS:
        d = h["axis"]
        sway = 0.035 * math.sin(1.1 * t + h["phase"] * math.tau)
        d = normalize((d[0] + sway, d[1], d[2] + 0.8 * sway * math.cos(0.7 * t + h["phase"] * 5)))
        size = h["size"] * (0.30 + 0.70 * grow)
        reach = 0.45 + 0.55 * grow
        e = h["end"]
        end = (e[0] * reach, (e[1] - Y_BIND) * reach + Y_BIND, e[2] * reach)

        # tige
        s0 = h["start"]
        c1 = (s0[0], s0[1] + 1.2, s0[2])
        c2 = (end[0] - d[0] * 0.9, end[1] - d[1] * 0.9, end[2] - d[2] * 0.9)
        steps = 70 * K
        for k in range(steps):
            u = k / (steps - 1)
            w0, w1, w2, w3 = (1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3
            x = w0 * s0[0] + w1 * c1[0] + w2 * c2[0] + w3 * end[0]
            y = w0 * s0[1] + w1 * c1[1] + w2 * c2[1] + w3 * end[1]
            z = w0 * s0[2] + w1 * c1[2] + w2 * c2[2] + w3 * end[2]
            depth = m20 * x + m21 * y + m22 * z + t3[2]
            inv = f_scale / depth
            sh = (0.55 + 0.30 * u) * (1 + (DIST - depth) * 0.05) * 1.6
            px = int(cx0 + (m00 * x + m01 * y + m02 * z + t3[0]) * inv)
            py = int(cy0 - (m10 * x + m11 * y + m12 * z + t3[1]) * inv)
            put(px, py, depth, (0.22 * sh, 0.52 * sh, 0.20 * sh))
            put(px + 1, py, depth, (0.18 * sh, 0.44 * sh, 0.17 * sh))

        # tete : matrice = camera x orientation de la fleur
        ax, ay, az = head_axes(d, h["roll"])
        rot = ((ax[0], ay[0], az[0]), (ax[1], ay[1], az[1]), (ax[2], ay[2], az[2]))
        mm = (m00, m01, m02, m10, m11, m12, m20, m21, m22)
        a = []
        for i in range(3):
            for j in range(3):
                a.append(size * (mm[i * 3] * rot[0][j] + mm[i * 3 + 1] * rot[1][j] + mm[i * 3 + 2] * rot[2][j]))
        a00, a01, a02, a10, a11, a12, a20, a21, a22 = a
        hx = m00 * end[0] + m01 * end[1] + m02 * end[2] + t3[0]
        hy = m10 * end[0] + m11 * end[1] + m12 * end[2] + t3[1]
        hz = m20 * end[0] + m21 * end[1] + m22 * end[2] + t3[2]
        l_loc = (rot[0][0] * lx + rot[1][0] * ly + rot[2][0] * lz,
                 rot[0][1] * lx + rot[1][1] * ly + rot[2][1] * lz,
                 rot[0][2] * lx + rot[1][2] * ly + rot[2][2] * lz)
        f_loc = (rot[0][0] * fx + rot[1][0] * fy + rot[2][0] * fz,
                 rot[0][1] * fx + rot[1][1] * fy + rot[2][1] * fz,
                 rot[0][2] * fx + rot[1][2] * fy + rot[2][2] * fz)
        v_loc = (rot[0][0] * vx + rot[1][0] * vy + rot[2][0] * vz,
                 rot[0][1] * vx + rot[1][1] * vy + rot[2][1] * vz,
                 rot[0][2] * vx + rot[1][2] * vy + rot[2][2] * vz)

        # ouverture : de 0 (fermee) a 1 (ouverte un peu), qui varie doucement
        o = 0.5 - 0.5 * math.cos(math.tau * (t / h["period"] + h["phase"]))
        o = o * (0.15 + 0.85 * grow)
        points = head_points(int(o * (LEVELS - 1) + 0.5), h["var"])
        ramp = RAMPS[h["hue"]]
        # chaque petale bouge un peu pour son compte : le bout s'ecarte et se rapproche
        ph = h["phase"] * math.tau
        sw = [0.10 * math.sin(1.7 * t + ph + k * 1.9) + 0.05 * math.sin(3.1 * t + k * 0.7 + ph) for k in range(6)] + [0.0]
        for x, y, z, nx, ny, nz, ci, ao, pk, uu in points:
            w = 1 + sw[pk] * uu
            x *= w
            z *= w
            y -= 0.3 * (w - 1)
            depth = a20 * x + a21 * y + a22 * z + hz
            inv = f_scale / depth
            facing = nx * v_loc[0] + ny * v_loc[1] + nz * v_loc[2]
            d1 = nx * l_loc[0] + ny * l_loc[1] + nz * l_loc[2]
            d2 = nx * f_loc[0] + ny * f_loc[1] + nz * f_loc[2]
            if facing < 0:
                if d1 > 0:
                    d1 = 0.0
                k = ao * (0.80 + 0.20 * (-d1))               # interieur du petale : plus sombre
            else:
                if d1 < 0:
                    d1 = 0.0
                if d2 < 0:
                    d2 = 0.0
                k = ao * (AMBIENT + 0.42 * d1 + 0.20 * d1 ** 5 + 0.10 * d2) + 0.06 * (1 - facing) ** 2
            k = k * (1 + (DIST - depth) * 0.02)
            r, g, b = ramp[ci]
            px = int(cx0 + (a00 * x + a01 * y + a02 * z + hx) * inv)
            py = int(cy0 - (a10 * x + a11 * y + a12 * z + hy) * inv)
            put(px, py, depth, (r * k, g * k, b * k))


# ---------- points -> caracteres ----------
def to_cells(cols, rows):
    colors = []
    values = []
    cover = []
    depths = []
    for cy in range(rows):
        for cx in range(cols):
            base = cy * SY * SW + cx * SX
            found = []
            near = 1e9
            for j in range(SY):
                for i in range(SX):
                    c = CB[base + j * SW + i]
                    if c:
                        found.append(c)
                        if ZB[base + j * SW + i] < near:
                            near = ZB[base + j * SW + i]
            depths.append(near)
            n = len(found)
            if n == 0:
                colors.append(None)
                values.append(0.0)
                cover.append(0.0)
                continue
            r = sum(c[0] for c in found) / n
            g = sum(c[1] for c in found) / n
            b = sum(c[2] for c in found) / n
            k = n / (SX * SY)
            colors.append((r, g, b))
            cover.append(k)
            values.append(min(1.0, (0.65 * max(r, g, b) + 0.35 * (0.3 * r + 0.59 * g + 0.11 * b)) * k * 1.1))

    def value_at(x, y):
        x = min(max(x, 0), cols - 1)
        y = min(max(y, 0), rows - 1)
        return values[y * cols + x]

    fg_gain = 1.3 + 0.12 * (K - 1)
    grid = []
    for cy in range(rows):
        row = []
        for cx in range(cols):
            i = cy * cols + cx
            col = colors[i]
            if col is None:
                row.append((" ", (0, 0, 0)))
                continue
            gx = value_at(cx + 1, cy) - value_at(cx - 1, cy)
            gy = (value_at(cx, cy + 1) - value_at(cx, cy - 1)) * 0.5
            if math.hypot(gx, gy) > 0.45 and cover[i] > 0.15:
                a = math.atan2(gy, gx) % math.pi              # contour : caractere dans le sens du bord
                if a < 0.39 or a > 2.75:
                    ch = "|"
                elif a < 1.18:
                    ch = "/"
                elif a < 1.96:
                    ch = "-"
                else:
                    ch = "\\"
            else:
                idx = int(values[i] ** 1.25 * (len(RAMP) - 0.01) + 0.3 * ((cx * 7 + cy * 13) % 5 / 5 - 0.5))
                idx = min(idx, len(RAMP) - 1)
                low = 1
                if cover[i] > 0.85:
                    low = 5
                ch = RAMP[max(idx, low)]
            # contour sombre sur ce qui est derriere un voisin plus proche : chaque fleur se detache
            dz = depths[i]
            gap = 0.0
            for nx_, ny_ in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                if 0 <= nx_ < cols and 0 <= ny_ < rows:
                    gap = max(gap, dz - depths[ny_ * cols + nx_])
            edge = 0.40 if gap > 0.30 else 1.0
            fg = tuple(min(255, int(v * fg_gain * edge * 255)) // 16 * 16 for v in col)
            row.append((ch, fg))
        grid.append(row)
    return grid


def frame(cols, rows, t):
    init()
    scene(cols, rows, t)
    return to_cells(cols, rows)


# ---------- fenetre ----------
def play():
    import tkinter as tk
    from tkinter import font as tkfont

    init()
    root = tk.Tk()
    root.title("Bouquet de tulipes 3D")
    root.geometry("960x900")
    root.configure(bg="black")
    canvas = tk.Canvas(root, bg="black", highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    state = {"size": None, "grid": [], "prev": {}, "cols": 0, "rows": 0}
    start = time.perf_counter()

    colors = {}

    def hexa(c):
        if c not in colors:
            colors[c] = "#%02x%02x%02x" % c
        return colors[c]

    def build(w, h):
        # un seul texte par caractere, cree une fois
        rows = 85 if K == 1 else int(42.5 * K)                      # 85 lignes : environ 2 fois plus de caracteres qu avant
        ch = max(h // rows, 5)
        cw = ch / 2
        cols = max(min(int(w / cw), 160 * K), 8)
        x0 = (w - cols * cw) / 2
        y0 = (h - rows * ch) / 2
        canvas.delete("all")
        name = "Courier New"
        if "Consolas" in tkfont.families():
            name = "Consolas"
        font = tkfont.Font(family=name, size=-max(int(ch * 0.95), 4), weight="bold")
        grid = []
        for y in range(rows):
            line = []
            for x in range(cols):
                line.append(canvas.create_text(x0 + (x + 0.5) * cw, y0 + (y + 0.5) * ch, font=font, text=""))
            grid.append(line)
        state["grid"], state["prev"], state["size"] = grid, {}, (w, h)
        state["cols"], state["rows"] = cols, rows

    def tick():
        w, h = canvas.winfo_width(), canvas.winfo_height()
        if w > 50 and h > 50:
            if state["size"] != (w, h):
                build(w, h)
            cells = frame(state["cols"], state["rows"], time.perf_counter() - start)
            prev = state["prev"]
            for y in range(state["rows"]):
                line = state["grid"][y]
                for x in range(state["cols"]):
                    ch, fg = cells[y][x]
                    old = prev.get((x, y))
                    if old is not None and old[0] == ch:
                        # meme caractere et couleur proche : on ne touche pas
                        if abs(old[1][0] - fg[0]) + abs(old[1][1] - fg[1]) + abs(old[1][2] - fg[2]) < 70:
                            continue
                    prev[(x, y)] = (ch, fg)
                    canvas.itemconfigure(line[x], text=ch, fill=hexa(fg))
        root.after(1, tick)

    root.protocol("WM_DELETE_WINDOW", root.destroy)
    root.after(50, tick)
    root.mainloop()


if __name__ == "__main__":
    play()
