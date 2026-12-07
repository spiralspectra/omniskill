# Crew Payroll, Overtime & Walkie/IFB Comms Summary — `CRW-KINE-FDF1171C`

- **Project**: The Kinetic Fabric: Grounded Innovation
- **Domain Archetype**: `kinetic_action`
- **Headcount**: `10` BTL crew
- **Total Crew Payroll vs AICP Section B Cap**: `$62,400.00` / `$74,347.00`
- **Overtime Share**: `23.1%`
- **Union Signatory Parity**: `True` | **Turnaround >= 10h**: `True` | **Emergency Channel Aligned**: `True`
- **Telemetry Token**: `[CREW_COMMS: id=CRW-KINE-FDF1171C | headcount=10 | payroll=$62,400.00/$74,347.00 | ot=23.1% | ch=8 | union_parity=True | emg_ch=9 | turnaround=ok]`

## Crew Deal Memos & Overtime Breakdown
| Crew ID | Role | Dept | Local | Base 10h | Hours | OT Tier | OT ($) | Meal ($) | Turnaround | Day Total |
|---|---|---|---|---|---|---|---|---|---|---|
| `CRW-01` | 1st Assistant Director | Production | `dga_commercial` | $1,850.00 | 12.0h | `time_half_10h` | $555.00 | $0.00 | 12.0h (`True`) | $2,405.00 |
| `CRW-02` | Director of Photography | Camera | `iatse_local_600` | $4,800.00 | 12.0h | `time_half_10h` | $1,440.00 | $0.00 | 12.0h (`True`) | $6,240.00 |
| `CRW-03` | FPV Cinelifter Drone Pilot (Dual Unit) | Aerial | `iatse_local_600` | $3,900.00 | 12.0h | `time_half_10h` | $1,170.00 | $0.00 | 12.0h (`True`) | $5,070.00 |
| `CRW-04` | Stunt Rigging & Wire Safety Lead | Stunt/Grip | `iatse_local_80` | $3,400.00 | 12.0h | `time_half_10h` | $1,020.00 | $0.00 | 12.0h (`True`) | $4,420.00 |
| `CRW-05` | 1st AC / High-Speed Optical Tech | Camera | `iatse_local_600` | $1,800.00 | 12.0h | `time_half_10h` | $540.00 | $0.00 | 12.0h (`True`) | $2,340.00 |
| `CRW-06` | Gaffer (High-Speed Sun Guns) | Electric | `iatse_local_728` | $2,100.00 | 12.0h | `time_half_10h` | $630.00 | $0.00 | 12.0h (`True`) | $2,730.00 |
| `CRW-07` | Best Boy Electric | Electric | `iatse_local_728` | $1,150.00 | 12.0h | `time_half_10h` | $345.00 | $0.00 | 12.0h (`True`) | $1,495.00 |
| `CRW-08` | Key Grip / CableCam Rigger | Grip | `iatse_local_80` | $2,100.00 | 12.0h | `time_half_10h` | $630.00 | $0.00 | 12.0h (`True`) | $2,730.00 |
| `CRW-09` | Production Sound Mixer | Sound | `iatse_local_695` | $1,450.00 | 12.0h | `time_half_10h` | $435.00 | $0.00 | 12.0h (`True`) | $1,885.00 |
| `CRW-10` | DIT / Dual-RAID Offload Tech | Camera | `iatse_local_600` | $1,450.00 | 12.0h | `time_half_10h` | $435.00 | $0.00 | 12.0h (`True`) | $1,885.00 |

## Walkie & IFB Channel Assignment Plan
| Channel | Label | Scope | CTCSS Code | Primary Users | Emergency Override |
|---|---|---|---|---|---|
| CH-01 | Production Main / AD Coordination (Kinetic Action) | `ad_coordination` | `CTCSS 103.5 Hz` | 1st AD, Line Producer, 2nd AD, Script Supervisor | `False` |
| CH-02 | Camera Dept & Video Village (Kinetic Action) | `camera_dit` | `CTCSS 110.9 Hz` | DP, 1st AC, 2nd AC, DIT | `False` |
| CH-03 | Grip, Rigging & Dolly / Crane (Kinetic Action) | `grip_rigging` | `CTCSS 118.8 Hz` | Key Grip, Rigging Grips, Dolly/Crane Op | `False` |
| CH-04 | Electric, Lighting & DMX512 (Kinetic Action) | `electric_dimmer` | `CTCSS 127.3 Hz` | Gaffer, Best Boy Electric, DMX Board Op | `False` |
| CH-05 | Art, Props, Wardrobe & HMU (Kinetic Action) | `art_hmu` | `CTCSS 136.5 Hz` | Stylist, Key HMU, Prop Master | `False` |
| CH-06 | Transpo, Aerial Drone & Basecamp (Kinetic Action) | `open_production` | `CTCSS 146.2 Hz` | Transpo Captain, Drone RPIC, Basecamp PA | `False` |
| CH-07 | Sound Mixer & Comtek IFB Feed (Kinetic Action) | `open_production` | `CTCSS 156.7 Hz` | Sound Mixer, Boom Op, Client IFB Feed | `False` |
| CH-09 | CH-09 SAFETY — Medic / Fire / E-Stop Priority | `safety_emergency` | `CSQ OPEN (Priority Override)` | 1st AD, Set Medic / EMT-P, Unit Safety Officer, E-Stop Marshals | `True` |
