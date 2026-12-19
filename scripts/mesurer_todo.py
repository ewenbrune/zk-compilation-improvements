"""Vérificateur des auteurs, avant et après leur TODO : temps complets (5 essais) et remplacement du compilateur."""
import os, pathlib, shutil, statistics as st, subprocess, tempfile, time
A = pathlib.Path(__file__).resolve().parents[1]; R = A / "replication"; P = pathlib.Path(os.environ.get("COSMIC", A.parent / "cosmic-turtle"))
T = pathlib.Path(os.environ["CARGO_TARGET_DIR"]) / "debug"
V = {"avant": T / "verifier", "apres": T / "verifier-constante"}
def lancer(version, guest, source, recu):
    with tempfile.TemporaryDirectory() as d:
        os.symlink((R if guest == "guest" else A) / guest, f"{d}/guest")
        env = os.environ | {"VC_INPUT": str(source), "VC_RECEIPT": str(recu), "VC_ASSEMBLY": f"{d}/a.s"}
        t = time.monotonic(); r = subprocess.run([V[version]], cwd=d, env=env, capture_output=True, text=True); t = time.monotonic() - t
        asm = pathlib.Path(f"{d}/a.s"); return t, r.returncode == 0, asm.read_text() if asm.exists() else "", r.stderr.strip()[:110]
S = P / "libsodium-programs"; C = pathlib.Path(os.environ.get("PREUVES", R / "sorties/campagne_cuda")); L = []
def dire(*a): L.append(" ".join(map(str, a))); print(L[-1], flush=True)
for nom in ("crypto_auth", "codecs"):
    for forme in ("brut", "court"):
        for v in V:
            # La version d'avant met environ 28 s : 5 essais en brut, 1 seul en compressé (même coût fixe).
            r = [lancer(v, "guest", S / f"{nom}.c", C / f"{nom}.{forme}") for _ in range(5 if forme == "brut" or v == "apres" else 1)]
            assert all(x[1] for x in r), r
            t = [x[0] for x in r]; dire(f"{nom} {forme} {v}: mediane {st.median(t):.3f} s min {min(t):.3f} max {max(t):.3f} essais {len(t)}")
dire("== securite (accepte ?)")
SOURCE = S / "crypto_auth.c"; piege = A / "sorties/todo/piege.crypto_auth.brut"
for v in V:
    for cas, g, s, r in (("honnete", "guest", SOURCE, C / "crypto_auth.brut"), ("source alteree", "guest", P / "libsodium-programs-input-tamper/crypto_auth.c", C / "crypto_auth.brut"),
                         ("compilateur remplace sur le disque", "guest_piege", SOURCE, piege), ("preuve du compilateur piege, disque intact", "guest", SOURCE, piege)):
        t, ok, asm, err = lancer(v, g, s, r); dire(f"{v} | {cas}: accepte={ok} piege_dans_asm={chr(10).join(['  mov $0, %rax','  ret']) in asm} {t:.2f} s {err}")
(A / "sorties/todo/mesures.txt").write_text("\n".join(L) + "\n")
