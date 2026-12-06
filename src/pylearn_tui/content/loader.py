"""Membaca dan memvalidasi file konten JSON.

Struktur: config.json, pelajaran/<unit>/<id>.json, materi/<unit>/<id>.json.
Nama file = id pelajaran, jadi file dicari lewat nama (rglob, di-cache).
"""
from functools import cache
from pathlib import Path

from pydantic import TypeAdapter

from pylearn_tui.core.models import Pelajaran, MateriTopik, Unit

AKAR = Path(__file__).parent  # folder content/


def _muat(adapter: TypeAdapter, path: Path):
    """Membaca file JSON lalu memeriksa bentuknya dengan pydantic."""
    return adapter.validate_json(path.read_text(encoding="utf-8"))


@cache
def daftar_berkas(folder: str) -> dict[str, Path]:
    """Memetakan id (nama file tanpa .json) ke path, untuk semua file di folder (rekursif)."""
    return {p.stem: p for p in sorted((AKAR / folder).rglob("*.json"))}


def _berkas(folder: str, id_pelajaran: str) -> Path:
    try:
        return daftar_berkas(folder)[id_pelajaran]
    except KeyError:
        raise FileNotFoundError(f"{folder}/{id_pelajaran}.json tidak ada") from None


@cache
def _kurikulum() -> tuple[Unit, ...]:
    return tuple(_muat(TypeAdapter(list[Unit]), AKAR / "config.json"))


def muat_kurikulum() -> list[Unit]:
    """Memuat daftar unit beserta pelajarannya (model beku, jadi hasil parse boleh dipakai ulang)."""
    return list(_kurikulum())


@cache
def muat_pelajaran(id_pelajaran: str) -> Pelajaran:
    """Memuat isi satu pelajaran (klasik, studio, atau ujian)."""
    return _muat(TypeAdapter(Pelajaran), _berkas("pelajaran", id_pelajaran))


@cache
def muat_materi(id_pelajaran: str) -> MateriTopik:
    """Memuat bahan bacaan (materi) satu pelajaran."""
    return _muat(TypeAdapter(MateriTopik), _berkas("materi", id_pelajaran))


def judul_pelajaran(id_pelajaran: str) -> str | None:
    """Mencari judul pelajaran berdasarkan id-nya."""
    for unit in muat_kurikulum():
        for pelajaran in unit.daftar_pelajaran:
            if pelajaran.id == id_pelajaran:
                return pelajaran.judul
