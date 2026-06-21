# -*- coding: utf-8 -*-
"""
voice_alert.py
--------------
Phát cảnh báo giọng nói cho người dùng khiếm thị.

Kiến trúc:
- Một dedicated speech thread duy nhất nhận yêu cầu nói từ queue.
- COM object (SAPI SpVoice) được khởi tạo một lần trong speech thread
  và tái sử dụng — tránh overhead tạo mới mỗi lần nói.
- Cảnh báo khẩn (urgent): purge câu đang nói, nói ngay câu mới.
- Cảnh báo thường: xếp hàng và nói tuần tự.
- Cooldown riêng: near = 1s (nguy hiểm, cần nhanh), medium = 3s (cảnh báo nhẹ).
"""

import time
import threading
import queue as _queue
import winreg
import pyttsx3

from config import (
    TTS_RATE, TTS_VOLUME, TTS_SAPI_RATE,
    ALERT_COOLDOWN_SECONDS, NEAR_COOLDOWN_SECONDS,
    PREFERRED_VOICE_ID,
)

# SAPI SpVoice.Speak() flags
_SAPI_SYNC  = 0   # synchronous (blocking)
_SAPI_ASYNC = 1   # asynchronous
_SAPI_PURGE = 2   # purge queue trước khi nói
_SAPI_URGENT = _SAPI_ASYNC | _SAPI_PURGE  # ngắt câu hiện tại + nói ngay


def _find_onecore_vietnamese_voice():
    """Tìm giọng tiếng Việt trong Windows OneCore Voices registry."""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Speech_OneCore\Voices\Tokens"
        )
        i = 0
        while True:
            try:
                subkey_name = winreg.EnumKey(key, i)
                subkey = winreg.OpenKey(key, subkey_name)
                try:
                    name, _ = winreg.QueryValueEx(subkey, None)
                    if "vivn" in subkey_name.lower() or "vi_vn" in subkey_name.lower() or "viet" in name.lower():
                        return (
                            r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft"
                            r"\Speech_OneCore\Voices\Tokens" + "\\" + subkey_name
                        )
                except OSError:
                    pass
                i += 1
            except OSError:
                break
    except OSError:
        pass
    return None


def _find_vietnamese_voice_id(engine):
    """Dò giọng tiếng Việt trong danh sách SAPI5 của pyttsx3."""
    voices = engine.getProperty("voices")
    for v in voices:
        name_id_str = f"{v.id} {v.name}".lower()
        if "vietnam" in name_id_str or "vi-vn" in name_id_str or "_vi_" in name_id_str:
            return v.id
    for v in voices:
        for lang in getattr(v, "languages", []):
            lang_str = lang.decode("utf-8", errors="ignore") if isinstance(lang, bytes) else str(lang)
            if lang_str.lower().startswith("vi"):
                return v.id
    return None


class VoiceAlertManager:
    """
    Quản lý cảnh báo giọng nói với:
    - Dedicated speech thread: không block luồng xử lý video.
    - COM object tái sử dụng: không tốn overhead khởi tạo mỗi lần nói.
    - Urgent alerts (near): ngắt câu đang nói, cảnh báo ngay.
    - Cooldown thông minh: near=1s, medium=3s.
    """

    def __init__(self):
        self._onecore_voice_id = None
        self._engine = None
        self._speech_queue = _queue.Queue()

        if PREFERRED_VOICE_ID:
            self._engine = pyttsx3.init()
            self._engine.setProperty("rate", TTS_RATE)
            self._engine.setProperty("volume", TTS_VOLUME)
            self._engine.setProperty("voice", PREFERRED_VOICE_ID)
            print(f"[INFO] Dùng giọng chỉ định: {PREFERRED_VOICE_ID}")
        else:
            self._try_onecore_voice()

        self._last_alert_time = {}
        self._speech_thread = threading.Thread(target=self._speech_loop, daemon=True)
        self._speech_thread.start()

    def _try_onecore_voice(self):
        onecore_id = _find_onecore_vietnamese_voice()
        if onecore_id:
            try:
                import win32com.client
                sp = win32com.client.Dispatch("SAPI.SpVoice")
                token = win32com.client.Dispatch("SAPI.SpObjectToken")
                token.SetId(onecore_id, "")
                sp.Voice = token
                self._onecore_voice_id = onecore_id
                print(f"[INFO] Dùng giọng tiếng Việt OneCore: {onecore_id}")
                return
            except Exception as e:
                print(f"[WARN] Không thể dùng OneCore voice: {e}")

        self._engine = pyttsx3.init()
        self._engine.setProperty("rate", TTS_RATE)
        self._engine.setProperty("volume", TTS_VOLUME)
        vi_id = _find_vietnamese_voice_id(self._engine)
        if vi_id:
            self._engine.setProperty("voice", vi_id)
            print(f"[INFO] Dùng giọng tiếng Việt (pyttsx3): {vi_id}")
        else:
            print("[CẢNH BÁO] Không tìm thấy giọng tiếng Việt, dùng giọng mặc định.")

    def _speech_loop(self):
        """Thread chuyên nói — chạy suốt vòng đời ứng dụng."""
        if self._onecore_voice_id:
            self._speech_loop_onecore()
        else:
            self._speech_loop_pyttsx3()

    def _speech_loop_onecore(self):
        import pythoncom
        import win32com.client

        pythoncom.CoInitialize()
        sp = win32com.client.Dispatch("SAPI.SpVoice")
        token = win32com.client.Dispatch("SAPI.SpObjectToken")
        token.SetId(self._onecore_voice_id, "")
        sp.Voice = token
        sp.Rate = TTS_SAPI_RATE
        sp.Volume = int(TTS_VOLUME * 100)

        try:
            while True:
                text, urgent = self._speech_queue.get()
                if urgent:
                    # Ngắt câu đang nói, nói ngay câu mới
                    sp.Speak(text, _SAPI_URGENT)
                    sp.WaitUntilDone(30000)
                else:
                    sp.Speak(text, _SAPI_SYNC)
        finally:
            pythoncom.CoUninitialize()

    def _speech_loop_pyttsx3(self):
        while True:
            text, _ = self._speech_queue.get()
            self._engine.say(text)
            self._engine.runAndWait()

    def _enqueue(self, text: str, urgent: bool):
        if urgent:
            # Xóa các cảnh báo cũ đang chờ — chỉ giữ cảnh báo mới nhất
            while not self._speech_queue.empty():
                try:
                    self._speech_queue.get_nowait()
                except _queue.Empty:
                    break
        self._speech_queue.put((text, urgent))

    def maybe_alert(self, alert_key: str, message: str, urgent: bool = False):
        """
        Phát cảnh báo nếu đã qua thời gian cooldown.

        Tham số:
            alert_key: khóa định danh vật cản (ví dụ "person_center")
            message: câu cảnh báo sẽ đọc
            urgent: True = vật rất gần, ngắt câu đang nói và nói ngay
        """
        now = time.time()
        last_time = self._last_alert_time.get(alert_key, 0)
        cooldown = NEAR_COOLDOWN_SECONDS if urgent else ALERT_COOLDOWN_SECONDS

        if now - last_time >= cooldown:
            self._last_alert_time[alert_key] = now
            self._enqueue(message, urgent)
