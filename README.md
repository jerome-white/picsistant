# Picture management assistant

Pulls images from a memory card into a date-oriented file naming
structure. Interaction should happen using the bash script.

## Apple Photos

```bash
sqlite3 $HOME/Pictures/"Photos Library.photoslibrary"/database/Photos.sqlite
sqlite> PRAGMA table_info(ZASSET);
```

## Requires

* [uuid](https://man7.org/linux/man-pages/man3/uuid.3.html)
* [ExifTool](https://exiftool.org)
* [osxphotos](https://github.com/RhetTbull/osxphotos) (`mac-photos-rm.py`)
