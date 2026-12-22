#!/usr/bin/env python3
"""Verify and join the 4 r191 parts using Python 3.9+. No internet connection needed."""
import hashlib
from pathlib import Path
import argparse
import zipfile

PARTS = [
    [
        "SYSU-Axis-R19.1-public.zip.001",
        268435456,
        "0f126d678f9f9b70a41f2d2d180859bf88688a313882bc125ed720ba3b7babc3"
    ],
    [
        "SYSU-Axis-R19.1-public.zip.002",
        268435456,
        "bfc489762a0e030ca6dbd0d702db7e93f23d016805d6f5eca1d9aab16688e8d1"
    ],
    [
        "SYSU-Axis-R19.1-public.zip.003",
        268435456,
        "624e1aed98b54454f1b82161042607d47280b2340d0b9fad3664d2e572d0285c"
    ],
    [
        "SYSU-Axis-R19.1-public.zip.004",
        197298036,
        "f9fa26dbd7745f79896fcf35d37e631ef6b1337f72c2126894f7afb1dabbc650"
    ]
]
TARGET = 'SYSU-Axis-R19.1-public.zip'
SHA256 = '5d6c22998619c718f1d335ebb9d2c8d9caba862176426679aef8acbe6043a1a2'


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
        if len(z.infolist()) != 89:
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
