#!/usr/bin/env python3
"""Print the six companion booklets in reading order, at the Air & Fir trim size."""
import argparse
import json
import tempfile
from io import BytesIO
from pathlib import Path

from PIL import Image
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas


ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / 'data/print-manuals'
WIDTH, HEIGHT = 88 * mm, 112 * mm
MARGIN = 17
COLUMN = WIDTH - 2 * MARGIN
PAPER, BLACK, RULE = '#faf6ec', '#191b19', '#c4bdab'
FONTS = {'Masthead': 'UnifrakturCook-Bold', 'Headline': 'PlayfairDisplay-ExtraBold',
         'Body': 'SourceSerif4-Regular', 'Caption': 'SourceSerif4-Italic', 'Label': 'LibreFranklin-Bold'}
PROCESS_INKS = ['#00aeef', '#ec008c', '#ffe600', BLACK]


class Manual:
    def __init__(self, manuscript, game, output):
        self.data = manuscript
        self.title = game['title']
        self.section = 'Special Features' if game.get('line') == 'special' else 'Games Desk'
        self.url = f'https://gastevens.github.io/the-color-pages/manuals/{game["slug"]}/'
        self.ink = manuscript['ink']
        self.canvas = Canvas(str(output), pagesize=(WIDTH, HEIGHT), pageCompression=1, invariant=1)
        self.canvas.setTitle(f'{self.title} — Instruction Manual')
        self.canvas.setAuthor('The Color Pages')
        self.canvas.setCreator('The Color Pages')
        self.canvas.setSubject(manuscript['subtitle'])

    def rect(self, x, top, width, height, color):
        self.canvas.setFillColor(HexColor(color))
        self.canvas.rect(x, HEIGHT - top - height, width, height, stroke=0, fill=1)

    def text(self, x, top, value, font='Body', size=9.4, color=BLACK, right=False):
        self.canvas.setFillColor(HexColor(color))
        self.canvas.setFont(font, size)
        draw = self.canvas.drawRightString if right else self.canvas.drawString
        draw(x, HEIGHT - top - size * .82, value)

    def headline(self, value, top, size):
        width = pdfmetrics.stringWidth(value, 'Headline', size)
        size = min(size, size * COLUMN / width)
        self.text(MARGIN, top, value, 'Headline', size)

    def paragraph(self, value, x, y, width, font='Body', size=9.4, leading=11.6, color=BLACK):
        for line in simpleSplit(value, font, size, width):
            self.text(x, y, line, font, size, color)
            y += leading
        return y

    def rule(self, y, color=RULE, weight=.6):
        self.rect(MARGIN, y, COLUMN, weight, color)

    def bookmark(self, number, label):
        key = f'page-{number}'
        self.canvas.bookmarkPage(key)
        self.canvas.addOutlineEntry(label, key)

    def cover(self):
        self.bookmark(1, self.title)
        self.rect(0, 0, WIDTH, HEIGHT, PAPER)
        self.text(MARGIN, 13, 'The Color Pages', 'Masthead', 27)
        self.text(MARGIN, 48, self.section.upper(), 'Label', 7.3, self.ink)
        self.text(WIDTH - MARGIN, 48, f'PAGE {self.data["folio"]}', 'Label', 7.3, self.ink, right=True)
        swatches = [*PROCESS_INKS, '#f7941d', self.ink]
        for index, color in enumerate(swatches):
            self.rect(MARGIN + index * COLUMN / len(swatches), 61, COLUMN / len(swatches), 2.2, color)
        self.headline(self.title, 72, 39)
        subtitle = self.data['subtitle']
        subtitle_size = min(12.3, 12.3 * COLUMN / pdfmetrics.stringWidth(subtitle, 'Caption', 12.3))
        self.text(MARGIN, 115, subtitle, 'Caption', subtitle_size)
        top, bottom = 138, 302
        cover = ROOT / self.data['cover']
        with Image.open(cover) as art:
            scale = max(WIDTH / art.width, (bottom - top) / art.height)
            w, h = art.width * scale, art.height * scale
            self.canvas.saveState()
            crop = self.canvas.beginPath()
            crop.rect(0, HEIGHT - bottom, WIDTH, bottom - top)
            self.canvas.clipPath(crop, stroke=0, fill=0)
            if art.format == 'JPEG':
                picture = str(cover)  # Keep the original print plate's compressed JPEG stream.
            else:
                art.thumbnail((1250, 1250), Image.Resampling.LANCZOS)
                encoded = BytesIO()
                art.convert('RGB').save(encoded, 'JPEG', quality=95, subsampling=0)
                encoded.seek(0)
                picture = ImageReader(encoded)
            self.canvas.drawImage(picture, (WIDTH - w) / 2, HEIGHT - (top + bottom + h) / 2, w, h)
            self.canvas.restoreState()
        self.rect(0, bottom, WIDTH, HEIGHT - bottom, self.ink)
        self.text(MARGIN, 305, 'INSTRUCTION MANUAL', 'Label', 7.4, '#ffffff')
        self.text(WIDTH - MARGIN, 305, 'GAME BOY COLOR', 'Label', 7.4, '#ffffff', right=True)
        self.canvas.showPage()

    def frame(self, number, title):
        self.bookmark(number, title)
        self.rect(0, 0, WIDTH, HEIGHT, PAPER)
        self.text(MARGIN, 14, 'THE COLOR PAGES', 'Label', 7.3, self.ink)
        self.text(WIDTH - MARGIN, 14, self.section.upper(), 'Label', 7.3, self.ink, right=True)
        self.rule(26, self.ink, 1.3)
        self.headline(title, 36, 20)
        self.rule(HEIGHT - 23)
        self.text(MARGIN, HEIGHT - 18, self.title.upper() + '  /  INSTRUCTION MANUAL', 'Label', 6.4, self.ink)
        self.text(WIDTH - MARGIN, HEIGHT - 18, f'{number} / 8', 'Label', 7.1, self.ink, right=True)

    def rows(self, y, entries, left, spacing=3):
        for label, body in entries:
            self.rule(y)
            label_end = self.paragraph(label, MARGIN, y + 5, left - 7, 'Label', 8, 10, self.ink)
            body_end = self.paragraph(body, MARGIN + left, y + 4, COLUMN - left, size=9.15, leading=10.9)
            y = max(label_end, body_end) + spacing
        return y

    def chapter(self, number, page):
        self.frame(number, page['title'])
        top = 67
        plate_width = 111
        with Image.open(ROOT / page['image']) as original:
            width, height = original.size
            plate_height = plate_width * height / width
            # Integer enlargement keeps the cartridge's pixel edges crisp in PDF readers and in print.
            still = original.convert('RGB').resize((width * 2, height * 2), Image.Resampling.NEAREST)
            self.canvas.drawImage(ImageReader(still), MARGIN, HEIGHT - top - plate_height, plate_width, plate_height)
        x = MARGIN + plate_width + 10
        caption_width = WIDTH - MARGIN - x
        y = self.paragraph(page['kicker'].upper(), x, top + 2, caption_width, 'Label', 7.3, 9.3, self.ink)
        y = self.paragraph(page['intro'], x, y + 4, caption_width, 'Body', 9.3, 10.9)
        y = self.paragraph(page['caption'], x, y + 5, caption_width, 'Caption', 8.8, 10.3)
        y = self.rows(max(top + plate_height, y) + 8, page['rows'], left=48)
        if page.get('note'):
            y = self.paragraph(page['note'], MARGIN, y + 3, COLUMN, 'Caption', 9, 10.5)
        self.finish(y)

    def reference(self):
        self.frame(8, self.data['reference_title'])
        y = self.rows(65, self.data['reference'], left=44, spacing=3)
        qr_top = HEIGHT - 82
        if y > qr_top - 6:
            raise ValueError(f'{self.title}: reference text touches QR block ({y:.1f} pt)')
        self.rule(qr_top)
        size = 48
        code = QrCodeWidget(self.url, barWidth=size, barHeight=size, barBorder=4, barFillColor=HexColor(BLACK))
        mark = Drawing(size, size)
        mark.add(code)
        renderPDF.draw(mark, self.canvas, MARGIN, HEIGHT - qr_top - size - 4)
        self.text(MARGIN + size + 8, qr_top + 12, 'READ THE MANUAL ONLINE', 'Label', 7.3, self.ink)
        self.text(MARGIN + size + 8, qr_top + 28, 'The Color Pages · ' + self.data['folio'], 'Caption', 9.8)
        self.canvas.linkURL(self.url, (MARGIN, HEIGHT - qr_top - size - 4, WIDTH - MARGIN, HEIGHT - qr_top), thickness=0)
        self.finish(qr_top + size + 4)

    def finish(self, end):
        if end > HEIGHT - 27:
            raise ValueError(f'{self.title}, page {self.canvas.getPageNumber()} overlaps footer ({end:.1f} pt)')
        self.canvas.showPage()

    def render(self):
        if len(self.data['pages']) != 6:
            raise ValueError(f'{self.title} requires six chapters')
        self.cover()
        for number, page in enumerate(self.data['pages'], start=2):
            self.chapter(number, page)
        self.reference()
        self.canvas.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fonts', type=Path, required=True, help='Color Pages box-art kit production/fonts')
    parser.add_argument('slugs', nargs='*', help='Defaults to every manuscript in data/print-manuals')
    args = parser.parse_args()
    for name, file in FONTS.items():
        pdfmetrics.registerFont(TTFont(name, str(args.fonts / (file + '.ttf'))))
    games = {g['slug']: g for g in json.loads((ROOT / 'data/games.json').read_text())['games']}
    for slug in args.slugs or sorted(path.stem for path in SOURCES.glob('*.json')):
        manuscript = json.loads((SOURCES / (slug + '.json')).read_text())
        game = games[slug]
        if manuscript['title'] != game['title'] or manuscript['folio'] != 'M' + game['page'][1:]:
            raise ValueError(f'Catalog entry and print manuscript disagree for {slug}')
        output = ROOT / game['manual_pdf']
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output.parent) as temp:
            proof = Path(temp) / 'proof.pdf'
            Manual(manuscript, game, proof).render()
            proof.replace(output)
        print(output.relative_to(ROOT))


if __name__ == '__main__':
    main()
