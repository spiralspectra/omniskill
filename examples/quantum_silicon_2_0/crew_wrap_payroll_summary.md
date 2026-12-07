# Crew Payroll, Overtime & Walkie/IFB Comms Summary — `CRW-TECH-6C472ABD`

- **Project**: Advanced Quantum Computing Silicon Proce
- **Domain Archetype**: `tech_hardware`
- **Headcount**: `8` BTL crew
- **Total Crew Payroll vs AICP Section B Cap**: `$39,882.50` / `$55,575.00`
- **Overtime Share**: `7.0%`
- **Union Signatory Parity**: `True` | **Turnaround >= 10h**: `True` | **Emergency Channel Aligned**: `True`
- **Telemetry Token**: `[CREW_COMMS: id=CRW-TECH-6C472ABD | headcount=8 | payroll=$39,882.50/$55,575.00 | ot=7.0% | ch=8 | union_parity=True | emg_ch=9 | turnaround=ok]`

## Crew Deal Memos & Overtime Breakdown
| Crew ID | Role | Dept | Local | Base 10h | Hours | OT Tier | OT ($) | Meal ($) | Turnaround | Day Total |
|---|---|---|---|---|---|---|---|---|---|---|
| `CRW-01` | 1st Assistant Director (Cleanroom) | Production | `dga_commercial` | $1,650.00 | 10.5h | `time_half_10h` | $123.75 | $0.00 | 13.5h (`True`) | $1,773.75 |
| `CRW-02` | Director of Photography (Macro Tech) | Camera | `iatse_local_600` | $4,400.00 | 10.5h | `time_half_10h` | $330.00 | $0.00 | 13.5h (`True`) | $4,730.00 |
| `CRW-03` | Bolt Jr+ Cinebot MoCo Operator | Camera/MoCo | `iatse_local_600` | $3,800.00 | 10.5h | `time_half_10h` | $285.00 | $0.00 | 13.5h (`True`) | $4,085.00 |
| `CRW-04` | 1st AC (Microscopic DoF) | Camera | `iatse_local_600` | $1,650.00 | 10.5h | `time_half_10h` | $123.75 | $0.00 | 13.5h (`True`) | $1,773.75 |
| `CRW-05` | Gaffer (Anti-Reflective LED) | Electric | `iatse_local_728` | $1,950.00 | 10.5h | `time_half_10h` | $146.25 | $0.00 | 13.5h (`True`) | $2,096.25 |
| `CRW-06` | Key Grip (Cleanroom Track) | Grip | `iatse_local_80` | $1,850.00 | 10.5h | `time_half_10h` | $138.75 | $0.00 | 13.5h (`True`) | $1,988.75 |
| `CRW-07` | DIT / Semiconductor Telemetry | Camera | `iatse_local_600` | $1,750.00 | 10.5h | `time_half_10h` | $131.25 | $0.00 | 13.5h (`True`) | $1,881.25 |
| `CRW-08` | Production Sound Mixer (Micro ASMR) | Sound | `iatse_local_695` | $1,500.00 | 10.5h | `time_half_10h` | $112.50 | $0.00 | 13.5h (`True`) | $1,612.50 |

## Walkie & IFB Channel Assignment Plan
| Channel | Label | Scope | CTCSS Code | Primary Users | Emergency Override |
|---|---|---|---|---|---|
| CH-01 | Production Main / AD Coordination (Tech Hardware) | `ad_coordination` | `CTCSS 103.5 Hz` | 1st AD, Line Producer, 2nd AD, Script Supervisor | `False` |
| CH-02 | Camera Dept & Video Village (Tech Hardware) | `camera_dit` | `CTCSS 110.9 Hz` | DP, 1st AC, 2nd AC, DIT | `False` |
| CH-03 | Grip, Rigging & Dolly / Crane (Tech Hardware) | `grip_rigging` | `CTCSS 118.8 Hz` | Key Grip, Rigging Grips, Dolly/Crane Op | `False` |
| CH-04 | Electric, Lighting & DMX512 (Tech Hardware) | `electric_dimmer` | `CTCSS 127.3 Hz` | Gaffer, Best Boy Electric, DMX Board Op | `False` |
| CH-05 | Art, Props, Wardrobe & HMU (Tech Hardware) | `art_hmu` | `CTCSS 136.5 Hz` | Stylist, Key HMU, Prop Master | `False` |
| CH-06 | Transpo, Aerial Drone & Basecamp (Tech Hardware) | `open_production` | `CTCSS 146.2 Hz` | Transpo Captain, Drone RPIC, Basecamp PA | `False` |
| CH-07 | Sound Mixer & Comtek IFB Feed (Tech Hardware) | `open_production` | `CTCSS 156.7 Hz` | Sound Mixer, Boom Op, Client IFB Feed | `False` |
| CH-09 | CH-09 SAFETY — Medic / Fire / E-Stop Priority | `safety_emergency` | `CSQ OPEN (Priority Override)` | 1st AD, Set Medic / EMT-P, Unit Safety Officer, E-Stop Marshals | `True` |
