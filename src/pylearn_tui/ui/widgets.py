"""Widget dan fungsi bantu tampilan yang dipakai bersama oleh banyak layar."""
from pygments.lexers import PythonLexer
from pygments.token import Token
from rich.segment import Segment
from rich.style import Style
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Span, Text
from textual import active_app
from textual import on
from textual.app import ComposeResult
from textual.color import Color
from textual.containers import Container, Horizontal, Vertical
from textual.content import Content
from textual.document._document import EditResult
from textual.geometry import Offset
from textual.reactive import reactive
from textual.strip import Strip
from textual.widget import Widget
from textual.widgets import Button, Static, TextArea, Input
from textual.widgets.text_area import TextAreaTheme

from pylearn_tui.services.runner import gabung_teks, jalankan_interaktif, teks_galat
from pylearn_tui.ui.icons import IKON, IKON_LEBAR, ikon
from pylearn_tui.ui.theme import GRAY, GRAY_LIGHT, KELUARAN, MODUL_WARNA, RED, WHITE

# ---- Ukuran jalur belajar ----
# Lebar tile. Dibuat genap supaya ikon 2 sel tepat di dua kolom tengah.
TW = 6 if IKON_LEBAR else 7
LW = 4  # lebar garis penghubung horizontal

PW = 3 * TW + 2 * LW  # lebar seluruh jalur (3 tile + 2 garis)

VH = 2  # tinggi garis penghubung vertikal (jumlah baris)

TERKUNCI = "Terkunci! Selesaikan level sebelumnya."
KARTU_TERKUNCI = ("Terkunci", "Selesaikan level sebelumnya untuk membuka.", "MENGERTI", "gray")


# --------------------------------------------------------------------------- #
# Widget jalur belajar
# --------------------------------------------------------------------------- #
class Ubin(Button):
    """Tile level di jalur belajar (sebuah Button).

    `card` berisi (judul, subjudul, teks tombol, warna) untuk kartu popup pelajaran.
    """

    def __init__(self, name: str, pesan: str, color=GRAY, variant="default", lebar=False, kartu=None):
        super().__init__(ikon(name, color), variant=variant, classes="tile")
        self.pesan = pesan
        self.kartu = kartu

        if kartu:
            # Efek "-active" bawaan Button dimatikan: aplikasi sendiri yang
            # menahan status itu selama kartu popup terbuka.
            self.active_effect_duration = 0
        if lebar:
            self.styles.column_span = 5

    def on_click(self, event):
        """Button mengabaikan klik saat "-active", jadi tile yang ditahan dilepas di sini."""
        if self.kartu and self.has_class("-active"):
            event.prevent_default()
            self.screen.action_close_card()


def label_spanduk(judul, width, divider_color):
    """Membuat label banner: judul di kiri, garis pemisah dan ikon terminal di kanan."""
    label = Text()
    label.append(f" {judul}".ljust(width), style=f"bold {WHITE}")
    label.append("│ ", style=divider_color)
    label.append(f"{IKON['term']} ", style=f"bold {WHITE}")
    return label


def salin_ke_papan(app, teks):
    """Menyalin teks ke clipboard (diam-diam gagal di terminal yang tidak mendukung) lalu memberi tahu."""
    try:
        app.copy_to_clipboard(teks)
    except Exception:
        pass  # tidak semua terminal mendukung clipboard
    app.notify("Kode disalin")


class Spanduk(Button):
    """Kartu unit satu baris: judul, garis pemisah, lalu ikon terminal."""

    LEBAR_TEKS = PW - 6
    PEMISAH = "#1071ab"

    def __init__(self, judul: str):
        label = label_spanduk(judul, self.LEBAR_TEKS, self.PEMISAH)
        super().__init__(label, variant="success", classes="banner")


class SpandukLebar(Spanduk):
    """Banner unit yang melebar mengikuti wadahnya; warnanya mengikuti modul unit."""

    def __init__(self, judul, nomor=None):
        super().__init__(judul)
        self.judul = judul
        self.nomor = None
        self.pemisah = self.PEMISAH
        self.add_class("wide-banner")
        if nomor is not None:
            self.warnai(judul, nomor, self.LEBAR_TEKS)

    def warnai(self, judul, nomor, width=None):
        """Mengganti judul dan warna banner sesuai modul unit ke-`nomor` (mulai 0)."""
        warna = MODUL_WARNA[nomor]
        self.judul = judul
        self.nomor = nomor
        self.pemisah = warna["bawah"]
        self.styles.background = warna["base"]
        self.styles.border_top = ("tall", warna["atas"])
        self.styles.border_bottom = ("tall", warna["bawah"])
        self.label = label_spanduk(judul, width or max(self.size.width - 7, 10), self.pemisah)

    def on_resize(self, event):
        width = max(event.size.width - 7, 10)
        self.label = label_spanduk(self.judul, width, self.pemisah)


def garis_vertikal(selesai=False):
    """Garis penghubung vertikal antar baris tile."""
    # Dua blok 1/8 berdampingan membentuk garis tipis tepat di tengah tile selebar 8
    baris = "▕▏" if IKON_LEBAR else "┃"

    teks = "\n".join([baris] * VH)
    if selesai:
        return Static(teks, classes="vlink done")
    return Static(teks, classes="vlink")


# --------------------------------------------------------------------------- #
# Kotak kode bernomor
# --------------------------------------------------------------------------- #
def _warna_gutter():
    """Warna latar kolom nomor baris (sama dengan warna latar tema)."""
    theme = active_app.get().current_theme
    return Color.parse(theme.background).hex


def warnai_kode(kode):
    """Mewarnai kode Python (sintaks) tanpa ikut membawa warna latar dari tema Syntax."""
    teks = gaya = "monokai" if active_app.get().current_theme.dark else "default"
    teks = Syntax(kode, "python", theme=gaya).highlight(kode)
    teks.rstrip()
    teks.style = ""

    # Buang warna latar dari setiap span, sisakan warna huruf, tebal, dan miring
    span_baru = []
    for span in teks._spans:
        if isinstance(span.style, str):
            continue
        style = Style(color=span.style.color, bold=span.style.bold, italic=span.style.italic)
        span_baru.append(Span(span.start, span.end, style))
    teks._spans = span_baru
    return teks


def bernomor(teks, start=1):
    """Membuat tabel kode: kolom nomor baris di kiri, kode di kanan (bisa membungkus baris)."""
    theme = active_app.get().current_theme

    if not isinstance(teks, Text):
        teks = warnai_kode(teks)

    daftar_baris = teks.split("\n", allow_blank=True)
    lebar_nomor_kolom = len(str(len(daftar_baris) + start - 1))
    warna_gutter = _warna_gutter()

    tabel = Table(box=None, show_header=False, show_edge=False, padding=(0, 0), expand=True, pad_edge=False)
    tabel.add_column(width=lebar_nomor_kolom + 1, justify="right", style=f"on {warna_gutter}", no_wrap=True)
    tabel.add_column(width=1, style=f"on {warna_gutter}", no_wrap=True)  # jarak nomor ke kode
    tabel.add_column(ratio=1, overflow="fold", style=f"on {theme.surface}")

    nomor = start
    for baris in daftar_baris:
        tabel.add_row(Text(f"{nomor}", style=GRAY_LIGHT), Text(" "), Text(" ") + baris)
        nomor += 1

    tabel.lebar_nomor = lebar_nomor_kolom + 2  # lebar kolom nomor, dipakai CodeBox
    return tabel


def kotak_kode(kode):
    """Kotak kode bernomor (hanya baca)."""
    return KotakKode(bernomor(kode), classes="codebox")


def perpanjang_gutter(widget, daftar_baris, crop, lebar_nomor, gbg, x0=1):
    """Memperpanjang kolom nomor sampai ke baris border atas dan bawah widget.

    x0 = 1 kalau widget punya border kiri. Hasilnya kolom nomor menyentuh kedua border.
    """
    if crop.x != 0:
        return daftar_baris

    baris_terakhir = widget.outer_size.height - 1
    garis_atas = widget.styles.border_top[0]
    garis_bawah = widget.styles.border_bottom[0]

    hasil = []
    for i, strip in enumerate(daftar_baris):
        y = crop.y + i
        di_atas = y == 0 and garis_atas not in ("", "none")
        di_bawah = y == baris_terakhir and garis_bawah not in ("", "none")

        if (di_atas or di_bawah) and strip.cell_length > x0 + lebar_nomor + 1:
            kisi = list(strip.crop(x0, x0 + 1))
            karakter = strip.crop(x0, x0 + 1).text or " "
            warna_garis = None
            if kisi and kisi[0].style:
                warna_garis = kisi[0].style.color

            isian = Segment(karakter * (lebar_nomor - 1), Style(color=warna_garis, bgcolor=gbg))
            pemisah_garis = Segment(karakter, Style(color=warna_garis, bgcolor=gbg))  # garis border tetap utuh
            strip = Strip.join([
                strip.crop(0, x0),
                Strip([isian]),
                Strip([pemisah_garis]),
                strip.crop(x0 + lebar_nomor, strip.cell_length),
            ])
        hasil.append(strip)
    return hasil


class BarisIsian(Horizontal):
    """Baris kode isian: kolom nomor gelap ikut menembus baris border atas dan bawah."""

    def render_lines(self, crop):
        daftar_baris = super().render_lines(crop)
        return perpanjang_gutter(self, daftar_baris, crop, 3, _warna_gutter())


class KotakKode(Static):
    """Panel kode statis (tabel bernomor); kolom nomor menembus border atas dan bawah."""

    def __init__(self, renderable="", **kwargs):
        super().__init__(renderable, **kwargs)
        self.lebar_nomor = getattr(renderable, "lebar_nomor", 0)

    def update(self, renderable="", **kwargs):
        self.lebar_nomor = getattr(renderable, "lebar_nomor", 0)
        super().update(renderable, **kwargs)

    def render_lines(self, crop):
        daftar_baris = super().render_lines(crop)
        if not self.lebar_nomor:
            return daftar_baris

        x0 = 1 if self.styles.border_left[0] not in ("", "none") else 0
        warna_gutter = Color.parse(self.app.current_theme.background).rich_color
        return perpanjang_gutter(self, daftar_baris, crop, self.lebar_nomor, warna_gutter, x0)


# --------------------------------------------------------------------------- #
# Pewarna sintaks cadangan (Pygments) untuk editor kode
# --------------------------------------------------------------------------- #
# Textual hanya mewarnai kode kalau paket `tree-sitter` dan `tree-sitter-python`
# terpasang. Kalau tidak, editor tampil polos tanpa pesan galat. Pygments sudah
# ikut terpasang bersama Rich, jadi dipakai sebagai cadangan.
_PETA_TOKEN = (
    (Token.Comment, "comment"),
    (Token.Literal.String.Doc, "string.documentation"),
    (Token.Literal.String, "string"),
    (Token.Literal.Number.Float, "float"),
    (Token.Literal.Number, "number"),
    (Token.Keyword.Constant, "boolean"),
    (Token.Keyword.Namespace, "include"),
    (Token.Operator.Word, "keyword.operator"),
    (Token.Keyword, "keyword"),
    (Token.Name.Builtin.Pseudo, "variable.builtin"),
    (Token.Name.Builtin, "function"),
    (Token.Name.Function.Magic, "function"),
    (Token.Name.Function, "function"),
    (Token.Name.Class, "class"),
    (Token.Name.Decorator, "function"),
    (Token.Name.Exception, "exception"),
    (Token.Operator, "operator"),
    (Token.Punctuation, "punctuation.delimiter"),
)


def _nama_highlight(jenis):
    """Nama gaya tema TextArea untuk satu jenis token Pygments (None = tanpa warna)."""
    for token, nama in _PETA_TOKEN:
        if jenis in token:
            return nama
    return None


def _tree_sitter_python_siap():
    """True kalau tree-sitter beserta grammar Python-nya benar-benar bisa dipakai."""
    try:
        from textual._tree_sitter import get_language
        return get_language("python") is not None
    except Exception:
        return False


def peta_highlight_pygments(kode):
    """Mengubah kode menjadi peta {nomor_baris: [(kolom_awal, kolom_akhir, nama), ...]}.

    Kolom dihitung dalam byte UTF-8, sama seperti peta highlight tree-sitter.
    """
    peta = {}
    baris = 0
    kolom_byte = 0
    for jenis, nilai in PythonLexer(stripnl=False, ensurenl=False).get_tokens(kode):
        nama = _nama_highlight(jenis)
        for i, potongan in enumerate(nilai.split("\n")):
            if i > 0:
                baris += 1
                kolom_byte = 0
            panjang = len(potongan.encode("utf-8"))
            if nama and panjang and potongan.strip():
                peta.setdefault(baris, []).append((kolom_byte, kolom_byte + panjang, nama))
            kolom_byte += panjang
    return peta


class AreaKode(TextArea):
    """Editor kode yang kolom nomornya setinggi panel dan menyatu dengan garis pemisah.

    - Latar gelap kolom nomor dilukis di SEMUA baris (TextArea membiarkan baris
      setelah baris terakhir kosong).
    - Garis pemisah memakai blok setengah yang sama dengan border "tall", sehingga
      menyentuh border atas dan bawah.
    """

    def __init__(self, text="", data="", **kwargs):
        # Baris `data` diletakkan di atas editor: abu-abu dan tidak bisa diubah
        self.terkunci = len(data.split("\n")) if data else 0
        bahasa = "python" if _tree_sitter_python_siap() else None
        # Tab menyisipkan indentasi (4 spasi), bukan memindah fokus. Esc melepas fokus editor.
        kwargs.setdefault("tab_behavior", "indent")
        super().__init__(f"{data}\n{text}" if data else text, language=bahasa, **kwargs)
        self.move_cursor((self.terkunci, 0))

    def _build_highlight_map(self):
        """Pakai tree-sitter bila ada; kalau tidak, warnai lewat Pygments."""
        super()._build_highlight_map()
        if self.is_syntax_aware:
            return
        try:
            peta = peta_highlight_pygments(self.document.text)
        except Exception:
            return  # lebih baik editor polos daripada layar rusak
        for nomor, daftar in peta.items():
            self._highlights[nomor].extend(daftar)

    @property
    def kode_pelajar(self):
        """Isi editor tanpa baris terkunci."""
        return "\n".join(self.text.split("\n")[self.terkunci:])

    def muat(self, data, kode):
        """Mengisi ulang editor (dipakai tombol Reset)."""
        self.load_text(f"{data}\n{kode}" if data else kode)
        self.move_cursor((self.terkunci, 0))

    def edit(self, edit):
        """Semua ketikan, hapus, dan tempel lewat sini; tolak yang menyentuh baris terkunci."""
        baris = min(edit.from_location[0], edit.to_location[0])
        if baris < self.terkunci:
            return EditResult(end_location=self.selection.end, replaced_text="")
        return super().edit(edit)

    def on_mount(self):
        self.pasang_sintaks()
        self.watch(self.app, "theme", self.pasang_sintaks, init=False)

    def pasang_sintaks(self):
        """Warna sintaks mengikuti mode gelap/terang; latar dan gutter tetap dari CSS."""
        gelap = self.app.current_theme.dark
        sumber = TextAreaTheme.get_builtin_theme("monokai" if gelap else "github_light")
        nama = "pl-gelap" if gelap else "pl-terang"
        self.register_theme(TextAreaTheme(name=nama, syntax_styles=sumber.syntax_styles))
        self.theme = nama

    def render_line(self, y):
        strip = super().render_line(y)
        lebar_gutter = self.gutter_width

        # Baris terkunci: teks dan latar abu-abu
        posisi_y = y + self.scroll_offset.y
        if posisi_y < self.wrapped_document.height:
            if self.wrapped_document.offset_to_location(Offset(0, posisi_y))[0] < self.terkunci:
                abu = Style(color="#9aa0a8", bgcolor="#3a3f47")
                isi = strip.crop(lebar_gutter)
                isi = Strip([Segment(s.text, abu) for s in isi], isi.cell_length)
                strip = Strip.join([strip.crop(0, lebar_gutter), isi])

        if not self.show_line_numbers or lebar_gutter < 2 or strip.cell_length <= lebar_gutter:
            return strip

        gaya_gutter = self.get_component_rich_style("text-area--gutter")
        kepala = strip.crop(0, lebar_gutter - 1)

        if not kepala.text.strip():
            # Baris tanpa nomor: tetap isi kolom nomor dengan warna gelap
            kepala = Strip([Segment(" " * (lebar_gutter - 1), gaya_gutter)])
        else:
            # Nomor dirapatkan ke kanan, menempel pada garis pemisah
            segmen_nomor = None
            for segment in kepala:
                if segment.text.strip():
                    segmen_nomor = segment
                    break
            kepala = Strip([Segment(kepala.text.strip().rjust(lebar_gutter - 1), segmen_nomor.style)])

        pemisah_garis = Segment(" ", Style(bgcolor=gaya_gutter.bgcolor))
        return Strip.join([kepala, Strip([pemisah_garis]), strip.crop(lebar_gutter, strip.cell_length)])

    def render_lines(self, crop):
        """Meneruskan kolom nomor gelap ke baris border atas dan bawah juga."""
        daftar_baris = super().render_lines(crop)
        lebar_gutter = self.gutter_width

        if not self.show_line_numbers or lebar_gutter < 2:
            return daftar_baris

        warna_gutter = self.get_component_rich_style("text-area--gutter").bgcolor
        return perpanjang_gutter(self, daftar_baris, crop, lebar_gutter, warna_gutter, 1)


# --------------------------------------------------------------------------- #
# Widget kecil yang dipakai bersama
# --------------------------------------------------------------------------- #
class Bilah(Widget):
    """Bilah progres tipis."""

    value = reactive(0.0)  # 0.0 (kosong) sampai 1.0 (penuh)
    DEFAULT_CSS = "Bilah { width: 1fr; height: 3; padding: 0 1; }"

    def __init__(self, value=0.0, **kwargs):
        super().__init__(**kwargs)
        self.value = value

    def render(self):
        width = max(self.size.width - 2, 1)
        filled = round(width * self.value)
        theme = self.app.current_theme

        bilah = Text("▬" * filled, style=theme.primary) + Text("▬" * (width - filled), style=theme.panel)
        return Text("\n") + bilah  # satu baris kosong di atas supaya bilah di tengah


class Keping(Button):
    """Tombol kecil berisi satu potongan kode."""

    def __init__(self, label: str, value: str):
        super().__init__(warnai_kode(label), classes="chip")
        self.value = value


class Opsi(Button):
    """Tombol satu pilihan jawaban (pilihan ganda)."""

    def __init__(self, label: str, indeks: int):
        super().__init__(warnai_kode(label), classes="opt")
        self.indeks = indeks


class TerimaMasukan(Vertical):
    """Panel output yang bisa meminta ketikan saat kode memanggil input().

    `jalan(masukan)` menjalankan kode, menampilkan hasilnya, lalu mengembalikan
    True kalau kode masih menunggu ketikan. Kode diulang dari awal tiap ada
    ketikan baru, dengan semua ketikan sebelumnya.
    """

    def mulai(self, jalan):
        self._jalan = jalan
        self._masukan = []
        self._putar()

    def berhenti(self):
        """Membuang baris ketikan (kalau ada)."""
        for baris in self.query(".masukan"):
            baris.remove()

    def _putar(self):
        self.berhenti()
        if self._jalan(list(self._masukan)):
            baris = Input(placeholder="Ketik lalu Enter", classes="masukan")
            self.mount(baris)
            baris.focus()

    @on(Input.Submitted, ".masukan")
    def _kirim(self, event):
        event.stop()
        self._masukan.append(event.value)
        self._putar()


class KotakKeluaran(TerimaMasukan):
    """Panel output: judul gelap ('>_ Output') di atas isi output."""

    def __init__(self, judul=">_ Output", **kwargs):
        super().__init__(**kwargs)
        self.judul = judul

    def compose(self) -> ComposeResult:
        yield Static(self.judul, classes="outhead")
        yield Static(classes="outbody")

    def update(self, content, is_error=False):
        """Mengganti isi output. Teks merah hanya kalau `is_error` (bukan karena isi teksnya)."""
        plain = content.plain if isinstance(content, Text) else str(content)

        plain = plain.rstrip("\n")
        if plain == "":
            plain = "(tidak ada output)"

        style = f"bold {RED}" if is_error else f"bold {KELUARAN}"
        self.query_one(".outbody", Static).update(Text(plain, style=style))


class IsiTerminal(TerimaMasukan):
    """Isi terminal: petunjuk awal, output, dan kotak merah penyebab error."""

    def __init__(self, pesan="", **kwargs):
        super().__init__(**kwargs)
        self.pesan = pesan

    def compose(self) -> ComposeResult:
        yield Static(classes="t-main")
        yield Static(classes="t-cause errbox hidden")

    def on_mount(self):
        self.diam()

    def diam(self):
        """Tampilan awal sebelum kode dijalankan."""
        self.berhenti()
        utama = self.query_one(".t-main", Static)
        utama.add_class("idle")
        utama.update(Text(">_\n\n" + self.pesan, style="dim", justify="center"))
        self.query_one(".t-cause", Static).add_class("hidden")

    def tampilkan(self, keluaran, galat, catatan=None):
        """Menampilkan output, error (kalau ada), dan catatan tambahan (kalau ada)."""
        teks_utama = Text()

        if keluaran.strip():
            teks_utama.append(keluaran.rstrip("\n"), style=f"bold {KELUARAN}")

        if galat:
            pemisah = "\n" if teks_utama.plain else ""
            pesan = teks_galat(galat)
            teks_utama.append(pemisah + pesan, style=f"bold {RED}")

        if catatan:
            pemisah = "\n" if teks_utama.plain else ""
            teks_utama.append(pemisah + catatan, style=f"bold {RED}")

        if not teks_utama.plain:
            teks_utama.append("(tidak ada output)", style="dim")

        utama = self.query_one(".t-main", Static)
        utama.remove_class("idle")
        utama.update(teks_utama)

        penyebab = self.query_one(".t-cause", Static)
        penyebab.set_class(not galat, "hidden")
        if galat:
            penyebab.update(Text.assemble(
                ("Penyebab Python berhenti: ", f"bold {RED}"),
                (galat["why"], f"bold {WHITE}"),
            ))


# --------------------------------------------------------------------------- #
# Fungsi bantu pembuat widget
# --------------------------------------------------------------------------- #
def panel_kode(judul, kode):
    """Panel berisi judul dan kotak kode."""
    return Vertical(Static(judul, classes="outhead"), kotak_kode(kode), classes="panel")


def teks_contoh(contoh):
    """Isi panel contoh: nilai masukan (data / ketikan / pemanggilan) lalu output yang muncul."""
    teks = Text()

    def bagian(judul, isi, gaya=None):
        if teks.plain:
            teks.append("\n\n")
        teks.append(judul, style="bold")
        teks.append("\n")
        teks.append_text(isi) if isinstance(isi, Text) else teks.append(isi, style=gaya or "")

    if contoh.data.strip():
        judul = "Misalnya kamu memanggil:" if contoh.panggil else "Misalnya datanya:"
        bagian(judul, warnai_kode(contoh.data))
    if contoh.masukan:
        bagian("Misalnya pengguna mengetik:", "\n".join(contoh.masukan), f"bold {KELUARAN}")
    bagian("Maka output di terminal:", contoh.keluaran, f"bold {KELUARAN}")
    teks.append("\n\nIni cuma contoh dengan nilai lain. Programmu harus tetap benar untuk nilai apa pun.",
                style="dim italic")
    return teks


def panel_contoh(contoh):
    """Panel 'Contoh' berisi masukan dan output dengan nilai berbeda dari soal."""
    return Vertical(
        Static("Contoh · nilai berbeda dari soal", classes="outhead"),
        Static(teks_contoh(contoh), classes="contoh-isi"),
        classes="panel contoh",
    )


def paksa_label(tombol, label):
    """Mengganti label tombol secara paksa.

    Button.label mengabaikan label baru yang teksnya sama (walau warnanya beda),
    jadi nilainya diisi langsung.
    """
    tombol.set_reactive(Button.label, Content.from_rich_text(label))
    tombol.refresh(layout=True)


def warnai_blok(widget, warna):
    """Memberi warna modul (latar + tepi atas/bawah) pada tile atau tombol."""
    widget.styles.background = warna["base"]
    widget.styles.border_top = ("tall", warna["atas"])
    widget.styles.border_bottom = ("tall", warna["bawah"])
    widget.styles.color = WHITE


def warnai_tag(widget, warna):
    """Memberi warna modul pada label tag."""
    widget.styles.background = Color.parse(warna["base"]).with_alpha(0.18)
    widget.styles.color = warna["atas"]


def bilah_atas(back_icon="close", back_id="lx"):
    """Tombol di pojok kiri atas (tutup atau kembali)."""
    return Button(ikon(back_icon, GRAY_LIGHT), id=back_id, variant="default", classes="lbtn")


def bilah_bawah(*daftar_tombol):
    """Bilah aksi selebar layar di bagian bawah; tombolnya melebar mengisi bilah."""
    return Container(Horizontal(*daftar_tombol, classes="fin"), classes="footbar")


def jalankan_di_panel(panel, kode: str, data: str = "", offset_baris: int = 0):
    """Menjalankan kode di KotakKeluaran, meminta ketikan kalau perlu."""
    def jalan(masukan):
        keluaran, error, butuh = jalankan_interaktif(kode, data, masukan, offset_baris)
        teks = gabung_teks(keluaran, error)
        if butuh and not teks:
            teks = "Menunggu ketikan..."
        panel.update(Text(teks), is_error=bool(error))
        return butuh

    panel.remove_class("hidden")
    panel.mulai(jalan)
