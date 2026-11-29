"""A task-first entry point: three choices, no configuration controls."""
from PySide6.QtCore import QSize
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton
from ui_icons import icon


class SimpleHome(QWidget):
    def __init__(self,open_section):
        super().__init__()
        layout=QVBoxLayout(self)
        layout.setContentsMargins(36,28,36,28)
        layout.setSpacing(16)
        title=QLabel('Що хочеш змінити?')
        title.setObjectName('HomeTitle')
        layout.addWidget(title)
        hint=QLabel('Обери одну дію. Решту зробимо по черзі.')
        hint.setObjectName('Subtitle')
        layout.addWidget(hint)
        layout.addSpacing(16)
        self.actions=[]
        for name,description,symbol,index in [
            ('Змінити стиль','Кольори, ефекти й настрій робочого столу','palette',0),
            ('Змінити шпалери','Картинка або живий фон','image',1),
            ('Змінити іконки','Новий вигляд папок і програм','grid',9)]:
            button=QPushButton(name+'\n'+description)
            button.setObjectName('HomeAction')
            button.setIcon(icon(symbol))
            button.setIconSize(QSize(32,32))
            button.setMinimumHeight(98)
            button.clicked.connect(lambda checked=False,index=index:open_section(index))
            self.actions.append(button)
            layout.addWidget(button)
        layout.addStretch()
