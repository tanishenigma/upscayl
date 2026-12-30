#!/usr/bin/env python3
"""Generates data.blood from the renderer's own SVG geometry and lucide-react.
usage: python3 -I gen.py <repo> <path to node_modules/lucide-react (1.89.0)>"""
import math, re, sys, pathlib

REPO, LUCIDE = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
R = REPO / "renderer"
OUT = pathlib.Path(__file__).resolve().parent / "data.blood"

# ---------- SVG path -> subpaths of segments: (p0,p1) line or (p0,c1,c2,p1) cubic
def arc(p0, rx, ry, rot, large, sweep, p1):
    if p0 == p1: return []
    if not rx or not ry: return [(p0, p1)]
    rx, ry = abs(rx), abs(ry); f = math.radians(rot); cf, sf = math.cos(f), math.sin(f)
    dx, dy = (p0[0]-p1[0])/2, (p0[1]-p1[1])/2
    x, y = cf*dx+sf*dy, -sf*dx+cf*dy
    l = x*x/rx/rx + y*y/ry/ry
    if l > 1: rx *= math.sqrt(l); ry *= math.sqrt(l)
    num = max(0, rx*rx*ry*ry - rx*rx*y*y - ry*ry*x*x)
    k = math.sqrt(num/(rx*rx*y*y + ry*ry*x*x)) * (-1 if large == sweep else 1)
    cx_, cy_ = k*rx*y/ry, -k*ry*x/rx
    cx, cy = cf*cx_-sf*cy_+(p0[0]+p1[0])/2, sf*cx_+cf*cy_+(p0[1]+p1[1])/2
    a0 = math.atan2((y-cy_)/ry, (x-cx_)/rx)
    da = math.atan2((-y-cy_)/ry, (-x-cx_)/rx) - a0
    if sweep and da < 0: da += 2*math.pi
    if not sweep and da > 0: da -= 2*math.pi
    n = max(1, math.ceil(abs(da)/(math.pi/2) - 1e-6)); h = da/n; t = 4/3*math.tan(h/4)
    def pt(a, u=0.0):
        ex, ey = rx*(math.cos(a)-u*math.sin(a)), ry*(math.sin(a)+u*math.cos(a))
        return (cx+cf*ex-sf*ey, cy+sf*ex+cf*ey)
    out, cur = [], p0
    for i in range(n):
        a, b = a0+i*h, a0+(i+1)*h
        end = p1 if i == n-1 else pt(b)
        out.append((cur, pt(a, t), pt(b, -t), end)); cur = end
    return out

NUM = re.compile(r"\s*,?\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)")
def path(d):
    subs, segs, i = [], [], 0
    cur = start = (0.0, 0.0); cmd = None; last2 = lastq = None
    def num():
        nonlocal i
        m = NUM.match(d, i); i = m.end(); return float(m.group(1))
    def flag():
        nonlocal i
        while d[i] in " ,": i += 1
        i += 1; return int(d[i-1])
    def flush(closed):
        nonlocal segs
        if segs: subs.append((segs, closed))
        segs = []
    while True:
        while i < len(d) and d[i] in " ,\n\t": i += 1
        if i >= len(d): break
        if d[i].isalpha(): cmd = d[i]; i += 1
        rel = cmd.islower(); c = cmd.upper()
        def pt():
            x, y = num(), num()
            return (cur[0]+x, cur[1]+y) if rel else (x, y)
        c2 = q = None
        if c == "Z":
            if math.dist(cur, start) > 1e-4: segs.append((cur, start))
            cur = start; flush(True)
        elif c == "M":
            flush(False); cur = start = pt(); cmd = "l" if rel else "L"
        elif c in "LHV":
            if c == "L": p = pt()
            elif c == "H": x = num(); p = (cur[0]+x if rel else x, cur[1])
            else: y = num(); p = (cur[0], cur[1]+y if rel else y)
            segs.append((cur, p)); cur = p
        elif c in "CS":
            c1 = pt() if c == "C" else ((2*cur[0]-last2[0], 2*cur[1]-last2[1]) if last2 else cur)
            c2 = pt(); p = pt(); segs.append((cur, c1, c2, p)); cur = p
        elif c in "QT":
            q = pt() if c == "Q" else ((2*cur[0]-lastq[0], 2*cur[1]-lastq[1]) if lastq else cur)
            p = pt()
            segs.append((cur, (cur[0]+2/3*(q[0]-cur[0]), cur[1]+2/3*(q[1]-cur[1])), (p[0]+2/3*(q[0]-p[0]), p[1]+2/3*(q[1]-p[1])), p)); cur = p
        elif c == "A":
            rx, ry, rot = num(), num(), num(); la, sw = flag(), flag(); p = pt()
            segs += arc(cur, rx, ry, rot, la, sw, p); cur = p
        else: raise ValueError(cmd)
        last2, lastq = c2, q
    flush(False)
    return subs

# ---------- elements -> path d
def to_d(tag, a):
    g = lambda k, d=0.0: float(a.get(k, d))
    if tag == "path": return a["d"]
    if tag == "line": return f"M{g('x1')} {g('y1')}L{g('x2')} {g('y2')}"
    if tag in ("polyline", "polygon"):
        return "M" + a["points"] + ("z" if tag == "polygon" else "")
    if tag in ("circle", "ellipse"):
        cx, cy = g("cx"), g("cy"); rx = g("rx", a.get("r", 0)); ry = g("ry", a.get("r", 0))
        return f"M{cx-rx} {cy}A{rx} {ry} 0 1 0 {cx+rx} {cy}A{rx} {ry} 0 1 0 {cx-rx} {cy}z"
    if tag == "rect":
        x, y, w, h = g("x"), g("y"), g("width"), g("height")
        rx = min(g("rx", a.get("ry", 0)), w/2); ry = min(g("ry", rx), h/2)
        if not rx: return f"M{x} {y}h{w}v{h}h{-w}z"
        return (f"M{x+rx} {y}h{w-2*rx}a{rx} {ry} 0 0 1 {rx} {ry}v{h-2*ry}a{rx} {ry} 0 0 1 {-rx} {ry}"
                f"h{-(w-2*rx)}a{rx} {ry} 0 0 1 {-rx} {-ry}v{-(h-2*ry)}a{rx} {ry} 0 0 1 {rx} {-ry}z")
    raise ValueError(tag)

def shape(d, stroke=2.0, fill=False, alpha=1.0):
    return dict(subs=path(d), stroke=stroke, fill=fill, alpha=alpha)

# ---------- triangulation (ear clipping, holes by containment depth)
def flatten(segs, tol=0.12):
    pts = [segs[0][0]]
    def cub(p0, c1, c2, p1, n=0):
        dx, dy = p1[0]-p0[0], p1[1]-p0[1]; L = math.hypot(dx, dy)
        far = max((abs((c[0]-p0[0])*dy-(c[1]-p0[1])*dx)/L if L > 1e-9 else math.dist(c, p0)) for c in (c1, c2))
        if far <= tol or n > 8: pts.append(p1); return
        m = lambda a, b: ((a[0]+b[0])/2, (a[1]+b[1])/2)
        a, b, c = m(p0, c1), m(c1, c2), m(c2, p1); ab, bc = m(a, b), m(b, c); o = m(ab, bc)
        cub(p0, a, ab, o, n+1); cub(o, bc, c, p1, n+1)
    for s in segs:
        if len(s) == 2: pts.append(s[1])
        else: cub(*s)
    out = []
    for p in pts:
        if not out or math.dist(p, out[-1]) > 0.02: out.append(p)
    while len(out) > 1 and math.dist(out[0], out[-1]) <= 0.02: out.pop()
    return out

def area(p): return sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(p, p[1:]+p[:1]))/2
def cross(o, a, b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
def inside(p, poly):
    r = False
    for a, b in zip(poly, poly[1:]+poly[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0]+(p[1]-a[1])*(b[0]-a[0])/(b[1]-a[1]): r = not r
    return r
def segx(p, q, a, b):
    return cross(p, q, a)*cross(p, q, b) < -1e-12 and cross(a, b, p)*cross(a, b, q) < -1e-12

def bridge(outer, holes):
    for h in sorted(holes, key=lambda h: -max(p[0] for p in h)):
        j = max(range(len(h)), key=lambda i: h[i][0]); m = h[j]
        edges = [(a, b) for poly in [outer]+holes for a, b in zip(poly, poly[1:]+poly[:1])]
        for i in sorted(range(len(outer)), key=lambda i: math.dist(outer[i], m)):
            if not any(segx(m, outer[i], a, b) for a, b in edges): break
        outer = outer[:i+1] + h[j:] + h[:j+1] + outer[i:]
    return outer

def ears(p):
    idx = list(range(len(p))); tris = []
    while len(idx) > 3:
        for k in range(len(idx)):
            a, b, c = p[idx[k-1]], p[idx[k]], p[idx[(k+1) % len(idx)]]
            if cross(a, b, c) <= 1e-9: continue
            if any(q not in (a, b, c) and cross(a, b, q) >= 0 and cross(b, c, q) >= 0 and cross(c, a, q) >= 0
                   for q in (p[i] for i in idx)): continue
            tris.append((a, b, c)); del idx[k]; break
        else:
            k = min(range(len(idx)), key=lambda k: abs(cross(p[idx[k-1]], p[idx[k]], p[idx[(k+1) % len(idx)]])))
            del idx[k]
    if len(idx) == 3: tris.append(tuple(p[i] for i in idx))
    return tris

def triangulate(subs):
    polys = [q for q in (flatten(s) for s, _ in subs) if len(q) > 2]
    depth = [sum(inside(p[0], o) for j, o in enumerate(polys) if j != i) for i, p in enumerate(polys)]
    tris = []
    for i, p in enumerate(polys):
        if depth[i] % 2: continue
        o = p if area(p) > 0 else p[::-1]
        holes = [h if area(h) < 0 else h[::-1] for j, h in enumerate(polys) if depth[j] == depth[i]+1 and inside(h[0], p)]
        tris += ears(bridge(o, holes))
    return tris, polys

# ---------- sources
def attrs(s):
    a = {}
    for k, v1, v2 in re.findall(r'([A-Za-z0-9-]+)=(?:"([^"]*)"|\{(-?[\d.]+)\})', s):
        a[k] = v1 or v2
    return a
TAG = re.compile(r"<(?:motion\.)?(path|circle|rect|line|polyline|polygon|ellipse)\b((?:\{(?:[^{}]|\{[^{}]*\})*\}|[^<>{}]|\"[^\"]*\")*?)/?>", re.S)

src = (R / "components/animated-icons.tsx").read_text()
consts = {m.group(1): m.group(2) for m in re.finditer(r"^const ([A-Z][A-Z_]+)\s*=(.*?);$", src, re.M | re.S)}
PATHSTR = re.compile(r'"([Mm]\s*-?[\d.][\sMmLlHhVvCcSsQqTtAaZz\d.,-]*)"')

def block(name):
    m = re.search(rf"^export const {name}\b.*?(?=^export |^const [A-Z_]+|^function |\Z)", src, re.M | re.S)
    return m.group(0)

def custom(name):
    b = block(name)
    if name == "EyeToggleIcon": raise ValueError
    refs = [consts[c] for c in consts if re.search(rf"\b{c}\b", b) and not c.endswith(("VARIANTS", "DURATION"))]
    out, seen = [], set()
    def add(d, **kw):
        if d not in seen: seen.add(d); out.append(shape(d, **kw))
    for tag, body in TAG.findall(b):
        a = attrs(body)
        need = {"path": "d", "circle": "cx", "rect": "x", "line": "x1", "polyline": "points"}.get(tag)
        if need not in a: continue
        add(to_d(tag, a), fill=a.get("fill") == "currentColor")
    for blob in [b] + refs:
        for d in PATHSTR.findall(blob): add(d)
    for r in refs:
        for x, y in re.findall(r"cx: ([\d.]+), cy: ([\d.]+)", r):
            add(to_d("circle", dict(cx=x, cy=y, r=.5)), fill=True)
        if name == "LayoutGridIcon" and r.count("x: ") >= 4 and "y: " in r:
            for x, y in re.findall(r"\bx: ([\d.]+), y: ([\d.]+)", r):
                if float(x) < 3 or float(y) < 3: continue
                add(to_d("rect", dict(x=x, y=y, width=7, height=7, rx=1)))
    return out

def lucide_file(name):
    idx = (LUCIDE / "dist/esm/lucide-react.mjs").read_text()
    for imports, f in re.findall(r"export \{([^}]*)\} from '\./icons/([\w-]+)\.mjs'", idx):
        if re.search(rf"\bdefault as {name}(Icon)?\b", imports): return f
    raise KeyError(name)

def lucide(f):
    s = (LUCIDE / f"dist/esm/icons/{f}.mjs").read_text()
    i = s.index("node: [")
    node = s[i:s.index("\n};", i)]
    out = []
    for tag, body in re.findall(r'\[\s*"(\w+)",\s*\{(.*?)\}\s*\]', node, re.S):
        a = {k: v for k, v in re.findall(r'\b(\w+): "([^"]*)"', body)}
        out.append(shape(to_d(tag, a), fill=a.get("fill") == "currentColor"))
    assert out, f
    return out

def pascal(s): return "".join(w[:1].upper() + w[1:] for w in re.split(r"[-_]", s))

icons, names = {}, {}   # variant -> shapes, renderer name -> variant
CUSTOM = re.findall(r"^export const (\w+Icon) = createSvgIcon\(", src, re.M) + ["SparklesIcon"]
for n in CUSTOM:
    v = n[:-4]; icons[v] = custom(n); names[n] = v
# EyeToggleIcon: the two states
eye = block("EyeToggleIcon")
closed = [d for d in PATHSTR.findall(eye)][:5]
icons["EyeClosed"] = [shape(d) for d in closed]
icons["Eye"] = [shape(d) for d in PATHSTR.findall(eye)[5:]] + [shape(to_d("circle", dict(cx=12, cy=12, r=3)))]
names["EyeToggleIcon"] = "Eye"

# animated wrappers around a lucide glyph
for n, l in re.findall(r'createLucideAnimatedIcon\(\s*"(\w+)",\s*(\w+),', src):
    real = re.search(rf"(\w+) as {l}\b", src).group(1)
    f = lucide_file(re.sub(r"Icon$", "", real)); v = pascal(f); icons.setdefault(v, lucide(f)); names[n] = v

# every other lucide import in the renderer
for p in sorted(R.rglob("*.tsx")):
    if any(x in p.parts for x in ("node_modules", ".next", "out")) or p.name == "animated-icons.tsx": continue
    for body in re.findall(r'import\s*(?:type\s*)?\{([^}]*)\}\s*from\s*"lucide-react"', p.read_text()):
        for n in (x.strip().split(" as ")[0] for x in body.split(",")):
            if not n or n.endswith("LucideIcon") or n.startswith("type "): continue
            base = re.sub(r"Icon$", "", n)
            if base + "Icon" in CUSTOM: names[n] = base; continue
            f = lucide_file(base); v = pascal(f)
            if v in ("Trash2", "Settings", "Eraser") and v in icons: names[n] = v; continue
            icons.setdefault(v, lucide(f)); names[n] = v

# standalone SVG components / files in the renderer
def from_svg(text, default_stroke):
    out = []
    for tag, body in TAG.findall(text):
        a = attrs(body)
        if a.get("d") == "M0 0h24v24H0z" or (tag == "rect" and a.get("fill") == "none"): continue
        sec = "solar-secondary-opacity" in body or a.get("opacity") == "0.5"
        fill = a.get("fill") == "currentColor"
        out.append(shape(to_d(tag, a), stroke=0 if fill else float(a.get("stroke-width", default_stroke)), fill=fill, alpha=0.5 if sec else 1.0))
    return out
ic = R / "components/icons"
lib = (ic / "solar-library-icon.tsx").read_text()
icons["SolarLibrary"] = from_svg(lib, 1.5)
for s in icons["SolarLibrary"][:2]: s["alpha"] = 0.5   # the dimmed <g>
icons["SolarGallery"] = from_svg((ic / "solar-gallery-bold-duetone.tsx").read_text(), 1.5)
icons["GallerySend"] = from_svg((ic / "gallery-send.tsx").read_text(), 0)
icons["SidebarClosed"] = from_svg((ic / "sidebar-closed-svg.tsx").read_text(), 2)
icons["SidebarOpened"] = from_svg((ic / "sidebar-opened-svg.tsx").read_text(), 2)
def file_path(f): return re.search(r'\sd="([^"]+)"', (R / "public" / f).read_text()).group(1)
icons["AlertFilled"] = [shape(file_path("alert-icon.svg"), stroke=0, fill=True)]
d = file_path("down-arrow.svg")
icons["DownArrowFilled"] = [shape(d, stroke=0, fill=True)]
for s in icons["DownArrowFilled"]:   # viewBox 330 -> 24
    s["subs"] = [([tuple((x*24/330, y*24/330) for x, y in g) for g in segs], c) for segs, c in s["subs"]]
icons["ModalClose"] = [shape("m8.464 15.535l7.072-7.07m-7.072 0l7.072 7.07", stroke=1.5)]
rb = (R / "components/remove-background/index.tsx").read_text()
cur = rb[rb.index('className="size-7 overflow-visible"'):]; cur = cur[:cur.index("</svg>")]
icons["DropCursor"] = [shape(d) for d in PATHSTR.findall(cur)]

# ---------- emit
def f(x): return f"{x:.3f}".rstrip("0").rstrip(".") + ("" if "." in f"{x:.3f}".rstrip("0").rstrip(".") else ".0")
def P(*pts): return ", ".join(f(v) for p in pts for v in p)
def cost(s):   # strokes canvas.cubic_bezier emits at 4x
    if len(s) == 2: return 1
    p0, c1, c2, p1 = s
    e = 4*math.hypot(p1[0]-3*c2[0]+3*c1[0]-p0[0], p1[1]-3*c2[1]+3*c1[1]-p0[1])
    return 1 if e <= 5 else 2 if e <= 13.5 else 4 if e <= 108 else 8 if e <= 864 else 16

body, layers_of = [], {}
for v, shapes in icons.items():
    layers = [[[], 0, 0]]
    def put(line, strokes=0, tris=0):
        l = layers[-1]
        if l[1]+strokes > 250 or l[2]+tris > 126: layers.append([[], 0, 0]); l = layers[-1]
        l[0].append(line); l[1] += strokes; l[2] += tris
    for s in shapes:
        a = s["alpha"]
        if s["fill"]:
            tris, polys = triangulate(s["subs"])
            for t in tris: put(f"t(mut c, k, ink, {f(a)}, {P(*t)})", tris=1)
            # feathered rim: triangles alone are not antialiased
            if a == 1.0:
                for q in polys:
                    for p, r in zip(q, q[1:]+q[:1]): put(f"l(mut c, k, ink, {f(a)}, 0.3, {P(p, r)})", strokes=1)
        if s["stroke"] and not (s["fill"] and not s["stroke"]):
            for segs, _ in s["subs"]:
                for g in segs:
                    put(f"{'l' if len(g) == 2 else 'q'}(mut c, k, ink, {f(a)}, {f(s['stroke'])}, {P(*g)})", strokes=cost(g))
    layers_of[v] = len(layers)
    for i, l in enumerate(layers):
        body.append(f"priv fn i_{v}_{i}(mut c: ui.canvas.Ctx, k: f32, ink: ui.Color) {{\n    " + "\n    ".join(l[0]) + "\n}\n")

vs = sorted(icons)
o = ["/// GENERATED by gen.py. Lucide geometry: ISC, see LICENSE.lucide.", "namespace upscayl.icons", "",
     "@derive(Eq, Copy)", "pub enum Icon {"] + [f"    {v}" for v in vs] + ["}", "",
     f"pub const COUNT: u64 = {len(vs)}", "", "pub fn all(i: u64) -> Icon {", "    match i {"]
o += [f"        {n} => .{v}," for n, v in enumerate(vs[:-1])] + [f"        _ => .{vs[-1]},", "    }", "}", "", "pub fn name(i: Icon) -> str {", "    match i {"]
o += [f'        .{v} => "{v}",' for v in vs] + ["    }", "}", "", "pub fn layers(i: Icon) -> u64 {", "    match i {"]
o += [f"        .{v} => {layers_of[v]}," for v in vs if layers_of[v] > 1] + ["        _ => 1,", "    }", "}", "",
     "/// Paints one layer of `i` on the 24-unit grid scaled by `k`.", "pub fn paint(i: Icon, layer: u64, mut c: ui.canvas.Ctx, k: f32, ink: ui.Color) {", "    match i {"]
for v in vs:
    n = layers_of[v]
    if n == 1: o.append(f"        .{v} => i_{v}_0(mut c, k, ink),")
    else:
        arms = " else ".join(f"if layer == {i} {{ i_{v}_{i}(mut c, k, ink) }}" for i in range(n))
        o.append(f"        .{v} => {{ {arms} }}")
o += ["    }", "}", ""]
OUT.write_text("\n".join(o + body))
print(len(vs), "icons;", {v: n for v, n in layers_of.items() if n > 1})
