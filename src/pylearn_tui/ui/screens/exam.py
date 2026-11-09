"""Layar ujian: pengantar, kuis, studi kasus, hasil, dan layar gagal."""
from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.containers import Container, Grid, Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Label, Static

from pylearn_tui.content.loader import muat_kurikulum
from pylearn_tui.core.sessions import SesiUjian, selesai_setelah_ujian
from pylearn_tui.services.runner import periksa
from pylearn_tui.ui.icons import IKON, ikon
from pylearn_tui.core.steps import ke_langkah
from pylearn_tui.ui.components import (
    LayarEditor, LayarGagalUjian, MixinSalin, kartu_editor, kartu_galat, kartu_kode, kartu_ulasan,
    kotak_statistik, panel_terminal, teks_nyawa,
)
from pylearn_tui.ui.screens.lesson import LayarPelajaran
from pylearn_tui.ui.theme import BLUE, YELLOW
from pylearn_tui.ui.widgets import Bilah, AreaKode, bilah_atas, panel_contoh


def format_waktu(detik):
    """Mengubah detik menjadi teks 'MM:SS' (kuning, dengan ikon jam)."""
    menit, detik = divmod(max(detik, 0), 60)
    return Text(f"⏱ {menit:02d}:{detik:02d}", style=f"bold {YELLOW}")


def tik_ujian(screen):
    """Dipanggil tiap detik: mengurangi waktu, memperbarui timer, dan menggagalkan kalau waktu habis."""
    sesi = screen.sesi
    sesi.kurangi_detik()

    try:
        screen.query_one("#timer", Static).update(format_waktu(sesi.sisa_waktu))
    except Exception:
        pass  # layar sedang berganti dan timer belum/tidak ada lagi

    if sesi.sisa_waktu <= 0:
        gagal(screen, "Waktu Habis")


def gagal(screen, judul):
    """Membuka layar gagal ujian dengan tombol untuk mengulang."""
    app = screen.app
    spek = screen.spek
    if screen not in app.screen_stack:
        return
    # Dialog keluar bisa sedang terbuka saat waktu habis: tutup dulu,
    # supaya yang diganti layar ujiannya, bukan dialognya.
    while app.screen is not screen:
        app.pop_screen()

    # `jump` ada di ExamScreen, atau di ujian induk kalau layar ini studi kasus
    lompat = getattr(screen, "lompat", None)
    if not lompat:
        parent = getattr(screen, "ujian_induk", None)
        lompat = getattr(parent, "lompat", None)

    def try_again():
        app.mulai_ujian(spek, lompat)

    app.switch_screen(LayarGagalUjian(judul, "Pelajari ulang materinya lalu ulangi ujian.", try_again, "ULANGI UJIAN"))


def bilah_atas_ujian(bar_value):
    """Bilah atas ujian: tombol tutup, progres, timer, dan nyawa."""
    bilah = Bilah(id="lbar")
    bilah.value = bar_value
    return Horizontal(bilah_atas(), bilah, Static(format_waktu(0), id="timer"), Static(id="lheart"), classes="topbar")


def kartu_info(judul, subjudul):
    """Kotak info kecil di layar pengantar ujian."""
    return Static(Text(f"{judul}\n{subjudul}", justify="center"), classes="ecard")


class LayarPengantarUjian(Screen):
    """Layar pengantar ujian: ringkasan isi ujian dan tombol mulai."""

    def __init__(self, spek, lompat=None):
        super().__init__()
        self.spek = spek
        self.lompat = lompat

    def compose(self) -> ComposeResult:
        menit = self.spek.detik // 60
        detik = self.spek.detik % 60

        with Vertical(classes="col"):
            yield Horizontal(bilah_atas(), classes="topbar")
            with Vertical(classes="center-box"):
                yield Static(ikon("trophy", YELLOW), classes="bigicon")
                yield Label("UJIAN AKHIR MODUL", classes="kick c")
                yield Label(self.spek.judul, classes="h1 c")
                yield Static(self.spek.judul_modul, classes="sub c")
                with Grid(id="einfo"):
                    yield kartu_info(f"{len(self.spek.daftar_kuis)} Kuis", "Tanpa bantuan Materi")
                    yield kartu_info("1 Studi Kasus", "Objektif + Kode")
                    yield kartu_info(f"{menit:02d}:{detik:02d}", "Timer hitung mundur")
                    yield kartu_info("3 Nyawa", "Batas kesalahan")
                yield Horizontal(
                    Button("KEMBALI", id="ei-back"),
                    Button("MULAI UJIAN", id="ei-go", variant="primary"),
                    classes="two",
                )

    @on(Button.Pressed, "#lx, #ei-back")
    def kembali(self):
        self.app.pop_screen()

    @on(Button.Pressed, "#ei-go")
    def lanjut(self):
        self.app.mulai_ujian(self.spek, self.lompat)


class LayarUjian(LayarPelajaran):
    """Bagian 1 ujian: kuis satu per satu. Memakai ulang tampilan LessonScreen."""

    def __init__(self, spek, lompat=None):
        super().__init__(None)
        self.spek = spek
        self.lompat = lompat
        self.sesi = SesiUjian(spek)
        self.daftar_langkah = [ke_langkah(kuis) for kuis in spek.daftar_kuis]
        self.riwayat_jawaban = []  # daftar jawaban untuk halaman review

    @property
    def nomor(self):
        return self.sesi.nomor_langkah

    def catat(self, jawabanku, ok):
        """Mencatat jawaban kuis (nyawa baru dikurangi saat advance)."""
        kuis = self.spek.daftar_kuis[self.sesi.nomor_langkah]
        if kuis.jenis == "arrange":
            jawaban_benar = " ".join(kuis.jawaban)
        else:
            jawaban_benar = kuis.jawaban

        self.riwayat_jawaban.append({
            "question": kuis.soal,
            "mine": jawabanku,
            "right": jawaban_benar,
            "ok": ok,
            "why": kuis.penjelasan or "",
            "code": False,
        })
        self.tertunda = ok

    def compose(self) -> ComposeResult:
        with Vertical(classes="col"):
            yield bilah_atas_ujian(0)
            yield VerticalScroll(id="lbody")
        with Container(id="lfoot"):
            with Horizontal(id="lin"):
                with Vertical(id="fbtext"):
                    yield Label(id="fb-title")
                    yield Static(id="fb-msg")
                yield Button("", id="lgo", variant="primary")

    async def on_mount(self):
        await super().on_mount()
        self.set_interval(1, lambda: tik_ujian(self))

    async def tampilkan(self):
        await super().tampilkan()
        self.query_one("#timer", Static).update(format_waktu(self.sesi.sisa_waktu))

    async def maju(self):
        """Pindah ke kuis berikutnya, studi kasus, atau layar gagal."""
        self.sesi.jawaban(self.tertunda)

        if self.sesi.gagal:
            gagal(self, "Nyawa Habis")
        elif self.sesi.di_studi_kasus:
            self.app.switch_screen(LayarStudiKasus(self))
        else:
            await self.tampilkan()


class LayarStudiKasus(LayarEditor):
    """Bagian 2 ujian: studi kasus dengan beberapa objektif dan editor kode."""

    def __init__(self, kuis):
        super().__init__(kuis.spek.data, kuis.spek.masukan, kuis.spek.awal)
        self.ujian_induk = kuis
        self.sesi = kuis.sesi
        self.spek = kuis.spek
        self.kuis = kuis.riwayat_jawaban

        # Hitung kuis yang salah
        self.salah = 0
        for jawaban in kuis.riwayat_jawaban:
            if not jawaban["ok"]:
                self.salah += 1

        self.terpenuhi = [False] * len(self.spek.daftar_objektif)  # status tiap objektif

    @property
    def kode(self):
        """Kode terakhir yang dijalankan (dibaca layar hasil ujian)."""
        return self.last_code

    def compose(self) -> ComposeResult:
        with Vertical(classes="col"):
            yield bilah_atas_ujian(0.8)
            with VerticalScroll():
                with Vertical(classes="mission exam"):
                    yield Label("UJIAN AKHIR BAGIAN 2 · STUDI KASUS", classes="kick-sm")
                    yield Label(self.spek.judul_kasus, classes="h1")
                    yield Static(self.spek.skenario_kasus, classes="sub", markup=False)
                    if self.spek.contoh:
                        yield panel_contoh(self.spek.contoh)
                    yield Label("OBJEKTIF", classes="kick-sm")
                    for nomor, objektif in enumerate(self.spek.daftar_objektif):
                        yield Static(Text(f"  {IKON['cross']}  {objektif.label}"), id=f"obj{nomor}", classes="obj")

                yield kartu_editor(
                    "ujian_case.py",
                    AreaKode(self.spek.awal, data=self.spek.data, id="area", show_line_numbers=True),
                    "UJI COBA", "KIRIM UJIAN",
                )
                yield panel_terminal("Tekan Uji Coba untuk melihat output programmu.")

    def on_mount(self):
        self.set_interval(1, lambda: tik_ujian(self))
        self.perbarui_nyawa()
        self.query_one("#timer", Static).update(format_waktu(self.sesi.sisa_waktu))

    def perbarui_nyawa(self):
        """Memperbarui tampilan jumlah nyawa."""
        self.query_one("#lheart", Static).update(teks_nyawa(self.sesi.nyawa))

    def perbarui_objektif(self, kode):
        """Menilai tiap objektif dan memperbarui tanda centang / silangnya."""
        # Sebuah objektif terpenuhi kalau SEMUA pengecekannya lolos
        self.terpenuhi = []
        for objektif in self.spek.daftar_objektif:
            daftar_hasil = periksa(objektif.daftar_cek, kode, self.data_kode, self.masukan_kode)
            self.terpenuhi.append(all(h.lolos for h in daftar_hasil))

        for nomor, is_met in enumerate(self.terpenuhi):
            label = self.spek.daftar_objektif[nomor].label
            widget = self.query_one(f"#obj{nomor}", Static)
            widget.set_class(is_met, "met")
            sign = IKON["check"] if is_met else IKON["cross"]
            widget.update(Text(f"  {sign}  {label}"))

    def jalankan_kode(self, kapan):
        """Menjalankan kode seperti biasa, lalu memperbarui status objektif."""
        keluaran, error = super().jalankan_kode(kapan)
        self.perbarui_objektif(self.last_code)
        return keluaran, error

    def uji_coba(self):
        # Penilaian objektif memakai data tes; terminalnya lalu dijalankan interaktif
        self.jalankan_kode("Saat Jalankan")
        if "input(" in self.last_code:
            self.mulai_terminal(self.last_code, self.area_kode.terkunci, catat_galat=False)

    def kirim(self):
        """Mengirim studi kasus: lulus kalau tidak error dan semua objektif terpenuhi."""
        _, error = self.jalankan_kode("Saat Kirim")
        ok = not error and all(self.terpenuhi)
        self.sesi.kirim_kasus(ok)

        if ok:
            self.app.switch_screen(LayarHasilUjian(self))
            return

        self.salah += 1
        self.perbarui_nyawa()
        if self.sesi.gagal:
            gagal(self, "Nyawa Habis")
            return
        self.app.notify("Belum memenuhi semua objektif.", severity="warning")


class LayarHasilUjian(MixinSalin, Screen):
    """Layar hasil setelah lulus ujian."""

    def __init__(self, case):
        super().__init__()
        self.spek = case.spek
        self.lompat = case.ujian_induk.lompat
        self.kuis = case.kuis
        self.salah = case.salah
        self.kode = case.kode
        self.daftar_galat = case.daftar_galat

    def on_mount(self):
        """Menandai pelajaran yang terbuka karena lulus ujian sebagai selesai."""
        self.app.tandai_selesai(selesai_setelah_ujian(muat_kurikulum(), self.spek, self.lompat))

    def compose(self) -> ComposeResult:
        total = len(self.kuis)
        if total:
            jawaban_benar = 0
            for jawaban in self.kuis:
                if jawaban["ok"]:
                    jawaban_benar += 1
            skor = round(100 * jawaban_benar / total)
        else:
            skor = 100

        with Vertical(classes="col"):
            yield Horizontal(bilah_atas(), classes="topbar")
            with VerticalScroll():
                yield Static(ikon("trophy", f"italic {YELLOW}"), classes="bigicon")
                yield Label(f"{self.spek.judul} Lulus!", classes="h1 c")
                yield Label("Level berikutnya sudah terbuka.", classes="sub c")

                with Horizontal(classes="stats"):
                    yield kotak_statistik(f"{skor}%", "Skor kuis", "g", IKON["target"])
                    yield kotak_statistik(f"{self.salah}x", "Percobaan\nsalah", "n", IKON["cross"])
                    yield kotak_statistik("Lulus", "Studi Kasus", "p", IKON["check"])

                yield Label("Review Jawaban Kuis", classes="card-title pad")
                for nomor, jawaban in enumerate(self.kuis, 1):
                    yield kartu_ulasan(nomor, jawaban, penjelasan=False)

                # Judul review studi kasus + jumlah salah
                if self.daftar_galat:
                    pill = Static(f"{len(self.daftar_galat)}x salah", classes="pill bad")
                else:
                    pill = Static("0x salah", classes="pill")
                yield Horizontal(
                    Label("Review Studi Kasus", classes="card-title"),
                    Static(classes="grow"),
                    pill,
                    classes="cardhead pad rwh",
                )

                yield kartu_kode("Kode Kamu · ujian_case.py", f"{self.spek.data}\n{self.kode}" if self.spek.data else self.kode)

                if self.daftar_galat:
                    yield from kartu_galat(self.daftar_galat)
                else:
                    pesan = Text(f"{IKON['check']}  Tidak ada error sebelumnya pada studi kasus.",
                                   style=f"bold {BLUE}")
                    yield Static(pesan, classes="card")

                yield Horizontal(
                    Button("KEMBALI", id="er-back"),
                    Button("LANJUT", id="er-next", variant="primary"),
                    classes="two end",
                )

    @on(Button.Pressed, "#er-back")
    def kembali(self):
        self.app.pop_screen()

    @on(Button.Pressed, "#lx")
    def tutup(self):
        self.app.pop_screen()

    @on(Button.Pressed, "#er-next")
    def berikutnya(self):
        self.app.lanjut_berikutnya(self.spek.id)
