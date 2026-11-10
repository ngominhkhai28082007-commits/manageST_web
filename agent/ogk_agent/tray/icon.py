"""Biểu tượng khay hệ thống: logo Giờ Xanh (vòng đồng hồ hở, chiếc lá mọc ra từ chỗ hở) vẽ bằng Pillow, kèm một chấm màu báo trạng thái.

Vẽ trên khung 512 như file SVG gốc (design/logo/logo-o-vuong.svg) rồi thu nhỏ, nên nét vẫn mượt ở cỡ 16 hay 32 px."""

from __future__ import annotations

import math

from PIL import Image, ImageDraw

from .text import IconState

SIZE = 64
CANVAS = 512
SCALE = 2  # vẽ gấp đôi rồi thu nhỏ để cạnh mượt

PRIMARY = "#256ABF"
LEAF = "#36C26F"
LEAF_DARK = "#22A458"
#: Chấm trạng thái ở góc dưới phải. "ok" không có chấm: mọi thứ bình thường thì không cần báo gì.
DOT = {"remind": "#EDA100", "block": "#D03B3B", "offline": "#8A9BA8"}


def _bezier(p0, p1, p2, p3, steps: int = 24) -> list[tuple[float, float]]:
    points = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        points.append(
            (
                u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1],
            )
        )
    return points


def _leaf(origin: tuple[float, float], angle_deg: float, side: int) -> list[tuple[float, float]]:
    """Một nửa chiếc lá (side = -1 nửa trên, +1 nửa dưới), xoay quanh gốc lá rồi đặt vào vị trí."""
    curve = _bezier((0, 0), (40.92, side * 69.44), (133.92, side * 63.88), (186, 0))
    cos, sin = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    return [(origin[0] + x * cos - y * sin, origin[1] + x * sin + y * cos) for x, y in curve]


def render_icon(state: IconState = "ok", size: int = SIZE) -> Image.Image:
    big = CANVAS * SCALE
    k = SCALE
    image = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)

    d.rounded_rectangle((0, 0, big - 1, big - 1), radius=112 * k, fill=PRIMARY)

    # Vòng đồng hồ hở ở góc trên phải: Pillow tính góc theo chiều kim đồng hồ từ hướng đông, như SVG.
    centre, radius, width = 256 * k, 159 * k, 36 * k
    d.arc((centre - radius, centre - radius, centre + radius, centre + radius), start=-5.5, end=279.5, fill="white", width=width)
    for angle in (-5.5, 279.5):  # đầu vòng bo tròn
        x = centre + radius * math.cos(math.radians(angle))
        y = centre + radius * math.sin(math.radians(angle))
        d.ellipse((x - width / 2, y - width / 2, x + width / 2, y + width / 2), fill="white")

    hands = [(256 * k, 178 * k), (256 * k, 256 * k), (314 * k, 288 * k)]
    d.line(hands, fill="white", width=24 * k, joint="curve")
    for x, y in (hands[0], hands[2]):
        d.ellipse((x - 12 * k, y - 12 * k, x + 12 * k, y + 12 * k), fill="white")

    origin = (320, 192)
    for side, colour in ((-1, LEAF), (1, LEAF_DARK)):
        d.polygon([(x * k, y * k) for x, y in _leaf(origin, -42, side)], fill=colour)
    spine = [(origin[0] + t * math.cos(math.radians(-42)), origin[1] + t * math.sin(math.radians(-42))) for t in (4, 167)]
    d.line([(x * k, y * k) for x, y in spine], fill="#E8F7EE", width=5 * k)

    if state in DOT:
        cx, cy, r = 408 * k, 408 * k, 84 * k
        d.ellipse((cx - r - 12 * k, cy - r - 12 * k, cx + r + 12 * k, cy + r + 12 * k), fill="white")
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=DOT[state])

    return image.resize((size, size), Image.LANCZOS)
