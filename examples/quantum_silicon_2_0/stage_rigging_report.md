# OpenUSD 3D Pre-Vis Stage & Spatial Collision Report — Advanced Quantum Computing Silicon Proce

- **USD Spec**: `#usda 1.0` (`upAxis=Y`, `metersPerUnit=1.0`, `fps=24.0`)
- **Total Prims**: `27`
- **LED Volume Included**: `Yes`
- **Min Stage Clearance**: `1.746 m`
- **Collision Violations**: `0`
- **Spatial Gate**: `PASSED`
- **Stage SHA-256**: `d823978479163ae169ad776760a6a568548803222960341f6bab58221e580d49`

## Per-Scene OpenUSD Camera & Stage Summary

| Scene | Camera Prim | Focal / Aperture / f-Stop | Focus Dist | MoCo KFs | Lights | Actors | Min Dist | Status |
|---:|---|---|---:|---:|---:|---:|---:|---|
| SC01 | `/World/Scenes/SC01/Camera_Main` | 85.0mm / 36.0mm / f/2.8 | 1.75m | 5 | 5 | 2 | 1.75m | `clear` |
| SC02 | `/World/Scenes/SC02/Camera_Main` | 85.0mm / 36.0mm / f/2.8 | 1.75m | 5 | 5 | 2 | 1.75m | `clear` |

## Spatial Collision Checks

| Check ID | Scene | Prim A | Prim B | Measured | Required | Status | Remediation |
|---|---:|---|---|---:|---:|---|---|
| `CHK_01_001` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Subjects/tech_hardware_primary_s1` | 2.07m | 0.45m | `clear` | — |
| `CHK_01_002` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Subjects/tech_hardware_anchor_s1` | 1.75m | 0.45m | `clear` | — |
| `CHK_01_003` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Environment/LED_Volume_Wall` | 5.61m | 2.00m | `clear` | — |
| `CHK_01_004` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/KEY_01` | 2.55m | 0.85m | `clear` | — |
| `CHK_01_005` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/FILL_01` | 3.09m | 0.85m | `clear` | — |
| `CHK_01_006` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/RIM_01` | 3.32m | 0.85m | `clear` | — |
| `CHK_01_007` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/KICKER_01` | 4.81m | 0.85m | `clear` | — |
| `CHK_01_008` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/AMBIENT_01` | 3.54m | 0.85m | `clear` | — |
| `CHK_02_009` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Subjects/tech_hardware_primary_s2` | 2.07m | 0.45m | `clear` | — |
| `CHK_02_010` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Subjects/tech_hardware_anchor_s2` | 1.75m | 0.45m | `clear` | — |
| `CHK_02_011` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Environment/LED_Volume_Wall` | 5.61m | 2.00m | `clear` | — |
| `CHK_02_012` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/KEY_01` | 2.55m | 0.85m | `clear` | — |
| `CHK_02_013` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/FILL_01` | 3.09m | 0.85m | `clear` | — |
| `CHK_02_014` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/RIM_01` | 3.32m | 0.85m | `clear` | — |
| `CHK_02_015` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/KICKER_01` | 4.81m | 0.85m | `clear` | — |
| `CHK_02_016` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/AMBIENT_01` | 3.54m | 0.85m | `clear` | — |
