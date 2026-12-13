"""Talk to Wi-Fi props (ESP32 boards) over plain HTTP.

Each request runs on a background thread so a slow or switched-off prop
never freezes the Control Panel. The result comes back on the Qt main
thread through the `finished` signal.
"""

import threading

import httpx
from PyQt6.QtCore import QObject, pyqtSignal

DEFAULT_PHONE_ADDRESS = "phone.local"
REQUEST_TIMEOUT_SECONDS = 4.0


def build_url(address: str, path: str) -> str:
    address = address.strip().rstrip("/")
    if not address.startswith(("http://", "https://")):
        address = "http://" + address
    return address + path


class PropClient(QObject):
    """Sends one-shot commands to a prop. Emits finished(ok, message)."""

    finished = pyqtSignal(bool, str)

    def send(self, address: str, path: str, label: str) -> None:
        url = build_url(address, path)
        threading.Thread(target=self._run, args=(url, label), daemon=True).start()

    def _run(self, url: str, label: str) -> None:
        try:
            response = httpx.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
            if response.status_code == 200:
                self.finished.emit(True, f"{label}: OK")
            else:
                self.finished.emit(False, f"{label}: error {response.status_code}")
        except httpx.HTTPError:
            self.finished.emit(False, f"{label}: phone not reachable")
