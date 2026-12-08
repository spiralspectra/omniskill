# Production Cash-Flow, PO Encumbrance & Tax-Incentive Rebate Report — IKEA: The Living Room Unfolds

- **Telemetry Token**: `[FINANCE_LEDGER: aicp=$203,145.74 | po=$123,671.01 | trough=$52,104.47 | rebate_net=$14,892.67 (ca_on_opstc) | liquidity_ok=True]`
- **AICP Grand Total**: `$203,145.74`
- **Total PO Encumbered**: `$123,671.01`
- **Unencumbered Contingency / Reserve**: `$79,474.73`
- **Projected Gross Margin**: `39.12%`
- **Minimum Cash Trough**: `$52,104.47` (`liquidity_positive=True`)

## Tax-Incentive Jurisdiction & Net Rebate Estimate
- **Jurisdiction**: `ca_on_opstc` — Ontario Production Services Tax Credit (OPSTC 21.5%)
- **Qualified Production Spend**: `$76,244.99`
- **Headline Rebate Rate**: `21.50%`
- **Estimated Gross Rebate**: `$16,392.67`
- **CPA Audit / Filing Fee**: `$1,500.00`
- **Net Effective Rebate**: `$14,892.67`

## Commercial 50/25/25 Milestone Cash-Flow Schedule
| Tranche | Share % | Invoice USD | Due Offset | Cumulative Inflow | Projected Outflow | Net Cash Balance |
|---|---|---|---|---|---|---|
| `award_pre_prod_50` | 50% | $101,572.87 | +0d | $101,572.87 | $49,468.40 | $52,104.47 |
| `rough_cut_25` | 25% | $50,786.43 | +18d | $152,359.30 | $89,043.13 | $63,316.17 |
| `final_master_25` | 25% | $50,786.44 | +35d | $203,145.74 | $123,671.01 | $79,474.73 |

## PO Encumbrance Ledger
| PO # | Vendor Department | AICP Sec | Committed USD | Payment Terms | Status | Rebate Eligible |
|---|---|---|---|---|---|---|
| `PO-101-CRW` | Crew Payroll & Union Signatory | `B` | $35,535.00 | Weekly Payroll / Net 7 | `partial_drawn` | `True` |
| `PO-102-EQP` | Camera, Grip & Electric Rental | `E` | $23,120.00 | Prep Checkout 50% / Net 15 | `open_committed` | `True` |
| `PO-103-LOC` | Location Stage, Permits & Basecamp | `D` | $9,880.00 | Due on Hold / Net 15 | `liquidated_paid` | `True` |
| `PO-104-CST` | Casting, Talent & HMU Department | `H` | $3,719.99 | Session Wrap / Net 15 | `open_committed` | `True` |
| `PO-105-VFX` | VFX Turnover & Finishing Vendor | `K` | $3,990.00 | 50% Turnover / 50% Final EXR | `open_committed` | `True` |
| `PO-106-PST` | Editorial, Sound & Gemini Omni Compute | `J` | $7,426.50 | Net 30 Final Master | `open_committed` | `False` |
| `PO-107-INS` | Production Insurance COI & Direct Misc | `G/M` | $39,999.52 | Bind Prior to Shoot | `liquidated_paid` | `False` |

## Per-Scene Financial & Incentive Allocation
| Scene | Direct Cost | PO Encumbrance | Qualified Spend | Milestone Tranche |
|---|---|---|---|---|
| SC01 | $45,372.65 | $27,621.95 | $17,029.34 | `award_pre_prod_50` |
| SC02 | $54,653.42 | $33,271.90 | $20,512.61 | `award_pre_prod_50` |
| SC03 | $48,466.24 | $29,505.27 | $18,190.43 | `rough_cut_25` |
| SC04 | $54,653.43 | $33,271.89 | $20,512.61 | `final_master_25` |
