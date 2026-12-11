"""Create a small SYNTHETIC demo dataset in demo_data/ to check that the kit runs.

The numbers it produces are NOT meaningful research results. It only shows the expected
input files and that every filter runs end to end.

    python make_demo_data.py
    python evaluate.py --data demo_data
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(7)
OUT = Path(__file__).parent / "demo_data"
OUT.mkdir(exist_ok=True)

COMPANIES = ["Acme Corp", "Borealis Energy", "Cedar Foods", "Delta Logistics", "Evergreen Retail", "Fjord Mining"]

# question -> (answer templates = relevant, related templates = partially relevant)
QA = {
    "Does the company report Scope 3 greenhouse gas emissions?": (
        ["{c} reports Scope 3 emissions from purchased goods and business travel, totaling {n} tCO2e.",
         "Our Scope 3 inventory covers {n} percent of value-chain emissions, including upstream transport."],
        ["{c} aims to reduce its carbon footprint across operations.",
         "Climate change is a material topic for {c} and its stakeholders."]),
    "Does the company have targets to reduce water consumption?": (
        ["{c} set a target to cut water withdrawal by {n} percent in water-stressed basins by 2030.",
         "We reduced freshwater consumption per unit of output by {n} percent and plan further reductions."],
        ["Water is an important natural resource for the communities where {c} operates.",
         "{c} monitors local environmental conditions near its sites."]),
    "Does the company have a strategy on waste management?": (
        ["{c} follows a zero-waste-to-landfill strategy and recycled {n} percent of operational waste.",
         "Our circularity program redesigns packaging so that {n} percent is reusable or compostable."],
        ["{c} works to use materials efficiently.", "Environmental stewardship guides how {c} runs its facilities."]),
    "Does the board oversee climate-related risks?": (
        ["The {c} board sustainability committee reviews climate-related risks {n} times per year.",
         "Board oversight of climate risk is assigned to the audit committee, which reports to directors."],
        ["{c} has a strong governance framework.", "Senior leadership at {c} is accountable for strategy."]),
    "Does the company provide climate training for employees?": (
        ["{c} delivered climate and sustainability training to {n} percent of employees this year.",
         "Our workforce completed green-skills courses on energy efficiency and emissions accounting."],
        ["{c} invests in the development of its people.", "Employees at {c} receive regular performance reviews."]),
}
FILLER = ["{c} reported revenue growth in its core markets.", "This section describes the reporting boundary for {c}.",
          "{c} operates facilities in {n} countries.", "Forward-looking statements involve risks and uncertainties.",
          "{c} values diversity and inclusion in hiring.", "Customer satisfaction at {c} improved this year.",
          "{c} maintains information security controls.", "The financial statements were audited independently."]

chunks, qrels, queries = [], [], []
cid = 0
for di, comp in enumerate(COMPANIES):
    doc = f"doc_{di:02d}"
    labels = []
    for qi, (q, (ans, rel)) in enumerate(QA.items()):
        for t in rng.choice(ans, size=rng.integers(1, 3), replace=True):
            labels.append((t.format(c=comp, n=int(rng.integers(5, 90))), qi, 3))
        for t in rng.choice(rel, size=2, replace=True):
            labels.append((t.format(c=comp, n=int(rng.integers(5, 90))), qi, 1))
    for t in rng.choice(FILLER, size=12, replace=True):
        labels.append((t.format(c=comp, n=int(rng.integers(5, 90))), -1, 0))
    rng.shuffle(labels)
    ids = []
    for text, qi, r in labels:
        chunks.append({"chunk_id": f"c_{cid:05d}", "doc_id": doc, "text": text})
        ids.append((f"c_{cid:05d}", qi, r))
        cid += 1
    for qi, q in enumerate(QA):
        qid = f"q_{di:02d}_{qi}"
        queries.append({"query_id": qid, "question": q, "doc_id": doc, "set": "core"})
        for c, cqi, r in ids:
            qrels.append({"query_id": qid, "chunk_id": c, "relevance": r if cqi == qi else 0})

pd.DataFrame(chunks).to_csv(OUT / "chunks.csv", index=False)
pd.DataFrame(queries).to_csv(OUT / "queries.csv", index=False)
pd.DataFrame(qrels).to_csv(OUT / "qrels.csv", index=False)
topics = {
    "parents": [
        {"id": "E", "name": "Environmental", "description": "Environmental topics: emissions, water, waste and ecological impacts."},
        {"id": "S", "name": "Social", "description": "Social topics: employees, training, health and communities."},
        {"id": "G", "name": "Governance", "description": "Governance topics: board oversight, risk management and accountability."}],
    "leaves": [
        {"id": "e_emissions", "parent": "E", "name": "GHG emissions", "description": "Greenhouse gas inventories and reduction targets across Scope 1, 2 and 3."},
        {"id": "e_water", "parent": "E", "name": "Water", "description": "Water consumption, withdrawal, scarcity and water-stressed regions."},
        {"id": "e_waste", "parent": "E", "name": "Waste", "description": "Waste generation, recycling, landfill diversion and circular packaging."},
        {"id": "s_workforce", "parent": "S", "name": "Workforce", "description": "Employees, training, skills development and labor practices."},
        {"id": "g_board", "parent": "G", "name": "Board oversight", "description": "Board and committee oversight of climate and sustainability risks."}],
}
(OUT / "topics.json").write_text(json.dumps(topics, indent=1))
print(f"Wrote {len(chunks)} chunks, {len(queries)} queries, {len(qrels)} qrels to {OUT}")
