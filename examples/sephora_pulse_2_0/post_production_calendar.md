# Post-Production CPM Finishing Calendar — SEPHORA: London Pulse (Midnight Velvet)

- **Domain Archetype:** `luxury_fashion`
- **Storytelling Mode:** `Mode A: Parallel Multi-Scene Cut (Montage)`
- **Shoot Wrap (UTC):** `2026-06-01T18:00:00Z`
- **Target Air Date (UTC):** `2026-06-08T06:00:00Z`
- **Target Window:** 156.0h
- **CPM Makespan:** 68.0h
- **Air-Date Buffer:** +88.0h
- **Critical Path Tasks (9):** `T01_INGEST, T02_OFFLINE, T03_DIR_CUT, T04_CLIENT_CUT, T05_PIC_LOCK, T08_AUDIO, T10_ONLINE_QC, T11_CLEARCAST, T12_TRAFFICKING`
- **Total Suite Cost:** $13,670.00 (Rush Surcharge: $0.00)
- **AICP Post Budget Ceiling:** $24,700.00 (`within_aicp_post_budget=True`)
- **Schedule Status:** `on_schedule`
- **Telemetry Token:** `[POST_CPM: MAKESPAN=68.0h | WINDOW=156.0h | BUFFER=+88.0h | CRIT=9 | SUITE=$13670 | on_schedule]`

## 12-Milestone CPM Finishing DAG

| Task | Stage | Suite | Dur (h) | ES -> EF | LS -> LF | Slack (h) | Critical | Cost (USD) |
|---|---|---|---:|---:|---:|---:|:---:|---:|
| `T01_INGEST` | `ingest_dailies` | `offline_edit_bay` | 4.0 | 0.0 -> 4.0 | 0.0 -> 4.0 | 0.0 | YES | $360.00 |
| `T02_OFFLINE` | `offline_assembly` | `offline_edit_bay` | 10.0 | 4.0 -> 14.0 | 4.0 -> 14.0 | 0.0 | YES | $900.00 |
| `T03_DIR_CUT` | `director_cut` | `offline_edit_bay` | 8.0 | 14.0 -> 22.0 | 14.0 -> 22.0 | 0.0 | YES | $720.00 |
| `T04_CLIENT_CUT` | `agency_client_cut` | `offline_edit_bay` | 8.0 | 22.0 -> 30.0 | 22.0 -> 30.0 | 0.0 | YES | $720.00 |
| `T05_PIC_LOCK` | `picture_lock` | `offline_edit_bay` | 4.0 | 30.0 -> 34.0 | 30.0 -> 34.0 | 0.0 | YES | $360.00 |
| `T06_VFX` | `vfx_final_delivery` | `vfx_farm_comp` | 14.4 | 34.0 -> 48.4 | 35.6 -> 50.0 | 1.6 | NO | $1,944.00 |
| `T07_COLOR` | `color_hdr_grade` | `color_hdr_suite` | 14.0 | 34.0 -> 48.0 | 36.0 -> 50.0 | 2.0 | NO | $2,730.00 |
| `T08_AUDIO` | `sound_mix_mne` | `atmos_mix_stage` | 16.0 | 34.0 -> 50.0 | 34.0 -> 50.0 | 0.0 | YES | $2,480.00 |
| `T09_GFX_DCO` | `graphics_dco_versioning` | `vfx_farm_comp` | 11.6 | 34.0 -> 45.6 | 38.4 -> 50.0 | 4.4 | NO | $1,566.00 |
| `T10_ONLINE_QC` | `online_conform_qc` | `online_conform_qc` | 6.0 | 50.0 -> 56.0 | 50.0 -> 56.0 | 0.0 | YES | $870.00 |
| `T11_CLEARCAST` | `clearcast_legal_approval` | `legal_clearcast_gate` | 8.0 | 56.0 -> 64.0 | 56.0 -> 64.0 | 0.0 | YES | $600.00 |
| `T12_TRAFFICKING` | `master_trafficking_airdate` | `trafficking_mastering` | 4.0 | 64.0 -> 68.0 | 64.0 -> 68.0 | 0.0 | YES | $420.00 |

## Compliance Notes

- All 12 post-production milestones cleared on schedule (makespan=68.0h, buffer=+88.0h, suite cost=$13,670.00 <= AICP $24,700.00).
