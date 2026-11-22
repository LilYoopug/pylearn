"""Komponen UI yang dipakai bersama oleh layar pelajaran, ujian, dan layar lain.

Berisi pembuat kartu (hasil/review), dialog konfirmasi, dan layar gagal.
Dipisah dari lesson.py/exam.py supaya kedua file itu tidak saling impor.
"""
from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen, Screen
from textual.widgets import Button, Label, Static, TextArea

from pylearn_tui.core.steps import gabung_data
from pylearn_tui.services.runner import jalankan_detail, jalankan_interaktif, teks_galat
from pylearn_tui.ui.icons import ikon
from pylearn_tui.ui.theme import BLUE, GRAY, GRAY_LIGHT, KELUARAN, NAVY, OK, RED, YELLOW
from pylearn_tui.ui.widgets import (
    AreaKode, IsiTerminal, bilah_atas, kotak_kode, salin_ke_papan, warnai_kode,
)

WARNA_STATISTIK = {
    "g": OK,
    "b": BLUE,
    "p": YELLOW,  # teks kuning, tepi mengikuti warna aksen
    "r": RED,
    "y": YELLOW,
    "n": "#ffffff",
}


def kotak_statistik(big, small, color_key, glif):
    """Kotak statistik: ikon, angka besar, dan keterangan kecil."""
    teks = Text.assemble(
        (f"{glif}\n", f"bold italic {GRAY_LIGHT}"),
        (f"{big}\n", f"bold {WARNA_STATISTIK[color_key]}"),
        (small, f"bold {GRAY_LIGHT}"),
        justify="center",
    )
    return Static(teks, classes=f"stat {color_key}")


def kartu_ulasan(nomor, item, penjelasan=True):
    """Kartu review satu soal.

    `item` adalah dict dengan kunci: question, mine, right, ok, why, code (daftar_cek untuk soal coding).
    """
    ok = item["ok"]

    # Baris judul: nomor + pertanyaan, dan label Benar / Salah
    if ok:
        penilaian = Static("Benar", classes="pill")
    else:
        penilaian = Static("Salah", classes="pill bad")
    soal = Static(Text(f"{nomor}. {item['question']}", style="bold"), classes="q")
    anak = [Horizontal(soal, penilaian, classes="qhead")]

    if item.get("code"):
        # Soal coding: tampilkan kode, hasil testcase, dan solusi
        jawabanku = str(item["mine"])
        data = item["data"]
        anak.append(kartu_kode("Kode Kamu", gabung_data(data, jawabanku), salin=False))

        output_tag = "Benar" if ok else None
        anak.append(kartu_keluaran(">_ Output Kamu", jalankan_detail(jawabanku, data, item.get("masukan"))[0], output_tag))

        solusi = str(item["right"])
        anak.append(kartu_kode("Solusi Referensi", gabung_data(data, solusi), salin=False))
        anak.append(kartu_keluaran(">_ Target Output", jalankan_detail(solusi, data, item.get("masukan"))[0]))
    else:
        # Soal biasa: tampilkan jawaban kamu dan jawaban yang benar
        warna_jawabanku = OK if ok else RED
        anak.append(Static(Text.assemble(("JAWABAN KAMU\n", warna_jawabanku), warnai_kode(str(item["mine"]))), classes="ans"))
        anak.append(Static(Text.assemble(("JAWABAN YANG BENAR\n", OK), warnai_kode(str(item["right"]))), classes="ans"))

    if penjelasan:
        anak.append(Static(Text(item["why"]), classes="why"))

    return Vertical(*anak, classes="card")


def kartu_kode(judul, kode, salin=True):
    """Panel kode dengan judul dan (opsional) tombol Salin."""
    kepala_kartu = [Static(judul, classes="kick-sm"), Static(classes="grow")]
    if salin:
        tombol = Button("Salin", classes="mini txt")
        tombol.kode = kode
        kepala_kartu.append(tombol)
    return Vertical(Horizontal(*kepala_kartu, classes="cardhead hdr"), kotak_kode(kode), classes="panel")


def kartu_keluaran(judul, teks, tag=None):
    """Panel output. Kalau ada `tag`, judulnya diberi label kecil di kanan."""
    if tag:
        kepala = Horizontal(
            Static(judul, classes="kick-sm"),
            Static(classes="grow"),
            Static(tag, classes="pill"),
            classes="cardhead hdr",
        )
    else:
        kepala = Static(judul, classes="outhead")

    teks_isi = teks.rstrip() or "(tidak ada output)"
    isi = Static(Text(teks_isi, style=f"bold {KELUARAN}"), classes="outbody")
    return Vertical(kepala, isi, classes="panel")


def kartu_galat(daftar_galat):
    """Membuat satu kartu untuk setiap error di riwayat. `errors` berisi (kapan, error)."""
    for nomor, (kapan, error) in enumerate(daftar_galat, 1):
        color = YELLOW if "Jalankan" in kapan else RED

        kepala_kartu = Horizontal(
            Static(Text(f"{kapan} · Baris {error['line']}", style=f"bold {color}")),
            Static(Text(f"#{nomor}", style="dim"), classes="rnum"),
            classes="errhead",
        )
        pesan = Static(Text(teks_galat(error), style="bold"))
        reason = Static(Text(error["why"], style=KELUARAN))
        yield Vertical(kepala_kartu, pesan, reason, classes="card")


def teks_nyawa(nyawa):
    """Teks ikon hati + jumlah nyawa."""
    return ikon("heart", RED) + Text(f" {nyawa}", style=f"bold {RED}")


class MixinSalin:
    """Tambahan untuk layar yang punya tombol 'Salin' (kelas 'mini')."""

    @on(Button.Pressed, ".mini")
    def tombol_salin(self, event):
        kode = getattr(event.button, "kode", None)
        if kode is not None:
            salin_ke_papan(self.app, kode)


class DialogKeluar(ModalScreen):
    """Dialog: yakin ingin keluar dari pelajaran? (hasilnya True = keluar)."""

    def compose(self) -> ComposeResult:
        with Vertical(id="dlg"):
            yield Static(ikon("info", YELLOW), classes="bigicon")
            yield Label("Tunggu! Progres pelajaran ini akan hilang jika kamu keluar sekarang", classes="h1 c")
            yield Button("LANJUT BELAJAR", variant="primary", id="stay")
            yield Button("AKHIRI PELAJARAN", id="quit")

    @on(Button.Pressed, "#stay")
    def tetap(self):
        self.dismiss(False)

    @on(Button.Pressed, "#quit")
    def keluar(self):
        self.dismiss(True)


class DialogKonfirmasi(ModalScreen):
    """Dialog ya/tidak umum (hasilnya True = ya)."""

    def __init__(self, teks, ya, tidak):
        super().__init__()
        self.teks, self.ya, self.tidak = teks, ya, tidak

    def compose(self) -> ComposeResult:
        with Vertical(id="dlg"):
            yield Static(ikon("info", YELLOW), classes="bigicon")
            yield Label(self.teks, classes="h1 c", markup=False)
            yield Button(self.tidak, variant="primary", id="kf-no")
            yield Button(self.ya, id="kf-yes")

    @on(Button.Pressed, "#kf-no")
    def tidak_(self):
        self.dismiss(False)

    @on(Button.Pressed, "#kf-yes")
    def ya_(self):
        self.dismiss(True)


def tanya_keluar(screen):
    """Menampilkan dialog keluar; kalau pelajar setuju, layar `screen` ditutup."""
    def after_answer(leave):
        if leave:
            screen.app.pop_screen()

    screen.app.push_screen(DialogKeluar(), after_answer)


class LayarGagalUjian(Screen):
    """Layar gagal (ujian atau pelajaran): nyawa habis atau waktu habis."""

    def __init__(self, judul, sub, ulangi, label):
        super().__init__()
        self.judul = judul
        self.subjudul = sub
        self.ulang = ulangi   # fungsi yang dipanggil saat tombol ulang ditekan
        self.label = label   # teks tombol ulang

    def compose(self) -> ComposeResult:
        with Vertical(classes="col"):
            yield Horizontal(bilah_atas(), classes="topbar")
            with Vertical(classes="center-box"):
                yield Static(ikon("heart", GRAY), classes="bigicon")
                yield Label(self.judul, classes="h1 c")
                yield Label(self.subjudul, classes="sub c")
                yield Horizontal(
                    Button("KEMBALI", id="ef-back"),
                    Button(self.label, id="ef-again", variant="primary"),
                    classes="two",
                )

    @on(Button.Pressed, "#lx, #ef-back")
    def kembali(self):
        self.app.pop_screen()

    @on(Button.Pressed, "#ef-again")
    def ulangi(self):
        self.ulang()


def kartu_editor(nama_file, area, label_jalan, label_kirim, salin=False):
    """Kartu editor kode: nama file + Reset (+ Salin), editor, posisi kursor, tombol jalan/kirim.

    Id yang dipakai handler di `LayarEditor`: #btn-copy, #btn-reset, #posisi, #btn-run, #btn-send.
    `area` adalah AreaKode dengan id "area".
    """
    kepala = [Static(nama_file, classes="fname"), Static(classes="grow")]
    if salin:
        kepala.append(Button("Salin", id="btn-copy", classes="mini txt"))
    kepala.append(Button("Reset", id="btn-reset", classes="mini txt"))
    return Vertical(
        Horizontal(*kepala, classes="cardhead"),
        area,
        Static("Baris 1, Kol 1", id="posisi", classes="sub"),
        Horizontal(
            Button(ikon("play", NAVY) + Text(f"  {label_jalan}"), id="btn-run", variant="primary"),
            Button(ikon("check", NAVY) + Text(f"  {label_kirim}"), id="btn-send", variant="primary"),
            classes="two",
        ),
        classes="card edcard",
    )


def panel_terminal(petunjuk):
    """Panel terminal di bawah editor (#sterm berisi #tout)."""
    return Vertical(
        Static(">_ Terminal", classes="outhead"),
        IsiTerminal(petunjuk, id="tout"),
        id="sterm",
        classes="term",
    )


class LayarEditor(MixinSalin, Screen):
    """Dasar layar dengan editor kode + terminal (pelajaran studio dan studi kasus ujian).

    Subclass memanggil `super().__init__(data, masukan, awal)`, menyusun tampilannya dengan
    `kartu_editor(...)` (area ber-id "area") dan `panel_terminal(...)`, lalu mengisi `kirim()`.
    Handler tombol didefinisikan di sini saja; subclass menyesuaikan lewat metode biasa
    (`jalankan_kode`, `uji_coba`, `kirim`), tanpa mendekorasi ulang handler.
    """

    BINDINGS = [Binding("q", "konfirmasi_keluar", "Keluar", show=False)]

    def __init__(self, data, masukan, awal):
        super().__init__()
        self.data_kode = data
        self.masukan_kode = masukan
        self.awal_kode = awal
        self.daftar_galat = []   # riwayat error: daftar (kapan, error)
        self.last_code = ""
        self.last_out = ""

    def action_konfirmasi_keluar(self):
        tanya_keluar(self)

    @property
    def area_kode(self):
        return self.query_one("#area", AreaKode)

    @property
    def isi_terminal(self):
        return self.query_one("#tout", IsiTerminal)

    # ---- Menjalankan kode ----
    def jalankan_kode(self, kapan):
        """Menjalankan kode di editor lalu menampilkan hasilnya di terminal.

        Mengembalikan (output, error). Error dicatat di `daftar_galat` dengan label `kapan`.
        """
        area = self.area_kode
        kode = area.kode_pelajar
        self.isi_terminal.berhenti()
        keluaran, error, _ = jalankan_detail(kode, self.data_kode, self.masukan_kode, area.terkunci)
        self.last_code = kode
        self.last_out = keluaran

        self.query_one("#sterm").set_class(bool(error), "err")
        self.isi_terminal.tampilkan(keluaran, error)

        if error:
            self.daftar_galat.append((kapan, error))
        return keluaran, error

    def mulai_terminal(self, kode, baris_terkunci, catat_galat):
        """Menjalankan `kode` di terminal interaktif (bisa menunggu input()).

        `catat_galat`: kalau True, error masuk ke `daftar_galat` sebagai "Saat Jalankan".
        """
        panel = self.isi_terminal

        def jalan(masukan):
            keluaran, error, butuh = jalankan_interaktif(kode, self.data_kode, masukan, baris_terkunci)
            if error and catat_galat:
                self.daftar_galat.append(("Saat Jalankan", error))
            self.last_code, self.last_out = kode, keluaran
            self.query_one("#sterm").set_class(bool(error), "err")
            panel.tampilkan(keluaran or ("Menunggu ketikan..." if butuh else ""), error)
            return butuh

        panel.mulai(jalan)

    def uji_coba(self):
        """Aksi tombol Jalankan. Bawaan: jalankan di terminal interaktif."""
        area = self.area_kode
        self.mulai_terminal(area.kode_pelajar, area.terkunci, catat_galat=True)

    def kirim(self):
        """Aksi tombol Kirim; diisi subclass."""
        raise NotImplementedError

    # ---- Handler tombol dan editor ----
    @on(Button.Pressed, "#lx")
    def tekan_tutup(self):
        tanya_keluar(self)

    @on(TextArea.SelectionChanged, "#area")
    def posisi(self, event):
        """Menampilkan posisi kursor dan jumlah baris."""
        baris, kol = event.selection.end
        jumlah = event.text_area.document.line_count
        self.query_one("#posisi", Static).update(f"Baris {baris + 1}, Kol {kol + 1} · {jumlah} baris")

    @on(Button.Pressed, "#btn-copy")
    def salin(self):
        salin_ke_papan(self.app, self.area_kode.text)

    @on(Button.Pressed, "#btn-reset")
    def atur_ulang(self):
        self.area_kode.muat(self.data_kode, self.awal_kode)

    @on(Button.Pressed, "#btn-run")
    def tekan_jalankan(self):
        self.uji_coba()

    @on(Button.Pressed, "#btn-send")
    def tekan_kirim(self):
        self.kirim()
