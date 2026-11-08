"""Tab Belajar: jalur level bergaya Duolingo beserta kartu popup pelajaran."""
from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Container, Grid, Horizontal, Vertical, VerticalScroll
from textual.widgets import Button, Label, Rule, Static

from pylearn_tui.content.loader import muat_kurikulum
from pylearn_tui.core.progress import hitung_status
from pylearn_tui.ui.icons import ikon
from pylearn_tui.ui.theme import GRAY, MODUL_WARNA, WHITE
from pylearn_tui.ui.widgets import SpandukLebar, TERKUNCI, KARTU_TERKUNCI, Ubin, paksa_label, garis_vertikal


def garis_horizontal(selesai):
    """Garis penghubung horizontal antar tile (warna lain kalau sudah selesai)."""
    if selesai:
        return Static("━" * 24, classes="hlink done")
    return Static("━" * 24, classes="hlink")


def buat_ubin(daftar_unit, no_unit, no_pelajaran, status):
    """Membuat satu tile pelajaran.

    units     : daftar semua unit
    unit_no   : nomor unit (mulai 0)
    lesson_no : nomor pelajaran di dalam unit (mulai 0)
    status    : dict {id_pelajaran: "done" / "current" / "locked"}
    """
    lebar = no_pelajaran == 9  # pelajaran terakhir (ujian) dibuat lebar
    unit = daftar_unit[no_unit]
    pelajaran = unit.daftar_pelajaran[no_pelajaran]
    status_pelajaran = status[pelajaran.id]
    lompat = None

    if status_pelajaran == "locked" and no_pelajaran == 0 and no_unit > 0:
        # Pelajaran pertama unit yang terkunci: tawarkan "lompat" lewat ujian unit sebelumnya
        previous_unit = daftar_unit[no_unit - 1]
        kartu = (
            "Lompat ke sini?",
            f"Lulus ujian {previous_unit.judul} untuk lanjut.",
            "LOMPAT KE SINI",
            MODUL_WARNA[no_unit]["base"],
        )
        ubin = Ubin("skip", f"Lompat ke Unit {no_unit + 1}?", WHITE, "primary", lebar, kartu=kartu)
        tujuan = previous_unit.daftar_pelajaran[-1].id
        lompat = unit.id

    elif status_pelajaran == "locked":
        ubin = Ubin("lock", TERKUNCI, lebar=lebar, kartu=KARTU_TERKUNCI)
        tujuan = None

    else:
        is_ujian = pelajaran.is_ujian

        # Pilih ikon
        if status_pelajaran == "done":
            icon_name = "check"
        elif is_ujian:
            icon_name = "trophy"
        else:
            icon_name = "star"

        # Pilih teks tombol pada kartu
        if status_pelajaran == "done" and is_ujian:
            button_text = "ULANGI UJIAN"
        elif status_pelajaran == "done":
            button_text = "LATIHAN"
        elif is_ujian:
            button_text = "MULAI UJIAN"
        else:
            button_text = "MULAI SEKARANG"

        kartu = (pelajaran.judul, f"Pelajaran {no_pelajaran + 1} dari {len(unit.daftar_pelajaran)}", button_text, MODUL_WARNA[no_unit]["base"])
        ubin = Ubin(icon_name, pelajaran.judul, WHITE, "success", lebar, kartu=kartu)
        tujuan = pelajaran.id

    ubin.pelajaran = tujuan
    ubin.lompat = lompat
    ubin.current = status_pelajaran == "current"
    return ubin


def unit_punya_sekarang(unit, status):
    """True kalau unit ini berisi pelajaran yang sedang aktif ("current")."""
    return any(status[pelajaran.id] == "current" for pelajaran in unit.daftar_pelajaran)


def cari_unit_sekarang(daftar_unit, status):
    """Nomor unit yang berisi pelajaran aktif (unit pertama kalau tidak ada)."""
    for n, unit in enumerate(daftar_unit):
        if unit_punya_sekarang(unit, status):
            return n
    return 0


def susun_baris(daftar_unit, no_unit, status):
    """Menyusun isi grid satu unit (5 kolom): tile, garis, dan sel kosong secara berurutan."""
    ids = [pelajaran.id for pelajaran in daftar_unit[no_unit].daftar_pelajaran]

    def ubin(i):
        return buat_ubin(daftar_unit, no_unit, i, status)

    def is_done(i):
        return status[ids[i]] == "done"

    def blank():
        return [Static() for _ in range(4)]

    def baris(a, b, c):
        """Satu baris: tile - garis - tile - garis - tile."""
        return [ubin(a), garis_horizontal(is_done(a)), ubin(b), garis_horizontal(is_done(b)), ubin(c)]

    kisi = []
    kisi += baris(0, 1, 2)
    kisi += blank()
    kisi.append(garis_vertikal(is_done(2)))   # garis turun di sisi kanan
    # baris kedua berjalan dari kanan ke kiri (jalur berbentuk ular)
    kisi += [ubin(5), garis_horizontal(is_done(4)), ubin(4), garis_horizontal(is_done(3)), ubin(3)]
    kisi.append(garis_vertikal(is_done(5)))   # garis turun di sisi kiri
    kisi += blank()
    kisi += baris(6, 7, 8)
    kisi += blank()
    kisi.append(garis_vertikal(is_done(8)))   # garis turun di sisi kanan
    kisi.append(ubin(9))             # ujian di baris terakhir
    return kisi


def buat_pemisah(no_unit, judul):
    """Pemisah antar unit: garis - judul unit - garis."""
    baris = Horizontal(
        Rule(line_style="heavy"),
        Label(judul, classes=f"mod{no_unit}"),
        Rule(line_style="heavy"),
        classes=f"divider mod{no_unit}",
    )
    baris.nomor = no_unit - 1  # indeks unit (mulai 0), dipakai banner
    return Container(baris, classes="path-wrap")


def buat_jalur(id_grid, anak, warna):
    """Membungkus grid tile satu unit, lengkap dengan lencana di atas tile-nya.

    "MULAI" berada di atas tile "current", "LOMPAT KE SINI?" di atas tile lompat.
    Warnanya mengikuti warna tile modul.
    """
    lencana = []
    for tile in anak:
        if getattr(tile, "current", False):
            lencana.append(("MULAI", tile))
        elif getattr(tile, "lompat", None):
            lencana.append(("LOMPAT KE SINI?", tile))

    kolom = KolomJalur(id_grid, anak, lencana, warna)
    return Container(kolom, classes="path-wrap")


class KolomJalur(Vertical):
    """Kolom jalur: satu baris kosong, grid tile, dan lencana yang melayang di atas tile."""

    def __init__(self, id_grid, anak, lencana, warna):
        self.lencana = []
        for teks, tile in lencana:
            label = Label(teks, classes="badge")
            label.styles.background = warna
            label.styles.color = WHITE
            self.lencana.append((label, tile))
        self.grid = Grid(*anak, id=id_grid, classes="path")
        super().__init__(Container(classes="badge-line"), self.grid,
                         *[label for label, _ in self.lencana], classes="path-col")

    def on_mount(self):
        self.call_after_refresh(self.letakkan)

    def on_resize(self, event):
        self.call_after_refresh(self.letakkan)

    def letakkan(self):
        """Menaruh tiap lencana satu baris di atas tile-nya, rata tengah."""
        for label, tile in self.lencana:
            petak = tile.virtual_region
            if not petak.width or not label.outer_size.width:
                continue
            x = self.grid.virtual_region.x + petak.x + (petak.width - label.outer_size.width) // 2
            y = self.grid.virtual_region.y + petak.y - 1
            label.styles.offset = (max(0, x), y)


class TombolLompat(Button):
    """Tombol panah melayang (kanan bawah): muncul saat level saat ini tidak terlihat."""


class TampilanBelajar(Vertical):
    """Isi tab Belajar: banner unit di atas dan jalur level yang bisa digulir."""

    def on_mount(self):
        self.set_interval(0.15, self.perbarui_panah)

    def ubin_sekarang(self):
        """Mencari tile level yang sedang aktif (atau None)."""
        for ubin in self.query(".tile"):
            if getattr(ubin, "current", False):
                return ubin
        return None

    def perbarui_banner(self, scroll):
        """Banner menampilkan unit yang garis pemisahnya sudah lewat di batas atas layar."""
        if not self.display or scroll.region.height == 0:
            return
        aktif = 0
        for pemisah in self.query(".divider"):
            # posisi garis di dalam isi gulir; tidak bergantung pada layar yang sudah digambar ulang
            posisi = pemisah.parent.virtual_region.y + pemisah.virtual_region.y
            if posisi <= int(scroll.scroll_y):
                aktif = pemisah.nomor
        # Di dasar gulir, garis unit terakhir mungkin tidak sampai ke batas atas:
        # tampilkan unit terakhir, tanpa perlu ruang kosong tambahan.
        if scroll.max_scroll_y and scroll.scroll_y >= scroll.max_scroll_y:
            aktif = len(muat_kurikulum()) - 1
        banner = self.screen.query_one("#banner-top SpandukLebar", SpandukLebar)
        if banner.nomor != aktif:
            banner.warnai(muat_kurikulum()[aktif].judul, aktif)

    def perbarui_panah(self):
        """Menampilkan/menyembunyikan tombol panah sesuai posisi tile saat ini."""
        if not self.query(VerticalScroll) or not self.query("#banner-top SpandukLebar") or not self.query("#content"):  # sedang recompose
            return

        tombol = self.screen.query_one("#jump", TombolLompat)
        ubin = self.ubin_sekarang()
        scroll = self.query_one(VerticalScroll)
        self.perbarui_banner(scroll)

        if ubin is None or not self.display or scroll.region.height == 0:
            tombol.remove_class("-show")
            return

        t = ubin.region
        v = scroll.region

        if t.y >= v.bottom:
            arah = "down"
        elif t.bottom <= v.y or t.y < v.y:
            arah = "up"
        elif t.bottom > v.bottom:
            arah = "down"
        else:
            tombol.remove_class("-show")  # tile terlihat penuh
            return

        if getattr(tombol, "arah", None) != arah:
            tombol.arah = arah
            paksa_label(tombol, ikon(arah, WHITE))
        tombol.styles.offset = (self.region.right - 9, self.region.bottom - 4)
        tombol.add_class("-show")

    def lompat_ke_sekarang(self):
        """Menggulir jalur sampai tile saat ini ada di tengah layar."""
        ubin = self.ubin_sekarang()
        if ubin:
            self.query_one(VerticalScroll).scroll_to_widget(ubin, animate=True, center=True, top=False)

    def compose(self) -> ComposeResult:
        daftar_unit = muat_kurikulum()
        status = hitung_status(daftar_unit, self.app.pengguna.completed)

        unit_sekarang = cari_unit_sekarang(daftar_unit, status)
        yield Container(SpandukLebar(daftar_unit[unit_sekarang].judul, unit_sekarang), id="banner-top")

        with VerticalScroll():
            with Container(id="content"):
                for n, unit in enumerate(daftar_unit):
                    if n > 0:
                        yield buat_pemisah(n + 1, unit.judul)

                    if n == 0:
                        id_grid = "unit-one"
                    elif n == 1:
                        id_grid = "unit-two"
                    else:
                        id_grid = f"unit-{n + 1}"

                    yield buat_jalur(id_grid, susun_baris(daftar_unit, n, status), MODUL_WARNA[n]["base"])


class KartuPopup(Vertical):
    """Kartu popup level: judul, subjudul, dan tombol putih selebar kartu."""

    def compose(self) -> ComposeResult:
        with Vertical(id="pop-body"):
            yield Static(id="pop-title")
            yield Static(id="pop-sub")
            yield Button("", id="card-go")

    def tampilkan(self, judul, sub, label, color, x, y):
        """Menampilkan kartu di posisi (x, y) dengan isi dan warna yang diberikan."""
        colors = {"gray": GRAY}  # warna modul sudah berupa kode hex dari tile
        background = colors.get(color, color)

        isi = self.query_one("#pop-body")
        isi.styles.background = background
        isi.styles.color = "#ffffff"

        widget_subjudul = self.query_one("#pop-sub", Static)
        widget_subjudul.styles.margin = (0, 0, 1, 0)
        widget_subjudul.update(sub)

        self.query_one("#pop-title", Static).update(Text(judul, style="bold"))

        tombol_lanjut = self.query_one("#card-go", Button)
        tombol_lanjut.label = label
        tombol_lanjut.styles.color = background

        self.styles.offset = (x, y)
        self.add_class("-open")
