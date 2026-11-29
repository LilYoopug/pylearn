"""Tab Pengaturan: nama, tema, warna aksen, dan reset progres."""
from textual.app import ComposeResult
from textual.color import Color
from textual.containers import Grid, Horizontal, Vertical, VerticalScroll
from textual.widgets import Button, Input, Label

from pylearn_tui.ui.icons import ikon
from pylearn_tui.ui.theme import AKSEN, WHITE


def buat_kotak_warna(color, terpilih):
    """Membuat tombol kotak warna aksen. `picked` = True kalau warna ini sedang dipakai."""
    if terpilih:
        tombol = Button(ikon("check", WHITE), classes="swatch -picked")
    else:
        tombol = Button("", classes="swatch")

    tombol.accent = color
    tombol.styles.background = color

    # Efek timbul seperti tombol Gelap / Terang: tepi atas terang, tepi bawah gelap
    base = Color.parse(color)
    light = base.lighten(0.2)
    dark = base.darken(0.25)

    if terpilih:
        # Yang dipilih tampak "tertekan": efek timbulnya dibalik
        tombol.styles.border_top = ("tall", dark)
        tombol.styles.border_bottom = ("tall", light)
    else:
        tombol.styles.border_top = ("tall", light)
        tombol.styles.border_bottom = ("tall", dark)
    return tombol


class TampilanPengaturan(VerticalScroll):
    """Isi tab Pengaturan."""

    def compose(self) -> ComposeResult:
        pengaturan = self.app.pengaturan

        with Vertical(classes="mcol"):
            # Kartu nama
            with Vertical(classes="card"):
                yield Label("Nama", classes="card-title")
                with Horizontal(classes="two"):
                    yield Input(pengaturan.name, id="name-in")
                    yield Button("SIMPAN", id="name-save", disabled=True)

            # Kartu tema
            with Vertical(classes="card"):
                yield Label("Tema", classes="card-title")
                with Horizontal(classes="two"):
                    if pengaturan.dark:
                        yield Button("Gelap", id="th-dark", variant="primary")
                        yield Button("Terang", id="th-light", variant="default")
                    else:
                        yield Button("Gelap", id="th-dark", variant="default")
                        yield Button("Terang", id="th-light", variant="primary")

            # Kartu warna aksen
            with Vertical(classes="card"):
                yield Label("Aksen", classes="card-title")
                with Grid(id="swatches"):
                    for color in AKSEN.values():
                        yield buat_kotak_warna(color, color == pengaturan.accent)

            # Kartu reset
            with Vertical(classes="card"):
                yield Label("Progres", classes="card-title")
                yield Button("RESET PROGRES", id="reset", variant="error")
