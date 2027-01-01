"""Bundled, offline service marks and Lucide controls."""
from functools import lru_cache
from pathlib import Path
from PyQt6.QtCore import Qt, QRectF, QByteArray
from PyQt6.QtGui import QColor, QIcon, QIconEngine, QPainter, QPixmap, QLinearGradient
from PyQt6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parents[1] / 'resources' / 'ui-icons'
SERVICES = {
    'spotify_control': ('spotify', '#1ed760'), 'gmail': ('gmail', '#ff646b'),
    'gmail_compose': ('gmail', '#ff646b'), 'whatsapp': ('whatsapp', '#25e879'),
    'ai': ('googlegemini', '#a38bff'), 'google_calendar': ('googlecalendar', '#55b3ff'),
    'google_drive': ('googledrive', '#ffda55'), 'notion_service': ('notion', '#f4f8ff'),
    'github_mcp': ('github', '#f4f8ff'), 'home_automation': ('homeassistant', '#36c5ff'),
    'forge': ('terminal', '#45d4ff'), 'iphone': ('smartphone', '#65cdff'),
    'context7': ('book-open', '#44cfff'), 'deep_research': ('search', '#9adfff'),
    'fish_audio': ('volume-2', '#ffa1c8'), 'outlook_service': ('message-circle', '#52adff'),
    'weather': ('cloud-rain', '#57d5ff'), 'calendar': ('calendar-days', '#ffd58a'),
    'tasks': ('list-checks', '#62edbf'), 'system': ('cpu', '#74dfff'),
    'news': ('newspaper', '#b9c6ff'), 'files': ('folder', '#7bc5ff'),
}

class Symbol(QPixmap):
    """Pixmap que lembra o desenho, para ser refeito quando o tema muda."""


def symbol_pixmap(name, color='#75d9ff', size=24):
    from core.themes import tint
    pixmap = Symbol(_symbol_pixmap(name, tint(color), size)); pixmap.source = (name, color, size)
    return pixmap

@lru_cache(maxsize=320)
def _symbol_pixmap(name, color, size):
    path = ROOT / (name + '.svg')
    if not path.is_file(): path = ROOT / 'plug.svg'
    renderer = QSvgRenderer(QByteArray(path.read_bytes()))
    pix = QPixmap(size * 2, size * 2); pix.setDevicePixelRatio(2); pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix); renderer.render(p, QRectF(0, 0, size, size))
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    p.fillRect(0, 0, size, size, QColor(color)); p.end()
    return pix

class GlyphEngine(QIconEngine):
    """Icone desenhado na hora, sempre na cor do tema ativo."""
    def __init__(self, name, color):
        super().__init__(); self.name, self.color = name, color
    def _image(self, mode):
        from core.themes import tint
        return _symbol_pixmap(self.name, tint('#5d7a8b' if mode == QIcon.Mode.Disabled else self.color), 24)
    def paint(self, painter, rect, mode, state):
        painter.save(); painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        side = min(rect.width(), rect.height()); image = self._image(mode)
        painter.drawPixmap(QRectF(rect.x()+(rect.width()-side)/2, rect.y()+(rect.height()-side)/2, side, side), image, QRectF(image.rect())); painter.restore()
    def pixmap(self, size, mode, state):
        out = QPixmap(size); out.fill(Qt.GlobalColor.transparent); p = QPainter(out); self.paint(p, out.rect(), mode, state); p.end(); return out
    def clone(self): return GlyphEngine(self.name, self.color)


def glyph(name, color='#85dfff'):
    from core.themes import installed
    return QIcon(GlyphEngine(name, color)) if installed() else QIcon(symbol_pixmap(name, color))

@lru_cache(maxsize=96)
def service_badge(identifier, size=54):
    key = identifier.removeprefix('plugin:')
    name, color = SERVICES.get(key, ('sparkles' if ':' in key else 'plug', '#5ed6ff'))
    pix = QPixmap(size * 2, size * 2); pix.setDevicePixelRatio(2); pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix); p.setRenderHint(QPainter.RenderHint.Antialiasing)
    rect = QRectF(3, 3, size-6, size-6)
    glass = QLinearGradient(0, 0, size, size)
    glass.setColorAt(0, QColor('#123c59')); glass.setColorAt(.45, QColor('#031323')); glass.setColorAt(1, QColor('#071b2e'))
    p.setBrush(glass)
    from PyQt6.QtGui import QPen
    for width, alpha in ((6, 18), (3, 40), (1, 165)):
        edge = QColor(color); edge.setAlpha(alpha); p.setPen(QPen(edge, width))
        p.drawRoundedRect(rect, 9, 9)
    mark = symbol_pixmap(name, color, round(size*.55))
    p.drawPixmap(round((size-mark.deviceIndependentSize().width())/2), round((size-mark.deviceIndependentSize().height())/2), mark)
    p.end(); return pix
