## [v2.17.4] - 2026-12-02

### Changes

- Vendor `rainys_repo_deployer` (replace bootstrap) and add Dependabot + sync workflow

## [v2.17.3] - 2026-12-01

### Fixes

- Clean / Smart Select: Geometry Nodes material users resolve by datablock identity so local namesake leftovers clean in one pass.

## [v2.17.2] - 2026-11-16

### Fixes

- Stats: split classic packed data from pack-linked archives; Storage uses one aligned status column with the PACKAGE icon.

## [v2.17.1] - 2026-11-10

### Fixes

- Clean / Smart Select: Rigify-style texts held only by orphaned objects are detected and cleaned.
- Clean: no longer AVs on texts-only Clean after a fast scan.
- Missing File Detection: nested library `//` paths no longer false-positive when they only resolve against the session file.

## [v2.17.0] - 2026-11-05

### Features

- Support text datablocks (#27).
- Missing File Detection: hover for expected path, click to copy.
- Support pack-linked archive libraries (#25).

### Fixes

- Missing File Detection: bypass key accelerator via dedicated buttons next to each filename.
- Missing File Detection: don't spawn an empty dialog when an archive library is present.

## [v2.16.0] - 2026-11-03

### Features

- **Remap**: Missing File Detection lists linked libraries with nested missing deps (file paths + parent link chains) and Open Source File spawns a new Blender session — not session-relinkable.

## [v2.15.0] - 2026-10-01

### Features

- **Storage / Overrides**: estimate library-override hierarchy DNA (shells + session ops), roll it into the owning collection in STORAGE, and list hierarchies in a new Overrides stats category with type-specific icons (including Geometry Nodes for GN groups).

## [v2.14.0] - 2026-09-30

### Features

- **Progress**: Smart Select / Clean / Search Missing mirror `operation_progress` on the Windows taskbar (ITaskbarList3) and use `layout.progress` in the main panel.
- **Remap (#24)**: Search/Replace missing image datablocks (UDIM / sequences) with the same session file index as libraries.

### Fixes

- **Progress**: steady taskbar bar (DNS clear-hook, unpatch before clear, end on file load); Search Missing mirrors the same path.
- **Remap**: Search Missing index lasts for the Blender executable (survives open/revert and addon reload); Missing File Detection Refresh updates the open dialog in place.
- **Clean**: one-pass purge for namesake rig trees with renamed `.001` peers; batched unused-name filter so cache-backed Clean dialogs open instantly.
- **Scan**: unbounded batches with hang-threshold UI yields; quieter unregister on quit after vscode reload.

## [v2.13.0] - 2026-09-28

### Features

- **Remap**: permanent basename filename equivalents; session Search Missing file index (Clear Cache / Clear Search Index / root changes rebuild it).
- **Nuke**: objects, armatures, and actions covered like Clean.

### Fixes

- **Clean / Smart Select**: orphaned local namesakes (objects/images/armatures) clear in one pass — recursive keepers, batched-scan carve-out, no armature cascade on Object remove; empty unused-cache entries are not trusted.

## [v2.12.0] - 2026-09-22

### Fixes

- **Remap (#23)**: Search/Replace prefer blend-relative library paths and fall back to absolute when anchors differ (no Relative Path checkbox).
- **Objects**: Geometry Nodes Object Info targets stay used; collection-less local namesakes with only phantom Scene users remain cleanable.

## [v2.11.1] - 2026-09-22

### Fixes

- **Materials**: Geometry Nodes modifier Material socket overrides (Blender 5.x) count as used, so local namesakes are not falsely cleanable.

## [v2.11.0] - 2026-09-21

### Features

- **Main panel**: Include Fake Users toggle (same preference as Addon Preferences); changing it invalidates unused caches.

### Fixes

- **Clean / Smart Select**: orphaned local namesakes (objects/materials that only share a name with linked/override IDs) are cleanable via pointer-safe remove; category toggles follow sanitized unused lists.

## [v2.10.3] - 2026-09-21

### Fixes

- **Clean / Geometry Nodes**: collections and objects reached only via Geometry Nodes modifier Collection/Object inputs (and Object Info sockets) stay marked used; Clean skips linked/override namesakes from stale lists.

## [v2.10.2] - 2026-09-10

### Fixes

- **Collections**: stale RNA used-set no longer flags in-scene collections after remap/reload (cache cleared on load, count signature, `collection_all` fallback; child-collection recursion fixed).

## [v2.10.1] - 2026-09-08

### Fixes

- **Remap**: filename hit equivalents use a missing-library dropdown and an on-disk file picker (no more free-text / enum recursion crash).

## [v2.10.0] - 2026-09-04

### Features

- **Remap (#20)**: multi-folder Search with per-row pickers, preference defaults, Save/Load Defaults, and a main-panel prefs cog.
- **Remap (#21)**: filename hit equivalents — treat renamed `.blend` basenames as exact Search hits.

### Fixes

- **Remap (#22)**: Search progress updates live in the dialog without moving the mouse (`region_popup` + `tag_refresh_ui`).

### Internal

- **Prefs sidecar**: AddonPreferences mirrored to user CONFIG JSON so values survive VS Code Reload Addons.

## [v2.9.3] - 2026-09-01

### Fixes

- **Materials**: usage and cleanability checks key by datablock identity so local CC3 ghost copies are not shielded by linked materials with the same name; storage navigate resolves the exact material via `id_ptr`; materials quick-scan no longer crashes on renamed analysis state.

## [v2.9.2] - 2026-08-24

### Fixes

- **Node groups**: nested Geometry Nodes groups used via linked/override parents (e.g. `get coordinate`) are no longer falsely marked cleanable.
- **Clean**: registers a Blender undo step so Atomic Undo can restore a purge.

## [v2.9.1] - 2026-08-24

### Fixes

- **Scan complete**: analysis timing posts as a normal Blender INFO report instead of lingering in the progress UI.

## [v2.9.0] - 2026-08-24

### Features

- **Smart Select / Clean**: incremental RNA scanning on heavy files—reference graph build, usage indices, and batched category passes (node groups, materials, actions, etc.) with live progress and **Analysis done in M:SS** on completion.

### Fixes

- **Cancel** during a scan no longer errors on cache invalidation.
- **Node groups / materials**: graph-based cleanability checks and incremental material session build replace one-shot hangs.

## [v2.8.1] - 2026-08-24

### Fixes

- **RNA / materials**: Smart Select no longer hangs on large files—material cleanability checks use a one-pass usage cache instead of per-material full-scene walks (issue #5 behavior unchanged).

## [v2.8.0] - 2026-08-21

### Features

- **Actions (#19)**: Smart Select / Clean / Inspect for unused actions (object, NLA, shape-key, and scene animation refs).
- **Safe Clean**: optional empty-scene wrapper (on by default) to avoid viewport crashes during bulk Clean/Nuke deletes.

### Fixes

- **RNA**: collection instances, Geometry Nodes Object/Collection inputs, and pose custom shapes stay marked used.
- **Storage navigate**: library overrides count as action/mesh/armature users (pure linked objects still skipped).
- **Materials (issue #5)**: unused detection follows scene reachability—orphan/ghost `users` no longer block cleanable materials.

## [v2.7.0] - 2026-07-10

### Features

- **Stats → Storage (#17)**: index **in-blend caches** — packed **GeoNodes bakes** (exact `bake_size` via DNA) and **physics point caches** (cloth, soft body, particles, rigid body, dynamic paint) when baked without disk/external storage; Mantaflow/fluid disk caches remain out of scope.
- **Stats → Storage (#18)**: **click a row name** to find scene users and select/activate the object; materials open the Shader Editor, actions open the Dope Sheet. Multiple users show a picker popup.
- **Preferences**: **Frame View on Storage Navigate** (off by default) — optionally frame the user in the 3D viewport after clicking a storage row.
- **Storage row icons**: GeoNodes bakes show **geometry-nodes** then **package** (packed) icons to distinguish baked data from node groups.

### Internal

- **Dev fixtures**: `testdata/` storage test `.blend` files (cloth, dynpaint, GeoNodes bakes, Mantaflow, particles, rigid body, soft body).
- **Release / LFS**: track `*.blend` via Git LFS; release workflow sparse-checkout and zip guard exclude `testdata/` from shipped builds.

### Documentation

- **README**: **Stats → Storage** section documents scope, icons, navigation, and exclusions (panel help text removed).

## [v2.6.3] - 2026-04-22

### Fixes

- **CC3 / iClone import caches**: `Scene['CC3ImportProps']` (e.g. `pbr_material_cache`) no longer blocks unused detection—when `material_all()` is empty, cache-only refs (including Blender’s 2× `users` per cell) are ignored for clean and RNA material scans (`stats/ghost_users.py`).

## [v2.6.2] - 2026-04-06

### Fixes

- **Clean / unused materials**: if **`Material.users` > 0** (and not only a fake user) but **`material_all()`** finds no references, the material is **no longer** treated as unused—avoids false positives when a **local** material shares a name with a **linked** one or Blender holds other unmodeled refs. The same rule applies to **RNA / Smart Select** scans (the unified scanner uses `analyze_unused_from_graph`, not only `materials_deep`).

## [v2.6.1] - 2026-03-27

### Fixes

- **Stats → Storage**: action byte estimates include **layered/slotted actions** (Blender 4.4+): keyframes in **channel bags** on strips are counted, so values are no longer stuck at the **256 B** minimum when `Action.fcurves` is empty.

## [v2.6.0] - 2026-03-27

### Features

- **Stats for Nerds — Storage**: local blend storage estimates (bytes per datablock type, largest IDs with type + library-override icons and names), including **collections**; packed totals on Overview. Implementation lives in `utils/compat` for reliable `bl_ext` loading.
- **Smart Select / Clean (issue #15)**: materials and images used in Geometry Nodes are detected on **library override** objects (not only pure locals); pure linked objects are still skipped via `is_object_linked_without_override`.
- **Clean**: before removing rig objects, **unparent** scene objects that would be orphaned (keep transform) and **remove Armature modifiers** targeting deleted objects, with info reports.

## [v2.5.0] - 2026-01-28

### Features

- Missing file tools:
  - Finalized Relinker and Linked Library Replacer features.
    - Add “Relink All” button to Relinker

### Fixes

- Missing file UI: fix text field paste + layout/truncation issues; center the detect-missing popup; refine replacement path handling (better dir vs file behavior).
- RNA analysis: expand datablock coverage and refine dependency tracking to reduce false “unused” results.

### Internal

- Maintenance: remove deprecated recovery option; improve ignore rules for hidden dot-directories.

## [v2.4.1] - 2026-01-14

### Fixes

- Fixed RNA analysis crashes when opening new blend files by rebuilding data-block type references dynamically
- Fixed indentation errors that prevented RNA dump from processing most data-blocks
- Fixed compositing nodetree detection by adding scenes as root nodes in dependency graph
- RNA dump JSON file now always generated regardless of debug print settings
- Refactored repetitive snapshotting code into `_safe_snapshot()` helper function

## [v2.4.0] - 2026-01-13

### Features

- **Major Architecture Change: RNA-Based Analysis System**
  - Replaced multi-process worker system with faster, more robust RNA-based dependency analysis
  - All data types now use unified RNA introspection for dependency tracking
  - Eliminated worker processes, job indexing, and subprocess overhead
  - RNA data can be optionally dumped to JSON for debugging
- Improved Clean dialog layout
  - Increased dialog width to 1000px for better visibility
  - Items now display in 4-column grid layout to reduce vertical scrolling

### Fixes

- Fixed node groups used by objects via Geometry Nodes modifiers not being detected as used
- Fixed RigidBodyWorld and other scene-linked data-blocks incorrectly flagged as cleanable
- Fixed area lights and other object data-blocks in scene collections not being marked as used
- Added safety checks to prevent crashes during RNA extraction (recursion limits, data-block validation)
- Fixed RNA extraction handling for objects' modifier node groups

### Performance

- Significantly faster scanning across all categories using RNA analysis
- Single-pass dependency graph building shared across all category scans

## [v2.3.1] - 2026-01-13

### Fixes

- Integrate proper UDIM detection

## [v2.3.0] - 2026-01-06

### Features

- Added "Enable Debug Prints" preference to control debug console output
  - Debug messages now only print when this preference is enabled (default: off)
  - All debug print statements use centralized `config.debug_print()` helper

### Fixes

- Fixed preferences not displaying in Blender 5.0 extensions
  - Preferences now correctly match the full module path (`bl_ext.vscode_development.atomic_data_manager`)
  - Added safe property setter to handle read-only context errors during file loading
- Fixed node groups used only by unused materials/objects not being detected as unused (#5)
  - Node groups now recursively check if parent node groups are unused
  - Fixed compositor node tree detection to use reference comparison instead of name
  - Fixed missing import error in node_group_compositors()
- Made Clean execute deletion synchronous for faster performance
- Fixed callback-initiated scan state not being preserved, causing scans to fail
- Fixed instanced collection usage detection

## [v2.2.0] - 2026-01-05

### Features

- Add loading bars; non-blocking timer-based UI (#10)
  - Operations no longer freeze the UI during scanning
  - Real-time progress updates with cancel support at any time
  - Descriptive status messages showing current operation details
- Unified Smart Select and Clean scanning logic
  - Eliminated code duplication between operations
  - Clean now only scans selected categories (more efficient)
  - Both operations use consistent incremental scanning for images and worlds
- Added manual cache clear operator for testing and debugging

### Performance

- Optimized deep scan functions with caching and fast-path checks
  - Image scanning now uses cached results to avoid redundant scene scans
  - Early exit for clearly unused images using Blender's built-in user count
- Incremental processing for large datasets
  - Images processed in batches (5 per callback) to maintain UI responsiveness
  - Worlds processed one at a time incrementally

### Fixes

- Fixed images used only by unused objects being incorrectly flagged as unused (#5)
- Fixed material detection in brushes and node groups (#6, #7)
- Fixed Clean operator not showing dialog when invoked programmatically (#8)
- Improved material detection in inspection tools (brushes, node groups)

### Internal

- Refactored scanning architecture for maintainability
- Added comprehensive debug output for troubleshooting

## [v2.1.0] - 2025-12-18

### Features

- Added support for detecting unused objects and armatures (#1)
  - Objects not present in any scene collections are now detected as unused
  - Armatures not used by any objects in scenes (including direct use, modifiers, and constraints like "Child Of") are detected as unused
  - Smart Select and Clean operations now support objects and armatures

### Fixes

- Fixed material detection in Geometry Nodes Set Material nodes
  - Materials used in Geometry Nodes' "Set Material" nodes are now correctly detected as used
  - Fixed legacy issue where materials in node groups (e.g., "outline-highlight" in "box-highlight" node group) were incorrectly flagged as unused
  - This was a hangover from Atomic never being developed past Blender 2.93, where Geometry Nodes Set Material nodes use input sockets rather than direct material properties
- Performance optimizations for Smart Select and Clean operations (#3)
  - Removed inefficient threading implementation that was causing poor performance
  - Implemented short-circuiting logic in Smart Select to exit early when unused items are found
  - Fixed UI operators to use cached values instead of recalculating on every draw call
  - Note: Further performance improvements are limited by Blender's Python API being single-threaded and requiring sequential access to `bpy.data` collections, making true parallelization impossible without risking data corruption

### Internal

- Removed incorrect "Remington Creative" copyright notices from newly created files
- Updated repository configuration in manifest

## [v2.0.3] - 2025-12-17

### Fixes

- Fixed missing import error in missing file detection

## [v2.0.2] - 2025-12-17

### Fixes

- Atomic now completely ignores all library-linked and override datablocks across all operations, as originally intended.

## [v2.0.1] - 2025-12-16

### Fixes

- Blender 5.0 compatibility: Fixed `AttributeError` when detecting missing library files (Library objects use `packed_file` singular, Image objects use `packed_files` plural in 5.0)
- Fixed unregistration errors in Blender 4.5 by using safe unregister functions throughout the codebase

## [v2.0.0] - Raincloud's first re-release

### Feature

- Multi-version Blender support (4.2 LTS, 4.5 LTS, and 5.0)
  - Version detection utilities in `utils/version.py`
  - API compatibility layer in `utils/compat.py` for handling version differences

### Fixes

- Blender 5.0 compatibility: Fixed `AttributeError` when accessing scene compositor node tree (changed from `scene.node_tree` to `scene.compositing_node_tree`)
- Collections assigned to `rigidbody_world.collection` are now correctly detected as used

### Internal

- GitHub Actions release workflow
- Integrated `rainys_repo_bootstrap` into `__init__.py` so the Rainy's Extensions repository is registered on add-on enable and the bootstrap guard resets on disable.
- Removed "Support Remington Creative" popup and all related functionality
  - Removed Support popup preferences
