# Improvements report

**Faster and safer verification for zero-knowledge compilation: five improvements, implemented and measured**

## Abstract

Ron and Monperrus [1] prove, with RISC Zero, that an assembly file was produced by a given compiler from a given source. Our [replication](https://github.com/ewenbrune/zk-compilation-replication) confirmed their main results on 52 programs. It also showed that verification is slow for a reason unrelated to the proof, and that a substituted compiler is accepted. We implement and measure five changes. Two are marked as TODO in the authors' code: pinning the compiler's image ID in the verifier, and adding entropy to the compiler's memory. Three are ours: sharing a single memory arena, compressing the proofs, and building the compiler with gcc's `-O2` option. Pinning the image ID reduces verification from about 32 s to between 0.03 and 1.8 s and blocks the substitution. The shared arena saves 13 to 16 s per proof. Compression makes verification of the proof nearly constant (about 11 ms), at the cost of about 1.1 s per segment. Together, the pinned image ID and compression reduce a complete verification from 32–34 s to about 0.03 s on our machine, some 1,200 times less. Entropy closes one information leak, with limited benefit in this setting. Building the compiler with `-O2` produces the same assembly for the 52 programs, with 36 % fewer cycles to prove and about 30 % less proving time; the whole set of proofs, compression included, then takes 12 % less time than in the paper's version.

## 1. Overview

| | Change | Origin | What changes | Main effect |
|---|---|---|---|---|
| I1 | Pinned image ID | Authors' TODO | Verifier | About 32 s less per verification; substituted compiler rejected |
| I2 | Entropy in memory | Authors' TODO | Compiler (new image ID) | Memory digest no longer predictable |
| I3 | Shared memory arena | Ours | Compiler (new image ID) | 13 to 16 s less per proof |
| I4 | Proof compression | Ours, feature of RISC Zero | Prover | Verification of the proof nearly constant, smaller proofs |
| I5 | Compiler built with `-O2` | Ours, suggested by [6] | Compiler (new image ID) | 36 % fewer cycles, about 30 % less proving time |

Each change is measured separately: the compiler with entropy keeps the six arenas, and the one with a shared arena has no entropy. I5 is also measured combined with I3.

The authors' code contains a third TODO, "Send a ReceiptClaim digest to the host" (`platform/platform.h`). It is inherited from RISC Zero and concerns the combination of several proofs, so it does not apply here.

**Terms.** The *guest* is the program that is proved, here the compiler. Its *image ID* is a hash of its initial memory. RISC Zero cuts an execution into *segments* and proves each one. A *composite* receipt is the list of these proofs; a *succinct* receipt merges them into one.

## 2. Experimental setup

| | |
|---|---|
| Machine | AMD Ryzen 9 8940HX, NVIDIA RTX 5070 Laptop (8 GB), Ubuntu 24.04 under WSL2 |
| Software | RISC Zero 3.2.0, CUDA 12.9.1, versions pinned by `Cargo.lock` |
| Baseline | The authors' compiler (September 2026) and verifier, commit `35ce353` |
| Programs | The 52 libsodium and OpenSSL files of the paper; six of them, from 1 to 64 segments, for repeated measurements |
| Segment limit | 2^19 cycles |

Repeated times are given as medians. For proving times, the two compilers alternate and their order is reversed at each of the five rounds, so that temperature does not favor one of them.

## 3. I1: pinned image ID

### 3.1 Problem

At each run, the authors' verifier reads the compiler from disk and computes its image ID. This has two consequences. First, a memory image of 202 MB is hashed every time, which takes far longer than verifying the proof. Second, the verifier trusts whatever compiler is on disk: an attacker who replaces it, and provides a proof made with the replacement, is accepted.

### 3.2 Implementation

The image ID is computed once, when the verifier is *built*, and becomes a constant of the program. In Rust, Cargo runs the file `build.rs` before compiling, and this file can pass values to the code. Ours contains (`verifier_pinned/build.rs`, comments added):

```rust
println!("cargo:rerun-if-changed={guest}");       // recompute only if the compiler changes
let elf = std::fs::read(guest).expect("compile the guest first");
let id = risc0_zkvm::compute_image_id(&ProgramBinary::new(&elf, V1COMPAT_ELF).encode()).unwrap();
println!("cargo:rustc-env=PINNED_IMAGE_ID={id}"); // read in the verifier with env!
```

In the verifier, one line replaces the reading and hashing of the compiler (`verifier_pinned/src/main.rs`):

```rust
// Before
let guest_elf = fs::read("./guest/out/main")?;
let program_binary = ProgramBinary::new(&guest_elf, V1COMPAT_ELF);
let consensus_elf = program_binary.encode();
let consensus_id = compute_image_id(&consensus_elf)?;

// After
let consensus_id: risc0_zkvm::Digest = hex::decode(env!("PINNED_IMAGE_ID"))?.as_slice().try_into()?;
```

The checks that follow are unchanged. In `Cargo.toml`, `risc0-zkvm`, `risc0-binfmt` and `risc0-zkos-v1compat` must be listed in `[build-dependencies]`, since `build.rs` uses them. The build script must also be optimized, otherwise it takes about 5 min:

```toml
[profile.dev.build-override]
opt-level = 3
```

### 3.3 Results

| Proof | Before | After |
|---|---|---|
| crypto_auth, composite | 32.0 s | 0.058 s |
| codecs, composite | 33.7 s | 1.80 s |
| crypto_auth, succinct | 31.7 s (1 run) | 0.026 s |
| codecs, succinct | 31.8 s (1 run) | 0.028 s |

*Table 1. Time of the whole verification program, median of 5 runs unless stated (`results/todo/measurements.txt`).*

![Verification time before and after](figures/verification.svg)

*Figure 1. Verification time before and after pinning the image ID.*

The gain is constant, about 32 s per verification, because the removed computation does not depend on the proof.

To evaluate security, we built a trojaned compiler, **for demonstration only** (`guest_trojan/`). It makes `crypto_auth_verify` always succeed, with no trace in the source.

| Scenario | Before | After |
|---|---|---|
| Honest proof (control) | accepted | accepted |
| Modified source | rejected | rejected |
| Compiler replaced on disk, with a proof made with it | **accepted** | rejected |
| Proof from the trojaned compiler, disk intact | rejected | rejected |

*Table 2. Outcome of each scenario on `crypto_auth`, one run per case. The substituted compiler gives the same outcomes with a succinct proof (`results/todo/succinct_attacks.txt`).*

## 4. I2: entropy in the compiler's memory

### 4.1 Problem

A composite receipt publishes a digest of the memory at the end of each segment. Without entropy, this digest depends only on the source and the compiler, so it can be used to test a guess about a secret source. RISC Zero adds 128 bits of entropy when Rust guests start. The authors' compiler, written in C, does not.

### 4.2 Implementation

At the place of the TODO, the guest asks the host for 256 random bits and keeps them in memory (`guest_entropy/main.c`):

```c
extern void sys_rand(uint32_t *buffer, size_t words);   // system call provided by RISC Zero
static uint32_t entropy[8];                             // 8 words of 32 bits

int main() {
  init_allocator();
  sys_rand(entropy, 8);                                 // replaces the TODO
```

The compiler never reads these values, so they cannot influence the assembly. They only change the content of memory, hence its digest. No option is needed on the prover side. This compiler has its own image ID, `da495ac0…`.

### 4.3 Results

| Check | Without entropy | With entropy |
|---|---|---|
| Digest after the first segment, two proofs of `crypto_auth` | identical | different |
| Assembly | reference | identical for the 52 programs |
| Proving time of `crypto_auth`, median of 3 | 21.0 s | 21.1 s |
| User cycles | 699,155 | 699,234 |

*Table 3. Effect of entropy (`results/entropy/measurements.txt`).*

The digest after the last segment is the same in every case, even from one compiler to the other: it does not depend on the source.

**Limited benefit here.** The journal also publishes the unsalted SHA-256 of the source and the full assembly, so a guessed source can still be tested. This is intended, since the proof must state which source gave which assembly. Entropy closes one leak; it does not make the source secret.

## 5. I3: shared memory arena

### 5.1 Problem

The compiler takes its memory from a 32 MiB arena declared `static` in `chibicc.h`. In C, a `static` variable in a header is duplicated in each file that includes it: the six `.c` files reserve 192 MiB in total. The authors describe this as a deliberate choice. But RISC Zero hashes all declared memory, even when empty, both to compute the image ID and at each proof.

### 5.2 Implementation

The header now only *declares* the arena, and a single file *defines* it:

```c
// guest_shared/chibicc.h, included by the six files ("static" becomes "extern")
extern unsigned char __arena_buffer[32 * 1024 * 1024];
extern size_t __arena_offset;

// guest_shared/main.c, only once
unsigned char __arena_buffer[32 * 1024 * 1024];
size_t __arena_offset;
```

The allocator itself is unchanged: the six files now draw from the same arena. The memory image goes from 202 to 35 MB.

### 5.3 Results

The assembly remains identical for the 52 programs. Computing the image ID goes from 17 to 3 s.

| File | Segments | Before, median [min; max] | After, median [min; max] |
|---|---|---|---|
| cbc_enc | 1 | 20.3 s [19.4; 20.4] | 4.3 s [4.2; 4.5] |
| crypto_auth | 2 | 22.4 s [20.5; 23.2] | 6.6 s [6.0; 6.7] |
| stream_xsalsa20 | 4 | 24.5 s [22.6; 25.3] | 8.8 s [8.7; 9.7] |
| crypto_box_easy | 8 | 30.2 s [28.3; 30.9] | 14.7 s [14.4; 14.8] |
| ecx_s390x | 19 | 44.1 s [42.3; 44.9] | 29.3 s [28.9; 33.1] |
| codecs | 64 | 103.5 s [101.5; 104.9] | 90.6 s [89.5; 98.1] |

*Table 4. Proving time, five alternating rounds (`results/repeats/measurements.csv`).*

![Proving time before and after](figures/proving.svg)

*Figure 2. Proving time with six arenas and with one shared arena.*

The gain is roughly fixed, 13 to 16 s per proof, so it matters most for small files: almost five times faster for `cbc_enc`, 12 % for `codecs`.

## 6. I4: proof compression

### 6.1 Principle

Compression is a feature of RISC Zero that the paper and its code do not use. It relies on *recursion*: instead of keeping all the segment proofs, the prover proves that it has verified them. In RISC Zero 3.2.0, each segment proof is first converted to a common format (*lift*), then merged with the result so far (*join*), until a single proof remains. For *n* segments, this makes *n* lifts and *n* − 1 joins. The journal and the claim are unchanged: the compressed proof states exactly the same thing.

### 6.2 Enabling compression

Compression is **not** enabled by default: `prove` uses `ProverOpts::default()`, which produces a composite receipt. There are two ways to obtain a succinct one.

**Option A: in one step, when proving.** This is the simplest way to adapt the authors' prover. Two lines change; `host_succinct/` is their prover with this change.

```rust
use risc0_zkvm::{default_prover, ExecutorEnv, ProverOpts};   // ProverOpts added

// Before: composite receipt
let receipt = prover.prove(env, &consensus_elf)?.receipt;

// After: succinct receipt
let receipt = prover.prove_with_opts(env, &consensus_elf, &ProverOpts::succinct())?.receipt;
```

**Option B: afterwards, on an existing composite receipt.** The compilation is not proved again. Our measurements use this way, to time compression separately (simplified from `replication/tool/src/main.rs`):

```rust
let receipt: Receipt = bincode::deserialize(&fs::read("proof.composite")?)?;
let succinct = default_prover().compress(&ProverOpts::succinct(), &receipt)?;
fs::write("proof.succinct", bincode::serialize(&succinct)?)?;
```

From the command line, in the folder `replication/`:

```bash
tool prove program.c 19 proof.composite      # 19: segments of at most 2^19 cycles
tool compress proof.composite proof.succinct
tool verify program.c proof.succinct 21      # 21: number of timed runs
```

**The verifier does not change.** `receipt.verify(image_id)` handles both kinds of receipt. We checked that a proof made by `host_succinct` is accepted by the authors' verifier and by ours, and contains the same assembly.

The settings involved are the following.

| Setting | Where | Role |
|---|---|---|
| `ProverOpts::composite()` | Prover | Default: one proof per segment |
| `ProverOpts::succinct()` | Prover | Compressed proof, used here |
| `ProverOpts::groth16()` | Prover | Even smaller proof, a few hundred bytes according to RISC Zero. Requires Docker. Not tested here |
| `hashfn` | `ProverOpts` | Hash function of the proof, `poseidon2` in all these presets. Left unchanged |
| `segment_limit_po2(19)` | `ExecutorEnv` | Maximum segment length, as a power of two (default: 20). One less roughly halves the prover's memory, according to RISC Zero, but gives more segments to merge |
| `cuda` | Cargo feature of `risc0-zkvm` | Proves and compresses on the NVIDIA GPU, inside the program. Without it, and without the `prove` feature, the external program `r0vm` does the work |
| `disable-dev-mode` | Cargo feature of `risc0-zkvm` | Forbids development mode, in which receipts are fake (section 8.2). Set in our verifier and in `host_succinct` |

Our tool passes the GPU feature on to RISC Zero, and a script provides the CUDA paths:

```toml
[features]
cuda = ["risc0-zkvm/cuda"]
```

```bash
replication/scripts/build_cuda.sh   # cargo build --release -p tool --features cuda
```

### 6.3 Results

| File | Segments | Added time | Size | Verification of the proof alone |
|---|---|---|---|---|
| cbc_enc | 1 | 0.9 s | 221 → 223 kB | 11.2 → 11.2 ms |
| crypto_auth | 2 | 2.0 s | 542 → 229 kB | 25.9 → 11.1 ms |
| stream_xsalsa20 | 4 | 4.2 s | 1,073 → 236 kB | 50.6 → 11.0 ms |
| crypto_box_easy | 8 | 8.8 s | 2,172 → 250 kB | 104 → 11.6 ms |
| ecx_s390x | 19 | 21.0 s | 5,151 → 292 kB | 252 → 11.5 ms |
| codecs | 64 | 70.3 s | 17,460 → 536 kB | 832 → 11.5 ms |

*Table 5. Effect of compression. Added time: median of five rounds. Size and verification: `replication/results/campaign_cuda*/results.csv`.*

![Effect of compression on the 52 programs](figures/compression.svg)

*Figure 3. Effect of compression on the 52 programs, by number of segments.*

On the 52 programs, the added time grows linearly with the number of segments *n*: 0.5 s + 1.12 s × *n* (least squares, R² = 0.999). This is consistent with one lift and about one join per segment. In total, the proofs go from 80.3 to 12.8 MB, for 359 s of compression added to 1,364 s of proving (26 % more). The remaining size is mostly a fixed part, plus the assembly, which the receipt contains in full.

The four tampering scenarios of the paper (compiler, source, output, replay) are rejected for the 52 programs, with composite and succinct proofs alike. Compression does not block a compiler replaced on disk, since it does not change what the proof states: only I1 does.

**When to use it.** Compression is useless for a single segment. Beyond that, it spends prover time once, to save space and verification time at each use of the proof. Its effect on verification is only visible with I1: otherwise the fixed 32 s dominate.

## 7. I5: compiler built with optimization

### 7.1 Problem

The authors' `Makefile` and our build script call gcc without any `-O` option. ChibiCC itself is therefore compiled without optimization (`-O0`, gcc's default), and every instruction of this unoptimized code is proved. Gassmann et al. [6] report gains of more than 40 % from standard optimization levels on zero-knowledge virtual machines, RISC Zero included.

### 7.2 Implementation

The C code does not change. `scripts/build_optimized.sh` copies the sources and gives the replication's build script a C compiler that adds the option:

```bash
scripts/build_optimized.sh replication/guest O2 guest_O2         # the authors' compiler, with -O2
scripts/build_optimized.sh guest_shared O2 guest_shared_O2       # the same, with I3
```

The new compilers have their own image IDs: `bb03fe5f…` for `guest_O2`, `0b638008…` for `guest_shared_O2`. As a control, the same build without option gives exactly the published image ID, `f16122dd…`, so the option is the only difference.

The pinned verifier (I1) now reads the compiler to pin from the variable `PINNED_GUEST`, at build time only:

```bash
PINNED_GUEST=$PWD/guest_O2/out/main cargo build -p verifier-pinned
```

### 7.3 Choice of the level

| Level | Same assembly as `-O0` | Cycles, 52 programs | Segments | Declared memory |
|---|---|---|---|---|
| `-O0` (paper) | reference | 120.5 M | 297 | 202 MB |
| `-O1` | 52 / 52 | 93.6 M (−22 %) | 236 | 135 MB |
| `-O2` | 52 / 52 | 77.4 M (−36 %) | 208 | 135 MB |
| `-O3` | 52 / 52 | 76.9 M (−36 %) | 208 | 135 MB |
| `-Os` | 52 / 52 | 93.8 M (−22 %) | 237 | 135 MB |

*Table 10. Each level executed without proof on the 52 programs (`results/optimized/execution.csv`). Cycles: user cycles. Assembly compared byte for byte.*

`-O3` brings almost nothing over `-O2`, so we keep `-O2`. The compiler with a shared arena (I3) gives the same cycles and the same assembly at every level.

An unexpected effect: from `-O1` on, gcc removes two of the six 32 MiB arenas, those of `codegen.c` and `main.c`, which never allocate memory. The memory image goes from 202 to 135 MB, without any change to the code. This is part of the effect of I3.

### 7.4 Results

| File | Segments | `-O0` | `-O2` | `-O2` and shared arena (I3) |
|---|---|---|---|---|
| cbc_enc | 1 → 1 | 19.1 s [17.8; 19.8] | 13.9 s [13.9; 14.3] | 4.2 s [4.1; 4.2] |
| crypto_auth | 2 → 1 | 21.5 s [21.2; 21.7] | 14.9 s [14.8; 15.0] | 5.1 s [5.1; 5.3] |
| stream_xsalsa20 | 4 → 3 | 23.8 s [23.6; 24.1] | 16.5 s [14.7; 16.8] | 6.8 s [6.8; 7.2] |
| crypto_box_easy | 8 → 5 | 29.1 s [27.3; 30.6] | 19.8 s [18.1; 20.9] | 10.3 s [10.2; 11.4] |
| ecx_s390x | 19 → 12 | 42.8 s [42.7; 47.0] | 28.7 s [28.7; 31.2] | 19.4 s [19.4; 22.2] |
| codecs | 64 → 44 | 100.0 s [97.9; 115.1] | 69.9 s [69.5; 70.0] | 61.7 s [61.2; 71.1] |

*Table 11. Proving time, median [min; max] of three rounds; the order of the three compilers rotates at each round (`results/optimized/proving.csv`).*

With `-O2` alone, proving takes 27 to 33 % less time. There are two causes: fewer segments, and a smaller memory to hash at each proof. The second explains the gain on `cbc_enc`, which has one segment in both cases. Combined with I3, the gain reaches 76 to 78 % on the two smallest files and 38 % on `codecs`.

The complete protocol was then run with the `-O2` compiler on the 52 programs.

| 52 programs | `-O0` (replication) | `-O2` |
|---|---|---|
| Programs proved | 52, four failures | 52, the same four failures |
| Assembly identical to `-O0`, byte for byte | reference | 52 / 52 |
| Paper's four tampering scenarios, composite and succinct | rejected | rejected |
| Segments | 297 | 208 |
| Proving time | 1,364 s | 941 s (−31 %) |
| Compression time | 359 s | 254 s (−29 %) |
| Composite proofs | 80.3 MB | 56.1 MB |
| Succinct proofs | 12.8 MB | 12.8 MB |

*Table 12. One proof per program (`results/optimized/campaign_*.csv`). The `-O0` campaign is that of the replication, run the day before on the same machine. The four failures are the same as in the paper.*

The pinned verifier built for the `-O2` compiler accepts its proofs, composite or succinct, and rejects a proof made with the authors' `-O0` compiler, a proof from the trojaned compiler and a modified source. On the 52 succinct proofs, the whole verification takes from 0.025 to 0.028 s (median of 5 sequential runs per program, `results/optimized/verifier.txt`).

**What it costs.** The compiler changes, so its image ID changes: proofs made with the authors' compiler are not valid for the new one, and the new image ID must be published. The identical assembly on 52 programs does not show that the optimized compiler is correct on all inputs: an optimization can expose undefined behavior in a C program, here ChibiCC.

## 8. Summary: from the paper to our best version

For the verifier, the best version combines the pinned image ID (I1) and compressed proofs (I4). It keeps the authors' compiler, so the image ID and the assembly are the same as in the replication. I2, I3 and I5 are left out: they modify the compiler and do not speed up the verification of a proof. I5 does make proving faster; its effect on the cost is given in section 8.4.

### 8.1 Security: compiler replaced on disk

The attacker replaces the compiler on the verifier's disk, and supplies a proof made with the replacement.

| | Paper's version | Best version |
|---|---|---|
| Where the expected image ID comes from | Computed at each run from the compiler on disk | Constant in the verifier, set when it is built |
| Compiler replaced on disk, with a matching proof | **accepted**, trojaned assembly written | **rejected**, no assembly written |
| Proof from the trojaned compiler, disk intact | rejected | rejected |
| Compiler, source, output and replay scenarios of the paper | rejected | rejected |

*Table 6. Security of the two versions. First scenarios: `crypto_auth`, one run per case, with composite and succinct proofs. Last row: proof checks of the replication on the 52 programs.*

The paper does not test the replaced compiler. The fix comes entirely from I1; compression neither helps nor harms. The best version no longer needs the compiler on disk at all: we ran it on the 52 programs from a folder that does not contain it.

**What remains to be trusted.** The attack moves from the compiler file to the verifier itself. An attacker who can replace the verifier still wins. So does one who replaces the compiler *before the verifier is built or rebuilt*, because the build would then pin the wrong image ID without warning. The image ID obtained at build time should therefore be compared with a value published through a trusted channel.

### 8.2 Security: fake proofs and altered proofs

RISC Zero has a *development mode*, enabled by the environment variable `RISC0_DEV_MODE`, in which a verifier accepts fake receipts. We wrote a fake receipt for `crypto_auth`, with an invented assembly (`verifier_pinned/src/bin/fake_receipt.rs`).

| Receipt | `RISC0_DEV_MODE` | Paper's version | Best version |
|---|---|---|---|
| Fake | not set | rejected | rejected |
| Fake | `1` | **accepted** | **rejected**, the verifier stops with an error |
| Honest | not set | accepted | accepted |
| Honest | `1` | accepted | the verifier stops with an error |

*Table 7. Fake receipts, one run per case (`results/best/forgery.txt`). The paper's version is the authors' verifier, rebuilt here with RISC Zero 3.2.0.*

The attacker must be able to set this variable on the verifier's machine. Our first pinned verifier had the same weakness. The fix is one feature in `verifier_pinned/Cargo.toml`; it removes development mode from the program, and the verification time does not change:

```toml
risc0-zkvm = { version = "=3.2.0", default-features = false, features = ["client", "disable-dev-mode"] }
```

Such a short verification may look suspicious, so we also checked that the proof is really examined. We changed one random bit in the compressed proofs of `crypto_auth` and `codecs`, 1,000 times each: none of the 2,000 altered proofs was accepted.

### 8.3 Verification time

| Whole verification program | Paper's version | + I1 (pinned) | + I1 and I4 (best) | Gain |
|---|---|---|---|---|
| crypto_auth (2 segments) | 32.0 s | 0.058 s | 0.026 s | about 1,200 times |
| codecs (64 segments, the longest) | 33.7 s | 1.80 s | 0.028 s | about 1,200 times |

*Table 8. Same machine, medians of 5 runs (`results/todo/measurements.txt`), before `disable-dev-mode` was added; five alternating runs showed no notable difference with it. The paper's version is the authors' verifier with a composite proof.*

The two changes are complementary. I1 removes a fixed cost of about 32 s, unrelated to the proof. I4 removes most of the part that grows with the program, which only becomes visible once the fixed cost is gone.

On all 52 programs, the best version takes between 0.027 and 0.030 s (median per program, 5 runs each, `results/best/verification.csv`). The paper reports 48.1 to 51.4 s for the same programs, but on another machine and with RISC Zero 2.0.0: only the ratios of Table 8 compare like with like.

### 8.4 Cost

| 52 programs, total | Paper's version | Best version | Best version, compiler built with `-O2` (I5) |
|---|---|---|---|
| Size of the proofs | 80.3 MB | 12.8 MB (84 % less) | 12.8 MB (84 % less) |
| Time to create the proofs | 1,364 s | 1,723 s (26 % more) | 1,195 s (12 % less) |
| of which compression | none | 359 s | 254 s |
| Complete verification | 32 to 34 s | about 0.03 s | about 0.03 s |

*Table 9. Our proofs, made on our machine. Last column: section 7.4, run one day after the other two.*

The verifier's gain is paid by the prover, once per proof. The cost depends on the program: about 2 s for `crypto_auth`, 70 s for `codecs`.

With the compiler built with `-O2`, the best version even costs less than the paper's version. This requires publishing the image ID of the new compiler, and proofs made with the authors' compiler are no longer accepted.

## 9. Threats to validity

**Internal validity.** All measurements come from one laptop. The proving times of I5 come from three rounds, and its complete campaign was run once, the day after the `-O0` campaign. The security scenarios of Table 2 were run once per case, the succinct verifications "before" once, and the entropy times three times. The regression uses one measurement per program.

**External validity.** The substituted compiler was tested only on `crypto_auth`. The changes were evaluated on 52 cryptographic source files and one small compiler; a larger compiler would give more segments.

**Security limits.**
- Pinning moves trust to the verifier binary and to the compiler present when it is built.
- Entropy is supplied by the proving machine, which must keep it secret.
- A proof shows which compiler ran, not that this compiler is correct or free of backdoors. Diverse double-compiling [2] addresses that separate question.
- The proof stops at the assembly. The assembler, the linker and tools such as `strip`, which can also carry an attack [3], are not covered.

**Practical limits.**
- The shared arena gives 32 MiB in total instead of 32 MiB per source file. A very large program could fill it, and the compiler would stop.
- I2 and I3 modify the compiler, hence its image ID: earlier proofs are not valid for the new compiler, and the pinned verifier must be rebuilt for it.
- I1 and I4 were measured together (section 8), and I3 with I5 (section 7.4). The other combinations were not.

This report has not been reviewed by the authors of the original study.

## 10. Related work

A wider review is given in the [replication report](https://github.com/ewenbrune/zk-compilation-replication/blob/main/RESULTS.md#7-related-work). We only discuss here what bears on the improvements. The figures are those reported by the cited authors, and we read most of these works only in part.

**Pinned identities.** Ron et al. [4] already check proofs of execution against a list of approved program identities, stored in a smart contract. I1 applies the same principle to the compiler.

**Hardware alternative.** Attested builds [5] add about 14 % to the build time, on projects as large as LLVM Clang. Our best version makes verification fast, but creating a proof still takes from about 20 s to 3 min for a single C file. Its advantage is that it does not require trust in a hardware manufacturer.

**Possible speed-up of the prover.** Gassmann et al. [6] report that standard compiler optimization levels improve the performance of zero-knowledge virtual machines, RISC Zero included, by more than 40 %. The authors' `Makefile` and our build script both compile ChibiCC without any optimization option. We tested this in section 7: `-O2` removes 36 % of the cycles and about 30 % of the proving time, the same order of magnitude.

**Proving more than provenance.** Attestable Audit [7] binds one source digest to both a build and the results of automated audits, inside hardware enclaves. Fang et al. [8] prove the result of a static analysis without revealing the program. We found no work that combines proved compilation and proved tests of the same source in a zero-knowledge virtual machine.

## 11. Reproducing the results

Set up the environment described in [`replication/README.md`](https://github.com/ewenbrune/zk-compilation-replication), then:

```bash
git clone --recurse-submodules https://github.com/ewenbrune/zk-compilation-improvements
cd zk-compilation-improvements
export CARGO_TARGET_DIR=$PWD/target COSMIC=/path/to/cosmic-turtle TOOL=/path/to/tool

# The authors' verifier, ours (I1), and the prover with compression (I4)
cargo build --manifest-path replication/Cargo.toml -p verifier
cargo build -p verifier-pinned -p host-succinct

# A compressed proof in one step, then its verification
export VC_INPUT=$COSMIC/libsodium-programs/crypto_hash.c VC_RECEIPT=/tmp/proof.bin VC_ASSEMBLY=/tmp/out.s
(cd replication && ../target/debug/host-succinct)   # reads guest/out/main
target/debug/verifier-pinned

# Measurements
python3 scripts/repeat.py         # NVIDIA GPU, about 45 min
python3 scripts/measure_todo.py   # about 8 min
python3 scripts/measure_best.py   # best version on the 52 programs, about 10 s
python3 scripts/test_forgery.py   # fake and altered proofs, about 1 min
python3 scripts/figures.py        # figures, a few seconds
python3 scripts/measure_optimized.py   # I5: proving time, NVIDIA GPU, about 25 min
cargo run -p verifier-pinned --bin states -- PROOF   # memory digests of a composite proof
```

The modified compilers (I2, I3 and I5) are provided as binaries. For I5, `scripts/build_optimized.sh` rebuilds them, and the complete protocol is `GUEST=$PWD/guest_O2/out/main LIB=libsodium python3 replication/scripts/campaign.py 19 FOLDER` (likewise with `LIB=openssl`). `scripts/history/execute_levels.py` and `test_verifier_O2.py` are the scripts behind Table 10 and the verifier checks, as they were run. After changing their C code, rebuild them with `RISCV_GCC=/path/to/riscv32-unknown-elf-gcc replication/scripts/build_guest.sh guest_shared`. To prove with one of them, give our tool the absolute path of its binary in the variable `GUEST`.

The proofs are too large for Git. The scripts read them from `PROOFS` (by default `replication/results/campaign_cuda`) and `results/todo/trojan.crypto_auth.composite`; for `measure_best.py` and `test_forgery.py`, `PROOFS` is the parent folder of the two campaigns (by default `replication/results`). They can be recomputed with the tool.

## References

[1] Ron and Monperrus, "Verifiable Provenance of Software Artifacts with Zero-Knowledge Compilation", [arXiv:2602.11887v1](https://arxiv.org/abs/2602.11887), 2026. Code: [ASSERT-KTH/cosmic-turtle](https://github.com/ASSERT-KTH/cosmic-turtle).

[2] Wheeler, "Countering Trusting Trust through Diverse Double-Compiling", ACSAC 2005, [doi:10.1109/CSAC.2005.17](https://doi.org/10.1109/csac.2005.17).

[3] Malka, Sharma, Monperrus, Zacchiroli and Zimmermann, "Trusting-Trust Attack against an Entire Linux Distribution through Binary Manipulation", [arXiv:2607.24888](https://arxiv.org/abs/2607.24888), 2026.

[4] Ron, He and Monperrus, "Proving and Rewarding Client Diversity to Strengthen Resilience of Blockchain Networks", [arXiv:2411.18401](https://arxiv.org/abs/2411.18401), 2024.

[5] Hugenroth, Lins, Mayrhofer and Beresford, "Attestable Builds: Compiling Verifiable Binaries on Untrusted Systems using Trusted Execution Environments", CCS 2025, [arXiv:2505.02521](https://arxiv.org/abs/2505.02521).

[6] Gassmann, Chaliasos, Sotiropoulos and Su, "Evaluating Compiler Optimization Impacts on zkVM Performance", [arXiv:2508.17518](https://arxiv.org/abs/2508.17518), 2025.

[7] Imamura, "Attestable Audit: Property-Based Attestation for Proprietary Workloads without Artifact Disclosure", [arXiv:2610.04480](https://arxiv.org/abs/2610.04480), 2026.

[8] Fang, Darais, Near and Zhang, "Zero Knowledge Static Program Analysis", CCS 2021, [doi:10.1145/3460120.3484795](https://doi.org/10.1145/3460120.3484795).
