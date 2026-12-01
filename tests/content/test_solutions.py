import pytest

from pylearn_tui.content import loader
from pylearn_tui.services import runner

# Muat semua pelajaran
PELAJARAN = []
for unit in loader.muat_kurikulum():
    for rujukan_pelajaran in unit.daftar_pelajaran:
        PELAJARAN.append(loader.muat_pelajaran(rujukan_pelajaran.id))


def ambil_soal():
    """Semua soal coding: (nama, kode awal, kode solusi, daftar cek, data, masukan)."""
    for p in PELAJARAN:
        if p.jenis == "classic":
            for nomor, s in enumerate(p.daftar_slide):
                if s.jenis == "code":
                    yield f"{p.id}-{nomor}", s.awal, s.kode_solusi, s.daftar_cek, s.data, s.masukan
        elif p.jenis == "studio":
            yield p.id, p.awal, p.kode_solusi, p.daftar_cek, p.data, p.masukan
        else:
            cek = [c for objektif in p.daftar_objektif for c in objektif.daftar_cek]
            yield p.id, p.awal, p.kode_solusi, cek, p.data, p.masukan


SOAL = list(ambil_soal())


@pytest.mark.parametrize("nama, awal, solusi, daftar_cek, data, masukan", SOAL, ids=[s[0] for s in SOAL])
def test_solusi_lolos(nama, awal, solusi, daftar_cek, data, masukan) -> None:
    """Kode solusi harus lolos semua testcase."""
    gagal = [h for h in runner.periksa(daftar_cek, solusi, data, masukan) if not h.lolos]
    assert not gagal


@pytest.mark.parametrize("nama, awal, solusi, daftar_cek, data, masukan", SOAL, ids=[s[0] for s in SOAL])
def test_starter_tidak_lolos(nama, awal, solusi, daftar_cek, data, masukan) -> None:
    """Kode awal (starter) tidak boleh langsung lolos, kalau tidak soalnya tidak berarti."""
    assert not all(h.lolos for h in runner.periksa(daftar_cek, awal, data, masukan))


# Soal Unit 1 yang memang meminta mencetak teks tetap
BOLEH_LANGSUNG = {
    p.id + ("-6" if p.jenis == "classic" else "")
    for p in PELAJARAN if p.id.startswith("01") and not p.id.startswith("0109")
}


@pytest.mark.parametrize("nama, awal, solusi, daftar_cek, data, masukan", SOAL, ids=[s[0] for s in SOAL])
def test_print_saja_ditolak(nama, awal, solusi, daftar_cek, data, masukan) -> None:
    """Menyalin output contoh dengan print tidak boleh lolos."""
    if nama in BOLEH_LANGSUNG:
        return
    keluaran = runner.jalankan(solusi, data=data, masukan=masukan).keluaran
    curang = "\n".join(f"print({baris!r})" for baris in keluaran.split("\n"))
    assert not all(h.lolos for h in runner.periksa(daftar_cek, curang, data, masukan))


