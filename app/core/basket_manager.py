import json
import os
import uuid
from datetime import datetime


class BasketItem:
    def __init__(self, item_id, path, name, item_type, added_at):
        self.id = item_id
        self.path = path
        self.name = name
        self.type = item_type
        self.added_at = added_at

    def to_dict(self):
        return {
            "id": self.id,
            "path": self.path,
            "name": self.name,
            "type": self.type,
            "added_at": self.added_at
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            item_id=data.get("id", str(uuid.uuid4())),
            path=data.get("path", ""),
            name=data.get("name", ""),
            item_type=data.get("type", "file"),
            added_at=data.get("added_at", datetime.now().isoformat())
        )


class BasketManager:
    def __init__(self, data_dir):
        self.data_dir = data_dir
        self.basket_file = os.path.join(data_dir, "basket.json")
        self.items = []
        self._ensure_data_dir()
        self.load()

    def _ensure_data_dir(self):
        os.makedirs(self.data_dir, exist_ok=True)

    def load(self):
        if os.path.exists(self.basket_file):
            try:
                with open(self.basket_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.items = [
                        BasketItem.from_dict(item_data)
                        for item_data in data.get("items", [])
                    ]
            except Exception:
                self.items = []
        else:
            self.items = []

    def save(self):
        temp_file = self.basket_file + ".tmp"
        data = {
            "version": 1,
            "items": [item.to_dict() for item in self.items]
        }
        try:
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
            os.replace(temp_file, self.basket_file)
        except Exception:
            pass

    def add_item(self, path):
        normalized_path = os.path.normpath(path)

        # Check for duplicates
        for item in self.items:
            if os.path.normpath(item.path) == normalized_path:
                return False

        # Determine type
        if os.path.isfile(normalized_path):
            item_type = "file"
        elif os.path.isdir(normalized_path):
            item_type = "folder"
        else:
            return False

        name = os.path.basename(normalized_path)
        if not name:
            name = normalized_path

        item = BasketItem(
            item_id=str(uuid.uuid4()),
            path=normalized_path,
            name=name,
            item_type=item_type,
            added_at=datetime.now().isoformat()
        )
        self.items.append(item)
        self.save()
        return True

    def remove_item(self, item_id):
        self.items = [item for item in self.items if item.id != item_id]
        self.save()

    def clear(self):
        self.items = []
        self.save()

    def get_items(self):
        return list(self.items)

    def get_count(self):
        return len(self.items)
