# OpenUSD 3D Pre-Vis Stage & Spatial Collision Report — SEPHORA: London Pulse (Continuous 40s Oner)

- **USD Spec**: `#usda 1.0` (`upAxis=Y`, `metersPerUnit=1.0`, `fps=24.0`)
- **Total Prims**: `49`
- **LED Volume Included**: `Yes`
- **Min Stage Clearance**: `1.258 m`
- **Collision Violations**: `0`
- **Spatial Gate**: `PASSED`
- **Stage SHA-256**: `f9d6cace6f144bfea662cedf98f9db7c6ebc934efd9e0ab68d7c88fa8436bd4f`

## Per-Scene OpenUSD Camera & Stage Summary

| Scene | Camera Prim | Focal / Aperture / f-Stop | Focus Dist | MoCo KFs | Lights | Actors | Min Dist | Status |
|---:|---|---|---:|---:|---:|---:|---:|---|
| SC01 | `/World/Scenes/SC01/Camera_Main` | 50.0mm / 36.7mm / f/1.8 | 1.26m | 5 | 5 | 2 | 1.26m | `tight_focus_margin` |
| SC02 | `/World/Scenes/SC02/Camera_Main` | 50.0mm / 36.7mm / f/1.8 | 1.26m | 5 | 5 | 2 | 1.26m | `tight_focus_margin` |
| SC03 | `/World/Scenes/SC03/Camera_Main` | 50.0mm / 36.7mm / f/1.8 | 1.26m | 5 | 5 | 2 | 1.26m | `tight_focus_margin` |
| SC04 | `/World/Scenes/SC04/Camera_Main` | 50.0mm / 36.7mm / f/1.8 | 1.26m | 5 | 5 | 2 | 1.26m | `tight_focus_margin` |

## Spatial Collision Checks

| Check ID | Scene | Prim A | Prim B | Measured | Required | Status | Remediation |
|---|---:|---|---|---:|---:|---|---|
| `CHK_01_001` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Subjects/Model_Maya_The_Neon_Siren` | 2.15m | 1.20m | `clear` | — |
| `CHK_01_002` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Subjects/Model_Kaelen_The_Shimmer_Rebel` | 1.26m | 1.20m | `tight_focus_margin` | Verify close-focus minimum object distance (MOD) between /World/Scenes/SC01/Camera_Main and /World/Scenes/SC01/Subjects/Model_Kaelen_The_Shimmer_Rebel. |
| `CHK_01_003` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Environment/LED_Volume_Wall` | 5.61m | 2.50m | `clear` | — |
| `CHK_01_004` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/KEY_01` | 2.55m | 1.00m | `clear` | — |
| `CHK_01_005` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/FILL_01` | 3.09m | 1.00m | `clear` | — |
| `CHK_01_006` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/RIM_01` | 3.32m | 1.00m | `clear` | — |
| `CHK_01_007` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/KICKER_01` | 4.81m | 1.00m | `clear` | — |
| `CHK_01_008` | SC01 | `/World/Scenes/SC01/Camera_Main` | `/World/Scenes/SC01/Lights/AMBIENT_01` | 3.54m | 1.00m | `clear` | — |
| `CHK_02_009` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Subjects/Model_Maya_The_Neon_Siren` | 2.15m | 1.20m | `clear` | — |
| `CHK_02_010` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Subjects/Model_Kaelen_The_Shimmer_Rebel` | 1.26m | 1.20m | `tight_focus_margin` | Verify close-focus minimum object distance (MOD) between /World/Scenes/SC02/Camera_Main and /World/Scenes/SC02/Subjects/Model_Kaelen_The_Shimmer_Rebel. |
| `CHK_02_011` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Environment/LED_Volume_Wall` | 5.61m | 2.50m | `clear` | — |
| `CHK_02_012` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/KEY_01` | 2.55m | 1.00m | `clear` | — |
| `CHK_02_013` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/FILL_01` | 3.09m | 1.00m | `clear` | — |
| `CHK_02_014` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/RIM_01` | 3.32m | 1.00m | `clear` | — |
| `CHK_02_015` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/KICKER_01` | 4.81m | 1.00m | `clear` | — |
| `CHK_02_016` | SC02 | `/World/Scenes/SC02/Camera_Main` | `/World/Scenes/SC02/Lights/AMBIENT_01` | 3.54m | 1.00m | `clear` | — |
| `CHK_03_017` | SC03 | `/World/Scenes/SC03/Camera_Main` | `/World/Scenes/SC03/Subjects/Model_Maya_The_Neon_Siren` | 2.15m | 1.20m | `clear` | — |
| `CHK_03_018` | SC03 | `/World/Scenes/SC03/Camera_Main` | `/World/Scenes/SC03/Subjects/Model_Kaelen_The_Shimmer_Rebel` | 1.26m | 1.20m | `tight_focus_margin` | Verify close-focus minimum object distance (MOD) between /World/Scenes/SC03/Camera_Main and /World/Scenes/SC03/Subjects/Model_Kaelen_The_Shimmer_Rebel. |
| `CHK_03_019` | SC03 | `/World/Scenes/SC03/Camera_Main` | `/World/Environment/LED_Volume_Wall` | 5.61m | 2.50m | `clear` | — |
| `CHK_03_020` | SC03 | `/World/Scenes/SC03/Camera_Main` | `/World/Scenes/SC03/Lights/KEY_01` | 2.55m | 1.00m | `clear` | — |
| `CHK_03_021` | SC03 | `/World/Scenes/SC03/Camera_Main` | `/World/Scenes/SC03/Lights/FILL_01` | 3.09m | 1.00m | `clear` | — |
| `CHK_03_022` | SC03 | `/World/Scenes/SC03/Camera_Main` | `/World/Scenes/SC03/Lights/RIM_01` | 3.32m | 1.00m | `clear` | — |
| `CHK_03_023` | SC03 | `/World/Scenes/SC03/Camera_Main` | `/World/Scenes/SC03/Lights/KICKER_01` | 4.81m | 1.00m | `clear` | — |
| `CHK_03_024` | SC03 | `/World/Scenes/SC03/Camera_Main` | `/World/Scenes/SC03/Lights/AMBIENT_01` | 3.54m | 1.00m | `clear` | — |
| `CHK_04_025` | SC04 | `/World/Scenes/SC04/Camera_Main` | `/World/Scenes/SC04/Subjects/Model_Maya_The_Neon_Siren` | 2.15m | 1.20m | `clear` | — |
| `CHK_04_026` | SC04 | `/World/Scenes/SC04/Camera_Main` | `/World/Scenes/SC04/Subjects/Model_Kaelen_The_Shimmer_Rebel` | 1.26m | 1.20m | `tight_focus_margin` | Verify close-focus minimum object distance (MOD) between /World/Scenes/SC04/Camera_Main and /World/Scenes/SC04/Subjects/Model_Kaelen_The_Shimmer_Rebel. |
| `CHK_04_027` | SC04 | `/World/Scenes/SC04/Camera_Main` | `/World/Environment/LED_Volume_Wall` | 5.61m | 2.50m | `clear` | — |
| `CHK_04_028` | SC04 | `/World/Scenes/SC04/Camera_Main` | `/World/Scenes/SC04/Lights/KEY_01` | 2.55m | 1.00m | `clear` | — |
| `CHK_04_029` | SC04 | `/World/Scenes/SC04/Camera_Main` | `/World/Scenes/SC04/Lights/FILL_01` | 3.09m | 1.00m | `clear` | — |
| `CHK_04_030` | SC04 | `/World/Scenes/SC04/Camera_Main` | `/World/Scenes/SC04/Lights/RIM_01` | 3.32m | 1.00m | `clear` | — |
| `CHK_04_031` | SC04 | `/World/Scenes/SC04/Camera_Main` | `/World/Scenes/SC04/Lights/KICKER_01` | 4.81m | 1.00m | `clear` | — |
| `CHK_04_032` | SC04 | `/World/Scenes/SC04/Camera_Main` | `/World/Scenes/SC04/Lights/AMBIENT_01` | 3.54m | 1.00m | `clear` | — |
