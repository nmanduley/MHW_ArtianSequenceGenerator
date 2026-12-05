import json, tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from .config import (
    APP_NAME, DB_FILENAME,
    DEFAULT_ROOT_DIR, DEFAULT_TEMPLATE,
    DEFAULT_JSON, DEFAULT_OUTPUT_DIR
)
from .db import Database
from .importer import read_prediction_csv
from .engine import ATTRIBUTES, WEAPONS, WEAPON_CODES, resolve_create_counts
from .workbook import build_sequence_workbook
from .generator import generate_all
from .csv_export import export_all_csv

AMAP = {
    0: "Raw", 1: "Raw", 2: "Fire", 3: "Water",
    4: "Thunder", 5: "Ice", 6: "Dragon",
    7: "Poison", 8: "Paralysis", 9: "Sleep",
    10: "Blast",
}


def parse_mod_json(d, current_counts=None):
    """Extract snapshot fields and per-weapon createCounts from GARP JSON."""
    existing = resolve_create_counts(current_counts if current_counts is not None else 0)
    raw_counts = d.get("createCounts")
    if isinstance(raw_counts, dict) and raw_counts:
        counts = dict(existing)
        for wt in range(len(WEAPONS)):
            val = raw_counts.get(str(wt))
            if val is None:
                val = raw_counts.get(wt)
            if val is not None:
                counts[wt] = max(0, int(val))
        note = "Loaded per-weapon createCounts for all weapons from JSON."
        warning = None
    elif "createCount" in d and d["createCount"] is not None:
        cc = max(0, int(d["createCount"]))
        wt_raw = d.get("weaponType")
        wt_idx = int(wt_raw) if wt_raw is not None else None
        if all(v == 0 for v in existing.values()):
            counts = {wt: cc for wt in range(len(WEAPONS))}
        else:
            counts = dict(existing)
            if wt_idx is not None and 0 <= wt_idx < len(WEAPONS):
                counts[wt_idx] = cc
        if wt_idx is not None and 0 <= wt_idx < len(WEAPONS):
            note = (
                f"Legacy JSON only includes createCount={cc} for {WEAPONS[wt_idx]}. "
                "Verify/adjust other weapons or update GARP.lua."
            )
        else:
            note = f"Legacy JSON provided a single createCount={cc}; verify per-weapon counts."
        warning = note
    else:
        counts = dict(existing)
        note = "JSON omitted createCount (Existing weapon mode). Verify per-weapon creation counts below."
        warning = note

    return {
        "baseSeed": str(d.get("baseSeed", "")),
        "skillCounter": int(d.get("skillCounter", 0)),
        "gogmaCounter": int(d.get("gogmaCounter", 0)),
        "counterGate": int(d.get("counterGate", 0)),
        "baseAttribute": AMAP.get(int(d["attribute"]), "Dragon") if "attribute" in d else None,
        "createCounts": counts,
        "note": note,
        "warning": warning,
    }


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME + " — GARP 0.9.4 port")
        self.geometry("860x850")
        self.minsize(800, 760)
        self.db=Database(Path(__file__).resolve().parents[1]/"data"/DB_FILENAME)
        self.source=tk.StringVar(value=str(DEFAULT_TEMPLATE) if DEFAULT_TEMPLATE.exists() else "")
        self.output=tk.StringVar(value=str(DEFAULT_OUTPUT_DIR))
        self.mod_json=tk.StringVar(value=str(DEFAULT_JSON) if DEFAULT_JSON.exists() else "")
        self.seed=tk.StringVar()
        self.create_counts=[tk.IntVar(value=0) for _ in WEAPONS]
        self.bulk_create_count=tk.IntVar(value=0)
        self.create_counts_note=tk.StringVar(value="Per-weapon creation counts (load JSON or enter manually).")
        self.skill_counter=tk.IntVar(value=0); self.gogma_counter=tk.IntVar(value=0); self.counter_gate=tk.IntVar(value=0)
        self.bonus_n=tk.IntVar(value=300); self.skill_n=tk.IntVar(value=300); self.amendment_n=tk.IntVar(value=300); self.base_attribute=tk.StringVar(value="Dragon")
        self._ui(); self._status()

    def _ui(self):
        root=ttk.Frame(self,padding=12); root.pack(fill="both",expand=True)
        ttk.Label(root,text="MHW Artian Sequence Generator",font=("Segoe UI",18,"bold")).pack(anchor="w")
        ttk.Label(root,text="Python port of Gogma Artian Roll Planner 0.9.4-bowgun-fix2",foreground="#555").pack(anchor="w",pady=(0,8))
        f=ttk.LabelFrame(root,text="Workbook and output"); f.pack(fill="x",pady=4)
        self._path_row(f,"Template Excel file",self.source,self._browse_source)
        self._path_row(f,"Output folder",self.output,self._browse_output,directory=True)
        f=ttk.LabelFrame(root,text="RNG save snapshot — load GogmaWebCalculatorValues.json"); f.pack(fill="x",pady=4)
        g=ttk.Frame(f); g.pack(fill="x",padx=10,pady=(6,4))
        vals=[("Base seed",self.seed), ("Skill counter",self.skill_counter), ("Gogma counter",self.gogma_counter), ("Counter gate",self.counter_gate)]
        for cc,(label,var) in enumerate(vals):
            ttk.Label(g,text=label).grid(row=0,column=cc,sticky="w",padx=6,pady=(2,0))
            ttk.Entry(g,textvariable=var,width=18).grid(row=1,column=cc,sticky="ew",padx=6,pady=(0,4))
            g.columnconfigure(cc,weight=1)

        cc_frame=ttk.LabelFrame(f,text="Per-weapon Artian creation counts (createCount)")
        cc_frame.pack(fill="x",padx=10,pady=(2,8))
        grid=ttk.Frame(cc_frame); grid.pack(fill="x",padx=8,pady=(4,4))
        for wt, weapon in enumerate(WEAPONS):
            rr, cc = divmod(wt, 7)
            ttk.Label(grid, text=WEAPON_CODES[weapon]).grid(row=rr*2, column=cc, sticky="w", padx=4, pady=(2, 0))
            ttk.Entry(grid, textvariable=self.create_counts[wt], width=8).grid(row=rr*2+1, column=cc, sticky="ew", padx=4, pady=(0, 4))
        for col in range(7):
            grid.columnconfigure(col, weight=1)
        bulk_row=ttk.Frame(cc_frame); bulk_row.pack(fill="x",padx=8,pady=(0,4))
        ttk.Label(bulk_row,text="Set all weapons:").pack(side="left")
        ttk.Entry(bulk_row,textvariable=self.bulk_create_count,width=8).pack(side="left",padx=(6,6))
        ttk.Button(bulk_row,text="Apply to all",command=self._apply_all_create_counts).pack(side="left")
        ttk.Label(bulk_row,textvariable=self.create_counts_note,foreground="#555",wraplength=500).pack(side="left",padx=(12,0))
        
        r = ttk.Frame(f)
        r.pack(fill="x", padx=10, pady=(0, 8))
        # Display the currently selected JSON path
        ttk.Entry(r, textvariable=self.mod_json).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(r, text="Load mod JSON…", command=self._load_json).pack(side="left")
        ttk.Label(r, text="Base reinforcement recipe:").pack(side="left", padx=(18, 5))
        ttk.Combobox(r, textvariable=self.base_attribute, values=["Raw"] + [a[0] for a in ATTRIBUTES], state="readonly", width=16).pack(side="left")
        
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
        ttk.Label(root,text="The template workbook is never overwritten. Generated workbook is a separate .xlsx (VBA macros are not copied).",foreground="#555",wraplength=730).pack(anchor="w",pady=(8,0))

    def _path_row(self,parent,label,var,command,directory=False):
        r=ttk.Frame(parent);r.pack(fill="x",padx=10,pady=7)
        ttk.Label(r,text=label,width=25).pack(side="left")
        ttk.Entry(r,textvariable=var).pack(side="left",fill="x",expand=True,padx=8)
        ttk.Button(r,text="Browse…",command=command).pack(side="right")   
        
    def _browse_source(self):
        p=filedialog.askopenfilename(
            initialdir=str(DEFAULT_TEMPLATE.parent if DEFAULT_TEMPLATE.parent.exists() else DEFAULT_ROOT_DIR),
            initialfile=DEFAULT_TEMPLATE.name,
            filetypes=[("Excel workbooks","*.xlsx *.xlsm")]
            )
        if p:
            self.source.set(p)
    def _browse_output(self):
        p=filedialog.askdirectory(
            initialdir=self.output.get() or str(DEFAULT_ROOT_DIR)
            )
        if p:
            self.output.set(p)    
    

    def _apply_all_create_counts(self):
        try:
            val = int(self.bulk_create_count.get())
        except (tk.TclError, ValueError):
            messagebox.showerror(APP_NAME, "Enter a non-negative integer for 'Set all weapons'.")
            return
        if val < 0:
            messagebox.showerror(APP_NAME, "Creation counts must be non-negative.")
            return
        for var in self.create_counts:
            var.set(val)
        self.create_counts_note.set(f"All 14 weapons set to createCount={val}.")

    def _current_create_counts(self):
        return {wt: int(var.get()) for wt, var in enumerate(self.create_counts)}

    def _load_json(self):
        p = filedialog.askopenfilename(initialdir=str(DEFAULT_JSON.parent), initialfile=DEFAULT_JSON.name,
        filetypes=[("JSON files", "*.json"),("All files", "*.*")])
        if not p:
            return
        self.mod_json.set(p)
        try:
            d = json.loads(Path(self.mod_json.get()).read_text(encoding="utf-8-sig"))
            parsed = parse_mod_json(d, self._current_create_counts())
            self.seed.set(parsed["baseSeed"])
            self.skill_counter.set(parsed["skillCounter"])
            self.gogma_counter.set(parsed["gogmaCounter"])
            self.counter_gate.set(parsed["counterGate"])
            for wt, count in parsed["createCounts"].items():
                self.create_counts[wt].set(count)
            self.create_counts_note.set(parsed["note"])
            if parsed["baseAttribute"] is not None:
                self.base_attribute.set(parsed["baseAttribute"])
            if parsed["warning"]:
                messagebox.showwarning(APP_NAME, f"Mod JSON loaded.\n\n{parsed['warning']}")
            else:
                messagebox.showinfo(APP_NAME, "Mod JSON loaded. Verify the values; the JSON is a save-state snapshot.")

        except Exception as e:
            messagebox.showerror(APP_NAME, str(e))

    def _generate(self):
        try:
            if not self.source.get():raise ValueError("Select your template workbook (e.g. input/MHW_Artian_Sequence_template.xlsx).")
            if not self.seed.get().strip():raise ValueError("Load GogmaWebCalculatorValues.json or enter the base seed.")
            seed=int(self.seed.get().strip(),0)
            counts_by_wt=self._current_create_counts()
            if min(*counts_by_wt.values(),self.skill_counter.get(),self.gogma_counter.get(),self.counter_gate.get(),self.bonus_n.get(),self.skill_n.get(),self.amendment_n.get())<0:raise ValueError("Counters and sequence lengths must be non-negative.")
            outdir=Path(self.output.get());outdir.mkdir(parents=True,exist_ok=True)
            xlsx=outdir/"MHW_Artian_Sequence_Tracker_Generated.xlsx"
            build_sequence_workbook(self.source.get(),xlsx,seed,counts_by_wt,self.skill_counter.get(),self.gogma_counter.get(),self.counter_gate.get(),self.bonus_n.get(),self.skill_n.get(),self.amendment_n.get(),self.base_attribute.get())
            summary=generate_all(self.db,seed,counts_by_wt,self.skill_counter.get(),self.gogma_counter.get(),self.counter_gate.get(),self.bonus_n.get(),self.skill_n.get(),self.amendment_n.get(),self.base_attribute.get())
            csv_dir=outdir/"Artian_Sequence_CSV"
            export_all_csv(csv_dir,seed,counts_by_wt,self.skill_counter.get(),self.gogma_counter.get(),self.counter_gate.get(),self.bonus_n.get(),self.skill_n.get(),self.amendment_n.get(),self.base_attribute.get())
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
