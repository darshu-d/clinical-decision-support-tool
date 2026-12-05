import pandas as pd
import pytest

from batch import generate_synthetic, run_batch, summarise
from flowchart import EDGES, NODES
from tb_screening import (CLASS_A, EXAM_ONLY, NO_FURTHER, PATH_HISTORY, PATH_HIV, PATH_LOW,
                          PENDING, decide, decide_row)


# ---- No risk factors ------------------------------------------------------------
@pytest.mark.parametrize("age", [0, 1, 1.9])
def test_under_two_exam_only(age):
    r = decide(age, False, False)
    assert (r.path, r.conclusion, r.next_test) == (PATH_LOW, EXAM_ONLY, None)


@pytest.mark.parametrize("igra,cxr,sputum,expected", [
    ("negative", None, None, NO_FURTHER),
    ("positive", "normal", None, NO_FURTHER),
    ("positive", "abnormal", "negative", NO_FURTHER),
    ("positive", "abnormal", "positive", CLASS_A),
])
def test_age_2_to_14(igra, cxr, sputum, expected):
    for age in (2, 8, 14, 14.9):
        r = decide(age, False, False, igra, cxr, sputum)
        assert r.path == PATH_LOW and r.conclusion == expected


def test_age_2_to_14_igra_negative_skips_xray():
    r = decide(10, False, False, igra="negative", cxr="abnormal", sputum="positive")
    assert r.conclusion == NO_FURTHER
    assert "cxr" not in r.nodes and "sputum" not in r.nodes


@pytest.mark.parametrize("cxr,sputum,expected", [
    ("normal", None, NO_FURTHER),
    ("abnormal", "negative", NO_FURTHER),
    ("abnormal", "positive", CLASS_A),
])
def test_age_15_plus_starts_with_xray(cxr, sputum, expected):
    r = decide(16, False, False, igra=None, cxr=cxr, sputum=sputum)
    assert r.conclusion == expected
    assert "igra_low" not in r.nodes


# ---- Personal history of TB -----------------------------------------------------
@pytest.mark.parametrize("igra", ["positive", "negative"])
@pytest.mark.parametrize("cxr,sputum,expected", [
    ("normal", None, NO_FURTHER),
    ("abnormal", "negative", NO_FURTHER),
    ("abnormal", "positive", CLASS_A),
])
def test_history_path_igra_any_result(igra, cxr, sputum, expected):
    r = decide(6, False, True, igra, cxr, sputum)
    assert r.path == PATH_HISTORY and r.conclusion == expected


# ---- HIV or TB symptoms ---------------------------------------------------------
@pytest.mark.parametrize("igra", ["positive", "negative"])
@pytest.mark.parametrize("cxr", ["normal", "abnormal"])
@pytest.mark.parametrize("sputum,expected", [("negative", NO_FURTHER), ("positive", CLASS_A)])
def test_hiv_under_15_always_reaches_sputum(igra, cxr, sputum, expected):
    r = decide(7, True, False, igra, cxr, sputum)
    assert r.path == PATH_HIV and r.conclusion == expected
    assert r.nodes[-2] == "sputum"


@pytest.mark.parametrize("cxr", ["normal", "abnormal"])
def test_hiv_15_plus_skips_igra(cxr):
    r = decide(17, True, False, None, cxr, "positive")
    assert r.conclusion == CLASS_A and "igra_hiv" not in r.nodes


def test_hiv_takes_priority_over_history():
    assert decide(10, True, True, "negative", "normal", "negative").path == PATH_HIV


# ---- Missing results: the tool asks for the next test -----------------------
@pytest.mark.parametrize("args,next_test", [
    ((5, False, False), "igra"),
    ((5, False, False, "positive"), "cxr"),
    ((5, False, False, "positive", "abnormal"), "sputum"),
    ((20, False, False), "cxr"),
    ((5, False, True), "igra"),
    ((5, True, False), "igra"),
    ((20, True, False), "cxr"),
    ((20, True, False, None, "normal"), "sputum"),
])
def test_pending_asks_for_next_test(args, next_test):
    r = decide(*args)
    assert r.conclusion == PENDING and r.next_test == next_test and not r.finished


# ---- Input checks ---------------------------------------------------------------
@pytest.mark.parametrize("bad", [dict(age=-1), dict(age=200), dict(age="ten"),
                                 dict(igra="maybe"), dict(cxr="positive"), dict(sputum="abnormal")])
def test_invalid_input_rejected(bad):
    args = dict(age=5, hiv_or_symptoms=False, tb_history=False)
    args.update(bad)
    with pytest.raises(ValueError):
        decide(**args)


def test_results_are_case_and_space_insensitive():
    assert decide(9, False, False, " Positive ", "ABNORMAL", "positive").conclusion == CLASS_A


# ---- Flowchart and batch --------------------------------------------------------
def test_every_path_uses_real_flowchart_nodes_and_edges():
    df = generate_synthetic(500, seed=1, missing_rate=0)
    for _, row in df.iterrows():
        r = decide_row(row)
        assert set(r.nodes) <= set(NODES)
        assert set(r.edges) <= set(EDGES)


def test_every_end_node_is_reachable():
    ends = {decide_row(row).nodes[-1] for _, row in generate_synthetic(500, seed=2, missing_rate=0).iterrows()}
    assert ends == {"exam_only", "nft", "class_a"}


def test_batch_and_summary():
    df = generate_synthetic(200, seed=3)
    res = run_batch(df)
    assert len(res) == 200 and res["conclusion"].isin([EXAM_ONLY, NO_FURTHER, CLASS_A, PENDING]).all()
    s = summarise(res)
    assert s.loc["Total", "Total"] == 200


def test_saved_results_match_current_logic():
    """data/ and results/ in the repo must agree with the code."""
    saved = pd.read_csv("results/synthetic_results.csv")
    fresh = run_batch(pd.read_csv("data/synthetic_patients.csv"))
    assert (saved["conclusion"] == fresh["conclusion"]).all()
