import pytest

from music_toolkit.core import create_score, save_score


def test_save_score_writes_musicxml_and_returns_path(tmp_path):
    score = create_score([{"pitch": 60, "start": 0.0, "end": 0.25}])
    destination = tmp_path / "가운데 도.musicxml"

    assert save_score(score, str(destination)) == str(destination)
    assert destination.read_bytes() == score.encode("utf-8")


def test_save_score_rejects_wrong_extension(tmp_path):
    destination = tmp_path / "example.xml"
    with pytest.raises(ValueError):
        save_score("<score-partwise/>", str(destination))
    assert not destination.exists()


def test_save_score_preserves_existing_file(tmp_path):
    destination = tmp_path / "existing.musicxml"
    destination.write_text("원래 악보", encoding="utf-8")

    with pytest.raises(FileExistsError):
        save_score("<score-partwise/>", str(destination))
    assert destination.read_text(encoding="utf-8") == "원래 악보"


def test_save_score_reports_missing_directory(tmp_path):
    with pytest.raises(FileNotFoundError):
        save_score("<score-partwise/>", str(tmp_path / "missing" / "score.musicxml"))
