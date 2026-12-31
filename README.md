# GreasyCratez Digitz 0.2.0

![Digitz](docs/screenshots/digitz.png)

Standalone instrument • own skin • standard MIDI

A sample-and-synthesis synthesizer for Akai MPC standalones, in the manner of the digital synths of the late 1980s:
short attack samples, loops and single-cycle waves, stacked four deep, shaped by envelopes and filters and sent through
two effects. A **Machine** switch gives the same patch six characters of that time.

The engine, the 214 waves and samples, the 140 programs and the panel are our own. Every sample is a render of another
GreasyCratez instrument or was made from numbers (`Content/CREDITS.txt`). Nothing was copied from any maker's
instrument, sound card or presets, so the programs are in the spirit of that time, not copies of known patches.

## Status (honest)

- **Tried on an MPC Key 61** (MPC OS 3.11.0.12).
- New in 0.2.0: the machines **Partials** and **Raw Hybrid**, the page **LINK** (sync, pulse width, balance, chase), 31 waves and 40
  programs. Everything was added at the end of its list: a project made with 0.1.0 opens as it was, and its 100 programs render the
  same (differences under -90 dB).
- Tested on the PC (2026-12-23): 112 cyclic waves in tune within 1 cent, nothing folding back above -86 dB at G6; the
  samples in tune over their keys (sections, rotors and the tack piano waver by design) and no step at any loop;
  every control changes the sound; sync keeps the first source's pitch, with 36 to 47 dB between the sound and its aliasing (sync is the
  one dirty part, on purpose cheap); pulse width -76 dB or better; chase repeats land on time, take turns and stop; envelopes, layers, filters (24 and 12 dB an octave), all 15 effects; every
  program finite, under full scale, centred and silent in the end; the same sound at any block size; random settings at
  44.1, 48 and 96 kHz; damaged or missing sample file refused without a crash; the same tests under address and
  undefined-behaviour checks on Linux. SDK validator 0 errors / 0 warnings, host simulator 19 passed / 0 failed.
- The programs were written from how the engine works and levelled by measurement (-17 dB RMS for a chord). Expect to
  tune some by ear.
- **CPU** on the PC: one source and eight notes about 1 % of one core; four sources and eight notes 1.5 %; sixteen notes
  with everything on 2 to 3 %, 4 % on the Hybrid machine and 6 % with sync and pulse width on every source as well. The MPC is several times slower; no figure is claimed for it.
  If its meter climbs: lower **Voices** (PLAY) or silence a source.
- **Memory**: about 52 MB, shared by all instances. The download is about 44 MB.
- No MPE. Channel and key pressure work.

## Pages

| Key | Page | What is on it |
|---|---|---|
| 1 | **DIGITZ** | The window: each source's wave, level and what it is playing. Machine, Grain (fewer bits, lower rate), Ring 1 x 2 and 3 x 4; Bright, Filter Push, All Attack, All Release; Effects, Detune, Spread, Volume |
| 1 again | **MIX** | Wave, level, pan and delay of all four sources |
| 2 (press again for the next) | **SOURCE 1 to 4** | Wave, Level, Coarse, Fine; Delay, Pan, Velocity curve, Keys (zone); envelope Attack, Decay, Break, Slope, Sustain, Release; how much Vibrato and Auto Bend it takes |
| 3 | **FILTER** | Two filters: Cutoff, Resonance, Envelope, Keys; Route (Pairs, Series, Filter 1), Drive, Press, Wheel |
| 3 again | **FILTER ENV** | An envelope for each filter, with velocity and key time |
| 4 | **MOD** | Vibrato, LFO (free or in time) to filters, level and pan, Auto Bend |
| 4 again | **DRAW** | Sixteen harmonics of the wave called Drawn |
| 4 a third time | **LINK** | SYNC: Sync 1 > 2 and 3 > 4, Sweep (the filter's envelope bends the synced source). PULSE WIDTH for each pair, moved by the LFO and the filter's envelope. BALANCE between the pairs and inside them, from the LFO and the wheel. CHASE: notes repeat in time |
| 5 | **FX** | Two effects of 15 types, serial or parallel; low, mid, high, width |
| 6 | **PLAY** | Voices, Glide, Bender, Octave; Split Key, Switch Velocity, Velocity, Drift; what the wheel, pressure and velocity do |

Every page is laid out in vertical columns of four for the Q-Links.

## The six machines

- **8 Bit**: waves of 128 points read in eight bits without smoothing, and no filters. Bright and gritty.
- **Hybrid**: the same clean waves into a warm four-pole filter that can whistle.
- **16 Bit**: two clean two-pole filters with resonance.
- **Station**: two smooth two-pole filters without resonance. The starting point.
- **Partials**: the plain waves go through two resonant filters, the samples go past them untouched. Put a sampled moment on one
  source and a saw or square on the next, and shape only the second.
- **Raw Hybrid**: the rough eight-bit waves of 8 Bit under Hybrid's warm filter. It rings but never whistles by itself.

On 8 Bit and Station the read-outs say *None* for what that machine does not have.

## Playing it

- **Sync**: turn on Sync 1 > 2, raise source 2 a few semitones and turn up Sweep 2. Source 1 sets the pitch even at level 0. Both sources must be
  cyclic waves; samples do not sync and have no pulse width.
- **Width** makes a square a narrow pulse. On other waves it thins the sound; the LFO makes it move like two oscillators.
- **Chase** plays each note again, up to 8 times, softer by Chase Level. *Same* repeats everything, *Answer* lets pairs 1 + 2 and 3 + 4 take
  turns, *Follow* plays 1 + 2 first and 3 + 4 on every repeat. It rests while Voices is Mono or Legato, and repeats use up voices.

- **Layer an attack on a cycle**: Hammer, Thumb, Pluck, Quill, Chiff, Blip, Mallet, Lip, Tick, Clank, the Taps, the Bites, Pipe Spit, Steam and Scrape are only the
  first moment of a sound. Put one on source 2 over a held wave on source 1.
- **Splits**: set a source's Keys to Below or Above, then Split Key on PLAY. **Velocity layers**: set its Velocity to Soft
  Only and Loud Only, or Fade In and Fade Out, then Switch Vel.
- **Rhythm loops** (Loop Lantern, Rattle, Voices, Works, Chatter, Carousel, Piston) are one bar long. With Keys on **One Pitch** they play at the tempo of the
  song on any key; otherwise they follow the keys like a tape.
- **Kits** hold 24 drums, C1 to B2, and repeat up and down the keyboard.
- **All Attack** and **All Release** turn a piano into a pad and back without touching the sources.

## Install

1. On the MPC (MPC OS 3.10.1 or later): Preferences > Enhancements (Beta) > Enable Enhancements and External Plugin Support.
2. Copy the folder `GreasyCratez - VST - Digitz` into a `VST2 Plugins` folder on a drive of the MPC.
3. Restart the MPC. It is an instrument, so it does not run on the MPC Sample.

## Build

`python tools/build_all.py` in this folder, with the MPC Plugin SDK two folders up, builds and checks everything.
`python tools/make_rom.py` prints the sample file again (it needs the other GreasyCratez instruments built).

## Changes

- **0.2.0** (2026-12-25): first public release.

## Contact

Found a bug? Open an issue here with the plugin version, your MPC model and MPC OS version.
Anything else: [support@greasy.wtf](mailto:support@greasy.wtf). New releases and announcements:
[Discord](https://greasy.wtf/discord). Made something with it? We love being tagged:
[X @GreasyCratez](https://x.com/GreasyCratez) · [Instagram @greasy.wtf](https://instagram.com/greasy.wtf) ·
[Reddit u/GreasyCratez](https://www.reddit.com/user/GreasyCratez/),
or post it in #show-and-tell on [Discord](https://greasy.wtf/discord).
All GreasyCratez plugins: [greasy.wtf/cratez](https://greasy.wtf/cratez) and [mpcplug.com](https://mpcplug.com).
The plugins are free. [Leave a tip](https://ko-fi.com/greazy).

## Licence

MIT, Copyright (c) 2026 GreasyCratez. Fonts: Barlow Semi Condensed and Titillium Web (OFL).
