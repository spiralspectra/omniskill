# OpenTimelineIO & Cross-Department Coherence Report — Cyberpunk Neon-Lit High-Speed Electric M

- **OTIO Schema Version**: `OTIO_0.16_COMPAT`
- **Domain Archetype**: `automotive_robotics`
- **Frame Rate / Total Frames**: `24 fps` / `240 frames`
- **Coherence Score**: `100.0 / 100.0`
- **Conflicts / Warnings**: `0` / `0`
- **Shoot-Day Ready**: `True`
- **OTIO SHA-256**: `7eae30bb2f3424a58398c070f05bc62c012b93120b3549cff3262aa861c0e53b`

## 7-Track OpenTimelineIO Assembly
| Track | Kind | Clips | Markers | Frames (24fps) |
|---|---|---|---|---|
| `V1_Picture_Master` | Video | 2 | 21 | 240 |
| `V2_VFX_GFX_Overlay` | Video | 2 | 3 | 240 |
| `A1_Dialogue` | Audio | 0 | 0 | 240 |
| `A2_Foley_SFX` | Audio | 2 | 0 | 240 |
| `A3_Ambience` | Audio | 2 | 0 | 240 |
| `A4_Music_Score` | Audio | 2 | 1 | 240 |
| `A5_Audio_Description` | Audio | 2 | 2 | 240 |

## 15-Pair Cross-Department Coherence Matrix
| Check ID | Pair | Status | Measured | Bound | Remediation |
|---|---|---|---|---|---|
| `CHK-01-OPTICS-DOF` | `optics_vs_dof` | `PASS` | 4.0mm / 0.0T | <= 8.0mm / <= 1.4T | None |
| `CHK-02-KELVIN-BLOCKING` | `lighting_kelvin_vs_blocking` | `PASS` | 0K | <= 500K & DMX col=0 & rig watts synced | None |
| `CHK-03-AUDIO-SPOTTING` | `audio_stems_vs_spotting` | `PASS` | LUFS 1.0 / 0.00 WPS | LUFS <= 2.5 / WPS <= 2.5 | None |
| `CHK-04-REFRAME-GRAPHICS` | `reframe_vs_graphics_blocking` | `PASS` | 9:16+16:9 CLEAR | y in [0.14, 0.64], x in [0.06, 0.80], 9:16 cleared, legal hold <= endcard margin | None |
| `CHK-05-MODEB-ECONOMICS` | `mode_b_vs_runtime_economics` | `PASS` | 10s / $7.75 | Mode B <= 40s & est <= $50.00 | None |
| `CHK-06-AICP-COMPUTE` | `aicp_post_vs_render_compute` | `PASS` | $39520.00 | >= $7.75 | None |
| `CHK-07-C2PA-SAFETY` | `c2pa_vs_cast_safety` | `PASS` | CLEARED | 2026 Model Matrix + consents + QC + JSA cleared | None |
| `CHK-08-VFX-TURNOVER-PLATES` | `vfx_turnover_vs_editorial_aicp` | `PASS` | 2 shots / $4,340 vs $12,350 | handles >= 8f, .chan & cleanplates synced, bid <= $12,350 | None |
| `CHK-09-INSURANCE-WRAP-VARIANCE` | `insurance_wrap_vs_risk_budget` | `PASS` | coi_cleared=True, status=UNDER_BUDGET | all_coi_eo_cleared=True & wrap_status != OVERRUN_HOLD | None |
| `CHK-10-EDITORIAL-CONFORM-TIMECODE` | `editorial_conform_vs_vfx_qc_timecode` | `PASS` | max_drift=0f, locked=True, scenes=2 | max_drift_frames=0 & conform_locked=True & VFX/QC aligned | None |
| `CHK-11-BRAND-GUARDRAIL-PATCH-SYNC` | `brand_guardrail_vs_review_patch_sync` | `PASS` | score=100.0, blocks=0, applied_patches=0 | blocking_violations_count=0 & applied patches synced | None |
| `CHK-12-DCO-MATRIX-RENDER-RIGHTS` | `dco_matrix_vs_render_rights` | `PASS` | variants=12, dedup_pct=81.2%, blocked=0 | all_variants_cleared=True & blocked_variants_count=0 & unique<=naive | None |
| `CHK-13-AUDIO-TURNOVER-EDITORIAL-CONFORM` | `audio_turnover_vs_editorial_conform` | `PASS` | sr=48000Hz, handle=120f, zero_drift=True | audio_handle_frames>=120 & sample_sync_drift_ms<=0.5 & zero_drift_verified=True | None |
| `CHK-14-EQUIPMENT-RENTAL-BUDGET-COI` | `equipment_rental_vs_budget_coi` | `PASS` | repl=$1,680,000 <= COI=$2,000,000, rental=$53,850 vs SecE=$68,913 | replacement_value <= Equipment Floater COI & rental_cost <= AICP Section E | None |
| `CHK-15-CASTING-HMU-DCO-TURNAROUND` | `casting_hmu_vs_dco_turnaround` | `PASS` | turnaround_ok=True, c2pa=True, cost=$7,400 vs SecH=$9,633 | turnaround_ok=True & all_c2pa_consented=True & total_casting_cost_usd <= aicp_section_h_cap_usd | None |
