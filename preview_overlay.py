from PyQt5.QtWidgets import QWidget, QApplication, QLabel
from PyQt5.QtCore import Qt, QTimer, QPropertyAnimation, QRect, pyqtSignal
from PyQt5.QtGui import QPainter, QColor, QPen, QFont


class PreviewOverlay(QWidget):
    """Transparent overlay showing recording area border with countdown."""
    
    countdown_finished = pyqtSignal()

    def __init__(self, region: dict = None):
        super().__init__()
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool |
            Qt.WindowTransparentForInput
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        
        self._region = region
        self._countdown = 0
        self._dash_offset = 0
        self._recording = False
        
        # Animation timer for marching ants border
        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._animate)
        
        # Countdown timer
        self._countdown_timer = QTimer(self)
        self._countdown_timer.timeout.connect(self._tick_countdown)

    def show_countdown(self, seconds: int = 3):
        """Show overlay with countdown before recording."""
        self._countdown = seconds
        self._recording = False
        self._position_overlay()
        self.show()
        self._anim_timer.start(50)
        self._countdown_timer.start(1000)
        self.update()

    def show_recording(self):
        """Show border during recording (no countdown)."""
        self._countdown = 0
        self._recording = True
        self._position_overlay()
        self.show()
        self._anim_timer.start(50)
        self.update()

    def hide_overlay(self):
        self._anim_timer.stop()
        self._countdown_timer.stop()
        self.hide()

    def _position_overlay(self):
        if self._region:
            # Expand slightly to show border around region
            margin = 4
            self.setGeometry(
                self._region["left"] - margin,
                self._region["top"] - margin,
                self._region["width"] + margin * 2,
                self._region["height"] + margin * 2
            )
        else:
            # Full primary screen
            screen = QApplication.primaryScreen().geometry()
            self.setGeometry(screen)

    def _animate(self):
        self._dash_offset = (self._dash_offset + 1) % 16
        self.update()

    def _tick_countdown(self):
        self._countdown -= 1
        if self._countdown <= 0:
            self._countdown_timer.stop()
            self._recording = True
            self.countdown_finished.emit()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Border rect (inside the margin)
        margin = 4
        border_rect = self.rect().adjusted(margin, margin, -margin, -margin)
        
        # Marching ants border
        if self._recording:
            pen = QPen(QColor(255, 50, 50), 3, Qt.DashLine)
        else:
            pen = QPen(QColor(255, 200, 0), 3, Qt.DashLine)
        
        pen.setDashOffset(self._dash_offset)
        painter.setPen(pen)
        painter.drawRect(border_rect)
        
        # Corner markers
        corner_size = 20
        corner_pen = QPen(QColor(255, 255, 255), 3)
        painter.setPen(corner_pen)
        
        corners = [
            (border_rect.topLeft(), (1, 0), (0, 1)),
            (border_rect.topRight(), (-1, 0), (0, 1)),
            (border_rect.bottomLeft(), (1, 0), (0, -1)),
            (border_rect.bottomRight(), (-1, 0), (0, -1)),
        ]
        
        for point, h_dir, v_dir in corners:
            painter.drawLine(
                point.x(), point.y(),
                point.x() + corner_size * h_dir[0], point.y()
            )
            painter.drawLine(
                point.x(), point.y(),
                point.x(), point.y() + corner_size * v_dir[1]
            )
        
        # Countdown number
        if self._countdown > 0:
            center = border_rect.center()
            
            # Background circle
            circle_radius = 50
            painter.setBrush(QColor(0, 0, 0, 180))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(center, circle_radius, circle_radius)
            
            # Number
            font = QFont("Segoe UI", 48, QFont.Bold)
            painter.setFont(font)
            painter.setPen(QColor(255, 200, 0))
            
            text = str(self._countdown)
            fm = painter.fontMetrics()
            text_rect = fm.boundingRect(text)
            painter.drawText(
                center.x() - text_rect.width() // 2,
                center.y() + text_rect.height() // 3,
                text
            )
        
        # REC indicator during recording
        if self._recording:
            rec_x, rec_y = margin + 12, margin + 24
            
            # Pulsing red dot
            pulse = (self._dash_offset % 16) / 16.0
            dot_radius = int(6 + pulse * 2)
            painter.setBrush(QColor(255, 50, 50))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(rec_x, rec_y - 8, dot_radius * 2, dot_radius * 2)
            
            # REC text
            font = QFont("Segoe UI", 11, QFont.Bold)
            painter.setFont(font)
            painter.setPen(QColor(255, 255, 255))
            painter.drawText(rec_x + 20, rec_y + 4, "REC")
