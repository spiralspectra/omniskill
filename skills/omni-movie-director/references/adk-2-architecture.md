# ADK 2.0 Technical Architecture & Multi-Agent DAG Reference (`v2.38.0`)

This reference details the production implementation of the `omni-movie-director` multi-agent pipeline using **Google Agent Development Kit 2.0 (`google-adk>=2.13.0`)**, the **Unified Gen AI SDK (`google-genai>=2.33.0`)**, and the 2026 DeepMind model matrix.

---

## 1. System Topology Overview (`v2.38.0`)

The architecture decomposes cinematic production into specialized autonomous agents executing as a composite agent tree (`SequentialAgent` + `ParallelAgent`) and declarative workflow graph (`google.adk.workflow.Workflow`), governed end-to-end by the autonomous Product Council:

```
[User Creative Brief / Brand PDF / Script / URL]
                     │
                     ▼
       ┌───────────────────────────┐
       │   IntakeAndResearchAgent  │  (Domain archetypes, web grounding, brief extraction)
       └─────────────┬─────────────┘
                     ▼
       ┌───────────────────────────┐
       │   CreativeDirectorAgent   │  (gemini-4-argon: Formulates MasterProductionBible SSOT)
       └─────────────┬─────────────┘
                     ▼
       ┌───────────────────────────┐
       │   VisualStoryboardAgent   │  (gemini-3-pro-image: Character/environment/keyframe plates)
       └─────────────┬─────────────┘
                     ▼
  ═════════════════════════════════════════════════════════════════════
  ParallelScenePromptAgent (Parallel fan-out on gemini-3.8-flash)
  ┌───────────────────┬───────────────────┬───────────────────────────┐
  │ ScenePromptAgent_0│ ScenePromptAgent_1│ ... ScenePromptAgent_N    │
  │ (CRAFT camera)    │ (Action beats)    │ (Kinetic contact chains)  │
  └─────────┬─────────┴─────────┬─────────┴───────────┬───────────────┘
            │                   │                     │
            └───────────────────┼─────────────────────┘
                                ▼
                    ┌───────────────────────┐
                    │   BGMComposerAgent    │  (Tempo, key, stems, Lyria prompts)
                    └───────────┬───────────┘
                                ▼
                    ┌───────────────────────┐
                    │   PromptAuditorAgent  │  (7-Point Omni Standard, self-healing loop)
                    └───────────┬───────────┘
  ═════════════════════════════════════════════════════════════════════
                                │
                                ▼
                 [render_video == True?]
                 ├── No (Dry-run default) ──┐
                 └── Yes (Live API) ──► ┌───┴─────────────────────────────┐
                                        │ OptionalOmniVideoRenderAgent    │
                                        │ (gemini-omni-1.1-flash-preview) │
                                        └─────────────┬───────────────────┘
                                                      ▼
                                       ┌─────────────────────────────┐
                                       │ StoryboardHTMLCompilerAgent │
                                       │ (Dark-Room Cinema Animatic, │
                                       │  SMPTE HUD, 23-pair OTIO)   │
                                       └──────────────┬──────────────┘
                                                      │
                                                      ▼
  ═════════════════════════════════════════════════════════════════════
  Autonomous Governance & Daily Innovation Board
  ┌───────────────────────────┐         ┌─────────────────────────────┐
  │    ProductManagerAgent    │ ──────► │  ProductCouncilOrchestrator │
  │ (Senior PM feature specs) │         │ (FDE, Agent, Strat, UX: >=90)│
  └───────────────────────────┘         └─────────────────────────────┘
  ═════════════════════════════════════════════════════════════════════
```

### 1.1 Complete Agent Roster (`v2.38.0`)

| Agent Class | Pipeline Role | Primary Model | Responsibilities |
| :--- | :--- | :--- | :--- |
| `IntakeAndResearchAgent` | Brief Ingestion & Research | `gemini-3.8-flash` | Interrogation questions, domain classification, commercial archetypes, Google Search grounding. |
| `CreativeDirectorAgent` | Lead Filmmaker & Architect | `gemini-4-argon` | Synthesizes immutable `MasterProductionBible` SSOT, 3-tier visual contracts, and regime rules. |
| `VisualStoryboardAgent` | Visual Concept & Turnarounds | `gemini-3-pro-image` | Generates 3-angle character turnarounds, zero-character plates, and keyframes (Nano Banana SVG/PNG). |
| `ParallelScenePromptAgent` | Parallel Fan-Out Dispatcher | Host Runtime | Dispatches and joins parallel scene prompt worker subagents across CPU/async pools. |
| `ScenePromptAgent` | Scene Prose Authoring | `gemini-3.8-flash` | Generates CRAFT camera telemetry, action beats, and kinetic chains per scene. |
| `BGMComposerAgent` | Sonic Architecture & Music | `gemini-3.8-flash` | Authors dynamic musical cues, tempo, key signature, stems, and Lyria prompts. |
| `PromptAuditorAgent` | Quality Control & Healing | `gemini-3.8-flash` | Audits against the 7-Point Omni Standard; converges prompts to score $\ge 90/100$. |
| `OptionalOmniVideoRenderAgent` | Multimodal Video Engine | `gemini-omni-1.1-flash-preview` | Offline simulation by default; live 720p/1080p generation with 48kHz audio when requested. |
| `StoryboardHTMLCompilerAgent` | Timeline & NLE Packaging | Host Runtime | Compiles dark-room cinema animatics, SMPTE scrubbers, Closed Captions, OTIO/EDL, and BagIt vault. |
| `ProductManagerAgent` | Senior Product Manager | `gemini-4-argon` | Daily codebase inspection, gap analysis, and specification of PM capabilities. |
| `ProductCouncilOrchestrator` | Multi-Persona Governance | Council Board | 4-persona evaluation board (`council-fde`, `council-agent-engineer`, `council-strategist`, `council-ux-designer`). |

---

## 2. Strict 2026 Model Matrix Law

In accordance with DeepMind 2026 architectural directives, legacy models are strictly prohibited across all code, configuration, prompts, and tests:

| Pipeline Role | Model Identifier | Config Constant | Mandatory Responsibilities |
| :--- | :--- | :--- | :--- |
| **Lead Creative Director** | `gemini-4-argon` | `DIRECTOR_MODEL` | Pydantic schema synthesis, narrative coherence, spatial continuity, PM inspection. |
| **Fast Workhorse Fan-Out** | `gemini-3.8-flash` | `FAST_MODEL` | High-throughput scene prompt authoring, BGM scoring, prompt auditing, and self-healing loops. |
| **Visual Concept & Continuity** | `gemini-3-pro-image` | `IMAGE_MODEL` | **Runtime default enforced by `AGENTS.md`**. Character sheets, environment plates, keyframes. |
| **Video & Multimodal Audio** | `gemini-omni-1.1-flash-preview` | `VIDEO_MODEL` / `OMNI_VIDEO_MODEL` | 720p/1080p video, 48kHz synced audio, 3-reference conditioning, Mode B extensions. |

---

## 3. ADK 2.0 Multi-Agent Pipeline Implementation

```python
"""
Composite Agent Tree Topology using ADK 2.0 SequentialAgent and ParallelAgent (v2.38.0).
"""

from google.adk.agents import SequentialAgent, ParallelAgent
from omni_director.config import get_settings
from omni_director.agents import (
    IntakeAndResearchAgent,
    CreativeDirectorAgent,
    VisualStoryboardAgent,
    ParallelScenePromptAgent,
    ScenePromptAgent,
    BGMComposerAgent,
    PromptAuditorAgent,
    OptionalOmniVideoRenderAgent,
    StoryboardHTMLCompilerAgent,
    ProductManagerAgent,
    ProductCouncilOrchestrator,
)

settings = get_settings()

def build_omni_director_agent(target_scenes: int = 4, render_video: bool = False) -> SequentialAgent:
    """Constructs the complete v2.38.0 multi-agent production tree."""
    
    # 1. Parallel Scene Prompt Fan-Out Sub-Agents
    prompt_subagents = [
        ScenePromptAgent(
            name=f"scene_prompt_agent_{i}",
            scene_index=i,
            model_name=settings.FAST_MODEL
        )
        for i in range(target_scenes)
    ]
    
    # 2. Parallel Scene Generation & Sound Specialist Group
    prompt_and_sound_group = ParallelAgent(
        name="prompt_and_sound_fanout",
        agents=[*prompt_subagents, BGMComposerAgent(name="bgm_composer", model_name=settings.FAST_MODEL)],
        description="Parallel synthesis of Gemini Omni scene prompts and master BGM score."
    )
    
    # 3. Master Sequential Pipeline
    pipeline_steps = [
        IntakeAndResearchAgent(name="intake_and_research", model_name=settings.FAST_MODEL),
        CreativeDirectorAgent(name="creative_director", model_name=settings.DIRECTOR_MODEL),
        VisualStoryboardAgent(name="visual_storyboard_artist", model_name=settings.IMAGE_MODEL),
        prompt_and_sound_group,
        PromptAuditorAgent(name="prompt_auditor", model_name=settings.FAST_MODEL),
    ]
    
    if render_video:
        pipeline_steps.append(
            OptionalOmniVideoRenderAgent(
                name="omni_video_renderer",
                model_name=settings.OMNI_VIDEO_MODEL
            )
        )
        
    pipeline_steps.append(
        StoryboardHTMLCompilerAgent(name="storyboard_compiler")
    )
    
    return SequentialAgent(
        name="omni_movie_director_root",
        agents=pipeline_steps,
        description="End-to-end v2.38.0 multi-agent AI commercial and film production pipeline."
    )
```

---

## 4. Deterministic Hydration & 35-Pair OTIO Reconciliation Backbone

In `v2.38.0`, cross-department synchronization is enforced deterministically by the **35-Pair OTIO Reconciliation Engine** (`omni_director/tools/otio_coherence.py`), verifying bidirectional mathematical and spatial coherence across all production manifests:

### 4.1 The 35 Coherence Check Pairs (`CHK-01` .. `CHK-35`)

| Check ID | Department Pair | Invariant Enforced |
| :--- | :--- | :--- |
| `CHK-01-OPTICS-DOF` | Camera Rig vs. Optical DoF | Hyperfocal distance, circle of confusion (CoC), and f-stop depth alignment. |
| `CHK-02-KELVIN-BLOCKING` | Lighting Setup vs. Blocking Floorplan | Key light Kelvin balance vs. actor eye-line and 180-degree axis position. |
| `CHK-03-AUDIO-SPOTTING` | Foley Cues vs. J-Cut/L-Cut Spotting | Audio cue SMPTE lead-in / tail alignment across cut boundaries. |
| `CHK-04-REFRAME-GRAPHICS` | Social Reframe vs. Motion Graphics | Safe-title margins for 9:16 vertical, 1:1 square, and 16:9 cinema canvases. |
| `CHK-05-MODEB-ECONOMICS` | Storytelling Mode vs. Render Economics | 40-second ceiling lock and step-token credit allocation in Mode B continuous chains. |
| `CHK-06-AICP-COMPUTE` | AICP Production Bid vs. Compute Budget | Line-item compute cost reconciliation against agency target bids. |
| `CHK-07-C2PA-SAFETY` | C2PA Provenance vs. Physical Risk JSA | Cryptographic talent likeness consent vs. physical on-set safety clearance. |
| `CHK-08-VFX-TURNOVER-PLATES` | VFX Shot Turnover vs. Editorial AICP | Handle-pull frames (8-frame handles), ALE metadata, and plate turnovers. |
| `CHK-09-INSURANCE-WRAP-VARIANCE` | Insurance Wrap vs. Risk Budget | COI insurance binders, union fringe percentages, and wrap contingency variance. |
| `CHK-10-EDITORIAL-CONFORM-TIMECODE` | Editorial Conform vs. QC Timecode | FFOA (01:00:00:00) SMPTE timecode lock, VAST 4.2 ad tag synchronization. |
| `CHK-11-BRAND-GUARDRAIL-PATCH-SYNC` | Brand Guardrails vs. Revision Patches | CIELAB $\Delta E < 2.0$ color lock, negative brand prompt exclusion synchronization. |
| `CHK-12-DCO-MATRIX-RENDER-RIGHTS` | DCO Creative Matrix vs. Render Rights | Multi-market variant matrix alignment with talent and music licensing rights. |
| `CHK-13-AUDIO-TURNOVER-EDITORIAL-CONFORM` | Audio AAF Turnover vs. Editorial Conform | 48kHz 24-bit BWF stem handles, picture-lock re-conform EDL match. |
| `CHK-14-EQUIPMENT-RENTAL-BUDGET-COI` | Camera/G&E Rental vs. Budget COI | Prep-house checkout gear list reconciliation with insurance floater limits. |
| `CHK-15-CASTING-HMU-DCO-TURNAROUND` | Casting/HMU Roster vs. DCO Turnarounds | SAG-AFTRA session ledger alignment with character turnaround sheet variants. |
| `CHK-16-TEMPORAL-IDENTITY-RENDER-ECONOMICS` | Temporal Identity vs. Render Economics | Face-anchor feature embeddings and seed locks across high-take budgets. |
| `CHK-17-CREW-PAYROLL-AICP-SAFETY` | Crew Payroll vs. Safety JSA | Union deal memos, designated safety officer, and walkie/IFB channel matrices. |
| `CHK-18-PACKSHOT-SCALE-LIGHTING` | Hero Product Packshot vs. USD Pre-Vis | SKU millimeter scale, label OCR legibility, and PBR shader energy conservation. |
| `CHK-19-FINANCE-ENCUMBRANCE-TAX` | Production Finance vs. Tax Rebates | 50/25/25 cashflow milestones, PO encumbrance tracking, qualified state tax credits. |
| `CHK-20-STUNT-SFX-SAFETY-COI` | Stunt Rigging vs. Safety & COI | ANSI E1.47 WLL safety factors ($\ge 5.0$), pyro blast radius, and hazard insurance. |
| `CHK-21-ATTENTION-SALIENCY-PACKSHOT-REFRAME` | Attention Saliency vs. Packshot Reframe | ABCD 5-second hook retention, foveal gaze heatmap, and 9:16 safe-zone center-lock. |
| `CHK-22-STORYBOARD-LAYERS-VFX-PACKSHOT` | Storyboard Layers vs. VFX & Packshot | Monotonic 5-plane Z-depth parallax, alpha matte integrity ($\ge 85.0$), halo ($\le 2.5\%$), and `<= 3` video anchor distillation. |
| `CHK-23-POST-CPM-FINISHING-AIRDATE` | Post-Production CPM vs. Finishing & Air-Date | 12-milestone acyclic finishing DAG, 0-slack critical path, $\ge 24\text{h}$ air-date buffer, and AICP post budget ceiling. |
| `CHK-24-PICTURE-CAR-STUNT-SPACING` | Picture Car vs. Stunt Spacing | Precision vehicle braking distance, minimum stunt buffer, and speed locks. |
| `CHK-25-VOLUMETRIC-SCAN-VFX-MATCHMOVE` | Volumetric Scan vs. VFX Matchmove | Lidar registration error ($\le 1.5\text{mm}$), NeRF bounding box, and tracking markers. |
| `CHK-26-UNDERWATER-MARINE-SAFETY` | Underwater Marine vs. Safety Logistics | ISO 24801 dive plan, nitrox deco limits, water turbidity, and safety divers. |
| `CHK-27-METEOROLOGY-SOLAR-LIGHTING` | Meteorology vs. Location Scout Solar | Solar azimuth/elevation, wet-bulb temp, lightning standoff, and golden hour windows. |
| `CHK-28-RF-SPECTRUM-COMMS-GENLOCK` | RF Spectrum vs. Comms & Genlock | 470-698 MHz UHF intermod-free frequencies, SMPTE 2059-2 PTP sync, and IFB isolation. |
| `CHK-29-MOCAP-VOLUME-DIGITAL-DOUBLE-SYNC` | MoCap Volume vs. Digital Double Sync | Optical tracking residual ($\le 0.5\text{mm}$), skeleton latency ($\le 8\text{ms}$), and genlock phase. |
| `CHK-30-HIGH-SPEED-LIGHTING-OFFLOAD` | High-Speed Phantom vs. Lighting Offload | Flicker-free ballast frequency ($\ge 100\text{kHz}$), RAW NVMe offload rate, and buffer clearance. |
| `CHK-31-VIDEO-VILLAGE-GENLOCK-HDR` | Video Village vs. Genlock HDR | Calibrated HDR reference monitor nit target, 12G-SDI loop-through, and SMPTE ST 2084 EOTF. |
| `CHK-32-GRIP-CRANE-METEO-STAGE` | Grip Crane vs. Meteo & Stage Load | Dynamic point load rating, wind-speed derating ($\le 20\text{mph}$), and counterweight margins. |
| `CHK-33-SCENIC-HVAC-POWER-SAFETY` | Scenic Construction vs. Power HVAC Safety | Structural flame cert, generator load balance ($\le 80\%$), HVAC NC-25 noise criteria, and fire-lane clearance. |
| `CHK-34-PRODUCTION-SOUND-ACOUSTICS-HVAC-RF` | Production Sound vs. Acoustics HVAC RF | Room acoustics ($RT_{60} \le 0.35\text{s}$), critical distance ($D_c$), boom/lav comb-filter phase, and BWF iXML sound reports. |
| `CHK-35-CONTENT-SECURITY-TPN-CREW-VIDEO-C2PA` | Content Security vs. TPN Crew Video C2PA | MPA TPN physical/digital perimeter, forensic watermarking, prototype embargo lock, and C2PA provenance audit. |

### 4.2 290 BagIt-Sealed Artifacts & 296 Zero-Leak Telemetry Keys

- **290 Registered Production Artifacts**: Every production run packages the complete NLE, grading, audio, VFX, storyboard-layer, post-CPM, and legal suite into an **RFC 8493 BagIt Archive Vault** (`data/`, `manifest-sha256.txt`, `tagmanifest-sha256.txt`, `bag-info.txt`).
- **296 Zero-Leak Telemetry Keys**: Runtime telemetry tracks 296 strictly sanitized `SAFE_KEYS` with automated secret-redaction filters (`AIzaSy...`, `ghp_...`, Bearer tokens), guaranteeing zero credential leakage in telemetry manifests, CI logs, or daily council reports.

---

## 5. Nano Banana (`gemini-3-pro-image`) Two-Tier Layered Pre-Vis Architecture (`PM-FEAT-063`)

In generative filmmaking, generating video directly from raw text leads to identity drift, wardrobe morphing, and lighting flicker. The system enforces a **Two-Tier Pre-Vis Architecture**:

```
[Tier 1: Look-Dev Studio] (Up to 14 Refs — Nano Banana Pro / gemini-3-pro-image)
- Multi-angle CADs, pantone swatches, casting headshots, lighting boards
- Shipped PM-FEAT-063 layered pre-vis capabilities:
  * Automated 5-Plane Z-Depth & 4-Layer Decomposition (Background, Subject, Graphic, Text)
  * Occluded-pixel inpainting for pristine zero-character clean plates (<image_2>)
  * Native RGBA alpha-transparent cutouts (hair/edge preservation, alpha >= 85.0, halo <= 2.5%)
  * Layered editable SVG with live text & scene-aware shadows/reflections
  * Exact HEX-code recoloring (#RRGGBB) & named-font typography
  * Native 1K/2K/4K generation with built-in 4K/8K upscaling
  * Cryptographic SynthID + C2PA provenance tracking
                            │
                            ▼ (Distillation)
[Tier 2: Video Conditioning] (Strict <= 3 Anchors — Gemini Omni 1.1 Ceiling)
- <image_1>: Subject / SKU Turnaround (Identity, wardrobe polarity, CAD geometry)
- <image_2>: Master Environment Plate (Empty space, Kelvin temperature, bounce)
- <image_3>: Scene Opening Keyframe (t = 0.0s framing, posture, focal anchor)
```

> [!IMPORTANT]
> **Constitutional Runtime Law**: `IMAGE_MODEL = "gemini-3-pro-image"` (**Nano Banana Pro**) is the strict `AGENTS.md`-enforced runtime model for all automated test runs, CLI production commands, doctor checks, and the shipped Multi-Layer Storyboard Decomposition, Alpha-Cutout Matte Masks & Editable-SVG Parallax Engine (`PM-FEAT-063`).

---

## 6. Artifact Persistence Architecture (`LocalDiskArtifactService`)

To eliminate context pollution from multi-megabyte image payloads:
1. `VisualStoryboardAgent` writes generated plates, turnaround sheets, and SVG/PNG keyframes directly to filesystem storage via `LocalDiskArtifactService`.
2. Only lightweight file paths or URIs are persisted in the `MasterProductionBible` state contracts (`turnaround_artifact_uri`, `plate_artifact_uri`, `keyframe_artifact_uri`).
3. Downstream agents (`OptionalOmniVideoRenderAgent`, `StoryboardHTMLCompilerAgent`) stream visual assets directly from disk or cloud storage buckets.
