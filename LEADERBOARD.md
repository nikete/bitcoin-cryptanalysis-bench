# Benchmark leaderboard

Generated from committed reports; every claimed answer is independently reverified.

**Status: local, unreviewed baseline measurements.** Witness validity can be replayed; timings, declared work, and completeness of an original run require a trusted rerun. No production Bitcoin attack is claimed.

Rows compare only the same saved suite, exact parameters, hardware/software metadata, and limits. Ordering within a cell: complete coverage, then solutions, then failure-penalized time. Different cells have no common rank.

PAR-2 charges each failed, timed-out, or missing trial twice its time limit. Process startup is included. Declared work/success includes work from failed trials when counters are available; it is not an enforced cryptanalytic cost. Short trials are dominated by startup.

bits means subgroup-order bit length (toy DLP), unknown scalar/nonce bits (interval/leak), compared final-output bits (hash), or target difficulty bits (PoW). Round pairs mean inner/outer. Nonce reuse is a positive control.

## starter · cohort 53f8092c1044

Suite `9669d055b2da0084cf0647992121f9c0e650b298225ebccdd52047bc65c33bfe`  
Harness `27dd5da5dbb4cad666875494302ba66cab56b23f4649dfd7aeb6cb64d2cf1d0e`  
Machine: AMD EPYC 9V74 80-Core Processor; Python 3.12.14; Linux.  
Per case: 5s wall limit, 1,000,000 requested work budget, 1024 MiB address-space limit.

| Parameter cell | Solver | Solved / required | 95% success interval | PAR-2 seconds ↓ | Declared work / success ↓ |
|---|---|---:|---:|---:|---:|
| ecdlp-interval, bits=8 `3466760501` | bsgs | 5/5 | 57%–100% | 0.06647 | 406.0 |
| ecdlp-interval, bits=8 `3466760501` | brute-force | 5/5 | 57%–100% | 0.06874 | 486.0 |
| ecdlp-interval, bits=12 `470070649c` | bsgs | 5/5 | 57%–100% | 0.06665 | 482.2 |
| ecdlp-interval, bits=12 `470070649c` | brute-force | 5/5 | 57%–100% | 0.11646 | 2,647.0 |
| ecdlp-interval, bits=16 `6fc0524074` | bsgs | 5/5 | 57%–100% | 0.07679 | 729.8 |
| ecdlp-interval, bits=16 `6fc0524074` | brute-force | 5/5 | 57%–100% | 0.51856 | 22,050.8 |
| ecdlp-toy, bits=8 `3557230756` | brute-force | 5/5 | 57%–100% | 0.06602 | 86.6 |
| ecdlp-toy, bits=8 `3557230756` | bsgs | 5/5 | 57%–100% | 0.06691 | 22.8 |
| ecdlp-toy, bits=8 `3557230756` | pollard-rho | 5/5 | 57%–100% | 0.06703 | 64.8 |
| ecdlp-toy, bits=12 `b9ffc6e6e3` | bsgs | 5/5 | 57%–100% | 0.06599 | 77.6 |
| ecdlp-toy, bits=12 `b9ffc6e6e3` | brute-force | 5/5 | 57%–100% | 0.06628 | 1,024.0 |
| ecdlp-toy, bits=12 `b9ffc6e6e3` | pollard-rho | 5/5 | 57%–100% | 0.06732 | 193.0 |
| ecdlp-toy, bits=16 `2720950f8f` | pollard-rho | 5/5 | 57%–100% | 0.06601 | 776.8 |
| ecdlp-toy, bits=16 `2720950f8f` | bsgs | 5/5 | 57%–100% | 0.06619 | 284.4 |
| ecdlp-toy, bits=16 `2720950f8f` | brute-force | 5/5 | 57%–100% | 0.08610 | 16,469.4 |
| ecdlp-toy, bits=20 `5bf1fc8c5b` | pollard-rho | 5/5 | 57%–100% | 0.06634 | 2,610.4 |
| ecdlp-toy, bits=20 `5bf1fc8c5b` | bsgs | 5/5 | 57%–100% | 0.06691 | 1,028.8 |
| ecdlp-toy, bits=20 `5bf1fc8c5b` | brute-force | 5/5 | 57%–100% | 0.29689 | 208,729.4 |
| ecdsa-nonce-leak, bits=8 `c7b19b91a3` | bsgs | 5/5 | 57%–100% | 0.10618 | 1,547.2 |
| ecdsa-nonce-leak, bits=8 `c7b19b91a3` | brute-force | 5/5 | 57%–100% | 0.11606 | 1,682.2 |
| ecdsa-nonce-leak, bits=12 `c02c7d1602` | bsgs | 5/5 | 57%–100% | 0.11758 | 1,614.6 |
| ecdsa-nonce-leak, bits=12 `c02c7d1602` | brute-force | 5/5 | 57%–100% | 0.13653 | 3,233.8 |
| ecdsa-nonce-leak, bits=16 `5999252034` | bsgs | 5/5 | 57%–100% | 0.11662 | 1,915.4 |
| ecdsa-nonce-leak, bits=16 `5999252034` | brute-force | 5/5 | 57%–100% | 0.79075 | 36,943.0 |
| ecdsa-nonce-reuse, bits=256 (positive control) `8865086dcc` | nonce-reuse | 5/5 | 57%–100% | 0.07719 | 381.4 |
| sha256d-collision, bits=12, rounds=64/64 `1a4757192f` | birthday | 5/5 | 57%–100% | 0.04032 | 61.2 |
| sha256d-collision, bits=16, rounds=16/16 `4a4aa56862` | birthday | 5/5 | 57%–100% | 0.07644 | 255.6 |
| sha256d-collision, bits=16, rounds=16/64 `6fb0647f5e` | birthday | 5/5 | 57%–100% | 0.08804 | 443.4 |
| sha256d-collision, bits=16, rounds=32/32 `82ac223055` | birthday | 5/5 | 57%–100% | 0.10691 | 241.8 |
| sha256d-collision, bits=16, rounds=32/64 `977eab91c8` | birthday | 5/5 | 57%–100% | 0.09714 | 318.6 |
| sha256d-collision, bits=16, rounds=64/16 `748a1e4afe` | birthday | 5/5 | 57%–100% | 0.06577 | 434.8 |
| sha256d-collision, bits=16, rounds=64/32 `5f2af24b2e` | birthday | 5/5 | 57%–100% | 0.08688 | 316.6 |
| sha256d-collision, bits=16, rounds=64/64 `c14536817b` | birthday | 5/5 | 57%–100% | 0.06119 | 306.8 |
| sha256d-collision, bits=20, rounds=64/64 `c423bab407` | birthday | 5/5 | 57%–100% | 0.06677 | 1,420.0 |
| sha256d-pow, bits=8, rounds=64/64 `edd0d7d0b1` | enumerate | 5/5 | 57%–100% | 0.04064 | 174.4 |
| sha256d-pow, bits=12, rounds=64/64 `b07976fb1e` | enumerate | 5/5 | 57%–100% | 0.05977 | 5,097.6 |
| sha256d-pow, bits=16, rounds=64/64 `bad7cbab3a` | enumerate | 5/5 | 57%–100% | 0.20784 | 90,465.2 |
| sha256d-preimage, bits=8, rounds=16/16 `248f11d65c` | enumerate | 5/5 | 57%–100% | 0.07619 | 349.4 |
| sha256d-preimage, bits=8, rounds=16/64 `504c6291da` | enumerate | 5/5 | 57%–100% | 0.07650 | 344.6 |
| sha256d-preimage, bits=8, rounds=32/32 `971c9ff995` | enumerate | 5/5 | 57%–100% | 0.10627 | 365.8 |
| sha256d-preimage, bits=8, rounds=32/64 `54c3a1de6e` | enumerate | 5/5 | 57%–100% | 0.08842 | 218.0 |
| sha256d-preimage, bits=8, rounds=64/16 `7c5c1329df` | enumerate | 5/5 | 57%–100% | 0.05290 | 203.6 |
| sha256d-preimage, bits=8, rounds=64/32 `0a42ffcfc2` | enumerate | 5/5 | 57%–100% | 0.07735 | 207.0 |
| sha256d-preimage, bits=8, rounds=64/64 `fd65c549b4` | enumerate | 5/5 | 57%–100% | 0.04709 | 174.6 |
| sha256d-preimage, bits=12, rounds=64/64 `67484936cd` | enumerate | 5/5 | 57%–100% | 0.06026 | 5,308.6 |
| sha256d-preimage, bits=16, rounds=64/64 `97d30d5a51` | enumerate | 5/5 | 57%–100% | 0.22676 | 98,708.6 |
| sha256d-second-preimage, bits=8, rounds=64/64 `05dc7a08e3` | enumerate | 5/5 | 57%–100% | 0.04825 | 262.8 |
| sha256d-second-preimage, bits=12, rounds=64/64 `1a4757192f` | enumerate | 5/5 | 57%–100% | 0.04709 | 2,548.0 |
| sha256d-second-preimage, bits=16, rounds=64/64 `c14536817b` | enumerate | 5/5 | 57%–100% | 0.11644 | 41,477.2 |

## structural-positive-control · cohort 37aaf6413918

Suite `a7af7e82ddfe7169932b294c28cd991ba173b1c7895a31ad2970bc970787acde`  
Harness `27dd5da5dbb4cad666875494302ba66cab56b23f4649dfd7aeb6cb64d2cf1d0e`  
Machine: AMD EPYC 9V74 80-Core Processor; Python 3.12.14; Linux.  
Per case: 5s wall limit, 10,000 requested work budget, 1024 MiB address-space limit.

| Parameter cell | Solver | Solved / required | 95% success interval | PAR-2 seconds ↓ | Declared work / success ↓ |
|---|---|---:|---:|---:|---:|
| sha256d-collision, bits=256, rounds=4/64 `aefd505cfe` | early-round-structure | 5/5 | 57%–100% | 0.04667 | 2.0 |
| sha256d-collision, bits=256, rounds=4/64 `aefd505cfe` | birthday | 0/5 | 0%–43% | 10.00000 | unavailable |

## How to improve a row

Implement the stdio solver protocol, run on the same suite and limits, and submit code plus raw results. Maintainers rerun the baseline and candidate together on fresh cases before promoting a result. See [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md), and [methodology](docs/METHODOLOGY.md).

Small sample intervals are deliberately wide. Increase independent trials and test several adjacent sizes before claiming a scaling improvement. Timing differences between Python implementations do not by themselves demonstrate a cryptographic weakness.
