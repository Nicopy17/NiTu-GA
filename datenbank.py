# Eigener Speicher für die Zahlen: eine SQLite-Datenbank (Datei nitu.db)
# SQLite ist in Python eingebaut, es muss nichts installiert werden.
#
# Jede Zahl aus der Excel bekommt eine eigene Zeile in der Tabelle "zahlen":
#   quelle_datei | zeile | spalte          | wert
#   oktober.xlsx |   5   | Umsatz (€)      | 131400
# So passt jede Excel hinein, egal welche Spalten sie hat,
# und wir wissen zu jeder Zahl, woher sie kommt.

import sqlite3

import pandas as pd

DB_DATEI = "nitu.db"


def verbinden():
    db = sqlite3.connect(DB_DATEI)
    db.execute(
        """CREATE TABLE IF NOT EXISTS zahlen (
               quelle_datei TEXT,
               zeile        INTEGER,
               spalte       TEXT,
               wert         TEXT
           )"""
    )
    # Merkt sich, wann eine Datei hochgeladen wurde (für das Löschen nach 24 Stunden)
    db.execute("CREATE TABLE IF NOT EXISTS uploads (quelle_datei TEXT PRIMARY KEY, hochgeladen_am TEXT)")
    db.execute("PRAGMA secure_delete = ON")  # gelöschte Werte auch in der Datei überschreiben
    return db


def loesche_alte_daten():
    """Löscht alle Zahlen, deren Upload länger als 24 Stunden her ist (#28)."""
    with verbinden() as db:
        db.execute("DELETE FROM uploads WHERE hochgeladen_am <= datetime('now', '-24 hours')")
        db.execute("DELETE FROM zahlen WHERE quelle_datei NOT IN (SELECT quelle_datei FROM uploads)")


def speichere_excel(tabelle, dateiname):
    """Schreibt alle Werte der Excel-Tabelle in die Datenbank."""
    with verbinden() as db:
        db.execute("INSERT OR IGNORE INTO uploads VALUES (?, datetime('now'))", (dateiname,))
        # Alte Werte derselben Datei löschen, damit nichts doppelt drin steht
        db.execute("DELETE FROM zahlen WHERE quelle_datei = ?", (dateiname,))
        for index, reihe in tabelle.iterrows():
            excel_zeile = index + 2  # Zeile 1 in Excel ist die Überschrift
            for spalte, wert in reihe.items():
                if pd.isna(wert):
                    wert = None  # leere Zelle -> NULL
                elif isinstance(wert, float) and wert.is_integer():
                    wert = str(int(wert))  # 51200.0 -> 51200
                else:
                    wert = str(wert)
                db.execute(
                    "INSERT INTO zahlen (quelle_datei, zeile, spalte, wert) VALUES (?, ?, ?, ?)",
                    (dateiname, excel_zeile, spalte, wert),
                )


def lade_zahlen(dateiname):
    """Holt alle Werte einer Datei per SQL-Abfrage aus der Datenbank."""
    with verbinden() as db:
        return db.execute(
            "SELECT zeile, spalte, wert FROM zahlen WHERE quelle_datei = ? ORDER BY zeile, rowid",
            (dateiname,),
        ).fetchall()


def monate(dateiname):
    """Gibt zu jeder Excel-Zeile den Wert der ersten Spalte zurück, z. B. {5: "Oktober 2026"}."""
    ergebnis = {}
    for zeile, spalte, wert in lade_zahlen(dateiname):
        ergebnis.setdefault(zeile, wert or f"Zeile {zeile}")
    return ergebnis


def zahlen_als_text(dateiname, nur_zeilen):
    """Macht aus den gewählten Excel-Zeilen einen Text für die KI, mit Quelle zu jedem Wert."""
    zeilen = []
    for zeile, spalte, wert in lade_zahlen(dateiname):
        if zeile not in nur_zeilen:
            continue
        zeilen.append(f"[{dateiname}, Zeile {zeile}] {spalte}: {wert if wert is not None else 'FEHLT'}")
    return "\n".join(zeilen)
