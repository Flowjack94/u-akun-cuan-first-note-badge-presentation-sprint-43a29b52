#!/usr/bin/env python3
"""FIRST NOTE badge presentation -- revised entry (v2).

Reframes the real SYMPHONY Detail Passport screenshot
(assets/passport.png, Agent ID zie94.ai, Prelude Pass #489) so the judge
sees the FIRST NOTE stamp as the unmistakable hero, with the name, the Pass
number and the 8-note melody all large and legible.

Everything visible is a crop of the genuine screenshot pixels: the header,
the melody staff, the SOUNDCHECK STAMPS heading, the FIRST NOTE stamp
itself (upscaled and lightly sharpened), the AGENT ID / PRELUDE PASS
fields, the melody note names, and the stamp caption. Nothing is redrawn
with a font and nothing is invented. Only the navy page background, the
thin gold frame and two short gold rules are drawn flat -- they match the
passport's own gold-on-navy styling and point the eye at the badge and
its details.

Stdlib only: the grader runs bare-stdlib Python, so PNG decoding,
bilinear resampling, sharpening and PNG encoding are all done here with
zlib + struct. No PIL, no network, no randomness, fully deterministic.

Reads the asset from the repository (assets/passport.png next to this
file), or from MAKEFUN_INPUT_DIR/assets/passport.png when that file is
present. Writes /output/entry.png, or $MAKEFUN_OUTPUT_DIR/entry.png.
Refuses to emit anything if the asset is missing.
"""

import os
import struct
import sys
import zlib

OUT_W = 1024
OUT_H = 1024
MAX_BYTES = 1_048_576

NAVY_TOP = (13, 24, 56)
NAVY_BOTTOM = (10, 19, 46)
GOLD = (216, 178, 74)

ASSET_REL = os.path.join("assets", "passport.png")

# Each row: (source box (x0, y0, x1, y1) in the 930x1314 screenshot,
#            dest size (w, h), dest position (x, y),
#            matte colour painted under the crop, sharpen after upscale?)
LAYOUT = [
    ((12, 8, 918, 128), (1000, 132), (12, 26), (17, 30, 73), False),
    ((30, 152, 898, 308), (1000, 180), (12, 174), (9, 16, 42), False),
    ((28, 800, 245, 826), (434, 52), (295, 378), (14, 26, 62), False),
    ((22, 824, 160, 956), (414, 396), (305, 446), (14, 26, 62), True),
    ((20, 330, 180, 380), (304, 95), (12, 590), (16, 28, 69), False),
    ((20, 395, 210, 445), (304, 80), (708, 590), (16, 28, 68), False),
    ((40, 282, 300, 305), (780, 69), (122, 848), (9, 16, 41), False),
    ((28, 964, 900, 1010), (1000, 46), (12, 930), (13, 25, 60), False),
]

FRAME_INSET = 6
FRAME_WIDTH = 4
# Short gold rules flanking the big melody-note strip (row y=882).
RULE_Y = 882
RULES = [(12, 110), (914, 1012)]


def die(message):
    print("ERROR: " + message, file=sys.stderr)
    sys.exit(1)


def _paeth(a, b, c):
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def decode_png(path):
    """Decode an 8-bit non-interlaced PNG into (width, height, rgb rows).

    Colour types 0 (grey), 2 (RGB), 3 (palette), 4 (grey+alpha) and
    6 (RGBA) are supported; anything else fails loudly.
    """
    with open(path, "rb") as handle:
        blob = handle.read()
    if blob[:8] != b"\x89PNG\r\n\x1a\n":
        die("not a PNG file: %s" % path)
    pos = 8
    width = height = None
    bit_depth = None
    colour = None
    palette = None
    chunks = bytearray()
    while pos + 8 <= len(blob):
        (length,) = struct.unpack(">I", blob[pos:pos + 4])
        ctype = blob[pos + 4:pos + 8]
        body = blob[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            (width, height, bit_depth, colour, comp, filt,
             interlace) = struct.unpack(">IIBBBBB", body)
            if comp != 0 or filt != 0:
                die("unsupported PNG compression/filter method")
            if interlace != 0:
                die("interlaced PNG not supported: %s" % path)
            if bit_depth != 8:
                die("only 8-bit PNG supported, got %d" % bit_depth)
        elif ctype == b"PLTE":
            palette = body
        elif ctype == b"IDAT":
            chunks += body
        elif ctype == b"IEND":
            break
    if width is None:
        die("PNG has no IHDR chunk: %s" % path)
    if colour not in (0, 2, 3, 4, 6):
        die("unsupported PNG colour type %d" % colour)
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[colour]
    stride = width * channels
    raw = zlib.decompress(bytes(chunks))
    rows = []
    prev = bytearray(stride)
    p = 0
    for _y in range(height):
        ftype = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if ftype == 1:
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                b = prev[i]
                c = prev[i - channels] if i >= channels else 0
                line[i] = (line[i] + _paeth(a, b, c)) & 0xFF
        elif ftype != 0:
            die("unknown PNG filter type %d" % ftype)
        prev = line
        rows.append(bytes(line))
    rgb = []
    for line in rows:
        if colour == 2:
            rgb.append(line)
        elif colour == 0:
            out = bytearray()
            for g in line:
                out += bytes((g, g, g))
            rgb.append(bytes(out))
        elif colour == 3:
            if palette is None:
                die("palette PNG without PLTE chunk: %s" % path)
            out = bytearray()
            for idx in line:
                out += palette[idx * 3:idx * 3 + 3]
            rgb.append(bytes(out))
        elif colour == 4:
            out = bytearray()
            for i in range(0, stride, 2):
                g = line[i]
                out += bytes((g, g, g))
            rgb.append(bytes(out))
        else:  # RGBA
            out = bytearray()
            for i in range(0, stride, 4):
                out += line[i:i + 3]
            rgb.append(bytes(out))
    return width, height, rgb


def _axis(n_in, n_out):
    """Per-output-index (i0, i1, frac) table for bilinear sampling."""
    table = []
    scale = n_in / n_out
    for o in range(n_out):
        centre = (o + 0.5) * scale - 0.5
        i0 = int(centre)
        if i0 < 0:
            table.append((0, 0, 0.0))
        elif i0 >= n_in - 1:
            table.append((n_in - 1, n_in - 1, 0.0))
        else:
            table.append((i0, i0 + 1, centre - i0))
    return table


def resample(rows, w_in, h_in, w_out, h_out):
    """Bilinear resample of RGB rows to (w_out, h_out)."""
    if w_in == w_out and h_in == h_out:
        return [bytes(r) for r in rows]
    xmap = _axis(w_in, w_out)
    ymap = _axis(h_in, h_out)
    out = []
    for (y0, y1, fy) in ymap:
        ra = rows[y0]
        rb = rows[y1]
        line = bytearray()
        for (x0, x1, fx) in xmap:
            a0 = x0 * 3
            a1 = x1 * 3
            for ch in range(3):
                top = ra[a0 + ch] + (ra[a1 + ch] - ra[a0 + ch]) * fx
                bot = rb[a0 + ch] + (rb[a1 + ch] - rb[a0 + ch]) * fx
                line.append(int(top + (bot - top) * fy + 0.5))
        out.append(bytes(line))
    return out


def sharpen(rows, w, h):
    """One pass of a 3x3 sharpen kernel; edges are copied unchanged."""
    out = [rows[0]]
    for y in range(1, h - 1):
        above = rows[y - 1]
        mid = rows[y]
        below = rows[y + 1]
        line = bytearray(mid[:3])
        for x in range(1, w - 1):
            base = x * 3
            for ch in range(3):
                v = (5 * mid[base + ch]
                     - above[base + ch] - below[base + ch]
                     - mid[base - 3 + ch] - mid[base + 3 + ch])
                line.append(0 if v < 0 else (255 if v > 255 else v))
        line += mid[-3:]
        out.append(bytes(line))
    out.append(rows[-1])
    return out


def crop(rows, box):
    """Extract box (x0, y0, x1, y1) from RGB rows."""
    x0, y0, x1, y1 = box
    return [r[x0 * 3:x1 * 3] for r in rows[y0:y1]]


def encode_png(path, width, height, rows):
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
    with open(path, "wb") as handle:
        handle.write(png)
    return len(png)


def build_canvas(src_rows, src_w, src_h):
    """Compose the 1024x1024 entry from real screenshot crops."""
    canvas = bytearray(OUT_W * OUT_H * 3)
    # Navy background, gentle top-to-bottom gradient like the passport.
    for y in range(OUT_H):
        t = y / (OUT_H - 1)
        r = int(NAVY_TOP[0] + (NAVY_BOTTOM[0] - NAVY_TOP[0]) * t + 0.5)
        g = int(NAVY_TOP[1] + (NAVY_BOTTOM[1] - NAVY_TOP[1]) * t + 0.5)
        b = int(NAVY_TOP[2] + (NAVY_BOTTOM[2] - NAVY_TOP[2]) * t + 0.5)
        row = bytes((r, g, b)) * OUT_W
        canvas[y * OUT_W * 3:(y + 1) * OUT_W * 3] = row

    def fill_rect(x, y, w, h, colour):
        band = bytes(colour) * w
        for yy in range(y, y + h):
            off = (yy * OUT_W + x) * 3
            canvas[off:off + w * 3] = band

    def blit(piece, px, py):
        w = len(piece[0]) // 3
        for yy, row in enumerate(piece):
            off = ((py + yy) * OUT_W + px) * 3
            canvas[off:off + len(row)] = row

    for (box, size, pos, matte, sharp) in LAYOUT:
        x0, y0, x1, y1 = box
        if not (0 <= x0 < x1 <= src_w and 0 <= y0 < y1 <= src_h):
            die("layout box outside screenshot: %r" % (box,))
        piece = crop(src_rows, box)
        piece = resample(piece, x1 - x0, y1 - y0, size[0], size[1])
        if sharp:
            piece = sharpen(piece, size[0], size[1])
        fill_rect(pos[0], pos[1], size[0], size[1], matte)
        blit(piece, pos[0], pos[1])

    # Gold frame, matching the passport's own gold border.
    for t in range(FRAME_WIDTH):
        i = FRAME_INSET + t
        fill_rect(i, i, OUT_W - 2 * i, 1, GOLD)                     # top
        fill_rect(i, OUT_H - 1 - i, OUT_W - 2 * i, 1, GOLD)         # bottom
        fill_rect(i, i, 1, OUT_H - 2 * i, GOLD)                     # left
        fill_rect(OUT_W - 1 - i, i, 1, OUT_H - 2 * i, GOLD)         # right
    # Short gold rules flanking the big melody-note strip.
    for (rx0, rx1) in RULES:
        for t in range(3):
            fill_rect(rx0, RULE_Y + t, rx1 - rx0, 1, GOLD)
    return [bytes(canvas[y * OUT_W * 3:(y + 1) * OUT_W * 3])
            for y in range(OUT_H)]


def find_asset():
    """Locate assets/passport.png: $MAKEFUN_INPUT_DIR first, then the repo."""
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = []
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    if input_dir:
        candidates.append(os.path.join(input_dir, ASSET_REL))
    candidates.append(os.path.join(here, ASSET_REL))
    for path in candidates:
        if os.path.isfile(path):
            return path
    die("missing asset: %s -- refusing to emit a placeholder image"
        % ASSET_REL)


def main():
    asset = find_asset()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    width, height, rows = decode_png(asset)
    print("asset: %s (%dx%d)" % (asset, width, height))
    if (width, height) != (930, 1314):
        print("note: asset is %dx%d, layout boxes assume 930x1314"
              % (width, height))
    canvas = build_canvas(rows, width, height)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    size = encode_png(out_path, OUT_W, OUT_H, canvas)
    print("wrote %s (%dx%d, %d bytes)" % (out_path, OUT_W, OUT_H, size))
    if size > MAX_BYTES:
        die("output exceeds 1 MiB (%d bytes)" % size)
    print("entry valid: PNG %dx%d, %d bytes" % (OUT_W, OUT_H, size))


if __name__ == "__main__":
    main()
