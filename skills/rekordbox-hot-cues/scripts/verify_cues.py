#!/usr/bin/env python3
"""Vergelijk twee echte rekordbox-XML-exports met een lokaal cueplan. Leest alleen."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
import json
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

SCHEMA = """Planvoorbeeld (de ID komt uit de referentie-export):
{"playlist": ["Map", "Set"], "whole_playlist": true,
 "tracks": [{"id": "123", "pads": {"A": 10.25, "B": 32.5, "C": 32.5, "D": 64.5}}]}
Neem bij whole_playlist=true elke unieke track op. Geef bij een selectie false op.
Gebruik numerieke seconden vanaf het trackbegin. Vermeld alleen concreet geplande
pads. Bestaande pads worden automatisch bewaakt. Voeg aan een track uitsluitend
bij expliciete opdracht bijvoorbeeld "replace_existing": ["B"] toe.
In dit voorbeeld is het tempo vanaf C constant 120 BPM. De eerste beat van de
laatste drop is tel nul; een nieuwe of vervangen D volgt 64 lokale gridbeats later.
C levert het anker als deze cue de gecontroleerde eerste beat van de laatste
drop markeert. Voor D zonder bruikbare C geef je de gecontroleerde tijd op
in hetzelfde trackobject, bijvoorbeeld "last_drop_s": 32.5. Een behouden C
mag elders staan. Bij een nieuwe of vervangen C moeten beide overeenkomen.
Gebruik "duration_s" voor de precieze bestandsduur als TotalTime ontbreekt of
het eindpunt dicht bij de afgeronde XML-duur ligt. Een cue moet vóór het einde
van het audiobestand liggen. XML controleert de rekensom, niet de muzikale keuze.
Gebruik twee volledige collectie-exports inclusief de gekozen playlist. Ook bij
een selectie worden alle geëxporteerde tracks op nevenwijzigingen getoetst.
"""

def require(condition, message):
    if not condition:
        raise ValueError(message)

def seconds(value):
    number = float(value)
    require(math.isfinite(number) and number >= 0, f"Ongeldige positie {value!r}")
    return number

def load_playlist(path, names):
    root = ET.parse(path).getroot()
    require(root.tag == "DJ_PLAYLISTS", f"{path.name}: geen rekordbox-XML")
    nodes = root.findall("./PLAYLISTS/NODE")
    require(len(nodes) == 1, f"{path.name}: playlistroot ontbreekt of is dubbel")
    node = nodes[0]
    for name in names:
        matches = [child for child in node.findall("NODE") if child.get("Name") == name]
        require(len(matches) == 1, f"{path.name}: padsegment {name!r} ontbreekt of is dubbel")
        node = matches[0]
    require(node.get("Type") == "1", f"{path.name}: pad eindigt bij een map")
    key_type = node.get("KeyType", "0")
    require(key_type in {"0", "1"}, f"Onbekend playlist-sleuteltype {key_type!r}")
    collection_node = root.find("./COLLECTION")
    require(collection_node is not None, f"{path.name}: collectie ontbreekt")
    collection = collection_node.findall("TRACK")
    if "Entries" in collection_node.attrib:
        require(int(collection_node.get("Entries")) == len(collection), f"{path.name}: collectieaantal wijkt af van Entries")
    require(all(t.get("TrackID") and t.get("Location") for t in collection), f"{path.name}: geëxporteerde track mist ID of locatie")
    require(len({t.get("TrackID") for t in collection}) == len(collection), f"{path.name}: dubbele collectie-ID")
    lookup = defaultdict(list)
    for track in collection:
        lookup[track.get("TrackID" if key_type == "0" else "Location")].append(track)
    tracks = []
    for link in node.findall("TRACK"):
        key = link.attrib["Key"]
        require(len(lookup[key]) == 1, f"{path.name}: trackverwijzing {key!r} is niet uniek vindbaar")
        track = lookup[key][0]
        require(track.get("TrackID") and track.get("Location"), f"{path.name}: track mist ID of locatie")
        tracks.append(track)
    return tracks, collection

def hot_pads(track):
    result = {}
    for mark in track.findall("POSITION_MARK"):
        number = int(mark.attrib["Num"])
        if number < 0:
            continue  # Memory Cue of Memory Loop.
        require(number not in result, f"Dubbele Hot Cue {number} in dezelfde track")
        seconds(mark.attrib["Start"])
        result[number] = mark.attrib
    return result

def signature(attributes, numeric_fields):
    """Vergelijk numerieke XML-waarden zonder verschillen in decimalenopmaak."""
    parts = []
    for key, value in sorted(attributes.items()):
        if key in numeric_fields:
            value = Decimal(value)
            require(value.is_finite(), f"Niet-eindige waarde in {key}")
        parts.append((key,value))
    return tuple(parts)

def protected_records(track):
    memory = [m for m in track.findall("POSITION_MARK") if int(m.attrib["Num"]) < 0]
    tempos = track.findall("TEMPO")
    return (Counter(signature(m.attrib, {"Start","End"}) for m in memory),
            Counter(signature(m.attrib, {"Inizio","Bpm","Battito"}) for m in tempos))

def order_errors(prior, expected, actual, replace, label):
    # Bestaande, buiten het plan vallende conflicten blijven zoals ze waren.
    touched = expected.keys() - prior.keys() | replace
    prior_times = {k:seconds(v["Start"]) for k,v in prior.items()}
    plan_times = dict(prior_times)
    plan_times.update(expected)
    # Een bezette, te behouden pad heeft de exacte tijd van de referentie-export.
    for slot in prior.keys() - replace:
        plan_times[slot] = prior_times[slot]
    actual_times = {k:seconds(v["Start"]) for k,v in actual.items()}
    errors = []
    for i, j in ((0,1),(1,2),(0,2)):
        explicit_pair = i in expected and j in expected
        if not (touched.intersection({i,j}) or explicit_pair):
            continue
        def valid(times):
            return times[i] <= times[j] if i == 1 else times[i] < times[j]
        for kind, times in (("plan",plan_times),("export",actual_times)):
            if i in times and j in times and not valid(times):
                errors.append(f"{label}: volgorde {chr(65+i)}/{chr(65+j)} ongeldig in {kind} ({times[i]}, {times[j]})")
        if (i,j)==(1,2) and all(k in v for k in (1,2) for v in (plan_times,actual_times)) and plan_times[i]==plan_times[j] and actual_times[i]!=actual_times[j]:
            errors.append(f"{label}: plan gebruikt dezelfde drop voor B en C, export toont verschillende posities")
    return errors

def after_64(track, drop, tolerance):
    """Tel vanaf de dichtstbijzijnde geverifieerde gridbeat; ankers hebben XML-afronding."""
    grid = sorted((seconds(t.attrib["Inizio"]), float(t.attrib["Bpm"])) for t in track.findall("TEMPO"))
    require(grid and all(math.isfinite(bpm) and bpm > 0 for _, bpm in grid), "TEMPO-grid ontbreekt of bevat een ongeldig tempo")
    starts = [s for s, _ in grid]
    require(len(starts) == len(set(starts)), "Dubbele TEMPO-ankers op dezelfde positie")
    index = bisect_right(starts, drop)-1
    if index+1 < len(grid) and starts[index+1]-drop <= min(tolerance, 0.2*60/grid[index+1][1]):
        index += 1
    require(index >= 0, "Laatste drop valt vóór het eerste verifieerbare TEMPO-anker")
    start, bpm = grid[index]
    period = 60/bpm
    beat = start + round((drop-start)/period)*period
    require(abs(beat-drop) <= min(tolerance, .2*period)+1e-9, "Laatste drop ligt niet op een lokale gridbeat")
    left = 64
    for anchor, bpm in grid[index+1:]:
        # Een anker kan door XML-afronding een paar milliseconden verschoven zijn.
        phase_error = min(.03, .08*period, .08*60/bpm)
        if anchor > beat + left*period + phase_error:
            break
        intervals = round((anchor-beat)/period)
        require(0 < intervals <= left and abs(beat+intervals*period-anchor) <= phase_error+1e-9,
                f"Tempoanker op {anchor:.3f}s onderbreekt de tel; controleer het grid")
        left -= intervals
        beat, period = anchor, 60/bpm
        if not left:
            break
    return beat + left*period, min(tolerance, .2*period)

def check_duration(track, row, latest):
    total = seconds(track.attrib["TotalTime"]) if "TotalTime" in track.attrib else None
    if "duration_s" in row:
        require(type(row["duration_s"]) in (int,float), "duration_s moet numerieke seconden bevatten")
        duration = seconds(row["duration_s"])
        require(not total or abs(duration-total) <= 1, "duration_s en de geëxporteerde trackduur spreken elkaar tegen")
        require(latest < duration, "D op of voorbij het precieze audio-einde")
    elif total and total.is_integer() and total-1 <= latest < total+1:
        raise ValueError("D ligt rond de afgeronde TotalTime; geef precieze duration_s op")
    else:
        require(total is not None and total > 0, "Trackduur ontbreekt; geef precieze duration_s op")
        require(latest < total, "Onvoldoende audio voor D op 64 beats na de laatste drop")

def check_d(row, prior, expected, actual, replace, original, new, tolerance):
    if 3 not in expected or (3 in prior and 3 not in replace):
        return
    explicit = row.get("last_drop_s")
    if "last_drop_s" in row:
        require(type(explicit) in (float,int), "last_drop_s moet numerieke seconden bevatten")
        explicit = seconds(explicit)
    new_c = 2 in expected and (2 not in prior or 2 in replace)
    planned_c = expected.get(2) if new_c else (seconds(prior[2]["Start"]) if 2 in prior else None)
    saved_c = seconds(actual[2]["Start"]) if 2 in actual else None
    for kind, track, c, d in (("plan",original,planned_c,expected[3]),
                              ("export",new,saved_c,seconds(actual[3]["Start"]) if 3 in actual else None)):
        if explicit is not None and new_c:
            require(c is not None and abs(c-explicit) <= tolerance, f"{kind}: nieuwe C wijkt af van last_drop_s")
        drop = c if explicit is None else explicit
        require(drop is not None and d is not None, f"{kind}: D of het dropanker ontbreekt; gebruik C of last_drop_s")
        target, margin = after_64(track, drop, tolerance)
        if explicit is not None and new_c and c != explicit:
            c_target, c_margin = after_64(track, c, tolerance)
            require(abs(c_target-target) <= min(margin,c_margin)+1e-9, f"{kind}: C en last_drop_s wijzen op verschillende gridbeats")
        require(abs(d-target) <= margin+1e-9, f"{kind}: D moet 64 beats na de laatste drop op {target:.3f}s liggen; gevonden {d:.3f}s")
        check_duration(track, row, max(d,target))

def pad_number(label):
    require(isinstance(label, str) and label in ("A","B","C","D"), f"Ongeldige geplande pad {label!r}")
    return ord(label)-ord("A")

def compare(before_path, after_path, plan, tolerance):
    require(not before_path.samefile(after_path), "Geef twee afzonderlijke exports op")
    require(0 <= tolerance <= .1, "Tolerantie moet tussen 0 en 0,1 seconde liggen")
    names = plan["playlist"]
    require(isinstance(names, list) and names and all(isinstance(s, str) and s for s in names),
            "playlist moet de niet-lege lijst mapnamen en de playlistnaam bevatten")
    require(isinstance(plan["whole_playlist"], bool), "whole_playlist moet true of false zijn")
    tracks = plan["tracks"]
    require(isinstance(tracks, list) and tracks, "tracks moet een niet-lege lijst zijn")
    before, old_collection = load_playlist(before_path, names)
    after, new_collection = load_playlist(after_path, names)
    locations = [t.get("Location") for t in before]
    require(locations == [t.get("Location") for t in after], "Playlistinhoud of volgorde verschilt tussen exports")
    old_by_id = {t.get("TrackID"):t for t in before}
    ids = [str(row["id"]) for row in tracks]
    require(len(set(ids)) == len(ids), "Dubbele track in plan")
    require(set(ids) <= old_by_id.keys(), "Plan bevat een track buiten de referentieplaylist")
    if plan["whole_playlist"]:
        require(set(ids) == old_by_id.keys(), "Plan dekt niet de hele playlist")
    errors = []
    checked, kept, memory_count, grid_count, missing_grid = 0, 0, 0, 0, 0
    by_id = dict(zip(ids,tracks))
    new_by_location = defaultdict(list)
    for t in new_collection:
        new_by_location[t.get("Location")].append(t)
    old_by_location = defaultdict(list)
    for t in old_collection:
        old_by_location[t.get("Location")].append(t)
    matched = {}
    for location in sorted(old_by_location.keys() | new_by_location.keys()):
        was, now = old_by_location.get(location, []), new_by_location.get(location, [])
        if len(was) == len(now) == 1:
            matched[was[0].get("TrackID")] = now[0]
            continue
        # Bij meervoudig gebruik van hetzelfde bestand moeten de export-ID's
        # behouden zijn om de bibliotheekitems afzonderlijk te kunnen volgen.
        old_ids = {t.get("TrackID") for t in was}
        new_tracks = {t.get("TrackID"):t for t in now}
        for track_id in old_ids & new_tracks.keys():
            matched[track_id] = new_tracks[track_id]
        if old_ids != new_tracks.keys():
            errors.append(f"Collectie gewijzigd of identiteit dubbelzinnig bij {location}: "
                          f"{len(was)} eerder, {len(now)} nu; volledige controle onmogelijk")
    for a,b in zip(before, after):
        if matched.get(a.get("TrackID")) is not b:
            errors.append(f"Identiteit van playlistlid {a.get('TrackID')} is gewijzigd of niet verifieerbaar")
    for original in old_collection:
        track_id = original.get("TrackID")
        if track_id not in matched:
            continue
        row = by_id.get(track_id, {"pads":{}})
        new = matched[track_id]
        label = f"{track_id} {original.get('Name','')}"
        for key in ("Name","Artist","Mix"):
            require(original.get(key) == new.get(key), f"{label}: identiteit is gewijzigd ({key})")
        prior, actual = hot_pads(original), hot_pads(new)
        old_memory, old_grid = protected_records(original)
        new_memory, new_grid = protected_records(new)
        if old_memory != new_memory:
            errors.append(f"{label}: memory-markers gewijzigd")
        if old_grid != new_grid:
            errors.append(f"{label}: beatgrid gewijzigd")
        memory_count += sum(old_memory.values())
        grid_count += sum(old_grid.values())
        missing_grid += not bool(old_grid)
        require(isinstance(row["pads"], dict) and all(type(v) in (float,int) for v in row["pads"].values()),
                f"{label}: gebruik numerieke seconden uit het grid of de export, geen schermtekst")
        expected = {pad_number(k):seconds(v) for k,v in row["pads"].items()}
        replace = {pad_number(k) for k in row.get("replace_existing", [])}
        require(replace <= (prior.keys() & expected.keys()), f"{label}: vervanging vereist bestaande pad met doelpositie")
        for slot in (prior.keys() & expected.keys()) - replace:
            if expected[slot] != seconds(prior[slot]["Start"]):
                errors.append(f"{label} pad {chr(65+slot)}: plandoel wijkt af van te behouden originele positie")
        errors.extend(order_errors(prior,expected,actual,replace,label))
        try:
            check_d(row, prior, expected, actual, replace, original, new, tolerance)
        except (ValueError, KeyError) as err:
            errors.append(f"{label} pad D: {err}")
        for slot, old in prior.items():
            if slot not in replace:
                if slot not in actual or signature(old, {"Start","End"}) != signature(actual[slot], {"Start","End"}):
                    errors.append(f"{label} pad {chr(65+slot)}: bestaande cue gewijzigd of verdwenen")
                else:
                    kept += 1
        for slot, target in expected.items():
            new_mark = actual.get(slot)
            # Original loops may intentionally be kept as found.
            expect_point = slot not in prior or slot in replace
            if (new_mark is None or abs(seconds(new_mark["Start"])-target) > tolerance
                    or (expect_point and new_mark.get("Type") != "0")):
                observed = new_mark.get("Start") if new_mark else "ontbreekt"
                errors.append(f"{label} pad {chr(65+slot)}: verwacht {target:.3f}s, aangetroffen {observed}")
            else:
                checked += 1
        for slot in actual.keys() - (prior.keys() | expected.keys()):
            errors.append(f"{label} pad {chr(65+slot)}: onverwacht toegevoegd")
    if errors:
        raise ValueError("\n".join(errors))
    return (f"{len(tracks)} geplande tracks, {len(old_by_id)} unieke playlisttracks, "
            f"{len(matched)} geëxporteerde collectietracks gecontroleerd, "
            f"{checked} geplande posities bevestigd, {kept} bestaande pads behouden, "
            f"{memory_count} memory-markers en {grid_count} tempoankers behouden, "
            f"{missing_grid} tracks zonder geëxporteerd grid")

def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=SCHEMA, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("before", type=Path, help="Referentie-export, vóór plaatsing")
    parser.add_argument("after", type=Path, help="Nieuwe export vanuit de bewerkte bibliotheek")
    parser.add_argument("plan", type=Path, help="JSON-plan met identiteiten en tijden")
    parser.add_argument("--tolerance", type=float, default=.03, help="Toegestane tijdafwijking in seconden (standaard 0.03)")
    args=parser.parse_args()
    try:
        print(compare(args.before, args.after, json.loads(args.plan.read_text(encoding="utf-8-sig")), args.tolerance))
    except (OSError, ET.ParseError, KeyError, TypeError, ValueError, InvalidOperation, AttributeError) as err:
        print(f"Controle mislukt: {err}", file=sys.stderr)
        return 1
    return 0
if __name__ == "__main__":
    sys.exit(main())
