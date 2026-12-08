# # Virtual environment banayein
# # python3 -m venv venv

# # Virtual environment activate karein
# # source venv/bin/activate


# # pip install --upgrade pip
# # pip install PyQt6 requests Pillow


# sudo apt update && sudo apt install -y swig liblgpio-dev
# /home/ar/tvs/venv/bin/pip install rpi-lgpio


# sudo apt update && sudo apt install -y python3-lgpio
# ln -sf /usr/lib/python3/dist-packages/*lgpio* /home/ar/tvs/venv/lib/python3.*/site-packages/


# from datetime import datetime
# import logging
# import os
# import signal 
# import socket
# import sys
# import urllib.error
# import urllib.request
# from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, Qt, QThread, QTimer, pyqtProperty, pyqtSignal
# from PyQt6.QtGui import QColor, QPainter, QPen, QPixmap
# from PyQt6.QtWidgets import (
#     QApplication,
#     QFrame,
#     QHBoxLayout,
#     QLabel,
#     QMainWindow,
#     QProgressBar,
#     QPushButton,
#     QStackedWidget,
#     QVBoxLayout,
#     QWidget,
# )

# # Verified Working 3D Icon URLs (Auto-download & local cache)
# ICON_URLS = {
#     "water": "https://img.icons8.com/3d-fluency/94/water.png",
#     "charging": "https://img.icons8.com/3d-fluency/94/lightning-bolt.png",
#     "sanitizer": "https://img.icons8.com/?size=100&id=OuRQVltBigcu&format=png",
#     "bandage": "https://img.icons8.com/3d-fluency/94/bandage.png",
#     "nfc": "https://img.icons8.com/fluency/96/nfc-logo.png",
#     "phone": "https://img.icons8.com/3d-fluency/94/smartphone.png",
#     "user": "https://img.icons8.com/fluency/48/checked-user-male.png",
# }

# ICON_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")
# LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.log")

# logging.basicConfig(
#     filename=LOG_FILE,
#     level=logging.INFO,
#     format="%(asctime)s [%(levelname)s] %(message)s",
# )
# logger = logging.getLogger("smart_kiosk")


# def load_env(env_path=None):
#   """Loads key=value pairs from .env file into os.environ."""
#   if env_path is None:
#     env_path = os.path.join(
#         os.path.dirname(os.path.abspath(__file__)), ".env"
#     )
#   if not os.path.exists(env_path):
#     return
#   with open(env_path, "r", encoding="utf-8") as f:
#     for raw_line in f:
#       line = raw_line.strip()
#       if not line or line.startswith("#") or "=" not in line:
#         continue
#       key, value = line.split("=", 1)
#       os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


# load_env()
# API_ENDPOINT = os.environ.get("API_ENDPOINT", "").rstrip("/")
# X_CONTAINER_KEY = os.environ.get("X_CONTAINER_KEY", "")
# try:
#   HEARTBEAT_INTERVAL_SEC = max(
#       1, int(os.environ.get("HEARTBEAT_INTERVAL_SEC", "30"))
#   )
# except ValueError:
#   HEARTBEAT_INTERVAL_SEC = 30


# class HeartbeatThread(QThread):
#   """Sends periodic POST /v1/heartbeat requests to the configured API."""

#   def __init__(self, endpoint: str, container_key: str, interval_sec: int = 30):
#     super().__init__()
#     self.endpoint = endpoint.rstrip("/")
#     self.container_key = container_key
#     self.interval_sec = interval_sec
#     self._running = True

#   def run(self):
#     if not self.endpoint or not self.container_key:
#       logger.warning("Heartbeat skipped: API_ENDPOINT or X_CONTAINER_KEY missing")
#       return
#     url = f"{self.endpoint}/v1/heartbeat"
#     logger.info("Heartbeat started: url=%s interval=%ss", url, self.interval_sec)
#     while self._running:
#       try:
#         req = urllib.request.Request(
#             url,
#             data=b"",
#             headers={
#                 "X-Container-Key": self.container_key,
#                 "User-Agent": "Mozilla/5.0",
#             },
#             method="POST",
#         )
#         with urllib.request.urlopen(req, timeout=10) as resp:
#           logger.info("Heartbeat OK: status=%s", resp.status)
#       except urllib.error.HTTPError as e:
#         body = e.read().decode("utf-8", errors="replace")
#         logger.error(
#             "Heartbeat HTTP error: status=%s reason=%s body=%s",
#             e.code,
#             e.reason,
#             body,
#         )
#       except Exception as e:
#         logger.error("Heartbeat failed: %s", e)
#       for _ in range(self.interval_sec * 10):
#         if not self._running:
#           break
#         self.msleep(100)

#   def stop(self):
#     self._running = False
#     self.wait(1000)


# def get_icon_pixmap(name, size=64):
#   """Downloads icon from URL once, caches locally, and returns QPixmap."""
#   os.makedirs(ICON_DIR, exist_ok=True)
#   file_path = os.path.join(ICON_DIR, f"{name}.png")

#   if not os.path.exists(file_path) and name in ICON_URLS:
#     try:
#       req = urllib.request.Request(
#           ICON_URLS[name], headers={"User-Agent": "Mozilla/5.0"}
#       )
#       with urllib.request.urlopen(req, timeout=5) as resp, open(
#           file_path, "wb"
#       ) as f:
#         f.write(resp.read())
#     except Exception as e:
#       print(f"Icon download skipped ({name}): {e}")

#   pixmap = QPixmap(file_path)
#   if pixmap.isNull():
#     pixmap = QPixmap(size, size)
#     pixmap.fill(Qt.GlobalColor.transparent)
#     painter = QPainter(pixmap)
#     painter.setRenderHint(QPainter.RenderHint.Antialiasing)
#     painter.setBrush(QColor("#38bdf8"))
#     painter.setPen(Qt.PenStyle.NoPen)
#     painter.drawEllipse(4, 4, size - 8, size - 8)
#     painter.end()

#   return pixmap.scaled(
#       size,
#       size,
#       Qt.AspectRatioMode.KeepAspectRatio,
#       Qt.TransformationMode.SmoothTransformation,
#   )


# class NetworkMonitorThread(QThread):
#   """Background thread jo bina UI freeze kiye internet check karta hai."""

#   status_changed = pyqtSignal(bool)

#   def __init__(self, interval_sec=4):
#     super().__init__()
#     self.interval_sec = interval_sec
#     self._running = True

#   def check_internet(self):
#     for host in ("8.8.8.8", "1.1.1.1"):
#       try:
#         with socket.create_connection((host, 53), timeout=2):
#           return True
#       except OSError:
#         continue
#     return False

#   def run(self):
#     while self._running:
#       is_online = self.check_internet()
#       self.status_changed.emit(is_online)
#       # Sleep in small chunks so thread stops immediately on close
#       for _ in range(self.interval_sec * 10):
#         if not self._running:
#           break
#         self.msleep(100)

#   def stop(self):
#     self._running = False
#     self.wait(1000)


# class AnimatedNfcBadge(QWidget):
#   """Glowing Animated NFC Pulse Ring Widget."""

#   def __init__(self, pixmap, parent=None):
#     super().__init__(parent)
#     self.setFixedSize(150, 150)
#     self.pixmap = pixmap
#     self._pulse = 0.0

#     self.anim = QPropertyAnimation(self, b"pulse")
#     self.anim.setDuration(2000)
#     self.anim.setStartValue(0.0)
#     self.anim.setEndValue(1.0)
#     self.anim.setLoopCount(-1)
#     self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
#     self.anim.start()

#   @pyqtProperty(float)
#   def pulse(self):
#     return self._pulse

#   @pulse.setter
#   def pulse(self, val):
#     self._pulse = val
#     self.update()

#   def paintEvent(self, event):
#     painter = QPainter(self)
#     painter.setRenderHint(QPainter.RenderHint.Antialiasing)
#     cx, cy = self.width() // 2, self.height() // 2

#     radius = int(42 + (self._pulse * 32))
#     alpha = int(180 * (1.0 - self._pulse))
#     pen = QPen(QColor(56, 189, 248, alpha), 3)
#     painter.setPen(pen)
#     painter.setBrush(Qt.BrushStyle.NoBrush)
#     painter.drawEllipse(cx - radius, cy - radius, radius * 2, radius * 2)

#     painter.setPen(Qt.PenStyle.NoPen)
#     painter.setBrush(QColor("#0284c7"))
#     painter.drawEllipse(cx - 44, cy - 44, 88, 88)

#     ix = cx - (self.pixmap.width() // 2)
#     iy = cy - (self.pixmap.height() // 2)
#     painter.drawPixmap(ix, iy, self.pixmap)


# class SmartKioskWindow(QMainWindow):

#   def __init__(self):
#     super().__init__()
#     self.setWindowTitle("Smart Utility Kiosk")
#     self.setFixedSize(800, 480)  # 7-inch Display Standard Resolution

#     self.sensor_data = {
#         "water_level": 82,
#         "charging_status": "Ready",
#         "sanitizer_level": 68,
#         "bandage_count": 14,
#     }
#     self.current_user = None
#     self.is_online = False

#     self.setStyleSheet("""
#             QMainWindow {
#                 background-color: #090d16;
#             }
#             QLabel {
#                 color: #f8fafc;
#                 font-family: 'DejaVu Sans', 'Helvetica Neue', sans-serif;
#             }
#             QFrame#SensorCard {
#                 background-color: #131b2e;
#                 border: 1px solid #1e293b;
#                 border-radius: 14px;
#             }
#             QFrame#MainContainer {
#                 background-color: #0f1626;
#                 border: 1px solid #1e293b;
#                 border-radius: 18px;
#             }
#             QFrame#ActionCard {
#                 background-color: #162036;
#                 border: 1px solid #263554;
#                 border-radius: 16px;
#             }
#             QFrame#ActionCard:hover {
#                 border: 1px solid #38bdf8;
#                 background-color: #1b2742;
#             }
#             QProgressBar {
#                 background-color: #1e293b;
#                 border-radius: 3px;
#                 height: 6px;
#                 text-align: center;
#             }
#         """)

#     central = QWidget()
#     self.setCentralWidget(central)
#     main_layout = QVBoxLayout(central)
#     main_layout.setContentsMargins(14, 10, 14, 12)
#     main_layout.setSpacing(10)

#     # 1. Top Header Bar
#     main_layout.addLayout(self.build_header())

#     # 2. Live 4-Sensor Dashboard Strip
#     main_layout.addLayout(self.build_sensor_strip())

#     # 3. Main Interactive Area
#     self.main_frame = QFrame()
#     self.main_frame.setObjectName("MainContainer")
#     frame_layout = QVBoxLayout(self.main_frame)
#     frame_layout.setContentsMargins(14, 12, 14, 12)

#     self.stack = QStackedWidget()
#     self.stack.addWidget(self.build_nfc_screen())  # Index 0
#     self.stack.addWidget(self.build_service_screen())  # Index 1
#     self.stack.addWidget(self.build_feedback_screen())  # Index 2

#     frame_layout.addWidget(self.stack)
#     main_layout.addWidget(self.main_frame, stretch=1)

#     # Clock & Live Sensor Timer
#     self.timer = QTimer(self)
#     self.timer.timeout.connect(self.update_live_data)
#     self.timer.start(1000)
#     self.update_live_data()

#     # Start Real-Time Internet Connectivity Monitor Thread
#     self.net_thread = NetworkMonitorThread(interval_sec=4)
#     self.net_thread.status_changed.connect(self.update_network_status)
#     self.net_thread.start()

#     self.heartbeat_thread = HeartbeatThread(
#         API_ENDPOINT, X_CONTAINER_KEY, interval_sec=HEARTBEAT_INTERVAL_SEC
#     )
#     self.heartbeat_thread.start()

#   def build_header(self):
#     header = QHBoxLayout()

#     title = QLabel("⚡ SMART UTILITY STATION")
#     title.setStyleSheet(
#         "font-size: 17px; font-weight: bold; color: #38bdf8; letter-spacing:"
#         " 1px;"
#     )

#     self.status_badge = QLabel("● CHECKING...")
#     self.status_badge.setStyleSheet("""
#             background-color: rgba(148, 163, 184, 0.15);
#             color: #94a3b8;
#             border: 1px solid rgba(148, 163, 184, 0.4);
#             border-radius: 11px;
#             padding: 3px 10px;
#             font-size: 11px;
#             font-weight: bold;
#         """)

#     self.clock_lbl = QLabel()
#     self.clock_lbl.setStyleSheet(
#         "font-size: 13px; color: #94a3b8; font-weight: bold;"
#     )

#     self.close_btn = QPushButton()
#     self.close_btn.setFixedSize(14, 14)
#     self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
#     self.close_btn.setToolTip("Close")
#     self.close_btn.setStyleSheet("""
#         QPushButton {
#             background-color: #ef4444;
#             border: none;
#             border-radius: 7px;
#         }
#         QPushButton:hover {
#             background-color: #dc2626;
#         }
#         QPushButton:pressed {
#             background-color: #b91c1c;
#         }
#     """)
#     self.close_btn.clicked.connect(self.close)

#     header.addWidget(title)
#     header.addStretch()
#     header.addWidget(self.status_badge)
#     header.addSpacing(12)
#     header.addWidget(self.clock_lbl)
#     header.addSpacing(12)
#     header.addWidget(self.close_btn)
#     return header

#   def update_network_status(self, online: bool):
#     """Updates top badge based on actual internet availability."""
#     self.is_online = online
#     if online:
#       self.status_badge.setText("● SYSTEM ONLINE")
#       self.status_badge.setStyleSheet("""
#                 background-color: rgba(34, 197, 94, 0.15);
#                 color: #4ade80;
#                 border: 1px solid rgba(34, 197, 94, 0.45);
#                 border-radius: 11px;
#                 padding: 3px 10px;
#                 font-size: 11px;
#                 font-weight: bold;
#             """)
#     else:
#       self.status_badge.setText("● SYSTEM OFFLINE")
#       self.status_badge.setStyleSheet("""
#                 background-color: rgba(239, 68, 68, 0.18);
#                 color: #f87171;
#                 border: 1px solid rgba(239, 68, 68, 0.5);
#                 border-radius: 11px;
#                 padding: 3px 10px;
#                 font-size: 11px;
#                 font-weight: bold;
#             """)

#   def build_sensor_strip(self):
#     strip = QHBoxLayout()
#     strip.setSpacing(10)

#     self.water_val, self.water_bar = self.create_sensor_card(
#         strip, "WATER TANK", "82%", 82, "water", "#38bdf8"
#     )
#     self.charge_val, self.charge_bar = self.create_sensor_card(
#         strip, "CHARGER", "Ready", 100, "charging", "#4ade80"
#     )
#     self.sanit_val, self.sanit_bar = self.create_sensor_card(
#         strip, "SANITIZER", "68%", 68, "sanitizer", "#c084fc"
#     )
#     self.bandage_val, self.bandage_bar = self.create_sensor_card(
#         strip, "BANDAGES", "14 Left", 70, "bandage", "#f87171"
#     )
#     return strip

#   def create_sensor_card(
#       self, parent_layout, title, val_text, bar_val, icon_name, color
#   ):
#     card = QFrame()
#     card.setObjectName("SensorCard")
#     card.setFixedHeight(74)

#     layout = QHBoxLayout(card)
#     layout.setContentsMargins(10, 8, 12, 8)
#     layout.setSpacing(10)

#     icon_lbl = QLabel()
#     icon_lbl.setPixmap(get_icon_pixmap(icon_name, 38))
#     layout.addWidget(icon_lbl)

#     info_box = QVBoxLayout()
#     info_box.setSpacing(2)

#     lbl_title = QLabel(title)
#     lbl_title.setStyleSheet(
#         "font-size: 10px; color: #94a3b8; font-weight: bold;"
#     )

#     lbl_val = QLabel(val_text)
#     lbl_val.setStyleSheet(
#         f"font-size: 17px; color: {color}; font-weight: bold;"
#     )

#     pbar = QProgressBar()
#     pbar.setRange(0, 100)
#     pbar.setValue(bar_val)
#     pbar.setTextVisible(False)
#     pbar.setStyleSheet(f"""
#             QProgressBar {{ background-color: #1e293b; border-radius: 3px; height: 5px; }}
#             QProgressBar::chunk {{ background-color: {color}; border-radius: 3px; }}
#         """)

#     info_box.addWidget(lbl_title)
#     info_box.addWidget(lbl_val)
#     info_box.addWidget(pbar)
#     layout.addLayout(info_box)

#     parent_layout.addWidget(card)
#     return lbl_val, pbar

#   def build_nfc_screen(self):
#     page = QWidget()
#     layout = QVBoxLayout(page)
#     layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
#     layout.setSpacing(6)

#     self.nfc_widget = AnimatedNfcBadge(get_icon_pixmap("nfc", 46))
#     layout.addWidget(self.nfc_widget, alignment=Qt.AlignmentFlag.AlignCenter)

#     title = QLabel("Tap Your NFC Mobile or Card")
#     title.setStyleSheet("font-size: 23px; font-weight: bold; color: #ffffff;")
#     title.setAlignment(Qt.AlignmentFlag.AlignCenter)
#     layout.addWidget(title)

#     sub = QLabel(
#         "Hold your phone near the scanner to access Water, Charging, Sanitizer"
#         " & Bandage"
#     )
#     sub.setStyleSheet("font-size: 13px; color: #94a3b8;")
#     sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
#     layout.addWidget(sub)

#     layout.addSpacing(12)

#     sim_btn = QPushButton("Simulate NFC Tap (Test Mode)")
#     sim_btn.setFixedSize(230, 40)
#     sim_btn.setCursor(Qt.CursorShape.PointingHandCursor)
#     sim_btn.setStyleSheet("""
#             QPushButton {
#                 background-color: rgba(56, 189, 248, 0.15);
#                 color: #38bdf8;
#                 border: 1px solid #38bdf8;
#                 border-radius: 10px;
#                 font-size: 13px;
#                 font-weight: bold;
#             }
#             QPushButton:pressed {
#                 background-color: #38bdf8;
#                 color: #090d16;
#             }
#         """)
#     sim_btn.clicked.connect(lambda: self.on_nfc_detected("Parin Gajera", "#8842"))
#     layout.addWidget(sim_btn, alignment=Qt.AlignmentFlag.AlignCenter)

#     return page

#   def build_service_screen(self):
#     page = QWidget()
#     layout = QVBoxLayout(page)
#     layout.setContentsMargins(0, 0, 0, 0)
#     layout.setSpacing(12)

#     user_bar = QFrame()
#     user_bar.setStyleSheet(
#         "background-color: #162036; border-radius: 10px; border: 1px solid"
#         " #263554;"
#     )
#     user_bar.setFixedHeight(44)
#     ubar_layout = QHBoxLayout(user_bar)
#     ubar_layout.setContentsMargins(12, 0, 10, 0)

#     u_icon = QLabel()
#     u_icon.setPixmap(get_icon_pixmap("user", 24))
#     ubar_layout.addWidget(u_icon)

#     self.user_lbl = QLabel("Welcome, User")
#     self.user_lbl.setStyleSheet(
#         "font-size: 14px; font-weight: bold; color: #4ade80; border: none;"
#     )
#     ubar_layout.addWidget(self.user_lbl)
#     ubar_layout.addStretch()

#     exit_btn = QPushButton("Finish & Exit")
#     exit_btn.setFixedSize(110, 30)
#     exit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
#     exit_btn.setStyleSheet("""
#             QPushButton {
#                 background-color: #ef4444;
#                 color: white;
#                 border-radius: 7px;
#                 font-size: 12px;
#                 font-weight: bold;
#                 border: none;
#             }
#             QPushButton:pressed { background-color: #b91c1c; }
#         """)
#     exit_btn.clicked.connect(self.logout_user)
#     ubar_layout.addWidget(exit_btn)

#     layout.addWidget(user_bar)

#     cards_layout = QHBoxLayout()
#     cards_layout.setSpacing(12)

#     services = [
#         ("Drinking Water", "water", "Dispense 250ml", "#0284c7", "water"),
#         ("Mobile Charge", "phone", "Start 15 Min", "#16a34a", "charging"),
#         ("Hand Sanitizer", "sanitizer", "Get Sanitizer", "#9333ea", "sanitizer"),
#         ("Medical Bandage", "bandage", "Dispense 1 Pc", "#dc2626", "bandage"),
#     ]

#     for title, icon_key, btn_text, color, srv_id in services:
#       card = QFrame()
#       card.setObjectName("ActionCard")
#       c_layout = QVBoxLayout(card)
#       c_layout.setContentsMargins(10, 14, 10, 12)
#       c_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

#       lbl_t = QLabel(title)
#       lbl_t.setStyleSheet(
#           "font-size: 15px; font-weight: bold; color: #f1f5f9; border: none;"
#       )
#       lbl_t.setAlignment(Qt.AlignmentFlag.AlignCenter)
#       c_layout.addWidget(lbl_t)

#       c_layout.addStretch()

#       lbl_img = QLabel()
#       lbl_img.setPixmap(get_icon_pixmap(icon_key, 72))
#       lbl_img.setStyleSheet("border: none;")
#       lbl_img.setAlignment(Qt.AlignmentFlag.AlignCenter)
#       c_layout.addWidget(lbl_img)

#       c_layout.addStretch()

#       btn = QPushButton(btn_text)
#       btn.setFixedHeight(38)
#       btn.setCursor(Qt.CursorShape.PointingHandCursor)
#       btn.setStyleSheet(f"""
#                 QPushButton {{
#                     background-color: {color};
#                     color: white;
#                     border-radius: 9px;
#                     font-size: 13px;
#                     font-weight: bold;
#                     border: none;
#                 }}
#             """)
#       btn.clicked.connect(
#           lambda checked, s=srv_id, t=title: self.trigger_service(s, t)
#       )
#       c_layout.addWidget(btn)

#       cards_layout.addWidget(card)

#     layout.addLayout(cards_layout, stretch=1)
#     return page

#   def build_feedback_screen(self):
#     page = QWidget()
#     layout = QVBoxLayout(page)
#     layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
#     layout.setSpacing(10)

#     self.fb_icon = QLabel()
#     self.fb_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
#     layout.addWidget(self.fb_icon)

#     self.fb_title = QLabel("Processing...")
#     self.fb_title.setStyleSheet(
#         "font-size: 22px; font-weight: bold; color: #38bdf8;"
#     )
#     self.fb_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
#     layout.addWidget(self.fb_title)

#     self.fb_sub = QLabel("Please collect from the dispenser slot below")
#     self.fb_sub.setStyleSheet("font-size: 14px; color: #94a3b8;")
#     self.fb_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
#     layout.addWidget(self.fb_sub)

#     return page

#   def on_nfc_detected(self, user_name, uid):
#     self.current_user = {"name": user_name, "uid": uid}
#     self.user_lbl.setText(f"Welcome, {user_name} ({uid})  •  Select a Service")
#     self.stack.setCurrentIndex(1)

#   def logout_user(self):
#     self.current_user = None
#     self.stack.setCurrentIndex(0)

#   def trigger_service(self, service_id, title):
#     icon_map = {
#         "water": "water",
#         "charging": "charging",
#         "sanitizer": "sanitizer",
#         "bandage": "bandage",
#     }

#     if service_id == "water":
#       self.sensor_data["water_level"] = max(
#           0, self.sensor_data["water_level"] - 1
#       )
#       msg = "Dispensing 250ml Fresh Water..."
#     elif service_id == "charging":
#       self.sensor_data["charging_status"] = "Active (15m)"
#       msg = "Fast Charging Port Activated (15 Mins)!"
#     elif service_id == "sanitizer":
#       self.sensor_data["sanitizer_level"] = max(
#           0, self.sensor_data["sanitizer_level"] - 1
#       )
#       msg = "Dispensing Hand Sanitizer..."
#     elif service_id == "bandage":
#       if self.sensor_data["bandage_count"] > 0:
#         self.sensor_data["bandage_count"] -= 1
#         msg = "Dispensing 1 Sterile Bandage..."
#       else:
#         msg = "Bandage Out of Stock!"

#     self.refresh_sensor_widgets()
#     self.fb_icon.setPixmap(get_icon_pixmap(icon_map[service_id], 84))
#     self.fb_title.setText(msg)
#     self.stack.setCurrentIndex(2)

#     QTimer.singleShot(2500, lambda: self.stack.setCurrentIndex(1))

#   def refresh_sensor_widgets(self):
#     self.water_val.setText(f"{self.sensor_data['water_level']}%")
#     self.water_bar.setValue(self.sensor_data["water_level"])

#     self.charge_val.setText(self.sensor_data["charging_status"])

#     self.sanit_val.setText(f"{self.sensor_data['sanitizer_level']}%")
#     self.sanit_bar.setValue(self.sensor_data["sanitizer_level"])

#     self.bandage_val.setText(f"{self.sensor_data['bandage_count']} Left")
#     self.bandage_bar.setValue(
#         min(100, self.sensor_data["bandage_count"] * 5)
#     )

#   def update_live_data(self):
#     self.clock_lbl.setText(datetime.now().strftime("%d %b %Y  |  %I:%M:%S %p"))

#   def keyPressEvent(self, event):
#     if event.key() == Qt.Key.Key_Escape:
#       if self.isFullScreen():
#         self.showNormal()
#       else:
#         self.showFullScreen()

#   def closeEvent(self, event):
#     self.timer.stop()
#     if hasattr(self, "net_thread"):
#       self.net_thread.stop()
#     if hasattr(self, "heartbeat_thread"):
#       self.heartbeat_thread.stop()
#     if hasattr(self, "nfc_widget"):
#       self.nfc_widget.anim.stop()
#     event.accept()


# def graceful_shutdown(app, window):
#   window.close()
#   app.quit()


# if __name__ == "__main__":
#   app = QApplication(sys.argv)
#   window = SmartKioskWindow()
#   window.showFullScreen()

#   # Clean exit on Ctrl+C without SIGABRT crash report
#   signal.signal(
#       signal.SIGINT, lambda *args: graceful_shutdown(app, window)
#   )
#   sig_timer = QTimer()
#   sig_timer.start(200)
#   sig_timer.timeout.connect(lambda: None)

#   sys.exit(app.exec())


