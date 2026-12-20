"""Executes (without proving) every optimization level on the 52 programs; compares assembly and cycles."""
import csv, os, pathlib, re, subprocess, hashlib, time, sys
from concurrent.futures import ThreadPoolExecutor
H = pathlib.Path.home(); W = H/"zk-chibicc/essai_opt"; R = H/"zk-chibicc/depots/zk-compilation-improvements/replication/results"; P = H/"zk-chibicc/cosmic-turtle"
TOOL = H/".cache/zk-chibicc-cuda/release/tool"; E = os.environ | {"LD_LIBRARY_PATH": "/usr/lib/wsl/lib"}
files = [(c, f, l["name"]) for c, f in (("campaign_cuda","libsodium-programs"),("campaign_cuda_openssl","openssl-programs")) for l in csv.DictReader(open(R/c/"results.csv", newline="")) if l["proving_s"]]
assert len(files) == 52
jobs = [(o, g, *x) for x in files for o in ("O0","O1","O2","O3","Os") for g in ("guest","guest_shared")]
(W/"asm").mkdir(exist_ok=True)
def run(j):
    o, g, c, folder, n = j; a = W/"asm"/f"{o}_{g}_{folder}_{n}.s"
    r = subprocess.run([TOOL,"execute",P/folder/f"{n}.c","19",a], env=E|{"GUEST":str(W/o/g/"out/main")}, capture_output=True, text=True)
    if r.returncode: return [o,g,folder,n,"","","FAIL "+r.stderr.strip()[:80]]
    m = re.search(r"cycles=(\d+) po2=\[(.*)\]", r.stdout)
    return [o,g,folder,n,m[1],len(m[2].split(",")),hashlib.sha256(a.read_bytes()).hexdigest()]
t = time.time(); print(len(jobs), jobs[0]); one = run(jobs[0]); print(one, f"{time.time()-t:.1f}s", flush=True)
with ThreadPoolExecutor(int(sys.argv[1])) as ex: rows = list(ex.map(run, jobs))
with open(W/"execution.csv","w",newline="") as f: csv.writer(f,lineterminator="\n").writerows([["level","guest","library","name","cycles","segments","asm_sha256"],*rows])
ref = {(r[2],r[3]): r for r in rows if r[0]=="O0" and r[1]=="guest"}
for o in ("O0","O1","O2","O3","Os"):
    for g in ("guest","guest_shared"):
        s=[r for r in rows if r[0]==o and r[1]==g]; ok=sum(r[6]==ref[r[2],r[3]][6] for r in s); bad=[r[3]+" "+r[6][:60] for r in s if r[6].startswith("FAIL")]
        cy=sum(int(r[4] or 0) for r in s); seg=sum(int(r[5] or 0) for r in s); c0=sum(int(r[4]) for r in ref.values())
        print(f"{o} {g:13} same_asm={ok}/52 cycles={cy/1e6:.1f}M ({(cy/c0-1)*100:+.1f}%) segments={seg} {bad[:2]}")
print(f"{time.time()-t:.0f}s")
