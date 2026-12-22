#!/usr/bin/env python3
"""Verify and join the 5 r1910 parts using Python 3.9+. No internet connection needed."""
import hashlib
from pathlib import Path
import argparse
import zipfile

PARTS = [
    [
        "SYSU-Axis-R19.10.zip.001",
        268435456,
        "043d00bee78355843f34d9a155837fa96e18d3f87cd013862697734f0da3c5b2"
    ],
    [
        "SYSU-Axis-R19.10.zip.002",
        268435456,
        "fae805132da20908012f87ff564b34fef72083b97592f93ca605f8834b5f5815"
    ],
    [
        "SYSU-Axis-R19.10.zip.003",
        268435456,
        "d6c27cc96e2f8d73e314c70e3264c073b40d2db35d799c6433784e8160d2c80d"
    ],
    [
        "SYSU-Axis-R19.10.zip.004",
        268435456,
        "550239c96b918546c36258618670bf9c849a1b08ec2ec633baec96d778d47cb4"
    ],
    [
        "SYSU-Axis-R19.10.zip.005",
        182279759,
        "1dd9aa4450e7ea10fff406150d492c3a872c4fbc45b1b5e605099e3cedc9ebaa"
    ]
]
TARGET = 'SYSU-Axis-R19.10.zip'
SHA256 = '9c9f569786e73e38bab2a93683b0cfac5787f954946c78e129945e5bc4d1889b'


def join(folder, dest):
    folder = folder.resolve()
    dest = dest.resolve()
    if dest.exists():
        raise FileExistsError(dest)
    for name, size, _ in PARTS:
        f = folder / name
        if not f.is_file() or f.stat().st_size != size:
            raise ValueError(f'Missing or incomplete part: {name}')
    h = hashlib.sha256()
    pending = dest.with_name(dest.name + '.joining')
    with pending.open('xb') as out:
        try:
            for name, size, expected in PARTS:
                segment = hashlib.sha256()
                with (folder / name).open('rb') as src:
                    while chunk := src.read(2**20):
                        segment.update(chunk)
                        h.update(chunk)
                        out.write(chunk)
                if segment.hexdigest() != expected:
                    raise ValueError(f'Corrupt part: {name}')
                print('OK', name)
            if h.hexdigest() != SHA256:
                raise ValueError('Full archive hash does not match')
        except BaseException:
            out.close()
            pending.unlink(missing_ok=True)
            raise
    with zipfile.ZipFile(pending) as z:
        if len(z.infolist()) != 12:
            raise ValueError('Unexpected archive contents')
    if dest.exists():
        raise FileExistsError(dest)
    pending.rename(dest)
    print('Verified', dest, SHA256)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, nargs='?', default=Path(__file__).resolve().parent)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    join(args.folder, args.output or args.folder / TARGET)
