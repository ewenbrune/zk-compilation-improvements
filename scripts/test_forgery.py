"""Tries to fool the verifiers: a fake receipt (RISC Zero development mode), then succinct proofs with one bit changed."""
import os, pathlib, random, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
A = pathlib.Path(__file__).resolve().parents[1]; R = A / "replication"; P = pathlib.Path(os.environ.get("COSMIC", A.parent / "cosmic-turtle"))
T = pathlib.Path(os.environ["CARGO_TARGET_DIR"]) / "debug"; PROOFS = pathlib.Path(os.environ.get("PROOFS", R / "results")) / "campaign_cuda"; L = []
def say(*a): L.append(" ".join(map(str, a))); print(L[-1], flush=True)
def run(program, name, receipt, dev=None):
    with tempfile.TemporaryDirectory() as d:
        os.symlink(R / "guest", f"{d}/guest"); pathlib.Path(f"{d}/r").write_bytes(receipt)
        env = {k: v for k, v in os.environ.items() if k != "RISC0_DEV_MODE"} | ({"RISC0_DEV_MODE": dev} if dev else {})
        r = subprocess.run([T / program], cwd=d, env=env | {"VC_INPUT": str(P / f"libsodium-programs/{name}.c"), "VC_RECEIPT": f"{d}/r", "VC_ASSEMBLY": f"{d}/a.s"}, capture_output=True, text=True)
        asm = pathlib.Path(f"{d}/a.s"); assert asm.exists() == (r.returncode == 0)
        reason = next((l for l in r.stderr.splitlines() if l.startswith("Error") or "Inconsistent" in l), "")
        return r.returncode == 0, asm.read_text() if asm.exists() else "", reason[:90]
with tempfile.TemporaryDirectory() as d:
    subprocess.run([T / "fake_receipt", P / "libsodium-programs/crypto_auth.c", f"{d}/fake"], check=True); fake = pathlib.Path(f"{d}/fake").read_bytes()
honest = {n: (PROOFS / f"{n}.succinct").read_bytes() for n in ("crypto_auth", "codecs")}
cases = [(p, e, k) for p in ("verifier", "verifier-pinned") for e in (None, "1") for k in ("fake", "honest")]
with ThreadPoolExecutor(4) as ex: out = list(ex.map(lambda c: run(c[0], "crypto_auth", fake if c[2] == "fake" else honest["crypto_auth"], c[1]), cases))
for (p, e, k), (ok, asm, reason) in zip(cases, out):
    say(f"{p} | {k} receipt | RISC0_DEV_MODE {'=1' if e else 'unset'} | {'ACCEPTED' if ok else 'rejected'} | {asm.strip() if k == 'fake' and ok else reason}")
random.seed(1)
for name, data in honest.items():
    def flip(i, bit):
        b = bytearray(data); b[i] ^= 1 << bit; return run("verifier-pinned", name, bytes(b))[0]
    tries = [(i, random.randrange(8)) for i in random.sample(range(len(data)), 1000)]
    with ThreadPoolExecutor(8) as ex: n = sum(ex.map(lambda t: flip(*t), tries))
    say(f"verifier-pinned | {name}, succinct, one bit changed at random | {n} accepted of {len(tries)}")
(A / "results/best/forgery.txt").write_text("\n".join(L) + "\n")
