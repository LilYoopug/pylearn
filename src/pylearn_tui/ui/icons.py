"""Ikon Nerd Font yang dipakai di seluruh aplikasi."""
from rich.text import Text

# Glyph Nerd Font dihitung 1 sel oleh terminal, tetapi kebanyakan font menggambarnya
# selebar ~2 sel (melebar ke sel kosong di sebelahnya). Karena itu, kalau WIDE_ICONS = True,
# tile dibuat selebar 8 supaya ikon tepat di tengah.
# Ubah ke False kalau memakai font varian "Nerd Font Mono" (glyph dipaksa 1 sel): tile jadi 7.
IKON_LEBAR = True

# Mode ikon: "unicode" (default, tanpa font tambahan) atau "nerd" (butuh Nerd Font).
# Pilih lewat variabel lingkungan:  PYLEARN_IKON=nerd
import os
MODE = os.environ.get("PYLEARN_IKON", "unicode").lower()

IKON_NERD = {
    "star": "\uf005", "lock": "\uf023", "skip": "\uf04e", "term": "\uf120",
    "home": "\uf015", "book": "\uf02d", "gear": "\uf013", "check": "\uf00c",
    "heart": "\uf004", "close": "\uf00d", "back": "\uf060", "trophy": "\uf091",
    "warn": "\uf071", "play": "\uf04b", "cross": "\uf00d", "target": "\uf140",
    "info": "\uf06a", "copy": "\uf0c5", "reset": "\uf0e2", "down": "\uf063",
    "up": "\uf062",
}

# Pengganti Unicode biasa (1 sel, ada di hampir semua font monospace)
IKON_UNICODE = {
    "star": "★", "lock": "⊠", "skip": "»", "term": "❯",
    "home": "⌂", "book": "▤", "gear": "⚙", "check": "✓",
    "heart": "♥", "close": "✕", "back": "←", "trophy": "♛",
    "warn": "⚠︎", "play": "►", "cross": "✕", "target": "◎",
    "info": "●", "copy": "❐", "reset": "↺", "down": "▾",
    "up": "▴",
}

if MODE == "nerd":
    IKON = IKON_NERD
else:
    IKON = IKON_UNICODE
    IKON_LEBAR = False  # glyph Unicode biasa 1 sel -> tile selebar 7


def ikon(name, color):
    """Mengembalikan ikon berwarna (tebal) dalam bentuk teks Rich."""
    return Text(IKON[name], style=f"bold {color}")
