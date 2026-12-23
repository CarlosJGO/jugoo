from __future__ import annotations

import json
from pathlib import Path

from shell.models import (
    DesktopApplication,
    Window,
    filter_applications,
    move_pinned_application,
    new_instance_command,
    next_window_to_focus,
    normalize_desktop_id,
    pin_application,
    promote_pinned_from_overflow,
    send_pinned_to_overflow,
    split_pinned_dock,
    swap_pinned_applications,
    unpin_application,
    window_matches_application,
    windows_for_application,
)
from shell.eventbus import EventBus
from shell.servicios.aplicaciones.applications import (
    APP_IGNORE_TOGGLE_REQUESTED,
    APP_PIN_PROMOTE_FROM_OVERFLOW_REQUESTED,
    APP_PIN_REORDER_REQUESTED,
    APP_PIN_SWAP_REQUESTED,
    APP_SHOW_HIDDEN_TOGGLE_REQUESTED,
    APP_SHOW_IGNORED_TOGGLE_REQUESTED,
    APPLICATIONS_CHANGED,
    ApplicationsService,
)
from shell.servicios.aplicaciones.desktop import (
    read_desktop_application,
    scan_desktop_applications,
    strip_exec_field_codes,
)
from shell.servicios.aplicaciones.inspection import inspect_application
from shell.icons import application_directories
from shell.servicios.aplicaciones.store import (
    load_application_prefs,
    load_pinned_ids,
    save_application_prefs,
    save_pinned_ids,
)


def _app(app_id: str, name: str, *, wm_class: str = "") -> DesktopApplication:
    return DesktopApplication(id=app_id, name=name, icon="app", wm_class=wm_class)


def test_normalize_desktop_id_strips_suffix() -> None:
    assert normalize_desktop_id("firefox.desktop") == "firefox"
    assert normalize_desktop_id("  org.kde.dolphin  ") == "org.kde.dolphin"


def test_launcher_menu_includes_ignore_toggle() -> None:
    from shell.widgets.aplicaciones.launcher_helpers import build_launcher_menu_entries

    app = DesktopApplication(id="firefox", name="Firefox", icon="firefox")
    ignored_calls: list[str] = []

    def entries(*, ignored: bool):
        return build_launcher_menu_entries(
            app,
            favorite=False,
            pinned=False,
            ignored=ignored,
            on_open=lambda _app_id: None,
            on_new_instance=lambda _app_id: None,
            on_favorite_toggle=lambda _app_id: None,
            on_pin_toggle=lambda _app_id: None,
            on_ignore_toggle=ignored_calls.append,
            on_show_information=lambda _desktop_app: None,
        )

    visible_entries = entries(ignored=False)
    visible_labels = [entry[0] for entry in visible_entries if isinstance(entry, tuple)]
    ignore_action = next(entry[1] for entry in visible_entries if isinstance(entry, tuple) and entry[0] == "Ignorar aplicación")
    ignore_action()
    ignored_entries = entries(ignored=True)
    ignored_labels = [entry[0] for entry in ignored_entries if isinstance(entry, tuple)]
    unignore_action = next(entry[1] for entry in ignored_entries if isinstance(entry, tuple) and entry[0] == "No ignorar aplicación")
    unignore_action()

    assert "Ignorar aplicación" in visible_labels
    assert "No ignorar aplicación" in ignored_labels
    assert ignored_calls == ["firefox", "firefox"]


def test_launcher_rebuild_keeps_selection_near_previous_position() -> None:
    from shell.widgets.aplicaciones.launcher_helpers import rebuilt_selection_index

    assert rebuilt_selection_index(("a", "b", "c"), ("a", "c"), "b") == 1
    assert rebuilt_selection_index(("a", "b"), ("hidden", "a", "b"), "b") == 2
    assert rebuilt_selection_index(("a", "b"), ("a",), "b") == 0
    assert rebuilt_selection_index(("a",), (), "a") == -1


def test_launcher_disambiguates_duplicate_application_names() -> None:
    from shell.widgets.aplicaciones.launcher_helpers import (
        duplicated_application_ids,
        launcher_application_secondary_text,
    )

    applications = (
        DesktopApplication(id="waydroid.calculator", name="Calculator", icon="app"),
        DesktopApplication(id="org.gnome.Calculator", name=" calculator ", icon="app"),
        DesktopApplication(id="org.gnome.Settings", name="Settings", icon="app"),
    )
    duplicate_ids = duplicated_application_ids(applications)

    assert duplicate_ids == frozenset(
        {"waydroid.calculator", "org.gnome.Calculator"}
    )
    assert launcher_application_secondary_text(
        applications[0],
        disambiguate=applications[0].id in duplicate_ids,
    ) == "ID: waydroid.calculator"
    assert launcher_application_secondary_text(
        applications[2],
        disambiguate=applications[2].id in duplicate_ids,
    ) == ""


def test_applications_service_ignore_recovery_survives_restart(tmp_path: Path) -> None:
    desktop_dir = tmp_path / "applications"
    desktop_dir.mkdir()
    (desktop_dir / "firefox.desktop").write_text(
        "[Desktop Entry]\nType=Application\nName=Firefox\nExec=firefox\nIcon=firefox\n",
        encoding="utf-8",
    )
    (desktop_dir / "hidden.desktop").write_text(
        "[Desktop Entry]\nType=Application\nName=Hidden\nExec=hidden\nIcon=hidden\nHidden=true\n",
        encoding="utf-8",
    )
    prefs_path = tmp_path / "application-prefs.json"

    service = ApplicationsService(
        EventBus(),
        path=prefs_path,
        directories=(desktop_dir,),
        executor=lambda _command: None,
    )
    service.start()
    assert service.snapshot.app_by_id("firefox") is not None
    assert service.snapshot.app_by_id("hidden") is None
    service._event_bus.emit(APP_IGNORE_TOGGLE_REQUESTED, "firefox")
    assert service.snapshot.app_by_id("firefox") is None
    assert load_application_prefs(prefs_path)[2] == ("firefox",)
    service.close()

    restarted = ApplicationsService(
        EventBus(),
        path=prefs_path,
        directories=(desktop_dir,),
        executor=lambda _command: None,
    )
    restarted.start()
    assert restarted.snapshot.app_by_id("firefox") is None
    assert restarted.snapshot.ignored_ids == ("firefox",)
    restarted._event_bus.emit(APP_SHOW_IGNORED_TOGGLE_REQUESTED, True)
    assert restarted.snapshot.include_ignored is True
    assert restarted.snapshot.is_ignored("firefox")
    assert restarted.snapshot.app_by_id("firefox") is not None
    restarted._event_bus.emit(APP_IGNORE_TOGGLE_REQUESTED, "firefox")
    assert not restarted.snapshot.is_ignored("firefox")
    assert restarted.snapshot.app_by_id("firefox") is not None
    restarted._event_bus.emit(APP_SHOW_HIDDEN_TOGGLE_REQUESTED, True)
    assert restarted.snapshot.app_by_id("hidden") is not None
    restarted.close()


def test_pin_appends_and_ignores_duplicates() -> None:
    pinned = pin_application((), "kitty")
    pinned = pin_application(pinned, "firefox.desktop")
    pinned = pin_application(pinned, "kitty")

    assert pinned == ("kitty", "firefox")


def test_unpin_closes_gap_and_preserves_order() -> None:
    pinned = ("zen-browser", "org.kde.dolphin", "kitty", "code")

    assert unpin_application(pinned, "org.kde.dolphin") == ("zen-browser", "kitty", "code")
    assert unpin_application(pinned, "missing") == pinned


def test_split_pinned_dock_keeps_nine_plus_overflow() -> None:
    ids = tuple(f"app-{index}" for index in range(1, 13))

    visible, overflow, has_expand = split_pinned_dock(ids, 9)

    assert visible == ids[:9]
    assert overflow == ids[9:]
    assert has_expand is True
    assert split_pinned_dock(ids[:9], 9) == (ids[:9], (), False)


def test_move_pinned_application_takes_target_slot() -> None:
    pinned = ("firefox", "kitty", "code", "dolphin")

    assert move_pinned_application(pinned, "code", "kitty") == (
        "firefox",
        "code",
        "kitty",
        "dolphin",
    )
    assert move_pinned_application(pinned, "firefox", "code") == (
        "kitty",
        "code",
        "firefox",
        "dolphin",
    )
    assert move_pinned_application(pinned, "dolphin", "firefox") == (
        "dolphin",
        "firefox",
        "kitty",
        "code",
    )
    assert move_pinned_application(pinned, "firefox", "kitty") == (
        "kitty",
        "firefox",
        "code",
        "dolphin",
    )
    assert move_pinned_application(pinned, "kitty", "firefox") == (
        "kitty",
        "firefox",
        "code",
        "dolphin",
    )
    assert move_pinned_application(pinned, "kitty", "kitty") == pinned
    assert move_pinned_application(pinned, "missing", "kitty") == pinned
    assert move_pinned_application(pinned, "firefox.desktop", "code.desktop") == (
        "kitty",
        "code",
        "firefox",
        "dolphin",
    )


def test_move_pinned_application_promotes_overflow_and_sends_to_overflow() -> None:
    ids = tuple(f"app-{index}" for index in range(1, 12))

    promoted = move_pinned_application(ids, "app-11", "app-1")
    assert promoted[0] == "app-11"
    visible, overflow, has_expand = split_pinned_dock(promoted, 9)
    assert visible[0] == "app-11"
    assert "app-9" in overflow
    assert has_expand is True

    demoted = move_pinned_application(ids, "app-2", at_index=9)
    visible, overflow, _has_expand = split_pinned_dock(demoted, 9)
    assert "app-2" in overflow
    assert overflow[0] == "app-2"
    assert "app-10" in visible


def test_send_pinned_to_overflow_swaps_first_extra_into_the_bar() -> None:
    ids = tuple(f"app-{index}" for index in range(1, 12))

    sent = send_pinned_to_overflow(ids, "app-3", 9)
    visible, overflow, has_expand = split_pinned_dock(sent, 9)

    assert "app-3" not in visible
    assert overflow[0] == "app-3"
    assert "app-10" in visible
    assert has_expand is True
    assert send_pinned_to_overflow(ids, "app-11", 9) == ids
    assert send_pinned_to_overflow(ids[:9], "app-3", 9) == ids[:9]


def test_swap_pinned_applications_exchanges_bar_and_extras() -> None:
    ids = ("steam", "discord", "code", "kate", "minecraft")
    swapped = swap_pinned_applications(ids, "steam", "kate")
    assert swapped == ("kate", "discord", "code", "steam", "minecraft")
    assert swap_pinned_applications(ids, "steam", "steam") == ids
    assert swap_pinned_applications(ids, "missing", "kate") == ids


def test_promote_pinned_from_overflow_swaps_last_visible() -> None:
    ids = tuple(f"app-{index}" for index in range(1, 12))
    promoted = promote_pinned_from_overflow(ids, "app-11", 9)
    visible, overflow, has_expand = split_pinned_dock(promoted, 9)
    assert "app-11" in visible
    assert visible[-1] == "app-11"
    assert "app-9" in overflow
    assert has_expand is True
    assert promote_pinned_from_overflow(ids, "app-3", 9) == ids
    assert promote_pinned_from_overflow(ids[:9], "app-3", 9) == ids[:9]


def test_window_matching_uses_id_and_wm_class() -> None:
    dolphin = _app("org.kde.dolphin", "Dolphin", wm_class="dolphin")
    firefox = _app("firefox", "Firefox")
    window = Window("0x1", "org.kde.dolphin", "Home", 1)

    assert window_matches_application(window, dolphin)
    assert not window_matches_application(window, firefox)
    assert windows_for_application(dolphin, (window,)) == (window,)


def test_next_window_to_focus_cycles() -> None:
    first = Window("0x1", "kitty", "one", 1)
    second = Window("0x2", "kitty", "two", 1)

    assert next_window_to_focus((first, second), "").address == "0x1"
    assert next_window_to_focus((first, second), "0x1").address == "0x2"
    assert next_window_to_focus((first, second), "0x2").address == "0x1"
    assert next_window_to_focus((), "0x1") is None


def test_filter_applications_prefers_favorites_and_prefix() -> None:
    firefox = _app("firefox", "Firefox")
    files = _app("org.kde.dolphin", "Dolphin")
    code = _app("code", "Code - OSS")

    results = filter_applications((firefox, files, code), "do", ("org.kde.dolphin",))

    assert [item.id for item in results] == ["org.kde.dolphin"]

    unfiltered = filter_applications((firefox, files, code), "", ("code",))
    assert unfiltered[0].id == "code"
    assert [item.id for item in unfiltered] == ["code", "org.kde.dolphin", "firefox"]

    zapzap = _app("com.rtosta.zapzap", "ZapZap")
    assert [item.id for item in filter_applications((zapzap, firefox), "zap-zap")] == ["com.rtosta.zapzap"]


def test_filter_applications_empty_query_returns_empty_state_friendly_list() -> None:
    assert filter_applications((), "firefox") == ()


def test_strip_exec_field_codes_removes_placeholders() -> None:
    assert strip_exec_field_codes("firefox %u") == "firefox"
    assert strip_exec_field_codes("code %F --new-window") == "code --new-window"
    assert strip_exec_field_codes(
        "/usr/bin/flatpak run --file-forwarding com.rtosta.zapzap @@u %u @@"
    ) == "/usr/bin/flatpak run --file-forwarding com.rtosta.zapzap"


def test_application_directories_include_flatpak_exports(monkeypatch) -> None:
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    dirs = application_directories()
    assert Path("/var/lib/flatpak/exports/share/applications") in dirs
    assert Path.home() / ".local/share/flatpak/exports/share/applications" in dirs
    assert dirs[0] == Path.home() / ".local/share/applications" or str(dirs[0]).endswith(
        "/.local/share/applications"
    )


def test_scan_reads_flatpak_desktop_entry(tmp_path: Path) -> None:
    export = tmp_path / "flatpak" / "exports" / "share" / "applications"
    export.mkdir(parents=True)
    (export / "com.rtosta.zapzap.desktop").write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=ZapZap\n"
        "Exec=/usr/bin/flatpak run --command=zapzap --file-forwarding com.rtosta.zapzap @@u %u @@\n"
        "Icon=com.rtosta.zapzap\n"
        "Keywords=WhatsApp;Chat;ZapZap;\n",
        encoding="utf-8",
    )

    apps = scan_desktop_applications((export,))
    assert len(apps) == 1
    assert apps[0].id == "com.rtosta.zapzap"
    assert apps[0].name == "ZapZap"
    assert apps[0].exec_cmd == (
        "/usr/bin/flatpak run --command=zapzap --file-forwarding com.rtosta.zapzap"
    )
    assert apps[0].desktop_exec.endswith("@@u %u @@")


def test_application_inspection_uses_flatpak_desktop_evidence(tmp_path: Path) -> None:
    desktop = tmp_path / "com.rtosta.zapzap.desktop"
    app = DesktopApplication(
        id="com.rtosta.zapzap",
        name="ZapZap",
        icon="zapzap",
        exec_cmd="flatpak run com.rtosta.zapzap",
        desktop_exec="flatpak run com.rtosta.zapzap @@u %u @@",
        desktop_path=str(desktop),
    )

    def runner(command: tuple[str, ...] | list[str]) -> str | None:
        if tuple(command) == ("flatpak", "info", "--show-location", "com.rtosta.zapzap"):
            return "/var/lib/flatpak/app/com.rtosta.zapzap/current/active/files\n"
        return None

    details = inspect_application(app, runner=runner)

    assert details.origin == "Flatpak"
    assert details.package == "com.rtosta.zapzap"
    assert ("Desktop Entry", str(desktop)) in details.locations
    assert ("Instalación Flatpak", "/var/lib/flatpak/app/com.rtosta.zapzap/current/active/files") in details.locations
    assert details.desktop_exec.endswith("%u @@")
    assert details.launch_command == "flatpak run com.rtosta.zapzap"


def test_application_inspection_uses_pacman_ownership_not_app_name(tmp_path: Path) -> None:
    executable = tmp_path / "my-browser"
    executable.write_text("#!/bin/sh\n", encoding="utf-8")
    executable.chmod(0o755)
    desktop = tmp_path / "browser.desktop"
    app = DesktopApplication(
        id="browser",
        name="A name that is not a package name",
        icon="browser",
        exec_cmd=str(executable),
        desktop_path=str(desktop),
    )

    def runner(command: tuple[str, ...] | list[str]) -> str | None:
        if tuple(command) == ("pacman", "-Qo", str(executable)):
            return f"{executable} is owned by real-package 1.2-1\n"
        if tuple(command) == ("pacman", "-Qm", "real-package"):
            return None
        return None

    details = inspect_application(app, runner=runner)

    assert details.origin == "Pacman"
    assert details.package == "real-package"
    assert ("Ejecutable", str(executable)) in details.locations


def test_application_inspection_distinguishes_appimage_and_desktop_only(tmp_path: Path) -> None:
    appimage = tmp_path / "Example.AppImage"
    appimage.write_text("binary", encoding="utf-8")
    app = DesktopApplication(
        id="example",
        name="Example",
        icon="example",
        exec_cmd=str(appimage),
        desktop_path=str(tmp_path / "example.desktop"),
    )
    details = inspect_application(app, runner=lambda _command: None)
    assert details.origin == "AppImage"
    assert ("AppImage", str(appimage.resolve())) in details.locations

    desktop_only = DesktopApplication(
        id="only-entry",
        name="Only entry",
        icon="app",
        desktop_path=str(tmp_path / "only-entry.desktop"),
    )
    assert inspect_application(desktop_only, runner=lambda _command: None).origin == "Archivo .desktop"


def test_read_desktop_application_skips_hidden(tmp_path: Path) -> None:
    visible = tmp_path / "kitty.desktop"
    visible.write_text(
        "[Desktop Entry]\nType=Application\nName=Kitty\nExec=kitty\nIcon=kitty\n",
        encoding="utf-8",
    )
    hidden = tmp_path / "secret.desktop"
    hidden.write_text(
        "[Desktop Entry]\nType=Application\nName=Secret\nExec=secret\nNoDisplay=true\n",
        encoding="utf-8",
    )

    parsed = read_desktop_application(visible)
    assert parsed is not None
    assert parsed.id == "kitty"
    assert parsed.name == "Kitty"
    assert read_desktop_application(hidden) is None


def test_read_desktop_application_skips_malformed_entries(tmp_path: Path) -> None:
    malformed = tmp_path / "malformed.desktop"
    malformed.write_text(
        "this is not a desktop entry\n[Desktop Entry\nName=Broken\n",
        encoding="utf-8",
    )

    assert read_desktop_application(malformed) is None


def test_scan_desktop_applications_can_include_hidden_entries(tmp_path: Path) -> None:
    visible = tmp_path / "visible.desktop"
    visible.write_text(
        "[Desktop Entry]\nType=Application\nName=Visible\nExec=visible\nIcon=visible\n",
        encoding="utf-8",
    )
    hidden = tmp_path / "hidden.desktop"
    hidden.write_text(
        "[Desktop Entry]\nType=Application\nName=Hidden\nExec=hidden\nIcon=hidden\nHidden=true\n",
        encoding="utf-8",
    )

    apps = scan_desktop_applications((tmp_path,))
    assert [item.id for item in apps] == ["visible"]

    apps_with_hidden = scan_desktop_applications((tmp_path,), include_hidden=True)
    assert [item.id for item in apps_with_hidden] == ["hidden", "visible"]


def test_pinned_store_roundtrip_preserves_order(tmp_path: Path) -> None:
    path = tmp_path / "pinned-apps.json"
    save_pinned_ids(path, ("zen-browser", "org.kde.dolphin", "kitty"))

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["pinned"] == ["zen-browser", "org.kde.dolphin", "kitty"]
    assert payload["favorites"] == []
    assert load_pinned_ids(path) == ("zen-browser", "org.kde.dolphin", "kitty")


def test_application_prefs_keep_pins_and_favorites_independent(tmp_path: Path) -> None:
    path = tmp_path / "pinned-apps.json"
    save_application_prefs(path, ("firefox", "kitty"), ("org.kde.dolphin", "firefox"), ("hidden-tool",))

    pinned, favorites, ignored = load_application_prefs(path)
    assert pinned == ("firefox", "kitty")
    assert favorites == ("org.kde.dolphin", "firefox")
    assert ignored == ("hidden-tool",)

    save_pinned_ids(path, ("kitty",))
    pinned, favorites, ignored = load_application_prefs(path)
    assert pinned == ("kitty",)
    assert favorites == ("org.kde.dolphin", "firefox")
    assert ignored == ("hidden-tool",)


def test_application_prefs_load_v1_without_favorites(tmp_path: Path) -> None:
    path = tmp_path / "pinned-apps.json"
    path.write_text(
        json.dumps({"version": 1, "pinned": ["firefox", "kitty.desktop"]}) + "\n",
        encoding="utf-8",
    )
    pinned, favorites, ignored = load_application_prefs(path)
    assert pinned == ("firefox", "kitty")
    assert favorites == ()
    assert ignored == ()

    path.write_text(json.dumps(["zen-browser", "org.kde.dolphin"]) + "\n", encoding="utf-8")
    pinned, favorites, ignored = load_application_prefs(path)
    assert pinned == ("zen-browser", "org.kde.dolphin")
    assert favorites == ()
    assert ignored == ()


def test_new_instance_command_prefers_desktop_action() -> None:
    firefox = DesktopApplication(
        id="firefox",
        name="Firefox",
        icon="firefox",
        exec_cmd="firefox",
        new_instance_exec="firefox --new-window",
    )
    terminal = DesktopApplication(
        id="kitty",
        name="Kitty",
        icon="kitty",
        exec_cmd="kitty",
        terminal=True,
    )
    generic = DesktopApplication(id="foo", name="Foo", icon="foo", exec_cmd="foo --profile x")

    assert new_instance_command(firefox) == "firefox --new-window"
    assert new_instance_command(terminal) == "kitty"
    assert new_instance_command(generic) == "foo --profile x --new-window"


def test_read_desktop_application_new_window_action(tmp_path: Path) -> None:
    desktop = tmp_path / "firefox.desktop"
    desktop.write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Firefox\n"
        "Exec=firefox %u\n"
        "Icon=firefox\n"
        "Actions=new-window;\n"
        "\n"
        "[Desktop Action new-window]\n"
        "Name=New Window\n"
        "Exec=firefox --new-window\n",
        encoding="utf-8",
    )
    parsed = read_desktop_application(desktop)
    assert parsed is not None
    assert parsed.exec_cmd == "firefox"
    assert parsed.new_instance_exec == "firefox --new-window"


def test_applications_service_pins_emits_and_launches(tmp_path: Path) -> None:
    desktop_dir = tmp_path / "applications"
    desktop_dir.mkdir()
    (desktop_dir / "kitty.desktop").write_text(
        "[Desktop Entry]\nType=Application\nName=Kitty\nExec=kitty\nIcon=kitty\n",
        encoding="utf-8",
    )
    (desktop_dir / "firefox.desktop").write_text(
        "[Desktop Entry]\nType=Application\nName=Firefox\nExec=firefox %u\nIcon=firefox\n",
        encoding="utf-8",
    )
    launched: list[list[str]] = []
    events: list[object] = []
    bus = EventBus()
    bus.subscribe(APPLICATIONS_CHANGED, events.append)
    service = ApplicationsService(
        bus,
        path=tmp_path / "pinned-apps.json",
        directories=(desktop_dir,),
        executor=lambda command: launched.append(list(command)),
    )
    service.start()
    assert {app.id for app in service.snapshot.applications} == {"kitty", "firefox"}

    service.pin("firefox")
    service.pin("kitty")
    service.unpin("firefox")
    assert service.snapshot.pinned_ids == ("kitty",)
    assert load_pinned_ids(tmp_path / "pinned-apps.json") == ("kitty",)
    assert events

    service.pin("firefox")
    service.reorder("firefox", "kitty")
    assert service.snapshot.pinned_ids == ("firefox", "kitty")
    bus.emit(APP_PIN_REORDER_REQUESTED, {"source_id": "kitty", "target_id": "firefox"})
    assert service.snapshot.pinned_ids == ("kitty", "firefox")
    bus.emit(APP_PIN_REORDER_REQUESTED, {"source_id": "firefox", "at_index": 0})
    assert service.snapshot.pinned_ids == ("firefox", "kitty")
    assert service.snapshot.favorite_ids == ()
    assert load_pinned_ids(tmp_path / "pinned-apps.json") == ("firefox", "kitty")
    service.unpin("firefox")
    assert service.snapshot.pinned_ids == ("kitty",)

    service.launch("firefox")
    assert launched
    assert launched[0][-1] == "firefox" or launched[0][-1] == "firefox.desktop" or "firefox" in launched[0]

    launched.clear()
    service.favorite("firefox")
    service.pin("firefox")
    assert service.snapshot.pinned_ids == ("kitty", "firefox")
    assert service.snapshot.favorite_ids == ("firefox",)
    service.unfavorite("firefox")
    assert service.snapshot.pinned_ids == ("kitty", "firefox")
    assert service.snapshot.favorite_ids == ()
    service.unpin("firefox")
    service.favorite("firefox")
    assert service.snapshot.pinned_ids == ("kitty",)
    assert service.snapshot.favorite_ids == ("firefox",)
    pinned, favorites, _ignored = load_application_prefs(tmp_path / "pinned-apps.json")
    assert pinned == ("kitty",)
    assert favorites == ("firefox",)

    launched.clear()
    service.launch_new_instance("firefox")
    assert launched
    assert any("--new-window" in part for part in launched[0])

    service.close()


def test_applications_service_swap_and_promote_events(tmp_path: Path) -> None:
    desktop_dir = tmp_path / "applications"
    desktop_dir.mkdir()
    for app_id in ("steam", "discord", "code", "kate", "minecraft"):
        (desktop_dir / f"{app_id}.desktop").write_text(
            f"[Desktop Entry]\nType=Application\nName={app_id.title()}\nExec=true\nIcon={app_id}\n",
            encoding="utf-8",
        )
    bus = EventBus()
    service = ApplicationsService(
        bus,
        path=tmp_path / "pinned-apps.json",
        directories=(desktop_dir,),
        executor=lambda _command: None,
    )
    service.start()
    for app_id in ("steam", "discord", "code", "kate", "minecraft"):
        service.pin(app_id)
    # Force kate/minecraft into extras with a tiny visible limit via direct model ops.
    from shell.config import PINNED_APPS_VISIBLE_LIMIT

    assert PINNED_APPS_VISIBLE_LIMIT >= 1
    # With 5 pins and limit 9 they are all visible; swap still exchanges slots.
    bus.emit(APP_PIN_SWAP_REQUESTED, {"left_id": "steam", "right_id": "kate"})
    assert service.snapshot.pinned_ids[0] == "kate"
    assert service.snapshot.pinned_ids[3] == "steam"

    # Promote is a no-op when everything already fits on the bar.
    before = service.snapshot.pinned_ids
    bus.emit(APP_PIN_PROMOTE_FROM_OVERFLOW_REQUESTED, "minecraft")
    assert service.snapshot.pinned_ids == before

    # Pad past the visible limit, then promote the last extra into the last bar slot.
    padding = []
    for index in range(PINNED_APPS_VISIBLE_LIMIT):
        app_id = f"pad-{index}"
        padding.append(app_id)
        (desktop_dir / f"{app_id}.desktop").write_text(
            f"[Desktop Entry]\nType=Application\nName={app_id}\nExec=true\nIcon={app_id}\n",
            encoding="utf-8",
        )
    service.refresh_catalog(force=True)
    for app_id in padding:
        service.pin(app_id)
    assert len(service.snapshot.pinned_ids) > PINNED_APPS_VISIBLE_LIMIT
    extra = service.snapshot.pinned_ids[-1]
    last_visible = service.snapshot.pinned_ids[PINNED_APPS_VISIBLE_LIMIT - 1]
    bus.emit(APP_PIN_PROMOTE_FROM_OVERFLOW_REQUESTED, extra)
    assert service.snapshot.pinned_ids[PINNED_APPS_VISIBLE_LIMIT - 1] == extra
    assert last_visible in service.snapshot.pinned_ids[PINNED_APPS_VISIBLE_LIMIT:]
    service.close()


def _run() -> None:
    import inspect
    import tempfile

    namespace = {name: value for name, value in globals().items() if name.startswith("test_")}
    for name, test in sorted(namespace.items()):
        parameters = inspect.signature(test).parameters
        if "tmp_path" in parameters:
            with tempfile.TemporaryDirectory() as folder:
                test(Path(folder))
        else:
            test()
        print(f"ok {name}")


if __name__ == "__main__":
    _run()
