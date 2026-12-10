#!/usr/bin/env python3
"""Rates from the hand audit of the judge: reads the verdicts (extension/data/contextcrbench/judge_verdicts_*.txt,
one `atom|c,w,u|reason` line per reference-finding pair read) and the units (judge_audit_sample.jsonl,
judge_units_<dataset>.jsonl), and writes extension/contextcrbench/results/judge_audit.jsonl (one row per audited unit)
and judge_audit_summary.json.

Unit verdicts. A unit the judge called covered is "right" when at least one of its matched findings truly raises the
reference's concern (c), "wrong" when every matched finding was read as a different concern (w), and "unclear"
otherwise. A unit the judge called not covered is a "miss" when at least one read finding truly raises the concern,
"unclear" when one is borderline, and "right" otherwise. For not-covered units only the closest findings were read
(top 2 on the pilot, top 1 on AACR; the pilot is also given with top 1 for a like-for-like comparison), so the miss
rate is a lower bound.
"""
from __future__ import annotations

import collections
import glob
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import DATA, RESULTS  # noqa: E402

LEVELS = ["H01_min", "H02_function", "H03_file", "H04_callees1"]


def wilson(k: int, n: int, z: float = 1.96) -> list[float]:
    if n == 0:
        return [float("nan"), float("nan")]
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round(100 * (c - h) / d, 1), round(100 * (c + h) / d, 1)]


def rate(k: int, n: int) -> dict:
    return {"k": k, "n": n, "pct": round(100 * k / n, 1) if n else None, "ci95": wilson(k, n)}


def main() -> int:
    verdicts = {}
    for path in sorted(glob.glob(str(DATA / "judge_verdicts_*.txt"))):
        for line in open(path, encoding="utf-8"):
            if line.strip():
                atom, v, reason = line.rstrip("\n").split("|", 2)
                verdicts[atom] = (v, reason)
    atoms = [json.loads(l) for l in open(DATA / "judge_atoms.jsonl", encoding="utf-8")]
    by_unit = collections.defaultdict(list)
    for a in atoms:
        for u in a["units"]:
            by_unit[u].append(a)
    units = [json.loads(l) for l in open(DATA / "judge_audit_sample.jsonl", encoding="utf-8")]

    rows = []
    for u in units:
        read = sorted(by_unit[u["unit"]], key=lambda a: -a["closeness"])
        if not u["judge_covered"]:
            read_top1, read_top2 = read[:1], read[:2]
        judged = [a for a in read if a["atom"] in verdicts]
        def unit_verdict(chosen):
            vs = [verdicts[a["atom"]][0] for a in chosen if a["atom"] in verdicts]
            if u["judge_covered"]:
                return "right" if "c" in vs else ("wrong" if vs and all(v == "w" for v in vs) else "unclear")
            return "miss" if "w" in vs else ("unclear" if "u" in vs else "right")
        row = {"unit": u["unit"], "dataset": u["dataset"], "pr": u["pr"], "ref": u["ref"], "human": u["human"],
               "levels": u["levels"], "judge_said": "covered" if u["judge_covered"] else "not covered",
               "reference": u["ref_note"][:400],
               "read": [{"atom": a["atom"], "finding": a["finding"][:300], "verdict": verdicts[a["atom"]][0],
                         "reason": verdicts[a["atom"]][1]} for a in judged]}
        if u["judge_covered"]:
            row["verdict"] = unit_verdict(judged)
        else:
            row["verdict_top1"] = unit_verdict(read_top1)
            row["verdict_top2"] = unit_verdict(read_top2)
            row["verdict"] = row["verdict_top2"] if u["dataset"] == "ccrb_pilot" else row["verdict_top1"]
        rows.append(row)
    RESULTS.mkdir(parents=True, exist_ok=True)
    with open(RESULTS / "judge_audit.jsonl", "w", encoding="utf-8") as handle:
        for r in rows:
            handle.write(json.dumps(r, ensure_ascii=False) + "\n")

    summary = {}
    for ds in ("ccrb_pilot", "aacr"):
        rs = [r for r in rows if r["dataset"] == ds]
        cov = [r for r in rs if r["judge_said"] == "covered"]
        unc = [r for r in rs if r["judge_said"] == "not covered"]
        c = collections.Counter(r["verdict"] for r in cov)
        s = {"covered_units": len(cov), "covered_verdicts": dict(c),
             "precision_excluding_unclear": rate(c["right"], c["right"] + c["wrong"]),
             "precision_unclear_as_wrong": rate(c["right"], len(cov)),
             "precision_unclear_as_right": rate(c["right"] + c["unclear"], len(cov))}
        for key in ("verdict_top1", "verdict_top2"):
            if ds == "aacr" and key == "verdict_top2":
                continue
            m = collections.Counter(r[key] for r in unc)
            s[f"not_covered_{key[8:]}"] = {"units": len(unc), "verdicts": dict(m),
                                           "miss_rate_unclear_as_right": rate(m["miss"], len(unc)),
                                           "miss_rate_unclear_as_miss": rate(m["miss"] + m["unclear"], len(unc))}
        # by author (AACR) and by level group
        for name, keep in (("human", lambda r: r["human"]), ("ai", lambda r: not r["human"]),
                           ("no_context_level", lambda r: "H01_min" in r["levels"]),
                           ("wider_levels", lambda r: any(l != "H01_min" for l in r["levels"]))):
            cv = collections.Counter(r["verdict"] for r in cov if keep(r))
            uv = collections.Counter(r["verdict"] for r in unc if keep(r))
            s[f"by_{name}"] = {"covered": dict(cv), "precision_excluding_unclear": rate(cv["right"], cv["right"] + cv["wrong"]),
                               "not_covered": dict(uv), "miss_rate_unclear_as_right": rate(uv["miss"], sum(uv.values()))}
        summary[ds] = s

    # effect on the pilot's recall and context gain: every unit is in the audit, so recount per level
    pilot_units = [json.loads(l) for l in open(DATA / "judge_units_ccrb_pilot.jsonl", encoding="utf-8")]
    verdict_of = {r["unit"]: r for r in rows if r["dataset"] == "ccrb_pilot"}
    n_refs = len({(u["pr"], u["ref"]) for u in pilot_units})
    def recall(policy):
        out = {}
        for lv in LEVELS:
            k = 0
            for u in pilot_units:
                if lv not in u["levels"]:
                    continue
                r = verdict_of.get(u["unit"])
                if u["judge_covered"]:
                    v = r["verdict"] if r else "right"
                    k += v == "right" or (v == "unclear" and policy["unclear_covered"])
                else:
                    v = r["verdict"] if r else "right"
                    k += v == "miss" or (v == "unclear" and policy["unclear_miss"])
            out[lv] = round(100 * k / n_refs, 1)
        out["wider_minus_none"] = round(sum(out[lv] for lv in LEVELS[1:]) / 3 - out["H01_min"], 1)
        return out
    def judge_recall():
        out = {lv: round(100 * sum(u["judge_covered"] for u in pilot_units if lv in u["levels"]) / n_refs, 1) for lv in LEVELS}
        out["wider_minus_none"] = round(sum(out[lv] for lv in LEVELS[1:]) / 3 - out["H01_min"], 1)
        return out
    summary["ccrb_pilot_recall"] = {"references": n_refs, "judge": judge_recall(),
                                    "audit_unclear_as_right": recall({"unclear_covered": True, "unclear_miss": False}),
                                    "audit_unclear_as_wrong": recall({"unclear_covered": False, "unclear_miss": True}),
                                    "audit_strict": recall({"unclear_covered": False, "unclear_miss": False})}

    # AACR: whole-run recall per level and what the sampled error rates imply (not a recount)
    aacr_units = [json.loads(l) for l in open(DATA / "judge_units_aacr.jsonl", encoding="utf-8")]
    a_refs = len({(u["pr"], u["ref"]) for u in aacr_units})
    p = summary["aacr"]["precision_excluding_unclear"]["pct"] / 100
    m = summary["aacr"]["not_covered_top1"]["miss_rate_unclear_as_right"]["pct"] / 100
    est = {}
    for lv in LEVELS:
        cov = sum(u["judge_covered"] for u in aacr_units if lv in u["levels"])
        nc = sum((not u["judge_covered"]) and bool(u["findings"]) for u in aacr_units if lv in u["levels"])
        est[lv] = {"judge": round(100 * cov / a_refs, 1), "with_audit_rates": round(100 * (cov * p + nc * m) / a_refs, 1)}
    summary["aacr_recall"] = {"references": a_refs, "levels": est,
                              "note": "rates from the sample applied to every level alike; a level-dependent error would change the gain"}
    (RESULTS / "judge_audit_summary.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
