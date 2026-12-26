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
                yield Path(i).resolve()

def in_use(db, paths):
    # Only photos sharing a stem with a trashed file can share its
    # path; comparing filenames first avoids a disk lookup for every
    # photo in the library
    stems = {x.stem for x in paths}
    candidates = (p for p in db.photos()
                  if Path(p.filename).stem in stems)
    yield from locate(candidates)

if __name__ == '__main__':
    arguments = ArgumentParser()
    arguments.add_argument('--photos-db')
    arguments.add_argument('--dry-run', action='store_true')
    args = arguments.parse_args()

    db = osxphotos.PhotosDB(dbfile=args.photos_db)
    trashed = set(locate(deleted(db)))
    keep = trashed.intersection(in_use(db, trashed))
    for path in sorted(trashed):
        if path in keep:
            Logger.warning(f'{path}: used by a photo not in the trash; skipping')
            continue
        Logger.info(path)
        if not args.dry_run:
            path.unlink(missing_ok=True)
