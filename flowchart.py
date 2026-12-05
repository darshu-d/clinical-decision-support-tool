"""Redrawn TB screening flowchart (matplotlib), with optional path highlighting.

Design choices (fixing the problems found with the original diagram):
* diamonds for yes/no decisions, rectangles for actions, rounded boxes for start/end
* the three risk groups are shaded as separate branches
* shared steps (chest X-ray, sputum, outcomes) appear once instead of being repeated
* straight arrows, no crossing lines
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon

TEAL, GREY, INK = "#0F766E", "#94A3B8", "#1E293B"
FILL = {"start": "#E2E8F0", "decision": "#FFFFFF", "action": "#FFFFFF",
        "end_ok": "#DCFCE7", "end_tb": "#FEE2E2"}

# id: (x, y, kind, text)
NODES = {
    "start":     (7.0, 10.3, "start", "History and\nphysical exam"),
    "q_risk":    (7.0, 8.9, "decision", "HIV infection or\nTB symptoms?"),
    "q_age_hiv": (2.6, 7.3, "decision", "Younger\nthan 15?"),
    "q_hist":    (9.6, 7.3, "decision", "Personal history\nof TB?"),
    "igra_hiv":  (1.2, 5.8, "action", "IGRA\n(any result)"),
    "cxr_hiv":   (2.6, 4.3, "action", "Chest X-ray\n(any result)"),
    "igra_hist": (7.2, 5.8, "action", "IGRA\n(any result)"),
    "q_age_low": (11.6, 5.8, "decision", "Age?"),
    "exam_only": (13.75, 4.3, "end_ok", "No further testing:\nhistory & exam only"),
    "igra_low":  (11.6, 4.3, "decision", "IGRA\nresult?"),
    "cxr":       (8.6, 2.9, "decision", "Chest X-ray\nresult?"),
    "sputum":    (5.0, 1.6, "decision", "Sputum smears\n& cultures?"),
    "nft":       (11.6, 1.2, "end_ok", "No further testing"),
    "class_a":   (5.0, -0.2, "end_tb", "Class A TB\n→ drug susceptibility test\n→ directly observed therapy"),
}

EDGES = {
    ("start", "q_risk"): "",
    ("q_risk", "q_age_hiv"): "Yes",
    ("q_risk", "q_hist"): "No",
    ("q_age_hiv", "igra_hiv"): "Yes",
    ("q_age_hiv", "cxr_hiv"): "No",
    ("igra_hiv", "cxr_hiv"): "",
    ("cxr_hiv", "sputum"): "",
    ("q_hist", "igra_hist"): "Yes",
    ("q_hist", "q_age_low"): "No",
    ("igra_hist", "cxr"): "",
    ("q_age_low", "exam_only"): "< 2",
    ("q_age_low", "igra_low"): "2-14",
    ("q_age_low", "cxr"): "15+",
    ("igra_low", "nft"): "Negative",
    ("igra_low", "cxr"): "Positive",
    ("cxr", "nft"): "Normal",
    ("cxr", "sputum"): "Abnormal",
    ("sputum", "nft"): "Negative",
    ("sputum", "class_a"): "Positive",
}

GROUPS = [  # (x0, y0, width, height, label, colour)
    (0.25, 3.55, 3.75, 4.75, "HIV infection or TB symptoms", "#E0F2FE"),
    (6.15, 5.05, 2.1, 1.5, "History of TB only", "#FEF3C7"),
    (10.3, 3.55, 4.75, 3.35, "No risk factors", "#F1F5F9"),
    (3.6, -1.2, 9.6, 4.75, "Shared tests and outcomes", "#F8FAFC"),
]


def _patch(x, y, kind, color_face, color_edge, lw):
    if kind == "decision":
        w, h = 0.97, 0.58
        return Polygon([(x, y + h), (x + w, y), (x, y - h), (x - w, y)], closed=True,
                       facecolor=color_face, edgecolor=color_edge, linewidth=lw, zorder=3)
    w, h = {"start": (1.7, 0.75), "action": (1.6, 0.75), "end_ok": (2.05, 0.75),
            "end_tb": (2.9, 0.95)}[kind]
    style = "round,pad=0.02,rounding_size=0.25" if kind != "action" else "square,pad=0.02"
    return FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=style, facecolor=color_face,
                          edgecolor=color_edge, linewidth=lw, zorder=3)


def draw_flowchart(nodes_on_path=None, edges_on_path=None, title=None, ax=None):
    """Draw the flowchart. Pass a Result's .nodes and .edges to highlight its path."""
    on_n = set(nodes_on_path or [])
    on_e = set(edges_on_path or [])
    highlight = bool(on_n)
    if ax is None:
        fig, ax = plt.subplots(figsize=(13, 9.5))
    else:
        fig = ax.figure

    for x0, y0, w, h, label, col in GROUPS:
        ax.add_patch(FancyBboxPatch((x0, y0), w, h, boxstyle="round,pad=0,rounding_size=0.2",
                                    facecolor=col, edgecolor="none", zorder=0))
        right = label == "No risk factors"
        ax.text(x0 + w - 0.15 if right else x0 + 0.15, y0 + h - 0.15, label,
                ha="right" if right else "left", va="top", fontsize=9,
                color="#475569", style="italic", zorder=1)

    patches = {}
    for nid, (x, y, kind, text) in NODES.items():
        active = nid in on_n
        face = TEAL if active else FILL[kind]
        edge = TEAL if active else (GREY if highlight else INK)
        p = _patch(x, y, kind, face, edge, 2.2 if active else 1.2)
        ax.add_patch(p)
        patches[nid] = p
        ax.text(x, y, text, ha="center", va="center", fontsize=8.3, zorder=4,
                color="white" if active else (GREY if highlight and kind in ("decision", "action") else INK),
                fontweight="bold" if active else "normal")

    for (a, b), label in EDGES.items():
        active = (a, b) in on_e
        col = TEAL if active else (("#CBD5E1" if highlight else "#475569"))
        arrow = FancyArrowPatch(posA=NODES[a][:2], posB=NODES[b][:2], patchA=patches[a],
                                patchB=patches[b], arrowstyle="-|>", mutation_scale=13,
                                color=col, linewidth=2.6 if active else 1.2, zorder=2,
                                shrinkA=1, shrinkB=1)
        ax.add_patch(arrow)
        if label:
            (xa, ya), (xb, yb) = NODES[a][:2], NODES[b][:2]
            ax.text((xa + xb) / 2, (ya + yb) / 2, label, fontsize=8, ha="center", va="center",
                    color=TEAL if active else "#334155", fontweight="bold" if active else "normal",
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"), zorder=5)

    ax.set_xlim(0, 15.2)
    ax.set_ylim(-1.4, 11.0)
    ax.set_aspect("equal")
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=12, color=INK, loc="left")
    fig.tight_layout()
    return fig


if __name__ == "__main__":
    import sys
    from tb_screening import decide

    out = sys.argv[1] if len(sys.argv) > 1 else "docs/flowchart.png"
    draw_flowchart(title="TB screening flowchart (redrawn)").savefig(out, dpi=150)
    r = decide(9, False, False, igra="positive", cxr="abnormal", sputum="positive")
    draw_flowchart(r.nodes, r.edges, title="Example: 9-year-old, no risk factors, IGRA+, abnormal X-ray, "
                   "sputum+").savefig(out.replace(".png", "_example.png"), dpi=150)
    print("saved", out)
