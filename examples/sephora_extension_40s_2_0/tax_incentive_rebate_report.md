# Production Cash-Flow, PO Encumbrance & Tax-Incentive Rebate Report — SEPHORA: London Pulse (Continuous 40s Oner)

- **Telemetry Token**: `[FINANCE_LEDGER: aicp=$375,658.39 | po=$242,521.25 | trough=$90,820.70 | rebate_net=$39,123.41 (uk_avec_expenditure) | liquidity_ok=True]`
- **AICP Grand Total**: `$375,658.39`
- **Total PO Encumbered**: `$242,521.25`
- **Unencumbered Contingency / Reserve**: `$133,137.14`
- **Projected Gross Margin**: `35.44%`
- **Minimum Cash Trough**: `$90,820.70` (`liquidity_positive=True`)

## Tax-Incentive Jurisdiction & Net Rebate Estimate
- **Jurisdiction**: `uk_avec_expenditure` — UK Audio-Visual Expenditure Credit (AVEC 25.5%)
- **Qualified Production Spend**: `$159,307.50`
- **Headline Rebate Rate**: `25.50%`
- **Estimated Gross Rebate**: `$40,623.41`
- **CPA Audit / Filing Fee**: `$1,500.00`
- **Net Effective Rebate**: `$39,123.41`

## Commercial 50/25/25 Milestone Cash-Flow Schedule
| Tranche | Share % | Invoice USD | Due Offset | Cumulative Inflow | Projected Outflow | Net Cash Balance |
|---|---|---|---|---|---|---|
| `award_pre_prod_50` | 50% | $187,829.20 | +0d | $187,829.20 | $97,008.50 | $90,820.70 |
| `rough_cut_25` | 25% | $93,914.60 | +18d | $281,743.80 | $174,615.30 | $107,128.50 |
| `final_master_25` | 25% | $93,914.59 | +35d | $375,658.39 | $242,521.25 | $133,137.14 |

## PO Encumbrance Ledger
| PO # | Vendor Department | AICP Sec | Committed USD | Payment Terms | Status | Rebate Eligible |
|---|---|---|---|---|---|---|
| `PO-101-CRW` | Crew Payroll & Union Signatory | `B` | $73,867.50 | Weekly Payroll / Net 7 | `partial_drawn` | `True` |
| `PO-102-EQP` | Camera, Grip & Electric Rental | `E` | $36,550.00 | Prep Checkout 50% / Net 15 | `open_committed` | `True` |
| `PO-103-LOC` | Location Stage, Permits & Basecamp | `D` | $29,640.00 | Due on Hold / Net 15 | `liquidated_paid` | `True` |
| `PO-104-CST` | Casting, Talent & HMU Department | `H` | $13,250.00 | Session Wrap / Net 15 | `open_committed` | `True` |
| `PO-105-VFX` | VFX Turnover & Finishing Vendor | `K` | $6,000.00 | 50% Turnover / 50% Final EXR | `open_committed` | `True` |
| `PO-106-PST` | Editorial, Sound & Gemini Omni Compute | `J` | $11,135.59 | Net 30 Final Master | `open_committed` | `False` |
| `PO-107-INS` | Production Insurance COI & Direct Misc | `G/M` | $72,078.16 | Bind Prior to Shoot | `liquidated_paid` | `False` |

## Per-Scene Financial & Incentive Allocation
| Scene | Direct Cost | PO Encumbrance | Qualified Spend | Milestone Tranche |
|---|---|---|---|---|
| SC01 | $96,499.40 | $62,299.04 | $40,923.03 | `award_pre_prod_50` |
| SC02 | $91,329.79 | $58,961.59 | $38,730.72 | `award_pre_prod_50` |
| SC03 | $96,499.40 | $62,299.04 | $40,923.03 | `rough_cut_25` |
| SC04 | $91,329.80 | $58,961.58 | $38,730.72 | `final_master_25` |
