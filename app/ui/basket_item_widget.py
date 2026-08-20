from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QApplication
)
from PySide6.QtCore import Signal, Qt, QMimeData, QUrl
from PySide6.QtGui import QDrag


class BasketItemWidget(QFrame):
    removeRequested = Signal(str)
    dragFinished = Signal(str, bool)

    def __init__(self, basket_item, parent=None):
        super().__init__(parent)
        self.item = basket_item
        self._drag_start_position = None
        self.setMouseTracking(True)

        self.setStyleSheet("""
            BasketItemWidget {
                border: 1px solid #ddd;
                border-radius: 6px;
                padding: 8px;
                background-color: #f9f9f9;
            }
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)

        icon_text = "📁" if basket_item.type == "folder" else "📄"
        icon_label = QLabel(icon_text)
        icon_label.setStyleSheet("font-size: 18px; border: none;")
        icon_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        layout.addWidget(icon_label)

        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)

        name_label = QLabel(basket_item.name)
        name_label.setStyleSheet("font-weight: bold; border: none;")
        name_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)

        path_label = QLabel(basket_item.path)
        path_label.setStyleSheet("color: #666; font-size: 11px; border: none;")
        path_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)

        info_layout.addWidget(name_label)
        info_layout.addWidget(path_label)
        layout.addLayout(info_layout, 1)

        self.remove_btn = QPushButton("X")
        self.remove_btn.setFixedSize(24, 24)
        self.remove_btn.setStyleSheet("""
            QPushButton {
                border: none;
                color: #999;
                font-weight: bold;
            }
            QPushButton:hover {
                color: #ff0000;
            }
        """)
        self.remove_btn.clicked.connect(self._on_remove_clicked)
        layout.addWidget(self.remove_btn)

    def _on_remove_clicked(self):
        self.removeRequested.emit(self.item.id)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_start_position = event.position().toPoint()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_start_position is not None:
            current_position = event.position().toPoint()
            distance = (current_position - self._drag_start_position).manhattanLength()

            if distance >= QApplication.startDragDistance():
                self._start_drag()
                self._drag_start_position = None
                event.accept()
                return

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_start_position = None
        super().mouseReleaseEvent(event)

    def _start_drag(self):
        mime_data = QMimeData()
        mime_data.setUrls([QUrl.fromLocalFile(self.item.path)])

        drag = QDrag(self)
        drag.setMimeData(mime_data)
        drag.setPixmap(self.grab())

        if self._drag_start_position is not None:
            drag.setHotSpot(self._drag_start_position)

        try:
            result = drag.exec(Qt.CopyAction, Qt.CopyAction)
        except AttributeError:
            result = drag.exec_(Qt.CopyAction, Qt.CopyAction)

        success = result != Qt.IgnoreAction
        self.dragFinished.emit(self.item.id, success)
