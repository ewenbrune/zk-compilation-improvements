. ~/.cargo/env; export PATH=$PATH:~/.risc0/bin CARGO_TARGET_DIR=~/.cache/zk-chibicc TIMEFORMAT="%R s"
Z=~/zk-chibicc; cd $Z/replique; P=$Z/cosmic-turtle
sed -i '/^tracing-subscriber/d' verifieur_auteurs/Cargo.toml
python3 - <<'X'
import re,pathlib
p=pathlib.Path("verifieur_auteurs/src/main.rs"); t=p.read_text()
p.write_text(re.sub(r"    // Initialize tracing.*?\.init\(\);\n","",t,flags=re.S))
X
diff $P/verifier/src/main.rs verifieur_auteurs/src/main.rs
cargo build --offline -p verifier 2>&1 | grep -E "^error|Finished" 
V=$CARGO_TARGET_DIR/debug/verifier; C=~/.cache/zk-chibicc-cuda/release/outil; export LD_LIBRARY_PATH=/usr/lib/wsl/lib
echo "== assembleur, reserve partagee contre guest de septembre"
export V P; mkdir -p /tmp/part
ls $P/libsodium-programs/*.c $P/openssl-programs/*.c | GUEST=guest_partage/out/main xargs -P 8 -I{} sh -c 'b=$(basename {} .c); ~/.cache/zk-chibicc/release/outil executer {} 19 /tmp/part/$b.s >/dev/null 2>&1; for d in campagne_cuda campagne_cuda_openssl; do f=sorties/$d/$b.s; [ -f $f ] && { cmp -s $f /tmp/part/$b.s && echo identique || echo different; }; done' | sort | uniq -c
echo "== preuves"; mkdir -p /tmp/pv
for i in 1 2 3; do for g in guest guest_partage; do echo -n "$g crypto_auth : "; GUEST=$g/out/main $C prouver $P/libsodium-programs/crypto_auth.c 19 /tmp/pv/$g.crypto_auth | cut -c1-60; done; done
echo -n "guest_partage codecs : "; GUEST=guest_partage/out/main $C prouver $P/libsodium-programs/codecs.c 19 /tmp/pv/guest_partage.codecs | cut -c1-70; cp sorties/campagne_cuda/codecs.brut /tmp/pv/guest.codecs
echo "== verificateur des auteurs, temps complet"
for g in guest guest_partage; do mkdir -p /tmp/vx/$g; ln -sfn $PWD/$g /tmp/vx/$g/guest; for f in crypto_auth codecs; do for i in 1 2 3; do echo -n "$g $f : "; ( cd /tmp/vx/$g; time VC_INPUT=$P/libsodium-programs/$f.c VC_RECEIPT=/tmp/pv/$g.$f VC_ASSEMBLY=/tmp/vx/a.s $V > /tmp/vx/o.txt 2>&1 ) 2>&1 | tr '\n' ' '; tail -1 /tmp/vx/o.txt | cut -c1-40; done; done
echo -n "$g source alteree : "; ( cd /tmp/vx/$g; time VC_INPUT=$P/libsodium-programs-input-tamper/crypto_auth.c VC_RECEIPT=/tmp/pv/$g.crypto_auth $V > /tmp/vx/o.txt 2>&1 ) 2>&1 | tr '\n' ' '; tail -1 /tmp/vx/o.txt | cut -c1-70; done
