from pathlib import Path

DEFAULT_ROOT_DIR = Path.cwd()

DEFAULT_TEMPLATE = DEFAULT_ROOT_DIR / "input" / "MHW_Artian_Sequence_template.xlsx"
DEFAULT_XLSM = DEFAULT_TEMPLATE
DEFAULT_JSON = (Path(r"C:\Program Files (x86)\Steam\steamapps\common\MonsterHunterWilds\reframework\data\Gogma Artian Roll Planner") / "GogmaWebCalculatorValues.json")
DEFAULT_OUTPUT_DIR = DEFAULT_ROOT_DIR / "Output"

APP_NAME = "MHW Artian Sequence Generator"
DB_FILENAME = "ArtianSequences.sqlite3"
WEAPONS = [
    ("GS", "Great Sword"), ("LS", "Long Sword"), ("SNS", "Sword & Shield"),
    ("DB", "Dual Blades"), ("Hammer", "Hammer"), ("HH", "Hunting Horn"),
    ("Lance", "Lance"), ("GL", "Gunlance"), ("SA", "Switch Axe"),
    ("CB", "Charge Blade"), ("IG", "Insect Glaive"), ("LBG", "Light Bowgun"),
    ("HBG", "Heavy Bowgun"), ("Bow", "Bow"),
]
ELEMENTS = ["Dragon", "Fire", "Water", "Ice", "Thunder", "Paralysis", "Blast"]
