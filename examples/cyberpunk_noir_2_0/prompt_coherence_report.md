# Prompt A/B Benchmark & Cross-Department Coherence Report — Cyberpunk Neon-Lit High-Speed Electric M

- **Benchmark Version**: `2.23.0`
- **Variants Evaluated**: `6`
- **Mean Baseline Score**: `95.69`
- **Mean Winner Score**: `97.76` (`+2.08` pts lift)
- **Mean Attention Efficiency**: `96.8 / 100.0`
- **Cross-Department Conflicts**: `4` (Critical: `0`)

## Per-Scene Benchmark Summary

| Scene | Winner Variant | Strategy | Baseline | Winner | Lift | Attn Eff | Overhead | CRAFT Entropy | Conflicts | Risk |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| SC01 (Cyberpunk Neon-Lit High-Speed Electric M - Initiation) | `SC01_V_C` | `conflict_reconciled` | 96.06 | 98.18 | +2.12 | 98.3 | 0.0% | 0.961 | 2 | `optimal` |
| SC02 (Cyberpunk Neon-Lit High-Speed Electric M - Climax) | `SC02_V_C` | `conflict_reconciled` | 95.31 | 97.34 | +2.03 | 95.2 | 0.0% | 0.894 | 2 | `optimal` |

## Detected Cross-Department Conflicts

| Conflict ID | Scene | Axis | Severity | Dept A | Dept B | Mismatch | Reconciliation Patch |
|---|---:|---|---|---|---|---|---|
| `SC01_KELVIN` | SC01 | `ColorTemp_Kelvin` | `warning` | LightingRig | LocationScout | Key lighting CCT 5600K diverges from LocationScout 3582K by 2018K (>1400K). | Harmonize key and ambient color balance around 4600K with calibrated CTO/CTB filtration. |
| `SC01_LUMA_CONTRAST` | SC01 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=41.1 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
| `SC02_KELVIN` | SC02 | `ColorTemp_Kelvin` | `warning` | LightingRig | LocationScout | Key lighting CCT 5600K diverges from LocationScout 3582K by 2018K (>1400K). | Harmonize key and ambient color balance around 4600K with calibrated CTO/CTB filtration. |
| `SC02_LUMA_CONTRAST` | SC02 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=41.3 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
