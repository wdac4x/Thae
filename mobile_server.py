#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mobile_server.py - 《光年之约》 手机端真机体验与安装服务
================================================================================
P04: 每次启动按当前局域网 IP 动态重生成 mobile_qr.png（换 Wi-Fi 也永远有效）
P05: HTTPS 自签证书位于 certs/lightyear.crt + lightyear.key（缺失时自动跳过
     HTTPS 并给出提示；证书生成命令见 docs/测试记录.md）
P12: 多级 IP 探测链，探测失败显著警告，绝不静默退化 127.0.0.1
================================================================================
"""

import functools
import http.server
import os
import socket
import socketserver
import ssl
import threading
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.abspath(os.path.join(BASE_DIR, "mobile_app"))
CERT_PATH = os.path.join(BASE_DIR, "certs", "lightyear.crt")
KEY_PATH = os.path.join(BASE_DIR, "certs", "lightyear.key")
HTTP_PORT = 8088
HTTPS_PORT = 8443


def probe_ip_candidates():
    """多级 IP 探测链：UDP 路由探测 → 主机名解析 → 接口地址枚举"""
    candidates = []

    for probe_host in ("8.8.8.8", "1.1.1.1", "223.5.5.5"):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(1.0)
        try:
            s.connect((probe_host, 53))
            ip = s.getsockname()[0]
            if ip and not ip.startswith("127."):
                candidates.append(ip)
        except OSError:
            pass
        finally:
            s.close()

    try:
        host_ip = socket.gethostbyname(socket.gethostname())
        if host_ip and not host_ip.startswith("127."):
            candidates.append(host_ip)
    except OSError:
        pass

    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip and not ip.startswith("127."):
                candidates.append(ip)
    except OSError:
        pass

    seen = set()
    unique = []
    for ip in candidates:
        if ip not in seen:
            seen.add(ip)
            unique.append(ip)
    return unique


def get_local_ip():
    """P12: 探测失败返回 None，绝不静默退化 127.0.0.1"""
    ips = probe_ip_candidates()
    return ips[0] if ips else None


def regenerate_qr(url):
    """P04: 用当前 URL 重生成二维码 PNG + 控制台 ASCII 码"""
    try:
        import qrcode
        qr = qrcode.QRCode(version=1, box_size=8, border=2)
        qr.add_data(url)
        qr.make(fit=True)
        qr_path = os.path.join(BASE_DIR, "mobile_qr.png")
        qr.make_image(fill_color="black", back_color="white").save(qr_path)
        print(f"  [二维码已更新] {qr_path}")
        qr2 = qrcode.QRCode()
        qr2.add_data(url)
        qr2.print_ascii(invert=True)
        return True
    except Exception as e:
        print(f"  [二维码生成跳过: {e}]")
        return False


def find_cert_files():
    """P05: 定位自签证书文件（缺失则跳过 HTTPS 并提示）"""
    if os.path.exists(CERT_PATH) and os.path.exists(KEY_PATH):
        return CERT_PATH, KEY_PATH
    print("  [P05 提示] 未发现 HTTPS 证书（certs/lightyear.crt + lightyear.key），HTTPS 已跳过。")
    print("            生成命令见 docs/测试记录.md；或直接使用 HTTP 链接。")
    return None, None


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    """仅静默日志与 PWA 响应头；请求路径安全由 Python 标准库 translate_path 保证"""

    def log_message(self, format, *args):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


def run_server(port, use_ssl=False):
    socketserver.TCPServer.allow_reuse_address = True
    handler = functools.partial(QuietHandler, directory=WEB_DIR)
    httpd = socketserver.ThreadingTCPServer(("", port), handler)
    if use_ssl:
        cert, key = find_cert_files()
        if not cert:
            print("  [HTTPS 已跳过] 缺少证书文件。")
            return
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(cert, key)
        httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
    httpd.serve_forever()


def main():
    print("=" * 72)
    print("        《光年之约 (Lightyear Vow)》 手机端真机服务已启动")
    print("=" * 72)

    local_ip = get_local_ip()
    if not local_ip:
        print("  [P12 警告] 未能探测到局域网 IP！请检查网络后重跑本脚本。")
        local_ip = "127.0.0.1"  # 显式兜底（伴随显著警告，不静默）

    http_url = f"http://{local_ip}:{HTTP_PORT}/"
    https_url = f"https://{local_ip}:{HTTPS_PORT}/"

    print(f"  局域网 IP 探测结果: {probe_ip_candidates()}")
    print("-" * 72)
    print(f"  [Android / Windows 浏览器]  HTTP : {http_url}")
    print(f"  [iPhone 推荐·陀螺仪可用]   HTTPS: {https_url}")
    print("-" * 72)
    print("  iPhone 使用步骤：")
    print("   1. Safari 打开 HTTPS 链接 → 证书警告时「显示详细信息」→「访问此网站」")
    print("      （自签证书仅限局域网使用；信任后即获得安全上下文）")
    print("   2. 分享 → 添加到主屏幕，即得《光年之约》独立 App 图标")
    print("   3. 页面右上 🪐 陀螺仪按钮 → 允许权限 → 倾斜手机即全息视差")
    print("=" * 72)

    regenerate_qr(https_url)

    threading.Thread(target=run_server, args=(HTTPS_PORT, True), daemon=True).start()
    threading.Thread(target=run_server, args=(HTTP_PORT, False), daemon=True).start()
    print(f"[服务运行中] HTTP:{HTTP_PORT} + HTTPS:{HTTPS_PORT} · Ctrl+C 停止")

    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        print("[服务已停止]")


if __name__ == "__main__":
    main()
