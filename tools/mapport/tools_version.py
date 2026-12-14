"""Which copy of the tools made a report.

The zip of the tools carries TOOLS_VERSION.txt (its date and the commit it was made from). Every report's first line
says it, so a run on an old copy shows at once.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def version():
    for p in (os.path.join(HERE, "TOOLS_VERSION.txt"), os.path.join(HERE, "..", "TOOLS_VERSION.txt")):
        try:
            with open(p, encoding="utf-8") as f:
                text = f.read().strip()
            if text:
                return text.splitlines()[0]
        except OSError:
            pass
    return "unknown (no TOOLS_VERSION.txt beside the tools: a copy from the repository, not from the zip)"


def stamp():
    return "tools version: " + version()
