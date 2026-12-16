# Production Sound Mixer Operational Brief: Advanced Quantum Computing Silicon Proce

**Production Sound Token:** `SND-B62CBC0A7C`  
**Domain Archetype:** `tech_hardware` | **Storytelling Mode:** `Mode A`  
**Clearance Status:** `CLEARED` | **Production Cleared:** `YES`  
**Open Sound Holds:** `0`

## 1. Acoustic & Sound-Roll Executive Summary

| Metric | Value | Compliance Ceiling/Floor | Status |
|---|---|---|---|
| Peak RT60 Reverberation | `0.365 s` | <= `0.85 s` | PASS |
| Minimum D/R Ratio | `+17.4 dB` | >= `0.0 dB` | PASS |
| Maximum Composite Noise | `26.0 dBA` | <= `38.0 dBA` (ADR <= 52.0 dBA) | PASS |
| Minimum Dialogue SNR | `42.7 dB` | >= `24.0 dB` | PASS |
| Residual Boom/Lav Delay | `0.000 ms` | <= `1.50 ms` | PASS |
| Total Estimated Storage | `0.300 GB` | Multi-Track BWF Roll | CLEARED |

## 2. Boom vs. Lav Comb-Filter & Phase Alignment Protocol
- **Speed of Sound Constant:** `343.2 m/s` at 20°C standard atmosphere.
- **Delay Compensation:** Hardware delay must be inserted on lav tracks matching boom propagation travel.
- **3:1 Acoustic Bleed Rule:** Talent spacing must exceed 3x mic-to-mouth distance to prevent inter-microphone phasing.
- **Boom Shadows & Camera Line:** Boom tip must maintain >= 0.15 m above active frame top, with key light >= 35.0° elevation.

## 3. Scene-by-Scene Production Sound Matrix

| Scene | Room / Location | RT60 | Noise Floor | Dialogue SNR | Boom Delay | Comb Notch | Status |
|---|---|---|---|---|---|---|---|
| S01 | Cleanroom Soundstage Studio | `0.36s` | `26.0dBA` | `42.7dB` | `0.00ms` | `381.3Hz` | `CLEARED` |
| S02 | Cleanroom Soundstage Studio | `0.36s` | `26.0dBA` | `42.7dB` | `0.00ms` | `381.3Hz` | `CLEARED` |

## 5. Sound Mixer Sign-Off Checklist
- [x] 60-Second Head/Tail Room Tone captured on all ISO tracks.
- [x] BWF Timecode synchronized to 24.00 fps Genlock master clock.
- [x] Wireless lavalier transmitters coordinate with RF spectrum coordinator (zero IMD3 collisions).
- [x] Boom shadow inspection verified with Key Grip and Gaffer.
