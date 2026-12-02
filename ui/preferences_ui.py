"""
Copyright (C) 2019 Remington Creative

This file is part of Atomic Data Manager.

Atomic Data Manager is free software: you can redistribute
it and/or modify it under the terms of the GNU General Public License
as published by the Free Software Foundation, either version 3 of the
License, or (at your option) any later version.

Atomic Data Manager is distributed in the hope that it will
be useful, but WITHOUT ANY WARRANTY; without even the implied warranty
of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU
General Public License for more details.

You should have received a copy of the GNU General Public License along
with Atomic Data Manager.  If not, see <https://www.gnu.org/licenses/>.

---

This file contains the Atomic preferences UI, preferences properties, and
some functions for syncing the preference properties with external factors.

"""

import bpy
import os
from bpy.utils import register_class
from ..utils import compat
from .. import config
from .. import rainys_repo_deployer
import sys
# updater removed in Blender 4.5 extension format

# Get the root module name dynamically
def _get_addon_module_name():
    """Get the root addon module name for bl_idname."""
    # In Blender 5.0 extensions loaded via VSCode, the module name is the full path
    # e.g., "bl_ext.vscode_development.atomic_data_manager"
    # We need to get it from the parent package (atomic_data_manager)
    try:
        # Get parent package name from __package__ (remove .ui suffix)
        if __package__:
            parent_pkg = __package__.rsplit('.', 1)[0] if '.' in __package__ else __package__
            # Get the actual module from sys.modules to get its __name__
            parent_module = sys.modules.get(parent_pkg)
            if parent_module and hasattr(parent_module, '__name__'):
                module_name = parent_module.__name__
                config.debug_print(f"[Atomic Debug] Using parent module __name__ as bl_idname: {module_name}")
                return module_name
            else:
                # Use the package name directly
                config.debug_print(f"[Atomic Debug] Using parent package name as bl_idname: {parent_pkg}")
                return parent_pkg
    except Exception as e:
        config.debug_print(f"[Atomic Debug] Could not get parent module name: {e}")
    
    # Last fallback
    module_name = "atomic_data_manager"
    config.debug_print(f"[Atomic Debug] Using fallback bl_idname: {module_name}")
    return module_name


def _get_addon_prefs():
    """Return this package's AddonPreferences (not another Atomic install)."""
    # Prefer exact extension key — critical when both rainys_extensions and
    # vscode_development copies are enabled; a property-name fallback would
    # return the wrong prefs and clobber config.enable_debug_prints etc.
    target = ATOMIC_PT_preferences_panel.bl_idname
    addons = bpy.context.preferences.addons
    if target in addons:
        ap = getattr(addons[target], "preferences", None)
        if ap is not None:
            return ap

    candidates = []
    for key, addon in addons.items():
        ap = getattr(addon, "preferences", None)
        if ap is None:
            continue
        if getattr(ap, "bl_idname", None) == target or key == target:
            return ap
        if hasattr(ap, "enable_missing_file_warning"):
            candidates.append(ap)

    # Only use property fallback when a single Atomic install is present
    if len(candidates) == 1:
        return candidates[0]
    return None


def _persist_prefs_sidecar(self=None, context=None):
    """Sync config.py and write the reload-safe preferences sidecar."""
    copy_prefs_to_config(self, context)
    try:
        from ..utils.prefs_sidecar import save_sidecar
        # Prefer the prefs instance that triggered the update when present
        prefs = self if self is not None and hasattr(
            self, "enable_debug_prints"
        ) else None
        save_sidecar(prefs)
    except Exception as e:
        config.debug_print(f"[Atomic Debug] Sidecar save skipped: {e}")


def _on_visible_pref_update(self, context):
    """Bool/string AddonPreferences change → config + sidecar."""
    _persist_prefs_sidecar(self, context)


def _on_include_fake_users_update(self, context):
    """Sync fake-user detection pref and drop stale unused/graph caches."""
    try:
        from ..utils.prefs_sidecar import is_restoring
        restoring = is_restoring()
    except Exception:
        restoring = False
    if restoring:
        return
    _persist_prefs_sidecar(self, context)
    try:
        from ..ops.main_ops import _invalidate_cache
        _invalidate_cache()
    except Exception as e:
        config.debug_print(
            f"[Atomic Debug] Cache invalidate after include_fake_users: {e}"
        )


class ATOMIC_PG_remap_search_path(bpy.types.PropertyGroup):
    """One search-root folder for missing-file remap."""

    path: bpy.props.StringProperty(
        name="Folder",
        description="Directory to search for missing .blend libraries and images",
        subtype="DIR_PATH",
        default="",
        update=lambda self, context: _persist_prefs_sidecar(),
    )


def iter_missing_file_basenames():
    """
    Yield unique basenames of currently missing libraries and images.

    Used by the pick-from-missing helper; prefs storage itself is basename-stable
    and does not depend on this list.
    """
    seen = set()
    try:
        from ..stats import missing as missing_stats

        for key in missing_stats.libraries():
            info = missing_stats.get_missing_library_info(key)
            if not info:
                continue
            filename = _normalize_blend_filename(
                info.get("filename") or info.get("filepath") or ""
            )
            if not filename:
                continue
            key_id = filename.lower()
            if key_id in seen:
                continue
            seen.add(key_id)
            yield filename

        for key in missing_stats.images():
            info = missing_stats.get_missing_image_info(key)
            if not info:
                continue
            filename = _normalize_blend_filename(
                info.get("filename") or info.get("filepath") or ""
            )
            if not filename:
                continue
            key_id = filename.lower()
            if key_id in seen:
                continue
            seen.add(key_id)
            yield filename
    except Exception as e:
        config.debug_print(f"[Atomic Debug] Missing-file basenames: {e}")


def iter_missing_library_basenames():
    """Backward-compatible alias for iter_missing_file_basenames."""
    yield from iter_missing_file_basenames()


class ATOMIC_PG_remap_filename_equivalent(bpy.types.PropertyGroup):
    """One missing basename ↔ on-disk file for remap search (libs + images)."""

    missing: bpy.props.StringProperty(
        name="Missing",
        description="Missing library/image filename (basename) to treat as "
                    "renamed. Permanent across blends; use Pick to fill from "
                    "currently missing files",
        default="",
        update=lambda self, context: _on_equiv_missing_update(self, context),
    )
    equivalent: bpy.props.StringProperty(
        name="Equivalent",
        description="On-disk file that should count as an exact hit for the "
                    "missing basename (basename is used when matching)",
        default="",
        subtype="FILE_PATH",
        update=lambda self, context: _persist_prefs_sidecar(),
    )


def _on_equiv_missing_update(self, context):
    """Normalize missing to basename, then persist."""
    try:
        normalized = _normalize_blend_filename(self.get("missing", ""))
        if self.get("missing", "") != normalized:
            self["missing"] = normalized
    except Exception:
        pass
    _persist_prefs_sidecar()


def _normalize_blend_filename(raw):
    """Basename only, stripped; empty if blank or enum placeholder."""
    raw = (raw or "").strip()
    # Legacy EnumProperty junk (default=0 → identifier "0", or NONE)
    if not raw or raw.upper() == "NONE" or raw == "0":
        return ""
    # Allow pasted / full paths; match logic compares basenames only
    return os.path.basename(raw.replace("\\", "/"))


def get_prefs_search_paths(prefs=None):
    """Return non-empty remap search path strings from addon preferences."""
    prefs = prefs or _get_addon_prefs()
    if not prefs or not hasattr(prefs, "remap_search_paths"):
        return []
    out = []
    seen = set()
    for item in prefs.remap_search_paths:
        raw = (item.path or "").strip()
        if not raw:
            continue
        norm = os.path.normpath(raw)
        key = norm.upper()
        if key in seen:
            continue
        seen.add(key)
        out.append(norm)
    return out


def set_prefs_search_paths(paths, prefs=None, ensure_one=True):
    """Replace preference remap search paths with the given list."""
    prefs = prefs or _get_addon_prefs()
    if not prefs or not hasattr(prefs, "remap_search_paths"):
        return False
    prefs.remap_search_paths.clear()
    seen = set()
    for raw in paths or []:
        raw = (raw or "").strip()
        if not raw:
            continue
        norm = os.path.normpath(raw)
        key = norm.upper()
        if key in seen:
            continue
        seen.add(key)
        item = prefs.remap_search_paths.add()
        item.path = norm
    if ensure_one and len(prefs.remap_search_paths) == 0:
        prefs.remap_search_paths.add()
    _persist_prefs_sidecar()
    return True


def get_prefs_filename_equivalents(prefs=None):
    """
    Return non-empty (missing, equivalent) basename pairs from preferences.
    """
    prefs = prefs or _get_addon_prefs()
    if not prefs or not hasattr(prefs, "remap_filename_equivalents"):
        return []
    out = []
    seen = set()
    for item in prefs.remap_filename_equivalents:
        a = _normalize_blend_filename(item.missing)
        b = _normalize_blend_filename(item.equivalent)
        if not a or not b:
            continue
        key = (a.lower(), b.lower())
        rev = (b.lower(), a.lower())
        if key in seen or rev in seen:
            continue
        seen.add(key)
        out.append((a, b))
    return out


def set_prefs_filename_equivalents(pairs, prefs=None, ensure_one=True):
    """Replace preference filename-equivalent rows from (missing, equivalent) pairs."""
    prefs = prefs or _get_addon_prefs()
    if not prefs or not hasattr(prefs, "remap_filename_equivalents"):
        return False
    prefs.remap_filename_equivalents.clear()
    seen = set()
    for missing, equivalent in pairs or []:
        a = _normalize_blend_filename(missing)
        b = _normalize_blend_filename(equivalent)
        if not a or not b:
            continue
        key = (a.lower(), b.lower())
        rev = (b.lower(), a.lower())
        if key in seen or rev in seen:
            continue
        seen.add(key)
        item = prefs.remap_filename_equivalents.add()
        item.missing = a
        item.equivalent = b
    if ensure_one and len(prefs.remap_filename_equivalents) == 0:
        prefs.remap_filename_equivalents.add()
    _persist_prefs_sidecar()
    return True


def record_filename_equivalent(missing_path_or_name, equivalent_path, prefs=None):
    """
    Upsert one basename pair into preferences (permanent static map).

    No-op when either side is empty or both basenames are identical (path-only
    fix). Dedupes against existing pairs (either direction).
    """
    a = _normalize_blend_filename(missing_path_or_name)
    b = _normalize_blend_filename(equivalent_path)
    if not a or not b or a.lower() == b.lower():
        return False

    prefs = prefs or _get_addon_prefs()
    if not prefs or not hasattr(prefs, "remap_filename_equivalents"):
        return False

    pairs = get_prefs_filename_equivalents(prefs)
    key = (a.lower(), b.lower())
    rev = (b.lower(), a.lower())
    for existing_a, existing_b in pairs:
        if (existing_a.lower(), existing_b.lower()) in (key, rev):
            return False

    # Prefer filling an empty trailing row over growing forever
    filled = False
    for item in prefs.remap_filename_equivalents:
        if not _normalize_blend_filename(item.missing) and not _normalize_blend_filename(
            item.equivalent
        ):
            item.missing = a
            item.equivalent = b
            filled = True
            break
    if not filled:
        item = prefs.remap_filename_equivalents.add()
        item.missing = a
        item.equivalent = b

    _persist_prefs_sidecar()
    return True


def build_filename_equivalence_map(pairs=None):
    """
    Map lowercased basename -> set of acceptable exact-match basenames
    (includes the key itself). Bidirectional per configured pair.
    """
    if pairs is None:
        pairs = get_prefs_filename_equivalents()
    mapping = {}
    for a, b in pairs or []:
        la, lb = a.lower(), b.lower()
        mapping.setdefault(la, {la}).add(lb)
        mapping.setdefault(lb, {lb}).add(la)
    return mapping


def ensure_remap_search_path_collection(collection):
    """Guarantee at least one path row exists in a CollectionProperty."""
    if collection is None:
        return
    if len(collection) == 0:
        collection.add()


def ensure_remap_filename_equivalent_collection(collection):
    """Guarantee at least one filename-equivalent row exists."""
    if collection is None:
        return
    if len(collection) == 0:
        collection.add()


def draw_remap_search_path_list(layout, collection, *, add_idname, remove_idname):
    """
    Draw editable folder rows: DIR_PATH field (folder picker).

    First row: path + Add (+ Remove only when more than one path).
    Extra rows: path + Remove. Always keeps at least one path.
    """
    ensure_remap_search_path_collection(collection)
    count = len(collection)

    for i, item in enumerate(collection):
        row = layout.row(align=True)
        row.prop(item, "path", text="")
        if i == 0:
            row.operator(add_idname, text="", icon="ADD")
        if count > 1:
            op = row.operator(remove_idname, text="", icon="REMOVE")
            op.index = i


def draw_remap_filename_equivalent_list(
    layout, collection, *, add_idname, remove_idname
):
    """
    Draw missing ↔ equivalent rows.

    Missing: permanent basename string (+ Pick from currently missing).
    Equivalent: FILE_PATH picker for the on-disk .blend.
    First row: fields + Add (+ Remove only when more than one row).
    Extra rows: fields + Remove. Always keeps at least one row.
    """
    ensure_remap_filename_equivalent_collection(collection)
    count = len(collection)

    header = layout.row(align=True)
    header.label(text="Missing library")
    header.label(text="Equivalent on disk")

    for i, item in enumerate(collection):
        row = layout.row(align=True)
        row.prop(item, "missing", text="")
        pick = row.operator(
            "atomic.remap_prefs_equiv_pick_missing",
            text="",
            icon="DOWNARROW_HLT",
        )
        pick.index = i
        row.prop(item, "equivalent", text="")
        if i == 0:
            row.operator(add_idname, text="", icon="ADD")
        if count > 1:
            op = row.operator(remove_idname, text="", icon="REMOVE")
            op.index = i


def _save_after_pref_change():
    """
    Persist user preferences after programmatic updates.
    """
    try:
        from ..utils.prefs_sidecar import save_sidecar
        save_sidecar()
    except Exception as e:
        config.debug_print(f"[Atomic Debug] Sidecar save skipped: {e}")
    bpy.ops.wm.save_userpref()


def set_enable_missing_file_warning(value):
    """
    Programmatically toggle the missing file warning preference.
    """
    ap = _get_addon_prefs()
    if not ap:
        return
    ap.enable_missing_file_warning = value
    copy_prefs_to_config(None, None)
    _save_after_pref_change()


def set_include_fake_users(value):
    """
    Programmatically toggle inclusion of fake users.
    """
    ap = _get_addon_prefs()
    if not ap:
        return
    # BoolProperty update syncs config/sidecar and invalidates unused caches.
    ap.include_fake_users = value


def set_enable_pie_menu_ui(value):
    """
    Programmatically toggle the pie menu UI preference.
    """
    ap = _get_addon_prefs()
    if not ap:
        return
    ap.enable_pie_menu_ui = value
    copy_prefs_to_config(None, None)
    _save_after_pref_change()




def copy_prefs_to_config(self, context):
    # copies the values of Atomic's preferences to the variables in
    # config.py for global use

    # Prefer the AddonPreferences instance from an update callback so we
    # never sync another installed Atomic package's prefs into this config.
    if self is not None and hasattr(self, "enable_debug_prints"):
        atomic_preferences = self
    else:
        atomic_preferences = _get_addon_prefs()
    if not atomic_preferences:
        return

    # visible atomic preferences
    config.enable_missing_file_warning = \
        atomic_preferences.enable_missing_file_warning

    config.enable_pie_menu_ui = \
        atomic_preferences.enable_pie_menu_ui

    config.include_fake_users = \
        atomic_preferences.include_fake_users

    config.enable_debug_prints = \
        atomic_preferences.enable_debug_prints

    config.storage_navigate_frame_view = \
        atomic_preferences.storage_navigate_frame_view

    config.safe_clean_empty_scene = \
        atomic_preferences.safe_clean_empty_scene

    config.remap_search_roots = ";".join(get_prefs_search_paths(atomic_preferences))

    # missing↔equivalent filename pairs as "a=b;c=d"
    config.remap_filename_equivalents = ";".join(
        f"{a}={b}" for a, b in get_prefs_filename_equivalents(atomic_preferences)
    )

    # hidden atomic preferences
    config.pie_menu_type = \
        atomic_preferences.pie_menu_type

    config.pie_menu_alt = \
        atomic_preferences.pie_menu_alt

    config.pie_menu_any = \
        atomic_preferences.pie_menu_any

    config.pie_menu_ctrl = \
        atomic_preferences.pie_menu_ctrl

    config.pie_menu_oskey = \
        atomic_preferences.pie_menu_oskey

    config.pie_menu_shift = \
        atomic_preferences.pie_menu_shift


def update_pie_menu_hotkeys(self, context):
    # Avoid double-registering keymaps while sidecar restore setattr-triggers
    try:
        from ..utils.prefs_sidecar import is_restoring
        if is_restoring():
            return
    except Exception:
        pass

    atomic_preferences = (
        self if self is not None and hasattr(self, "enable_pie_menu_ui")
        else _get_addon_prefs()
    )
    if not atomic_preferences:
        return

    # add the hotkeys if the preference is enabled
    if atomic_preferences.enable_pie_menu_ui:
        add_pie_menu_hotkeys()

    # remove the hotkeys otherwise
    else:
        remove_pie_menu_hotkeys()

    _persist_prefs_sidecar(self, context)


def add_pie_menu_hotkeys():
    # adds the pie menu hotkeys to blender's addon keymaps

    global keymaps
    keyconfigs = bpy.context.window_manager.keyconfigs.addon

    # check to see if a window keymap already exists
    if "Window" in keyconfigs.keymaps.keys():
        km = keyconfigs.keymaps['Window']

    # if not, crate a new one
    else:
        km = keyconfigs.keymaps.new(
            name="Window",
            space_type='EMPTY',
            region_type='WINDOW'
        )

    # add a new keymap item to that keymap
    kmi = km.keymap_items.new(
        idname="atomic.invoke_pie_menu_ui",
        type=config.pie_menu_type,
        value="PRESS",
        alt=config.pie_menu_alt,
        any=config.pie_menu_any,
        ctrl=config.pie_menu_ctrl,
        oskey=config.pie_menu_oskey,
        shift=config.pie_menu_shift,
    )

    # # point the keymap item to our pie menu
    # kmi.properties.name = "ATOMIC_MT_main_pie"
    keymaps.append((km, kmi))


def remove_pie_menu_hotkeys():
    # removes the pie menu hotkeys from blender's addon keymaps if they
    # exist there

    global keymaps

    # remove each hotkey in our keymaps list if it exists in blenders
    # addon keymaps
    for km, kmi in keymaps:
        km.keymap_items.remove(kmi)

    # clear our keymaps list
    keymaps.clear()


# Atomic Data Manager Preference Panel UI
class ATOMIC_PT_preferences_panel(bpy.types.AddonPreferences):
    # bl_idname must match the add-on's module name exactly
    # Get it dynamically to ensure it matches what Blender registered
    bl_idname = _get_addon_module_name()

    # visible atomic preferences
    enable_missing_file_warning: bpy.props.BoolProperty(
        description="Display a warning on startup if Atomic detects "
                    "missing files in your project",
        default=True,
        update=_on_visible_pref_update,
    )

    include_fake_users: bpy.props.BoolProperty(
        name="Include Fake Users",
        description="Include data-blocks kept only by fake users in unused "
                    "detection (Smart Select / Clean). Off: fake-user trees "
                    "are treated as used roots",
        default=False,
        update=_on_include_fake_users_update,
    )

    enable_pie_menu_ui: bpy.props.BoolProperty(
        description="Enable the Atomic pie menu UI, so you can clean "
                    "your project from anywhere.",
        default=True,
        update=update_pie_menu_hotkeys
    )

    enable_debug_prints: bpy.props.BoolProperty(
        description="Enable debug print statements in the console",
        default=False,
        update=_on_visible_pref_update,
    )

    storage_navigate_frame_view: bpy.props.BoolProperty(
        name="Frame View on Storage Navigate",
        description="When clicking a storage index row, frame the user object "
                    "in the 3D viewport (off by default: only selects and "
                    "activates)",
        default=False,
        update=_on_visible_pref_update,
    )

    safe_clean_empty_scene: bpy.props.BoolProperty(
        name="Safe Clean (Empty Scene)",
        description="During Clean/Nuke, switch all windows to an empty "
                    "temporary scene before removing data-blocks, then "
                    "restore. Avoids Blender viewport draw crashes on heavy "
                    "files after mass deletes (recommended; default on)",
        default=True,
        update=_on_visible_pref_update,
    )

    remap_search_paths: bpy.props.CollectionProperty(
        type=ATOMIC_PG_remap_search_path,
        name="Default Remap Search Roots",
        description="Folders used as the starting search roots when remapping "
                    "missing libraries and images (Search dialog)",
    )

    remap_filename_equivalents: bpy.props.CollectionProperty(
        type=ATOMIC_PG_remap_filename_equivalent,
        name="Filename Hit Equivalents",
        description="Permanent basename map: treat renamed library/image names "
                    "as exact Search hits. Pairs are learned on Relink and "
                    "stored across blends",
    )

    # hidden atomic preferences
    pie_menu_type: bpy.props.StringProperty(
        default="D"
    )

    pie_menu_alt: bpy.props.BoolProperty(
        default=False
    )

    pie_menu_any: bpy.props.BoolProperty(
        default=False
    )

    pie_menu_ctrl: bpy.props.BoolProperty(
        default=False
    )

    pie_menu_oskey: bpy.props.BoolProperty(
        default=False
    )

    pie_menu_shift: bpy.props.BoolProperty(
        default=False
    )

    # updater properties removed

    def draw(self, context):
        layout = self.layout
        
        # Debug: verify draw is being called
        config.debug_print("[Atomic Debug] Preferences draw() method called")

        split = layout.split()

        # left column
        col = split.column()

        # enable missing file warning toggle
        col.prop(
            self,
            "enable_missing_file_warning",
            text="Show Missing File Warning"
        )

        # right column
        col = split.column()

        # ignore fake users toggle
        col.prop(
            self,
            "include_fake_users",
            text="Include Fake Users"
        )

        # enable debug prints toggle
        col.prop(
            self,
            "enable_debug_prints",
            text="Enable Debug Prints"
        )

        # storage navigation
        col.prop(
            self,
            "storage_navigate_frame_view",
            text="Frame View on Storage Navigate",
        )

        # Safe Clean: empty-scene shield for bulk deletes
        col.prop(
            self,
            "safe_clean_empty_scene",
            text="Safe Clean (Empty Scene)",
        )

        # Remap / missing-file search defaults
        layout.separator()
        box = layout.box()
        box.label(text="Missing File Search (Remap)")
        draw_remap_search_path_list(
            box,
            self.remap_search_paths,
            add_idname="atomic.remap_prefs_path_add",
            remove_idname="atomic.remap_prefs_path_remove",
        )

        # Filename renames that should still count as exact hits (#21)
        layout.separator()
        box = layout.box()
        box.label(text="Filename Hit Equivalents (Remap)")
        box.label(
            text="Permanent basename map (missing ↔ on-disk). Auto-learned on Relink",
            icon="INFO",
        )
        draw_remap_filename_equivalent_list(
            box,
            self.remap_filename_equivalents,
            add_idname="atomic.remap_prefs_equiv_add",
            remove_idname="atomic.remap_prefs_equiv_remove",
        )

        # pie menu settings
        pie_split = col.split(factor=0.55)  # nice

        # enable pie menu ui toggle
        pie_split.prop(
            self,
            "enable_pie_menu_ui",
            text="Enable Pie Menu"
        )

        # put the property in a row so it can be disabled
        pie_row = pie_split.row()
        pie_row.enabled = self.enable_pie_menu_ui

        if pie_row.enabled:
            # keymap item that contains our pie menu hotkey
            # note: keymap item index hardcoded with an index -- may be
            # dangerous if more keymap items are added
            kmi = bpy.context.window_manager.keyconfigs.addon.keymaps[
                'Window'].keymap_items[0]

            # hotkey property
            pie_row.prop(
                kmi,
                "type",
                text="",
                full_event=True
            )

            # update hotkey preferences
            self.pie_menu_type = kmi.type
            self.pie_menu_any = kmi.any
            self.pie_menu_alt = kmi.alt
            self.pie_menu_ctrl = kmi.ctrl
            self.pie_menu_oskey = kmi.oskey
            self.pie_menu_shift = kmi.shift

        separator = layout.row()  # extra space

        # Opt-in deploy for Rainy's Extensions catalog remote
        rainys_repo_deployer.draw_preferences(
            layout,
            operator_id="atomic.deploy_rainys_repo",
        )

        # update config with any new preferences
        copy_prefs_to_config(None, None)


class ATOMIC_OT_remap_prefs_path_add(bpy.types.Operator):
    """Add a folder row to remap search defaults"""
    bl_idname = "atomic.remap_prefs_path_add"
    bl_label = "Add Remap Search Folder"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        prefs = _get_addon_prefs()
        if not prefs:
            return {"CANCELLED"}
        prefs.remap_search_paths.add()
        _persist_prefs_sidecar()
        try:
            from ..ops.missing_file_ops import clear_blend_search_index
            clear_blend_search_index()
        except Exception:
            pass
        return {"FINISHED"}


class ATOMIC_OT_remap_prefs_path_remove(bpy.types.Operator):
    """Remove a folder row from remap search defaults"""
    bl_idname = "atomic.remap_prefs_path_remove"
    bl_label = "Remove Remap Search Folder"
    bl_options = {"INTERNAL"}

    index: bpy.props.IntProperty(default=0)

    def execute(self, context):
        prefs = _get_addon_prefs()
        if not prefs:
            return {"CANCELLED"}
        if len(prefs.remap_search_paths) <= 1:
            return {"CANCELLED"}
        if 0 <= self.index < len(prefs.remap_search_paths):
            prefs.remap_search_paths.remove(self.index)
            _persist_prefs_sidecar()
            try:
                from ..ops.missing_file_ops import clear_blend_search_index
                clear_blend_search_index()
            except Exception:
                pass
        return {"FINISHED"}


class ATOMIC_OT_remap_prefs_equiv_add(bpy.types.Operator):
    """Add a filename-equivalent row to remap defaults"""
    bl_idname = "atomic.remap_prefs_equiv_add"
    bl_label = "Add Filename Equivalent"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        prefs = _get_addon_prefs()
        if not prefs:
            return {"CANCELLED"}
        prefs.remap_filename_equivalents.add()
        _persist_prefs_sidecar()
        return {"FINISHED"}


class ATOMIC_OT_remap_prefs_equiv_remove(bpy.types.Operator):
    """Remove a filename-equivalent row from remap defaults"""
    bl_idname = "atomic.remap_prefs_equiv_remove"
    bl_label = "Remove Filename Equivalent"
    bl_options = {"INTERNAL"}

    index: bpy.props.IntProperty(default=0)

    def execute(self, context):
        prefs = _get_addon_prefs()
        if not prefs:
            return {"CANCELLED"}
        if len(prefs.remap_filename_equivalents) <= 1:
            return {"CANCELLED"}
        if 0 <= self.index < len(prefs.remap_filename_equivalents):
            prefs.remap_filename_equivalents.remove(self.index)
            _persist_prefs_sidecar()
        return {"FINISHED"}


def _pick_missing_enum_items(self, context):
    """Enum items for pick-from-missing dialog."""
    items = []
    for name in iter_missing_file_basenames():
        items.append((name, name, f"Missing file: {name}"))
    if not items:
        items.append(("", "(none)", "No missing files"))
    return items


class ATOMIC_OT_remap_prefs_equiv_pick_missing(bpy.types.Operator):
    """Fill Missing from a currently missing library or image basename"""
    bl_idname = "atomic.remap_prefs_equiv_pick_missing"
    bl_label = "Pick Missing File"
    bl_options = {"INTERNAL"}
    bl_property = "basename"

    index: bpy.props.IntProperty(default=0)
    basename: bpy.props.EnumProperty(
        name="Missing File",
        description="Choose a currently missing library or image basename",
        items=_pick_missing_enum_items,
    )

    def invoke(self, context, event):
        names = list(iter_missing_file_basenames())
        if not names:
            self.report({"WARNING"}, "No missing files in this blend")
            return {"CANCELLED"}
        return context.window_manager.invoke_props_dialog(self, width=360)

    def draw(self, context):
        self.layout.prop(self, "basename", text="")

    def execute(self, context):
        prefs = _get_addon_prefs()
        if not prefs:
            return {"CANCELLED"}
        name = _normalize_blend_filename(self.basename)
        if not name:
            return {"CANCELLED"}
        coll = prefs.remap_filename_equivalents
        if not (0 <= self.index < len(coll)):
            return {"CANCELLED"}
        coll[self.index].missing = name
        _persist_prefs_sidecar()
        return {"FINISHED"}


keymaps = []


def register():
    # PropertyGroups + prefs list ops before AddonPreferences
    for cls in (
        ATOMIC_PG_remap_search_path,
        ATOMIC_PG_remap_filename_equivalent,
        ATOMIC_OT_remap_prefs_path_add,
        ATOMIC_OT_remap_prefs_path_remove,
        ATOMIC_OT_remap_prefs_equiv_add,
        ATOMIC_OT_remap_prefs_equiv_remove,
        ATOMIC_OT_remap_prefs_equiv_pick_missing,
        ATOMIC_PT_preferences_panel,
    ):
        try:
            register_class(cls)
            config.debug_print(
                f"[Atomic Debug] Registered preferences class: {cls.__name__}"
                + (
                    f" with bl_idname: {cls.bl_idname}"
                    if hasattr(cls, "bl_idname")
                    else ""
                )
            )
        except Exception as e:
            print(
                f"[Atomic Error] Failed to register preferences class "
                f"{cls.__name__}: {e}"
            )
            import traceback
            traceback.print_exc()

    # Restore prefs wiped by disable/enable (VS Code Reload Addons)
    prefs = _get_addon_prefs()
    try:
        from ..utils.prefs_sidecar import restore_sidecar_into_prefs
        restore_sidecar_into_prefs(prefs)
    except Exception as e:
        print(f"[Atomic] Prefs sidecar restore failed: {e}")

    # make sure global preferences are updated on registration
    copy_prefs_to_config(None, None)
    prefs = _get_addon_prefs()
    if prefs and hasattr(prefs, "remap_search_paths"):
        ensure_remap_search_path_collection(prefs.remap_search_paths)
    if prefs and hasattr(prefs, "remap_filename_equivalents"):
        ensure_remap_filename_equivalent_collection(
            prefs.remap_filename_equivalents
        )

    # update keymaps
    add_pie_menu_hotkeys()


def unregister():
    # Snapshot before AddonPreferences RNA is freed by disable/enable
    try:
        from ..utils.prefs_sidecar import save_sidecar
        save_sidecar()
    except Exception as e:
        config.debug_print(f"[Atomic Debug] Sidecar save on unregister: {e}")

    for cls in (
        ATOMIC_PT_preferences_panel,
        ATOMIC_OT_remap_prefs_equiv_pick_missing,
        ATOMIC_OT_remap_prefs_equiv_remove,
        ATOMIC_OT_remap_prefs_equiv_add,
        ATOMIC_OT_remap_prefs_path_remove,
        ATOMIC_OT_remap_prefs_path_add,
        ATOMIC_PG_remap_filename_equivalent,
        ATOMIC_PG_remap_search_path,
    ):
        compat.safe_unregister_class(cls)

    remove_pie_menu_hotkeys()
