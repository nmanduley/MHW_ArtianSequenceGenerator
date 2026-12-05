# MHW Artian Sequence Generator

A Windows desktop application for **Monster Hunter Wilds** that generates Artian reinforcement and Gogma set/group skill sequences for all 14 weapon types and writes them to an Excel workbook, CSV files and a local SQLite database.

## Based on the Gogma Artian Roll Planner (GARP)

This project builds on the **Gogma Artian Roll Planner** by WiseHorror:
https://github.com/WiseHorror/Gogma-Artian-Roll-Planner

GARP is a REFramework mod that runs in-game and reads the RNG state of your save (seed and counters). This generator ports GARP's RNG routines to Python and uses the values GARP exports to predict full sequences outside the game.

The generator needs a **modified GARP script**. It is included in this project as [`input/GARP.lua`](input/GARP.lua) (version `0.9.4-bowgun-fix2`). It adds Bow/Bowgun fixes and exports the `GogmaWebCalculatorValues.json` snapshot that the generator reads.

> **Credit:** All RNG research and the original mod are by WiseHorror and the GARP contributors. This project is an independent companion tool and is not affiliated with Capcom.

## Setup

### 1. Install and set up the Gogma Artian Roll Planner

1. Install **REFramework** for Monster Hunter Wilds (put it in the game folder, next to `MonsterHunterWilds.exe`).
2. Install the **Gogma Artian Roll Planner** by following the instructions in its repository:
   https://github.com/WiseHorror/Gogma-Artian-Roll-Planner
3. Start the game once and check that GARP shows up in the REFramework menu (opened with the `Insert` key by default).

### 2. Replace GARP.lua with the version from this project

1. Close the game.
2. Go to the GARP script in your game folder, usually:
   `...\MonsterHunterWilds\reframework\autorun\GARP.lua`
3. Back up the original file if you want to keep it.
4. Copy [`input/GARP.lua`](input/GARP.lua) from this project over it.
5. Start the game. The GARP window should now show **Version 0.9.4-bowgun-fix2**.

### 3. Export your current RNG values from the game

1. Load your save and open the GARP window in the REFramework menu.
2. Click **Export web calculator values**.
3. GARP writes the snapshot to:
   `...\MonsterHunterWilds\reframework\data\Gogma Artian Roll Planner\GogmaWebCalculatorValues.json`

Export again whenever your in-game state changes (after forging, rerolling, reinforcing, etc.). The generator's predictions are only as current as this snapshot.

### 4. Run the generator

1. Install **Python 3.10 or newer** from python.org (turn on **Add Python to PATH** during setup).
2. Double-click **`run_windows.bat`** in this folder. It installs the only dependency (`openpyxl`) and starts the app. SQLite comes with Python, so you don't need to install a database.
3. In the app:
   1. Choose the template workbook (default: `input/MHW_Artian_Sequence_template.xlsx`).
   2. Click **Load mod JSON…** and select the `GogmaWebCalculatorValues.json` from step 3.
   3. Check the imported values: `baseSeed`, `createCount`, `skillCounter`, `counterGate`.
   4. Choose the base reinforcement recipe (Raw or an element/status) and the roll counts.
   5. Click **GENERATE ALL SEQUENCES + EXCEL + CSV**.

> [!IMPORTANT]
> The JSON snapshot is the source of truth for the RNG counters. Counters from an earlier save or session may be out of date, so always use a fresh export.

## What it generates

- **14 base reinforcement trackers**: one per weapon type, using the selected Raw/element/status recipe pool.
- **140 Gogma set/group skill sequences**: 14 weapons × 10 variants (Fire, Water, Thunder, Ice, Dragon, Poison, Paralysis, Sleep, Blast, None).
- **280 Gogma reinforcement amendment streams**: 14 weapons × 10 variants × Reset/Keep modes.
- A workbook based on the `input/MHW_Artian_Sequence_template.xlsx` layout, with 14 `Bonuses`, 14 `Skills` and 14 `Gogma` sheets, plus Generation Settings and Validation Log sheets.
- 434 individual CSV files: 14 bonus + 140 skill + 280 Gogma amendment CSVs.
- A local SQLite database with the generated predictions and imported mod CSV rows.

Weapon notes:
- The Bowgun workbook trackers show the shared Bowgun reinforcement ID as **Capacity**.
- Bow's base pool excludes Sharpness.
- Light Bowgun Affinity is capped at three, as in the Lua source.
- Bowguns always use the raw pool, as in the Lua source.

## Output

- `MHW_Artian_Sequence_Tracker_Generated.xlsx`
- `Artian_Sequence_CSV/` (all individual CSVs)
- `data/ArtianSequences.sqlite3`

The template workbook is never overwritten. The generated workbook is saved as `.xlsx`. If you use a macro-enabled `.xlsm` template, openpyxl does not keep its VBA, macros or ActiveX controls in the generated copy, but your original template is left unchanged.

## Project layout

| Path | Purpose |
| --- | --- |
| `run_windows.bat` | Installs dependencies and starts the app |
| `main.py` | Entry point |
| `artian_generator/` | RNG engine, generator, importer, workbook/CSV/DB export, GUI |
| `input/GARP.lua` | Modified GARP script to put in the game's REFramework folder |
| `input/MHW_Artian_Sequence_template.xlsx` | Default workbook template |
| `tests/` | Engine regression tests |

## RNG validation status

- **Base reinforcement RNG:** regression-tested against known Bow (35 entries) and Light Bowgun (25 entries) sequences. All matched.
- **Reset/Keep amendments:** smoke-tested across all 14 weapons and 10 attribute/status variants.
- **Gogma set/group skill RNG:** a direct translation of GARP's seed/counter/table-index logic, but not yet confirmed in-game for every weapon/attribute combination. The Validation Log sheet marks it as not fully verified. Check the weapon-specific reinforcement pool assumptions in-game before treating every row as authoritative.

## Gogma amendment assumptions

The generator creates both Reset and Keep amendment streams. For a **new-weapon sequence**, each weapon's first predicted base forge is used as the starting packed reinforcement state. The Keep stream starts from the result of one Reset and advances the Gogma RNG by the matching 10-state block, the same way the mod simulates routes. This is a new-weapon baseline. To plan amendments for a weapon you already own, you would need that weapon's actual packed Gogma reinforcement value from the save/mod capture.
