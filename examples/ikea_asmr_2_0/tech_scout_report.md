# Location Tech Scout & Unit Feasibility Report — IKEA: The Living Room Unfolds

- **Primary Location**: `Minimalist Stockholm Loft` (`interior_practical`)
- **Coordinates & Shoot Date**: `59.3293, 18.0686` on `2026-05-18`
- **Optimal Golden Window**: `18:00 - 21:00`
- **Peak Electrical Load**: `117.93 kW` -> Recommended Tow Generator: `169.52 kVA`
- **Acoustic Noise Floor**: Max `30.6 dBA` (Ceiling `<= 36.0 dBA`)
- **Permit Risk & Basecamp**: `standard_municipal_5day` (`5` lead days) | `6` truck stalls | Cover Set Ready: `True`
- **Feasibility Gate**: `PASS`

## Per-Scene Feasibility Matrix

| Scene | Title | Tag | Call Window | Solar CCT | Ambient dBA | Acoustic Status | Power (kW) | 3-Ph 208V (A) | Cover Set |
|---:|---|---|---|---|---:|---|---:|---:|---|
| SC01 | The Awakening Box | `INT` | `06:00 - 08:00` | 4426K | 29.0 | `quiet_certified` | 117.93 | 363.7A | Daylight-matched 18K HMI / SkyPanel window rig on Soundstage C |
| SC02 | The Hyper-Kinetic Self-Assembly | `INT` | `18:00 - 21:00` | 3689K | 29.8 | `quiet_certified` | 117.93 | 363.7A | Daylight-matched 18K HMI / SkyPanel window rig on Soundstage C |
| SC03 | Upholstery & Soft Architecture | `INT` | `06:00 - 08:00` | 4426K | 30.6 | `quiet_certified` | 117.93 | 363.7A | Daylight-matched 18K HMI / SkyPanel window rig on Soundstage C |
| SC04 | The Final Flourish & The ASMR Stillness | `INT` | `06:00 - 08:00` | 4426K | 29.0 | `quiet_certified` | 117.93 | 363.7A | Daylight-matched 18K HMI / SkyPanel window rig on Soundstage C |

## Hourly Solar Ephemeris (06:00–20:00)

| Local Hour | Elevation | Azimuth | Shadow Ratio | Est. CCT | Suitability |
|---|---:|---:|---:|---:|---|
| 06:00 | 18.68° | 83.11° | 2.96x | 4426K | `daylight_diffused` |
| 07:00 | 26.32° | 96.00° | 2.02x | 4712K | `daylight_diffused` |
| 08:00 | 33.76° | 109.92° | 1.50x | 4991K | `daylight_diffused` |
| 09:00 | 40.52° | 125.53° | 1.17x | 5245K | `daylight_diffused` |
| 10:00 | 45.98° | 143.50° | 0.97x | 5449K | `daylight_diffused` |
| 11:00 | 49.37° | 163.95° | 0.86x | 5576K | `daylight_diffused` |
| 12:00 | 50.05° | 185.86° | 0.84x | 5600K | `harsh_overhead_flag` |
| 13:00 | 47.87° | 207.21° | 0.90x | 5520K | `daylight_diffused` |
| 14:00 | 43.28° | 226.38° | 1.06x | 5348K | `daylight_diffused` |
| 15:00 | 37.04° | 243.03° | 1.32x | 5114K | `daylight_diffused` |
| 16:00 | 29.85° | 257.65° | 1.74x | 4844K | `daylight_diffused` |
| 17:00 | 22.25° | 270.95° | 2.44x | 4559K | `daylight_diffused` |
| 18:00 | 14.68° | 283.54° | 3.82x | 3689K | `optimal_golden_hour` |
| 19:00 | 7.49° | 295.96° | 7.60x | 3450K | `optimal_golden_hour` |
| 20:00 | 1.03° | 308.58° | 10.00x | 3234K | `optimal_golden_hour` |
