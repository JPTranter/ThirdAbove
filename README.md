# ThirdAbove 🎵

> *Find your harmony. Master the art of vocal duet.*

[![Build and Release Android APK](https://github.com/JPTranter/ThirdAbove/actions/workflows/build_and_release.yml/badge.svg)](https://github.com/JPTranter/ThirdAbove/actions/workflows/build_and_release.yml)
[![Live Web & iOS App](https://img.shields.io/badge/Live%20Web%20%26%20iOS%20App-Try%20Now-coral)](https://thirdabove.downunder.ninja/)
[![Download Android APK](https://img.shields.io/badge/Download-Android%20APK-brightgreen)](https://github.com/JPTranter/ThirdAbove/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![User Guide](https://img.shields.io/badge/Documentation-User%20Guide-blue)](USER_GUIDE.md)

**ThirdAbove** is a native Android vocal harmony trainer designed to help singers master two-part harmonies (such as 3rds, 4ths, 5ths, and 6ths) alongside a lead voice without getting magnetically pulled into singing the melody. Using real-time monophonic pitch tracking (YIN algorithm) and binaural stereo spatial separation (lead voice in the left ear, target harmony in the right ear), ThirdAbove trains your ear and voice to lock into resonant intervals with precision and confidence.

📖 **New to ThirdAbove? Check out the [Complete User Guide](USER_GUIDE.md)** for step-by-step setup, headphone recommendations, vocal range configurations, and duet practice strategies.

---

## 📱 App Icon & Screenshots

<p align="center">
  <img src="docs/images/app_icon.jpg" width="180" style="border-radius: 36px;" alt="ThirdAbove Modern App Icon" />
</p>
<p align="center">
  <img src="docs/images/splash_screen.jpg" width="340" alt="ThirdAbove Splash Screen" />
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src="docs/images/trainer_screen.jpg" width="340" alt="ThirdAbove Live Harmony Trainer UI" />
</p>

---

## ✨ Key Features

- **🎵 Song Mode:** Practise real public-domain tunes — *Ode to Joy*, *Greensleeves*, *Scarborough Fair*, *Waltzing Matilda*, *Twinkle, Twinkle, Little Star* and *Frère Jacques* — instead of holding unrelated notes. Each tune is transposed to sit in the sweet spot of your vocal range, and the harmony target is still the exact interval you picked.
- **🎯 Warm-Up Mode:** The original free-note drill, kept as a focused exercise when the goal is one interval rather than a tune.
- **🎧 Stereo Spatial Ear Separation:** Panning the **Lead Note to the Left Ear** and **Your Harmony Target to the Right Ear** prevents acoustic masking in your head, allowing your ear to isolate and lock into harmony effortlessly.
- **🎤 Zero-Feedback Mic Gating:** The microphone stream is automatically muted while reference tones are sounding, preventing false readings from device speakers.
- **🎙️ Vocal Range Presets (Tenor, Baritone, Bass, Alto, Soprano):** Tailors melody roots to your vocal register. Tenor mode anchors harmonies in the resonant **G#3 to C#4** sweet spot, so you never have to strain for high A4s.
- **⚡ Configurable Pitch Lock-In (500 ms default):** Hold your pitch steady within tune (±25 cents) to master the interval; the app automatically advances to the next melody note. The hold time is adjustable from 250 ms to 2 s — 2 s is a beginner's pace, 500 ms keeps the drill moving.
- **🔄 Smart 2-Second Duet Re-orientation:** If you struggle out of tune for 2 consecutive seconds, the app automatically replays both notes in stereo duet for 2 seconds to re-ground your pitch memory.
- **🚫 Anti-Lead Magnetic Pull Diagnostics:** Instantly alerts you if you accidentally slip into singing the melody note instead of the harmony note (*"Pulled to lead! Sing higher!"*).
- **🔬 YIN Monophonic Pitch Extraction:** Robust vocal fundamental frequency detection (80 Hz to 1200 Hz) with sub-sample parabolic interpolation.

---

## 🎵 Song Mode

Song mode replaces the free-note sequence with real melodies. Pick a tune, your vocal
range and the harmony interval; the drill walks the tune note by note, and your harmony
target is still exactly the interval you picked (melody + N semitones). *Warm-up* keeps
the original free-note sequence as a focused single-interval exercise.

| Song | Stored as | Public domain because |
| --- | --- | --- |
| Ode to Joy | D major | Beethoven, Symphony No. 9, finale theme (1824) |
| Twinkle, Twinkle, Little Star | C major | *Ah! vous dirai-je, maman*, published 1761 |
| Frère Jacques | C major | French traditional round, first published 1811 |
| Waltzing Matilda | C major | Paterson's words (1895), Cowan's tune (1903) |
| Greensleeves | G minor | English traditional air, registered in London in 1580 |
| Scarborough Fair | E dorian | English traditional ballad, collected in the 19th century |

Every melody lives in one place — `tools/gen_songs.py`, as note names plus the sources it
was checked against. That script is the single source of truth for the web app and the
Android app, so the two cannot drift apart:

```
python tools/gen_songs.py                 # rewrite data/songs.json, Songs.kt and the index.html block
python tools/gen_songs.py --check         # prove the committed artifacts still match
python tools/gen_songs.py --dump          # print every melody, per vocal range
python tools/gen_songs.py --audition DIR  # render a stereo WAV per song, for a listening check
```

Two rules keep the tunes honest and playable:

- **Placement.** Each melody is transposed once, offline, so it is centred on the sweet
  spot of the selected vocal range — the same window the warm-up drill uses. The app does
  no transposition at runtime, and the audition WAVs play exactly the notes the app plays.
  Exact centring tends to land a tune in an awkward key (a tenor's *Ode to Joy* comes out
  in A sharp major), so among the offsets within one semitone of perfect centring the
  generator takes the one with the fewest accidentals. That keeps *Ode to Joy* in D for a
  soprano and *Greensleeves* in A minor for an alto.
- **Licensing.** Every melody is public domain, and each entry names the sources its pitch
  sequence was checked against. Nothing is copied from a modern typeset edition: the note
  sequences are transcriptions of the tunes themselves, which are not copyrightable.

---

## 🎬 Creator Splash Screen

The web app opens on a full-screen **ThirdAbove splash screen** stored in `index.html` — the same
portrait artwork, loading bar and *Start Singing* call to action as the Android `FunSplashScreen`, with
the **downunder.ninja** creator badge beneath it. Dismissing it also unlocks the browser's Web Audio
context, which needs a user gesture before any note can sound.

- Bypass it with `?nosplash=1` — e.g. [thirdabove.downunder.ninja/?nosplash=1](https://thirdabove.downunder.ninja/?nosplash=1)
- The badge uses `downunder_ninja.svg`, the **Dark Theme, Borderless** edition of the official
  downunder.ninja logo, kept byte-identical to the master asset
  (`logo/downunder_ninja_dark_noborder.svg` in the brand repository). The borderless edition is the
  correct one for a floating mascot on a dark surface; the squircle-badge editions are for app icons
  and favicons. Do not redraw or re-export this file — replace it from the master when the logo changes.

---

## 🚀 Quick Download & Installation

### Option 1: Direct APK Download
1. Head to the **[Releases](https://github.com/JPTranter/ThirdAbove/releases)** tab on your Android phone.
2. Download `app-debug.apk`.
3. Open the file to install **ThirdAbove**.

### Option 2: Zero-Install Instant Web & iOS App
Sing right away in your browser or install on your iPhone / iPad / PC:
- 🌐 **Live Web App:** **[https://thirdabove.downunder.ninja/](https://thirdabove.downunder.ninja/)**
- 🔁 **Fallback URL:** **[https://jptranter.github.io/ThirdAbove/](https://jptranter.github.io/ThirdAbove/)** (same app, if the custom domain is ever unreachable)
- 📱 **Install on iPhone:** Open the link in Safari, tap the **Share button** (square with arrow), then select **"Add to Home Screen"** to install it as a full-screen native-like app with the custom ThirdAbove icon!

---

## 📚 Documentation
- 📘 **[User Guide (USER_GUIDE.md)](USER_GUIDE.md):** Detailed walkthrough, headphone setup, interval guide, and duet strategies.
- 🛠️ **[Lessons Learnt (LESSONS_LEARNT.md)](LESSONS_LEARNT.md):** Audio DSP insights, psychoacoustic findings, and Android Gradle/JVM troubleshooting.

---

## 🛠️ Tech Stack & Architecture
- **Language:** Kotlin 2.0
- **UI Framework:** Jetpack Compose with Material 3
- **Audio Synthesis:** Low-latency stereo `AudioTrack` (PCM 16-bit, 44.1kHz)
- **Audio Input:** `AudioRecord` background stream with RMS noise gate
- **Security:** Pre-commit & CI secret protection powered by **Gitleaks**
- **CI/CD:** Automated GitHub Actions APK build and release pipeline

---

## 📄 License

This project is licensed under the [MIT License](LICENSE) © 2026 Jason Tranter.

