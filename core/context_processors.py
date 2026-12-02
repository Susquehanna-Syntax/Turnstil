"""Exposes the server-resolved theme so pages paint in the saved mode on load."""
from core import theme as theme_lib


def theme(request):
    return theme_lib.context(request)
