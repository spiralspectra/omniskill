# Post-Production CPM Finishing Calendar — Cyberpunk Neon-Lit High-Speed Electric M

- **Domain Archetype:** `automotive_robotics`
- **Storytelling Mode:** `Mode A: Parallel Multi-Scene Cut (Montage)`
- **Shoot Wrap (UTC):** `2026-06-01T18:00:00Z`
- **Target Air Date (UTC):** `2026-06-08T18:00:00Z`
- **Target Window:** 168.0h
- **CPM Makespan:** 67.0h
- **Air-Date Buffer:** +101.0h
- **Critical Path Tasks (9):** `T01_INGEST, T02_OFFLINE, T03_DIR_CUT, T04_CLIENT_CUT, T05_PIC_LOCK, T08_AUDIO, T10_ONLINE_QC, T11_CLEARCAST, T12_TRAFFICKING`
- **Total Suite Cost:** $17,486.00 (Rush Surcharge: $0.00)
- **AICP Post Budget Ceiling:** $39,520.00 (`within_aicp_post_budget=True`)
- **Schedule Status:** `on_schedule`
- **Telemetry Token:** `[POST_CPM: MAKESPAN=67.0h | WINDOW=168.0h | BUFFER=+101.0h | CRIT=9 | SUITE=$17486 | on_schedule]`

## 12-Milestone CPM Finishing DAG

| Task | Stage | Suite | Dur (h) | ES -> EF | LS -> LF | Slack (h) | Critical | Cost (USD) |
|---|---|---|---:|---:|---:|---:|:---:|---:|
| `T01_INGEST` | `ingest_dailies` | `offline_edit_bay` | 4.0 | 0.0 -> 4.0 | 0.0 -> 4.0 | 0.0 | YES | $480.00 |
| `T02_OFFLINE` | `offline_assembly` | `offline_edit_bay` | 10.0 | 4.0 -> 14.0 | 4.0 -> 14.0 | 0.0 | YES | $1,200.00 |
| `T03_DIR_CUT` | `director_cut` | `offline_edit_bay` | 8.0 | 14.0 -> 22.0 | 14.0 -> 22.0 | 0.0 | YES | $960.00 |
| `T04_CLIENT_CUT` | `agency_client_cut` | `offline_edit_bay` | 8.0 | 22.0 -> 30.0 | 22.0 -> 30.0 | 0.0 | YES | $960.00 |
| `T05_PIC_LOCK` | `picture_lock` | `offline_edit_bay` | 4.0 | 30.0 -> 34.0 | 30.0 -> 34.0 | 0.0 | YES | $480.00 |
| `T06_VFX` | `vfx_final_delivery` | `vfx_farm_comp` | 8.0 | 34.0 -> 42.0 | 41.0 -> 49.0 | 7.0 | NO | $1,480.00 |
| `T07_COLOR` | `color_hdr_grade` | `color_hdr_suite` | 14.0 | 34.0 -> 48.0 | 35.0 -> 49.0 | 1.0 | NO | $3,640.00 |
| `T08_AUDIO` | `sound_mix_mne` | `atmos_mix_stage` | 15.0 | 34.0 -> 49.0 | 34.0 -> 49.0 | 0.0 | YES | $3,300.00 |
| `T09_GFX_DCO` | `graphics_dco_versioning` | `vfx_farm_comp` | 13.6 | 34.0 -> 47.6 | 35.4 -> 49.0 | 1.4 | NO | $2,516.00 |
| `T10_ONLINE_QC` | `online_conform_qc` | `online_conform_qc` | 6.0 | 49.0 -> 55.0 | 49.0 -> 55.0 | 0.0 | YES | $1,170.00 |
| `T11_CLEARCAST` | `clearcast_legal_approval` | `legal_clearcast_gate` | 8.0 | 55.0 -> 63.0 | 55.0 -> 63.0 | 0.0 | YES | $760.00 |
| `T12_TRAFFICKING` | `master_trafficking_airdate` | `trafficking_mastering` | 4.0 | 63.0 -> 67.0 | 63.0 -> 67.0 | 0.0 | YES | $540.00 |

## Compliance Notes

- All 12 post-production milestones cleared on schedule (makespan=67.0h, buffer=+101.0h, suite cost=$17,486.00 <= AICP $39,520.00).
