# Stunt Rigging & Practical SFX Engineering Tech Plan — Artisanal Japanese Culinary Ceremonial M

- **Telemetry Token**: `[STUNT_SFX: RIG=tabletop_fluid_rig | WLL=32.0x | STOP=0.0m | HAZE=0.35mg/m3 | SYNC=+/-8ms | physics_cleared]`
- **Commercial Domain**: `culinary_asmr`
- **Storytelling Mode**: `Mode A: Parallel Multi-Scene Cut (Montage)`
- **Clearance Status**: `physics_cleared` (`all_physics_cleared=True`)
- **Minimum WLL Safety Factor**: `32.05x` (ANSI E1.47 / OSHA Floor `>= 10.0x`)
- **Max Vehicle Stopping Distance**: `0.00 m`
- **Peak Theatrical Haze**: `0.350 mg/m3` (OSHA PEL `<= 5.0 mg/m3`)
- **Max SFX Sync Tolerance**: `+/-8.0 ms`
- **Stunt COI Rider Required**: `False`

## Per-Scene Stunt Physics & Clearance Matrix
| Scene | Discipline | Speed (km/h) | Mu | Stopping (m) | Setback (m) | WLL SF | Haze (mg/m3) | Sync (ms) | Status |
|---|---|---|---|---|---|---|---|---|---|
| SC01 | `tabletop_fluid_rig` | 0.0 | 0.70 | 0.00 | 4.00 | 32.05x | 0.350 | +/-8 | `physics_cleared` |
| SC02 | `tabletop_fluid_rig` | 0.0 | 0.70 | 0.00 | 4.00 | 32.05x | 0.350 | +/-8 | `physics_cleared` |

## Rigging Load Schedule (ANSI E1.47 / OSHA)
| Rig ID | Scene | RBS (kN) | Dynamic Load (kg) | Arrest G | WLL SF | Compliant | Anchor Point |
|---|---|---|---|---|---|---|---|
| `RIG-SC01-01` | SC01 | 22.0 | 35.0 | 2.0g | 32.05x | `True` | TABLETOP-FLUID-RIG-B1 (Speed-Rail Overhead Grid) |
| `RIG-SC02-01` | SC02 | 22.0 | 35.0 | 2.0g | 32.05x | `True` | TABLETOP-FLUID-RIG-B1 (Speed-Rail Overhead Grid) |

## SMPTE Practical SFX Trigger Cues
| Cue ID | Scene | Trigger TC | Mode | Effect | Sync (ms) | Haze (mg/m3) | Exclusion (m) |
|---|---|---|---|---|---|---|---|
| `SFX-SC01-01` | SC01 | `01:00:01:12` | `pneumatic_solenoid` | Pneumatic precision drop/pour solenoid & high-speed shutter steam sync | +/-8 | 0.350 | 3.5 |
| `SFX-SC02-01` | SC02 | `01:00:06:12` | `pneumatic_solenoid` | Pneumatic precision drop/pour solenoid & high-speed shutter steam sync | +/-8 | 0.350 | 3.5 |

## Compliance & Engineering Notes
- All 2 scene rigging & practical SFX physics specs cleared (min WLL=32.0x, peak haze=0.35mg/m3).
