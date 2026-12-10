# Foley Cue Sheet & International M&E Stem QC Report — SEPHORA: London Pulse (Midnight Velvet)

- **Manifest Version**: `2.32.0`
- **Domain Archetype**: `luxury_fashion`
- **DAW Session Format**: `Pro Tools .ptx / BWF WAV 48kHz 24-bit`
- **International M&E Gate (`<= -60.0 dBFS`)**: `PASSED`
- **Compliant Scenes**: `4/4`
- **Max Dialogue Bleed Floor**: `-68.74 dBFS`
- **Target Integrated M&E Loudness**: `-24.00 LUFS`
- **Total Foley Contact Cues**: `20`

## Per-Scene M&E Stem Isolation & Sync Summary

| Scene | Foley Cues | M&E LUFS | True Peak | Dialogue Bleed | Status | Sync Tol | Token |
|---:|---:|---:|---:|---:|---|---:|---|
| SC01 (The Soho Stare & The Night Pan) | 5 | -24.0 LUFS | -2.0 dBTP | -68.7 dBFS | `clean_isolated` | ±1f | `[FOLEY-ME: SC01 | 5 cues | -68.7dBFS bleed clean_isolated | M&E -24.0 LUFS | ±1f sync]` |
| SC02 (The Flagship Infiltration: Tactile Glamour) | 5 | -24.0 LUFS | -2.0 dBTP | -68.7 dBFS | `clean_isolated` | ±1f | `[FOLEY-ME: SC02 | 5 cues | -68.7dBFS bleed clean_isolated | M&E -24.0 LUFS | ±1f sync]` |
| SC03 (The Soho Runway Strut) | 5 | -24.0 LUFS | -2.0 dBTP | -68.7 dBFS | `clean_isolated` | ±1f | `[FOLEY-ME: SC03 | 5 cues | -68.7dBFS bleed clean_isolated | M&E -24.0 LUFS | ±1f sync]` |
| SC04 (The Bag Lock & The Soho Freeze) | 5 | -24.0 LUFS | -2.0 dBTP | -68.7 dBFS | `clean_isolated` | ±1f | `[FOLEY-ME: SC04 | 5 cues | -68.7dBFS bleed clean_isolated | M&E -24.0 LUFS | ±1f sync]` |

## DAW Stem Routing Matrix (DIA Excluded from M&E)

| Track # | Bus Name | Stem Group | Format | Included in M&E | Bus Trim |
|---:|---|---|---|---|---:|
| 1 | `DIA_MAIN_STEM` | `DIA` | 5.1 | `NO (EXCLUDED)` | +0.0 dB |
| 2 | `FOLEY_SYNC_BUS` | `FOLEY` | 5.1 | `YES` | +0.0 dB |
| 3 | `FX_DESIGN_BUS` | `FX` | 5.1 | `YES` | -1.5 dB |
| 4 | `BG_AMBIENCE_BUS` | `BG` | 5.1 | `YES` | -3.0 dB |
| 5 | `MUS_SCORE_BUS` | `MUS` | 5.1 | `YES` | -2.0 dB |
| 6 | `ME_INTL_PRINT` | `M&E_PRINT` | 5.1 | `YES` | +0.0 dB |
