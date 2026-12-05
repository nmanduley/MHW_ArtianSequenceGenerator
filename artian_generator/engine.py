"""Faithful Python port of RNG routines in GARP 0.9.4-bowgun-fix2."""
from dataclasses import dataclass
from typing import Iterable

MASK = 0xFFFFFFFF
XOR_SEED = 0x00AC9365
ATTRIBUTES = [
    ("Fire", 1, 2), ("Water", 2, 3), ("Thunder", 4, 4),
    ("Ice", 3, 5), ("Dragon", 5, 6), ("Poison", 6, 7),
    ("Paralysis", 7, 8), ("Sleep", 8, 9), ("Blast", 9, 10),
]
# The game also has a no-element/None force (0); keep it as a skill variant.
SKILL_ATTRIBUTES = ATTRIBUTES + [("None", 0, 1)]
WEAPONS = [
    "Great Sword", "Sword & Shield", "Dual Blades", "Long Sword", "Hammer",
    "Hunting Horn", "Lance", "Gunlance", "Switch Axe", "Charge Blade",
    "Insect Glaive", "Bow", "Heavy Bowgun", "Light Bowgun",
]
WEAPON_CODES = {
    "Great Sword": "GS", "Sword & Shield": "SNS", "Dual Blades": "DB",
    "Long Sword": "LS", "Hammer": "Hammer", "Hunting Horn": "HH",
    "Lance": "Lance", "Gunlance": "GL", "Switch Axe": "SA",
    "Charge Blade": "CB", "Insect Glaive": "IG", "Bow": "Bow",
    "Heavy Bowgun": "HBG", "Light Bowgun": "LBG",
}


def resolve_create_counts(create_count):
    """Normalize a scalar int or per-weapon mapping/sequence into a 14-weapon dict."""
    if isinstance(create_count, dict):
        resolved = {}
        for wt, weapon in enumerate(WEAPONS):
            code = WEAPON_CODES[weapon]
            value = create_count.get(wt)
            if value is None:
                value = create_count.get(str(wt))
            if value is None:
                value = create_count.get(weapon)
            if value is None:
                value = create_count.get(code)
            if value is None:
                value = create_count.get("default", 0)
            resolved[wt] = max(0, int(value))
        return resolved
    if isinstance(create_count, (list, tuple)):
        if len(create_count) != len(WEAPONS):
            raise ValueError(f"Expected {len(WEAPONS)} per-weapon creation counts, got {len(create_count)}")
        return {wt: max(0, int(v)) for wt, v in enumerate(create_count)}
    scalar = max(0, int(create_count))
    return {wt: scalar for wt in range(len(WEAPONS))}
SET_SKILLS = [
    "Arkveld's Hunger", "Blangonga's Spirit", "Doshaguma's Might",
    "Ebony Odogaron's Power", "Fulgur Anjanath's Will", "Gogmapocalypse",
    "Gore Magala's Tyranny", "Gravios's Protection", "Guardian Arkveld's Vitality",
    "Jin Dahaad's Revolt", "Leviathan's Fury", "Mizutsune's Prowess",
    "Nu Udra's Mutiny", "Omega Resonance", "Rathalos's Flare",
    "Rey Dau's Voltage", "Seregios's Tenacity", "Soul of the Dark Knight",
    "Uth Duna's Cover", "Xu Wu's Vigor", "Zoh Shia's Pulse",
]
GROUP_SKILLS = [
    "Alluring Pelt", "Buttery Leathercraft", "Flexible Leathercraft",
    "Fortifying Pelt", "Guardian's Protection", "Guardian's Pulse",
    "Imparted Wisdom", "Lord's Favor", "Lord's Fury", "Lord's Soul",
    "Neopteron Alert", "Neopteron Camouflage", "Scale Layering", "Scaling Prowess",
]
SET_ORDER = [
    "Doshaguma's Might", "Rathalos's Flare", "Xu Wu's Vigor", "Gravios's Protection",
    "Blangonga's Spirit", "Ebony Odogaron's Power", "Fulgur Anjanath's Will",
    "Uth Duna's Cover", "Rey Dau's Voltage", "Nu Udra's Mutiny",
    "Jin Dahaad's Revolt", "Gore Magala's Tyranny", "Arkveld's Hunger",
    "Guardian Arkveld's Vitality", "Mizutsune's Prowess", "Zoh Shia's Pulse",
    "Leviathan's Fury", "Seregios's Tenacity", "Gogmapocalypse",
    "Soul of the Dark Knight", "Omega Resonance",
]
GROUP_ORDER = [
    "Neopteron Alert", "Neopteron Camouflage", "Flexible Leathercraft",
    "Buttery Leathercraft", "Scaling Prowess", "Scale Layering", "Fortifying Pelt",
    "Alluring Pelt", "Lord's Favor", "Lord's Fury", "Guardian's Pulse",
    "Guardian's Protection", "Imparted Wisdom", "Lord's Soul",
]


def u32(n): return int(n) & MASK

def rng_step(state):
    x, y, z, w = state
    t = u32(x ^ u32(x << 15))
    nw = u32(w ^ (w >> 21) ^ t ^ (t >> 4))
    return (y, z, w, nw)

def initialize_rng(seed):
    seed_state = u32(seed)
    x, y, z, w = 0x159A55E5, 0x1F123BB5, 0x05491333, 0x05491333
    for iteration in range(1, 101):
        mixed = u32((0x65AC9365 >> (seed_state & 3)) ^ seed_state)
        seed_state = u32(u32(mixed << 4) ^ u32(mixed << 3) ^ (mixed >> 3) ^ (mixed >> 4) ^ mixed)
        t = u32(seed_state ^ u32(seed_state << 15))
        nw = u32(z ^ (z >> 21) ^ t ^ (t >> 4))
        x, y, z, w = x, y, z, nw
        if iteration < 100: x, y, z = y, z, w
    return (x, y, z, w)

def attribute_force(name):
    if name in ("Raw", "None"): return 0
    for n, force, _ in ATTRIBUTES:
        if n == name: return force
    raise ValueError(f"Unknown attribute/status: {name}")

def base_pool(weapon_type, attribute):
    # Mirrors configured_base_reinforcement_pool() in the supplied Lua.
    if weapon_type in (12, 13): attribute = "Raw"  # Bowgun pool is raw-only
    if attribute == "Raw":
        limits, order = {6:5, 7:2, 8:5}, [6,7,8]
    else:
        limits, order = {4:5, 6:5, 7:2, 8:5}, [6,4,7,8]
    if weapon_type == 11: limits[7] = 0  # Bow: no sharpness
    if weapon_type == 13: limits[8] = 3  # LBG: affinity cap
    return [[bid, 0, limits[bid]] for bid in order if limits.get(bid, 0) > 0]

BASE_NAMES = {4:"Element Boost I", 6:"Attack Boost I", 7:"Sharpness Boost", 8:"Affinity Boost I"}

def base_rolls(seed, weapon_type, rarity=7, start_create_count=0, count=5000, attribute="Dragon"):
    pool0 = base_pool(weapon_type, attribute)
    rng = initialize_rng(u32(seed + weapon_type * 1000 + rarity) ^ XOR_SEED)
    for _ in range(max(0, start_create_count) * 10): rng = rng_step(rng)
    out=[]
    for seq in range(1, count+1):
        pool=[x[:] for x in pool0]; ids=[]
        for _ in range(5):
            if not pool: break
            rng=rng_step(rng); idx=(rng[3] % len(pool)); entry=pool[idx]
            ids.append(entry[0]); entry[1]+=1
            if entry[1] >= entry[2]: pool.pop(idx)
        # The Lua export advances another five states after each five-bonus forge.
        for _ in range(5): rng=rng_step(rng)
        names=[BASE_NAMES[i] for i in ids]
        if weapon_type in (12,13): names=["Capacity Boost" if bid==7 else name for bid,name in zip(ids,names)]
        out.append({"sequence":start_create_count+seq,"ids":ids,"bonuses":names})
    return out

def skill_type_from_index(index):
    set_idx=index//14
    group_idx=index%14
    if set_idx >= len(SET_ORDER): raise ValueError(index)
    # First set has a missing table type at group position 6; later blocks are 15 wide.
    if set_idx == 0:
        first_block=[1,2,3,4,5,7,8,9,10,11,12,13,14,15]
        skill_type=first_block[group_idx]
    else:
        block_start=16+(set_idx-1)*15
        skill_type=block_start+(14 if group_idx==13 else group_idx)
    for sn in SET_ORDER:
        for gn in GROUP_ORDER:
            si=SET_ORDER.index(sn)+1; gi=GROUP_ORDER.index(gn)+1
            if si==1: st=[1,2,3,4,5,7,8,9,10,11,12,13,14,15][gi-1]
            else:
                bs=16+(si-2)*15; st=bs+(14 if gi==14 else gi-1)
            if st==skill_type: return sn,gn
    return SET_ORDER[set_idx],GROUP_ORDER[group_idx]

def skill_rolls(seed, weapon_type, attribute, counter=0, counter_gate=0, count=5000, counter_is_next=True):
    """Return the current Gogma skill roll followed by subsequent rolls.

    The Lua mod displays the current roll in its UI but omits it from its CSV
    export.  The planner's generated sequence must therefore start with that
    current roll.  ``counter_is_next=False`` remains available for callers that
    explicitly want to begin at the following 10-state roll instead.
    """
    force=attribute_force(attribute)
    rng=initialize_rng(u32(weapon_type*1000+force+seed)^XOR_SEED)
    steps=0 if counter_gate < 0x36 else counter*10
    for _ in range(steps): rng=rng_step(rng)
    rng=rng_step(rng)
    out=[]
    for i in range(1,count+1):
        # The first result is the already-current UI roll; later results
        # advance through the next 10-state blocks as usual.
        if not (counter_is_next and i==1):
            for _ in range(10): rng=rng_step(rng)
        set_name,group_name=skill_type_from_index(rng[3]%294)
        out.append({"sequence":i,"set_skill":set_name,"group_skill":group_name,"combined":f"{set_name} / {group_name}"})
    return out

GOGMA_IDS=[8,12,15,9,13,16,11,14,6,10]
GOGMA_NAMES={6:"Sharpness Boost",8:"Attack Boost II",9:"Affinity Boost II",10:"Sharpness/Ammo Boost EX",11:"Element Boost II",12:"Attack Boost III",13:"Affinity Boost III",14:"Element Boost EX",15:"Attack Boost EX",16:"Affinity Boost EX"}
def gogma_pool(mode,current_id,selected_ids,weapon_type):
    if mode==1:
        if current_id in (8,12,15): candidates=[8,12,15]
        elif current_id in (9,13,16): candidates=[9,13,16]
        elif current_id in (11,14): candidates=[11,14]
        elif current_id in (6,10): candidates=[6,10]
        else: candidates=[]
    else: candidates=GOGMA_IDS
    counts={i:selected_ids.count(i) for i in set(selected_ids)}
    pool=[]
    for bid in candidates:
        penalty=80 if bid in (10,14,15,16) else 50
        weight=max(0,100-counts.get(bid,0)*penalty)
        unavailable=(weapon_type in (12,13) and bid in (11,14)) or (weapon_type==11 and bid in (6,10))
        if weight>0 and not unavailable: pool.append((bid,weight))
    return pool

def gogma_roll(rng,packed,mode,weapon_type):
    ids=[]; cur=int(packed)
    for _ in range(5): ids.append(cur%1000-1); cur//=1000
    selected=[]; result=0; mult=1
    for slot in range(5):
        pool=gogma_pool(mode,ids[slot],selected,weapon_type)
        rng=rng_step(rng)
        total=sum(w for _,w in pool)
        if total<=0: raise ValueError("Empty Gogma reinforcement pool")
        roll=rng[3]%total
        chosen=None
        for bid,weight in pool:
            if roll<weight: chosen=bid; break
            roll-=weight
        if chosen is None: raise ValueError("Gogma selection failed")
        selected.append(chosen); result+=(chosen+1)*mult; mult*=1000
    return rng,result,selected

def gogma_start_states(seed,weapon_type,attribute,create_count,base_attribute,gogma_counter,counter_gate):
    first=base_rolls(seed,weapon_type,7,create_count,1,base_attribute)[0]
    base_packed=sum(bid*(1000**slot) for slot,bid in enumerate(first["ids"]))
    first_reset=gogma_rolls(seed,weapon_type,attribute,gogma_counter,counter_gate,base_packed,1,"reset")
    return base_packed, first_reset[0]["packed"]

def gogma_rolls(seed,weapon_type,attribute,counter=0,counter_gate=0,start_packed=None,count=1000,mode="reset",initial_skip=0):
    if start_packed is None: raise ValueError("Gogma amendment generation requires the current packed reinforcement value from the mod export")
    force=attribute_force(attribute)
    rng=initialize_rng(u32(seed+weapon_type*1000+force)^XOR_SEED)
    steps=0 if counter_gate<0x23 else counter*10
    for _ in range(steps + initial_skip): rng=rng_step(rng)
    packed=int(start_packed); out=[]
    m=0 if mode.lower().startswith("reset") else 1
    for i in range(1,count+1):
        # Each amendment starts from the RNG stream position after the prior 10-state block.
        _,result,ids=gogma_roll(rng,packed,m,weapon_type)
        packed=result
        names=[GOGMA_NAMES[bid] for bid in ids]
        if weapon_type in (12,13): names=["Capacity Boost" if bid==6 else name for bid,name in zip(ids,names)]
        out.append({"sequence":i,"packed":packed,"ids":ids,"bonuses":names,"mode":"Reset" if m==0 else "Keep"})
        for _ in range(10): rng=rng_step(rng)
    return out
