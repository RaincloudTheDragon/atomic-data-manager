"""Preferences draw helper and host-unique Deploy operator factory."""

from __future__ import annotations

from typing import Type

from .core import deploy, repo_status


def draw_preferences(layout, *, operator_id: str) -> None:
    """Draw a prefs box with status and a Deploy button for the given operator id."""
    box = layout.box()
    box.label(text="Rainy's Extensions", icon="IMPORT")

    status = repo_status()
    state = status.get("state", "unavailable")
    icon = {
        "configured": "CHECKMARK",
        "outdated": "ERROR",
        "missing": "INFO",
        "unavailable": "ERROR",
    }.get(state, "INFO")

    row = box.row()
    row.label(text=status.get("label", state), icon=icon)
    detail = status.get("detail") or ""
    if detail and state != "configured":
        box.label(text=detail)

    box.operator(operator_id, text="Deploy Rainy's Extensions Repo", icon="IMPORT")


def register(operator_id: str) -> Type:
    """
    Create and register a Deploy operator with a host-unique bl_idname.

    Returns the operator class so the host can pass it to unregister().
    """
    import bpy  # type: ignore
    from bpy.types import Operator  # type: ignore

    class RAINYS_OT_deploy_extensions_repo(Operator):
        """Add or update Rainy's Extensions remote in Blender preferences."""

        bl_idname = operator_id
        bl_label = "Deploy Rainy's Extensions Repo"
        bl_description = (
            "Register Rainy's Extensions catalog URL in Preferences "
            "(extension repositories) so updates can sync"
        )
        bl_options = {"REGISTER"}

        def execute(self, context):
            ok = deploy(force=True)
            status = repo_status()
            if ok and status.get("state") == "configured":
                self.report({"INFO"}, "Rainy's Extensions repository configured")
                return {"FINISHED"}
            self.report(
                {"WARNING"},
                status.get("detail") or status.get("label") or "Could not configure repository",
            )
            return {"CANCELLED"}

    # Unique class name per host so multiple Rainy addons can register without clobbering.
    safe = operator_id.replace(".", "_").replace("-", "_")
    RAINYS_OT_deploy_extensions_repo.__name__ = f"RAINYS_OT_deploy_{safe}"

    bpy.utils.register_class(RAINYS_OT_deploy_extensions_repo)
    return RAINYS_OT_deploy_extensions_repo


def unregister(op_cls: Type | None) -> None:
    """Unregister a Deploy operator previously returned by register()."""
    if op_cls is None:
        return
    import bpy  # type: ignore

    try:
        bpy.utils.unregister_class(op_cls)
    except RuntimeError:
        pass
