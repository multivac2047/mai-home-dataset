"""Build the published MAI-Home Dataset files from the scored source table.

Inputs (not published, kept by the project):
  scores CSV   : five raters x two dimensions per suggestion (human raters already anonymised)
  text JSON    : the draft export, used for the suggestion text
  judge notes  : the notes the AI judges wrote when a score fell below 4
  workbook     : the analysis workbook, for the topic group of each row

Outputs (published in data/):
  MAI-Home_Dataset.json, MAI-Home_Dataset.csv, MAI-Home_AI-Judge-Notes.csv

Removal rule (EEDAL 2026 paper; thesis section 5.4): a suggestion is removed when the mean
of the two human evaluators is 3 or lower on feasibility or on usefulness.

Usage: python build_dataset.py SCORES_CSV V1_JSON NOTES_CSV WORKBOOK_XLSX OUT_DIR
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook

RATERS = {  # source column suffix -> published key
    "Claude Sonnet 4.5": "claude_sonnet_4_5",
    "Gemini 2.5 Pro": "gemini_2_5_pro",
    "Grok 4": "grok_4",
    "Evaluator 1": "evaluator_1",
    "Evaluator 2": "evaluator_2",
}
AI = ["claude_sonnet_4_5", "gemini_2_5_pro", "grok_4"]
HUMAN = ["evaluator_1", "evaluator_2"]


MOJIBAKE = [  # UTF-8 text that had been decoded as Windows-1252 in the draft export
    ("â€_x009d_", "”"),   # right double quote, with an Excel escape for byte 0x9d
    ("â€\u009d", "”"),
    ("â€™", "’"),    # right single quote / apostrophe
    ("â€˜", "‘"),    # left single quote
    ("â€œ", "“"),    # left double quote
    ("â€”", "—"),    # em dash
    ("â€“", "–"),    # en dash
    ("Â°", "°"),          # degree sign
    ("Ã©", "é"),          # e acute
]


def fix_text(s: str) -> str:
    """Repair the mis-encoded characters carried over from the draft export."""
    for bad, good in MOJIBAKE:
        s = s.replace(bad, good)
    return s.replace("_x009d_", "").strip()


def main(scores_csv, v1_json, notes_csv, workbook, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    s = pd.read_csv(scores_csv)
    v1 = pd.DataFrame(json.load(open(v1_json, encoding="utf-8"))["records"])
    assert len(s) == len(v1) == 5770
    assert (s["loc"].values == v1["situation"].values).all()
    assert (s["scen"].values == v1["scenario"].values).all()
    assert (s["sub"].values == v1["sub_scenario"].values).all()

    wb = load_workbook(workbook, read_only=True, data_only=True)
    ws = wb["Data"]
    hdr = [c.value for c in next(ws.iter_rows(min_row=1, max_row=1))]
    gi = hdr.index("Group")
    group = [r[gi] for r in ws.iter_rows(min_row=2, values_only=True)][:5770]

    d = pd.DataFrame({
        "id": np.arange(1, 5771),
        "group": group,
        "situation": s["loc"],
        "scenario": s["scen"],
        "sub_scenario": s["sub"],
        "suggestion": [fix_text(t) for t in v1["suggestion"]],
    })
    for src, key in RATERS.items():
        for dim, name in (("F", "feasibility"), ("U", "usefulness")):
            d[f"{name}_{key}"] = s[f"{dim}_{src}"].astype("Int64")
    for name in ("feasibility", "usefulness"):
        d[f"{name}_ai_average"] = d[[f"{name}_{k}" for k in AI]].astype(float).mean(axis=1, skipna=False).round(3)
        d[f"{name}_human_average"] = d[[f"{name}_{k}" for k in HUMAN]].astype(float).mean(axis=1).round(3)
        d[f"{name}_all_average"] = d[[f"{name}_{k}" for k in AI + HUMAN]].astype(float).mean(axis=1, skipna=False).round(3)
    d["combined_ai_average"] = ((d.feasibility_ai_average + d.usefulness_ai_average) / 2).round(3)
    d["combined_human_average"] = ((d.feasibility_human_average + d.usefulness_human_average) / 2).round(3)
    d["combined_all_average"] = ((d.feasibility_all_average + d.usefulness_all_average) / 2).round(3)
    d["complete_five_raters"] = d[[f"{n}_{k}" for n in ("feasibility", "usefulness") for k in AI + HUMAN]].notna().all(axis=1)
    removed_f = d.feasibility_human_average <= 3
    removed_u = d.usefulness_human_average <= 3
    d["retained"] = ~(removed_f | removed_u)
    d["removal_reason"] = np.select(
        [removed_f & removed_u, removed_f, removed_u],
        ["feasibility and usefulness", "feasibility", "usefulness"], default="")

    print("retained", int(d.retained.sum()), "removed", int((~d.retained).sum()),
          "| on F", int(removed_f.sum()), "on U", int(removed_u.sum()), "both", int((removed_f & removed_u).sum()),
          "| complete", int(d.complete_five_raters.sum()))

    d.to_csv(out / "MAI-Home_Dataset.csv", index=False, encoding="utf-8-sig")

    def rec(r):
        sc = {}
        for name in ("feasibility", "usefulness"):
            sc[name] = {k: (None if pd.isna(r[f"{name}_{k}"]) else int(r[f"{name}_{k}"])) for k in AI + HUMAN}
            for a in ("ai_average", "human_average", "all_average"):
                v = r[f"{name}_{a}"]
                sc[name][a] = None if pd.isna(v) else float(v)
        sc["combined"] = {a: (None if pd.isna(r[f"combined_{a}"]) else float(r[f"combined_{a}"]))
                          for a in ("ai_average", "human_average", "all_average")}
        return {
            "id": int(r.id), "group": r.group, "situation": r.situation, "scenario": r.scenario,
            "sub_scenario": r.sub_scenario, "suggestion": r.suggestion, "scores": sc,
            "complete_five_raters": bool(r.complete_five_raters), "retained": bool(r.retained),
            "removal_reason": r.removal_reason or None,
        }

    meta = {
        "dataset": "MAI-Home Dataset",
        "version": "1.0.0",
        "total_records": int(len(d)),
        "retained_records": int(d.retained.sum()),
        "removed_records": int((~d.retained).sum()),
        "scale": "1 (lowest) to 10 (highest)",
        "raters": {
            "claude_sonnet_4_5": "AI judge, Anthropic Claude Sonnet 4.5, temperature 0",
            "gemini_2_5_pro": "AI judge, Google Gemini 2.5 Pro, temperature 0",
            "grok_4": "AI judge, xAI Grok 4, temperature 0",
            "evaluator_1": "Human domain expert, MSc Post-Disaster Reconstruction and Management, MSc Building Physics and Services, background in interior architecture",
            "evaluator_2": "Human domain expert, BSc Architecture, MSc student Architectural, Urban Design and Engineering (Urbanism track)",
        },
        "generator": "OpenAI GPT-4o mini (gpt-4o-mini), temperature 0.9, top-p 0.95, max 70 output tokens",
        "removal_rule": "removed when the mean of the two human evaluators is 3 or lower on feasibility or usefulness",
        "license": "MIT",
        "source": "https://github.com/multivac2047/mai-home-dataset",
    }
    with open(out / "MAI-Home_Dataset.json", "w", encoding="utf-8") as f:
        json.dump({**meta, "records": [rec(r) for _, r in d.iterrows()]}, f, ensure_ascii=False, indent=1)

    n = pd.read_csv(notes_csv)
    cols = {"Claude Sonnet 4.5 Notes": "note_claude_sonnet_4_5", "Gemini 2.5 Pro Notes": "note_gemini_2_5_pro",
            "Grok 4 Notes": "note_grok_4"}
    notes = pd.DataFrame({"id": d.id})
    for c, k in cols.items():
        notes[k] = n[c].map(lambda x: fix_text(x) if isinstance(x, str) else x)
    notes = notes[notes[list(cols.values())].notna().any(axis=1)]
    notes.to_csv(out / "MAI-Home_AI-Judge-Notes.csv", index=False, encoding="utf-8-sig")
    print("judge notes rows", len(notes), {k: int(notes[k].notna().sum()) for k in cols.values()})


if __name__ == "__main__":
    main(*sys.argv[1:6])
