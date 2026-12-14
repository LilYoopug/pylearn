"""Test tampilan dengan harness headless Textual (run_test + Pilot), tanpa terminal asli."""
import asyncio
from types import SimpleNamespace

import pytest

from pylearn_tui.app import PyLearn
from pylearn_tui.ui.widgets import AreaKode
from pylearn_tui.content.loader import muat_kurikulum, muat_pelajaran
from pylearn_tui.services import store
from pylearn_tui.ui.screens.materi import TampilanMateri
from pylearn_tui.ui.screens.lesson import LayarHasil
from pylearn_tui.ui.theme import MODUL_WARNA
from pylearn_tui.ui.theme import KELUARAN, RED
from pylearn_tui.ui.widgets import Keping, KotakKeluaran

UKURAN = [(60, 40), (60, 70), (130, 50)]


def jalankan(tmp_path, size, uji, selesai=0):
    ids = [p.id for u in muat_kurikulum() for p in u.daftar_pelajaran]
    lokasi = tmp_path / "data.json"
    store.simpan(store.DataPengguna(onboarded=True, completed=ids[:selesai]), lokasi)

    async def utama():
        app = PyLearn(lokasi)
        async with app.run_test(size=size) as pilot:
            await pilot.pause(0.2)
            await uji(app, pilot)

    asyncio.run(utama())


@pytest.mark.parametrize("size", UKURAN)
def test_warna_banner_mengikuti_garis_modul(tmp_path, size):
    async def uji(app, pilot):
        gulir = app.screen.query_one("TampilanBelajar VerticalScroll")
        banner = app.screen.query_one("#banner-top SpandukLebar")
        assert banner.region.bottom == gulir.region.y

        async def gulir_ke(y):
            gulir.scroll_to(y=y, animate=False, immediate=True)
            await pilot.pause()
            app.screen.query_one("TampilanBelajar").perbarui_banner(gulir)  # tanpa menunggu timer
            await pilot.pause()

        for nomor, garis in enumerate(app.screen.query(".divider"), 1):
            y = garis.parent.virtual_region.y + garis.virtual_region.y
            for posisi, harapan in ((y - 1, nomor - 1), (y, nomor), (y - 1, nomor - 1)):
                if posisi >= gulir.max_scroll_y:
                    continue  # di dasar gulir banner menunjukkan unit terakhir
                await gulir_ke(posisi)
                assert int(gulir.scroll_y) == posisi
                assert banner.nomor == harapan
                assert banner.styles.background.hex.lower() == MODUL_WARNA[harapan]["base"]

    jalankan(tmp_path, size, uji)


def test_tile_terkunci_materi_sama_dengan_level(tmp_path):
    async def uji(app, pilot):
        level = next(t for t in app.screen.query("Ubin") if t.variant == "default")
        await pilot.click("#nav-materi")
        materi = app.screen.query_one(".ttile.lock")
        assert materi.styles.background == level.styles.background
        assert materi.styles.border_top == level.styles.border_top
        assert materi.styles.border_bottom == level.styles.border_bottom

    jalankan(tmp_path, (60, 40), uji)


def test_klik_materi_berulang_tidak_crash(tmp_path):
    async def uji(app, pilot):
        await pilot.click("#nav-materi")
        materi = app.screen.query_one(TampilanMateri)
        for _ in range(2):
            await pilot.click(".thead")
            await pilot.click(".ttext")
        assert materi.is_attached

    jalankan(tmp_path, (60, 40), uji)


def test_editor_dan_potongan_kode_berwarna(tmp_path):
    async def uji(app, pilot):
        editor = AreaKode('print("hai")', show_line_numbers=True)
        await app.screen.mount(editor, Keping('print("hai")', "x"))
        await pilot.pause()
        assert editor._highlights  # berwarna, lewat tree-sitter ataupun Pygments
        assert app.screen.query_one(Keping).label.spans

    jalankan(tmp_path, (60, 40), uji)


def test_lanjut_membuka_level_berikutnya(tmp_path):
    async def uji(app, pilot):
        app.push_screen(LayarHasil(muat_pelajaran("0101_program-pertama"), SimpleNamespace(ulasan=[])))
        await pilot.pause()
        app.screen.query_one("#res-next").press()
        await pilot.pause(0.2)
        assert app.screen.pelajaran.id == "0102_membuat-variabel"

    jalankan(tmp_path, (60, 40), uji)


def test_baris_data_terkunci(tmp_path) -> None:
    """Baris data tidak bisa diubah; baris di bawahnya bisa."""
    async def uji(app, pilot):
        editor = AreaKode("x", data="score = 45", id="kunci")
        await app.screen.mount(editor)
        editor.move_cursor((0, 0))
        editor.insert("abc")
        editor.move_cursor((1, 0))
        editor.action_delete_left()
        editor.select_all()
        editor.delete(*editor.selection)
        assert editor.text == "score = 45\nx"
        editor.insert("y", (1, 1))
        assert editor.kode_pelajar == "xy"

    jalankan(tmp_path, (60, 40), uji)


def test_klik_tile_yang_terbuka_menutup_kartu(tmp_path):
    """Mengetuk tile yang sedang ditahan menutup kartunya, bukan crash."""
    async def uji(app, pilot):
        tile = next(t for t in app.screen.query("Ubin") if t.kartu)
        await pilot.click(tile)
        await pilot.pause(0.2)
        assert app.screen.ditahan is tile
        await pilot.click(tile)
        await pilot.pause(0.2)
        assert app.screen.ditahan is None
        assert not app.screen.query_one("#card").has_class("-open")

    jalankan(tmp_path, (60, 40), uji)


def test_waktu_habis_saat_dialog_keluar_terbuka(tmp_path):
    """Layar ujian tidak boleh tertinggal di bawah layar gagal."""
    async def uji(app, pilot):
        app.mulai_pelajaran("0110_ujian")
        await pilot.pause(0.2)
        app.screen.lanjut()
        await pilot.pause(0.3)
        ujian = app.screen
        await pilot.click("#lx")
        await pilot.pause(0.2)
        ujian.sesi.sisa_waktu = 1
        await pilot.pause(1.5)
        assert ujian not in app.screen_stack
        assert type(app.screen).__name__ == "LayarGagalUjian"

    jalankan(tmp_path, (60, 40), uji)


def test_input_interaktif_di_panel_output(tmp_path):
    async def uji(app, pilot):
        from pylearn_tui.ui.widgets import jalankan_di_panel
        app.mulai_pelajaran("0104_membaca-input")
        await pilot.pause(0.3)
        panel = app.screen.query_one(".outbox")
        jalankan_di_panel(panel, 'a = input("Nama? ")\nb = input()\nprint(a, b)')
        for teks in ("Ani", "Solo"):
            await pilot.pause(0.2)
            panel.query_one(".masukan").value = teks
            await panel.query_one(".masukan").action_submit()
        await pilot.pause(0.2)
        assert not panel.query(".masukan")
        assert "Ani Solo" in str(panel.query_one(".outbody").render())

    jalankan(tmp_path, (60, 40), uji)


def test_tombol_simpan_dan_panah_materi(tmp_path):
    async def uji(app, pilot):
        simpan = app.screen.query_one("#name-save")
        assert simpan.disabled
        app.screen.query_one("#name-in").value = "Budi"
        await pilot.pause(0.1)
        assert not simpan.disabled
        await pilot.click("#nav-materi")
        await pilot.pause(0.5)
        assert app.screen.query_one("#jump-materi").has_class("-show")
        await pilot.click("#jump-materi")
        await pilot.pause(1.5)
        assert not app.screen.query_one("#jump-materi").has_class("-show")

    jalankan(tmp_path, (60, 40), uji, selesai=40)


def test_peta_highlight_pygments_untuk_cadangan():
    from pylearn_tui.ui.widgets import peta_highlight_pygments

    peta = peta_highlight_pygments('if x > 0:\n    print("hai")  # tes\n"""a\nb"""\n')
    nama0 = {n for _, _, n in peta[0]}
    nama1 = {n for _, _, n in peta[1]}
    assert "keyword" in nama0
    assert {"string", "comment"} <= nama1
    assert 2 in peta and 3 in peta  # string multibaris mewarnai tiap barisnya


def test_editor_tetap_berwarna_tanpa_tree_sitter(tmp_path, monkeypatch):
    import pylearn_tui.ui.widgets as w

    monkeypatch.setattr(w, "_tree_sitter_python_siap", lambda: False)

    async def uji(app, pilot):
        editor = AreaKode("if x:\n    print(1)", show_line_numbers=True)
        await app.screen.mount(editor)
        await pilot.pause()
        assert not editor.is_syntax_aware
        assert editor._highlights[0]

    jalankan(tmp_path, (60, 40), uji)


def test_warna_keluaran_ditentukan_flag_error_bukan_isi_teks():
    """print("Error: x") milik pelajar tidak boleh membuat output merah; error asli tetap merah."""
    from textual.app import App
    from textual.widgets import Static

    class Kecil(App):
        def compose(self):
            yield KotakKeluaran()

    async def utama():
        app = Kecil()
        async with app.run_test(size=(60, 20)) as pilot:
            kotak = app.query_one(KotakKeluaran)
            isi = kotak.query_one(".outbody", Static)

            kotak.update("Error: cuma teks")
            await pilot.pause()
            assert KELUARAN in str(isi.render().spans[0].style)

            kotak.update("Baris 1: Exception: x", is_error=True)
            await pilot.pause()
            assert RED in str(isi.render().spans[0].style)

    asyncio.run(utama())
