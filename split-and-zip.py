import uuid
import functools as ft
from typing import Iterator, Iterable
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
from argparse import ArgumentParser
from dataclasses import dataclass
from multiprocessing import Pool

from pictilities import Logger

#
#
#
class ArchiveNamer:
    def __init__(self, root: Path):
        self.root = root

    def __next__(self) -> str:
        return uuid.uuid4().hex

    def to_path(self) -> Path:
        return (self
                .root
                .joinpath(next(self))
                .with_suffix('.zip'))

class ArchiveManager:
    _central_directory_entry = 46
    _eocd_record = 22
    _local_header = 30
    _zip64_eocd_locator = 20
    _zip64_eocd_record = 56
    _zip64_extra_field = 20

    def __init__(self, namer: ArchiveNamer, byte_limit: float, root: Path):
        self.namer = namer
        self.byte_limit = byte_limit
        self.root = root
        self.overhead = (self._eocd_record +
                         self._zip64_eocd_record +
                         self._zip64_eocd_locator)
        self.prefix_len = len(f'{next(self.namer)}/')

    def size(self, path: Path) -> int:
        name = self.prefix_len + len(str(member_name(self.root, path)).encode())
        member = (2 *
                  (name + self._zip64_extra_field) +
                  self._local_header +
                  self._central_directory_entry)

        stat = path.stat()
        bytes_ = stat.st_size + member
        if bytes_ + self.overhead > self.byte_limit:
            raise OverflowError(f'{path} too large: {bytes_}')

        return bytes_

@dataclass
class Task:
    root: Path
    images: list[Path]
    output: Path

#
#
#
def member_name(root: Path, path: Path) -> Path:
    """Name a file is stored under inside its archive: its path relative to --images."""
    return path.relative_to(root)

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


def chunk(
        paths: Iterable[Path],
        archiver: ArchiveManager,
) -> Iterator[list[Path]]:
    lhs = archiver.overhead
    window = []

    for p in paths:
        size = archiver.size(p)
        if window and lhs + size > archiver.byte_limit:
            yield window.copy()
            window.clear()
            lhs = archiver.overhead
        lhs += size
        window.append(p)

    if window:
        yield window

def tasks(chunks: Iterable[list[Path]], namer: ArchiveNamer, root: Path) -> Iterator[Task]:
    for c in chunks:
        yield Task(root, c, namer.to_path()) # do not lift!

def func(task: Task):
    Logger.info('%s (N=%d)', task.output, len(task.images))

    with ZipFile(task.output, 'w', compression=ZIP_STORED) as fp:
        for i in task.images:
            arcname = Path(task.output.stem, member_name(task.root, i))
            fp.write(i, arcname=arcname)

if __name__ == '__main__':
    arguments = ArgumentParser()
    arguments.add_argument('--images', type=Path)
    arguments.add_argument('--output', type=Path)
    arguments.add_argument('--gb-limit', type=float)
    arguments.add_argument('--workers', type=int)
    args = arguments.parse_args()

    with Pool(args.workers) as pool:
        namer = ArchiveNamer(args.output)

        byte_limit = args.gb_limit * 1e9
        archiver = ArchiveManager(namer, byte_limit, args.images)

        iterable = walk(args.images)
        iterable = chunk(iterable, archiver)
        iterable = tasks(iterable, namer, args.images)

        for _ in pool.imap_unordered(func, iterable):
            pass
