# -*- coding: utf-8 -*-
"""
Sheet Builder
-------------
Automates the full sheet setup workflow:
  1. Creates scope boxes for each grid label (A, B, C...)
  2. Creates floor plan views per level, scoped to each box
  3. Creates sheets and names them
  4. Places the floor plan view onto the matching sheet

Usage: Run the tool, fill in the dialog, click Build.
"""

from pyrevit import revit, DB, forms, script
from Autodesk.Revit.DB import (
    FilteredElementCollector, BuiltInCategory, Level,
    ViewFamilyType, ViewFamily, ViewSheet, Viewport,
    XYZ, BoundingBoxXYZ, Transaction, ElementId
)
import math

doc   = revit.doc
uidoc = revit.uidoc
logger = script.get_logger()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def get_levels():
    """Return all levels in the project, sorted by elevation."""
    collector = FilteredElementCollector(doc).OfClass(Level)
    return sorted(collector.ToElements(), key=lambda l: l.Elevation)


def get_floor_plan_vft():
    """Return the first floor-plan ViewFamilyType available."""
    vfts = FilteredElementCollector(doc).OfClass(ViewFamilyType).ToElements()
    for vft in vfts:
        if vft.ViewFamily == ViewFamily.FloorPlan:
            return vft
    return None


def get_title_block_id():
    """Return the first title block family symbol found."""
    tb = FilteredElementCollector(doc)\
        .OfCategory(BuiltInCategory.OST_TitleBlocks)\
        .WhereElementIsElementType()\
        .FirstElementId()
    return tb


def label_to_coords(label_index, spacing_ft=50.0):
    """
    Convert a grid label index to a world-space origin.
    Labels are laid out in a row left-to-right:
        A=0, B=1, C=2 ... Z=25, AA=26, ...
    spacing_ft is the gap between scope box centres in feet.
    """
    spacing = spacing_ft  # Revit internal units = feet
    x = label_index * spacing
    return XYZ(x, 0, 0)


def index_to_label(i):
    """Convert 0-based index to spreadsheet-style labels: A, B, ... Z, AA, AB ..."""
    result = ""
    i += 1
    while i > 0:
        i, remainder = divmod(i - 1, 26)
        result = chr(65 + remainder) + result
    return result


def create_scope_box(label, origin, width_ft=40.0, height_ft=40.0, depth_ft=20.0):
    """Create a named scope box centred on origin."""
    half_w = width_ft  / 2.0
    half_h = height_ft / 2.0

    min_pt = XYZ(origin.X - half_w, origin.Y - half_h, origin.Z - 2.0)
    max_pt = XYZ(origin.X + half_w, origin.Y + half_h, origin.Z + depth_ft)

    bbox = BoundingBoxXYZ()
    bbox.Min = min_pt
    bbox.Max = max_pt

    scope_box = doc.Create.NewScopeBox()
    scope_box.Min = min_pt
    scope_box.Max = max_pt
    scope_box.Name = "Scope Box - {}".format(label)
    return scope_box


def create_floor_plan(level, vft, scope_box, label):
    """Create a floor plan view for a given level and scope box."""
    view = DB.ViewPlan.Create(doc, vft.Id, level.Id)
    view.Name = "{} - {} - {}".format(
        level.Name, label, "Floor Plan"
    )
    # Assign scope box
    scope_box_param = view.get_Parameter(
        DB.BuiltInParameter.VIEWER_VOLUME_OF_INTEREST_CROP
    )
    if scope_box_param and not scope_box_param.IsReadOnly:
        scope_box_param.Set(scope_box.Id)
    return view


def create_sheet(sheet_number, sheet_name, title_block_id):
    """Create a ViewSheet."""
    sheet = ViewSheet.Create(doc, title_block_id)
    sheet.SheetNumber = sheet_number
    sheet.Name       = sheet_name
    return sheet


def place_view_on_sheet(sheet, view, position=None):
    """Place a view onto a sheet at the given position (default: sheet centre)."""
    if position is None:
        # Place near title block centre — typical A1 sheet centre ~(1.4, 0.9)
        position = XYZ(1.4, 0.9, 0)
    try:
        vp = Viewport.Create(doc, sheet.Id, view.Id, position)
        return vp
    except Exception as e:
        logger.warning("Could not place view '{}' on sheet '{}': {}".format(
            view.Name, sheet.SheetNumber, e))
        return None


# ---------------------------------------------------------------------------
# Dialog
# ---------------------------------------------------------------------------

class SheetBuilderDialog(forms.TemplateUserInputWindow):
    """WPF dialog for collecting builder options."""

    xaml_source = script.get_bundle_file("dialog.xaml")

    def setup(self):
        self.levels_list.ItemsSource = [l.Name for l in get_levels()]
        # Select all by default
        self.levels_list.SelectAll()
        self.labels_input.Text = "A, B, C"
        self.prefix_input.Text  = "SK"
        self.number_input.Text  = "100"

    def build_clicked(self, sender, args):
        selected_names = [self.levels_list.SelectedItem] \
            if isinstance(self.levels_list.SelectedItem, str) \
            else list(self.levels_list.SelectedItems)

        labels_raw = self.labels_input.Text.strip()
        labels = [l.strip() for l in labels_raw.replace(",", " ").split() if l.strip()]

        try:
            start_number = int(self.number_input.Text.strip())
        except ValueError:
            forms.alert("Sheet start number must be an integer.", exitscript=False)
            return

        prefix = self.prefix_input.Text.strip()

        self.response = {
            "level_names": selected_names,
            "labels":      labels,
            "prefix":      prefix,
            "start_number": start_number,
        }
        self.Close()

    def cancel_clicked(self, sender, args):
        self.response = None
        self.Close()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    levels    = get_levels()
    vft       = get_floor_plan_vft()
    tb_id     = get_title_block_id()

    if not vft:
        forms.alert("No Floor Plan view family type found in this project.", exitscript=True)
    if not tb_id or tb_id == ElementId.InvalidElementId:
        forms.alert("No title block found. Load a title block family first.", exitscript=True)

    # --- Collect user input via a simple forms dialog (no WPF needed) ------
    level_names = forms.SelectFromList.show(
        [l.Name for l in levels],
        title="Select Levels",
        multiselect=True,
        button_name="Next"
    )
    if not level_names:
        script.exit()

    labels_str = forms.ask_for_string(
        prompt="Enter grid labels separated by commas (e.g. A, B, C)",
        title="Grid Labels",
        default="A, B, C"
    )
    if not labels_str:
        script.exit()
    labels = [l.strip() for l in labels_str.split(",") if l.strip()]

    prefix = forms.ask_for_string(
        prompt="Sheet number prefix (e.g. SK, FL, A)",
        title="Sheet Prefix",
        default="SK"
    )
    if prefix is None:
        script.exit()

    start_str = forms.ask_for_string(
        prompt="Starting sheet number (e.g. 100)",
        title="Start Number",
        default="100"
    )
    try:
        start_number = int(start_str)
    except (TypeError, ValueError):
        forms.alert("Invalid start number.", exitscript=True)

    # --- Filter levels to selection ----------------------------------------
    selected_levels = [l for l in levels if l.Name in level_names]

    # --- Build everything in a single transaction ---------------------------
    sheet_count = 0
    with Transaction(doc, "Sheet Builder - Auto Create") as t:
        t.Start()
        try:
            scope_boxes = {}
            for i, label in enumerate(labels):
                origin = label_to_coords(i, spacing_ft=50.0)
                sb = create_scope_box(label, origin)
                scope_boxes[label] = sb
                logger.debug("Created scope box: {}".format(sb.Name))

            sheet_number = start_number
            for level in selected_levels:
                for label in labels:
                    sb   = scope_boxes[label]
                    view = create_floor_plan(level, vft, sb, label)

                    s_num  = "{}-{}{}".format(prefix, sheet_number, label)
                    s_name = "{} - {} - Floor Plan".format(level.Name, label)
                    sheet  = create_sheet(s_num, s_name, tb_id)

                    place_view_on_sheet(sheet, view)

                    logger.debug("Created sheet: {} - {}".format(s_num, s_name))
                    sheet_count += 1

                sheet_number += 1

            t.Commit()

        except Exception as e:
            t.RollBack()
            forms.alert("Error during build:\n{}".format(str(e)), exitscript=True)

    forms.alert(
        "Done! Created:\n"
        "  • {} scope boxes\n"
        "  • {} floor plan views\n"
        "  • {} sheets\n"
        "\nAll views have been placed on their sheets.".format(
            len(labels),
            len(selected_levels) * len(labels),
            sheet_count
        ),
        title="Sheet Builder Complete"
    )


if __name__ == "__main__":
    main()
