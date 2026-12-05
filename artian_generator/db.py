import sqlite3, json
from pathlib import Path
from datetime import datetime, timezone

SCHEMA='''
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL,updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS imports(id INTEGER PRIMARY KEY AUTOINCREMENT,filename TEXT NOT NULL,imported_at TEXT NOT NULL,row_count INTEGER NOT NULL DEFAULT 0,sha256 TEXT,source_type TEXT NOT NULL DEFAULT 'mod_csv');
CREATE TABLE IF NOT EXISTS source_rows(id INTEGER PRIMARY KEY AUTOINCREMENT,import_id INTEGER NOT NULL REFERENCES imports(id) ON DELETE CASCADE,row_number INTEGER NOT NULL,stage TEXT,weapon TEXT,element_status TEXT,sequence_number INTEGER,counter_value INTEGER,predicted_result TEXT,raw_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_source_rows_lookup ON source_rows(stage,weapon,element_status,sequence_number);
CREATE TABLE IF NOT EXISTS observations(id INTEGER PRIMARY KEY AUTOINCREMENT,stage TEXT NOT NULL,weapon TEXT NOT NULL,element_status TEXT NOT NULL DEFAULT '',sequence_number INTEGER NOT NULL,slot_number INTEGER,actual_result TEXT NOT NULL,notes TEXT DEFAULT '',observed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS validations(id INTEGER PRIMARY KEY AUTOINCREMENT,stage TEXT NOT NULL,weapon TEXT NOT NULL,element_status TEXT NOT NULL DEFAULT '',sequence_number INTEGER NOT NULL,predicted_result TEXT NOT NULL,actual_result TEXT NOT NULL,is_match INTEGER NOT NULL,checked_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS predictions(
 id INTEGER PRIMARY KEY AUTOINCREMENT,engine_version TEXT NOT NULL,seed INTEGER NOT NULL,
 stage TEXT NOT NULL,weapon TEXT NOT NULL,element_status TEXT NOT NULL DEFAULT '',
 sequence_number INTEGER NOT NULL,counter_value INTEGER,result_json TEXT NOT NULL,generated_at TEXT NOT NULL,
 UNIQUE(engine_version,seed,stage,weapon,element_status,sequence_number,counter_value));
'''

class Database:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as con:con.executescript(SCHEMA)
    def connect(self):
        con=sqlite3.connect(self.path);con.row_factory=sqlite3.Row;return con
    def set_setting(self,key,value):
        with self.connect() as con:
            con.execute('''INSERT INTO settings(key,value,updated_at) VALUES(?,?,?)
              ON CONFLICT(key) DO UPDATE SET value=excluded.value,updated_at=excluded.updated_at''',
              (key,json.dumps(value),datetime.now(timezone.utc).isoformat()))
    def import_rows(self,filename,rows,sha256=None):
        now=datetime.now(timezone.utc).isoformat()
        with self.connect() as con:
            cur=con.execute('INSERT INTO imports(filename,imported_at,row_count,sha256) VALUES(?,?,?,?)',(Path(filename).name,now,len(rows),sha256));iid=cur.lastrowid
            for i,row in enumerate(rows,1):
                low={str(k).strip().lower():v for k,v in row.items()}
                def pick(*keys):
                    for k in keys:
                        if k in low and low[k] not in (None,''):return low[k]
                def toint(v):
                    try:return int(v)
                    except (TypeError,ValueError):return None
                con.execute('''INSERT INTO source_rows(import_id,row_number,stage,weapon,element_status,sequence_number,counter_value,predicted_result,raw_json) VALUES(?,?,?,?,?,?,?,?,?)''',
                  (iid,i,str(pick('stage') or ''),str(pick('weapon','weapon type') or ''),str(pick('element','status','element/status') or ''),toint(pick('sequence','roll','weapon number','forge')),toint(pick('counter','creation counter','rng counter')),str(pick('predicted result','result','skills') or ''),json.dumps(row,ensure_ascii=False,default=str)))
        return iid
