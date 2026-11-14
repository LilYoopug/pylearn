"""Kelas utama aplikasi PyLearn."""
from pathlib import Path

from textual.app import App
from textual.binding import Binding

from pylearn_tui.content.loader import muat_kurikulum, muat_pelajaran
from pylearn_tui.core.progress import id_berikutnya
from pylearn_tui.services import store
from pylearn_tui.ui.screens.exam import LayarPengantarUjian, LayarUjian
from pylearn_tui.ui.screens.lesson import LayarPelajaran, LayarStudio
from pylearn_tui.ui.screens.main import LayarUtama
from pylearn_tui.ui.theme import AKSEN, AKSEN_BAWAAN, buat_tema


class Pengaturan:
    """Pembungkus data pengguna: setiap nilai diubah, langsung disimpan ke file."""

    tingkat = ""

    def __init__(self, app):
        self.app = app

    def _atur(self, kunci, value):
        setattr(self.app.pengguna, kunci, value)
        self.app.simpan()

    @property
    def name(self):
        return self.app.pengguna.name

    @name.setter
    def name(self, value):
        self._atur("name", value)

    @property
    def dark(self):
        return self.app.pengguna.theme == "dark"

    @dark.setter
    def dark(self, value):
        self._atur("theme", "dark" if value else "light")

    @property
    def accent(self):
        name = self.app.pengguna.accent
        return AKSEN.get(name, AKSEN[AKSEN_BAWAAN])

    @accent.setter
    def accent(self, color):
        for name, kode in AKSEN.items():
            if kode == color:
                self._atur("accent", name)
                return


class PyLearn(App):
    """Aplikasi utama. Mengatur layar, tema, dan penyimpanan progres."""

    CSS_PATH = Path(__file__).parent / "ui" / "app.tcss"
    AUTO_FOCUS = ""
    ALLOW_SELECT = False
    ENABLE_COMMAND_PALETTE = False
    BINDINGS = [Binding("d", "toggle_mode", "Tema", show=False), ("q", "quit", "Keluar")]

    def __init__(self, lokasi_simpan: Path | None = None):
        super().__init__()
        self.lokasi_simpan = lokasi_simpan
        self.pengguna = store.muat(lokasi_simpan)
        self.pengaturan = Pengaturan(self)

    def on_mount(self):
        self.pasang_tema()
        self.push_screen(LayarUtama())

    def simpan(self):
        if not store.simpan(self.pengguna, self.lokasi_simpan):
            self.notify("Progres gagal disimpan (cek ruang disk / izin folder).", severity="error")

    def tandai_selesai(self, ids):
        for id_pelajaran in ids:
            if id_pelajaran not in self.pengguna.completed:
                self.pengguna.completed.append(id_pelajaran)
        self.simpan()

    def pasang_tema(self):
        theme = buat_tema(self.pengaturan.dark, self.pengaturan.accent)
        self.register_theme(theme)
        self.theme = theme.name

    def action_toggle_mode(self):
        self.pengaturan.dark = not self.pengaturan.dark
        self.pasang_tema()

    def mulai_pelajaran(self, id_pelajaran, lompat=None):
        pelajaran = muat_pelajaran(id_pelajaran)
        if pelajaran.jenis == "exam":
            self.push_screen(LayarPengantarUjian(pelajaran, lompat))
        elif pelajaran.jenis == "studio":
            self.push_screen(LayarStudio(pelajaran))
        else:
            self.push_screen(LayarPelajaran(pelajaran))

    def lanjut_berikutnya(self, id_pelajaran):
        berikutnya = id_berikutnya(muat_kurikulum(), id_pelajaran)
        self.pop_screen()
        if berikutnya:
            self.mulai_pelajaran(berikutnya)

    def mulai_ujian(self, spek, lompat=None):
        self.switch_screen(LayarUjian(spek, lompat))
