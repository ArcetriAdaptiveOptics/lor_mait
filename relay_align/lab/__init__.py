"""Compatibility package relay_align.lab (see relay_align/__init__.py): `from relay_align.lab import darks` etc."""
import importlib


def __getattr__(name):
    if name.startswith("__"):
        raise AttributeError(name)
    try:
        return importlib.import_module(f"relay_align.lab.{name}")
    except ModuleNotFoundError as e:
        raise AttributeError(name) from e
