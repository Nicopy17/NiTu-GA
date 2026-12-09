# Verbindung zur lokalen KI (Ollama)
# Adresse und Modell lassen sich über Umgebungsvariablen ändern,
# z. B. für den Jetson: OLLAMA_HOST_NAME=192.168.1.50

import os

import requests

OLLAMA_HOST_NAME = os.environ.get("OLLAMA_HOST_NAME", "localhost")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:1b")
OLLAMA_URL = f"http://{OLLAMA_HOST_NAME}:11434/api/chat"

SYSTEM_PROMPT = """Du bist ein Assistent, der monatliche Finanzberichte für einen Geschäftsführer schreibt.
Antworte immer auf Deutsch.
Benutze NUR Zahlen aus der Tabelle unten. Erfinde niemals Zahlen.
Wenn eine Zahl fehlt, schreibe "FEHLT" statt einer Zahl.
Schreibe Zahlen ohne Tausenderpunkt, z. B. 131400 statt 131.400.

Monatszahlen aus der Datenbank (in eckigen Klammern steht die Quelle):
{tabelle}
"""


TEXT_PROMPT = """Du schreibst die Zusammenfassung eines monatlichen Finanzberichts für einen Geschäftsführer.
Antworte auf Deutsch mit 2 bis 4 Sätzen Fließtext, ohne Tabelle und ohne Aufzählung.
Benutze nur die Fakten unten. Übernimm jede Zahl genau so, wie sie dasteht, mit Punkt, Komma und Einheit.
Rechne nichts aus und erfinde keine Zahlen. Wenn ein Wert FEHLT, schreibe, dass er fehlt.

Fakten:
{fakten}
"""


def frage_ki_text(auftrag, fakten):
    """Lässt die KI nur die vom Code geschriebenen Fakten umformulieren (#25)."""
    return sende([
        {"role": "system", "content": TEXT_PROMPT.format(fakten=fakten)},
        {"role": "user", "content": auftrag},
    ])


def frage_ki(auftrag, tabelle_als_text):
    """Schickt den Auftrag und die Tabelle an Ollama und gibt die Antwort als Text zurück."""
    return sende([
        {"role": "system", "content": SYSTEM_PROMPT.format(tabelle=tabelle_als_text)},
        {"role": "user", "content": auftrag},
    ])


def sende(nachrichten):
    """Schickt die Nachrichten an Ollama und gibt die Antwort als Text zurück."""
    antwort = requests.post(
        OLLAMA_URL,
        json={"model": OLLAMA_MODEL, "messages": nachrichten, "stream": False},
        timeout=300,  # kleines Modell auf alter CPU braucht etwas Zeit
    )
    antwort.raise_for_status()
    return antwort.json()["message"]["content"]
