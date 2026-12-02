# Prompt A/B Benchmark & Cross-Department Coherence Report — The Kinetic Fabric: Grounded Innovation

- **Benchmark Version**: `2.24.0`
- **Variants Evaluated**: `12`
- **Mean Baseline Score**: `93.67`
- **Mean Winner Score**: `95.60` (`+1.93` pts lift)
- **Mean Attention Efficiency**: `93.7 / 100.0`
- **Cross-Department Conflicts**: `4` (Critical: `0`)

## Per-Scene Benchmark Summary

| Scene | Winner Variant | Strategy | Baseline | Winner | Lift | Attn Eff | Overhead | CRAFT Entropy | Conflicts | Risk |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| SC01 (The Microscopic Weave) | `SC01_V_C` | `conflict_reconciled` | 93.98 | 95.32 | +1.34 | 93.9 | 0.0% | 0.865 | 1 | `optimal` |
| SC02 (The Airflow Ignition) | `SC02_V_C` | `conflict_reconciled` | 94.02 | 95.52 | +1.50 | 94.1 | 0.0% | 0.869 | 1 | `optimal` |
| SC03 (The Aerodynamic Deflection) | `SC03_V_C` | `conflict_reconciled` | 92.59 | 96.30 | +3.71 | 90.4 | 0.0% | 0.786 | 1 | `optimal` |
| SC04 (The Deceleration & The Form Lock) | `SC04_V_C` | `conflict_reconciled` | 94.09 | 95.27 | +1.18 | 96.3 | 0.0% | 0.919 | 1 | `optimal` |

## Detected Cross-Department Conflicts

| Conflict ID | Scene | Axis | Severity | Dept A | Dept B | Mismatch | Reconciliation Patch |
|---|---:|---|---|---|---|---|---|
| `SC01_LUMA_CONTRAST` | SC01 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=47.7 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
| `SC02_LUMA_CONTRAST` | SC02 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=48.5 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
| `SC03_LUMA_CONTRAST` | SC03 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=48.2 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
| `SC04_LUMA_CONTRAST` | SC04 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=48.9 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
