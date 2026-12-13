# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# Farm Fury: Arcade

A Pac-Man-style maze arcade game set in the Farm Fury universe. Farm animals navigate
farm-themed mazes at night, collecting crops while evading (or chasing) Harvest Robots. See
`FarmFury_Arcade_GDD.md` (repo root — a Markdown conversion of `FarmFury_Arcade_GDD_v2.docx`,
currently v2.4) for the full game design document — this file only covers what's needed to work in
the Unity project itself. The original `.docx` is kept alongside this project at
`C:\Users\Personel\Desktop\`, not in this repo; the in-repo `.md` is the one to read and edit going
forward. **v2 (2026-08-26) supersedes v1** — v1 (2026-07-26) had drifted significantly
from the shipped build (wrong maze dimensions, wrong ability cooldowns/effects, wrong coin economy,
cosmetics pricing, HUD layout, tech stack, and was missing the 3 purchase-gated worlds and their
monetisation entirely); v2 was rewritten section-by-section against actual current behaviour, added
a Post-Launch Roadmap (never-built items, explicitly not implied as coming soon) and a Marketing
Plan section, and notes the original Farm Fury project (physics-destruction, separate repo,
`farmfury.git`, own CLAUDE.md at `Desktop/FarmFury/`) as shelved. Don't confuse that project's own
GDD (`FarmFury_GDD_v2.docx`, describing a launcher/physics game) with this project's
`FarmFury_Arcade_GDD_v2.docx`/`FarmFury_Arcade_GDD.md` — same "v2" suffix, unrelated documents.
**v2.4 (2026-09-18)** was a full codebase-alignment audit that found real drift (a renamed/reworked
ability, a level-range off-by-one, an undocumented cosmetics category, a stale IAP product count,
among others) — see that document's own Version History for the full list. **Keep it in sync going
forward** — see the rule immediately below.

## Keeping the GDD in sync

`FarmFury_Arcade_GDD.md` drifted from the shipped build between v2.0 and v2.4 specifically because
changes landed in code without a matching doc update — the v2.4 audit had to re-derive 9 sections
from scratch against source files rather than trusting the existing text. Don't let that happen
again: **whenever a change touches a system the GDD documents — a character/ability's effect or
numbers, a robot's behaviour, a combo, monetisation (IAP products/prices/coin costs), level
structure/counts, a UI screen's layout/navigation, or the tech stack — update the corresponding GDD
section in the same commit**, and append a one-line entry to the GDD's own Document Version History
describing what changed and why, in the same terse, factual style as the existing v2.0–v2.4 entries
(no marketing language, explicit "not built yet" honesty, no filled-in gaps). A version bump isn't
required for every edit — only bump the version number (and the header line) when a batch of changes
is substantial enough to warrant one; small corrections can just add a dated bullet to the current
version's own history entry, matching how v2.1–v2.3 were used for smaller sync passes. If you're
unsure whether a change is GDD-relevant, err on the side of a one-line update — a stale line is
exactly what caused the v2.4 audit to be necessary.

## Stack

- **Engine:** Unity 6000.5.0f1 (Unity 6). The GDD specifies Unity 2022 LTS, but only Unity 6 was
  installed when this project was scaffolded; package versions were taken from Unity's own
  bundled 2D template for this exact editor build to guarantee compatibility. Revisit if the
  team standardizes on 2022 LTS later.
- **Render pipeline:** Universal Render Pipeline (URP), 2D Renderer, `Assets/Settings/`.
- **Input:** Input System package exclusively (`activeInputHandler = 1`) — no legacy
  `UnityEngine.Input` calls anywhere; use `UnityEngine.InputSystem` APIs (`Keyboard.current`,
  `Pointer.current`, etc.).
- **Architecture:** single scene (`Assets/_Project/Scenes/Game.unity`), data-driven levels via
  ScriptableObjects. No per-level scenes — `GameManager.LoadLevel(int)` swaps content in place.

## Folder structure

```
Assets/_Project/
  Scripts/
    Core/        Managers (GameManager, DataManager, SaveManager, ScoreManager,
                  SceneController, TileMapRenderer, PowerPelletManager, ChaseScoreManager,
                  CharacterManager, ComboSystem, UnlockManager, SceneTransitionManager,
                  AudioManager, DailyChallengeManager, LeaderboardManager), GameState enum,
                  Phase1Test/Phase2Test/Phase3Test/Phase4Test/Phase5Test
    Data/        ScriptableObject definitions + enums (LevelData, CharacterData, RobotData,
                  ChallengeType, ...)
    Gameplay/    Movement, input, collectibles, warp tunnels, animation, PlayerHealth,
                  CharacterBase, WaterTile
    Enemies/     Robot AI: RobotBase + 6 subclasses, RobotAI, RobotSpawner, RobotVisual, RobotState
    Abilities/   AbilityBase + 8 character abilities, EggHazard, ShockwaveEffect, WoollyClone
    UI/          Real uGUI screen controllers (Phase 5) — see "Screens & scene flow" below.
    Utilities/   Singleton<T>, PlaceholderSprite, CameraShake
    Editor/      Phase1-5ProjectBuilder, ArtWiringBuilder, UIBuilderHelpers (see below)
  ScriptableObjects/Resources/{Levels,Characters,Robots}   ScriptableObject assets
  Prefabs/{Characters,Robots,Blocks,Abilities,UI}
  Sprites/{Characters,Robots,Environment,UI}, Audio/{Music,SFX}   real art and audio landed here
                                                              (see "Art status" below)
  Resources/TMP Settings.asset, TextMesh Pro/Resources/     TMP essentials (see "TextMeshPro
                                                              bootstrap" below)
  Scenes/Game.unity
```

`Tools/maze-designer.html` (repo root, sibling of `Assets/`) — a standalone web page, not a Unity
asset, for hand-designing maze layouts; see the `Phase2ProjectBuilder`/`BuildLevelData01` entry
under "Editor tooling" below for how its export feeds into `LevelData_01`.

**Why `ScriptableObjects/Resources/...` and not just `ScriptableObjects/...`:** `DataManager`
loads all level/character/robot data via `Resources.LoadAll<T>`, which requires the assets to
live under a folder literally named `Resources` (a build-time requirement, not just an Editor
one). If build size ever becomes a concern, swap `Resources.LoadAll` for Addressables inside
`DataManager` — its public API (`GetLevelData`, `GetCharacterData`, `GetRobotData`) doesn't need
to change either way.

## Architecture

### Managers (`Scripts/Core`)

All singletons live on one `GameManagers` GameObject in `Game.unity` so they persist for the
life of the app: `GameManager`, `DataManager`, `SaveManager`, `ScoreManager`. `SceneController`
and `TileMapRenderer` are also on that GameObject but aren't singletons (nothing needs to reach
them by static reference — `GameManager` fetches `SceneController` via `GetComponent` in `Awake`).

- **GameManager** — current `GameState`/level/character, crops-remaining tracking, delegates
  score to `ScoreManager` (its own `AddScore`/`GetCurrentScore` just forward to it). `EndLevel(true)`
  also triggers `UnlockManager.CheckUnlocksOnLevelComplete`. **A maze isn't endless**: `GameManager.
  MaxRespawns` (3) caps how many times the player can die in one maze — `NotifyPlayerDeath()`
  increments `DeathCountThisMaze` and, once it exceeds the cap (the 4th death), **no longer ends
  the run immediately** (see "Monetisation" below) — it raises `OnReviveOffered` and returns
  `false`, and `PlayerHealth.DeathSequence` waits on `ReviveDecisionPending` before deciding
  whether to respawn (if the player paid to revive) or skip the respawn and leave the character
  faded out (if they declined/couldn't afford it — `EndLevel(false)` fires from `DeclineRevive`
  in that case, same end state as before this feature existed). `GameManager.
  LevelTimeLimitSeconds` (120) is checked every `Update()` — once `GetElapsedSeconds()` reaches it
  while `Playing`, `EndLevel(false)` fires directly (no revive offer for a timeout, only for the
  respawn cap). Either path sets `GameState.LevelFailed`, which `GameplayHUD`'s state-watcher
  reacts to by showing `LevelFailedScreen` ("Try Again" — see its own section under Screens
  below). `GameplayHUD`'s timer text now **counts down** from `LevelTimeLimitSeconds`
  (`RefreshTimerText`) instead of counting up elapsed time. In the last `TimerWarningThresholdSeconds`
  (15s) it also pulses red (`Color.Lerp` between the normal colour and `TimerWarningColor` on a
  sine wave, same "pulse" convention `GameplayHUD`'s ability-ready flash already used) — added per
  feedback that the timeout ending a run felt "random" with no warning; the countdown text alone
  was easy to miss while focused on the maze.
- **DataManager** — loads all ScriptableObject data at startup via `Resources.LoadAll`.
- **SaveManager** — PlayerPrefs-backed persistence (highest level, coins, star ratings, character
  unlocks). Cluck and Bessie auto-unlock on first run (starter characters per the GDD).
- **ScoreManager** — per-maze and lifetime score, `OnScoreChanged` event, combo multiplier slot
  (always 1 — this is a score multiplier slot, unrelated to Phase 4's character-swap `ComboSystem`).
- **TileMapRenderer** — reads `LevelData.MazeLayout`, instantiates the tile-id-appropriate
  prefab per cell, exposes `GridToWorld`/`WorldToGrid`/`IsWalkable`/`ClearMaze`, plus Phase 4's
  `SetTemporaryWalkable`/`GetWallAt`/`DestroyWallAt` (see Abilities below).
- **SceneController** — delegates maze rendering to `TileMapRenderer`, player spawning to
  `CharacterManager.SpawnInitialCharacter`, and robot spawning to `RobotSpawner`.
  `LoadLevelContent` spawns whichever `CharacterManager.ActiveCharacter` the player last swapped
  to, not a hardcoded Cluck — `CharacterManager` is a singleton that persists for the app's
  lifetime, so `ActiveCharacter` already survives `ClearActiveCharacter()` destroying the previous
  level's GameObject; `LoadLevelContent` previously ignored that and always respawned Cluck,
  silently reverting any swap on every level load/retry. Still defaults to Cluck (the enum's first
  value) the very first time a level is ever loaded in a session, since there's no prior swap yet.
- **CharacterManager** (Phase 4) — owns all character spawning/swapping; see Characters & Abilities.
- **ComboSystem** (Phase 4) — the 8 character-swap combos; see Characters & Abilities.
- **UnlockManager** (Phase 4) — checks `CharacterData.unlockLevel` against mazes-completed on
  level complete and unlocks via `SaveManager`.

### Data-driven levels (`Scripts/Data`)

`LevelData`, `CharacterData`, `RobotData` are ScriptableObjects. The maze grid is the single
source of truth for what's on each cell — tile ids follow this convention:

| id | meaning |
|---|---|
| 0 | empty ground (walkable) |
| 1 | wall (blocks movement) |
| 2 | crop kernel spawn point |
| 3 | vegetable spawn point |
| 4 | power pellet spawn point |
| 5 | warp tunnel edge |
| 6 | robot factory (walkable, decorative until robot AI exists) |
| 7 | player start (walkable, decorative — `LevelData.playerStartPosition` is the actual spawn source) |
| 8 | water (blocks everyone except a character with `CharacterData.canCrossWater` — Ducky) |

`LevelData.waterTeleportRows` pairs id-8 tiles per row, same convention as `warpTunnelRows`, but
walking onto water is **not** an automatic teleport — see Characters & Abilities (SkipShotAbility).

**Per-world art (`TileMapRenderer.MazeArtSet`):** wall/ground/warp-tunnel prefabs, the gameplay
backdrop, crop prefabs, and the power-pellet sprite all used to be single fields shared globally
across every level — fine when only CornField existed, wrong once World 2 (VegPatch) needed its
own look. `TileMapRenderer` now holds a `List<MazeArtSet>` keyed by `MazeType`, resolved per
`RenderMaze` call via `ResolveArtSet` (falls back to index 0 — always CornField — if a `MazeType`
has no entry yet, e.g. an authored-but-unwired World 3). `Phase2ProjectBuilder.WireScene` builds
the full list; `ArtWiringBuilder.SetBackdropSprite`/`SetPelletSprite` mutate individual entries
afterward once art is uploaded, adding a bare entry if needed rather than requiring the whole list
rebuilt. `groundPrefab` is shared across both current worlds (`Ground_CornField`'s soil reads fine
for a vegetable patch too — no dedicated VegPatch ground art exists).

Two other per-world behaviors live on `MazeArtSet`:
- **`bonusPickupPrefab`/`bonusPickupCount`** — the per-world THEMED bonus, extra pickups scattered
  on random walkable cells on top of whatever else is already there, not tied to any grid tile id
  (Orchard's cherry, Wheat's grain sack, both x10; CornField and VegPatch have none of their own).
  Collected via `CropCollector` but deliberately does **not** call `GameManager.
  NotifyCropCollected` — it's bonus, invisible to `LevelData.totalCropsRequired`, and never blocks
  level completion. **Separate from the coin** below — `TileMapRenderer.SpawnScatteredPickups` is
  a shared helper `RenderMaze` calls twice per maze (once for this field, once for the coin), so a
  maze can carry both independently. `SpawnScatteredPickups` excludes crop/vegetable/power-pellet
  cells (tile ids 2-4), warp tunnel cells (tile id 5), AND water cells (tile id 8, added 2026-08-21)
  from its candidate list — a bonus pickup landing on the same cell as a crop/pellet tile used to
  visually double up (worse once Orchard's crop-apple sprite was enlarged to match the power
  pellet's scale — see the crop/pellet scale note under "Per-world art" below — since the larger
  apple would swallow a smaller bonus cherry sharing its cell), one on a warp tile read as oddly
  placed and risked being collected before the player could even see it, and one on a water tile was
  only ever collectible when Ducky (the only character `IsWalkable` lets onto water — see
  `CharacterData.canCrossWater`) happened to be the active character in that maze — caught via
  direct feedback ("placing a coin, pellet or the like on a water tile... cannot be collected
  without being Ducky"). Required crops/pellets/vegetables were never at risk of this — a cell only
  ever holds one tile id, and water tiles are carved from wall cells, never crop/pellet cells — this
  only ever affected the optional Cherry/Grain Sack/coin scatter.
- **`TileMapRenderer.universalCoinPrefab`/`coinsPerMaze`** — NOT part of `MazeArtSet`, a single
  scene-level field spawned on every maze regardless of world, guaranteeing a `Pickup_Coin` exists
  on every level. Used to be CornField's own `MazeArtSet.bonusPickupPrefab` entry instead (the only
  world with one — VegPatch had no bonus pickup configured at all, Orchard/Wheat's bonus slot was
  already spoken for), which meant only CornField's 25 levels ever spawned a coin; caught and fixed
  per feedback that every level should have one. CornField's own `bonusPickupPrefab` entry was
  removed from `Phase2ProjectBuilder.WireScene`'s `MazeArtSet` list once this was added (it was also
  `Pickup_Coin`), so CornField levels still get exactly one coin, not two.
- **`useRandomVegetableQuota`/`vegetableQuota`** — VegPatch-only: ignores the grid's own tile-id-2-
  vs-3 split and instead randomly picks `vegetableQuota` (10) of the maze's crop-eligible cells to
  render as the vegetable (cabbage) prefab, the rest as the kernel (carrot) prefab. Guarantees an
  exact cabbage count per level regardless of how a level was hand-drawn or generated;
  `totalCropsRequired` is unaffected since it's the same total pickup count either way.

**Only ONE power pellet spawns per maze now (2026-08-23)** — a maze's `LevelData` can carry several
tile-id-4 "power pellet spawn point" cells, but `TileMapRenderer._powerPelletsSpawned` caps actual
spawning to the FIRST one encountered while scanning the grid; every other tile-id-4 cell renders as
plain ground with no pickup. Reported via a gameplay screenshot showing two separate pellets on one
Orchard maze, both granting the "kill robots" power — this used to only cap the "rare" (non-
Sunflower) TIER to 1 while every tile-id-4 cell still spawned SOME functioning pellet (Sunflower if
not the rare one). `ConfigurePelletTier` (called once now, not per-pellet) always treats this sole
pellet as the special one: `RollPelletTier` still varies GoldenWheat vs. Rainbow for
`PowerPelletManager.GetDuration` variety, but a Sunflower roll is bumped up to GoldenWheat since
there's no "common" tier to distinguish it from anymore. Visual is `MazeArtSet.pelletSprite`
(**one single sprite per world** — sunflower-glow for CornField, apple for VegPatch — rather than
the old 3-way Sunflower/GoldenWheat/Rainbow visual split) unless that world has a dedicated
`rarePelletSprite`, which now always wins since every pellet IS the rare one.

**Real bug found and fixed (2026-08-27): a level with more than one power-pellet spawn point in
its grid could never be completed.** `Phase2ProjectBuilder.BuildLevel` computed
`LevelData.totalCropsRequired = kernels + vegetables + pellets`, counting every tile-id-4 cell in
the grid uncapped — but per the paragraph above, only the FIRST one ever actually spawns a real,
collectible `PowerPelletPickup`. `GameManager._cropsRemaining` (seeded from `totalCropsRequired`)
could therefore never reach zero on any maze with 2+ pellet cells, so `NotifyCropCollected` never
fired `EndLevel(true)` no matter how much of the board was cleared — reported via a playtest on
`LevelData_51` ("The Orchard - 01"), which does have two. `BuildLevel` now caps the count to
`kernels + vegetables + Mathf.Min(pellets, 1)`, matching what actually spawns at runtime. Fixing
the 175 already-baked `LevelData` assets didn't need a full `Phase2ProjectBuilder.BuildAll` rerun
(which would also reset `robotSpawns` back to empty, per the gotcha below) — `SceneCleanupBuilder`
gained a one-off, non-destructive tool for this instead: `Farm Fury Arcade > Debug > Fix Level Crop
Counts (Power Pellet Cap)` recomputes only `totalCropsRequired` on every `LevelData` asset directly
from its own grid, leaving `robotSpawns`/art/`mazeLayoutFlat` untouched. Safe to re-run.

Crop/vegetable/pellet/warp-tunnel positions are **not** stored as separate arrays — an earlier
pass had `CropPlacement[]`/`PowerPelletPlacement[]` fields on `LevelData`, but these were removed
in favor of scanning the grid for tile ids 2–5, since the GDD's own convention table already
encodes this and keeping both would mean two sources of truth. `LevelData.warpTunnelRows` is
metadata only (which rows contain at least one tile id 5, used by `Phase2Test`'s SKIP check) —
`TileMapRenderer.RenderMaze` doesn't consult it; it derives pairing itself while scanning the grid.

**`TileMapRenderer.PairWarpTunnels` pairs same-row tiles first, then pairs whatever's left over by
same-column** (`PairByAxis` run twice — `y` then `x` — on a shared "remaining" list, removing each
matched pair before the next pass). This two-pass approach replaced two earlier, narrower attempts,
both of which silently stranded some warp tiles (touching them did nothing —
`WarpTunnel.PairedWarp` stayed null, and `OnTriggerEnter2D`'s own null guard no-opped the contact):
1. **Row-only** (the original approach) — every tile grouped strictly by `y` regardless of `x`.
   Works for the classic left/right-edge case (`x=0` and `x=mazeWidth-1` in the same row), but a
   genuinely *vertical* pair — e.g. `LevelData_02`'s tiles at `(8,0)` and `(8,8)`, sharing a column
   but on two different rows — could never land in the same bucket; each was stranded alone.
2. **Edge-column-vs-edge-row classification** (the first fix) — guessed each tile's pairing axis
   from whether it sat on a left/right-edge column (`x=0`/`x=mazeWidth-1`, pair by row) or not (pair
   by column). This broke a *different* case several algorithmically generated levels actually use:
   two tiles sharing a row but at **non-edge** columns (e.g. `(1,8)` and `(9,8)`, two openings
   through the same top wall) — the classifier routed both into column pairing since neither sits at
   `x=0`/`x=11`, and since each is alone in its own column, both were stranded.

Row-first-then-column needs no per-tile axis guessing — it just tries the two conventions a maze
can actually use (same-row, or same-column) in turn until every tile is paired, so both cases above
resolve correctly regardless of which columns/rows the tiles happen to sit at. Any tile still
unpaired after both passes logs `[TileMapRenderer] Warp tile at (x,y) has no row-mate or
column-mate to pair with`.

**`LevelData_08`'s maze had a genuine hand-authoring slip**, found via a full 50-level pairing audit
(offline script, same row-then-column logic): two of its 4 warp tiles, `(0,2)` and `(10,8)`, had
neither a row-mate nor a column-mate at all — dead on arrival regardless of which pairing algorithm
ran. `(0,2)` was fixed by adding a real partner at `(11,2)` (which needed `(10,2)` opened from wall
to floor first, so the destination isn't a walled-in dead end — verified this adds no 2x2-open
block and only ever adds connectivity). `(10,8)` has no equally clean fix: its only valid vertical
partner row (`y=0`) already holds this maze's *other* pair's tile at `(7,0)` — adding a second `y=0`
tile there would make the row-pass greedily pair `(7,0)` with the new tile instead of each with its
real partner (`(7,6)`/`(10,8)`), breaking both pairs to fix one. Reverted to a plain wall instead,
matching the rest of that border row — it never worked before either way, so removing it changes
nothing a player would notice.

**Why `LevelData.mazeLayoutFlat` instead of a raw `int[,]`:** Unity's serializer doesn't support
multi-dimensional arrays — a field declared `int[,]` silently fails to persist. The grid is
stored as a flat `int[]` (row-major) and exposed as `int[,]` through the `MazeLayout` property
(and written via `SetMazeLayout`). Always go through `MazeLayout`/`SetMazeLayout`, never touch
`mazeLayoutFlat` directly.

### Movement (`Scripts/Gameplay`)

**Hold-to-move, not auto-run.** `GridMovement` only advances while `InputController` reports a
direction currently held — releasing it stops the character immediately, wherever she is (mid-tile
is fine). Switching direction, including a full 180° reversal to escape a robot, takes effect the
instant it's pressed — no cooldown, no "must be at an intersection" gating. This replaced an
earlier auto-run-until-blocked model (queue a direction once, keep moving until a wall or an
explicit new queue, with 180° reversal specifically blocked in a plain 2-neighbour corridor,
matching classic Pac-Man's "no U-turn mid-corridor" rule) after it read as unresponsive in
practice: a queued turn only got re-evaluated at the next full cell reached, which could be
several tiles away, so pressing a direction looked like it did nothing until she happened to
reach a spot where that direction was already valid.

`InputController` tracks "what's currently held" as a single static value
(`InputController.CurrentHeldDirection`) plus a change event (`OnHeldDirectionChanged`) —
`GridMovement` just reads it, both on the event and by re-syncing in `OnEnable` (so a freshly
spawned/swapped character immediately reflects whatever's actually held right now, rather than
starting stopped even if the player never released the button). Keyboard (WASD/arrows) and the
on-screen D-pad (`UI/DirectionalPadController`) both have true press/release semantics, tracked in
a shared "currently held" stack — most-recently-pressed wins if two are held at once (tapping Down
while still holding Right switches to Down immediately; releasing Down reverts to Right if it's
still held). A completed swipe has no physical "hold" to release, so it sets the direction directly
or, and that direction persists until overridden by a keyboard/D-pad press or another swipe — the
one place the old "flick and go" convention was intentionally kept, since a touch swipe genuinely
isn't a hold gesture. **`DirectionalPadController` wires `PointerDown` → `InputController
.PressDirection`, and both `PointerUp` and `PointerExit` → `ReleaseDirection`** (via `EventTrigger`,
not `Button.onClick` — `onClick` only fires on release, which would make even starting to move
read as delayed). `PointerExit` releasing too means dragging a finger off the button while still
pressed also stops the character, rather than leaving a direction "stuck" held forever if the
release happens outside the button's bounds. `OnAbilityActivateInput` (Space) and
`OnSwapMenuToggleInput` (Tab) are unrelated static events on the same `InputController`, unchanged
by any of this — `AbilityBase` subscribes directly to `OnAbilityActivateInput`, safe because
`CharacterManager` guarantees only one character GameObject (and so only one subscriber) exists at
a time, destroying the old one before creating the new one on every swap.

**Real bug found and fixed (2026-09-13): a touch that started on a UI control (the D-pad, Pause,
etc.) could still register as a swipe on real touch devices, even though `InputController.
HandlePointerSwipe` already guards against exactly this.** The guard used
`EventSystem.current.IsPointerOverGameObject()` with no argument — that overload only checks
pointer id **-1**, Unity's convention for the mouse specifically. A real touchscreen touch has its
own distinct id (never -1), so the check silently returned `false` for every real touch regardless
of whether it was actually over a UI element, letting a swipe fire from a gesture that should have
been UI-only. This worked fine in Editor testing with a mouse (mouse really is id -1) but would
misbehave identically on a real device. Fixed with `InputController.IsPointerOverUI()`: if
`Touchscreen.current.primaryTouch.press.isPressed`, resolves the real touch id
(`Touchscreen.current.primaryTouch.touchId.ReadValue()`) and calls the id-aware overload; otherwise
falls back to the parameterless (mouse) check.

**Real bug found and fixed (2026-09-14): the on-screen D-pad never moved the character at all —
only swipe worked — and the D-pad's own PointerDown/PointerUp wiring was entirely correct the whole
time.** Root cause was in `InputController.SyncKey` (called every frame from `UpdateKeyboardHeld`):
it decided whether to release a direction by checking "is this direction anywhere in the shared
`HeldStack`," with no concept of *which input source* put it there. The D-pad's `PressDirection`
correctly pushed the pressed direction onto `HeldStack`, but on the very next `Update()` tick,
`SyncKey` saw that direction sitting in the stack, saw the corresponding physical keyboard key
wasn't actually pressed, and immediately called `ReleaseDirection` on it — wiping out the D-pad's
own press one frame later, every single time, regardless of how long the button was actually held.
Swipe was never affected since `SetSwipeDirection` bypasses `HeldStack` entirely, which is exactly
why it read as "the only thing that works." Found via direct runtime Console log tracing (temporary
`Debug.Log` at every stage of the chain, then reading back the actual call-stack sequence from a
live Play Mode session) after static code review and the `DiagnoseDPadWiring` scene-wiring
diagnostic both found nothing wrong — **when a UI/input bug survives static review and a wiring
diagnostic, add temporary logging at each pipeline stage and get a live Console trace instead of
continuing to guess from code alone.** Fixed by having `SyncKey` track which directions the
keyboard itself is holding in a separate `KeyboardHeld` set, so it only ever releases a direction it
itself pressed, never one another source (the D-pad) is currently holding.

**Kinematic Rigidbody2D gotcha:** Cluck's `Rigidbody2D` is Kinematic (so `GridMovement` can drive
it via `transform.position`) with **`useFullKinematicContacts = true`** set explicitly. Without
this, Unity's 2D physics does not fire trigger callbacks between a Kinematic body and a plain
static collider (crops, power pellets, warp tunnels — none of which have their own Rigidbody2D).
This bit us once already; if new pickup/trigger types stop firing `OnTriggerEnter2D` unexpectedly,
check this setting first before assuming a logic bug. Every robot prefab carries the same
Kinematic + `useFullKinematicContacts` Rigidbody2D for the same reason (so robots can trigger
`WarpTunnel`, which has no Rigidbody2D of its own).

**Camera:** `Utilities/CameraFollow` (added post-Phase-5, attached to Main Camera) tracks
`CharacterManager.Instance.ActiveCharacterObject` every `LateUpdate` — read live, never cached,
same convention as `RobotBase.playerMovement`, since swapping characters destroys/recreates that
GameObject. Clamped to the maze bounds via `TileMapRenderer.MazeWidth`/`MazeHeight` * `CellSize`
(0 before a level loads, in which case `ClampToMazeBounds` no-ops) so the camera never shows past
the maze edges. `ClampToMazeBounds` has a dedicated branch for when the camera's half-width/
half-height exceeds the maze's own extent (`minX > maxX`): it centers on the maze's midpoint
instead of running `Mathf.Clamp` — a plain clamp would collapse to `minX` (pinning the camera off
to one side) in that case.

`orthographicSize` is **not** a fixed value — `ApplyOrthographicSizeForAspect` (called every
`LateUpdate`, before the follow logic) derives it purely from `CameraFollow.CellScreenHeightFraction`
(0.105, a fixed tile-size-to-screen-height ratio) and `TileMapRenderer.CellSize` — deliberately
**not** from the camera's `aspect` at all (an earlier aspect-driven formula controlled visible
*columns* instead, which left height uncontrolled and only ~50% of a tall maze's rows ever on
screen). Every device therefore renders each tile at the exact same on-screen size and shows the
same number of rows; a wider device just reveals more columns (and more `GameplayBackdrop` bleed
at the sides) rather than changing zoom. This also means tile size is completely independent of
maze width/height — resizing the maze (see below) never requires retuning the camera.
`LevelData_01` itself is **12×9, hardcoded as the fixed size for every maze** (`Phase2ProjectBuilder.
BuildLevelData01`'s `width`/`height` consts — not a per-level choice) — reduced from an earlier
14×16 without compensating by enlarging tiles (unlike that 14×16's own 28×31→14×16 halving, which
doubled tile size specifically to keep the board's total footprint the same); this time the board
is deliberately smaller on screen. `CameraFollow` adapts automatically to whatever
`mazeWidth`/`mazeHeight` a level declares, since `ClampToMazeBounds` reads them live each frame.
`Utilities/CameraShake` (Bessie's Ground Slam feedback) runs in `LateUpdate` with
`[DefaultExecutionOrder(100)]` so it executes *after* `CameraFollow` and adds its jitter on top of
that frame's follow position via `transform.position +=`, rather than caching an absolute
"resting" position — a stale resting position would snap the camera back to wherever it was at
scene load every time a shake ended.

A `GameplayBackdrop` SpriteRenderer (`World1_Cornfield.png` — swapped from `Wheatfield_background.png`
per a gameplay review, since `LevelData_01` is `MazeType.CornField` and this ties the backdrop to
the world it's actually set in; sorting order `-5`, centered on the maze) fills the space around
the board — see "Art status" below. Sized in `ArtWiringBuilder.WireGameplayBackdrop` to cover
whichever is bigger: the maze's own world footprint, or the camera's view width (derived from the
same `CellScreenHeightFraction` formula × `CameraFollow.MaxSupportedAspect`, the widest landscape
aspect worth planning for) — plus a 1.6x safety margin — uniformly scaled so the art's own aspect
ratio is always preserved (never non-uniformly stretched/zoomed).

### Robot AI (`Scripts/Enemies`)

`RobotBase` is an AI-driven analogue of `GridMovement` — same continuous move-to-next-cell-centre
algorithm, but the next direction comes from `RobotAI.GetNextDirection`/`ComputeDesiredDirection`
instead of player input. It deliberately does **not** reuse `GridMovement`, since that component
reads `InputController.CurrentHeldDirection`; giving robots that component too would make every
robot obey player input.

**State machine:** `Chase` ↔ `Scatter` alternate on a 20s/5s cycle (`RobotBase.
ChaseDurationSeconds`/`ScatterDurationSeconds`, hardcoded constants on the shared base class, not
per-robot `RobotData` fields or per-level config — every robot on every level reverses from
hunting into dispersing-toward-its-scatter-corner on the exact same 20s/5s timing) (paused while
Vulnerable/Defeated, resumed from where it left off). `PowerPelletManager.OnPowerStateChanged` flips every
listening robot to/from `Vulnerable`; a hit while Vulnerable (`RegisterHit()`) decrements health,
and health reaching zero triggers a brief `Defeated` pause → **disappears** (`RobotBase.Disappear()`
disables its `SpriteRenderer` + `Collider2D`) rather than pathfinding back to the factory as visible
"eyes" — playtest feedback called the old walk-back "floating eyes" a bug, not a feature. A
disappeared robot sets `IsPermanentlyDefeated = true` and stays gone for the rest of **this maze**;
`RobotSpawner.ResetAllRobotsToFactory()` (the player-death reset) checks this flag and skips
reviving it, so dying doesn't bring a defeated robot back either. The only thing that brings it back
is the next `GameManager.LoadLevel` — `RobotSpawner.SpawnLevelRobots` destroys and recreates every
robot fresh on every level load. `RobotState.Returning` is now dead/unreachable code (kept in the
enum only because other switches still reference it harmlessly) — nothing transitions into it
anymore. `PlayerHealth` calls `RegisterHit()` on contact with a Vulnerable robot, and starts its own
death sequence on contact with a Chase/Scatter robot (a Defeated robot's disabled collider means no
contact is possible with it at all).

**Respawn confetti (2026-09-10, `Scripts/Gameplay/RespawnConfetti.cs`)** — `PlayerHealth.
DeathSequence` calls `RespawnConfetti.Spawn(_spawnWorldPosition)` right before re-enabling movement,
so the character reappearing after a death reads as an exciting "you're back!" beat instead of a
plain silent fade-in. World-space equivalent of `ConfettiBurst` (see the New Character Unlock
bullet under "Screens & scene flow" below) — a small burst of `SpriteRenderer` pieces launched
mostly-upward with a wide spread, under simple gravity, same "procedural placeholder VFX" convention
`PelletCollectBurst` uses. This code path is shared by every respawn — a normal under-the-cap death
and a paid coin/ad revive both fall through to it (see "Monetisation" below) — so the burst fires
either way.

**Enlarged 2026-09-11 per direct feedback ("I can hardly see it").** Piece scale was 0.06-0.11 world
units — a sliver against a full 1-unit grid cell at this game's fixed per-tile screen-height ratio
(`CameraFollow.CellScreenHeightFraction`, ~10.5% of screen height per tile — see "Camera" above) —
and `Lifetime` was 0.7s, gone almost as soon as it appeared. Piece scale roughly doubled
(0.14-0.22), `PieceCount` 20→30, `Lifetime` 0.7s→1.0s, launch speed bumped (2.2-4.2 → 2.8-5.2) to
match the bigger pieces so the burst still pops outward briskly rather than reading as a slow drift.

**Reworked from confetti squares to twinkling stars (2026-09-11), per direct feedback ("make it
more prominent and magical").** Three changes: (1) real star shapes — `PlaceholderSprite.GetStar()`
(the same anti-aliased rasterized star `StarDisplay` already uses for score stars, tinted via
`SpriteRenderer.color`) instead of `PlaceholderSprite.Get(color)`'s flat solid squares; (2) a warm
gold/white/pale-cyan "magic sparkle" palette (5 entries) replacing the old 7-colour full-rainbow
confetti spread, plus a brief bright white flash (`PlaceholderSprite.GetCircle`, `FlashLifetime`
0.35s) at the burst's own origin so the moment itself reads as a magical pop, not just particles
appearing; (3) each star now twinkles — a sine-wave scale pulse (`TwinkleCyclesPerSecond` 3,
`TwinkleDepth` 0.35, random phase per piece) layered on top of its outward flight and fade, same
"pulse" convention `GameplayHUD`'s ability-ready flash already uses. `Gravity` was also cut
drastically (6 → 1.5 world units/sec²) so stars drift and hang rather than dropping hard like
confetti, and piece scale was enlarged again (0.14-0.22 → 0.22-0.34) with gentler spin (±540°/sec →
±220°/sec, tumbling read as confetti, not twinkling).

**Per-robot targeting** (`GetTargetPosition()`, used only in Chase — Scatter/Vulnerable/Returning
targets are resolved generically by `RobotBase.ResolveTarget()`):

| Robot | AI | Target |
|---|---|---|
| Harvester | Direct pursuit (Blinky) | Player's grid cell |
| Scout | Predictive interception (Pinky) | 4 tiles ahead of player facing |
| Patrol | Flanking (Inky) | Player + (player − Harvester) vector; needs a `HarvesterRobot` in scene, falls back to direct pursuit if none |
| Drifter | Distance-based (Clyde) | Player if >8 tiles away, else its own scatter corner |
| Heavy | Direct pursuit, 2 hits to defeat, 0.7x speed | Same as Harvester |
| Drone | Wall-ignoring straight-line pursuit, 0.5x speed | Player's grid cell, but via its own `ComputeDesiredDirection` override (bounds-only, no `RobotAI`) |

**Why Drone doesn't use `RobotAI`:** `RobotAI.GetValidDirections` is always wall-respecting by
design (it's the shared pathing helper every other robot uses). Drone overrides
`IsWalkableForThisRobot`/`ComputeDesiredDirection` so a cell only needs to be in-bounds AND not on
the maze's outer border ring to count as walkable — an interior wall is fine, the border wall
isn't — so it picks the closest-to-target direction among all 4 regardless of interior walls,
while still being physically unable to fly off the playable board. "Through walls" is really just
"interior walls don't factor into its direction choice"; the border still does.

**Scatter corners:** `RobotSpawner.GetScatterCorner` assigns each `RobotType` one of the four maze
corners (inset 1 tile from the border), classic-arcade style. `DrifterRobot`'s "retreat" target
when close to the player reuses the same field (`scatterCornerPosition`).

**Spawn positions are now randomized per robot, not the shared factory tile (2026-08-31, per
direct request).** Every level's `LevelData.robotSpawns` still carries one authored
`spawnPosition` per robot — historically always the maze's single `robotFactoryPosition` (see the
Data-driven levels section above) — but `RobotSpawner` no longer uses that value directly.
`RobotSpawner.spawnAnywhere` (bool, default `true`) gates a new `GetSpawnCell(spawn)`: when on, it
rejection-samples a random walkable, non-water cell anywhere in the maze (excluding the player's
own `playerStartPosition` and any cell another robot already claimed this level load, tracked in
`_claimedSpawnCells`), falling back to the authored `spawnPosition` only if
`MaxRandomSpawnAttempts` (40) is exhausted — a defensive floor for a near-fully-occupied tiny maze,
not something normal levels should ever hit. `_claimedSpawnCells` is cleared in `ClearRobots`
(every fresh `SpawnLevelRobots` call), not on player death, since death reuses the same already-
spawned robot instances (`ResetAllRobotsToFactory`) rather than respawning them. Each robot's own
`RobotBase.factoryPosition` is set from whatever `GetSpawnCell` returned, so a death-reset sends it
back to ITS OWN randomized cell, not the old shared factory tile — no changes needed in
`RobotBase` itself. Set `spawnAnywhere = false` on the `RobotSpawner` component to restore the
original fixed-factory behaviour for a specific level/test if ever needed.

**Anti-loop targeting (`RobotAI.GetNextDirection`):** at each intersection, every walkable
non-reversing direction's neighbour cell is scored by its REAL shortest-path (BFS) distance to the
current target, and the robot **always commits to whichever candidate has the true-shortest
distance** — deterministic-greedy, not a weighted random roll. `RobotAI.ComputeDistances` runs a
real BFS from the target every call (maze is only ~100 cells, called once per robot per
intersection arrival — negligible cost); falls back to straight-line distance only for a target
cell BFS can't reach (shouldn't happen in practice — targets are always real walkable cells — but a
per-robot Chase target like Scout's "N tiles ahead of facing" projection can land on a wall).
`RobotBase`'s short rolling history of its last 6 occupied cells (`_recentCells`, cleared on
`Initialize`/`ResetToFactory`) only ever breaks **ties** — among the candidates that share the
best (lowest) BFS distance, a non-recent one is preferred over a recently-visited one; any random
pick left after that is only among genuinely equally-good options, never a worse one. `DroneRobot`
bypasses `RobotAI` entirely (see above) so none of this applies to it — straight-line distance is
already correct for a robot that ignores interior walls.

This used to weight by straight-line (Euclidean) distance to the target — that reads fine in open
areas, but in a maze with long corridors, continuing straight always scored as "closer" by
straight-line distance even at intersections where turning onto a perpendicular corridor was the
actual shorter (or only) route, causing robots to bounce off a corridor's ends and permanently
oscillate within one row/column. Swapping to real BFS distance (as above) fixed the *math*, but the
first version of that fix still picked a direction via a weighted-random roll (each candidate's
distance mapped to a weight via `1/(1+dist^2)`, one picked by rolling against the total) rather than
committing to the actual best one — which meant RNG could still choose a strictly WORSE candidate
on any given call (a best option 1 tile away vs. a worse one 3 tiles away still had roughly a
1-in-6 chance of the worse pick every single visit). In a busy area with many intersections (a
level's top row, several robots crossing it constantly), that reads exactly like "stuck looping in
the top row" even though the underlying distance math was already correct — reported again after
the BFS fix had already shipped. A `RecentCellWeightPenalty` constant was tried at both 0.15 and
0.05 to narrow those odds, but a weight penalty can only ever discount a candidate's chance of being
picked, never remove it. Replacing the weighted roll with a hard "take the best, break ties with
recency, randomize only among ties" rule (the current behaviour, described above) removes that risk
entirely.

**Invalid Chase targets were silently re-introducing the same bug through a different door
(2026-08-23).** Reported again via a gameplay screenshot showing robots still looping in a straight
row/column even after the BFS-distance fix above. Root cause: `ScoutRobot`/`PatrolRobot`'s Chase
targets are raw, unclamped projections (`player + 4×facing`, `player + (player − Harvester)`) with
no bounds/wall check — in a 12×9 maze these land on a wall or off-grid often. When that happens,
`ComputeDistances(targetPos, maze)` (a BFS *from* the target) returns an empty map since its own
`start` isn't walkable, and every candidate direction falls back to `StraightLineDistanceSqr` —
which is exactly the original Euclidean-bias bug this section's BFS rework was meant to eliminate,
just reintroduced via an invalid target instead of the original heuristic. Fixed with
`RobotAI.ClampToWalkable(point, maze)` — clamps into maze bounds, then expands outward ring by ring
if the clamped cell is still a wall, returning the nearest real walkable cell. `RobotBase.
ComputeDesiredDirection` calls this on every `ResolveTarget()` result before handing it to
`GetNextDirection`, centrally, so no current or future robot subclass needs to remember to validate
its own target — the straight-line fallback inside `GetNextDirection` remains only as a defensive
last resort now, not a routinely-hit path.

**Reported again 2026-08-29 (an Orchard-world screenshot, robots looping in a straight row) —
investigated, no code regression found.** Audited all 25 Orchard `LevelData` assets directly for
the one known cause documented above (an open 2×2 floor block letting BFS ties read as
straight-line oscillation) via a standalone script parsing each asset's `mazeLayoutFlat`: zero
violations across all 25. Also compared `RobotAI.cs`'s current BFS/anti-loop logic and
`ClampToWalkable` wiring against the 2026-08-28 audit commit's own diff (which reworked
`ComputeDistances`/`GetValidDirections` to reuse static scratch buffers instead of allocating fresh
collections per call, for GC pressure) — the refactor is logically equivalent to the original and
safe under Unity's single-threaded execution (each call fully consumes its shared-buffer result
before returning; the two call sites, `GetNextDirection` and `FindFarthestCell`, are never
reentrant with each other). No further lead without a specific repro (which level/robot, does it
fully freeze vs. just oscillate) — don't re-run the same maze/BFS-correctness checks again without
new information; start from a screen recording or exact level number instead.

**Reported a third time (2026-09-13) — this time a real, previously-unaddressed gap was found by
reasoning through the maze generator's own topology rather than re-running the same checks.** The
2026-08-29 audit above ruled out open-2x2 floor blocks (still true — the 75 purchased-world levels
touched the same day by the crop-density/double-wall fix were also checked and are clean) and
confirmed the BFS/anti-loop logic itself was unregressed. What neither pass checked: this
generator deliberately adds 5-8 extra loop edges on top of its spanning tree for every world — real
cycles a robot can legitimately walk all the way around — and `RobotBase.RecentCellHistory` (the
anti-loop tie-break memory `GetNextDirection` consults) was only **6** cells. On a 12x9 maze, a
loop around even a single row can easily exceed 6 cells, letting a robot fully circle it, have its
own earlier path age out of that short memory, and re-commit to the same "equally good" choice at
the same junction — indefinitely. This is a real, structural gap distinct from every prior fix here
(those fixed *which* direction a robot commits to; this is about *how long* it remembers where it's
already been).

Fixed two ways in `RobotBase.cs`: `RecentCellHistory` widened 6 → 16 (covers a single-row-scale
loop comfortably while staying well under this maze's ~100-cell total, so long-distance pathing is
unaffected), and genuine cycle detection added on top of just a wider window — `EvaluateArrivalAndDirection`
now tracks `_stuckRevisitCount`, incrementing whenever a robot arrives at a cell already present in
its own recent history (only on a genuine new arrival, not a stationary re-check, so being
momentarily blocked doesn't falsely count as a revisit) and resetting on any genuinely new cell.
Once that count reaches `StuckRevisitThreshold` (2), `PickRandomEscapeDirection` is called instead
of the normal `ComputeDesiredDirection` for exactly one decision — a uniformly random pick among
whatever's currently valid (still wall-respecting, still no-reverse-unless-dead-end), deliberately
bypassing BFS-optimal targeting for that one step. This is a hard guarantee, not just a lower
probability: a robot stuck retracing its own steps got there BECAUSE the deterministic algorithm
kept recommitting to the same "optimal" choice, so reusing that same logic to try to escape would
just repeat the cycle — a genuinely random override is what actually breaks it. Built from each
robot's own `IsWalkableForThisRobot` (virtual) rather than calling `RobotAI.GetValidDirections`
directly, so `DroneRobot`'s wall-phasing ability still applies correctly even during a forced
escape (that helper is hardwired to the maze's raw `IsWalkable`, which would have silently ignored
Drone's own override for exactly this one decision — the one real behavioural gap a naive reuse
would have introduced).

**Fleeing (Vulnerable state):** `RobotBase.GetFleeTarget` used to project a target 10 tiles away
from the player in the opposite direction — a straight-line point that could land outside the maze
entirely and fed the same straight-line bias `GetNextDirection` had, so a fleeing robot could get
stuck in a row exactly like a chasing one. It now calls `RobotAI.FindFarthestCell(playerPos, maze)`
— a BFS from the player's position that returns the single walkable cell with the greatest real
shortest-path distance — so the flee target is always a real, reachable point, genuinely the
farthest corner of the maze from the player. `RobotBase.HandlePowerStateChanged` still reverses the
robot's `CurrentDirection` on the spot the instant a power pellet activates (the classic
"frightened" U-turn cue) and restores whichever state (Chase/Scatter) it was in before once the
countdown ends, so the visible beat is: catch → visibly reverse and flee toward the real farthest
point the moment a pellet is eaten → resume hunting once the pellet's duration (`PowerPelletManager
.GetDuration` — 5s for Sunflower, the common tier) runs out.

**Art status:** `RobotVisual` swaps in a real `RobotEyes.png` sprite for the brief Defeated pause
before a robot disappears (see "Art status" below and the state-machine note above — there's no
longer a Returning phase to show eyes during), but Vulnerable still swaps the placeholder
`SpriteRenderer` colour (blue, flashing white in the last 2s) since no dedicated vulnerable sprite
has been uploaded yet. Replace with a real `Robot_Vulnerable_Walk` sprite swap when that art lands.
Harvester and Scout now have full 4-direction art (Left/Right added for Harvester, Back added for
Scout — see "Art status" below); Drone now has art too (a single symmetric sprite, same for every
facing — see "Art status" below), and Heavy's art was deleted from the project (also see "Art
status") and is deliberately excluded from `Phase3ProjectBuilder`'s auto-assigned robot roster as
a result.

**Chain scoring & power state:** `PowerPelletManager` (Core) owns the single global "frightened"
countdown (`IsPowerActive`, `TimeRemaining`, `ActivatePower(duration)`, `OnPowerStateChanged`)
and duration-per-tier lookup (`GetDuration`: Sunflower 5s / Golden Wheat 9.5s / Rainbow 17s — see
its doc comment for the tuning history: halved from an original 8/15/30 GDD spec per feedback that
the vulnerable window was too long, the two rare tiers got +2s back on top of that so they still
felt meaningfully more valuable, then Sunflower's own base further went 4s → 5s in a later pass).
**`ActivatePower` only ever EXTENDS an already-running countdown, never shortens it** —
`TimeRemaining = IsPowerActive ? Mathf.Max(TimeRemaining, duration) : duration`. It used to
unconditionally overwrite `TimeRemaining` with the new pellet's own duration regardless of what was
already active; since a maze typically has several plain Sunflower pellets (5s) alongside its one
capped rare pellet (GoldenWheat 9.5s / Rainbow 17s), eating a Sunflower partway through an
already-running rare-tier window reset the timer down to a flat 5s, cutting the rare pellet's real
duration short well before it should have expired.
`ChaseScoreManager` (Core) tracks `ChainCount` across one power activation (200/400/800/1600,
+5000 for all 4) and resets when `PowerPelletManager`'s countdown ends.

**Real bug found and fixed (2026-09-12): the power-pellet countdown could keep running after the
player had already left the maze, later yanking the music back to a world track mid-menu-browsing.**
`PowerPelletManager` is a persistent singleton on `GameManagers`, entirely untouched by scene/
content teardown — so if a level ended (complete, failed) or the player hit Pause > Quit while a
power pellet was still active, `CountDown()` kept ticking down in the background using real
`Time.deltaTime` even though `GameManager.EndLevel`/`QuitToLevelSelect` had already switched back to
the "Theme" landing track via `PlayLandingMusic()`. Once the stale countdown finally reached zero —
up to 17s later for a Rainbow-tier pellet — its own tail-end `ResumeBackgroundMusic()` call swapped
the music back to whichever world track was last playing, with no level actually running. Reported
as "it plays theme when outside then all of a sudden will begin the world level music." Fixed with
`PowerPelletManager.StopAndReset()` (stops the coroutine and clears `IsPowerActive`/`TimeRemaining`,
deliberately without touching audio or firing `OnPowerStateChanged` itself — every robot that cared
is about to be destroyed by the next level load anyway, and the caller already owns the correct
music transition for this moment), called from both `GameManager.EndLevel` and `QuitToLevelSelect`
immediately on leaving a maze, so the countdown can never outlive the run that started it.

### Characters & Abilities (`Scripts/Gameplay/CharacterBase`, `Scripts/Core/CharacterManager`, `Scripts/Abilities`)

**`CharacterManager`** owns every character GameObject. Only one exists at a time — swapping
destroys the current one and instantiates the target prefab at the same grid cell/facing
(`SpawnCharacterObject`), then fires `OnCharacterChanged` and `ComboSystem.RegisterCharacterSwap`.
`CanSwapTo` only checks unlock status — the 1-coin cost (free if the player has 0) is deducted by
`ChooseCharacterScreen` on selection, so affordability never actually blocks a swap. A short fade-in
coroutine on the new sprite runs on `CharacterManager` itself (not the character), so it survives
a rapid second swap instead of throwing on a destroyed `SpriteRenderer` — always null-check `sr`
in that coroutine if you touch it.

**`CharacterBase`** is the per-character identity/hub component (`CharacterType`, `CharacterData`),
present on every character prefab alongside `GridMovement`/`CropCollector`/`CharacterAnimator`/
`PlayerHealth`/its unique `AbilityBase` subclass. `Initialize(data)` applies speed and
`canCrossWater` to `GridMovement` and pushes `CharacterData` into `CharacterAnimator`.

**`AbilityBase`** (`TryActivate`/`UpdateCooldown`/`Execute`) subscribes directly to
`InputController.OnAbilityActivateInput` (see the single-subscriber note above). Each character's
ability:

| Character | Ability | Effect | Cooldown |
|---|---|---|---|
| Cluck | EggDrop | 1 egg at her current position; any robot walking over it is instantly defeated | 10s |
| Bessie | GroundSlam | Instantly defeats every robot within 2 tiles at cast, shockwave + camera shake, then the zone lingers 3s defeating any robot that wanders in afterward | 10s |
| Percy | BounceRoll | Rolls 3 tiles forward (9 if buffed) in his current facing direction, instantly defeating any robot touched; stops early at a wall | 10s |
| Woolly | TripleClone | Spawns 2 AI clones (`WoollyClone`) that wander/collect crops for 10s | 10s |
| Ducky | SkipShot | Teleports across an adjacent unused water tile pair — once per pair per maze. With no unused pair adjacent, fires a Water Spout (`waterSpoutPrefab`, a `ThrownProjectileEffect`, 3 tiles, defeats the first robot hit) instead (2026-10-15) | 10s (this is the real gate now too — see the note below on why it went from a 2s debounce to matching everyone else) |
| Horace | HorseshoeThrow | Launches a horseshoe 3 tiles (6 if buffed) in his current facing direction, spinning, instantly defeating the first robot it touches — both vanish together on impact, unlike Percy's roll it does NOT carry on to a second target; stops early at a wall (reworked 2026-09-16 from RearKickAbility's "yank the nearest enemy within 3 tiles" — see below; distance/speed re-tuned the same day, and again 2026-09-17 to fix an invisible-throw bug — see that ability's own doc comment) | 10s |
| Gerald | Feather Burst (`PuffUpAbility`) | Fires a Feather Burst (`featherBurstPrefab`, a `ThrownProjectileEffect`, 3 tiles, defeats the first robot hit). The old puff-up (2x pulse, robot-defeat on touch, half speed, no warp tunnels) was removed 2026-10-19 per direct request; class/enum/sfx names kept so the prefab references survive | 10s |
| Billy | Mud Sling (`HeadbuttThroughAbility`) | Flings a mud glob (`mudBallPrefab`, a `ThrownProjectileEffect`, 3 tiles, defeats the first robot hit, `MudSplat.png` on impact); on a miss it leaves a `MudPileHazard` (`landingPrefab`, 3s, defeats the next robot to walk in). Holds `Billy_Sling.png` for 0.3s on left/right throws. Replaced the 3-tile charge 2026-10-19 (charge wasn't working in play), ported from Farm Fury: Stampede; class/enum/sfx names kept so prefab references survive. Built and wired by `AbilityProjectileWiringBuilder` | 10s |

**All 8 cooldowns were unified to 10s** in a later gameplay pass (previously a spread from 2s
Ducky to 45s Gerald) — `Phase4ProjectBuilder.BuildCharacterData`'s per-character cooldown literals
and the matching ability-component `totalCooldown` values it sets in `BuildCharacterPrefab`/
`AddCharacterBaseAndAbilityToCluck` were all changed to `10f` together (both must stay in sync, per
the existing convention). Ducky's Skip Shot cooldown going from 2s to 10s does mean the button
re-arms much slower now, even though his real limiter was always the once-per-water-pair rule
(`WaterTile.Used`), not the cooldown — confirmed as an intentional tradeoff, not an oversight.

**`WoollyClone` has a hard containment guard against ending up on (or dropping an egg onto) a
non-walkable/out-of-bounds cell.** Its wandering AI already reuses `RobotAI.GetValidDirections`
(the same wall/water/bounds-respecting helper every robot uses) to choose its next direction, so it
should never legitimately *choose* to move into a wall, water, or off-grid cell — but a gameplay
screenshot showed a Feather-Storm-buffed clone's dropped egg sitting well outside the maze, past the
border fence art entirely. `TileMapRenderer.WorldToGrid`/`GridToWorld` do no bounds clamping of
their own, and direction is only re-validated at "atCenter" events, so a clone landing on the wrong
cell some other way (e.g. a border wall a Headbutt Through/Iron Stampede use destroyed mid-run
turning a former-wall cell walkable) had nothing catching it before treating that cell as legitimate
and dropping an egg there. A full offline audit of all 101 levels' border-ring data found zero
authoring gaps (every border cell is a wall or a legitimate warp tile), ruling out a maze-data cause
— so `WoollyClone.Update()` now explicitly checks `_tileMap.IsWalkable(cell)` every frame before
trusting it, snapping back to the last confirmed-good cell and re-picking a direction if it ever
isn't, regardless of how it got there.

**Every ability-created robot hazard now defeats on contact, not just stuns** (`ForceDefeat`,
bypassing the Vulnerable requirement — same convention `PuffUpAbility` already used) — a later
gameplay rule change: a deployed ability effect a robot runs through should kill it outright.
Applies to `EggHazard`, `GroundSlamAbility`, `RobotBase.KnockBack` (this rule's original beneficiary
via `RearKickAbility` — see "Horseshoe Throw rework" below for why that ability no longer calls
`KnockBack` at all, though the method itself is kept), and (once `BounceRollAbility` was reworked
into a forward roll — see below) `BounceRollAbility` itself via its own `OnTriggerEnter2D`, plus
`ThrownProjectileEffect` (Horace's horseshoe/hay bale, same convention). Ducky's `SkipShot` is now
the only character ability with no robot-facing hazard at all.

**Real bug found and fixed (2026-08-29): a character could die from the exact robot their own
ability was about to instantly defeat.** `BounceRollAbility` (Percy), `HeadbuttThroughAbility`
(Billy), and `PuffUpAbility` (Gerald) each define their own `OnTriggerEnter2D` directly on the
character's own GameObject — the same GameObject `PlayerHealth` lives on, reacting to the same
trigger contact with a robot (Percy rolling into one, Billy charging through one, Gerald's puffed-
up body touching one). Unity does not guarantee which sibling `MonoBehaviour`'s `OnTriggerEnter2D`
runs first on a shared trigger event, so `PlayerHealth`'s death check could win the race against
the ability's own `ForceDefeat()` call, killing the character instead of the robot. Fixed
deterministically rather than by relying on script execution order: `BounceRollAbility.IsRolling`/
`HeadbuttThroughAbility.IsCharging` are now public (mirroring `PuffUpAbility.IsPuffed`, already
public), and `PlayerHealth` caches references to all three (null on any character without that
ability) and checks `IsProtectedByActiveAbility` before its death check — if any is currently
active, the robot contact is already being handled by the ability itself, regardless of which
`OnTriggerEnter2D` Unity happens to invoke first.

**Same gap, found later for Bessie (2026-09-08): `GroundSlamAbility` was never added to this
protection list.** Unlike the three above, Ground Slam doesn't use `OnTriggerEnter2D` at all — it's
a proximity/grid-distance sweep (`DefeatRobotsInRadius`, checked once on cast and then every frame
for the 3s lingering killzone), so the race isn't sibling-callback-order, it's that this sweep and
`PlayerHealth`'s own trigger-contact death check are two independent mechanisms with no ordering
guarantee between them either way. Bessie could still die on the exact robot her own slam was about
to defeat, especially right at the moment of deployment. Fixed the same way: `GroundSlamAbility.
IsActive` (true from `Execute()` through the end of `LingeringKillzone`, matching `PuffUpAbility.
IsPuffed`'s "protected for the whole active hazard window" convention, not just the initial cast
frame) is now included in `PlayerHealth.IsProtectedByActiveAbility`.

**Same gap, found a third time for Cluck (2026-09-15): `EggDropAbility`'s hazard was never
protected either, and couldn't be fixed the same way as the three above.** Unlike Percy/Billy/
Gerald/Bessie's abilities, Cluck's egg (or, with the Tractor Machine Cosmetic equipped, oil spill)
is a genuinely separate spawned GameObject, not a sibling component on her own body — it's
instantiated at her exact current tile. A robot arriving at that same tile the same frame she drops
it fires two independent, unordered `OnTriggerEnter2D` events (`PlayerHealth` on Cluck, `EggHazard`
on the egg); if Cluck's own death check happened to win the race, she died before the egg got a
chance to catch the contact. Fixed with `EggDropAbility.IsProtectingCurrentTile` — true only while
she's still standing on the exact tile of an unresolved hazard she just dropped (Unity's fake-null
operator makes the tracked instance reference become falsy the instant the hazard resolves, whether
by a robot triggering it or its own timeout, so this needs no manual cleanup) — checked by
`PlayerHealth.IsProtectedByActiveAbility` alongside the other four.

**Real bug found and fixed (2026-09-15): "a robot walks straight through [Ground Slam's killzone]
and then kills Bessie even though she's ground-slammed."** Distinct from the death-race bug above —
this was the lingering sweep itself sometimes failing to catch a robot that visibly passed through
the zone. Root cause: the sweep ran from inside `LingeringKillzone`'s own coroutine, which resumes
during Unity's Update phase — Unity gives no ordering guarantee between that coroutine and any
individual robot's own `Update()`-driven `RobotBase.UpdateMovement` in the same frame. If the
coroutine's step happened to run before a given robot's movement update that frame, the sweep
checked a one-frame-stale `CurrentGridPosition`; a robot moving fast enough (or a frame drop letting
`UpdateMovement`'s own multi-cell-per-Update guard loop advance it several tiles at once) could
cross the whole radius between two samples and never once register as "in range." Fixed by moving
the actual sweep out of the coroutine (which now only tracks `IsActive`'s timing) and into a plain
`LateUpdate()` — Unity guarantees every GameObject's own `Update()` completes before *any*
`LateUpdate()` runs in the same frame, so the sweep now always sees each robot's fully current
position for that frame.

**Real bug found and fixed (2026-09-18): "robots move straight through [Ground Slam], sometimes
are not effected" — a distinct bug from the 2026-09-15 one above, in the sweep's own distance
check rather than its timing.** `DefeatRobotsInRadius` compared grid *cells*
(`Vector2Int.Distance` against `robot.CurrentGridPosition`) — but `RobotBase.CurrentGridPosition`
only updates once a robot fully *arrives* at a new cell (see `RobotBase.UpdateMovement`), not
continuously while it's travelling between cells. A robot could visually cross all the way through
the shockwave's circle — drawn in continuous world space, sized to the ability's real radius — for
up to a full tile's worth of travel time while its `CurrentGridPosition` still read the OLD,
out-of-radius cell, letting it slip through untouched or only register right at the tail end of its
pass. Fixed by comparing continuous world positions (`robot.transform.position` vs. the shockwave's
own origin, both captured from `transform.position` at cast time rather than a grid cell) against
the radius in world units instead of tile counts — a robot is now defeated the instant it actually
touches the visual shockwave, matching what the player sees on screen. Applies to both the initial
cast sweep and the `LateUpdate` lingering-zone sweep (and to the Milk Tanker cosmetic reskin, which
shares the same kill logic — only the sprite differs).

**Real bug found and fixed (2026-09-15): "the [Horace] rear kick doesn't seem to be effective."**
`RearKickAbility.FindNearestRobotWithinManhattan` searched every `RobotBase` in the scene with no
state filter — a Defeated robot's GameObject is never destroyed (`RobotBase.Disappear` only
disables its `SpriteRenderer`/`Collider2D`), so it stayed fully findable for the rest of the maze.
If an already-defeated robot's leftover corpse happened to be nearer to Horace than any live
threat, the whole activation was wasted on it — `RobotBase.KnockBack` immediately no-ops for a
Defeated robot, so nothing actually happened (no slide, no kill) even though the buck effect/SFX
still played at that empty spot, reading as "kicked at nothing" while a real robot right next to
Horace went untouched. Fixed by skipping `RobotState.Defeated` robots in the search entirely.
**This whole targeting mechanism (and the ability it belonged to) no longer exists** — see
"Horseshoe Throw rework" below; kept here for historical context only.

**`BounceRollAbility` (Percy) reworked from wall-phasing to a forward roll-and-kill.** The original
version armed a "next wall hit becomes temporarily walkable" window (see the old "Wall mutation"
description this replaced, further down); per feedback it was replaced entirely with a rolling dash:
on activation, Percy rolls `RollTilesBase` (3, or `RollTilesBuffed` = 9 if Earthquake Roll/Kick and
Roll buffed the *next* activation — see the combo table below, which now buffs roll distance
instead of wall-phase count) tiles in his current facing direction, moving one tile at a time
(`RollSecondsPerTile` = 0.12s each) and stopping early if a wall blocks the way. Any `RobotBase` his
trigger touches during the roll is `ForceDefeat()`'d regardless of state. `Movement.enabled` (his
`GridMovement`) is set `false` for the roll's duration and re-enabled the instant it ends, so normal
hold-to-move control resumes automatically under whatever direction the player is currently
holding — `GridMovement.OnEnable` already re-syncs to live input on its own, so no separate
"continue walking" logic was needed. Facing direction is read from a new `GridMovement.
LastFacingDirection` property, not `CurrentDirection` — `CurrentDirection` resets to `Direction.None`
the instant no direction is held, which would make the roll always default to Down when activated
while Percy is stationary; `LastFacingDirection` persists the last real direction so the roll fires
correctly in any of the 4 directions regardless of whether he's currently moving.

Percy's own `SpriteRenderer` swaps to `trailPrefab`'s sprite (`Percy_effect.png`, a curled-up
rolling-ball pose) for the roll's duration instead of instantiating that prefab as a separate
trailing child — the earlier version left Percy's normal walk-cycle sprite visible with a faint
trail object barely noticeable behind him, which didn't read as "he became a rolling ball." His
`CharacterAnimator` component is disabled for the roll (it drives the same `SpriteRenderer` every
frame from `GridMovement`'s direction, and would otherwise overwrite the swapped sprite on the very
next frame) and re-enabled alongside `Movement` when the roll ends. `trailPrefab`'s field name/
serialized reference was kept as-is even though it's no longer instantiated — only its
`SpriteRenderer.sprite` is read now — since renaming would drop the existing wired reference on
Percy's prefab (Unity matches serialized fields by name).

**Superseded 2026-10-19 by Mud Sling (see the ability table); kept for history.** **`HeadbuttThroughAbility` (Billy) reworked from a 3-wall-destroy window to a robot charge
(2026-08-21).** The original version armed a window that permanently destroyed the next 3 walls he
walked into (`TileMapRenderer.DestroyWallAt`); per direct feedback ("when activated he should speed
up and headbutt the robot in any direction") it was replaced with a charge, same shape as
`BounceRollAbility`: on activation he speeds forward `ChargeTilesBase` (3) tiles in his current
facing direction (`Movement.LastFacingDirection`, same "any of the 4 directions, no auto-aim"
convention Percy's roll uses), stopping early at a wall, and `ForceDefeat()`s any `RobotBase` his
trigger touches along the way — `TileMapRenderer.DestroyWallAt` is no longer called from this
ability at all (Gerald's Iron Stampede combo buff is the only caller left, see "Wall mutation"
above). Billy's own `SpriteRenderer` swaps to a real charging-ram pose for the charge's duration
(`Billy_left_ram1.png`/`Billy_right_ram1.png` — real dedicated art per direction, not mirrored from
one; wired via `HeadbuttThroughAbility.ramSpriteLeft`/`ramSpriteRight` and `ArtWiringBuilder.
WireBillyHeadbutt`) — only Left/Right have dedicated ram art, so an Up/Down charge leaves his sprite
on whatever frame it was on when activated (`CharacterAnimator` is disabled for the whole charge
regardless of direction, same as `BounceRollAbility`, so nothing overwrites it mid-charge). See
"Art status" for `Billy_left_ram1.png`'s own PPU import quirk (a 664x500 landscape crop from its
motion-streak lines, needing the same height-based-PPU override Billy's other art already has).

**Gerald's `PuffUpAbility` now pulsates rather than holding a flat inflated size.** Was an instant,
fixed 3x scale held for 5s; per feedback that read as "too big." Now scales via a sine wave between
normal size and `ScaleMultiplier` (2x) over `PuffDurationSeconds` (3s), completing
`PulseCyclesOverDuration` (3) full swell-then-shrink cycles — a visible "breathing" rhythm rather
than a static inflated state. The robot-defeat-on-touch behaviour applies throughout the whole
pulse, not gated to the scale peak.

**Robot mechanics abilities lean on** (`RobotBase`, additive Phase 4): `Stun(duration)`/
`IsStunned` (freezes state-cycle + movement, ignored by Defeated/Returning "eyes" — still used by
`ComboSystem`'s Full Fury, the one remaining stun-only effect), `KnockBack(direction, tiles)`/
`IsKnockedBack` (coroutine slide, stops early at a wall, then calls `ForceDefeat()` — no longer
takes a stun-duration parameter), `ForceDefeat()` (bypasses the Vulnerable-state requirement
`RegisterHit` has — used by `PuffUpAbility`, `EggHazard`, `GroundSlamAbility`, and `KnockBack`).
`RobotVisual` tints stunned/knocked-back robots with a dark flicker, same placeholder-colour
convention as Vulnerable/Defeated (knocked-back robots are mid-slide only briefly before landing
into `ForceDefeat`, so that tint is on-screen only for the slide itself now).

**Wall mutation** lives on `TileMapRenderer`, not `LevelData` — `SetTemporaryWalkable(cell, bool)`
overrides a single cell's walkability without touching the maze asset. Its only genuinely temporary
caller used to be Percy's old wall-phase ability (arm a cell walkable, revert after 2s); now that
`BounceRollAbility` has been reworked into a forward roll that never phases through walls (see
above), `SetTemporaryWalkable` is only used as the permanent backing for `DestroyWallAt(cell)` —
Gerald's Iron Stampede buff only, as of 2026-08-21 (Billy's own `HeadbuttThroughAbility` no longer
calls `DestroyWallAt` at all — it was reworked from a wall-destroy ability into a robot charge, same
shape as `BounceRollAbility`; see its own ability-table row and Art status entry) — removes the
spawned wall GameObject and never reverts.
Kept general (still takes a `walkable` bool, not `DestroyWallAt`-specific) in case a future ability
wants a genuinely temporary override again. `GetWallAt(cell)` returns the wall GameObject for
tinting — currently unused (its only caller was the old wall-phase glow), kept as public API rather
than removed.

**`DestroyWallAt` now also spawns a ground tile at the destroyed cell.** It used to only destroy the
wall GameObject and mark the cell walkable via `SetTemporaryWalkable` — `RenderMaze` always pairs a
ground tile with every non-wall cell up front, but a cell that starts as a wall and gets destroyed
mid-run never went through that pass, leaving a genuinely blank hole (the maze backdrop showing
straight through, not just an untextured square) wherever Billy's Headbutt Through or Gerald's Iron
Stampede combo broke through a wall. Reported via a gameplay screenshot showing a cluster of missing
floor tiles mid-maze; fixed by having `DestroyWallAt` instantiate the current level's own
`ResolveArtSet(...).groundPrefab` at that cell (same art-set-aware call `RenderMaze` itself uses) —
this is a runtime code fix, not a per-level data patch, so it applies to every level automatically
regardless of which character/ability destroys the wall.

**`playerMovement` in `RobotBase`/subclasses is a live property, not a cached field** — it reads
`CharacterManager.Instance.ActiveCharacterObject` every access. A cached `FindFirstObjectByType`
result (the Phase 3 approach) would go stale the instant the player swaps characters, since that
destroys and recreates the GameObject. The property keeps the exact identifier name every
subclass already used, so no subclass code needed to change.

**`ComboSystem`** tracks character-use order for the current maze (reset by `SceneController` on
`LoadLevelContent`) and detects 8 combos on `CharacterManager.OnCharacterChanged`:

| Combo | Trigger | Effect (consumed on the named ability's *next* activation) |
|---|---|---|
| Feather Storm | Cluck → Woolly | Woolly's clones drop eggs as they walk |
| Earthquake Roll | Bessie → Percy | Percy's next Bounce Roll travels 9 tiles instead of 3 |
| Skip Shatter | Ducky → Woolly | Ducky's next SkipShot spawns 2 wool clones at the destination |
| Double Slam | Bessie → Bessie (2nd+ activation via swap) | Ground Slam radius doubles to 4 tiles |
| Crossfire | Billy → Horace | His thrown horseshoe/hay bale travels twice as far (6 tiles instead of 3) |
| Iron Stampede | Bessie → Gerald | Gerald's next Feather Burst fires in all four directions (was "Puff Up destroys adjacent walls" until 2026-10-19) |
| Kick and Roll | Horace → Percy | Same buff as Earthquake Roll (9-tile roll, identical effect per GDD) |
| Full Fury | 5+ distinct characters used this maze | Immediate: every robot stunned 5s (not a "next use" buff) |

Buffs are stored as one-shot `Pending*` flags **on `ComboSystem` itself**, not on the ability
instance — a flag on e.g. `BounceRollAbility` would be lost the moment Percy is swapped away
(his GameObject is destroyed). Each affected ability calls the matching `Consume*` method at the
top of its `Execute()`.

**`ComboNotificationBanner`** (`Scripts/UI`, inside `GameplayHUD`) is the in-maze "COMBO! {name}"
text toast that fades in/out on `ComboSystem.OnComboTriggered` (2s visible, 0.3s fade each way).
**Icon art landed for 3 of the 8 combos (2026-08-30)** — `CrossFire.png`/`DoubleSlam.png`/
`KicknRoll.png` — wired via a small `(comboName, Sprite)` lookup table
(`Phase5ProjectBuilder.BuildGameplayHUD`); the banner shows the matching icon beside its text when
one exists for the triggered combo name and hides it otherwise, so the other 5 combos (Feather
Storm/Earthquake Roll/Skip Shatter/Iron Stampede/Full Fury) still show text-only until their own
art lands — same "wire whatever art has landed, fall back gracefully" convention this project uses
for character/robot art. Note `CrossFire.png`'s own artwork depicts Bessie (cow) vs. Horace (horse)
clashing, not Billy (goat) vs. Horace as the actual `Crossfire` trigger pair above — an art/lore
mismatch, not a wiring bug; it's still wired by combo NAME correctly.

**`ChooseCharacterScreen`** (`Scripts/UI`) is the real uGUI character-swap panel — see "Screens &
scene flow" below for its full description. The original Phase 4 `CharacterSwapUI` (`OnGUI`,
"functional even if not polished" per spec) was retired once this replaced it. Toggled by Tab
(via the same `InputController.OnSwapMenuToggleInput` event) or a dedicated Gameplay HUD button
(moved there from Pause 2026-08-27 — see "Screens & scene flow" below).

### Monetisation (`Scripts/Core/GameManager.cs`, `AdManager.cs`, `Scripts/UI/RevivePromptController.cs`)

The GDD's Section 11 describes 7 revenue streams (ads, IAP, cosmetic store, season pass,
cross-promotion). Coin economy, ad-SDK infrastructure (all 4 rewarded placements + interstitial),
and IAP plumbing (Remove Ads + 4 coin packs, a minimal Shop screen, Restore Purchases) now exist;
cosmetic store and season pass don't exist. A full build-order plan for the remaining phases was
reviewed and is followed — see "Ad mediation (LevelPlay + AdMob)" and "IAP plumbing" below for what's
actually built vs. still pending. The GDD's
per-level coin formula (1/level, 5/new-best, 25/daily) was deliberately **not** adopted — the
actual formula (`BaseCoinsPerLevel` 10 + `CoinsPerStar` 5 × stars, in `GameManager.
ComputeLevelResult`) predates this review and was kept as-is by choice, not an oversight. "10 coins
per boss defeated" has nothing to attach to — no boss-level feature exists — and was deliberately
left out rather than stubbed.

Two coin-spend features exist:

- **Revival on death (5 coins, `GameManager.ReviveCoinsCost`)** — the 4th death this maze (the one
  that used to call `EndLevel(false)` immediately, see the GameManager bullet above) now raises
  `GameManager.OnReviveOffered` instead and sets `ReviveDecisionPending = true`, freezing
  `Time.timeScale` (same freeze `PauseGame` uses, so robots don't roam while the faded-out
  character waits). `GameplayHUD` (subscribed in its existing `OnEnable`/`OnDisable`, alongside its
  other event subscriptions) shows `RevivePromptController`'s overlay (`Scripts/UI/
  RevivePromptController.cs`, built under `GameplayScreen` in `Phase5ProjectBuilder.
  BuildGameplayHUD`). Real art now wired: `PanelArt` uses a hanging wood-sign background
  ("Revive Prompt panel background.png") that bakes "Revive for X coins?" directly into its own
  bottom slot — the earlier version had a separate runtime coin-icon/cost-text row (`CostRow`,
  `costText`) rendering that same message on top of a plain placeholder background, which is now
  redundant and was removed (`costText` is left unwired; `RevivePromptController.Show` already
  null-checks it). Revive/Decline buttons use `Yes.png`/`No.png` (their own baked-in "Yes"/"No"
  labels — the buttons' auto-generated TMP labels are destroyed at build time, same "icon art
  replaces auto-label" convention every other icon-only button in this project uses). The panel's
  box size was originally tuned for an earlier ~2048x1940 near-square version of the background art;
  when it was replaced with a 666x375 wide banner, the box wasn't updated to match — and
  `ArtWiringBuilder.SetImageSprite` always sets `Image.Type.Sliced`, which **ignores
  `preserveAspect` entirely**, so the banner was being force-stretched into the wrong (too-tall)
  proportions until the box's own `sizeDelta` was corrected to match the art's real aspect ratio
  (and enlarged, 900x852 → 1300x731, per feedback it read as too small) — getting the box aspect
  right makes the forced Sliced stretch uniform, which is visually equivalent to `preserveAspect`
  actually working.

  **The Yes/Watch Ad/No button group was later pixel-sampled and re-tuned again** — the box-aspect
  fix above got the panel art itself sized correctly, but the button layout inside it was still
  eyeballed against the sign's *outer* wood-frame bounds rather than its actual blank parchment
  interior, leaving dead wood space above Yes and below No even though the buttons themselves looked
  reasonably positioned in isolation. Sampling the real background pixels found the readable interior
  is roughly x=[200,475]/y=[100,265] of the 666x375 source (mapping to world x=[-435,+434]/
  y=[+171,-151] at the panel's 1300x731 display scale) — the `Content` group is now 500 wide with
  84-tall buttons (was 62), 16px spacing, 20px padding, recentred at (0,+10), filling that measured
  interior evenly instead of floating a smaller block inside it.

  The Revive button is disabled up front if `SaveManager.CoinBalance <
  ReviveCoinsCost`, rather than letting the player tap it and find out. Accepting
  (`GameManager.AcceptRevive`) spends the coins and resets `DeathCountThisMaze` back to
  exactly `MaxRespawns` (not below it) — one paid extra life, not a free refill of all 3 — then
  unfreezes time and lets `PlayerHealth.DeathSequence`'s `WaitUntil(() => !ReviveDecisionPending)`
  fall through to a normal respawn. Declining (`GameManager.DeclineRevive`) unfreezes time and
  calls `EndLevel(false)` itself, same end state as before this feature existed. If nothing is
  subscribed to `OnReviveOffered` (e.g. a test harness with no `GameplayHUD`),
  `RequestRevivePrompt` auto-declines rather than leaving `ReviveDecisionPending` stuck `true`
  forever with nothing able to resolve it — a real deadlock risk otherwise, since
  `PlayerHealth`'s coroutine would `WaitUntil` on a flag nothing ever flips back.
- **Skip ability cooldown (3 coins, `GameplayHUD.SkipCooldownCoinsCost`)** — a small button sits
  just left of the ability cooldown ring, built alongside it in `BuildGameplayHUD`. Now shows
  `Btn_skipcooldown.png` (a coin + fast-forward icon) instead of just an auto-generated "-3" text
  label — the numeric label is kept on top of the icon rather than replaced by it, so the cost still
  reads clearly. Hidden/disabled whenever the active
  ability isn't on cooldown; while it is, `GameplayHUD.HandleAbilityCooldownChanged` (already
  firing every frame during a cooldown, via `AbilityBase.UpdateCooldown`) re-checks
  `SaveManager.CoinBalance >= SkipCooldownCoinsCost` on every tick, not just once when the
  cooldown started — a coin pickup mid-cooldown makes the button tappable immediately rather than
  needing the cooldown to restart first. Tapping it spends the coins then calls the new
  `AbilityBase.SkipCooldown()`, which zeroes `CooldownRemaining` by feeding it back through
  `UpdateCooldown` — this reuses that method's existing zero-crossing logic (`OnCooldownChanged`
  fire, `PlayPowerReadySfx`) so a paid skip looks and sounds identical to the cooldown finishing
  naturally, rather than needing its own duplicate "ability just became ready" logic.

  **Reworked from a separate button into a coin badge overlaid on the ability icon (2026-08-28)** —
  per direct feedback, and because `Btn_skipcooldown.png`'s art slot was reassigned to the Swap
  Character button instead. `GameplayHUD.skipCooldownButton` is now `skipCooldownCoinButton`, built
  in `BuildGameplayHUD` as a `CreateIconButton("SkipCooldownCoinBadge", ...)` child of the ability
  icon's own button (`portraitButton`), showing plain `Coin_UI.png`, anchored to the icon's own
  top-right corner and poking out slightly like a badge (later sibling than `PortraitArt`, so it
  draws on top and its own `Button` catches a tap on the badge before it can reach the ability
  button underneath). Same show/hide-on-cooldown and affordability-gated-interactable logic as
  before, just retargeted to the new field name — tapping the badge still calls
  `HandleSkipCooldownClicked()` unchanged; tapping the ability icon anywhere else still just
  attempts a normal activation (a no-op while on cooldown, same as Space).

  **Enlarged and given a continuous spin (2026-09-18)**, per direct feedback — `skipCoinBadgeSize`
  went from `abilityButtonSize * 0.4` to `* 0.55` (`Phase5ProjectBuilder.BuildGameplayHUD`), and
  `GameplayHUD.Update()` gained `RotateSkipCooldownCoinBadge()`, rotating the badge's `transform` at
  a flat 90°/sec (`Time.unscaledDeltaTime`, so it keeps spinning through Pause) whenever it's
  actually visible — draws the eye toward it as a tappable coin rather than a static icon. Rotating
  a circular sprite's `RectTransform` doesn't meaningfully change its raycast bounds, so this has no
  effect on tap detection.

Both spends go through the existing `SaveManager.SpendCoins`/`AddCoins` — no new economy plumbing,
just two new call sites.

**Coin balance display** — `GameplayHUD` now shows a running coin-balance chip (`CoinBalanceChip`,
below `ScoreText`; `Coin_Balance_Chip.png` bakes its own coin icon into the left half, a
`CoinBalanceText` TMP label sits over the right half) that polls `SaveManager.CoinBalance` every
frame (`RefreshCoinBalanceText`, same convention as `RefreshTimerText`/`AnimateScoreTowardTarget` —
`SaveManager` has no change event to hook). This is a genuinely new element, not a reskin:
`SaveManager.CoinBalance` previously had **no on-screen display anywhere** — the only places a coin
count ever appeared were the Revive prompt's baked-in cost text and the skip-cooldown button's "-3"
label, neither of which shows the player's actual running total.

**The chip's box was sized wrong from the start** — `Coin_Balance_Chip.png` is a SQUARE (500x500)
wood-frame image with a horizontal pill (icon left half / blank right half) centered inside it, not
a wide pill-shaped image on its own, but the box was originally 220x70 with `preserveAspect =
false`, assuming the art was pill-shaped — force-squashing the square wood frame into a short
banner (caught via a gameplay screenshot review). Resized to 110x110 to match the art's real
aspect, with `CoinBalanceText` repositioned over the pill's blank right half within that square
(`anchorMin (0.50, 0.33)` to `anchorMax (0.88, 0.64)`) — same "box aspect must match the art" fix
already applied to the Revive Prompt panel and Level Complete panel, and later to the Coin/Shop
buttons above and below. **Check this pattern first on any future "looks squashed" report** — a
uGUI `Image`'s box sized to an assumed aspect that doesn't match the actual uploaded art, combined
with `SetImageSprite`'s always-Sliced/ignores-`preserveAspect` behaviour, is now a recurring cause.
Enlarged again later (110x110 → 170x170, font 28 → 44 to match) per feedback it still read as too
small next to the rest of the HUD — confirmed clear of the D-pad below it before resizing (chip's
bottom edge lands well above the D-pad's top edge even at 170). `CoinBalanceText`'s anchor fractions
are unchanged, so the text region scales automatically with the chip.

**The whole wood-frame chip was replaced outright (2026-08-28)** — not resized again, removed. Per
direct feedback: a fixed-size frame can't grow to fit a large balance (a player who bought the
15,000-coin pack would overflow the parchment band no matter how the box was tuned). `GameplayHUD`'s
`CoinBalanceChip`/`Coin_Balance_Chip.png` are gone; `Phase5ProjectBuilder.BuildGameplayHUD` now
builds a self-sizing `CoinBalanceDisplay` (a `HorizontalLayoutGroup` + `ContentSizeFitter`, anchored
by its own top-right corner so it grows LEFTWARD as digits are added, never off-screen) holding a
plain `Coin_UI.png` icon and `CoinBalanceText` beside it — no fixed box for the number to outgrow.
Built self-contained here (not through `ArtWiringBuilder.SetImageSprite`) specifically so
`preserveAspect` genuinely applies with no Sliced-squash risk. `GameplayHUD.coinBalanceText` is the
only field that survived the rework — `RefreshCoinBalanceText` needed no changes.

**Same bug, sixth occurrence: `LogoImage` (2026-08-28).** `Logo.png` is a square 500×500 source,
but every screen's `LogoImage` box (Pause, Level Complete, New Character Unlock, Choose Character —
all 5 call sites) used a non-square 300×170 box, so `SetImageSprite`'s forced `Type.Sliced` was
squashing the square logo into a wide rectangle everywhere it appeared, exactly the same class of
bug as the Coin Balance Chip above. Fixed with a single shared `Phase5ProjectBuilder.
LogoImageSize` constant (square, 170 — the box's constrained/height dimension, i.e. the true prior
visual size `preserveAspect` would have rendered at if it weren't being ignored — enlarged 1.5x per
follow-up feedback) used at all 5 call sites instead of the old hardcoded `new Vector2(300f,
170f)`, so the logo now renders at a consistent square size everywhere it's shown.

**Then went through a full rework on 2026-08-23.** Sequence, in order: (1) enlarged again 170→340 (a
further 2x pass) since it still read as too small; (2) `TimerText` moved from top-right to sit
directly above `ScoreText` on the top-left (both now top-left), freeing up the chip's own new home —
top-right, in Timer's old spot; (3) a gameplay screenshot then showed 340 was too large, overlapping
the maze's own rendered tiles, so it was pulled back to 230 (still bigger than the original 170, just
no longer eating into playable space), lifted to align its top edge with `TimerText`'s (`y=-80`, was
`y=-170`); (4) **the artist replaced `Coin_Balance_Chip.png` itself** — the old horizontal-pill
layout (coin icon left half / blank right half) forced the balance number into a narrow strip that
kept wrapping onto two lines and spilling past the frame; the new art is a wood frame with the coin
icon centred near the TOP of the inner parchment and a wide blank band below it, purpose-built for
the number to sit underneath the coin. `CoinBalanceText`'s anchor fractions were re-tuned to that
new band (`(0.20, 0.18)`–`(0.80, 0.55)`, was `(0.50, 0.33)`–`(0.88, 0.64)`); (5) even with the new
layout a long balance still wrapped, so `CoinBalanceText` now has `enableWordWrapping = false` +
shrink-to-fit auto-sizing (24pt–64pt) + `TextOverflowModes.Truncate` — guarantees a single line that
shrinks rather than wraps, regardless of digit count.

### Analytics (Unity Gaming Services) (`Scripts/Core/AnalyticsManager.cs`)

`AnalyticsManager` (parallel singleton to `AdManager`/`IAPManager`/`AudioManager`, on `GameManagers`) wraps `com.unity.services.analytics` 6.3.0. Five custom events, each wired at a real call site: `level_start` (`GameManager.LoadLevel`: `level_index`, `level_name`, `is_daily_challenge`), `level_complete` (`GameManager.EndLevel(true)`: `level_index`, `stars`, `score`, `elapsed_seconds`), `level_failed` (`EndLevel(false)`: `level_index`, `elapsed_seconds`), `purchase` (`IAPManager.HandlePurchasePendingInner`: `product_id`, `price`), `ad_shown` (`AdManager` rewarded/interstitial success paths only, never a skipped/failed attempt: `placement_type`, `placement_name`). Uses `StartDataCollection()` deliberately, not `EndUserConsent.SetConsentState()` (its precompiled type's signature couldn't be verified; only a soft `[Obsolete]` warning). Every player is treated as child-directed, same UGS project-level toggle as LevelPlay; not separately confirmed for Analytics.

**Dashboard registration is done (2026-09-19)** — all 5 events + parameters exist in Unity Cloud > Analytics > Event Manager. Gotchas if re-registering (e.g. a new environment): parameters can't be created from the Parameters tab, only via an event's "+ Assign Parameter > Create New Parameter"; tick "Enable event" before Confirm; "Copy event to other environments" avoids redoing per-environment. **Event/parameter names in code and dashboard must match exactly** — a rename in `AnalyticsManager.cs` silently drops data. **Not yet verified flowing on a real device** (Android test planned first); check the Events list for Valid Events counts (can lag up to ~1h).

**Dev-build visibility (2026-09-24).** In Development Builds and the Editor only (`#if DEVELOPMENT_BUILD || UNITY_EDITOR`), `AnalyticsManager` logs `[AnalyticsManager] Initialized. userId=... sessionId=...`, `RECORDED <event>: { key=value (Type), ... }` for each event, and `DROPPED <event> (not initialized)` if an event arrives before async init finishes or after init failed. It also calls `AnalyticsService.Instance.Flush()` after each event so testers don't wait on the SDK's 60s upload timer. Release builds are unchanged. Filter with `adb logcat -d | Select-String AnalyticsManager`. Audit the same day found no consent/parental-gate code in the init path; `StartDataCollection()` throws only if the Developer Data (`EndUserConsent`) flow is active, which would show up as the existing `Unity Gaming Services init failed` warning. Pause > Quit does not fire `level_failed` (abandoned runs aren't tracked).

### Ad mediation (LevelPlay + AdMob) (`Scripts/Core/AdManager.cs`)

Unity's **Ads Mediation (LevelPlay)** package (`com.unity.services.levelplay`) is installed,
mediating **AdMob** as its network — chosen over AdMob-direct specifically because a previous app
of the developer's had thin ad fill on iOS from a single network, and fill from any one network
gets worse under child-directed treatment (below), which excludes most personalized/programmatic
demand. Mediation gives multiple networks a chance to fill each request, directly addressing that
failure mode. Unity IAP (`com.unity.purchasing`) is also installed alongside this — see "IAP
plumbing" below for what it's wired to.

**Every ad request is treated as child-directed (COPPA)** — the GDD's "8-45" target audience pulls
in under-13 users, and this was the deliberate, simpler-to-implement-correctly choice over runtime
per-user age-gating. Set in two places: the Unity Gaming Services project-level "Will this app be
targeted to children" toggle (`Project Settings > Services`, must be Yes, not the default No), and
`AdManager.Start()` calling `LevelPlay.SetMetaData("is_child_directed", "true")` /
`SetMetaData("is_deviceid_optout", "true")` **before** `LevelPlay.Init()` — both are required,
LevelPlay's SDK-level metadata doesn't inherit from the dashboard-level toggle automatically.

**Android AdMob manifest fix (2026-09-17)** — `Assets/Plugins/Android/AndroidManifest.xml` (new
file) declares the `com.google.android.gms.ads.APPLICATION_ID` meta-data tag Google Mobile Ads
requires at process start — the exact Android equivalent of `IOSPostProcessBuild.cs`'s
`GADApplicationIdentifier` fix (see "Unity Cloud Build" below), same crash-on-launch class, this
time deliberately deferred since 2026-09-14 (see the now-resolved `android_admob_manifest_gap`
memory) until Android's first real build was actually imminent — no way to verify a manifest merge
succeeds without a real build running. Value is Android's own distinct AdMob App ID
(`ca-app-pub-1264425755955045~5627051526`, confirmed via the AdMob console — different from iOS's
own `ca-app-pub-1264425755955045~9222731930`). Picked up via `useCustomMainManifest: 1` in
`ProjectSettings.asset` (was `0`, silently ignoring the file if it existed at all).

**CORRECTION (2026-09-20): that manifest shipped with no launcher activity, so the APK installed but
could not be opened.** `useCustomMainManifest: 1` makes `Assets/Plugins/Android/AndroidManifest.xml`
REPLACE Unity's generated manifest (it is not a merged overlay, despite what this file's old header
comment claimed). The 2026-09-17 version contained only the AdMob meta-data tag, so nothing declared
a `MAIN`/`LAUNCHER` activity: `adb install` succeeded, but `adb shell monkey -p com.farmfury.arcade
-c android.intent.category.LAUNCHER 1` reported "No activities found to run" and
`cmd package resolve-activity` returned "No activity found". Found on the first real Android install
of the local build. Fixed by basing the file on Unity's own template
(`<Unity>/Editor/Data/PlaybackEngines/AndroidPlayer/Apk/UnityManifest.xml`) with the AdMob tag added.
Only the `UnityPlayerGameActivity` block is kept because `androidApplicationEntry: 2` is GameActivity
(the template says to keep only the block matching Application Entry). **If Application Entry is ever
switched to Activity, swap in the `UnityPlayerActivity` block instead** - declaring the wrong one
reproduces this exact "installs but won't launch" symptom.

**Android's custom Gradle templates were also silently disabled the whole time (found and fixed
2026-09-17).** `Assets/Plugins/Android/mainTemplate.gradle`/`settingsTemplate.gradle`/
`gradleTemplate.properties` already had the Android Resolver's correctly-populated AdMob mediation
dependencies baked in (admob-adapter, ads-mobile-sdk, the maven.google.com repo, AndroidX/Jetifier
flags) — but `ProjectSettings.asset`'s `useCustomMainGradleTemplate`/`useCustomGradleSettingsTemplate`/
`useCustomGradlePropertiesTemplate` were all `0`, meaning Unity generated its own default Gradle
build with NONE of that mediation content in it, regardless of how correctly those template files
were populated. All three flipped to `1`. **If a future Android build behaves as though an
Assets/Plugins/Android template file doesn't exist at all, check these toggles first** — the file
being present and correctly populated is not sufficient on its own.

**Real, load-bearing dashboard finding (2026-09-17): both platforms' LevelPlay app entries had
ZERO ad units configured**, contradicting this section's own long-standing "fully configured"
claim, which was never actually re-verified against the live dashboard until this session. Walked
through, live, with the user: created 3 ad units per platform (Rewarded/Interstitial/Banner,
named `{Format}_Android`/`{Format}_iOS` to match `AdManager`'s existing config — those values
turned out to already be correct, see below), added AdMob as a network (Google's "Bidder
auto-setup" — sign in with the same Google account as your AdMob console, toggle on, it links
automatically, no manual ID-pasting needed) and Unity Ads as a second network (needs a LevelPlay
service-account Key ID/Secret Key pair, generated under cloud.unity.com → org settings → Service
Accounts → create one → generate a key — optional/secondary, skip if it blocks progress since AdMob
is the primary network), then — the actual missing step on both platforms — opening each network
from the app's **Instances** page and explicitly enabling/adding an instance per ad format (Google
and UnityAds both showed 0 checkmarks under Rewarded/Interstitial/Banner even after being added as
networks; only the legacy, already-sunset "ironSource" network was ever actually active). Each
AdMob instance needs that format's real AdMob ad unit ID (from apps.admob.com, a separate app
entry per platform even under one account); Unity Ads instances used its standard default
Placement IDs (`banner`/`video`/`rewardedVideo`) since this project's Unity Ads Game ID had never
been provisioned before (confirmed empty in `ProjectSettings/UnityConnectSettings.asset`
`m_IosGameId`/`m_AndroidGameId` prior to this session).

**`AdManager`'s existing `Rewarded_Android`/`Interstitial_iOS`/etc. config values turned out to
already be correct** — briefly suspected wrong (a LevelPlay "Placements" dashboard page showed IDs
that looked like they used a period separator, `Rewarded.Android`; changed the scene to match,
then reverted immediately once directly corrected — the real separator is an underscore, matching
what was already wired). **If this exact confusion resurfaces, trust the underscore form already
in `AdManager` and re-verify by zooming into the dashboard's own small grey ID text before
assuming it needs to change** — it's easy to misread at normal screenshot resolution.

**CORRECTION (2026-09-20, found on an Android device): the paragraph above was wrong for the ad unit
IDs, and it hid the real cause of the earlier "ads never fire" reports.** `Rewarded_Android`,
`Interstitial_Android`, `Banner_Android` (and the iOS equivalents) are the ad unit NAMES shown in the
LevelPlay dashboard, not IDs. The SDK's `LevelPlayRewardedAd`/`InterstitialAd`/`BannerAd`
constructors need the real **Ad Unit ID** - a 16-character lowercase alphanumeric string shown
under each ad unit's name in **Setup > Ad units** (copy icon next to it). Passing the name fails with
`LevelPlayAdError: 626, Invalid ad unit id`. The 2026-09-14 suspicion that these looked like
placeholders was right; the 2026-09-17 "already correct" conclusion was a mix-up between a name
and an ID. Values now in `Game.unity`:

| | App Key | Rewarded | Interstitial | Banner |
|---|---|---|---|---|
| Android | `27a4d0de5` | `to4jdxfmxjycdnfv` | `4q8wtohlyb0jf4oo` | `z21kopbcwhbr6eyo` |
| iOS | `28316642d` | `f3ljt71likohmw18` | `u3uls6qosvk2ta12` | `swx89u0ra6b318b9` |

**The app keys were also wrong.** The scene held `androidAppKey: 800356804` / `iosAppKey: 800356807`
(numeric keys from the older ironSource-era registration); the current LevelPlay dashboard lists the
apps as `27a4d0de5` (Android) and `28316642d` (iOS). On Android the wrong key produced `LevelPlay
Error 2110, "HTTP Error - Code: 400, Message: Bad Request"` (the init request reaches the server and
is rejected); with the right key, init succeeds (`[AdManager] LevelPlay initialized.`). **The
2026-09-18 conclusion further down - that Error 2080 on iOS is "confirmed a dashboard- or
account-side issue, not fixable by editing this project's code" - should be treated as unproven:**
iOS was sending the same kind of wrong key. The iOS key/IDs were corrected in code but iOS has NOT
been rebuilt or retested, so whether this also resolves 2080 is unknown.

`SceneCleanupBuilder.WireAdManagerConfig` holds these values (it hardcodes all eight); run
**Farm Fury Arcade > Wire AdManager Config** after editing it, save the scene, and rebuild - the
scene does not update by itself. **Where to read them:** LevelPlay dashboard > Apps (App Key under
the app name, with a platform icon) and Setup > Ad units (Ad Unit ID under each unit's name).

**Status after the fixes (Android, 2026-09-20):** init OK, all three ad units accepted, but every
load returns `LevelPlayAdError: 509, Mediation No fill` and no ad has been shown. The Google Mobile
Ads SDK is present and starting (`GoogleMobileAds: GMA(BG)` in logcat), so the AdMob adapter is built
in. logcat gives no per-network reason. Untested candidates: the apps are "Temp"/"Not live yet" and
AdMob may not serve an unpublished app; all traffic is COPPA-flagged, which removes most demand;
newly created ad units can take time to fill. To get a real per-network reason, `AdManager` now opens
LevelPlay's Test Suite after init in Development Builds/Editor only (`autoLaunchTestSuite`, gated by
`EnableTestSuite`, which is hard-false in a release build) - screenshot it to read each network's
status. That auto-launch has not been exercised on a device yet.

**Also found: the app's "Store availability" was set to "Not live yet"** on the legacy
platform.ironsrc.com dashboard (a separate, older app registration from the one described above —
both exist for this app; the numeric-App-Key one is the one actually wired into the game). Can't
be flipped to "Live app" until a real App Store listing exists (it validates the App Store URL,
which 404s pre-release) — left as "Not live yet," which is accurate for now; use LevelPlay's
`enableTestSuite`/Development Build path (see "Both platforms are fully configured" below) to test
ad creatives in the meantime rather than waiting on this.

**Even after all of the above, a live device test hit `LevelPlay Error 2080: "Init Fail - Unable
to retrieve configurations from the ironSource server. Response contains errors."`** on iOS,
immediately after finishing the dashboard changes above. Most likely a propagation delay (dashboard
network/instance changes can take up to 15–30 minutes to reach the live config servers) rather
than a real remaining gap — not yet re-tested after waiting. If it persists after a genuine wait,
re-check every network shows a clean Active status with no warning icon (the Unity Ads service-
account setup hit its own credential error mid-session and may not have landed cleanly) before
assuming a new root cause.

**Error 2080 CONFIRMED STILL OCCURRING as of 2026-09-18, disproving the propagation-delay
theory** (a real device screenshot, well over 24h after the dashboard changes above, still showed
it). Ruled out as a code cause the same day: `Game.unity`'s `androidAppKey`/`iosAppKey` were
grepped directly and confirmed byte-for-byte unchanged from the dashboard-verified values —
nothing in that session's own `Phase5ProjectBuilder.BuildAll` reruns (unrelated UI work) touched
`AdManager`'s serialized fields (`AddManagers` only adds the component if missing, never
recreates/resets an existing one). Walking the live dashboard with the user found the real gap this
time: the Instances overview page showed **ironSource** (the legacy, deprecated direct network)
with active instances for all 3 formats, but **Google (AdMob)** and **UnityAds** both showed zero
enabled instances — only the deprecated network was actually live. Drilling into AdMob's own
network page showed 3 instances (`Banner_iOS`/`Interstitial_iOS`/`Rewarded_iOS`) already configured
with real Ad Unit IDs and "Active"-looking status icons, but the page had an unsaved **Save/Cancel**
bar still showing at the bottom — the configuration had never actually been committed. This class of
bug (a form that LOOKS configured/active but was never saved) is worth checking first on any future
"LevelPlay won't init" report before assuming a new root cause — see [[ads_not_firing_investigation]]
for the full session-by-session history.

**`AdManager`** (parallel to `AudioManager` — one singleton on `GameManagers`, owns all SDK
interaction so gameplay code never touches `Unity.Services.LevelPlay` directly) wraps:
- **Rewarded ads** (`LevelPlayRewardedAd`) — load/show/auto-reload (reloads immediately in
  `OnAdClosed`, so `IsRewardedAdReady` stays accurate for UI to poll before offering a "Watch Ad"
  option). `ShowRewardedAd(placementName, onResult)`'s callback only reports success if
  `OnAdRewarded` actually fired, not just that the ad was shown and closed — a player can close a
  rewarded ad before it finishes, which should never grant the reward.
- **Interstitial ads** (`LevelPlayInterstitialAd`) — same load/show/auto-reload shape.
  `NotifyLevelLoaded(onReady)`, called from `GameManager.LoadLevel` on every level transition,
  drives a rolling counter (`SaveManager.LevelsSinceLastInterstitial`) that shows an interstitial
  every `interstitialLevelInterval` (6, configurable) levels and resets the counter either way (a
  skipped/unready ad doesn't mean the next check fires immediately). Structurally guaranteed to
  never fire mid-`GameState.Playing`, since `LoadLevel` only ever runs at a level transition.
  **`onReady` gates the actual start of play** — `GameManager.LoadLevel` sets `Time.timeScale = 0f`
  (same freeze convention `PauseGame`/`RequestRevivePrompt` use) right after spawning the level's
  content, then calls `NotifyLevelLoaded(() => Time.timeScale = 1f)`; `onReady` fires immediately
  (no perceptible pause) when no ad is due/ready, or once a shown interstitial actually closes
  (including a failed display — `OnAdDisplayFailed` also unblocks it, so a frozen caller can never
  hang waiting on an ad that never shows). Fixes an earlier bug where the interstitial displayed as
  a bare overlay while the maze kept simulating underneath it (player/robots moving, the level timer
  burning) — freezing time means the ad genuinely gates gameplay instead of just covering it, and
  since `Time.time` (what `GetElapsedSeconds` reads) doesn't advance while frozen, no level time is
  lost waiting on the ad either.

  **`AudioListener.pause` is set alongside the `Time.timeScale` freeze (2026-08-21)** — `Time.
  timeScale = 0f` alone only stops movement/animation (anything driven by scaled `Time.deltaTime`);
  `AudioSource` playback is real-time and completely unaffected by timescale, so the background
  music `ResumeBackgroundMusic()` already started earlier in `LoadLevel` (and any 0-delay robot-
  spawn SFX fired synchronously by `LoadLevelContent` just before the freeze) kept playing audibly
  under the interstitial even though gameplay itself was correctly frozen — reported via a Daily
  Challenge playtest ("I can hear it playing while the ad is running") but not actually specific to
  that flow; every interstitial-gated `LoadLevel` call had this same gap. `AudioListener.pause =
  true` is set right alongside `Time.timeScale = 0f` and cleared (`= false`) in the same `onReady`
  callback that restores `Time.timeScale = 1f` — it silences every `AudioSource` in the scene
  regardless of timescale, with zero effect on the ad's own audio (rendered natively by the ad SDK,
  entirely outside Unity's `AudioListener` pipeline).

  **`NotifyLevelLoaded` gained an 8s timeout (`InterstitialAdTimeoutSeconds`, 2026-09-08)** — same
  gap `ShowRewardedAd`'s own timeout already closed, just never applied here. Surfaced via a real
  report while testing in the Unity Editor ("the interstitial ad won't let me close it"): mediation
  SDKs generally have no native ad surface to render in the Editor at all, so `OnAdClosed`/
  `OnAdDisplayFailed` could simply never fire — and since `onReady` gates the `Time.timeScale = 0f`
  freeze above, a callback that never arrives meant the game stayed frozen forever, indistinguishable
  from a stuck ad. `onReady` is now guaranteed to fire within `InterstitialAdTimeoutSeconds`
  regardless of what the SDK does, same resolve-once-guaranteed pattern `ShowRewardedAd` uses.

- **Banner ads** (`LevelPlayBannerAd`, added 2026-09-11) — a persistent strip while Pause or Game
  Over is open, part of monetisation. Unlike Rewarded/Interstitial, a banner is loaded ONCE
  (`CreateBannerAd`, `BottomCenter` position, `LevelPlayAdSize.BANNER`, `SetRespectSafeArea(true)`,
  `SetDisplayOnLoad(false)`) and then just shown/hidden in place via `ShowBanner()`/`HideBanner()`
  — no reload cycle needed, same idea as a lamp switch rather than a one-shot firework.
  `IsBannerAdReady` is tracked manually (unlike Rewarded/Interstitial, `LevelPlayBannerAd` exposes
  no `IsAdReady()` of its own) and set from `OnAdLoaded`; `ShowBanner()` no-ops if it's not ready
  yet, same "never show a dead placement" convention every other ad entry point uses. Same
  exponential-backoff retry-on-load-failure as Rewarded/Interstitial.

  **A LevelPlay banner renders as a native overlay anchored to a screen edge — it is NOT a Unity UI
  element and cannot be nested inside a screen's own Canvas/panel art.** `PauseMenuController`/
  `LevelFailedController` call `ShowBanner()`/`HideBanner()` from `OnEnable`/`OnDisable` (not from
  each individual close path — `GameObject.SetActive(false)` always fires `OnDisable` regardless of
  which of Pause's 4 close paths triggered it, so this can't be missed by a future 5th one). Same
  "no native ad surface in the Unity Editor" limitation as every other LevelPlay ad type applies —
  it only ever renders on a real device build, never in Editor Play Mode.

  **Button rows on both screens were shifted up to leave clear room for it** — `Phase5ProjectBuilder
  .BannerAdBottomClearance` (160px, shared by `BuildPauseMenu`/`BuildLevelFailed`) raises the
  Play/Skip/Settings/Quit row's (and Level Failed's own decorative "Insert Coin" row's) bottom inset
  so neither one visually clashes with the banner strip along the bottom edge.

  **Config:** `androidBannerAdUnitId`/`iosBannerAdUnitId` (new `AdManager` Inspector fields) are
  wired via `SceneCleanupBuilder.WireAdManagerConfig` alongside the existing Rewarded/Interstitial
  placement IDs (placeholder names `Banner_Android`/`Banner_iOS`, same convention — a matching real
  placement must exist in the LevelPlay dashboard before this resolves to a real ad).

**Full-screen "combo hype" reveal, triggered on a REAL combo (`Scripts/UI/ComboHypeScreen.cs`).**
Originally shipped 2026-09-09 as an automatic banner shown right before every level began
(picking one of the 8 combo banners at random, regardless of whether the player had ever actually
triggered a combo) — reworked 2026-09-11 per direct feedback ("we had developed a design when a
user gets a combo that a page appears showing the combo artwork before going back into gameplay")
into what that original design actually called for: `ComboHypeScreen` now subscribes directly to
`ComboSystem.OnComboTriggered` and shows the page **only** the instant a real combo (two specific
characters swapped-to in the right order) actually fires, never at level start and never on an
ordinary swap. It looks up the exact `Combo_*.png` banner for the combo that just fired (matched by
name against `ComboSystem`'s own trigger strings — "Feather Storm"/"Earthquake Roll"/"Skip
Shatter"/"Double Slam"/"Crossfire"/"Iron Stampede"/"Kick and Roll"/"Full Fury"), shows it centred
over a dimmed copy of the current world's own gameplay backdrop
(`TileMapRenderer.MazeArtSet.backdropSprite`, resolved live at trigger time — same "faded scenery,
not flat black" convention `NewWorldUnlockScreen` uses), freezes `Time.timeScale` for the duration
(same convention Pause/Revive use, so robots/the level timer don't run behind it), plays the
`Combo.mp3` stinger, holds ~5s total, fades out, unfreezes, and hands control straight back to
gameplay — no callback-threading through `GameManager.LoadLevel` needed any more, since this no
longer has anything to do with level start. `GameManager.OnLevelHypeRequested` (the old
manager-raises-event plumbing this used to route through) is gone entirely; `LoadLevel`'s own
freeze gate is unchanged except that it's now purely the interstitial-ad gate described above, with
an inline comment noting the hype banner is no longer part of it. The older in-maze "COMBO!
{name}" text toast (`ComboNotificationBanner`) was removed once this full-page reveal replaced it
as the sole on-screen cue for a triggered combo.

Its root GameObject stays active for the app's whole lifetime — same "always-active, alpha-driven
visibility" convention `SceneTransitionManager`'s own `FadeOverlay` uses — rather than being
`SetActive(false)`'d like every other overlay, since starting inactive would mean its subscription
to `ComboSystem.OnComboTriggered` never happens at all. Skips the celebration entirely (rather than
showing a random/wrong banner) if no matching banner art is wired for the combo that fired.

**Real bug found and fixed (2026-09-12): the subscription itself was wired in `OnEnable`, and
silently never took effect on a real playtest** ("combos aren't firing" — the report the 2026-09-11
diagnostic-logging pass above was added to chase, without success via static review alone).
`ComboHypeScreen` lives under `Canvas`, which precedes `GameManagers` in the scene hierarchy —
Unity does **not** guarantee "every object's `Awake` before any object's `OnEnable`" across
independent root GameObjects; it interleaves `Awake`+`OnEnable` per object in roughly hierarchy
order, so this screen's `OnEnable` could run before `ComboSystem.Awake()` ever assigns
`ComboSystem.Instance`. `OnEnable`'s own `if (ComboSystem.Instance != null)` guard then silently
skipped the subscription forever — `ComboSystem`'s own detection/buff logic was firing correctly
the whole time (a buffed Percy roll genuinely went 9 tiles), but with no listener attached, no
banner/SFX ever played, reading to the player as "the combo did not kick in." Fixed by moving the
subscription into `Start()` instead — the one lifecycle method Unity guarantees runs only after
every object's `Awake()` in the scene has already completed, so `ComboSystem.Instance` is
guaranteed non-null there regardless of hierarchy order. The 2026-09-11 diagnostic `Debug.Log`
calls in `ComboSystem.RegisterCharacterSwap`/`CheckPairCombos` were removed now that the real cause
is confirmed and fixed.

**Reworked again 2026-09-11 (per direct feedback) from the full-screen "page" described above into
a lightweight in-gameplay callout** — the root GameObject has NO background Image at all now (not
even a transparent one; `BuildComboHypeScreen` builds a bare `RectTransform`, not `CreatePanel`'s
usual opaque-backed panel), so the maze/HUD stay fully visible and playable behind the banner
instead of being covered by a full-screen page. The dimmed world-backdrop lookup
(`ResolveCurrentWorldBackdrop`/`TileMapRenderer.MazeArtSet.backdropSprite`) is gone entirely — there
is no backdrop of any kind anymore, just the banner art on transparent. `Time.timeScale` is no
longer frozen for the whole ~5s hold; instead a brief real freeze (`gameStartDelaySeconds`, 0.25s,
`WaitForSecondsRealtime` so it elapses correctly even while frozen) happens right at the trigger
instant so the moment actually registers before gameplay resumes moving underneath, then the
banner fades in, holds, and fades out over a live-gameplay `totalSeconds` (3s) — `fadeSeconds`
(0.75s each way) leaves `totalSeconds - fadeSeconds*2` (1.5s) as a full-opacity hold. The
freeze-then-restore captures `Time.timeScale`'s value rather than hardcoding a restore to `1f`, so
a combo that happens to trigger while the game is already paused for an unrelated reason (shouldn't
happen in practice — combos only fire from a character swap, and `ChooseCharacterScreen` already
pauses before swapping — but defensive regardless) can't accidentally un-pause it early.

**`SaveManager` gained `AdsRemoved`** (bool, persisted — `NotifyLevelLoaded` already early-outs on
it; `IAPManager`'s Remove Ads purchase now sets it, see "IAP plumbing" below) **and
`LevelsSinceLastInterstitial`** (the rolling counter above, exposed via a getter +
`SetLevelsSinceLastInterstitial` setter rather than a plain settable property, since the
increment-vs-reset-to-0 decision belongs to `AdManager`, not `SaveManager`).

**Both platforms are fully configured** with real LevelPlay app keys and Rewarded/Interstitial
placement IDs, obtained via Unity's newer **"Placements"** dashboard flow (`cloud.unity.com`
Monetization section) — this replaced the older ironSource-style "Ad units + Instances" dashboard
flow around 2026-08-11, mid-project; if you're reading older notes/screenshots that mention
"Instances" or a `platform.supersonic.com` URL, they predate that migration. Config values are set
via `SceneCleanupBuilder.WireAdManagerConfig` (`Farm Fury Arcade > Wire AdManager Config`) rather
than hand-edited in the Inspector, since they arrived piecemeal (Android confirmed, then iOS
separately) — the tool only overwrites a field when a non-empty value is passed in, so re-running
it after only one platform's values are known never clobbers the other platform's already-set
fields back to empty.

**All 4 rewarded ad placements from the plan are now built.** No `Debug`-vs-`Release` build-config
split exists yet for ad unit IDs — `AdManager.enableTestSuite` (LevelPlay's in-app test-ad UI,
`SetMetaData("is_test_suite", "enable")`) is a single Inspector bool toggled by hand, not swapped
automatically per build type; must be turned off before cutting a real release build.

**Reported 2026-09-14 (iPhone 11 TestFlight playtest): no ad — rewarded, interstitial, or banner —
ever actually displayed.** `AdManager.cs` itself was reviewed and found clean (init sequence,
child-directed metadata, exponential backoff, timeout fallbacks all correctly wired). The likely
real cause, not yet verified against the live dashboard: `Game.unity`'s `AdManager` component has
`androidRewardedAdUnitId: Rewarded_Android` / `iosRewardedAdUnitId: Rewarded_iOS` /
`androidInterstitialAdUnitId: Interstitial_Android` / `iosInterstitialAdUnitId: Interstitial_iOS` /
`androidBannerAdUnitId: Banner_Android` / `iosBannerAdUnitId: Banner_iOS` — real LevelPlay-issued
Ad Unit IDs are normally opaque alphanumeric strings, not human-readable labels like these. Banner
was already documented above as a known placeholder; Rewarded/Interstitial are named in exactly the
same suspicious style despite this section's own "fully configured" claim two paragraphs up, which
was never re-verified against the actual dashboard. App keys (`androidAppKey: 800356804`,
`iosAppKey: 800356807`) look like genuine numeric LevelPlay App Keys by contrast. Also relevant:
`enableTestSuite` is `true` in the scene, but compiles to a hardcoded `false` outside the Editor or
a Development Build (see `AdManager.EnableTestSuite`) — a normal TestFlight archive is neither, so
the device was relying entirely on real ad fill from whatever those 6 IDs actually resolve to, with
no test-ad fallback. **Before assuming a code fix is needed here, confirm each of the 6 IDs against
the LevelPlay/ironSource dashboard directly** — if any are wrong/placeholder, the fix is re-wiring
real values via `SceneCleanupBuilder.WireAdManagerConfig`, not an `AdManager.cs` change.

**"Continue after death"** — `RevivePromptController` gained a third button (`watchAdButton`,
between Revive and Decline) alongside the existing 5-coin-revive/decline pair, hidden entirely
unless `AdManager.IsRewardedAdReady` (same never-show-a-dead-button rule the coin-affordability
check already used). Tapping it calls `AdManager.ShowRewardedAd("continue_after_death", ...)`; the
callback only grants the revive if the SDK actually confirms the reward fired (a closed-early/failed
ad leaves the prompt exactly as it was, so the player can still fall back to coins or Decline).
`GameManager.AcceptReviveViaAd()` is a sibling to `AcceptRevive()` — both now funnel through a
shared private `GrantRevive()` (reset `DeathCountThisMaze` to `MaxRespawns`, unfreeze time) so the ad
path grants the identical one-more-life effect without spending coins. The once-per-maze cap needs
no extra flag — the prompt itself only ever fires on the death that exceeds `MaxRespawns`, same
trigger condition already gating it. Uses real art: `WatchAd.png` (baked-in "Watch Ad" label, same
label-baked-into-the-button-art convention as `Yes.png`/`No.png`) wired via `ArtWiringBuilder`'s
`BtnWatchAd` constant.

**"Double coins earned"** — `LevelCompleteController` has a "2x Coins (Watch Ad)" button.
`GameManager.ClaimDoubleCoinsViaAd()` (a sibling to `AcceptRevive`/`AcceptReviveViaAd`'s pattern)
pays out a second copy of that completion's `LastLevelResult.coinsEarned` once `AdManager` confirms
the reward — an additive top-up, not a retroactive rewrite of `coinsEarned` itself.
`GameManager.DoubleCoinsClaimed` (reset every `EndLevel(true)`) stops it being claimed twice for the
same completion. Uses real icon art (`DoubleCoins.png`, a coin-stack + ×2 badge) with the "2x Coins
(Watch Ad)" text rendered at runtime on top — icon-only, not baked-in-label, since the button is
small and square.

**No longer sits inside the card's shelf** — it originally lived on `LevelComplete.png`'s shelf
below the score/stars (a 3rd stacked row alongside `ScoreText`/`StarDisplay`), but pixel-sampling
the actual art (500x500 source) showed the shelf's true blank interior is only ~y=[225,380] — a band
that was already correctly tuned for score+stars alone (`ShelfContent`'s 0.28-0.56 anchor fraction
matches it almost exactly) but had no real room for a 3rd row without reading cramped. Moved to a
standalone button on the screen's right margin instead — `PanelArt` is a square `AspectRatioFitter`
sized to the screen's height, which leaves a ~420px empty margin on each side once centred in the
1920-wide reference canvas — right-edge anchored, positioned at the same height as the score/stars
band (`anchoredPosition (-210,-113)`) so it still reads as "the thing next to your score" rather than
an unrelated floating button. `ArtWiringBuilder`'s wiring path for its icon changed accordingly, from
`LevelCompleteScreen/PanelArt/ShelfContent/DoubleCoinsButton` to `LevelCompleteScreen/
DoubleCoinsButton`.

**A "Watch Ad" label plaque was added directly under the x2 coin icon (2026-08-28)** — per
feedback, so it reads more clearly as a rewarded-ad placement. `WatchAdLabel` (a plain, non-
interactive `Image` — the coin icon above it is still the real tap target, unchanged) shows the
same `WatchAd.png` banner Gameplay HUD's own skip-cooldown-via-ad button uses, sized to its real
512×214 aspect (140×58.6). Anchored bottom-right, lifted slightly off the very bottom edge (`y=15`,
not flush at 0) and centred a touch left of the coin icon's own centre, per direct feedback.

**Moved twice more since (2026-08-29), both times as a pair (`DoubleCoinsButton` + `WatchAdLabel`
always shift by the same delta so they stay tucked together)** — first "higher and to the left"
(from `(-150, 110)` to `(-190, 150)` / label to `(-215, 55)`), then again per a screenshot asking to
"align with the right horseshoe" — the decorative horseshoe brackets baked into `LevelComplete.png`
near the card's lower-middle. `PanelArt` fills the full screen height as a centred square
(`AspectRatioFitter.FitInParent`, aspect 1), so its own bottom edge coincides with the screen's
bottom edge — pixel-estimated the horseshoe's position off the screenshot (roughly a third of the
way up the card, a modest distance in from its right edge; no visual Editor access this session,
so treat as a first-pass estimate) and moved to `(-260, 340)` / label to `(-285, 245)`.

**`WatchAdLabel` resized to exactly match `DoubleCoinsButton`'s own width and re-centred under it
(2026-08-30)** — was an independently hand-tuned 140px wide, not aligned to the icon's own
`StandardIconButtonSize` (160), and offset by a different X inset (`-285` vs. the icon's `-260`),
so the two never quite lined up. Now `watchAdLabelWidth = StandardIconButtonSize` and the label
reuses the icon's own `-260` X inset directly (same width + same offset = guaranteed same centre,
rather than two numbers kept in sync by hand) — sits 10px below the icon's own bottom edge.

**"Extra ability charge" / "skip cooldown via ad"** — per the plan doc's own text, these two listed
placements are literally the same feature ("(d) same button, ad as the free alternative to spending
coins"), not two separate ones. Built as one: a Watch Ad button in `GameplayHUD`, calling
`AbilityBase.SkipCooldown()` via `AdManager.ShowRewardedAd("skip_cooldown_via_ad", ...)` only on a
confirmed reward. Shown/hidden every tick alongside the coin button (`HandleAbilityCooldownChanged`),
gated on both "on cooldown" and `AdManager.IsRewardedAdReady`. Originally sat left of the coin button
as a small 64x64 square with a plain "AD" text label (`WatchAd.png` being a wide 512x214 banner would
have squashed unreadable at that size) — **reworked 2026-08-23**: moved to sit directly BELOW the
ability icon instead, enlarged to a 170x71 box matching `WatchAd.png`'s real aspect, and now shows
that real art (wired in `ArtWiringBuilder.WireMonetisationArt`) instead of the text label. See the
"Whole bottom-right/bottom-left cluster reworked again" bullet above for the full layout change.

### IAP plumbing (`Scripts/Core/IAPManager.cs`, `Scripts/UI/ShopController.cs`)

**App identifiers (set 2026-08-23):** `com.farmfury.arcade` for both iOS Bundle Identifier and
Android Package Name (`ProjectSettings.asset` → `applicationIdentifier` → `iPhone`/`Android`), under
the `Tenbucks_Mobile` developer account. Chosen over a company-name-based ID
(`com.tenbucksmobile.farmfuryarcade`) since the franchise's own domain (`www.farmfurygames.com` — the domain actually purchased,
confirmed 2026-09-15 and live 2026-09-20; earlier notes said `farmfury.com`, then `farmfury.games`, both wrong) will
eventually host this game plus two siblings (Rush, and the main Farm Fury title) — this pattern
gives them clean sibling IDs (`com.farmfury.rush`, `com.farmfury.main`) later. **The Android Package
Name is permanent once published to Google Play — there is no changing it after the first upload**,
unlike iOS's Bundle ID which can technically change later at the cost of losing review/ranking
continuity. Registered as an App ID in Apple's Certificates/Identifiers/Profiles first, which is
what makes it selectable in App Store Connect's own "New App" Bundle ID dropdown — that dropdown is
not free text, a common point of confusion when it doesn't show a value you just typed elsewhere.

Monetisation Build Plan Phase 3. `com.unity.purchasing` (5.4.2) uses the newer async
`UnityIAPServices`/`StoreController` API (`Connect()`, `FetchProducts()`, `PurchaseProduct()`,
`RestoreTransactions()`, event-based `OnPurchasePending`/`OnPurchaseFailed`/etc.) — not the older
`IStoreListener`/`ConfigurationBuilder` pattern older Unity IAP docs/tutorials describe. If you're
reading old sample code that implements `IStoreListener.ProcessPurchase`, it's for a different
package version; follow the pattern in `Library/PackageCache/com.unity.purchasing@.../Samples~/01
BuyingConsumables/` instead.

**`IAPManager`** (parallel to `AdManager`/`AudioManager` — singleton on `GameManagers`, owns all SDK
interaction) connects on `Start()` and fetches the product catalogue once connected: 1
non-consumable (`remove_ads`, $4.99, grants `RemoveAdsBonusCoins` = 100 per the GDD's "Includes 100
bonus coins") + 4 consumables (`coins_100` $0.99 / `coins_500` $3.99 / `coins_5000` $9.99 /
`coins_15000` $19.99 — the GDD's own Section 11 table originally also had a `coins_1500` $9.99 pack;
it was dropped and the two top packs' prices lowered in a later retuning pass, so these are no
longer the GDD's literal numbers). `HandlePurchasePending` grants the effect (`SaveManager.
AddCoins`/`AdsRemoved`) and calls `ConfirmPurchase` — same grant-then-confirm order the package's
own sample uses. `GetPriceString(productId)` returns the real localized price once the store
connection resolves metadata, falling back to this static price table until then (or forever, in
the Editor/dev builds where no real store is configured) — UI should never show a blank price.

**Remove Ads does NOT disable rewarded-ad availability** — the GDD is explicit ("Still shows
rewarded ad prompts as an option"), so only `AdManager.NotifyLevelLoaded`'s interstitial path checks
`SaveManager.AdsRemoved`; none of the 4 rewarded placements above do. `SaveManager.AdsRemoved`
already existed before this phase (added alongside the interstitial in Phase 2, per its own doc
comment above) — no new persistence needed.

**`ShopController`** replaced the old "Store is coming in Phase 6!" placeholder panel (same root
GameObject name, `StoreComingSoonOverlay`, kept for scene-path stability even though the content
changed) — a plain 3-column grid of the 5 products (2 full rows + 1), a status text row, and a
close button. **This screen is deliberately just the Phase 3 IAP purchase surface** (coin packs +
Remove Ads); the GDD's Section 11 cosmetics Store (hats/skins/trails/themes) is a separate screen,
`CosmeticStoreScreen`, reached via a "Cosmetics" button on this one — see the Cosmetics section's
own "Cosmetics Store UI" subsection. No purchase-card art exists yet for the 5 IAP products (per
the plan doc's own "Art needed" list — zero art exists here), so every button is a plain text label
(`"{displayName}\n{price}"`), same "text label until art lands" convention every other unart'd
placeholder button in this project uses. This screen itself has since been rebuilt to match a real
mockup (2026-08-20) — see "Settings / Leaderboards / Level Complete redesign" further down for that
pass's layout. **Both this "Shop" screen and "Remove Ads"' button have since moved again** — see
"Settings/Shop/Legal navigation reorg (2026-08-27)": Shop is now a navigation hub (Cash/Worlds/Ads/
Cosmetics icons) reached only via `MenuHubScreen`, the coin packs described in this paragraph live
on the new `CoinPurchaseScreen`, and Remove Ads is a direct-purchase icon on the Shop hub itself
(`ShopController.removeAdsButton`) rather than a labelled button on the coin-pack screen. The
owned/dim-once-purchased behaviour this paragraph describes is unchanged, just relocated.

**Restore Purchases was unwired from 2026-08-20 through 2026-08-23** (the Settings redesign that
week dropped its 2x3-grid button entirely, and `IAPManager.RestorePurchases` sat with no caller for
a few days), **re-wired 2026-08-23** onto Settings' then-4x2 grid, and **moved again 2026-08-27** to
`CoinPurchaseScreen` (see "Settings/Shop/Legal navigation reorg" above) — the actual IAP purchase
surface, and Apple's natural expected location for it. Still a plain text button (`"Restore
Purchases"`, no dedicated icon art) calling `IAPManager.RestorePurchases(callback)`, with a
`RestoreStatusText` row showing "Restoring..." → "Purchases restored!"/"Restore failed." — same
feedback-text convention Shop/Cosmetic purchase screens already use, not a toast (no toast system
exists in this project).

**Given real `Btn_plaque.png` art (2026-08-28)** — was a plain solid-color text button; now sits on
a wood-plaque background, moved to bottom-left just inside the safe-area guide (matching
`CreateRoundBackButton`'s own bottom-left inset, `(110, 70)`). Box sized to `Btn_plaque.png`'s real
aspect (485×256) so the art renders undistorted. Built directly here (not through `ArtWiringBuilder.
SetImageSprite`), so `Image.type` stays `Simple` with `preserveAspect` genuinely honoured — no
Sliced-squash risk. Both the "Restore Purchases" label and the status line now live INSIDE the
plaque's own footprint (retargeted to its upper/lower halves respectively, both auto-sizing) rather
than as separate elements outside it, so neither can collide with the coin-pack row above regardless
of how long the status text gets.

**Plaque and label size were independently hand-tuned, not tied together — fixed 2026-08-29** per
feedback ("ensure the plaque and 'Restore Purchases' are scaled together; the plaque can be a few
px smaller"). Both were already anchored correctly (the label uses fractional anchors of the
plaque's own rect, so they always scaled together at runtime), but nothing in the code actually
guaranteed they'd stay in sync if either was ever retuned independently, and the label had no
overflow guard. Shrunk `restorePlaqueWidth` 300→260, added `preserveAspect = true` on the plaque
Image defensively, tightened the label's fractional anchors (0.08/0.92 → 0.14/0.86) for real margin
against the plaque's rounded edge, and added `enableWordWrapping = false` +
`TextOverflowModes.Truncate` on both the label and status line (same convention `CoinBalanceText`
already uses) so a long/localized string shrinks and truncates rather than ever rendering past the
plaque's edge, regardless of device aspect.

**That fix, and a follow-up word-wrap variant, both still overflowed on an actual device screenshot
— rebuilt a third time (2026-08-30) by inverting the relationship entirely.** Both prior attempts
kept the plaque a FIXED size and tried to make the label shrink/wrap to fit it (autosizing, then
word-wrap); on-device, "Restore Purchases" kept rendering past the plaque's right edge regardless.
Now the label is fixed-size and single-line (22pt, no autosizing, no wrap) and the **plaque resizes
itself to the label's own real measured width at runtime** — `CoinPurchaseScreen.
ResizeRestoreButtonToFitLabel`, called once from `Awake()`, reads `TMP.GetPreferredValues` on the
actual live label (real font/device metrics, not a build-time guess) and sets the plaque's
`RectTransform.sizeDelta.x` to `max(restorePlaqueMinWidth, labelWidth + padding)`. This only works
because the plaque art is now `Image.Type.Sliced` with a real border (`Btn_plaque.png`'s
`spriteBorder`, set via a new `border` parameter on `ConfigureAndLoadCosmeticChromeSprite`/
`LoadUiSprite`) instead of `Type.Simple` — Simple is locked to the source file's own aspect ratio
and can't resize to arbitrary text width without either squashing the art or leaving dead space;
Sliced stretches only the straight middle section, keeping the rounded end caps undistorted at any
width. The label's text never changes at runtime ("Restore Purchases" is static, not localized in
this build), so this only ever needs to run once.

**Label rebuilt a fourth time (2026-08-31) — it wasn't actually centred on the plaque, despite the
sizing fix above being correct.** The label lived in the top ~55% of the plaque's own rect (a
carve-out that left the bottom ~45% for the status line sharing the same box), so it read as
top-anchored/off-centre rather than middle-aligned to the plaque as a whole — the sizing/resize
logic in the paragraph above was never the issue, only where the label's own rect sat within the
resized plaque. Fixed by having the label fill the WHOLE plaque rect (`(0,0)`-`(1,1)`,
`TextAlignmentOptions.Center` — already horizontal+vertical middle) and moving the status line
("Restoring...", "Purchases restored!") OUT of the plaque entirely, to its own standalone line
sitting just above it (`RestoreStatusText`, `CoinPurchaseScreen.cs`) — it's blank almost all the
time, so it no longer needs to share the plaque's vertical space with the label at all. Also shifted
the whole plaque (and its status line, which now moves with it via one shared
`restorePlaqueInsetX` constant so the two can't drift apart again) right, from `x=110` to `x=190`,
per direct feedback.

**Store-side setup status (updated 2026-08-25):** all 12 products (the original 5 + 7 cosmetic IAPs
added since — see "Cosmetics Store UI" below) are now **registered in App Store Connect** for iOS
(bundle ID `com.farmfury.arcade`, under the `Tenbucks_Mobile` team, app name `FarmFury_Arcade`,
domain `www.farmfurygames.com` will eventually host all 3 Farm Fury titles). **Google Play Console / Android
registration is in progress** — the app itself is already created in Play Console
(`com.farmfury.arcade`), but the 12 products, signing keystore, internal-testing build, and license
testers still need to be set up there the same way they were for iOS; follow the same product
ID/name/price table as the iOS setup (see the table two paragraphs up) when creating each one, since
Play doesn't distinguish Consumable/Non-Consumable at creation the way App Store Connect does — that
split lives entirely in `IAPManager.cs`'s own `ProductDefinition` list. No sandbox/license testers
added yet on either platform (blocked on having an actual build to test with — no Mac/iOS build
exists yet as of this date). `IAPManager.Connect()` still fails gracefully with a logged warning in
the Editor, expected until a real build runs against real store config. Purchase-card art and a
"Thank you" confirmation toast remain unbuilt.

**3 more products exist in code since this status was last updated** — the World Purchase IAPs
(`world_frostbitegarden`/`world_goldensunset`/`world_harvestmoon`, $3.99 each, see "World Purchase"
above) aren't registered in Play Console yet; same registration steps as the other 12 apply once
ready. **Registered in App Store Connect as of 2026-09-08** (all 15 products total now live there
for iOS) — Google Play Console remains the only store with zero products registered.

**3 more products since (2026-09-15): the Machine Cosmetics line** (`machine_tractor_clucky`/
`machine_truck_bessie`/`machine_hay_horace`, $3.99 each — see "Machine Cosmetics" above) — registered
in App Store Connect the same day, bringing the iOS total to **18 products**. Same Google Play
Console gap applies to these too.

Separately, on the **ad** side (not IAP): the ironSource Ads network (mediated via LevelPlay, see
"Ad mediation" above) was approved 2026-08-25 — the app is live and receiving inventory on iOS;
Android-side ironSource setup is still in progress on their end. This is a dashboard/network status,
not a code change — no action needed here unless Android ad unit IDs need updating later via
`SceneCleanupBuilder.WireAdManagerConfig` once that side completes.

### Merchandise (`Scripts/UI/MerchBannerController.cs`)

FarmFury franchise merchandise (T-shirts, towels, cups, posters) — a distinct revenue stream from
everything else in this section, added 2026-09-08. **Fulfillment and checkout live entirely on the
external `www.farmfurygames.com` website** — there is no in-app storefront, no cart, no payment
handling in this project, and this is deliberate: physical goods are exempt from Apple/Google's
in-app-purchase requirement (Apple Guideline 3.1.3), so this is NOT registered as an IAP product and
does not touch `IAPManager.cs` at all. Keeping it structurally separate from the real-money IAP
screens (Shop hub, Coin Purchase, Cosmetic/World Purchase) is intentional — a purchase-adjacent UI
element sitting inside those screens would invite App Review scrutiny it doesn't need to invite.

**In-app surface is a single promotional banner** (`MerchBannerController`) — "VISIT OUR STORE"
wood-sign art (`MerchBanner.png`, 666x392). **Moved to `MenuHubScreen` (2026-09-14, per direct
feedback)** — now the third stacked sign there, directly under "Shop" (reached via Main Menu's
Settings gear → the SETTINGS/Shop hub), no longer a standalone Level Select overlay. Built inline
inside `Phase5ProjectBuilder.BuildMenuHubScreen` now (the old dedicated `BuildMerchBanner` method
and its call site in `BuildLevelSelect` are both gone), sharing the exact same box size as the
Settings/Shop signs rather than its own aspect-matched size — per direct feedback all three signs
should render at one uniform size. The whole 3-sign stack was shifted up and re-spaced
(`signHeight` 230→190) to fit the third sign without running into `MenuHubScreen`'s own close
button. `LevelSelectController`'s old `merchBanner` field and its `ShowWorldSelect`/`RevealWorld`
show/hide calls (the "visible on world-select only" toggle this bullet used to describe) are gone
along with it — the banner's visibility is no longer tied to Level Select's own state at all, since
it doesn't live there anymore. **It previously lived on Level Select's world-select state
(2026-09-08 through 2026-09-14, bottom-left corner) and, before that, briefly on Main Menu** —
removed from Main Menu after a gameplay screenshot showed it sitting awkwardly in front of
`landing.png`'s baked-in character art.

Tapping it calls `Application.OpenURL("https://www.farmfurygames.com/")` (system browser, not an
in-app WebView — same hand-off pattern `LegalScreen.cs` uses for Privacy Policy/Terms), gated behind
the existing `ParentalGateController` arithmetic gate first — same convention every real-money
purchase surface in this project already uses, since this app already treats every player as
child-directed and a merch link is a real external checkout even though nothing is charged in-app.
**Update `MerchBannerController.MerchUrl`** once a real store page exists on `farmfurygames.com` —
the site (live 2026-09-20) has no `/merch` path (its Shop is an in-page stage, not a URL), so the
constant points at the home page rather than a 404.

### Cosmetics system (`Scripts/Data/CosmeticData.cs`, `CosmeticType.cs`, `Scripts/Gameplay/CharacterCosmeticRenderer.cs`, `Scripts/Editor/CosmeticWiringBuilder.cs`)

Monetisation Build Plan Phase 4 (hats/skins/trails — GDD Section 11's "Cosmetic Store,"
non-gameplay-affecting). The data model + persistence + rendering hook are built, and one real test
batch — 8 baseball caps, one per character, all Kling AI-generated — is wired end to end (see
"First real cosmetic batch" below). No Store UI, no other hat/accessory/skin art exists yet.

**"MazeTheme" (a 4th cosmetic type — buy art that reskins an existing world) was built, then fully
removed on 2026-08-25** in favor of "World Purchase" instead — buying a whole new, independently
levelled world rather than a skin for one you already have. `CosmeticType` is Hat/Skin/Trail only
now; `CosmeticData` no longer has `themeWallSprite`/`themeGroundSprite`/`themeBackdropSprite`, and
`SaveManager` no longer has `GetEquippedMazeTheme`/`SetEquippedMazeTheme`. See "World Purchase"
below for what replaced it — the mentions of MazeTheme in the historical prose immediately below
describe the original (now-removed) design, kept for context rather than rewritten.

**`CosmeticData`** (ScriptableObject) covers all 4 GDD cosmetic categories in one asset shape
(`CosmeticType`: Hat, Skin, Trail, MazeTheme) rather than one class per category, since they share
enough fields (id, displayName, coinCost, previewSprite) that a single asset with per-type fields
left unused by the other types was simpler than 4 near-duplicate ScriptableObjects. Hat/Skin are
per-character (`character` field) — one asset per (style, character) pair, e.g. "Cowboy Hat,
Cluck" and "Cowboy Hat, Bessie" are two separate assets sharing a `setId` so the Store can group/
price them together while ownership is still tracked per exact asset. Trail is character-agnostic.
MazeTheme is per-world (`mazeType` field instead of `character`). `hatFrames`/`skinFrames` follow
the same 8-entry `[Up0,Up1,Down0,Down1,Left0,Left1,Right0,Right1]` order as
`CharacterData.walkAnimationFrames` so a hat/skin can be looked up with the exact same direction
index the base character animation is already using. Loaded via `DataManager.GetCosmeticData`/
`GetAllCosmetics`/`GetCosmeticsForCharacter`/`GetCosmeticsByType`, same
`Resources.LoadAll<T>("Cosmetics")` convention as Level/Character/RobotData — assets must live
under `ScriptableObjects/Resources/Cosmetics/` once any exist. **`cosmeticId` must never be renamed
after a player could own it** — it's the PlayerPrefs ownership key, so a rename orphans save data.

**`SaveManager`** owns ownership (`IsCosmeticOwned`/`SetCosmeticOwned`) and equip state:
`PurchaseCosmetic(CosmeticData)` spends coins via the existing `SpendCoins` and grants ownership in
one call (returns `false` on already-owned/unaffordable/null, same affordability-gate convention as
every other coin spend in this project). Equipped state is per-character for Hat/Skin
(`GetEquippedCosmetic`/`SetEquippedCosmetic`), global for Trail (`GetEquippedTrail`), per-world for
MazeTheme (`GetEquippedMazeTheme`) — three different persisted-string PlayerPrefs shapes because
the "who does this equip apply to" axis genuinely differs per type. `ResetAllProgressKeys` sweeps
every equip slot (enumerable via `CharacterType`/`MazeType`) but **cannot sweep cosmetic ownership
itself** — `cosmeticId` is an arbitrary string with no enumerable range, and the reset method is
static (no live `DataManager` to ask for the full catalogue when called from Edit mode). A "Reset
Progress" today leaves purchased cosmetics owned; revisit only if a true full wipe is ever needed.

**Rendering hook, two halves:**
- **Skin** — `CharacterAnimator.SetCosmeticFrameOverride(Sprite[] skinFrames)` replaces
  `characterData.walkAnimationFrames` entirely (not layered) whenever a full 8-entry array is
  passed; `null` reverts to the character's own base art. A skin is a full recolor, so replacement
  is correct — no separate "skin" SpriteRenderer exists.
- **Hat** — `CharacterCosmeticRenderer` (new sibling component to `CharacterAnimator`, not yet
  added to any character prefab) owns a child `EquippedHat` GameObject with its own
  `SpriteRenderer`, sorted one order above the character's own. Every `LateUpdate` it reads
  `CharacterAnimator.CurrentDisplayDirection`/`CurrentFrameIndex`/`IsFlippedX` (three new public
  members `CharacterAnimator` exposes for exactly this) and picks the matching `hatFrames` slice, so
  the hat can never visibly desync from the base walk-cycle frame it's tracking. `Refresh()` re-reads
  `SaveManager`'s equipped Hat/Skin for this character — called from `CharacterBase.Initialize`
  (after `characterType` is set), so every spawn/swap picks up the current equip state
  automatically, the same way `CharacterAnimator.SetCharacterData` already does.

**Positioning convention for hat/accessory art:** author each prop on the exact same 500×500
transparent canvas every character's own directional art already uses, positioned within that
canvas exactly where it would sit if drawn directly onto that character's real front sprite (trace
against the real file as a guide layer, then delete the guide before export). Since Unity's sprite
pivot defaults to center and this project's PPU convention (`ArtWiringBuilder`) always matches a
sprite's own pixel width, two 500×500 center-pivoted sprites share the same coordinate space — a
correctly-positioned hat would need `CosmeticData.hatOffset`/`hatScale` at their `(0, 0.35)`/`1`
defaults with no per-character tuning at all. **The actual first batch of Kling art didn't follow
this convention** — see below — so in practice every real cosmetic so far needed both fields
manually tuned per character.

**`hatOffset`/`hatScale` live on `CosmeticData` itself, not on `CharacterCosmeticRenderer`** — a
sombrero and a party hat don't sit at the same height on the same character either, so a single
shared value on the renderer component was wrong from the start and was replaced before any real
art landed.

**First real cosmetic batch (baseball caps, all 8 characters):** the Kling-generated art
(`Assets/_Project/Sprites/Cosmetics/Cosmetics_Type_Hat/Baseball_*.png`) came back as large
standalone prop renders filling most of their own 500×500 canvas, not pre-scaled/positioned to any
specific character's head (i.e. it didn't follow the tracing convention above) — every cap needed a
real `hatScale` well below 1 and a hand-picked `hatOffset.y`. `CosmeticWiringBuilder`
(`Farm Fury Arcade > Wire Cosmetic Art (Baseball Caps)`) is the one-off tool that imports the 8
sprites (same `ConfigureSpriteImporters`-style PPU-equals-texture-width pass `ArtWiringBuilder`
already uses), creates the 8 `CosmeticData_BaseballCap_<Character>.asset` files under
`ScriptableObjects/Resources/Cosmetics/`, and adds `CharacterCosmeticRenderer` to all 8 character
prefabs. Its `hatOffset`/`hatScale` table is **first-pass
eyeballed values** (this session has no visual Editor/Play mode access to verify a live render
against) — expect to nudge them per character once actually seen in Play mode; that's a plain
Inspector edit on the asset, no rebuild required. Re-run the tool (idempotent) after adding more
sprites under the same folder to extend it to another hat style. **First playtest feedback (2026-
08-18): caps sat too low, sunk toward the face on every character** — `hatOffset.y` raised by a
flat +0.15 world units across all 8 entries as a first-pass correction (still eyeballed, no live
render access this session either — re-tune further if it overshoots).

**Baseball caps now require a real coin purchase (50 each)** — see "Cosmetics Store UI" below.
`CosmeticWiringBuilder.WireBaseballCaps` no longer calls `SaveManager.DebugForceEquipForTesting`
for them; that call is still available for future ad-hoc testing, just not used by this shipped
content path anymore.

**Baseball caps were pulled from active testing (2026-08-19)**, per feedback — "we will test this
later" once `hatOffset`/`hatScale` get a proper tuning pass with real Play mode access.
`SceneCleanupBuilder.UnequipAllHatsForTesting` (`Farm Fury Arcade > Debug > Unequip All Hats
(Testing)`) clears the equipped-Hat PlayerPrefs key for all 8 characters — a defensive step since
`WireBaseballCaps` hasn't force-equipped them since the coin-purchase change above, but any local
Editor/device session that ran an older build (or manually equipped one for a screenshot) still had
the equip flag sitting in PlayerPrefs independent of code changes. This doesn't delete the
`CosmeticData` assets, `CharacterCosmeticRenderer` components, or Store purchasability — the feature
stays fully intact to resume testing later, this only unequips it.

**`SaveManager.DebugForceEquipForTesting(CosmeticType, CharacterType, cosmeticId)`** is a
testing-only static helper (same static/Edit-mode-safe convention as `ResetAllProgressKeys`) that
grants ownership and equips a cosmetic directly via PlayerPrefs, bypassing
`PurchaseCosmetic`/`SpendCoins` entirely. Don't call it from real gameplay code — it exists so
editor tooling can pre-equip freshly-authored cosmetics before any Store UI exists to do it the
real way.

**Trail cosmetics (originally 4, character-agnostic):** `CosmeticWiringBuilder.WireTrails` wires
`CornHuskTrail.png`/`EmberTrail.png`/`SparkleDust.png`/`RainbowRibbon.png` (dropped in under
`Sprites/Cosmetics/CosmeticType.Trail/`) as real `CosmeticData` assets with first-pass coin pricing
(Corn Husk 60, Ember 100, Sparkle Dust 100, Rainbow Ribbon 150 — "Rainbow" already means the rarest
tier elsewhere in this game, power pellets, so it's priced highest; not from any design doc, easy
to retune per-asset). `trailEffectPrefab` is left null on all of them — see "Not built yet" below,
there's still no Trail rendering hook, so equipping one persists correctly (ownership + equip
state) but has no visible effect in gameplay yet. **Confetti Trail and Bubbles Trail were added as
a 5th/6th trail 2026-09-11** — see the "Hat/trail expansion" section above for the full writeup;
`coinCost` is unused dead weight on every trail now regardless (all 6 sell via real-money IAP, see
`IAPManager`'s Trail\*ProductId constants), kept populated on each entry only for consistency with
the original 4.

### Cosmetics Store UI (2026-08-20 redesign, consolidated 2026-08-30 — `Scripts/UI/CosmeticPurchaseScreen.cs`)

**Rebuilt from scratch to match a new set of Canva mockups exactly** — the tab-based
`CosmeticStoreScreen`/`CosmeticCardController` (coin-priced, scrolling card row, Hat/Trail/
MazeTheme tabs) is gone entirely, along with the old plain-text-button `ShopController` grid. Both
were replaced by 4 flat, purpose-built screens, each reusing `landing.png` as its background (same
art as Main Menu) with a wood-sign title and framed purchase items on top — all baked directly at
Editor-tool construction time (`Phase5ProjectBuilder`'s `BuildShopOverlay`/
`BuildCosmeticsHubScreen`/`BuildCosmeticPurchaseScreen`, self-contained the same way
`CosmeticWiringBuilder.ConfigureAndLoadSprite` is, so `ArtWiringBuilder` has nothing left to wire
for any of these 4 screens):

1. **Shop** (`StoreComingSoonOverlay`, `ShopController`) — `ShopBanner.png` sign, 4 self-contained
   coin-pack plaques (`100.png`/`500.png`/`5000.png`/`15000.png`, each already bakes in its own
   coin count + $ price, so no separate label text is built on top the way the old text-button
   version needed), a `Btn_Cosmetics.png` button opening the Cosmetics hub, and a round back
   button. Reached from Main Menu's own Shop button, unchanged. **Remove Ads got its own purchase
   surface back on 2026-08-23** — the original mockup only showed the 4 coin packs + Cosmetics, so
   this IAP product went unsold for a while despite existing in `IAPManager`; a `RemoveAdsButton`
   (plain text label, no dedicated icon art yet) now sits beside the Cosmetics button, disabling
   itself and relabeling to "Ads Removed" once `SaveManager.AdsRemoved` is true.
   `ShopController.purchaseButtons` (renamed from `coinPackButtons`) is generic now — any IAP
   product id + its Button, not coin-pack-specific.
2. **Cosmetics** (`CosmeticsHubScreen` GameObject, `Phase5ProjectBuilder.BuildCosmeticsHubScreen`) —
   **consolidated into one flat screen (2026-08-30)**, per a new mockup: a `Cosmetics.png` sign and
   all 7 hat/trail items directly tappable on one screen (3 hats in a top row — Sombrero/Baseball
   Cap/Cowboy Hat — 4 trails in a row below — Rainbow Ribbon/Sparkle Dust/Corn Husk/Ember). The
   separate Hats/Trails sub-screens described in points 3-4 below (and this screen's own old 2-icon
   `Hat_Icon.png`/`Trails_Tab_Icon.png` navigation, plus the `MazeThemeTab.png` "map" icon already
   removed on 2026-08-25) are all gone — `CosmeticsHubScreen.cs` (the navigation script) was deleted
   outright, and this GameObject now carries a `CosmeticPurchaseScreen` component directly (see
   point 3 below), just with all 7 items instead of 3-or-4 split across two screens. Background is
   the standard dimmed `Landing_Opacity.png` (an earlier pass used full-brightness `landing.png` to
   match the mockup's vividness, but that read inconsistent with every other screen in this family
   and was corrected). Reached via Shop's Cosmetics button, layered on top of it (same "overlay on
   top of overlay" convention `ChooseCharacterScreen` uses over Pause).
3. **Item art now bakes in its own price, no shared price plaque** — each of the 7 items got new
   self-contained art (`sombrero_price.png`/`baseball_price.png`/`cowboy_price.png`/
   `RainbowRibbon_price.png`/`SparkleDust_Price.png`/`CornHusk_price.png`/`EmberTrail_price.png`,
   under `Sprites/Cosmetics/` directly) replacing the old `Frame*.png` icon + shared `3.99.png`
   price-plaque pair the separate Hats/Trails screens used — each new image already shows the icon
   AND its price ($1.99, not the old $3.99) baked into one hanging wood-plaque graphic, so no
   breadcrumb icon or separate price sign is built at all anymore. The old `Frame*Trail.png` files
   were deleted from disk (the corresponding hat `Frame*.png` files are untouched — still used
   elsewhere, see the Cowboy Hat/Sombrero bullet below). **`IAPManager.FallbackPrices` for these 7
   products was updated to `$1.99` on 2026-09-06** (had drifted from the art for a while, tracked
   as a known gap) — still update the real store-side price for each product in App Store Connect
   and Google Play Console separately if that hasn't been done yet; the fallback string only shows
   before a real store connection resolves (or permanently, in the Editor/dev builds with no store
   configured) — a connected store always returns its own live localized price in preference to
   this fallback.

**`CosmeticPurchaseScreen` is one generic component** — reused by this consolidated Cosmetics
screen, and also by the World Purchase screen (3 items at their own real $3.99 price plaque, since
that art wasn't baked with a price the way the 7 cosmetics items now are). An array of
`(productId, Button)` pairs, a status text, and a close button; tapping an item calls
`IAPManager.PurchaseProduct(productId)` directly (no separate confirm step, no owned/equipped state
shown — a `NonConsumable` re-purchase attempt is handled store-side). All cosmetic purchase/grant
logic lives in `IAPManager` itself (`GrantBaseballCapSet`/`GrantAndEquipHat`/`GrantAndEquipTrail`,
called from `HandlePurchasePending`) rather than in the UI layer — the screen only kicks off a
purchase and shows processing/success/failure feedback, matching `ShopController`'s coin-pack
pattern.

**Cosmetics moved off the coin-priced `SaveManager.PurchaseCosmetic` flow onto real-money IAP** —
every hat/trail in the new mockups bakes in a `$` price, not a coin cost, so `IAPManager` gained 7
new `NonConsumable` products (`hat_baseball_cap`/`hat_cowboy_hat`/`hat_sombrero`/`trail_cornhusk`/
`trail_ember`/`trail_sparkledust`/`trail_rainbowribbon`, originally $3.99 fallback price, updated to
$1.99 on 2026-09-06 to match the baked-in art price — see the Cowboy Hat/Sombrero bullet above)
alongside the
existing coin packs + Remove Ads. `CosmeticData.coinCost` still exists on every asset but is unused
for these — `0` on the two new universal hats, still its old value (unused) on the 8 baseball caps
and 4 trails.

**Baseball Cap is bought once as a whole style, not per character** — `IAPManager.
GrantBaseballCapSet` grants ownership of every character's own `baseball_cap_<character>`
`CosmeticData` (the existing 8 per-character assets from `CosmeticWiringBuilder.WireBaseballCaps`,
unchanged) in one purchase, then auto-equips whichever character is currently active.

**Cowboy Hat and Sombrero are single universal `CosmeticData` assets** (`cowboy_hat`/
`sombrero_hat`, `CosmeticWiringBuilder.WireUniversalHats`, `Farm Fury Arcade > Wire Cosmetic Art
(Universal Hats)`) — unlike the baseball caps, no per-character art exists for either style, so one
asset covers every character (the `character` field is left at its enum default and simply
unused). The in-game overlay sprite for each is the **unframed** source art (no wood-frame
border) — `kling_20260818_IMAGE_Prop_shots_3923_0.png` (Cowboy Hat) and
`kling_20260818_IMAGE_isolated_g_4590_0.png` (Sombrero), both found by matching pixel content
against the corresponding `Frame*.png` icon since neither was named to make the pairing obvious.
The `Frame*.png` files (icon + wood frame baked into one image) are used only as the Shop's own
purchase-button art, wired directly in `Phase5ProjectBuilder`, never as the equipped sprite.
`hatOffset`/`hatScale` are first-pass eyeballed the same way the baseball caps' were (no visual
Editor/Play mode access this session) — expect to nudge per the same "plain Inspector edit, no
rebuild required" workflow.

**Sombrero's source file was deleted and replaced (2026-09-08).**
`kling_20260818_IMAGE_isolated_g_4590_0.png` no longer exists on disk — the artist dropped in 4 new
re-generated variants instead (`Sombrero_1.png` through `_4.png`, under the same
`Cosmetics_Type_Hat/` folder: classic red/green/tan, cow-print, pink/green floral, and orange with
pom-poms). Since `CosmeticData_sombrero_hat.asset` still referenced the deleted file's GUID, the
hat silently stopped rendering (a broken sprite reference, not a code bug — `CharacterCosmeticRenderer`'s
own `Refresh()`/live-testing path was working correctly the whole time). `WireUniversalHats`'s
Sombrero entry now points to `Sombrero_1.png` (the classic design — picked as the most immediately
recognisable of the 4 for a universal, every-character asset); `_2`/`_3`/`_4` are real, usable art
too if a second sombrero style or a different look is ever wanted. **`hatOffset`/`hatScale`
re-tuned against two real gameplay screenshots** (first actual visual verification either universal
hat has had): `hatScale` 0.62 → 1.15 (was a barely-visible speck), `hatOffset.y` went 0.55 → 0.35
(too far, dropped over the character's face) → 0.45 (confirmed correct scale, offset raised back
partway) → **0.65** (still reading too low once more characters were checked — see the
per-character override note below). Re-run `Wire Cosmetic Art (Universal Hats)` any time these
values change in code — the `.asset` file only updates when that tool actually runs.

**Per-character positioning overrides for universal hats (2026-09-08).** A single `hatOffset`/
`hatScale` on one shared `CosmeticData` asset was never going to fit every character's head
equally — confirmed once real gameplay screenshots showed the Sombrero specifically mis-fit on
Percy (floating well above his head, oversized), then Woolly, then Bessie. `CosmeticData` gained
`CharacterHatOverride[] characterHatOverrides` (a new `[System.Serializable] struct
CharacterHatOverride { character, hatOffset, hatScale }`, defined alongside `CosmeticData` in
`Data/CosmeticData.cs`) — a character with an entry here uses it instead of the asset's shared
`hatOffset`/`hatScale`; a character with no entry falls back to the shared value as before.
`CharacterCosmeticRenderer.ResolveHatOffsetAndScale` (called from `Refresh()`) does the lookup.
Per-character baseball caps never need an entry here — each of those already has its own
dedicated `CosmeticData` asset with its own `hatOffset`/`hatScale`, tuned for exactly one
character; this mechanism only matters for a hat shared across all 8 (Cowboy Hat/Sombrero).

`CosmeticWiringBuilder.SombreroCharacterOverrides` holds the current entries, wired onto
`CosmeticData_sombrero_hat.characterHatOverrides` by `WireUniversalHats`. Went through several
rounds of "too low"/"too high" feedback (all offset.y, no visual Editor access this session — every
value here is a first-pass estimate against a screenshot, expect further nudges):

| Character | hatOffset.y | hatScale | Notes |
|---|---|---|---|
| Percy | 0.75 | 0.85 | His own baseball cap uses 0.51/0.77 for a snug fit; sombrero's wide brim still renders smaller than the 1.15 universal default |
| Woolly | 0.60 | 1.0 | His baseball cap scale (0.96, the largest of the 8) meant width was already close; only height needed correcting |
| Bessie | 0.80 | 0.64 | Smallest baseball-cap scale of the 8 (0.58) — the 1.15 universal scale was wildly oversized/off to the side on her |
| Cluck | 0.58 | 1.15 | Only a small downward nudge from the shared 0.65 default — she read "slightly too high," not badly mis-fit like the other 3 |

Ducky/Horace/Gerald/Billy have no override yet and use the shared 0.65/1.15 default — add entries
to `SombreroCharacterOverrides` as each gets checked in Play mode, same "we will reposition for
every character" plan stated when this mechanism was built.

**Not built yet:**
- No Skin or MazeTheme `CosmeticData` assets exist yet, and neither has a Store surface in the new
  design either (no Skin screen at all; MazeTheme's icon is present but deliberately unwired — see
  above). A full Kling AI prompt set for the whole remaining Phase 4 art list (24 accessories,
  8 skins, 12 maze-theme assets, 3 more hat styles × 8 characters) was drafted separately — ask for
  it if it's not already at hand (also saved as a cross-session memory pointer to the published
  prompt list).
- ~~No Trail rendering hook~~ — **added 2026-08-25.** `CharacterCosmeticRenderer` now also reads
  `SaveManager.GetEquippedTrail()` in `Refresh()` and renders it: if the equipped `CosmeticData.
  trailEffectPrefab` is set, it's instantiated as a child (real VFX art path, unused so far — none
  of the 4 trail assets has one yet); otherwise it falls back to a built-in `TrailRenderer`
  (`EquippedTrail` child, `Sprites/Default` material, sorted one order behind the character) tinted
  per `cosmeticId` — tan for Corn Husk, orange for Ember, pale cyan for Sparkle Dust, and a
  continuously cycling hue for Rainbow Ribbon — same "procedural placeholder until dedicated VFX
  art lands" convention `PelletCollectBurst` already used for rare power pellets. `IAPManager.
  GrantAndEquipTrail` now calls `Refresh()` after equipping, same as the Hat purchase path, so a
  freshly bought trail shows immediately without needing a character swap.

  **Real uploaded trail art now used instead of the flat colour line (2026-09-08).** The 4
  `CornHuskTrail.png`/`EmberTrail.png`/`SparkleDust.png`/`RainbowRibbon.png` files had been sitting
  on disk since 2026-08-20, wired only into `CosmeticData.previewSprite` (the Store icon) — a stale
  comment in `CosmeticWiringBuilder.WireTrails` said `trailEffectPrefab` was "intentionally left
  null... since no trail-rendering hook exists yet," which was true when written but never revisited
  once the hook above actually landed 5 days later. `CharacterCosmeticRenderer.ApplyTrail` now
  checks in order: `trailEffectPrefab` (future dedicated VFX) → **`previewSprite`, spawning
  `CosmeticTrailGhost` fading afterimages of the real art as the character moves** (new, this
  session) → the flat procedural colour line, now only a last-resort fallback that no shipped trail
  actually reaches. Tuned twice against direct feedback: first pass optimised density (`
  GhostSpawnDistance` 0.35→0.18, closing gaps) which fixed "too light/sparse" but made each ghost's
  actual artwork blur into its neighbours and read as an indistinct smear; second pass inverted the
  trade — fewer, bigger, more spaced-out ghosts (`GhostScale` 0.5→1.0, `GhostSpawnDistance` back up
  to 0.4, `GhostLifetimeSeconds` 0.45→0.7) so each one is large enough to actually read as the real
  art. `CosmeticTrailGhost` itself darkens each ghost (`DarkenMultiplier` 0.7) and holds full opacity
  for the first 45% of its life before fading, rather than dimming from the instant it spawns.

**`SaveManager.DebugForceEquipForTesting` had a real bug for `CosmeticType.Trail` (found and fixed
2026-08-26).** It routed every cosmetic type through `EquippedKeyPrefix(type)`, which only
distinguishes Skin vs. Hat and silently defaults anything else — including Trail — to the Hat
PlayerPrefs key. Since Trail is character-agnostic/global (`FFA_EquippedTrail_global`, not
per-character like Hat/Skin), calling this helper with `CosmeticType.Trail` wrote to the wrong key
entirely and `GetEquippedTrail()` never saw it — the trail silently never equipped. Fixed by
special-casing `CosmeticType.Trail` to write `EquippedTrailKeyPrefix + "global"` directly.
**Trail testing tooling**: `Farm Fury Arcade > Debug > Equip Trail (Testing) > Corn Husk / Ember /
Sparkle Dust / Rainbow Ribbon / None (Clear)` (`SceneCleanupBuilder`) force-equips one trail via the
now-fixed helper, bypassing `IAPManager.PurchaseProduct` — no real store connection exists in the
Editor, so this is the only way to visually test trails without a real device build. **Hat testing
tooling** (2026-09-08, mirrors the above): `Farm Fury Arcade > Debug > Equip Hat (Testing) >
Baseball Cap / Cowboy Hat / Sombrero (Active Character) / None (Clear Active Character)` — unlike
Trail (global), Hat is equipped per-character, so these resolve `CharacterManager.Instance.
ActiveCharacter` (falling back to Cluck in Edit mode) and, if a live Play-mode character exists,
call `CharacterCosmeticRenderer.Refresh()` on it directly so the equip is visible immediately with
no manual character-swap/level-reload step needed.

**`SaveManager.DebugForceEquipForTesting` had a second real bug (found and fixed 2026-09-11):
ownership granted here could silently revert itself back to "not owned" on the very next check.**
It wrote ownership via a raw, unprotected `PlayerPrefs.SetInt(CosmeticOwnedKeyPrefix + cosmeticId,
1)`, bypassing the checksum write `SetCosmeticOwned`'s own `SetProtectedInt` does (see the economy-
integrity checksum system, `Scripts/Core/SaveManager.cs`'s own "Economy integrity" region doc
comment). Any earlier `IsCosmeticOwned(cosmeticId)` check made while the item was still genuinely
unowned (both `CosmeticPurchaseScreen`'s owned-badge refresh and `LockerScreen`'s own tile filter —
see its own section above — check every catalog item's ownership on every screen open) already
self-heals by writing a checksum for value `0` the first time it's asked. This debug helper's later
raw write to `1` then desynced from that checksum, so the very next real `IsCosmeticOwned` call
treated it as tampered/corrupted and silently reset it back to `false` — while the separate,
unprotected equip flags (`SetEquippedCosmetic`/`SetEquippedTrail`) were untouched, so a character
kept visibly wearing/trailing a cosmetic that ownership checks now denied owning (reported via
Bessie's baseball cap + a trail vanishing from the newly owned-only Locker grid — see that section
above). Fixed by routing this helper through the same protected `SetProtectedBool` setter
`SetCosmeticOwned` uses (already `private static` in the same class, no instance needed) instead of
the raw `PlayerPrefs` write. A save already in the corrupted split-state is repaired automatically
by a new `SaveManager.RepairEquippedCosmeticOwnership()`, called once from every `LoadProgress()`:
for every per-character Hat/Skin equip slot and the global Trail slot, if something is currently
equipped but `IsCosmeticOwned` denies it, ownership is restored — "equipped implies owned" is a
real invariant nothing should ever violate, so this is cheap and a no-op on an already-consistent
save.

**Real bug found and fixed (2026-09-08): `CharacterCosmeticRenderer` was missing from all 8
character prefabs**, despite `CosmeticWiringBuilder.WireBaseballCaps`/`WireUniversalHats` both
being designed to add it via the standard `LoadPrefabContents → AddComponent → SaveAsPrefabAsset`
round-trip. Since `CharacterBase.Initialize` calls `GetComponent<CharacterCosmeticRenderer>()?.
Refresh()` with a null-conditional, a missing component means the call silently no-ops — no error,
no warning, an equipped Trail/Hat just never renders. Root cause: `Phase4ProjectBuilder.BuildAll`
rebuilds all 7 non-Cluck character prefabs from scratch and knows nothing about cosmetics, so
running it any time after the cosmetic wiring tools silently wipes the component back out — same
"Phase rebuild resets earlier Editor-tool wiring" class of bug already documented elsewhere in this
file (robot spawns, Cluck's ability components). Fixed by re-running `Wire Cosmetic Art (Universal
Hats)`, which unconditionally loops over all 8 `CharacterType`s regardless of hat-sprite
availability. **If a cosmetic silently "isn't rendering" with zero console error, check this first**
— verify `CharacterCosmeticRenderer` is actually present on the relevant prefab before suspecting
the `CosmeticData` asset or the rendering code itself.

**Recurred 2026-09-17, found via a real iPhone playtest** ("when a cosmetic is purchased it doesn't
want to render on Percy or Woolly so far — it only is working on Clucky and Bessie"). Checked all 8
prefabs directly: `CharacterCosmeticRenderer` was present on Cluck/Bessie/Horace only, missing again
from Percy/Woolly/Ducky/Gerald/Billy — almost certainly a `Phase4ProjectBuilder.BuildAll` rerun
(likely during the Horseshoe Throw/Machine Cosmetics rework session, which happened to re-touch
Cluck/Bessie/Horace's prefabs directly via `MachineWiringBuilder`, incidentally preserving/re-adding
the component on just those 3). Same fix, same tool (`Wire Cosmetic Art (Universal Hats)`) — re-ran
it, confirmed all 8 prefabs have the component again before committing. **This is now a recurring
regression class specifically tied to `Phase4ProjectBuilder.BuildAll`** — after any future run of
that tool, re-verify `CharacterCosmeticRenderer` is present on all 8 character prefabs (a one-line
`grep -c CharacterCosmeticRenderer` per prefab is enough) before assuming cosmetics still work,
rather than waiting for another playtest report to catch it.
- `TileMapRenderer` doesn't yet consume `CosmeticData.themeWallSprite`/`themeGroundSprite`/
  `themeBackdropSprite` — MazeTheme equip state would persist in `SaveManager` but nothing reads it
  at render time yet, moot until MazeTheme assets exist anyway.
- Hat art is single-orientation only for 6 of the 8 baseball caps and both universal hats (one
  sprite reused across all 8 `hatFrames` slots) — it won't turn/flip meaningfully with the
  character; matches the "no dedicated directional art yet" fallback convention several base
  characters already use. **Ducky and Woolly's baseball caps are the exception (2026-09-09)** —
  see `CosmeticData.mirrorLeftHatForRight` below.
- ~~No owned/equipped visual state on the new purchase screens~~ — **added 2026-09-09.**
  `CosmeticPurchaseScreen` now overlays the real `EquippedBadge_Icon.png` (the same file the old
  `CosmeticCardController` used, still living on disk under `Sprites/Cosmetics/`, just never wired
  into anything until now) top-left on any item button whose product is already owned —
  `RefreshOwnedBadges()` builds one badge child per `itemButtons` entry at `Awake()` (sized as a
  fraction of that button's own width, since this same component backs both the Cosmetics hub's
  170px icons and World Purchase's 350px shields) and re-checks ownership on every `OnEnable()` and
  right after `HandlePurchaseSucceeded` fires, so a badge appears immediately without needing to
  close/reopen the screen. `IsProductOwned(productId)` is a plain switch covering all three product
  families this screen is ever used for: the 6 character-agnostic Cosmetics-hub products
  (`SaveManager.IsCosmeticOwned`, Baseball Cap resolved via the active character's own
  `baseball_cap_<character>` variant — `IAPManager.GrantBaseballCapSet` marks every character's
  variant simultaneously, so checking any one reflects the whole set), and the 3 World Purchase
  products (`SaveManager.IsWorldPurchased`). Still no disabling of an already-owned item's
  button — a `NonConsumable` re-purchase is a store-side no-op regardless, so the badge alone is
  enough signal.

**Baseball cap Left-art + Right-mirror fix (Ducky/Woolly, 2026-09-09).** Real dedicated Left-facing
cap art landed for these two specifically (`Baseball_Ducky_left.png`/`Baseball_Woolly_left.png`,
same `Cosmetics_Type_Hat/` folder) — `CosmeticWiringBuilder.BaseballCapEntry` gained an optional
`LeftSpriteFileName`, and `WireBaseballCaps` now writes that sprite into `hatFrames[4]`/`[5]`
(Left) **and** `hatFrames[6]`/`[7]` (Right) for these two, setting the new `CosmeticData.
mirrorLeftHatForRight = true` flag alongside it. Both Ducky and Woolly already have real dedicated
Right-facing art for their own BODY (`hasDedicatedRightArt = true` on their `CharacterData` —
`Ducky_right.png`/`Wooly_right.png`), which means `CharacterAnimator` never mirrors their body
sprite (`IsFlippedX` is always false for them) — so a Left-only hat would otherwise show the plain
default (front) sprite while facing right, visibly out of sync with the body's own real turn. Fixed
in `CharacterCosmeticRenderer.LateUpdate`: the hat's flip is now `_animator.IsFlippedX ||
(_equippedHat.mirrorLeftHatForRight && CurrentDisplayDirection == Direction.Right)` — the first
term is the pre-existing "hat rides along with a mirrored BODY" case (unaffected by this fix); the
second is new, and mirrors the hat specifically even when the body itself isn't mirrored. Every
other hat (the other 6 baseball caps, both universal hats) keeps `mirrorLeftHatForRight = false`
(the field's default, so nothing wired before this change needed touching) and renders exactly as
before.

### Coin-purchase alternative for cosmetics + "Use Coins?" popup (2026-09-13, `Scripts/Core/IAPManager.cs`, `Scripts/UI/CosmeticPurchaseScreen.cs`, `Scripts/UI/UseCoinsPromptController.cs`)

Coins earned in-game (or bought via the 4 coin packs) previously had nowhere to spend beyond
Revive (5 coins) and Skip Cooldown (3 coins) — every cosmetic was real-money-IAP-only. Added a
coin-purchase alternative for the 11 hats/trails specifically; **World Purchase stays real-money
only, deliberately** — worlds are real new content and the highest-value SKU, not worth the
cannibalization risk.

**Pricing, not guessed:** `IAPManager.CosmeticCoinCosts` prices every cosmetic at **2500 coins**,
checked against the actual coin-pack economics — the best per-coin rate any pack offers is the
15000-coin pack at $19.99 (~$0.00133/coin), and 2500 coins at that rate is worth ~$3.33, more than
the $1.99 direct price. A player buying coins purely to afford a cosmetic always pays more than
buying it directly, so there's no arbitrage; a free-to-play grinder can still reach it over time
(10 + stars×5 coins per level).

**`IAPManager.PurchaseProductWithCoins(productId)`** spends via the existing checksum-protected
`SaveManager.SpendCoins` and only grants (through a `GrantCosmeticEffect` method shared with the
real-money `HandlePurchasePendingInner` path, so both grant identically) if the spend succeeds —
refunds if the grant somehow fails rather than eating coins for nothing.

**Flow reworked twice the same day, ending on a real-artwork confirmation popup, per direct
mockup.** The first version put a small coin-cost badge in the corner of each item's own icon (a
second, separate tap target) — reworked almost immediately into a single-tap flow with a
confirmation popup instead, once real art landed for it (`UseCoins.png` — a wood-sign "UseCoins
x2500" banner with `Yes.png`/`No.png` answer buttons, the same Yes/No art the Revive prompt already
uses). **`CosmeticPurchaseScreen.HandleItemTapped`** is now the single entry point for every item
tap: if the item has a coin price **and** the player can actually afford it,
`UseCoinsPromptController.Show(onYes, onNo)` shows the confirmation popup — **Yes** spends coins
directly (`BeginCoinPurchase`, no parental gate — coins spends don't go through it, matching
Revive/Skip-Cooldown's own precedent that the gate is for real-money surfaces specifically), **No**
falls through to the normal real-money flow (parental gate → `IAPManager.PurchaseProduct`). If the
item has no coin price at all, or the balance is insufficient, the popup is skipped entirely and it
goes straight to the real-money flow — never offering a choice the player can't actually take.

**Real bug found and fixed the same day: an already-owned item could still fire either purchase
path.** `HandleItemTapped` had no ownership check at all — the green `ownedBadgeSprite` checkmark
was purely decorative, and tapping an owned item still ran the full flow (harmless store-side
no-op for a real-money `NonConsumable`, but would happily re-charge coins for something already
owned via the coin path). Fixed two ways: `RefreshOwnedBadges` now also sets
`button.interactable = false` once owned (blocking the tap at the UI level) and dims the item's own
icon to grey (`CosmeticPurchaseScreen.OwnedIconTint`) to visually match the disabled state, not
just rely on the badge; `HandleItemTapped` also has a defense-in-depth ownership check at its own
top, so neither purchase path can fire regardless of how the tap reached it. `_badges` (a plain
`(productId, Image)` list) was replaced with a richer `_itemStates` list (`productId`, `button`,
`icon`, `badge`) so this one refresh pass can update all three per-item visuals together.

**`OwnedIconTint` softened twice since (2026-09-14 memory note: originally a 0.55 grey multiply
tint, then 50% alpha, now 70% alpha)** — each pass per direct feedback that an owned icon was too
hard to make out. Currently a straight 30% alpha reduction (`Color(1,1,1,0.7)`, not a grey tint) —
the icon should stay clearly recognizable, just visibly dimmer than an unowned one. Applies to
every purchase page automatically since `CosmeticPurchaseScreen` is one shared component (Hats,
Trails, World Purchase all use it).

**"Purchase Complete!" banner** — `PurchaseComplete.png` (real commissioned word-art, found already
sitting unused in `Sprites/UI/`) replaced the old plain `statusText` "Purchase complete!" message
for a successful purchase (real-money or coins) specifically; every other message (Processing/Not
enough coins/Purchase failed) still uses `statusText` unchanged. Built as a `CanvasGroup`
(`Phase5ProjectBuilder.BuildPurchaseCompleteBanner`, shared by the Hats/Trails screens and World
Purchase) so `CosmeticPurchaseScreen.ShowPurchaseCompleteBanner`/`PurchaseCompleteRoutine` can fade
it by alpha alone: shows at full opacity, holds 4 seconds, fades out over 0.5s, all on real
(`WaitForSecondsRealtime`/`Time.unscaledDeltaTime`) time so it behaves the same regardless of
pause state elsewhere. Raycasts are off on the banner (`blocksRaycasts = false`) so it can never
block a tap on the item grid or close button underneath it while showing. `OnEnable` resets/hides
it defensively in case the screen was closed mid-fade on a previous visit (`OnDisable` already
stops the coroutine automatically, but the GameObject/alpha could otherwise be left visible).

**Real bug found and fixed (2026-09-14, iPhone 11 playtest): a purchase could confirm silently with
no "Purchase Complete!" banner and no owned-badge update — reported as "the purchase goes through,
but didn't finalise, then went through the process again."** `IAPManager.OnPurchaseSucceeded` used
to be subscribed only in `OnEnable`/unsubscribed in `OnDisable` — but a real native purchase (the
App Store/Play payment sheet) can take genuinely real time to confirm, and if the player closed
this screen before `HandlePurchasePendingInner` actually fired the event, nobody was listening. The
purchase itself still granted correctly in the background (`IAPManager` isn't screen-scoped), but
the confirmation was lost from the UI's perspective entirely — reasonably read as "didn't
finalise," prompting a retry that hit the exact same gap. Fixed by subscribing once in `Awake()`
instead (this component is only ever `SetActive`-toggled, never destroyed, so this lasts the app's
whole lifetime — no `OnEnable`/`OnDisable` churn to miss events during) and unsubscribing in
`OnDestroy` instead of `OnDisable`. A confirmation arriving while the screen is inactive can't
`StartCoroutine` its banner on a disabled GameObject, so `HandlePurchaseSucceeded` now defers it via
`_pendingPurchaseCompleteBanner`, shown the next time `OnEnable` runs instead of being silently
dropped; `RefreshOwnedBadges`/`statusText` writes need no such deferral since plain field/property
assignment works fine on an inactive object.

### Cosmetics chooser splits Hats & Caps from Trails (2026-09-12, `Scripts/UI/CosmeticsChooserScreen.cs`)

The flat `CosmeticsHubScreen` above (point 2 in the "Cosmetics Store UI" list) reached the end of
its runway once it hit 11 items across 2 stacked rows — real Kling art (`Hats&Caps.png`/
`Trails.png`, both 619x246, same hanging wood-sign template) landed for a small chooser step
instead, matching a new mockup: Shop's Cosmetics icon now opens `CosmeticsChooserScreen` first —
the two banners stacked in a column, middle-aligned, same size, nicely spaced with a fixed gap
(`CosmeticsBannerGap`, 30) so they can never overlap regardless of screen aspect — rather than
jumping straight to a flat item grid. Tapping a banner opens that category's own dedicated page
(`CosmeticsHatsScreen`/`CosmeticsTrailsScreen`, both a plain `CosmeticPurchaseScreen` instance, same
generic component the old flat screen used) **without hiding the chooser** — same "layers on top,
never hidden" convention `ChooseCharacterScreen` uses over Pause — so the destination page's own
generic close button (a plain `SetActive(false)`) reveals the chooser again automatically, and the
chooser's own close button reveals the Shop hub underneath it in turn.

Both destination pages show the *same* banner (`Hats&Caps.png`/`Trails.png` respectively) at the
exact same size/position the chooser used for it (`CosmeticsBannerWidth`/`Height`/`TopOffset`,
shared constants) — the banner a player tapped keeps reading as "this is where I am" on the page it
opens, per direct instruction ("same banner for all new pages"). Height is derived from the art's
own real 619x246 aspect ratio rather than guessed, so neither banner is stretched.

**Re-tuned twice more the same day, both per direct screenshot feedback:**
1. **Header position/size** — originally matched `MenuHubScreen`'s own stacked-sign convention
   (width 550, top offset -320, i.e. well below the screen's top edge). A screenshot showed this
   read as noticeably lower/smaller than every OTHER screen's own header, which all sit close to the
   top via `CreateHeaderSign`'s `StandardHeaderSignOffset.y` (-55). `CosmeticsBannerTopOffset`
   switched to that exact same -55 for genuine top-middle consistency, and `CosmeticsBannerWidth`
   enlarged 550 -> 700 (~+27%) so the banners read bigger on screen.
2. **Item icon size/spacing** — originally a bespoke 170x230 box on a `HorizontalLayoutGroup`
   (`itemSpacing` 40). A follow-up screenshot asked for the icons to match `BuildCoinPurchaseScreen`'s
   own coin-pack icon size exactly, spaced evenly with no overlap. Turned out every price-baked
   cosmetic item sprite (all 11 — 5 hats, 6 trails) is the exact same 500x669 source resolution the
   coin plaques use, so `CosmeticsItemHeight`/`CosmeticsItemWidth` just reuse the coin screen's own
   height formula (`StandardIconButtonSize * 1.5 * 1.4` = 336 tall) and aspect (500/669) for a
   pixel-identical on-screen size on both families. `BuildItemRow` itself was switched from a
   `HorizontalLayoutGroup` to a `GridLayoutGroup` (same mechanism `BuildCoinPurchaseScreen`'s own
   `CoinRow` already used) — a grid computes every cell's position purely from cellSize/spacing/
   constraintCount, so items can never visually overlap or drift uneven regardless of item count,
   unlike the old approach which depended on each child's sizeDelta being set correctly beforehand.
   Per-page spacing differs on purpose (Hats 77, matching the coin screen's own row spacing exactly
   since 5 items fit comfortably at that gap; Trails 50, tighter since 6 items at coin-icon size
   would otherwise leave only ~14px margin per side at 77) — both pages are internally "even, no
   overlap," they just don't need to share one spacing value across a different item count.

Each page's single item row is centred below its header with a verified (not eyeballed) gap on
both sides: `BuildItemRow`'s `centerY` (-60 for both pages) leaves a 79-unit gap below the header's
own bottom edge and a 62-unit clearance above the bottom-right close button's own top edge, computed
directly from `CosmeticsBannerTopOffset`/`Height` and `CreateRoundBackButton`'s fixed geometry —
same middle-aligned single-row layout the old flat screen's own two rows used, just one category
per page now instead of both stacked together, and now at the coin-icon size described above.

`ShopController.cosmeticsChooserScreen` (renamed from `cosmeticsHubScreen`, retyped
`CosmeticsChooserScreen`) is the only thing that changed on the Shop hub itself — the icon, its
position, and its `Cosmetics_Icon.png` art are all unchanged. `AndroidBackButtonHandler` gained
`cosmeticsHatsScreen`/`cosmeticsTrailsScreen` alongside the renamed `cosmeticsChooserScreen`,
checked in that innermost-first order so back correctly closes whichever of the three is actually
open. `LockerScreen`'s own dormant `purchaseScreen` reference (the "You may like" banner's target,
itself removed 2026-09-11 — see "In-maze Locker" below) now points at the Hats page specifically,
an arbitrary pick since nothing calls it today.

The `CosmeticsHubScreen` GameObject name was kept for the chooser (now hosting
`CosmeticsChooserScreen` instead of `CosmeticPurchaseScreen`) for the same scene-path-stability
reason `StoreComingSoonOverlay` kept its own name through an earlier content swap — any tooling that
looks it up by that name still finds it. `BuildCosmeticsHubScreen` itself is gone, replaced by
`BuildCosmeticsChooserScreen`/`BuildCosmeticsHatsScreen`/`BuildCosmeticsTrailsScreen` plus a shared
`WireCosmeticPurchaseScreen` helper (the `CosmeticPurchaseScreen` component setup both new pages
need, factored out once there were two call sites instead of one).

### Machine Cosmetics — full character-vehicle skins (2026-09-15, `Scripts/Editor/MachineWiringBuilder.cs`)

A new cosmetic line distinct from Hat/Trail in kind, not just content: the character is drawn
**into** a piece of farm machinery (Clucky driving a tractor, Bessie behind the wheel of a milk
tanker, Horace astride a hay baler) rather than wearing an add-on prop, so each one is a full
`CosmeticType.Skin` — the Skin slot already existed in the cosmetic data model (`CosmeticData.
skinFrames`, `CharacterCosmeticRenderer.Refresh`) but had zero real assets built for it before this.
Reached via a third "Machines" banner in `CosmeticsChooserScreen`, stacked directly under Trails
with the same `CosmeticsBannerGap` spacing — opens `BuildCosmeticsMachinesScreen`, a third
`CosmeticPurchaseScreen` instance built the same way `BuildCosmeticsHatsScreen`/
`BuildCosmeticsTrailsScreen` already are.

**Each machine is exclusive to the one character it was drawn for** — not a per-character "set" like
Baseball Cap/Cowboy Hat (Clucky's tractor doesn't exist for any other character). `IAPManager` gained
3 new `NonConsumable` products at **$3.99** (`machine_tractor_clucky`/`machine_truck_bessie`/
`machine_hay_horace`, priced above the $1.99 hats/trails given the extra per-character art cost —
4 directional poses each, vs. one hat design fitted per character), each product id doubling as its
`CosmeticData.cosmeticId` (same convention trail product ids already use). Deliberately **not** in
`IAPManager.CosmeticCoinCosts` — real-money only, same reasoning World Purchase stays real-money
only (a premium item, not worth the cannibalization risk). `IAPManager.GrantAndEquipSkin` is the
grant path — unlike `GrantAndEquipHat`/`GrantAndEquipTrail`, it always equips on a **fixed**
character rather than "whichever character is currently active," since a machine skin only makes
sense on the one character it was drawn for. `CosmeticPurchaseScreen.IsProductOwned` and
`LockerScreen`'s catalog both list all 3 — the owned/dimmed-icon badge and the in-maze Locker's
"owned items only" grid both work for Machine skins with no special-casing beyond resolving the
right character (see the `LockerScreen` generalisation below).

**`LockerScreen` had to be generalised, not just extended, to support this.** Its `IsEquipped`/
`HandleTileTapped` were both hardcoded to `CosmeticType.Hat` + "whichever character is currently
active" — correct for every catalog entry that existed before (Hat/Trail), wrong for a Skin fixed to
one specific character. `CatalogEntry` gained an optional `fixedCharacter` (`CharacterType?`); both
methods now resolve `entry.fixedCharacter ?? activeCharacter` and call
`SaveManager.GetEquippedCosmetic(entry.type, target)`/`SetEquippedCosmetic(entry.type, target, ...)`
generically instead of the hardcoded `Hat`/active-character pair — a pure generalisation, so every
existing Hat/Trail catalog entry (passing `fixedCharacter: null`) behaves exactly as before.

**Hazard reskins — same power, purely visual, so a paid cosmetic can never be pay-to-win.** Rather
than grant a machine skin any new gameplay effect, each of the 3 skinned characters' *existing*
ability hazard is reskinned to match its vehicle when that skin is equipped — same cooldown, same
radius/distance, same defeat rule as the un-skinned character:

| Character | Base hazard | Machine reskin |
|---|---|---|
| Cluck | Egg (`EggHazard`, crack/burst) | Oil spill (`OilSpillHazard.prefab`) |
| Bessie | Shockwave visual (`ShockwaveEffect`) | Milk splash (`MilkSplashShockwave.prefab`) |
| Horace | Horseshoe (`ThrownProjectileEffect`, thrown/spinning) | Hay bale (`HayBaleEffect.prefab`) |

Each ability (`EggDropAbility`/`GroundSlamAbility`/`HorseshoeThrowAbility`) checks
`SaveManager.GetEquippedCosmetic(CosmeticType.Skin, <that character>)` against its own machine
product id at cast time and picks the reskinned prefab instead of the default one — the prefabs
themselves are plain clones of the existing Egg/Shockwave/Horseshoe prefabs
(`MachineWiringBuilder.CloneAbilityPrefab`) with their sprite(s) swapped, not new mechanics. Milk's
own 3rd (dissipating) frame is a known duplicate of the resting puddle — Kling AI struggled to
render a distinct third stage, and since `ShockwaveEffect` only ever shows one sprite anyway (it
scales/fades a single image, no crack/burst animation the way `EggHazard` has), this doesn't matter
in practice — only `Milk1.png` (the splash frame) is actually used.

**Real, reported bug found and fixed (2026-09-16): the milk splash rendered oversized.**
`GroundSlamAbility.Configure()` sets both the base and milk-skin shockwave's `maxScale` from the
SAME real kill-radius diameter — this effect has no collider of its own (the ability's own
grid-distance sweep is what actually defeats robots), so its on-screen size is purely cosmetic.
`Milk1.png`'s jagged splash shape reads visually larger than an equally-sized plain circle would,
since its splash droplets extend further toward the canvas edges than a smooth circle's silhouette
does. Fixed with `ShockwaveEffect.visualScaleMultiplier` (new field, defaults to 1 so the un-skinned
`Shockwave.prefab` is unaffected) — `MachineWiringBuilder.ConfigureMilkSplashShockwave` sets it to
0.55 on `MilkSplashShockwave.prefab` only. A first-pass correction with no visual Editor access this
session — nudge further once actually seen in Play mode.

**`MachineWiringBuilder.CloneAbilityPrefab` now always re-clones from its source** (2026-09-16,
was only-if-missing) — found while wiring the Horseshoe Throw rework: `HayBaleEffect.prefab` had
already been cloned from the old `HoraceBuck.prefab` before that prefab gained a Rigidbody2D/
Collider2D (needed for `ThrownProjectileEffect`'s `OnTriggerEnter2D` to ever fire), and the
only-if-missing guard meant the stale clone would have silently kept missing them forever. Every
`Configure*` method here already re-applies its sprite fields idempotently regardless, so a fresh
delete-then-copy on every run is free and can't drift out of structural sync with its source again.

**Puff-of-smoke movement flourish**, independent of whatever Trail cosmetic (if any) is separately
equipped — `CosmeticData.spawnsMovementSmoke` (Skin only) and `Scripts/Gameplay/MachineSmokePuff.cs`
(a procedural fading grey circle, `PlaceholderSprite.GetCircle` until dedicated exhaust-smoke art
exists, same "placeholder until real art lands" convention `PelletCollectBurst`/`ConfettiBurst`
already use). `CharacterCosmeticRenderer.SpawnMachineSmokePuff` spawns one every
`SmokeSpawnDistance` (0.25 world units) of movement, positioned just behind the character —
derived live from `CharacterAnimator.CurrentDisplayDirection` via `DirectionUtils.ToVector`, so it
trails correctly regardless of facing.

**All 3 machines now have full front/back/left/right art (2026-09-16).** Clucky's Tractor had
real 4-direction art from the start (`Clucky_tractor_front/back.png`, `Cluck_Tractor_left.png`,
`Clucky_tractor_right.png`). Bessie's Milk Tanker and Horace's Hay Baler originally shipped with
only their one Left frame (`Bessie_Truck_Left.png`/`Horace_hay_left.png` — both visually face
right despite the "left" filenames, a naming mismatch left as-is rather than guessed at), repeated
across all 8 `skinFrames` slots as an interim fallback — the missing front/back/right frames were
filled in by generating a Kling image-to-video "turntable" orbit of each machine (camera circles a
stationary subject 360°) from that one existing reference image, then extracting and tight-cropping
still frames from the resulting clip at the moments it passed through front/back/right, followed by
a manual touch-up/re-crop pass before wiring (`Bessie_Truck_front/back/right.png`,
`Horace_hay_front/back/right.png`). The source clips (`Bessie_MilkTruck.mp4`/
`Horace_TruckHaybale.mp4`) are left sitting in the same `Cosmetics_machine/` folder alongside the
extracted stills — not required by the build, just the raw material in case a different frame or a
higher-quality re-extraction is ever wanted. `MachineWiringBuilder.WireAll`
(`Farm Fury Arcade > Wire Cosmetic Art (Machines)`) is idempotent — safe to re-run any time art
under `Sprites/Cosmetics/Cosmetics_machine/` changes, no code changes needed.

**Debug testing:** `Farm Fury Arcade > Debug > Equip Machine (Testing)` (`SceneCleanupBuilder`) —
one entry per machine plus "None (Clear All 3)", same checksum-protected
`SaveManager.DebugForceEquipForTesting` bypass every other cosmetic testing tool here uses. Unlike
Hat's own testing menu (which always targets "whichever character is currently active"), each
Machine entry force-equips its own fixed character directly and only refreshes the live renderer if
that character happens to be the one currently active/on screen.

### Hat/trail expansion — full directional art, Cowboy Hat goes per-character, 2 new universal hats, level-cycling Sombrero, 2 new trails (2026-09-11)

A single large art drop turned into several structural changes at once, all in
`CosmeticWiringBuilder.cs` unless noted:

**Baseball Cap — real per-character Left AND Right art for all 8 characters**, replacing the
Ducky/Woolly-only mirror-fix above. `BaseballCapEntry` gained `RightSpriteFileName`; `WireBaseballCaps`
uses it directly (`mirrorLeftHatForRight = false`, real art in `hatFrames[6]`/`[7]`) when present,
falling back to the old duplicate-Left-and-flip trick only if a character genuinely has no Right art
(none currently do). Filenames use on-disk casing exactly — `Baseball_horace_right.png` has a
lowercase 'h', unlike every other Horace file, and every character's own files say "Clucky" not
"Cluck" despite the `CharacterType` enum being `Cluck`.

**Cowboy Hat converted from one universal single-pose asset to a per-character set**, same shape as
Baseball Cap, once real per-character directional art landed for it too (its original art, a single
pig-face design shared by every character, is gone — replaced entirely). New `CowboyHatEntry`
struct/`CowboyHats` array/`WireCowboyHats()` method (own menu item, `Wire Cosmetic Art (Cowboy
Hats)`), `CosmeticData_CowboyHat_<character>.asset`, cosmeticId `cowboy_hat_<character>`. This art
has no true front-facing pose at all — only Left and Right — so Up/Down reuse whichever is
available (Right preferred). **Gerald is the only character still missing Right art** (Left-only,
mirrored via `mirrorLeftHatForRight` same as the old Baseball Cap fallback). `IAPManager.
GrantCowboyHatSet()` (mirrors `GrantBaseballCapSet`) grants the whole set on one $1.99 purchase and
auto-equips the active character's variant; the old single `CowboyHatCosmeticId` constant is gone
— `"cowboy_hat_<character>"` is computed inline wherever needed, matching Baseball Cap's own
convention. `LockerScreen.ResolveCosmeticId` and `CosmeticPurchaseScreen.IsProductOwned` both
updated to resolve per-character for `HatCowboyHatProductId` the same way they already did for
Baseball Cap (keyed by `productId`, not by "null `fixedCosmeticId`" alone, now that two entries
share that).

**Sombrero now cycles through all 4 variants (Sombrero_1-4.png) by level**, instead of always
showing Sombrero_1. `CosmeticData.hatVariantSprites` (new field) holds the 4 sprites;
`CharacterCosmeticRenderer.ResolveActiveHatFrames` picks `levelNumber % hatVariantSprites.Length`
every time the character (re)spawns (once per `Refresh()`, not every frame) and substitutes that
sprite across all 8 `hatFrames` slots — `hatFrames` itself stays a plain single-sprite fallback for
any hat that doesn't set `hatVariantSprites`. `UniversalHatEntry` gained
`VariantSpriteFileNames` to wire this from `WireUniversalHats`.

**Chef Hat and Crown — 4th/5th universal (one-asset-fits-every-character) hats**, bringing the
Shop's hat row to parity with the (now 6) trails below. Both are genuinely universal by design — a
toque and a jeweled crown are both close to rotationally/radially symmetric, so neither has the
"which way is this facing" problem a brimmed hat like the Sombrero or Cowboy Hat has. `IAPManager.
HatChefHatProductId`/`HatCrownProductId` ($1.99 each), `ChefHatCosmeticId`/`CrownCosmeticId`.

**Confetti Trail and Bubbles Trail — 5th/6th trails**, same shape as the original 4 (`IAPManager.
TrailConfettiProductId`/`TrailBubblesProductId`, `CosmeticWiringBuilder.Trails` entries pointing at
`ConfettiTrail.png`/`BubblesTrail.png`). Art follows the same "cluster burst of the material itself,
scattered outward with loose dots around it" composition the original 4 trail icons use (confetti
paper scraps / soft iridescent bubbles) rather than a generic sparkle.

**The Shop's Cosmetics hub, Character Story's Cosmetics tab, and the in-maze Locker's catalog all
updated together** to the new 11-item total (5 hats + 6 trails) — `Phase5ProjectBuilder.
BuildCosmeticsHubScreen`'s `hatItems`/`trailItems` arrays, its `cosmeticEntryData` array (feeding
`CharacterStoryScreen`'s icon-only, no-price art), `CharacterStoryScreen.CosmeticBlurbs`, and
`LockerScreen.Catalog` all list all 11 now. Two real gaps found and fixed while wiring this: Chef
Hat/Crown had no `IsProductOwned` case in `CosmeticPurchaseScreen` at all (their Shop "owned"
checkmark badge could never appear), and the Character Story Cosmetics tab's icons were swapped
from the Shop's own price-baked purchase art to new plain icon-only art (no price baked in, since
that tab is informational, not a purchase surface) — both `Sombrero.png`-style UI icons and the
`BuildCosmeticRow` icon box (130×130 square → 300×140, matching `BuildComboRow`'s own art column
sizing) changed together.

**Positioning tuned against the Cosmetic Preview Renderer tool** (see "Editor tooling" below) rather
than guessed — real fixes, not just first-pass estimates: Sombrero's shared default and all 4
`SombreroCharacterOverrides` were rescaled together (scale ×0.565, offset −0.20) after the tool's
first real render showed it clipping the top of frame on every character; Woolly's Baseball
Cap/Cowboy Hat scale (was 0.96, covered her whole head like a helmet) dropped to 0.50, with a
SEPARATE offset correction needed per hat STYLE (0.40 fit Baseball Cap but sank Cowboy Hat's own
art down over her face — confirms offset/scale don't transfer between different hat styles on the
same character, only within one style); Gerald's Baseball Cap (was 0.45, nearly invisible) raised to
0.70; Percy's and Ducky's Cowboy Hat offsets were each tuned in two rounds (first correction
overshot, second pass split the difference) since a preview render was needed to actually see the
overshoot. Bessie's Cowboy Hat art landed after this pass started (`Cowboy_bessie.png` — lowercase
'b', unlike her own `Cowboy_Bessie_left.png` — plus a same-session `Cowboy_Percy.png` Right pose
that closed the "Left-only" gap for Percy, leaving Gerald the sole Left-only character) and slotted
into the same array once it arrived.

**`CosmeticPreviewRenderer.cs`** (`Scripts/Editor/`, `Farm Fury Arcade > Debug > Render Cosmetic
Preview Sheet`) — built this same session specifically to make the above possible without Play
mode. Edit-mode-only (no Play mode needed at all): composites each character's real sprite with
each hat's real sprite at that (character, hat) pair's actual `hatOffset`/`hatScale`/
`characterHatOverrides` — the exact same lookup `CharacterCosmeticRenderer.ResolveHatOffsetAndScale`
does at runtime, copied here since this is an Editor-only assembly — driven directly from the
`CosmeticData`/`CharacterData` assets, and renders the result via a temporary offscreen Camera into
one contact-sheet PNG at `CosmeticPreviews/cosmetic_preview_sheet.png` (project root — NOT
`Temp/`, which Unity actively clears; that ate the tool's first-ever render before it could be
read). 8 character columns × (hat × 3-pose) rows — Front/Left/Right per hat, reproducing
`CharacterAnimator`'s own Right-mirroring exactly (mirrors from Left when a character has no
dedicated Right art, plus `CosmeticData.mirrorLeftHatForRight` for a hat with only Left art on an
otherwise-dedicated-Right-art character) — with a small magenta dot marking each cell's local
origin (the point `hatOffset` is measured from) and the exact offset/scale values logged to the
Console per cell. Safe to re-run after any positioning edit; nothing it creates persists in the
scene or on disk except the output PNG. The tool's own tight camera framing (tuned to fill the frame
with just the character + hat) is deliberately much closer than the real gameplay camera's zoom, so
a hat clipping the top of this preview's frame is real evidence of oversizing relative to the
character (camera-zoom-independent), but a hat that merely looks "a little large" in this preview
may read fine at actual gameplay zoom — a final live Play/build check is still worth doing once a
hat looks right here.

**Real, previously-undiscovered bug found and fixed (2026-09-12): every per-character Sombrero
override had NEVER actually applied at runtime.** `CosmeticWiringBuilder.UniversalHats` (the
Sombrero/Chef Hat/Crown array) is declared BEFORE `SombreroCharacterOverrides`/
`ChefHatCharacterOverrides` in the source file, but its own Sombrero entry passes
`SombreroCharacterOverrides` as a constructor argument — C# initializes `static readonly` fields in
the textual order they're declared in the class, so at the moment `UniversalHats`' initializer ran,
`SombreroCharacterOverrides` had not been assigned yet and was still its default value (`null` for
a reference type). Verified directly against a standalone repro (a class with the same forward-
reference shape between two static array fields prints the *earlier* field's default, not the
later field's actual value). This means `CosmeticData_sombrero_hat.characterHatOverrides` has been
`null` every single time `Wire Cosmetic Art (Universal Hats)` ran — every character, including
Percy/Woolly/Bessie/Cluck, always rendered the Sombrero at the plain shared default regardless of
whatever per-character override value the source code actually specified. This is the real
explanation for the repeated "still too low" reports on specific characters even after several
rounds of "fixing" that character's own override entry documented above and in the Sombrero
section's own offset-history comment: editing an override did nothing, and every apparent
improvement actually came from raising the *shared* default, which was the only value ever reaching
the renderer. **Fixed by moving `SombreroCharacterOverrides` and `ChefHatCharacterOverrides` to be
declared BEFORE `UniversalHats`** — a pure reordering, no data model change — so `UniversalHats` now
reads them fully initialized. Re-run `Wire Cosmetic Art (Universal Hats)` (and `Render Cosmetic
Preview Sheet` to verify) any time this is suspicious again — a future forward-reference between two
static fields in the same class is the general shape of bug to check for, regardless of which two
fields are involved.

**Hat position/scale is now re-resolved every frame from the character's CURRENT facing, not once
at spawn — this is the fix for hats reading as "lagging behind"/floating disconnected from the head
while a character moves.** `CosmeticData` (and `CharacterHatOverride`, for universal hats) gained
`hasSideOffset`/`hatOffsetSide`/`hatScaleSide` — an optional Left/Right-specific offset+scale, always
authored as though the character is facing Left (`CharacterCosmeticRenderer.LateUpdate` negates the
X component for Right, same mirroring convention `mirrorLeftHatForRight` already uses). Previously,
`Refresh()` resolved and applied `hatOffset`/`hatScale` exactly ONCE, using whatever direction the
character happened to be facing at spawn/swap time, and never touched the hat's `localPosition`/
`localScale` again — so a hat tuned to look right in the Front pose stayed frozen there even as the
character turned and walked. This was invisible for most (character, hat) pairs, whose Left/Right
walk art doesn't move the head far from its Front position, but the 2026-09-12 Cosmetic Preview
Renderer render showed it badly for **Horace** (his galloping Left/Right pose drops and swings his
head forward far more dramatically than any other character — confirmed across every one of his 5
hat types, not specific to one hat) and **Woolly's Cowboy Hat** (her walk pose lowers her head enough
that the hat visibly floated above/behind it). Fixed two ways together: (1) `LateUpdate` now
resolves offset/scale every frame instead of `Refresh` resolving it once; (2) `hasSideOffset` was
added for the confirmed-broken combinations — Horace's Sombrero (new `CharacterHatOverride` entry),
Cowboy Hat, and Baseball Cap entries, and Woolly's Cowboy Hat entry. `CosmeticPreviewRenderer` mirrors
the exact same resolution (Front vs. Left/Right, X-mirrored for Right) so the preview tool now shows
precisely what gameplay will.

**Two more real, confirmed-oversized/mispositioned fixes from the same 2026-09-12 render, unrelated
to the pose-lag issue above** (plain scale/offset corrections, no architecture change needed):
Bessie's Baseball Cap (was scale 0.58/offset 0.55 — rendered as a full helmet covering her whole
head/horns/ears; corrected to scale 0.32/offset 0.46), Bessie's Sombrero override (was offset
0.60/scale 0.36 — sat low enough to cover her eyes/ears/whole face; raised to offset 0.88, scale
0.30 — the first time this override will actually render at all, per the field-ordering bug above),
and Gerald's Baseball Cap (was scale 0.70/offset 0.40 — overshot the OTHER way from its own prior
"too tiny" fix, now covering his whole short neck/head; corrected to scale 0.55/offset 0.50) plus a
brand new Gerald-only Chef Hat override (his small head/short neck left a visible gap under the
previously-shared-default hat that every other character didn't have).

### In-maze Locker (2026-09-09, `Scripts/UI/LockerScreen.cs`)

A "try what you've bought, discover what you haven't" panel reachable mid-run, not just from the
Shop — per direct feedback that a player who's already bought several cosmetics had nowhere to
actually switch between them without leaving gameplay. Opened from a new Locker button on Gameplay
HUD's ability cluster (`Cosmetics_Icon.png`, same size as the Swap Character icon directly below
it, stacked one more slot up — `abilityBottomY + 2*(abilityButtonSize + clusterSpacing)`) — freezes
time the exact same way `ChooseCharacterScreen.Show()` does (see that class's own doc comment for
the real bug — the level timer burning for real behind an unpaused overlay — this pattern avoids),
and is only ever opened from Gameplay HUD, never from Pause, so unlike `ChooseCharacterScreen`
there's no "hand back to the Pause menu" branch to worry about on close.

Lists the same 7 items `CosmeticsHubScreen` sells (Baseball Cap resolved to the active character's
own `baseball_cap_<character>` variant; the other 6 are character-agnostic), each on a real
`PurchaseCardFrame.png` wood-frame/parchment tile (300×300, square to match the art's own 500×500
aspect):
- **Owned** — tap equips it immediately (`SaveManager.SetEquippedCosmetic`/`SetEquippedTrail`, then
  `CharacterCosmeticRenderer.Refresh()` on the active character); tapping the already-equipped tile
  again unequips it. No purchase flow involved, purely "try what you own." An equipped tile also
  shows the same `EquippedBadge_Icon.png` checkmark ribbon `CosmeticPurchaseScreen` uses, top-left.
- **Not owned** — the whole frame + icon tinted grey (`LockedTint`), status text shows the real IAP
  price (`IAPManager.GetPriceString`); tapping it opens the existing `CosmeticsHubScreen` purchase
  surface directly rather than duplicating purchase logic here.

A "You may like" banner picks one random not-yet-owned item every time the Locker opens (or hides
entirely if everything's owned) and offers the same shortcut into the purchase screen — pure
discovery/upsell, no separate purchase path from a dimmed tile's own tap.

**Tile content inset was pixel-measured, not eyeballed** — `LockerScreen.TileContentInset` (0.23,
fractional from each edge) was found by sampling `PurchaseCardFrame.png`'s actual RGB values along
its horizontal/vertical centre lines: the flat parchment tone starts at x=116/y=110 and ends at
x=393/y=400 out of 500 (≈0.22-0.23 in from every edge), so tile content (icon/name/status) can never
bleed onto the wood border baked into the art. **Same class of "box aspect must match the art" fix
this project has hit repeatedly** — the tile grid's `cellSize` was changed from a mismatched 300×330
to a true 300×300 square specifically so `Image.preserveAspect` renders the frame art undistorted.

**Header replaced with real art, and a real overlap bug fixed (2026-09-10).** The plain "MY LOCKER"
TMP text title was swapped for `LockerBanner.png` (666×375, sized well below `CreateHeaderSign`'s
shared `StandardHeaderSignSize` — this is a compact in-maze popup, not a full-screen nav
destination, and the tile grid below needs most of the vertical budget). Fixed a real bug in the
same pass: the "You may like" banner's bottom edge used to land 10px past the tile grid's own top
edge, and since the grid is a later sibling it drew on top, silently clipping that sliver of the
banner out of view whenever it showed — reported as "the info banner appears... but is behind the
cosmetics." Trimmed the banner's height (icon/text shrunk to match) to open a real ~16px gap
instead, at the same unchanged Y offset.

**The "You may like" banner's own flat PlaceholderSprite composition was then replaced with real
commissioned art (`LockerAD.png`, 2026-09-10)** — a Kling AI banner (mascot + wood-sign border, with
open space left for the dynamic icon/text this code lays on top). Source is 900×356 (aspect
~2.528), a much squatter box than the old 760×84 wide pill, so `SuggestionBanner`'s container was
resized to that real aspect instead, its content padding.left widened to clear the mascot art on
the banner's left side (a first-pass estimate, no visual Editor access when wired — nudge once
actually seen in Play mode), and the tile grid nudged down slightly (top edge D=270→304, verified
by the same top-down D-from-screen-top math `CreateHeaderSign`'s own doc comment uses) to keep a
real gap below the new, squatter banner shape. On-disk filename is `LockerAd.png` (lowercase 'd') —
matched exactly in code since `AssetDatabase.LoadAssetAtPath` is case-sensitive regardless of the OS
filesystem (same gotcha `CornfieldSign.png` already has documented elsewhere in this file).

**Reworked into owned-items-only, real-size header, and a scrollable grid (2026-09-11), across
several rounds of direct feedback.** First: `LockerScreen.Refresh()` no longer builds a tile at all
for an item the player doesn't own — the earlier "dim it grey + show its price" locked-tile
behaviour above is gone; an unowned item now has NO tile here whatsoever, only a mention in the
"You may like" banner (the discovery/upsell nudge). This was a real, confirmed bug fix, not just a
design call: a player reported Bessie's purchased baseball cap and a trail visibly equipped in
gameplay but MISSING from the (already owned-only, per this same change) Locker grid — traced to
`SaveManager.DebugForceEquipForTesting` granting ownership via a raw `PlayerPrefs.SetInt` that
bypassed the checksum-protected write `SetCosmeticOwned` uses (see that method's own "second real
bug" writeup above); fixed the write path and added a one-time
`SaveManager.RepairEquippedCosmeticOwnership()` self-heal on load (restores ownership for anything
currently equipped but not owned) to repair saves already in that state.

Second: the header (`LockerBanner.png`) was resized from its original bespoke 231×130 box up to the
same `CreateHeaderSign`/`StandardHeaderSignSize` (550×310) every other screen in this family uses,
per feedback it read noticeably smaller than the rest of the app — `LockerBanner.png`'s own 666×375
source (aspect ~1.776) already nearly matches that standard size's own ~1.774 ratio, so no custom
sizing was needed once switched over.

Third: the "You may like" banner was removed entirely, "for now," per direct feedback
("we struggling to get the ad banner right...remove it for now") — a device screenshot showed its
text spilling past the `LockerAD.png` art's own edge. `Phase5ProjectBuilder.BuildLockerScreen` no
longer builds the `SuggestionBanner` GameObject at all; `LockerScreen.cs`'s own
`suggestionRoot`/`suggestionGroup`/`suggestionIcon`/`suggestionText`/`suggestionButton` fields and
`RefreshSuggestion()` logic are left completely intact (all already null-safe) so it can come back
later just by re-adding the banner GameObject in the builder and re-wiring those refs.

Fourth: since the taller header (bottom edge now D=365, up from the old D=155) and the removed
banner both changed how much vertical room is left, the tile grid was reworked from a fixed-size
`GridLayoutGroup` box into a genuinely scrollable region — a hand-built `ScrollRect` (Viewport/Mask,
same shape `UIBuilderHelpers.CreateVerticalScrollView` uses elsewhere, hand-rolled here since that
helper's Content is a `VerticalLayoutGroup`, not the `GridLayoutGroup` this screen needs) whose
Content carries a `GridLayoutGroup` + `ContentSizeFitter` so it auto-sizes to however many owned
items there actually are (0 up to all 7) and scrolls if that's more than the visible ~445px-tall
region shows at once, rather than a fixed box sized for "however many rows might exist."

**Empty state added (2026-09-14), then made a PERMANENT category banner row (2026-09-17)** —
originally, when the player owned nothing at all, the (visually empty) tile grid was replaced with
two banners side by side (`Hats&Caps.png`/`Trails.png`, the same art `CosmeticsChooserScreen` uses),
each opening its respective real purchase page directly, and hidden again
(`emptyStateRoot.SetActive(_tiles.Count == 0)`) the instant the player owned a single item. Per
direct feedback that the row should stay visible, it's no longer an empty state at all: three
banners now (`machine.png` added alongside Hats/Trails, matching `CosmeticsChooserScreen`'s own
three categories), always shown, in their own bottom-aligned `CategoryBanners` container.
`LockerScreen`'s fields were renamed to match (`categoryBannerRoot`/`hatsBannerButton`/
`trailsBannerButton`/`machinesBannerButton`, plus a third `machinesPurchaseScreen` reference), and
`Refresh()` now sets the row active unconditionally rather than toggling it on the owned-tile count
(kept as an explicit `SetActive(true)` rather than dropped entirely, so a scene saved by an older
build self-corrects on first `Refresh`).

**Overlap is prevented structurally, not by eyeballing.** The banner row owns a fixed bottom band
and the tile scroll region is sized to stop short of it, so an owned tile can never render under a
banner regardless of how many are shown. Derived top-down in `Phase5ProjectBuilder` (1920x1080
reference canvas, D = distance from the screen's top edge): close button top edge D=850 → 20px
margin → row bottom D=830 (`LockerBannerRowBottomD`) → row top D=830−height
(`LockerBannerRowTopD`) → 20px margin → tile scroll bottom → tile scroll top D=385. Banner width
dropped 500 → 330 (`LockerBannerWidth`, real aspect preserved via `CosmeticsBannerAspect`) both to
fit three across (330×3 + 30×2 = 1050, inside the tile band's own 1200 width) and to keep the row
short enough (~131 tall) that the remaining tile-scroll height still clears a full 280-tall tile
row — `tileScrollHeight` is now computed from `LockerBannerRowTopD` rather than being a hardcoded
445.

`CosmeticPurchaseScreen`'s public `OnClosed` event (fired from `OnDisable`) is now subscribed for
all three purchase screens, so an item bought from any banner shows up as a real equippable tile
immediately on return — the screens layer on top of Locker rather than replacing it, so nothing
else would trigger a re-check.

(`Scripts/Data/MazeType.cs`, `Scripts/Utilities/UnlockProgression.cs`, `Scripts/Core/IAPManager.cs`/`SaveManager.cs`/`GameManager.cs`, `Scripts/UI/LevelSelectController.cs`/`SettingsPanel.cs`)

2026-08-25: a whole new $3.99-IAP-gated 25-level world, not a cosmetic — replaced an earlier
"MazeTheme" idea (buy art that reskins a world you already have, see the removal note under
"Cosmetics system" above) once it became clear buying new content is a much stronger pitch than
buying paint for content already owned for free. Three worlds shipped this way so far —
**FrostbiteGarden** (in-game shield art says "Frozen Garden" — see the naming note below),
**GoldenSunset**, **HarvestMoon** — each built identically, end to end, in the same session.

**Data model.** `MazeType` gained 3 new values, appended after `Endless` (not inserted earlier in
the list) so no existing `LevelData`/`MazeArtSet` asset's serialized enum ordinal shifts.
`UnlockProgression.PurchasedWorldMazeTypes` (`{FrostbiteGarden, GoldenSunset, HarvestMoon}`) maps
world index 4/5/6 to these — `IsPurchaseGatedWorld(world)`/`MazeTypeForPurchasedWorld(world)` are
the only two places that mapping lives. `UnlockProgression.TotalLevels` is `175` now (100 for the
4 free worlds + 25 per purchased world) — bump by 25 and append to `PurchasedWorldMazeTypes` for
any future purchased world (world index 7 next).

**Unlock gating is structurally different from the 4 free worlds**, not just a different check
value: a purchased world isn't part of the CornField→Wheat sequential star-progress chain at all.
`UnlockProgression.IsLevelUnlocked` branches on `IsPurchaseGatedWorld(world)` — if true, the
world's own first level unlocks purely on `SaveManager.IsWorldPurchased(mazeType)` (no predecessor-
star requirement, no cross-world gate check); every level after that world's first still needs its
own predecessor's star, same chain rule as any other world, just scoped to within that one
purchased world. `IsWorldUnlocked(world)` and `GetUnlockHint(levelIndex)` branch the same way.
`GameManager.ComputeJustUnlockedWorld` explicitly early-returns for a purchase-gated `nextWorld` —
without this, finishing Wheat at the gate threshold would fire the free-world "New World Unlocked!"
celebration for a world the player hasn't bought (since its LevelData now genuinely exists at the
next levelNumber slot).

**Purchase → unlock → persistence**, one straight line: `IAPManager` registers one $3.99
NonConsumable product per world (`world_frostbitegarden`/`world_goldensunset`/`world_harvestmoon`)
→ `HandlePurchasePending` calls `GrantWorldPurchase(MazeType)` → `SaveManager.SetWorldPurchased`
writes a `PlayerPrefs` flag and calls `PlayerPrefs.Save()` immediately. No equip step (unlike Hat/
Trail cosmetics) — ownership alone is what `UnlockProgression` reads, so the purchase is visible in
Level Select the very next time it's opened, and survives an app restart since it's a persisted
flag, not session state. `SaveManager.ResetAllProgressKeys` (the "Reset Progress" testing tool)
sweeps these flags too, same as every other per-`MazeType` key.

**Levels: generated + offline-verified, same recipe as Orchard/Wheat.** 25 mazes per world (75
total, `LevelData_101`-`175`), each via a one-off, not-committed generator script — same odd-odd-
room / never-carved-pillar scheme documented under "Development status" below (interior room cells
at odd x∈{1,3,5,7,9}/odd y∈{1,3,5,7}, pillars at both-even coordinates never carved, recursive-
backtracker spanning tree + 5-8 extra loop edges, one warp pair per level at a random room column,
one power pellet + a roughly-even kernel/vegetable split on the remaining room cells). Verified
before baking in: full connectivity (BFS from player start reaches every floor cell) and no open-
2x2-block anywhere — 0 failures across all 75 on generation. Baked into `Phase2ProjectBuilder.cs`
as `RowsFG01..25`/`BuildLevelDataFG01..25` (FrostbiteGarden), `RowsGS01..25`/`BuildLevelDataGS01..25`
(GoldenSunset), `RowsHM01..25`/`BuildLevelDataHM01..25` (HarvestMoon) — same permanent, rebuildable-
via-`BuildAll` shape every other world's levels use; only the *generator* was thrown away after
running, not its output. `Phase3ProjectBuilder.AssignRobotSpawnsToRemainingLevels`'s loop bound
went from 100→125→175 across this work so all 3 worlds get the same per-world-position robot
difficulty curve every free world already has.

**Art: real wall/ground/backdrop/warp-tunnel/pellet, placeholder crop/vegetable/bonus.** Each world
has real dedicated wall/ground/backdrop art (dropped in under `Sprites/Cosmetics/
CosmeticType_MazeTheme/` — originally authored for the abandoned MazeTheme reskin idea, reused
here since the art itself is exactly what a `MazeArtSet` needs) wired via `ArtWiringBuilder.
WireFrostbiteGarden`/`WireGoldenSunset`/`WireHarvestMoon`, each following the same shape: set the
wall/ground prefab's sprite (prefabs themselves built as placeholder-colored in
`Phase2ProjectBuilder.BuildAll`, same two-phase convention Orchard/Wheat's wall/ground prefabs
used), set `backdropSprite`, and — since none of the 3 has its own dedicated crop/vegetable/
bonus-pickup art yet — reuse CornField's own crop prefabs for those roles by direct reference
(`tileMapRenderer.GetOrAddArtSet(MazeType.CornField)`, read once, assigned onto the new world's
`MazeArtSet`). Swap in dedicated art for those roles later; the wiring method's shape won't need to
change, just which prefab/sprite each field points at. **The `ForstbiteGarden_Walltile.png`
(missing an 'r') typo this bullet used to describe is fixed** — see the wall/floor contrast rework
below; the file was renamed to `FrostbiteGarden_Walltile.png` (matching the Backdrop/Floortile
files, always spelled correctly) as part of that pass, and `ArtWiringBuilder.
FrostbiteGardenWallTile` was updated to match.

**Warp-tunnel and power-pellet art landed 2026-08-28** (`FG_/GS_/HM_WarpTile.png` and
`FG_/GS_/HM_PowerPellet.png`, same `CosmeticType_MazeTheme` folder) — no longer reused from
CornField. Each world got its own dedicated `WarpTunnel_<World>` prefab (new, built in
`Phase2ProjectBuilder.BuildAll` alongside the existing wall/ground placeholder prefabs, same
per-world-warp-tunnel-prefab pattern Orchard/Wheat established), with its sprite set by
`ArtWiringBuilder`'s `SetPrefabSprite`. The power-pellet art is set directly onto `MazeArtSet.
pelletSprite` **and** `rarePelletSprite` (the same sprite for both) — only one power pellet ever
spawns per maze and it always renders via `rarePelletSprite` when set (see "Only ONE power pellet
spawns per maze now" above), so this guarantees that sole pellet always shows the world's own
dedicated art regardless of which tier it rolls.

Real per-world Level Select badge art also landed the same session — `FrozenGarden_shield.png`/
`GoldenSunset_shield.png`/`HarvestMoon_shield.png` (same folder), wired into
`LevelSelectController.worldSignSprites[4..6]`, same "shield + rope + name baked into one image"
convention the 4 free worlds' own `CornfieldSign.png`/etc. use. **Naming mismatch, worth knowing**:
the shipped shield art reads "FROZEN GARDEN", not "Frostbite Garden" — internal ids/`MazeType`/
`UnlockProgression.GetWorldNameForLevel` all still say `FrostbiteGarden` (renaming would have been
a bigger, save-data-relevant change for a cosmetic-only mismatch), so only the player-facing badge
label differs from the code name. Grep for both if searching by name.

**Wall/floor art re-worked for contrast, and a backdrop stretch bug fixed (2026-09-13), for
FrostbiteGarden and GoldenSunset (HarvestMoon not yet checked/fixed as of this writing).** A
playtest of the purchased worlds found wall and floor tiles visually indistinguishable — both were
dense, similarly-composed art (a full vegetable bed for FrostbiteGarden's wall AND floor; a busy
wheat-fence scene for GoldenSunset), making the maze read as an undifferentiated mass and the
scattered crops look "random." Fixed by swapping which art plays which role instead of authoring
from scratch: FrostbiteGarden's OLD floor art (a carrot/cabbage/tomato bed, genuinely dense) became
the new WALL tile; a newly-generated plain dirt-path-with-snow-blobs tile (Kling-prompted to spec:
"dirt floor with no vegetable vegetation, snowfall blobs") became the new FLOOR tile.
GoldenSunset got the equivalent treatment with its own new art (`GoldenSunsetFloorTile.png` — note
the filename dropped the underscore before "FloorTile" that `GoldenSunset_Floortile.png` used,
`ArtWiringBuilder.GoldenSunsetFloorTile` was updated to match). Separately, both worlds' backdrops
were still capped at the stale `maxTextureSize: 2048` from first import despite being genuine
2720x1536 art (the same "art replaced with higher-res content, importer cap never updated" bug
class already documented for Orchard's backdrop under "Art status" below) — re-running
`ArtWiringBuilder.WireAll` re-applied its existing auto-raise-the-cap logic and fixed all 3
purchased worlds' backdrops at once (the fix isn't scoped to whichever world triggered noticing it).

**Crop art switched from CornField's reuse to something more thematically fitting, per direct
instruction (2026-09-13).** FrostbiteGarden's kernel/vegetable roles now reuse **VegPatch's own**
`Crop_Kernel_VegPatch`/`Crop_Vegetable_VegPatch` prefabs directly (carrot.png/cabbage.png — a
snowy vegetable garden reads more at home with carrots/cabbage than CornField's corn kernel/cob).
GoldenSunset got dedicated new prefabs instead (`Crop_Kernel_GoldenSunset`/
`Crop_Vegetable_GoldenSunset`, built by a new `ArtWiringBuilder.GetOrCreateCropPrefab` helper —
self-contained rather than routing through `Phase2ProjectBuilder.BuildCropPrefab`, since running
any part of `Phase2ProjectBuilder.BuildAll` again would wipe every already-baked `LevelData`
asset's `robotSpawns` back to empty), both pointing at a single new `WheatKernel.png` sprite — same
"one shared sprite across both roles" convention the free Wheat world's own `MiniLoaf.png` already
uses, since only one new crop sprite was supplied for GoldenSunset. Neither world's dedicated
power/rare pellet art (`FG_/GS_PowerPellet.png`) was touched — only the regular crop roles changed.

**Two real, confirmed generation-time bugs found and fixed across all 75 purchased-world levels
(2026-09-13) — NOT a rendering issue, and NOT "by design" despite an earlier assumption in this
same investigation that it matched the free worlds' convention (it didn't; verified by directly
diffing the raw grid data, not assumed).** Compare Orchard's own corridor row
(`121212131211` — walls and crops alternating, zero bare-floor gaps) against FrostbiteGarden's
corresponding row before this fix (`101010101011` — walls and bare floor alternating, zero crops):
1. **Crops only ever landed on odd-indexed "room" cells** — every corridor cell, and every
   even-indexed cell within a room row, was left as plain bare floor (tile id 0) with no crop at
   all. This is what produced the "pellets are literally only every second tile" report, once the
   wall/floor art fix above made the underlying pattern actually visible.
2. **Column x=10 was a wall in every single row**, immediately beside the real border wall at
   x=11 — a permanent 2-tile-thick wall down the whole right edge, the exact same "x=10 dead-margin
   column" bug already found and fixed once for the original 100 free-world levels (see
   `BuildLevelData01`'s own doc comment on that fix under "Development status" below) — it was
   simply never applied to these 75 levels, generated in a separate, later pass.

Fixed by a new `SceneCleanupBuilder.FixPurchasedWorldLevels()` (`Farm Fury Arcade > Debug > Fix
Purchased World Levels (Crop Density + Double Walls)`), mutating the already-baked `LevelData`
assets directly rather than editing the Rows source and re-running `BuildAll` (which would wipe
`robotSpawns`) — same "mutate in place" convention `FixLevelCropCounts` already uses. Order
matters: double walls are opened first (each flip re-verified to never create a NEW 2x2-all-open
block, the same invariant every maze in this game is built to satisfy — opening a wall can only
ever ADD reachability, so no connectivity re-check is needed), then every remaining bare-floor cell
is filled with an alternating kernel/vegetable crop, then `totalCropsRequired` is recomputed.
Verified directly against the resulting data (not just trusted): `LevelData_101`'s corridor rows
now read `121212131311`/`131313121211` (matching Orchard's density exactly) and column x=10 now
reads `1,3,1,2,1,3,1,2,1` down its height (no longer a permanent wall column). Scoped only to
FrostbiteGarden/GoldenSunset/HarvestMoon — the 4 free worlds' data was directly compared and
confirmed already correct.

**Entry points — one purchase screen, several doors in:** Shop's own map-icon entry point was
removed (2026-08-25 review, see "Screens & scene flow" below); the World Purchase screen (the
`CosmeticPurchaseScreen` instance built by `Phase5ProjectBuilder.BuildWorldPurchaseScreen`) is now
reached from the Shop hub's Worlds icon (`WorldMaze.png` — moved off Settings entirely in the
2026-08-27 navigation reorg, see "Settings/Shop/Legal navigation reorg" above; `ShopController.
worldsButton`, not a Settings cell anymore) and from tapping a locked-but-purchase-gated world's
shield directly in Level Select's carousel (`LevelSelectController` keeps a purchase-gated badge
`Button.interactable = true` even while locked — unlike a star-locked free-world badge, which stays
genuinely inert — and routes the tap to `worldPurchaseScreen.Show()` instead of revealing a tile
grid the player hasn't earned).

**Real bug found and fixed (2026-09-13): finishing a free world's last level and tapping Play on
Level Complete could still walk the player into a purchase-gated world's locked tile grid, instead
of the purchase screen.** There are two separate paths that reveal a world's tile grid, and they
didn't agree on purchase-gating: a direct badge tap (`OnCarouselCenterTapped`) already checked
`UnlockProgression.IsPurchaseGatedWorld` and routed to `worldPurchaseScreen.Show()` when
unpurchased, but `LevelSelectController.OpenLevelSelect()`'s pending-target consumption (queued by
`OpenLevelSelectForLevel`, which `LevelCompleteController`'s Play button calls unconditionally)
called `SelectWorld` directly with no such check — so finishing Wheatfield's last level and tapping
Play walked straight into FrostbiteGarden's tile grid with every level correctly locked but no
explanation why. Fixed by adding the identical check to `OpenLevelSelect`'s pending-consumption
branch, so both entry points to "reveal a world" now agree.

**World Purchase screen's own visual history is worth knowing if debugging it.** First built
around a single supplied design-mockup image, stretched full-screen as the whole background with 3
invisible `Button` hotspots positioned on top of where its baked-in shields happened to render —
workable when only a flat mockup existed, but the shields were then baked pixels in one picture:
impossible to "tighten" or reposition, and it visibly spilled past the safe-area guide on a real
device aspect (caught via a screenshot review). Once real individual shield art landed, the screen
was rebuilt (`BuildWorldPurchaseScreen`) around `landing.png` (full brightness, not the dimmed-
poster convention other overlays use) as the background, `WorldMaze.png` as a top-center badge, and
the 3 shields as real, independently-sized/positioned `CreateIconButton`s (380px each, 30px
spacing) — genuinely tunable now, not baked into one image. (The badge and shield size are both
since superseded — see the two follow-up bullets below and "Settings/Shop/Legal navigation reorg
(2026-08-27)" above for the current `WorldUnlocked.png` header and 350px shields.)

**Backdrop switched to the standard dimmed convention, and the price badge repositioned
(2026-08-26).** `BuildWorldPurchaseScreen`'s root background was still the one holdout using
full-brightness `landing.png` directly (per the note above) instead of `ApplyDimmedLandingBackground`
— every other screen in this family (Settings/Shop/Cosmetics hub/Hat-Trail purchase/Leaderboards)
already used the dimmed `Landing_Opacity.png` convention. Switched to match. Separately, a gameplay
screenshot showed the `3.99.png` price plaque's top edge touching/overlapping the shield row's
bottom edge (both anchored close enough that their bounding boxes met exactly at y=310 in the 1920
reference canvas) — `priceGO`'s `AnchorBottomCenter` offset was pulled in from `(0, 130)` to
`(0, 60)` to open a clear gap. (This still wasn't enough once the header grew again the next day —
see "Settings/Shop/Legal navigation reorg (2026-08-27)" above for the full re-derivation that
replaced these numbers, including shrinking the shields themselves.)

**`CosmeticPurchaseScreen` gained a `comingSoonButtons` array** (wired in `Awake`, same "must wire
listeners in a real `MonoBehaviour.Awake`, never directly from editor-script code" gotcha this
project has hit before) for a shield shown before its own world's content is ready — tapping one
sets `statusText` to "Coming Soon!" instead of attempting a purchase. Currently empty/unused (all 3
shipped worlds have real products), kept for the next purchased world added this way.

### Screens & scene flow (`Scripts/UI`, Phase 5)

**Still single-scene** (see the architecture note at the top) — "scene transitions" are Canvas
panels being shown/hidden, not `SceneManager.LoadScene`. Every top-level screen is a direct child
of the existing `Canvas` GameObject (built by `Phase1ProjectBuilder`, upgraded by
`Phase5ProjectBuilder` to `CanvasScaler.ScaleWithScreenSize`, 1920×1080 reference, 0.5 match —
the "scale properly for different screen sizes" requirement) and is mutually exclusive with every
other top-level screen.

**Title screen (2026-08-30, `TitleScreenController`)** — a new attract-mode screen shown ONLY at
app launch, before Main Menu: `landing.png` at full brightness (no separate logo overlaid on top —
an `FFArcade_Icon.png` square logo was tried first and removed per feedback that it read as
redundant clutter on top of the poster's own baked-in wordmark) with a pulsating `PressStart.png`
prompt (plain alpha lerp, same "sine-wave pulse" convention `GameplayHUD`'s ability-ready flash
uses) and a full-screen invisible tap target. Tapping anywhere calls
`SceneTransitionManager.Instance.ShowOnly(mainMenuScreen)`. It's a real `screenRoots` entry (not an
overlay) and is the ONLY screen active at scene load — `MainMenuController.OnEnable`'s
`PlayLandingMusic()` call now also fires from `TitleScreenController.OnEnable` for the same reason
(so the Theme track starts immediately at launch, before the player ever reaches Main Menu).
Built new because neither `FFArcade_Icon.png` nor `PressStart.png` had any existing slot to wire
into — there was no title/splash screen in the flow before this.

**Flow:** Title Screen (tap to continue) → Main Menu → Level Select → Gameplay HUD → Level Complete
→ Level Select (Skip button) or Level Failed → Gameplay (Retry)/Main Menu. Main Menu's Play button
(`MainMenuController`) calls
`SceneTransitionManager.ShowOnly(levelSelectScreen)` directly — Level Select (see its own section
below) is where a level actually gets picked and `GameManager.LoadLevel` + `ShowOnly(gameplayScreen)`
happen. There is no intermediate "World Map" step and no "VS" matchup screen/countdown. (An
intermediate `WorldMapController` screen existed here through the 2026-07-31 mockup pass but was
removed later — see "Removed: World Map screen" below. A `MatchupScreenController` screen existed
even earlier and was removed separately — see "Removed: Matchup screen" below.)
**`SceneTransitionManager`** (`Core`) is the single place this is orchestrated: `ShowOnly
(GameObject)` deactivates every screen in its `screenRoots` array and activates just the target,
wrapped in a black-`CanvasGroup` fade (`TransitionTo(Action swapScreens)` is the more general form
`ShowOnly` is built on, for cases — none currently — that need a custom swap instead of "hide all,
show one"). Screen controllers never call `SetActive` on each other directly; they call
`SceneTransitionManager.Instance.ShowOnly(targetScreen)`.

**Overlays are NOT in `screenRoots`** — Pause, Settings, the Store "coming soon" placeholder, and
New Character Unlock layer on top of whatever's currently showing (almost always Gameplay or
Level Complete) rather than going through `SceneTransitionManager.ShowOnly`, and manage their own
`SetActive` directly (instant show/hide, no fade). Originally this also meant "dim gameplay, don't
replace it" (a semi-transparent black overlay) — Pause (and Choose Character, which layers on top
of Pause) dropped that in the 2026-07-31 mockup pass in favour of `World1_Cornfield.png` as an
opaque backdrop, so gameplay is no longer visible behind either while paused. Settings' backdrop
was always opaque regardless of which screen opened it.

**Removed: World Map screen.** An intermediate `WorldMapController` screen used to sit between Main
Menu and Level Select — just `Map.png` background art with bottom-corner Play/Home icon buttons,
tapping Play opened Level Select. It was deleted entirely (not just unlinked): `WorldMapController.cs`
and its prefab-only `LevelMarker.cs`/`LevelMarker.prefab` (the earlier scrolling level-marker strip
this screen's `BuildLevelMarkerPrefab` step still built but never wired — see the old "known gap"
note this section used to carry) are gone from the repo. `MainMenuController.playButton` now calls
`SceneTransitionManager.ShowOnly(levelSelectScreen)` directly. `Phase5ProjectBuilder` no longer
builds `WorldMapScreen` or the `LevelMarker` prefab (removed from `screenRoots` and
`WireCrossReferences`), `ArtWiringBuilder` no longer references `Map.png` or wires a
`WorldMapScreen/PlayButton`/`HomeButton` (the constant and both wiring calls were deleted — `Map.png`
never existed on disk in the first place, this wasn't a case of removing working art), and
`Phase5Test`/`LevelSelectTest` drive Main Menu → Level Select directly instead of via World Map.
Reason: Level Select's own world-badge carousel already fully replaced what World Map's `Map.png`
art was showing, making the extra tap-through redundant. If you're reading older commit history or
design notes that mention "World Map" as a live screen, they predate this removal.

**Removed: Matchup screen.** The Phase 5 "VS" card screen (`MatchupScreenController`, shown between
World Map and Gameplay — character card vs. up to 3 robot cards, plus a 3-2-1-GO countdown) was
deleted entirely after playtesting — it read as tonally mismatched with the rest of the game.
Navigation from World Map (and, after World Map's own removal above, from Main Menu) calls
`GameManager.LoadLevel` + `SceneTransitionManager.ShowOnly(gameplayScreen)` directly; there is no
countdown replacement. `Phase5ProjectBuilder` no longer builds a `MatchupScreen` (removed from
`screenRoots` and `WireCrossReferences`), `ArtWiringBuilder` no longer wires `matchup.png` or its
buttons (the file itself is unused now — left on disk, not deleted), and `Phase5Test`'s
navigation check calls `GameManager.LoadLevel`/`ShowOnly` directly instead of driving a Matchup
Play button. If you're reading older commit history or design notes that mention "Matchup," they
predate this removal.

**Landing/Gameplay-HUD cleanup (post-Phase-5):** once real art landed, screens got stripped down
from their original Phase 5 layouts:

- **Main Menu** (`MainMenuController`) was cut down to two icon buttons directly on `landing.png`
  (which already bakes in the "FARM FURY ARCADE" logo) — `PlayButton` bottom-left → Level Select,
  `SettingsButton` bottom-right → the Settings overlay. The old vertical button stack (Character
  Roster/Daily Challenge/Store/Leaderboards) and its duplicate "Title" text are gone, along with
  the `MainMenuScreen/Content` vertical group they lived in. Character Roster still has no entry
  point (see "Known gaps"). Store regained an entry point later (Monetisation Phase 3's IAP
  plumbing) — a third `ShopButton` opens `ShopController` (see "IAP plumbing" above); Main Menu is
  a three-button screen again, not two, as of that change.

  **An Exit button (`Exit.png`) was added next to Settings (2026-09-14)** — `MainMenuController`
  gained an `exitButton` field, sized to the same 160px height as Play/Settings with width derived
  from `Exit.png`'s own real aspect (552x256) rather than forced square, positioned immediately
  left of Settings with a fixed 20px gap. Tapping it calls `Application.Quit()`, wrapped in
  `#if UNITY_EDITOR: EditorApplication.isPlaying = false #else: Application.Quit()` so it's also
  useful for stopping Play Mode during testing. **`Application.Quit()` is a documented no-op on
  iOS** — Apple does not allow an app to self-terminate, so this button has no visible effect on
  iOS builds; it only actually exits the app on Android.

  **Shop button went through two art passes.** It used a plain orange placeholder + "Shop" text
  label until `Shop.png` (originally a wide banner with its own "Shop" label + coin icon baked in)
  landed, bottom-centre between Play and Settings, box widened 160x130 → 260x130 to match the art's
  ~2:1 aspect. That banner art was later swapped for a square 500x500 cash-wad plaque icon (same
  filename, `Shop.png`, overwritten in place — the original banner survives on disk renamed to
  `ShopBanner.png`, unused) and the button relocated to a top-right 160x160 icon (matching Play/
  Settings' size), inset (-100,-50) — pixel-checked against `landing.png`'s own layout (1280x720
  source) to confirm this sits in clear sky above the "ARCADE" ribbon (which starts around y=200 of
  that source), so it never overlaps the baked-in header text. (`ArtWiringBuilder.SetImageSprite`
  always applies `Image.Type.Sliced`, which ignores `preserveAspect`, so the box's own aspect
  matching the art is what actually prevents squashing — same fix as the Coin Balance Chip below,
  and the same pattern that bit the Revive Prompt panel and Level Complete panel too.)

  **Leaderboards and Daily Challenge briefly got their own Main Menu top-corner buttons** (to close
  the "no entry point" gap noted below), then were relocated again per feedback that the landing
  page should stay to just Play/Settings/Shop: **Leaderboards moved to the Settings overlay**
  (`SettingsPanel.leaderboardsButton`, top-right, `Leaderboard.png` — a 666x392 hanging wood sign
  with its own "Leader Board" label baked in, opens `LeaderboardsScreen`) — reachable from both Main
  Menu and Pause now, not just the landing page, since Settings opens from either. **Daily Challenge
  moved to Level Select** (`LevelSelectController.dailyChallengeButton`, top-right, `Challenge.png`,
  same sign convention/aspect as Leaderboard's — always visible in both the world-select carousel
  and tile-grid states, unlike `CurrentWorldIndicator` which only occupies the opposite top-left
  corner in the tile-grid state). Both buttons use the same 380x224 box size/inset for visual
  consistency between the two relocated features. `LeaderboardsScreen`/`CharacterRosterScreen` keep
  their own `mainMenuScreen` back-reference for their "Back" buttons regardless of which screen
  opened them.
- **World Map** at this point in the project's history had similarly lost its top-left `HomeButton`
  + horizontally-scrolling level-marker strip (`LevelMarker`/`StarDisplay`, built via
  `CreateHorizontalScrollView`) in favour of the same bottom-left/right icon-button convention as
  Main Menu. The screen itself, and this marker-strip infrastructure, are gone now — see "Removed:
  World Map screen" above.
- **Gameplay HUD** (`GameplayHUD`) lost its `SwapButton` in this original cleanup — Tab
  (`ChooseCharacterScreen.ToggleOpen`) still triggered it directly via `InputController`, so
  removing the button didn't remove the feature. `AbilityButton` survives as the character portrait
  itself (see below). **A swap button returned to this screen 2026-08-27** (moved here from Pause,
  above the ability icon) — see the "Swap Character button added" bullet further down.

  **The portrait art on this button was later swapped for a dedicated ability icon** (2026-08-21):
  `CharacterData.abilityIconSprite` is a new field (falls back to `portraitSprite` when unset) that
  `GameplayHUD.RefreshPortrait` now shows instead of the plain character portrait — wired via
  `ArtWiringBuilder.WireAbilityIcons` from 7 new per-character `{Name}_ability.png` files
  (`Sprites/UI/`). Horace has no dedicated icon yet, so his button still falls back to
  `portraitSprite`.

  **Cooldown ring and gold circle backdrop removed (2026-08-21 follow-up), replaced with a scale
  pulsate.** The button briefly had a radial-filled `AbilityCooldownRing` Image behind the portrait
  (`fillAmount` driven by `GameplayHUD.HandleAbilityCooldownChanged`, in lockstep with the portrait's
  grey-out-on-cooldown tint) plus a solid gold circle backdrop (`PlaceholderSprite.GetCircle`) behind
  the character art — per direct feedback ("the yellow background of the ability is not gone") both
  read as visual clutter once a real ability icon existed, and were removed entirely. The button's
  own root `Image` is now fully transparent (`Color.clear`, raycast-target only — same "invisible
  root, art on a child" convention `CharacterSelectCard`'s root `Image` uses), leaving just the
  `PortraitArt` child's icon. `GameplayHUD.StartReadyFlash`/`ReadyFlashRoutine` (fired once the
  cooldown reaches zero, stopped via `StopReadyFlash` on ability use/character swap/`OnDisable`) now
  scales `characterPortrait.rectTransform.localScale` between 1x and `PulseScaleMax` (1.18x) on the
  same sine wave the colour Lerp toward `AbilityFlashColor` already used, so "ready" reads as an
  actual pulsating icon rather than a static square changing shade — per feedback that the colour-
  only flash "does not pulsate." The skip-cooldown (coin)/watch-ad buttons' screen positions are now
  computed directly off the ability icon's own inset/size rather than the old ring's geometry, since
  the ring itself no longer exists.

  **Ability icon enlarged and shifted left** (same 2026-08-21 pass, separate feedback): grew from
  120x120 to 150x150 (`Phase5ProjectBuilder.BuildGameplayHUD`'s new `abilityButtonSize` constant,
  distinct from `clusterButtonSize` which still governs Pause's own 120x120 size) and shifted 30px
  further left via its own `abilityInsetX` (`clusterInsetX - abilityShiftLeft`), independent of
  Pause's X position. Pause's own Y offset was recomputed against `abilityButtonSize` (not the old
  shared `clusterButtonSize`) so it still clears the now-taller icon beneath it without overlapping.

  **Whole bottom-right/bottom-left cluster reworked again on 2026-08-23**, across several rounds of
  feedback:
  - **Pause moved to sit above the D-pad** (was stacked above the ability icon on the right) —
    centred over the Up button specifically, `clusterSpacing` above its top edge. **Real bug found
    and fixed**: the first version of this move miscomputed Up's own centre/top edge, since
    `AnchorBottomLeft`'s offset is the button's bottom-left CORNER, not its centre — treating it as
    a centre put Pause roughly half a button-width too far left/low, overlapping Up instead of
    sitting cleanly above it (caught via a gameplay screenshot). `upButtonCenterX`/`upButtonTopEdge`
    now compute Up's true centre/top edge the same way its own `AnchorBottomLeft` call does. Pause
    was then also resized to match the D-pad's own button size (`dpadButtonSize`, 90x90 — was
    `clusterButtonSize`, 120x120) per further feedback that it should read as part of the same
    diamond, not its old larger ability-cluster size. D-pad itself shifted down/left (inset
    260/240 → 235/210) both to stay inside the yellow safe-area guide and to open headroom for
    Pause above it.
  - **`clusterSpacing` bumped 20 → 30** and now drives every gap in the ability-icon corner
    uniformly (Pause-above-D-pad, ability-icon-to-WatchAd, skip-cooldown-to-icon) per feedback to
    "make sure all spacing is equal and neat," rather than several different hand-tuned values.
  - **Ability icon enlarged again, 150 → 210.**
  - **WatchAdSkipCooldownButton moved from beside the ability icon to directly BELOW it**, and the
    icon raised by the button's own height + `clusterSpacing` to make room. Enlarged from a 64x64
    square to a 170x71 banner (matching `WatchAd.png`'s real 512x214 aspect so the Sliced stretch
    stays uniform, same "box aspect must match the art" fix used throughout this project) and now
    shows that real art instead of a plain "AD" text label (wired in `ArtWiringBuilder.
    WireMonetisationArt`) — `SkipCooldownButton` (the coin-cost "-3" one) stays to the icon's left,
    unchanged in size, just re-centred against the icon's new, higher position. **`SkipCooldownButton`
    itself no longer exists as of 2026-08-28** — reworked into a coin badge overlaid on the ability
    icon (see the "Skip ability cooldown" bullet under Monetisation above); the icon-to-WatchAd gap
    described here was also tightened to its own smaller `abilityToWatchAdSpacing` (12, was the
    shared `clusterSpacing` of 30) the same session, per feedback it read as too wide —
    `clusterSpacing` itself is untouched, still governing the Pause-above-D-pad gap.

  **A `SafeArea` intermediate parent was added under `GameplayScreen` (2026-08-28, iOS/cross-
  platform audit finding C3.3)** — `Utilities/SafeArea.cs` shrinks its own RectTransform's anchors
  to `Screen.safeArea` live, and every element this section describes (timer/score, coin balance,
  ability/swap cluster, D-pad, Pause, Revive prompt) is now built under it instead of directly on
  `GameplayScreen`, so none of it ever renders under a notch/Dynamic Island/gesture bar. Two real
  bugs this introduced, both found and fixed 2026-08-29 via a direct device screenshot after a
  report that "buttons, icons, counters are all overlaying the mazes" and that the D-pad/Pause had
  "disappeared" entirely:
  1. **`ArtWiringBuilder`'s sprite-wiring paths were never updated for the reparent** — `PauseButton`/
     `DPadUpButton`/etc.'s `Color.clear` background relies entirely on a wired sprite for any visible
     art, and `SetImageSprite("GameplayScreen/PauseButton", ...)` etc. now silently failed
     (`Transform.Find` doesn't recurse through the new intermediate level; it just logs a console
     warning, never throws) — leaving the D-pad and Pause fully invisible, not just misplaced. Fixed
     by inserting `SafeArea/` into all 6 affected paths (D-pad ×4, Pause, Revive prompt panel ×4,
     WatchAdSkipCooldownButton, Score/Timer font) in `ArtWiringBuilder.cs`. Same silent-path-
     mismatch-after-reparenting class of bug this project has hit before.
  2. **Every corner inset in `BuildGameplayHUD` was tuned back when these elements sat directly on
     the raw screen edge** — `SafeArea` now shrinks the coordinate space FIRST, and every
     `AnchorTopLeft`/`AnchorBottomRight`/etc. call measures its inset from that already-inset edge,
     not the physical screen edge. On a device that reports a real safe-area inset, the two stack:
     the deep "clear the maze" values tuned pre-SafeArea double-inset every corner element, pulling
     the whole HUD further inward and deeper onto the maze's own rendered tiles instead of off them.
     Reduced across the board to remove the double-count (SafeArea's own shrink now already does the
     "clear the device's real unsafe edge" job, so these are just residual breathing room, not
     double duty): `TimerText`/`ScoreText` inset 170→110→60 (kept the same 90px gap between them),
     `CoinBalanceDisplay` -170,-80→-100,-40, ability/swap cluster `clusterInsetX` -160→-100→-60 /
     `clusterInsetY` 90→50, D-pad `dpadInsetX` 235→150→115 / `dpadInsetY` 210→140 (Pause's own
     position is derived from the D-pad's Up button, so it follows automatically). Ability/swap
     icons also separately shrunk 210→180 and shifted right (`abilityShiftLeft` 30→10) per a
     follow-up screenshot showing them still crowding the yellow safe-area guide's right edge; coin
     display separately shifted to -70,-70 for the same reason. **If a future HUD element reads as
     misplaced on a real device but looks fine in a plain Editor Play Mode test (where
     `Screen.safeArea` reliably returns the full screen, making `SafeArea` a no-op), check for this
     exact double-inset pattern first** — Editor testing without a notched device/simulator profile
     selected in the Game View won't reproduce it at all.

  **Swap Character button added (2026-08-27)**, directly above the ability icon — same X inset and
  same size (`abilityButtonSize`, per explicit direction), raised by the icon's own height +
  `clusterSpacing`. Moved here from Pause, which dropped it entirely in its own 2026-08-27 mockup
  redesign (see the Level Failed/Pause bullet under "Art status" below) — the ask was specifically
  so a mobile player can reach character swap with a thumb mid-run without opening Pause first.
  Uses a new icon (`SwapCharacterIcon.png`, a circular wood badge with a double-headed arrow — not
  the same file as the older `SwapCharacter.png` rectangular text-label button, which is now
  unused). `GameplayHUD` gained `swapCharacterButton`/`chooseCharacterScreen` fields; tapping it
  just calls `chooseCharacterScreen.Show()`, same convention Pause's old button used. Tab
  (`InputController.OnSwapMenuToggleInput`) still works as an independent shortcut, unchanged.

  **Locker button added (2026-09-09)**, directly above Swap Character (same X inset/size, one more
  `abilityButtonSize + clusterSpacing` step up the stack). Reuses `Cosmetics_Icon.png` (the Shop
  hub's own Cosmetics icon — same underlying concept, different entry point) rather than
  commissioning dedicated art. Opens `LockerScreen` — see its own "In-maze Locker" section under
  Cosmetics for the full flow.

  **This "no changes were needed" claim was wrong — a real bug, found and fixed 2026-08-29.**
  Neither the HUD button nor Tab ever called `GameManager.PauseGame()` before opening this screen
  (unlike the old Pause-hosted entry point, which had already frozen time by the time this screen
  showed) — so `Time.timeScale` stayed at 1 and `CurrentState` stayed `Playing` the whole time a
  player browsed characters mid-run. `GameManager.Update()` checks the 120s level timer every frame
  regardless of `Time.timeScale`, so the timer kept burning for real behind the full-screen
  overlay; if it ran out mid-browse, `EndLevel(false)` silently flipped `GameState` to
  `LevelFailed` underneath the still-open picker, and closing the picker afterward never noticed —
  its "resume gameplay" checks only fired for `GameState.Paused`, which it no longer was. Symptom
  reported as three separate things that were actually one bug: "swap character → land on Level
  Complete/Failed with no way back to the game," "the level ended before all the pellets were
  collected" (the timer, not the crop count, was the real cause), and robots appearing to have
  "suddenly gotten faster" (they'd kept chasing in real time the whole time input was blocked by
  the overlay). Fixed in `ChooseCharacterScreen`: `Show()` now calls `PauseGame()` itself whenever
  the game wasn't already paused (tracked via `_gameWasAlreadyPaused`), and `Close()`/`SelectRoutine`
  use that flag to decide whether Back should hand control back to the Pause menu or resume
  gameplay directly — matching every other overlay's "freeze time while shown" convention instead
  of silently relying on an entry point that no longer always freezes it first.

  `SoundButton`/`HomeButton` were removed too (per playtest feedback) — both are reachable via
  Pause instead (Settings' music/SFX toggles, Pause's own Quit button) — leaving just a single
  `160x160` `PauseButton` (originally bottom-left, matching the Main Menu's Play/Settings buttons;
  swapped to bottom-right in a later pass — see the device-frame-review bullet below for why). A
  vacant `Btn_plaque.png` backdrop ("SideBackdrop") used to run down the right side as a
  placeholder for future writing/navigation — removed entirely after review, since it had no
  behaviour and read as an oversized, unexplained button. `ScoreText`/`TimerText` were later pulled
  further in from the screen edges (an original inset sat above/outside the backdrop art's own
  safe-area guide once viewed on a device frame), enlarged, and given the `Bangers SDF` cartoon font
  (`ArtWiringBuilder.WireGameplayFont` — bundled with TMP's own Examples & Extras, already has a
  correctly-generated SDF material unlike `Inter-Regular SDF`'s broken shader, so no
  import/generation step needed). **Text colour switched from plain white to a dark brown
  (`Phase5ProjectBuilder`'s `hudTextColor`, `(0.25, 0.15, 0.06)`, same tone Level Complete/Level
  Failed's score text already uses) on 2026-08-28** — white was unreadable against the bright sky/
  backdrop art behind it, per a gameplay screenshot review. `GameplayHUD.RefreshTimerText`'s
  red warning-pulse (last 15s) needed no matching change — it caches whatever colour `timerText`
  actually has at runtime (`_timerNormalColor`) and lerps from that, so it picked up the new base
  colour automatically. `LevelText` (the level name header) was removed outright — it
  duplicated what the Level Select tile the player just tapped already established. An on-screen
  **directional pad** (`UI/DirectionalPadController`, originally right side, diamond layout —
  `up`/`down`/`left`/`right.png`, each already a complete rounded button with no separate
  background needed; swapped to the left side in a later pass, see below)
  was added as a touch-friendly alternative to keyboard/swipe; each button calls
  `InputController.PressDirection`/`ReleaseDirection`, the same press/release API keyboard uses,
  so `GridMovement` needs no awareness that a third input source exists.
- Three always-on `OnGUI` debug overlays (`Phase1Test`/`Phase2Test`/`Phase3Test`/`Phase4Test` manual
  test buttons, independent of their `runOnStart` flag) used to render on top of every screen in
  every Play session. `Editor/SceneCleanupBuilder.DisableDebugTestOverlays` (`Farm Fury Arcade >
  Disable Debug Test Overlays`) deactivates all 6 test GameObjects (`Phase1Test` through
  `Phase5Test`, plus `LevelSelectTest`) — safe to re-run, and also de-duplicates them via
  `DedupeAndDisable<T>()`. **This de-dup step matters more than it looks**: `Phase2/3/4/5
  ProjectBuilder` each look up their own test object with a Find-or-create check before adding one,
  and `GameObject.Find` only matches **active** objects — once `DisableDebugTestOverlays` deactivates
  one, a later re-run of that phase's `BuildAll` couldn't find it and silently spawned a fresh
  active duplicate every time. This actually happened during one long session of repeated rebuilds
  and was the real cause of a persistent "black tiles" debug-overlay bug that looked like it kept
  "coming back after being fixed" — it wasn't coming back, a new one was being created each rebuild.
  `Phase2ProjectBuilder`/`Phase3ProjectBuilder`/`Phase4ProjectBuilder` (matching the fix
  `Phase5ProjectBuilder` already had for `Phase5Test`/`LevelSelectTest`) now look up their test
  object via `Resources.FindObjectsOfTypeAll<T>().FirstOrDefault(t => !EditorUtility.
  IsPersistent(t.gameObject))` instead of `GameObject.Find`, so a disabled instance is still found
  and reused. **Still re-run `Disable Debug Test Overlays` after any batch of `PhaseNProjectBuilder.
  BuildAll` calls anyway** — it's the only step that actually collapses duplicates already created by
  older code, and it's cheap/idempotent. Re-enable a specific test (Inspector checkbox, or its
  `ContextMenu`) to run its manual test battery again.

**Gameplay → Level Complete/Failed is push-triggered, not pulled:** `GameplayHUD.Update()` polls
`GameManager.CurrentState` every frame (it keeps running during Pause, since `Time.timeScale`
freezing doesn't stop `Update()`, only physics/animation driven by scaled time) and calls
`ShowOnly` the instant it observes `LevelComplete` or `LevelFailed`. This is the single place that
reacts to level-end state, rather than every possible level-ending action (crop collection,
pause-menu quit, a future timer) separately knowing which screen to show.

**`GameManager.LastLevelResult`** (a struct, not persisted) is computed once in
`EndLevel(true)` and read by `LevelCompleteController` — it does not recompute anything. Star
thresholds: 1 star for completing at all, 2 at 75% of `LevelData.ComputeMaxPossibleScoreEstimate()`,
3 at 95%. That estimate (guaranteed collection score + power-pellet count × 8000 [the max
200/400/800/1600/+5000 chain] + a flat 500 time-bonus cap + 500 perfect-run cap) is a **deliberate
approximation** for star-threshold purposes, not a tuned "perfect play" number — the real
achievable robot-chain bonus depends on how many robots happen to be near the player when each
pellet triggers, which varies run to run. Revisit with real playtest data once more than 2 levels
exist. Coins earned: `10 + stars × 5` (also a placeholder formula, easy to retune in one place —
`GameManager.ComputeLevelResult`).

**Score breakdown categories** (`ScoreManager.CropPoints`/`RobotPoints`) are tracked *alongside*
`CurrentMazeScore`, not instead of it — `CropCollector` calls `AddCropPoints`, `ChaseScoreManager`
calls `AddRobotPoints`, both still route through `AddPoints` internally so the running total stays
correct. Time/perfect bonuses are folded into `CurrentMazeScore` inside `ComputeLevelResult` itself
(via a plain `AddPoints` call) so the HUD's live score and the final `LevelResult.totalScore` never
disagree.

**`ComboSystem.CombosTriggeredThisMaze`** is a simple ordered name list, reset with everything
else in `ComboSystem.ResetForNewMaze()`. It (and the crop/robot/time/perfect-bonus breakdown, and
coins-earned) is no longer displayed anywhere — `LevelCompleteController` was simplified to a
Canva mockup (2026-07-31) that only has room for stars + a score readout on `LevelComplete.png`'s
own wooden shelf (see "Art status" below); the underlying data these used to read is all still
computed (`GameManager.LastLevelResult`, `ScoreManager`'s breakdown fields, `SaveManager`'s coin
balance) in case a future screen wants to surface it again, only the display was removed.

**`UnlockManager.LastUnlockedBatch`** is how `LevelCompleteController` knows to show
`NewCharacterUnlockScreen` automatically after the star/score celebration finishes, without
`UnlockManager` needing to know anything about UI — it just records what
`CheckUnlocksOnLevelComplete` unlocked on its most recent call.

**`GameManager.JustUnlockedWorldIndex`** is the same idea for worlds — set (or reset to null) at
the top of every `EndLevel(true)` call, non-null only when the completed level is a world's gate
level (its own index is the last level of a world) at `UnlockProgression.WorldGateStarRequirement`+
stars (**1**, i.e. just completed — dropped from 2 on 2026-09-09, per direct feedback that a 2-star
requirement gated core progression behind the pellet-chain-kill bonus's RNG rather than a clean
skill check; see that constant's own comment in `Utilities/UnlockProgression.cs`), that world's
`LevelData` actually exists (World 3/4 have no next-world content yet in some cases), and
`SaveManager.HasSeenWorldUnlock(world)` is still false. That last check is the load-bearing one: an
earlier version compared this level's stars-before-this-call to stars-after, which meant the
celebration silently never fired for anyone who'd already qualified on a gate level *some other
way* than this exact `EndLevel` transition (replaying an already-qualifying level, or
`SceneCleanupBuilder`'s "Set 3 Stars on all levels" debug tool writing stars directly via
`SaveManager`, bypassing `EndLevel` entirely) — the world was genuinely unlocked, but the player had
never actually seen the celebration for it. `HasSeenWorldUnlock`/`SetWorldUnlockSeen` (persisted
PlayerPrefs flags, same one-shot convention as `IsCharacterUnlocked`) fix that: the celebration
fires the first time it's actually shown, regardless of how the stars themselves got there, and
`SetWorldUnlockSeen` is called immediately so replaying the gate level afterward never re-fires it.

`LevelCompleteController`'s celebration sequence reads this after the star/score/character-unlock
beats: if set, it shows **`NewWorldUnlockScreen`** — the world's badge sprite
(`LevelSelectController.GetWorldSignSprite`) bursts in with an overshoot pop, pulses
(enlarges/shrinks) a couple of times, then waits for the player to **tap the screen** before
calling its `onComplete` callback, which `LevelCompleteController` uses to automatically show Level
Select in its world-select state (the newly unlocked badge already renders coloured/tappable there,
since save data was updated before this overlay even showed). The tap gate replaced an original
fixed-hold-then-auto-advance design after playtesting read the whole beat as "nothing happened, it
was very fast" — by the time a player's eye caught the badge, the screen had already moved on.
`NewCharacterUnlockScreen` now uses the same tap-to-dismiss convention (see its own bullet under
"Art status" — it originally auto-dismissed on a fixed timer, unlike this screen, but was later
changed to match). If both a character and a world unlock on the same completion,
`LevelCompleteController` waits for the character card's own dismissal (via an optional
`onDismissed` callback `NewCharacterUnlockScreen.Show` now accepts) before starting the world-unlock
beat, so the two overlays never visually collide.

**The badge's own size was silently broken the whole time, same root cause as
`NewCharacterUnlockScreen`'s card** (see that bullet): built via `CreateImage`, whose width/height
arguments only set a `LayoutElement` a plain (non-`LayoutGroup`) parent panel never reads, so
`worldBadgeRect.sizeDelta` stayed at Unity's default 100x100 regardless of the 850x850 requested —
the burst-in/pulse animation itself was working correctly the whole time, it was just animating up
to a 100x100 target, which is why the badge always rendered tiny no matter how the animation looked
in code review. Fixed by setting `sizeDelta` explicitly. Two more additions per a later benchmark
mockup: a shared **"World Unlocked" wood-sign banner** (`WorldUnlockedBanner`, `WorldUnlocked.png`
— reused across all 4 worlds, unlike the per-world badge below it) above the badge, and the flat
solid-black background replaced with the just-unlocked world's own gameplay backdrop sprite shown
at `BackgroundAlpha` (55%) behind everything (`Background`, first child so it draws behind the
banner/badge/hint) — looked up per-world via `TileMapRenderer.GetOrAddArtSet((MazeType)world).
backdropSprite`, so it works for all 4 worlds generically with no per-world special-casing.
`NewWorldUnlockScreen.Show` gained a `worldBackdropSprite` parameter accordingly;
`LevelCompleteController` fetches it via `FindFirstObjectByType<TileMapRenderer>()` before calling
`Show`.

**Badge shrunk again, and the transition into it hardened (2026-09-11), per a direct screenshot
showing the badge overlapping the screen's own edges/safe-area guide on a real device.** 850x850
(44% of the 1920-wide reference canvas) left too little margin once `CanvasScaler`'s actual
match-width-or-height blend narrows the effective canvas width below 1920 on an aspect narrower
than the reference 16:9 — shrunk to 600x600, anchor nudged from 0.6 to 0.55 to keep clear of the
`WorldUnlockedBanner` above it. The same report also flagged the badge appearing to interfere with
Level Complete's own still-settling star/score reveal — reviewed the whole `CelebrationSequence`
coroutine and confirmed it was already strictly sequenced (stars → score countup → optional
character-unlock card → world badge, each step genuinely `yield`-awaited, never fired
concurrently), so there was no literal race to fix, but three real hardening changes went in
anyway: (1) `PreWorldUnlockDelaySeconds` (0.8s, new — was reusing the much shorter
`PreUnlockDelaySeconds`, 0.3s, meant for the smaller character-unlock hand-off) gives the badge
its own more generous pause after the score finishes counting up, so the transition doesn't read
as cutting the reveal off early; (2) both `NewWorldUnlockScreen.Show` and
`NewCharacterUnlockScreen.Show` now call `transform.SetAsLastSibling()` on entry (same convention
`ComboHypeScreen` already used) — their build-time sibling order already happens to put them last,
but that was a coincidence of `BuildLevelComplete`'s own element-creation order, not a runtime
guarantee, so this closes off a future reorder silently breaking draw order; (3)
`LevelCompleteController.OnEnable` now stops any already-running `_celebrationRoutine` before
starting a new one, so two overlapping celebration coroutines can never run at once even if
`OnEnable` somehow fires twice in a row. A `Debug.LogWarning` was also added for the case
`GetOrAddArtSet(...).backdropSprite` resolves null (distinguishes "no `TileMapRenderer` found at
all" from "this world's `MazeArtSet.backdropSprite` genuinely isn't wired" from the Console instead
of only from a screenshot) — the reported screenshot showed a plain black background instead of
Veg Patch's own scenery despite the scene's own serialized `mazeArtSets` data having a real
`backdropSprite` GUID for `mazeType: 1` (Veg Patch) when checked directly, so if this warning does
NOT fire on a repro, the cause is somewhere in `Image` rendering rather than data resolution and
needs a different investigation.

**That "somewhere in `Image` rendering" cause was found and fixed 2026-09-18.**
`NewWorldUnlockScreen`'s `backgroundImage.color` was built as `(0,0,0,0)` — fully transparent
BLACK, not white (see `Phase5ProjectBuilder`'s `worldUnlockBackgroundGO` setup) — and `Show()` used
to reuse that existing color's RGB and only touch alpha (`new Color(c.r, c.g, c.b, BackgroundAlpha)`).
Since a UI `Image` renders as `sprite pixels * color`, an RGB of `(0,0,0)` tints ANY assigned sprite
to solid black regardless of alpha — so the real backdrop art was never visible, just an
increasingly-opaque black rectangle, which is why data resolution (the warning above) was always
clean while the screenshot still showed a plain black background. Fixed by tinting white
(`new Color(1f, 1f, 1f, BackgroundAlpha)`) so the sprite's own real colours show through at
`BackgroundAlpha` as intended, with only alpha controlling the fade.

**Real bug found and fixed (2026-09-24, Android playtest): the New Character and New World unlock
screens never appeared.** Both are shown from `LevelCompleteController.CelebrationSequence` roughly 2s
after Level Complete opens, but Play was tappable immediately; tapping it swapped the screen out and
stopped the coroutine before either overlay showed. The unlocks themselves are saved earlier, in
`GameManager.EndLevel` (character unlocked, world marked seen), so the celebration was lost for good
and characters simply appeared on Choose Character. Play is now `interactable = false` from `OnEnable`
until the sequence ends. Not yet confirmed on a device.

**`ChooseCharacterScreen`** (real uGUI, `Scripts/UI/ChooseCharacterScreen.cs` +
`CharacterSelectCard.cs`) replaced the Phase 4 `CharacterSwapUI` `OnGUI` panel. Not a
`SceneTransitionManager` screen — like Pause/Settings, it's an overlay shown/hidden directly
(`Show()`/`ToggleOpen()`), temporarily taking Pause's place on top of Gameplay and handing back to
it afterward (`pauseMenuScreen` back-reference). Background is `World1_Cornfield.png` (same
backdrop as Pause) with `Logo.png` top-left and a round back button bottom-left (Btn_home.png
substituted for the mockup's unmatched triangle icon — see `CreateRoundBackButton`'s doc comment
in `Phase5ProjectBuilder`), per a 2026-07-31 Canva mockup. One `CharacterSelectCard` per
`CharacterData.GetAllCharacterData()` entry sits in a `CardCarouselController` (the same
component Level Select's world picker uses — see that section above), each showing
`CharacterData.selectCardArt` — a dedicated framed "animal card" image per character
(`Sprites/UI/{Name}_{Species}.png`, own wood-frame border baked in, distinct from the plain
`portraitSprite` front sprite used elsewhere) — or a placeholder square for any character without
one. Locked cards show a "LOCKED" overlay and their `Button.interactable` is `false`; the active
character's card is also non-interactable (can't "swap" to the character already active) — a
non-interactable `Button` also means the carousel can't re-centre onto that card via tap, only via
drag. `CharacterSelectCard.activeHighlight` (an 85%-opaque yellow square behind the centred card)
was removed per feedback that it read as a distracting yellow background block rather than a subtle
highlight — the field is left null-safe (its `SetActive` call is already guarded) rather than
stripped from the script, so nothing else needed to change. Flick to cycle which card is centred; tapping the
centred card pops it (scale, `SetAsLastSibling`, `carousel.enabled = false` first — see
`CardCarouselController`'s gotcha above), deducts the same 1-coin cost `CharacterSwapUI` used to
(free if the player has 0), calls `CharacterManager.SwapCharacter`, then auto-closes back to
Pause. Tab still toggles it too, via the same `InputController.OnSwapMenuToggleInput` event
`CharacterSwapUI` used — nothing else needed to change to preserve that shortcut.

**`ChooseCharacterScreen`'s backdrop (`World1_Cornfield.png`) went through a full rework
(2026-09-06) after a real device screenshot showed its baked-in moon rendering as an oval, not a
circle.** Root cause: the backdrop was a plain full-stretch `Image` (`Image.Type.Simple`, no
`preserveAspect`) directly on the screen root — this stretches non-uniformly (independent x/y
scale factors) to exactly fill whatever aspect the device screen happens to be, which distorts
the art whenever that aspect doesn't match the source image's own ~1.77:1. Fixed by moving the
backdrop onto its own child, `ChooseCharacterScreen/Backdrop`, carrying an `AspectRatioFitter` in
`EnvelopeParent` mode (uniformly scales to fully *cover* the screen, cropping overflow top/bottom
or left/right as needed, never distorting) instead of a plain stretch — `ArtWiringBuilder`'s new
`SetAspectFillBackground` (replacing `SetScreenBackground` for this one screen) sets both the
sprite and the fitter's `aspectRatio` from that sprite's own real pixel dimensions, so it stays
correct even if the art file is ever replaced. The screen root's own `Image` (from `CreatePanel`)
is left as a plain black fallback behind this, unchanged.

**A power-play (combo icon) showcase was added over the moon in the same session, then swapped
with the Logo per direct request.** `PowerPlayMoonShowcase.cs` (`Scripts/UI`) is a small component
that cross-fades through a fixed sprite array on a timer (2.5s hold, 0.3s fade each way) — built
generically (just `targetImage`/`icons`/`displaySeconds`/`fadeSeconds` fields) rather than reading
`CharacterData.abilityIconSprite` per-character, since what it actually shows is the 8-combo
system's own icon art (`CrossFire.png`/`DoubleSlam.png`/`IronStampede.png`/`KicknRoll.png`/
`SkipShatter.png` — the 5 of 8 combos with real art so far, same set `ComboNotificationBanner`
shows in-maze), not a single character's own ability — "power play" means pairing two characters,
which an ability icon alone doesn't convey. It was originally positioned as a stretch-anchored
child of `Backdrop`, matching the moon's own measured fraction bounds so it would distort
identically to whatever the (then-stretching) backdrop did — once the backdrop was fixed to no
longer stretch, that approach was replaced entirely: **Logo and the power-play showcase were
swapped outright, per direct request**, since a decorative logo doesn't need to precisely match
the moon's silhouette the way an icon meant to sit exactly on it does. `LogoImage` is now a plain
fixed-size (260x260), fixed-position (centre-anchored, `anchoredPosition (645, 328)` in the
1920x1080 reference canvas — nudged right from an initial `(565, 328)` per a device screenshot
showing it sitting left of the moon's actual centre) icon parented directly to the screen root, no
longer backdrop-relative at all. `PowerPlayShowcase` moved to the exact top-left spot Logo used to
occupy (`AnchorTopLeft`, same `LogoImageSize` (255) box, inset widened to `(175, -50)` from Logo's
old `(100, -50)` per a device screenshot showing it sitting at/past the screen's rounded corner,
outside the yellow safe-area guide) — both now use `preserveAspect = true` since neither needs to
track the backdrop's own scaling anymore.

### Settings / Leaderboards / Level Complete redesign (2026-08-20, `SettingsPanel.cs`, `LeaderboardsScreen.cs`, `LevelCompleteController.cs`)

A later pass in the same 2026-08-20 redesign wave as Shop/Cosmetics above, covering three more
screens plus a set of **cross-screen layout standards** now shared by the whole wave (Main Menu,
Level Select, Settings, Shop, Cosmetics hub/purchase, Level Complete, Leaderboards, Character
Story):
- **Every square icon-style button in this screen family is the same size** —
  `Phase5ProjectBuilder.StandardIconButtonSize` (160, matching Main Menu's Play/Settings and every
  `CreateRoundBackButton`). `CreateIconButton` is the shared no-label/preserveAspect/explicit-
  sizeDelta helper every one of these buttons goes through.
- **Every text/wood-sign header is the same size/position** —
  `Phase5ProjectBuilder.CreateHeaderSign` (**550x310, `(0,-55)` top-center offset** — re-tuned
  2026-08-20 evening against a pixel-measured benchmark mockup; see "Settings backdrop/header
  gotchas" below for why and by how much). Used by Settings, Shop, Cosmetics hub, and the
  Leaderboards header. Hat/Trail purchase screens keep their small icon-only breadcrumb instead
  of a text sign, so they're not part of this standard.
- **Every screen using the poster backdrop shows it pre-faded** — `Phase5ProjectBuilder.
  ApplyDimmedLandingBackground` defaults to `Landing_Opacity.png` (a version of `landing.png` with
  the dim baked directly into the pixels by hand, not a runtime alpha blend) at full alpha. Applies
  to Settings, Shop, Cosmetics hub, Hat/Trail purchase, and Leaderboards. See "Settings backdrop/
  header gotchas" below — this replaced an earlier `landing.png`-at-50%-runtime-alpha approach that
  looked correct in code but silently failed to render dimmed at all.
- Screens with bespoke non-square button art predating this pass — Pause, Choose Character, Level
  Failed, Character Roster, Gameplay HUD — are deliberately **not** touched; forcing a wide banner
  button into a square box would squash it, the exact bug this pass fixed for DoubleCoins (below).

**Settings** was rebuilt from scratch to match a new mockup, discarding the entire old 2x3 toggle/
dropdown/Restore-Purchases grid — Music/SFX volume, Vibration, Left-Handed, Language, and IAP
Restore Purchases are **no longer wired to anything** (the underlying `SaveManager` state still
exists, just nothing calls it). The new layout: dimmed poster
backdrop (**no `LogoImage` on this screen** — removed per explicit request once the backdrop dim
made the poster's own baked-in "FARM FURY ARCADE" wordmark read clearly enough on its own; every
other screen in this family still has one), `SettingsSign.png` header, and originally a 4x2
`GridLayoutGroup` of plaque cells (row 1 Shop/Music/Leaderboards/Character Story, row 2 initially
blank). **This 4x2 grid no longer exists** — see "Settings/Shop/Legal navigation reorg (2026-08-27)"
further down for the single-row-of-4 layout that replaced it, and where Shop/Restore Purchases/
Remove Ads/Policies each ended up. The round close button (`Btn_back.png`, matching the Shop/
Cosmetics suite's icon rather than the old distinct "go home" `Btn_home.png`) still just closes the
overlay rather than forcing navigation anywhere.

**Character Story was rebuilt (2026-08-21)** to match the rest of this redesign family, per a
screenshot review — `Phase5ProjectBuilder.BuildCharacterStoryPlaceholder` no longer shows
`World1_Cornfield.png`; it now uses the standard dimmed `Landing_Opacity.png` backdrop
(`ApplyDimmedLandingBackground`), and its top-left `LogoImage` was removed outright (this is the
one screen in the family without one — every other screen still has one). `Btn_back` stays at its
existing bottom-right position. A new left-hand vertical scroll column (`CharacterStoryScreen.cs`,
`Scripts/UI`) lists all 8 characters using the exact same `CharacterSelectCard` prefab/size
(340x360) `ChooseCharacterScreen` uses, populated at runtime in the same Cluck-first hierarchy
order `DataManager.GetAllCharacterData()` already returns — every card renders
unlocked/non-active/non-interactive for now (this is a browsing list, not the swap gate
`ChooseCharacterScreen` enforces), since no per-character story content exists yet. Because the
card column needs `BuildCharacterSelectCardPrefab`'s output, that prefab is now built earlier in
`BuildAll` (was built later, just before `BuildChooseCharacterScreen`) and passed into
`BuildCharacterStoryPlaceholder` too, rather than being duplicated. "Character Stories Coming Soon"
stays centred where it was — the new column sits clear of it on the left, leaving room for real
story content to replace that placeholder text later.

**Character Story got its real content (2026-08-21 follow-up)** — GDD Section 3's narrative setup
plus a short per-character blurb, sourced from a review of the GDD's own narrative/character
sections but written to match each ability's *actual current* implementation rather than the GDD's
original (now-diverged) spec. "Character Stories Coming Soon" is gone; `CharacterStoryScreen.cs`
now holds all the copy directly (`IntroStory` constant + a `Dictionary<CharacterType, string>
CharacterStories`) and builds the layout at runtime:
- A **framed, centre-aligned intro box** near the top (`Phase5ProjectBuilder.
  BuildCharacterStoryPlaceholder`'s new `IntroBorder`/`IntroBackground`/`IntroText` — no dedicated
  wood-sign art exists for a box this shape, so the "border" is a plain two-layer `PlaceholderSprite.
  Get(color)` composition, gold outer/dark-semi-transparent inner, same placeholder-until-real-art
  convention used everywhere else in this project) wired to `CharacterStoryScreen.introText`.
- The left-hand card column widened from a bare 420px card-only strip to **1650px-wide rows**
  (`CharacterStoryScreen.BuildRow`, entirely runtime-built — no dedicated row prefab) pairing each
  character's existing `CharacterSelectCard` with a word-wrapped story/ability blurb beside it. Each
  row explicitly sets its own `RectTransform.sizeDelta` (same "cardContainer's outer
  `VerticalLayoutGroup` has `childControlHeight/Width = false` and silently ignores `LayoutElement`
  hints" gotcha documented elsewhere for Level Select's tile grid) and uses its own
  `HorizontalLayoutGroup` with `childControlWidth/Height = false` so it only positions the card and
  text side by side without resizing either (the card already carries its own explicit 340x360
  `sizeDelta`).
- `CharacterScrollView`'s own top/bottom margins were widened accordingly (360px top clearance below
  the intro box, 140px bottom clearance above the back button; was a simple symmetric 80px margin
  around the old narrower 420px strip).

**Character Story went through a full readability/layout pass (2026-08-23), across several rounds
of feedback:**
- **Story text turned black** (was white, unreadable against each row's own light background — the
  header/intro text stays white/cream since it sits on the dark dimmed backdrop, not a row
  background).
- **Text now stays inside its container on both the intro box and every row** — both use TMP
  shrink-to-fit auto-sizing with `TextOverflowModes.Truncate` instead of a fixed size that let long
  copy overflow past its box.
- **Each character row got a visible gold-bordered frame** (`RowBorderColor`/`RowBackgroundColor`,
  same two-layer `PlaceholderSprite` composition the intro box already used) — previously the
  card+text pair floated directly on the dimmed backdrop with no border at all.
- **32px left padding added to every row**, via `cardContainer`'s `VerticalLayoutGroup` switched to
  `childAlignment = UpperLeft` + `padding.left = 32` at runtime (scoped to this screen's own
  container instance, not `CreateVerticalScrollView`'s shared default, so Character Roster's
  identical helper call elsewhere is unaffected).
- **Header/intro text enlarged and its container now grows to fit it**, rather than shrinking the
  text to fit a fixed box. First attempt used a flat 16pt — this actually *decreased* from what
  auto-sizing had typically been rendering (up to its 26pt ceiling), which is why it visibly failed
  to read as "enlarged"; corrected to a flat **34pt** (`IntroFontSize`), genuinely above the old
  ceiling. `CharacterStoryScreen.ResizeIntroContainerToFitText` measures the real wrapped height via
  `TMP.GetPreferredValues` and grows `IntroBackground`/`IntroBorder` to match at runtime.
- **The whole screen is now one continuous scrollable list, not a fixed intro area above a
  separately-sized scroll region.** The intro box used to sit at a fixed screen position above
  `CharacterScrollView`, which itself had a fixed top margin computed to clear whatever height the
  (dynamically-growing) intro box happened to need — meaning a long intro shrank the effective space
  left for character cards. Per feedback ("the enlarged header container is minimising the space to
  see the character cards"), `IntroBorder`/`IntroBackground`/`IntroText` are now built as the FIRST
  child inside `cardContainer` itself (same `VerticalLayoutGroup` the character rows live in),
  sized to the same `RowWidth` (now `public const`, referenced directly from
  `Phase5ProjectBuilder`) so it lines up with every row beneath it. `CharacterScrollView` itself now
  just spans nearly the full screen (40px top / 140px bottom margin) unconditionally. Since Unity's
  layout group always positions siblings from their actual `RectTransform.sizeDelta` (only whether
  it OVERWRITES that size is gated by `childControlHeight` — reading it for stacking isn't), growing
  `IntroBorder` at runtime automatically pushes every row below it down the list with zero manual
  margin math needed — the list just gets longer and scrolls further, instead of shrinking the
  cards' own space.

**Character Story rebuilt from one continuous scrollable list into tabs (2026-09-09), per direct
feedback that it had grown into "a very long scrolling list," then grown from 3 tabs to 5 across two
later sessions.** The original rework (2026-09-09) split the screen into 3 independent `ScrollRect`s
(Story/How to Play/Characters) after a "How to Play" section (coins, scoring/stars, power crops &
robot chains, abilities/combos — `CharacterStoryScreen.GameplayTopics`) made the single-list version
noticeably longer on top of the narrative intro and all 8 character rows. A **Cosmetics tab** was
added 2026-09-11 (same day How to Play's rows were made more illustrated/kid-friendly) — one row per
purchasable hat/trail (`BuildCosmeticRow`), reusing the exact price-baked icon art
(`sombrero_price.png` etc.) `CosmeticsHubScreen`'s own purchase buttons show, with a short playful
blurb per item (`CharacterStoryScreen.CosmeticBlurbs`) instead of the Shop's bare price tag — purely
informational, tapping a row does nothing, no purchase flow here. A **Combos tab** was added later
the same day, per a follow-up request to "break down the combos": How to Play's old single
"Abilities & Combos" teaser row (dropped from `GameplayTopics`, now only 3 entries) only gestured at
the system's existence, so this tab actually lists all 8 `ComboSystem` combos, each with its own
real `Combo_*.png` banner art and a "Trigger:"/"Effect:" blurb spelling out exactly how to earn it
and what it does (`CharacterStoryScreen.ComboEntries`, `BuildComboRow`). Its icon-left/text-right
row shape (300x180 art column, 220-tall row, matching `BuildInfoRow`/`BuildCosmeticRow`'s own
silhouette) went through one round-trip: an initial pass made the art span the row's FULL width at a
per-combo-computed height (to avoid stretching non-square `Combo_*.png` art into one fixed box), but
that read as oversized against every other tab — walked back per direct feedback to the original
fixed 220-tall row with the art enlarged only within its own left column (300 wide, up from the
original 130/190 square), "very much like the character cards."

`CharacterStoryScreen` now has 6 independent `ScrollRect`s (Story/How to Play/Combos/Characters/
Cosmetics/Robots — in that tab-bar order, index 0-5), each built by its own `BuildTabScrollView`
local function in `Phase5ProjectBuilder.BuildCharacterStoryPlaceholder`, sharing the same footprint
and toggled via `SetActive` by `CharacterStoryScreen.SelectTab`. A `TabBar` (`CreateHorizontalGroup`,
one `CreateButton` per tab — its `HorizontalLayoutGroup` auto-divides the fixed-width bar across
however many buttons it holds, so adding a 6th tab needed no width retuning) sits above them;
tab buttons tint gold (active) / brown (inactive) — same on/off tint-only convention as `LockedTint`
elsewhere, no dedicated tab art yet. Defaults to the Story tab on every `OnEnable`. `BuildRow`/
`BuildInfoRow`/`BuildComboRow`/`BuildCosmeticRow`/`BuildRobotRow` each take an explicit parent
`Transform` instead of targeting one shared list. Running **Phase 5 > Build All** is required to
pick up any tab-count/layout change here (a genuine layout/hierarchy change, not just script logic)
— re-run **Wire Uploaded Art** afterward if you use it.

**Robots tab added (2026-09-18)**, per direct feedback ("add the robots into the character page as
a separate pill — duplicate the character pill and make it specifically explaining the different
robots"). `BuildRobotRow` is a literal duplicate of the Characters tab's `BuildRow` layout
(icon-left/story-right, same bordered-card composition) for `RobotData` instead of `CharacterData`
— robots have no `CharacterSelectCard`-equivalent prefab (that card bakes a name/frame into its own
art), so this uses a plain square `Image` showing `RobotData.portraitSprite` (the same front-facing
art `RobotVisual` shows in-maze) plus an explicit title line, falling back to a placeholder circle
for Heavy (whose art was deleted from the project — see "Art status" below). Blurbs
(`CharacterStoryScreen.RobotStories`, keyed by `RobotType`) are written from each robot's real AI
behaviour (see "Per-robot targeting" under Robot AI below) in the same kid-facing tone
`CharacterStories` uses, not the internal Blinky/Pinky/Inky/Clyde naming. `DataManager` gained
`GetAllRobotData()` (ordered by `RobotType`'s declaration order, same convention as
`GetAllCharacterData()`) to back it.

**Several other Settings-family screens got sizing/position fixes (2026-08-21), all per direct
screenshot review, no new mockup:**
- **Main Menu's `PlayButton`** had a 20px asymmetric inset vs. `SettingsButton` on the opposite
  corner (130 vs. 150 from its respective edge) — read as sitting closer to the yellow safe-area
  guide than Settings. Matched to 150 on both.
- **Hat/Trail purchase screens** (`BuildCosmeticPurchaseScreen`, shared by both): breadcrumb icon's
  top padding increased 30→62 (it was overlapping the dimmed poster's baked-in wordmark); item
  icons doubled 160→320 with spacing scaled 50→100 to match; the row itself nudged to keep a
  tightened gap to the breadcrumb above it; the price plaque enlarged ~1.4x (360x190→500x266, same
  aspect) to read against the now much bigger icons.
- **Shop screen** (`BuildShopOverlay`, historical — 2026-08-20): coin-pack plaque boxes enlarged
  160→200, `Btn_Cosmetics` doubled 160→320, `StatusText` repositioned to clear it. **All since
  superseded** — `BuildShopOverlay` no longer shows coin packs or a Cosmetics banner button at all;
  see "Settings/Shop/Legal navigation reorg (2026-08-27)" above for its current 4-icon-hub shape and
  where the coin packs (now `CoinPurchaseScreen`, 240px icons) and Cosmetics entry point moved to.
- **Leaderboards' back button** moved bottom-left→bottom-right (`CreateRoundBackButton(...,
  bottomRight: true)`) — it was the one screen left still sitting on the left in this redesign
  wave; every other screen (Settings, Shop, Cosmetics hub, Hat/Trail purchase) already used
  bottom-right.

**Settings backdrop/header gotchas (2026-08-20 evening follow-up pass).** After the redesign above
shipped, the backdrop dim reported as simply not visible — chased across several rounds, with two
real, previously-undiscovered bugs found and fixed:

1. **`PlaceholderSprite.Get()` sprites don't reliably survive a scene save/reload.**
   `ApplyDimmedLandingBackground` originally set the dimmed poster directly on the panel's own root
   `Image` (overwriting `CreatePanel`'s opaque backing) — fixed earlier the same day to instead
   layer the poster as a separate `PosterBackdrop` child on top of the root's existing opaque
   backing. That fix was logically correct but still didn't render dimmed, because the root's own
   backing turned out to be broken too: `CreatePanel(..., Color.black)` sets the root `Image.sprite`
   to `PlaceholderSprite.Get(Color.black)` — a `Sprite.Create()` built from a plain
   `new Texture2D(...)` that's never saved as a real `AssetDatabase` asset (no `.meta`, no GUID).
   That kind of purely-in-memory `Sprite` reference does not reliably re-serialize across a scene
   save/reload the way an embedded prefab sub-asset does — confirmed via a new Edit-mode diagnostic
   (`Farm Fury Arcade > Debug > Diagnose Dimmed Backdrops`, `SceneCleanupBuilder.
   DiagnoseDimmedBackdrops`, same reflection-free-log convention as `Diagnose Level Select Scroll
   Range`) showing the root `Image` had `sprite=null`, `color=white` on every one of these 6
   screens in the actually-saved scene, despite the live batch-mode session that built them showing
   the correct assignment. A null sprite + white color renders as an opaque WHITE rect via `Image`'s
   own null-sprite fallback, not opaque black — so the "dimmed" poster on top of it was blending
   toward white the whole time, never toward black. **Fix:** `ApplyDimmedLandingBackground` now
   forces the root `Image` to `sprite=null` / `color=Color.black` explicitly, rather than trusting
   `CreatePanel`'s placeholder assignment to still be intact. A null-sprite `Image` already renders
   a solid filled rect from its own `color` — no asset reference to lose on serialization. **If a
   future screen's `CreatePanel`-based solid-color backing ever silently reads as white/default
   instead of the requested color, check this exact pattern first** — same class of "looks right in
   the building session, breaks on reload" bug as the Phase 4 prefab-field gotcha and the button
   listener gotcha already documented under Editor tooling.
2. **Even with that fixed, a 50%-alpha runtime blend of `landing.png` still wasn't giving a
   convincing dim** (subjectively too subtle against the actual poster art's brightness). Rather
   than keep tuning the runtime alpha value, `Landing_Opacity.png` — a copy of `landing.png` with
   the fade baked into the pixels by hand — was added and made `ApplyDimmedLandingBackground`'s
   default poster (`opacity` param now defaults to `1f`, i.e. no runtime blend at all). The method
   still takes `posterFileName`/`opacity` params in case a screen ever needs to override this.

**Settings header/grid sizing (same follow-up pass), all measured directly off benchmark mockups
via gridline-overlay pixel analysis, not eyeballed:**
- **Header sign** grew from the redesign's original 860x320 box to 692x390 (matching the sign art's
  own aspect ratio, ~1.776, so `preserveAspect` stopped wasting box space) — then that turned out
  too large, its bottom edge landing 60px past the icon grid's own top edge (both computed directly
  from the layout code: header bottom = `55 + height`; grid top = `540 - (gridCenterY) - gridHeight/2`
  in the 1920x1080 reference canvas). Settled at **550x310** (`StandardHeaderSignSize`), which gives
  a verified clearance to the grid rather than an eyeballed one.
- **Icon grid spacing** (`cellSpacing` in `BuildSettingsPanel`) went from 50 to **77** — measured
  off the benchmark's own icon-to-icon gap (~4% of screen width, vs. 50's ~2.6% in the 1920-wide
  canvas).
- **Icon grid vertical position** — was bunched immediately under the header with a large dead zone
  below it down to the screen edge; recentered to the midpoint of the space between the header's
  bottom edge and the screen's own bottom edge (`gridRect.anchoredPosition = (0, -183)`), verified
  clear of the round back button's corner position by X-coordinate alone (grid's own width maxes
  out well short of the button's horizontal position, regardless of any Y-range overlap).
- **`Icon_bare.png`** (the row-2 blank-plaque art) was cropped to fill its own canvas edge-to-edge,
  matching every row-1 icon (`Shop.png`, `Btn_LeaderBoard.png`, etc., all ~99.6% fill) — the
  original art only filled ~63%×70% of its 500x500 canvas, so even at an identical
  `StandardIconButtonSize` cell, row 2's plaques rendered visibly smaller than row 1's. This was a
  pure art-content issue, not a layout bug — the grid code already sized every cell identically.

**Daily Challenge button** used to sit top-right of Level Select (unwired shortly before this pass,
per explicit instruction — sign art and `onClick` navigation both stripped, leaving a dead
placeholder shell) but no longer exists at all as of the 2026-08-21 redesign — Daily Challenge moved
INTO the world carousel itself as its first shield instead. See the Level Select section's own
"Badge size and header clearance" bullet and the "Daily Challenge" bullet further down for the
current design; if you're reading older commit history or screenshots showing a top-right Daily
Challenge button, they predate this move.

**Shop icon relocation history** (worth knowing if you're chasing down a stale reference): Main
Menu top-right → (a "Level Select world-select page top-left" move was documented here at one
point but never actually landed in code — `LevelSelectController` has no Shop field/button) →
Settings' 4x2 grid, row 1 → **removed from Settings entirely (2026-08-27)**, now reached only via
`MenuHubScreen`'s "Shop" sign — see "Settings/Shop/Legal navigation reorg (2026-08-27)" below for
the current shape. If you find old code/docs mentioning any earlier position, they predate this
settling point.

**Leaderboards** was rebuilt to match the same visual language as the rest of this wave — dimmed
`landing.png` backdrop, `Leaderboard.png` reused as the big header sign (previously only a small
corner-button sign), stats text recentred below it, and a round back button (was a plain dark
screen with a small rectangular `Btn_back` before). Still a real `SceneTransitionManager`
`screenRoots` entry (not an overlay like Shop/Cosmetics), so its back button still does a proper
`ShowOnly(mainMenuScreen)` rather than a plain `SetActive(false)`.

**Level Complete**: Home and Settings buttons were removed entirely (per a screenshot review) —
Play is now the only real navigation off this screen. `DoubleCoinsButton` (the "2x Coins, watch an
ad" rewarded placement) took over the vacated bottom-right corner, mirroring Play's own bottom-left
inset/size. Its squashed appearance was a real bug, not just a sizing preference: `DoubleCoins.png`
is actually square (501x500), but the button box was a wide 240x90 text-label shape — the same
Sliced-ignores-`preserveAspect` box-aspect-must-match-the-art bug this project has hit several times
before (Coin Balance Chip, Revive Prompt panel, Level Complete panel). Fixed by using a square
`StandardIconButtonSize` box and dropping the auto-created text label entirely (icon only now) —
`LevelCompleteController` no longer references a `doubleCoinsLabel` field at all, and "claimed"
feedback is just `button.interactable = false`, same convention every other icon-only button
without a dedicated "used" art variant uses.

### Settings/Shop/Legal navigation reorg (2026-08-27, `MenuHubScreen.cs`, `SettingsPanel.cs`, `ShopController.cs`, `CoinPurchaseScreen.cs`, `LegalScreen.cs`)

A full mockup-driven rework of Main Menu's Settings entry point, splitting what used to be one
4x2-grid `SettingsPanel` into a small hub plus two focused single-row screens, and moving IAP
purchase surfaces to line up with where players would actually expect them. Supersedes the
"Settings" paragraph earlier in this section (the 4x2 grid it describes no longer exists) and the
"Shop icon relocation history" bullet above.

**`MenuHubScreen`** (new) — Main Menu's `SettingsButton` (gear icon) no longer opens `SettingsPanel`
directly; it now opens this overlay first. Dimmed `Landing_Opacity.png` backdrop (matching every
other overlay in this family — an earlier full-brightness version was tried first, then dimmed
after a device screenshot review) with three stacked wood-sign buttons reusing the exact header art
each destination screen already shows: `SettingsSign.png` ("SETTINGS"), `ShopBanner.png` ("Shop"),
and — moved here from Level Select (2026-09-14, see "Merchandise" above) — `MerchBanner.png`
("Visit Our Store"), directly under Shop. All three share one uniform box size per direct feedback
("make the banners all the same size"); the stack was shifted up and re-spaced (`signHeight`
230→190) to fit the third sign clear of this screen's own close button. Each sign is an independent
tap target with its own listener (`settingsScreen.Show()` / `shopScreen.Show()` /
`MerchBannerController`'s own `Application.OpenURL` hand-off) — neither routes through the back
button. A round `Btn_back.png` closes the overlay, revealing Main Menu (the landing page)
underneath, since this is a plain `SetActive` overlay layered on top of it, not a
`SceneTransitionManager` screen swap. This is also Shop's only entry point now — Main Menu had no
separate Shop button before this (see the corrected "Shop icon relocation history" bullet above),
so this closes that gap.

**A "Home" button (`Btn_home.png`) sits next to the round back button on 8 of these Settings/Shop-
family overlays** (2026-09-14, per direct feedback that some pages — e.g. Shop → Cosmetics → Hats,
4 levels deep — took several nested Back-taps to escape before starting a level): `SettingsPanel`,
`LegalScreen`, `ShopController`, `CoinPurchaseScreen`, `CosmeticsChooserScreen`,
`CosmeticsHatsScreen`, `CosmeticsTrailsScreen`, and the World Purchase screen. New `GoHomeButton`
component (`Scripts/UI/GoHomeButton.cs`) — one instance per screen, all sharing the exact same
fixed `overlaysToClose` list (every overlay in this family plus Pause) — calls
`SceneTransitionManager.ShowOnly(mainMenuScreen)` then closes every overlay in that list (via
`PauseMenuController.CloseForNavigation()` specifically for Pause, plain `SetActive(false)` for the
rest); closing an overlay that was never open is a harmless no-op, so the same fixed list works
regardless of which screen the button actually lives on or how the player got there.
**`MenuHubScreen` deliberately does NOT get one** — it's only ever opened directly from Main Menu,
so its own Back button already goes straight there in one tap; a Home button there would just
duplicate Back. `Phase5ProjectBuilder.AddHomeButtonNextToBack` (built next to `CreateRoundBackButton`)
finds each screen's existing `BackButton` child by name and positions Home immediately to its left
with a fixed 20px gap, same size, same row.

**`SettingsPanel`** was cut down from the 4x2 grid to a single row of 4 icons: Music mute
(`Btn_music-remove.png`), Leaderboards (`Btn_LeaderBoard.png`), Character Story
(`Btn_CharacterStory.png`), and Policies (`Policies.png`, new — opens `LegalScreen`, below). Shop,
New Worlds, and Remove Ads all moved off this screen onto the new Shop hub; Restore Purchases moved
to `CoinPurchaseScreen`. Icons enlarged 1.5x (`StandardIconButtonSize` 160 → a local 240px `iconSize`
used only by this row, not the shared constant — that constant still backs many unrelated screens
at 160 and shouldn't change) per direct feedback that the original size read as too small. Reached
from `MenuHubScreen`'s "SETTINGS" sign, or still directly from Pause's own Settings button
(`PauseMenuController.settingsPanel` — unchanged, Pause never routes through the hub).

**Real bug found and fixed (2026-09-09): the Leaderboards icon appeared to do nothing.** Every other
overlay-to-screenRoot exit in this codebase (`PauseMenuController.Skip`/`QuitToWorldSelect`) hides
itself first before calling `SceneTransitionManager.ShowOnly`, since `ShowOnly` only deactivates
registered `screenRoots` — it has no idea Settings (or whatever opened Settings) is an overlay
sitting on top and needs closing too. `SettingsPanel`'s Leaderboards button skipped that step: the
navigation itself worked (`LeaderboardsScreen` genuinely activated underneath), but Settings' own
opaque backdrop — and, if Settings was opened from Pause, Pause's opaque backdrop too — stayed
active on top, visually blocking it entirely. Fixed by having `SettingsPanel.Show(GameObject
opener = null)` track whoever opened it (`MenuHubScreen`/`PauseMenuController` now pass
`gameObject`; `LevelFailedController` doesn't need to, since `LevelFailedScreen` **is** a
screenRoot and `ShowOnly` already handles it) and closing both itself and that opener before
navigating. Closing Pause specifically also needed a real state reset, not just `SetActive(false)`
— leaving Pause via this path with no explicit reset would have stranded the game in
`GameState.Paused`/`Time.timeScale = 0` forever, since only Pause's own Skip/Quit buttons cleared
that. `PauseMenuController.CloseForNavigation()` (hide + `GameManager.QuitToLevelSelect()`) is the
new public entry point `SettingsPanel` calls instead of a bare `SetActive(false)` when the opener
is specifically a `PauseMenuController`.

**`ShopController`** was repurposed from "the actual coin-pack purchase screen" into a navigation
hub — `ShopBanner.png` header, a single row of 4 icons matching the same enlarged `iconSize` as
Settings: Cash (`Shop.png`, opens `CoinPurchaseScreen`), Worlds (`WorldMaze.png`, opens the World
Purchase screen), Ads (`Ads.png`, new — a **direct** Remove Ads purchase, no sub-screen; ported the
owned/dim `RefreshRemoveAdsButtonState` logic that used to live on `SettingsPanel`), and Cosmetics
(`Cosmetics_Icon.png`, new — opens `CosmeticsHubScreen`, replacing the old large `Btn_Cosmetics.png`
banner button). The 4 coin-pack icons and that Cosmetics banner button that used to live directly
on this screen are gone — see `CoinPurchaseScreen` below for where the coin packs went.

**Real gap found and fixed (2026-09-18): a failed Remove Ads purchase gave zero feedback** —
`ShopController.HandleRemoveAdsPurchaseFailed` used to do nothing at all on `IAPManager.
OnPurchaseFailed` (no log, no UI change), which reads to a player exactly like "I tapped it and
nothing happened." Investigated end-to-end (`ShopController` → `ParentalGateController` →
`IAPManager.PurchaseProduct` → grant → `SaveManager.AdsRemoved`) — no code bug found anywhere in
the chain, wiring/gating/grant logic are all correct. Added `Debug.LogWarning` calls instead: one
when `HandleRemoveAdsTapped` fires before `IAPManager.IsInitialized` (store hasn't finished
connecting yet — usually means the platform's IAP agreement/banking isn't active, see the note
below), and one logging the actual failure `reason` string in `HandleRemoveAdsPurchaseFailed`. Still
no status text on this icon row (see `CoinPurchaseScreen` for purchase feedback text) — the icon
just stays tappable again — but a failure is now at least diagnosable from the Console. If Remove
Ads still can't be purchased with a clean Console, the most likely cause is store-side: App Store
Connect's Paid Applications Agreement / Tax & Banking not fully active (or the Play Console
equivalent), which silently blocks all IAP fetch/purchase with no in-app error surfaced.

**`CoinPurchaseScreen`** (new) — the actual coin-pack IAP surface, extracted wholesale from the old
`ShopController`: `ShopBanner.png` header, the 4 coin-pack plaques (100/500/5000/15000, unchanged),
and a small "Restore Purchases" text button + status text (moved here from Settings — Apple
requires a restore entry point somewhere for non-consumables, and this is the actual store surface,
the natural place for it). Coin icon size also bumped to the same 240px `iconSize` other rows in
this family use (was `StandardIconButtonSize * 1.25` = 200). Reached by tapping the Cash icon on
the Shop hub.

**Icon spacing/sizing corrected 2026-08-28 for a new coin-pack art drop.** Two separate fixes: (1)
the coin-pack row's spacing (`coinRowSpacing`) was still `50`, not the `77` every other icon row in
this family (`BuildSettingsPanel`/`BuildShopOverlay`) uses — bumped to match. (2) the new
`100/500/5000/15000.png` art (500×669px, aspect ~0.747) is a portrait price-plaque shape, not the
near-square icons the 240×240 cell was originally sized for — `CreateIconButton`'s `preserveAspect`
already stopped it from squashing, but a square cell still left uneven-looking dead space around
each plaque. The cell is now sized to the art's own real aspect (240 tall × ~179 wide,
`coinPlaqueAspect = 500f/669f`) instead of a forced square, so the coded spacing and the actual
visual gaps both line up with the rest of the family — same "box aspect must match the art"
convention documented throughout this file (see the `LogoImage`/Coin Balance Chip entries above).

**`LegalScreen`** (new) — Settings' Policies icon opens this: a Privacy Policy button that opens the
policy page via `Application.OpenURL` (this project has no in-app web view), and a Terms of Use
button that does the same. **Both point at studio-owned pages as of 2026-09-20**:
`https://www.farmfurygames.com/privacy/` and `https://www.farmfurygames.com/terms/`, replacing the
private claude.ai artifact links (an iOS-audit P0). Both pages still carry "Draft — pending legal
review". See "Website & legal pages (farmfurygames.com)" for how they are hosted and what is still
unverified. The same Privacy Policy URL must be entered in App Store Connect and Play Console.

**Real art landed for this screen (2026-09-09).** Header swapped from a plain "Legal" TMP text
title to the real `Legal.png` wood-sign banner via `CreateHeaderSign` — its 666×375 aspect (~1.776)
happened to almost exactly match `StandardHeaderSignSize`'s own 550×310 (~1.774), so no custom
sizing was needed. Both buttons now sit on real `Btn_plaque.png` art (`Image.Type.Sliced` + a
border, same technique `CoinPurchaseScreen`'s Restore Purchases button already uses on this exact
source file, so the plaque's rounded end caps stay undistorted regardless of the button's actual
width) instead of a flat placeholder-colour rectangle — `StyleLegalPlaqueButton` also fixes the
button's real height explicitly (`buttonGroup`'s `CreateVerticalGroup` has `childControlHeight =
false`, so `CreateButton`'s own `LayoutElement.preferredHeight` argument is otherwise silently
ignored, same gotcha documented throughout this file) and locks each label to a single centred,
non-wrapping line so it can never overlap the plaque's own rounded edges.

**World Purchase screen** (`BuildWorldPurchaseScreen`) header swapped from the small `WorldMaze.png`
map badge to `WorldUnlocked.png` (the same "World Unlocked" sign the New World Unlock celebration
screen uses) to match a mockup, and shield order changed to Harvest Moon → Frozen Garden → Golden
Sunset (left to right; was Golden Sunset → Frozen Garden → Harvest Moon). The larger header sign
left no vertical room to spare against the old 380px shield size — the shield row and the `$3.99`
price plaque were found to literally touch (a shield's pointed-bottom art visibly overlapping the
price sign) via a device screenshot. Fixed by shrinking shields to 350px and recomputing every
vertical offset top-down from the header's own fixed bottom edge (a verified 50px gap header→
shields, 50px shields→price, 65px price→screen bottom) rather than eyeballing new numbers — see the
method's own doc comment for the exact math if these ever need retuning again. The status text
below the price sign was also silently overlapping it (same offset as the price sign itself) and
was moved to sit cleanly underneath.

**Level Select's header** swapped from `SelectLevelSign.png` ("SELECT LEVEL") to `WorldUnlocked.png`
("World Unlocked") per the same mockup pass, wired in `ArtWiringBuilder.WireLevelSelect`.

**Reworked into a STATE-DRIVEN swap (2026-08-31)**, after briefly going back to a single static
"SELECT LEVEL" sprite and then getting further feedback that neither single sprite was right for
both of this screen's states. `LevelSelectController` now owns the swap itself:
`titleImage`/`titleWorldSelectSprite`/`titleTileGridSprite` fields (wired directly in
`Phase5ProjectBuilder.BuildLevelSelect`, not `ArtWiringBuilder` — there's nothing static left for
that method to wire) — `ShowWorldSelect()` sets `WorldUnlocked.png` ("World Unlocked"),
`RevealWorld()` sets `SelectLevelSign.png` ("SELECT LEVEL") the moment a world's tile grid is
shown, same convention `backButtonImage`'s existing world-select/tile-grid sprite swap already
used. `ArtWiringBuilder.WireLevelSelect` no longer touches `TitleImage`'s sprite at all.

### Level Select (`Scripts/UI/LevelSelectController.cs`, `CardCarouselController.cs`, `LevelTileController.cs`, `LockedHintPanel.cs`, `Scripts/Utilities/UnlockProgression.cs`)

Reached from Main Menu's Play button. Two states on one screen (`LevelSelectScreen`):

- **World select** — a horizontally flickable carousel (`CardCarouselController`, see below) of a
  **Daily Challenge shield followed by** world badges, one per currently-unlocked world
  (`UnlockProgression.IsWorldUnlocked`: world 0/Corn Field always available, world N unlocks once
  the last level of world N-1 has `WorldGateStarRequirement`+ stars — **1**, i.e. just completed,
  dropped from 2 on 2026-09-09 (see `UnlockProgression.WorldGateStarRequirement`'s own comment) —
  the same threshold `UnlockProgression.IsLevelUnlocked` gates level access on, so a badge is never
  shown for a world whose levels are actually still locked). The Daily Challenge shield (`LevelSelectController.DailyChallengeSentinel`, a sentinel
  value stored in `_shownWorlds`/`_shieldObjects` at local index 0, never a real world index) is
  always coloured/tappable regardless of save progress and, unlike a world badge, doesn't reveal a
  tile grid when tapped — it calls `PlayDailyChallenge()` directly, loading today's already-
  determined level (see "Daily Challenge" below). Each real world badge is a single self-contained
  sprite (`CornfieldSign`/`VegetablePatchSign`/`OrchardSign`/`WheatfieldSign.png` — shield shape,
  rope ties, and the world's name all baked into one image) set via
  `LevelSelectController.worldSignSprites[world]` — no separate background+text-overlay
  composition; the Daily Challenge shield uses its own separate `dailyChallengeSignSprite` field
  (`DailyChallenge.png`) rather than a 5th `worldSignSprites` entry, since that array is indexed by
  real `UnlockProgression` world numbers elsewhere (`GetWorldSignSprite`/`SetWorldSignSprite`) and
  the shield isn't a real world. `LevelSelectController.LockedWorldTint` (multiply-tint on a locked
  badge) was lightened from `(0.35,0.35,0.35)` to `(0.65,0.65,0.65)` per feedback that the original
  read as almost black — locked worlds should still be clearly visible, just dimmed. Flicking cycles
  which badge is centred (full scale); tapping the already-centred badge shrinks-and-fades it in
  place while a small persistent `CurrentWorldIndicator` badge (same sprite, same convention) fades
  in top-left of the screen, then reveals that world's tile grid (`LevelSelectController.
  RevealWorld`). Tapping the indicator again returns to world select. **`LevelSelectScreen`
  deliberately has no top-left `LogoImage`** (unlike Settings/Pause/Choose Character/Level Complete)
  — one was added in an earlier pass without noticing it shares the exact same anchor/inset as
  `CurrentWorldIndicator` and clashes with it; removed again.

  **Badge size and header clearance (2026-08-21)**: `WorldShield.prefab`'s `sizeDelta` shrank twice
  more — 897x950 → 810x855 (documented below) → **580x615** — per a gameplay screenshot showing the
  centred badge's top edge still visibly overlapping the header sign above it even after
  repositioning the carousel down. `CardCarouselController.itemSpacing` was scaled proportionally
  alongside it (600 → 430, same ~0.72 ratio as the badge shrink) so the fan's relative overlap
  between adjacent badges stayed visually consistent rather than opening up a much wider relative
  gap. `TitleImage` (the header sign shared by both world-select and tile-grid states) was also
  shrunk/raised (860x320 anchored `(0,-40)` → 860x260 anchored `(0,-20)`) and `WorldShieldContainer`
  shifted down further (`sizeDelta` `(1600,-400)` → `(1600,-460)`, `anchoredPosition` `(0,-16)` →
  `(0,-70)`) as part of the same pass — all first-pass estimates (no visual Editor access when
  made), confirmed sufficient after a follow-up screenshot.
- **Tile grid** — a 4-column `GridLayoutGroup` (cell size `128x128`, shrunk from `150x150`,
  `padding.top = 16` for clear space below the header banner; one `LevelTileController` per level in
  that world, `UnlockProgression.LevelsPerWorld` = 25 per world) inside a vertical `ScrollRect`
  whose own top offset was later corrected from `200px` to `320px` (originally described against
  `TitleImage`'s pre-2026-08-21 320px height/`-40` offset; `TitleImage` has since shrunk to 260px
  height/`-20` offset per the badge-clearance pass above, so this scroll offset now leaves a bit
  more breathing room than the original ~60px estimate, not less). Auto-scrolled to centre the
  highest-unlocked level on open — **except**
  when arriving via `OpenLevelSelectForLevel` (Level Complete's Play button, see below), which
  instead snaps to the very top of the world's grid (`ScrollToTop`, no tween) rather than centring
  the newly-unlocked level. Centring the just-unlocked level on every return from Level Complete
  meant the scroll position moved further down every time a level was finished, which read as an
  unexpected/unpredictable downward jump; a normal world-badge tap still centres on the current
  level as before (`_scrollToTopOnNextReveal`, a one-shot flag consumed by `RevealWorld`, is what
  distinguishes the two call paths).

  **The grid used to be effectively unscrollable past its first ~1 row** ("shoots back", can't
  reach lower-numbered — i.e. more recently unlocked — levels): the grid's own container GameObject
  (`LevelSelectController.PopulateLevelGrid`'s `section`) used to rely on an explicit
  `LayoutElement` with a computed `preferredWidth`/`preferredHeight` (rows × cellSize + spacing +
  padding), on the assumption that the parent `Content`'s `VerticalLayoutGroup` — which has
  `childControlHeight/Width = false` (see `CreateVerticalScrollView`) — would "read this section's
  size directly" from that `LayoutElement` instead of forcing one. That assumption was wrong:
  Unity's `HorizontalOrVerticalLayoutGroup.GetChildSizes`, when `controlSize` (i.e.
  `childControlHeight`) is false, reads the child's raw `RectTransform.sizeDelta` directly and
  never calls `LayoutUtility.GetPreferredSize` at all — so the `LayoutElement` was silently
  ignored, and `section`'s `sizeDelta` stayed at Unity's GameObject-creation default (100×100)
  forever. `Content`'s `ContentSizeFitter` therefore only ever grew tall enough for a 100px-tall
  child regardless of how many rows of tiles were actually inside it — confirmed via an Edit-mode
  diagnostic (`SceneCleanupBuilder.DiagnoseLevelSelectScrollRange`, which calls `PopulateLevelGrid`
  directly via reflection and measures `Content` vs `Viewport` height with no Play mode needed —
  headless Play mode reliably hangs at Play-mode entry in this environment, before any game code
  runs, so this sidesteps that entirely). Fixed by setting `section.sizeDelta` directly instead of
  relying on a `LayoutElement` a `childControlHeight=false` parent will never actually read. Tile
  sprites are fully state-driven
  (`LevelTileController.spriteLocked/spriteUnlocked/sprite1Star/sprite2Stars/sprite3Stars`, wired
  from `LevelTile_Locked/unlocked-notplayed/1Star/2Stars/3Stars.png`) — no code changes needed
  when new levels are authored, a slot with no real `LevelData` just renders locked. Tapping a
  locked tile shows `LockedHintPanel` (a 2s auto-dismissing toast, `UnlockProgression.
  GetUnlockHint`); tapping an unlocked tile calls `GameManager.LoadLevel` +
  `SceneTransitionManager.ShowOnly(gameplayScreen)` directly, no Matchup-screen revival (see
  "Removed: Matchup screen") and no World Map step in between (see "Removed: World Map screen").

**`CardCarouselController`** (generic, also reused by `ChooseCharacterScreen` — see below) drives
any horizontal "front card enlarged" picker: a continuous float offset (in item-index units) maps
to each item's `anchoredPosition`/`localScale` every frame (centred item at full scale, items
further away shrunk). Items are arranged along a **true circular arc**, not a flat linear x-offset
with a separate y-dip bolted on (the original approach, which read as "linear" per feedback) —
`itemSpacing` is the arc-length distance between adjacent items, converted to an angle via
`itemSpacing / arcRadius`, then `x = arcRadius * sin(angle)`, `y = -arcRadius * (1 - cos(angle))`
gives both the horizontal spread and the downward dip from a single circle, so items curve away
and dip down together rather than sliding on a straight line. `arcRadius` defaults to `2800` (tuned
for Level Select's large `810x855` world badges, with `itemSpacing = 600` — tightened from an
original `730` [a ~32px non-overlapping gap] per feedback that badges still read as too far apart;
at 600 adjacent badges' edges overlap by roughly 97px, drawn correctly since `CardCarouselController`
already draws the nearest-to-centre item last/on top); `ChooseCharacterScreen`'s much smaller
cards override both (`itemSpacing = 220`, `arcRadius = 900`) so the curve reads clearly at that
scale instead of nearly flat. Dragging moves the offset directly; releasing snaps to
the nearest integer index. Tapping the already-centred item invokes the owning screen's selection
callback; tapping any other visible item just re-centres the carousel on it first, so a stray tap
mid-flick can't accidentally commit to the wrong item. The owning screen instantiates/destroys the
item GameObjects itself (`SetItems`/`ClearItems`) — the carousel only ever positions whatever
RectTransforms it's handed. **Gotcha:** the carousel's own `Update()` re-applies every item's scale
from its distance-to-centre every frame — a caller that also wants to scale/shrink an item via its
own coroutine (`LevelSelectController.RevealWorld`'s shrink-to-indicator, `ChooseCharacterScreen.
SelectRoutine`'s pop-scale) **must** set `carousel.enabled = false` first, or the carousel's
per-frame layout pass fights the coroutine for the same `RectTransform.localScale` and the
animation never visibly happens. Re-enabled at the top of the next `ShowWorldSelect`/`Refresh`
call, not inside the animation routine itself, since the screen closes/re-populates right after
either way.

**Daily Challenge** (`DailyChallengeManager`) — redesigned (2026-08-21) from a fixed-level overlay
into a real shield inserted as the FIRST item in Level Select's world carousel, ahead of Corn
Field (`LevelSelectController.DailyChallengeSentinel`, always coloured/tappable regardless of save
progress, unlike the 4 real world badges beside it — see the Level Select section below).
`ChallengeType` is still seeded from `DateTime.UtcNow.ToString("yyyy-MM-dd").GetHashCode()`, so
every player sees the same challenge *type* on a given day, but **today's actual level**
(`DailyChallengeManager.GetTodayLevelIndex()`) is now also date-seeded — via a second, separately-
seeded `System.Random` so changing `ChallengeType`'s enum never shifts which level gets picked —
picking a real level from whichever worlds are currently unlocked for *this* player
(`UnlockProgression.IsWorldUnlocked`, computed lazily on first call rather than in `Awake()`, since
`SaveManager`'s Awake-order relative to this singleton isn't guaranteed that early). Because it's a
real, already-authored `LevelData`, it automatically renders with that world's own art (walls,
crops, backdrop) with zero extra plumbing — no distinct "daily maze" content was ever built, matching
the GDD's original "content-authoring scope, not engineering scope" framing. Two players can land on
different levels the same day if their unlock progress differs; the pick is cached for the app
session once first requested (same "doesn't handle a date rollover mid-session" limitation
`TodayChallenge` already had).

Tapping the shield (`LevelSelectController.PlayDailyChallenge`) calls `GameManager.LoadLevel
(levelIndex, isDailyChallenge: true)` directly, skipping the tile-grid reveal a normal world badge
does. `GameManager.LoadLevel`'s new `isDailyChallenge` parameter (default `false` for every normal
navigation path) sets `DailyChallengeManager.IsPlayingDailyChallenge` on **every** call, so it can
never linger stale from an earlier challenge run into a later ordinary one, and applies (or clears)
`DailyChallengeManager.RobotDifficultySpeedMultiplier` (1.25x) via a new `RobotSpawner.
DifficultyMultiplier` field → `RobotBase.SetDifficultyMultiplier` — the "relatively difficult
factor" every robot the level spawns comes in already boosted with. `LevelFailedController.Restart`/
`PauseMenuController.RestartLevel` both re-pass the current `IsPlayingDailyChallenge` value on
retry, so failing/restarting mid-challenge-attempt stays a challenge attempt rather than silently
reverting to a normal (undifficultied, uncredited) replay.

`CheckCompletionOnLevelEnd` (called from `GameManager.EndLevel`) now gates on `IsPlayingDailyChallenge`
instead of a fixed level index — the old `DailyChallengeLevelIndex` constant is gone entirely, since
today's level is a real, normally-reachable level in its own right and index alone can no longer
tell a challenge run apart from an ordinary playthrough of the same level. `CharacterLocked`'s "only
certain characters allowed" is still checked after the fact
(`ComboSystem.DistinctCharactersUsedCount <= 1`), not enforced by blocking the swap UI during play;
a stricter version would need `CharacterManager.CanSwapTo` to know about the active challenge.

**Real bug found and fixed (2026-09-12): finishing a Daily Challenge landed the player in Corn
Field's tile grid (or occasionally another world's), not back at World Select.**
`LevelCompleteController.Play()` always computed `nextLevelIndex = CurrentLevel.levelNumber + 1`
and called `LevelSelectController.OpenLevelSelectForLevel(nextLevelIndex)` — correct for a normal
level completion (jump straight to the newly-unlocked level's world, see that method's own doc
comment), but a Daily Challenge level is picked from whichever unlocked world
`DailyChallengeManager.GetTodayLevelIndex()` happened to land on that day, not a step in that
world's own sequence — so "levelNumber + 1" had no real relationship to the challenge just played.
In practice this landed on Corn Field disproportionately often (world 0 is always unlocked, so the
daily pick gravitates there for players with less progress), reported as "concluding the daily
challenge goes directly into Cornfield." Fixed by checking
`DailyChallengeManager.IsPlayingDailyChallenge` first: a daily-challenge completion now skips the
`OpenLevelSelectForLevel` call entirely and just shows Level Select with no pending target queued,
landing on World Select — the only sensible "back" destination when the level just played isn't
part of any single world's own sequence, same as every other non-progression entry point already
does.

**Leaderboards are local-only** (`LeaderboardManager`, per spec — "cloud sync in Phase 6"),
reading/writing through `SaveManager`'s per-level best score/time (`GetLevelBestScore`/
`GetLevelBestTime`, both already max/min-tracked there) and a few overall rollups
(`GetTotalCombosTriggered`, `GetCharactersMasteredCount` — the latter approximated as "unlocked
count" since the GDD text available to this phase doesn't define "mastered" any more precisely).
`LeaderboardManager` itself is unchanged by the two passes below — only `LeaderboardsScreen`'s own
display of these numbers changed.

**Real bug found and fixed (2026-09-12): Total Lifetime Score never actually persisted anywhere.**
`LeaderboardManager.GetTotalLifetimeScore()` reads `ScoreManager.Instance.TotalLifetimeScore`, which
was a plain in-memory `{ get; private set; }` auto-property incremented every `AddPoints` call —
never written to `PlayerPrefs`, never loaded back on startup. It genuinely accumulated correctly
*within* one continuous app session (every maze played that session added to it), but reset to 0
the instant the app was closed and reopened, reading as "high score is not accumulating - it
doesn't seem to be wired to the game." Fixed with `SaveManager.GetTotalLifetimeScore()`/
`SetTotalLifetimeScore` (plain `PlayerPrefs.GetInt`/`SetInt`, same convention as `GetLevelBestScore`
— no checksum protection needed, this is a leaderboard/pride stat, not economy). `ScoreManager` now
loads the persisted value once in `Start()` (not `Awake` — `Start` is the one lifecycle method
Unity guarantees runs only after every object's `Awake` has completed, so `SaveManager.Instance` is
guaranteed non-null regardless of which `GameManagers` child happens to `Awake` first, same class of
ordering fix `ComboHypeScreen`'s own `OnEnable`→`Start` move used) and re-persists it on every
`AddPoints` call — `PlayerPrefs.SetInt` alone is cheap (no forced disk flush, unlike
`PlayerPrefs.Save()`), so writing on every point gained is not a performance concern, and it means
the total survives even a run abandoned via Pause > Quit, which never calls `GameManager.EndLevel`
at all. `SaveManager.ResetAllProgressKeys` (the "Reset Progress" debug tool) now clears this key too.

**Leaderboards screen stripped to icon-only, no text at all (2026-09-09)** — per direct feedback
("remove all other text except the artwork we introduced"). Real `HighScore.png`/`Combo.png`
word-art (which had replaced the "Total Lifetime Score:"/"Total Combos Triggered:" text prefixes
earlier the same day) now stand alone with no adjacent value number, and the "Highest Level
Reached"/"Characters Mastered" text lines are gone entirely — `Phase5ProjectBuilder.BuildLeaderboards`
just centres the two banners (`BuildStatIcon`, sized from each sprite's own real pixel aspect at a
fixed height — 583×148 and 339×113 are different aspect ratios) under the header. `LeaderboardsScreen.cs`
itself lost `statsText`/the 4 value-text fields entirely; the underlying stats are still fully live
via `LeaderboardManager` if a future pass wants numbers back.

**Leaderboards' back button now returns to Settings, not the landing page (2026-09-09).** This
screen is only ever reached via `SettingsPanel.leaderboardsButton`, which — since
`LeaderboardsScreen` is a real `SceneTransitionManager` screenRoot, not an overlay — has to swap
the active screenRoot away to get here, closing Settings (and whatever opened Settings) in the
process. Back used to just call `ShowOnly(mainMenuScreen)`, dropping the player on a bare landing
page with Settings closed. Fixed: `LeaderboardsScreen.HandleBack` now calls
`ShowOnly(mainMenuScreen)` **and then** `settingsPanel.Show()` — same "screenRoot swap plus overlay
reopen" shape `SettingsPanel.leaderboardsButton`'s own handler uses in the other direction. Wired
via a new `settingsPanel` field, set in `WireCrossReferences`. (Legal's own close button needed no
equivalent fix — it's an overlay shown ON TOP of Settings, which stays active underneath the whole
time Legal is open, so a plain `SetActive(false)` already reveals Settings correctly.)

### Leaderboards rebuilt into a per-world collage (2026-09-12, `Scripts/UI/LeaderboardsScreen.cs`, `Scripts/UI/WorldLeaderboardDetailScreen.cs`)

The icon-only, single-lifetime-score screen above was a placeholder from the start (its own doc
comment already said "the underlying stats are still fully live... if a future pass wants numbers
back"). Real per-world art landed for a full redesign: `LeaderboardsScreen` is now a **world-select
collage** — all 7 world banners (`Cornfield.png`/`VegetablePatch.png`/`Orchard.png`/
`Wheatfiled.png` [on-disk typo, missing an 'l']/`FrozenGarden.png`/`GoldenSunset.png`/
`HarvestMoon.png`, index-aligned with `UnlockProgression`'s own world numbering) scattered over the
dimmed FarmFury backdrop under the existing `Leaderboard.png` header, no grid/rows at all — per
direct instruction ("keep it randomised, no layout format... ensure not overlaying"). Positions are
generated by `Phase5ProjectBuilder.BuildLeaderboards` via rejection-sampling (retry on any AABB
overlap against an already-placed banner, with a padding buffer) seeded with a **fixed** seed
(`20260912`), so re-running Build All always reproduces the exact same collage rather than
reshuffling on every rebuild — decided over reshuffling on every open, for a predictable layout the
player can learn.

**Enlarged 190 → 260 (banner height) with the placement zone widened to nearly the full screen,
same day, per direct screenshot feedback** — the first pass read as tiny banners clustered in a
narrow central band with large unused margins top/left/right/bottom. The bottom-right close
button's own fixed footprint is now pre-registered as an obstacle in the same rejection-sampling
pass (before any banner is placed), so the wider zone still can't place a banner on top of it.

Each banner is a real `Button`, always tappable regardless of lock state — `LeaderboardsScreen`
re-tints every button live in `OnEnable` (`RefreshWorldTints`, same `LockedWorldTint` grey Level
Select's own carousel uses) since a world's unlock state can change mid-session. Tapping an
**unlocked** world opens `WorldLeaderboardDetailScreen`; tapping a **locked, star-gated** world
shows a brief hint via the existing `LockedHintPanel` (reusing `UnlockProgression.GetUnlockHint`);
tapping a **locked, purchase-gated** world (the 3 Monetisation worlds) opens the World Purchase
screen directly — no hint needed there, since the action is immediately available.

**`WorldLeaderboardDetailScreen`** is one generic, reusable component (`Show(int world)`
repopulates it live) built as a **child of `LeaderboardsScreen`'s own root**, not a separate
Canvas-level screen — its `Show()`'s `SetAsLastSibling()` draws it above the collage with no
cross-screen sibling-order coordination needed, and its own close button (a plain
`SetActive(false)`) reveals the collage again automatically, same "layers on top, never hidden"
convention `ChooseCharacterScreen` uses over Pause. Shows, per direct instruction:
- **Header** — that world's own banner (same sprite the collage used for it, so the banner a player
  tapped keeps reading as "this is where I am").
- **"BestFarmFury"** (`Best.png` label + the winning character's own `{Character}ThumbsUp.png`
  portrait beside it) — whichever character earned the single **highest individual level score**
  within that world (independent of the summed total below; bragging rights go to whoever set the
  one standout run, not whoever ground the most total levels). This needed a genuinely new piece of
  save data — nothing previously recorded *which character* earned a given level's best score, only
  the number. `SaveManager.SetLevelBestScore` gained a 3-arg overload (`..., CharacterType
  character`) that also records this alongside the score, called from `GameManager.EndLevel` with
  `CharacterManager.Instance.ActiveCharacter`; `GetLevelBestScoreCharacter(levelIndex)` reads it
  back. The old 2-arg overload (still used by `LeaderboardManager.RecordLevelResult`, which runs
  right after the 3-arg call already recorded any new best) is a safe no-op by the time it runs,
  since the score is no longer a new best at that point.
- **HighScore** — the **summed** total of every level's best score within the world (per direct
  instruction: "as a total sum," not a single level's peak) — `LeaderboardManager.
  GetWorldTotalScore(world)`.
- **FastestTime** — the fastest recorded time among the world's completed levels —
  `GetWorldFastestTime(world)` (0 = no level in this world completed yet).
- **1★/2★/3★ counts** — how many levels in this world currently sit at exactly that star rating (a
  snapshot of "where the player's at," not a cumulative total) — `GetWorldStarCounts(world)`, shown
  next to a small row of real `ScoreStar.png` icons (1/2/3 of them) rather than a text label, per
  the mockup's own real star-icon rows.

All of this reads directly from `SaveManager`/`ScoreManager`'s existing persisted state every time
`Show()` runs — no separate save/refresh step, since the underlying data already updates the
instant it changes during real gameplay (`GameManager.EndLevel`'s existing `SetLevelStars`/
`SetLevelBestScore`/`SetLevelBestTime` calls). `LeaderboardManager` gained the 4 new per-world
rollup methods above, all deriving their level range from `world * UnlockProgression.LevelsPerWorld`
the same way `UnlockProgression` itself does, so they can never drift out of sync with it.

**Real bug found and fixed (2026-09-12, same day): the 5 stat rows below BestFarmFury rendered in
reverse order and overlapped it, instead of stacking cleanly downward.** Reported via a direct
screenshot ("your spacing is completely out to the mock") showing HighScore/FastestTime text and
the star-icon rows all crammed into the upper-left, overlapping BestFarmFury. Root cause: each
row's Y offset was computed as `rowStartY + rowSpacing * i` — since `AnchorTopLeft`'s Y offset
convention is negative-going-DOWN and `rowStartY` was already a large negative number, ADDING an
increasing positive amount per row made each successive row LESS negative, i.e. move further UP
the screen, exactly backwards from the intended top-to-bottom order (BestFarmFury → HighScore →
FastestTime → 1★ → 2★ → 3★). Fixed by deriving each row's top from the row above it —
`bestRowTop`/`bestRowHeight` constants for the BestFarmFury row, then `row0Top..row4Top` each
computed as `previousTop - rowHeight - rowGap` — so rows are guaranteed to stack strictly downward
with a fixed visible gap between them regardless of how any of these constants get retuned later,
rather than relying on a hand-picked spacing constant applied in the wrong direction.

**World-select collage re-laid-out from random scatter to a deterministic grid (2026-09-13),
after the random rejection-sampling approach produced visibly overlapping banners on a real
screenshot.** Root cause: an earlier same-day pass had sized each banner by measuring its actual
non-transparent pixel content (to match sizes across banners with differing amounts of transparent
padding), which occasionally produced an oversized box the random placer couldn't find room for —
it then silently fell back to a fixed grid that never accounted for box size at all, causing the
overlap. `BuildLeaderboards` now places all 7 banners in a deterministic 4-then-3 grid (4 columns
top row, 3 columns bottom row, each banner fit to its own cell preserving its real aspect ratio) —
overlap is now structurally impossible rather than statistically unlikely. The bottom row's right
edge is deliberately capped short of the close button's own footprint regardless of aspect ratio.
The pixel-content-based sizing heuristic was removed entirely (unverifiable without a live Editor
in this session, and the actual cause of the regression) — every banner is now sized purely from
its own canvas aspect ratio at a shared per-row cell size.

**`WorldLeaderboardDetailScreen`'s stat block was rendering hard off-screen to the left (2026-09-13)
— a real, verified bug, not a guess.** `AnchorTopLeft` anchors to the screen's literal top-left
corner (`anchorMin/Max=(0,1)`), so its `offset.x` is measured from the screen's own left edge
(0..1920 in this 1920-wide reference canvas), never from centre — the centring code used
`-blockWidth * 0.5f` (a negative offset), which pushed the whole block off the left edge entirely.
Confirmed directly in the saved scene's serialized `m_AnchoredPosition` before and after the fix.
Corrected to `(1920 - blockWidth) / 2` — verified in the scene: block left edge lands at x=690,
centred exactly under the header (which centres at x=960 via `AnchorTopCenter`).

**Known gap, not yet closed:** `SaveManager.ResetAllProgressKeys`'s per-level sweep loop
(`MaxLevelsForReset` = 100) predates the 3 purchase-gated worlds (levels 100-174) — a pre-existing
limitation, not something this pass introduced, but worth knowing the new
`LevelBestScoreCharacterKeyPrefix` key (added alongside it) inherits the same gap: "Reset Progress"
won't clear per-level data for Frostbite Garden/Golden Sunset/Harvest Moon.

**World-select collage banners shrunk 15% (2026-09-14)**, per direct feedback they read as
slightly oversized within their cells — a `worldBannerScale` factor (0.85) applied AFTER the
existing fit-to-cell computation, not by changing the cell/safe-zone math itself. Since the
pre-scale fit already guarantees each banner stays within its own non-overlapping cell inside the
safe zone, scaling it down further can only ever shrink it further inside that already-safe area —
provably can't introduce a new overlap or safe-zone violation. The extra room this opens within
each cell is what reads as "more breathing room between banners."

**`WorldLeaderboardDetailScreen` went through 3 more layout passes the same day (2026-09-14),**
each per a direct screenshot, on top of the 2026-09-13 centring fix above:
1. Header banner (the per-world art, e.g. "CORN FIELD") moved from centred to **left-aligned**
   (inset 100, later widened to 280 once a screenshot showed it still spilling past the safe-area
   guide), and **shrunk to HALF `StandardHeaderSignSize`** (a local override just for this screen —
   the shared constant is untouched everywhere else) after it badly overlapped the dimmed
   backdrop's own baked-in "FARM FURY" wordmark at full size.
2. The stat block (BestFarmFury/HighScore/FastestTime/star rows) moved from centred to the open
   space on the right (`blockLeftX` computed from a right-margin constant, 200 then tightened to
   400 to close the gap to the header) and much closer to the top (`bestRowTop` -385 → -80 → -180),
   with row padding tightened (`WorldDetailRowGap` 20→8) and stars enlarged (`WorldDetailStarSize`
   56→70).
3. **Real, two-round text-size bug**: "BestFarmFury" kept rendering visibly smaller than
   "HighScore"/"FastestTime" even after matching their box HEIGHTs (round 1). Round 2, verified by
   directly measuring the actual PNGs (PowerShell + `System.Drawing`, not guessed): all three
   labels are already tightly cropped to their content (~98.6% fill, no padding difference to
   blame) but have very different image aspect ratios — `Best.png` ~5.92:1 vs `HighScore.png`
   ~3.94:1 vs `FastestTime.png` ~4.54:1. Forcing all three into the same fixed WIDTH made
   `preserveAspect` pick width as the binding constraint for whichever was wider-than-the-box,
   shrinking ITS rendered height well below the intended `rowHeight` — Best.png alone dropped to
   ~54px against a 78px box. Fixed by sizing each label to its own real aspect at a fixed HEIGHT
   instead (letting width vary), with the value plaques still column-aligned via a separate fixed
   zone width (`WorldDetailLabelWidth` 320→380, wide enough to clear the widest natural label width
   with margin) rather than the width forced onto any individual label image. **General lesson: a
   "same box height" fix for a "renders smaller" report is not sufficient when the images being
   compared have different aspect ratios — measure the actual images directly rather than assuming
   a shared box dimension is enough.**

**`AudioManager`** now has real clips wired (see "Art status") — `PlayMusic`
crossfades between two looping `AudioSource`s, `PlaySFX` round-robins a pooled array via
`PlayOneShot`, both respect `SaveManager.MusicOn/SfxOn/MusicVolume/SfxVolume`. Wire remaining
`AudioClip`s into `CharacterData`/`LevelData`/`RobotData`/UI prefabs and call these same methods
once art/audio lands — nothing here should need to change shape.

### TextMeshPro bootstrap

No `com.unity.textmeshpro` package reference exists in `Packages/manifest.json` — in this Unity
version TMP ships bundled directly inside `com.unity.ugui@2.5.0` (`TMPro.TMP_Text` etc. live under
that package's `Runtime/TMP`). Originally its essential font/settings (normally brought in via
**Window > TextMeshPro > Import TMP Essential Resources**) hadn't been imported into `Assets`, so
`Phase5ProjectBuilder.EnsureTMPEssentials()` found the one SDF font asset available at the time —
bundled as URP samples under `Library/PackageCache/com.unity.render-pipelines.core@.../Samples~/
Common/TextMesh Pro/` — and copied `TMP Settings.asset` + `Fonts & Materials/` into
`Assets/Resources/` and `Assets/TextMesh Pro/Resources/`, pointing `TMP_Settings.defaultFontAsset`
at that copied `Inter-Regular SDF.asset`.

**The standard Essential Resources package has since actually been imported** (via the real
Editor menu), which also pulled in the proper `TMP_SDF*.shader` files and a correctly-configured
`LiberationSans SDF` font/material under `Assets/TextMesh Pro/`. `TMP_Settings.defaultFontAsset`
in **both** copies of `TMP Settings.asset` now points at `LiberationSans SDF`, not
`Inter-Regular SDF` — do not point it back. `Inter-Regular SDF.asset`'s embedded default material
has its shader set to `SamplesLit_Inter.shadergraph` (a demo "Lit" shader bundled with the URP
samples this font was copied from), which is missing the `_Stencil` property TMP's UI masking
needs — using it throws `Material ... doesn't have _Stencil property` at runtime. Don't repair
that material or repoint anything at it; use `LiberationSans SDF` for anything needing a default
font, and only give a `TextMeshProUGUI` an explicit custom font if it has a real, correctly-shaded
SDF material of its own.

**Known footgun:** there are two separate `TMP Settings.asset` files — one under `Assets/
Resources/` (from the original custom bootstrap) and one under `Assets/TextMesh Pro/Resources/`
(from the standard import) — both named identically and both living under a folder literally
named `Resources`, so `Resources.Load<TMP_Settings>("TMP Settings")` can return either one
depending on Unity's internal resolution order. If they ever drift out of sync (e.g. one gets
reimported/overwritten and the other doesn't), you'll see nondeterministic TMP behaviour —
verify **both** files agree (same `assetVersion`, same `m_defaultFontAsset`) any time TMP
essentials get touched again, rather than assuming a fix to one file is sufficient.

`EnsureTMPEssentials()` still runs once per `BuildAll` (checks whether `Assets/Resources/
TMP Settings.asset` already exists first) and is safe to re-run, but since the real Essential
Resources package is now present, its practical effect going forward is a no-op.

### Editor tooling (`Scripts/Editor`)

All ProjectBuilders are safe to re-run and use `[MenuItem]` entries under **Farm Fury Arcade**.
`UIBuilderHelpers` (not a builder itself) is a shared static toolkit `Phase5ProjectBuilder` uses
for programmatic uGUI construction (panels, buttons, text, toggles, sliders, a horizontal
`ScrollRect`, a 3-star row) — there's no visual Editor access in this Claude Code session, so
every screen is built via `AddComponent` calls the same way Phase 1-4's prefabs are, and it leans
on `VerticalLayoutGroup`/`HorizontalLayoutGroup`/`ContentSizeFitter` auto-sizing rather than
hand-computed `RectTransform` offsets everywhere, to keep ~10 screens' worth of construction code
tractable — correctness and scaling over pixel-perfect placement, the same trade-off every earlier
phase made for art (solid-colour placeholders instead of real sprites).

- **`Phase1ProjectBuilder`** (`Phase 1 > Build Game Scene (resets to Phase 1 baseline)`) — builds
  `Game.unity` from scratch: camera, Global Light 2D, Canvas/EventSystem, content parents, and a
  bare `GameManagers` (`GameManager`/`DataManager`/`SaveManager`/`SceneController` only — **no**
  `ScoreManager`/`TileMapRenderer`/`InputController`, no Cluck prefab wiring). **This is
  destructive** to any Phase 2+ content already in the scene — it now shows a confirmation dialog
  if it detects `ScoreManager` already present, but don't run it casually. Also has
  `Phase 1 > Run Play Mode Verification`, a batch-mode-friendly helper that opens the scene,
  runs Play mode for a few seconds (enough for `Phase1Test`/`Phase2Test` to finish their
  coroutines), then exits Play mode and the Editor — used for headless verification via
  `-executeMethod ... -logFile ...` (no `-quit`, since Play mode needs the Editor's update loop).
- **`Phase2ProjectBuilder`** (`Phase 2 > Build All`) — builds all placeholder prefabs (Cluck,
  walls, ground, crops, power pellet, warp tunnel), regenerates `LevelData_01` as a full
  procedural **12×9** maze (this game's fixed, hardcoded maze size for every level — not a
  per-level choice; see "Camera" above for why resizing it never requires retuning the camera),
  creates `CharacterData_Cluck`, and rewires `Game.unity` with
  `ScoreManager`/`TileMapRenderer`/`InputController` plus the Cluck prefab reference.
  **Idempotent** — safe to re-run after any prefab/data change instead of touching the scene by
  hand. **`LevelData_01`'s maze is now a fixed, hand-authored 12×9 layout, not procedurally
  generated at all.** `BuildLevelData01` parses a hardcoded array of row-strings (`Phase2ProjectBuilder
  .Rows`, one tile-id digit per character, top row first) directly into the grid via `ParseRows` —
  no RNG, no carving algorithm. Player start, the robot factory box, and warp-tunnel rows are no
  longer separate hardcoded coordinate constants either — `BuildLevelData01` scans the parsed grid
  itself for tile ids 5 (warp)/6 (factory)/7 (player start) and derives `playerStartPosition`,
  `robotFactoryPosition` (the factory tiles' own centre — currently a single cell at (6,5)), and
  `warpTunnelRows` from whatever's actually painted, so none of it needs to be kept in sync by hand
  when the maze changes. `Phase3ProjectBuilder.UpdateLevelData01Robots` reads `robotFactoryPosition`
  the same way (no hardcoded spawn coordinate of its own) for the same reason.

  **Why hand-authored instead of procedural:** two separate procedural approaches were tried and
  both produced technically-valid-but-bad-looking mazes. First, a recursive-backtracker carved only
  the left half and mirrored it onto the right half — a real bug, not a style choice: every carved
  room column is unconditionally open, so the mirror seam placed two always-open columns directly
  adjacent with no wall between them, producing a permanent 2-tile-wide corridor and reading as
  "wide open, not a real maze." Fixed by carving the full width with no mirror — but that surfaced a
  second problem: the fixed seed it happened to use produced a technically-valid spanning tree that
  *still* read as open floor (an entire row connected via all 4 of its horizontal connectors at
  once, cells next to the factory box left open on multiple sides and merging into it). **The
  correct verification metric is NOT "longest unbroken run of open cells in a row/column"** — a
  long single-tile-wide corridor spanning a full row/column is completely normal (real Pac-Man
  mazes have those); the actual defect is any passage more than 1 tile wide in BOTH dimensions at
  once, i.e. a fully-open 2x2 block of cells outside a deliberate room like the factory box. A
  best-of-200k-seeds search against that corrected metric did produce a genuinely good maze — but
  by that point hand authorship had already proven better for getting the *exact* intended shape
  (rather than "structurally valid, closest match to a scored heuristic"), so the project moved to
  hand design entirely rather than keep tuning the generator.

  **How to design/replace `LevelData_01`'s maze:** use `Tools/maze-designer.html` (a self-contained
  static web page, not a Unity asset — open it directly in a browser, no server needed). It's a
  click-to-paint grid editor using the exact same tile-id convention this project's maze data uses
  (0 ground, 1 wall, 2 crop, 3 vegetable, 4 pellet, 5 warp edge, 6 factory, 7 player start, 8
  water), with a live-updating export panel (a `WIDTH=`/`HEIGHT=`/`FLAT=` text block) you copy and
  hand to Claude Code to paste directly into `Phase2ProjectBuilder.Rows`/`ParseRows` — no manual
  transcription, no risk of a wrong-cell guess. `TileMapRenderer` caps the whole maze to at most 1
  power pellet total regardless of how many id-4 tiles are painted (`_powerPelletsSpawned`, reset
  per `RenderMaze` call — see the Power pellet chain-scoring section above for the full history of
  this cap). `width`/`height` went 28×31 → 14×16 → 12×9 across earlier passes for
  two different reasons: the first halving doubled tile size to keep the board's total footprint
  the same (tiles at 28×31 read as too small); the second (12×9, the current fixed size) deliberately
  did **not** compensate by enlarging tiles — the board is physically smaller on screen on purpose,
  showing more `GameplayBackdrop` art around it. `SceneCleanupBuilder.FitGameplayCameraToMaze`'s
  orthographic size (`8`) is a stale Editor-time-only initial value — `CameraFollow
  .ApplyOrthographicSizeForAspect` overrides it every frame at runtime regardless (see "Camera"
  above), so this constant doesn't need to track the maze's actual size.
- **`Phase3ProjectBuilder`** (`Phase 3 > Build All`) — the one you actually want day to day now.
  Builds the 6 robot prefabs + `RobotData` assets, adds `PlayerHealth` to the existing Cluck
  prefab, gives `LevelData_01` its 2 spec'd robot spawns (Harvester@2s, Scout@6s, both at
  `robotFactoryPosition` — read from the maze, not hardcoded, see above), creates
  `LevelData_RobotTest` (levelNumber -1, out of Level Select's visible range — a smaller 20×20
  maze with 3 robots: Harvester/Scout/Patrol) for isolated multi-robot testing, assigns
  `LevelData_05`'s (levelNumber 4, a real player-facing level — see below) robot spawns via the
  same difficulty curve every other real level gets, and wires `RobotSpawner`/
  `PowerPelletManager`/`ChaseScoreManager` onto `GameManagers`. Also disables `Phase1Test`'s and
  `Phase2Test`'s `runOnStart` (see below for why). **Idempotent** — safe to re-run. Depends on
  Phase 2's prefabs/`LevelData_01` already existing.
- **`Phase4ProjectBuilder`** (`Phase 4 > Build All`) — the one you actually want day to day now.
  Builds `CharacterData` for all 8 characters, adds `CharacterBase`+`EggDropAbility` to the
  existing Cluck prefab, builds the 7 remaining character prefabs plus every ability's sub-prefab
  (`Egg`, `Shockwave`, `BounceTrail`, `WoollyClone`, `WaterTile` — the `WaterTile` prefab is built
  but no longer stamped onto `LevelData_01`; `UpdateLevelData01Water()` still exists but is no
  longer called — the water gate it used to add rendered as a plain blue placeholder square, since
  no real water art was ever uploaded, and read as an invisible wall/bug rather than a Ducky-only
  crossing), and wires `CharacterManager`/`ComboSystem`/`UnlockManager`/`CameraShake` into `Game.unity`
  (`ChooseCharacterScreen`, the Phase 5 replacement for Phase 4's `CharacterSwapUI`, is wired by
  `Phase5ProjectBuilder` instead). Also disables `Phase3Test`'s `runOnStart` (see below).
  **Idempotent** — safe to re-run. Depends on Phase 2 (Cluck prefab, `LevelData_01`).
  **Gotcha this phase actually hit:** setting fields via `SerializedObject` directly on the
  `GameObject` `PrefabUtility.SaveAsPrefabAsset` just returned does **not** reliably persist in
  this Unity version — 7 of 8 character prefabs came out with unset ability references and the
  default `totalCooldown` despite the code visibly running against them. Fixed by round-tripping
  through `PrefabUtility.LoadPrefabContents` → modify → `SaveAsPrefabAsset` →
  `UnloadPrefabContents` instead (same pattern `AddCharacterBaseAndAbilityToCluck` already used
  successfully). If a future prefab-field edit silently doesn't stick, check this first.
- **`Phase5ProjectBuilder`** (`Phase 5 > Build All`) — the one you actually want day to day now.
  Runs `EnsureTMPEssentials()` first (see above), then builds every UI screen under `Canvas`
  (Main Menu, Gameplay HUD + combo banner, Pause, Settings, Store "coming soon", Level Complete +
  New Character Unlock, Level Failed, Character Roster + `RosterCard` prefab, Leaderboards, Level
  Select), wires `SceneTransitionManager`/`AudioManager`/
  `DailyChallengeManager`/`LeaderboardManager` onto `GameManagers`, and disables `Phase4Test`'s
  `runOnStart`. Rebuilds the whole UI hierarchy from scratch every run (`RemoveExistingUIScreens`
  destroys everything under `Canvas` first) rather than trying to patch an existing one — diffing
  hand-built vs. previous-run hierarchies isn't practical. **Idempotent** in the sense that
  re-running always produces the same result, but NOT incremental. Depends on Phase 1
  (`Canvas`/`EventSystem`/`GameManagers`) and Phase 2 (`InputController`).
  **Two real gotchas this phase hit, both in scripts, not the editor tool itself** (see the
  matching commit history / `PowerPelletManager`-era section above for the Phase 4 prefab-field
  one): (1) a `button.onClick.AddListener(...)` call made directly from editor-script code (as
  opposed to inside a `MonoBehaviour.Awake()`) does not survive a scene save/reload — UnityEvent's
  non-persistent listeners aren't serialized — so even a single-button overlay needs a real
  component (`SimpleClosePanel`) wiring its listener in `Awake()`. (2) `GameObject.Find` only
  searches **active** GameObjects; since most screens are inactive most of the time by design
  (that's the whole point of `ShowOnly`), `Phase5Test` had to look screens up via
  `canvasTransform.Find(name)` instead, which works on inactive children.
- **`ArtWiringBuilder`** (`Farm Fury Arcade > Wire Uploaded Art`) — not a PhaseNProjectBuilder and
  not meant to be part of a "rebuild everything" workflow. Wires whatever's currently under
  `Assets/_Project/Sprites/...` into the specific prefab/UI fields listed in "Art status" above
  (characters, robots, crop/pellet prefabs, maze wall/ground/warp-tunnel prefabs,
  `TileMapRenderer`'s 3 pellet-tier sprites, a `GameplayBackdrop` SpriteRenderer behind the maze,
  `CharacterData`/`RobotData.portraitSprite`, UI screen backgrounds/buttons, `GameplayHUD`'s
  sound-icon sprites, the Level Complete coin icon) — it does
  not regenerate prefabs or screens from scratch, only sets sprite references (and configures each
  new texture's import settings — Sprite type, `spritePixelsPerUnit` = texture width, alpha
  transparency — the first time it sees a path). Safe to re-run; re-running with the same art
  already wired is a no-op except where it intentionally always re-applies (e.g. sprite
  references). No longer has a "Reposition Main Menu Buttons" entry — Main Menu has no `Content`
  group to reposition since the landing-page cleanup (see "Landing/Gameplay-HUD cleanup"
  above); re-run `Phase5ProjectBuilder.BuildAll` if Main Menu ever needs rebuilding from scratch.
  Also no longer wires `matchup.png`/its buttons (see "Removed: Matchup screen").
- **`AbilityProjectileWiringBuilder`** (`Farm Fury Arcade > Wire Ability Projectiles (Water Spout +
  Feather Burst + Mud Sling)`, added 2026-10-15; Billy's Mud Sling `MudBall`/`MudPile` prefabs and `slingSprite` added 2026-10-19) — builds `Prefabs/Abilities/WaterSpout.prefab` and
  `FeatherBurst.prefab` (from `Sprites/Characters/WaterSpout.png`/`FeatherBurst.png`, scale 0.8 of a
  cell, same Rigidbody2D/trigger setup as `Horseshoe.prefab`) and wires them onto
  `SkipShotAbility.waterSpoutPrefab` (Ducky) / `PuffUpAbility.featherBurstPrefab` (Gerald).
  Self-contained and idempotent; `Phase4ProjectBuilder.BuildAll` calls it at the end because it
  rebuilds Ducky/Gerald from scratch. All three throwing abilities share
  `ThrownProjectileEffect.SpawnAhead`. Run in the Editor 2026-10-16 (Water Spout/Feather Burst) and again 2026-10-19 (Mud Sling: `MudBall`/`MudPile` prefabs built, Billy's `mudBallPrefab`/`slingSprite` wired), all committed; none of the three tested in Play mode yet.
- **`CosmeticPreviewRenderer`** (`Farm Fury Arcade > Debug > Render Cosmetic Preview Sheet`,
  added 2026-09-11) — Edit-mode-only, no Play mode needed at all. Renders every (character, hat)
  pair's real sprite at its real `hatOffset`/`hatScale` into one contact-sheet PNG so hat
  positioning can be checked/tuned without ever entering Play mode. See the "Hat/trail expansion"
  section under Cosmetics above for the full writeup and its known camera-framing caveat.
- **`SceneCleanupBuilder`** (`Farm Fury Arcade > Disable Debug Test Overlays` /
  `Farm Fury Arcade > Fit Gameplay Camera To Maze` / `Farm Fury Arcade > Debug > Reset All
  Progress (Testing)` / `Farm Fury Arcade > Wire AdManager Config` / `Farm Fury Arcade > Debug >
  Diagnose Level Select Scroll Range` / `Farm Fury Arcade > Debug > Diagnose Dimmed Backdrops` /
  `Farm Fury Arcade > Debug > Diagnose DPad Wiring` / `Farm Fury Arcade > Debug > Diagnose Audio
  Wiring` / `Farm Fury Arcade > Debug > Unequip All Hats (Testing)` / `Farm Fury Arcade > Debug >
  Unlock All Cosmetics (Testing)` / `Farm Fury Arcade > Debug > Equip
  Trail (Testing) > ...` / `Farm Fury Arcade > Debug > Fix Level Crop Counts (Power Pellet Cap)`) —
  small targeted scene-hygiene
  fixes that are neither "wire art" nor "rebuild a phase's content." `DisableDebugTestOverlays`
  deactivates (and de-duplicates) the 5 `Phase*Test` GameObjects; `FitGameplayCameraToMaze` (renamed
  from `ZoomInGameplayCamera` — it now does the opposite) sets the Main Camera's `orthographicSize`
  to `8` so the whole board fits on screen and ensures a `CameraFollow` component exists.
  `ResetAllProgressForTesting` wipes every level/world/character-unlock PlayerPrefs key via
  `SaveManager.ResetAllProgressKeys()` — a static method split out of the existing (instance)
  `ResetAllProgress` specifically so it can run from Edit mode with no live `SaveManager` instance
  (`Singleton<T>` only ever assigns `Instance` from a real scene `Awake()`, so the instance method
  needs Play mode first — this static half only touches `PlayerPrefs`, nothing instance-state-
  dependent). `UnlockAllCosmeticsForTesting` (2026-09-11) grants ownership of every cosmetic in the
  game at once — all 8 characters' own Baseball Cap/Cowboy Hat variants, the 3 universal hats, and
  all 6 trails — via the same checksum-protected `SaveManager.DebugForceEquipForTesting` path every
  other cosmetic testing tool here uses (not a raw `PlayerPrefs` write), so it can't hit the
  ownership-desync bug documented under `DebugForceEquipForTesting`'s own doc comment. Static/
  Edit-mode-safe like `ResetAllProgressForTesting` — run it, then open the in-maze Locker in Play
  mode and every item shows owned and tappable. `WireAdManagerConfig` sets `AdManager`'s LevelPlay app-key/placement-ID fields on the
  scene's `AdManager` component (see "Ad mediation" above) — only overwrites a field when a
  non-empty value is passed in, so it's safe to re-run as new platform values arrive piecemeal
  without clobbering ones already set. `DiagnoseLevelSelectScrollRange`/`DiagnoseDimmedBackdrops`/
  `DiagnoseDPadWiring`/`DiagnoseAudioWiring` are read-only Edit-mode diagnostics — see "Level
  Select"/"Settings backdrop/header gotchas" above and the Movement/Audio bullets in their own
  sections for what each answers. Both `Diagnose*Wiring` entries exist specifically because headless
  Play-mode entry hangs reliably in this environment (see the batch-mode timing gotcha below) —
  they read a GameObject's actual serialized component fields directly out of the SAVED scene (Button/
  Image/EventTrigger presence, `DirectionalPadController`'s field references, `InputSystemUIInputModule`'s
  Point/Click action bindings for D-pad; `AudioManager`'s `musicSourceA`/`musicSourceB`/`sfxPool`/
  `landingMusicClip`/`backgroundMusicClip`/`worldMusicClips`/`AudioListener` presence for audio) so a
  silently-null reference (which no-ops the relevant `PlayMusic`/`PlaySFX`/tap call with zero
  console error either way) can be caught without needing a live Play session at all. `FixLevelCropCounts` recomputes `LevelData.totalCropsRequired`
  directly from each level's own grid (capping power pellets to 1, matching what
  `TileMapRenderer` actually spawns) across all 175 levels — see the power-pellet section above for
  the bug this fixes. All entry points here are safe to re-run.

`Phase1Test.cs`/`Phase2Test.cs`/`Phase3Test.cs`/`Phase4Test.cs`/`Phase5Test.cs` (`Scripts/Core`) are verification
harnesses, not gameplay — each auto-runs a battery of checks on `Start()` and logs `PASS`/`FAIL`/
`INFO`/`SKIP`/`WARN`, plus an `OnGUI` debug overlay with manual buttons for interactive testing.
Safe to delete once a real UI/test framework exists. **Only the newest test's `runOnStart` is
left enabled** — each phase's builder disables the previous one's when it wires the scene,
because they all independently call `GameManager.Instance.LoadLevel(0)` in `Start()`, which
destroys and recreates the Cluck GameObject; with more than one auto-running, their coroutines
race on that reload and end up sharing/losing track of the player instance mid-test (first
surfaced as a flaky wrong-respawn-position failure once `Phase3Test`'s longer, more state-heavy
battery was added — see `Phase3ProjectBuilder`'s `DisableRunOnStart`). Each new test's own run
already exercises the previous phases' functionality as a side effect. Re-enable `runOnStart` on
an older test manually (or use its `ContextMenu`/`OnGUI` button) if you need to isolate a
regression in an earlier phase.

**`Phase5Test.runOnStart` is currently disabled** (`false` in the scene, not the phase-builder
default) — it was found auto-running concurrently with a manual Play-mode session and racing the
same `GameManager`/`CharacterManager`/`SceneController` singletons the same way two auto-running
tests race each other (see above), corrupting maze/character state that looked like a rendering
bug but wasn't. Re-enable it (Inspector checkbox on the `Phase5Test` GameObject, or its
`ContextMenu`) only when you specifically want the automated battery to run — never while also
manually playing through the game in the same session.

**Batch-mode timing gotcha (Phase 5 onward):** Play mode's first few frames in batch mode can
coincide with Unity's own one-time asset-indexing startup work, which stalls `Update()` ticks for
several real wall-clock seconds — verified via temporary logging, a nominally-instant ~0.5s screen
fade took ~4s real time the *first* time a transition ran, then ~0.5s for every one after. That's
a batch-mode Editor artifact, not something a real player's session hits, so `Phase5Test` polls
`SceneTransitionManager.IsTransitioning`/`GameManager.CurrentState`/a target screen's
`activeSelf` to completion (bounded by a generous timeout) instead of guessing a fixed wait —
prefer that pattern over a fixed `WaitForSecondsRealtime` for any future timing-sensitive check.

**Phase 3 verification specifics:** `Phase3Test` covers spawn timing/delay, Harvester pursuit
(logged as `INFO` not `FAIL` if distance doesn't shrink in the 1s sample window — it can still be
mid-"exit the factory upward" per spec, which briefly increases distance before it turns toward
the player), Chase-state contact killing the player, death/respawn (position reset, robots reset
to factory, score preserved), power-pellet-driven Vulnerable state, hit-defeats-a-1-health-robot,
the 200/400/800/1600(+5000) chain scoring sequence, power-state auto-expiry, and the second
robot's delayed spawn. It uses short custom power-pellet durations (1.5–1.6s) rather than the
real 8s Sunflower value to keep the whole battery inside the batch-mode Play window. The full 20s
Chase↔Scatter cycle isn't practical to assert there either — logged as `INFO`, same convention as
`Phase2Test`'s reversal-timing check.

**Phase 4 verification specifics:** `Phase4Test` drives most checks by calling
`TryActivate()`/`SwapCharacter()` directly rather than waiting on real input or full cooldowns —
Egg Drop spawns 3 eggs and starts its cooldown, a robot walking onto an egg gets stunned, swapping
to Bessie changes `CharacterBase.CharacterType`/`GridMovement.Speed`, Ground Slam stuns a robot
teleported into radius, `UnlockManager.CheckUnlocksOnLevelComplete(4)` unlocks Percy (asserts only
the post-call state, not `before == false`, since `SaveManager`'s real `PlayerPrefs` persist
across repeated verification runs — same caveat as `Phase1Test`'s coin round-trip), and a
Cluck → Woolly swap triggers Feather Storm, consumed by the next Triple Clone activation (2 clones
spawned, buff flag cleared). The only real-time wait is ~2.3s for Harvester's `spawnDelay`.

**Phase 5 verification specifics:** `Phase5Test` drives the flow via each controller's public
entry points and button `onClick.Invoke()` calls rather than simulating real clicks/taps,
verifying: only Main Menu active at startup; Main Menu → Level Select → Gameplay activates the
right screen at each step and reaches `GameState.Playing` (since both the Matchup screen's and
World Map's removal, this reproduces the "tap an unlocked tile" effect — `GameManager.LoadLevel` +
`SceneTransitionManager.ShowOnly` — directly rather than driving Level Select's own tile Button
deep inside its `ScrollRect`); the 7 required HUD elements exist (score/level/timer/portrait/
pause/sound/home — updated post-Phase-5 when Swap/Ability were removed from the HUD, see
"Landing/Gameplay-HUD cleanup" above; no on-screen ability-cooldown-ring assertion remains, since Space
still activates the ability directly but there's no HUD element left to watch); Pause freezes
`Time.timeScale` and shows/hides its overlay correctly; `GameManager.EndLevel(true)` produces a
well-formed `LevelResult` (1-3 stars, positive score/coins) and `LevelCompleteScreen` activates
automatically via `GameplayHUD`'s state-watch; `SaveManager.GetLevelBestScore` persists the result;
and toggling `SaveManager.MusicOn` round-trips correctly. See the batch-mode timing gotcha above
for why every wait is a poll, not a fixed duration.

## Art status

There's still no Kling AI / Suno / asset-import pipeline wired into this Claude Code session — art
gets dropped into `Assets/_Project/Sprites/{Characters,Robots,Environment,UI}` by hand and then
wired into existing prefabs/UI via `Editor/ArtWiringBuilder.cs` (`Farm Fury Arcade > Wire Uploaded
Art`), not generated by the tooling itself. Anything not yet wired still falls back to a
solid-color placeholder square generated at runtime by `Utilities/PlaceholderSprite`, using hex
values from the GDD's color palette where one exists (e.g. walls = Wall Brown `#4A2C1A`).

**Wired so far:**
- **Characters** — Cluck, Bessie, Woolly, Percy, and Gerald each have front/back/left art wired
  into their `CharacterData.walkAnimationFrames` (fixed order `[Up0,Up1,Down0,Down1,Left0,Left1,
  Right0,Right1]`). Cluck has real, correctly-wired Left AND Right art on both frames:
  `Cluck_left.png`/`Cluck_LeftWalk.png` for Left0/Left1, `Cluck_right.png`/`Cluck_rightwalk2.png`
  for Right0/Right1 (`Cluck_back.png` covers Up/Down, which have no dedicated art). **A previous
  pass wired only `Cluck_back.png` for every direction except Left1** despite the real per-direction
  files already existing on disk — she visibly faced backward while walking left/right until that
  was caught and fixed. `Cluck_rightwalk.png` (a third right-facing frame beyond the 2-frame
  Right0/Right1 slots this system supports) stays unreferenced, same "extra art, no slot for it yet"
  convention as elsewhere. `CharacterData.hasDedicatedRightArt = true` for her tells
  `CharacterAnimator` to skip its usual `flipX` mirroring of the Left sprite for Right-facing (every
  other character still has no dedicated Right art, so still gets mirrored). Every other character
  has only one pose per direction (no walk-cycle frames yet), so each direction's two slots repeat
  the same sprite — harmless no-op frame-toggle until second frames land for them too. Ducky has
  front/back only (no left/right art uploaded for him); his Left/Right slots fall back to the front
  sprite, so Left/Right facing won't read correctly for him until profile art exists — documented
  inline in `ArtWiringBuilder.SetWalkFrames`. Horace and Billy still have no art and remain
  solid-colour placeholders. `Gerald_effect.png` was uploaded but is unwired — `PuffUpAbility` has
  no spawned effect object (it just scales Gerald's own sprite 3x), unlike Bessie/Percy/Woolly's
  abilities, each of which spawns a dedicated effect prefab; wiring it in would mean adding a new
  prefab + a spawn call in `PuffUpAbility`, a gameplay change, not just art.
- **Robots** — `RobotVisual.SetDirectionalSprites` takes optional `left`/`right` sprites in addition
  to `front`/`back`. Patrol has a full 4-direction set. **Harvester, Scout, and Drifter now all have
  full 4-direction art** — Harvester gained real Left/Right (`HarvestorRobot_left/right.png`,
  previously front/back only), Scout gained a real Back (`ScoutRobot_back.png`, previously
  front/left/right only), and Drifter gained a real Back (`DriftRobot_back.png`, previously
  front/left/right only, with Up falling back to front). Heavy still has front/back only (no
  left/right — Left/Right both fall back to front, no mirroring). Drone has no art at all yet and keeps the
  colour-tint-only placeholder behaviour for its normal states.
- **Robot Defeated state** — all 6 robot prefabs (including Drone) have `RobotEyes.png` wired via
  `RobotVisual.SetDefeatedSprite`; while Defeated, `RobotVisual.Update`
  swaps to this sprite directly (skipping the old pale-tint placeholder) regardless of whether
  that robot has directional art. Vulnerable state is still colour-tint-only — no dedicated
  vulnerable sprite has been uploaded.
- **Tint-vs-real-art fix:** `RobotVisual` used to apply `normalColor` (the placeholder tint) as a
  multiply-colour on top of *any* sprite, including real uploaded art — harmless for Harvester
  (already reddish) but would have washed out Scout's pink/Patrol's cyan/etc. to whatever solid
  colour the placeholder used. Fixed via `BaseTintColor`: once a robot has real `frontSprite` art,
  the "normal" tint is `Color.white` instead of `normalColor`; robots with no art yet still tint
  the plain placeholder square as before. Same fix applies to the stun/knockback flash colour.
- **Pickups** — crop kernel uses `CornKernel.png`, the single vegetable pickup uses `carrot.png`
  (3 other vegetable sprites — cabbage/pumpkin/tomato — were uploaded but aren't wired in; the
  architecture only supports one vegetable sprite per maze right now).
- **Gameplay backdrop** — `World1_Cornfield.png` (swapped from `Wheatfield_background.png` per a
  gameplay review — `LevelData_01` is `MazeType.CornField`, so this ties the backdrop to the world
  it's actually set in; `Wheatfield_background.png` sat unused for a while as a result, until World
  4 (Wheat) got its own real levels and reused it as *its* `MazeArtSet.backdropSprite` instead —
  see the Orchard/Wheat bullet further down) is a
  `GameplayBackdrop` SpriteRenderer behind the maze (see "Camera" above) — fills the space around
  the 12×9 board, uniformly scaled (never stretched/zoomed) to cover whichever is bigger: the
  maze's own world footprint, or the camera's view width. Recenters/rescales itself off
  `LevelData_01`'s own `mazeWidth`/`mazeHeight` each time `ArtWiringBuilder.WireAll` runs, so it
  doesn't need manual retuning if the maze's dimensions ever change again.

  **Backdrop resolution, not aspect, was the real "stretched" bug (2026-08-28).** A gameplay
  screenshot of Orchard's backdrop (`OrchardBackground.png`, 1280×720) showed its tile pattern
  reading as warped/blocky — both `WireGameplayBackdrop` and `TileMapRenderer.ApplyBackdrop`
  already scale every backdrop **uniformly** (aspect-preserving, never non-uniformly stretched), so
  the aspect ratio itself was never the problem. The actual required on-screen size, worked out
  from the same formula both methods use (`CellSize=2`, `CellScreenHeightFraction=0.105`,
  `MaxSupportedAspect=2.4`, a 12×9 maze, ×1.6 safety margin): the backdrop covers ~76×43 world
  units, which on a ~1080px-tall device is roughly ~4300×2400 pixels on screen. `World1_Cornfield.
  png` (2720×1536) only needs a mild ~1.6x upscale to hit that and looks fine; `OrchardBackground.
  png` at 1280×720 needed a ~3.4x upscale, which is what made its pattern read as distorted — pure
  resolution, not shape (both files were already ~16:9, nearly identical aspect). **All 7 worlds'
  backdrops (the 4 free worlds' `World1_Cornfield.png`/`VegatableGarden.png`/`OrchardBackground.
  png`/`Wheatfield_background.png`, plus the 3 purchased worlds' `FrostbiteGarden_Backdrop.png`/
  `GoldenSunset_backdrop.png`/`Harvest_Backdrop.png`) were re-authored at a consistent 2720×1536 to
  fix this.** The scaling math itself needed no changes — it reads each sprite's own pixel
  dimensions at wire/runtime and just picks up whatever resolution the art actually is.

  **A second, real bug then made the resolution fix not actually take effect (2026-08-28
  follow-up).** Even after all 7 files were re-authored at 2720×1536, Orchard's backdrop still
  looked stretched — traced by directly viewing the source art (confirming it's a genuine wide
  scenic illustration, not a small repeating tile) and then checking each file's `.meta`:
  `maxTextureSize` was still `2048` on every one of the 7 backdrops, a leftover from when they were
  first imported at a lower resolution. Unity's importer does **not** auto-raise this cap when a
  file's content is later overwritten with higher-res art — it silently re-downsamples the new
  2720px source back down to ~2048px on import, which then gets upscaled again to cover the
  ~4300px screen area, reintroducing the exact same blockiness the resolution fix was meant to
  solve. Fixed generally in `ArtWiringBuilder.ConfigureSpriteImporters` (not just for backdrops,
  since any sprite could hit the same "art replaced with higher-res content, cap never updated"
  gap): it now computes the correct power-of-two bracket for each texture's actual width/height and
  raises `importer.maxTextureSize` to match, never lowering an already-larger cap. **If a future
  world's backdrop reads as stretched/blocky again, check its `.meta`'s `maxTextureSize` against its
  actual source resolution before suspecting either the scaling math or the art file's own
  resolution** — both have been correct on every past occurrence; the importer cap was the real
  culprit hiding behind them.

  **Re-reported 2026-08-29 (Orchard) — checked, this occurrence's cap was already correctly fixed.**
  `OrchardBackground.png`'s `.meta` shows `maxTextureSize: 4096` on both the iOS and Android
  platform overrides (the two that actually matter for a real build), and `TileMapRenderer.
  ApplyBackdrop`'s scaling math (`widthUnits`/`heightUnits` derived from a single `imageAspect`
  ratio, by construction always aspect-preserving) is unchanged and still correct. Couldn't confirm
  or rule out a genuine remaining stretch from the screenshot alone — if it's still reported, a
  tight crop of just the backdrop (not the maze on top of it) would help isolate whether it's a
  real technical stretch or just the art's own wide-panorama composition reading oddly once cropped
  behind the maze.
- **Power pellets** — spawn with a real tier instead of always Sunflower. `TileMapRenderer.
  ConfigurePelletTier` rolls a weighted random tier per pellet (Sunflower 70% / GoldenWheat 20% /
  Rainbow 10%, matching the "RarePellets" art naming) and swaps in `sunflowerPelletSprite`
  (now `RarePellets_sunflower.png` — a dedicated sunflower sprite replaced the earlier placeholder
  use of `Power_1.png`, which is a Cluck power-up icon, not a pellet) / `goldenWheatPelletSprite`
  (`RarePellets_maize.png`) / `rainbowPelletSprite` (`RarePellets_apple.png`) accordingly. Only 1
  pellet per maze is ever allowed to roll a rare (non-Sunflower) tier — see the maze-generation note
  above. `Power_1.png`/`CluckPower_2.png`/`CluckPower_3.png` are no longer "Cluck power-up icons" —
  despite the naming (and despite being stored under `Sprites/Characters/`), they're actually
  Cluck's Egg Drop art: `Power_1.png` is the whole egg, `CluckPower_2.png`/`CluckPower_3.png` are
  its 2-frame crack/burst hit animation (see the Egg Drop bullet below). Collecting a GoldenWheat or Rainbow
  (i.e. non-Sunflower/"rare") pellet also spawns `PelletCollectBurst`
  (`Gameplay/PelletCollectBurst.cs`, wired via `PowerPelletPickup.collectEffectPrefab` and called
  from `CropCollector` right before the pellet is destroyed) — a procedural ring of
  placeholder-coloured squares that fly outward and fade, since no dedicated sparkle/particle art
  exists yet. Swap it for a real ParticleSystem/sprite-sheet burst once that art lands;
  `PelletCollectBurst.Configure(PowerPelletType)` is the only method a replacement needs to keep.
- **Ability effects** — `Shockwave` (Bessie's Ground Slam) uses `BessieSlam.png`. It used to play at
  a fixed placeholder duration/scale unrelated to the ability's real 2-tile radius/3s lingering
  killzone (see the "Every ability-created robot hazard" note further up); `ShockwaveEffect` now
  exposes `Configure(diameterWorldUnits, durationSeconds)`, called from `GroundSlamAbility.Execute`
  with the ability's actual radius (accounting for Double Slam's 4-tile buff) converted to world
  units and its real lingering duration, so the VFX genuinely represents what's happening
  underneath instead of a fixed placeholder unrelated to it. `BounceTrail`'s sprite
  (`Percy_effect.png`) is no longer instantiated as a separate trailing object for Percy's Bounce
  Roll — see the `BounceRollAbility` rework above; only its `SpriteRenderer.sprite` is read now, as
  the pose Percy's own sprite swaps to for the roll. `WoollyClone` (Woolly's Triple Clone) uses
  `Wooly_effect.png`. Cluck's Egg Drop (`Egg` prefab) went through several placeholder rounds before
  real art existed: a near-white/tan tint that blended into `CornTiles.png`'s warm ground art, a
  pure-white follow-up with still-too-little contrast, then a saturated hot-pink placeholder
  (`#FF1493`, `sortingOrder` raised above the character sprite's — the offset-0 egg spawns directly
  under Cluck's own feet, so it needs to draw on top of her to be visible there at all). **Now uses
  real art**: `Power_1.png` (the whole cracked egg) is the resting sprite, wired via
  `ArtWiringBuilder.WireEgg`. `EggHazard` also changed behaviour to match a request for a proper hit
  animation: it used to persist for its full `lifetimeSeconds` (15s) and be reusable — walked over
  by any number of robots without disappearing. Now it's one-shot: `OnTriggerEnter2D` disables its
  own collider immediately, plays `crackedSprite` (`CluckPower_2.png`) for 0.5s then `burstSprite`
  (`CluckPower_3.png`) for another 0.5s, then destroys itself (1s total) — `lifetimeSeconds` is now
  only a fallback auto-destroy for an egg nothing ever walks over, cut from 15s to 5s per feedback
  that an unhit egg was lingering far longer than it needed to. Stun duration on contact was
  cut from 3s to 1s, then raised to 5s per a later gameplay pass. `EggDropAbility` itself was
  simplified from a 3-egg trail behind Cluck (0/2/4 tiles) to a single egg at her current position
  the moment the ability activates.
- **UI backgrounds** — `MainMenuScreen` uses `landing.png` (which has "FARM FURY ARCADE" baked
  into the art). `LevelFailedScreen` was rebuilt to a 2026-08-01
  mockup: `Bg_LevelSelect.png` (night farm) root background instead of `LevelFailed.png` stretched
  full-screen, with `LevelFailed.png` moved onto an aspect-locked `PanelArt` child (the same
  square-art-on-landscape-overlay fix Pause/Level Complete already had — this was previously a known
  gap, now closed) and two real buttons, `Restart.png`/`Quit.png`, positioned in a fresh centred
  vertical stack (`LevelFailed.png` has no baked-in button rows to align to, unlike `Paused.png`).
  `Retry.png`/`Menu.png` (the old button art) are no longer referenced and have been deleted from
  disk. `LevelFailedController`'s fields were renamed to match (`retryButton`→`restartButton`,
  `menuButton`→`quitButton`, `mainMenuScreen`→`levelSelectScreen`) — Quit now returns to **Level
  Select**, not Main Menu, matching every other in-gameplay "back" action's "one step back to where
  you picked this level from" convention. `LevelCompleteScreen`/`PauseOverlay`/`ChooseCharacterScreen`
  all use `World1_Cornfield.png` as their root background now (per the 2026-07-31 mockups — see their own
  bullets above), with `LevelComplete.png`/`Paused.png` as an aspect-locked `PanelArt` child on top
  for the first two; `Wheatfield_background.png` sat unused after this (it briefly stood in for
  these before real dedicated panel art existed) until World 4 (Wheat) reused it as its own
  gameplay backdrop once it got real levels — see the note two bullets up. `matchup.png` is also
  unused — left on disk,
  not deleted — after the Matchup screen's removal (see "Removed: Matchup screen"). Because
  `landing.png`'s logo sits centred in the upper half, `MainMenuScreen/Content` (the button stack)
  was re-anchored to the bottom of the screen (`anchorMin/Max = (0.5, 0)`, `pivot = (0.5, 0)`,
  `anchoredPosition = (0, 30)`) instead of screen-center, so it no longer overlaps the art's logo.
  `Logo.png` is wired as a small top-left `LogoImage` on every 2026-07-31-mockup screen except Level
  Select (Settings, Pause, Choose Character, Level Complete) — Level Select already has its own
  top-left identity element (`CurrentWorldIndicator`) at the exact same anchor/inset, so adding a
  separate Logo there just clashed with it (see the Level Select section above). `landing.png` still bakes its
  own logo into Main Menu directly, so Main Menu has no separate `LogoImage`. `LoadingScreen
  Background.png` is still uploaded but unwired (`ChooseCharacterScreen` used it briefly before
  switching to `World1_Cornfield.png`) — there's no dedicated loading screen in the current screen
  flow for it to go to.
- **`Paused.png` is on its own aspect-locked child, not the overlay root.** `Paused.png` is a
  square (2048x2048) parchment/frame card with its 5 button rows (Resume/Swap Character/Restart/
  Settings/Quit) baked directly into the art. It used to be set as `PauseOverlay`'s own root
  `Image`, which stretches full-screen — on a real landscape aspect that non-uniformly stretched
  the square art, squashing its baked-in rows together and dragging the separately-wired button
  art (`Resume.png` etc., positioned by hand-tuned fractions) out of alignment with them.
  `Phase5ProjectBuilder.BuildPauseMenu` parents a `PanelArt` child under the root, locked to a
  1:1 aspect via `AspectRatioFitter` (`FitInParent`) so it stays centred and undistorted at any
  screen aspect. All 5 buttons sit under `PanelArt` so their fractions stay aligned with it.
  `LevelCompleteScreen` was later given the identical `PanelArt` treatment for `LevelComplete.png`
  (see its own bullet below) once it hit the same square-art-on-landscape-overlay problem.
  **The root's own `Image` is no longer a plain black dim** — per a 2026-07-31 Canva mockup it's
  now `World1_Cornfield.png` (an opaque cornfield/barn/moon backdrop), so Pause fully replaces the
  view instead of dimming the gameplay maze behind it; `LogoImage` (`Logo.png`, top-left, same
  size/inset as every other mockup-driven screen) was added to match. Choose Character and Level
  Complete got the same `World1_Cornfield.png` root + `LogoImage` treatment per their own mockups
  (same session) — see their bullets below.
- **Level Failed and Pause were both fully rebuilt again (2026-08-27), discarding everything the
  two bullets above describe** — `Paused.png`/`LevelFailed.png`'s baked-in button rows, the
  Restart/Quit and Resume/SwapCharacter/Restart/Settings/Quit button sets, all of it. Both screens
  now match new mockups exactly and share the same shape: `Bg_LevelSelect.png` background,
  `Logo.png` top-left, a small hanging wood-sign header (`LevelFailed.png`'s "TRY AGAIN!" card for
  one, the new `Pause.png` banner for the other — `Paused.png` itself is no longer referenced
  anywhere), and an identical 4-icon Play/Skip/Settings/Quit row (`Btn_play`/`Btn_skip`/
  `Btn_settings`/`Btn_quit.png`, `StandardIconButtonSize`) at the same bottom-corner positions on
  both screens. `Phase5ProjectBuilder.BuildLevelFailed`/`BuildPauseMenu` bake all of this directly
  at construction time (self-contained, same convention `MenuHubScreen`/`ShopController` use) —
  `ArtWiringBuilder` no longer wires anything for either screen.

  Skip/Settings/Quit are wired identically on both (`LevelFailedController`/`PauseMenuController`):
  Skip returns to Level Select (same "one step back" as the old single Quit button), Settings opens
  the shared `SettingsPanel` overlay, Quit returns to Level Select's **world-select** state
  specifically (`LevelSelectController.ShowWorldSelect()`) — a bigger step back than Skip. Play is
  the one deliberate difference between the two: Level Failed's Play originally restarted the level
  directly (there's nothing to resume — the run already ended) but now returns to Level Select
  instead (see the 2026-09-08 change further below), while Pause's Play still resumes gameplay
  (confirmed via direct question — the universal play/resume meaning of that icon, and, since the
  old standalone Resume button is gone, the only way left to simply un-pause).

  Level Failed also gained a real `StarDisplay` + score readout in `LevelFailed.png`'s blank
  parchment interior (always 0 filled stars — a failed run earns none — with the score earned so
  far directly BELOW the star row, the mirror of `LevelCompleteController`'s own score-above-stars
  order) — the score is read live from `ScoreManager.CurrentMazeScore` since `GameManager.
  LastLevelResult` isn't populated on a failure.

  Pause's Swap Character button is gone (no room in the 4-button mockup) — moved to Gameplay HUD
  instead (see "Screens & scene flow" below), not deleted; `ChooseCharacterScreen` itself and its
  Tab shortcut are untouched.

  **Level Failed's `PanelArt` shrunk to match its own mockup (2026-08-28)** — it used to be
  `AspectRatioFitter.FitInParent` stretched across nearly the full screen (a 40/80px inset from a
  full 0-1 anchor stretch), which rendered the "TRY AGAIN!" card almost full-height, well past how
  large the mockup actually shows it. Replaced with a fixed 600×600 square, centred
  (`anchoredPosition (0, 70)`) — no `AspectRatioFitter` needed since a literal square `sizeDelta`
  already guarantees the aspect. Sized to clear the bottom button row's top edge (110 inset + 160
  size = 270, +50 margin = 320) with room to spare. `ShelfContent`'s fractional anchors
  (`SetAnchorRect`) needed no changes — they're percentage-based against whatever `PanelArt`'s
  current size is, so stars/score still sit correctly inside the smaller card.

  **Real bug found and fixed in the same pass**: `MenuHubScreen` never deactivated itself when
  opening Settings/Shop, and — since it happened to be added to the scene after both in
  `Phase5ProjectBuilder.BuildAll`'s call order — it sat at a HIGHER sibling index under `Canvas`,
  meaning it drew (and raycast-intercepted) on top of them even once they were active. Tapping the
  SETTINGS sign visibly did nothing. Fixed generally rather than by reordering the build: every
  overlay's own `Show()` (`SettingsPanel`, `ShopController`, `CoinPurchaseScreen`,
  `CosmeticsHubScreen`, `CosmeticPurchaseScreen`, `MenuHubScreen` itself, plus two raw
  `GameObject.SetActive` call sites in `SettingsPanel` for Character Story/Policies) now calls
  `transform.SetAsLastSibling()` before activating, so each always draws above whatever's currently
  showing regardless of build/sibling order. Check this pattern first if a future overlay's tap
  silently "does nothing" while its wiring checks out.
- **Level Failed rebuilt again (2026-08-30) to a "GAME OVER" mockup — the "TRY AGAIN!" card
  (`LevelFailed.png`) + `StarDisplay`/score readout described just above are gone entirely.** The
  new mockup shows only a wood-sign "GAME OVER" banner and 3 buttons, no stars/score at all.
  `GameOver.png` landed twice this session: first as bare yellow text with no frame (transparent
  background), which `Phase5ProjectBuilder` wrapped in a plain layered `PlaceholderSprite`
  composition (gold border + parchment rect, same convention `CharacterStoryScreen`'s intro box
  uses) as a stand-in frame; the artist then replaced the file in place with a real framed hanging
  sign (666×375, same template/size as `Pause.png`/`Leaderboard.png` — rope-tied corners, parchment
  insert, "GAME OVER" baked directly on) — the placeholder composition was removed and replaced
  with this single real image (`GameOverSign`, centred at `(0, 90)`, 700×394 preserving its real
  aspect).

  Buttons went from 4 (Play/Skip/Settings/Quit) to 3, matching the mockup exactly: Play (originally
  restarted the level directly — see the 2026-09-08 change below), Settings (unchanged), and
  **Home** — the old Quit button, same `QuitToLevelSelect`+`ShowWorldSelect` behaviour, just
  re-iconed to `Btn_home.png` and renamed (`LevelFailedController.homeButton`/`GoHome()`, was
  `quitButton`/`QuitToWorldSelect()`) to match the mockup's house icon. The standalone Skip button
  is gone — no 4th icon in this mockup, and no equivalent behaviour was requested.

  **Play changed to return to Level Select instead of restarting directly (2026-09-08), per direct
  feedback** ("btn_play goes straight back into gameplay level that was just played - but it
  should go back to select level"). `LevelFailedController.Play()` no longer calls
  `GameManager.LoadLevel`/shows `gameplayScreen` — it now calls `LevelSelectController.
  OpenLevelSelectForLevel(_levelIndex)` (the same call `LevelCompleteController`'s own Play button
  uses to jump straight to a specific world's tile grid) for the level that was just failed, then
  `SceneTransitionManager.ShowOnly(levelSelectScreen)` — so the player lands on that level's tile
  grid and can choose to retry it or pick something else, rather than being dropped straight back
  into another attempt with no choice. `LevelFailedController.gameplayScreen` (now unused) was
  removed from the script and from `Phase5ProjectBuilder.WireCrossReferences`'s `SetRefs` call for
  this controller.
- **`GameOver.png` and `Pause.png` both dropped their frame/background art entirely (2026-08-31)**
  — the artist replaced both files in place with bare, transparent-background lettering (no
  wood-sign frame, no parchment insert), so both are now rendered as plain `Image`s with no
  backboard/frame composited behind them at all — nothing in `BuildLevelFailed`/`BuildPauseMenu`
  ever added one separately, so this needed no code changes beyond resizing. Sized off one shared
  `HeaderBannerHeight` (130) constant — width computed per-sprite from each PNG's own real aspect
  (`GameOver.png` ~4.80:1, `Pause.png` ~3.37:1) — so the two now-bare banners read at a consistent
  visual scale despite their differing proportions, rather than each screen's own hand-picked box
  size (700×394 / 560×315) that assumed the old framed art's near-1.78:1 shape.

  A purely decorative **"Insert Coin" row** was also added directly beneath `GameOverSign` on Level
  Failed — `InsertCoin.png` (500×85 text, no gameplay/purchase hookup) at 70px tall (smaller than
  `GameOver.png`'s 130, per direct request) plus a `Coin_UI.png` icon (70×70) beside it, both
  manually laid out and centred as a pair (no `LayoutGroup`, matching this method's existing
  fixed-anchor convention).
- **Settings is a 2x3 grid of whole-plaque toggle cells, not a vertical stack of rows.** Rebuilt to
  a 2026-07-31 Canva mockup: root background is `Bg_LevelSelect.png` (moon/windmill/barn — see the
  Level Select bullet below for where else this art is used), `Logo.png` top-left, `SettingsSign.png`
  as the header (replacing the old TMP "SETTINGS" text), a round `Btn_home.png` back button
  bottom-right (`CreateRoundBackButton` — see its own bullet below), and a `GridLayoutGroup` of
  `Btn_plaque.png` cells (Music/SFX/Vibration/Left-Handed/Language filled, the grid's 6th cell left
  empty). Each cell **is** its Toggle (`Phase5ProjectBuilder.CreateTogglePlaqueCell` — `Toggle` and
  `Image` on the same GameObject, `targetGraphic` = its own `Image`), not a separate small checkbox
  floating on top of a plaque — the whole cell is the tap target. Plaques were later enlarged 2x
  (`grid.cellSize` `210x60` → `420x120`, `spacing` `24x20` → `48x40`) per feedback that they read as
  too small — but each label's own text box is pinned at the **original** `210x60` size, centred
  inside the now-bigger cell, rather than stretched to fill it; the ask was "scale the plaque only,"
  and a stretched auto-sizing label would have grown the font along with the artwork. Music/SFX volume sliders were
  dropped entirely (a grid cell isn't large enough to host both a tap target and a drag target
  cleanly) — Music/SFX are now simple mute toggles like Vibration/Left-Handed; `SaveManager.
  MusicVolume`/`SfxVolume` still exist for whenever a volume control gets a dedicated slot again,
  only the in-panel UI for it is gone. Restore Progress/Reset Progress (and their confirm
  sub-panel) were removed entirely per the same pass — Restore was Phase 6/cloud-save scope with
  no real action, and Reset's confirm sub-panel went with it. Settings text uses the same
  `Bangers SDF` cartoon font Gameplay HUD's score/timer use (`ArtWiringBuilder.WireSettingsFont`),
  not TMP's default `LiberationSans SDF`.
- **Round back buttons vs. the generic bottom-left one.** Every screen with a back button used to
  use `Phase5ProjectBuilder.CreateGenericBackButton` (rectangular `Btn_back.png`, bottom-left,
  160x160, safe-area inset). Settings, Level Select, and Choose Character now each have their own
  Canva mockup that places a round icon there instead — `CreateRoundBackButton(screenRoot,
  bottomRight)` builds that variant (`Btn_home.png`, 160x160, same inset, either bottom-right
  [Settings, Level Select] or bottom-left [Choose Character, whose mockup's triangle/mountain icon
  has no matching uploaded asset — substituted with `Btn_home.png` for consistency with the other
  two rather than left unwired]). Character Roster and Leaderboards remain the only
  `CreateGenericBackButton` users left.
- **Level Select** — root background is `Bg_LevelSelect.png` (moon top-right, windmill bottom-
  right, barn bottom-left, rolling hills — also reused as-is for `SettingsOverlay`, see above).
  `Header` has no background art at all (`Color.clear`) — it's just a layout strip for
  `TitleImage`/`StarCounter`, so the night sky shows straight through; `Header_LevelSelect.png`
  (a constant that used to point at a file which was never actually uploaded) was removed rather
  than kept as a dead reference. `TitleImage`'s word-art is now state-driven, not a single static
  sprite — `WorldUnlocked.png` ("World Unlocked") on the world-select carousel, `SelectLevelSign.png`
  ("SELECT LEVEL") once a world's tile grid is showing (see the "Level Select's header" bullet
  under "Settings/Shop/Legal navigation reorg" above for the 2026-08-31 state-driven rework). The 4 world badges (`CornfieldSign`/`VegetablePatchSign`/`OrchardSign`/
  `WheatfieldSign.png` — note `CornfieldSign.png`'s on-disk filename has a lowercase "f", unlike
  the other three, since `AssetDatabase.LoadAssetAtPath` is case-sensitive regardless of the OS
  filesystem) are wired straight onto `LevelSelectController.worldSignSprites` — see the "Level
  Select" architecture section above for how the carousel/tile-grid consume them. The tile grid is
  4 columns (was 5) to match the same mockup. `Divider_WorldBanner.png` is now only used by the
  kept-but-unlinked `WorldDivider` prefab (see the Level Select architecture section) — it's no
  longer the world badges' background, since the `*Sign.png` files already bake in the full badge
  art (shield + rope + name text) with nothing separate needed on top.
- **Level Complete is stars + score only, not a full breakdown.** Root is `World1_Cornfield.png` +
  `Logo.png` top-left (same as Pause/Choose Character; inset widened 40→100 to clear the yellow
  safe-area guide, matching the fix already applied elsewhere), `LevelComplete.png` is an
  aspect-locked `PanelArt` child (same square-art-on-landscape-overlay fix Pause already had). The
  score text + star row (`ShelfContent`, a vertical group) live in the card art's actual blank
  middle area — not the low band near the horseshoe/star-rating frame decoration, which is where
  an earlier pass placed them by mistake (band was 0.06–0.30 up the card, overlapping that
  decoration; moved to 0.28–0.56, centred in the genuinely blank zone). Score font enlarged twice
  (34→52→66pt) after repeated feedback that it read as too small/low — see the "Score breakdown
  categories" note above for what got dropped from display (not from the underlying computation).
  **Score renders ABOVE the real `StarDisplay` row, not below it** — the vertical group order was
  originally Stars-then-Score, which put the real (interactive-fill) star row directly beneath the
  3 decorative stars already baked into `LevelComplete.png` just under its "LEVEL COMPLETE!"
  banner, reading as two overlapping/clashing star rows. Swapping the order so score sits closest
  to the baked stars, with the real stars below it, reads as two clearly separate elements instead.
  A single `Btn_skip.png` button (Level Select) briefly replaced the old Replay/Next Level/Home
  row, then was itself replaced by a 3-button Play/Home/Settings row, which was later **split**:
  Play now stands alone bottom-left (`AnchorBottomLeft`, matching the safe-area inset every other
  screen's back button uses), Home/Settings stay paired in a bottom-right `ActionButtons` group —
  both rows share the same 110px bottom inset (they'd drifted to 110 vs 70 when Play's own inset
  was deepened for safe-area clearance without the change being carried over to `ActionButtons`,
  leaving the two rows visibly misaligned) — see `LevelCompleteController`'s doc comment for what
  each does:
  - **Play** — calls `LevelSelectController.OpenLevelSelectForLevel(nextLevelIndex)` then shows
    Level Select, jumping straight to the tile grid for the world containing the level that was
    just unlocked (the same reveal animation a normal world-badge tap uses), rather than landing on
    world select and making the player navigate there. This is what actually exercises the unlock
    chain end to end after finishing a level.
  - **Home** — shows Level Select with no pending target, landing on world select as usual.
  - **Settings** — opens the shared `SettingsPanel` overlay (same as Main Menu/Pause).

  **Gotcha hit when Play was split out of `ActionButtons`:** `ArtWiringBuilder.WireButtons` still
  targeted the old path `LevelCompleteScreen/ActionButtons/PlayButton` — since `SetImageSprite`
  fails silently (just a console warning) rather than throwing, Play kept rendering as its
  placeholder solid-color square with no error surfaced anywhere obvious. Fixed by updating the
  path to `LevelCompleteScreen/PlayButton`; worth checking for this same silent-path-mismatch
  pattern any time a button gets reparented.
  The star row itself was a "brown boxes" bug caught in a screenshot review: `StarDisplay` used to
  tint a `CreateImage`-baked solid-color square via its own `.color`, double-applying color (0.35
  grey × gold ≈ dark olive, not clean gold). Fixed by giving `StarDisplay` real
  `ScoreStar.png`/`ClearStar.png` sprites (`filledStarSprite`/`emptyStarSprite`, wired by
  `ArtWiringBuilder.WireLevelCompleteStars`) with a procedural `PlaceholderSprite.GetStar()`
  (white, star-shaped alpha) fallback if that art's ever missing — `UIBuilderHelpers.
  CreateStarDisplay` builds each star Image directly now instead of going through `CreateImage`,
  for the same double-tint reason.
- **New Character Unlock overlay was fully rebuilt** to a Canva mockup — full-screen
  `World1_Cornfield.png` backdrop, `Logo.png` top-left, a `NewCharacter.png` wood-sign banner
  top-centre (a shared "New Character" banner reused for every animal, replacing an earlier generic
  `unlocked.png` placeholder), and the character's own `selectCardArt` (the same per-character
  framed card `ChooseCharacterScreen` uses, e.g. `Percy_Pig.png`) large and centred. That art
  already has the character's name baked in (confirmed by opening the file directly — the frame,
  portrait circle, *and* a "Percy" nameplate are all one image), so this screen needs no separate
  name/title/stats text at all — the old version's `bannerText`/`titleText`/`statsText`/
  `goldenParticlesPlaceholder` fields and their GameObjects are gone entirely, not just hidden.
  **Dismisses on tap now, not a fixed auto-dismiss timer** — `autoDismissSeconds` was replaced by a
  `tapButton` (a full-screen invisible `Button` on the overlay root, same convention
  `NewWorldUnlockScreen`'s own tap-gate already used) per feedback that a timed fade-out didn't give
  the player enough time to actually look at the reveal. **The card's own size was silently broken
  from the moment this screen shipped**: it's built via `CreateImage`, whose width/height arguments
  only set a `LayoutElement.preferredWidth/Height` — meaningless on `unlockRoot`, a plain
  `CreatePanel` with no `LayoutGroup` to read that hint, so the card's real `RectTransform.
  sizeDelta` silently stayed at Unity's default 100x100 no matter what size was requested (an
  earlier "550→850, it read as too small" resize pass changed nothing on screen for exactly this
  reason). Now explicitly set to 340x360, stretched-to-fill (not `preserveAspect`) to match
  `ChooseCharacterScreen`'s own `CardArt` exactly — this reused the same underlying bug/fix pattern
  found on `NewWorldUnlockScreen`'s badge, see that screen's own bullet further down. The card still
  fades+scales in on reveal (`cardRevealStartScale` 0.4→1, same "pop into view" convention
  `CharacterSelectCard`'s selection animation uses) — an even earlier
  version of this reveal used a Y-axis RectTransform rotation ("card flip"), which read as broken
  rather than 3D: this Canvas renders in `RenderMode.ScreenSpaceOverlay` (no perspective camera at
  all), so a rotated RectTransform is drawn via a flat orthographic squash with zero depth cue —
  for most of the rotation sweep the card was a razor-thin, unreadable sliver overlapping
  neighbouring UI. Scale has no equivalent degenerate mid-state.
- **Confetti added (2026-09-10, `Scripts/UI/ConfettiBurst.cs`)** — a `ConfettiBurst` component (a
  code-driven UI-canvas particle burst: dozens of small coloured squares/streamers rain down from
  the top of the screen, spinning and arcing under simple constant gravity, fading near the end of
  their life — same "procedural placeholder burst" convention `PelletCollectBurst` already uses for
  world-space VFX, just built from RectTransform/Image instead since it needs to layer on top of a
  UI screen) fires the instant the card reveal starts, landing alongside the pop-in animation above
  rather than waiting for it to finish. Parented last-sibling so it draws over everything else on
  the overlay.
  **Retimed and enlarged (2026-09-11) per direct feedback ("it currently fires so quickly its over
  before the character card is seen — perhaps slow it down as well — create more").** Firing at
  `t=0` meant the burst's own short life was already ticking down while the card was still nearly
  invisible (alpha only ~24% by `t=0.15s` under the reveal's `*1.6` fade-in curve).
  `NewCharacterUnlockScreen.FireConfettiDelayed` now waits `ConfettiRevealDelaySeconds` (0.15s,
  unscaled, in its own parallel coroutine so it never delays the card's own reveal start) before
  calling `confettiBurst.Burst(ConfettiParticleCount, ConfettiDurationSeconds)` — 110 pieces over
  3.5s, up from `Burst()`'s own defaults (70/2s) — so the burst lands once the card is actually
  visible and stays on screen well past the card settling instead of racing to finish during the
  reveal.
- **Device-frame screenshot review pass (2026-08-01)**, following up on the 2026-07-31 mockups
  above with actual on-device sizing/positioning corrections, screen by screen:
  - **Settings** — title banner enlarged (~1.23x, `TitleImage`) but kept at its original top
    position; the 2x3 plaque grid shrunk (cells 420x150 → 210x60) with larger auto-sizing label
    text (20–56pt) so longer labels ("Left-Handed") still fit; `Logo`/`Btn_home` insets widened
    (40→100) to clear the yellow safe-area guide. `TMP_Dropdown.template` was never assigned on
    the Language cell, throwing on tap — `Phase5ProjectBuilder.CreateDropdownTemplate` builds the
    minimal required Template/Viewport/Content/Item hierarchy now.
  - **Level Select (world-select state)** — all 4 world badges are now always instantiated
    (`ShowWorldSelect`, previously skipped locked ones entirely); a locked badge gets
    `LevelSelectController.LockedWorldTint` (grey) and `Button.interactable = false` instead of
    being omitted. Badge size ~2.6x (340x360 → 897x950, `itemSpacing` scaled to match), carousel
    container re-centred to the screen's true vertical midpoint (symmetric 200px top/bottom
    margin, was an asymmetric -100 offset). `TitleImage` moved off the `Header` strip onto the
    screen root directly (matching Settings' title treatment) — remember this if adding new
    `Find("LevelSelectScreen/Header/...")` lookups, the title is no longer under `Header`.
  - **Level Select (tile-grid state)** — tile spacing widened (20→45px, cell size unchanged per
    explicit "don't resize the tiles" instruction) inside the same already-scrollable
    `ScrollRect`/`ContentSizeFitter`. `CurrentWorldIndicator` enlarged (220→340) and inset further
    from the corner. `BackButton` now toggles between `Btn_home` (world-select — leaves the
    screen) and `Btn_back` (a world's tiles showing — `OnBackButtonClicked` calls
    `ShowWorldSelect()` instead, going back one step rather than exiting) via
    `LevelSelectController.SetBackButtonSprite`. `StarCounter` (the "0 ★" that read as a stray
    clipped number top-right) and each tile's level-number text overlay (redundant with the tile
    art's own "?"/lock icon) were both removed outright, not just hidden.
  - **Pause** — `Logo` inset widened (40→100); all 5 button rects (Resume/Swap/Restart/Settings/
    Quit) widened slightly (~0.015 horiz/~0.004 vert as anchor fractions) so the button art fully
    covers Paused.png's baked-in row shapes instead of leaving a sliver visible. Quit now goes to
    Level Select, not Main Menu — `GameManager.QuitToMainMenu()` renamed to `QuitToLevelSelect()`
    (sets the previously-unused `GameState.LevelSelect` instead of `GameState.MainMenu`),
    `PauseMenuController` holds a `levelSelectScreen` reference instead of `mainMenuScreen`.
    A later pass confirmed Resume/Swap/Restart/Settings were correctly aligned and left them alone;
    only Quit was nudged down another ~0.01 (its own anchor fractions only) per feedback that it
    alone was sitting slightly high of its row.
  - **Character portrait + Pause button cluster** (Gameplay HUD) — `clusterInsetX` reduced
    (130→90) per feedback that the stack sat too far in from the corner/safe-area edge. In a later
    pass this cluster and the directional pad swapped screen sides entirely — cluster now
    bottom-right (`AnchorBottomRight`, `clusterInsetX` negative since that anchor's pivot sits at
    the parent's right edge — positive would push it further right/off-screen, same convention
    `CreateRoundBackButton` uses), D-pad now bottom-left (`AnchorBottomLeft`, positive
    `dpadInsetX`). The D-pad's own up/down/left/right sub-offsets from its centre point didn't need
    to change sign — those are plain screen-space deltas independent of which edge the centre point
    itself is anchored to. **Its overall footprint was later shrunk again** (`dpadSpacing` 100→70,
    `dpadButtonSize` 110→90) per feedback that it still overlapped playable maze tiles on some
    device aspects — the maze's own rendered area fills nearly the entire device safe-area guide on
    some aspects (see "Camera" earlier), so shrinking the D-pad's own footprint is the only lever
    available to reduce overlap without changing camera zoom/backdrop sizing; some overlap on
    certain aspects may remain a known limitation rather than something fully solvable this way.
  - **Enlarged again 2026-09-14** (`dpadButtonSize` 90→98, `dpadSpacing` 70→82, `dpadInsetX`/
    `dpadInsetY` both grown by the same +12 as spacing) per direct feedback the buttons should
    better match a thumb, with "some space" confirmed available. Spacing was grown more than
    button size specifically to shrink (not just preserve) the corner overlap between adjacent
    arms — at 90/70 they overlapped by 20 units at each corner; at 98/82 that drops to 16. Insets
    grew by exactly the same amount as spacing so the *inner* corner clearance (nearest the
    physical screen edge) is unchanged from before; only the outer, maze-facing reach grows
    (~+11%) — kept well clear of the earlier 110/100 configuration this section's own shrink was
    reacting to. See `DirectionalPadController`'s own real bug fix above (the keyboard-sync issue)
    if a future "D-pad doesn't work" report turns out not to be a sizing/overlap problem at all.
  - **Enlarged again 2026-09-14, second pass, from a real iPhone 11 playtest (see
    `project_testing_device`/`dpad_keyboard_sync_bug` memories)** — the 98/82 configuration above
    still read as too small on the real device. `dpadButtonSize` jumped straight to
    `StandardIconButtonSize` (160, matching Pause/Main Menu Play&Settings/every icon-button family
    in this project) per direct instruction ("resize to the same size as the buttons on pause,
    landing page etc"). `dpadSpacing` was first set equal to `dpadButtonSize` (160/160), reasoned
    (wrongly — see the third pass below) as "no overlap at all, genuine daylight between arms" from
    the bounding-box math. **Pause moved to its own dedicated gap above Up**
    (`pauseAboveDpadGap` = 110, replacing the shared `clusterSpacing` = 30 it used before) per direct
    feedback ("I accidentally kept hitting it when wanting to hit the up direction") — Pause still
    automatically matches the D-pad's own size since it's sized off `dpadButtonSize` directly. **The
    ability icon was separately enlarged too** (`abilityButtonSize` 180→220, in the right-side
    cluster below) per the same playtest ("enlarge it without encroaching on surrounding areas") —
    safe with respect to the earlier 210→180 shrink's own reasoning (that was about right-edge
    crowding; this button's `AnchorBottomRight` pivot means growing it only extends further up/left
    from its fixed corner, never further right toward the safe-area edge). This first version of the
    enlargement mistakenly also grew Swap Character/Locker, since both used to share
    `abilityButtonSize` directly for their own box size — see the third pass below for the fix.

  - **Corrected 2026-09-14, third pass, from a second device screenshot** ("we got that wrong -
    review again bring the buttons closer, almost touching - then you increased the other icons as
    well - only the ability needed to be re sized, both are overlaying the counters"). Two real,
    independent mistakes in the second pass above:
    1. **`dpadSpacing = dpadButtonSize` did NOT produce "no overlap" visually** — it produced a
       clearly visible GAP between every arm. Each button is only offset along ONE axis from the
       shared centre (Up is `(0,+spacing)`, Left is `(-spacing,0)`, etc.), so two adjacent arms
       (e.g. Up/Left) are DIAGONAL neighbours whose square bounding boxes only share a single point
       when `spacing == buttonSize` — the round button art inside each square never gets anywhere
       near its neighbour's art at that ratio, regardless of the boxes technically touching.
       `dpadSpacing` dropped to 100 (well below `buttonSize` = 160) so the boxes genuinely overlap
       (`overlap = buttonSize - spacing` = 60, on both axes at once for a diagonal pair) and the
       visible art reads as close/almost touching, per the direct request. Insets recomputed to keep
       the same inner (screen-edge-facing) clearance every earlier pass preserved
       (`insetX-spacing=45`, `insetY-spacing=70`): `dpadInsetX`=145, `dpadInsetY`=170.
    2. **Swap Character and Locker should never have grown with the ability icon** — they're
       unrelated buttons that happened to share the same `abilityButtonSize` constant for their own
       box size purely by coincidence of earlier code, not because they were meant to scale
       together. Growing all three pushed the whole right-side stack tall enough for Locker
       (topmost) to visibly overlap `CoinBalanceDisplay` in the top-right corner — the "both are
       overlaying the counters" report. Fixed by giving Swap Character/Locker their own
       `clusterIconSize` (180, their pre-enlargement value), independent of `abilityButtonSize` —
       only the ability/portrait button itself uses the bigger size now. Their stacking offsets
       (`swapBottomY`/`lockerBottomY`) are computed from each button's own real height instead of
       assuming every entry in the stack is the same size, so this can't silently happen again if
       either size is retuned independently later.

    Both still first-pass values reasoned from the math above only, not visually confirmed
    on-device this session (no Editor/device access when made) — nudge further if either still
    over- or under-shoots on iPhone 11.

  - **Fourth pass, from a third device screenshot** ("almost there; i think space out slightly so
    the edges touch; move the whole Dpad to the left so it is off the maze; it may be worth making
    it slightly smaller, if it is slightly over the yellow border i think we would be fine on the
    mobile; on the other side re-align the icons underneath each other and drop slightly
    downward"). Three more corrections, all from the same screenshot:
    1. **D-pad overlapped MORE than wanted** at `dpadSpacing`=100 — raised to 120 (overlap now 20,
       a light touch rather than the earlier 60-unit overlap).
    2. **The diamond was still sitting on top of the maze** — `dpadInsetX` pulled in hard, 145→70,
       moving the whole D-pad toward the screen's left edge and off the board. Per direct
       instruction that crossing the yellow safe-area guide slightly is acceptable on mobile,
       `dpadButtonSize` was also shrunk a bit (160→140) to help it clear the board without an even
       more extreme inset. `dpadInsetY` kept at the same relative clearance from `dpadSpacing`
       established by the very first 98/82 pass (`insetY-spacing=70`): 120+70=190.
    3. **Swap Character/Locker still weren't centred under the ability icon** — a real bug: both
       reused `abilityInsetX` directly for their own right edge, which right-edge-aligns them with
       the wider ability icon rather than centre-aligning them (`AnchorBottomRight`'s offset is a
       box's own right edge, so two differently-sized boxes sharing one offset have different
       centres — the narrower `clusterIconSize` boxes sat `(abilityButtonSize-clusterIconSize)/2` =
       20 units right of the ability icon's own centre). Fixed with a dedicated
       `clusterIconInsetX = abilityInsetX - (abilityButtonSize-clusterIconSize)/2`, so all three
       genuinely share one vertical centreline regardless of either size changing again later.
       Separately, `clusterInsetY` (the whole right-side stack's shared vertical baseline — WatchAd
       → ability icon → Swap Character → Locker all key off it via `abilityBottomY`) dropped 50→25
       per "drop slightly downward," moving the whole stack down together in one place.

    All still first-pass values, not visually confirmed on-device this session — nudge
    `dpadInsetX` further left (or `dpadButtonSize` down again) if the diamond still touches the
    board, and `dpadSpacing` if the touch reads as too light or too heavy an overlap.

  - **Fifth pass, from a fourth device screenshot — confirmed both fixes above landed correctly**
    (D-pad clear of the maze, ability cluster centred/dropped) **and asked for one small further
    nudge**: "bring the buttons slightly closer together; the corners can slightly touch. the rest
    is fine." Only `dpadSpacing` moved, 120→110 (overlap now 30, up from the earlier 20-unit light
    touch) — `dpadButtonSize`/`dpadInsetX` left untouched since size/position were explicitly
    confirmed correct this round. `dpadInsetY` kept at the same relative clearance from
    `dpadSpacing` every pass has preserved (`insetY-spacing=70`): 110+70=180.

  - **Android-only nudge (2026-09-20).** On the Android test phone (Honor, 1612x720 landscape) the
    shared layout clipped the Left button: `dpadInsetX` 70 minus `dpadSpacing` 110 puts its left
    edge at -40 canvas units. The iOS layout is correct as-is, so the shared `dpadInsetX` stays 70
    and the offset is applied at runtime under `#if UNITY_ANDROID`:
    `DirectionalPadController.ApplyAndroidShift` (shift = `AndroidShiftRight`, 55) is called from
    `DirectionalPadController.Awake` for the four D-pad buttons and from `GameplayHUD.Awake` for
    Pause (Pause is positioned relative to the Up button, so it moves with the pad). No
    `Phase5ProjectBuilder.BuildAll` needed. **Overlap with the maze was checked by calculation only,
    not on a device** (the screenshot came out black): the maze's left edge is ~352px (tile =
    0.105 x 720 = 75.6px, 12 tiles, centred), the Right button's right edge is
    (70+55+110+140) x 0.748 canvas scale = ~280px, plus up to a 64px notch inset on the left if the
    phone's cutout is on that side (=344px, ~8px clear). 55 was chosen over 70, which left ~4px in
    that worst case. Re-check on a real screenshot; lower `AndroidShiftRight` if it touches the board.

  - **Real bug found the same session, in `DirectionalPadController.cs` — distinct from the
    keyboard-sync bug above (that one made the D-pad never move the character at all; this is the
    opposite, a direction getting stuck ON).** Reported live: Percy kept moving right with nothing
    touching the screen, resolved only once a swipe overrode `CurrentHeldDirection` directly
    (`SetSwipeDirection` bypasses `HeldStack` entirely). Root cause is almost certainly a missed
    `PointerUp`/`PointerExit` callback for a specific touch — a known intermittent gotcha on real
    iOS devices (a fast lift, or an OS-level gesture briefly stealing/cancelling the touch, can mean
    uGUI's `EventSystem` never delivers the matching release event). Fixed with a per-frame
    watchdog (`DirectionalPadController.Update`, tracking its own `_heldDirections`): if the pad
    still believes a direction is held but no pointer (mouse or any touch) is actually pressed
    anywhere on screen, it force-releases it — a safety net on top of the event-based release, not
    a replacement for it.
  - **Choose Character** — found and fixed the actual bug behind a large yellow block covering the
    active/centred card: `ActiveHighlight` was a *child* of the same GameObject holding the card's
    own `Image` — in uGUI a child always renders in front of its own parent's Image regardless of
    sibling order, so the highlight (larger, 85%-opaque gold) always drew on top of, not behind,
    the card art. Fixed by moving the card art onto its own child (`CardArt`), leaving the root
    Image invisible/raycast-only, so `ActiveHighlight` (added first) genuinely sat behind it —
    **`ActiveHighlight` was later removed entirely** per further feedback that a yellow background
    behind the active card was still distracting even correctly layered; `CharacterSelectCard.
    activeHighlight` is left unassigned (null-safe) rather than stripped from the script.
    `itemSpacing` tightened twice (380→300→220, per-instance override, same pattern as Level
    Select's world carousel) and the carousel now moves on a circular arc, not a flat line (see
    `CardCarouselController`'s own section above) — `arcRadius` overridden to `900` (vs. Level
    Select's `2800` default) so the curve reads clearly at these smaller cards' scale. Back button
    inset nudged from `60` (was `100`) — the mockup sits this further left than the generic
    bottom-left inset other screens use. Locked characters now grey-tint (`CharacterSelectCard.
    LockedTint`, matching `LevelSelectController.LockedWorldTint`) in addition to the existing
    "LOCKED" label. Back button icon changed `Btn_home`→`Btn_back` (it returns to Pause, not a
    "home" destination). Selecting a character now auto-resumes gameplay directly
    (`GameManager.ResumeGame()`) instead of landing back on the Pause menu — the Back button still
    correctly returns to Pause (`ChooseCharacterScreen.Close()` reactivates `pauseMenuScreen` only
    if `GameManager.CurrentState == GameState.Paused`).

    **Back button moved bottom-left → bottom-right (2026-08-28)** to match every other screen in
    this family (Settings/Level Select/Shop/Cosmetics/etc. all use `CreateRoundBackButton`'s
    default bottom-right corner) — this screen had been the one deliberate bottom-left outlier
    since its original 2026-07-31 mockup. Carousel container also re-centred to true screen-
    vertical-middle (`CardContainer.anchoredPosition` `(0, -20)` → `(0, 0)`) per a device screenshot
    showing the cards sitting visibly low against the backdrop.
  - **Re-centred again (2026-08-29)** — `(0, 0)` still read as off-centre in practice, for two
    compounding reasons: (1) `CardCarouselController`'s arc dip is one-directional
    (`y = -arcRadius*(1-cos(angle))` — every off-centre card sags DOWN, never up, so the row's
    actual visual mass sits below the centred card's own y), and (2) with 8 cards and an odd
    centred index, the fan of visible cards trails further off-frame to one side than the other,
    reading as left-clipped with a gap on the right. Nudged to `(50, 20)` to compensate —
    first-pass, no visual Editor access this session, expect to nudge further if it still reads off.
  - **`CreateRoundBackButton` had a sign bug**, found while fixing the above: its `bottomRight`
    branch reused `AnchorBottomLeft`'s positive-X-is-inward offset convention, but for a
    right-pivoted anchor a *positive* X pushes the element further right/off-screen — negative X
    moves it inward. This left `Btn_home` (Settings/Level Select), `WorldMapScreen/HomeButton`
    (World Map itself is since removed — see "Removed: World Map screen"), and
    `LevelCompleteScreen/SkipButton` all mostly clipped off the right edge (only ~60 of 160px
    on-screen). Fixed at all three call sites; `CreateRoundBackButton`'s `bottomRight` inset is now
    `-150` (a bit more breathing room than a bare sign-fix `-100` would give).
  - **Landing music no longer cuts to silence when Play is tapped.** `MainMenuController.OnDisable`
    used to call `AudioManager.StopMusic()` unconditionally — since Play now opens Level Select
    (not gameplay directly), this left Level Select browsing with no music at all until a level
    was actually chosen. `OnDisable` no longer stops music; the landing track keeps playing until
    `GameManager.LoadLevel`'s own `ResumeBackgroundMusic()` crossfade takes over.
  - **Cluck/Bessie walk-frame wiring corrected** against the actual uploaded art (`ArtWiringBuilder.
    WireCluck`/`WireBessie`): Cluck's Up/Down/Right directions and her idle pose all use
    `Cluck_back.png`, with `Cluck_LeftWalk.png` as Left1 only (no dedicated Up/Right art exists
    yet). Bessie's Right-walk frame order was reversed (`right2` plays first, then `right`) — every
    other Bessie mapping already matched.
- **Maze wall/ground/warp-tunnel tiles** — `Wall_CornField`/`Ground_CornField`/`WarpTunnel`
  prefabs (each instantiated per-cell by `TileMapRenderer` at scale `TileMapRenderer.CellSize`,
  same convention crops/pellets already used) now use `CornTiles.png`/`FloorTile.png`/
  `WarpTile.png` respectively instead of `PlaceholderSprite` colour squares — each uploaded file is
  a single complete tile image, not a tileset, so no atlas-slicing was needed.
- **Card frames** — `Card.png` wired onto the `RosterCard` prefab's root `Image`. The New Character
  Unlock screen no longer has a generic card frame of its own to wire — see its own rebuilt-screen
  bullet further down.
- **Character/robot portrait sprites** — `CharacterData.portraitSprite`/`RobotData.portraitSprite`
  (fields that existed since Phase 4/3 but were never populated) now get each character/robot's
  front sprite, wired alongside their walk-cycle/directional art in
  `ArtWiringBuilder.SetWalkFrames`/`WireCluck`/`WireHarvester`/`WireNewRobots` (via the new
  `SetRobotPortrait` helper). `GameplayHUD.RefreshPortrait` reads `CharacterData.portraitSprite`
  (via `DataManager.GetCharacterData(CharacterManager.Instance.ActiveCharacter)`) instead of just
  tinting the placeholder square with the active character's `SpriteRenderer.color` — the old
  version left a plain gold placeholder block on screen even after portrait art existed, since
  color tinting was never going to substitute for an actual portrait sprite. (The Matchup screen
  was an earlier consumer of these fields too, before its removal — see "Removed: Matchup screen".)
- **Ability icons** (2026-08-21, Horace added 2026-09-08) — `CharacterData.abilityIconSprite`, a
  field wired from per-character `{Name}_ability.png` files (`Sprites/UI/`) via `ArtWiringBuilder.
  WireAbilityIcons` — all 8 characters now have one (`Horace_ability.png`, a wood-sign thumbs-up
  portrait, was the last to land). `GameplayHUD`'s on-screen ability button shows this instead of
  the plain portrait now (see the Gameplay HUD bullet under "Screens & scene flow" for the runtime
  side).
- **Buttons** — `Btn_play/pause/settings/quit/home/skip/back/plaque` wired onto their matching
  buttons across every screen (Main Menu, Gameplay HUD, Pause, Settings, Level Select,
  Store, Level Complete/Failed, Roster, Leaderboards) via `ArtWiringBuilder.WireButtons` —
  buttons with no specific icon art (Restart, Replay, Retry, Store, Leaderboards, Roster, Daily
  Challenge) share the generic `Btn_plaque.png` background. `Btn_nosound.png`
  is wired now too, as `GameplayHUD`'s `soundOffSprite` (paired with `Btn_music.png` as
  `soundOnSprite`) — the HUD's new `SoundButton` is the first place either sprite swaps at
  runtime; Settings' Music/SFX toggles don't use `Btn_music.png`/`Btn_nosound.png` at all anymore
  — see the Settings grid bullet above, each toggle's own `Btn_plaque.png` cell is the whole tap
  target, with no separate checkbox/checkmark icon on top.
- **App icon** — set as the Unity Player Settings icon (`PlayerSettings.SetIconsForTargetGroup`,
  Standalone + the default/`Unknown` group) — a project-settings change, not a scene/prefab one.
  Swapped 2026-08-30 from the original `AppIcon.png` (a plain Cluck/"ARCADE" square) to
  `FFArcade_Icon.png` (Cluck + Bessie, full "FARM FURY ARCADE" wordmark) — both square, both
  already the right shape for an app icon; `AppIcon.png` is left on disk, unreferenced.
  **`FFArcade_Icon.png` re-exported at proper resolution (2026-09-13)** — was still 500x500 despite
  the App Store requiring a flat 1024x1024 icon with no alpha channel; a new 1024x1024 `AppIcon.png`
  was dropped in (with an alpha channel, which Apple also rejects — sampling confirmed no baked-in
  rounded corners, just a stray non-255 alpha across most pixels, so flattening was a safe no-visible
  -change operation) and copied into `FFArcade_Icon.png` — the actual file `ArtWiringBuilder.
  WireAppIcon` wires into Player Settings — at the same 1024x1024/no-alpha spec, keeping the
  existing code path untouched. `ArtWiringBuilder.WireAppIconOnly()` (`Farm Fury Arcade > Wire App
  Icon Only`) is a narrow entry point added the same day so re-applying just the icon never needs
  the full `WireAll`/`BuildAll` pass. Android's own icon pipeline (a 512x512 Play Store listing icon
  + 432x432 adaptive-icon layers, `PlayerSettings.SetIconsForTargetGroup(BuildTargetGroup.Android,
  ...)`) is a separate, still-unbuilt gap — `WireAppIcon` only ever touched Standalone/`Unknown`.
- **Shop icon** — `Shop.png`, historically a Main Menu button (as this bullet originally described)
  — relocated several times since; as of the 2026-08-27 navigation reorg it's the "Cash" icon on
  the Shop hub (`ShopController`, reached via `MenuHubScreen`), baked directly at construction time
  rather than wired here. See "Settings/Shop/Legal navigation reorg (2026-08-27)" further up.
- **Cosmetics Store chrome** — `CosmeticStoreScreen`/`CosmeticCardController` (the tab-based screen
  this bullet originally described) no longer exist — replaced by `CosmeticsHubScreen`/
  `CosmeticPurchaseScreen`, which bake all their own art directly at construction time instead of
  being wired here. See the Cosmetics section's "Cosmetics Store UI" subsection for the current
  screens.

**Percy now has full directional art**: real Left (`Flat1.png`→`Flat2.png` flick) and Right
(`Right1.png`→`Right2.png` flick) walk-cycle frames (`ArtWiringBuilder.WirePercy`,
`hasDedicatedRightArt = true`) — his earlier "Left" reference (`Perccy_left.png`) was a misspelled
filename that never actually existed on disk, so he had zero real directional art before this and
silently fell back to front/back for every direction. His Bounce Roll ability effect
(`Percy_effect.png`, wired onto `BounceTrail.prefab`) is also in now — Percy's art is complete.

**Level Complete's star row uses real star art** (`ScoreStar.png` filled / `ClearStar.png` empty,
`ArtWiringBuilder.WireLevelCompleteStars` → `StarDisplay.filledStarSprite`/`emptyStarSprite`) —
see the Level Complete bullet above for the "brown boxes" double-tint bug this replaced.

**Ducky's art is now complete**: real Left/Right walk frames (`Ducky_left.png`/`Ducky_right.png`,
`hasDedicatedRightArt = true`, wired via a dedicated `WireDucky()` — he previously had only
front/back, so Right silently mirrored Left) plus a Skip Shot departure-splash effect
(`Ducky_ability_left.png`/`Ducky_ability_right.png` on a new `DuckySplash.prefab`/
`DuckySplashEffect` — mirrored per the actual skip direction, chosen at runtime by
`SkipShotAbility.Execute` from the sign of the horizontal distance to his destination).

**Horace has his first real art**: front + a real 2-frame Left walk cycle (`Horace_left1.png`/
`Horace_Left2.png` — `Horace_left.png`, no suffix, is an earlier superseded draft left
unreferenced, same "extra art, no slot for it yet" convention as `Cluck_rightwalk.png`), one Right
frame (`Horace_right2.png`, no "right1" yet — repeats for both Right0/Right1 slots, still real
dedicated art so `hasDedicatedRightArt = true`), and a Rear Kick landing-impact "buck" effect
(`Horace_ability_buckleft.png`/`Horace_ability_buckright.png` on a new `HoraceBuck.prefab`/
`HoraceBuckEffect` — mirrored per knockback direction). No Up/back art yet — Up falls back to
front.

**`Horace_front.png` was replaced with new Kling-generated art (2026-09-08)** — a "toy-figurine"
composition prompt (generous padding, character occupying ~75-80% of frame height/width) was used
specifically to fix an earlier complaint that Horace looked oversized/"funny" next to the rest of
the cast. Measured before replacing: the OLD `Horace_front.png` (500×500) filled 99%×100% of its
canvas — essentially identical to Cluck/Percy/Wooly/Gerald's own fill ratios (98-100%), so a plain
"resize the canvas" fix would have done nothing (every square canvas normalizes to the same 1×1
world-unit box regardless of its pixel dimensions, since PPU = texture width) — the actual lever
is how much of that box the drawn silhouette fills, not the canvas number. The replacement came
back at **215×403** (a tight non-square portrait crop, coincidentally almost the same aspect as
Billy's own 213×401 `Billy_Front.png`/`Billy_back.png`), which hits the exact same bug Billy's art
did: the standard width-PPU rule would render Horace ~1.87 world units tall (403/215) facing
up/down. Fixed the same way — `HoraceFront` was added to `ArtWiringBuilder.
ConfigureSpriteImporters`'s height-based-PPU override list (alongside the Billy entries), so PPU is
set to the texture's own height (403) instead of width, rendering him at exactly 1 world unit tall
with proportionally narrower width — matching every other character's apparent height regardless
of this crop's own aspect. `Horace_left1/Left2/right2.png` (since replaced — see the 2026-09-15
refresh below) were unaffected at the time (still loosely-padded 500×500 squares) — only
`Horace_front.png` needed the override.

**Full Horace walk-cycle/ability-art refresh (2026-09-15).** `Horace_left1.png`/`Horace_Left2.png`/
`Horace_right2.png` and the old `Horace_ability_buckleft/right.png` were all deleted and replaced:
Left is now a single frame (`Horace_left.png`, was a 2-frame flick), Right is now a real 2-frame
walk cycle (`Horace_right.png` → `Horace_right1.png`, was one repeated frame) — `hasDedicatedRightArt`
stays true. All 3 new files (plus the new `Horace_buck_left.png`) are standard 500×500 squares, so
none needed the height-based-PPU override `Horace_front.png` itself still uses. **The new buck-kick
pose is still not a distinct "impact" pose** — `Horace_buck_left.png` reads as another running-gallop
pose nearly identical to `Horace_left.png`, the same legibility problem the old art had (reported as
"the buck kick doesn't render" — it does render, it just doesn't read as anything happening since it
barely differs from his own walk cycle). Kling AI kept returning close variants of the reference
image for other angles/poses instead of a genuinely different one; wired as an interim placeholder
per direct instruction ("use these so long") — both `HoraceAbilityBuckLeft`/`HoraceAbilityBuckRight`
in `ArtWiringBuilder` point at the same single file until a real distinct pose (and a second angle)
lands, at which point they should be re-split back into two real constants.

**Horseshoe Throw rework (2026-09-16) — the "buck-kick doesn't render as anything" problem above
is now moot, not fixed.** Rather than keep chasing a distinct impact pose from Kling AI, Horace's
whole ability was reworked from `RearKickAbility` ("find the nearest robot within 3 tiles and
knock it back") into `HorseshoeThrowAbility` — he launches a horseshoe in his current facing
direction instead, spinning via code (`ThrownProjectileEffect`) rather than needing a pre-drawn
per-direction pose at all. Two real problems motivated this, both found via direct playtesting:
(1) requiring an enemy already in range meant the ability could silently do nothing at all
("nothing dropped" when tested with no robot nearby); (2) the art problem this section already
documents. `Horace_buck_left.png` was repurposed rather than discarded — the user renamed it to
`Horace_left1.png` and it's now genuinely useful as Horace's second Left walk-cycle frame (a real
different leg pose from `Horace_left.png`, confirmed by viewing both files directly), giving him a
real 2-frame cycle on Left matching Right's own shape. The horseshoe itself is new prop art
(`Sprites/UI/horseshoe.png`, `ArtWiringBuilder.HorseshoeSprite`) — a single symmetric object with
no left/right pair needed, since the projectile spins via `transform.Rotate` at runtime instead of
picking a drawn pose. See `HorseshoeThrowAbility`/`ThrownProjectileEffect`'s own doc comments, the
Machine Cosmetics hazard-reskin table above, and the Combos table's Crossfire entry (now doubles
throw distance instead of knockback tiles).

**Re-tuned twice more the same day, both per direct feedback.** First: distance/speed — 5 tiles at
0.1s/tile was both too far to track and nearly instant, cut to **2 tiles (4 buffed) at 0.4s/tile**
(a throw now visibly takes ~0.8s). Second: `ThrownProjectileEffect` used to keep travelling through
to its full distance regardless of what it hit (same "flatten through multiple enemies" convention
as `BounceRollAbility`) — now it **stops and destroys itself on the first robot it touches**, per
feedback that both should disappear together on impact rather than the object carrying on
afterward. It also gained an optional `impactSprite`: on hit, if one is wired, the projectile swaps
to it and holds/fades out over ~0.9s total (`ImpactHoldSeconds`+`ImpactFadeSeconds`) instead of
vanishing instantly — currently only `HayBaleEffect.prefab` has one wired (`Haybail_Damaged.png`, a
starburst impact graphic, `MachineWiringBuilder.ConfigureHayBaleEffect`); `Horseshoe.prefab` has no
impact art yet, so it still disappears instantly on hit until/unless that lands too.

**Third re-tune the same day, per direct feedback: the spawn point.** The projectile used to spawn
directly on Horace's own tile and animate its first hop moving out from under him, which read as
"left behind, rolling forward" rather than a clean throw, and made it harder to actually line up
with a nearby robot in the brief travel window. `HorseshoeThrowAbility.Execute()` now spawns it
one tile AHEAD of Horace instead (falling back to his own tile only if a wall sits immediately in
front of him, so a wall-blocked throw still degrades gracefully rather than spawning inside the
wall) — `tiles` (2 base / 4 buffed) is still the total reach in front of him, the projectile just
appears instantly at the first of those tiles instead of animating its way there, then visibly
travels the remaining tiles from there.

**Real bug found and fixed (2026-09-17): the spawn-one-tile-ahead fix above silently ate half the
visible throw.** Reported as "they don't seem to be throwing the horseshoe/haybale ahead slowly,
and if it is I cannot see it." Root cause: with `ThrowTilesBase = 2`, `hopsFromSpawn` (`tiles - 1`,
since the first tile is now an instant unanimated spawn-jump per the fix above) was only **1** —
the only visible movement was a single 0.4s hop across one tile, reading as a near-instant flick
rather than a thrown object. Bumped `ThrowTilesBase` 2→**3** and `ThrowTilesBuffed` 4→**6**
(keeping Crossfire's "doubles the distance" rule intact), per direct request for "three tiles
ahead" — this also restores a real 2-hop (0.8s) animated flight at the base distance. Character
Story's Horace bio and the Crossfire combo blurb were updated to match (and to drop "kick"
language from Horace's own bio per feedback it should read as a throw now, while the Crossfire
combo blurb specifically kept "horseshoe kick" per a separate follow-up request).

**`Combo_KicknRoll.png` was a real, measurable art defect — fixed directly on the file (2026-09-17),
not via code.** Reported as "slightly faded against the rest" on the Character Story Combos tab.
Confirmed by inspecting the PNG's own alpha channel: it peaked at 217/255 (~85% opacity) across the
*entire* image, while `Combo_CrossFire.png`/`Combo_DoubleSlam.png` both reach full 255 — a global
opacity cap baked into the export, not a rendering issue (nothing in `BuildComboRow`/
`CharacterStoryScreen` tints icons per-entry). Fixed by linearly stretching the alpha channel back
to the full 0–255 range (0 stays fully transparent, the old 217 ceiling now maps to 255) — no code
or rebuild needed, Unity just reimports the texture. If another combo/UI icon is ever reported as
"looks washed out/faded" next to its siblings, check the source PNG's own alpha max first before
suspecting a rendering bug — this is now a confirmed real cause, not just a hypothesis.

**Trail icon sizing (Ember/Confetti/Bubbles Trail rows, Character Story's Cosmetics tab) —
investigated 2026-09-17, no code bug found.** Reported as two of the three rendering noticeably
smaller than their siblings. Measured all three source files directly: all are ~500×500 and
85–100% full-bleed (no unusual transparent padding), and `BuildCosmeticRow`'s icon box width is
already computed from each icon's own real aspect with no per-entry special-casing — under the
current code, three square 500×500 sources render at the identical size. Most likely explanation:
the live scene predates this aspect-based sizing fix (see `BuildCosmeticRow`'s own doc comment,
dated 2026-09-16) — re-run **Phase 5 > Build All** and re-check before assuming a residual bug.

**Gerald and Billy now have real art too, completing all 8 characters.** Gerald gets a real
2-frame Left walk cycle (`Gerald_left.png` → `Gerald_left1.png`) and a single dedicated Right frame
(`Gerald_right.png`, repeats for both Right0/Right1 slots, same "one real frame, no mirroring"
convention as Horace's Right — `hasDedicatedRightArt = true`); no Up/back-facing art, Up falls back
to front (`ArtWiringBuilder.WireGerald`). `Gerald_ability.png` is uploaded but stays unwired for
the same reason `Gerald_effect.png` (now deleted, replaced by this file) did — `PuffUpAbility` has
no spawned effect object to put a sprite on, only Gerald's own sprite scaling 3x; wiring it in
would be a gameplay change, not art wiring. Billy gets full 2-frame walk cycles on **both** Left
(`Billy_left.png` → `Billy_left1.png`) and Right (`Billy_right.png` → `Billy_right1.png`, no
mirroring either side — `hasDedicatedRightArt = true`), plus front/back (`ArtWiringBuilder.
WireBilly`).

**Water tiles have real art** (`Water_tile.png`, wired onto the `WaterTile` prefab via
`WireMazeTiles`) and **real placements**: every level from `LevelData_16` onward (the point
`LevelData_05`'s levelNumber-15 unlock threshold means Ducky is actually available — see the
character-unlock table) got a Ducky-only water tile pair added to its maze, except `LevelData_23`
(no interior redundancy at all to safely add one to — the one genuine placement gap; an earlier
pass of this doc mistakenly named `LevelData_24` as the gap instead, which turned out to be wrong
once actually checked — `LevelData_24` does have a pair). `TileMapRenderer.PairWaterTiles` requires
both tiles of a pair to share a row (paired by row, same convention warp tunnels use before falling
back to column), which is why "move the water pair" is a same-row column move, not a free
repositioning anywhere in the maze.

**Water pairs were repositioned to opposite sides of their row** in a later pass, per feedback that
they should read as a genuine shortcut across the maze rather than a 1-tile hop — most of the 34
pairs originally sat in adjacent columns (e.g. columns 3 and 4) because they'd each been converted
from a short run of wall cells next to each other, the easiest safe spot to find by hand. Moving
them required an offline script (same category of tool as the maze-generation verification below,
not committed — only its baked output is, per that convention): for each level, the existing pair
is reverted to wall, then every row is scanned for two wall cells (excluding the border columns)
each adjacent to a real floor cell, and the pair with the greatest column separation wins (ties
prefer the original row). Converting only between wall(1)/water(8) — both already impassable to
non-Ducky characters — means non-Ducky connectivity is provably unaffected by this regardless of
which row/columns get picked; only Ducky's own reachability to the new pair was re-verified (BFS
flood fill treating water as walkable). A few pairs (levels 28/37/40/44) were already correctly
spread (e.g. columns 1 and 9) and didn't move.

**World 3 (Orchard) and World 4 (Wheat) are both now fully wired and have all 25 real levels each**
(see "Development status" — `LevelData_51`-`75`/`levelNumber` 50-74 for Orchard,
`LevelData_76`-`100`/`levelNumber` 75-99 for Wheat, the last world). `ArtWiringBuilder.
WireOrchardAndWheat` adds both `TileMapRenderer.MazeArtSet` entries additively via
`TileMapRenderer.GetOrAddArtSet(MazeType)` (fetches-or-creates the entry, exposing its public
fields directly, since neither `Phase2ProjectBuilder.BuildAll`'s hardcoded `SetMazeArtSets` list
nor a single-field setter like `SetBackdropSprite` was a good fit for wiring several fields on a
brand-new world in one pass — note `SetMazeArtSets` **replaces** the whole list, so
`WireOrchardAndWheat` must always run *after* `Phase2ProjectBuilder.BuildAll` in the standard
rebuild chain, or its additive entries get wiped by the next `WireScene` call). Orchard has:
`Wall_Orchard`/`Ground_Orchard` prefabs (`Orchard_WallTile.png`, and `OrchardFloorTile.png` — the
latter deliberately split off a ground-art drop-in that originally landed on the **shared**
`FloorTile.png` CornField/VegPatch still use, which would have silently changed both worlds'
ground too; the original `FloorTile.png` was restored from git and the new art saved under its own
filename/prefab instead), a backdrop (`OrchardBackground.png`), a regular every-tile pellet
(`Red_Apple.png`), and a bonus pickup scattered ×10 (`Cherry.png`, reuses `CoinPickup`/
`BuildBonusPickupPrefab` — awards `SaveManager` coins directly, not maze score, same as CornField's
coin). Wheat has its own equally complete set now too: `Wall_Wheat`/`Ground_Wheat` prefabs
(`WheatWallTile.png`/`WheatFloorTile.png` — previously Wheat had no dedicated wall/ground art at
all), a backdrop (`Wheatfield_background.png` — a previously-dead const left over from an earlier
World 1 backdrop swap, reused here for its actual intended world), a regular every-tile pellet
(`MiniLoaf.png`), and a bonus pickup scattered ×10 (`RareGrainSack.png` — its count was originally
×1, "Rare" naming inferred to mean scarce; the ×1 turned out to just be an interim placeholder, not
an intentional scarcity choice, once the actual spec called for ×10 like Cherry). Both worlds' rare
-tier pellet now has a distinct look too, each repurposing a sprite originally uploaded for a
different role: Orchard's is `RarePellets_apple.png` (VegPatch's own regular pellet elsewhere),
Wheat's is `RarePellets_maize.png` (previously unwired dead weight left over from the old 3-tier
pellet visual system) — via `MazeArtSet.rarePelletSprite`, shown on the maze's one pellet (see the
Power pellet section above — only 1 spawns per maze now, and it always wins this slot); any world
without a `rarePelletSprite` set (CornField/VegPatch) falls back to `pelletSprite` instead. Both worlds now have their
own dedicated warp-tunnel art (`WarpTunnel_Orchard`/`WarpTunnel_Wheat` prefabs, wired to
`OrchardWarpTile.png`/`WheatWarpTile.png`) instead of reusing CornField's generic `WarpTunnel`/
`WarpTile.png`.

**Orchard's and Wheat's regular crop tiles (id 2/3) used to reuse CornField's `Crop_Corn`/
`Crop_Vegetable` prefabs too** — meaning every ordinary collectible in an Orchard or Wheat maze
rendered `CornKernel.png`/`CornCob.png`, visibly wrong for either world. Caught and fixed on a
review pass, Orchard first then the same issue found on Wheat by the same check: both worlds now
have their own two crop prefabs (`Crop_Kernel_Orchard`/`Crop_Vegetable_Orchard` wired to
`Red_Apple.png`; `Crop_Kernel_Wheat`/`Crop_Vegetable_Wheat` wired to `MiniLoaf.png`, Wheat's own
"regular pellet" sprite reused the same way Orchard's `Red_Apple.png` already was for its id-4
role), same point values (10/50) as every other world's kernel/vegetable tier — only the art
changed. `Crop_Corn`/`Crop_Vegetable` are CornField/VegPatch-only again now. VegPatch was checked
too and was already correct (its own `Crop_Kernel_VegPatch`/`Crop_Vegetable_VegPatch` prefabs,
carrot/cabbage art, predate this issue).

**Both worlds' crop-kernel/vegetable prefabs originally rendered at scale 0.7, matching the power
pellet — not the usual 0.35/0.5 kernel/vegetable convention every other world uses.** `Red_Apple.png`/
`MiniLoaf.png` are each wired to THREE different tile roles at once (Orchard's kernel, vegetable,
AND power pellet all show `Red_Apple.png`; same for Wheat's `MiniLoaf.png`), so every apple/loaf in
a maze needed to render the same visual size regardless of which tile id painted it. The 0.35/0.5
kernel-vs-vegetable size split exists elsewhere specifically to visually distinguish two DIFFERENT
sprites (corn vs. carrot, say); it doesn't apply when both tiers share one sprite with the pellet —
at the old 0.35/0.5 scale, some apples/loaves in a maze visibly looked smaller than others purely
because of which tile id happened to paint that cell, not any real difference in the art.

**Orchard's crop scale was later halved again, to 0.35 (2026-08-21), per direct feedback that the
red apples still read as cluttering the maze.** Only Orchard's `Crop_Kernel_Orchard`/
`Crop_Vegetable_Orchard` changed (`Phase2ProjectBuilder.BuildAll`'s `BuildCropPrefab` calls) — the
shared `Power_Sunflower.prefab` (every world's power-pellet tile) stays at 0.7, and Wheat's own crop
prefabs are untouched, still at 0.7. This deliberately breaks the "crop and pellet render the same
size" parity described above, on purpose: the power pellet is now the bigger, more visually special
apple in Orchard, and the scattered crop apples are smaller — the same "big pellet, small crop"
size relationship every other world already had via two different sprites, just achieved here via
one shared sprite at two different prefab scales instead.

**Drone now has real art** (`Drone.png` — a single symmetric hovering-quadcopter sprite with no
directional cues, so `RobotVisual` shows it for every facing via its own null-fallback rather than
needing per-direction frames) and its wall-phasing was tightened to match the design intent:
`DroneRobot.IsWalkableForThisRobot` used to be a bare `tileMap.IsInBounds` check, meaning it could
fly straight through the maze's outer border wall and off the playable board — it now only phases
through **interior** walls (any cell not on row/column 0 or `MazeWidth-1`/`MazeHeight-1`); normally
walkable cells (open floor, a border warp-tunnel opening) are unaffected either way.

**Gerald and Billy had a PPU (`spritePixelsPerUnit`) wiring bug**: `Gerald_left1.png`/
`Gerald_right.png` and all 6 of Billy's walk sprites were loaded and assigned in their `Wire*`
methods but missing from `ArtWiringBuilder.SpritesToConfigure` — the array that actually sets each
texture's `spritePixelsPerUnit` to its own pixel width. Without that, those textures kept Unity's
default PPU (100) instead, rendering up to ~5x oversized at the same `localScale` every other
correctly-configured frame uses — Gerald would visibly balloon on his second left-walk frame and
whenever facing right; Billy (whose art is also non-square, e.g. `Billy_Front.png` at 213×401) was
oversized in literally every direction, all the time. Both fixed by adding the missing consts to
`SpritesToConfigure`. **If a future character/world's art looks mis-sized only in some poses (or
always), check this array first** before suspecting the sprite itself or `localScale` — this is now
the second and third time this exact omission has caused it (see Orchard's wall/floor/backdrop/
pellet/bonus consts above, found the same way).

**Billy's sizing inconsistency is now actually fixed, not just stopgapped.** Unlike every other
character's art (uniformly 500x500 square in every direction), his `Billy_Front.png`/
`Billy_back.png` are tight portrait crops (213x401 / 234x408) while `Billy_left/right(1).png` are a
much more loosely-padded 500x500 square. Since `CharacterAnimator` just swaps
`_spriteRenderer.sprite` with no per-frame scale compensation, and PPU is normally set to each
texture's own WIDTH (which renders every other character at exactly 1x1 world units, since their art
is uniformly square), applying that same rule to Billy's tight crops rendered him ~1.88 world units
TALL facing up/down — not just inconsistent across his own facings, but visibly oversized against
every other character and robot on the board (a grid cell is 1 unit). An earlier stopgap only
matched Left/Right's PPU to Front's height ratio, which kept his 4 facings internally consistent
with each other but left him consistently oversized in every direction — self-consistent, not
correctly calibrated. Reported directly via a gameplay screenshot ("his scale is too oversized").

**Fix:** `ConfigureSpriteImporters` now overrides PPU to each texture's own HEIGHT (not width) for
all 6 Billy sprites (Front/Back/Left0/Left1/Right0/Right1), so he renders at exactly 1 world unit
tall in every facing — matching every other character — with width scaling proportionally per each
crop's real aspect (narrower for the tight Front/Back portraits, full 1 unit for the square Left/
Right art) rather than forcing a uniform bounding box. No art recrop needed for this fix, though a
tighter crop of the Left/Right art (matching Front/Back's framing) would still be a nice-to-have —
if that lands later, this whole per-Billy override block can be deleted and he'll fall through to
the same standard `width > 0 ? width : 100` rule every other character already uses.

**Billy's Headbutt Through charge pose (`Billy_left_ram1.png`/`Billy_right_ram1.png`, 2026-08-21)**
got added to the same height-based-PPU override list — `Billy_left_ram1.png` is a landscape 664x500
crop (the motion-streak lines widen its own bounding box beyond a square), so the standard width-PPU
rule would have rendered Billy noticeably SHORTER than 1 unit tall mid-charge (500/664 ≈ 0.75)
instead of matching his ~1-unit height in every other pose. `Billy_right_ram1.png` is a plain 500x500
square, so the override is a no-op for it either way (same as Left0/Right0's own square art always
was) but was added for consistency. Wired via `ArtWiringBuilder.WireBillyHeadbutt` directly onto
`Billy.prefab`'s own `HeadbuttThroughAbility` component (round-trips through `LoadPrefabContents`/
`SaveAsPrefabAsset`, same gotcha-safe pattern `WireEgg`'s `EggHazard` field wiring uses) rather than
a separate effect prefab, since these are dedicated per-direction art (not mirrored from one) read
directly off the ability component, not a shared trail-style prefab like Percy's `BounceTrail`.

**Still missing / not wired:** a Vulnerable-state robot sprite and the Loading Screen background
(uploaded, unwired — see above). Cluck's Egg Drop effect art and the branding Logo are both wired
(see above) — do not re-list them here. Heavy's robot art (`HeavyRobot_front/back.png`) was
**deleted from the project** (not merely unwired) — `ArtWiringBuilder` still references the
filenames and logs "not found" warnings for them on every `WireAll` run; this is expected, not a
bug to fix, and Heavy is deliberately excluded from `Phase3ProjectBuilder`'s auto-assigned robot
roster now (see "Development status" → Phase 3) since it would otherwise appear as an untextured
placeholder square. `Map.png` and `Card.png` are
**not** gaps to close — `WorldMapScreen` (which would have used `Map.png`) was removed outright (see
"Removed: World Map screen"), and the New Character Unlock card / `RosterCard` were deliberately
decided to stay unframed rather than get a generic `Card.png` border; neither constant exists in
`ArtWiringBuilder` anymore, so don't reintroduce them speculatively. `Btn_music.png`/
`Btn_nosound.png`/`Btn_quit.png` are configured for import settings but never assigned to any
field — leftover from before `SoundButton` was removed from the HUD (see "Landing/Gameplay-HUD
cleanup") — currently dead, not a bug. `ArtWiringBuilder.Load()` logs a warning whenever a
referenced sprite path doesn't resolve on disk, so a future accidentally-dead reference like these
won't be silent.

**Texture import convention:** `ArtWiringBuilder.ConfigureSpriteImporters` sets every wired
texture's `spritePixelsPerUnit` to that texture's own pixel width (via `TextureImporter.
GetSourceTextureWidthAndHeight`), not a fixed value — this makes a sprite at `localScale = 1`
fill exactly one maze grid cell (1 world unit), matching `PlaceholderSprite`'s 1px==1unit@scale1
convention that every prefab's existing `localScale` (e.g. crop 0.35, pellet 0.7) was already
tuned around, so no prefab scale values needed to change when real art went in.

**Audio — per-world gameplay music (2026-08-28 for the 4 free worlds, 2026-09-13 for the 3
purchased worlds), replacing an earlier single flat track.** `AudioManager.worldMusicClips` is a
`MazeType → AudioClip` array (`Audio/Music/CornField.mp3`/`VegetablePatch.mp3`/`Orchard.mp3`/
`Wheatfield.mp3`/`FrozenGarden.mp3`/`GoldenSunset.mp3`/`HarvestMoon.mp3`, wired by
`ArtWiringBuilder.WireAudio`) — all 7 worlds now have their own dedicated track.
`GameManager.LoadLevel` calls `AudioManager.PlayWorldMusic(level.mazeType)` once a level actually
begins, which looks up that world's track and crossfades to it — replacing the old flat
`ResumeBackgroundMusic()` call there. `AudioManager.backgroundMusicClip` (still wired to
`CornField.mp3`) is now only a generic fallback for a `MazeType` with no `worldMusicClips` entry at
all — shouldn't happen with all 7 covered, kept as a safety net rather than removed. The 3
purchased worlds previously fell back to this (reusing CornField's own track as a placeholder,
same convention their crop/vegetable art used before getting dedicated art too — see "World
Purchase" below) until their own tracks landed.

**"Theme"** (`Audio/Music/Theme.mp3`, wired onto `AudioManager.landingMusicClip`) is the Main
Menu/Level Select track — starts on `MainMenuController.OnEnable`'s `PlayLandingMusic()` and keeps
playing through Level Select browsing (`OnDisable` deliberately doesn't stop it) right up until
`GameManager.LoadLevel`'s `PlayWorldMusic` call hands off to the level's own world track the
instant the level actually begins. `GameManager.EndLevel`/`QuitToLevelSelect` call
`AudioManager.PlayLandingMusic()` on the way out of gameplay (win, fail, or a deliberate Pause-menu
quit), not `StopMusic()` — so leaving a level always flips straight back to Theme rather than
cutting to silence; the two tracks never overlap since `PlayMusic`'s crossfade always fades the
previous track out as the new one fades in, whichever two call sites are involved.

**`ResumeBackgroundMusic()` now replays whichever world track `PlayWorldMusic` most recently
started** (`AudioManager._currentWorldMusicClip`, cached on every `PlayWorldMusic` call), not a
single flat clip — `PowerPelletManager` still calls this when a power pellet's effect ends (see
`Audio/SFX/EatRobot.mp3` below), and now correctly resumes the actual world track that was playing
rather than always falling back to one fixed track. `AudioManager.Start()` still calls
`ResumeBackgroundMusic()` as a safety-net auto-play (falls back to `backgroundMusicClip` if no
world track has played yet this session), guarded by the same `_musicStarted` flag as before —
`MainMenuController.OnEnable`'s `PlayLandingMusic()` always claims it first when Main Menu is
present, so this only matters in a context with no `MainMenuController` (e.g. a test harness).
`SaveManager.MusicVolume`'s default was lowered from `1f` to `0.5f` so it plays soft/background-
level out of the box rather than at full volume; still fully overridable via the Settings slider.

`AudioManager.musicSourceA`/`musicSourceB`/`sfxPool` are `AudioSource` children created by
`Phase5ProjectBuilder.WireAudioSources` (called from `AddManagers`, part of `BuildAll`) — **not**
something `ArtWiringBuilder` can fix on its own, since it only assigns `AudioClip`/`Sprite`
references, never creates GameObjects. If these fields are ever empty (check the `AudioManager`
component's serialized fields directly in `Game.unity` if in doubt), every `PlayMusic`/`PlaySFX`
call silently no-ops — re-run `Phase5ProjectBuilder.BuildAll` to fix it, not `ArtWiringBuilder`.

**Real bug found and fixed (2026-08-31): toggling music back on via Settings' mute icon never
brought the track back audibly.** `AudioManager.ApplyMusicVolume()` (called by `SetMusicMuted`,
the mute toggle's own entry point) picked which of the two crossfading `AudioSource`s to apply the
un-muted volume to via `_usingSourceA ? musicSourceB : musicSourceA` — but `PlayMusic` reads
`incoming`/`outgoing` off `_usingSourceA` and only flips the flag AFTER deciding which source is
which, so post-flip `_usingSourceA` actually names the source that just started playing (the old
"incoming"), the OPPOSITE of what `ApplyMusicVolume` assumed. Muting still worked (silence reads
the same regardless of which source it's applied to), but un-muting raised the volume on the
silent/stopped source while the genuinely-playing one stayed wherever its volume last landed —
audible only by coincidence, not by design. Fixed the ternary to `_usingSourceA ? musicSourceA :
musicSourceB`, matching `PlayMusic`'s real post-toggle mapping. If a future "music won't come back
after toggling" report resurfaces despite this fix, check `Farm Fury Arcade > Debug > Diagnose
Audio Wiring` first (`SceneCleanupBuilder.DiagnoseAudioWiring`, added the same session) — it reads
the CURRENT saved scene's `AudioManager` directly (musicSourceA/B, sfxPool, landingMusicClip,
backgroundMusicClip, every `worldMusicClips` entry, and whether an `AudioListener` exists/is
enabled) without needing a live Play session, since a missing clip/source reference silently
no-ops `PlayMusic`/`PlaySFX` with zero console error either way.

`Audio/SFX/EatRobot.mp3` (despite living in the SFX folder, it's used as a second **music** track,
not a one-shot) plays for the exact duration a power pellet is active — `PowerPelletManager`
crossfades to it via `AudioManager.PlayEatRobotMusic()` on the `false → true` activation edge, and
crossfades back to whichever world track was playing via `ResumeBackgroundMusic()` when the
countdown reaches zero (`PowerPelletManager.CountDown`'s end). Both go through the same `PlayMusic`
crossfade `AudioManager` already had — no new fade logic needed, just two named entry points. SFX
playback itself (`PlaySFX`, the 6 named `PlayXSfx()` methods, pooling/volume) is entirely
unaffected by the per-world music work above.

All 6 SFX clips under `Audio/SFX/` are wired to a specific gameplay trigger, each via a named
`AudioManager` method (`PlayXSfx()`, not a raw `PlaySFX(clip)` call, so call sites read as what
happened rather than which clip field to reach into):

| Clip | Method | Fires from |
|---|---|---|
| `Animal_death.mp3` | `PlayAnimalDeathSfx` | `PlayerHealth.DeathSequence` (start of the death sequence) |
| `CornPickup.mp3` | `PlayCornPickupSfx` | `CropCollector`, on every `CropPickup` collected — doubles as the generic crop/"pellet" pickup cue (corn kernels and vegetables alike, per feedback that carrots were silent), not corn-only despite the name |
| `CoinPickup.mp3` | `PlayCoinPickupSfx` | `CropCollector`, on every `CoinPickup` collected — previously reused `PlayCornPickupSfx` as a placeholder before this clip existed; now a distinct cue |
| `PowerReady.mp3` | `PlayPowerReadySfx` | `AbilityBase.UpdateCooldown`, the single frame a character's ability cooldown reaches exactly 0 (not power-pellet activation — that's a separate, unrelated event; see `PlayEatRobotMusic` below) |
| `RarePellet_pickup.mp3` | `PlayRarePelletPickupSfx` | `CropCollector`, only when `pellet.pelletType != PowerPelletType.Sunflower` — same "rare tier" gate `PelletCollectBurst` uses. Fires *before* `PowerPelletManager.ActivatePower` (which crossfades music to `EatRobot.mp3`), so the pickup cue is heard first rather than being stepped on by the music swap |
| `RobotSpawn.mp3` | `PlayRobotRespawnSfx` | `RobotSpawner.SpawnRobot` — every robot spawn, including level-start ones. Used to fire only from a defeated robot's mid-level walk back to the factory (`RobotBase.ArriveAtFactory`); that flow was removed (defeated robots now disappear permanently for the rest of the maze — see the Robot AI state-machine note above), so this was repointed to the only spawn event left, or it would have become dead code with no call site at all |
| `Robot_damage.mp3` | `PlayRobotDamageSfx` | `RobotBase.TransitionToDefeated`, added 2026-09-12 — the single funnel both kill paths (`RegisterHit`'s power-pellet chain-kill and every `ForceDefeat` ability-triggered instant-kill: Percy's roll, Bessie's slam, Billy's charge, Horace's kick, Gerald's puff, Cluck's egg, `KnockBack`'s landing) already share, so it fires exactly once per robot actually defeated regardless of route. Distinct from `PlayEatRobotMusic` (a music-track swap for the whole vulnerable window) and from each ability's own cast SFX (which fires on activation whether or not it actually connects) — there was previously no sound at all for the moment a robot is defeated |
| `Combo.mp3` | `PlayComboSfx` | `ComboHypeScreen`, once when its callout appears — on a real `ComboSystem.OnComboTriggered` mid-gameplay, not at level start (see "Ad mediation" section above for the level-start gate this used to share, which it's no longer part of) |
| `Bessie-ability.mp3` | `PlayGroundSlamSfx` | `GroundSlamAbility.Execute()`, the instant Ground Slam casts |
| `DuckyTeleport.mp3` | `PlayDuckyTeleportSfx` | `SkipShotAbility.Execute()`, on a successful teleport, and also when he fires the Water Spout instead (no adjacent unused water pair) |
| `Clucky_abiltiy.mp3` | `PlayEggDropSfx` | `EggDropAbility.Execute()`, only when the egg is actually spawned (not the no-op case where her current tile isn't walkable) — filename typo ("abiltiy") is on-disk, not a doc typo |
| `Percy_ability.mp3` | `PlayPercyRollSfx` | `BounceRollAbility.Execute()`, guarded the same way `Execute()` itself is against the reachable double-activation edge case |
| `billy_ability.mp3` | `PlayBillyChargeSfx` | `HeadbuttThroughAbility.Execute()`, same double-activation guard — note the lowercase 'b', unlike `Percy_ability.mp3`'s capital 'P' |
| `Horace_ability.mp3` | `PlayHoraceKickSfx` | `HorseshoeThrowAbility.Execute()`, whenever a horseshoe/hay bale is actually thrown — always fires now (kept its "Kick" name for serialized-field/clip stability, see that method's own doc comment) |
| `Gerald_ability.mp3` | `PlayGeraldPuffSfx` | `PuffUpAbility.Execute()`, same double-activation guard as `PlayBillyChargeSfx` |

Woolly (Triple Clone) has no ability SFX cue; the other 7 characters each have one (checked 2026-12-05).

When more art lands, wire it into the existing prefabs (`Prefabs/Characters/`, `Prefabs/Robots/`,
`Prefabs/Blocks/`) via `ArtWiringBuilder` rather than creating new prefabs.

## Testing

Desktop: arrow keys or WASD. Mobile/Editor: swipe (or mouse-drag in Play mode) — 50px minimum
distance, dominant axis wins for diagonals. Tunable parameters if movement doesn't feel right:

- `GridMovement.speed` (comes from `CharacterData.movementSpeed` — **unified to `4.0` for all 8
  characters** as of a later gameplay pass, per feedback that they should all move identically.
  History: originals (Percy/Ducky/Horace at 6/5.5/5.5) were cut to ~0.76x, then ~0.6x again (down to
  1.9/1.8/2.8/2.3/2.5/2.5/2.0/2.0) when movement still read as too fast, then doubled back up
  per feedback that characters and robots moved at effectively the same speed (landing on a spread
  from 3.6 Bessie to 5.0 Percy/Ducky/Horace) — that spread itself later read as arbitrary (some
  characters weren't meant to be faster than others, that was just where the doubling pass happened
  to land after capping against `movementSpeed`'s `[Range(1,5)]` inspector hint), so
  `Phase4ProjectBuilder.UnifiedCharacterSpeed` now applies one shared value to every
  `BuildCharacterDataAsset` call instead of 8 separate literals. Robots' own `RobotData.movementSpeed`
  stayed at `2.0` (see Phase 3 below) — characters now clearly outrun a Chase/Scatter robot.
  A Vulnerable (killable) robot flees at `RobotBase.VulnerableSpeedMultiplier` (`0.85`) of its OWN
  normal speed (1.7 for a base-2.0 robot) — "slightly slower than its normal pace," per a later
  gameplay pass, rather than the old `0.5` (half speed). This is deliberately a fraction of the
  robot's own speed, not the character's: an earlier attempt keyed it off the (now-unified) active
  character's speed instead (4.0 × 0.85 = 3.4), which backfired — since robots chase at a much
  lower base speed than any character, that made a fleeing robot move FASTER than it does while
  hunting, the opposite of "so the character can catch them.")
- `WoollyClone.AlignmentEpsilon` (0.02) — grid-center snap tolerance for Woolly's AI-driven clone
  movement. **Not** `GridMovement` (the player's own movement) — this list previously said
  `GridMovement.AlignmentEpsilon`, which doesn't exist there and never has (cross-platform code
  audit finding C7.2). `GridMovement` itself has no epsilon at all: every full-tile arrival and
  every direction reversal hard-assigns position from a freshly-computed grid-to-world conversion
  rather than snapping toward one, so there's no long-session float drift and nothing to tune here
  for the player specifically — only WoollyClone's separate AI movement implementation uses this.
- `InputController.minSwipeDistancePixels` (50)
- `CharacterAnimator.frameInterval` (0.15s baseline, scaled by speed)
- `WarpTunnel.reWarpCooldown` (0.1s)
- Ability cooldowns: `CharacterData.abilityCooldown` per character (also set on the ability
  component's `totalCooldown` by `Phase4ProjectBuilder` — keep both in sync if you tune one)

## Batch-mode verification (no Editor UI needed)

```bash
# Compile check
"C:/Program Files/Unity/Hub/Editor/6000.5.0f1/Editor/Unity.exe" -batchmode -quit \
  -projectPath "C:/Users/Personel/Desktop/FarmFury_Arcade" -logFile <path>.log

# Rebuild Phase 2 prefabs/LevelData/scene wiring (safe to re-run)
"C:/Program Files/Unity/Hub/Editor/6000.5.0f1/Editor/Unity.exe" -batchmode -quit \
  -projectPath "C:/Users/Personel/Desktop/FarmFury_Arcade" \
  -executeMethod FarmFuryArcade.EditorTools.Phase2ProjectBuilder.BuildAll -logFile <path>.log

# Rebuild Phase 3 robot prefabs/RobotData/LevelData_01+05/scene wiring (safe to re-run; run Phase 2 first)
"C:/Program Files/Unity/Hub/Editor/6000.5.0f1/Editor/Unity.exe" -batchmode -quit \
  -projectPath "C:/Users/Personel/Desktop/FarmFury_Arcade" \
  -executeMethod FarmFuryArcade.EditorTools.Phase3ProjectBuilder.BuildAll -logFile <path>.log

# Rebuild Phase 4 character prefabs/CharacterData/ability sub-prefabs/LevelData_01 water/scene wiring
# (safe to re-run; run Phase 2 first, Phase 3 not required at build time but expected at runtime)
"C:/Program Files/Unity/Hub/Editor/6000.5.0f1/Editor/Unity.exe" -batchmode -quit \
  -projectPath "C:/Users/Personel/Desktop/FarmFury_Arcade" \
  -executeMethod FarmFuryArcade.EditorTools.Phase4ProjectBuilder.BuildAll -logFile <path>.log

# Rebuild Phase 5 UI screens/managers/scene wiring (safe to re-run, rebuilds the whole UI
# hierarchy from scratch each time; run Phase 1+2 first)
"C:/Program Files/Unity/Hub/Editor/6000.5.0f1/Editor/Unity.exe" -batchmode -quit \
  -projectPath "C:/Users/Personel/Desktop/FarmFury_Arcade" \
  -executeMethod FarmFuryArcade.EditorTools.Phase5ProjectBuilder.BuildAll -logFile <path>.log

# Play mode verification (note: no -quit — the method calls EditorApplication.Exit itself)
"C:/Program Files/Unity/Hub/Editor/6000.5.0f1/Editor/Unity.exe" -batchmode \
  -projectPath "C:/Users/Personel/Desktop/FarmFury_Arcade" \
  -executeMethod FarmFuryArcade.EditorTools.Phase1ProjectBuilder.RunPlayModeVerification -logFile <path>.log
```

The play-mode run occasionally hangs *after* logging all results (something in Editor teardown,
not a project bug) — if the log already shows the expected `PASS`/`FAIL` lines and the process
doesn't exit within a minute or so, it's safe to kill (`taskkill /F /IM Unity.exe /T` on Windows)
and reopen the project normally to confirm nothing was corrupted.

## iOS submission prep and Cloud Build blocker (2026-09-20)

**Build blocker.** Starting the "FarmFury Arcade iOS" target in Unity Build Automation is refused:
"Something went wrong when submitting your build(s) - FarmFury Arcade iOS: build error, failed to
execute build", with a note that "During your Unity DevOps free trial, building is limited to Windows and
macOS STANDARD machines ... please upgrade to DevOps". Facts established:
- The target is already on a Standard machine, and the account's usage page shows **100% of the free trial
  used**. The Standard-vs-Premium note is not the cause.
- A valid card is on file and Administration > Billing & cost > Cost and usage shows **$0.98** of Build
  Automation spend for September 2026, so billing itself is connected. What is missing is an
  entitlement (paid plan / pay-as-you-go enabled), not a card.
- Unity's sources (support article 34748492914964, "Understanding New Unity DevOps charges (from Mar 1,
  2026)", and a Unity Discussions thread) say: **100 free Mac (Standard) minutes per month, renewing each
  month**; overage for macOS Standard is **$0.07 per build minute**; the free plan "locks you out" once
  exceeded. One search summary says pay-as-you-go must be enabled through a checkout flow, which is
  probably not the same as merely adding a payment method (unconfirmed).
- **Unverified for this account:** the dashboard says "free trial", not "free plan", so its terms may differ,
  and a $210 DevOps-subscription figure was mentioned but not confirmed. The Usage allowance page (same
  Administration menu) should show the real reset date. The user is researching this outside the session.

**Ways out:** (1) enable pay-as-you-go / ask Unity Support; (2) wait for the monthly reset; (3) have the
Editor build the **Xcode project on Windows** (`PlaybackEngines/iOSSupport` is installed; `IOSPostProcessBuild`
still runs) and archive/sign/upload on a rented cloud Mac - the Editor cannot produce a signed IPA on
Windows because that step needs Xcode; (4) GitHub Actions with a macOS runner (needs a Unity licence and
the signing files as secrets). Switching the Editor's platform to iOS makes Unity re-save `Game.unity` and
several prefabs - do not commit that churn.

**State of `main` for the next iOS build (commit `63721b9` or later):** corrected LevelPlay iOS app key
and Ad Unit IDs, policy links on `farmfurygames.com`, `buildNumber.iPhone` = 5 (see the note in "Unity Cloud
Build"), iOS build profile `m_Development: 0`. The Cloud Build target's own Development Build option must
also be off: `enableTestSuite`/`autoLaunchTestSuite` are true in the scene and only compiled out of
non-development builds, so a development build would pop LevelPlay's Test Suite at launch during review.

**App Store Connect version page - values and open decisions:**
- Privacy Policy URL `https://www.farmfurygames.com/privacy/`; Support and Marketing URL
  `https://www.farmfurygames.com/` (create `support@farmfurygames.com` first); bundle ID
  `com.farmfury.arcade`; copyright must use the registered company name (still unconfirmed).
- Keywords (94 of 100 chars; the app name is already indexed, so it is not repeated):
  `maze,robots,animals,pellet,puzzle,retro,chase,crops,cartoon,family,casual,collect,cute,harvest`
- Landscape screenshot sizes (verify against the upload box, Apple changes them): 6.9" 2868x1320 or
  2796x1290; 6.5" 2688x1242 or 2778x1284. One set is enough. An iPhone 11 capture (1792x828) has the same
  aspect ratio as 2688x1242 and can be resized to it. Show real gameplay, not just menus. Android
  captures (1612x720) are unusable.
- **Open decision - Kids Category or not.** As understood, Apple's Kids rules bar third-party ads and
  third-party analytics and require a parental gate before any link out of the app or purchase. The app
  has LevelPlay ads and Unity Analytics, and Settings > Policies opens the browser without a gate
  (purchases and the merch link are gated). Verify against Apple's current guideline text before choosing.
- App Privacy labels must be cross-checked against the ad/analytics SDKs' own privacy manifests.
- IAP: products must be attached to the first version and Ready to Submit. Code defines 22; an older
  note said 18 were registered in App Store Connect - confirm none are missing.
- Description, review notes and age-rating answers were drafted in conversation, not saved in the repo.
  Review notes state: no sign-in; Shop = Settings > Shop with Cash/Worlds/Ads/Cosmetics; Restore
  Purchases on the Cash screen; parental gate before purchases and the merch link; child-directed ads via
  LevelPlay; ad fill may be limited pre-launch (AdMob shows "Limited ad serving, Add store").
- After approval: click Add store in AdMob for both apps and set LevelPlay's Store availability to live.

## Website & legal pages (farmfurygames.com)

Live 2026-09-20 on **domains.co.za cPanel hosting** (domain and hosting are both there; the domain's
DNS already pointed at the hosting server, so no DNS changes were needed). Everything is static files
in `public_html` (also reachable as `www`):

```
public_html/
  index.html  styles.css  ds-bundle.js       the home page (a "site-build" export from Claude Design)
  assets/{brand,characters,combos,props,video}/...
  privacy/index.html                          Privacy Policy  -> https://www.farmfurygames.com/privacy/
  terms/index.html                            Terms of Use    -> https://www.farmfurygames.com/terms/
```

The two policy pages are plain hand-written HTML (system fonts, no external requests — deliberately no
Google Fonts, since loading it sends visitors' IPs to Google on a children's privacy page). Their
source is only `Desktop\farmfurygames-policies\` and the server; **they are not in this repo**. Edit
them in cPanel File Manager (right-click > Edit) or re-upload; there is no build step.

**Gotchas hit getting the site up (each cost a round trip):**
- The server serves only a file named exactly `index.html`. The design export first arrived as
  `farm-fury-website-standalone.html`, which 404'd at the root until renamed.
- That "standalone" export contains scripts and fonts but NOT images/video: it rendered a blue page
  with broken-image icons until the real `site-build` folder (index.html + `assets/`) was uploaded.
  The page asks for `assets/brand/*.png`, `assets/video/cluck-celebration.mp4` etc. as relative paths,
  so the `assets` folder must sit beside `index.html`.
- A `.zip` uploaded through File Manager is NOT unpacked, and once got renamed to `index.html`
  (a `PK` file served as the home page). Upload the zip under its own name, then use **Extract**.
- `Cache-Control: max-age=86400` — after editing a file, hard-refresh (Ctrl+F5) before deciding it
  didn't change.
- The home page compiles JSX in the browser with Babel loaded from `unpkg.com` (the export's own
  README says so): slow, and it depends on that CDN. Pre-building would remove both.
- The footer links are `href="#"` in the export. A note here used to say they had been fixed, but on
  2026-09-28 the live `index.html` still had `href="#"` for Privacy Policy/Terms of Use/Support (a later
  re-upload of the export probably overwrote the fix). The user is redoing the footer in Claude Design
  (brief below); re-check the live links after every site upload.

- **2026-10-01: the whole site lost its artwork and both policy pages 404'd.** The 28 Sep zip was
  extracted into `public_html/farmfurygames - website/` and only the loose files (index.html, styles.css,
  ds-bundle.js) were moved up; `assets/`, `privacy/`, `terms/` stayed in the subfolder (the zip was also
  left downloadable). The user moved them up the same day; all 22 assets and both policy pages
  then returned 200. After any upload, check `/privacy/`, `/terms/` and an `assets/` file, not just `/`.
  Footer links now resolve (`privacy/index.html`, `terms/index.html`). Open: at phone width (412px) the
  header's Shop button and the hero's right arrow are cut off the right edge.

- **2026-10-01: images converted to WebP** (live and verified): page artwork went from 15.7 MB of PNGs
  (two 2720x1536 backdrops alone were 4.4 + 3.4 MB) to 0.9 MB. 18 images over 40 KB were saved as
  `.webp` (quality 82, backdrops resized to 1920 wide) and `index.html`'s references changed to match;
  the QR and Play badge stay PNG. The old `.png` files are still on the server, unused (safe to delete).
  A new Claude Design export will reference `.png` again - redo the conversion (it was a one-off script,
  not saved) or ask Claude Design to export WebP. Remaining load cost: in-browser Babel + React dev builds
  (~0.9 MB JS plus compile time).

**Verify a deploy without a browser:** request each URL (expect 200; a directory URL without a trailing
slash redirects to the slash form) and compare sizes — a wrong file is usually obvious from its size or
first bytes (a `PK` header = a zip; a 37-byte body = a URL pasted into the file instead of HTML).
Headless Edge can screenshot the live site: `msedge --headless=new --screenshot=out.png <url>`.

**Franchise-wide rewrite (2026-09-28, v1.0, prepared; upload by the user).** Both pages now cover every
Farm Fury game (Farm Fury: Arcade, Farm Fury, Farm Fury: Stampede, future titles) plus the website: general
sections apply to all games, and a "Game-by-game details" section lists each game's services/events (Arcade
filled in; the other two marked "Not yet released" - fill in before each launches). Also closes the v0.3 gaps
(installation ID, IP/approx location, purchase event, diagnostics, deletion requests, website server logs).
Source: `Desktop\farmfurygames-policies\{privacy,terms}\index.html` (the user may since have moved it under
`Desktop\FarmFury_Technical\farmfurygames-website\`). "Draft" chip changed to "Pending legal review". Not confirmed as uploaded.

**app-ads.txt (live 2026-09-28).** `public_html/app-ads.txt` holds one line:
`google.com, pub-1264425755955045, DIRECT, f08c47fec0942fa0` (the snippet AdMob gave). It is served as
text/plain on `farmfurygames.com`, `www.` and http, and returns 200 for Googlebot/AdsBot/Mediapartners user
agents; there is no robots.txt. The Play listing's developer website is `https://farmfurygames.com`, which
matches. LevelPlay's own app-ads.txt lines (ironSource and partners) are NOT added yet - copy them from the
LevelPlay dashboard and append below the Google line; don't guess them.

**Google Play badge + QR (2026-09-28, not yet on the site).** Files in
`Desktop\FarmFury_Technical\farmfurygames-website\farmfurygames-playstore\`: Google's official `google-play-badge.png`,
`farmfury-arcade-qr.svg`/`.png` (decoded with OpenCV and confirmed to open
`...details?id=com.farmfury.arcade&referrer=utm_source%3Dfarmfurygames.com%26utm_medium%3Dqr`), a printable
`farmfury-arcade-scan-card.png`, `snippet.html`, and an `index.html` with a hand-edited footer that was
compiled without errors but never visually checked (don't upload it). The footer is being redone in Claude
Design with this brief: badge linking to `...&referrer=utm_source%3Dfarmfurygames.com%26utm_medium%3Dwebsite`,
QR + "Scan to download", images in `assets/store/`, legal links fixed, copyright "© Tenbucks Mobile (PTY) Ltd.
All rights reserved." plus the Google Play trademark line Google's badge rules require.
Headless-rendering gotcha: served locally, the page renders blank because Babel-standalone's runtime compile
doesn't finish within the headless budget; pre-compiling each `text/babel` script with Node + `@babel/standalone`
(each wrapped in an IIFE, since separate scripts all declare `const { Button }`) makes it mount.

**Play buttons and /play/ (2026-10-08).** The home page's "Play" buttons only switched the page's own
stage (`onNav("play")`). A patched `index.html` (`Desktop\FarmFury_Technical\farmfurygames-website\play-button-patch\`)
makes the header Play (3 copies), "Play Farm Fury Arcade", "Play free" and the footer Play link go to
`/play/` (`window.location.href`), uploaded by the user. `play-button-patch\play\index.html` is the
temporary `/play/` page that forwards to `game/` (the web demo, see "Web demo" section). **A new Claude
Design export will undo the patch** unless the design itself makes those buttons open `/play/`.
Testing note: headless Edge can drive the site via the DevTools protocol (scratchpad `cdp_eval.py` /
`cdp_shot.py` pattern: `--remote-allow-origins=*`, a short `--user-data-dir` under `%TEMP%`).

**Site v2 (2026-11-18): plain HTML, no build step.** Source: `Desktop\FarmFury_Technical\farmfurygames-website\site-v2-2026-11-18\`
(its `README.txt` logs every update and how to upload). Pages: `index.html`, `story/` (episode grid + player, list
in the `EPISODES` array near the bottom), `shop/` (merch cards, all "Coming soon"). Updates go up as small zips that
the user extracts in `public_html`; before overwriting a page, diff the local copy against the live one.
- **Story page, Eps 10-11 added (2026-11-26):** zip `update-2026-11-26-story-ep10-11.zip`. Per episode: video at 720p
  (`-vf scale=720:-2 -crf 27 -movflags +faststart`), 540x960 `thumbs/epNN.webp`. Thumbnails follow the Ep 1-9 style
  (FARM FURY logo, red EPISODE chip, two-line Bangers title) over a clean Kling still with no captions (Ep 10: 10.7
  stampede, Ep 11: 11.4 Woolly); full-size `ep10/ep11_thumbnail.png` saved in `Video/Episodes/thumbnails/`. The
  thumbnail script was a one-off (not kept). Uploaded and live 2026-11-26.
- **Shop thumbnails (2026-11-26):** zip `update-2026-11-26-shop-merch.zip` (shop page + 7 images). Mug (Bessie), cap
  (now "Farm Fury Cap", logo embroidered; was "Percy Cap") and Cluck plush are Kling product photos (kling-image-v3_0,
  1k, 3 credits, ids in `FarmFury_Artwork/Merch_Mockups/jobs.txt`). Sticker sheet, the new "Farm Crew Poster" (Ep 10
  stampede still) and the new Bumper Sticker (FARM FURY + FARMFURYGAMES.COM, Cluck and Bessie; print file
  `bumper-sticker-print.png`, 11.5x3 in at 300 dpi) come from `Tools/store-assets/make_merch_thumbs.py <out_dir>`. The
  Cannonfire Tee is a one-off edit of the existing tee photo with `Tools/storyline/assets/Logo_Cannonfire.png`, sized
  to match the Stampede tee. Masters in `FarmFury_Artwork/Merch_Mockups/`. Billy is left off the stickers: his only
  standalone art (`BillyThumbsUp.png`, `Web/billy.png`) is drawn as a cow; `Web/Characters_nobackground.png` is also
  off-model (suited duck, three sheep), don't use it for merch. Uploaded and live 2026-11-26 (10 shop cards).
- **Footer socials + search/AI findability (2026-11-28, live):** footer icons on all pages (Facebook Page id
  61597052788969, Instagram `farm_fury_games`, TikTok/YouTube `@farmfurygames`/`@FarmFuryGames`); home page got a text
  section (one card per game) and a 7-question FAQ, JSON-LD (Organization + socials, each game as VideoGame, FAQPage),
  canonical links, new title/description, and root `robots.txt`, `sitemap.xml` (9 pages), `llms.txt`. Built by a one-off
  script (not kept); edit the HTML directly. Don't name other games (Pac-Man, Angry Birds) on the site or in listings
  (user's trademark concern). Sitemap submitted in Google Search Console (property `https://www.farmfurygames.com/`, HTML-file
  verification: leave Google's `google*.html` file in public_html) and imported into Bing Webmaster Tools (2026-11-28).
- **Merch order flow (recommended 2026-11-26, nothing built):** keep the static site; each shop card links to a hosted
  store (Shopify + PayFast, since Shopify Payments isn't offered in South Africa; or WooCommerce on the existing cPanel
  + PayFast) with Printful/Printify print-on-demand. Guest checkout, prices incl. VAT, shipping/duties shown up front,
  order + tracking emails. Aim the shop at parents ("checkout for adults"), collect no children's data; SA
  consumer-law wording (company details, returns, online cooling-off) needs review. Before launch: order samples and
  replace the AI mock-ups with real photos; confirm plush is available from print-on-demand (often needs a
  manufacturer with a minimum order); simplify the logo for cap embroidery. Platform choice is the user's next decision.

**Still open:**
- Since 2026-09-25 the site and both policies name one address only, `support@farmfurygames.com`
  (was `privacy@` in the Privacy Policy, `legal@` in the Terms). That mailbox must actually exist
  (cPanel > Email Accounts / Forwarders).
- Governing law is set (Terms §13: Republic of South Africa); no court/venue/arbitration clause exists.
- Privacy Policy §06 (Analytics) describes Unity Analytics and its 5 events. The statements about what
  Unity collects and that events are "not used to target ads" are unverified, and the child-directed
  setting for Analytics was never confirmed (see "Analytics" above) — needs review before submission.
- Company name: registered legal name is **Tenbucks Mobile (PTY) Ltd** (confirmed 2026-09-28); the v1.0
  policies use it. The home page footer still says "tenbucks-mobile (Pty) Ltd" (in `index.html`'s `SiteFooter`)
  until the Claude Design footer is uploaded.
- Play Data safety should declare Purchase history as collected (analytics), to match the v1.0 policy.
- App Store Connect / Play Console fields (Privacy Policy URL, Support URL, Marketing URL) must match.

## Android device testing (local build, USB + adb)

No Cloud Build exists for Android; builds are made in the Editor. Verified working 2026-09-20 on an
Honor phone (Android 14, 720x1612 portrait-native, 64px top notch), gameplay confirmed.

1. Phone: enable Developer options > USB debugging, USB in File-transfer mode, accept the RSA prompt.
2. `adb` ships with Unity:
   `& "C:\Program Files\Unity\Hub\Editor\6000.5.0f1\Editor\Data\PlaybackEngines\AndroidPlayer\SDK\platform-tools\adb.exe" devices`
   (PowerShell needs the quotes and the `&`). Expect `<serial>  device`; `unauthorized` = accept the
   phone prompt.
3. Build: Build Profiles > Android, Development Build on (needed for the ad Test Suite), Build App
   Bundle OFF (an `.aab` will not install directly), IL2CPP + ARM64. First IL2CPP build ~20 min.
4. Install/launch: `adb install -r <file>.apk`, then
   `adb shell monkey -p com.farmfury.arcade -c android.intent.category.LAUNCHER 1`.
   `INSTALL_FAILED_UPDATE_INCOMPATIBLE` = `adb uninstall com.farmfury.arcade` first.
5. Logs: `adb logcat -c`, relaunch, then `adb logcat -d`, filtered (`Select-String`) on
   `LevelPlaySDK`, `AdManager`, or `Unity`. Filter to the app with `--pid` set to the output of
   `adb shell pidof com.farmfury.arcade`; unfiltered logcat is mostly OEM noise.

**Known build flake:** one build failed inside `il2cpp.exe` with `System.AccessViolationException`
in `Mono.Cecil.Cil.CodeReader` (during C++ conversion, before any manifest step). It was not caused
by a project change; retrying the same build succeeded. If it recurs, use Clean Build, or delete
`Library/Bee/artifacts/Android` with Unity closed.

Symptom index (each was hit and fixed): installs but "No activities found" = manifest lacks the
launcher activity; `Error 2110 ... 400 Bad Request` = wrong App Key; `Error 626 Invalid ad unit id`
= a name was supplied instead of the Ad Unit ID; `509 Mediation No fill` = init and IDs are fine,
the networks returned nothing.

## Android release: signing, Play Console, ad dashboards (2026-09-21)

**Upload keystore.** Created 2026-09-21 with Unity's Keystore Manager and kept OUTSIDE the repo:
`C:\Users\Personel\Desktop\FarmFury_Technical\Keystore\user.keystore` (moved there from `Desktop\Sprites_Arcade\Keystore\` by 2026-10-19; after any move, re-point Unity's saved path in Player > Publishing Settings or the build fails with "No keystore file was found"), alias `farmfury-upload` (PKCS12, RSA 2048,
valid to 2076, SHA-256 `F4:47:66:44:AD:47:1E:B6:E6:6E:61:5C:19:12:76:D2:67:7A:60:15:7F:2C:3A:48:6E:6D:A1:1B:19:8C:1C:41`).
It is the Play App Signing *upload* key (Google holds the real signing key; a lost upload key can be reset via
Google). The password is the user's alone - never write it here, never commit the keystore. The `Key.docx` that sat
beside the keystore was moved 2026-11-13 to `OneDrive\FarmFury_Backup\Keys_and_Passwords\Passwords\` (backups of both
keystores and all other keys are in that folder too; the iOS signing files now live in `Desktop\FarmFury_Secrets\iOS_Arcade`).
Do not reuse `fizzog-release.jks` (a different app). Unity stores the keystore path and alias in
`ProjectSettings.asset` (`AndroidKeystoreName`, `AndroidKeyaliasName`, `androidUseCustomKeystore: 1`) but not the
password. Those lines were long left uncommitted (machine-specific path), but version code 5 was built with them, so on
2026-11-13 they were committed (with `useCustomProguardFile: 1` and the Android build profile) so the repo matches the
live build, as Stampede already does. Passwords are still re-entered in Player Settings each session.

**Release AAB.** Build Profiles > Android: Build App Bundle ON, Development Build OFF (the LevelPlay Test Suite
auto-launches in Development Builds), IL2CPP + ARM64, target SDK 36, min 26. `AndroidBundleVersionCode` must
increase for every upload to Play. First build (`FarmFury-1.0-vc1.aab`, 104 MB, arm64 only) was checked with
`keytool -printcert -jarfile`: signed by the upload key above. A raw AAB cannot be installed on a phone (use
`bundletool` or install from the Play internal-testing link); a sideloaded APK cannot make purchases.

**Advertising ID removed (child-directed app).** `Assets/Plugins/Android/AndroidManifest.xml` now strips
`AD_ID`, `ACCESS_ADSERVICES_AD_ID`, `ACCESS_ADSERVICES_ATTRIBUTION` and `ACCESS_ADSERVICES_TOPICS` with
`tools:node="remove"` - the Google Mobile Ads / LevelPlay SDKs merge them in otherwise, and Google's Families
policy forbids collecting the advertising ID from children. Play Console > App content > Advertising ID is
answered **No**. The first AAB was built BEFORE this edit, so any build uploaded earlier still carries the
permissions; rebuild and re-verify the merged manifest in Play Console's bundle details.

**Second AAB, version code 2 (built 2026-09-21).** `AndroidBundleVersionCode` 2, `bundleVersion` 1.0, committed.
The output file was again saved as `FarmFury-1.0-vc1.aab` (overwrote v1, 104 MB); the filename is only a label,
Play reads the code from inside the bundle. Verified locally: signed by the upload key (SHA-256 `F4:47:66:44...1C:41`),
and the merged `base/manifest/AndroidManifest.xml` contains no `AD_ID` or `ADSERVICES` strings (remaining permissions:
network state, internet, wake lock, foreground/job service, DUMP, READ_BASIC_PHONE_STATE, all SDK-merged). The version
code cannot be read from the binary manifest here; confirm it on upload in Play Console. Uncommitted on purpose:
the keystore path/alias and `androidUseCustomKeystore` lines in `ProjectSettings.asset` (machine-specific),
`useCustomProguardFile: 1` (not confirmed as intentional; `proguard-user.txt` exists), the Android build profile
(deployment target/build type) and Game.unity/prefab churn from platform switches. Do not commit those blindly.

**First update, version code 3 (2026-09-24).** Production was already submitted, so the next release is an update: `AndroidBundleVersionCode` 3 (committed alone; `bundleVersion` left at 1.0 because iOS shares it). It carries the Level Complete unlock-screen fix and the dev-only analytics logging, which is compiled out of this release build. Upload it as a new production release. If the first release is still in review, it's unconfirmed whether a new release is queued behind it or replaces it and restarts review; checking the Publishing overview before uploading will show which. Test analytics with a separate Development Build APK, not this AAB.

**Second update, version code 4 (2026-10-19).** Carries the ability changes (Ducky's Water Spout, Gerald's Feather Burst only, Billy's Mud Sling); `bundleVersion` still 1.0, so Play shows the same version name. Build the AAB locally as before (Development Build OFF, App Bundle ON) and upload as a new production release.

**Third update, version code 5 (2026-11-05).** Carries the "Arcade" home-screen name (`ArcadeAndroidBuild`, first build to include it - check the label on the phone) plus everything in vc 4; `bundleVersion` 1.0.1 (shared with iOS 1.0.1). Unknown whether vc 4 ever reached production or stayed in internal testing; the user's account was on the internal-testing list, so Play served them the testing build. Upload vc 5 as a production release.

**Launch (2026-09-21).** All Play Console forms, listing, IAP testing and mailboxes were confirmed complete by the
user, who chose to promote to Production. Ads are switched live only AFTER approval: AdMob "Add store" for the Android
app, then LevelPlay Store availability = live; allow 24-48 h for fill. A first review of a child-directed app can be
slow, and each ad SDK must be Families-certified. Not yet recorded here: review outcome, rollout percentage, and
whether ads fill after the store is linked.

**Live on Google Play (confirmed 2026-09-28)** - the public listing shows Install, "Contains ads", "In-app
purchases", category Arcade (plus Family). Ad switches the same day:
- LevelPlay Android app: Store availability set to Live (category "Arcade: Other Arcade"); dashboard shows 3
  active ad units. ironSource bidding can fill without AdMob.
- AdMob Android app: store linked (Google Play, `com.farmfury.arcade`); App verification "Not verified" and
  Approval status "Requires review" pending the app-ads.txt crawl (see the website section). Next: Verify app,
  then request review. Expect limited AdMob fill until approved.
- If there are no ads 24-48 h after AdMob approval, build a Development APK and read the LevelPlay Test Suite.

**Play Console status.** Organisation account (the ~12-tester/14-day closed-test rule for new personal accounts
does not apply). App `com.farmfury.arcade` exists; the AAB went to Internal testing; all 22 in-app products were
created from `IAPManager` (IDs, one purchase option each, prices in `IAPManager.FallbackPrices`: `remove_ads`
$4.99; `coins_100/500/5000/15000` $0.99/$3.99/$9.99/$19.99 as consumables; 5 hats and 6 trails $1.99; 3 worlds
and 3 machines $3.99, all non-consumable). Products must be Active, licence testers added, and purchases tested
from a Play-installed build. Still to do before production: App content forms (target audience including
children, ads = yes, content rating, data safety), store listing (text, 512 icon, 1024x500 feature graphic, >=2
screenshots), then a production release. Listing drafts (title `Farm Fury: Arcade`, short + full description) and
per-product names/descriptions were written in conversation, not saved in the repo.

**Data safety vs the live privacy policy (v0.3).** Compared 2026-09-21; the policy was deliberately left
unedited. Known gaps to fix in the policy when convenient: (1) it says analytics are not tied to anyone but
Unity Analytics assigns an anonymous installation ID; (2) IP address / approximate location seen by ad and
analytics services is not mentioned; (3) the Purchase analytics event sends product ID and price, so declare
Purchase history as collected (analytics), not "Google Play handles it"; (4) crash/diagnostic data is not
mentioned; (5) no explicit deletion-request sentence (email `support@farmfurygames.com`); (6) the page still
says "Draft - pending legal review". Check each ad SDK's own data-safety disclosure before answering "shared".
Declaring the audience as 13+ was considered and rejected: Play judges the actual content and the GDD targets
8-45, so the app stays child-inclusive (Families policy, Families-certified ad SDKs only).

**Ad dashboards verified (2026-09-21).** LevelPlay Android app `FarmFury_Arcade`: three active ad units
(`Banner_Android` `z21kopbcwhbr6eyo`, `Interstitial_Android` `4q8wtohlyb0jf4oo`, `Rewarded_Android`
`to4jdxfmxjycdnfv`), each with 2 networks and 1 mediation group, matching `Game.unity`. Instances: Google
(AdMob, bidding, app ID `ca-app-pub-1264425755955045~5627051526`) and ironSource (bidding) are active for all
three formats; Unity Ads is not set up. AdMob's three Android ad units are `.../4094738734` (banner),
`.../5824889897` (interstitial), `.../5993933367` (rewarded) and are entered in the AdMob instances.
Nothing is misconfigured, yet the internal-testing build showed no ads: expected causes are the AdMob app having
no store linked ("Limited ad serving"), child-directed traffic removing most demand, and LevelPlay's Store
availability still "Not live yet". Plan: publish, get approval, then AdMob "Add store" for Android and set
LevelPlay Store availability to live. If ads still do not fill after 24-48 h, build a Development APK and read
the LevelPlay Test Suite for a per-network reason. The legacy Unity "Placements" page (app keys 800356804/
800356807) is the old registration and is ignored by the game.

**iOS** is unchanged: still blocked on Unity DevOps free build minutes; bump `buildNumber.iPhone` before the
next Cloud Build.

## Shorts content pipeline (Tools/content-pipeline)

Started 2026-09-24: record gameplay from the Android phone and cut it into TikTok / YouTube Shorts.
**Status (end of 2026-09-30):** recording, highlight detection, rendering and step 3 are built.
TikTok account **@farmfurygames** exists and is a Business account (approved 2026-09-30); YouTube handle
not confirmed. **Posting route chosen: manual scheduling in TikTok Studio** (tiktok.com > Upload >
Schedule, up to 10 days ahead), not API uploads - a scheduler-service API and an own TikTok developer app
were offered and declined, so don't build an uploader unless asked. Target 2-3 posts a day.
- **Step 3, `plan_posts.py`.** Writes a caption + hashtags per rendered short (templates per kind, run
  through `check_wording`; CTA "free on Google Play, link in bio"), orders them so dodge-and-collect
  shorts (`mix_*`, `short_*`) alternate with ability/power/unlock/combo ones, assigns them to daily slots
  (default 2/day at 07:30 and 18:30; `--per-day 3`, `--times`, `--start`, `--dry-run`), and writes
  `plans/<start>.html` (time, file, caption with a Copy button) plus `ledger.json` so a short is never
  planned twice. Both outputs are gitignored. One 5-minute session gives ~9 shorts, so 2-a-day needs
  about two short recording sessions a week.
- **First sheet:** `plans/2026-10-01.html`, 9 posts, 1 Oct 07:30 to 5 Oct 07:30. Whether they were
  scheduled in TikTok Studio, and whether the headline/CTA overlay sits clear of TikTok's own buttons on
  the first live post, are not yet confirmed.
- Weekly loop: record -> `make_shorts.py` -> `plan_posts.py --start <first empty day>` -> schedule in
  TikTok Studio with "Disclose post content > Your brand" on.
- **Highlight markers.** `Core/HighlightMarkers.cs` - `HighlightMarkers.Mark(type, details)` logs
  `[Highlight] type=... ms=<phone unix ms> key=value` lines. It is `[Conditional]` on `DEVELOPMENT_BUILD`/
  `UNITY_EDITOR`, so the calls (and their argument evaluation) are compiled out of release builds.
  Called from GameManager (level start/complete/failed with reason, revive, world unlock), PlayerHealth
  (death), UnlockManager, ComboSystem, PowerPelletManager, AbilityBase.TryActivate, RobotBase.
  TransitionToDefeated and ChaseScoreManager (full chain). A dev-only `HighlightNearMissWatcher`,
  created at runtime by `[RuntimeInitializeOnLoadMethod]` (nothing added to Game.unity), marks a hostile
  robot within 1.4 tiles of the player.
- **Scripts.** `record_session.py` records with scrcpy (portable 4.1 copy in the gitignored `bin/` next to a
  portable ffmpeg, because winget isn't available on this PC; `--no-window`, `--record` to .mkv, which survives an abrupt
  stop) plus `adb logcat -v epoch Unity:V *:S`, and measures the phone-PC clock offset;
  `parse_markers.py` writes `markers.json` and ranked `clips.json`. Sessions go to the gitignored
  `sessions/` folder. See the folder's README.
- **Honor phone silences app logs.** The test phone has `persist.log.tag=S`, which drops every log tag
  not explicitly allowed, including `Unity` - so no Unity lines (markers, `[AnalyticsManager]`, etc.)
  appear in logcat at all. `adb shell setprop log.tag.Unity V` fixes it until the next reboot;
  `record_session.py` sets it at the start of every session. The first recording (2026-09-24) produced a
  video but an empty log because of this. This may also explain earlier "no log output" confusion when
  checking analytics/ads on this phone: run the setprop first.
- **Rotation corrupts seeking.** The first real recording started with the phone upright, so the .mkv
  held 134 portrait frames (720x1600) and then landscape (1600x720). Any seek (`ffmpeg -ss`) decoded to
  grey garbage; only a decode from the start worked. `record_session.py` now opens the game first, records
  with `--capture-orientation=@` (lock to the starting orientation) and `--video-codec-options=
  i-frame-interval:int=1`, and then runs `normalize_video.py`, which re-encodes `raw.mkv` from the start
  to `video.mp4` (fixed landscape size, keyframe every second, ~8x realtime). The orientation lock and
  keyframe option are untested on a device; the re-encode was tested on the rotated session.
- **Verified 2026-09-24 on the Honor phone (session 20260924-170129):** 50 markers over 5 min; frames
  pulled at marker times matched (Level Complete screen ~0.5s after `level_complete`, pellet bar + "800"
  at `full_chain`, the New Character (Percy) screen after `character_unlock` - which also confirms the
  Level Complete unlock-screen fix on a device). Timing is within about a second. Clock offset phone-PC was
  about -2.1 s. `full_chain` is now scored by robot count, since 2-robot levels make it routine.
- **Decimal commas.** The phone's locale wrote `seconds=33,6`; `HighlightMarkers.Mark` now takes a
  `FormattableString` and formats with `FormattableString.Invariant`. Not compiled yet (Unity was open).
- **Step 2 (`make_shorts.py`, 2026-09-24):** renders the top clips (deaths skipped by default) to
  1080x1920 shorts: a centre crop of the landscape frame (1.3 x height, which holds the maze and cuts off
  the D-pad/HUD and the "Development Build" watermark), blurred background, a Pillow-drawn overlay
  (Bangers.ttf headline from `hook_text`, Logo.png + "FREE ON GOOGLE PLAY"), `loudnorm` to -14 LUFS,
  0.4 s fades. Headlines are templates; AI-written captions are the next step. Only Google Play is
  named, since iOS isn't live.
  Reworked the same day: every short opens with `landing.png` (1.5 s, slow zoom, Theme.mp3), and three
  kinds are made - `mix_01` (best 3 non-unlock clips, strongest first, each cut to 8.5 s, ~25 s total),
  `short_NN` (one clip lengthened to 12-18 s) and `unlock_<name>` (8 s lead-in, then a still of the
  unlock card held 2.5 s with the game audio continuing; the card is taken 3.3 s after the marker,
  measured once). Each segment is rendered separately and joined with the concat filter; every input
  needs `setsar=1` first because zoompan output has a near-1 pixel aspect that concat rejects. About
  2 minutes for all five from one session.
  **Messaging rule (user, 2026-09-24):** the shorts sell dodging the robots and collecting every crop,
  not chasing robots; robots are never killed or eaten (and "zap" was also rejected as the focus). Kids
  and families audience. `make_shorts.py`'s `check_wording()`/`AVOID_WORDS` refuses a
  headline containing those words; route any AI-written captions through it too.
  Ranking follows the same idea: `near_miss` and `level_complete` weigh most, `robot_defeated` least.
  A near miss only counts if no death follows within 2 s and no ability/robot defeat happens within 1.5 s
  - all three near misses on the first recording were Bessie's Ground Slam, not dodges. Decimal commas
  from pre-fix dev builds (`1,39`) are converted in `parse_markers.py`.
  The user also wants the rest of the game shown alongside (2026-09-24): `ability_<name>` (first clean
  use of each animal's special move; `ABILITY_NAMES` maps the logged class name to character + move -
  Ducky's "Skip Shot" is marketed as "Water Skip" because "shot" is on `AVOID_WORDS`), `power_crop`,
  `combo_<name>`, and `mix_02_whole_game` (one of each). The shorts folder is no longer wiped between runs.
  2026-10-01: every short now opens with a 2s logo fade-in/out intro and ends with a 3s end card
  (Google Play + farmfurygames.com). Added `swap_<character>` and `mix_03_swaps` shorts, driven by a new
  `character_swap` marker in `CharacterManager.SwapCharacter` (not compiled or in a device build yet) or,
  for older sessions, a hand-written `swaps.json` (session 20261001-150832's times were found by matching
  frames against the Choose Character screen).
  2026-10-06: `make_animated_shorts.py` turns Kling AI character clips (square, silent, opening on ~1 s of the
  reference sprite on black) into shorts with the same intro/headline/CTA/end card, game music underneath
  (`CLIPS` list: file, black `skip`, headline, music track, caption). The music is one track laid over the
  whole joined short (`replace_music`: 0.5 s fade in, 3 s fade out over the end card), not per segment -
  per-segment music restarted at each cut and sounded broken. All four use Theme.mp3 (user's choice;
  Wheatfield.mp3 also has a near-silent break at 11.5 s). Output goes to
  `sessions/kling-20261006/shorts/animated_*`; `plan_posts.py` has an `animated` kind and uses each
  short's own `caption_body`. First 4 (Cluck x2, Bessie x2) planned for Oct 15-16, sheet `plans/2026-10-15.html`.
  Tooling gotcha: in this Bash tool, ``-style backslash sequences inside a heredoc were turned into
  control characters () when writing Python; build such strings with chr(92) or use the Edit tool. Frames checked from the first render (opener, Level Complete,
  held Percy card, mix); the full videos were not watched.
  2026-10-08: `plan_posts.py` also writes a **YouTube Shorts title** (on-screen headline + "| Farm Fury:
  Arcade", max 100 chars; repeats across sessions numbered "(Round N)", numbered over all rendered shorts
  so a title is the same on every sheet) and **description** (Play link `utm_campaign=shorts`, `#shorts`
  + hashtags) next to each TikTok caption. `--youtube-backlog` writes `plans/youtube-backlog.html` for
  every rendered short (31 on 2026-10-08) to back-fill the YouTube channel. The channel itself
  (`@farmfurygames`, setup steps in `channel-kit/SETUP.md`) had not been confirmed as created.

- **Stampede gameplay (2026-11-15).** `record_session.py --game stampede` opens/records `com.farmfury.stampede`
  (`session.json` records the package). `make_gameplay_short.py --game stampede --world 0..5` uses Stampede's
  `UI/Badge_*.png` shields and `Audio/Music/<World>.mp3` (paths into the Stampede repo, `STAMPEDE_WORLDS`), a
  blurred frame of the recording as the badge backdrop (Stampede's world art has its name baked in), a crop that
  cuts off Stampede's full-width control bar and top coin bar (`make_shorts.CROP_FILTER`), the Stampede logo in
  the bottom bar (`make_shorts.LOGO`, wide logos kept to aspect), and a Stampede-only end card
  (`build_end_card(stampede_only=True)`). Meadow Ruins 01-05 cut from session `20261115-064849` (Play build, no
  markers; moments found by matching Stampede's own SFX, then frame checks), filed in
  `Episodes/singles/Meadow Ruins/`.
- **Gameplay-short template, v3 (2026-11-05, `make_gameplay_short.py`).** Replaces the old gameplay
  shorts (all deleted, including the TikTok uploads). Each short is: the storyline opener (8-voice
  "Farm Fury!" over the line-up, FARM FURY/Arcade/Stampede logos), the world's Level Select sign over
  its blurred backdrop (1.8 s), one continuous gameplay window (~10 s, headline on top, small
  "FARM FURY: ARCADE / FREE ON APP STORE & GOOGLE PLAY" bar), then the Arcade end card
  (`make_episode.wrap_video(..., arcade_only=True)`). No Level Complete card, no "WORLD 1" text.
  The world track is found in the recording by FFT cross-correlation (`find_music_position`; the
  recording is very quiet, gain ~0.008), so the badge music runs straight into the gameplay and on
  under the end card. Pick windows with no power crop (EatRobot.mp3 replaces the music for 9.5 s) and
  check frames: the power bar shows 0.5-2 s before its marker. End-card shout lands ~1 s after the
  card (`WRAP_SHOUT_DELAY` 0.97, user-tuned); episodes keep their own timing. Output
  `<session>/shorts_v3/<name>.mp4` + `.json`. Five made from Corn Field footage: Ducky water skip,
  Percy swap (no power shown: his only roll in the footage coincides with a death), Woolly clones,
  Bessie slam, Cluck egg drop. Horace/Gerald/Billy need new footage.
- **Fast-start test (2026-11-17), after the first analytics read** (TikTok drop-off at 0:02 on every post, inside the
  opener; ~85% of YouTube Shorts viewers swipe away at once; 0 installs; see memory `project_video_performance_2026_11_17`):
  `make_gameplay_short.py --fast-start` drops the opener and world badge, starts on gameplay, shows
  `FAST_START_TEXT` ("FREE GAME!|FARM ANIMALS VS ROBOTS", `|` = line break in `make_shorts.fit_font`) for 2.5 s, then
  the hook; end card unchanged (`make_episode.wrap_video(opener=False)`). User approved the test and asked for all of
  Meadow Ruins 01-05 in it (same windows as before, 17-21 s each; 02's hook changed to "BESSIE DROPS INTO A SECRET
  ROOM!" - the clip shows a secret room, not just a floor break). They replace the files in `singles/Meadow Ruins/`;
  the old-template versions are in its `old_template/` subfolder. Use `--fast-start` for all new Stampede gameplay shorts.
  Not posted yet: compare TikTok avg watch time / drop-off and YouTube "stayed to watch" with the old template.
- **Launch schedule, `plan_launch.py` (2026-11-05, revised).** Every morning 07:30 the next gameplay short, world by world in number order (`WORLD_ORDER`, 10 per world, files found in `Episodes/singles/<World>/`); Tuesday and Saturday 16:30 the next episode; six story singles on other afternoons next to their episodes (`SINGLE_DAYS`). From Sat 7 Nov it runs 30 days to Sun 6 Dec (Ep 9 on Sat 5 Dec). Corn Field 01-10 and Vegetable Patch 01-10 are in (mornings 7-26 Nov); Orchard 01-10 is needed by Fri 27 Nov (first "to record" morning on the sheet). The Ground Slam story single moved to Fri 20 Nov so it doesn't share Thu 19 Nov with Vegetable Patch 03 (also a ground slam); after that mornings continue through the remaining worlds and Tue/Sat afternoons are for Chapter 2 (Stampede). Re-run after rendering: new shorts are picked up automatically (plain caption from the file title unless added to `CAPTIONS`). The 4 older `animated_*` shorts are left out. Sheet: `plans/launch-2026-11-07.html`.
  **Revised 2026-11-15:** Arcade gameplay stops after Orchard 10 (user: enough Arcade); `WORLD_ORDER` is
  Corn Field/Vegetable Patch/Orchard (10 each) then the six Stampede worlds (`PER_WORLD` 5 each, own captions/
  `STAMPEDE_CTA`/`ST_TAGS`). New slot kinds: `("cos", key)` cosmetics singles (`COSMETICS`), `("review", n)` Scout
  Reviews in a third 12:00 `MIDDAY` slot. Stampede gameplay and Ep 10 only from `STAMPEDE_FROM_DAY` (Tue 8 Dec).
  A slot whose file doesn't exist yet shows as "TO MAKE".
- **Instagram + Facebook Reels (2026-11-14, `plan_meta.py`).** Same videos and order as `plan_launch.py`, aimed at the UK/US: gameplay short 20:00 SAST, episode/single 01:00 SAST the next date; Instagram caption (5 hashtags, link in bio) + Facebook caption (plain link) per post, plus Page/Instagram setup steps. Sheet `plans/meta-2026-11-21.html` (30 days from Sat 21 Nov). Scheduled via Meta Business Suite; accounts not yet created.
- **Meta relaunch (2026-11-26).** The duplicate Facebook account that owned the Farm Fury Page was disabled, taking
  the Page and all its uploads with it; Instagram survived. The user will make a new Page from his personal profile,
  a new Business Suite portfolio, reconnect Instagram, and clear any old scheduled Instagram posts, when back in
  South Africa (no start date yet). For it, Arcade gameplay was cut to **5 shorts per world** and re-rendered
  `--fast-start` with the three-game end card, filed in `Video/Episodes/gameplay_fast_start/<World>/<World> 0N -
  title.mp4` (renders are `fs_*` in each session's `shorts_v3/`; originals and the TikTok/YouTube schedule untouched):
  Corn Field = Cluck egg, Bessie slam, Woolly clone, Ducky water skip (start 354.6 s, after the swap screen), collect;
  Vegetable Patch = Horace throw, Meet Gerald, Percy on the move, Horace dodges, collect carrots; Orchard = Billy,
  Ducky spout, Percy roll, Gerald feathers, outrun. The Earthquake Roll combo was dropped (swap screen mid-clip; with
  fast-start there's no badge to hide it). Stampede already has 5 per world in this style. Next: rebuild
  `plan_meta.py` from the new start date (slower first two weeks, new-style shorts + carousels first, episodes after);
  Claude can load posts through Business Suite in Chrome once the user is logged in.
  **2026-11-28: Instagram `farm_fury_games` connected to the Page in Business Suite** (2FA regained via Meta
  Account > Login and security, then linked from the Instagram app's Edit profile > Page). **Same day: 16 reels
  scheduled on BOTH Facebook and Instagram, 29 Nov 20:00 to 7 Dec 01:00 SAST**, same content/dates as TikTok/YouTube
  (`plan_launch.build_days(date(2026,11,7))`, Meta times 20:00 gameplay / 23:00 review / 01:00 next-day episode or
  single, captions from `plan_meta.captions`). Files over 10 MB re-encoded to 720p copies in
  `Video/Episodes/meta_upload/` (browser upload limit). **Extended the same day to 18 Dec 01:00 (42 posts, 84 items,
  all captions verified), matching YouTube**, incl. the 5 carousels as photo posts (JPG copies in each
  `Carousels/<key>/meta_jpg/`; Instagram caps carousels at 10 images, so Story So Far drops its end slide 11).
  Next Meta load: from 18 Dec 20:00.
  Business Suite automation gotchas: reel captions entered in the reel composer DON'T save, whether typed or pasted
  (the editor shows them, the scheduled reel has none). What works: schedule the reel, then Content > Scheduled >
  open the item > Actions > Edit Post/Edit Reel, paste the caption with a synthetic `paste` ClipboardEvent, save.
  Photo/carousel posts made in the normal post composer keep pasted captions. Verify in Content > Scheduled (each
  row's checkbox aria-label holds the caption; `Tick item with caption ""` = empty). The file picker is bypassed by
  patching `HTMLInputElement.prototype.click` and using the file-upload tool on the captured input. Audience
  restriction (geo) is greyed out for reels, so US/Europe targeting is by posting time only.
  **2026-11-27: new Page created** from the user's personal profile: "Farm Fury Games"
  (`https://www.facebook.com/profile.php?id=61597052788969`), category Video game, website farmfurygames.com,
  email support@farmfurygames.com, logo `FarmFury_Artwork/Logo/Logo_game.png`, cover `channel-kit/facebook_cover_v3.png`,
  bio set. Business portfolio "Farm Fury Games" created the same day (business_id 2317762935672168, Page asset_id
  1422213234314115), holding only this Page; the user's other Page, Fizzog SA, was deliberately left out. Instagram
  was still NOT connected to the Page afterwards (Business Suite showed "Connect Instagram"), though the user believed
  it was linked; next: connect it (user logs in), then schedule. Instagram login is blocked by 2FA set to an
  authentication app the user doesn't have (no backup codes found yet); options given: backup codes, an old device
  still logged in, or Instagram's identity recovery. Relaunch schedule built: `plan_meta_relaunch.py` ->
  `plans/meta-relaunch-2026-11-28.{html,json}`, 14 posts, one a day 20:00 SAST (US/Europe audience), carousels
  Mon/Wed/Fri + fast-start Arcade shorts; NOTHING loaded yet: Chrome got logged out of Facebook (two saved
  "Marius Bonthuys" profiles on the login screen; the spare one may be the old disabled account). Since the
  28 Nov 20:00 slot will have passed by the next session, re-run with a later `--start`.
  Same day: YouTube loaded with the 16 small-file Shorts 5-17 Dec; episodes/reviews (20-32 MB) not yet, because the
  Chrome upload tool takes files under 10 MB only (a local-server workaround was blocked by Chrome's local-network
  permission, which Claude must not grant). **The user will upload those himself later:** Ep 9 (5 Dec 16:30), Scout
  Review 5 (7 Dec 16:30), Ep 10 (8 Dec 16:30), Scout Reviews Stampede 1 (10 Dec 16:30), Ep 11 (12 Dec 16:30), Scout
  Reviews Stampede 2 (14 Dec 16:30), titles/descriptions from `plans/launch-2026-11-07.html`. The 12:00 photo-post
  slots on YouTube (Posts) are also not loaded. TikTok is loaded to Sun 6 Dec. YouTube upload automation that worked:
  fill title/description via `execCommand('insertText')`, audience NOT_MFK radio, `#step-badge-3`, expand schedule,
  type the date then a real Enter key, open the time list with real clicks (often needs 2-3) and click the option
  found inside the shadow DOM (`tp-yt-paper-item`), check date/time before pressing `#done-button`. `plan_launch.py` YouTube descriptions now link Stampede posts to
  Stampede's stores (they linked Arcade before) and Ep 10+/true shorts to both games.
- **Launch went live 2026-11-07.** As of 2026-11-17 everything is loaded and scheduled on all four
  platforms (TikTok, YouTube, Instagram, Facebook) up to and including Fri 4 Dec (Machines cosmetics
  single). Next to schedule: Sat 5 Dec (Ep 9) onward. TikTok Studio allows 10 days ahead. The sheet (re-made 2026-11-15) runs to Wed 16 Dec: cosmetics singles Hats Sun 29 Nov / Trails Wed 2 Dec /
  Machines Fri 4 Dec (narration to record first); Arcade gameplay ends at Orchard 10 (Sun 6 Dec); The Scout
  Reviews 1-5 (made 2026-11-15, `Episodes/scout_reviews/`, `make_episode.py --episode rv1..rv5`) go in a third
  12:00 midday slot (`MIDDAY` in plan_launch.py) the user inserts between existing posts: Mon 16, Sat 21, Thu 26
  Nov, Tue 1, Mon 7 Dec; then Chapter 2: Ep 10 The March Tue 8 Dec with Stampede gameplay mornings from the same
  day (5 per world, Meadow Ruins 01-05 to Sat 12 Dec). No Stampede content goes out before Ep 10
  (`STAMPEDE_FROM_DAY`). From Stampede renders on, the opener must also show Farm Fury: Cannonfire (in review). YouTube is scheduled by hand in Studio at the same times (titles/descriptions from the launch sheet; for episodes use the fuller
  `Episodes/thumbnails/descriptions.md`, see below). Gameplay posts use the sheet's text as-is.
- **One channel for every Farm Fury game (2026-11-06).** @farmfurygames on TikTok and YouTube covers
  Arcade, Stampede and later titles; the user changed both profile pictures to the new **Farm Fury
  Games** logo (`FarmFury_Artwork/Rough_Icons/Logo_game.png`, 500x500; a faint mark in its bottom-right
  corner still needs cleaning in the source). Channel art in `channel-kit/`:
  `youtube_banner_franchise.png` (2560x1440: website hero background + `Web/Characters_nobackground.png`
  cast, logo left, Arcade + Stampede logos right, "FREE ON THE APP STORE & GOOGLE PLAY" - the user wants
  both games shown on both stores, Stampede's App Store resubmission being in review), `youtube_watermark.png`
  (150x150), `youtube_banner_franchise_v2.png` (2026-11-06, characters removed per the user: website's empty
  farm backdrop dimmed to ~40% + the three logos and store/website text, made by `make_banner_v2.py`; whether
  uploaded is unconfirmed; superseded 2026-11-20 by `make_banners_v3.py <folder with backdrop-main.png>` ->
  `youtube_banner_v3.png` (2560x1440) + `facebook_cover_v3.png` (1640x624) + `instagram_post_v3.png` (1080x1350 pinned post, Instagram has no banner), same look with the Cannonfire logo
  added as a third game and the faint dark boxes behind the game logos removed (logo pixels with alpha < 40
  are stripped); `backdrop-main.png` comes from the website zip's `assets/brand/`), and two general thumbnails from the opener still (`thumbnail_vertical_1080x1920.png`, used for
  gameplay posts; `thumbnail_landscape_1280x720.png`). The older `youtube_banner.png`/`profile_picture.png`
  and SETUP.md's texts are Arcade-only and outdated. Stampede on Google Play:
  `https://play.google.com/store/apps/details?id=com.farmfury.stampede` (package from the Stampede
  project; page answered 200 but the listing title wasn't checked). Use `#farmfury #farmfurygames` plus a
  game tag. Shorts thumbnails can only be set from the YouTube mobile app.
- **Episode thumbnails + descriptions (2026-11-06):** `Video/Episodes/thumbnails/ep01..ep09_thumbnail.png`
  (1080x1920: FARM FURY logo, red EPISODE n chip, a frame from the episode, the episode's hook text; frames
  in `_src/`, Eps 1/5/8/9 use a later, stronger shot) and `descriptions.md` (YouTube title, kid-friendly
  text with a "Next" lead-in, shared franchise footer with Arcade + Stampede links). Not in the repo.
- **Cosmetics shorts (2026-11-06, drafts):** `make_episode.py --episode hats|machines` ->
  `Episodes/singles/cosmetics_dress_up.mp4` and `cosmetics_machines.mp4` (19.7 s each, music only, Shop
  category banners `Hats&Caps.png`/`Trails.png`/`machine.png` via `banner` with an absolute path,
  Arcade-only end card). Clips in `Video/Cosmetics_Clips/` (jobs.txt): Bessie cowboy hat, Cluck crown,
  Percy rainbow ribbon, Cluck tractor, Bessie milk tanker, Horace hay baler; Ep 5 3D stills + the game's
  hat/machine art as refs, sunny daytime, all first takes, 198 credits (6 stills + 6 x 4 s Turbo). Kling
  balance ~41 after this (the account showed 239, not the 430 the user expected). Still to add: a
  `gameplay` shot of the real items, recorded by the user in the Editor (Debug > Unlock All Cosmetics),
  before the end card. Not scheduled yet.
- ffmpeg gotcha (fixed in `make_episode.py`): a bare `apad` before `atrim` hangs; use
  `apad=whole_dur=`. This was probably the singles render hang.

## Storyline series (Tools/storyline, branch `marketing/kling-storyline`, 2026-10-15)

An animated marketing series, "The Night the Robots Came", made clip by clip in Kling AI and narrated
by Cluck and Bessie. `FarmFury_Storyline_Kling.md` holds the story, character bible (personality,
catchphrase, power origin per character, robot "angles"), style lock + negative prompt, reference
images, and ~70 clips across Eps 0-9 + end card. `FarmFury_Voice_Script.md` lists every spoken line
by character (~100 recordings; Cluck 32, Bessie 35), with a voice brief per character and delivery
notes; 👄 marks the Ep 3 lip-sync close-ups. Plan: one fixed ElevenLabs voice per character, lines
acted by the user and converted with speech-to-speech; robots via text-to-speech + effects; Kling's
own clip audio used only for ambience (it makes a new voice per clip). ElevenLabs commercial
licensing not yet checked.
- **Voices (2026-10-16):** ElevenLabs takes live in `FarmFury_Artwork/Video/Eleven_Audio`
  (`<character>_<clip>_<take>.mp3`); Ep 0-1 and E.1 recorded. `Tools/storyline/make_animatic.py`
  renders `Storyline_Animatic/ep00-01_animatic.mp4` (voices over game stills, captions, the Combine's
  0.3/1.4 lines from `Robot_Voices`, ~59 s, no end card -
  that waits for the App Store badge). Bangers has no "…" glyph; captions swap it for "...".
  `Tools/storyline/narrate_clips.py` renders narrated story videos to `Video/Narrated/`: the Kling clip
  full frame as-is, voice phrases cut from a take and dropped in at set moments, a quiet music bed
  ducked under them. **These are standalone story videos - never put them in the gameplay-short
  template** (logo intro, headline, store bar, blurred frame, end card); the user rejected that.
  Each line is its own take in its character's voice (re-recorded 2026-10-16; the first takes had
  cross-character lines in the wrong voice).
  All ~100 animal lines were recorded on 2026-10-16 and transcribed against the script; still open: Woolly
  6.6 needs 3 takes for the clone layer, `cluck_9.5`'s "Combo" may be too quiet. **Robot voices:** the
  user makes each robot as a plain ElevenLabs Voice Design voice (descriptions in the voice script's
  Robots section), saved as `robot_<name>_<clip>.mp3`; the robot effects (pitch, metallic ring, echo,
  glitch, the 5-voice 4.6 layer) are added by `Tools/storyline/robot_fx.py` -> `Video/Robot_Voices/`.
  ElevenLabs ran out of quota after Combine and Drone, so Scout/Drifter/Harvester/Patrol and all five
  4.6 lines are Windows TTS placeholders (David/Zira, `robot_<name>_<clip>.wav`); an .mp3 with the
  same name replaces one on the next run. Keep the effects light on the ElevenLabs takes: a strong
  pitch shift/robotize made Combine and Drone unintelligible (check by transcription). To check takes without listening: faster-whisper transcription (decode with our
  ffmpeg and pass the array in - its own `av` loader failed with a version mismatch).
- **Status:** one storyline clip generated so far (`kling_20261015_VIDEO___Style_lo_5296_0.mp4` in
  `Desktop\FarmFury_Technical\FarmFury_Artwork\Video`; which clip it is was not checked). The Kling
  MCP is connected in Claude Code (account on the Standard plan, 15 credits on 2026-10-15, topping up
  daily). Every Kling job is charged: confirm settings with the user before each one.
- **Next (agreed 2026-10-16, waiting on the user buying Kling credits; 15 left):** make the real Ep 0-1
  video. 9 clips: 0.1, 0.2, 0.3 (5 s each), 1.1 (10 s), 1.2-1.4 (5 s), 1.5, 1.6 (10 s); expect ~20-25
  generations. Order: 1.1 first to lock the look, then the rest of Ep 1 (chain 1.2 -> 1.3 -> 1.4 with each
  clip's last frame as the next one's start frame), then Ep 0. Show the user the prompt/length/settings and
  wait for an OK before every job. Then swap the animatic's stills for the clips, trimmed to the voice
  lines; voices, Combine lines, captions, music and title card carry over; no end card until the App
  Store badge exists. Don't start until the user says the credits are in.
- **Ep 1 made (2026-10-17):** 5 Kling clips in `Video/Ep01_Clips` (A farm 14s on Kling 4.0, 140 credits; B landing 10s, C eye 6s, D robots 5s, E maze 8s on Kling 3.0 Turbo 720p, 8 credits/s; C and D start from B's last frame), joined by `Tools/storyline/make_episode.py` into `Video/Episodes/ep01_the_night_the_robots_came.mp4` (41.6s, 9:16, captions, voices, music, Kling sound as ambience; no title/end card). Credits used: 372 of 376. Ep 0 not made yet. Transcription check: lines in order; the Combine's "Target: farm" is hard to make out (placeholder TTS + heavy effect). User approved the result 2026-10-17. 2026-10-18: an end card was added (4.5 s after a 0.8 s crossfade: Farm Fury Arcade logo, "Play free now!", App Store and Google Play badges, farmfurygames.com, on the blurred poster); video now 46.1 s, maze shot held 3.0 s so the card starts after Cluck's last line. Badges are copied into `Tools/storyline/assets/`. The App Store link only works once the app is approved. 2026-10-19 re-cut (no new Kling jobs, no new recordings): 2.4 s cold open on the Combine's eye with "Every. Single. One." (cut from robot_combine_1.4) and big "THEY CAME / FOR THE CROPS" hook text; the robots clip starts at 1.9 s so it no longer jumps back to the scarecrow; sound effects from the game (Bessie's slam thud on the cold open and the landing, robot-spawn beeps on the eye and robots); music switches to the game's power-pellet track (EatRobot.mp3) from the robots' arrival; ends on ~7 s of real gameplay from session 20261001-150832 (Woolly dodging, a power crop, Level Complete) under Cluck's existing 6.11 line "Robots, meet the Farm Fury.", then the end card (both badges) with Bessie's existing E.1 "Free to play. Come help us out." (voice only, no caption, so the badges stay clear). 54.9 s. A 2026-10-15 thumbs-up clip of Cluck and Bessie was tried as the ending and dropped: wrong mood after the robots take over. `--play-only` renders a Google Play-only end card; the user wants both badges.
- **Ep 2 made (2026-10-19), "Chaos on the Farm", 53.8 s:** `make_episode.py --episode 2` (the script now holds every episode as an `EPISODES` entry; Ep 1 renders unchanged). Workflow that kept it cheap (289 credits for 7 clips, no retakes of any video): for each clip, one 1-credit still from kling-image-v3_0 (1k, 9:16) combining the animal's game art, the Ep 1 robot line-up frame and an Ep 1 farm frame as references, then one Kling 3.0 Turbo 720p 5 s video from that still (40 credits). Two stills came back as multi-panel comics; the fix was adding "A single full-frame ... movie frame (one image only, no panels, no comic layout, no borders)" to the prompt. References, stills and every job id are in `Video/Ep02_Clips/`. Structure (revised the same day per feedback: the Gerald flash-forward made his line play twice): opens on the robots leaving the Combine (Ep 1's clip D, reused via a shot `path`) with "THE ROBOTS / TOOK EVERYTHING", then straight into Gerald, one beat per animal (all lines already recorded), chaos clip, then the punchline on a freeze-frame of Cluck mid-scream (captions moved to the top for that shot via `caption_y`), then gameplay (two dodges and the New Character Ducky unlock card) under Cluck's 5.5b "So who's with me?!", end card with both badges. Robot captions now read "THE DRONE" etc. Robot lines are levelled differently from the animals' (`make_animatic.prepare_voice`): single-pass loudnorm can't measure a ~2 s clip and left the Drone ~5 dB under the animals, so robot lines get dynaudnorm plus a measured gain instead (an alimiter was tried and pulled the line ~6 dB lower). Music inputs are looped but capped with -t: uncapped `-stream_loop -1` made renders take 10+ minutes or hang. A render takes ~4 minutes.
- **Ep 3 made (2026-10-19), "The Debrief", 57.2 s:** `make_episode.py --episode 3`. Barnyard Breakdown talk show; 237 credits (5 stills + 5 Kling 3.0 Turbo clips of 4-7 s sized to the lines, no retakes). The 3.1 studio still is the set reference for the other stills, and 3.6 animates straight from it. 3.2 is free: `make_tv_replay.py` keys the green screen of a 1-credit TV still and plays Ep 1's landing behind it in slow motion with chalk telestrator marks timed to the lines. No lip-sync (user's choice): close-ups are prompted as talking. Per-shot `hook` lists give the sign-off its "NEXT: MEET THE METAL" tag; chase music is optional per episode. ~137 Kling credits left after Ep 3.
- **Ep 4 made (2026-10-19), "The Barn Meeting", 41.8 s:** the user's follow-on to Ep 3 ("Ring the bell"), in place of the planned Barn Bell; Meet the Metal moves after it and Ep 3's sign-off now reads "NEXT: THE BARN MEETING". Cheaper version: animals already gathered. 109 credits: one still of all eight (Kling's image model held all eight on-model from 8 character refs + a barn ref) animated 8 s, Bessie 5 s, and two shots that are just 1-credit stills with a slow push (`"image"` shots in `make_episode.py`). Ends on the hayloft glow and Bessie's "Every farm has a secret" with "NEXT: THE GOLDEN GLOW", then a free ability teaser from session gameplay (egg, roll, clones, slam, skip). All lines already recorded. Gerald's and Billy's powers were updated in the storyline/voice script first (Feather Burst, Mud Sling): Gerald 6.9 and Billy 6.10 need new recordings before Ep 6. ~29 Kling credits left.
- **Episode opener (2026-10-30, after a test TikTok averaged ~2.2 s watch time):** every episode now starts with a 1.6 s opener (`build_opener`: logo over Ep 4's line-up still, punch-in + shake, six-voice "Farm Fury!" shout over Bessie's thud; Bessie's take is sped up 1.5x). Episodes went to 58.1 / 57.7 / 58.8 / 43.4 s. `--opener-only` re-adds it without re-rendering; renders without it are in `Episodes/no_opener/`. Each episode's own 0.4 s fade-in still follows the opener, so there is a brief dip to black at the cut. Not tested on 3 s retention yet. FFmpeg gotcha: a bare `apad` before `atrim` here spun for 10+ minutes; use `apad=whole_dur=`.
- **Launch plan (decided 2026-10-19, nothing posted yet):** Eps 1–4 go on TikTok and YouTube Shorts once Apple approves the iOS app (the end card shows the App Store badge), one every two days in the same evening slot, gameplay shorts on the days between. Captions start "EP n |"; each platform gets a "Farm Fury: The Story" playlist, Ep 1 pinned on TikTok, YouTube "Related video" set to the next episode, TikTok brand and AI-generated disclosures on. The YouTube "made for kids" answer is the user's decision. Next production step: one video per animal receiving its power (see the storyline doc's Ep 6 table), needing a Kling top-up, Gerald 6.9 / Billy 6.10 recordings and gameplay footage of Horace, Gerald and Billy.
- **End card voices (2026-10-19, every episode):** the animals shout "Farm Fury!" together (`<Character>_farmfury.mp3` in Eleven_Audio, staggered 35 ms; 6 of 8 recorded, Percy and Woolly missing and simply skipped), then Bessie's E.1 cut and reordered to "Come help us out. Free to play."; the card stretches to fit. Ep 1 now 56.5 s, Ep 2 55.4 s. Re-render both after adding Percy/Woolly takes.
- **Next (user buying more credits 2026-10-18; superseded, Eps 2-9 are done, see below):** Ep 0 teaser, then Eps 2-9. Budget ~300-350 credits per ~40s episode on Kling 3.0 Turbo 720p (8/s, 9:16); Kling 4.0 is 10/s and slower. Copy `make_episode.py`'s SHOTS list per episode. Start i2v clips from the previous clip's last frame for continuity and trim the ~1s frozen opening (`skip`). Check each clip's frames before the next job; one version per clip.
- **Franchise rework and Eps 5-9 (2026-11-03, after Apple approved Arcade).** One marketing push for every Farm Fury game, so the storyline now sells the franchise:
  - **Opener (every episode, 3.2 s):** the eight-voice "Farm Fury!" shout with the FARM FURY logo punching in over Ep 4's line-up, then the scene dims and the Arcade and Stampede logos fade in stacked (`build_opener`; logos in `Tools/storyline/assets/`). Replaced the 1.6 s Arcade-logo opener.
  - **End card:** FARM FURY + Arcade + Stampede logos stacked, "PLAY BOTH FREE!", App Store and Google Play badges side by side, the website, all above the area TikTok/Shorts cover. Eps 7-9 are about Arcade's mazes, tunnels and combos, so they set `"end_card": "arcade"` (Arcade logo, "PLAY FREE NOW!") and don't point viewers at Stampede. A Stampede chapter is planned once Stampede is live.
  - **Gameplay removed from all episodes** (gameplay gets its own posts). Ep 1's "Robots, meet the Farm Fury." moved onto the held maze shot; Ep 2 lost "So who's with me?!" (still in Ep 4).
  - **New episodes** (Kling 3.0 Turbo 720p, no sound; stills and job ids in each `EpNN_Clips/jobs.txt`): Ep 5 The Golden Glow (67.9 s, 429 credits: the sunflower, then one 5 s power reveal per animal, each usable as a solo short), Ep 6 Meet the Metal (58.9 s, 265: a "wanted poster" per robot, robot names as per-shot hook stamps), Ep 7 Operation Harvest Home (56.0 s, ~128: the how-to-play briefing, objectives stamped on screen), Ep 8 Into the Mazes (53.8 s, ~248: one world per shot, stills made from the game's own world backdrops), Ep 9 Combo Chaos (38.1 s, 0 credits: Ep 5 reveal clips cut in tag-team pairs with the game's `Combo_*.png` banners). ~239 credits left.
  - **Script features added to `make_episode.py`:** `hook_at` (a hook stamp partway into a shot), `banner` (pops a combo banner with `Combo.mp3`), `fit` + `crop` (a square/landscape clip centred on a blurred copy of itself), unrecorded voice lines are skipped with a note, episodes can be keyed by name, and `--wrap <video>...` adds the opener and end card around an already-finished video (output `Episodes/singles/`). Hook stamps end before the next shot's crossfade so two never show at once. `chase_music` must not be on the first shot (the theme's fade-out would start at a negative time and ffmpeg fails).
  - **Singles** (standalone shorts to post between episodes): Ground Slam, Robot Celebration and Cluck's Big Day are `--episode gs|rc|cc` (`Episodes/single_*.mp4`); Robot Celebration's green screen is keyed onto the Corn Field backdrop by `make_singles_prep.py`. Victory Dance, Bell Boogie and Egg Drop already existed as narrated videos (`Video/Narrated/`) and are wrapped with `--wrap`. Ground Slam's `cluck_gs2` take was the wrong line, so it is left out until re-recorded.
  - **Ep 7's seven-worlds shot** is `make_world_map.py` (the game's world signs on a blurred chalkboard, purchase worlds dimmed with the lock tile); Kling put padlocks on the wrong fields twice.
  - **Voice:** all missing lines were recorded (Percy/Woolly "Farm Fury!", new Gerald 6.9 and Billy 6.10, Woolly 6.6 b/c, Billy 8.6 "Incoming! MUD!", ElevenLabs robot lines). The robot error line in Ep 6 puts the Scout's clear take over the five-voice layer; its caption reads "THE ROBOTS". `robot_fx.py`'s Harvester pitch was raised to 1.0 so it doesn't sound like the Combine.
  - **Kling lessons:** the robot game sprites are 2D, so stills come out as pixel art unless a 3D still is the style reference and the prompt says "NOT pixel art"; a pointer in a prompt brings a human hand ("no hands, no pointer"); "small yellow chick" drew Ducky (describe Cluck's red comb); Billy is drawn as a cow unless the goatee/horns/no-bell are spelled out; one Percy still was refused as "copyright", and a Kling-made Percy still as the reference got past it. Approved stills from earlier episodes make the best character references.
  - **Release plan:** Eps 1-9 in order, singles in between; captions/titles not written yet.
  - **Ep 10 The March made (2026-11-15), the Arcade→Stampede bridge, 60.2 s:** `make_episode.py --episode 10` -> `Episodes/ep10_the_march.mp4`. 206 Kling credits (5 Turbo videos + 6 stills, one take each, ids in `Ep10_Clips/jobs.txt`; 217 left). 10.1 animates Ep 8's last still (8.9_dawn) so the chapters join; 10.2 Overlord (silhouette) and 10.5 signpost are still+push; 10.3 is `make_stampede_map.py` (Stampede's six `UI/Badge_*.png` on Ep 7's chalkboard, snaking trail to a red-glowing Mothership). Music: Arcade Theme, then Stampede's `MeadowRuins.mp3` from 10.4 via the new per-episode `chase_track` key. All lines recorded, incl. the eight `*_10.7` "STAMPEDE!" takes and the ElevenLabs Combine/Overlord 10.2 takes (Overlord = new Voice Design voice, `overlord` FX in `robot_fx.py`; the Combine 10.2 uses a lighter per-line effect via `FX_LINE` because its normal echo made "Overlord" transcribe as "in the morning"). Final 59.2 s. Default two-game end card.
  - **Chapter 2, Stampede (written 2026-11-03, nothing generated):** Eps 10 The March, 11 New Moves, 12 Six Lands, 13 The Bosses, plus 4 singles, in the storyline doc's "CHAPTER 2" section (its own side-on daylight style lock, Stampede art as refs, the Overlord only ever a silhouette). Airs after Stampede is live on both stores. Voice lines are in the voice script's "Chapter 2: Stampede" section (49 lines + a layered "STAMPEDE!"; singles coded sd/bf/wc/pw), with Voice Design briefs for four new robots (Overlord, Commander, Storm Baron, Deep Dredger); none recorded yet. Still to do: record them, add those four robots to `robot_fx.py` (tune on the real takes), a Stampede-only end card in `make_episode.py`, ~700-900 Kling credits.
  - **Singles (2026-11-05):** all six live in `Episodes/singles/` (`bessie_ground_slam`, `robot_celebration`, `cluck_celebration`, `cluck_victory_dance`, `bessie_bell_boogie`, `cluck_egg_drop`); `--episode gs|rc|cc` now writes there directly. The 2026-11-03 hang was the bare `apad` (fixed). Ground Slam still lacks `cluck_gs2` (the take on disk is the wrong line). Gameplay shorts go in `Episodes/singles/<World name>/` as `<World> NN - <title>.mp4`: Corn Field 01-10 done (5 more cut 2026-11-05 from the two existing sessions; each `shorts_v3/*.json` now has `path` and `number`). make_gameplay_short.py still renders into `shorts_v3/`; move/rename after.
  - **Vegetable Patch 01-10 (2026-11-05)** cut from session `20261105-204640` (7 min, levels 1-9, recorded on the Play Store build, so no markers). Moments were found by matching sound effects in the recording (ability, robot-hit, death and power-crop sounds, same cross-correlation as the music) plus frame checks; the sound match missed a death once, so always check frames. Horace, Gerald, Woolly, Bessie, Percy (incl. the Earthquake Roll combo, a 5.8 s window because Percy is caught right after) and Ducky; Billy was still locked.
  - **Orchard 01-10 (2026-11-06)** cut from session `20261106-192320` (11 min; the earlier `20261106-192122` is a wrong 1-minute take, ignore it). Same sound-match method; the one-off script is not saved. Windows (start s, all 10.5 s): Billy Mud Sling 644.5 (first short with Billy), Woolly clones 305.5, Ducky Water Spout 333, Horace throw 444.5, Cluck egg 7, Percy roll 238, Gerald Feather Burst 527, Bessie slam 145, Horace dodge 482, Cluck collect 53. Captions are in `plan_launch.py` CAPTIONS. All 10 are filed in `Episodes/singles/Orchard/` (22 s each, frames checked) and the launch sheet has no "to record" slots left (mornings run Corn Field, Vegetable Patch, Orchard through Sun 6 Dec).
  - **Cosmetics gameplay (to record, user's next job):** in the Editor, Play > Debug > Unlock All Cosmetics, Game view 1600x720, record with Win+Alt+R/OBS while switching items via the in-maze Locker: 5 hats on mixed characters, 6 trails, the 3 machines with their ability reskins. Save to `Video/Cosmetics_Clips/editor/`; then add it to the Dress Up and Machines shorts and make a Trails short.
- **"The Scout Reviews" (2026-11-14, scripts only):** a review series where the Scout robot grudgingly reviews each Farm Fury game and Bessie corrects his 1-bolt rating; clearly our own characters (on-screen "A Farm Fury team production"), never presented as an independent review. Arcade: 5 videos (game, animals, worlds, combos, honest verdict for parents), script + v3-tagged lines at `Video/FarmFury_Arcade/Robot_Reviews/Robot_Reviews_Arcade_Script.md`, takes go in its `Audio/` (`robot_scout_rv<v>.<n>.mp3`, `bessie_rv<v>.<n>.mp3`). Stampede and Cannonfire next.
  **Arcade reviews made 2026-11-15:** `make_episode.py --episode rv1..rv5` -> `Episodes/scout_reviews/scout_review_0N.mp4`
  (49.7/59.7/53.2/53.1/51.7 s). Takes were saved in `Eleven_Audio/` (read from there). Scout lines go through
  `robot_fx.py` with a lighter `SCOUT_REVIEW_FX` (all checked by transcription). Picture: 5 Kling "reviewer desk"
  stills + 2 clips (freeze, glitch) in `Robot_Reviews/clips/` (85 credits, ids in its `jobs.txt`), the Scout's Ep 6
  clip, story clips, and clean gameplay cut straight from the session recordings via per-shot `"src"`. Graphics
  from `make_review_cards.py` (title card with "A Farm Fury team production", rating stamps, facts card, Daily
  Challenge and 8-combo cards). New `make_episode.py` keys: shot `"src"` (gameplay from any session),
  episode `"music_through"` (music bed doesn't stop at gameplay), `"end_line": False` (end card without Bessie's
  E.1), banner tuple optional `center_y, width`.
  **Since 2026-11-22 the Arcade reviews use `"cannonfire": True`** (three-game end card + Cannonfire opener); they need a
  re-render (`--episode rv1..rv5`) for the existing files to pick it up.
- **The Scout Reviews, season 2: Farm Fury: Stampede (2026-11-22), with Cluck and Bessie talking back.** 5 videos /
  37 lines, script `Video/FarmFury_Stampede/Robot_Reviews/Robot_Reviews_Stampede_Script.md` (facts checked against the
  Stampede project: swap any time, 3 lives, crystal apples, 6 free lands x 11 levels + boss, 3 paid lands $3.99,
  cosmetics, ads every 6 level loads + optional rewarded, Remove Ads $4.99). Voices generated in ElevenLabs through the
  MCP (voices "Scout" `yrArshEoFgmlZTLxocaL`, "Clucky Chicken" `lLdFccLPaI9MXsAgqsXY`, "Bessie Cow" `H53O9HC2yTkncW0HJE4k`,
  eleven_v4, take 1 unless transcription failed: Cluck's 5.7 take 1 said "five scars", take 2 used), ~6,000
  ElevenLabs credits; stems `robot_scout_srv*`/`cluck_srv*`/`bessie_srv*` in Eleven_Audio, job ids in
  `Robot_Reviews/eleven_sessions.txt`. `robot_fx.py` applies `SCOUT_REVIEW_FX` to `robot_scout_srv*` too. Cards:
  `make_review_cards.py --stampede` -> `Robot_Reviews/cards/` (title_srv1-5, stamps incl. "5 STARS BY CLUCK &
  BESSIE", facts, six-lands shields, bosses card; the live Commander art is `Robots/Robot_right.png`, the
  `Placeholder/Commander.png` is a 16 px square). Render `make_episode.py --episode srv1..srv5` ->
  `Episodes/scout_reviews/scout_review_stampede_0N.mp4` (review names now route to `Episodes/scout_reviews/`). No new
  Kling: the Arcade season's desk stills, Meadow Ruins + Frozen Tundra recordings, Ep 10/11 clips. Gameplay shots take
  `"stampede": True` for Stampede's crop. Opener kept on the reviews (user, 2026-11-22). Not posted or scheduled yet.
- **Cosmetics shorts split into three (2026-11-15):** `--episode hats|trails|machines` -> `singles/cosmetics_*.mp4`.
  Order: opener > the Shop's category banner on its own scene (`make_banner_cards.py`, combo sound) > the videos,
  each named by a hook stamp > end card. New Ducky Bubbles Trail clip (`c4_ducky_bubbles.mp4`, 33 credits).
  Narration lines `cluck_c1`, `bessie_c1`, `cluck_c2`, `percy_c3`, `ducky_c4`, `cluck_m1`, `bessie_m2`,
  `horace_m3` are not recorded yet (render skips them); re-render once they are, before Sun 29 Nov.
  `cosmetics_dress_up.mp4` is the old combined version, superseded.
- **Recording sheet artifact:** https://claude.ai/artifact/8Y5tf9t47JfX2BmLC8PixT lists every line still to record
  (cosmetics, Chapter 2 Eps 11-13 leftovers, new robot voice briefs); generated by a one-off script, not in the repo.
- **Kling balance after 2026-11-15:** 99 credits.
- **Status at end of 2026-11-15 (pick up here):**
  - **Cannonfire in the opener:** `make_episode.use_cannonfire_opener()` adds `assets/Logo_Cannonfire.png` as a third
    game logo under Arcade and Stampede (opener 3.8 s). On for any episode with `"cannonfire": True` (Ep 10 has it;
    add it to Eps 11+) and for every `make_gameplay_short.py --game stampede` short. Ep 10 and Meadow Ruins 01-05
    were re-rendered with it. Arcade-era renders (Scout Reviews, cosmetics) keep the two-game opener.
  - **Cosmetics shorts: DONE with narration** (19.8 / 18.7 / 22.5 s, `singles/cosmetics_*.mp4`, voices checked by
    transcribing the finished files). The first attempt hung once (ffmpeg idle, cause not found); a straight re-run
    worked, so if a render stalls, stop it and re-run before debugging. Hats' banner card was lengthened to 3.2 s
    so Cluck's c1 no longer overlaps Bessie's c1.
  - **Chapter 2 voice:** everything recorded (Ducky, Horace, Gerald, the Overlord 13.6, Commander, Storm Baron,
    Deep Dredger) except Billy's 11.8 and 12.3. The new robots still need `robot_fx.py` FX presets
    (`commander`, `stormbaron`, `deepdredger`) before Ep 13 is built.
  - **Billy's ElevenLabs voice was deleted** (user needed the slot for the robots). Proposed: delete the
    Commander/Storm Baron/Deep Dredger voices (their lines are done) and re-create Billy by Instant Voice Clone
    from `Eleven_Audio/_clone_sample_billy.mp3` (all his existing takes stitched, ~25 s); fallback is giving his
    3 remaining lines to Bessie (11.8), Gerald (12.3), Horace (15.2). User hadn't chosen yet.
  - **Chapter 3 (Cannonfire) voice lines written:** 28 lines in `FarmFury_Voice_Script.md` > "Chapter 3"
    (Ep 13.10 Overlord bridge + Eps 14-17, plus a new Woolly 15.3 line; no new voices). 13.10 is also in the
    storyline doc's Ep 13; the shot list is in `Video/FarmFury_Saga/FarmFury_Saga_Story_Arc.md`. Not recorded.
    The recording-sheet artifact still shows the old list; regenerate it for Billy's lines + Chapter 3.
  - **Eps 11-13 not built yet.** Ep 11-13 Kling clips need far more than the 99 credits left (estimate ~500-700;
    try Ep 5's reveal clips for Percy/Ducky/Horace/Gerald/Billy in Ep 11 first).
  - **Instagram + Facebook:** user started a week early; as of 2026-11-17 loaded up to Fri 4 Dec (same as TikTok/YouTube). `plan_meta.py` now
    takes the 4-slot days from `plan_launch.build_days` (Scout Reviews at 23:00 SA, own caption groups for
    Stampede/Cosmetics/Review); current sheet `plans/meta-2026-11-14.html` (start Sat 14 Nov). Scout Review 1 lands
    Mon 23 Nov 23:00. Next Meta post to load: Sat 5 Dec.
  - `Tools/maze-designer.html` shows as deleted in the working tree; not done by Claude, left uncommitted.
- **Status at end of 2026-11-17 (pick up here):**
  - **First analytics read** (TikTok + YouTube via Claude in Chrome; Meta and Play Console not checked yet): ~3.4K views,
    11 followers, **0 downloads**. Drop-off at 0:02 on every TikTok post (inside the opener); ~85% of YouTube Shorts
    viewers swipe away at once, those who stay watch 66-109%. Story clips beat gameplay; 50-60 s episodes got 8-9
    YouTube views. Five posts 14-16 Nov got 0-1 TikTok views (cause unknown). Details: memory
    `project_video_performance_2026_11_17`.
  - **TikTok bio has no link** ("free to play ⬇️" points at nothing) while every caption says "link in bio". User to add
    `https://farmfurygames.com` (Profile > Edit profile > Website). Not confirmed done.
  - **Decisions:** everything already scheduled to Fri 4 Dec runs unchanged; episodes stay as they are; new Stampede
    gameplay shorts use `--fast-start`; a third strand of 5-10 s "true shorts" is planned (list below).
  - **Next session:** user records Frozen Tundra and the other Stampede worlds on 2026-11-18. Then: cut Frozen Tundra
    01-05 with `--fast-start`, and the free true shorts from that footage (checklist in `True_Shorts_List.md`); schedule
    from Sat 5 Dec on all four platforms. Still open: user checks the 0-view TikTok posts for a For You restriction,
    Play Console store-listing visitors, Meta Business Suite numbers, Billy's voice (Eps 11-13), Kling credits for
    Eps 11-13 (topped up, held until the fast-start test shows a result).
  - Browser analytics works through Claude in Chrome (`claude --chrome --continue`); the user's Chrome is signed in to
    TikTok Studio and YouTube Studio (channel `UCQLvt4X58OHQAg0yijo7vzg`).
- **True shorts (2026-11-17, list only, nothing built).** The user's plan has three strands: story episodes (unchanged),
  The Scout Reviews, and "true shorts" (5-10 s single gags modelled on Robot Celebration, the best performer: action in
  frame 1, no opener, loopable, small bottom brand bar). ~55 ideas plus a Stampede recording checklist in
  `Video/FarmFury_Saga/True_Shorts_List.md` (ability gags, satisfying moments, robot comedy, animal personality, comment
  starters; marked REC / K-REUSE / K-NEW). About 30 are free; the 7 new Kling ones (~300 credits) wait until the free
  ones show what works.
- **True shorts + Stampede ability shorts BUILT (2026-11-22), `Tools/storyline/make_true_short.py`.** One `SHORTS`
  entry per video (gameplay windows from a session and/or Kling clips, hook, voice lines, sfx, music, end). Hook on
  screen from frame 1, no opener, small brand bar (game logo + "FREE ON APP STORE & GOOGLE PLAY") the whole time, hard
  cut to loop; `"end": "card"` adds a 1.6 s end card (alternate shorts have one, to compare), `"tag"` (ability shorts)
  puts Bessie's tag over the card. `python make_true_short.py --list | --all | --group ability|rec|kling | <names>`.
  Output: 23 true shorts in `Video/Episodes/true_shorts/` (18 Kling reuse: robot celebration, meet the 5 robots, 8 power
  reveals, Cluck panic, bell boogie, victory dance, "which one are you"; 5 from Frozen Tundra: secret room, boss fight,
  three stars, world unlocked, pick your animal) and 8 ability shorts (13.7-14.7 s) in
  `Video/FarmFury_Stampede/Ability_Shorts/`, each with a `.json` holding the post caption. Not posted or scheduled yet.
  Frozen Tundra session `20261122-172342` (Meadow Ruins boss + FT 01-09, every animal's power): its first conversion
  stopped at 5 min (window closed while normalising), re-run with `normalize_video.py`. **Its log runs ~1.8 s ahead of
  the video** (measured on two Level Complete screens and a character pick); windows are log time minus 1.8. Stampede's
  log uses old ability names (SkipDash/RearVaultThrow/PuffGlide/ChargeBreak) for Water Spout/Horseshoe Throw/Feather
  Blow/Mud Sling. Ducky's only footage is dry land, so his short uses just the "Wooo! Surf's up!" end of his take.
  **ElevenLabs is connected** (MCP server added by hand: `claude mcp add --transport http --scope user elevenlabs
  https://api.us.elevenlabs.io/v1/mcp`; the plugin's own config doesn't load). It can't delete voices. Billy was
  re-designed from his voice brief (voice "Billy the Goat", `AIwe5WeusuRWAwPWqckD`; Deep Dredger deleted by the user to
  free the slot); his `billy_ab-stampede`, `billy_11.8`, `billy_12.3` (+`_take2`s) and `billy_15.2` are in Eleven_Audio.
  End card: every true short and ability short ends on the three-game card (FARM FURY over Arcade, Stampede,
  Cannonfire side by side, "PLAY FREE!", both badges, website), which is `build_end_card(cannonfire=True)` in
  make_episode.py, also used by any episode with `"cannonfire": True` (Ep 10 re-rendered with it, 59.8 s).
- **Ep 11 New Moves MADE (2026-11-22), 53.0 s.** `make_episode.py --episode 11` -> `Episodes/ep11_new_moves.mp4`. 123 Kling
  credits (3 stills + 3 Turbo videos: Cluck Egg Launch, Woolly Cloud Step, crystal apple + Percy; one take each,
  ids in `Ep11_Clips/jobs.txt`); Bessie reuses Ep 10's 10.6a, Percy/Ducky/Horace/Gerald/Billy their Ep 5 reveal clips
  (night/barn next to daytime Stampede), 11.0 the Ep 10 signpost still. **515 Kling credits left.** User chose Ep 11
  first, then review before Eps 12-13 (~460 credits est.). **make_episode.py no longer xfades every clip in one
  graph:** that decoded all clips at once and ran out of memory on Ep 11 (this PC: 7.7 GB). `prerender_base` renders
  each shot and each crossfade to its own lossless file and joins them in order; audio still crossfades in the main
  graph. Same timeline as before.
- **End card without store badges (2026-11-26), Ep 11 only.** Episode key `"website_only": True` makes the three-game
  card show FARM FURY, the three game logos, "PLAY FREE!" and FARMFURYGAMES.COM, no App Store/Google Play badges
  (`build_end_card(..., website_only=True)`). The user wanted it on Ep 11 only: Ep 10, the true shorts, ability shorts
  and Scout Reviews keep the badges. Ep 11 re-rendered with it (53.0 s).
- **Saga arc + ability shorts (2026-11-14, scripts only).** One story across the games: Arcade (night war on the farm) → Stampede (march through six lands to the Mothership) → Cannonfire (the Overlord builds fortresses across the same nine lands; the animals build the Farm Cannon and their powers grow). Chapter 3 = Eps 14-17 outline + an Ep 13 bridge shot (13.10), in `Video/FarmFury_Saga/FarmFury_Saga_Story_Arc.md`. Ability shorts get more weight: 8 per game (`Video/FarmFury_<Arcade|Stampede|Cannonfire>/Ability_Shorts/`) + 8 "Power Up" evolution shorts (same power in all three games, `Video/FarmFury_Saga/Power_Up_Evolution_Shorts.md`). Cannonfire is the renamed original Farm Fury (`Desktop/FarmFury`, GDD v3.1). Nothing recorded or rendered yet.
- **Ducky is male ("he")**, decided 2026-10-15 to match the storyline's surfer character; the game's
  Character Story text and this file were corrected from "she".
- Ducky's Water Spout and Gerald's Feather Burst started as story visuals here and were then added to
  the game (2026-10-15, see the ability table).

## Web demo: YouTube Playables + farmfurygames.com/play (branch `web-demo`, 2026-10-08)

A free, Corn Field-only (levels 1-25) build of the game used as marketing. It lives in a **separate git
worktree, `Desktop\FarmFury_Technical\FarmFury_Arcade_Web`, on branch `web-demo`** - never merged into `main`; a main-game
fix is brought over with `git cherry-pick`. **Read `WEB_DEMO_PLAN.md` in that folder first** - it has the
YouTube rule findings, the phase plan and progress. In short:
- Removed there: ads/IAP/analytics (code + packages), every shop/cosmetics/locker/legal/merch/leaderboard
  screen, Exit button, levels 26-175, Daily Challenge shield. `UnlockProgression.TotalLevels = 25`.
- Added there: `Core/Platform/` (`PlatformPrefs` - SaveManager saves through it; PlayerPrefs on the
  website, one JSON blob via YouTube's `saveData/loadData` on YouTube; `PlatformBootstrap` in a new
  `Boot.unity` loads the save before `Game.unity`; `AspectLetterbox` draws game + UI in a 16:10-2.4:1 box
  so every aspect ratio works), Google's YouTube Playables Unity wrapper (`Assets/ThirdParty/YTGameSDK`),
  `FullGamePanel` (locked worlds and "You cleared Corn Field!" with a Google Play badge on the website,
  text only on YouTube), Gerald/Billy show FULL GAME.
- Tools (Farm Fury Arcade > Web Demo): **Rebuild UI + Trim** (run after any UI change; never run
  Phase2/Phase3 BuildAll there), Apply Web Size Settings, Build YouTube Playable, Build Website.
- Size: YouTube build ~17 MB as served (data 14.0 MB raw, wasm 22.8 MB raw; limits 30 MB per file and
  30 MB first download). Website build ~17 MB (gzip + decompression fallback, hashed file names).
- **Live: `www.farmfurygames.com/play/game/`** (the website build, `FarmFuryEmbed` page made for an
  iframe). `/play/index.html` is a temporary forward to `game/` until the Claude Design wrapper page
  replaces it. The home page's header/footer Play buttons were patched to open `/play/` - see the
  Website section. The live build includes Phase 4/5 (Full Game panel, letterboxing); the user reported
  it as good on 2026-10-08.
- YouTube: Playables interest form submitted 2026-10-08, waiting for access. YouTube forbids external
  links, exit buttons and "made for kids" content - the demo must be positioned for a general audience.
- Local headless-Edge testing of the web build was unreliable (data download "network error" on
  alternate runs against a Python server); the live site loaded every time - test on the live site.

## Android multi-window — deliberately deferred, not fixed (cross-platform audit finding C3.8)

No `Assets/Plugins/Android/AndroidManifest.xml` exists in this project — Unity generates the
manifest programmatically at build time with no static template file to copy/adapt in this
Unity 6000.5.0f1 install. The cross-platform code audit's fix for C3.8 (multi-window/split-screen
on Android has no explicit opt-out and has never been tested) recommended either testing it on a
real device or adding `android:resizeableActivity="false"` to opt out — the second option was
**not applied**, deliberately: authoring a custom manifest from scratch, with no Android SDK/
Gradle build possible in this environment to verify it merges and builds correctly, risks breaking
the Android build outright (a missing required Unity activity intent-filter or meta-data tag is a
common way a hand-authored manifest silently breaks launch) — a strictly worse outcome than the
current untested-but-architecturally-plausible gap. `CanvasScaler`/`CameraFollow`'s per-frame
aspect recompute are already architecturally built to handle a resize event gracefully (see
`CameraFollow.ApplyOrthographicSizeForAspect`), so this is genuinely "probably fine, unverified,"
not "probably broken."

**Do this on the real Android build machine, not here:** either (a) add
`android:resizeableActivity="false"` to a real `AndroidManifest.xml` built from that machine's own
Unity-generated manifest as the base (so it definitely has every tag Unity's activity needs) and
verify the build still launches, or (b) just test Split View/multi-window on a real Android device
once one exists for testing and skip the manifest change entirely if it already behaves correctly.

## Unity Cloud Build — iOS, no local Mac required

⚠️ **MANDATORY before triggering ANY iOS Cloud Build: bump `buildNumber.iPhone` in
`ProjectSettings/ProjectSettings.asset` by at least 1 first, and commit that change.** Apple's
`CFBundleVersion` check rejects a re-upload of any build number already used for this app —
**including a number from a build whose upload previously failed** (the failed attempt still
"claims" that number). This has now cost two wasted Cloud Build runs (2026-09-13 and 2026-09-14)
where the archive/export/script all succeeded but the final `xcrun altool` upload was rejected
solely because the build number was stale — do not repeat this. Whenever the user says they're
about to rebuild/retrigger a Cloud Build (or asks you to review a just-finished build log), bump
this number as the FIRST action, before doing anything else — do not wait to be asked specifically
to bump it, and do not just recommend bumping it after reading a failed log.

**2026-10-08: iOS build 5 shipped to TestFlight with missing UI art.** The `Game.unity` committed in
`1c7b98b` (20 Sept) had been saved after a Phase 5 rebuild without Wire Uploaded Art, so ~30 UI sprite
references (D-pad, Pause, Level Complete panel, world signs, revive panel, backdrops, Logo) were
missing. Android was unaffected because it builds from the local folder; Cloud Build uses GitHub's copy.
Fixed in `c46c21d` (local, fully wired scene committed; build number 6). **Before committing
`Game.unity`, check it still has its art:** `git show HEAD:Assets/_Project/Scenes/Game.unity | grep -c
"m_Sprite: {fileID: 21300000"` should be ~184, and run Wire Uploaded Art after every Phase 5 Build All.
**Always commit `Prefabs/UI/*.prefab` together with `Game.unity`:** Phase 5 embeds placeholder sprites
inside those prefabs and the scene points at them by ID. Committing only the scene (c46c21d) left the
iOS ability button as a white box (build 6); fixed in `e8a09cb`.

**2026-10-08: submitted for App Review.** After Unity DevOps pay-as-you-go was enabled, build 10 failed
on a compile error (fixed `ac45f71`), build 5 shipped without UI art, build 6 showed a white box behind the
ability icon (both fixed, see above), and **build 7** (`e8a09cb`, also adds the machine-skin ability
icon) was the one submitted. **Apple ID 6804415300**; App Store link
`https://apps.apple.com/app/id6804415300` (404 until released). App Store badge (official SVG from
developer.apple.com + 1197x400 PNG), QR code and scan card are in
`Desktop\FarmFury_Technical\farmfurygames-website\appstore-badge-qr\` (`make_appstore_qr.py <AppleID> [campaign]` checks the
QR decodes) - not to be published until the app is live. App Store product page **Header**
(3840x1646) and **Search Results** (3840x2560) creative assets were made with
`Tools/store-assets/make_appstore_assets.py` into `Desktop\FarmFury_Technical\AppStore_CreativeAssets`.
**2026-10-19: build 8 / Android version code 4.** `marketing/kling-storyline` was fast-forwarded into `main` (it held the Ducky Water Spout, Gerald feathers-only and Billy Mud Sling changes) and `buildNumber.iPhone` set to 8, `AndroidBundleVersionCode` to 4, `bundleVersion` left at 1.0 (iOS 1.0 is not released yet; the user plans to pull build 7 from review and submit build 8 under the same 1.0 version). The new abilities had not been played in Play mode or on a device when these builds were started. **Next iOS rebuild: bump `buildNumber.iPhone` to 9 first.**

**Current state (2026-09-20):** `buildNumber.iPhone` is **5**, committed. History: 5 was first bumped
for an ad-testing Cloud Build, reverted to 4 once because "5 was never actually built", then set to 5
again once 4 had been used for the cosmetic-render test build (`e3dddf3`). Nothing in git or these notes
shows a build actually uploaded at 5, but Apple's and Unity Cloud's records are not visible from this
repo — **check TestFlight / Cloud Build history before triggering; if 5 was already uploaded, bump to 6.**
The first iOS rebuild after 2026-09-20 also carries: the corrected LevelPlay app key and real Ad Unit
IDs (see "Ad mediation"), and the policy links now pointing at `farmfurygames.com`. Cloud Build pulls
from `main` on GitHub, so commit and push first or those changes will not be in the build.

Set up 2026-08-28/29 so a real device archive/TestFlight build doesn't require owning a Mac (the
user has an active Apple Developer Program membership but no Mac). Fully configured as of
2026-08-29 — a "FarmFury Arcade iOS" build target exists in the dashboard and is ready to trigger;
the first actual build run hasn't happened yet (planned for the next session). Two separate
pieces, worth distinguishing:

**What's actually in this repo (works regardless of build method — local Xcode or Cloud Build):**
`Assets/_Project/Scripts/Editor/IOSPostProcessBuild.cs` — a `[PostProcessBuild]` hook that fires
automatically after Unity generates the Xcode project, for every iOS build. It proactively removes
`-ld64` from Other Linker Flags on both the main app target and `UnityFramework`, closing the
Xcode 26 linker bug documented in the section below *before* it can fail an archive — no manual
step needed, no dashboard configuration required, and it's a no-op (nothing to remove) if a future
Xcode/Unity version stops injecting that flag. Compiled and verified directly against the real
`UnityEditor.iOS.Xcode` API (batch-mode compile with `-buildTarget iOS`) — this environment has the
iOS Build Support module installed, so this class actually builds, not just "should."

**Same file also injects the app-level Privacy Manifest (2026-09-10) — closes a real upload-time
P0.** Apple's binary-validation step at upload rejects an app that uses a "required-reason API"
(PlayerPrefs → NSUserDefaults, which every progress/economy value in this project goes through —
see `SaveManager.cs`) with no manifest declaring a reason code, independent of human review. The
source manifest lives at `Assets/_Project/iOS/PrivacyInfo.xcprivacy` (declares
`NSPrivacyAccessedAPICategoryUserDefaults`/`CA92.1`, with `NSPrivacyTracking`/
`NSPrivacyCollectedDataTypes` left empty — no first-party tracking or data collection) — kept
outside `Assets/Plugins/iOS` deliberately, since that folder's importer only recognizes standard
native-plugin extensions and a plain `.xcprivacy` file dropped there has no guarantee of being
copied into the app bundle with correct target membership. `IOSPostProcessBuild.AddPrivacyManifest`
copies it into the generated Xcode project directly and registers it on the main app target, the
same way third-party SDKs bundle their own manifests (LevelPlay/AdMob/Unity IAP each ship their own
under `Library/PackageCache`, unrelated to this app-level one). **This is a first-pass declaration
covering only what this app's own code triggers** — review against the ad/IAP SDKs' own bundled
manifests before *public* submission, not before the first internal TestFlight build.

**Gotcha hit verifying this:** compiling `IOSPostProcessBuild.cs`'s `#if UNITY_IOS` block requires
a real `-buildTarget iOS` batch-mode invocation (the default Windows-target compile silently skips
that code entirely) — but switching the active build target this way causes Unity to re-save
`Game.unity` with a large unrelated diff, surfacing the already-documented "`PlaceholderSprite.Get()`
sprites don't reliably survive a scene save/reload" fragility (see "Settings backdrop/header
gotchas" above) on a plain platform switch. Always diff-review and `git checkout --` anything the
`-buildTarget iOS` invocation touches in the scene/prefabs before committing — the actual code
change is the only thing that should land.

**Corrected: Cloud Build has no built-in "auto-publish to TestFlight" toggle.** An earlier version
of this section assumed one existed — confirmed wrong against Unity's own support docs
(https://support.unity.com/hc/en-us/articles/27576236407956). Build Automation's job stops at
producing a signed IPA; getting it into TestFlight needs a **post-build script**, which this repo
now provides: `Assets/CloudBuildScripts/post-build.bash` (adapted from
https://github.com/Dans1997/UnityAppleConnectAutomation), run by the Cloud Build agent itself after
a successful build. It decrypts an encrypted copy of an App Store Connect API key and calls
`xcrun altool --upload-app` to push the IPA to TestFlight. See the script's own header comment for
the full one-time-setup sequence (already completed for this project — summarized below).

**Two distinct Apple credential concerns, both now set up:**

1. **Code signing** (makes the IPA valid at all) — an **Apple Distribution** certificate +
   **App Store Connect** provisioning profile for `com.farmfury.arcade`, bundled as a `.p12` +
   its password. Generated entirely via OpenSSL on Windows (no Mac/Keychain needed):
   `genrsa` → CSR → upload CSR to Apple Developer → Certificates → download `.cer` → convert to
   `.pem` (`openssl x509 -inform DER`) → create an **App Store Connect** (not Ad Hoc — no device
   UDID registration needed for TestFlight/App Store distribution) provisioning profile for the
   App ID → `openssl pkcs12 -export -legacy` to produce the final `.p12`. Both the `.p12` and the
   `.mobileprovision` are uploaded directly into Unity Cloud Build's own **Credentials** section
   (Project → DevOps → Build Automation → Credentials → new iOS credential), which then becomes
   selectable as "Credentials set" on the build target's config page. Bundle ID field on that same
   page: `com.farmfury.arcade`. None of the certificate/key material is stored in this repo — it
   lives only in Apple's dashboard and Unity's Credentials store.
2. **Upload authentication** (lets `post-build.bash` push the finished IPA) — an **App Store
   Connect API key** (Issuer ID + Key ID + `.p8` file), generated in App Store Connect → Users and
   Access → Integrations → Keys, dedicated to this project (not shared with any other app/key).
   The `.p8` is AES-256-encrypted locally (`openssl aes-256-cbc -pbkdf2`) and only the encrypted
   result, `Assets/CloudBuildScripts/authkey.p8.enc`, is committed — the raw `.p8` never touches
   git (`Assets/CloudBuildScripts/.gitignore` blocks `*.p8` except the `.enc` file). Three env vars
   carry the Issuer ID, Key ID, and the decryption password into the build agent — see
   `post-build.bash`'s header for the exact names and where to set them (Cloud Build dashboard →
   this build target → Advanced Settings → Environment Variables). Script Hooks → Post-Build
   Script is set to `Assets/CloudBuildScripts/post-build.bash`.

**Build target setup, in the order actually done:**

1. **Link the project.** `Window > Unity Cloud` in the Editor, sign in, link to the org — writes a
   `productGUID`/cloud project ID into `ProjectSettings.asset` (expected diff, not a bug).
2. **Connect source control** — GitHub repo `tenbucksmobile-png/farmfury_arcade`, Unity's GitHub
   App authorized.
3. **Create the iOS build target** ("FarmFury Arcade iOS"), branch `main`. **Unity version: leave
   "Auto detect Unity version" / "Build with closest version" checked** (Unity's own built-in
   version-matching, more robust than hand-pinning `6000.5.0f1` in a dropdown). Builder OS:
   **macOS Tahoe** (macOS 26 — ships with Xcode 26, satisfying the F1.1 toolchain requirement
   automatically). Machine spec: Standard (4 vCPU/16GB/512GB) is sufficient.
4. **Credentials** — the `.p12`/`.mobileprovision`/Bundle ID setup described above.
5. **Environment Variables + Post-Build Script** — the API key auth setup described above.
6. **First build** — not yet triggered as of 2026-09-10; the code/architecture side has been
   reviewed and is considered ready (the Privacy Manifest P0 above was the last concrete code gap —
   see [[project_monetisation_status]] for the full 2026-09-10 readiness review). The remaining
   blocker to actually clicking **Build** is external — Unity Cloud Build billing (a credit card)
   was still unconfirmed as of the last check-in; verify that's cleared before triggering. Two
   likely first-run failure points once triggered: a missing/wrong env var (the script fails fast
   with a named error) or an unanswered Export Compliance question in App Store Connect for this
   app (answer No/exempt — no custom encryption is used) blocking `xcrun altool`'s upload.

**`PlayerSettings.iOS.targetDevice` is `0` (iPhone-only) as of 2026-09-10** — worth flagging since
the 2026-08-28 iOS Submission Audit found it at `2` (Universal/iPad-targeted) and raised an untested
iPad Split View/Stage Manager risk against the fixed-corner landscape HUD as a result. iPhone-only
resolves that risk automatically (no iPad target = no iPad multi-window surface to test) — confirm
with whoever changed it that this was intentional, since it also changes the App Store listing's
supported-device story, not just a risk mitigation.

**After a successful build, two local cleanup items** (not yet done as of 2026-08-29 — do these
once the first build/upload is confirmed working): delete the plaintext `.p8` key and the `.p12`
password text file from disk (their locations are logged in this session's history, not repeated
here since they're meant to be transient) — the encrypted copies in git and Unity's Credentials
store are the durable source of truth. Keep `distribution.key`/`distribution.p12`/the
`.mobileprovision` backed up somewhere safe (password manager/encrypted archive) regardless, since
Apple won't reissue the same certificate.

Once a build lands in TestFlight, the F5.2 IAP sandbox test pass and the F2.1 Instruments/
performance pass from the iOS Submission Audit both become possible for the first time — this is
still the literal Phase 1/Stage 3 gate, just executed without local hardware.

**First real build actually triggered and archived successfully (2026-09-13)** — the Xcode
archive/IPA export/signing pipeline works end to end on the very first attempt (`Archive Succeeded`,
a real signed 423MB IPA, `fastlane.tools finished successfully`). This supersedes the "no archive
has ever been produced" framing in the section below — the Xcode 26 linker bug never manifested
(either already avoided by `IOSPostProcessBuild.cs`'s proactive `-ld64` removal, or this Xcode
version on Unity's build agent doesn't hit it at all).

**Two real, confirmed bugs found getting the actual TestFlight upload working, neither of which
was the two "likely first-run failure points" predicted above (env var / Export Compliance) — both
were configuration/script issues instead:**

1. **The Post-Build Script path field in the build target's config was `None`** — despite this
   file already existing in the repo and being referenced throughout this doc, it had never
   actually been wired into the Build Automation config UI itself. Symptom: the script produced
   zero output in the build log at all (not even its own opening `echo` banner), and the whole
   "postbuildsteps" phase completed in under a second — a dead giveaway it was never invoked,
   since a real `openssl` decrypt + a network upload of a 400MB+ file to Apple takes much longer
   than that. Fixed by setting the field to `Assets/CloudBuildScripts/post-build.bash` (Environment
   Variables were already correctly set, confirmed separately).
2. **`post-build.bash` itself referenced a `$TARGET_NAME` environment variable that Unity Cloud
   Build never actually sets** — once the script WAS being invoked (after fixing #1), `set -u`
   killed it on the very first real line (`ipa_path="$WORKSPACE/.build/last/$TARGET_NAME/build.ipa"`)
   with `TARGET_NAME: unbound variable`, before it ever reached the IPA-existence check. Confirmed
   directly from the build log's own invocation line, which shows Unity actually passes the
   fully-resolved build export directory as this script's **2nd positional argument**:
   `post-build.bash "<temp-dir>" "<workspace>/.build/last/farmfury-arcade-ios" ios`. Fixed by using
   `"${2:-}"` directly for `ipa_path` instead of trying to reconstruct the same path from a
   variable that was never real — with an explicit error (including the actual args received) if
   Unity's own argument convention ever changes again. `$WORKSPACE` itself IS a real, correctly-set
   variable (confirmed — the error was specifically about `TARGET_NAME`, not `WORKSPACE`), so
   `encrypted_key_path`'s use of it was left unchanged.

Both fixes are in as of this writing; the next triggered build is expected to actually reach the
`xcrun altool --upload-app` call for the first time. If that call itself fails, the script's own
error message points at the likely cause (most commonly the Export Compliance question in App
Store Connect still being unanswered for this app).

**Important operational gotcha, confirmed directly from the failed-upload build's own log: Unity
Cloud Build does NOT surface a post-build script's own failure as a build failure.** The
`TARGET_NAME` bug above made the script hit a real `exit 1` (via `set -e`) on its very first real
line — yet the dashboard still logged `postbuildsteps finished successfully` and the overall build
as `[success] Finished: SUCCESS`. The green "success" status only reflects the Unity/Xcode
archive+export pipeline, never whatever a custom post-build script actually did. **Never trust the
dashboard's pass/fail status alone to confirm a TestFlight upload worked — always check either the
build log's own content (the script's `echo` output, or its absence) or TestFlight directly.**

**Milestone (2026-09-13): a real build reached TestFlight for the first time**, after fixing the
Post-Build Script dashboard config and the `TARGET_NAME` script bug above, then answering the
Export Compliance question in App Store Connect ("None of the algorithms mentioned above" — this
app implements no encryption of its own beyond the OS's standard HTTPS, so it's exempt). This is
the literal Phase 1/Stage 3 gate mentioned earlier in this section — the F5.2 IAP sandbox test pass
and the F2.1 Instruments/performance pass from the iOS Submission Audit are both unblocked from
here. Remaining known loose ends, none blocking: confirm the build's tester assignment (Internal
Testing group) so it's actually installable, not just "Ready to Test"; delete the local plaintext
`.p8`/`.p12`-password files per the cleanup note above now that the pipeline is confirmed working
end to end; Android's own Cloud Build/Play Console setup remains untouched — this whole build
pipeline is iOS-only so far.

**Real bug found and fixed (2026-09-14): the app crashed immediately on open in TestFlight**, on
literally the very first install of the build described above. Crash log named
`GADApplicationVerifyPublisherInitializedCorrectly` (Google Mobile Ads, bundled here as LevelPlay's
AdMob mediation adapter) throwing an uncaught `NSException`, immediately followed by `abort()`/
SIGSEGV, before the app ever reached Unity's own code. Root cause, confirmed against Google's own
documentation of this exact class of crash: Google Mobile Ads verifies at process start that
`GADApplicationIdentifier` (the AdMob **App ID**, a different value from the LevelPlay app
keys/ad-unit IDs already on `AdManager`) exists in `Info.plist`, and throws if it's missing —
nothing in this project's build pipeline had ever written that key, since Unity's iOS export has no
built-in field for it. Fixed by having `IOSPostProcessBuild.AddGADApplicationIdentifier` set it
directly on every iOS build (`ca-app-pub-1264425755955045~9222731930`, obtained from
apps.admob.com > Apps > this app > App settings > App ID). Also added
`ITSAppUsesNonExemptEncryption=false` to the same `Info.plist` pass in the same fix — the app uses
no encryption beyond standard OS HTTPS, so it's exempt, and without this key App Store Connect asks
the Export Compliance question again on every single new build instead of just the first.

**A second, unrelated issue blocked the very next upload**: Apple rejected it for reusing the same
`CFBundleVersion` (`buildNumber.iPhone` in `ProjectSettings.asset`, was `1`) as the already-uploaded
crashing build — bumped to `2`. **The crash fix was then confirmed working**: the next TestFlight
install opened without crashing. If a future `GADApplicationVerifyPublisherInitializedCorrectly` (or
similarly-named `GADInvalidInitializationException`) crash reappears, check that this Info.plist key
survived whatever changed first, before assuming a new root cause — this is a well-documented,
already-solved Google Mobile Ads requirement, not a novel bug.

**Known parallel gap, deliberately not fixed yet:** Android has the equivalent requirement (a
`com.google.android.gms.ads.APPLICATION_ID` meta-data tag in `AndroidManifest.xml`) and nothing in
this project declares it either — no `Assets/Plugins/Android/AndroidManifest.xml` exists at all.
Left alone specifically because hand-authoring a custom Android manifest with no Android SDK/Gradle
build available in this environment to verify it merges correctly risks silently breaking the
Android build outright (same reasoning as the "Android multi-window" deferred-fix section below) —
and Android has never had a single Cloud Build attempt in this project's history to test it against
anyway. Fix this the moment Android build work actually starts, testing against a real build then.

## iOS build toolchain — known Xcode 26 gotcha (2026-08-29, researched — did not manifest on the first real archive, see the successful-build note above)

This environment has no Mac/Xcode, so nothing in this section was verified against this project's
own build — it's flagged here so whoever does the first real archive attempt (the literal gate to
every downstream phase per that audit) doesn't lose an afternoon to a documented, already-solved
issue. **Confirm current status against Unity's own 6000.5.x release notes before the build
session** — this was current as of a 2026-08-29 web search, not read from Unity's changelog
directly.

Xcode 26 shipped a linker bug that a broad range of Unity 6 projects hit on first iOS archive
attempt, not specific to AR (despite most reports mentioning AR projects): Unity's iOS export
still adds `-ld64` to the generated Xcode project's Other Linker Flags, which forces Xcode's old
linker — Xcode 26 asserts on it (`Assertion failed: (it != _dylibToOrdinal.end()), function
dylibToOrdinal, file OutputFile.cpp, line 5196`) and the archive fails outright. **Fix, if hit**:
remove `-ld64` from Other Linker Flags on *both* the main app target and the `UnityFramework`
target in the generated Xcode project, then re-archive. A second, separate issue some reports pair
with this fix (rebuilding without `-ld64`) is IPA-load crashes on any `AssetBundle` — moot for this
project specifically, since it loads all data via `Resources.LoadAll` (see F2.2) and has no
AssetBundle usage anywhere, but worth knowing the symptom doesn't apply here if it's ever seen
during troubleshooting.

## Development status

- **Phase 1** (foundation): single-scene architecture, ScriptableObject data pipeline, manager
  singletons — done.
- **Phase 2** (movement & maze): tile-id-driven maze rendering, grid movement with intersection/
  reversal rules, crop/vegetable/power-pellet pickup, warp tunnels, scoring, level completion —
  done. **All 100 free-world levels exist**, filling out the original 4-world scope:
  `LevelData_01`-`25` (World 1, Corn Field, `levelNumber` 0-24), `LevelData_26`-
  `50` (World 2, Veg Patch, `levelNumber` 25-49), `LevelData_51`-`75` (World 3, Orchard, `levelNumber`
  50-74), and `LevelData_76`-`100` (World 4, Wheat Field, `levelNumber` 75-99 — the last free
  world). `UnlockProgression.TotalLevels` is `175`, not `100`, as of 2026-08-25 — 3 more,
  purchase-gated worlds (`LevelData_101`-`175`, 25 levels each) were added on top; see "World
  Purchase" above for how those are generated/gated differently from the 4 described here.
  World 3 and World 4's 25-level sets are each entirely algorithmically generated (no hand-authored
  ones, unlike World 1's `01`-`04`/`06`-`08`), each by its own one-shot offline generator
  (`OrchardMazeGeneratorTemp`/`WheatMazeGeneratorTemp` — not kept in the repo, same "generator not
  committed, only its baked output is" convention every algorithmically-generated level here
  follows; Wheat's used a different RNG seed and corner/factory offsets than Orchard's so its 25
  shapes don't mirror Orchard's) using a cleaner, explicitly-provable version of the same
  pillar/room scheme: interior room cells sit at ODD x in `{1,3,5,7,9}` and ODD y in `{1,3,5,7}`
  (5x4 = 20 rooms per maze), pillars at BOTH-even interior coordinates are never carved (same
  no-open-2x2-block guarantee as World 1/2's generator, just with the "never carved" set spelled
  out explicitly rather than inferred), and a recursive-backtracker spanning tree plus 5-8 extra
  loop edges connects them. Warp pairs are TOP/BOTTOM (same room column, y=0 and y=8) rather than
  LEFT/RIGHT, since the height (9) divides evenly into the room/pillar scheme with zero wasted
  margin while the width (12) doesn't quite (column `x=10` stays a permanent one-tile wall margin
  before the right border) — column pairing sidesteps that asymmetry entirely. All 50 (25 per
  world) were verified offline (full connectivity via flood fill from the player start, zero
  open-2x2 blocks, both warp tiles adjacent to an open cell) before being baked in. Phase 3's
  separate 20x20 multi-robot test maze lives at `LevelData_RobotTest.asset`
  (`levelNumber -1`, invisible to Level Select) — it used to sit at `LevelData_05.asset`/
  `levelNumber 4`, which meant `DataManager` (keyed purely by `levelNumber`) surfaced it as the
  real "Level 5" tile: tapping it loaded a mostly-open 20x20 test field instead of a designed 12x9
  maze, reading as "blank and without walls" next to every other level. `LevelData_05` is now a
  real, algorithmically-generated 12x9 "Corn Field - 05" level like `LevelData_09` onward.
  **The `x=10` dead-margin column above turned out to be a real, visible problem, not just a
  documented quirk:** since it's a permanent wall column sitting directly beside the border wall
  (`x=11`, also permanent), together they formed a genuinely 2-tile-thick wall running almost the
  full height of the maze — found on 93 of the 100 levels via a full offline audit (same
  not-committed-generator-script convention), reported as "wall tiles sitting double-sided next to
  each other." Fixed with a general, provably-safe algorithm rather than a hand patch per level: for
  every 2x2 all-wall block found, flip exactly one of its cells to plain floor, but only a
  non-border cell, and only if doing so doesn't create a NEW 2x2 all-open-floor block (checked
  immediately, not assumed) — then re-verify with a full connectivity flood-fill afterward that
  nothing became unreachable. This resolved 580 of 593 total violations on the first (simplest)
  candidate-ordering pass; the remainder needed a second candidate-cell ordering strategy (preferring
  the row shared with an adjacent violation, so a cell-flip resolves two overlapping blocks in one
  move instead of fighting a later flip for the same cell) to reach 99/100. **`LevelData_07`
  (hand-authored) is the one level left with its double-wall intact** — a genuinely interior double
  wall (not the border-margin pattern), in a maze packed tightly enough that every candidate
  single-cell flip creates a different open-floor violation elsewhere; left alone rather than risk a
  bad edit to hand-authored content. 295 individual wall cells were carved across the other 99
  levels — purely wall-to-floor conversions widening a room by one tile along the border, no new
  rooms, no crop/pellet count changes (`BuildLevel` recomputes `totalCropsRequired` from the grid
  automatically either way).

  World 1's `01`-`04`/`06`-`08` are hand-authored via `Tools/maze-designer.html` (a standalone
  click-to-paint web page, repo root — now has a World 1/World 2 toggle that reskins the wall/warp
  swatch colors to match each world's real art and tags the exported grid with
  `WORLD=... (mazeType=...)`, so a pasted-back export says which `MazeType` to build it with); the
  rest of both worlds are algorithmically
  generated (`Phase2ProjectBuilder`'s per-level `BuildLevelDataNN` methods, all delegating to the
  shared `BuildLevel(path, rows, levelNumber, levelName, mazeType)` helper — a recursive-
  backtracker maze on a half-density cell grid, provably unable to produce an open-2x2-block
  since every EVEN-EVEN grid coordinate is never carved).
  ⚠️ **`Phase2ProjectBuilder.BuildAll` rebuilds `Cluck.prefab` and every `LevelData` asset from
  scratch on every run — including resetting `robotSpawns` to empty and any hand-tuned Editor-only
  state.** Phase 3 gives `LevelData_01` its 2 robot spawns and Phase 4 adds `CharacterBase`/
  `EggDropAbility`/etc. to Cluck; re-running Phase 2 alone **silently wipes both** back out
  without erroring (this bit a real session: repeated Phase 2 reruns while iterating on maze/art
  wiring left `LevelData_01.robotSpawns` empty and Cluck missing `CharacterBase`/`PlayerHealth`,
  which broke robot spawning, character-swap, ability use, and — since `CharacterBase.Initialize`
  is what pushes `CharacterData` into `CharacterAnimator` — even looked like "Cluck's left/right
  walk changed"). **Always re-run the full `Phase2 → Phase3 → Phase4 → Phase5 → ArtWiringBuilder`
  chain in order after touching Phase 2**, never just Phase 2 + ArtWiringBuilder in isolation.
  **Every real level now has robot spawns**, not just `LevelData_01`/`_05` — until an earlier
  session `Phase2ProjectBuilder.BuildLevel` always stamped `robotSpawns = []` ("No robots yet —
  Phase 3") and nothing ever filled it in for the other levels, so no robots ever spawned outside
  of those two. `Phase3ProjectBuilder.AssignRobotSpawnsToRemainingLevels` now loops every
  `LevelData_01`-`100` (skipping `01`, hand-tuned separately) and applies a difficulty curve that
  resets per world (`levelNumber % 25`): 2 robots for a world's first 5 levels, 3 for the next 7, 4
  for the next 7, 5 for the last 6 — all spawned at that level's own `robotFactoryPosition`,
  staggered 4s apart starting at 2s. Purely a first-pass default (like the algorithmically
  generated mazes themselves); retune per-level via the same method if the curve plays wrong.
  **`DifficultyOrder` (Harvester, Scout, Patrol, Drifter, Drone) no longer includes Heavy** — its
  art (`HeavyRobot_front/back.png`) was deleted from the project, so it would otherwise render as
  an untextured placeholder square. Removing it from the 5-type roster means the "5 robots" tier
  (a world's last 6 levels) now brings Drone into the standard curve for the first time, rather
  than topping out at 4 real distinct types with Heavy as an unusable 5th. Heavy's `RobotData`/
  prefab/`HeavyRobot.cs` still exist and still build — just never auto-assigned by this curve
  anymore. Re-running this method (e.g. as part of the full Phase 2→5 chain) will revert any
  level's spawns back to the curve, including levels that previously had Heavy in their top tier.
- **Phase 3** (enemies & AI): 6 robot AI types (Harvester/Scout/Patrol/Drifter/Heavy/Drone) with
  distinct targeting behaviours, Chase/Scatter/Vulnerable/Defeated/Returning state machine,
  power-pellet-driven vulnerability (`PowerPelletManager`), chain scoring (`ChaseScoreManager`),
  player death/respawn on hostile contact (`PlayerHealth`), robot spawning with staggered delays
  (`RobotSpawner`) — done.
- **Phase 4** (characters & abilities): all 8 characters with unique `AbilityBase` subclasses,
  character swapping (`CharacterManager`, destroy/recreate at the same grid cell), the 8-combo
  `ComboSystem`, character unlocks on level complete (`UnlockManager`), a functional-not-polished
  swap UI (`CharacterSwapUI`, Tab to open) — done. (`CharacterSwapUI` was later replaced by the
  real uGUI `ChooseCharacterScreen` — see that entry above.)
- **Phase 5** (progression & UI): full screen flow (Main Menu → Level Select →
  Gameplay → Level Complete/Failed, plus Character Roster/Leaderboards/Settings/a Store placeholder)
  as real uGUI with TextMeshPro, `SceneTransitionManager`-driven fades, star rating + score on
  level complete (the fuller breakdown/coin display it originally had was simplified away in a
  later mockup pass — see "Art status"), automatic New Character Unlock celebration, `AudioManager`
  (real clips wired — see "Art status"), `DailyChallengeManager` foundation (5 challenge types,
  date-seeded; later redesigned 2026-08-21 to pick a real per-day level from an unlocked world
  rather than always reusing `LevelData_01` — see the Level Select "Daily Challenge" section),
  local `LeaderboardManager` — done.
  An intermediate World Map screen existed here through much of Phase 5's history but was removed
  outright afterward — see "Removed: World Map screen".

## Known gaps / flagged for Phase 6
- **The Bangers cartoon font is not actually on the HUD (found 2026-10-08).** `Game.unity` references
  only `LiberationSans SDF` for every TMP text (37 references); `Bangers SDF` (guid
  `125cb55b44b24c4393181402bc6200e6`) has zero references, so `ArtWiringBuilder.WireGameplayFont`/
  `WireSettingsFont` are not taking effect (paths or ordering). Score/timer render in the plain default
  font. Not yet investigated.
- **Character Roster has no entry point anywhere** — removed in the landing-page cleanup (see
  "Landing/Gameplay-HUD cleanup" above) in favour of just Play/Settings/Shop, and never regained
  one the way Leaderboards/Daily Challenge/Shop each eventually did. The screen still exists and
  builds correctly; reaching it today requires calling `SceneTransitionManager.ShowOnly` directly,
  since nothing currently does. Leaderboards now has an entry point again (Settings overlay,
  top-right) and Daily Challenge has one too — as of 2026-08-21 it's the first shield in Level
  Select's own world carousel (see that section's "Badge size and header clearance" bullet) — so
  neither is in this no-entry-point state any more.
- **Store is now a minimal, real IAP purchase surface (coin packs + Remove Ads), not a placeholder**
  — see "IAP plumbing" above. The GDD's full cosmetics Store vision (hats/skins/trails/themes) is
  still unbuilt and is Phase 4 scope, not Phase 6 as this section's own heading implies — that
  phase-number mismatch predates this note and hasn't been reconciled.
- **Settings' Restore/Reset Progress**: the original cloud-save Restore Progress and Reset Progress
  buttons were removed entirely (not just stubbed) in the 2026-07-31 mockup pass — Restore was
  Phase 6/cloud-save scope with no real action either way, and real cloud-save restore is still
  Phase 6 scope if it comes back. IAP's own "Restore Purchases" (unrelated — non-consumable IAP
  restore, not cloud-save) lived briefly on Settings' then-4x2 grid (2026-08-23) and has since moved
  again, to `CoinPurchaseScreen` — see "Settings/Shop/Legal navigation reorg (2026-08-27)" above.
- **Leaderboards has no cloud sync** — local-only, per spec.
- **`DailyChallengeManager.CharacterLocked` isn't enforced**, only checked after the fact — a
  player can freely swap characters during a Character-Locked daily challenge; the run just won't
  register as completed if more than one character was used. Real enforcement needs
  `CharacterManager.CanSwapTo` to know about the active challenge.
- **Only partial portrait art** — the HUD's on-screen ability button (`GameplayHUD.
  characterPortrait`, via `RefreshPortrait`) now shows `CharacterData.abilityIconSprite` for all 8
  characters (Horace's own `Horace_ability.png` was wired 2026-09-08 — see "Art status"), falling
  back to `portraitSprite` only wherever a character has no real portrait art at all. Roster cards
  still use solid-colour placeholders.

## UX flow

```
Title Screen ──tap anywhere──▶ Main Menu ──Play──▶ Level Select ──tap unlocked tile──▶ Gameplay HUD
    │▲                   │▲                                       │▲  │
    ││                    │└─ tap CurrentWorldIndicator (world select) │
    │└───────────────────┘                              Pause(P)──▶│└──┼─▶ Play (resume)
    │                                                                  │
    │◀──────────────────── back (round icon) ─────────────────────────┘
    │
    │                                                      Level Complete
    │◀──────────────────── Skip ──────────────────────────────▲  (all crops
    │                                                          │   collected)
    │                                          Level Failed◀───┘
    │                                          ("GAME OVER" — Play restarts, or Home back to
    │                                           Level Select's world-select state — same for
    │                                           Pause's own Quit, whose Play resumes instead
    │                                           of restarting)
    │
    └──Settings (gear)────▶ MenuHubScreen (SETTINGS sign / Shop sign) ──back──▶ Main Menu
                             ├──SETTINGS──▶ Settings (music/leaderboards/character story/policies)
                             │              ──back──▶ MenuHubScreen
                             └──Shop──────▶ Shop hub (cash/worlds/ads/cosmetics)
                                            ├──Cash───▶ CoinPurchaseScreen (4 coin packs + restore)
                                            ├──Worlds─▶ World Purchase screen ($3.99 x3 worlds)
                                            ├──Ads────▶ direct Remove Ads purchase (no sub-screen)
                                            └──Cosmetics▶ Cosmetics screen (all 7 hats/trails,
                                                          one flat screen — see "Cosmetics Store
                                                          UI" above)
                                            ──back──▶ MenuHubScreen

Pause and Level Failed also both open Settings directly (their own Settings button), bypassing
MenuHubScreen entirely — see "Settings/Shop/Legal navigation reorg (2026-08-27)" above for the full
breakdown of this screen family. Pause's own Quit button and Level Failed's own Home button both go
to Level Select's world-select state specifically (`LevelSelectController.ShowWorldSelect()`).

The Swap Character button lives on Gameplay HUD itself now (above the ability icon), not on Pause
— see the Gameplay HUD bullet under "Screens & scene flow" above.

Level Select's world-select carousel also has its own Daily Challenge shield (first item, ahead of
Corn Field — loads today's date-seeded level from an unlocked world, see the Level Select section's
"Daily Challenge" bullet) — not shown above since it doesn't branch the screen graph, just jumps
straight into Gameplay HUD the same way an unlocked tile tap does.
```

(An intermediate "World Map" screen used to sit between Main Menu and Level Select, and a Matchup
"VS" card screen with a 3-2-1-GO countdown used to sit between that and Gameplay HUD — both removed
entirely; see "Removed: World Map screen" and "Removed: Matchup screen" above. Level Select itself
— world badge carousel → per-world tile grid — is a later addition; see the "Level Select"
architecture section.)

Pause and Settings are **overlays** (layer on top of whatever's showing, dim it, don't replace it)
— everything else in this diagram is a **screen swap** through `SceneTransitionManager.ShowOnly`.
New Character Unlock is a special case: not reachable by navigation, it's triggered automatically
by `LevelCompleteController` partway through its own celebration sequence, whenever
`UnlockManager.LastUnlockedBatch` isn't empty.

**Character Roster is the only screen with no entry point anywhere** (removed in the landing-page
cleanup — see "Landing/Gameplay-HUD cleanup" and the matching "Known gaps" entry). It still exists
and still works exactly as described above if shown directly via `SceneTransitionManager.ShowOnly`
— there's just no button anywhere that does so today. Leaderboards (via Settings) and Daily
Challenge (via Level Select) both regained entry points after briefly living on Main Menu — see
"Landing/Gameplay-HUD cleanup" above. Shop regained a Main Menu entry point when Monetisation
Phase 3's IAP plumbing was built (see "IAP plumbing" above) — it's the overlay shown in the diagram.

## Home screen name (2026-11-02)

The name under the icon is "Arcade" (`ArcadeAndroidBuild` rewrites the generated launcher's `app_name`; `IOSPostProcessBuild` sets `CFBundleDisplayName`). `productName` stays `FarmFuryArcade` because the editor save location depends on it; store names are unchanged. Plain "Farm Fury" is reserved for the original game. Written in the Stampede session, not yet compiled in this project or seen on a phone.

## Reach review, carousels and store work (2026-11-25)

Full status and to-do list: `Tools/content-pipeline/channel-kit/store_review_and_nominations.md`;
reach findings: memory `project_reach_diagnosis_2026_11_25`.

- **Schedule changes (`plan_launch.py`).** 18 Kling true shorts (`TS_ORDER`, from `TS_FROM_DAY` 28 =
  Sat 5 Dec) fill the afternoon queue; from the same day midday reviews move to the afternoon
  (`TWO_A_DAY_FROM_DAY`), and noon on Mon/Wed/Fri carries a photo carousel (`CAROUSEL_WEEKDAYS`,
  `CAROUSEL_ORDER`, 7-30 Dec). `plan_meta.py` has matching "Carousel" caption groups. Sheet runs to 14 Jan 2027.
- **Carousels (`make_carousels.py`).** 11 sets in `Video/Carousels/<key>/` at 4:5 (1080x1350) plus
  `vertical/` 9:16. Trading cards (Series 1, all 8 animals, stats sum to 26, game-neutral, "FARM FURY
  GAMES" top logo `Tools/storyline/assets/farmfury-games-logo.png`, print masters 1500x2100 in
  `trading_cards/cards/`; Billy keeps his original thumbs-up art). End slides point to
  farmfurygames.com, no store badges, no per-game logos. **The user loads all carousels himself** once
  Facebook/Instagram are unlocked and merged under his main account; only the trading-cards TikTok draft
  and YouTube Post (7 Dec 12:00) exist so far.
- **Store pages.** Arcade Play description + Stampede rename ("Farm Fury Stampede") in review; Arcade
  App Store promo text live; Apple featuring nominations submitted for all three games. Data safety
  answers copied from Cannonfire (CSV) and saved for Arcade and Stampede, except the Families-policy
  answer (check Target audience). Next iOS version of each game: subtitles, Arcade subcategory, the
  description fixes listed in the status file.
- **Store videos (`make_store_videos.py` -> `Video/Store_Videos/`).** App Store previews
  (`arcade_preview.mp4`, `stampede_preview.mp4`, 1920x886, gameplay only) wait for the next iOS
  version. Play trailers on YouTube unlisted (Arcade https://youtu.be/kCQWw7NoQbM, Stampede
  https://youtu.be/taowEvSyJkM) and linked in both Play listings, saved. **The user must press "Submit
  changes for review" in each app's Publishing overview** (sends trailers + Data safety; Claude's
  attempt was blocked by the permission system - don't work around it). Trailers include Kling clips,
  so the optional "AI-generated" asset label may apply. Cannonfire store videos need a gameplay recording first.
- **Re-rendered with `--fast-start`:** Orchard 09/10 and Cluck's Big Day; old versions in each folder's
  `old_template/`. TikTok still holds the old versions for 5-6 Dec (replace only in the TikTok app).
- **Creator outreach:** shortlist and message draft in `channel-kit/creator_outreach.md`; nothing sent.

## Cluck & Bessie Review, Drifter Reviews, robot cards (2026-12-02)

**Short-form format for all new videos (user rule, after the 17 Nov / 25 Nov analytics):** no logo opener, no
fade-in, title/hook on frame 1, no "Combo" jingle when a banner/stamp pops up, three-game end card. In
`make_episode.py` set `"opener": False, "fade_in": 0, "banner_jingle": False` on the episode dict (new keys; defaults
keep older episodes unchanged). This supersedes the 2026-11-22 "opener kept on the reviews".

- **Cluck & Bessie Review** (`--episode cbA1..cbA3, cbS1..cbS3` -> `Episodes/cluck_bessie_reviews/cb_review_*.mp4`,
  23-31 s): the heroes review their own games in story order (Arcade, then Stampede; Cannonfire C1-C3 after a
  gameplay recording). Script `Video/FarmFury_Saga/Cluck_Bessie_Reviews_Script.md`, voices `cluck_cb*`/`bessie_cb*`
  (eleven_v4, sessions in `cb_eleven_sessions.txt`), cards from `make_review_cards.py --cb` (`FarmFury_Saga/cb_cards`).
  Hosts are the Ep 3 studio clips, gameplay windows reused from the Scout Reviews; no new Kling.
- **The Drifter Reviews: Stampede** (`--episode drv1..drv5` -> `Episodes/scout_reviews/drifter_review_stampede_0N.mp4`,
  34-44 s) replace the Scout's Stampede season (the Scout keeps Arcade). New ElevenLabs voice "Drifter Robot"
  (`Rpj4s6nQSuuyLjhxWey8`); lines `robot_drifter_drv*` through `robot_fx.py` `DRIFTER_REVIEW_FX`; 3 Kling desk stills
  in `Robot_Reviews/drifter_desk/` (3 credits, `jobs.txt`); cards `make_review_cards.py --drifter`. Script
  `Robot_Reviews/Drifter_Reviews_Stampede_Script.md`.
- **Robot trading cards** (`make_carousels.py robot_cards` / `robot_cards_s2`, reels `make_card_reel.py robots` /
  `robots2`): Series 1 = Arcade's Harvester/Scout/Patrol/Drifter/Drone + Stampede's Commander/Ice Harvester/Glacier
  Harvester; Series 2 = the later Stampede bosses (Millstone Mauler, Storm Baron, Deep Dredger, Drill Rig, Ringmaster
  Bot, Harvester Prime) + Jellyfish and Juggler. Same design/rules as the animal cards (stats sum 26), in-game sprites
  and names; the Overlord is held back. Print masters in `Carousels/robot_cards*/cards/`. The animal Trading Cards
  reel (`make_card_reel.py`, Theme.mp3) was made the same day.
- **Schedule (`plan_launch.py`):** `ST_REVIEWS` now point at the Drifter videos (same days); `CB_REVIEW_DAYS` puts
  the six C&B reviews on 19/21/24/28/30 Dec and 2 Jan; robot cards carousels 21 and 25 Dec. `plan_meta.group()` maps
  Drifter and C&B kinds to the review caption groups.
- **Loaded so far:** YouTube Drifter 1-3 (10/14/18 Dec 16:30; Scout Stampede 1-3 set Private); TikTok Drifter 1
  (10 Dec; the brand-locked Scout 1 must be deleted in the app); Facebook + Instagram: Drifter 1-5, C&B A1-S2, both
  robot reels (Scout Stampede 1-2 moved to drafts). C&B S3 (3 Jan) waits: Meta schedules at most 29 days ahead.
- **Meta automation notes:** upload copies must be under 10 MB (720p copies in `Episodes/meta_upload/`); the
  composer's date field accepts typed `dd/mm/yyyy`; Facebook post edits open a new page and Facebook wipes
  localStorage, so pass data between pages via `window.name`; Instagram reel edits are an in-page dialog.

**Stampede gameplay shorts, Watermill Village + Sky Islands (2026-12-02, later).** New rule (user): the game logo
appears only on the final end card. `make_gameplay_short.py --no-bar-logo` makes the bottom bar text only
(`make_shorts.CTA_LOGO`) and passes `single_game_card=True` to `make_episode.wrap_video`, which then builds the
Stampede-only end card instead of the three-game card. Use with `--fast-start` for all new Stampede gameplay shorts:
`python make_gameplay_short.py <session> --game stampede --world N --fast-start --no-bar-logo --start S --seconds 11
--hook "..." --name ...`. Both sessions were Play Store builds (no markers); windows were picked from 1-2 s cropped
frame sheets, avoiding death/revive screens. Filed in `Episodes/singles/Watermill Village/` (Ducky spout, Cluck eggs,
Woolly cloud, Horace horseshoe, Gerald three stars; session `20261202-193503`) and `Episodes/singles/Sky Islands/`
(note the plural, it must match `plan_launch.STAMPEDE_WORLDS`: Gerald tornado, Billy cloud hop, Horace horseshoes,
Ducky home, Woolly sky run; session `20261202-195120`). Captions added to `plan_launch.CAPTIONS`; the plan puts them
on the 07:30 mornings of 18-22 Dec and 23-27 Dec. If `record_session.py`'s conversion is interrupted, `video.mp4`
has no moov atom: wait for its ffmpeg to finish or re-run `normalize_video.py <session>`.
- **Loaded:** YouTube, all ten at 07:30 on their days (titles/descriptions from the plan, not made for kids).
- **Facebook/Instagram:** loaded 2026-12-03 (20:00 on 18-27 Dec). **TikTok:** not yet (10-day limit).

## Posting status (2026-12-13)

Master schedule: `Tools/content-pipeline/plan_launch.py` -> `plans/launch-2026-11-07.html` (runs to 20 Jan).

- **Facebook + Instagram:** scheduled to 11 Jan 01:00; every post captioned on BOTH platforms (checked in Content >
  Scheduled). Meta time = plan SAST time + 12.5 h (07:30 -> 20:00, 12:00 carousel -> 23:00, 16:30 -> 01:00 next day).
  Carousels at 23:00 on 18 Dec (power_reveals), 23 Dec (worlds), 28 Dec (wallpapers), 30 Dec (combos), 1 Jan (robots),
  4 Jan (which_animal); JPG copies in `Video/Carousels/<key>/meta_jpg/`. Captions: `plan_meta.captions()` on
  `plan_window.json`. Sunken City / Mothership 20:00 slots skipped (not rendered). **Next Meta load: 11 Jan 20:00.**
  Reel composer gotchas (13 Dec, cost a full redo of 9 reels): click Next for REAL (a JS click drops the caption);
  switch the FB/IG caption tabs with a REAL click (re-find the tab ref after every upload; a JS tab click shows the IG
  box but the IG caption is not saved); verify both captions by JS before Next; editing a scheduled FB caption scrambles
  it (link preview moves the caret) - recreate instead. A missing IG caption is fixable via the row's ... > Manage post >
  Edit Reel (never press Escape there). Decline boost offers ("Maybe later").
- **TikTok:** scheduled to 23 Dec 16:30 (17-23 Dec, 17 posts, loaded 13 Dec, plan captions verbatim). Next: 24 Dec
  onward as the 10-day window allows. Automation notes: the video caption editor takes `insertText` for the first line
  + a synthetic `paste` for the rest; the PHOTO post editor crashes on synthetic paste/keydown, so type its title +
  description with real typing/Enter keys. Schedule via `.schedule-picker .Picker__trigger`, `.DatePicker__day`,
  `.TimePicker__column` buttons; close the time list before clicking toggles. A "Continue to post? ... Post now" popup
  means the content check isn't done - Cancel and wait, never Post now. Disclosure: Your brand on every post,
  AI-generated label on Kling/AI-art posts. Still to delete in the app: the Scout Stampede 1 post (10 Dec) and the old
  Trading Cards photo post (7 Dec). 7 posts from 3 Dec 16:30 to 6 Dec 16:30 got 0 views - check in-app for a For You
  restriction.
- **YouTube:** Shorts scheduled to 6 Jan; the 8 review episodes (Drifter Reviews 4/5, Cluck & Bessie A1-A3 / S1-S3)
  uploaded 13 Dec from `Video/Episodes/meta_upload/` (sub-10 MB copies) and scheduled 16:30, 19 Dec - 2 Jan, not made
  for kids. The 9 duplicate Shorts (Watermill Village 02-05, Sky Islands 01-05 re-uploaded 3 Dec) deleted 13 Dec.
  107 Shorts, 38 scheduled. YouTube carousel Posts not loaded.
- **To make:** Sunken City 01-05 and Robot Mothership 01-05 (mornings from 28 Dec). Recorded 2026-12-06 (sessions
  `20261206-163444` Sunken City, 6 levels; `20261206-164607` Mothership, 7 levels; Play Store build, no markers), NOT rendered.
  The 10 windows, hooks, captions and render command are in `sessions/stampede_sc_ms_picks.txt` (gitignored folder),
  checked frame by frame. Moments were found by cross-correlating Stampede's `Audio/SFX/*.mp3` against the recording
  (one-off script, not saved; Gerald's and Woolly's powers don't match their SFX). The Sunken City recording opens with
  ~66 s of the phone lock screen showing personal notifications: never use that part.
- **YouTube upload automation that worked (3 Dec):** open the dialog from Create > Upload videos in-page (not by
  navigating) so JS helpers survive; label `ytcp-uploads-dialog input[type=file]` and file_upload to it; fill title/
  description with `execCommand('selectAll')` + `insertText` on `#textbox[contenteditable]`; NOT_MFK radio;
  `#step-badge-3`; in the date picker triple-click its text input, type "Dec 20, 2026", Enter; open the time list with a
  real click and click the `tp-yt-paper-item` whose text (whitespace-normalised) matches "7:30 AM"; compare date/time
  (normalise narrow no-break spaces) before `#done-button`; dismiss "Got it"; confirm "will be set to public on ...".
