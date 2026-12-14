"""Layar pertama kali: isi nama panggilan lalu pilih tingkat kemampuan."""
import textwrap

from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Button, Input, Label, Static

from pylearn_tui.content.loader import muat_kurikulum
from pylearn_tui.ui.screens.main import LayarUtama
from pylearn_tui.ui.theme import KOLOM
from pylearn_tui.ui.widgets import Bilah, bilah_bawah, bilah_atas

# Jumlah unit yang dilewati lewat ujian lompat, per tingkat kemampuan.
LOMPAT_TINGKAT = {"Menengah": 2, "Mahir": 4}


class LayarAwal(Screen):
    """Langkah 1: mengisi nama panggilan."""

    def compose(self) -> ComposeResult:
        with Vertical(classes="col"):
            bilah = Bilah(0.33)
            yield Horizontal(bilah, classes="topbar")
            yield Label("Siapa nama panggilanmu?", classes="h1")
            yield Label("Pilih nama panggilan untuk perjalanan belajar Python-mu.", classes="sub")
            yield Input(placeholder="Masukkan nama panggilan...", id="nick")
            yield Static(classes="grow")
        yield bilah_bawah(Button("LANJUT", id="ob-go", variant="primary", disabled=True))

    def on_mount(self) -> None:
        self.query_one("#nick", Input).focus()

    @on(Input.Changed, "#nick")
    def berubah(self, event):
        """Tombol LANJUT aktif hanya kalau nama tidak kosong."""
        self.query_one("#ob-go", Button).disabled = not event.value.strip()

    @on(Input.Submitted, "#nick")
    @on(Button.Pressed, "#ob-go")
    def lanjut(self):
        """Simpan nama lalu pindah ke langkah 2."""
        name = self.query_one("#nick", Input).value.strip()
        if name:
            self.app.pengaturan.name = name
            self.app.switch_screen(LayarTingkat())


class LayarTingkat(Screen):
    """Langkah 2: memilih tingkat kemampuan Python."""

    PILIHAN = [
        ("Pemula", "Baru mengenal Python atau ingin mulai dari awal."),
        ("Menengah", "Sudah terbiasa dengan print(), variabel, dan tipe data."),
        ("Mahir", "Menguasai operator dan if / else."),
    ]

    pilihan_tingkat = None  # tingkat yang sedang dipilih

    def compose(self) -> ComposeResult:
        with Vertical(classes="col"):
            bilah = Bilah(0.66)
            yield Horizontal(bilah_atas("back", "tier-back"), bilah, classes="topbar")
            yield Label("Sejauh mana level Python-mu?", classes="h1")
            yield Label("Pilih tingkat pemahamanmu saat ini untuk langsung menuju level tersebut.", classes="sub")

            for judul, deskripsi in self.PILIHAN:
                label = Text()
                label.append(f" {judul}\n", style="bold")
                dibungkus = textwrap.fill(deskripsi, KOLOM - 6)
                label.append(textwrap.indent(dibungkus, " "), style="dim")

                tombol = Button(label, classes="tier")
                tombol.tingkat = judul
                yield tombol

            yield Static(classes="grow")
        yield bilah_bawah(Button("LANJUT", id="tier-go", variant="primary", disabled=True))

    @on(Button.Pressed, "#tier-back")
    def kembali(self):
        self.app.switch_screen(LayarAwal())

    @on(Button.Pressed, ".tier")
    def pilih(self, event):
        """Hanya menandai pilihan; tombol LANJUT yang menyimpannya."""
        self.pilihan_tingkat = event.button.tingkat
        for tombol in self.query(".tier"):
            tombol.set_class(tombol is event.button, "-picked")
        self.query_one("#tier-go", Button).disabled = False

    @on(Button.Pressed, "#tier-go")
    def lanjut(self):
        """Simpan pilihan, buka layar utama, dan langsung ke ujian kalau bukan Pemula."""
        if not self.pilihan_tingkat:
            return

        self.app.pengaturan.tingkat = self.pilihan_tingkat
        self.app.pengguna.onboarded = True
        self.app.simpan()
        self.app.switch_screen(LayarUtama())

        # Menengah dan Mahir langsung diarahkan ke ujian untuk melompati unit.
        # Id diambil dari kurikulum supaya penggantian nama berkas tidak merusaknya.
        jumlah_dilewati = LOMPAT_TINGKAT.get(self.pilihan_tingkat)
        if jumlah_dilewati:
            kurikulum = muat_kurikulum()
            ujian = kurikulum[jumlah_dilewati - 1].daftar_pelajaran[-1]
            self.app.mulai_pelajaran(ujian.id, kurikulum[jumlah_dilewati].id)
