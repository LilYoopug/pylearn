from pylearn_tui.content.loader import muat_kurikulum
from pylearn_tui.core.progress import hitung_status, id_berikutnya


def test_statuses() -> None:
    """Pelajaran 1 selesai -> pelajaran 2 jadi "current", sisanya terkunci."""
    got = hitung_status(muat_kurikulum(), ["0101_program-pertama"])
    assert got["0101_program-pertama"] == "done"
    assert got["0102_membuat-variabel"] == "current"
    assert got["0103_aturan-penamaan"] == "locked"


def test_id_berikutnya() -> None:
    """Id berikutnya mengikuti urutan kurikulum; pelajaran terakhir tidak punya berikutnya."""
    daftar = muat_kurikulum()
    urutan = [p.id for unit in daftar for p in unit.daftar_pelajaran]
    assert id_berikutnya(daftar, urutan[0]) == urutan[1]
    assert id_berikutnya(daftar, urutan[-1]) is None


def test_semua_selesai_tidak_ada_current() -> None:
    """Kalau semua pelajaran sudah selesai, tidak ada yang berstatus current."""
    daftar = muat_kurikulum()
    urutan = [p.id for unit in daftar for p in unit.daftar_pelajaran]
    got = hitung_status(daftar, urutan)
    assert set(got.values()) == {"done"}
    assert len(got) == len(urutan)


def test_belum_ada_selesai_pelajaran_pertama_current() -> None:
    """Tanpa satu pun yang selesai, pelajaran pertama current dan sisanya terkunci."""
    daftar = muat_kurikulum()
    urutan = [p.id for unit in daftar for p in unit.daftar_pelajaran]
    got = hitung_status(daftar, [])
    assert got[urutan[0]] == "current"
    assert got[urutan[1]] == "locked"
    assert list(got.values()).count("current") == 1


def test_id_tidak_dikenal_diabaikan() -> None:
    """Id yang tidak ada di kurikulum tidak boleh membuat hitung_status error."""
    daftar = muat_kurikulum()
    urutan = [p.id for unit in daftar for p in unit.daftar_pelajaran]
    got = hitung_status(daftar, ["tidak_ada_di_kurikulum"])
    assert got[urutan[0]] == "current"
    assert set(got) == set(urutan)
