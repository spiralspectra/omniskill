# Director's Intake Protocol & Master Production Bible Specification (`v2.38.0`)

This reference contains the complete Intake Rubric, conversational heuristics, commercial archetypes, department manifest contracts, Pydantic v2 schemas, and JSON serialization format for the **Master Production Bible SSOT (Single Source of Truth)**.

---

## 1. Director's Intake Protocol & Interrogation Rubric

When initiating a project from a user prompt, script excerpt, brand PDF, or URL, `IntakeAndResearchAgent` executes a targeted 5-question interrogation. **Never ask more than 5 questions.** Every question unlocks foundational production parameters.

### 1.1 The 5 Essential Intake Questions

1. **Narrative Tone & Physical Regime**:
   - *Question*: "Is this film an **Atmospheric & World-Building** narrative (Regime 1: organic pacing, mood, landscapes, poetic lighting) or a **High-Kinetic / Commercial Precision** sequence (Regime 2: fast camera moves, tactile impacts, sports/combat, crisp product geometry)?"
   - *Purpose*: Determines whether prompts follow low-prescription atmospheric prose or high-prescription contact chains with 1.0x real-time speed locks.

2. **Delivery Canvas & Aspect Ratio**:
   - *Question*: "What is your primary exhibition canvas: **16:9 Cinema Widescreen** (theatrical/YouTube), **9:16 Vertical Reel** (TikTok/Instagram Reels/SEPHORA storefront), or **1:1 Square Showcase**?"
   - *Purpose*: Sets optical frame geometry for visual plates and Gemini Omni video synthesis.

3. **Storytelling Mode & Runtime**:
   - *Question*: "Do you want **Mode A: Parallel Multi-Scene Montage** (4 distinct 8-10s scenes edited together like a classic commercial trailer) or **Mode B: Continuous Scene Extension** (a seamless 10s base clip extended sequentially up to 40s in a single unbroken take)?"
   - *Purpose*: Dictates multi-agent orchestration topology (ParallelAgent fan-out vs. sequential Interactions API chaining).

4. **Hero Anchors & Visual Polarity (Characters & Products)**:
   - *Question*: "Who or what are our hero anchors? If characters: what are their high-contrast wardrobe colors and physical silhouettes (to prevent limb/clothing blend)? If a product: what are its rigid materials, logos, and non-negotiable details?"
   - *Purpose*: Populates Character and Prop Bibles with positive invariants and enforces wardrobe polarity.

5. **Sonic Architecture & Musical Pulse**:
   - *Question*: "What is the auditory identity? Specify: (a) Master BGM style (e.g., Scandic Minimalist ASMR, 138 BPM UK Garage, Zimmer-esque Orchestral Crescendo), and (b) Key diegetic sounds (e.g., crisp cardboard snaps, neon hums, tactile clicks, dialogue lines)."
   - *Purpose*: Defines embedded diegetic foley and the standalone Master BGM score prompt.

---

## 2. The 6 Calibrated Commercial Domain Archetypes

In `v2.38.0`, intake classification deterministically maps creative briefs into one of six calibrated commercial domain archetypes (`CommercialDomain` / `DomainArchetype`):

| Domain Archetype | Visual & Lighting Signature | Physical / Camera Behavior | Auditory Style |
| :--- | :--- | :--- | :--- |
| `automotive_robotics` | High-contrast rim lights, asphalt wet-down, metallic flakes, dynamic lens flares. | Low-angle MoCo tracking, Russian arm sweeps, high-g acceleration, rigid chassis telemetry. | Deep engine growls, turbocharger spools, mechanical clanks, low-frequency sub-bass rumbles. |
| `culinary_asmr` | Warm directional tabletop lighting, crisp macro focus, shallow depth of field, fluid steam. | Micro-dolly push-ins, high-speed pour locks, zero camera vibration, tactile food interactions. | Sizzling oil, crisp vegetable snaps, ceramic clinks, bubbling liquids, dry intimate foley. |
| `luxury_fashion` | Anamorphic flares, high-key editorial glamour, rich velvet/leather textures, saturated neon. | 9:16 vertical Steadicam track, synchronized runway strut, whip-pan transitions, freeze-frame locks. | 138 BPM UK Garage, punchy 808 sub-bass, rhythmic stiletto clicks, whispered spoken dialogue. |
| `kinetic_action` | Direct harsh sunlight or neon haze, grit/debris particles, sharp contrast, silhouette separation. | Handheld camera urgency, whip-pans, snap-zooms, 1.0x real-time combat impact chains. | Cracking martial arts impacts, bone-dry body falls, air displacement whooshes, driving percussive score. |
| `tech_hardware` | Diffused softbox studio lighting, matte anodized aluminum, micro-engraved logos, optical reflections. | Controlled orbital turntable moves, isometric exploded views, millimeter-precise product stops. | Clean relay clicks, electromagnetic hums, solid-state snaps, minimalist neo-classical synthesis. |
| `architectural_sanctuary` | Soft low-angle Scandinavian daylight, matte-white surfaces, pale hardwood grains, dust motes. | Locked-off tripod discipline, deep f/8 focus, slow architectural drift, pristine geometry. | Organic room tone, distant morning birds, gentle fabric flutter, felted piano and plucked cello. |

---

## 3. Department Manifest Contracts (`MasterProductionBible` v2.38.0)

In addition to core character, environment, camera, and sonic blueprints, `MasterProductionBible` orchestrates specialized modern department manifest contracts across **76 shipped PM capabilities** (`PM-FEAT-001` through `PM-FEAT-076`):

### 3.1 Modern Department Manifest Summary

- **`master_storyboard_layers` (`MasterStoryboardLayersManifest`, `PM-FEAT-063`)**: Nano Banana (`gemini-3-pro-image`) multi-layer storyboard decomposition enforcing monotonic 5-plane Z-depth parallax, occluded-pixel inpainted clean plates, native alpha cutouts ($\text{alpha} \ge 85.0$, $\text{halo} \le 2.5\%$), layered editable-SVG typography, and strict $\le 3$ `<image_1..3>` video anchor distillation.
- **`master_post_schedule` (`MasterPostScheduleManifest`, `PM-FEAT-064`)**: Post-production Critical-Path Method (CPM) finishing schedule with a 12-milestone acyclic DAG, 0-slack critical path, $\ge 24\text{h}$ air-date buffer, AICP post budget ceiling, and RFC 5545 `.ics` suite booking exports.
- **`master_stunt_sfx` (`MasterStuntSfxManifest`)**: Stunt rigging physics, ANSI/ESTA E1.6 Working Load Limit (WLL) safety factors ($\ge 10.0\times$), arrest g-factors, wet-tarmac stopping distance (`v*t_r + v^2/(2μg)`), Mode B cumulative OSHA atmospheric haze PEL ($\le 5.0\text{ mg/m}^3$), and SMPTE cue sync ($\le 20.0\text{ms}$).
- **`master_attention_saliency` (`MasterAttentionSaliencyManifest`)**: Creative attention heatmaps, First-3s Hook (`00:00:00:00–00:00:03:00`) & YouTube ABCD retention metrics, foveal gaze 9:16 safe-zone locks (`x ∈ [0.28, 0.72]`, `y ∈ [0.14, 0.76]`), Mode A ($\le 0.45$) / Mode B ($\le 0.25$) saccade caps, and cognitive clutter index ($\le 68.0$).
- **`master_product_packshot` (`MasterProductPackshotManifest`)**: Hero SKU CAD millimeter scale, label OCR legibility constraints, PBR dielectric/specular shader parameters, and multi-angle orthographic packaging.
- **`master_production_finance` (`MasterProductionFinanceManifest`)**: Commercial 50/25/25 cashflow milestone billings, PO line-item encumbrances, qualified regional film tax-incentive rebates, and union fringe calculations.
- **`master_production_sound` (`MasterProductionSoundManifest`, `PM-FEAT-075`)**: Production sound mixing, room acoustics ($RT_{60}$, critical distance $D_c$), boom vs. lav comb-filter phase cancellation physics, and BWF iXML sound-roll metadata engine.
- **`master_content_security_tpn` (`MasterContentSecurityTpnManifest`, `PM-FEAT-076`)**: MPA Trusted Partner Network (TPN) perimeter security, forensic invisible watermarking, prototype physical embargo chain of custody, and optical sightline audit engine.
- **`master_otio_coherence` (`MasterOtioCoherenceManifest`)**: OpenTimelineIO 7-track timeline model with 35 cross-department mathematical and spatial reconciliation checks (`CHK-01` through `CHK-35`).
- **`master_archive_vault` (`MasterArchiveVaultManifest`)**: RFC 8493 BagIt archive packaging with 290 registered production artifacts, SHA-256 manifests, 296 zero-leak telemetry `SAFE_KEYS`, and agency delivery handoff protocols.
- **`master_c2pa_provenance` & `master_rights_claims`**: Cryptographic C2PA Content Credentials v2.1, AI generation disclosures, talent likeness consent forms, and legal disclaimer supers.
- **`master_dco_matrix` (`MasterDcoCampaignMatrixManifest`)**: Dynamic Creative Optimization multi-variant campaign matrices with compute deduplication across aspect ratios and localized territories.
- **`master_brand_revision` (`MasterBrandRevisionManifest`)**: Brand safety guardrails, CIELAB $\Delta E < 2.0$ color fidelity locks, and non-destructive client revision patch pipelines.

### 3.2 Finite-Float & Positive-Index Pydantic v2 Validators

To prevent numerical corruption across financial, optical, and physics calculations, all manifests enforce strict Pydantic v2 validation rules:
- **Finite-Float Validation (`_assert_finite_float`)**: Prohibits `NaN`, `+Inf`, `-Inf`, and boolean coercion on all float attributes (e.g. WLL safety factors, lens focal lengths, color temperatures, billing currency amounts).
- **Positive-Index Constraints (`ge=1`)**: Enforces 1-indexed integers for scene numbers, take numbers, camera track IDs, and rig identifiers.
- **Reference Ceiling Rule**: Enforces an architectural ceiling of $\le 3$ video reference image tags (`<image_1>`, `<image_2>`, `<image_3>`).
- **Wardrobe Polarity Validator**: Automatically verifies distinct wardrobe colors and physical silhouettes when two or more characters appear in the same scene, preventing visual blend in generative video latent space.

---

## 4. Audit-Plane vs. Inference-Plane Token Separation (`compile_clean_omni_prompt()`)

A core innovation in `v2.38.0` is the strict architectural separation between **Audit-Plane Metadata** and **Inference-Plane Natural Language**:

```
[Master Production Bible & Department Manifests]
                     │
                     ▼
┌────────────────────────────────────────────────────────────────────────┐
│                        AUDIT-PLANE PROMPT                              │
│ Contains structured department tokens for automated QC and council:   │
│ - [STORYBOARD_LAYERS: PLANES=5 | ALPHA=94.2 | HALO=1.1% | ANCHORS=3 | locked]  │
│ - [POST_CPM: MILESTONES=12 | CRIT_DAYS=9.5 | BUFFER=36h | aicp_cleared]         │
│ - [STUNT_SFX: RIG=precision_driving | WLL=15.1x | STOP=44.1m | HAZE=0.80mg/m3 | SYNC=+/-12ms | physics_cleared] │
│ - [ATTENTION_QA: HOOK=93.9 | FIX=32.5% | CLUTTER=36.7 | SACCADE=0.14 | ABCD=91.2 | pretest_cleared]             │
│ - [PACKSHOT_LOCK: SKU=SKU-01 | OCR=24.0px | PBR=dielectric | locked]                                            │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                       compile_clean_omni_prompt()
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                      INFERENCE-PLANE PROMPT                            │
│ 100% clean natural-language prose delivered to Gemini Omni:            │
│ - ALL bracketed tokens cleanly stripped                                │
│ - ZERO internal markdown headers (###, **, ---)                        │
│ - Pure continuous cinematic cinematography description                 │
└────────────────────────────────────────────────────────────────────────┘
```

The function `compile_clean_omni_prompt(prose: str) -> str` guarantees that while auditors, council personas, and NLE exporters inspect full technical telemetry, the downstream generative video engine receives purely natural prose without synthetic token noise.

---

## 5. Pydantic v2 Production Bible Core Schema

```python
"""
Master Production Bible (SSOT v2.38.0) Core Data Contracts.
Built with Pydantic v2.10+.
"""

import math
from enum import Enum
from typing import List, Optional, Dict
from pydantic import BaseModel, Field, field_validator, model_validator, AliasChoices

class DomainArchetype(str, Enum):
    AUTOMOTIVE_ROBOTICS = "automotive_robotics"
    CULINARY_ASMR = "culinary_asmr"
    LUXURY_FASHION = "luxury_fashion"
    KINETIC_ACTION = "kinetic_action"
    TECH_HARDWARE = "tech_hardware"
    ARCHITECTURAL_SANCTUARY = "architectural_sanctuary"

class RegimeType(str, Enum):
    REGIME_1_ATMOSPHERIC = "Regime 1: World-Knowledge & Atmospheric Flow"
    REGIME_2_KINETIC = "Regime 2: High-Kinetic & Precision Commercial"

class StorytellingMode(str, Enum):
    MODE_A_PARALLEL_CUT = "Mode A: Parallel Multi-Scene Cut (Montage)"
    MODE_B_CONTINUOUS_CHAIN = "Mode B: Continuous Scene Extension Chain (Oner)"

class AspectRatio(str, Enum):
    RATIO_16_9 = "16:9"
    RATIO_9_16 = "9:16"
    RATIO_1_1 = "1:1"
    RATIO_2_39_1 = "2.39:1"

def _assert_finite_float(v: float) -> float:
    if isinstance(v, bool) or not math.isfinite(float(v)):
        raise ValueError("Float field must be finite (NaN/Inf prohibited)")
    return float(v)

class CharacterWardrobe(BaseModel):
    character_id: str = Field(..., description="Unique ID, e.g. CHAR_MAYA")
    name: str = Field(..., description="Character name or subject identifier")
    silhouette: str = Field(..., description="Distinct physical build, height, hair, silhouette")
    wardrobe_polarity: str = Field(
        ..., 
        description="High-contrast clothing colors, textures, and accents designed to prevent multi-subject limb blend"
    )
    movement_signature: str = Field(..., description="Gait, velocity, posture, physical behavior")
    turnaround_prompt: Optional[str] = Field(None, description="Visual prompt for 3-angle turnaround sheet")
    turnaround_artifact_uri: Optional[str] = Field(None, description="Path to generated PNG turnaround")

class EnvironmentSpec(BaseModel):
    environment_id: str = Field(..., description="Unique ID, e.g. ENV_STOCKHOLM_LOFT")
    location_name: str
    spatial_architecture: str = Field(..., description="Room dimensions, depth planes, floor materials")
    lighting_setup: str = Field(..., description="Key light source, rim light, Kelvin color temperature, bounce")
    atmospheric_particles: str = Field(..., description="Air quality, dust motes, rain, mist, smoke, reflections")
    positive_invariants: List[str] = Field(
        ..., 
        description="List of physical laws and immutable fixtures that must never morph or disappear"
    )
    plate_prompt: Optional[str] = Field(None, description="Visual prompt for zero-character plate")
    plate_artifact_uri: Optional[str] = Field(None, description="Path to generated PNG environment plate")

class CameraRigSpec(BaseModel):
    rig_type: str = Field(..., description="Dolly track, Steadicam, Technocrane, Locked-off tripod, Handheld")
    focal_length_mm: int = Field(..., ge=1, description="e.g. 24, 35, 50, 85, 100")
    craft_profile: str = Field(
        ..., 
        description="CRAFT rule: Composition, Route, Action Anchor, Focus/Axis Invariant, Tone/Rig"
    )

class DiegeticSonicSpec(BaseModel):
    foley_cues: List[str] = Field(..., description="Tactile material sounds (snaps, footsteps, friction, clicks)")
    dialogue_lines: Optional[List[str]] = Field(default=[], description="Exact spoken dialogue with speaker attribution")
    room_acoustics: str = Field(..., description="Reverb decay, space dampening, environmental rumble")

class MasterBgmSpec(BaseModel):
    track_title: str
    genre_style: str = Field(..., description="e.g. Minimalist Neo-Classical ASMR, UK Garage, Cyberpunk Industrial")
    tempo_bpm: int = Field(..., ge=1)
    key_signature: str
    instrumentation: List[str]
    dynamic_arc: str = Field(..., description="Progression across runtime (Intro, Build, Climax, Outro)")
    lyria_prompt: str = Field(..., description="Ready-to-use text prompt for Lyria audio generation")

class NanoBananaReference(BaseModel):
    asset_id: str = Field(..., description="e.g. <image_1>, <image_2>, <image_3>")
    job_description: str = Field(..., description="The EXACT single job this reference performs ('One Job Per Reference')")
    exclusion_clause: str = Field(..., description="Explicitly forbidden visual traits to ignore from this reference")
    generation_prompt: str = Field(..., description="Prompt used to generate this reference sheet")
    artifact_uri: Optional[str] = Field(None, description="Local or cloud URI to saved reference image")

class ScenePromptSpec(BaseModel):
    scene_index: int = Field(..., ge=1, description="1-indexed scene number")
    timestamp_range: str = Field(..., description="e.g. '00:00-00:08' or '+10s extension'")
    scene_title: str
    regime: RegimeType
    action_beats: List[str] = Field(
        ..., 
        max_length=3, 
        description="Maximum 3 serialized cause-and-effect action beats for this 8-10s window"
    )
    kinetic_contact_chain: Optional[str] = Field(
        None, 
        description="Initiation -> Contact Point -> Force Transfer -> Environmental Evidence -> Recovery Stance"
    )
    omni_prose_prompt: str = Field(
        ..., 
        description="Continuous natural-language prose prompt ready to feed into Gemini Omni (NO markdown headers!)"
    )
    keyframe_concept_prompt: Optional[str] = Field(None, description="Visual prompt for First Frame ($t=0.0s$)")
    keyframe_artifact_uri: Optional[str] = Field(None, description="Path to generated PNG keyframe")

class MasterProductionBible(BaseModel):
    project_title: str
    logline: str
    creative_regime: RegimeType
    storytelling_mode: StorytellingMode
    aspect_ratio: AspectRatio
    total_runtime_seconds: int = Field(..., ge=1)
    domain_archetype: Optional[DomainArchetype] = None
    characters: List[CharacterWardrobe]
    environment: EnvironmentSpec
    camera_rig: CameraRigSpec
    sonic_blueprint: DiegeticSonicSpec
    master_bgm: MasterBgmSpec
    nano_banana_assets: List[NanoBananaReference] = Field(
        ..., 
        max_length=3, 
        description="Gemini Omni accepts a maximum ceiling of 3 image references"
    )
    scenes: List[ScenePromptSpec]

    @field_validator("nano_banana_assets")
    @classmethod
    def validate_reference_ceiling(cls, assets: List[NanoBananaReference]) -> List[NanoBananaReference]:
        if len(assets) > 3:
            raise ValueError(
                f"Reference ceiling exceeded: {len(assets)} image references provided. "
                "Gemini Omni enforces an architectural ceiling of at most 3 image references."
            )
        return assets

    @model_validator(mode="after")
    def validate_character_wardrobe_polarity(self) -> "MasterProductionBible":
        if len(self.characters) >= 2:
            polarities = [c.wardrobe_polarity.strip().lower() for c in self.characters if c.wardrobe_polarity]
            if len(polarities) < len(self.characters):
                raise ValueError("Every character MUST define an explicit wardrobe_polarity when 2+ characters are present.")
            if len(set(polarities)) < len(polarities):
                raise ValueError("Wardrobe polarity collision: Multiple characters have identical wardrobe descriptions.")
        return self
```

---

## 6. Strict Rules of the Production Bible

1. **Character Polarity Invariant**: When two or more characters appear in the same scene, they must have contrasting wardrobe colors and silhouettes (e.g., vibrant scarlet patent leather vs. matte dark charcoal with white stripes). Characters must never share similar clothing colors or loose silhouettes, preventing visual blending in video latent space.
2. **Environment Zero-Character Plate Invariant**: The environment plate prompt must describe an empty architectural space with zero humans, animals, or moving vehicles. This guarantees clean background conditioning without ghost figures.
3. **CRAFT Camera Telemetry Invariant**: The camera rig must explicitly state:
   - *Composition*: Starting frame size and angle.
   - *Route*: A single motivated trajectory or sequence (`first push-in, then hold`).
   - *Action Anchor*: Physical trigger initiating the move (e.g., an eyelid closing or a dowel locking).
   - *Focus/Axis Invariant*: Preservation of the 180-degree axis.
   - *Tone/Rig*: Real physical camera hardware emulation.
4. **Clean Prose Invariant**: All scene prompts within the bible must be formatted as continuous natural-language prose with zero internal markdown headers or bracketed syntax, prepared via `compile_clean_omni_prompt()`.
