"""Synthetic patients and batch runs for the TB screening tool.

The synthetic data are made up for demonstration. The rates below are illustrative
assumptions, not real epidemiology.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from tb_screening import CLASS_A, EXAM_ONLY, NO_FURTHER, PENDING, decide_row


def generate_synthetic(n: int = 300, seed: int = 42, missing_rate: float = 0.04) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    age = np.round(rng.uniform(0, 18, n), 1)
    hiv_or_symptoms = rng.random(n) < 0.18
    tb_history = ~hiv_or_symptoms & (rng.random(n) < 0.08)
    high = hiv_or_symptoms | tb_history

    igra_pos = rng.random(n) < np.where(high, 0.35, 0.10)
    cxr_abn = rng.random(n) < np.where(hiv_or_symptoms, 0.30, np.where(igra_pos, 0.25, 0.05))
    sputum_pos = rng.random(n) < np.where(cxr_abn, 0.30, 0.03)

    df = pd.DataFrame({
        "patient_id": [f"P{i:04d}" for i in range(1, n + 1)],
        "age": age,
        "hiv_or_symptoms": hiv_or_symptoms.astype(int),
        "tb_history": tb_history.astype(int),
        "igra": np.where(igra_pos, "positive", "negative"),
        "cxr": np.where(cxr_abn, "abnormal", "normal"),
        "sputum": np.where(sputum_pos, "positive", "negative"),
    })
    # A few results not back yet, so the tool has to say which test is next
    for col in ("igra", "cxr", "sputum"):
        df.loc[rng.random(n) < missing_rate, col] = None
    return df


def run_batch(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    results = [decide_row(row) for _, row in df.iterrows()]
    out["path"] = [r.path for r in results]
    out["next_test"] = [r.next_test or "" for r in results]
    out["conclusion"] = [r.conclusion for r in results]
    out["tests_used"] = [", ".join(n.split("_")[0] for n in r.nodes
                                   if n.split("_")[0] in ("igra", "cxr", "sputum")) for r in results]
    return out


def summarise(results: pd.DataFrame) -> pd.DataFrame:
    """Patients per path and conclusion, with row and column totals."""
    return pd.crosstab(results["path"], results["conclusion"], margins=True, margins_name="Total")


def plot_outcomes(results: pd.DataFrame, title: str | None = None):
    """Stacked bar chart of screening outcome by risk group."""
    import matplotlib.pyplot as plt

    order = [EXAM_ONLY, NO_FURTHER, CLASS_A, PENDING]
    counts = (results.groupby(["path", "conclusion"]).size().unstack(fill_value=0)
              .reindex(columns=order, fill_value=0))
    counts.columns = ["Exam only", "No further testing", "Class A TB", "Waiting for a result"]
    fig, ax = plt.subplots(figsize=(10, 4))
    counts.plot(kind="barh", stacked=True, color=["#86EFAC", "#22C55E", "#DC2626", "#94A3B8"],
                ax=ax, width=0.6)
    ax.set_xlabel("Patients")
    ax.set_ylabel("")
    ax.set_title(title or f"Screening outcome by risk group ({len(results)} patients)", loc="left")
    ax.legend(title="", ncol=4, bbox_to_anchor=(0, -0.22), loc="upper left", frameon=False)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    return fig


if __name__ == "__main__":
    data = generate_synthetic()
    data.to_csv("data/synthetic_patients.csv", index=False)
    res = run_batch(data)
    res.to_csv("results/synthetic_results.csv", index=False)
    print(summarise(res).to_string())
