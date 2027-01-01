"""Aviso de lembrete quando o Jarvis esta fechado; so Tk, canto da tela."""
import tkinter as tk
from core import entry_surface
from core.entry_surface import Materials,T


def show(root_folder,identifier):
    import os
    os.environ['DIEF_MANAGED_ROOT']=str(root_folder)
    from core import reminders
    item=reminders.claim(identifier)
    if not item:return 0
    window=tk.Tk();window.withdraw();window.overrideredirect(True);window.attributes('-topmost',True);window.title('Lembrete do DIEF JARVIS')
    from core.app_identity import brand_tk_window
    brand_tk_window(window)
    width,height=440,190
    canvas=tk.Canvas(window,width=width,height=height,highlightthickness=0);canvas.pack()
    entry_surface.dress(entry_surface.saved_theme(root_folder));canvas.configure(bg=entry_surface.BACKGROUND)
    materials=Materials(window);keep=[]
    if materials.available:
        keep.append(materials.photo(materials.plate(width,height,1)));canvas.create_image(0,0,image=keep[0],anchor='nw')
    canvas.create_text(24,34,text='LEMBRETE',anchor='w',fill=T('#82abc5'),font=('Segoe UI',-12,'bold'))
    canvas.create_text(width-24,34,text='DIEF JARVIS',anchor='e',fill=T('#5487a6'),font=('Segoe UI',-11))
    canvas.create_text(24,54,text=item['message'],anchor='nw',width=width-48,fill=T('#edfaff'),font=('Segoe UI Semibold',-17))
    from datetime import datetime
    canvas.create_text(24,112,text=reminders.describe(datetime.fromisoformat(item['at'])),anchor='w',fill=T('#87b1cb'),font=('Segoe UI',-12))
    def button(x,label,action,kind):
        w=118 if kind=='secondary' else 104
        if materials.available:
            keep.append(materials.photo(materials.pill(w,34,1,kind,'normal')));canvas.create_image(x-7,131-0,image=keep[-1],anchor='nw',tags=label)
        else:canvas.create_rectangle(x,138,x+w,172,outline='#298ec3',fill='#092239',tags=label)
        canvas.create_text(x+w/2,155,text=label,fill=entry_surface.INK if kind=='primary' else T('#edfaff'),font=('Segoe UI Semibold',-13),tags=label)
        canvas.tag_bind(label,'<ButtonRelease-1>',lambda _:action())
        canvas.tag_bind(label,'<Enter>',lambda _:canvas.configure(cursor='hand2'));canvas.tag_bind(label,'<Leave>',lambda _:canvas.configure(cursor=''))
    def later():reminders.snooze(identifier,10);window.destroy()
    button(width-128,'Concluir',window.destroy,'primary');button(width-262,'Adiar 10 min',later,'secondary')
    window.bind('<Escape>',lambda _:window.destroy());window.bind('<Return>',lambda _:window.destroy())
    window.geometry(f'{width}x{height}+{window.winfo_screenwidth()-width-18}+{window.winfo_screenheight()-height-64}')
    window.deiconify();window.lift();window.after(15*60*1000,window.destroy)
    try:
        import winsound
        winsound.MessageBeep(0x40)
    except (ImportError,RuntimeError):pass
    window.mainloop()
    return 0
