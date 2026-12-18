"""Tutorial: the app explained step by step on a scan of a container on the seafloor.

Everything starts switched off: a black screen, no side panel, no menus. Each step
unlocks one thing (a key, the mouse, the panel) and moves on when it has been used.
At the end the normal default scene opens with everything unlocked.

The text is shown in a card that floats over the 3D view. Like the notifications it is
its own small window, because the OpenGL view would draw over normal child widgets.
"""

import math
import sys
import time

import numpy as np
import pyvista as pv
from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QObject,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRectF,
    Qt,
    QTimer,
    QVariantAnimation,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
    QTextDocument,
)
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLayout,
    QPushButton,
    QSizePolicy,
    QSpacerItem,
    QVBoxLayout,
    QWidget,
)

from viewer import sounds
from viewer.shapes import squircle
from viewer.tutorial_text import LANGUAGES, RIGHT_TO_LEFT, language_name, text

LANGUAGE_CODES = {code for code, _ in LANGUAGES}
from viewer.style import (ACCENT, ACCENT_HOVER, ACCENT_TEXT, BACKGROUND, CARD, DIALOG_RADIUS, SMOOTHING, SUCCESS, TEXT, TEXT_DIM,
                          TEXT_FAINT, WARNING, mix, nested, rgba)


def tint(colour, alpha):
    """A theme colour with an alpha (0..255)."""
    result = QColor(colour)
    result.setAlpha(int(alpha))
    return result

MAC = sys.platform == "darwin"
COMMAND = "⌘" if MAC else "Ctrl"
TUTORIAL_SCENE = "tutorial_seafloor"
ENTER_KEYS = (Qt.Key_Return, Qt.Key_Enter)
FLY_KEYS = {Qt.Key_W: "W", Qt.Key_A: "A", Qt.Key_S: "S", Qt.Key_D: "D", Qt.Key_Q: "Q", Qt.Key_E: "E"}
CONNECTORS = ("+", "then", "or")  # small words between key caps
MOUSE_EVENTS = (QEvent.MouseButtonPress, QEvent.MouseButtonRelease, QEvent.MouseButtonDblClick, QEvent.MouseMove)


# The card


def tutorial_font(pixels, weight=QFont.Normal, spacing=0.0):
    """Fonts are set directly (not through style sheets), so text is measured exactly as it is drawn."""
    font = QFont(QApplication.font())
    font.setPixelSize(pixels)
    font.setWeight(weight)
    if spacing:
        font.setLetterSpacing(QFont.AbsoluteSpacing, spacing)
    return font


def text_height(html, font, width):
    """Height of rich text at a width, measured the way QLabel lays it out (no document margin)."""
    document = QTextDocument()
    document.setDefaultFont(font)
    document.setDocumentMargin(0)
    document.setHtml(html)
    document.setTextWidth(width)
    return int(np.ceil(document.size().height()))


def coloured(widget, colour):
    palette = widget.palette()
    palette.setColor(QPalette.WindowText, QColor(colour))
    palette.setColor(QPalette.Text, QColor(colour))
    widget.setPalette(palette)


class KeyChip(QWidget):
    """A key cap (or a mouse action) that lights up when it has been used. It draws itself and has a fixed
    shape: as wide as its text needs (at least square), always the same height."""

    HEIGHT = 52
    FONT_PX = 24
    SIDE_PADDING = 17
    SPACE_WIDTH = 190  # the space bar is drawn long, like the real one
    # What is printed on the real key, so it is easy to find on the keyboard
    FACES = ({"Shift": "⇧ shift", "Enter": "↩ return", "Esc": "esc", "Space": "space"} if MAC else
             {"Shift": "⇧ Shift", "Enter": "↵ Enter", "Space": "Space"})
    SMALL = {"Shift", "Enter", "Esc", "Space"}  # word keys: a smaller label, like on the keyboard

    def __init__(self, text, wide=False):
        super().__init__()
        self.label = text
        self.face = self.FACES.get(text, text)
        size = self.FONT_PX - 6 if text in self.SMALL else self.FONT_PX
        self.key_font = tutorial_font(size, QFont.DemiBold if text in self.SMALL else QFont.Bold)
        width = QFontMetrics(self.key_font).horizontalAdvance(self.face) + 2 * self.SIDE_PADDING + 2
        if text == "Space" or wide:
            width = max(width, self.SPACE_WIDTH)
        self.setFixedSize(max(width, self.HEIGHT), self.HEIGHT)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.state = "idle"
        self._glow = 0.0
        self.pulse = QVariantAnimation(self)
        self.pulse.setStartValue(0.0)
        self.pulse.setKeyValueAt(0.5, 1.0)
        self.pulse.setEndValue(0.0)
        self.pulse.setDuration(1600)
        self.pulse.setLoopCount(-1)
        self.pulse.valueChanged.connect(self._set_glow)

    def text(self):
        return self.label

    def start_pulse(self):
        self.pulse.start()

    def _set_glow(self, value):
        self._glow = value
        self.update()  # only a repaint: nothing about the layout changes

    def set_state(self, state):
        """idle, pressed (being held / used) or done."""
        self.state = state
        if state == "done":
            self.pulse.stop()
            self._glow = 0.0
        self.update()

    def paintEvent(self, event):
        if self.state == "done":
            fill, border, text = tint(SUCCESS, 56), QColor(SUCCESS), QColor(mix("#ffffff", SUCCESS, 0.7))
        elif self.state == "pressed":
            fill, border, text = tint(ACCENT, 115), QColor(ACCENT), QColor(ACCENT_TEXT)
        else:
            fill = tint(ACCENT, 255 * (0.08 + 0.14 * self._glow))
            border = QColor(ACCENT)
            border.setAlphaF(0.45 + 0.55 * self._glow)
            text = QColor(TEXT)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        outer = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(Qt.NoPen)
        painter.setBrush(border)  # the thicker lower edge of a key cap
        radius = 9
        painter.drawPath(squircle(outer, radius, SMOOTHING))
        face = outer.adjusted(1, 1, -1, -5)
        face_shape = squircle(face, nested(radius, 1), SMOOTHING)  # 1 px inside the edge: concentric
        painter.setBrush(QColor(mix(CARD, BACKGROUND, 0.5)))
        painter.drawPath(face_shape)
        painter.setBrush(fill)
        painter.drawPath(face_shape)
        painter.setPen(text)
        painter.setFont(self.key_font)
        painter.drawText(face, Qt.AlignCenter, self.face)


class SoundSwitch(QPushButton):
    """Sound effects on or off: a plain drawn speaker, with sound waves when on and a small cross when off."""

    def __init__(self):
        super().__init__()
        self.on = True

    def set_on(self, on):
        self.on = on
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)  # the frame, like the "Leave tutorial" button next to it
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        colour = QColor(TEXT if self.underMouse() else TEXT_DIM)
        cx, cy = self.width() / 2 - 4, self.height() / 2
        speaker = QPainterPath()
        speaker.moveTo(cx - 6, cy - 2.5)
        speaker.lineTo(cx - 3, cy - 2.5)
        speaker.lineTo(cx + 1.5, cy - 6.5)
        speaker.lineTo(cx + 1.5, cy + 6.5)
        speaker.lineTo(cx - 3, cy + 2.5)
        speaker.lineTo(cx - 6, cy + 2.5)
        speaker.closeSubpath()
        painter.setPen(Qt.NoPen)
        painter.setBrush(colour)
        painter.drawPath(speaker)
        pen = QPen(colour, 1.6)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        if self.on:
            for radius in (4.5, 8.0):
                painter.drawArc(QRectF(cx + 1.5 - radius, cy - radius, 2 * radius, 2 * radius), -45 * 16, 90 * 16)
        else:
            painter.drawLine(QPointF(cx + 4.5, cy - 3.5), QPointF(cx + 11.5, cy + 3.5))
            painter.drawLine(QPointF(cx + 4.5, cy + 3.5), QPointF(cx + 11.5, cy - 3.5))


def eyebrow_case(words, case):
    """The small label above the heading in capitals ("upper"), with the Turkish dotted İ ("turkish"), or
    as written ("as_is": Georgian and Arabic have no capitals)."""
    if case == "turkish":
        return words.replace("i", "İ").upper()
    return words if case == "as_is" else words.upper()


class TutorialCard(QWidget):
    """The floating text card: small step label, big heading, text, keys and a progress bar.

    Every part gets a fixed size measured from its own text and font, and the card's height is the sum of
    those parts and fixed gaps. Nothing is left for Qt to estimate, so the card looks the same every time.
    """

    WIDTH = 1000  # at most; narrower when the 3D view is
    MARGINS = (40, 24, 28, 24)  # left, top, right, bottom
    GAP_TITLE = 6  # blue line → title
    GAP_TEXT = 8  # title → text
    GAP_ROW = 18  # text → keys and button
    GAP_HINT = 10  # keys → hint
    ROW_HEIGHT = KeyChip.HEIGHT
    PRESS_HEIGHT = 20  # the small "Press" above the first key (first card only)

    def __init__(self, owner, on_continue, on_leave):
        super().__init__(owner, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.owner = owner
        self.position = "bottom"
        self.progress = 0.0  # whole tutorial, drawn along the bottom edge
        self.task = None  # progress of the current task (turning, moving): the card fills up with it
        self._fill = 0.0  # how far the fill is drawn, eases towards the task's progress
        self._shine = -1.0  # the sweep of light across the card when a task is done (-1: none)
        self._shine_clock = None
        self.fill_timer = QTimer(self)
        self.fill_timer.setInterval(16)
        self.fill_timer.timeout.connect(self._animate_fill)
        self.border = QColor(ACCENT)
        self._full_heading = ""
        self._dir = ""
        self._typed = 0
        self._step = {}

        self.fonts = {
            "eyebrow": tutorial_font(11, QFont.Bold, 2.0),
            "eyebrow_plain": tutorial_font(12, QFont.Bold),  # scripts without capitals or joined letters
            "heading": tutorial_font(30, QFont.Bold),
            "body": tutorial_font(18),
            "row": tutorial_font(19, QFont.DemiBold),
            "hint": tutorial_font(14),
            "leave": tutorial_font(12),
            "button": tutorial_font(15, QFont.DemiBold),
        }

        layout = QVBoxLayout(self)
        layout.setSizeConstraint(QLayout.SetNoConstraint)  # the card sets its own size, see relayout()
        left, top, right, bottom = self.MARGINS
        layout.setContentsMargins(left, top, right, bottom)
        layout.setSpacing(0)

        # The blue line, with a quiet "Leave tutorial  Esc" in the top-right corner
        header = QHBoxLayout()
        header.setSpacing(12)
        self.eyebrow = QLabel()
        self.eyebrow.setFont(self.fonts["eyebrow"])
        coloured(self.eyebrow, ACCENT)
        header.addWidget(self.eyebrow, 1, Qt.AlignVCenter)
        self.leave = QPushButton()
        self.leave.setFont(self.fonts["leave"])
        self.leave.setCursor(Qt.PointingHandCursor)
        self.leave.setStyleSheet(
            f"QPushButton {{ background: none; color: {TEXT_DIM}; border: 1px solid {rgba(TEXT, 0.13)};"
            f" border-radius: 7px; padding: 0px 10px; }}"
            f"QPushButton:hover {{ color: {TEXT}; border-color: {rgba(TEXT, 0.32)}; }}")
        self.leave.clicked.connect(on_leave)
        self.sound = SoundSwitch()  # sound effects on or off, remembered
        self.sound.setCursor(Qt.PointingHandCursor)
        self.sound.setStyleSheet(self.leave.styleSheet())
        self.sound.setFixedSize(38, 26)
        self.sound.clicked.connect(self._toggle_sound)
        self._show_sound()
        header.addWidget(self.sound, 0, Qt.AlignVCenter)
        header.addWidget(self.leave, 0, Qt.AlignVCenter)
        self.header = header
        layout.addLayout(header)
        layout.addSpacing(self.GAP_TITLE)

        self.heading = QLabel()
        self.heading.setTextFormat(Qt.RichText)
        self.heading.setWordWrap(True)
        self.heading.setFont(self.fonts["heading"])
        coloured(self.heading, TEXT)
        layout.addWidget(self.heading)
        layout.addSpacing(self.GAP_TEXT)

        self.body = QLabel()
        self.body.setTextFormat(Qt.RichText)
        self.body.setWordWrap(True)
        self.body.setFont(self.fonts["body"])
        coloured(self.body, TEXT_DIM)
        layout.addWidget(self.body)

        # Keys on the left, the button on the right, in one row of fixed height
        self.row_space = QSpacerItem(0, self.GAP_ROW, QSizePolicy.Minimum, QSizePolicy.Fixed)
        layout.addItem(self.row_space)
        self.row = QWidget()
        self.keys_row = QHBoxLayout(self.row)
        self.keys_row.setContentsMargins(0, 0, 0, 0)
        self.keys_row.setSpacing(6)
        layout.addWidget(self.row)
        self.press = QLabel("PRESS", self.row)  # placed above the first key by relayout(), not in the layout
        self.press.setFont(self.fonts["eyebrow"])
        self.press.setAlignment(Qt.AlignCenter)
        coloured(self.press, TEXT_DIM)
        self.press.hide()

        self.hint_space = QSpacerItem(0, 0, QSizePolicy.Minimum, QSizePolicy.Fixed)
        layout.addItem(self.hint_space)
        self.hint = QLabel()
        self.hint.setTextFormat(Qt.RichText)
        self.hint.setWordWrap(True)
        self.hint.setFont(self.fonts["hint"])
        coloured(self.hint, WARNING)
        self.hint.hide()
        layout.addWidget(self.hint)
        layout.addStretch()

        self.next = QPushButton("Continue")
        self.next.setFont(self.fonts["button"])
        self.next.setCursor(Qt.PointingHandCursor)
        self.next.setStyleSheet(
            f"QPushButton {{ background: {ACCENT}; color: {ACCENT_TEXT}; border: none; border-radius: 9px; padding: 0px; }}"
            f"QPushButton:hover {{ background: {ACCENT_HOVER}; }}")
        self.next.clicked.connect(on_continue)
        # A second way on, next to the main button (the last card: the advanced tutorial right away)
        self.second = QPushButton()
        self.second.setFont(self.fonts["button"])
        self.second.setCursor(Qt.PointingHandCursor)
        # A tint of the accent with a bright edge: clearly a way on, next to the solid main button
        self.second.setStyleSheet(
            f"QPushButton {{ background: {rgba(ACCENT, 0.24)}; color: {TEXT}; border: 1.5px solid {ACCENT};"
            f" border-radius: 9px; padding: 0px; }}"
            f"QPushButton:hover {{ background: {rgba(ACCENT, 0.38)}; border-color: {ACCENT_HOVER}; }}")
        self.second.hide()
        self.on_second = None
        self.second.clicked.connect(lambda: self.on_second and self.on_second())

        self.chips = {}
        self.fade = QPropertyAnimation(self, b"windowOpacity", self)
        self.slide = QPropertyAnimation(self, b"pos", self)
        self.typer = QTimer(self)
        self.typer.timeout.connect(self._type_more)
        self.flash = QVariantAnimation(self)
        self.flash.setDuration(900)
        self.flash.setStartValue(0.0)
        self.flash.setKeyValueAt(0.25, 1.0)
        self.flash.setEndValue(0.0)
        self.flash.valueChanged.connect(self._flash_frame)
        self._flash_color = QColor(SUCCESS)
        self._flash = 0.0
        self.setFixedWidth(self.WIDTH)

    # Content

    def set_content(self, step, animate=True):
        """step: dict with eyebrow, heading, body, keys [(label, id)], button, position, big."""
        self._step = step
        self.position = step.get("position", "bottom")
        self.eyebrow.setText(eyebrow_case(step.get("eyebrow", ""), step.get("eyebrow_case", "upper")))
        self.eyebrow.setFont(self.fonts["eyebrow" if step.get("eyebrow_case", "upper") != "as_is" else "eyebrow_plain"])
        self.press.setText(step.get("press_text", "PRESS"))
        rtl = step.get("rtl", False)
        self._dir = " dir='rtl'" if rtl else ""
        align = (Qt.AlignRight | Qt.AlignAbsolute if rtl else Qt.AlignLeft) | Qt.AlignVCenter
        for label in (self.eyebrow, self.heading, self.body, self.hint):
            label.setAlignment(align)
        text = step.get("body", "")
        if not text.lstrip().startswith("<p"):
            text = body(text)  # a single paragraph: the same spacing as all the others
        if rtl:
            text = text.replace("<p ", "<p dir='rtl' align='right' ")
        self.body.setText(f"<div{self._dir} style='line-height: 125%;'>{text}</div>")
        self.hint.setText("")
        self.hint.hide()
        self.task = None
        self._fill = 0.0
        self._shine = -1.0

        while self.keys_row.count():
            item = self.keys_row.takeAt(0)
            widget = item.widget()
            if widget is not None and widget is not self.next and widget is not self.second:
                widget.hide()
                widget.deleteLater()
        self.chips = {}
        for label, name in step.get("keys", []):
            if name is None:  # text between or after the keys
                words = QLabel(label)
                words.setFont(self.fonts["row"])
                quiet = label in CONNECTORS  # "+", "then": quiet, the keys are what matters
                coloured(words, TEXT_DIM if quiet else TEXT)
                indent = 0 if quiet else 8
                words.setContentsMargins(indent, 0, 0, 0)
                words.setFixedSize(QFontMetrics(self.fonts["row"]).horizontalAdvance(label) + indent + 4,
                                   self.ROW_HEIGHT)
                words.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
                self.keys_row.addWidget(words, 0, Qt.AlignVCenter)
                continue
            chip = KeyChip(label)
            chip.start_pulse()
            self.chips[name] = chip
            self.keys_row.addWidget(chip, 0, Qt.AlignVCenter)
        self.keys_row.addStretch()
        self.keys_row.addWidget(self.second, 0, Qt.AlignVCenter)
        self.keys_row.addSpacing(8)
        self.keys_row.addWidget(self.next, 0, Qt.AlignVCenter)

        button = step.get("button")
        self._set_button(button)
        second = step.get("second")
        self.second.setVisible(bool(second))
        if second:
            self.second.setText(second)
            self.second.setFixedSize(QFontMetrics(self.fonts["button"]).horizontalAdvance(second) + 40, 40)
        self.leave.setVisible(step.get("leave", True))
        self.leave.setText(step.get("leave_text", "Leave tutorial    Esc"))
        self.continue_text = step.get("continue_text", "Continue")
        metrics = QFontMetrics(self.fonts["leave"])
        self.leave.setFixedSize(metrics.horizontalAdvance(self.leave.text()) + 22, 26)

        self._full_heading = step.get("heading", "")
        self.heading.setText(self._full_heading)
        self.relayout()
        if animate:
            self._typed = 0
            self.heading.setText("​")
            self.typer.start(max(12, min(28, 650 // max(len(self._full_heading), 1))))
        self.update()

    def _set_button(self, text):
        self.next.setVisible(bool(text))
        if text:
            self.next.setText(f"{text}  ↵")
            width = QFontMetrics(self.fonts["button"]).horizontalAdvance(self.next.text()) + 40
            self.next.setFixedSize(width, 40)

    def relayout(self):
        """Give every part its exact size and the card the sum of them (see the class description)."""
        view = self.owner.centralWidget()
        width = min(self.WIDTH, max(480, view.width() - 40)) if view is not None and view.width() > 0 else self.WIDTH
        left, top, right, bottom = self.MARGINS
        inner = width - left - right
        self._width_used = width

        header = max(QFontMetrics(self.fonts["eyebrow"]).height(), 26)  # the sound switch is always there
        heading = text_height(self._escape(self._full_heading), self.fonts["heading"], inner) + 2
        text = text_height(self.body.text(), self.fonts["body"], inner) + 2
        self.heading.setFixedSize(inner, heading)
        self.body.setFixedSize(inner, text)

        has_row = (bool(self.chips) or self.next.isVisibleTo(self) or self.second.isVisibleTo(self)
                   or self.keys_row.count() > 4)
        press = has_row and bool(self.chips) and self._step.get("press_label", False)
        extra = self.PRESS_HEIGHT if press else 0
        self.row.setVisible(has_row)
        self.keys_row.setContentsMargins(0, extra, 0, 0)
        self.row.setFixedSize(inner, self.ROW_HEIGHT + extra)
        self.row_space.changeSize(0, self.GAP_ROW if has_row else 0, QSizePolicy.Minimum, QSizePolicy.Fixed)

        hint = 0
        if self.hint.text():
            hint = text_height(self.hint.text(), self.fonts["hint"], inner) + 2
            self.hint.setFixedSize(inner, hint)
        self.hint.setVisible(bool(hint))
        self.hint_space.changeSize(0, self.GAP_HINT if hint else 0, QSizePolicy.Minimum, QSizePolicy.Fixed)

        height = top + header + self.GAP_TITLE + heading + self.GAP_TEXT + text
        if has_row:
            height += self.GAP_ROW + self.ROW_HEIGHT + extra
        if hint:
            height += self.GAP_HINT + hint
        height += bottom
        self.setFixedSize(width, height)
        self.layout().invalidate()
        self.layout().activate()
        self.press.setVisible(press)
        if press:
            self.keys_row.activate()
            chip = next(iter(self.chips.values()))
            words = QFontMetrics(self.press.font()).horizontalAdvance(self.press.text()) + 12
            self.press.setFixedSize(max(chip.width(), 60, words), self.PRESS_HEIGHT - 4)
            self.press.move(max(0, chip.x() + (chip.width() - self.press.width()) // 2), 0)

    fit_height = relayout  # older name

    @staticmethod
    def _escape(text):
        return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    def _type_more(self):
        """Typewriter: the heading appears a few letters at a time (its space is already set aside)."""
        self._typed += 1
        self.heading.setText(self._escape(self._full_heading[:self._typed]) or "​")
        if self._typed >= len(self._full_heading):
            self.typer.stop()

    def set_hint(self, text):
        if text == self.hint.text():
            return
        self.hint.setText(text)
        self.relayout()
        self.place()

    def show_button(self, text=None):
        """Show the card's button now (the task is done: move on when you're ready)."""
        if self.next.isVisibleTo(self):
            return
        text = text or getattr(self, "continue_text", "Continue")
        self._set_button(text)
        self.relayout()
        self.place()

    def set_task(self, fraction):
        """Progress of the current task: the card's background fills up from left to right."""
        before = self.task
        self.task = None if fraction is None else max(0.0, min(1.0, fraction))
        if self.task is None:
            self._fill = 0.0
        elif self.task >= 1.0 and (before is None or before < 1.0):
            import time

            self._shine_clock = time.monotonic()  # done: a sweep of light across the card
            self._shine = 0.0
        if not self.fill_timer.isActive():
            self.fill_timer.start()
        self.update()

    SHINE_SECONDS = 0.7

    def _animate_fill(self):
        import time

        target = self.task or 0.0
        self._fill += (target - self._fill) * 0.18  # eases, so steady progress looks smooth
        if abs(target - self._fill) < 0.002:
            self._fill = target
        if self._shine >= 0:
            self._shine = (time.monotonic() - self._shine_clock) / self.SHINE_SECONDS
            if self._shine > 1.0:
                self._shine = -1.0
        if self._fill == target and self._shine < 0:
            self.fill_timer.stop()
        self.update()

    def mark(self, name, state):
        if name in self.chips:
            self.chips[name].set_state(state)

    def _show_sound(self):
        from viewer import prefs

        on = prefs.get("tutorial_sounds")
        self.sound.set_on(on)
        self.sound.setToolTip("Sound effects on: click to switch them off" if on
                              else "Sound effects off: click to switch them on")

    def _toggle_sound(self):
        from viewer import prefs

        prefs.set("tutorial_sounds", not prefs.get("tutorial_sounds"))
        self._show_sound()
        sounds.play("done")  # a taste of what was switched on

    def celebrate(self, color=SUCCESS, sound="done"):
        """A short glow of the border (and a chime) when a step is done."""
        if sound:
            sounds.play(sound)
        self._flash_color = QColor(color)
        for chip in self.chips.values():
            chip.set_state("done")
        self.flash.start()

    def _flash_frame(self, value):
        self._flash = value
        self.update()

    # Showing, moving, hiding

    def place(self, animate=False):
        view = self.owner.centralWidget()
        wanted = min(self.WIDTH, max(480, view.width() - 40))
        if self._step and wanted != getattr(self, "_width_used", None):
            self.relayout()  # the view changed width (side panel opened or closed): measure again
        corner = view.mapToGlobal(QPoint(0, 0))
        x = corner.x() + (view.width() - self.width()) // 2
        if self.position == "center":
            y = corner.y() + (view.height() - self.height()) // 2
        else:
            y = corner.y() + view.height() - self.height() - 14  # close to the bottom edge
        target = QPoint(x, y)
        if animate:
            self.slide.stop()
            self.slide.setDuration(420)
            self.slide.setEasingCurve(QEasingCurve.OutCubic)
            self.slide.setStartValue(target + QPoint(0, 22))
            self.slide.setEndValue(target)
            self.slide.start()
        else:
            self.move(target)

    def show_step(self, step):
        """Fade the old text out and the new one in, sliding up a little."""
        if not self.isVisible():
            self.set_content(step)
            self.setWindowOpacity(0.0)
            self.show()
            self.raise_()
            self.place(animate=True)
            self._fade_to(0.97, 520)
            return
        self.fade.stop()
        self.fade.setDuration(170)
        self.fade.setStartValue(self.windowOpacity())
        self.fade.setEndValue(0.0)
        self._next_step = step
        self.fade.finished.connect(self._swap)
        self.fade.start()

    def _swap(self):
        self.fade.finished.disconnect(self._swap)
        self.set_content(self._next_step)
        self.place(animate=True)
        self._fade_to(0.97, 380)

    def _fade_to(self, value, duration):
        self.fade.stop()
        self.fade.setDuration(duration)
        self.fade.setEasingCurve(QEasingCurve.OutCubic)
        self.fade.setStartValue(self.windowOpacity())
        self.fade.setEndValue(value)
        self.fade.start()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(6, 6, -6, -6)
        radius = DIALOG_RADIUS
        shape = squircle(rect, radius, SMOOTHING)

        # Soft glow around the card
        glow = QColor(self._flash_color if self._flash > 0 else self.border)
        for i in range(6, 0, -1):
            glow.setAlphaF((0.035 + 0.09 * self._flash) * (7 - i) / 6)
            painter.setPen(QPen(glow, i * 1.6))
            painter.setBrush(Qt.NoBrush)
            painter.drawPath(shape)

        gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
        gradient.setColorAt(0.0, tint(mix(TEXT, CARD, 0.04), 242))
        gradient.setColorAt(1.0, tint(mix(CARD, BACKGROUND, 0.35), 242))
        border = QColor(self._flash_color if self._flash > 0 else self.border)
        border.setAlphaF(0.45 + 0.5 * self._flash)
        painter.setPen(QPen(border, 1.2))
        painter.setBrush(gradient)
        painter.drawPath(shape)

        # Progress of the current task: a brighter fill from the left with a slanted front edge
        if self.task is not None and self._fill > 0.001:
            clip = shape
            painter.save()
            painter.setClipPath(clip)
            slant = 0.35 * rect.height()  # the front edge leans like a slash
            front = rect.left() + (rect.width() + slant) * self._fill
            finished = self.task >= 1.0 and self._fill > 0.99
            fill_tint = tint(SUCCESS, 38) if finished else tint(ACCENT_HOVER, 36)
            fill = QPainterPath()
            fill.moveTo(rect.left(), rect.top())
            fill.lineTo(front, rect.top())
            fill.lineTo(front - slant, rect.bottom())
            fill.lineTo(rect.left(), rect.bottom())
            fill.closeSubpath()
            painter.fillPath(fill, fill_tint)
            edge = QColor(255, 255, 255, 0 if finished else 34)  # a faint bright line on the front edge
            painter.setPen(QPen(edge, 1.5))
            painter.drawLine(QPointF(front, rect.top()), QPointF(front - slant, rect.bottom()))
            painter.restore()

        # Done: a band of light sweeps across the card once
        if self._shine >= 0:
            clip = shape
            painter.save()
            painter.setClipPath(clip)
            t = 1 - (1 - self._shine) ** 2  # fast start, gentle finish
            width, slant = 90.0, 0.45 * rect.height()
            centre = rect.left() - width + (rect.width() + 2 * width + slant) * t
            band = QLinearGradient(QPointF(centre - width / 2, 0), QPointF(centre + width / 2, 0))
            band.setColorAt(0.0, QColor(255, 255, 255, 0))
            band.setColorAt(0.5, QColor(220, 255, 235, int(70 * (1 - self._shine * 0.5))))
            band.setColorAt(1.0, QColor(255, 255, 255, 0))
            shine = QPainterPath()
            shine.moveTo(centre - width / 2 + slant, rect.top())
            shine.lineTo(centre + width / 2 + slant, rect.top())
            shine.lineTo(centre + width / 2, rect.bottom())
            shine.lineTo(centre - width / 2, rect.bottom())
            shine.closeSubpath()
            painter.fillPath(shine, band)
            painter.restore()

        # Progress of the whole tutorial along the bottom edge
        if self.progress > 0:
            clip = shape
            painter.setClipPath(clip)
            bar = QRectF(rect.left(), rect.bottom() - 3, rect.width() * self.progress, 3)
            painter.fillRect(bar, QColor(ACCENT))
            painter.setClipping(False)



# Sonar ping: a scan appears in a ring that sweeps outwards from the middle


class PingReveal(QObject):
    """Draws a cloud growing outwards from its middle, with a bright ring at the edge."""

    def __init__(self, scene, name, color, seconds=2.2, turn=0.0, on_done=None):
        super().__init__(scene.widget)
        self.scene = scene
        self.name = name
        self.seconds = seconds
        self.turn = turn  # degrees the camera drifts around the scan meanwhile
        self.on_done = on_done
        points = np.asarray(scene._shown(name, np.asarray(scene.geometries[name].points)))
        matrix = scene.matrices[name]
        points = points @ matrix[:3, :3].T + matrix[:3, 3]
        middle = np.median(points[:, :2], axis=0)
        distance = np.hypot(points[:, 0] - middle[0], points[:, 1] - middle[1])
        order = np.argsort(distance)
        self.points = points[order]
        self.distance = distance[order]
        self.reach = float(self.distance[-1]) * 1.04
        self.base = (np.array(color[:3]) * 255).astype(np.uint8)
        self.middle = middle
        self.level = float(np.median(points[:, 2]))

        self.mesh = pv.PolyData(self.points[:1])
        self.mesh["rgb"] = np.array([self.base])
        size = scene._screen_point_size()
        self.actor = scene.plotter.add_points(self.mesh, scalars="rgb", rgb=True, point_size=size,
                                              render_points_as_spheres=True, reset_camera=False,
                                              name=f"tutorial ping {name}")
        self.ring = None
        self.timer = QTimer(self)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self._frame)
        self.started = None

    def start(self):
        self.started = time.monotonic()
        self.timer.start()

    def _frame(self):
        plotter = self.scene.plotter
        t = min((time.monotonic() - self.started) / self.seconds, 1.0)
        eased = 1 - (1 - t) ** 3
        front = self.reach * eased
        count = max(1, int(np.searchsorted(self.distance, front)))
        colors = np.repeat(self.base[None, :], count, axis=0).astype(float)
        edge = np.clip(1 - (front - self.distance[:count]) / (0.09 * self.reach), 0, 1) ** 2
        colors += (np.array([200, 245, 255]) - colors) * edge[:, None] * 0.85
        mesh = pv.PolyData(self.points[:count])
        mesh["rgb"] = colors.astype(np.uint8)
        self.mesh.copy_from(mesh, deep=False)

        if self.ring is not None:
            plotter.remove_actor(self.ring, render=False)
        angles = np.linspace(0, 2 * np.pi, 160)
        circle = np.column_stack([self.middle[0] + front * np.cos(angles), self.middle[1] + front * np.sin(angles),
                                  np.full(angles.shape, self.level + 0.6)])
        ring = pv.lines_from_points(circle)
        self.ring = plotter.add_mesh(ring, color=(0.6, 0.92, 1.0), line_width=2.5, opacity=float(0.85 * (1 - t)),
                                     reset_camera=False, name=f"tutorial ring {self.name}")
        if self.turn:
            plotter.camera.Azimuth(self.turn * (eased - getattr(self, "_turned", 0.0)))
            self._turned = eased
        plotter.render()
        if t >= 1.0:
            self.finish()

    def finish(self):
        self.timer.stop()
        plotter = self.scene.plotter
        for actor in (self.actor, self.ring):
            if actor is not None:
                plotter.remove_actor(actor, render=False)
        self.actor = self.ring = None
        if self.on_done is not None:
            done, self.on_done = self.on_done, None
            done()


# The steps


PARAGRAPH_GAP = 8  # px between paragraphs: about half a line, not a whole empty line


def body(*paragraphs):
    """Paragraphs of a card's text, with a small even gap between them."""
    last = len(paragraphs) - 1
    return "".join(f"<p style='margin:0px 0px {0 if i == last else PARAGRAPH_GAP}px 0px;'>{text}</p>"
                   for i, text in enumerate(paragraphs))


class TutorialBase(QObject):
    """Takes the window over, gives its parts back one by one, and hands it back at the end.

    The steps are defined by a subclass: steps() with the texts, ORDER, and the hooks setup(),
    enter(), handle_key() and tick(). This class does everything they have in common: the card,
    locking the keys and the mouse, moving from step to step, leaving early and giving it all back.
    """

    STEP_COUNT = 0  # numbered steps (without the welcome and the end)
    ORDER = []
    CONTINUE = set()  # steps that Enter or the card's button move on from
    TAB_STEPS = []  # steps that explain the side panel's tabs, in tab order
    HIDE_PANEL = True  # start with the side panel closed
    MENU_PATH = "Help → Tutorial"
    lang = "en"  # the advanced tutorial is in English only

    def t(self, key, **values):
        """A text of the tutorial in its language (tutorial_text.py)."""
        return text(self.lang, key, **values)

    def localise(self, content):
        """The parts every card has, in the tutorial's language."""
        content.setdefault("leave_text", self.t("leave_button"))
        content.setdefault("continue_text", self.t("continue"))
        content.setdefault("press_text", self.t("press"))
        content["rtl"] = self.lang in RIGHT_TO_LEFT
        content["eyebrow_case"] = {"ka": "as_is", "ar": "as_is", "tr": "turkish"}.get(self.lang, "upper")
        return content

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.scene = window.scene
        self.active = False
        self.card = TutorialCard(window, self.on_continue, self.ask_leave)
        self.card.on_second = self.on_second
        self.timer = QTimer(self)
        self.timer.setInterval(40)
        self.timer.timeout.connect(self._tick)
        self.step = None
        self.confirming = False
        self.allow = set()  # what the user may do right now: "fly", "rotate", "pan", "panel", "tabs"
        self.unlocked = set()  # mouse and keys stay allowed once their step is done
        self.clickable = []  # widgets of the side panel that may be used in this step
        self.scrollable = []  # parts of the side panel that may be scrolled (not clicked) in this step
        self._busy = False  # an animation or calculation is running: ignore the keys meanwhile
        self._leaving = None
        self._mouse_down = False
        self._camera = None
        self.used = set()
        self.held = set()  # movement keys that are down right now
        self.ping = None
        self.finished_callback = None

    # Hooks for the subclasses

    def setup(self):
        """Load the tutorial's data once everything is locked."""

    def enter(self, name):
        """A step starts (after its card is shown)."""

    def handle_key(self, step, key, command, event):
        """True: the key was used, False: let it through, None: not for this step (it stays locked)."""
        return None

    def tick(self, step, before, view):
        """Called 25 times a second: check whether the step is done."""

    def card_content(self, name):
        """What the card shows for a step (a subclass can adjust it to the situation)."""
        return dict(self.steps()[name])

    def panel_toggled(self):
        """Space opened or closed the side panel."""

    def key_while_busy(self, step, key):
        """A key pressed while an animation runs (it is not used, unless a subclass remembers it)."""

    def after_finish(self, completed):
        """Everything is unlocked again: what to show now."""

    # Start and end

    def start(self):
        from viewer.scene import NAVIGATION_MODES

        window = self.window
        self.active = True
        window.cancel_tool()
        self.saved = {
            "dock": window.dock.isVisible(),
            "status": window.statusBar().isVisible(),
            "minimap": self.scene.minimap is not None,
            "axes": window.settings.view.show_axes,
            "icp": window.sidebar.icp_method.currentIndex(),
            "page": window.sidebar.pages.currentIndex(),
            "menus": [(item, item.isEnabled()) for item in window.menuBar().actions()],
        }
        window._autosave_timer.stop()
        window.dock.setVisible(not self.HIDE_PANEL)
        window.statusBar().hide()
        if self.saved["minimap"]:
            self.scene.set_minimap(False)
        if self.saved["axes"]:
            self.scene.set_axes_visible(False)
        for item, _ in self.saved["menus"]:
            item.setEnabled(False)
        window.set_navigation(NAVIGATION_MODES[0])
        self.setup()
        sounds.prepare()
        QApplication.instance().installEventFilter(self)
        self.timer.start()
        QTimer.singleShot(120, lambda: self.active and self.go(self.ORDER[0]))  # once the view has its new size

    def finish(self, completed):
        """Give everything back."""
        if not self.active:
            return
        window = self.window
        self.active = False
        self.timer.stop()
        if self.ping is not None:
            self.ping.finish()
        QApplication.instance().removeEventFilter(self)
        self.card.hide()
        self.card.deleteLater()
        window.cancel_tool()
        for item, enabled in self.saved["menus"]:
            item.setEnabled(enabled)
        window.statusBar().setVisible(self.saved["status"])
        if self.saved["axes"]:
            self.scene.set_axes_visible(True)
        if self.saved["minimap"] != (self.scene.minimap is not None):
            self.scene.set_minimap(self.saved["minimap"])
        window.sidebar.icp_method.blockSignals(True)
        window.sidebar.icp_method.setCurrentIndex(self.saved["icp"])
        window.sidebar.icp_method.blockSignals(False)
        for button in window.sidebar.switch.buttons:
            button.setStyleSheet("")
        window.sidebar.show_page(0)
        window.restart_autosave()
        self.after_finish(completed)
        if self.finished_callback is not None:
            self.finished_callback(completed)
        window.tutorial = None

    # Steps

    def steps(self):
        return {}

    def go(self, name):
        self.step = name
        self._leaving = None  # set by advance(), so a step can only be left once
        self.confirming = False
        self.used = set()
        self._busy = False
        self._camera = self.scene.current_view()
        self.travel = 0.0
        self.clickable = []
        self.scrollable = []
        content = self.card_content(name)
        number = content.get("number")
        if number:
            content["eyebrow"] = f"{self.t('step', n=number, total=self.STEP_COUNT)}  ·  {content['eyebrow']}"
        self.card.progress = self.ORDER.index(name) / (len(self.ORDER) - 1)
        self.card.show_step(self.localise(content))
        if name == self.ORDER[-1]:
            sounds.play("complete")
        self.allow = set(self.unlocked)
        if name in self.TAB_STEPS:
            self.allow |= {"tabs"}
            self._show_tab(self.TAB_STEPS.index(name))
        self.enter(name)

    def advance(self, delay=0, to=None, sound="done"):
        """Celebrate briefly, then go to the next step (only once, however often this is called)."""
        current = self.step
        if self._leaving == current:
            return
        self._leaving = current
        following = to or self.ORDER[self.ORDER.index(current) + 1]
        self._busy = True
        if delay:
            self.card.celebrate(sound=sound)
            QTimer.singleShot(delay, lambda: self.active and self.step == current and self.go(following))
        else:
            self.go(following)

    def on_continue(self):
        if self.confirming or self._busy:
            return
        if self.step == self.ORDER[-1]:
            self.finish(completed=True)
        elif self.step in self.CONTINUE or self.step in self.TAB_STEPS:
            self.advance()

    SECOND_KEY = None  # key for the last card's second button

    def on_second(self):
        """The card's second button (only shown where a step offers one)."""

    # Leaving early

    def ask_leave(self):
        if self.step == self.ORDER[-1]:
            self.finish(completed=True)
            return
        self.confirming = True
        self.card.show_step(self.localise(dict(
            position=self.card.position, eyebrow=self.t("leave_eyebrow"), heading=self.t("leave_heading"),
            body=self.t("leave_body", menu=self.MENU_PATH),
            keys=[("Enter", "enter"), (self.t("leave_key"), None), ("Esc", "esc"), (self.t("stay_key"), None)],
            leave=False)))

    def stay(self):
        self.confirming = False
        self.go(self.step)

    # Input

    def eventFilter(self, obj, event):
        if not self.active:
            return False
        modal = QApplication.activeModalWidget()
        if modal is not None and modal is not self.window:
            return False  # a dialog the tutorial opened (command palette, ...) works normally
        if QApplication.activePopupWidget() is not None:
            return False  # the language list on the first card
        kind = event.type()
        if kind in (QEvent.ShortcutOverride, QEvent.KeyPress) and event.key() == Qt.Key_Q \
                and event.modifiers() & Qt.ControlModifier:
            return False  # quitting the app always works
        if kind == QEvent.ShortcutOverride:
            event.accept()  # no menu shortcut fires during the tutorial, the keys come here instead
            return True
        if kind == QEvent.KeyPress:
            return self._key(event)
        if kind == QEvent.KeyRelease:
            if not event.isAutoRepeat():
                self.held.discard(event.key())
            if event.key() == Qt.Key_Shift:
                self.card.mark("shift", "done" if "shift" in self.used else "idle")
            return False  # releases always go through, so held movement keys stop
        if kind in (QEvent.Move, QEvent.Resize) and obj in (self.window, self.window.centralWidget()):
            QTimer.singleShot(0, self.card.place)
            return False
        if kind in (QEvent.DragEnter, QEvent.Drop):
            return True  # no dropped files during the tutorial
        if kind == QEvent.Wheel:
            return not self._wheel_allowed(obj)
        if obj is self.scene.widget and kind in MOUSE_EVENTS:
            return self._mouse(event)
        if kind in (QEvent.MouseButtonPress, QEvent.MouseButtonDblClick) and isinstance(obj, QWidget):
            if obj.window() is self.window and obj is not self.window:
                return not self._allowed_click(obj)
        return False

    def _wheel_allowed(self, widget):
        """Zooming stays off, but lists and pages that may be used can scroll."""
        if not isinstance(widget, QWidget):
            return False
        return self._in_clickable(widget) or any(widget is area or area.isAncestorOf(widget)
                                                 for area in self.scrollable)

    def _in_clickable(self, widget):
        return any(widget is allowed or allowed.isAncestorOf(widget) for allowed in self.clickable)

    def _allowed_click(self, widget):
        """Outside the 3D view only what the current step uses can be clicked."""
        if self._busy or self.confirming:
            return False
        if "tabs" in self.allow:
            for index, button in enumerate(self.window.sidebar.switch.buttons):
                if widget is button:
                    QTimer.singleShot(0, lambda i=index: self._jump_to_tab(i))
                    return True
        return self._in_clickable(widget)

    def _jump_to_tab(self, index):
        if self.active and self.step in self.TAB_STEPS and index < len(self.TAB_STEPS):
            self.go(self.TAB_STEPS[index])

    def _mouse(self, event):
        kind = event.type()
        if kind == QEvent.MouseButtonPress:
            if not self.allow & {"rotate", "pan", "click"} or self._busy:
                return True
            self._mouse_down = True
            self.card.mark("drag", "pressed")
            return False
        if kind == QEvent.MouseButtonRelease:
            was_down = self._mouse_down
            self._mouse_down = False
            if "drag" in self.card.chips and self.step in ("rotate", "pan"):
                self.card.mark("drag", "idle")
            return not was_down
        if kind == QEvent.MouseMove and event.buttons() != Qt.NoButton:
            if not self._mouse_down:
                return True
            if event.modifiers() & Qt.ShiftModifier and "pan" not in self.allow:
                return True  # sliding comes in its own step
            if not self.allow & {"rotate", "pan"} and self.window._pick is None:
                return True  # clicks only: no turning the view yet
        return False

    def _key(self, event):
        key = event.key()
        modifiers = event.modifiers()
        command = bool(modifiers & Qt.ControlModifier)
        if event.isAutoRepeat():
            return not ("fly" in self.allow and key in FLY_KEYS)
        if key == Qt.Key_Escape:
            if self._busy and not self.confirming:
                return True  # wait for the animation or calculation to finish
            if self.confirming:
                self.stay()
            elif self.window._pick is not None:
                self.window.cancel_tool()
            else:
                self.ask_leave()
            return True
        if self.confirming:
            if key in ENTER_KEYS:
                self.finish(completed=False)
            return True
        if self._busy:
            self.key_while_busy(self.step, key)
            return True
        step = self.step

        if key in ENTER_KEYS:
            self.on_continue()
            return True
        if key == self.SECOND_KEY and step == self.ORDER[-1] and not command:
            self.on_second()  # the last card's second button (before the fly keys, A is one of them)
            return True
        if key == Qt.Key_Shift:
            if "pan" in self.allow or "fly" in self.allow:
                self.used.add("shift")
                self.card.mark("shift", "pressed")
            return False
        if key in FLY_KEYS and "fly" in self.allow and not command:
            self.held.add(key)
            letter = FLY_KEYS[key]
            if step == "fly":
                self.used.add(letter)
                self.card.mark(letter, "done")
            return False  # the movement itself is done by the fly controller
        if key == Qt.Key_Space and "panel" in self.allow:
            self.window.toggle_settings_panel()
            self.panel_toggled()
            if step == "panel" and self.window.dock.isVisible():
                self.card.mark("space", "done")
                self.allow.discard("panel")
                self.advance(delay=500)
            return True
        handled = self.handle_key(step, key, command, event)
        if handled is not None:
            return handled
        if key in (Qt.Key_Control, Qt.Key_Meta):
            if "command" in self.card.chips:
                self.card.mark("command", "pressed")
            return True
        return True  # everything else is still locked

    def _reveal(self, name, turn, then):
        self._busy = True
        color = self.window.colors[name]

        def done():
            self.ping = None
            self.window.set_visible(name, True)
            QTimer.singleShot(250, then)

        self.ping = PingReveal(self.scene, name, color, turn=turn, on_done=done)
        self.ping.start()
        sounds.play("ping")

    def _show_tab(self, index, highlight=True):
        sidebar = self.window.sidebar
        sidebar.show_page(index)
        for i, button in enumerate(sidebar.switch.buttons):
            button.setStyleSheet(f"#segmentButton {{ border: 1px solid {ACCENT}; }}" if highlight and i == index else "")

    # Watching what happens

    def _tick(self):
        if not self.active or self.confirming:
            return
        view = self.scene.current_view()
        before, self._camera = self._camera, view
        if before is None:
            return
        self.tick(self.step, before, view)

    def watch_turning(self, before, view, degrees, then):
        """Progress of a "turn the view" task: True when done."""
        if self._mouse_down:
            self.travel += angle_between(direction(before), direction(view))
        self.card.set_task(self.travel / degrees)
        return self.travel >= degrees


class Tutorial(TutorialBase):
    """The first tutorial: the basics on a container that fell to the seafloor."""

    STEP_COUNT = 12
    CONTINUE = {"scan_a", "difference", "aligned", "found"}
    TAB_STEPS = ["tab_settings", "tab_areas", "tab_guide", "tab_history"]

    def __init__(self, window):
        from viewer import prefs

        super().__init__(window)
        chosen = prefs.get("tutorial_language")
        self.lang = chosen if chosen in LANGUAGE_CODES else "en"  # chosen on the first card, remembered

    def setup(self):
        from viewer.pipeline import build_inspections
        from viewer.settings import DataSettings

        window = self.window
        if window.series is not None:
            window.leave_series()
        method = window.sidebar.icp_method.findData("point-to-plane")
        window.sidebar.icp_method.blockSignals(True)
        window.sidebar.icp_method.setCurrentIndex(method)
        window.sidebar.icp_method.blockSignals(False)

        # The tutorial scan: no "true change" highlight, it has to be found
        data = DataSettings(scene=TUTORIAL_SCENE, n_points=40_000, rotation_deg=(1.5, -1.0, 6.0),
                            translation=(1.3, -0.9, 0.3))
        inspections = build_inspections(data)
        inspections.truth = {}
        inspections.title = "Tutorial: container on the seafloor"
        window.loaded_files = None
        window._show_inspections(inspections, reset_camera=False)
        for name in window.clouds:
            window.set_visible(name, False)
        self.scene.look_from("Iso", animate=False)
        self.scene.plotter.camera.Zoom(1.15)
        self.scene.plotter.render()
        self.home = self.scene.current_view()

    def after_finish(self, completed):
        from viewer import prefs

        if completed:
            prefs.set("tutorial_done", True)
            self.window.dock.show()  # they know Space now
        else:
            self.window.dock.setVisible(self.saved["dock"])
        if not getattr(self, "to_advanced", False):  # the advanced tutorial brings its own scene
            self.window.open_default_scene()

    SECOND_KEY = Qt.Key_A  # A: the advanced tutorial

    def on_second(self):
        if self.confirming:
            return
        if self.step == "end":
            self.go_advanced()
        elif self.step == "welcome":
            self.choose_language()

    def choose_language(self):
        """The first card's language button: a list of the languages, the card changes at once."""
        from PySide6.QtWidgets import QMenu

        from viewer import prefs
        from viewer.tutorial_text import LANGUAGES

        menu = QMenu(self.card)
        for code, name in LANGUAGES:
            action = menu.addAction(name)
            action.setCheckable(True)
            action.setChecked(code == self.lang)
            action.setData(code)
        def picked(action):
            if not self.active or self.step != "welcome" or action.data() == self.lang:
                return
            self.lang = action.data()
            prefs.set("tutorial_language", self.lang)
            QTimer.singleShot(0, lambda: self.active and self.step == "welcome" and self.go("welcome"))

        menu.triggered.connect(picked)
        button = self.card.second
        menu.exec(button.mapToGlobal(QPoint(0, button.height() + 4)))

    def go_advanced(self):
        """Last card: straight on with the advanced tutorial instead of exploring."""
        window = self.window
        self.to_advanced = True
        self.finish(completed=True)
        window.history.clear()  # nothing from the tutorial's practice scene is worth saving
        QTimer.singleShot(250, lambda: window.start_tutorial(advanced=True))

    def steps(self):
        t = self.t
        aligned = getattr(self, "fit_text", "")
        found = getattr(self, "found_text", "")
        tab = lambda i: t("tab_eyebrow", i=i)  # noqa: E731
        return {
            "welcome": dict(
                big=True, position="center", eyebrow=t("welcome_eyebrow"), heading=t("welcome_heading"),
                body=body(t("welcome_1"), t("welcome_2")),
                keys=[("1", "1"), (t("welcome_key"), None)], press_label=True,
                second=f"🌐  {language_name(self.lang)}"),
            "scan_a": dict(
                number=1, eyebrow=t("scan_a_eyebrow"), heading=t("scan_a_heading"),
                body=body(t("scan_a_1"), t("scan_a_2")), button=t("continue")),
            "rotate": dict(
                number=2, eyebrow=t("look_eyebrow"), heading=t("rotate_heading"), body=t("rotate_body"),
                keys=[(t("drag"), "drag"), (t("with_mouse"), None)]),
            "pan": dict(
                number=3, eyebrow=t("look_eyebrow"), heading=t("pan_heading"), body=t("pan_body"),
                keys=[("Shift", "shift"), ("+", None), (t("drag"), "drag")]),
            "fly": dict(
                number=4, eyebrow=t("move_eyebrow"), heading=t("fly_heading"), body=t("fly_body"),
                keys=[(letter, letter) for letter in "WASDQE"]),
            "reset": dict(
                number=5, eyebrow=t("move_eyebrow"), heading=t("reset_heading"), body=t("reset_body"),
                keys=[("R", "R"), (t("reset_key"), None)]),
            "scan_b": dict(
                number=6, eyebrow=t("scan_b_eyebrow"), heading=t("scan_b_heading"), body=t("scan_b_body"),
                keys=[("2", "2"), (t("scan_b_key"), None)]),
            "difference": dict(
                number=7, eyebrow=t("scan_b_eyebrow"), heading=t("difference_heading"),
                body=body(t("difference_1"), t("difference_2")), button=t("continue")),
            "toggle": dict(
                number=8, eyebrow=t("compare_eyebrow"), heading=t("toggle_heading"), body=t("toggle_body"),
                keys=[("1", "1"), ("2", "2")]),
            "align": dict(
                number=9, eyebrow=t("align_eyebrow"), heading=t("align_heading"),
                body=t("align_body", command=COMMAND), keys=[(COMMAND, "command"), ("+", None), ("L", "L")]),
            "aligned": dict(
                number=9, eyebrow=t("align_eyebrow"), heading=t("aligned_heading"), body=aligned,
                button=t("continue")),
            "detect": dict(
                number=10, eyebrow=t("find_eyebrow"), heading=t("detect_heading"),
                body=t("detect_body", command=COMMAND), keys=[(COMMAND, "command"), ("+", None), ("D", "D")]),
            "found": dict(
                number=10, eyebrow=t("find_eyebrow"), heading=t("found_heading"), body=found,
                button=t("continue")),
            "panel": dict(
                number=11, eyebrow=t("panel_eyebrow"), heading=t("panel_heading"), body=t("panel_body"),
                keys=[("Space", "space")]),
            "tab_settings": dict(
                number=12, eyebrow=tab(1), heading="Settings", body=t("tab_settings"), button=t("next_tab")),
            "tab_areas": dict(
                number=12, eyebrow=tab(2), heading="Areas", body=t("tab_areas"), button=t("next_tab")),
            "tab_guide": dict(
                number=12, eyebrow=tab(3), heading="Guide", body=t("tab_guide"), button=t("next_tab")),
            "tab_history": dict(
                number=12, eyebrow=tab(4), heading="History", body=t("tab_history", command=COMMAND),
                button=t("continue")),
            "end": dict(
                big=True, position="center", eyebrow=t("end_eyebrow"), heading=t("end_heading"),
                body=body(t("end_1"), t("end_2"), t("end_3")),
                button=t("end_button"), second=t("end_second"), leave=False),
        }

    ORDER = ["welcome", "scan_a", "rotate", "pan", "fly", "reset", "scan_b", "difference", "toggle", "align",
             "aligned", "detect", "found", "panel", "tab_settings", "tab_areas", "tab_guide", "tab_history", "end"]

    def enter(self, name):
        self.allow |= {"rotate": {"rotate"}, "pan": {"rotate", "pan"}, "fly": {"fly"},
                       "panel": {"panel"}}.get(name, set())
        if name in ("rotate", "pan", "fly"):
            self.card.set_task(0.0)

    def handle_key(self, step, key, command, event):
        if key == Qt.Key_1 and step == "welcome":
            self.card.mark("1", "done")
            self.card._fade_to(0.0, 450)
            self._reveal("Scan A", turn=24.0, then=lambda: self.advance())
            return True
        if key == Qt.Key_2 and step == "scan_b":
            self.card.mark("2", "done")
            self._reveal("Scan B", turn=0.0, then=lambda: self.advance())
            return True
        if key in (Qt.Key_1, Qt.Key_2) and step == "toggle":
            name = "Scan A" if key == Qt.Key_1 else "Scan B"
            self.window.set_visible(name, not self.scene.is_visible(name))
            label = "1" if key == Qt.Key_1 else "2"
            self.used.add(label)
            self.card.mark(label, "done")
            self._check_toggle()
            return True
        if key == Qt.Key_R and step == "reset":
            self.card.mark("R", "done")
            self.scene.go_to_view(self.home)
            self.advance(delay=1100)
            return True
        if key == Qt.Key_L and command and step == "align":
            self.card.mark("command", "done")
            self.card.mark("L", "done")
            self._busy = True
            sounds.play("whoosh")
            self.window.align()
            return True
        if key == Qt.Key_D and command and step == "detect":
            self.card.mark("command", "done")
            self.card.mark("D", "done")
            self._busy = True
            self.window.detect_changes()
            return True
        return None

    def _check_toggle(self):
        both_used = {"1", "2"} <= self.used
        both_on = all(self.scene.is_visible(name) for name in self.window.clouds)
        if both_used and both_on:
            self.card.set_hint("")
            self.advance(delay=700)
        elif both_used:
            self.card.set_hint(self.t("toggle_hint"))

    def tick(self, step, before, view):
        if step == "rotate" and not self._busy:
            if self.watch_turning(before, view, 100.0, None):
                self.unlocked.add("rotate")
                self.advance(delay=700)
        elif step == "pan" and not self._busy:
            moved = np.linalg.norm(np.subtract(view["focal_point"], before["focal_point"]))
            if self._mouse_down and angle_between(direction(before), direction(view)) < 0.4:
                self.travel += moved
            self.card.set_task(self.travel / 6.0)
            if self.travel >= 6.0:
                self.unlocked.add("pan")
                self.advance(delay=700)
        elif step == "fly" and not self._busy:
            if self.held and not self._mouse_down:
                self.travel += np.linalg.norm(np.subtract(view["position"], before["position"]))
            letters = len(self.used & set(FLY_KEYS.values()))
            self.card.set_task(min(letters / 4.0, self.travel / 8.0))
            if letters >= 4 and self.travel >= 8.0:
                self.unlocked.add("fly")
                self.advance(delay=700)
        elif step == "align" and self._busy and self.window.is_aligned():
            steps = self.window.align_steps
            moved = np.linalg.norm(np.asarray(steps[-1].transformation)[:3, 3])
            self.fit_text = body(
                self.t("aligned_1", moved=f"{moved:.1f}", steps=len(steps) - 1,
                       rmse=f"{steps[-1].inlier_rmse * 100:.0f}"),
                self.t("aligned_2"))
            self.advance(delay=900)
        elif step == "detect" and self._busy and self.window.change_result is not None:
            result = self.window.change_result
            if result.areas:
                area = max(result.areas, key=lambda a: a.n_points)
                volume = getattr(area, "volume", None)
                size = (self.t("found_size", volume=f"{volume:.0f}") if volume
                        else self.t("found_size_unknown"))
                self.found_text = body(self.t("found_1", size=size), self.t("found_2"))
                margin = np.array([7.0, 7.0, 2.0])
                lift = np.array([0.0, 0.0, 4.0])  # look a little lower, so the container sits above the card
                self.scene.focus_on(np.asarray(area.low) - margin - lift, np.asarray(area.high) + margin)
            else:
                self.found_text = self.t("found_nothing")
            self.advance(delay=900, sound="found" if result.areas else "done")


def direction(view):
    vector = np.subtract(view["focal_point"], view["position"])
    return vector / (np.linalg.norm(vector) or 1.0)


def angle_between(a, b):
    return math.degrees(math.acos(float(np.clip(np.dot(a, b), -1.0, 1.0))))
