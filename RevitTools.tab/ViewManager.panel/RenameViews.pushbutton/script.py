# -*- coding: utf-8 -*-
"""
Rename Views
------------
Batch rename views using find/replace, prefix, and/or suffix.
Select views from a list, define your rename rules, preview the result,
then apply.

Supports: Floor Plans, Ceiling Plans, Elevations, Sections, 3D Views, Drafting Views.
"""

from pyrevit import revit, DB, forms, script
from Autodesk.Revit.DB import (
    FilteredElementCollector, View, ViewType, Transaction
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


def get_renameable_views():
    """Return all non-template views of supported types."""
    all_views = FilteredElementCollector(doc).OfClass(View).ToElements()
    return [
        v for v in all_views
        if not v.IsTemplate
        and v.ViewType in SUPPORTED_VIEW_TYPES
        and v.Name != "<unnamed>"
    ]


def apply_rules(name, find, replace, prefix, suffix):
    """Apply rename rules to a single name string."""
    result = name
    if find:
        result = result.replace(find, replace)
    if prefix:
        result = prefix + result
    if suffix:
        result = result + suffix
    return result


def main():
    views = get_renameable_views()
    if not views:
        forms.alert("No renameable views found in the project.")
        return

    # Step 1: Select views
    view_dict = {v.Name: v for v in sorted(views, key=lambda v: v.Name)}
    selected_names = forms.SelectFromList.show(
        sorted(view_dict.keys()),
        title="Select Views to Rename",
        multiselect=True,
        button_name="Next"
    )
    if not selected_names:
        script.exit()

    selected_views = [view_dict[n] for n in selected_names]

    # Step 2: Rename rules
    find = forms.ask_for_string(
        prompt="Find text (leave blank to skip find/replace):",
        title="Find",
        default=""
    )
    if find is None:
        script.exit()

    replace = ""
    if find:
        replace = forms.ask_for_string(
            prompt="Replace '{}' with:".format(find),
            title="Replace",
            default=""
        )
        if replace is None:
            script.exit()

    prefix = forms.ask_for_string(
        prompt="Add prefix (leave blank to skip):",
        title="Prefix",
        default=""
    )
    if prefix is None:
        script.exit()

    suffix = forms.ask_for_string(
        prompt="Add suffix (leave blank to skip):",
        title="Suffix",
        default=""
    )
    if suffix is None:
        script.exit()

    # Step 3: Preview
    preview_lines = []
    rename_map = {}
    for v in selected_views:
        new_name = apply_rules(v.Name, find, replace, prefix, suffix)
        rename_map[v] = new_name
        preview_lines.append("  {} → {}".format(v.Name, new_name))

    confirm = forms.alert(
        "Preview ({} views):\n\n{}".format(
            len(selected_views),
            "\n".join(preview_lines[:30]) +
            ("\n  ... and {} more".format(len(preview_lines) - 30)
             if len(preview_lines) > 30 else "")
        ),
        title="Confirm Rename",
        yes=True,
        no=True
    )
    if not confirm:
        script.exit()

    # Step 4: Apply
    errors = []
    with Transaction(doc, "Batch Rename Views") as t:
        t.Start()
        for view, new_name in rename_map.items():
            try:
                view.Name = new_name
            except Exception as e:
                errors.append("{}: {}".format(view.Name, e))
        t.Commit()

    msg = "Renamed {} views.".format(len(rename_map) - len(errors))
    if errors:
        msg += "\n\nErrors ({}):\n{}".format(len(errors), "\n".join(errors))
    forms.alert(msg, title="Rename Views Complete")


if __name__ == "__main__":
    main()
