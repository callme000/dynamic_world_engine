#!/usr/bin/env python3
"""
Dynamic World Engine (DWE) - Overlord Automated Radar & Drift Scanner (Read-Only)

Note: This script is the deterministic radar for Role 0 (the Overlord chat).
It flags structural, dependency, and reporting anomalies for semantic review by the Overlord.

Checks performed:
1. Git working-tree changes (separating source/docs/tools from .dll/.exe/.pdb binary churn)
2. Per-file report matching against docs/reports/*.md (flags modified files missing from reports
   or modified newer than their latest matching report)
3. Layer-dependency direction violations (using DynamicWorldEngine.<Layer> graph per AUDIT_BOOK.md)
4. God Object LOC & architectural smells in src/
5. Guardrail checks:
   - Function.Call occurrences outside Runtime/ & DynamicWorldEngineScript.cs
   - EngramResolver coupling & static-whitelist/model-dictionary patterns
6. Companion research workspace (DWE-GTA-Research) recent file activity
"""

import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

WARN_LOC = 450
CRITICAL_LOC = 850
BINARY_EXTS = {".exe", ".dll", ".pdb"}

# True architectural inversion edges per AUDIT_BOOK.md (e.g., Persistence/Planners/Runtime must not call Transport/LLM or higher orchestrators).
FORBIDDEN_LAYER_IMPORTS = {
    "Database": {"Bridge", "Services", "Commands", "Spatial", "Discovery", "Simulation", "Retrieval", "Runtime", "UI"},
    "Spatial": {"Bridge", "Services", "Runtime", "UI"},
    "Discovery": {"Bridge", "Services", "Runtime", "UI"},
    "Simulation": {"Bridge", "Services", "Runtime", "UI"},
    "Retrieval": {"Bridge", "Services", "Runtime", "UI"},
    "Archetypes": {"Bridge", "Services", "Runtime", "UI"},
    "Observer": {"Bridge", "Services", "Runtime", "UI"},
    "Commands": {"Bridge", "Services", "Runtime", "UI"},
    "Runtime": {"Bridge", "Services"},
    "Audio": {"Bridge", "Services"},
    "UI": {"Bridge", "Services"},
}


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
        return res.returncode, res.stdout.rstrip("\r\n"), res.stderr.strip()
    except Exception as exc:
        return 1, "", str(exc)


def parse_reports(reports_dir: Path):
    """Parse change reports and map mentioned file paths -> newest report (name, mtime)."""
    reports = []
    file_coverage = {}
    if not reports_dir.exists():
        return reports, file_coverage

    for p in sorted(reports_dir.glob("*.md"), key=lambda x: x.stat().st_mtime, reverse=True):
        if p.name in ("README.md", "TEMPLATE.md"):
            continue
        mtime = p.stat().st_mtime
        text = p.read_text(encoding="utf-8", errors="ignore")
        reports.append((p, mtime))

        # Extract backticked paths or markdown table paths from the report
        candidates = set(re.findall(r"`([^`\r\n]+)`", text))
        for raw in candidates:
            norm = raw.strip().replace("\\", "/").lstrip("./")
            if "/" in norm or norm.endswith((".cs", ".md", ".py", ".ps1", ".bat", ".cpp", ".h", ".json")):
                prev = file_coverage.get(norm)
                if prev is None or mtime > prev[1]:
                    file_coverage[norm] = (p.name, mtime)

    return reports, file_coverage


def check_report_coverage(repo: Path, dirty_paths, file_coverage):
    unreported = []
    stale = []
    covered = []

    for rel in dirty_paths:
        norm = rel.replace("\\", "/").rstrip("/")
        if norm.startswith("docs/reports/"):
            continue

        full = repo / norm
        # If git status shows a newly created directory (e.g. "docs/"), check prefix match
        matched = file_coverage.get(norm)
        if matched is None:
            for cov_path, cov_info in file_coverage.items():
                if cov_path.startswith(norm + "/") or cov_path.endswith("/" + norm):
                    matched = cov_info
                    break

        if matched is None:
            unreported.append(norm)
        else:
            report_name, report_mtime = matched
            if full.is_file() and full.stat().st_mtime > report_mtime + 2.0:
                stale.append((norm, report_name))
            else:
                covered.append((norm, report_name))

    return covered, stale, unreported


def scan_source(src_dir: Path):
    records = []
    function_calls = []
    engram_refs = []
    static_model_lists = []
    layer_violations = []

    static_list_re = re.compile(
        r"(?:HashSet|Dictionary|List)\s*<\s*string[^>]*>\s+(\w+)[^;{]*\{[^}]*(?:prop_|a_c_|a_m_|a_f_|s_m_|ig_|cs_|police|zentorno)",
        re.IGNORECASE | re.DOTALL,
    )

    for root, _, files in os.walk(src_dir):
        for fname in files:
            if not fname.endswith(".cs"):
                continue
            full = Path(root) / fname
            rel = full.relative_to(src_dir).as_posix()
            text = full.read_text(encoding="utf-8", errors="ignore")
            loc = len(text.splitlines())

            # 1. Architectural smells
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

            # 2. Layer-dependency graph check via `using DynamicWorldEngine.<Ns>;`
            caller_ns = rel.split("/")[0] if "/" in rel else None
            forbidden = FORBIDDEN_LAYER_IMPORTS.get(caller_ns)
            if forbidden is not None:
                imported = re.findall(r"^\s*using\s+DynamicWorldEngine\.([A-Za-z0-9_]+)\s*;", text, re.MULTILINE)
                for target_ns in sorted(set(imported)):
                    if target_ns in forbidden:
                        layer_violations.append((rel, f"{caller_ns} -> {target_ns}"))

            # 3. Function.Call count
            fc_count = len(re.findall(r"\bFunction\.Call\b", text))
            if fc_count > 0:
                function_calls.append((rel, fc_count))

            # 4. EngramResolver coupling & static model-list check
            er_hits = len(re.findall(r"\bEngramResolver\b", text))
            if er_hits > 0:
                engram_refs.append((rel, er_hits))

            for m in static_list_re.finditer(text):
                static_model_lists.append((rel, m.group(1)))

            status = (
                "RED"
                if (loc >= CRITICAL_LOC or len(smells) >= 2)
                else ("YELLOW" if (loc >= WARN_LOC or len(smells) == 1) else "GREEN")
            )
            records.append({"rel": rel, "loc": loc, "smells": smells, "status": status})

    records.sort(key=lambda r: r["loc"], reverse=True)
    function_calls.sort(key=lambda item: item[1], reverse=True)
    engram_refs.sort(key=lambda item: item[1], reverse=True)
    return records, function_calls, engram_refs, static_model_lists, layer_violations


def scan_research_dir(research_dir: Path):
    if not research_dir.exists():
        return []
    entries = []
    for root, dirs, files in os.walk(research_dir):
        # Skip heavy CMake/build artifact dirs
        dirs[:] = [d for d in dirs if d not in ("build", ".git", "CMakeFiles", "extracted-inventory", "extracted-peds")]
        for fname in files:
            p = Path(root) / fname
            try:
                mtime = p.stat().st_mtime
                entries.append((p.relative_to(research_dir).as_posix(), mtime))
            except OSError:
                continue
    entries.sort(key=lambda x: x[1], reverse=True)
    return entries[:10]


def main():
    repo = Path(__file__).resolve().parent.parent
    src_dir = repo / "src"
    reports_dir = repo / "docs" / "reports"

    print("=" * 72)
    print("  DWE OVERLORD — AUTOMATED RADAR & DRIFT CHECK")
    print("=" * 72)
    print(f"Repo: {repo}")

    # 1. Git working tree
    rc, status_out, _ = run_git(repo, ["status", "--short"])
    source_dirty_lines = []
    source_dirty_paths = []
    binary_dirty = []
    other_dirty = []
    if rc == 0 and status_out:
        for line in status_out.splitlines():
            path_part = line[3:].strip().strip('"')
            if " -> " in path_part:
                path_part = path_part.split(" -> ", 1)[1].strip('"')
            ext = Path(path_part).suffix.lower()
            if ext in BINARY_EXTS:
                binary_dirty.append(line)
            elif path_part.startswith(("src/", "tests/", "tools/", "docs/")) or path_part in (
                "GEMINI.md",
                "AGENTS.md",
                "build.bat",
                "run_tests.bat",
            ):
                source_dirty_lines.append(line)
                source_dirty_paths.append(path_part)
            else:
                other_dirty.append(line)

    print("\n[1] Working Tree Status:")
    print(f"    - Source/Docs/Tools modified/untracked: {len(source_dirty_lines)}")
    for item in source_dirty_lines[:30]:
        print(f"        {item}")
    print(f"    - Binary churn (.dll/.exe/.pdb) modified/untracked: {len(binary_dirty)}")
    if other_dirty:
        print(f"    - Other modified/untracked: {len(other_dirty)}")

    # 2. Per-file report matching
    reports, file_coverage = parse_reports(reports_dir)
    covered, stale, unreported = check_report_coverage(repo, source_dirty_paths, file_coverage)
    print("\n[2] Change Report Matching (docs/reports/):")
    print(f"    - Reports present: {len(reports)}")
    for rpath, mtime in reports[:5]:
        ts = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
        print(f"        - {rpath.name} ({ts})")
    print(f"    - Covered dirty paths: {len(covered)} | Stale (edited after report): {len(stale)} | Unreported: {len(unreported)}")
    for norm, rname in stale:
        print(f"        [STALE] {norm} (modified after {rname})")
    for norm in unreported:
        print(f"        [UNREPORTED] {norm} (no matching entry in docs/reports/*.md)")

    # 3. Source audit, layer dependencies, EngramResolver & Function.Call
    if src_dir.exists():
        records, fn_calls, engram_refs, static_lists, layer_violations = scan_source(src_dir)
        reds = [r for r in records if r["status"] == "RED"]
        yellows = [r for r in records if r["status"] == "YELLOW"]
        total_loc = sum(r["loc"] for r in records)

        print(f"\n[3] Codebase Health (src/): {len(records)} files | {total_loc:,} LOC")
        print(f"    - RED (>= {CRITICAL_LOC} LOC or 2+ smells): {len(reds)} | YELLOW: {len(yellows)}")
        for r in reds:
            smell_txt = f" | {'; '.join(r['smells'])}" if r["smells"] else ""
            print(f"        [RED] {r['rel']} ({r['loc']} LOC){smell_txt}")
        for r in records:
            if r["smells"] and r["status"] != "RED":
                print(f"        [SMELL] {r['rel']} ({r['loc']} LOC) -> {'; '.join(r['smells'])}")

        print(f"\n[4] Upward Layer-Dependency Violations (AUDIT_BOOK.md): {len(layer_violations)}")
        for rel, desc in layer_violations[:25]:
            print(f"        [LAYER] {rel}: {desc}")
        if len(layer_violations) > 25:
            print(f"        ... (+{len(layer_violations) - 25} more)")

        non_runtime_fc = [(rel, cnt) for rel, cnt in fn_calls if not rel.startswith(("Runtime/", "DynamicWorldEngineScript"))]
        print(f"\n[5] Guardrail Hotspots:")
        print(f"    - Function.Call files: {len(fn_calls)} total ({len(non_runtime_fc)} outside Runtime/)")
        for rel, cnt in non_runtime_fc[:12]:
            print(f"        [RAW-NATIVE] {rel:<48} {cnt:>3} calls")
        print(f"    - EngramResolver references: {len(engram_refs)} files")
        for rel, cnt in engram_refs:
            print(f"        [ENGRAM-REF] {rel:<48} {cnt:>3} hits")
        print(f"    - Static model-list patterns detected: {len(static_lists)}")
        for rel, sym in static_lists:
            print(f"        [STATIC-LIST] {rel}: {sym}")

    # 4. Companion research workspace
    research_dir = repo.parent / "DWE-GTA-Research"
    print(f"\n[6] Companion Research Repo ({research_dir}): {'FOUND' if research_dir.exists() else 'MISSING'}")
    if research_dir.exists():
        recent = scan_research_dir(research_dir)
        print("    - Most recently modified files (excluding build/extracted dumps):")
        for rel, mtime in recent[:8]:
            ts = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
            print(f"        {ts}  {rel}")


if __name__ == "__main__":
    main()
