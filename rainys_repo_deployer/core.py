"""Configure Blender's Extensions remote for Rainy's catalog (no auto-run)."""

from __future__ import annotations

from typing import Any

RAINYS_EXTENSIONS_REPO_NAME = "Rainy's Extensions"
RAINYS_EXTENSIONS_REPO_URL = (
    "https://raw.githubusercontent.com/RaincloudTheDragon/rainys-blender-extensions/refs/heads/main/index.json"
)
RAINYS_EXTENSIONS_REPO_MODULE = "rainys_extensions"

# Target field values applied by ensure / compared by repo_status.
_REPO_FIELDS = {
    "name": RAINYS_EXTENSIONS_REPO_NAME,
    "module": RAINYS_EXTENSIONS_REPO_MODULE,
    "use_remote_url": True,
    "remote_url": RAINYS_EXTENSIONS_REPO_URL,
    "use_sync_on_startup": True,
    "use_cache": True,
    "use_access_token": False,
}


def _log(message: str) -> None:
    print(f"RainysRepoDeployer: {message}")


def _get_repositories(prefs) -> Any | None:
    """Return the extension repos collection from preferences, or None."""
    extensions_obj = getattr(prefs, "extensions", None)
    if extensions_obj:
        if hasattr(extensions_obj, "repos"):
            return extensions_obj.repos
        if hasattr(extensions_obj, "repositories"):
            return extensions_obj.repositories

    filepaths = getattr(prefs, "filepaths", None)
    if filepaths:
        return getattr(filepaths, "extension_repos", None)
    return None


def _repo_matches_url(repo) -> bool:
    return getattr(repo, "remote_url", "") == RAINYS_EXTENSIONS_REPO_URL or getattr(
        repo, "url", ""
    ) == RAINYS_EXTENSIONS_REPO_URL


def _find_target_repo(repositories):
    """Find existing Rainy's repo by URL, else by name. Return (repo, matching_url_indices)."""
    matching_indices = [idx for idx, repo in enumerate(repositories) if _repo_matches_url(repo)]
    if matching_indices:
        return repositories[matching_indices[0]], matching_indices

    by_name = next(
        (repo for repo in repositories if getattr(repo, "name", "") == RAINYS_EXTENSIONS_REPO_NAME),
        None,
    )
    return by_name, []


def _field_mismatches(repo) -> list[str]:
    """Return attribute names that exist on repo but do not match desired values."""
    bad: list[str] = []
    for attr, value in _REPO_FIELDS.items():
        if not hasattr(repo, attr):
            continue
        if getattr(repo, attr) != value:
            bad.append(attr)
    return bad


def _extension_platform_enabled(prefs) -> bool:
    experimental = getattr(prefs, "experimental", None)
    if experimental is None or not hasattr(experimental, "use_extension_platform"):
        return True
    return bool(experimental.use_extension_platform)


def repo_status() -> dict[str, Any]:
    """
    Read-only status of the Rainy's Extensions remote in Blender prefs.

    Keys: state ('configured' | 'outdated' | 'missing' | 'unavailable'), label, detail.
    """
    import bpy  # type: ignore

    prefs = getattr(bpy.context, "preferences", None)
    if prefs is None:
        return {
            "state": "unavailable",
            "label": "Preferences unavailable",
            "detail": "Blender preferences are not accessible in this context.",
        }

    repositories = _get_repositories(prefs)
    if repositories is None:
        return {
            "state": "unavailable",
            "label": "Extension repos unavailable",
            "detail": "This Blender build has no extension repository collection.",
        }

    target_repo, _ = _find_target_repo(repositories)
    if target_repo is None:
        return {
            "state": "missing",
            "label": "Not configured",
            "detail": "Rainy's Extensions remote is not in Preferences yet.",
        }

    mismatches = _field_mismatches(target_repo)
    platform_ok = _extension_platform_enabled(prefs)
    if mismatches or not platform_ok:
        parts = []
        if not platform_ok:
            parts.append("extension platform disabled")
        if mismatches:
            parts.append("fields: " + ", ".join(mismatches))
        return {
            "state": "outdated",
            "label": "Needs update",
            "detail": "; ".join(parts),
        }

    return {
        "state": "configured",
        "label": "Configured",
        "detail": RAINYS_EXTENSIONS_REPO_URL,
    }


def deploy(*, force: bool = False, _deferred: bool = False) -> bool:
    """
    Deploy (register/update) the Rainy's Extensions remote in Blender preferences.

    Opt-in only: call from a Deploy operator, never from add-on register().
    Returns True when the repo ends configured (already correct or just written).
    """
    import bpy  # type: ignore

    _log("starting repository verification")

    context_class_name = type(bpy.context).__name__
    if context_class_name == "_RestrictContext":
        if _deferred:
            _log("context still restricted after deferral; aborting repo check")
            return False

        _log("context restricted; scheduling repo check retry")

        def _retry():
            deploy(force=force, _deferred=True)
            return None

        bpy.app.timers.register(_retry, first_interval=0.5)
        return False

    prefs = getattr(bpy.context, "preferences", None)
    if prefs is None:
        _log("no preferences available on context; skipping")
        return False

    preferences_changed = False

    experimental = getattr(prefs, "experimental", None)
    if experimental and hasattr(experimental, "use_extension_platform"):
        if not experimental.use_extension_platform:
            experimental.use_extension_platform = True
            preferences_changed = True
            _log("enabled experimental extension platform")

    repositories = _get_repositories(prefs)
    if repositories is None:
        _log("extension repositories collection missing; skipping")
        return False

    target_repo, matching_indices = _find_target_repo(repositories)

    if matching_indices and len(matching_indices) > 1 and hasattr(repositories, "remove"):
        for dup_idx in reversed(matching_indices[1:]):
            try:
                repositories.remove(dup_idx)
                preferences_changed = True
                _log(f"removed duplicate repository entry at index {dup_idx}")
            except Exception as exc:
                _log(f"could not remove duplicate repository at index {dup_idx}: {exc}")

    if target_repo is None:
        _log("repo missing; creating new entry")
        if hasattr(repositories, "new"):
            target_repo = repositories.new()
        elif hasattr(repositories, "add"):
            target_repo = repositories.add()
        else:
            _log("repository collection does not support creation; aborting")
            return False
        preferences_changed = True
    else:
        _log("repo entry already present; validating fields")

    def _ensure_attr(obj, attr, value) -> bool:
        if hasattr(obj, attr) and getattr(obj, attr) != value:
            setattr(obj, attr, value)
            return True
        if not hasattr(obj, attr):
            _log(f"repository entry missing attribute '{attr}', skipping field")
        return False

    changed = preferences_changed
    for attr, value in _REPO_FIELDS.items():
        changed |= _ensure_attr(target_repo, attr, value)

    if not changed and not force:
        _log("repository already configured; skipping preference save")
        return True

    if hasattr(bpy.ops, "wm") and hasattr(bpy.ops.wm, "save_userpref"):
        try:
            bpy.ops.wm.save_userpref()
            _log("preferences updated and saved")
        except Exception as exc:  # pragma: no cover
            print(f"RainysRepoDeployer: could not save preferences after repo update -> {exc}")
            return False
    else:
        _log("preferences API unavailable; changes not persisted")
        return False

    return True
