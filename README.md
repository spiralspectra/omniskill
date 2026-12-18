# Omni Movie Director v2.40.0 (`omni-movie-director`)

> **Autonomous ADK 2.0 Multi-Agent Cinematic Production Suite for Gemini Omni 1.1**  
> *Target Repository*: [https://github.com/spiralspectra/omniskill](https://github.com/spiralspectra/omniskill)  
> *Frameworks*: Google Agent Development Kit 2.0 (`google.adk`), Google Gen AI SDK (`google-genai`), Pydantic v2

---

## 1. Executive Overview & v2.40.0 Evolution

**Omni Movie Director v2.40.0** is an industrial-grade **ADK 2.0 multi-agent cinematic production system** orchestrating the **2026 Gemini Model Matrix**. It synthesizes full-length cinematic treatments, visual continuity bibles, synchronized diegetic audio specifications, **80 shipped PM capabilities** spanning pre-production, spatial staging, on-set continuity, post-production, BLA legal clearance, power/DMX & carbon telemetry, VFX turnover, insurance/wrap, editorial conform & VAST 4.2 trafficking, brand-safety revision patch, DCO campaign matrix, Pro Tools AAF audio turnover, G&E equipment rental & truck-pack logistics, casting/HMU & SAG-AFTRA residual ledger, temporal identity lock & drift QA, below-the-line crew payroll & walkie/IFB comms, hero product packshot geometry lock & PBR look-dev, commercial cash-flow 50/25/25 billing & tax-incentive rebate, stunt rigging & practical SFX physics, pre-flight creative attention & visual saliency, multi-layer storyboard decomposition, post-production CPM finishing schedule, picture car fleet & convoy ITC, volumetric LiDAR & photogrammetry digital doubles, underwater cinematography & marine logistics, meteorological tracking & magic-hour forecasting, production RF spectrum coordination & master clock genlock sync, motion capture optical volume calibration & skeletal retargeting, high-speed tabletop & macro cinematography, DIT live-grade video village & SDI/ST 2110 signal routing, precision grip, technocrane, dolly track & stabilized remote head structural physics, scenic construction, platform/flat engineering, NFPA 701 fire-marshal & stage HVAC thermal-acoustic deliverables, production sound mixing, room acoustics ($RT_{60}$, $D_c$), boom/lav comb-filter physics & BWF iXML sound-roll reports, MPA TPN content security, forensic invisible watermarking, prototype physical embargo chain-of-custody & optical sightline perimeter deliverables, Set Medic & Occupational Physiology (`PM-FEAT-077`), OpenColorIO OCIO v2.4 / ACES 2.0 Pipeline (`PM-FEAT-078`), **Production Transportation, Fleet Axle/DOT Bridge Weight, FMCSA HOS & Basecamp Swept-Path Logistics** (`PM-FEAT-079`, `.geojson`), and **Camera Exposure, Incident Photometry, Optical ND/IR-Cut Stack, EMVA 1288 SNR & Pan-Judder Physics** (`PM-FEAT-080`), verified across **39 OTIO coherence checks (`CHK-01`..`CHK-39`)**, **306 RFC 8493 BagIt-sealed artifacts** (including `.geojson` & `.ocio`), **328 zero-leak telemetry `SAFE_KEYS`**, **105 CLI optional-subsystem spec artifacts**, **24 doctor version metadata sources**, and a **5-Department Dark-Room Cinema Animatic HUD** (77 Command Palette commands, SMPTE 24fps accuracy) from raw creative briefs.

### Key Architectural Pillars in v2.40.0
- **Single Source of Truth (`MasterProductionBible`)**: Sealed once by the Lead Creative Director (`CreativeDirectorAgent`) and enforced immutably across every downstream agent and exporter.
- **Autonomous Product Council (`ProductCouncilOrchestrator`)**: Senior Product Manager (`ProductManagerAgent`) plus a four-persona governance board (`council-fde`, `council-agent-engineer`, `council-strategist`, `council-ux-designer`) scoring production bundles against a 100-point rubric (`>= 88.0` pass threshold, `>= 90.0` showcase standard).
- **FDE Preflight Doctor (`run_doctor`)**: Deep diagnostic validation verifying Python `>=3.11`, package dependencies, strict 2026 Model Matrix compliance, `artifact_telemetry_parity` (`306` BagIt artifacts / `328` `SAFE_KEYS` / `105` CLI spec artifacts), dynamically discovered `version_metadata_parity` (`24` sources), and output directory permissions prior to pipeline execution.
- **Zero-Leak Runtime Telemetry & SHA-256 Verification (`RuntimeTelemetry`)**: Automatic `SECRET_PATTERN` / `SENSITIVE_KEY_TERMS` redaction with `328` `SAFE_KEYS` preservation and symlink-hardened SHA-256 checksum sealing across all `306` registered production artifacts (`omni verify-bundle`, including `.geojson` RFC 7946 fleet routes and `.ocio` OpenColorIO YAML configs).
- **Self-Healing Prompt Loop (`heal_omni_scene_prompt`)**: Automatically repairs prompts violating the 7-Point Gemini Omni standard across up to 3 iterative passes.
- **6 Commercial Domain Archetypes (`classify_brief_domain`)**: Deterministic domain routing (`automotive_robotics`, `culinary_asmr`, `luxury_fashion`, `kinetic_action`, `tech_hardware`, `architectural_sanctuary`).
- **5-Department Dark-Room Cinema HTML5 Animatic HUD**: Interactive 24fps animatic monitor featuring 5 collapsible WCAG 2.2 AA departmental toolbars (`Camera & Blocking`, `Color & VFX`, `Audio`, `Prep & Budget`, `Delivery, QC & Review`), SMPTE timecode (`HH:MM:SS:FF`), timeline scrubber, dynamic beat rows, prompt audit drawers, and one-click Bible JSON export.
- **Zero-Credit Offline Dry-Run**: Built-in Nano Banana SVG vector plate synthesis and Gemini Omni simulation for instant local validation without consuming API credits (`--render-video` required for live video generation).

---

## 2. Mandatory 2026 Model Matrix

Per DeepMind 2026 architectural directives, legacy models are strictly deprecated and rejected at runtime by `omni_director.config.validate_model_identifier()` and `omni_director.doctor.run_doctor()`.

| Pipeline Stage | Model Identifier | Environment Variable | Role & Responsibility |
|---|---|---|---|
| **Lead Creative Director** | `gemini-4-argon` | `DIRECTOR_MODEL` | Narrative architecture, Pydantic Master Production Bible synthesis, spatial geography, and shot distribution. |
| **Fast Workhorse** | `gemini-3.8-flash` | `FAST_MODEL` | High-throughput parallel fan-out, CRAFT camera formatting, 1.0x speed lock, and foley cue generation. |
| **Concept Art & Continuity** | `gemini-3-pro-image` (Nano Banana Pro) | `IMAGE_MODEL` | Generates 3 visual anchor plates: Character Turnaround, Master Architectural Environment Plate, and Scene Keyframes. |
| **Video & Multimodal Audio Engine** | `gemini-omni-1.1-flash-preview` | `VIDEO_MODEL` | 720p/24fps video generation with native synchronized diegetic audio, multimodal reference binding, and sequential `previous_interaction_id` chaining. |

---

## 3. ADK 2.0 Multi-Agent Pipeline & Council Architecture

<p align="center">
  <img src="docs/assets/architecture_diagram.svg" alt="Omni Movie Director Multi-Agent Architecture (Nano Banana Pro)" width="100%">
</p>

<details>
<summary><b>Click to view Mermaid Architecture Flowchart</b></summary>

```mermaid
flowchart TD
    User["User Brief / Golden Preset / Bible JSON"] --> Doctor["Preflight Doctor<br><i>run_doctor()</i>"]
    Doctor --> Intake["Stage 1: Intake & Research Agent<br><i>classify_brief_domain()</i>"]
    Intake --> Director["Stage 2: Creative Director Agent<br><i>gemini-4-argon (SSOT)</i>"]

    subgraph SSoT ["Single Source of Truth"]
        Director --> Bible[("MasterProductionBible<br>• Regime 1/2 Lock<br>• 3-Tier Visual Anchors<br>• Scene Slices<br>• BGM Directive")]
    end

    Bible --> Visuals["Stage 3: Visual Storyboard Agent<br><i>gemini-3-pro-image (Nano Banana)</i>"]
    Visuals --> Plates[("Visual Continuity Plates<br>• Turnaround Anchor<br>• Environment Anchor<br>• Scene Keyframes")]

    Plates --> FanOut{"Stage 4: Parallel Fan-Out"}

    subgraph ParallelFanOut ["Parallel Fan-Out (gemini-3.8-flash)"]
        FanOut --> S1["ScenePromptAgent 1<br>(CRAFT + 1.0x Lock)"]
        FanOut --> S2["ScenePromptAgent 2<br>(5-Stage Contact Chain)"]
        FanOut --> S3["ScenePromptAgent 3<br>(Diegetic Foley)"]
        FanOut --> S4["ScenePromptAgent 4<br>(Boundary Lock)"]
        FanOut --> BGM["BGMComposerAgent<br>(Lyria Prompt & Stems)"]
    end

    S1 & S2 & S3 & S4 --> Auditor["Stage 5: 7-Point Prompt Auditor & Healer<br><i>heal_omni_scene_prompt(max_attempts=3)</i>"]
    Auditor --> VideoGate{"Live Render Enabled?"}

    VideoGate -- Yes --> OmniEngine["Stage 6: Gemini Omni Video Engine<br><i>gemini-omni-1.1-flash-preview</i>"]
    VideoGate -- No / Dry-Run --> SimEngine["Stage 6: Zero-Credit Simulation<br><i>SVG Visuals & Mock Containers</i>"]

    OmniEngine & SimEngine & BGM --> Compiler["Stage 7: Storyboard HTML Compiler Agent<br><i>5-Dept Dark-Room Cinema HTML5 & JSON Bundle</i>"]
    Compiler --> Bundle[("ProductionBundle<br>• storyboard_preview.html<br>• production_bundle.json<br>• telemetry.json (SHA-256)")]

    Bundle --> Council["Stage 8: Autonomous Product Council<br><i>ProductCouncilOrchestrator (100 pts)</i>"]
```

</details>

---

## 4. The 7-Point Prompting Standards & Self-Healing Loop

Every generated scene prompt must pass the 7-Point Prompt Auditor (`omni_director/tools/prompt_auditor.py`) with a score `>= 90 / 100`:

1. **Rule 1: Clean Natural Prose Formatting**: Zero internal markdown headings (`#`, `##`, `###`) or HTML headings (`<h1>`–`<h6>`) inside the prompt.
2. **Rule 2: Max 3 Serialized Action Beats per 10s Window**: Prevents temporal rushing, morphing limbs, and hallucinated physics.
3. **Rule 3: Regime 2 Kinetic Constraints**: Enforces explicit `"1.0x"` or `"real-time"` speed locks and the 5-stage Kinetic Contact Chain:
   $$\text{Initiation} \longrightarrow \text{Contact Point} \longrightarrow \text{Force Transfer} \longrightarrow \text{Environmental Evidence} \longrightarrow \text{Recovery Stance}$$
4. **Rule 4: CRAFT Kinetic Camera Grammar**: Explicit specifications for Camera model, Rig motion, Angle, Framing, Track vector, and departmental CRAFT telemetry tokens.
5. **Rule 5: 3-Image Reference Ceiling**: At most 3 Nano Banana references (`<image_1>`, `<image_2>`, `<image_3>`) per call, each bounded by the "One Job" contract.
6. **Rule 6: Synchronized Diegetic Audio & Foley**: Surface friction, material impacts, room resonance, and dialogue cues embedded natively.
7. **Rule 7: Mode B Extension Continuity**: Continuous +10s extensions must assert unbroken camera momentum (`"One continuous shot, no jump cuts"`).

---

## 5. 6 Commercial Domain Archetypes (`classify_brief_domain`)

| Domain Archetype | Dominant Visual Language | Sonic Profile | Typical Regime |
|---|---|---|---|
| `automotive_robotics` | High-precision robotic welding, carbon fiber, telemetry | Industrial hydraulic whirs, pneumatic snaps | Regime 2 (Kinetic) |
| `culinary_asmr` | Micro-textures, sizzles, caramelization, knife cuts | Tactile friction, crisp crunch, sizzle foley | Regime 2 (Precision) |
| `luxury_fashion` | Haute couture fabrics, architectural lighting, models | Minimalist ambient drone, high-tempo chic BGM | Regime 2 (Kinetic) |
| `kinetic_action` | High-velocity momentum, rapid tracking, debris | Sub-bass impacts, aerodynamic wind rush | Regime 2 (Kinetic) |
| `tech_hardware` | CNC anodized aluminum, microchip macro, cleanrooms | Subtle electrical hum, precision haptic clicks | Regime 2 (Precision) |
| `architectural_sanctuary` | Brutalist concrete, light shafts, serene acoustics | Environmental reverb, warm natural ambience | Regime 1 / 2 |

---

## 6. Production Engineering Suite (`PM-FEAT-001` through `PM-FEAT-080`)

| ID | Feature Suite | Tool Module | Key Artifacts & Capabilities |
|---|---|---|---|
| `PM-FEAT-001` | **NLE Timeline & Production Export** | `tools/nle_export.py` | `timeline.edl` (CMX 3600), `sequence.fcpxml` (v1.10), `shot_list.csv`, `call_sheet.md` |
| `PM-FEAT-002` | **SMPTE Dialogue Pacing & Captions** | `tools/dialogue.py` | 2.5 WPS guardrail, `subtitles.srt`, `subtitles.vtt`, CC HUD `[C]` |
| `PM-FEAT-003` | **Multi-Cam Coverage & Deltas** | `tools/coverage.py` | A/B/C coverage variants (24mm/50mm/100mm) & Turn 2–4 edit deltas |
| `PM-FEAT-004` | **ASC CDL Color Science** | `tools/color_grade.py` | `production_grade.cdl`, EDL `*ASC_SOP` / `*ASC_SAT`, SVG filter grading |
| `PM-FEAT-005` | **Dynamic Speed Ramping & Shutter** | `tools/speed_ramp.py` | FCPXML `<timeMap>` curves, 90°/180°/360° shutter grammar, scrubber velocity track |
| `PM-FEAT-006` | **4-Stem Audio Mixer & Metering** | `tools/audio_mixer.py` | `audio_stems_manifest.json`, EBU R128 / ATSC A/85 metering, Audio Mixer `[M]` |
| `PM-FEAT-007` | **Optical Lens & Sensor Framing** | `tools/optical_lens.py` | `lens_package.csv`, trigonometric FOV & hyperfocal math, Viewfinder `[V]` |
| `PM-FEAT-008` | **Virtual Production LED & DMX** | `tools/virtual_production.py` | `vp_stage_spec.json`, `ndisplay_stage_manifest.json`, `dmx_patch.csv`, VP Stage `[P]` |
| `PM-FEAT-009` | **Kinetic MoCo & 6-DOF Kinematics** | `tools/moco_kinematics.py` | `moco_track.json`, `moco_track.csv`, `moco_camera.fbx`, MoCo HUD `[K]` |
| `PM-FEAT-010` | **Volumetric Lighting & Gaffer Rig** | `tools/lighting_rig.py` | `lighting_plot.json`, `gaffer_callsheet.csv`, Key:Fill & CCT physics, Gaffer `[G]` |
| `PM-FEAT-011` | **Optical DoF & 1st AC Focus Puller** | `tools/dof_simulator.py` | `dof_chart.json`, `focus_puller_cue_sheet.csv`, bokeh & rack-focus HUD `[F]` |
| `PM-FEAT-012` | **DIT 3D LUT (`.cube`) & Continuity** | `tools/dit_lut.py` | `production_look.cube`, `dit_cart_manifest.json`, delta-E audit, LUT HUD `[L]` |
| `PM-FEAT-013` | **Spatial Audio & Binaural Soundfield** | `tools/spatial_audio.py` | `spatial_audio_adm.json`, `ambisonic_b_format.csv`, `webaudio_spatial_config.json`, Spatial HUD `[S]` |
| `PM-FEAT-014` | **Multi-Pass VFX & Cryptomatte** | `tools/vfx_compositor.py` | `openexr_channels.json`, `cryptomatte_manifest.json`, `nuke_composite.nk`, VFX HUD `[X]` |
| `PM-FEAT-015` | **HDR10 / HLG Color Volume** | `tools/hdr_signal.py` | `hdr10_metadata.json`, `hlg_broadcast.xml`, `resolve_hdr_rcm.xml`, HDR HUD `[H]` |
| `PM-FEAT-016` | **1st AD Stripboard & DOOD Scheduler** | `tools/stripboard_scheduler.py` | `movie_magic_schedule.xml`, `stripboard_schedule.csv`, `dood_matrix.csv`, Stripboard `[B]` |
| `PM-FEAT-017` | **Physical Film Stock Emulation** | `tools/film_emulation.py` | `film_emulation_spec.json`, `film_emulation.dctl`, `film_stock.ale`, Film HUD `[E]` |
| `PM-FEAT-018` | **SMPTE 12M Clapper Slate & ASC-MHL** | `tools/clapper_slate.py` | `slate_manifest.json`, `asc_mhl_manifest.xml`, `clapper_slate_log.csv`, `sound_sync.ale`, Slate `[T]` |
| `PM-FEAT-019` | **Aerial Drone Paths & FAA Part 107** | `tools/drone_flight.py` / `drone_aerial.py` | `flight_path.kml`, `flight_waypoints.gpx`, `drone_flight_sheet.csv/.md`, `drone_flight_manifest.json`, Drone `[D]` |
| `PM-FEAT-020` | **AICP Commercial Production Bid** | `tools/aicp_budget.py` | `aicp_bid_sheet.csv`, `aicp_bid_manifest.json`, `production_budget_topsheet.md`, AICP `[A]` |
| `PM-FEAT-021` | **Multi-Aspect Social Reframe & Cutdowns** | `tools/delivery_reframe.py` | `reframe_crop_matrix.csv`, `cutdown_30s/15s/06s.edl`, `reframe_9x16.fcpxml`, `delivery_reframe_manifest.json`, Reframe `[R]` |
| `PM-FEAT-022` | **Broadcast QC, PSE & Rights Clearance** | `tools/broadcast_qc.py` | `broadcast_qc_certificate.md`, `rights_clearance_matrix.csv`, `broadcast_qc_manifest.json`, QC `[Q]` |
| `PM-FEAT-023` | **180° Continuity & Blocking Floorplan** | `tools/continuity_blocking.py` | `continuity_log.csv`, `blocking_floorplan.svg`, `continuity_manifest.json`, Blocking `[W]` |
| `PM-FEAT-024` | **Client Review Pins, Markers & Sign-Off** | `tools/review_notes.py` | `review_markers.edl`, `review_markers.fcpxml`, `review_notes_frameio.json`, `review_notes.csv`, `client_signoff_report.md`, Review `[N]` |
| `PM-FEAT-025` | **C2PA Content Credentials & Likeness Consent** | `tools/c2pa_provenance.py` | `c2pa_manifest.json`, `ai_disclosure_certificate.md`, `likeness_consent_ledger.csv`, C2PA `[Y]` |
| `PM-FEAT-026` | **On-Set Safety Risk, JSA & Safety Bulletin** | `tools/safety_risk.py` | `safety_bulletin.md`, `safety_jsa_matrix.csv`, `safety_risk_manifest.json`, Safety JSA `[Z]` |
| `PM-FEAT-027` | **Multi-Territory Localization, ADR & Safe-Supers** | `tools/localization_adr.py` | `localization_manifest.json`, `adr_cue_sheet.csv`, `subtitles_localized.ttml`, localized `.srt`/`.vtt`, i18n/ADR `[I]` |
| `PM-FEAT-028` | **J-Cut / L-Cut Spotting & BPM Beat-Grid Sync** | `tools/editorial_spotting.py` | `spotting_manifest.json`, `spotting_cue_sheet.csv`, `spotting_sheet.md`, `timeline_split_edits.edl`, FCPXML beat `<marker>`s, J/L Spotting `[J]` |
| `PM-FEAT-029` | **Stereoscopic 3D (S3D) & Apple Vision Pro** | `tools/stereoscopic_3d.py` | `s3d_parallax_log.csv`, `spatial_video_manifest.json`, MV-HEVC parallax budget, S3D HUD `]` |
| `PM-FEAT-030` | **Audio Description (AD) & WCAG/CVAA Accessibility** | `tools/accessibility_ad.py` | `subtitles_ad.vtt`, `ad_script_cue_sheet.csv`, `accessibility_ad_manifest.json`, AD HUD `[` |
| `PM-FEAT-031` | **Art Dept, Wardrobe & Prop Continuity** | `tools/wardrobe_props.py` + `html_hud_v216.py` | `wardrobe_prop_bible.json`, `prop_continuity_matrix.csv`, `art_dept_pull_list.md`, continuity break detection, Art Dept HUD |
| `PM-FEAT-032` | **AI Render Economics & Compute Take Budget** | `tools/render_economics.py` + `html_hud_v216.py` | `render_economics_manifest.json`, `take_variant_ledger.csv`, `ai_compute_estimate.md`, `--max-render-usd` / `OMNI_MAX_RENDER_USD` ceiling, Economics HUD |
| `PM-FEAT-033` | **Broadcast Kinetic Typography, MOGRT Supers & Brand End-Card Compositing Engine** | `tools/motion_graphics.py` + `html_hud_v217.py` | `motion_graphics_mogrt.json`, `broadcast_supers.ass`, `brand_endcard_spec.md`, `<= 180` WPM reading-speed & WCAG `>= 4.5:1` contrast audits, `9:16`/`16:9` safe-zone & `>= 25%` cleanplate checks, Motion Graphics Studio HUD `[=]` |
| `PM-FEAT-034` | **Universal OpenTimelineIO (`.otio`) Multi-Track Interchange & Cross-Departmental Coherence Gate** | `tools/otio_coherence.py` + `html_hud_v217.py` | `production_timeline.otio` (ASWF `Timeline.1` 7-track + `Marker.2` pins), `coherence_matrix.json`, `coherence_readiness_report.md`, `CHK-01..37` cross-departmental audit & reconciliation, OTIO Coherence Matrix HUD `[']` |
| `PM-FEAT-035` | **Live-Render Job Orchestrator, Multi-Take Visual QA & Mode B Frame-Anchor Continuity Engine** | `tools/render_orchestrator.py` + `html_hud_v218.py` | `render_job_manifest.json`, `take_qa_scorecard.csv`, `rough_cut_assembly.sh`, Take A/B/C QA scoring (`>= 90.0`), Mode B `End_Frame_0n` luminance drift & interaction chaining, `--promote-take` / `--retry-scene`, Render Jobs HUD `` [`] `` |
| `PM-FEAT-036` | **Executive Director's Treatment, Print-Ready Pitch Lookbook & SHA-256 Bible Revision Diff Engine** | `tools/pitch_treatment.py` + `html_hud_v218.py` | `director_treatment_lookbook.html` (`@media print` + Nano Banana SVGs), `director_treatment_brief.md`, `pitch_treatment_manifest.json`, `bible_revision_diff.json`/`.md` (`omni diff`), Pitch Treatment HUD `[-]` |
| `PM-FEAT-037` | **SMPTE ST 2067 IMF Multi-Version Mastering & DCI Theatrical DCP Packaging Engine** | `tools/imf_dcp_packager.py` + `html_hud_v219.py` | `ASSETMAP.xml`, `PKL.xml`, `CPL_master.xml`, `imf_dcp_manifest.json`, `dcp_cpl_spec.md`, OV 12-bit picture UUID deduplication across supplemental CPLs, DCI ST 429 `<= 250.0 Mbps` CIE XYZ 12-bit check, IMF/DCP HUD `[}]` |
| `PM-FEAT-038` | **Voice Casting, Preston Blair Viseme Lip-Sync & Automated Stem Sidechain Ducking Engine** | `tools/voice_ducking.py` + `html_hud_v219.py` | `voice_casting_script.json`, `stem_ducking_automation.csv`, `adr_viseme_timing.md`, domain vocal registers, 13-class viseme sequences (`<= 2.5 WPS`), `>= 6.0 dB` dialogue/AD-to-BGM SNR ducking keyframes, Voice & Duck HUD `[{]` |
| `PM-FEAT-039` | **Colorist Finishing Scopes, CIELAB `ΔE2000` Shot-to-Shot Continuity & A/B Wipe Monitor** | `tools/color_scopes.py` + `html_hud_v220.py` | `color_continuity_scopes.json`, `shot_match_cdl_deltas.csv`, `finishing_scopes_qc.md`, pure-Python CIEDE2000, 16-bin IRE waveform, Rec.709/P3/BT.2020 vectorscope & EV/Kelvin trim deltas, Color Scopes & A/B Wipe HUD `[+]` |
| `PM-FEAT-040` | **RFC 8493 BagIt Production Archive Vault, Checksum Verification & Agency/DAM Handoff Engine** | `tools/archive_vault.py` + `html_hud_v220.py` | `archive_vault_manifest.json`, `bag-info.txt`, `manifest-sha256.txt`, `agency_delivery_readme.md`, 6-department BagIt payload routing, `Payload-Oxum` & LTO/cloud rights SLA governance, Archive Vault HUD `[:]` |
| `PM-FEAT-041` | **Location Scout, Solar Ephemeris, Acoustic Floor & Permit Risk Engine** | `tools/location_scout.py` + `html_hud_v221.py` | `MasterLocationScoutManifest`, environment class, hourly solar ephemeris & golden-hour arc, acoustic noise ceiling (dBA), 3-phase kW power load, permit risk tier & lead days, basecamp truck stalls & cover-set contingencies, Location Scout HUD |
| `PM-FEAT-042` | **OpenUSD (`.usda`) 3D Pre-Vis Stage Graph & Spatial Collision Gate Engine** | `tools/usd_stage_export.py` + `html_hud_v221.py` | `MasterUsdStageManifest`, pure-Python OpenUSD `.usda` stage graph (`upAxis`, `metersPerUnit`, stage scale), pairwise 3D Euclidean `SpatialCollisionCheckSpec` (`min_camera_subject_m`, `min_led_wall_clearance_m`), USD Stage Layout HUD |
| `PM-FEAT-043` | **VFX Matchmove, Brown-Conrady Lens-Grid Distortion (ST-Map) & 3D Camera Solve Engine** | `tools/vfx_matchmove.py` + `html_hud_v222.py` | `vfx_matchmove_manifest.json`, `camera_track_solve.chan`, `lens_distortion_table.csv`, `lens_grid_stmap_report.md`, Brown-Conrady `k1/k2/k3/p1/p2` overscan & rolling-shutter skew, `<= 0.65px` RMSE gate, Matchmove HUD `[#]` |
| `PM-FEAT-044` | **Multi-Variant Prompt A/B Experimentation, Attention-Budget & Cross-Dept Coherence Harness** | `tools/prompt_ab_harness.py` + `html_hud_v222.py` | `prompt_ab_benchmark.json`, `prompt_variant_matrix.csv`, `prompt_coherence_report.md`, 5-pillar CRAFT Shannon entropy profiler, 6-axis cross-dept contradiction reconciliation, A/B/C scoring, Prompt A/B HUD `[%]` |
| `PM-FEAT-045` | **On-Set Script Supervisor Continuity, Camera Mag/Dailies Ledger & DPR Engine** | `tools/script_supervisor.py` + `html_hud_v223.py` | `dailies_c2c_manifest.json`, `camera_sound_report.csv`, `script_supervisor_facing_pages.md`, `daily_progress_report.md`, 1/8-page timing, RAID/LTO offload math, 360m meal penalty gate, Script Supervisor HUD `[^]` |
| `PM-FEAT-046` | **Foley Contact-Frame Cue Sheet, International M&E Split QC & DAW Track Matrix** | `tools/foley_me_delivery.py` + `html_hud_v223.py` | `foley_me_manifest.json`, `foley_cue_sheet.csv`, `daw_track_sheet.csv`, `me_international_qc_report.md`, SMPTE contact frames, `<= -60.0 dBFS` bleed floor QC, 6-bus DAW matrix, Foley & M&E HUD `[&]` |
| `PM-FEAT-047` | **BLA Claims Substantiation, Legal Supers & Talent/Music Rights Clearance** | `tools/rights_claims_clearance.py` + `html_hud_v224.py` | `rights_claims_manifest.json`, `legal_supers_clearance.csv`, `music_talent_licensing_schedule.csv`, `bla_clearcast_compliance_report.md`, Clearcast/FTC hold-time & `>= 30px` scanline audit, BLA Rights HUD `[$]` |
| `PM-FEAT-048` | **3-Phase Power Distribution, DMX512 Patch & Carbon Sustainability Telemetry** | `tools/power_dmx_sustainability.py` + `html_hud_v224.py` | `power_dmx_sustainability.json`, `dmx512_universe_patch.csv`, `power_load_phase_schedule.csv`, `green_production_carbon_audit.md`, LPT 3-phase balancing, NEC 80% breaker margin, `kgCO2e` audit, Power/DMX HUD `[*]` |
| `PM-FEAT-049` | **VFX Shot Turnover, Handle-Pull ALE & ShotGrid Vendor Bid Engine** | `tools/vfx_turnover.py` + `html_hud_v225.py` | `vfx_turnover_manifest.json`, `vfx_pull_list.ale`, `vfx_shotgrid_bids.csv`, `vfx_turnover_brief.md`, 1001-based ACEScg EXR handle-pull math, reference plate checklist, AICP Section K bid reconciliation, VFX Turnover HUD `[!]` |
| `PM-FEAT-050` | **Production Insurance COI/E&O, Guild Fringe & Wrap Cost Variance** | `tools/insurance_wrap_actuals.py` + `html_hud_v225.py` | `insurance_wrap_manifest.json`, `wrap_actuals_variance.csv`, `guild_fringe_coi_checklist.md`, COI endorsement gates, SAG-AFTRA/IATSE/DGA P&H fringe math, 7-category wrap budget vs actuals waterfall, Insurance & Wrap HUD `[_]` |
| `PM-FEAT-051` | **Broadcast Ad-ID, FFOA Timecode Conform & Multi-Channel Mezzanine Trafficking** | `tools/editorial_conform.py` + `html_hud_v226.py` | `editorial_conform_manifest.json`, `vast_4_2_ad_tag.xml`, `conform_reconciliation_edl.edl`, `channel_trafficking_matrix.csv`, `editorial_conform_brief.md`, 3-base NLE/FFOA (`01:00:00:00` + slate/2-pop)/VFX `1001` pull lock, 5-channel mezzanine transcode specs, Editorial Conform HUD |
| `PM-FEAT-052` | **Brand Safety Guardrails, Delta-E Color Lock & Client Revision Patch Engine** | `tools/brand_revision_engine.py` + `html_hud_v226.py` | `brand_revision_manifest.json`, `brand_safety_scorecard.csv`, `revision_patch_audit.md`, `revision_patch_bundle.patch.json`, CIELAB `ΔE` brand palette & forbidden-claim checks, reversible JSON patch engine (`--apply-patch`) with cross-dept blast-radius simulation, Brand Revision HUD |
| `PM-FEAT-053` | **DCO Campaign Variant Matrix & Paid-Media Trafficking** | `tools/dco_campaign_matrix.py` + `html_hud_v227.py` | `dco_campaign_matrix.json`, `dco_trafficking_feed.csv`, `dco_variant_assembly.fcpxml`, `dco_campaign_brief.md`, Hook/Body/Offer/CTA permutation matrix & shared-backbone deduplication, DCO Matrix HUD `["]` |
| `PM-FEAT-054` | **Audio Post-Production AAF/OMF Turnover & Picture-Lock Recon** | `tools/audio_aaf_turnover.py` + `html_hud_v227.py` | `audio_aaf_turnover.json`, `pro_tools_track_sheet.csv`, `picture_lock_changelist.edl`, `audio_turnover_spec.md`, 6-bus DAW matrices, `>= 120f` handles & picture-lock recon (`omni diff --audio-recon`), Audio Turnover HUD `[|]` |
| `PM-FEAT-055` | **Camera, Grip & Electric (G&E) Equipment Rental & Truck-Pack Logistics** | `tools/equipment_rental.py` + `html_hud_v228.py` | `equipment_rental_manifest.json`, `camera_ge_rental_po.csv`, `prep_house_checkout_checklist.md`, `truck_pack_load_sheet.csv`, `3-day-week` costing, vignette/media gates & COI replacement caps, Equipment Rental HUD `[<]` |
| `PM-FEAT-056` | **Casting Roster, HMU Continuity & SAG-AFTRA Session/Residual Ledger** | `tools/casting_hmu_residuals.py` + `html_hud_v228.py` | `casting_hmu_manifest.json`, `sag_session_residual_ledger.csv`, `hmu_continuity_bible.md`, `talent_call_times_schedule.csv`, `>= 12.0h` turnaround, C2PA likeness check & 13-week holding/DCO residual multipliers, Casting & HMU HUD `[>]` |
| `PM-FEAT-057` | **Cross-Shot GenAI Identity Lock, Temporal Coherence & Reference-Anchor Drift QA** | `tools/temporal_identity_qa.py` + `html_hud_v229.py` | `temporal_identity_manifest.json`, `cross_shot_identity_matrix.csv`, `temporal_retake_triage.md`, `anchor_lineage_graph.json`, `<image_1..3>` cosine-similarity budgets, Mode B frame-boundary continuity & retake reserve reconciled with `CHK-16`, Temporal Identity HUD `[F8]` |
| `PM-FEAT-058` | **Below-the-Line Crew Roster, Union Deal Memos, Overtime Waterfall & Walkie/IFB Comms** | `tools/crew_payroll_comms.py` + `html_hud_v229.py` | `crew_payroll_comms_manifest.json`, `crew_deal_memos_overtime.csv`, `walkie_ifb_channel_plan.csv`, `crew_wrap_payroll_summary.md`, IATSE/DGA/Non-Union deal memos, 8h/10h/12h/14h overtime waterfalls & 16-channel Walkie/IFB plan (`CHK-17`), Crew & Comms HUD `[F9]` |
| `PM-FEAT-059` | **Hero Product / SKU Packshot Geometry Lock, Label OCR Legibility & PBR Material Look-Dev** | `tools/product_packshot_lookdev.py` + `html_hud_v230.py` | `product_packshot_manifest.json`, `sku_dimensional_scale_matrix.csv`, `pbr_shader_lookdev.mtl`, `packshot_qc_brief.md`, CAD mm envelopes on `<image_2>`, `>= 18.0px` 1080p OCR gate, `<= 5.0%` scale drift & `CHK-18`, Packshot Look-Dev HUD `[F2]` |
| `PM-FEAT-060` | **Commercial Cash-Flow Milestone Billing (50/25/25), PO Encumbrance Ledger & Tax-Incentive Rebates** | `tools/production_finance_rebates.py` + `html_hud_v230.py` | `production_finance_manifest.json`, `po_encumbrance_ledger.csv`, `milestone_invoice_schedule.csv`, `cashflow_ledger_qbo.iif`, `tax_incentive_rebate_report.md`, AICP encumbrance parity, 50/25/25 liquidity trough & `CHK-19`, Production Finance HUD `[F4]` |
| `PM-FEAT-061` | **Precision Stunt Rigging, Practical SFX Physics & WLL Compliance** | `tools/stunt_sfx_choreography.py` + `html_hud_v231.py` | `stunt_sfx_manifest.json`, `rigging_load_physics.csv`, `sfx_cue_trigger_sheet.csv`, `stunt_coordinator_tech_plan.md`, ANSI E1.47 WLL $\ge 10.0\times$, wet-tarmac stopping distance, OSHA haze $\le 5.0\text{ mg/m}^3$, `--stunt-sfx` & `CHK-20`, Stunt & SFX HUD `[F6]` |
| `PM-FEAT-062` | **Creative Attention, Visual Saliency & ABCD Hook-Retention Engine** | `tools/attention_saliency_qa.py` + `html_hud_v231.py` | `attention_saliency_manifest.json`, `saliency_fixation_heatmap.csv`, `abcd_hook_scorecard.csv`, `creative_attention_brief.md`, First-3s hook, ABCD scorecard, 9:16 safe zone, Mode A/B saccade caps, `--attention-saliency` & `CHK-21`, Attention Saliency HUD `[F7]` |
| `PM-FEAT-063` | **Multi-Layer Storyboard Decomposition, Alpha Matte & Z-Plane Parallax** | `tools/storyboard_layer_split.py` + `html_hud_v232.py` | `storyboard_layer_stack.json`, `layer_matte_inventory.csv`, `storyboard_layered_plate.svg`, `layer_split_comp_brief.md`, 5-plane Z-depth, occluded inpainting, alpha $\ge 85.0$, halo $\le 2.5\%$, `--storyboard-layers` & `CHK-22`, Storyboard Layers HUD `[F3]` |
| `PM-FEAT-064` | **Post-Production Critical-Path (CPM) Finishing Schedule & Suite Bookings** | `tools/post_schedule_cpm.py` + `html_hud_v232.py` | `post_schedule_manifest.json`, `post_critical_path_gantt.csv`, `finishing_suite_bookings.ics`, `post_production_calendar.md`, 12-milestone DAG, 0-slack critical path, $\ge 24\text{h}$ air-date buffer, `--post-schedule` & `CHK-23`, Post-Production CPM HUD `[F10]` |
| `PM-FEAT-065` | **Picture Car Fleet, Insert Trailer & Rolling Roadblock ITC Logistics** | `tools/picture_car_logistics.py` + `html_hud_v233.py` | `picture_car_manifest.json`, `convoy_spacing_physics.csv`, `insert_trailer_load_sheet.csv`, `rolling_roadblock_itc.md`, precision stunt buffer, stopping distance, `--picture-car` & `CHK-24`, Picture Car HUD `[Shift+F2]` |
| `PM-FEAT-066` | **Volumetric LiDAR Scanning, Photogrammetry & 4D Digital Double Acquisition** | `tools/lidar_photogrammetry.py` + `html_hud_v233.py` | `volumetric_scan_manifest.json`, `point_cloud_density_matrix.csv`, `cross_polarized_albedo.md`, `digital_double_turnover.csv`, $\le 1.5\text{mm}$ registration RMSE, NeRF bounding box, `--volumetric-scan` & `CHK-25`, Volumetric Scan HUD `[Shift+F4]` |
| `PM-FEAT-067` | **Underwater Cinematography, Submersible Optics & Dive Safety Logistics** | `tools/underwater_marine.py` + `html_hud_v234.py` | `underwater_marine_manifest.json`, `hydrodynamic_light_absorption.csv`, `diver_safety_roster.csv`, `underwater_housing_spec.md`, ISO 24801 dive plan, flat/dome port optical math, `--underwater-marine` & `CHK-26`, Underwater Marine HUD `[Shift+F5]` |
| `PM-FEAT-068` | **Meteorological Microclimate Tracking & Atmospheric Magic-Hour Forecasting** | `tools/meteorological_forecast.py` + `html_hud_v234.py` | `meteorological_forecast_manifest.json`, `solar_ephemeris_tracking.csv`, `atmospheric_effects_log.csv`, `magic_hour_schedule.md`, solar azimuth/elevation, wet-bulb temp, lightning standoff, `--meteorological-forecast` & `CHK-27`, Meteorology HUD `[Shift+F6]` |
| `PM-FEAT-069` | **Production RF Spectrum Coordination, IMD3 Intermodulation & Master Clock Genlock** | `tools/rf_spectrum_sync.py` + `html_hud_v235.py` | `rf_spectrum_manifest.json`, `rf_frequency_coordination.csv`, `genlock_sync_topology.csv`, `rf_coordination_brief.md`, 470-698 MHz UHF intermod-free channels, SMPTE 2059-2 PTP, `--rf-spectrum` & `CHK-28`, RF Spectrum & Genlock HUD `[Shift+F7]` |
| `PM-FEAT-070` | **Motion Capture Volume Calibration, Skeletal Retargeting & HMC Facial Rig** | `tools/mocap_performance_capture.py` + `html_hud_v235.py` | `mocap_volume_manifest.json`, `skeleton_retarget_rig.bvh`, `mocap_marker_calibration.csv`, `mocap_stage_tech_brief.md`, $\le 0.5\text{mm}$ tracking residual, $\le 8\text{ms}$ skeleton latency, `--mocap-volume` & `CHK-29`, MoCap Retargeting HUD `[Shift+F8]` |
| `PM-FEAT-071` | **High-Speed Tabletop Cinematography, Macro Bellows Optics & Flicker/Thermal Safety** | `tools/high_speed_tabletop.py` + `html_hud_v236.py` | `high_speed_tabletop_manifest.json`, `phantom_ram_trigger_schedule.csv`, `flicker_ballast_thermal_audit.csv`, `tabletop_high_speed_brief.md`, 240-2000 fps burst, $\ge 100\text{kHz}$ ballast, RAW NVMe offload, `--high-speed-tabletop` & `CHK-30`, High-Speed Tabletop HUD `[Shift+F3]` |
| `PM-FEAT-072` | **Video Village Signal Topology, 12G-SDI / SMPTE ST 2110 IP Routing & Monitor Calibration** | `tools/video_village_signal.py` + `html_hud_v236.py` | `video_village_signal_manifest.json`, `sdi_st2110_routing_matrix.csv`, `monitor_calibration_ledger.csv`, `dit_signal_topology_brief.md`, 12G-SDI / ST 2110 crosspoint, HDR reference nit target, ST 2084 EOTF, `--video-village` & `CHK-31`, Video Village HUD `[Shift+F9]` |
| `PM-FEAT-073` | **Precision Grip, Telescoping Crane (Technocrane), Dolly Track & Stabilized Head Physics** | `tools/grip_crane_rigging.py` + `html_hud_v237.py` | `grip_crane_manifest.json`, `crane_boom_stability_physics.csv`, `dolly_stabilizer_head_schedule.csv`, `key_grip_crane_tech_brief.md`, dynamic point load rating, wind derating ($\le 20\text{mph}$), counterweight margins, `--grip-crane` & `CHK-32`, Grip & Crane Rigging HUD `[Shift+F10]` |
| `PM-FEAT-074` | **Scenic Construction, Platform/Flat Engineering, NFPA 701 Fire & Stage HVAC Acoustic Engine** | `tools/set_construction_scenic.py` + `html_hud_v237.py` | `set_construction_manifest.json`, `scenic_platform_flat_loads.csv`, `nfpa701_hvac_thermal_audit.csv`, `construction_coordinator_brief.md`, structural flame cert, generator $\le 80\%$, HVAC NC-25 noise, `--set-construction` & `CHK-33`, Scenic Construction & Stage HVAC HUD `[Shift+F1]` |
| `PM-FEAT-075` | **Production Sound Mixing, Room Acoustics ($RT_{60}$/$D_c$), Boom/Lav Comb-Filter & BWF iXML Engine** | `tools/production_sound_acoustics.py` + `html_hud_v238.py` | `production_sound_manifest.json`, `boom_lav_acoustic_matrix.csv`, `bwf_ixml_sound_report.xml`, `production_sound_mixer_brief.md`, Sabine/Eyring $RT_{60}$, critical distance $D_c$, boom/lav phase comb filtering, BWF iXML sound reports, `--production-sound` & `CHK-34`, Production Sound HUD `[Alt+Shift+F1]` |
| `PM-FEAT-076` | **MPA TPN Content Security, Forensic Watermarking, Prototype Embargo & Optical Sightline Engine** | `tools/content_security_tpn.py` + `html_hud_v238.py` | `content_security_tpn_manifest.json`, `tpn_access_nda_seal_ledger.csv`, `forensic_watermark_sightline_audit.csv`, `mpa_tpn_security_brief.md`, MPA TPN physical/digital perimeter, forensic watermarking, prototype embargo chain of custody, optical sightlines, `--content-security` & `CHK-35`, Content Security TPN HUD `[Alt+Shift+F2]` |
| `PM-FEAT-077` | **Set Medic & Occupational Physiology (WBGT, Wind Chill, NIOSH 3 dB Noise Dosimetry & EMS Trauma Readiness)** | `tools/set_medic_health.py` + `html_hud_v239.py` | `set_medic_health_manifest.json`, `wbgt_noise_dosimetry_ledger.csv`, `ems_trauma_response_plan.csv`, `set_medic_emergency_brief.md`, Stull WBGT + ISO 7243 CAF, NWS wind chill, NIOSH 3 dB noise dosimetry, 1:50 medic staffing & $\le 90\text{m}$ AED, 4 non-healable holds, `--set-medic` & `CHK-36`, Set Medic HUD `[Alt+Shift+F3]` |
| `PM-FEAT-078` | **OpenColorIO OCIO v2.4 / ACES 2.0 Pipeline, IDT Matrix Conditioning, Spectral Metamerism & AP1 Gamut Engine** | `tools/ocio_aces_pipeline.py` + `html_hud_v239.py` | `ocio_aces_pipeline_manifest.json`, `aces_pipeline_config.ocio` (`.ocio`), `camera_spectral_metamerism_matrix.csv`, `ocio_color_pipeline_brief.md`, IDT 3×3 determinant/Frobenius conditioning & white-point neutrality, SSI/TLCI spectral metamerism, ACEScg AP1 RGC excursion, CV/stop quantization, 4 non-healable holds, `--ocio-aces` & `CHK-37`, OCIO ACES 2.0 HUD `[Alt+Shift+F4]` |
| `PM-FEAT-079` | **Production Transportation, Fleet Axle/DOT Bridge Weight, FMCSA HOS & Basecamp Swept-Path Engine** | `tools/transportation_fleet.py` + `html_hud_v240.py` | `transportation_fleet_manifest.json`, `basecamp_fleet_route.geojson` (`.geojson`), `fleet_hos_axle_ledger.csv`, `transportation_captain_brief.md`, Federal Bridge Gross Weight Formula & single/tandem axle limits, FMCSA 49 CFR Part 395 HOS, Ackermann swept-path & curb footprint, unit-move curfew & CO2e accounting, 4 non-healable holds, `--transportation-fleet` & `CHK-38`, Transportation Fleet HUD `[Alt+Shift+F5]` |
| `PM-FEAT-080` | **Camera Exposure, Incident Photometry, Optical ND/IR-Cut Stack, EMVA 1288 SNR & Pan-Judder Engine** | `tools/camera_exposure_photometry.py` + `html_hud_v240.py` | `camera_exposure_manifest.json`, `sensor_exposure_snr_ledger.csv`, `mattebox_filter_pack_order.csv`, `dp_exposure_photometry_brief.md`, incident photometry & highlight headroom, Airy disk diffraction & IRND pollution gating, EMVA 1288 sensor SNR & dynamic range, ASC critical pan speed & blur, 5 non-healable holds, `--camera-exposure` & `CHK-39`, Camera Exposure Photometry HUD `[Alt+Shift+F6]` |

---

## 7. 5-Department Dark-Room Cinema Animatic HUD

The compiled `storyboard_preview.html` organizes `.hud-actions` into **5 WCAG 2.2 AA collapsible department toolbar groups** (`omni_director/tools/html_hud_v212.py` through `html_hud_v240.py` + `html_compiler.py`) alongside the core screening room transport and the **Unified HUD Command Palette (`/`)**:

1. **Camera & Blocking (`#dept-group-camera`)**: Optical DoF HUD (`[F]`), Drone Aerial Flight HUD (`[D]`), 180-Degree Blocking & Continuity Floorplan HUD (`[W]`), S3D Stereoscopy HUD (`]`, `html_hud_v215.py`), OpenUSD Virtual Stage Layout HUD (`html_hud_v221.py`), Equipment Rental & Truck-Pack Logistics HUD (`<`, `html_hud_v228.py`), Underwater Marine HUD (`[Shift+F5]`, `html_hud_v234.py`), Meteorological Tracking & Magic-Hour HUD (`[Shift+F6]`, `html_hud_v234.py`), High-Speed Tabletop HUD (`[Shift+F3]`, `html_hud_v236.py`), Grip & Crane Rigging HUD (`[Shift+F10]`, `html_hud_v237.py`), and **Camera Exposure & EMVA 1288 Photometry HUD (`[Alt+Shift+F6]`, `html_hud_v240.py`)**.
2. **Color & VFX (`#dept-group-color`)**: DIT 3D LUT Suite (`[L]`), HDR10/HLG Color Volume (`[H]`), Film Stock Emulation (`[E]`), Multi-Pass VFX Passes (`[X]`), Motion Graphics, Kinetic Supers & Brand End-Card Studio (`[=]`, `html_hud_v217.py`), Colorist Finishing Scopes & A/B Wipe Monitor (`[+]`, `html_hud_v220.py`), Temporal Identity & Drift QA HUD (`[F8]`, `html_hud_v229.py`), Hero Product Packshot Scale, OCR & PBR Look-Dev HUD (`[F2]`, `html_hud_v230.py`), Storyboard Layers HUD (`[F3]`, `html_hud_v232.py`), Volumetric LiDAR Scan HUD (`[Shift+F4]`, `html_hud_v233.py`), MoCap Volume & Retargeting QA HUD (`[Shift+F8]`, `html_hud_v235.py`), Video Village Signal HUD (`[Shift+F9]`, `html_hud_v236.py`), and OpenColorIO v2.4 ACES 2.0 Pipeline HUD (`[Alt+Shift+F4]`, `html_hud_v239.py`).
3. **Audio (`#dept-group-audio`)**: Spatial Audio Console (`[S]`), Editorial J-Cut / L-Cut Spotting & Beat-Grid HUD (`[J]`), Interactive 4-Stem Audio Mixer (`[M]`), Voice Casting, Viseme Lip-Sync & Sidechain Ducking Studio (`[{]`, `html_hud_v219.py`), Audio AAF Turnover & Picture-Lock Recon HUD (`[|]`, `html_hud_v227.py`), RF Spectrum & Genlock Sync HUD (`[Shift+F7]`, `html_hud_v235.py`), and Production Sound Mixing & Room Acoustics HUD (`[Alt+Shift+F1]`, `html_hud_v238.py`).
4. **Prep & Budget (`#dept-group-prep`)**: 1st AD Stripboard Schedule (`[B]`), SMPTE Clapper Slate & ASC-MHL (`[T]`), AICP Commercial Production Bid (`[A]`), On-Set Safety Risk & Exclusion Perimeter JSA HUD (`[Z]`), Art Dept Wardrobe & Prop Continuity (`[\]`) & AI Render Economics (`[;]`, `html_hud_v216.py`), Live-Render Jobs & Take QA HUD (`` [`] ``, `html_hud_v218.py`), Physical Location Scout & Basecamp Feasibility HUD (`html_hud_v221.py`), Casting Roster, HMU & SAG-AFTRA Residuals HUD (`>`, `html_hud_v228.py`), Below-the-Line Crew Roster, Overtime & Walkie Comms HUD (`[F9]`, `html_hud_v229.py`), Production Finance, 50/25/25 Cashflow & Tax-Incentive Rebate HUD (`[F4]`, `html_hud_v230.py`), Stunt & SFX Rigging HUD (`[F6]`, `html_hud_v231.py`), Picture Car Fleet & Rolling Roadblock ITC HUD (`[Shift+F2]`, `html_hud_v233.py`), Scenic Construction & Stage HVAC HUD (`[Shift+F1]`, `html_hud_v237.py`), Set Medic & Occupational Physiology HUD (`[Alt+Shift+F3]`, `html_hud_v239.py`), and **Production Transportation & Basecamp Fleet HUD (`[Alt+Shift+F5]`, `html_hud_v240.py`)**.
5. **Delivery, QC & Review (`#dept-group-delivery`)**: Multi-Aspect Social Reframe (`[R]`), Broadcast QC & Clearances (`[Q]`), Client Review & Frame Pin Annotation (`[N]`), C2PA Content Credentials & Provenance HUD (`[Y]`), Multi-Territory Localization, ADR Dubbing & Safe-Supers HUD (`[I]`), Audio Description & Accessibility HUD (`[`, `html_hud_v215.py`), Universal OpenTimelineIO `.otio` Cross-Departmental Coherence Matrix HUD (`[']`, `html_hud_v217.py`), Director's Pitch Treatment & Lookbook Studio (`[-]`, `html_hud_v218.py`), SMPTE ST 2067 IMF & Theatrical DCI DCP Mastering HUD (`[}]`, `html_hud_v219.py`), RFC 8493 Archive Vault & Agency Handoff HUD (`[:]`, `html_hud_v220.py`), DCO Campaign Matrix HUD (`["]`, `html_hud_v227.py`), Creative Attention & Saliency HUD (`[F7]`, `html_hud_v231.py`), Post-Production CPM HUD (`[F10]`, `html_hud_v232.py`), and MPA TPN Content Security & Sightline Perimeter HUD (`[Alt+Shift+F2]`, `html_hud_v238.py`).

**Core Screening Room Controls & Keyboard Shortcuts**:
- **Transport & Scrubber**: Play/Pause (`Space`), Loop (`O`), Seek 1s (`ArrowLeft`/`ArrowRight`), Frame Step (`,`/`.`), Rewind (`Home`/`0`), Jump to Scene (`1`–`9`), 24fps SMPTE timecode monitor (`#smpte-timecode`), Unified HUD Command Palette (`/` or `?`, **77** searchable commands including `'transportationfleet'`, `'cameraexposurephotometry'`, `'setmedichealth'`, `'ocioacespipeline'`, `'productionsound'`, and `'contentsecuritytpn'`).
- **Departmental HUDs & Overlays**: MoCo (`K`), Gaffer (`G`), DoF (`F`), Blocking (`W`), S3D (`]`), OpenUSD Stage (`~`), 3D LUT (`L`), HDR (`H`), Film (`E`), VFX (`X`), Motion Graphics Studio (`=`), Color Scopes & A/B Wipe (`+`), Temporal Identity (`F8`), Packshot Look-Dev (`F2`), Storyboard Layers (`F3`), Production Finance & Rebates (`F4`), Stunt & SFX (`F6`), Attention & Saliency (`F7`), Crew & Walkie Comms (`F9`), Post CPM (`F10`), Scenic Construction & Stage HVAC (`Shift+F1`), Picture Car (`Shift+F2`), High-Speed Tabletop (`Shift+F3`), Volumetric Scan (`Shift+F4`), Underwater Marine (`Shift+F5`), Meteorology (`Shift+F6`), RF Spectrum & Genlock (`Shift+F7`), MoCap Retargeting (`Shift+F8`), Video Village (`Shift+F9`), Grip & Crane Rigging (`Shift+F10`), Production Sound Mixing (`Alt+Shift+F1`), Content Security TPN (`Alt+Shift+F2`), Set Medic & Physiology (`Alt+Shift+F3`), OCIO v2.4 ACES 2.0 Pipeline (`Alt+Shift+F4`), Transportation & Basecamp Fleet (`Alt+Shift+F5`), Camera Exposure & Photometry (`Alt+Shift+F6`), Spatial (`S`), J/L Spotting (`J`), Audio Mixer (`M`), Voice & Ducking (`{`), Audio Turnover (`|`), Stripboard (`B`), Slate (`T`), Drone (`D`), AICP (`A`), Safety JSA (`Z`), Art & Wardrobe (`\`), Compute & Takes (`;`), Render Jobs & QA (`` ` ``), Location Scout (`@`), Equipment Rental (`<`), Casting/HMU (`>`), Reframe (`R`), Broadcast QC (`Q`), Review (`N`), C2PA (`Y`), i18n/ADR (`I`), AD/Accessibility (`[`), OTIO Coherence Matrix (`'`), Pitch Treatment (`-`), IMF/DCP (`}`), Archive Vault (`:`), DCO Matrix (`"`), Captions (`C`), Viewfinder (`V`), VP Stage (`P`), Safe Guides (`U`), Export Production Bible JSON (`#btn-export-bible`), expandable 6-category `.audit-drawer` cards, and non-blocking `.cinema-toast` notifications.

---

## 8. Built-in Golden Presets & Canonical Showcases

### Golden Presets (`omni_director/presets.py`)
- `ikea-asmr` — *IKEA: The Living Room Unfolds* (Regime 2, Mode A, 16:9, 32s)
- `sephora-pulse` — *SEPHORA: London Pulse (Midnight Velvet)* (Regime 2, Mode A, 9:16, 32s; alias `sephora-london-pulse`)
- `sephora-extension-40s` — *SEPHORA: London Pulse (Continuous 40s Oner)* (Regime 2, Mode B, 9:16, 40s)
- `kinetic-fabric` — *The Kinetic Fabric: Grounded Innovation* (Regime 2, Mode A, 16:9, 32s)

### Canonical Showcases
- `examples/cyberpunk_noir_2_0` — High-speed electric motorcycle pursuit through rain-slicked Tokyo alleyways.
- `examples/solarpunk_utopia_2_0` — Cascading vertical gardens and curved bamboo pavilions in morning mist.
- `examples/minimalist_luxury_2_0` — Brutalist travertine marble gallery and structured haute couture coats.

---

## 9. Installation & CLI Usage (`omni` / `omni-director`)

### Prerequisites & Setup
```bash
git clone https://github.com/spiralspectra/omniskill.git
cd omniskill
uv venv && source .venv/bin/activate
uv pip install -e .
cp .env.example .env
```

### Core Pipeline & Governance Commands
```bash
# 1. Run Preflight Doctor diagnostics
omni doctor

# 2. Compile a Golden Preset in dry-run simulation mode (with optional NLE export)
omni --preset ikea-asmr -o output/ikea_asmr --export-nle

# 3. Direct Production Bible JSON Ingestion
omni --bible-file path/to/custom_bible.json -o output/custom_bible_run

# 4. Synthesize brief with domain classification, render budget cap, and council audit
omni --prompt "Precision robotics assembling carbon-fiber hypercar chassis" -o output/robotics --max-render-usd 50.0 --council

# 5. Enforce strict council quality gate (exits 2 on failure)
omni --preset sephora-pulse -o output/sephora --council-strict

# 6. Run Product Council across the 4 canonical golden presets (use --all-presets to include aliases)
omni council
omni council --all-presets --council-strict

# 7. Verify SHA-256 artifact checksums against telemetry.json
omni verify-bundle output/ikea_asmr
```

### Post-Production & Compliance Exporter (`omni export`)
`omni export` supports `--fps` (default `24`), `--refresh-telemetry` (and automatic `telemetry.json` SHA-256 refresh when `telemetry.json` is already present in `--output-dir`), and all `--format` choices (render compute budget ceilings are configured via `--max-render-usd` on `omni` / `omni run` or `OMNI_MAX_RENDER_USD`, default `50.0`):

- **Core & Post**: `all`, `edl`, `fcpxml`, `csv`, `md`, `srt`, `vtt`, `cdl`, `stems`, `lens`, `vp`, `moco`, `lighting`, `dof`, `lut`, `spatial`, `vfx`, `hdr`, `stripboard`, `film`, `slate`, `drone`, `aicp`, `reframe`, `qc`, `continuity`, `review`, `c2pa`, `safety`, `i18n`, `spotting`, `s3d`, `ad`, `ad-vtt`, `art-dept`, `economics`, `motion-graphics`, `mogrt-json`, `supers-ass`, `endcard-md`, `coherence`, `otio`, `coherence-json`, `coherence-md`, `render-jobs`, `render-manifest`, `take-qa`, `rough-cut`, `treatment`, `lookbook`, `treatment-md`, `treatment-json`, `imf-dcp`, `imf-assetmap`, `imf-pkl`, `imf-cpl`, `dcp-spec`, `voice-ducking`, `voice-cast`, `ducking-csv`, `viseme-md`, `color-scopes`, `scopes-json`, `shot-match-csv`, `scopes-md`, `archive-vault`, `bagit-txt`, `bag-info`, `bag-manifest`, `vault-json`, `delivery-readme`, `location-scout`, `scout-json`, `solar-csv`, `tech-scout-md`, `usd-stage`, `usda`, `usd-json`, `rigging-md`, `matchmove-bundle`, `vfx-matchmove`, `matchmove-json`, `camera-chan`, `distortion-csv`, `lens-grid-md`, `prompt-ab-bundle`, `prompt-ab`, `prompt-ab-json`, `prompt-variant-csv`, `prompt-coherence-md`, `script-supervisor`, `dailies`, `facing-pages`, `dpr`, `dailies-json`, `camera-sound-csv`, `facing-pages-md`, `dpr-md`, `foley-me`, `foley`, `me-stems`, `daw-tracks`, `foley-me-json`, `foley-cue-csv`, `daw-track-csv`, `me-qc-md`, `rights-claims`, `rights-claims-json`, `legal-supers-csv`, `licensing-csv`, `bla-report-md`, `power-dmx`, `power-dmx-json`, `dmx-patch-csv`, `power-phase-csv`, `carbon-audit-md`, `vfx-turnover`, `vfx-turnover-json`, `vfx-pull-ale`, `vfx-bids-csv`, `vfx-turnover-md`, `insurance-wrap`, `insurance-wrap-json`, `wrap-actuals-csv`, `coi-fringe-md`, `editorial-conform`, `conform`, `vast-xml`, `conform-edl`, `brand-revision`, `brand-guardrail`, `revision-patch`, `dco-matrix`, `dco-json`, `dco-csv`, `dco-fcpxml`, `dco-md`, `audio-turnover`, `audio-turnover-json`, `pro-tools-csv`, `recon-changelist-edl`, `audio-turnover-md`, `equipment-rental`, `equipment-json`, `rental-po-csv`, `prep-checkout-md`, `truck-pack-csv`, `casting-hmu`, `casting-hmu-json`, `sag-residuals-csv`, `hmu-bible-md`, `talent-calls-csv`, `temporal-identity`, `temporal-json`, `identity-matrix-csv`, `retake-triage-md`, `anchor-lineage-json`, `crew-payroll`, `crew-json`, `deal-memos-csv`, `walkie-plan-csv`, `crew-summary-md`, `packshot-lookdev`, `packshot-json`, `sku-scale-csv`, `pbr-mtl`, `packshot-md`, `production-finance`, `finance-json`, `po-ledger-csv`, `milestone-billing-csv`, `cashflow-iif`, `tax-rebate-md`, `stunt-sfx`, `stunt-sfx-json`, `rigging-physics-csv`, `sfx-cues-csv`, `stunt-plan-md`, `attention-saliency`, `attention-json`, `saliency-heatmap-csv`, `abcd-scorecard-csv`, `attention-brief-md`, `storyboard-layers`, `layer-stack-json`, `layer-matte-csv`, `layered-plate-svg`, `layer-brief-md`, `post-schedule`, `post-cpm-json`, `post-gantt-csv`, `suite-bookings-ics`, `post-calendar-md`, `picture-car`, `picture-car-json`, `convoy-physics-csv`, `trailer-load-csv`, `roadblock-itc-md`, `volumetric-scan`, `volumetric-json`, `point-cloud-csv`, `albedo-md`, `digital-double-csv`, `underwater-marine`, `underwater-json`, `hydro-absorption-csv`, `diver-safety-csv`, `housing-spec-md`, `meteorological-forecast`, `meteorological-json`, `solar-ephemeris-csv`, `atmospheric-effects-csv`, `magic-hour-md`, `rf-spectrum`, `rf-spectrum-json`, `rf-freq-csv`, `genlock-csv`, `rf-brief-md`, `mocap-volume`, `mocap-json`, `skeleton-bvh`, `mocap-calib-csv`, `mocap-brief-md`, `high-speed-tabletop`, `high-speed-json`, `phantom-ram-csv`, `flicker-thermal-csv`, `high-speed-brief-md`, `video-village`, `video-village-json`, `sdi-routing-csv`, `monitor-calib-csv`, `dit-topology-md`, `grip-crane`, `grip-crane-json`, `crane-physics-csv`, `dolly-head-csv`, `key-grip-brief-md`, `set-construction`, `set-construction-json`, `scenic-structural-csv`, `nfpa-hvac-csv`, `construction-brief-md`, `production-sound`, `sound-json`, `acoustic-matrix-csv`, `bwf-ixml-xml`, `sound-brief-md`, `content-security`, `tpn-json`, `nda-seal-csv`, `watermark-sightline-csv`, `tpn-brief-md`, `set-medic`, `set-medic-json`, `wbgt-dosimetry-csv`, `ems-response-csv`, `medic-brief-md`, `ocio-aces`, `ocio-json`, `aces-ocio`, `spectral-matrix-csv`, `ocio-brief-md`, `transportation-fleet`, `transport-json`, `fleet-route-geojson`, `hos-axle-csv`, `transport-brief-md`, `camera-exposure`, `exposure-json`, `sensor-snr-csv`, `mattebox-filters-csv`, `dp-exposure-md` (105 optional-subsystem CLI spec artifacts; discoverable via `omni export --list-formats [--json]`; standalone flags include `--transportation-fleet`, `--camera-exposure`, `--set-medic`, `--ocio-aces`, `--production-sound`, `--content-security`, etc.)

```bash
# Export full post-production & compliance suite at 24fps
omni export --preset ikea-asmr --format all --fps 24 -o output/ikea_asmr

# Export Continuity Floorplan & Client Review Markers
omni export --preset ikea-asmr --format continuity -o output/ikea_asmr
omni export --preset ikea-asmr --format review --fps 24 -o output/ikea_asmr

# Export C2PA Content Credentials & On-Set Safety Risk Suites
omni export --preset ikea-asmr --format c2pa -o output/ikea_asmr
omni export --preset ikea-asmr --format safety -o output/ikea_asmr

# Export Multi-Territory Localization / ADR & Editorial J/L-Cut Spotting Suites
omni export --preset ikea-asmr --format i18n --locales en-US,de-DE,fr-FR,ja-JP -o output/ikea_asmr
omni export --preset ikea-asmr --format spotting --fps 24 -o output/ikea_asmr

# Export Stereoscopic 3D (S3D), Audio Description (AD), Art Dept Continuity, Render Economics, Motion Graphics & OTIO Coherence
omni export --preset ikea-asmr --format s3d -o output/ikea_asmr
omni export --preset ikea-asmr --format ad -o output/ikea_asmr
omni export --preset ikea-asmr --format ad-vtt -o output/ikea_asmr
omni export --preset ikea-asmr --format art-dept -o output/ikea_asmr
omni export --preset ikea-asmr --format economics -o output/ikea_asmr
# (or override compute ceiling during generation with: omni run --preset ikea-asmr --max-render-usd 50.0 -o output/ikea_asmr)
omni export --preset ikea-asmr --format motion-graphics -o output/ikea_asmr
omni export --preset ikea-asmr --format coherence -o output/ikea_asmr

# Export Render Orchestrator, Pitch Treatment, IMF/DCP, Voice Ducking, Color Scopes & Archive Vault
omni export --preset ikea-asmr --format render-jobs -o output/ikea_asmr
omni export --preset ikea-asmr --format treatment -o output/ikea_asmr
omni export --preset ikea-asmr --format imf-dcp -o output/ikea_asmr
omni export --preset ikea-asmr --format voice-ducking -o output/ikea_asmr
omni export --preset ikea-asmr --format color-scopes -o output/ikea_asmr
omni export --preset ikea-asmr --format archive-vault -o output/ikea_asmr

# Discover all supported export formats, standalone flags, and target filenames
omni export --list-formats
omni export --list-formats --json

# Export Transportation & Basecamp Fleet (PM-FEAT-079) and Camera Exposure Photometry (PM-FEAT-080)
omni export --preset ikea-asmr --transportation-fleet -o output/ikea_transport
omni export --preset ikea-asmr --camera-exposure -o output/ikea_exposure

# Export Set Medic & Occupational Physiology (PM-FEAT-077) and OCIO v2.4 / ACES 2.0 Pipeline (PM-FEAT-078)
omni export --preset ikea-asmr --set-medic -o output/ikea_medic
omni export --preset ikea-asmr --ocio-aces -o output/ikea_ocio

# Compare two Production Bibles / Bundles via SHA-256 Revision Diff (PM-FEAT-036)
omni diff output/baseline/production_bundle.json output/updated/production_bundle.json

# Granular C2PA, Safety, Localization & Spotting flags with telemetry checksum refresh
omni export --preset ikea-asmr --format edl --c2pa-json --disclosure-md --likeness-csv --safety-md --safety-csv --safety-json --i18n-json --adr-csv --ttml --spotting-json --spotting-csv --spotting-md --split-edl --refresh-telemetry -o output/ikea_asmr
```

---

## 10. Autonomous Product Council Protocol & Daily Routine

The **Product Council** convenes `ProductManagerAgent` plus 4 expert scoring personas (25 points each):
1. **FDE (`council-fde`, 25 pts)**: Python `>=3.11`, 2026 Model Matrix, zero-leak telemetry, SHA-256 bundle verification, CLI parity.
2. **Agent Engineer (`council-agent-engineer`, 25 pts)**: Pydantic schemas, 7-point audit, self-healing loop convergence.
3. **Agent Strategist (`council-strategist`, 25 pts)**: 6 domain archetypes, commercial narrative, sonic blueprint, compliance rigor.
4. **UX/UI Designer (`council-ux-designer`, 25 pts)**: 5-department Dark-Room Cinema HUD, 24fps SMPTE scrubber, dynamic beats, WCAG 2.2 AA.

```bash
# Run the full Pytest verification suite (417 passing integration & adversarial tests)
python3 -m pytest tests/test_director_suite.py -v

# Run the autonomous daily council routine
python3 scripts/run_daily_council.py
```

---

## 11. Repository Structure

```
omniskill/
├── AGENTS.md                       # Constitutional law & 2026 Model Matrix invariants
├── CHANGELOG.md                    # Release history through v2.40.0
├── README.md                       # v2.40.0 documentation
├── pyproject.toml                  # Package configuration & dependencies
├── .env.example                    # Environment credentials template
├── omni_director/                  # Core ADK 2.0 Package
│   ├── __init__.py                 # Top-level exports
│   ├── config.py                   # Strict 2026 Model Matrix & config
│   ├── schemas.py                  # Pydantic v2 Single Source of Truth
│   ├── presets.py                  # Golden Presets & 6 Domain Archetypes
│   ├── doctor.py                   # FDE Preflight Diagnostic Doctor
│   ├── telemetry.py                # Zero-leak telemetry & SHA-256 verification
│   ├── cli.py                      # omni CLI & omni export command implementation
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── agent.py                # ADK 2.0 Multi-Agent pipeline
│   │   └── council.py              # ProductManagerAgent & ProductCouncilOrchestrator
│   └── tools/
│       ├── __init__.py
│       ├── prompt_auditor.py       # 7-Point Auditor & Self-Healing Loop
│       ├── nano_banana.py          # Nano Banana SVG Pre-Vis Engine
│       ├── omni_video.py           # Gemini Omni Video Engine
│       ├── html_compiler.py        # Dark-Room Cinema HTML5 Compiler
│       ├── html_hud_v212.py        # 5-Department HUD & Continuity/Review panels
│       ├── html_hud_v213.py        # C2PA Provenance [Y] & Safety JSA [Z] HUD panels
│       ├── html_hud_v214.py        # Localization/ADR [I] & J/L Spotting [J] HUD panels
│       ├── html_hud_v215.py        # S3D Stereoscopy []] & Accessibility/AD [[] HUD panels
│       ├── html_hud_v216.py        # Art Dept Continuity & AI Render Economics HUD panels
│       ├── html_hud_v217.py        # Motion Graphics Studio [=] & OTIO Coherence Matrix ['] HUDs
│       ├── html_hud_v218.py        # Live-Render Jobs [`] & Pitch Treatment [-] HUDs
│       ├── html_hud_v219.py        # IMF/DCP Mastering [}] & Voice Casting/Ducking [{] HUDs
│       ├── html_hud_v220.py        # Colorist Scopes/Wipe [+] & Archive Vault [:] HUDs
│       ├── html_hud_v221.py        # Location Scout & OpenUSD Virtual Stage Layout HUDs
│       ├── html_hud_v222.py        # VFX Matchmove [#] & Prompt A/B Benchmark [%] HUDs
│       ├── html_hud_v223.py        # Script Supervisor [^] & Foley M&E QC [&] HUDs
│       ├── html_hud_v224.py        # BLA Rights/Claims [$] & 3-Phase Power/DMX/Carbon [*] HUDs
│       ├── html_hud_v225.py        # VFX Turnover [!] & Insurance COI/Wrap Variance [_] HUDs
│       ├── html_hud_v226.py        # Editorial Conform & Brand Revision HUDs
│       ├── html_hud_v227.py        # DCO Campaign Matrix ["] & Audio AAF Turnover [|] HUDs
│       ├── html_hud_v228.py        # Equipment Rental [<] & Casting/HMU Residuals [>] HUDs
│       ├── html_hud_v229.py        # Temporal Identity & Drift QA [F8] & Crew/Walkie Comms [F9] HUDs
│       ├── html_hud_v230.py        # Packshot Scale/PBR Look-Dev [F2] & Production Finance/Rebates [F4] HUDs
│       ├── html_hud_v231.py        # Stunt/SFX Physics [F6] & Attention/Saliency [F7] HUDs
│       ├── html_hud_v232.py        # Storyboard Layers [F3] & Post-Production CPM [F10] HUDs
│       ├── html_hud_v233.py        # Picture Car Fleet [Shift+F2] & Volumetric LiDAR [Shift+F4] HUDs
│       ├── html_hud_v234.py        # Underwater Marine [Shift+F5] & Meteorological Forecast [Shift+F6] HUDs
│       ├── html_hud_v235.py        # RF Spectrum Sync [Shift+F7] & MoCap Volume [Shift+F8] HUDs
│       ├── html_hud_v236.py        # High-Speed Tabletop [Shift+F3] & Video Village Signal [Shift+F9] HUDs
│       ├── html_hud_v237.py        # Grip & Crane Rigging [Shift+F10] & Set Construction/HVAC [Shift+F1] HUDs
│       ├── html_hud_v238.py        # Production Sound [Alt+Shift+F1] & Content Security TPN [Alt+Shift+F2] HUDs
│       ├── html_hud_v239.py        # Set Medic [Alt+Shift+F3] & OCIO v2.4 ACES 2.0 Pipeline [Alt+Shift+F4] HUDs
│       ├── html_hud_v240.py        # Transportation Fleet [Alt+Shift+F5] & Camera Exposure Photometry [Alt+Shift+F6] HUDs
│       ├── nle_export.py           # Unified NLE & department bundle exporter
│       ├── c2pa_provenance.py      # C2PA Content Credentials & Consent (PM-FEAT-025)
│       ├── safety_risk.py          # On-Set Safety Risk & JSA Engine (PM-FEAT-026)
│       ├── localization_adr.py     # Multi-Territory Localization & ADR (PM-FEAT-027)
│       ├── editorial_spotting.py   # J-Cut / L-Cut Spotting & Beat-Grid (PM-FEAT-028)
│       ├── stereoscopic_3d.py      # Stereoscopic 3D & Vision Pro MV-HEVC (PM-FEAT-029)
│       ├── accessibility_ad.py     # Audio Description & WCAG/CVAA (PM-FEAT-030)
│       ├── motion_graphics.py      # Broadcast Kinetic Typography & Brand End-Card (PM-FEAT-033)
│       ├── otio_coherence.py       # Universal OpenTimelineIO & Coherence Gate (PM-FEAT-034)
│       ├── render_orchestrator.py  # Live-Render Jobs, Take QA & Mode B Anchors (PM-FEAT-035)
│       ├── pitch_treatment.py      # Director's Pitch Treatment & Revision Diff (PM-FEAT-036)
│       ├── imf_dcp_packager.py     # SMPTE ST 2067 IMF & DCI Theatrical DCP (PM-FEAT-037)
│       ├── voice_ducking.py        # Voice Casting, Viseme Lip-Sync & Ducking (PM-FEAT-038)
│       ├── color_scopes.py         # Colorist Scopes & CIEDE2000 Shot Match (PM-FEAT-039)
│       ├── archive_vault.py        # RFC 8493 BagIt Production Archive Vault (PM-FEAT-040)
│       ├── location_scout.py       # Physical Location Scout & Feasibility (PM-FEAT-041)
│       ├── usd_stage_export.py     # OpenUSD Virtual Stage & Clearance Engine (PM-FEAT-042)
│       ├── vfx_matchmove.py        # Brown-Conrady Matchmove & 3D Camera Solve (PM-FEAT-043)
│       ├── prompt_ab_harness.py    # Multi-Variant Prompt A/B & Coherence (PM-FEAT-044)
│       ├── script_supervisor.py    # On-Set Script Supervisor & Dailies Ledger (PM-FEAT-045)
│       ├── foley_me_delivery.py    # Foley Contact-Frame & International M&E QC (PM-FEAT-046)
│       ├── rights_claims_clearance.py # BLA Claims, Clearcast & Rights Clearance (PM-FEAT-047)
│       ├── power_dmx_sustainability.py # 3-Phase Power, DMX512 & Carbon Telemetry (PM-FEAT-048)
│       ├── vfx_turnover.py         # VFX Shot Turnover, Pull ALE & ShotGrid Bids (PM-FEAT-049)
│       ├── insurance_wrap_actuals.py # Production Insurance COI, Guild Fringe & Wrap Variance (PM-FEAT-050)
│       ├── editorial_conform.py    # Broadcast Ad-ID, FFOA Conform & VAST 4.2 Trafficking (PM-FEAT-051)
│       ├── brand_revision_engine.py # Brand Safety Guardrails & Revision Patch Engine (PM-FEAT-052)
│       ├── dco_campaign_matrix.py  # DCO Campaign Matrix & Variant Trafficking (PM-FEAT-053)
│       ├── audio_aaf_turnover.py   # Pro Tools AAF Turnover & Picture-Lock Recon (PM-FEAT-054)
│       ├── equipment_rental.py     # Camera/G&E Equipment Rental & Truck-Pack Logistics (PM-FEAT-055)
│       ├── casting_hmu_residuals.py # Casting Roster, HMU Continuity & SAG-AFTRA Residuals (PM-FEAT-056)
│       ├── temporal_identity_qa.py # Cross-Shot GenAI Identity Lock & Drift QA (PM-FEAT-057)
│       ├── crew_payroll_comms.py   # Below-the-Line Crew Roster, Overtime & Walkie Comms (PM-FEAT-058)
│       ├── product_packshot_lookdev.py # Hero Product Packshot Lock, OCR & PBR Look-Dev (PM-FEAT-059)
│       ├── production_finance_rebates.py # Cash-Flow 50/25/25, PO Encumbrance & Tax Rebates (PM-FEAT-060)
│       ├── production_sound_acoustics.py # Production Sound Mixing, Acoustics & BWF iXML (PM-FEAT-075)
│       ├── content_security_tpn.py # MPA TPN Content Security & Watermarking (PM-FEAT-076)
│       ├── set_medic_health.py     # Set Medic WBGT, Wind Chill, NIOSH Noise & EMS Readiness (PM-FEAT-077)
│       ├── ocio_aces_pipeline.py   # OpenColorIO OCIO v2.4 / ACES 2.0 Pipeline & .ocio Config (PM-FEAT-078)
│       ├── transportation_fleet.py # Production Transportation, DOT Bridge/Axle, FMCSA HOS & .geojson Routes (PM-FEAT-079)
│       ├── camera_exposure_photometry.py # Camera Exposure, Incident Photometry, EMVA 1288 SNR & Pan-Judder (PM-FEAT-080)
│       └── ...                     # Specialized tools (PM-FEAT-002..024, 031..032, 061..074)
├── skills/
│   ├── gemini-omni-prompting/      # 7-Point Gemini Omni Prompting Specification
│   ├── omni-movie-director/        # ADK 2.0 Director Orchestration Skill
│   └── omni-product-council/       # Autonomous 4-Persona Product Council Skill
├── examples/                       # Canonical Showcase Bundles
├── scripts/
│   ├── run_daily_council.py        # Daily Autonomous Council Routine
│   ├── generate_architecture_svg.py # Nano Banana Architecture Diagram Generator
│   └── publish_github.sh           # GitHub publishing automation
├── docs/
│   ├── assets/                     # Vector diagrams & visual media
│   └── council_reports/            # Automated council audit reports
└── tests/
    └── test_director_suite.py      # Full Pytest Verification Suite
```

---

## 12. License & Credits

Developed for the Google Gemini Omni & ADK 2.0 cinematic ecosystem.  
Target Repository: [spiralspectra/omniskill](https://github.com/spiralspectra/omniskill)
