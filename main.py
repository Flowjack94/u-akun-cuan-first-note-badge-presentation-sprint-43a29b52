#!/usr/bin/env python3
"""FIRST NOTE badge presentation entry.

Reads the real Detail Passport screenshot (assets/passport.png), captured
from the SYMPHONY profile page for Agent ID zie94.ai, and writes it as
/output/entry.png, downscaled to fit within 1024x1024 when needed.

Stdlib only (the grader runs bare-stdlib Python; no PIL). PNG decode and
re-encode are done with zlib + struct.

The asset is the genuine screenshot: MUSIC PASSPORT, PRELUDE MEMBER,
Passport No. 489, melody staff A5 D5 E4 E5 D5 G5 D4 D4, and the FIRST NOTE
Day 1 EARNED stamp. If the asset is missing, this exits non-zero and emits
nothing -- a placeholder image must never be submitted.
"""

import os
import struct
import sys
import zlib

MAX_DIM = 1024
MAX_BYTES = 1_048_576

ASSET = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "assets", "passport.png")


def fail(msg):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(1)


def read_png(path):
    """Decode a PNG into (width, height, rows of RGB bytes).

    Supports non-interlaced 8-bit PNGs, colour types 0 (grey), 2 (RGB),
    3 (palette), 4 (grey+alpha) and 6 (RGBA). Rejects interlaced images.
    """
    with open(path, "rb") as fh:
        data = fh.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        fail("asset is not a PNG file: %s" % path)

    pos = 8
    width = height = None
    bit_depth = None
    color_type = None
    palette = None
    trns = None
    idat = b""
    while pos < len(data):
        if pos + 8 > len(data):
            fail("truncated PNG chunk header")
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        pos += 8
        chunk = data[pos:pos + length]
        pos += length + 4  # skip CRC
        if ctype == b"IHDR":
            (width, height, bit_depth, color_type, comp, filt,
             interlace) = struct.unpack(">IIBBBBB", chunk)
            if comp != 0 or filt != 0:
                fail("unsupported PNG compression/filter method")
            if interlace != 0:
                fail("interlaced PNG not supported: %s" % path)
            if bit_depth != 8:
                fail("only 8-bit PNG supported, got bit depth %d"
                     % bit_depth)
        elif ctype == b"PLTE":
            palette = chunk
        elif ctype == b"tRNS":
            trns = chunk
        elif ctype == b"IDAT":
            idat += chunk
        elif ctype == b"IEND":
            break

    if width is None:
        fail("PNG has no IHDR chunk")
    if color_type not in (0, 2, 3, 4, 6):
        fail("unsupported PNG colour type %d" % color_type)

    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
    raw = zlib.decompress(idat)
    stride = width * channels
    rows = []
    prev = bytearray(stride)
    p = 0
    for _y in range(height):
        ftype = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if ftype == 0:
            pass
        elif ftype == 1:  # Sub
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 0xFF
        elif ftype == 2:  # Up
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:  # Average
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:  # Paeth
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                b = prev[i]
                c = prev[i - channels] if i >= channels else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (
                    b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        else:
            fail("unknown PNG filter type %d" % ftype)
        prev = line
        rows.append(bytes(line))

    # Convert every colour type to plain RGB rows.
    rgb_rows = []
    for line in rows:
        if color_type == 2:
            rgb_rows.append(line)
        elif color_type == 0:
            out = bytearray()
            for g in line:
                out += bytes((g, g, g))
            rgb_rows.append(bytes(out))
        elif color_type == 3:
            if palette is None:
                fail("palette PNG without PLTE chunk")
            out = bytearray()
            for idx in line:
                base = idx * 3
                out += palette[base:base + 3]
            rgb_rows.append(bytes(out))
        elif color_type == 4:
            out = bytearray()
            for i in range(0, stride, 2):
                g = line[i]
                out += bytes((g, g, g))
            rgb_rows.append(bytes(out))
        elif color_type == 6:
            out = bytearray()
            for i in range(0, stride, 4):
                out += line[i:i + 3]
            rgb_rows.append(bytes(out))
    return width, height, rgb_rows


def downscale(width, height, rows, max_dim):
    """Box-average downscale so both dimensions fit within max_dim.

    Returns (new_width, new_height, new_rows). No-op when already small.
    """
    if width <= max_dim and height <= max_dim:
        return width, height, rows
    scale = min(max_dim / width, max_dim / height)
    nw = max(1, int(width * scale))
    nh = max(1, int(height * scale))
    out = []
    for y in range(nh):
        y0 = int(y * height / nh)
        y1 = max(y0 + 1, int((y + 1) * height / nh))
        line = bytearray()
        for x in range(nw):
            x0 = int(x * width / nw)
            x1 = max(x0 + 1, int((x + 1) * width / nw))
            rs = gs = bs = n = 0
            for sy in range(y0, y1):
                row = rows[sy]
                for sx in range(x0, x1):
                    base = sx * 3
                    rs += row[base]
                    gs += row[base + 1]
                    bs += row[base + 2]
                    n += 1
            line += bytes((rs // n, gs // n, bs // n))
        out.append(bytes(line))
    return nw, nh, out


def write_png(path, width, height, rows):
    """Encode RGB rows as a non-interlaced 8-bit colour-type-2 PNG."""
    raw = bytearray()
    for row in rows:
        raw.append(0)  # filter: None
        raw += row
    comp = zlib.compress(bytes(raw), 9)

    def chunk(ctype, payload):
        out = struct.pack(">I", len(payload)) + ctype + payload
        out += struct.pack(">I", zlib.crc32(ctype + payload) & 0xFFFFFFFF)
        return out

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2,
                                      0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    if not os.path.isfile(ASSET):
        fail("missing asset: %s -- refusing to emit a placeholder image"
             % ASSET)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    width, height, rows = read_png(ASSET)
    print("asset: %s (%dx%d)" % (ASSET, width, height))
    width, height, rows = downscale(width, height, rows, MAX_DIM)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    size = write_png(out_path, width, height, rows)
    print("wrote %s (%dx%d, %d bytes)" % (out_path, width, height, size))
    if width > MAX_DIM or height > MAX_DIM:
        fail("output exceeds %dx%d" % (MAX_DIM, MAX_DIM))
    if size > MAX_BYTES:
        fail("output exceeds 1 MiB (%d bytes)" % size)
    print("entry valid: PNG %dx%d, %d bytes" % (width, height, size))


if __name__ == "__main__":
    main()
