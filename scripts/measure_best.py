"""Best version (pinned image ID + succinct proofs): whole verification time on the 52 programs, 5 runs each."""
import csv, os, pathlib, statistics as st, subprocess, tempfile, time
A = pathlib.Path(__file__).resolve().parents[1]; R = A / "replication/results"; P = pathlib.Path(os.environ.get("COSMIC", A.parent / "cosmic-turtle"))
V = pathlib.Path(os.environ["CARGO_TARGET_DIR"]) / "debug/verifier-pinned"
PROOFS = pathlib.Path(os.environ.get("PROOFS", R)); OUT = A / "results/best"; OUT.mkdir(exist_ok=True); rows = []
for campaign, folder in (("campaign_cuda", "libsodium-programs"), ("campaign_cuda_openssl", "openssl-programs")):
    for l in csv.DictReader(open(R / campaign / "results.csv", newline="")):
        if not l["proving_s"]: continue
        times = []
        for _ in range(5):
            with tempfile.TemporaryDirectory() as d:   # empty folder: no compiler on disk
                env = os.environ | {"VC_INPUT": str(P / folder / f"{l['name']}.c"), "VC_RECEIPT": str(PROOFS / campaign / f"{l['name']}.succinct"), "VC_ASSEMBLY": f"{d}/a.s"}
                t = time.monotonic(); subprocess.run([V], cwd=d, env=env, capture_output=True, check=True); times.append(time.monotonic() - t)
                assert pathlib.Path(f"{d}/a.s").stat().st_size
        rows.append([campaign, l["name"], l["segments"], *(f"{f(times):.4f}" for f in (st.median, min, max))])
assert len(rows) == 52
with open(OUT / "verification.csv", "w", newline="") as f: csv.writer(f, lineterminator="\n").writerows([["campaign", "name", "segments", "median_s", "min_s", "max_s"], *rows])
m = [float(r[3]) for r in rows]; print(f"52 accepted; whole program, median per file: min {min(m):.3f} s, median {st.median(m):.3f} s, max {max(m):.3f} s")
