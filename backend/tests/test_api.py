from app.main import is_valid_stream_id


def test_stream_id_validation_accepts_url_safe_tokens():
    assert is_valid_stream_id("demo_stream-1")


def test_stream_id_validation_rejects_path_like_values():
    assert not is_valid_stream_id("../secret")
    assert not is_valid_stream_id("")
