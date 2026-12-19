"""Repeats proving and compression: 5 rounds, 6 files, September guest and shared-arena guest, alternating."""
import csv, pathlib, re, statistics as st, subprocess, os
A = pathlib.Path(__file__).resolve().parents[1]; R = A / "replication"; P = pathlib.Path(os.environ.get("COSMIC", A.parent / "cosmic-turtle"))
O = os.environ["TOOL"]; T = pathlib.Path("/tmp/rep"); T.mkdir(exist_ok=True)
F = ["openssl/cbc_enc", "libsodium/crypto_auth", "libsodium/stream_xsalsa20", "libsodium/crypto_box_easy", "openssl/ecx_s390x", "libsodium/codecs"]
E = os.environ | {"LD_LIBRARY_PATH": "/usr/lib/wsl/lib"}
def tool(guest, *a):
    r = subprocess.run([O, *map(str, a)], cwd=A, env=E | {"GUEST": ("replication/" if guest == "guest" else "") + f"{guest}/out/main"}, capture_output=True, text=True, check=True)
    return dict(re.findall(r"(\w+)=(\S+)", r.stdout))
def temp(): return subprocess.run(["/usr/lib/wsl/lib/nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip()
(A / "results/repeats").mkdir(exist_ok=True); rows = []
with open(A / "results/repeats/measurements.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["round", "file", "guest", "segments", "proving_s", "compression_s", "temperature"])
    for round in range(1, 6):
        for x in F:
            lib, name = x.split("/")
            # The order of the two guests is reversed each round, so as not to favor one.
            for g in (("guest", "guest_shared") if round % 2 else ("guest_shared", "guest")):
                c = temp(); p = tool(g, "prove", P / f"{lib}-programs/{name}.c", 19, T / "composite")
                # Compression starts from the proof: it does not depend on the guest, one measurement per round.
                k = tool(g, "compress", T / "composite", T / "succinct")["compression_s"] if g == "guest" else ""
                l = [round, name, g, p["segments"], p["proving_s"], k, c]; rows.append(l); w.writerow(l); f.flush()
for x in F:
    name = x.split("/")[1]
    def s(g, i): v = [float(l[i]) for l in rows if l[1] == name and l[2] == g]; return f"{st.median(v):.1f} [{min(v):.1f} ; {max(v):.1f}]"
    print(name, "| september", s("guest", 4), "| shared", s("guest_shared", 4), "| compression", s("guest", 5))
