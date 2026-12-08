# Production Cash-Flow, PO Encumbrance & Tax-Incentive Rebate Report — Artisanal Japanese Culinary Ceremonial M

- **Telemetry Token**: `[FINANCE_LEDGER: aicp=$158,002.24 | po=$94,220.70 | trough=$41,312.84 | rebate_net=$10,015.50 (us_ny_commercial) | liquidity_ok=True]`
- **AICP Grand Total**: `$158,002.24`
- **Total PO Encumbered**: `$94,220.70`
- **Unencumbered Contingency / Reserve**: `$63,781.54`
- **Projected Gross Margin**: `40.37%`
- **Minimum Cash Trough**: `$41,312.84` (`liquidity_positive=True`)

## Tax-Incentive Jurisdiction & Net Rebate Estimate
- **Jurisdiction**: `us_ny_commercial` — New York Commercial Production Tax Credit (20.0%)
- **Qualified Production Spend**: `$57,577.49`
- **Headline Rebate Rate**: `20.00%`
- **Estimated Gross Rebate**: `$11,515.50`
- **CPA Audit / Filing Fee**: `$1,500.00`
- **Net Effective Rebate**: `$10,015.50`

## Commercial 50/25/25 Milestone Cash-Flow Schedule
| Tranche | Share % | Invoice USD | Due Offset | Cumulative Inflow | Projected Outflow | Net Cash Balance |
|---|---|---|---|---|---|---|
| `award_pre_prod_50` | 50% | $79,001.12 | +0d | $79,001.12 | $37,688.28 | $41,312.84 |
| `rough_cut_25` | 25% | $39,500.56 | +18d | $118,501.68 | $67,838.90 | $50,662.78 |
| `final_master_25` | 25% | $39,500.56 | +35d | $158,002.24 | $94,220.70 | $63,781.54 |

## PO Encumbrance Ledger
| PO # | Vendor Department | AICP Sec | Committed USD | Payment Terms | Status | Rebate Eligible |
|---|---|---|---|---|---|---|
| `PO-101-CRW` | Crew Payroll & Union Signatory | `B` | $29,522.50 | Weekly Payroll / Net 7 | `partial_drawn` | `True` |
| `PO-102-EQP` | Camera, Grip & Electric Rental | `E` | $12,600.00 | Prep Checkout 50% / Net 15 | `open_committed` | `True` |
| `PO-103-LOC` | Location Stage, Permits & Basecamp | `D` | $11,115.00 | Due on Hold / Net 15 | `liquidated_paid` | `True` |
| `PO-104-CST` | Casting, Talent & HMU Department | `H` | $2,819.99 | Session Wrap / Net 15 | `open_committed` | `True` |
| `PO-105-VFX` | VFX Turnover & Finishing Vendor | `K` | $1,520.00 | 50% Turnover / 50% Final EXR | `open_committed` | `True` |
| `PO-106-PST` | Editorial, Sound & Gemini Omni Compute | `J` | $5,565.25 | Net 30 Final Master | `open_committed` | `False` |
| `PO-107-INS` | Production Insurance COI & Direct Misc | `G/M` | $31,077.96 | Bind Prior to Shoot | `liquidated_paid` | `False` |

## Per-Scene Financial & Incentive Allocation
| Scene | Direct Cost | PO Encumbrance | Qualified Spend | Milestone Tranche |
|---|---|---|---|---|
| SC01 | $72,098.11 | $42,993.91 | $26,273.22 | `award_pre_prod_50` |
| SC02 | $85,904.13 | $51,226.79 | $31,304.27 | `award_pre_prod_50` |
