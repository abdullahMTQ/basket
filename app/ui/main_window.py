import os

from PySide6.QtWidgets import (
    QMainWindow,
    QVBoxLayout,
    QWidget,
    QPushButton,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QFrame,
    QMenu,
    QFileDialog,
    QMessageBox
)
from PySide6.QtCore import Qt

from app.ui.drop_zone import DropZone
from app.ui.basket_item_widget import BasketItemWidget
from app.ui.inbox_dialog import InboxDialog
from app.core.basket_manager import BasketManager


class MainWindow(QMainWindow):
    def __init__(self, data_dir):
        super().__init__()

        self.basket_manager = BasketManager(data_dir)

        self.setWindowTitle("Basket")
        self.resize(400, 600)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Top bar
        top_bar = QHBoxLayout()
        top_bar.addStretch()

        self.inbox_btn = QPushButton("INBOX")
        self.inbox_btn.clicked.connect(self._open_inbox)
        top_bar.addWidget(self.inbox_btn)

        main_layout.addLayout(top_bar)

        # Drop zone
        self.drop_zone = DropZone(
            "ADD TO BASKET\n\nDrag files/folders here\nor click to browse"
        )
        self.drop_zone.filesDropped.connect(self._on_files_dropped)
        self.drop_zone.clicked.connect(self._on_browse_clicked)

        main_layout.addWidget(self.drop_zone, 1)

        # Basket item list area
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)

        self.scroll_area_widget = QWidget()
        self.basket_items_layout = QVBoxLayout(self.scroll_area_widget)
        self.basket_items_layout.setContentsMargins(0, 0, 0, 0)
        self.basket_items_layout.setSpacing(8)

        self.scroll_area.setWidget(self.scroll_area_widget)

        main_layout.addWidget(self.scroll_area, 1)

        # Item count + Clear
        bottom_bar = QHBoxLayout()

        self.item_count_label = QLabel("0 items in basket")
        self.clear_btn = QPushButton("Clear")
        self.clear_btn.clicked.connect(self._on_clear_clicked)

        bottom_bar.addWidget(self.item_count_label)
        bottom_bar.addStretch()
        bottom_bar.addWidget(self.clear_btn)

        main_layout.addLayout(bottom_bar)

        # Bottom hint
        self.hint_label = QLabel(
            "Drag any item out of the Basket to use it."
        )
        self.hint_label.setAlignment(Qt.AlignCenter)
        self.hint_label.setStyleSheet("color: #666;")

        main_layout.addWidget(self.hint_label)

        # Load initial items
        self._refresh_basket_list()

    def _open_inbox(self):
        dialog = InboxDialog(self)
        dialog.exec()

    def _on_files_dropped(self, paths):
        for path in paths:
            self._add_item_to_basket(path)
        self._refresh_basket_list()

    def _on_browse_clicked(self):
        menu = QMenu(self)
        add_file_action = menu.addAction("Add File...")
        add_folder_action = menu.addAction("Add Folder...")

        action = menu.exec(
            self.drop_zone.mapToGlobal(self.drop_zone.rect().center())
        )

        if action == add_file_action:
            file_path, _ = QFileDialog.getOpenFileName(
                self, "Add File to Basket"
            )
            if file_path:
                self._add_item_to_basket(file_path)
                self._refresh_basket_list()

        elif action == add_folder_action:
            folder_path = QFileDialog.getExistingDirectory(
                self, "Add Folder to Basket"
            )
            if folder_path:
                self._add_item_to_basket(folder_path)
                self._refresh_basket_list()

    def _add_item_to_basket(self, path):
        success = self.basket_manager.add_item(path)
        if not success:
            normalized = os.path.normpath(path)
            is_duplicate = any(
                os.path.normpath(item.path) == normalized
                for item in self.basket_manager.get_items()
            )
            if is_duplicate:
                QMessageBox.information(
                    self,
                    "Already in Basket",
                    "Item already exists in Basket."
                )
            else:
                QMessageBox.warning(
                    self,
                    "Invalid Path",
                    "The selected path does not exist."
                )

    def _refresh_basket_list(self):
        # Clear existing items
        while self.basket_items_layout.count():
            item = self.basket_items_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        items = self.basket_manager.get_items()

        if not items:
            empty_label = QLabel("No items in basket")
            empty_label.setAlignment(Qt.AlignCenter)
            empty_label.setStyleSheet("color: #777; padding: 20px;")
            self.basket_items_layout.addWidget(empty_label)
        else:
            for basket_item in items:
                widget = BasketItemWidget(basket_item)
                widget.removeRequested.connect(self._on_remove_item)
                widget.dragFinished.connect(self._on_item_drag_finished)
                self.basket_items_layout.addWidget(widget)

        self.basket_items_layout.addStretch()

        count = self.basket_manager.get_count()
        self.item_count_label.setText(
            f"{count} item{'s' if count != 1 else ''} in basket"
        )

    def _on_remove_item(self, item_id):
        self.basket_manager.remove_item(item_id)
        self._refresh_basket_list()

    def _on_item_drag_finished(self, item_id, success):
        if success:
            self.basket_manager.remove_item(item_id)
            self._refresh_basket_list()

    def _on_clear_clicked(self):
        if self.basket_manager.get_count() == 0:
            return

        box = QMessageBox(self)
        box.setWindowTitle("Clear Basket?")
        box.setText(
            "This removes all items from the Basket. "
            "Your actual files will not be deleted."
        )
        box.setStandardButtons(QMessageBox.Cancel | QMessageBox.Ok)

        ok_button = box.button(QMessageBox.Ok)
        ok_button.setText("Clear Basket")

        cancel_button = box.button(QMessageBox.Cancel)
        box.setDefaultButton(cancel_button)

        result = box.exec()

        if result == QMessageBox.Ok:
            self.basket_manager.clear()
            self._refresh_basket_list()
