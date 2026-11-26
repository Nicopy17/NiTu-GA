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


def frage_ki(auftrag, tabelle_als_text):
    """Schickt den Auftrag und die Tabelle an Ollama und gibt die Antwort als Text zurück."""
    nachrichten = [
        {"role": "system", "content": SYSTEM_PROMPT.format(tabelle=tabelle_als_text)},
        {"role": "user", "content": auftrag},
    ]
    antwort = requests.post(
        OLLAMA_URL,
        json={"model": OLLAMA_MODEL, "messages": nachrichten, "stream": False},
        timeout=300,  # kleines Modell auf alter CPU braucht etwas Zeit
    )
    antwort.raise_for_status()
    return antwort.json()["message"]["content"]
