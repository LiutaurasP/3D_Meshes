"""Small notifications that fade in at the bottom of the window and disappear by themselves."""

from PySide6.QtCore import QEasingCurve, QEvent, QPoint, QPropertyAnimation, QRect, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from viewer.style import ACCENT, CARD, CARD_RADIUS, DANGER, SIZE_BODY, SMOOTHING, SUCCESS, TEXT, TEXT_DIM, WARNING

KIND_COLORS = {"info": ACCENT, "success": SUCCESS, "warning": WARNING, "error": DANGER}
MARGIN = 16  # space kept free between the card and the 3D view's edges
BOTTOM = 24  # above the status bar
MAX_WIDTH = 640  # longer messages wrap onto more lines
MAX_TITLE = 70  # longer titles and details (file names, errors) are cut with "…"
MAX_DETAIL = 140
MIN_VIEW = 260  # a narrower 3D view is too small to hold a message


class Toast(QWidget):
    """A floating notification above the main window.

    It is its own small frameless window (not a child of the 3D view),
    because the OpenGL view would draw over normal child widgets.
    """

    def __init__(self, parent):
        super().__init__(parent, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.owner = parent

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.body = QLabel()
        self.body.setTextFormat(Qt.RichText)
        layout.addWidget(self.body)

        self.fade = QPropertyAnimation(self, b"windowOpacity", self)
        self.fade.setEasingCurve(QEasingCurve.OutCubic)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self._fade_out)
        parent.installEventFilter(self)  # follow the window when it moves or changes size

    def show_message(self, text, detail="", kind="info", seconds=3.5):
        text, detail = shorten(str(text), MAX_TITLE), shorten(str(detail or ""), MAX_DETAIL)
        color = KIND_COLORS.get(kind, ACCENT)
        detail_html = f"<br><span style='color:{TEXT_DIM}'>{detail}</span>" if detail else ""
        self.body.setText(f"<span style='color:{TEXT}; font-weight:600'>{text}</span>{detail_html}")
        self.body.setStyleSheet(f"background: transparent; padding: 11px 18px; font-size: {SIZE_BODY}px;")
        self.color = QColor(color)
        self._place()
        self.fade.stop()
        self.setWindowOpacity(0.0)
        self.show()
        self.raise_()
        self.fade.setDuration(180)
        self.fade.setStartValue(0.0)
        self.fade.setEndValue(0.97)
        self.fade.start()
        self.timer.start(int(seconds * 1000))

    def paintEvent(self, event):
        """A squircle card with a thin border in the colour of the message."""
        from viewer.shapes import squircle

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        border = QColor(getattr(self, "color", QColor(ACCENT)))
        border.setAlphaF(0.75)
        painter.setPen(QPen(border, 1.0))
        painter.setBrush(QColor(CARD))
        painter.drawPath(squircle(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), CARD_RADIUS, SMOOTHING))

    def eventFilter(self, obj, event):
        if obj is self.owner and event.type() in (QEvent.Move, QEvent.Resize) and self.isVisible():
            QTimer.singleShot(0, self._place)  # once the 3D view has its new size
        return False

    def _place(self):
        """Bottom centre of the 3D view, just above the status bar, always inside the view.

        A long message wraps onto more lines instead of growing wider than the view, and the card
        never reaches past the view's edges (or the screen's), however small the window or the
        display setting is.
        """
        view = self.owner.centralWidget()
        if view.width() < MIN_VIEW:  # the panels leave hardly any 3D view: use the whole window
            view = self.owner
        area = QRect(view.mapToGlobal(QPoint(0, 0)), view.size())
        screen = view.screen()
        if screen is not None:
            visible = area.intersected(screen.availableGeometry())
            if not visible.isEmpty():
                area = visible
        area = area.adjusted(MARGIN, MARGIN, -MARGIN, -BOTTOM)
        max_width = max(1, min(area.width(), MAX_WIDTH))
        self.body.setWordWrap(False)
        width = min(self.body.sizeHint().width(), max_width)
        self.body.setWordWrap(True)
        height = self.body.heightForWidth(width)
        if height <= 0:
            height = self.body.sizeHint().height()
        height = max(1, min(height, area.height()))
        self.setFixedSize(width, height)
        x = area.left() + (area.width() - width) // 2
        y = area.bottom() + 1 - height
        self.move(max(area.left(), x), max(area.top(), y))

    def _fade_out(self):
        self.fade.stop()
        self.fade.setDuration(400)
        self.fade.setStartValue(self.windowOpacity())
        self.fade.setEndValue(0.0)
        self.fade.finished.connect(self._hide_once)
        self.fade.start()

    def _hide_once(self):
        self.fade.finished.disconnect(self._hide_once)
        if self.windowOpacity() == 0.0:
            self.hide()


def shorten(text, limit):
    """Plain text cut after a whole word with "…" when it is longer than limit (rich text stays as it is)."""
    if len(text) <= limit or "<" in text:
        return text
    cut = text[:limit - 1]
    if " " in cut[limit // 2:]:
        cut = cut[:cut.rindex(" ")]
    return cut.rstrip(" ·,.:;") + "…"
