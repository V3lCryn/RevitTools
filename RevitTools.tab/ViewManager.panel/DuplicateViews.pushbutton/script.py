# -*- coding: utf-8 -*-
"""
Duplicate Views
---------------
Select one or more views and duplicate them (with or without detailing).
Optionally apply a name suffix to the copies (e.g. " - COPY", " - CD").

Duplicate modes:
  • Duplicate          — geometry only, no detail elements
  • With Detailing     — geometry + all 2D annotation
  • As Dependent       — creates a dependent view (shares crop)
"""

from pyrevit import revit, DB, forms, script
from Autodesk.Revit.DB import (
    FilteredElementCollector, View, ViewType,
    ViewDuplicateOption, Transaction
)

doc    = revit.doc
logger = script.get_logger()

SUPPORTED_VIEW_TYPES = {
    ViewType.FloorPlan,
    ViewType.CeilingPlan,
    ViewType.Elevation,
    ViewType.Section,
    ViewType.ThreeD,
    ViewType.DraftingView,
    ViewType.AreaPlan,
}

DUPLICATE_OPTIONS = {
    "Duplicate (geometry only)": ViewDuplicateOption.Duplicate,
    "Duplicate with Detailing":  ViewDuplicateOption.WithDetailing,
    "Duplicate as Dependent":    ViewDuplicateOption.AsDependent,
}


def get_duplicatable_views():
    all_views = FilteredElementCollector(doc).OfClass(View).ToElements()
    return [
        v for v in all_views
        if not v.IsTemplate
        and v.ViewType in SUPPORTED_VIEW_TYPES
        and v.CanViewBeDuplicated(ViewDuplicateOption.Duplicate)
    ]


def main():
    views = get_duplicatable_views()
    if not views:
        forms.alert("No duplicatable views found.")
        return

    view_dict = {v.Name: v for v in sorted(views, key=lambda v: v.Name)}
    selected_names = forms.SelectFromList.show(
        sorted(view_dict.keys()),
        title="Select Views to Duplicate",
        multiselect=True,
        button_name="Next"
    )
    if not selected_names:
        script.exit()

    selected_views = [view_dict[n] for n in selected_names]

    # Duplicate mode
    mode_name = forms.SelectFromList.show(
        list(DUPLICATE_OPTIONS.keys()),
        title="Duplicate Mode",
        multiselect=False,
        button_name="Next"
    )
    if not mode_name:
        script.exit()
    dup_option = DUPLICATE_OPTIONS[mode_name]

    # Name suffix
    suffix = forms.ask_for_string(
        prompt="Name suffix for copies (e.g. ' - COPY', leave blank for default ' - Copy'):",
        title="Name Suffix",
        default=" - Copy"
    )
    if suffix is None:
        script.exit()

    # Apply
    created = []
    errors  = []
    with Transaction(doc, "Duplicate Views") as t:
        t.Start()
        for view in selected_views:
            try:
                new_id   = view.Duplicate(dup_option)
                new_view = doc.GetElement(new_id)
                new_name = view.Name + suffix
                # Avoid name collisions by appending a counter
                base = new_name
                counter = 1
                while True:
                    try:
                        new_view.Name = new_name
                        break
                    except Exception:
                        new_name = "{} ({})".format(base, counter)
                        counter += 1
                created.append(new_view.Name)
            except Exception as e:
                errors.append("{}: {}".format(view.Name, str(e)))
        t.Commit()

    msg = "Duplicated {} views:\n{}".format(
        len(created),
        "\n".join("  • " + n for n in created[:20]) +
        ("\n  ... and {} more".format(len(created) - 20) if len(created) > 20 else "")
    )
    if errors:
        msg += "\n\nErrors:\n" + "\n".join(errors)
    forms.alert(msg, title="Duplicate Views Complete")


if __name__ == "__main__":
    main()
