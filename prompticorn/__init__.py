"""prompticorn — prompt library build tool."""

import warnings
from importlib.metadata import PackageNotFoundError, version

from sweet_tea.registry import Registry

try:
    __version__ = version("prompticorn")
except PackageNotFoundError:
    __version__ = "unknown"

# `python -m prompticorn.<module>` imports the package first, and the registry
# scan below imports every module in it, the -m target included. runpy then
# warns that the target is already in sys.modules before it runs it as
# __main__ (PRO-206). Our -m entry points are import-safe and guarded by
# `if __name__ == "__main__"`, so the second import is harmless; silence just
# that runpy message rather than every RuntimeWarning.
warnings.filterwarnings(
    "ignore",
    message=r".*found in sys\.modules after import of package.*",
    category=RuntimeWarning,
    module="runpy",
)

# sweet_tea auto-registers all imported classes
Registry.fill_registry(library="prompticorn")
