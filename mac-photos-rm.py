import itertools as it
from pathlib import Path
from argparse import ArgumentParser

import osxphotos

from pictilities import Logger

def resolve(photo):
    iterable = (
        photo.path,
        photo.path_raw,
    )

    for i in iterable:
        if i is not None:
            path = Path(i)
            yield path.resolve()

def deleted(db):
    iterable = map(resolve, db.photos(intrash=True))
    yield from it.chain.from_iterable(iterable)

if __name__ == '__main__':
    arguments = ArgumentParser()
    arguments.add_argument('--photos-db')
    arguments.add_argument('--dry-run', action='store_true')
    args = arguments.parse_args()

    db = osxphotos.PhotosDB(dbfile=args.photos_db)
    for path in deleted(db):
        Logger.info(path)
        if not args.dry_run:
            path.unlink(missing_ok=True)
