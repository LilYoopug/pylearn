import json

from pylearn_tui.services import store


def _tulis(tmp_path, isi):
    path = tmp_path / "state.json"
    path.write_text(json.dumps(isi), encoding="utf-8")
    return path


def test_default_accent_is_yellow(tmp_path) -> None:
    assert store.muat(tmp_path / "tidak_ada.json").accent == "yellow"


def test_file_lama_menerjemahkan_nama_aksen(tmp_path) -> None:
    """Versi 1: "blue" dulu berarti kuning, "green" dulu berarti biru."""
    assert store.muat(_tulis(tmp_path, {"accent": "blue"})).accent == "yellow"
    assert store.muat(_tulis(tmp_path, {"accent": "green"})).accent == "blue"
    assert store.muat(_tulis(tmp_path, {"accent": "teal"})).accent == "teal"


def test_terjemahan_hanya_sekali(tmp_path) -> None:
    """Setelah disimpan (versi 2), "blue" berarti biru dan tidak diterjemahkan lagi."""
    path = tmp_path / "state.json"
    data = store.muat(_tulis(tmp_path, {"accent": "green"}))
    assert data.accent == "blue"
    assert store.simpan(data, path)
    assert store.muat(path).accent == "blue"
