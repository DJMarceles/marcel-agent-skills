"""Read a rekordbox collection XML once; resolve a playlist and its ordered entries."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET
import unicodedata
from collections import defaultdict


def collection_playlist(path, selector):
    root = ET.parse(path).getroot()
    tracks = {}
    for track in root.findall("COLLECTION/TRACK"):
        key = track.attrib["TrackID"]
        if key in tracks:
            raise ValueError(f"Dubbele TrackID in de collectie: {key}")
        tracks[key] = track
    candidates = []
    def walk(parent, ancestors):
        for node in parent.findall("NODE"):
            names = ancestors + [node.get("Name", "")]
            if node.get("Type") == "1":
                candidates.append((names, node))
            else:
                walk(node, names)
    top = root.find("PLAYLISTS")
    if top is None:
        raise ValueError("PLAYLISTS ontbreekt in de XML.")
    walk(top, [])
    matches = [(names, node) for names, node in candidates if names[-1] == selector or "/".join(names) == selector]
    if len(matches) != 1:
        raise ValueError(f"{len(matches)} playlists met naam/pad {selector!r}. Gebruik het unieke volledige XML-pad inclusief hoofdmap.")
    names, node = matches[0]
    keys = [r.attrib["Key"] for r in node.findall("TRACK")]
    key_type = node.get("KeyType","0")
    if key_type == "0":
        ids = keys
    elif key_type == "1":
        by_location = defaultdict(list)
        for key, t in tracks.items():
            if t.get("Location"):
                by_location[location_key(t.attrib["Location"])].append(key)
        ids=[]
        for key in keys:
            matches=by_location[location_key(key)]
            if len(matches) != 1:
                raise ValueError(f"{len(matches)} collectie-items bij een locatieverwijzing in deze playlist.")
            ids.append(matches[0])
    else:
        raise ValueError(f"Onbekend playlist-KeyType: {key_type}")
    if not ids or any(i not in tracks for i in ids) or int(node.get("Entries", len(ids))) != len(ids):
        raise ValueError("Lege of onvolledige playlist in de collectie-XML.")
    return names, [tracks[i] for i in ids], tracks


def playlist(path, selector):
    names, rows, _ = collection_playlist(path, selector)
    return names, rows


def location_key(uri):
    loc=urlsplit(uri)
    host=loc.netloc.casefold()
    if not loc.scheme:
        return ("file","",unicodedata.normalize("NFC",uri))
    if loc.scheme.casefold()=="file" and host=="localhost":
        host=""
    return (loc.scheme.casefold(),host,unicodedata.normalize("NFC",unquote(loc.path)))


def audio_path(track):
    loc = urlsplit(track.attrib["Location"])
    if loc.scheme.lower() != "file" or loc.netloc.lower() not in ("", "localhost"):
        raise ValueError(f"Geen lokale file-URL voor TrackID {track.attrib['TrackID']}.")
    path = unquote(loc.path)
    if len(path) >= 3 and path[0] == "/" and path[2] == ":":
        path = path[1:]
    return Path(path)
