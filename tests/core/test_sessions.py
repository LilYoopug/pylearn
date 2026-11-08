from pylearn_tui.content.loader import muat_kurikulum, muat_pelajaran
from pylearn_tui.core.sessions import SesiKlasik, SesiUjian, SesiStudio, selesai_setelah_ujian


def test_classic_selesai_dan_gagal() -> None:
    """Menjawab semua benar -> selesai tanpa kehilangan nyawa; salah terus -> gagal."""
    s = SesiKlasik(muat_pelajaran("0101_program-pertama"))
    while not s.selesai:
        if s.pelajaran.daftar_slide[s.indeks].jenis == "study":
            s.maju()
        else:
            s.jawaban(True)
    assert s.nyawa == 5
    assert s.akurasi == 100

    # Mulai dari slide terakhir (soal kode), lalu salah 5 kali
    s = SesiKlasik(muat_pelajaran("0101_program-pertama"), indeks=6)
    for _ in range(5):
        s.jawaban(False)
    assert s.gagal
    assert s.indeks == 6  # soal kode yang salah tidak pindah slide


def test_studio_petunjuk() -> None:
    """Petunjuk baru terbuka setelah 3 kali salah."""
    s = SesiStudio()
    for _ in range(3):
        assert not s.petunjuk_terbuka
        s.kirim(False)
    assert s.petunjuk_terbuka


def test_ujian() -> None:
    """Waktu habis -> gagal; lulus ujian membuka pelajaran yang sesuai."""
    ujian = muat_pelajaran("0110_ujian")
    s = SesiUjian(ujian, sisa_waktu=1)
    s.kurangi_detik()
    assert s.gagal
    daftar_unit = muat_kurikulum()
    assert selesai_setelah_ujian(daftar_unit, ujian) == ["0110_ujian"]
    assert len(selesai_setelah_ujian(daftar_unit, ujian, "u2")) == 10
