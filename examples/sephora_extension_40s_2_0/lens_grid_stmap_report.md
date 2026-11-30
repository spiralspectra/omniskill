# VFX Matchmove, Brown-Conrady Lens Grid & ST-Map Report — SEPHORA: London Pulse (Continuous 40s Oner)

- **Solve Engine**: `OmniMatchmove v2.22.0` @ `24.0 fps` (`3840x2160`)
- **Lens Grid Slate Code**: `GRID-SEPHORALON-04SC`
- **Sub-Pixel RMSE Gate (`<= 0.65 px`)**: `PASSED`
- **Max Reprojection RMSE**: `0.271 px`
- **Mean Overscan Padding**: `6.38%`
- **Sub-Pixel Pass Count**: `4/4`
- **Flagged Scenes**: `None`

## Per-Scene Brown-Conrady Calibration & Rolling-Shutter Telemetry

| Scene | Lens / Model | k1 / k2 / k3 | Corner Warp | Overscan Canvas | RS Skew | Fiducials | RMSE | Status |
|---:|---|---|---:|---|---:|---:|---:|---|
| SC01 | 50mm (`anamorphic_2x_mumps`) | `-0.0429` / `+0.0110` / `-0.0018` | 86.0 px (3.90%) | `4086x2298` (+6.4%) | 3.70 px | 18 | 0.271 px | `solved_subpixel` |
| SC02 | 50mm (`anamorphic_2x_mumps`) | `-0.0429` / `+0.0110` / `-0.0018` | 86.0 px (3.90%) | `4086x2298` (+6.4%) | 3.70 px | 18 | 0.271 px | `solved_subpixel` |
| SC03 | 50mm (`anamorphic_2x_mumps`) | `-0.0429` / `+0.0110` / `-0.0018` | 86.0 px (3.90%) | `4086x2298` (+6.4%) | 3.70 px | 18 | 0.271 px | `solved_subpixel` |
| SC04 | 50mm (`anamorphic_2x_mumps`) | `-0.0429` / `+0.0110` / `-0.0018` | 86.0 px (3.90%) | `4086x2298` (+6.4%) | 3.70 px | 18 | 0.271 px | `solved_subpixel` |

## Nuke / 3DEqualizer Camera Solve & ST-Map Integration

- **8-Column Camera Solve**: `camera_track_solve.chan` (`frame tx ty tz rx ry rz vfov`)
- **Distortion Coefficients Table**: `lens_distortion_table.csv` (even-aligned ST-Map overscan dimensions)
- **JSON Manifest**: `vfx_matchmove_manifest.json`
