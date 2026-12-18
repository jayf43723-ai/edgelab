"""
Fund-Bias-Klassifikation (Spezifikation Abschnitt F/H).

WICHTIG: Diese Datei ist bewusst eine nahezu wortgetreue Übernahme aus
dem Altcode `fund_stats.py::parse_fund_bias` und `::classify_fund_category`
- ausdrücklich NICHT neu interpretiert (siehe Chat: "Die bestehende
fund_stats.py-Zuordnung bitte vorerst übernehmen... Nicht neu
interpretieren"). Nur Typannotationen und Docstrings wurden ergänzt.

Ein Fund-Bias-Rohtext aus der CSV sieht z.B. so aus:
  "se ne bu + cot bu"  ->  se="ne bu", cot="bu"
Daraus wird eine von 11 Farbkategorien abgeleitet.
"""
from __future__ import annotations

from typing import Tuple

FUND_CATEGORIES = [
    "Hellgrün 1",
    "Dunkelgrün 1",
    "Hellgrün 2",
    "Dunkelgrün 2",
    "Rot",
    "Braun",
    "Gelb",
    "Orange",
    "Lila",
    "Blau",
    "Weiß",
]


def parse_fund_bias(fund_bias: str) -> Tuple[str, str]:
    """Zerlegt einen Fund-Bias-Rohtext in SE- und COT-Komponente.

    Beispiele:
        "se ne bu + cot bu" -> ("ne bu", "bu")
        "se ne + cot ne"    -> ("ne", "ne")
        "se bu + cot ne"    -> ("bu", "ne")
    """
    if not fund_bias:
        return ("", "")

    text = str(fund_bias).strip().lower()

    if "+" not in text:
        return ("", "")

    parts = text.split("+", 1)
    se_part = parts[0].strip()
    cot_part = parts[1].strip()

    se = se_part.replace("se", "").strip()
    cot = cot_part.replace("cot", "").strip()

    return (se, cot)


def classify_fund_category(se: str, cot: str) -> str:
    """Ordnet eine SE/COT-Kombination einer von 11 Farbkategorien zu.

    1:1 übernommen aus dem Altcode - siehe Moduldoc.
    """
    se = se.lower().strip()
    cot = cot.lower().strip()

    se_parts = set(se.split())
    cot_parts = set(cot.split())

    se_ne = "ne" in se_parts
    se_bu = "bu" in se_parts
    se_be = "be" in se_parts

    cot_ne = "ne" in cot_parts
    cot_bu = "bu" in cot_parts
    cot_be = "be" in cot_parts

    if se_ne and se_bu and not se_be and cot_be and not cot_ne and not cot_bu:
        return "Hellgrün 1"
    if se_ne and se_be and not se_bu and cot_bu and not cot_ne and not cot_be:
        return "Hellgrün 1"

    if se_bu and not se_ne and not se_be and cot_ne and cot_be and not cot_bu:
        return "Dunkelgrün 1"
    if se_be and not se_ne and not se_bu and cot_ne and cot_bu and not cot_be:
        return "Dunkelgrün 1"

    if se_ne and se_bu and not se_be and cot_ne and not cot_bu and not cot_be:
        return "Hellgrün 2"
    if se_ne and se_be and not se_bu and cot_ne and not cot_bu and not cot_be:
        return "Hellgrün 2"

    if se_ne and not se_bu and not se_be and cot_ne and cot_bu and not cot_be:
        return "Dunkelgrün 2"
    if se_ne and not se_bu and not se_be and cot_ne and cot_be and not cot_bu:
        return "Dunkelgrün 2"

    if se_bu and not se_ne and not se_be and cot_be and not cot_ne and not cot_bu:
        return "Rot"
    if se_be and not se_ne and not se_bu and cot_bu and not cot_ne and not cot_be:
        return "Rot"

    if se_ne and se_be and not se_bu and cot_ne and cot_bu and not cot_be:
        return "Braun"
    if se_ne and se_bu and not se_be and cot_ne and cot_be and not cot_bu:
        return "Braun"

    if se_ne and not se_bu and not se_be and cot_ne and not cot_bu and not cot_be:
        return "Gelb"

    if se_bu and not se_ne and not se_be and cot_ne and not cot_bu and not cot_be:
        return "Orange"
    if se_be and not se_ne and not se_bu and cot_ne and not cot_bu and not cot_be:
        return "Orange"

    if se_ne and not se_bu and not se_be and cot_bu and not cot_ne and not cot_be:
        return "Lila"
    if se_ne and not se_bu and not se_be and cot_be and not cot_ne and not cot_bu:
        return "Lila"

    if se_ne and se_be and not se_bu and cot_ne and cot_be and not cot_bu:
        return "Blau"
    if se_ne and se_bu and not se_be and cot_ne and cot_bu and not cot_be:
        return "Blau"

    return "Weiß"


def classify_fund_bias_raw(fund_bias_raw: str) -> str:
    """Bequemlichkeitsfunktion: Rohtext direkt in Kategorie umwandeln."""
    se, cot = parse_fund_bias(fund_bias_raw)
    return classify_fund_category(se, cot)
