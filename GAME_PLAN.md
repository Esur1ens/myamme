# Pore Patrol: Roblox Game Plan

*Working title. Other options: **Pop Clinic**, **Squeeze Street Skin Spa**, **Glow Up Clinic**.*

A satisfying, ASMR-style skin-care game for Roblox. Players run a cartoon skin clinic and work through patients' faces with a set of tools: disinfect, lance, squeeze, extract, vacuum, strip, then aftercare. They earn coins, upgrade tools and grow the clinic. Friends can sit in the chair and be the patient.

---

## 1. What the reference videos show

I reviewed all 8 clips. Five show one existing mobile/web blackhead game (various TikTokers playing it). Two show Roblox-style pimple games (a blocky-head prototype and a realistic bald-head version), and one is a Christmas-themed reaction video.

| Observation | Seen in | What we take from it |
|---|---|---|
| A **big close-up face fills the screen**. The camera is locked onto one zone (nose, chin, forehead), with "Turn face" and "Lock camera" buttons | Every clip | The core view is a zoomed treatment camera, not the normal Roblox third-person camera. |
| **Thousands of dense blackheads** on the nose and chin, plus scattered whiteheads and pustules with red, inflamed halos | Blackhead clips | Variety and density are what make it satisfying. The skin should read as visibly "dirty", then visibly "clean". |
| **A toolbar of distinct tools**: Iodine, Lancet, Extractor (loop), Tweezers, Fingers, Spatula, Suction, Nose strip, Tissue, Patch, Lotion, Sheet mask | Roblox prototype, realistic-head game, blackhead game | Each tool needs its own gesture and feel. That is the depth of the game. |
| **Contextual prompts**: "Select a pimple" → "Rub back and forth" → "Pierce the tip" → "Hold to squeeze" → "Keep going, empty it!" → "Apply a patch" → "Patched!" | Roblox prototype, realistic-head game | A step-by-step treatment flow with clear prompts. Great for onboarding younger players. |
| **A PAIN meter** at the top. The patient winces, opens an eye and grimaces as pain rises. "Missed! Aim at the centre" | Roblox prototype, realistic-head game | Skill and risk: going too fast or missing hurts the patient and lowers the rating. |
| **SCORE and a LEFT counter** (blemishes remaining) | Roblox prototype, blackhead game | Clear progress and a goal for each session. |
| **Long noodle-like strands of gunk** slide out of pores; the extractor fills up | All blackhead clips | **This is the money shot.** Extrusion has to look and feel amazing. |
| **A suction vacuum** with power settings (Turbo / High / Regular / Low) and a clear canister that fills up and must be **emptied** | Blackhead clip, Thai-language clip | An upgradeable tool with a resource loop: the canister fills, then you empty it into a jar. |
| **A nose strip**: apply it, wait, peel it off, and gunk is stuck to the strip | Blackhead clips | A "big reveal" moment. |
| **A spatula or scraper** that pushes out a smear of sebum, which is then wiped on a tissue | Blackhead clip | A sweeping tool for dense areas. |
| **Aftercare**: cotton wipe, lotion that makes skin shiny, a full-face sheet mask with a "Peel off" button, star or snowflake hydrocolloid patches | Several clips | Finishing steps give a "glow-up" payoff and a cosmetic choice (patch designs). |
| **Seasonal skins**: red and green Christmas gunk, a Santa beard, a festive background | Christmas reaction clip, Roblox prototype | Limited-time events are an easy way to bring players back. |
| **Reaction-video format** with streamers reacting live | 6 of 8 clips | Built to be clipped and shared: big satisfying moments and a share or replay button. |

> **Originality note:** The blackhead game in the clips is someone else's product. We copy the **genre and mechanics** (which are common to the whole genre), not its name, art, UI layout or assets. Our look should be **stylised and Roblox-native**: chunky, colourful and a bit cartoonish, not photoreal. That also helps with Roblox content rules (see §9).

---

## 2. Core concept

**Fantasy:** *"I'm the best pore doctor in town."*

**Session loop (3 to 6 minutes):**
```
Patient arrives → Inspect face (rotate between zones) → PREP → EXTRACT → AFTERCARE → Rating ★ → Coins + Tips + Gunk
```

**Meta loop:**
```
Coins → Upgrade tools / buy new tools → Harder & weirder patients → Bigger clinic → Leaderboards & collections
```

**Social hook:** A friend can **sit in the chair as the patient**. They see their own face, a pain meter and emote buttons (wince, scream, thumbs-up) while you treat them. This is the Roblox-native twist the reference games don't have.

---

## 3. Treatment flow and tools

### Phase A: Prep
| Tool | Gesture | Effect |
|---|---|---|
| **Steam Towel** | Tap to place on the face, wait 3 s | Opens pores: the next extractions cause less pain and strands come out longer |
| **Cleanser / Iodine swab** | **Rub back and forth** over the target (rubbing progress ring) | Disinfects. Skipping it on a pustule adds "infection risk" (score penalty) |

### Phase B: Extract
| Tool | Target | Gesture | Feel |
|---|---|---|---|
| **Lancet** | Pustules, whiteheads | Tap the **centre** of the head. Missing adds a pain spike and a "Missed! Aim at the centre" message | Precision |
| **Fingers (gloved)** | Pustules | **Hold to squeeze**. A pressure ring fills; squeezing too long causes pain. "Keep going, empty it!" | Tension, then release |
| **Loop Extractor** | Blackheads, whiteheads | Press on the pore and hold. A strand extrudes while held | The main "noodle" moment |
| **Tweezers** | Sebaceous plugs, ingrown hairs | Grab and **drag outward**. Long plugs stretch, then snap free | Tug of war |
| **Spatula Scraper** | Dense blackhead fields | **Swipe** across the area. Gunk piles on the blade; wipe it on a tissue | Bulk clearing |
| **Suction Vac** | Dense fields | Hold and drag. Power settings Low, Regular, High and Turbo (Turbo is an upgrade or game pass). The canister fills and must be **emptied** | Power-washing feeling |
| **Pore Strip** | Whole nose or chin | Place it, wait for it to dry, **drag to peel**. Faster peels pull more but hurt more | Big reveal |
| **Comedone Needle (late game)** | Cysts | Multi-step: lance, then squeeze, then extractor | Boss blemishes |

### Phase C: Aftercare
| Tool | Effect |
|---|---|
| **Cotton Pad** | Wipes residue and small red dots |
| **Healing Patch** | Placed on popped spots. **Collectible designs** (star, snowflake, heart, skull, seasonal ones) |
| **Lotion / Serum** | Skin gets a glossy "glow" shader and redness fades. Bonus to the rating |
| **Sheet Mask** | Full face. Tap "Peel off" for a final clean reveal |

### Blemish types
- **Blackhead**: small dark dot. Comes in dense clusters of 100 to 500 per zone. Cheap and satisfying in bulk.
- **Whitehead**: closed bump. Needs a lancet or extractor.
- **Pustule**: yellow head with a red halo. Prep, lance, squeeze, patch.
- **Sebaceous Filament**: grey dots on the nose. Strip or vac.
- **Ingrown Hair**: curled dark line. Tweezers.
- **Mega Plug** (rare): a very long strand. Collectible "trophy" plugs.
- **Cyst** (boss): needs several tools in order, has high pain, and gives a big reward.

---

## 4. Scoring and rating

```
Rating (1–5★) = Cleanliness %  (blemishes cleared, residue wiped)
              − Pain penalty   (time spent in the red zone, missed lances)
              + Technique bonus (prepped before extracting, aftercare done, combo streaks)
              + Speed bonus    (optional, by patient type)
```
- **PAIN meter** (0 to 100). Each action adds pain and it slowly recovers over time. Above 80 the patient flinches (camera shake, the face twitches away). At 100 the **patient storms out** and you get 0★.
- **Combo:** clearing pores quickly one after another builds a multiplier and plays a "pop pop POP" pitch-rising sound.
- **Tips:** paid based on stars, plus bonus tips from happy VIP patients.
- **Gunk:** everything you extract fills a **Gunk Jar** at your station. Full jars can be sold or turned in for quests. Collecting it is a soft currency loop.

---

## 5. Progression and content

**Tool upgrades** (each tool has 5 tiers): faster extraction, less pain, longer strands, a bigger vac canister, a wider spatula. Cosmetic skins: gold, crystal, candy cane, neon.

**Patient roster** (unlocked by clinic level):
1. Regular Joe: a few pustules. Tutorial.
2. Teen Gamer: a forehead covered in whiteheads.
3. Nose Monster: a nose full of blackheads, covering most of it.
4. Grandpa: hairy brows, ingrown hairs.
5. Santa (seasonal): beard in the way, red and green festive gunk.
6. Alien: green skin, glowing goo.
7. Zombie: gross mode, purple slime.
8. Robot: "oil" pores, extracted with a wrench.
9. Giant (boss): a huge head across 3 zones, co-op friendly.

**Clinic (tycoon layer):** start in a small booth and expand to a spa. Buy chairs, decor, a waiting room and assistant NPCs that auto-clean simple patients for idle income. Upgrades are visible to other players in the server, which works as a social flex.

**Collections:** a Patch Album, a Trophy Plug Shelf (longest strands, displayed in your clinic) and a Patient Dex (all patient types treated).

---

## 6. Game modes

| Mode | Description |
|---|---|
| **Clinic (main)** | A career queue of patients that grow the clinic |
| **Zen / ASMR** | No timer and no pain. An endless dense face, chill music and squish sounds. Great for content creators |
| **Friend Chair** | A player is the patient. The patient player gets emotes and a "tap out" button. Both earn coins |
| **Pop Race** | 2 to 4 players, same face layout, side-by-side booths. Most cleared in 90 s wins |
| **Daily Face** | One seeded face for every player each day, with a global leaderboard |
| **Seasonal Events** | Christmas (red and green gunk), Halloween (slime), Valentine's (heart patches) |

---

## 7. Roblox technical design

### Stack
- **Rojo** + VS Code for code in git (this repo), with Roblox Studio for building.
- **Luau** with `--!strict`. **Wally** for packages.
- Packages: ProfileStore (saves), a networking library (e.g. ByteNet or plain RemoteEvents), Fusion or React-lua (UI), Trove (cleanup).

### Proposed repo layout
```
myamme/
├─ default.project.json        # Rojo
├─ wally.toml
├─ src/
│  ├─ shared/                  # ReplicatedStorage
│  │  ├─ Config/Tools.luau     # tool stats per tier
│  │  ├─ Config/Blemishes.luau # types, pain, reward
│  │  ├─ Config/Patients.luau
│  │  ├─ FaceGen.luau          # seeded blemish layout generator (deterministic)
│  │  └─ Scoring.luau
│  ├─ server/                  # ServerScriptService
│  │  ├─ SessionService.luau   # starts/ends treatments, validates clears
│  │  ├─ DataService.luau      # ProfileStore saves
│  │  ├─ EconomyService.luau
│  │  └─ ClinicService.luau    # tycoon plots
│  └─ client/                  # StarterPlayerScripts
│     ├─ TreatmentCamera.luau
│     ├─ ToolController.luau   # input → gestures per tool
│     ├─ Tools/ (Lancet, Squeeze, Extractor, Tweezers, Spatula, Vac, Strip, Patch…)
│     ├─ Effects/StrandFX.luau # gunk extrusion
│     ├─ Effects/SkinPaint.luau# EditableImage redness/clean/gloss
│     └─ UI/ (HUD, Toolbar, Prompts, Results)
└─ assets/                     # source art (Blender files, textures)
```

### Key systems
1. **Face rig:** one high-res stylised head **MeshPart** per patient type. Each has a UV-mapped skin texture plus named zones (Forehead, Nose, LeftCheek, RightCheek, Chin), each with a camera CFrame.
2. **Treatment camera:** `Camera.CameraType = Scriptable`, tweening between zone CFrames. Pinch or scroll to zoom within limits. A "Turn face" button cycles through zones.
3. **Blemishes, in two layers:**
   - **Interactive blemishes** (about 50 to 300 per face): small MeshParts or an instanced pool placed by raycasting zone points onto the head mesh. A seeded `FaceGen` keeps the server and client identical.
   - **Dense pore "texture"** (thousands of blackheads): painted into an **EditableImage** skin overlay. The vac and spatula "erase" pixels in a radius, which also drives the Cleanliness % (count of cleared pixels per zone). This keeps the satisfying density without 5,000 parts.
4. **Strand FX:** a strand is a chain of short cylinder segments (or a Beam with a growing curve) spawned at the pore. It extends while held and curls with simple verlet physics, then drops into the tool or jar. It is pooled and client-only.
5. **Skin paint:** the same EditableImage handles redness halos (fade after aftercare), iodine tint, lotion gloss (or a SurfaceAppearance swap) and small cartoon "dots" after a lance.
6. **Input:** mobile first (most players are on phones). Tap, hold, drag and rub detection (direction reversals per second), using `UserInputService` and `ContextActionService`. Mouse and gamepad as fallbacks.
7. **Audio:** squish, pop and suction loop with pitch tied to power, plus a rising combo pitch. Upload original SFX, or use Roblox's licensed library.
8. **Server authority:** the server owns the session seed and blemish list. The client sends "cleared blemish IDs / zone clean %" events, and the server sanity-checks them (rate limits, plausible timing, the session must be active) before paying out. This blocks auto-farm exploits.
9. **Performance budget:** at most 300 active blemish parts, strand segments pooled (≤ 200 live) and one 1024² EditableImage per active zone. Test on low-end Android early.

---

## 8. Monetisation (fair, not pay-to-win)
- **Game passes:** Turbo Vac, VIP Gold Tool Set (cosmetic plus a small speed boost), 2× Coins, Extra Chair (treat 2 patients at once in the tycoon).
- **Developer products:** coin packs, instant jar sell, "Boss Patient" summon.
- **Cosmetics:** tool skins, patch designs, clinic themes, gunk colours (rainbow, glitter, glow).
- **Premium Payouts:** keep the Zen mode sticky. Playtime earns Robux.
- **Private servers** for friend chairs.

---

## 9. Content and safety (important on Roblox)
- Complete the **Maturity & Compliance questionnaire**. Pimple popping involves **blood and gore-adjacent content**, so keep it **stylised**: small cartoon red dots, no realistic wounds and no dripping blood. This aims for the "Mild" label. *Verify against Roblox's current Content Maturity guidelines before launch; the rules change.*
- Add a **"Squeamish Mode"** setting: no red dots, and gunk recoloured to sparkles or slime.
- **No real-medical claims.** Add a light disclaimer: "This is a game, so don't pop at home; see a dermatologist." Optional fun "skin tips" cards should stay generic (cleanse, moisturise, sunscreen).
- **Friend Chair:** the patient can leave at any time. Emotes are pre-set only, with no free-text on the face. Use the standard Roblox chat filters.
- No avatars of real people. All patients are original characters.

---

## 10. Art direction
- **Stylised and readable:** soft, chunky shapes, saturated colours and exaggerated pores. Somewhere between the blocky prototype and the realistic games: Roblox-native, but with enough detail for the strands to look gross and satisfying.
- **Colour language:** red halo means inflamed (pain risk), yellow means ready to pop, black means blackhead, grey means filament. Clean skin gets a soft glow and sparkle.
- **UI:** the toolbar is a bottom row of rounded tool icons. Top bar has SCORE, PAIN and LEFT. A single contextual prompt pill sits above the toolbar (as in the Roblox prototype; the pattern works well).
- **Lobby:** a cosy clinic street with neon signs, and a festive variant in December.

---

## 11. Milestones

| # | Milestone | Scope | Done when |
|---|---|---|---|
| **M0** | Setup (≈2 days) | Rojo, Wally, folder layout, CI lint (selene + StyLua) | `rojo serve` syncs into Studio |
| **M1** | **Vertical slice: one face, three tools** (≈2 weeks) | Treatment camera, FaceGen, pustules + blackheads, **Iodine → Lancet → Squeeze → Patch**, Extractor with strand FX, PAIN / SCORE / LEFT HUD, results screen | A 3-minute session feels satisfying on a phone. **Playtest with 5+ kids or friends here before building more.** |
| **M2** | Full toolset (≈2 weeks) | Tweezers, Spatula + tissue, Suction Vac + canister, Pore Strip, Lotion, Sheet Mask, EditableImage dense pores, zone switching | Every tool from §3 works |
| **M3** | Progression and saves (≈1.5 weeks) | ProfileStore, coins, tool tiers, patient roster 1 to 5, Gunk Jar, server validation | Progress persists; can't be exploited by remote spam |
| **M4** | Social and clinic (≈2 weeks) | Lobby, clinic plots (tycoon), Friend Chair mode, emotes | Two players can treat each other |
| **M5** | Modes and polish (≈1.5 weeks) | Zen mode, Daily Face + leaderboard, audio pass, Squeamish Mode, tutorial | New players finish their first patient unaided |
| **M6** | Launch (≈1 week) | Monetisation, maturity questionnaire, thumbnails and icon, TikTok-ready "replay clip" moment, analytics funnels | Public release |
| **Post** | Live ops | Seasonal events (Christmas first, matching the clips), new patients each month, Pop Race | Retention D1 > 25%, D7 > 8% |

**Total to launch: about 10 to 12 weeks** for 1 to 2 developers.

---

## 12. Biggest risks
1. **Strand and gunk feel:** if extrusion doesn't feel good, nothing else matters. Prototype it first, in week 1.
2. **Mobile performance** with dense pores. Mitigation: the EditableImage approach plus capped part counts.
3. **Content moderation.** Mitigation: stylised art, Squeamish Mode and a careful questionnaire.
4. **Shallow loop after the novelty wears off.** Mitigation: the tycoon layer, collections, Friend Chair and seasonal patients.

---

## 13. Getting started

Code is written in this repo and tested in Roblox Studio on your own computer.

1. **Computer setup (once, about 30 min):** install Roblox Studio and VS Code. Install Rokit and use it to install Rojo. Add the Rojo plugin in Studio and the Luau Language Server extension in VS Code. Clone this repo and check out `claude/sweet-clarke-ohytd1`.
2. **Project setup (M0):** Rojo project files and the folder layout from §7. `rojo serve`, then Connect in Studio.
3. **Strand test (week 1):** a flat skin patch with about 30 pores. Hold the extractor, a wobbly strand slides out and drops into a jar with a pop. Tune it until it feels great, on phone and PC.
4. **First playable version (weeks 2–3):** one stylised face, the treatment camera, Iodine → Lancet → Squeeze → Extractor → Patch, the PAIN / SCORE / LEFT bar and a star rating. Playtest with 5+ friends.

**Open decisions (before step 4):**
- [ ] Name: Pore Patrol, Pop Clinic, or other
- [ ] Look: blocky and cartoony, or a smoother stylised face (which needs a Blender head)
- [ ] Art: who makes the 3D models and sounds, or use placeholders for now
