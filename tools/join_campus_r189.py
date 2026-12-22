#!/usr/bin/env python3
"""Verify and join all 17 R18.9 parts with Python 3.9+. Does not contact the network."""
import hashlib
from pathlib import Path
import argparse
import zipfile

PARTS = [
    [
        "SYSU-South-R18.9.zip.001",
        268435456,
        "7ddbe2f4bcd24f026dcf5d282b2c91abfe497ee1f40981f57f9fa0a3307fb5c4"
    ],
    [
        "SYSU-South-R18.9.zip.002",
        268435456,
        "7954456d74a9855b5983dd945cf33215c9127b665aad3195a47bff84fdf16a96"
    ],
    [
        "SYSU-South-R18.9.zip.003",
        268435456,
        "440b282b4f5b8eeb3d5687b19e3e42bfcdc2c7449d9718d0a2e5d4b3accb2fc5"
    ],
    [
        "SYSU-South-R18.9.zip.004",
        268435456,
        "841591b343d3a28dc8fe6b75f81c78a02b4df108e591f5e702e91f3c4c6e9e7c"
    ],
    [
        "SYSU-South-R18.9.zip.005",
        268435456,
        "b3db2ca1671e327c6e9fda4eb14f289a3f1b8edb7f9a7c50ccb791c94d0413a6"
    ],
    [
        "SYSU-South-R18.9.zip.006",
        268435456,
        "6b6e5ff6302d63331b3155758702e70493bfb5e788a82456dd417e9dcdf59ee3"
    ],
    [
        "SYSU-South-R18.9.zip.007",
        268435456,
        "79ce5e9748e0f36eea6563d741b440fedeae71b702bf93aef089c087726b7fac"
    ],
    [
        "SYSU-South-R18.9.zip.008",
        268435456,
        "2afe13d20b27162fc03e660fd27ec2fc92266d2f4506b4e1ab181b710e2ab4c3"
    ],
    [
        "SYSU-South-R18.9.zip.009",
        268435456,
        "619cc871f310a4c142ba13a67cd4face9c10c0bc68cff29733474e8348b1f6f2"
    ],
    [
        "SYSU-South-R18.9.zip.010",
        268435456,
        "9a7c05cd0b4f23a5077a22591eaed2dc2878d57a5666404908f4758306894f2c"
    ],
    [
        "SYSU-South-R18.9.zip.011",
        268435456,
        "e445db9739f9f97e277690183d06800cd2a9be599cf5206f564c00d1713b586d"
    ],
    [
        "SYSU-South-R18.9.zip.012",
        268435456,
        "e210f39b09817873ff20aa2c66777995f7d8d6751a8656f740cb820d3d151a22"
    ],
    [
        "SYSU-South-R18.9.zip.013",
        268435456,
        "8cba6e79fb0f88590aa70d591354deb05afa971710dec5b84cfc889bf0cfb85d"
    ],
    [
        "SYSU-South-R18.9.zip.014",
        268435456,
        "ee15684a0001abc122b3bae3421014d583b3299dd81a783aa440308055e3e8a8"
    ],
    [
        "SYSU-South-R18.9.zip.015",
        268435456,
        "0630eafe70b6589c706819635a7120aa0cc6db6f488fed6b0e833166a08ff7bf"
    ],
    [
        "SYSU-South-R18.9.zip.016",
        268435456,
        "2b60e84146b2dd3076eb31d956e78c7d69246d428ca60ffb772082a322614089"
    ],
    [
        "SYSU-South-R18.9.zip.017",
        254438829,
        "3c35e9e6839392c198866cbfb6832a6f1eced68a4390954f2d018bc9db87b0aa"
    ]
]
TARGET = 'SYSU-South-R18.9.zip'
SHA256 = 'f5f179e87055dacc166718411db6ca417ea112bd8aa3a457bd7df4c1a2a4de67'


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
        if len(z.infolist()) != 865:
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
