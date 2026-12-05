"""Typeset the Air & Fir box insert with ReportLab, Pillow and the house print fonts.

Run with --fonts pointing to the fonts directory in the Color Pages box-art kit.
Pages are in reading order. Print at 100% for the 88 × 112 mm finished page.
"""
import argparse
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


WIDTH, HEIGHT = 88 * mm, 112 * mm
MARGIN = 17
COLUMN = WIDTH - 2 * MARGIN
PAPER, INK, PINE, HAIR = '#faf6ec', '#191b19', '#244d41', '#c4bdab'
WEB = 'https://gastevens.github.io/the-color-pages/manuals/air-and-fir/'
FONTS = {'mast': 'UnifrakturCook-Bold', 'head': 'PlayfairDisplay-ExtraBold',
         'text': 'SourceSerif4-Regular', 'italic': 'SourceSerif4-Italic',
         'sans': 'LibreFranklin-Bold'}


class Book:
    def __init__(self, root, fonts, output):
        for name, filename in FONTS.items():
            pdfmetrics.registerFont(TTFont(name, str(fonts / (filename + '.ttf'))))
        self.assets = root / 'assets/air-and-fir'
        self.art = root / 'artwork/air-and-fir'
        self.pdf = Canvas(str(output), pagesize=(WIDTH, HEIGHT), pageCompression=1, invariant=1)
        self.pdf.setTitle('Air & Fir — Instruction Manual')
        self.pdf.setAuthor('The Color Pages')
        self.pdf.setSubject('A winter motor tour for Game Boy Color')

    def word(self, x, top, string, font='text', size=9.5, color=INK, right=False):
        c = self.pdf
        c.setFillColor(HexColor(color)); c.setFont(font, size)
        draw = c.drawRightString if right else c.drawString
        draw(x, HEIGHT - top - size * .82, string)

    def para(self, string, x, y, width, font='text', size=9.6, lead=12.3, color=INK):
        for line in simpleSplit(string, font, size, width):
            self.word(x, y, line, font, size, color)
            y += lead
        return y

    def rect(self, x, y, width, height, color):
        self.pdf.setFillColor(HexColor(color))
        self.pdf.rect(x, HEIGHT-y-height, width, height, stroke=0, fill=1)

    def rule(self, y, color=HAIR, weight=.6):
        self.rect(MARGIN, y, COLUMN, weight, color)

    def label(self, x, y, string):
        self.word(x, y, string.upper(), 'sans', 7.3, PINE)

    def image(self, path, x, top, width, *, pixels=False):
        with Image.open(path) as source:
            image = source.convert('RGB')
            height = width * image.height / image.width
            if pixels:
                image = image.resize((image.width*4, image.height*4), Image.Resampling.NEAREST)
            else:
                image.thumbnail((1050, 1050), Image.Resampling.LANCZOS)
            self.pdf.drawImage(ImageReader(image), x, HEIGHT-top-height, width=width, height=height)
        return top+height

    def frame(self, number, chapter):
        self.rect(0, 0, WIDTH, HEIGHT, PAPER)
        self.pdf.bookmarkPage(f'page{number}')
        self.pdf.addOutlineEntry(chapter, f'page{number}', level=0)
        self.label(MARGIN, 14, 'THE COLOR PAGES')
        self.word(WIDTH-MARGIN, 14, 'SPECIAL FEATURES', 'sans', 7.3, PINE, right=True)
        self.rule(26, PINE, 1.3)
        self.rule(HEIGHT-23)
        self.word(MARGIN, HEIGHT-18, 'AIR & FIR  /  INSTRUCTION MANUAL', 'sans', 6.4, PINE)
        self.word(WIDTH-MARGIN, HEIGHT-18, f'{number} / 8', 'sans', 7.1, PINE, right=True)
        self.word(MARGIN, 36, chapter, 'head', 20)

    def captioned_plate(self, screenshot, y, title, caption, width=124):
        path = self.assets / screenshot
        bottom = self.image(path, MARGIN, y, width, pixels=True)
        x = MARGIN+width+10
        self.label(x, y+1, title)
        end = self.para(caption, x, y+14, COLUMN-width-10, font='italic', size=9.3, lead=11.5)
        return max(bottom, end) + 8

    def items(self, y, rows, left):
        for key, value in rows:
            self.rule(y)
            self.word(MARGIN, y+5, key, 'sans', 8.2, PINE)
            bottom = self.para(value, MARGIN+left, y+4, COLUMN-left, size=9.25, lead=11.4)
            y = bottom+2.8
        return y

    def end(self, bottom=0):
        if bottom > HEIGHT-28:
            raise ValueError(f'Body overlaps footer at {bottom:.1f} on page {self.pdf.getPageNumber()}')
        self.pdf.showPage()

    def cover(self):
        self.rect(0, 0, WIDTH, HEIGHT, PAPER)
        self.pdf.bookmarkPage('page1'); self.pdf.addOutlineEntry('Air & Fir', 'page1', level=0)
        self.word(MARGIN, 13, 'The Color Pages', 'mast', 27)
        self.label(MARGIN, 48, 'SPECIAL FEATURES')
        self.word(WIDTH-MARGIN, 48, 'HUDSON VALLEY', 'sans', 7.3, PINE, right=True)
        inks = ['#00aeef', '#ec008c', '#f2cd00', INK, '#f7941d', PINE]
        for i, ink in enumerate(inks):
            self.rect(MARGIN+i*COLUMN/len(inks), 61, COLUMN/len(inks), 2.2, ink)
        self.word(MARGIN, 72, 'Air & Fir', 'head', 39)
        self.word(MARGIN, 116, 'An air-cooled Christmas.', 'italic', 13)
        self.image(self.art/'illustration.png', 0, 138, WIDTH)
        self.rect(0, 302, WIDTH, HEIGHT-302, PINE)
        self.word(MARGIN, 305, 'INSTRUCTION MANUAL', 'sans', 7.4, '#ffffff')
        self.word(WIDTH-MARGIN, 305, 'GAME BOY COLOR', 'sans', 7.4, '#ffffff', right=True)
        self.end()

    def start(self):
        self.frame(2, 'Before you leave')
        y = self.para('Leave the city at 09:00. Bring a tree back to the brownstone before the light goes at 16:20.', MARGIN, 66, COLUMN)
        y = self.captioned_plate('manual/route.png', y+8, 'ROUTE CARD', 'Press Start for the itinerary, then A to leave the city. B takes you back to the cover.', width=105)
        y = self.items(y, [('A', 'Hold for gas. Release to coast.'), ('Left / Right', 'Steer. Tap to trim your line.'), ('Down', 'Brake before a tight bend.'), ('Start', 'Pause the clock. Press again to drive.')], 61)
        self.end(y)

    def notes(self):
        self.frame(3, 'Read the road')
        y = self.captioned_plate('manual/drive.png', 68, 'NORTHBOUND', 'R39 comes before R44. Both are right-hand bends. The numbers are suggested entry speeds in mph.', width=122)
        y = self.para('Read the notes from left to right. When ! appears before the first note, check your speed. Brake if you are above the number, then ease back onto the gas as the road opens.', MARGIN, y, COLUMN)
        y = self.para('Hold a direction for more steering. Lift off if the car runs wide. In deep snow, steer gently back to the pavement with enough gas to pull clear.', MARGIN, y+5, COLUMN)
        self.end(y)

    def farm(self):
        self.frame(4, 'At the tree farm')
        y = self.captioned_plate('manual/farm.png', 67, 'THE NURSERY', 'At 11:50 all four rows are open. Use Left or Right to browse. Press A to load your choice and start home.', width=109)
        y = self.items(y,[('Balsam fir', '5 ft · Compact and easy to carry.'), ('Fraser fir', '7 ft · Upswept. Allow for slower corner entries.'), ('Douglas-fir', '6 ft · Soft crown. Lighter than the Fraser.'), ('Blue spruce', '8 ft · Broad crown. The heaviest load.')], 68)
        self.end(y)

    def return_leg(self):
        self.frame(5, 'Back downriver')
        y = self.captioned_plate('screen.png', 67, 'SOUTHBOUND', 'FIR LEANS L. The crown swings left as the coupe approaches a right bend. Ease off the gas and let the steering unwind.', width=123)
        y = self.para('The bends and frost heaves come in reverse order on the way home. Follow the speed notes for this load. A blue spruce calls for slower entries than a compact balsam.', MARGIN, y, COLUMN)
        y = self.para('A brief lean can settle by itself. If the crown keeps swinging, ease off before the binding slips. A hard tug can leave a lasting mark on the crown.', MARGIN, y+4, COLUMN)
        self.end(y)

    def tend(self):
        self.frame(6, 'Tend the binding')
        y = self.para('FIR ASKEW means the trunk has shifted. B: TEND FIR warns of a bigger slip.', MARGIN, 67, COLUMN)
        y = self.captioned_plate('manual/recovered.png', y+8, 'ON A STRAIGHT', 'At 38 mph the dashboard reads FIR ALIGNED. The next left calls for 31 mph.', width=102)
        y = self.items(y, [('1   Ease off', 'Slow down on a straight. Let the crown settle.'), ('2   Hold B', 'At 38 mph or slower, B draws the trunk back toward center.'), ('3   Set off', 'Release B as the load lines up, then feed in the gas.')], 58)
        self.end(y)

    def portrait(self):
        self.frame(7, 'The home portrait')
        y = self.captioned_plate('manual/finish.png', 67, 'AT THE DOOR', 'A blue spruce returns at 15:19. The editor gives it a full page.', width=120)
        y = self.para('The editor judges the shape of the crown and how straight the trunk sits. A sound, centered tree earns “Run it full page.” A rougher ride may earn a cropped photograph.', MARGIN, y, COLUMN)
        y = self.para('Too much damage ends the tour with an empty rack. At 16:20 the photographer loses the light. Press Start for a fresh route card.', MARGIN, y+7, COLUMN)
        self.end(y)

    def reference(self):
        self.frame(8, 'Glovebox card')
        self.label(MARGIN, 67, 'NURSERY ARRIVAL')
        y = self.para('Arrival time fixes your choice of rows. The clock keeps running while you browse.', MARGIN, 80, COLUMN)
        y = self.items(y+3, [('By 12:04', 'All four trees'), ('12:05–12:34', 'Balsam, Fraser, Douglas-fir'), ('12:35–13:04', 'Balsam or Fraser'), ('From 13:05', 'Balsam only')], 70)
        self.label(MARGIN, y+7, 'KEYBOARD')
        y = self.para('Arrows steer or brake. Z = A, X = B, Enter = Start. Shift = Select, which toggles sound.', MARGIN, y+20, COLUMN)
        y += 4
        self.rule(y)
        qr = QrCodeWidget(WEB, barWidth=48, barHeight=48, barBorder=4, barFillColor=HexColor(PINE))
        drawing = Drawing(48,48); drawing.add(qr)
        renderPDF.draw(drawing, self.pdf, MARGIN, HEIGHT-y-51)
        self.label(MARGIN+56, y+9, 'READ THE MANUAL ONLINE')
        self.word(MARGIN+56, y+23, 'The Color Pages · Air & Fir', 'italic', 10)
        self.pdf.linkURL(WEB, (MARGIN,HEIGHT-y-51,WIDTH-MARGIN,HEIGHT-y), relative=0, thickness=0)
        self.end(y+51)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fonts', type=Path, required=True, help='Color Pages print font folder')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    output = root / 'assets/air-and-fir/manual/air-and-fir-manual.pdf'
    book = Book(root, args.fonts, output)
    for page in (book.cover, book.start, book.notes, book.farm, book.return_leg, book.tend, book.portrait, book.reference):
        page()
    book.pdf.save()


if __name__ == '__main__':
    main()
