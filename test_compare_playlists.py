import csv
import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from compare_playlists import Track, compare, main, read_playlist


class PlaylistComparisonTests(unittest.TestCase):
    def test_ids_match_across_label_differences(self):
        track_id = "0000000000000000000001"
        left = [Track(2, "First Draft", "Paper Harbor", track_id)]
        right = [Track(2, "First Draft (Radio Edit)", "Paper Harbor", track_id)]
        self.assertEqual([row[2] for row in compare(left, right)], ["matched_id"] * 2)

    def test_text_matching_preserves_recording_labels(self):
        left = [Track(2, "Café\u00a0 Lights", "Paper Harbor", "")]
        right = [
            Track(2, "CAFE\u0301 LIGHTS", "paper harbor", ""),
            Track(3, "Café Lights (Live)", "Paper Harbor", ""),
        ]
        self.assertEqual(
            [row[2] for row in compare(left, right)],
            ["matched_title_artist", "matched_title_artist", "unique"],
        )

    def test_conflicting_ids_are_ambiguous(self):
        left = [
            Track(2, "First Draft", "Paper Harbor", "0000000000000000000001"),
            Track(3, "First Draft", "Paper Harbor", ""),
        ]
        right = [Track(2, "First Draft", "Paper Harbor", "0000000000000000000002")]
        self.assertEqual([row[2] for row in compare(left, right)], ["ambiguous"] * 3)

    def test_spotify_url_and_export_headers(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "playlist.csv"
            path.write_text(
                "Track Name,Artist Name(s),Track URI\n"
                "First Draft,Paper Harbor,https://open.spotify.com/track/0000000000000000000001?si=x\n",
                encoding="utf-8-sig",
            )
            self.assertEqual(read_playlist(path)[0].spotify_id, "0000000000000000000001")

    def test_bad_row_identifies_line_without_creating_output(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "bad.csv"
            out = Path(root) / "report.csv"
            path.write_text("title,artist\nFirst Draft\n", encoding="utf-8")
            errors = io.StringIO()
            with redirect_stderr(errors):
                self.assertEqual(main([str(path), str(path), "--output", str(out)]), 1)
            self.assertIn("bad.csv, line 2", errors.getvalue())
            self.assertFalse(out.exists())

    def test_examples_and_existing_report(self):
        here = Path(__file__).parent
        inputs = [str(here / "example-left.csv"), str(here / "example-right.csv")]
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(inputs), 0)
        statuses = {row["status"] for row in csv.DictReader(io.StringIO(output.getvalue()))}
        self.assertEqual(statuses, {"matched_id", "matched_title_artist", "ambiguous", "unique"})
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "report.csv"
            path.write_text("keep", encoding="utf-8")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main([*inputs, "--output", str(path)]), 1)
            self.assertEqual(path.read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
