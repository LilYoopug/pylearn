"""Menyimpan dan membaca data pengguna (progres, nama, tema) ke file JSON."""
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from platformdirs import user_data_dir

# Versi 1 (tanpa field `versi`) memakai nama aksen yang tertukar: "blue" sebenarnya kuning
# dan "green" sebenarnya biru. Nama lama diterjemahkan sekali saat file dimuat.
VERSI = 2
AKSEN_LAMA = {"blue": "yellow", "green": "blue"}


@dataclass
class DataPengguna:
    """Data yang disimpan untuk satu pengguna."""
    completed: list[str] = field(default_factory=list)  # id pelajaran yang selesai
    name: str = ""
    onboarded: bool = False
    theme: str = "dark"
    accent: str = "yellow"
    versi: int = VERSI


def lokasi_bawaan() -> Path:
    """Lokasi file simpanan bawaan (folder data pengguna di sistem operasi)."""
    return Path(user_data_dir("pylearn-tui")) / "state.json"


def muat(path: Path | None = None) -> DataPengguna:
    """Membaca data dari file. Kalau file tidak ada atau rusak, pakai data kosong."""
    if path is None:
        path = lokasi_bawaan()

    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
        awal = asdict(DataPengguna())

        # Ambil nilai dari file hanya kalau tipenya sama dengan nilai bawaan
        nilai = {}
        for kunci, nilai_awal in awal.items():
            value = raw.get(kunci)
            if type(value) is type(nilai_awal):
                nilai[kunci] = value
            else:
                nilai[kunci] = nilai_awal
        if "versi" not in raw:  # file lama: terjemahkan nama aksen
            nilai["accent"] = AKSEN_LAMA.get(nilai["accent"], nilai["accent"])
        nilai["versi"] = VERSI
        return DataPengguna(**nilai)
    except (OSError, ValueError, AttributeError, RecursionError):
        return DataPengguna()


def simpan(state: DataPengguna, path: Path | None = None) -> bool:
    """Menyimpan data ke file.

    Ditulis dulu ke file sementara supaya file asli tidak rusak kalau
    program berhenti di tengah penulisan.
    """
    if path is None:
        path = lokasi_bawaan()

    sementara = path.with_suffix(".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        teks = json.dumps(asdict(state), ensure_ascii=False, indent=2)
        sementara.write_text(teks, encoding="utf-8")
        sementara.replace(path)
    except OSError:
        # disk penuh / folder tidak bisa ditulis: jangan crashkan aplikasi
        try:
            sementara.unlink(missing_ok=True)
        except OSError:
            pass
        return False
    return True
