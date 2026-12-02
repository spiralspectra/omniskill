# Prompt A/B Benchmark & Cross-Department Coherence Report — Solarpunk Architectural Sanctuary Featur

- **Benchmark Version**: `2.24.0`
- **Variants Evaluated**: `6`
- **Mean Baseline Score**: `97.19`
- **Mean Winner Score**: `98.37` (`+1.18` pts lift)
- **Mean Attention Efficiency**: `98.8 / 100.0`
- **Cross-Department Conflicts**: `2` (Critical: `0`)

## Per-Scene Benchmark Summary

| Scene | Winner Variant | Strategy | Baseline | Winner | Lift | Attn Eff | Overhead | CRAFT Entropy | Conflicts | Risk |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| SC01 (Solarpunk Architectural Sanctuary Featur - Initiation) | `SC01_V_C` | `conflict_reconciled` | 97.25 | 98.62 | +1.37 | 99.0 | 0.0% | 0.978 | 1 | `optimal` |
| SC02 (Solarpunk Architectural Sanctuary Featur - Climax) | `SC02_V_C` | `conflict_reconciled` | 97.14 | 98.12 | +0.98 | 98.5 | 0.0% | 0.968 | 1 | `optimal` |

## Detected Cross-Department Conflicts

| Conflict ID | Scene | Axis | Severity | Dept A | Dept B | Mismatch | Reconciliation Patch |
|---|---:|---|---|---|---|---|---|
| `SC01_LUMA_CONTRAST` | SC01 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=44.4 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
| `SC02_LUMA_CONTRAST` | SC02 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=44.8 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
