from datetime import datetime

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog, QFrame, QLabel, QScrollArea, QVBoxLayout, QWidget,
)

from app.ap import dtap_client


class _Loader(QThread):
    loaded = Signal(list)
    failed = Signal(str)

    def run(self):
        try:
            raw = dtap_client.fetch_announcements()
            items = []
            for data in raw.values():
                if not isinstance(data, dict):
                    continue
                images = []
                for url in dtap_client.as_list(data.get("images")):
                    try:
                        images.append(dtap_client.fetch_image_bytes(url))
                    except Exception as exc:
                        print(f"[DTAP] image download failed: {url} -> {exc}")
                        images.append(None)
                items.append({
                    "header": str(data.get("header", "(no header)")),
                    "body": str(data.get("body", "")),
                    "links": dtap_client.as_list(data.get("links")),
                    "created_at": dtap_client.parse_created_at(data.get("created_at")),
                    "images": images,
                })
            items.sort(key=lambda a: a["created_at"] or datetime.min, reverse=True)
            self.loaded.emit(items)
        except Exception as exc:
            self.failed.emit(str(exc))


class InboxDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("INBOX")
        self.resize(480, 560)

        layout = QVBoxLayout(self)
        self.status_label = QLabel("Loading announcements...")
        layout.addWidget(self.status_label)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.container = QWidget()
        self.cards_layout = QVBoxLayout(self.container)
        self.cards_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll.setWidget(self.container)
        layout.addWidget(self.scroll, 1)

        self._loader = _Loader(self)
        self._loader.loaded.connect(self._show_announcements)
        self._loader.failed.connect(self._show_error)
        self._loader.start()

    def closeEvent(self, event):
        if self._loader.isRunning():
            self._loader.wait(7000)  # never destroy a running QThread
        event.accept()

    def _show_error(self, message):
        self.status_label.setText("Unable to load announcements.")

    def _show_announcements(self, items):
        if not items:
            self.status_label.setText("No announcements.")
            return
        self.status_label.setText(f"{len(items)} announcement(s)")
        for item in items:
            self.cards_layout.addWidget(self._build_card(item))

    def _build_card(self, item):
        card = QFrame()
        card.setFrameShape(QFrame.Shape.StyledPanel)
        card_layout = QVBoxLayout(card)

        header = QLabel(item["header"])
        header.setStyleSheet("font-weight: bold; font-size: 14px;")
        header.setWordWrap(True)
        card_layout.addWidget(header)

        if item["created_at"]:
            card_layout.addWidget(QLabel(item["created_at"].strftime("%Y-%m-%d %H:%M")))

        body = QLabel(item["body"])
        body.setWordWrap(True)
        card_layout.addWidget(body)

        for img_bytes in item["images"]:
            if not img_bytes:
                placeholder = QLabel("Image unavailable (download failed)")
                placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
                placeholder.setFixedHeight(120)
                placeholder.setStyleSheet("background: #ddd; color: #666;")
                card_layout.addWidget(placeholder)
                continue

            pixmap = QPixmap()
            if pixmap.loadFromData(img_bytes):
                if pixmap.width() > 420:
                    pixmap = pixmap.scaledToWidth(420, Qt.TransformationMode.SmoothTransformation)
                img_label = QLabel()
                img_label.setPixmap(pixmap)
                card_layout.addWidget(img_label)
            else:
                print(f"[DTAP] Qt decode failed. First 100 bytes: {img_bytes[:100]}")
                placeholder = QLabel("Image unavailable (decode failed)")
                placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
                placeholder.setFixedHeight(120)
                placeholder.setStyleSheet("background: #ddd; color: #666;")
                card_layout.addWidget(placeholder)

        for url in item["links"]:
            href = url
            if not href.startswith(("http://", "https://")):
                href = "https://" + href
            link = QLabel(f'<a href="{href}">{url}</a>')
            link.setOpenExternalLinks(True)
            card_layout.addWidget(link)

        return card
