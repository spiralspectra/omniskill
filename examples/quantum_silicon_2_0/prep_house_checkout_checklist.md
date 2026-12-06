# Prep-House Equipment Checkout & COI Gate — `EQ-TECH-F745C91E`

- **Prep House**: Keslow Camera & Leitz Cleanroom
- **Domain Archetype**: `tech_hardware`
- **Shoot Days / 3-Day Week Factor**: `2d` / `0.85x`
- **Rental Total vs AICP Sec E Cap**: `$26,860.00` / `$34,580.00`
- **Replacement Value vs COI Floater Limit**: `$940,000.00` / `$1,500,000.00` (`coi_cap_ok=True`)
- **Truck Stalls & Gross Weight**: `2` stalls | `3,255.0 kg` (`36.2%` payload)
- **Gates**: `vignette_clear=True` | `mag_redundancy=True` | `spare_bodies=True`
- **Checkout Status**: `cleared`
- **Telemetry Token**: `[EQUIPMENT_RENTAL: id=EQ-TECH-F745C91E | house=Keslow Camera & Leitz Cleanroom | cost=$26,860/34,580 | coi=$940,000/1,500,000 | stalls=2 | wt=3255kg | vignette=True | mags=True | spares=True | status=cleared]`

## Scene Package & Optical Vignette Gate
| Scene | Lens / Squeeze | Filter Tray | Vignette Clear | Spare Bodies | Mags (GB) | Req Redundancy (GB) | Ratio | Status |
|---|---|---|---|---|---|---|---|---|
| SC01 | 85mm / 1x | `mattebox_4x565` | `True` | 1 | 1024 | 4 | 522.5x | `cleared` |
| SC02 | 85mm / 1x | `mattebox_4x565` | `True` | 1 | 1024 | 4 | 522.5x | `cleared` |

## Prep-House Bench Signoff Checklist
- [x] Optical collimation, flange focal depth & anamorphic squeeze grid verified
- [x] Matte-box filter tray clearance verified against widest & anamorphic focal lengths
- [x] Hot-spare camera body, wireless FIZ & Teradek Bolt links paired
- [x] Media mags formatted & dual-RAID checksum throughput verified (>=2.0x data redundancy)
- [x] Truck bay tie-down straps, lithium battery hazmat placards & COI Equipment Floater bound
