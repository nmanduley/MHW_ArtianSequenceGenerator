import tempfile
import unittest
from pathlib import Path
import openpyxl
from artian_generator.app import parse_mod_json
from artian_generator.csv_export import export_all_csv
from artian_generator.db import Database
from artian_generator.engine import (
    base_rolls, skill_rolls, gogma_start_states, gogma_rolls,
    resolve_create_counts, ATTRIBUTES, SKILL_ATTRIBUTES, WEAPONS,
)
from artian_generator.generator import generate_all
from artian_generator.workbook import build_sequence_workbook

class EngineRegressionTests(unittest.TestCase):
    def test_lbg_base_rolls_match_prior_garp_validation(self):
        rows=base_rolls(77047952,13,7,10,5,"Raw")
        short={6:"A",7:"C",8:"F"}
        self.assertEqual(["".join(short[x] for x in r["ids"]) for r in rows],
                         ["CFCAA","FFFCA","AFACF","ACCFF","FAFFC"])
    def test_bow_base_rolls_match_prior_garp_validation(self):
        rows=base_rolls(77047952,11,7,32,7,"Dragon")
        short={4:"E",6:"A",7:"C",8:"F"}
        self.assertEqual(["".join(short[x] for x in r["ids"]) for r in rows],
                         ["EEEAE","EFEEE","FEAFF","FFEAF","AEAEA","FAFAE","EFEFA"])
    def test_gogma_reset_and_keep_for_all_weapon_attribute_pairs(self):
        for wt in range(14):
            for attr,_,_ in SKILL_ATTRIBUTES:
                base, keep=gogma_start_states(77047952,wt,attr,10,"Dragon",4,0)
                self.assertEqual(len(gogma_rolls(77047952,wt,attr,4,0,base,2,"reset")),2)
                self.assertEqual(len(gogma_rolls(77047952,wt,attr,4,0,keep,2,"keep",10)),2)
    def test_14_weapons_10_skill_attributes(self):
        self.assertEqual(len(WEAPONS),14)
        self.assertEqual(len(SKILL_ATTRIBUTES),10)
        for wt in range(14):
            for attr,_,_ in SKILL_ATTRIBUTES:
                rows=skill_rolls(77047952,wt,attr,7,0,3)
                self.assertEqual(len(rows),3)
                self.assertTrue(all("set_skill" in r and "group_skill" in r for r in rows))

    def test_resolve_create_counts_variants(self):
        self.assertEqual(resolve_create_counts(18), {wt: 18 for wt in range(14)})
        mapped = resolve_create_counts({"2": 60, "LBG": 18, "Great Sword": 5})
        self.assertEqual(mapped[0], 5)
        self.assertEqual(mapped[2], 60)
        self.assertEqual(mapped[13], 18)
        self.assertEqual(mapped[1], 0)
        with self.assertRaises(ValueError):
            resolve_create_counts([1, 2, 3])

    def test_parse_mod_json_handles_create_counts_and_legacy_modes(self):
        full = parse_mod_json({
            "baseSeed": 12756493, "skillCounter": 97, "gogmaCounter": 79,
            "counterGate": 200, "createCounts": {"2": 60, "13": 18},
        })
        self.assertIsNone(full["warning"])
        self.assertEqual(full["createCounts"][2], 60)
        self.assertEqual(full["createCounts"][13], 18)

        legacy = parse_mod_json({
            "baseSeed": 12756493, "createCount": 18, "weaponType": 13,
        })
        self.assertIsNotNone(legacy["warning"])
        self.assertEqual(legacy["createCounts"][13], 18)

        existing = parse_mod_json({"baseSeed": 12756493, "planMode": "existing"}, current_counts={2: 60, 13: 18})
        self.assertIsNotNone(existing["warning"])
        self.assertEqual(existing["createCounts"][2], 60)

    def test_workbook_csv_and_db_use_per_weapon_counts_and_zero_b1(self):
        template = Path(__file__).resolve().parents[1] / "input" / "MHW_Artian_Sequence_template.xlsx"
        counts = {wt: 18 for wt in range(14)}
        counts[2] = 60  # Dual Blades 42 rolls ahead of LBG
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_xlsx = tmp_path / "out.xlsx"
            build_sequence_workbook(template, out_xlsx, 12756493, counts, 97, 79, 200, 5, 5, 5, "Thunder")
            wb = openpyxl.load_workbook(out_xlsx, data_only=False)

            db_ws = wb["DB Bonuses"]
            self.assertEqual(db_ws["B1"].value, 0)
            self.assertEqual(db_ws["C2"].value, 1)
            self.assertEqual(db_ws["I2"].value, "=C2-$B$1")
            expected_db_first = base_rolls(12756493, 2, 7, 60, 1, "Thunder")[0]
            self.assertEqual(
                [db_ws.cell(2, c).value for c in range(4, 8)],
                [expected_db_first["ids"].count(4), expected_db_first["ids"].count(7),
                 expected_db_first["ids"].count(6), expected_db_first["ids"].count(8)],
            )

            lbg_ws = wb["LBG Bonuses"]
            self.assertEqual(lbg_ws["B1"].value, 0)
            self.assertEqual(lbg_ws["C2"].value, 1)
            self.assertEqual(lbg_ws["J2"].value, "=C2-$B$1")
            expected_lbg_first = base_rolls(12756493, 13, 7, 18, 1, "Thunder")[0]
            self.assertEqual(
                [lbg_ws.cell(2, c).value for c in (4, 6, 7, 8)],
                [expected_lbg_first["ids"].count(4), expected_lbg_first["ids"].count(6),
                 expected_lbg_first["ids"].count(8), expected_lbg_first["ids"].count(7)],
            )

            db_skills = wb["DB Skills"]
            self.assertEqual(db_skills["B1"].value, 0)
            self.assertEqual(db_skills["D2"].value, 1)
            self.assertEqual(db_skills["E1"].value, "✓")
            self.assertEqual(db_skills["F1"].value, "Dragon")
            self.assertEqual(db_skills["G1"].value, "Group")
            expected_dragon = skill_rolls(12756493, 2, "Dragon", 97, 200, 1)[0]
            self.assertEqual(db_skills["F2"].value, expected_dragon["set_skill"])
            self.assertEqual(db_skills["G2"].value, expected_dragon["group_skill"])
            self.assertEqual(len(db_skills.data_validations.dataValidation), 10)

            self.assertIn("Wishlist", wb.sheetnames)
            self.assertIn("Wishlist_Staging", wb.sheetnames)
            self.assertEqual(wb.sheetnames.index("Wishlist"), wb.sheetnames.index("Planning") + 1)
            self.assertEqual(wb["Wishlist_Staging"].sheet_state, "hidden")

            w_ws = wb["Wishlist"]
            self.assertEqual([w_ws.cell(3, c).value for c in range(1, 8)],
                             ["Roll #", "Weapon", "Element", "Set Skill", "Group Skill", "Conflict Status", "Craft/Skip"])
            self.assertIn("SMALL(Wishlist_Staging!$A$6:$EJ$55", w_ws["I4"].value)
            self.assertIn("COUNTIFS(", w_ws["F4"].value)
            self.assertIn("INDIRECT(", w_ws["D4"].value)
            self.assertNotIn("VSTACK", w_ws["I4"].value)
            self.assertNotIn("FILTER", w_ws["I4"].value)
            self.assertEqual(len(w_ws.data_validations.dataValidation), 1)
            self.assertEqual(w_ws.data_validations.dataValidation[0].formula1, '"Craft,Skip"')

            self.assertEqual(db_skills["AI2"].value, '=IF(E2="","",D2)')
            self.assertTrue(db_skills.column_dimensions["AI"].hidden)

            s_ws = wb["Wishlist_Staging"]
            self.assertIn("SMALL('HH Skills'!AM$2:AM$6,ROW()-5)+COLUMN()/1000", s_ws.cell(6, 55).value)
            self.assertNotIn("AGGREGATE", s_ws.cell(6, 55).value)
            self.assertEqual(wb["Planning"]["D3"].value, "HH")
            self.assertEqual(wb["Wpn Summary"]["H14"].value, "O")

            db = Database(tmp_path / "test.sqlite3")
            summary = generate_all(db, 12756493, counts, 97, 79, 200, 3, 3, 3, "Thunder")
            self.assertEqual(summary["bonus_rows"], 42)
            csv_dir = export_all_csv(tmp_path / "csv", 12756493, counts, 97, 79, 200, 3, 3, 3, "Thunder")
            db_csv = (csv_dir / "DB_Bonuses.csv").read_text(encoding="utf-8-sig").splitlines()
            self.assertTrue(db_csv[1].startswith("Dual Blades,61,"))

if __name__=="__main__":unittest.main()
