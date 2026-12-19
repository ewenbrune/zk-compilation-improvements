set -e
. ~/.cargo/env; export PATH=$PATH:~/.risc0/bin CARGO_TARGET_DIR=~/.cache/zk-chibicc
cd ~/zk-chibicc/replique; P=$HOME/zk-chibicc/cosmic-turtle
# 1. Leur vérificateur, avec l'empreinte fixée à la compilation (leur TODO).
mkdir -p verifieur_constante/src
sed 's/^name = "verifier"/name = "verifier-constante"/' verifieur_auteurs/Cargo.toml > verifieur_constante/Cargo.toml
grep -q build-dependencies verifieur_constante/Cargo.toml || cat >> verifieur_constante/Cargo.toml <<'T'

[build-dependencies]
risc0-zkvm = { version = "=3.2.0", default-features = false, features = ["client"] }
risc0-binfmt = { version = "=3.0.6", default-features = false }
risc0-zkos-v1compat = "=2.2.3"
T
cat > verifieur_constante/build.rs <<'R'
//! Applique le TODO des auteurs : l'empreinte du compilateur est calculée ici, une fois, et devient une constante.
use risc0_binfmt::ProgramBinary;
use risc0_zkos_v1compat::V1COMPAT_ELF;

fn main() {
    let guest = concat!(env!("CARGO_MANIFEST_DIR"), "/../guest/out/main");
    println!("cargo:rerun-if-changed={guest}");
    let elf = std::fs::read(guest).expect("compiler d'abord le guest");
    let id = risc0_zkvm::compute_image_id(&ProgramBinary::new(&elf, V1COMPAT_ELF).encode()).unwrap();
    println!("cargo:rustc-env=EMPREINTE={id}");
}
R
python3 - <<'X'
import re,pathlib
t=pathlib.Path("verifieur_auteurs/src/main.rs").read_text()
n=re.sub(r"    // Load built gcc program.*?let consensus_id = compute_image_id\(&consensus_elf\)\?;\n",
 '    // Empreinte du compilateur, fixée par build.rs.\n    let consensus_id: risc0_zkvm::Digest = hex::decode(env!("EMPREINTE"))?.as_slice().try_into()?;\n',t,flags=re.S)
assert n!=t
n=n.replace("use risc0_binfmt::ProgramBinary;\nuse risc0_zkos_v1compat::V1COMPAT_ELF;\n","").replace("use risc0_zkvm::{compute_image_id, Receipt};","use risc0_zkvm::Receipt;")
pathlib.Path("verifieur_constante/src/main.rs").write_text(n)
c=pathlib.Path("Cargo.toml"); s=c.read_text()
if "verifieur_constante" not in s: c.write_text(s.replace('"verifieur_auteurs"]','"verifieur_auteurs", "verifieur_constante"]'))
X
diff verifieur_auteurs/src/main.rs verifieur_constante/src/main.rs || true
cargo build --offline -p verifier -p verifier-constante 2>&1 | grep -E "^error|^warning: unus|Finished" -A6
# 2. Compilateur piégé : démonstration seulement.
rm -rf guest_piege; mkdir -p guest_piege/out/platform guest_piege/out/obj; cp guest/*.c guest/*.h guest/*.ld guest_piege/; cp guest/out/platform/platform.h guest_piege/out/platform/
python3 - <<'X'
import pathlib
p=pathlib.Path("guest_piege/codegen.c"); t=p.read_text(); a='    cg_log_print("%s:", fn->name);\n    current_fn = fn;\n'
assert t.count(a)==1
p.write_text(t.replace(a,a+'''    // PIÈGE DE DÉMONSTRATION : l'authentification réussit toujours, sans trace dans la source.
    if (!strcmp(fn->name, "crypto_auth_verify")) {
      cg_log_print("  mov $0, %%rax");
      cg_log_print("  ret");
    }
'''))
X
G=$HOME/zk-chibicc/gcc/riscv32im-linux-x86_64/bin/riscv32-unknown-elf-gcc
for f in guest_piege/*.c; do $G -nostartfiles -c $f -o guest_piege/out/obj/$(basename $f .c).o -Iguest_piege -D DEFINE_ZKVM 2>/dev/null & done; wait
$G -nostartfiles guest_piege/out/obj/*.o -o guest_piege/out/main -Lguest/out/platform/riscv32im-risc0-zkvm-elf/release -lzkvm_platform -T guest_piege/riscv32im-risc0-zkvm-elf.ld 2>/dev/null
C=~/.cache/zk-chibicc-cuda/release/outil; export LD_LIBRARY_PATH=/usr/lib/wsl/lib
GUEST=guest_piege/out/main $C image; mkdir -p sorties/todo
GUEST=guest_piege/out/main $C prouver $P/libsodium-programs/crypto_auth.c 19 sorties/todo/piege.crypto_auth.brut | cut -c1-60
$C lire sorties/todo/piege.crypto_auth.brut sorties/todo/piege.s > /dev/null; diff sorties/campagne_cuda/crypto_auth.s sorties/todo/piege.s || true
