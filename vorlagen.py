# Berichtsvorlagen (HTML) in der SQLite-Datenbank speichern und auswählen (#17, #18)

from datenbank import verbinden


def verbinden_vorlagen():
    db = verbinden()
    db.execute("CREATE TABLE IF NOT EXISTS vorlagen (name TEXT PRIMARY KEY, html TEXT)")
    return db


def speichere_vorlage(name, html):
    """Speichert eine Vorlage. Gibt es den Namen schon, wird die alte Vorlage ersetzt."""
    with verbinden_vorlagen() as db:
        db.execute("INSERT OR REPLACE INTO vorlagen (name, html) VALUES (?, ?)", (name, html))


def vorlagen_namen():
    with verbinden_vorlagen() as db:
        return [reihe[0] for reihe in db.execute("SELECT name FROM vorlagen ORDER BY name")]


def lade_vorlage(name):
    with verbinden_vorlagen() as db:
        return db.execute("SELECT html FROM vorlagen WHERE name = ?", (name,)).fetchone()[0]
