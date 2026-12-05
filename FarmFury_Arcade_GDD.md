# FARM FURY: ARCADE — Game Design Document

**v2.5** (2026-12-05) · "Cluck. Chase. Collect. Chaos." · A Farm Fury Universe Game · Chapter 1 of the Farm Fury saga
Top-down Maze Chase · Mobile · Free-to-Play

Status: Live — Google Play since 2026-09-28, App Store since 2026-11-03.

This document describes Farm Fury: Arcade: how the game works, its world, story, characters and robots, and its business. It is written to be read together with the Farm Fury: Stampede and Farm Fury: Cannonfire GDDs, for example when developing the animated series — see Section 0. Engineering detail lives in `CLAUDE.md`.

> **Security note:** the source .docx this file was converted from had a live-looking GitHub personal access token pasted into its final page. It has been deliberately left out of this Markdown version. If that token hasn't been revoked yet, do that before anything else — see github.com/settings/tokens.

## 0. Reading This With Stampede and Cannonfire

Three Farm Fury games are active and share one cast (the same eight animals), one enemy (the Harvest Robots) and one story. For the animated series they are read as three chapters of a single saga. This document is **Chapter 1**. Read it alongside:

- `Desktop/FarmFury_Stampede/FarmFury_Stampede_GDD.md` — Chapter 2
- `Desktop/FarmFury/FarmFury_GDD.md` — Chapter 3 (Farm Fury: Cannonfire, renamed from the original "Farm Fury" on 2026-11-10)
- `FarmFury_Technical/FarmFury_Artwork/Video/FarmFury_Saga/FarmFury_Saga_Story_Arc.md` — the saga arc that joins them (2026-11-14)
- `Tools/storyline/FarmFury_Storyline_Kling.md` (character bible, episode scripts) and `Tools/storyline/FarmFury_Voice_Script.md` (every spoken line, voice briefs) in this repo

| | **Farm Fury: Arcade** (this document) | Farm Fury: Stampede | Farm Fury: Cannonfire |
|---|---|---|---|
| Saga chapter | 1 — The Night War | 2 — The March | 3 — The Siege |
| Genre | Top-down maze chase | Side-scrolling platformer | Physics launcher (aim, launch, topple) |
| Where | The home farm: 4 fields + 3 more farms beyond the hills | Six lands from Meadow Ruins to the Robot Mothership, then 3 paid lands | The same nine lands as Stampede, now fortified |
| Time of day | Night, moonlight | Daylight | Golden hour / sunset |
| What the robots do | Land and harvest every crop on the farm | Retreat to their Mothership | Wall themselves into crooked fortresses |
| What the animals do | Sneak into the fields, take the crops back, dodge robots | March on foot, jump, stomp, find secrets | Build the Farm Cannon and launch over the walls |
| Villain in charge | The Combine (the brain of the Harvest Hauler ship) | The Robot Overlord (the Combine answers to it) | The Robot Overlord |
| Camera | Straight down from above | Side-on | Side-on, wide |

**What stays the same across all three games (canon):** the animals' names, looks, personalities and voices; their unlock order (Cluck and Bessie first, then Percy, Woolly, Ducky, Horace, Gerald, Billy); the robots as over-efficient machines rather than evil ones; and each animal's power, which **grows with each chapter**:

| Animal | Ch1 Arcade | Ch2 Stampede | Ch3 Cannonfire |
|---|---|---|---|
| Cluck | Egg Drop — one egg left on the ground, a robot that touches it is beaten | Egg Launch — lobs an egg, ground or mid-air | Cluster Bomb — a spread of scattering eggs |
| Bessie | Ground Slam — shockwave ring around her | Ground Pound — stomp that cracks floors and sends a quake along the ground | Ground Slam — radial shockwave on landing |
| Percy | Bounce Roll — rolls 3 tiles forward like a bowling ball | Roll Dash — rolling dash that clears small gaps | Bounce Roll — bounces 3 times, gaining speed |
| Woolly | Triple Clone — two look-alike Woollys | Cloud Step — a wool cloud to stand on mid-air, plus a wool tuft | Wool Balls — three bouncing balls of wool |
| Ducky | Skip Shot (skip across water) / Water Spout | Water Spout — rolling water spout; at home in water | Water Swirls — three growing swirls of pond water |
| Horace | Horseshoe Throw — straight ahead, 3 tiles | Horseshoe Throw — lobbed in an arc, reaches flyers | Horseshoe Throw — two heavy horseshoes that ricochet |
| Gerald | Feather Burst — feathers shot straight ahead | Feather Blow — puffs up and blows feathers ahead | Feather Bombs — three feather bombs |
| Billy | Mud Sling — mud glob, leaves a sticky trap on a miss | Mud Sling — same, mud pile traps the next robot | Mud Throw — one wide-splat mud ball |

Where the three design documents disagree on a story point (personalities, Ducky's pronoun, the order of events), see Section 19.

---

## 1. Executive Summary

**Game Title:** Farm Fury: Arcade
**Tagline:** "Cluck. Chase. Collect. Chaos."

**Concept:** A maze-based arcade action game, set in the Farm Fury universe. Players control farm animals navigating farm-themed mazes, collecting crops while being chased by (or chasing) Harvest Robots. The classic dot-collection / enemy-avoidance / power-pellet loop is reimagined through Farm Fury's cartoon aesthetic, an 8-character roster with unique active abilities, and a character-swap combo system unique to this game.

**Project Lineage:** Farm Fury: Arcade, Farm Fury: Stampede and Farm Fury: Cannonfire (the original physics-destruction "Farm Fury", renamed 2026-11-10) are separate Unity projects in separate repositories, sharing the Farm Fury brand, the character cast, the Harvest Robots and one story (Section 0). Arcade was the studio's first released title.

**Platform:** iOS and Android (primary). App identifier: `com.farmfury.arcade` on both platforms, registered under the Tenbucks_Mobile developer account. A free browser demo (Corn Field only) is live at www.farmfurygames.com/play/ (Section 12).

**Target Audience:**
- Primary: Casual mobile gamers aged 8–45 who enjoy retro-inspired arcade games
- Secondary: Existing Farm Fury players (cross-promotion, contingent on the wider franchise's active titles — see Section 14)
- Tertiary: Nostalgic players seeking modern takes on classic arcade formulas

This range is carried over from the original design pass and is not yet validated against real player data — see Section 15 for why this matters before committing UA spend.

Apple's Kids Category (Guideline 1.3) was considered and deliberately not pursued for this launch: it prohibits third-party advertising and third-party analytics outright, which is incompatible with the ad-mediation revenue this game's entire business model depends on (Section 11). General-audience listing is the only category compatible with that model as designed.

**Genre:** Arcade / Maze / Action / Casual

**Business Model:** Free-to-play. Revenue comes from rewarded and interstitial ads, a Remove Ads purchase, coin packs, cosmetic purchases (hats, trails, and character-vehicle Machine skins), and outright purchase of three additional worlds. No cosmetic or purchase affects core gameplay difficulty or ability power.

**Development Stack:** Unity 6 (6000.5.0f1), C#, with Claude Code as the primary engineering collaborator and Kling AI as the primary art-generation tool.

**Unique Selling Points:**
- Farm Fury brand recognition and character roster
- 8 playable characters, each with a unique active ability (unlike a single interchangeable Pac-Man avatar)
- A character-swap combo system — 8 discoverable combos reward using specific characters in sequence within one maze
- Forgiving-but-real stakes: 3 free respawns per maze attempt, then a coin- or ad-gated revive keeps a run alive rather than ending it outright (see Section 5)
- Content-driven progression across 7 worlds and 175 hand-verified mazes, with 3 of those worlds sold as direct, single-purchase content unlocks rather than a subscription or grind gate

---

## 2. Game Overview

**Core Gameplay Loop:** Main Menu → Level Select (choose a world, choose an unlocked maze) → Gameplay (navigate the maze, collect crops, avoid or confront Harvest Robots, use power pellets to turn the tables, survive the level timer) → Level Complete or Level Failed → back to Level Select → repeat with the next maze.

**Session Length:** Figures from the original design pass are retained as planning assumptions, but are unverified — no analytics pipeline exists yet to measure real sessions (see Sections 12–13).

| Metric | Planning assumption |
|---|---|
| Average session | 5–10 minutes |
| Individual maze | 60–90 seconds (bounded by a hard 120-second level timer) |
| Session structure | 5–8 mazes per typical play session |

**Player Fantasy:** The player IS the farm animal fighting back against the robot invasion — sneaking through the farm at night, gathering the crops the robots are trying to steal, and occasionally turning the tables to chase down the metal invaders.

---

## 3. The Farm Fury Arcade Universe

### 3.1 The farm, the team, and the premise

**The farm is called Sunflower Hollow** (decided 2026-12-05), named after the Golden Sunflower that grows in its hayloft. It is a family farm in a hollow between low hills: four fields at home (Corn Field, Vegetable Patch, Orchard, Wheat Field) and three neighbouring farms beyond the hills (Frostbite Garden, Golden Sunset, Harvest Moon). "Old MacDonald's farm" must not be used anywhere.

**The animals are called the Farm Fury** — the only name for the team ("Robots, meet the Farm Fury."). Do not use "Farm Squad" or any other team name. The animals are free-roaming farm animals: nobody cages or pens them, they go where they like, and the barn is their headquarters.

The game's own story text (Settings → Character Story → Story tab, `CharacterStoryScreen.IntroStory`, rewritten 2026-12-05 to match the above; ships with the next build):

> When the moon rises over Sunflower Hollow, the real fight begins. The Harvest Robots didn't come to smash barns and topple fences — they came for the crops. Every stalk of corn, every ripe vegetable, every last grain of wheat: the robots are hauling it all away in the dead of night, and by morning it'll be gone for good. So the animals strike back the only way they can — in secret. While the robots patrol the dark fields on their mechanical rounds, the Farm Fury slips between the rows, ducking searchlights and snatching back what's theirs, one crop at a time. Grab a power crop and the tables turn — for a few glorious seconds, the hunters become the hunted. Seven fields. One farm. All night to save the harvest. Cluck. Chase. Collect. Chaos.

### 3.2 The story of Chapter 1 (series canon)

On a quiet harvest night at Sunflower Hollow a giant spaceship shaped like a combine harvester, the **Harvest Hauler**, lands in the Corn Field. Its brain, **The Combine** (seen only as a huge red mechanical eye), has one instruction: *COLLECT EVERY CROP.* It takes that literally. Out roll the **Harvest Robots**. In one night they cut the fields into "harvest corridors" (the mazes), drill tunnels under the farm to move crops back to the ship, and grab everything that looks like a crop — corn, cabbages, fence rails, the scarecrow's hat, Horace's trophies, Percy's midnight snack and Woolly's wool.

The free-roaming animals scatter in panic. Cluck and Bessie gather everyone in the barn (Bessie rings the old barn bell in the story's first draft; the made episode starts with everyone already gathered). In the hayloft grows the **Golden Sunflower**, the oldest plant on the farm, older than the barn. When the eight animals stand around it together, it bursts in a shower of golden pollen, and each animal gets a power that matches who they already are. That pollen is the one thing robot sensors can't process: to a robot, its glow reads as a system error ("ERROR. GOLDEN PROTOCOL NOT FOUND."). That is why a power crop makes robots turn blue and flee.

Under Bessie's command and Cluck's enthusiasm the farm launches **Operation Harvest Home**: sneak into each maze at night, collect every crop, use the tunnels, watch the factory, swap in and out so nobody gets left in the maze, and send the robots packing, field by field, across all seven farms. By dawn they have taken back the corn — but the Combine's red eye is still glowing. Chapter 1 ends on: *Cluck: "But the Combine's still out there…" / Bessie: "Then so are we."* Chapter 2 (Stampede) opens at that same dawn, with the ship lifting off and the robots marching home to the Overlord.

**The four "why" rules of the world** (keep these consistent in every episode):
- **Why it's always night:** the farmer is asleep (never shown) and the robots run on moonlight-charged batteries, so they only harvest after dark.
- **Why the fields are mazes:** the robots cut the crops into corridors with hedge-trimmer arms so they can harvest row by row.
- **Why there are tunnels:** the robots drilled them to move crops back to the ship; the animals use them as shortcuts (in game: warp tunnels at the maze edges).
- **Why power crops work:** they carry the Golden Sunflower's pollen, which robot sensors read as an error.

### 3.3 Places

| Place | What it is | In the game | In the series |
|---|---|---|---|
| The barn | Red barn with a bell tower and a hayloft; the animals' headquarters | Not a playable space | Briefings (Ep 4, Ep 7), the Golden Sunflower in the hayloft |
| The Golden Sunflower | Ancient glowing sunflower growing out of the hayloft boards | The power crop is its pollen (Section 5) | Source of every power (Ep 5); glows again in Chapter 3 to grow the powers |
| Farmyard | Windmill, duck pond, scarecrow, fences, Percy's mud puddle, Horace's horseshoe pitch and trophy wall | Not playable | Ep 1–2 |
| The seven fields/farms | The mazes, one world each (Section 6) | 175 levels | Ep 8 shows one shot per world |
| The Harvest Hauler | The Combine's ship, landed in the Corn Field | Not shown | Ep 1, Ep 10 (lifts off) |
| The Robot Factory | Where robots come out in each maze | One spawn cell per maze in the level data (robots actually appear at random cells — Section 5) | "Watch the factory. That's where they come from." (Ep 7) |
| "Beyond the hills" | Frostbite Garden, Golden Sunset, Harvest Moon — three more farms | The paid worlds | Locked on Bessie's chalk map (Ep 7) |

### 3.4 Chapter 1 episodes (made)

Vertical 9:16 shorts, 40–68 s each, made in Kling AI, narrated by Cluck and Bessie. Scripts in `Tools/storyline/FarmFury_Storyline_Kling.md`.

| Ep | Title | What happens |
|---|---|---|
| 1 | The Night the Robots Came | The farm at peace; the Harvest Hauler lands; the Combine's eye; robots roll out and cut the fields into mazes |
| 2 | Chaos on the Farm | One beat per animal losing something to the robots; Billy's headbutt bounces off armour; chaos montage |
| 3 | The Debrief | "Barnyard Breakdown" talk show: Cluck and Bessie replay the landing; "Robots can't think like a farm" |
| 4 | The Barn Meeting | All eight in the barn; Cluck's rally ("So who's with me?!"); Bessie: "Every farm has a secret" |
| 5 | The Golden Glow | The Golden Sunflower; one power reveal per animal |
| 6 | Meet the Metal | A "wanted poster" for each robot |
| 7 | Operation Harvest Home | Military-style briefing = the how-to-play: crops, golden crop, tunnels, factory, seven farms |
| 8 | Into the Mazes | One shot per world, one animal's move each; dawn; "Then so are we." |
| 9 | Combo Chaos | The character-swap combos as tag-team moves |

Chapter 2 (Stampede) episodes 10–11 are made, 12–13 written; Chapter 3 (Cannonfire) episodes 14–17 are outlined. See the Stampede and Cannonfire GDDs and the saga document.

### 3.5 How game mechanics read in the story

| In the game | In the story |
|---|---|
| Collecting crops (kernels, vegetables) | Taking back what the robots harvested |
| Power crop / power pellet | A crop dusted with Golden Sunflower pollen |
| Robots turn blue and flee | Sensor error; the robots panic |
| A robot is defeated and disappears | It is bonked, powered down, sent packing or sent back to the factory — never killed or eaten |
| The player is caught by a robot | The animal is caught and fades out, then is back at the start of the maze (no story reason fixed yet) |
| Warp tunnels at the maze edges | The robots' crop-moving tunnels |
| Water tiles (only Ducky crosses) | Ponds and ditches; Ducky skips across like a stone |
| Swapping character mid-maze | Tagging a teammate in ("We swap in, we swap out") |
| Combos | Tag-team moves between two specific animals |
| Full Fury (5+ animals in one maze) | The whole farm piles in; every robot freezes |
| The 120-second level timer | No story reason fixed yet |
| Coins | No story reason fixed yet |

### 3.6 Setting atmosphere

| Aspect | Current state |
|---|---|
| Time of day | Night, warm moonlight (per-world backdrop art) |
| Mood | Playful stealth mission; cartoon-comic, never scary |
| Colour palette | Varies per world — Section 6 and Section 8 |
| Music | One dedicated track per world (all 7), a separate "Theme" for menus, and a power track while a power crop is active (Section 9) |

---

## 4. Characters

### 4.1 The playable animals — game rules

All eight animals move at exactly the same speed (4 tiles per second) and every ability has the same 10-second cooldown; only the ability differs. Unlock thresholds count mazes completed. Every robot-facing ability beats a robot outright in any state (it does not need a power crop first). Percy's roll, Bessie's slam zone and the tile of Cluck's freshly dropped egg also protect the animal from being caught by the robot it is beating.

Two abilities were substantially reworked: Percy's was a one-time wall-phase and is now a forward roll; Billy's was permanent wall destruction, then a forward charge, and since 2026-10-19 a thrown Mud Sling. Gerald's was a "Puff Up" (growing to twice his size) until 2026-10-19 and is now Feather Burst only. Nobody breaks or phases through walls any more.

| Character | Ability | Effect | Cooldown | Unlock |
|---|---|---|---|---|
| Cluck the Chicken | Egg Drop | Drops a single egg at her current position; any robot that walks over it is instantly defeated. The egg cracks and bursts (1 second) when hit, and disappears after 5 seconds if nothing walks over it. | 10s | Starter character |
| Bessie the Cow | Ground Slam | Instant shockwave defeats every robot within 2 tiles at cast; the shockwave zone then lingers 3 seconds, defeating any robot that wanders in afterward. The camera shakes. | 10s | Starter character |
| Percy the Pig | Bounce Roll | Curls into a ball and rolls 3 tiles forward (9 if buffed by Earthquake Roll / Kick and Roll) in his current facing direction at 0.12 s per tile, instantly defeating any robot touched; stops early at a wall. His sprite becomes a rolling-ball pose for the roll. | 10s | After 5 mazes completed |
| Woolly the Sheep | Triple Clone | Spawns 2 AI-controlled look-alike clones that wander and collect crops for 10 seconds. | 10s | After 10 mazes completed |
| Ducky the Duck | Skip Shot / Water Spout | Next to an unused water tile pair he teleports across it (each pair works once per maze). Anywhere else he fires a Water Spout: a spinning projectile that travels 3 tiles in his facing direction and defeats the first robot it touches. | 10s | After 15 mazes completed |
| Horace the Horse | Horseshoe Throw | Throws a spinning horseshoe (a hay bale with his Machine skin) 3 tiles forward (6 if buffed by Crossfire), 0.4 s per tile, defeating the first robot it touches; horseshoe and robot vanish together. Stops early at a wall. | 10s | After 20 mazes completed |
| Gerald the Turkey | Feather Burst | Fires a spinning burst of feathers 3 tiles in his facing direction, defeating the first robot it touches. He stays his normal size. | 10s | After 30 mazes completed |
| Billy the Goat | Mud Sling | Flings a glob of mud 3 tiles ahead (holding a slinging pose for 0.3 s on left/right throws); the first robot it hits is defeated (mud splat). On a miss it leaves a mud pile for 3 seconds that defeats the next robot to walk in. Ported from Farm Fury: Stampede. | 10s | After 40 mazes completed |

### 4.2 The animals — character profiles

These profiles combine the game (ability, in-game Character Story text) and the series (look, personality, voice, catchphrase, power origin). Reference art for every animal: `Assets/_Project/Sprites/Characters/<Name>ThumbsUp.png` (thumbs-up portrait), `<Name>_front/back/left/right.png` (walk poses), the framed select card under `Sprites/UI/`, and the approved 3D stills from the series in `FarmFury_Technical/FarmFury_Artwork/Video/EpNN_Clips/`.

#### Cluck the Chicken — narrator, heart of the team
- **Look:** small round golden-orange chicken, big red comb, wide eyes, orange beak and feet.
- **Age:** young — the youngest of the team.
- **Personality:** young, brave and full of life. A tiny chicken with a big heart: always first in, never backs down, treats every night as the adventure of her life. Bursting with energy, a little dramatic for fun ("It was a brave scream."), quick with a cheeky joke, completely loyal. She is never anxious or timid — fear just makes her louder.
- **Voice:** small, fast, bright, high-pitched female voice; breathless excitement, comic timing.
- **Catchphrase:** *"Cluck. Chase. Collect. CHAOS!"* (the game's tagline is her battle cry).
- **Moves:** quick scurrying steps, flapping when excited, puffing out her chest.
- **Relationships:** Bessie's partner and co-narrator. Only Bessie calls her **"Clucky"**; she protests ("Don't call me—") and secretly loves it.
- **In game (Story tab):** "the fastest set of feathers on the farm — first through the gate and first to reach the crops every single night."
- **Power origin:** she never stops leaving surprises behind her; the pollen turns her eggs golden and robot-busting.
- **Cosmetic tie-in:** Clucky's Tractor (Machine skin) — she drives a tractor and her egg becomes an oil spill.
- **Pronoun:** she.

#### Bessie the Cow — narrator, the commander
- **Look:** big black-and-white cow, pink nose, tan horns, **gold bell on a red collar** (the bell is what tells her apart from Billy).
- **Personality:** the farm's calm, dry-witted mother figure. She has seen storms, foxes and tractors; a spaceship is one more thing. Speaks slowly, misses nothing, few words that land hard.
- **Voice:** warm, low, unhurried mature female voice; deadpan, a little gravel, motherly authority.
- **Catchphrases:** *"Steady, Clucky."* / *"Now that's what I call a ground rule."*
- **Moves:** slow, heavy steps that shake the ground; rings her bell to get attention.
- **In game:** "What Bessie lacks in speed, she makes up for in sheer presence."
- **Power origin:** she has always been the ground the farm stands on; when she stamps, the earth listens.
- **Cosmetic tie-in:** Bessie's Milk Tanker — her shockwave becomes a milk splash.
- **Pronoun:** she.

#### Percy the Pig — the happy-go-lucky one
- **Look:** round pink pig, big grin, black hooves.
- **Personality:** cheerful, snack-obsessed, last to notice danger, first to laugh about it. Tougher than he looks.
- **Voice:** cheerful, round, slightly husky young male voice; laughs easily, a little slow on the uptake.
- **Catchphrase:** *"Roll with it!"*
- **In game:** "may look built for napping, but tuck him into a ball and he's the fastest thing in the field."
- **Power origin:** a lifetime of rolling in mud; now he rolls like a bowling ball.
- **Story beat:** a robot steals his midnight corn cob off his tummy (Ep 2).
- **Pronoun:** he.

#### Woolly the Sheep — the overthinker
- **Look:** fluffy cream wool, black face and legs.
- **Personality:** anxious, polite, worries about everything ("What if there are MORE robots?"). Always wished there were more of her to get things done.
- **Voice:** soft, polite, anxious young female voice; fast when nervous, apologetic, a slight tremble.
- **Catchphrase:** *"Ewe can never have too many of me."*
- **In game:** "figured out early that one sheep can only be in one place at a time — so now she doesn't have to be."
- **Power origin:** the pollen grants her wish — two extra Woollys, just as nervous.
- **Story beat:** the Drone vacuums the wool off her back ("It took me a YEAR to grow this!").
- **Pronoun:** she.

#### Ducky the Duck — the cool dude
- **Look:** bright yellow duck, half-closed relaxed eyes, orange bill; sunglasses in the series.
- **Personality:** the cool dude. Laid-back surfer type, unflappable, never in a hurry; the only one not panicking, mostly because he hasn't noticed yet. Cool, not smug.
- **Voice:** laid-back, unbothered young male voice; slow drawl, never raised.
- **Catchphrase:** *"Just go with the flow, dude."*
- **In game:** "No fence, wall, or robot patrol has ever stopped Ducky — he just goes around them."
- **Power origin:** always happiest in the pond; he skips across water like a stone and blasts a golden water spout. Marketing calls Skip Shot **"Water Skip"**.
- **Pronoun:** he (decided 2026-10-15).

#### Horace the Horse — the noble one
- **Look:** chestnut horse, white blaze, black mane, big expressive eyes.
- **Personality:** a noble horse — dignified, gallant and honourable, the farm's quiet gentleman. Proud of his craft as the horseshoe-pitch champion, but proud the way a knight is proud, not a braggart. Polite, steady under pressure, protective of the others; when he throws, it's clean and true. Disbelief rather than rage when wronged ("…Did that tin can just take my trophies?").
- **Voice:** warm, confident, well-spoken male voice with a hint of country twang; noble and composed, a gentleman's calm with a flourish on "Ringer!".
- **Catchphrase:** *"Ringer!"*
- **In game:** "Horace doesn't run from a fight — he throws it."
- **Power origin:** years at the horseshoe pitch; now his throws glow gold.
- **Story beat:** a robot scoops up his trophies (Ep 2).
- **Cosmetic tie-in:** Horace's Hay Baler — he throws hay bales instead of horseshoes.
- **Pronoun:** he.

#### Gerald the Turkey — the old grump
- **Look:** big dark-brown turkey, huge fanned tail, red face, permanently furious eyebrows.
- **Age:** old — the farm's old-timer.
- **Personality:** the old grump — set in his ways, permanently offended by everything (the robots, the noise, the moon, Cluck's enthusiasm, "kids these days") and quick to explode. His temper is the farm's secret weapon. He and young Billy bicker constantly: Gerald grumbles, Billy bounces.
- **Voice:** grumpy, older, nasal male voice; huffy and clipped, swings from mutter to outburst.
- **Catchphrase:** *"You want feathers? I'll GIVE you feathers!"*
- **In game:** "Gerald's temper is legendary, and when he loses it, the whole farm knows it."
- **Power origin:** he always ruffled his feathers when annoyed; now it comes out as a golden feather burst. He no longer grows or puffs up.
- **Relationships:** bickers with Billy ("Fine. FINE. But I'm not happy about it." / "You're never happy about it!").
- **Pronoun:** he.

#### Billy the Goat — the young one
- **Look:** black-and-white goat, curved tan horns, **grey goatee, no bell**. His game art is easily mistaken for a cow; always describe the goatee, horns and no bell.
- **Age:** young.
- **Personality:** a young, energetic billy goat. Headstrong and fearless, charges first and thinks never, treats every gate, wall and robot as a challenge. Bouncy, loud, always up for it, fiercely protective of the little ones. Gerald's favourite thing to complain about.
- **Voice:** young, energetic, gruff male voice; blunt, loud, action-first; a little bleat in the laugh (the saved ElevenLabs voice "Billy the Goat", as designed).
- **Catchphrase:** *"Head first. Questions later."*
- **In game:** "Billy's never met a mud puddle he didn't want to throw."
- **Power origin:** his headbutt bounces off robot armour (Ep 2), so he does what goats do with mud: he flings it ("Okay… maybe MUD first.").
- **Pronoun:** he.

**The farmer** is never shown (asleep). The animals never speak to humans.

**The team at a glance:** Cluck young, brave and full of life · Bessie calm, wise, dry-witted commander · Percy happy-go-lucky snack lover · Woolly the anxious overthinker · Ducky the cool dude · Horace the noble horse · Gerald the hot-tempered old grump · Billy the young, energetic goat. Use these personalities in all three games.

### 4.3 The Harvest Robots — game rules

Six robot types are defined in data; five are in active use. Heavy is excluded from every level (its art was removed). All robots have the same base speed (2 tiles per second — half an animal's) apart from the Drone (0.5x) and Heavy (0.7x). Daily Challenge runs make every robot 1.25x faster.

All robots alternate Chase (20 s) and Scatter (5 s, heading for their own corner of the maze). A power crop turns every robot Vulnerable: it reverses on the spot, turns blue, flashes white in the last 2 seconds, and flees toward the point of the maze farthest from the player at 0.85x its normal speed. A robot defeated in any way pauses for half a second showing its "eyes" sprite, then disappears for the rest of that maze attempt — dying does not bring it back; only the next level load does.

| Robot | Behaviour | Speed | Threat |
|---|---|---|---|
| Harvester Robot | Direct pursuit — always heads toward the player's current position by shortest path. | Normal | Low (predictable path) |
| Scout Robot | Predictive interception — targets 4 tiles ahead of the player's facing direction. | Normal | Medium |
| Patrol Robot | Flanking — positions itself opposite the Harvester relative to the player (falls back to direct pursuit if no Harvester is present). | Normal | Medium |
| Drifter Robot | Chases when the player is more than 8 tiles away, retreats toward its own corner when close. | Normal | Low-Medium |
| Drone Robot | Ignores interior walls (still blocked by the maze's outer border) and heads straight for the player. | Half speed | Very High |
| Heavy Robot | Defined in data (direct pursuit, 2 hits to defeat) but not spawned in any shipped level; its art was removed from the project. | 0.7x | Not currently in play |

### 4.4 The robots — character profiles

The robots are not evil; they are **over-efficient**. The Combine told them to collect every crop and they take it far too literally. They are funny because they are so serious. Kid-safe rule: robots are bonked, zapped, powered down, sent packing — never killed, eaten or destroyed (Section 19).

| Robot | Look (game art) | Personality | Voice | Signature line |
|---|---|---|---|---|
| **Harvester** | Big red tracked robot with long arms and a crop hopper on its back | The foreman; blunt, single-minded, always walks straight at you | Blunt, heavy, low; short barked commands | "CROP DETECTED. COLLECTING." |
| **Scout** | Small pink robot with a little hat and an antenna | The know-it-all; predicts where you're going | Precise, nasal, smug, like a calculator that thinks it's a genius | "Calculating your next move… you will go LEFT." |
| **Patrol** | Cyan tank-bodied robot | The rule-follower; always works with the Harvester and boxes you in | Clipped, by-the-book, radio-dispatch feel | "Flanking procedure engaged. Partner, go." |
| **Drifter** | Orange square-headed robot with a scowl | Moody, indecisive; brave from far away, nervous up close | Wobbly, nervous, like a machine with loose parts | "I'm coming for y— …actually, never mind." |
| **Drone** | Round silver drone with four rotors and a grin (data placeholder colour: purple) | The creepy-cute one; floats over walls, giggles | High, airy, giggly, smug | "Walls? How quaint. Hee hee." |
| **Heavy** | No art | Not in the story; kept in reserve as a "something bigger is coming" tease | — | — |

Reference art: `Assets/_Project/Sprites/Robots/` (HarvestorRobot, ScoutRobot, PatrolRobot, DriftRobot, Drone; RobotEyes for the defeated moment). Game art for Harvester, Scout, Patrol and Drifter covers all four facings; the Drone is one symmetric sprite. There is no dedicated "scared/blue" sprite — the game tints the normal sprite blue.

**Story-only villains (no gameplay):**
- **The Combine** — the brain of the Harvest Hauler, seen only as a giant red mechanical eye. Very deep, slow, booming, pompous voice. "COLLECT. EVERY. CROP." / "Target: farm. Instruction: collect every crop. Every. Single. One." It reports to the Overlord ("Overlord. The farm… fought back.").
- **The Robot Overlord** — introduced in Chapter 2. Always a silhouette or a single red eye behind glass; no full design exists. Slow, quiet, velvety voice with an electronic double — "the Combine booms, the Overlord purrs." "Then bring me the farm."
- Chapter 2/3 bosses (Commander, Frost Tyrant, Mill Stone Mauler, Storm Baron, Deep Dredger, Drill Rig, Ringmaster, Harvester Prime) belong to Stampede and Cannonfire — see their GDDs. None appear in Arcade.

---

## 5. Gameplay Mechanics

**One maze, start to finish (what a viewer sees).**
1. **The view.** Straight down from above, landscape. The maze is a 12 × 9 grid of tiles on the world's night backdrop; the camera follows the animal and shows about 9–10 rows at a time. Walls are solid hedge/field tiles; every open tile holds a crop.
2. **Start.** The animal appears on its start tile, facing down. Robots then appear one by one (a beep each): the first after about 2 seconds, then one every 4 seconds, each on a random open tile away from the player — not all from the factory tile. A world's first five mazes have 2 robots; its last six have 5.
3. **Moving.** The animal moves only while a direction is held (4 tiles per second, twice a normal robot's speed) and stops the instant it is released. It walks over crops to collect them (a pickup chime). Edge tunnels wrap it to the matching tunnel on the other side. Only Ducky can step onto water tiles (pond tiles found in mazes from Corn Field level 16 onward).
4. **The robots' rhythm.** For 20 seconds the robots hunt, each in its own way (Section 4.3); for 5 seconds they scatter to their corners; repeat.
5. **The power crop.** One glowing power crop sits somewhere in every maze. Eating it switches the music to the power track; every robot turns blue, spins round and runs for the farthest corner. For about 9.5 seconds (17 on a Rainbow crop) touching a blue robot beats it: 200, then 400, 800, 1,600 points, +5,000 if every robot is caught on one crop. In the last 2 seconds the blue robots flash white. Then the music returns and the hunt resumes.
6. **Abilities.** Each animal's ability is ready at the start and re-arms 10 seconds after use; the ability icon pulses and chimes when ready. Abilities beat robots at any time, power crop or not.
7. **Swapping.** The player can open the character screen mid-maze (the game pauses) and tag in any unlocked animal; the new one appears on the same tile, facing the same way, with a short fade-in. Certain tag sequences fire a combo, shown by a combo banner and jingle.
8. **Getting caught.** A robot touching the animal (outside a power crop) plays the death sound; the animal fades out over 0.6 s and, about 1.5 s after the catch, reappears at its start tile in a burst of twinkling stars. Robots go back to their own spawn tiles; collected crops and score stay. The fourth catch in one maze brings up the revive offer (coins or a rewarded ad) instead.
9. **Ending.** Collect every crop → Level Complete (1–3 stars, score, coins, then any New Character or New World unlock card). Run out of time (120 seconds; the timer pulses red for the last 15) or decline the revive → "Game Over".

**Movement System.** Hold-to-move, not auto-run. The character advances only while a direction is actively held (keyboard, on-screen D-pad, or a completed swipe); releasing the input stops the character immediately, wherever it is — including mid-tile. Switching direction, including a full 180-degree reversal, takes effect instantly, with no cooldown and no requirement to be at an intersection. This replaced an earlier queue-and-auto-run model (closer to classic Pac-Man) that read as unresponsive in practice. Movement is strictly 4-direction; diagonal movement is not possible.

**Crop Collection.** Two collectible tiers exist per world (not four — the original design's "special" and "golden" 200/500-point tiers were never built; see Section 14):

| Tier | Points |
|---|---|
| Corn kernel (or per-world equivalent) | 10 |
| Vegetable (or per-world equivalent) | 50 |

A maze also carries a per-world themed bonus pickup (Orchard: Cherry, Wheat: Grain Sack, 10 of each, awarding coins directly rather than maze score) and one universal coin pickup on every maze regardless of world. Corn Field and Vegetable Patch have no themed bonus of their own. Level completes when every required crop is collected.

**Power Pellets.** Exactly one power pellet spawns per maze (a hard cap, regardless of how many pellet spawn points a level's data defines). Its tier is randomly rolled per maze:

| Tier | Roll odds | Duration |
|---|---|---|
| Sunflower (standard) | 70% | 5 seconds |
| Golden Wheat (rare) | 20% | 9.5 seconds |
| Rainbow (very rare) | 10% | 17 seconds |

These are the raw roll odds, but since every maze has exactly one pellet and that sole pellet is always treated as "the special one," a Sunflower roll is silently promoted to Golden Wheat — Sunflower can never actually appear in a real maze. The effective in-game distribution a player experiences is Golden Wheat ~90%, Rainbow ~10%, Sunflower 0%.

While active: robots turn Vulnerable and flee; the player defeats robots for escalating points. Eating a second pellet while one is already active extends the remaining time to the new pellet's duration if longer — it never shortens an already-running window.

**Chain Scoring:**

| Event | Points |
|---|---|
| First robot eaten | 200 |
| Second robot eaten | 400 |
| Third robot eaten | 800 |
| Fourth robot eaten | 1,600 |
| All robots on one pellet activation | +5,000 bonus |

**Character Abilities & Swapping.** During any maze, the player can pause and swap to a different unlocked character. Swapping costs 1 coin (free if the player currently has zero coins). Strategic swapping enables using multiple abilities in one maze and triggers the combo system below.

**Combo System.** Certain character-swap sequences within one maze trigger a combo effect, consumed on the named ability's next activation (Full Fury fires immediately instead).

| Combo Name | Trigger | Effect |
|---|---|---|
| FEATHER STORM | Cluck → Woolly | Woolly's clones drop eggs as they walk |
| EARTHQUAKE ROLL | Bessie → Percy | Percy's next Bounce Roll travels 9 tiles instead of 3 |
| SKIP SHATTER | Ducky → Woolly | Ducky's next Skip Shot spawns 2 wool clones at the destination |
| DOUBLE SLAM | Bessie → Bessie (2nd+ activation) | Ground Slam radius doubles to 4 tiles |
| CROSSFIRE | Billy → Horace | Horace's next horseshoe (or hay bale) throw travels twice as far — 6 tiles instead of 3 |
| IRON STAMPEDE | Bessie → Gerald | Gerald's next Feather Burst fires in all four directions at once |
| KICK AND ROLL | Horace → Percy | Same buff as Earthquake Roll — 9-tile roll |
| FULL FURY | 5+ distinct characters used this maze | Immediate: every robot on the maze is stunned for 5 seconds |

**Respawn & Revive System.** A maze is not endless. The player has 3 free respawns per maze attempt. On the 4th death, the run does not end immediately — a Revive Prompt offers:
- Pay 5 coins to revive on the spot (disabled up front if the player can't afford it)
- Watch a rewarded ad (the `continue_after_death` placement) — the revive is only granted if the ad SDK confirms the reward actually fired, not merely that the ad was shown
- Decline — the run ends, identical to how a 4th death behaved before this feature existed

Separately, a 120-second level timer runs independently of the respawn count and ends the run directly on timeout — no revive is offered for a timeout, only for the respawn cap. The on-screen timer pulses a red warning colour in the final 15 seconds.

**Scoring System.** Crop and chain-kill points are tracked live. A maze's final result adds a capped time bonus and a capped perfect-run bonus on top of the running score, then assigns 1–3 stars against an estimated maximum-possible score for that level (1 star for completing at all, 2 stars at 75% of the estimate, 3 stars at 95%). This estimate is a deliberate approximation, since the real achievable chain-kill bonus depends on how many robots happen to be near the player when each pellet triggers. Coins earned per level: 10 + (stars × 5).

**Difficulty Progression.** Difficulty resets at the start of every 25-level world rather than climbing once across all 175 levels.

| Levels within a world | Robots |
|---|---|
| First 5 | 2 robots |
| Next 7 | 3 robots |
| Next 7 | 4 robots |
| Final 6 | 5 robots |

Robot type is drawn from a rotating roster of Harvester, Scout, Patrol, Drifter, and Drone (Heavy is excluded — see Section 4). This is a first-pass difficulty default, easily retuned per level. No procedural, unbounded-difficulty "Endless" mode exists — see Section 14.

---

## 6. Level Design

**Maze Structure.** Every maze in every world uses the same fixed 12×9 tile grid — not the original design's 28×31 "standard Pac-Man dimensions." Each maze has exactly one power pellet and one single-cell Robot Factory spawn point (not an open "ghost house" area). Player start position is read from the maze's own authored layout, not fixed to a universal bottom-centre coordinate. Warp tunnel tiles are paired by matching same-row tiles first, then falling back to same-column pairing for whatever remains.

**Farm-Themed Maze Worlds.** 175 levels total. Worlds 1–4 unlock sequentially by star progress on the previous world's final level; Worlds 5–7 unlock purely on purchase — there is no star requirement to enter a purchased world, though levels within it still gate on the previous level's stars.

| World | Levels | Access | Look | Crops (common / rarer) | Power crop | Extras |
|---|---|---|---|---|---|---|
| 1. Corn Field | 1–25 | Free | Golden corn-stalk walls on rich brown soil; backdrop of cornfield, red barn and big moon | Corn kernel / corn cob | Glowing sunflower | Where the Harvest Hauler landed; water tiles from level 16 |
| 2. Vegetable Patch | 26–50 | Free | Vegetable rows, lattice fences, tilled earth | Carrot / cabbage (exactly 10 cabbages per maze) | Apple | — |
| 3. Orchard | 51–75 | Free | Fruit-tree walls, fallen leaves, deep purple sky | Small red apples (both tiers) | A big red apple | 10 cherries per maze (1 coin each) |
| 4. Wheat Field | 76–100 | Free (last free world) | Wheat sheaves, cracked dry earth | Mini loaves (both tiers) | A golden maize cob | 10 grain sacks per maze (1 coin each) |
| 5. Frostbite Garden | 101–125 | $3.99 | Snowy night garden: vegetable-bed walls, dirt paths with snow drifts. The Level Select badge reads **"Frozen Garden"** | Carrot / cabbage | Its own power-crop art | — |
| 6. Golden Sunset | 126–150 | $3.99 | Wheat fences glowing in warm sunset-orange light | Wheat kernels (both tiers) | Its own power-crop art | — |
| 7. Harvest Moon | 151–175 | $3.99 | Under a giant orange harvest moon | Corn kernel / corn cob (Corn Field's) | Its own power-crop art | — |

Every maze also has one coin. All seven worlds have their own wall, floor, backdrop, warp-tunnel and Level Select shield art and their own music track. The same five robots appear in every world (no per-world robot designs in Arcade — those start in Stampede).

**World Purchase.** Each of the three additional worlds is sold as a single $3.99 non-consumable purchase that unlocks the whole 25-level world outright — not a subscription, not a per-level purchase, and not a cosmetic reskin of an already-owned world (an earlier "Maze Theme" reskin concept was built and then fully removed in favour of this model). Reachable from the Shop hub's Worlds icon (moved off Settings in a later navigation reorg), and by tapping a locked-but-purchase-gated world's badge directly in Level Select.

**Special Level Types.** Bonus Rounds and Boss Levels were part of the original design and have not been built — see Section 14. No level in the shipped build differs structurally from a normal maze.

---

## 7. User Interface

**Gameplay HUD (Landscape).** Score and the countdown Timer are stacked in the top-left corner. A coin-balance chip sits top-right. Bottom-right, stacked bottom-to-top: a watch-ad skip-cooldown button, the active character's ability icon above it (pulses when off cooldown, with a coin-cost skip badge overlaid — enlarged and continuously spinning as of a later pass), the Swap Character button, and a Locker button (opens an in-maze "try what you've bought" cosmetics panel) topmost. Bottom-left: a 4-direction on-screen D-pad, with Pause positioned directly above it. No separate on-screen Level indicator. Character swapping opens directly from this HUD (the Swap Character button, or the Tab keyboard shortcut), not from the Pause menu.

**Main Menu.** Three buttons on the title art: Play (→ Level Select), Settings, and Exit (calls `Application.Quit()` — functional on Android, a documented no-op on iOS since Apple doesn't allow an app to self-terminate). Settings opens a Menu Hub overlay with two signs — SETTINGS and Shop.

**Settings.** Reached via Main Menu → Settings → Menu Hub's SETTINGS sign (or directly from Pause's own Settings button). A single row of 4 icon cells: Music mute toggle, Leaderboards, Character Story, and Policies (Legal screen with working Privacy Policy and Terms of Use links, both opening pages hosted at www.farmfurygames.com; both are still drafts pending legal review). Shop, Restore Purchases, and the Worlds entry all moved off this screen onto the Shop hub. Volume sliders, a language selector, and vibration/handedness toggles from the original design are still not present.

**Level Select.** Two states on one screen. World-select shows a horizontally flickable carousel: a Daily Challenge shield first, followed by all 7 world badges (locked free worlds dimmed but shown; locked purchase-gated worlds fully tappable, opening the World Purchase screen). Tapping the centred badge reveals that world's 4-column tile grid showing lock state and star rating. This replaced the original design's isometric world map with a connecting path (built at one point, later removed).

**Pause Menu.** Four icons — Play/Skip/Settings/Quit — the same layout Level Failed uses. Play resumes gameplay (the only way to un-pause). Skip returns to Level Select. Settings opens the Settings panel. Quit returns to Level Select's world-select state. Swap Character moved to the Gameplay HUD.

**Level Complete Screen.** Simplified from the original design: shows star rating and total score only (the crop/robot/time/perfect-bonus breakdown is still computed, just not displayed). A single Play button (bottom-left) advances to the next unlocked level's tile. Home and Settings buttons were removed. A Double Coins button (bottom-right, rewarded ad, doubles that completion's coin payout) took the vacated corner.

**Shop, Cosmetics, and World Purchase Screens.**
- Shop hub (from Settings' Menu Hub): 4 icons — Cash (→ Coin Purchase), Worlds (→ World Purchase), Ads (direct Remove Ads purchase, no sub-screen), Cosmetics (→ Cosmetics Hub)
- Coin Purchase screen: 4 coin-pack plaques + Restore Purchases (moved here from Settings)
- Cosmetics chooser: three entry icons — Hats, Trails, and Machines (Machine Cosmetics — full character-vehicle skins)
- Hat / Trail purchase screens: framed item icons, each with a flat $1.99 price plaque
- Machines purchase screen: framed item icons, each with a flat $3.99 price plaque, same shape as World Purchase
- World Purchase screen: the 3 world shields + a $3.99 price plaque

---

## 8. Visual Design

**Art Style.** Consistent with the Farm Fury brand — warm, 3D-rendered cartoon aesthetic, produced via Kling AI and wired into a 2D tile-based renderer.

**Character Sprites — Current Completeness.** Coverage varies by character. All 8 characters have a unique active ability and are fully playable; several still fall back to their front-facing sprite for one or more directions where dedicated art hasn't landed yet (most notably Up-facing art, which no character has dedicated frames for). No character currently has a distinct defeat or victory animation frame — level-end states are communicated through screen transitions and the character fading out.

**Colour Palette:**

| Colour | Hex Code | Usage |
|---|---|---|
| Primary Orange | #E85D04 | Titles, primary UI |
| Secondary Brown | #8B4513 | Wood elements |
| Accent Gold | #FFD700 | Rewards, celebrations |
| Wall Brown | #4A2C1A | Maze walls (placeholder-art baseline; real per-world wall art now covers this in most worlds) |
| Crop Yellow | #F5C842 | Standard crops |
| Power Sunflower | #FFC300 | Power pellets |
| Robot Red | #CC2200 | Enemy robots |
| Robot Blue | #4A9BD1 | Vulnerable robots (still colour-tint only — no dedicated Vulnerable-state sprite exists yet) |

**Known Placeholder Art:**
- Vulnerable robot state (colour tint only, no dedicated sprite)
- Loading screen background (uploaded but not wired into any screen)
- Several minor UI chrome elements without dedicated icon art

---

## 9. Audio Design

**Music.** All 7 worlds have their own dedicated background track (since 2026-09-13), plus a separate "Theme" track for the title screen, Main Menu and Level Select. Music crossfades to a second track (EatRobot.mp3, the "power track") for the duration a power crop is active, then crossfades back to the world track. Leaving a maze always returns to Theme.

**Sound Effects.**

| Event | Trigger |
|---|---|
| Animal death | Start of the player death sequence |
| Crop pickup | Every corn/vegetable crop collected (shared cue for both tiers) |
| Coin pickup | Every coin collected |
| Ability ready | The instant an ability's cooldown reaches zero |
| Rare pellet pickup | Collecting a Golden Wheat or Rainbow pellet (not the standard Sunflower tier) |
| Robot spawn | Every robot spawn, including level start |
| Robot defeated | The moment a robot is actually defeated, whichever kill method triggered it |
| Combo triggered | The instant a real combo's celebration callout appears |
| Per-character ability cast | A dedicated mechanical cue (not a voice bark) per activation for 7 of the 8 characters — Cluck, Bessie, Percy, Billy, Horace, Gerald, Ducky. Woolly has none (checked against the code 2026-12-05; CLAUDE.md's "all 8" note is wrong). |

These are short mechanical/impact cues (egg crack, hoofbeat, etc.), not voice performances — per-character voice barks on ability use (Squawk, Moo, Oink, etc.) were part of the original design and are not built — see Section 14.

---

## 10. Progression Systems

**Character Unlocks** (verified directly against the current build's character-data source — unchanged from the original design):

| Character | Unlock requirement |
|---|---|
| Cluck | Available from start |
| Bessie | Available from start |
| Percy | Complete 5 mazes |
| Woolly | Complete 10 mazes |
| Ducky | Complete 15 mazes |
| Horace | Complete 20 mazes |
| Gerald | Complete 30 mazes |
| Billy | Complete 40 mazes |

**Coin Economy.** Coins earned: 10 + (stars × 5) per level completed. The original design's separate "1 per level / 5 per new best / 10 per boss / 25 per daily challenge" bonuses were never implemented as separate lines — superseded by this single formula.

| Coins spent on | Cost |
|---|---|
| Character swap mid-maze | 1 coin (free if balance is 0) |
| Revive on the 4th death | 5 coins |
| Skip current ability cooldown | 3 coins |

**Cosmetics System.** Three cosmetic categories exist: Hats, Trails, and Machines (a full character-vehicle skin, the `CosmeticType.Skin` data type's first real use). Maze Theme was built and then fully removed in favour of the World Purchase model. Character accessories (glasses, bows, bandanas) were never built as their own category. Hats and Trails are each a flat $1.99 real-money purchase; Machines are $3.99 — not the original design's coin-priced system for any of them.
- Hats (5): Baseball Cap and Cowboy Hat (each real per-character art, one purchase grants and auto-equips every character's own version, all 8 at once), Sombrero, Chef Hat, Crown (all three universal one-size sprites, no per-character art)
- Trails (6): Corn Husk, Ember, Sparkle Dust, Rainbow Ribbon, Confetti, Bubbles — the first 4 render via a procedural tinted trail effect or fading afterimages of the real icon art; Confetti/Bubbles added later
- Machines (3): Clucky's Tractor, Bessie's Milk Tanker, Horace's Hay Baler — each exclusive to the one character it was drawn for, purely cosmetic reskins of that character's existing ability hazard (same power, same cooldown — never pay-to-win); while equipped, the Gameplay HUD's ability button shows the machine's own badge icon in place of the character's ability icon

**Daily Challenge.** A shield inserted as the first item in the Level Select world carousel, not a separate menu screen. It picks a real, already-existing level from whichever worlds the player currently has unlocked, using a date-based seed, and applies a 1.25x robot-speed multiplier. A character-restriction rule exists but is checked only after the run completes, not enforced live — a player can freely swap characters mid-challenge, and the run simply won't register as a valid Daily Challenge completion if more than one character was used.

---

## 11. Monetisation

**Free-to-Play Philosophy.** No energy walls, no pay-to-win, no loot boxes. Every purchase buys convenience, cosmetics, or additional content — never gameplay advantage or access to content that isn't also reachable for free (deliberate exception: the 3 purchase-gated worlds, sold outright as additional content).

**Ads.** All ad requests are treated as child-directed (COPPA) — set at the platform dashboard level and in the SDK before initialisation. Mediated via Unity's Ads Mediation (LevelPlay), mediating **AdMob and Unity Ads** (not AdMob alone). As of 2026-09-20, on Android LevelPlay init succeeds and all three ad units are recognised (two configuration errors were found and fixed: a wrong app key, and ad unit names supplied where the SDK needs the real Ad Unit IDs), but every ad request still returns `509 No fill` and no ad has been shown yet; the cause has not been determined. On iOS, LevelPlay init was failing (`Error 2080`); the app key and ad unit IDs in the build were found to be wrong and have been corrected in code, but iOS has not been rebuilt or retested, so it is unknown whether that resolves it. A parental arithmetic gate (`ParentalGateController`) is built and wired in front of every real-money purchase surface (Remove Ads, Coin Purchase, Cosmetic/World Purchase) — this closes the gap the previous version of this document flagged as open.
- Rewarded video — 3 placements: continue after death (revive), double coins on Level Complete, skip current ability cooldown. Reward only granted if the SDK confirms it actually fired.
- Interstitial — every 6 levels (configurable), skipped entirely if Remove Ads is owned. Gameplay is frozen (not merely covered) for its duration.

**In-App Purchases.** **22 real-money products** defined in code (up from an earlier count of 15 — 7 more were added since: Chef Hat, Crown, Confetti Trail, Bubbles Trail, and the 3-item Machine Cosmetics category). All 22 are registered in App Store Connect (approved with iOS 1.0 on 2026-11-03) and were created in Google Play Console on 2026-09-21. Purchases were confirmed working end-to-end on iOS TestFlight.

| Product | Price | Notes |
|---|---|---|
| Remove Ads | $4.99 | One-time, non-consumable. Includes 100 bonus coins. Rewarded ads remain available afterward — only the interstitial is removed. |
| Coin Pack — 100 coins | $0.99 | Consumable |
| Coin Pack — 500 coins | $3.99 | Consumable |
| Coin Pack — 5,000 coins | $9.99 | Consumable |
| Coin Pack — 15,000 coins | $19.99 | Consumable |
| Hat — Baseball Cap (all 8 characters) | $1.99 | Non-consumable, real per-character art |
| Hat — Cowboy Hat (all 8 characters) | $1.99 | Non-consumable, real per-character art |
| Hat — Sombrero | $1.99 | Non-consumable, universal sprite |
| Hat — Chef Hat | $1.99 | Non-consumable, universal sprite |
| Hat — Crown | $1.99 | Non-consumable, universal sprite |
| Trail — Corn Husk | $1.99 | Non-consumable |
| Trail — Ember | $1.99 | Non-consumable |
| Trail — Sparkle Dust | $1.99 | Non-consumable |
| Trail — Rainbow Ribbon | $1.99 | Non-consumable |
| Trail — Confetti | $1.99 | Non-consumable |
| Trail — Bubbles | $1.99 | Non-consumable |
| Machine — Clucky's Tractor | $3.99 | Non-consumable, Cluck-exclusive skin |
| Machine — Bessie's Milk Tanker | $3.99 | Non-consumable, Bessie-exclusive skin |
| Machine — Horace's Hay Baler | $3.99 | Non-consumable, Horace-exclusive skin |
| World — Frostbite Garden | $3.99 | Non-consumable, 25 levels |
| World — Golden Sunset | $3.99 | Non-consumable, 25 levels |
| World — Harvest Moon | $3.99 | Non-consumable, 25 levels |

The original design's coin-pack pricing included a 1,500-coin/$9.99 tier and priced the top two tiers at $19.99/$49.99; the shipped pricing dropped the 1,500 tier and repriced the top two tiers down.

**Not Built.** Season Pass and the original design's cross-promotion mechanic — see Section 14.

---

## 12. Technical Specifications

**Architecture.** Single-scene architecture — every level is data (ScriptableObjects), swapped in place rather than loaded via separate Unity scenes. All game data (levels, characters, robots, cosmetics) loads via `Resources.LoadAll` at startup.

**Data Storage — a genuine gap versus the original plan.** There is currently no backend of any kind. All player progress, coin balance, unlock state, settings, and purchase records live in local PlayerPrefs only. The original design specified a Supabase-backed cloud sync; that still doesn't exist, so there's no cross-device progress restore beyond platform purchase-restore. Analytics (the original design specified Firebase Analytics; Unity Gaming Services Analytics was used instead — see below) is now wired in code as of 2026-09-18, but no real data has been verified flowing yet — see the Analytics status note in Section 13.

**Platform Support.** iOS (iPhone only for v1) and Android. Orientation is landscape only. Minimum iOS version confirmed at 15.0 — a deliberate choice: iOS 26 accounts for roughly 70% of active iPhones and iOS 18 another ~18%, with every version below iOS 18 collectively in the low single digits. iPad support is switched off for v1 (target device set to iPhone only): the fixed-corner HUD was never tested against iPad's Split View or Stage Manager, and no iPad hardware exists in the current dev environment to test against.

**Localization.** English only for launch. No localization infrastructure exists (no Unity Localization package; every UI string is a hardcoded English literal) and no business case for day-one localization has been identified. Deliberate scope decision — revisit only if a specific market opportunity justifies the infrastructure work.

**Actual Tech Stack:**

| Component | Actual |
|---|---|
| Game Engine | Unity 6 (6000.5.0f1), Universal Render Pipeline, 2D Renderer — not the original design's Unity 2022 LTS |
| Input | Unity Input System package exclusively |
| Programming | C#, with Claude Code as the primary engineering collaborator |
| Art Assets | Kling AI (sprites), hand cleanup as needed |
| UI Assembly | Built programmatically via a suite of custom Unity Editor tools, not hand-composed in an external design tool |
| Ad Mediation | Unity Ads Mediation (LevelPlay), mediating AdMob + Unity Ads |
| In-App Purchases | Unity IAP (com.unity.purchasing 5.4.2), the newer async UnityIAPServices/StoreController API |
| Analytics | Unity Gaming Services Analytics (com.unity.services.analytics 6.3.0) — wired 2026-09-18, all 5 custom events registered in the dashboard 2026-09-19, not yet verified end-to-end on a real device |
| Version Control | Git / GitHub |
| Web demo | Unity Web build of the same project on a separate branch (`web-demo`), Corn Field only; YouTube Playables SDK via Google's Unity wrapper |

**Web demo (2026-10-08).** A free browser version limited to Corn Field (levels 1–25) exists as a marketing piece, not a product: no ads, purchases, analytics or cosmetics. It is live at www.farmfurygames.com/play/ (website build). A YouTube Playables build of the same demo is built and within YouTube's size limits (~17 MB served) but YouTube access is still pending (interest form submitted 2026-10-08). Locked worlds and the end of level 25 open a "full game" panel (Google Play badge on the website, text only on YouTube, which forbids links). Any aspect ratio is supported by letterboxing the landscape game.

---

## 13. Current Development & Launch-Readiness Status

**Complete:**
- Core gameplay: movement, maze rendering, all 6 robot AI types (5 in active use), abilities, combos, chain scoring, respawn/revive system, level timer
- 175 levels across all 7 worlds (4 free + 3 purchase-gated), generated and verified for connectivity and solvability
- All UI screens listed in Section 7, wired end to end
- Ad mediation (LevelPlay, mediating AdMob + Unity Ads) integrated in code
- A real iOS device build (TestFlight) has been produced and is actively playtested
- All 22 IAP products registered in App Store Connect; purchases tested and confirmed working end-to-end on the iOS TestFlight build
- iOS 1.0 approved and live on the App Store 2026-11-03 (Apple ID 6804415300), with all 22 in-app purchases
- Android live on Google Play since 2026-09-28
- Browser demo (Corn Field, levels 1–25) live at www.farmfurygames.com/play/ (2026-10-08)

**In Progress:**
- Ad network live/approval status on iOS — LevelPlay init consistently fails (`Error 2080`) even after every individually-checkable network/instance-level dashboard setting (ironSource, AdMob, Unity Ads) was confirmed correctly configured. Both the iOS and Android apps show "Store Availability: Not live yet" (requires a real public App Store listing, which doesn't exist yet — only a TestFlight build), currently the strongest remaining lead but not confirmed as the actual mechanism. Escalated to LevelPlay/ironSource support as the next step. Update 2026-09-20: the iOS app key and ad unit IDs in the build did not match the dashboard (the same mistake that broke Android ad init) and were corrected in code, so the "Not live yet" lead above is unconfirmed until iOS is rebuilt and retested.
- Android: a local build installs, launches and plays on a real device (a missing launcher activity in the custom manifest was fixed 2026-09-20); LevelPlay init succeeds but ad loads return `509 No fill`; Android has had no purchase test yet
- Google Play Console: app entry created, but the 22 IAP products, signing keystore, an internal-testing build, and license testers still need to be set up
- Android-side ad network setup — init works; ad fill (`509 No fill`) not yet resolved
- Analytics: Unity Gaming Services Analytics is now wired in code (level/purchase/ad events), and all 5 custom events were registered in the Unity Analytics Event Manager dashboard on 2026-09-19, but nothing has been verified flowing end-to-end on a device yet.

**Not Started:**
- The Post-Launch Roadmap items in Section 14

**Known Content Gaps:**
- Vulnerable robot sprite, Loading screen art, and some minor UI chrome remain placeholders
- Character voice barks are not built

---

## 14. Post-Launch Roadmap

Deliberately out of launch scope — not cut from the game's future, and not a promise of a near-term update.

- Boss Levels — a multi-stage Harvest Robot Commander encounter, originally planned every 25 levels
- Season Pass — a monthly subscription with exclusive cosmetics and a coin-earning bonus
- Achievement System — 50+ achievements across progression, skill, discovery, and mastery categories
- Character voice barks — a distinct sound per character on ability use
- "Special" and "Golden" rare crop tiers — additional 200/500-point collectibles beyond the current kernel/vegetable pair
- Bonus Rounds — short, no-robot, high-value timed levels, originally planned every 10 levels
- A true procedural/endless difficulty-scaling mode — the purchasable-world model now serves the "more content" goal the original Endless mode was aimed at, but a genuinely unbounded, procedurally generated mode was never built
- Cross-promotion with the wider Farm Fury franchise — the original design scoped this to the original Farm Fury (physics-destruction) game, which is currently shelved. Farm Fury: Rush is a separate, actively developed project and a more realistic near-term cross-promotion partner.

---

## 15. Marketing Plan, Strategy & Execution

Grounded in the corrected mechanics and monetisation model above. Anywhere real market research, competitive data, or measured cost figures would normally inform a number, that gap is flagged explicitly rather than filled with an invented figure.

**Positioning.** A Pac-Man-structured maze game differentiated by three things: the Farm Fury cast and IP (8 characters with distinct active abilities), the character-swap combo system, and a "keep the run alive" monetisation moment (the revive prompt) rather than a hard game-over screen. The original design flagged "feeling too similar to Pac-Man" as an IP risk and recommended a legal review before global launch — the developer has since reassessed this directly and determined the game does not infringe (distinct character cast/abilities/farm setting/combo system, not a reskin of Pac-Man's specific characters or maze designs) and no formal legal review is being pursued. This is a business decision, not a legal opinion this document can substantiate on its own.

**Target Audience.** The 8–45 casual-gamer range is an unvalidated assumption — no analytics pipeline exists yet to confirm who actually plays. Not hypothetical, though: because every ad request is treated as child-directed (COPPA) at the SDK level, under-13 players are already a real, structural part of the ad-monetisation setup — this constrains available ad demand and should inform audience planning now.

**Soft-Launch Approach:**
1. iOS has a real TestFlight build with confirmed-working purchases; ad network live status on iOS and the whole Android IAP/ad-network registration still need to close out before either platform is soft-launch ready.
2. Before any UA spend, run a small, unlisted or limited-market build specifically to test IAP and ad flows end to end on both platforms (iOS purchase flow is already confirmed; ad flow and all of Android remain open).
3. Only after that: a limited-market soft launch. The Canada/Australia/Nordics shortlist is a reasonable starting point, but should be checked against real cost-per-install data for this specific COPPA-constrained ad setup.

**ASO.** Title/subtitle copy should lead with the actual differentiators (farm-animal cast, ability-driven maze-chase) rather than generic "arcade" or "maze" terms. Keyword selection and competitor analysis need real ASO tooling — none estimated here.

**Launch Channels & UA.** The built monetisation backbone is rewarded-ad-mediation revenue, pairing naturally with a rewarded-video-first UA strategy. Cross-promotion becomes a $0 channel once a sibling title such as Farm Fury: Rush has a real install base. An analytics SDK (Unity Gaming Services Analytics) is now wired in code, but nothing has been verified flowing yet and there's still no dedicated attribution/MMP SDK (Adjust, AppsFlyer, etc.). An MMP was considered on 2026-09-24 and deferred: in a child-directed app it must run with advertising IDs disabled, which leaves mostly the Play install referrer and SKAdNetwork, and it would need a new Families review, Data safety and privacy-policy changes. Install source per content channel is instead measured with store-native campaign links (below), which need no SDK. This gives install counts per channel, not per-user revenue/ROAS. Funnel conversion still depends on Analytics being verified.

**Channel tracking links (2026-09-24, not yet used or verified).** One link per content channel, so installs can be compared by channel. Source names the platform, campaign names the content line.

| Channel | utm_source | utm_medium | utm_campaign / App Store `ct` |
|---|---|---|---|
| TikTok, auto-posted via Eklipse | `tiktok` | `social` | `eklipse` |
| YouTube Shorts, distributed via Blotato | `youtube` | `social` | `blotato_shorts` |
| Higgsfield character-reveal clips | the platform posted to (e.g. `tiktok`) | `social` | `higgsfield_reveal` |
| farmfurygames.com store buttons | `website` | `referral` | `site` |
| TikTok profile bio link | `tiktok` | `social` | `bio` |
| YouTube channel links | `youtube` | `social` | `channel` |
| Organic / no link | — | — | baseline: installs with no campaign |

Google Play: `https://play.google.com/store/apps/details?id=com.farmfury.arcade&referrer=utm_source%3Dtiktok%26utm_medium%3Dsocial%26utm_campaign%3Deklipse` (the `referrer` value is URL-encoded). Results appear in Play Console's acquisition reports under tracked channels (UTM). Only installs from people who tapped the link are counted.
App Store: generate each link with App Store Connect > App Analytics > Campaign Generator (it adds the provider token `pt` and campaign `ct`, max 40 characters); results appear under App Analytics > Sources > Campaigns. Apple only counts users who share app analytics with developers, so these are partial counts. The app's numeric App Store ID isn't recorded in this document yet.
Limits: a view of a video that doesn't lead to a tap on the link isn't attributed to anything; neither store connects an install to later ad or purchase revenue.

**Short-form video (TikTok / YouTube Shorts) — built 2026-09-24, not active.** A local pipeline (`Tools/content-pipeline`) records Development Build gameplay from an Android phone over USB, uses in-game highlight log markers (level cleared, near miss, power crop, special moves, unlocks) to pick moments, and renders vertical 9:16 shorts: a 1.5 s poster opener, a headline, the maze, and "Free on Google Play". Kinds made per session: a highlight mix, single-moment shorts, unlock shorts, one short per animal special move, a power-crop short and a whole-game mix. Messaging leads with dodging robots and collecting every crop; robots are never "killed" or "eaten" (a word check blocks this). A channel kit (profile picture, YouTube banner, bios, tracked store links) is ready. Update 2026-09-30: with the Android app live, TikTok **@farmfurygames** was created as a Business account; YouTube is not confirmed yet. A planning step writes captions and a posting plan for 2-3 posts a day, and posts are scheduled by hand in TikTok Studio. Automatic uploading is not built: both platforms keep API uploads private until they audit the uploading app. YouTube's "made for kids" setting is an open decision for the studio.

**Animated storyline series — planned 2026-10-15, in production.** "The Night the Robots Came": a short animated series made in Kling AI (about 70 clips across 10 episodes plus an end card), narrated by Cluck and Bessie, telling how the robots arrived and how each animal got its power. Each episode works as a standalone short, and together they make a 4–5 minute launch film. The story, character bible and clip prompts are in `Tools/storyline/FarmFury_Storyline_Kling.md`; every spoken line, grouped by character with a voice brief, is in `Tools/storyline/FarmFury_Voice_Script.md`. Voices are planned as one fixed AI voice per character (ElevenLabs), with lines acted by the studio and converted with speech-to-speech; licensing not yet checked. As of 2026-10-16 every animal line is recorded (one take per line, checked by transcription), and the robot lines are being made as plain ElevenLabs voices with robot effects added afterwards. One clip generated so far; a short Ep 0–1 animatic (voices over game stills) and three narrated versions of the October character clips exist; nothing posted. Same wording rules as the shorts (robots are bonked or sent packing, never killed or eaten). **Update 2026-10-19:** Episodes 1–4 are finished (vertical, 42–57 s each, captions, a "Farm Fury!" chorus end card with App Store and Google Play badges): 1 The Night the Robots Came, 2 Chaos on the Farm, 3 The Debrief (a talk-show recap), 4 The Barn Meeting (all eight animals; leads into the powers episode). The order changed: The Barn Meeting replaced The Barn Bell as Ep 4, and Meet the Metal moved later. Each episode opens with a text hook and ends on real gameplay before the end card. Launch plan: post Eps 1–4 on TikTok and YouTube Shorts, one every two days, starting the day the iOS app is approved (the end card shows the App Store badge), labelled "EP n" and grouped in a playlist on each platform; TikTok posts carry the brand and AI-generated disclosures. Nothing posted yet. Next planned: one short video per animal receiving its power (Gerald's and Billy's reveal lines need re-recording for Feather Burst and Mud Sling), then The Golden Glow cut from them.

**Storyline status (2026-12-05).** Chapter 1 episodes 1–9 and Chapter 2 episodes 10–11 are made and being posted; the story, characters and canon rules are now kept in Sections 0, 3, 4 and 19 of this document. Chapter 3 is outlined in the saga document.

**Browser demo as a funnel (2026-10-08).** The Corn Field web demo (Section 12) is a free try-before-you-install channel: on farmfurygames.com the home page's Play buttons open it, and its "full game" panel links to Google Play (`utm_medium=web_demo`). A YouTube Playables version is pending YouTube approval; there it cannot link out, so it only names the store in text. Neither has measured results yet.

**App Store assets (2026-10-08).** Product page Header and Search Results images were made for App Store Connect's new creative-assets slots (key art header; gameplay screenshot with "Dodge the robots. Save the crops!"). The official App Store badge, a QR code and a scan card for `apps.apple.com/app/id6804415300` are ready but deliberately unpublished until the app is released.

**YouTube Shorts.** The posting sheets now carry a YouTube title and description for every short alongside the TikTok caption, plus a backlog sheet to back-fill a YouTube channel with the shorts already made. Whether the YouTube channel has been created is unconfirmed.

**Launch Timeline (dependency-ordered, not date-anchored):**
1. Get the ad network live and approved on iOS (currently blocked on `Error 2080`); finish Android IAP/ad platform registration and produce/purchase-test a real Android device build
2. Verify analytics on a device; start using the per-channel store links (no MMP SDK — see Launch Channels & UA)
3. Internal or closed test pass on both platforms
4. Small-market soft launch, instrumented
5. Global launch decision, informed by real data

---

## 16. Key Performance Indicators

Aspirational planning targets carried over from the original design pass, not validated against any real player data — no analytics pipeline exists yet to measure any of them.

| Metric | Target | Stretch |
|---|---|---|
| Day 1 Retention | 40% | 50% |
| Day 7 Retention | 20% | 30% |
| Day 30 Retention | 10% | 15% |
| Average Session Length | 6 min | 10 min |
| Sessions per Day | 3 | 5 |
| Average Level Reached | 15 | 30 |
| ARPDAU | $0.20 | $0.40 |
| Rating (App Store) | 4.3+ | 4.5+ |

---

## 17. Risks and Mitigation

| Risk | Mitigation |
|---|---|
| Feeling too similar to Pac-Man (IP concern) | Farm Fury visual identity, unique character abilities, and the combo system distinguish the game meaningfully. The developer has reassessed this directly and determined the game does not infringe — no formal legal/trademark review is being pursued. Not a legal opinion this document can substantiate; a real review remains available if circumstances change (e.g. a cease-and-desist, a platform IP complaint). |
| No analytics or attribution verified working yet | Unity Gaming Services Analytics is now wired in code (2026-09-18), and its 5 events are registered in the dashboard (2026-09-19), but nothing has been confirmed flowing on a real device. No attribution/MMP SDK is integrated (deliberately deferred 2026-09-24 for a child-directed app); install source per channel is to be measured with store campaign links instead (Section 15), which give install counts only, not per-user revenue. Treat analytics as launch-blocking until verified — every KPI in Section 16 and every UA decision in Section 15 depends on this. |
| Android platform readiness | IAP and ad-network registration for Android are both still in progress; iOS purchases are confirmed working on a real device, but Android has had no purchase test yet. Ad network live status is also not yet confirmed on either platform. |
| Character balance issues | The original design's mitigation referenced live tuning via a Supabase config — no backend exists, so tuning currently requires a client update. Extensive playtesting before each release is the realistic mitigation. |
| Cosmetic art/rendering uncertainty | Under active reconsideration — hat/skin rendering and per-character positioning have proven fiddly to tune without live visual verification during development. |
| Ad revenue below projection | Multiple revenue streams reduce reliance on any single one; COPPA/child-directed treatment is a known constraint on ad fill and eCPM that should be factored into any revenue projection once real data exists. |
| Market saturation in the arcade genre | Farm Fury brand and character-driven mechanics differentiate from generic clones; cross-promotion depends on a sibling title having real installs. |
| Client-side-only economy is forgeable | Coin balance and non-consumable ownership flags live entirely in local PlayerPrefs with no server-side validation — not a submission blocker, but a real, knowingly accepted business-integrity risk. Not planned to be closed pre-launch; revisit with server-validated receipts if scale ever justifies the backend work. |

---

## 18. Appendix

**Glossary:**

| Term | Meaning |
|---|---|
| Crop pellet | The equivalent of Pac-Man's dots — farm-themed collectibles (corn kernel / vegetable tier) |
| Power crop / power pellet | The equivalent of Pac-Man's power pellet — grants temporary robot-defeating power |
| Robot Factory | The equivalent of Pac-Man's ghost house — a single-cell robot spawn point |
| Warp tunnel | The equivalent of Pac-Man's warp tunnel — teleports the player across the maze |
| Combo chain | A sequence of character swaps within one maze that triggers a combo effect |

**Document Version History:**
- v1.0 (2026-07-26) — Initial GDD, maze-arcade concept.
- v2.0 — Full rewrite against the actual shipped build. Corrected respawn/revive, movement model, ability reworks, maze dimensions, pellet cap, coin formula, cosmetics model, coin pack tiers, Level Select UI, HUD layout, Level Complete screen, actual tech stack, Daily Challenge behaviour, per-world difficulty curve. Added the 3 purchase-gated worlds, full monetisation stack, Post-Launch Roadmap, Marketing Plan. Noted original Farm Fury as shelved.
- v2.1 (2026-08-29) — Documentation-sync pass following the iOS Submission Audit (2026-08-28), closing 7 stale-documentation findings.
- v2.2 (2026-08-29) — Second documentation-sync pass, closing 3 more audit findings.
- v2.3 (2026-08-29) — Noted Stage 3 of the audit's fix sequence (Xcode/iOS-SDK toolchain gate) in Section 13.
- v2.4 (2026-09-18) — Full codebase alignment audit (9 sections checked against source directly, not against prior doc text). Corrected: Horace's ability (renamed "Rear Kick" → "Horseshoe Throw," a thrown projectile, not a knockback — and the Crossfire combo effect that goes with it); the power pellet table's implied Sunflower frequency (auto-promoted to Golden Wheat every time — Sunflower can never actually roll); Wheat Field's level range (76–99 → 76–100, a real off-by-one that silently dropped a real, playable level from the doc); World Purchase's entry point (Settings → Shop hub); the Gameplay HUD's bottom-right button stack (added the undocumented Locker button); Main Menu's button count (2 → 3, added Exit); the Cosmetics entry screen (2 categories → 3, added Machines); the SFX table (6 events → 15, added robot-defeated/combo/7-of-8-characters' ability cues); the full cosmetics roster and pricing (2 categories/7 items/$3.99-flat → 3 categories/14 items/$1.99 hats+trails, $3.99 machines); the IAP product count and table (15 → 22 products, corrected pricing); ad mediation network (AdMob-only → AdMob + Unity Ads) and its live-approval status (confirmed **not live yet** on iOS, `Error 2080`); the parental-gate status (now built and wired, no longer an open gap); device-build and purchase-testing status (a real iOS TestFlight build exists and purchases are confirmed working end to end; Android remains in progress). Where store/dashboard status couldn't be verified from code, it was asked directly rather than assumed.
  - 2026-09-18 addendum: the Pac-Man IP-risk mitigation in Sections 15 and 17 was updated — the developer reassessed the risk directly and determined the game does not infringe; no formal legal/trademark review is being pursued. Noted as a business decision, not a legal opinion this document substantiates.
  - 2026-09-18 addendum: analytics instrumentation (Unity Gaming Services Analytics) was added in code — Sections 12, 13, 15, and 17 updated to move this from "Not Started"/"doesn't exist" to "wired in code, not yet verified flowing." Also updated the live Error 2080 ad-network investigation status in Section 13 (Store Availability "Not live yet" on both apps is the current leading suspect, escalated to LevelPlay support).
  - 2026-09-19 addendum: all 5 analytics custom events (level_start, level_complete, level_failed, purchase, ad_shown) and their parameters were registered in the Unity Analytics Event Manager dashboard; end-to-end verification on a real device is still pending (Android test first).
  - 2026-09-20 addendum: Android device testing. Android build now installs, launches and plays on a real device (custom manifest was missing its launcher activity). LevelPlay init works on Android after correcting the app key and supplying real Ad Unit IDs instead of ad unit names; ads still return `509 No fill`. iOS ad config corrected in code, not yet rebuilt or retested. Android-only D-pad/Pause position nudge added (iOS HUD layout unchanged). Sections 13 and 15 status lines updated.
  - 2026-09-20 addendum (website/legal): the studio website went live at www.farmfurygames.com (domains.co.za hosting). The Privacy Policy and Terms of Use are now hosted there (/privacy/, /terms/) and the app links to them instead of to private draft pages; the Privacy Policy was corrected to describe Unity Analytics (it had said no analytics was active) and the current ad networks; Terms governing law set to the Republic of South Africa. Both remain drafts pending legal review; contact mailboxes named in them still need creating.
  - 2026-09-24 addendum: Level Complete's Play button is now disabled until the star/score reveal and any New Character / New World unlock screen have finished. Tapping Play early (reported on Android) skipped both unlock screens permanently, since the unlocks are saved before they are shown.
  - 2026-09-24 addendum (attribution): decided not to integrate an MMP SDK (AppsFlyer was proposed) for now. In a child-directed app it would run with advertising IDs disabled, adding little over the Play install referrer and SKAdNetwork, and would need a new Families review plus Data safety and privacy-policy changes. Added a per-channel store campaign link scheme to Section 15 instead (Play UTM links, App Store campaign tokens). Links not yet used; no data verified. Analytics debug logging added for Development Builds; analytics itself still not verified on a device.
  - 2026-09-24 addendum (shorts): built a local pipeline (Tools/content-pipeline) that records Development Build gameplay from an Android phone, finds highlights from in-game log markers and renders vertical 9:16 shorts (poster opener, headline, "Free on Google Play"). Messaging leads with dodging robots and collecting crops; no kill/eat wording. Added bio/channel rows to the Section 15 link table and a TikTok/YouTube channel kit. No accounts created or videos posted yet; API uploads to both platforms stay private until each platform audits the app.
  - 2026-09-24 addendum (social): TikTok/YouTube accounts to be created with the channel kit; posting deferred until the apps are live. Section 15 gained a Short-form video paragraph describing the pipeline and this status.
  - 2026-09-30 addendum (social): TikTok @farmfurygames created as a Business account. Added a caption and posting-plan step (templated captions, 2-3 posts a day); posts are scheduled by hand in TikTok Studio, no API uploading. First posts planned 1-5 Oct 2026; not yet confirmed as scheduled or posted.
  - 2026-10-08 addendum: Machine skins now swap the HUD ability icon to the machine's badge (Clucky's Tractor / Bessie's Milk Tanker / Horace's Hay Baler) while equipped, updating immediately when equipped from the Locker; the earlier Machine Cosmetics work had only reskinned the ability hazards. Also fixed on iOS: the ability button showed a white box because the committed scene referenced placeholder sprites that existed only in uncommitted local UI prefabs (Android builds locally and was unaffected).
  - 2026-10-08 addendum: iOS 1.0 build 7 submitted to App Review (Apple ID 6804415300); App Store creative assets (Header, Search Results), badge and QR prepared, QR unpublished until release. Browser demo of Corn Field built on a separate branch and live at farmfurygames.com/play/; YouTube Playables build ready within YouTube's size limits but access pending. Sections 12, 13 and 15 updated. Shorts posting sheets gained YouTube titles/descriptions. Found: the HUD's Bangers font was never applied (plain default font in use) - not yet fixed.
  - 2026-10-15 addendum: two ability additions (Section 4 table). Ducky fires a Water Spout projectile when no unused water pair is adjacent (the water skip itself is unchanged and still takes priority next to water); Gerald fires a Feather Burst projectile when he puffs up (the puff itself is unchanged). Both travel 3 tiles and defeat the first robot hit, same as Horace's horseshoe. Not yet tested in Play mode or on a device.
  - 2026-10-15 addendum: Ducky is male ("he"), matching the storyline series; in-game Character Story text corrected from "she".
  - 2026-10-15 addendum (marketing): Section 15 gained an "Animated storyline series" paragraph (Kling AI series narrated by Cluck and Bessie; storyline and per-character voice script in Tools/storyline). One clip generated, nothing posted.
  - 2026-10-16 addendum (marketing): Section 15's storyline paragraph updated: all animal voice lines recorded, robot voices in progress, Ep 0–1 animatic and three narrated character clips made. Still nothing posted.
  - 2026-10-19 addendum: Gerald's Puff Up removed; his ability is now Feather Burst only (3-tile feather projectile, first robot hit is defeated). He no longer grows, slows down or gets blocked by warp tunnels. Iron Stampede (Bessie → Gerald) changed from "destroys adjacent walls while puffed" to "next Feather Burst fires in all four directions". Not yet tested in Play mode or on a device.
  - 2026-10-19 addendum: Billy's Headbutt Through (3-tile charge) replaced with Mud Sling, ported from Farm Fury: Stampede: a mud glob thrown 3 tiles that defeats the first robot hit, and on a miss leaves a 3-second mud pile that defeats the next robot to walk into it. Billy holds a slinging pose on left/right throws. Replaced because the charge wasn't working in play. Character Story text updated. Mud prefabs built and wired in the Editor the same day; not yet tested in Play mode or on a device.
  - 2026-10-19 addendum (release): the ability changes above (Ducky, Gerald, Billy) merged to main for an update on both stores: iOS 1.0 build 8 (replacing build 7 in review) and Android version code 4, version name still 1.0. Not yet built, played on a device, or submitted at the time of writing.
  - 2026-10-19 addendum (marketing): storyline Episodes 1–4 finished; Section 15's storyline paragraph updated with the new episode order (The Barn Meeting as Ep 4), the TikTok/YouTube Shorts launch plan (one episode every two days from iOS approval) and the next step (one video per animal power). Storyline and voice script updated for Gerald's Feather Burst and Billy's Mud Sling. Nothing posted.
  - v2.5 (2026-12-05) — Rewritten to be read with the Stampede and Cannonfire GDDs for the animated series. Added Section 0 (the three games as saga chapters, power evolution table), a story bible in Section 3 (premise, series story, world rules, places, Chapter 1 episodes, how mechanics read in the story), full animal and robot profiles in Section 4 (look, personality, voice, catchphrase, relationships, story-only villains), a start-to-finish maze walkthrough in Section 5, per-world look/crop/power-crop detail in Section 6, and Section 19 (canon rules and open contradictions between the three GDDs). Corrected stale lines: all 7 worlds have their own music and art (purchased worlds no longer reuse Corn Field's), iOS is live (2026-11-03), Play Console products exist, the Drone is silver, robots share one base speed. Monetisation and marketing sections otherwise unchanged in this pass.
  - 2026-12-05 addendum (canon decisions): the farm is named Sunflower Hollow ("Old MacDonald's farm" dropped); the team is only ever "the Farm Fury" ("Farm Squad" dropped); the animals are free-roaming, never caged; personalities set from the made episodes: Cluck young, brave and full of life, Horace noble, Billy an old grump (not furious), Ducky a cool dude (he). Arcade and Stampede in-game Story tab texts, the Cannonfire and Stampede GDDs, the storyline bible and the voice script updated to match.
  - 2026-12-05 addendum (correction): Gerald, not Billy, is the old grump; Billy is a young, energetic billy goat and keeps his saved voice. Section 4.2, Section 19, the Cannonfire GDD, the storyline bible, the voice script and the S1E1 script corrected.

---

## 19. Story & Animation Canon Notes

Rules for anyone writing or animating Farm Fury from this document.

**Wording (kids and families).** Robots are bonked, zapped, busted, powered down, sent packing or sent back to the factory. Never: kill, eat, die, dead, death, destroy, shoot, shot, gun, blood. Ducky's Skip Shot is called "Water Skip" in marketing. The shorts pipeline enforces this list (`Tools/content-pipeline/make_shorts.py`, `AVOID_WORDS`).

**Look.** 3D cartoon, family animated-film style, rich saturated colours, expressive faces. Chapter 1 is a warm moonlit farm at night with soft golden rim light; never horror, never realistic, no humans. The game itself is 2D sprites seen from above; the series shows the same characters in 3D at ground level.

**Approved series references.** Character and world stills already approved in the made episodes (`FarmFury_Artwork/Video/Ep01_Clips` to `Ep11_Clips`) are better references than the raw game sprites, which can drift (Billy reads as a cow; robot sprites come out as pixel art unless a 3D still is used as the style reference).

**Where the documents disagreed, and what was decided:**

| Topic | This document / the series | Elsewhere | Suggested canon |
|---|---|---|---|
| Order of events | Arcade → Stampede → Cannonfire (saga document, Nov 2026) | Stampede GDD §3 places the original Farm Fury's occupation first and Farm Fury: Rush alongside | The saga order; the Stampede note predates the Cannonfire rename |
| The farm's name | **Sunflower Hollow** (decided 2026-12-05) | Arcade's in-game Story tab said "Old MacDonald's farm" | Sunflower Hollow; never "Old MacDonald". Arcade Story tab text changed (next build) |
| Team name | **the Farm Fury** (decided) | Arcade and Stampede Story tabs said "the Farm Squad" | The Farm Fury only; both Story tabs changed (next builds) |
| Number of fields | Seven (4 + 3 beyond the hills) | Arcade Story tab said "Four fields" | Seven (Story tab changed) |
| Where the animals are | **Free-roaming farm animals** (decided); the barn is their HQ | Cannonfire GDD §1 said the robots "caged every animal, turned the barn into a robot factory" | Free-roaming; Cannonfire GDD corrected |
| Ducky's pronoun | **He** (decided) | Stampede GDD said "her Skip Dash" | He; Stampede GDD corrected |
| Personalities | **Decided 2026-12-05:** Cluck young, brave, full of life; Horace noble; Gerald old and grumpy; Billy young and energetic; Ducky a cool dude | Cannonfire GDD had Cluck "anxious", Billy "furious", Ducky "smug"; the voice script had Horace as a show-off | Section 4.2 in all three games; Cannonfire GDD, storyline bible and voice script corrected |
| Drone colour | Silver (the art) | This document's older robot table said purple (a data placeholder colour) | Silver |
| Why the 120-second timer and coins exist | No story reason | — | Open |
