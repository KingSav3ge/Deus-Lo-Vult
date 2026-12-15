"""""" # start delvewheel patch
def _delvewheel_patch_1_13_0():
    import os
    if os.path.isdir(libs_dir := os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, '.'))):
        os.add_dll_directory(libs_dir)


_delvewheel_patch_1_13_0()
del _delvewheel_patch_1_13_0
# end delvewheel patch

from _squirrel import (
    __version__,
    __author__,
    get_static_vm,
    StaticVM,
    SQUIRREL_VERSION,
    SQVM,
    compile,
    compile_bb
)
from _squirrel.types import *  # noqa: F401, F403


__all__ = [
    "__version__",
    "__author__",
    "get_static_vm",
    "StaticVM",
    "SQVM",
    "compile",
    "compile_bb",
    "SQUIRREL_VERSION",
]
