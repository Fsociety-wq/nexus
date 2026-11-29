"""Author screenshots: bundled examples, bounded network cache, and a zoom viewer."""
import hashlib
from collections import OrderedDict
from pathlib import Path
from PySide6.QtCore import (Qt, Signal, QObject, QSize, QUrl, QBuffer, QIODevice,
                            QSaveFile, QStandardPaths)
from PySide6.QtGui import QImageReader, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply
from PySide6.QtWidgets import QLabel, QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QScrollArea

ASSETS = Path(__file__).with_name('assets')/'catalog'
MAX_DOWNLOAD = 12_000_000


class ScreenshotStore(QObject):
    loaded = Signal(str, QPixmap)
    failed = Signal(str, str)

    def __init__(self, parent=None, cache_root=None):
        super().__init__(parent)
        self.cache = Path(cache_root) if cache_root else Path(QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.CacheLocation))/'catalog-previews'
        self.network = QNetworkAccessManager(self)
        self.requests = {}
        self.memory = OrderedDict()
        self.thumbnails = OrderedDict()

    @staticmethod
    def key(shot):
        return hashlib.sha256(shot['url'].encode()).hexdigest()

    def local_path(self, shot):
        cached = self.cache/(self.key(shot)+'.image')
        if cached.is_file():
            return cached
        name = shot.get('local', '')
        if name and Path(name).name == name and (ASSETS/name).is_file():
            return ASSETS/name
        return None

    def lookup(self, shot):
        key = self.key(shot)
        if key in self.memory:
            self.memory.move_to_end(key)
            return self.memory[key]
        path = self.local_path(shot)
        pixmap = QPixmap(str(path)) if path else QPixmap()
        if pixmap.isNull() and path and path.parent == self.cache:
            # A broken cache entry must not hide the bundled original.
            try:
                path.unlink()
            except OSError:
                pass
            name = shot.get('local', '')
            if name and Path(name).name == name:
                pixmap.load(str(ASSETS/name))
        if not pixmap.isNull():
            self.remember(key, pixmap)
        return pixmap

    def thumbnail(self,shot):
        path=self.local_path(shot)
        if not path:return QPixmap()
        try:
            stat=path.stat()
            key=(self.key(shot),stat.st_mtime_ns,stat.st_size)
        except OSError:return QPixmap()
        if key in self.thumbnails:
            self.thumbnails.move_to_end(key)
            return self.thumbnails[key]
        reader=QImageReader(str(path))
        size=reader.size()
        if size.width()<=0 or size.height()<=0 or size.width()*size.height()>24_000_000:return QPixmap()
        reader.setScaledSize(size.scaled(190,105,Qt.AspectRatioMode.KeepAspectRatio))
        pixmap=QPixmap.fromImage(reader.read())
        if not pixmap.isNull():
            self.thumbnails[key]=pixmap
            while len(self.thumbnails)>32:self.thumbnails.popitem(last=False)
        return pixmap

    def remember(self, key, pixmap):
        self.memory[key] = pixmap
        self.memory.move_to_end(key)
        while len(self.memory)>4 or (len(self.memory)>1 and sum(p.width()*p.height()*4 for p in self.memory.values())>32_000_000):
            self.memory.popitem(last=False)

    def request(self, shot, force=False):
        key = self.key(shot)
        if not force:
            pixmap = self.lookup(shot)
            if not pixmap.isNull():
                self.loaded.emit(key, pixmap)
                return
        if key in self.requests:
            return
        url = QUrl(shot['url'])
        if url.scheme() != 'https':
            self.failed.emit(key, 'Прев’ю має використовувати HTTPS.')
            return
        request = QNetworkRequest(url)
        request.setTransferTimeout(15000)
        request.setHeader(QNetworkRequest.KnownHeaders.UserAgentHeader, 'SeasonalStudio/1.0')
        reply = self.network.get(request)
        self.requests[key] = reply
        reply.downloadProgress.connect(lambda received, total: reply.abort()
            if received > MAX_DOWNLOAD or total > MAX_DOWNLOAD else None)
        def finished():
            self.requests.pop(key, None)
            if reply.error() != QNetworkReply.NetworkError.NoError:
                self.failed.emit(key, 'Не вдалося завантажити скриншот. Перевір мережу або відкрий README автора.')
            else:
                data = bytes(reply.readAll())
                pixmap = self.decode(data)
                if pixmap.isNull():
                    self.failed.emit(key, 'Файл прев’ю не є підтримуваним зображенням або завеликий.')
                else:
                    self.remember(key, pixmap)
                    try:
                        self.cache.mkdir(parents=True, exist_ok=True)
                        output = QSaveFile(str(self.cache/(key+'.image')))
                        if output.open(QIODevice.OpenModeFlag.WriteOnly):
                            if output.write(data) == len(data):
                                output.commit()
                            else:
                                output.cancelWriting()
                    except OSError:
                        pass
                    self.loaded.emit(key, pixmap)
            reply.deleteLater()
        reply.finished.connect(finished)

    @staticmethod
    def decode(data):
        if not data or len(data) > MAX_DOWNLOAD:
            return QPixmap()
        buffer = QBuffer()
        buffer.setData(data)
        buffer.open(QIODevice.OpenModeFlag.ReadOnly)
        reader = QImageReader(buffer)
        reader.setDecideFormatFromContent(True)
        size = reader.size()
        if size.width() <= 0 or size.height() <= 0 or size.width()*size.height() > 24_000_000:
            return QPixmap()
        return QPixmap.fromImage(reader.read())

    def shutdown(self):
        for reply in list(self.requests.values()):
            reply.abort()


class ScreenshotLabel(QLabel):
    clicked = Signal()

    def __init__(self):
        super().__init__()
        self.original = QPixmap()
        self.setMinimumHeight(220)
        self.setMaximumHeight(340)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet('background:#080f1b; border:1px solid #354660; border-radius:10px; color:#bdcde8;')
        self.setWordWrap(True)

    def setPixmap(self, pixmap):
        self.original = pixmap
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.fit()

    def setText(self, text):
        self.original = QPixmap()
        self.setCursor(Qt.CursorShape.ArrowCursor)
        super().setText(text)

    def clear(self):
        self.original = QPixmap()
        super().clear()

    def fit(self):
        if not self.original.isNull():
            super().setPixmap(self.original.scaled(max(1, self.width()-12), max(1, self.height()-12),
                Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and not self.original.isNull():
            self.clicked.emit()
        super().mousePressEvent(event)


class ScreenshotDialog(QDialog):
    def __init__(self, pixmap, title, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(1150, 780)
        self.image = pixmap
        self.factor = None
        layout = QVBoxLayout(self)
        self.area = QScrollArea()
        self.area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.area.setStyleSheet('background:#080f1b; border:0;')
        self.label = QLabel()
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.area.setWidget(self.label)
        layout.addWidget(self.area, 1)
        info = QLabel('Авторський скриншот · приклад оформлення, а не точна симуляція твого комп’ютера')
        info.setWordWrap(True)
        layout.addWidget(info)
        controls = QHBoxLayout()
        for text, handler in [('Вписати', lambda: self.zoom(None)), ('100%', lambda: self.zoom(1.)),
                ('−', lambda: self.zoom(max(.2, (self.factor or self.fit_factor())/1.25))),
                ('+', lambda: self.zoom(min(2., (self.factor or self.fit_factor())*1.25))),
                ('На весь екран', self.toggle_fullscreen), ('Закрити · Esc', self.close)]:
            button = QPushButton(text)
            button.clicked.connect(handler)
            controls.addWidget(button)
        layout.addLayout(controls)

    def fit_factor(self):
        if self.image.isNull():
            return 1.
        size = self.area.viewport().size()-QSize(12, 12)
        return max(.01, min(size.width()/self.image.width(), size.height()/self.image.height()))

    def zoom(self, factor):
        self.factor = factor
        scale = self.fit_factor() if factor is None else factor
        size = self.image.size()*scale
        pixmap = self.image.scaled(size, Qt.AspectRatioMode.KeepAspectRatio,
                                  Qt.TransformationMode.SmoothTransformation)
        self.label.setPixmap(pixmap)
        self.label.resize(pixmap.size())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.zoom(self.factor)

    def showEvent(self, event):
        super().showEvent(event)
        self.zoom(self.factor)

    def toggle_fullscreen(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()
