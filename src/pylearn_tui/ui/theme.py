"""Warna dan tema aplikasi."""
from textual.theme import Theme

# ---- Warna umum ----
GRAY = "#33506b"
GRAY_LIGHT = "#8fa8bf"
WHITE = "#ffffff"
NAVY = "#122333"
KELUARAN = "#bcd9f2"  # warna teks keluaran program

BLUE = "#1b8fcd"
RED = "#ff4b4b"
YELLOW = "#fece37"

# Hijau asli untuk status benar (Akurasi, Benar, Jawaban yang benar)
OK = "#58cc02"

# Warna aksen yang bisa dipilih di Pengaturan (nama -> kode warna).
# Nama yang disimpan di file pengguna adalah kunci di sini.
AKSEN = {
    "red": "#ff4b4b",
    "orange": "#ff9600",
    "amber": "#e0a000",
    "blue": "#1b8fcd",
    "teal": "#14b8a6",
    "yellow": "#fece37",
    "indigo": "#6366f1",
    "purple": "#a855f7",
    "pink": "#f472b6",
    "rose": "#f43f5e",
}
AKSEN_BAWAAN = "yellow"

# Lebar kolom isi untuk layar selain jalur belajar
KOLOM = 44


# --------------------------------------------------------------------------- #
# Tema: warna aksen + mode terang / gelap
# --------------------------------------------------------------------------- #
def buat_tema(dark: bool, accent: str) -> Theme:
    """Membuat tema Textual sesuai mode (gelap/terang) dan warna aksen."""
    if dark:
        return Theme(
            name=f"pl-d-{accent[1:]}",
            primary=accent,
            success=BLUE,
            error=RED,
            warning=YELLOW,
            background=NAVY,
            surface="#1a3148",
            panel="#2a4560",
            dark=True,
        )

    return Theme(
        name=f"pl-l-{accent[1:]}",
        primary=accent,
        success=BLUE,
        error=RED,
        warning=YELLOW,
        background="#ffffff",
        surface="#f4f4f4",
        panel="#d9d9d9",
        foreground="#3c3c3c",
        dark=False,
    )


# Warna tiap modul (sama dengan aturan CSS #unit-N di app.tcss):
# dasar = warna tile & popup, atas/bawah = tepi tile dan warna banner
MODUL_WARNA = [
    {"base": "#1b8fcd", "atas": "#4da8d8", "bawah": "#1570a0"},
    {"base": "#14a38b", "atas": "#48b7a5", "bawah": "#107f6c"},
    {"base": "#8f4fc4", "atas": "#a876d1", "bawah": "#703e99"},
    {"base": "#d9641e", "atas": "#e18650", "bawah": "#a94e17"},
    {"base": "#c43a6b", "atas": "#d1658c", "bawah": "#992d53"},
    {"base": "#2f7d4f", "atas": "#5d9a76", "bawah": "#25623e"},
    {"base": "#5566c9", "atas": "#7a88d5", "bawah": "#42509d"},
    {"base": "#8a6d1d", "atas": "#a68d4a", "bawah": "#6b5416"},
    {"base": "#b0473c", "atas": "#c06c63", "bawah": "#89372f"},
    {"base": "#3d7580", "atas": "#649199", "bawah": "#305b64"},
]
