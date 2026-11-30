# VFX Matchmove, Brown-Conrady Lens Grid & ST-Map Report — Cyberpunk Neon-Lit High-Speed Electric M

- **Solve Engine**: `OmniMatchmove v2.22.0` @ `24.0 fps` (`3840x2160`)
- **Lens Grid Slate Code**: `GRID-CYBERPUNKN-02SC`
- **Sub-Pixel RMSE Gate (`<= 0.65 px`)**: `PASSED`
- **Max Reprojection RMSE**: `0.255 px`
- **Mean Overscan Padding**: `8.86%`
- **Sub-Pixel Pass Count**: `2/2`
- **Flagged Scenes**: `None`

## Per-Scene Brown-Conrady Calibration & Rolling-Shutter Telemetry

| Scene | Lens / Model | k1 / k2 / k3 | Corner Warp | Overscan Canvas | RS Skew | Fiducials | RMSE | Status |
|---:|---|---|---:|---|---:|---:|---:|---|
| SC01 | 28mm (`anamorphic_2x_mumps`) | `-0.0574` / `+0.0110` / `-0.0018` | 129.7 px (5.89%) | `4182x2352` (+8.9%) | 0.00 px | 24 | 0.255 px | `solved_subpixel` |
| SC02 | 28mm (`anamorphic_2x_mumps`) | `-0.0574` / `+0.0110` / `-0.0018` | 129.7 px (5.89%) | `4182x2352` (+8.9%) | 0.00 px | 24 | 0.255 px | `solved_subpixel` |

## Nuke / 3DEqualizer Camera Solve & ST-Map Integration

- **8-Column Camera Solve**: `camera_track_solve.chan` (`frame tx ty tz rx ry rz vfov`)
- **Distortion Coefficients Table**: `lens_distortion_table.csv` (even-aligned ST-Map overscan dimensions)
- **JSON Manifest**: `vfx_matchmove_manifest.json`
