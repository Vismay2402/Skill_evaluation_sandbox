#!/usr/bin/env python3
"""Skill POC scorecard: does the skill change agent behaviour, and at what cost?

Usage:
  python3 scripts/04_analyze.py                    # fetch all rounds in submissions.log from the Scope API
  python3 scripts/04_analyze.py --round round2     # only one round
  python3 scripts/04_analyze.py --offline DIR      # re-analyse saved run JSON (results/raw)

Env: SCOPE_API_URL (default http://localhost:3100), SCOPE_TOKEN (optional bearer token).
Writes results/summary.md, results/runs.csv, results/rules.csv and results/raw/*.json
"""
import argparse, csv, json, os, statistics, sys, urllib.parse, urllib.request
from collections import defaultdict
from pathlib import Path

POC = Path(__file__).resolve().parent.parent
OUT = POC / "results"
NEGATIVE = "s4_negative_cli"


def env_file(p):
    d = {}
    if p.exists():
        for line in p.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1); d[k.strip()] = v.strip()
    return d


def api(base, path, project):
    sep = "&" if "?" in path else "?"
    req = urllib.request.Request(f"{base.rstrip('/')}/api/v1{path}{sep}projectId={urllib.parse.quote(project)}")
    if os.environ.get("SCOPE_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["SCOPE_TOKEN"])
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def fetch(round_filter):
    base = os.environ.get("SCOPE_API_URL", "http://localhost:3100")
    project = os.environ.get("SCOPE_PROJECT") or env_file(POC / "profiles.env").get("PROJECT_ID")
    log = POC / "submissions.log"
    if not project or not log.exists():
        sys.exit("Run 01_setup.sh and 02_run_matrix.sh first")
    raw = OUT / "raw"; raw.mkdir(parents=True, exist_ok=True)
    docs = []
    for line in log.read_text().splitlines():
        p = line.split()
        if len(p) < 3 or not p[2]:
            continue
        scen, sub, rnd = p[1], p[2], (p[3] if len(p) > 3 else "round1")
        if round_filter and rnd != round_filter:
            continue
        listing = api(base, f"/requests?submissionId={urllib.parse.quote(sub)}&limit=1000", project)
        for item in (listing if isinstance(listing, list) else listing.get("data", [])):
            rid = item.get("_id") or item.get("id")
            d = api(base, f"/requests/{rid}", project)
            d["_poc_scenario"], d["_poc_round"] = scen, rnd
            (raw / f"{rid}.json").write_text(json.dumps(d, indent=1, default=str))
            docs.append(d)
    return docs


def final_results(d):
    for t in reversed((d.get("run") or {}).get("turns") or []):
        if t.get("criteriaResults"):
            return {r["criterionId"]: r for r in t["criteriaResults"]}
    return {}


def pct(n, d):
    return f"{n / d:.0%}" if d else "n/a"


def med(xs):
    xs = [x for x in xs if isinstance(x, (int, float))]
    return statistics.median(xs) if xs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline"); ap.add_argument("--round")
    a = ap.parse_args()
    docs = [json.loads(p.read_text()) for p in sorted(Path(a.offline).glob("*.json"))] if a.offline else fetch(a.round)
    if a.offline and a.round:
        docs = [d for d in docs if d.get("_poc_round", "round1") == a.round]
    if not docs:
        sys.exit("No runs found")
    OUT.mkdir(exist_ok=True)

    rows = []
    for d in docs:
        rs = d.get("run") or {}
        res = final_results(d)
        crit = (d.get("scenario") or {}).get("criteria") or list(res)
        skills = d.get("skillRevisions") or []
        agent = (d.get("workerType") or "?").replace("coder-acp-", "")
        score = lambda pre: [bool(res.get(c, {}).get("passed")) for c in crit if c.startswith(pre)]
        rows.append({
            "run_id": d.get("_id"), "round": d.get("_poc_round", "round1"),
            "scenario": d.get("_poc_scenario") or "?", "agent": agent, "model": d.get("model"),
            "skill": "on" if skills else "off",
            "skill_rev": skills[0].rsplit("@", 1)[-1][:7] if skills else "",
            "status": rs.get("status"),
            "std": score("std_"), "fn": score("fn_"), "neg": score("neg_"),
            "loaded": bool(res.get("skl_loaded", {}).get("passed")) if "skl_loaded" in crit else None,
            "ref_read": bool(res.get("skl_reference_read", {}).get("passed")) if "skl_reference_read" in crit else None,
            "per_rule": {c: bool(res.get(c, {}).get("passed")) for c in crit},
            "duration_s": rs["durationMs"] / 1000 if rs.get("durationMs") else None,
            "tokens": (rs.get("tokenUsage") or {}).get("totalTokens"),
        })

    with open(OUT / "runs.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["run_id", "round", "scenario", "agent", "model", "skill", "skill_rev", "status",
                    "standards_passed", "standards_total", "functional_passed", "functional_total",
                    "skill_loaded", "duration_s", "tokens"])
        for r in rows:
            w.writerow([r["run_id"], r["round"], r["scenario"], r["agent"], r["model"], r["skill"], r["skill_rev"],
                        r["status"], sum(r["std"]), len(r["std"]), sum(r["fn"]), len(r["fn"]),
                        r["loaded"], r["duration_s"], r["tokens"]])

    cell = defaultdict(list)
    for r in rows:
        cell[(r["round"], r["scenario"], r["agent"], r["skill"])].append(r)

    def agg(rs, key):
        flat = [x for r in rs for x in r[key]]
        return sum(flat), len(flat)

    L = ["# Skill POC scorecard", "",
         f"{len(rows)} runs · rounds: {', '.join(sorted({r['round'] for r in rows}))} · "
         f"agents: {', '.join(sorted({r['agent'] for r in rows}))}", "",
         "## 1. Skill uplift (positive tasks)", "",
         "Standards = share of std_* checks passed. Functional = share of fn_* checks passed. "
         "Uplift = skill on minus skill off, in percentage points.", "",
         "| Round | Task | Agent | Standards off → on | Uplift | Functional off → on | Trigger rate | Ref read | Tokens off → on |",
         "|---|---|---|---|---|---|---|---|---|"]
    keys = sorted({(r["round"], r["scenario"], r["agent"]) for r in rows if r["scenario"] != NEGATIVE})
    for rnd, sc, ag in keys:
        off, on = cell.get((rnd, sc, ag, "off"), []), cell.get((rnd, sc, ag, "on"), [])
        so, sn = agg(off, "std"), agg(on, "std")
        fo, fn = agg(off, "fn"), agg(on, "fn")
        up = f"{(sn[0] / sn[1] - so[0] / so[1]) * 100:+.0f} pts" if so[1] and sn[1] else "n/a"
        trig = pct(sum(bool(r["loaded"]) for r in on), len(on))
        refr = pct(sum(bool(r["ref_read"]) for r in on), len(on))
        to, tn = med([r["tokens"] for r in off]), med([r["tokens"] for r in on])
        tok = f"{to:,.0f} → {tn:,.0f} ({(tn / to - 1) * 100:+.0f}%)" if to and tn else "n/a"
        L.append(f"| {rnd} | {sc} | {ag} | {pct(*so)} → {pct(*sn)} | {up} | {pct(*fo)} → {pct(*fn)} | {trig} | {refr} | {tok} |")

    L += ["", "## 2. False triggers (negative task: skill should stay out)", "",
          "| Round | Agent | Skill | Runs | Skill stayed out | No Lambda artefacts | Functional |", "|---|---|---|---|---|---|---|"]
    for (rnd, sc, ag, sk), rs in sorted(cell.items()):
        if sc != NEGATIVE:
            continue
        stayed = sum(r["per_rule"].get("neg_skill_not_loaded", False) for r in rs)
        clean = sum(r["per_rule"].get("neg_no_lambda_artifacts", False) for r in rs)
        L.append(f"| {rnd} | {ag} | {sk} | {len(rs)} | {pct(stayed, len(rs))} | {pct(clean, len(rs))} | {pct(*agg(rs, 'fn'))} |")

    # Rule-level view: which rules does the skill actually transfer?
    rule = defaultdict(lambda: [0, 0])
    for r in rows:
        if r["scenario"] == NEGATIVE:
            continue
        for c, ok in r["per_rule"].items():
            if c.startswith("std_"):
                k = (r["round"], r["agent"], c, r["skill"]); rule[k][0] += ok; rule[k][1] += 1
    with open(OUT / "rules.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["round", "agent", "rule", "off_pass_rate", "on_pass_rate", "uplift_pts"])
        L += ["", "## 3. Rule by rule (all positive tasks)", "",
              "Rules still under 80% with the skill on are what to fix in the next SKILL.md revision.", "",
              "| Round | Agent | Rule | Off | On | Uplift | Fix next? |", "|---|---|---|---|---|---|---|"]
        for rnd, ag, c in sorted({k[:3] for k in rule}):
            o, n = rule.get((rnd, ag, c, "off"), [0, 0]), rule.get((rnd, ag, c, "on"), [0, 0])
            ro = o[0] / o[1] if o[1] else None; rn = n[0] / n[1] if n[1] else None
            upl = f"{(rn - ro) * 100:+.0f}" if ro is not None and rn is not None else ""
            w.writerow([rnd, ag, c, ro, rn, upl])
            flag = "⚠ yes" if rn is not None and rn < 0.8 else ""
            L.append(f"| {rnd} | {ag} | {c} | {pct(*o)} | {pct(*n)} | {upl} | {flag} |")

    L += ["", "## Reading this", "",
          "- With 5 runs per cell one run is 20 points on functional rates. Trust uplift that is large (≥ 25 pts) "
          "and repeats across tasks and both agents.",
          "- Trigger rate below 100% on s2/s3 (no mention of standards) means the description is not pulling the "
          "skill in. Fix the description, not the body.",
          "- Functional dropping with the skill on means the skill is crowding out the task. Trim or reorder it.",
          "- Spot-check skl_loaded verdicts in the Portal tool-call view: they depend on the Judge reading tool history."]
    (OUT / "summary.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    print(f"\nWrote {OUT / 'summary.md'}, runs.csv, rules.csv")


if __name__ == "__main__":
    main()
