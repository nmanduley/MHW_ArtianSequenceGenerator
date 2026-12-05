import json, tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from .config import (
    APP_NAME, DB_FILENAME,
    DEFAULT_ROOT_DIR, DEFAULT_XLSM,
    DEFAULT_JSON, DEFAULT_OUTPUT_DIR
)
from .db import Database
from .importer import read_prediction_csv
from .engine import ATTRIBUTES
from .workbook import build_sequence_workbook
from .generator import generate_all
from .csv_export import export_all_csv

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME + " — GARP 0.9.4 port")
        self.geometry("800x720")
        self.minsize(740,650)
        self.db=Database(Path(__file__).resolve().parents[1]/"data"/DB_FILENAME)
        self.source=tk.StringVar(); self.output=tk.StringVar(value=str(Path.home()/"Documents"))
        self.seed=tk.StringVar(); self.create_count=tk.IntVar(value=0); self.skill_counter=tk.IntVar(value=0); self.gogma_counter=tk.IntVar(value=0); self.counter_gate=tk.IntVar(value=0)
        self.bonus_n=tk.IntVar(value=300); self.skill_n=tk.IntVar(value=300); self.amendment_n=tk.IntVar(value=300); self.base_attribute=tk.StringVar(value="Dragon")
        self._ui(); self._status()

    def _ui(self):
        root=ttk.Frame(self,padding=16); root.pack(fill="both",expand=True)
        ttk.Label(root,text="MHW Artian Sequence Generator",font=("Segoe UI",19,"bold")).pack(anchor="w")
        ttk.Label(root,text="Python port of Gogma Artian Roll Planner 0.9.4-bowgun-fix2",foreground="#555").pack(anchor="w",pady=(0,12))
        f=ttk.LabelFrame(root,text="Workbook and output"); f.pack(fill="x",pady=6)
        self._path_row(f,"Original MHW_macro.xlsm",self.source,self._browse_source)
        self._path_row(f,"Output folder",self.output,self._browse_output,directory=True)
        f=ttk.LabelFrame(root,text="RNG save snapshot — load GogmaWebCalculatorValues.json"); f.pack(fill="x",pady=6)
        g=ttk.Frame(f); g.pack(fill="x",padx=10,pady=8)
        vals=[("Base seed",self.seed), ("Artian creation count",self.create_count), ("Skill counter",self.skill_counter), ("Gogma counter",self.gogma_counter), ("Counter gate",self.counter_gate)]
        for i,(label,var) in enumerate(vals):
            rr,cc=divmod(i,2); ttk.Label(g,text=label).grid(row=rr*2,column=cc,sticky="w",padx=6,pady=(3,0))
            ttk.Entry(g,textvariable=var,width=28).grid(row=rr*2+1,column=cc,sticky="ew",padx=6,pady=(0,5))
        g.columnconfigure(0,weight=1);g.columnconfigure(1,weight=1)
        r=ttk.Frame(f);r.pack(fill="x",padx=10,pady=(0,8))
        ttk.Button(r,text="Load mod JSON…",command=self._load_json).pack(side="left")
        ttk.Label(r,text="Base reinforcement recipe:").pack(side="left",padx=(18,5))
        ttk.Combobox(r,textvariable=self.base_attribute,values=["Raw"]+[a[0] for a in ATTRIBUTES],state="readonly",width=16).pack(side="left")
        f=ttk.LabelFrame(root,text="Generation length");f.pack(fill="x",pady=6)
        r=ttk.Frame(f);r.pack(fill="x",padx=10,pady=8)
        ttk.Label(r,text="Base rolls per weapon").pack(side="left")
        ttk.Spinbox(r,from_=1,to=100000,increment=100,textvariable=self.bonus_n,width=10).pack(side="left",padx=8)
        ttk.Label(r,text="Skill rolls per weapon / attribute").pack(side="left",padx=(20,5))
        ttk.Spinbox(r,from_=1,to=100000,increment=100,textvariable=self.skill_n,width=10).pack(side="left")
        r=ttk.Frame(f);r.pack(fill="x",padx=10,pady=(0,8))
        ttk.Label(r,text="Gogma amendments per mode / weapon / attribute").pack(side="left")
        ttk.Spinbox(r,from_=1,to=100000,increment=100,textvariable=self.amendment_n,width=10).pack(side="left",padx=8)
        ttk.Label(f,text="Generates 14 base bonus trackers, 140 skill sequences and 280 Gogma amendment streams (Reset + Keep).",wraplength=730).pack(anchor="w",padx=10,pady=(0,8))
        ttk.Button(root,text="GENERATE ALL SEQUENCES + EXCEL + CSV",command=self._generate).pack(fill="x",pady=8,ipady=8)
        f=ttk.LabelFrame(root,text="Import actual mod CSV for later validation");f.pack(fill="x",pady=6)
        ttk.Button(f,text="Import GARP prediction / observed CSV…",command=self._import_csv).pack(anchor="w",padx=10,pady=10)
        f=ttk.LabelFrame(root,text="Local SQLite database");f.pack(fill="x",pady=6)
        self.db_label=ttk.Label(f,text="",wraplength=730);self.db_label.pack(anchor="w",padx=10,pady=8)
        ttk.Button(f,text="Open database folder",command=self._open_db_folder).pack(anchor="e",padx=10,pady=(0,8))
        ttk.Label(root,text="The source .xlsm is never overwritten. Generated workbook is a separate .xlsx (VBA macros are not copied).",foreground="#555",wraplength=730).pack(anchor="w",pady=(8,0))

    def _path_row(self,parent,label,var,command,directory=False):
        r=ttk.Frame(parent);r.pack(fill="x",padx=10,pady=7)
        ttk.Label(r,text=label,width=25).pack(side="left")
        ttk.Entry(r,textvariable=var).pack(side="left",fill="x",expand=True,padx=8)
        ttk.Button(r,text="Browse…",command=command).pack(side="right")
    def _browse_source(self):
        p=filedialog.askopenfilename(filetypes=[("Excel workbooks","*.xlsm *.xlsx")]);
        if p:self.source.set(p)
    def _browse_output(self):
        p=filedialog.askdirectory();
        if p:self.output.set(p)
    def _load_json(self):
        p=filedialog.askopenfilename(filetypes=[("JSON files","*.json"),("All files","*.*")])
        if not p:return
        try:
            d=json.loads(Path(p).read_text(encoding="utf-8-sig"))
            self.seed.set(str(d.get("baseSeed","")))
            self.create_count.set(int(d.get("createCount",0)))
            self.skill_counter.set(int(d.get("skillCounter",0)))
            self.gogma_counter.set(int(d.get("gogmaCounter",0)))
            self.counter_gate.set(int(d.get("counterGate",0)))
            amap={0:"Raw",1:"Raw",2:"Fire",3:"Water",4:"Thunder",5:"Ice",6:"Dragon",7:"Poison",8:"Paralysis",9:"Sleep",10:"Blast"}
            if "attribute" in d:self.base_attribute.set(amap.get(int(d["attribute"]),"Dragon"))
            messagebox.showinfo(APP_NAME,"Mod JSON loaded. Verify the values; the JSON is a save-state snapshot.")
        except Exception as e:messagebox.showerror(APP_NAME,str(e))
    def _generate(self):
        try:
            if not self.source.get():raise ValueError("Select your original MHW_macro.xlsm workbook.")
            if not self.seed.get().strip():raise ValueError("Load GogmaWebCalculatorValues.json or enter the base seed.")
            seed=int(self.seed.get().strip(),0)
            if min(self.create_count.get(),self.skill_counter.get(),self.gogma_counter.get(),self.counter_gate.get(),self.bonus_n.get(),self.skill_n.get(),self.amendment_n.get())<0:raise ValueError("Counters and sequence lengths must be non-negative.")
            outdir=Path(self.output.get());outdir.mkdir(parents=True,exist_ok=True)
            xlsx=outdir/"MHW_Artian_Sequence_Tracker_Generated.xlsx"
            build_sequence_workbook(self.source.get(),xlsx,seed,self.create_count.get(),self.skill_counter.get(),self.gogma_counter.get(),self.counter_gate.get(),self.bonus_n.get(),self.skill_n.get(),self.amendment_n.get(),self.base_attribute.get())
            summary=generate_all(self.db,seed,self.create_count.get(),self.skill_counter.get(),self.gogma_counter.get(),self.counter_gate.get(),self.bonus_n.get(),self.skill_n.get(),self.amendment_n.get(),self.base_attribute.get())
            csv_dir=outdir/"Artian_Sequence_CSV"
            export_all_csv(csv_dir,seed,self.create_count.get(),self.skill_counter.get(),self.gogma_counter.get(),self.counter_gate.get(),self.bonus_n.get(),self.skill_n.get(),self.amendment_n.get(),self.base_attribute.get())
            messagebox.showinfo(APP_NAME,f"Generation complete.\n\n{summary['bonus_rows']:,} base reinforcement rows\n{summary['skill_rows']:,} Gogma skill rows\n\nExcel: {xlsx}\nCSV folder: {csv_dir}\nSQLite: {self.db.path}")
            self._status()
        except Exception as e:messagebox.showerror(APP_NAME,str(e))
    def _import_csv(self):
        p=filedialog.askopenfilename(filetypes=[("CSV files","*.csv"),("All files","*.*")])
        if not p:return
        try:
            rows,digest=read_prediction_csv(p);iid=self.db.import_rows(p,rows,digest);self._status()
            messagebox.showinfo(APP_NAME,f"Imported {len(rows)} rows into SQLite (import #{iid}).")
        except Exception as e:messagebox.showerror(APP_NAME,str(e))
    def _status(self):
        with self.db.connect() as con:
            imports=con.execute("SELECT COUNT(*) FROM imports").fetchone()[0]
            rows=con.execute("SELECT COUNT(*) FROM source_rows").fetchone()[0]
            predictions=con.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]
        self.db_label.configure(text=f"Database: {self.db.path}\nCSV imports: {imports} • Imported rows: {rows:,} • Generated predictions: {predictions:,}")
    def _open_db_folder(self):
        import os,sys,subprocess
        folder=str(self.db.path.parent)
        if sys.platform=="win32":os.startfile(folder)
        elif sys.platform=="darwin":subprocess.Popen(["open",folder])
        else:subprocess.Popen(["xdg-open",folder])
def main():App().mainloop()
