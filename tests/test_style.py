from PIL import Image

from midweek_lights.render import style


def test_frame_is_exactly_1080x1920(tmp_path):
    fig = style.new_frame()
    out = tmp_path / "f.png"
    style.save_frame(fig, out)
    assert Image.open(out).size == (1080, 1920)


def test_ease_out_bounds():
    assert style.ease_out(-1) == 0
    assert style.ease_out(2) == 1
    assert 0.5 < style.ease_out(0.5) < 1


def test_at_most_three_series_colours():
    # The all-pairs colour-blind validation only covers three slots.
    assert len(style.SERIES) == 3


def test_disclaimer_says_unofficial():
    assert "not affiliated" in style.DISCLAIMER.lower()
