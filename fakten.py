# Die Zusammenfassung mit festen Zahlen (#25):
# Der Code schreibt die Sätze mit allen Zahlen, die KI darf sie nur umformulieren.
# Danach prüfen wir, ob die KI eine Zahl verändert oder erfunden hat.

import re

from grafik import als_zahl, deutsch, euro_spalten


def fakten_saetze(werte, zeile, monat):
    """Schreibt zu jeder Euro-Spalte einen Satz, z. B.
    'Umsatz: 131.400 €, das sind 3,6 % mehr als im Vormonat (126.800 €).'"""
    saetze = [f"Bericht für {monat}."]
    for spalte in euro_spalten(werte):
        name = spalte.replace("(€)", "").strip()
        jetzt = als_zahl(werte.get((zeile, spalte)))
        vorher = als_zahl(werte.get((zeile - 1, spalte)))
        if jetzt is None:
            saetze.append(f"{name}: Der Wert FEHLT in der Excel.")
        elif not vorher:
            saetze.append(f"{name}: {deutsch(jetzt)} €.")
        elif jetzt == vorher:
            saetze.append(f"{name}: {deutsch(jetzt)} €, genauso viel wie im Vormonat.")
        else:
            prozent = abs(jetzt - vorher) / abs(vorher) * 100
            richtung = "mehr" if jetzt > vorher else "weniger"
            saetze.append(
                f"{name}: {deutsch(jetzt)} €, das sind {deutsch(prozent, 1)} % {richtung} "
                f"als im Vormonat ({deutsch(vorher)} €)."
            )
    return "\n".join(saetze)


def zahlen_in(text):
    """Alle Zahlen im Text, einheitlich geschrieben: '131.400' und '131400' werden beide zu '131400'.
    Das Minus zählt mit, damit aus einem Verlust von -12.430 € kein Gewinn von 12.430 € wird."""
    return {treffer.replace(".", "") for treffer in re.findall(r"-?\d[\d.]*(?:,\d+)?", text)}


def fremde_zahlen(ki_text, fakten):
    """Zahlen, die die KI geschrieben hat, die aber nicht in den Fakten stehen."""
    return sorted(zahlen_in(ki_text) - zahlen_in(fakten))


def pruefe_ki_text(ki_text, fakten):
    """Gibt eine Liste mit Problemen zurück. Leere Liste heißt: Der Text darf in den Bericht."""
    probleme = []
    fremde = fremde_zahlen(ki_text, fakten)
    if fremde:
        probleme.append("Zahlen, die nicht in den Daten stehen: " + ", ".join(fremde))
    if "FEHLT" in fakten and "fehlt" not in ki_text.lower():
        probleme.append("Der Text verschweigt, dass Werte fehlen.")
    if "**" in ki_text or re.search(r"^\s*[*-] ", ki_text, re.M):
        probleme.append("Der Text ist eine Liste statt Fließtext.")

    # Jede Zahl muss im selben Satz stehen wie ihr Name, z. B. 47.600 € zusammen mit "Materialkosten".
    # So fällt auf, wenn die KI Werte verwechselt.
    zeilen = fakten.splitlines()[1:]
    for satz in re.split(r"(?<=[.!?])\s+|\n+", ki_text):
        for zahl in zahlen_in(satz):
            namen = [z.split(":")[0] for z in zeilen if zahl in zahlen_in(z)]
            if namen and not any(name.lower() in satz.lower() for name in namen):
                probleme.append(f"Die Zahl {zahl} steht beim falschen Namen.")
    return list(dict.fromkeys(probleme))  # doppelte Meldungen nur einmal
