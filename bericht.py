# Baut den Bericht aus der Vorlage (siehe ADR-001 und ADR-002):
# Der Code setzt die Zahlen aus der Datenbank ein, die KI liefert nur den Text.
#
# Platzhalter in der Vorlage:
#   {{Umsatz (€)}}           Wert aus der Spalte "Umsatz (€)" im gewählten Monat
#   {{Vormonat: Umsatz (€)}} derselbe Wert aus der Zeile darüber
#   {{TEXT}}                 Text der KI
#   {{MONAT}}                gewählter Monat (erste Spalte der Excel)
#   {{KACHELN}}, {{TABELLE}} alle Werte als Kacheln oder Tabelle
#   {{RING: A / B}}          Anteil A von B in Prozent
#   {{VERLAUF: A, B, C}}     Liniendiagramm mit bis zu drei Spalten

import html
import re

import grafik
from datenbank import lade_zahlen, monate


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

        # Bausteine für die Dashboard-Vorlage
        if name == "MONAT":
            return html.escape(monate(dateiname)[zeile])
        if name == "KACHELN":
            return grafik.kacheln(werte, zeile)
        if name == "TABELLE":
            return grafik.tabelle(werte, zeile)
        if name.startswith("RING:") and " / " in name:
            oben, unten = name[len("RING:"):].split(" / ", 1)
            return grafik.ring(werte, zeile, oben.strip(), unten.strip())
        if name.startswith("VERLAUF:"):
            spalten = [s.strip() for s in name[len("VERLAUF:"):].split(",")]
            return grafik.verlauf(werte, zeile, spalten)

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
