import sys

# The code uses features that arrived in Python 3.10. Stop with a clear message on
# anything older, before a confusing error appears somewhere else.
if sys.version_info < (3, 10):
    raise SystemExit(
        f"This project needs Python 3.10 or newer, and this is Python "
        f"{sys.version_info.major}.{sys.version_info.minor}. Install a newer Python, delete the "
        ".venv folder, then create it again with the new one. See docs/SETUP.md."
    )
