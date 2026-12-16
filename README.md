# Playlist CSV Compare

Compare two playlist exports and see which tracks are shared, unique, or ambiguous. The tool reads local CSV files and requires no account or Python packages.

## Run

Use Python 3.10 or later.

```sh
python compare_playlists.py example-left.csv example-right.csv --output comparison.csv
```

The examples use fictional tracks and IDs. Your CSVs need a title column (`title`, `track`, or `track name`) and an artist column (`artist`, `artists`, `artist name`, or `artist name(s)`). An optional track ID or URI column gives a stronger match.

Each input row gets a result. `matched_id` means the lists share a Spotify track ID. `matched_title_artist` means the title and artist match after normalizing case and whitespace. `ambiguous` flags the same title and artist with conflicting IDs, and `unique` means the other list has no matching ID or title and artist. A live version or remix can have a distinct title, and the comparison keeps those labels.

Omit `--output` to print the report. If the output file already exists, the command leaves it alone.

## Test

```sh
python -m unittest -v
```
