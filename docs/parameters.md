# Model parameters

Every epidemiological parameter used by the models, with its source. The same values live in
`src/seir_ward/parameters.py`, and a test keeps the two in step. BibTeX entries are in
`paper/references.bib` under the keys given below.

## Table

| Symbol | Meaning | Default | Range | Unit | Source | Where in the source |
|---|---|---|---|---|---|---|
| `D_E` | Latent period (infection to infectiousness), mean | 1 | 0.5–1.4 | days | `carrat2008`, `lessler2009` | Carrat: abstract, shedding "increased sharply between 0.5 and 1 day after challenge"; Lessler: abstract, median incubation of influenza A 1.4 days (95 % CI 1.3–1.5) |
| `D_I` | Infectious period, mean | 4.8 | 4.31–5.29 | days | `carrat2008` | Abstract: duration of viral shedding averaged over 375 participants, 4.80 days (95 % CI 4.31–5.29) |
| `R_0` | Basic reproduction number of seasonal influenza | 1.28 | 1.19–1.37 | dimensionless | `biggerstaff2014` | Abstract, Results: median R for seasonal influenza 1.28 (IQR 1.19–1.37), 47 values from 24 studies |

## Derived rates for the ODE model

The ODE model uses rates per day, computed from the table:

- `sigma = 1 / D_E` (from E to I), default 1.0 per day;
- `gamma = 1 / D_I` (from I to R), default 1 / 4.8 ≈ 0.208 per day;
- `beta = R_0 * gamma` (transmission), default 1.28 / 4.8 ≈ 0.267 per day.

The per-window transmission probability of the network model is not a literature value: it is
calibrated from `R_0`, `D_I` and the contact rate measured in the data (issue #8).

## Assumptions

1. **Latent period.** No source reports the latent period directly. Carrat et al. (2008) show
   that viral shedding starts between 0.5 and 1 day after inoculation, which bounds the time to
   infectiousness. Lessler et al. (2009) give the incubation period (infection to symptoms),
   which is an upper bound for the latent period because shedding starts before symptoms. The
   default, 1 day, is the upper end of the window in Carrat et al.; the range goes from the
   lower end of that window (0.5 days) to the median incubation period of influenza A
   (1.4 days).
2. **Infectious period.** Taken as the duration of viral shedding. The range is the 95 %
   confidence interval of the mean, which is narrow; it describes uncertainty about the mean,
   not person-to-person variation.
3. **Population.** Carrat et al. (2008) reviewed challenge studies in healthy adult volunteers
   and note that no such data exist for children or elderly people, whose natural history may
   differ. The ward in the data is geriatric, so the patients' periods may be longer.
4. **Reproduction number.** The seasonal median is used, not pandemic values. It comes from
   community epidemics; transmission inside a ward may differ, which is one reason the network
   model calibrates its transmission probability from this value instead of assuming a
   per-contact risk.
5. **Distributions.** Both models treat the latent and infectious periods as exponentially
   distributed with the means above (the standard assumption of the ODE SEIR model). This is a
   modelling choice, not a value from the sources.
