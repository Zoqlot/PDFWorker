import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from collections import OrderedDict
import pymupdf as pdf
from PIL import Image, ImageTk

BG='#f1f4fa'; WHITE='#ffffff'; INK='#18243a'; MUTED='#62718a'; BLUE='#405cf5'

class PageStudio(tk.Toplevel):
    def __init__(self,parent,files):
        super().__init__(parent); self.title('Visual page studio'); self.configure(bg=BG)
        self.geometry('1000x720'); self.minsize(680,490); self.transient(parent)
        self.docs={}; self.items=[]; self.selected=set(); self.result=None
        self.cache=OrderedDict(); self.photos=[]; self.pending=None; self.anchor=None; self.drag=None; self.history=[]
        self.tilew=150; self.tileh=192; self.columns=5
        top=tk.Frame(self,bg='#17233e'); top.pack(fill='x')
        tk.Label(top,text='Visual page studio',bg='#17233e',fg=WHITE,font=('Segoe UI',20,'bold')).pack(anchor='w',padx=18,pady=(12,0))
        tk.Label(top,text='Drag pages to reorder. Use Ctrl or Shift to select multiple pages.',bg='#17233e',fg='#c2d2f4',font=('Segoe UI',10)).pack(anchor='w',padx=18,pady=(0,12))
        bar=tk.Frame(self,bg=WHITE); bar.pack(fill='x',pady=(0,5))
        for text,fn in [('Add PDF',self.add_files),('Undo',self.undo),('Select all',self.select_all),('Rotate left',lambda:self.rotate(-90)),('Rotate right',lambda:self.rotate(90)),('Duplicate',self.duplicate),('Delete',self.delete)]:
            ttk.Button(bar,text=text,command=fn).pack(side='left',padx=3,pady=7)
        area=tk.Frame(self,bg=BG); area.pack(fill='both',expand=True)
        self.canvas=tk.Canvas(area,bg=BG,highlightthickness=0)
        self.scroll=ttk.Scrollbar(area,orient='vertical',command=self.canvas.yview); self.scroll.pack(side='right',fill='y')
        self.canvas.pack(fill='both',expand=True)
        self.canvas.configure(yscrollcommand=self.on_scroll)
        self.canvas.bind('<Configure>',lambda e:self.redraw())
        self.canvas.bind('<ButtonPress-1>',self.press); self.canvas.bind('<B1-Motion>',self.motion); self.canvas.bind('<ButtonRelease-1>',self.release)
        self.bind('<MouseWheel>',self.wheel); self.bind('<Delete>',lambda e:self.delete())
        bottom=tk.Frame(self,bg=WHITE); bottom.pack(fill='x')
        self.info=tk.Label(bottom,bg=WHITE,fg=MUTED,font=('Segoe UI',10)); self.info.pack(side='left',padx=14)
        ttk.Button(bottom,text='Save arranged PDF',style='Accent.TButton',command=self.finish).pack(side='right',padx=12,pady=10)
        ttk.Button(bottom,text='Cancel',command=self.close).pack(side='right',padx=4)
        self.protocol('WM_DELETE_WINDOW',self.close)
        for f in files: self.add_file(f)
        self.redraw(); self.grab_set(); self.wait_window()
    def add_file(self,f):
        key=str(Path(f).resolve())
        try:
            if key not in self.docs:
                d=pdf.open(key)
                if d.needs_pass: d.close(); raise ValueError('Unlock this PDF first.')
                self.docs[key]=d
            self.items.extend([(key,i,0) for i in range(len(self.docs[key]))])
        except Exception as e: messagebox.showerror('Add PDF',str(e),parent=self)
    def add_files(self):
        files=filedialog.askopenfilenames(parent=self,filetypes=[('PDF','*.pdf')])
        if files: self.snapshot()
        for f in files: self.add_file(f)
        self.redraw()
    def on_scroll(self,a,b):
        self.scroll.set(a,b)
        if self.pending: self.after_cancel(self.pending)
        self.pending=self.after(40,self.render_visible)
    def wheel(self,e):
        self.canvas.yview_scroll(-int(e.delta/120) or (-1 if e.delta>0 else 1),'units'); return 'break'
    def redraw(self):
        if not hasattr(self,'info'): return
        self.canvas.delete('all'); self.photos=[]
        self.columns=max(1,(self.canvas.winfo_width()-20)//self.tilew)
        rows=(len(self.items)+self.columns-1)//self.columns
        self.canvas.configure(scrollregion=(0,0,self.columns*self.tilew+20,rows*self.tileh+20))
        for i,(key,p,rot) in enumerate(self.items):
            x=10+(i%self.columns)*self.tilew; y=10+(i//self.columns)*self.tileh
            self.canvas.create_rectangle(x+3,y+3,x+self.tilew-5,y+self.tileh-5,
                fill='#e0e7ff' if i in self.selected else WHITE,
                outline=BLUE if i in self.selected else '#d8e1ee',width=2 if i in self.selected else 1,tags=(f'tile{i}',))
            self.canvas.create_text(x+9,y+self.tileh-19,text=f'{i+1}  ·  p{p+1}  {Path(key).stem[:10]}',
                anchor='w',fill=INK,font=('Segoe UI',9),tags=(f'tile{i}',))
        self.info.configure(text=f'{len(self.items)} pages  ·  {len(self.selected)} selected')
        self.render_visible()
    def render_visible(self):
        self.pending=None
        if not hasattr(self,'canvas'): return
        self.canvas.delete('thumb'); self.photos=[]
        top=max(0,self.canvas.canvasy(0)); bottom=self.canvas.canvasy(self.canvas.winfo_height())
        first=max(0,int((top-10)//self.tileh)*self.columns)
        last=min(len(self.items),(int((bottom-10)//self.tileh)+2)*self.columns)
        for i in range(first,last):
            key,p,rot=self.items[i]; ck=(key,p,rot)
            if ck in self.cache: im=self.cache.pop(ck); self.cache[ck]=im
            else:
                page=self.docs[key][p]; rect=page.rect
                scale=min(120/max(1,rect.width),142/max(1,rect.height))
                pix=page.get_pixmap(matrix=pdf.Matrix(scale,scale).prerotate(rot),alpha=False)
                im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
                self.cache[ck]=im
                while len(self.cache)>160: self.cache.popitem(last=False)
            photo=ImageTk.PhotoImage(im); self.photos.append(photo)
            x=10+(i%self.columns)*self.tilew+self.tilew/2; y=10+(i//self.columns)*self.tileh+82
            self.canvas.create_image(x,y,image=photo,tags=('thumb',f'tile{i}'))
    def index_at(self,e):
        x=self.canvas.canvasx(e.x)-10; y=self.canvas.canvasy(e.y)-10
        if x<0 or y<0: return None
        i=int(y//self.tileh)*self.columns+int(x//self.tilew)
        return i if int(x//self.tilew)<self.columns and i<len(self.items) else None
    def press(self,e):
        i=self.index_at(e); self.drag=None
        if i is None: return
        if e.state & 0x0001 and self.anchor is not None:
            self.selected=set(range(min(i,self.anchor),max(i,self.anchor)+1))
        elif e.state & 0x0004:
            if i in self.selected: self.selected.remove(i)
            else: self.selected.add(i)
            self.anchor=i
        else:
            if i not in self.selected: self.selected={i}
            self.anchor=i
        self.drag=(i,e.x,e.y); self.redraw()
    def motion(self,e):
        if not self.drag: return
        if e.y<24: self.canvas.yview_scroll(-1,'units')
        elif e.y>self.canvas.winfo_height()-24: self.canvas.yview_scroll(1,'units')
        self.canvas.delete('drop'); i=self.index_at(e)
        if i is not None:
            x=10+(i%self.columns)*self.tilew; y=10+(i//self.columns)*self.tileh
            self.canvas.create_line(x,y+5,x,y+self.tileh-5,fill=BLUE,width=4,tags='drop')
    def release(self,e):
        self.canvas.delete('drop')
        if not self.drag: return
        _,x,y=self.drag; self.drag=None
        if abs(e.x-x)+abs(e.y-y)<8: return
        self.snapshot()
        target=self.index_at(e)
        if target is None: target=len(self.items)
        chosen=[self.items[i] for i in sorted(self.selected)]
        dest=target-sum(i<target for i in self.selected)
        rest=[v for i,v in enumerate(self.items) if i not in self.selected]
        self.items=rest[:dest]+chosen+rest[dest:]
        self.selected=set(range(dest,dest+len(chosen))); self.redraw()
    def select_all(self): self.selected=set(range(len(self.items))); self.redraw()
    def snapshot(self):
        self.history.append(list(self.items)); self.history=self.history[-50:]
    def undo(self):
        if self.history:
            self.items=self.history.pop(); self.selected=set(); self.anchor=None; self.redraw()
    def rotate(self,angle):
        if self.selected: self.snapshot()
        for i in self.selected:
            k,p,r=self.items[i]; self.items[i]=(k,p,(r+angle)%360)
        self.redraw()
    def duplicate(self):
        if self.selected: self.snapshot()
        for i in sorted(self.selected,reverse=True): self.items.insert(i+1,self.items[i])
        self.selected=set(); self.redraw()
    def delete(self):
        if self.selected: self.snapshot()
        self.items=[v for i,v in enumerate(self.items) if i not in self.selected]
        self.selected=set(); self.anchor=None; self.redraw()
    def finish(self):
        if not self.items: messagebox.showwarning('Save','Keep at least one page.',parent=self); return
        out=filedialog.asksaveasfilename(parent=self,defaultextension='.pdf',initialfile='arranged.pdf',filetypes=[('PDF','*.pdf')])
        if not out: return
        if str(Path(out).resolve()).lower() in {k.lower() for k in self.docs}:
            messagebox.showerror('Save','Choose a new filename to preserve the originals.',parent=self); return
        try:
            with pdf.open() as result:
                for k,p,rot in self.items:
                    result.insert_pdf(self.docs[k],from_page=p,to_page=p)
                    page=result[-1]; page.set_rotation((page.rotation+rot)%360)
                result.save(out,garbage=4,deflate=True)
            self.result=out; self.close()
        except Exception as e: messagebox.showerror('Save',str(e),parent=self)
    def close(self):
        if self.pending:
            try: self.after_cancel(self.pending)
            except tk.TclError: pass
        for d in self.docs.values(): d.close()
        self.destroy()
