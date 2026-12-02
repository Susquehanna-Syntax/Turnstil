"""Server-side theme resolution.

The mode is rendered into the document (``data-theme`` on ``<html>``) so a page
paints in the saved theme on first frame. Reading it from localStorage after
load would paint dark first and flash before the switch.
"""
LIGHT = 'light'
DARK = 'dark'
# Written by the client whenever the mode is chosen or applied, so the cookie
# and localStorage carry the same value even in a brand-new session.
THEME_COOKIE = 'theme'

_LIGHT_BG = '#f4f3f1'
_DARK_BG = '#1c1c21'


def theme_mode(request):
    """The theme the browser will paint this response in: light or dark."""
    return LIGHT if request.COOKIES.get(THEME_COOKIE) == LIGHT else DARK


def context(request):
    return {'theme_mode': theme_mode(request), 'theme_color': theme_color(request)}


def theme_color(request):
    """The ``theme-color`` meta value matching ``theme_mode``."""
    return _LIGHT_BG if theme_mode(request) == LIGHT else _DARK_BG
