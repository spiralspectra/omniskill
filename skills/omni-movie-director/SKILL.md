---
name: omni-movie-director
description: Complete commercial and film director suite (v2.40.0) orchestrating 2026 multi-agent pipelines with Gemini 4 Argon, Gemini 3.8 Flash, Nano Banana (gemini-3-pro-image) layered pre-vis, and Gemini Omni 1.1 video/audio synthesis.
---

# Omni Movie Director Suite (`v2.40.0` — Industrial Edition)

The `omni-movie-director` skill equips any AI agent, creative engineer, or automated studio system to operate as a world-class commercial and narrative film director. Built on **Google ADK 2.0 (`google.adk`)** and **Google DeepMind's 2026 model matrix**, it pairs LLM creative synthesis with deterministic physical, legal, financial, and attention-saliency verification engines.

---

## 1. Architect & Creative Director Design Principles

### 1.1 Solving Context Rot Through Separation of Planes
Monolithic "God-Prompts" fail via context rot, cross-scene character drift, prompt interference, serial bottlenecks, and format non-determinism. Omni Movie Director (`v2.40.0`) solves this across **three strict architectural planes**:

1. **Creative Synthesis Plane (LLM — `gemini-4-argon` / `gemini-3.8-flash`)**: Narrative arc, dialogue, emotional beat pacing, CRAFT camera choreography, and diegetic sonic storytelling.
2. **Deterministic Engineering Plane (Python Tools — 80 Shipped PM Capabilities)**: Never ask an LLM to eyeball Newtonian wet-tarmac braking distance (`v*t_r + v^2/(2μg)`), ANSI/ESTA E1.6 rigging WLL (`>= 10.0x`), Mode B cumulative OSHA atmospheric haze (`<= 5.0 mg/m³`), CIELAB ΔE brand color locks, 50/25/25 cash-flow & tax-incentive rebates, First-3s Hook / cognitive clutter (`<= 68.0`) / YouTube ABCD saliency math, 5-plane Z-depth alpha-cutout parallax (`PM-FEAT-063`), post-production CPM critical-path scheduling (`PM-FEAT-064`), Sabine/Eyring room acoustics RT60 & boom/lav phase alignment (`PM-FEAT-075`), MPA TPN v5.1 content security & telephoto sightline GSD (`PM-FEAT-076`), Stull WBGT thermal stress + ISO 7243 CAF + NWS wind chill + NIOSH 3 dB noise dosimetry & EMS trauma standby (`PM-FEAT-077`), OpenColorIO OCIO v2.4 / ACES 2.0 3×3 IDT Frobenius conditioning, SSI/TLCI spectral metamerism, AP1 RGC gamut excursion, CV/stop quantization & `.ocio` YAML config synthesis (`PM-FEAT-078`), Federal Bridge Gross Weight Formula, FMCSA 49 CFR Part 395 HOS, Ackermann basecamp swept-path geometry & RFC 7946 `.geojson` fleet routes (`PM-FEAT-079`), incident photometry, Airy disk diffraction, IRND contamination gating, EMVA 1288 sensor SNR/DR & ASC critical pan-judder physics (`PM-FEAT-080`), or RFC 8493 BagIt SHA-256 checksums. Every domain manifest is deterministically hydrated, audited, and cross-checked across **39 OTIO coherence checks (`CHK-01`..`CHK-39`)**.
3. **Audit-Plane vs. Inference-Plane Isolation**: Structured telemetry tags (`[TRANSPORT_FLEET: ...]`, `[CAMERA_EXPOSURE: ...]`, `[SET_MEDIC: ...]`, `[OCIO_ACES: ...]`, `[PRODUCTION_SOUND: ...]`, `[CONTENT_SECURITY: ...]`, `[STORYBOARD_LAYERS: ...]`, `[POST_CPM: ...]`, `[STUNT_SFX: ...]`, `[ATTENTION_QA: ...]`, `[PACKSHOT_LOCK: ...]`, `[BRAND_GUARD: ...]`, `[RIGHTS_CLAIMS: ...]`, etc.) live on the audit plane for automated 7-Point Prompt Auditor scoring (`>= 90/100`) and self-healing, and MUST be stripped completely via `compile_clean_omni_prompt()` before inference so `gemini-omni-1.1-flash-preview` receives pure natural-language cinema prose.

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│               OMNI MOVIE DIRECTOR v2.40.0 MULTI-PLANE ARCHITECTURE              │
├─────────────────────────────────────────────────────────────────────────────────┤
│  STAGE 1: Intake & 6-Archetype Domain Classification (IntakeAndResearchAgent)   │
│           5-Question Rubric · Commercial Archetype Lock · Smart Defaults        │
│                                      │                                          │
│  STAGE 2: Master Production Bible SSOT & Deterministic Hydration                │
│           CreativeDirectorAgent (gemini-4-argon) + 80 Domain Engines            │
│           Transport Fleet · Camera Exposure/EMVA · Set Medic · OCIO ACES 2.0    │
│           C2PA/SynthID Provenance · 39-Check OTIO Coherence & Auto-Reconcile    │
│                                      │                                          │
│  STAGE 3: Two-Tier Visual Pre-Vis Funnel (Zero-Video-Before-Storyboard)         │
│           Look-Dev (up to 14 refs, gemini-3-pro-image Layer Split, HEX, SVG)    │
│             └─> Distilled to 3 Pristine Anchors (<image_1>, <image_2>, <image_3>)│
│                                      │                                          │
│  STAGE 4: Dual-Layer Sonic & BGM Architecture (BGMComposerAgent)                │
│           Layer 1: Embedded 48kHz Diegetic Foley/Dialogue · Layer 2: Lyria BGM  │
│                                      │                                          │
│  STAGE 5: Parallel Scene Synthesis, 7-Point Audit & Self-Healing Loop           │
│           ParallelScenePromptAgent (gemini-3.8-flash) -> PromptAuditorAgent     │
│           Gate: >= 90/100 per scene -> compile_clean_omni_prompt() strip        │
│                                      │                                          │
│  STAGE 6: Dark-Room Cinema HTML5 Animatic, 306-Artifact BagIt Vault & Council   │
│           storyboard_preview.html (SMPTE 24fps, F1-F10 HUDs, 77 Commands, WCAG) │
│           NLE Suite (EDL/FCPXML/OTIO/AAF/IMF/.geojson/.ocio) · 328 SAFE_KEYS    │
│           4-Persona Product Council Gate (>= 90/100, --council-strict exit 2)   │
│           Optional Live Video Render (--render-video only, off by default)      │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 1.2 Constitutional 2026 Model Matrix & Nano Banana Layered Pre-Vis Alignment
Active runtime execution is strictly governed by `AGENTS.md` and verified by `omni doctor` (`model_matrix_compliance`). Legacy model generations and unapproved model strings are prohibited across all code, prompts, tests, and documentation.

| Pipeline Role | Enforced Runtime Model (`AGENTS.md`) | Config Key | Production Capabilities (`v2.40.0`) |
| :--- | :--- | :--- | :--- |
| **Lead Creative Director** | `gemini-4-argon` | `DIRECTOR_MODEL` | Narrative SSOT reasoning, Pydantic v2 contract synthesis, spatial continuity. |
| **Parallel Prompt & Sonic Specialists** | `gemini-3.8-flash` | `FAST_MODEL` | Sub-second fan-out scene synthesis, self-healing, rule verification. |
| **Visual Concept Art & Pre-Vis** | `gemini-3-pro-image` *(Nano Banana Pro)* | `IMAGE_MODEL` | **Runtime default enforced by `AGENTS.md`**. See §4 for shipped Nano Banana layered pre-vis capabilities (`PM-FEAT-063`: 5-Plane Layer Splitting, Alpha Cutouts, Layered Editable SVG, HEX/Named-Font Control, 4K/8K Upscaling, SynthID + C2PA). |
| **Video & Multimodal Audio** | `gemini-omni-1.1-flash-preview` | `VIDEO_MODEL` | 720p/1080p generation, native 48kHz joint audio, `reference_to_video` (<= 3 images), +10s continuous extension. |

> **Architect Governance Rule**: Strictly preserve `IMAGE_MODEL = "gemini-3-pro-image"` across all runtime code, CLI runs, tests, and shipped `PM-FEAT-063` multi-layer storyboard decomposition, alpha-cutout matte masks, and editable-SVG parallax workflows. Never introduce unapproved model identifiers outside `AGENTS.md` Section 2.

---

## 2. Stage 1: Resource Grounding, 5-Question Intake & 6 Commercial Archetypes

### 2.1 The 5 High-Leverage Intake Dimensions
Ask at most 5 targeted questions (or apply deterministic defaults in `--dry-run` / automated pipelines):
1. **Narrative Tone & Physical Regime**: Regime 1 (Atmospheric/Poetic) vs. Regime 2 (High-Kinetic/Commercial Precision).
2. **Delivery Canvas & Aspect Ratio**: `16:9` Cinema Widescreen, `9:16` Vertical Social (`TikTok`/`Reels`/Storefront), `1:1`, or `2.39:1` Anamorphic.
3. **Storytelling Mode & Runtime**: **Mode A** (Parallel Multi-Scene Montage, 4+ discrete 8–10s scenes) vs. **Mode B** (Continuous Scene Extension Chain, 10s base + up to 3x `+10s` unbroken oner to 40s).
4. **Hero Anchors & Visual Polarity**: High-contrast wardrobe polarity for characters (preventing limb/clothing blend) or millimeter SKU geometry/materials/HEX brand locks for products.
5. **Sonic Architecture & Attention Target**: Master BGM style/BPM/key + tactile diegetic foley + primary attention benchmark (`youtube_abcd`, `tiktok_reels_9x16`, `ctv_living_room`, `meta_feed_4x5`, `cinema_preroll`).

### 2.2 The 6 Calibrated Commercial Domain Archetypes
`IntakeAndResearchAgent` deterministically classifies briefs into one of 6 archetypes, calibrating optics, lighting, stunt/SFX physics, packshot PBR look-dev, finance milestones, and attention/saliency targets:

| Archetype | Default Regime / Canvas | Stunt & Practical SFX Profile (`PM-FEAT-061`) | Attention & Saliency Profile (`PM-FEAT-062`) |
| :--- | :--- | :--- | :--- |
| `automotive_robotics` | Regime 2 · `16:9` | Precision driving (`65 km/h`, wet `μ=0.42`, WLL `>= 12x`, COI stunt rider) | `youtube_abcd` / `ctv_living_room` · Hook `>= 86`, emblem fixation `>= 26%`, clutter `<= 58` |
| `culinary_asmr` | Regime 2 · `9:16` / `16:9` | Tabletop fluid/pneumatic rig (`±8ms` shutter sync, haze `<= 0.5 mg/m³`) | `tiktok_reels_9x16` · Audio onset `<= 0.35s`, vessel fixation `>= 32%`, clutter `<= 45` |
| `luxury_fashion` | Regime 1/2 · `9:16` | Atmospheric laminar wind (`6.5 m/s`), fine glycol haze (`<= 1.8 mg/m³`) | `meta_feed_4x5` · Gaze-to-SKU saliency, brand fixation `>= 24%`, clutter `<= 42` |
| `kinetic_action` | Regime 2 · `16:9` | Wire-rigging ANSI E1.6 descender (`WLL >= 12x`, `2.5G` arrest, COI rider) | `youtube_abcd` · Kinetic hook `>= 88`, cut saccade `<= 0.40`, clutter `<= 62` |
| `tech_hardware` | Regime 2 · `16:9` | Pneumatic ESD bench (`<= 1.5Hz` isolation, Class-1 beam interlock, `0.0` haze) | `youtube_abcd` · Specular bevel focal lock, hardware fixation `>= 30%`, clutter `<= 50` |
| `architectural_sanctuary` | Regime 1 · `16:9` | Structural rain-tower (`45 L/min`, slab `<= 300 kg/m²`, gust cutoff `<= 28 km/h`) | `cinema_preroll` · Vanishing-point convergence, calm clutter `<= 38`, monogram `>= 25%` |

---

## 3. Stage 2: Master Production Bible SSOT & Cross-Department Coherence

Once `CreativeDirectorAgent` synthesizes `MasterProductionBible`, `_hydrate_bible_domain_specs()` deterministically populates and reconciles all studio department manifests before any visual or prompt work begins (see [references/director-intake-and-bible.md](references/director-intake-and-bible.md) for full Pydantic v2 contracts):

- **Core Creative & Continuity Contracts**: `characters` (wardrobe polarity), `environment` (Kelvin color script & positive invariants), `camera_rig` (CRAFT), `sonic_blueprint`, `master_bgm`, `nano_banana_assets` (<= 3 distilled video anchors).
- **Physical Safety & Action Mechanics (`PM-FEAT-061`)**: `master_stunt_sfx` & per-scene `stunt_sfx_spec` enforcing WLL `>= 10.0x`, stopping distance `<=` perimeter setback, Mode B time-ordered cumulative haze (`cum = cum * 0.85 + v`) `<= 5.0 mg/m³`, and `<= 20.0ms` cue sync.
- **Pre-Flight Attention & Saliency QA (`PM-FEAT-062`)**: `master_attention_saliency` & per-scene `attention_saliency_spec` enforcing First-3s Hook `>= 72.0`, brand fixation `>= 22.0%`, cognitive clutter `<= 68.0`, Mode A (`<= 0.45`) / Mode B (`<= 0.25`) saccade smoothness, 9:16 safe-zone focal lock (`x ∈ [0.28, 0.72]`, `y ∈ [0.14, 0.76]`), and YouTube ABCD scorecard.
- **Multi-Layer Storyboard Decomposition & Alpha-Cutout Parallax (`PM-FEAT-063`)**: `master_storyboard_layers` & per-scene `storyboard_layers_spec` built on `gemini-3-pro-image`, enforcing monotonic 5-plane Z-depth separation, `alpha >= 85.0`, `halo <= 2.5%`, editable-SVG text layers, and strict `<= 3` `<image_1..3>` video anchor distillation.
- **Post-Production CPM Finishing Schedule & Air-Date Engine (`PM-FEAT-064`)**: `master_post_schedule` & per-scene `post_schedule_spec` computing a 12-milestone acyclic finishing DAG, 0-slack critical path, `>= 24h` air-date buffer, AICP post budget ceiling, and RFC 5545 `.ics` suite booking exports.
- **Commercial Production Governance (`PM-FEAT-001`..`PM-FEAT-076`)**: Hero SKU Packshot CAD/OCR/PBR (`master_product_packshot`), 50/25/25 Cash-Flow & Tax-Incentive Rebates (`master_production_finance`), Brand CIELAB ΔE Guardrails, DCO Campaign Matrix, C2PA Content Credentials & AI Talent Rights, Safety/JSA & COI Insurance, Motion Control Kinematics, Color Pipeline/LUT, Broadcast Ad-ID / IMF Mastering, Production Sound Mixing & Room Acoustics (`PM-FEAT-075`), and MPA TPN v5.1 Content Security & Sightline Perimeter (`PM-FEAT-076`).
- **Set Medic & Occupational Physiology (`PM-FEAT-077`)**: `master_set_medic` & per-scene `set_medic_spec` enforcing Stull (2011) WBGT + ISO 7243 Clothing Adjustment Factors (`<= 28.0°C` Mode A / `<= 26.0°C` Mode B), NWS Wind Chill (`>= -10.0°C` Mode A / `>= -5.0°C` Mode B), NIOSH 3 dB noise dosimetry (`<= 100%` Mode A / `<= 80%` Mode B), 1:50 medic staffing & `<= 90m` AED distance, and 4 non-healable holds (`HEAT_STROKE_STOP_WORK_HOLD`, `HYPOTHERMIA_FROSTBITE_HOLD`, `ACOUSTIC_TRAUMA_IMPULSE_HOLD`, `EMS_TRAUMA_STANDBY_HOLD`).
- **OpenColorIO OCIO v2.4 / ACES 2.0 Color Pipeline (`PM-FEAT-078`)**: `master_ocio_aces` & per-scene `ocio_aces_spec` enforcing 3×3 Camera-to-ACEScg IDT Frobenius condition number (`<= 4.5` Mode A / `<= 3.5` Mode B) & white-point neutrality (`<= 0.010` Mode A / `<= 0.005` Mode B), SSI/TLCI spectral metamerism (`SSI >= 75/82`, `TLCI >= 85/90`), ACEScg AP1 RGC gamut excursion (`<= 1.00/0.92`), CV/stop bit-depth quantization (`>= 64/128`), YAML-injection-hardened `aces_pipeline_config.ocio` (`.ocio`), and 4 non-healable holds (`OCIO_SINGULAR_IDT_MATRIX_HOLD`, `SPECTRAL_METAMERISM_HOLD`, `AP1_GAMUT_CLIP_HOLD`, `BIT_DEPTH_QUANTIZATION_HOLD`).
- **Production Transportation, Fleet Axle/DOT Bridge Weight, FMCSA HOS & Basecamp Swept-Path Engine (`PM-FEAT-079`)**: `master_transportation_fleet` & per-scene `transportation_fleet_spec` enforcing Federal Bridge Gross Weight Formula & single/tandem axle limits (`GVWR <= 95%` Mode A / `<= 90%` Mode B), FMCSA 49 CFR Part 395 HOS (`<= 10h/9h` drive, `<= 13h/12h` on-duty, `>= 10.5h/11h` rest), Ackermann swept-path clearance (`>= 1.0m/1.5m` horizontal, `>= 0.30m/0.45m` vertical) & curb utilization (`<= 95%/85%`), unit-move curfew & EV/HVO CO2e accounting (`basecamp_fleet_route.geojson`), and 4 non-healable holds (`DOT_BRIDGE_OVERWEIGHT_HOLD`, `FMCSA_HOS_VIOLATION_HOLD`, `BASECAMP_ACCESS_BLOCKED_HOLD`, `UNIT_MOVE_CURFEW_HOLD`).
- **Camera Exposure, Incident Photometry, Optical ND/IR-Cut Stack, EMVA 1288 SNR & Pan-Judder Engine (`PM-FEAT-080`)**: `master_camera_exposure` & per-scene `camera_exposure_spec` enforcing incident photometry (`|ΔEV| <= 0.50/0.25`, highlight clip `<= 0.50/0.20`, Mode B inter-scene jump `<= 0.33` stops), Airy disk diffraction (`<= 1.80/1.50`) & IRND pollution gating (`>= 1.20 OD` requiring IR-cut), EMVA 1288 sensor SNR (`>= 32/35 dB`) & dynamic range (`>= 12.0/13.5` stops), ASC critical pan-judder ratio (`<= 1.00/0.85`), and 5 non-healable holds (`SENSOR_HIGHLIGHT_CLIP_HOLD`, `DIFFRACTION_SOFTENING_HOLD`, `IR_POLLUTION_CONTAMINATION_HOLD`, `LOW_LIGHT_SNR_COLLAPSE_HOLD`, `PAN_JUDDER_STROBING_HOLD`).
- **39-Check OTIO Coherence & Auto-Reconciliation**: `evaluate_cross_department_coherence()` runs `CHK-01` through `CHK-39` (including `CHK-36` Set Medic physiology, `CHK-37` OCIO v2.4 / ACES 2.0 color pipeline, `CHK-38` Transportation Fleet / Location / Crew / Carbon reconciliation, and `CHK-39` Camera Exposure / Lighting / DoF / OCIO / HDR reconciliation), and `reconcile_cross_department_conflicts()` deterministically resolves cross-department drift while keeping physical formulas mathematically self-consistent and preserving all non-healable holds.

### Dual-Mode Storytelling Rules
- **Mode A (Parallel Multi-Scene Cut)**: Concurrent fan-out of 4+ scenes sharing identical distilled visual anchors; enforces per-cut saccade smoothness (`Δr_norm <= 0.45`) and independent per-scene haze peaks.
- **Mode B (Continuous Scene Extension Chain, `<= 40s`)**: Sequential `+10s` Interactions API chaining; enforces cumulative unbroken haze accumulation without ventilation reset (`<= 5.0 mg/m³`), tighter cross-boundary focal continuity (`Δr_norm <= 0.25`), and micro-beat attention recovery every `<= 4.0s`.

---

## 4. Stage 3: Two-Tier Visual Pre-Vis Funnel (Nano Banana — `gemini-3-pro-image`)

### 4.1 Zero-Video-Before-Storyboard Invariant
> **Never execute live `gemini-omni-1.1-flash-preview` video rendering until the Master Production Bible, visual storyboard plates, 7-Point Prompt Audits (`>= 90/100`), and 39-check OTIO coherence checks (`CHK-01`..`CHK-39`) are synthesized and validated.** Default execution is always zero-credit dry-run (`render_video=False`).

### 4.2 Decoupling Pre-Vis Context (`<= 14 refs`) from Video Context (`<= 3 refs`)
A critical architectural error in early generative pipelines is conflating **image look-dev reference capacity** with **video reference capacity**. With **Nano Banana Pro (`gemini-3-pro-image`)** and the shipped multi-layer decomposition engine (`PM-FEAT-063`), directors operate a **Two-Tier Reference Funnel**:

```
  TIER 1: LOOK-DEV & COMPOSITING STUDIO (Up to 14 References — Nano Banana / gemini-3-pro-image)
  [Brand Moodboards + Multi-Angle SKU CADs + Talent Photos + Wardrobe Swatches + Lighting Refs]
                                         │
             ┌───────────────────────────┼───────────────────────────┐
             ▼                           ▼                           ▼
   [Layer Split: Subject]     [Layer Split: Clean BG]      [Layer Split: Editable SVG]
   Native Alpha Cutout PNG    Occluded Pixels Inpainted    Live Curved Text + Shadows
   Exact HEX Color Lock       4K/8K Upscaled Plate         Named-Font DCO Localization
   Native SynthID + C2PA      Zero-Character Lighting      Zero-Re-Render Market Swaps
             │                           │                           │
             └───────────────────────────┼───────────────────────────┘
                                         ▼
  TIER 2: VIDEO SYNTHESIS DISTILLATION (Strict <= 3 Ceiling — Gemini Omni 1.1)
  <image_1> Turnaround/Alpha  ·  <image_2> Clean Inpainted Plate  ·  <image_3> t=0.0s Keyframe
```

### 4.3 Creative Director Opinion: Why Nano Banana Layered Pre-Vis Changes Commercial Production
Consult [references/nano-banana-storyboard-system.md](references/nano-banana-storyboard-system.md) for prompt templates and exact workflows covering six transformative `gemini-3-pro-image` Nano Banana layered pre-vis capabilities (`PM-FEAT-063`):
1. **Automated Layer Splitting & Occluded-Pixel Inpainting**: Approve *one* hero storyboard keyframe, then decompose it into clean background, subject/product, graphic, and text layers with occluded background pixels reconstructed automatically. This **eliminates studio-to-location lighting mismatch** between `<image_1>` (18% gray turnaround) and `<image_2>` (environment plate).
2. **Native Alpha-Transparent Cutouts**: Instant transparent PNG isolation for hero SKUs and protagonists without green-screen spill or haloing.
3. **Layered SVG with Live Editable Text & Scene-Aware Reflections**: Generates structured SVG where headlines, prices, legal disclaimers, and curved bottle labels remain live editable `<text>` with physically integrated shadows and specular reflections — enabling 12-market DCO localization (`PM-FEAT-053`) and packshot copy edits (`PM-FEAT-059`) **without re-rendering pixels**.
4. **Exact HEX-Code Recoloring & Named-Font Restyling**: Locks CIELAB ΔE brand books directly in pixel space (`#1B365D`, `#E63946`) and enforces exact brand typography rather than relying on ambiguous color/font adjectives.
5. **Native 1K/2K/4K with 4K & 8K Upscaling**: Bridges pre-vis keyframes directly into ICVFX LED Volume wall plates, theatrical IMF/DCP stills, and 9:16 social punch-ins without losing micro-bevel or skin-pore fidelity.
6. **Built-In SynthID + C2PA Content Credentials**: Embeds cryptographic provenance from Frame 1 of pre-vis, closing the agency legal clearance chain (`PM-FEAT-058`).

### 4.4 Gemini Omni 1.1 Strict 3-Anchor Contract (Tier 2 Execution)
Every video prompt sent to `gemini-omni-1.1-flash-preview` binds **at most 3 distilled image references** with explicit "One Job Per Reference" inclusion/exclusion clauses:
- **`<image_1>` (Subject / SKU Turnaround or Alpha Sheet)**: Facial invariants, bone structure, wardrobe polarity, or rigid SKU CAD — *never inherit studio backdrop*.
- **`<image_2>` (Clean Environment & Lighting Plate)**: Zero-character architecture, Kelvin color script, volumetric light paths — *never introduce extra subjects*.
- **`<image_3>` (Scene First Frame $t=0.0s$ Keyframe)**: Exact CRAFT framing, 9:16 safe-zone focal placement, and initial physical posture.

---

## 5. Stage 4 & 5: Dual-Layer Sonic Direction, Prompt Synthesis & 7-Point Self-Healing Audit

### 5.1 Dual-Layer Sonic Architecture
- **Layer 1 (Embedded Diegetic Foley & Dialogue)**: Scripted into the Gemini Omni prose prompt (tactile material impacts, acoustic decay, timestamped dialogue, early `<= 0.35–0.5s` scroll-stop sonic onset).
- **Layer 2 (Master BGM Blueprint)**: Standalone Lyria / `<audio>` composition prompt with BPM, key signature, instrumentation stems, and 32–40s dynamic arc.
- **Audio-Visual Coupling Guard**: When iterating on audio alone, prepend *"Keep all visual elements, character appearance, and camera motion 100% identical. Update only the audio track..."*

### 5.2 Parallel Synthesis & Automated 7-Point Prompt Auditor (`>= 90/100`)
`ParallelScenePromptAgent` (`gemini-3.8-flash`) synthesizes scenes adhering to `skills/gemini-omni-prompting/SKILL.md`:
1. **5 Core Elements** (Framing/Motion, Action, Location, Lighting, Style/Audio).
2. **Seedance 5-Part Kinetic Contact Chain** (Regime 2): `Initiation -> Contact Point -> Force Transfer -> Environmental Evidence -> Recovery Stance`.
3. **1.0x Real-Time Speed & Gravity Lock** (prevents slow-motion drift and floatiness).
4. **CRAFT Camera Grammar** (Composition, Route, Action Anchor, Focus/Axis Invariant, Tone/Rig).
5. **Max 3 Serialized Cause-and-Effect Beats** per 8–10s window.
6. **Strict `<= 3` Reference Tag Ceiling** with One-Job exclusion clauses.
7. **Zero Internal Markdown Headings & Clean-Prose Stripping**: `PromptAuditorAgent` scores every scene (`>= 90/100`), runs `heal_omni_scene_prompt()` for any failing compliance check (including `transportation_fleet_compliant`, `camera_exposure_compliant`, `set_medic_compliant`, `ocio_aces_compliant`, `production_sound_compliant`, `content_security_compliant`, `stunt_sfx_compliant`, `attention_saliency_compliant`, `storyboard_layers_compliant`, and `post_schedule_compliant`), and `compile_clean_omni_prompt()` strips all `[TELEMETRY: ...]` bracketed audit tags (including `[TRANSPORT_FLEET: ...]`, `[CAMERA_EXPOSURE: ...]`, `[SET_MEDIC: ...]`, and `[OCIO_ACES: ...]`) before live video dispatch.

---

## 6. Stage 6: Dark-Room Cinema Animatic, 306-Artifact BagIt Vault & Council Gates

### 6.1 Dark-Room Cinema HTML5 Animatic (`storyboard_preview.html`)
Zero-dependency dark-room workstation (`#08090D` canvas, WCAG 2.2 AA, zero blocking `alert()`/`confirm()`/`prompt()`, single-pass XSS-safe script injection):
- **24fps SMPTE Timecode Scrubber & Multi-Cam Selector**: Live playhead sync via `window.__omniPlayheadListeners`, beat timeline rows, Closed Captions (`CC`), and per-scene `.audit-drawer`.
- **Modular Specialist HUDs & 77-Command Palette (`/` or `Cmd/Ctrl+K`)**:
  - `F1`–`F10`, `Shift+F1`–`Shift+F10`, and `Alt+Shift+F1`–`Alt+Shift+F10` non-colliding modal suite including **`[Alt+Shift+F5]` Production Transportation & Basecamp Fleet HUD** (`#modal-transportation-fleet`, `#transportation-fleet-svg`, command `'transportationfleet'`, Federal Bridge axle loads, FMCSA HOS & Ackermann swept-path clearance), **`[Alt+Shift+F6]` Camera Exposure & EMVA 1288 Photometry HUD** (`#modal-camera-exposure-photometry`, `#camera-exposure-snr-svg`, command `'cameraexposurephotometry'`, incident lux/EV balance, Airy diffraction & pan-judder envelope), **`[Alt+Shift+F3]` Set Medic & Occupational Physiology HUD** (`#modal-set-medic-health`, `#set-medic-physiology-svg`, command `'setmedichealth'`), **`[Alt+Shift+F4]` OpenColorIO v2.4 / ACES 2.0 Pipeline HUD** (`#modal-ocio-aces-pipeline`, `#ocio-aces-gamut-svg`, command `'ocioacespipeline'`), **`[Alt+Shift+F1]` Production Sound Mixing & Room Acoustics HUD** (`#modal-production-sound`), **`[Alt+Shift+F2]` MPA TPN Content Security & Sightline HUD** (`#modal-content-security-tpn`), **`[Shift+F10]` Precision Grip & Crane Rigging HUD** (`#modal-grip-crane-rigging`), **`[Shift+F1]` Scenic Construction & Stage HVAC HUD** (`#modal-set-construction-scenic`), **`[F3]` Multi-Layer Storyboard Decomposition & Alpha-Cutout Parallax HUD** (`#modal-storyboard-layers`), **`[F6]` Stunt & Practical SFX Physics HUD** (`#modal-stunt-sfx`), **`[F7]` Creative Attention, Saliency & ABCD Hook HUD** (`#modal-attention-saliency`), and **`[F10]` Post-Production CPM Finishing Schedule HUD** (`#modal-post-schedule-cpm`).
  - Client-side JSON/CSV/Markdown/`.geojson`/`.ocio` exports with leading-whitespace CSV formula neutralization and non-blocking `.cinema-toast` feedback.

### 6.2 Production Vault, Telemetry & CLI Ergonomics
- **306 Registered Production Artifacts (105 CLI Optional-Subsystem Spec Artifacts)**: Full NLE suite (EDL, FCPXML, OTIO, ALE, AAF, SRT/VTT, IMF/DCP, `.geojson` RFC 7946 fleet routes, `.ocio` OpenColorIO v2.4 YAML configs, Transportation-Fleet/Camera-Exposure/Set-Medic/OCIO-ACES/Sound-Mixer/TPN-Security/Grip/Scenic/High-Speed/Video-Village/RF/MoCap/Underwater/Meteorological/Picture-Car/LiDAR/Packshot/Finance/Stunt/Attention/Storyboard-Layers/Post-CPM packs) routed across RFC 8493 BagIt departments and sealed in `manifest-sha256.txt` + `telemetry.json` (**328 zero-leak `SAFE_KEYS`** with strict secret redaction, symlink-hardened `verify_bundle_checksums()`, and **24 doctor version metadata sources**).
- **Essential CLI Commands**:
  ```bash
  omni doctor                                                          # Preflight health, model matrix, 306/328/105/24 parity
  omni export --list-formats [--json]                                  # Discover all export formats, flags & filenames
  omni --preset ikea-asmr -o outputs/ikea --council-strict             # Dry-run pipeline + strict Council gate (exit 2 on fail)
  omni export --preset ikea-asmr --transportation-fleet -o out/fleet   # Targeted PM-FEAT-079 Transportation & Fleet export (.geojson)
  omni export --preset ikea-asmr --camera-exposure -o out/exposure     # Targeted PM-FEAT-080 Camera Exposure & Photometry export
  omni export --preset ikea-asmr --set-medic -o out/medic              # Targeted PM-FEAT-077 Set Medic standalone export
  omni export --preset ikea-asmr --ocio-aces -o out/ocio               # Targeted PM-FEAT-078 OCIO v2.4 / ACES 2.0 export (.ocio)
  omni verify-bundle outputs/ikea                                      # Symlink-hardened RFC 8493 BagIt SHA-256 verification
  ```
- **Quality Gates (`AGENTS.md`)**: Composite Council score `>= 90.0/100.0`, `critical_findings_count == 0`, all scenes `>= 90/100`, `python3 -m pytest tests/test_director_suite.py -v` (417 tests) and `python3 scripts/run_daily_council.py` exiting `0`.

---

## 7. Reference Documentation Index

1. [references/nano-banana-storyboard-system.md](references/nano-banana-storyboard-system.md): **Nano Banana (`gemini-3-pro-image`)** Two-Tier Reference Funnel, Layer Splitting, Alpha Cutouts, Layered Editable SVG, Exact HEX/Named-Font templates, 4K/8K upscaling, and Dark-Room Cinema Animatic v2.40 HUD specs (`F1-F10`, `Shift+F1-F10`, `Alt+Shift+F1-F10`, 77 commands).
2. [references/director-intake-and-bible.md](references/director-intake-and-bible.md): 5-question intake rubric, 6 commercial archetypes, Pydantic v2 `MasterProductionBible` SSOT & v2.40 manifest contracts (`PM-FEAT-001`..`080`).
3. [references/adk-2-architecture.md](references/adk-2-architecture.md): Google ADK 2.0 multi-agent topology (`IntakeAndResearchAgent`, `CreativeDirectorAgent`, `VisualStoryboardAgent`, `ParallelScenePromptAgent`, `BGMComposerAgent`, `PromptAuditorAgent`, `ProductManagerAgent`, `ProductCouncilOrchestrator`).
4. [references/golden-demos.md](references/golden-demos.md): Showcase production bibles across all 10 canonical bundles (IKEA ASMR, SEPHORA London Pulse Mode A & Mode B 40s, Automotive/Robotics, Culinary Matcha, Quantum Silicon, Minimalist Luxury, Cyberpunk Noir, Solarpunk Utopia, Kinetic Fabric).
