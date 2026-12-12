"""Aera Sync Next: dark desktop control center and policy designer."""
import json
import os
import queue
import threading
import tkinter.font as tkfont
import tkinter as tk
from pathlib import Path
from tkinter import filedialog,messagebox,ttk
from urllib.parse import urlsplit
from engine import Config,run

HOME=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"AeraSyncNext"
CONFIG=HOME/"settings.json"
STATE=HOME/"state.sqlite"
BG="#0c0c0d"
SIDE="#151515"
CARD="#202020"
ENTRY="#292929"
TEXT="#f6f6f6"
MUTED="#a5a5a5"
ACCENT="#e5e5e5"
GREEN="#d0d0d0"
PALETTES={
    "dark":{"bg":"#0c0c0d","side":"#151515","card":"#202020","entry":"#292929",
            "text":"#f6f6f6","muted":"#a5a5a5","accent":"#e5e5e5","green":"#d0d0d0",
            "log":"#101010","border":"#373737"},
    "light":{"bg":"#ffffff","side":"#f5f5f5","card":"#ededed","entry":"#e5e5e5",
             "text":"#111111","muted":"#555555","accent":"#303030","green":"#555555",
             "log":"#ffffff","border":"#d3d3d3"}
}


class RoundedButton(tk.Canvas):
    """Canvas-based rounded button; redraw on width changes without relayout."""
    def __init__(self,parent,text,command,primary=False,width=None,font=None,compact=False):
        self.primary=primary
        self.compact=compact
        self.command=command
        self.caption=text
        self.font=font
        requested=(max(65,len(text)*11+22) if compact else max(110,len(text)*15+28)) if width is None else width*15
        super().__init__(parent,width=requested,height=32 if compact else 40,bd=0,
                         highlightthickness=0,cursor="hand2",takefocus=1)
        self.bind("<Configure>",self._configure_redraw)
        self.bind("<Button-1>",self._press)
        self.bind("<ButtonRelease-1>",self._click)
        self.bind("<Return>",lambda event:self.command())
        self.bind("<space>",lambda event:self.command())
        self.hover=False
        self.pressed=False
        self._redraw_job=None
        self.bind("<Enter>",self._enter)
        self.bind("<Leave>",self._leave)
        self.redraw()

    def _configure_redraw(self,event=None):
        if self._redraw_job is not None:self.after_cancel(self._redraw_job)
        self._redraw_job=self.after(40,self._deferred_redraw)

    def _deferred_redraw(self):
        self._redraw_job=None
        if self.winfo_exists():self.redraw()

    def _enter(self,event=None):
        self.hover=True
        self.redraw()

    def _leave(self,event=None):
        self.hover=False
        self.pressed=False
        self.redraw()

    def _press(self,event=None):
        self.pressed=True
        self.redraw()

    def _click(self,event=None):
        self.pressed=False
        self.command()
        if self.winfo_exists():
            self.hover=True
            self.redraw()
            self.after(140,lambda:self.winfo_exists() and self._leave())

    def redraw(self,event=None):
        root=self.winfo_toplevel()
        theme=getattr(root,"aera_theme","dark")
        palette=PALETTES[theme]
        bg=palette["accent"] if self.primary else palette["entry"]
        fg=palette["bg"] if self.primary else palette["text"]
        if self.hover:
            bg=("#555555" if theme=="dark" else "#999999") if not self.primary else ("#cccccc" if theme=="dark" else "#555555")
            fg=("#ffffff" if theme=="dark" else "#111111") if not self.primary else ("#111111" if theme=="dark" else "#ffffff")
        if self.pressed:
            bg="#646464" if theme=="dark" else "#aaaaaa"
            fg="#ffffff" if theme=="dark" else "#111111"
        parent_bg=palette["side"] if self.master.cget("bg")==palette["side"] else palette["card"] if self.master.cget("bg")==palette["card"] else palette["bg"]
        self.configure(bg=parent_bg)
        w=max(20,self.winfo_width())
        h=max(20,self.winfo_height())
        radius=min(12 if not self.compact else 10,h//2-1,w//2-1)
        self.delete("all")
        # Layered monochrome highlight provides a subtle raised surface without neon colors.
        border=palette["border"]
        self._round_rect(1,1,w-1,h-1,radius,border)
        self._round_rect(1.5,1.5,w-1.5,h-1.5,max(2,radius-0.5),bg)
        if self.hover or self.pressed:
            self.create_line(radius+3,3,w-radius-3,3,fill=palette["border"],width=1)
        self.create_text(w/2,h/2+(1 if self.pressed else 0),
                         text=self.caption,font=self.font,fill=fg)

    def _round_rect(self,x1,y1,x2,y2,r,fill):
        # One continuous symmetrical outline avoids the notched right corners
        # produced by assembling independent quarter-circle pieslices.
        self.create_polygon(
            x1+r,y1, x2-r,y1, x2,y1, x2,y1+r,
            x2,y2-r, x2,y2, x2-r,y2, x1+r,y2,
            x1,y2, x1,y2-r, x1,y1+r, x1,y1,
            smooth=True,splinesteps=8,fill=fill,outline="")



class App:
    def __init__(self,root):
        self.root=root
        root.title("A.sync  |  v1.05 · IGNORE-FIX")
        width=max(900,min(1180,root.winfo_screenwidth()-80))
        height=max(600,min(740,root.winfo_screenheight()-110))
        root.geometry(f"{width}x{height}")
        root.minsize(900,600)
        root.configure(bg=BG)
        root.aera_theme="dark"
        self.theme=tk.StringVar(value="dark")
        self._font_cache={}
        self._resize_job=None
        self._last_scale=1.0
        self._design_size=(1180,740)
        self.language=tk.StringVar(value="zh")
        self.schedule_action=tk.StringVar(value="sync")
        self._schedule_after=None
        self._loading_settings=False
        self._schedule_busy=False
        self._schedule_next=None
        self.path=tk.StringVar()
        self.remote=tk.StringVar()
        self.branch=tk.StringVar(value="main")
        self.mode=tk.StringVar(value="pull")
        self.policy=tk.StringVar(value="remote_wins")
        self.local_only=tk.StringVar(value="keep")
        self.remote_only=tk.StringVar(value="download")
        self.interval=tk.StringVar(value="60")
        self.auto=tk.BooleanVar(value=False)
        self._schedule_deadlines={}
        self._schedule_running_root=None
        self.log_views={}
        self.log_follow_vars={}
        self.log_scrollers={}
        self.profiles=[]
        self.selected=tk.StringVar(value="")
        self.repo_expanded=tk.BooleanVar(value=True)
        self.selected.set("")
        self.repo_density=tk.StringVar(value="normal")
        self.confirm_delete=tk.BooleanVar(value=True)
        self.log_filter=tk.StringVar(value="download")
        self.schedule_labels={"同步执行":"sync","仅预览":"preview"}
        self._repo_menu_index=None
        self.busy=False
        self.events=queue.Queue()
        self._preview_log=False
        self.tray=None
        self.build()
        self.load()
        self.apply_theme()
        root.bind("<Configure>",self.on_resize,add="+")
        root.protocol("WM_DELETE_WINDOW",self.exit)
        root.after(120,self.poll)
        root.after(1000,self.tick)

    def font(self,size,bold=False):
        key=(size,bool(bold))
        if key not in self._font_cache:
            self._font_cache[key]=tkfont.Font(root=self.root,family="Microsoft YaHei UI",
                                              size=size,weight="bold" if bold else "normal")
        return self._font_cache[key]

    def label(self,parent,text,size=10,color=TEXT,bold=False,**kwargs):
        return tk.Label(parent,text=text,bg=parent.cget("bg"),fg=color,
                        font=self.font(size,bold),**kwargs)

    def button(self,parent,text,command,primary=False,width=None,compact=False):
        return RoundedButton(parent,text,command,primary,width,
                             self.font(9 if compact else 10,True),compact)

    def field(self,parent,var,width=35):
        entry=tk.Entry(parent,textvariable=var,bg=ENTRY,fg=TEXT,insertbackground=TEXT,
                        highlightcolor=ACCENT,
                        relief="flat",bd=0,font=self.font(10),width=width,
                        justify="left",
                        highlightthickness=0,highlightbackground="#3a3d46")
        return entry

    def option(self,parent,label,var,value):
        # A plain clickable label avoids native Tk radio selection colors
        # that override the foreground and render white-on-white.
        item=tk.Label(parent,font=self.font(10),anchor="w",padx=12,pady=6,
                      cursor="hand2",bd=0,highlightthickness=0)
        item._radio_var=var
        item._radio_value=value
        item._radio_label=label
        def refresh(*_):
            selected=str(var.get())==str(value)
            palette=PALETTES[self.theme.get()]
            item.configure(text=("●  " if selected else "○  ")+item._radio_label,
                bg=palette["entry"] if selected else parent.cget("bg"),
                fg=palette["text"])
        item._radio_refresh=refresh
        item.bind("<Button-1>",lambda e:var.set(value))
        var.trace_add("write",refresh)
        refresh()
        return item

    def build(self):
        style=ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("Aera.TNotebook",background=BG,borderwidth=0)
        style.configure("Aera.TNotebook.Tab",background=SIDE,foreground=TEXT,
                        padding=(11,6),font=self.font(9,True))
        style.configure("Log.TNotebook",background=BG,borderwidth=0)
        style.configure("Log.TNotebook.Tab",background=SIDE,foreground="#ffffff",
                        padding=(10,6),font=self.font(9,True))
        style.map("Log.TNotebook.Tab",foreground=[("selected","#ffffff"),("!selected","#ffffff")],
                  background=[("selected",CARD),("!selected",SIDE)],
                  padding=[("selected",(12,7)),("!selected",(10,6))])
        style.map("Aera.TNotebook.Tab",background=[("selected",CARD)],
                  foreground=[("selected",ACCENT),("!selected",TEXT)])
        # Fixed-width sidebar: a PanedWindow sash caused geometry drift on drag.
        shell=tk.Frame(self.root,bg=BG)
        shell.pack(fill="both",expand=True)
        sidebar=tk.Frame(shell,bg=SIDE,width=160)
        sidebar.pack(side="left",fill="y")
        sidebar.pack_propagate(False)
        self.sidebar=sidebar
        self.sidebar_width=160
        grip=tk.Frame(shell,width=5,bg=SIDE,cursor="sb_h_double_arrow")
        grip.pack(side="left",fill="y")
        self.sidebar_grip=grip
        grip.bind("<ButtonPress-1>",self.begin_sidebar_resize)
        grip.bind("<B1-Motion>",self.resize_sidebar)
        grip.bind("<ButtonRelease-1>",self.end_sidebar_resize)
        main=tk.Frame(shell,bg=BG)
        main.pack(side="left",fill="both",expand=True)
        self.label(sidebar,"A.sync",11,ACCENT,True).pack(anchor="w",padx=9,pady=(23,5))
        self.label(sidebar,"1.05",8,MUTED).pack(anchor="w",padx=9,pady=(0,24))
        self.repo_toggle=self.button(sidebar,"▾ 仓库",self.toggle_repo_list,compact=True)
        self.repo_toggle.pack(fill="x",padx=5,pady=(0,5))
        # Repository rows are individually separated rounded cards, not tightly packed listbox lines.
        self.repo_body=tk.Frame(sidebar,bg=SIDE)
        self.repo_body.pack(fill="both",expand=True)
        repo_holder=tk.Frame(self.repo_body,bg=SIDE)
        repo_holder.pack(fill="both",expand=True,padx=5,pady=6)
        self.repo_canvas=tk.Canvas(repo_holder,bg=SIDE,bd=0,highlightthickness=0)
        self.repo_canvas.pack(side="left",fill="both",expand=True)
        repo_scroll=ttk.Scrollbar(repo_holder,orient="vertical",command=self.repo_canvas.yview)
        repo_scroll.pack(side="right",fill="y")
        self.repo_canvas.configure(yscrollcommand=repo_scroll.set)
        self.repo_canvas.bind("<MouseWheel>",lambda e:self.repo_canvas.yview_scroll(int(-e.delta/120),"units"))
        self.repo_container=tk.Frame(self.repo_canvas,bg=SIDE)
        self.repo_window=self.repo_canvas.create_window((0,0),window=self.repo_container,anchor="nw")
        self.repo_container.bind("<Configure>",lambda e:self.repo_canvas.configure(
            scrollregion=self.repo_canvas.bbox("all")))
        self.repo_canvas.bind("<Configure>",lambda e:self.repo_canvas.itemconfigure(
            self.repo_window,width=max(1,e.width)))
        self.repo_cards=[]
        self._drag_indicator=None
        self.repo_holder=repo_holder
        self.repo_menu=tk.Menu(self.root,tearoff=0)
        self.repo_menu.add_command(label="打开仓库",command=self.open_repo_menu)
        self.repo_menu.add_command(label="删除仓库",command=self.delete_repo_menu)
        self.repo_menu.add_separator()
        self.repo_menu.add_command(label="↑ 移到顶部",command=lambda:self.move_profile("top"))
        self.repo_menu.add_command(label="↑ 上移一位",command=lambda:self.move_profile("up"))
        self.repo_menu.add_command(label="↓ 下移一位",command=lambda:self.move_profile("down"))
        self.button(sidebar,"＋ 保存仓库",self.add_profile,compact=True).pack(
            fill="x",padx=5,pady=3)
        self.button(sidebar,"⚙ 设置",self.open_settings,compact=True).pack(
            fill="x",padx=5,pady=(3,12))
        top=tk.Frame(main,bg=BG)
        top.pack(fill="x",padx=20,pady=(16,8))
        self.label(top,"同步工作台",18,TEXT,True).pack(side="left")
        self.button(top,"执行同步",lambda:self.start(False),True).pack(side="left",padx=(18,0))
        self.button(top,"赞助",self.show_sponsor,compact=True).pack(side="right",padx=4)
        self.button(top,"黑 / 白",self.toggle_theme,compact=True).pack(side="right",padx=4)
        self.button(top,"中文 / EN",self.toggle_language,compact=True).pack(side="right",padx=4)

        tabs=ttk.Notebook(main,style="Aera.TNotebook")
        tabs.pack(fill="both",expand=True,padx=18,pady=(0,8))
        connection=tk.Frame(tabs,bg=BG)
        policies=tk.Frame(tabs,bg=BG)
        logs=tk.Frame(tabs,bg=BG)
        tabs.add(connection,text="仓库连接")
        tabs.add(policies,text="策略与脚本")
        tabs.add(logs,text="任务输出")
        self.tabs=tabs
        self.log_tab=logs

        detail=tk.Frame(connection,bg=CARD,highlightthickness=0,highlightbackground="#343b48")
        detail.pack(fill="x",padx=12,pady=14)
        self.label(detail,"当前仓库",13,TEXT,True).grid(row=0,column=0,columnspan=3,
            sticky="w",padx=16,pady=(18,12))
        for row,title,var in [(1,"本地目录",self.path),(2,"Git 远端",self.remote),(3,"分支",self.branch)]:
            self.label(detail,title,10,MUTED).grid(row=row,column=0,sticky="w",padx=16,pady=9)
            field_box=tk.Frame(detail,bg=ENTRY)
            field_box.grid(row=row,column=1,sticky="ew",padx=9,pady=5)
            self.field(field_box,var).pack(fill="x",padx=(4,2),pady=2)
        self.button(detail,"浏览",self.browse,compact=True).grid(row=1,column=2,padx=12)
        detail.columnconfigure(1,weight=1)
        tk.Frame(detail,bg=CARD,height=12).grid(row=4,column=0)
        row=tk.Frame(connection,bg=BG)
        row.pack(fill="x",padx=12,pady=5)
        self.button(row,"保存当前仓库",self.add_profile,compact=True).pack(side="left")
        self.button(row,"全局预览",lambda:self.start_all(True),compact=True).pack(side="left",padx=8)
        self.button(row,"全局同步",lambda:self.start_all(False),compact=True).pack(side="left")
        self.label(connection,"首次请使用隔离测试仓库；默认不传播删除。",10,MUTED).pack(
            anchor="w",padx=15,pady=18)

        presetbox=tk.Frame(policies,bg=CARD,highlightthickness=0,highlightbackground="#343b48")
        presetbox.pack(fill="x",padx=12,pady=(12,8))
        self.label(presetbox,"一键策略预设",12,TEXT,True).pack(anchor="w",padx=14,pady=(12,7))
        presets=[
            ("云端覆盖本地","cloud"),
            ("本地覆盖云端","local"),
            ("仅拉取云端独有","pull_unique"),
            ("仅推送本地独有","push_unique"),
            ("安全双向同步","safe_both"),
            ("双向保留独有","keep_both")
        ]
        self.preset_buttons={}
        self.preset_choice="cloud"
        grid=tk.Frame(presetbox,bg=CARD)
        grid.pack(fill="x",padx=10,pady=(0,13))
        for i,(label,choice) in enumerate(presets):
            button=self.button(grid,label,lambda choice=choice:self.select_preset(choice))
            button.grid(row=i%2,column=i//2,sticky="ew",padx=4,pady=4)
            self.preset_buttons[choice]=button
        self.update_preset_buttons()
        for col in range(3):grid.columnconfigure(col,weight=1)

        choices=tk.Frame(policies,bg=BG)
        choices.pack(fill="both",expand=True,padx=12)
        left=tk.Frame(choices,bg=CARD,highlightthickness=0,highlightbackground="#343b48")
        right=tk.Frame(choices,bg=CARD,highlightthickness=0,highlightbackground="#343b48")
        left.pack(side="left",fill="both",expand=True,padx=(0,5))
        right.pack(side="left",fill="both",expand=True,padx=(5,0))
        self.label(left,"同步方向",11,TEXT,True).pack(anchor="w",padx=12,pady=(10,5))
        for title,value in [("双向 Both","both"),("仅拉取 Pull","pull"),("仅推送 Push","push")]:
            self.option(left,title,self.mode,value).pack(anchor="w",padx=12)
        self.label(left,"同名文件覆盖",11,TEXT,True).pack(anchor="w",padx=12,pady=(10,5))
        for title,value in [("安全冲突保护","safe"),("本地优先","local_wins"),("云端优先","remote_wins")]:
            self.option(left,title,self.policy,value).pack(anchor="w",padx=12)
        self.label(right,"本地独有文件",11,TEXT,True).pack(anchor="w",padx=12,pady=(10,5))
        for title,value in [("上传云端","upload"),("保留本地","keep")]:
            self.option(right,title,self.local_only,value).pack(anchor="w",padx=12)
        self.label(right,"云端独有文件",11,TEXT,True).pack(anchor="w",padx=12,pady=(10,5))
        for title,value in [("下载本地","download"),("保留云端","keep")]:
            self.option(right,title,self.remote_only,value).pack(anchor="w",padx=12)
        self.label(right,"不传播删除",9,GREEN).pack(anchor="w",padx=12,pady=8)
        actionrow=tk.Frame(policies,bg=BG)
        actionrow.pack(fill="x",padx=12,pady=9)
        self.button(actionrow,"保存策略",self.save_policy).pack(side="left")
        self.button(actionrow,"生成双击脚本",self.generate_script).pack(side="left",padx=7)
        schedulebar=tk.Frame(policies,bg=BG)
        schedulebar.pack(fill="x",padx=12,pady=(0,8))
        self.schedule_toggle=tk.Label(schedulebar,cursor="hand2",padx=9,pady=5,font=self.font(10,True),bd=0)
        self.schedule_toggle.pack(side="right")
        self.schedule_toggle.bind("<Button-1>",self.toggle_schedule)
        self.auto.trace_add("write",lambda *_:self.refresh_schedule_toggle())
        self.refresh_schedule_toggle()
        self.field(schedulebar,self.interval,5).pack(side="right",padx=4)
        self.label(schedulebar,"秒",9,MUTED).pack(side="right")
        self.schedule_display=tk.StringVar(value="同步执行")
        self.schedule_choice=ttk.Combobox(schedulebar,textvariable=self.schedule_display,
                          values=("同步执行","仅预览"),width=9,state="readonly")
        self.schedule_choice.pack(side="right",padx=7)
        self.schedule_choice.bind("<<ComboboxSelected>>",self._schedule_selection_changed)
        self.label(schedulebar,"执行 / 预览",8,MUTED).pack(side="right",padx=5)
        self.interval.trace_add("write",lambda *_:self.schedule_changed())

        loghead=tk.Frame(logs,bg=BG)
        loghead.pack(fill="x",padx=12,pady=(10,6))
        self.label(loghead,"同步执行日志",12,TEXT,True).pack(side="left")
        self.button(loghead,"清空",self.clear_logs,compact=True).pack(side="right")
        # Default to downloads. Each category keeps its own scroll position.
        self.log_tabs=ttk.Notebook(logs,style="Log.TNotebook")
        self.log_tabs.pack(fill="both",expand=True,padx=12,pady=(0,12))
        categories=(("download","已拉取 / Downloaded"),
                    ("upload","已上传 / Uploaded"),
                    ("pending","未同步 / Pending"),
                    ("all","全部 / All"))
        for key,title in categories:
            pane=tk.Frame(self.log_tabs,bg=CARD,highlightthickness=1,
                          highlightbackground="#343b48")
            self.log_tabs.add(pane,text=title)
            view=tk.Text(pane,bg="#0d0e11",fg="#ffffff",insertbackground=TEXT,
                         relief="flat",bd=0,font=self.font(10),wrap="word",
                         padx=12,pady=10,highlightthickness=0)
            view.pack(side="left",fill="both",expand=True)
            follow=tk.BooleanVar(value=True)
            scroll=ttk.Scrollbar(pane,orient="vertical",command=view.yview)
            scroll.pack(side="right",fill="y")
            view.configure(yscrollcommand=scroll.set)
            view.bind("<MouseWheel>",lambda e,v=follow:v.set(False),add="+")
            view.bind("<Button-4>",lambda e,v=follow:v.set(False),add="+")
            view.bind("<Button-5>",lambda e,v=follow:v.set(False),add="+")
            view.bind("<End>",lambda e,v=follow:v.set(True),add="+")
            scroll.bind("<ButtonPress-1>",lambda e,v=follow:v.set(False),add="+")
            for tag,color in (("DOWNLOAD","#ffffff"),("UPLOAD","#f7f7f7"),
                              ("KEEP","#f0f0f0"),("SKIP","#e4e4e4"),
                              ("CONFLICT","#ffffff"),("ERROR","#ffffff"),
                              ("WARNING","#eeeeee")):
                view.tag_config(tag,foreground=color)
            self.log_views[key]=view
            self.log_follow_vars[key]=follow
            self.log_scrollers[key]=scroll
        self.log_tabs.select(0)
        self.log=self.log_views["all"]
        self.log_follow=self.log_follow_vars["all"]
        self.log_scroll=self.log_scrollers["all"]
        self.loghead_follow_toggle=tk.Checkbutton(loghead,text="自动跟随最新日志",
                       variable=self.log_follow_vars["download"],indicatoron=False,
                       relief="flat",bd=0,padx=9,pady=5,
                       command=self._update_follow_indicator,
                       bg=ENTRY,fg=TEXT,selectcolor=ENTRY,
                       activebackground=CARD,activeforeground=TEXT)
        self.loghead_follow_toggle.pack(side="right",padx=12)
        self.log_tabs.bind("<<NotebookTabChanged>>",self._log_tab_changed)
        self._update_follow_indicator()
        self.log_filter_display=tk.StringVar(value="已拉取")
        self.log_filter_box=ttk.Combobox(loghead,textvariable=self.log_filter_display,
            values=("已拉取","已上传","未同步","全部"),width=11,state="readonly")
        self.log_filter_box.pack(side="right",padx=8)
        self.log_filter_box.bind("<<ComboboxSelected>>",lambda e:self.select_log_filter())

        self.status=tk.StringVar(value="A.sync v1.03 · 就绪")
        tk.Label(main,textvariable=self.status,bg=BG,fg=MUTED,
                 font=self.font(9),anchor="w").pack(
                 fill="x",padx=22,pady=(0,12))

    def _update_follow_indicator(self):
        if not hasattr(self,"loghead_follow_toggle") or not hasattr(self,"log_follow"):return
        active=self.log_follow.get()
        colors=PALETTES[self.theme.get()]
        self.loghead_follow_toggle.configure(
            selectcolor=colors["entry"],highlightthickness=0,
            text=("●  " if active else "○  ")+
                 ("自动跟随日志" if self.language.get()=="zh" else "Auto-follow"),
            bg=colors["entry"] if active else colors["card"],
            fg=colors["text"],activebackground=colors["entry"],
            activeforeground=colors["text"])

    def _schedule_selection_changed(self,event=None):
        self.schedule_action.set({"同步执行":"sync","仅预览":"preview",
                                  "Sync":"sync","Preview":"preview"}.get(
                                  self.schedule_display.get(),"sync"))
        self.schedule_changed(confirm=True)

    def _log_manual_scroll(self,event):
        self.log_follow.set(False)
        self._update_follow_indicator()

    def show_sponsor(self):
        dialog=tk.Toplevel(self.root)
        dialog.title("支持 A.sync")
        dialog.transient(self.root)
        dialog.geometry("480x300")
        dialog.minsize(390,260)
        dialog.configure(bg=PALETTES[self.theme.get()]["bg"])
        dialog.aera_theme=self.theme.get()
        colors=PALETTES[self.theme.get()]
        self.label(dialog,"支持软件开发",17,colors["accent"],True).pack(
            anchor="w",padx=26,pady=(25,12))
        message=("A.sync 是公开分发的同步工具，源码和内部方案暂不公开。\n\n"
                 "赞助是自愿支持，不影响软件功能、使用权限或更新。\n"
                 "当前尚未开通官方赞助渠道；请勿向不明账户付款。\n\n"
                 "项目与未来的赞助信息将以官方仓库公告为准。")
        self.label(dialog,message,10,colors["text"],justify="left",
                   wraplength=420).pack(anchor="w",padx=26)
        self.button(dialog,"查看项目仓库",lambda:self.open_project()).pack(
            anchor="w",padx=26,pady=16)

    def open_project(self):
        import webbrowser
        webbrowser.open("https://github.com/Aerastart/A.sycn")

    def toggle_theme(self):
        self.theme.set("light" if self.theme.get()=="dark" else "dark")
        self.apply_theme()
        self.save()

    def apply_theme(self):
        colors=PALETTES[self.theme.get()]
        self.root.aera_theme=self.theme.get()
        old=PALETTES["light" if self.theme.get()=="dark" else "dark"]
        roles={"bg":"bg","side":"side","card":"card","entry":"entry",
               "text":"text","muted":"muted","accent":"accent","green":"green"}
        swaps={old[key].lower():colors[key] for key in roles}
        # Include the original dark colors, as widgets are constructed in dark mode.
        swaps.update({globals()[key.upper()].lower():colors[key] for key in roles})
        swaps["#0d0e11"]=colors["log"]
        swaps["#3a3d46"]=colors["border"]
        swaps["#c9ced8"]=colors["text"]
        swaps["#10131a"]=colors["bg"]
        swaps["#334763"]=colors["accent"]
        swaps["#343b48"]=colors["border"]
        def recolor(widget):
            try:
                for opt in ("bg","fg","activebackground","activeforeground",
                            "selectcolor","insertbackground","highlightbackground",
                            "highlightcolor","selectbackground","selectforeground"):
                    if opt in widget.keys():
                        current=str(widget.cget(opt)).lower()
                        if current in swaps:
                            widget.configure(**{opt:swaps[current]})
                if isinstance(widget,tk.PanedWindow):
                    widget.configure(bg=colors["bg"])
            except (tk.TclError,KeyError):pass
            for child in widget.winfo_children():recolor(child)
        recolor(self.root)
        if hasattr(self,"schedule_toggle"):self.refresh_schedule_toggle()
        for widget in self.root.winfo_children():
            self._redraw_buttons(widget)
        self.root.configure(bg=colors["bg"])
        style=ttk.Style(self.root)
        style.configure("Aera.TNotebook",background=colors["bg"],borderwidth=0)
        style.configure("Aera.TNotebook.Tab",background=colors["side"],
                        foreground=colors["text"],padding=(9,4),
                        font=self.font(9,True))
        style.configure("Log.TNotebook",background=colors["bg"],borderwidth=0)
        style.configure("Log.TNotebook.Tab",background=colors["side"],
                        foreground=colors["text"],padding=(10,6),font=self.font(9,True))
        style.map("Log.TNotebook.Tab",foreground=[("selected",colors["text"]),("!selected",colors["text"])],
                  background=[("selected",colors["card"]),("!selected",colors["side"])],
                  padding=[("selected",(12,7)),("!selected",(10,6))])
        style.map("Aera.TNotebook.Tab",
                  background=[("selected",colors["card"])],
                  foreground=[("selected",colors["text"]),("!selected",colors["text"])])
        style.configure("TCombobox",fieldbackground=colors["entry"],
                        background=colors["card"],foreground=colors["text"],
                        arrowcolor=colors["text"],selectbackground=colors["muted"],
                        selectforeground=colors["bg"])
        style.map("TCombobox",fieldbackground=[("readonly",colors["entry"]),("focus",colors["entry"]),("!disabled",colors["entry"])],
                  foreground=[("readonly",colors["text"]),("focus",colors["text"]),("!disabled",colors["text"])],
                  background=[("active",colors["card"]),("readonly",colors["card"])],
                  selectbackground=[("readonly",colors["entry"]),("focus",colors["entry"])],
                  selectforeground=[("readonly",colors["text"]),("focus",colors["text"])])
        self.root.option_add("*TCombobox*Listbox.background",colors["entry"])
        self.root.option_add("*TCombobox*Listbox.foreground",colors["text"])
        self.root.option_add("*TCombobox*Listbox.selectBackground",colors["muted"])
        self.root.option_add("*TCombobox*Listbox.selectForeground",colors["text"])
        self._style_entry_widgets(self.root,colors)
        for combobox in (self.schedule_choice,self.log_filter_box):
            combobox.selection_clear()
        style.configure("Vertical.TScrollbar",background=colors["entry"],
                        troughcolor=colors["card"],arrowcolor=colors["text"])
        # Preserve semantic log colors in both themes.
        for widget in self.root.winfo_children():
            self._refresh_radio_options(widget)
        self._update_follow_indicator()
        for view in self.log_views.values():
            view.configure(fg="#ffffff" if self.theme.get()=="dark" else "#151d2a",
                           bg=colors["log"])
        for view in self.log_views.values():view.tag_config("DOWNLOAD",foreground="#1a1a1a" if self.theme.get()=="light" else "#f3f3f3")
        for view in self.log_views.values():view.tag_config("UPLOAD",foreground="#292929" if self.theme.get()=="light" else "#e2e2e2")
        for view in self.log_views.values():view.tag_config("KEEP",foreground="#444444" if self.theme.get()=="light" else "#cfcfcf")
        for view in self.log_views.values():view.tag_config("SKIP",foreground="#333333" if self.theme.get()=="light" else "#f0f0f0")
        for view in self.log_views.values():view.tag_config("ERROR",foreground="#111111" if self.theme.get()=="light" else "#ffffff")
        for view in self.log_views.values():view.tag_config("CONFLICT",foreground="#111111" if self.theme.get()=="light" else "#ffffff")
        for view in self.log_views.values():view.tag_config("WARNING",foreground="#555555" if self.theme.get()=="light" else "#d0d0d0")

    def _style_entry_widgets(self,widget,colors):
        if type(widget) is tk.Entry:
            widget.configure(bg=colors["entry"],fg=colors["text"],
                insertbackground=colors["text"],readonlybackground=colors["entry"],
                highlightthickness=0,highlightbackground=colors["border"],highlightcolor=colors["muted"],
                disabledforeground=colors["muted"])
        for child in widget.winfo_children():self._style_entry_widgets(child,colors)

    def _refresh_radio_options(self,widget):
        if hasattr(widget,"_radio_refresh"):
            widget._radio_refresh()
        for child in widget.winfo_children():
            self._refresh_radio_options(child)

    def _redraw_buttons(self,widget):
        if isinstance(widget,RoundedButton):widget.redraw()
        for child in widget.winfo_children():self._redraw_buttons(child)

    def on_resize(self,event):
        # Tk handles geometry natively; repeated redraw on resize caused stutter.
        return

    def refresh_schedule_toggle(self):
        colors=PALETTES[self.theme.get()]
        enabled=self.auto.get()
        self.schedule_toggle.configure(
            text=("● 开启定时" if enabled else "○ 关闭定时") if self.language.get()=="zh" else ("● Timer ON" if enabled else "○ Timer OFF"),
            bg=colors["accent"] if enabled else colors["entry"],
            fg=colors["bg"] if enabled else colors["text"])

    def toggle_schedule(self,event=None):
        self.auto.set(not self.auto.get())
        self.schedule_changed(confirm=True)

    def schedule_changed(self,confirm=False):
        if self._loading_settings:return
        self._schedule_next=None
        if confirm and self.auto.get() and self.schedule_action.get()=="sync":
            if not messagebox.askyesno("启用自动同步 / Enable automatic sync",
                    "定时同步会按当前策略自动上传或覆盖文件，且不再逐次询问。确认启用？"):
                self.auto.set(False)
        root=self.selected.get()
        profile=next((p for p in self.profiles if p.get("root")==root),None)
        if profile is None:
            if self.auto.get():
                self.auto.set(False)
                messagebox.showwarning("请先选择仓库","定时同步属于单个仓库，请先保存并选择仓库。")
            return
        profile["auto"]=self.auto.get()
        profile["interval"]=self.interval.get()
        profile["schedule_action"]=self.schedule_action.get()
        self._schedule_deadlines.pop(root,None)
        self.save()

    def toggle_language(self):
        self.language.set("en" if self.language.get()=="zh" else "zh")
        self.apply_language()
        self.save()

    def apply_language(self):
        translations={
            "策略同步工作台":"Policy sync workbench",
            "仓库 / WORKSPACES":"Repositories / WORKSPACES",
            "▾ 仓库 / WORKSPACES":"▾ Repositories / WORKSPACES",
            "＋ 批量添加":"＋ Batch add","⚙ 设置 / Settings":"⚙ Settings",
            "＋ 保存仓库":"＋ Save repository","移除选中仓库":"Remove selected",
            "同步工作台":"Sync workbench","执行同步":"Run sync",
            "预览差异":"Preview","赞助":"Support","黑 / 白":"Dark / Light",
            "仓库连接":"Repository","策略与脚本":"Policies & scripts",
            "任务输出":"Task log","当前仓库":"Current repository",
            "本地目录":"Local folder","Git 远端":"Git remote",
            "分支":"Branch","浏览":"Browse","保存当前仓库":"Save repository",
            "全局预览":"Preview all","全局同步":"Sync all",
            "首次请使用隔离测试仓库；默认不传播删除。":"Use a test repository first; deletions are not propagated.",
            "一键策略预设":"Policy presets","云端覆盖本地":"Cloud overwrites local",
            "本地覆盖云端":"Local overwrites cloud",
            "仅拉取云端独有":"Download cloud-only",
            "仅推送本地独有":"Upload local-only",
            "安全双向同步":"Safe two-way sync",
            "双向保留独有":"Keep unique files",
            "同步方向":"Sync direction","双向 Both":"Both directions",
            "仅拉取 Pull":"Pull only","仅推送 Push":"Push only",
            "同名文件覆盖":"Same-file conflicts",
            "安全冲突保护":"Safe / no overwrite",
            "本地优先":"Prefer local","云端优先":"Prefer cloud",
            "本地独有文件":"Local-only files","上传云端":"Upload",
            "保留本地":"Keep local","云端独有文件":"Cloud-only files",
            "下载本地":"Download","保留云端":"Keep cloud",
            "不传播删除":"Never propagate deletion",
            "保存策略":"Save policy","生成双击脚本":"Generate double-click script",
            "定时同步 / Schedule":"Scheduled sync","秒":"seconds",
            "同步执行日志":"Sync activity log","清空":"Clear",
            "自动跟随最新日志":"Auto-follow log","中文 / EN":"中文 / EN"
        }
        reverse={v:k for k,v in translations.items()}
        target=translations if self.language.get()=="en" else reverse
        def walk(widget):
            if hasattr(widget,"_radio_label"):
                widget._radio_label=target.get(widget._radio_label,widget._radio_label)
                widget._radio_refresh()
            if isinstance(widget,RoundedButton):
                widget.caption=target.get(widget.caption,widget.caption)
                widget.redraw()
            elif "text" in widget.keys():
                current=widget.cget("text")
                if isinstance(current,str) and current in target:
                    widget.configure(text=target[current])
            for child in widget.winfo_children():walk(child)
        walk(self.root)
        for index in range(self.tabs.index("end")):
            label=self.tabs.tab(index,"text")
            self.tabs.tab(index,text=target.get(label,label))
        log_labels={"zh":("已拉取 / Downloaded","已上传 / Uploaded","未同步 / Pending","全部 / All"),
                    "en":("Downloaded","Uploaded","Pending","All")}
        for index,title in enumerate(log_labels[self.language.get()]):
            self.log_tabs.tab(index,text=title)
        self.schedule_display.set(("同步执行" if self.schedule_action.get()=="sync" else "仅预览") if self.language.get()=="zh" else ("Sync" if self.schedule_action.get()=="sync" else "Preview"))
        self.schedule_choice.configure(values=("同步执行","仅预览") if self.language.get()=="zh" else ("Sync","Preview"))
        self.log_filter_display.set({"download":"已拉取","upload":"已上传","pending":"未同步","all":"全部"}[self.log_filter.get()] if self.language.get()=="zh" else {"download":"Downloaded","upload":"Uploaded","pending":"Pending","all":"All"}[self.log_filter.get()])
        self.log_filter_box.configure(values=("已拉取","已上传","未同步","全部") if self.language.get()=="zh" else ("Downloaded","Uploaded","Pending","All"))
        self._update_follow_indicator()
        self.status.set("A.sync v1.05 · Ready" if self.language.get()=="en"
                        else "A.sync v1.05 · 就绪")

    def select_preset(self,choice):
        self.preset(choice)
        self.preset_choice=choice
        self.update_preset_buttons()

    def match_preset(self):
        values=(self.mode.get(),self.policy.get(),self.local_only.get(),self.remote_only.get())
        options={"cloud":("pull","remote_wins","keep","download"),
                 "local":("push","local_wins","upload","keep"),
                 "pull_unique":("pull","local_wins","keep","download"),
                 "push_unique":("push","remote_wins","upload","keep"),
                 "safe_both":("both","safe","upload","download"),
                 "keep_both":("both","safe","keep","keep")}
        return next((key for key,value in options.items() if values==value),None)

    def update_preset_buttons(self):
        for key,button in self.preset_buttons.items():
            button.primary=(key==self.preset_choice)
            button.redraw()

    def preset(self,choice):
        presets={
            "cloud":("pull","remote_wins","keep","download"),
            "local":("push","local_wins","upload","keep"),
            "pull_unique":("pull","local_wins","keep","download"),
            "push_unique":("push","remote_wins","upload","keep"),
            "safe_both":("both","safe","upload","download"),
            "keep_both":("both","safe","keep","keep")
        }
        mode,policy,local_only,remote_only=presets[choice]
        self.mode.set(mode)
        self.policy.set(policy)
        self.local_only.set(local_only)
        self.remote_only.set(remote_only)
        self.status.set("已选择策略："+choice)

    def browse(self):
        folder=filedialog.askdirectory()
        if folder:self.path.set(folder)

    def settings(self):
        return dict(root=self.path.get().strip(),remote=self.remote.get().strip(),
                    branch=self.branch.get().strip(),mode=self.mode.get(),
                    policy=self.policy.get(),local_only=self.local_only.get(),
                    remote_only=self.remote_only.get())

    def save_policy(self):
        root=self.selected.get()
        profile=next((p for p in self.profiles if p.get("root")==root),None)
        if profile is None:
            messagebox.showwarning("未选择仓库","请先保存或选择一个仓库，再保存策略。")
            return
        for key in ("mode","policy","local_only","remote_only"):
            profile[key]=getattr(self,key).get()
        self.save()
        self.status.set("当前仓库策略已保存")

    def save(self):
        try:
            HOME.mkdir(parents=True,exist_ok=True)
            data=self.settings()
            data.update(profiles=self.profiles,policy=self.policy.get(),
                        local_only=self.local_only.get(),remote_only=self.remote_only.get(),
                        interval=self.interval.get(),auto=self.auto.get(),theme=self.theme.get(),
                        language=self.language.get(),schedule_action=self.schedule_action.get(),
                        repo_density=self.repo_density.get(),repo_expanded=self.repo_expanded.get(),
                        sidebar_width=self.sidebar_width,
                        confirm_delete=self.confirm_delete.get())
            tmp=CONFIG.with_suffix(".tmp")
            tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
            os.replace(tmp,CONFIG)
            self.status.set("配置已保存")
        except Exception as e:messagebox.showerror("保存失败",str(e))

    def load(self):
        if not CONFIG.exists():return
        self._loading_settings=True
        try:
            data=json.loads(CONFIG.read_text(encoding="utf-8"))
            self.repo_density.set(data.get("repo_density","normal"))
            self.sidebar_width=max(125,min(340,int(data.get("sidebar_width",160))))
            self.sidebar.configure(width=self.sidebar_width)
            self.confirm_delete.set(bool(data.get("confirm_delete",True)))
            self.repo_expanded.set(bool(data.get("repo_expanded",True)))
            if not self.repo_expanded.get():self.repo_holder.pack_forget()
            self.repo_toggle.caption=("▾ 仓库" if self.repo_expanded.get() else "▸ 仓库")
            self.repo_toggle.redraw()
            self.profiles=data.get("profiles",[])
            if not isinstance(self.profiles,list):self.profiles=[]
            self.refresh_profiles()
            self.path.set(data.get("root",""))
            self.remote.set(data.get("remote",""))
            self.branch.set(data.get("branch","main"))
            self.mode.set(data.get("mode","pull"))
            self.policy.set(data.get("policy","remote_wins"))
            self.local_only.set(data.get("local_only","keep"))
            self.remote_only.set(data.get("remote_only","download"))
            self.interval.set("60")
            self.auto.set(False)
            self.schedule_action.set("preview")
            self.language.set(data.get("language","zh") if data.get("language") in ("zh","en") else "zh")
            if self.language.get()=="en":self.apply_language()
            self.theme.set(data.get("theme","dark") if data.get("theme") in PALETTES else "dark")
            selected_root=self.path.get()
            if selected_root and any(p.get("root")==selected_root for p in self.profiles):
                self.choose_profile(next(i for i,p in enumerate(self.profiles) if p.get("root")==selected_root))
        except Exception as e:self.events.put("ERROR 配置读取失败："+str(e)+"\n")
        finally:self._loading_settings=False

    def refresh_profiles(self):
        for child in self.repo_container.winfo_children():child.destroy()
        scroll_position=self.repo_canvas.yview()[0] if self.repo_cards else 0.0
        self.repo_cards=[]
        gap=5 if self.repo_density.get()=="spacious" else 3
        for i,p in enumerate(self.profiles):
            name=Path(p.get("root","?")).name or p.get("root","?")
            selected=self.selected.get()==p.get("root","")
            card=RoundedButton(self.repo_container,name,
                               lambda index=i:self.choose_profile(index),
                               primary=selected,font=self.font(10 if selected else 9),
                               compact=True)
            card.pack(fill="x",padx=2,pady=gap)
            card.bind("<Button-3>",lambda event,index=i:self.show_repo_menu(event,index))
            card.bind("<ButtonPress-1>",lambda event,index=i:self.begin_repo_drag(event,index))
            card.bind("<B1-Motion>",self.drag_repo_motion)
            card.bind("<ButtonRelease-1>",self.end_repo_drag)
            self.repo_cards.append(card)
        self.repo_canvas.after_idle(lambda:self.repo_canvas.winfo_exists() and
            self.repo_canvas.yview_moveto(scroll_position))

    def begin_sidebar_resize(self,event):
        self._sidebar_drag_origin=event.x_root
        self._sidebar_drag_width=self.sidebar_width

    def resize_sidebar(self,event):
        if not hasattr(self,"_sidebar_drag_origin"):return
        width=max(125,min(340,self._sidebar_drag_width+event.x_root-self._sidebar_drag_origin))
        if width!=self.sidebar_width:
            self.sidebar_width=width
            self.sidebar.configure(width=width)

    def end_sidebar_resize(self,event):
        if hasattr(self,"_sidebar_drag_origin"):
            del self._sidebar_drag_origin
            self.save()

    def begin_repo_drag(self,event,index):
        self._repo_drag_index=index
        self._repo_drag_y=event.y_root
        self._repo_dragging=False
        self._repo_drop_index=index
        # Bind to the toplevel too: releasing outside a narrow repository card
        # must still complete the drag.
        self._repo_motion_binding=self.root.bind("<B1-Motion>",self.drag_repo_motion,add="+")
        self._repo_release_binding=self.root.bind("<ButtonRelease-1>",self.end_repo_drag,add="+")
        return "break"

    def _repo_drop_target(self,y_root):
        y=self.repo_canvas.canvasy(y_root-self.repo_canvas.winfo_rooty())
        for index,card in enumerate(self.repo_cards):
            if y<card.winfo_y()+card.winfo_height()/2:
                return index
        return max(0,len(self.repo_cards)-1)

    def drag_repo_motion(self,event):
        if not hasattr(self,"_repo_drag_index"):return
        if abs(event.y_root-self._repo_drag_y)>7:
            self._repo_dragging=True
        if not self._repo_dragging:return
        self._repo_drop_index=self._repo_drop_target(event.y_root)
        if self._drag_indicator is not None:
            self.repo_canvas.delete(self._drag_indicator)
        if self.repo_cards:
            card=self.repo_cards[self._repo_drop_index]
            y=card.winfo_y()
            y-=self.repo_canvas.canvasy(0)
            self._drag_indicator=self.repo_canvas.create_line(
                2,y,max(3,self.repo_canvas.winfo_width()-3),y,
                fill=PALETTES[self.theme.get()]["text"],width=2)

    def end_repo_drag(self,event):
        if not hasattr(self,"_repo_drag_index"):return
        i=self._repo_drag_index
        moved=self._repo_dragging or abs(event.y_root-self._repo_drag_y)>7
        j=self._repo_drop_target(event.y_root) if moved else i
        del self._repo_drag_index
        if self._repo_motion_binding:
            self.root.unbind("<B1-Motion>",self._repo_motion_binding)
        if self._repo_release_binding:
            self.root.unbind("<ButtonRelease-1>",self._repo_release_binding)
        if self._drag_indicator is not None:
            self.repo_canvas.delete(self._drag_indicator)
            self._drag_indicator=None
        if not moved:
            self.choose_profile(i)
        elif j!=i:
            self.profiles.insert(j,self.profiles.pop(i))
            self.refresh_profiles()
            self.save()
        return "break"

    def toggle_repo_list(self):
        self.repo_expanded.set(not self.repo_expanded.get())
        if self.repo_expanded.get():self.repo_holder.pack(fill="both",expand=True,padx=5,pady=6)
        else:self.repo_holder.pack_forget()
        self.repo_toggle.caption=("▾ 仓库" if self.repo_expanded.get() else "▸ 仓库")
        self.repo_toggle.redraw()
        self.save()

    def show_repo_menu(self,event,index):
        self._repo_menu_index=index
        try:self.repo_menu.tk_popup(event.x_root,event.y_root)
        finally:self.repo_menu.grab_release()

    def move_profile(self,direction):
        i=self._repo_menu_index
        if i is None or i<0 or i>=len(self.profiles):return
        j={"top":0,"up":max(0,i-1),"down":min(len(self.profiles)-1,i+1)}.get(direction,i)
        if i==j:return
        profile=self.profiles.pop(i)
        self.profiles.insert(j,profile)
        self.refresh_profiles()
        self.save()

    def open_repo_menu(self):
        self.choose_profile(self._repo_menu_index)

    def delete_repo_menu(self):
        self.remove_profile(self._repo_menu_index)

    def batch_add(self):
        # Native Windows directory picker supports only one directory.
        # Use it to locate a parent, then expose genuine Ctrl/Shift multi-select.
        folder=filedialog.askdirectory(title="选择 Git 仓库所在父目录")
        if not folder:return
        base=Path(folder)
        if (base/".git").exists():base=base.parent
        try:
            candidates=sorted(
                (p for p in base.iterdir() if p.is_dir() and (p/".git").exists()),
                key=lambda p:p.name.casefold())
        except OSError as exc:
            messagebox.showerror("扫描失败",str(exc))
            return
        if not candidates:
            messagebox.showinfo("未发现仓库","所选目录的直接子目录没有 Git 仓库")
            return
        colors=PALETTES[self.theme.get()]
        dialog=tk.Toplevel(self.root)
        dialog.title("批量添加仓库 · Ctrl / Shift 多选")
        dialog.geometry("510x460")
        dialog.configure(bg=colors["bg"])
        dialog.transient(self.root)
        self.label(dialog,"按 Ctrl / Shift 多选仓库，或点击「全选」",11,
                   colors["text"],True).pack(anchor="w",padx=18,pady=(16,8))
        frame=tk.Frame(dialog,bg=colors["bg"])
        frame.pack(fill="both",expand=True,padx=18,pady=5)
        scrollbar=tk.Scrollbar(frame)
        scrollbar.pack(side="right",fill="y")
        selection=tk.Listbox(frame,selectmode=tk.EXTENDED,exportselection=False,
            font=self.font(10),bg=colors["entry"],fg=colors["text"],
            selectbackground=colors["accent"],selectforeground=colors["bg"],
            highlightthickness=0,bd=0,yscrollcommand=scrollbar.set)
        selection.pack(side="left",fill="both",expand=True)
        scrollbar.configure(command=selection.yview)
        for candidate in candidates:selection.insert("end",candidate.name)
        selection.select_set(0,"end")
        actions=tk.Frame(dialog,bg=colors["bg"])
        actions.pack(fill="x",padx=18,pady=(8,16))
        self.button(actions,"全选",lambda:selection.select_set(0,"end"),
                    compact=True).pack(side="left",padx=(0,6))
        self.button(actions,"清空",lambda:selection.selection_clear(0,"end"),
                    compact=True).pack(side="left")
        def commit():
            import subprocess
            added=0
            skipped=0
            for index in selection.curselection():
                path=candidates[index]
                if any(p.get("root")==str(path) for p in self.profiles):
                    skipped+=1
                    continue
                creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0
                try:
                    result=subprocess.run(["git","-C",str(path),"remote","get-url","origin"],
                        capture_output=True,text=True,creationflags=creationflags,timeout=15)
                    if result.returncode:
                        skipped+=1
                        continue
                    remote=result.stdout.strip()
                    self.validate_remote(remote)
                except (OSError,ValueError,subprocess.TimeoutExpired):
                    skipped+=1
                    continue
                self.profiles.append(dict(root=str(path),remote=remote,branch="main",
                    mode="pull",policy="remote_wins",local_only="keep",remote_only="download"))
                added+=1
            self.refresh_profiles()
            self.save()
            dialog.destroy()
            messagebox.showinfo("批量添加",f"已添加 {added} 个仓库，跳过 {skipped} 个。")
        self.button(actions,"添加选中仓库",commit,primary=True,
                    compact=True).pack(side="right")

    def open_settings(self):
        dialog=tk.Toplevel(self.root)
        dialog.title("A.sync v1.03 · 个性化设置")
        dialog.geometry("420x320")
        dialog.configure(bg=PALETTES[self.theme.get()]["bg"])
        self.label(dialog,"个性化设置 / Preferences",15,PALETTES[self.theme.get()]["text"],True).pack(padx=20,pady=18)
        self.button(dialog,"切换黑白主题",self.toggle_theme,compact=True).pack(pady=5)
        self.button(dialog,"中文 / English",self.toggle_language,compact=True).pack(pady=5)
        self.label(dialog,"仓库间距 / Repository spacing",10,PALETTES[self.theme.get()]["text"]).pack(pady=5)
        density_display=tk.StringVar(value="紧凑" if self.repo_density.get()=="normal" else "宽松")
        spacing=ttk.Combobox(dialog,textvariable=density_display,
                             values=("紧凑","宽松") if self.language.get()=="zh" else ("Compact","Spacious"),state="readonly")
        spacing.pack()
        def set_density(event=None):
            self.repo_density.set("normal" if density_display.get() in ("紧凑","Compact") else "spacious")
            self.refresh_profiles()
            self.save()
        if self.language.get()=="en":density_display.set("Compact" if self.repo_density.get()=="normal" else "Spacious")
        spacing.bind("<<ComboboxSelected>>",set_density)
        tk.Checkbutton(dialog,text="删除仓库前确认 / Confirm removal",
            variable=self.confirm_delete,bg=PALETTES[self.theme.get()]["bg"],
            fg=PALETTES[self.theme.get()]["text"],command=self.save).pack(pady=10)

    def select_log_filter(self):
        key={"已拉取":"download","已上传":"upload","未同步":"pending","全部":"all",
             "Downloaded":"download","Uploaded":"upload","Pending":"pending","All":"all"}.get(self.log_filter_display.get(),"download")
        self.log_filter.set(key)
        if key in self.log_views:
            self.log_tabs.select(list(self.log_views).index(key))

    def add_profile(self):
        data=self.settings()
        if not data["root"] or not data["remote"]:
            messagebox.showerror("缺少配置","先填写本地目录和远端地址")
            return
        data.update(policy=self.policy.get(),local_only=self.local_only.get(),
                    remote_only=self.remote_only.get())
        existing=next((i for i,p in enumerate(self.profiles) if p.get("root")==data["root"]),None)
        if existing is None:
            data.update(auto=False,interval="60",schedule_action="preview")
            self.profiles.append(data)
        else:
            for key in ("auto","interval","schedule_action"):
                data[key]=self.profiles[existing].get(key,False if key=="auto" else ("60" if key=="interval" else "preview"))
            self.profiles[existing]=data
        self.selected.set(data["root"])
        self.refresh_profiles()
        self.save()

    def remove_profile(self,index=None):
        if index is not None and (index<0 or index>=len(self.profiles)):return
        current=self.profiles[index].get("root","") if index is not None else self.selected.get()
        if not current:return
        if self.confirm_delete.get() and not messagebox.askyesno(
            "确认删除仓库","仅从 A.sync 列表移除该仓库，不删除本地文件：\n"+current+"\n确定？"):
            return
        self.profiles=[p for p in self.profiles if p.get("root")!=current]
        self._schedule_deadlines.pop(current,None)
        if self.selected.get()==current:self.selected.set("")
        self.refresh_profiles()
        self.save()

    def choose_profile(self,index=None):
        if index is None or index<0 or index>=len(self.profiles):return
        p=self.profiles[index]
        self.selected.set(p.get("root",""))
        self.path.set(p.get("root",""))
        self.remote.set(p.get("remote",""))
        self.branch.set(p.get("branch","main"))
        self.mode.set(p.get("mode","pull"))
        self.policy.set(p.get("policy","remote_wins"))
        self.local_only.set(p.get("local_only","keep"))
        self.remote_only.set(p.get("remote_only","download"))
        self._loading_settings=True
        try:
            self.auto.set(bool(p.get("auto",False)))
            self.interval.set(str(p.get("interval","60")))
            self.schedule_action.set(p.get("schedule_action","preview"))
            self.schedule_display.set(("同步执行" if self.schedule_action.get()=="sync" else "仅预览") if self.language.get()=="zh" else ("Sync" if self.schedule_action.get()=="sync" else "Preview"))
        finally:
            self._loading_settings=False
        self.refresh_schedule_toggle()
        self.preset_choice=self.match_preset()
        self.update_preset_buttons()
        self.highlight_selected_profile()

    def highlight_selected_profile(self):
        if len(self.repo_cards)!=len(self.profiles):
            self.refresh_profiles()
            return
        for i,card in enumerate(self.repo_cards):
            active=self.selected.get()==self.profiles[i].get("root","")
            if card.primary!=active:
                card.primary=active
                card.font=self.font(10 if active else 9)
                card.redraw()

    def validate_remote(self,url):
        if not url or url.startswith("-"):raise ValueError("远端地址不能为空")
        if "://" in url:
            parsed=urlsplit(url)
            if parsed.username or parsed.password or parsed.query or parsed.fragment:
                raise ValueError("远端 URL 禁止包含凭据或查询参数")

    def start(self,preview,scheduled=False):
        if self.busy:return
        cfg=self.settings()
        try:self.validate_remote(cfg["remote"])
        except ValueError as e:messagebox.showerror("配置错误",str(e));return
        if not cfg["root"] or not Path(cfg["root"]).is_dir():
            messagebox.showerror("配置错误","请选择存在的本地仓库目录")
            return
        if not preview and not scheduled and not messagebox.askyesno("确认同步","将按当前策略执行实际 Git 上传或下载，覆盖模式可能替换已有文件。确认？"):
            return
        if not scheduled:self.save()
        self.busy=True
        self._preview_log=preview
        self.tabs.select(self.log_tab)
        self.status.set("运行中…")
        def worker():
            try:
                result=run(Config(**cfg),STATE,lambda line:self.events.put(line+"\n"),preview=preview)
                conflicts=sum(1 for a in result.values() if a=="CONFLICT")
                self.events.put(("WARNING 存在 "+str(conflicts)+" 个冲突未覆盖；请明确选择覆盖方向\n" if conflicts else "")+
                                "DONE "+("预览" if preview else "执行")+"完成，共 "+str(len(result))+" 项\n")
            except Exception as e:self.events.put("ERROR "+str(e)+"\n")
            finally:self.events.put(None)
        threading.Thread(target=worker,daemon=True).start()

    def start_all(self,preview):
        if self.busy:return
        if not self.profiles:
            messagebox.showerror("缺少仓库","先保存至少一个仓库")
            return
        if not preview and not messagebox.askyesno("确认全局同步","将依次同步所有已保存仓库，确认？"):
            return
        self.busy=True
        self._preview_log=preview
        self.tabs.select(self.log_tab)
        self.status.set("全局任务运行中…")
        profiles=list(self.profiles)
        def worker():
            try:
                for p in profiles:
                    self.events.put("REPOSITORY "+p.get("root","?")+"\n")
                    try:
                        self.validate_remote(p["remote"])
                        result=run(Config(**{k:p[k] for k in ("root","remote","branch","mode","policy","local_only","remote_only") if k in p}),STATE,
                                   lambda line:self.events.put(line+"\n"),preview=preview)
                        self.events.put("DONE "+str(len(result))+" 项\n")
                    except Exception as e:self.events.put("ERROR "+str(e)+"\n")
            finally:self.events.put(None)
        threading.Thread(target=worker,daemon=True).start()

    def generate_script(self):
        if self.busy:return
        cfg=self.settings()
        if not cfg["root"] or not Path(cfg["root"]).is_dir():
            messagebox.showerror("仓库路径","请选择存在的本地仓库")
            return
        try:self.validate_remote(cfg["remote"])
        except ValueError as error:
            messagebox.showerror("远端地址",str(error))
            return
        folder=filedialog.askdirectory(title="选择脚本生成位置")
        if not folder:return
        try:
            import shutil
            import sys
            source=(Path(sys.executable).resolve().parent if getattr(sys,"frozen",False)
                    else Path(__file__).resolve().parent)
            destination=Path(folder).resolve()
            required=("runner.py","engine.py","incremental.py","policy.py","remote_index.py")
            for name in required:
                if not (source/name).is_file():
                    raise FileNotFoundError("缺少同步模块："+name)
            outputs=[destination/name for name in required]
            outputs.extend((destination/"sync-policy.json",destination/"双击同步.bat"))
            existing=[str(p.name) for p in outputs if p.exists()]
            if existing and not messagebox.askyesno("覆盖生成文件",
                    "目标目录已有文件："+", ".join(existing)+"。确认覆盖？"):
                return
            destination.mkdir(parents=True,exist_ok=True)
            for name in required:
                if (source/name).resolve() != (destination/name).resolve():
                    shutil.copy2(source/name,destination/name)
            (destination/"sync-policy.json").write_text(
                json.dumps(cfg,ensure_ascii=False,indent=2),encoding="utf-8")
            script="""@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
  py -3 "%~dp0runner.py" --config "%~dp0sync-policy.json" --execute
) else (
  python "%~dp0runner.py" --config "%~dp0sync-policy.json" --execute
)
echo.
pause
"""
            (destination/"双击同步.bat").write_bytes(
                script.replace("\n","\r\n").encode("ascii"))
            self.events.put("DONE 已生成独立源码脚本包："+str(destination)+"\n")
            messagebox.showinfo("生成成功","已生成双击同步.bat、策略配置和所需同步模块。依赖 Python 和 Git。")
        except Exception as error:
            messagebox.showerror("生成失败",str(error))

    def _log_tab_changed(self,event=None):
        index=self.log_tabs.index(self.log_tabs.select())
        key=list(self.log_views)[index]
        # The checkbox follows the currently selected log page.
        self.log_follow=self.log_follow_vars[key]
        if hasattr(self,"loghead_follow_toggle"):
            self.loghead_follow_toggle.configure(variable=self.log_follow)
        self.log_scroll=self.log_scrollers[key]
        self.log=self.log_views[key]
        self.log_filter.set(key)

    def clear_logs(self):
        for view in self.log_views.values():view.delete("1.0","end")

    def _log_category(self,line):
        tag=line.split(" ",1)[0].upper()
        if tag=="DOWNLOAD":return "download"
        if tag=="UPLOAD":return "upload"
        if tag in ("KEEP","SKIP","CONFLICT","ERROR","WARNING"):return "pending"
        return None

    def _append_log(self,line):
        tag=line.split(" ",1)[0].upper()
        category=self._log_category(line)
        for key in ("all",category):
            if key is None:continue
            view=self.log_views[key]
            display=("[预览] " if self._preview_log and tag in ("DOWNLOAD","UPLOAD") else "")+line
            view.insert("end",display,tag if tag in view.tag_names() else ())
            if self.log_follow_vars[key].get():view.see("end")

    def poll(self):
        while True:
            try:item=self.events.get_nowait()
            except queue.Empty:break
            if item is None:
                self.busy=False
                self.status.set("就绪")
            else:self._append_log(item)
        self.root.after(120,self.poll)

    def tick(self):
        # Each saved repository has its own timer. Only one sync runs at once.
        import time
        now=time.monotonic()
        enabled={p.get("root") for p in self.profiles if p.get("auto")}
        for root in list(self._schedule_deadlines):
            if root not in enabled:self._schedule_deadlines.pop(root,None)
        for profile in self.profiles:
            root=profile.get("root")
            if not root or not profile.get("auto"):continue
            try:seconds=max(10,int(profile.get("interval",60)))
            except (TypeError,ValueError):seconds=60
            due=self._schedule_deadlines.setdefault(root,now+seconds)
            if now>=due and not self.busy:
                self._schedule_deadlines[root]=now+seconds
                self.start_scheduled_profile(dict(profile))
                break
        self.root.after(1000,self.tick)

    def start_scheduled_profile(self,profile):
        self.busy=True
        self._preview_log=profile.get("schedule_action","preview")!="sync"
        self.status.set("定时任务运行中："+str(profile.get("root","")))
        def worker():
            try:
                self.validate_remote(profile.get("remote",""))
                cfg={key:profile[key] for key in
                     ("root","remote","branch","mode","policy","local_only","remote_only") if key in profile}
                if not cfg.get("root") or not Path(cfg["root"]).is_dir():
                    raise ValueError("仓库本地目录不存在")
                self.events.put("REPOSITORY "+cfg["root"]+"\n")
                result=run(Config(**cfg),STATE,
                           lambda line:self.events.put(line+"\n"),preview=self._preview_log)
                self.events.put("DONE 定时任务完成，共 "+str(len(result))+" 项\n")
            except Exception as e:
                self.events.put("ERROR 定时任务失败："+str(e)+"\n")
            finally:self.events.put(None)
        threading.Thread(target=worker,daemon=True).start()

    def exit(self):
        if self.busy:
            messagebox.showwarning("正在执行","请等待同步任务结束后退出")
            return
        self.save()
        self.root.destroy()

if __name__=="__main__":
    window=tk.Tk()
    App(window)
    window.mainloop()
