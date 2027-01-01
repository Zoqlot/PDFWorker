from pathlib import Path
from PIL import Image
import shutil

def make_brand(root):
    root=Path(root); root.mkdir(parents=True,exist_ok=True)
    source=Path(__file__).resolve().with_name('brand-logo.png')
    shutil.copy2(source,root/'logo.png')
    with Image.open(source) as im:
        im.save(root/'PDFWorker-Logo.ico',sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])

if __name__=='__main__': make_brand(Path(__file__).resolve().parent)
