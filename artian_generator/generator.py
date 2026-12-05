from datetime import datetime, timezone
import json
from .engine import WEAPONS, ATTRIBUTES, SKILL_ATTRIBUTES, base_rolls, skill_rolls, gogma_rolls, gogma_start_states, resolve_create_counts


def generate_all(db, seed, create_count, skill_counter, gogma_counter, counter_gate, bonus_count, skill_count, amendment_count, base_attribute="Dragon"):
    counts_by_wt=resolve_create_counts(create_count)
    generated_at=datetime.now(timezone.utc).isoformat()
    summary={"bonus_rows":0,"skill_rows":0,"gogma_rows":0,"weapons":len(WEAPONS),"attributes":len(SKILL_ATTRIBUTES)}
    with db.connect() as con:
        for wt, weapon in enumerate(WEAPONS):
            wt_create_count=counts_by_wt[wt]
            b=base_rolls(seed,wt,7,wt_create_count,bonus_count,base_attribute)
            for row in b:
                con.execute("""INSERT OR REPLACE INTO predictions
                    (engine_version,seed,stage,weapon,element_status,sequence_number,counter_value,result_json,generated_at)
                    VALUES(?,?,?,?,?,?,?,?,?)""",
                    ("GARP-0.9.4-bowgun-fix2-port1",seed,"base",weapon,base_attribute,row["sequence"],row["sequence"]-1,json.dumps(row),generated_at))
            summary["bonus_rows"]+=len(b)
            for attr,force,ui_idx in SKILL_ATTRIBUTES:
                seq=skill_rolls(seed,wt,attr,skill_counter,counter_gate,skill_count)
                for row in seq:
                    con.execute("""INSERT OR REPLACE INTO predictions
                        (engine_version,seed,stage,weapon,element_status,sequence_number,counter_value,result_json,generated_at)
                        VALUES(?,?,?,?,?,?,?,?,?)""",
                        ("GARP-0.9.4-bowgun-fix2-port1",seed,"skills",weapon,attr,row["sequence"],skill_counter+row["sequence"],json.dumps(row),generated_at))
                summary["skill_rows"]+=len(seq)
                # Gogma amendment stream starts from the first forged base-reinforcement value.
                base_packed,keep_packed=gogma_start_states(seed,wt,attr,wt_create_count,base_attribute,gogma_counter,counter_gate)
                for mode,stage,start_value,skip in (("reset","gogma_reset",base_packed,0),("keep","gogma_keep",keep_packed,10)):
                    amendments=gogma_rolls(seed,wt,attr,gogma_counter,counter_gate,start_value,amendment_count,mode,skip)
                    for row in amendments:
                        con.execute("""INSERT OR REPLACE INTO predictions
                            (engine_version,seed,stage,weapon,element_status,sequence_number,counter_value,result_json,generated_at)
                            VALUES(?,?,?,?,?,?,?,?,?)""",
                            ("GARP-0.9.4-bowgun-fix2-port1",seed,stage,weapon,attr,row["sequence"],gogma_counter+row["sequence"],json.dumps(row),generated_at))
                    summary["gogma_rows"]+=len(amendments)
    unique_counts=set(counts_by_wt.values())
    stored_create_count=next(iter(unique_counts)) if len(unique_counts)==1 else counts_by_wt
    db.set_setting("last_generation", {"seed":seed,"create_count":stored_create_count,"create_counts":{WEAPONS[wt]:c for wt,c in counts_by_wt.items()},"skill_counter":skill_counter,"gogma_counter":gogma_counter,"counter_gate":counter_gate,"bonus_count":bonus_count,"skill_count":skill_count,"amendment_count":amendment_count,"base_attribute":base_attribute,"generated_at":generated_at})
    return summary
