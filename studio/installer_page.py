"""Reviewable installation wizard: KDE theme/profile and Arch/Hyprland routes."""
import json
import os
import shutil
import sys
import uuid
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import QProcess, QTimer, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel,
    QComboBox, QPushButton, QCheckBox, QPlainTextEdit, QDialog)
from install_core import available_route, roots, write_json
from install_worker import PACKAGE_MAP

WORKER = Path(__file__).with_name('install_worker.py')


def terminal_command(arguments, workdir=None):
    python = [sys.executable, str(WORKER), *arguments]
    for terminal in ['konsole', 'kitty', 'alacritty', 'xterm', 'gnome-terminal']:
        executable = shutil.which(terminal)
        if executable:
            prefix = {'konsole':['--separate', '-e'], 'kitty':[], 'alacritty':['-e'],
                      'xterm':['-e'], 'gnome-terminal':['--wait', '--']}[terminal]
            return executable, prefix+python
    raise ValueError('Потрібен термінал: Konsole, Kitty, Alacritty, Xterm або GNOME Terminal.')


class InstallerPage(QWidget):
    def __init__(self, panel):
        super().__init__()
        self.panel = panel
        self.items = panel.catalog_page.items
        self.root = panel.catalog_page.root
        self.jobs = roots()['data']/'seasonal-overlay/installations'
        self.plan = None
        self.inspector = QProcess(self)
        self.inspector.finished.connect(self.inspected)
        self.inspector.errorOccurred.connect(self.inspect_error)
        self.waiting_download = None
        self.launchers = []
        self.poller = QTimer(self)
        self.poller.setInterval(1500)
        self.poller.timeout.connect(self.refresh_history)
        self.poller.start()
        layout = QVBoxLayout(self)
        title = QLabel('Нове оформлення за кілька кроків')
        title.setWordWrap(True)
        title.setStyleSheet('font-size:24px; font-weight:700; color:#c6e2ff;')
        layout.addWidget(title)
        note = QLabel('1. Обери оформлення → 2. Натисни «Перевірити й завантажити» → 3. Установи. Програма збереже копію перед змінами. Команди вручну вводити не потрібно.')
        note.setWordWrap(True)
        layout.addWidget(note)
        form = QFormLayout()
        layout.addLayout(form)
        self.route = QComboBox()
        self.route.addItem('KDE · встановити й застосувати тему', 'kde-theme')
        self.route.addItem('KDE · повний профіль автора', 'kde-profile')
        self.route.addItem('Arch / Hyprland · встановити збірку', 'arch')
        self.route.addItem('KDE · встановити й застосувати іконки', 'icon-pack')
        form.addRow('Спосіб', self.route)
        self.profile = QComboBox()
        form.addRow('Конфіг', self.profile)
        self.variant = QComboBox()
        self.variant.addItem('Темний', 'dark')
        self.variant.addItem('Світлий', 'light')
        form.addRow('Варіант KDE', self.variant)
        self.packages = QCheckBox('Повне встановлення залежностей і системних компонентів')
        self.packages.setChecked(True)
        layout.addWidget(self.packages)
        self.guide = QLabel()
        self.guide.setObjectName('Notice')
        self.guide.setWordWrap(True)
        self.guide.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.guide)
        prepare = QPushButton('1 · Перевірити й завантажити')
        self.prepare_button = prepare
        prepare.clicked.connect(self.prepare)
        layout.addWidget(prepare)
        self.summary = QLabel('Обери тему або іконки вище. Завантаження й перевірку програма зробить сама.')
        self.summary.setObjectName('Notice')
        self.summary.setWordWrap(True)
        self.summary.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.summary)
        self.technical = QCheckBox('Показати команди й технічні подробиці')
        layout.addWidget(self.technical)
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setMinimumHeight(230)
        self.details.setPlaceholderText('Тут з’являться команди, залежності та список особистих файлів для копії.')
        layout.addWidget(self.details)
        self.details.setVisible(False)
        self.technical.toggled.connect(self.details.setVisible)
        actions = QHBoxLayout()
        self.dependencies = QPushButton('Встановити базові залежності…')
        self.dependencies.clicked.connect(self.install_dependencies)
        self.dependencies.setEnabled(False)
        self.code = QPushButton('Переглянути код інсталятора')
        self.code.clicked.connect(self.show_code)
        self.code.setEnabled(False)
        actions.addWidget(self.dependencies)
        actions.addWidget(self.code)
        layout.addLayout(actions)
        self.code.setVisible(False)
        self.dependencies.setVisible(False)
        self.technical.toggled.connect(self.code.setVisible)
        self.technical.toggled.connect(self.dependencies.setVisible)
        self.apply = QPushButton('2 · Установити й застосувати')
        self.apply.setProperty('role','primary')
        self.apply.setEnabled(False)
        self.apply.clicked.connect(self.continue_install)
        layout.addWidget(self.apply)
        limit = QLabel('Під час встановлення відкриється термінал. Якщо він запитає пароль — введи пароль свого користувача; символи можуть не відображатися. Авторський інсталятор іноді ставить додаткові запитання. Після завершення повернися сюди — стан буде в історії нижче.')
        limit.setWordWrap(True)
        layout.addWidget(limit)
        layout.addWidget(QLabel('Історія встановлень і відновлення особистих файлів'))
        self.history = QComboBox()
        layout.addWidget(self.history)
        history_actions = QHBoxLayout()
        folder = QPushButton('Відкрити копію та журнали')
        folder.clicked.connect(self.open_job)
        restore = QPushButton('Відновити особисті файли з копії')
        restore.clicked.connect(self.restore)
        history_actions.addWidget(folder)
        history_actions.addWidget(restore)
        layout.addLayout(history_actions)
        self.job_status = QLabel()
        self.job_status.setWordWrap(True)
        layout.addWidget(self.job_status)
        layout.addStretch()
        self.route.currentIndexChanged.connect(self.populate)
        self.profile.currentIndexChanged.connect(self.invalidate)
        self.variant.currentIndexChanged.connect(self.invalidate)
        self.packages.toggled.connect(self.invalidate)
        self.populate()
        self.refresh_history()

    def invalidate(self, *_):
        self.plan = None
        self.apply.setEnabled(False)
        self.dependencies.setEnabled(False)
        self.code.setEnabled(False)
        self.details.clear()
        self.apply.setText('2 · Установити й застосувати')
        self.prepare_button.setText('1 · Перевірити й завантажити')
        self.summary.setText('Готові перевірити вибране оформлення. Після перевірки тут з’явиться короткий підсумок.')

    def populate(self, *_):
        self.profile.blockSignals(True)
        self.profile.clear()
        for item in self.items:
            if available_route(item) == self.route.currentData():
                self.profile.addItem(item['name'], item['id'])
        self.profile.blockSignals(False)
        self.variant.setEnabled(self.route.currentData() != 'arch')
        self.packages.setVisible(self.route.currentData() == 'arch')
        self.invalidate()
        route=self.route.currentData()
        guides={
            'kde-theme':'Тема KDE змінює кольори, рамки та інші компоненти оформлення. Обери темний або світлий варіант. Програму запускай від звичайного користувача.',
            'icon-pack':'Набір іконок змінює вигляд папок і значків програм. Він установлюється для твого користувача. Попередні файли й налаштування збережуться перед змінами.',
            'kde-profile':'Повний профіль може змінити панелі, скорочення клавіш і програми. Копія повертає особисті файли; установлені пакети та системні служби не відкочуються.',
            'arch':'Hyprland — окреме робоче середовище для Arch. Після встановлення вибери його на екрані входу. Повна збірка може змінити пакети, драйвери й служби; файловий відкат їх не повертає.'}
        self.guide.setText(guides.get(route,''))

    def choose(self, project):
        item = next((item for item in self.items if item['id'] == project), None)
        route = available_route(item) if item else None
        if route is None:
            self.panel.note('Цей проєкт доступний у каталозі для перегляду. Перевіреного автоматичного адаптера для нього поки немає.')
            return False
        self.route.setCurrentIndex(self.route.findData(route))
        self.profile.setCurrentIndex(self.profile.findData(project))
        return True

    def selected(self):
        return next((item for item in self.items if item['id'] == self.profile.currentData()), None)

    def prepare(self):
        item = self.selected()
        if not item or self.waiting_download is not None or self.inspector.state() != QProcess.ProcessState.NotRunning:
            return
        self.invalidate()
        repo = self.root/item['id']
        if not repo.is_dir():
            catalog = self.panel.catalog_page
            if catalog.staging is not None:
                self.panel.note('Зачекай, інший конфіг ще завантажується.')
                return
            catalog.only_favorites.setChecked(False)
            catalog.category.setCurrentIndex(0)
            catalog.filter.setCurrentIndex(2)
            catalog.search.clear()
            for row, candidate in enumerate(catalog.visible_items):
                if candidate['id'] == item['id']:
                    catalog.list.setCurrentRow(row)
                    break
            self.waiting_download = item['id']
            def downloaded(*_):
                try:
                    catalog.process.finished.disconnect(downloaded)
                    catalog.process.errorOccurred.disconnect(download_error)
                except (RuntimeError, TypeError):
                    pass
                project, self.waiting_download = self.waiting_download, None
                if project == self.profile.currentData() and (self.root/project/'.git').exists():
                    QTimer.singleShot(0, self.prepare)
                else:
                    self.summary.setText('Не вдалося завантажити оформлення. Перевір інтернет і спробуй ще раз.')
                    self.details.setPlainText('Конфіг не завантажений. Перевір повідомлення та мережу в розділі GitHub-конфігів і спробуй знову.')
            def download_error(error):
                if error == QProcess.ProcessError.FailedToStart:
                    downloaded()
            catalog.process.finished.connect(downloaded)
            catalog.process.errorOccurred.connect(download_error)
            self.summary.setText('Завантажую вибране оформлення. Після завершення автоматично перевірю встановлення…')
            self.details.setPlainText('Завантаження конфігу… План з’явиться після завершення.')
            catalog.clone()
            if catalog.staging is None and self.waiting_download is not None:
                downloaded()
            return
        args = [str(WORKER), '--inspect', '--project', item['id'], '--variant', self.variant.currentData()]
        if self.route.currentData() == 'arch' and not self.packages.isChecked():
            args.append('--configs-only')
        self.pending = (item['id'], self.variant.currentData(), self.packages.isChecked())
        self.summary.setText('Перевіряю оформлення та готую резервну копію — ще нічого не застосовується.')
        self.details.setPlainText('Перевіряю файли, версію Git і розмір резервної копії…')
        self.inspector.start(sys.executable, args)

    def inspect_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.summary.setText('Не вдалося запустити перевірку. Причина показана нижче.')
            self.details.setPlainText(self.inspector.errorString())
            self.technical.setChecked(True)
            self.panel.note('Не вдалося запустити перевірку: '+self.inspector.errorString())

    def inspected(self, code, status):
        if self.pending != (self.profile.currentData(), self.variant.currentData(), self.packages.isChecked()):
            return
        output = bytes(self.inspector.readAllStandardOutput()).decode(errors='replace')
        error = bytes(self.inspector.readAllStandardError()).decode(errors='replace')
        if code or status != QProcess.ExitStatus.NormalExit:
            self.summary.setText('Не вдалося підготувати встановлення. Причина показана нижче; оформлення не змінювалося.')
            self.technical.setChecked(True)
            self.details.setPlainText(error or output or self.inspector.errorString())
            return
        try:
            self.plan = json.loads(output)
        except ValueError:
            self.summary.setText('Не вдалося прочитати результат перевірки. Спробуй ще раз.')
            self.details.setPlainText('Не вдалося прочитати план: '+output[:300])
            return
        p = self.plan
        import shlex
        lines = [p['name'], 'Git: '+p['revision'],
            'Копія конфігів: приблизно '+f"{p['backup_bytes']/1024**2:.1f} МБ",
            'Копія коду інсталятора: приблизно '+f"{p['source_bytes']/1024**2:.1f} МБ", '', 'Команди:']
        lines += ['  '+shlex.join(command) for command in p['commands']]
        lines += ['', 'Особисті шляхи, які будуть збережені:']+['  '+path for path in p['backup_paths']]
        if p['route'] == 'arch':
            lines += ['', 'Окрема сесія Hyprland. KDE не закриватиметься автоматично.',
                'Повний інсталятор може змінити пакети, служби, shell, драйвери та завантажувач. Їх цей відкат не покриває.' if p['full_packages'] else 'Режим лише конфігів: потрібен уже встановлений Hyprland та залежності.']
        if p['project'] == 'catppuccin-kde':
            lines += ['', 'Курсор зберігається; використовується синій акцент і Classic-декорація.']
        if p['missing']:
            lines += ['', 'Бракує інструментів: '+', '.join(p['missing']), 'Після встановлення залежностей повтори підготовку плану.']
        lines += ['', 'Іконки, шрифти й сторонні віджети можуть потребувати залежностей із README автора.']
        self.details.setPlainText('\n'.join(lines))
        can_install_dependencies=bool(p['missing']) and all(name in PACKAGE_MAP for name in p['missing']) and shutil.which('pacman') is not None
        self.apply.setEnabled(not p['missing'] or can_install_dependencies)
        self.apply.setText('2 · Установити необхідні компоненти…' if p['missing'] else '2 · Установити й застосувати')
        size=f"{p['backup_bytes']/1024**2:.1f} МБ"
        text=p['name']+' · '+('світлий' if p['variant']=='light' else 'темний')+' варіант\n'
        text+='Перед змінами: копія особистих файлів приблизно '+size+'.\n'
        if p['missing']:
            text+='Потрібні додаткові компоненти: '+', '.join(p['missing'])+'. '
            text+=('Натисни кнопку нижче, дочекайся завершення в терміналі й повтори перевірку.' if can_install_dependencies else 'Автоматичне встановлення цих залежностей недоступне. Подробиці — у README автора.')
        else:text+='Усе готове. Натисни «Установити й застосувати»; хід роботи буде видно в терміналі.'
        self.summary.setText(text)
        self.dependencies.setEnabled(bool(p['missing']) and all(name in PACKAGE_MAP for name in p['missing']) and shutil.which('pacman') is not None)
        self.code.setEnabled(True)
        self.panel.note('Перевірку завершено. Наступний крок показано на головній кнопці.')

    def launch(self, args):
        executable, arguments = terminal_command(args)
        result = QProcess.startDetached(executable, arguments)
        started = result[0] if isinstance(result, tuple) else result
        if not started:
            raise ValueError('Не вдалося відкрити термінал.')

    def continue_install(self):
        if self.plan and self.plan['missing']:self.install_dependencies()
        else:self.start_install()

    def install_dependencies(self):
        if not self.plan or not self.plan['missing']:
            return
        try:
            self.launch(['--dependencies', json.dumps(self.plan['missing'])])
            self.prepare_button.setText('Перевірити після встановлення компонентів')
            self.summary.setText('Дочекайся завершення встановлення компонентів у терміналі. Потім натисни «Перевірити після встановлення компонентів».')
            self.apply.setEnabled(False)
            self.panel.note('Компоненти встановлюються в терміналі. Після завершення повтори перевірку.')
        except ValueError as exc:
            self.panel.note(str(exc))

    def start_install(self):
        if not self.plan or self.plan['missing']:
            return
        try:
            # Resolve terminal availability before creating a queued job.
            terminal_command([])
            self.jobs.mkdir(parents=True, exist_ok=True)
            job = self.jobs/(datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8])
            job.mkdir(mode=0o700)
            write_json(job/'plan.json', self.plan)
            write_json(job/'state.json', dict(status='prepared', message='Завдання підготовлене.', project=self.plan['project']))
            self.launch(['--job', str(job)])
            self.apply.setEnabled(False)
            self.summary.setText('Встановлення відкрите в терміналі. Дочекайся завершення; результат з’явиться в історії нижче. Повторно кнопку натискати не потрібно.')
            self.panel.note('Відкрито термінал. Спочатку створюється копія, потім застосовується конфіг.')
            self.refresh_history()
        except (OSError, ValueError) as exc:
            self.panel.note(str(exc))

    def show_code(self):
        if not self.plan:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle('Код інсталятора з вибраного репозиторію')
        dialog.resize(900, 650)
        layout = QVBoxLayout(dialog)
        text = QPlainTextEdit()
        text.setReadOnly(True)
        parts = []
        for relative in self.plan['scripts']:
            path = Path(self.plan['root'])/relative
            parts.append('### '+relative+'\n'+path.read_text(errors='replace')[:120000])
        text.setPlainText('\n\n'.join(parts))
        layout.addWidget(text)
        dialog.exec()

    def refresh_history(self):
        selected = self.history.currentData()
        self.history.blockSignals(True)
        self.history.clear()
        if self.jobs.is_dir():
            for job in sorted(self.jobs.iterdir(), reverse=True):
                if not job.is_dir() or not (job/'plan.json').is_file():
                    continue
                try:
                    plan = json.loads((job/'plan.json').read_text())
                    state = json.loads((job/'state.json').read_text()) if (job/'state.json').exists() else {}
                    labels = {'prepared':'підготовлено', 'preparing':'підготовка коду', 'backing_up':'резервна копія', 'running':'встановлення', 'completed':'завершено', 'needs_attention':'перевір журнал', 'failed':'помилка', 'interrupted':'перервано', 'restoring':'відновлення', 'restored':'відновлено'}
                    label = labels.get(state.get('status'), 'невідомо')
                    self.history.addItem(f"{job.name} · {plan['name']} · {label}", str(job))
                except (OSError, ValueError, KeyError):
                    continue
                if self.history.count() >= 50:
                    break
        if selected:
            self.history.setCurrentIndex(max(0, self.history.findData(selected)))
        self.history.blockSignals(False)
        self.update_job_status()
        if not getattr(self, 'history_connected', False):
            self.history.currentIndexChanged.connect(self.update_job_status)
            self.history_connected = True

    def update_job_status(self, *_):
        job = self.history.currentData()
        if not job:
            self.job_status.setText('Встановлень поки немає.')
            return
        try:
            state = json.loads((Path(job)/'state.json').read_text())
            self.job_status.setText(state.get('message', ''))
        except (OSError, ValueError):
            self.job_status.setText('Журнал стану недоступний.')

    def open_job(self):
        job = self.history.currentData()
        if job:
            QDesktopServices.openUrl(QUrl.fromLocalFile(job))

    def restore(self):
        job = self.history.currentData()
        if not job or not (Path(job)/'backup.json').is_file():
            self.panel.note('У вибраному завданні немає завершеної резервної копії.')
            return
        try:
            self.launch(['--job', job, '--restore'])
            self.panel.note('Відновлення особистих файлів відкрите в терміналі. Системні пакети не видаляються.')
        except ValueError as exc:
            self.panel.note(str(exc))

    def hideEvent(self, event):
        self.poller.stop()
        super().hideEvent(event)

    def showEvent(self, event):
        self.poller.start()
        self.refresh_history()
        super().showEvent(event)
