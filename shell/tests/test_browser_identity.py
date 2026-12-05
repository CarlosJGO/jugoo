import pytest
from shell.browser_identity import site_for_window
from shell.icons import application_for_window
from shell.models import Window


@pytest.mark.parametrize('title,name',[
    ('Video - YouTube — Zen Browser','YouTube'),
    ('(11) Video - YouTube — Zen Browser','YouTube'),
    ('YouTube — Zen Browser','YouTube'),
    ('Song - YouTube Music — Zen Browser','YouTube Music'),
    ('Video - YouTube','YouTube'),
])
def test_site_icon(title,name):
    app=application_for_window(Window('0xtest','zen',title,1))
    assert app.name==name
    assert app.icon.endswith('/sites/youtube.svg')


@pytest.mark.parametrize('app,title',[
    ('kitty','Video - YouTube'),
    ('zen','YouTube tips - GitHub — Zen Browser'),
    ('zen','YouTube search results — Zen Browser'),
    ('zen','Settings — Zen Browser'),
])
def test_unrecognized_site_keeps_browser(app,title):
    assert site_for_window(Window('0xtest',app,title,1)) is None


def test_title_event_refreshes_workspace_and_active_icon():
    from shell.servicios.escritorio.hyprland import HyprlandService
    from shell.eventbus import EventBus
    service=HyprlandService.__new__(HyprlandService)
    service._event_bus=EventBus()
    events=[]
    service._event_bus.subscribe('workspace_changed',lambda state:events.append(state))
    service._refresh_full=lambda: 'updated'
    service._emit_active_window=lambda state:events.append('active')
    for event in ('windowtitle','windowtitlev2'):
        service._handle_socket_event(event)
    assert events==['updated','active','updated','active']
