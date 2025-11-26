from PySide6.QtWidgets import (
    QApplication, QWidget, QPushButton, QLabel, QVBoxLayout, 
    QLineEdit, QHBoxLayout, QScrollArea, QGridLayout, QSizePolicy, QTabWidget
)
from PySide6.QtGui import QFont, QPixmap
from PySide6.QtCore import QThread, Signal, Qt
from ytmusicapi import YTMusic
import sys

ytmusic = YTMusic()

class DownloadWorker(QThread):
    finished = Signal(list)

    def __init__(self, query):
        super().__init__()
        self.query = query

    def run(self):
        from ytmusicapi import YTMusic
        import download

        ytmusic = YTMusic()
        songs = ytmusic.search(self.query, filter="songs")
        result = [
            (
                f"{song['title']} | {song['artists'][0]["name"]}",
                download.cover(song["videoId"]),
                song["videoId"]
            )
            for song in songs
        ]

        self.finished.emit(result)

class ItemButton(QPushButton):
    clicked_with_data = Signal(str, str, str)

    def __init__(self, text, image_path, song_id):
        super().__init__()
        self.text_data = text[:50] + ("..." if len(text) > 30 else "")
        self.image_path = image_path

        self.base_size = 180
        self.base_font_size = 8

        self.setCursor(Qt.PointingHandCursor)

        # stop stretching horizontally
        self.setSizePolicy(
            QSizePolicy.Fixed,
            QSizePolicy.Fixed
        )

        # modern style
        self.setStyleSheet("""
            QPushButton {
                background-color: #2a2655;
                border-radius: 14px;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #3c3280;
            }
        """)

        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignCenter)
        layout.setContentsMargins(6, 6, 6, 6)
        self.setLayout(layout)

        # load image
        self.raw_pixmap = QPixmap(self.image_path)

        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.image_label)

        self.text_label = QLabel(self.text_data)
        self.text_label.setAlignment(Qt.AlignCenter)
        self.text_label.setStyleSheet("color: white;")
        self.text_label.setWordWrap(True)
        self.text_label.setFont(QFont("Segoe UI", self.base_font_size))
        layout.addWidget(self.text_label)

        self.update_sizes(1)
        self.clicked.connect(lambda: self.clicked_with_data.emit(text, image_path, song_id))

    def update_sizes(self, scale):
        # tile stays square
        tile = int(self.base_size * scale)
        self.setFixedSize(tile, tile)

        # scale image
        imgs = self.base_size - 22
        img_size = int(imgs * scale)
        pix = self.raw_pixmap.scaled(img_size, img_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.image_label.setPixmap(pix)

        # scale text font
        f = QFont("Segoe UI", max(int(self.base_font_size * scale), 8))
        self.text_label.setFont(f)

class SearchTab(QWidget):
    def __init__(self):
        super().__init__()

        self.columns = 3

        main = QVBoxLayout()
        main.setContentsMargins(20, 20, 20, 20)
        main.setSpacing(15)
        self.setLayout(main)

        # Search bar + button
        search_box = QHBoxLayout()
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Search songs...")
        self.search_bar.setFont(QFont("Segoe UI", 14))
        self.search_bar.setStyleSheet("""
            QLineEdit {
                background-color: #322f63;
                color: white;
                padding: 8px;
                border-radius: 10px;
            }
        """)

        self.search_button = QPushButton("Search")
        self.search_button.setFont(QFont("Segoe UI", 14))
        self.search_button.setCursor(Qt.PointingHandCursor)
        self.search_button.setStyleSheet("""
            QPushButton {
                background-color: #4b3aa8;
                color: white;
                padding: 10px 20px;
                border-radius: 10px;
            }
            QPushButton:hover {
                background-color: #614cd4;
            }
        """)
        self.search_button.clicked.connect(self.start_search)

        search_box.addWidget(self.search_bar)
        search_box.addWidget(self.search_button)
        main.addLayout(search_box)

        # Scroll area
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("background: #1a1833; border: none;")
        main.addWidget(self.scroll)

        self.scroll_content = QWidget()
        self.grid = QGridLayout()
        self.grid.setSpacing(15)
        self.scroll_content.setLayout(self.grid)
        self.scroll.setWidget(self.scroll_content)

        self.buttons = []

    # Start search
    def start_search(self):
        query = self.search_bar.text().strip()
        if not query:
            return

        # Clear old items
        for i in reversed(range(self.grid.count())):
            w = self.grid.itemAt(i).widget()
            if w:
                w.setParent(None)
        self.buttons.clear()

        self.worker = DownloadWorker(query)
        self.worker.finished.connect(self.populate_results)
        self.worker.start()

    # Show results
    def populate_results(self, results):
        for i, (text, img, song_id) in enumerate(results):
            row = i // self.columns
            col = i % self.columns
            btn = ItemButton(text, img, song_id)
            btn.clicked_with_data.connect(self.on_item_click)
            self.grid.addWidget(btn, row, col)
            self.buttons.append(btn)

        self.update_sizes()

    # Auto resize tiles
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_sizes()

    def update_sizes(self):
        if not self.buttons:
            return

        available = self.scroll.width() - (self.columns - 1) * self.grid.spacing()
        scale = max(0.6, (available / self.columns) / 200)

        for b in self.buttons:
            b.update_sizes(scale)

    # Click on song
    def on_item_click(self, text, image, song_id):
        print("Clicked:", text, song_id)

class HomeTab(QWidget):
    def __init__(self):
        super().__init__()

        # Main layout with margins and spacing like SearchTab
        main = QVBoxLayout()
        main.setContentsMargins(20, 20, 20, 20)
        main.setSpacing(15)
        self.setLayout(main)

        # Welcome label
        self.label = QLabel("Welcome to Museay")
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setStyleSheet("color: white;")
        self.label.setFont(QFont("Segoe UI", 18))
        main.addWidget(self.label)

        # Button
        self.button = QPushButton("Click Me")
        self.button.setCursor(Qt.PointingHandCursor)
        self.button.setFont(QFont("Segoe UI", 14))
        self.button.setStyleSheet("""
            QPushButton {
                background-color: #4b3aa8;
                color: white;
                padding: 12px 25px;
                border-radius: 10px;
            }
            QPushButton:hover {
                background-color: #614cd4;
            }
        """)
        self.button.clicked.connect(self.on_button_click)
        main.addWidget(self.button, alignment=Qt.AlignCenter)

        # Add stretch to push content to the top
        main.addStretch()

    def on_button_click(self):
        self.label.setText("Button clicked!")

class HomeTab(QWidget):
    def __init__(self):
        super().__init__()

        # Main layout with margins and spacing like SearchTab
        main = QVBoxLayout()
        main.setContentsMargins(20, 20, 20, 20)
        main.setSpacing(15)
        self.setLayout(main)

        # Welcome label
        self.label = QLabel("Welcome to Museay")
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setStyleSheet("color: white;")
        self.label.setFont(QFont("Segoe UI", 18))
        main.addWidget(self.label)

        # Button
        self.button = QPushButton("Click Me")
        self.button.setCursor(Qt.PointingHandCursor)
        self.button.setFont(QFont("Segoe UI", 14))
        self.button.setStyleSheet("""
            QPushButton {
                background-color: #4b3aa8;
                color: white;
                padding: 12px 25px;
                border-radius: 10px;
            }
            QPushButton:hover {
                background-color: #614cd4;
            }
        """)
        self.button.clicked.connect(self.on_button_click)
        main.addWidget(self.button, alignment=Qt.AlignCenter)

        # Add stretch to push content to the top
        main.addStretch()

    def on_button_click(self):
        self.label.setText("Button clicked!")

class ModernWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Museay")
        self.resize(900, 650)

        layout = QVBoxLayout()
        self.setLayout(layout)

        tabs = QTabWidget()
        tabs.setStyleSheet("""
            QTabWidget::pane {
                border: none;
            }
            QTabBar::tab {
                background: #26224a;
                color: white;
                padding: 10px 20px;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
            }
            QTabBar::tab:selected {
                background: #3c3380;
            }
        """)

        home_tab = HomeTab()
        search_tab = SearchTab()

        tabs.addTab(home_tab, "Home")
        tabs.addTab(search_tab, "Search")

        layout.addWidget(tabs)

if __name__ == "__main__":
    app = QApplication([])
    w = ModernWindow()
    w.setStyleSheet("background-color: #1a1833;")
    w.show()
    sys.exit(app.exec())