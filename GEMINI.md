# Dynamic World Engine (DWE) — Project Instructions & Guardrails

Read this carefully before making architectural decisions, adding capabilities, or writing code in this repository.

## 1. What We Are Building (The North Star)
DWE is an **AI-operated GTA V world-control platform** (supporting Legacy and Enhanced), **not** just a scene generator with a hardcoded asset list.
- **GTA V** provides the simulation, rendering, physics, assets, and underlying mechanics.
- **DWE** provides the intelligence, orchestration, typed capability abstractions, runtime execution gateway, and live state verification.
- **Scenes are just compositions of capabilities** (e.g., `CREATE_SCENE` combines location lookup, asset discovery/validation, entity spawning, faction setup, NPC behaviors, outfits/weapons, and physical verification). Do **not** isolate scenes as a separate silo of intelligence; build reusable capabilities for player state, appearance, money, vehicles, entities, NPCs, factions, weather/time, interiors, and world events.

Full blueprint: `docs/WORLD_CONTROL_ARCHITECTURE.md`.
Growth roadmap: `docs/PROJECT_GROWTH_TREE.md`.
Team & oversight charter: `docs/COMPANY_CHARTER.md`.
Related local research repo: `c:\Users\melod\Documents\DWE-GTA-Research` (`rage.exe`, `ragekit`, `PedMetadataExtractor`, `PedRuntimeProbe`, `candidate-assets/`, `ped-metadata/`).

## 1B. Mandatory Change Reporting & Anti-Drift Oversight (`docs/reports/`)
- **Every agent doing substantial work** (new files, >~30 lines changed, architecture/native/build changes, or `DWE-GTA-Research` integration) **MUST** write a report in `docs/reports/YYYY-MM-DD_HHMM_<topic>.md` following `docs/reports/TEMPLATE.md`.
- Reports MUST include the **Architectural Alignment & Deviation Check** (flagging any raw natives, static whitelists, God Object growth, missing readbacks, or Growth Tree deviations) and **honest test/in-game verification status**.
- **Overlord Audit:** Run `python tools/overlord_check.py` during architectural reviews to verify git changes, God Objects, raw `Function.Call` spread, and unreported modifications.

---

## 2. Two Intelligence Layers (Never Conflate Them)
1. **Installed-Game Intelligence (Offline / Off-Thread):**
   - Scans game archives (nested RPF, DLC load order), extracts ped/vehicle/prop/clothing metadata, inspects dimensions/collisions, renders blind visual contact sheets, and attaches AI descriptions with confidence and provenance (`rage-cli` / `ragekit` / `DWE-GTA-Research`).
   - **Rule:** *An archive index is NOT proof an asset can load in the active game session.*
2. **Live-Game Intelligence (Runtime via SHVDNE / Natives):**
   - Queries the running engine (`IS_MODEL_IN_CDIMAGE`, model-type checks, streaming load, live dimensions, ped component bounds, active identity, world state).
   - **Runtime-First Resolution Rule (Never repeat the `EngramResolver` mistake):**
     Do **not** gate unfamiliar model identifiers behind a static catalogue or whitelist. When the AI proposes an identifier:
     1. Preserve the original identifier.
     2. Hash and validate it in the live game.
     3. Establish its entity type (ped, vehicle, object).
     4. Request streaming and verify it actually loads.
     5. Inspect physical metadata / variations where possible.
     6. Execute if feasible.
     **Only if runtime validation fails** should semantic candidate discovery (installed index / visual descriptions) run as a fallback.

---

## 3. Non-Negotiable Rules ("How Not To Fuck Up Things")

### A. Never Expose 6,700 Raw Natives as the AI's Primary Interface
- LLMs guessing native names, hashes, or argument layouts cause crashes and corrupt game state (Rockstar also changes native arguments between builds).
- **Production Capabilities (Primary AI Layer):** Typed, precondition-checked, readback-verified operations (`set_player_appearance`, `set_player_money`, `spawn_entity`, `customize_vehicle`, `create_faction`, `assign_npc_behavior`, `change_world_environment`, `load_interior`, etc.).
- **Experimental Native Workbench (Developer-Facing Only):** NativeDB search/inspection/testing for discovering and graduating new capabilities. Raw native calls must never silently become trusted AI actions.

### B. Capability Registry != Asset Whitelist
- **Content extensibility:** New Rockstar/DLC models must work through asset discovery + live runtime validation with **zero C# source changes**.
- **Behavioural extensibility:** New game systems (e.g., factions, vehicle mods, appearance) are added as modular capability providers discovered by the planner—do not hardcode everything into one monolithic class or `LocalWorldSynthesizer`.

### C. Respect Identity- and Model-Dependent Game Mechanics
- **Clothing & Appearance:** `SET_PED_COMPONENT_VARIATION` drawable/texture/palette IDs are **model-dependent**. Always inspect the active player ped first, query available drawable/texture counts (`GetNumberOfPedDrawableVariations`, etc.), map semantic intent to compatible components, apply, and read back what succeeded vs. failed. Be aware of freemode head-blend/overlay/tattoo readback limits documented by `FreemodeIdentity`.
- **Money / Wallet:** Story protagonists (Michael/Franklin/Trevor) use `SP0_TOTAL_CASH` / `SP1_TOTAL_CASH` / `SP2_TOTAL_CASH` (`Player.Money`). Custom/freemode peds do **not** work via `Player.Money` and require a native `.asi` stat-hook shim for shop charges; if unsupported in the active runtime, **reject/report clearly** instead of faking success.

### D. Threading, Async Lifecycle & Tick Budget (SHVDNE)
- **Zero native GTA calls off the authorized SHVDN script thread** (`OnTick` / tick fiber). Note SHVDNE warns that scripts assuming the actual game-process main thread can be incompatible.
- Keep `OnTick` fast (**<= 2.0 ms** average per `AUDIT_BOOK.md`). Run slow work (LLM calls, RPF archive scanning, visual rendering/indexing, semantic retrieval) off-thread and pass bounded work requests to the runtime execution gateway.
- **Never treat "native didn't throw" as success.** Models stream asynchronously, player-model swaps invalidate entity handles, and the game can overwrite values on the next tick.
- Every operation must follow: **Inspect -> Discover -> Validate -> Plan -> Execute (script thread) -> Read Back & Reconcile**, reporting an honest status: `Verified`, `Partial`, `Rejected`, `Failed`, `Compensated`, or `Unverified`.

### E. Live Control vs. Content Authoring
- Spawning/manipulating existing game assets (live runtime) and authoring/packaging new RAGE resources (models/clothes/interiors via `ragekit`) are **separate pipelines**. Never conflate them.

### F. Existing Codebase & Reload Contracts (Do Not Regress)
- **Runtime Reload (`RUNTIME_RELOAD_CONTRACT.md`):** Target runtime is GTA V Enhanced (`ScriptHookVDotNet3.dll`). Never claim `Insert` reload works unless `DynamicWorldEngine.dll` is built against the exact installed `ScriptHookVDotNet3` assembly and validated in-game.
- **Audit Invariants (`AUDIT_BOOK.md`):**
  - Dependencies flow **downward only** (Transport -> Commands -> Planning/Spatial -> Persistence -> Native Runtime).
  - **Zero File I/O** in pure planners, geometry math, or `ActionParser` (File I/O stays in `Database/` and `Bridge/`).
  - **No state commits inside parsers** (`ActionParser` stays pure DTO transformation/validation).
  - Track spawned entity handles for cleanup/rollback (`RealizationScope`) and route blips through `BlipManager`.
  - Keep classes small and single-responsibility (avoid growing existing God Objects like `LocalWorldSynthesizer.cs`, `SpatialAssetRegistry.cs`, `DynamicWorldEngineScript.cs`).

### G. External Reference Boundaries
- `VIRUXE/rage-cli`: Asset indexing, DLC load order, model rendering, visual AI cataloguing (installed-game layer).
- `RatPrez/ragekit`: C++20 Gen9/Enhanced RAGE reader/writer (`DWE-GTA-Research/ragekit`); remember file round-trip tests != in-game validation.
- `dexyfex/CodeWalker`: Data-structure reference & inspection; do not assume legacy formats are Enhanced-safe at runtime.
- `TabbedScamper/GTAV-CLAUDE-MCP`: Live bridge pattern reference; do not make raw generic native calls the primary AI interface.
- `KernelPryanic/FreemodeIdentity`: Reference for persistent appearance & freemode wallet constraints.
- `MAFINS/MenyooSP`: **GPL-licensed & archived** — study native techniques only; **never copy GPL code into DWE**.
- `2FAST4UBM/gta-copilot`: Background-queue-to-script-thread pattern reference (ignore its tiny action whitelist).
