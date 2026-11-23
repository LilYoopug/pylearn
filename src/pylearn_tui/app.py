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
from pylearn_tui.ui.screens.onboarding import LayarAwal
from pylearn_tui.ui.theme import AKSEN, AKSEN_BAWAAN, buat_tema


class Pengaturan:
    """Pembungkus data pengguna: setiap nilai diubah, langsung disimpan ke file."""

    tingkat = ""  # tingkat kemampuan yang dipilih saat onboarding (tidak disimpan)

    def __init__(self, app):
        self.app = app

    def _atur(self, kunci, value):
        """Mengubah satu data pengguna lalu menyimpannya."""
        setattr(self.app.pengguna, kunci, value)
        self.app.simpan()

    # ---- nama ----
    @property
    def name(self):
        return self.app.pengguna.name

    @name.setter
    def name(self, value):
        self._atur("name", value)

    # ---- mode gelap / terang ----
    @property
    def dark(self):
        return self.app.pengguna.theme == "dark"

    @dark.setter
    def dark(self, value):
        if value:
            self._atur("theme", "dark")
        else:
            self._atur("theme", "light")

    # ---- warna aksen (disimpan sebagai nama, dipakai sebagai kode warna) ----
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
    # Seleksi teks bawaan Textual dimatikan: klik pada widget yang sedang disusun ulang
    # membuat aplikasi crash (container = None di screen._forward_event).
    ALLOW_SELECT = False
    ENABLE_COMMAND_PALETTE = False
    BINDINGS = [Binding("d", "toggle_mode", "Tema", show=False), ("q", "quit", "Keluar")]

    def __init__(self, lokasi_simpan: Path | None = None):
        super().__init__()
        self.lokasi_simpan = lokasi_simpan
        self.pengguna = store.muat(lokasi_simpan)
        self.pengaturan = Pengaturan(self)

    def on_mount(self):
        """Dipanggil saat aplikasi mulai: pasang tema lalu buka layar pertama."""
        self.pasang_tema()
        if self.pengguna.onboarded:
            self.push_screen(LayarUtama())
        else:
            self.push_screen(LayarAwal())

    def simpan(self):
        """Menyimpan data pengguna ke file."""
        if not store.simpan(self.pengguna, self.lokasi_simpan):
            self.notify("Progres gagal disimpan (cek ruang disk / izin folder).", severity="error")

    def tandai_selesai(self, ids):
        """Menandai pelajaran-pelajaran dengan id di `ids` sebagai selesai."""
        for id_pelajaran in ids:
            if id_pelajaran not in self.pengguna.completed:
                self.pengguna.completed.append(id_pelajaran)
        self.simpan()

    def atur_ulang(self):
        """Menghapus progres dan mengembalikan warna aksen ke bawaan (mode gelap/terang tetap), lalu kembali ke onboarding."""
        self.pengguna = store.DataPengguna(theme=self.pengguna.theme)
        self.simpan()
        self.pasang_tema()
        self.switch_screen(LayarAwal())

    def pasang_tema(self):
        """Membuat dan memasang tema sesuai mode gelap/terang dan warna aksen."""
        theme = buat_tema(self.pengaturan.dark, self.pengaturan.accent)
        self.register_theme(theme)
        self.theme = theme.name

    def action_toggle_mode(self):
        """Tombol 'd': ganti mode gelap/terang."""
        self.pengaturan.dark = not self.pengaturan.dark
        self.pasang_tema()

    def mulai_pelajaran(self, id_pelajaran, lompat=None):
        """Membuka layar yang sesuai dengan jenis pelajaran."""
        pelajaran = muat_pelajaran(id_pelajaran)

        if pelajaran.jenis == "exam":
            self.push_screen(LayarPengantarUjian(pelajaran, lompat))
        elif pelajaran.jenis == "studio":
            self.push_screen(LayarStudio(pelajaran))
        else:
            self.push_screen(LayarPelajaran(pelajaran))

    def lanjut_berikutnya(self, id_pelajaran):
        """Menutup layar hasil lalu membuka level sesudah `id_pelajaran` (kalau masih ada)."""
        berikutnya = id_berikutnya(muat_kurikulum(), id_pelajaran)
        self.pop_screen()
        if berikutnya:
            self.mulai_pelajaran(berikutnya)

    def mulai_ujian(self, spek, lompat=None):
        """Memulai ujian (mengganti layar pengantar ujian)."""
        self.switch_screen(LayarUjian(spek, lompat))

    def on_resize(self, event):
        """Memberi kelas CSS sesuai lebar terminal: '-desk' (lebar) atau '-mob' (sempit)."""
        is_wide = event.size.width >= 100
        self.set_class(is_wide, "-desk")
        self.set_class(not is_wide, "-mob")
