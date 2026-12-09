# Stunt Rigging & Practical SFX Engineering Tech Plan — IKEA: The Living Room Unfolds

- **Telemetry Token**: `[STUNT_SFX: RIG=structural_water_weather | WLL=22.2x | STOP=0.0m | HAZE=0.60mg/m3 | SYNC=+/-12ms | physics_cleared]`
- **Commercial Domain**: `architectural_sanctuary`
- **Storytelling Mode**: `Mode A: Parallel Multi-Scene Cut (Montage)`
- **Clearance Status**: `physics_cleared` (`all_physics_cleared=True`)
- **Minimum WLL Safety Factor**: `22.25x` (ANSI E1.47 / OSHA Floor `>= 10.0x`)
- **Max Vehicle Stopping Distance**: `0.00 m`
- **Peak Theatrical Haze**: `0.600 mg/m3` (OSHA PEL `<= 5.0 mg/m3`)
- **Max SFX Sync Tolerance**: `+/-12.0 ms`
- **Stunt COI Rider Required**: `False`

## Per-Scene Stunt Physics & Clearance Matrix
| Scene | Discipline | Speed (km/h) | Mu | Stopping (m) | Setback (m) | WLL SF | Haze (mg/m3) | Sync (ms) | Status |
|---|---|---|---|---|---|---|---|---|---|
| SC01 | `structural_water_weather` | 0.0 | 0.68 | 0.00 | 6.00 | 22.25x | 0.600 | +/-12 | `physics_cleared` |
| SC02 | `structural_water_weather` | 0.0 | 0.68 | 0.00 | 6.00 | 22.25x | 0.600 | +/-12 | `physics_cleared` |
| SC03 | `structural_water_weather` | 0.0 | 0.68 | 0.00 | 6.00 | 22.25x | 0.600 | +/-12 | `physics_cleared` |
| SC04 | `structural_water_weather` | 0.0 | 0.68 | 0.00 | 6.00 | 22.25x | 0.600 | +/-12 | `physics_cleared` |

## Rigging Load Schedule (ANSI E1.47 / OSHA)
| Rig ID | Scene | RBS (kN) | Dynamic Load (kg) | Arrest G | WLL SF | Compliant | Anchor Point |
|---|---|---|---|---|---|---|---|
| `RIG-SC01-01` | SC01 | 48.0 | 110.0 | 2.0g | 22.25x | `True` | RAIN-TOWER-F1 (Ballasted Truss Span <= 300 kg/m2) |
| `RIG-SC02-01` | SC02 | 48.0 | 110.0 | 2.0g | 22.25x | `True` | RAIN-TOWER-F1 (Ballasted Truss Span <= 300 kg/m2) |
| `RIG-SC03-01` | SC03 | 48.0 | 110.0 | 2.0g | 22.25x | `True` | RAIN-TOWER-F1 (Ballasted Truss Span <= 300 kg/m2) |
| `RIG-SC04-01` | SC04 | 48.0 | 110.0 | 2.0g | 22.25x | `True` | RAIN-TOWER-F1 (Ballasted Truss Span <= 300 kg/m2) |

## SMPTE Practical SFX Trigger Cues
| Cue ID | Scene | Trigger TC | Mode | Effect | Sync (ms) | Haze (mg/m3) | Exclusion (m) |
|---|---|---|---|---|---|---|---|
| `SFX-SC01-01` | SC01 | `01:00:01:12` | `dmx_relay` | Practical rain-tower (45 L/min, slab <= 300 kg/m2) & solar bounce gust cutoff <= 28 km/h | +/-12 | 0.600 | 6.0 |
| `SFX-SC02-01` | SC02 | `01:00:09:12` | `dmx_relay` | Practical rain-tower (45 L/min, slab <= 300 kg/m2) & solar bounce gust cutoff <= 28 km/h | +/-12 | 0.600 | 6.0 |
| `SFX-SC03-01` | SC03 | `01:00:17:12` | `dmx_relay` | Practical rain-tower (45 L/min, slab <= 300 kg/m2) & solar bounce gust cutoff <= 28 km/h | +/-12 | 0.600 | 6.0 |
| `SFX-SC04-01` | SC04 | `01:00:25:12` | `dmx_relay` | Practical rain-tower (45 L/min, slab <= 300 kg/m2) & solar bounce gust cutoff <= 28 km/h | +/-12 | 0.600 | 6.0 |

## Compliance & Engineering Notes
- All 4 scene rigging & practical SFX physics specs cleared (min WLL=22.2x, peak haze=0.60mg/m3).
