# Crew Payroll, Overtime & Walkie/IFB Comms Summary — `CRW-ARCH-EFFC693A`

- **Project**: Solarpunk Architectural Sanctuary Featur
- **Domain Archetype**: `architectural_sanctuary`
- **Headcount**: `8` BTL crew
- **Total Crew Payroll vs AICP Section B Cap**: `$35,535.00` / `$46,930.00`
- **Overtime Share**: `13.0%`
- **Union Signatory Parity**: `True` | **Turnaround >= 10h**: `True` | **Emergency Channel Aligned**: `True`
- **Telemetry Token**: `[CREW_COMMS: id=CRW-ARCH-EFFC693A | headcount=8 | payroll=$35,535.00/$46,930.00 | ot=13.0% | ch=8 | union_parity=True | emg_ch=9 | turnaround=ok]`

## Crew Deal Memos & Overtime Breakdown
| Crew ID | Role | Dept | Local | Base 10h | Hours | OT Tier | OT ($) | Meal ($) | Turnaround | Day Total |
|---|---|---|---|---|---|---|---|---|---|---|
| `CRW-01` | 1st Assistant Director | Production | `iatse_local_80` | $1,450.00 | 11.0h | `time_half_10h` | $217.50 | $0.00 | 13.0h (`True`) | $1,667.50 |
| `CRW-02` | Director of Photography | Camera | `iatse_local_600` | $4,200.00 | 11.0h | `time_half_10h` | $630.00 | $0.00 | 13.0h (`True`) | $4,830.00 |
| `CRW-03` | 1st AC (Tilt-Shift Geometry) | Camera | `iatse_local_600` | $1,600.00 | 11.0h | `time_half_10h` | $240.00 | $0.00 | 13.0h (`True`) | $1,840.00 |
| `CRW-04` | Gaffer (Natural Light & BESS) | Electric | `iatse_local_728` | $1,550.00 | 11.0h | `time_half_10h` | $232.50 | $0.00 | 13.0h (`True`) | $1,782.50 |
| `CRW-05` | Key Grip & Hydraulic Dolly Op | Grip | `iatse_local_80` | $1,550.00 | 11.0h | `time_half_10h` | $232.50 | $0.00 | 13.0h (`True`) | $1,782.50 |
| `CRW-06` | Aerial Drone RPIC (Part 107) | Aerial | `iatse_local_600` | $2,200.00 | 11.0h | `time_half_10h` | $330.00 | $0.00 | 13.0h (`True`) | $2,530.00 |
| `CRW-07` | DIT / ACES Colorist | Camera | `iatse_local_600` | $1,600.00 | 11.0h | `time_half_10h` | $240.00 | $0.00 | 13.0h (`True`) | $1,840.00 |
| `CRW-08` | Production Sound / RIR Recordist | Sound | `iatse_local_695` | $1,300.00 | 11.0h | `time_half_10h` | $195.00 | $0.00 | 13.0h (`True`) | $1,495.00 |

## Walkie & IFB Channel Assignment Plan
| Channel | Label | Scope | CTCSS Code | Primary Users | Emergency Override |
|---|---|---|---|---|---|
| CH-01 | Production Main / AD Coordination (Architectural Sanctuary) | `ad_coordination` | `CTCSS 103.5 Hz` | 1st AD, Line Producer, 2nd AD, Script Supervisor | `False` |
| CH-02 | Camera Dept & Video Village (Architectural Sanctuary) | `camera_dit` | `CTCSS 110.9 Hz` | DP, 1st AC, 2nd AC, DIT | `False` |
| CH-03 | Grip, Rigging & Dolly / Crane (Architectural Sanctuary) | `grip_rigging` | `CTCSS 118.8 Hz` | Key Grip, Rigging Grips, Dolly/Crane Op | `False` |
| CH-04 | Electric, Lighting & DMX512 (Architectural Sanctuary) | `electric_dimmer` | `CTCSS 127.3 Hz` | Gaffer, Best Boy Electric, DMX Board Op | `False` |
| CH-05 | Art, Props, Wardrobe & HMU (Architectural Sanctuary) | `art_hmu` | `CTCSS 136.5 Hz` | Stylist, Key HMU, Prop Master | `False` |
| CH-06 | Transpo, Aerial Drone & Basecamp (Architectural Sanctuary) | `open_production` | `CTCSS 146.2 Hz` | Transpo Captain, Drone RPIC, Basecamp PA | `False` |
| CH-07 | Sound Mixer & Comtek IFB Feed (Architectural Sanctuary) | `open_production` | `CTCSS 156.7 Hz` | Sound Mixer, Boom Op, Client IFB Feed | `False` |
| CH-09 | CH-09 SAFETY — Medic / Fire / E-Stop Priority | `safety_emergency` | `CSQ OPEN (Priority Override)` | 1st AD, Set Medic / EMT-P, Unit Safety Officer, E-Stop Marshals | `True` |
