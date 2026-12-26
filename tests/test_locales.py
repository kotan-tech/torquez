"""Every locale file covers the knowledge base and keeps the format placeholders of the English strings."""
import importlib
import string

import pytest

from torquez.ui import i18n
from torquez.ui.knowledge import K

OTHERS = [code for code in i18n.LANGS if code not in ("tr", "en")]


def _fields(s: str) -> list:
    return sorted(f for _, f, _, _ in string.Formatter().parse(s) if f is not None)


@pytest.mark.parametrize("code", OTHERS)
def test_locale_complete(code):
    mod = importlib.import_module(f"torquez.ui.locales.{code}")
    missing = sorted(set(K) - set(mod.K))
    assert not missing, f"{code}: knowledge entries missing: {missing}"
    extra = sorted(set(mod.K) - set(K))
    assert not extra, f"{code}: unknown knowledge ids: {extra}"
    for pid, entry in mod.K.items():
        assert len(entry) == 3 and all(entry), f"{code}/{pid}"
    unknown = sorted(k for k in mod.S if k not in i18n.S)
    assert not unknown, f"{code}: unknown string keys: {unknown}"
    for key, text in mod.S.items():
        assert _fields(text) == _fields(i18n.S[key][1]), f"{code}/{key}: placeholders differ"
        if "&" in i18n.S[key][1] and key.startswith("m."):
            assert "&" in text, f"{code}/{key}: menu mnemonic missing"
    assert len(mod.S) >= 0.85 * len(i18n.S), f"{code}: only {len(mod.S)} of {len(i18n.S)} strings"


def test_rtl_languages():
    assert i18n.RTL <= set(i18n.LANGS)
