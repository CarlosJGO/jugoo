from pathlib import Path

from shell.icons import add_user_icon_search_paths


class FakeIconTheme:
    def __init__(self) -> None:
        self.paths = ["/usr/share/icons"]

    def get_search_path(self) -> list[str]:
        return list(self.paths)

    def append_search_path(self, path: str) -> None:
        self.paths.append(path)


def test_adds_user_xdg_icon_directory(monkeypatch, tmp_path: Path) -> None:
    data_home = tmp_path / "share"
    icon_root = data_home / "icons"
    (icon_root / "hicolor/512x512/apps").mkdir(parents=True)
    monkeypatch.setenv("XDG_DATA_HOME", str(data_home))
    theme = FakeIconTheme()

    added = add_user_icon_search_paths(theme)

    assert added == (icon_root.resolve(),)
    assert str(icon_root.resolve()) in theme.paths


def test_does_not_duplicate_existing_user_icon_directory(monkeypatch, tmp_path: Path) -> None:
    icon_root = tmp_path / "share/icons"
    icon_root.mkdir(parents=True)
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "share"))
    theme = FakeIconTheme()
    theme.paths.append(str(icon_root))

    assert add_user_icon_search_paths(theme) == ()
    assert theme.paths.count(str(icon_root)) == 1
