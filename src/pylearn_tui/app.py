"""Kelas utama aplikasi PyLearn."""
from textual.app import App
from textual.binding import Binding

from pylearn_tui.ui.screens.main import LayarUtama


class PyLearn(App):
    """Aplikasi utama."""
    BINDINGS = [("q", "quit", "Keluar")]

    def on_mount(self):
        self.push_screen(LayarUtama())
