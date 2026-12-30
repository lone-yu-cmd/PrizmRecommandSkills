"""Select a small design brief from the local reference library. No model or network."""
import argparse
import re
import sys
from pathlib import Path

REF = Path(__file__).resolve().parents[1] / "references"
MODES = {
    "design": ("information", "logic", "brand"),
    "critique": ("visual", "information", "interaction", "trust"),
    "visual": ("visual", "color", "type", "space", "brand"),
    "interaction": ("interaction", "motion", "logic", "detail"),
    "polish": ("space", "type", "detail", "motion"),
    "compare": ("visual", "logic", "interaction"),
    "learn": ("information", "platform"),
    "benchmark": ("logic", "interaction", "brand"),
    "calibrate": ("brand", "trust"),
}
CONTEXTS = {
    "workspace": ("space", "information", "platform"),
    "operations": ("information", "trust"),
    "form": ("detail", "trust"),
    "mobile": ("platform", "interaction"),
    "conversation": ("logic", "trust"),
    "general": (),
}


def sections(name):
    chunks = re.split(r"^## ", (REF / name).read_text(encoding="utf-8"), flags=re.M)[1:]
    return {c.split()[0]: "## " + c.strip() for c in chunks}


def select(mode, context):
    items = sections("lenses.md")
    keys = dict.fromkeys((*MODES[mode], *CONTEXTS[context]))
    ref = "learning.md" if mode in ("learn", "benchmark", "calibrate") else "decisions.md"
    return "\n\n".join([sections("contexts.md")[context], *(items[k] for k in keys),
                         (REF / ref).read_text(encoding="utf-8").strip()])


def _configure_utf8_stdio():
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


if __name__ == "__main__":
    _configure_utf8_stdio()
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--mode", choices=MODES, default="critique")
    cli.add_argument("--context", choices=CONTEXTS, default="general")
    args = cli.parse_args()
    print(select(args.mode, args.context))
