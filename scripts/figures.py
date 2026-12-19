"""Before and after charts, drawn from the repository's measurements. No dependency."""
import csv, pathlib, re, statistics as st
A = pathlib.Path(__file__).resolve().parents[1]; F = A / "figures"; F.mkdir(exist_ok=True)
BEFORE, AFTER, INK, GREY, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e7e7e7"

def fmt(v, n): return f"{v:.{n}f}"
def write(name, l, h, body):
    (F / f"{name}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {l} {h}" width="{l}" height="{h}" font-family="Arial, Helvetica, sans-serif" font-size="12" fill="{GREY}"><rect width="{l}" height="{h}" fill="#fff"/>\n' + "\n".join(body) + "</svg>\n")
def title(t, subtitle): return f'<text x="20" y="28" font-size="15" font-weight="700" fill="{INK}">{t}</text><text x="20" y="47">{subtitle}</text>'
def legend(a, b, y):
    return f'<rect x="20" y="{y-10}" width="11" height="11" rx="2" fill="{BEFORE}"/><text x="37" y="{y}" fill="{INK}">{a}</text><rect x="240" y="{y-10}" width="11" height="11" rx="2" fill="{AFTER}"/><text x="257" y="{y}" fill="{INK}">{b}</text>'
def bars(name, t, subtitle, names, data, ticks, unit, dec):
    """data: [(label, [values before], [values after])]; bar = median, line = min to max."""
    x0, l, y0, step = 190, 560, 96, 56; h = len(data) * step; px = lambda v: x0 + l * v / ticks[-1]
    o = [title(t, subtitle), legend(*names, 74)]
    for g in ticks: o.append(f'<path d="M{px(g):.1f} {y0}v{h}" stroke="{GRID}"/><text x="{px(g):.1f}" y="{y0+h+17}" text-anchor="middle">{g}</text>')
    o.append(f'<text x="{x0+l/2}" y="{y0+h+36}" text-anchor="middle">{unit}</text>')
    for i, (e, *series) in enumerate(data):
        y = y0 + i * step + 8; o.append(f'<text x="{x0-10}" y="{y+23}" text-anchor="end" fill="{INK}">{e}</text>')
        for j, v in enumerate(series):
            m, yy = st.median(v), y + j * 20; width_ = max(px(m) - x0, 1.5); r = min(4, width_ / 2); assert max(v) <= ticks[-1]
            o.append(f'<path d="M{x0} {yy}h{width_-r:.1f}q{r:.1f} 0 {r:.1f} {r:.1f}v{18-2*r:.1f}q0 {r:.1f} -{r:.1f} {r:.1f}h-{width_-r:.1f}z" fill="{(BEFORE, AFTER)[j]}"/>')
            if px(max(v)) - px(min(v)) > 2: o.append(f'<path d="M{px(min(v)):.1f} {yy+9}H{px(max(v)):.1f}m0 -4v8M{px(min(v)):.1f} {yy+5}v8" stroke="{INK}" fill="none"/>')
            o.append(f'<text x="{px(max(v))+7:.1f}" y="{yy+13}" fill="{INK}">{fmt(m, dec(m))} s</text>')
    write(name, 820, y0 + h + 50, o)

# 1. Pinned image ID: whole verifier time (median, min, max recorded by measure_todo.py).
v = {}
for l in (A / "results/todo/measurements.txt").read_text().splitlines():
    if m := re.match(r"(\w+) (composite|succinct) (before|after): median (\S+) s min (\S+) max (\S+) runs", l): v[m[1], m[2], m[3]] = [float(m[5]), float(m[4]), float(m[6])]
bars("verification", "Pinned image ID: whole verification time", "Bar: median of 5 runs (only 1 for Before with succinct). Line: minimum and maximum.",
       ("Before (image ID recomputed)", "After (image ID pinned)"),
       [(f"{n}, {f}", v[n, f, "before"], v[n, f, "after"]) for n in ("crypto_auth", "codecs") for f in ("composite", "succinct")],
       [0, 10, 20, 30, 40], "Time (s)", lambda m: 1 if m > 10 else 2)
# 2. Shared arena: proving time, 5 rounds.
d = {}
for l in csv.DictReader(open(A / "results/repeats/measurements.csv", newline="")): d.setdefault((l["file"], int(l["segments"]) if l["guest"] == "guest" else 0), []).append(float(l["proving_s"]))
files = sorted((k for k in d if k[1]), key=lambda k: k[1])
bars("proving", "Shared memory arena: proving time", "Bar: median of 5 rounds. Line: minimum and maximum. In parentheses: number of segments.",
       ("Before (six arenas)", "After (one shared arena)"), [(f"{n} ({m})", d[n, m], d[n, 0]) for n, m in files], [0, 20, 40, 60, 80, 100, 120], "Proving time (s)", lambda m: 1)
# 3. Compression: the 52 programs.
P = [l for c in ("campaign_cuda", "campaign_cuda_openssl") for l in csv.DictReader(open(A / "replication/results" / c / "results.csv", newline="")) if l["proving_s"]]; assert len(P) == 52
o = [title("Proof compression: effect by length of the computation", "52 programs from libsodium and OpenSSL, one proof each."), legend("Composite proof", "Succinct proof", 74)]
def panel(x0, t, uy, gy, series):
    y0, l, h = 124, 240, 200; gx = [0, 20, 40, 60, 80]; px = lambda v: x0 + l * v / 80; py = lambda v: y0 + h - h * v / gy[-1]
    o.append(f'<text x="{x0}" y="{y0-14}" font-size="13" font-weight="600" fill="{INK}">{t}</text>')
    for g in gx: o.append(f'<path d="M{px(g)} {y0}v{h}" stroke="{GRID}"/><text x="{px(g)}" y="{y0+h+17}" text-anchor="middle">{g}</text>')
    for g in gy: o.append(f'<path d="M{x0} {py(g):.1f}h{l}" stroke="{GRID}"/><text x="{x0-7}" y="{py(g)+4:.1f}" text-anchor="end">{g}</text>')
    o.append(f'<text x="{x0+l/2}" y="{y0+h+36}" text-anchor="middle">Number of segments</text><text transform="translate({x0-38} {y0+h/2}) rotate(-90)" text-anchor="middle">{uy}</text>')
    for c, f in series:
        for p in P:
            x, y = px(int(p["segments"])), py(f(p)); assert 0 <= f(p) <= gy[-1]; s = f'fill="{c}" fill-opacity="0.8" stroke="#fff"'
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" {s}/>' if c == BEFORE else f'<path d="M{x:.1f} {y-5:.1f}l5 9h-10z" {s}/>')
panel(65, "(a) Size", "Size (MB)", [0, 5, 10, 15, 20], [(BEFORE, lambda p: int(p["composite_bytes"]) / 2**20), (AFTER, lambda p: int(p["succinct_bytes"]) / 2**20)])
panel(395, "(b) Proof verification alone", "Time (ms)", [0, 200, 400, 600, 800, 1000], [(BEFORE, lambda p: float(p["composite_verify_ms"])), (AFTER, lambda p: float(p["succinct_verify_ms"]))])
panel(725, "(c) Time added by compression", "Time (s)", [0, 20, 40, 60, 80], [(AFTER, lambda p: float(p["compression_s"]))])
write("compression", 990, 375, o)
