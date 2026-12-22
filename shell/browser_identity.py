"""Conservative site icons from browser window titles; no browsing-history access."""
from __future__ import annotations
import re

from .identity import assets_dir
from .models import Window

_BROWSERS = frozenset({'zen', 'zen-browser', 'zen-twilight', 'app.zen_browser.zen',
                       'firefox', 'org.mozilla.firefox', 'chromium', 'google-chrome'})
_BROWSER_SUFFIX = re.compile(r'\s+[—–-]\s+(?:Zen Browser|Mozilla Firefox|Firefox|Chromium|Google Chrome)$', re.I)
# Match the site's own suffix, not a mention of YouTube in an unrelated title.
_YOUTUBE = re.compile(r'(?:^|\s+[-–—|]\s+)(YouTube(?: Music)?)$', re.I)


def is_browser(app_class: str) -> bool:
    return app_class.casefold() in _BROWSERS


def site_for_window(window: Window) -> tuple[str, str] | None:
    if not is_browser(window.app_class):
        return None
    title = _BROWSER_SUFFIX.sub('', window.title).strip()
    match = _YOUTUBE.search(title)
    if match:
        name = 'YouTube Music' if match[1].casefold().endswith('music') else 'YouTube'
        return name, str(assets_dir() / 'sites/youtube.svg')
    return None
