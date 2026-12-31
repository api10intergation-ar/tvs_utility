
# from datetime import datetime
# import json
# import logging
# import os
# import queue
# import signal
# import socket
# import sys
# import time
# import urllib.error
# import urllib.request

# from PyQt6.QtCore import (
#     QEasingCurve,
#     QPropertyAnimation,
#     Qt,
#     QThread,
#     QTimer,
#     pyqtProperty,
#     pyqtSignal,
# )
# from PyQt6.QtGui import QColor, QPainter, QPen, QPixmap
# from PyQt6.QtWidgets import (
#     QApplication,
#     QFrame,
#     QGridLayout,
#     QHBoxLayout,
#     QLabel,
#     QMainWindow,
#     QProgressBar,
#     QPushButton,
#     QVBoxLayout,
#     QWidget,
# )

# try:
#   import serial
# except ImportError:
#   serial = None

# try:
#   import lgpio
# except ImportError:
#   lgpio = None

# # ============================================================================
# #  PATHS & DEDICATED LOGGERS (1 API Log + 4 Separate Slave Logs)
# # ============================================================================
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# ICON_DIR = os.path.join(BASE_DIR, "icons")
# LOG_DIR = os.path.join(BASE_DIR, "logs")
# os.makedirs(LOG_DIR, exist_ok=True)


# def setup_file_logger(name: str, filename: str) -> logging.Logger:
#   lg = logging.getLogger(name)
#   lg.setLevel(logging.INFO)
#   lg.propagate = False
#   if not lg.handlers:
#     fh = logging.FileHandler(os.path.join(LOG_DIR, filename), encoding="utf-8")
#     fh.setFormatter(
#         logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
#     )
#     lg.addHandler(fh)
#   return lg


# app_logger = setup_file_logger("smart_kiosk", "app.log")
# api_logger = setup_file_logger("api_logger", "api.log")
# slave_loggers = {
#     1: setup_file_logger("slave_1", "slave_1_water.log"),
#     2: setup_file_logger("slave_2", "slave_2_charging.log"),
#     3: setup_file_logger("slave_3", "slave_3_sanitizer.log"),
#     4: setup_file_logger("slave_4", "slave_4_firstaid.log"),
# }

# SLUG_TO_SLAVE_ID = {
#     "water": 1,
#     "charging": 2,
#     "sanitizer": 3,
#     "first-aid": 4,
# }

# SLAVE_ID_TO_SLUG = {v: k for k, v in SLUG_TO_SLAVE_ID.items()}

# STATION_META = {
#     1: {
#         "title": "DRINKING WATER",
#         "icon": "water",
#         "color": "#38bdf8",
#         "unit": "ml",
#     },
#     2: {
#         "title": "MOBILE CHARGING",
#         "icon": "charging",
#         "color": "#4ade80",
#         "unit": "s",
#     },
#     3: {
#         "title": "HAND SANITIZER",
#         "icon": "sanitizer",
#         "color": "#c084fc",
#         "unit": "units",
#     },
#     4: {
#         "title": "FIRST AID KIT",
#         "icon": "bandage",
#         "color": "#f87171",
#         "unit": "unit",
#     },
# }

# # Slave stop reason -> (error code, message)
# STOP_REASONS = {
#     "NO_BOTTLE": ("E11", "Bottle missing at start"),
#     "NO_FLOW": ("E12", "No water flow detected"),
#     "BOTTLE_REMOVED": ("E13", "Bottle removed during filling"),
#     "MASTER_STOP": ("E14", "Stopped by master"),
#     "SAFETY_TIMEOUT": ("E15", "Safety timeout on dispenser"),
#     "DONE_LOST": ("E16", "Final status not received from dispenser"),
# }

# ICON_URLS = {
#     "water": "https://img.icons8.com/3d-fluency/94/water.png",
#     "charging": "https://img.icons8.com/3d-fluency/94/lightning-bolt.png",
#     "sanitizer": "https://img.icons8.com/?size=100&id=OuRQVltBigcu&format=png",
#     "bandage": "https://img.icons8.com/3d-fluency/94/bandage.png",
#     "nfc": "https://img.icons8.com/fluency/96/nfc-logo.png",
#     "phone": "https://img.icons8.com/3d-fluency/94/smartphone.png",
#     "user": "https://img.icons8.com/fluency/48/checked-user-male.png",
# }


# def load_env(env_path=None):
#   if env_path is None:
#     env_path = os.path.join(BASE_DIR, ".env")
#   if not os.path.exists(env_path):
#     return
#   with open(env_path, "r", encoding="utf-8") as f:
#     for raw_line in f:
#       line = raw_line.strip()
#       if not line or line.startswith("#") or "=" not in line:
#         continue
#       key, value = raw_line.split("=", 1)
#       os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


# load_env()
# API_ENDPOINT = os.environ.get(
#     "API_ENDPOINT", "https://hardware.riderrelief.eu"
# ).rstrip("/")
# X_CONTAINER_KEY = os.environ.get("X_CONTAINER_KEY", "")
# RS485_PORT = os.environ.get("RS485_PORT", "/dev/ttyAMA0")
# RS485_BAUD = int(os.environ.get("RS485_BAUD", "38400"))
# RS485_DE_PIN = int(os.environ.get("RS485_DE_PIN", "18"))

# try:
#   HEARTBEAT_INTERVAL_SEC = max(
#       1, int(os.environ.get("HEARTBEAT_INTERVAL_SEC", "30"))
#   )
# except ValueError:
#   HEARTBEAT_INTERVAL_SEC = 30


# # ============================================================================
# #  API CLIENT HELPERS (GET /v1/config + 5 Transaction POST APIs)
# # ============================================================================
# def _get_api(path: str) -> dict | None:
#   url = f"{API_ENDPOINT}{path}"
#   headers = {
#       "Accept": "application/json",
#       "X-Container-Key": X_CONTAINER_KEY,
#       "User-Agent": "SmartUtilityStation/1.0",
#   }

#   api_logger.info("GET %s", url)
#   try:
#     req = urllib.request.Request(url, headers=headers, method="GET")
#     with urllib.request.urlopen(req, timeout=10) as resp:
#       resp_text = resp.read().decode("utf-8", errors="replace")
#       api_logger.info(
#           "GET %s | STATUS=%s | RESP=%s", url, resp.status, resp_text
#       )
#       return json.loads(resp_text) if resp_text else {}
#   except urllib.error.HTTPError as e:
#     err_body = e.read().decode("utf-8", errors="replace")
#     api_logger.error(
#         "GET %s | HTTP_ERROR=%s | REASON=%s | BODY=%s",
#         url,
#         e.code,
#         e.reason,
#         err_body,
#     )
#   except Exception as e:
#     api_logger.error("GET %s | EXCEPTION=%s", url, e)
#   return None


# def _post_api(path: str, payload: dict | None = None) -> dict | None:
#   url = f"{API_ENDPOINT}{path}"
#   body_bytes = json.dumps(payload).encode("utf-8") if payload is not None else b""

#   headers = {
#       "Content-Type": "application/json",
#       "Accept": "application/json",
#       "X-Container-Key": X_CONTAINER_KEY,
#       "User-Agent": "SmartUtilityStation/1.0",
#   }

#   req_log = json.dumps(payload) if payload is not None else "{}"
#   api_logger.info("POST %s | REQ=%s", url, req_log)
#   try:
#     req = urllib.request.Request(
#         url, data=body_bytes, headers=headers, method="POST"
#     )
#     with urllib.request.urlopen(req, timeout=10) as resp:
#       resp_text = resp.read().decode("utf-8", errors="replace")
#       api_logger.info(
#           "POST %s | STATUS=%s | RESP=%s", url, resp.status, resp_text
#       )
#       return json.loads(resp_text) if resp_text else {}
#   except urllib.error.HTTPError as e:
#     err_body = e.read().decode("utf-8", errors="replace")
#     api_logger.error(
#         "POST %s | HTTP_ERROR=%s | REASON=%s | BODY=%s",
#         url,
#         e.code,
#         e.reason,
#         err_body,
#     )
#   except Exception as e:
#     api_logger.error("POST %s | EXCEPTION=%s", url, e)
#   return None


# def api_get_config() -> dict | None:
#   return _get_api("/v1/config")


# def api_validate_nfc(tx_uuid: str, nfc_token: str) -> dict | None:
#   return _post_api("/v1/nfc/validate", {"uuid": tx_uuid, "token": nfc_token})


# def api_start_transaction(tx_uuid: str) -> dict | None:
#   return _post_api(f"/v1/transactions/{tx_uuid}/start")


# def api_progress_transaction(
#     tx_uuid: str, actual_qty: float, meta: dict | None = None
# ) -> dict | None:
#   body = {"actual_qty": int(round(actual_qty))}
#   if meta:
#     body["meta"] = meta
#   return _post_api(f"/v1/transactions/{tx_uuid}/progress", body)


# def api_complete_transaction(
#     tx_uuid: str, actual_qty: float, duration_s: int, meta: dict | None = None
# ) -> dict | None:
#   return _post_api(
#       f"/v1/transactions/{tx_uuid}/complete",
#       {
#           "actual_qty": int(round(actual_qty)),
#           "meta": {**(meta or {}), "duration_s": max(1, int(duration_s))},
#       },
#   )


# def api_fail_transaction(
#     tx_uuid: str, actual_qty: float, reason: str, code: str = "E01",
#     extra_meta: dict | None = None,
# ) -> dict | None:
#   return _post_api(
#       f"/v1/transactions/{tx_uuid}/fail",
#       {
#           "actual_qty": int(round(actual_qty)),
#           "reason": reason,
#           "meta": {"code": code, **(extra_meta or {})},
#       },
#   )


# # ============================================================================
# #  BACKGROUND API WORKER THREADS (Non-blocking UI & RS-485)
# # ============================================================================
# class ConfigFetchWorker(QThread):
#   config_loaded = pyqtSignal(dict)

#   def run(self):
#     resp = api_get_config()
#     if resp and "data" in resp:
#       self.config_loaded.emit(resp["data"])


# class AuthorizeAndStartWorker(QThread):
#   ready_to_dispense = pyqtSignal(dict)

#   def __init__(self, source_slave_id: int, tx_uuid: str, nfc_token: str):
#     super().__init__()
#     self.source_slave_id = source_slave_id
#     self.tx_uuid = tx_uuid
#     self.nfc_token = nfc_token

#   def run(self):
#     val_resp = api_validate_nfc(self.tx_uuid, self.nfc_token)
#     if not val_resp or "data" not in val_resp:
#       self.ready_to_dispense.emit({
#           "ok": False,
#           "source_slave_id": self.source_slave_id,
#           "tx_uuid": self.tx_uuid,
#           "message": "Unable to verify NFC token with server.",
#       })
#       return

#     data = val_resp["data"]
#     status = data.get("status", "")
#     if status != "authorized":
#       err_msg = (val_resp.get("meta") or {}).get("message", f"Status: {status}")
#       self.ready_to_dispense.emit({
#           "ok": False,
#           "source_slave_id": self.source_slave_id,
#           "tx_uuid": self.tx_uuid,
#           "message": err_msg,
#       })
#       return

#     start_resp = api_start_transaction(self.tx_uuid)
#     start_data = (start_resp or {}).get("data") or data

#     self.ready_to_dispense.emit({
#         "ok": True,
#         "source_slave_id": self.source_slave_id,
#         "tx_uuid": self.tx_uuid,
#         "data": start_data,
#     })


# class CompleteAndRefreshWorker(QThread):
#   config_loaded = pyqtSignal(dict)

#   def __init__(self, tx_uuid: str, actual_qty: int, duration_s: int, meta: dict):
#     super().__init__()
#     self.tx_uuid = tx_uuid
#     self.actual_qty = actual_qty
#     self.duration_s = duration_s
#     self.meta = meta

#   def run(self):
#     api_complete_transaction(
#         self.tx_uuid, self.actual_qty, self.duration_s, self.meta
#     )
#     cfg_resp = api_get_config()
#     if cfg_resp and "data" in cfg_resp:
#       self.config_loaded.emit(cfg_resp["data"])


# class FireAndForgetApiWorker(QThread):
#   def __init__(self, fn, *args, **kwargs):
#     super().__init__()
#     self.fn = fn
#     self.args = args
#     self.kwargs = kwargs

#   def run(self):
#     self.fn(*self.args, **self.kwargs)


# # ============================================================================
# #  RS-485 MASTER POLLING & COMMAND THREAD (38400 Baud + Frame Recovery)
# # ============================================================================
# class Rs485MasterThread(QThread):
#   tap_received = pyqtSignal(int, str, str)        # slave_id, TX, Token
#   dispense_done = pyqtSignal(int, str, float, object)  # slave_id, TX, qty, reply
#   dispense_busy = pyqtSignal(int, str, float, object)  # slave_id, TX, qty, reply
#   tank_updated = pyqtSignal(int, float)           # slave_id, tank_cm

#   def __init__(self, port: str, baud: int, de_pin: int = -1):
#     super().__init__()
#     self.port = port
#     self.baud = baud
#     self.de_pin = de_pin
#     self._running = True
#     self.cmd_queue = queue.Queue()
#     self.ser = None
#     self.gpio_handle = None
#     self.slave_online = {1: False, 2: False, 3: False, 4: False}

#   def enqueue_dispense(self, slave_id: int, tx_uuid: str, requested_qty: float):
#     self.cmd_queue.put({
#         "to": slave_id,
#         "slave_id": slave_id,
#         "cmd": "DISPENSE",
#         "status": "authorized",
#         "TX": tx_uuid,
#         "requested_qty": requested_qty,
#     })

#   def _set_de(self, high: bool):
#     if self.gpio_handle is not None and self.de_pin >= 0:
#       lgpio.gpio_write(self.gpio_handle, self.de_pin, 1 if high else 0)

#   def _init_hardware(self):
#     if self.de_pin >= 0:
#       if lgpio is None:
#         app_logger.error(
#             "lgpio not available for RS485_DE_PIN=%d. Run: sudo apt install -y python3-lgpio",
#             self.de_pin,
#         )
#         return False
#       try:
#         chip = 4 if os.path.exists("/dev/gpiochip4") else 0
#         self.gpio_handle = lgpio.gpiochip_open(chip)
#         lgpio.gpio_claim_output(self.gpio_handle, self.de_pin, 0)
#         app_logger.info(
#             "RS-485 DE/RE initialized on gpiochip%d BCM %d", chip, self.de_pin
#         )
#       except Exception as e:
#         app_logger.error("Failed to claim RS485_DE_PIN %d: %s", self.de_pin, e)
#         return False

#     if serial is None:
#       app_logger.error("pyserial not installed!")
#       return False

#     try:
#       self.ser = serial.Serial(
#           port=self.port,
#           baudrate=self.baud,
#           timeout=0.35,
#           write_timeout=0.5,
#       )
#       app_logger.info("RS-485 opened on %s @ %d baud", self.port, self.baud)
#       return True
#     except Exception as e:
#       app_logger.error("Failed to open RS-485 port %s: %s", self.port, e)
#       return False

#   def _send_and_receive(self, target_slave_id: int, payload_dict: dict) -> dict | None:
#     if not self.ser or not self.ser.is_open:
#       return None

#     raw_out = json.dumps(payload_dict, separators=(",", ":"))
#     s_log = slave_loggers.get(target_slave_id, app_logger)
#     line = ""

#     try:
#       if self.ser.in_waiting:
#         stale = self.ser.read(self.ser.in_waiting)
#         s_log.warning("LATE/STRAY data before TX: %r", stale)
#       self._set_de(True)
#       time.sleep(0.002)

#       self.ser.write(("     \n" + raw_out + "\n").encode("utf-8"))
#       self.ser.flush()

#       time.sleep(0.0005)
#       self._set_de(False)

#       if payload_dict.get("cmd") != "POLL":
#         s_log.info("MASTER -> SLAVE %d | %s", target_slave_id, raw_out)

#       for _ in range(3):
#         raw_line = self.ser.readline().decode("utf-8", errors="replace")
#         cleaned = raw_line.replace("\x00", "").strip()
#         if not cleaned:
#           continue
#         if "{" in cleaned:
#           line = cleaned[cleaned.index("{") :]
#           break
#         for marker in ('"from":', 'om":', '"slave_id":'):
#           if marker in cleaned:
#             idx_m = cleaned.index(marker)
#             prefix = '{"from":' if marker in ('"from":', 'om":') else "{" + marker
#             line = prefix + cleaned[idx_m + len(marker) :]
#             break
#         if line.startswith("{"):
#           break

#       if not line or not line.startswith("{"):
#         return None

#       reply = json.loads(line)
#       if not self.slave_online.get(target_slave_id):
#         self.slave_online[target_slave_id] = True
#         s_log.info("SLAVE %d ONLINE | First reply: %s", target_slave_id, line)

#       if reply.get("status") != "IDLE":
#         s_log.info("SLAVE %d -> MASTER | %s", target_slave_id, line)
#       return reply
#     except json.JSONDecodeError:
#       if len(line) > 3:
#         s_log.warning("Corrupt frame from SLAVE %d: %s", target_slave_id, line)
#     except Exception as e:
#       s_log.error("RS-485 I/O error on SLAVE %d: %s", target_slave_id, e)
#     return None

#   def _handle_reply(self, sid: int, reply: dict | None):
#     if not reply or (reply.get("slave_id") != sid and reply.get("from") != sid):
#       return
#     status = reply.get("status", "")
#     tx = reply.get("TX", "")
#     if status == "TAP":
#       token = reply.get("Token", "")
#       if tx and token:
#         self.tap_received.emit(sid, tx, token)
#     elif status == "DONE":
#       self.dispense_done.emit(sid, tx, float(reply.get("actual_qty", 0.0)), reply)
#     elif status == "BUSY":
#       self.dispense_busy.emit(sid, tx, float(reply.get("actual_qty", 0.0)), reply)
#     elif status == "IDLE":
#       self.tank_updated.emit(sid, float(reply.get("tank_cm", -1.0)))

#   def run(self):
#     if not self._init_hardware():
#       return

#     slave_ids = [1, 2, 3, 4]
#     idx = 0

#     while self._running:
#       while not self.cmd_queue.empty():
#         cmd_pkt = self.cmd_queue.get_nowait()
#         target = cmd_pkt["to"]
#         self._handle_reply(target, self._send_and_receive(target, cmd_pkt))
#         self.msleep(40)

#       sid = slave_ids[idx]
#       idx = (idx + 1) % len(slave_ids)
#       self._handle_reply(
#           sid, self._send_and_receive(sid, {"to": sid, "cmd": "POLL"})
#       )

#       self.msleep(50)

#     if self.ser and self.ser.is_open:
#       self.ser.close()
#     if self.gpio_handle is not None:
#       lgpio.gpiochip_close(self.gpio_handle)

#   def stop(self):
#     self._running = False
#     self.wait(1500)


# # ============================================================================
# #  HEARTBEAT & NETWORK THREADS
# # ============================================================================
# class HeartbeatThread(QThread):
#   def __init__(self, endpoint: str, container_key: str, interval_sec: int = 30):
#     super().__init__()
#     self.endpoint = endpoint.rstrip("/")
#     self.container_key = container_key
#     self.interval_sec = interval_sec
#     self._running = True

#   def set_interval(self, new_interval_sec: int):
#     if new_interval_sec >= 5:
#       self.interval_sec = int(new_interval_sec)

#   def run(self):
#     if not self.endpoint or not self.container_key:
#       api_logger.warning(
#           "Heartbeat skipped: API_ENDPOINT or X_CONTAINER_KEY missing"
#       )
#       return
#     url = f"{self.endpoint}/v1/heartbeat"
#     api_logger.info("Heartbeat started: url=%s interval=%ss", url, self.interval_sec)
#     while self._running:
#       try:
#         req = urllib.request.Request(
#             url,
#             data=b"",
#             headers={
#                 "X-Container-Key": self.container_key,
#                 "User-Agent": "SmartUtilityStation/1.0",
#             },
#             method="POST",
#         )
#         with urllib.request.urlopen(req, timeout=10) as resp:
#           api_logger.info("Heartbeat OK: status=%s", resp.status)
#       except urllib.error.HTTPError as e:
#         body = e.read().decode("utf-8", errors="replace")
#         api_logger.error(
#             "Heartbeat HTTP error: status=%s reason=%s body=%s",
#             e.code,
#             e.reason,
#             body,
#         )
#       except Exception as e:
#         api_logger.error("Heartbeat failed: %s", e)

#       slept_tenths = 0
#       while self._running and slept_tenths < (self.interval_sec * 10):
#         self.msleep(100)
#         slept_tenths += 1

#   def stop(self):
#     self._running = False
#     self.wait(1000)


# class NetworkMonitorThread(QThread):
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
#       self.status_changed.emit(self.check_internet())
#       for _ in range(self.interval_sec * 10):
#         if not self._running:
#           break
#         self.msleep(100)

#   def stop(self):
#     self._running = False
#     self.wait(1000)


# # ============================================================================
# #  UI HELPERS & MULTI-STATION TILE WIDGET
# # ============================================================================
# def get_icon_pixmap(name, size=64):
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
#     except Exception:
#       pass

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


# class StationTileWidget(QFrame):
#   """Independent live status card for each of the 4 dispensing stations."""

#   def __init__(self, slave_id: int, parent=None):
#     super().__init__(parent)
#     self.slave_id = slave_id
#     meta = STATION_META[slave_id]
#     self.accent_color = meta["color"]
#     self.unit = meta["unit"]
#     self.reset_timer = QTimer(self)
#     self.reset_timer.setSingleShot(True)
#     self.reset_timer.timeout.connect(self.set_idle)

#     self.setObjectName("StationTile")
#     self.setStyleSheet(self._card_css("#1e293b", "#131b2e"))

#     layout = QHBoxLayout(self)
#     layout.setContentsMargins(16, 12, 16, 12)
#     layout.setSpacing(14)

#     # Left: Service Icon + NFC Badge
#     left_col = QVBoxLayout()
#     left_col.setAlignment(Qt.AlignmentFlag.AlignCenter)
#     self.icon_lbl = QLabel()
#     self.icon_lbl.setPixmap(get_icon_pixmap(meta["icon"], 56))
#     self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
#     left_col.addWidget(self.icon_lbl)
#     layout.addLayout(left_col)

#     # Right: Title, State Badge, Status Text, Progress Bar
#     right_col = QVBoxLayout()
#     right_col.setSpacing(4)

#     top_row = QHBoxLayout()
#     self.title_lbl = QLabel(f"#{slave_id}  {meta['title']}")
#     self.title_lbl.setStyleSheet(
#         f"font-size: 13px; font-weight: bold; color: {self.accent_color};"
#     )
#     self.pill_lbl = QLabel("READY")
#     self.pill_lbl.setStyleSheet(self._pill_css("#94a3b8", "rgba(148,163,184,0.15)"))
#     top_row.addWidget(self.title_lbl)
#     top_row.addStretch()
#     top_row.addWidget(self.pill_lbl)
#     right_col.addLayout(top_row)

#     self.status_lbl = QLabel("Tap NFC Phone / Card")
#     self.status_lbl.setStyleSheet(
#         "font-size: 16px; font-weight: bold; color: #f8fafc;"
#     )
#     right_col.addWidget(self.status_lbl)

#     self.detail_lbl = QLabel("Waiting for user...")
#     self.detail_lbl.setStyleSheet("font-size: 12px; color: #94a3b8;")
#     right_col.addWidget(self.detail_lbl)

#     self.prog_bar = QProgressBar()
#     self.prog_bar.setRange(0, 100)
#     self.prog_bar.setValue(0)
#     self.prog_bar.setTextVisible(False)
#     self.prog_bar.setStyleSheet(f"""
#         QProgressBar {{ background-color: #1e293b; border-radius: 3px; height: 6px; }}
#         QProgressBar::chunk {{ background-color: {self.accent_color}; border-radius: 3px; }}
#     """)
#     right_col.addWidget(self.prog_bar)

#     layout.addLayout(right_col, stretch=1)

#   def _card_css(self, border_hex: str, bg_hex: str) -> str:
#     return f"""
#         QFrame#StationTile {{
#             background-color: {bg_hex};
#             border: 2px solid {border_hex};
#             border-radius: 16px;
#         }}
#     """

#   def _pill_css(self, fg_hex: str, bg_rgba: str) -> str:
#     return f"""
#         background-color: {bg_rgba};
#         color: {fg_hex};
#         border-radius: 8px;
#         padding: 2px 8px;
#         font-size: 10px;
#         font-weight: bold;
#     """

#   def set_idle(self):
#     self.reset_timer.stop()
#     self.setStyleSheet(self._card_css("#1e293b", "#131b2e"))
#     self.pill_lbl.setText("READY")
#     self.pill_lbl.setStyleSheet(self._pill_css("#94a3b8", "rgba(148,163,184,0.15)"))
#     self.status_lbl.setText("Tap NFC Phone / Card")
#     self.detail_lbl.setText("Ready for next user")
#     self.prog_bar.setValue(0)

#   def set_verifying(self, tx_uuid: str):
#     self.reset_timer.stop()
#     self.setStyleSheet(self._card_css("#38bdf8", "#16243d"))
#     self.pill_lbl.setText("VERIFYING")
#     self.pill_lbl.setStyleSheet(self._pill_css("#38bdf8", "rgba(56,189,248,0.2)"))
#     self.status_lbl.setText("Validating NFC Token...")
#     self.detail_lbl.setText(f"TX: {tx_uuid[:13]}...")
#     self.prog_bar.setValue(15)

#   def set_authorized(self, requested_display: str):
#     self.reset_timer.stop()
#     self.setStyleSheet(self._card_css(self.accent_color, "#16243d"))
#     self.pill_lbl.setText("STARTING")
#     self.pill_lbl.setStyleSheet(self._pill_css("#4ade80", "rgba(74,222,128,0.2)"))
#     self.status_lbl.setText(f"Authorized: {requested_display}")
#     self.detail_lbl.setText("Activating dispenser...")
#     self.prog_bar.setValue(25)

#   def set_dispensing(self, current_qty: int, target_qty: int):
#     self.reset_timer.stop()
#     self.setStyleSheet(self._card_css(self.accent_color, "#182844"))
#     self.pill_lbl.setText("IN PROGRESS")
#     self.pill_lbl.setStyleSheet(self._pill_css(self.accent_color, "rgba(56,189,248,0.2)"))
#     target_int = max(1, int(round(target_qty)))
#     pct = min(98, max(10, int(round((current_qty / target_int) * 100))))
#     self.status_lbl.setText(f"Dispensing: {current_qty} / {target_int} {self.unit}")
#     self.detail_lbl.setText("Please wait, do not remove item")
#     self.prog_bar.setValue(pct)

#   def set_completed(self, actual_qty: int, auto_reset_ms: int = 3500):
#     self.setStyleSheet(self._card_css("#22c55e", "#122923"))
#     self.pill_lbl.setText("COMPLETED")
#     self.pill_lbl.setStyleSheet(self._pill_css("#4ade80", "rgba(34,197,94,0.25)"))
#     self.status_lbl.setText(f"Done! Delivered {actual_qty} {self.unit}")
#     self.detail_lbl.setText("Thank you! Collect your item")
#     self.prog_bar.setValue(100)
#     self.reset_timer.start(auto_reset_ms)

#   def set_error(self, title: str, reason: str, auto_reset_ms: int = 3500):
#     self.setStyleSheet(self._card_css("#ef4444", "#2a141b"))
#     self.pill_lbl.setText("FAILED")
#     self.pill_lbl.setStyleSheet(self._pill_css("#f87171", "rgba(239,68,68,0.25)"))
#     self.status_lbl.setText(title)
#     self.detail_lbl.setText(reason[:42])
#     self.prog_bar.setValue(0)
#     self.reset_timer.start(auto_reset_ms)


# # ============================================================================
# #  MAIN KIOSK WINDOW (Supports 4 Simultaneous Transactions)
# # ============================================================================
# class SmartKioskWindow(QMainWindow):

#   def __init__(self):
#     super().__init__()
#     self.setWindowTitle("Smart Utility Kiosk")
#     self.setFixedSize(800, 480)

#     self.max_capacity = {
#         "water": 5000,
#         "sanitizer": 100,
#         "first-aid": 100,
#         "charging": 100,
#     }

#     self.sensor_data = {
#         "water_text": "-- ml",
#         "water_pct": 0,
#         "charging_text": "Ready",
#         "charging_pct": 100,
#         "sanitizer_text": "-- Left",
#         "sanitizer_pct": 0,
#         "bandage_text": "-- Left",
#         "bandage_pct": 0,
#     }
#     self.is_online = False
#     self.active_workers = []
#     self.completed_tx_ids = set()

#     # Independent active transaction slot per Slave (1..4)
#     self.active_tx_by_slave = {
#         1: None,
#         2: None,
#         3: None,
#         4: None,
#     }

#     self.setStyleSheet("""
#             QMainWindow { background-color: #090d16; }
#             QLabel { color: #f8fafc; font-family: 'DejaVu Sans', 'Helvetica Neue', sans-serif; }
#             QFrame#SensorCard { background-color: #131b2e; border: 1px solid #1e293b; border-radius: 14px; }
#             QProgressBar { background-color: #1e293b; border-radius: 3px; height: 6px; text-align: center; }
#         """)

#     central = QWidget()
#     self.setCentralWidget(central)
#     main_layout = QVBoxLayout(central)
#     main_layout.setContentsMargins(14, 10, 14, 12)
#     main_layout.setSpacing(10)

#     # 1. Top Header Bar
#     main_layout.addLayout(self.build_header())

#     # 2. Live Inventory Strip (Updated via GET /v1/config)
#     main_layout.addLayout(self.build_sensor_strip())

#     # 3. 2x2 Simultaneous Multi-Station Grid
#     grid = QGridLayout()
#     grid.setSpacing(10)
#     self.station_tiles = {
#         1: StationTileWidget(1),
#         2: StationTileWidget(2),
#         3: StationTileWidget(3),
#         4: StationTileWidget(4),
#     }
#     grid.addWidget(self.station_tiles[1], 0, 0)
#     grid.addWidget(self.station_tiles[2], 0, 1)
#     grid.addWidget(self.station_tiles[3], 1, 0)
#     grid.addWidget(self.station_tiles[4], 1, 1)
#     main_layout.addLayout(grid, stretch=1)

#     self.timer = QTimer(self)
#     self.timer.timeout.connect(self.update_live_data)
#     self.timer.start(1000)
#     self.update_live_data()

#     # Background Threads
#     self.net_thread = NetworkMonitorThread(interval_sec=4)
#     self.net_thread.status_changed.connect(self.update_network_status)
#     self.net_thread.start()

#     self.heartbeat_thread = HeartbeatThread(
#         API_ENDPOINT, X_CONTAINER_KEY, interval_sec=HEARTBEAT_INTERVAL_SEC
#     )
#     self.heartbeat_thread.start()

#     self.rs485_thread = Rs485MasterThread(
#         RS485_PORT, RS485_BAUD, RS485_DE_PIN
#     )
#     self.rs485_thread.tap_received.connect(self.handle_slave_nfc_tap)
#     self.rs485_thread.dispense_busy.connect(self.handle_slave_busy)
#     self.rs485_thread.dispense_done.connect(self.handle_slave_done)
#     self.rs485_thread.tank_updated.connect(self.handle_slave_idle_tick)
#     self.rs485_thread.start()

#     # Initial GET /v1/config on startup
#     self.fetch_server_config()

#   def _track_worker(self, worker: QThread):
#     worker.finished.connect(
#         lambda: self.active_workers.remove(worker)
#         if worker in self.active_workers
#         else None
#     )
#     self.active_workers.append(worker)
#     worker.start()

#   def _spawn_api_task(self, fn, *args, **kwargs):
#     self._track_worker(FireAndForgetApiWorker(fn, *args, **kwargs))

#   # ==========================================================================
#   #  GET /v1/config FETCH & DASHBOARD CARD UPDATER
#   # ==========================================================================
#   def fetch_server_config(self):
#     worker = ConfigFetchWorker()
#     worker.config_loaded.connect(self.apply_server_config)
#     self._track_worker(worker)

#   def apply_server_config(self, cfg_data: dict):
#     hb_interval = cfg_data.get("heartbeat_interval")
#     if isinstance(hb_interval, int) and hb_interval > 0:
#       self.heartbeat_thread.set_interval(hb_interval)

#     services = cfg_data.get("services") or []
#     for srv in services:
#       slug = srv.get("slug", "")
#       status = srv.get("status", "active")
#       available = bool(srv.get("available", True))
#       inv = int(srv.get("inventory_level") or 0)
#       unit = srv.get("unit", "")

#       if slug in self.max_capacity and inv > self.max_capacity[slug]:
#         self.max_capacity[slug] = inv

#       if slug == "water":
#         if not available or status != "active":
#           self.sensor_data["water_text"] = "Offline"
#           self.sensor_data["water_pct"] = 0
#         else:
#           pct = min(100, max(0, int(round((inv / self.max_capacity["water"]) * 100))))
#           self.sensor_data["water_text"] = f"{inv} {unit}".strip()
#           self.sensor_data["water_pct"] = pct

#       elif slug == "charging":
#         if not available or status != "active" or inv <= 0:
#           self.sensor_data["charging_text"] = "Offline"
#           self.sensor_data["charging_pct"] = 0
#         else:
#           if self.active_tx_by_slave[2] is None:
#             self.sensor_data["charging_text"] = "Ready"
#             self.sensor_data["charging_pct"] = min(100, max(0, inv))

#       elif slug == "sanitizer":
#         if not available or status != "active":
#           self.sensor_data["sanitizer_text"] = "Offline"
#           self.sensor_data["sanitizer_pct"] = 0
#         else:
#           pct = min(100, max(0, int(round((inv / self.max_capacity["sanitizer"]) * 100))))
#           self.sensor_data["sanitizer_text"] = f"{inv} Left"
#           self.sensor_data["sanitizer_pct"] = pct

#       elif slug == "first-aid":
#         if not available or status != "active":
#           self.sensor_data["bandage_text"] = "Offline"
#           self.sensor_data["bandage_pct"] = 0
#         else:
#           pct = min(100, max(0, int(round((inv / self.max_capacity["first-aid"]) * 100))))
#           self.sensor_data["bandage_text"] = f"{inv} Left"
#           self.sensor_data["bandage_pct"] = pct

#     self.refresh_sensor_widgets()

#   def build_header(self):
#     header = QHBoxLayout()
#     title = QLabel("⚡ SMART UTILITY STATION")
#     title.setStyleSheet(
#         "font-size: 17px; font-weight: bold; color: #38bdf8; letter-spacing: 1px;"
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
#     self.close_btn.setStyleSheet(
#         "QPushButton { background-color: #ef4444; border: none; border-radius: 7px; }"
#     )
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
#     was_offline = not self.is_online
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
#       if was_offline:
#         self.fetch_server_config()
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
#         strip, "WATER TANK", "-- ml", 0, "water", "#38bdf8"
#     )
#     self.charge_val, self.charge_bar = self.create_sensor_card(
#         strip, "CHARGER", "Ready", 100, "charging", "#4ade80"
#     )
#     self.sanit_val, self.sanit_bar = self.create_sensor_card(
#         strip, "SANITIZER", "-- Left", 0, "sanitizer", "#c084fc"
#     )
#     self.bandage_val, self.bandage_bar = self.create_sensor_card(
#         strip, "BANDAGES", "-- Left", 0, "bandage", "#f87171"
#     )
#     return strip

#   def create_sensor_card(
#       self, parent_layout, title, val_text, bar_val, icon_name, color
#   ):
#     card = QFrame()
#     card.setObjectName("SensorCard")
#     card.setFixedHeight(70)

#     layout = QHBoxLayout(card)
#     layout.setContentsMargins(10, 8, 12, 8)
#     layout.setSpacing(10)

#     icon_lbl = QLabel()
#     icon_lbl.setPixmap(get_icon_pixmap(icon_name, 36))
#     layout.addWidget(icon_lbl)

#     info_box = QVBoxLayout()
#     info_box.setSpacing(2)

#     lbl_title = QLabel(title)
#     lbl_title.setStyleSheet("font-size: 10px; color: #94a3b8; font-weight: bold;")

#     lbl_val = QLabel(val_text)
#     lbl_val.setStyleSheet(f"font-size: 16px; color: {color}; font-weight: bold;")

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

#   # ==========================================================================
#   #  STEP 1 & 2: PARALLEL NFC TAP -> VALIDATE -> START -> DISPATCH PER SLAVE
#   # ==========================================================================
#   def handle_slave_nfc_tap(self, slave_id: int, tx_uuid: str, nfc_token: str):
#     s_log = slave_loggers.get(slave_id, app_logger)
#     s_log.info("NFC TAP RECEIVED | TX=%s | Token=%s", tx_uuid, nfc_token)

#     if slave_id in self.station_tiles:
#       self.station_tiles[slave_id].set_verifying(tx_uuid)

#     worker = AuthorizeAndStartWorker(slave_id, tx_uuid, nfc_token)
#     worker.ready_to_dispense.connect(self.on_authorized_and_started)
#     self._track_worker(worker)

#   def on_authorized_and_started(self, result: dict):
#     source_slave_id = result.get("source_slave_id", 1)
#     tx_uuid = result.get("tx_uuid", "")

#     if not result.get("ok"):
#       msg = result.get("message", "Unauthorized Tap")
#       s_log = slave_loggers.get(source_slave_id, app_logger)
#       s_log.warning("REJECTED | TX=%s | Msg=%s", tx_uuid, msg)
#       if source_slave_id in self.station_tiles:
#         self.station_tiles[source_slave_id].set_error("Access Denied", msg)
#       return

#     data = result["data"]
#     service = data.get("service") or {}
#     slug = service.get("slug", "")
#     requested_qty = float(data.get("requested_qty") or 0)
#     requested_display = data.get("requested_display") or f"{int(round(requested_qty))}"

#     target_slave_id = SLUG_TO_SLAVE_ID.get(slug, source_slave_id)
#     # If tapped on a different reader than the authorized service, reset source tile
#     if target_slave_id != source_slave_id and source_slave_id in self.station_tiles:
#       self.station_tiles[source_slave_id].set_idle()

#     s_log = slave_loggers.get(target_slave_id, app_logger)
#     s_log.info(
#         "AUTHORIZED & STARTED | TX=%s | Slug=%s | TargetSlave=%d | Qty=%d",
#         tx_uuid,
#         slug,
#         target_slave_id,
#         int(round(requested_qty)),
#     )

#     if target_slave_id in self.station_tiles:
#       self.station_tiles[target_slave_id].set_authorized(requested_display)

#     if target_slave_id == 2:
#       self.sensor_data["charging_text"] = f"Active ({int(requested_qty)}s)"
#       self.refresh_sensor_widgets()

#     now = time.time()
#     self.active_tx_by_slave[target_slave_id] = {
#         "slave_id": target_slave_id,
#         "tx_uuid": tx_uuid,
#         "requested_qty": requested_qty,
#         "last_qty": 0.0,
#         "started_at": now,
#         "last_progress_api_at": 0.0,
#         "saw_busy": False,
#     }
#     self.rs485_thread.enqueue_dispense(target_slave_id, tx_uuid, requested_qty)

#   # ==========================================================================
#   #  STEP 3: INDEPENDENT PROGRESS API & TILE UPDATE PER SLAVE
#   # ==========================================================================
#   def handle_slave_busy(
#       self, slave_id: int, tx_uuid: str, actual_qty: float, reply: dict
#   ):
#     now = time.time()
#     qty_int = int(round(actual_qty))
#     tx_info = self.active_tx_by_slave.get(slave_id)
#     if not tx_info or tx_info["tx_uuid"] != tx_uuid:
#       slave_loggers.get(slave_id, app_logger).warning(
#           "Old/unknown BUSY ignored | TX=%s", tx_uuid
#       )
#       return
#     target_qty = tx_info["requested_qty"]

#     if tx_info:
#       tx_info["last_qty"] = actual_qty
#       tx_info["saw_busy"] = True
#       tx_info["last_reply"] = dict(reply)

#       if now - tx_info["last_progress_api_at"] >= 2.5:
#         tx_info["last_progress_api_at"] = now
#         meta = {"slave_id": slave_id, **reply}
#         if slave_id == 2:
#           meta.setdefault("port", 1)
#         self._spawn_api_task(
#             api_progress_transaction, tx_uuid, qty_int, meta
#         )

#     if slave_id in self.station_tiles:
#       self.station_tiles[slave_id].set_dispensing(qty_int, int(round(target_qty)))

#   # ==========================================================================
#   #  STEP 4 & 5: INDEPENDENT COMPLETE / FAIL + GET /v1/config REFRESH
#   # ==========================================================================
#   def handle_slave_idle_tick(self, slave_id: int, tank_cm: float):
#     tx_info = self.active_tx_by_slave.get(slave_id)
#     if tx_info:
#       elapsed = time.time() - tx_info["started_at"]
#       if tx_info["saw_busy"] or elapsed >= 10.0:
#         qty = tx_info["last_qty"]
#         meta = dict(tx_info.get("last_reply") or {})
#         if qty < tx_info["requested_qty"]:
#           meta["reason"] = "DONE_LOST"
#         self.handle_slave_done(slave_id, tx_info["tx_uuid"], qty, meta)

#   def handle_slave_done(
#       self, slave_id: int, tx_uuid: str, actual_qty: float, reply: dict | None = None
#   ):
#     if not tx_uuid or tx_uuid in self.completed_tx_ids:
#       return

#     tx_info = self.active_tx_by_slave.get(slave_id)
#     if tx_info and tx_info["tx_uuid"] != tx_uuid:
#       slave_loggers.get(slave_id, app_logger).warning(
#           "Old DONE ignored | TX=%s", tx_uuid
#       )
#       return
#     self.completed_tx_ids.add(tx_uuid)

#     duration_s = 1
#     if tx_info and tx_info["tx_uuid"] == tx_uuid:
#       duration_s = max(1, int(time.time() - tx_info["started_at"]))
#     self.active_tx_by_slave[slave_id] = None

#     qty_int = int(round(actual_qty))
#     s_log = slave_loggers.get(slave_id, app_logger)

#     meta = {"slave_id": slave_id, **(reply or {})}

#     reason = str(meta.get("reason", ""))
#     stopped_early = reason not in ("", "TARGET_REACHED")
#     if qty_int <= 0 or stopped_early:
#       code, message = STOP_REASONS.get(
#           reason, ("E12", "Dispenser delivered 0 quantity or sensor stalled")
#       )
#       s_log.error(
#           "DISPENSE FAILED | TX=%s | Qty=%d | Reason=%s", tx_uuid, qty_int, reason
#       )
#       self._spawn_api_task(
#           api_fail_transaction,
#           tx_uuid,
#           max(0, qty_int),
#           message,
#           code,
#           {
#               "stop_reason": reason or "UNKNOWN",
#               "duration_s": duration_s,
#               "slave_id": slave_id,
#           },
#       )
#       if slave_id == 2:
#         self.sensor_data["charging_text"] = "Ready"
#         self.refresh_sensor_widgets()
#       if slave_id in self.station_tiles:
#         self.station_tiles[slave_id].set_error(
#             "Stopped Early" if qty_int > 0 else "Dispense Failed", message
#         )
#       return

#     s_log.info(
#         "COMPLETED ACK | TX=%s | ActualQty=%d | Duration=%ds",
#         tx_uuid,
#         qty_int,
#         duration_s,
#     )
#     comp_worker = CompleteAndRefreshWorker(tx_uuid, qty_int, duration_s, meta)
#     comp_worker.config_loaded.connect(self.apply_server_config)
#     self._track_worker(comp_worker)

#     if slave_id == 2:
#       self.sensor_data["charging_text"] = "Ready"
#       self.refresh_sensor_widgets()

#     if slave_id in self.station_tiles:
#       self.station_tiles[slave_id].set_completed(qty_int)

#   def refresh_sensor_widgets(self):
#     self.water_val.setText(self.sensor_data["water_text"])
#     self.water_bar.setValue(self.sensor_data["water_pct"])

#     self.charge_val.setText(self.sensor_data["charging_text"])
#     self.charge_bar.setValue(self.sensor_data["charging_pct"])

#     self.sanit_val.setText(self.sensor_data["sanitizer_text"])
#     self.sanit_bar.setValue(self.sensor_data["sanitizer_pct"])

#     self.bandage_val.setText(self.sensor_data["bandage_text"])
#     self.bandage_bar.setValue(self.sensor_data["bandage_pct"])

#   def update_live_data(self):
#     self.clock_lbl.setText(datetime.now().strftime("%d %b %Y  |  %I:%M:%S %p"))

#     now = time.time()
#     for sid, tx_info in list(self.active_tx_by_slave.items()):
#       if not tx_info:
#         continue
#       limit_s = 65
#       if sid == 1:  # slave: 10s + 0.12s per ml
#         limit_s = max(65, 20 + tx_info["requested_qty"] * 0.12)
#       if now - tx_info["started_at"] > limit_s:
#         tx_uuid = tx_info["tx_uuid"]
#         qty_int = int(round(tx_info["last_qty"]))
#         self.completed_tx_ids.add(tx_uuid)
#         self.active_tx_by_slave[sid] = None
#         self._spawn_api_task(
#             api_fail_transaction,
#             tx_uuid,
#             qty_int,
#             f"Hardware dispense timeout exceeded {int(limit_s)}s",
#             "E15",
#         )
#         if sid in self.station_tiles:
#           self.station_tiles[sid].set_error(
#               "Dispense Timeout", f"Exceeded {int(limit_s)}s limit"
#           )

#   def keyPressEvent(self, event):
#     if event.key() == Qt.Key.Key_Escape:
#       if self.isFullScreen():
#         self.showNormal()
#       else:
#         self.showFullScreen()

#   def closeEvent(self, event):
#     self.timer.stop()
#     if hasattr(self, "rs485_thread"):
#       self.rs485_thread.stop()
#     if hasattr(self, "net_thread"):
#       self.net_thread.stop()
#     if hasattr(self, "heartbeat_thread"):
#       self.heartbeat_thread.stop()
#     event.accept()


# def graceful_shutdown(app, window):
#   window.close()
#   app.quit()


# if __name__ == "__main__":
#   app = QApplication(sys.argv)
#   window = SmartKioskWindow()
#   window.showFullScreen()

#   signal.signal(signal.SIGINT, lambda *args: graceful_shutdown(app, window))
#   sig_timer = QTimer()
#   sig_timer.start(200)
#   sig_timer.timeout.connect(lambda: None)

#   sys.exit(app.exec())



from datetime import datetime
import json
import logging
import os
import queue
import signal
import socket
import sys
import time
import urllib.error
import urllib.request

from PyQt6.QtCore import (
    Qt,
    QThread,
    QTimer,
    pyqtSignal,
)
from PyQt6.QtGui import QColor, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

try:
  import serial
except ImportError:
  serial = None

try:
  import lgpio
except ImportError:
  lgpio = None

# ============================================================================
#  PATHS & DEDICATED LOGGERS (1 API Log + 4 Separate Slave Logs)
# ============================================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ICON_DIR = os.path.join(BASE_DIR, "icons")
LOG_DIR = os.path.join(BASE_DIR, "logs")
os.makedirs(LOG_DIR, exist_ok=True)


def setup_file_logger(name: str, filename: str) -> logging.Logger:
  lg = logging.getLogger(name)
  lg.setLevel(logging.INFO)
  lg.propagate = False
  if not lg.handlers:
    fh = logging.FileHandler(os.path.join(LOG_DIR, filename), encoding="utf-8")
    fh.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    )
    lg.addHandler(fh)
  return lg


app_logger = setup_file_logger("smart_kiosk", "app.log")
api_logger = setup_file_logger("api_logger", "api.log")
slave_loggers = {
    1: setup_file_logger("slave_1", "slave_1_water.log"),
    2: setup_file_logger("slave_2", "slave_2_charging.log"),
    3: setup_file_logger("slave_3", "slave_3_sanitizer.log"),
    4: setup_file_logger("slave_4", "slave_4_firstaid.log"),
}

SLUG_TO_SLAVE_ID = {
    "water": 1,
    "charging": 2,
    "sanitizer": 3,
    "first-aid": 4,
}

SLAVE_ID_TO_SLUG = {v: k for k, v in SLUG_TO_SLAVE_ID.items()}

# Max tank height (cm) per slave for percentage calculation in /progress meta
TANK_MAX_CM = {
    1: 40.0,  # update if your water tank height differs
    3: 20.0,  # sanitizer tank: 20 cm
}

STATION_META = {
    1: {
        "title": "DRINKING WATER",
        "icon": "water",
        "color": "#38bdf8",
        "unit": "ml",
    },
    2: {
        "title": "MOBILE CHARGING",
        "icon": "charging",
        "color": "#4ade80",
        "unit": "s",
    },
    3: {
        "title": "HAND SANITIZER",
        "icon": "sanitizer",
        "color": "#c084fc",
        "unit": "units",
    },
    4: {
        "title": "FIRST AID KIT",
        "icon": "bandage",
        "color": "#f87171",
        "unit": "unit",
    },
}

# Valid completion reasons from slaves
VALID_DONE_REASONS = {"", "TARGET_REACHED", "HAND_DISPENSE_DONE", "DONE", "OK"}

# Slave stop reason -> (error code, message)
STOP_REASONS = {
    "NO_BOTTLE": ("E11", "Bottle missing at start"),
    "NO_FLOW": ("E12", "No water flow detected"),
    "BOTTLE_REMOVED": ("E13", "Bottle removed during filling"),
    "MASTER_STOP": ("E14", "Stopped by master"),
    "SAFETY_TIMEOUT": ("E15", "Safety timeout on dispenser"),
    "DONE_LOST": ("E16", "Final status not received from dispenser"),
}

ICON_URLS = {
    "water": "https://img.icons8.com/3d-fluency/94/water.png",
    "charging": "https://img.icons8.com/3d-fluency/94/lightning-bolt.png",
    "sanitizer": "https://img.icons8.com/?size=100&id=OuRQVltBigcu&format=png",
    "bandage": "https://img.icons8.com/3d-fluency/94/bandage.png",
    "nfc": "https://img.icons8.com/fluency/96/nfc-logo.png",
    "phone": "https://img.icons8.com/3d-fluency/94/smartphone.png",
    "user": "https://img.icons8.com/fluency/48/checked-user-male.png",
}


def load_env(env_path=None):
  if env_path is None:
    env_path = os.path.join(BASE_DIR, ".env")
  if not os.path.exists(env_path):
    return
  with open(env_path, "r", encoding="utf-8") as f:
    for raw_line in f:
      line = raw_line.strip()
      if not line or line.startswith("#") or "=" not in line:
        continue
      key, value = raw_line.split("=", 1)
      os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env()
API_ENDPOINT = os.environ.get(
    "API_ENDPOINT", "https://hardware.riderrelief.eu"
).rstrip("/")
X_CONTAINER_KEY = os.environ.get("X_CONTAINER_KEY", "")
RS485_PORT = os.environ.get("RS485_PORT", "/dev/ttyAMA0")
RS485_BAUD = int(os.environ.get("RS485_BAUD", "38400"))
RS485_DE_PIN = int(os.environ.get("RS485_DE_PIN", "18"))

try:
  HEARTBEAT_INTERVAL_SEC = max(
      1, int(os.environ.get("HEARTBEAT_INTERVAL_SEC", "30"))
  )
except ValueError:
  HEARTBEAT_INTERVAL_SEC = 30


def format_tank_meta(slave_id: int, tank_cm: float | None) -> dict:
  """Build service & tank level metadata for /progress and /complete APIs."""
  slug = SLAVE_ID_TO_SLUG.get(slave_id, f"slave-{slave_id}")
  meta = {"slave_id": slave_id, "service": slug}
  if tank_cm is not None and tank_cm >= 0:
    max_cm = TANK_MAX_CM.get(slave_id)
    meta["tank_level_cm"] = round(float(tank_cm), 1)
    if max_cm and max_cm > 0:
      pct = round(min(100.0, max(0.0, (float(tank_cm) / max_cm) * 100.0)), 1)
      meta["tank_max_cm"] = max_cm
      meta["tank_level_pct"] = pct
      meta["tank_status"] = (
          f"Service: {slug} | Tank Level: {float(tank_cm):.1f} cm /"
          f" {max_cm:g} cm ({pct:.1f}%)"
      )
    else:
      meta["tank_status"] = (
          f"Service: {slug} | Tank Level: {float(tank_cm):.1f} cm"
      )
  return meta


# ============================================================================
#  API CLIENT HELPERS (GET /v1/config + 5 Transaction POST APIs)
# ============================================================================
def _get_api(path: str) -> dict | None:
  url = f"{API_ENDPOINT}{path}"
  headers = {
      "Accept": "application/json",
      "X-Container-Key": X_CONTAINER_KEY,
      "User-Agent": "SmartUtilityStation/1.0",
  }

  api_logger.info("GET %s", url)
  try:
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=10) as resp:
      resp_text = resp.read().decode("utf-8", errors="replace")
      api_logger.info(
          "GET %s | STATUS=%s | RESP=%s", url, resp.status, resp_text
      )
      return json.loads(resp_text) if resp_text else {}
  except urllib.error.HTTPError as e:
    err_body = e.read().decode("utf-8", errors="replace")
    api_logger.error(
        "GET %s | HTTP_ERROR=%s | REASON=%s | BODY=%s",
        url,
        e.code,
        e.reason,
        err_body,
    )
  except Exception as e:
    api_logger.error("GET %s | EXCEPTION=%s", url, e)
  return None


def _post_api(path: str, payload: dict | None = None) -> dict | None:
  url = f"{API_ENDPOINT}{path}"
  body_bytes = json.dumps(payload).encode("utf-8") if payload is not None else b""

  headers = {
      "Content-Type": "application/json",
      "Accept": "application/json",
      "X-Container-Key": X_CONTAINER_KEY,
      "User-Agent": "SmartUtilityStation/1.0",
  }

  req_log = json.dumps(payload) if payload is not None else "{}"
  api_logger.info("POST %s | REQ=%s", url, req_log)
  try:
    req = urllib.request.Request(
        url, data=body_bytes, headers=headers, method="POST"
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
      resp_text = resp.read().decode("utf-8", errors="replace")
      api_logger.info(
          "POST %s | STATUS=%s | RESP=%s", url, resp.status, resp_text
      )
      return json.loads(resp_text) if resp_text else {}
  except urllib.error.HTTPError as e:
    err_body = e.read().decode("utf-8", errors="replace")
    api_logger.error(
        "POST %s | HTTP_ERROR=%s | REASON=%s | BODY=%s",
        url,
        e.code,
        e.reason,
        err_body,
    )
  except Exception as e:
    api_logger.error("POST %s | EXCEPTION=%s", url, e)
  return None


def api_get_config() -> dict | None:
  return _get_api("/v1/config")


def api_validate_nfc(tx_uuid: str, nfc_token: str) -> dict | None:
  return _post_api("/v1/nfc/validate", {"uuid": tx_uuid, "token": nfc_token})


def api_start_transaction(tx_uuid: str) -> dict | None:
  return _post_api(f"/v1/transactions/{tx_uuid}/start")


def api_progress_transaction(
    tx_uuid: str, actual_qty: float, meta: dict | None = None
) -> dict | None:
  body = {"actual_qty": int(round(actual_qty))}
  if meta:
    body["meta"] = meta
  return _post_api(f"/v1/transactions/{tx_uuid}/progress", body)


def api_complete_transaction(
    tx_uuid: str, actual_qty: float, duration_s: int, meta: dict | None = None
) -> dict | None:
  return _post_api(
      f"/v1/transactions/{tx_uuid}/complete",
      {
          "actual_qty": int(round(actual_qty)),
          "meta": {**(meta or {}), "duration_s": max(1, int(duration_s))},
      },
  )


def api_fail_transaction(
    tx_uuid: str,
    actual_qty: float,
    reason: str,
    code: str = "E01",
    extra_meta: dict | None = None,
) -> dict | None:
  return _post_api(
      f"/v1/transactions/{tx_uuid}/fail",
      {
          "actual_qty": int(round(actual_qty)),
          "reason": reason,
          "meta": {"code": code, **(extra_meta or {})},
      },
  )


# ============================================================================
#  BACKGROUND API WORKER THREADS (Non-blocking UI & RS-485)
# ============================================================================
class ConfigFetchWorker(QThread):
  config_loaded = pyqtSignal(dict)

  def run(self):
    resp = api_get_config()
    if resp and "data" in resp:
      self.config_loaded.emit(resp["data"])


class AuthorizeAndStartWorker(QThread):
  ready_to_dispense = pyqtSignal(dict)

  def __init__(self, source_slave_id: int, tx_uuid: str, nfc_token: str):
    super().__init__()
    self.source_slave_id = source_slave_id
    self.tx_uuid = tx_uuid
    self.nfc_token = nfc_token

  def run(self):
    val_resp = api_validate_nfc(self.tx_uuid, self.nfc_token)
    if not val_resp or "data" not in val_resp:
      self.ready_to_dispense.emit({
          "ok": False,
          "source_slave_id": self.source_slave_id,
          "tx_uuid": self.tx_uuid,
          "message": "Unable to verify NFC token with server.",
      })
      return

    data = val_resp["data"]
    status = data.get("status", "")
    if status != "authorized":
      err_msg = (val_resp.get("meta") or {}).get("message", f"Status: {status}")
      self.ready_to_dispense.emit({
          "ok": False,
          "source_slave_id": self.source_slave_id,
          "tx_uuid": self.tx_uuid,
          "message": err_msg,
      })
      return

    start_resp = api_start_transaction(self.tx_uuid)
    start_data = (start_resp or {}).get("data") or data

    self.ready_to_dispense.emit({
        "ok": True,
        "source_slave_id": self.source_slave_id,
        "tx_uuid": self.tx_uuid,
        "data": start_data,
    })


class CompleteAndRefreshWorker(QThread):
  config_loaded = pyqtSignal(dict)

  def __init__(self, tx_uuid: str, actual_qty: int, duration_s: int, meta: dict):
    super().__init__()
    self.tx_uuid = tx_uuid
    self.actual_qty = actual_qty
    self.duration_s = duration_s
    self.meta = meta

  def run(self):
    api_complete_transaction(
        self.tx_uuid, self.actual_qty, self.duration_s, self.meta
    )
    cfg_resp = api_get_config()
    if cfg_resp and "data" in cfg_resp:
      self.config_loaded.emit(cfg_resp["data"])


class FireAndForgetApiWorker(QThread):

  def __init__(self, fn, *args, **kwargs):
    super().__init__()
    self.fn = fn
    self.args = args
    self.kwargs = kwargs

  def run(self):
    self.fn(*self.args, **self.kwargs)


# ============================================================================
#  RS-485 MASTER POLLING & COMMAND THREAD (38400 Baud + Frame Recovery)
# ============================================================================
class Rs485MasterThread(QThread):
  tap_received = pyqtSignal(int, str, str)  # slave_id, TX, Token
  dispense_done = pyqtSignal(int, str, float, object)  # slave_id, TX, qty, reply
  dispense_busy = pyqtSignal(int, str, float, object)  # slave_id, TX, qty, reply
  tank_updated = pyqtSignal(int, float)  # slave_id, tank_cm

  def __init__(self, port: str, baud: int, de_pin: int = -1):
    super().__init__()
    self.port = port
    self.baud = baud
    self.de_pin = de_pin
    self._running = True
    self.cmd_queue = queue.Queue()
    self.ser = None
    self.gpio_handle = None
    self.slave_online = {1: False, 2: False, 3: False, 4: False}

  def enqueue_dispense(self, slave_id: int, tx_uuid: str, requested_qty: float):
    self.cmd_queue.put({
        "to": slave_id,
        "slave_id": slave_id,
        "cmd": "DISPENSE",
        "status": "authorized",
        "TX": tx_uuid,
        "requested_qty": requested_qty,
    })

  def _set_de(self, high: bool):
    if self.gpio_handle is not None and self.de_pin >= 0:
      lgpio.gpio_write(self.gpio_handle, self.de_pin, 1 if high else 0)

  def _init_hardware(self):
    if self.de_pin >= 0:
      if lgpio is None:
        app_logger.error(
            "lgpio not available for RS485_DE_PIN=%d. Run: sudo apt install -y"
            " python3-lgpio",
            self.de_pin,
        )
        return False
      try:
        chip = 4 if os.path.exists("/dev/gpiochip4") else 0
        self.gpio_handle = lgpio.gpiochip_open(chip)
        lgpio.gpio_claim_output(self.gpio_handle, self.de_pin, 0)
        app_logger.info(
            "RS-485 DE/RE initialized on gpiochip%d BCM %d", chip, self.de_pin
        )
      except Exception as e:
        app_logger.error("Failed to claim RS485_DE_PIN %d: %s", self.de_pin, e)
        return False

    if serial is None:
      app_logger.error("pyserial not installed!")
      return False

    try:
      self.ser = serial.Serial(
          port=self.port,
          baudrate=self.baud,
          timeout=0.35,
          write_timeout=0.5,
      )
      app_logger.info("RS-485 opened on %s @ %d baud", self.port, self.baud)
      return True
    except Exception as e:
      app_logger.error("Failed to open RS-485 port %s: %s", self.port, e)
      return False

  def _send_and_receive(
      self, target_slave_id: int, payload_dict: dict
  ) -> dict | None:
    if not self.ser or not self.ser.is_open:
      return None

    raw_out = json.dumps(payload_dict, separators=(",", ":"))
    s_log = slave_loggers.get(target_slave_id, app_logger)
    line = ""

    try:
      if self.ser.in_waiting:
        stale = self.ser.read(self.ser.in_waiting)
        s_log.warning("LATE/STRAY data before TX: %r", stale)
      self._set_de(True)
      time.sleep(0.002)

      self.ser.write(("     \n" + raw_out + "\n").encode("utf-8"))
      self.ser.flush()

      time.sleep(0.001)
      self._set_de(False)

      if payload_dict.get("cmd") != "POLL":
        s_log.info("MASTER -> SLAVE %d | %s", target_slave_id, raw_out)

      for _ in range(3):
        raw_line = self.ser.readline().decode("utf-8", errors="replace")
        cleaned = raw_line.replace("\x00", "").strip()
        if not cleaned:
          continue
        if "{" in cleaned:
          line = cleaned[cleaned.index("{") :]
          break
        for marker in ('"from":', 'om":', '"slave_id":'):
          if marker in cleaned:
            idx_m = cleaned.index(marker)
            prefix = (
                '{"from":' if marker in ('"from":', 'om":') else "{" + marker
            )
            line = prefix + cleaned[idx_m + len(marker) :]
            break
        if line.startswith("{"):
          break

      if not line or not line.startswith("{"):
        return None

      reply = json.loads(line)
      if not self.slave_online.get(target_slave_id):
        self.slave_online[target_slave_id] = True
        s_log.info("SLAVE %d ONLINE | First reply: %s", target_slave_id, line)

      if reply.get("status") != "IDLE":
        s_log.info("SLAVE %d -> MASTER | %s", target_slave_id, line)
      return reply
    except json.JSONDecodeError:
      if len(line) > 3:
        s_log.warning("Corrupt frame from SLAVE %d: %s", target_slave_id, line)
    except Exception as e:
      s_log.error("RS-485 I/O error on SLAVE %d: %s", target_slave_id, e)
    return None

  def _handle_reply(self, sid: int, reply: dict | None):
    if not reply or (reply.get("slave_id") != sid and reply.get("from") != sid):
      return
    # Update tank level whenever slave sends tank_cm in any packet
    if "tank_cm" in reply:
      try:
        self.tank_updated.emit(sid, float(reply.get("tank_cm", -1.0)))
      except (TypeError, ValueError):
        pass

    status = reply.get("status", "")
    tx = reply.get("TX", "")
    if status == "TAP":
      token = reply.get("Token", "")
      if tx and token:
        self.tap_received.emit(sid, tx, token)
    elif status == "DONE":
      self.dispense_done.emit(
          sid, tx, float(reply.get("actual_qty", 0.0)), reply
      )
    elif status == "BUSY":
      self.dispense_busy.emit(
          sid, tx, float(reply.get("actual_qty", 0.0)), reply
      )

  def run(self):
    if not self._init_hardware():
      return

    slave_ids = [1, 2, 3, 4]
    idx = 0

    while self._running:
      while not self.cmd_queue.empty():
        cmd_pkt = self.cmd_queue.get_nowait()
        target = cmd_pkt["to"]
        self._handle_reply(target, self._send_and_receive(target, cmd_pkt))
        self.msleep(40)

      sid = slave_ids[idx]
      idx = (idx + 1) % len(slave_ids)
      self._handle_reply(
          sid, self._send_and_receive(sid, {"to": sid, "cmd": "POLL"})
      )

      self.msleep(50)

    if self.ser and self.ser.is_open:
      self.ser.close()
    if self.gpio_handle is not None:
      lgpio.gpiochip_close(self.gpio_handle)

  def stop(self):
    self._running = False
    self.wait(1500)


# ============================================================================
#  HEARTBEAT & NETWORK THREADS
# ============================================================================
class HeartbeatThread(QThread):

  def __init__(self, endpoint: str, container_key: str, interval_sec: int = 30):
    super().__init__()
    self.endpoint = endpoint.rstrip("/")
    self.container_key = container_key
    self.interval_sec = interval_sec
    self._running = True

  def set_interval(self, new_interval_sec: int):
    if new_interval_sec >= 5:
      self.interval_sec = int(new_interval_sec)

  def run(self):
    if not self.endpoint or not self.container_key:
      api_logger.warning(
          "Heartbeat skipped: API_ENDPOINT or X_CONTAINER_KEY missing"
      )
      return
    url = f"{self.endpoint}/v1/heartbeat"
    api_logger.info(
        "Heartbeat started: url=%s interval=%ss", url, self.interval_sec
    )
    while self._running:
      try:
        req = urllib.request.Request(
            url,
            data=b"",
            headers={
                "X-Container-Key": self.container_key,
                "User-Agent": "SmartUtilityStation/1.0",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
          api_logger.info("Heartbeat OK: status=%s", resp.status)
      except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        api_logger.error(
            "Heartbeat HTTP error: status=%s reason=%s body=%s",
            e.code,
            e.reason,
            body,
        )
      except Exception as e:
        api_logger.error("Heartbeat failed: %s", e)

      slept_tenths = 0
      while self._running and slept_tenths < (self.interval_sec * 10):
        self.msleep(100)
        slept_tenths += 1

  def stop(self):
    self._running = False
    self.wait(1000)


class NetworkMonitorThread(QThread):
  status_changed = pyqtSignal(bool)

  def __init__(self, interval_sec=4):
    super().__init__()
    self.interval_sec = interval_sec
    self._running = True

  def check_internet(self):
    for host in ("8.8.8.8", "1.1.1.1"):
      try:
        with socket.create_connection((host, 53), timeout=2):
          return True
      except OSError:
        continue
    return False

  def run(self):
    while self._running:
      self.status_changed.emit(self.check_internet())
      for _ in range(self.interval_sec * 10):
        if not self._running:
          break
        self.msleep(100)

  def stop(self):
    self._running = False
    self.wait(1000)


# ============================================================================
#  UI HELPERS & MULTI-STATION TILE WIDGET
# ============================================================================
def get_icon_pixmap(name, size=64):
  os.makedirs(ICON_DIR, exist_ok=True)
  file_path = os.path.join(ICON_DIR, f"{name}.png")

  if not os.path.exists(file_path) and name in ICON_URLS:
    try:
      req = urllib.request.Request(
          ICON_URLS[name], headers={"User-Agent": "Mozilla/5.0"}
      )
      with urllib.request.urlopen(req, timeout=5) as resp, open(
          file_path, "wb"
      ) as f:
        f.write(resp.read())
    except Exception:
      pass

  pixmap = QPixmap(file_path)
  if pixmap.isNull():
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor("#38bdf8"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(4, 4, size - 8, size - 8)
    painter.end()

  return pixmap.scaled(
      size,
      size,
      Qt.AspectRatioMode.KeepAspectRatio,
      Qt.TransformationMode.SmoothTransformation,
  )


class StationTileWidget(QFrame):
  """Independent live status card for each of the 4 dispensing stations."""

  def __init__(self, slave_id: int, parent=None):
    super().__init__(parent)
    self.slave_id = slave_id
    meta = STATION_META[slave_id]
    self.accent_color = meta["color"]
    self.unit = meta["unit"]
    self.reset_timer = QTimer(self)
    self.reset_timer.setSingleShot(True)
    self.reset_timer.timeout.connect(self.set_idle)

    self.setObjectName("StationTile")
    self.setStyleSheet(self._card_css("#1e293b", "#131b2e"))

    layout = QHBoxLayout(self)
    layout.setContentsMargins(16, 12, 16, 12)
    layout.setSpacing(14)

    # Left: Service Icon + NFC Badge
    left_col = QVBoxLayout()
    left_col.setAlignment(Qt.AlignmentFlag.AlignCenter)
    self.icon_lbl = QLabel()
    self.icon_lbl.setPixmap(get_icon_pixmap(meta["icon"], 56))
    self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    left_col.addWidget(self.icon_lbl)
    layout.addLayout(left_col)

    # Right: Title, State Badge, Status Text, Progress Bar
    right_col = QVBoxLayout()
    right_col.setSpacing(4)

    top_row = QHBoxLayout()
    self.title_lbl = QLabel(f"#{slave_id}  {meta['title']}")
    self.title_lbl.setStyleSheet(
        f"font-size: 13px; font-weight: bold; color: {self.accent_color};"
    )
    self.pill_lbl = QLabel("READY")
    self.pill_lbl.setStyleSheet(
        self._pill_css("#94a3b8", "rgba(148,163,184,0.15)")
    )
    top_row.addWidget(self.title_lbl)
    top_row.addStretch()
    top_row.addWidget(self.pill_lbl)
    right_col.addLayout(top_row)

    self.status_lbl = QLabel("Tap NFC Phone / Card")
    self.status_lbl.setStyleSheet(
        "font-size: 16px; font-weight: bold; color: #f8fafc;"
    )
    right_col.addWidget(self.status_lbl)

    self.detail_lbl = QLabel("Waiting for user...")
    self.detail_lbl.setStyleSheet("font-size: 12px; color: #94a3b8;")
    right_col.addWidget(self.detail_lbl)

    self.prog_bar = QProgressBar()
    self.prog_bar.setRange(0, 100)
    self.prog_bar.setValue(0)
    self.prog_bar.setTextVisible(False)
    self.prog_bar.setStyleSheet(f"""
        QProgressBar {{ background-color: #1e293b; border-radius: 3px; height: 6px; }}
        QProgressBar::chunk {{ background-color: {self.accent_color}; border-radius: 3px; }}
    """)
    right_col.addWidget(self.prog_bar)

    layout.addLayout(right_col, stretch=1)

  def _card_css(self, border_hex: str, bg_hex: str) -> str:
    return f"""
        QFrame#StationTile {{
            background-color: {bg_hex};
            border: 2px solid {border_hex};
            border-radius: 16px;
        }}
    """

  def _pill_css(self, fg_hex: str, bg_rgba: str) -> str:
    return f"""
        background-color: {bg_rgba};
        color: {fg_hex};
        border-radius: 8px;
        padding: 2px 8px;
        font-size: 10px;
        font-weight: bold;
    """

  def set_idle(self):
    self.reset_timer.stop()
    self.setStyleSheet(self._card_css("#1e293b", "#131b2e"))
    self.pill_lbl.setText("READY")
    self.pill_lbl.setStyleSheet(
        self._pill_css("#94a3b8", "rgba(148,163,184,0.15)")
    )
    self.status_lbl.setText("Tap NFC Phone / Card")
    self.detail_lbl.setText("Ready for next user")
    self.prog_bar.setValue(0)

  def set_verifying(self, tx_uuid: str):
    self.reset_timer.stop()
    self.setStyleSheet(self._card_css("#38bdf8", "#16243d"))
    self.pill_lbl.setText("VERIFYING")
    self.pill_lbl.setStyleSheet(
        self._pill_css("#38bdf8", "rgba(56,189,248,0.2)")
    )
    self.status_lbl.setText("Validating NFC Token...")
    self.detail_lbl.setText(f"TX: {tx_uuid[:13]}...")
    self.prog_bar.setValue(15)

  def set_authorized(self, requested_display: str):
    self.reset_timer.stop()
    self.setStyleSheet(self._card_css(self.accent_color, "#16243d"))
    self.pill_lbl.setText("STARTING")
    self.pill_lbl.setStyleSheet(
        self._pill_css("#4ade80", "rgba(74,222,128,0.2)")
    )
    self.status_lbl.setText(f"Authorized: {requested_display}")
    self.detail_lbl.setText("Activating dispenser...")
    self.prog_bar.setValue(25)

  def set_dispensing(self, current_qty: int, target_qty: int):
    self.reset_timer.stop()
    self.setStyleSheet(self._card_css(self.accent_color, "#182844"))
    self.pill_lbl.setText("IN PROGRESS")
    self.pill_lbl.setStyleSheet(
        self._pill_css(self.accent_color, "rgba(56,189,248,0.2)")
    )
    target_int = max(1, int(round(target_qty)))
    pct = min(98, max(10, int(round((current_qty / target_int) * 100))))
    self.status_lbl.setText(
        f"Dispensing: {current_qty} / {target_int} {self.unit}"
    )
    self.detail_lbl.setText("Please wait, do not remove item")
    self.prog_bar.setValue(pct)

  def set_completed(self, actual_qty: int, auto_reset_ms: int = 3500):
    self.setStyleSheet(self._card_css("#22c55e", "#122923"))
    self.pill_lbl.setText("COMPLETED")
    self.pill_lbl.setStyleSheet(
        self._pill_css("#4ade80", "rgba(34,197,94,0.25)")
    )
    self.status_lbl.setText(f"Done! Delivered {actual_qty} {self.unit}")
    self.detail_lbl.setText("Thank you! Collect your item")
    self.prog_bar.setValue(100)
    self.reset_timer.start(auto_reset_ms)

  def set_error(self, title: str, reason: str, auto_reset_ms: int = 3500):
    self.setStyleSheet(self._card_css("#ef4444", "#2a141b"))
    self.pill_lbl.setText("FAILED")
    self.pill_lbl.setStyleSheet(
        self._pill_css("#f87171", "rgba(239,68,68,0.25)")
    )
    self.status_lbl.setText(title)
    self.detail_lbl.setText(reason[:42])
    self.prog_bar.setValue(0)
    self.reset_timer.start(auto_reset_ms)


# ============================================================================
#  MAIN KIOSK WINDOW (Supports 4 Simultaneous Transactions)
# ============================================================================
class SmartKioskWindow(QMainWindow):

  def __init__(self):
    super().__init__()
    self.setWindowTitle("Smart Utility Kiosk")
    self.setFixedSize(800, 480)

    self.max_capacity = {
        "water": 5000,
        "sanitizer": 100,
        "first-aid": 100,
        "charging": 100,
    }

    self.sensor_data = {
        "water_text": "-- ml",
        "water_pct": 0,
        "charging_text": "Ready",
        "charging_pct": 100,
        "sanitizer_text": "-- Left",
        "sanitizer_pct": 0,
        "bandage_text": "-- Left",
        "bandage_pct": 0,
    }
    self.is_online = False
    self.active_workers = []
    self.completed_tx_ids = set()

    # Latest tank level in cm reported by each slave
    self.tank_cm_by_slave = {
        1: None,
        2: None,
        3: None,
        4: None,
    }

    # Independent active transaction slot per Slave (1..4)
    self.active_tx_by_slave = {
        1: None,
        2: None,
        3: None,
        4: None,
    }

    self.setStyleSheet("""
            QMainWindow { background-color: #090d16; }
            QLabel { color: #f8fafc; font-family: 'DejaVu Sans', 'Helvetica Neue', sans-serif; }
            QFrame#SensorCard { background-color: #131b2e; border: 1px solid #1e293b; border-radius: 14px; }
            QProgressBar { background-color: #1e293b; border-radius: 3px; height: 6px; text-align: center; }
        """)

    central = QWidget()
    self.setCentralWidget(central)
    main_layout = QVBoxLayout(central)
    main_layout.setContentsMargins(14, 10, 14, 12)
    main_layout.setSpacing(10)

    # 1. Top Header Bar
    main_layout.addLayout(self.build_header())

    # 2. Live Inventory Strip (Updated via GET /v1/config)
    main_layout.addLayout(self.build_sensor_strip())

    # 3. 2x2 Simultaneous Multi-Station Grid
    grid = QGridLayout()
    grid.setSpacing(10)
    self.station_tiles = {
        1: StationTileWidget(1),
        2: StationTileWidget(2),
        3: StationTileWidget(3),
        4: StationTileWidget(4),
    }
    grid.addWidget(self.station_tiles[1], 0, 0)
    grid.addWidget(self.station_tiles[2], 0, 1)
    grid.addWidget(self.station_tiles[3], 1, 0)
    grid.addWidget(self.station_tiles[4], 1, 1)
    main_layout.addLayout(grid, stretch=1)

    self.timer = QTimer(self)
    self.timer.timeout.connect(self.update_live_data)
    self.timer.start(1000)
    self.update_live_data()

    # Background Threads
    self.net_thread = NetworkMonitorThread(interval_sec=4)
    self.net_thread.status_changed.connect(self.update_network_status)
    self.net_thread.start()

    self.heartbeat_thread = HeartbeatThread(
        API_ENDPOINT, X_CONTAINER_KEY, interval_sec=HEARTBEAT_INTERVAL_SEC
    )
    self.heartbeat_thread.start()

    self.rs485_thread = Rs485MasterThread(
        RS485_PORT, RS485_BAUD, RS485_DE_PIN
    )
    self.rs485_thread.tap_received.connect(self.handle_slave_nfc_tap)
    self.rs485_thread.dispense_busy.connect(self.handle_slave_busy)
    self.rs485_thread.dispense_done.connect(self.handle_slave_done)
    self.rs485_thread.tank_updated.connect(self.handle_slave_idle_tick)
    self.rs485_thread.start()

    # Initial GET /v1/config on startup
    self.fetch_server_config()

  def _track_worker(self, worker: QThread):
    worker.finished.connect(
        lambda: self.active_workers.remove(worker)
        if worker in self.active_workers
        else None
    )
    self.active_workers.append(worker)
    worker.start()

  def _spawn_api_task(self, fn, *args, **kwargs):
    self._track_worker(FireAndForgetApiWorker(fn, *args, **kwargs))

  # ==========================================================================
  #  GET /v1/config FETCH & DASHBOARD CARD UPDATER
  # ==========================================================================
  def fetch_server_config(self):
    worker = ConfigFetchWorker()
    worker.config_loaded.connect(self.apply_server_config)
    self._track_worker(worker)

  def apply_server_config(self, cfg_data: dict):
    hb_interval = cfg_data.get("heartbeat_interval")
    if isinstance(hb_interval, int) and hb_interval > 0:
      self.heartbeat_thread.set_interval(hb_interval)

    services = cfg_data.get("services") or []
    for srv in services:
      slug = srv.get("slug", "")
      status = srv.get("status", "active")
      available = bool(srv.get("available", True))
      inv = int(srv.get("inventory_level") or 0)
      unit = srv.get("unit", "")

      if slug in self.max_capacity and inv > self.max_capacity[slug]:
        self.max_capacity[slug] = inv

      if slug == "water":
        if not available or status != "active":
          self.sensor_data["water_text"] = "Offline"
          self.sensor_data["water_pct"] = 0
        else:
          pct = min(
              100, max(0, int(round((inv / self.max_capacity["water"]) * 100)))
          )
          self.sensor_data["water_text"] = f"{inv} {unit}".strip()
          self.sensor_data["water_pct"] = pct

      elif slug == "charging":
        if not available or status != "active" or inv <= 0:
          self.sensor_data["charging_text"] = "Offline"
          self.sensor_data["charging_pct"] = 0
        else:
          if self.active_tx_by_slave[2] is None:
            self.sensor_data["charging_text"] = "Ready"
            self.sensor_data["charging_pct"] = min(100, max(0, inv))

      elif slug == "sanitizer":
        if not available or status != "active":
          self.sensor_data["sanitizer_text"] = "Offline"
          self.sensor_data["sanitizer_pct"] = 0
        else:
          pct = min(
              100,
              max(0, int(round((inv / self.max_capacity["sanitizer"]) * 100))),
          )
          self.sensor_data["sanitizer_text"] = f"{inv} Left"
          self.sensor_data["sanitizer_pct"] = pct

      elif slug == "first-aid":
        if not available or status != "active":
          self.sensor_data["bandage_text"] = "Offline"
          self.sensor_data["bandage_pct"] = 0
        else:
          pct = min(
              100,
              max(0, int(round((inv / self.max_capacity["first-aid"]) * 100))),
          )
          self.sensor_data["bandage_text"] = f"{inv} Left"
          self.sensor_data["bandage_pct"] = pct

    self.refresh_sensor_widgets()

  def build_header(self):
    header = QHBoxLayout()
    title = QLabel("⚡ SMART UTILITY STATION")
    title.setStyleSheet(
        "font-size: 17px; font-weight: bold; color: #38bdf8; letter-spacing:"
        " 1px;"
    )

    self.status_badge = QLabel("● CHECKING...")
    self.status_badge.setStyleSheet("""
            background-color: rgba(148, 163, 184, 0.15);
            color: #94a3b8;
            border: 1px solid rgba(148, 163, 184, 0.4);
            border-radius: 11px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: bold;
        """)

    self.clock_lbl = QLabel()
    self.clock_lbl.setStyleSheet(
        "font-size: 13px; color: #94a3b8; font-weight: bold;"
    )

    self.close_btn = QPushButton()
    self.close_btn.setFixedSize(14, 14)
    self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.close_btn.setStyleSheet(
        "QPushButton { background-color: #ef4444; border: none; border-radius:"
        " 7px; }"
    )
    self.close_btn.clicked.connect(self.close)

    header.addWidget(title)
    header.addStretch()
    header.addWidget(self.status_badge)
    header.addSpacing(12)
    header.addWidget(self.clock_lbl)
    header.addSpacing(12)
    header.addWidget(self.close_btn)
    return header

  def update_network_status(self, online: bool):
    was_offline = not self.is_online
    self.is_online = online
    if online:
      self.status_badge.setText("● SYSTEM ONLINE")
      self.status_badge.setStyleSheet("""
                background-color: rgba(34, 197, 94, 0.15);
                color: #4ade80;
                border: 1px solid rgba(34, 197, 94, 0.45);
                border-radius: 11px;
                padding: 3px 10px;
                font-size: 11px;
                font-weight: bold;
            """)
      if was_offline:
        self.fetch_server_config()
    else:
      self.status_badge.setText("● SYSTEM OFFLINE")
      self.status_badge.setStyleSheet("""
                background-color: rgba(239, 68, 68, 0.18);
                color: #f87171;
                border: 1px solid rgba(239, 68, 68, 0.5);
                border-radius: 11px;
                padding: 3px 10px;
                font-size: 11px;
                font-weight: bold;
            """)

  def build_sensor_strip(self):
    strip = QHBoxLayout()
    strip.setSpacing(10)

    self.water_val, self.water_bar = self.create_sensor_card(
        strip, "WATER TANK", "-- ml", 0, "water", "#38bdf8"
    )
    self.charge_val, self.charge_bar = self.create_sensor_card(
        strip, "CHARGER", "Ready", 100, "charging", "#4ade80"
    )
    self.sanit_val, self.sanit_bar = self.create_sensor_card(
        strip, "SANITIZER", "-- Left", 0, "sanitizer", "#c084fc"
    )
    self.bandage_val, self.bandage_bar = self.create_sensor_card(
        strip, "BANDAGES", "-- Left", 0, "bandage", "#f87171"
    )
    return strip

  def create_sensor_card(
      self, parent_layout, title, val_text, bar_val, icon_name, color
  ):
    card = QFrame()
    card.setObjectName("SensorCard")
    card.setFixedHeight(70)

    layout = QHBoxLayout(card)
    layout.setContentsMargins(10, 8, 12, 8)
    layout.setSpacing(10)

    icon_lbl = QLabel()
    icon_lbl.setPixmap(get_icon_pixmap(icon_name, 36))
    layout.addWidget(icon_lbl)

    info_box = QVBoxLayout()
    info_box.setSpacing(2)

    lbl_title = QLabel(title)
    lbl_title.setStyleSheet(
        "font-size: 10px; color: #94a3b8; font-weight: bold;"
    )

    lbl_val = QLabel(val_text)
    lbl_val.setStyleSheet(f"font-size: 16px; color: {color}; font-weight: bold;")

    pbar = QProgressBar()
    pbar.setRange(0, 100)
    pbar.setValue(bar_val)
    pbar.setTextVisible(False)
    pbar.setStyleSheet(f"""
            QProgressBar {{ background-color: #1e293b; border-radius: 3px; height: 5px; }}
            QProgressBar::chunk {{ background-color: {color}; border-radius: 3px; }}
        """)

    info_box.addWidget(lbl_title)
    info_box.addWidget(lbl_val)
    info_box.addWidget(pbar)
    layout.addLayout(info_box)
    parent_layout.addWidget(card)
    return lbl_val, pbar

  # ==========================================================================
  #  STEP 1 & 2: PARALLEL NFC TAP -> VALIDATE -> START -> DISPATCH PER SLAVE
  # ==========================================================================
  def handle_slave_nfc_tap(self, slave_id: int, tx_uuid: str, nfc_token: str):
    s_log = slave_loggers.get(slave_id, app_logger)
    s_log.info("NFC TAP RECEIVED | TX=%s | Token=%s", tx_uuid, nfc_token)

    if slave_id in self.station_tiles:
      self.station_tiles[slave_id].set_verifying(tx_uuid)

    worker = AuthorizeAndStartWorker(slave_id, tx_uuid, nfc_token)
    worker.ready_to_dispense.connect(self.on_authorized_and_started)
    self._track_worker(worker)

  def on_authorized_and_started(self, result: dict):
    source_slave_id = result.get("source_slave_id", 1)
    tx_uuid = result.get("tx_uuid", "")

    if not result.get("ok"):
      msg = result.get("message", "Unauthorized Tap")
      s_log = slave_loggers.get(source_slave_id, app_logger)
      s_log.warning("REJECTED | TX=%s | Msg=%s", tx_uuid, msg)
      if source_slave_id in self.station_tiles:
        self.station_tiles[source_slave_id].set_error("Access Denied", msg)
      return

    data = result["data"]
    service = data.get("service") or {}
    slug = service.get("slug", "")
    requested_qty = float(data.get("requested_qty") or 0)
    requested_display = (
        data.get("requested_display") or f"{int(round(requested_qty))}"
    )

    target_slave_id = SLUG_TO_SLAVE_ID.get(slug, source_slave_id)
    if (
        target_slave_id != source_slave_id
        and source_slave_id in self.station_tiles
    ):
      self.station_tiles[source_slave_id].set_idle()

    s_log = slave_loggers.get(target_slave_id, app_logger)
    s_log.info(
        "AUTHORIZED & STARTED | TX=%s | Slug=%s | TargetSlave=%d | Qty=%d",
        tx_uuid,
        slug,
        target_slave_id,
        int(round(requested_qty)),
    )

    if target_slave_id in self.station_tiles:
      self.station_tiles[target_slave_id].set_authorized(requested_display)

    if target_slave_id == 2:
      self.sensor_data["charging_text"] = f"Active ({int(requested_qty)}s)"
      self.refresh_sensor_widgets()

    now = time.time()
    self.active_tx_by_slave[target_slave_id] = {
        "slave_id": target_slave_id,
        "tx_uuid": tx_uuid,
        "requested_qty": requested_qty,
        "last_qty": 0.0,
        "started_at": now,
        "last_progress_api_at": 0.0,
        "saw_busy": False,
    }
    self.rs485_thread.enqueue_dispense(target_slave_id, tx_uuid, requested_qty)

  # ==========================================================================
  #  STEP 3: INDEPENDENT PROGRESS API & TILE UPDATE PER SLAVE
  # ==========================================================================
  def handle_slave_busy(
      self, slave_id: int, tx_uuid: str, actual_qty: float, reply: dict
  ):
    now = time.time()
    qty_int = int(round(actual_qty))
    tx_info = self.active_tx_by_slave.get(slave_id)
    if not tx_info or tx_info["tx_uuid"] != tx_uuid:
      slave_loggers.get(slave_id, app_logger).warning(
          "Old/unknown BUSY ignored | TX=%s", tx_uuid
      )
      return
    target_qty = tx_info["requested_qty"]

    tank_cm = reply.get("tank_cm", self.tank_cm_by_slave.get(slave_id))
    if tank_cm is not None:
      try:
        self.tank_cm_by_slave[slave_id] = float(tank_cm)
      except (TypeError, ValueError):
        tank_cm = self.tank_cm_by_slave.get(slave_id)

    tx_info["last_qty"] = actual_qty
    tx_info["saw_busy"] = True
    tx_info["last_reply"] = dict(reply)

    if now - tx_info["last_progress_api_at"] >= 2.5:
      tx_info["last_progress_api_at"] = now
      meta = {
          **reply,
          **format_tank_meta(slave_id, self.tank_cm_by_slave.get(slave_id)),
      }
      if slave_id == 2:
        meta.setdefault("port", 1)
      self._spawn_api_task(api_progress_transaction, tx_uuid, qty_int, meta)

    if slave_id in self.station_tiles:
      self.station_tiles[slave_id].set_dispensing(
          qty_int, int(round(target_qty))
      )

  # ==========================================================================
  #  STEP 4 & 5: INDEPENDENT COMPLETE / FAIL + GET /v1/config REFRESH
  # ==========================================================================
  def handle_slave_idle_tick(self, slave_id: int, tank_cm: float):
    if tank_cm >= 0:
      self.tank_cm_by_slave[slave_id] = float(tank_cm)

    tx_info = self.active_tx_by_slave.get(slave_id)
    if not tx_info:
      return

    elapsed = time.time() - tx_info["started_at"]

    # Sanitizer (3) & First-Aid (4) finish in a short pulse and may skip BUSY
    if slave_id in (3, 4):
      if elapsed >= 25.0 and tx_info["last_qty"] <= 0:
        meta = dict(tx_info.get("last_reply") or {})
        meta["reason"] = "DONE_LOST"
        self.handle_slave_done(slave_id, tx_info["tx_uuid"], 0.0, meta)
      return

    if tx_info["saw_busy"] or elapsed >= 10.0:
      qty = tx_info["last_qty"]
      meta = dict(tx_info.get("last_reply") or {})
      if qty < tx_info["requested_qty"]:
        meta["reason"] = "DONE_LOST"
      self.handle_slave_done(slave_id, tx_info["tx_uuid"], qty, meta)

  def handle_slave_done(
      self,
      slave_id: int,
      tx_uuid: str,
      actual_qty: float,
      reply: dict | None = None,
  ):
    if not tx_uuid or tx_uuid in self.completed_tx_ids:
      return

    tx_info = self.active_tx_by_slave.get(slave_id)
    if tx_info and tx_info["tx_uuid"] != tx_uuid:
      slave_loggers.get(slave_id, app_logger).warning(
          "Old DONE ignored | TX=%s", tx_uuid
      )
      return
    self.completed_tx_ids.add(tx_uuid)

    duration_s = 1
    if tx_info and tx_info["tx_uuid"] == tx_uuid:
      duration_s = max(1, int(time.time() - tx_info["started_at"]))
    self.active_tx_by_slave[slave_id] = None

    qty_int = int(round(actual_qty))
    s_log = slave_loggers.get(slave_id, app_logger)

    reply_dict = dict(reply or {})
    if "tank_cm" in reply_dict:
      try:
        self.tank_cm_by_slave[slave_id] = float(reply_dict["tank_cm"])
      except (TypeError, ValueError):
        pass

    meta = {
        **reply_dict,
        **format_tank_meta(slave_id, self.tank_cm_by_slave.get(slave_id)),
    }

    reason = str(meta.get("reason", "")).strip()
    is_error_reason = reason in STOP_REASONS or (
        reason not in VALID_DONE_REASONS and qty_int <= 0
    )

    if qty_int <= 0 or is_error_reason:
      code, message = STOP_REASONS.get(
          reason, ("E12", "Dispenser delivered 0 quantity or sensor stalled")
      )
      s_log.error(
          "DISPENSE FAILED | TX=%s | Qty=%d | Reason=%s",
          tx_uuid,
          qty_int,
          reason,
      )
      self._spawn_api_task(
          api_fail_transaction,
          tx_uuid,
          max(0, qty_int),
          message,
          code,
          {
              "stop_reason": reason or "UNKNOWN",
              "duration_s": duration_s,
              **format_tank_meta(slave_id, self.tank_cm_by_slave.get(slave_id)),
          },
      )
      if slave_id == 2:
        self.sensor_data["charging_text"] = "Ready"
        self.refresh_sensor_widgets()
      if slave_id in self.station_tiles:
        self.station_tiles[slave_id].set_error(
            "Stopped Early" if qty_int > 0 else "Dispense Failed", message
        )
      return

    s_log.info(
        "COMPLETED ACK | TX=%s | ActualQty=%d | Duration=%ds | Meta=%s",
        tx_uuid,
        qty_int,
        duration_s,
        json.dumps(meta),
    )
    comp_worker = CompleteAndRefreshWorker(tx_uuid, qty_int, duration_s, meta)
    comp_worker.config_loaded.connect(self.apply_server_config)
    self._track_worker(comp_worker)

    if slave_id == 2:
      self.sensor_data["charging_text"] = "Ready"
      self.refresh_sensor_widgets()

    if slave_id in self.station_tiles:
      self.station_tiles[slave_id].set_completed(qty_int)

  def refresh_sensor_widgets(self):
    self.water_val.setText(self.sensor_data["water_text"])
    self.water_bar.setValue(self.sensor_data["water_pct"])

    self.charge_val.setText(self.sensor_data["charging_text"])
    self.charge_bar.setValue(self.sensor_data["charging_pct"])

    self.sanit_val.setText(self.sensor_data["sanitizer_text"])
    self.sanit_bar.setValue(self.sensor_data["sanitizer_pct"])

    self.bandage_val.setText(self.sensor_data["bandage_text"])
    self.bandage_bar.setValue(self.sensor_data["bandage_pct"])

  def update_live_data(self):
    self.clock_lbl.setText(datetime.now().strftime("%d %b %Y  |  %I:%M:%S %p"))

    now = time.time()
    for sid, tx_info in list(self.active_tx_by_slave.items()):
      if not tx_info:
        continue
      limit_s = 65
      if sid == 1:  # slave: 10s + 0.12s per ml
        limit_s = max(65, 20 + tx_info["requested_qty"] * 0.12)
      if now - tx_info["started_at"] > limit_s:
        tx_uuid = tx_info["tx_uuid"]
        qty_int = int(round(tx_info["last_qty"]))
        self.completed_tx_ids.add(tx_uuid)
        self.active_tx_by_slave[sid] = None
        self._spawn_api_task(
            api_fail_transaction,
            tx_uuid,
            qty_int,
            f"Hardware dispense timeout exceeded {int(limit_s)}s",
            "E15",
            format_tank_meta(sid, self.tank_cm_by_slave.get(sid)),
        )
        if sid in self.station_tiles:
          self.station_tiles[sid].set_error(
              "Dispense Timeout", f"Exceeded {int(limit_s)}s limit"
          )

  def keyPressEvent(self, event):
    if event.key() == Qt.Key.Key_Escape:
      if self.isFullScreen():
        self.showNormal()
      else:
        self.showFullScreen()

  def closeEvent(self, event):
    self.timer.stop()
    if hasattr(self, "rs485_thread"):
      self.rs485_thread.stop()
    if hasattr(self, "net_thread"):
      self.net_thread.stop()
    if hasattr(self, "heartbeat_thread"):
      self.heartbeat_thread.stop()
    event.accept()


def graceful_shutdown(app, window):
  window.close()
  app.quit()


if __name__ == "__main__":
  app = QApplication(sys.argv)
  window = SmartKioskWindow()
  window.showFullScreen()

  signal.signal(signal.SIGINT, lambda *args: graceful_shutdown(app, window))
  sig_timer = QTimer()
  sig_timer.start(200)
  sig_timer.timeout.connect(lambda: None)

  sys.exit(app.exec())

