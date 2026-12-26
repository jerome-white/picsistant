from pathlib import Path
from argparse import ArgumentParser

import osxphotos

from pictilities import Logger

def deleted(db):
    for p in db.photos(intrash=True):
        if p.ismissing:
            Logger.warning(f'{p.uuid}: not downloaded from iCloud; skipping')
        yield p

def locate(photos):
    for p in photos:
        for i in (p.path, p.path_raw, p.path_live_photo):
            if i is not None:
                yield Path(i)

if __name__ == '__main__':
    arguments = ArgumentParser()
    arguments.add_argument('--photos-db')
    arguments.add_argument('--dry-run', action='store_true')
    args = arguments.parse_args()

    db = osxphotos.PhotosDB(dbfile=args.photos_db)
    for path in locate(deleted(db)):
        Logger.info(path)
        if not args.dry_run:
            path.unlink(missing_ok=True)
