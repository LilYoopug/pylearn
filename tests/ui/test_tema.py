"""Nama warna di tema harus sama dengan warnanya (dulu GREEN berisi biru dan BLUE berisi kuning)."""
from pylearn_tui.ui import theme
from pylearn_tui.ui.components import WARNA_STATISTIK


def test_nama_warna_sesuai_isinya() -> None:
    assert theme.BLUE == "#1b8fcd"
    assert theme.YELLOW == "#fece37"
    assert not hasattr(theme, "GREEN")  # hijau asli adalah OK


def test_aksen_bawaan_kuning_dan_kunci_sesuai_warna() -> None:
    assert theme.AKSEN_BAWAAN == "yellow"
    assert theme.AKSEN["blue"] == theme.BLUE
    assert theme.AKSEN["yellow"] == theme.YELLOW


def test_warna_kotak_statistik() -> None:
    assert WARNA_STATISTIK["b"] == theme.BLUE
    assert WARNA_STATISTIK["y"] == theme.YELLOW
    assert WARNA_STATISTIK["g"] == theme.OK
