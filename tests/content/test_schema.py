import pytest
from pydantic import ValidationError

from pylearn_tui.content import loader
from pylearn_tui.core.models import Susun, PilihanGanda


def test_curriculum() -> None:
    """Ada 10 unit; tiap unit berisi 10 pelajaran dan yang terakhir adalah ujian."""
    daftar_unit = loader.muat_kurikulum()
    assert len(daftar_unit) == 10
    for unit in daftar_unit:
        assert len(unit.daftar_pelajaran) == 10
        assert unit.daftar_pelajaran[-1].is_ujian


@pytest.mark.parametrize("path", sorted((loader.AKAR / "pelajaran").rglob("*.json")), ids=lambda p: p.stem)
def test_lesson(path) -> None:
    """Setiap file lesson harus lolos validasi."""
    assert loader.muat_pelajaran(path.stem).id == path.stem


@pytest.mark.parametrize("path", sorted((loader.AKAR / "materi").rglob("*.json")), ids=lambda p: p.stem)
def test_materi(path) -> None:
    """Setiap file materi harus lolos validasi."""
    assert loader.muat_materi(path.stem).id == path.stem


def test_tolak_data_salah() -> None:
    """Data yang tidak masuk akal harus ditolak."""
    with pytest.raises(ValidationError):
        PilihanGanda(jenis="choice", soal="?", opsi=["a"], jawaban="b")
    with pytest.raises(ValidationError):
        Susun(jenis="arrange", soal="?", potongan=["a"], jawaban=["a", "a"])
    with pytest.raises(ValidationError):
        PilihanGanda(jenis="choice", soal="?", opsi=["a"], jawaban="a", kode="bukan daftar")


def test_nama_folder_dan_file() -> None:
    """Folder unit NN_nama dan file NNMM_nama, urut sesuai config.json."""
    for nomor, unit in enumerate(loader.muat_kurikulum(), 1):
        for urutan, rujukan in enumerate(unit.daftar_pelajaran, 1):
            assert rujukan.id.startswith(f"{nomor:02d}{urutan:02d}_")
            for folder in ("pelajaran", "materi"):
                induk = loader.daftar_berkas(folder)[rujukan.id].parent.name
                assert induk.startswith(f"{nomor:02d}_")
