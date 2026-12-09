# Prompt A/B Benchmark & Cross-Department Coherence Report — Artisanal Japanese Culinary Ceremonial M

- **Benchmark Version**: `2.31.0`
- **Variants Evaluated**: `6`
- **Mean Baseline Score**: `93.30`
- **Mean Winner Score**: `97.19` (`+3.90` pts lift)
- **Mean Attention Efficiency**: `97.2 / 100.0`
- **Cross-Department Conflicts**: `4` (Critical: `2`)

## Per-Scene Benchmark Summary

| Scene | Winner Variant | Strategy | Baseline | Winner | Lift | Attn Eff | Overhead | CRAFT Entropy | Conflicts | Risk |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| SC01 (Artisanal Japanese Culinary Ceremonial M - Initiation) | `SC01_V_C` | `conflict_reconciled` | 93.48 | 97.43 | +3.95 | 97.9 | 0.0% | 0.954 | 2 | `optimal` |
| SC02 (Artisanal Japanese Culinary Ceremonial M - Climax) | `SC02_V_C` | `conflict_reconciled` | 93.11 | 96.96 | +3.85 | 96.5 | 0.0% | 0.921 | 2 | `optimal` |

## Detected Cross-Department Conflicts

| Conflict ID | Scene | Axis | Severity | Dept A | Dept B | Mismatch | Reconciliation Patch |
|---|---:|---|---|---|---|---|---|
| `SC01_MOTION_SHUTTER` | SC01 | `Motion_vs_Shutter` | `critical` | KineticMotion | ShutterAndMatchmove | High-kinetic motion paired with shutter=180deg and rolling-shutter skew=9.17px. | Lock crisp 180-degree optical shutter at 1.0x real-time speed with rigid motion-control damping. |
| `SC01_LUMA_CONTRAST` | SC01 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=46.2 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
| `SC02_MOTION_SHUTTER` | SC02 | `Motion_vs_Shutter` | `critical` | KineticMotion | ShutterAndMatchmove | High-kinetic motion paired with shutter=180deg and rolling-shutter skew=9.17px. | Lock crisp 180-degree optical shutter at 1.0x real-time speed with rigid motion-control damping. |
| `SC02_LUMA_CONTRAST` | SC02 | `Luma_vs_Contrast` | `warning` | ColorScopes | ColorLookGrade | Luma excursion (min=1.0 IRE, peak=46.8 IRE, clip=0.0%, crush=0.0%). | Preserve highlight roll-off below 95 IRE and shadow detail above 4 IRE across midtone skin/material values. |
