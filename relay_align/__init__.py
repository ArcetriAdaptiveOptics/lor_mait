"""Compatibility package: the relay_align code moved to `lor_mait` on 4 Dec 2026.

Every old import path keeps working and returns the *same module object* as the new path (so module state,
monkeypatching and exception classes are shared), and `python -m relay_align.lab.<tool>` still runs the tool:

    relay_align.zmodel | observables | sensitivity | montecarlo -> lor_mait.model.<name>
    relay_align.lab.analysis | darks | shutter_panel | guiutil | ksc101 | vimba_camera | credentials -> lor_mait.common.<name>
    relay_align.lab.<anything else> (incl. vendor.*)              -> lor_mait.las.<name>

New code should import lor_mait directly.
"""
from __future__ import annotations

import importlib
import importlib.abc
import importlib.util
import sys

COMMON = {"analysis", "darks", "shutter_panel", "guiutil", "ksc101", "vimba_camera", "credentials"}
MODEL = {"zmodel", "observables", "sensitivity", "montecarlo"}
_REAL = {"relay_align", "relay_align.lab"}          # these two are real (this file and lab/__init__.py)


def new_name(old: str) -> str | None:
    """New dotted name of a relay_align module, None if it has no counterpart."""
    p = old.split(".")
    if p[0] != "relay_align" or old in _REAL:
        return None
    if len(p) == 2 and p[1] in MODEL:
        return f"lor_mait.model.{p[1]}"
    if len(p) >= 3 and p[1] == "lab":
        return ("lor_mait.common." if p[2] in COMMON else "lor_mait.las.") + ".".join(p[2:])
    return None


class _AliasLoader(importlib.abc.Loader):
    def __init__(self, target: str, target_spec):
        self.target, self.target_spec = target, target_spec

    def create_module(self, spec):
        return importlib.import_module(self.target)   # the real module: same object under both names

    def exec_module(self, module):
        pass                                          # already executed under its new name

    def get_code(self, fullname):                     # used by `python -m relay_align.lab.<tool>`
        return self.target_spec.loader.get_code(self.target)

    def is_package(self, fullname):
        return self.target_spec.submodule_search_locations is not None


class _AliasFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        new = new_name(fullname)
        if new is None:
            return None
        tspec = importlib.util.find_spec(new)
        if tspec is None:
            return None
        spec = importlib.util.spec_from_loader(fullname, _AliasLoader(new, tspec), origin=tspec.origin,
                                               is_package=tspec.submodule_search_locations is not None)
        spec.has_location = tspec.has_location
        if tspec.submodule_search_locations is not None:
            spec.submodule_search_locations = list(tspec.submodule_search_locations)
        return spec


if not any(isinstance(f, _AliasFinder) for f in sys.meta_path):
    sys.meta_path.insert(0, _AliasFinder())


def __getattr__(name):                                 # `import relay_align; relay_align.sensitivity`
    if name in MODEL:
        return importlib.import_module(f"relay_align.{name}")
    raise AttributeError(name)
