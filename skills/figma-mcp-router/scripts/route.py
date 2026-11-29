#!/usr/bin/env python3
"""Pick a Figma route (Official / Console / figma-cli) for a task using TypeSafe Jev.

The Decision Matrix table in ../SKILL.md is the single source of options and
fallbacks. Jev only picks the capability row; availability, plan/seat quota and
cost policy are applied here, always through the row's Fallback column.

Exit codes: 0 ok, 2 refused or TypeSafe unavailable (route from the matrix manually).
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

SKILL_MD = Path(__file__).resolve().parent.parent / "SKILL.md"
KEY_FILE = Path.home() / ".config" / "typesafe" / "env"
API_URL = "https://api.typesafe.ai/v1/systemone"
ROUTES = {"official": "Official", "console": "Console", "figma-cli": "figma-cli"}
NONE = "none_of_above"
LOW_ROUTE_MASS = 0.5
SENSITIVE = re.compile(r"https?://|figma\.com|node-id|\b[A-Za-z0-9]{22,}\b", re.I)

# (task, expected route) on a pro/dev account with everything connected
EVAL = [
    ("add presenter speaker notes to every slide in my pitch deck", "official"),
    ("create 40 color variables for light and dark modes", "console"),
    ("who changed the padding on the primary button last week", "console"),
    ("turn the onboarding animation into React code", "official"),
    ("generate React code for the pricing card", "official"),
    ("import our tailwind.config.js colors into Figma variables", "console"),
    ("fail the CI build when the design system drifts from the snapshot", "figma-cli"),
    ("reorder slides 3 and 5 and add a dissolve transition", "console"),
    ("what's the weather in Bangkok tomorrow", NONE),
    ("เพิ่มบทพูดให้ทุกสไลด์ในเด็คนี้", "official"),
    ("generate a hero illustration image and place it in the landing page frame", "official"),
    ("import my local React prototype project into Figma as a code layer", "official"),
    ("ใครแก้ padding ของปุ่มหลักเมื่อวาน", "console"),
    ("ตรวจ drift ระหว่าง component ใน design กับ code", "console"),
    ("สร้าง color variable 30 ตัวสำหรับ light และ dark mode", "console"),
]


def parse_route(cell):
    """'Console: `x`' -> {'route': 'console', 'tool': '`x`'}; 'none' -> None."""
    if cell.strip().lower() == "none":
        return None
    name, _, tool = cell.partition(":")
    route = name.strip().lower()
    if route not in ROUTES:
        raise ValueError(f"unknown route in fallback cell: {cell!r}")
    return {"route": route, "tool": tool.strip()}


def parse_matrix(text):
    """Return [{key, task, route, tool, fallback}] from the '## Decision Matrix' table."""
    section = text.split("## Decision Matrix", 1)[1].split("\n#", 1)[0]
    rows = []
    for line in section.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 4 or cells[0] == "Task" or set(cells[0]) <= set("-: "):
            continue
        route = cells[1].strip("* ").lower()
        if route not in ROUTES:
            raise ValueError(f"unknown route {cells[1]!r} in row {cells[0]!r}")
        rows.append({"key": f"r{len(rows)}", "task": cells[0], "route": route,
                     "tool": cells[2], "fallback": parse_route(cells[3])})
    if not rows:
        raise ValueError("Decision Matrix has no rows")
    return rows


def load_key():
    key = os.environ.get("TYPESAFE_API_KEY")
    if key:
        return key
    if KEY_FILE.exists():
        m = re.search(r"TYPESAFE_API_KEY=['\"]?([^'\"\s]+)", KEY_FILE.read_text())
        if m:
            return m.group(1)
    return None


def build_request(task, rows):
    criteria = {r["key"]: r["task"] for r in rows}
    criteria[NONE] = "Not a Figma task, or no listed capability fits"
    return {
        "state": {"task": task},
        "model": "jev-latest",
        "questions": {
            "row": {
                "type": "choice",
                "instructions": "Which Figma capability best fulfils `task`?",
                "criteria": criteria,
            },
        },
    }


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    # urllib resends the Authorization header on redirect; never follow one.
    def redirect_request(self, *args, **kwargs):
        return None


def call_api(payload, key):
    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    for attempt in (1, 2):
        try:
            with opener.open(req, timeout=10) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            if e.code in (429, 529) and attempt == 1:
                time.sleep(2)
                continue
            raise


def decide(rows, answer, plan, seat, available, official_exhausted=False):
    """Apply policy to Jev's row Choice. Pure function so the self-test can cover it."""
    probs = answer["probabilities"]
    if not probs:
        raise ValueError("empty probabilities in TypeSafe answer")
    by_key = {r["key"]: r for r in rows}
    ranked = sorted(probs.items(), key=lambda kv: -kv[1])
    mass = defaultdict(float)
    for k, p in ranked:
        mass[NONE if k == NONE else by_key[k]["route"]] += p

    top_key, row_p = ranked[0]
    top3 = [{"route": ROUTES.get(by_key[k]["route"], NONE) if k != NONE else NONE,
             "tool": by_key[k]["tool"] if k != NONE else None, "p": round(p, 2)}
            for k, p in ranked[:3]]
    if top_key == NONE:
        return {"route": NONE, "tool": None, "capability": None, "route_p": round(mass[NONE], 2),
                "row_p": round(row_p, 2), "low_confidence": True, "top3": top3,
                "warnings": ["no matrix row fits: not a Figma task, or use the default routing rule"]}

    row = by_key[top_key]
    seat_limited = plan == "starter" or seat in ("view", "collab")
    official_blocked = seat_limited or official_exhausted

    def blocked(route):
        return route not in available or (route == "official" and official_blocked)

    fb = row["fallback"]
    out = {"route": ROUTES[row["route"]], "tool": row["tool"], "capability": row["task"],
           "fallback": f"{ROUTES[fb['route']]}: {fb['tool']}" if fb else None}
    warnings = []
    if blocked(row["route"]):
        why = ("not connected" if row["route"] not in available
               else "quota: 6 calls/month on this plan/seat" if seat_limited
               else "quota exhausted")
        if fb and not blocked(fb["route"]):
            out.update(route=ROUTES[fb["route"]], tool=fb["tool"], rerouted_from=ROUTES[row["route"]])
            warnings.append(f"{ROUTES[row['route']]} {why}; using this row's fallback")
        elif row["route"] not in available:
            out.update(route="unavailable", tool=None)
            warnings.append(f"{ROUTES[row['route']]} not connected and no usable fallback: "
                            "tell the user, do not substitute another capability")
        else:
            warnings.append(f"Official {why} and no usable fallback: confirm with the user before spending a call")
    if "REST quota" in row["tool"] and seat in ("view", "collab"):
        warnings.append("version-history tools use REST quota: Tier 2 5/min, Tier 1 6/month on this seat")
    if "weave_" in row["tool"]:
        warnings.append("Weave spends credits: quote first, user approves every run")
    if "generate_image" in row["tool"]:
        warnings.append("generate_image spends Figma AI credits on every call: confirm with the user first")

    route_p = mass[row["route"]]
    low = route_p < LOW_ROUTE_MASS
    if low:
        warnings.append("low confidence: use the default routing rule in SKILL.md")
    return {**out, "route_p": round(route_p, 2), "row_p": round(row_p, 2),
            "low_confidence": low, "top3": top3, "warnings": warnings}


def selftest():
    rows = parse_matrix(SKILL_MD.read_text())
    assert len(rows) >= 40, len(rows)
    assert {r["route"] for r in rows} == set(ROUTES)
    find = lambda pred: next(r["key"] for r in rows if pred(r))
    canvas = find(lambda r: r["tool"].startswith("`use_figma` (load"))
    notes = find(lambda r: "speakerNotes" in r["tool"])
    batch = find(lambda r: "figma_batch_create_variables" in r["tool"])
    setup = find(lambda r: "figma_setup_design_tokens" in r["tool"])
    pick = lambda k, p=0.9: {"probabilities": {k: p, NONE: 1 - p}}
    everything = set(ROUTES)

    out = decide(rows, pick(canvas), "starter", "dev", everything)
    assert out["route"] == "figma-cli" and out["rerouted_from"] == "Official", out
    out = decide(rows, pick(notes), "starter", "view", everything)  # no fallback: stay + warn
    assert out["route"] == "Official" and "rerouted_from" not in out and out["warnings"], out
    out = decide(rows, pick(canvas), "pro", "dev", {"official", "console"})
    assert out["route"] == "Official" and not out["warnings"], out
    out = decide(rows, pick(canvas), "pro", "dev", everything, official_exhausted=True)
    assert out["route"] == "figma-cli", out
    out = decide(rows, pick(notes), "pro", "dev", {"console", "figma-cli"})
    assert out["route"] == "unavailable" and out["fallback"] is None, out
    assert decide(rows, pick(canvas), "pro", "dev", everything)["fallback"].startswith("figma-cli:")
    split = {"probabilities": {batch: 0.4, setup: 0.35, canvas: 0.25}}  # same-route mass
    out = decide(rows, split, "pro", "dev", everything)
    assert out["route"] == "Console" and out["route_p"] == 0.75 and not out["low_confidence"], out
    img = find(lambda r: "generate_image" in r["tool"])
    out = decide(rows, pick(img), "pro", "dev", everything)
    assert out["route"] == "Official" and out["fallback"] is None and any("AI credits" in w for w in out["warnings"]), out
    assert find(lambda r: "send_code_to_figma" in r["tool"]) and find(lambda r: "/figma-spec" in r["tool"])
    assert decide(rows, pick(NONE), "pro", "dev", everything)["route"] == NONE
    try:
        parse_matrix("## Decision Matrix\n| a | Framelink | `x` | none |\n")
        raise AssertionError("bad route accepted")
    except ValueError:
        pass
    assert SENSITIVE.search("check https://www.figma.com/design/abc") and not SENSITIVE.search("ทำสไลด์ใหม่")
    print(f"selftest ok: {len(rows)} rows")


def fail(msg):
    print(json.dumps({"error": msg, "fallback": "route from the Decision Matrix in SKILL.md"}))
    sys.exit(2)


def run(task, rows, plan, seat, available, exhausted, key):
    resp = call_api(build_request(task, rows), key)
    return decide(rows, resp["answers"]["row"], plan, seat, available, exhausted)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--task")
    ap.add_argument("--plan", choices=["free", "starter", "pro", "org"])
    ap.add_argument("--seat", choices=["view", "collab", "dev", "full"])
    ap.add_argument("--available", help="comma list of: official, console, figma-cli")
    ap.add_argument("--official-exhausted", action="store_true", help="Official hit 429 or its daily cap")
    ap.add_argument("--dry-run", action="store_true", help="print the request, do not call the API")
    ap.add_argument("--selftest", action="store_true", help="offline parser + policy checks")
    ap.add_argument("--eval", action="store_true", help="run fixed task strings against the live model")
    args = ap.parse_args()

    if args.selftest:
        return selftest()
    try:
        rows = parse_matrix(SKILL_MD.read_text())
    except (OSError, ValueError, IndexError) as e:
        fail(f"cannot parse Decision Matrix: {e}")
    key = load_key()

    if args.eval:
        if not key:
            fail("TYPESAFE_API_KEY not found")
        passed = 0
        for task, want in EVAL:
            got = run(task, rows, "pro", "dev", set(ROUTES), False, key)
            ok = got["route"].lower() == want
            passed += ok
            print(f"{'PASS' if ok else 'FAIL'}  want={want:<14} got={got['route']:<14} "
                  f"route_p={got['route_p']}  {task}")
        print(f"{passed}/{len(EVAL)} passed")
        sys.exit(0 if passed == len(EVAL) else 1)

    if not (args.task and args.plan and args.seat and args.available):
        ap.error("--task, --plan, --seat and --available are required")
    if SENSITIVE.search(args.task):
        fail("task contains a URL, figma.com or a key-like string; describe the task without it")
    available = {a.strip().lower() for a in args.available.split(",") if a.strip()}
    unknown = available - set(ROUTES)
    if unknown:
        fail(f"unknown --available value(s): {sorted(unknown)}; use {sorted(ROUTES)}")
    plan = "starter" if args.plan == "free" else args.plan

    if args.dry_run:
        print(json.dumps(build_request(args.task, rows), indent=2, ensure_ascii=False))
        return
    try:
        if not key:
            raise RuntimeError("TYPESAFE_API_KEY not found")
        out = run(args.task, rows, plan, args.seat, available, args.official_exhausted, key)
    except Exception as e:  # never block routing on TypeSafe
        fail(f"{type(e).__name__}: {e}")
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
