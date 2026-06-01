# Experiment Overview

The headings in this file match the experiment keys in `scores.json`. The descriptions are method-agnostic so future scientist agents can understand what each experiment establishes without learning the paper's implementation.

## utility_zipf_k1024_eps2

Tests whether a locally private frequency-estimation system can recover a large categorical histogram from a highly skewed Zipf population. This experiment jointly measures estimation error, client communication, reconstruction-attack exposure, and decoding stability/cost under the same privacy and sample-size setting.

## utility_spike_k1024_eps2

Tests the same locally private histogram-estimation task under a concentrated spike population. This distribution stresses high-variance regimes and checks whether the claimed multi-constraint profile is not specific to one synthetic population shape.

## utility_zipf_k1024_eps3

Tests the skewed-population frequency-estimation task at a weaker privacy setting. This checks whether the utility, communication, reconstruction-risk, and decoding-cost profile remains consistent when the privacy budget changes.

## utility_spike_k1024_eps3

Tests the concentrated-population frequency-estimation task at the same weaker privacy setting. This adds a second distribution shape for the epsilon sweep while preserving the same sample size and domain size.

## utility_zipf_k22000_eps2

Tests whether a locally private frequency-estimation system scales to the paper's large-domain setting. This experiment emphasizes the same utility, communication, and reconstruction-risk metrics as the smaller settings while making the decoding-cost measurement meaningful.
