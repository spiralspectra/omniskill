# OpenColorIO (OCIO v2.4) & ACES 2.0 Color Pipeline Engineering Brief
**Project**: Advanced Quantum Computing Silicon Proce
**OCIO Token**: `OCIO-DE7B215257` | **Domain**: `tech_hardware` | **Mode**: `Mode A`
**Color Standard**: `OCIO v2.4` / `ACES 2.0` | **Working Space**: `ACEScg`

## Executive Colorimetry, Metamerism & Quantization KPIs
- **Min Effective SSI**: `91.8` (Mode A >= `75`, Mode B >= `82`, Hold < `60`)
- **Min Effective TLCI**: `96.8` (Mode A >= `85`, Mode B >= `90`, Hold < `70`)
- **Max IDT Condition Number**: `1.000` (Mode A <= `4.5`, Mode B <= `3.5`)
- **Max AP1 Gamut Excursion**: `0.2260` (Mode A <= `1.00`, Mode B <= `0.92`, Hold > `1.15`)
- **Min Code Values / Stop**: `1024.0` (Mode A >= `64`, Mode B >= `128`, Hold < `32`)
- **Overall Clearance**: `True` (Status: `cleared`, Non-Healable Holds: `NONE`)

## Scene-by-Scene OCIO v2.4 IDT, Spectral & Gamut Ledger
| Scene | Camera IDT | Det | Cond | WP Err | SSI | TLCI | AP1 Exc | RGC | CV/Stop | ODT | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S01 | `acescg_exr_16f` | `1.000` | `1.00` | `0.0000` | `91.8` | `96.8` | `0.226` | `ON` | `1024.0` | `rec2020_pq_1000nit` | `cleared` |
| S02 | `acescg_exr_16f` | `1.000` | `1.00` | `0.0000` | `91.8` | `96.8` | `0.226` | `ON` | `1024.0` | `rec2020_pq_1000nit` | `cleared` |
