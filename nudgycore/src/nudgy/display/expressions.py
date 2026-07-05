"""
Expression renderer — draws robot facial expressions on a PIL Image canvas.

Canvas: 280×240 pixels (landscape), RGB color.
Designed for the ST7789V2 240×280 display rotated 90°.

All methods return a fresh PIL Image (mode='RGB').
"""

from __future__ import annotations

import math
from typing import Tuple

from PIL import Image, ImageDraw

# ── Canvas geometry ───────────────────────────────────────────────────

CANVAS_W = 280
CANVAS_H = 240

# Eye parameters
LEFT_EYE_CX  = 100
RIGHT_EYE_CX = 180
EYE_CY       = 90
EYE_RADIUS   = 15
PUPIL_RADIUS = 5

# Mouth parameters
MOUTH_CX = 140
MOUTH_CY = 160

# ── Color scheme ──────────────────────────────────────────────────────

_COLOR_BG     = (0, 0, 0)           # black background
_COLOR_WHITE  = (255, 255, 255)     # eyeball
_COLOR_PUPIL  = (0, 0, 0)           # pupil
_COLOR_MOUTH  = (255, 150, 150)     # pink mouth
_COLOR_LID    = (0, 0, 0)           # eyelid (matches BG)

# ── Draw helpers ──────────────────────────────────────────────────────


def _eye_rect(cx: int, cy: int, r: int) -> list[int]:
    """Return [x0, y0, x1, y1] for a circle centered at (cx, cy)."""
    return [cx - r, cy - r, cx + r, cy + r]


def _draw_eyeball_pupil(
    draw: ImageDraw.Draw,
    cx: int, cy: int,
    eye_r: int,
    pupil_r: int,
    pupil_dx: int = 0,
    pupil_dy: int = 0,
) -> None:
    """Draw a single eye: white eyeball circle + black pupil."""
    draw.ellipse(_eye_rect(cx, cy, eye_r), fill=_COLOR_WHITE)
    draw.ellipse(
        _eye_rect(cx + pupil_dx, cy + pupil_dy, pupil_r),
        fill=_COLOR_PUPIL,
    )


def _draw_half_closed_eye(
    draw: ImageDraw.Draw,
    cx: int, cy: int,
    eye_r: int,
) -> None:
    """Draw a half-closed (sleepy) eye: lower half visible only."""
    # Draw full white eyeball
    draw.ellipse(_eye_rect(cx, cy, eye_r), fill=_COLOR_WHITE)
    # Cover upper half with background (eyelid)
    x0, y0 = cx - eye_r, cy - eye_r
    x1, y1 = cx + eye_r, cy
    draw.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 2], fill=_COLOR_LID)


def _draw_heart(
    draw: ImageDraw.Draw,
    cx: int, cy: int,
    size: int,
) -> None:
    """Draw a filled heart shape centered at (cx, cy)."""
    s = size
    # Two overlapping circles (left + right lobes)
    draw.ellipse([cx - s, cy - s, cx, cy + s // 2], fill=_COLOR_WHITE)
    draw.ellipse([cx, cy - s, cx + s, cy + s // 2], fill=_COLOR_WHITE)
    # Triangle bottom
    draw.polygon([
        (cx - s, cy - s // 3),
        (cx + s, cy - s // 3),
        (cx, cy + s),
    ], fill=_COLOR_WHITE)


def _draw_smile(draw: ImageDraw.Draw, mouth_cx: int, mouth_cy: int) -> None:
    """Draw a smiling mouth arc (convex upward)."""
    w, h = 50, 24
    draw.arc(
        [mouth_cx - w // 2, mouth_cy - h // 2, mouth_cx + w // 2, mouth_cy + h // 2],
        start=0, end=180,
        fill=_COLOR_MOUTH,
        width=3,
    )


def _draw_open_mouth(draw: ImageDraw.Draw, mouth_cx: int, mouth_cy: int) -> None:
    """Draw a surprised O-shaped mouth."""
    r = 18
    draw.ellipse(
        [mouth_cx - r, mouth_cy - r // 2, mouth_cx + r, mouth_cy + r // 2],
        fill=_COLOR_MOUTH,
    )


# ═══════════════════════════════════════════════════════════════════════
# Expressions
# ═══════════════════════════════════════════════════════════════════════


class Expressions:
    """
    Renders facial expressions onto a 280×240 RGB canvas.

    Each method returns a fresh PIL Image (mode='RGB') with the
    expression drawn.  The image is ready to be sent to the ST7789
    display (which will rotate it 90° to match the 240×280 physical
    panel).
    """

    def __init__(
        self,
        width: int = CANVAS_W,
        height: int = CANVAS_H,
    ) -> None:
        self.w = width
        self.h = height

    def _blank(self) -> Image.Image:
        """Return a fresh black canvas."""
        return Image.new("RGB", (self.w, self.h), _COLOR_BG)

    # ── Expression methods ───────────────────────────────────────────

    def smile(self) -> Image.Image:
        """😊 Happy smile — round eyes with pupils, curved smile."""
        img = self._blank()
        draw = ImageDraw.Draw(img)
        _draw_eyeball_pupil(draw, LEFT_EYE_CX, EYE_CY, EYE_RADIUS, PUPIL_RADIUS)
        _draw_eyeball_pupil(draw, RIGHT_EYE_CX, EYE_CY, EYE_RADIUS, PUPIL_RADIUS)
        _draw_smile(draw, MOUTH_CX, MOUTH_CY)
        return img

    def blink(self, state: int = 0) -> Image.Image:
        """
        😉 Blink animation frame.

        Args:
            state: 0 = both eyes open
                   1 = left eye closed, right eye open
                   2 = both eyes closed
        """
        img = self._blank()
        draw = ImageDraw.Draw(img)

        left_state = "closed" if state in (1, 2) else "open"
        right_state = "closed" if state == 2 else "open"

        self._draw_blink_eye(draw, LEFT_EYE_CX, EYE_CY, EYE_RADIUS, left_state)
        self._draw_blink_eye(draw, RIGHT_EYE_CX, EYE_CY, EYE_RADIUS, right_state)
        _draw_smile(draw, MOUTH_CX, MOUTH_CY)
        return img

    def looking(self, direction: float = 0.0) -> Image.Image:
        """
        👀 Eyes tracking left/right.

        Args:
            direction: -1.0 (far left) through 0.0 (center) to 1.0 (far right).
        """
        img = self._blank()
        draw = ImageDraw.Draw(img)

        # Max pupil displacement within the eyeball
        max_dx = EYE_RADIUS - PUPIL_RADIUS - 1
        dx = int(direction * max_dx)

        _draw_eyeball_pupil(draw, LEFT_EYE_CX, EYE_CY, EYE_RADIUS, PUPIL_RADIUS, dx, 0)
        _draw_eyeball_pupil(draw, RIGHT_EYE_CX, EYE_CY, EYE_RADIUS, PUPIL_RADIUS, dx, 0)

        # Subtle O mouth
        r = 6
        draw.ellipse(
            [MOUTH_CX - r, MOUTH_CY - r, MOUTH_CX + r, MOUTH_CY + r],
            outline=_COLOR_MOUTH,
            width=2,
        )
        return img

    def surprised(self) -> Image.Image:
        """😲 Surprised — wide eyes, large O mouth."""
        img = self._blank()
        draw = ImageDraw.Draw(img)

        big_eye_r = EYE_RADIUS + 6  # 21
        big_pupil_r = PUPIL_RADIUS + 1  # 6

        _draw_eyeball_pupil(draw, LEFT_EYE_CX, EYE_CY, big_eye_r, big_pupil_r)
        _draw_eyeball_pupil(draw, RIGHT_EYE_CX, EYE_CY, big_eye_r, big_pupil_r)
        _draw_open_mouth(draw, MOUTH_CX, MOUTH_CY)
        return img

    def sleepy(self) -> Image.Image:
        """😴 Sleepy — half-closed eyes, droopy mouth."""
        img = self._blank()
        draw = ImageDraw.Draw(img)

        _draw_half_closed_eye(draw, LEFT_EYE_CX, EYE_CY, EYE_RADIUS)
        _draw_half_closed_eye(draw, RIGHT_EYE_CX, EYE_CY, EYE_RADIUS)

        # Droopy mouth (concave upward = sad arc)
        w, h = 40, 20
        draw.arc(
            [MOUTH_CX - w // 2, MOUTH_CY + 4,
             MOUTH_CX + w // 2, MOUTH_CY + h + 4],
            start=180, end=360,
            fill=_COLOR_MOUTH,
            width=3,
        )
        return img

    def thinking(self) -> Image.Image:
        """🤔 Thinking — eyes looking up-right, pursed mouth."""
        img = self._blank()
        draw = ImageDraw.Draw(img)

        # Eyes looking up-right
        dx, dy = 4, -4
        _draw_eyeball_pupil(draw, LEFT_EYE_CX, EYE_CY, EYE_RADIUS, PUPIL_RADIUS, dx, dy)
        _draw_eyeball_pupil(draw, RIGHT_EYE_CX, EYE_CY, EYE_RADIUS, PUPIL_RADIUS, dx, dy)

        # Pursed mouth (small squished ellipse)
        mouth_rx, mouth_ry = 10, 4
        draw.ellipse(
            [MOUTH_CX - mouth_rx, MOUTH_CY - mouth_ry,
             MOUTH_CX + mouth_rx, MOUTH_CY + mouth_ry],
            fill=_COLOR_MOUTH,
        )
        return img

    def heart(self) -> Image.Image:
        """😍 Heart eyes — heart shapes for eyes, big smile."""
        img = self._blank()
        draw = ImageDraw.Draw(img)

        _draw_heart(draw, LEFT_EYE_CX, EYE_CY, EYE_RADIUS)
        _draw_heart(draw, RIGHT_EYE_CX, EYE_CY, EYE_RADIUS)
        _draw_smile(draw, MOUTH_CX, MOUTH_CY)
        return img

    def idle(self) -> Image.Image:
        """😐 Neutral idle — open eyes, straight-line mouth."""
        img = self._blank()
        draw = ImageDraw.Draw(img)

        _draw_eyeball_pupil(draw, LEFT_EYE_CX, EYE_CY, EYE_RADIUS, PUPIL_RADIUS)
        _draw_eyeball_pupil(draw, RIGHT_EYE_CX, EYE_CY, EYE_RADIUS, PUPIL_RADIUS)

        # Straight-line mouth
        line_w = 36
        y = MOUTH_CY
        draw.line(
            [MOUTH_CX - line_w // 2, y, MOUTH_CX + line_w // 2, y],
            fill=_COLOR_MOUTH,
            width=3,
        )
        return img

    # ── Internal helpers ─────────────────────────────────────────────

    def _draw_blink_eye(
        self,
        draw: ImageDraw.Draw,
        cx: int, cy: int, r: int,
        state: str,
    ) -> None:
        """Draw a single eye in open or closed state for blink animation."""
        if state == "open":
            _draw_eyeball_pupil(draw, cx, cy, r, PUPIL_RADIUS)
        else:
            # Closed eye: horizontal line
            x0, x1 = cx - r, cx + r
            draw.line([x0, cy, x1, cy], fill=_COLOR_WHITE, width=3)
