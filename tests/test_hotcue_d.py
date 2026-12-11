import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET


script = Path(__file__).resolve().parents[1] / "skills/rekordbox-hot-cues/scripts/verify_cues.py"
spec = importlib.util.spec_from_file_location("verify_cues", script)
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)


class FinalDropOffsetTest(unittest.TestCase):
    def check_export(self, d, tempos, duration=160):
        root = ET.fromstring(
            '<DJ_PLAYLISTS><COLLECTION><TRACK TrackID="1" Name="Test Mix" '
            'Location="file://localhost/Music/test.wav"/></COLLECTION><PLAYLISTS>'
            '<NODE Type="0" Name="ROOT"><NODE Type="1" Name="Set"><TRACK Key="1"/>'
            '</NODE></NODE></PLAYLISTS></DJ_PLAYLISTS>'
        )
        track = root.find("./COLLECTION/TRACK")
        track.set("TotalTime", str(duration))
        for start, bpm in tempos:
            ET.SubElement(track, "TEMPO", Inizio=str(start), Bpm=str(bpm), Metro="4/4", Battito="1")
        ET.SubElement(track, "POSITION_MARK", Num="2", Type="0", Start="32")
        plan = {"playlist": ["Set"], "whole_playlist": True,
                "tracks": [{"id": "1", "pads": {"D": d}, "duration_s": duration}]}
        with TemporaryDirectory() as folder:
            before, after = (Path(folder) / name for name in ("before.xml", "after.xml"))
            ET.ElementTree(root).write(before)
            ET.SubElement(track, "POSITION_MARK", Num="3", Type="0", Start=str(d))
            ET.ElementTree(root).write(after)
            verifier.compare(before, after, plan, 0.002)

    def test_constant_tempo(self):
        self.check_export(64.0, [(0, 120)])

    def test_one_beat_early_or_late(self):
        for d in (63.5, 64.5):
            with self.subTest(d=d), self.assertRaises(ValueError):
                self.check_export(d, [(0, 120)])

    def test_tempo_change_after_drop(self):
        # 32 beats at 120 BPM take 16 seconds; the next 32 at 96 BPM take 20.
        self.check_export(68.0, [(0, 120), (48, 96)])

    def test_target_at_or_beyond_track_end(self):
        for duration in (63, 64):
            with self.subTest(duration=duration), self.assertRaises(ValueError):
                self.check_export(64.0, [(0, 120)], duration)


if __name__ == "__main__":
    unittest.main()
