# Prompt A/B Benchmark & Cross-Department Coherence Report — SEPHORA: London Pulse (Midnight Velvet)

- **Benchmark Version**: `2.32.0`
- **Variants Evaluated**: `12`
- **Mean Baseline Score**: `93.11`
- **Mean Winner Score**: `95.90` (`+2.79` pts lift)
- **Mean Attention Efficiency**: `93.5 / 100.0`
- **Cross-Department Conflicts**: `8` (Critical: `0`)

## Per-Scene Benchmark Summary

| Scene | Winner Variant | Strategy | Baseline | Winner | Lift | Attn Eff | Overhead | CRAFT Entropy | Conflicts | Risk |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| SC01 (The Soho Stare & The Night Pan) | `SC01_V_C` | `conflict_reconciled` | 93.42 | 95.62 | +2.20 | 95.7 | 0.0% | 0.959 | 2 | `optimal` |
| SC02 (The Flagship Infiltration: Tactile Glamour) | `SC02_V_C` | `conflict_reconciled` | 90.32 | 94.89 | +4.57 | 85.3 | 0.0% | 0.728 | 2 | `optimal` |
| SC03 (The Soho Runway Strut) | `SC03_V_C` | `conflict_reconciled` | 94.09 | 96.49 | +2.40 | 96.4 | 0.0% | 0.970 | 2 | `optimal` |
| SC04 (The Bag Lock & The Soho Freeze) | `SC04_V_C` | `conflict_reconciled` | 94.61 | 96.61 | +2.00 | 96.5 | 0.0% | 0.961 | 2 | `optimal` |

## Detected Cross-Department Conflicts

| Conflict ID | Scene | Axis | Severity | Dept A | Dept B | Mismatch | Reconciliation Patch |
|---|---:|---|---|---|---|---|---|
| `SC01_KELVIN` | SC01 | `ColorTemp_Kelvin` | `warning` | LightingRig | LocationScout | Key lighting CCT 5600K diverges from LocationScout 7703K by 2103K (>1400K). | Harmonize key and ambient color balance around 6700K with calibrated CTO/CTB filtration. |
| `SC01_LUMA_CONTRAST` | SC01 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=41.2 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
| `SC02_KELVIN` | SC02 | `ColorTemp_Kelvin` | `warning` | LightingRig | LocationScout | Key lighting CCT 5600K diverges from LocationScout 3777K by 1823K (>1400K). | Harmonize key and ambient color balance around 4700K with calibrated CTO/CTB filtration. |
| `SC02_LUMA_CONTRAST` | SC02 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=41.4 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
| `SC03_KELVIN` | SC03 | `ColorTemp_Kelvin` | `warning` | LightingRig | LocationScout | Key lighting CCT 5600K diverges from LocationScout 7703K by 2103K (>1400K). | Harmonize key and ambient color balance around 6700K with calibrated CTO/CTB filtration. |
| `SC03_LUMA_CONTRAST` | SC03 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=42.1 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
| `SC04_KELVIN` | SC04 | `ColorTemp_Kelvin` | `warning` | LightingRig | LocationScout | Key lighting CCT 5600K diverges from LocationScout 7703K by 2103K (>1400K). | Harmonize key and ambient color balance around 6700K with calibrated CTO/CTB filtration. |
| `SC04_LUMA_CONTRAST` | SC04 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=42.2 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
