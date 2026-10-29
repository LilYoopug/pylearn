from pylearn_tui.content.loader import muat_kurikulum
from pylearn_tui.core.progress import hitung_status, id_berikutnya


def test_statuses() -> None:
    """Pelajaran 1 selesai -> pelajaran 2 jadi "current", sisanya terkunci."""
    got = hitung_status(muat_kurikulum(), ["0101_program-pertama"])
    assert got["0101_program-pertama"] == "done"
    assert got["0102_membuat-variabel"] == "current"
    assert got["0103_aturan-penamaan"] == "locked"
