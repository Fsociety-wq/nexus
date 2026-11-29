"""Construct expensive pages only when opened; keep stable tab indexes."""
from PySide6.QtWidgets import QScrollArea,QWidget


class LazyArea(QScrollArea):
    def __init__(self,factory):
        super().__init__()
        self.factory=factory
        self.studio_page=QWidget()
        self.setWidgetResizable(True)
        self.setWidget(self.studio_page)
        self.ready=False

    def ensure(self):
        if not self.ready:
            page=self.factory()
            old=self.takeWidget()
            self.studio_page=page
            self.setWidget(page)
            self.ready=True
            old.deleteLater()
        return self.studio_page
