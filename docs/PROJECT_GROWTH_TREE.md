# Dynamic World Engine (DWE) — Project Growth Tree

> **Purpose:** Living roadmap from where DWE stands today to a full **AI-operated GTA V World-Control Framework** (Legacy & Enhanced).  
> **Maintained by:** The Overlord (Chief Architect & Drift Auditor chat). Other agents must NOT silently alter milestones without flagging it in `docs/reports/`.

---

## 0. Current Baseline Snapshot (Verified 2026-12-02)

### What Already Exists
- **Target Runtime & Reload:** `build.bat` compiles `dist/DynamicWorldEngine.dll` against `lib/ScriptHookVDotNet3.dll` (`v3.9.0.0`) and deploys to `C:\Program Files\Epic Games\GTAVEnhanced\scripts`. `tools/Verify-DWE-ReloadReady.ps1` passes build & deploy hash match (in-game `Insert` reload must still be confirmed per session).
- **Codebase Size:** `82` C# files in `src/` (`32` compiled test suites in `run_tests.bat`).
- **Thread & Scope Guards:** `Runtime/GameThreadGate.cs`, `Runtime/NativeFiberCoordinator.cs`, `Runtime/RealizationScope.cs`, `Runtime/RuntimeExecutor.cs`.
- **Scene/Spatial Pipeline:** `Discovery/`, `Spatial/`, `Simulation/`, `Retrieval/`, `Observer/`, `Bridge/LivingLsAiBridge.cs`, `Commands/ActionSchemas.cs`, `Commands/MutationSchemas.cs`.
- **Offline Research Workbench (`c:\Users\melod\Documents\DWE-GTA-Research`):** `rage.exe` (`VIRUXE/rage-cli`), `ragekit` (`RatPrez/ragekit`), `PedMetadataExtractor`, `PedRuntimeProbe`, `ped-metadata/`, `candidate-assets/`.

### Current Bottlenecks & Debt (Measured via `tools/run_audit.py`)
- **9 God Objects (>=850 LOC):**
  1. `Services/LocalWorldSynthesizer.cs` (`2,716` lines)
  2. `Database/SpatialAssetRegistry.cs` (`1,587` lines)
  3. `DynamicWorldEngineScript.cs` (`1,208` lines)
  4. `Spatial/SpatialGridSampler.cs` (`1,018` lines)
  5. `Discovery/SemanticClassificationEngine.cs` (`1,015` lines)
  6. `Discovery/DynamicInteriorDiscoveryProvider.cs` (`993` lines)
  7. `Database/WorldMemoryStore.cs` (`975` lines)
  8. `EngineCore.cs` (`949` lines)
  9. `Runtime/EntitySpawnerService.cs` (`880` lines)
- **Architectural Gaps vs. Target World-Control Framework:**
  - `Retrieval/EngramResolver.cs` still gates/maps identifiers through static dictionary assumptions instead of **runtime-first live validation** with semantic catalog fallback.
  - Scene generation (`BUILD_ENVIRONMENT` / `LocalWorldSynthesizer`) is still a giant specialized silo rather than a **composition of typed capabilities**.
  - Missing modular **Capability Provider** layer (`set_player_appearance`, `set_player_money`, `customize_vehicle`, `create_faction`, `assign_npc_behavior`, `change_world_environment`, `load_interior`).
  - Missing unified **Operation Lifecycle & Readback Reconciliation** (`Verified`, `Partial`, `Rejected`, `Failed`, `Compensated`, `Unverified`).
  - `DWE-GTA-Research` (`rage.exe` / `ragekit`) is not yet connected to DWE as a structured Installed-Game Knowledge feed.

---

## 1. The Growth Tree

```
[ROOT: Current Codebase]
  82 C# files · SHVDN3 build/deploy · GameThreadGate · RealizationScope · Scene Silo + 9 God Objects
  │
  ├── [TRUNK 1: Foundation Hardening & De-Entanglement]
  │     ├── T1.1 Clean repo hygiene (stop tracking volatile test .exe / DLL churn if noisy, keep audit baseline fresh)
  │     ├── T1.2 Async Request Queue -> SHVDNE Script Thread Gateway (<2ms OnTick budget)
  │     ├── T1.3 Operation Result & Readback Contract (Verified / Partial / Rejected / Failed / Compensated / Unverified)
  │     └── T1.4 Begin carving monoliths (LocalWorldSynthesizer, DynamicWorldEngineScript, EngineCore, EntitySpawnerService)
  │
  ├── [BRANCH A: Live-Game Intelligence & Runtime-First Resolution]
  │     ├── A1 Replace EngramResolver static-gating with 6-step Runtime-First Model Resolver
  │     │      (preserve identifier -> hash -> IS_MODEL_IN_CDIMAGE + type -> async stream -> metadata -> execute)
  │     ├── A2 Live Perception Service (player model/identity, health, wanted, wallet type, vehicle, weather/time, nearby world)
  │     └── A3 Ped Variation & Component Bounds Inspector (live drawable/texture/palette queries per active model)
  │
  ├── [BRANCH B: Installed-Game Intelligence (DWE-GTA-Research Bridge)]
  │     ├── B1 Wire rage-cli (rage.exe) archive index + DLC load-order resolver -> DWE Asset Catalog schema
  │     ├── B2 Blind visual contact sheet pipeline + AI semantic descriptions with confidence & provenance
  │     ├── B3 Semantic candidate discovery strictly as FALLBACK when live validation fails (or for descriptive queries)
  │     └── B4 Ped/vehicle/clothing metadata ingestion (PedMetadataExtractor + DurtyFree/NativeDB reference dumps)
  │
  ├── [BRANCH C: Typed Capability Providers (World Control Operations)]
  │     ├── C1 Capability Provider Interface & Dynamic Discovery Registry (capabilities != asset whitelist)
  │     ├── C2 World Environment & Time (`change_world_environment`: weather, time, traffic/ped density)
  │     ├── C3 Entity & Interior Primitives (`spawn_entity`, `load_interior`, cleanup via RealizationScope)
  │     ├── C4 Vehicle Control & Customization (`customize_vehicle`: mods, liveries, colors, performance, readback)
  │     ├── C5 Player Appearance (`set_player_appearance`: Story protagonists vs. Freemode head-blend/overlay/outfit)
  │     ├── C6 Player Money / Wallet (`set_player_money`: SP0/1/2 stats vs. freemode .asi hook or honest rejection)
  │     └── C7 NPC Behavior & Factions (`create_faction`, `assign_npc_behavior`, relationship groups, territories)
  │
  ├── [BRANCH D: AI Intent, Planning & Scene-as-Composition]
  │     ├── D1 Capability-driven Intent Planner (discovers available providers dynamically)
  │     ├── D2 Convert CREATE_SCENE / BUILD_ENVIRONMENT into a multi-step capability composition plan
  │     └── D3 Multi-turn reconciliation & partial-failure compensation (rollback or report exact state)
  │
  └── [BRANCH E: Developer Workbench & Content Authoring (Isolated Lanes)]
        ├── E1 Experimental Native Workbench (dev-only NativeDB search, signature inspection, sandboxed test -> graduate to C*)
        └── E2 Separate Content-Authoring Pipeline (`ragekit` Gen9 RAGE resource creation/packaging — never mixed with live spawning)
```

---

## 2. Growth Rules (How Branches Grow Without Rotting)

1. **Trunk before Canopy:** Do not build Branch D (capability-composed scenes) on top of raw `Function.Call` hacks or unverified `OnTick` blocks. Trunk T1.2 + T1.3 and Branch A1 must hold first.
2. **One Capability = One Well-Bounded Provider:** New capabilities must NOT be dumped into `LocalWorldSynthesizer.cs`, `DynamicWorldEngineScript.cs`, or `EngineCore.cs`. Every new file should stay `< 400` LOC (Green) per `AUDIT_BOOK.md`.
3. **Never Regress Existing Tests or Reload Contract:** All 32 test suites in `run_tests.bat` and `Verify-DWE-ReloadReady.ps1` must stay green.
4. **Honest Status Markers:**
   - `[DONE]` — Implemented, readback-verified, tests passing, reported in `docs/reports/`.
   - `[IN PROGRESS]` — Active branch with partial implementation.
   - `[BLOCKED]` — Waiting on runtime/native/research validation (explain exact gap).
   - `[DRIFT]` — Code diverged from architecture; requires Overlord review.

### Current Branch Status Tracker
- `T1.1` Repo hygiene & baseline: `[IN PROGRESS]`
- `T1.2` Async gateway & tick budget: `[IN PROGRESS]` (`GameThreadGate` & `NativeFiberCoordinator` exist; unified operation queue pending)
- `T1.3` Operation result & readback contract: `[NOT STARTED]`
- `T1.4` Monolith decomposition: `[NOT STARTED]` (9 God Objects currently detected)
- `A1` Runtime-first model resolution: `[NOT STARTED]` (`EngramResolver` still static-first)
- `A2`–`A3` Live perception & ped bounds: `[PARTIAL]` (spatial perception exists; player identity/clothing/wallet perception missing)
- `B1`–`B4` Offline `DWE-GTA-Research` bridge: `[IN PROGRESS]` (research tools exist in `DWE-GTA-Research`, integration contract pending)
- `C1`–`C7` Typed capability providers: `[NOT STARTED]`
- `D1`–`D3` Capability planner & scene composition: `[NOT STARTED]`
- `E1`–`E2` Native workbench & content pipeline: `[NOT STARTED]`
