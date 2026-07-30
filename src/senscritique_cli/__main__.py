"""Entry point for ``python -m senscritique_cli``.

The installed console scripts are ``senscritique`` and ``sc``.
"""

from __future__ import annotations

from .app import main

if __name__ == "__main__":
    main()
