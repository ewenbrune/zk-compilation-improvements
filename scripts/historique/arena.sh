set -e
. ~/.cargo/env; export PATH=$PATH:~/.risc0/bin CARGO_TARGET_DIR=~/.cache/zk-chibicc
Z=~/zk-chibicc; cd $Z/replique
# 1. Guest à réserve partagée : une seule copie des 32 Mo au lieu de six.
mkdir -p guest_partage/out/platform guest_partage/out/obj; cp guest/*.c guest/*.h guest/*.ld guest_partage/; cp guest/out/platform/platform.h guest_partage/out/platform/
sed -i 's/^static unsigned char __arena_buffer\(.*\);/extern unsigned char __arena_buffer\1;/; s/^static size_t __arena_offset;/extern size_t __arena_offset;/' guest_partage/chibicc.h
sed -i '0,/^\/\/ Large buffers/s//unsigned char __arena_buffer[32 * 1024 * 1024];\nsize_t __arena_offset;\n\n\/\/ Large buffers/' guest_partage/main.c
diff -r guest guest_partage -x out || true
G=$Z/gcc/riscv32im-linux-x86_64/bin/riscv32-unknown-elf-gcc
for f in guest_partage/*.c; do $G -nostartfiles -c $f -o guest_partage/out/obj/$(basename $f .c).o -Iguest_partage -D DEFINE_ZKVM 2>/dev/null & done; wait
$G -nostartfiles guest_partage/out/obj/*.o -o guest_partage/out/main -Lguest/out/platform/riscv32im-risc0-zkvm-elf/release -lzkvm_platform -T guest_partage/riscv32im-risc0-zkvm-elf.ld 2>/dev/null
readelf -lW guest_partage/out/main | grep LOAD
GUEST=guest_partage/out/main $CARGO_TARGET_DIR/release/outil image
# 2. Leur vérificateur, fichier source inchangé.
ls ~/.cargo/registry/cache/*/ | grep -E "^tracing-subscriber" || true
mkdir -p verifieur_auteurs/src; cp $Z/cosmic-turtle/verifier/src/main.rs verifieur_auteurs/src/
cat > verifieur_auteurs/Cargo.toml <<'T'
[package]
name = "verifier"
version = "0.1.0"
edition = "2021"

[dependencies]
anyhow = "1.0"
risc0-zkvm = { version = "=3.2.0", default-features = false, features = ["client"] }
tracing-subscriber = { version = "0.3", features = ["env-filter"] }
risc0-binfmt = { version = "=3.0.6", default-features = false }
risc0-zkos-v1compat = "=2.2.3"
bytemuck = "1.15"
bincode = "1"
sha2 = "0.10"
hex = "0.4"
T
sed -i 's/members = \["platform", "outil"\]/members = ["platform", "outil", "verifieur_auteurs"]/' Cargo.toml
cargo build --offline -p verifier 2>&1 | tail -6
