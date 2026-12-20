# zk-compilation-improvements

Five improvements to the zero-knowledge compilation of Ron and Monperrus ([arXiv 2602.11887](https://arxiv.org/abs/2602.11887)), measured against [our replication](https://github.com/ewenbrune/zk-compilation-replication), included here at a fixed version (`replication/`). Work in progress, not reviewed by the authors.

**Read [RESULTS.md](RESULTS.md)**: for each improvement, the problem, the implementation, the settings to enable and the measurements.

| Improvement | Origin | Effect | Code |
|---|---|---|---|
| I1. Image ID pinned at compile time | Authors' TODO | Verification: about 32 s less; substituted compiler rejected | `verifier_pinned/` |
| I2. Entropy in memory | Authors' TODO | Closes one leak, limited benefit here | `guest_entropy/` |
| I3. Shared memory arena | Ours | Proving: 13 to 16 s less | `guest_shared/` |
| I4. Proof compression | Ours, with RISC Zero | Smaller proofs, faster to verify, longer to create | `host_succinct/`, `replication/tool/` |
| I5. Compiler built with `-O2` | Ours | Same assembly, 36 % fewer cycles, about 30 % less proving time | `guest_O2/`, `scripts/build_optimized.sh` |

**In short**, with I1 and I4 combined, on the same machine ([details](RESULTS.md#8-summary-from-the-paper-to-our-best-version)):

| | Paper's version | Best version |
|---|---|---|
| Compiler replaced on disk | accepted | rejected |
| Fake proof, with `RISC0_DEV_MODE=1` | accepted | rejected |
| Complete verification | 32 to 34 s | about 0.03 s |
| Proofs of the 52 programs | 80.3 MB | 12.8 MB |
| Time to create them | 1,364 s | 1,723 s, or 1,195 s with I5 |

`guest_trojan/` is a trojaned compiler **for demonstration only**. `results/` and `figures/` hold the measurements and charts. `scripts/` holds the measurement scripts; `scripts/history/` keeps the one-off ones as they were run, in French and with the old file names.

`guest_entropy/`, `guest_shared/`, `guest_trojan/`, `verifier_pinned/` and `host_succinct/` are adapted from [cosmic-turtle](https://github.com/ASSERT-KTH/cosmic-turtle), MIT license (`LICENSE-cosmic-turtle`).
