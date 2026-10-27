"""Model data konten (pelajaran, soal, materi, kurikulum).

Semua kelas di sini memakai pydantic supaya isi file JSON otomatis diperiksa.
File ini tidak bergantung pada Textual.
"""
from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator


def _gabung(value: Any) -> str:
    """Mengubah kode berbentuk daftar baris di JSON menjadi satu teks."""
    if isinstance(value, list) and all(isinstance(baris, str) for baris in value):
        return "\n".join(value)
    raise ValueError("kode harus ditulis sebagai daftar baris")


# Tipe "Code": di JSON ditulis sebagai daftar baris, di Python menjadi satu string
Kode = Annotated[str, BeforeValidator(_gabung)]


class ModelDasar(BaseModel):
    """Kelas dasar: menolak field asing dan datanya tidak bisa diubah."""
    model_config = ConfigDict(extra="forbid", frozen=True)


class SlideMateri(ModelDasar):
    """Slide materi (hanya dibaca, tidak ada soal)."""
    jenis: Literal["study"]
    judul: str
    isi: str
    kode: Kode
    tips: str | None = None
    bisa_dijalankan: bool = False


class PilihanGanda(ModelDasar):
    """Soal pilihan ganda."""
    jenis: Literal["choice"]
    soal: str
    opsi: list[str]
    jawaban: str
    kode: Kode | None = None
    penjelasan: str | None = None

    @model_validator(mode="after")
    def _jawaban_ada(self) -> "PilihanGanda":
        """Jawaban harus salah satu dari pilihan."""
        if self.jawaban not in self.opsi:
            raise ValueError("jawaban tidak ada di opsi")
        return self


class IsianKosong(PilihanGanda):
    """Soal isi bagian kosong (___) pada kode."""
    jenis: Literal["cloze"]  # type: ignore[assignment]
    kode: Kode

    @model_validator(mode="after")
    def _ada_kosong(self) -> "IsianKosong":
        """Kode harus punya bagian kosong ___."""
        if "___" not in self.kode:
            raise ValueError("cloze tanpa ___")
        return self


class Susun(ModelDasar):
    """Soal menyusun potongan kode sesuai urutan."""
    jenis: Literal["arrange"]
    soal: str
    potongan: list[str]
    jawaban: list[str]
    penjelasan: str | None = None

    @model_validator(mode="after")
    def _token_cukup(self) -> "Susun":
        """Potongan yang tersedia harus cukup untuk menyusun jawaban."""
        if any(self.jawaban.count(t) > self.potongan.count(t) for t in self.jawaban):
            raise ValueError("potongan tidak cukup untuk jawaban")
        return self


class Testcase(ModelDasar):
    """Satu testcase untuk soal coding.

    - `variabel`  : nilai awal variabel diganti sebelum kode dijalankan (opsional)
    - `ekspresi`  : dievaluasi setelah kode jalan, misal "grade(75)" atau "total" (opsional)
    - `harapan`   : nilai yang harus dihasilkan `ekspresi` (tipenya juga harus sama)
    - `keluaran`  : teks yang harus dicetak. Kalau ada `ekspresi`, hanya yang dicetak
                    saat ekspresi itu dievaluasi; kalau tidak, output seluruh program
    - `tersembunyi`: isi testcase tidak diperlihatkan ke pelajar
    """
    jenis: Literal["testcase"]
    nama: str | None = None
    variabel: dict[str, Any] = {}
    masukan: list[str] = []
    ekspresi: str | None = None
    harapan: Any = None
    keluaran: Kode | None = None
    tanpa_urutan: bool = False
    tersembunyi: bool = False
    pesan: str | None = None

    @model_validator(mode="after")
    def _ada_yang_diperiksa(self) -> "Testcase":
        """Harus ada `harapan` (bersama `ekspresi`) atau `keluaran`."""
        ada_harapan = "harapan" in self.model_fields_set
        if ada_harapan and self.ekspresi is None:
            raise ValueError("harapan butuh ekspresi")
        if not ada_harapan and self.keluaran is None:
            raise ValueError("testcase tidak memeriksa apa pun")
        return self


class Sintaks(ModelDasar):
    """Cek struktur kode (komentar dan isi teks tidak dihitung).

    Isi `salah_satu`: "for", "while", "if", "break", "continue", "and", "or", "not",
    "==", "+=", "fstring", "slice", "index_negatif", "call:nama" atau "call:.metode".
    """
    jenis: Literal["sintaks"]
    salah_satu: list[str] = Field(min_length=1)
    dilarang: bool = False
    pesan: str | None = None


class Gabungan(ModelDasar):
    """Gabungan cek: "semua" harus lolos, atau cukup "salah_satu". Boleh bersarang."""
    jenis: Literal["semua", "salah_satu"]
    daftar: list["Cek"] = Field(min_length=1)
    pesan: str | None = None


# Semua jenis pengecekan yang tersedia
Cek = Annotated[Testcase | Sintaks | Gabungan, Field(discriminator="jenis")]
Gabungan.model_rebuild()


class Contoh(ModelDasar):
    """Contoh input dan output dengan nilai BERBEDA dari soal, supaya pelajar tahu bentuk hasil yang diminta.

    - `data`    : nilai variabel pada contoh (atau, kalau `panggil`, baris yang memanggil fungsi)
    - `masukan` : yang diketik pengguna saat program memanggil input()
    - `keluaran`: output yang muncul di terminal untuk contoh itu
    - `panggil` : True kalau `data` berisi pemanggilan fungsi buatan pelajar
    """
    data: Kode = ""
    masukan: list[str] = []
    keluaran: Kode
    panggil: bool = False


class SlideKode(ModelDasar):
    """Soal menulis kode sendiri."""
    jenis: Literal["code"]
    soal: str
    tujuan: str
    data: Kode = ""  # dijalankan sebelum kode pelajar, tidak bisa diedit
    masukan: list[str] = []  # isi input() palsu saat kode dijalankan
    awal: Kode
    kode_solusi: Kode
    daftar_cek: list[Cek] = Field(min_length=1)
    penjelasan: str
    contoh: Contoh | None = None


# Jenis slide yang boleh muncul di pelajaran klasik (dibedakan lewat field "kind")
Slide = Annotated[SlideMateri | PilihanGanda | IsianKosong | Susun | SlideKode, Field(discriminator="jenis")]
# Jenis soal yang boleh muncul di kuis ujian
Soal = Annotated[PilihanGanda | IsianKosong | Susun, Field(discriminator="jenis")]


# ---- Pelajaran ----


class PelajaranKlasik(ModelDasar):
    """Pelajaran klasik: kumpulan slide."""
    jenis: Literal["classic"]
    id: str
    daftar_slide: list[Slide] = Field(min_length=1)


class PelajaranStudio(ModelDasar):
    """Pelajaran studio: penjelasan, misi, dan editor kode."""
    jenis: Literal["studio"]
    id: str
    judul: str
    paragraf_belajar: list[str]
    poin: list[str] = []
    teks_misi: str
    kode_contoh: Kode
    catatan_misi: str
    data: Kode = ""
    masukan: list[str] = []  # isi input() palsu saat kode dijalankan
    awal: Kode
    teks_petunjuk: str
    kode_solusi: Kode
    daftar_cek: list[Cek] = Field(min_length=1)
    pesan_sukses: str
    contoh: Contoh | None = None


class Objektif(ModelDasar):
    """Satu objektif pada studi kasus ujian."""
    label: str
    daftar_cek: list[Cek] = Field(min_length=1)


class SpekUjian(ModelDasar):
    """Ujian akhir unit: beberapa kuis + satu studi kasus."""
    jenis: Literal["exam"]
    id: str
    id_unit: str
    judul: str
    judul_modul: str
    modul_tujuan: str | None = None
    detik: int = Field(gt=0)
    daftar_kuis: list[Soal] = Field(min_length=1)
    judul_kasus: str
    skenario_kasus: str
    data: Kode = ""  # dijalankan sebelum kode pelajar, tidak bisa diedit
    masukan: list[str] = []  # isi input() palsu saat kode dijalankan
    awal: Kode
    kode_solusi: Kode
    daftar_objektif: list[Objektif] = Field(min_length=1)
    contoh: Contoh | None = None


# Semua jenis pelajaran
Pelajaran = Annotated[PelajaranKlasik | PelajaranStudio | SpekUjian, Field(discriminator="jenis")]


# ---- Materi bacaan ----


class ItemRujukan(ModelDasar):
    """Satu baris referensi (label, contoh, penjelasan)."""
    label: str
    contoh: str
    deskripsi: str


class Bagian(ModelDasar):
    """Satu bagian dalam materi."""
    judul: str
    isi: str
    butir: list[ItemRujukan] = []
    kode: Kode | None = None
    jebakan: str | None = None


class MateriTopik(ModelDasar):
    """Materi lengkap untuk satu pelajaran."""
    id: str
    ringkasan: str
    tag: list[str]
    daftar_bagian: list[Bagian] = Field(min_length=1)
    area_coba: Kode


# ---- Kurikulum ----


class RujukanPelajaran(ModelDasar):
    """Data ringkas satu pelajaran di daftar kurikulum."""
    id: str
    judul: str
    is_ujian: bool = False


class Unit(ModelDasar):
    """Satu unit berisi beberapa pelajaran."""
    id: str
    judul: str
    warna: str
    nuansa: str
    daftar_pelajaran: list[RujukanPelajaran]


# Petunjuk terbuka setelah 3 kali salah, solusi setelah 6 kali salah
PETUNJUK_DI = 3
SOLUSI_DI = 6
