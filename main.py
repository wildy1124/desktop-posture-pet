"""Desktop Posture Pet — UI and camera preview prototype."""
from pathlib import Path
import random
import signal
import sys
import time

from PySide6.QtCore import Qt, QTimer, QObject, Signal
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtWidgets import (QApplication, QComboBox, QFrame, QHBoxLayout,
    QLabel, QMainWindow, QPushButton, QVBoxLayout, QWidget, QScrollArea)
from PySide6.QtMultimedia import QCamera, QMediaCaptureSession, QMediaDevices, QVideoSink

ROOT = Path(__file__).resolve().parent
TEXTS = {
    '溫柔': ['坐了好一會兒了，換個舒服的姿勢吧。', '記得讓肩膀放鬆，休息一下也沒關係。', '辛苦了，起來伸展一下吧！'],
    '誇張': ['警報！你的背正偷偷變成問號！', '桌寵偵測到：休息能量不足！快補充！', '注意！椅子快和你變成一體了！'],
}
STYLE = '''
QWidget { color: #252e47; font-family: "PingFang TC", "Microsoft JhengHei", sans-serif; font-size: 13px; }
QMainWindow, QWidget#settings { background: #f5f7fc; }
QLabel#title { font-size: 23px; font-weight: 700; color: #202b46; }
QLabel#subtitle { color: #69758d; font-size: 12px; }
QLabel#section { font-size: 15px; font-weight: 700; color: #253352; }
QLabel#hint, QLabel#status { color: #64718a; font-size: 12px; }
QLabel#bubble { background: #ffffff; color: #26314c; border: 1px solid #dce4f2; border-radius: 14px; padding: 13px 15px; font-size: 14px; font-weight: 600; }
QFrame#card { background: white; border: 1px solid #e1e7f1; border-radius: 14px; }
QLabel#preview { background: #e9eef8; border-radius: 10px; color: #667896; font-size: 13px; }
QPushButton { background: #eef2fa; border: 1px solid #dbe3f1; border-radius: 9px; padding: 9px 14px; min-height: 20px; font-weight: 600; }
QPushButton:hover { background: #e1e9f8; }
QPushButton:disabled { color: #aab2c1; background: #f0f2f6; }
QPushButton#primary { background: #4b67bb; color: white; border: 1px solid #4b67bb; }
QPushButton#primary:hover { background: #3c58aa; }
QPushButton#primary:disabled { color: #9aa7bb; background: #e8ecf3; border: 1px solid #e0e6ef; }
QPushButton#tiny { background: #ffffff; border: 1px solid #dce4f2; border-radius: 12px; padding: 3px 10px; min-height: 22px; }
QComboBox { background: white; border: 1px solid #d6dfef; border-radius: 8px; padding: 8px 12px; min-height: 20px; }
'''

class DragImage(QLabel):
    def __init__(self, owner):
        super().__init__(); self.owner = owner; self.offset = None
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        image = QPixmap(str(ROOT / 'assets' / 'pet.png'))
        if image.isNull(): self.setText('找不到桌寵圖片'); return
        self.setPixmap(image.scaled(190, 190, Qt.AspectRatioMode.KeepAspectRatio,
                                    Qt.TransformationMode.SmoothTransformation))
        self.setToolTip('拖動桌寵移動位置')
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.offset = event.globalPosition().toPoint() - self.owner.frameGeometry().topLeft()
            self.setCursor(Qt.CursorShape.ClosedHandCursor); event.accept()
    def mouseMoveEvent(self, event):
        if self.offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.owner.move(event.globalPosition().toPoint() - self.offset); event.accept()
    def mouseReleaseEvent(self, event):
        self.offset = None; self.setCursor(Qt.CursorShape.OpenHandCursor); event.accept()

class ActivityMonitor(QObject):
    activity = Signal(str)
    def __init__(self, parent=None):
        super().__init__(parent)
        self.running = False
        self.listeners = []
        self.last_emitted = {'keyboard': 0.0, 'mouse': 0.0}

    def _event(self, kind):
        # Event details (key, position, button) are discarded immediately.
        if not self.running: return
        now = time.monotonic()
        if now - self.last_emitted[kind] >= 0.15:
            self.last_emitted[kind] = now
            self.activity.emit(kind)

    def start(self):
        if self.running: return None
        try:
            from pynput import keyboard, mouse
            self.last_emitted = {'keyboard': 0.0, 'mouse': 0.0}
            self.listeners = [
                keyboard.Listener(on_press=lambda _key: self._event('keyboard')),
                mouse.Listener(on_move=lambda _x, _y: self._event('mouse'),
                               on_click=lambda _x, _y, _button, _pressed: self._event('mouse'),
                               on_scroll=lambda _x, _y, _dx, _dy: self._event('mouse')),
            ]
            self.running = True
            for listener in self.listeners: listener.start()
            return None
        except Exception as exc:
            self.stop()
            return str(exc)

    def stop(self):
        self.running = False
        for listener in self.listeners:
            try: listener.stop()
            except Exception: pass
        self.listeners = []

class Settings(QMainWindow):
    def __init__(self, pet):
        super().__init__(); self.pet = pet; self.camera = None; self.devices = []
        self.setWindowTitle('桌寵設定'); self.resize(520, 720); self.setMinimumSize(460, 640)
        root = QWidget(); root.setObjectName('settings')
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setWidget(root); self.setCentralWidget(scroll)
        outer = QVBoxLayout(root); outer.setContentsMargins(24, 22, 24, 22); outer.setSpacing(14)
        title = QLabel('桌寵設定'); title.setObjectName('title'); outer.addWidget(title)
        sub = QLabel('調整提醒語氣、測試訊息與預覽攝影機'); sub.setObjectName('subtitle'); outer.addWidget(sub)
        card1 = QFrame(); card1.setObjectName('card'); l1 = QVBoxLayout(card1); l1.setContentsMargins(18, 16, 18, 16); l1.setSpacing(10)
        heading = QLabel('提醒語氣'); heading.setObjectName('section'); l1.addWidget(heading)
        hint = QLabel('提醒目前為測試訊息，不代表已偵測到姿勢。'); hint.setWordWrap(True); hint.setObjectName('hint'); l1.addWidget(hint)
        row = QHBoxLayout(); self.tone = QComboBox(); self.tone.addItems(['溫柔', '誇張']); row.addWidget(self.tone, 1)
        test = QPushButton('測試提醒'); test.setObjectName('primary'); test.clicked.connect(self.test_reminder); row.addWidget(test); l1.addLayout(row); outer.addWidget(card1)
        activity_card = QFrame(); activity_card.setObjectName('card')
        activity_layout = QVBoxLayout(activity_card); activity_layout.setContentsMargins(18, 12, 18, 12); activity_layout.setSpacing(6)
        activity_title = QLabel('鍵盤與滑鼠活動'); activity_title.setObjectName('section'); activity_layout.addWidget(activity_title)
        self.activity_states = {'keyboard': None, 'mouse': None}
        self.activity_label = QLabel('鍵盤：未啟動    滑鼠：未啟動'); self.activity_label.setWordWrap(True); activity_layout.addWidget(self.activity_label)
        activity_row = QHBoxLayout()
        self.activity_button = QPushButton('開始偵測'); self.activity_button.clicked.connect(self.toggle_activity); activity_row.addWidget(self.activity_button)
        self.activity_hint = QLabel('只偵測活動，不儲存按鍵或滑鼠內容。'); self.activity_hint.setObjectName('hint'); self.activity_hint.setWordWrap(True); activity_row.addWidget(self.activity_hint, 1)
        activity_layout.addLayout(activity_row); outer.addWidget(activity_card)
        self.pet.monitor.activity.connect(self.record_activity)
        self.activity_timer = QTimer(self); self.activity_timer.timeout.connect(self.update_activity); self.activity_timer.start(250)
        card2 = QFrame(); card2.setObjectName('card'); l2 = QVBoxLayout(card2); l2.setContentsMargins(18, 16, 18, 16); l2.setSpacing(10)
        heading2 = QLabel('攝影機預覽'); heading2.setObjectName('section'); l2.addWidget(heading2)
        hint2 = QLabel('選擇攝影機後按「開始預覽」。不會儲存或上傳畫面。'); hint2.setObjectName('hint'); hint2.setWordWrap(True); l2.addWidget(hint2)
        self.camera_select = QComboBox(); l2.addWidget(self.camera_select)
        buttons = QHBoxLayout(); self.refresh_btn = QPushButton('重新搜尋'); self.refresh_btn.clicked.connect(self.refresh_devices); buttons.addWidget(self.refresh_btn)
        self.start_btn = QPushButton('開始預覽'); self.start_btn.setObjectName('primary'); self.start_btn.clicked.connect(self.start_preview); buttons.addWidget(self.start_btn)
        self.stop_btn = QPushButton('停止預覽'); self.stop_btn.clicked.connect(self.stop_preview); self.stop_btn.setEnabled(False); buttons.addWidget(self.stop_btn); l2.addLayout(buttons)
        self.preview = QLabel('攝影機尚未啟動'); self.preview.setObjectName('preview'); self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter); self.preview.setMinimumHeight(210); l2.addWidget(self.preview, 1)
        self.status = QLabel('預覽關閉中'); self.status.setObjectName('status'); self.status.setWordWrap(True); l2.addWidget(self.status); outer.addWidget(card2, 1)
        footer = QLabel('原型版本 · 姿勢偵測尚未加入'); footer.setObjectName('subtitle'); footer.setWordWrap(True); outer.addWidget(footer)
        self.capture = QMediaCaptureSession(self); self.sink = QVideoSink(self); self.capture.setVideoSink(self.sink); self.sink.videoFrameChanged.connect(self.show_frame)
        self.refresh_devices()
    def toggle_activity(self):
        monitor = self.pet.monitor
        if monitor.running:
            monitor.stop(); self.activity_states = {'keyboard': None, 'mouse': None}
            self.activity_button.setText('開始偵測')
            self.activity_hint.setText('已停止。只偵測活動，不儲存按鍵或滑鼠內容。')
        else:
            error = monitor.start()
            if error is not None:
                self.activity_hint.setText('無法啟動偵測：' + error)
            else:
                self.activity_states = {'keyboard': None, 'mouse': None}
                self.activity_button.setText('停止偵測')
                self.activity_hint.setText('背景持續偵測；若無反應請檢查系統權限。')
        self.update_activity()

    def record_activity(self, kind):
        if self.pet.monitor.running and kind in self.activity_states:
            self.activity_states[kind] = time.monotonic()
            self.update_activity()

    def update_activity(self):
        running = self.pet.monitor.running
        now = time.monotonic()
        def status(kind):
            if not running: return '未啟動'
            t = self.activity_states[kind]
            if t is None: return '等待活動或權限'
            return '偵測到活動' if now - t < 3 else '暫無活動'
        self.activity_label.setText('鍵盤：' + status('keyboard') + '    滑鼠：' + status('mouse'))

    def refresh_devices(self):
        self.stop_preview(); self.devices = QMediaDevices.videoInputs(); self.camera_select.clear()
        for dev in self.devices: self.camera_select.addItem(dev.description())
        if not self.devices:
            self.camera_select.addItem('未找到攝影機'); self.camera_select.setEnabled(False); self.start_btn.setEnabled(False)
            self.status.setText('未找到攝影機。請確認設備連接後重新搜尋。')
        else:
            self.camera_select.setEnabled(True); self.start_btn.setEnabled(True); self.status.setText('已找到攝影機，按「開始預覽」。')
    def start_preview(self):
        idx = self.camera_select.currentIndex()
        if idx < 0 or idx >= len(self.devices): return
        self.stop_preview(); self.camera = QCamera(self.devices[idx], self)
        self.camera.errorOccurred.connect(self.camera_error); self.capture.setCamera(self.camera); self.camera.start()
        self.status.setText('正在啟動攝影機；如系統要求，請允許攝影機權限。')
        self.start_btn.setEnabled(False); self.stop_btn.setEnabled(True); self.camera_select.setEnabled(False)
    def show_frame(self, frame):
        if not frame.isValid(): return
        image = frame.toImage()
        if image.isNull(): return
        pix = QPixmap.fromImage(image).scaled(self.preview.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.preview.setPixmap(pix); self.status.setText('預覽中 · 畫面不會儲存或上傳')
    def camera_error(self, error, message):
        if message: self.status.setText('無法啟動攝影機：' + message + '。請檢查攝影機權限。')
        self.start_btn.setEnabled(bool(self.devices)); self.stop_btn.setEnabled(bool(self.camera)); self.camera_select.setEnabled(bool(self.devices))
    def stop_preview(self):
        if self.camera is not None:
            self.camera.stop(); self.capture.setCamera(None); self.camera.deleteLater(); self.camera = None
        self.preview.clear(); self.preview.setText('攝影機尚未啟動')
        self.start_btn.setEnabled(bool(self.devices)); self.stop_btn.setEnabled(False); self.camera_select.setEnabled(bool(self.devices)); self.status.setText('預覽關閉中')
    def test_reminder(self):
        self.pet.show_reminder(random.choice(TEXTS[self.tone.currentText()]))
    def closeEvent(self, event):
        self.stop_preview(); super().closeEvent(event)

class Pet(QWidget):
    def __init__(self):
        super().__init__(); self.setWindowTitle('Desktop Posture Pet')
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedWidth(310)
        layout = QVBoxLayout(self); layout.setContentsMargins(10, 10, 10, 10); layout.setSpacing(3)
        self.bubble = QLabel(); self.bubble.setObjectName('bubble'); self.bubble.setWordWrap(True); self.bubble.setAlignment(Qt.AlignmentFlag.AlignCenter); self.bubble.hide(); layout.addWidget(self.bubble)
        self.pet_image = DragImage(self); layout.addWidget(self.pet_image)
        buttons = QHBoxLayout(); buttons.addStretch(); settings_btn = QPushButton('設定'); settings_btn.setObjectName('tiny'); settings_btn.clicked.connect(self.open_settings); buttons.addWidget(settings_btn)
        close_btn = QPushButton('結束'); close_btn.setObjectName('tiny'); close_btn.clicked.connect(QApplication.instance().quit); buttons.addWidget(close_btn); buttons.addStretch(); layout.addLayout(buttons)
        self.timer = QTimer(self); self.timer.setSingleShot(True); self.timer.timeout.connect(self.hide_reminder)
        self.settings = None
        self.monitor = ActivityMonitor(self)
    def enable_macos_floating(self):
        if sys.platform != 'darwin':
            return
        try:
            import ctypes
            objc = ctypes.CDLL('/usr/lib/libobjc.A.dylib')
            appkit = ctypes.CDLL('/System/Library/Frameworks/AppKit.framework/AppKit')
            objc.sel_registerName.argtypes = [ctypes.c_char_p]
            objc.sel_registerName.restype = ctypes.c_void_p
            msg_get = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(('objc_msgSend', objc))
            msg_set_level = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_long)(('objc_msgSend', objc))
            view = int(self.winId())
            window = msg_get(view, objc.sel_registerName(b'window'))
            if not window:
                raise RuntimeError('找不到 macOS 視窗')
            level = ctypes.c_long.in_dll(appkit, 'NSStatusWindowLevel').value
            msg_set_level(window, objc.sel_registerName(b'setLevel:'), level)
            # Keep the pet across Spaces without opting it out of Stage Manager.
            # AppKit collection behavior flags are unsigned integer bit masks.
            msg_get_flags = ctypes.CFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p, ctypes.c_void_p)(('objc_msgSend', objc))
            msg_set_flags = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong)(('objc_msgSend', objc))
            msg_set_bool = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_bool)(('objc_msgSend', objc))
            flags = msg_get_flags(window, objc.sel_registerName(b'collectionBehavior'))
            # Remove mutually exclusive Stage Manager and Spaces options.
            flags &= ~((1 << 1) | (1 << 7) | (1 << 9) | (1 << 16) | (1 << 17) | (1 << 18))
            flags |= (1 << 0) | (1 << 8)
            msg_set_flags(window, objc.sel_registerName(b'setCollectionBehavior:'), flags)
            msg_set_bool(window, objc.sel_registerName(b'setHidesOnDeactivate:'), False)
            print('[診斷] 已啟用 macOS 跨桌面與置頂設定；視窗總覽效果需實測。', flush=True)
        except Exception as e:
            print('[診斷] 無法設定 macOS 原生浮動視窗，繼續使用 Qt 置頂：', e, flush=True)
    def open_settings(self):
        print('[診斷] 已按下設定，正在開啟設定視窗。', flush=True)
        try:
            if self.settings is None:
                self.settings = Settings(self)
                print('[診斷] 設定視窗建立完成。', flush=True)
            self.settings.show(); self.settings.raise_(); self.settings.activateWindow()
            print('[診斷] 已要求顯示設定視窗。', flush=True)
        except Exception:
            import traceback
            traceback.print_exc()
            print('[診斷] 設定視窗出錯，請截圖終端機。', flush=True)
    def _keep_pet_in_place(self, change):
        # Keep the character's screen position fixed while the bubble changes size.
        anchor = self.pet_image.mapToGlobal(self.pet_image.rect().topLeft())
        change()
        self.layout().invalidate(); self.layout().activate(); self.adjustSize(); self.layout().activate()
        moved_anchor = self.pet_image.mapToGlobal(self.pet_image.rect().topLeft())
        self.move(self.pos() + anchor - moved_anchor)
    def show_reminder(self, text):
        def show():
            self.bubble.setText(text)
            self.bubble.show()
        self._keep_pet_in_place(show)
        self.timer.start(7000)
    def hide_reminder(self):
        self._keep_pet_in_place(self.bubble.hide)
    def closeEvent(self, event):
        if self.settings: self.settings.stop_preview(); self.settings.close()
        super().closeEvent(event)

def main():
    app = QApplication(sys.argv); app.setApplicationName('Desktop Posture Pet'); app.setStyleSheet(STYLE)
    app.setQuitOnLastWindowClosed(False)
    app.lastWindowClosed.connect(lambda: print('[診斷] 所有視窗已關閉；程式仍在執行。', flush=True))
    app.aboutToQuit.connect(lambda: print('[診斷] 程式即將結束。', flush=True))
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    signal_timer = QTimer(); signal_timer.timeout.connect(lambda: None); signal_timer.start(250)
    pet = Pet(); app.aboutToQuit.connect(pet.monitor.stop)
    pet.adjustSize(); area = app.primaryScreen().availableGeometry()
    pet.move(area.center().x() - pet.width() // 2, area.center().y() - pet.height() // 2)
    pet.show(); pet.raise_(); pet.activateWindow()
    QTimer.singleShot(150, pet.enable_macos_floating)
    print('桌寵已啟動，請查看畫面中央。', flush=True)
    sys.exit(app.exec())

if __name__ == '__main__': main()
