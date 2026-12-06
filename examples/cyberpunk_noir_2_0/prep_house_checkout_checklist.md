# Prep-House Equipment Checkout & COI Gate — `EQ-AUTO-B8038E5C`

- **Prep House**: Panavision / ARRI Rental Burbank
- **Domain Archetype**: `automotive_robotics`
- **Shoot Days / 3-Day Week Factor**: `3d` / `1.00x`
- **Rental Total vs AICP Sec E Cap**: `$53,850.00` / `$68,913.00`
- **Replacement Value vs COI Floater Limit**: `$1,680,000.00` / `$2,000,000.00` (`coi_cap_ok=True`)
- **Truck Stalls & Gross Weight**: `7` stalls | `8,640.0 kg` (`27.4%` payload)
- **Gates**: `vignette_clear=True` | `mag_redundancy=True` | `spare_bodies=True`
- **Checkout Status**: `cleared`
- **Telemetry Token**: `[EQUIPMENT_RENTAL: id=EQ-AUTO-B8038E5C | house=Panavision / ARRI Rental Burbank | cost=$53,850/68,913 | coi=$1,680,000/2,000,000 | stalls=7 | wt=8640kg | vignette=True | mags=True | spares=True | status=cleared]`

## Scene Package & Optical Vignette Gate
| Scene | Lens / Squeeze | Filter Tray | Vignette Clear | Spare Bodies | Mags (GB) | Req Redundancy (GB) | Ratio | Status |
|---|---|---|---|---|---|---|---|---|
| SC01 | 28mm / 1.8x | `mattebox_6x6` | `True` | 1 | 4096 | 7 | 1098.1x | `cleared` |
| SC02 | 28mm / 1.8x | `mattebox_6x6` | `True` | 1 | 4096 | 7 | 1098.1x | `cleared` |

## Prep-House Bench Signoff Checklist
- [x] Optical collimation, flange focal depth & anamorphic squeeze grid verified
- [x] Matte-box filter tray clearance verified against widest & anamorphic focal lengths
- [x] Hot-spare camera body, wireless FIZ & Teradek Bolt links paired
- [x] Media mags formatted & dual-RAID checksum throughput verified (>=2.0x data redundancy)
- [x] Truck bay tie-down straps, lithium battery hazmat placards & COI Equipment Floater bound
