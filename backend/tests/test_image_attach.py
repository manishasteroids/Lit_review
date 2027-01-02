import base64

import pytest
from fastapi import HTTPException

from api.routes import _clean_images

PNG = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"0" * 50).decode()


def test_accepts_valid_image():
    out = _clean_images([{"media_type": "image/png", "data": PNG}])
    assert out[0]["type"] == "image" and out[0]["source"]["media_type"] == "image/png"


def test_caps_count_to_four():
    assert len(_clean_images([{"media_type": "image/png", "data": PNG}] * 9)) == 4


def test_rejects_bad_type_and_bad_base64_and_size():
    with pytest.raises(HTTPException):
        _clean_images([{"media_type": "application/pdf", "data": PNG}])
    with pytest.raises(HTTPException):
        _clean_images([{"media_type": "image/png", "data": "!!notbase64!!"}])
    big = base64.b64encode(b"0" * 4_100_000).decode()
    with pytest.raises(HTTPException) as e:
        _clean_images([{"media_type": "image/png", "data": big}])
    assert e.value.status_code == 413


def test_none_is_empty():
    assert _clean_images(None) == []
