# Experiment Overview

The headings match the experiment keys in `scores_train.json` / `scores_test.json`. Each experiment scores the same four quantities for the designs a submission produces: histogram error (`log10_mse`), bits per user (`communication_bits`), exact one-report attack success (`attack_success`) and server reconstruction work (`decode_work`). The evaluator simulates the users and decodes their reports itself. Populations use the paper's shapes with a support relabelling hidden from the method, drawn fresh for every trial. Each experiment averages over several domain sizes within 15% of the size in its name; the hidden test's sizes are never shown to the method, so a design procedure is measured on instances it has not seen.

## utility_zipf_k1024_eps1

Tests the strong-privacy end of the paper's privacy sweep on a skewed population over a moderate domain. At this budget, subset-based reports are long, so the communication-versus-accuracy trade-off is most visible here.

## utility_zipf_k1024_eps2

Tests the central setting: a skewed population over a moderate domain at a middle privacy level. It establishes whether a design matches near-optimal estimation error while sending fewer bits than full-domain subset reports.

## utility_spike_k1024_eps2

Same domain and privacy level, with every user holding one (hidden) value. Checks that the error, bits and attack-exposure profile does not depend on the population's shape.

## utility_zipf_k1024_eps3

Skewed population at a weaker privacy level, where reports are shorter and error is lower. Checks that a design's advantage holds as the budget changes.

## utility_spike_k1024_eps3

Concentrated population at the weaker privacy level. Second population shape for the budget sweep.

## utility_zipf_k22000_eps2

The large-domain setting, with the highest weight. With `k` larger than `n`, it tests whether a design stays accurate and well-conditioned, keeps messages far below full-domain subset reports, and keeps reconstruction work practical as the domain grows.
