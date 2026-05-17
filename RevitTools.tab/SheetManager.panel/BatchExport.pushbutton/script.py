# -*- coding: utf-8 -*-
"""
Batch PDF Export
----------------
Select sheets from a list and export them all to PDF in one shot.
PDFs are named:  <SheetNumber> - <SheetName>.pdf

Output folder is chosen by the user via a folder browser dialog.
Requires Revit 2022+ for the built-in PDF export API.
For earlier versions, falls back to a print-to-PDF instruction.

Revit 2022+ API: DB.PDFExportOptions + doc.Export(...)
"""

from pyrevit import revit, DB, forms, script
from Autodesk.Revit.DB import (
    FilteredElementCollector, ViewSheet,
    PDFExportOptions, PDFPaperFormat, PDFPaperSource,
    ColorDepthType, RasterQualityType,
    Transaction
)
import os
import sys

doc    = revit.doc
logger = script.get_logger()

MIN_REVIT_FOR_PDF_API = 2022


def revit_version():
    try:
        return int(revit.app.VersionNumber)
    except Exception:
        return 0


def get_sheets():
    return sorted(
        FilteredElementCollector(doc).OfClass(ViewSheet).ToElements(),
        key=lambda s: s.SheetNumber
    )


def sanitize_filename(name):
    """Remove characters that are invalid in filenames."""
    invalid = r'\/:*?"<>|'
    for ch in invalid:
        name = name.replace(ch, "-")
    return name.strip()


def export_pdf_api(sheets, output_folder):
    """Use Revit 2022+ native PDF export."""
    options = PDFExportOptions()
    options.ColorDepth         = ColorDepthType.Color
    options.RasterQuality      = RasterQualityType.High
    options.PaperFormat        = PDFPaperFormat.UseSheetSize
    options.ZoomType           = DB.ZoomType.Zoom
    options.ZoomPercentage     = 100
    options.ExportQuality      = DB.PDFExportQualityType.DPI300
    options.HideScopeBoxes     = True
    options.HideUnreferencedViewTags = True
    options.StopOnError        = False
    options.ViewLinksInBlue    = False

    sheet_ids = [s.Id for s in sheets]

    # Export all sheets — Revit names the files automatically
    # by SheetNumber + SheetName when ExportOptions.FileName is empty
    result = doc.Export(output_folder, sheet_ids, options)
    return result


def main():
    ver = revit_version()

    sheets = get_sheets()
    if not sheets:
        forms.alert("No sheets found in this project.")
        return

    sheet_map = {
        "{} - {}".format(s.SheetNumber, s.Name): s
        for s in sheets
    }

    selected_labels = forms.SelectFromList.show(
        sorted(sheet_map.keys()),
        title="Select Sheets to Export",
        multiselect=True,
        button_name="Export to PDF"
    )
    if not selected_labels:
        script.exit()

    selected_sheets = [sheet_map[lbl] for lbl in selected_labels]

    # Choose output folder
    output_folder = forms.pick_folder(title="Select Output Folder")
    if not output_folder:
        script.exit()

    if ver >= MIN_REVIT_FOR_PDF_API:
        try:
            export_pdf_api(selected_sheets, output_folder)
            forms.alert(
                "Exported {} sheets to:\n{}".format(
                    len(selected_sheets), output_folder
                ),
                title="PDF Export Complete"
            )
        except Exception as e:
            forms.alert(
                "PDF export failed:\n{}\n\n"
                "You may need to export manually via File > Print.".format(str(e))
            )
    else:
        # Graceful fallback for Revit < 2022
        forms.alert(
            "Native PDF export requires Revit 2022 or later.\n"
            "Your version: {}\n\n"
            "To export, go to:\n"
            "  File > Print > Microsoft Print to PDF\n"
            "and select the sheets manually.".format(ver),
            title="Revit Version Too Old"
        )


if __name__ == "__main__":
    main()
