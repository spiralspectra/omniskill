# Prompt A/B Benchmark & Cross-Department Coherence Report — Minimalist Luxury Haute Couture Silk Vel

- **Benchmark Version**: `2.26.0`
- **Variants Evaluated**: `6`
- **Mean Baseline Score**: `94.75`
- **Mean Winner Score**: `97.81` (`+3.06` pts lift)
- **Mean Attention Efficiency**: `93.0 / 100.0`
- **Cross-Department Conflicts**: `4` (Critical: `0`)

## Per-Scene Benchmark Summary

| Scene | Winner Variant | Strategy | Baseline | Winner | Lift | Attn Eff | Overhead | CRAFT Entropy | Conflicts | Risk |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| SC01 (Minimalist Luxury Haute Couture Silk Vel - Initiation) | `SC01_V_C` | `conflict_reconciled` | 95.59 | 97.55 | +1.96 | 96.3 | 0.0% | 0.919 | 2 | `optimal` |
| SC02 (Minimalist Luxury Haute Couture Silk Vel - Climax) | `SC02_V_C` | `conflict_reconciled` | 93.92 | 98.08 | +4.16 | 89.7 | 0.0% | 0.771 | 2 | `optimal` |

## Detected Cross-Department Conflicts

| Conflict ID | Scene | Axis | Severity | Dept A | Dept B | Mismatch | Reconciliation Patch |
|---|---:|---|---|---|---|---|---|
| `SC01_KELVIN` | SC01 | `ColorTemp_Kelvin` | `warning` | LightingRig | LocationScout | Key lighting CCT 5600K diverges from LocationScout 3777K by 1823K (>1400K). | Harmonize key and ambient color balance around 4700K with calibrated CTO/CTB filtration. |
| `SC01_LUMA_CONTRAST` | SC01 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=40.7 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
| `SC02_KELVIN` | SC02 | `ColorTemp_Kelvin` | `warning` | LightingRig | LocationScout | Key lighting CCT 5600K diverges from LocationScout 3777K by 1823K (>1400K). | Harmonize key and ambient color balance around 4700K with calibrated CTO/CTB filtration. |
| `SC02_LUMA_CONTRAST` | SC02 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=41.2 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
