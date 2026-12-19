"""Répète preuve et compression : 5 tours, 6 fichiers, guest de septembre et guest à réserve partagée, en alternance."""
import csv, pathlib, re, statistics as st, subprocess, os
A = pathlib.Path(__file__).resolve().parents[1]; R = A / "replication"; P = pathlib.Path(os.environ.get("COSMIC", A.parent / "cosmic-turtle"))
O = os.environ["OUTIL"]; T = pathlib.Path("/tmp/rep"); T.mkdir(exist_ok=True)
F = ["openssl/cbc_enc", "libsodium/crypto_auth", "libsodium/stream_xsalsa20", "libsodium/crypto_box_easy", "openssl/ecx_s390x", "libsodium/codecs"]
E = os.environ | {"LD_LIBRARY_PATH": "/usr/lib/wsl/lib"}
def outil(guest, *a):
    r = subprocess.run([O, *map(str, a)], cwd=A, env=E | {"GUEST": ("replication/" if guest == "guest" else "") + f"{guest}/out/main"}, capture_output=True, text=True, check=True)
    return dict(re.findall(r"(\w+)=(\S+)", r.stdout))
def temp(): return subprocess.run(["/usr/lib/wsl/lib/nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip()
(A / "sorties/repetitions").mkdir(exist_ok=True); lignes = []
with open(A / "sorties/repetitions/mesures.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["tour", "fichier", "guest", "morceaux", "preuve_s", "compression_s", "temperature"])
    for tour in range(1, 6):
        for x in F:
            lib, nom = x.split("/")
            # L'ordre des deux guests s'inverse à chaque tour, pour ne pas en favoriser un.
            for g in (("guest", "guest_partage") if tour % 2 else ("guest_partage", "guest")):
                c = temp(); p = outil(g, "prouver", P / f"{lib}-programs/{nom}.c", 19, T / "brut")
                # La compression part de la preuve : elle ne dépend pas du guest, une seule mesure par tour.
                k = outil(g, "compresser", T / "brut", T / "court")["compression_s"] if g == "guest" else ""
                l = [tour, nom, g, p["morceaux"], p["preuve_s"], k, c]; lignes.append(l); w.writerow(l); f.flush()
for x in F:
    nom = x.split("/")[1]
    def s(g, i): v = [float(l[i]) for l in lignes if l[1] == nom and l[2] == g]; return f"{st.median(v):.1f} [{min(v):.1f} ; {max(v):.1f}]"
    print(nom, "| septembre", s("guest", 4), "| partagee", s("guest_partage", 4), "| compression", s("guest", 5))
