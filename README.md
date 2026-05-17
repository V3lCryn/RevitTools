# RevitTools — pyRevit Extension

A collection of BIM productivity tools for Autodesk Revit, built as a [pyRevit](https://github.com/eirannejad/pyRevit) extension. Focused on real workflows: sheet setup, view management, and export automation.

---

## Tools

### Sheet Builder *(hero tool)*
Automates the full floor plan → sheet pipeline in a single dialog:

1. Pick levels
2. Define grid labels (`A, B, C` or any sequence)
3. Set a sheet number prefix and start number

The tool then:
- Creates a **scope box** for each grid label
- Creates a **floor plan view** for every level × label combination, scoped to its box
- Creates a **sheet** with a consistent naming convention
- **Places the view** onto the correct sheet automatically

What used to be 8+ manual steps per sheet is now one button.

---

### View Manager

| Tool | What it does |
|---|---|
| **Rename Views** | Batch rename views with find/replace, prefix, and/or suffix. Preview before applying. |
| **Duplicate Views** | Duplicate selected views (geometry only, with detailing, or as dependent) with a custom name suffix. |

---

### Sheet Manager

| Tool | What it does |
|---|---|
| **Sheet Index Export** | Exports a full sheet register to CSV: sheet number, name, revision, revision date, designed by, checked by, approved by, issue date. |
| **Batch PDF Export** | Select sheets from a list and export them all to PDF. Uses the native Revit PDF API (Revit 2022+). |

---

## Installation

### Requirements
- [pyRevit](https://github.com/eirannejad/pyRevit) 4.8+
- Autodesk Revit 2020–2026

### Steps

1. Clone or download this repository:
   ```
   git clone https://github.com/jasparschultz/RevitTools
   ```

2. Open pyRevit settings:
   - In Revit → pyRevit tab → Settings → **Custom Extensions**

3. Add the path to the cloned folder (the folder containing `RevitTools.extension`).

4. Reload pyRevit (pyRevit tab → Reload).

5. A new **RevitTools** tab will appear in the Revit ribbon.

---

## Structure

```
RevitTools.extension/
├── extension.json
└── RevitTools.tab/
    ├── SheetBuilder.panel/
    │   └── SheetBuilder.pushbutton/
    │       ├── script.py
    │       └── bundle.yaml
    ├── ViewManager.panel/
    │   ├── RenameViews.pushbutton/
    │   │   ├── script.py
    │   │   └── bundle.yaml
    │   └── DuplicateViews.pushbutton/
    │       ├── script.py
    │       └── bundle.yaml
    └── SheetManager.panel/
        ├── SheetIndex.pushbutton/
        │   ├── script.py
        │   └── bundle.yaml
        └── BatchExport.pushbutton/
            ├── script.py
            └── bundle.yaml
```

---

## Notes

- **Sheet Builder** uses Revit's internal units (feet). Scope box size and spacing can be adjusted via the constants at the top of `SheetBuilder/script.py`.
- **Batch PDF Export** requires Revit 2022+ for the native PDF API. Earlier versions receive a fallback message with manual export instructions.
- All tools run inside a single `Transaction` and will roll back cleanly on error — no partial states left in the model.
- No third-party dependencies beyond pyRevit itself.

---

## Contributing

Pull requests welcome. To add a new tool, create a new `.pushbutton` folder inside the appropriate `.panel`, add `script.py` and `bundle.yaml`, and reload pyRevit.

---

## Licence

MIT
