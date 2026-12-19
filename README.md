# zk-compilation-improvements

Four improvements to the zero-knowledge compilation of Ron and Monperrus ([arXiv 2602.11887](https://arxiv.org/abs/2602.11887)): two that the authors mark as TODO in their code, and two that we propose. They are measured against [our replication](https://github.com/ewenbrune/zk-compilation-replication), included here at a fixed version (`replication/`). Work in progress, not reviewed by the authors.

| Improvement | Origin | Effect |
|---|---|---|
| 1. Image ID pinned at compile time | Authors' TODO | Verification: about 32 s less; substituted compiler rejected |
| 2. Entropy in memory | Authors' TODO | Closes one leak, limited benefit here |
| 3. Shared memory arena | Us | Proving: 13 to 16 s less |
| 4. Proof compression | Us, with RISC Zero | Smaller proofs, faster to verify, but longer to create |

Each improvement is measured separately: the compiler with entropy keeps the six arenas, and the one with a shared arena has no entropy.

# Improvements planned by the authors

| Authors' TODO | Where | What we did |
|---|---|---|
| Compute the compiler's image ID at compile time, "to avoid potential vulnerabilities" | `verifier/src/main.rs`, `host/src/main.rs` | Applied to the verifier (section 1). `host` computes no image ID: nothing to change there. |
| "introduce entropy into memory image (for zk)" | `guest/main.c` | Applied (section 2) |
| "Send a ReceiptClaim digest to the host" | `platform/platform.h` | Not applicable: text inherited from RISC Zero, for combining several proofs |

## 1. Image ID pinned when the verifier is compiled

While replicating the paper, we looked for the reason why verification takes about 49 s, whatever the proof. Measurements showed that this time comes from computing the compiler's image ID. The authors already planned to pin it, for security: their fix also removes the slowness.

`verifier_pinned/` is their verifier, where `build.rs` computes the image ID only once. Time of the whole program, median of 5 runs unless stated (`results/todo/measurements.txt`):

| Proof | Before | After |
|---|---|---|
| crypto_auth, composite | 32.0 s | 0.058 s |
| codecs, composite | 33.7 s | 1.80 s |
| crypto_auth, succinct | 31.7 s (1 run) | 0.026 s |
| codecs, succinct | 31.8 s (1 run) | 0.028 s |

The gain is constant, about 32 s per verification, whatever the proof.

![Verification time before and after](figures/verification.svg)

**Effect on security.** `guest_trojan/` is a trojaned compiler **for demonstration only**: it makes `crypto_auth_verify` always succeed, with no trace in the source. One run per case, on `crypto_auth`:

| Case | Before | After |
|---|---|---|
| Everything is honest | accepted | accepted |
| Tampered source | rejected | rejected |
| Compiler substituted on disk, with a proof made with it | **accepted** | rejected |
| Proof from the trojaned compiler, disk intact | rejected | rejected |

Same result with compressed proofs (one run per case, `results/todo/succinct_attacks.txt`): the substituted compiler is accepted before, rejected after. Compression shrinks the proof without changing what it states: it does not block this attack, only the pinned image ID does. The substituted compiler was tested only on `crypto_auth`.

## 2. Entropy in the compiler's memory

A composite proof publishes the digest of the memory at the end of each segment. Without entropy, it depends only on the source and the compiler: it can be used to test a guessed source. This is why RISC Zero adds 128 bits of entropy when Rust programs start; the authors' compiler, written in C, did not.

`guest_entropy/` adds 256 bits, with `sys_rand`, at the place of the TODO. Measurements: `results/entropy/measurements.txt`.

| Check | Without entropy | With entropy |
|---|---|---|
| Digest after the 1st segment, two proofs of `crypto_auth` | identical | different |
| Assembly | reference | identical for the 52 programs |
| Proving time of `crypto_auth`, median of 3 | 21.0 s | 21.1 s |
| User cycles | 699,155 | 699,234 |

The digest after the last segment is the same in every case, even from one compiler to the other: it does not depend on the source.

**Limited benefit here.** The journal also publishes the unsalted SHA-256 of the source, and the full assembly: a guessed source can still be tested. This is intended, since the proof must say which source gave which assembly. Entropy closes one leak, it does not make the source secret.

This compiler has its own image ID (`da495ac0…`): earlier proofs are not valid for it.

# Improvements we propose

## 3. Shared memory arena

Each of the compiler's six `.c` files gets its own 32 MiB arena, declared `static` in `chibicc.h`. The authors describe this as a deliberate choice. But RISC Zero hashes all declared memory, even when empty.

`guest_shared/`: one 32 MiB arena instead of six, so 35 MB to hash instead of 202. The assembly remains identical for the 52 files. Computing the image ID goes from 17 s to 3 s. Proving time, 5 alternating rounds (`results/repeats/measurements.csv`):

| File | Segments | Before, median [min; max] | After, median [min; max] |
|---|---|---|---|
| cbc_enc | 1 | 20.3 s [19.4; 20.4] | 4.3 s [4.2; 4.5] |
| crypto_auth | 2 | 22.4 s [20.5; 23.2] | 6.6 s [6.0; 6.7] |
| stream_xsalsa20 | 4 | 24.5 s [22.6; 25.3] | 8.8 s [8.7; 9.7] |
| crypto_box_easy | 8 | 30.2 s [28.3; 30.9] | 14.7 s [14.4; 14.8] |
| ecx_s390x | 19 | 44.1 s [42.3; 44.9] | 29.3 s [28.9; 33.1] |
| codecs | 64 | 103.5 s [101.5; 104.9] | 90.6 s [89.5; 98.1] |

The gain is roughly fixed, 13 to 16 s per proof: it matters most for small files.

![Proving time before and after](figures/proving.svg)

## 4. Proof compression

A feature provided by RISC Zero (`succinct` receipt), which the paper and its code do not use.

Added time: median of 5 rounds. Size and verification of the proof alone: `replication/results/campaign_cuda*/results.csv`.

| File | Segments | Added time | Size | Proof verification alone |
|---|---|---|---|---|
| cbc_enc | 1 | 0.9 s | 221 → 223 kB | 11.2 → 11.2 ms |
| crypto_auth | 2 | 2.0 s | 542 → 229 kB | 25.9 → 11.1 ms |
| stream_xsalsa20 | 4 | 4.2 s | 1,073 → 236 kB | 50.6 → 11.0 ms |
| crypto_box_easy | 8 | 8.8 s | 2,172 → 250 kB | 104 → 11.6 ms |
| ecx_s390x | 19 | 21.0 s | 5,151 → 292 kB | 252 → 11.5 ms |
| codecs | 64 | 70.3 s | 17,460 → 536 kB | 832 → 11.5 ms |

The paper's four tampering tests (compiler, source, output, replay) are rejected for the 52 programs, with both composite and succinct proofs.

Useless for a single segment, increasingly useful beyond. The remaining size is mostly a fixed part, plus the assembly contained in the receipt.

![Effect of compression on the 52 programs](figures/compression.svg)

# Limitations

- A single machine: Ryzen 9 8940HX, RTX 5070 Laptop (8 GB), RISC Zero 3.2.0.
- Pinning the image ID moves trust to the verifier binary and to the compiler present when it is built.
- The shared arena gives 32 MiB in total instead of 32 MiB per source file: a very large program could fill it, and the compiler would stop.
- Each version of the compiler has its own image ID: earlier proofs are not valid for the new one.
- Entropy is supplied by the proving machine: it is up to that machine to protect its secret.

# Redoing the measurements

    git clone --recurse-submodules https://github.com/ewenbrune/zk-compilation-improvements
    cargo build --manifest-path replication/Cargo.toml -p verifier
    cargo build -p verifier-pinned
    python3 scripts/repeat.py         # NVIDIA GPU, about 45 min
    python3 scripts/measure_todo.py   # about 8 min
    python3 scripts/figures.py        # charts in figures/, a few seconds
    cargo run -p verifier-pinned --bin states -- PROOF...   # memory digests of a composite proof

You also need the environment described in `replication/README.md`, and proofs: the scripts read `PROOFS` (by default `replication/results/campaign_cuda`) and `results/todo/trojan.crypto_auth.composite`. Too large for Git, they can be recomputed with the replication's tool. `scripts/history/` keeps the one-off scripts as they were run, in French and with the old file names.

`guest_entropy/`, `guest_shared/`, `guest_trojan/` and `verifier_pinned/` are adapted from [cosmic-turtle](https://github.com/ASSERT-KTH/cosmic-turtle), MIT license (`LICENSE-cosmic-turtle`).
