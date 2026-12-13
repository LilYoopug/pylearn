"""Keadaan satu kali sesi belajar.

Kode pelajar dijalankan di tempat lain (services/runner.py).
Sesi di sini hanya menerima hasil benar/salah lalu mengatur nyawa, skor, dan langkah.
"""
from dataclasses import dataclass, field

from pylearn_tui.core.models import Susun, PelajaranKlasik, SlideKode, SpekUjian, SlideMateri, Unit


@dataclass
class ItemUlasan:
    """Ringkasan satu soal untuk halaman review."""
    jenis: str
    soal: str
    jawaban_benar: str
    penjelasan: str = ""
    jawaban: str = ""
    lulus: bool = False
    salah: int = 0
    daftar_cek: list | None = None  # hanya untuk soal coding
    data: str = ""
    masukan: list[str] = field(default_factory=list)
    daftar_galat: list[str] = field(default_factory=list)

    def catat(self, jawaban: str, ok: bool, error: str = "") -> None:
        """Mencatat satu percobaan menjawab."""
        self.jawaban = jawaban
        self.lulus = ok
        if not ok:
            self.salah += 1
        if error:
            self.daftar_galat.append(error)


@dataclass
class SesiKlasik:
    """Sesi pelajaran klasik (slide materi + soal)."""
    pelajaran: PelajaranKlasik
    indeks: int = 0   # nomor slide yang sedang dibuka
    nyawa: int = 5  # sisa nyawa
    right: int = 0   # jumlah jawaban benar
    total: int = 0   # jumlah semua jawaban
    riwayat: dict[int, ItemUlasan] = field(default_factory=dict)

    @property
    def ulasan(self) -> list[ItemUlasan]:
        """Daftar review semua soal yang sudah dijawab."""
        return list(self.riwayat.values())

    def catat_soal(self, jawaban: str, ok: bool, error: str = "") -> None:
        """Mencatat jawaban ke review. Panggil sebelum answer()."""
        slide = self.pelajaran.daftar_slide[self.indeks]

        # Tentukan teks jawaban yang benar sesuai jenis slide
        if isinstance(slide, SlideKode):
            jawaban_benar = slide.kode_solusi
        elif isinstance(slide, Susun):
            jawaban_benar = " ".join(slide.jawaban)
        else:
            jawaban_benar = slide.jawaban

        # Satu slide hanya punya satu item review, meskipun dijawab berkali-kali
        if self.indeks not in self.riwayat:
            self.riwayat[self.indeks] = ItemUlasan(slide.jenis, slide.soal, jawaban_benar, slide.penjelasan)
            if isinstance(slide, SlideKode):
                self.riwayat[self.indeks].daftar_cek = slide.daftar_cek
                self.riwayat[self.indeks].data = slide.data
                self.riwayat[self.indeks].masukan = slide.masukan
        self.riwayat[self.indeks].catat(jawaban, ok, error)

    @property
    def selesai(self) -> bool:
        """True kalau semua slide sudah dilewati."""
        return self.indeks >= len(self.pelajaran.daftar_slide)

    @property
    def gagal(self) -> bool:
        """True kalau nyawa habis."""
        return self.nyawa <= 0

    @property
    def akurasi(self) -> int:
        """Akurasi dalam persen (100 kalau belum ada jawaban)."""
        if self.total == 0:
            return 100
        return round(100 * self.right / self.total)

    def jawaban(self, ok: bool) -> None:
        """Mencatat hasil jawaban.

        Slide kode yang salah tidak pindah (pelajar boleh mencoba lagi).
        """
        slide = self.pelajaran.daftar_slide[self.indeks]
        self.total += 1

        if ok:
            self.right += 1
        else:
            self.nyawa -= 1

        if ok or not isinstance(slide, SlideKode):
            self.indeks += 1

    def maju(self) -> None:
        """Maju ke slide berikutnya. Hanya berlaku untuk slide materi (Study)."""
        if isinstance(self.pelajaran.daftar_slide[self.indeks], SlideMateri):
            self.indeks += 1


@dataclass
class SesiStudio:
    """Sesi pelajaran studio (satu misi coding)."""
    salah: int = 0
    lulus: bool = False

    @property
    def petunjuk_terbuka(self) -> bool:
        """Petunjuk terbuka setelah 3 kali salah."""
        return self.salah >= 3

    def kirim(self, ok: bool) -> None:
        """Mencatat hasil pengiriman jawaban."""
        if ok:
            self.lulus = True
        else:
            self.salah += 1


@dataclass
class SesiUjian:
    """Sesi ujian: beberapa kuis lalu satu studi kasus, dengan batas waktu."""
    ujian: SpekUjian
    nomor_langkah: int = 0
    nyawa: int = 3
    sisa_waktu: int = -1  # -1 artinya "pakai waktu penuh dari ujian"
    lulus: bool = False

    def __post_init__(self) -> None:
        if self.sisa_waktu < 0:
            self.sisa_waktu = self.ujian.detik

    @property
    def gagal(self) -> bool:
        """Gagal kalau belum lulus dan (nyawa habis atau waktu habis)."""
        if self.lulus:
            return False
        return self.nyawa <= 0 or self.sisa_waktu <= 0

    @property
    def di_studi_kasus(self) -> bool:
        """True kalau semua kuis sudah selesai dan masuk ke studi kasus."""
        return self.nomor_langkah >= len(self.ujian.daftar_kuis)

    def kurangi_detik(self) -> None:
        """Mengurangi waktu 1 detik (dipanggil tiap detik)."""
        if not self.lulus and not self.gagal:
            self.sisa_waktu -= 1

    def jawaban(self, ok: bool) -> None:
        """Mencatat jawaban kuis lalu pindah ke soal berikutnya."""
        if not ok:
            self.nyawa -= 1
        self.nomor_langkah += 1

    def kirim_kasus(self, ok: bool) -> None:
        """Mencatat hasil pengiriman studi kasus."""
        if ok:
            self.lulus = True
        else:
            self.nyawa -= 1


def selesai_setelah_ujian(daftar_unit: list[Unit], ujian: SpekUjian, lompat_ke: str | None = None) -> list[str]:
    """Daftar id pelajaran yang dianggap selesai setelah lulus ujian.

    Kalau pelajar memakai fitur "lompat" ke unit tertentu, semua pelajaran
    di unit-unit sebelumnya ikut dianggap selesai.
    """
    daftar_id_unit = [unit.id for unit in daftar_unit]

    if lompat_ke in daftar_id_unit and daftar_id_unit.index(lompat_ke) > 0:
        tujuan = daftar_id_unit.index(lompat_ke)
        ids = []
        for unit in daftar_unit[:tujuan]:
            for pelajaran in unit.daftar_pelajaran:
                ids.append(pelajaran.id)
        return ids

    return [ujian.id]
