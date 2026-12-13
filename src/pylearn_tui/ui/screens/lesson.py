"""Layar pelajaran: pelajaran klasik (slide), pelajaran studio (misi coding), dan hasilnya."""
from rich.text import Text
from textual import on
from textual.binding import Binding
from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Label, Static, TextArea

from pylearn_tui.content.loader import judul_pelajaran
from pylearn_tui.core.models import PETUNJUK_DI, SOLUSI_DI
from pylearn_tui.core.sessions import SesiKlasik, SesiStudio
from pylearn_tui.core.steps import gabung_data, ke_langkah
from pylearn_tui.services.runner import jalankan_detail, periksa
from pylearn_tui.ui.components import (
    LayarEditor, LayarGagalUjian, MixinSalin, kartu_editor, kartu_galat, kartu_keluaran,
    kartu_kode, kartu_ulasan, kotak_statistik, panel_terminal, tanya_keluar, teks_nyawa,
)
from pylearn_tui.ui.icons import IKON, ikon
from pylearn_tui.ui.theme import BLUE, NAVY, WHITE, YELLOW
from pylearn_tui.ui.widgets import (
    Bilah, Keping, BarisIsian, AreaKode, Opsi, KotakKeluaran, kotak_kode, panel_kode, panel_contoh, jalankan_di_panel, bilah_atas, warnai_kode,
)

# Warna angka pada kotak statistik, dipilih lewat kode satu huruf


# --------------------------------------------------------------------------- #
# Pelajaran klasik
# --------------------------------------------------------------------------- #
class LayarPelajaran(Screen):
    """Layar pelajaran klasik: menampilkan satu slide per langkah."""

    BINDINGS = [Binding("q", "konfirmasi_keluar", "Keluar", show=False)]

    def action_konfirmasi_keluar(self):
        tanya_keluar(self)

    def __init__(self, pelajaran):
        super().__init__()
        self.pelajaran = pelajaran

        if pelajaran:
            self.sesi = SesiKlasik(pelajaran)
            self.daftar_langkah = [ke_langkah(slide) for slide in pelajaran.daftar_slide]
        else:  # dipakai oleh ExamScreen, yang mengisi sendiri
            self.sesi = None
            self.daftar_langkah = []

        self.pilihan = None        # nomor pilihan yang dipilih (pilihan ganda)
        self.isian = None       # potongan yang dipilih (isian)
        self.susunan = []          # potongan yang sudah disusun (susun kode)
        self.tersedia = []         # potongan yang masih tersedia (susun kode)
        self.fase = "answer"  # "answer" = menjawab, "feedback" = melihat hasil jawaban

    @property
    def nomor(self):
        """Nomor langkah saat ini."""
        return self.sesi.indeks

    @property
    def nyawa(self):
        return self.sesi.nyawa

    @property
    def langkah_ini(self):
        """Langkah (objek dari core.steps) yang sedang ditampilkan."""
        return self.current

    def compose(self) -> ComposeResult:
        with Vertical(classes="col"):
            yield Horizontal(bilah_atas(), Bilah(id="lbar"), Static(id="lheart"), classes="topbar")
            yield VerticalScroll(id="lbody")
        with Container(id="lfoot"):
            with Horizontal(id="lin"):
                with Vertical(id="fbtext"):
                    yield Label(id="fb-title")
                    yield Static(id="fb-msg")
                yield Button("", id="lgo", variant="primary")

    async def on_mount(self):
        await self.tampilkan()

    # ---- Menampilkan langkah ----
    async def tampilkan(self):
        """Menampilkan langkah saat ini sesuai jenisnya."""
        langkah = self.daftar_langkah[self.nomor]
        self.current = langkah
        jenis_langkah = langkah.jenis

        # Reset keadaan
        self.pilihan = None
        self.isian = None
        self.fase = "answer"
        self.susunan = []
        self.tersedia = list(langkah.tokens) if jenis_langkah == "arrange" else []

        footer = self.query_one("#lfoot")
        footer.remove_class("ok", "bad")
        self.query_one("#lbar", Bilah).value = self.nomor / len(self.daftar_langkah)
        self.query_one("#lheart", Static).update(teks_nyawa(self.nyawa))

        # Tombol utama: label dan status aktif sesuai jenis langkah
        tombol_lanjut = self.query_one("#lgo", Button)
        tombol_lanjut.variant = "primary"
        if jenis_langkah == "study":
            tombol_lanjut.label = "PAHAM, LANJUT"
        else:
            tombol_lanjut.label = "PERIKSA"
        tombol_lanjut.disabled = jenis_langkah != "code"
        if jenis_langkah == "study":
            # kunci sebentar supaya klik ganda tidak melompati slide
            self.set_timer(0.3, lambda: self.buka_kunci(langkah))

        isi = self.query_one("#lbody")
        await isi.remove_children()

        daftar_widget = []

        if jenis_langkah == "study":
            daftar_widget = [
                Label(langkah.title, classes="h1", markup=False),
                Static(langkah.text, classes="sub", markup=False),
                kotak_kode(langkah.code),
                Button(ikon("play", WHITE) + Text("  Jalankan Contoh"), classes="run-ex"),
                KotakKeluaran(classes="outbox hidden"),
            ]

        elif jenis_langkah == "choice":
            daftar_widget = [Label(langkah.prompt, classes="h1", markup=False)]
            if langkah.code:
                daftar_widget.append(kotak_kode(langkah.code))
            for nomor, opsi in enumerate(langkah.options):
                daftar_widget.append(Opsi(opsi, nomor))

        elif jenis_langkah == "cloze":
            daftar_widget = [Label(langkah.prompt, classes="h1", markup=False)]
            if langkah.code:
                daftar_widget.append(kotak_kode(langkah.code))
            daftar_widget.append(self.baris_isian())
            chips = [Keping(teks, teks) for teks in langkah.chips]
            daftar_widget.append(Horizontal(*chips, classes="chips"))

        elif jenis_langkah == "arrange":
            daftar_widget = [
                Label(langkah.prompt, classes="h1", markup=False),
                Static("Ketuk potongan sesuai urutan", classes="sub"),
                Horizontal(id="ans", classes="chips line"),
                Horizontal(id="pool", classes="chips"),
            ]

        elif jenis_langkah == "code":
            daftar_widget = [
                Label(langkah.prompt, classes="h1", markup=False),
                Static(Text(langkah.goal), classes="sub"),
                *([panel_contoh(langkah.contoh)] if langkah.contoh else []),
                AreaKode(langkah.start, data=langkah.data, id="editor", show_line_numbers=True),
                Button(ikon("play", NAVY) + Text("  JALANKAN"), id="ed-run", variant="primary"),
                KotakKeluaran(classes="outbox hidden", id="ed-out"),
            ]

        await isi.mount(*daftar_widget)

        if jenis_langkah == "arrange":
            await self.gambar_ulang_susun()
        if jenis_langkah == "code":
            self.query_one("#editor", TextArea).focus()

    def buka_kunci(self, langkah):
        """Mengaktifkan tombol slide materi lagi (kalau slide itu masih tampil)."""
        if self.current is langkah and self.is_attached:
            self.query_one("#lgo", Button).disabled = False

    def baris_isian(self):
        """Satu baris kode dengan bagian kosong yang bisa diisi."""
        langkah = self.langkah_ini
        if self.isian:
            blank = Static(warnai_kode(self.isian), id="blank", classes="filled")
        else:
            blank = Static("____", id="blank", classes="")

        return BarisIsian(
            Static("1", classes="cl-num"),
            Static(warnai_kode(langkah.pre.rstrip()), classes="cl-txt"),
            blank,
            Static(warnai_kode(langkah.post), classes="cl-txt"),
            classes="clozeline",
        )

    async def gambar_ulang_susun(self):
        """Menggambar ulang potongan jawaban (atas) dan potongan tersedia (bawah)."""
        baris_jawaban = self.query_one("#ans")
        baris_tersedia = self.query_one("#pool")
        await baris_jawaban.remove_children()
        await baris_tersedia.remove_children()
        await baris_jawaban.mount(*[Keping(teks, teks) for teks in self.susunan])
        await baris_tersedia.mount(*[Keping(teks, teks) for teks in self.tersedia])
        self.query_one("#lgo", Button).disabled = not self.susunan

    # ---- Input pengguna ----
    @on(Button.Pressed, "#lx")
    def tekan_tutup(self):
        tanya_keluar(self)

    @on(Button.Pressed, ".run-ex")
    def jalankan_contoh(self, event):
        """Menjalankan contoh kode pada slide materi lalu menampilkan outputnya."""
        box = event.button.parent.query_one(".outbox", KotakKeluaran)
        jalankan_di_panel(box, self.langkah_ini.code)

    @on(Button.Pressed, "#ed-run")
    def jalankan_editor(self):
        """Menjalankan kode di editor soal coding."""
        box = self.query_one("#ed-out", KotakKeluaran)
        editor = self.query_one("#editor", AreaKode)
        jalankan_di_panel(box, editor.kode_pelajar, self.langkah_ini.data, editor.terkunci)
        self.query_one("#lgo", Button).disabled = False

    @on(Button.Pressed, ".opt")
    def pilih(self, event):
        """Memilih satu jawaban pilihan ganda."""
        if self.fase != "answer":
            return
        self.pilihan = event.button.indeks
        for opsi in self.query(Opsi):
            if opsi is event.button:
                opsi.variant = "primary"
            else:
                opsi.variant = "default"
        self.query_one("#lgo", Button).disabled = False

    @on(Button.Pressed, ".chip")
    async def tekan_keping(self, event):
        """Menekan potongan: mengisi bagian kosong, atau memindahkan potongan susunan."""
        if self.fase != "answer":
            return

        jenis_langkah = self.langkah_ini.jenis
        value = event.button.value
        if event.button.parent is None:  # keping sudah dipindah oleh tekanan sebelumnya
            return

        if jenis_langkah == "cloze":
            self.isian = value
            self.query_one("#blank", Static).update(warnai_kode(self.isian))
            self.query_one("#blank").add_class("filled")
            self.query_one("#lgo", Button).disabled = False

        elif jenis_langkah == "arrange":
            if event.button.parent.id == "pool":
                # Dari daftar tersedia pindah ke susunan jawaban
                if value not in self.tersedia:
                    return
                self.tersedia.remove(value)
                self.susunan.append(value)
            else:
                # Dari susunan jawaban kembali ke daftar tersedia
                if value not in self.susunan:
                    return
                self.susunan.remove(value)
                self.tersedia.append(value)
            await self.gambar_ulang_susun()

    @on(TextArea.Changed, "#editor")
    def diedit(self, event):
        self.query_one("#lgo", Button).disabled = False

    def periksa_jawaban(self):
        """Memeriksa jawaban pelajar.

        Mengembalikan (benar_atau_tidak, jawaban_pelajar, catatan, error).
        """
        langkah = self.langkah_ini
        jenis_langkah = langkah.jenis
        catatan = langkah.good
        error = None

        if jenis_langkah == "choice":
            ok = self.pilihan == langkah.answer
            jawabanku = langkah.options[self.pilihan]
        elif jenis_langkah == "cloze":
            ok = self.isian == langkah.answer
            jawabanku = self.isian
        elif jenis_langkah == "arrange":
            ok = self.susunan == langkah.answer
            jawabanku = " ".join(self.susunan)
        else:  # soal coding
            jawabanku = self.query_one("#editor", AreaKode).kode_pelajar
            hasil = periksa(langkah.checks, jawabanku, langkah.data, langkah.masukan)
            ok = all(h.lolos for h in hasil)
            _, error, _ = jalankan_detail(jawabanku, langkah.data, langkah.masukan)
            if error:
                catatan = error["why"] or error["msg"]

        return ok, jawabanku, catatan, error

    @on(Button.Pressed, "#lgo")
    async def lanjut(self):
        """Tombol utama: PERIKSA, LANJUT, atau PAHAM."""
        langkah = self.langkah_ini
        jenis_langkah = langkah.jenis

        # Tekanan beruntun yang antre sebelum tombol dikunci diabaikan
        if self.query_one("#lgo", Button).disabled:
            return

        # Sudah melihat hasil, atau slide materi: langsung lanjut
        if self.fase == "feedback" or jenis_langkah == "study":
            await self.maju()
            return

        ok, jawabanku, catatan, error = self.periksa_jawaban()
        self.catat(jawabanku, ok)

        # Soal coding yang salah: pelajar boleh mencoba lagi, cukup tampilkan peringatan
        if jenis_langkah == "code" and not ok and not self.sesi.gagal:
            self.query_one("#lheart", Static).update(teks_nyawa(self.nyawa))
            pesan = catatan if error else langkah.why
            self.app.notify(pesan, severity="warning", markup=False)
            return

        # Tampilkan hasil jawaban di bilah bawah
        self.fase = "feedback"
        footer = self.query_one("#lfoot")
        footer.add_class("ok" if ok else "bad")

        if ok:
            self.query_one("#fb-title", Label).update("Benar!")
            self.query_one("#fb-msg", Static).update(Text(catatan))
        else:
            self.query_one("#fb-title", Label).update("Kurang tepat")
            self.query_one("#fb-msg", Static).update(Text(langkah.why))

        tombol_lanjut = self.query_one("#lgo", Button)
        tombol_lanjut.label = "LANJUT"
        tombol_lanjut.variant = "success" if ok else "error"
        self.query_one("#lheart", Static).update(teks_nyawa(self.nyawa))

        # Pilihan ganda: warnai pilihan benar (hijau) dan pilihan salah (merah)
        if jenis_langkah == "choice":
            for opsi in self.query(Opsi):
                if opsi.indeks == langkah.answer:
                    opsi.variant = "success"
                elif opsi.indeks == self.pilihan:
                    opsi.variant = "error"
                else:
                    opsi.variant = "default"

    def catat(self, jawabanku, ok):
        """Mencatat jawaban ke sesi."""
        self.sesi.catat_soal(jawabanku, ok)
        self.sesi.jawaban(ok)

    async def maju(self):
        """Pindah ke langkah berikutnya, layar hasil, atau layar gagal."""
        sesi = self.sesi

        if self.langkah_ini.jenis == "study" and self.fase == "answer":
            sesi.maju()

        if sesi.gagal:
            pelajaran = self.pelajaran

            def try_again():
                self.app.switch_screen(LayarPelajaran(pelajaran))

            self.app.switch_screen(LayarGagalUjian(
                "Nyawa Habis", "Pelajari lagi materinya, lalu coba lagi.", try_again, "ULANGI",
            ))
        elif sesi.selesai:
            self.app.switch_screen(LayarHasil(self.pelajaran, sesi))
        else:
            await self.tampilkan()


# --------------------------------------------------------------------------- #
# Hasil pelajaran klasik
# --------------------------------------------------------------------------- #
class LayarHasil(Screen):
    """Layar hasil setelah menyelesaikan pelajaran klasik."""

    def __init__(self, pelajaran, sesi):
        super().__init__()
        self.pelajaran = pelajaran

        self.salah = 0
        self.daftar_hasil = []
        for item in sesi.ulasan:
            self.salah += item.salah
            self.daftar_hasil.append({
                "question": item.soal,
                "mine": item.jawaban,
                "right": item.jawaban_benar,
                "ok": item.lulus and not item.salah,
                "why": item.penjelasan or "",
                "code": item.daftar_cek,
                "data": item.data,
                "masukan": item.masukan,
            })

    def on_mount(self):
        self.app.tandai_selesai([self.pelajaran.id])

    def compose(self) -> ComposeResult:
        daftar_hasil = self.daftar_hasil
        total = len(daftar_hasil)

        coba_pertama = 0  # jumlah soal yang langsung benar
        for item in daftar_hasil:
            if item["ok"]:
                coba_pertama += 1

        akurasi = round(100 * coba_pertama / total) if total else 100

        if self.salah:
            subjudul = f"Ada {self.salah} percobaan salah pada sesi ini."
        else:
            subjudul = "Sempurna, tanpa salah!"

        with Vertical(classes="col"):
            with VerticalScroll():
                yield Static(ikon("trophy", BLUE), classes="bigicon")
                yield Label(f"{judul_pelajaran(self.pelajaran.id)} selesai", classes="h1 c")
                yield Label(subjudul, classes="sub c")

                with Horizontal(classes="stats"):
                    yield kotak_statistik(f"{akurasi}%", "Akurasi\n", "g", IKON["target"])
                    yield kotak_statistik(f"{coba_pertama}/{total}", "Langsung\nbenar", "b", IKON["check"])
                    yield kotak_statistik(str(self.salah), "Percobaan\nsalah", "r", IKON["cross"])

                yield Label("Review Hasil Jawaban", classes="card-title pad")
                for nomor, item in enumerate(daftar_hasil, 1):
                    yield kartu_ulasan(nomor, item)

                yield Horizontal(
                    Button("KEMBALI", id="res-retry"),
                    Button("LANJUT", id="res-next", variant="primary"),
                    classes="two end",
                )

    @on(Button.Pressed, "#res-retry")
    def kembali(self):
        self.app.pop_screen()

    @on(Button.Pressed, "#res-next")
    def berikutnya(self):
        self.app.lanjut_berikutnya(self.pelajaran.id)


# --------------------------------------------------------------------------- #
# Pelajaran studio (misi coding)
# --------------------------------------------------------------------------- #
class LayarStudio(LayarEditor):
    """Layar pelajaran studio: tab Materi (penjelasan + misi) dan tab Kode (editor)."""

    def __init__(self, pelajaran):
        super().__init__(pelajaran.data, pelajaran.masukan, pelajaran.awal)
        self.pelajaran = pelajaran
        self.sesi = SesiStudio()

        # Gabungkan paragraf penjelasan dan poin-poin menjadi satu teks
        paragraphs = list(pelajaran.paragraf_belajar)
        for bullet in pelajaran.poin:
            paragraphs.append("• " + bullet)

        self.isi = {
            "title": pelajaran.judul,
            "example": pelajaran.kode_contoh,
            "mission": pelajaran.teks_misi,
            "expect": pelajaran.catatan_misi,
            "contoh": pelajaran.contoh,
            "data": pelajaran.data,
            "masukan": pelajaran.masukan,
            "start": pelajaran.awal,
            "solution": pelajaran.kode_solusi,
            "hint": pelajaran.teks_petunjuk,
            "text": "\n\n".join(paragraphs),
        }

    @property
    def salah(self):
        """Jumlah percobaan salah."""
        return self.sesi.salah

    def compose(self) -> ComposeResult:
        d = self.isi

        with Vertical(classes="col wide"):
            bilah = Bilah(0.35)
            yield Horizontal(bilah_atas(), bilah, classes="topbar")

            with Horizontal(id="stabs"):
                yield Button("Materi", id="tab-learn", variant="primary")
                yield Button("Kode", id="tab-code")

            with Horizontal(id="sgrid"):
                # Tab Materi
                with VerticalScroll(id="pane-learn", classes="pane"):
                    with Vertical(classes="lesson"):
                        yield Static(ikon("book", YELLOW) + Text(f"  {d['title']}", style="bold"))
                        yield Static(d["text"], classes="sub pad", markup=False)
                        yield panel_kode("Contoh · python", d["example"])
                    with Vertical(classes="mission"):
                        yield Label("Misi", classes="kick")
                        yield Static(d["mission"], markup=False)
                        yield Static(d["expect"], classes="sub pad", markup=False)
                        if d["contoh"]:
                            yield panel_contoh(d["contoh"])
                    yield Label("BANTUAN & PETUNJUK", classes="kick pad helphead")
                    yield Static(id="hint-card", classes="card")
                    yield Static(id="sol-card", classes="card")

                # Tab Kode
                with VerticalScroll(id="pane-code", classes="pane off"):
                    yield kartu_editor(
                        "script.py",
                        AreaKode(d["start"], data=d["data"], id="area", show_line_numbers=True),
                        "JALANKAN", "KIRIM", salin=True,
                    )
                    yield panel_terminal("Tekan Jalankan untuk melihat output programmu.")

    def on_mount(self):
        self.perbarui_bantuan()
        self.area_kode.focus()

    # ---- Kartu petunjuk dan solusi ----
    def teks_bantuan(self, name, buka_di, content, kode=False):
        """Teks kartu bantuan: terkunci (dengan hitungan mundur) atau terbuka (dengan isinya)."""
        sisa = buka_di - self.salah
        teks = Text()

        if sisa > 0:
            # Masih terkunci
            teks.append(f" {IKON['lock']}  {name}", style="bold")
            teks.append("   ")
            teks.append("▬ " * min(self.salah, buka_di), style=f"bold {YELLOW}")
            teks.append("▭ " * sisa, style="dim")
            teks.append(f"\n   {sisa} percobaan salah lagi untuk membuka", style="dim")
        else:
            # Sudah terbuka
            teks.append(f" {IKON['check']}  {name}\n", style=f"bold {BLUE}")
            if kode:
                for baris in warnai_kode(content).split("\n", allow_blank=True):
                    teks.append("   ")
                    teks.append_text(baris)
                    teks.append("\n")
                teks.rstrip()
            else:
                teks.append("   " + content.replace("\n", "\n   "))
        return teks

    def perbarui_bantuan(self):
        """Memperbarui kartu Petunjuk dan Solusi sesuai jumlah percobaan salah."""
        petunjuk = self.teks_bantuan("Petunjuk", PETUNJUK_DI, self.isi["hint"])
        solusi = self.teks_bantuan("Solusi", SOLUSI_DI, self.isi["solution"], kode=True)
        self.query_one("#hint-card", Static).update(petunjuk)
        self.query_one("#sol-card", Static).update(solusi)

    # ---- Input pengguna ----
    @on(Button.Pressed, "#tab-learn, #tab-code")
    def ganti_tab(self, event):
        """Berpindah antara tab Materi dan tab Kode."""
        tampil_kode = event.button.id == "tab-code"

        self.query_one("#pane-learn").set_class(tampil_kode, "off")
        self.query_one("#pane-code").set_class(not tampil_kode, "off")

        if tampil_kode:
            self.query_one("#tab-code", Button).variant = "primary"
            self.query_one("#tab-learn", Button).variant = "default"
        else:
            self.query_one("#tab-code", Button).variant = "default"
            self.query_one("#tab-learn", Button).variant = "primary"

    def kirim(self):
        """Mengirim jawaban: jalankan kode lalu periksa semua pengecekan."""
        keluaran, error = self.jalankan_kode("Saat Kirim")
        kode = self.last_code
        daftar_hasil = periksa(self.pelajaran.daftar_cek, kode, self.pelajaran.data, self.pelajaran.masukan)
        lulus = all(h.lolos for h in daftar_hasil)

        self.sesi.kirim(lulus)

        if lulus:
            self.app.tandai_selesai([self.pelajaran.id])
            self.app.switch_screen(LayarHasilStudio(self.pelajaran, self.isi, kode, keluaran, self.salah, self.daftar_galat))
            return

        if not error:
            self.isi_terminal.tampilkan(keluaran, None, catatan="Belum sesuai dengan misi.")
            self.query_one("#sterm").add_class("err")

        self.perbarui_bantuan()
        self.app.notify("Belum tepat, coba lagi.", severity="warning")


class LayarHasilStudio(MixinSalin, Screen):
    """Layar hasil setelah menyelesaikan pelajaran studio."""

    def __init__(self, pelajaran, d, kode, keluaran, salah, daftar_galat):
        super().__init__()
        self.pelajaran = pelajaran
        self.isi = d
        self.kode = kode
        self.keluaran = keluaran
        self.salah = salah
        self.daftar_galat = daftar_galat

    def compose(self) -> ComposeResult:
        d = self.isi
        akurasi = max(0, 100 - 15 * self.salah)

        if self.salah:
            subjudul = (f"Selesai setelah {self.salah} percobaan salah. "
                        "Bandingkan kodemu dengan solusi dan cek riwayat error di bawah.")
        else:
            subjudul = "Sempurna, langsung benar! Bandingkan kodemu dengan solusi di bawah."

        with Vertical(classes="col"):
            with VerticalScroll():
                yield Static(ikon("trophy", BLUE), classes="bigicon")
                yield Label(f"{d['title']} selesai", classes="h1 c")
                yield Label(subjudul, classes="sub c")

                with Horizontal(classes="stats"):
                    yield kotak_statistik(f"{akurasi}%", "Akurasi", "g", IKON["target"])
                    yield kotak_statistik(f"{self.salah}x", "Percobaan\nsalah", "r", IKON["cross"])
                    yield kotak_statistik(str(len(self.daftar_galat)), "Riwayat\nerror", "y", IKON["info"])

                yield Label("Perbandingan Kode", classes="card-title pad")
                yield kartu_kode("Kode Kamu · script.py", gabung_data(d["data"], self.kode))
                yield kartu_keluaran(">_ Output Kodemu", self.keluaran, "Benar")
                yield kartu_kode("Solusi Referensi", gabung_data(d["data"], d["solution"]))
                yield kartu_keluaran(">_ Output Benar", jalankan_detail(d["solution"], d["data"], d.get("masukan"))[0])

                yield Horizontal(
                    Label("Riwayat Salah & Error", classes="card-title"),
                    Static(classes="grow"),
                    Static(f"{self.salah}x salah", classes="pill bad"),
                    classes="cardhead pad rwh",
                )

                if self.daftar_galat:
                    yield from kartu_galat(self.daftar_galat)
                else:
                    pesan = Text(f"{IKON['check']}  Tidak ada error sebelumnya.", style=f"bold {BLUE}")
                    yield Static(pesan, classes="card")

                yield Horizontal(
                    Button("KEMBALI", id="sr-retry"),
                    Button("LANJUT", id="sr-next", variant="primary"),
                    classes="two end",
                )

    @on(Button.Pressed, "#sr-retry")
    def kembali(self):
        self.app.pop_screen()

    @on(Button.Pressed, "#sr-next")
    def berikutnya(self):
        self.app.lanjut_berikutnya(self.pelajaran.id)
