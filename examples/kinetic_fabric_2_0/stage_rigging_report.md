# OpenUSD 3D Pre-Vis Stage & Spatial Collision Report — The Kinetic Fabric: Grounded Innovation

- **USD Spec**: `#usda 1.0` (`upAxis=Y`, `metersPerUnit=1.0`, `fps=24.0`)
- **Total Prims**: `45`
- **LED Volume Included**: `Yes`
- **Min Stage Clearance**: `1.787 m`
- **Collision Violations**: `0`
- **Spatial Gate**: `PASSED`
- **Stage SHA-256**: `35de8863d3fdfaa49304f1dfc897b675dd7aa7dda6d0a6b69baf8b0a900b2ebb`

## Per-Scene OpenUSD Camera & Stage Summary

| Scene | Camera Prim | Focal / Aperture / f-Stop | Focus Dist | MoCo KFs | Lights | Actors | Min Dist | Status |
|---:|---|---|---:|---:|---:|---:|---:|---|
| SC01 | `/World/Scenes/SC01/Camera_Main` | 35.0mm / 70.4mm / f/2.0 | 1.79m | 5 | 5 | 1 | 1.79m | `clear` |
| SC02 | `/World/Scenes/SC02/Camera_Main` | 35.0mm / 70.4mm / f/2.0 | 1.79m | 5 | 5 | 1 | 1.79m | `clear` |
| SC03 | `/World/Scenes/SC03/Camera_Main` | 35.0mm / 70.4mm / f/2.0 | 1.79m | 5 | 5 | 1 | 1.79m | `clear` |
| SC04 | `/World/Scenes/SC04/Camera_Main` | 35.0mm / 70.4mm / f/2.0 | 1.79m | 5 | 5 | 1 | 1.79m | `clear` |

## Spatial Collision Checks

| Check ID | Scene | Prim A | Prim B | Measured | Required | Status | Remediation |
|---|---:|---|---|---:|---:|---|---|
| `CHK_01_001` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Subjects/Hero_Subject` | 1.79m | 1.50m | `clear` | — |
| `CHK_01_002` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Environment/LED_Volume_Wall` | 5.61m | 2.50m | `clear` | — |
| `CHK_01_003` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/KEY_01` | 2.55m | 1.00m | `clear` | — |
| `CHK_01_004` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/FILL_01` | 3.09m | 1.00m | `clear` | — |
| `CHK_01_005` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/RIM_01` | 3.32m | 1.00m | `clear` | — |
| `CHK_01_006` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/KICKER_01` | 4.81m | 1.00m | `clear` | — |
| `CHK_01_007` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/AMBIENT_01` | 3.54m | 1.00m | `clear` | — |
| `CHK_02_008` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Subjects/Hero_Subject` | 1.79m | 1.50m | `clear` | — |
| `CHK_02_009` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Environment/LED_Volume_Wall` | 5.61m | 2.50m | `clear` | — |
| `CHK_02_010` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/KEY_01` | 2.55m | 1.00m | `clear` | — |
| `CHK_02_011` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/FILL_01` | 3.09m | 1.00m | `clear` | — |
| `CHK_02_012` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/RIM_01` | 3.32m | 1.00m | `clear` | — |
| `CHK_02_013` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/KICKER_01` | 4.81m | 1.00m | `clear` | — |
| `CHK_02_014` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/AMBIENT_01` | 3.54m | 1.00m | `clear` | — |
| `CHK_03_015` | SC03 | `/World/Scenes/SC03/Camera_Main` | `/World/Scenes/SC03/Subjects/Hero_Subject` | 1.79m | 1.50m | `clear` | — |
| `CHK_03_016` | SC03 | `/World/Scenes/SC03/Camera_Main` | `/World/Environment/LED_Volume_Wall` | 5.61m | 2.50m | `clear` | — |
| `CHK_03_017` | SC03 | `/World/Scenes/SC03/Camera_Main` | `/World/Scenes/SC03/Lights/KEY_01` | 2.55m | 1.00m | `clear` | — |
| `CHK_03_018` | SC03 | `/World/Scenes/SC03/Camera_Main` | `/World/Scenes/SC03/Lights/FILL_01` | 3.09m | 1.00m | `clear` | — |
| `CHK_03_019` | SC03 | `/World/Scenes/SC03/Camera_Main` | `/World/Scenes/SC03/Lights/RIM_01` | 3.32m | 1.00m | `clear` | — |
| `CHK_03_020` | SC03 | `/World/Scenes/SC03/Camera_Main` | `/World/Scenes/SC03/Lights/KICKER_01` | 4.81m | 1.00m | `clear` | — |
| `CHK_03_021` | SC03 | `/World/Scenes/SC03/Camera_Main` | `/World/Scenes/SC03/Lights/AMBIENT_01` | 3.54m | 1.00m | `clear` | — |
| `CHK_04_022` | SC04 | `/World/Scenes/SC04/Camera_Main` | `/World/Scenes/SC04/Subjects/Hero_Subject` | 1.79m | 1.50m | `clear` | — |
| `CHK_04_023` | SC04 | `/World/Scenes/SC04/Camera_Main` | `/World/Environment/LED_Volume_Wall` | 5.61m | 2.50m | `clear` | — |
| `CHK_04_024` | SC04 | `/World/Scenes/SC04/Camera_Main` | `/World/Scenes/SC04/Lights/KEY_01` | 2.55m | 1.00m | `clear` | — |
| `CHK_04_025` | SC04 | `/World/Scenes/SC04/Camera_Main` | `/World/Scenes/SC04/Lights/FILL_01` | 3.09m | 1.00m | `clear` | — |
| `CHK_04_026` | SC04 | `/World/Scenes/SC04/Camera_Main` | `/World/Scenes/SC04/Lights/RIM_01` | 3.32m | 1.00m | `clear` | — |
| `CHK_04_027` | SC04 | `/World/Scenes/SC04/Camera_Main` | `/World/Scenes/SC04/Lights/KICKER_01` | 4.81m | 1.00m | `clear` | — |
| `CHK_04_028` | SC04 | `/World/Scenes/SC04/Camera_Main` | `/World/Scenes/SC04/Lights/AMBIENT_01` | 3.54m | 1.00m | `clear` | — |
