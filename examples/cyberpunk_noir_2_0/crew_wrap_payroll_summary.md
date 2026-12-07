# Crew Payroll, Overtime & Walkie/IFB Comms Summary — `CRW-AUTO-E4CEA7D1`

- **Project**: Cyberpunk Neon-Lit High-Speed Electric M
- **Domain Archetype**: `automotive_robotics`
- **Headcount**: `12` BTL crew
- **Total Crew Payroll vs AICP Section B Cap**: `$64,018.50` / `$81,139.50`
- **Overtime Share**: `18.4%`
- **Union Signatory Parity**: `True` | **Turnaround >= 10h**: `True` | **Emergency Channel Aligned**: `True`
- **Telemetry Token**: `[CREW_COMMS: id=CRW-AUTO-E4CEA7D1 | headcount=12 | payroll=$64,018.50/$81,139.50 | ot=18.4% | ch=8 | union_parity=True | emg_ch=9 | turnaround=ok]`

## Crew Deal Memos & Overtime Breakdown
| Crew ID | Role | Dept | Local | Base 10h | Hours | OT Tier | OT ($) | Meal ($) | Turnaround | Day Total |
|---|---|---|---|---|---|---|---|---|---|---|
| `CRW-01` | 1st Assistant Director (1st AD) | Production | `dga_commercial` | $1,650.00 | 11.5h | `time_half_10h` | $371.25 | $0.00 | 12.5h (`True`) | $2,021.25 |
| `CRW-02` | Director of Photography | Camera | `iatse_local_600` | $3,800.00 | 11.5h | `time_half_10h` | $855.00 | $0.00 | 12.5h (`True`) | $4,655.00 |
| `CRW-03` | 1st Assistant Camera (Focus Puller) | Camera | `iatse_local_600` | $1,150.00 | 11.5h | `time_half_10h` | $258.75 | $0.00 | 12.5h (`True`) | $1,408.75 |
| `CRW-04` | 2nd Assistant Camera / Loader | Camera | `iatse_local_600` | $780.00 | 11.5h | `time_half_10h` | $175.50 | $0.00 | 12.5h (`True`) | $955.50 |
| `CRW-05` | Digital Imaging Technician (DIT) | Camera | `iatse_local_600` | $1,250.00 | 11.5h | `time_half_10h` | $281.25 | $0.00 | 12.5h (`True`) | $1,531.25 |
| `CRW-06` | Chief Lighting Technician (Gaffer) | Electric | `iatse_local_728` | $1,150.00 | 11.5h | `time_half_10h` | $258.75 | $0.00 | 12.5h (`True`) | $1,408.75 |
| `CRW-07` | Best Boy Electric & Lamp Op | Electric | `iatse_local_728` | $920.00 | 11.5h | `time_half_10h` | $207.00 | $0.00 | 12.5h (`True`) | $1,127.00 |
| `CRW-08` | Key Grip | Grip | `iatse_local_80` | $1,120.00 | 11.5h | `time_half_10h` | $252.00 | $0.00 | 12.5h (`True`) | $1,372.00 |
| `CRW-09` | Precision Rigging Grip / Russian Arm Tech | Grip | `iatse_local_80` | $1,450.00 | 11.5h | `time_half_10h` | $326.25 | $0.00 | 12.5h (`True`) | $1,776.25 |
| `CRW-10` | Production Sound Mixer | Sound | `iatse_local_695` | $1,200.00 | 11.5h | `time_half_10h` | $270.00 | $0.00 | 12.5h (`True`) | $1,470.00 |
| `CRW-11` | Heavy Lift Cinema Drone RPIC | Aerial | `iatse_local_600` | $2,100.00 | 11.5h | `time_half_10h` | $472.50 | $0.00 | 12.5h (`True`) | $2,572.50 |
| `CRW-12` | Set Medic / Safety Officer | Safety | `iatse_local_80` | $850.00 | 11.5h | `time_half_10h` | $191.25 | $0.00 | 12.5h (`True`) | $1,041.25 |

## Walkie & IFB Channel Assignment Plan
| Channel | Label | Scope | CTCSS Code | Primary Users | Emergency Override |
|---|---|---|---|---|---|
| CH-01 | Production Main / AD Coordination (Automotive Robotics) | `ad_coordination` | `CTCSS 103.5 Hz` | 1st AD, Line Producer, 2nd AD, Script Supervisor | `False` |
| CH-02 | Camera Dept & Video Village (Automotive Robotics) | `camera_dit` | `CTCSS 110.9 Hz` | DP, 1st AC, 2nd AC, DIT | `False` |
| CH-03 | Grip, Rigging & Dolly / Crane (Automotive Robotics) | `grip_rigging` | `CTCSS 118.8 Hz` | Key Grip, Rigging Grips, Dolly/Crane Op | `False` |
| CH-04 | Electric, Lighting & DMX512 (Automotive Robotics) | `electric_dimmer` | `CTCSS 127.3 Hz` | Gaffer, Best Boy Electric, DMX Board Op | `False` |
| CH-05 | Art, Props, Wardrobe & HMU (Automotive Robotics) | `art_hmu` | `CTCSS 136.5 Hz` | Stylist, Key HMU, Prop Master | `False` |
| CH-06 | Transpo, Aerial Drone & Basecamp (Automotive Robotics) | `open_production` | `CTCSS 146.2 Hz` | Transpo Captain, Drone RPIC, Basecamp PA | `False` |
| CH-07 | Sound Mixer & Comtek IFB Feed (Automotive Robotics) | `open_production` | `CTCSS 156.7 Hz` | Sound Mixer, Boom Op, Client IFB Feed | `False` |
| CH-09 | CH-09 SAFETY — Medic / Fire / E-Stop Priority | `safety_emergency` | `CSQ OPEN (Priority Override)` | 1st AD, Set Medic / EMT-P, Unit Safety Officer, E-Stop Marshals | `True` |
