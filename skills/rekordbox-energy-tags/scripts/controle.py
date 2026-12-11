"""Vergelijk een Energy-plan, een officiële playlist-TXT en twee collectie-XML-exports."""
import argparse
import codecs
import csv
from collections import Counter, defaultdict
from decimal import Decimal
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from rekordbox_xml import collection_playlist


def norm(s):
    return unicodedata.normalize("NFC",s)


def xml_signature(node):
    # Decimal keeps time equality independent of trailing zeros in equivalent exports.
    return tuple(sorted((k,Decimal(v) if k in {"Start","End","Inizio","Bpm"} else v) for k,v in node.attrib.items()))


def check_collection(before, after):
    removed = before.keys() - after.keys()
    added = after.keys() - before.keys()
    if removed or added:
        raise ValueError(f"TrackID-set van de collectie gewijzigd: {len(removed)} verwijderd {sorted(removed)[:5]}, {len(added)} toegevoegd {sorted(added)[:5]}.")
    mark_count = 0
    tempo_count = 0
    for ident, old in before.items():
        new = after[ident]
        old_marks = Counter(xml_signature(n) for n in old.findall("POSITION_MARK"))
        if old_marks != Counter(xml_signature(n) for n in new.findall("POSITION_MARK")):
            raise ValueError(f"TrackID {ident}: cue of loop gewijzigd in de collectie.")
        old_grid = [xml_signature(n) for n in old.findall("TEMPO")]
        if old_grid != [xml_signature(n) for n in new.findall("TEMPO")]:
            raise ValueError(f"TrackID {ident}: beatgrid gewijzigd in de collectie.")
        old_bpm = old.get("AverageBpm", "").strip()
        new_bpm = new.get("AverageBpm", "").strip()
        if (Decimal(old_bpm) if old_bpm else None) != (Decimal(new_bpm) if new_bpm else None):
            raise ValueError(f"TrackID {ident}: gemiddelde BPM gewijzigd in de collectie.")
        mark_count += sum(old_marks.values())
        tempo_count += len(old_grid)
    return {"collection_track_ids":len(before), "collection_position_marks":mark_count,
            "collection_tempo_nodes":tempo_count}


def read_text(path):
    raw=path.read_bytes()
    if raw.startswith((codecs.BOM_UTF32_BE,codecs.BOM_UTF32_LE)):
        raise ValueError("Onverwachte UTF-32-tekstexport.")
    encoding="utf-16" if raw.startswith((codecs.BOM_UTF16_LE,codecs.BOM_UTF16_BE)) else "utf-8-sig"
    text=raw.decode(encoding)
    if "\0" in text:
        raise ValueError("Onverwachte NUL in TXT. Controleer de exportcodering.")
    records=[r for r in csv.reader(io.StringIO(text,newline=""),delimiter="\t",strict=True) if r and any(r)]
    if not records:
        raise ValueError("Lege tekstexport.")
    return [h.strip().casefold() for h in records[0]], records[1:],hashlib.sha256(raw).hexdigest()


def column(headers, options, required=False):
    found=[i for i,h in enumerate(headers) if h in options]
    if len(found)>1 or (not found and required):
        raise ValueError(f"Kolom ontbreekt of is dubbelzinnig: {sorted(options)}. Gevonden: {headers}")
    return found[0] if found else None


# Rekordbox kan meerdere tags scheiden met komma, puntkomma of schuine streep.
# De slash binnen een score blijft onderdeel van het label; andere, zelfstandige tags blijven toegestaan.
def energy_labels(field):
    value=field.strip()
    if value.startswith("/*") and value.endswith("*/"):
        value=value[2:-2].strip()
    parts=re.split(r"\s*[,;|\t\n]\s*|\s+/\s+|(?<!\d)/(?!\d)",value)
    labels=[]
    for part in parts:
        tag=part.strip().strip("[](){}").strip()
        if re.match(r"(?i)^Energy(?:\s+\d|$)",tag):
            labels.append(tag)
    return labels


def verify(plan, pre, post, txt):
    expected=plan["tracks"]
    if not expected or len(pre)!=len(post) or len(post)!=len(expected):
        raise ValueError("Aantal tracks verschilt tussen plan en exports.")
    headers,rows,digest=read_text(txt)
    if len(rows)!=len(post):
        raise ValueError("Aantal rijen in TXT verschilt van de playlist.")
    title_col=column(headers,{"track title","title","tracktitel","titel"},True)
    artist_col=column(headers,{"artist","artiest"})
    id_col=column(headers,{"track id","trackid"})
    tag_cols=[i for i,h in enumerate(headers) if h in {"my tag","my tags","energy","my tag: energy","my tag (energy)"}]
    if not tag_cols:
        raise ValueError(f"My Tag of een expliciete Energy-kolom ontbreekt in TXT. Kolommen: {headers}")
    identities=defaultdict(set)
    scores={}
    for e in expected:
        title=norm(e["title"])
        artist=norm(e["artist"]) if artist_col is not None else ""
        identities[(title,artist)].add(e["track_id"])
        wanted=e["score"]
        if scores.setdefault(e["track_id"],wanted)!=wanted:
            raise ValueError("Dezelfde TrackID komt in het plan met verschillende scores voor.")
    if id_col is None and any(len(ids)>1 for ids in identities.values()):
        raise ValueError("Meerdere verschillende TrackID’s hebben dezelfde geëxporteerde titel/kunstenaar. Toon Artist of Track ID en exporteer opnieuw.")
    for i,(before,after,e,row) in enumerate(zip(pre,post,expected,rows),1):
        wanted=e["score"]
        if type(wanted) is not int or not 1<=wanted<=10:
            raise ValueError(f"#{i} Energy moet een geheel getal van 1 t/m 10 zijn.")
        if any(before.get(k)!=after.get(k) for k in ("TrackID","Name","Artist")):
            raise ValueError(f"#{i} gewijzigde track-identiteit of playlistpositie.")
        if (e["index"],e["track_id"],norm(e["title"]),norm(e["artist"]))!=(i,after.get("TrackID"),norm(after.attrib["Name"]),norm(after.get("Artist",""))):
            raise ValueError(f"#{i} identiteit uit het plan verschilt van de XML.")
        if (len(row)!=len(headers) or norm(row[title_col])!=norm(e["title"]) or
            (artist_col is not None and norm(row[artist_col])!=norm(e["artist"])) or
            (id_col is not None and row[id_col]!=e["track_id"])):
            raise ValueError(f"#{i} verkeerde tekstexport, volgorde of trackversie.")
        for col in tag_cols:
            if energy_labels(row[col])!=[f"Energy {wanted}/10"]:
                raise ValueError(f"#{i} {e['title']!r}: verwacht uitsluitend Energy {wanted}/10 als energiescore, vond {row[col]!r}.")
    return {"ok":True,"playlist_rows":len(rows),"unique_tracks":len(scores),"position_marks_per_entry_total":sum(len(t.findall("POSITION_MARK")) for t in post),
            "scores":dict(sorted(Counter(r["score"] for r in expected).items())),"txt_sha256":digest}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("before",type=Path)
    parser.add_argument("after",type=Path)
    parser.add_argument("txt",type=Path)
    args=parser.parse_args()
    if args.before.samefile(args.after):
        raise ValueError("Kies twee zelfstandig gemaakte XML-exports.")
    plan=json.loads(args.plan.read_text(encoding="utf-8"))
    selector="/".join(plan["playlist_path"])
    names,pre,old=collection_playlist(args.before,selector)
    names_after,post,new=collection_playlist(args.after,selector)
    if names!=plan["playlist_path"] or names!=names_after:
        raise ValueError("Playlistpad verschilt van de nulmeting.")
    collection_stats=check_collection(old,new)
    result=verify(plan,pre,post,args.txt)
    print(json.dumps({**result,**collection_stats},ensure_ascii=False))


if __name__=="__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, csv.Error, ET.ParseError, ArithmeticError) as err:
        sys.exit(str(err))
