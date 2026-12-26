# Picture management assistant

Pulls images from a memory card into a date-oriented file naming
structure. Interaction should happen using the bash script.

## Apple Photos

```bash
sqlite3 $HOME/Pictures/"Photos Library.photoslibrary"/database/Photos.sqlite
sqlite> PRAGMA table_info(ZASSET);
```

## Requires

Python dependencies are managed with [uv](https://docs.astral.sh/uv/):
`uv sync`, then run scripts with `uv run`, for example
`uv run mac-photos-rm.py --dry-run`.

* [uuid](https://man7.org/linux/man-pages/man3/uuid.3.html)
* [ExifTool](https://exiftool.org)
