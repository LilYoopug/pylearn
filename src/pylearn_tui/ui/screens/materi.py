"""Tab Materi (daftar topik per unit) dan layar pembaca materi."""
from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Label, Static, TextArea

from pylearn_tui.content.loader import muat_kurikulum, muat_materi
from pylearn_tui.core.progress import hitung_status
from pylearn_tui.ui.icons import IKON, ikon
from pylearn_tui.ui.theme import GRAY, GRAY_LIGHT, MODUL_WARNA, WHITE
from pylearn_tui.ui.widgets import AreaKode, SpandukLebar, label_spanduk, TERKUNCI, KotakKeluaran, kotak_kode, bilah_bawah, bilah_atas, warnai_blok, warnai_tag, warnai_kode, jalankan_di_panel, paksa_label


class SpandukMateri(SpandukLebar):
    """Kartu unit di tab Materi."""

    def __init__(self, judul, nomor):
        super().__init__(judul, nomor)
        self.add_class("materi-banner")

    def on_resize(self, event):
        event.prevent_default()  # jangan jalankan on_resize milik WideBanner
        width = max(event.size.width - 7, 10)
        self.label = label_spanduk(self.judul, width, self.PEMISAH)


class JudulTopik(Horizontal):
    """Baris topik yang bisa diklik: ikon status, judul + subjudul, dan panah."""

    def __init__(self, indeks, num, judul, sub, state, terbuka, warna):
        # Ikon dan warna sesuai status
        if state == "done":
            glif = IKON["check"]
        elif state == "now":
            glif = IKON["star"]
        else:
            glif = IKON["lock"]
        warna_glif = GRAY if state == "lock" else WHITE
        ubin = Static(Text(glif, style=f"bold {warna_glif}"), classes="ttile " + state)
        if state != "lock":
            warnai_blok(ubin, warna)

        # Judul dan subjudul
        gaya_judul = f"bold {GRAY_LIGHT}" if state == "lock" else "bold"
        teks = Static(Text.assemble((f"{num} {judul}\n", gaya_judul), (sub, "dim")), classes="ttext")

        # Panah buka/tutup
        ikon_panah = IKON["up"] if terbuka else IKON["down"]
        panah = Static(Text(ikon_panah, style=GRAY_LIGHT), classes="tarrow")

        super().__init__(ubin, teks, panah, classes="thead")
        self.indeks = indeks
        if terbuka:
            self.styles.border_top = ("hkey", warna["base"])

    def on_click(self):
        self.screen.query_one(TampilanMateri).buka_tutup(self.indeks)


class TampilanMateri(VerticalScroll):
    """Daftar topik. Hanya satu topik yang terbuka dalam satu waktu (accordion)."""

    indeks_terbuka = None  # id topik yang sedang terbuka

    def on_mount(self):
        self.set_interval(0.15, self.perbarui_panah)

    def perbarui_panah(self):
        """Tombol panah melayang: muncul saat topik saat ini tidak terlihat penuh."""
        tombol = self.screen.query_one("#jump-materi")
        kartu = self.query(".tcard.sekarang")
        if not kartu or not self.display or self.region.height == 0:
            tombol.remove_class("-show")
            return

        y = kartu.first().virtual_region.y - int(self.scroll_y)
        if 0 <= y and y + 3 <= self.region.height:
            tombol.remove_class("-show")
            return

        arah = "up" if y < 0 else "down"
        if getattr(tombol, "arah", None) != arah:
            tombol.arah = arah
            paksa_label(tombol, ikon(arah, WHITE))
        tombol.styles.offset = (self.region.right - 8, self.region.bottom - 4)
        tombol.add_class("-show")

    def lompat_ke_sekarang(self):
        kartu = self.query(".tcard.sekarang")
        if kartu:
            self.scroll_to_widget(kartu.first(), animate=True, center=True, top=False)

    def buka_tutup(self, id_pelajaran):
        """Membuka/menutup topik. Topik yang terkunci tidak bisa dibuka."""
        status = hitung_status(muat_kurikulum(), self.app.pengguna.completed)
        if status[id_pelajaran] == "locked":
            self.app.notify(TERKUNCI)
            return

        if self.indeks_terbuka == id_pelajaran:
            self.indeks_terbuka = None
        else:
            self.indeks_terbuka = id_pelajaran
        self.refresh(recompose=True)

    def compose(self) -> ComposeResult:
        daftar_unit = muat_kurikulum()
        status = hitung_status(daftar_unit, self.app.pengguna.completed)
        nama_keadaan = {"done": "done", "current": "now", "locked": "lock"}

        with Vertical(classes="mcol"):
            for no_unit, unit in enumerate(daftar_unit, 1):
                warna = MODUL_WARNA[no_unit - 1]
                yield SpandukMateri(unit.judul, no_unit - 1)

                for no_pelajaran, pelajaran in enumerate(unit.daftar_pelajaran, 1):
                    id_pelajaran = pelajaran.id
                    state = nama_keadaan[status[id_pelajaran]]
                    data = muat_materi(id_pelajaran)

                    # Subjudul sesuai status
                    if state == "lock":
                        sub = "Terkunci · selesaikan level sebelumnya"
                    else:
                        label = "Selesai" if state == "done" else "Level saat ini"
                        sub = f"{label} · {len(data.daftar_bagian)} bagian"

                    terbuka = self.indeks_terbuka == id_pelajaran and state != "lock"
                    kelas_kartu = "tcard open" if terbuka else "tcard"
                    if state == "now":
                        kelas_kartu += " sekarang"

                    with Vertical(classes=kelas_kartu) as kartu:
                        if terbuka:
                            for sisi in ("border_left", "border_right", "border_bottom"):
                                setattr(kartu.styles, sisi, ("tall", warna["base"]))
                        yield JudulTopik(id_pelajaran, f"{no_unit}.{no_pelajaran}", pelajaran.judul, sub, state, terbuka, warna)

                        if terbuka:
                            with Vertical(classes="tbody"):
                                yield Static(data.ringkasan, classes="sub", markup=False)
                                with Horizontal(classes="tags"):
                                    for tag in data.tag:
                                        pil = Static(tag, classes="tagpill", markup=False)
                                        warnai_tag(pil, warna)
                                        yield pil

                                tombol_baca = Button("BUKA MATERI", variant="primary", classes="openread")
                                tombol_baca.indeks = id_pelajaran
                                warnai_blok(tombol_baca, warna)
                                tombol_latihan = Button("LATIHAN", classes="openquiz")
                                tombol_latihan.indeks = id_pelajaran
                                yield Horizontal(tombol_baca, tombol_latihan, classes="two")


# --------------------------------------------------------------------------- #
# Pembaca materi
# --------------------------------------------------------------------------- #
class PembacaMateri(Screen):
    """Layar baca satu materi lengkap dengan contoh kode dan editor latihan."""

    def __init__(self, indeks):
        super().__init__()
        self.indeks = indeks

    def baris_tag(self, daftar_tag):
        """Membagi tag ke beberapa baris yang muat di kartu (Textual tidak punya flex-wrap)."""
        width = self.app.size.width
        lebar_kartu = 72 if width >= 100 else min(width, 44)
        tersedia_lebar = lebar_kartu - 2 - 2 - 2 - 3

        daftar_baris = []
        baris_sekarang = []
        terpakai = 0
        for tag in daftar_tag:
            tag = tag.strip()
            if not tag:
                continue
            lebar_tag = len(tag) + 2 + 1
            if baris_sekarang and terpakai + lebar_tag > tersedia_lebar:
                daftar_baris.append(baris_sekarang)
                baris_sekarang = []
                terpakai = 0
            baris_sekarang.append(tag)
            terpakai += lebar_tag

        if baris_sekarang:
            daftar_baris.append(baris_sekarang)
        return daftar_baris

    def cari_pelajaran(self, daftar_unit):
        """Mencari (nomor unit, nomor pelajaran, pelajaran, unit) untuk id yang sedang dibaca."""
        for no_unit, unit in enumerate(daftar_unit, 1):
            for no_pelajaran, pelajaran in enumerate(unit.daftar_pelajaran, 1):
                if pelajaran.id == self.indeks:
                    return no_unit, no_pelajaran, pelajaran, unit

    def compose(self) -> ComposeResult:
        daftar_unit = muat_kurikulum()
        no_unit, no_pelajaran, pelajaran, unit = self.cari_pelajaran(daftar_unit)
        data = muat_materi(self.indeks)

        # Urutan semua id pelajaran (untuk tombol Sebelumnya / Berikutnya)
        order = []
        for unit_itu in daftar_unit:
            for pelajaran_itu in unit_itu.daftar_pelajaran:
                order.append(pelajaran_itu.id)

        warna = MODUL_WARNA[no_unit - 1]

        with Vertical(classes="col"):
            kepala = Text()
            kepala.append(f"{no_unit}.{no_pelajaran}\n", style="dim bold")
            kepala.append(pelajaran.judul, style="bold")
            yield Horizontal(bilah_atas("back", "rd-back"), Static(kepala, classes="rd-title"), classes="topbar")

            with VerticalScroll(id="rbody"):
                # Pengantar
                with Vertical(classes="lesson rd-intro") as intro:
                    intro.styles.border = ("tall", warna["base"])
                    kicker = Label(unit.judul, classes="kicker")
                    kicker.styles.color = warna["atas"]
                    yield kicker
                    yield Label(pelajaran.judul, classes="card-title")
                    yield Static(data.ringkasan, classes="sub", markup=False)
                    for baris in self.baris_tag(data.tag):
                        with Horizontal(classes="tags rd-tags"):
                            for tag in baris:
                                pil = Static(tag, classes="tagpill", markup=False)
                                warnai_tag(pil, warna)
                                yield pil

                # Bagian-bagian materi
                for section in data.daftar_bagian:
                    with Vertical(classes="lesson"):
                        yield Label(section.judul, classes="card-title", markup=False)
                        yield Static(section.isi, classes="sub", markup=False)

                        for item in section.butir:
                            baris = Text.assemble(f"{item.label}  (", warnai_kode(item.contoh), f"): {item.deskripsi}")
                            yield Static(baris, classes="sub", markup=False)

                        if section.kode:
                            yield kotak_kode(section.kode)
                            tombol_jalan = Button(ikon("play", WHITE) + Text("  Jalankan Contoh"), classes="run-ex")
                            tombol_jalan.kode = section.kode
                            yield tombol_jalan
                            yield KotakKeluaran(classes="outbox hidden")

                        if section.jebakan:
                            yield Static(f"Awas: {section.jebakan}", classes="why", markup=False)

                # Editor untuk mencoba sendiri
                with Vertical(classes="card edcard"):
                    yield Label("Coba Sendiri", classes="card-title")
                    yield AreaKode(data.area_coba, id="sandbox", show_line_numbers=True)
                    tombol_coba = Button(ikon("play", WHITE) + Text("  JALANKAN KODE"), id="sb-run", variant="primary")
                    warnai_blok(tombol_coba, warna)
                    yield tombol_coba
                    yield KotakKeluaran(classes="outbox hidden", id="sb-out")

        tombol_latihan = Button("LATIHAN", id="rd-quiz", variant="primary")
        warnai_blok(tombol_latihan, warna)
        yield bilah_bawah(
            Button("SEBELUMNYA", id="rd-prev", disabled=self.indeks == order[0]),
            tombol_latihan,
            Button("BERIKUTNYA", id="rd-next", disabled=self.indeks == order[-1]),
        )

    @on(Button.Pressed, "#rd-back")
    def kembali(self):
        self.app.pop_screen()

    @on(Button.Pressed, ".run-ex")
    def jalankan_contoh(self, event):
        """Menjalankan contoh kode pada satu bagian materi."""
        box = event.button.parent.query_one(".outbox", KotakKeluaran)
        jalankan_di_panel(box, event.button.kode)

    @on(Button.Pressed, "#sb-run")
    def jalankan_sandbox(self):
        """Menjalankan kode di editor 'Coba Sendiri'."""
        box = self.query_one("#sb-out", KotakKeluaran)
        kode = self.query_one("#sandbox", TextArea).text
        jalankan_di_panel(box, kode)

    @on(Button.Pressed, "#rd-quiz")
    def kuis(self):
        self.app.pop_screen()
        self.app.mulai_pelajaran(self.indeks)

    @on(Button.Pressed, "#rd-next, #rd-prev")
    def langkah(self, event):
        """Pindah ke materi sebelumnya / berikutnya (kalau tidak terkunci)."""
        daftar_unit = muat_kurikulum()
        order = []
        for unit in daftar_unit:
            for pelajaran in unit.daftar_pelajaran:
                order.append(pelajaran.id)

        if event.button.id == "rd-next":
            new_id = order[order.index(self.indeks) + 1]
        else:
            new_id = order[order.index(self.indeks) - 1]

        status = hitung_status(daftar_unit, self.app.pengguna.completed)
        if status[new_id] == "locked":
            self.app.notify(TERKUNCI)
            return
        self.app.switch_screen(PembacaMateri(new_id))
