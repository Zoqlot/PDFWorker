import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
import tempfile, shutil
import pymupdf as pdf

BG='#f1f4fa'; WHITE='#ffffff'; INK='#18243a'; MUTED='#62718a'; BLUE='#405cf5'

def parse_range(s,count):
    result=[]
    for item in s.split(','):
        item=item.strip()
        if not item: raise ValueError('Enter page numbers or ranges, such as 1-3 or 5.')
        bits=item.split('-')
        if len(bits)==1: a=b=int(bits[0])
        elif len(bits)==2: a,b=map(int,bits)
        else: raise ValueError('Use ranges like 1-3,5,8-10.')
        if not 1<=a<=b<=count: raise ValueError(f'Page ranges must be between 1 and {count}.')
        result.extend(range(a-1,b))
    return result

def make_plan(mode,value,count,custom=(),merge=False):
    if count<1: raise ValueError('The document has no pages.')
    if mode=='Custom ranges':
        if not custom: raise ValueError('Add at least one range.')
        groups=[parse_range(v,count) for v in custom]
        return [sum(groups,[])] if merge else groups
    if mode=='Fixed pages per file':
        n=int(value)
        if n<1: raise ValueError('Pages per file must be at least 1.')
        return [list(range(i,min(i+n,count))) for i in range(0,count,n)]
    if mode=='Number of files':
        n=int(value)
        if not 1<=n<=count: raise ValueError(f'Choose between 1 and {count} files.')
        q,r=divmod(count,n); groups=[]; start=0
        for i in range(n):
            end=start+q+(i<r); groups.append(list(range(start,end))); start=end
        return groups
    if mode=='Split after pages':
        if '-' in value: raise ValueError('Enter individual cut points, such as 3,7.')
        cuts=parse_range(value,count)
        if len(cuts)!=len(set(cuts)) or cuts!=sorted(cuts) or cuts[-1]>=count-1:
            raise ValueError('Enter increasing cut points before the last page, such as 3,7.')
        ends=[i+1 for i in cuts]+[count]; groups=[]; start=0
        for end in ends: groups.append(list(range(start,end))); start=end
        return groups
    if mode=='Extract selected pages':
        ids=parse_range(value,count)
        return [ids] if merge else [[i] for i in ids]
    if mode=='Every page': return [[i] for i in range(count)]
    raise ValueError('Unknown split mode.')

def describe(ids):
    if not ids: return ''
    runs=[]; start=prev=ids[0]
    for i in ids[1:]:
        if i==prev+1: prev=i
        else: runs.append(str(start+1) if start==prev else f'{start+1}–{prev+1}'); start=prev=i
    runs.append(str(start+1) if start==prev else f'{start+1}–{prev+1}')
    return ', '.join(runs)

class SplitDialog(tk.Toplevel):
    MODES=['Custom ranges','Fixed pages per file','Number of files','Split after pages','Extract selected pages','Every page','Maximum file size']
    def __init__(self,parent,name,count):
        super().__init__(parent); self.title('Split PDF'); self.configure(bg=WHITE)
        self.transient(parent); self.geometry('700x650'); self.minsize(620,540)
        self.count=count; self.result=None; self.custom=[]; self.mode=tk.StringVar(value=self.MODES[0])
        self.value=tk.StringVar(value='2'); self.entry=tk.StringVar(value=f'1-{max(1,count//2)}')
        self.merge=tk.BooleanVar(value=False); self.protocol('WM_DELETE_WINDOW',self.destroy)
        tk.Label(self,text='Split PDF',bg=WHITE,fg=INK,font=('Segoe UI',23,'bold')).pack(anchor='w',padx=22,pady=(16,0))
        tk.Label(self,text=f'{name}  •  {count} pages',bg=WHITE,fg=MUTED,font=('Segoe UI',10)).pack(anchor='w',padx=22,pady=(0,12))
        choices=ttk.Combobox(self,textvariable=self.mode,values=self.MODES,state='readonly',font=('Segoe UI',11))
        choices.pack(fill='x',padx=22,pady=4,ipady=5); choices.bind('<<ComboboxSelected>>',lambda e:self.change_mode())
        self.controls=tk.Frame(self,bg='#f1f4fa'); self.controls.pack(fill='x',padx=22,pady=8)
        self.preview_label=tk.Label(self,text='Output preview',bg=WHITE,fg=INK,font=('Segoe UI',12,'bold'))
        self.preview_label.pack(anchor='w',padx=22,pady=(4,2))
        frame=tk.Frame(self,bg=WHITE); frame.pack(fill='both',expand=True,padx=22,pady=4)
        self.preview=tk.Listbox(frame,bg='#f1f4fa',fg=INK,relief='flat',font=('Segoe UI',10),height=7,selectbackground=BLUE)
        sb=ttk.Scrollbar(frame,orient='vertical',command=self.preview.yview); sb.pack(side='right',fill='y')
        self.preview.pack(fill='both',expand=True); self.preview.configure(yscrollcommand=sb.set)
        bottom=tk.Frame(self,bg=WHITE); bottom.pack(fill='x',padx=22,pady=(5,16))
        ttk.Button(bottom,text='Cancel',command=self.destroy).pack(side='right',padx=4)
        ttk.Button(bottom,text='Choose output folder',style='Accent.TButton',command=self.accept).pack(side='right',padx=4)
        self.value.trace_add('write',lambda *a:self.update_preview())
        self.merge.trace_add('write',lambda *a:self.update_preview())
        self.change_mode(); self.grab_set(); self.wait_window(self)
    def change_mode(self):
        for w in self.controls.winfo_children(): w.destroy()
        mode=self.mode.get()
        if mode=='Custom ranges':
            tk.Label(self.controls,text='One range per file. Double-click a range to edit it.',bg='#f1f4fa',fg=INK).pack(anchor='w',padx=10,pady=(8,3))
            row=tk.Frame(self.controls,bg='#f1f4fa'); row.pack(fill='x',padx=10)
            ent=ttk.Entry(row,textvariable=self.entry,width=20); ent.pack(side='left',fill='x',expand=True,ipady=4)
            ent.bind('<Return>',lambda e:self.add_range())
            ttk.Button(row,text='Add range',command=self.add_range).pack(side='left',padx=4)
            ttk.Button(row,text='Remove',command=self.remove_range).pack(side='left')
            self.ranges=tk.Listbox(self.controls,height=3,bg=WHITE,fg=INK,relief='flat',selectbackground=BLUE)
            self.ranges.pack(fill='x',padx=10,pady=4)
            self.ranges.bind('<Double-Button-1>',self.edit_range)
            if not self.custom:
                half=max(1,self.count//2)
                self.custom=[f'1-{half}']+([f'{half+1}-{self.count}'] if half<self.count else [])
            self.refresh_ranges()
        else:
            labels={'Fixed pages per file':'Pages in each file','Number of files':'Number of output files',
                    'Split after pages':'Cut after these pages (e.g. 3,7)',
                    'Extract selected pages':'Pages to extract (e.g. 1,5-8)',
                    'Maximum file size':'Maximum size per file in MB',
                    'Every page':'Create one PDF per page'}
            tk.Label(self.controls,text=labels[mode],bg='#f1f4fa',fg=INK,font=('Segoe UI',10,'bold')).pack(anchor='w',padx=10,pady=(8,3))
            if mode!='Every page':
                defaults={'Fixed pages per file':'2','Number of files':str(min(3,self.count)),
                          'Split after pages':'1' if self.count>1 else '',
                          'Extract selected pages':'1','Maximum file size':'5'}
                self.value.set(defaults[mode])
                ttk.Entry(self.controls,textvariable=self.value).pack(fill='x',padx=10,pady=(0,8),ipady=4)
        if mode in ('Custom ranges','Extract selected pages'):
            label='Merge all ranges into one PDF' if mode=='Custom ranges' else 'Merge selected pages into one PDF'
            tk.Checkbutton(self.controls,text=label,variable=self.merge,bg='#f1f4fa',fg=INK,activebackground='#f1f4fa').pack(anchor='w',padx=10,pady=4)
        self.update_preview()
    def refresh_ranges(self):
        self.ranges.delete(0,'end')
        for r in self.custom: self.ranges.insert('end',r)
        self.update_preview()
    def add_range(self):
        try:
            parse_range(self.entry.get(),self.count)
            self.custom.append(self.entry.get().strip()); self.refresh_ranges()
        except (ValueError,TypeError) as e: messagebox.showerror('Range',str(e),parent=self)
    def edit_range(self,event):
        i=self.ranges.nearest(event.y)
        if 0<=i<len(self.custom):
            self.entry.set(self.custom.pop(i)); self.refresh_ranges()
    def remove_range(self):
        for i in reversed(self.ranges.curselection()): del self.custom[i]
        self.refresh_ranges()
    def plan(self): return make_plan(self.mode.get(),self.value.get(),self.count,self.custom,self.merge.get())
    def update_preview(self):
        if not hasattr(self,'preview'): return
        self.preview.delete(0,'end')
        if self.mode.get()=='Maximum file size':
            self.preview.insert('end','Files will be sized during processing.'); return
        try:
            plan=self.plan()
            self.preview.insert('end',f'{len(plan)} output file(s)')
            for i,ids in enumerate(plan): self.preview.insert('end',f'{i+1}.  Pages {describe(ids)}  ·  {len(ids)} page(s)')
        except (ValueError,TypeError) as e: self.preview.insert('end',str(e))
    def accept(self):
        try:
            if self.mode.get()=='Maximum file size':
                size=float(self.value.get())
                if not 0<size<100000: raise ValueError('Enter a positive size in MB.')
                self.result={'max_bytes':int(size*1048576)}
            else: self.result={'groups':self.plan()}
            self.destroy()
        except (ValueError,TypeError) as e: messagebox.showerror('Split PDF',str(e),parent=self)

def split_document(src,destination,opts):
    destination=Path(destination); stem=Path(src).stem
    folder=destination/(stem+'_split'); suffix=2
    while folder.exists(): folder=destination/(stem+f'_split_{suffix}'); suffix+=1
    with pdf.open(src) as doc:
        if doc.needs_pass: raise ValueError('Unlock this PDF before splitting it.')
        with tempfile.TemporaryDirectory(dir=destination) as tmp:
            staging=Path(tmp)/'result'; staging.mkdir()
            def build(ids):
                out=pdf.open()
                ids=list(ids)
                if ids:
                    start=prev=ids[0]
                    for i in ids[1:]:
                        if i==prev+1: prev=i
                        else:
                            out.insert_pdf(doc,from_page=start,to_page=prev); start=prev=i
                    out.insert_pdf(doc,from_page=start,to_page=prev)
                return out
            def write(ids,index):
                with build(ids) as out:
                    out.save(str(staging/(stem+f'_part_{index:03}.pdf')),garbage=4,deflate=True)
            if 'max_bytes' in opts:
                limit=opts['max_bytes']; start=0; index=1
                while start<len(doc):
                    lo,hi=start+1,len(doc); best=start
                    while lo<=hi:
                        end=(lo+hi)//2
                        with build(range(start,end)) as out: size=len(out.tobytes(garbage=4,deflate=True))
                        if size<=limit: best=end; lo=end+1
                        else: hi=end-1
                    if best==start: raise ValueError(f'Page {start+1} alone exceeds the size limit. Increase the limit or compress the PDF first.')
                    write(range(start,best),index); start=best; index+=1
            else:
                for i,ids in enumerate(opts['groups'],1): write(ids,i)
            staging.rename(folder)
    return folder
