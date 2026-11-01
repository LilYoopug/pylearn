"""Contoh input/output pada soal coding: harus benar dan memakai nilai berbeda dari soal."""
import pytest

from pylearn_tui.content import loader
from pylearn_tui.core.models import PelajaranKlasik, SlideKode
from pylearn_tui.services.runner import jalankan


def _soal_coding():
    """Semua (id, soal) yang punya kode_solusi: slide kode, studio, dan studi kasus ujian."""
    hasil = []
    for path in sorted((loader.AKAR / "pelajaran").rglob("*.json")):
        pel = loader.muat_pelajaran(path.stem)
        if isinstance(pel, PelajaranKlasik):
            hasil += [(path.stem, s) for s in pel.daftar_slide if isinstance(s, SlideKode)]
        else:
            hasil.append((path.stem, pel))
    return hasil


# Soal yang jawabannya selalu sama, jadi tidak mungkin diberi contoh dengan nilai lain
TANPA_CONTOH = {"0101_program-pertama", "0103_aturan-penamaan", "0109_perbaiki-error"}


@pytest.mark.parametrize("id_soal, soal", _soal_coding(), ids=lambda x: x if isinstance(x, str) else "")
def test_contoh(id_soal, soal) -> None:
    """Setiap soal coding punya contoh; outputnya cocok dengan hasil kode_solusi; nilainya beda dari soal."""
    if id_soal in TANPA_CONTOH:
        assert soal.contoh is None
        return

    c = soal.contoh
    assert c is not None, "soal coding perlu contoh nilai berbeda"
    assert c.keluaran.strip()

    kode = soal.kode_solusi + "\n" + c.data if c.panggil else soal.kode_solusi
    hasil = jalankan(kode, data="" if c.panggil else c.data, masukan=c.masukan, timeout=5)
    assert hasil.ok, hasil.error
    assert hasil.keluaran == c.keluaran.strip()

    # Nilai pada contoh tidak boleh sama dengan nilai pada soal
    if c.panggil:
        assert c.data.strip()
    else:
        assert (c.data, c.masukan) != (soal.data, soal.masukan)
