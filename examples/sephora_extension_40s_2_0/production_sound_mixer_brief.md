# Production Sound Mixer Operational Brief: SEPHORA: London Pulse (Continuous 40s Oner)

**Production Sound Token:** `SND-AEB93BC999`  
**Domain Archetype:** `luxury_fashion` | **Storytelling Mode:** `Mode B`  
**Clearance Status:** `CLEARED` | **Production Cleared:** `YES`  
**Open Sound Holds:** `0`

## 1. Acoustic & Sound-Roll Executive Summary

| Metric | Value | Compliance Ceiling/Floor | Status |
|---|---|---|---|
| Peak RT60 Reverberation | `0.498 s` | <= `0.65 s` | PASS |
| Minimum D/R Ratio | `+17.6 dB` | >= `3.0 dB` | PASS |
| Maximum Composite Noise | `25.5 dBA` | <= `34.0 dBA` (ADR <= 52.0 dBA) | PASS |
| Minimum Dialogue SNR | `40.9 dB` | >= `28.0 dB` | PASS |
| Residual Boom/Lav Delay | `0.000 ms` | <= `0.50 ms` | PASS |
| Total Estimated Storage | `1.126 GB` | Multi-Track BWF Roll | CLEARED |

## 2. Boom vs. Lav Comb-Filter & Phase Alignment Protocol
- **Speed of Sound Constant:** `343.2 m/s` at 20°C standard atmosphere.
- **Delay Compensation:** Hardware delay must be inserted on lav tracks matching boom propagation travel.
- **3:1 Acoustic Bleed Rule:** Talent spacing must exceed 3x mic-to-mouth distance to prevent inter-microphone phasing.
- **Boom Shadows & Camera Line:** Boom tip must maintain >= 0.15 m above active frame top, with key light >= 35.0° elevation.

## 3. Scene-by-Scene Production Sound Matrix

| Scene | Room / Location | RT60 | Noise Floor | Dialogue SNR | Boom Delay | Comb Notch | Status |
|---|---|---|---|---|---|---|---|
| S01 | Atelier Runway Soundstage | `0.50s` | `25.5dBA` | `40.9dB` | `0.00ms` | `272.4Hz` | `CLEARED` |
| S02 | Atelier Runway Soundstage | `0.50s` | `25.5dBA` | `40.9dB` | `0.00ms` | `272.4Hz` | `CLEARED` |
| S03 | Atelier Runway Soundstage | `0.50s` | `25.5dBA` | `40.9dB` | `0.00ms` | `272.4Hz` | `CLEARED` |
| S04 | Atelier Runway Soundstage | `0.50s` | `25.5dBA` | `40.9dB` | `0.00ms` | `272.4Hz` | `CLEARED` |

## 5. Sound Mixer Sign-Off Checklist
- [x] 60-Second Head/Tail Room Tone captured on all ISO tracks.
- [x] BWF Timecode synchronized to 24.00 fps Genlock master clock.
- [x] Wireless lavalier transmitters coordinate with RF spectrum coordinator (zero IMD3 collisions).
- [x] Boom shadow inspection verified with Key Grip and Gaffer.
