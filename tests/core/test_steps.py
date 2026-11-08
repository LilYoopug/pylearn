from types import SimpleNamespace

from pylearn_tui.core.steps import (
    LangkahIsian, LangkahKode, LangkahPilihan, LangkahStudi, LangkahSusun,
    acak, gabung_data, ke_langkah,
)


def test_acak_tidak_mengubah_asli_dan_menolak_urutan() -> None:
    asli = ["a", "b", "c", "d"]
    hasil = acak(asli, tolak=["a", "b", "c", "d"])
    assert asli == ["a", "b", "c", "d"]
    assert sorted(hasil) == sorted(asli)
    assert hasil != asli


def test_gabung_data() -> None:
    assert gabung_data("x = 1", "print(x)") == "x = 1\nprint(x)"
    assert gabung_data("", "print(1)") == "print(1)"


def test_ke_langkah_studi_menggabung_tips() -> None:
    slide = SimpleNamespace(jenis="study", penjelasan="", soal="", isi="isi", tips="tips",
                            judul="Judul", kode="print(1)")
    langkah = ke_langkah(slide)
    assert isinstance(langkah, LangkahStudi)
    assert (langkah.jenis, langkah.title, langkah.code) == ("study", "Judul", "print(1)")
    assert langkah.text == "isi\n\ntips"


def test_ke_langkah_pilihan_ganda_menunjuk_jawaban_benar() -> None:
    slide = SimpleNamespace(jenis="choice", penjelasan="kenapa", soal="?", kode=None,
                            opsi=["benar", "salah1", "salah2"], jawaban="benar")
    langkah = ke_langkah(slide)
    assert isinstance(langkah, LangkahPilihan)
    assert langkah.options[langkah.answer] == "benar"
    assert langkah.why == "kenapa"
    assert langkah.good == "Tepat!"
    assert langkah.code == ""  # slide tanpa kode -> teks kosong, bukan None


def test_ke_langkah_cloze_memisah_bagian_kosong() -> None:
    slide = SimpleNamespace(jenis="cloze", penjelasan="", soal="?", kode="x = 1\nprint(___)",
                            opsi=["x", "y"], jawaban="x")
    langkah = ke_langkah(slide)
    assert isinstance(langkah, LangkahIsian)
    assert (langkah.pre, langkah.post) == ("print(", ")")
    assert langkah.code == slide.kode  # ada baris lain, jadi kode ditampilkan
    assert sorted(langkah.chips) == ["x", "y"]


def test_ke_langkah_cloze_satu_baris_tidak_menampilkan_kode() -> None:
    slide = SimpleNamespace(jenis="cloze", penjelasan="", soal="?", kode="print(___)",
                            opsi=["x", "y"], jawaban="x")
    assert ke_langkah(slide).code == ""


def test_ke_langkah_susun_tidak_membawa_urutan_benar() -> None:
    slide = SimpleNamespace(jenis="arrange", penjelasan="", soal="?",
                            potongan=["a", "b", "c", "d"], jawaban=["a", "b", "c", "d"])
    langkah = ke_langkah(slide)
    assert isinstance(langkah, LangkahSusun)
    assert langkah.answer == ["a", "b", "c", "d"]
    assert sorted(langkah.tokens) == ["a", "b", "c", "d"]
    assert langkah.tokens != langkah.answer


def test_ke_langkah_kode_membawa_data_dan_masukan() -> None:
    slide = SimpleNamespace(jenis="code", penjelasan="kenapa", soal="Tulis kode", daftar_cek=["c"],
                            data="x = 1", masukan=["5"], awal="# mulai", tujuan="tujuan", contoh=None)
    langkah = ke_langkah(slide)
    assert isinstance(langkah, LangkahKode)
    assert (langkah.checks, langkah.data, langkah.masukan) == (["c"], "x = 1", ["5"])
    assert (langkah.prompt, langkah.start, langkah.goal) == ("Tulis kode", "# mulai", "tujuan")
