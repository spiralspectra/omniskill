# Location Tech Scout & Unit Feasibility Report — The Kinetic Fabric: Grounded Innovation

- **Primary Location**: `Aerodynamic Wind Tunnel Test Lab` (`led_volume_hybrid`)
- **Coordinates & Shoot Date**: `34.0407, -118.2351` on `2026-07-10`
- **Optimal Golden Window**: `18:00 - 20:00`
- **Peak Electrical Load**: `131.93 kW` -> Recommended Tow Generator: `189.65 kVA`
- **Acoustic Noise Floor**: Max `46.6 dBA` (Ceiling `<= 54.0 dBA`)
- **Permit Risk & Basecamp**: `special_pyro_aerial_21day` (`21` lead days) | `16` truck stalls | Cover Set Ready: `True`
- **Feasibility Gate**: `PASS`

## Per-Scene Feasibility Matrix

| Scene | Title | Tag | Call Window | Solar CCT | Ambient dBA | Acoustic Status | Power (kW) | 3-Ph 208V (A) | Cover Set |
|---:|---|---|---|---|---:|---|---:|---:|---|
| SC01 | The Microscopic Weave | `INT` | `08:00 - 18:00 (Stage Lock)` | 5600K | 45.0 | `quiet_certified` | 131.93 | 406.9A | StageCraft Volume Alpha (24m curved LED wall + overhead rain truss) |
| SC02 | The Airflow Ignition | `INT` | `08:00 - 18:00 (Stage Lock)` | 5600K | 45.8 | `quiet_certified` | 131.93 | 406.9A | StageCraft Volume Alpha (24m curved LED wall + overhead rain truss) |
| SC03 | The Aerodynamic Deflection | `INT` | `08:00 - 18:00 (Stage Lock)` | 5600K | 46.6 | `quiet_certified` | 131.93 | 406.9A | StageCraft Volume Alpha (24m curved LED wall + overhead rain truss) |
| SC04 | The Deceleration & The Form Lock | `INT` | `08:00 - 18:00 (Stage Lock)` | 5600K | 45.0 | `quiet_certified` | 131.93 | 406.9A | StageCraft Volume Alpha (24m curved LED wall + overhead rain truss) |

## Hourly Solar Ephemeris (06:00–20:00)

| Local Hour | Elevation | Azimuth | Shadow Ratio | Est. CCT | Suitability |
|---|---:|---:|---:|---:|---|
| 06:00 | 12.64° | 71.55° | 4.46x | 3621K | `optimal_golden_hour` |
| 07:00 | 24.65° | 78.91° | 2.18x | 4649K | `daylight_diffused` |
| 08:00 | 36.97° | 86.39° | 1.33x | 5111K | `daylight_diffused` |
| 09:00 | 49.38° | 94.96° | 0.86x | 5577K | `daylight_diffused` |
| 10:00 | 61.59° | 106.81° | 0.54x | 5600K | `harsh_overhead_flag` |
| 11:00 | 72.64° | 129.12° | 0.31x | 5600K | `harsh_overhead_flag` |
| 12:00 | 78.18° | 182.36° | 0.21x | 5600K | `harsh_overhead_flag` |
| 13:00 | 71.96° | 233.13° | 0.33x | 5600K | `harsh_overhead_flag` |
| 14:00 | 60.76° | 254.22° | 0.56x | 5600K | `harsh_overhead_flag` |
| 15:00 | 48.52° | 265.71° | 0.88x | 5545K | `daylight_diffused` |
| 16:00 | 36.10° | 274.15° | 1.37x | 5079K | `daylight_diffused` |
| 17:00 | 23.80° | 281.60° | 2.27x | 4618K | `daylight_diffused` |
| 18:00 | 11.82° | 288.97° | 4.78x | 3594K | `optimal_golden_hour` |
| 19:00 | 0.37° | 296.88° | 10.00x | 3212K | `optimal_golden_hour` |
| 20:00 | -10.24° | 305.87° | 10.00x | 9200K | `controlled_stage_anytime` |
