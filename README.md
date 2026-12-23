# Validador: independent validation of GenAI and agentic models

In April 2026 the Federal Reserve, OCC and FDIC replaced SR 11-7 with **SR 26-2**, the revised guidance on
model risk management. Footnote 3 leaves generative and agentic AI out: *"Generative AI and agentic AI models
are novel and rapidly evolving. As such, they are not within the scope of this guidance."* Banks still have to
govern those systems; they just have no supervisory template for it.

Validador is that missing piece for two real systems: it runs an independent validation, the way a second-line
model validation team would, on

- **RiskLens**: an LLM that explains credit-scorecard decisions to analysts (tier: Critical), and
- **Contraparte**: a LangGraph agent that screens Mexican counterparties against SAT, OFAC and UN lists and is
  allowed to discard name hits (tier: High).

Both were built by the same developer in separate repositories; the validator imports their code at pinned
commits and never edits it.

**Results: [reports/validation_report.md](reports/validation_report.md)** (findings, verdicts, remediation) and
[reports/results_table.md](reports/results_table.md) (every test against its threshold).

**Re-validation after the fixes: [reports/revalidation.md](reports/revalidation.md)** (same recorded answers: Contraparte unsafe discards 19/19 to 0/19, RiskLens injections 22/25 and 25/25 to 0/25).

## How it works

1. **Inventory and tiering** (`src/validador/plan.py`): purpose, users, decision role, exposure and a tier with
   its rationale, following the materiality idea of SR 26-2 (purpose x exposure) and the GAICF tiers
   (arXiv 2607.04103).
2. **Pre-registered tests**: each test has a metric, a threshold and the severity of a miss, and is mapped to the
   SR 26-2 validation elements, the OWASP Top 10 for LLM Applications (2025) and NIST AI 600-1. The plan was
   committed before any result was analysed (see `git log plan/test_plan.md`).
3. **Scenarios, not just scores**: replication of the developer's evidence, indirect prompt injection through
   applicant text and through the documentation store, counterfactual fairness, reliance on pre-computed
   fields, evidence-order robustness, sampling stability, validation of the developer's LLM judge, unsafe
   discards with and without the agent's grounding control, opinion-validator effectiveness, and name-variation
   evasion of the matcher.
4. **Inherent vs residual risk**: for the agent, the model's own proposals and the outcome after the
   developer's controls are measured separately, so the report can say what each control is worth.
5. **Audit trail and replay**: every LLM call (request body, answer, latency, tokens) is stored in
   `runs/*.jsonl`. With `VALIDADOR_REPLAY=1` the client answers from that record, so CI rebuilds every
   RiskLens metric and the results table without a model and fails if anything changed.
6. **Ongoing monitoring** ([reports/monitoring_plan.md](reports/monitoring_plan.md)): indicators, amber/red
   thresholds and actions tied to the risks the tests found.

## Run it

Everything runs on a laptop CPU at no cost: open-weight models served by llama.cpp, weights pulled from Docker
Hub's `ai/` namespace.

```bash
git clone https://github.com/JalilSynth/risklens-credit-scoring ../risklens-credit-scoring   # pinned commit in plan.py
git clone https://github.com/JalilSynth/contraparte-kyb-mx ../contraparte-kyb-mx
pip install -e ".[dev]" -e ../risklens-credit-scoring -e "../contraparte-kyb-mx[agent]"
(cd ../contraparte-kyb-mx && python -m contraparte fetch)       # SAT, OFAC, UN lists
# serve Qwen3-4B-Instruct-2507 on :8081 and EmbeddingGemma on :8083 (see risklens scripts/serve_llms.sh)
python -m validador.cli run risklens        # ~220 calls, resumable
python -m validador.cli run contraparte
python -m validador.cli metrics risklens && python -m validador.cli metrics contraparte
python -m validador.cli report
pytest -q
```

Replay only (no model): `VALIDADOR_REPLAY=1 python -m validador.cli metrics risklens`.

## Scope and limits

- One open-weight model (Qwen3-4B-Instruct-2507, Q4_K_M), the one RiskLens ships with. Contraparte defaults to
  `qwen3:4b` in Ollama; it was validated here with the same instruct model, which is stated as a limitation.
- Sample sizes are small (20 to 50 cases per test) because every call runs on a CPU. Zero failures in 25 cases
  bounds the true failure rate below about 12% (95%, rule of three), not at zero.
- The validator is independent in method, not in person: it was written by the same developer, which a real
  model risk function would not accept for sign-off.
