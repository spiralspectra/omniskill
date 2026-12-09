# Stunt Rigging & Practical SFX Engineering Tech Plan — The Kinetic Fabric: Grounded Innovation

- **Telemetry Token**: `[STUNT_SFX: RIG=wire_rigging_stunt | WLL=14.7x | STOP=0.0m | HAZE=0.90mg/m3 | SYNC=+/-10ms | physics_cleared]`
- **Commercial Domain**: `kinetic_action`
- **Storytelling Mode**: `Mode A: Parallel Multi-Scene Cut (Montage)`
- **Clearance Status**: `physics_cleared` (`all_physics_cleared=True`)
- **Minimum WLL Safety Factor**: `14.73x` (ANSI E1.47 / OSHA Floor `>= 10.0x`)
- **Max Vehicle Stopping Distance**: `0.00 m`
- **Peak Theatrical Haze**: `0.900 mg/m3` (OSHA PEL `<= 5.0 mg/m3`)
- **Max SFX Sync Tolerance**: `+/-10.0 ms`
- **Stunt COI Rider Required**: `True`

## Per-Scene Stunt Physics & Clearance Matrix
| Scene | Discipline | Speed (km/h) | Mu | Stopping (m) | Setback (m) | WLL SF | Haze (mg/m3) | Sync (ms) | Status |
|---|---|---|---|---|---|---|---|---|---|
| SC01 | `wire_rigging_stunt` | 0.0 | 0.72 | 0.00 | 6.00 | 14.73x | 0.900 | +/-10 | `physics_cleared` |
| SC02 | `wire_rigging_stunt` | 0.0 | 0.72 | 0.00 | 6.00 | 14.73x | 0.900 | +/-10 | `physics_cleared` |
| SC03 | `wire_rigging_stunt` | 0.0 | 0.72 | 0.00 | 6.00 | 14.73x | 0.900 | +/-10 | `physics_cleared` |
| SC04 | `wire_rigging_stunt` | 0.0 | 0.72 | 0.00 | 6.00 | 14.73x | 0.900 | +/-10 | `physics_cleared` |

## Rigging Load Schedule (ANSI E1.47 / OSHA)
| Rig ID | Scene | RBS (kN) | Dynamic Load (kg) | Arrest G | WLL SF | Compliant | Anchor Point |
|---|---|---|---|---|---|---|---|
| `RIG-SC01-01` | SC01 | 65.0 | 180.0 | 2.5g | 14.73x | `True` | ANSI-E1.6-FLY-RIG-D1 (Dual-Shackle Rated Bridle) |
| `RIG-SC02-01` | SC02 | 65.0 | 180.0 | 2.5g | 14.73x | `True` | ANSI-E1.6-FLY-RIG-D1 (Dual-Shackle Rated Bridle) |
| `RIG-SC03-01` | SC03 | 65.0 | 180.0 | 2.5g | 14.73x | `True` | ANSI-E1.6-FLY-RIG-D1 (Dual-Shackle Rated Bridle) |
| `RIG-SC04-01` | SC04 | 65.0 | 180.0 | 2.5g | 14.73x | `True` | ANSI-E1.6-FLY-RIG-D1 (Dual-Shackle Rated Bridle) |

## SMPTE Practical SFX Trigger Cues
| Cue ID | Scene | Trigger TC | Mode | Effect | Sync (ms) | Haze (mg/m3) | Exclusion (m) |
|---|---|---|---|---|---|---|---|
| `SFX-SC01-01` | SC01 | `01:00:01:12` | `manual_deadman_switch` | ANSI E1.6 performer wire descender (2.5G arrest) & cold-spark pyro (>=4.5m clearance) | +/-10 | 0.900 | 6.0 |
| `SFX-SC02-01` | SC02 | `01:00:09:12` | `manual_deadman_switch` | ANSI E1.6 performer wire descender (2.5G arrest) & cold-spark pyro (>=4.5m clearance) | +/-10 | 0.900 | 6.0 |
| `SFX-SC03-01` | SC03 | `01:00:17:12` | `manual_deadman_switch` | ANSI E1.6 performer wire descender (2.5G arrest) & cold-spark pyro (>=4.5m clearance) | +/-10 | 0.900 | 6.0 |
| `SFX-SC04-01` | SC04 | `01:00:25:12` | `manual_deadman_switch` | ANSI E1.6 performer wire descender (2.5G arrest) & cold-spark pyro (>=4.5m clearance) | +/-10 | 0.900 | 6.0 |

## Compliance & Engineering Notes
- All 4 scene rigging & practical SFX physics specs cleared (min WLL=14.7x, peak haze=0.90mg/m3).
