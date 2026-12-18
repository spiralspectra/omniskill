---
name: omni-product-council
description: Convene the Senior Product Manager and autonomous 4-persona Product Council (FDE, Agent Systems Engineer, Agent Strategist, UX/UI Designer) to recommend and implement daily product features, audit production bundles, verify 2026 Model Matrix compliance, and cut daily version releases for Omni Movie Director.
---

# Omni Product Council & Senior Product Manager Skill (`omni-product-council` — `v2.40.0`)

The **Omni Product Council** is an autonomous multi-agent product and governance board established to drive daily feature innovation and maintain production excellence across all facets of the Omni Movie Director cinematic production suite (**80 shipped PM capabilities**, **39 OTIO cross-department coherence checks**, **306 RFC 8493 BagIt-sealed artifacts** including `.geojson` & `.ocio`, **328 zero-leak telemetry `SAFE_KEYS`**, **105 CLI optional-subsystem spec artifacts**, **24 doctor version sources**, **77 Command Palette commands**, and **417 integration & adversarial tests** as of `v2.40.0`).

Every daily cycle begins by consulting the **Senior Product Manager (`council-product-manager`)**, followed by the four specialist engineering/design personas who implement the recommended features, add end-to-end **integration tests** and **adversarial tests** (validated by a fresh-eyes `adversary` review pass), audit all 10 showcase bundles, expand the pytest verification suite, and cut a version release pushed to `origin main`.

---

## 0. Senior Product Manager Persona (`council-product-manager`)

Before the 4 scoring council personas evaluate the repository, the Council ALWAYS consults the **Senior Product Manager (`ProductManagerAgent`)** with the mandatory persona prompt:

> *"You are a world-class senior product manager that recently joined this project from a top software company. You will inspect everything about this product and recommend new features and improvements to the product council who will then implement it."*

- **Responsibilities**:
  1. Inspect the end-to-end codebase, CLI ergonomics, post-production workflows, and HTML5 dark-room animatic UX.
  2. Propose high-impact, differentiated product features (`ProductFeatureProposal`) with clear user value and acceptance criteria.
  3. Hand off the prioritized feature specs to the 4 Product Council personas to implement, test in `tests/test_director_suite.py`, and release with a semantic version bump (`vX.Y.Z`).

---

## 1. Council Persona Composition & 100-Point Rubric

The Council convenes four specialized personas, each evaluating up to 25 points for a total composite score of 100 points:

### 1. Forward Deployed Engineer (`council-fde`, 25 Points)
- **Runtime Health & Doctor (10 pts)**: Validates Python version ($\ge 3.11$), required packages, write access, `artifact_telemetry_parity` (`306` artifacts / `328` safe keys / `105` CLI spec artifacts), and dynamically discovered `version_metadata_parity` (`24` sources, scanning all `html_hud_v2*.py >= v229`) via `omni doctor`.
- **Model Matrix Compliance (5 pts)**: Guarantees strict 2026 Model Matrix adherence (`gemini-4-argon`, `gemini-3.8-flash`, `gemini-3-pro-image`, `gemini-omni-1.1-flash-preview`). Rejects any unapproved legacy model strings across code, prompts, and manifests.
- **Zero-Leak Telemetry, BagIt & Bible Ingestion (10 pts)**: Ensures execution telemetry is written to `telemetry.json` with zero API key leaks (including email redaction, truncated PEM private-key sanitization in `SECRET_PATTERN`, fail-closed integer/float telemetry coercion, and synchronous atomic buffer flushing via `buffer_event`/`flush_buffered_events`), validates fail-closed JSON `null` handling, symlink-hardened RFC 8493 BagIt SHA-256 verification (`omni verify-bundle` rejecting in-bundle file & intermediate-directory symlinks, `.geojson` `application/geo+json` & `.bvh`/`.ocio` `text/plain` MIME & routing plus v2.36..v2.40 bundles), `omni export --list-formats [--json]` discovery, standalone CLI exports without `--format` (`--transportation-fleet`, `--camera-exposure`, `--set-medic`, `--ocio-aces`, etc.), and arbitrary Bible JSON ingestion via `--bible-file`.

### 2. Agent Systems Engineer (`council-agent-engineer`, 25 Points)
- **Pydantic Contract Invariants (10 pts)**: Verifies `MasterProductionBible` schema validity (finite floats, positive indices, canonical `is_mode_b()`), 3-reference video ceiling, wardrobe polarity locks, stunt/SFX physics (`WLL >= 10.0x`, OSHA haze `<= 5.0 mg/m³`, sync `<= 20.0ms`), attention/saliency invariants (9:16 safe-zone lock, ABCD scorecard), Nano Banana Multi-Layer Storyboard Decomposition (`PM-FEAT-063`), Post-Production CPM Finishing Schedule (`PM-FEAT-064`), Picture Car Fleet & Rolling Roadblock ITC Logistics (`PM-FEAT-065`), Volumetric LiDAR Scanning & 4D Digital Doubles (`PM-FEAT-066`), Underwater Cinematography & Marine Logistics (`PM-FEAT-067`), Meteorological Tracking & Atmospheric Magic-Hour Forecasting (`PM-FEAT-068`), Production RF Spectrum Coordination, IMD3 Intermodulation Physics & Master Clock Genlock Engine (`PM-FEAT-069`), Motion Capture Optical Volume Calibration, Skeletal Retargeting Kinematics & HMC Facial Capture Engine (`PM-FEAT-070`), High-Speed Tabletop Cinematography, Macro Bellows Optics & Flicker/Thermal Safety Engine (`PM-FEAT-071`), Video Village Signal Topology, 12G-SDI / SMPTE ST 2110 IP Routing & Reference Monitor Calibration Engine (`PM-FEAT-072`), Precision Grip, Technocrane, Dolly Track & Stabilized Remote Head Structural Physics Engine (`PM-FEAT-073`), Scenic Construction, Platform/Flat Engineering, NFPA 701 Fire-Marshal & Stage HVAC Thermal-Acoustic Engine (`PM-FEAT-074`), Production Sound Mixing, Room Acoustics, Boom/Lav Phase & BWF iXML Sound-Roll Engine (`PM-FEAT-075`), MPA TPN v5.1 App/Cloud/Physical Content Security, C2PA Manifest Seals & Sightline Telephoto Shielding Engine (`PM-FEAT-076`), Set Medic & Occupational Physiology Engine (`PM-FEAT-077`), OpenColorIO OCIO v2.4 / ACES 2.0 Pipeline (`PM-FEAT-078`), Production Transportation, Fleet Axle/DOT Bridge Weight, FMCSA HOS & Basecamp Swept-Path Engine (`PM-FEAT-079`: Federal Bridge Gross Weight Formula & single/tandem axle limits with `DOT_BRIDGE_OVERWEIGHT_HOLD`, FMCSA 49 CFR Part 395 HOS 11h/14h/10h/70h federal ceilings with `FMCSA_HOS_VIOLATION_HOLD`, Ackermann swept-path clearance & curb footprint with `BASECAMP_ACCESS_BLOCKED_HOLD`, unit-move curfew & EV/HVO CO2e accounting with `UNIT_MOVE_CURFEW_HOLD`, and RFC 7946 `basecamp_fleet_route.geojson`), and Camera Exposure, Incident Photometry, Optical ND/IR-Cut Stack, EMVA 1288 SNR & Pan-Judder Engine (`PM-FEAT-080`: incident photometry & highlight headroom with `SENSOR_HIGHLIGHT_CLIP_HOLD`, Airy disk diffraction `DIFFRACTION_SOFTENING_HOLD` & IRND `IR_POLLUTION_CONTAMINATION_HOLD`, EMVA 1288 sensor SNR/DR with `LOW_LIGHT_SNR_COLLAPSE_HOLD`, and ASC critical pan-judder ratio with `PAN_JUDDER_STROBING_HOLD`).
- **7-Point Prompt Standards, OTIO Coherence & Healing (10 pts)**: Enforces clean prose without markdown/HTML headers, zero-false-positive PII/SPI redaction (`redact_pii_spi`: email, non-555 phone, strict SSA SSN, Luhn PAN), 100% stripping of `[TRANSPORT_FLEET:]` / `[CAMERA_EXPOSURE:]` / `[SET_MEDIC:]` / `[OCIO_ACES:]` / `[PRODUCTION_SOUND:]` / `[CONTENT_SECURITY:]` / `[GRIP_CRANE:]` / `[SET_CONSTRUCTION:]` / `[HIGH_SPEED_TABLETOP:]` / `[VIDEO_VILLAGE:]` / `[RF_SPECTRUM:]` / `[MOCAP_VOLUME:]` / `[UNDERWATER_MARINE:]` / `[METEOROLOGICAL_FORECAST:]` / `[PICTURE_CAR:]` / `[VOLUMETRIC_SCAN:]` / `[STORYBOARD_LAYERS:]` / `[POST_CPM:]` / `[STUNT_SFX:]` / `[ATTENTION_QA:]` / `[PACKSHOT_LOCK:]` telemetry tokens before inference, max 3 action beats per 10s window, CRAFT camera completeness, `CHK-01`..`CHK-39` cross-department OTIO coherence (`CHK-38`, `CHK-39`) + auto-reconciliation, self-healing loop early-return/break guards, and `bundle.audit_reports` compliance (`transportation_fleet_compliant`, `camera_exposure_compliant`, `set_medic_compliant`, `ocio_aces_compliant`, `production_sound_compliant`, `content_security_compliant`, `grip_crane_compliant`, `set_construction_compliant`, `high_speed_tabletop_compliant`, `video_village_compliant`, `rf_spectrum_compliant`, `mocap_volume_compliant`, `underwater_marine_compliant`, `meteorological_forecast_compliant`, `picture_car_compliant`, `volumetric_scan_compliant`).
- **Zero-Video-Before-Storyboard (5 pts)**: Ensures dry-run simulation mode generates SVG/storyboard plates without premature API video credit consumption; enforces strictly approved `gemini-3-pro-image` across the shipped Nano Banana Multi-Layer Storyboard Decomposition, Alpha-Cutout Matte Masks & Editable-SVG Parallax Engine (`PM-FEAT-063`).

### 3. Agent Strategist (`council-strategist`, 25 Points)
- **Commercial Domain Alignment (10 pts)**: Validates brief classification and domain calibration across all 6 commercial archetypes (`automotive_robotics`, `culinary_asmr`, `luxury_fashion`, `kinetic_action`, `tech_hardware`, `architectural_sanctuary`) including Packshot PBR Look-Dev (`PM-FEAT-059`), 50/25/25 Production Finance & Tax Rebates (`PM-FEAT-060`), Stunt/SFX Physics (`PM-FEAT-061`), Creative Attention/ABCD Saliency (`PM-FEAT-062`), Multi-Layer Storyboard Decomposition (`PM-FEAT-063`), Post-Production Critical-Path Finishing Schedule (`PM-FEAT-064`), Picture Car Fleet & Rolling Roadblock ITC (`PM-FEAT-065`), Volumetric LiDAR & 4D Digital Doubles (`PM-FEAT-066`), Underwater Cinematography & Marine Logistics (`PM-FEAT-067`), Meteorological Tracking & Atmospheric Magic-Hour Forecasting (`PM-FEAT-068`), RF Spectrum Coordination & Genlock Sync (`PM-FEAT-069`), Motion Capture Optical Volume & Skeletal Retargeting (`PM-FEAT-070`), High-Speed Tabletop Cinematography & Macro Bellows Optics (`PM-FEAT-071`), Video Village Signal Topology & Reference Monitor Calibration (`PM-FEAT-072`), Precision Grip, Technocrane & Remote Head Physics (`PM-FEAT-073`), Scenic Construction, Platform Engineering & Stage HVAC (`PM-FEAT-074`), Production Sound Mixing & Room Acoustics (`PM-FEAT-075`), MPA TPN Content Security & Sightline Perimeter (`PM-FEAT-076`), Set Medic & Occupational Physiology (`PM-FEAT-077`), OpenColorIO OCIO v2.4 / ACES 2.0 Pipeline (`PM-FEAT-078`), Production Transportation, Basecamp Fleet & FMCSA HOS Logistics (`PM-FEAT-079`), and Camera Exposure, Incident Photometry & EMVA 1288 SNR (`PM-FEAT-080`).
- **Storytelling Mode Integrity (10 pts)**: Validates narrative arc in Mode A (parallel montage cuts, saccade `<= 0.45`, parallax `<= 14.0%/s`, parallel VFX concurrency, static tank water, LED volume virtual weather, standard RF fade margin & MoCap bounds, high-speed flicker `<= 3.0%`, video village latency `<= 83.3 ms`, grip crane safety factor `>= 1.5x`, stage HVAC `<= NC-25`, sound noise floor `<= 42.0 dBA`, TPN score `>= 85.0`, Set Medic WBGT `<= 28.0°C` / WC `>= -10.0°C` / noise dose `<= 100%` / trauma ETA `<= 15 min`, OCIO IDT cond `<= 4.5` / WP err `<= 0.010` / SSI `>= 75` / TLCI `>= 85` / AP1 excursion `<= 1.00` / CV/stop `>= 64`, Transportation GVWR `<= 95%` / HOS `<= 10h` drive / horizontal clearance `>= 1.0m` / curb `<= 95%` / range `>= 25%`, Camera Exposure `|ΔEV| <= 0.50` / clip `<= 0.50` / Airy `<= 1.80` / SNR `>= 32 dB` / DR `>= 12.0` stops / pan judder `<= 1.00`) or Mode B (continuous unbroken `+10s` extensions up to 40s, cumulative haze `<= 5.0 mg/m³`, saccade `<= 0.25`, parallax `<= 7.5%/s`, Z-handoff `<= 0.35m`, serialized VFX with `+25%` color/stabilization buffer, open-water surge/drift vector reconciliation, continuous real-world ephemeris solar tracking, tightened RF fade margin + strict PTP/tri-level genlock lock banning `free_run_internal`, tightened MoCap triangulation RMSE / foot-skate / high-FPS tracking, flicker-free DC LED or 1000Hz HMI ballasts with `<= 1.0%` flicker & cumulative thermal dwell budget across scenes, `<= 41.7 ms` glass-to-glass latency / `<= 70%` ST 2110 fabric with PTP ST 2059 parity & zero `proxy_wifi_hls`, unbroken Technocrane continuous sweep stability with `>= 2.0x` overturning safety factor, cable-cam continuous catenary tension, silent stage HVAC `<= NC-20` acoustic threshold, verified NFPA 701 scenic flame certification, pristine sound noise floor `<= 35.0 dBA` with dialogue SNR `>= 28 dB` & phase delay `<= 0.50 ms`, strict zero-trust MPA TPN score `>= 95.0` with 100% NDA/seal coverage & C2PA manifest sealing, Mode B Set Medic WBGT `<= 26.0°C` / WC `>= -5.0°C` / noise dose `<= 80%` / trauma ETA `<= 12 min`, Mode B OCIO IDT cond `<= 3.5` / WP err `<= 0.005` / SSI `>= 82` / TLCI `>= 90` / AP1 excursion `<= 0.92` / CV/stop `>= 128`, Mode B Transportation GVWR `<= 90%` / HOS `<= 9h` drive / horizontal clearance `>= 1.5m` / curb `<= 85%` / range `>= 35%`, and Mode B Camera Exposure `|ΔEV| <= 0.25` / clip `<= 0.20` / inter-scene jump `<= 0.33` / Airy `<= 1.50` / SNR `>= 35 dB` / DR `>= 13.5` stops / pan judder `<= 0.85`).
- **Sonic & Provenance Architecture (5 pts)**: Verifies dynamic BGM blueprints (BPM, key signature, stems), tactile diegetic audio specs, and C2PA / SynthID provenance readiness.

### 4. UX/UI Storyboard Designer (`council-ux-designer`, 25 Points)
- **Cinema Animatic & SMPTE Scrubber (10 pts)**: Checks `#btn-play-animatic`, `#smpte-timecode` (24fps), draggable `.scrubber-track`, scrollable `.dept-tray` UX, and live playhead-synced specialist HUDs including `[Alt+Shift+F5]` `#modal-transportation-fleet` (`#transportation-fleet-svg`), `[Alt+Shift+F6]` `#modal-camera-exposure-photometry` (`#camera-exposure-snr-svg`), `[Alt+Shift+F3]` `#modal-set-medic-health` (`#set-medic-physiology-svg`), `[Alt+Shift+F4]` `#modal-ocio-aces-pipeline` (`#ocio-aces-gamut-svg`), `[Alt+Shift+F1]` `#modal-production-sound` (`#production-sound-acoustics-svg`), `[Alt+Shift+F2]` `#modal-content-security-tpn` (`#content-security-tpn-svg`), `[Shift+F10]` `#modal-grip-crane-rigging` (`#grip-crane-stability-svg`), `[Shift+F1]` `#modal-set-construction-scenic` (`#set-construction-hvac-svg`), `[Shift+F2]` `#modal-picture-car` (`#picture-car-convoy-svg`), `[Shift+F3]` `#modal-high-speed-tabletop`, `[Shift+F4]` `#modal-volumetric-scan` (`#lidar-point-cloud-svg`), `[Shift+F5]` `#modal-underwater-marine` (`#underwater-depth-svg`), `[Shift+F6]` `#modal-meteorological-forecast` (`#solar-ephemeris-svg`), `[Shift+F7]` `#modal-rf-spectrum` (`#rf-spectrum-waterfall-svg`), `[Shift+F8]` `#modal-mocap-volume` (`#mocap-volume-stage-svg`), `[Shift+F9]` `#modal-video-village-signal`, `[F3]` `#modal-storyboard-layers` (`#storyboard-layers-parallax-svg`), `[F6]` `#modal-stunt-sfx` (`#stunt-sfx-physics-svg`), `[F7]` `#modal-attention-saliency` (`#attention-saliency-svg`), and `[F10]` `#modal-post-schedule-cpm` (`#post-schedule-cpm-svg`).
- **Dynamic Beat Timeline, Command Palette & Audit Drawer (5 pts)**: Validates dynamic beat rows matching `len(scene.action_beats)` with color-coded audio cues (`[Dialogue]`, `[SFX]`, `[Ambience]`, `[Music]`), **77-command** Command Palette registration (including `'transportationfleet'`, `'cameraexposurephotometry'`, `'setmedichealth'`, `'ocioacespipeline'`, `'productionsound'`, `'contentsecuritytpn'`, `'gripcranerigging'`, `'setconstructionscenic'`, `'highspeedtabletop'`, `'videovillagesignal'`, `'rfspectrumsync'`, `'mocapvolume'`, `'underwatermarine'`, `'meteorologicalforecast'`, `'picturecar'`, `'volumetricscan'`, `'storyboardlayers'`, `'postschedulecpm'`, `'stuntsfx'`, `'attentionsaliency'`, etc.), Centralized HUD Hotkey Registry (`window.__OMNI_HOTKEY_REGISTRY__`, `window.registerHudHotkey`) with input-guarded 3-way dispatch (`F1`–`F10`, `Shift+F1`–`Shift+F10`, `Alt+Shift+F1`–`Alt+Shift+F10`), and per-scene expandable `.audit-drawer`.
- **Accessibility, XSS Safety & Non-Blocking Feedback (10 pts)**: Verifies WCAG 2.2 AA compliance (`role="dialog"`, `aria-modal="true"`, `aria-expanded`, `aria-live="polite"`, `:focus-visible`, focus restoration & `registerHudModal()` modal-to-modal isolation including `#modal-transportation-fleet`, `#modal-camera-exposure-photometry`, `#modal-set-medic-health`, `#modal-ocio-aces-pipeline`, `#modal-production-sound`, `#modal-content-security-tpn`, `#modal-grip-crane-rigging`, `#modal-set-construction-scenic`, `#modal-high-speed-tabletop`, and `#modal-video-village-signal`), non-colliding hotkeys (`F1`–`F10`, `Shift+F1`–`Shift+F10`, `Alt+Shift+F1`–`Alt+Shift+F10`, `Space`, `1-3`, `T`, `E`), one-click `#btn-export-bible` JSON export, single-pass XSS-safe script injection, leading-whitespace CSV formula neutralization, RFC 7946 `.geojson` & YAML-injection-hardened `.ocio` output, RFC 5545 `.ics` CRLF injection hardening, and zero blocking dialog calls (`.cinema-toast` only).

---

## 2. Step-by-Step Council Audit Workflow

### Step 1: Preflight Health Diagnostics
Execute the preflight doctor check before starting pipeline operations:
```bash
omni doctor
```
Or in Python:
```python
from omni_director.doctor import run_doctor
report = run_doctor()
assert report.passed, f"Doctor failed: {report.summary}"
```

### Step 2: Generate or Ingest Production Bundle
Generate a fresh treatment from a golden preset or custom domain brief:
```bash
# Golden preset in dry-run mode
omni --preset ikea-asmr -o output/ikea_audit --council

# Or from custom domain brief
omni --prompt "Precision robotics assembling carbon-fiber hypercar chassis" -o output/robotics_audit --council
```

### Step 3: Run Multi-Persona Evaluation
Invoke `ProductCouncilOrchestrator` to audit the production bundle:
```python
from omni_director import DirectorPipeline, get_preset_bible
from omni_director.agents.council import ProductCouncilOrchestrator

pipeline = DirectorPipeline()
bundle = pipeline.run(preset_name="ikea-asmr", output_dir="output/ikea", dry_run=True)

orchestrator = ProductCouncilOrchestrator()
report = orchestrator.audit(bundle)

print(f"Council Score: {report.overall_score}/100.0 (Passed: {report.passed})")
for persona_res in report.reviews:
    print(f"  [{persona_res.persona.value}] {persona_res.score}/25.0 - {len(persona_res.findings)} findings")
```

### Step 4: Validate Quality Gates (Including Integration & Adversarial Testing)
Verify that all quality gates are satisfied:
1. `report.overall_score >= 88.0` (Target $\ge 90.0$ for showcase bundles; `--council-strict` exits with status `2` on failure)
2. `report.critical_findings_count == 0`
3. All scene prompt audit scores $\ge 90 / 100$
4. Output HTML contains `#btn-play-animatic`, `#smpte-timecode`, `.scrubber-track`, `.audit-drawer`, and zero blocking dialog calls.
5. **Integration & Adversarial Test Gate**: Every release adds both end-to-end integration tests (pipeline, CLI, NLE/BagIt export, telemetry, HTML/JS syntax, and council audit) and adversarial tests (malformed/zero/negative/boundary inputs, injection/XSS/redaction/bypass attempts, and negative failure paths) in `tests/test_director_suite.py`, reviewed by a fresh-eyes `adversary` subagent pass with all concrete findings resolved before pushing to `origin main`.

### Step 5: Verification, Version Release & Daily Routine
Run the full test suite and daily PM + council release routine:
```bash
# Pytest suite
python3 -m pytest tests/test_director_suite.py -v

# Daily Senior PM consultation, multi-archetype council routine, version release & git push
python3 scripts/run_daily_council.py --release --push
```
