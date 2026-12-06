# Prep-House Equipment Checkout & COI Gate — `EQ-KINE-EFEA5B60`

- **Prep House**: MBS Equipment & Panavision
- **Domain Archetype**: `kinetic_action`
- **Shoot Days / 3-Day Week Factor**: `2d` / `0.85x`
- **Rental Total vs AICP Sec E Cap**: `$46,240.00` / `$59,280.00`
- **Replacement Value vs COI Floater Limit**: `$1,620,000.00` / `$2,000,000.00` (`coi_cap_ok=True`)
- **Truck Stalls & Gross Weight**: `6` stalls | `8,065.0 kg` (`29.9%` payload)
- **Gates**: `vignette_clear=True` | `mag_redundancy=True` | `spare_bodies=True`
- **Checkout Status**: `cleared`
- **Telemetry Token**: `[EQUIPMENT_RENTAL: id=EQ-KINE-EFEA5B60 | house=MBS Equipment & Panavision | cost=$46,240/59,280 | coi=$1,620,000/2,000,000 | stalls=6 | wt=8065kg | vignette=True | mags=True | spares=True | status=cleared]`

## Scene Package & Optical Vignette Gate
| Scene | Lens / Squeeze | Filter Tray | Vignette Clear | Spare Bodies | Mags (GB) | Req Redundancy (GB) | Ratio | Status |
|---|---|---|---|---|---|---|---|---|
| SC01 | 35mm / 1.33x | `mattebox_4x565` | `True` | 1 | 2048 | 20 | 205.2x | `cleared` |
| SC02 | 35mm / 1.33x | `mattebox_4x565` | `True` | 1 | 2048 | 20 | 205.2x | `cleared` |
| SC03 | 35mm / 1.33x | `mattebox_4x565` | `True` | 1 | 2048 | 20 | 205.2x | `cleared` |
| SC04 | 35mm / 1.33x | `mattebox_4x565` | `True` | 1 | 2048 | 20 | 205.2x | `cleared` |

## Prep-House Bench Signoff Checklist
- [x] Optical collimation, flange focal depth & anamorphic squeeze grid verified
- [x] Matte-box filter tray clearance verified against widest & anamorphic focal lengths
- [x] Hot-spare camera body, wireless FIZ & Teradek Bolt links paired
- [x] Media mags formatted & dual-RAID checksum throughput verified (>=2.0x data redundancy)
- [x] Truck bay tie-down straps, lithium battery hazmat placards & COI Equipment Floater bound
