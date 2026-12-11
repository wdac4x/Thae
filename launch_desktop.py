#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
launch_desktop.py - 《光年之约 (Lightyear Vow)》 原生便携桌面小程序（唯一桌面入口）
================================================================================
特性：
  - 默认无边框启动 (Frameless)：零边框零杂色，全屏无缝融入纯黑宇宙
  - 官方 Logo 图标深度内嵌（窗口 / 任务栏 / EXE 文件本体均带 app.ico）
  - Windows DWM 纯黑沉浸：凡显示标题栏/边框时强制 0x000000（P07: 使用指针宽度 HWND 句柄）
  - P11: WebChannel 实时音频桥 —— Python 端真实 FFT(麦克风/系统回环) 30Hz 推送至渲染层
  - 默认静音安全策略；ESC 退出 / F11 全屏 / F10 切换无边框与纯黑标题栏
================================================================================
"""

import ctypes
from ctypes import wintypes
import math
import os
import sys
import threading
import time

# ---------------------------------------------------------------------------
# P07: DWM 属性注入 —— 使用指针宽度 HWND 句柄与正确的参数签名（64 位安全）
# ---------------------------------------------------------------------------
def apply_pure_black_dwm(hwnd):
    try:
        dwm = ctypes.windll.dwmapi
        HWND = wintypes.HWND          # c_void_p，指针宽度
        DWORD = wintypes.DWORD
        dwm.DwmSetWindowAttribute.argtypes = [HWND, DWORD, ctypes.c_void_p, DWORD]
        dwm.DwmSetWindowAttribute.restype = ctypes.HRESULT

        def _set(attr_id, value):
            return dwm.DwmSetWindowAttribute(
                HWND(hwnd), DWORD(attr_id),
                ctypes.byref(value), ctypes.sizeof(value)
            )

        val = DWORD(1)
        _set(20, val)   # DWMWA_USE_IMMERSIVE_DARK_MODE (Win11/Win10 20H1+)
        _set(19, val)   # 旧版 Windows 10 兼容

        _set(35, DWORD(0x00000000))   # DWMWA_CAPTION_COLOR: 纯黑
        _set(34, DWORD(0x00000000))   # DWMWA_BORDER_COLOR: 纯黑
        _set(36, DWORD(0x00FFA8EE))   # DWMWA_TEXT_COLOR: 星河霓虹粉 (COLORREF 0x00BBGGRR)
    except Exception as e:
        print("[DWM Note]", e)


# ---------------------------------------------------------------------------
# P11: 真实音频 FFT 分析引擎（pyaudio 可选，缺失时降级为内置节拍合成）
# ---------------------------------------------------------------------------
class AudioEngine:
    def __init__(self, rate=44100, chunk=1024):
        self.rate = rate
        self.chunk = chunk
        self.running = False
        self._lock = threading.Lock()
        self.level = 0.0
        self.bass = 0.0
        self.mid = 0.0
        self.high = 0.0
        self.mode = "Synth (内置节拍)"
        self._t0 = time.perf_counter()

    def start(self):
        self.running = True
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self.running = False

    def get(self):
        with self._lock:
            return self.level, self.bass, self.mid, self.high

    def _loop(self):
        # 尝试真实采集（麦克风或系统回环设备）
        pa = None
        stream = None
        try:
            import pyaudio
            import numpy as np

            pa = pyaudio.PyAudio()
            target_idx = None
            for i in range(pa.get_device_count()):
                info = pa.get_device_info_by_index(i)
                if info.get("maxInputChannels", 0) > 0:
                    name = str(info.get("name", "")).lower()
                    if any(k in name for k in ("stereo mix", "立体声混音", "loopback", "what u hear", "cable", "wave out")):
                        target_idx = i
                        self.mode = f"Loopback ({info.get('name')})"
                        break
            if target_idx is None:
                default_info = pa.get_default_input_device_info()
                target_idx = int(default_info["index"])
                self.mode = f"Mic ({default_info.get('name')})"

            stream = pa.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=self.rate,
                input=True,
                input_device_index=target_idx,
                frames_per_buffer=self.chunk,
            )
        except Exception:
            pa = None
            stream = None
            self.mode = "Synth (内置节拍)"

        if stream is None:
            # 内置节拍合成降级
            while self.running:
                t = time.perf_counter() - self._t0
                kick = abs(math.sin(t * 2.094)) ** 8
                with self._lock:
                    self.level = min(1.5, kick * 0.9)
                    self.bass = kick * 0.85
                    self.mid = 0.25 + 0.25 * math.sin(t * 3.4)
                    self.high = 0.2 + 0.3 * math.sin(t * 5.1)
                time.sleep(0.03)
            return

        # 真实 FFT 采集循环
        try:
            import numpy as np
            while self.running:
                try:
                    data = stream.read(self.chunk, exception_on_overflow=False)
                except Exception:
                    break
                count = len(data) // 2
                if count <= 0:
                    continue
                samples = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
                rms = float(np.sqrt(np.mean(samples * samples)))
                windowed = samples * np.hanning(len(samples))
                spec = np.abs(np.fft.rfft(windowed))
                freqs = np.fft.rfftfreq(len(samples), d=1.0 / self.rate)

                bass_e = float(np.mean(spec[(freqs >= 20) & (freqs < 250)])) if np.any((freqs >= 20) & (freqs < 250)) else 0.0
                mid_e = float(np.mean(spec[(freqs >= 250) & (freqs < 2200)])) if np.any((freqs >= 250) & (freqs < 2200)) else 0.0
                high_e = float(np.mean(spec[(freqs >= 2200) & (freqs <= 16000)])) if np.any((freqs >= 2200) & (freqs <= 16000)) else 0.0

                with self._lock:
                    self.level = min(1.5, rms * 9.5)
                    self.bass = min(1.5, bass_e * 0.02)
                    self.mid = min(1.5, mid_e * 0.02)
                    self.high = min(1.5, high_e * 0.02)
        finally:
            try:
                if stream is not None:
                    stream.stop_stream()
                    stream.close()
                if pa is not None:
                    pa.terminate()
            except Exception:
                pass


def main():
    try:
        from PySide6.QtCore import QObject, Qt, QUrl, Signal
        from PySide6.QtGui import QColor, QIcon, QKeySequence, QPalette, QShortcut
        from PySide6.QtWebChannel import QWebChannel
        from PySide6.QtWebEngineCore import QWebEngineSettings
        from PySide6.QtWebEngineWidgets import QWebEngineView
        from PySide6.QtWidgets import QApplication
    except ImportError:
        print("[提示] PySide6 未安装，自动调用系统默认浏览器打开...")
        import webbrowser
        base_dir = os.path.dirname(os.path.abspath(__file__))
        webbrowser.open("file:///" + os.path.join(base_dir, "index.html").replace("\\", "/"))
        return

    os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"
    os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"

    app = QApplication(sys.argv)
    app.setApplicationName("光年之约 (Lightyear Vow)")

    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base_dir = sys._MEIPASS
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))

    # 官方 Logo 图标：窗口 / 任务栏
    ico_path = os.path.join(base_dir, "app.ico")
    if os.path.exists(ico_path):
        app.setWindowIcon(QIcon(ico_path))

    # 全 Qt 调色板纯黑，杜绝启动白闪
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(0, 0, 0))
    palette.setColor(QPalette.ColorRole.Base, QColor(0, 0, 0))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(255, 230, 250))
    app.setPalette(palette)

    # P11: 音频桥对象（Python FFT → 网页渲染层）
    class AudioBridge(QObject):
        audioMetrics = Signal(float, float, float, float)

    bridge = AudioBridge()
    engine = AudioEngine()
    engine.start()

    class LightyearWindow(QWebEngineView):
        def __init__(self):
            super().__init__()
            self._drag_pos = None
            self._frameless = True  # 默认无边框
            self.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)

        def mousePressEvent(self, event):
            if event.button() == Qt.MouseButton.LeftButton and self._frameless and not self.isFullScreen():
                if event.position().y() < 55:
                    self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                    event.accept()
                    return
            super().mousePressEvent(event)

        def mouseMoveEvent(self, event):
            if self._drag_pos is not None and event.buttons() == Qt.MouseButton.LeftButton:
                self.move(event.globalPosition().toPoint() - self._drag_pos)
                event.accept()
                return
            super().mouseMoveEvent(event)

        def mouseReleaseEvent(self, event):
            self._drag_pos = None
            super().mouseReleaseEvent(event)

    view = LightyearWindow()
    if os.path.exists(ico_path):
        view.setWindowIcon(QIcon(ico_path))
    view.setStyleSheet("background-color: #000000;")

    settings = view.settings()
    settings.setAttribute(QWebEngineSettings.WebAttribute.Accelerated2dCanvasEnabled, True)
    settings.setAttribute(QWebEngineSettings.WebAttribute.WebGLEnabled, True)
    settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
    settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
    settings.setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, False)
    settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanAccessClipboard, False)

    # 唯一网页真身: index.html（P15: 消除多份重复源码）
    html_path = os.path.join(base_dir, "index.html")
    file_url = QUrl.fromLocalFile(html_path)
    view.load(file_url)

    # P11: 注册 WebChannel 音频桥并定时推送 FFT 指标（约 30Hz）
    channel = QWebChannel(view.page())
    channel.registerObject("audioBridge", bridge)
    view.page().setWebChannel(channel)

    def _push_metrics():
        level, bass, mid, high = engine.get()
        bridge.audioMetrics.emit(float(level), float(bass), float(mid), float(high))

    from PySide6.QtCore import QTimer
    timer = QTimer()
    timer.timeout.connect(_push_metrics)
    timer.start(33)  # ~30Hz

    view.setWindowTitle("光年之约 (Lightyear Vow)")
    view.setMinimumSize(960, 640)
    view.showMaximized()

    apply_pure_black_dwm(int(view.winId()))

    shortcut_esc = QShortcut(QKeySequence("Escape"), view)
    shortcut_esc.activated.connect(view.close)

    def toggle_fullscreen():
        if view.isFullScreen():
            view.showMaximized()
            apply_pure_black_dwm(int(view.winId()))
        else:
            view.showFullScreen()

    shortcut_f11 = QShortcut(QKeySequence("F11"), view)
    shortcut_f11.activated.connect(toggle_fullscreen)

    def toggle_frameless():
        is_max = view.isMaximized()
        view._frameless = not view._frameless
        view.setWindowFlag(Qt.WindowType.FramelessWindowHint, view._frameless)
        view.show()
        if is_max:
            view.showMaximized()
        apply_pure_black_dwm(int(view.winId()))

    shortcut_f10 = QShortcut(QKeySequence("F10"), view)
    shortcut_f10.activated.connect(toggle_frameless)

    print(f"[运行中] 《光年之约》已启动 · 默认无边框 · 音频源: {engine.mode} · ESC退出 / F11全屏 / F10切换边框")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
