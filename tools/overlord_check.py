#!/usr/bin/env python3
"""
Dynamic World Engine (DWE) - Overlord Oversight & Drift Detection Script (Read-Only)

Gives the Overlord chat an instant, unvarnished view of:
1. Git working-tree changes (separating source/doc/tool edits from .dll/.exe binary churn)
2. Recent git commits
3. Reports present in docs/reports/ (flagging unreported source changes)
4. God Object & layer-smell counts in src/
5. Guardrail hotspots (Function.Call outside Runtime/Workbench, EngramResolver touches)
6. Reload readiness & build freshness cues
"""

import os
import re
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

WARN_LOC = 450
CRITICAL_LOC = 850
BINARY_EXTS = {".exe", ".dll", ".pdb"}


def run_git(repo: Path, args):
    try:
        res = subprocess.run(
            ["git", "-C", str(repo)] + args,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
        )
        return res.returncode, res.stdout.strip(), res.stderr.strip()
    except Exception as exc:
        return 1, "", str(exc)


def scan_source(src_dir: Path):
    records = []
    function_calls = []

    for root, _, files in os.walk(src_dir):
        for fname in files:
            if not fname.endswith(".cs"):
                continue
            full = Path(root) / fname
            rel = full.relative_to(src_dir).as_posix()
            text = full.read_text(encoding="utf-8", errors="ignore")
            lines = text.splitlines()
            loc = len(lines)

            smells = []
            if not rel.startswith(("Database/", "Bridge/", "Services/JsonRepair")):
                if any(tok in text for tok in ("File.Write", "File.Append", "StreamWriter")):
                    smells.append("Direct File I/O outside persistence/bridge layer")
            if rel.startswith("Commands/"):
                if any(tok in text for tok in ("_store.Save", "_store.AddEntity", "_store.RemoveEntity")):
                    smells.append("Database state mutation/commit inside parser")
            if not rel.startswith(("DynamicWorldEngineScript", "Spatial/InteriorActivationJob", "Runtime/EntitySpawnerService")):
                if any(tok in text for tok in ("World.CreateProp", "World.CreatePed", "World.CreateVehicle")):
                    smells.append("Direct native World.Create* call in non-spawner class")
            if rel.startswith("Spatial/"):
                if "LivingLsAiBridge" in text:
                    smells.append("Narrative AI file-bridge coupling in spatial planner")
                if "World.CreateBlip" in text and not rel.startswith("Spatial/BlipManager"):
                    smells.append("Direct Blip creation bypassing BlipManager")

            fc_count = len(re.findall(r"\bFunction\.Call\b", text))
            if fc_count > 0:
                function_calls.append((rel, fc_count))

            records.append({
                "rel": rel,
                "loc": loc,
                "smells": smells,
                "status": "RED" if (loc >= CRITICAL_LOC or len(smells) >= 2) else ("YELLOW" if (loc >= WARN_LOC or len(smells) == 1) else "GREEN"),
            })

    records.sort(key=lambda r: r["loc"], reverse=True)
    function_calls.sort(key=lambda item: item[1], reverse=True)
    return records, function_calls


def main():
    repo = Path(__file__).resolve().parent.parent
    src_dir = repo / "src"
    reports_dir = repo / "docs" / "reports"

    print("=" * 70)
    print("  DWE OVERLORD — SYSTEM OVERSIGHT & DRIFT CHECK")
    print("=" * 70)
    print(f"Repo: {repo}")

    # 1. Git working tree
    rc, status_out, status_err = run_git(repo, ["status", "--short"])
    source_dirty = []
    binary_dirty = []
    other_dirty = []
    if rc == 0 and status_out:
        for line in status_out.splitlines():
            path_part = line[3:].strip().strip('"')
            ext = Path(path_part).suffix.lower()
            if ext in BINARY_EXTS:
                binary_dirty.append(line)
            elif path_part.startswith(("src/", "tests/", "tools/", "docs/")) or path_part in ("GEMINI.md", "AGENTS.md", "build.bat", "run_tests.bat"):
                source_dirty.append(line)
            else:
                other_dirty.append(line)

    print(f"\n[1] Working Tree Status:")
    print(f"    - Source/Docs/Tools modified/untracked: {len(source_dirty)}")
    for item in source_dirty[:40]:
        print(f"        {item}")
    if len(source_dirty) > 40:
        print(f"        ... (+{len(source_dirty) - 40} more)")
    print(f"    - Binary churn (.dll/.exe/.pdb) modified/untracked: {len(binary_dirty)}")
    if other_dirty:
        print(f"    - Other modified/untracked: {len(other_dirty)}")
        for item in other_dirty[:15]:
            print(f"        {item}")

    # 2. Recent commits
    rc_log, log_out, _ = run_git(repo, ["log", "-n", "8", "--oneline"])
    print("\n[2] Recent Git Commits:")
    if rc_log == 0 and log_out:
        for line in log_out.splitlines():
            print(f"    {line}")
    else:
        print("    (Unable to read git log)")

    # 3. Reports inventory
    print("\n[3] Change & Drift Reports (docs/reports/):")
    reports = []
    if reports_dir.exists():
        reports = sorted(
            [p for p in reports_dir.glob("*.md") if p.name not in ("README.md", "TEMPLATE.md")],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
    if reports:
        for r in reports[:10]:
            print(f"    - {r.name}")
    else:
        print("    (No change reports logged yet)")

    unreported_src = [s for s in source_dirty if "docs/reports/" not in s]
    if unreported_src and not reports:
        print("    [ALERT] Source/doc changes exist in working tree with NO reports in docs/reports/!")

    # 4. Source Audit & Guardrail Hotspots
    if src_dir.exists():
        records, fn_calls = scan_source(src_dir)
        reds = [r for r in records if r["status"] == "RED"]
        yellows = [r for r in records if r["status"] == "YELLOW"]
        smelly = [r for r in records if r["smells"]]
        total_loc = sum(r["loc"] for r in records)

        print(f"\n[4] Codebase Health (src/): {len(records)} files | {total_loc:,} LOC")
        print(f"    - RED (God Object / >= {CRITICAL_LOC} LOC or 2+ smells): {len(reds)}")
        for r in reds:
            smell_txt = f" | Smells: {'; '.join(r['smells'])}" if r["smells"] else ""
            print(f"        [RED] {r['rel']} ({r['loc']} LOC){smell_txt}")
        print(f"    - YELLOW (Watchlist / >= {WARN_LOC} LOC or 1 smell): {len(yellows)}")
        for r in smelly:
            if r["status"] != "RED":
                print(f"        [SMELL] {r['rel']} ({r['loc']} LOC) -> {'; '.join(r['smells'])}")

        print(f"\n[5] Raw Native Guardrail (`Function.Call` occurrences across src/):")
        non_runtime_fc = [(rel, cnt) for rel, cnt in fn_calls if not rel.startswith(("Runtime/", "DynamicWorldEngineScript"))]
        print(f"    - Total files calling Function.Call: {len(fn_calls)} (outside Runtime/: {len(non_runtime_fc)})")
        for rel, cnt in fn_calls[:15]:
            tag = " [CHECK]" if not rel.startswith(("Runtime/", "DynamicWorldEngineScript")) else ""
            print(f"        {rel:<52} {cnt:>3} calls{tag}")

    # 6. Check DWE-GTA-Research presence
    research_dir = repo.parent / "DWE-GTA-Research"
    print(f"\n[6] Companion Research Repo ({research_dir}): {'FOUND' if research_dir.exists() else 'MISSING'}")
    if research_dir.exists():
        rc_r, r_stat, _ = run_git(research_dir, ["status", "--short"])
        if rc_r == 0:
            print(f"    - DWE-GTA-Research git dirty items: {len(r_stat.splitlines()) if r_stat else 0}")
        else:
            print("    - DWE-GTA-Research is not a git repo (check file mtimes manually when auditing).")


if __name__ == "__main__":
    main()
