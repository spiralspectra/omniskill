# Stunt Rigging & Practical SFX Engineering Tech Plan — SEPHORA: London Pulse (Continuous 40s Oner)

- **Telemetry Token**: `[STUNT_SFX: RIG=atmospheric_wind_haze | WLL=25.1x | STOP=0.0m | HAZE=3.19mg/m3 | SYNC=+/-12ms | physics_cleared]`
- **Commercial Domain**: `luxury_fashion`
- **Storytelling Mode**: `Mode B: Continuous Scene Extension Chain (Oner)`
- **Clearance Status**: `physics_cleared` (`all_physics_cleared=True`)
- **Minimum WLL Safety Factor**: `25.10x` (ANSI E1.47 / OSHA Floor `>= 10.0x`)
- **Max Vehicle Stopping Distance**: `0.00 m`
- **Peak Theatrical Haze**: `3.187 mg/m3` (OSHA PEL `<= 5.0 mg/m3`)
- **Max SFX Sync Tolerance**: `+/-12.0 ms`
- **Stunt COI Rider Required**: `False`

## Per-Scene Stunt Physics & Clearance Matrix
| Scene | Discipline | Speed (km/h) | Mu | Stopping (m) | Setback (m) | WLL SF | Haze (mg/m3) | Sync (ms) | Status |
|---|---|---|---|---|---|---|---|---|---|
| SC01 | `atmospheric_wind_haze` | 0.0 | 0.70 | 0.00 | 5.00 | 25.10x | 1.000 | +/-12 | `physics_cleared` |
| SC02 | `atmospheric_wind_haze` | 0.0 | 0.70 | 0.00 | 5.00 | 25.10x | 1.000 | +/-12 | `physics_cleared` |
| SC03 | `atmospheric_wind_haze` | 0.0 | 0.70 | 0.00 | 5.00 | 25.10x | 1.000 | +/-12 | `physics_cleared` |
| SC04 | `atmospheric_wind_haze` | 0.0 | 0.70 | 0.00 | 5.00 | 25.10x | 1.000 | +/-12 | `physics_cleared` |

## Rigging Load Schedule (ANSI E1.47 / OSHA)
| Rig ID | Scene | RBS (kN) | Dynamic Load (kg) | Arrest G | WLL SF | Compliant | Anchor Point |
|---|---|---|---|---|---|---|---|
| `RIG-SC01-01` | SC01 | 32.0 | 65.0 | 2.0g | 25.10x | `True` | ATELIER-GRID-C2 (Rated Box-Truss & Water-Tank Slab Load) |
| `RIG-SC02-01` | SC02 | 32.0 | 65.0 | 2.0g | 25.10x | `True` | ATELIER-GRID-C2 (Rated Box-Truss & Water-Tank Slab Load) |
| `RIG-SC03-01` | SC03 | 32.0 | 65.0 | 2.0g | 25.10x | `True` | ATELIER-GRID-C2 (Rated Box-Truss & Water-Tank Slab Load) |
| `RIG-SC04-01` | SC04 | 32.0 | 65.0 | 2.0g | 25.10x | `True` | ATELIER-GRID-C2 (Rated Box-Truss & Water-Tank Slab Load) |

## SMPTE Practical SFX Trigger Cues
| Cue ID | Scene | Trigger TC | Mode | Effect | Sync (ms) | Haze (mg/m3) | Exclusion (m) |
|---|---|---|---|---|---|---|---|
| `SFX-SC01-01` | SC01 | `01:00:01:12` | `dmx_relay` | Laminar 6.5 m/s silk wind turbine, optical water-tank slab load & fine MDG glycol haze | +/-12 | 1.000 | 4.5 |
| `SFX-SC02-01` | SC02 | `01:00:11:12` | `dmx_relay` | Laminar 6.5 m/s silk wind turbine, optical water-tank slab load & fine MDG glycol haze | +/-12 | 1.000 | 4.5 |
| `SFX-SC03-01` | SC03 | `01:00:21:12` | `dmx_relay` | Laminar 6.5 m/s silk wind turbine, optical water-tank slab load & fine MDG glycol haze | +/-12 | 1.000 | 4.5 |
| `SFX-SC04-01` | SC04 | `01:00:31:12` | `dmx_relay` | Laminar 6.5 m/s silk wind turbine, optical water-tank slab load & fine MDG glycol haze | +/-12 | 1.000 | 4.5 |

## Compliance & Engineering Notes
- All 4 scene rigging & practical SFX physics specs cleared (min WLL=25.1x, peak haze=3.19mg/m3).
