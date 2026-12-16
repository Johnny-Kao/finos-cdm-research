# CDM rounding research

Upstream: [FINOS Common Domain Model](https://github.com/finos/common-domain-model), development snapshot `c1864bdd1c8a55d781c5b33381590e9488f4aa7e`. Credit: FINOS CDM Working Group. Upstream source and its license remain in the upstream repository; this repository contains a small research transformation and its validation workflow only.

The Java rounding implementation performs exact division before rounding, which rejects non-terminating decimal quotients. The candidate rounds the quotient directly to scale zero using the existing rounding mode. The workflow first checks that the new regression fails on the pinned original implementation, then applies the candidate and runs the standard Maven package build.
