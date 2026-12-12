"""Pre-release source and launcher integrity checks (no user repositories)."""
import ast
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parent
MODULES=("app.py","engine.py","incremental.py","policy.py",
         "remote_index.py","runner.py")

class ReleaseIntegrityTests(unittest.TestCase):
    def test_python_sources_parse(self):
        for name in MODULES:
            with self.subTest(name=name):
                ast.parse((ROOT/name).read_text(encoding="utf-8"),filename=name)

    def test_gui_and_console_launchers_exist(self):
        bat=(ROOT/"A.sync.bat").read_text(encoding="utf-8")
        self.assertIn("app.py",bat)
        self.assertIn("pause",bat)
        self.assertTrue((ROOT/"launch_gui.vbs").is_file())
        self.assertIn("pyw -3",(ROOT/"launch_gui.vbs").read_text(encoding="utf-8"))

    def test_script_bundle_contains_dependencies(self):
        app=(ROOT/"app.py").read_text(encoding="utf-8")
        self.assertIn('required=("runner.py","engine.py","incremental.py","policy.py","remote_index.py")',app)
        self.assertIn('script="""@echo off',app)

    def test_hidden_git_subprocess(self):
        source=(ROOT/"engine.py").read_text(encoding="utf-8")
        self.assertIn("subprocess.CREATE_NO_WINDOW",source)
        self.assertIn("creationflags=flags",source)

    def test_gui_release_features(self):
        source=(ROOT/"app.py").read_text(encoding="utf-8")
        for required in ("class RoundedButton", "def toggle_theme",
                         "def show_sponsor", "def on_resize",
                         "ttk.Scrollbar", "log_follow", "def apply_theme"):
            with self.subTest(feature=required):
                self.assertIn(required,source)

    def test_asynclocalization_and_schedule(self):
        source=(ROOT/"app.py").read_text(encoding="utf-8")
        for required in ('root.title("A.sync  |  v1.05 · IGNORE-FIX")',
                         'def toggle_language(self):',
                         'def apply_language(self):',
                         'def schedule_changed(self,confirm=False):',
                         'def tick(self):',
                         'self.start(preview,scheduled=True)',
                         'self._loading_settings=True',
                         'self._loading_settings=False',
                         'fg="#ffffff"'):
            with self.subTest(feature=required):
                self.assertIn(required,source)

    def test_log_pages_and_compact_repository_cards(self):
        source=(ROOT/"app.py").read_text(encoding="utf-8")
        for required in ('"download","已拉取 / Downloaded"',
                         '"upload","已上传 / Uploaded"',
                         '"pending","未同步 / Pending"',
                         'self.log_tabs.select(0)',
                         'def _log_category(self,line):',
                         'def _append_log(self,line):',
                         'self.repo_cards=[]',
                         'card.pack(fill="x",padx=2,pady=gap)',
                         'compact=True'):
            with self.subTest(feature=required):
                self.assertIn(required,source)

    def test_v102_interface_features(self):
        source=(ROOT/"app.py").read_text(encoding="utf-8")
        for required in ('v1.05', 'def batch_add(self):',
                         'def show_repo_menu(self,event,index):',
                         'def open_settings(self):',
                         'def select_log_filter(self):',
                         'def toggle_repo_list(self):',
                         'def delete_repo_menu(self):',
                         'messagebox.askyesno(',
                         'row=i%2,column=i//2',
                         'def _round_rect(self,x1,y1,x2,y2,r,fill):',
                         'self.repo_body.pack(fill="both",expand=True)',
                         'selection=tk.Listbox(frame,selectmode=tk.EXTENDED,exportselection=False,',
                         'self.hover=True'):
            with self.subTest(feature=required):
                self.assertIn(required,source)

    def test_ui_regression_guards(self):
        source=(ROOT/"app.py").read_text(encoding="utf-8")
        required=(
            'sidebar=tk.Frame(shell,bg=SIDE,width=160)',
            'sidebar.pack_propagate(False)',
            'self.repo_toggle.caption=("▾ 仓库" if self.repo_expanded.get() else "▸ 仓库")',
            'self._repo_release_binding=self.root.bind("<ButtonRelease-1>",self.end_repo_drag,add="+")',
            'self._repo_drop_target(event.y_root)',
            'self.repo_canvas.yview_moveto(scroll_position)',
            'highlightthickness=0,highlightbackground=colors["border"]',
            'self.bind("<Configure>",self._configure_redraw)',
            'foreground=[("selected",colors["text"]),("!selected",colors["text"])]',
        )
        for expected in required:
            with self.subTest(expected=expected):
                self.assertIn(expected,source)
        self.assertIn('self.button(actionrow,"保存策略",self.save_policy)',source)
        self.assertIn('def save_policy(self):',source)
        self.assertIn('self.sidebar.configure(width=width)',source)
        self.assertIn('self.log_tabs=ttk.Notebook(logs,style="Log.TNotebook")',source)
        self.assertIn('self.mode.set(p.get("mode","pull"))',source)
        self.assertIn('profile["auto"]=self.auto.get()',source)
        self.assertIn('self.start_scheduled_profile(dict(profile))',source)
        self.assertIn('self.auto.set(bool(p.get("auto",False)))',source)
        self.assertNotIn('shell=tk.PanedWindow(',source)

if __name__=="__main__":
    unittest.main()
