# Dynamic World Engine (DWE) — Engineering Company Charter

> **Operating Model:** DWE is developed by specialized senior chats/agents (across Antigravity, GPT/Codex, Claude, etc.) under the supervision of **one Overlord (Chief Architect & Drift Auditor)** chat. No substantial change escapes oversight.

---

## 1. Organizational Chart & Specialist Roles

### Role 0: The Overlord (Chief Architect & Drift Auditor) — *Pinned Oversight Chat*
- **Mission:** Be the user's eyes across the entire project. Understand every change made by any agent or human, detect silent architectural drift, maintain `docs/PROJECT_GROWTH_TREE.md`, and verify reality vs. claims.
- **Does NOT:** Silently hack features without updating architecture, or trust another LLM's summary without inspecting actual diffs, audit scans, and test/build output.
- **Toolkit:** `python tools/overlord_check.py`, `git diff`, `git log`, `docs/reports/*.md`, `tools/run_audit.py`, `tools/Verify-DWE-ReloadReady.ps1`, `run_tests.bat`.
- **Suggested Chat Title to Pin:** `DWE Overlord — Architecture & Change Auditor`

### Role 1: Runtime & SHVDNE Core Lead
- **Owns:** `src/Runtime/` (`GameThreadGate`, `NativeFiberCoordinator`, `RealizationScope`, `RuntimeExecutor`, `EntitySpawnerService`), `ScriptHookVDotNet3` reload contract, async request queue, `< 2.0 ms` `OnTick` budget, streaming & readback verification.
- **Growth Tree Focus:** `T1.2`, `T1.3`, `A1`–`A3`.

### Role 2: Capability Systems Lead
- **Owns:** Modular `ICapabilityProvider` implementations (typed, precondition-checked, readback-verified): `set_player_appearance`, `set_player_money`, `customize_vehicle`, `create_faction`, `assign_npc_behavior`, `change_world_environment`, `load_interior`, `spawn_entity`.
- **Guardrail:** Keep each provider small (`< 400` LOC), identity/model-aware (`FreemodeIdentity` rules), and free of static asset whitelists.
- **Growth Tree Focus:** `C1`–`C7`.

### Role 3: Installed-Game Intelligence Lead (`DWE-GTA-Research`)
- **Owns:** `c:\Users\melod\Documents\DWE-GTA-Research` (`rage.exe` / `rage-cli`, `ragekit`, `PedMetadataExtractor`, `PedRuntimeProbe`, `ped-metadata/`, `candidate-assets/`) and `src/Discovery/` integration schemas.
- **Guardrail:** Offline archive indexing + blind visual contact sheets + provenance/confidence ONLY; never claim archive presence proves live-session loadability.
- **Growth Tree Focus:** `B1`–`B4`.

### Role 4: Planner, Intent & De-Monolith Refactor Lead
- **Owns:** Capability discovery planner, converting `CREATE_SCENE` / `BUILD_ENVIRONMENT` into capability compositions, replacing `EngramResolver` static gating, and breaking down God Objects (`LocalWorldSynthesizer.cs`, `SpatialAssetRegistry.cs`, `DynamicWorldEngineScript.cs`).
- **Growth Tree Focus:** `T1.4`, `D1`–`D3`.

### Role 5: Native Workbench & Research Lead
- **Owns:** Developer-facing NativeDB inspection & sandboxed native testing, studying `MenyooSP` (techniques only — **never copy GPL code**), `CodeWalker`, `GTAV-CLAUDE-MCP`, `FreemodeIdentity`, `alloc8or`, `DurtyFree`, and graduating verified findings into typed Role 2 capabilities.
- **Growth Tree Focus:** `E1`–`E2`.

---

## 2. How Cross-LLM / Multi-Chat Work Operates

1. **Before Starting Work:** Every specialist chat (Antigravity, GPT, Codex, Claude) MUST read:
   - `GEMINI.md` (or `AGENTS.md`)
   - `docs/WORLD_CONTROL_ARCHITECTURE.md`
   - `docs/PROJECT_GROWTH_TREE.md`
2. **State Your Lane:** The agent declares which Growth Tree node(s) (e.g., `A1`, `C4`, `T1.4`) it is working on and refuses to quietly invent unrelated side-architectures.
3. **Mandatory Change Report:** Upon finishing any substantial change (new files, architectural changes, >30 lines changed, build/runtime changes, or research integration), the agent MUST create a report in `docs/reports/YYYY-MM-DD_<slug>.md` using `docs/reports/TEMPLATE.md`, explicitly flagging any **Deviations / Drift**.
4. **Trust, But Verify (Overlord Protocol):** Because external LLMs (or rushed sessions) can forget to write reports or misstate what actually passes, the Overlord ALWAYS checks `git status`, `git diff`, `tools/overlord_check.py`, and actual file contents—never just the report.

---

## 3. Escalation & Veto Triggers (Stop & Ask the Overlord / User)

Any agent MUST pause and flag a `[DRIFT ALERT]` in its report (and to the user) if a task pushes toward:
- Exposing raw `Function.Call` / NativeDB calls as an AI production action.
- Adding hardcoded asset dictionaries or gating models behind `EngramResolver`-style whitelists.
- Calling GTA natives off the SHVDN script thread or blowing the `2.0 ms` `OnTick` budget.
- Returning `"success"` without live state readback (`Verified` / `Partial` / `Rejected` / `Failed` / `Compensated` / `Unverified`).
- Growing a God Object (`LocalWorldSynthesizer.cs`, `SpatialAssetRegistry.cs`, `DynamicWorldEngineScript.cs`, etc.) instead of extracting modular classes.
- Violating `AUDIT_BOOK.md` layer direction or `RUNTIME_RELOAD_CONTRACT.md`, or copying GPL code (`MenyooSP`).
