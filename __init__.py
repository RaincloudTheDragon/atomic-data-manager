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

This file contains Atomic's global properties and handles the
registration for all packages within the add-on.

"""

import bpy
from bpy.utils import register_class
from .utils import compat
from . import ops
from . import ui
from .ui import inspect_ui
from . import rainys_repo_deployer

# Host-unique Deploy operator class returned by rainys_repo_deployer.register()
_rainys_repo_deploy_op = None

# Atomic Data Manager Properties
class ATOMIC_PG_main(bpy.types.PropertyGroup):
    # main panel toggle buttons
    collections: bpy.props.BoolProperty(default=False)
    images: bpy.props.BoolProperty(default=False)
    lights: bpy.props.BoolProperty(default=False)
    materials: bpy.props.BoolProperty(default=False)
    node_groups: bpy.props.BoolProperty(default=False)
    objects: bpy.props.BoolProperty(default=False)
    particles: bpy.props.BoolProperty(default=False)
    textures: bpy.props.BoolProperty(default=False)
    armatures: bpy.props.BoolProperty(default=False)
    actions: bpy.props.BoolProperty(default=False)
    texts: bpy.props.BoolProperty(default=False)
    worlds: bpy.props.BoolProperty(default=False)

    # inspect data-block search fields
    collections_field: bpy.props.StringProperty(
        update=inspect_ui.update_inspection)

    images_field: bpy.props.StringProperty(
        update=inspect_ui.update_inspection)

    lights_field: bpy.props.StringProperty(
        update=inspect_ui.update_inspection)

    materials_field: bpy.props.StringProperty(
        update=inspect_ui.update_inspection)

    node_groups_field: bpy.props.StringProperty(
        update=inspect_ui.update_inspection)

    particles_field: bpy.props.StringProperty(
        update=inspect_ui.update_inspection)

    textures_field: bpy.props.StringProperty(
        update=inspect_ui.update_inspection)

    objects_field: bpy.props.StringProperty(
        update=inspect_ui.update_inspection)

    armatures_field: bpy.props.StringProperty(
        update=inspect_ui.update_inspection)

    actions_field: bpy.props.StringProperty(
        update=inspect_ui.update_inspection)

    texts_field: bpy.props.StringProperty(
        update=inspect_ui.update_inspection)

    worlds_field: bpy.props.StringProperty(
        update=inspect_ui.update_inspection)

    # enum for the inspection mode that is currently active
    active_inspection: bpy.props.EnumProperty(
        items=[
            (
                'COLLECTIONS',
                'Collections',
                'Collections'
            ),
            (
                'IMAGES',
                'Images',
                'Images'
            ),
            (
                'LIGHTS',
                'Lights',
                'Lights'
            ),
            (
                'MATERIALS',
                'Materials',
                'Materials'
            ),
            (
                'NODE_GROUPS',
                'Node Groups',
                'Node Groups'
            ),
            (
                'PARTICLES',
                'Particles',
                'Particles'
            ),
            (
                'TEXTURES',
                'Textures',
                'Textures'
            ),
            (
                'WORLDS',
                'Worlds',
                'Worlds'
            ),
            (
                'OBJECTS',
                'Objects',
                'Objects'
            ),
            (
                'ARMATURES',
                'Armatures',
                'Armatures'
            ),
            (
                'ACTIONS',
                'Actions',
                'Actions'
            ),
            (
                'TEXTS',
                'Texts',
                'Texts'
            )
        ],
        default='COLLECTIONS'
    )

    # enum for the type of data being shown in the stats panel
    stats_mode: bpy.props.EnumProperty(
        items=[
            (
                'OVERVIEW',  # identifier
                'Overview',  # title
                'Overview',  # description
                'FILE',      # icon
                0            # number / id
            ),
            (
                'STORAGE',
                'Storage',
                'Local datablocks vs linked libraries',
                'DISK_DRIVE',
                11
            ),
            (
                'OVERRIDES',
                'Overrides',
                'Library override hierarchies written into this .blend',
                'LIBRARY_DATA_OVERRIDE',
                13
            ),
            (
                'COLLECTIONS',
                'Collections',
                'Collections',
                'GROUP',
                1
            ),
            (
                'IMAGES',
                'Images',
                'Images',
                'IMAGE_DATA',
                2
            ),
            (
                'LIGHTS',
                'Lights',
                'Lights',
                'LIGHT',
                3
            ),
            (
                'MATERIALS',
                'Materials',
                'Materials',
                'MATERIAL',
                4
            ),
            (
                'OBJECTS',
                'Objects',
                'Objects',
                'OBJECT_DATA',
                5
            ),
            (
                'NODE_GROUPS',
                'Node Groups',
                'Node Groups',
                'NODETREE',
                6
            ),
            (
                'PARTICLES',
                'Particle Systems',
                'Particle Systems',
                'PARTICLES',
                7
            ),
            (
                'TEXTURES',
                'Textures',
                'Textures',
                'TEXTURE',
                8
            ),
            (
                'WORLDS',
                'Worlds',
                'Worlds',
                'WORLD',
                9
            ),
            (
                'ARMATURES',
                'Armatures',
                'Armatures',
                'ARMATURE_DATA',
                10
            ),
            (
                'ACTIONS',
                'Actions',
                'Actions',
                'ACTION',
                12
            ),
            (
                'TEXTS',
                'Texts',
                'Texts',
                'TEXT',
                14
            )
        ],
        default='OVERVIEW'
    )

    # text field for the inspect rename operator
    rename_field: bpy.props.StringProperty()

    # search field for the inspect replace operator
    replace_field: bpy.props.StringProperty()

    # progress tracking properties for timer-based operations
    is_operation_running: bpy.props.BoolProperty(default=False)
    operation_progress: bpy.props.FloatProperty(
        default=0.0, 
        min=0.0, 
        max=100.0,
        subtype='PERCENTAGE'  # This makes it display as percentage
    )
    operation_status: bpy.props.StringProperty(default="")
    cancel_operation: bpy.props.BoolProperty(default=False)


def _on_undo_pre(scene):
    """Handler called before undo - invalidate cache."""
    from .ops import main_ops
    from .utils.compat import invalidate_cache
    main_ops._invalidate_cache()
    invalidate_cache()


def _load_post_invalidate_storage(_dummy):
    # Drop unused/RNA caches on file load — same filepath can keep a stale
    # graph used-set after revert/reload/remap otherwise.
    from .ops import main_ops
    from .utils.compat import invalidate_cache
    main_ops._invalidate_cache()
    invalidate_cache()


def _load_pre_end_taskbar(_dummy):
    # File load swaps Scene.atomic without going through our property setter,
    # so a mid-scan open never calls wm_progress.end() and the clear-hook
    # leaves a stuck OS bar. Kill the session before the scene is replaced.
    from .utils import wm_progress
    wm_progress.end()


def register():
    register_class(ATOMIC_PG_main)
    bpy.types.Scene.atomic = bpy.props.PointerProperty(type=ATOMIC_PG_main)

    # atomic package registration
    ui.register()
    ops.register()
    
    # Register undo handler to invalidate cache
    bpy.app.handlers.undo_pre.append(_on_undo_pre)
    bpy.app.handlers.load_pre.append(_load_pre_end_taskbar)
    bpy.app.handlers.load_post.append(_load_post_invalidate_storage)

    # Opt-in Rainy's Extensions Deploy operator (prefs UI only; no auto-run)
    global _rainys_repo_deploy_op
    _rainys_repo_deploy_op = rainys_repo_deployer.register(
        "atomic.deploy_rainys_repo"
    )


def unregister():
    global _rainys_repo_deploy_op
    rainys_repo_deployer.unregister(_rainys_repo_deploy_op)
    _rainys_repo_deploy_op = None

    # Remove undo handler
    if _on_undo_pre in bpy.app.handlers.undo_pre:
        bpy.app.handlers.undo_pre.remove(_on_undo_pre)
    if _load_pre_end_taskbar in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(_load_pre_end_taskbar)
    if _load_post_invalidate_storage in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_load_post_invalidate_storage)
    
    # atomic package unregistration
    ui.unregister()
    ops.unregister()

    compat.safe_unregister_class(ATOMIC_PG_main)
    compat.safe_del_type_attr(bpy.types.Scene, "atomic")
