import csv, hashlib
from pathlib import Path

def read_prediction_csv(path):
    path=Path(path); raw=path.read_bytes(); digest=hashlib.sha256(raw).hexdigest(); text=raw.decode('utf-8-sig',errors='replace')
    try: dialect=csv.Sniffer().sniff(text[:4096],delimiters=',;\t')
    except csv.Error: dialect=csv.excel
    return list(csv.DictReader(text.splitlines(),dialect=dialect)),digest
