import uuid
from typing import Iterator, Iterable
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from argparse import ArgumentParser
from multiprocessing import Pool, JoinableQueue

from pictilities import Logger

def func(queue: JoinableQueue, output: Path):
    while True:
        images = queue.get()

        fname = uuid.uuid4().hex
        dest = (output
                .joinpath(fname)
                .with_suffix('.zip'))
        Logger.info('%s (N=%d)', dest, len(images))

        with ZipFile(dest, 'w', compression=ZIP_DEFLATED) as fp:
            for i in images:
                arcname = Path(fname, i.name)
                fp.write(i, arcname=arcname)

        queue.task_done()

def walk(root: Path) -> Iterator[Path]:
    extensions = {
        '.nef',
        '.jpg',
    }

    for p in root.iterdir():
        if not p.is_dir():
            ftype = p.suffix.lower()
            if ftype in extensions:
                yield p
        else:
            yield from walk(p)

def chunk(paths: Iterable[Path], gb_limit: int) -> Iterator[Path]:
    lhs = 0
    window = []

    for p in paths:
        size = p.stat().st_size
        if window and lhs + size > gb_limit:
            yield window.copy()
            window.clear()
            lhs = 0
        lhs += size
        window.append(p)

    if window:
        yield window

if __name__ == '__main__':
    arguments = ArgumentParser()
    arguments.add_argument('--images', type=Path)
    arguments.add_argument('--output', type=Path)
    arguments.add_argument('--gb-limit', type=int)
    arguments.add_argument('--workers', type=int)
    args = arguments.parse_args()

    queue = JoinableQueue()
    initargs = (
        queue,
        args.output,
    )

    with Pool(args.workers, func, initargs):
        gb_limit = args.gb_limit * (2 ** 30)
        for p in chunk(walk(args.images), gb_limit):
            queue.put(p)
        queue.join()
