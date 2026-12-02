from pathlib import Path

from PIL import Image, ImageDraw

from figdiff.compare import compare


def _img(path: Path, boxes=(), size=(400, 300)) -> Path:
    im = Image.new("RGB", size, "white")
    d = ImageDraw.Draw(im)
    for box, color in boxes:
        d.rectangle(box, fill=color)
    im.save(path)
    return path


def test_identical_images_have_no_regions(tmp_path):
    a = _img(tmp_path / "a.png", [((20, 20, 120, 60), "#4f46e5")])
    b = _img(tmp_path / "b.png", [((20, 20, 120, 60), "#4f46e5")])
    r = compare(a, b)
    assert r.mismatch_ratio == 0 and r.regions == []


def test_small_color_noise_is_tolerated(tmp_path):
    a = _img(tmp_path / "a.png", [((20, 20, 120, 60), (79, 70, 229))])
    b = _img(tmp_path / "b.png", [((20, 20, 120, 60), (85, 76, 235))])  # within anti-aliasing tolerance
    assert compare(a, b).regions == []


def test_wrong_color_is_reported_as_one_region(tmp_path):
    a = _img(tmp_path / "a.png", [((20, 20, 120, 60), "#4f46e5")])
    b = _img(tmp_path / "b.png", [((20, 20, 120, 60), "#f97316")])
    r = compare(a, b)
    assert len(r.regions) == 1
    g = r.regions[0]
    assert (g.x, g.y) == (20, 20) and g.width >= 100


def test_missing_element_is_detected(tmp_path):
    a = _img(tmp_path / "a.png", [((300, 200, 360, 230), "#047857")])
    b = _img(tmp_path / "b.png")
    assert len(compare(a, b).regions) == 1


def test_different_page_height_is_reported(tmp_path):
    a = _img(tmp_path / "a.png", size=(400, 300))
    b = _img(tmp_path / "b.png", size=(400, 340))
    assert compare(a, b).height_delta == 40


def test_design_exported_at_2x_is_scaled(tmp_path):
    a = _img(tmp_path / "a.png", [((40, 40, 240, 120), "#4f46e5")], size=(800, 600))
    b = _img(tmp_path / "b.png", [((20, 20, 120, 60), "#4f46e5")], size=(400, 300))
    assert compare(a, b).mismatch_ratio < 0.005
