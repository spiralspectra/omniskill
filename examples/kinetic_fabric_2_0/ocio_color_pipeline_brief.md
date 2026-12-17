# OpenColorIO (OCIO v2.4) & ACES 2.0 Color Pipeline Engineering Brief
**Project**: The Kinetic Fabric: Grounded Innovation
**OCIO Token**: `OCIO-721B3A38D3` | **Domain**: `kinetic_action` | **Mode**: `Mode A`
**Color Standard**: `OCIO v2.4` / `ACES 2.0` | **Working Space**: `ACEScg`

## Executive Colorimetry, Metamerism & Quantization KPIs
- **Min Effective SSI**: `86.5` (Mode A >= `75`, Mode B >= `82`, Hold < `60`)
- **Min Effective TLCI**: `93.5` (Mode A >= `85`, Mode B >= `90`, Hold < `70`)
- **Max IDT Condition Number**: `1.023` (Mode A <= `4.5`, Mode B <= `3.5`)
- **Max AP1 Gamut Excursion**: `0.4747` (Mode A <= `1.00`, Mode B <= `0.92`, Hold > `1.15`)
- **Min Code Values / Stop**: `196.6` (Mode A >= `64`, Mode B >= `128`, Hold < `32`)
- **Overall Clearance**: `True` (Status: `cleared`, Non-Healable Holds: `NONE`)

## Scene-by-Scene OCIO v2.4 IDT, Spectral & Gamut Ledger
| Scene | Camera IDT | Det | Cond | WP Err | SSI | TLCI | AP1 Exc | RGC | CV/Stop | ODT | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S01 | `sony_slog3_sgamut3cine` | `0.684` | `1.02` | `0.0000` | `86.5` | `93.5` | `0.475` | `ON` | `196.6` | `rec2020_pq_1000nit` | `cleared` |
| S02 | `sony_slog3_sgamut3cine` | `0.684` | `1.02` | `0.0000` | `86.5` | `93.5` | `0.475` | `ON` | `196.6` | `rec2020_pq_1000nit` | `cleared` |
| S03 | `sony_slog3_sgamut3cine` | `0.684` | `1.02` | `0.0000` | `86.5` | `93.5` | `0.475` | `ON` | `196.6` | `rec2020_pq_1000nit` | `cleared` |
| S04 | `sony_slog3_sgamut3cine` | `0.684` | `1.02` | `0.0000` | `86.5` | `93.5` | `0.475` | `ON` | `196.6` | `rec2020_pq_1000nit` | `cleared` |
