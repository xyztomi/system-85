"""Resolve libusb for installer checks and project scripts without opening USB devices."""
from __future__ import annotations

import ctypes.util
import os
from pathlib import Path

from . import paths

_installed = False


def _fallbacks():
    env = os.environ.get("GX80_LIBUSB")
    try:
        if env and Path(env).exists():
            yield env
    except OSError:
        pass  # An inaccessible override must not prevent searching the app bundle.
    # the app ships the library next to the engine: <engine>/libusb/libusb-1.0.{dll,dylib,so*}
    here = paths.INSTALLER_DIR / "libusb"
    if here.is_dir():
        for pattern in ("libusb-1.0.dll", "libusb-1.0*.dylib", "libusb-1.0.so*"):
            for candidate in sorted(here.glob(pattern)):
                yield str(candidate)
    try:
        import libusb_package  # type: ignore
        p = libusb_package.get_library_path()
    except Exception:
        return
    if p:
        yield str(p)


def _usable(path: str) -> bool:
    try:
        version = ctypes.CDLL(path).libusb_get_version
        version.argtypes = ()
        version.restype = ctypes.c_void_p
        return bool(version())
    except (OSError, AttributeError):
        return False


def install() -> None:
    global _installed
    if _installed:
        return
    original = ctypes.util.find_library

    def find_library(name: str) -> str | None:
        try:
            found = original(name)
        except Exception:      # e.g. Windows without PATH in the environment (seen under Wine)
            found = None
        if name not in ("usb-1.0", "libusb-1.0"):
            return found
        if found and _usable(found):
            return found
        return next((path for path in _fallbacks() if _usable(path)), None)

    # Project scripts use ctypes directly. ty treats the original function as non-reassignable.
    ctypes.util.find_library = find_library  # ty: ignore[invalid-assignment]
    _installed = True


def libusb_available() -> str | None:
    install()
    return ctypes.util.find_library("usb-1.0")
