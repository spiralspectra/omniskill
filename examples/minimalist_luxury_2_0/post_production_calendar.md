# Post-Production CPM Finishing Calendar — Minimalist Luxury Haute Couture Silk Vel

- **Domain Archetype:** `luxury_fashion`
- **Storytelling Mode:** `Mode A: Parallel Multi-Scene Cut (Montage)`
- **Shoot Wrap (UTC):** `2026-06-01T18:00:00Z`
- **Target Air Date (UTC):** `2026-06-08T06:00:00Z`
- **Target Window:** 156.0h
- **CPM Makespan:** 66.0h
- **Air-Date Buffer:** +90.0h
- **Critical Path Tasks (9):** `T01_INGEST, T02_OFFLINE, T03_DIR_CUT, T04_CLIENT_CUT, T05_PIC_LOCK, T07_COLOR, T10_ONLINE_QC, T11_CLEARCAST, T12_TRAFFICKING`
- **Total Suite Cost:** $12,341.00 (Rush Surcharge: $0.00)
- **AICP Post Budget Ceiling:** $24,700.00 (`within_aicp_post_budget=True`)
- **Schedule Status:** `on_schedule`
- **Telemetry Token:** `[POST_CPM: MAKESPAN=66.0h | WINDOW=156.0h | BUFFER=+90.0h | CRIT=9 | SUITE=$12341 | on_schedule]`

## 12-Milestone CPM Finishing DAG

| Task | Stage | Suite | Dur (h) | ES -> EF | LS -> LF | Slack (h) | Critical | Cost (USD) |
|---|---|---|---:|---:|---:|---:|:---:|---:|
| `T01_INGEST` | `ingest_dailies` | `offline_edit_bay` | 4.0 | 0.0 -> 4.0 | 0.0 -> 4.0 | 0.0 | YES | $360.00 |
| `T02_OFFLINE` | `offline_assembly` | `offline_edit_bay` | 10.0 | 4.0 -> 14.0 | 4.0 -> 14.0 | 0.0 | YES | $900.00 |
| `T03_DIR_CUT` | `director_cut` | `offline_edit_bay` | 8.0 | 14.0 -> 22.0 | 14.0 -> 22.0 | 0.0 | YES | $720.00 |
| `T04_CLIENT_CUT` | `agency_client_cut` | `offline_edit_bay` | 8.0 | 22.0 -> 30.0 | 22.0 -> 30.0 | 0.0 | YES | $720.00 |
| `T05_PIC_LOCK` | `picture_lock` | `offline_edit_bay` | 4.0 | 30.0 -> 34.0 | 30.0 -> 34.0 | 0.0 | YES | $360.00 |
| `T06_VFX` | `vfx_final_delivery` | `vfx_farm_comp` | 8.0 | 34.0 -> 42.0 | 40.0 -> 48.0 | 6.0 | NO | $1,080.00 |
| `T07_COLOR` | `color_hdr_grade` | `color_hdr_suite` | 14.0 | 34.0 -> 48.0 | 34.0 -> 48.0 | 0.0 | YES | $2,730.00 |
| `T08_AUDIO` | `sound_mix_mne` | `atmos_mix_stage` | 13.0 | 34.0 -> 47.0 | 35.0 -> 48.0 | 1.0 | NO | $2,015.00 |
| `T09_GFX_DCO` | `graphics_dco_versioning` | `vfx_farm_comp` | 11.6 | 34.0 -> 45.6 | 36.4 -> 48.0 | 2.4 | NO | $1,566.00 |
| `T10_ONLINE_QC` | `online_conform_qc` | `online_conform_qc` | 6.0 | 48.0 -> 54.0 | 48.0 -> 54.0 | 0.0 | YES | $870.00 |
| `T11_CLEARCAST` | `clearcast_legal_approval` | `legal_clearcast_gate` | 8.0 | 54.0 -> 62.0 | 54.0 -> 62.0 | 0.0 | YES | $600.00 |
| `T12_TRAFFICKING` | `master_trafficking_airdate` | `trafficking_mastering` | 4.0 | 62.0 -> 66.0 | 62.0 -> 66.0 | 0.0 | YES | $420.00 |

## Compliance Notes

- All 12 post-production milestones cleared on schedule (makespan=66.0h, buffer=+90.0h, suite cost=$12,341.00 <= AICP $24,700.00).
