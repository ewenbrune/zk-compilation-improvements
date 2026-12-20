"""Proving time with gcc -O2: 3 rounds, 6 files, three compilers in rotating order."""
import csv, os, pathlib, re, statistics as st, subprocess, sys, tempfile
A = pathlib.Path(__file__).resolve().parents[1]; P = pathlib.Path(os.environ.get("COSMIC", A.parent / "cosmic-turtle")); O = os.environ["TOOL"]
F = ["openssl/cbc_enc", "libsodium/crypto_auth", "libsodium/stream_xsalsa20", "libsodium/crypto_box_easy", "openssl/ecx_s390x", "libsodium/codecs"]
G = {"O0": "replication/guest", "O2": "guest_O2", "shared_O2": "guest_shared_O2"}; N = list(G)
E = os.environ | {"LD_LIBRARY_PATH": "/usr/lib/wsl/lib"}; OUT = A / "results/optimized"; OUT.mkdir(parents=True, exist_ok=True); rows = []
with open(OUT / "proving.csv", "w", newline="") as f, tempfile.TemporaryDirectory() as d:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["round", "file", "compiler", "segments", "user_cycles", "total_cycles", "proving_s"])
    for k in range(3):
        for x in F:
            lib, name = x.split("/")
            for g in N[k:] + N[:k]:
                r = subprocess.run([O, "prove", P / f"{lib}-programs/{name}.c", "19", f"{d}/p"], env=E | {"GUEST": str(A / G[g] / "out/main")}, capture_output=True, text=True, check=True)
                v = dict(re.findall(r"(\w+)=(\S+)", r.stdout)); l = [k + 1, name, g, v["segments"], v["user_cycles"], v["cycles"], v["proving_s"]]
                rows.append(l); w.writerow(l); f.flush(); print(*l, flush=True)
for x in F:
    n = x.split("/")[1]; print(n, *(f"| {g} {st.median(float(l[6]) for l in rows if l[1] == n and l[2] == g):.1f} s" for g in G))
