# Nano Banana Layered Storyboard Pre-Visualization System (`v2.32.0`)

This reference defines the pre-visualization architecture, **Nano Banana (`gemini-3-pro-image`)** multi-layer decomposition creative workflows (`PM-FEAT-063`), Two-Tier Reference Funnel (`<= 14` look-dev refs $\to$ `<= 3` video anchors), prompt templates, and Dark-Room Cinema HTML5 Animatic specification.

---

## 1. The Pre-Visualization Imperative & Constitutional Model Law

In generative cinema, generating video directly from text without visual anchors causes character mutation, wardrobe drift, and lighting pop.

**The Omni Rule of Pre-Visualization (Zero-Video-Before-Storyboard)**:
> **A complete visual storyboard MUST be rendered deterministically BEFORE generating final Gemini Omni video prompts and triggering live video renders.**

- **Constitutional Runtime Baseline (`AGENTS.md` Enforced)**: `IMAGE_MODEL = "gemini-3-pro-image"` (**Nano Banana Pro**) is strictly enforced by `AGENTS.md` Section 2 and `omni_director/doctor.py` (`model_matrix_compliance`) across all runtime pre-vis and shipped multi-layer storyboard decomposition workflows (`PM-FEAT-063`).
- **Multi-Layer Pre-Vis & Decomposition Engine (`PM-FEAT-063`, `v2.32.0`)**: Powered by `gemini-3-pro-image`, the Nano Banana Storyboard Layer Decomposition Engine introduces deterministic 5-plane Z-depth separation, occluded-pixel inpainting for clean environment plates, native alpha-transparent matte cutouts (`alpha >= 85.0`, `halo <= 2.5%`), layered editable SVG outputs, exact HEX recoloring, named-font restyling, 4K/8K upscaling, and built-in SynthID + C2PA Content Credentials.

---

## 2. The Two-Tier Reference Funnel (14-Ref Look-Dev $\to$ 3-Anchor Video)

Early workflows mistakenly applied Gemini Omni 1.1's 3-image ceiling to the upstream concept-art stage. Modern commercial direction decouples **Look-Dev Context** from **Video Execution Context**:

### Tier 1 — High-Fan-In Look-Dev Studio (`<= 14` References: Nano Banana / `gemini-3-pro-image`)
Feed up to **14 reference images** into a single multi-turn look-dev session (up to 6 high-fidelity objects + 5 character consistency refs + 3 style boards, plus multi-turn product, typography, and layer-isolated consistency):
- Multi-angle hero SKU CADs / packshot photos + brand pantone/HEX moodboards.
- Casting headshots + wardrobe swatch refs + location architecture refs.
- **Nano Banana Layered Decomposition Operations (`PM-FEAT-063`)**:
  1. **Automated Layer Splitting + Occluded-Pixel Inpainting**: Generate and approve *one* master Hero Keyframe, then decompose it into discrete **Background**, **Subject/Object**, **Graphic**, and **Text** layers while automatically filling in occluded pixels behind the removed subject.
  2. **Native Alpha-Transparent Cutouts**: Export isolated RGBA PNG cutouts of protagonists and hero SKUs with crisp hair/edge alpha — zero green-screen spill.
  3. **Layered SVG with Live Editable Text & Scene-Aware Lighting**: Generate structured SVGs whose headlines, legal disclaimers, prices, and curved bottle labels remain live editable `<text>` paired with physically matched cast shadows and glass reflections. Change copy across 12 DCO markets (`PM-FEAT-053`) or fix label OCR legibility (`PM-FEAT-059`) programmatically **without re-rendering pixels**.
  4. **Exact HEX-Code Recoloring & Named-Font Restyling**: Enforce brand guardrails (`PM-FEAT-051`, CIELAB ΔE) with literal `#RRGGBB` directives and explicit brand typeface names instead of approximate color adjectives.
  5. **Native 1K/2K/4K Generation + Built-In 4K/8K Upscaling**: Produce ICVFX LED Volume wall plates, theatrical IMF/DCP hero stills, and lossless 9:16 social punch-ins.
  6. **Native SynthID + C2PA Content Credentials**: Preserve cryptographic provenance from Frame 1 of pre-vis into `master_ai_licensing` (`PM-FEAT-058`) and RFC 8493 BagIt archival (`archive_vault.py`).

### Tier 2 — Strict 3-Anchor Video Distillation (Gemini Omni 1.1 Ceiling)
Gemini Omni 1.1 enforces a hard architectural ceiling of **at most 3 image references (`<image_1>`, `<image_2>`, `<image_3>`) + 1 `<video>` + 1 `<audio>`**. Distill Tier 1 outputs into 3 pristine, conflict-free anchors:

| Tag Identifier | Production Anchor | Nano Banana 3 Advantage | Sole Responsibility ("One Job") |
| :--- | :--- | :--- | :--- |
| `<image_1>` | **Anchor 1: Subject / SKU Turnaround** | Native **Alpha Cutout** or 3-panel orthographic sheet with **Exact HEX** wardrobe/SKU lock | **Subject Identity & Wardrobe / SKU CAD**: Locks facial structure, hair, wardrobe polarity, or rigid product geometry. |
| `<image_2>` | **Anchor 2: Master Environment Plate** | **Layer-Split Clean Plate** extracted from approved hero keyframe with occluded pixels inpainted — *identical lighting!* | **Architecture & Volumetric Lighting**: Locks zero-character spatial geometry, Kelvin temperature, and bounce light. |
| `<image_3>` | **Anchor 3: Scene First Frame ($t=0.0s$)** | **4K/8K Upscaled Keyframe** with 9:16 safe-zone focal lock (`x ∈ [0.28, 0.72]`, `y ∈ [0.14, 0.76]`) | **Composition & Spatial Blocking**: Locks opening camera framing, actor starting posture, and hero saliency anchor. |

> **Creative Director Insight**: Extracting `<image_2>` via Nano Banana 3 **Layer Splitting** from an approved Hero Keyframe eliminates the #1 historical cause of AI video flicker — mismatched lighting/color science between an 18% gray studio turnaround (`<image_1>`) and a separately rolled location plate (`<image_2>`).

### 2.1 The Inclusion / Exclusion Contract Clause
Embed this boundary contract in every Gemini Omni 1.1 prompt to prevent cross-reference bleed:

```text
Using the provided reference assets:
- From <image_1>, inherit solely the character's facial features, bone structure, skin tone, hair texture, and wardrobe styling for [CHARACTER_NAME] (or rigid CAD geometry and surface finish of [HERO_SKU]), without copying any neutral studio or transparent cutout backdrop.
- From <image_2>, inherit solely the architectural layout, material surfaces, color temperature, and volumetric lighting scheme of [ENVIRONMENT_NAME], without introducing any additional subjects.
- From <image_3>, inherit the exact starting camera perspective, subject placement, and initial physical posture at second 0.0.
No visual bleed between references is permitted: styling from <image_1> must not alter the background geometry of <image_2>, and lighting from <image_2> must not bleach or distort the exact brand colors of <image_1>.
```

---

## 3. Nano Banana 3 & Nano Banana Pro Prompt Templates

### 3.1 Nano Banana 3: Hero Keyframe Designed for Layer Splitting & Exact HEX Lock
```text
Generate a 4K photorealistic commercial hero keyframe designed for clean layer decomposition (background plate, isolated hero subject/SKU, and live typography layer):
Scene Context: [SLUGLINE, E.G., INT. SUNLIT NORDIC LOFT KITCHEN - MORNING].
Hero Subject / Product: [SUBJECT_OR_SKU] matching uploaded reference images [1..N], locked strictly to exact brand color HEX [#1B365D] matte ceramic finish and brushed brass accents [#C5A059].
Spatial & Saliency Lock: Place primary focal centroid inside the 9:16 social safe zone (x=0.50, y=0.44) with clean depth separation from the background plane so occluded background pixels reconstruct cleanly upon layer split.
Typography & Label Overlay: Render curved product label copy "[BRAND_COPY]" in named font [Helvetica Neue Bold] at crisp 1080p-legible scale (>= 18px equivalent) with scene-aware cylindrical wrap shadows and specular reflections.
Lighting & Optics: Raking 4200K morning key light, 6500K cool skylight fill, shot on Arri Alexa Mini LF 50mm Prime at T2.8, natural film grain, zero floating props, 16:9 widescreen master.
Output Mode: Preserve discrete background, subject, and editable SVG text layers with native C2PA Content Credentials and SynthID provenance.
```

### 3.2 Nano Banana 3: Layer-Split Clean Plate & Alpha Cutout Follow-Up Turn
```text
From the approved hero keyframe above, perform two non-destructive layer-split exports while keeping lighting, lens perspective, and Kelvin color science 100% identical:
1. Clean Environment Master Plate (<image_2>): Remove [CHARACTER_NAME / HERO_SKU] and all foreground text layers completely, mathematically inpainting all occluded floor, wall, and shadow geometry so zero silhouettes or ghost artifacts remain.
2. Isolated Hero Alpha Cutout (<image_1>): Export [CHARACTER_NAME / HERO_SKU] on a native transparent alpha background (RGBA PNG) preserving fine hair/edge fidelity, exact brand HEX [#1B365D], and micro-surface reflections.
```

### 3.3 Nano Banana 3: Layered Editable SVG Packshot for DCO Localization (`PM-FEAT-053` / `PM-FEAT-059`)
```text
Export the approved commercial packshot as a structured layered SVG with live editable <text> elements:
- Layer 1 (Background): Studio slate sweep with soft gradient vignette.
- Layer 2 (Hero SKU Raster/Vector): Rigid matte-black ceramic bottle with transparent glass reflections and physical specular highlights.
- Layer 3 (Live Editable Text & Curved Label): Brand wordmark "[BRAND_NAME]" in [Futura Medium], localized campaign headline "[LOCALIZED_HEADLINE]" in [Inter SemiBold], and legal disclaimer in 14pt clean sans-serif — preserving realistic cylindrical label curvature and soft drop shadows so downstream DCO automation can swap copy across markets without re-rendering Layer 1 or Layer 2.
```

### 3.4 Classic 3-Anchor Templates (`gemini-3-pro-image` Runtime Compatible)

#### Anchor 1: Character Turnaround Sheet (`CHAR_TURNAROUND`)
```text
A professional cinematic character design turnaround sheet on a clean neutral 18% gray photography studio backdrop (#7F7F7F), showing three distinct angles of the exact same character side-by-side in one cohesive composite frame:
1. Left Panel: Full-body front view standing in a neutral, relaxed stance.
2. Center Panel: Medium three-quarter angle view showcasing posture and clothing silhouette.
3. Right Panel: Close-up profile portrait focusing on facial features, bone structure, and hair texture.
Subject: [CHARACTER_NAME], [AGE]-year-old [DEMOGRAPHIC/ROLE].
Facial Invariants: [DETAILED BONE STRUCTURE, EYES, SKIN TEXTURE].
Hair: [EXACT HAIRSTYLE].
Wardrobe DNA: [EXACT HIGH-CONTRAST CLOTHING WITH EXACT HEX CODES].
Lighting: Soft diffuse 5600K daylight-balanced studio lighting, 1:1 key-to-fill ratio, zero colored gels.
Optics: Arri Alexa 65, 50mm Prime at f/5.6, razor-sharp focus, consistent identity across all three panels.
```

#### Anchor 1 (Alternate): Hero Product / Prop Turnaround Sheet (`SKU_TURNAROUND`)
```text
A commercial industrial design hero turnaround sheet on a seamless matte-dark studio backdrop (or native transparent alpha canvas in Nano Banana 3), displaying three orthographic views of the exact same hero product:
1. Left Panel: Direct front elevation showing primary face, label typography, and controls.
2. Center Panel: Dynamic three-quarter hero angle on a solid slate pedestal.
3. Right Panel: Macro detail view focusing on surface roughness, knurling, and engraved branding.
Product: [PRODUCT_NAME] with material invariants [MATERIALS + EXACT HEX CODES].
Optics: Hasselblad H6D-100c with 120mm Macro at f/8, mechanical geometric rigidity, zero label spelling distortion.
```

#### Anchor 2: Master Environment & Lighting Plate (`ENV_MASTER_PLATE`)
```text
An ultra-wide establishing master architectural interior plate of [ENVIRONMENT_NAME], completely empty with zero people, zero animals, and zero character clutter.
Spatial Geometry: [LAYOUT, DEPTH PLANES & SURFACE MATERIALS].
Lighting & Atmosphere: [KEY LIGHT ANGLE, KELVIN TEMPERATURE, FILL BOUNCE, AIRBORNE PARTICLES].
Optics: Panavision Millennium DXL2 with Primo 70 24mm at f/4.0, straight architectural verticals, zero barrel distortion, 4K/8K production plate.
```

#### Anchor 3: Scene First Frame Keyframe (`SCENE_KEYFRAME`) & Mode G 2x2 Grid
- **First Frame ($t=0.0s$)**: Binds `<image_1>` subject into `<image_2>` environment at the exact CRAFT camera angle, lens focal length, and 9:16 safe-zone focal centroid (`x ∈ [0.28, 0.72]`, `y ∈ [0.14, 0.76]`).
- **Mode G (2x2 Storyboard Grid)**: 4-panel sequential reading-order grid (`0s`, `3s`, `6s`, `10s`) locking character and lighting across all 4 beats with thin black gutters and directional camera arrows.

---

## 4. Technical SDK Parameters & Quality Guardrails

```python
NANO_BANANA_PRO_CONFIG = {
    "model": "gemini-3-pro-image",      # Current AGENTS.md runtime default
    "aspect_ratio": "16:9",             # Or "9:16", "1:1", "2.39:1"
    "number_of_images": 1,
    "output_mime_type": "image/png",
    "person_generation": "ALLOW_ADULT",
}

NANO_BANANA_LAYERED_PREVIS_CAPABILITIES = {
    "model": "gemini-3-pro-image",      # Strictly enforced AGENTS.md runtime model (shipped PM-FEAT-063)
    "max_reference_images": 14,
    "native_resolutions": ["1K", "2K", "4K"],
    "upscale_max": "8K",
    "layer_splitting": ["background_inpainted", "subject_alpha_cutout", "graphics", "editable_svg_text"],
    "precision_controls": ["exact_hex_recolor", "named_font_restyling", "transparent_png"],
    "provenance": ["SynthID", "C2PA_Content_Credentials"],
}
```

---

## 5. Dark-Room Cinema HTML5 Animatic UI Specification (`v2.32.0`)

Compiled by `omni_director/tools/html_compiler.py` and modular HUD plugins (`html_hud_v212.py` through `html_hud_v232.py`):
- **Design Tokens**: Canvas `#08090D`, Surface `#0F111A`, Border `#23283B`, Director Cyan `#00F0FF`, Cinema Amber `#FFB703`, Speed Lock Emerald `#10B981`, Identity Violet `#A855F7`.
- **Core Review Controls**: `#btn-play-animatic`, 24fps `#smpte-timecode`, draggable `.scrubber-track`, dynamic beat rows matching `len(scene.action_beats)` with color-coded audio cues (`[Dialogue]`, `[SFX]`, `[Ambience]`, `[Music]`), multi-cam coverage selector, Closed Caption (`CC`) HUD, per-scene `.audit-drawer`, and `#btn-export-bible`.
- **Specialist Modals & Non-Colliding Hotkeys (`F1`–`F10`)**:
  - Command Palette (`/` or `Cmd/Ctrl+K`, 61 registered commands via `window.registerHudCommand`).
  - **`[F3]` Multi-Layer Storyboard Decomposition & Alpha-Cutout Parallax HUD** (`#modal-storyboard-layers`, `#storyboard-layers-parallax-svg`, 5-plane Z-depth scrubber, alpha matte & halo gauges, editable-SVG layer export).
  - **`[F6]` Stunt Rigging & Practical SFX Physics HUD** (`#modal-stunt-sfx`, `#stunt-sfx-physics-svg`, live Dry/Wet `μ` stopping-distance simulator, ANSI E1.6 `10x` WLL & OSHA `5.0 mg/m³` haze gauges, client-side JSON/CSV/MD downloads).
  - **`[F7]` Creative Attention, Visual Saliency & ABCD Hook HUD** (`#modal-attention-saliency`, `#attention-saliency-svg`, 16:9/9:16 foveal heatmap + saccade vector arrows + First-3s Hook & clutter curves, client-side downloads).
  - **`[F10]` Post-Production Critical-Path (CPM) Finishing Schedule HUD** (`#modal-post-schedule-cpm`, `#post-schedule-cpm-svg`, 12-milestone acyclic DAG Gantt, 0-slack critical path, air-date buffer & `.ics` calendar export).
- **Security & WCAG 2.2 AA Invariants**:
  - `role="dialog"`, `aria-modal="true"`, `aria-labelledby`, `aria-hidden` sync, `:focus-visible`, `>= 44px` hit targets, `Escape` dismissal + focus restoration, `prefers-reduced-motion: reduce`.
  - Zero `alert()`, `confirm()`, or `prompt()` (all feedback via `.cinema-toast` / `showToast()`).
  - Single-pass regex JSON substitution, `html.escape()`, `</script` and `<!--` escaping, finite JSON (`allow_nan=False`), zero `innerHTML` on untrusted data, exact `0.0` preservation (`_v231Num`), RFC 5545 `.ics` CRLF injection hardening, and leading-whitespace CSV formula neutralization.
