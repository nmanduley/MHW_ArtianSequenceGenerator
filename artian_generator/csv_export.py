import csv
from pathlib import Path
from .engine import WEAPONS, WEAPON_CODES, ATTRIBUTES, SKILL_ATTRIBUTES, base_rolls, skill_rolls, gogma_rolls, gogma_start_states, resolve_create_counts

def export_all_csv(folder,seed,create_count,skill_counter,gogma_counter,counter_gate,bonus_count,skill_count,amendment_count,base_attribute):
    counts_by_wt=resolve_create_counts(create_count)
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    for wt,weapon in enumerate(WEAPONS):
        code=WEAPON_CODES[weapon]
        wt_create_count=counts_by_wt[wt]
        with (folder/f"{code}_Bonuses.csv").open("w",newline="",encoding="utf-8-sig") as f:
            w=csv.writer(f);w.writerow(["Weapon","Sequence","Recipe","Bonus 1","Bonus 2","Bonus 3","Bonus 4","Bonus 5"])
            for row in base_rolls(seed,wt,7,wt_create_count,bonus_count,base_attribute):w.writerow([weapon,row["sequence"],base_attribute,*row["bonuses"]])
        for attr,_,_ in SKILL_ATTRIBUTES:
            with (folder/f"{code}_Skills_{attr}.csv").open("w",newline="",encoding="utf-8-sig") as f:
                w=csv.writer(f);w.writerow(["Weapon","Attribute/Status","Sequence","Set Skill","Group Skill"])
                for row in skill_rolls(seed,wt,attr,skill_counter,counter_gate,skill_count):w.writerow([weapon,attr,row["sequence"],row["set_skill"],row["group_skill"]])
            base_packed,keep_packed=gogma_start_states(seed,wt,attr,wt_create_count,base_attribute,gogma_counter,counter_gate)
            for mode,start_value,skip in (("reset",base_packed,0),("keep",keep_packed,10)):
                with (folder/f"{code}_Gogma_{mode}_{attr}.csv").open("w",newline="",encoding="utf-8-sig") as f:
                    w=csv.writer(f);w.writerow(["Weapon","Attribute/Status","Sequence","Mode","Bonus 1","Bonus 2","Bonus 3","Bonus 4","Bonus 5","Packed value"])
                    for row in gogma_rolls(seed,wt,attr,gogma_counter,counter_gate,start_value,amendment_count,mode,skip):
                        w.writerow([weapon,attr,row["sequence"],row["mode"],*row["bonuses"],row["packed"]])
    return folder
