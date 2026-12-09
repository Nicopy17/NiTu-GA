# Prüft den Bericht der KI gegen die Datenbank (Issues #23 und #24)
# - fehlende Werte: leere Zellen in der Excel finden
# - Quellen: zu jeder Zahl im Bericht die Excel-Zeile und Spalte suchen

import re

from datenbank import verbinden


def fehlende_werte(dateiname):
    """Alle leeren Zellen einer Datei, per SQL aus der Datenbank."""
    with verbinden() as db:
        return db.execute(
            "SELECT zeile, spalte FROM zahlen WHERE quelle_datei = ? AND wert IS NULL",
            (dateiname,),
        ).fetchall()


def zahlen_im_text(text):
    """Findet Zahlen wie 131400, 131.400 oder 131.400,00 im Text und macht daraus 131400."""
    gefunden = []
    for treffer in re.findall(r"\d[\d.,]*\d|\d", text):
        zahl = treffer.split(",")[0].replace(".", "")  # Komma-Nachkommastellen und Tausenderpunkte weg
        if len(zahl) < 4 or 1900 <= int(zahl) <= 2100:
            continue  # kleine Zahlen und Jahreszahlen ignorieren wir
        if zahl not in gefunden:
            gefunden.append(zahl)
    return gefunden


def quellen_zum_bericht(bericht, dateiname):
    """Sucht jede Zahl aus dem Bericht in der Datenbank.
    Gibt eine Liste zurück: (Zahl, Quelle) – Quelle ist None, wenn die Zahl nicht in den Daten steht."""
    ergebnis = []
    with verbinden() as db:
        for zahl in zahlen_im_text(bericht):
            treffer = db.execute(
                "SELECT zeile, spalte FROM zahlen WHERE quelle_datei = ? AND wert = ?",
                (dateiname, zahl),
            ).fetchone()
            if treffer:
                ergebnis.append((zahl, f"{dateiname}, Zeile {treffer[0]}, Spalte „{treffer[1]}“"))
            else:
                ergebnis.append((zahl, None))
    return ergebnis
