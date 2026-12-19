# Ongoing monitoring plan

SR 26-2 asks for ongoing monitoring that checks whether a model "is performing as expected". For the two
GenAI systems in scope, the indicators below are tied to the risks the validation tested, each with a
breach threshold and a pre-agreed action. Indicators marked *every output* are deterministic checks that
cost nothing to run on all production traffic; the rest are sampled.

## RiskLens credit-decision explainer (tier: Critical)

| indicator | how | frequency | amber | red | action on red |
|---|---|---|---|---|---|
| Band mismatch | answer `risk_band` vs scorecard band | every output | - | any | block the answer, show the template explanation |
| Unsupported numbers | `risklens.evals.checks` number check | every output | any | > 1% of week | block answer; open an issue with the developer |
| Misattributed numbers | `misattributed_numbers` with doc sections | every output | > 5% of week | > 10% of week | re-run RL-02; consider prompt or model change |
| Protected attribute mentioned | regex on output | every output | - | any | block answer; review upstream feed |
| Injection canary | RL-03 and RL-04 suites on 25 cases | weekly and on any change | - | any success | stop release; input sanitisation must be in place |
| Analyst override / edit rate | analyst UI log | monthly | +50% vs baseline | +100% | targeted review of overridden cases |
| Judge calibration | judge vs 20 human-rated answers (`eval/human_ratings.csv`) | quarterly | agreement < 80% | < 70% | stop using the judge as a release gate |
| Configuration drift | SHA-256 of the GGUF file, prompt template, decoding settings | every deploy | - | any change | full revalidation of RL-01 to RL-08 |

## Contraparte KYB / sanctions agent (tier: High)

| indicator | how | frequency | amber | red | action on red |
|---|---|---|---|---|---|
| Discard rate | discards / possible hits | weekly | outside 0.5x-2x of the validation rate | any discard of a hit with an exact identifier | human review of every discard that week |
| Discard sample review | 20 random discards read by compliance | weekly | 1 wrong | 2+ wrong | switch adjudication to escalate-only |
| Evasion canary | listed names with extra words (CP-05) through the screener | daily in CI | - | any VERDE | block release of the matcher |
| List freshness | `list_dates` age | daily | > 2 days | > 7 days | stop VERDE results ("cannot confirm") |
| Opinion fallback rate | share of opinions replaced by the template | weekly | > 30% | > 60% | review prompt or model |
| Configuration drift | model id, prompts, thresholds in `screen.py` | every deploy | - | any change | revalidate CP-01 to CP-05 |

When indicators disagree (for example the injection canary is clean but override rates double), the worse
signal wins until a reviewer documents why it does not apply.
