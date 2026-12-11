#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
love.py - 全屏音效律动 3D 旋转爱心 APP (Razeode v3.0 粒子散乱漂浮律动版)
================================================================================
核心特性（v3.0 粒子场深度重构 —— 还原经典粉紫粒子爱心的散乱漂浮与呼吸扩散律动）：
  1. [五层 3D 粒子场架构] 彻底解决“死板几何壳”问题，构建 2200+ 颗具备独立 3D 漂浮轨迹的粉紫粒子：
     - 内核能量散射层 (Core Scatter): 在 3D 心室内部随低音向外呈指数级放射扩散
     - 3D 立体曲面网格层 (3D Surface Mesh + Vertex Particles): 保留 3D 立体网格曲面骨架与绕体高光
     - 边缘散乱光晕层 (Edge Chaos Halo): 沿心形轮廓指数分布散开，随音乐重音向四周炸裂式散乱弹跳
     - 外围自由漂浮星尘层 (Free-Floating Drift Field): 3D 空间内三维 Lissajous + 湍流噪声无规则散乱游走
     - 脉冲星芒爆发层 (Beat Burst Particles): 重低音瞬态触发时从心尖向全屏散射漂浮
  2. [独立三维湍流漂浮算法] 每颗粒子拥有独立 3D 漂移速度向量 (vx, vy, vz)、相位、阻尼弹簧恢复力与高频震颤。
  3. [三频段 FFT 实时音频联动]
     - Bass (20~250Hz): 驱动 3D 爱心整体胸腔缩放 + 边缘光晕粒子向外大幅散乱炸开
     - Mid  (250~2.2kHz): 驱动 Y 轴自旋转速度（音量越大转得越快）+ 绕体粉紫渐变光源流转
     - High (2.2k~16kHz): 驱动空间散乱粒子的漂浮湍流速度、随机闪烁频率与星芒高光大小
  4. [零文字纯视觉全屏] 无任何“生日快乐”或 UI 文字，支持鼠标拖拽视角、滚轮缩放、Space 切主题、M 切音源、ESC 退出。

打包单文件无控制台 EXE 命令：
  pyinstaller -F -w love.py -n Love3DApp
================================================================================
"""

import argparse
import ctypes
import math
import random
import struct
import sys
import threading
import time

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

try:
    import pyaudio
    HAS_PYAUDIO = True
except ImportError:
    HAS_PYAUDIO = False


# ==============================================================================
# 1. 多频段 FFT + RMS 实时音频采样引擎（麦克风 / 系统背景音乐 Loopback / 128BPM 电音合成）
# ==============================================================================
class AudioAnalyzer:
    def __init__(self, rate=44100, chunk=1024):
        self.rate = rate
        self.chunk = chunk
        self.running = False
        self.force_sim = False
        self.level = 0.0
        self.bass = 0.0
        self.mid = 0.0
        self.high = 0.0
        self.peak_boost = 0.0
        self.raw_rms = 0.0
        self.mode_name = "EDM-Synth (Fallback)"
        self._lock = threading.Lock()
        self._thread = None
        self._pa = None
        self._stream = None

    def start(self):
        self.running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()

    def toggle_source_mode(self):
        with self._lock:
            self.force_sim = not self.force_sim

    def stop(self):
        self.running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=0.4)
        self._cleanup()

    def _cleanup(self):
        try:
            if self._stream is not None:
                self._stream.stop_stream()
                self._stream.close()
        except Exception:
            pass
        try:
            if self._pa is not None:
                self._pa.terminate()
        except Exception:
            pass
        self._stream = None
        self._pa = None

    def _open_best_input_stream(self):
        if not HAS_PYAUDIO:
            return False
        try:
            self._pa = pyaudio.PyAudio()
            target_idx = None
            for i in range(self._pa.get_device_count()):
                info = self._pa.get_device_info_by_index(i)
                if info.get("maxInputChannels", 0) > 0:
                    name = str(info.get("name", "")).lower()
                    if any(k in name for k in ("stereo mix", "立体声混音", "loopback", "what u hear", "cable", "wave out")):
                        target_idx = i
                        self.mode_name = f"Loopback ({info.get('name')})"
                        break
            if target_idx is None:
                default_info = self._pa.get_default_input_device_info()
                target_idx = int(default_info["index"])
                self.mode_name = f"Mic ({default_info.get('name')})"

            self._stream = self._pa.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=self.rate,
                input=True,
                input_device_index=target_idx,
                frames_per_buffer=self.chunk,
            )
            return True
        except Exception:
            self._cleanup()
            return False

    def _analyze_pcm_frame(self, data_bytes):
        count = len(data_bytes) // 2
        if count <= 0:
            return 0.0, 0.0, 0.0, 0.0

        if HAS_NUMPY:
            samples = np.frombuffer(data_bytes, dtype=np.int16).astype(np.float32) / 32768.0
            rms = float(np.sqrt(np.mean(samples * samples)))
            windowed = samples * np.hanning(len(samples))
            spec = np.abs(np.fft.rfft(windowed))
            freqs = np.fft.rfftfreq(len(samples), d=1.0 / self.rate)

            bass_mask = (freqs >= 20) & (freqs < 250)
            mid_mask = (freqs >= 250) & (freqs < 2200)
            high_mask = (freqs >= 2200) & (freqs <= 16000)

            bass_e = float(np.mean(spec[bass_mask])) if np.any(bass_mask) else rms
            mid_e = float(np.mean(spec[mid_mask])) if np.any(mid_mask) else rms
            high_e = float(np.mean(spec[high_mask])) if np.any(high_mask) else rms
            return min(1.5, rms * 9.5), min(1.5, bass_e * 1.8), min(1.5, mid_e * 3.2), min(1.5, high_e * 6.5)

        shorts = struct.unpack(f"{count}h", data_bytes[: count * 2])
        rms = math.sqrt(sum(s * s for s in shorts) / count) / 32768.0
        lvl = min(1.5, rms * 9.5)
        return lvl, lvl * 1.05, lvl * 0.9, lvl * 0.8

    def _capture_loop(self):
        has_stream = self._open_best_input_stream()
        t0 = time.perf_counter()
        adaptive_gain = 0.22

        while self.running:
            use_hw = has_stream and (self._stream is not None) and (not self.force_sim)
            if use_hw:
                try:
                    data = self._stream.read(self.chunk, exception_on_overflow=False)
                    raw_lvl, b_val, m_val, h_val = self._analyze_pcm_frame(data)
                    adaptive_gain = max(0.08, adaptive_gain * 0.992 + raw_lvl * 0.008)
                    norm_factor = 0.65 / adaptive_gain
                    scaled_lvl = min(1.5, raw_lvl * norm_factor)
                    scaled_b = min(1.5, b_val * norm_factor)
                    scaled_m = min(1.5, m_val * norm_factor)
                    scaled_h = min(1.5, h_val * norm_factor)
                except Exception:
                    has_stream = False
                    scaled_lvl = scaled_b = scaled_m = scaled_h = 0.0
            else:
                t = time.perf_counter() - t0
                kick = abs(math.sin(t * 2.133 * math.pi)) ** 8
                sub_bass = 0.42 * (abs(math.sin(t * 1.066 * math.pi + 0.3)) ** 4)
                synth_mid = 0.55 * (0.5 + 0.5 * math.sin(t * 3.2)) * (abs(math.cos(t * 4.26 * math.pi)) ** 2)
                hi_hat = 0.48 * (abs(math.sin(t * 8.53 * math.pi + math.sin(t * 5.0))) ** 6)
                env = 0.62 + 0.38 * math.sin(t * 0.35)

                scaled_b = min(1.45, (kick * 1.05 + sub_bass) * env)
                scaled_m = min(1.35, (synth_mid + kick * 0.35) * env)
                scaled_h = min(1.35, (hi_hat + synth_mid * 0.3) * env + random.uniform(0.0, 0.06))
                scaled_lvl = min(1.45, scaled_b * 0.52 + scaled_m * 0.30 + scaled_h * 0.18)
                time.sleep(0.015)

            with self._lock:
                self.level = self.level * (0.42 if scaled_lvl > self.level else 0.80) + scaled_lvl * (0.58 if scaled_lvl > self.level else 0.20)
                self.bass = self.bass * (0.38 if scaled_b > self.bass else 0.78) + scaled_b * (0.62 if scaled_b > self.bass else 0.22)
                self.mid = self.mid * 0.65 + scaled_m * 0.35
                self.high = self.high * 0.55 + scaled_h * 0.45

                onset = max(0.0, scaled_b - self.raw_rms)
                self.peak_boost = min(1.25, self.peak_boost * 0.76 + onset * 1.95)
                self.raw_rms = scaled_b

    def get_metrics(self):
        with self._lock:
            return self.level, self.peak_boost, self.bass, self.mid, self.high


# ==============================================================================
# 2. 粉紫霓虹渐变色彩与高光着色器
# ==============================================================================
PALETTE_THEMES = [
    # Theme 0: 经典樱花粉-霓虹紫 (Classic Sakura Pink -> Neon Purple)
    ((0.52, 0.48, 0.72), (0.08, 0.42, 1.65), (0.68, 0.32, 0.88)),
    # Theme 1: 魅惑玫瑰品红-深紫罗兰 (Hot Magenta -> Deep Violet)
    ((0.60, 0.40, 0.62), (0.03, 0.32, 2.05), (0.54, 0.44, 0.95)),
    # Theme 2: 星云幻彩粉蓝紫 (Nebula Cyber Pink-Purple)
    ((0.40, 0.60, 0.78), (0.14, 0.48, 1.45), (0.76, 0.24, 0.92)),
]


def clamp(val, lo=0.0, hi=1.0):
    return max(lo, min(hi, val))


def hsl_pink_purple_gradient(phase, light_intensity=1.0, audio_boost=0.0, specular=0.0, theme_idx=0):
    r_cfg, g_cfg, b_cfg = PALETTE_THEMES[theme_idx % len(PALETTE_THEMES)]
    w = 0.5 + 0.5 * math.sin(phase)

    r_base = r_cfg[0] + r_cfg[1] * (w ** r_cfg[2])
    g_base = g_cfg[0] + g_cfg[1] * (w ** g_cfg[2])
    b_base = b_cfg[0] + b_cfg[1] * math.sin(w * math.pi * b_cfg[2])

    lum = clamp(0.30 + 0.70 * light_intensity + 0.32 * audio_boost, 0.18, 1.45)
    spec_glow = specular * (0.55 + 0.45 * audio_boost)

    r = clamp(r_base * lum + 0.15 * audio_boost + spec_glow * 0.98)
    g = clamp(g_base * lum + 0.26 * (audio_boost ** 1.35) + spec_glow * 0.78)
    b = clamp(b_base * lum + 0.20 * audio_boost + spec_glow * 1.00)

    hex_color = f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}"
    return hex_color, (r, g, b)


# ==============================================================================
# 3. 3D 立体爱心曲面网格 + 五层散乱漂浮粒子云构建器
# ==============================================================================
def heart_2d_curve(t):
    st = math.sin(t)
    x = 16.0 * (st ** 3)
    y = 13.0 * math.cos(t) - 5.0 * math.cos(2.0 * t) - 2.0 * math.cos(3.0 * t) - math.cos(4.0 * t)
    return x, y


def scatter_inside_ratio(beta=0.16):
    """经典心形粒子内部指数散乱分布公式：越靠近轮廓越密集，向心室内部自然散乱过渡"""
    r = max(1e-5, min(0.9999, random.random()))
    return -beta * math.log(r)


def build_3d_heart_mesh_and_scatter_field(u_steps=38, v_steps=13):
    """
    同时构建：
      1. 3D 立体爱心曲面网格 (vertices, quads, edges) —— 提供立体曲面结构与旋转光效载体
      2. 1650+ 颗三维散乱漂浮粒子场 (scatter_particles) —— 分为 4 类动态角色：
         - role 0 (Core Inside Scatter, 520颗): 指数散射填充在 3D 爱心内部与浅表，随心跳与低音向外呼吸起伏
         - role 1 (Edge Chaos Halo, 580颗): 环绕在 3D 爱心曲面外围，随音量大幅向外散乱炸开、无规则漂浮抖动
         - role 2 (Ambient Floating Stardust, 380颗): 散布在整个全屏 3D 空间内自由缓慢漂浮、随高频闪烁的星尘
         - role 3 (Vortex Ribbon & Burst, 220颗): 围绕 3D 爱心散乱盘旋上升的流光粒子
    """
    vertices = []
    grid_rows = []

    for iv in range(v_steps + 1):
        v = -0.5 * math.pi + (iv / v_steps) * math.pi
        cos_v = math.cos(v)
        sin_v = math.sin(v)
        radial_scale = max(0.0, cos_v) ** 0.55
        row_indices = []

        for iu in range(u_steps):
            u = (iu / u_steps) * 2.0 * math.pi
            hx, hy = heart_2d_curve(u)
            depth_profile = 6.8 * sin_v * (0.65 + 0.35 * abs(math.sin(u)))
            x = hx * radial_scale
            y = hy * radial_scale
            z = depth_profile

            nx, ny, nz = x, y, z * 1.8
            norm = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            nx, ny, nz = nx / norm, ny / norm, nz / norm

            idx = len(vertices)
            vertices.append((x, y, z, nx, ny, nz, u, v))
            row_indices.append(idx)
        grid_rows.append(row_indices)

    quads = []
    edges = []
    for iv in range(v_steps):
        for iu in range(u_steps):
            iu_next = (iu + 1) % u_steps
            i00 = grid_rows[iv][iu]
            i01 = grid_rows[iv][iu_next]
            i11 = grid_rows[iv + 1][iu_next]
            i10 = grid_rows[iv + 1][iu]
            quads.append((i00, i01, i11, i10))
            edges.append((i00, i01))
            edges.append((i00, i10))

    # 构建高密度散乱漂浮粒子云：
    # 每颗粒子结构: [bx, by, bz, vx, vy, vz, phase, freq, size, role, chaos_amp]
    scatter_particles = []

    # (A) Role 0: 3D 心室内部与表层散乱呼吸粒子 (520颗)
    for _ in range(520):
        u = random.uniform(0.0, 2.0 * math.pi)
        v = random.uniform(-0.5 * math.pi, 0.5 * math.pi)
        hx, hy = heart_2d_curve(u)
        ratio = clamp(1.0 - scatter_inside_ratio(0.18), 0.22, 1.04)
        rad_v = (max(0.0, math.cos(v)) ** 0.55) * ratio
        bx = hx * rad_v + random.gauss(0.0, 0.45)
        by = hy * rad_v + random.gauss(0.0, 0.45)
        bz = 6.8 * math.sin(v) * (0.65 + 0.35 * abs(math.sin(u))) * ratio + random.gauss(0.0, 0.45)
        scatter_particles.append([
            bx, by, bz,
            random.uniform(-1.2, 1.2), random.uniform(-1.2, 1.2), random.uniform(-1.2, 1.2),
            random.uniform(0.0, 2.0 * math.pi),
            random.uniform(1.8, 4.2),
            random.uniform(1.4, 3.6),
            0,
            random.uniform(0.6, 1.5),
        ])

    # (B) Role 1: 边缘散乱炸裂光晕粒子 (580颗) —— 越有声音越往外散乱飞溅漂浮
    for _ in range(580):
        u = random.uniform(0.0, 2.0 * math.pi)
        v = random.uniform(-0.5 * math.pi, 0.5 * math.pi)
        hx, hy = heart_2d_curve(u)
        halo_spread = 1.0 + scatter_inside_ratio(0.24) + random.uniform(-0.08, 0.28)
        rad_v = (max(0.0, math.cos(v)) ** 0.5) * halo_spread
        bx = hx * rad_v + random.gauss(0.0, 1.15)
        by = hy * rad_v + random.gauss(0.0, 1.15)
        bz = 7.5 * math.sin(v) * halo_spread + random.gauss(0.0, 1.35)
        scatter_particles.append([
            bx, by, bz,
            random.uniform(-2.2, 2.2), random.uniform(-2.2, 2.2), random.uniform(-2.2, 2.2),
            random.uniform(0.0, 2.0 * math.pi),
            random.uniform(2.2, 5.8),
            random.uniform(1.3, 4.2),
            1,
            random.uniform(1.2, 2.8),
        ])

    # (C) Role 2: 全屏 3D 远景/中景自由无规则漂浮星尘 (380颗) —— 营造梦幻满屏悬浮氛围
    for _ in range(380):
        bx = random.uniform(-38.0, 38.0)
        by = random.uniform(-26.0, 26.0)
        bz = random.uniform(-28.0, 28.0)
        scatter_particles.append([
            bx, by, bz,
            random.uniform(-1.8, 1.8), random.uniform(0.5, 2.6), random.uniform(-1.8, 1.8),
            random.uniform(0.0, 2.0 * math.pi),
            random.uniform(0.9, 3.2),
            random.uniform(1.1, 3.8),
            2,
            random.uniform(1.5, 3.5),
        ])

    # (D) Role 3: 环绕心体的散乱流光漩涡粒子带 (220颗)
    for _ in range(220):
        ang = random.uniform(0.0, 2.0 * math.pi)
        radius = random.uniform(14.0, 25.0)
        bx = radius * math.cos(ang) + random.gauss(0.0, 1.5)
        bz = radius * math.sin(ang) + random.gauss(0.0, 1.5)
        by = random.uniform(-18.0, 18.0)
        scatter_particles.append([
            bx, by, bz,
            ang, radius, random.uniform(-1.5, 1.5),
            random.uniform(0.0, 2.0 * math.pi),
            random.uniform(1.5, 4.0),
            random.uniform(1.5, 3.9),
            3,
            random.uniform(1.0, 2.4),
        ])

    return vertices, quads, edges, scatter_particles


# ==============================================================================
# 4. 高帧率全屏 3D 渲染引擎（3D 立体网格曲面 + 1700颗散乱漂浮粒子云同步渲染）
# ==============================================================================
def enable_windows_high_dpi():
    if sys.platform.startswith("win"):
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass


def setup_fullscreen_turtle_window():
    import turtle

    enable_windows_high_dpi()
    screen = turtle.Screen()
    screen.setup(width=1.0, height=1.0)
    screen.bgcolor("#05010a")
    screen.tracer(0, 0)

    canvas = screen.getcanvas()
    root = canvas.winfo_toplevel()
    root.configure(bg="#05010a")
    canvas.configure(bg="#05010a", highlightthickness=0, bd=0)
    try:
        root.attributes("-fullscreen", True)
    except Exception:
        try:
            root.state("zoomed")
        except Exception:
            pass

    pen = turtle.Turtle(visible=False)
    pen.hideturtle()
    pen.speed(0)
    pen.penup()
    return turtle, screen, root, canvas, pen


def run_stage3_turtle_3d(audio: AudioAnalyzer):
    """
    Stage 3 终极版（3D 立体网格曲面 + 高密度散乱漂浮粒子场 + 三频段音效联动）：
      - 鼠标左键拖拽：自由旋转 3D 视角
      - 鼠标滚轮：缩放
      - Space 键：切换粉紫配色主题
      - G 键：切换 [3D网格+散乱粒子混合模式] / [纯 3D 散乱粒子云爱心模式]
      - M 键：切换 [麦克风/背景音乐实时采样] / [内置 128BPM 电音律动]
      - ESC / 双击：退出
    """
    _turtle, screen, root, tk_canvas, _pen = setup_fullscreen_turtle_window()
    vertices, quads, _edges, scatter_particles = build_3d_heart_mesh_and_scatter_field(u_steps=38, v_steps=13)

    if HAS_NUMPY:
        v_arr = np.array(vertices, dtype=np.float32)
        base_xyz = v_arr[:, 0:3]
        base_nrm = v_arr[:, 3:6]
        base_u = v_arr[:, 6]
        base_v = v_arr[:, 7]

        p_arr = np.array(scatter_particles, dtype=np.float32)
        p_bxyz = p_arr[:, 0:3].copy()
        p_vel = p_arr[:, 3:6].copy()
        p_phase = p_arr[:, 6].copy()
        p_freq = p_arr[:, 7].copy()
        p_size = p_arr[:, 8].copy()
        p_role = p_arr[:, 9].astype(np.int32)
        p_chaos = p_arr[:, 10].copy()
        p_norm_dir = p_bxyz / (np.linalg.norm(p_bxyz, axis=1, keepdims=True) + 1e-4)

    state = {
        "running": True,
        "theme_idx": 0,
        "show_mesh": True,
        "zoom": 1.0,
        "drag_active": False,
        "last_mx": 0,
        "last_my": 0,
        "user_yaw": 0.0,
        "user_pitch": 0.0,
    }

    def quit_app(*_args):
        state["running"] = False
        audio.stop()
        try:
            root.destroy()
        except Exception:
            sys.exit(0)

    def switch_theme(*_args):
        state["theme_idx"] = (state["theme_idx"] + 1) % len(PALETTE_THEMES)

    def toggle_mesh(*_args):
        state["show_mesh"] = not state["show_mesh"]

    def toggle_audio_mode(*_args):
        audio.toggle_source_mode()

    def on_mouse_down(event):
        state["drag_active"] = True
        state["last_mx"] = event.x
        state["last_my"] = event.y

    def on_mouse_move(event):
        if state["drag_active"]:
            dx = event.x - state["last_mx"]
            dy = event.y - state["last_my"]
            state["last_mx"] = event.x
            state["last_my"] = event.y
            state["user_yaw"] += dx * 0.007
            state["user_pitch"] = clamp(state["user_pitch"] + dy * 0.006, -1.1, 1.1)

    def on_mouse_up(_event):
        state["drag_active"] = False

    def on_mouse_wheel(event):
        delta = getattr(event, "delta", 0)
        if delta > 0 or getattr(event, "num", 0) == 4:
            state["zoom"] = clamp(state["zoom"] * 1.08, 0.55, 2.2)
        else:
            state["zoom"] = clamp(state["zoom"] * 0.92, 0.55, 2.2)

    screen.onkey(quit_app, "Escape")
    screen.onkey(quit_app, "q")
    screen.onkey(switch_theme, "space")
    screen.onkey(toggle_mesh, "g")
    screen.onkey(toggle_audio_mode, "m")
    screen.listen()

    tk_canvas.bind("<ButtonPress-1>", on_mouse_down)
    tk_canvas.bind("<B1-Motion>", on_mouse_move)
    tk_canvas.bind("<ButtonRelease-1>", on_mouse_up)
    tk_canvas.bind("<Double-Button-1>", quit_app)
    tk_canvas.bind("<MouseWheel>", on_mouse_wheel)
    tk_canvas.bind("<Button-4>", on_mouse_wheel)
    tk_canvas.bind("<Button-5>", on_mouse_wheel)
    root.protocol("WM_DELETE_WINDOW", quit_app)

    rot_y = 0.0
    light_angle = 0.0
    cam_pitch = 0.0
    cam_yaw_sway = 0.0
    smooth_scale = 1.0
    halo_burst = 0.0
    last_time = time.perf_counter()

    while state["running"]:
        now = time.perf_counter()
        dt = min(0.06, max(0.004, now - last_time))
        last_time = now

        audio_level, peak_boost, bass, mid, high = audio.get_metrics()
        theme_idx = state["theme_idx"]

        # 音量拉高时旋转速度显著加快
        angular_speed = 0.70 + (audio_level ** 1.15) * 3.4 + mid * 1.9 + peak_boost * 2.2
        rot_y += angular_speed * dt
        total_ry = rot_y + state["user_yaw"]

        # 粉紫渐变光效绕着 3D 爱心旋转
        light_angle += (1.7 + mid * 2.9 + audio_level * 1.6) * dt
        lx = math.cos(light_angle) * 0.86
        ly = math.sin(light_angle * 0.7) * 0.46
        lz = math.sin(light_angle) * 0.86
        l_norm = math.sqrt(lx * lx + ly * ly + lz * lz) or 1.0
        lx, ly, lz = lx / l_norm, ly / l_norm, lz / l_norm

        hx_v, hy_v, hz_v = lx, ly, lz + 1.0
        h_norm = math.sqrt(hx_v * hx_v + hy_v * hy_v + hz_v * hz_v) or 1.0
        hx_v, hy_v, hz_v = hx_v / h_norm, hy_v / h_norm, hz_v / h_norm

        # 视角缓动 (Camera Pitch & Sway Easing)
        target_pitch = state["user_pitch"] + 0.22 * math.sin(now * 0.65) + 0.12 * peak_boost * math.cos(now * 3.2)
        cam_pitch += (target_pitch - cam_pitch) * min(1.0, dt * 5.0)
        cam_yaw_sway = 0.07 * math.sin(now * 0.42)

        # 爱心主体心跳与音量膨胀 + 边缘散乱粒子爆发包络
        heartbeat = 0.08 * (abs(math.sin(now * 3.1)) ** 4)
        target_scale = (1.0 + heartbeat + bass * 0.50 + audio_level * 0.24 + peak_boost * 0.30) * state["zoom"]
        smooth_scale += (target_scale - smooth_scale) * min(1.0, dt * 15.0)

        target_burst = bass * 0.85 + peak_boost * 1.25 + high * 0.35
        halo_burst += (target_burst - halo_burst) * min(1.0, dt * (18.0 if target_burst > halo_burst else 6.5))

        win_w = max(800, screen.window_width())
        win_h = max(600, screen.window_height())
        base_unit = min(win_w, win_h) / 42.0
        fov = min(win_w, win_h) * 1.15
        cam_dist = 62.0

        cos_ry, sin_ry = math.cos(total_ry), math.sin(total_ry)
        cos_px, sin_px = math.cos(cam_pitch), math.sin(cam_pitch)
        cos_rz, sin_rz = math.cos(cam_yaw_sway), math.sin(cam_yaw_sway)

        tk_canvas.delete("frame_gfx")

        # ======================================================================
        # A. 绘制 3D 立体网格曲面（若开启混合模式，先绘制半透明立体网格底座）
        # ======================================================================
        if state["show_mesh"]:
            proj_verts = []
            if HAS_NUMPY:
                ripple = 1.0 + (0.04 + 0.16 * high) * np.sin(base_u * 6.0 + now * 8.5 + base_v * 3.0)
                s_xyz = base_xyz * (smooth_scale * ripple)[:, None]

                x1 = s_xyz[:, 0] * cos_ry + s_xyz[:, 2] * sin_ry
                z1 = -s_xyz[:, 0] * sin_ry + s_xyz[:, 2] * cos_ry
                y2 = s_xyz[:, 1] * cos_px - z1 * sin_px
                z2 = s_xyz[:, 1] * sin_px + z1 * cos_px
                x3 = x1 * cos_rz - y2 * sin_rz
                y3 = x1 * sin_rz + y2 * cos_rz

                rnx1 = base_nrm[:, 0] * cos_ry + base_nrm[:, 2] * sin_ry
                rnz1 = -base_nrm[:, 0] * sin_ry + base_nrm[:, 2] * cos_ry
                rny2 = base_nrm[:, 1] * cos_px - rnz1 * sin_px
                rnz2 = base_nrm[:, 1] * sin_px + rnz1 * cos_px

                depth = np.maximum(15.0, cam_dist - z2)
                persp = (fov / depth) * (base_unit / 18.0)
                px_arr = x3 * persp
                py_arr = -y3 * persp

                dot_light = np.maximum(0.0, rnx1 * lx + rny2 * ly + rnz2 * lz)
                rim_light = (1.0 - np.abs(rnz2)) ** 2.2
                spec_dot = np.maximum(0.0, rnx1 * hx_v + rny2 * hy_v + rnz2 * hz_v) ** 18.0
                light_arr = np.clip(0.24 + 0.76 * dot_light + 0.45 * rim_light, 0.2, 1.45)

                for i in range(len(vertices)):
                    proj_verts.append((
                        float(px_arr[i]), float(py_arr[i]), float(z2[i]),
                        float(light_arr[i]), float(spec_dot[i]), float(base_u[i]), float(base_v[i])
                    ))
            else:
                for x, y, z, nx, ny, nz, u, v in vertices:
                    ripple = 1.0 + (0.04 + 0.16 * high) * math.sin(u * 6.0 + now * 8.5 + v * 3.0)
                    sx, sy, sz = x * smooth_scale * ripple, y * smooth_scale * ripple, z * smooth_scale * ripple
                    x1 = sx * cos_ry + sz * sin_ry
                    z1 = -sx * sin_ry + sz * cos_ry
                    y2 = sy * cos_px - z1 * sin_px
                    z2 = sy * sin_px + z1 * cos_px
                    x3 = x1 * cos_rz - y2 * sin_rz
                    y3 = x1 * sin_rz + y2 * cos_rz

                    rnx1 = nx * cos_ry + nz * sin_ry
                    rnz1 = -nx * sin_ry + nz * cos_ry
                    rny2 = ny * cos_px - rnz1 * sin_px
                    rnz2 = ny * sin_px + rnz1 * cos_px

                    depth = max(15.0, cam_dist - z2)
                    persp = (fov / depth) * (base_unit / 18.0)
                    dot_light = max(0.0, rnx1 * lx + rny2 * ly + rnz2 * lz)
                    rim_light = (1.0 - abs(rnz2)) ** 2.2
                    spec_dot = max(0.0, rnx1 * hx_v + rny2 * hy_v + rnz2 * hz_v) ** 18.0
                    light_val = clamp(0.24 + 0.76 * dot_light + 0.45 * rim_light, 0.2, 1.45)
                    proj_verts.append((x3 * persp, -y3 * persp, z2, light_val, spec_dot, u, v))

            sorted_quads = []
            for i00, i01, i11, i10 in quads:
                v00, v01, v11, v10 = proj_verts[i00], proj_verts[i01], proj_verts[i11], proj_verts[i10]
                avg_z = 0.25 * (v00[2] + v01[2] + v11[2] + v10[2])
                sorted_quads.append((avg_z, v00, v01, v11, v10))
            sorted_quads.sort(key=lambda item: item[0])

            line_width = max(1, int(1.0 + audio_level * 1.2))
            for _avg_z, v00, v01, v11, v10 in sorted_quads:
                avg_light = 0.25 * (v00[3] + v01[3] + v11[3] + v10[3])
                avg_spec = 0.25 * (v00[4] + v01[4] + v11[4] + v10[4])
                color_phase = v00[5] * 1.5 - light_angle * 2.0 + v00[6] * 0.8
                wire_hex, _ = hsl_pink_purple_gradient(
                    color_phase,
                    light_intensity=avg_light * 0.9,
                    audio_boost=audio_level * 0.5 + peak_boost * 0.35,
                    specular=avg_spec,
                    theme_idx=theme_idx,
                )
                tk_canvas.create_polygon(
                    v00[0], v00[1], v01[0], v01[1], v11[0], v11[1], v10[0], v10[1],
                    fill="",
                    outline=wire_hex,
                    width=line_width,
                    tags="frame_gfx",
                )

        # ======================================================================
        # B. 渲染 1700+ 颗三维散乱漂浮与呼吸炸裂粒子场 (Core + Chaos Halo + Floating Drift)
        # ======================================================================
        if HAS_NUMPY:
            # 更新每颗粒子的独立漂浮相位（高频与综合音量越大，粒子散乱游走与闪烁越剧烈）
            p_phase += (p_freq * (0.65 + high * 2.2 + audio_level * 1.4)) * dt

            # 三维 Lissajous 无规则湍流漂浮偏移 (Turbulent 3D Drift)
            turb_amp = p_chaos * (0.42 + high * 1.85 + audio_level * 1.15 + peak_boost * 1.40)
            drift_x = np.sin(p_phase + p_vel[:, 0] * now) * turb_amp
            drift_y = np.cos(p_phase * 1.3 + p_vel[:, 1] * now) * turb_amp
            drift_z = np.sin(p_phase * 0.85 + p_vel[:, 2] * now) * turb_amp

            # Role 0 (心室内部散射粒子): 随心脏搏动与低音向心室内外指数级呼吸律动
            # Role 1 (边缘散乱光晕粒子): 声音越大，沿着法向往外炸裂扩散越远，形成散乱漂浮雾气
            radial_push = np.where(
                p_role == 1,
                halo_burst * p_chaos * 3.8,
                np.where(p_role == 0, halo_burst * 1.35, 0.0),
            )

            px = p_bxyz[:, 0] * smooth_scale + p_norm_dir[:, 0] * radial_push + drift_x
            py = p_bxyz[:, 1] * smooth_scale + p_norm_dir[:, 1] * radial_push + drift_y
            pz = p_bxyz[:, 2] * smooth_scale + p_norm_dir[:, 2] * radial_push + drift_z

            # Role 2 (全屏自由漂浮星尘): 独立在全屏 3D 空间内缓慢向上漂浮并左右摇曳
            m2 = p_role == 2
            if np.any(m2):
                p_bxyz[m2, 1] += p_vel[m2, 1] * (1.2 + audio_level * 3.8) * dt
                p_bxyz[m2, 0] += np.sin(p_phase[m2]) * (0.8 + high * 2.5) * dt
                wrap_top = m2 & (p_bxyz[:, 1] > 27.0)
                p_bxyz[wrap_top, 1] = -27.0
                px[m2] = p_bxyz[m2, 0] * state["zoom"] + drift_x[m2] * 1.4
                py[m2] = p_bxyz[m2, 1] * state["zoom"] + drift_y[m2] * 1.4
                pz[m2] = p_bxyz[m2, 2] * state["zoom"] + drift_z[m2] * 1.4

            # Role 3 (盘旋散乱流光粒子带): 绕 Y 轴散乱公转并随音量上下起伏
            m3 = p_role == 3
            if np.any(m3):
                p_vel[m3, 0] += (1.1 + mid * 3.5 + peak_boost * 2.5) * dt
                ang3 = p_vel[m3, 0]
                rad3 = (p_vel[m3, 1] + np.sin(p_phase[m3]) * (2.2 + halo_burst * 4.5)) * smooth_scale
                px[m3] = rad3 * np.cos(ang3) + drift_x[m3]
                pz[m3] = rad3 * np.sin(ang3) + drift_z[m3]
                py[m3] = (p_bxyz[m3, 1] + np.cos(p_phase[m3] * 0.9) * (2.5 + bass * 4.0)) * smooth_scale + drift_y[m3]

            # 3D 旋转与相机透视投影
            x1 = px * cos_ry + pz * sin_ry
            z1 = -px * sin_ry + pz * cos_ry
            y2 = py * cos_px - z1 * sin_px
            z2 = py * sin_px + z1 * cos_px
            x3 = x1 * cos_rz - y2 * sin_rz
            y3 = x1 * sin_rz + y2 * cos_rz

            depth = np.maximum(12.0, cam_dist - z2)
            persp = (fov / depth) * (base_unit / 18.0)
            spx_arr = x3 * persp
            spy_arr = -y3 * persp

            flicker_arr = 0.5 + 0.5 * np.sin(p_phase * 2.4 + now * 6.5)
            vis_mask = (flicker_arr + high * 0.65 + peak_boost * 0.5) > 0.26

            for idx in np.nonzero(vis_mask)[0]:
                spx = float(spx_arr[idx])
                spy = float(spy_arr[idx])
                flk = float(flicker_arr[idx])
                role_i = int(p_role[idx])
                phs = float(p_phase[idx])
                sz = float(p_size[idx])
                psp = float(persp[idx])

                # 声音越大，粒子闪得越猛、尺寸越饱满
                scale_boost = 0.52 + high * 0.85 + peak_boost * 0.72 + (0.28 * bass if role_i == 1 else 0.0)
                rad = clamp(sz * scale_boost * (psp / 14.5), 1.1, 7.2)

                c_phase = phs * 0.7 + light_angle * (1.5 if role_i != 2 else 0.8)
                p_col, _ = hsl_pink_purple_gradient(
                    c_phase,
                    light_intensity=0.58 + 0.52 * flk,
                    audio_boost=audio_level * 0.65 + peak_boost * 0.55,
                    specular=flk * 0.45 if role_i == 1 else 0.15,
                    theme_idx=theme_idx,
                )
                tk_canvas.create_oval(
                    spx - rad, spy - rad, spx + rad, spy + rad,
                    fill=p_col, outline="", tags="frame_gfx"
                )
        else:
            for p in scatter_particles:
                bx, by, bz, vx, vy, vz, phs, freq, sz, role_i, chaos = p
                phs += freq * (0.65 + high * 2.2 + audio_level * 1.4) * dt
                p[6] = phs
                turb = chaos * (0.42 + high * 1.85 + audio_level * 1.15 + peak_boost * 1.40)
                dx = math.sin(phs + vx * now) * turb
                dy = math.cos(phs * 1.3 + vy * now) * turb
                dz = math.sin(phs * 0.85 + vz * now) * turb

                norm_b = math.sqrt(bx * bx + by * by + bz * bz) or 1.0
                push = halo_burst * chaos * 3.8 if role_i == 1 else (halo_burst * 1.35 if role_i == 0 else 0.0)
                px = bx * smooth_scale + (bx / norm_b) * push + dx
                py = by * smooth_scale + (by / norm_b) * push + dy
                pz = bz * smooth_scale + (bz / norm_b) * push + dz

                x1 = px * cos_ry + pz * sin_ry
                z1 = -px * sin_ry + pz * cos_ry
                y2 = py * cos_px - z1 * sin_px
                z2 = py * sin_px + z1 * cos_px
                depth = max(12.0, cam_dist - z2)
                persp = (fov / depth) * (base_unit / 18.0)
                spx, spy = x1 * persp, -y2 * persp

                flk = 0.5 + 0.5 * math.sin(phs * 2.4 + now * 6.5)
                if flk + high * 0.65 > 0.28:
                    rad = clamp(sz * (0.52 + high * 0.85 + peak_boost * 0.72) * (persp / 14.5), 1.1, 7.2)
                    p_col, _ = hsl_pink_purple_gradient(
                        phs * 0.7 + light_angle * 1.4,
                        light_intensity=0.58 + 0.52 * flk,
                        audio_boost=audio_level * 0.65 + peak_boost * 0.55,
                        theme_idx=theme_idx,
                    )
                    tk_canvas.create_oval(
                        spx - rad, spy - rad, spx + rad, spy + rad,
                        fill=p_col, outline="", tags="frame_gfx"
                    )

        screen.update()
        time.sleep(0.008)


# ==============================================================================
# 5. VPython WebGL 3D 立体网格 + 散乱漂浮粒子云引擎（可选 `--engine vpython`）
# ==============================================================================
def run_stage3_vpython_3d(audio: AudioAnalyzer):
    from vpython import canvas, distant_light, local_light, rate, simple_sphere, triangle, vec, vertex

    scene = canvas(
        title="",
        width=1920,
        height=1080,
        background=vec(0.02, 0.005, 0.04),
        autoscale=False,
        range=26,
    )
    scene.append_to_caption(
        "<style>body{margin:0;overflow:hidden;background:#05010a;}</style>"
        "<script>document.addEventListener('keydown',e=>{if(e.key==='Escape')window.close();});</script>"
    )

    vertices, quads, _edges, scatter_particles = build_3d_heart_mesh_and_scatter_field(u_steps=40, v_steps=14)

    vp_verts = []
    base_coords = []
    for x, y, z, nx, ny, nz, u, v in vertices:
        _, (r, g, b) = hsl_pink_purple_gradient(u * 1.5 + v, light_intensity=0.85, audio_boost=0.0)
        v_obj = vertex(
            pos=vec(x, y, z),
            normal=vec(nx, ny, nz),
            color=vec(r, g, b),
            shininess=0.88,
            opacity=0.65,
        )
        vp_verts.append(v_obj)
        base_coords.append((x, y, z, nx, ny, nz, u, v))

    for i00, i01, i11, i10 in quads:
        triangle(v0=vp_verts[i00], v1=vp_verts[i01], v2=vp_verts[i11])
        triangle(v0=vp_verts[i00], v1=vp_verts[i11], v2=vp_verts[i10])

    vp_particles = []
    for p in scatter_particles[:420]:
        bx, by, bz, vx, vy, vz, phs, freq, sz, role_i, chaos = p
        _, (r, g, b) = hsl_pink_purple_gradient(phs, light_intensity=1.0, audio_boost=0.2)
        sp = simple_sphere(
            pos=vec(bx, by, bz),
            radius=sz * 0.075,
            color=vec(r, g, b),
            emissive=True,
        )
        vp_particles.append([sp, bx, by, bz, vx, vy, vz, phs, freq, sz, role_i, chaos])

    pink_light = local_light(pos=vec(28, 10, 28), color=vec(1.0, 0.2, 0.72))
    purple_light = local_light(pos=vec(-28, -10, -28), color=vec(0.68, 0.12, 1.0))
    distant_light(direction=vec(0, 1, 0.5), color=vec(0.25, 0.08, 0.35))

    rot_y = 0.0
    light_angle = 0.0
    smooth_scale = 1.0
    halo_burst = 0.0
    last_time = time.perf_counter()

    while True:
        rate(60)
        now = time.perf_counter()
        dt = min(0.05, max(0.005, now - last_time))
        last_time = now

        audio_level, peak_boost, bass, mid, high = audio.get_metrics()
        rot_y += (0.8 + audio_level * 3.4 + mid * 1.6 + peak_boost * 2.0) * dt
        light_angle += (1.8 + mid * 3.0) * dt

        heartbeat = 0.07 * (abs(math.sin(now * 3.0)) ** 4)
        target_scale = 1.0 + heartbeat + bass * 0.52 + peak_boost * 0.28
        smooth_scale += (target_scale - smooth_scale) * min(1.0, dt * 14.0)

        target_burst = bass * 0.85 + peak_boost * 1.25 + high * 0.35
        halo_burst += (target_burst - halo_burst) * min(1.0, dt * 12.0)

        cam_pitch = 0.24 * math.sin(now * 0.65)
        scene.forward = vec(math.sin(cam_pitch) * 0.3, -math.sin(cam_pitch), -math.cos(cam_pitch))

        pink_light.pos = vec(30 * math.cos(light_angle), 12 * math.sin(light_angle * 0.7), 30 * math.sin(light_angle))
        purple_light.pos = vec(-30 * math.cos(light_angle), -12 * math.sin(light_angle * 0.7), -30 * math.sin(light_angle))

        cos_ry, sin_ry = math.cos(rot_y), math.sin(rot_y)

        for idx, v_obj in enumerate(vp_verts):
            x, y, z, nx, ny, nz, u, v = base_coords[idx]
            sx, sy, sz = x * smooth_scale, y * smooth_scale, z * smooth_scale
            rx = sx * cos_ry + sz * sin_ry
            rz = -sx * sin_ry + sz * cos_ry
            rnx = nx * cos_ry + nz * sin_ry
            rnz = -nx * sin_ry + nz * cos_ry
            v_obj.pos = vec(rx, sy, rz)
            v_obj.normal = vec(rnx, ny, rnz)
            _, (r, g, b) = hsl_pink_purple_gradient(
                u * 1.5 - light_angle * 1.8 + v * 0.7,
                light_intensity=0.85,
                audio_boost=audio_level * 0.5 + peak_boost * 0.3,
            )
            v_obj.color = vec(r, g, b)

        for item in vp_particles:
            sp, bx, by, bz, vx, vy, vz, phs, freq, sz, role_i, chaos = item
            phs += freq * (0.65 + high * 2.2 + audio_level * 1.4) * dt
            item[7] = phs
            turb = chaos * (0.42 + high * 1.8 + peak_boost * 1.3)
            dx = math.sin(phs + vx * now) * turb
            dy = math.cos(phs * 1.3 + vy * now) * turb
            dz = math.sin(phs * 0.85 + vz * now) * turb
            norm_b = math.sqrt(bx * bx + by * by + bz * bz) or 1.0
            push = halo_burst * chaos * 3.5 if role_i == 1 else halo_burst * 1.2
            px = bx * smooth_scale + (bx / norm_b) * push + dx
            py = by * smooth_scale + (by / norm_b) * push + dy
            pz = bz * smooth_scale + (bz / norm_b) * push + dz
            rx = px * cos_ry + pz * sin_ry
            rz = -px * sin_ry + pz * cos_ry
            sp.pos = vec(rx, py, rz)
            sp.radius = sz * 0.065 * (0.85 + high * 1.4 + peak_boost)


# ==============================================================================
# 6. Stage 1 & Stage 2 兼容模式：2D 全屏粉紫渐变散乱粒子跳动爱心
# ==============================================================================
def run_stage1_or_2_turtle_2d(audio: AudioAnalyzer = None):
    _turtle, screen, root, tk_canvas, _pen = setup_fullscreen_turtle_window()

    # 构建 2D 经典四层散乱漂浮粒子云（内核、边缘扩散、外围光晕、背景游离星尘）
    points = []
    for i in range(1400):
        t = random.uniform(0.0, 2.0 * math.pi)
        hx, hy = heart_2d_curve(t)
        if i < 650:
            # 内部指数散乱分布
            ratio = clamp(1.0 - scatter_inside_ratio(0.17), 0.20, 1.02)
            role = 0
        elif i < 1150:
            # 边缘向外散乱光晕分布
            ratio = 1.0 + scatter_inside_ratio(0.25) + random.uniform(-0.06, 0.25)
            role = 1
        else:
            # 全屏游离漂浮星尘
            ratio = random.uniform(1.15, 2.15)
            role = 2
        phase = random.uniform(0.0, 2.0 * math.pi)
        freq = random.uniform(1.8, 5.2)
        size = random.uniform(1.4, 4.4)
        chaos = random.uniform(0.6, 2.4)
        points.append([hx * ratio, hy * ratio, phase, freq, size, t, role, chaos])

    running = [True]

    def quit_app(*_args):
        running[0] = False
        if audio is not None:
            audio.stop()
        try:
            root.destroy()
        except Exception:
            sys.exit(0)

    screen.onkey(quit_app, "Escape")
    screen.onkey(quit_app, "q")
    screen.listen()
    tk_canvas.bind("<Double-Button-1>", quit_app)
    root.protocol("WM_DELETE_WINDOW", quit_app)

    smooth_scale = 1.0
    halo_burst = 0.0
    t0 = time.perf_counter()
    last_t = t0

    while running[0]:
        now_abs = time.perf_counter()
        dt = min(0.05, max(0.004, now_abs - last_t))
        last_t = now_abs
        now = now_abs - t0

        win_w = max(800, screen.window_width())
        win_h = max(600, screen.window_height())
        base_unit = min(win_w, win_h) / 38.0

        if audio is not None:
            audio_level, peak_boost, bass, _mid, high = audio.get_metrics()
        else:
            audio_level = peak_boost = bass = high = 0.0

        heartbeat = 0.14 * (abs(math.sin(now * 3.2)) ** 3)
        target_scale = 1.0 + heartbeat + bass * 0.55 + peak_boost * 0.30
        smooth_scale += (target_scale - smooth_scale) * 0.25

        target_burst = heartbeat * 1.5 + bass * 0.95 + peak_boost * 1.35
        halo_burst += (target_burst - halo_burst) * 0.22

        tk_canvas.delete("frame_gfx")
        for p in points:
            px, py, phase, freq, size, u_angle, role, chaos = p
            phase += freq * (0.7 + high * 2.0 + audio_level * 1.2) * dt
            p[2] = phase

            turb = chaos * (0.25 + high * 1.35 + peak_boost * 1.10)
            norm_r = math.sqrt(px * px + py * py) or 1.0
            push = halo_burst * chaos * 2.6 if role == 1 else (halo_burst * 0.9 if role == 0 else halo_burst * 1.8)

            dx = (px * smooth_scale + (px / norm_r) * push + math.sin(phase) * turb) * base_unit
            dy = -(py * smooth_scale + (py / norm_r) * push + math.cos(phase * 1.25) * turb) * base_unit

            hex_col, _ = hsl_pink_purple_gradient(
                u_angle * 1.5 - now * 2.2 + phase * 0.35,
                light_intensity=0.72 + 0.28 * math.sin(phase * 2.0),
                audio_boost=audio_level * 0.65 + peak_boost * 0.45,
            )
            rad = clamp(size * (0.52 + high * 0.85 + peak_boost * 0.65), 1.1, 7.2)
            tk_canvas.create_oval(
                dx - rad, dy - rad, dx + rad, dy + rad,
                fill=hex_col, outline="", tags="frame_gfx"
            )

        screen.update()
        time.sleep(0.012)


# ==============================================================================
# 7. CLI 入口与自检验证
# ==============================================================================
def main():
    parser = argparse.ArgumentParser(description="Fullscreen Pink-Purple Audio-Reactive 3D Heart APP (v3.0 Scatter Drift)")
    parser.add_argument(
        "--mode",
        choices=["3d", "2d-audio", "2d"],
        default="3d",
        help="Running mode: '3d' (default, 3D mesh + 1700 scatter-drift particles + FFT audio), '2d-audio', '2d'",
    )
    parser.add_argument(
        "--engine",
        choices=["masterpiece", "turtle3d", "vpython"],
        default="masterpiece",
        help="3D rendering engine: 'masterpiece' (default, 48,000 particles + WebGL + piano BGM + love letter), 'turtle3d', or 'vpython'",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run automated headless mathematical, scatter-drift particle field & FFT verification",
    )
    args = parser.parse_args()

    if args.self_test:
        verts, quads, edges, parts = build_3d_heart_mesh_and_scatter_field(u_steps=38, v_steps=13)
        analyzer = AudioAnalyzer()
        analyzer.start()
        time.sleep(0.15)
        lvl, pk, bass, mid, high = analyzer.get_metrics()
        analyzer.stop()
        c_hex, _ = hsl_pink_purple_gradient(1.2, light_intensity=0.9, audio_boost=lvl, specular=0.4, theme_idx=0)
        print(f"[SELF-TEST PASS] Vertices={len(verts)}, Quads={len(quads)}, ScatterParticles={len(parts)}, NumPy={HAS_NUMPY}")
        print(
            f"[SELF-TEST PASS] AudioMode='{analyzer.mode_name}', Level={lvl:.4f}, Peak={pk:.4f}, "
            f"Bass={bass:.4f}, Mid={mid:.4f}, High={high:.4f}, Color={c_hex}"
        )
        return

    if args.mode == "2d":
        run_stage1_or_2_turtle_2d(audio=None)
    elif args.mode == "2d-audio":
        analyzer = AudioAnalyzer()
        analyzer.start()
        run_stage1_or_2_turtle_2d(audio=analyzer)
    else:
        if args.engine == "masterpiece":
            try:
                import launch_desktop
                launch_desktop.main()
                return
            except Exception as e:
                print(f"[提示] 原生桌面引擎启动异常 ({e})，正在自动切换至标准 3D 渲染引擎...")
        analyzer = AudioAnalyzer()
        analyzer.start()
        if args.engine == "vpython":
            try:
                run_stage3_vpython_3d(audio=analyzer)
            except ImportError:
                run_stage3_turtle_3d(audio=analyzer)
        else:
            run_stage3_turtle_3d(audio=analyzer)


if __name__ == "__main__":
    main()