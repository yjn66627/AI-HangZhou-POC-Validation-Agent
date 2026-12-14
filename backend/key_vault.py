from __future__ import annotations

import base64
import ctypes
import ctypes.wintypes
import hashlib
import hmac
import json
import os
import re
import sys
import threading
from pathlib import Path
from typing import Any


_SECRET_PATTERNS = [
    re.compile(r"\bsk-[A-Za-z0-9_\-]{10,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_\-]{20,}\b"),
    re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._\-]{10,}"),
    re.compile(r"(?i)(api[_-]?key\s*[:=]\s*['\"]?)([A-Za-z0-9._\-]{8,})"),
]


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [
        ("cbData", ctypes.wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_char)),
    ]


def _win32_dpapi_encrypt(plaintext: bytes) -> bytes:
    crypt32 = ctypes.windll.crypt32  # type: ignore[attr-defined]
    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    buf = ctypes.create_string_buffer(plaintext, len(plaintext))
    in_blob = _DATA_BLOB(len(plaintext), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    out_blob = _DATA_BLOB()
    # CRYPTPROTECT_UI_FORBIDDEN = 0x1
    if not crypt32.CryptProtectData(ctypes.byref(in_blob), "AIPOCDesktopVault", None, None, None, 0x1, ctypes.byref(out_blob)):
        raise RuntimeError("win32_dpapi_encrypt_failed")
    try:
        return ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        kernel32.LocalFree(out_blob.pbData)


def _win32_dpapi_decrypt(ciphertext: bytes) -> bytes:
    crypt32 = ctypes.windll.crypt32  # type: ignore[attr-defined]
    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    buf = ctypes.create_string_buffer(ciphertext, len(ciphertext))
    in_blob = _DATA_BLOB(len(ciphertext), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    out_blob = _DATA_BLOB()
    if not crypt32.CryptUnprotectData(ctypes.byref(in_blob), None, None, None, None, 0x1, ctypes.byref(out_blob)):
        raise RuntimeError("win32_dpapi_decrypt_failed")
    try:
        return ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        kernel32.LocalFree(out_blob.pbData)


def _stream_cipher(data: bytes, master_key: bytes, nonce: bytes) -> bytes:
    out = bytearray(len(data))
    offset = 0
    counter = 0
    while offset < len(data):
        block = hashlib.sha256(master_key + nonce + counter.to_bytes(4, "big")).digest()
        chunk = min(len(block), len(data) - offset)
        for idx in range(chunk):
            out[offset + idx] = data[offset + idx] ^ block[idx]
        offset += chunk
        counter += 1
    return bytes(out)


class LocalKeyVault:
    """本机凭据保险箱：Windows 下使用原生 DPAPI (CryptProtectData)，绝不将明文 API Key 写入 SQLite、日志或前端。"""

    def __init__(self, vault_dir: Path) -> None:
        self.vault_dir = Path(vault_dir)
        self.vault_dir.mkdir(parents=True, exist_ok=True)
        self.vault_file = self.vault_dir / "credentials.vault.json"
        self.key_file = self.vault_dir / ".vault_master_key"
        self._lock = threading.RLock()
        self._known_secrets: set[str] = set()

    @property
    def backend_kind(self) -> str:
        return "win32_dpapi" if sys.platform == "win32" else "posix_0600_hmac_stream"

    def _get_posix_master_key(self) -> bytes:
        if self.key_file.exists():
            raw = self.key_file.read_bytes()
            if len(raw) >= 32:
                return raw[:32]
        secret = os.urandom(32)
        tmp = self.key_file.with_suffix(".tmp")
        tmp.write_bytes(secret)
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        tmp.replace(self.key_file)
        return secret

    def _encrypt(self, plaintext: str) -> dict[str, str]:
        raw = plaintext.encode("utf-8")
        if sys.platform == "win32":
            enc = _win32_dpapi_encrypt(raw)
            return {"scheme": "win32_dpapi", "payload": base64.b64encode(enc).decode("ascii")}
        master = self._get_posix_master_key()
        nonce = os.urandom(16)
        cipher = _stream_cipher(raw, master, nonce)
        tag = hmac.new(master, nonce + cipher, hashlib.sha256).hexdigest()
        return {
            "scheme": "posix_0600_hmac_stream",
            "nonce": base64.b64encode(nonce).decode("ascii"),
            "payload": base64.b64encode(cipher).decode("ascii"),
            "tag": tag,
        }

    def _decrypt(self, entry: dict[str, Any]) -> str:
        scheme = entry.get("scheme")
        if scheme == "win32_dpapi":
            if sys.platform != "win32":
                raise RuntimeError("win32_dpapi_entry_requires_windows")
            raw = _win32_dpapi_decrypt(base64.b64decode(entry["payload"]))
            return raw.decode("utf-8")
        if scheme == "posix_0600_hmac_stream":
            master = self._get_posix_master_key()
            nonce = base64.b64decode(entry["nonce"])
            cipher = base64.b64decode(entry["payload"])
            expected_tag = hmac.new(master, nonce + cipher, hashlib.sha256).hexdigest()
            if not hmac.compare_digest(expected_tag, str(entry.get("tag") or "")):
                raise RuntimeError("vault_integrity_check_failed")
            return _stream_cipher(cipher, master, nonce).decode("utf-8")
        raise RuntimeError(f"unsupported_vault_scheme:{scheme}")

    def _read_store(self) -> dict[str, Any]:
        if not self.vault_file.exists():
            return {"version": 1, "entries": {}}
        try:
            data = json.loads(self.vault_file.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not isinstance(data.get("entries"), dict):
                return {"version": 1, "entries": {}}
            return data
        except Exception:
            return {"version": 1, "entries": {}}

    def _write_store(self, data: dict[str, Any]) -> None:
        tmp = self.vault_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        tmp.replace(self.vault_file)

    def set_key(self, provider_id: str, api_key: str) -> None:
        cleaned = api_key.strip()
        if not cleaned:
            raise ValueError("api_key_cannot_be_empty")
        if len(cleaned) > 2048:
            raise ValueError("api_key_too_long")
        with self._lock:
            store = self._read_store()
            store["entries"][provider_id] = self._encrypt(cleaned)
            self._write_store(store)
            self._known_secrets.add(cleaned)

    def get_key(self, provider_id: str) -> str | None:
        with self._lock:
            store = self._read_store()
            entry = store["entries"].get(provider_id)
            if not entry:
                return None
            secret = self._decrypt(entry)
            if secret:
                self._known_secrets.add(secret)
            return secret

    def has_key(self, provider_id: str) -> bool:
        with self._lock:
            store = self._read_store()
            return provider_id in store["entries"] and bool(store["entries"][provider_id])

    def masked_hint(self, provider_id: str) -> str | None:
        try:
            key = self.get_key(provider_id)
        except Exception:
            return "已加密存储（当前环境无法解密）"
        if not key:
            return None
        if len(key) <= 8:
            return "••••••••"
        return f"{key[:3]}••••••{key[-3:]}"

    def delete_key(self, provider_id: str) -> None:
        with self._lock:
            store = self._read_store()
            if provider_id in store["entries"]:
                del store["entries"][provider_id]
                self._write_store(store)

    def redact(self, text: str | None) -> str:
        if not text:
            return ""
        out = str(text)
        with self._lock:
            secrets = sorted(self._known_secrets, key=len, reverse=True)
        for s in secrets:
            if len(s) >= 6 and s in out:
                out = out.replace(s, "[REDACTED_VAULT_KEY]")
        out = _SECRET_PATTERNS[0].sub("sk-[REDACTED]", out)
        out = _SECRET_PATTERNS[1].sub("AIza[REDACTED]", out)
        out = _SECRET_PATTERNS[2].sub(r"\1[REDACTED]", out)
        out = _SECRET_PATTERNS[3].sub(r"\1[REDACTED]", out)
        return out
