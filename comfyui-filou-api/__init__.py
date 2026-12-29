# SPDX-License-Identifier: MIT
"""ComfyUI-Filou — Official ComfyUI Custom Node Pack for Filou.dev.

Access 35 Photo (1K-8K), Editable Vector (.SVG), 2K Archival Restoration, and
4K Video AI models inside ComfyUI using a single prepaid EUR key (or the free
€0 developer sandbox key) from https://filou.dev.
"""

from __future__ import annotations

__version__ = "2.2.0"

try:
    from .nodes import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS
except ImportError:
    from nodes import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS

__all__ = [
    "NODE_CLASS_MAPPINGS",
    "NODE_DISPLAY_NAME_MAPPINGS",
    "__version__",
]
