from pathlib import Path
from PIL import Image, ImageDraw

def make_brand(root):
    root=Path(root); root.mkdir(parents=True,exist_ok=True)
    im=Image.new('RGBA',(512,512)); d=ImageDraw.Draw(im)
    d.rounded_rectangle((12,12,500,500),radius=110,fill='#101827',outline='#38d9bc',width=12)
    d.polygon([(112,92),(328,92),(403,168),(403,418),(112,418)],fill='#1c283b',outline='#a5b6cf',width=9)
    d.polygon([(328,92),(328,168),(403,168)],fill='#38d9bc')
    mark=Image.new('RGBA',(300,300)); m=ImageDraw.Draw(mark)
    m.polygon([(40,55),(260,55),(260,96),(118,215),(260,215),(260,255),(40,255),(40,215),(182,96),(40,96)],fill='#38d9bc')
    mark=mark.rotate(-45,Image.Resampling.BICUBIC,expand=True)
    mark.thumbnail((230,230),Image.Resampling.LANCZOS)
    im.alpha_composite(mark,((512-mark.width)//2,185))
    im.save(root/'logo.png')
    im.save(root/'PDFWorker.ico',sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])

if __name__=='__main__': make_brand(Path(__file__).resolve().parent)
