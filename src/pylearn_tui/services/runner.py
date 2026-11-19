"""Menjalankan kode pelajar dan memeriksa hasilnya.

Kode dijalankan di proses terpisah (subprocess) dengan batas waktu.
Catatan: ini BUKAN sandbox keamanan penuh.
"""
import ast
import json
import subprocess
import sys
from dataclasses import dataclass, field
from typing import Any

from pylearn_tui.core import models as m

# Program kecil yang dijalankan di proses terpisah.
# Permintaan (JSON) masuk lewat stdin, hasilnya keluar lewat stdout dalam bentuk JSON.
ANAK = r'''"""Dijalankan sebagai proses terpisah: permintaan JSON lewat stdin, hasil JSON lewat stdout."""
import ast
import builtins
import contextlib
import io
import json
import sys
import traceback

# Hanya fungsi bawaan ini yang boleh dipakai pelajar
ALLOWED = "print len range int float str bool abs round sum min max enumerate list any all type input isinstance dict set tuple sorted zip reversed frozenset Exception TypeError ValueError KeyError IndexError ZeroDivisionError NameError map filter repr pow divmod chr ord iter next format id hasattr getattr hash bin hex oct object bytes callable slice AttributeError RuntimeError AssertionError StopIteration OverflowError".split()


def main() -> None:
    request = json.load(sys.stdin)
    code, variables, expression = request["code"], request["variables"], request["expression"]

    # Siapkan lingkungan dengan fungsi bawaan yang dibatasi
    allowed_builtins = {}
    for name in ALLOWED:
        allowed_builtins[name] = getattr(builtins, name)
    # input() palsu: mengambil dari daftar masukan; prompt tidak dicetak; habis -> EOFError
    antrean = list(request.get("masukan") or [])
    interaktif = request.get("interaktif", False)
    tertunda = []

    class ButuhMasukan(BaseException):
        """Bukan turunan Exception, supaya try/except milik pelajar tidak menangkapnya."""

    def input_palsu(prompt=""):
        if not antrean:
            if interaktif:
                tertunda.append(str(prompt))
                print(prompt, end="")
                raise ButuhMasukan
            raise EOFError("Tidak ada masukan lagi")
        nilai = antrean.pop(0)
        if interaktif:
            print(f"{prompt}{nilai}")  # seperti di terminal: ketikan ikut terlihat
        return nilai

    allowed_builtins["input"] = input_palsu
    env = {"__builtins__": allowed_builtins}

    out = io.StringIO()
    call_out = io.StringIO()
    value = None
    error = None

    try:
        tree = ast.parse(code, "<pelajar>")

        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(request["data"], "<data>", "exec"), env)
        env.update(variables)

        with contextlib.redirect_stdout(out):
            exec(compile(tree, "<pelajar>", "exec"), env)

        if expression is not None:
            with contextlib.redirect_stdout(call_out):
                value = eval(compile(expression, "<testcase>", "eval"), env)
    except ButuhMasukan:
        pass
    except SyntaxError as e:
        error = (type(e).__name__, e.msg, e.lineno)
    except BaseException as e:
        # Cari nomor baris di kode pelajar tempat error terjadi
        line = None
        for frame in traceback.extract_tb(e.__traceback__):
            if frame.filename == "<pelajar>":
                line = frame.lineno
        error = (type(e).__name__, str(e), line)

    try:
        json.dumps(value)
    except (TypeError, ValueError, RecursionError):
        value = f"<{type(value).__name__}>"

    # Kumpulkan variabel yang bisa diubah menjadi JSON
    values = {}
    for name, item in env.items():
        if name == "__builtins__":
            continue
        try:
            json.dumps(item)
            values[name] = item
        except (TypeError, ValueError, RecursionError):
            pass

    result = {"output": out.getvalue()[:20000], "error": error, "globals": values,
              "call_output": call_out.getvalue()[:20000], "value": value,
              "butuh_masukan": bool(tertunda)}
    json.dump(result, sys.stdout)


main()
'''


@dataclass
class HasilJalan:
    """Hasil menjalankan satu potong kode."""
    ok: bool
    keluaran: str = ""
    error: str | None = None
    baris_error: int | None = None
    penjelasan: str | None = None
    variabel: dict[str, Any] = field(default_factory=dict)
    keluaran_panggil: str = ""
    nilai: Any = None
    habis_waktu: bool = False
    butuh_masukan: bool = False


@dataclass
class HasilTes:
    """Hasil satu pengecekan."""
    lolos: bool
    nama: str
    rincian: str = ""
    tersembunyi: bool = False


def jelaskan(jenis: str, pesan: str) -> str:
    """Penjelasan ramah (bahasa Indonesia) untuk jenis error tertentu."""
    if jenis in ("IndentationError", "TabError"):
        return ("Python mengelompokkan blok seperti if, for, dan def menggunakan spasi yang "
                "konsisten (biasanya 4 spasi), bukan kurung kurawal.")

    if jenis == "SyntaxError" and "':'" in pesan:
        return ("Di Python, pernyataan pembuka blok (if, elif, else, for, while, def) "
                "wajib diakhiri titik dua (:).")

    if jenis == "TypeError":
        return ("Kamu mencampur tipe data yang tidak cocok—misalnya menjumlahkan int dan str. "
                "Ubah dulu dengan int() atau str().")

    if jenis == "NameError":
        return ("Python tidak menemukan nama variabel atau fungsi itu. "
                "Cek ejaan atau pastikan sudah diisi sebelum dipakai.")

    if jenis == "IndexError":
        return ("Ingat, index list di Python mulai dari 0, jadi list berisi 3 item "
                "hanya punya index 0, 1, dan 2.")

    if jenis == "ZeroDivisionError":
        return "Pembagian atau modulo dengan 0 tidak terdefinisi—periksa pembaginya dulu dengan if."

    if jenis == "ValueError":
        return "Nilainya tidak cocok untuk fungsi itu, misalnya int('abc'). Periksa isi data yang diubah."
    if jenis == "KeyError":
        return "Kunci itu tidak ada di dictionary. Cek ejaan kunci, atau pakai .get()."
    if jenis == "AttributeError":
        return "Tipe data itu tidak punya method tersebut. Cek ejaan nama method dan tipe datanya."
    if jenis == "EOFError":
        return "Program meminta input() lebih banyak daripada masukan yang tersedia."
    return ("Periksa baris yang ditandai untuk salah ketik, titik dua yang hilang, "
            "atau tanda kutip/kurung yang tidak berpasangan.")


def jalankan(kode: str, timeout: float = 2.0, variabel: dict[str, Any] | None = None,
             ekspresi: str | None = None, data: str = "",
             masukan: list[str] | None = None, interaktif: bool = False) -> HasilJalan:
    """Menjalankan kode pelajar di proses terpisah dan mengembalikan hasilnya."""
    try:
        proses = subprocess.run(
            [sys.executable, "-I", "-X", "utf8", "-c", ANAK],
            input=json.dumps({"code": kode, "data": data, "variables": variabel or {}, "expression": ekspresi,
                              "masukan": masukan or [], "interaktif": interaktif}),
            capture_output=True,
            encoding="utf-8",
            timeout=timeout,
        )
        data = json.loads(proses.stdout)
    except subprocess.TimeoutExpired:
        return HasilJalan(False, error="Waktu habis: mungkin ada loop tanpa akhir.", habis_waktu=True)
    except json.JSONDecodeError:
        return HasilJalan(False, error="Kode tidak bisa dijalankan.")

    hasil = HasilJalan(data["error"] is None, data["output"].strip(), variabel=data["globals"],
                       keluaran_panggil=data["call_output"].strip(), nilai=data["value"],
                       butuh_masukan=data["butuh_masukan"])

    if data["error"]:
        jenis, pesan, baris = data["error"]
        hasil.error = f"{jenis}: {pesan}"
        hasil.baris_error = baris
        hasil.penjelasan = jelaskan(jenis, pesan)

    return hasil


def nilai_sama(dapat: Any, harapan: Any, tanpa_urutan: bool = False) -> bool:
    """Sama nilai DAN tipenya (True bukan 1, 38 bukan 38.0)."""
    if type(dapat) is not type(harapan):
        return False
    if isinstance(harapan, list):
        if tanpa_urutan:
            dapat, harapan = sorted(dapat, key=repr), sorted(harapan, key=repr)
        return len(dapat) == len(harapan) and all(map(nilai_sama, dapat, harapan))
    if isinstance(harapan, dict):
        return dapat.keys() == harapan.keys() and all(nilai_sama(dapat[k], harapan[k]) for k in harapan)
    return dapat == harapan


def nama_tes(tes: m.Testcase) -> str:
    """Nama testcase; kalau tidak ditulis di JSON, dibuat dari isinya."""
    if tes.nama:
        return tes.nama
    bagian = [f"{nama} = {nilai!r}" for nama, nilai in tes.variabel.items()]
    if tes.ekspresi:
        bagian.append(tes.ekspresi)
    return ", ".join(bagian) or "Output program"


def harapan_tes(tes: m.Testcase) -> str:
    """Teks hasil yang diharapkan oleh satu testcase."""
    bagian = []
    if "harapan" in tes.model_fields_set:
        bagian.append(repr(tes.harapan))
    if tes.keluaran is not None:
        bagian.append("cetak " + repr(tes.keluaran.strip()))
    return " dan ".join(bagian)


def uji(tes: m.Testcase, kode: str, data: str = "", masukan: list[str] | None = None) -> tuple[bool, str, bool]:
    """Menjalankan satu testcase. Hasil: (lolos, rincian kalau gagal, habis_waktu)."""
    hasil = jalankan(kode, variabel=tes.variabel, ekspresi=tes.ekspresi, data=data, masukan=tes.masukan or masukan)
    if not hasil.ok:
        return False, hasil.error or "", hasil.habis_waktu

    dapat = []
    lolos = True
    if "harapan" in tes.model_fields_set:
        lolos = nilai_sama(hasil.nilai, tes.harapan, tes.tanpa_urutan)
        dapat.append(repr(hasil.nilai))
    if tes.keluaran is not None:
        cetakan = hasil.keluaran_panggil if tes.ekspresi else hasil.keluaran
        lolos = lolos and cetakan == tes.keluaran.strip()
        dapat.append("cetak " + repr(cetakan))

    if lolos:
        return True, "", False
    return False, f"harusnya {harapan_tes(tes)}, hasilmu {' dan '.join(dapat)}", False


def ciri_kode(kode: str) -> set[str]:
    """Daftar struktur yang benar-benar dipakai di kode."""
    try:
        pohon = ast.parse(kode)
    except SyntaxError:
        return set()
    nama_simpul = {ast.For: "for", ast.While: "while", ast.If: "if", ast.IfExp: "if",
                   ast.Break: "break", ast.Continue: "continue", ast.And: "and", ast.Or: "or",
                   ast.Not: "not", ast.Eq: "==", ast.JoinedStr: "fstring", ast.Slice: "slice"}
    ciri = set()
    for simpul in ast.walk(pohon):
        if type(simpul) in nama_simpul:
            ciri.add(nama_simpul[type(simpul)])
        if isinstance(simpul, ast.AugAssign) and isinstance(simpul.op, ast.Add):
            ciri.add("+=")
        if isinstance(simpul, ast.Call):
            if isinstance(simpul.func, ast.Name):
                ciri.add("call:" + simpul.func.id)
            elif isinstance(simpul.func, ast.Attribute):
                ciri.add("call:." + simpul.func.attr)
        if (isinstance(simpul, ast.Subscript) and isinstance(simpul.slice, ast.UnaryOp)
                and isinstance(simpul.slice.op, ast.USub)):
            ciri.add("index_negatif")
    return ciri


def isi_ulang(kode: str, data: str) -> list[str]:
    """Variabel dari blok data yang ditimpa lagi oleh kode pelajar."""
    def nama_diisi(teks):
        try:
            return {t.id for s in ast.parse(teks).body if isinstance(s, ast.Assign)
                    for t in s.targets if isinstance(t, ast.Name)}
        except SyntaxError:
            return set()
    return sorted(nama_diisi(kode) & nama_diisi(data))


def periksa(daftar_cek: list[m.Cek], kode: str, data: str = "", masukan: list[str] | None = None) -> list[HasilTes]:
    """Menjalankan semua pengecekan. Setelah satu kehabisan waktu, testcase lain dilewati."""
    ciri = ciri_kode(kode)
    ditimpa = isi_ulang(kode, data)
    macet = False
    nomor_rahasia = 0

    def satu(cek) -> HasilTes:
        nonlocal macet, nomor_rahasia
        if isinstance(cek, m.Sintaks):
            ada = any(c in ciri for c in cek.salah_satu)
            kata = "Tidak boleh memakai " if cek.dilarang else "Harus memakai "
            nama = cek.pesan or kata + " atau ".join(c.removeprefix("call:") for c in cek.salah_satu)
            return HasilTes(ada != cek.dilarang, nama)

        if isinstance(cek, m.Gabungan):
            anak = [satu(c) for c in cek.daftar]
            gabung = all if cek.jenis == "semua" else any
            lolos = gabung(h.lolos for h in anak)
            judul = cek.pesan or ("Semua syarat" if cek.jenis == "semua" else "Salah satu syarat")
            rincian = "" if lolos else "; ".join(
                f"{h.nama}: {h.rincian}" if h.rincian else h.nama for h in anak if not h.lolos)
            return HasilTes(lolos, judul, rincian)

        if macet:
            lolos, rincian = False, "tidak dijalankan (waktu habis)"
        else:
            lolos, rincian, macet = uji(cek, kode, data, masukan)

        if cek.tersembunyi:
            nomor_rahasia += 1
            nama, rincian = f"Tes tersembunyi {nomor_rahasia}", ""
        else:
            nama = nama_tes(cek)
            if not lolos and cek.pesan:
                rincian = f"{cek.pesan} ({rincian})"
        if not lolos and cek.variabel and ditimpa:
            rincian = f"Jangan isi ulang variabel data: {', '.join(ditimpa)}"
        return HasilTes(lolos, nama, rincian, cek.tersembunyi)

    return [satu(cek) for cek in daftar_cek]


def laporan(daftar_hasil: list[HasilTes]) -> str:
    """Ringkasan hasil pengecekan sebagai teks."""
    jumlah = sum(h.lolos for h in daftar_hasil)
    baris = [f"{jumlah}/{len(daftar_hasil)} testcase lolos"]
    for h in daftar_hasil:
        baris.append(f"{'✓' if h.lolos else '✗'} {h.nama}")
        if h.rincian:
            baris.append(f"    {h.rincian}")
    return "\n".join(baris)


def _galat(hasil: HasilJalan, offset_baris: int = 0) -> dict | None:
    """Error dalam bentuk dict {line, kind, msg, why}, atau None.

    `offset_baris` = jumlah baris terkunci di atas kode pelajar, supaya nomor baris sesuai editor.
    """
    if not hasil.error:
        return None
    jenis, _, pesan = hasil.error.partition(": ")
    if hasil.habis_waktu:
        return {"line": 0, "kind": "Waktu habis", "msg": "mungkin ada loop tanpa akhir.", "why": ""}
    return {"line": (hasil.baris_error or 1) + offset_baris, "kind": jenis, "msg": pesan, "why": hasil.penjelasan or ""}


def teks_galat(galat: dict) -> str:
    """Satu baris pesan error: 'Baris N: Jenis: pesan'."""
    if not galat["line"]:
        return f"{galat['kind']}: {galat['msg']}"
    return f"Baris {galat['line']}: {galat['kind']}: {galat['msg']}"


def jalankan_detail(kode: str, data: str = "", masukan: list[str] | None = None, offset_baris: int = 0):
    """Menjalankan kode untuk ditampilkan di terminal.

    Mengembalikan tuple (output, error, globals).
    """
    hasil = jalankan(kode, data=data, masukan=masukan)
    return hasil.keluaran, _galat(hasil, offset_baris), hasil.variabel


def jalankan_interaktif(kode: str, data: str = "", masukan: list[str] | None = None, offset_baris: int = 0):
    """Seperti di terminal: berhenti saat input() butuh ketikan baru.

    Mengembalikan (output, error, butuh_masukan).
    """
    hasil = jalankan(kode, data=data, masukan=masukan, interaktif=True)
    return hasil.keluaran, _galat(hasil, offset_baris), hasil.butuh_masukan


def gabung_teks(keluaran: str, error: dict | None) -> str:
    """Output dan pesan error (kalau ada) sebagai satu teks."""
    bagian = []
    if keluaran:
        bagian.append(keluaran)
    if error:
        bagian.append(teks_galat(error))
    return "\n".join(bagian)
