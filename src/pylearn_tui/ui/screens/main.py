"""Layar utama sederhana."""
from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Label


class LayarUtama(Screen):
    def compose(self) -> ComposeResult:
        yield Label("PyLearn TUI")
