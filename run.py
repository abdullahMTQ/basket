import sys
import os

# Add current directory to path for module resolution
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from PySide6.QtWidgets import QApplication
from app.ui.main_window import MainWindow

if __name__ == "__main__":
    # Determine project root based on whether we are frozen (packaged) or running as script
    if getattr(sys, 'frozen', False):
        project_root = os.path.dirname(sys.executable)
    else:
        project_root = os.path.dirname(os.path.abspath(__file__))
        
    data_dir = os.path.join(project_root, "BasketData")

    app = QApplication(sys.argv)
    window = MainWindow(data_dir)
    window.show()
    sys.exit(app.exec())
