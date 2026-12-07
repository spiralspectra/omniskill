# Prompt A/B Benchmark & Cross-Department Coherence Report — SEPHORA: London Pulse (Continuous 40s Oner)

- **Benchmark Version**: `2.29.0`
- **Variants Evaluated**: `12`
- **Mean Baseline Score**: `90.11`
- **Mean Winner Score**: `96.16` (`+6.05` pts lift)
- **Mean Attention Efficiency**: `83.4 / 100.0`
- **Cross-Department Conflicts**: `8` (Critical: `0`)

## Per-Scene Benchmark Summary

| Scene | Winner Variant | Strategy | Baseline | Winner | Lift | Attn Eff | Overhead | CRAFT Entropy | Conflicts | Risk |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| SC01 (The Soho Approach) | `SC01_V_C` | `conflict_reconciled` | 89.86 | 95.86 | +6.00 | 85.5 | 0.0% | 0.677 | 2 | `optimal` |
| SC02 (The Store Transition) | `SC02_V_C` | `conflict_reconciled` | 87.70 | 97.06 | +9.36 | 72.8 | 0.0% | 0.396 | 2 | `optimal` |
| SC03 (The Product Flourish) | `SC03_V_C` | `conflict_reconciled` | 92.76 | 95.75 | +2.99 | 93.0 | 0.0% | 0.845 | 2 | `optimal` |
| SC04 (The Climactic Hero Lock) | `SC04_V_C` | `conflict_reconciled` | 90.12 | 95.99 | +5.87 | 82.5 | 0.0% | 0.611 | 2 | `optimal` |

## Detected Cross-Department Conflicts

| Conflict ID | Scene | Axis | Severity | Dept A | Dept B | Mismatch | Reconciliation Patch |
|---|---:|---|---|---|---|---|---|
| `SC01_KELVIN` | SC01 | `ColorTemp_Kelvin` | `warning` | LightingRig | LocationScout | Key lighting CCT 5600K diverges from LocationScout 7703K by 2103K (>1400K). | Harmonize key and ambient color balance around 6700K with calibrated CTO/CTB filtration. |
| `SC01_LUMA_CONTRAST` | SC01 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=41.2 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
| `SC02_KELVIN` | SC02 | `ColorTemp_Kelvin` | `warning` | LightingRig | LocationScout | Key lighting CCT 5600K diverges from LocationScout 7703K by 2103K (>1400K). | Harmonize key and ambient color balance around 6700K with calibrated CTO/CTB filtration. |
| `SC02_LUMA_CONTRAST` | SC02 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=41.4 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
| `SC03_KELVIN` | SC03 | `ColorTemp_Kelvin` | `warning` | LightingRig | LocationScout | Key lighting CCT 5600K diverges from LocationScout 3777K by 1823K (>1400K). | Harmonize key and ambient color balance around 4700K with calibrated CTO/CTB filtration. |
| `SC03_LUMA_CONTRAST` | SC03 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=42.1 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
| `SC04_KELVIN` | SC04 | `ColorTemp_Kelvin` | `warning` | LightingRig | LocationScout | Key lighting CCT 5600K diverges from LocationScout 3777K by 1823K (>1400K). | Harmonize key and ambient color balance around 4700K with calibrated CTO/CTB filtration. |
| `SC04_LUMA_CONTRAST` | SC04 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=42.2 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
