# Overview

- **Paper ID:** 2511.11569
- **Title:** Private Frequency Estimation Via Residue Number Systems
- **Domain:** Local Differential Privacy / Frequency Estimation
- **TL;DR:** ModularSubsetSelection encodes values by residues modulo a few primes and has each user report SubsetSelection on one random residue. It aims to match the error of near-optimal oracles with about half of SubsetSelection's message length and an efficient sparse least-squares decoder.

## Short Summary

The paper studies locally differentially private frequency estimation over a finite domain `[k]`, where each user sends one randomized report and an untrusted server estimates the population histogram. Its method, MSS, combines a residue-number encoding with SubsetSelection on one randomly chosen residue, then reconstructs the histogram with a variance-weighted sparse least-squares decoder. The claim is a multi-constraint trade-off: MSE close to SS/PGR/OUE and much better than GRR, fewer bits than SS, faster decoding than PGR, and low single-report attack success.

## This Gym

A submission is a design procedure, `design(k, epsilon, n)`, that returns a public design within a family that contains SS, GRR and MSS. The evaluator calls it on domain sizes around the paper's (hidden ones in the test), simulates users from the paper's Zipf and Spike populations with a hidden relabelling, runs the randomizer and a fixed unbiased decoder, and scores error, bits, exact attack success and decoding work. See `evaluation.md`.

## Key Results (paper)

- At `k = 1024`, epsilon = 2: MSE 8.4e-5 for MSS vs 7.2e-5 for SS (1.15x) and 2.6e-3 for GRR. Bits: MSS 260 vs SS 535.
- At `k = 22000`, epsilon = 2: MSS MSE 1.08x SS, bits 6617 vs 11588.
- Worst-case MSE is bounded by `cond(A_w)` times SS's; the modulus search keeps `cond(A_w) <= 10`.
