# DWE Change & Drift Reports (`docs/reports/`)

Every agent (Antigravity, GPT, Codex, Claude, etc.) that completes **substantial work** on `gtavmods` or `DWE-GTA-Research` MUST write a Markdown report here before concluding.

## When a Report Is Mandatory
Create a report when you do ANY of the following:
- Add, delete, or substantially refactor files (`> ~30` lines or any new class/interface/capability)
- Change architecture, schemas, threading, native calls, or build/deploy scripts
- Integrate or modify tools/data in `c:\Users\melod\Documents\DWE-GTA-Research`
- Deviate from `GEMINI.md`, `docs/WORLD_CONTROL_ARCHITECTURE.md`, or `docs/PROJECT_GROWTH_TREE.md`

*(Trivial typo/comment fixes do not need a report.)*

## Filename Convention
`YYYY-MM-DD_HHMM_<role-or-topic>.md`  
Example: `2026-12-02_1430_runtime-first-model-resolver.md`

## Rules for Writing Reports
1. Copy `TEMPLATE.md` structure verbatim — do not omit the **Deviation & Drift Check** section.
2. **Never fabricate checks or in-game validation.** State exact commands run, pass/fail counts, and whether changes were tested in live GTA V Enhanced or only compiled/unit-tested.
3. If you noticed **pre-existing unreported changes** in `git status` or `git diff`, mention them explicitly so the Overlord can audit them.
