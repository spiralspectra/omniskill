# OpenColorIO (OCIO v2.4) & ACES 2.0 Color Pipeline Engineering Brief
**Project**: Artisanal Japanese Culinary Ceremonial M
**OCIO Token**: `OCIO-D40C98179B` | **Domain**: `culinary_asmr` | **Mode**: `Mode A`
**Color Standard**: `OCIO v2.4` / `ACES 2.0` | **Working Space**: `ACEScg`

## Executive Colorimetry, Metamerism & Quantization KPIs
- **Min Effective SSI**: `90.0` (Mode A >= `75`, Mode B >= `82`, Hold < `60`)
- **Min Effective TLCI**: `96.0` (Mode A >= `85`, Mode B >= `90`, Hold < `70`)
- **Max IDT Condition Number**: `1.008` (Mode A <= `4.5`, Mode B <= `3.5`)
- **Max AP1 Gamut Excursion**: `0.4675` (Mode A <= `1.00`, Mode B <= `0.92`, Hold > `1.15`)
- **Min Code Values / Stop**: `203.4` (Mode A >= `64`, Mode B >= `128`, Hold < `32`)
- **Overall Clearance**: `True` (Status: `cleared`, Non-Healable Holds: `NONE`)

## Scene-by-Scene OCIO v2.4 IDT, Spectral & Gamut Ledger
| Scene | Camera IDT | Det | Cond | WP Err | SSI | TLCI | AP1 Exc | RGC | CV/Stop | ODT | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S01 | `red_log3g10_rwg` | `0.783` | `1.01` | `0.0000` | `90.0` | `96.0` | `0.468` | `ON` | `203.4` | `rec2020_pq_1000nit` | `cleared` |
| S02 | `red_log3g10_rwg` | `0.783` | `1.01` | `0.0000` | `90.0` | `96.0` | `0.468` | `ON` | `203.4` | `rec2020_pq_1000nit` | `cleared` |
