#!/usr/bin/env python3
"""Plan or verify an ascending Camelot playlist. All input and output is UTF-8 JSON."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
import unicodedata


# Pitch classes from 1 through 12 on the Camelot wheel, C = 0.
MINOR = (8, 3, 10, 5, 0, 7, 2, 9, 4, 11, 6, 1)
MAJOR = (11, 6, 1, 8, 3, 10, 5, 0, 7, 2, 9, 4)
NOTES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
MODE = {
    "m": "A", "minor": "A", "min": "A", "mineur": "A", "moll": "A",
    "M": "B", "major": "B", "maj": "B", "majeur": "B", "dur": "B",
}
ACCIDENTALS = {
    "": 0, "♮": 0, "b": -1, "bb": -2, "#": 1, "##": 2,
    "𝄫": -2, "𝄪": 2, "flat": -1, "sharp": 1, "natural": 0,
}
KEY = re.compile(
    r"([A-Ga-g])\s*(bb|##|b|#|♮|𝄫|𝄪|[-\s]*(?i:flat|sharp|natural))?\s*"
    r"(M|m|(?i:minor|min|major|maj|mineur|majeur|moll|dur))?"
)


def normalize_key(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("key must be a nonempty musical key or Camelot code")
    key = unicodedata.normalize("NFC", value.strip()).replace("♯", "#").replace("♭", "b")
    if "/" in key:
        variants = [normalize_key(piece) for piece in key.split("/")]
        if len(set(variants)) == 1:
            return variants[0]
        raise ValueError("conflicting key spellings: " + repr(value))
    code = re.fullmatch(r"(0?[1-9]|1[012])\s*([AaBb])", key)
    if code:
        return str(int(code[1])) + code[2].upper()
    match = KEY.fullmatch(key)
    if not match:
        raise ValueError("unknown key: " + repr(value))
    note, accidental, mode = match.groups()
    if mode:
        letter = MODE[mode if len(mode) == 1 else mode.lower()]
    else:
        letter = "B" if note.isupper() else "A"
    pitch = (NOTES[note.upper()] + ACCIDENTALS[(accidental or "").strip(" -").lower()]) % 12
    wheel = MINOR if letter == "A" else MAJOR
    return str(wheel.index(pitch) + 1) + letter


def harmonic(left, right):
    left_number, right_number = int(left[:-1]), int(right[:-1])
    return left_number == right_number or (
        left[-1] == right[-1] and (left_number - right_number) % 12 in (1, 11)
    )


def identifier(value, label):
    if type(value) not in (str, int) or (isinstance(value, str) and not value.strip()):
        raise ValueError(label + " must be a nonempty string or an integer")
    return value


def track_rows(data):
    rows = data.get("tracks") if isinstance(data, dict) else data
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError("expected an array of track objects, optionally inside an object with 'tracks'")
    return rows


def prepare(rows):
    used = set()
    for pos, row in enumerate(rows, 1):
        if "occurrence_id" in row:
            oid = identifier(row["occurrence_id"], "occurrence_id at position %d" % pos)
            if oid in used:
                raise ValueError("duplicate occurrence_id at position %d: %r" % (pos, oid))
            used.add(oid)
    tracks = []
    for pos, row in enumerate(rows, 1):
        try:
            identifier(row.get("track_id"), "track_id")
            key = normalize_key(row.get("key"))
            if "camelot" in row and normalize_key(row["camelot"]) != key:
                raise ValueError("camelot conflicts with key")
        except ValueError as exc:
            raise ValueError("track at position %d: %s" % (pos, exc)) from exc
        oid = row.get("occurrence_id")
        if oid is None:
            oid = "occ-%06d" % pos
            while oid in used:
                oid += "_"
            used.add(oid)
        tracks.append(dict(row, occurrence_id=oid, camelot=key))
    return tracks


def possible_routes(counts):
    if not counts["A"] or not counts["B"]:
        return ["A" if counts["A"] else "B"]
    routes = ["AB", "BA"]
    # A group's first and last letters are all that affect adjacent numbers.
    # A single split suffices to realize each possible same-letter pair of endpoints.
    if counts["A"] >= 2:
        routes.append("ABA")
    if counts["B"] >= 2:
        routes.append("BAB")
    return routes


def best_routes(buckets):
    # Minimize incompatible boundaries, then splits, then break ties deterministically.
    states = {None: (0, 0, ())}
    for number, groups in sorted(buckets.items()):
        next_states = {}
        for route in possible_routes({letter: len(rows) for letter, rows in groups.items()}):
            first, last = str(number) + route[0], str(number) + route[-1]
            for previous, (jumps, splits, path) in states.items():
                bad = int(previous is not None and not harmonic(previous, first))
                candidate = (jumps + bad, splits + int(len(route) == 3), path + (route,))
                if last not in next_states or candidate < next_states[last]:
                    next_states[last] = candidate
        states = next_states
    return min(states.values())[2]


def find_jumps(tracks):
    result = []
    for pos, (left, right) in enumerate(zip(tracks, tracks[1:]), 1):
        if harmonic(left["camelot"], right["camelot"]):
            continue
        result.append({
            "from_position": pos, "to_position": pos + 1,
            "from_occurrence_id": left["occurrence_id"], "to_occurrence_id": right["occurrence_id"],
            "from_camelot": left["camelot"], "to_camelot": right["camelot"],
        })
    return result


def make_plan(data):
    buckets = {}
    for track in prepare(track_rows(data)):
        code = track["camelot"]
        groups = buckets.setdefault(int(code[:-1]), {"A": [], "B": []})
        groups[code[-1]].append(track)
    tracks = []
    for number, route in zip(sorted(buckets), best_routes(buckets)):
        group = buckets[number]
        if len(route) == 3:
            outer = group[route[0]]
            tracks.extend(outer[:-1])
            tracks.extend(group[route[1]])
            tracks.append(outer[-1])
        else:
            for letter in route:
                tracks.extend(group[letter])
    jumps = find_jumps(tracks)
    transitions = max(0, len(tracks) - 1)
    return {
        "tracks": tracks,
        "summary": {
            "track_count": len(tracks), "transition_count": transitions,
            "harmonic_transitions": transitions - len(jumps), "unavoidable_jumps": len(jumps),
        },
        "jumps": jumps,
    }


def observed_sequences(data):
    if isinstance(data, dict):
        id_lists = [(key[:-1], data[key]) for key in ("occurrence_ids", "track_ids") if key in data]
        if id_lists:
            if "tracks" in data:
                raise ValueError("use 'tracks' or identifier arrays in the read-back, not both")
            if not all(isinstance(values, list) for _, values in id_lists):
                raise ValueError("the read-back identifier fields must be arrays")
            return id_lists
    if isinstance(data, list) and data and not any(isinstance(item, dict) for item in data):
        return [("track_id", data)]
    rows = track_rows(data)
    if not rows:
        return [("track_id", [])]
    sequences = []
    for field in ("occurrence_id", "track_id"):
        present = [field in row for row in rows]
        if all(present):
            sequences.append((field, [row[field] for row in rows]))
        elif any(present):
            raise ValueError(field + " must be supplied for every observed track or omitted for every track")
    if not sequences:
        raise ValueError("read-back rows need occurrence_id or track_id")
    return sequences


def counts_json(counts):
    return [{"id": item, "count": n} for item, n in counts.items()]


def verify(data, observed):
    planned = track_rows(data)
    if any("occurrence_id" not in row or "camelot" not in row for row in planned):
        raise ValueError("expected a plan with occurrence_id and camelot on every track")
    tracks = prepare(planned)
    numbers = [int(row["camelot"][:-1]) for row in tracks]
    if numbers != sorted(numbers):
        raise ValueError("plan does not use ascending Camelot numbers")
    if len(find_jumps(tracks)) != make_plan(tracks)["summary"]["unavoidable_jumps"]:
        raise ValueError("plan contains avoidable nonharmonic transitions")
    result = {"ok": True, "checks": {}}
    for field, readback in observed_sequences(observed):
        actual = [identifier(item, "read-back " + field) for item in readback]
        expected = [row[field] for row in tracks]
        tally, actual_tally = Counter(expected), Counter(actual)
        same = expected == actual
        mismatch = None
        if not same:
            pos = next((i for i, pair in enumerate(zip(expected, actual))
                        if pair[0] != pair[1]), min(len(expected), len(actual)))
            mismatch = {"position": pos + 1,
                        "expected": expected[pos] if pos < len(expected) else None,
                        "observed": actual[pos] if pos < len(actual) else None}
        result["checks"][field] = {
            "ok": same, "expected_count": len(expected), "observed_count": len(actual),
            "first_mismatch": mismatch, "missing": counts_json(tally - actual_tally),
            "extra": counts_json(actual_tally - tally),
        }
        result["ok"] = result["ok"] and same
        if field == "track_id" and "occurrence_id" not in result["checks"]:
            duplicates = {item: n for item, n in tally.items() if n > 1}
            if duplicates:
                result["indistinguishable_track_ids"] = counts_json(duplicates)
    return result


def read_json(path):
    if path == "-":
        return json.load(sys.stdin)
    with Path(path).open(encoding="utf-8-sig") as source:
        return json.load(source)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="plan a list of tracks with track_id and key")
    plan.add_argument("input", help="input JSON path, or - for stdin")
    check = commands.add_parser("verify", help="compare a plan with read-back identifier sequences")
    check.add_argument("plan", help="JSON file produced by plan")
    check.add_argument("readback", help="JSON file containing occurrence_ids, track_ids or tracks")
    for command in (plan, check):
        command.add_argument("--output", default="-", help="output JSON path, or - for stdout (default)")
    args = parser.parse_args()
    try:
        sources = [args.input] if args.command == "plan" else [args.plan, args.readback]
        if sources.count("-") > 1:
            raise ValueError("only one input can use stdin")
        if args.output != "-" and any(Path(src).resolve() == Path(args.output).resolve()
                                      for src in sources if src != "-"):
            raise ValueError("output must be separate from input")
        if args.command == "plan":
            result = make_plan(read_json(args.input))
        else:
            result = verify(read_json(args.plan), read_json(args.readback))
        output = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
        if args.output == "-":
            sys.stdout.write(output)
        else:
            Path(args.output).write_text(output, encoding="utf-8")
        return 0 if result.get("ok", True) else 1
    except (OSError, ValueError, RecursionError) as exc:
        print("camelot: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
