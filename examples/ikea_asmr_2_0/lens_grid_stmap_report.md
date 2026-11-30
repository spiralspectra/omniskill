# VFX Matchmove, Brown-Conrady Lens Grid & ST-Map Report — IKEA: The Living Room Unfolds

- **Solve Engine**: `OmniMatchmove v2.22.0` @ `24.0 fps` (`3840x2160`)
- **Lens Grid Slate Code**: `GRID-IKEATHELIV-04SC`
- **Sub-Pixel RMSE Gate (`<= 0.65 px`)**: `PASSED`
- **Max Reprojection RMSE**: `0.292 px`
- **Mean Overscan Padding**: `7.52%`
- **Sub-Pixel Pass Count**: `4/4`
- **Flagged Scenes**: `None`

## Per-Scene Brown-Conrady Calibration & Rolling-Shutter Telemetry

| Scene | Lens / Model | k1 / k2 / k3 | Corner Warp | Overscan Canvas | RS Skew | Fiducials | RMSE | Status |
|---:|---|---|---:|---|---:|---:|---:|---|
| SC01 | 24mm (`ultra_wide_barrel`) | `-0.0680` / `+0.0150` / `-0.0025` | 123.7 px (5.62%) | `4130x2324` (+7.5%) | 3.00 px | 18 | 0.292 px | `solved_subpixel` |
| SC02 | 24mm (`ultra_wide_barrel`) | `-0.0680` / `+0.0150` / `-0.0025` | 123.7 px (5.62%) | `4130x2324` (+7.5%) | 3.00 px | 18 | 0.292 px | `solved_subpixel` |
| SC03 | 24mm (`ultra_wide_barrel`) | `-0.0680` / `+0.0150` / `-0.0025` | 123.7 px (5.62%) | `4130x2324` (+7.5%) | 3.00 px | 18 | 0.292 px | `solved_subpixel` |
| SC04 | 24mm (`ultra_wide_barrel`) | `-0.0680` / `+0.0150` / `-0.0025` | 123.7 px (5.62%) | `4130x2324` (+7.5%) | 3.00 px | 18 | 0.292 px | `solved_subpixel` |

## Nuke / 3DEqualizer Camera Solve & ST-Map Integration

- **8-Column Camera Solve**: `camera_track_solve.chan` (`frame tx ty tz rx ry rz vfov`)
- **Distortion Coefficients Table**: `lens_distortion_table.csv` (even-aligned ST-Map overscan dimensions)
- **JSON Manifest**: `vfx_matchmove_manifest.json`
