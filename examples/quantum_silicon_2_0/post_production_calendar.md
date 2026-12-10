# Post-Production CPM Finishing Calendar — Advanced Quantum Computing Silicon Proce

- **Domain Archetype:** `tech_hardware`
- **Storytelling Mode:** `Mode A: Parallel Multi-Scene Cut (Montage)`
- **Shoot Wrap (UTC):** `2026-06-01T18:00:00Z`
- **Target Air Date (UTC):** `2026-06-08T06:00:00Z`
- **Target Window:** 156.0h
- **CPM Makespan:** 67.6h
- **Air-Date Buffer:** +88.4h
- **Critical Path Tasks (9):** `T01_INGEST, T02_OFFLINE, T03_DIR_CUT, T04_CLIENT_CUT, T05_PIC_LOCK, T09_GFX_DCO, T10_ONLINE_QC, T11_CLEARCAST, T12_TRAFFICKING`
- **Total Suite Cost:** $12,026.00 (Rush Surcharge: $0.00)
- **AICP Post Budget Ceiling:** $23,465.00 (`within_aicp_post_budget=True`)
- **Schedule Status:** `on_schedule`
- **Telemetry Token:** `[POST_CPM: MAKESPAN=67.6h | WINDOW=156.0h | BUFFER=+88.4h | CRIT=9 | SUITE=$12026 | on_schedule]`

## 12-Milestone CPM Finishing DAG

| Task | Stage | Suite | Dur (h) | ES -> EF | LS -> LF | Slack (h) | Critical | Cost (USD) |
|---|---|---|---:|---:|---:|---:|:---:|---:|
| `T01_INGEST` | `ingest_dailies` | `offline_edit_bay` | 4.0 | 0.0 -> 4.0 | -0.0 -> 4.0 | 0.0 | YES | $340.00 |
| `T02_OFFLINE` | `offline_assembly` | `offline_edit_bay` | 10.0 | 4.0 -> 14.0 | 4.0 -> 14.0 | 0.0 | YES | $850.00 |
| `T03_DIR_CUT` | `director_cut` | `offline_edit_bay` | 8.0 | 14.0 -> 22.0 | 14.0 -> 22.0 | 0.0 | YES | $680.00 |
| `T04_CLIENT_CUT` | `agency_client_cut` | `offline_edit_bay` | 8.0 | 22.0 -> 30.0 | 22.0 -> 30.0 | 0.0 | YES | $680.00 |
| `T05_PIC_LOCK` | `picture_lock` | `offline_edit_bay` | 4.0 | 30.0 -> 34.0 | 30.0 -> 34.0 | 0.0 | YES | $340.00 |
| `T06_VFX` | `vfx_final_delivery` | `vfx_farm_comp` | 8.0 | 34.0 -> 42.0 | 41.6 -> 49.6 | 7.6 | NO | $1,080.00 |
| `T07_COLOR` | `color_hdr_grade` | `color_hdr_suite` | 12.0 | 34.0 -> 46.0 | 37.6 -> 49.6 | 3.6 | NO | $2,160.00 |
| `T08_AUDIO` | `sound_mix_mne` | `atmos_mix_stage` | 13.0 | 34.0 -> 47.0 | 36.6 -> 49.6 | 2.6 | NO | $1,950.00 |
| `T09_GFX_DCO` | `graphics_dco_versioning` | `vfx_farm_comp` | 15.6 | 34.0 -> 49.6 | 34.0 -> 49.6 | 0.0 | YES | $2,106.00 |
| `T10_ONLINE_QC` | `online_conform_qc` | `online_conform_qc` | 6.0 | 49.6 -> 55.6 | 49.6 -> 55.6 | 0.0 | YES | $840.00 |
| `T11_CLEARCAST` | `clearcast_legal_approval` | `legal_clearcast_gate` | 8.0 | 55.6 -> 63.6 | 55.6 -> 63.6 | 0.0 | YES | $600.00 |
| `T12_TRAFFICKING` | `master_trafficking_airdate` | `trafficking_mastering` | 4.0 | 63.6 -> 67.6 | 63.6 -> 67.6 | 0.0 | YES | $400.00 |

## Compliance Notes

- All 12 post-production milestones cleared on schedule (makespan=67.6h, buffer=+88.4h, suite cost=$12,026.00 <= AICP $23,465.00).
