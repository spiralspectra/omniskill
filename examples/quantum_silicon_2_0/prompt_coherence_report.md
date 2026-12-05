# Prompt A/B Benchmark & Cross-Department Coherence Report — Advanced Quantum Computing Silicon Proce

- **Benchmark Version**: `2.27.0`
- **Variants Evaluated**: `6`
- **Mean Baseline Score**: `96.69`
- **Mean Winner Score**: `98.78` (`+2.09` pts lift)
- **Mean Attention Efficiency**: `92.8 / 100.0`
- **Cross-Department Conflicts**: `2` (Critical: `0`)

## Per-Scene Benchmark Summary

| Scene | Winner Variant | Strategy | Baseline | Winner | Lift | Attn Eff | Overhead | CRAFT Entropy | Conflicts | Risk |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| SC01 (Advanced Quantum Computing Silicon Proce - Initiation) | `SC01_V_C` | `conflict_reconciled` | 97.47 | 98.78 | +1.31 | 95.9 | 0.0% | 0.908 | 1 | `optimal` |
| SC02 (Advanced Quantum Computing Silicon Proce - Climax) | `SC02_V_C` | `conflict_reconciled` | 95.91 | 98.78 | +2.87 | 89.7 | 0.0% | 0.770 | 1 | `optimal` |

## Detected Cross-Department Conflicts

| Conflict ID | Scene | Axis | Severity | Dept A | Dept B | Mismatch | Reconciliation Patch |
|---|---:|---|---|---|---|---|---|
| `SC01_LUMA_CONTRAST` | SC01 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=38.3 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
| `SC02_LUMA_CONTRAST` | SC02 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=39.1 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
