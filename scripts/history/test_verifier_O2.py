"""Pinned verifier built for the -O2 compiler: proofs from -O2, from -O0, from the trojaned compiler; timing on the 52 programs."""
import os, pathlib, subprocess, tempfile, time, statistics as st, csv
from concurrent.futures import ThreadPoolExecutor
H = pathlib.Path.home(); W = H/"zk-chibicc/essai_opt"; A = H/"zk-chibicc/depots/zk-compilation-improvements"; P = H/"zk-chibicc/cosmic-turtle"
V = H/".cache/zk-chibicc-O2/debug/verifier-pinned"; OLD = H/"zk-chibicc/replique/sorties"
C = {"libsodium": W/"campaign_O2_libsodium", "openssl": W/"campaign_O2_openssl"}
same = 0; names = []
for lib, d in C.items():
    for s in sorted(d.glob("*.s")):
        ref = W/"asm"/f"O0_guest_{lib}-programs_{s.stem}.s"; same += s.read_bytes() == ref.read_bytes(); names.append((lib, s.stem))
print(f"proved assembly identical to -O0: {same}/{len(names)}")
def run(src, receipt):
    with tempfile.TemporaryDirectory() as d:   # empty folder: no compiler on disk
        t = time.monotonic(); r = subprocess.run([V], cwd=d, capture_output=True, text=True, env=os.environ | {"VC_INPUT": str(src), "VC_RECEIPT": str(receipt), "VC_ASSEMBLY": f"{d}/a.s"})
        return time.monotonic() - t, r.returncode == 0 and pathlib.Path(f"{d}/a.s").exists(), (r.stderr.strip().splitlines() or [""])[-1][:90]
S = P/"libsodium-programs/crypto_auth.c"
for case, src, rec in (("-O2 proof, composite", S, C["libsodium"]/"crypto_auth.composite"), ("-O2 proof, succinct", S, C["libsodium"]/"crypto_auth.succinct"),
                       ("-O0 proof (authors' compiler), succinct", S, OLD/"campagne_cuda/crypto_auth.court"), ("trojaned compiler proof", S, pathlib.Path("/home/ewenb/zk-chibicc/replique/sorties/todo/piege.crypto_auth.brut")),
                       ("-O2 proof, modified source", P/"libsodium-programs-input-tamper/crypto_auth.c", C["libsodium"]/"crypto_auth.succinct")):
    t, ok, err = run(src, rec) if rec.exists() else (0, None, "missing " + str(rec))
    print(f"{case}: {'ACCEPTED' if ok else 'rejected'} {t:.3f} s {'' if ok else err}")
def five(x):
    lib, n = x; return [run(P/f"{lib}-programs/{n}.c", C[lib]/f"{n}.succinct") for _ in range(5)]
R = [five(x) for x in names]
assert all(ok for r in R for _, ok, _ in r)
m = [st.median(t for t, _, _ in r) for r in R]
print(f"{len(R)} succinct -O2 proofs accepted; whole program, median per file: min {min(m):.3f} median {st.median(m):.3f} max {max(m):.3f} s (sequential)")
