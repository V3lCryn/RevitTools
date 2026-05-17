# -*- coding: utf-8 -*-
"""
Sheet Index Export
------------------
Exports a full sheet index to CSV — sheet number, name, revision,
designed by, checked by, and issue date.

Output is saved to the same folder as the Revit model (or Desktop as fallback).
"""

from pyrevit import revit, DB, forms, script
from Autodesk.Revit.DB import (
    FilteredElementCollector, ViewSheet,
    BuiltInParameter
)
import csv
import os
import datetime

doc    = revit.doc
logger = script.get_logger()


def get_param_value(element, bip):
    """Safely retrieve a BuiltInParameter string value."""
    try:
        param = element.get_Parameter(bip)
        if param:
            return param.AsString() or param.AsValueString() or ""
    except Exception:
        pass
    return ""


def get_sheets():
    return sorted(
        FilteredElementCollector(doc).OfClass(ViewSheet).ToElements(),
        key=lambda s: s.SheetNumber
    )


def get_output_path():
    """Try to save next to the model; fall back to Desktop."""
    model_path = doc.PathName
    if model_path:
        folder = os.path.dirname(model_path)
        if os.path.isdir(folder):
            return folder
    return os.path.expanduser("~/Desktop")


def main():
    sheets = get_sheets()
    if not sheets:
        forms.alert("No sheets found in the project.")
        return

    forms.alert(
        "Found {} sheets. Click OK to export the index to CSV.".format(len(sheets)),
        title="Sheet Index Export",
        ok=True
    )

    rows = []
    for sheet in sheets:
        rows.append({
            "Sheet Number": sheet.SheetNumber,
            "Sheet Name":   sheet.Name,
            "Revision":     get_param_value(sheet, BuiltInParameter.SHEET_CURRENT_REVISION),
            "Revision Date":get_param_value(sheet, BuiltInParameter.SHEET_CURRENT_REVISION_DATE),
            "Designed By":  get_param_value(sheet, BuiltInParameter.SHEET_DESIGNED_BY),
            "Checked By":   get_param_value(sheet, BuiltInParameter.SHEET_CHECKED_BY),
            "Approved By":  get_param_value(sheet, BuiltInParameter.SHEET_APPROVED_BY),
            "Issue Date":   get_param_value(sheet, BuiltInParameter.SHEET_ISSUE_DATE),
        })

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename  = "SheetIndex_{}.csv".format(timestamp)
    folder    = get_output_path()
    filepath  = os.path.join(folder, filename)

    fieldnames = ["Sheet Number", "Sheet Name", "Revision", "Revision Date",
                  "Designed By", "Checked By", "Approved By", "Issue Date"]

    try:
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
    except Exception as e:
        forms.alert("Failed to write CSV:\n{}".format(str(e)))
        return

    forms.alert(
        "Sheet index exported ({} sheets):\n\n{}".format(len(rows), filepath),
        title="Export Complete"
    )


if __name__ == "__main__":
    main()
