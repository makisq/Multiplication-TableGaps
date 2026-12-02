"""Reproduce the two plots. Usage: python3 plot_figures.py OUTPUT_DIRECTORY.

Requires NumPy, Pillow, and ReportLab.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image
from reportlab import __file__ as reportlab_path
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


def compressed_gaps(n):
    present = np.zeros(n * n + 1, dtype=bool)
    for factor in range(1, n + 1):
        present[factor * factor : n * factor + 1 : factor] = True
    gaps = np.diff(np.flatnonzero(present))
    return gaps[np.r_[True, gaps[1:] != gaps[:-1]]]


def iterate(word, height, width, parity=False):
    row = word
    out = np.empty((height, width), dtype=row.dtype)
    binary_time = None
    for depth in range(height):
        out[depth] = row[:width]
        if binary_time is None and np.max(row) <= 1:
            binary_time = depth
        if depth + 1 < height:
            if parity:
                row = row[:-1] ^ row[1:]
            else:
                row = np.abs(np.diff(row))
    return out, binary_time


def level_indicators(height, width):
    length = height + width - 1
    levels = np.zeros((2, length), dtype=np.uint8)
    layer = 1
    while True:
        bridge_position = (layer + 1) ** 2 // 4
        column = (bridge_position - 1) // 2
        if column >= length:
            break
        side = (bridge_position - 1) % 2
        levels[side, column] = 1
        layer += 1
    images = [iterate(row, height, width, parity=True)[0] for row in levels]
    return levels, images


def check_parity_formula(levels, images):
    offsets = np.arange(images[0].shape[0])
    width = images[0].shape[1]
    for level, image in zip(levels, images):
        for depth, row in enumerate(image):
            submasks = offsets[(offsets & depth) == offsets]
            expected = np.bitwise_xor.reduce(
                level[np.arange(width)[:, None] + submasks], axis=1
            )
            if not np.array_equal(row, expected):
                raise ValueError(f"Parity formula failed at depth {depth}")


def heat_panel(pdf, image, x, y, width, height, title, x_ticks, y_ticks, show_y):
    rows, cols = image.height, image.width
    pdf.drawImage(ImageReader(image), x, y, width, height)
    pdf.setStrokeColorRGB(0.13, 0.13, 0.13)
    pdf.setFillColorRGB(0.13, 0.13, 0.13)
    pdf.setLineWidth(0.55)
    pdf.rect(x, y, width, height)
    pdf.setFont("PlotSans-Bold", 11)
    pdf.drawCentredString(x + width / 2, y + height + 9, title)
    pdf.setFont("PlotSans", 9.5)
    for tick in x_ticks:
        xpos = x + (tick + 0.5) * width / cols
        pdf.line(xpos, y, xpos, y - 3)
        pdf.drawCentredString(xpos, y - 14, str(tick))
    for tick in y_ticks:
        ypos = y + height - (tick + 0.5) * height / rows
        pdf.line(x - 3, ypos, x, ypos)
        if show_y:
            pdf.drawRightString(x - 6, ypos - 3, str(tick))
    pdf.setFont("PlotSans", 10)
    pdf.drawCentredString(x + width / 2, y - 28, "Column from the right")
    if show_y:
        pdf.saveState()
        pdf.translate(x - 32, y + height / 2)
        pdf.rotate(90)
        pdf.drawCentredString(0, 0, "Depth t")
        pdf.restoreState()


def palette(values):
    anchors = np.array([
        [0, 0, 4], [22, 11, 57], [66, 10, 104], [106, 23, 110],
        [147, 38, 103], [185, 55, 85], [221, 80, 58], [245, 120, 25],
        [252, 165, 10], [246, 213, 67], [252, 255, 164],
    ])
    scale = np.linspace(0, 3.25, len(anchors))
    channels = [np.interp(values, scale, anchors[:, channel]) for channel in range(3)]
    return np.rint(np.stack(channels, axis=-1)).astype(np.uint8)


def indicator_plot(target):
    levels, images = level_indicators(256, 256)
    check_parity_formula(levels, images)
    pdf = canvas.Canvas(str(target), pagesize=(454, 241), invariant=True)
    for index, (data, name, x) in enumerate(zip(images, ("Type O", "Type E"), (48, 253))):
        image = Image.fromarray(255 * (1 - data))
        ticks = [0, 64, 128, 192, 255]
        heat_panel(pdf, image, x, 35, 182, 182, name, ticks, ticks, index == 0)
    pdf.save()


def colorbar(pdf, x, y, width, height):
    values = np.linspace(3.25, 0, 320)[:, None]
    pdf.drawImage(ImageReader(Image.fromarray(palette(values))), x, y, width, height)
    pdf.setStrokeColorRGB(0.13, 0.13, 0.13)
    pdf.setFillColorRGB(0.13, 0.13, 0.13)
    pdf.setLineWidth(0.55)
    pdf.rect(x, y, width, height)
    pdf.setFont("PlotSans", 9.5)
    for tick in np.arange(0, 3.01, 0.5):
        ypos = y + tick * height / 3.25
        pdf.line(x + width, ypos, x + width + 3, ypos)
        pdf.drawString(x + width + 5, ypos - 3, f"{tick:g}")
    pdf.saveState()
    pdf.translate(x + width + 30, y + height / 2)
    pdf.rotate(90)
    label = pdf.beginText(-24, 0)
    label.setFont("PlotSans", 9.5)
    label.textOut("log")
    label.setFont("PlotSans", 6.5)
    label.setRise(-2)
    label.textOut("10")
    label.setFont("PlotSans", 9.5)
    label.setRise(0)
    label.textOut("(1 + x)")
    pdf.drawText(label)
    pdf.restoreState()


def exact_plot(target):
    n, height, width = 1600, 621, 700
    gaps = compressed_gaps(n)
    types = ("O", "E") if len(gaps) % 2 == 1 else ("E", "O")
    pdf = canvas.Canvas(str(target), pagesize=(454, 222), invariant=True)
    binary_times = []
    for side, (name, kind, x) in enumerate(zip(("A", "B"), types, (48, 223))):
        data, binary_time = iterate(gaps[side::2][::-1].astype(np.int32), height, width)
        binary_times.append(binary_time)
        title = f"List {name} (type {kind})"
        image = Image.fromarray(palette(np.log10(1 + data)))
        heat_panel(pdf, image, x, 35, 161, 163, title,
                   [0, 200, 400, 600], list(range(0, 601, 100)), side == 0)
        line_y = 35 + 163 * (1 - (binary_time + 0.5) / height)
        pdf.saveState()
        pdf.setStrokeColorRGB(0.87, 0.92, 0.98)
        pdf.setLineWidth(0.65)
        pdf.setDash(2.2, 1.65)
        pdf.line(x + 1, line_y, x + 160, line_y)
        pdf.restoreState()
    colorbar(pdf, 397, 35, 10, 163)
    pdf.save()
    if types != ("E", "O") or binary_times != [556, 533]:
        raise ValueError(f"Unexpected types or binary times: {types}, {binary_times}")
    print(f"N={n}: types {types}; first binary rows {binary_times}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_directory", type=Path)
    target = parser.parse_args().output_directory
    target.mkdir(parents=True, exist_ok=True)
    fonts = Path(reportlab_path).parent / "fonts"
    pdfmetrics.registerFont(TTFont("PlotSans", str(fonts / "Vera.ttf")))
    pdfmetrics.registerFont(TTFont("PlotSans-Bold", str(fonts / "VeraBd.ttf")))
    indicator_plot(target / "level-indicators.pdf")
    exact_plot(target / "exact-rows-1600.pdf")


if __name__ == "__main__":
    main()
