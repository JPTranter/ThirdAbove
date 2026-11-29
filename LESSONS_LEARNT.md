# ThirdAbove 🎵 — Lessons Learnt & Technical Insights

A record of architectural decisions, audio DSP discoveries, and real-world mobile development lessons gained during the development of **ThirdAbove**.

---

## 1. Real-Time Audio DSP & Pitch Tracking

### Acoustic Self-Feedback Loop (Microphone vs. Speaker)
- **The Problem:** In a vocal training app, the device's own speaker generates reference pitches. If the microphone listens continuously, the phone's microphone picks up its own synthesized tone, resulting in a false-positive pitch detection and confusing the user.
- **The Solution:** Implemented tight state synchronization between `ReferenceAudioSynth` and `MicrophonePitchTracker`. By exposing `isPlayingState: StateFlow<Boolean>` and listening to Android's `AudioTrack.OnPlaybackPositionUpdateListener` marker, the microphone buffer processing loop is muted the exact millisecond audio playback begins and opens back up when the tone finishes.

### Monophonic Pitch Extraction (YIN vs. Autocorrelation)
- Simple FFT peak-picking frequently suffers from octave errors (e.g. jumping up an octave due to vocal harmonics).
- The **YIN algorithm** (difference function + cumulative mean normalized difference + parabolic interpolation) provided far superior vocal pitch stability between 80 Hz and 1200 Hz.
- An RMS energy gate threshold (250 RMS units) was critical to avoid pitch hunting on room ambient noise or singer inhalation breaths.

---

## 2. Psychoacoustics & Vocal Training Pedagogy

### Spatial Separation (Stereo Duet)
- Panning the **Lead Note to the Left Ear** and the **Harmony Target to the Right Ear** provides spatial acoustic separation.
- When two notes close in frequency (e.g., a 3rd or 4th) play into the exact same acoustic space, beginner singers struggle with "auditory masking" — their ear cannot separate the two waveforms. Stereo panning eliminates this masking and accelerates ear training.

### Vocal Register Comfort Zones
- A common flaw in interval training apps is using generic Middle C ($C4$) roots for all voices. For male tenors/baritones, harmonizing a 3rd or 5th above $C4$ pushes the voice into $E4 - G4 - A4$, causing strain.
- Providing **Voice Range Presets** (Bass, Baritone, Tenor, Alto, Soprano) anchored the root melody so that all harmonic intervals stay within the user's natural sweet spot (e.g., $E3 - A3$ roots for Tenors).

### The "Anti-Lead Pull" Detector
- The #1 instinctual mistake of beginner harmony singers is having their voice "magnetized" back into singing the root melody note.
- Adding a specific detection case (`userMidi == rootMidi && rootMidi != targetMidi`) allows the app to diagnose this specific cognitive slip immediately (*"Pulled to lead! Sing higher!"*) rather than just saying "wrong note".

### Song Material Beats Unrelated Notes
- **The Problem:** Holding an isolated note for two seconds trains pitch accuracy but not musical memory. Singers disengage when the "melody" is an arbitrary note sequence, because nothing in it is predictable, and nothing in it is worth finishing.
- **The Fix:** Song mode drives the same 2-second lock-in drill from a real tune. The interval stays exact (melody + N semitones), so the drill does not change — only the material does. The free-note sequence survives as **Warm-up**, which remains the better exercise when the goal is one interval in isolation.
- **Licensing is a design constraint, not an afterthought.** "Open source music" in practice means public domain: a tune composed or published before 1930 with the copyright long expired, or a traditional tune. Creative-Commons tracks are a poor fit for an MIT repository because attribution and share-alike terms have to travel with the APK. Every melody shipped here is public domain, and each one is a transcription of the tune itself — a pitch sequence is not copyrightable — rather than a copy of a modern typeset edition.
- **Verify the melody, never recall it.** Public ABC sources return different arrangements and harmonisations of the same tune, so agreeing sources is a necessary first filter: two independent sources matching note-for-note is the bar for even attempting a melody, and a single-source tune is flagged as such.
- **Sources agreeing is not enough — the READING needs auditing too.** Three of the six melodies shipped with a note error that the source-agreement check could not see, because the sources agreed with each other and the fault was in the transcription. All three were the same class of failure: a tie counted twice (*Ode to Joy*: the tied F# appeared at the end of one phrase and again as the first note of the next), a repeated note mis-read as one (*Waltzing Matilda*: `E2EE` is E E E, read as E E), and an accidental that cancels the key signature missed (*Greensleeves*: `=e` is an E natural, read as the key's E flat). Have someone who did not write the transcription re-read each melody against the notation, and hand them the note list alone — no rationale, no "this one is certain".
- **Placement rule.** A tune is wider than the warm-up window, so it is centred on the range's sweet spot rather than confined to it. Exact centring lands tunes in awkward keys — a tenor's *Ode to Joy* comes out in A sharp major — so among the offsets within one semitone of perfect centring the generator takes the one with the fewest accidentals. The singer's comfort comes first, but one semitone of slack buys a clean key as well.
- **One source of truth across two apps.** The web app and the Android app share a song library, and hand-writing the same melodies twice guarantees drift. `tools/gen_songs.py` holds the note names once and writes both artifacts, and `--check` fails when a committed artifact goes stale. Placement is precomputed per vocal range, so neither app transposes at runtime, and the audition WAVs are exactly the notes the app plays.

### A Mastery Threshold Is a Pacing Control, Not a Constant
- **The Problem:** The drill required the singer to hold the note in tune for 2 seconds before it counted. That is a beginner's pace: once the ear holds pitch, the wait dominates every cycle and the app stops being worth opening — the same complaint that the free-note sequence earned.
- **The Fix:** The hold time became a setting with a **500 ms default**, adjustable 250 ms to 2 s. A 2-second requirement is a *teaching* threshold — it forces a genuinely steady note. A 500 ms one is a *pacing* threshold — it keeps the drill moving. Both are right at different stages, so the value belongs to the singer, not to the build.
- **What deliberately did NOT change:** the out-of-tune re-orientation window (2 consecutive seconds) and the reference cue between notes (a 2 s stereo duet on Android, a 3 s lead tone on web). Shortening the hold shortens the *singing* window; those two windows exist so the singer can *hear* something, and they are not the same knob. Moving them together would have taken away the time needed to absorb the next note — worth revisiting once the faster default has been sung through, but not by assumption.

---

## 3. Android Build & Toolchain Engineering

### Android Gradle Plugin (AGP) & JDK Compatibility Matrix
- AGP 8.8.2 and Gradle 8.10.2 require a compatible JVM (Java 17 to Java 23). When modern IDEs default to JDK 25 (`jbr-25`), Gradle fails with `Incompatible Gradle JVM version`.
- Pinning `org.gradle.java.home` in `gradle.properties` and configuring `.idea/gradle.xml` to an LTS JDK (JDK 21) ensures deterministic builds across all machines and CI runners.

### Memory Optimization for Compose & Kotlin Compiler
- Modern Android builds with Jetpack Compose require substantial JVM memory. Defaulting to `-Xmx4096m` in `gradle.properties` and removing legacy 64m flags in `gradlew.bat` prevents `java.lang.OutOfMemoryError: Java heap space`.

### Secret Protection (Defense in Depth)
- Implementing **Gitleaks** at both the local pre-commit hook level (`.git/hooks/pre-commit`) and in CI (`.github/workflows/build_and_release.yml`) combined with comprehensive `.gitignore` coverage (keystores, `.env`, `local.properties`) guarantees that credentials and signing keys never reach public or private remotes.

## 4. Web UI (single-file `index.html`)

### Do Not Build a Gradient Border With `border-image`
- **The Symptom:** The round pitch dial rendered with a straight-line square frame around it on the web app while the Android app showed a clean circle — so the same design looked broken on one surface only.
- **The Cause:** `border-image` paints into the border area and **ignores `border-radius` entirely**, even when the radius is declared again after it. `border: 2.5px solid; border-image: linear-gradient(...) 1; border-radius: 50%` therefore draws a rectangle.
- **The Fix:** Keep the radius and get the gradient from two background layers — the surface colour clipped to `padding-box`, the gradient clipped to `border-box`, over a transparent border:
  ```css
  border: 2.5px solid transparent;
  border-radius: 50%;
  background:
    linear-gradient(var(--gauge-bg), var(--gauge-bg)) padding-box,
    linear-gradient(to bottom right, var(--amber), var(--green), var(--teal)) border-box;
  ```
- **The Generality:** Compose has no equivalent trap — `Modifier.clip(CircleShape).border(brush = ...)` draws correctly — so a shape that is round on Android and square on the web is a strong hint that the web side is using `border-image`.
