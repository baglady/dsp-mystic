# Acoustic Feedback: The Math, for Sound Art

A practical reference on the physics and mathematics behind microphone /
speaker feedback (the "Larsen effect"), aimed at controlled use in sound
art rather than suppression.

## The core principle: loop gain and the Barkhausen criterion

Feedback is a positive feedback loop: mic picks up sound -> amplifier
boosts it -> speaker emits it -> mic picks up the speaker -> repeat. Whether
that loop *runs away* into sustained oscillation (the howl) is governed by
the **Barkhausen stability criterion**, the same math used to design
electronic oscillators.

Let the loop be described by two factors at a given frequency:

- **A** = the gain of the amplifier (how much it boosts the signal)
- **β** = the feedback path's transfer function (everything that happens to
  the sound traveling from speaker, through the air/room, back into the
  mic — including air loss, distance, directionality, room resonance)

The product **A·β is the loop gain**. The criterion says sustained
oscillation occurs at any frequency where BOTH:

1. **|A·β| = 1** — the loop gain magnitude equals unity (0 dB). The signal
   returns exactly as strong as it left.
2. **phase shift around the loop = 0° (or an integer multiple of 360°)** —
   the returning signal is in phase, so it reinforces rather than cancels.

Interpretation for the three regimes:

- **|A·β| < 1** — any sound dies away (stable; no feedback).
- **|A·β| = 1** with in-phase return — steady, sustained tone (the
  classic howl sitting at constant volume).
- **|A·β| > 1** with in-phase return — the tone *grows* exponentially until
  something saturates (amp clips, speaker maxes out), at which point
  nonlinear limiting drags the *average* loop gain back down to exactly 1
  and it stabilizes at full blast.

The frequency you hear is wherever the loop gain is highest AND the phase
condition is met — usually a resonant peak of the room, mic, or speaker.
This is why feedback picks a specific pitch rather than howling broadband.

## Why distance matters: the inverse-square law

The biggest, most controllable term inside β is the **acoustic loss from
speaker to mic**, which is dominated by distance via the inverse-square
law. Sound intensity from a point source falls off as 1/r²:

```
I ∝ 1 / r²
```

In decibels (what matters for the gain budget), every **doubling of
distance drops the level by ~6 dB**:

```
ΔL = 20 · log10(r1 / r2)   dB
```

So moving the mic from 1 m to 2 m from the speaker reduces the feedback
path level by about 6 dB; 1 m to 4 m drops it ~12 dB; 1 m to 8 m, ~18 dB.
This is the single most powerful lever you have. Conversely, halving the
distance *adds* 6 dB of loop gain — pushing you toward the |A·β| = 1
threshold.

(Note: the clean 1/r² / 6-dB-per-doubling rule holds in a free field —
anechoic or outdoors. In a real room, reflections and reverberation make
the falloff gentler past the "critical distance" where reverberant energy
equals direct energy. So indoors, distance helps less at large separations
than the ideal formula predicts.)

## The gain budget — "gain before feedback"

Sound engineers talk about **gain before feedback (GBF)**: the maximum
amplifier gain you can apply before |A·β| reaches 1 at the worst-case
frequency. Anything that lowers β (the feedback path) raises your GBF — the
headroom you have before it howls. For sound art, you often want to do the
*opposite* of an engineer: deliberately approach or cross the threshold in
a controllable way.

Levers on the loop gain, roughly in order of practical power:

- **Distance** (inverse-square, ~6 dB / doubling) — biggest single lever.
- **Amplifier gain A** — the direct multiplier; small changes near the
  threshold have dramatic effect (pulling back even ~0.1–0.2 dB can stop a
  growing feedback; ~3 dB below threshold gives a fast decay).
- **Directionality** — a cardioid/hypercardioid mic aimed so the speaker
  sits in its *null* (rear) drastically lowers β. Speakers are also more
  directional at high frequencies. Aiming geometry can be worth many dB.
- **Room resonance / modes** — feedback preferentially ignites at room
  modal frequencies (standing waves). Placing the mic at a pressure
  antinode of a mode raises loop gain at that frequency; at a node, lowers
  it. Moving the mic a fraction of a wavelength can change the feedback
  pitch entirely.
- **Frequency response shaping (EQ)** — notching the resonant peak lowers
  A only at that frequency, raising GBF without dropping overall level.

## Using it as an instrument (sound-art framing)

If the goal is to *play* feedback rather than avoid it:

- **Pitch control via geometry/distance**: because the sustained frequency
  is set by where loop-gain-vs-phase peaks, physically moving the mic (or
  speaker), or changing the room path length, retunes the howl. Phase
  wraps every 360°, so as you change the path length by one wavelength of
  a candidate frequency, that frequency cycles in and out of the phase
  condition — different distances favor different feedback pitches.
- **Threshold riding**: keep |A·β| just under 1 for a sound that "almost"
  feeds back (unstable, breathing tones), or just over for a swelling
  attack that blooms into sustain. The region right around unity is the
  expressive sweet spot.
- **Multiple loops**: several mic/speaker pairs (or one mic + several
  speakers) create competing loops at different frequencies; their
  interaction produces evolving, quasi-chaotic textures (cf. Robert
  Ashley, Alvin Lucier's *I Am Sitting in a Room*, Steve Reich's
  *Pendulum Music* — the latter literally swings mics over speakers so the
  distance r, and thus the loop gain, varies cyclically).
- **Insert processing in the loop**: anything between mic and speaker
  (delay, filter, pitch shift, a norns script like barcode) becomes part
  of β. A delay line adds frequency-dependent phase, which selects/retunes
  which frequencies satisfy the phase condition; a filter shapes which
  frequencies can reach unity gain. This is exactly where a digital looper
  in the path becomes a feedback *instrument*.

## Quick formulas reference

```
Loop gain:                 G = A · β
Oscillation threshold:     |A·β| = 1   (0 dB), phase = n·360°
Inverse-square intensity:  I ∝ 1/r²
Level change vs distance:  ΔL = 20·log10(r1/r2) dB   (≈ −6 dB per doubling)
Power ratio to dB:         dB = 10·log10(P2/P1)
Voltage/pressure to dB:    dB = 20·log10(V2/V1)
Wavelength:                λ = c / f   (c ≈ 343 m/s in air at 20°C)
```

The wavelength formula matters for the phase condition: the loop's phase
shift from the air path is `360° · (path_length / λ)`, so path length
relative to wavelength is what determines which frequencies return in
phase.

## How this connects to the barcode setup

If you route a mic into norns' input, record/loop it in barcode, and send
barcode's output to a speaker near the mic, the whole barcode script
(buffer, six voices, rates, filters, LFOs) sits *inside* β — it's the
feedback path's transfer function. That means:

- The **filter cutoff/resonance** controls shape which frequencies can
  reach unity loop gain — i.e. they tune/select the feedback pitch.
- **Voice rates** pitch-shift the looped content, moving energy to
  different frequencies on each pass around the loop.
- **Levels** (pre/rec/output and per-voice) are your direct A multiplier —
  the throttle on |A·β|.
- **LFO modulation** on any of these makes the loop gain time-varying,
  which is precisely the "method 3" amplitude-control trick oscillator
  designers use — except here you're using it to make the feedback breathe
  and evolve rather than to stabilize it.

So the web/TouchOSC control surface effectively becomes a remote for
riding the feedback loop's gain and phase in real time, with distance/mic
placement as the physical complement to the digital controls.
