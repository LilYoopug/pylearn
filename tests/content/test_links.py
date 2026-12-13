from pylearn_tui.content import loader


def test_setiap_lesson_punya_materi() -> None:
    """Setiap pelajaran di kurikulum harus punya file lesson dan file materi."""
    # Kumpulkan semua id pelajaran dari kurikulum
    ids = set()
    for unit in loader.muat_kurikulum():
        for pelajaran in unit.daftar_pelajaran:
            ids.add(pelajaran.id)

    # Nama file di tiap folder harus sama persis dengan daftar id
    for folder in ("pelajaran", "materi"):
        nama_file = set()
        for path in (loader.AKAR / folder).rglob("*.json"):
            nama_file.add(path.stem)
        assert nama_file == ids
