# -*- coding: utf-8 -*-
"""Universal Ruler (PyQt6)

(…igual que antes…)

FIX:
- En export, bg_path NO se guarda como ruta absoluta. Se guarda como "embedded:background.png".
- En import, si hay background.png o bg_path es embedded, se extrae a AppData y se reescribe bg_path local.
"""

from __future__ import annotations

import os
import sys
import ctypes
import subprocess
import zipfile
import json
import shutil
from typing import Callable, Dict, Optional, Tuple, Any

try:
    import ctypes.wintypes  # type: ignore
except Exception:
    ctypes.wintypes = None  # type: ignore

try:
    import winreg  # type: ignore
except Exception:
    winreg = None  # type: ignore

from PyQt6.QtCore import (
    QAbstractNativeEventFilter,
    QByteArray,
    QPoint,
    QRect,
    QRectF,
    Qt,
    QSettings,
    QTimer,
    pyqtSignal,
    QStandardPaths,
)
from PyQt6.QtGui import (
    QAction,
    QColor,
    QIcon,
    QMouseEvent,
    QPaintEvent,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
    QRegion,
    QKeySequence,
    QPixmap,
)
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSlider,
    QSpinBox,
    QStyle,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
    QKeySequenceEdit,
    QMessageBox,
    QFileDialog,
)

APP_ORG = "UniversalRuler"
APP_NAME = "UniversalRuler"

SET_HK_FOCUS = "hotkey_focus"
SET_HK_TOGGLE = "hotkey_toggle"
SET_LANG = "ui_language"
SET_AUTOSTART = "autostart_enabled"
SET_BG_ENABLED = "bg_enabled"
SET_BG_PATH = "bg_path"
SET_FIRST_RUN = "first_run_done"

EMBEDDED_BG_TOKEN = "embedded:background.png"
EMBEDDED_BG_NAME = "background.png"


def resource_path(relative_path: str) -> str:
    try:
        base_path = sys._MEIPASS  # type: ignore[attr-defined]
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def app_data_dir() -> str:
    d = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    if not d:
        d = os.path.join(os.path.expanduser("~"), ".universalruler")
    os.makedirs(d, exist_ok=True)
    return d


def app_bg_path() -> str:
    return os.path.join(app_data_dir(), "background.png")


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def virtual_desktop_geometry(app: QApplication) -> QRect:
    screens = app.screens()
    if not screens:
        return QRect(0, 0, 1920, 1080)
    rect = screens[0].geometry()
    for s in screens[1:]:
        rect = rect.united(s.geometry())
    return rect


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def startup_command() -> str:
    if is_frozen():
        return f'"{sys.executable}"'
    script = os.path.abspath(sys.argv[0])
    return f'"{sys.executable}" "{script}"'


class I18n:
    def __init__(self, settings: QSettings) -> None:
        self._settings = settings
        self.lang = str(self._settings.value(SET_LANG, "en")).strip().lower() or "en"
        if self.lang not in ("en", "es", "zh"):
            self.lang = "en"
            self._settings.setValue(SET_LANG, self.lang)
            self._settings.sync()

        self._strings: Dict[str, Dict[str, str]] = {
            "en": {
                "settings_title": "Settings - Universal Ruler",
                "opacity": "Opacity:",
                "color": "Color:",
                "select": "Select...",
                "soft_shadow": "Soft shadow",
                "focus_mode": "Focus mode",
                "visual_mode": "Visual mode:",
                "mode_bar": "Ruler (filled)",
                "mode_box": "Box (border only)",
                "border_thickness": "Border thickness:",
                "width": "Width (px):",
                "height": "Height (px):",
                "hotkeys_title": "Keyboard shortcuts (global):",
                "hk_focus": "Toggle focus:",
                "hk_toggle": "Show/Hide ruler:",
                "hotkeys_note": "Note: Global shortcuts only work on Windows. They are saved automatically.",
                "startup": "Start with system",
                "language": "Language:",
                "quit": "Quit program",
                "to_tray": "Minimize to tray",
                "invalid_shortcut": "Invalid shortcut",
                "warning": "Warning",
                "tray_toggle": "Show/Hide",
                "tray_focus": "Toggle focus",
                "tray_settings": "Settings...",
                "tray_exit": "Exit",
                "tooltip": "Drag to move. Configure from the system tray.",
                "err_cannot_read": "Could not read the shortcut.",
                "err_need_mod": "Shortcut must include at least Ctrl/Alt/Shift/Win.",
                "err_key_not_supported": "Key not supported for global hotkey. Use letters, numbers, F1-F24, arrows, Esc, Enter, Space, Tab.",
                "err_hotkey_in_use": "Could not register the shortcut (probably already in use by another app).",
                "autostart_failed": "Could not update 'Start with system'.",
                "bg_title": "Background image:",
                "bg_enable": "Enable background image",
                "bg_choose": "Choose image...",
                "bg_clear": "Clear",
                "bg_none": "(none)",
                "cfg_title": "Configuration:",
                "cfg_export": "Export...",
                "cfg_import": "Import...",
                "cfg_export_ok": "Configuration exported successfully.",
                "cfg_import_ok": "Configuration imported successfully.",
                "cfg_import_bad": "Invalid configuration file.",
                "img_load_fail": "Could not load/copy the image.",
            },
            "es": {
                "settings_title": "Configuración - Universal Ruler",
                "opacity": "Opacidad:",
                "color": "Color:",
                "select": "Seleccionar...",
                "soft_shadow": "Sombra suave",
                "focus_mode": "Modo enfoque",
                "visual_mode": "Modo visual:",
                "mode_bar": "Regla (rellena)",
                "mode_box": "Caja (solo bordes)",
                "border_thickness": "Grosor borde:",
                "width": "Ancho (px):",
                "height": "Alto (px):",
                "hotkeys_title": "Atajos de teclado (globales):",
                "hk_focus": "Alternar enfoque:",
                "hk_toggle": "Mostrar/Ocultar regla:",
                "hotkeys_note": "Nota: Los atajos globales solo funcionan en Windows. Se guardan automáticamente.",
                "startup": "Iniciar con el sistema",
                "language": "Idioma:",
                "quit": "Cerrar programa",
                "to_tray": "Enviar a la bandeja",
                "invalid_shortcut": "Atajo inválido",
                "warning": "Advertencia",
                "tray_toggle": "Mostrar/Ocultar",
                "tray_focus": "Alternar enfoque",
                "tray_settings": "Configuración...",
                "tray_exit": "Salir",
                "tooltip": "Arrastra para mover. Configura desde la bandeja del sistema.",
                "err_cannot_read": "No se pudo leer la combinación.",
                "err_need_mod": "La combinación debe incluir al menos Ctrl/Alt/Shift/Win.",
                "err_key_not_supported": "Tecla no soportada para hotkey global. Usa letras, números, F1-F24, flechas, Esc, Enter, Espacio, Tab.",
                "err_hotkey_in_use": "No se pudo registrar el atajo (probablemente está en uso por otra app).",
                "autostart_failed": "No se pudo actualizar 'Iniciar con el sistema'.",
                "bg_title": "Imagen de fondo:",
                "bg_enable": "Habilitar imagen de fondo",
                "bg_choose": "Elegir imagen...",
                "bg_clear": "Quitar",
                "bg_none": "(ninguna)",
                "cfg_title": "Configuración:",
                "cfg_export": "Exportar...",
                "cfg_import": "Importar...",
                "cfg_export_ok": "Configuración exportada correctamente.",
                "cfg_import_ok": "Configuración importada correctamente.",
                "cfg_import_bad": "Archivo de configuración inválido.",
                "img_load_fail": "No se pudo cargar/copiar la imagen.",
            },
            "zh": {
                "settings_title": "设置 - Universal Ruler",
                "opacity": "不透明度：",
                "color": "颜色：",
                "select": "选择...",
                "soft_shadow": "柔和阴影",
                "focus_mode": "专注模式",
                "visual_mode": "显示模式：",
                "mode_bar": "横条（填充）",
                "mode_box": "边框（仅边缘）",
                "border_thickness": "边框粗细：",
                "width": "宽度（像素）：",
                "height": "高度（像素）：",
                "hotkeys_title": "全局快捷键：",
                "hk_focus": "切换专注：",
                "hk_toggle": "显示/隐藏：",
                "hotkeys_note": "提示：全局快捷键仅在 Windows 可用，并会自动保存。",
                "startup": "开机自启",
                "language": "语言：",
                "quit": "退出程序",
                "to_tray": "最小化到托盘",
                "invalid_shortcut": "快捷键无效",
                "warning": "警告",
                "tray_toggle": "显示/隐藏",
                "tray_focus": "切换专注",
                "tray_settings": "设置...",
                "tray_exit": "退出",
                "tooltip": "拖动以移动。可在系统托盘中配置。",
                "err_cannot_read": "无法读取该快捷键。",
                "err_need_mod": "快捷键必须包含 Ctrl/Alt/Shift/Win 之一。",
                "err_key_not_supported": "该按键不支持全局快捷键。请使用字母、数字、F1-F24、方向键、Esc、Enter、Space、Tab。",
                "err_hotkey_in_use": "无法注册该快捷键（可能已被其他程序占用）。",
                "autostart_failed": "无法设置“开机自启”。",
                "bg_title": "背景图片：",
                "bg_enable": "启用背景图片",
                "bg_choose": "选择图片...",
                "bg_clear": "清除",
                "bg_none": "（无）",
                "cfg_title": "配置：",
                "cfg_export": "导出...",
                "cfg_import": "导入...",
                "cfg_export_ok": "配置导出成功。",
                "cfg_import_ok": "配置导入成功。",
                "cfg_import_bad": "配置文件无效。",
                "img_load_fail": "无法加载/复制图片。",
            },
        }

    def t(self, key: str) -> str:
        return self._strings.get(self.lang, self._strings["en"]).get(
            key, self._strings["en"].get(key, key)
        )

    def set_lang(self, lang: str) -> None:
        lang = (lang or "").lower()
        if lang not in ("en", "es", "zh"):
            lang = "en"
        self.lang = lang
        self._settings.setValue(SET_LANG, lang)
        self._settings.sync()


class AutoStartManager:
    def __init__(self, settings: QSettings, i18n: I18n) -> None:
        self._settings = settings
        self._i18n = i18n
        self.value_name = "UniversalRuler"
        self.linux_desktop_name = "universal-ruler.desktop"
        self.macos_plist_label = "com.universalruler.autostart"
        self.macos_plist_name = "com.universalruler.autostart.plist"

    def is_enabled(self) -> bool:
        try:
            if sys.platform.startswith("win") and winreg is not None:
                return self._win_is_enabled()
            if sys.platform.startswith("linux"):
                return self._linux_is_enabled()
            if sys.platform == "darwin":
                return self._mac_is_enabled()
        except Exception:
            return False
        return False

    def set_enabled(self, enabled: bool) -> Tuple[bool, str]:
        try:
            if sys.platform.startswith("win") and winreg is not None:
                self._win_set_enabled(enabled)
            elif sys.platform.startswith("linux"):
                self._linux_set_enabled(enabled)
            elif sys.platform == "darwin":
                self._mac_set_enabled(enabled)
            else:
                return (False, self._i18n.t("autostart_failed"))

            self._settings.setValue(SET_AUTOSTART, 1 if enabled else 0)
            self._settings.sync()
            return (True, "")
        except Exception as e:
            return (False, f"{self._i18n.t('autostart_failed')} ({e})")

    def _win_key(self) -> str:
        return r"Software\Microsoft\Windows\CurrentVersion\Run"

    def _win_is_enabled(self) -> bool:
        assert winreg is not None
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self._win_key(), 0, winreg.KEY_READ) as k:
                _ = winreg.QueryValueEx(k, self.value_name)
                return True
        except Exception:
            return False

    def _win_set_enabled(self, enabled: bool) -> None:
        assert winreg is not None
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, self._win_key()) as k:
            if enabled:
                winreg.SetValueEx(k, self.value_name, 0, winreg.REG_SZ, startup_command())
            else:
                try:
                    winreg.DeleteValue(k, self.value_name)
                except Exception:
                    pass

    def _linux_path(self) -> str:
        return os.path.join(os.path.expanduser("~"), ".config", "autostart", self.linux_desktop_name)

    def _linux_is_enabled(self) -> bool:
        return os.path.exists(self._linux_path())

    def _linux_set_enabled(self, enabled: bool) -> None:
        path = self._linux_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if enabled:
            cmd = startup_command()
            desktop = "\n".join(
                [
                    "[Desktop Entry]",
                    "Type=Application",
                    "Name=Universal Ruler",
                    f"Exec={cmd}",
                    "X-GNOME-Autostart-enabled=true",
                    "",
                ]
            )
            with open(path, "w", encoding="utf-8") as f:
                f.write(desktop)
        else:
            if os.path.exists(path):
                os.remove(path)

    def _mac_path(self) -> str:
        return os.path.join(os.path.expanduser("~"), "Library", "LaunchAgents", self.macos_plist_name)

    def _mac_is_enabled(self) -> bool:
        return os.path.exists(self._mac_path())

    def _mac_set_enabled(self, enabled: bool) -> None:
        path = self._mac_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if enabled:
            if is_frozen():
                args = [sys.executable]
            else:
                args = [sys.executable, os.path.abspath(sys.argv[0])]

            def xml_escape(s: str) -> str:
                return (
                    s.replace("&", "&amp;")
                    .replace("<", "&lt;")
                    .replace(">", "&gt;")
                    .replace('"', "&quot;")
                    .replace("'", "&apos;")
                )

            args_xml = "\n".join([f"            <string>{xml_escape(a)}</string>" for a in args])
            plist = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>{self.macos_plist_label}</string>
    <key>ProgramArguments</key>
    <array>
{args_xml}
    </array>
    <key>RunAtLoad</key>
    <true/>
</dict>
</plist>
"""
            with open(path, "w", encoding="utf-8") as f:
                f.write(plist)
            try:
                subprocess.run(["launchctl", "load", "-w", path], check=False,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
        else:
            if os.path.exists(path):
                try:
                    subprocess.run(["launchctl", "unload", "-w", path], check=False,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                except Exception:
                    pass
                try:
                    os.remove(path)
                except Exception:
                    pass


class FocusOverlay(QWidget):
    def __init__(self, app: QApplication, get_hole_rect_global: Callable[[], QRect], dim_opacity: float = 0.60) -> None:
        super().__init__(None)
        self._app = app
        self._get_hole_rect_global = get_hole_rect_global
        self.dim_opacity = clamp(dim_opacity, 0.0, 1.0)

        flags = (
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        if hasattr(Qt.WindowType, "WindowTransparentForInput"):
            flags |= Qt.WindowType.WindowTransparentForInput  # type: ignore[attr-defined]
        self.setWindowFlags(flags)

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self._virtual_geo = virtual_desktop_geometry(self._app)
        self.setGeometry(self._virtual_geo)
        self._hole_local = QRect()

    def sync(self) -> None:
        self._virtual_geo = virtual_desktop_geometry(self._app)
        self.setGeometry(self._virtual_geo)

        hole_global = self._get_hole_rect_global()
        hole_local = QRect(hole_global)
        hole_local.translate(-self._virtual_geo.topLeft())
        self._hole_local = hole_local
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        dim = QColor(0, 0, 0)
        dim.setAlphaF(self.dim_opacity)
        p.fillRect(self.rect(), dim)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        if not self._hole_local.isNull():
            p.fillRect(self._hole_local, Qt.GlobalColor.transparent)
        p.end()


class RuleOverlay(QWidget):
    SHADOW_MARGIN = 12
    RESIZE_MARGIN = 10
    contentSizeChanged = pyqtSignal(int, int)

    def __init__(self, app: QApplication, settings: QSettings, i18n: I18n) -> None:
        self._app = app
        self._settings = settings
        self._i18n = i18n

        flags = (
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        super().__init__(None, flags)

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setMouseTracking(True)

        self._opacity: float = 0.5
        self._color: QColor = QColor("#D3D3D3")
        self._shadow_enabled: bool = False
        self._focus_mode: bool = False
        self._display_mode: str = "bar"
        self._border_thickness: int = 2
        self._content_w: int = 800
        self._content_h: int = 20

        self._bg_enabled: bool = False
        self._bg_path: str = ""
        self._bg_pixmap: Optional[QPixmap] = None

        self._dragging = False
        self._drag_offset = QPoint()
        self._resizing = False
        self._resize_edges: set[str] = set()
        self._resize_start_geo = QRect()
        self._resize_start_pos = QPoint()

        self._focus_overlay: Optional[FocusOverlay] = None
        self._hole_global_cache = QRect(0, 0, 1, 1)

        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.timeout.connect(self._save_to_settings)

        self._load_from_settings()
        self.setToolTip(self._i18n.t("tooltip"))
        self._update_hole_cache()
        self.show()

    def schedule_save(self) -> None:
        self._save_timer.start(200)

    def flush_save(self) -> None:
        try:
            self._save_timer.stop()
        except Exception:
            pass
        self._save_to_settings()

    def _load_from_settings(self) -> None:
        geo_default = self._app.primaryScreen().geometry() if self._app.primaryScreen() else QRect(0, 0, 1920, 1080)

        self._opacity = clamp(float(self._settings.value("opacity", 0.5)), 0.1, 1.0)
        c = QColor(str(self._settings.value("color", "#D3D3D3")))
        self._color = c if c.isValid() else QColor("#D3D3D3")

        self._shadow_enabled = bool(int(self._settings.value("shadow", 0)))
        self._focus_mode = bool(int(self._settings.value("focus_mode", 0)))

        self._display_mode = str(self._settings.value("display_mode", "bar"))
        if self._display_mode not in ("bar", "box"):
            self._display_mode = "bar"

        self._border_thickness = max(1, min(10, int(self._settings.value("border_thickness", 2))))
        self._content_w = max(50, int(self._settings.value("content_w", geo_default.width())))
        self._content_h = max(5, int(self._settings.value("content_h", 20)))

        self._bg_enabled = bool(int(self._settings.value(SET_BG_ENABLED, 0)))
        self._bg_path = str(self._settings.value(SET_BG_PATH, "") or "")
        self._reload_bg_pixmap()

        self._apply_content_size()

        x = self._settings.value("pos_x", None)
        y = self._settings.value("pos_y", None)
        if x is None or y is None:
            self.move((geo_default.width() - self.width()) // 2, geo_default.height() // 4)
        else:
            try:
                self.move(int(x), int(y))
            except Exception:
                self.move((geo_default.width() - self.width()) // 2, geo_default.height() // 4)

        self._clamp_into_virtual()
        self._update_hole_cache()
        self._sync_focus_overlay()
        self.update()

    def _save_to_settings(self) -> None:
        self._settings.setValue("opacity", float(self._opacity))
        self._settings.setValue("color", self._color.name())
        self._settings.setValue("shadow", 1 if self._shadow_enabled else 0)
        self._settings.setValue("focus_mode", 1 if self._focus_mode else 0)
        self._settings.setValue("display_mode", self._display_mode)
        self._settings.setValue("border_thickness", int(self._border_thickness))
        self._settings.setValue("content_w", int(self._content_w))
        self._settings.setValue("content_h", int(self._content_h))
        self._settings.setValue("pos_x", int(self.x()))
        self._settings.setValue("pos_y", int(self.y()))
        self._settings.setValue(SET_BG_ENABLED, 1 if self._bg_enabled else 0)
        self._settings.setValue(SET_BG_PATH, self._bg_path)
        self._settings.sync()

    def content_rect(self) -> QRect:
        m = self.SHADOW_MARGIN
        return QRect(m, m, self._content_w, self._content_h)

    def _apply_content_size(self) -> None:
        m = self.SHADOW_MARGIN
        self.resize(self._content_w + 2 * m, self._content_h + 2 * m)
        self.setMask(QRegion(self.rect()))
        self._update_hole_cache()

    def _clamp_into_virtual(self) -> None:
        vd = virtual_desktop_geometry(self._app)
        x = max(vd.left(), min(self.x(), vd.right() - self.width()))
        y = max(vd.top(), min(self.y(), vd.bottom() - self.height()))
        self.move(x, y)

    def _update_hole_cache(self) -> None:
        try:
            r = self.content_rect()
            tl = self.mapToGlobal(r.topLeft())
            self._hole_global_cache = QRect(tl, r.size())
        except Exception:
            self._hole_global_cache = QRect(self.x(), self.y(), max(1, self.width()), max(1, self.height()))

    def hole_rect_global(self) -> QRect:
        self._update_hole_cache()
        return QRect(self._hole_global_cache)

    def _reload_bg_pixmap(self) -> None:
        self._bg_pixmap = None
        if self._bg_enabled and self._bg_path and os.path.exists(self._bg_path):
            pm = QPixmap(self._bg_path)
            if not pm.isNull():
                self._bg_pixmap = pm

    def set_background_enabled(self, enabled: bool) -> None:
        self._bg_enabled = bool(enabled)
        self._reload_bg_pixmap()
        self.update()
        self.schedule_save()

    def set_background_image_file(self, source_path: str) -> bool:
        try:
            if not source_path or not os.path.exists(source_path):
                return False
            dst = app_bg_path()
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(source_path, dst)
            self._bg_path = dst
            self._bg_enabled = True
            self._reload_bg_pixmap()
            self.update()
            self.schedule_save()
            return True
        except Exception:
            return False

    def clear_background_image(self) -> None:
        self._bg_enabled = False
        self._bg_path = ""
        self._bg_pixmap = None
        self.update()
        self.schedule_save()

    def background_status(self) -> Tuple[bool, str]:
        return (self._bg_enabled, self._bg_path)

    # properties
    @property
    def opacity(self) -> float:
        return self._opacity

    @opacity.setter
    def opacity(self, v: float) -> None:
        self._opacity = clamp(float(v), 0.1, 1.0)
        self.update()
        self.schedule_save()

    @property
    def color(self) -> QColor:
        return self._color

    @color.setter
    def color(self, c: QColor) -> None:
        if c.isValid():
            self._color = c
            self.update()
            self.schedule_save()

    @property
    def shadow_enabled(self) -> bool:
        return self._shadow_enabled

    @shadow_enabled.setter
    def shadow_enabled(self, enabled: bool) -> None:
        self._shadow_enabled = bool(enabled)
        self.update()
        self.schedule_save()

    @property
    def focus_mode(self) -> bool:
        return self._focus_mode

    @focus_mode.setter
    def focus_mode(self, enabled: bool) -> None:
        self._focus_mode = bool(enabled)
        self._sync_focus_overlay()
        self.update()
        self.schedule_save()

    @property
    def display_mode(self) -> str:
        return self._display_mode

    @display_mode.setter
    def display_mode(self, mode: str) -> None:
        if mode in ("bar", "box"):
            self._display_mode = mode
            self.update()
            self.schedule_save()

    @property
    def border_thickness(self) -> int:
        return self._border_thickness

    @border_thickness.setter
    def border_thickness(self, v: int) -> None:
        self._border_thickness = max(1, min(10, int(v)))
        self.update()
        self.schedule_save()

    def set_content_size(self, w: int, h: int) -> None:
        self._content_w = max(50, int(w))
        self._content_h = max(5, int(h))
        self._apply_content_size()
        self._clamp_into_virtual()
        self._sync_focus_overlay()
        self.update()
        self.contentSizeChanged.emit(self._content_w, self._content_h)
        self.schedule_save()

    def _sync_focus_overlay(self) -> None:
        if self._focus_mode:
            if self._focus_overlay is None:
                self._focus_overlay = FocusOverlay(self._app, self.hole_rect_global, dim_opacity=0.60)
                try:
                    self._focus_overlay.setWindowIcon(QApplication.instance().windowIcon())
                except Exception:
                    pass
            self._focus_overlay.sync()
            self._focus_overlay.show()
            self._focus_overlay.raise_()
            if self.isVisible():
                self.raise_()
        else:
            if self._focus_overlay is not None:
                self._focus_overlay.hide()

    def toggle_visibility(self) -> None:
        if self.isVisible():
            self.hide()
        else:
            self.show()
            self.raise_()
        self._sync_focus_overlay()
        self.schedule_save()

    # mouse + paint (idéntico a la versión anterior) --------
    def _hit_test_edges(self, pos: QPoint) -> set[str]:
        m = self.RESIZE_MARGIN
        r = self.rect()
        edges: set[str] = set()
        if pos.x() <= r.left() + m:
            edges.add("l")
        if pos.x() >= r.right() - m:
            edges.add("r")
        if pos.y() <= r.top() + m:
            edges.add("t")
        if pos.y() >= r.bottom() - m:
            edges.add("b")
        return edges

    def _cursor_for_edges(self, edges: set[str]) -> Qt.CursorShape:
        if {"l", "t"} <= edges or {"r", "b"} <= edges:
            return Qt.CursorShape.SizeFDiagCursor
        if {"r", "t"} <= edges or {"l", "b"} <= edges:
            return Qt.CursorShape.SizeBDiagCursor
        if "l" in edges or "r" in edges:
            return Qt.CursorShape.SizeHorCursor
        if "t" in edges or "b" in edges:
            return Qt.CursorShape.SizeVerCursor
        return Qt.CursorShape.ArrowCursor

    def _update_cursor(self, pos: QPoint) -> None:
        if self._dragging or self._resizing:
            return
        self.setCursor(self._cursor_for_edges(self._hit_test_edges(pos)))

    def mousePressEvent(self, e: QMouseEvent) -> None:
        if e.button() == Qt.MouseButton.LeftButton:
            pos = e.position().toPoint()
            edges = self._hit_test_edges(pos)
            if edges:
                self._resizing = True
                self._resize_edges = edges
                self._resize_start_geo = self.geometry()
                self._resize_start_pos = e.globalPosition().toPoint()
            else:
                self._dragging = True
                self._drag_offset = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
            e.accept()
            return
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e: QMouseEvent) -> None:
        if e.buttons() & Qt.MouseButton.LeftButton:
            gp = e.globalPosition().toPoint()
            if self._resizing:
                self._perform_resize(gp)
                e.accept()
                return
            if self._dragging:
                self.move(gp - self._drag_offset)
                self._clamp_into_virtual()
                self._update_hole_cache()
                if self._focus_overlay and self._focus_overlay.isVisible():
                    self._focus_overlay.sync()
                self.schedule_save()
                e.accept()
                return
        else:
            self._update_cursor(e.position().toPoint())
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e: QMouseEvent) -> None:
        if e.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
            self._resizing = False
            self._resize_edges = set()
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.schedule_save()
            e.accept()
            return
        super().mouseReleaseEvent(e)

    def _perform_resize(self, global_pos: QPoint) -> None:
        start = self._resize_start_geo
        delta = global_pos - self._resize_start_pos

        left, right, top, bottom = start.left(), start.right(), start.top(), start.bottom()
        if "l" in self._resize_edges:
            left = start.left() + delta.x()
        if "r" in self._resize_edges:
            right = start.right() + delta.x()
        if "t" in self._resize_edges:
            top = start.top() + delta.y()
        if "b" in self._resize_edges:
            bottom = start.bottom() + delta.y()

        min_w = 50 + 2 * self.SHADOW_MARGIN
        min_h = 5 + 2 * self.SHADOW_MARGIN

        if right - left + 1 < min_w:
            if "l" in self._resize_edges and "r" not in self._resize_edges:
                left = right - (min_w - 1)
            else:
                right = left + (min_w - 1)

        if bottom - top + 1 < min_h:
            if "t" in self._resize_edges and "b" not in self._resize_edges:
                top = bottom - (min_h - 1)
            else:
                bottom = top + (min_h - 1)

        self.setGeometry(QRect(QPoint(left, top), QPoint(right, bottom)))
        self.setMask(QRegion(self.rect()))
        self._clamp_into_virtual()

        m = self.SHADOW_MARGIN
        cw = max(50, self.width() - 2 * m)
        ch = max(5, self.height() - 2 * m)
        if cw != self._content_w or ch != self._content_h:
            self._content_w, self._content_h = cw, ch
            self.contentSizeChanged.emit(self._content_w, self._content_h)
            self._update_hole_cache()
            if self._focus_overlay and self._focus_overlay.isVisible():
                self._focus_overlay.sync()
            self.update()
            self.schedule_save()

    def moveEvent(self, e) -> None:
        super().moveEvent(e)
        self._update_hole_cache()
        if self._focus_overlay and self._focus_overlay.isVisible():
            self._focus_overlay.sync()

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        self.setMask(QRegion(self.rect()))
        self._update_hole_cache()
        if self._focus_overlay and self._focus_overlay.isVisible():
            self._focus_overlay.sync()

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        content = self.content_rect()

        if self._focus_mode:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, 1))
            p.drawRect(self.rect())
            p.end()
            return

        if self._shadow_enabled:
            m = self.SHADOW_MARGIN
            content_f = QRectF(content)
            inner = QPainterPath()
            inner.addRoundedRect(content_f, 3.0, 3.0)
            for i in range(m, 0, -1):
                t = i / m
                alpha = int(70 * (1.0 - t) ** 2)
                if alpha <= 0:
                    continue
                shadow = QColor(0, 0, 0, alpha)
                outer_rect = content.adjusted(-i, -i, i, i)
                outer_f = QRectF(outer_rect)
                outer = QPainterPath()
                outer.addRoundedRect(outer_f, float(3 + i), float(3 + i))
                ring = outer.subtracted(inner)
                p.fillPath(ring, shadow)

        clip_path = QPainterPath()
        clip_path.addRoundedRect(QRectF(content), 3.0, 3.0)

        if self._bg_enabled and self._bg_pixmap is not None and not self._bg_pixmap.isNull():
            p.save()
            p.setClipPath(clip_path)
            p.setOpacity(float(self._opacity))
            p.drawTiledPixmap(content, self._bg_pixmap, QPoint(0, 0))
            p.restore()

        if self._display_mode == "bar":
            if not (self._bg_enabled and self._bg_pixmap is not None and not self._bg_pixmap.isNull()):
                base = QColor(self._color)
                base.setAlphaF(self._opacity)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(base)
                p.drawRoundedRect(content, 3, 3)
        else:
            pen_color = QColor(self._color)
            pen_color.setAlphaF(self._opacity)
            pen = QPen(pen_color)
            pen.setWidth(self._border_thickness)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            half = max(1, self._border_thickness // 2)
            r = content.adjusted(half, half, -half, -half)
            p.drawRoundedRect(r, 3, 3)

        p.end()


def collect_settings_snapshot(settings: QSettings) -> Dict[str, Any]:
    keys = [
        "opacity", "color", "shadow", "focus_mode", "display_mode", "border_thickness",
        "content_w", "content_h", "pos_x", "pos_y",
        SET_HK_FOCUS, SET_HK_TOGGLE,
        SET_LANG, SET_AUTOSTART,
        SET_BG_ENABLED, SET_BG_PATH,
    ]
    snap: Dict[str, Any] = {}
    for k in keys:
        snap[k] = settings.value(k, None)
    return snap


def apply_settings_snapshot(settings: QSettings, snap: Dict[str, Any]) -> None:
    for k, v in snap.items():
        settings.setValue(k, v)
    settings.sync()


class GlobalHotkeyFilter(QAbstractNativeEventFilter):
    def __init__(self) -> None:
        super().__init__()
        self._is_windows = sys.platform.startswith("win")
        self.user32 = ctypes.windll.user32 if self._is_windows else None
        self.WM_HOTKEY = 0x0312
        self.MOD_ALT = 0x0001
        self.MOD_CONTROL = 0x0002
        self.MOD_SHIFT = 0x0004
        self.MOD_WIN = 0x0008
        self._callbacks: Dict[int, Callable[[], None]] = {}
        self._registered: Dict[int, Tuple[int, int]] = {}

    def register_hotkey(self, hotkey_id: int, modifiers: int, vk: int, callback: Callable[[], None]) -> bool:
        if not self._is_windows or not self.user32:
            return False
        if hotkey_id in self._registered:
            try:
                self.user32.UnregisterHotKey(None, hotkey_id)
            except Exception:
                pass
            self._registered.pop(hotkey_id, None)
            self._callbacks.pop(hotkey_id, None)
        ok = bool(self.user32.RegisterHotKey(None, hotkey_id, modifiers, vk))
        if ok:
            self._registered[hotkey_id] = (modifiers, vk)
            self._callbacks[hotkey_id] = callback
        return ok

    def unregister_hotkey(self, hotkey_id: int) -> None:
        if not self._is_windows or not self.user32:
            return
        if hotkey_id in self._registered:
            try:
                self.user32.UnregisterHotKey(None, hotkey_id)
            except Exception:
                pass
            self._registered.pop(hotkey_id, None)
            self._callbacks.pop(hotkey_id, None)

    def unregister_all(self) -> None:
        for hid in list(self._registered.keys()):
            self.unregister_hotkey(hid)

    def nativeEventFilter(self, eventType: QByteArray, message, *args):
        if not self._is_windows or ctypes.wintypes is None:
            return (False, 0)
        try:
            et = bytes(eventType)
        except Exception:
            et = eventType.data() if hasattr(eventType, "data") else b""
        if et not in (b"windows_generic_MSG", b"windows_dispatcher_MSG"):
            return (False, 0)
        try:
            addr = int(message)
        except Exception:
            try:
                addr = message.__int__()  # type: ignore[attr-defined]
            except Exception:
                return (False, 0)
        try:
            msg = ctypes.wintypes.MSG.from_address(addr)
        except Exception:
            return (False, 0)
        if msg.message == self.WM_HOTKEY:
            hid = int(msg.wParam)
            cb = self._callbacks.get(hid)
            if cb:
                cb()
                return (True, 0)
        return (False, 0)


class HotkeyManager:
    ID_FOCUS = 1
    ID_TOGGLE = 2
    MOD_ALT = 0x0001
    MOD_CONTROL = 0x0002
    MOD_SHIFT = 0x0004
    MOD_WIN = 0x0008

    def __init__(self, settings: QSettings, hotkeys: Optional[GlobalHotkeyFilter], i18n: I18n) -> None:
        self._settings = settings
        self._hotkeys = hotkeys
        self._i18n = i18n
        self._is_windows = sys.platform.startswith("win") and hotkeys is not None
        self._cb_focus: Optional[Callable[[], None]] = None
        self._cb_toggle: Optional[Callable[[], None]] = None
        self._seq_focus = self._load_seq(SET_HK_FOCUS, "Ctrl+Shift+R")
        self._seq_toggle = self._load_seq(SET_HK_TOGGLE, "Ctrl+Shift+B")

    def reload_from_settings(self) -> None:
        self._seq_focus = self._load_seq(SET_HK_FOCUS, "Ctrl+Shift+R")
        self._seq_toggle = self._load_seq(SET_HK_TOGGLE, "Ctrl+Shift+B")

    def _load_seq(self, key: str, default_portable: str) -> QKeySequence:
        raw = str(self._settings.value(key, default_portable))
        seq = QKeySequence(raw, QKeySequence.SequenceFormat.PortableText)
        if seq.toString(QKeySequence.SequenceFormat.PortableText) == "":
            seq = QKeySequence(default_portable, QKeySequence.SequenceFormat.PortableText)
        return seq

    def set_callbacks(self, focus_cb: Callable[[], None], toggle_cb: Callable[[], None]) -> None:
        self._cb_focus = focus_cb
        self._cb_toggle = toggle_cb

    def focus_sequence(self) -> QKeySequence:
        return self._seq_focus

    def toggle_sequence(self) -> QKeySequence:
        return self._seq_toggle

    def apply_all(self) -> None:
        if not self._is_windows or not self._hotkeys:
            return
        if self._cb_focus:
            self._register_or_warn(self.ID_FOCUS, self._seq_focus, self._cb_focus)
        if self._cb_toggle:
            self._register_or_warn(self.ID_TOGGLE, self._seq_toggle, self._cb_toggle)

    def _save_seq(self, key: str, seq: QKeySequence) -> None:
        self._settings.setValue(key, seq.toString(QKeySequence.SequenceFormat.PortableText))
        self._settings.sync()

    def _sanitize_portable_text(self, txt: str) -> str:
        s = (txt or "").strip()
        if not s:
            return ""
        if "," in s:
            s = s.split(",", 1)[0].strip()
        s = s.replace("...", "").strip()
        return s

    def _token_to_vk(self, token: str) -> Optional[int]:
        t = token.strip()
        if len(t) == 1:
            ch = t.upper()
            if "A" <= ch <= "Z":
                return ord(ch)
            if "0" <= ch <= "9":
                return ord(ch)
        up = t.upper()
        if up.startswith("F") and up[1:].isdigit():
            n = int(up[1:])
            if 1 <= n <= 24:
                return 0x70 + (n - 1)
        specials = {
            "ESC": 0x1B, "ESCAPE": 0x1B,
            "TAB": 0x09,
            "BACKSPACE": 0x08,
            "ENTER": 0x0D, "RETURN": 0x0D,
            "SPACE": 0x20,
            "LEFT": 0x25, "UP": 0x26, "RIGHT": 0x27, "DOWN": 0x28,
        }
        return specials.get(up)

    def _portable_text_to_mod_vk(self, portable_txt: str) -> Tuple[int, int, str]:
        if not portable_txt:
            return (0, 0, self._i18n.t("err_cannot_read"))
        parts = [p.strip() for p in portable_txt.split("+") if p.strip()]
        if not parts:
            return (0, 0, self._i18n.t("err_cannot_read"))
        mods = 0
        key_token: Optional[str] = None
        for p in parts:
            pl = p.lower()
            if pl in ("ctrl", "control"):
                mods |= self.MOD_CONTROL
            elif pl == "shift":
                mods |= self.MOD_SHIFT
            elif pl == "alt":
                mods |= self.MOD_ALT
            elif pl in ("meta", "win", "windows"):
                mods |= self.MOD_WIN
            else:
                key_token = p
        if key_token is None:
            return (0, 0, "__INCOMPLETE__")
        if mods == 0:
            return (0, 0, self._i18n.t("err_need_mod"))
        vk = self._token_to_vk(key_token)
        if vk is None:
            return (0, 0, self._i18n.t("err_key_not_supported"))
        return (mods, vk, "")

    def _seq_to_mod_vk(self, seq: QKeySequence) -> Optional[Tuple[int, int, str, str]]:
        txt = seq.toString(QKeySequence.SequenceFormat.PortableText).strip()
        if not txt:
            return None
        clean = self._sanitize_portable_text(txt)
        mods, vk, err = self._portable_text_to_mod_vk(clean)
        return (mods, vk, err, clean)

    def _register_or_warn(self, hotkey_id: int, seq: QKeySequence, callback: Callable[[], None]) -> Tuple[bool, str]:
        if not self._is_windows or not self._hotkeys:
            return (True, "")
        parsed = self._seq_to_mod_vk(seq)
        if parsed is None:
            self._hotkeys.unregister_hotkey(hotkey_id)
            return (True, "")
        mods, vk, err, _clean = parsed
        if err == "__INCOMPLETE__":
            return (True, "")
        if err:
            return (False, err)
        ok = self._hotkeys.register_hotkey(hotkey_id, mods, vk, callback)
        if not ok:
            return (False, self._i18n.t("err_hotkey_in_use"))
        return (True, "")

    def set_focus_sequence(self, seq: QKeySequence) -> Tuple[bool, str, str]:
        prev = self._seq_focus
        parsed = self._seq_to_mod_vk(seq)
        clean = parsed[3] if parsed else ""
        if parsed and parsed[2] == "__INCOMPLETE__":
            return (True, "__INCOMPLETE__", clean)
        self._seq_focus = seq
        if self._is_windows and self._hotkeys and self._cb_focus:
            ok, err = self._register_or_warn(self.ID_FOCUS, seq, self._cb_focus)
            if not ok:
                self._seq_focus = prev
                self._register_or_warn(self.ID_FOCUS, prev, self._cb_focus)
                return (False, err, clean)
        self._save_seq(SET_HK_FOCUS, self._seq_focus)
        return (True, "", clean)

    def set_toggle_sequence(self, seq: QKeySequence) -> Tuple[bool, str, str]:
        prev = self._seq_toggle
        parsed = self._seq_to_mod_vk(seq)
        clean = parsed[3] if parsed else ""
        if parsed and parsed[2] == "__INCOMPLETE__":
            return (True, "__INCOMPLETE__", clean)
        self._seq_toggle = seq
        if self._is_windows and self._hotkeys and self._cb_toggle:
            ok, err = self._register_or_warn(self.ID_TOGGLE, seq, self._cb_toggle)
            if not ok:
                self._seq_toggle = prev
                self._register_or_warn(self.ID_TOGGLE, prev, self._cb_toggle)
                return (False, err, clean)
        self._save_seq(SET_HK_TOGGLE, self._seq_toggle)
        return (True, "", clean)


class SettingsDialog(QDialog):
    # (UI igual que tu versión actual, excepto export/import con bg_path embebido)
    def __init__(
        self,
        bar: RuleOverlay,
        hotkey_mgr: HotkeyManager,
        autostart_mgr: AutoStartManager,
        i18n: I18n,
        settings: QSettings,
        on_language_changed: Callable[[], None],
        refresh_all_from_settings: Callable[[], None],
        quit_callback: Callable[[], None],
    ) -> None:
        super().__init__(None)
        flags = (
            Qt.WindowType.Window
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowSystemMenuHint
            | Qt.WindowType.WindowCloseButtonHint
            | Qt.WindowType.WindowMinimizeButtonHint
        )
        self.setWindowFlags(flags)

        self.bar = bar
        self.hotkey_mgr = hotkey_mgr
        self.autostart_mgr = autostart_mgr
        self.i18n = i18n
        self.settings = settings
        self.on_language_changed = on_language_changed
        self.refresh_all_from_settings = refresh_all_from_settings
        self.quit_callback = quit_callback

        self._last_focus_clean = ""
        self._last_toggle_clean = ""
        self._updating_focus = False
        self._updating_toggle = False

        self._build()
        self.bar.contentSizeChanged.connect(self._on_bar_size_changed)
        self.retranslate()
        self._sync_bg_ui()

    def _build(self) -> None:
        layout = QVBoxLayout(self)

        self.lbl_opacity = QLabel()
        layout.addWidget(self.lbl_opacity)
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(10, 100)
        self.opacity_slider.setValue(int(self.bar.opacity * 100))
        self.opacity_slider.valueChanged.connect(lambda v: setattr(self.bar, "opacity", v / 100.0))
        layout.addWidget(self.opacity_slider)

        self.lbl_color = QLabel()
        layout.addWidget(self.lbl_color)
        row = QHBoxLayout()
        self.color_btn = QPushButton()
        self.color_btn.clicked.connect(self._pick_color)
        self.preview = QFrame()
        self.preview.setFrameShape(QFrame.Shape.Box)
        self.preview.setFixedSize(56, 20)
        row.addWidget(self.color_btn)
        row.addWidget(self.preview)
        row.addStretch(1)
        layout.addLayout(row)
        self._update_preview()

        self.shadow_cb = QCheckBox()
        self.shadow_cb.setChecked(self.bar.shadow_enabled)
        self.shadow_cb.toggled.connect(lambda on: setattr(self.bar, "shadow_enabled", on))
        layout.addWidget(self.shadow_cb)

        self.focus_cb = QCheckBox()
        self.focus_cb.setChecked(self.bar.focus_mode)
        self.focus_cb.toggled.connect(lambda on: setattr(self.bar, "focus_mode", on))
        layout.addWidget(self.focus_cb)

        self.lbl_visual = QLabel()
        layout.addWidget(self.lbl_visual)
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("", "bar")
        self.mode_combo.addItem("", "box")
        self.mode_combo.setCurrentIndex(0 if self.bar.display_mode == "bar" else 1)
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        layout.addWidget(self.mode_combo)

        border_row = QHBoxLayout()
        self.lbl_border = QLabel()
        border_row.addWidget(self.lbl_border)
        self.border_spin = QSpinBox()
        self.border_spin.setRange(1, 10)
        self.border_spin.setValue(self.bar.border_thickness)
        self.border_spin.valueChanged.connect(lambda v: setattr(self.bar, "border_thickness", v))
        border_row.addWidget(self.border_spin)
        border_row.addStretch(1)
        layout.addLayout(border_row)

        size_row = QHBoxLayout()
        self.lbl_width = QLabel()
        size_row.addWidget(self.lbl_width)
        self.w_spin = QSpinBox()
        self.w_spin.setRange(50, 100000)
        self.w_spin.setValue(self.bar._content_w)
        self.w_spin.valueChanged.connect(lambda v: self.bar.set_content_size(v, self.bar._content_h))
        size_row.addWidget(self.w_spin)

        self.lbl_height = QLabel()
        size_row.addWidget(self.lbl_height)
        self.h_spin = QSpinBox()
        self.h_spin.setRange(5, 100000)
        self.h_spin.setValue(self.bar._content_h)
        self.h_spin.valueChanged.connect(lambda v: self.bar.set_content_size(self.bar._content_w, v))
        size_row.addWidget(self.h_spin)
        layout.addLayout(size_row)

        layout.addSpacing(10)
        self.lbl_bg_title = QLabel()
        layout.addWidget(self.lbl_bg_title)
        self.bg_enable_cb = QCheckBox()
        self.bg_enable_cb.toggled.connect(self._on_bg_enable_toggled)
        layout.addWidget(self.bg_enable_cb)

        bg_row = QHBoxLayout()
        self.bg_choose_btn = QPushButton()
        self.bg_choose_btn.clicked.connect(self._choose_bg_image)
        bg_row.addWidget(self.bg_choose_btn)
        self.bg_clear_btn = QPushButton()
        self.bg_clear_btn.clicked.connect(self._clear_bg_image)
        bg_row.addWidget(self.bg_clear_btn)
        self.bg_path_lbl = QLabel()
        self.bg_path_lbl.setWordWrap(True)
        bg_row.addWidget(self.bg_path_lbl, 1)
        layout.addLayout(bg_row)

        self.autostart_cb = QCheckBox()
        self.autostart_cb.setChecked(self.autostart_mgr.is_enabled())
        self.autostart_cb.toggled.connect(self._on_autostart_toggled)
        layout.addWidget(self.autostart_cb)

        lang_row = QHBoxLayout()
        self.lbl_language = QLabel()
        lang_row.addWidget(self.lbl_language)
        self.lang_combo = QComboBox()
        self.lang_combo.addItem("English", "en")
        self.lang_combo.addItem("Español", "es")
        self.lang_combo.addItem("中文", "zh")
        idx = self.lang_combo.findData(self.i18n.lang)
        if idx >= 0:
            self.lang_combo.setCurrentIndex(idx)
        self.lang_combo.currentIndexChanged.connect(self._on_language_combo_changed)
        lang_row.addWidget(self.lang_combo)
        lang_row.addStretch(1)
        layout.addLayout(lang_row)

        layout.addSpacing(10)
        self.lbl_cfg_title = QLabel()
        layout.addWidget(self.lbl_cfg_title)
        cfg_row = QHBoxLayout()
        self.btn_export = QPushButton()
        self.btn_export.clicked.connect(self._export_config)
        cfg_row.addWidget(self.btn_export)
        self.btn_import = QPushButton()
        self.btn_import.clicked.connect(self._import_config)
        cfg_row.addWidget(self.btn_import)
        cfg_row.addStretch(1)
        layout.addLayout(cfg_row)

        layout.addSpacing(10)
        self.lbl_hotkeys = QLabel()
        layout.addWidget(self.lbl_hotkeys)

        hk1 = QHBoxLayout()
        self.lbl_hk_focus = QLabel()
        hk1.addWidget(self.lbl_hk_focus)
        self.hk_focus_edit = QKeySequenceEdit()
        self.hk_focus_edit.setKeySequence(self.hotkey_mgr.focus_sequence())
        hk1.addWidget(self.hk_focus_edit)
        layout.addLayout(hk1)

        hk2 = QHBoxLayout()
        self.lbl_hk_toggle = QLabel()
        hk2.addWidget(self.lbl_hk_toggle)
        self.hk_toggle_edit = QKeySequenceEdit()
        self.hk_toggle_edit.setKeySequence(self.hotkey_mgr.toggle_sequence())
        hk2.addWidget(self.hk_toggle_edit)
        layout.addLayout(hk2)

        for w in (self.hk_focus_edit, self.hk_toggle_edit):
            if hasattr(w, "setMaximumSequenceLength"):
                try:
                    w.setMaximumSequenceLength(1)  # type: ignore[attr-defined]
                except Exception:
                    pass

        self.lbl_hotkeys_note = QLabel()
        self.lbl_hotkeys_note.setWordWrap(True)
        layout.addWidget(self.lbl_hotkeys_note)

        self.hk_focus_edit.keySequenceChanged.connect(self._on_hotkey_focus_changed)
        self.hk_toggle_edit.keySequenceChanged.connect(self._on_hotkey_toggle_changed)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        self.btn_quit = QPushButton()
        self.btn_quit.clicked.connect(self.quit_callback)
        btn_row.addWidget(self.btn_quit)
        self.btn_to_tray = QPushButton()
        self.btn_to_tray.clicked.connect(self.hide)
        btn_row.addWidget(self.btn_to_tray)
        layout.addLayout(btn_row)
        layout.addStretch(1)

    def retranslate(self) -> None:
        t = self.i18n.t
        self.setWindowTitle(t("settings_title"))
        self.lbl_opacity.setText(t("opacity"))
        self.lbl_color.setText(t("color"))
        self.color_btn.setText(t("select"))
        self.shadow_cb.setText(t("soft_shadow"))
        self.focus_cb.setText(t("focus_mode"))
        self.lbl_visual.setText(t("visual_mode"))
        self.mode_combo.setItemText(0, t("mode_bar"))
        self.mode_combo.setItemText(1, t("mode_box"))
        self.lbl_border.setText(t("border_thickness"))
        self.lbl_width.setText(t("width"))
        self.lbl_height.setText(t("height"))
        self.autostart_cb.setText(t("startup"))
        self.lbl_language.setText(t("language"))
        self.lbl_cfg_title.setText(t("cfg_title"))
        self.btn_export.setText(t("cfg_export"))
        self.btn_import.setText(t("cfg_import"))
        self.lbl_hotkeys.setText(t("hotkeys_title"))
        self.lbl_hk_focus.setText(t("hk_focus"))
        self.lbl_hk_toggle.setText(t("hk_toggle"))
        self.lbl_hotkeys_note.setText(t("hotkeys_note"))
        self.btn_quit.setText(t("quit"))
        self.btn_to_tray.setText(t("to_tray"))
        self.lbl_bg_title.setText(t("bg_title"))
        self.bg_enable_cb.setText(t("bg_enable"))
        self.bg_choose_btn.setText(t("bg_choose"))
        self.bg_clear_btn.setText(t("bg_clear"))
        self._sync_bg_ui()

    def _sync_bg_ui(self) -> None:
        enabled, path = self.bar.background_status()
        path_ok = bool(path and os.path.exists(path))
        self.bg_enable_cb.blockSignals(True)
        self.bg_enable_cb.setChecked(enabled)
        self.bg_enable_cb.blockSignals(False)
        self.bg_path_lbl.setText(path if path_ok else self.i18n.t("bg_none"))
        self.bg_clear_btn.setEnabled(path_ok)

    def _on_bg_enable_toggled(self, on: bool) -> None:
        self.bar.set_background_enabled(on)
        self._sync_bg_ui()

    def _choose_bg_image(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self,
            self.i18n.t("bg_choose"),
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;All Files (*.*)",
        )
        if not filename:
            return
        ok = self.bar.set_background_image_file(filename)
        if not ok:
            QMessageBox.warning(self, self.i18n.t("warning"), self.i18n.t("img_load_fail"))
        self._sync_bg_ui()

    def _clear_bg_image(self) -> None:
        self.bar.clear_background_image()
        self._sync_bg_ui()

    def _export_config(self) -> None:
        default_name = "universal-ruler-config.uruler"
        filename, _ = QFileDialog.getSaveFileName(
            self,
            self.i18n.t("cfg_export"),
            default_name,
            "Universal Ruler Config (*.uruler);;All Files (*.*)",
        )
        if not filename:
            return
        if not filename.lower().endswith(".uruler"):
            filename += ".uruler"

        self.bar.flush_save()

        snap = collect_settings_snapshot(self.settings)

        # Si hay imagen local, siempre empaquetarla.
        _enabled, bg_path = self.bar.background_status()
        has_img = bool(bg_path and os.path.exists(bg_path))

        # ✅ FIX: si hay imagen, bg_path se guarda como token embebido, no ruta absoluta
        if has_img:
            snap[SET_BG_PATH] = EMBEDDED_BG_TOKEN

        try:
            with zipfile.ZipFile(filename, "w", compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr("config.json", json.dumps(snap, ensure_ascii=False, indent=2))
                if has_img:
                    z.write(bg_path, EMBEDDED_BG_NAME)
            QMessageBox.information(self, "OK", self.i18n.t("cfg_export_ok"))
        except Exception as e:
            QMessageBox.warning(self, self.i18n.t("warning"), f"{e}")

    def _import_config(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self,
            self.i18n.t("cfg_import"),
            "",
            "Universal Ruler Config (*.uruler);;All Files (*.*)",
        )
        if not filename:
            return

        try:
            with zipfile.ZipFile(filename, "r") as z:
                if "config.json" not in z.namelist():
                    raise ValueError(self.i18n.t("cfg_import_bad"))

                raw = z.read("config.json").decode("utf-8", errors="replace")
                snap = json.loads(raw)
                if not isinstance(snap, dict):
                    raise ValueError(self.i18n.t("cfg_import_bad"))

                # ✅ Si viene background.png o bg_path es embedded, extraer a AppData y reescribir ruta local
                has_embedded_file = EMBEDDED_BG_NAME in z.namelist()
                bg_path_val = str(snap.get(SET_BG_PATH, "") or "")
                wants_embedded = bg_path_val.strip().lower() == EMBEDDED_BG_TOKEN.lower()

                if has_embedded_file or wants_embedded:
                    if not has_embedded_file:
                        # config decía embedded pero no trae el archivo
                        raise ValueError(self.i18n.t("cfg_import_bad"))
                    dst = app_bg_path()
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    with open(dst, "wb") as f:
                        f.write(z.read(EMBEDDED_BG_NAME))
                    snap[SET_BG_PATH] = dst

                apply_settings_snapshot(self.settings, snap)

        except Exception as e:
            QMessageBox.warning(self, self.i18n.t("warning"), f"{self.i18n.t('cfg_import_bad')}\n\n{e}")
            return

        self.refresh_all_from_settings()
        QMessageBox.information(self, "OK", self.i18n.t("cfg_import_ok"))

    # Los handlers restantes son iguales a tu versión previa
    def _on_autostart_toggled(self, on: bool) -> None:
        ok, err = self.autostart_mgr.set_enabled(on)
        if not ok:
            QMessageBox.warning(self, self.i18n.t("warning"), err)
            self.autostart_cb.blockSignals(True)
            self.autostart_cb.setChecked(self.autostart_mgr.is_enabled())
            self.autostart_cb.blockSignals(False)

    def _on_language_combo_changed(self, _idx: int) -> None:
        lang = str(self.lang_combo.currentData())
        if lang == self.i18n.lang:
            return
        self.i18n.set_lang(lang)
        self.retranslate()
        self.bar.setToolTip(self.i18n.t("tooltip"))
        self.on_language_changed()

    def _on_hotkey_focus_changed(self, seq: QKeySequence) -> None:
        if self._updating_focus:
            return
        ok, err, clean = self.hotkey_mgr.set_focus_sequence(seq)
        if err == "__INCOMPLETE__" or clean == "":
            return
        self._updating_focus = True
        try:
            self.hk_focus_edit.blockSignals(True)
            self.hk_focus_edit.setKeySequence(QKeySequence(clean, QKeySequence.SequenceFormat.PortableText))
        finally:
            self.hk_focus_edit.blockSignals(False)
            self._updating_focus = False
        if not ok:
            QMessageBox.warning(self, self.i18n.t("invalid_shortcut"), err)
            self.hk_focus_edit.blockSignals(True)
            self.hk_focus_edit.setKeySequence(self.hotkey_mgr.focus_sequence())
            self.hk_focus_edit.blockSignals(False)

    def _on_hotkey_toggle_changed(self, seq: QKeySequence) -> None:
        if self._updating_toggle:
            return
        ok, err, clean = self.hotkey_mgr.set_toggle_sequence(seq)
        if err == "__INCOMPLETE__" or clean == "":
            return
        self._updating_toggle = True
        try:
            self.hk_toggle_edit.blockSignals(True)
            self.hk_toggle_edit.setKeySequence(QKeySequence(clean, QKeySequence.SequenceFormat.PortableText))
        finally:
            self.hk_toggle_edit.blockSignals(False)
            self._updating_toggle = False
        if not ok:
            QMessageBox.warning(self, self.i18n.t("invalid_shortcut"), err)
            self.hk_toggle_edit.blockSignals(True)
            self.hk_toggle_edit.setKeySequence(self.hotkey_mgr.toggle_sequence())
            self.hk_toggle_edit.blockSignals(False)

    def _on_bar_size_changed(self, w: int, h: int) -> None:
        self.w_spin.blockSignals(True)
        self.h_spin.blockSignals(True)
        self.w_spin.setValue(w)
        self.h_spin.setValue(h)
        self.w_spin.blockSignals(False)
        self.h_spin.blockSignals(False)

    def _on_mode_changed(self, _index: int) -> None:
        mode = self.mode_combo.currentData()
        if mode in ("bar", "box"):
            self.bar.display_mode = str(mode)

    def _pick_color(self) -> None:
        c = QColorDialog.getColor(self.bar.color, self)
        if c.isValid():
            self.bar.color = c
            self._update_preview()

    def _update_preview(self) -> None:
        pal = self.preview.palette()
        pal.setColor(QPalette.ColorRole.Window, self.bar.color)
        self.preview.setPalette(pal)
        self.preview.setAutoFillBackground(True)


def create_tray_icon(app: QApplication, bar: RuleOverlay, dlg: SettingsDialog, i18n: I18n, quit_callback: Callable[[], None]):
    tray = QSystemTrayIcon()
    icon = app.windowIcon()
    if icon.isNull():
        icon = QIcon.fromTheme("view-list")
    if icon.isNull():
        icon = app.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon)
    tray.setIcon(icon)

    menu = QMenu()
    actions: Dict[str, QAction] = {}

    act_toggle = QAction(i18n.t("tray_toggle"), menu)
    act_toggle.triggered.connect(bar.toggle_visibility)
    menu.addAction(act_toggle)
    actions["toggle"] = act_toggle

    act_focus = QAction(i18n.t("tray_focus"), menu)

    def _toggle_focus():
        bar.focus_mode = not bar.focus_mode
        dlg.focus_cb.setChecked(bar.focus_mode)

    act_focus.triggered.connect(_toggle_focus)
    menu.addAction(act_focus)
    actions["focus"] = act_focus

    act_settings = QAction(i18n.t("tray_settings"), menu)
    act_settings.triggered.connect(dlg.show)
    menu.addAction(act_settings)
    actions["settings"] = act_settings

    act_exit = QAction(i18n.t("tray_exit"), menu)
    act_exit.triggered.connect(quit_callback)
    menu.addAction(act_exit)
    actions["exit"] = act_exit

    tray.setContextMenu(menu)

    def _activated(reason: QSystemTrayIcon.ActivationReason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            bar.toggle_visibility()

    tray.activated.connect(_activated)
    tray.show()
    return tray, actions


def main() -> None:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    QApplication.setOrganizationName(APP_ORG)
    QApplication.setApplicationName(APP_NAME)

    app_icon = QIcon(resource_path("assets/img/icon.ico"))
    if app_icon.isNull():
        app_icon = app.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon)
    app.setWindowIcon(app_icon)

    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    settings = QSettings(APP_ORG, APP_NAME)

    first_run = int(settings.value(SET_FIRST_RUN, 0) or 0) == 0

    i18n = I18n(settings)
    autostart_mgr = AutoStartManager(settings, i18n)

    hotkey_filter: Optional[GlobalHotkeyFilter] = None
    if sys.platform.startswith("win"):
        hotkey_filter = GlobalHotkeyFilter()
        app.installNativeEventFilter(hotkey_filter)

    hotkey_mgr = HotkeyManager(settings, hotkey_filter, i18n)
    bar = RuleOverlay(app, settings, i18n)
    bar.setWindowIcon(app.windowIcon())

    tray_holder: Dict[str, Optional[QSystemTrayIcon]] = {"tray": None}
    tray_actions: Dict[str, QAction] = {}

    def quit_app() -> None:
        try:
            if hotkey_filter:
                hotkey_filter.unregister_all()
        except Exception:
            pass
        try:
            if tray_holder["tray"] is not None:
                tray_holder["tray"].hide()
        except Exception:
            pass
        QApplication.instance().quit()

    def on_language_changed() -> None:
        if tray_actions:
            tray_actions["toggle"].setText(i18n.t("tray_toggle"))
            tray_actions["focus"].setText(i18n.t("tray_focus"))
            tray_actions["settings"].setText(i18n.t("tray_settings"))
            tray_actions["exit"].setText(i18n.t("tray_exit"))

    def refresh_all_from_settings() -> None:
        new_lang = str(settings.value(SET_LANG, i18n.lang) or i18n.lang).lower()
        if new_lang not in ("en", "es", "zh"):
            new_lang = "en"
        if new_lang != i18n.lang:
            i18n.set_lang(new_lang)
            dlg.retranslate()
            on_language_changed()

        bar._load_from_settings()

        try:
            desired = bool(int(settings.value(SET_AUTOSTART, 0)))
            autostart_mgr.set_enabled(desired)
            dlg.autostart_cb.blockSignals(True)
            dlg.autostart_cb.setChecked(autostart_mgr.is_enabled())
            dlg.autostart_cb.blockSignals(False)
        except Exception:
            pass

        hotkey_mgr.reload_from_settings()
        hotkey_mgr.apply_all()
        dlg.hk_focus_edit.blockSignals(True)
        dlg.hk_toggle_edit.blockSignals(True)
        dlg.hk_focus_edit.setKeySequence(hotkey_mgr.focus_sequence())
        dlg.hk_toggle_edit.setKeySequence(hotkey_mgr.toggle_sequence())
        dlg.hk_focus_edit.blockSignals(False)
        dlg.hk_toggle_edit.blockSignals(False)

        dlg._sync_bg_ui()
        dlg.opacity_slider.blockSignals(True)
        dlg.opacity_slider.setValue(int(bar.opacity * 100))
        dlg.opacity_slider.blockSignals(False)
        dlg.shadow_cb.blockSignals(True)
        dlg.shadow_cb.setChecked(bar.shadow_enabled)
        dlg.shadow_cb.blockSignals(False)
        dlg.focus_cb.blockSignals(True)
        dlg.focus_cb.setChecked(bar.focus_mode)
        dlg.focus_cb.blockSignals(False)
        dlg.mode_combo.blockSignals(True)
        dlg.mode_combo.setCurrentIndex(0 if bar.display_mode == "bar" else 1)
        dlg.mode_combo.blockSignals(False)
        dlg.border_spin.blockSignals(True)
        dlg.border_spin.setValue(bar.border_thickness)
        dlg.border_spin.blockSignals(False)
        dlg._on_bar_size_changed(bar._content_w, bar._content_h)
        dlg._update_preview()

    dlg = SettingsDialog(
        bar=bar,
        hotkey_mgr=hotkey_mgr,
        autostart_mgr=autostart_mgr,
        i18n=i18n,
        settings=settings,
        on_language_changed=on_language_changed,
        refresh_all_from_settings=refresh_all_from_settings,
        quit_callback=quit_app,
    )
    dlg.setWindowIcon(app.windowIcon())

    def hk_focus():
        bar.focus_mode = not bar.focus_mode
        dlg.focus_cb.setChecked(bar.focus_mode)

    def hk_toggle():
        bar.toggle_visibility()

    hotkey_mgr.set_callbacks(hk_focus, hk_toggle)
    hotkey_mgr.apply_all()

    tray, actions = create_tray_icon(app, bar, dlg, i18n, quit_app)
    tray_holder["tray"] = tray
    tray_actions = actions

    if first_run:
        dlg.show()
        dlg.raise_()
        try:
            dlg.activateWindow()
        except Exception:
            pass
        settings.setValue(SET_FIRST_RUN, 1)
        settings.sync()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()