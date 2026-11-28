"""Heads-up display drawn inside the 3D viewport, so the current instruction
is always in view while you work - no alt-tabbing to a video."""

import time

import bpy
import blf
import gpu
from gpu_extras.batch import batch_for_shader

from . import engine

_handle = None
FONT = 0

ACCENT = (1.0, 0.62, 0.16, 1.0)
TEXT = (0.93, 0.93, 0.93, 1.0)
DIM = (0.70, 0.72, 0.76, 1.0)
KEYS = (0.55, 0.80, 1.0, 1.0)
GOOD = (0.40, 0.90, 0.45, 1.0)
WARN = (1.0, 0.42, 0.35, 1.0)
BG = (0.06, 0.07, 0.09, 0.82)


def _rect(x, y, w, h, color):
    sh = gpu.shader.from_builtin('UNIFORM_COLOR')
    batch = batch_for_shader(sh, 'TRIS', {"pos": [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]},
                             indices=[(0, 1, 2), (0, 2, 3)])
    sh.bind()
    sh.uniform_float("color", color)
    batch.draw(sh)


def _wrap(text, size, width):
    blf.size(FONT, size)
    lines = []
    for para in text.split("\n"):
        words = para.split(" ")
        cur = ""
        for w in words:
            t = (cur + " " + w) if cur else w
            if blf.dimensions(FONT, t)[0] <= width or not cur:
                cur = t
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def _text(x, y, s, size, color):
    blf.size(FONT, size)
    blf.color(FONT, *color)
    blf.position(FONT, x, y, 0)
    blf.draw(FONT, s)


def draw():
    s = engine.SESSION
    if s is None:
        return
    wm = bpy.context.window_manager
    if not getattr(wm, "ltb_show_hud", True):
        return
    if bpy.context.scene.name != s.scene_name:
        return
    region = bpy.context.region
    if region is None or region.width < 300:
        return

    p = engine.prefs()
    scale = bpy.context.preferences.system.ui_scale * (p.hud_scale if p else 1.0)
    compact = p.hud_compact if p else False
    st = s.step

    pad = int(12 * scale)
    w = int(min(560 * scale, region.width * 0.48))
    inner = w - 2 * pad
    fs_small, fs_title, fs_body = int(11 * scale), int(16 * scale), int(13 * scale)
    lh_body = int(fs_body * 1.45)

    body = st.text
    if compact:
        body = body.split("\n\n")[0]
    lines = _wrap(body, fs_body, inner)
    keys = []
    if st.keys:
        keys.append("Keys:  " + st.keys)
    if st.menu:
        keys.append("Menu:  " + st.menu)
    key_lines = []
    for k in keys:
        key_lines += _wrap(k, fs_small + int(1 * scale), inner)

    status = ""
    status_col = DIM
    if s.passed:
        status, status_col = "✓  Done! Moving on…" if s.advance_at else "✓  Done! Press Next", GOOD
    elif st.check is None:
        status = "Read, then press Next in the Learn panel (N sidebar)"
    else:
        status = "Waiting for you…  (stuck? Show Me in the Learn panel)"

    warn_lines = _wrap(s.warning(), fs_small + int(1 * scale), inner) if s.warning() else []
    check_lines = [(("\u2713  " if done else "\u25cb  ") + label, done)
                   for label, done, _ in s.checklist_state()] if st.checklist else []

    h = pad * 2 + int(fs_small * 1.6) + int(fs_title * 1.6) + lh_body * len(lines) \
        + int(fs_small * 1.6) * len(key_lines) + int(fs_small * 2.0) \
        + (int(fs_small * 1.7) * len(warn_lines) + int(fs_small * 0.6) if warn_lines else 0) \
        + (int(fs_small * 1.6) * len(check_lines) + int(fs_small * 0.6) if check_lines else 0)

    pos = p.hud_position if p else 'BOTTOM_LEFT'
    margin = int(16 * scale)
    x = margin + int(40 * scale) if 'LEFT' in pos else region.width - w - margin - int(40 * scale)
    if 'BOTTOM' in pos:
        y0 = margin + int(30 * scale)
    else:
        y0 = region.height - h - margin - int(60 * scale)

    gpu.state.blend_set('ALPHA')
    _rect(x, y0, w, h, BG)
    # progress bar along the top edge
    frac = s.index / max(1, s.total - 1)
    _rect(x, y0 + h - int(3 * scale), w, int(3 * scale), (0.25, 0.25, 0.28, 1.0))
    _rect(x, y0 + h - int(3 * scale), int(w * frac), int(3 * scale), ACCENT)
    if s.passed:
        _rect(x, y0, int(4 * scale), h, GOOD)
    else:
        _rect(x, y0, int(4 * scale), h, ACCENT)

    y = y0 + h - pad - fs_small
    _text(x + pad, y, f"{s.code}   ·   {s.lesson.title.upper()}   ·   STEP {s.index + 1} / {s.total}", fs_small, ACCENT)
    y -= int(fs_title * 1.6)
    _text(x + pad, y, st.title, fs_title, TEXT)
    y -= int(fs_body * 0.4)
    for ln in lines:
        y -= lh_body
        _text(x + pad, y, ln, fs_body, TEXT if ln else DIM)
    if key_lines:
        y -= int(fs_small * 0.6)
    for ln in key_lines:
        y -= int(fs_small * 1.6)
        _text(x + pad, y, ln, fs_small + int(1 * scale), KEYS)
    if check_lines:
        y -= int(fs_small * 0.6)
    for ln, done in check_lines:
        y -= int(fs_small * 1.6)
        _text(x + pad, y, ln, fs_small + int(1 * scale), GOOD if done else TEXT)
    if warn_lines:
        y -= int(fs_small * 0.6)
    for ln in warn_lines:
        y -= int(fs_small * 1.7)
        _text(x + pad, y, ln, fs_small + int(1 * scale), WARN)
    y -= int(fs_small * 1.9)
    pulse = 1.0
    if s.passed:
        pulse = 0.75 + 0.25 * abs(((time.time() - s.passed_at) * 2) % 2 - 1)
    c = (status_col[0], status_col[1], status_col[2], status_col[3] * pulse)
    _text(x + pad, y, status, fs_small, c)
    gpu.state.blend_set('NONE')


def register():
    global _handle
    if _handle is None:
        _handle = bpy.types.SpaceView3D.draw_handler_add(draw, (), 'WINDOW', 'POST_PIXEL')


def unregister():
    global _handle
    if _handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_handle, 'WINDOW')
        _handle = None
