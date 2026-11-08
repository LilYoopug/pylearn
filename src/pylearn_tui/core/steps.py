"""Mengubah slide/soal dari file konten menjadi "langkah" yang dipakai layar belajar.

Logika murni (tanpa Textual): mengacak urutan pilihan dan menyusun objek langkah.
"""
import random
from dataclasses import dataclass


def acak(daftar, tolak=None):
    """Salinan `daftar` dengan urutan diacak.

    Isi file konten selalu menulis jawaban benar di depan; kalau urutannya dibawa
    mentah ke layar, jawabannya tinggal ditebak dari posisi. `tolak` = urutan yang
    tidak boleh muncul (mis. susunan yang kebetulan sudah benar).
    """
    hasil = list(daftar)
    for _ in range(20):
        random.shuffle(hasil)
        if tolak is None or hasil[:len(tolak)] != list(tolak):
            break
    return hasil


@dataclass
class Langkah:
    """Bagian yang dimiliki semua jenis langkah.

    `jenis` = "study" | "choice" | "cloze" | "arrange" | "code" (sama dengan jenis slide).
    `why` = penjelasan, `prompt` = teks soal, `good` = pesan saat jawaban benar.
    """
    jenis: str
    why: str
    prompt: str
    good: str


@dataclass
class LangkahStudi(Langkah):
    title: str
    text: str
    code: str


@dataclass
class LangkahPilihan(Langkah):
    code: str
    options: list
    answer: int          # nomor pilihan yang benar (setelah diacak)


@dataclass
class LangkahIsian(Langkah):
    pre: str             # teks sebelum bagian kosong
    post: str            # teks sesudah bagian kosong
    chips: list
    answer: str
    code: str            # baris lain di luar bagian kosong ("" kalau tidak ada)


@dataclass
class LangkahSusun(Langkah):
    tokens: list         # potongan yang sudah diacak
    answer: list         # urutan potongan yang benar


@dataclass
class LangkahKode(Langkah):
    checks: list
    data: str
    masukan: list
    start: str
    goal: str
    contoh: object


def ke_langkah(slide):
    """Mengubah satu slide/soal menjadi objek langkah (satu kelas per jenis slide)."""
    umum = {
        "jenis": slide.jenis,
        "why": getattr(slide, "penjelasan", None) or "",
        "prompt": getattr(slide, "soal", ""),
        "good": "Tepat!",  # pesan saat jawaban benar
    }

    if slide.jenis == "study":
        teks = slide.isi
        if slide.tips:
            teks += f"\n\n{slide.tips}"
        return LangkahStudi(**umum, title=slide.judul, text=teks, code=slide.kode)

    if slide.jenis == "choice":
        pilihan = acak(slide.opsi)
        return LangkahPilihan(
            **umum,
            code=slide.kode or "",
            options=pilihan,
            answer=pilihan.index(slide.jawaban),
        )

    if slide.jenis == "cloze":
        daftar_baris = slide.kode.split("\n")

        # Cari baris yang berisi bagian kosong ___
        blank_line = 0
        for nomor, baris in enumerate(daftar_baris):
            if "___" in baris:
                blank_line = nomor
                break

        # Pisahkan teks sebelum dan sesudah ___
        pre, post = daftar_baris[blank_line].split("___", 1)

        # Baris lain (selain baris kosong) ditampilkan sebagai kotak kode terpisah
        other_lines = daftar_baris[:blank_line] + daftar_baris[blank_line + 1:]
        return LangkahIsian(
            **umum,
            pre=pre,
            post=post,
            chips=acak(slide.opsi),
            answer=slide.jawaban,
            code=slide.kode if other_lines else "",
        )

    if slide.jenis == "arrange":
        return LangkahSusun(
            **umum,
            tokens=acak(slide.potongan, tolak=slide.jawaban),
            answer=slide.jawaban,
        )

    # slide kode
    umum["prompt"] = slide.soal
    return LangkahKode(
        **umum,
        checks=slide.daftar_cek,
        data=slide.data,
        masukan=slide.masukan,
        start=slide.awal,
        goal=slide.tujuan,
        contoh=slide.contoh,
    )


def gabung_data(data: str, kode: str) -> str:
    """Kode lengkap: baris data terkunci diikuti kode."""
    return f"{data}\n{kode}" if data else kode
