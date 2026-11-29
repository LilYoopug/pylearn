"""Layar utama: tiga tab (Belajar, Materi, Pengaturan) dan kartu popup level."""
import textwrap

from rich.text import Text
from textual import on
from textual.binding import Binding
from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, ContentSwitcher, Footer, Input, Label

from pylearn_tui.ui.components import DialogKonfirmasi
from pylearn_tui.ui.icons import ikon
from pylearn_tui.ui.screens.learn import TombolLompat, TampilanBelajar, KartuPopup
from pylearn_tui.ui.screens.materi import TampilanMateri, PembacaMateri
from pylearn_tui.ui.screens.settings import TampilanPengaturan
from pylearn_tui.ui.theme import GRAY_LIGHT, NAVY, WHITE
from pylearn_tui.ui.widgets import paksa_label


class LayarUtama(Screen):
    """Layar utama aplikasi."""

    BINDINGS = [Binding("escape", "close_card", "Tutup", show=False)]

    # Daftar tab: (kode, nama ikon, judul)
    TAB = [
        ("learn", "home", "Belajar"),
        ("materi", "book", "Materi"),
        ("settings", "gear", "Pengaturan"),
    ]

    ditahan = None         # tile yang sedang ditahan (kartu popup terbuka)
    pelajaran_kartu = None  # id pelajaran yang akan dibuka dari kartu popup
    LEBAR_KARTU = 30
    TINGGI_KARTU = 8          # dihitung ulang tiap kartu (judul + subjudul + tombol + jarak)

    def compose(self) -> ComposeResult:
        with Horizontal(id="shell"):
            # Sidebar (dipakai di layar lebar)
            with Vertical(id="side"):
                for i, (kunci, icon_name, judul) in enumerate(self.TAB):
                    is_first = i == 0
                    variant = "primary" if is_first else "default"
                    yield Button(self.label_sisi(icon_name, judul, is_first),
                                 id=f"side-{kunci}", classes="snav", variant=variant)

            # Isi utama
            with Vertical(id="mainbody"):
                yield Label("Belajar", id="head")
                with ContentSwitcher(initial="learn", id="views"):
                    yield TampilanBelajar(id="learn")
                    yield TampilanMateri(id="materi", classes="center")
                    yield TampilanPengaturan(id="settings", classes="center")

                # Navigasi bawah (dipakai di layar sempit)
                daftar_tombol_nav = []
                for i, (kunci, icon_name, judul) in enumerate(self.TAB):
                    is_first = i == 0
                    if is_first:
                        color = NAVY
                        variant = "primary"
                    else:
                        color = GRAY_LIGHT
                        variant = "default"
                    daftar_tombol_nav.append(Button(ikon(icon_name, color), id=f"nav-{kunci}",
                                              classes="nav", variant=variant))
                yield Container(Horizontal(*daftar_tombol_nav, id="nav"), id="nav-wrap")

        yield KartuPopup(id="card")
        yield TombolLompat(ikon("down", WHITE), id="jump")
        yield TombolLompat(ikon("down", WHITE), id="jump-materi")
        yield Footer()

    @staticmethod
    def label_sisi(icon_name, judul, active):
        """Label tombol sidebar: ikon + judul (warna beda kalau tab aktif)."""
        color = NAVY if active else GRAY_LIGHT
        return ikon(icon_name, color) + Text(f"  {judul}", style=f"bold {color}")

    async def on_screen_resume(self):
        """Saat layar ini tampil lagi (misal setelah selesai pelajaran), muat ulang isinya."""
        for view in (TampilanBelajar, TampilanMateri, TampilanPengaturan):
            await self.query_one(view).recompose()

    # ---- Berpindah tab ----
    @on(Button.Pressed, ".nav, .snav")
    def pindah_tab(self, event):
        kunci = event.button.id.rsplit("-", 1)[1]  # "nav-learn" -> "learn"
        self.tutup_kartu()
        self.query_one("#views", ContentSwitcher).current = kunci

        for kunci_tab, icon_name, judul in self.TAB:
            tombol_nav = self.query_one(f"#nav-{kunci_tab}", Button)
            tombol_sisi = self.query_one(f"#side-{kunci_tab}", Button)
            active = kunci_tab == kunci

            if active:
                tombol_nav.variant = "primary"
                tombol_sisi.variant = "primary"
            else:
                tombol_nav.variant = "default"
                tombol_sisi.variant = "default"

            color = NAVY if active else GRAY_LIGHT
            paksa_label(tombol_nav, ikon(icon_name, color))
            paksa_label(tombol_sisi, self.label_sisi(icon_name, judul, active))

            if active:
                self.query_one("#head", Label).update(judul)

    # ---- Tile jalur belajar dan kartu popup ----
    @on(Button.Pressed, ".tile")
    def ubin_ditekan(self, event):
        ubin = event.button
        self.tutup_kartu()

        if not ubin.kartu:
            self.app.notify(ubin.pesan)
            return

        self.lompat_ke = ubin.lompat
        self.ditahan = ubin
        if ubin.kartu[3] == "gray":
            self.pelajaran_kartu = "locked"
        else:
            self.pelajaran_kartu = ubin.pelajaran

        baris_subjudul = textwrap.wrap(ubin.kartu[1], self.LEBAR_KARTU - 4)
        self.TINGGI_KARTU = 7 + len(baris_subjudul)
        ubin.add_class("-active")

        # Kartu selalu muncul tepat DI BAWAH tile-nya: kalau tidak muat, gulir jalur ke atas dulu
        need = ubin.region.bottom + 1 + self.TINGGI_KARTU - (self.size.height - 5)
        if need > 0:
            for ancestor in ubin.ancestors:
                if isinstance(ancestor, VerticalScroll):
                    ancestor.scroll_relative(y=need, animate=False, immediate=True)
                    break

        self.set_timer(0.05, lambda: self.letakkan_kartu(ubin))

    def letakkan_kartu(self, ubin):
        """Menaruh kartu popup di dekat tile."""
        if self.ditahan is not ubin:
            return

        # Rata tengah terhadap tile, tapi tidak keluar dari layar
        x = ubin.region.x + ubin.region.width // 2 - self.LEBAR_KARTU // 2
        x = max(0, min(x, self.size.width - self.LEBAR_KARTU))
        y = ubin.region.bottom + 1

        # Kalau di bawah tidak muat (ujung jalur), buka di atas tile
        if y + self.TINGGI_KARTU > self.size.height - 1:
            y = max(0, ubin.region.y - 1 - self.TINGGI_KARTU)

        judul, subjudul, button_text, color = ubin.kartu
        self.query_one("#card", KartuPopup).tampilkan(judul, subjudul, button_text, color, x, y)

    @on(Button.Pressed, "#jump")
    def lompat(self, event):
        event.stop()
        self.tutup_kartu()
        self.query_one(TampilanBelajar).lompat_ke_sekarang()

    @on(Button.Pressed, "#card-go")
    def kartu_lanjut(self):
        id_pelajaran = self.pelajaran_kartu
        self.tutup_kartu()
        if id_pelajaran == "locked":
            return
        self.app.mulai_pelajaran(id_pelajaran, self.lompat_ke)

    def on_click(self, event):
        """Klik di luar kartu menutup kartu."""
        kartu = self.query_one("#card")
        klik_dalam_kartu = kartu in event.widget.ancestors_with_self
        klik_ubin = getattr(event.widget, "kartu", None)
        if not klik_dalam_kartu and not klik_ubin:
            self.tutup_kartu()

    def tutup_kartu(self):
        """Menutup kartu popup dan melepas tile yang ditahan."""
        self.query_one("#card").remove_class("-open")
        if self.ditahan:
            self.ditahan.remove_class("-active")
            self.ditahan = None

    def action_close_card(self):
        self.tutup_kartu()

    # ---- Tab Materi ----
    @on(Button.Pressed, ".openread")
    def buka_materi(self, event):
        self.app.push_screen(PembacaMateri(event.button.indeks))

    @on(Button.Pressed, ".openquiz")
    def kuis(self, event):
        self.app.mulai_pelajaran(event.button.indeks)

    # ---- Tab Pengaturan ----
    @on(Button.Pressed, "#jump-materi")
    def lompat_materi(self, event):
        event.stop()
        self.query_one(TampilanMateri).lompat_ke_sekarang()

    @on(Input.Changed, "#name-in")
    def nama_diubah(self, event):
        name = event.value.strip()
        self.query_one("#name-save", Button).disabled = not name or name == self.app.pengaturan.name

    @on(Button.Pressed, "#name-save")
    def simpan_nama(self, event):
        name = self.query_one("#name-in", Input).value.strip()
        if name:
            self.app.pengaturan.name = name
            self.app.notify("Nama tersimpan")
            event.button.disabled = True

    @on(Button.Pressed, "#th-dark, #th-light")
    async def theme(self, event):
        self.app.pengaturan.dark = event.button.id == "th-dark"
        self.app.pasang_tema()
        await self.query_one(TampilanPengaturan).recompose()

    @on(Button.Pressed, ".swatch")
    async def accent(self, event):
        self.app.pengaturan.accent = event.button.accent
        self.app.pasang_tema()
        await self.query_one(TampilanPengaturan).recompose()

    @on(Button.Pressed, "#reset")
    def atur_ulang(self):
        def setelah(ya):
            if ya:
                self.app.atur_ulang()

        self.app.push_screen(DialogKonfirmasi("Hapus semua progres? Ini tidak bisa dibatalkan.", "YA, HAPUS", "BATAL"), setelah)
