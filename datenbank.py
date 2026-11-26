# Eigener Speicher für die Zahlen: eine SQLite-Datenbank (Datei nitu.db)
# SQLite ist in Python eingebaut, es muss nichts installiert werden.
#
# Jede Zahl aus der Excel bekommt eine eigene Zeile in der Tabelle "zahlen":
#   quelle_datei | zeile | spalte          | wert
#   oktober.xlsx |   5   | Umsatz (€)      | 131400
# So passt jede Excel hinein, egal welche Spalten sie hat,
# und wir wissen zu jeder Zahl, woher sie kommt.

import sqlite3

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
    return db


def speichere_excel(tabelle, dateiname):
    """Schreibt alle Werte der Excel-Tabelle in die Datenbank."""
    with verbinden() as db:
        # Alte Werte derselben Datei löschen, damit nichts doppelt drin steht
        db.execute("DELETE FROM zahlen WHERE quelle_datei = ?", (dateiname,))
        for index, reihe in tabelle.iterrows():
            excel_zeile = index + 2  # Zeile 1 in Excel ist die Überschrift
            for spalte, wert in reihe.items():
                if str(wert) == "nan":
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
            "SELECT zeile, spalte, wert FROM zahlen WHERE quelle_datei = ? ORDER BY zeile",
            (dateiname,),
        ).fetchall()


def zahlen_als_text(dateiname):
    """Macht aus den Datenbank-Zeilen einen Text für die KI, mit Quelle zu jedem Wert."""
    zeilen = []
    for zeile, spalte, wert in lade_zahlen(dateiname):
        zeilen.append(f"[{dateiname}, Zeile {zeile}] {spalte}: {wert if wert is not None else 'FEHLT'}")
    return "\n".join(zeilen)
