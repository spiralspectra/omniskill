# OpenTimelineIO & Cross-Department Coherence Report — The Kinetic Fabric: Grounded Innovation

- **OTIO Schema Version**: `OTIO_0.16_COMPAT`
- **Domain Archetype**: `kinetic_action`
- **Frame Rate / Total Frames**: `24 fps` / `768 frames`
- **Coherence Score**: `100.0 / 100.0`
- **Conflicts / Warnings**: `0` / `0`
- **Shoot-Day Ready**: `True`
- **OTIO SHA-256**: `edc0fd5445f1442fc0d3d2be3d2eb6c887b1001210fa32ba971e8e57d3e3c51d`

## 7-Track OpenTimelineIO Assembly
| Track | Kind | Clips | Markers | Frames (24fps) |
|---|---|---|---|---|
| `V1_Picture_Master` | Video | 4 | 51 | 768 |
| `V2_VFX_GFX_Overlay` | Video | 4 | 4 | 768 |
| `A1_Dialogue` | Audio | 0 | 0 | 768 |
| `A2_Foley_SFX` | Audio | 4 | 0 | 768 |
| `A3_Ambience` | Audio | 4 | 0 | 768 |
| `A4_Music_Score` | Audio | 4 | 3 | 768 |
| `A5_Audio_Description` | Audio | 4 | 4 | 768 |

## 39-Pair Cross-Department Coherence Matrix
| Check ID | Pair | Status | Measured | Bound | Remediation |
|---|---|---|---|---|---|
| `CHK-01-OPTICS-DOF` | `optics_vs_dof` | `PASS` | 0.0mm / 2.0T | <= 15.0mm / <= 2.0T | None |
| `CHK-02-KELVIN-BLOCKING` | `lighting_kelvin_vs_blocking` | `PASS` | 400K | <= 1200K & DMX col=0 & rig watts synced | None |
| `CHK-03-AUDIO-SPOTTING` | `audio_stems_vs_spotting` | `PASS` | LUFS 1.0 / 0.00 WPS | LUFS <= 3.0 / WPS <= 2.5 | None |
| `CHK-04-REFRAME-GRAPHICS` | `reframe_vs_graphics_blocking` | `PASS` | 9:16+16:9 CLEAR | y in [0.14, 0.64], x in [0.06, 0.80], 9:16 cleared, legal hold <= endcard margin | None |
| `CHK-05-MODEB-ECONOMICS` | `mode_b_vs_runtime_economics` | `PASS` | 32s / $32.50 | Mode B <= 40s & est <= $55.00 | None |
| `CHK-06-AICP-COMPUTE` | `aicp_post_vs_render_compute` | `PASS` | $32110.00 | >= $32.50 | None |
| `CHK-07-C2PA-SAFETY` | `c2pa_vs_cast_safety` | `PASS` | CLEARED | 2026 Model Matrix + consents + QC + JSA cleared | None |
| `CHK-08-VFX-TURNOVER-PLATES` | `vfx_turnover_vs_editorial_aicp` | `PASS` | 4 shots / $8,910 vs $9,880 | handles >= 8f, .chan & cleanplates synced, bid <= $9,880 | None |
| `CHK-09-INSURANCE-WRAP-VARIANCE` | `insurance_wrap_vs_risk_budget` | `PASS` | coi_cleared=True, status=UNDER_BUDGET | all_coi_eo_cleared=True & wrap_status != OVERRUN_HOLD | None |
| `CHK-10-EDITORIAL-CONFORM-TIMECODE` | `editorial_conform_vs_vfx_qc_timecode` | `PASS` | max_drift=0f, locked=True, scenes=4 | max_drift_frames=0 & conform_locked=True & VFX/QC aligned | None |
| `CHK-11-BRAND-GUARDRAIL-PATCH-SYNC` | `brand_guardrail_vs_review_patch_sync` | `PASS` | score=100.0, blocks=0, applied_patches=0 | blocking_violations_count=0 & applied patches synced | None |
| `CHK-12-DCO-MATRIX-RENDER-RIGHTS` | `dco_matrix_vs_render_rights` | `PASS` | variants=12, dedup_pct=81.2%, blocked=0 | all_variants_cleared=True & blocked_variants_count=0 & unique<=naive | None |
| `CHK-13-AUDIO-TURNOVER-EDITORIAL-CONFORM` | `audio_turnover_vs_editorial_conform` | `PASS` | sr=48000Hz, handle=144f, zero_drift=True | audio_handle_frames>=120 & sample_sync_drift_ms<=0.5 & zero_drift_verified=True | None |
| `CHK-14-EQUIPMENT-RENTAL-BUDGET-COI` | `equipment_rental_vs_budget_coi` | `PASS` | repl=$1,620,000 <= COI=$2,000,000, rental=$46,240 vs SecE=$59,280 | replacement_value <= Equipment Floater COI & rental_cost <= AICP Section E | None |
| `CHK-15-CASTING-HMU-DCO-TURNAROUND` | `casting_hmu_vs_dco_turnaround` | `PASS` | turnaround_ok=True, c2pa=True, cost=$13,650 vs SecH=$17,784 | turnaround_ok=True & all_c2pa_consented=True & total_casting_cost_usd <= aicp_section_h_cap_usd | None |
| `CHK-16-TEMPORAL-IDENTITY-RENDER-ECONOMICS` | `temporal_identity_vs_render_economics` | `PASS` | qa_passed=True, sim=0.938, flicker=0.114, reserve=$2.60, headroom=$22.50 | temporal_qa_passed=True & estimated_retake_reserve_usd <= render_budget_headroom_usd | None |
| `CHK-17-CREW-PAYROLL-AICP-SAFETY` | `crew_payroll_vs_aicp_safety` | `PASS` | union_ok=True, turnaround_ok=True, emerg_ok=True, payroll=$62,400 vs SecB=$74,347 | union_signatory_parity_ok=True & all_turnaround_ok=True & emergency_channel_aligned=True & total_crew_payroll_usd <= aicp_section_b_cap_usd | None |
| `CHK-18-PACKSHOT-SCALE-LIGHTING` | `packshot_vs_brand_usd_reframe` | `PASS` | min_px=72.1px, max_drift=2.28%, min_containment=100.0%, ocr_ok=True | projected_label_height_px >= 18.0 & scale_drift_pct <= 5.0% & reframe_containment_pct >= 95.0% & <image_2>/Delta-E aligned | None |
| `CHK-19-FINANCE-ENCUMBRANCE-TAX` | `finance_encumbrance_vs_aicp_location` | `PASS` | po=$230,099.44/$366,307.24, trough=$91,113.84, liquidity_ok=True, jur=us_ga_entertainment | total_po_committed_usd <= aicp_grand_total_usd & min_cash_trough_usd >= 0.0 & liquidity_positive=True & jurisdiction aligned | None |
| `CHK-20-STUNT-SFX-SAFETY-COI` | `stunt_sfx_vs_safety_coi` | `PASS` | min_wll=14.7x, max_stop=0.0m, peak_haze=0.90mg/m3, cleared=True | wll_safety_factor >= 10.0x & peak_haze_mg_m3 <= 5.0 & sync_tolerance_ms <= 20.0ms & stopping_distance_m <= setback/exclusion & stunt COI cleared | None |
| `CHK-21-ATTENTION-SALIENCY-PACKSHOT-REFRAME` | `attention_saliency_vs_packshot_reframe` | `PASS` | hook=95.8, clutter=36.3, saccade=0.00, cleared=True | hook_3s >= 72.0 & brand_fix >= 22.0% & clutter <= 68.0 & saccade <= 0.45 & focal in 9:16 safe bounds | None |
| `CHK-22-STORYBOARD-LAYERS-VFX-PACKSHOT` | `storyboard_layers_vs_vfx_packshot` | `PASS` | alpha=94.4, halo=0.89%, parallax=3.31%/s, mono=True | z_monotonic & min_z_sep >= 0.15m & alpha >= 85.0 & halo <= 2.5% & parallax <= 14.0%/s & anchors <= 3 | None |
| `CHK-23-POST-CPM-FINISHING-AIRDATE` | `post_cpm_vs_finishing_airdate` | `PASS` | makespan=72.0h/168.0h, buffer=+96.0h, suite=$16,136/$32,110, status=on_schedule | makespan <= target_window_hours & air_date_buffer_hours >= 24.0h & suite_cost <= aicp_post_budget_usd & on_schedule | None |
| `CHK-24-PICTURE-CAR-STUNT-SPACING` | `kinetic_vs_stunt_rigging` | `PASS` | mu=0.72, max_braking=29.98m | min_effective_mu >= 0.10, braking <= stunt_max_stopping, planned_gap >= min_safe_gap | None |
| `CHK-25-VOLUMETRIC-SCAN-VFX-MATCHMOVE` | `volumetric_vs_vfx_matchmove` | `PASS` | density=123483.9, overlap=80.0%, rmse=1.60mm | density>=5000, overlap>=75%, consent=True, rmse bounds | None |
| `CHK-26-UNDERWATER-MARINE-SAFETY` | `underwater_vs_safety_dive_logistics` | `PASS` | depth=12.00m/30.00m, holds=0, vessel_req=True, cleared=True | underwater_marine_cleared=True, open_safety_holds=0, max_depth <= 0.80*rating, vessel_support>=1 | None |
| `CHK-27-METEOROLOGY-SOLAR-LIGHTING` | `meteorology_vs_location_scout_solar` | `PASS` | go_no_go=GO, cleared=True, max_gust=11.5m/s, lightning=False | meteorological_cleared=True, weather_go_no_go!=HOLD, gust<=15.0m/s, cover_set_standby on precip>40% or lightning | None |
| `CHK-28-RF-SPECTRUM-COMMS-GENLOCK` | `rf_spectrum_vs_comms_genlock` | `PASS` | cleared=True, imd3=0, fcc=True, margin=26.5dB, drift=0.0622f, walkies=0 | rf_spectrum_cleared=True, imd3=0, fcc_legal=True, margin>=20dB (Mode B)/15dB (Mode A), drift<=0.10f (Mode B)/<0.50f (Mode A), zero +/-0.5MHz walkie overlap, word_clock==sample_rate | None |
| `CHK-29-MOCAP-VOLUME-DIGITAL-DOUBLE-SYNC` | `mocap_volume_vs_digital_double` | `PASS` | cleared=True, fps=120, rmse=0.1315mm, skate=0.5278mm/f, torque=0.6355Nm, consent=True | mocap_capture_cleared=True, fps%24==0 (>=120 Mode B), rmse<=0.35mm (Mode B)/0.50mm (Mode A), skate<=1.0mm/f (Mode B)/2.0mm/f (Mode A), hmc_torque<=1.25Nm, all_biometric_consents_verified=True | None |
| `CHK-30-HIGH-SPEED-LIGHTING-OFFLOAD` | `high_speed_vs_lighting_offload` | `PASS` | cleared=True, peak_fps=1000, flicker=0.45%, temp=+0.14C, offload=132.7GB | high_speed_cleared=True, flicker<=1.0% (Mode B)/3.0% (Mode A), RAM>=1.25x burst or sustained stream, thermal rise <= safe cap (cumulative in Mode B) | None |
| `CHK-31-VIDEO-VILLAGE-GENLOCK-HDR` | `video_village_vs_genlock_hdr` | `PASS` | cleared=True, links=12, sdi_loss=14.8dB, st2110=0.0%, lat=15.0ms, dE=1.60 | video_village_cleared=True, SDI loss<=32.0dB, ST2110 util<=70%(B)/80%(A), PTP ST2059 locked when ST2110 active, lat<=41.7ms(B)/83.3ms(A), monitors calibrated | None |
| `CHK-32-GRIP-CRANE-METEO-STAGE` | `grip_crane_vs_meteo_stage_load` | `PASS` | cleared=True, tip_sf=3.44x, gnd=12.8kPa, sag=5.36mm, tr=0.086 | grip_crane_cleared=True, tip_sf>=2.5x(B)/2.0x(A), sag<=8mm(B)/15mm(A), floor<=80%(B)/95%(A), Tr<=0.20(B)/0.35(A), wind<=18.0m/s | None |
| `CHK-33-SCENIC-HVAC-POWER-SAFETY` | `set_construction_vs_power_hvac_safety` | `PASS` | cleared=True, struct_sf=4.64x, defl=L/3332, hvac=50.0TR, noise=24.0dBA, nfpa701=True | set_construction_cleared=True, L/d>=480(B)/360(A), SF>=3.0(B)/2.5(A), NFPA 701 Class-A & lane>=1.22m, HVAC>=1.15x TR, noise<=26dBA(B)/32dBA(A) | None |
| `CHK-34-PRODUCTION-SOUND-ACOUSTICS-HVAC-RF` | `production_sound_vs_acoustics_hvac_rf` | `PASS` | cleared=True, rt60=0.523s, snr=44.2dB, noise=26.9dBA, phase=0.000ms | production_sound_cleared=True, Mode A (RT60<=0.85s, D/R>=0.0dB, Noise<=38.0dBA, SNR>=24.0dB, Phase<=1.50ms) / Mode B (RT60<=0.65s, D/R>=3.0dB, Noise<=34.0dBA, SNR>=28.0dB, Phase<=0.50ms), ADR<=52.0dBA | None |
| `CHK-35-CONTENT-SECURITY-TPN-CREW-VIDEO-C2PA` | `content_security_vs_tpn_crew_video_c2pa` | `PASS` | cleared=True, tpn=100.0, gsd=3.90mm, wm=1.33s, nda=100.0% | content_security_cleared=True, Mode A (TPN>=88.0, GSD>=2.0mm, VMAF<=0.50) / Mode B (TPN>=92.0, GSD>=3.5mm, VMAF<=0.25), WM<=3.0s, NDA=100.0%, no unencrypted proxies | None |
| `CHK-36-SET-MEDIC-WBGT-NOISE-EMS` | `set_medic_vs_meteo_stage_crew_ems` | `PASS` | cleared=True, wbgt=19.9C, wc=22.5C, dose=6.2%, eta=10.0min | cleared=True, Mode A (WBGT<=28.0C, WC>=-10.0C, Dose<=100%, ETA<=15m) / Mode B (WBGT<=26.0C, WC>=-5.0C, Dose<=80%, ETA<=12m), Peak<=140dBC, AED<=90m, 1:50 medic ratio, ALS on high-risk | None |
| `CHK-37-OCIO-ACES-METAMERISM-VFX-HDR` | `ocio_aces_vs_lighting_vfx_hdr_village` | `PASS` | cleared=True, cond=1.02, ssi=86.5, tlci=93.5, ap1=0.475, cv=196.6 | cleared=True, ACEScg working_space, Mode A (Cond<=4.5, WP<=0.010, SSI>=75, TLCI>=85, AP1<=1.00, CV>=64) / Mode B (Cond<=3.5, WP<=0.005, SSI>=82, TLCI>=90, AP1<=0.92, CV>=128), HDR ODT parity & monitor dE<=2.0 | None |
| `CHK-38-TRANSPORT-FLEET-HOS-BASECAMP-CARBON` | `transport_fleet_vs_location_crew_carbon` | `PASS` | cleared=True, vehicles=16, gvwr=79.2%, duty=10.2h, curb=47.3%, co2e=34.6kg | cleared=True, Mode A (GVWR<=95%, Drv<=10h, Duty<=13h, Rest>=10.5h, Horiz>=1.0m, Vert>=0.30m, Curb<=95%, Reserve>=25%) / Mode B (GVWR<=90%, Drv<=9h, Duty<=12h, Rest>=11.0h, Horiz>=1.5m, Vert>=0.45m, Curb<=85%, Reserve>=35%) | None |
| `CHK-39-CAMERA-EXPOSURE-LUX-DOF-OCIO-HDR` | `camera_exposure_vs_lighting_dof_ocio_hdr` | `PASS` | cleared=True, max_ev=0.03, snr=36.8dB, dr=14.3st, airy=0.90x, pan=0.56x | cleared=True, Mode A (|dEV|<=0.50, Clip<=0.50, Airy<=1.80, SNR>=32dB, DR>=12.0, Pan<=1.00) / Mode B (|dEV|<=0.25, Clip<=0.20, Jump<=0.33, Airy<=1.50, SNR>=35dB, DR>=13.5, Pan<=0.85), IR-cut>=OD 1.20 | None |
