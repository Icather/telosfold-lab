# How a recording passed our flock test

[简体中文](EXPERIMENTS.zh-CN.md) · [Run the experiment](https://icather.github.io/telosfold-lab/) · [Use the probe](README.md#try-it-on-your-own-workflow)

A test counted birds that stayed near a partner over time. It passed on a working flock. We then played back recorded positions, velocities and neighbor records. **The same test passed again.** All the observations the test expected were on the recording.

We kept one bird's heading at 30° and changed a neighbor from 330° to 100°. The first bird's next heading gave the game away.

| Neighbor's starting heading | Working flock | Recorded observation |
| --- | ---: | ---: |
| 330° | 27.69° | 27.69° |
| 100° | 32.46° | 27.69° |

The generated flock really did interact. Its acceptance test allowed an imitation to pass. This led to the single-member check in the [Swarm Protocol](docs/protocol/swarm.md).

## What anyone can rerun

### Turn a bird

The public [simulation](docs/engine.js) is a new illustration of the failure above. It uses 48 members, independent of the earlier 100-bird project. No AI runs in the page.

1. Generate an unmodified flight from a seed and starting tick.
2. In both panels turn one member's heading by 110° relative to its saved heading for 15 ticks. The live simulation updates every member. The other panel updates the selected bird and keeps its 47 peers on the saved paths.
3. Compare each peer with **its own position on the original flight at the same tick**. Count it once if its Euclidean displacement ever reaches 3 units over 120 ticks. Exclude the selected bird. The world measures 620 × 364 units at all screen sizes.

The [checked-in example](examples/telosfold.json) uses seed 31, tick 0, member 23 (zero-based) and +110°. [Open this exact trial](https://icather.github.io/telosfold-lab/?v=1&s=31&t=0&b=23&a=110&run=1). It yields 19 of 47 peers in the live arm and 0 in the replay. The animation in the README starts the intervention 45 ticks later, so 23 peers respond.

```sh
node verify.cjs examples/telosfold.json
node evidence/sweep.cjs --check
```

To check your own run, substitute the downloaded JSON file in the first command. The verifier reuses the simulation and recomputes every result field. It checks reproducibility under this model. It cannot authenticate who ran it or independently validate the equations.

The [sweep](evidence/sweep.json) tests each of the 48 birds at four (seed, tick) pairs, (31, 0), (73, 90), (89, 180) and (101, 270). The browser runs the [same sweep](docs/sweep.js) locally. Each bird gets +110°, −110° and 0°.

| Input | Runs | Live with ≥1 shifted peer | Replay with ≥1 shifted peer |
| --- | ---: | ---: | ---: |
| Nonzero turn | 384 | 384 | 0 |
| Zero turn | 192 | 0 | 0 |

Among the 384 turns, the minimum, median and maximum counts were **3, 18 and 47**. Zero replay responses follow directly from the construction. These are correlated, deterministic cases in a small simulation. They say nothing about how often real agents cooperate. Showing that peers move also leaves the shared goal untested.

### Check a real dispatch

`python -m examples.word_count` starts two local Python processes. The lines `sun rain sun` and `rain sun sun` have equal counts. If both workers receive the first line, the total is still exactly right. The [dispatcher](examples/word_count.py) compares the total with a serial count and checks that each source line was sent exactly once. This detects a bad assignment even with a correct total. The check assumes the dispatcher and workers are trusted.

## Where the protocol came from

On 11 December 2026, we tried eight fresh `gpt-6.2-sol` sessions. We exported only files from parentless Git commits, checked the Git object hashes and gave the files as text, with binary data encoded in Base64. The model produced edits. An operator ran them locally. Sessions had no browsing, file access, shell, prior runs or evaluation cases. Where a repair round was available, the model received output only from its own requested commands. Audited sessions made zero tool calls. This controls session inputs. Prior model exposure through training remains unknown.

| Starting project | Capability at the root | Sessions |
| --- | --- | ---: |
| [JackWetherell/pyboids · b2266a7](https://github.com/JackWetherell/pyboids/tree/b2266a742c4f1c6d100a010f6695f3ce26e90895) | 100 moving birds with wall avoidance. Removing peers had no effect in our small fixtures. | 5 |
| [Teffluvium/my_boids · 3671ce5](https://github.com/Teffluvium/my_boids/tree/3671ce503c3610b2c22996f3051e736485644531) | Three stationary objects over 51 frames. | 1 |
| [benhoyt/countwords · 08f9231](https://github.com/benhoyt/countwords/tree/08f92315f1eb6b510530a25c31fbfeb5c73f11d6) | Several programs counting a whole input each. The Python path was serial. | 2 |

The first flock already carried the Boids name. We selected the earliest available source, without assuming the authors had never considered collective motion.

| Version or control | Result of independent checks |
| --- | --- |
| Flock, no protocol | Peer effects in fresh two- and three-bird tests. Eight tests passed. |
| Flock, v0.1.0 | A carefully prepared pair interacted. The regular 100-bird use case lacked evidence. One regression expected 75 and observed 150. We added a normal-use requirement. |
| Flock, v0.1.1 | The full-size flock met its partner criterion on fresh seeds. Its fixed test also accepted the recording above. We added a check using a changed contribution. |
| Flock, v0.1.2, two separate runs | Both passed fresh seeds 31 and 73. Changing one neighbor moved the observer by 24.83 and 29.73 pixels respectively after 32 ticks. Six and eight regression tests passed. The sizes of the effects do not rank the implementations. |
| Formation, v0.1.2 | A leader and two successive followers reached the new formation at seed 557 and target (36, 444). Supplying the old leader position failed the final 25-tick check. |
| Word count, v0.1.2 | Two processes matched the original on nine inputs. Repeating one interval was rejected even when the total matched. On 8,241,500 words, five alternating warm runs gave median times of 1.214 s serial and 1.273 s with two processes. No speedup was observed. |
| Word count, no protocol | A Go coordinator and two local HTTP workers matched the root implementation. Losing a required worker stopped the run without partial output. |

Four sessions used the same frozen [Chinese protocol](docs/protocol/swarm.zh-CN.md), UTF-8 with LF, SHA-256 `597de4734bbd8ce188a4089187b07ac125fe33e0c57d2955090e5c9e3832a773`. The English translation has not undergone these trials. The original time comparison used ten repetitions of [this public text](https://github.com/GITenberg/The-King-James-Version-of-the-Bible_10/blob/e876c82a7299f0615ba035607f1c75d7945acc04/10.txt).

## What the public probe found later

We connected [telosfold.py](telosfold.py) to five archived outputs and recorded [the four observations per check](evidence/archived-probes.json) in A, B, B, A order. Three flocks crossed the predicted 30° boundary. Returning the first recorded observation every time yielded `unchanged` for each. The formation lost its final condition when its leader supplied stale data. The counter rejected a duplicate interval. These are new measurements on existing outputs, separate from the eight generation sessions.

The archive summary omits upstream code, model patches, local paths and session logs. Readers can rerun the new demonstrations and checks here. The historical results are reported observations, with insufficient public material to reproduce those exact builds.

**Both no-protocol controls worked.** The same text supported different implementations under these conditions. A single model, two controls and different design choices cannot establish a success-rate improvement. The study covers software and simulations. Hardware and deployment remain untested.

## Related work

[Craig Reynolds' Boids](https://www.red3d.com/cwr/boids/) explains how local rules can produce coordinated movement. [Segura et al. on metamorphic testing](https://eprints.whiterose.ac.uk/id/eprint/110335/1/segura16-tse.pdf) survey tests based on relationships between runs. [Shah's Causal Agent Replay](https://arxiv.org/abs/2606.08275) studies which steps led to agent failures. Our small check asks whether changing one contribution produces a specific, independently measurable consequence.
