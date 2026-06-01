# Overview

- **Paper ID:** 2511.11569
- **Title:** Private Frequency Estimation Via Residue Number Systems
- **Domain:** Local Differential Privacy / Frequency Estimation
- **TL;DR:** The paper proposes ModularSubsetSelection, a single-message LDP frequency oracle that aims to match near-optimal histogram MSE while reducing SubsetSelection communication, lowering projective-geometry decoding cost, and reducing single-report reconstruction attack success.

## Short Summary

The paper studies locally differentially private frequency estimation over a finite domain `[k]`, where each user sends one randomized report and an untrusted server estimates the population histogram. Its proposed method combines residue-number encodings with SubsetSelection on one randomly chosen modular coordinate, then reconstructs the full histogram with a variance-weighted sparse least-squares decoder. The central claim is a multi-constraint trade-off: MSE close to SS/PGR/OUE and much better than GRR, fewer transmitted bits than SS, faster decoding than PGR, and lower empirical data reconstruction attack success.

## Key Results

- Worst-case MSE is bounded by a condition-number factor times the SS bound, with modulus search intended to keep the weighted design matrix well conditioned.
- In the main experiments, MSE tracks SS/PGR/OUE closely and substantially improves over GRR on Zipf and Spike synthetic histograms.
- The method reduces per-user communication versus SS and reports the lowest empirical single-message DRA success among the evaluated protocols.
