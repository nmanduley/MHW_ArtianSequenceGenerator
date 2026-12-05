from pathlib import Path
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from .config import WEAPONS

def build_workbook(source_path, output_path):
    source_path, output_path = Path(source_path), Path(output_path)
    if not source_path.exists(): raise FileNotFoundError(source_path)
    # Separate .xlsx output: source template workbook remains untouched (VBA macros are not copied).
    wb=load_workbook(source_path,keep_vba=False,data_only=False)
    bonus_template=wb['DB Bonuses']; skill_template=wb['DB Skills']
    for code,fullname in WEAPONS:
        for suffix,template,is_bonus in [('Bonuses',bonus_template,True),('Skills',skill_template,False)]:
            name=f'{code} {suffix}'
            if name not in wb.sheetnames:
                ws=wb.copy_worksheet(template); ws.title=name; _clear_tracker_rows(ws,is_bonus)
            wb[name].sheet_properties.tabColor='4472C4'
            wb[name].sheet_view.showGridLines=False
    if 'Generation Settings' not in wb.sheetnames:
        ws=wb.create_sheet('Generation Settings'); _title(ws,'Artian Sequence Generator — Settings')
        for row in [('Setting','Value','Notes'),('Base seed','','From GARP JSON export'),('Base creation counter','','Separate from skill counters'),('Gogma skill counter','','From GARP JSON export'),('Base rolls per weapon',5000,'Configurable in desktop app'),('Skill rolls per weapon/element',5000,'Configurable in desktop app'),('RNG engine version','Pending GARP.lua integration','Prediction generation is not enabled in this alpha')]: ws.append(row)
        _table(ws,1,7,3); ws.column_dimensions['A'].width=34; ws.column_dimensions['B'].width=34; ws.column_dimensions['C'].width=72
    if 'Validation Log' not in wb.sheetnames:
        ws=wb.create_sheet('Validation Log'); _title(ws,'Prediction vs. in-game validation')
        ws.append(['Stage','Weapon','Element/Status','Sequence','Predicted','Actual','Result','Notes']); _table(ws,1,2,8)
        for c,w in {'A':18,'B':16,'C':20,'D':14,'E':48,'F':48,'G':16,'H':50}.items(): ws.column_dimensions[c].width=w
    wb.active=wb.sheetnames.index('Generation Settings'); output_path.parent.mkdir(parents=True,exist_ok=True); wb.save(output_path); return output_path

def _clear_tracker_rows(ws,is_bonus):
    for row in ws.iter_rows(min_row=2,max_row=ws.max_row):
        for cell in row: cell.value=None
    index_col=3 if is_bonus else 4
    for i in range(1,501): ws.cell(i+1,index_col).value=i
    ws['B1']=0

def _title(ws,title):
    ws.sheet_view.showGridLines=False; ws['A1']=title; ws['A1'].font=Font(bold=True,size=16,color='FFFFFF'); ws['A1'].fill=PatternFill('solid',fgColor='1F4E78'); ws.merge_cells('A1:C1'); ws.row_dimensions[1].height=28

def _table(ws,start,end,cols):
    fill=PatternFill('solid',fgColor='D9EAF7')
    for row in ws.iter_rows(min_row=start,max_row=end,min_col=1,max_col=cols):
        for c in row:
            c.font=Font(bold=(c.row==start),color='1F1F1F')
            if c.row==start: c.fill=fill
            c.alignment=Alignment(vertical='center',wrap_text=True)

# Full sequence workbook generation. Uses the user's original workbook as a visual template.
def build_sequence_workbook(source_path, output_path, seed, create_count, skill_counter, gogma_counter,
                            counter_gate, bonus_count, skill_count, amendment_count, base_attribute="Dragon"):
    from .engine import WEAPONS, WEAPON_CODES, ATTRIBUTES, SKILL_ATTRIBUTES, base_rolls, skill_rolls, gogma_rolls, gogma_start_states, resolve_create_counts
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.formatting.rule import CellIsRule
    from openpyxl.comments import Comment
    from pathlib import Path
    counts_by_wt = resolve_create_counts(create_count)
    wb = load_workbook(source_path, keep_vba=False, data_only=False)
    bonus_template = wb["DB Bonuses"]
    bowgun_bonus_template = wb["LBG Bonuses"]
    skill_template = wb["DB Skills"]
    for wt, weapon in enumerate(WEAPONS):
        code = WEAPON_CODES[weapon]
        wt_create_count = counts_by_wt[wt]
        for suffix, template in (("Bonuses", bowgun_bonus_template if wt in (12,13) else bonus_template), ("Skills", skill_template)):
            name=f"{code} {suffix}"
            if name not in wb.sheetnames:
                ws=wb.copy_worksheet(template); ws.title=name
        bws=wb[f"{code} Bonuses"]
        sws=wb[f"{code} Skills"]
        _write_bonus_sheet(bws, base_rolls(seed,wt,7,wt_create_count,bonus_count,base_attribute), wt_create_count, base_attribute)
        _write_skill_sheet(sws, seed, wt, skill_counter, counter_gate, skill_count)
        gname=f"{code} Gogma"
        if gname in wb.sheetnames: del wb[gname]
        gws=wb.create_sheet(gname)
        _title(gws,f"{weapon} — Gogma amendment sequences")
        gws.append(["Attribute/Status","Sequence","Mode","Bonus 1","Bonus 2","Bonus 3","Bonus 4","Bonus 5","Packed value"])
        _table(gws,2,2,9)
        for attr,_,_ in SKILL_ATTRIBUTES:
            base_packed,keep_packed=gogma_start_states(seed,wt,attr,wt_create_count,base_attribute,gogma_counter,counter_gate)
            for mode,start_value,skip in (("reset",base_packed,0),("keep",keep_packed,10)):
                for row in gogma_rolls(seed,wt,attr,gogma_counter,counter_gate,start_value,amendment_count,mode,skip):
                    gws.append([attr,row["sequence"],row["mode"],*row["bonuses"],row["packed"]])
        gws.freeze_panes="D3";gws.auto_filter.ref=f"A2:I{gws.max_row}"
        for col,width in {"A":18,"B":12,"C":12,"D":28,"E":28,"F":28,"G":28,"H":28,"I":24}.items():gws.column_dimensions[col].width=width

    build_wishlist_sheets(wb, skill_count)

    unique_counts = set(counts_by_wt.values())
    create_count_display = next(iter(unique_counts)) if len(unique_counts) == 1 else ", ".join(
        f"{WEAPON_CODES[w]}={counts_by_wt[wt]}" for wt, w in enumerate(WEAPONS)
    )
    if "Generation Settings" in wb.sheetnames: del wb["Generation Settings"]
    ws=wb.create_sheet("Generation Settings")
    _title(ws,"Artian Sequence Generator — Generation Settings")
    settings=[("Setting","Value","Notes"),
      ("GARP source version","0.9.4-bowgun-fix2","Python port of supplied Lua source"),
      ("Base seed",seed,"Save-wide seed from GogmaWebCalculatorValues.json"),
      ("Base creation count",create_count_display,"Per-weapon starting Artian creation counter(s)"),
      ("Skill counter",skill_counter,"Skill RNG counter from mod JSON"),
      ("Gogma counter",gogma_counter,"Gogma amendment RNG counter from mod JSON"),
      ("Counter gate",counter_gate,"Controls whether skill/Gogma counters advance RNG"),
      ("Base recipe attribute",base_attribute,"Controls elemental vs raw reinforcement pool"),
      ("Base rolls per weapon",bonus_count,"Generated for all 14 weapon types"),
      ("Skill rolls per weapon/attribute",skill_count,"Generated for 10 element/status/None variants per weapon"),
      ("Gogma amendments per mode/attribute",amendment_count,"Both Reset and Keep streams generated from the first predicted base roll"),
      ("Skill attributes",", ".join(a[0] for a in SKILL_ATTRIBUTES),"Includes None/no-element"),
      ("RNG validation","Ported; compare against in-game CSV before relying on unverified weapon rules","See Validation Log"),]
    for row in settings: ws.append(row)
    _table(ws,2,len(settings)+1,3)
    for col,width in {"A":34,"B":48,"C":84}.items(): ws.column_dimensions[col].width=width

    if "Validation Log" in wb.sheetnames: del wb["Validation Log"]
    v=wb.create_sheet("Validation Log")
    _title(v,"Prediction vs. in-game validation")
    v.append(["Stage","Weapon","Element/Status","Sequence","Predicted","Actual","Result","Notes"])
    _table(v,2,2,8)
    for col,width in {"A":18,"B":20,"C":20,"D":14,"E":55,"F":55,"G":16,"H":55}.items(): v.column_dimensions[col].width=width
    v.append(["INFO","All","All","—","Predictions generated from supplied GARP 0.9.4-bowgun-fix2 source","","Not yet validated","Confirm each weapon-specific pool against actual smithy results."])
    v.freeze_panes="A2"
    wb.active=wb.sheetnames.index("Generation Settings")
    Path(output_path).parent.mkdir(parents=True,exist_ok=True)
    wb.save(output_path)
    return output_path

def _write_bonus_sheet(ws, rows, current_count, attribute):
    from openpyxl.comments import Comment
    ws.sheet_view.showGridLines=False
    # Keep B1 as a 0-based in-sheet tracker unattached to JSON counters; row 2 is roll #1.
    ws["B1"] = 0
    ws["A1"] = "Current"
    headers={str(ws.cell(1,c).value).strip():c for c in range(1,ws.max_column+1) if ws.cell(1,c).value is not None}
    # The source workbook's Bowgun tracker has a dedicated Capacity column;
    # the shared Lua reinforcement ID 7 is rendered as Capacity Boost for Bowguns.
    for r in range(2,ws.max_row+1):
        for c in range(3,ws.max_column+1):
            if ws.cell(r,c).data_type == "f" or ws.cell(r,c).value is not None:
                ws.cell(r,c).value=None
    # Normalize the four bonus-count columns: source templates leave some
    # originally blank cells unfilled, even though predictions write values there.
    from copy import copy
    from openpyxl.styles import PatternFill
    reference_fill = copy(ws["D2"].fill)
    for i,row in enumerate(rows, start=2):
        counts={4:0,7:0,6:0,8:0}
        for bid in row["ids"]: counts[bid]=counts.get(bid,0)+1
        ws.cell(i,3).value=i-1
        for bid,header in ((4,"Element"),(7,"Capacity" if "Capacity" in headers else "Sharpness"),(6,"Attack"),(8,"Affinity")):
            if header in headers:
                cell = ws.cell(i,headers[header])
                cell.value=counts.get(bid,0)
                cell.fill=copy(reference_fill)
        weapon_col=headers.get("Weapon")
        if weapon_col: ws.cell(i,weapon_col).value=None
        helper_col=weapon_col+1 if weapon_col else ws.max_column
        if helper_col <= ws.max_column: ws.cell(i,helper_col).value=f"=C{i}-$B$1"
    ws.freeze_panes="D2"
    ws.auto_filter.ref=f"C1:{__import__('openpyxl').utils.get_column_letter(ws.max_column)}{len(rows)+1}"
    note_col=headers.get("Weapon",ws.max_column)
    ws.cell(1,note_col).comment=Comment(f"Ordered bonus sequence (start createCount: {current_count}). Pool recipe: {attribute}. Source: GARP 0.9.4-bowgun-fix2.","OpenAI")

SKILL_HEADERS = ["Dragon", "Fire", "Water", "Ice", "Thunder", "Paralysis", "Poison", "Sleep", "Blast", "None"]
SKILL_ELEMENT_FILLS = {
    "Dragon": "FF320D4B",
    "Fire": "FF7C121A",
    "Water": "FF003548",
    "Ice": "FF1E5480",
    "Thunder": "FF808303",
    "Paralysis": "FF966F00",
    "Poison": "FF5D2884",
    "Sleep": "FF000054",
    "Blast": "FF5C4400",
    "None": "FF141414",
}
STAGING_ROWS_PER_PAIR = 50
WISHLIST_MAX_ROWS = 250


def _unmerge_columns(ws, min_col, max_col):
    """Unmerge any cell ranges that overlap columns min_col..max_col."""
    for rng in list(ws.merged_cells.ranges):
        if rng.max_col >= min_col and rng.min_col <= max_col:
            ws.unmerge_cells(str(rng))


def _apply_skill_sheet_layout(ws, max_row):
    """Apply Layout B (Pick | Set | Group per attribute), validations, and CF."""
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.formatting.rule import FormulaRule, Rule
    from openpyxl.formatting.formatting import ConditionalFormattingList

    ws.sheet_view.showGridLines = False
    _unmerge_columns(ws, 5, 44)
    ws["A1"] = "Current"
    ws["B1"] = 0
    ws["D1"] = "Roll"
    ws.column_dimensions["D"].width = 5

    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFFFF")
    data_font = Font(name="Calibri", size=11, bold=False, color="FFFFFFFF")
    pick_font = Font(name="Calibri", size=11, bold=True, color="FFFFFFFF")
    center_align = Alignment(horizontal="center", vertical="center")
    left_align = Alignment(horizontal="left", vertical="center")

    # Replace stale Pick list validations while preserving any unrelated rules.
    ws.data_validations.dataValidation = [
        dv for dv in ws.data_validations.dataValidation
        if not (dv.type == "list" and dv.formula1 == '"✓"')
    ]

    for j, attr in enumerate(SKILL_HEADERS):
        base_col = 5 + j * 3
        pick_col, set_col, group_col = base_col, base_col + 1, base_col + 2
        helper_col = 35 + j
        fill = PatternFill("solid", fgColor=SKILL_ELEMENT_FILLS[attr])

        pick_letter = get_column_letter(pick_col)
        set_letter = get_column_letter(set_col)
        group_letter = get_column_letter(group_col)
        helper_letter = get_column_letter(helper_col)

        ws.column_dimensions[pick_letter].width = 4.5
        ws.column_dimensions[set_letter].width = 24
        ws.column_dimensions[group_letter].width = 24
        ws.column_dimensions[helper_letter].hidden = True

        c_pick = ws.cell(1, pick_col, "✓")
        c_set = ws.cell(1, set_col, attr)
        c_group = ws.cell(1, group_col, "Group")
        ws.cell(1, helper_col, f"{attr}_Roll")
        for cell, align in ((c_pick, center_align), (c_set, left_align), (c_group, left_align)):
            cell.font = header_font
            cell.fill = fill
            cell.alignment = align

        for r in range(2, max_row + 1):
            p_cell = ws.cell(r, pick_col)
            s_cell = ws.cell(r, set_col)
            g_cell = ws.cell(r, group_col)
            p_cell.font = pick_font
            p_cell.fill = fill
            p_cell.alignment = center_align
            s_cell.font = data_font
            s_cell.fill = fill
            s_cell.alignment = left_align
            g_cell.font = data_font
            g_cell.fill = fill
            g_cell.alignment = left_align
            # Scalar helper for Excel 2016 compatibility (avoids array division in AGGREGATE).
            ws.cell(r, helper_col, f'=IF({pick_letter}{r}="","",D{r})')

        sqref = f"{pick_letter}2:{pick_letter}{max_row}"
        dv = DataValidation(type="list", formula1='"✓"', allow_blank=True, showErrorMessage=False)
        dv.add(sqref)
        ws.add_data_validation(dv)

    # Refresh conditional formatting cleanly while keeping template highlight styles.
    current_dxf = None
    highlight_dxf = None
    for cf in ws.conditional_formatting:
        for rule in cf.rules:
            f_str = "".join(rule.formula or [])
            if "$D2=$B$1" in f_str and current_dxf is None:
                current_dxf = rule.dxf
            elif "$A$4:$A$10" in f_str and highlight_dxf is None:
                highlight_dxf = rule.dxf

    if current_dxf is None:
        current_rule = FormulaRule(
            formula=['AND($D2<>"", $D2=$B$1)'],
            font=Font(color="FF000000"),
            fill=PatternFill(fill_type="solid", start_color="FFFFFF00", end_color="FFFFFF00"),
        )
    else:
        current_rule = Rule(type="expression", formula=['AND($D2<>"", $D2=$B$1)'], dxf=current_dxf)

    if highlight_dxf is None:
        highlight_rule = FormulaRule(
            formula=['AND(E1<>"",SUMPRODUCT(($A$4:$A$10<>"")*ISNUMBER(SEARCH($A$4:$A$10,E1)))>0)'],
            font=Font(bold=True, color="FFFFC000"),
        )
    else:
        highlight_rule = Rule(
            type="expression",
            formula=['AND(E1<>"",SUMPRODUCT(($A$4:$A$10<>"")*ISNUMBER(SEARCH($A$4:$A$10,E1)))>0)'],
            dxf=highlight_dxf,
        )

    ws.conditional_formatting = ConditionalFormattingList()
    ws.conditional_formatting.add(
        f"A2:XFD3 A7:XFD{max(502, max_row + 1)} B4:XFD6",
        current_rule,
    )
    ws.conditional_formatting.add(
        "E1:AH1048576",
        highlight_rule,
    )
    for j in range(len(SKILL_HEADERS)):
        pick_letter = get_column_letter(5 + j * 3)
        ws.conditional_formatting.add(
            f"{pick_letter}2:{pick_letter}{max_row}",
            FormulaRule(
                formula=[f'{pick_letter}2<>""'],
                font=Font(bold=True, color="FFC6EFCE"),
                fill=PatternFill(fill_type="solid", start_color="FF1E6B38", end_color="FF1E6B38"),
            ),
        )

    ws.freeze_panes = "E2"
    ws.auto_filter.ref = f"D1:AH{max_row}"


def _write_skill_sheet(ws, seed, weapon_type, counter, counter_gate, count):
    from openpyxl.comments import Comment
    from .engine import skill_rolls

    last_row = count + 1
    clear_to_row = max(ws.max_row, last_row)
    _unmerge_columns(ws, 5, 44)
    for r in range(2, clear_to_row + 1):
        for c in range(4, 45):
            ws.cell(r, c).value = None

    _apply_skill_sheet_layout(ws, last_row)
    ws["D1"].comment = Comment(
        f"Skill sequence (start skillCounter: {counter}, counterGate: {counter_gate}).",
        "OpenAI",
    )

    for j, h in enumerate(SKILL_HEADERS):
        seq = skill_rolls(seed, weapon_type, h, counter, counter_gate, count)
        base_col = 5 + j * 3
        for i, row in enumerate(seq, start=2):
            ws.cell(i, 4).value = row["sequence"]
            ws.cell(i, base_col + 1).value = row["set_skill"]
            ws.cell(i, base_col + 2).value = row["group_skill"]


def build_wishlist_sheets(wb, skill_count):
    """Create/refresh Excel-2016-compatible Wishlist and hidden Wishlist_Staging sheets."""
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.formatting.rule import FormulaRule
    from .engine import WEAPONS, WEAPON_CODES

    insert_idx = wb.sheetnames.index("Wishlist") if "Wishlist" in wb.sheetnames else None
    for name in ("Wishlist", "Wishlist_Staging"):
        if name in wb.sheetnames:
            del wb[name]

    if insert_idx is None:
        if "Planning" in wb.sheetnames:
            insert_idx = wb.sheetnames.index("Planning") + 1
        elif "HBG Bonuses" in wb.sheetnames:
            insert_idx = wb.sheetnames.index("HBG Bonuses") + 1
        else:
            insert_idx = len(wb.sheetnames)
    w_ws = wb.create_sheet("Wishlist", insert_idx)
    s_ws = wb.create_sheet("Wishlist_Staging", insert_idx + 1)
    s_ws.sheet_state = "hidden"

    last_skill_row = skill_count + 1
    total_pairs = len(WEAPONS) * len(SKILL_HEADERS)
    last_staging_col = get_column_letter(total_pairs)
    last_staging_row = 5 + STAGING_ROWS_PER_PAIR

    # Populate hidden Wishlist_Staging (140 columns: 14 weapons x 10 attributes)
    col_idx = 1
    for weapon in WEAPONS:
        code = WEAPON_CODES[weapon]
        sheet_name = f"{code} Skills"
        for j, attr in enumerate(SKILL_HEADERS):
            base_col = 5 + j * 3
            set_letter = get_column_letter(base_col + 1)
            group_letter = get_column_letter(base_col + 2)
            helper_letter = get_column_letter(35 + j)

            s_ws.cell(1, col_idx, code)
            s_ws.cell(2, col_idx, attr)
            s_ws.cell(3, col_idx, sheet_name)
            s_ws.cell(4, col_idx, set_letter)
            s_ws.cell(5, col_idx, group_letter)
            for r in range(6, last_staging_row + 1):
                s_ws.cell(
                    r,
                    col_idx,
                    f'=IFERROR(SMALL(\'{sheet_name}\'!{helper_letter}$2:{helper_letter}${last_skill_row},ROW()-5)+COLUMN()/1000,"")',
                )
            col_idx += 1

    # Populate Wishlist sheet
    w_ws.sheet_view.showGridLines = False
    w_ws.sheet_properties.tabColor = "2E75B6"

    title_fill = PatternFill("solid", fgColor="FF1F4E78")
    bar_fill = PatternFill("solid", fgColor="FF18222F")
    header_fill = PatternFill("solid", fgColor="FF243447")
    row_fill = PatternFill("solid", fgColor="FF141414")
    thin_side = Side(style="thin", color="FF2E3B4E")
    cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    w_ws.merge_cells("A1:G1")
    w_ws["A1"] = "Gogma Skill Wishlist"
    w_ws["A1"].font = Font(name="Calibri", size=15, bold=True, color="FFFFFFFF")
    w_ws["A1"].fill = title_fill
    w_ws["A1"].alignment = Alignment(horizontal="left", vertical="center")
    w_ws.row_dimensions[1].height = 28

    last_w_row = 3 + WISHLIST_MAX_ROWS
    summary_items = [
        (1, "Picked:"),
        (2, f"=COUNT(A4:A{last_w_row})"),
        (3, "Conflicts:"),
        (4, f'=COUNTIF(F4:F{last_w_row},"CONFLICT*")'),
        (5, "To Craft:"),
        (6, f'=COUNTIF(G4:G{last_w_row},"Craft")'),
        (7, "Mark ✓ (or x/1) on Skills sheets; resolve same-roll conflicts in Craft/Skip"),
    ]
    for c, val in summary_items:
        cell = w_ws.cell(2, c, val)
        cell.fill = bar_fill
        cell.font = Font(name="Calibri", size=10, bold=(c in (1, 2, 3, 4, 5, 6)), color="FFD9E1F2" if c != 7 else "FFA6B1C2")
        cell.alignment = Alignment(horizontal="center" if c in (2, 4, 6) else "left", vertical="center")
    w_ws.row_dimensions[2].height = 22

    headers = ["Roll #", "Weapon", "Element", "Set Skill", "Group Skill", "Conflict Status", "Craft/Skip"]
    for c, h in enumerate(headers, start=1):
        cell = w_ws.cell(3, c, h)
        cell.fill = header_fill
        cell.font = Font(name="Calibri", size=11, bold=True, color="FFFFFFFF")
        cell.alignment = Alignment(horizontal="center" if c in (1, 2, 6, 7) else "left", vertical="center")
        cell.border = cell_border
    w_ws.cell(3, 9, "Sort Key")
    w_ws.cell(3, 10, "Col Idx")
    w_ws.row_dimensions[3].height = 22

    staging_range = f"Wishlist_Staging!$A$6:${last_staging_col}${last_staging_row}"
    meta_1 = f"Wishlist_Staging!$A$1:${last_staging_col}$1"
    meta_2 = f"Wishlist_Staging!$A$2:${last_staging_col}$2"
    meta_3 = f"Wishlist_Staging!$A$3:${last_staging_col}$3"
    meta_4 = f"Wishlist_Staging!$A$4:${last_staging_col}$4"
    meta_5 = f"Wishlist_Staging!$A$5:${last_staging_col}$5"

    data_font = Font(name="Calibri", size=11, color="FFFFFFFF")
    for r in range(4, last_w_row + 1):
        w_ws.cell(r, 9, f'=IFERROR(SMALL({staging_range},ROW()-3),"")')
        w_ws.cell(r, 10, f'=IF(I{r}="","",ROUND((I{r}-INT(I{r}))*1000,0))')
        w_ws.cell(r, 1, f'=IF(I{r}="","",INT(I{r}))')
        w_ws.cell(r, 2, f'=IF(I{r}="","",INDEX({meta_1},J{r}))')
        w_ws.cell(r, 3, f'=IF(I{r}="","",INDEX({meta_2},J{r}))')
        w_ws.cell(r, 4, f'=IF(I{r}="","",INDIRECT("\'"&INDEX({meta_3},J{r})&"\'!"&INDEX({meta_4},J{r})&(A{r}+1)))')
        w_ws.cell(r, 5, f'=IF(I{r}="","",INDIRECT("\'"&INDEX({meta_3},J{r})&"\'!"&INDEX({meta_5},J{r})&(A{r}+1)))')
        w_ws.cell(
            r,
            6,
            f'=IF(A{r}="","",IF(G{r}="Skip","Skipped",IF(COUNTIF($A$4:$A${last_w_row},A{r})=1,"OK",IF(COUNTIFS($A$4:$A${last_w_row},A{r},$G$4:$G${last_w_row},"<>Skip")=1,"Resolved (Craft)","CONFLICT ("&COUNTIFS($A$4:$A${last_w_row},A{r},$G$4:$G${last_w_row},"<>Skip")&" active)"))))',
        )
        w_ws.cell(r, 7, None)
        for c in range(1, 8):
            cell = w_ws.cell(r, c)
            cell.fill = row_fill
            cell.font = data_font
            cell.border = cell_border
            cell.alignment = Alignment(horizontal="center" if c in (1, 2, 6, 7) else "left", vertical="center")

    dv = DataValidation(type="list", formula1='"Craft,Skip"', allow_blank=True)
    dv.add(f"G4:G{last_w_row}")
    w_ws.add_data_validation(dv)

    w_ws.conditional_formatting.add(
        f"A4:G{last_w_row}",
        FormulaRule(
            formula=['LEFT($F4,8)="CONFLICT"'],
            font=Font(bold=True, color="FFFFD966"),
            fill=PatternFill(fill_type="solid", start_color="FF7C121A", end_color="FF7C121A"),
        ),
    )
    w_ws.conditional_formatting.add(
        f"A4:G{last_w_row}",
        FormulaRule(
            formula=['$F4="Resolved (Craft)"'],
            font=Font(bold=True, color="FFC6EFCE"),
            fill=PatternFill(fill_type="solid", start_color="FF1E4D2B", end_color="FF1E4D2B"),
        ),
    )
    w_ws.conditional_formatting.add(
        f"A4:G{last_w_row}",
        FormulaRule(
            formula=['AND($F4="OK",$G4="Craft")'],
            font=Font(bold=True, color="FFC6EFCE"),
            fill=PatternFill(fill_type="solid", start_color="FF1E4D2B", end_color="FF1E4D2B"),
        ),
    )
    w_ws.conditional_formatting.add(
        f"A4:G{last_w_row}",
        FormulaRule(
            formula=['$F4="Skipped"'],
            font=Font(color="FF8C8C8C"),
            fill=PatternFill(fill_type="solid", start_color="FF262626", end_color="FF262626"),
        ),
    )

    for col_letter, width in {"A": 10, "B": 11, "C": 14, "D": 28, "E": 26, "F": 20, "G": 14, "H": 3}.items():
        w_ws.column_dimensions[col_letter].width = width
    w_ws.column_dimensions["I"].hidden = True
    w_ws.column_dimensions["J"].hidden = True
    w_ws.freeze_panes = "A4"
    w_ws.auto_filter.ref = f"A3:G{last_w_row}"


def upgrade_template_workbook(template_path, output_path=None):
    """Upgrade an existing template workbook in-place (or to output_path) to Layout B + Wishlist."""
    from .engine import WEAPONS, WEAPON_CODES

    template_path = Path(template_path)
    out = Path(output_path) if output_path is not None else template_path
    wb = load_workbook(template_path, keep_vba=False, data_only=False)

    max_skill_count = 0
    for weapon in WEAPONS:
        sname = f"{WEAPON_CODES[weapon]} Skills"
        if sname not in wb.sheetnames:
            continue
        ws = wb[sname]
        _unmerge_columns(ws, 5, 34)
        is_already_layout_b = ws.cell(1, 5).value == "✓" and ws.cell(1, 6).value == "Dragon"
        last_roll_row = max((r for r in range(2, ws.max_row + 1) if ws.cell(r, 4).value is not None), default=1)
        skill_count = max(0, last_roll_row - 1)
        max_skill_count = max(max_skill_count, skill_count)

        if not is_already_layout_b and skill_count > 0:
            saved_rows = []
            for r in range(2, last_roll_row + 1):
                row_pairs = [
                    (ws.cell(r, 5 + j * 2).value, ws.cell(r, 5 + j * 2 + 1).value)
                    for j in range(len(SKILL_HEADERS))
                ]
                saved_rows.append(row_pairs)
            for r in range(2, ws.max_row + 1):
                for c in range(5, 35):
                    ws.cell(r, c).value = None
            for idx, row_pairs in enumerate(saved_rows, start=2):
                for j, (set_val, group_val) in enumerate(row_pairs):
                    base_col = 5 + j * 3
                    ws.cell(idx, base_col + 1).value = set_val
                    ws.cell(idx, base_col + 2).value = group_val

        _apply_skill_sheet_layout(ws, max(last_roll_row, 2))

    build_wishlist_sheets(wb, max_skill_count or 300)
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    return out
