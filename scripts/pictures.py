"""Sample pictures and painted swatches for the preview page."""
import math, random

# ---- shared shapes ----
def p(d, fill):
    return f'<path d="{d}" fill="{fill}"/>'


def line(d, colour, w):
    return f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'


def svg(body, bg, label, edge="cut"):
    return (f'<svg viewBox="0 0 400 400" role="img" aria-label="{label}"><rect width="400" height="400" fill="{bg}"/>'
            f'<g filter="url(#{edge})">{body}</g></svg>')


def blob(w, h, rng, pad):
    """A rounded rectangle with a hand-painted edge."""
    pts, n = [], 18
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        r = (abs(c) ** 5 + abs(s) ** 5) ** (-1 / 5) * rng.uniform(.95, 1.03)
        pts.append((w / 2 + c * r * (w / 2 - pad), h / 2 + s * r * (h / 2 - pad)))
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(n):
        a, b, c, e = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        d += (f"C{b[0] + (c[0] - a[0]) / 6:.1f} {b[1] + (c[1] - a[1]) / 6:.1f} "
              f"{c[0] - (e[0] - b[0]) / 6:.1f} {c[1] - (e[1] - b[1]) / 6:.1f} {c[0]:.1f} {c[1]:.1f}")
    return d + "Z"


def paint(colour, seed, outline=None):
    """One painted swatch: two thin washes that show at the edge, then solid paint. The centre is the exact colour."""
    rng = random.Random(seed)
    wash = "".join(f'<path d="{blob(88, 78, rng, 4)}" fill="{colour}" opacity="{o}" '
                   f'transform="translate({rng.uniform(-3, 5):.1f} {rng.uniform(-4, 3):.1f}) rotate({rng.uniform(-4, 4):.1f} 44 39)"/>'
                   for o in (.35, .5))
    edge = f' stroke="{outline}" stroke-width="1.6"' if outline else ""
    return f'<svg viewBox="-4 -5 98 88" aria-hidden="true">{wash}<path d="{blob(88, 78, rng, 8)}" fill="{colour}"{edge}/></svg>'


# ---- pictures ----
# c: ink, paper, face, and for each family (lead, partner, accent) a dict with dk, key, lt, pale.
# "key" is always an exact colour from the source palette.
def flowers(c):
    L, P, A = c["lead"], c["partner"], c["accent"]
    body = [
        p("M196 178C262 152 344 166 410 158V340H186C178 286 176 216 196 178Z", L["lt"]),
        p("M-10 336C120 327 280 338 410 329V410H-10Z", L["key"]),
        p("M176 346C226 326 270 320 312 328C346 335 376 344 410 352V368C330 375 250 371 166 366Z", L["dk"]),
        # jar
        p("M72 186L76 236H164L168 186Z", P["lt"]),
        p("M62 230C50 236 46 248 47 262L52 346C53 358 60 365 72 365H166C178 365 184 356 184 346L186 260C186 246 182 236 172 230Z", P["pale"]),
        p("M51 306C90 298 140 310 185 302L184 346C184 356 178 365 166 365H72C60 365 53 358 52 346Z", P["lt"]),
        p("M152 234C166 232 178 240 181 254L179 346C177 358 168 362 156 362C146 330 146 270 152 234Z", P["key"]),
        # stems
        line("M128 164C122 214 104 280 86 346", c["stem"], 9),
        line("M250 112C216 124 186 146 170 178C150 222 134 280 120 348", c["stem"], 8),
        p("M74 262L92 259L94 318L77 322Z", c["paper"]),
        p("M56 171C90 165 148 165 182 171L180 191C146 195 92 195 58 191Z", P["key"]),
        p("M66 175C90 171 112 171 128 173L127 181C108 180 88 180 67 183Z", c["paper"]),
        # upright bloom
        p("M98 160C70 120 72 70 112 46C126 36 140 28 150 18C160 26 170 30 176 36C196 30 212 34 216 46C222 72 222 88 232 100C222 126 204 150 184 172C160 186 122 184 98 160Z", A["dk"]),
        p("M98 160C72 122 76 72 114 48C130 38 142 30 150 18C160 40 162 72 150 102C140 128 120 148 98 160Z", A["lt"]),
        p("M98 160C118 130 150 106 180 100C198 96 214 96 232 100C222 126 204 150 184 172C160 186 122 184 98 160Z", A["key"]),
        p("M90 122C86 96 96 72 116 60C112 84 106 104 90 122Z", A["pale"]),
        # side bloom
        p("M246 118C234 90 242 56 268 44C300 36 326 30 352 16C360 28 362 40 366 50C376 60 382 68 386 82C376 90 378 100 372 108C350 124 330 140 304 146C280 146 258 136 246 118Z", A["dk"]),
        p("M246 118C234 90 242 56 268 44C300 36 326 30 352 16C360 32 356 52 344 66C318 84 276 88 246 118Z", A["lt"]),
        p("M246 118C270 90 318 82 346 60C362 62 376 70 386 82C376 90 378 100 372 108C340 110 300 122 268 137C258 132 250 126 246 118Z", A["key"]),
        p("M254 84C256 68 264 58 280 54C300 50 314 48 326 44C310 62 276 66 254 84Z", A["pale"]),
    ]
    return svg("".join(body), L["pale"], "Two tulips in a glass jar")


def cat(c):
    L, P, A = c["lead"], c["partner"], c["accent"]

    def book(x, y, w, h, cover, band):
        return (p(f"M{x} {y + 3}C{x + w * .3} {y - 1} {x + w * .7} {y + 2} {x + w} {y}L{x + w - 2} {y + h}C{x + w * .6} {y + h + 2} {x + w * .3} {y + h - 1} {x + 2} {y + h}Z", cover)
                + p(f"M{x + w - 50} {y + 6}L{x + w + 1} {y + 5}L{x + w} {y + h - 5}L{x + w - 50} {y + h - 6}Z", c["paper"])
                + p(f"M{x + 16} {y + 1}H{x + 28}L{x + 29} {y + h}H{x + 17}Z", band))

    def leaf(x, y, turn, size, fill):
        return f'<g transform="translate({x} {y}) rotate({turn}) scale({size})">{p("M0 0C-11 -12 -11 -32 0 -46C11 -32 11 -12 0 0Z", fill)}</g>'

    face = c["face"]
    body = [
        p("M200 28C286 26 352 96 350 182C350 266 284 330 198 330C112 330 48 262 50 178C52 94 118 30 200 28Z", c["disc"]),
        # plant
        line("M350 304C350 262 352 226 346 180", c["stem"], 4),
        *(leaf(x, y, t, s, f) for x, y, t, s, f in (
            (346, 186, -4, 1, c["leaf"]), (350, 226, -58, .95, c["leaf"]), (350, 218, 52, .9, c["leaf2"]),
            (351, 262, -62, .9, c["leaf2"]), (351, 256, 58, .95, c["leaf"]))),
        p("M328 298L376 296L369 346H335Z", A["dk"]), p("M324 292L380 290L379 304L325 306Z", A["key"]),
        # shelf and books
        p("M20 346C120 342 290 348 382 344L380 360C280 364 120 360 22 362Z", c["ink"]),
        book(66, 317, 236, 30, L["dk"], A["key"]),
        book(44, 289, 244, 29, P["key"], P["lt"]),
        book(60, 261, 240, 29, A["dk"] if c["same"] else P["dk"], c["paper"]),
        book(48, 233, 246, 29, c["top"], L["dk"]),
        # cat: one long sleeping body, head down on the books, tail curled round the front
        '<g transform="translate(6 14.5) scale(.84)">',
        p("M66 262L64 250C56 247 53 243 53 238C51 222 53 206 58 192C60 176 59 160 60 144C68 154 75 163 82 169C89 166 96 166 103 167C111 160 119 152 127 144C130 151 130 158 130 164C146 156 163 151 180 151C212 150 240 158 264 173C286 188 300 214 305 262Z", c["cat"]["fur"]),
        p("M103 167C111 160 119 152 127 144C131 156 131 172 130 190C128 204 118 211 108 210C94 209 87 198 89 186C91 176 96 169 103 167Z", c["cat"]["patch"]),
        p("M156 156C178 149 232 148 264 173C265 190 246 204 218 208C190 211 158 203 146 188C142 174 146 161 156 156Z", c["cat"]["patch"]),
        p("M232 244C234 230 250 221 267 222C284 223 296 233 295 246C291 258 276 262 262 262C246 262 232 255 232 244Z", c["cat"]["tip"]),
        line("M304 236C334 232 350 262 324 273C306 280 288 275 272 275", c["cat"]["fur"], 19),
        line("M69 218Q76 226 83 218M99 218Q106 226 113 218M86 238L91 232L96 238", face, 3.6),
        line("M128 233H143", face, 3.2), line("M38 233H52", face, 3.2),
        line("M102 253Q110 255 117 250", face, 3),
        "</g>",
    ]
    return svg("".join(body), L["pale"], "A cat asleep on a pile of books beside a plant")


def valley(c):
    L, P, A, ink, paper = c["lead"], c["partner"], c["accent"], c["ink"], c["paper"]

    def cypress(x, base, h):
        w = h * .17
        return p(f"M{x} {base - h}C{x + w * .9} {base - h * .7} {x + w * 1.3} {base - h * .2} {x + w} {base}H{x - w}C{x - w * 1.3} {base - h * .2} {x - w * .9} {base - h * .7} {x} {base - h}Z", c["cypress"])

    def tree(x, base, h, fill):
        w = h * .2
        return (p(f"M{x} {base - h}C{x + w * 1.1} {base - h} {x + w * .7} {base - h * .72} {x + w} {base - h * .6}C{x + w * 1.6} {base - h * .36} {x + w} {base - h * .14} {x} {base - h * .14}"
                  f"C{x - w} {base - h * .14} {x - w * 1.6} {base - h * .36} {x - w} {base - h * .6}C{x - w * .7} {base - h * .72} {x - w * 1.1} {base - h} {x} {base - h}Z", fill)
                + line(f"M{x} {base}V{base - h * .62}M{x} {base - h * .34}L{x + w * .6} {base - h * .5}M{x} {base - h * .26}L{x - w * .6} {base - h * .42}", ink, 2))

    def house(x, y, s):
        return (f'<g transform="translate({x} {y}) scale({s})">'
                + p("M22 -24L58 -24L58 0L22 0Z", A["pale"]) + p("M11 -42L48 -42L62 -22L24 -22Z", A["key"])
                + p("M-2 0V-24L11 -42L24 -24V0Z", paper) + p("M6 0V-13C6 -20 17 -20 17 -13V0Z", A["dk"])
                + "".join(p(f"M{i} -7V-14C{i} -17 {i + 5} -17 {i + 5} -14V-7Z", A["dk"]) for i in (29, 38, 47)) + "</g>")

    def lupin(x, top, lean, size, fills, stalk, seed):
        """One lupin. Each has its own curve, width, gaps and loose flowers, so no two look the same."""
        rng, tip = random.Random(seed * 7 + 3), x + lean
        bend = x + lean * rng.uniform(-.7, .5)
        low = 410 - rng.uniform(6, 30)

        def stem(q):     # a point on the curve: 0 is the tip, 1 is the ground
            u = 1 - q
            return (u * u * tip + 2 * u * q * bend + q * q * x, u * u * top + 2 * u * q * (top + 410) / 2 + q * q * 410)

        out = [line(f"M{x} 410Q{bend:.1f} {(top + 410) / 2} {tip} {top}", stalk, 2.4)]
        for _ in range(rng.choice((1, 1, 2))):
            lx, sc, first = x + rng.uniform(-3, 3), rng.uniform(.7, 1.25), rng.uniform(-95, -70)
            count = rng.choice((4, 5, 6))
            for i in range(count):
                turn = first + i * (-2 * first) / (count - 1) + rng.uniform(-12, 12)
                out.append(f'<g transform="translate({lx:.1f} {low:.1f}) rotate({turn:.0f}) scale({sc * rng.uniform(.75, 1.1):.2f})">{p("M0 0C-5 -7 -4 -17 0 -25C4 -17 5 -7 0 0Z", stalk)}</g>')
            low -= rng.uniform(14, 24)
        rows, span = rng.randint(9, 13), rng.uniform(.46, .64)
        for i in range(rows):
            q = i / (rows - 1)
            cx, cy = stem(.02 + span * q ** .95)
            r = (1.5 + 4.4 * q ** .75) * size * (.8 if i == rows - 1 else 1)
            for side in (-1, 1, 0):
                if side and q > .25 and rng.random() < .13:      # a gap where a flower fell
                    continue
                fr = r * rng.uniform(.72, 1.2)
                fx, fy = cx + side * r * rng.uniform(.95, 1.55), cy + rng.uniform(-2, 2.4) + (0 if side else r * .4)
                fill = fills[0] if rng.random() < (.85 if side else .3) else fills[1]
                out.append(f'<ellipse cx="{fx:.1f}" cy="{fy:.1f}" rx="{fr:.1f}" ry="{fr * rng.uniform(.65, .95):.1f}" '
                           f'transform="rotate({side * rng.uniform(10, 45):.0f} {fx:.1f} {fy:.1f})" fill="{fill}"/>')
        return "".join(out)

    body = [
        '<circle cx="226" cy="58" r="35" fill="' + A["key"] + '"/>',
        # right mountain: light face, then shadow face
        p("M180 190C210 156 236 126 254 116C268 111 280 112 292 98C304 88 316 80 326 72C340 84 352 88 362 100C376 116 392 128 410 144V300H180Z", L["lt"]),
        p("M326 72C340 84 352 88 362 100C376 116 392 128 410 144V262C392 246 366 234 356 214C348 200 356 184 346 168C338 156 342 142 340 130C326 136 312 144 302 156C300 142 312 134 314 120C318 104 327 92 326 72Z", L["key"]),
        # left mountains
        p("M-10 166C24 132 60 96 88 78C104 92 120 112 140 130C156 146 172 156 184 154C204 150 222 172 246 186C280 204 310 224 340 240V300H-10Z", L["lt"]),
        p("M88 78C104 92 120 112 140 130C156 146 172 156 184 154C204 150 222 172 246 186C280 204 310 224 340 240V276C306 254 284 250 262 246C244 250 232 238 218 226C200 214 186 186 164 188C146 194 130 190 124 178C116 160 104 132 82 124C84 114 102 112 96 100C92 92 88 86 88 78Z", L["key"]),
        p("M22 130C44 146 70 176 100 204C130 214 160 240 206 270H60C46 240 20 214 22 202C26 192 44 190 40 180C34 164 28 148 22 130Z", L["key"]),
        # rolling hills
        p("M30 276C74 238 124 240 166 262C194 276 220 288 250 300V340H30Z", A["pale"]),
        p("M176 288C212 250 264 250 310 272V330H176Z", A["lt"]),
        *(cypress(x, b, h) for x, b, h in ((152, 262, 40), (167, 266, 28), (246, 268, 44), (260, 272, 30))),
        p("M160 334C250 318 322 246 410 226V410H160Z", P["lt"]),
        *(cypress(x, b, h) for x, b, h in ((322, 268, 40), (336, 262, 52), (349, 254, 36))),
        tree(374, 246, 48, A["lt"]), tree(392, 240, 54, A["key"]),
        house(268, 324, 1.15),
        p("M-10 246C60 258 130 292 230 326C262 338 290 348 306 360V410H-10Z", L["dk"]),
        tree(20, 262, 60, A["lt"]), tree(44, 272, 60, A["key"]),
        cypress(98, 290, 46), cypress(113, 294, 30),
        p("M120 376C200 332 300 318 410 314V410H120Z", c["near"]),
        p("M-10 330C60 318 160 336 240 396V410H-10Z", c["ground"]),
        # lupins
        *(lupin(x, top, lean, size, f, c["stalks"][i], i) for i, (x, top, lean, size, f) in enumerate(zip(
            (12, 47, 72, 128, 190, 236, 258, 322, 379), (322, 270, 318, 296, 334, 286, 328, 304, 276),
            (-5, 9, 14, -11, 6, -7, 12, 13, -10), (.85, 1.2, .8, 1.1, .75, 1.15, .8, 1, 1.25), c["blooms"]))),
    ]
    return svg("".join(body), paper, "Lupins in front of a mountain valley with a small house", "fine")


def room(c):
    """An isometric living room. x runs down to the right, y runs down to the left, z runs up. The room is 10 x 10 x 7.6."""
    L, P, A, ink, paper = c["lead"], c["partner"], c["accent"], c["ink"], c["paper"]
    U = 18.6

    def at(x, y, z=0):
        return 200 + (x - y) * .866 * U, 180 + (x + y) * .5 * U - z * U

    def face(points, fill, soft=0):
        d = "M" + "L".join("%.1f %.1f" % at(*q) for q in points) + "Z"
        edge = f' stroke="{fill}" stroke-width="{soft}" stroke-linejoin="round"' if soft else ""
        return f'<path d="{d}" fill="{fill}"{edge}/>'

    def box(x, y, z, dx, dy, dz, t, soft=2.4):
        X, Y, Z = x + dx, y + dy, z + dz
        return (face([(x, Y, z), (X, Y, z), (X, Y, Z), (x, Y, Z)], t["key"], soft)
                + face([(X, y, z), (X, Y, z), (X, Y, Z), (X, y, Z)], t["shade"], soft)
                + face([(x, y, Z), (X, y, Z), (X, Y, Z), (x, Y, Z)], t["light"], soft))

    def roll(axis, a0, a1, b0, b1, z0, z1, r, t):
        """A soft block: a rounded profile pushed along one axis. The top is light, the two sides are key and shade."""
        pts = []
        for cx, cz, start in ((b1 - r, z1 - r, 0), (b0 + r, z1 - r, 90), (b0 + r, z0 + r, 180), (b1 - r, z0 + r, 270)):
            pts += [(cx + r * math.cos(math.radians(start + s)), cz + r * math.sin(math.radians(start + s))) for s in range(0, 91, 15)]
        put = (lambda a, b, z: (a, b, z)) if axis == "x" else (lambda a, b, z: (b, a, z))
        side, cap = (t["key"], t["shade"]) if axis == "x" else (t["shade"], t["key"])
        out = {side: "", t["light"]: ""}
        for (b, z), (d, w) in zip(pts, pts[1:] + pts[:1]):
            nb, nz = w - z, b - d          # the outward normal of this strip
            if nb <= 1e-6 and nz <= 1e-6:
                continue
            fill = t["light"] if nz > nb * .75 else side
            out[fill] += face([put(a0, b, z), put(a1, b, z), put(a1, d, w), put(a0, d, w)], fill, .8)
        return "".join(out.values()) + face([put(a1, b, z) for b, z in pts], cap, .8)

    def left(y0, y1, z0, z1, fill, soft=0):
        return face([(0, y0, z0), (0, y1, z0), (0, y1, z1), (0, y0, z1)], fill, soft)

    def right(x0, x1, z0, z1, fill, soft=0):
        return face([(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)], fill, soft)

    def fig(x, y, size, pot):
        """A fiddle leaf fig: one upright stem and large violin-shaped leaves with pale veins."""
        px, py = at(x, y)

        def leaf(h, turn, s, fill):
            vein = c["mix"](fill, paper, .38)
            return (f'<g transform="translate({1.5 * math.sin(h / 14):.1f} -{h}) rotate({turn}) scale({s})">'
                    + p("M0 0C-5 -3 -8 -8 -6.5 -13C-6 -17 -14 -20 -14 -29C-14 -38 -6 -42 0 -40C6 -42 14 -38 14 -29C14 -20 6 -17 6.5 -13C8 -8 5 -3 0 0Z", fill)
                    + line("M0 0V-35M0 -13L-4 -16M0 -13L4 -16M0 -21L-8 -27M0 -21L8 -27M0 -28L-7 -34M0 -28L7 -34", vein, 1.2) + "</g>")

        a, b = c["plant"], c["plant2"]
        leaves = ((74, -8, .86, a), (70, 48, .95, b), (68, -52, 1, a), (58, 82, .8, a), (54, -84, .85, b),
                  (42, 66, .78, b), (38, -70, .72, a), (28, 84, .6, a), (27, -88, .58, b), (44, 14, .74, b))
        return (f'<g transform="translate({px:.1f} {py:.1f}) scale({size})">' + line("M0 -14C2 -34 -2 -54 1 -76", c["wood"], 3)
                + "".join(leaf(*q) for q in leaves)
                + p("M-13 -19H13L9.500 0C5 3.500 -5 3.500 -9.500 0Z", pot["key"]) + p("M4 -19H13L9.500 0C7 2 5 2.500 3 2.600Z", pot["shade"])
                + p("M-14 -21H14V-16H-14Z", pot["dk"]) + "</g>")

    wall, wall2, sofa, chair = c["wall"], c["wall2"], A, c["chair"]
    soft = lambda t: dict(light=c["mix"](t["light"], paper, .35), key=t["light"], shade=t["key"])     # cushions catch more light
    dx, dy = at(6.6, 6.9)

    def seat(x, y, z):
        return at(x + 2, y + 6, z)

    def smooth(points, fill):
        """A closed soft curve through points on the chair."""
        q = [seat(*s) for s in points]
        d = "M%.1f %.1f" % q[0]
        for i in range(len(q)):
            a, b, e, g = q[i - 1], q[i], q[(i + 1) % len(q)], q[(i + 2) % len(q)]
            d += "C%.1f %.1f %.1f %.1f %.1f %.1f" % (b[0] + (e[0] - a[0]) / 6, b[1] + (e[1] - a[1]) / 6, e[0] - (g[0] - b[0]) / 6, e[1] - (g[1] - b[1]) / 6, *e)
        return p(d + "Z", fill)

    pan = [(.2, .1, 2), (.9, -.05, 1.9), (1.7, .02, 1.98), (2.15, .4, 1.88), (2.25, 1.05, 1.8), (2.15, 1.7, 1.88), (1.7, 2.08, 1.98), (.9, 2.15, 1.9), (.2, 2, 2), (.35, 1.05, 1.82)]
    body = [
        # floor slab and walls, with a thick top edge
        box(0, 0, -.8, 10, 10, .8, dict(light=c["floor"], key=c["slab"], shade=c["slab2"]), 0),
        left(0, 10, 0, 7.6, wall), right(0, 10, 0, 7.6, wall2),
        face([(0, 0, 7.6), (0, 10, 7.6), (-.6, 10, 7.6), (-.6, -.6, 7.6), (10, -.6, 7.6), (10, 0, 7.6)], c["edge"]),
        face([(0, 10, -.8), (0, 10, 7.6), (-.6, 10, 7.6), (-.6, 10, -.8)], c["edge2"]),
        face([(10, 0, -.8), (10, 0, 7.6), (10, -.6, 7.6), (10, -.6, -.8)], c["edge2"]),
        # window with a hill view, then curtains
        left(3.4, 7, 2.9, 6.3, c["frame"], 3), left(3.6, 6.8, 3.1, 6.1, c["view"]),
        face([(0, 3.6, 3.1), (0, 6.8, 3.1), (0, 6.8, 4), (0, 5.6, 4.7), (0, 4.6, 4.1), (0, 3.6, 4.6)], c["hill"]),
        left(5.14, 5.28, 3.1, 6.1, c["frame"]),
        *(left(y, y + .45, 2.1, 6.6, f, 1) for y, f in ((2.5, P["key"]), (2.95, P["shade"]), (3.4, P["key"]), (6.7, P["key"]), (7.15, P["shade"]), (7.6, P["key"]))),
        line("M%.1f %.1fL%.1f %.1f" % (*at(0, 2.2, 6.75), *at(0, 8.4, 6.75)), ink, 3),
        # picture with a sun and a hill
        right(4.1, 7.1, 4.3, 6.8, c["frame"], 3), right(4.35, 6.85, 4.55, 6.55, A["pale"]),
        face([(4.35, 0, 4.55), (6.85, 0, 4.55), (6.85, 0, 5.2), (5.9, 0, 5.7), (5.1, 0, 5), (4.35, 0, 5.3)], L["key"]),
        '<circle cx="%.1f" cy="%.1f" r="5" fill="%s"/>' % (*at(5.2, 0, 6), A["key"]),
        # rug
        face([(3.5, 4.3, 0), (9.2, 4.3, 0), (9.2, 9.2, 0), (3.5, 9.2, 0)], c["rug"], 8),
        face([(3.95, 4.75, 0), (8.75, 4.75, 0), (8.75, 8.75, 0), (3.95, 8.75, 0)], c["rug2"], 4),
        face([(4.15, 4.95, 0), (8.55, 4.95, 0), (8.55, 8.55, 0), (4.15, 8.55, 0)], c["rug"], 3),
        # corner plant, behind the seats
        fig(1.75, 1.25, 1.08, P),
        # couch on the right wall: round cushions and round arms, with no frame behind them
        *(line("M%.1f %.1fL%.1f %.1f" % (*at(x, y, .5), *at(x, y, 0)), c["wood"], 4) for x, y in ((3.9, 3), (9.3, 3), (9.3, .8))),
        roll("x", 3.8, 9.4, .5, 3.1, .35, 1.2, .2, sofa),
        roll("x", 4.1, 6.62, .35, 1.6, 1, 3.15, .6, sofa), roll("x", 6.62, 9.15, .35, 1.6, 1, 3.15, .6, sofa),
        roll("y", .35, 3.2, 3.4, 4.35, .35, 2.15, .47, sofa),
        roll("x", 4.3, 6.65, 1.3, 3.3, 1.05, 1.72, .33, soft(sofa)), roll("x", 6.65, 9, 1.3, 3.3, 1.05, 1.72, .33, soft(sofa)),
        face([(4.75, 1.9, 1.85), (5.55, 1.75, 1.85), (5.55, 1.6, 2.6), (4.75, 1.75, 2.6)], P["key"], 9),
        roll("y", .35, 3.2, 8.95, 9.9, .35, 2.15, .47, sofa),
        # moulded dining chair with dowel legs, facing the sofa
        *(line("M%.1f %.1fL%.1f %.1f" % (*seat(*a), *seat(*b)), c["wood"], 3.6) for a, b in (
            ((.55, .6, 1.8), (-.05, .05, 0)), ((.55, 1.5, 1.8), (-.05, 2.05, 0)), ((1.5, .6, 1.8), (2.1, .05, 0)), ((1.5, 1.5, 1.8), (2.1, 2.05, 0)))),
        *(line("M%.1f %.1fL%.1f %.1f" % (*seat(*a), *seat(*b)), ink, 1.2) for a, b in (
            ((.25, .3, .9), (1.5, 1.5, 1.75)), ((1.8, .3, .9), (.55, 1.5, 1.75)), ((.25, 1.8, .9), (1.5, 1.5, 1.75)), ((1.8, 1.8, .9), (.55, 1.5, 1.75)))),
        smooth([(x, y, z - .28) for x, y, z in pan], chair["shade"]),
        smooth([(.2, .1, 1.95), (-.08, -.05, 2.8), (-.36, .1, 3.75), (-.5, .55, 4.2), (-.52, 1.05, 4.28), (-.5, 1.55, 4.2), (-.36, 2, 3.75), (-.08, 2.15, 2.8), (.2, 2, 1.95), (.5, 1.05, 1.85)], chair["key"]),
        smooth(pan, chair["light"]),
        # dachshund asleep on the rug
        f'<g transform="translate({dx - 33:.1f} {dy - 22:.1f}) scale(.68)">',
        line("M9 30C1 33 -7 31 -12 25", c["dog"], 4.4),
        p("M6 30C4 20 12 13 26 13C42 13 56 15 68 17C74 12 82 10 89 12C94 14 98 19 104 22C109 24 110 29 105 30C98 32 92 32 86 32C80 36 70 37 60 37H18C10 37 7 34 6 30Z", c["dog"]),
        p("M66 37C69 32 79 32 88 33L95 34C99 35 99 39 95 39H68Z", c["dogshade"]), p("M14 37C13 27 27 24 33 34L39 35C43 36 43 39.500 39 39.500H18Z", c["dogshade"]),
        line("M69 18C70 24 70 29 68 35", c["collar"], 3.8),
        p("M80 11C73 13 70 21 72 29C74 35 83 34 85 27C87 20 87 12 80 11Z", c["dog2"]),
        line("M91 20Q94.500 22.500 97.500 20.500", c["dogface"], 1.9), f'<ellipse cx="106" cy="25.500" rx="3.2" ry="2.7" fill="{c["dogface"]}"/>', "</g>",
    ]
    return svg("".join(body), c["backdrop"], "A cosy isometric living room with a fiddle leaf fig and a dachshund asleep on the rug", "fine")
