"""Write an original, seamless OpenGL tangent-space normal for fired clay.

Run with Blender's Python (NumPy only). No source photographs enter the map.
The image samples a square 0.36 m patch, with heights expressed in metres.
"""

from pathlib import Path
from struct import pack
from zlib import compress, crc32

import numpy as np


def tileable_noise(rng, size, scale):
    coarse = rng.normal(0.0, 1.0, (scale, scale))
    t = np.arange(size) * scale / size
    cell = t.astype(int)
    end = (cell + 1) % scale
    blend = t % 1
    blend = (blend * blend * (3 - 2 * blend))[:, None]
    a = coarse[cell[:, None], cell] * (1 - blend.T) + coarse[cell[:, None], end] * blend.T
    b = coarse[end[:, None], cell] * (1 - blend.T) + coarse[end[:, None], end] * blend.T
    return a * (1 - blend) + b * blend


def png_chunk(tag, data):
    return pack("!I", len(data)) + tag + data + pack("!I", crc32(tag + data))


def main():
    size = 512
    metres = 0.36
    rng = np.random.default_rng(386371359)
    undulation = tileable_noise(rng, size, 9) * 0.00051
    flakes = tileable_noise(rng, size, 48) * 0.00012
    grit = tileable_noise(rng, size, 113) * 0.000045
    pits = np.minimum(0, tileable_noise(rng, size, 65) + 0.69) ** 2 * 0.00037
    height = undulation + flakes + grit - pits
    delta = 2 * metres / size
    slope_u = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) / delta
    slope_v = (np.roll(height, 1, axis=0) - np.roll(height, -1, axis=0)) / delta
    normals = np.stack((-slope_u, -slope_v, np.ones_like(height)), axis=-1)
    normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
    pixels = np.rint((normals * 0.5 + 0.5) * 255).clip(0, 255).astype(np.uint8)
    data = b"".join(b"\0" + row.tobytes() for row in pixels)
    target = Path(__file__).resolve().parent / "贴图" / "fired_clay_normal.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", pack("!2I5B", size, size, 8, 2, 0, 0, 0))
        + png_chunk(b"IDAT", compress(data, 9))
        + png_chunk(b"IEND", b"")
    )


if __name__ == "__main__":
    main()
