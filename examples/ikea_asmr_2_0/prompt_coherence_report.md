# Prompt A/B Benchmark & Cross-Department Coherence Report — IKEA: The Living Room Unfolds

- **Benchmark Version**: `2.23.0`
- **Variants Evaluated**: `12`
- **Mean Baseline Score**: `94.10`
- **Mean Winner Score**: `95.95` (`+1.85` pts lift)
- **Mean Attention Efficiency**: `95.4 / 100.0`
- **Cross-Department Conflicts**: `5` (Critical: `0`)

## Per-Scene Benchmark Summary

| Scene | Winner Variant | Strategy | Baseline | Winner | Lift | Attn Eff | Overhead | CRAFT Entropy | Conflicts | Risk |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| SC01 (The Awakening Box) | `SC01_V_C` | `conflict_reconciled` | 95.08 | 96.00 | +0.92 | 96.3 | 0.0% | 0.947 | 1 | `optimal` |
| SC02 (The Hyper-Kinetic Self-Assembly) | `SC02_V_C` | `conflict_reconciled` | 93.38 | 95.86 | +2.48 | 97.5 | 0.0% | 0.972 | 2 | `optimal` |
| SC03 (Upholstery & Soft Architecture) | `SC03_V_C` | `conflict_reconciled` | 94.67 | 95.73 | +1.06 | 96.7 | 0.0% | 0.943 | 1 | `optimal` |
| SC04 (The Final Flourish & The ASMR Stillness) | `SC04_V_C` | `conflict_reconciled` | 93.28 | 96.21 | +2.93 | 91.1 | 0.0% | 0.834 | 1 | `optimal` |

## Detected Cross-Department Conflicts

| Conflict ID | Scene | Axis | Severity | Dept A | Dept B | Mismatch | Reconciliation Patch |
|---|---:|---|---|---|---|---|---|
| `SC01_LUMA_CONTRAST` | SC01 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=49.2 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
| `SC02_KELVIN` | SC02 | `ColorTemp_Kelvin` | `warning` | LightingRig | LocationScout | Key lighting CCT 5600K diverges from LocationScout 3689K by 1911K (>1400K). | Harmonize key and ambient color balance around 4600K with calibrated CTO/CTB filtration. |
| `SC02_LUMA_CONTRAST` | SC02 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=49.8 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
| `SC03_LUMA_CONTRAST` | SC03 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=49.5 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
| `SC04_LUMA_CONTRAST` | SC04 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=50.2 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
