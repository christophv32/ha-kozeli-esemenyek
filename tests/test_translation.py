"""The card translates the fixed Hungarian phrases of the parser, so it has to know all of them."""
import importlib.util
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).parents[1]
COMPONENT = ROOT / "custom_components" / "kozeli_esemenyek"
_spec = importlib.util.spec_from_file_location("kozeli_parser_t", COMPONENT / "parser.py")
parser = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(parser)

CARD = (COMPONENT / "frontend" / "kozeli-esemenyek-card.js").read_text(encoding="utf-8")


def test_every_phrase_has_an_english_version():
    table = CARD[CARD.index("const PHRASES"):]
    known = set(re.findall(r'^\s*"([^"]+)": "', table[:table.index("}));")], re.M))
    texts = [t for d in (parser.TIPUS, parser.MASODLAGOS, parser.WORK_TYPES, parser.WORK_DETAILS) for t in d.values()]
    assert [t for t in texts if t.lower() not in known] == []


def test_version():
    """The browsers load the new card only if the version changes."""
    const = (COMPONENT / "const.py").read_text(encoding="utf-8")
    version = json.loads((COMPONENT / "manifest.json").read_text(encoding="utf-8"))["version"]
    assert f'VERSION = "{version}"' in const
