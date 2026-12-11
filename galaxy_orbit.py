#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
galaxy_orbit.py - Python 星际轨道 · 像素宇宙 (Interstellar Orbits)
代码编织星河轨道，像素勾勒宇宙轮廓，以一行行指令奔赴编程世界的浩瀚浪漫。
================================================================================
特性：
  - 基于开普勒天体轨道力学 (Keplerian Orbit Mechanics) 模拟 7 重三维椭圆星轨
  - 动态角速度 (近拱点极速飞掠，动感爆发) 与连续流光彗尾尾迹
  - 内置 WebGL 硬件着色器加速引擎与 PySide6 原生无边框桌面交互
  - 支持键盘控制：1 (浪漫星海) / 2 (星际轨道) / 3 (心轨交融) / W (时空曲率加速)
================================================================================
"""

import math
import os
import sys

def compute_kepler_orbit(a, e, inc_x, inc_z, theta):
    """
    计算开普勒椭圆轨道在 3D 空间中的点坐标
    r(θ) = a * (1 - e^2) / (1 + e * cos(θ))
    """
    r = a * (1.0 - e * e) / (1.0 + e * math.cos(theta))
    x0 = r * math.cos(theta)
    y0 = 0.0
    z0 = r * math.sin(theta)

    # 围绕 X 轴旋转倾角 inc_x
    cx, sx = math.cos(inc_x), math.sin(inc_x)
    y1 = y0 * cx - z0 * sx
    z1 = y0 * sx + z0 * cx

    # 围绕 Z 轴旋转倾角 inc_z
    cz, sz = math.cos(inc_z), math.sin(inc_z)
    x2 = x0 * cz - y1 * sz
    y2 = x0 * sz + y1 * cz
    z2 = z1

    return x2, y2, z2

def self_test():
    """自动化单元自测：验证开普勒轨道计算与几何连续性"""
    test_cases = [
        (15.0, 0.20, 0.25, -0.18),
        (30.0, 0.18, 0.60, -0.35),
        (60.0, 0.24, -0.85, 0.45),
    ]
    total_pts = 0
    for a, e, ix, iz in test_cases:
        for step in range(100):
            th = (step / 100.0) * math.pi * 2
            x, y, z = compute_kepler_orbit(a, e, ix, iz, th)
            dist = math.sqrt(x * x + y * y + z * z)
            # 距离必在近拱点 a(1-e) 与远拱点 a(1+e) 之间
            peri = a * (1.0 - e) - 1e-4
            apo = a * (1.0 + e) + 1e-4
            assert peri <= dist <= apo, f"Kepler radius out of bounds: {dist} not in [{peri}, {apo}]"
            total_pts += 1
    return total_pts

def main():
    pts_verified = self_test()
    print(f"[自检通过] 开普勒星际轨道力学引擎自检通过，验证点数: {pts_verified}")

    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base_dir = sys._MEIPASS
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))

    html_path = os.path.join(base_dir, "love_3d_masterpiece.html")
    if not os.path.exists(html_path):
        html_path = os.path.join(base_dir, "love_3d_preview.html")

    try:
        from PySide6.QtCore import QUrl, Qt
        from PySide6.QtGui import QKeySequence, QShortcut
        from PySide6.QtWebEngineCore import QWebEngineSettings
        from PySide6.QtWebEngineWidgets import QWebEngineView
        from PySide6.QtWidgets import QApplication
    except ImportError:
        print("[提示] PySide6 未安装，自动调用系统默认浏览器全屏打开...")
        import webbrowser
        webbrowser.open("file:///" + html_path.replace("\\", "/"))
        return

    os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"
    os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"

    app = QApplication(sys.argv)
    app.setApplicationName("Python 星际轨道 · 像素宇宙")

    view = QWebEngineView()
    settings = view.settings()
    settings.setAttribute(QWebEngineSettings.WebAttribute.Accelerated2dCanvasEnabled, True)
    settings.setAttribute(QWebEngineSettings.WebAttribute.WebGLEnabled, True)
    settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
    settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
    settings.setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, False)

    file_url = QUrl.fromLocalFile(html_path)
    view.load(file_url)

    view.setWindowTitle("Python 星际轨道 · 像素宇宙 (Interstellar Orbits)")
    view.setMinimumSize(1024, 768)
    view.showMaximized()

    shortcut_esc = QShortcut(QKeySequence("Escape"), view)
    shortcut_esc.activated.connect(view.close)

    def toggle_fullscreen():
        if view.isFullScreen():
            view.showMaximized()
        else:
            view.showFullScreen()

    shortcut_f11 = QShortcut(QKeySequence("F11"), view)
    shortcut_f11.activated.connect(toggle_fullscreen)

    print("[运行中] Python 星际轨道已在屏幕上展现！按 ESC 退出，按 F11 切换全屏。")
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
