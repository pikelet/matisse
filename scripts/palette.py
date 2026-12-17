#!/usr/bin/env python3
"""Score, preview and export illustration palettes. Standard library only.

  palette.py shortlist --hunt hunt.json --traits warm,dark,accent [--near "#FF8669"] [-n 8]
  palette.py build     --hunt hunt.json --brief "..." --pick "sw:176|why" --pick "ch:<24 hex>|Cream, Sage and Rose|why" --pick "mu:cle-1916.1044|why" --out DIR
  palette.py export    DIR/palettes.json sw:176
  palette.py rebuild   DIR/palettes.json          (draw preview.html again after a template change)

Palette ids: sw = Sanzo Wada, ch = Color Hunt, cl = ColourLovers (backup only), mu = museum art.
"""
import argparse, hashlib, html, json, math, os, re, sys, tempfile, unicodedata
from bisect import bisect_left
from pathlib import Path

sys.dont_write_bytecode = True
import pictures

ROOT = Path(__file__).resolve().parent.parent
SOURCES = {"sw": "Sanzo Wada", "ch": "Color Hunt", "cl": "ColourLovers", "mu": "Museum art"}
HUES = dict(red=27, orange=55, yellow=100, green=145, teal=190, blue=255, purple=300, pink=355)
TRAITS = ["warm", "cool", "light", "dark", "muted", "vivid", "contrast", "soft", "accent"]
PER_SOURCE = 4        # every result shows this many palettes from each source
GREY = 0.035          # below this OKLCH chroma, a colour reads as a neutral
STEPS = ["deep", "main", "soft", "tint"]


# ---- colour maths (OKLCH) ----
def to_lch(h):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    r, g, b = (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in (r, g, b))
    l = (.4122214708 * r + .5363325363 * g + .0514459929 * b) ** (1 / 3)
    m = (.2119034982 * r + .6806995451 * g + .1073969566 * b) ** (1 / 3)
    s = (.0883024619 * r + .2817188376 * g + .6299787005 * b) ** (1 / 3)
    L = .2104542553 * l + .7936177850 * m - .0040720468 * s
    A = 1.9779984951 * l - 2.4285922050 * m + .4505937099 * s
    B = .0259040371 * l + .7827717662 * m - .8086757660 * s
    return L, math.hypot(A, B), math.degrees(math.atan2(B, A)) % 360


def to_hex(L, C, H):
    """Lower the chroma until the colour fits in sRGB."""
    while True:
        a, b = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))
        l = (L + .3963377774 * a + .2158037573 * b) ** 3
        m = (L - .1055613458 * a - .0638541728 * b) ** 3
        s = (L - .0894841775 * a - 1.2914855480 * b) ** 3
        rgb = (4.0767416621 * l - 3.3077115913 * m + .2309699292 * s,
               -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s,
               -.0041960863 * l - .7034186147 * m + 1.7076147010 * s)
        if C <= 0 or all(-.0005 <= v <= 1.0005 for v in rgb):
            break
        C = max(0, C - .004)
    enc = lambda v: 12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055
    return "#" + "".join(f"{round(255 * enc(min(1, max(0, v)))):02X}" for v in rgb)


def lab(h):
    L, C, H = to_lch(h)
    return L, C * math.cos(math.radians(H)), C * math.sin(math.radians(H))


def dist(a, b):
    return math.dist(lab(a), lab(b))


def hue_gap(a, b):
    return abs((a - b + 180) % 360 - 180)


def contrast(a, b):
    def lum(h):
        v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    x, y = sorted((lum(a), lum(b)))
    return (y + .05) / (x + .05)


# ---- sources ----
def norm(h):
    h = "#" + h.strip().lstrip("#").upper()
    if not re.fullmatch(r"#[0-9A-F]{6}", h):
        sys.exit(f"Not a 6-digit hex colour: {h}")
    return h


def load_sanzo():
    d = json.loads((ROOT / "data/sanzo-wada.json").read_text())
    return {f"sw:{n}": dict(id=f"sw:{n}", hexes=[c[1] for c in cs], names=[c[0] for c in cs],
                            ref=f"Combination {n}, {d['book']}", url=None)
            for n, cs in d["combinations"].items()}


def load_lovers():
    d = json.loads((ROOT / "data/colourlovers.json").read_text())
    return {f"cl:{i}": dict(id=f"cl:{i}", hexes=p, names=None, ref=f"ColourLovers set {i}, offline data", url=None)
            for i, p in enumerate(d["palettes"], 1)}


def load_museum():
    d = json.loads((ROOT / "data/museum-art.json").read_text())
    return {f"mu:{i}": dict(id=f"mu:{i}", hexes=["#" + h for h in colours.split()], names=None, title=title,
                            full=full[0] if full else title,     # the saved image shows the complete name
                            by=", ".join(x for x in (artist, date) if x), museum=d["museums"][i[:3]],
                            ref=", ".join(x for x in (title, artist, date, d["museums"][i[:3]]) if x), url=url)
            for i, title, artist, date, url, colours, *full in d["works"]}


def load_hunt(path):
    """hunt.json: one page object or a list. Page: {"url": ..., "codes": "code code" or [code]}."""
    if not path:
        return {}
    pages = json.loads(Path(path).read_text())
    out = {}
    for page in pages if isinstance(pages, list) else [pages]:
        codes = page["codes"].split() if isinstance(page["codes"], str) else page["codes"]
        for code in codes:
            code = code.lower()
            if not re.fullmatch(r"[0-9a-f]{24}", code):
                sys.exit(f"Not a Color Hunt palette code: {code}")
            out.setdefault(f"ch:{code}", dict(
                id=f"ch:{code}", hexes=["#" + code[i:i + 6].upper() for i in range(0, 24, 6)], names=None,
                ref=f"Color Hunt palette {code}", url=f"https://colorhunt.co/palette/{code}", found_on=page["url"]))
    return out


# ---- scoring ----
def stats(hexes):
    lch = [to_lch(h) for h in hexes]
    Ls, Cs = [x[0] for x in lch], [x[1] for x in lch]
    total = sum(Cs) or 1
    warm = sum(c * math.cos(math.radians(h - 60)) for _, c, h in lch) / total
    rest = sorted(Cs)[:-1]
    return dict(warm=warm, cool=-warm, light=sum(Ls) / len(Ls), dark=-sum(Ls) / len(Ls),
                vivid=sum(Cs) / len(Cs), muted=-sum(Cs) / len(Cs),
                contrast=max(Ls) - min(Ls), soft=min(Ls) - max(Ls),
                accent=max(Cs) - sum(rest) / len(rest))


def score_all(cands, traits, near):
    pool = [stats(p["hexes"]) for p in [*load_sanzo().values(), *load_lovers().values()]]
    ranks = {t: sorted(s[t] for s in pool) for t in traits if t in TRAITS}
    for p in cands:
        s, parts = stats(p["hexes"]), []
        for t in traits:
            if t in HUES:
                lch = [to_lch(h) for h in p["hexes"]]
                parts.append(sum(c for _, c, h in lch if hue_gap(h, HUES[t]) <= 30) / (sum(c for _, c, _ in lch) or 1))
            else:
                parts.append(bisect_left(ranks[t], s[t]) / len(pool))
        for n in near:
            parts.append(max(0, 1 - min(dist(n, h) for h in p["hexes"]) / .3))
        p["score"] = round(sum(parts) / len(parts), 3) if parts else 0
    return sorted(cands, key=lambda p: -p["score"])


def spread(a, b):
    one = lambda x, y: sum(min(dist(i, j) for j in y) for i in x) / len(x)
    return max(one(a, b), one(b, a))


def distinct(ranked, n):
    keep = []
    for p in ranked:
        if all(spread(p["hexes"], k["hexes"]) > .07 for k in keep):
            keep.append(p)
        if len(keep) == n:
            break
    return keep


# ---- roles ----
def ramp(members):
    """Four steps for one family. Each source colour keeps its exact hex in the nearest free step."""
    base = max(members, key=lambda h: to_lch(h)[1])
    _, C, H = to_lch(base)
    goal = dict(deep=.36, main=.60, soft=.78, tint=.93)
    fam = {}
    for h in sorted(members, key=lambda h: -to_lch(h)[1]):
        free = [s for s in STEPS if s not in fam]
        if free:
            fam[min(free, key=lambda s: abs(goal[s] - to_lch(h)[0]))] = h
    # Make the missing steps fit between the source steps, so the ramp always goes dark to light.
    for i, s in enumerate(STEPS):
        if s in fam:
            continue
        below = [to_lch(fam[x])[0] for x in STEPS[:i] if x in fam]
        above = [to_lch(fam[x])[0] for x in STEPS[i + 1:] if x in fam]
        lo, hi = (max(below) + .05 if below else .2), (min(above) - .05 if above else .96)
        L = min(max(goal[s], lo), hi) if lo <= hi else (lo + hi) / 2
        fam[s] = to_hex(L, C * dict(deep=.8, main=1, soft=.65, tint=.22)[s], H)
    fam = {s: h for s, h in zip(STEPS, sorted(fam.values(), key=lambda h: to_lch(h)[0]))}
    return dict(steps=fam, key=base)


def roles(hexes):
    """Ink and paper come from the palette when it has suitable colours. The rest group into families by hue."""
    left = sorted(dict.fromkeys(hexes), key=lambda h: to_lch(h)[0])
    darkest, lightest, ink, paper = left[0], left[-1], None, None
    if len(left) >= 4 and to_lch(darkest)[0] < .36:
        ink = left.pop(0)
    if len(left) >= 3 and to_lch(lightest)[0] > .9 and to_lch(lightest)[1] < .06:
        paper = left.pop()
    source = [x for x in (ink, paper) if x]
    ink = ink or to_hex(.25, min(.06, to_lch(darkest)[1]), to_lch(darkest)[2])
    paper = paper or to_hex(.97, min(.015, to_lch(lightest)[1]), to_lch(lightest)[2])

    groups = []
    for h in sorted(left, key=lambda h: -to_lch(h)[1]):
        _, C, H = to_lch(h)
        for g in groups:
            _, gc, gh = to_lch(g[0])
            same = (C < GREY and gc < GREY) or (C >= GREY and gc >= GREY and hue_gap(H, gh) < 22)
            if same and len(g) < 4:
                g.append(h)
                break
        else:
            groups.append([h])
    fams = [ramp(g) for g in groups]
    # Groups run from most to least chroma: the strongest is the accent, the next is the lead.
    # If one hue has the most source colours, it leads: an accent is the odd one out.
    top = max(range(len(groups)), key=lambda i: len(groups[i]))
    if len(groups) > 1 and len(groups[top]) > len(groups[1]):
        fams.insert(1, fams.pop(top))
    names = {1: ["lead"], 2: ["accent", "lead"]}.get(len(fams), ["accent", "lead", "partner", "partner2", "partner3"])
    named = dict(zip(names, fams))
    order = [n for n in ("lead", "partner", "partner2", "partner3", "accent") if n in named]
    return dict(ink=ink, paper=paper, families={n: named[n] for n in order},
                source_hexes=hexes, kept=source, ink_contrast=round(contrast(ink, paper), 1))


# ---- output ----
def mix(a, b, t):
    (L1, A1, B1), (L2, A2, B2) = lab(a), lab(b)
    L, A, B = L1 + (L2 - L1) * t, A1 + (A2 - A1) * t, B1 + (B2 - B1) * t
    return to_hex(L, math.hypot(A, B), math.degrees(math.atan2(B, A)) % 360)


def best(bg, *options):
    return max(options, key=lambda h: contrast(h, bg))


def picture_colours(r):
    """The largest shapes use exact source colours. Made tints and shades only support them."""
    def tone(f, key=None):
        key, steps = key or f["key"], list(f["steps"].values())
        L, C, H = to_lch(key)
        darker = [s for s in steps if to_lch(s)[0] < L - .08]
        lighter = [s for s in steps if to_lch(s)[0] > L + .08]
        lt = lighter[0] if lighter else mix(key, r["paper"], .5)
        if L > .85 and len(darker) > 1:     # a very pale key needs darker neighbours, or the shapes disappear
            return dict(key=key, lt=darker[-1], dk=darker[-2], pale=mix(key, r["paper"], .5))
        return dict(key=key, dk=darker[-1] if darker else to_hex(L * .72, C * .8, H), lt=lt, pale=lighter[1] if len(lighter) > 1 else mix(lt, r["paper"], .55))

    def apart(bg, options, gap=.14):
        return [h for h in options if dist(h, bg) > gap] or [best(bg, r["ink"], r["paper"])]

    f = r["families"]
    lead, accent = tone(f["lead"]), tone(f.get("accent", f["lead"]))
    if "partner" in f:
        partner = tone(f["partner"])
    else:   # two families or fewer: use another source colour from the lead family, or its darker step
        spare = [h for h in f["lead"]["steps"].values() if h in r["source_hexes"] and h != f["lead"]["key"]]
        partner = tone(f["lead"], spare[0] if spare else lead["dk"])
    same = "accent" not in f
    disc = lead["lt"] if same or dist(lead["key"], accent["key"]) < .16 else lead["key"]
    leaf = partner["key"] if dist(partner["key"], lead["pale"]) > .12 else partner["dk"]
    ground = apart(lead["dk"], (partner["key"], lead["key"], partner["dk"]), .1)[0]
    near = apart(partner["lt"], (lead["lt"], lead["key"], partner["key"]), .08)[0]
    sets = [(accent["key"], accent["lt"]), (r["paper"], accent["pale"]), (accent["lt"], accent["pale"]),
            (partner["pale"], partner["lt"]), (partner["key"], partner["lt"])]
    blooms = []
    for i in range(9):      # each lupin must stand out from the hills behind it
        back = (ground, lead["dk"]) if i < 5 else (near, partner["lt"])
        clear = [s for s in sets if all(dist(s[0], b) > .15 for b in back)] or [(best(near, r["ink"], r["paper"]), accent["key"])]
        blooms.append(clear[i % len(clear)])
    for t in (lead, partner, accent):      # light, key and shade are the three sides of a box
        t.update(light=mix(t["key"], t["lt"] if to_lch(t["lt"])[0] > to_lch(t["key"])[0] else r["paper"], .4), shade=mix(t["key"], t["dk"], .6))
    paper, ink = r["paper"], r["ink"]
    options = apart(paper, (partner["lt"], lead["lt"], accent["lt"], lead["pale"]), .12)
    options += [mix(paper, lead["dk"], .3), mix(paper, partner["dk"], .5)]
    options = [h for h in options if dist(h, accent["key"]) > .1] or options      # keep the sofa clear of the floor
    floor = next((h for h in options if to_lch(h)[0] > .58), options[0])      # a dark floor hides the furniture
    rug = apart(floor, (lead["key"], partner["key"], lead["dk"], accent["pale"]), .13)[0]
    chair = next((t for t in (lead, partner) if dist(t["key"], floor) > .12), tone(f["lead"], lead["dk"]))
    if "shade" not in chair:
        chair.update(light=mix(chair["key"], chair["lt"], .4), shade=mix(chair["key"], chair["dk"], .6))
    dog = apart(rug, (accent["dk"], accent["key"], paper), .22)[0]
    view = apart(lead["dk"], (accent["pale"], lead["pale"]), .2)[0]
    home = dict(mix=mix, wall=paper, wall2=mix(paper, lead["pale"], .45), edge=mix(paper, lead["pale"], .25), edge2=mix(paper, lead["lt"], .55),
                backdrop=apart(paper, (lead["pale"], lead["lt"]), .07)[0], floor=floor, slab=mix(floor, partner["dk"], .3),
                slab2=mix(floor, partner["dk"], .5), rug=rug, rug2=mix(rug, paper, .45), chair=chair, dog=dog,
                dogshade=mix(dog, ink, .35), wood=apart(floor, (accent["dk"], accent["key"], accent["lt"], ink), .16)[0], hill=apart(view, (lead["lt"], partner["lt"], lead["key"]), .1)[0], dog2=apart(dog, (accent["dk"], ink, accent["key"]), .15)[0], dogface=best(dog, ink, paper),
                collar=apart(dog, (partner["key"], paper, accent["key"]), .2)[0], view=view,
                frame=apart(paper, (partner["dk"], ink), .3)[0], plant=apart(paper, (lead["dk"], partner["dk"], ink), .3)[0],
                plant2=apart(paper, (partner["key"], lead["key"], partner["dk"], ink), .28)[0])
    # The cat's eyes, nose, mouth and whiskers are always the darkest lead colour, never white.
    # If they do not show on the fur, the fur gets lighter and the dark colour moves to the patches.
    face = min((lead["dk"], *f["lead"]["steps"].values()), key=lambda h: to_lch(h)[0])
    coats = [(accent["key"], accent["dk"], accent["lt"]), (accent["lt"], accent["key"], accent["pale"]),
             (accent["pale"], accent["key"], accent["lt"])]
    cat = next((x for x in coats if contrast(face, x[0]) >= 3), max(coats, key=lambda x: contrast(face, x[0])))
    cat = dict(zip(("fur", "patch", "tip"), cat))
    return dict(home, ink=r["ink"], paper=r["paper"], lead=lead, ground=ground, near=near, blooms=blooms,
                stalks=[max((r["ink"], f["lead"]["steps"]["deep"], lead["key"], lead["lt"], partner["lt"]),
                            key=lambda h: min(dist(h, b) for b in ((ground, lead["dk"]) if i < 5 else (near, partner["lt"])))) for i in range(9)],
                cypress=max((r["ink"], f["lead"]["steps"]["deep"], lead["key"]), key=lambda h: min(dist(h, b) for b in (accent["pale"], accent["lt"], partner["lt"], lead["dk"]))), partner=partner, accent=accent, same=same, disc=disc,
                stem=f["lead"]["steps"]["deep"], facet=mix(lead["lt"], lead["key"], .55),
                rock=tone(f["partner2"])["key"] if "partner2" in f else partner["dk"],
                top=next((h for h in (partner["lt"], partner["pale"], accent["pale"]) if dist(h, disc) > .12), r["paper"]),
                leaf=leaf, leaf2=partner["lt"] if leaf == partner["key"] and dist(partner["lt"], lead["pale"]) > .12 else leaf,
                face=face, cat=cat)


def card(p):
    r, e = p["roles"], html.escape
    c = picture_colours(r)
    names = p["names"] or [""] * len(p["hexes"])
    each = lambda make: "".join(make(h, n) for h, n in zip(p["hexes"], names))
    stripes = each(lambda h, n: f'<button style="background:{h}" data-hex="{h}" title="Copy {h}" aria-label="Copy {h}"></button>')
    codes = each(lambda h, n: f'<div><b>{h}</b>{"<br>" + e(n) if n else ""}</div>')
    src = set(p["hexes"])

    def swatch(h, seed):
        # A pale swatch gets an outline: the same colour, 5% darker.
        darker = "#" + "".join(f"{round(int(h[i:i + 2], 16) * .95):02X}" for i in (1, 3, 5))
        pale = darker if contrast(h, "#F3F3F3") < 1.25 else None
        return (f'<button class="paint{" src" if h in src else ""}" data-hex="{h}" title="Copy {h}">'
                f'{pictures.paint(h, p["id"] + seed, pale)}<span>{h}</span></button>')

    label = lambda n: re.sub(r"(\d)", r" \1", n)
    rows = "".join(f'<div class="role"><h4>{label(n)}</h4>{"".join(swatch(h, n + s) for s, h in f["steps"].items())}</div>'
                   for n, f in r["families"].items())
    rows += f'<div class="role"><h4>ink, paper</h4>{swatch(r["ink"], "ink")}{swatch(r["paper"], "paper")}</div>'
    kind = p["id"][:2]
    title = dict(sw="No. " + p["id"][3:], ch=e(p.get("title") or "Palette " + p["id"][3:9]), cl="Set " + p["id"][3:], mu=e(p.get("title", "")))[kind]
    name = p.get("title") or p["id"][3:9]     # used in the download file names
    if kind == "ch":
        name = name.replace(" and ", " ")
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower().replace("'", "")
    name = re.sub(r"[^a-z0-9]+", "-", name).strip("-")[:50].strip("-") or p["id"][3:]
    file = f'{SOURCES[kind].lower().replace(" ", "-")}-{name}'
    if p["url"]:
        title = f'<a href="{e(p["url"])}">{title}</a>'
    whole = f' data-name="{e(p["full"])}"' if p.get("full") else ""
    url = e(p["url"] or "")
    # The saved image gives the source in one line. The page has it in the section heading.
    credit = dict(sw="A Dictionary of Color Combinations • Sanzo Wada", ch=f"colorhunt.co • {url}", cl="Offline backup data • ColourLovers",
                  mu=f'{e(p.get("museum", ""))} • {e(p.get("by", ""))}')[kind]
    meta = dict(sw="A Dictionary of Color Combinations", ch=f'<a href="{url}">View on colorhunt.co</a>', cl="Offline backup data",
                mu=f'{e(p.get("by", ""))}<br>{e(p.get("museum", ""))}')[kind]
    return (f'<article><div class="pictures">{pictures.flowers(c)}{pictures.cat(c)}{pictures.valley(c)}{pictures.room(c)}</div>'
            f'<div class="plain"><div class="stripes">{stripes}</div><div class="codes">{codes}</div>'
            f'<div class="caption"><div><h3{whole}>{title}</h3><p data-credit="{credit}">{meta}</p></div><span class="badge {kind}">{SOURCES[kind]}</span></div></div>'
            f'<div class="get" data-file="{file}"><button class="image" aria-expanded="false">Save as image</button>'
            f'<button class="app" aria-expanded="false">Download palette file</button></div>'
            f'<p class="why">{e(p["why"])}</p><div class="roles">{rows}</div></article>')


def build(a):
    hunt, pool = load_hunt(a.hunt), {}
    pool.update(load_sanzo()); pool.update(load_lovers()); pool.update(load_museum()); pool.update(hunt)
    picks = []
    for raw in a.pick:
        pid, _, why = raw.partition("|")
        pid = pid.strip()
        if pid not in pool:
            sys.exit(f"{pid} is not in the source data. A Color Hunt pick must be in the --hunt file.")
        pick = dict(pool[pid])
        if pid.startswith("ch:"):      # Color Hunt does not name its palettes, so the pick gives a name made from the colours
            pick["title"], _, why = (s.strip() for s in why.partition("|"))
            if not why:
                sys.exit(f'{pid} needs a colour name: --pick "{pid}|Cream, Sage and Rose|why"')
        picks.append({**pick, "why": why.strip(), "roles": roles(pick["hexes"])})
    names = [p["title"] for p in picks if p["id"].startswith("ch:")]
    if len({n.lower() for n in names}) < len(names):
        sys.exit("Two Color Hunt palettes have the same name. Change one.")
    count = {k: sum(p["id"].startswith(k + ":") for p in picks) for k in SOURCES}
    if len({p["id"] for p in picks}) < len(picks):
        sys.exit("A palette is in the list twice.")
    for k in ("sw", "mu"):
        if count[k] != PER_SOURCE:
            sys.exit(f"Pick {PER_SOURCE} {SOURCES[k]} palettes ({k}:). You picked {count[k]}.")
    if count["ch"] + (count["cl"] if a.hunt_failed else 0) != PER_SOURCE:
        sys.exit(f"Pick {PER_SOURCE} Color Hunt palettes (ch:). You picked {count['ch']}. "
                 "If the site failed, pass --hunt-failed \"reason\" and use cl: palettes.")
    if count["cl"] and not a.hunt_failed:
        sys.exit("ColourLovers (cl:) is a backup. Use it only with --hunt-failed.")
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    notice = f"Color Hunt was not available: {a.hunt_failed}" if a.hunt_failed else ""
    data = dict(brief=a.brief, notice=notice, palettes=[{**p, "source": SOURCES[p["id"][:2]]} for p in picks])
    (out / "palettes.json").write_text(json.dumps(data, indent=1, ensure_ascii=False))
    write_page(out, data, show_tips=first_build())


def first_build():
    """True only for the first build in a Claude session. Every later build folds the tips, also when it makes the same page again."""
    session = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not session:
        return True
    note = Path(tempfile.gettempdir()) / f"matisse-{hashlib.sha256(session.encode()).hexdigest()[:16]}"
    try:
        note.touch(exist_ok=False)
    except FileExistsError:
        return False
    except OSError:
        pass
    return True


def rebuild(a):
    """Make preview.html again from palettes.json, for example after the page template changes."""
    path = Path(a.file)
    write_page(path.parent, json.loads(path.read_text()))


def heading(brief):
    """The page heading always ends with a period. A question mark or exclamation mark stays."""
    brief = brief.strip()
    return brief if brief.endswith(("?", "!")) else brief.rstrip(" .,;:\u2026") + "."


def write_page(out, data, show_tips=False):
    picks, notice = data["palettes"], data["notice"]
    if any(p["id"].startswith("mu:") and "full" not in p for p in picks):     # a page from before the complete names
        works = load_museum()
        picks = [{**p, **{k: works[p["id"]][k] for k in ("title", "full")}} if p["id"] in works else p for p in picks]
    blurb = dict(sw="Printed colour combinations by the Japanese artist Sanzo Wada, 1930s.",
                 ch="Four-colour palettes by the Color Hunt community.", cl="Offline backup data.",
                 mu="Colours measured from public domain paintings and prints in two museums.")
    body = "".join(f'<section><h2>{SOURCES[k]}</h2><p>{blurb[k]}</p><div class="grid">'
                   + "".join(card(p) for p in picks if p["id"].startswith(k + ":")) + "</div></section>"
                   for k in SOURCES if any(p["id"].startswith(k + ":") for p in picks))
    page = (ROOT / "assets/preview.html").read_text()
    if not show_tips:
        fold = '<details class="tips"><summary><span>Show tips</span><span>Hide tips</span></summary>'
        page = page.replace("<!--tips-->", fold).replace("<!--/tips-->", "</details>")
    page = page.replace("<!--tips-->", "").replace("<!--/tips-->", "")
    for key, val in (("{{NOTICE}}", f'<p class="notice">{html.escape(notice)}</p>' if notice else ""),
                     ("{{BODY}}", body), ("{{BRIEF}}", html.escape(data["brief"])), ("{{HEADING}}", html.escape(heading(data["brief"]))),
                     ("{{LOGO}}", (ROOT / "assets/logo.svg").read_text().strip())):
        page = page.replace(key, val)
    (out / "preview.html").write_text(page)
    print(out / "preview.html")


def shortlist(a):
    traits = [t.strip().lower() for t in a.traits.split(",") if t.strip()]
    bad = [t for t in traits if t not in TRAITS and t not in HUES]
    if bad:
        sys.exit(f"Unknown traits: {', '.join(bad)}. Use: {', '.join(TRAITS + list(HUES))}")
    near = [norm(h) for h in a.near]
    sanzo = [p for p in load_sanzo().values() if len(p["hexes"]) >= a.min_colours]
    groups = [("sw", sanzo), ("ch", list(load_hunt(a.hunt).values()))]
    if not a.hunt:
        groups[1] = ("cl", list(load_lovers().values()))
        print("No --hunt file. ColourLovers replaces Color Hunt. Tell the user.", file=sys.stderr)
    groups.append(("mu", [p for p in load_museum().values() if len(p["hexes"]) >= a.min_colours]))
    for kind, cands in groups:
        print(f"\n{SOURCES[kind]} ({len(cands)} palettes read)")
        for p in distinct(score_all(cands, traits, near), a.n):
            names = f"  ({', '.join(p['names'])})" if p["names"] else f"  ({p['ref']})" if kind == "mu" else ""
            print(f"  {p['score']:.2f}  {p['id']}  {' '.join(p['hexes'])}{names}")


def export(a):
    path = Path(a.file)
    data = {p["id"]: p for p in json.loads(path.read_text())["palettes"]}
    if a.id not in data:
        sys.exit(f"{a.id} is not in {path}. It has: {', '.join(data)}")
    p = data[a.id]; r = p["roles"]; stem = path.parent / a.id.replace(":", "-")
    flat = {f"{n}-{s}": h for n, f in r["families"].items() for s, h in f["steps"].items()}
    flat.update(ink=r["ink"], paper=r["paper"])
    note = f"{p['source']}: {p['ref']}" + (f" {p['url']}" if p["url"] else "")
    fam = {n.capitalize(): list(f["steps"].values()) for n, f in r["families"].items()}
    cells = "".join(f'<g><rect x="{(i % 4) * 120}" y="{(i // 4) * 110}" width="120" height="80" fill="{h}"/>'
                    f'<text x="{(i % 4) * 120 + 6}" y="{(i // 4) * 110 + 98}">{n} {h}</text></g>'
                    for i, (n, h) in enumerate(flat.items()))
    files = {
        ".json": json.dumps(p, indent=1, ensure_ascii=False),
        ".css": f"/* {note} */\n:root {{\n" + "".join(f"  --{n}: {h};\n" for n, h in flat.items()) + "}\n",
        ".fam.js": f"// {note}\n// Steps: deep, main, soft, tint. Paste into FAM in cut-gouache-studio.html.\n"
                   f"const PALETTE = {json.dumps(fam)};\nconst INK = '{r['ink']}', PAPER = '{r['paper']}';\n",
        ".svg": f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 {math.ceil(len(flat) / 4) * 110}" '
                f'font-family="sans-serif" font-size="10"><title>{html.escape(note)}</title>{cells}</svg>\n'}
    for ext, text in files.items():
        Path(str(stem) + ext).write_text(text)
        print(str(stem) + ext)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(required=True)
    s = sub.add_parser("shortlist"); s.set_defaults(run=shortlist)
    s.add_argument("--hunt"); s.add_argument("--traits", default=""); s.add_argument("--near", action="append", default=[])
    s.add_argument("--min-colours", type=int, default=3); s.add_argument("-n", type=int, default=10)
    b = sub.add_parser("build"); b.set_defaults(run=build)
    b.add_argument("--hunt"); b.add_argument("--brief", required=True); b.add_argument("--pick", action="append", required=True)
    b.add_argument("--hunt-failed", default=""); b.add_argument("--out", required=True)
    r = sub.add_parser("rebuild"); r.set_defaults(run=rebuild)
    r.add_argument("file", help="palettes.json")
    x = sub.add_parser("export"); x.set_defaults(run=export)
    x.add_argument("file"); x.add_argument("id")
    a = ap.parse_args(); a.run(a)


if __name__ == "__main__":
    main()
