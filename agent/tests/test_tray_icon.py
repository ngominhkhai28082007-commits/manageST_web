"""Biểu tượng khay: vẽ ra ảnh hợp lệ, có chấm đúng màu cho từng trạng thái."""

from __future__ import annotations

from ogk_agent.tray.icon import DOT, render_icon


def test_the_icon_is_a_square_image_with_the_logo_colour_in_the_middle() -> None:
    image = render_icon("ok", 64)
    assert image.size == (64, 64) and image.mode == "RGBA"
    assert image.getpixel((4, 32))[3] == 255  # nền xanh của ô logo, không trong suốt
    assert image.getpixel((0, 0))[3] == 0  # góc bo tròn thì trong suốt


def test_each_state_other_than_ok_has_its_own_dot() -> None:
    corner = (54, 54)  # góc dưới phải, nơi đặt chấm
    plain = render_icon("ok", 64).getpixel(corner)
    colours = {state: render_icon(state, 64).getpixel(corner) for state in DOT}
    assert all(colour != plain for colour in colours.values())
    assert len(set(colours.values())) == len(DOT)


def test_it_stays_readable_at_the_smallest_tray_size() -> None:
    assert render_icon("block", 16).size == (16, 16)
