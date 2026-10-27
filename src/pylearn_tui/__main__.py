"""Titik masuk aplikasi: dijalankan lewat perintah `pylearn`."""
from pylearn_tui.app import PyLearn


def main() -> None:
    """Membuat aplikasi lalu menjalankannya."""
    PyLearn().run()


utama = main  # nama lama


if __name__ == "__main__":
    main()
