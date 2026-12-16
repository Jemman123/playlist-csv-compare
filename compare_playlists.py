import argparse
import csv
import re
import sys
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit


TITLE_COLUMNS = {"title", "track", "track name"}
ARTIST_COLUMNS = {"artist", "artists", "artist name", "artist name(s)"}
ID_COLUMNS = {"spotify id", "track id", "uri", "spotify uri", "track uri", "spotify track uri"}
REPORT_COLUMNS = ("playlist", "input_line", "status", "title", "artist", "spotify_id")
TRACK_ID = re.compile(r"[A-Za-z0-9]{22}\Z")


def normalize(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def parse_track_id(value):
    value = value.strip()
    if value.startswith("spotify:track:"):
        value = value.removeprefix("spotify:track:")
    elif value.startswith(("https://open.spotify.com/", "http://open.spotify.com/")):
        parts = urlsplit(value).path.strip("/").split("/")
        value = parts[-1] if len(parts) >= 2 and parts[-2] == "track" else ""
    return value if TRACK_ID.fullmatch(value) else ""


@dataclass(frozen=True)
class Track:
    line: int
    title: str
    artist: str
    spotify_id: str

    @property
    def key(self):
        return normalize(self.title), normalize(self.artist)


def column(headers, aliases, required):
    matches = [header for header in headers if normalize(header) in aliases]
    if len(matches) > 1:
        raise ValueError(f"multiple columns match {', '.join(sorted(aliases))}")
    if not matches and required:
        raise ValueError(f"missing a column named {', '.join(sorted(aliases))}")
    return matches[0] if matches else None


def read_playlist(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        try:
            headers = reader.fieldnames or []
            title_column = column(headers, TITLE_COLUMNS, True)
            artist_column = column(headers, ARTIST_COLUMNS, True)
            id_column = column(headers, ID_COLUMNS, False)
            tracks = []
            for row in reader:
                if None in row or any(value is None for value in row.values()):
                    raise ValueError("row has a different number of fields than the header")
                title, artist = row[title_column].strip(), row[artist_column].strip()
                if not title or not artist:
                    raise ValueError("title and artist must both have values")
                spotify_id = parse_track_id(row[id_column]) if id_column else ""
                tracks.append(Track(reader.line_num, title, artist, spotify_id))
            return tracks
        except (ValueError, csv.Error) as error:
            raise ValueError(f"{path.name}, line {reader.line_num or 1}: {error}") from error


def compare(left, right):
    indexes = []
    for tracks in (left, right):
        by_title_artist = defaultdict(list)
        ids = set()
        for track in tracks:
            by_title_artist[track.key].append(track)
            if track.spotify_id:
                ids.add(track.spotify_id)
        indexes.append((by_title_artist, ids))

    for side, tracks in enumerate((left, right)):
        own_by_text, _ = indexes[side]
        other_by_text, other_ids = indexes[1 - side]
        for track in tracks:
            candidates = other_by_text.get(track.key, [])
            if track.spotify_id and track.spotify_id in other_ids:
                status = "matched_id"
            elif not candidates:
                status = "unique"
            else:
                known_ids = {
                    candidate.spotify_id
                    for candidate in own_by_text[track.key] + candidates
                    if candidate.spotify_id
                }
                status = "ambiguous" if len(known_ids) > 1 else "matched_title_artist"
            yield ("left" if side == 0 else "right", track.line, status, track.title,
                   track.artist, track.spotify_id)


def write_report(stream, rows):
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(REPORT_COLUMNS)
    writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compare two playlist CSV files.")
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    parser.add_argument("--output", type=Path, help="Write a new report instead of using stdout.")
    args = parser.parse_args(argv)

    try:
        left = read_playlist(args.left)
        right = read_playlist(args.right)
        if args.output:
            with args.output.open("x", encoding="utf-8", newline="") as output:
                write_report(output, compare(left, right))
        else:
            write_report(sys.stdout, compare(left, right))
    except (OSError, UnicodeError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
