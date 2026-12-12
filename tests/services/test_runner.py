import pytest

from pylearn_tui.core.models import Gabungan, Testcase as Tes
from pylearn_tui.services import runner, store


def test_output_dan_error() -> None:
    """Kode benar menghasilkan output; kode salah menghasilkan error beserta nomor barisnya."""
    assert runner.jalankan("print(9.5 * 4)").keluaran == "38.0"

    bad = runner.jalankan("x = 1\nprint(y)")
    assert bad.ok is False
    assert bad.baris_error == 2
    assert bad.penjelasan


@pytest.mark.parametrize("kode", ["import os", "open('x')", "eval('1')"])
def test_diblokir(kode: str) -> None:
    """import, open, dan eval tidak boleh dipakai."""
    assert not runner.jalankan(kode).ok


def test_timeout() -> None:
    """Loop tanpa akhir harus dihentikan oleh batas waktu."""
    assert not runner.jalankan("while True:\n    pass", timeout=0.5).ok


def test_testcase_variabel() -> None:
    """Testcase mengganti data terkunci, lalu kode pelajar dijalankan."""
    tes = Tes(jenis="testcase", variabel={"nums": [10]}, keluaran=["15"])
    assert runner.periksa([tes], "nums.append(5)\nprint(sum(nums))", "nums = [1]")[0].lolos


def test_gabungan_dan_sintaks() -> None:
    """Gabungan boleh bersarang, dan komentar tidak dihitung sebagai sintaks."""
    cek = Gabungan.model_validate({"jenis": "salah_satu", "daftar": [
        {"jenis": "sintaks", "salah_satu": ["for"]},
        {"jenis": "semua", "daftar": [{"jenis": "sintaks", "salah_satu": ["while"]},
                                      {"jenis": "testcase", "keluaran": ["1"]}]}]})
    assert runner.periksa([cek], "for i in [1]:\n    print(i)")[0].lolos
    assert runner.periksa([cek], "i = 1\nwhile i:\n    print(i)\n    i = 0")[0].lolos
    assert not runner.periksa([cek], "print(1)  # for while")[0].lolos


def test_testcase_nilai_dan_tipe() -> None:
    """Nilai balik diperiksa beserta tipenya, tanpa bergantung pada print pelajar."""
    tes = Tes(jenis="testcase", ekspresi="f(2)", harapan=4)
    assert runner.periksa([tes], "def f(n):\n    return n * 2")[0].lolos
    assert not runner.periksa([tes], "def f(n):\n    return n * 2.0")[0].lolos
    assert not runner.periksa([tes], "def f(n):\n    print(n * 2)")[0].lolos


def test_testcase_tersembunyi_tidak_bocor() -> None:
    """Laporan tes tersembunyi tidak memperlihatkan input atau harapannya."""
    tes = Tes(jenis="testcase", ekspresi="f(987)", harapan=654, tersembunyi=True)
    teks = runner.laporan(runner.periksa([tes], "def f(n):\n    return n"))
    assert "987" not in teks and "654" not in teks


def test_store(tmp_path) -> None:
    """Data yang disimpan bisa dibaca kembali; file rusak jadi data kosong."""
    path = tmp_path / "s.json"
    store.simpan(store.DataPengguna(completed=["0101_program-pertama"], name="Ani"), path)
    assert store.muat(path).completed == ["0101_program-pertama"]
    path.write_text("rusak")
    assert store.muat(path) == store.DataPengguna()


def test_builtin_umum_tersedia() -> None:
    """Fungsi bawaan yang lazim dipakai pemula tidak boleh memunculkan NameError."""
    assert runner.jalankan("print(list(map(int, ['1', '2'])), chr(65), divmod(5, 2))").keluaran == "[1, 2] A (2, 1)"
