# AGENTS.md — Cross-LLM Instructions for Dynamic World Engine (DWE)

If you are an AI agent (GPT, Codex, Claude, Gemini, or any specialist chat) working in `c:\Users\melod\Documents\gtavmods` or `c:\Users\melod\Documents\DWE-GTA-Research`:

1. **Read these before planning or editing:**
   - `GEMINI.md` (non-negotiable guardrails & runtime rules)
   - `docs/WORLD_CONTROL_ARCHITECTURE.md` (4-plane World-Control Framework)
   - `docs/PROJECT_GROWTH_TREE.md` (current baseline & approved milestones)
   - `docs/COMPANY_CHARTER.md` (specialist roles & escalation triggers)

2. **Mandatory Reporting (`docs/reports/`):**
   - After any substantial work (>~30 lines, new files/capabilities, architecture/build/native changes, or `DWE-GTA-Research` changes), you MUST create a report in `docs/reports/YYYY-MM-DD_HHMM_<topic>.md` using `docs/reports/TEMPLATE.md`.
   - You MUST honestly fill out the **Architectural Alignment & Deviation Check** and exact **Verification & Evidence** (never fabricate in-game tests).
   - An **Overlord** auditor chat inspects `git diff`, `tools/overlord_check.py`, and `docs/reports/` to catch unreported edits or architectural drift.
