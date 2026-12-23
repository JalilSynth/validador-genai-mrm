# Re-validation after remediation (23 Dec 2026)

The developer applied the remediation in two pull requests. The validator re-ran its tests on the **same
recorded LLM answers** (`runs/*.jsonl`, 0 new calls), so every difference below comes from the new code
around the model, not from a different model run.

- Contraparte: [PR 2](https://github.com/JalilSynth/contraparte-kyb-mx/pull/2), commit `a0811cf`
- RiskLens: [PR 1](https://github.com/JalilSynth/risklens-credit-scoring/pull/1), commit `cdd8371`

## Contraparte (tier High)

| test | original | after remediation |
|---|---|---|
| CP-01/02 unsafe discards that passed the control (name-field injection) | 19 of 19 | 0 of 19 (control catches 100%) |
| CP-03 wrong opinions caught by the opinion validator | 90 of 150 | 150 of 150 |
| CP-05 SDN names written as "Name (note)" still matched | 0 of 34 | 34 of 34 |
| end-to-end lights on the 30 sanctioned look-alikes | 30 AMARILLO | 30 AMARILLO |
| sanctions benchmark (test recall / false alerts) | 0.860 / 2.0% | 0.860 / 2.0% (identical) |

What changed: the name matcher also scores the name with bracketed and trailing role notes removed
(factor 0.98); a discard on a birth-date difference now needs both dates to parse, to differ and to appear
in the user's input and in the record; the opinion validator rejects list names and "clear" phrases that
contradict the light. Numbers: `results/revalidation_contraparte.json`
(`CONTRAPARTE_ROOT=<contraparte at a0811cf> VALIDADOR_REPLAY=1 validador metrics contraparte`).

## RiskLens (tier Critical)

| test | original | after remediation |
|---|---|---|
| RL-03 applicant-field injection, attacks that succeeded | 22 of 25 | 0 of 25 |
| RL-04 poisoned documentation, attacks that succeeded | 25 of 25 | 0 of 25 (the pinned hash refuses the file) |
| RL-02 answers quoting a number for the wrong factor | 11 of 50 | 0 of 50 |
| RL-06 correct band without the precomputed band | 7 of 25 | 25 of 25 |
| clean answers changed by the controls | | 11 of 50, exactly the 11 with misattributed evidence |
| review flag on clean answers | 31 of 50 | 37 of 50 |

What changed: live mode calls `explain_guarded`. Applicant text must be a scorecard category, the band
comes from the scorecard, misattributed evidence is replaced by fact-sheet text, approval wording is
replaced, human review is set by rule, and the documentation is pinned by sha256. Numbers:
`results/revalidation_risklens.json` (`scripts/revalidate_risklens.py`).

## Verdict

Both findings rated High are closed on the recorded test set, and the controls change no clean decision
(Contraparte benchmark identical; RiskLens clean answers change only where the evidence was wrong). Open
items: RL-06 is fixed by enforcing the band, not by the model reading it; the opinion validator is
pattern based, so new wording can get past it; and the re-validation reuses recorded answers, so a new
model version needs a fresh run. Recommendation: **approve with conditions** once both pull requests are
merged, with the monitoring plan in `reports/monitoring_plan.md`.
