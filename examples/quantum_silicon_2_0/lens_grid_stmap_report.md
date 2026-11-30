# VFX Matchmove, Brown-Conrady Lens Grid & ST-Map Report — Advanced Quantum Computing Silicon Proce

- **Solve Engine**: `OmniMatchmove v2.22.0` @ `24.0 fps` (`3840x2160`)
- **Lens Grid Slate Code**: `GRID-ADVANCEDQU-02SC`
- **Sub-Pixel RMSE Gate (`<= 0.65 px`)**: `PASSED`
- **Max Reprojection RMSE**: `0.188 px`
- **Mean Overscan Padding**: `3.23%`
- **Sub-Pixel Pass Count**: `2/2`
- **Flagged Scenes**: `None`

## Per-Scene Brown-Conrady Calibration & Rolling-Shutter Telemetry

| Scene | Lens / Model | k1 / k2 / k3 | Corner Warp | Overscan Canvas | RS Skew | Fiducials | RMSE | Status |
|---:|---|---|---:|---|---:|---:|---:|---|
| SC01 | 85mm (`telephoto_pincushion`) | `+0.0180` / `+0.0030` / `+0.0004` | 48.1 px (2.18%) | `3966x2230` (+3.2%) | 0.00 px | 20 | 0.188 px | `solved_subpixel` |
| SC02 | 85mm (`telephoto_pincushion`) | `+0.0180` / `+0.0030` / `+0.0004` | 48.1 px (2.18%) | `3966x2230` (+3.2%) | 0.00 px | 20 | 0.188 px | `solved_subpixel` |

## Nuke / 3DEqualizer Camera Solve & ST-Map Integration

- **8-Column Camera Solve**: `camera_track_solve.chan` (`frame tx ty tz rx ry rz vfov`)
- **Distortion Coefficients Table**: `lens_distortion_table.csv` (even-aligned ST-Map overscan dimensions)
- **JSON Manifest**: `vfx_matchmove_manifest.json`
