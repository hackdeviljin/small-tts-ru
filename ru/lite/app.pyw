import ctypes, sys, threading, queue, tkinter as tk
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import engine
from output import play

ctypes.windll.user32.SetProcessDPIAware()
root=tk.Tk()
root.title('Нейроголос Lite')
bg='#f4f4fa'
ink='#202039'
muted='#585875'
accent='#593dd6'
root.configure(bg=bg)
root.minsize(510,450)
root.option_add('*Font','{Segoe UI} 11')
test='--test' in sys.argv
if test: root.withdraw()
frame=tk.Frame(root,bg=bg,padx=22,pady=18)
frame.pack(fill='both',expand=True)
frame.columnconfigure(0,weight=1)
frame.rowconfigure(1,weight=1)
top=tk.Frame(frame,bg=bg)
top.grid(row=0,column=0,sticky='ew',pady=(0,14))
logo=tk.Canvas(top,width=36,height=36,bg=bg,highlightthickness=0)
logo.pack(side='left')
logo.create_oval(0,0,36,36,fill=accent,outline='')
for i,h in enumerate([4,8,12,6,3]):
    logo.create_line(8+i*5,18-h,8+i*5,18+h,width=2,fill='white',capstyle='round')
icon=tk.PhotoImage(width=32,height=32)
icon.put(accent,to=(0,0,32,32))
for i,h in enumerate([3,7,10,6,3]):icon.put('white',to=(5+i*5,16-h,8+i*5,16+h))
root.iconphoto(True,icon)
tk.Label(top,text='Нейроголос',font=('Segoe UI',17,'bold'),bg=bg,fg=ink).pack(side='left',padx=9)
status=tk.StringVar(value='Готово к озвучиванию')
tk.Label(top,textvariable=status,bg=bg,fg=muted,font=('Segoe UI',10),wraplength=230).pack(side='right')
box=tk.Text(frame,height=6,width=46,wrap='word',font=('Segoe UI',14),padx=14,pady=12,
            relief='flat',highlightthickness=1,highlightcolor=accent,highlightbackground='#d5d4e4',
            fg=ink,insertbackground=accent,selectbackground='#d7d1ff',selectforeground=ink,undo=True)
box.grid(row=1,column=0,sticky='nsew')
def select_all():
    box.focus_set()
    box.tag_add('sel','1.0','end-1c')
    box.mark_set('insert','end-1c')
    box.see('insert')

def paste():
    try:
        value=root.clipboard_get()
    except tk.TclError:
        return
    box.focus_set()
    value=value.replace('\r\n','\n').replace('\r','\n')
    if box.tag_ranges('sel'):
        box.replace('sel.first','sel.last',value)
    else:
        box.insert('insert',value)
    box.see('insert')

actions=[('Выделить всё','Ctrl+A',select_all),('Вставить','Ctrl+V',paste),
         ('Копировать','Ctrl+C',lambda:box.event_generate('<<Copy>>')),
         ('Вырезать','Ctrl+X',lambda:box.event_generate('<<Cut>>'))]
menu=tk.Menu(box,tearoff=False)
for label,key,fn in actions:
    menu.add_command(label=label,accelerator=key,command=fn)
def shortcut(event):
    for _,key,fn in actions:
        if event.keycode==ord(key[-1]):
            fn()
            return 'break'
box.bind('<Control-KeyPress>',shortcut)
box.bind('<Button-3>',lambda e:menu.tk_popup(e.x_root,e.y_root))
helpbar=tk.Frame(frame,bg=bg)
helpbar.grid(row=2,column=0,sticky='ew',pady=(5,12))
tk.Label(helpbar,text='Enter — слушать     Shift + Enter — новая строка',bg=bg,fg=muted,font=('Segoe UI',10)).pack(side='left')
def clear():
    stop()
    box.delete('1.0','end')
    box.focus_set()
tk.Button(helpbar,text='Очистить',command=clear,relief='flat',bg=bg,fg=accent,cursor='hand2',font=('Segoe UI',10)).pack(side='right')
controls=tk.Frame(frame,bg=bg)
controls.grid(row=3,column=0,sticky='ew')
def slider(title,lo,hi):
    panel=tk.Frame(controls,bg=bg)
    panel.pack(side='left',expand=True,fill='x',padx=(0,8))
    val=tk.DoubleVar(value=1.)
    label=tk.Label(panel,bg=bg,fg=ink,anchor='w')
    label.pack(fill='x')
    def update(*_): label.config(text=title+'   '+f'{val.get():.2f}'.replace('.',',')+'×')
    val.trace_add('write',update)
    update()
    tk.Scale(panel,variable=val,from_=lo,to=hi,resolution=.05,orient='horizontal',
             showvalue=False,bg=bg,activebackground=accent,highlightthickness=0,
             troughcolor='#d9d5f4',sliderlength=19,width=14,bd=0).pack(fill='x')
    return val
speed=slider('Скорость',.65,1.65)
pitch=slider('Высота',.65,1.5)
buttons=tk.Frame(frame,bg=bg)
choice=tk.StringVar(value='voice.dat')
models=tk.Frame(frame,bg=bg)
models.grid(row=4,column=0,sticky='ew',pady=(12,0))
for title,file in [('Нейронный · до 2 МБ','voice.dat'),('Компактный · до 500 КБ','small.dat')]:
    tk.Radiobutton(models,text=title,value=file,variable=choice,bg=bg,fg=ink,
                   activebackground=bg,selectcolor='white').pack(side='left',expand=True)
buttons.grid(row=5,column=0,sticky='ew',pady=(12,0))
pool=ThreadPoolExecutor(max_workers=1)
events=queue.Queue()
current=None

def worker(job,text,s,p,model):
    if job.is_set(): return
    try:
        if (engine.decoder is None)!=(model=='small.dat'):
            engine.timing,engine.acoustic,engine.decoder=engine.load(model)
        chunks=engine.stream(text,s,p)
        if test:
            def silent(source):
                for block in source:
                    assert len(block)>0
                    yield bytes(len(block))
            chunks=silent(chunks)
        play(chunks,job,lambda:events.put((job,'Воспроизведение',False)))
        events.put((job,'Готово',True))
    except Exception as exc:
        events.put((job,str(exc),True))

def stop(event=None):
    global current
    if current:
        current.set()
        current=None
        status.set('Остановлено')
    halt.config(state='disabled')
    return 'break'

def start(event=None):
    global current
    stop()
    text=box.get('1.0','end-1c').strip()
    if not text:
        status.set('Введите текст')
        box.focus_set()
        return 'break'
    current=threading.Event()
    halt.config(state='normal')
    status.set('Подготовка…')
    pool.submit(worker,current,text,speed.get(),pitch.get(),choice.get())
    return 'break'

def poll():
    global current
    while not events.empty():
        job,message,done=events.get()
        if job is not current:continue
        status.set(message)
        if done:
            current=None
            halt.config(state='disabled')
        if test: log.append(message)
    root.after(30,poll)

def button(text,cmd,color,fg):
    return tk.Button(buttons,text=text,command=cmd,bg=color,fg=fg,activebackground='#d6d1fb',
                     activeforeground=ink,font=('Segoe UI',12,'bold'),relief='flat',bd=0,
                     cursor='hand2',padx=18,pady=10)
go=button('▶   Озвучить',start,accent,'white')
go.pack(side='left',fill='x',expand=True)
halt=button('■   Стоп  ·  Esc',stop,'#e3e1f3',ink)
halt.pack(side='right',padx=(10,0))
halt.config(state='disabled')
box.bind('<Return>',start)
box.bind('<KP_Enter>',start)
def newline(event):
    box.insert('insert','\n')
    return 'break'
box.bind('<Shift-Return>',newline)
root.bind('<Escape>',stop)
def close():
    stop()
    pool.shutdown(wait=False,cancel_futures=True)
    root.destroy()
root.protocol('WM_DELETE_WINDOW',close)
box.focus_set()
poll()
if test:
    log=[]
    box.insert('1.0','Старый текст')
    root.clipboard_get=lambda: 'Проверка.'
    from types import SimpleNamespace
    shortcut(SimpleNamespace(keycode=65))
    shortcut(SimpleNamespace(keycode=86))
    log.append(box.get('1.0','end-1c'))
    go.invoke()
    def finish():
        if current is not None:
            root.after(50,finish)
            return
        go.invoke()
        halt.invoke()
        log.append(status.get())
        Path('lite-test.txt').write_text('\n'.join(log),'utf8')
        close()
    root.after(80,finish)
root.mainloop()

