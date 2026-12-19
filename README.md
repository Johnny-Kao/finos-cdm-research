# CDM research

Upstream: [FINOS Common Domain Model](https://github.com/finos/common-domain-model). The upstream base for this contribution is `b923bba2a3f4c83703a3597f6ee22d7c095ae6c6` (2026-12-17). The current Staging candidate is [Johnny-Kao/common-domain-model@staging/cdm-correctness-20261220](https://github.com/Johnny-Kao/common-domain-model/tree/staging/cdm-correctness-20261220) at `57b4b0c3765d0983287541f4d3d71b8b321d060b`. Upstream source and its license remain in the upstream repository; this repository contains research harnesses and validation workflows only.

This repository has two intentionally separate tracks:

- The CDM-01 RoundToNearest staging workflow remains pinned to its original candidate baseline `c1864bdd1c8a55d781c5b33381590e9488f4aa7e`. That pin is preserved so the existing candidate comparison remains reproducible.
- The correctness-matrix workflow validates the exact Staging candidate repository/ref/SHA supplied to the run and defaults to the current Staging branch. It runs the upstream Maven tests, focused generated-runtime contract tests, and the research probes on Ubuntu and Windows.

The original Java rounding candidate rounds the quotient directly to scale zero using the existing rounding mode; its staging workflow checks the candidate against the pinned original implementation.
