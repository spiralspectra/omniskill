# Post-Production CPM Finishing Calendar — Solarpunk Architectural Sanctuary Featur

- **Domain Archetype:** `architectural_sanctuary`
- **Storytelling Mode:** `Mode A: Parallel Multi-Scene Cut (Montage)`
- **Shoot Wrap (UTC):** `2026-06-01T18:00:00Z`
- **Target Air Date (UTC):** `2026-06-07T18:00:00Z`
- **Target Window:** 144.0h
- **CPM Makespan:** 65.0h
- **Air-Date Buffer:** +79.0h
- **Critical Path Tasks (9):** `T01_INGEST, T02_OFFLINE, T03_DIR_CUT, T04_CLIENT_CUT, T05_PIC_LOCK, T08_AUDIO, T10_ONLINE_QC, T11_CLEARCAST, T12_TRAFFICKING`
- **Total Suite Cost:** $9,293.00 (Rush Surcharge: $0.00)
- **AICP Post Budget Ceiling:** $17,290.00 (`within_aicp_post_budget=True`)
- **Schedule Status:** `on_schedule`
- **Telemetry Token:** `[POST_CPM: MAKESPAN=65.0h | WINDOW=144.0h | BUFFER=+79.0h | CRIT=9 | SUITE=$9293 | on_schedule]`

## 12-Milestone CPM Finishing DAG

| Task | Stage | Suite | Dur (h) | ES -> EF | LS -> LF | Slack (h) | Critical | Cost (USD) |
|---|---|---|---:|---:|---:|---:|:---:|---:|
| `T01_INGEST` | `ingest_dailies` | `offline_edit_bay` | 4.0 | 0.0 -> 4.0 | 0.0 -> 4.0 | 0.0 | YES | $280.00 |
| `T02_OFFLINE` | `offline_assembly` | `offline_edit_bay` | 10.0 | 4.0 -> 14.0 | 4.0 -> 14.0 | 0.0 | YES | $700.00 |
| `T03_DIR_CUT` | `director_cut` | `offline_edit_bay` | 8.0 | 14.0 -> 22.0 | 14.0 -> 22.0 | 0.0 | YES | $560.00 |
| `T04_CLIENT_CUT` | `agency_client_cut` | `offline_edit_bay` | 8.0 | 22.0 -> 30.0 | 22.0 -> 30.0 | 0.0 | YES | $560.00 |
| `T05_PIC_LOCK` | `picture_lock` | `offline_edit_bay` | 4.0 | 30.0 -> 34.0 | 30.0 -> 34.0 | 0.0 | YES | $280.00 |
| `T06_VFX` | `vfx_final_delivery` | `vfx_farm_comp` | 8.0 | 34.0 -> 42.0 | 39.0 -> 47.0 | 5.0 | NO | $840.00 |
| `T07_COLOR` | `color_hdr_grade` | `color_hdr_suite` | 12.0 | 34.0 -> 46.0 | 35.0 -> 47.0 | 1.0 | NO | $1,740.00 |
| `T08_AUDIO` | `sound_mix_mne` | `atmos_mix_stage` | 13.0 | 34.0 -> 47.0 | 34.0 -> 47.0 | 0.0 | YES | $1,625.00 |
| `T09_GFX_DCO` | `graphics_dco_versioning` | `vfx_farm_comp` | 11.6 | 34.0 -> 45.6 | 35.4 -> 47.0 | 1.4 | NO | $1,218.00 |
| `T10_ONLINE_QC` | `online_conform_qc` | `online_conform_qc` | 6.0 | 47.0 -> 53.0 | 47.0 -> 53.0 | 0.0 | YES | $690.00 |
| `T11_CLEARCAST` | `clearcast_legal_approval` | `legal_clearcast_gate` | 8.0 | 53.0 -> 61.0 | 53.0 -> 61.0 | 0.0 | YES | $480.00 |
| `T12_TRAFFICKING` | `master_trafficking_airdate` | `trafficking_mastering` | 4.0 | 61.0 -> 65.0 | 61.0 -> 65.0 | 0.0 | YES | $320.00 |

## Compliance Notes

- All 12 post-production milestones cleared on schedule (makespan=65.0h, buffer=+79.0h, suite cost=$9,293.00 <= AICP $17,290.00).
