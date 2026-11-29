# OpenUSD 3D Pre-Vis Stage & Spatial Collision Report — Cyberpunk Neon-Lit High-Speed Electric M

- **USD Spec**: `#usda 1.0` (`upAxis=Y`, `metersPerUnit=1.0`, `fps=24.0`)
- **Total Prims**: `27`
- **LED Volume Included**: `Yes`
- **Min Stage Clearance**: `2.548 m`
- **Collision Violations**: `0`
- **Spatial Gate**: `PASSED`
- **Stage SHA-256**: `49c6a50228ea5a79af60d0ab3e95e3b91c87e6df704e40a69808c39327b28020`

## Per-Scene OpenUSD Camera & Stage Summary

| Scene | Camera Prim | Focal / Aperture / f-Stop | Focus Dist | MoCo KFs | Lights | Actors | Min Dist | Status |
|---:|---|---|---:|---:|---:|---:|---:|---|
| SC01 | `/World/Scenes/SC01/Camera_Main` | 28.0mm / 36.7mm / f/2.0 | 3.28m | 5 | 5 | 2 | 3.28m | `clear` |
| SC02 | `/World/Scenes/SC02/Camera_Main` | 28.0mm / 36.7mm / f/2.0 | 3.28m | 5 | 5 | 2 | 3.28m | `clear` |

## Spatial Collision Checks

| Check ID | Scene | Prim A | Prim B | Measured | Required | Status | Remediation |
|---|---:|---|---|---:|---:|---|---|
| `CHK_01_001` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Subjects/automotive_robotics_primary_s1` | 3.50m | 1.50m | `clear` | — |
| `CHK_01_002` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Subjects/automotive_robotics_anchor_s1` | 3.28m | 1.50m | `clear` | — |
| `CHK_01_003` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Environment/LED_Volume_Wall` | 5.61m | 2.50m | `clear` | — |
| `CHK_01_004` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/KEY_01` | 2.55m | 1.00m | `clear` | — |
| `CHK_01_005` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/FILL_01` | 3.09m | 1.00m | `clear` | — |
| `CHK_01_006` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/RIM_01` | 3.32m | 1.00m | `clear` | — |
| `CHK_01_007` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/KICKER_01` | 4.81m | 1.00m | `clear` | — |
| `CHK_01_008` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/AMBIENT_01` | 3.54m | 1.00m | `clear` | — |
| `CHK_02_009` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Subjects/automotive_robotics_primary_s2` | 3.50m | 1.50m | `clear` | — |
| `CHK_02_010` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Subjects/automotive_robotics_anchor_s2` | 3.28m | 1.50m | `clear` | — |
| `CHK_02_011` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Environment/LED_Volume_Wall` | 5.61m | 2.50m | `clear` | — |
| `CHK_02_012` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/KEY_01` | 2.55m | 1.00m | `clear` | — |
| `CHK_02_013` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/FILL_01` | 3.09m | 1.00m | `clear` | — |
| `CHK_02_014` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/RIM_01` | 3.32m | 1.00m | `clear` | — |
| `CHK_02_015` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/KICKER_01` | 4.81m | 1.00m | `clear` | — |
| `CHK_02_016` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/AMBIENT_01` | 3.54m | 1.00m | `clear` | — |
