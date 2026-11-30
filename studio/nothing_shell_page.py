"""Install/test the bundled independent shell without replacing the current KDE desktop."""
import os,shutil,hashlib,json
from pathlib import Path
from PySide6.QtCore import QProcess,QStandardPaths,QTimer,Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QPlainTextEdit,QMessageBox,QApplication
from nothing_shell_bundle import release_info,unpack
SYSTEM_ENTRY=Path('/usr/share/wayland-sessions/nothing-shell.desktop')

class NothingShellPage(QWidget):
    def __init__(self,panel):
        super().__init__();self.panel=panel;self.process=None;self.test_process=None;self.operation=''
        if os.environ.get('NOTHING_SHELL_INTEGRATED_STUDIO')=='1':
            layout=QVBoxLayout(self)
            label=QLabel('Студія вбудована в Nothing Shell і оновлюється разом з оболонкою. Налаштування оболонки доступні через її панель. Шпалери, ефекти й власні налаштування Студії зберігаються окремо.')
            label.setWordWrap(True);layout.addWidget(label);layout.addStretch()
            return
        self.state=Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation))/'seasonal-overlay'
        layout=QVBoxLayout(self)
        title=QLabel('Nothing Shell');title.setStyleSheet('font-size:28px;font-weight:600');layout.addWidget(title)
        try:version=release_info()['version']
        except (OSError,ValueError,KeyError):version='пакет недоступний'
        self.note=QLabel('Перша версія '+version+' · preview. Окрема оболонка на Hyprland. Це не тема KDE; твій поточний робочий стіл залишається на місці.')
        self.note.setTextFormat(Qt.TextFormat.PlainText);self.note.setWordWrap(True);layout.addWidget(self.note)
        self.check=QPushButton('Перевірити комп’ютер');self.check.clicked.connect(self.check_system);layout.addWidget(self.check)
        self.try_button=QPushButton('Спробувати у вікні');self.try_button.setProperty('role','primary');self.try_button.clicked.connect(self.try_shell);layout.addWidget(self.try_button)
        self.install=QPushButton('Установити окремий сеанс для мого користувача');self.install.clicked.connect(self.install_shell);layout.addWidget(self.install)
        self.upgrade=QPushButton('Оновити встановлену оболонку · з резервною копією');self.upgrade.clicked.connect(self.upgrade_shell);layout.addWidget(self.upgrade)
        self.last_log=QPushButton('Показати журнал останнього входу');self.last_log.clicked.connect(self.show_startup_log);layout.addWidget(self.last_log)
        self.remove=QPushButton('Прибрати локальне встановлення');self.remove.clicked.connect(self.uninstall_shell);layout.addWidget(self.remove)
        self.register=QPushButton('Додати Nothing Shell до меню входу · адміністратор');self.register.clicked.connect(self.register_session);layout.addWidget(self.register)
        self.output=QPlainTextEdit();self.output.setReadOnly(True);self.output.setMinimumHeight(180);self.output.document().setMaximumBlockCount(400);layout.addWidget(self.output)
        hint=QLabel('Порядок: перевірка → тест у вікні → установлення → додавання до меню входу. Останній крок додає один файл сеансу через Polkit і потребує твого підтвердження. Типовий вхід не змінюється. Заверши сеанс KDE (не блокуй екран і не перемикай користувача), потім обери Nothing Shell у менеджері входу. Версія preview: повні живі перевірки ще не завершені.')
        hint.setWordWrap(True);hint.setObjectName('Subtitle');layout.addWidget(hint);layout.addStretch()
        QApplication.instance().aboutToQuit.connect(self.shutdown)
        self.timeout=QTimer(self);self.timeout.setSingleShot(True);self.timeout.timeout.connect(self.timed_out)
    def source(self):return unpack(self.state)[0]
    def log(self,text):self.output.appendPlainText(text)
    def busy(self):
        if self.process is not None:self.log('Попередня дія ще виконується.');return True
        return False
    def run(self,args,operation,timeout=30000):
        if self.busy():return
        self.operation=operation;self.process=QProcess(self);self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.readyReadStandardOutput.connect(lambda:self.log(bytes(self.process.readAllStandardOutput()).decode(errors='replace')))
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.failed)
        self.process.start(args[0],args[1:]);self.timeout.start(timeout)
    def failed(self,error):
        if self.process is not None and error==QProcess.ProcessError.FailedToStart:self.log(self.process.errorString());self.finished(-1)
    def timed_out(self):
        if self.process is not None:self.log('Перевищено час очікування. Перевір журнал і повтори.');self.process.kill()
    def finished(self,code,*_):
        self.timeout.stop()
        if self.process is None:return
        self.process.deleteLater();self.process=None
        if code==0:self.log('Готово: '+self.operation)
        else:self.log('Дія завершилась із кодом '+str(code)+'. Помилки показані вище.')
    def check_system(self):
        try:root=self.source();self.run(['python3',str(root/'scripts/doctor')],'перевірка комп’ютера')
        except (OSError,ValueError,KeyError) as exc:self.log(str(exc))
    def install_shell(self):
        if self.test_process is not None:self.log('Спочатку заверши тестовий сеанс.');return
        try:root=self.source();self.run(['python3',str(root/'scripts/install-local')],'установлення сеансу')
        except (OSError,ValueError,KeyError) as exc:self.log(str(exc))
    def upgrade_shell(self):
        if self.test_process is not None:self.log('Спочатку заверши тестовий сеанс.');return
        try:root=self.source();self.run(['python3',str(root/'scripts/install-local'),'--upgrade'],'оновлення сеансу зі збереженням попередніх файлів')
        except (OSError,ValueError,KeyError) as exc:self.log(str(exc))
    def show_startup_log(self):
        directory=Path(os.environ.get('XDG_STATE_HOME',str(Path.home()/'.local/state')))/'nothing-shell'
        try:
            status=json.loads((directory/'last-start.json').read_text())
            name=status['log']
            if not isinstance(name,str) or Path(name).name!=name or not name.endswith('.log'):raise ValueError('Некоректний шлях журналу.')
            path=directory/name
            if path.is_symlink():raise ValueError('Посилання замість журналу не читається.')
            with path.open('rb') as stream:
                stream.seek(max(0,path.stat().st_size-24000));text=stream.read(24000).decode(errors='replace')
            self.log('Останній вхід: код '+str(status['exitCode'])+' · '+str(path)+'\n'+text)
        except FileNotFoundError:self.log('Новий журнал ще не створено. Онови локальне встановлення. Якщо вхід не доходить до запуску, перевір запис сеансу та журнал менеджера входу.')
        except (OSError,ValueError,KeyError) as exc:self.log(str(exc))
    def uninstall_shell(self):
        if self.test_process is not None:self.log('Спочатку заверши тестовий сеанс.');return
        try:root=self.source();self.run(['python3',str(root/'scripts/install-local'),'--uninstall'],'видалення локального встановлення')
        except (OSError,ValueError,KeyError) as exc:self.log(str(exc))
        self.log('Особисті налаштування зберігаються. Якщо системний запис меню входу було додано, його окреме видалення потребує адміністратора.')
    def shutdown(self):
        for process in (self.test_process,self.process):
            if process is not None and process.state()!=QProcess.ProcessState.NotRunning:
                process.terminate()
                if not process.waitForFinished(7000):process.kill();process.waitForFinished(1000)
    def try_shell(self):
        if self.test_process is not None:
            self.test_process.terminate();self.log('Завершую лише тестовий сеанс Nothing Shell…');return
        if self.busy():return
        try:root=self.source()
        except (OSError,ValueError,KeyError) as exc:self.log(str(exc));return
        self.test_process=QProcess(self);self.test_process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.test_process.readyReadStandardOutput.connect(lambda:self.log(bytes(self.test_process.readAllStandardOutput()).decode(errors='replace')))
        self.test_process.finished.connect(self.test_finished)
        self.test_process.errorOccurred.connect(self.test_failed)
        self.try_button.setText('Завершити тестовий сеанс')
        self.test_process.start('python3',[str(root/'scripts/nothing-start'),'--nested'])
    def test_failed(self,error):
        if self.test_process is not None and error==QProcess.ProcessError.FailedToStart:self.log(self.test_process.errorString());self.test_finished(-1)
    def test_finished(self,code,*_):
        if self.test_process is None:return
        self.test_process.deleteLater();self.test_process=None;self.try_button.setText('Спробувати у вікні');self.log('Тестовий сеанс завершено: '+str(code))
    def register_session(self):
        if self.busy():return
        staged=Path.home()/'.local/share/wayland-sessions/nothing-shell.desktop'
        target=SYSTEM_ENTRY
        if not staged.is_file():self.log('Спочатку встанови сеанс для свого користувача.');return
        try:
            manifest=json.loads((Path.home()/'.local/share/nothing-shell/installation.json').read_text())
            expected=manifest['files']['share/wayland-sessions/nothing-shell.desktop']
            if staged.is_symlink() or hashlib.sha256(staged.read_bytes()).hexdigest()!=expected:raise ValueError('Запис сеансу змінився після встановлення. Перевстанови локальний пакет перед реєстрацією.')
        except (OSError,ValueError,KeyError) as exc:self.log(str(exc));return
        replacing=False
        if target.is_symlink():self.log('Системний запис є посиланням. Автоматична заміна недоступна.');return
        if target.exists():
            try:
                current=target.read_text();desired=staged.read_text()
                if current==desired:self.log('Запис меню входу вже актуальний.');return
                command=str(Path.home()/'.local/bin/nothing-session')
                # Repair only our previous exact template, never another session.
                known=desired.replace('Exec='+command+'\n','Exec="'+command+'"\n')
                if current!=known:self.log('Невідомий системний запис не буде перезаписано.');return
                replacing=True
            except OSError as exc:self.log(str(exc));return
        pkexec=shutil.which('pkexec');installer=shutil.which('install')
        if not pkexec or not installer:self.log('Потрібні pkexec і install для цього кроку.');return
        answer=QMessageBox.question(self,'Додати сеанс входу?', ('Буде оновлено відомий попередній запис' if replacing else 'Буде додано запис')+' лише /usr/share/wayland-sessions/nothing-shell.desktop.\nНалаштування KDE й типовий вхід не зміняться. Polkit попросить авторизацію адміністратора.\nПродовжити?',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
        if answer!=QMessageBox.StandardButton.Yes:return
        self.run([pkexec,installer,'--mode=644','--no-target-directory',str(staged),str(target)],'додавання сеансу до меню входу',120000)
