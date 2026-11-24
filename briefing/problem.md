# Problem Definition

This benchmark is about locally differentially private (LDP) frequency estimation. There are `n` users, each holding one private categorical value in a finite domain `[k] = {0, ..., k-1}`. Each user sends a single epsilon-LDP randomized report to an untrusted server, and the server must estimate the full histogram `f`, where `f_v` is the fraction of users holding `v`.

The protocol family is fixed so that privacy, message length and attack exposure can be computed exactly for any submission:

- the server publishes, before any data is seen, a list of at most 20 **blocks**; block `j` has an alphabet size `m_j` (2 <= m_j <= k), a public map `h_j: [k] -> [m_j]`, a subset size `omega_j` (1 <= omega_j <= m_j - 1) and a sampling probability;
- each user draws a block `J` independently of their value and reports `(J, Z)`, where `Z` is a size-`omega_J` subset of `[m_J]` produced by SubsetSelection with budget epsilon around `h_J(x)` (the true value is in `Z` with the boosted probability, otherwise `Z` avoids it; all subsets of each kind are equally likely);
- the server aggregates the reports and reconstructs `f` with a fixed unbiased weighted least-squares decoder, so the design must make `f` identifiable from the reports.

Every member of this family is epsilon-LDP. It includes full-domain SubsetSelection and randomized response (one block, identity map), and any multi-block design with arbitrary public maps, subset sizes and block probabilities. A solution is a design procedure: given a domain size `k`, a budget epsilon and the number of users `n`, it returns the public design. It is scored on domain sizes it has not seen, around the paper's `k = 1024` and `k = 22000`, under a CPU budget per instance.

Do not assume any particular choice of maps here. A future scientist should be able to propose any design in the family.

## Research Question

Which public designs give accurate histogram estimates while keeping each user's message short, the server's reconstruction work small, and a one-report reconstruction attack unlikely to succeed?

## Why It Matters

Federated telemetry and analytics need population statistics without collecting raw values. A useful protocol must be accurate, cheap to send from clients, cheap to decode on the server, and resistant to inference from any single report. These goals pull against each other.

## Success Criteria

A successful design should:

- reach low histogram mean squared error at the paper's privacy levels, domain sizes and population shapes;
- use fewer bits per user than full-domain SubsetSelection;
- keep the exact single-report attack success low;
- keep the server's reconstruction work practical.
