"""Graphiques avant et après, tracés depuis les mesures du dépôt. Sans dépendance."""
import csv, pathlib, re, statistics as st
A = pathlib.Path(__file__).resolve().parents[1]; F = A / "figures"; F.mkdir(exist_ok=True)
AVANT, APRES, ENCRE, GRIS, GRILLE = "#257de0", "#f47230", "#191919", "#666666", "#e7e7e7"

def fr(v, n): return f"{v:.{n}f}".replace(".", ",")
def ecrire(nom, l, h, corps):
    (F / f"{nom}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {l} {h}" width="{l}" height="{h}" font-family="Arial, Helvetica, sans-serif" font-size="12" fill="{GRIS}"><rect width="{l}" height="{h}" fill="#fff"/>\n' + "\n".join(corps) + "</svg>\n")
def titre(t, sous): return f'<text x="20" y="28" font-size="15" font-weight="700" fill="{ENCRE}">{t}</text><text x="20" y="47">{sous}</text>'
def legende(a, b, y):
    return f'<rect x="20" y="{y-10}" width="11" height="11" rx="2" fill="{AVANT}"/><text x="37" y="{y}" fill="{ENCRE}">{a}</text><rect x="240" y="{y-10}" width="11" height="11" rx="2" fill="{APRES}"/><text x="257" y="{y}" fill="{ENCRE}">{b}</text>'
def barres(nom, t, sous, noms, donnees, grad, unite, dec):
    """donnees : [(étiquette, [valeurs avant], [valeurs après])] ; barre = médiane, trait = min à max."""
    x0, l, y0, pas = 190, 560, 96, 56; h = len(donnees) * pas; px = lambda v: x0 + l * v / grad[-1]
    o = [titre(t, sous), legende(*noms, 74)]
    for g in grad: o.append(f'<path d="M{px(g):.1f} {y0}v{h}" stroke="{GRILLE}"/><text x="{px(g):.1f}" y="{y0+h+17}" text-anchor="middle">{g}</text>')
    o.append(f'<text x="{x0+l/2}" y="{y0+h+36}" text-anchor="middle">{unite}</text>')
    for i, (e, *series) in enumerate(donnees):
        y = y0 + i * pas + 8; o.append(f'<text x="{x0-10}" y="{y+23}" text-anchor="end" fill="{ENCRE}">{e}</text>')
        for j, v in enumerate(series):
            m, yy = st.median(v), y + j * 20; larg = max(px(m) - x0, 1.5); r = min(4, larg / 2); assert max(v) <= grad[-1]
            o.append(f'<path d="M{x0} {yy}h{larg-r:.1f}q{r:.1f} 0 {r:.1f} {r:.1f}v{18-2*r:.1f}q0 {r:.1f} -{r:.1f} {r:.1f}h-{larg-r:.1f}z" fill="{(AVANT, APRES)[j]}"/>')
            if px(max(v)) - px(min(v)) > 2: o.append(f'<path d="M{px(min(v)):.1f} {yy+9}H{px(max(v)):.1f}m0 -4v8M{px(min(v)):.1f} {yy+5}v8" stroke="{ENCRE}" fill="none"/>')
            o.append(f'<text x="{px(max(v))+7:.1f}" y="{yy+13}" fill="{ENCRE}">{fr(m, dec(m))} s</text>')
    ecrire(nom, 820, y0 + h + 50, o)

# 1. Empreinte fixée : temps complet du vérificateur (médiane, min, max relevés par mesurer_todo.py).
v = {}
for l in (A / "sorties/todo/mesures.txt").read_text().splitlines():
    if m := re.match(r"(\w+) (brut|court) (avant|apres): mediane (\S+) s min (\S+) max (\S+) essais", l): v[m[1], m[2], m[3]] = [float(m[5]), float(m[4]), float(m[6])]
barres("verification", "Empreinte fixée : temps de vérification complet", "Barre : médiane de 5 essais (1 seul pour « avant » en compressé). Trait : minimum et maximum.",
       ("Avant (empreinte recalculée)", "Après (empreinte fixée)"),
       [(f"{n}, {'brute' if f == 'brut' else 'compressée'}", v[n, f, "avant"], v[n, f, "apres"]) for n in ("crypto_auth", "codecs") for f in ("brut", "court")],
       [0, 10, 20, 30, 40], "Temps (s)", lambda m: 1 if m > 10 else 2)
# 2. Réserve partagée : temps de preuve, 5 tours.
d = {}
for l in csv.DictReader(open(A / "sorties/repetitions/mesures.csv", newline="")): d.setdefault((l["fichier"], int(l["morceaux"]) if l["guest"] == "guest" else 0), []).append(float(l["preuve_s"]))
fichiers = sorted((k for k in d if k[1]), key=lambda k: k[1])
barres("preuve", "Réserve mémoire partagée : temps de preuve", "Barre : médiane de 5 tours. Trait : minimum et maximum. Entre parenthèses : nombre de morceaux.",
       ("Avant (six réserves)", "Après (une réserve partagée)"), [(f"{n} ({m})", d[n, m], d[n, 0]) for n, m in fichiers], [0, 20, 40, 60, 80, 100, 120], "Temps de preuve (s)", lambda m: 1)
# 3. Compression : les 52 programmes.
P = [l for c in ("campagne_cuda", "campagne_cuda_openssl") for l in csv.DictReader(open(A / "replication/sorties" / c / "resultats.csv", newline="")) if l["preuve_s"]]; assert len(P) == 52
o = [titre("Compression des preuves : effet selon la longueur du calcul", "52 programmes de libsodium et d'OpenSSL, une preuve chacun."), legende("Preuve brute", "Preuve compressée", 74)]
def panneau(x0, t, uy, gy, series):
    y0, l, h = 124, 240, 200; gx = [0, 20, 40, 60, 80]; px = lambda v: x0 + l * v / 80; py = lambda v: y0 + h - h * v / gy[-1]
    o.append(f'<text x="{x0}" y="{y0-14}" font-size="13" font-weight="600" fill="{ENCRE}">{t}</text>')
    for g in gx: o.append(f'<path d="M{px(g)} {y0}v{h}" stroke="{GRILLE}"/><text x="{px(g)}" y="{y0+h+17}" text-anchor="middle">{g}</text>')
    for g in gy: o.append(f'<path d="M{x0} {py(g):.1f}h{l}" stroke="{GRILLE}"/><text x="{x0-7}" y="{py(g)+4:.1f}" text-anchor="end">{g}</text>')
    o.append(f'<text x="{x0+l/2}" y="{y0+h+36}" text-anchor="middle">Nombre de morceaux</text><text transform="translate({x0-38} {y0+h/2}) rotate(-90)" text-anchor="middle">{uy}</text>')
    for c, f in series:
        for p in P:
            x, y = px(int(p["morceaux"])), py(f(p)); assert 0 <= f(p) <= gy[-1]; s = f'fill="{c}" fill-opacity="0.8" stroke="#fff"'
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" {s}/>' if c == AVANT else f'<path d="M{x:.1f} {y-5:.1f}l5 9h-10z" {s}/>')
panneau(65, "(a) Taille", "Taille (Mo)", [0, 5, 10, 15, 20], [(AVANT, lambda p: int(p["brut_o"]) / 2**20), (APRES, lambda p: int(p["court_o"]) / 2**20)])
panneau(395, "(b) Vérification seule", "Temps (ms)", [0, 200, 400, 600, 800, 1000], [(AVANT, lambda p: float(p["verif_brut_ms"])), (APRES, lambda p: float(p["verif_court_ms"]))])
panneau(725, "(c) Temps ajouté pour compresser", "Temps (s)", [0, 20, 40, 60, 80], [(APRES, lambda p: float(p["compression_s"]))])
ecrire("compression", 990, 375, o)
