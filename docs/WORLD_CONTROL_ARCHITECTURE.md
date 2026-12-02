# DWE World-Control Architecture & Design North Star

> **Core Premise:** Dynamic World Engine (DWE) is an **AI-operated GTA V world-control framework** (supporting GTA V Legacy & Enhanced), not merely a scene generator with a hardcoded asset list. GTA V provides the simulation, rendering, physics, assets, and underlying mechanics; DWE provides the intelligence, orchestration, abstraction, typed capabilities, and runtime verification to operate it safely.

---

## 1. The Four Engineering Problems

1. **Understanding GTA** — What assets, mechanics, systems, and capabilities exist in this specific installation?
2. **Understanding Intent** — What does the player want, and how does that translate into a safe plan of operations inside GTA?
3. **Controlling GTA** — How do we safely mutate and verify the live game state?
4. **Extending GTA** — How do we author and load new content/capabilities that the base game does not already expose? *(Fundamentally separate from spawning/operating existing game content.)*

---

## 2. Two Distinct Intelligence Layers (Never Conflate Them)

### A. Installed-Game Intelligence (Offline / Off-Thread)
Operates against GTA's files on disk (not the live player session) using tools in `DWE-GTA-Research` (`rage-cli` / `rage.exe`, `ragekit`, `PedMetadataExtractor`, etc.):
- Scan nested RPF archives and resolve DLC load order (which archive version wins).
- Extract model/texture/archetype/collision/interior metadata and component structures (vehicles, peds, clothing variations).
- Generate blind visual contact sheets, render multi-angle views of unknown models, and attach AI visual descriptions with confidence and provenance so unknown props become searchable without hardcoding C# entries.

**Critical Rule:** *An asset index is NOT proof that an asset can load in the current game session.* Archives may hold assets that are unmounted, overridden in DLC load order, missing dependencies, or incompatible with the current context.

### B. Live-Game Intelligence (Runtime via SHVDNE / Natives)
Operates against the running GTA V engine:
- Verify whether a model actually exists in the active session (`IS_MODEL_IN_CDIMAGE`), query its entity type (ped/vehicle/object), request and confirm streaming load, inspect actual dimensions and available ped variations, and inspect live player/world state (protagonist vs. freemode ped, health, wanted level, money, weather, time, vehicle).
- **Runtime-First Resolution Rule (Avoiding the `EngramResolver` Mistake):**
  Never require an exact identifier to exist in DWE's static catalogue first. When the AI proposes an identifier:
  1. Preserve the original identifier.
  2. Hash and validate it in the live game.
  3. Establish its entity type.
  4. Request streaming and confirm whether it loads.
  5. Obtain physical metadata (dimensions, variations) where possible.
  6. Execute if feasible.
  **Only when runtime validation fails** should semantic candidate discovery (installed-game index / visual catalog) be invoked as fallback.

---

## 3. Four-Plane Architecture

```
INTELLIGENCE PLANE
├── AI Intent & Planning        Understands requests, gathers context, builds operation plans
├── Game Knowledge (Offline)    rage-cli, ragekit, RPF index, model/ped metadata, visual descriptions
└── Live Perception (Runtime)   Player state, entity state, model validation, variations, world state

OPERATION LAYER
├── Extensible Capability Providers
│   Player · Entities · Vehicles · NPCs · Factions · Environment · Stats · Missions · Content
│   (Each publishes typed operations, preconditions, constraints, and verification rules.)
├── Runtime Execution Gateway
│   SHVDNE adapters, native calls, streaming queues, isolated build-specific extensions
└── Execution Evidence & Reconciliation
    Read back actual game state, verify effects, record partial failures, compensate/rollback

SEPARATE CONTENT-AUTHORING PIPELINE
└── RAGE resource creation (ragekit), model/clothing/interior authoring, mod packaging & reload.
    Connected to DWE, never confused with live spawning.
```

### Key Architectural Distinctions
- **Capability Registry != Asset Whitelist:** DWE maintains a registry of *operations* it knows how to execute safely, NOT a whitelist of allowed GTA models. New Rockstar/DLC models require zero C# code changes; new *game systems* are integrated as new capability providers without rewriting the planner.
- **Scenes Are Compositions of Operations:** `CREATE_SCENE` is not a separate silo of intelligence—it is a composite plan combining smaller typed capabilities (location discovery, asset discovery/validation, entity spawning, faction relationships, NPC behaviors, clothing/weapons, physical verification).

---

## 4. Native Access Policy: Two Tiers

**Never expose ~6,700 raw GTA natives as the AI's primary interface.** Raw native calls with LLM-guessed argument types or signatures cause crashes and corrupt game state (Rockstar also changes native requirements across updates).

1. **Production Capabilities (Primary AI Interface):**
   Typed, precondition-checked, readback-verified operations such as:
   - `set_player_appearance`
   - `set_player_money`
   - `spawn_entity`
   - `customize_vehicle`
   - `create_faction`
   - `assign_npc_behavior`
   - `change_world_environment`
   - `load_interior`
2. **Experimental Native Workbench (Developer-Facing Only):**
   Search NativeDB, inspect signatures, test unfamiliar natives, observe effects, and graduate proven patterns into typed Production Capabilities. Raw native calls must never silently become trusted AI actions.

---

## 5. Operation Lifecycle & Verification Contract

Every request follows a disciplined lifecycle:
1. **Inspect** live context (e.g., current player model, vehicle, environment).
2. **Discover** compatible assets/variations (visual/semantic metadata + runtime availability).
3. **Validate** preconditions & compatibility (e.g., drawable/texture bounds for the active ped).
4. **Plan** typed operations.
5. **Execute** on the authorized SHVDN script thread (`OnTick` / tick fiber).
6. **Read Back & Reconcile** actual game state (do not assume native return == success).
7. **Report** honest outcome status:

| Status | Meaning |
| :--- | :--- |
| `Verified` | Requested effect observed via live readback |
| `Partial` | Some requested effects succeeded, others failed/skipped |
| `Rejected` | Preconditions were not satisfied (nothing mutated) |
| `Failed` | Execution failed |
| `Compensated` | Failed operation was reversed or restored |
| `Unverified` | Execution attempted, effect could not be confirmed |

### Domain-Specific Pitfalls to Prevent
- **Clothing & Appearance:** `SET_PED_COMPONENT_VARIATION` IDs (component, drawable, texture, palette) are **model-dependent**. Query available drawables/textures on the active ped first, resolve semantic descriptions to compatible IDs, apply, and read back failures. Freemode peds (head blend, overlays, tattoos, hair) differ from Story protagonists and have properties without standard readback natives.
- **Money / Wallet:** Story protagonists (Michael/Franklin/Trevor) map to `SP0_TOTAL_CASH` / `SP1_TOTAL_CASH` / `SP2_TOTAL_CASH` via `Player.Money`. Custom/freemode characters do NOT work through `Player.Money` and require a native `.asi` stat-hook shim for shop charges; if unsupported in the active runtime, reject/report honestly rather than faking it.
- **Threading & Tick Budget:** Heavy work (LLM inference, RPF scanning, visual indexing, semantic search) runs off-thread. Only bounded, queued mutations run on SHVDNE's dedicated script thread (staying within the tick budget; note SHVDNE warns that scripts assuming the main game-process thread can be incompatible).

---

## 6. External Reference Projects & Boundaries

| Project | Role in DWE | Boundary / Caveat |
| :--- | :--- | :--- |
| `VIRUXE/rage-cli` | Primary asset-discovery & visual-cataloguing reference (RPF, DLC order, rendering, MCP) | Index != runtime loadability |
| `RatPrez/ragekit` | C++20 RAGE Gen9 (Enhanced) read/write library (`DWE-GTA-Research/ragekit`) | File round-trip tests != in-game verification |
| `dexyfex/CodeWalker` | Reference & inspection tool for GTA data structures | Legacy format code; don't assume direct Enhanced runtime fit |
| `TabbedScamper/GTAV-CLAUDE-MCP` | Live Story Mode socket/MCP bridge reference | Do not adopt generic raw-native invocation as primary AI API |
| `KernelPryanic/FreemodeIdentity` | Appearance, face features, persistence, and freemode wallet case study | Documents native/readback limits & `.asi` hook requirement |
| `MAFINS/MenyooSP` | Examples of Story Mode player/vehicle/NPC/world natives | **Archived & GPL-licensed** — study techniques only, do NOT copy GPL code |
| `ScriptHookVDotNetEnhanced` | Target C# runtime for Legacy & Enhanced (`ScriptHookVDotNet3.dll`) | Strict script-thread execution constraints |
| `2FAST4UBM/gta-copilot` | Background-to-script-thread request queue pattern | Do not adopt its small action whitelist |
| `alloc8or` NativeDB & `DurtyFree` dumps | Native signatures & structured game data references | Cross-check against target game build |
