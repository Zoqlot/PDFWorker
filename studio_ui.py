import tkinter as tk
from tkinter import ttk, simpledialog
from pathlib import Path
import os, json

BG='#f1f4fa'; WHITE='#ffffff'; INK='#18243a'; MUTED='#62718a'
NAVY='#17233e'; BLUE='#405cf5'; LINE='#e0e6f0'
COLORS={
 'Pages':('#405cf5','#e9edff'), 'Edit':('#bd3983','#fce6f3'),
 'Convert':('#007e87','#dbf5f3'), 'Optimize':('#b45415','#ffecd9'),
 'Documents':('#7051c5','#eee7ff'), 'Media':('#bc3f48','#ffe7e7')
}
DESC={
 'Merge PDF':'Combine files into one document', 'Split PDF':'Separate pages into files',
 'Compress PDF':'Reduce file size with quality presets', 'PDF to JPG':'Export pages as images',
 'Images to PDF':'Turn pictures into a PDF', 'Rotate pages':'Turn pages to the right angle',
 'OCR PDF':'Make scanned text searchable', 'Compress video':'Shrink MP4 and other videos',
 'Protect PDF':'Add a document password', 'Unlock PDF':'Open with your password',
 'Organize pages':'Rearrange your pages', 'Add text':'Place text on a page',
 'Sign PDF':'Add a typed signature', 'Redact area':'Remove content in a selected area'
}

def glyph(c,x,y,kind,color):
    # Draw simple line icons in a 28 by 28 box.
    def line(*pts): c.create_line(*[v for i in range(0,len(pts),2) for v in (x+pts[i],y+pts[i+1])],fill=color,width=2,capstyle='round',joinstyle='round')
    def box(a,b,d,e): c.create_rectangle(x+a,y+b,x+d,y+e,outline=color,width=2)
    if kind=='Pages':
        line(5,8,5,23,19,23); box(9,4,23,19); line(12,9,20,9); line(12,13,20,13)
    elif kind=='Edit':
        line(5,22,8,15,19,4,24,9,13,20,5,22); line(16,7,21,12)
    elif kind=='Convert':
        line(4,9,23,9,18,4); line(23,18,4,18,9,23)
    elif kind=='Optimize':
        line(4,4,11,11,11,6); line(24,24,17,17,17,22); line(4,24,11,17,6,17); line(24,4,17,11,22,11)
    elif kind=='Documents':
        line(14,3,23,7,22,17,18,22,14,25,9,22,5,17,5,7,14,3); line(10,14,13,17,19,10)
    else:
        box(4,5,24,23); line(11,9,19,14,11,19,11,9)

def tool_group(name,tools):
    return next((g for g,ns in tools.items() if name in ns),'Pages')

def tool_glyph(c,name,group,col):
    def line(*v): c.create_line(*v,fill=col,width=2,capstyle='round',joinstyle='round')
    if name=='Compress PDF' or name=='Compress video' or name=='Compress images':
        line(11,11,19,19,14,19); line(31,31,23,23,28,23)
        line(11,31,19,23,19,28); line(31,11,23,19,23,14)
    elif name=='Merge PDF':
        line(12,11,12,18,21,24,21,31); line(30,11,30,18,21,24)
    elif name=='Split PDF':
        line(21,31,21,23,12,14); line(21,23,30,14)
        line(12,20,12,14,18,14); line(24,14,30,14,30,20)
    elif name=='OCR PDF':
        line(11,17,11,11,17,11); line(25,11,31,11,31,17)
        line(11,25,11,31,17,31); line(25,31,31,31,31,25); line(15,21,27,21)
    else: glyph(c,7,7,group,col)

class StudioUI:
    def setup_ui(self,tools):
        self.tools=tools
        self.config(bg=BG)
        self.history_file=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'PDFWorker'/'recent.json'
        try:
            self.recent=[n for n in json.loads(self.history_file.read_text(encoding='utf-8')) if n in sum(tools.values(),[])] [:6]
        except (OSError,ValueError,TypeError): self.recent=[]
        self.category='All'; self.search=tk.StringVar(); self.status=tk.StringVar(value='Ready • Private, local workspace')
        style=ttk.Style(self); style.theme_use('clam')
        style.configure('TButton',background='#e9edfa',foreground=INK,padding=(12,8),borderwidth=0,font=('Segoe UI',10,'bold'))
        style.map('TButton',background=[('active','#d9e1ff')])
        style.configure('Accent.TButton',background=BLUE,foreground=WHITE,padding=(16,10))
        style.map('Accent.TButton',background=[('active','#3048d8')])
        style.configure('Vertical.TScrollbar',background='#c4cfe2',troughcolor=BG,arrowcolor=MUTED,borderwidth=0)
        top=tk.Frame(self,bg=NAVY,height=74); top.pack(fill='x'); top.pack_propagate(False)
        if (Path(__file__).resolve().parent/'logo.png').exists():
            from PIL import Image, ImageTk
            with Image.open(Path(__file__).resolve().parent/'logo.png') as im:
                self.brand_photo=ImageTk.PhotoImage(im.resize((49,49),Image.Resampling.LANCZOS))
            tk.Label(top,image=self.brand_photo,bg=NAVY).pack(side='left',padx=(20,10))
        else:
            tk.Label(top,text='◈',bg=NAVY,fg='#63e9ce',font=('Segoe UI Symbol',25)).pack(side='left',padx=(20,10))
        brand=tk.Frame(top,bg=NAVY); brand.pack(side='left')
        tk.Label(brand,text='PDFWorker',font=('Segoe UI',20,'bold'),fg=WHITE,bg=NAVY).pack(anchor='w')
        tk.Label(brand,text='ZOQLOT  /  OFFLINE STUDIO',font=('Segoe UI',8,'bold'),fg='#8fe8dc',bg=NAVY).pack(anchor='w')
        ttk.Button(top,text='Open PDF  ↗',style='Accent.TButton',command=self.open_file).pack(side='right',padx=22)
        tk.Button(top,text='⌂  Studio home',bg=NAVY,fg='#dbe5ff',activebackground='#304365',activeforeground=WHITE,relief='flat',font=('Segoe UI',11,'bold'),command=self.show_home).pack(side='right',padx=8)
        stripe=tk.Frame(self,height=4,bg=BLUE); stripe.pack(fill='x')
        for col,_ in COLORS.values(): tk.Frame(stripe,bg=col).pack(side='left',fill='both',expand=True)
        body=tk.Frame(self,bg=BG); body.pack(fill='both',expand=True,padx=14,pady=(14,0))
        side=tk.Frame(body,bg=WHITE,width=254,highlightbackground=LINE,highlightthickness=1); side.pack(side='left',fill='y',padx=(0,14)); side.pack_propagate(False)
        tk.Label(side,text='Toolbox',bg=WHITE,fg=INK,font=('Segoe UI',17,'bold')).pack(anchor='w',padx=15,pady=(15,8))
        entry=tk.Entry(side,textvariable=self.search,bg='#f2f5fb',fg=INK,insertbackground=INK,relief='flat',font=('Segoe UI',11))
        entry.pack(fill='x',padx=14,ipady=8); entry.insert(0,'')
        tk.Label(side,text='Search tools above',bg=WHITE,fg=MUTED,font=('Segoe UI',8)).pack(anchor='w',padx=15,pady=(3,6))
        sc=tk.Canvas(side,bg=WHITE,highlightthickness=0); sb=ttk.Scrollbar(side,orient='vertical',command=sc.yview)
        sb.pack(side='right',fill='y'); sc.pack(fill='both',expand=True); sc.configure(yscrollcommand=sb.set)
        inner=tk.Frame(sc,bg=WHITE); win=sc.create_window(0,0,window=inner,anchor='nw')
        inner.bind('<Configure>',lambda e:sc.configure(scrollregion=sc.bbox('all')))
        sc.bind('<Configure>',lambda e:sc.itemconfigure(win,width=e.width))
        self.side_canvas=sc; self.side_inner=inner; self.side_panel=side
        self.search.trace_add('write',lambda *a:self.draw_sidebar())
        self.draw_sidebar()
        main=tk.Frame(body,bg=BG); main.pack(side='left',fill='both',expand=True)
        self.home=tk.Frame(main,bg=BG); self.home.pack(fill='both',expand=True)
        self.home_canvas=tk.Canvas(self.home,bg=BG,highlightthickness=0)
        hs=ttk.Scrollbar(self.home,orient='vertical',command=self.home_canvas.yview); hs.pack(side='right',fill='y')
        self.home_canvas.pack(fill='both',expand=True); self.home_canvas.configure(yscrollcommand=hs.set)
        self.home_inner=tk.Frame(self.home_canvas,bg=BG); self.home_win=self.home_canvas.create_window(0,0,window=self.home_inner,anchor='nw')
        self.home_inner.bind('<Configure>',lambda e:self.home_canvas.configure(scrollregion=self.home_canvas.bbox('all')))
        self.home_canvas.bind('<Configure>',lambda e:self.home_canvas.itemconfigure(self.home_win,width=e.width))
        self.viewer=tk.Frame(main,bg=WHITE,highlightbackground=LINE,highlightthickness=1)
        bar=tk.Frame(self.viewer,bg=WHITE); bar.pack(fill='x',padx=10,pady=9)
        for label,fn in [('‹',lambda:self.navigate(-1)),('›',lambda:self.navigate(1)),('−',lambda:self.change_zoom(-.2)),('+',lambda:self.change_zoom(.2)),('Fit',self.fit)]:
            ttk.Button(bar,text=label,command=fn,width=3).pack(side='left',padx=2)
        ttk.Button(bar,text='Find',command=self.find_text).pack(side='left',padx=3)
        self.info=tk.Label(bar,text='No document',bg=WHITE,fg=MUTED,font=('Segoe UI',10)); self.info.pack(side='left',padx=9)
        ttk.Button(bar,text='Save as',style='Accent.TButton',command=self.save_current).pack(side='right')
        frame=tk.Frame(self.viewer,bg='#dce3ef'); frame.pack(fill='both',expand=True,padx=10,pady=(0,10))
        self.canvas=tk.Canvas(frame,bg='#dce3ef',highlightthickness=0)
        y=ttk.Scrollbar(frame,orient='vertical',command=self.canvas.yview); x=ttk.Scrollbar(frame,orient='horizontal',command=self.canvas.xview)
        y.pack(side='right',fill='y'); x.pack(side='bottom',fill='x'); self.canvas.pack(fill='both',expand=True)
        self.canvas.configure(yscrollcommand=y.set,xscrollcommand=x.set)
        self.canvas.bind('<ButtonPress-1>',self.press); self.canvas.bind('<ButtonRelease-1>',self.release)
        tk.Label(self,textvariable=self.status,bg=BG,fg=MUTED,anchor='w',font=('Segoe UI',9)).pack(fill='x',padx=22,pady=9)
        self.bind_all('<MouseWheel>',self.wheel,add='+')
        self.bind_all('<Button-4>',self.wheel,add='+'); self.bind_all('<Button-5>',self.wheel,add='+')
        self.draw_home()
    def wheel(self,e):
        w=self.winfo_containing(e.x_root,e.y_root)
        while w:
            target=None
            if w==self.side_canvas or w==self.side_panel: target=self.side_canvas
            elif w==self.home_canvas: target=self.home_canvas
            elif w==self.canvas: target=self.canvas
            if target:
                delta=-1 if getattr(e,'num',0)==4 else 1 if getattr(e,'num',0)==5 else -int(e.delta/120) or (-1 if e.delta>0 else 1)
                target.yview_scroll(delta*3,'units'); return 'break'
            w=getattr(w,'master',None)
    def draw_sidebar(self):
        for w in self.side_inner.winfo_children(): w.destroy()
        query=self.search.get().strip().lower()
        groups=([('Recently used',self.recent)] if not query else [])+[(g,[n for n in ns if query in n.lower() or query in g.lower()]) for g,ns in self.tools.items()]
        for g,names in groups:
            if not names and g!='Recently used': continue
            col=BLUE if g=='Recently used' else COLORS[g][0]
            tk.Label(self.side_inner,text=g.upper(),bg=WHITE,fg=col,font=('Segoe UI',9,'bold')).pack(anchor='w',padx=15,pady=(13,4))
            if not names: tk.Label(self.side_inner,text='Your recent tools appear here',bg=WHITE,fg=MUTED,font=('Segoe UI',9)).pack(anchor='w',padx=15,pady=3)
            for n in names:
                b=tk.Button(self.side_inner,text=n,anchor='w',bg=WHITE,fg=INK,activebackground='#e9edff',activeforeground=BLUE,relief='flat',bd=0,font=('Segoe UI',10),command=lambda n=n:self.launch(n))
                b.pack(fill='x',padx=8,ipady=2)
    def launch(self,n):
        self.recent=([n]+[v for v in self.recent if v!=n])[:6]
        try:
            self.history_file.parent.mkdir(parents=True,exist_ok=True)
            self.history_file.write_text(json.dumps(self.recent),encoding='utf-8')
        except OSError: pass
        self.draw_sidebar()
        self.tool(n)
    def show_home(self):
        self.viewer.pack_forget(); self.home.pack(fill='both',expand=True); self.mode=''
    def show_viewer(self):
        self.home.pack_forget(); self.viewer.pack(fill='both',expand=True)
    def draw_home(self):
        for w in self.home_inner.winfo_children(): w.destroy()
        hero=tk.Canvas(self.home_inner,height=142,bg=BG,highlightthickness=0)
        hero.pack(fill='x',padx=5,pady=(4,10))
        def paint(e):
            w=e.width; hero.delete('all')
            for x in range(0,w,3):
                t=x/max(w,1); rgb=tuple(int(a*(1-t)+b*t) for a,b in zip((42,62,181),(111,61,180)))
                hero.create_rectangle(x,0,x+3,142,fill='#%02x%02x%02x'%rgb,outline='')
            for x,y,r,col in [(w-43,34,45,'#9c8de5'),(w-90,104,39,'#6554c2'),(w-13,127,32,'#aa91e8')]:
                hero.create_oval(x-r,y-r,x+r,y+r,outline=col,width=2)
            hero.create_text(23,25,text='YOUR OFFLINE WORKSPACE',anchor='w',fill='#bcefee',font=('Segoe UI',9,'bold'))
            hero.create_text(23,58,text='What would you like to do?',anchor='w',fill=WHITE,font=('Segoe UI',21,'bold'))
            hero.create_text(24,100,text='Choose a tool below. Your files stay on this computer.',anchor='w',fill='#e4e6ff',font=('Segoe UI',10))
        hero.bind('<Configure>',paint)
        tabs=tk.Frame(self.home_inner,bg=BG); tabs.pack(fill='x',padx=5,pady=(0,9))
        for g in ['All']+list(self.tools):
            selected=g==self.category
            tk.Button(tabs,text=g,bg=BLUE if selected else WHITE,fg=WHITE if selected else MUTED,activebackground='#dce4ff',relief='flat',bd=0,font=('Segoe UI',9,'bold'),command=lambda g=g:self.select_category(g)).pack(side='left',padx=(0,5),ipady=5,ipadx=4)
        area=tk.Frame(self.home_inner,bg=BG); area.pack(fill='x',padx=5)
        for g in area.grid_slaves(): g.destroy()
        groups=self.tools if self.category=='All' else {self.category:self.tools[self.category]}
        row=0
        for group,names in groups.items():
            col,tint=COLORS[group]
            label=tk.Frame(area,bg=BG); label.grid(row=row,column=0,columnspan=3,sticky='ew',pady=(10,6))
            tk.Label(label,text='●',fg=col,bg=BG,font=('Segoe UI',10)).pack(side='left')
            tk.Label(label,text='  '+group,fg=INK,bg=BG,font=('Segoe UI',15,'bold')).pack(side='left'); row+=1
            for i,n in enumerate(names):
                card=tk.Frame(area,bg=WHITE,highlightbackground=LINE,highlightthickness=1,bd=0)
                card.grid(row=row+i//3,column=i%3,sticky='nsew',padx=4,pady=4)
                icon=tk.Canvas(card,width=42,height=42,bg=WHITE,highlightthickness=0)
                icon.pack(anchor='w',padx=12,pady=(10,2)); icon.create_oval(1,1,41,41,fill=tint,outline=''); tool_glyph(icon,n,group,col)
                title=tk.Label(card,text=n,bg=WHITE,fg=INK,anchor='w',font=('Segoe UI',11,'bold'),wraplength=190,justify='left')
                title.pack(fill='x',padx=12)
                sub=tk.Label(card,text=DESC.get(n,'Open tool'),bg=WHITE,fg=MUTED,anchor='w',font=('Segoe UI',9),wraplength=190,justify='left')
                sub.pack(fill='x',padx=12,pady=(2,11))
                def hover(ev,c=card): c.configure(highlightbackground='#9aabef',highlightthickness=2)
                def leave(ev,c=card): c.configure(highlightbackground=LINE,highlightthickness=1)
                for obj in (card,icon,title,sub):
                    obj.configure(cursor='hand2'); obj.bind('<Button-1>',lambda e,n=n:self.launch(n)); obj.bind('<Enter>',hover); obj.bind('<Leave>',leave)
            row+=(len(names)+2)//3
        for i in range(3): area.columnconfigure(i,weight=1,uniform='cards')
    def select_category(self,g):
        self.category=g; self.draw_home(); self.home_canvas.yview_moveto(0)
    def compression_picker(self,path):
        win=tk.Toplevel(self); win.title('PDF compression'); win.configure(bg=WHITE)
        win.transient(self); win.resizable(False,False)
        choice=tk.StringVar(value='Strong'); result=[]
        tk.Label(win,text='Compress PDF',bg=WHITE,fg=INK,font=('Segoe UI',21,'bold')).pack(anchor='w',padx=22,pady=(18,2))
        tk.Label(win,text=Path(path).name+'  •  %.1f MB'%(Path(path).stat().st_size/1048576),bg=WHITE,fg=MUTED,font=('Segoe UI',10),wraplength=430).pack(anchor='w',padx=22,pady=(0,10))
        choices=[('High quality','220 dpi · 82% JPEG quality','#007e87'),
                 ('Balanced','150 dpi · 65% JPEG quality','#405cf5'),
                 ('Strong','96 dpi · 45% JPEG quality','#b45415'),
                 ('Maximum','72 dpi · 28% JPEG quality','#bc3f48'),
                 ('Target size','Try several levels to reach a size','#7051c5')]
        for name,desc,col in choices:
            row=tk.Frame(win,bg='#f3f6fc',highlightbackground=LINE,highlightthickness=1)
            row.pack(fill='x',padx=22,pady=3)
            rb=tk.Radiobutton(row,text=name,variable=choice,value=name,bg='#f3f6fc',fg=col,activebackground='#f3f6fc',selectcolor=WHITE,font=('Segoe UI',11,'bold'),anchor='w')
            rb.pack(side='left',padx=8,pady=7)
            label=tk.Label(row,text=desc,bg='#f3f6fc',fg=MUTED,font=('Segoe UI',9)); label.pack(side='right',padx=10)
            label.bind('<Button-1>',lambda e,n=name:choice.set(n))
        tk.Label(win,text='Stronger settings can reduce image detail. Text stays searchable.',bg=WHITE,fg=MUTED,font=('Segoe UI',9),wraplength=410).pack(anchor='w',padx=22,pady=10)
        def accept(): result.append(choice.get()); win.destroy()
        ttk.Button(win,text='Choose output  →',style='Accent.TButton',command=accept).pack(anchor='e',padx=22,pady=(0,18))
        win.grab_set(); self.wait_window(win)
        return result[0] if result else None
