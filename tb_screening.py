"""TB screening decision logic for children and adolescents.

Implements the screening flowchart as one pure function, `decide()`, so the same
logic drives the command-line tool, the notebook, the Streamlit app and the tests.

Paths (after history and physical examination):

* HIV infection or TB signs/symptoms
    - under 15: IGRA (any result) -> chest X-ray (any result) -> sputum
    - 15 or older: chest X-ray (any result) -> sputum
* Personal history of TB only
    - IGRA (any result) -> chest X-ray: normal -> stop, abnormal -> sputum
* None of these
    - under 2: no further testing, history and physical exam only
    - 2 to 14: IGRA: negative -> stop, positive -> chest X-ray -> (as above)
    - 15 or older: chest X-ray: normal -> stop, abnormal -> sputum
* Sputum smears and cultures: negative -> no further testing,
  positive -> Class A TB -> drug susceptibility test -> directly observed therapy

For teaching only. Not clinical advice.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field

IGRA_VALUES = ("positive", "negative")
CXR_VALUES = ("normal", "abnormal")
SPUTUM_VALUES = ("positive", "negative")

PATH_HIV = "HIV or TB symptoms"
PATH_HISTORY = "Personal history of TB"
PATH_LOW = "No risk factors"

EXAM_ONLY = "No further testing: history and physical exam only"
NO_FURTHER = "No further testing"
CLASS_A = "Class A TB: drug susceptibility test, then directly observed therapy"
PENDING = "Pending"

TEST_NAMES = {"igra": "IGRA blood test", "cxr": "Chest X-ray",
              "sputum": "Sputum smears and cultures"}


@dataclass
class Result:
    path: str
    conclusion: str
    next_test: str | None = None              # "igra", "cxr" or "sputum" when a result is needed
    nodes: list[str] = field(default_factory=list)   # flowchart nodes visited, in order
    edges: list[tuple[str, str]] = field(default_factory=list)
    steps: list[str] = field(default_factory=list)   # plain-language trace

    @property
    def finished(self) -> bool:
        return self.next_test is None


def _clean(value, allowed, name):
    if value is None or value == "" or (isinstance(value, float) and value != value):
        return None
    v = str(value).strip().lower()
    if v not in allowed:
        raise ValueError(f"{name} must be one of {allowed} or empty, got {value!r}")
    return v


def decide(age, hiv_or_symptoms, tb_history, igra=None, cxr=None, sputum=None) -> Result:
    """Return the screening path, the next test needed (if any) and the conclusion.

    age: years (number, 0-120). hiv_or_symptoms / tb_history: bool.
    igra: "positive"/"negative", cxr: "normal"/"abnormal", sputum: "positive"/"negative",
    or None if the test has not been done yet.
    """
    try:
        age = float(age)
    except (TypeError, ValueError):
        raise ValueError(f"age must be a number, got {age!r}") from None
    if not 0 <= age <= 120:
        raise ValueError(f"age must be between 0 and 120, got {age}")
    igra = _clean(igra, IGRA_VALUES, "igra")
    cxr = _clean(cxr, CXR_VALUES, "cxr")
    sputum = _clean(sputum, SPUTUM_VALUES, "sputum")

    r = Result(path="", conclusion=PENDING)

    def go(node, step=None):
        if r.nodes:
            r.edges.append((r.nodes[-1], node))
        r.nodes.append(node)
        if step:
            r.steps.append(step)

    def need(test):
        r.next_test = test
        r.conclusion = PENDING
        r.steps.append(f"Next step: {TEST_NAMES[test]}")
        return r

    def finish(node, conclusion):
        go(node)
        r.conclusion = conclusion
        r.steps.append(f"Conclusion: {conclusion}")
        return r

    def sputum_step():
        go("sputum")
        if sputum is None:
            return need("sputum")
        r.steps.append(f"Sputum smears and cultures: {sputum}")
        return finish("class_a", CLASS_A) if sputum == "positive" else finish("nft", NO_FURTHER)

    def cxr_then_sputum_if_abnormal():
        go("cxr")
        if cxr is None:
            return need("cxr")
        r.steps.append(f"Chest X-ray: {cxr}")
        return finish("nft", NO_FURTHER) if cxr == "normal" else sputum_step()

    go("start", step="History and physical exam completed")
    go("q_risk")

    if hiv_or_symptoms:
        r.path = PATH_HIV
        r.steps.append("HIV infection or TB signs/symptoms: yes")
        go("q_age_hiv")
        if age < 15:
            r.steps.append(f"Age {age:g}: younger than 15")
            go("igra_hiv")
            if igra is None:
                return need("igra")
            r.steps.append(f"IGRA: {igra} (chest X-ray is done whatever the result)")
        else:
            r.steps.append(f"Age {age:g}: 15 or older")
        go("cxr_hiv")
        if cxr is None:
            return need("cxr")
        r.steps.append(f"Chest X-ray: {cxr} (sputum is done whatever the result)")
        return sputum_step()

    r.steps.append("HIV infection or TB signs/symptoms: no")
    go("q_hist")
    if tb_history:
        r.path = PATH_HISTORY
        r.steps.append("Personal history of TB: yes")
        go("igra_hist")
        if igra is None:
            return need("igra")
        r.steps.append(f"IGRA: {igra} (chest X-ray is done whatever the result)")
        return cxr_then_sputum_if_abnormal()

    r.path = PATH_LOW
    r.steps.append("Personal history of TB: no")
    go("q_age_low")
    if age < 2:
        r.steps.append(f"Age {age:g}: younger than 2")
        return finish("exam_only", EXAM_ONLY)
    if age < 15:
        r.steps.append(f"Age {age:g}: 2 to 14")
        go("igra_low")
        if igra is None:
            return need("igra")
        r.steps.append(f"IGRA: {igra}")
        if igra == "negative":
            return finish("nft", NO_FURTHER)
        return cxr_then_sputum_if_abnormal()
    r.steps.append(f"Age {age:g}: 15 or older")
    return cxr_then_sputum_if_abnormal()


def decide_row(row) -> Result:
    """Run decide() on a mapping such as a pandas row (CSV columns as in data/)."""
    def flag(v):
        return str(v).strip().lower() in ("1", "true", "yes", "y")
    return decide(row["age"], flag(row["hiv_or_symptoms"]), flag(row["tb_history"]),
                  row.get("igra"), row.get("cxr"), row.get("sputum"))


# ---- Interactive command-line version -------------------------------------
def _ask(question, options):
    opts = "/".join(options)
    while True:
        answer = input(f"{question} ({opts}): ").strip().lower()
        if answer in options:
            return answer
        print(f"Please type one of: {opts}")


def _ask_age():
    while True:
        try:
            age = float(input("Age in years: ").strip())
            if 0 <= age <= 120:
                return age
        except ValueError:
            pass
        print("Please enter a number between 0 and 120.")


def run_cli():
    print("TB Screening Decision Tool (teaching use only)")
    print("=" * 46)
    age = _ask_age()
    hiv = _ask("Known HIV infection and/or signs or symptoms of TB?", ("yes", "no")) == "yes"
    hist = False if hiv else _ask("Personal history of TB?", ("yes", "no")) == "yes"
    answers = {}
    allowed = {"igra": IGRA_VALUES, "cxr": CXR_VALUES, "sputum": SPUTUM_VALUES}
    while True:
        r = decide(age, hiv, hist, **answers)
        if r.finished:
            break
        print(f"-> {TEST_NAMES[r.next_test]} needed.")
        answers[r.next_test] = _ask(f"{TEST_NAMES[r.next_test]} result", allowed[r.next_test])
    print()
    print(f"Path: {r.path}")
    for s in r.steps:
        print(f"  - {s}")


def main(argv=None):
    p = argparse.ArgumentParser(description="TB screening decision tool (teaching use only)")
    p.add_argument("--batch", metavar="CSV", help="run every patient in a CSV and print a summary")
    p.add_argument("--out", metavar="CSV", help="with --batch, save results to this CSV")
    args = p.parse_args(argv)
    if not args.batch:
        run_cli()
        return
    import pandas as pd
    from batch import run_batch, summarise
    res = run_batch(pd.read_csv(args.batch))
    print(summarise(res).to_string())
    if args.out:
        res.to_csv(args.out, index=False)
        print(f"\nSaved {len(res)} rows to {args.out}")


if __name__ == "__main__":
    main()
