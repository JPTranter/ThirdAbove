#!/usr/bin/env python3
"""Build the ThirdAbove song library.

The trainer used to walk a short sequence of unrelated notes per vocal range
("hold this note, then this one").  Song mode replaces that material with real
tunes: the melody drives the drill, and the harmony target is still the exact
interval the interval pills promise (melody + N semitones).

This tool is the single source of truth for the song data, so the web app and
the Android app cannot drift apart.  It writes:

  data/songs.json                                        the record and audit trail
  app/src/main/java/com/thirdabove/app/domain/Songs.kt    the Android library
  index.html                                             the SONGS block, between markers

Commands
  python tools/gen_songs.py                 rewrite all three artifacts
  python tools/gen_songs.py --check         prove the committed artifacts match (exit 1 if not)
  python tools/gen_songs.py --audition DIR  render a stereo WAV per song for a listening check

Placement rule
  Every melody is stored as note names in its own key, then transposed once,
  offline, so that the tune is centred on the sweet spot of each vocal range
  (the same window the warm-up drill uses).  The result is baked into the
  artifacts, so the app does no transposition at runtime and the audition WAVs
  play exactly the notes the app plays.

Licensing
  Every melody here is public domain: traditional, or composed before 1930 with
  the copyright long expired.  Nothing in this file is copied from a modern
  typeset edition -- the note sequences are transcriptions of the tunes
  themselves, which are not copyrightable, and each entry names the sources the
  transcription was checked against.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import wave
from array import array
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# The sweet spot of each vocal range, mirroring VocalRange.melodySequence in the
# app.  A song is centred on the midpoint of its range's window.
RANGE_WINDOWS = {
    "BASS": (43, 50),
    "BARITONE": (48, 55),
    "TENOR": (52, 57),
    "ALTO": (57, 62),
    "SOPRANO": (60, 67),
}

# Accidentals in a key signature, indexed by the pitch class of the MAJOR key
# that shares that signature (the circle of fifths).  Both spellings of an
# enharmonic pair are the same distance from C, so the table holds the smaller
# count: C# major needs 7 sharps, Db major 5 flats, and 5 is the useful number.
SIGNATURE_ACCIDENTALS = {0: 0, 7: 1, 2: 2, 9: 3, 4: 4, 11: 5, 6: 6, 5: 1, 10: 2, 3: 3, 8: 4, 1: 5}

# Semitones from a mode's tonic up to the major key with the same key signature.
MODE_SIGNATURE_OFFSET = {"major": 0, "mixolydian": 5, "dorian": 10, "minor": 3, "aeolian": 3}

# The full vocal span each preset advertises, from the VocalRange subtitles in the app.
STATED_RANGES = {
    "BASS": (40, 64),      # E2 - E4
    "BARITONE": (45, 69),  # A2 - A4
    "TENOR": (48, 72),     # C3 - C5
    "ALTO": (53, 77),      # F3 - F5
    "SOPRANO": (60, 84),   # C4 - C6
}

# The smallest and largest harmony intervals the app offers, in semitones
# (HarmonyInterval in HarmonyModels.kt).
MIN_HARMONY_SEMITONES = 3
MAX_HARMONY_SEMITONES = 9

# ---------------------------------------------------------------------------
# The song sources.  `notes` is the melody in its own key, one token per note.
# `tonic` names the note the degrees are measured from.
# ---------------------------------------------------------------------------

SONGS = [
    {
        "id": "ode-to-joy",
        "name": "Ode to Joy",
        "provenance": "Beethoven, Symphony No. 9, finale theme (1824). Public domain.",
        "checked_against": "John Chambers' abc collection, the melody in D from the "
                           "melodeon.net forum thread (the reading that keeps Beethoven's tied "
                           "F# across the bar line), and the tinwhistletrainer.com ABC. "
                           "All three agree note for note. An independent transcription audit "
                           "then found one note too many: the tied F# was counted twice, at "
                           "index 47 and again as the first note of the next phrase.",
        "tonic": "D4",
        "mode": "major",
        "notes": (
            "F#4 F#4 G4 A4 A4 G4 F#4 E4 D4 D4 E4 F#4 F#4 E4 E4 "
            "F#4 F#4 G4 A4 A4 G4 F#4 E4 D4 D4 E4 F#4 E4 D4 D4 "
            "E4 E4 F#4 D4 E4 F#4 G4 F#4 D4 E4 F#4 G4 F#4 E4 D4 E4 A3 "
            "F#4 F#4 G4 A4 A4 G4 F#4 E4 D4 D4 E4 F#4 E4 D4 D4"
        ),
    },
    {
        "id": "twinkle",
        "name": "Twinkle, Twinkle, Little Star",
        "provenance": "French folk tune 'Ah! vous dirai-je, maman' (published 1761). Public domain.",
        "checked_against": "Standard nursery-rhyme notation; every phrase is a stepwise "
                           "figure over the tonic triad, and the six phrases are checked "
                           "here as A A' B B A A'.",
        "tonic": "C4",
        "mode": "major",
        "notes": (
            "C4 C4 G4 G4 A4 A4 G4 "
            "F4 F4 E4 E4 D4 D4 C4 "
            "G4 G4 F4 F4 E4 E4 D4 "
            "G4 G4 F4 F4 E4 E4 D4 "
            "C4 C4 G4 G4 A4 A4 G4 "
            "F4 F4 E4 E4 D4 D4 C4"
        ),
    },
    {
        "id": "frere-jacques",
        "name": "Frere Jacques",
        "provenance": "French traditional round (first published 1811). Public domain.",
        "checked_against": "Standard round notation: the two opening phrases are identical, "
                           "the two answering phrases are identical, and the close is a "
                           "tonic-fifth-tonic cadence on C.",
        "tonic": "C4",
        "mode": "major",
        "notes": (
            "C4 D4 E4 C4 C4 D4 E4 C4 E4 F4 G4 E4 F4 G4 "
            "G4 A4 G4 F4 E4 C4 G4 A4 G4 F4 E4 C4 C4 G3 C4 C4 G3 C4"
        ),
    },
    {
        "id": "waltzing-matilda",
        "name": "Waltzing Matilda",
        "provenance": "Banjo Paterson's words (1895) to the tune published by Marie Cowan (1903). "
                      "Public domain in Australia since 2012.",
        "checked_against": "North Atlantic Tune List's ABC in C (natunelist.net/waltzing-matilda), "
                           "which is a bar-by-bar transcription of the verse and chorus, and "
                           "thesession.org setting 1, which carries the same ABC. An independent "
                           "transcription audit then found two repeated E's missing: the bar "
                           "reads 'E2EE D2D2' (E E E D D) and was read as E E D D.",
        "tonic": "C4",
        "mode": "major",
        "notes": (
            "C4 D4 E4 E4 D4 D4 C4 D4 E4 C4 A3 B3 C4 G3 C4 E4 G4 G4 G4 G4 F4 E4 D4 C4 D4 "
            "E4 E4 E4 D4 D4 C4 D4 E4 C4 A3 B3 C4 G3 C4 E4 G4 F4 E4 D4 D4 D4 C4 "
            "G4 G4 G4 G4 E4 C5 C5 C5 B4 A4 G4 G4 G4 A4 G4 G4 G4 F4 E4 D4 C4 D4 "
            "E4 E4 E4 D4 D4 C4 D4 E4 C4 A3 B3 C4 G3 C4 E4 G4 F4 E4 D4 D4 D4 C4"
        ),
    },
    {
        "id": "greensleeves",
        "name": "Greensleeves",
        "provenance": "English traditional air, registered in London in 1580. Public domain.",
        "checked_against": "North Atlantic Tune List's ABC in G minor (natunelist.net/greensleeves) "
                           "and the abcjs documentation's A minor setting; the two agree on the "
                           "contour of both sections once transposed into the same key. An "
                           "independent transcription audit then found two notes wrong: the "
                           "second section opens '=e/2d/2' -- an E NATURAL that cancels the key's "
                           "E flat -- and was read as E flat both times.",
        "tonic": "G4",
        "mode": "minor",
        "notes": (
            "G4 Bb4 C5 D5 Eb5 D5 C5 A4 F4 G4 A4 Bb4 G4 G4 F#4 G4 A4 F#4 D4 G4 "
            "Bb4 C5 D5 Eb5 D5 C5 A4 F4 G4 A4 Bb4 A4 G4 F#4 E4 F4 G4 D4 "
            "F5 E5 D5 C5 A4 F4 G4 A4 Bb4 G4 G4 F#4 G4 A4 F#4 D4 "
            "F5 E5 D5 C5 A4 F4 G4 A4 Bb4 G4 F#4 E4 F4 G4 G4"
        ),
    },
    {
        "id": "scarborough-fair",
        "name": "Scarborough Fair",
        "provenance": "English traditional ballad, collected in the 19th century. Public domain.",
        "checked_against": "John Chambers' abc collection in G (E dorian) and thesession.org "
                           "setting 1 in E dorian. The two agree note for note across all "
                           "four phrases.",
        "tonic": "E4",
        "mode": "dorian",
        "notes": (
            "E4 E4 B4 B4 F#4 G4 F#4 E4 E4 B4 D5 E5 D5 B4 C#5 A4 B4 B4 E5 E5 E5 D5 B4 "
            "B4 A4 G4 F#4 D4 D4 E4 B4 A4 G4 F#4 E4 D4 E4 E4"
        ),
    },
]

# ---------------------------------------------------------------------------
# Note names to MIDI
# ---------------------------------------------------------------------------

NOTE_RE = re.compile(r"^([A-Ga-g])([#b]?)(-?\d+)$")
LETTER_SEMITONES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
MIDI_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def note_to_midi(name: str) -> int:
    match = NOTE_RE.match(name)
    if not match:
        raise ValueError(f"not a note name: {name!r}")
    letter, accidental, octave = match.group(1).upper(), match.group(2), int(match.group(3))
    midi = (octave + 1) * 12 + LETTER_SEMITONES[letter]
    if accidental == "#":
        midi += 1
    elif accidental == "b":
        midi -= 1
    return midi


def midi_to_name(midi: int) -> str:
    return f"{MIDI_NAMES[midi % 12]}{(midi // 12) - 1}"


def place_in_range(degrees: list[int], low: int, high: int, mode: str,
                   stated_low: int, stated_high: int) -> list[int]:
    """Transpose a whole melody by one offset, centring it on the range's sweet spot.

    Centring the MELODY (rather than the harmony) is deliberate: the interval is
    exact, so the harmony line is centred on the sweet spot too, and the unison
    interval lands the singer on the sweet spot as well.

    Exact centring usually lands the tune in an awkward key (a tenor's Ode to Joy
    comes out in A sharp major).  Nothing in the drill depends on the key -- the
    tones are synthesised and the harmony is chromatic -- but the note names are
    shown to the singer, so among the offsets within one semitone of perfect
    centring we take the one with the fewest accidentals.  That keeps the tune in
    the key a musician would expect (Ode to Joy stays in D) at a placement cost of
    at most one semitone.

    One constraint outranks both: the HARMONY line -- the part the singer actually
    sings -- must stay inside the range the preset advertises, for every interval
    the app offers.  A minor 3rd above the lowest melody note must reach the stated
    low, and a major 6th above the highest must stay under the stated high.  Only
    unison is exempt: there the singer sings the melody itself, and a tune's own
    span can exceed any single preset.
    """
    range_centre = (low + high) / 2.0
    melody_centre = (min(degrees) + max(degrees)) / 2.0
    ideal = math.floor(range_centre - melody_centre + 0.5)

    lowest_base = stated_low - (min(degrees) + MIN_HARMONY_SEMITONES)
    highest_base = stated_high - (max(degrees) + MAX_HARMONY_SEMITONES)
    bounded = lowest_base <= highest_base

    def clamp(candidate: int) -> int:
        return min(max(candidate, lowest_base), highest_base) if bounded else candidate

    ideal = clamp(ideal)

    best = None
    for candidate in {clamp(ideal - 1), ideal, clamp(ideal + 1)}:
        # `candidate` is added to the degrees, so it IS the pitch of the transposed
        # tonic: the tonic has degree 0.
        signature = (candidate % 12 + MODE_SIGNATURE_OFFSET[mode]) % 12
        score = (SIGNATURE_ACCIDENTALS[signature], abs(candidate - ideal), candidate)
        if best is None or score < best[0]:
            best = (score, candidate)
    base = best[1]
    return [degree + base for degree in degrees]


def key_name(tonic_pc: int, mode: str) -> str:
    """Name the key a melody sits in after placement, for the record."""
    label = {"major": "", "minor": "m", "aeolian": "m", "dorian": " dorian", "mixolydian": " mixolydian"}[mode]
    return f"{MIDI_NAMES[tonic_pc]}{label}"


def verify_placement(songs: list[dict]) -> None:
    """Assert the invariant the placement rule exists to keep.

    Every note of the harmony line -- the part the singer sings -- must be inside the
    range the preset advertises, for every interval the app offers except unison.
    A failure here is a generator bug rather than a taste question, so it raises.
    """
    for song in songs:
        for range_name, (stated_low, stated_high) in STATED_RANGES.items():
            melody = song["melodies"][range_name]["midi"]
            for interval in range(MIN_HARMONY_SEMITONES, MAX_HARMONY_SEMITONES + 1):
                for note in melody:
                    harmony = note + interval
                    if not stated_low <= harmony <= stated_high:
                        raise SystemExit(
                            f"placement bug: {song['name']} / {range_name} / +{interval} semitones "
                            f"puts the harmony on {midi_to_name(harmony)}, outside "
                            f"{midi_to_name(stated_low)}..{midi_to_name(stated_high)}"
                        )


def build() -> dict:
    """Resolve every song: degrees, and the melody already placed per vocal range."""
    resolved = []
    for song in SONGS:
        midi = [note_to_midi(name) for name in song["notes"].split()]
        tonic = note_to_midi(song["tonic"])
        tonic_pc = tonic % 12
        mode = song["mode"]
        degrees = [value - tonic for value in midi]
        melodies = {}
        for range_name, (low, high) in RANGE_WINDOWS.items():
            stated_low, stated_high = STATED_RANGES[range_name]
            placed = place_in_range(degrees, low, high, mode, stated_low, stated_high)
            offset = placed[0] - degrees[0]
            melodies[range_name] = {
                "key": key_name(offset % 12, mode),
                "midi": placed,
                "names": [midi_to_name(value) for value in placed],
            }
        resolved.append({
            "id": song["id"],
            "name": song["name"],
            "provenance": song["provenance"],
            "checked_against": song["checked_against"],
            "tonic": song["tonic"],
            "mode": mode,
            "notes": song["notes"].split(),
            "degrees": degrees,
            "melodies": melodies,
        })
    verify_placement(resolved)
    return {
        "generator": "tools/gen_songs.py",
        "note": "Generated file. Edit the sources in tools/gen_songs.py, then re-run it.",
        "range_windows": {name: list(window) for name, window in RANGE_WINDOWS.items()},
        "songs": resolved,
    }


# ---------------------------------------------------------------------------
# Artifacts
# ---------------------------------------------------------------------------

BEGIN_MARKER = "  /* @songs:begin — generated by tools/gen_songs.py, do not edit */"
END_MARKER = "  /* @songs:end */"


def kotlin_literal(values: list[int]) -> str:
    return "listOf(" + ", ".join(str(value) for value in values) + ")"


def render_kotlin(library: dict) -> str:
    out = [
        "package com.thirdabove.app.domain",
        "",
        "/**",
        " * GENERATED by tools/gen_songs.py — do not edit by hand.",
        " *",
        " * Public-domain melodies for song mode.  Each melody is already transposed so it is",
        " * centred on the sweet spot of its vocal range, so the app does no transposition at",
        " * runtime.  The harmony target stays the exact interval the interval pills promise",
        " * (melody + N semitones).",
        " */",
        "data class Song(",
        "    val id: String,",
        "    val name: String,",
        "    /** Where the tune comes from, shown in the UI. */",
        "    val provenance: String,",
        "    /** MIDI notes for the lead melody, already placed for each vocal range. */",
        "    val melodies: Map<VocalRange, List<Int>>",
        ")",
        "",
        "object SongLibrary {",
        "    val songs: List<Song> = listOf(",
    ]
    for song in library["songs"]:
        out.append("        Song(")
        out.append(f'            id = "{song["id"]}",')
        out.append(f'            name = "{song["name"]}",')
        out.append(f'            provenance = "{song["provenance"]}",')
        out.append("            melodies = mapOf(")
        for range_name in RANGE_WINDOWS:
            midi = song["melodies"][range_name]["midi"]
            out.append(f"                VocalRange.{range_name} to {kotlin_literal(midi)},")
        out.append("            )")
        out.append("        ),")
    out += [
        "    )",
        "",
        "    fun byId(id: String): Song? = songs.firstOrNull { it.id == id }",
        "}",
        "",
    ]
    return "\n".join(out)


def render_javascript(library: dict) -> str:
    lines = [BEGIN_MARKER]
    lines.append("  // Public-domain melodies. Each melody is already transposed to sit in the")
    lines.append("  // sweet spot of the selected vocal range, so nothing is transposed at runtime.")
    lines.append("  const SONGS = [")
    for song in library["songs"]:
        lines.append("    {")
        lines.append(f'      id: "{song["id"]}",')
        lines.append(f'      name: "{song["name"]}",')
        lines.append(f'      provenance: "{song["provenance"]}",')
        lines.append("      melodies: {")
        for range_name in RANGE_WINDOWS:
            midi = song["melodies"][range_name]["midi"]
            joined = ", ".join(str(value) for value in midi)
            lines.append(f"        {range_name}: [{joined}],")
        lines.append("      }")
        lines.append("    },")
    lines.append("  ];")
    lines.append(END_MARKER)
    return "\n".join(lines)


def patch_index_html(library: dict, check_only: bool) -> bool:
    """Return True when index.html already holds the block we would write.

    The file is CRLF in a Windows working copy and LF in the repository, so the
    search runs on LF-normalised text and the original line ending is restored on
    write.  --check therefore compares the same thing on every platform.
    """
    path = REPO / "index.html"
    raw = path.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    text = raw.replace("\r\n", "\n")
    block = render_javascript(library)
    start = text.find(BEGIN_MARKER)
    end = text.find(END_MARKER)
    if start == -1 or end == -1:
        raise SystemExit(
            "index.html is missing the song markers. Add these two lines where the "
            f"SONGS block belongs:\n{BEGIN_MARKER}\n{END_MARKER}"
        )
    end += len(END_MARKER)
    if text[start:end] == block:
        return True
    if check_only:
        return False
    updated = (text[:start] + block + text[end:]).replace("\n", newline)
    path.write_bytes(updated.encode("utf-8"))
    return True


def write_text(path: Path, body: str, check_only: bool) -> bool:
    """Write a generated text file as LF, and compare CRLF-normalised."""
    if check_only:
        if not path.exists():
            return False
        return path.read_bytes().decode("utf-8").replace("\r\n", "\n") == body
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(body)
    return True


def write_json(library: dict, check_only: bool) -> bool:
    body = json.dumps(library, indent=2, ensure_ascii=False) + "\n"
    return write_text(REPO / "data" / "songs.json", body, check_only)


def write_kotlin(library: dict, check_only: bool) -> bool:
    path = REPO / "app" / "src" / "main" / "java" / "com" / "thirdabove" / "app" / "domain" / "Songs.kt"
    return write_text(path, render_kotlin(library), check_only)


# ---------------------------------------------------------------------------
# Audition render: the same notes the app plays, melody left, harmony right
# ---------------------------------------------------------------------------

SAMPLE_RATE = 44100


def render_duet(melody: list[int], interval: int, path: Path,
                note_seconds: float = 0.55, sample_rate: int = SAMPLE_RATE) -> None:
    """Write a stereo WAV: lead melody in the left ear, harmony in the right.

    The timbre matches ReferenceAudioSynth so a listening check hears the app's
    own voice: 0.75 sin + 0.18 sin2 + 0.07 sin3, per-note fades, 0.7 amplitude.
    """
    frames = array("h")
    gap = int(sample_rate * 0.04)
    body = int(sample_rate * note_seconds)
    fade_in = max(1, int(sample_rate * 0.012))
    fade_out = max(1, int(sample_rate * 0.05))
    total = body + gap

    for lead_midi in melody:
        harmony_midi = lead_midi + interval
        for i in range(total):
            if i < body:
                envelope = min(1.0, i / fade_in, (body - i) / fade_out)
                left = timbre(lead_midi, i, sample_rate) * envelope
                right = timbre(harmony_midi, i, sample_rate) * envelope
            else:
                left = right = 0.0
            frames.append(int(max(-1.0, min(1.0, left * 0.7)) * 32767))
            frames.append(int(max(-1.0, min(1.0, right * 0.7)) * 32767))

    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(2)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        handle.writeframes(frames.tobytes())


def timbre(midi: int, sample_index: int, sample_rate: int = SAMPLE_RATE) -> float:
    frequency = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    phase = 2.0 * math.pi * frequency * sample_index / sample_rate
    return 0.75 * math.sin(phase) + 0.18 * math.sin(2.0 * phase) + 0.07 * math.sin(3.0 * phase)


def audition(library: dict, directory: Path, range_name: str, interval: int,
             note_seconds: float = 0.55, sample_rate: int = SAMPLE_RATE) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for song in library["songs"]:
        melody = song["melodies"][range_name]["midi"]
        path = directory / f"{song['id']}-{range_name.lower()}-{interval}st.wav"
        render_duet(melody, interval, path, note_seconds, sample_rate)
        span = f"{midi_to_name(min(melody))}..{midi_to_name(max(melody))}"
        harmony = f"{midi_to_name(min(melody) + interval)}..{midi_to_name(max(melody) + interval)}"
        print(f"  {path.name}  lead {span}  harmony {harmony}  ({len(melody)} notes)")


# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true",
                        help="verify the committed artifacts match, do not write")
    parser.add_argument("--audition", metavar="DIR", help="render a stereo WAV per song into DIR")
    parser.add_argument("--range", default="TENOR", choices=sorted(RANGE_WINDOWS),
                        help="vocal range for the audition render (default TENOR)")
    parser.add_argument("--interval", type=int, default=4,
                        help="harmony interval in semitones for the audition render (default 4)")
    parser.add_argument("--note-seconds", type=float, default=0.55,
                        help="note length for the audition render (default 0.55)")
    parser.add_argument("--sample-rate", type=int, default=SAMPLE_RATE,
                        help=f"sample rate for the audition render (default {SAMPLE_RATE})")
    parser.add_argument("--dump", action="store_true", help="print each song's placed melody per range")
    args = parser.parse_args()

    library = build()

    if args.dump:
        for song in library["songs"]:
            print(f"{song['name']}  ({len(song['degrees'])} notes, written in {song['tonic']} {song['mode']})")
            for range_name in RANGE_WINDOWS:
                entry = song["melodies"][range_name]
                names = entry["names"]
                low_name, high_name = midi_to_name(min(entry["midi"])), midi_to_name(max(entry["midi"]))
                print(f"  {range_name:<9} {entry['key']:<11} melody {low_name}..{high_name}  {' '.join(names)}")
        return 0

    if args.audition:
        audition(library, Path(args.audition), args.range, args.interval,
                 args.note_seconds, args.sample_rate)
        return 0

    if args.check:
        results = {
            "data/songs.json": write_json(library, check_only=True),
            "app/src/main/java/com/thirdabove/app/domain/Songs.kt": write_kotlin(library, check_only=True),
            "index.html": patch_index_html(library, check_only=True),
        }
        stale = [name for name, ok in results.items() if not ok]
        for name, ok in results.items():
            print(f"  {'ok   ' if ok else 'STALE'} {name}")
        if stale:
            print("re-run tools/gen_songs.py to regenerate", file=sys.stderr)
            return 1
        return 0

    write_json(library, check_only=False)
    write_kotlin(library, check_only=False)
    patch_index_html(library, check_only=False)
    print(f"wrote data/songs.json, Songs.kt and the index.html block ({len(library['songs'])} songs)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
