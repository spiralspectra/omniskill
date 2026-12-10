# Post-Production CPM Finishing Calendar — The Kinetic Fabric: Grounded Innovation

- **Domain Archetype:** `kinetic_action`
- **Storytelling Mode:** `Mode A: Parallel Multi-Scene Cut (Montage)`
- **Shoot Wrap (UTC):** `2026-06-01T18:00:00Z`
- **Target Air Date (UTC):** `2026-06-08T18:00:00Z`
- **Target Window:** 168.0h
- **CPM Makespan:** 72.0h
- **Air-Date Buffer:** +96.0h
- **Critical Path Tasks (9):** `T01_INGEST, T02_OFFLINE, T03_DIR_CUT, T04_CLIENT_CUT, T05_PIC_LOCK, T08_AUDIO, T10_ONLINE_QC, T11_CLEARCAST, T12_TRAFFICKING`
- **Total Suite Cost:** $16,136.00 (Rush Surcharge: $0.00)
- **AICP Post Budget Ceiling:** $32,110.00 (`within_aicp_post_budget=True`)
- **Schedule Status:** `on_schedule`
- **Telemetry Token:** `[POST_CPM: MAKESPAN=72.0h | WINDOW=168.0h | BUFFER=+96.0h | CRIT=9 | SUITE=$16136 | on_schedule]`

## 12-Milestone CPM Finishing DAG

| Task | Stage | Suite | Dur (h) | ES -> EF | LS -> LF | Slack (h) | Critical | Cost (USD) |
|---|---|---|---:|---:|---:|---:|:---:|---:|
| `T01_INGEST` | `ingest_dailies` | `offline_edit_bay` | 4.0 | 0.0 -> 4.0 | 0.0 -> 4.0 | 0.0 | YES | $420.00 |
| `T02_OFFLINE` | `offline_assembly` | `offline_edit_bay` | 10.0 | 4.0 -> 14.0 | 4.0 -> 14.0 | 0.0 | YES | $1,050.00 |
| `T03_DIR_CUT` | `director_cut` | `offline_edit_bay` | 8.0 | 14.0 -> 22.0 | 14.0 -> 22.0 | 0.0 | YES | $840.00 |
| `T04_CLIENT_CUT` | `agency_client_cut` | `offline_edit_bay` | 8.0 | 22.0 -> 30.0 | 22.0 -> 30.0 | 0.0 | YES | $840.00 |
| `T05_PIC_LOCK` | `picture_lock` | `offline_edit_bay` | 4.0 | 30.0 -> 34.0 | 30.0 -> 34.0 | 0.0 | YES | $420.00 |
| `T06_VFX` | `vfx_final_delivery` | `vfx_farm_comp` | 10.8 | 34.0 -> 44.8 | 43.2 -> 54.0 | 9.2 | NO | $1,782.00 |
| `T07_COLOR` | `color_hdr_grade` | `color_hdr_suite` | 12.0 | 34.0 -> 46.0 | 42.0 -> 54.0 | 8.0 | NO | $2,580.00 |
| `T08_AUDIO` | `sound_mix_mne` | `atmos_mix_stage` | 20.0 | 34.0 -> 54.0 | 34.0 -> 54.0 | 0.0 | YES | $3,800.00 |
| `T09_GFX_DCO` | `graphics_dco_versioning` | `vfx_farm_comp` | 13.6 | 34.0 -> 47.6 | 40.4 -> 54.0 | 6.4 | NO | $2,244.00 |
| `T10_ONLINE_QC` | `online_conform_qc` | `online_conform_qc` | 6.0 | 54.0 -> 60.0 | 54.0 -> 60.0 | 0.0 | YES | $1,020.00 |
| `T11_CLEARCAST` | `clearcast_legal_approval` | `legal_clearcast_gate` | 8.0 | 60.0 -> 68.0 | 60.0 -> 68.0 | 0.0 | YES | $680.00 |
| `T12_TRAFFICKING` | `master_trafficking_airdate` | `trafficking_mastering` | 4.0 | 68.0 -> 72.0 | 68.0 -> 72.0 | 0.0 | YES | $460.00 |

## Compliance Notes

- All 12 post-production milestones cleared on schedule (makespan=72.0h, buffer=+96.0h, suite cost=$16,136.00 <= AICP $32,110.00).
