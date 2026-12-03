# Baut den Bericht aus der Vorlage (siehe ADR-001 und ADR-002):
# Der Code setzt die Zahlen aus der Datenbank ein, die KI liefert nur den Text.
#
# Platzhalter in der Vorlage:
#   {{Umsatz (€)}}           Wert aus der Spalte "Umsatz (€)" im gewählten Monat
#   {{Vormonat: Umsatz (€)}} derselbe Wert aus der Zeile darüber
#   {{TEXT}}                 Text der KI

import html
import re

from datenbank import lade_zahlen


def formatiere(spalte, wert):
    """Macht aus 131400 in Euro-Spalten 131.400 (deutsche Schreibweise)."""
    if "€" not in spalte:
        return wert
    try:
        zahl = float(wert)
    except ValueError:
        return wert
    text = f"{zahl:,.0f}" if zahl.is_integer() else f"{zahl:,.2f}"
    return text.replace(",", "#").replace(".", ",").replace("#", ".")


def baue_bericht(vorlage, dateiname, zeile, ki_text):
    """Ersetzt alle Platzhalter. Was es in den Daten nicht gibt, wird als FEHLT markiert."""
    werte = {(z, spalte): wert for z, spalte, wert in lade_zahlen(dateiname)}

    def ersetze(treffer):
        name = html.unescape(treffer.group(1)).strip()
        if name == "TEXT":
            return html.escape(ki_text).replace("\n", "<br>")

        quell_zeile = zeile
        if name.startswith("Vormonat:"):
            name = name[len("Vormonat:"):].strip()
            quell_zeile = zeile - 1

        wert = werte.get((quell_zeile, name))
        if wert is None:
            return "<mark>FEHLT</mark>"
        quelle = html.escape(f"{dateiname}, Zeile {quell_zeile}, Spalte {name}", quote=True)
        return f'<span title="{quelle}">{html.escape(formatiere(name, wert))}</span>'

    return re.sub(r"\{\{(.+?)\}\}", ersetze, vorlage)


def markiere_entwurf(bericht):
    """Setzt einen Hinweis ganz oben in den Bericht, solange er nicht freigegeben ist (#26)."""
    hinweis = (
        '<p style="margin:0 0 24px;padding:12px;background:#fff3cd;color:#5c4400;'
        'font-weight:bold;text-align:center">ENTWURF, noch nicht freigegeben</p>'
    )
    neu, anzahl = re.subn(r"(<body[^>]*>)", lambda t: t.group(1) + hinweis, bericht, count=1, flags=re.I)
    return neu if anzahl else hinweis + bericht
