# -*- coding: utf-8 -*-
"""Small helpers shared by the tkinter tools (tools/*.bat)."""

from __future__ import annotations

import tkinter as tk


def work_area(root: tk.Tk) -> tuple[int, int, int, int]:
    """(left, top, width, height) of the screen area not covered by the taskbar (on this PC the taskbar is on the
    left, 62 px: a window placed at +0+0 is partly hidden behind it)."""
    try:
        import ctypes
        from ctypes import wintypes
        r = wintypes.RECT()
        ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0)      # SPI_GETWORKAREA
        return r.left, r.top, r.right - r.left, r.bottom - r.top
    except Exception:
        return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()


def place_top_left(root: tk.Tk, dx: int = 0, dy: int = 0) -> None:
    x, y, _, _ = work_area(root)
    root.geometry(f"+{x + dx}+{y + dy}")
