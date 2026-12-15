---
name: omni-product-council
description: Convene the Senior Product Manager and autonomous 4-persona Product Council (FDE, Agent Systems Engineer, Agent Strategist, UX/UI Designer) to recommend and implement daily product features, audit production bundles, verify 2026 Model Matrix compliance, and cut daily version releases for Omni Movie Director.
---

# Omni Product Council & Senior Product Manager Skill (`omni-product-council` — `v2.37.0`)

The **Omni Product Council** is an autonomous multi-agent product and governance board established to drive daily feature innovation and maintain production excellence across all facets of the Omni Movie Director cinematic production suite (**74 shipped PM capabilities**, **33 OTIO cross-department coherence checks**, **282 RFC 8493 BagIt-sealed artifacts**, **280 zero-leak telemetry `SAFE_KEYS`**, and **71 Command Palette commands** as of `v2.37.0`).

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
- **Runtime Health & Doctor (10 pts)**: Validates Python version ($\ge 3.11$), required packages, write access, `artifact_telemetry_parity` (`282` artifacts / `280` safe keys), and `version_metadata_parity` (`21` sources) via `omni doctor`.
- **Model Matrix Compliance (5 pts)**: Guarantees strict 2026 Model Matrix adherence (`gemini-4-argon`, `gemini-3.8-flash`, `gemini-3-pro-image`, `gemini-omni-1.1-flash-preview`). Rejects any unapproved legacy model strings across code, prompts, and manifests.
- **Zero-Leak Telemetry, BagIt & Bible Ingestion (10 pts)**: Ensures execution telemetry is written to `telemetry.json` with zero API key leaks (including email redaction, truncated PEM private-key sanitization in `SECRET_PATTERN`, fail-closed integer/float telemetry coercion, and synchronous atomic buffer flushing via `buffer_event`/`flush_buffered_events`), validates fail-closed JSON `null` handling, RFC 8493 BagIt SHA-256 verification (`omni verify-bundle`, including `.bvh` `text/plain` MIME & routing plus v2.36/v2.37 high-speed tabletop, video village signal, grip crane rigging, and scenic construction bundles), standalone CLI exports without `--format`, and arbitrary Bible JSON ingestion via `--bible-file`.

### 2. Agent Systems Engineer (`council-agent-engineer`, 25 Points)
- **Pydantic Contract Invariants (10 pts)**: Verifies `MasterProductionBible` schema validity (finite floats, positive indices), 3-reference video ceiling, wardrobe polarity locks, stunt/SFX physics (`WLL >= 10.0x`, OSHA haze `<= 5.0 mg/m³`, sync `<= 20.0ms`), attention/saliency invariants (9:16 safe-zone lock, ABCD scorecard), Nano Banana Multi-Layer Storyboard Decomposition (`PM-FEAT-063`), Post-Production CPM Finishing Schedule (`PM-FEAT-064`), Picture Car Fleet & Rolling Roadblock ITC Logistics (`PM-FEAT-065`), Volumetric LiDAR Scanning & 4D Digital Doubles (`PM-FEAT-066`), Underwater Cinematography & Marine Logistics (`PM-FEAT-067`), Meteorological Tracking & Atmospheric Magic-Hour Forecasting (`PM-FEAT-068`), Production RF Spectrum Coordination, IMD3 Intermodulation Physics & Master Clock Genlock Engine (`PM-FEAT-069`), Motion Capture Optical Volume Calibration, Skeletal Retargeting Kinematics & HMC Facial Capture Engine (`PM-FEAT-070`), High-Speed Tabletop Cinematography, Macro Bellows Optics & Flicker/Thermal Safety Engine (`PM-FEAT-071`), Video Village Signal Topology, 12G-SDI / SMPTE ST 2110 IP Routing & Reference Monitor Calibration Engine (`PM-FEAT-072`), Precision Grip, Technocrane, Dolly Track & Stabilized Remote Head Structural Physics Engine (`PM-FEAT-073`: crane reach/payload physics, dynamic overturning moment safety factor `>= 1.5x` Mode A / `>= 2.0x` Mode B, track ground bearing pressure PSI, high-wind `35 mph` hold gating with `WEATHER_WIND_HOLD`, 3-axis remote head payload torque, and cable-cam tension catenary sag math), and Scenic Construction, Platform/Flat Engineering, NFPA 701 Fire-Marshal & Stage HVAC Thermal-Acoustic Engine (`PM-FEAT-074`: platform live/dead load deflection `<= L/360`, wall flat wind sail overturning resistance, NFPA 701 flame-retardant certification with `FIRE_MARSHAL_NFPA701_HOLD`, stage HVAC NC noise rating `<= NC-25` Mode A / `<= NC-20` Mode B, thermal CFM air exchange, and power feed distribution disconnect safety).
- **7-Point Prompt Standards, OTIO Coherence & Healing (10 pts)**: Enforces clean prose without markdown/HTML headers, zero-false-positive PII/SPI redaction (`redact_pii_spi`: email, non-555 phone, strict SSA SSN, Luhn PAN), 100% stripping of `[GRIP_CRANE:]` / `[SET_CONSTRUCTION:]` / `[HIGH_SPEED_TABLETOP:]` / `[VIDEO_VILLAGE:]` / `[RF_SPECTRUM:]` / `[MOCAP_VOLUME:]` / `[UNDERWATER_MARINE:]` / `[METEOROLOGICAL_FORECAST:]` / `[PICTURE_CAR:]` / `[VOLUMETRIC_SCAN:]` / `[STORYBOARD_LAYERS:]` / `[POST_CPM:]` / `[STUNT_SFX:]` / `[ATTENTION_QA:]` / `[PACKSHOT_LOCK:]` telemetry tokens before inference, max 3 action beats per 10s window, CRAFT camera completeness, `CHK-01`..`CHK-33` cross-department OTIO coherence (`CHK-32`, `CHK-33`) + auto-reconciliation, self-healing loop early-return/break guards, and `bundle.audit_reports` compliance (`grip_crane_compliant`, `set_construction_compliant`, `high_speed_tabletop_compliant`, `video_village_compliant`, `rf_spectrum_compliant`, `mocap_volume_compliant`, `underwater_marine_compliant`, `meteorological_forecast_compliant`, `picture_car_compliant`, `volumetric_scan_compliant`).
- **Zero-Video-Before-Storyboard (5 pts)**: Ensures dry-run simulation mode generates SVG/storyboard plates without premature API video credit consumption; enforces strictly approved `gemini-3-pro-image` across the shipped Nano Banana Multi-Layer Storyboard Decomposition, Alpha-Cutout Matte Masks & Editable-SVG Parallax Engine (`PM-FEAT-063`).

### 3. Agent Strategist (`council-strategist`, 25 Points)
- **Commercial Domain Alignment (10 pts)**: Validates brief classification and domain calibration across all 6 commercial archetypes (`automotive_robotics`, `culinary_asmr`, `luxury_fashion`, `kinetic_action`, `tech_hardware`, `architectural_sanctuary`) including Packshot PBR Look-Dev (`PM-FEAT-059`), 50/25/25 Production Finance & Tax Rebates (`PM-FEAT-060`), Stunt/SFX Physics (`PM-FEAT-061`), Creative Attention/ABCD Saliency (`PM-FEAT-062`), Multi-Layer Storyboard Decomposition (`PM-FEAT-063`), Post-Production Critical-Path Finishing Schedule (`PM-FEAT-064`), Picture Car Fleet & Rolling Roadblock ITC (`PM-FEAT-065`), Volumetric LiDAR & 4D Digital Doubles (`PM-FEAT-066`), Underwater Cinematography & Marine Logistics (`PM-FEAT-067`), Meteorological Tracking & Atmospheric Magic-Hour Forecasting (`PM-FEAT-068`), RF Spectrum Coordination & Genlock Sync (`PM-FEAT-069`), Motion Capture Optical Volume & Skeletal Retargeting (`PM-FEAT-070`), High-Speed Tabletop Cinematography & Macro Bellows Optics (`PM-FEAT-071`), Video Village Signal Topology & Reference Monitor Calibration (`PM-FEAT-072`), Precision Grip, Technocrane & Remote Head Physics (`PM-FEAT-073`), and Scenic Construction, Platform Engineering & Stage HVAC (`PM-FEAT-074`).
- **Storytelling Mode Integrity (10 pts)**: Validates narrative arc in Mode A (parallel montage cuts, saccade `<= 0.45`, parallax `<= 14.0%/s`, parallel VFX concurrency, static tank water, LED volume virtual weather, standard RF fade margin & MoCap bounds, high-speed flicker `<= 3.0%`, video village latency `<= 83.3 ms`, grip crane safety factor `>= 1.5x`, stage HVAC `<= NC-25`) or Mode B (continuous unbroken `+10s` extensions up to 40s, cumulative haze `<= 5.0 mg/m³`, saccade `<= 0.25`, parallax `<= 7.5%/s`, Z-handoff `<= 0.35m`, serialized VFX with `+25%` color/stabilization buffer, open-water surge/drift vector reconciliation, continuous real-world ephemeris solar tracking, tightened RF fade margin + strict PTP/tri-level genlock lock banning `free_run_internal`, tightened MoCap triangulation RMSE / foot-skate / high-FPS tracking, flicker-free DC LED or 1000Hz HMI ballasts with `<= 1.0%` flicker & cumulative thermal dwell budget across scenes, `<= 41.7 ms` glass-to-glass latency / `<= 70%` ST 2110 fabric with PTP ST 2059 parity & zero `proxy_wifi_hls`, unbroken Technocrane continuous sweep stability with `>= 2.0x` overturning safety factor, cable-cam continuous catenary tension, silent stage HVAC `<= NC-20` acoustic threshold, and verified NFPA 701 scenic flame certification).
- **Sonic & Provenance Architecture (5 pts)**: Verifies dynamic BGM blueprints (BPM, key signature, stems), tactile diegetic audio specs, and C2PA / SynthID provenance readiness.

### 4. UX/UI Storyboard Designer (`council-ux-designer`, 25 Points)
- **Cinema Animatic & SMPTE Scrubber (10 pts)**: Checks `#btn-play-animatic`, `#smpte-timecode` (24fps), draggable `.scrubber-track`, and live playhead-synced specialist HUDs including `[Shift+F10]` `#modal-grip-crane-rigging` (`#grip-crane-stability-svg`), `[Shift+F1]` `#modal-set-construction-scenic` (`#set-construction-hvac-svg`), `[Shift+F2]` `#modal-picture-car` (`#picture-car-convoy-svg`), `[Shift+F3]` `#modal-high-speed-tabletop`, `[Shift+F4]` `#modal-volumetric-scan` (`#lidar-point-cloud-svg`), `[Shift+F5]` `#modal-underwater-marine` (`#underwater-depth-svg`), `[Shift+F6]` `#modal-meteorological-forecast` (`#solar-ephemeris-svg`), `[Shift+F7]` `#modal-rf-spectrum` (`#rf-spectrum-waterfall-svg`), `[Shift+F8]` `#modal-mocap-volume` (`#mocap-volume-stage-svg`), `[Shift+F9]` `#modal-video-village-signal`, `[F3]` `#modal-storyboard-layers` (`#storyboard-layers-parallax-svg`), `[F6]` `#modal-stunt-sfx` (`#stunt-sfx-physics-svg`), `[F7]` `#modal-attention-saliency` (`#attention-saliency-svg`), and `[F10]` `#modal-post-schedule-cpm` (`#post-schedule-cpm-svg`).
- **Dynamic Beat Timeline, Command Palette & Audit Drawer (5 pts)**: Validates dynamic beat rows matching `len(scene.action_beats)` with color-coded audio cues (`[Dialogue]`, `[SFX]`, `[Ambience]`, `[Music]`), 71-command Command Palette registration (including `'gripcranerigging'`, `'setconstructionscenic'`, `'highspeedtabletop'`, `'videovillagesignal'`, `'rfspectrumsync'`, `'mocapvolume'`, `'underwatermarine'`, `'meteorologicalforecast'`, `'picturecar'`, `'volumetricscan'`, `'storyboardlayers'`, `'postschedulecpm'`, `'stuntsfx'`, `'attentionsaliency'`, etc.), Centralized HUD Hotkey Registry (`window.__OMNI_HOTKEY_REGISTRY__`, `window.registerHudHotkey`) with consolidated non-colliding `F1`/`Shift+F1`, `F2`/`Shift+F2`, `F3`/`Shift+F3`, `F4`/`Shift+F4`, `F5`/`Shift+F5`, `F6`/`Shift+F6`, `F7`/`Shift+F7`, `F8`/`Shift+F8`, `F9`/`Shift+F9`, and `F10`/`Shift+F10` dispatch, and per-scene expandable `.audit-drawer`.
- **Accessibility, XSS Safety & Non-Blocking Feedback (10 pts)**: Verifies WCAG 2.2 AA compliance (`role="dialog"`, `aria-modal="true"`, `aria-expanded`, `aria-live="polite"`, `:focus-visible`, focus restoration & `registerHudModal()` modal-to-modal isolation including `#modal-grip-crane-rigging`, `#modal-set-construction-scenic`, `#modal-high-speed-tabletop`, and `#modal-video-village-signal`), non-colliding hotkeys (`F1`–`F10`, `Shift+F1`–`Shift+F10`, `Space`, `1-3`, `T`, `E`), one-click `#btn-export-bible` JSON export, single-pass XSS-safe script injection, leading-whitespace CSV formula neutralization, RFC 5545 `.ics` CRLF injection hardening, and zero blocking dialog calls (`.cinema-toast` only).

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
