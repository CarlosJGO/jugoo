from __future__ import annotations

from shell.models import SteamCatalogSnapshot, SteamGame
from shell.widgets.juegos.presentation import (
    cover_size,
    filter_games,
    grid_layout,
    grid_move,
    image_size,
    normalize_search_text,
    status_message,
    summary_text,
)


def _game(appid: str, name: str, **extra) -> SteamGame:
    return SteamGame(appid=appid, name=name, library_path="/lib", **extra)


# —— Panel text and geometry ——


def test_status_messages_cover_empty_states() -> None:
    assert status_message(SteamCatalogSnapshot()) == "Buscando juegos…"
    assert status_message(SteamCatalogSnapshot(scanned=True)) == "Steam no está instalado."
    assert (
        status_message(SteamCatalogSnapshot(scanned=True, steam_found=True, unavailable_libraries=("/mnt/x",)))
        == "Ninguna biblioteca de Steam está accesible."
    )
    assert (
        status_message(SteamCatalogSnapshot(scanned=True, steam_found=True, libraries=("/lib",)))
        == "No hay juegos instalados."
    )
    assert status_message(SteamCatalogSnapshot(games=(_game("1", "A"),))) == ""
    with_games = SteamCatalogSnapshot(games=(_game("1", "A"),), scanned=True)
    assert status_message(with_games, "zelda", 0) == "Sin resultados para «zelda»."
    assert status_message(with_games, "  ", 0) == ""
    assert status_message(with_games, "a", 1) == ""


def test_summary_counts_games_and_unmounted_libraries() -> None:
    assert summary_text(SteamCatalogSnapshot()) == ""
    games = (_game("1", "A"), _game("2", "B"))
    assert summary_text(SteamCatalogSnapshot(games=games, scanned=True)) == "2 juegos"
    assert (
        summary_text(SteamCatalogSnapshot(games=games[:1], scanned=True, unavailable_libraries=("/a", "/b")))
        == "1 juego · 2 bibliotecas sin montar"
    )


def test_cover_geometry_keeps_capsule_ratio() -> None:
    assert cover_size(124) == (124, 186)
    assert image_size("vertical", 124) == (124, 186)
    assert image_size("header", 124) == (124, 58)


def test_grid_layout_fits_columns_to_available_width() -> None:
    # Default 460 px panel leaves 424 px of grid; cards add 14 px of padding and border.
    columns, card = grid_layout(424, 112, 12, chrome=14)
    assert (columns, card) == (3, 119)
    assert columns * (card + 14) + (columns - 1) * 12 <= 424
    assert grid_layout(424, 124, 12, chrome=14) == (2, 192)
    assert grid_layout(900, 112, 12, chrome=14)[0] == 6
    assert grid_layout(100, 112, 12, chrome=14) == (1, 86)
    assert grid_layout(0, 112, 12)[1] == 48


def test_grid_move_follows_rows_and_stops_at_edges() -> None:
    # 3 columns, 8 items: rows [0 1 2] [3 4 5] [6 7]
    assert grid_move(0, 8, 3, dx=1) == 1
    assert grid_move(2, 8, 3, dx=1) == 3
    assert grid_move(0, 8, 3, dx=-1) == 0
    assert grid_move(7, 8, 3, dx=1) == 7
    assert grid_move(1, 8, 3, dy=1) == 4
    assert grid_move(4, 8, 3, dy=1) == 7
    assert grid_move(5, 8, 3, dy=1) == 7
    assert grid_move(6, 8, 3, dy=1) == 6
    assert grid_move(4, 8, 3, dy=-1) == 1
    assert grid_move(1, 8, 3, dy=-1) == 1
    assert grid_move(-1, 8, 3, dy=1) == 0
    assert grid_move(0, 0, 3, dy=1) == -1


def test_filter_games_matches_words_and_ranks_prefixes() -> None:
    games = (
        _game("1", "Age of Empires II: Definitive Edition"),
        _game("2", "Batman™: Arkham Origins"),
        _game("3", "Dishonored"),
        _game("4", "Pokémon Arena"),
        _game("5", "Super Meat Boy"),
    )
    assert filter_games(games, "") == games
    assert [g.appid for g in filter_games(games, "batman arkham")] == ["2"]
    assert [g.appid for g in filter_games(games, "empires age")] == ["1"]
    assert [g.appid for g in filter_games(games, "pokemon")] == ["4"]
    assert [g.appid for g in filter_games(games, "  DISHON ")] == ["3"]
    # Name prefix hits first, then the rest in catalog order.
    assert [g.appid for g in filter_games(games, "s")] == ["5", "1", "2", "3"]
    assert [g.appid for g in filter_games(games, "40800")] == []
    assert normalize_search_text("Batman™: Arkham-Origins") == "batman arkham origins"


# —— GTK panel (constructed, never mapped) ——


def _run() -> None:
    import inspect

    namespace = {name: value for name, value in globals().items() if name.startswith("test_")}
    for name, test in sorted(namespace.items()):
        assert not inspect.signature(test).parameters
        test()
        print(f"ok {name}")


if __name__ == "__main__":
    _run()
