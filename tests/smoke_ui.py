"""Smoke test UI: menjalankan layar sungguhan lewat Textual Pilot (tanpa terminal asli)."""
import asyncio, json, sys, tempfile, traceback
from pathlib import Path

from textual.widgets import Button, Input, TextArea

from pylearn_tui.app import PyLearn
from pylearn_tui.services import store
from pylearn_tui.content.loader import muat_kurikulum, muat_pelajaran
from pylearn_tui.ui.screens.main import LayarUtama
from pylearn_tui.ui.screens.onboarding import LayarAwal, LayarTingkat
from pylearn_tui.ui.screens.learn import TampilanBelajar
from pylearn_tui.ui.screens.materi import TampilanMateri, PembacaMateri
from pylearn_tui.ui.screens.lesson import LayarPelajaran, LayarHasil, LayarStudio, LayarHasilStudio
from pylearn_tui.ui.screens.exam import LayarPengantarUjian, LayarUjian, LayarStudiKasus, LayarHasilUjian, LayarGagalUjian
from pylearn_tui.ui.widgets import Keping, Opsi

FAILS = []

def _pilihan_count(lid):
    lesson = muat_pelajaran(lid)
    return sum(1 for sl in getattr(lesson, "daftar_slide", []) if sl.jenis in ("choice", "code"))

CLASSIC_IDS = [l.id for u in muat_kurikulum() for l in u.daftar_pelajaran if muat_pelajaran(l.id).jenis == "classic"]
FAIL_ID = max(CLASSIC_IDS, key=_pilihan_count)
print("pelajaran untuk uji gagal:", FAIL_ID, "soal pilihan:", _pilihan_count(FAIL_ID))

def check(cond, pesan):
    if not cond:
        FAILS.append(pesan)
        print("  GAGAL:", pesan)
    else:
        print("  ok:", pesan)

async def press(pilot, screen, selector):
    btn = screen.query_one(selector, Button)
    btn.press()
    await pilot.pause(0.05)

async def solve_step(pilot, screen):
    """Menjawab satu langkah LayarPelajaran/LayarUjian sesuai datanya."""
    step = screen.langkah_ini
    jenis = step.jenis
    if jenis == "study":
        await press(pilot, screen, "#lgo")
    elif jenis == "choice":
        for opt in list(screen.query(Opsi)):
            if opt.indeks == step.answer:
                opt.press(); await pilot.pause(0.05)
        await press(pilot, screen, "#lgo"); await press(pilot, screen, "#lgo")
    elif jenis == "cloze":
        for chip in list(screen.query(Keping)):
            if chip.value == step.answer:
                chip.press(); await pilot.pause(0.05)
                break
        await press(pilot, screen, "#lgo"); await press(pilot, screen, "#lgo")
    elif jenis == "arrange":
        for token in step.answer:
            for chip in list(screen.query(Keping)):
                if chip.value == token and chip.parent.id == "pool":
                    chip.press(); await pilot.pause(0.05)
                    break
        await press(pilot, screen, "#lgo"); await press(pilot, screen, "#lgo")
    elif jenis == "code":
        kode = screen.pelajaran.daftar_slide[screen.nomor].kode_solusi
        screen.query_one("#editor").muat(screen.pelajaran.daftar_slide[screen.nomor].data, kode)
        await press(pilot, screen, "#ed-run")
        await press(pilot, screen, "#lgo"); await press(pilot, screen, "#lgo")
    await pilot.pause(0.05)

async def play_classic(pilot, app, lesson_id):
    app.mulai_pelajaran(lesson_id)
    await pilot.pause(0.2)
    n = 0
    while isinstance(app.screen, LayarPelajaran) and not isinstance(app.screen, LayarUjian) and n < 200:
        await solve_step(pilot, app.screen); n += 1
    check(isinstance(app.screen, LayarHasil), f"{lesson_id}: selesai -> layar hasil ({n} langkah)")
    if isinstance(app.screen, LayarHasil):
        await press(pilot, app.screen, "#res-next")
        await pilot.pause(0.2)
        check(not isinstance(app.screen, LayarUtama), "LANJUT membuka level berikutnya")
        app.pop_screen(); await pilot.pause(0.2)

async def play_fail_classic(pilot, app, lesson_id):
    app.mulai_pelajaran(lesson_id)
    await pilot.pause(0.2)
    for _ in range(120):
        s = app.screen
        if isinstance(s, LayarGagalUjian):
            break
        if isinstance(s, LayarPelajaran):
            st = s.langkah_ini
            if s.fase == "feedback":
                s.query_one("#lgo", Button).press(); await pilot.pause(0.05)
            elif st.jenis == "choice":
                wrong = [o for o in s.query(Opsi) if o.indeks != st.answer][0]
                wrong.press(); await pilot.pause(0.05)
                s.query_one("#lgo", Button).press(); await pilot.pause(0.05)
            elif st.jenis == "code":
                s.query_one("#editor", TextArea).load_text("print('salah')")
                s.query_one("#lgo", Button).press(); await pilot.pause(0.05)
            else:
                await solve_step(pilot, s)
        else:
            await pilot.pause(0.05)
    check(isinstance(app.screen, LayarGagalUjian), "pelajaran klasik: nyawa habis -> layar gagal")
    if isinstance(app.screen, LayarGagalUjian):
        app.screen.query_one("#ef-again", Button).press()
        await pilot.pause(0.2)
        check(isinstance(app.screen, LayarPelajaran), "ulangi dari layar gagal kembali ke pelajaran")

async def play_studio(pilot, app, lesson_id):
    app.mulai_pelajaran(lesson_id)
    await pilot.pause(0.2)
    s = app.screen
    check(isinstance(s, LayarStudio), f"{lesson_id}: layar studio terbuka")
    # salah dulu -> petunjuk/solusi harus ikut berubah
    s.query_one("#area", TextArea).load_text("print('salah')")
    await press(pilot, s, "#btn-send"); await press(pilot, s, "#btn-send")
    await press(pilot, s, "#btn-send")
    await pilot.pause(0.1)
    s = app.screen
    s.query_one("#area").muat(s.pelajaran.data, s.pelajaran.kode_solusi)
    await press(pilot, s, "#btn-send")
    await pilot.pause(0.2)
    check(isinstance(app.screen, LayarHasilStudio), f"{lesson_id}: kirim kode benar -> layar hasil studio")
    if isinstance(app.screen, LayarHasilStudio):
        await press(pilot, app.screen, "#sr-next")
        await pilot.pause(0.2)
        check(not isinstance(app.screen, LayarUtama), "LANJUT membuka level berikutnya")
        app.pop_screen(); await pilot.pause(0.2)

async def play_exam(pilot, app, lesson_id):
    app.mulai_pelajaran(lesson_id)
    await pilot.pause(0.2)
    check(isinstance(app.screen, LayarPengantarUjian), f"{lesson_id}: layar pengantar ujian")
    await press(pilot, app.screen, "#ei-go")
    await pilot.pause(0.2)
    n = 0
    while isinstance(app.screen, LayarUjian) and n < 60:
        await solve_step(pilot, app.screen); n += 1
    check(isinstance(app.screen, LayarStudiKasus), f"{lesson_id}: kuis selesai -> studi kasus")
    if isinstance(app.screen, LayarStudiKasus):
        app.screen.query_one("#area").muat(app.screen.spek.data, app.screen.spek.kode_solusi)
        await press(pilot, app.screen, "#btn-send")
        await pilot.pause(0.2)
    check(isinstance(app.screen, LayarHasilUjian), f"{lesson_id}: studi kasus lulus -> hasil ujian")
    if isinstance(app.screen, LayarHasilUjian):
        await press(pilot, app.screen, "#er-next")
        await pilot.pause(0.2)
        check(not isinstance(app.screen, LayarUtama), "LANJUT membuka level berikutnya")
        app.pop_screen(); await pilot.pause(0.2)

async def run_all():
    tmp = Path(tempfile.mkdtemp()) / "state.json"
    tmp.write_text(json.dumps({"completed": [], "name": "Ani", "onboarded": True, "theme": "dark", "accent": "blue"}), encoding="utf-8")
    app = PyLearn(lokasi_simpan=tmp)
    async with app.run_test(size=(120, 50)) as pilot:
        await pilot.pause(0.3)
        print("[1] layar utama")
        check(isinstance(app.screen, LayarUtama), "LayarUtama tampil untuk pengguna yang sudah onboarding")
        check(len(list(app.screen.query(".tile"))) > 0, "jalur level (tile) tampil")
        check(app.screen.query_one(TampilanBelajar) is not None, "TampilanBelajar ada")

        print("[2] tile -> kartu popup -> mulai")
        tile = [t for t in app.screen.query(".tile") if getattr(t, "kartu", None)][0]
        tile.press(); await pilot.pause(0.2)
        check(app.screen.ditahan is tile, "tile yang ditekan ditahan (ditahan)")
        await press(pilot, app.screen, "#card-go"); await pilot.pause(0.3)
        check(isinstance(app.screen, LayarPelajaran), "kartu -> layar pelajaran")
        await play_fail_classic(pilot, app, FAIL_ID)
        await pilot.pause(0.2)
        # kembali ke layar utama
        while not isinstance(app.screen, LayarUtama) and len(app.screen_stack) > 1:
            app.pop_screen(); await pilot.pause(0.05)

        print("[3] pelajaran klasik lengkap (u1l1)")
        await play_classic(pilot, app, "0101_pengantar-pemrograman")
        while not isinstance(app.screen, LayarUtama) and len(app.screen_stack) > 1:
            app.pop_screen(); await pilot.pause(0.05)

        print("[4] materi + pembaca + editor sandbox")
        app.screen.query_one(TampilanMateri).buka_tutup("0101_pengantar-pemrograman"); await pilot.pause(0.2)
        check(app.screen.query_one(TampilanMateri).indeks_terbuka == "0101_pengantar-pemrograman", "topik materi terbuka (accordion)")
        app.push_screen(PembacaMateri("0101_pengantar-pemrograman")); await pilot.pause(0.3)
        check(isinstance(app.screen, PembacaMateri), "pembaca materi terbuka")
        for btn in list(app.screen.query(".run-ex")):
            btn.press(); await pilot.pause(0.05)
        await press(pilot, app.screen, "#sb-run")
        await press(pilot, app.screen, "#rd-next"); await pilot.pause(0.2)
        check(isinstance(app.screen, PembacaMateri) and app.screen.indeks == "0102_mengenal-python", "tombol Berikutnya di pembaca")
        app.pop_screen(); await pilot.pause(0.05)
        while not isinstance(app.screen, LayarUtama) and len(app.screen_stack) > 1:
            app.pop_screen(); await pilot.pause(0.05)

        print("[5] pengaturan")
        await press(pilot, app.screen, "#th-light"); await pilot.pause(0.1)
        check(app.pengaturan.dark is False, "ganti tema ke terang")
        app.screen.query_one("#name-in", Input).value = "Budi"
        await press(pilot, app.screen, "#name-save")
        check(app.pengaturan.name == "Budi", "simpan name")
        sw = app.screen.query(".swatch").first(); sw.press(); await pilot.pause(0.1)

        print("[6] studio (u1l10 bukan studio; cari yang kind=studio)")
        studio_ids = [l.id for u in muat_kurikulum() for l in u.daftar_pelajaran if muat_pelajaran(l.id).jenis == "studio"]
        check(len(studio_ids) > 0, f"ada pelajaran studio: {studio_ids[:3]}...")
        if studio_ids:
            await play_studio(pilot, app, studio_ids[0])
            while not isinstance(app.screen, LayarUtama) and len(app.screen_stack) > 1:
                app.pop_screen(); await pilot.pause(0.05)

        print("[7] ujian unit 1")
        await play_exam(pilot, app, "0110_ujian-bagian-1")
        while not isinstance(app.screen, LayarUtama) and len(app.screen_stack) > 1:
            app.pop_screen(); await pilot.pause(0.05)

        print("[8] reset progres -> onboarding")
        await press(pilot, app.screen, "#reset"); await pilot.pause(0.2)
        await press(pilot, app.screen, "#kf-yes"); await pilot.pause(0.2)
        check(isinstance(app.screen, LayarAwal), "reset kembali ke onboarding")
        check(app.pengguna.accent == store.DataPengguna().accent, "reset mengembalikan aksen ke bawaan")

    # onboarding baru
    tmp2 = Path(tempfile.mkdtemp()) / "state.json"
    app2 = PyLearn(lokasi_simpan=tmp2)
    async with app2.run_test(size=(120, 50)) as pilot:
        await pilot.pause(0.3)
        print("[9] onboarding baru")
        check(isinstance(app2.screen, LayarAwal), "pengguna baru -> LayarAwal")
        app2.screen.query_one("#nick", Input).value = "Sari"
        await pilot.pause(0.1)
        await press(pilot, app2.screen, "#ob-go"); await pilot.pause(0.2)
        check(isinstance(app2.screen, LayarTingkat), "langkah 2: pilih tingkat")
        choice = app2.screen.query(".tier").first(); choice.press(); await pilot.pause(0.1)
        await press(pilot, app2.screen, "#tier-go"); await pilot.pause(0.3)
        check(isinstance(app2.screen, LayarUtama), "tingkat Pemula -> LayarUtama")

if __name__ == "__main__":
    try:
        asyncio.run(run_all())
    except Exception:
        traceback.print_exc()
        FAILS.append("exception")
    print("\nHASIL:", "SEMUA LULUS" if not FAILS else f"{len(FAILS)} masalah")
    for f in FAILS: print(" -", f)
    sys.exit(1 if FAILS else 0)
