"""Generuje originální ikonu aplikace (.ico / .png) a sadu 16×16 UI ikon bez externích knihoven."""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parent.parent / "src" / "zpevnik_editor" / "assets"
ICONS_DIR = ASSETS_DIR / "icons"

RGBA = tuple[int, int, int, int]


def _chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def _encode_png(width: int, height: int, pixels: list[list[RGBA]]) -> bytes:
    raw = bytearray()
    for row in pixels:
        raw.append(0)  # filter type 0
        for r, g, b, a in row:
            raw.extend((r, g, b, a))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + _chunk(b"IEND", b"")
    )


def _encode_ico(png_blobs: list[tuple[int, bytes]]) -> bytes:
    count = len(png_blobs)
    header = struct.pack("<HHH", 0, 1, count)
    offset = 6 + 16 * count
    entries = bytearray()
    payload = bytearray()
    for size, blob in png_blobs:
        w = 0 if size >= 256 else size
        h = 0 if size >= 256 else size
        entries.extend(struct.pack("<BBBBHHII", w, h, 0, 0, 1, 32, len(blob), offset))
        payload.extend(blob)
        offset += len(blob)
    return header + bytes(entries) + bytes(payload)


def _blend(dst: RGBA, src: RGBA) -> RGBA:
    sr, sg, sb, sa = src
    if sa <= 0:
        return dst
    if sa >= 255:
        return src
    dr, dg, db, da = dst
    af = sa / 255.0
    inv = 1.0 - af
    oa = sa + da * inv
    if oa <= 0:
        return (0, 0, 0, 0)
    return (
        int(round((sr * af + dr * (da / 255.0) * inv) / (oa / 255.0))),
        int(round((sg * af + dg * (da / 255.0) * inv) / (oa / 255.0))),
        int(round((sb * af + db * (da / 255.0) * inv) / (oa / 255.0))),
        int(round(oa)),
    )


def _dist_segment(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    vx, vy = x2 - x1, y2 - y1
    wx, wy = px - x1, py - y1
    c1 = wx * vx + wy * vy
    if c1 <= 0:
        return math.hypot(px - x1, py - y1)
    c2 = vx * vx + vy * vy
    if c2 <= c1:
        return math.hypot(px - x2, py - y2)
    t = c1 / c2
    return math.hypot(px - (x1 + t * vx), py - (y1 + t * vy))


def _render_app_icon(size: int) -> bytes:
    """Originální ikona: zaoblený modrý zpěvník se zlatým hřbetem a bílou notou."""
    pixels: list[list[RGBA]] = []
    # Supersampling 2x2 pro hladké hrany
    samples = ((0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75))

    for y in range(size):
        row: list[RGBA] = []
        for x in range(size):
            acc_r = acc_g = acc_b = acc_a = 0.0
            for sx, sy in samples:
                u = (x + sx) / size
                v = (y + sy) / size

                # Zaoblený čtverec pozadí
                margin = 0.06
                rad = 0.20
                cx = max(margin + rad, min(1.0 - margin - rad, u))
                cy = max(margin + rad, min(1.0 - margin - rad, v))
                d_bg = math.hypot(u - cx, v - cy) - rad

                col: RGBA = (0, 0, 0, 0)
                if d_bg <= 0:
                    # Gradient shora (#2563eb) dolů (#1e3a8a)
                    t = max(0.0, min(1.0, (v - margin) / (1.0 - 2 * margin)))
                    r = int(37 + (30 - 37) * t)
                    g = int(99 + (58 - 99) * t)
                    b = int(235 + (138 - 235) * t)
                    col = (r, g, b, 255)

                    # Zlatý hřbet zpěvníku vlevo
                    if 0.12 <= u <= 0.22 and 0.12 <= v <= 0.88:
                        col = (245, 184, 46, 255)

                    # Tenký světlý rámeček stránky
                    if 0.25 <= u <= 0.86 and 0.15 <= v <= 0.85 and (
                        abs(u - 0.25) < 0.015
                        or abs(u - 0.86) < 0.015
                        or abs(v - 0.15) < 0.015
                        or abs(v - 0.85) < 0.015
                    ):
                        col = _blend(col, (255, 255, 255, 65))

                    # Osminová nota (dvě hlavičky + nožičky + trámec)
                    white: RGBA = (255, 255, 255, 255)
                    # Levá hlavička (elipsa)
                    dx1, dy1 = (u - 0.42) / 0.10, (v - 0.68) / 0.075
                    if dx1 * dx1 + dy1 * dy1 <= 1.0:
                        col = white
                    # Pravá hlavička
                    dx2, dy2 = (u - 0.69) / 0.10, (v - 0.62) / 0.075
                    if dx2 * dx2 + dy2 * dy2 <= 1.0:
                        col = white
                    # Nožičky
                    if _dist_segment(u, v, 0.495, 0.67, 0.495, 0.32) <= 0.032:
                        col = white
                    if _dist_segment(u, v, 0.765, 0.61, 0.765, 0.26) <= 0.032:
                        col = white
                    # Šikmý trámec spojující obě nožičky
                    if _dist_segment(u, v, 0.495, 0.33, 0.765, 0.27) <= 0.052:
                        col = white

                acc_r += col[0]
                acc_g += col[1]
                acc_b += col[2]
                acc_a += col[3]
            row.append((int(acc_r / 4), int(acc_g / 4), int(acc_b / 4), int(acc_a / 4)))
        pixels.append(row)
    return _encode_png(size, size, pixels)


def _new_canvas(w: int = 16, h: int = 16) -> list[list[RGBA]]:
    return [[(0, 0, 0, 0) for _ in range(w)] for _ in range(h)]


def _px(c: list[list[RGBA]], x: int, y: int, col: RGBA) -> None:
    if 0 <= y < len(c) and 0 <= x < len(c[0]):
        c[y][x] = _blend(c[y][x], col)


def _rect(c: list[list[RGBA]], x0: int, y0: int, x1: int, y1: int, col: RGBA) -> None:
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            _px(c, x, y, col)


def _line(c: list[list[RGBA]], x1: float, y1: float, x2: float, y2: float, col: RGBA, r: float = 0.85) -> None:
    for y in range(len(c)):
        for x in range(len(c[0])):
            if _dist_segment(x + 0.5, y + 0.5, x1 + 0.5, y1 + 0.5, x2 + 0.5, y2 + 0.5) <= r:
                _px(c, x, y, col)


def _make_icons() -> dict[str, bytes]:
    icons: dict[str, bytes] = {}
    blue: RGBA = (37, 99, 235, 255)
    dark_blue: RGBA = (30, 58, 138, 255)
    amber: RGBA = (217, 149, 20, 255)
    gold: RGBA = (245, 191, 66, 255)
    green: RGBA = (22, 163, 74, 255)
    red: RGBA = (211, 47, 47, 255)
    slate: RGBA = (71, 85, 105, 255)
    light: RGBA = (241, 245, 249, 255)
    white: RGBA = (255, 255, 255, 255)

    # open (složka)
    c = _new_canvas()
    _rect(c, 1, 3, 6, 5, amber)
    _rect(c, 1, 4, 13, 12, amber)
    _rect(c, 2, 6, 14, 12, gold)
    _rect(c, 2, 6, 14, 6, light)
    icons["open"] = _encode_png(16, 16, c)

    # save (disketa)
    c = _new_canvas()
    _rect(c, 2, 2, 13, 13, dark_blue)
    _rect(c, 4, 2, 10, 6, light)
    _rect(c, 8, 3, 9, 5, dark_blue)
    _rect(c, 4, 8, 11, 13, white)
    _rect(c, 5, 10, 10, 10, slate)
    _rect(c, 5, 12, 9, 12, slate)
    icons["save"] = _encode_png(16, 16, c)

    # save_as (disketa + tužka)
    c = _new_canvas()
    _rect(c, 1, 2, 11, 13, dark_blue)
    _rect(c, 3, 2, 8, 5, light)
    _rect(c, 3, 8, 9, 13, white)
    _line(c, 14, 6, 9, 12, amber, 1.0)
    _px(c, 9, 12, slate)
    icons["save_as"] = _encode_png(16, 16, c)

    # undo
    c = _new_canvas()
    _line(c, 3, 7, 10, 7, blue, 1.1)
    _line(c, 10, 7, 12, 9, blue, 1.0)
    _line(c, 12, 9, 10, 12, blue, 1.0)
    _line(c, 10, 12, 6, 12, blue, 1.0)
    _line(c, 3, 7, 6, 4, blue, 1.0)
    _line(c, 3, 7, 6, 10, blue, 1.0)
    icons["undo"] = _encode_png(16, 16, c)

    # redo
    c = _new_canvas()
    _line(c, 12, 7, 5, 7, blue, 1.1)
    _line(c, 5, 7, 3, 9, blue, 1.0)
    _line(c, 3, 9, 5, 12, blue, 1.0)
    _line(c, 5, 12, 9, 12, blue, 1.0)
    _line(c, 12, 7, 9, 4, blue, 1.0)
    _line(c, 12, 7, 9, 10, blue, 1.0)
    icons["redo"] = _encode_png(16, 16, c)

    # validate (zelená fajfka)
    c = _new_canvas()
    for y in range(16):
        for x in range(16):
            if math.hypot(x - 7.5, y - 7.5) <= 6.5:
                _px(c, x, y, green)
    _line(c, 4.5, 8, 7, 10.5, white, 1.0)
    _line(c, 7, 10.5, 11.5, 5.5, white, 1.0)
    icons["validate"] = _encode_png(16, 16, c)

    # backup (archivní krabice)
    c = _new_canvas()
    _rect(c, 2, 2, 13, 5, amber)
    _rect(c, 3, 6, 12, 13, gold)
    _rect(c, 6, 8, 9, 9, slate)
    icons["backup"] = _encode_png(16, 16, c)

    # add (+)
    c = _new_canvas()
    _rect(c, 7, 3, 8, 12, green)
    _rect(c, 3, 7, 12, 8, green)
    icons["add"] = _encode_png(16, 16, c)

    # delete (křížek)
    c = _new_canvas()
    _line(c, 4, 4, 11, 11, red, 1.1)
    _line(c, 11, 4, 4, 11, red, 1.1)
    icons["delete"] = _encode_png(16, 16, c)

    # copy (dvě stránky)
    c = _new_canvas()
    _rect(c, 2, 2, 9, 10, slate)
    _rect(c, 3, 3, 8, 9, white)
    _rect(c, 6, 5, 13, 13, blue)
    _rect(c, 7, 6, 12, 12, white)
    icons["copy"] = _encode_png(16, 16, c)

    # up
    c = _new_canvas()
    _line(c, 7.5, 3, 7.5, 12, slate, 1.0)
    _line(c, 7.5, 3, 3.5, 7, slate, 1.0)
    _line(c, 7.5, 3, 11.5, 7, slate, 1.0)
    icons["up"] = _encode_png(16, 16, c)

    # down
    c = _new_canvas()
    _line(c, 7.5, 12, 7.5, 3, slate, 1.0)
    _line(c, 7.5, 12, 3.5, 8, slate, 1.0)
    _line(c, 7.5, 12, 11.5, 8, slate, 1.0)
    icons["down"] = _encode_png(16, 16, c)

    # refresh
    c = _new_canvas()
    for deg in range(30, 320, 6):
        rad = math.radians(deg)
        _px(c, int(round(7.5 + 4.8 * math.cos(rad))), int(round(7.5 + 4.8 * math.sin(rad))), blue)
        _px(c, int(round(7.5 + 4.0 * math.cos(rad))), int(round(7.5 + 4.0 * math.sin(rad))), blue)
    _line(c, 11, 3, 12, 6, blue, 0.9)
    _line(c, 12, 6, 9, 6, blue, 0.9)
    icons["refresh"] = _encode_png(16, 16, c)

    # edit (tužka)
    c = _new_canvas()
    _line(c, 3, 12, 11, 4, amber, 1.3)
    _line(c, 11, 4, 12.5, 2.5, red, 1.1)
    _px(c, 2, 13, slate)
    _px(c, 3, 13, slate)
    icons["edit"] = _encode_png(16, 16, c)

    # folder
    c = _new_canvas()
    _rect(c, 1, 3, 6, 5, slate)
    _rect(c, 1, 5, 14, 12, amber)
    _rect(c, 2, 6, 13, 11, gold)
    icons["folder"] = _encode_png(16, 16, c)

    return icons


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    ICONS_DIR.mkdir(parents=True, exist_ok=True)

    sizes = (16, 32, 48, 256)
    blobs = [(s, _render_app_icon(s)) for s in sizes]
    (ASSETS_DIR / "app_icon.ico").write_bytes(_encode_ico(blobs))
    (ASSETS_DIR / "app_icon.png").write_bytes(_render_app_icon(64))

    for name, data in _make_icons().items():
        (ICONS_DIR / f"{name}.png").write_bytes(data)

    print(f"Generated app icon and {len(_make_icons())} UI icons in {ASSETS_DIR}")


if __name__ == "__main__":
    main()
