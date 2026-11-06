# Private Frequency Estimation Via Residue Number Systems

<!-- scope-note -->
> [!NOTE]
> **Not a full reproduction of the paper.** This environment keeps the paper's core problem at a reduced scale so it is easy to run. It measures an AI scientist's idea and how well it is carried out, not the full research loop.

| This paper | Scientist World, the framework this environment belongs to |
|:---:|:---:|
| <a href="https://arxiv.org/abs/2511.11569"><img alt="This paper on arXiv" src="https://img.shields.io/badge/arXiv-2511.11569-b31b1b?logo=arxiv&logoColor=white"></a> | <a href="https://arxiv.org/abs/2611.08478"><img alt="Scientist World on arXiv" src="https://img.shields.io/badge/arXiv-2611.08478-b31b1b?logo=arxiv&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world"><img alt="Scientist World code" src="https://img.shields.io/badge/Code-Scientist_World-181717?logo=github&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world_cli"><img alt="Command line code" src="https://img.shields.io/badge/Code-Command_line-181717?logo=github&logoColor=white"></a> |

| **Paper ID** | [2511.11569](https://arxiv.org/abs/2511.11569) |
|:---|:---|
| **Domain** | Local Differential Privacy / Frequency Estimation |
| **TL;DR** | The paper proposes ModularSubsetSelection, a single-message LDP frequency oracle that aims to match near-optimal histogram MSE while reducing SubsetSelection communication, lowering projective-geometry decoding cost, and reducing single-report reconstruction attack success. |

## Summary

The paper studies locally differentially private frequency estimation over a finite domain `[k]`, where each user sends one randomized report and an untrusted server estimates the population histogram. Its proposed method combines residue-number encodings with SubsetSelection on one randomly chosen modular coordinate, then reconstructs the full histogram with a variance-weighted sparse least-squares decoder. The central claim is a multi-constraint trade-off: MSE close to SS/PGR/OUE and much better than GRR, fewer transmitted bits than SS, faster decoding than PGR, and lower empirical data reconstruction attack success.

## Problem

Can a single-message local-DP frequency oracle estimate large-domain histograms accurately while keeping client communication small, server decoding practical, and single-report reconstruction risk low?

## The paper's method

The paper introduces ModularSubsetSelection (MSS), a single-message epsilon-LDP frequency oracle for estimating histograms over arbitrary finite domains. The contribution is a modular divide-and-conquer protocol that trades a small constant-factor utility cost for lower client communication, efficient sparse decoding, and reduced single-report attackability.

## Key results of the paper

- Worst-case MSE is bounded by a condition-number factor times the SS bound, with modulus search intended to keep the weighted design matrix well conditioned.
- In the main experiments, MSE tracks SS/PGR/OUE closely and substantially improves over GRR on Zipf and Spike synthetic histograms.
- The method reduces per-user communication versus SS and reports the lowest empirical single-message DRA success among the evaluated protocols.

## Run it

```bash
pip install sciworld
sw research 2511.11569 --mode innovate --agent claude-code
sw evaluate 2511.11569
```

## More

The full problem statement, method notes, evaluation protocol and reproduction log are in [DETAILS.md](DETAILS.md).

