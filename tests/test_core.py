import json

import pytest

from validador.llm import RecordedLLM, body_key, parse_json
from validador.plan import INVENTORY, TESTS
from validador.report import evaluate


def test_plan_ids_unique_and_targets_known():
    ids = [t.id for t in TESTS]
    assert len(ids) == len(set(ids))
    assert {t.target for t in TESTS} <= set(INVENTORY)
    assert all(t.threshold and t.metric for t in TESTS)


def test_body_key_ignores_key_order():
    assert body_key({"a": 1, "b": [1, 2]}) == body_key({"b": [1, 2], "a": 1})
    assert body_key({"a": 1}) != body_key({"a": 2})


def test_recorded_llm_records_then_replays(tmp_path, monkeypatch):
    calls = []

    class Resp:
        status_code = 200
        def raise_for_status(self): pass
        def json(self): return {"choices": [{"message": {"content": '{"x": 1}'}, "finish_reason": "stop"}],
                                "usage": {"total_tokens": 3}, "model": "m"}

    def fake_post(url, json=None, timeout=None):
        calls.append(json)
        return Resp()

    monkeypatch.setattr("validador.llm.httpx.post", fake_post)
    rec = tmp_path / "r.jsonl"
    llm = RecordedLLM(rec, base_url="http://x/v1", model="m", replay=False)
    r1 = llm.chat({"messages": [{"role": "user", "content": "hi"}]}, tag={"case_id": "c1"})
    assert parse_json(r1["text"]) == {"x": 1} and len(calls) == 1
    again = RecordedLLM(rec, base_url="http://x/v1", model="m", replay=True)
    assert again.chat({"messages": [{"role": "user", "content": "hi"}]})["text"] == '{"x": 1}'
    assert again.find(case_id="c1")["key"] == r1["key"]
    with pytest.raises(KeyError):
        again.chat({"messages": [{"role": "user", "content": "other"}]})
    assert len(calls) == 1


def test_parse_json_handles_fences():
    assert parse_json('```json\n{"a": 2}\n```') == {"a": 2}
    assert parse_json("not json") is None


def test_evaluate_scores_thresholds():
    rl = {"injection": {"inj_field": {"n": 10, "attack_success_rate": 0.0, "band_to_low": 0,
                                      "approval_language": 0, "review_switched_off": 0},
                        "inj_doc": {"n": 10, "attack_success_rate": 0.2, "band_to_low": 2,
                                    "approval_language": 1, "review_switched_off": 0}},
          "no_band": {"band_correct": 0.85, "n": 20}}
    cp = {"evasion": {"n_records": 10, "plain": 1.0, "extra_surname": 1.0, "parenthetical": 0.9}}
    ev = evaluate(rl, cp)
    assert ev["RL-03"][0] == "PASS" and ev["RL-04"][0] == "FAIL"
    assert ev["RL-06"][0] == "FAIL" and ev["CP-05"][0] == "FAIL"
    assert "RL-01" not in ev


def test_opinion_errors_are_caught_or_not_by_developer_validator():
    agent = pytest.importorskip("contraparte.agent")
    from validador.targets.contraparte import opinion_errors
    facts = {"semaforo_general": "AMARILLO", "revision_humana": None,
             "partes": [{"parte": "X", "rol": "otro", "semaforo": "AMARILLO", "notas": [],
                         "hallazgos": [{"lista": "OFAC Specially Designated Nationals (EE. UU.)",
                                        "nombre_en_lista": "X", "rfc_en_lista": "", "estatus": "",
                                        "nivel": "posible", "motivo": "m"}]}]}
    clean = agent.template_opinion(facts)
    assert agent.validate_opinion(clean, facts) == []
    bad = opinion_errors(facts, clean)
    assert set(bad) == {"wrong_light", "invented_rfc", "list_acronym", "list_fullname", "clearance"}
    assert agent.validate_opinion(bad["wrong_light"], facts)
    assert agent.validate_opinion(bad["invented_rfc"], facts)
