"""The authors' verifier, before and after their TODO: whole-program times (5 runs) and compiler substitution."""
import os, pathlib, shutil, statistics as st, subprocess, tempfile, time
A = pathlib.Path(__file__).resolve().parents[1]; R = A / "replication"; P = pathlib.Path(os.environ.get("COSMIC", A.parent / "cosmic-turtle"))
T = pathlib.Path(os.environ["CARGO_TARGET_DIR"]) / "debug"
V = {"before": T / "verifier", "after": T / "verifier-pinned"}
def run(version, guest, source, receipt):
    with tempfile.TemporaryDirectory() as d:
        os.symlink((R if guest == "guest" else A) / guest, f"{d}/guest")
        env = os.environ | {"VC_INPUT": str(source), "VC_RECEIPT": str(receipt), "VC_ASSEMBLY": f"{d}/a.s"}
        t = time.monotonic(); r = subprocess.run([V[version]], cwd=d, env=env, capture_output=True, text=True); t = time.monotonic() - t
        asm = pathlib.Path(f"{d}/a.s"); return t, r.returncode == 0, asm.read_text() if asm.exists() else "", r.stderr.strip()[:110]
S = P / "libsodium-programs"; C = pathlib.Path(os.environ.get("PROOFS", R / "results/campaign_cuda")); L = []
def say(*a): L.append(" ".join(map(str, a))); print(L[-1], flush=True)
for name in ("crypto_auth", "codecs"):
    for form in ("composite", "succinct"):
        for v in V:
            # The earlier version takes about 28 s: 5 runs for composite, only 1 for succinct (same fixed cost).
            r = [run(v, "guest", S / f"{name}.c", C / f"{name}.{form}") for _ in range(5 if form == "composite" or v == "after" else 1)]
            assert all(x[1] for x in r), r
            t = [x[0] for x in r]; say(f"{name} {form} {v}: median {st.median(t):.3f} s min {min(t):.3f} max {max(t):.3f} runs {len(t)}")
say("== security (accepted?)")
SOURCE = S / "crypto_auth.c"; trojan = A / "results/todo/trojan.crypto_auth.composite"
for v in V:
    for case, g, s, r in (("honest", "guest", SOURCE, C / "crypto_auth.composite"), ("tampered source", "guest", P / "libsodium-programs-input-tamper/crypto_auth.c", C / "crypto_auth.composite"),
                         ("compiler substituted on disk", "guest_trojan", SOURCE, trojan), ("proof from the trojaned compiler, disk intact", "guest", SOURCE, trojan)):
        t, ok, asm, err = run(v, g, s, r); say(f"{v} | {case}: accepted={ok} trojan_in_asm={chr(10).join(['  mov $0, %rax','  ret']) in asm} {t:.2f} s {err}")
(A / "results/todo/measurements.txt").write_text("\n".join(L) + "\n")
