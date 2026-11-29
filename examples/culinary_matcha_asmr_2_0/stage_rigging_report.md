# OpenUSD 3D Pre-Vis Stage & Spatial Collision Report — Artisanal Japanese Culinary Ceremonial M

- **USD Spec**: `#usda 1.0` (`upAxis=Y`, `metersPerUnit=1.0`, `fps=24.0`)
- **Total Prims**: `27`
- **LED Volume Included**: `Yes`
- **Min Stage Clearance**: `1.921 m`
- **Collision Violations**: `0`
- **Spatial Gate**: `PASSED`
- **Stage SHA-256**: `589e3ceffee871306dbec201e4d2f2221799760633750ce44b347b8a43acfff5`

## Per-Scene OpenUSD Camera & Stage Summary

| Scene | Camera Prim | Focal / Aperture / f-Stop | Focus Dist | MoCo KFs | Lights | Actors | Min Dist | Status |
|---:|---|---|---:|---:|---:|---:|---:|---|
| SC01 | `/World/Scenes/SC01/Camera_Main` | 100.0mm / 36.0mm / f/2.8 | 1.92m | 5 | 5 | 2 | 1.92m | `clear` |
| SC02 | `/World/Scenes/SC02/Camera_Main` | 100.0mm / 36.0mm / f/2.8 | 1.92m | 5 | 5 | 2 | 1.92m | `clear` |

## Spatial Collision Checks

| Check ID | Scene | Prim A | Prim B | Measured | Required | Status | Remediation |
|---|---:|---|---|---:|---:|---|---|
| `CHK_01_001` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Subjects/culinary_asmr_primary_s1` | 2.17m | 0.35m | `clear` | — |
| `CHK_01_002` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Subjects/culinary_asmr_anchor_s1` | 1.92m | 0.35m | `clear` | — |
| `CHK_01_003` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Environment/LED_Volume_Wall` | 5.61m | 2.00m | `clear` | — |
| `CHK_01_004` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/KEY_01` | 2.55m | 0.75m | `clear` | — |
| `CHK_01_005` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/FILL_01` | 3.09m | 0.75m | `clear` | — |
| `CHK_01_006` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/RIM_01` | 3.32m | 0.75m | `clear` | — |
| `CHK_01_007` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/KICKER_01` | 4.81m | 0.75m | `clear` | — |
| `CHK_01_008` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/AMBIENT_01` | 3.54m | 0.75m | `clear` | — |
| `CHK_02_009` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Subjects/culinary_asmr_primary_s2` | 2.17m | 0.35m | `clear` | — |
| `CHK_02_010` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Subjects/culinary_asmr_anchor_s2` | 1.92m | 0.35m | `clear` | — |
| `CHK_02_011` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Environment/LED_Volume_Wall` | 5.61m | 2.00m | `clear` | — |
| `CHK_02_012` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/KEY_01` | 2.55m | 0.75m | `clear` | — |
| `CHK_02_013` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/FILL_01` | 3.09m | 0.75m | `clear` | — |
| `CHK_02_014` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/RIM_01` | 3.32m | 0.75m | `clear` | — |
| `CHK_02_015` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/KICKER_01` | 4.81m | 0.75m | `clear` | — |
| `CHK_02_016` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/AMBIENT_01` | 3.54m | 0.75m | `clear` | — |
