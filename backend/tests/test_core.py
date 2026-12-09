import io

import pytest
from PIL import Image

from app.core.images import ImageRejected, process_image
from app.core.text import PhoneError, mask_phone, normalize_phone, normalize_search
from tests.conftest import dark_jpeg, flat_jpeg, leaf_jpeg


@pytest.mark.parametrize("q", ["bug'doy", "Bugʻdoy", "BUG`DOY", "буғдой", "Буғдой", "bug’doy"])
def test_search_normalization_latin_cyrillic_apostrophes(q):
    assert normalize_search(q) == "bugdoy"


def test_russian_name_matches():
    assert normalize_search("Фитофтороз") == normalize_search("Fitoftoroz")


def test_phone_normalization_and_masking():
    assert normalize_phone("90 123 45 67") == "+998901234567"
    assert normalize_phone("+998 (90) 123-45-67") == "+998901234567"
    with pytest.raises(PhoneError):
        normalize_phone("12345")
    assert mask_phone("+998901234567") == "+99890***4567"


def test_exif_and_gps_are_removed():
    raw = leaf_jpeg(exif_gps=True)
    assert Image.open(io.BytesIO(raw)).getexif()  # source really has EXIF
    p = process_image(raw)
    img = Image.open(io.BytesIO(p.jpeg))
    assert not img.getexif()
    assert b"Exif" not in p.jpeg[:200]
    assert p.quality_issue is None
    assert len(p.sha256) == 64


def test_quality_checks():
    assert process_image(dark_jpeg()).quality_issue == "too_dark"
    assert process_image(flat_jpeg()).quality_issue == "blurry"
    small = io.BytesIO()
    Image.new("RGB", (100, 100), (90, 140, 80)).save(small, format="JPEG")
    assert process_image(small.getvalue()).quality_issue == "too_small"


def test_rejects_non_images_and_huge_files():
    with pytest.raises(ImageRejected) as e:
        process_image(b"%PDF-1.4 not an image")
    assert e.value.code == "not_image"
    with pytest.raises(ImageRejected) as e:
        process_image(b"0" * (11 * 1024 * 1024))
    assert e.value.code == "too_large"


def test_large_image_is_downscaled():
    p = process_image(leaf_jpeg(size=(3000, 2000)))
    assert max(p.width, p.height) == 1600
