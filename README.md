<div align="center">

# pylearn-tui

**Belajar Python langsung dari terminal, dengan gaya interaktif ala Duolingo.**

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Textual](https://img.shields.io/badge/UI-Textual-1b8fcd)](https://textual.textualize.io/)
[![Pydantic](https://img.shields.io/badge/Data-Pydantic%20v2-e92063)](https://docs.pydantic.dev/)
[![Tests](https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white)](https://docs.pytest.org/)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)](#instalasi)

[Fitur](#fitur) · [Kurikulum](#kurikulum) · [Instalasi](#instalasi) · [Penggunaan](#penggunaan) · [Pengembangan](#pengembangan) · [Tim](#tim-kelompok-9)

</div>

---

## Tim Kelompok 9

| Nama | NIM |
|---|:---:|
| Faza Tammy Amanullah | 2607237 |
| Aditya Setiawan | 2606792 |
| Tubagus Muhammad Ivan Syah Winata Kusuma | 2602894 |
| Mutia Risnawati | 2603069 |
| Nabila Al Abidah | 2609130 |

## Fitur

**pylearn-tui** adalah aplikasi belajar Python berbasis terminal (TUI) yang dibangun dengan
[Textual](https://textual.textualize.io/). Seluruh antarmuka dan materi berbahasa Indonesia,
dan semuanya berjalan offline.

- **100 pelajaran dalam 10 unit**, dari variabel sampai fungsi, dengan jalur belajar bertahap
  dan pelajaran yang terkunci sampai pelajaran sebelumnya selesai.
- **Beragam bentuk soal**: pilihan ganda, isian (*cloze*), menyusun potongan kode, dan soal
  coding dengan editor bawaan.
- **Misi studio**: tab Materi dan tab Kode dengan editor, terminal, petunjuk, dan solusi yang
  terbuka bertahap setelah beberapa percobaan salah.
- **Ujian akhir tiap unit**: kuis bernyawa dengan batas waktu, lalu studi kasus berisi beberapa
  objektif yang dinilai otomatis.
- **Penilaian kode otomatis**: kode dijalankan di proses terpisah dengan batas waktu, lalu
  dicek lewat testcase, sintaks, dan keluaran.
- **Nyawa dan skor**: kesalahan mengurangi nyawa, dan tiap sesi berakhir dengan ringkasan
  hasil serta ulasan jawaban.
- **Kustomisasi tampilan**: 10 warna aksen (kuning sebagai bawaan) dan mode gelap / terang.
- **Progres tersimpan** otomatis, dan bisa direset dari layar utama.

## Kurikulum

| Unit | Topik | Pelajaran |
|:---:|---|:---:|
| 1 | Pengenalan dan Variabel | 10 |
| 2 | Tipe Data dan Konversi | 10 |
| 3 | Operator | 10 |
| 4 | Percabangan | 10 |
| 5 | Perulangan | 10 |
| 6 | String | 10 |
| 7 | List | 10 |
| 8 | Tuple dan Set | 10 |
| 9 | Dictionary | 10 |
| 10 | Fungsi | 10 |

Tiap unit berisi pelajaran klasik (slide materi dan soal), misi studio, dan satu ujian akhir.
Setiap pelajaran juga punya bahan bacaan tersendiri.

## Instalasi

**Prasyarat:** Python 3.11 atau lebih baru, dan terminal modern (Windows Terminal, iTerm2,
GNOME Terminal, dan sejenisnya).

```bash
# 1. Ambil kode
git clone <url-repositori>
cd pylearn-tui

# 2. (Disarankan) buat virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Pasang
pip install -e .
```

Untuk pengembangan, pasang juga dependensi tambahan: `pip install -e ".[dev]"`.

## Penggunaan

```bash
pylearn
```

Atau tanpa perintah terpasang: `python -m pylearn_tui`.

| Tombol | Fungsi |
|:---:|---|
| `d` | Ganti mode gelap / terang |
| `q` | Keluar dari aplikasi (di dalam pelajaran: minta konfirmasi dulu) |
| `Esc` | Tutup kartu pelajaran di jalur belajar |

Progres dan pengaturan disimpan di `state.json` pada folder data pengguna
(lokasinya mengikuti sistem operasi lewat [platformdirs](https://pypi.org/project/platformdirs/)).

### Ikon

Secara bawaan ikon memakai simbol Unicode biasa, jadi **tidak perlu font tambahan**. Kalau ingin
ikon yang lebih rapi, pasang [Nerd Font](https://www.nerdfonts.com/font-downloads) di terminalmu
lalu jalankan dengan:

```bash
PYLEARN_IKON=nerd pylearn          # Windows PowerShell: $env:PYLEARN_IKON="nerd"; pylearn
```

## Arsitektur

Logika dipisahkan dari tampilan supaya bisa diuji tanpa Textual.

```text
src/pylearn_tui/
