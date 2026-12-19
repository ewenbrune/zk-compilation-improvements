set -e
. ~/.cargo/env; export PATH=$PATH:~/.risc0/bin CARGO_TARGET_DIR=~/.cache/zk-chibicc LD_LIBRARY_PATH=/usr/lib/wsl/lib
sed -n 128,160p ~/.cargo/registry/src/*/risc0-zkvm-3.2.0/src/guest/env/mod.rs
A=~/zk-chibicc/depots/zk-compilation-improvements; Q=~/zk-chibicc/replique; P=~/zk-chibicc/cosmic-turtle; cd $A
mkdir -p verifieur_constante/src/bin sorties/alea
cat > verifieur_constante/src/bin/etats.rs <<'R'
//! Affiche l'empreinte de la mémoire à la fin de chaque morceau d'un reçu brut : elle est publique.
use risc0_zkvm::{sha::Digestible, Receipt};

fn main() -> anyhow::Result<()> {
    for chemin in std::env::args().skip(1) {
        let recu: Receipt = bincode::deserialize(&std::fs::read(&chemin)?)?;
        let etats: Vec<String> = recu.inner.composite()?.segments.iter()
            .map(|s| Ok(s.claim.as_value()?.post.digest().to_string()[..16].to_string()))
            .collect::<anyhow::Result<_>>()?;
        println!("{chemin}: {}", etats.join(" "));
    }
    Ok(())
}
R
cargo build --offline -p verifier-constante --bin etats 2>&1 | grep -E "^error|Finished" -A9
# 1. Assembleur identique sur les 52 fichiers (exécution sans preuve).
export T=$(mktemp -d) O=~/.cache/zk-chibicc/release/outil A P Q
t() { l=$1; n=$2; d=campagne_cuda; [ $l = openssl ] && d=campagne_cuda_openssl; GUEST=$A/guest_alea/out/main $O executer $P/$l-programs/$n.c 19 $T/$l.$n.s >/dev/null 2>&1; cmp -s $T/$l.$n.s $Q/sorties/$d/$n.s && echo identique || echo "DIFFERENT $l $n"; }; export -f t
(for f in $Q/sorties/campagne_cuda/*.brut; do echo libsodium $(basename $f .brut); done; for f in $Q/sorties/campagne_cuda_openssl/*.brut; do echo openssl $(basename $f .brut); done) | xargs -P6 -L1 bash -c 't $0 $1' | sort | uniq -c
# 2. Preuves alternées, carte seule.
C=~/.cache/zk-chibicc-cuda/release/outil
for i in 1 2 3; do for g in guest guest_alea; do [ $g = guest ] && b=replication/guest || b=guest_alea
 echo "$i $g $(GUEST=$b/out/main $C prouver $P/libsodium-programs/crypto_auth.c 19 $T/$g.$i | grep -oE 'preuve_s=\S+|utiles=\S+|morceaux=\S+' | tr '\n' ' ')"; done; done
(cd $T; ~/.cache/zk-chibicc/debug/etats guest.1 guest.2 guest.3 guest_alea.1 guest_alea.2 guest_alea.3)
GUEST=guest_alea/out/main $O verifier $P/libsodium-programs/crypto_auth.c $T/guest_alea.1 3
GUEST=replication/guest/out/main $O verifier $P/libsodium-programs/crypto_auth.c $T/guest_alea.1 1 2>&1 | head -1 | cut -c1-70
rm -rf $T
