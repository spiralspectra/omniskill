# Prep-House Equipment Checkout & COI Gate — `EQ-ARCH-8170E80B`

- **Prep House**: ARRI Rental Stockholm / Cinelease
- **Domain Archetype**: `architectural_sanctuary`
- **Shoot Days / 3-Day Week Factor**: `2d` / `0.85x`
- **Rental Total vs AICP Sec E Cap**: `$23,120.00` / `$29,640.00`
- **Replacement Value vs COI Floater Limit**: `$860,000.00` / `$1,250,000.00` (`coi_cap_ok=True`)
- **Truck Stalls & Gross Weight**: `2` stalls | `3,645.0 kg` (`40.5%` payload)
- **Gates**: `vignette_clear=True` | `mag_redundancy=True` | `spare_bodies=True`
- **Checkout Status**: `cleared`
- **Telemetry Token**: `[EQUIPMENT_RENTAL: id=EQ-ARCH-8170E80B | house=ARRI Rental Stockholm / Cinelease | cost=$23,120/29,640 | coi=$860,000/1,250,000 | stalls=2 | wt=3645kg | vignette=True | mags=True | spares=True | status=cleared]`

## Scene Package & Optical Vignette Gate
| Scene | Lens / Squeeze | Filter Tray | Vignette Clear | Spare Bodies | Mags (GB) | Req Redundancy (GB) | Ratio | Status |
|---|---|---|---|---|---|---|---|---|
| SC01 | 24mm / 1x | `mattebox_4x565` | `True` | 1 | 512 | 6 | 181.6x | `cleared` |
| SC02 | 24mm / 1x | `mattebox_4x565` | `True` | 1 | 512 | 6 | 181.6x | `cleared` |
| SC03 | 24mm / 1x | `mattebox_4x565` | `True` | 1 | 512 | 6 | 181.6x | `cleared` |
| SC04 | 24mm / 1x | `mattebox_4x565` | `True` | 1 | 512 | 6 | 181.6x | `cleared` |

## Prep-House Bench Signoff Checklist
- [x] Optical collimation, flange focal depth & anamorphic squeeze grid verified
- [x] Matte-box filter tray clearance verified against widest & anamorphic focal lengths
- [x] Hot-spare camera body, wireless FIZ & Teradek Bolt links paired
- [x] Media mags formatted & dual-RAID checksum throughput verified (>=2.0x data redundancy)
- [x] Truck bay tie-down straps, lithium battery hazmat placards & COI Equipment Floater bound
