# Stunt Rigging & Practical SFX Engineering Tech Plan — Cyberpunk Neon-Lit High-Speed Electric M

- **Telemetry Token**: `[STUNT_SFX: RIG=precision_driving | WLL=15.1x | STOP=44.1m | HAZE=0.80mg/m3 | SYNC=+/-10ms | physics_cleared]`
- **Commercial Domain**: `automotive_robotics`
- **Storytelling Mode**: `Mode A: Parallel Multi-Scene Cut (Montage)`
- **Clearance Status**: `physics_cleared` (`all_physics_cleared=True`)
- **Minimum WLL Safety Factor**: `15.14x` (ANSI E1.47 / OSHA Floor `>= 10.0x`)
- **Max Vehicle Stopping Distance**: `44.09 m`
- **Peak Theatrical Haze**: `0.800 mg/m3` (OSHA PEL `<= 5.0 mg/m3`)
- **Max SFX Sync Tolerance**: `+/-10.0 ms`
- **Stunt COI Rider Required**: `True`

## Per-Scene Stunt Physics & Clearance Matrix
| Scene | Discipline | Speed (km/h) | Mu | Stopping (m) | Setback (m) | WLL SF | Haze (mg/m3) | Sync (ms) | Status |
|---|---|---|---|---|---|---|---|---|---|
| SC01 | `precision_driving` | 65.0 | 0.42 | 44.09 | 68.00 | 15.14x | 0.800 | +/-10 | `physics_cleared` |
| SC02 | `precision_driving` | 65.0 | 0.42 | 44.09 | 68.00 | 15.14x | 0.800 | +/-10 | `physics_cleared` |

## Rigging Load Schedule (ANSI E1.47 / OSHA)
| Rig ID | Scene | RBS (kN) | Dynamic Load (kg) | Arrest G | WLL SF | Compliant | Anchor Point |
|---|---|---|---|---|---|---|---|
| `RIG-SC01-01` | SC01 | 95.0 | 320.0 | 2.0g | 15.14x | `True` | RUSSIAN-ARM-GANTRY-A1 (Certified Steel Boom Mount) |
| `RIG-SC02-01` | SC02 | 95.0 | 320.0 | 2.0g | 15.14x | `True` | RUSSIAN-ARM-GANTRY-A1 (Certified Steel Boom Mount) |

## SMPTE Practical SFX Trigger Cues
| Cue ID | Scene | Trigger TC | Mode | Effect | Sync (ms) | Haze (mg/m3) | Exclusion (m) |
|---|---|---|---|---|---|---|---|
| `SFX-SC01-01` | SC01 | `01:00:01:12` | `smpte_timecode_pulse` | Russian-arm pursuit wetdown tire spray & hydraulic camera-car sync | +/-10 | 0.800 | 68.0 |
| `SFX-SC02-01` | SC02 | `01:00:06:12` | `smpte_timecode_pulse` | Russian-arm pursuit wetdown tire spray & hydraulic camera-car sync | +/-10 | 0.800 | 68.0 |

## Compliance & Engineering Notes
- All 2 scene rigging & practical SFX physics specs cleared (min WLL=15.1x, peak haze=0.80mg/m3).
