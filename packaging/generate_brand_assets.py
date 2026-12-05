"""Render the source SVG into a multi-resolution Windows icon and wizard art."""
from pathlib import Path
import struct
import sys

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parents[1]


def icon_image(size, transparent_tile=False):
    image = QImage(size, size, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    svg = (ROOT / "src/ui/assets/myhr.svg").read_bytes()
    if transparent_tile:
        svg = svg.replace(b'fill="#fff"', b'fill="none"')
    QSvgRenderer(QByteArray(svg)).render(painter)
    painter.end()
    return image


def main():
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)
    sizes = (16, 24, 32, 48, 64, 128, 256)
    entries, images = [], []
    offset = 6 + len(sizes) * 16
    for size in sizes:
        buffer = QBuffer()
        buffer.open(QIODevice.WriteOnly)
        icon_image(size).save(buffer, "PNG")
        data = bytes(buffer.data())
        entries.append(struct.pack('<BBBBHHII', size % 256, size % 256, 0, 0, 1, 32, len(data), offset))
        images.append(data)
        offset += len(data)
    (ROOT / 'src/ui/assets/myhr.ico').write_bytes(struct.pack('<HHH', 0, 1, len(sizes)) + b''.join(entries + images))
    destination = ROOT / 'packaging/assets'
    destination.mkdir(exist_ok=True)
    sidebar = QImage(328, 628, QImage.Format_ARGB32)
    sidebar.fill(Qt.transparent)
    painter = QPainter(sidebar)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.drawImage(QRectF(76, 80, 176, 176), icon_image(256, transparent_tile=True))
    painter.setPen(QColor('#151515'))
    painter.setFont(QFont('Segoe UI', 28, QFont.DemiBold))
    painter.drawText(QRectF(24, 288, 280, 56), Qt.AlignCenter, 'MyHR')
    painter.setFont(QFont('Segoe UI', 16))
    painter.drawText(QRectF(24, 352, 280, 96), Qt.AlignHCenter, 'Your people.\nOne place.')
    painter.setPen(QColor('#676767'))
    painter.setFont(QFont('Segoe UI', 10))
    painter.drawText(QRectF(24, 540, 280, 32), Qt.AlignCenter, 'WINDOWS DESKTOP')
    painter.end()
    assert sidebar.save(str(destination / 'wizard.png'), 'PNG')
    small = QImage(128, 128, QImage.Format_ARGB32)
    small.fill(Qt.transparent)
    painter = QPainter(small)
    painter.drawImage(QRectF(8, 8, 112, 112), icon_image(128, transparent_tile=True))
    painter.end()
    assert small.save(str(destination / 'wizard-small.png'), 'PNG')
    print('Generated monochrome Windows icon and installer artwork')


if __name__ == '__main__':
    main()
