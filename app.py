import os, sys, re, io, subprocess, threading, shutil, tempfile, difflib, html
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import pymupdf as pdf
from PIL import Image, ImageTk

ROOT = Path(__file__).resolve().parent
if (ROOT/'tessdata').is_dir(): os.environ['TESSDATA_PREFIX']=str(ROOT/'tessdata')
BG, PANEL, INK, MUTED, ACC = '#101827', '#1c283b', '#edf3fc', '#a5b6cf', '#38d9bc'
TOOLS = {
 'Pages': ['Merge PDF','Split PDF','Extract pages','Remove pages','Organize pages','Rotate pages','Crop pages'],
 'Edit': ['Add text','Replace text','Add image','Draw shape','Watermark','Page numbers','Sign PDF','Redact area','Fill form','Create text field'],
 'Convert': ['Images to PDF','PDF to JPG','PDF to Word','PDF to Excel','PDF to PowerPoint','Word / Excel / PowerPoint to PDF','HTML to PDF','PDF to Markdown','PDF to PDF/A'],
 'Optimize': ['Compress PDF','Repair PDF','OCR PDF','Scan images to PDF'],
 'Documents': ['Protect PDF','Unlock PDF','Compare PDFs','Summarize PDF','Translate PDF'],
 'Media': ['Compress video','Convert video','Compress images','Convert audio'],
}

def open_pdf(path, password=''):
    d=pdf.open(path)
    if d.needs_pass and not d.authenticate(password):
        d.close(); raise ValueError('A valid password is required.')
    return d

def pages(spec, count):
    out=[]
    for part in spec.split(','):
        nums=part.strip().split('-')
        if len(nums)==1: out.append(int(nums[0])-1)
        elif len(nums)==2:
            a,b=map(int,nums); out.extend(range(a-1,b if b>=a else b-2,1 if b>=a else -1))
        else: raise ValueError('Use page numbers like 1,3,5-8.')
    if not out or min(out)<0 or max(out)>=count: raise ValueError('Page number outside document.')
    return out

def save_doc(doc, dest, **kw):
    doc.save(str(dest), garbage=4, deflate=True, **kw)

def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()

def libreoffice():
    candidates=[shutil.which('soffice'),r'C:\Program Files\LibreOffice\program\soffice.exe',r'C:\Program Files (x86)\LibreOffice\program\soffice.exe']
    return next((str(p) for p in candidates if p and Path(p).exists()),None)

def office_convert(src,dest,archival=False):
    exe=libreoffice()
    if not exe: raise ValueError('LibreOffice is required for this conversion.')
    with tempfile.TemporaryDirectory() as tmp:
        fmt='pdf:draw_pdf_Export:{"SelectPdfVersion":{"type":"long","value":"1"}}' if archival else 'pdf'
        subprocess.run([exe,'-env:UserInstallation='+Path(tmp,'profile').as_uri(),'--headless','--convert-to',fmt,'--outdir',tmp,src],capture_output=True,timeout=180,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        out=Path(tmp,Path(src).stem+'.pdf')
        if archival: out=Path(tmp,Path(src).stem+'.pdf')
        if not out.exists(): raise RuntimeError('LibreOffice could not convert this file.')
        shutil.copyfile(out,dest)

from studio_ui import StudioUI
from split_tools import SplitDialog, split_document
from organizer import PageStudio

class App(StudioUI,tk.Tk):
    def __init__(self):
        super().__init__(); self.title('PDFWorker | Offline Studio'); self.geometry('1200x800'); self.minsize(940,620)
        if (ROOT/'PDFWorker-Logo.ico').exists(): self.iconbitmap(str(ROOT/'PDFWorker-Logo.ico'))
        self.doc=None; self.path=None; self.index=0; self.zoom=1; self.photo=None; self.scale=1; self.mode=''; self.start=None
        self.find_query=''; self.find_position=None
        self.setup_ui(TOOLS)
        self.bind('<Control-f>',lambda e:self.find_text())
        self.bind('<F3>',lambda e:self.find_next())
        if len(sys.argv)>1 and Path(sys.argv[1]).is_file(): self.after(200,lambda:self.load(sys.argv[1]))
        self.protocol('WM_DELETE_WINDOW',self.close)
    def close(self):
        if self.doc: self.doc.close()
        self.destroy()
    def load(self,p):
        try:
            d=pdf.open(p)
            if d.needs_pass:
                pw=simpledialog.askstring('Open PDF','Document password',show='*') or ''
                if not d.authenticate(pw): d.close(); raise ValueError('Incorrect password.')
            if self.doc: self.doc.close()
            self.doc=d; self.path=p; self.index=0; self.zoom=1; self.find_query=''; self.find_position=None
            self.show_viewer(); self.render(); self.status.set(str(p))
        except Exception as e: messagebox.showerror('Open PDF',str(e))
    def open_file(self):
        p=filedialog.askopenfilename(filetypes=[('PDF documents','*.pdf'),('All files','*.*')]);
        if p: self.load(p)
    def render(self):
        self.canvas.delete('all')
        if not self.doc or not len(self.doc):
            self.canvas.create_text(280,170,text='Your offline PDF workspace\n\nOpen a PDF to view it here.\nChoose a tool from the toolbox to get started.',fill=MUTED,font=('Segoe UI',15),justify='center'); return
        p=self.doc[self.index]; self.scale=max(.25,min(3,self.zoom)); pix=p.get_pixmap(matrix=pdf.Matrix(self.scale,self.scale),alpha=False)
        im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples); self.photo=ImageTk.PhotoImage(im)
        self.canvas.create_image(0,0,anchor='nw',image=self.photo); self.canvas.configure(scrollregion=(0,0,pix.width,pix.height)); self.canvas.yview_moveto(0); self.canvas.xview_moveto(0)
        if self.find_query:
            for i,r in enumerate(p.search_for(self.find_query)):
                r=r*p.rotation_matrix
                active=self.find_position==(self.index,i)
                self.canvas.create_rectangle(r.x0*self.scale,r.y0*self.scale,r.x1*self.scale,r.y1*self.scale,
                    outline='#ef8b22' if active else '#d5ad32',width=3 if active else 1)
        self.info.configure(text=f'{self.index+1} / {len(self.doc)}  ·  {self.zoom:.0%}')
    def find_text(self):
        if not self.doc: return
        q=simpledialog.askstring('Find in PDF','Text to find',initialvalue=self.find_query,parent=self)
        if q is None: return
        self.find_query=q.strip(); self.find_position=None
        self.show_viewer()
        if self.find_query: self.find_next()
        else: self.render()
    def find_next(self):
        if not self.doc: return
        if not self.find_query: self.find_text(); return
        start=self.find_position
        for step in range(len(self.doc)+1):
            page=((start[0] if start else self.index)+step)%len(self.doc)
            matches=self.doc[page].search_for(self.find_query)
            offset=(start[1]+1 if start and step==0 else 0)
            if offset<len(matches):
                self.index=page; self.find_position=(page,offset); self.show_viewer(); self.render()
                r=matches[offset]*self.doc[page].rotation_matrix
                height=self.doc[page].rect.height
                self.canvas.yview_moveto(max(0,(r.y0-35)/max(1,height)))
                self.status.set('Match found • F3 for next match'); return
        self.find_position=None; self.render(); self.status.set('No matches found')
    def navigate(self,n):
        if self.doc: self.index=max(0,min(len(self.doc)-1,self.index+n)); self.render()
    def change_zoom(self,n):
        self.zoom=max(.25,min(3,self.zoom+n)); self.render()
    def fit(self):
        if self.doc: self.zoom=max(.25,min(3,(self.canvas.winfo_width()-16)/self.doc[self.index].rect.width)); self.render()
    def save_current(self):
        if not self.doc: return
        p=filedialog.asksaveasfilename(defaultextension='.pdf',initialfile=Path(self.path or 'document.pdf').stem+'_edited.pdf',filetypes=[('PDF','*.pdf')]);
        if p:
            try:
                if self.path and Path(p).resolve()==Path(self.path).resolve(): raise ValueError('Choose a new filename to preserve the original.')
                save_doc(self.doc,p); self.status.set('Saved '+p)
            except Exception as e: messagebox.showerror('Save',str(e))
    def point(self,e): return (self.canvas.canvasx(e.x)/self.scale,self.canvas.canvasy(e.y)/self.scale)
    def press(self,e): self.start=self.point(e)
    def release(self,e):
        if not self.mode or not self.doc or not self.start: return
        a=self.start; b=self.point(e); p=self.doc[self.index]; mode=self.mode; self.mode=''
        try:
            pt=pdf.Point(*a); rect=pdf.Rect(min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1]))
            if mode in ('Add text','Sign PDF'):
                t=simpledialog.askstring(mode,'Enter text or typed signature')
                if t: p.insert_text(pt,t,fontsize=14,color=(.08,.15,.25))
            elif mode=='Redact area' and not rect.is_empty:
                p.add_redact_annot(rect,fill=(0,0,0)); p.apply_redactions()
            elif mode=='Draw shape' and not rect.is_empty: p.draw_rect(rect,color=(0,.5,.45),width=2)
            elif mode=='Add image' and not rect.is_empty:
                f=filedialog.askopenfilename(filetypes=[('Images','*.png *.jpg *.jpeg')]);
                if f: p.insert_image(rect,filename=f)
            elif mode=='Create text field' and not rect.is_empty:
                w=pdf.Widget(); w.field_name='Field_'+str(len(list(p.widgets() or []))+1); w.field_type=pdf.PDF_WIDGET_TYPE_TEXT; w.rect=rect; p.add_widget(w)
            self.render(); self.status.set('Edited current page. Use Save as to keep changes.')
        except Exception as ex: messagebox.showerror(mode,str(ex))
    def tool(self,n):
        if n=='Replace text':
            if not self.doc: self.open_file()
            if not self.doc: return
            old=simpledialog.askstring(n,'Exact text to replace')
            if not old: return
            new=simpledialog.askstring(n,'Replacement text')
            if new is None: return
            count=0
            try:
                for p in self.doc:
                    rects=p.search_for(old)
                    for r in rects: p.add_redact_annot(r,fill=(1,1,1))
                    if rects:
                        p.apply_redactions(images=0)
                        for r in rects:
                            p.insert_text((r.x0,r.y1-2),new,fontsize=max(5,r.height*.72))
                        count+=len(rects)
                self.render(); self.status.set(f'Replaced {count} matches. Use Save as to keep changes.')
            except Exception as e: messagebox.showerror(n,str(e))
            return
        if n in ('Add text','Add image','Draw shape','Sign PDF','Redact area','Create text field'):
            if not self.doc: self.open_file()
            if self.doc:
                self.show_viewer(); self.render(); self.mode=n; self.status.set(n+' • Click a position or drag a rectangle on the page, then Save as.')
            return
        if n=='Fill form':
            if not self.doc: self.open_file()
            if not self.doc: return
            try:
                found=False
                for p in self.doc:
                    for w in p.widgets() or []:
                        found=True; val=simpledialog.askstring(n,w.field_name,initialvalue=str(w.field_value or ''))
                        if val is not None: w.field_value=val; w.update()
                if not found: messagebox.showinfo(n,'No form fields found.')
                self.render(); self.status.set('Form updated. Use Save as to keep changes.')
            except Exception as e: messagebox.showerror(n,str(e))
            return
        multi=n in ('Merge PDF','Images to PDF','Scan images to PDF','Compare PDFs')
        image=n in ('Images to PDF','Scan images to PDF','Compress images')
        media=n in ('Compress video','Convert video','Convert audio')
        office=n=='Word / Excel / PowerPoint to PDF'; htmlin=n=='HTML to PDF'
        types=([('Images','*.jpg *.jpeg *.png *.bmp *.tiff *.webp')] if image else
               [('Media','*.mp4 *.mkv *.mov *.avi *.webm *.m4v *.mp3 *.wav *.aac *.flac *.ogg')] if media else
               [('Office files','*.doc *.docx *.xls *.xlsx *.ppt *.pptx *.odt *.ods *.odp')] if office else
               [('HTML','*.html *.htm')] if htmlin else [('PDF','*.pdf')])
        if multi:
            files=list(filedialog.askopenfilenames(title=n,filetypes=types))
        else:
            p=filedialog.askopenfilename(title=n,filetypes=types); files=[p] if p else []
        if not files: return
        if n=='Compare PDFs' and len(files)!=2: messagebox.showinfo(n,'Select exactly two PDFs.'); return
        if n in ('Merge PDF','Organize pages'):
            studio=PageStudio(self,files)
            if studio.result: self.status.set('Saved arranged PDF • '+studio.result)
            return
        opts={}
        if n=='Split PDF':
            try:
                with pdf.open(files[0]) as source:
                    if source.needs_pass: raise ValueError('Unlock this PDF before splitting it.')
                    count=len(source)
                dialog=SplitDialog(self,Path(files[0]).name,count)
                if dialog.result is None: return
                opts.update(dialog.result)
            except Exception as e: messagebox.showerror(n,str(e)); return
        if n=='Compress PDF':
            level=self.compression_picker(files[0])
            if not level: return
            opts['level']=level
            if level=='Target size':
                default=round(Path(files[0]).stat().st_size/1048576*.1,2) or .1
                target=simpledialog.askfloat(n,'Desired maximum size in MB',initialvalue=default,minvalue=.01)
                if target is None: return
                opts['target_mb']=target
        prompts={
          'Extract pages':('Pages, e.g. 1,3-5','1'), 'Remove pages':('Pages to remove, e.g. 2,4','2'),
          'Organize pages':('Full page order, e.g. 3,1,2','1,2,3'), 'Rotate pages':('Rotation in degrees: 90, 180 or 270','90'),
          'Crop pages':('Crop margins in points: left,top,right,bottom','20,20,20,20'),
          'Watermark':('Watermark text','PDFWorker'), 'Page numbers':('Starting number','1'),
          'Protect PDF':('New document password',''), 'Unlock PDF':('Current document password',''),
          'Repair PDF':('',''), 'Compress video':('Quality (18 high to 35 small)','26'),
          'Convert video':('Output format: mp4, webm, mkv','mp4'), 'Convert audio':('Output format: mp3, wav, aac','mp3'),
          'Compress images':('JPEG quality (1–95)','75'), 'PDF to JPG':('Image resolution DPI','150'),
          'OCR PDF':('Tesseract language code (requires local tessdata)','eng'),
          'Translate PDF':('Target language code (requires installed Argos models)','es'),
        }
        if n in prompts and prompts[n][0]:
            q,default=prompts[n]; v=simpledialog.askstring(n,q,initialvalue=default,show='*' if n in ('Protect PDF','Unlock PDF') else None)
            if v is None: return
            opts['value']=v
        if n=='Rotate pages':
            v=simpledialog.askstring(n,'Pages to rotate, or all','all');
            if v is None: return
            opts['pages']=v
        if n=='Translate PDF':
            v=simpledialog.askstring(n,'Source language code','en')
            if v is None: return
            opts['source']=v
        if n=='PDF to JPG' or n=='Split PDF':
            dest=filedialog.askdirectory(title='Choose output folder');
            if not dest: return
        else:
            ext={'PDF to Word':'.docx','PDF to Excel':'.xlsx','PDF to PowerPoint':'.pptx','PDF to Markdown':'.md','Compare PDFs':'.txt','Summarize PDF':'.txt','Compress images':'.jpg'}.get(n,'.pdf')
            if n in ('Convert video','Convert audio'): ext='.'+opts['value'].lower()
            if n=='Compress video': ext='.mp4'
            dest=filedialog.asksaveasfilename(title=n,defaultextension=ext,initialfile=Path(files[0]).stem+'_output'+ext,filetypes=[(ext[1:].upper(),'*'+ext)])
            if not dest: return
            if any(Path(dest).resolve()==Path(f).resolve() for f in files): messagebox.showerror(n,'Choose a new output filename.'); return
        self.status.set('Processing '+n+'…')
        def run():
            try:
                result=process(n,files,Path(dest),opts)
                output=result or dest
                self.after(0,lambda:self.status.set('Finished '+n+' • '+str(output)))
                detail='Completed.\n'+str(output)
                if n=='Compress PDF':
                    before=Path(files[0]).stat().st_size; after=dest.stat().st_size
                    detail+=f'\n\n{before/1048576:.2f} MB → {after/1048576:.2f} MB\n{(1-after/max(before,1))*100:.1f}% size reduction'
                    if opts.get('level')=='Target size' and after>opts['target_mb']*1048576:
                        detail+='\nThe requested size could not be reached with the available settings.'
                self.after(0,lambda m=detail:messagebox.showinfo(n,m))
            except Exception as e:
                msg=str(e); self.after(0,lambda:self.status.set('Could not finish '+n)); self.after(0,lambda m=msg:messagebox.showerror(n,m))
        threading.Thread(target=run,daemon=True).start()

def process(n,files,dest,opts):
    v=opts.get('value',''); src=files[0]
    if n=='Split PDF': return split_document(src,dest,opts)
    if n in ('Compress video','Convert video','Convert audio'):
        cmd=[ffmpeg(),'-nostdin','-y','-i',src]
        if n=='Compress video':
            q=int(v)
            if not 0<=q<=51: raise ValueError('Quality must be between 0 and 51.')
            cmd+=['-c:v','libx264','-crf',str(q),'-preset','medium','-c:a','aac','-b:a','128k']
        elif n=='Convert video' and v not in ('mp4','webm','mkv'): raise ValueError('Unsupported video format.')
        elif n=='Convert audio':
            if v not in ('mp3','wav','aac'): raise ValueError('Unsupported audio format.')
            cmd+=['-vn']
        r=subprocess.run(cmd+[str(dest)],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if r.returncode: raise RuntimeError(r.stderr.decode(errors='replace')[-2500:])
        return
    if n=='Compress images':
        with Image.open(src) as im: im.convert('RGB').save(dest,'JPEG',quality=max(1,min(95,int(v))),optimize=True)
        return
    if n in ('Images to PDF','Scan images to PDF'):
        d=pdf.open()
        for f in files:
            with Image.open(f) as im:
                buf=io.BytesIO(); im.convert('RGB').save(buf,format='JPEG',quality=95); data=buf.getvalue()
                p=d.new_page(width=im.width*.75,height=im.height*.75); p.insert_image(p.rect,stream=data)
        save_doc(d,dest); d.close(); return
    if n=='HTML to PDF':
        from html.parser import HTMLParser
        class Extract(HTMLParser):
            def __init__(self): super().__init__(); self.parts=[]; self.skip=0
            def handle_starttag(self,t,a):
                if t in ('script','style'): self.skip+=1
                if t in ('p','div','br','h1','h2','h3','li'): self.parts.append('\n')
            def handle_endtag(self,t):
                if t in ('script','style'): self.skip=max(0,self.skip-1)
                if t in ('p','div','li'): self.parts.append('\n')
            def handle_data(self,s):
                if not self.skip: self.parts.append(s)
        h=Extract(); h.feed(Path(src).read_text(encoding='utf-8',errors='replace')); text_pdf(''.join(h.parts),dest); return
    if n=='Word / Excel / PowerPoint to PDF':
        office_convert(src,dest)
        return
    if n=='PDF to PDF/A':
        office_convert(src,dest,archival=True)
        return
    d=open_pdf(src,v if n=='Unlock PDF' else '')
    try:
        if n=='Merge PDF':
            out=pdf.open()
            for f in files:
                with open_pdf(f) as other: out.insert_pdf(other)
            save_doc(out,dest); out.close()
        elif n in ('Extract pages','Organize pages','Remove pages'):
            ids=pages(v,len(d)); ids=([i for i in range(len(d)) if i not in set(ids)] if n=='Remove pages' else ids)
            if not ids: raise ValueError('At least one page must remain.')
            d.select(ids); save_doc(d,dest)
        elif n=='Rotate pages':
            angle=int(v)
            if angle not in (90,180,270): raise ValueError('Use 90, 180 or 270.')
            spec=opts.get('pages','all'); ids=range(len(d)) if spec=='all' else pages(spec,len(d))
            for i in set(ids): d[i].set_rotation((d[i].rotation+angle)%360)
            save_doc(d,dest)
        elif n=='Crop pages':
            l,t,r,b=map(float,v.split(','))
            for p in d:
                rect=p.cropbox; rect=pdf.Rect(rect.x0+l,rect.y0+t,rect.x1-r,rect.y1-b)
                if rect.is_empty: raise ValueError('Crop margins are too large.')
                p.set_cropbox(rect)
            save_doc(d,dest)
        elif n in ('Watermark','Page numbers'):
            for i,p in enumerate(d):
                if n=='Watermark': p.insert_text((p.rect.width*.16,p.rect.height*.5),v,fontsize=32,color=(.3,.5,.5),fill_opacity=.35,overlay=True)
                else: p.insert_text((p.rect.width*.48,p.rect.height-24),str(int(v)+i),fontsize=11)
            save_doc(d,dest)
        elif n=='Compress PDF':
            level=opts.get('level','Strong')
            presets={'High quality':(220,82),'Balanced':(150,65),'Strong':(96,45),'Maximum':(72,28)}
            if level=='Target size':
                target=opts['target_mb']*1048576
                with tempfile.TemporaryDirectory() as tmp:
                    best=None
                    for i,(dpi,quality) in enumerate([(220,82),(150,65),(96,45),(72,28),(56,22),(42,16)]):
                        candidate=Path(tmp)/f'{i}.pdf'
                        with open_pdf(src) as fresh: compress_doc(fresh,candidate,dpi,quality)
                        if best is None or candidate.stat().st_size<best.stat().st_size: best=candidate
                        if candidate.stat().st_size<=target: best=candidate; break
                    shutil.copyfile(best,dest)
            else:
                dpi,quality=presets[level]; compress_doc(d,dest,dpi,quality)
        elif n in ('Repair PDF','Unlock PDF'): save_doc(d,dest,encryption=pdf.PDF_ENCRYPT_NONE)
        elif n=='Protect PDF':
            if not v: raise ValueError('A password is required.')
            save_doc(d,dest,encryption=pdf.PDF_ENCRYPT_AES_256,owner_pw=v,user_pw=v)
        elif n=='PDF to JPG':
            dpi=int(v)
            if not 36<=dpi<=600: raise ValueError('DPI must be 36–600.')
            for i,p in enumerate(d): p.get_pixmap(dpi=dpi).save(str(dest/(Path(src).stem+f'_{i+1}.jpg')))
        elif n=='PDF to Word':
            from docx import Document
            out=Document()
            for i,p in enumerate(d):
                if i: out.add_page_break()
                out.add_paragraph(p.get_text())
            out.save(dest)
        elif n=='PDF to Excel':
            from openpyxl import Workbook
            out=Workbook(); out.remove(out.active)
            for i,p in enumerate(d):
                sh=out.create_sheet(f'Page {i+1}')
                for line in p.get_text().splitlines(): sh.append(re.split(r'\s{2,}|\t',line))
            out.save(dest)
        elif n=='PDF to PowerPoint':
            from pptx import Presentation
            from pptx.util import Inches
            out=Presentation()
            for p in d:
                slide=out.slides.add_slide(out.slide_layouts[6]); data=io.BytesIO(p.get_pixmap().tobytes('png'))
                slide.shapes.add_picture(data,0,0,width=out.slide_width,height=out.slide_height)
            out.save(dest)
        elif n=='PDF to Markdown': dest.write_text('\n\n'.join(p.get_text(sort=True) for p in d),encoding='utf-8')
        elif n=='Compare PDFs':
            with open_pdf(files[1]) as other: b='\n'.join(p.get_text(sort=True) for p in other)
            a='\n'.join(p.get_text(sort=True) for p in d)
            dest.write_text('\n'.join(difflib.unified_diff(a.splitlines(),b.splitlines(),fromfile=Path(src).name,tofile=Path(files[1]).name)) or 'No text differences found.',encoding='utf-8')
        elif n=='Summarize PDF':
            sentences=re.split(r'(?<=[.!?])\s+', ' '.join(p.get_text() for p in d))
            from collections import Counter
            words=Counter(re.findall(r'\b[a-zA-Z]{4,}\b',' '.join(sentences).lower()))
            ranked=sorted(range(len(sentences)),key=lambda i:sum(words[w] for w in re.findall(r'\b[a-zA-Z]{4,}\b',sentences[i].lower()))/max(1,len(sentences[i])**.5),reverse=True)[:10]
            dest.write_text('\n\n'.join(sentences[i] for i in sorted(ranked)),encoding='utf-8')
        elif n=='OCR PDF':
            out=pdf.open()
            for p in d:
                pix=p.get_pixmap(dpi=150); data=pix.pdfocr_tobytes(language=v); one=pdf.open('pdf',data); out.insert_pdf(one); one.close()
            save_doc(out,dest); out.close()
        elif n=='Translate PDF':
            try:
                import argostranslate.translate as tr
                source=simple_language_code(opts.get('source','en')); target=simple_language_code(v)
                translated=tr.translate('\n\n'.join(p.get_text() for p in d),source,target)
                text_pdf(translated,dest)
            except (ImportError,ValueError,RuntimeError) as e:
                raise ValueError('Offline translation needs Argos Translate and an installed language pair in this runtime. '+str(e)) from e
        else: raise ValueError('Tool unavailable.')
    finally: d.close()

def compress_doc(d,dest,dpi,quality):
    d.rewrite_images(dpi_threshold=dpi+1,dpi_target=dpi,quality=quality,lossy=True,lossless=True,bitonal=False)
    d.save(str(dest),garbage=4,deflate=True,deflate_images=True,deflate_fonts=True,clean=True,use_objstms=1,compression_effort=100,encryption=pdf.PDF_ENCRYPT_NONE)

def simple_language_code(code):
    if not re.fullmatch('[a-z]{2,3}',code): raise ValueError('Use a language code such as en or es.')
    return code

def text_pdf(text,dest):
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
    style=getSampleStyleSheet()['BodyText']; story=[]
    for line in text.splitlines():
        if line.strip(): story.append(Paragraph(html.escape(line.strip()),style))
        else: story.append(Spacer(1,8))
    SimpleDocTemplate(str(dest)).build(story)

if __name__=='__main__': App().mainloop()
