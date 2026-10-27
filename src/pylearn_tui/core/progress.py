"""Menentukan status tiap pelajaran: selesai, saat ini, atau terkunci."""
from pylearn_tui.core.models import Unit


def hitung_status(daftar_unit: list[Unit], completed: list[str]) -> dict[str, str]:
    """Mengembalikan dict {id_pelajaran: status}.

    Aturannya:
    - pelajaran yang ada di daftar `completed` berstatus "done"
    - pelajaran pertama yang belum selesai berstatus "current"
    - semua pelajaran setelahnya berstatus "locked"
    """
    hasil = {}
    sudah_ketemu = False  # sudah ketemu pelajaran "current" atau belum

    for unit in daftar_unit:
        for pelajaran in unit.daftar_pelajaran:
            if pelajaran.id in completed:
                hasil[pelajaran.id] = "done"
            elif sudah_ketemu:
                hasil[pelajaran.id] = "locked"
            else:
                hasil[pelajaran.id] = "current"
                sudah_ketemu = True

    return hasil


def id_berikutnya(daftar_unit: list[Unit], id_pelajaran: str) -> str | None:
    """Id pelajaran sesudah `id_pelajaran` menurut urutan kurikulum; None kalau sudah yang terakhir."""
    urutan = [p.id for unit in daftar_unit for p in unit.daftar_pelajaran]
    posisi = urutan.index(id_pelajaran) + 1
    return urutan[posisi] if posisi < len(urutan) else None
