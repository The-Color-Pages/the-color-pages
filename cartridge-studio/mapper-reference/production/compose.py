"""Typeset the reference atlas and its single-sheet index from the rendered PCBs."""
import argparse
import io
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEFAULT_FONTS = ROOT.parents[2] / "codex-modretro-crossword/the-color-pages-box-art/production/fonts"
PAPER, INK, SOFT, RULE = "#f8f4e9", "#24211e", "#5e584f", "#b2a999"
SERIES = {"Memory banking":"#006381", "Expanded hardware":"#9e2465", "Multi-game boards":"#4c6538",
          "Hudson hardware":"#4e448e", "Development hardware":"#a54623",
          "Discrete logic":"#695040", "Direct mapping":"#695040"}
FONT_FILES = {"Display":"PlayfairDisplay-Black.ttf", "Mast":"UnifrakturCook-Bold.ttf",
              "Text":"SourceSerif4-Regular.ttf", "Italic":"SourceSerif4-Italic.ttf",
              "Label":"LibreFranklin-Bold.ttf"}
CMYK = ["#06a4d5","#c62071","#d6a700","#24211e", "#db5835"]


def load_fonts(folder):
    for name, filename in FONT_FILES.items():
        pdfmetrics.registerFont(TTFont(name, str(folder / filename)))


def crop_board(path):
    with Image.open(path) as original:
        im = original.convert("RGBA")
    extent = im.getchannel("A").getbbox()
    if not extent:
        raise ValueError(f"Empty board render: {path}")
    return im.crop(extent)


def on_paper(im):
    background = Image.new("RGBA", im.size, PAPER)
    background.alpha_composite(im)
    return background.convert("RGB")


def jpeg_reader(im, maximum):
    im = on_paper(im)
    im.thumbnail((maximum, maximum * 2), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=94, subsampling=0)
    buf.seek(0)
    return ImageReader(buf)


def masthead_image(draw, x, y, font):
    chunks = [("The ",INK), *zip("Color",CMYK), (" Pages",INK)]
    for word, color in chunks:
        draw.text((x,y),word,font=font,fill=color,anchor="ls")
        x += draw.textlength(word,font=font)


def build_gallery(entries, source, fonts, output):
    w,h = 2200,1512
    im=Image.new("RGB",(w,h),PAPER)
    d=ImageDraw.Draw(im)
    def font(name,px):
        return ImageFont.truetype(str(fonts/FONT_FILES[name]),px)
    masthead_image(d,62,79,font("Mast",53))
    d.text((w-62,74),"HARDWARE DESK   /   GB · GBC",font=font("Label",20),fill=SOFT,anchor="rs")
    d.line((62,100,w-62,100),fill=INK,width=3)
    d.text((61,178),"Cartridge board atlas",font=font("Display",71),fill=INK,anchor="ls")
    d.text((w-62,174),"Fifteen Game Boy cartridge assemblies",font=font("Italic",31),fill=SOFT,anchor="rs")
    left,top,cell_w,cell_h=63,212,(w-126)/5,407
    for i,e in enumerate(entries):
        col,row=i%5,i//5
        x,y=round(left+col*cell_w),top+row*cell_h
        board=crop_board(source/f"{e['slug']}.png")
        board.thumbnail((round(cell_w)-55,300),Image.Resampling.LANCZOS)
        bx=int(x+(cell_w-board.width)/2)
        by=y+int((300-board.height)/2)+3
        im.paste(board,(bx,by),board)
        d.text((x+round(cell_w/2),y+345),e['title'],fill=INK,font=font("Display",34),anchor="ms")
        d.text((x+round(cell_w/2),y+377),e['series'],fill=SERIES[e['series']],font=font("Label",19),anchor="ms")
        if col<4:d.line((round(x+cell_w),y+6,round(x+cell_w),y+379),fill=RULE,width=1)
        if row<2:d.line((x+14,y+393,round(x+cell_w)-14,y+393),fill=RULE,width=1)
    d.line((62,1445,w-62,1445),fill=INK,width=2)
    d.text((62,1484),"Component-side views · Contacts at the lower edge",font=font("Text",23),fill=SOFT,anchor="ls")
    d.text((w-62,1484),"Illustrative layouts",font=font("Italic",23),fill=SOFT,anchor="rs")
    im.save(output,quality=93,subsampling=0,optimize=True)


PW,PH=612,792

def write(c,x,y,value,face="Text",size=11,ink=INK,align="left"):
    c.setFillColor(HexColor(ink)); c.setFont(face,size)
    draw={"right":c.drawRightString,"center":c.drawCentredString,"left":c.drawString}[align]
    draw(x,PH-y,value)


def line(c,x1,y,x2,width=.5,ink=RULE):
    c.setStrokeColor(HexColor(ink)); c.setLineWidth(width); c.line(x1,PH-y,x2,PH-y)


def pdf_head(c):
    c.setFillColor(HexColor(PAPER));c.rect(0,0,PW,PH,fill=1,stroke=0)
    x=37
    for word,ink in [("The ",INK),*zip("Color",CMYK),(" Pages",INK)]:
        write(c,x,51,word,"Mast",25,ink);x+=pdfmetrics.stringWidth(word,"Mast",25)
    write(c,PW-37,48,"HARDWARE DESK   /   GB · GBC","Label",8,SOFT,"right")
    line(c,37,64,PW-37,1,INK)


def paragraph(c,x,y,width,value,face="Text",size=11,leading=15,ink=INK):
    lines=simpleSplit(value,face,size,width)
    for row in lines:
        write(c,x,y,row,face,size,ink)
        y+=leading
    return y


def place(c,im,x,y,w,h,maxpixels=720):
    scale=min(w/im.width,h/im.height)
    iw,ih=im.width*scale,im.height*scale
    c.drawImage(jpeg_reader(im,maxpixels),x+(w-iw)/2,PH-y-h+(h-ih)/2,iw,ih)


def link(c,x,y,label,url):
    write(c,x,y,label,"Label",8.1,SOFT)
    end=x+pdfmetrics.stringWidth(label,"Label",8.1)
    line(c,x,y+1.7,end,.45,SOFT)
    c.linkURL(url,(x,PH-y-3,end,PH-y+8),relative=0,thickness=0)
    return end+12


def pdf_footer(c,folio):
    line(c,37,746,PW-37,.7,INK)
    write(c,37,764,"THE CARTRIDGE BOARD ATLAS","Label",7,SOFT)
    write(c,PW-37,764,folio,"Label",7,SOFT,"right")
    c.showPage()


def pdf_atlas(entries,source,output):
    c=Canvas(str(output),pagesize=(PW,PH),pageCompression=1)
    c.setTitle("The Color Pages | Cartridge board atlas")
    c.setAuthor("The Color Pages")
    c.setSubject("Fifteen Game Boy and Game Boy Color mapper and cartridge assemblies")
    pdf_head(c)
    write(c,37,113,"Cartridge board atlas","Display",33)
    write(c,37,142,"A field guide to Game Boy cartridge hardware","Italic",17,SOFT)
    y=paragraph(c,37,179,538,"A Game Boy sees a 32 KiB cartridge ROM window. A memory bank controller changes which part of a larger ROM appears there. Some boards also hold save memory, a clock, infrared optics or a tilt sensor.",size=12.4,leading=17)
    for i,slug in enumerate(("mbc1","mbc7","m161")):
        x=37+i*182
        ed=next(e for e in entries if e['slug']==slug)
        place(c,crop_board(source/f"{slug}.png"),x,245,168,168,460)
        write(c,x+84,434,ed["title"],"Display",15,align="center")
        write(c,x+84,450,ed["series"],"Label",7.4,SERIES[ed["series"]],"center")
    line(c,37,475,PW-37,.7,INK)
    write(c,37,507,"Reading the plates","Display",19)
    paragraph(c,37,530,538,"Each board faces component-side out with its connector at the lower edge. Chip labels identify functions. Layouts, copper routing and sizes are illustrative; original cartridges used several board revisions. Capacity figures describe a controller or the named example.",size=11.4,leading=15.8)
    y=paragraph(c,37,604,538,"For a game build, header byte $0147 identifies the cartridge type. Bytes $0148 and $0149 describe ROM and external RAM sizes. The ROM header establishes the interface the program expects; a reproduction board can use a different physical implementation.",size=11.4,leading=15.8)
    link(c,37,y+10,"Pan Docs · cartridge header","https://gbdev.io/pandocs/The_Cartridge_Header.html#0147--cartridge-type")
    link(c,225,y+10,"Pan Docs · memory bank controllers","https://gbdev.io/pandocs/MBCs.html")
    pdf_footer(c,"INTRODUCTION   /   01")
    for group in range(5):
        pdf_head(c)
        write(c,37,98,"Board profiles","Display",23)
        nums=f"PLATES {group*3+1:02d}–{group*3+3:02d}"
        write(c,PW-37,96,nums,"Label",8.5,SOFT,"right")
        line(c,37,113,PW-37,.7,INK)
        for j,e in enumerate(entries[group*3:group*3+3]):
            idx=group*3+j+1; t=124+j*202
            c.bookmarkHorizontalAbsolute(e["slug"],PH-t)
            c.addOutlineEntry(e["title"],e["slug"],level=0,closed=False)
            place(c,crop_board(source/f"{e['slug']}.png"),37,t+2,154,177,600)
            x=207; limit=PW-x-37
            write(c,x,t+13,f"{idx:02d}   /   {e['series'].upper()}","Label",8,SERIES[e['series']])
            write(c,x,t+45,e['title'],"Display",25)
            y=paragraph(c,x,t+65,limit,e['lead'],"Italic",11.5,15)
            y=paragraph(c,x,y+5,limit,e['body'],size=10.6,leading=14.6)
            y=paragraph(c,x,y+5,limit,e['readout'],"Label",8.7,12,INK)
            lx=x
            for label,url in e['links']:lx=link(c,lx,y+7,label,url)
            if y+9>t+184: raise ValueError(f"Profile text overflow: {e['slug']}")
            if j<2:line(c,37,t+194,PW-37)
        pdf_footer(c,f"{nums}   /   {group+2:02d}")
    pdf_head(c)
    c.bookmarkPage("reverse")
    c.addOutlineEntry("Reverse details","reverse",level=0)
    write(c,37,111,"On the reverse","Display",30)
    paragraph(c,37,138,538,"The HuC-3 sounder and TAMA5 backup cell are shown against the rear face for clarity. Their mounting positions are illustrative.","Italic",12,15,SOFT)
    for idx,(slug,title,label,description,url) in enumerate((
        ("huc3","HuC-3","Sound from the shell",
         "The circular piezo element represents the cartridge speaker. Its position here is illustrative. In the original cartridge assembly the sounder, clock and infrared hardware all work alongside the console.",
         "https://gbdev.io/pandocs/HuC3.html"),
        ("tama5","TAMA5","A cell behind the clock",
         "The original shell carries a CR2016 ×1 marking beside the upper battery door. The model places the cell behind the PCB for display. The mapper, companion microcontroller and clock chip appear on the component side.",
         "https://gbhwdb.gekkio.fi/cartridges/tama5.html"),
    )):
        x=37+idx*282
        place(c,crop_board(source/f"{slug}-rear.png"),x,171,255,324,850)
        line(c,x,516,x+251,.7,INK)
        write(c,x,550,title,"Display",23)
        write(c,x,573,label,"Italic",13,SOFT)
        y=paragraph(c,x,604,250,description,size=11.2,leading=16)
        link(c,x,y+13,"Hardware reference",url)
    pdf_footer(c,"REVERSE DETAILS   /   07")
    c.save()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fonts",type=Path,default=DEFAULT_FONTS)
    p.add_argument("--source",type=Path,default=ROOT/"renders")
    p.add_argument("--output",type=Path,default=ROOT)
    args=p.parse_args()
    entries=json.loads((HERE/"plates.json").read_text())
    load_fonts(args.fonts)
    args.output.mkdir(parents=True,exist_ok=True)
    build_gallery(entries,args.source,args.fonts,args.output/"mapper-atlas.jpg")
    pdf_atlas(entries,args.source,args.output/"mapper-guide.pdf")
