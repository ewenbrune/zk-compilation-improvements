set -e
Q=~/zk-chibicc/replique; A=~/zk-chibicc/depots/zk-compilation-improvements; B=~/zk-chibicc/gcc/riscv32im-linux-x86_64/bin
echo "== RISC Zero et l'alea"; grep -rniE "entropy" ~/.cargo/registry/src/*/risc0-zkvm-3.2.0/src ~/.cargo/registry/src/*/risc0-zkvm-platform-2.2.3/src ~/.cargo/registry/src/*/risc0-binfmt-3.0.6/src ~/zk-chibicc/verif200/risc0/risc0 --include=*.rs --include=*.md --include=*.s --include=*.c 2>/dev/null | sed 's#.*/registry/src/[^/]*/##' | cut -c1-200 | head -12
grep -n -A12 "fn sys_rand" ~/.cargo/registry/src/*/risc0-zkvm-platform-2.2.3/src/syscall.rs | cut -c1-160 | sed 's#.*syscall.rs##'
L=$Q/guest/out/platform/riscv32im-risc0-zkvm-elf/release/libzkvm_platform.a; $B/riscv32-unknown-elf-nm $L 2>/dev/null | grep -w sys_rand || echo "sys_rand absent de la bibliotheque"
cd $A; rm -rf guest_alea; mkdir -p guest_alea/out/platform guest_alea/out/obj; cp replication/guest/*.c replication/guest/*.h replication/guest/*.ld guest_alea/; cp replication/guest/out/platform/platform.h guest_alea/out/platform/
python3 - <<'P'
p="guest_alea/main.c"; t=open(p).read()
a="int main() {\n  init_allocator();\n  // TODO introduce entropy into memory image (for zk)\n"; assert t.count(a)==1
t=t.replace(a,"""// 256 bits d'aléa fournis par l'hôte : sans eux, l'état de la mémoire ne dépend que de la source.
extern void sys_rand(uint32_t *buffer, size_t words);
static uint32_t entropy[8];

int main() {
  init_allocator();
  sys_rand(entropy, 8);
""")
open(p,"w").write(t)
P
diff replication/guest/main.c guest_alea/main.c || true
G=$B/riscv32-unknown-elf-gcc
for f in guest_alea/*.c; do $G -nostartfiles -c $f -o guest_alea/out/obj/$(basename $f .c).o -Iguest_alea -D DEFINE_ZKVM 2>/dev/null & done; wait
$G -nostartfiles guest_alea/out/obj/*.o -o guest_alea/out/main -L$(dirname $L) -lzkvm_platform -T guest_alea/riscv32im-risc0-zkvm-elf.ld 2>/dev/null
$B/riscv32-unknown-elf-objdump -d guest_alea/out/main | grep -m3 "sys_rand"
GUEST=guest_alea/out/main ~/.cache/zk-chibicc/release/outil image
