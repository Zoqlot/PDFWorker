"""Build a portable Windows x64 distribution using a full Python 3.12 installation."""
import hashlib, os, shutil, subprocess, sys, urllib.request, zipfile
from pathlib import Path
from branding import make_brand

ROOT=Path(__file__).resolve().parent
BUILD=ROOT/'build'
DIST=ROOT/'dist'

def main():
    if os.name!='nt' or sys.version_info[:2]!=(3,12):
        raise SystemExit('Build on Windows with full 64-bit Python 3.12, including Tcl/Tk.')
    import struct
    if struct.calcsize('P')!=8: raise SystemExit('Use 64-bit Python.')
    if BUILD.exists(): raise SystemExit('The build folder already exists. Move it aside before building.')
    out=BUILD/'PDFWorker'; runtime=out/'runtime'; runtime.mkdir(parents=True)
    base=Path(sys.base_prefix)
    for name in ['python.exe','pythonw.exe','python3.dll','python312.dll','vcruntime140.dll','vcruntime140_1.dll','LICENSE.txt']:
        if (base/name).exists(): shutil.copy2(base/name,runtime/name)
    for name in ['DLLs','Lib','tcl']:
        shutil.copytree(base/name,runtime/name,ignore=shutil.ignore_patterns('site-packages','__pycache__','*.pyc','test','tests'))
    site=runtime/'Lib'/'site-packages'; site.mkdir()
    subprocess.run([sys.executable,'-m','pip','install','--no-compile','--target',str(site),'-r',str(ROOT/'requirements.txt')],check=True)
    for name in ['app.py','studio_ui.py','split_tools.py','organizer.py','README.md','LICENSE','Start PDFWorker.cmd','Install Shortcuts.cmd']:
        shutil.copy2(ROOT/name,out/name)
    make_brand(out)
    tess=out/'tessdata'; tess.mkdir()
    url='https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/eng.traineddata'
    data=urllib.request.urlopen(url,timeout=90).read()
    if hashlib.sha256(data).hexdigest()!='7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2':
        raise ValueError('Unexpected English OCR model checksum.')
    (tess/'eng.traineddata').write_bytes(data)
    subprocess.run([str(runtime/'python.exe'),'-B','-c','import tkinter,pymupdf,PIL,imageio_ffmpeg,docx,openpyxl,pptx,reportlab; print("Runtime OK")'],check=True)
    DIST.mkdir(exist_ok=True)
    with zipfile.ZipFile(DIST/'PDFWorker-Windows-x64.zip','w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for p in out.rglob('*'):
            if p.is_file(): z.write(p,p.relative_to(BUILD))
    print('Built',DIST/'PDFWorker-Windows-x64.zip')

if __name__=='__main__': main()
