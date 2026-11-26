# NiTu-GA – KI-Berichtsgenerator
# Excel hochladen (#19), in SQLite speichern und Bericht per Chat mit Ollama (#22)

import pandas as pd
import streamlit as st

from datenbank import speichere_excel, zahlen_als_text
from ki import OLLAMA_HOST_NAME, OLLAMA_MODEL, frage_ki

st.set_page_config(page_title="NiTu-GA Berichtsgenerator", page_icon="📊")
st.title("📊 Finanzbericht-Generator")

# 1. Datei hochladen
datei = st.file_uploader("Excel-Datei mit den Monatszahlen hochladen", type=["xlsx"])

if datei is None:
    st.info("Bitte zuerst eine Excel-Datei hochladen.")
    st.stop()

# 2. Datei mit pandas einlesen, bei kaputter Datei Fehlermeldung zeigen
try:
    tabelle = pd.read_excel(datei)
except Exception as fehler:
    st.error(f"Die Datei konnte nicht gelesen werden: {fehler}")
    st.stop()

if tabelle.empty:
    st.warning("Die Datei ist leer. Es wurden keine Zahlen gefunden.")
    st.stop()

# 3. Zahlen in der SQLite-Datenbank speichern und anzeigen
speichere_excel(tabelle, datei.name)
st.success(f"{len(tabelle)} Zeilen aus „{datei.name}“ eingelesen und in der Datenbank gespeichert.")
with st.expander("Eingelesene Zahlen anzeigen"):
    st.dataframe(tabelle)

# 4. Chat mit der KI (Schritt 2, Issue #22)
st.subheader("Auftrag an die KI")
st.caption(f"Modell: {OLLAMA_MODEL} auf {OLLAMA_HOST_NAME}")

# Bisherigen Chatverlauf merken, damit er nach jedem Klick erhalten bleibt
if "verlauf" not in st.session_state:
    st.session_state["verlauf"] = []

for nachricht in st.session_state["verlauf"]:
    st.chat_message(nachricht["role"]).markdown(nachricht["content"])

auftrag = st.chat_input("z. B. Baue mir den Finanzbericht für diesen Monat")

if auftrag:
    st.chat_message("user").markdown(auftrag)
    st.session_state["verlauf"].append({"role": "user", "content": auftrag})

    with st.spinner("Die KI schreibt den Bericht ..."):
        try:
            # Die KI bekommt die Zahlen per SQL-Abfrage aus der Datenbank
            antwort = frage_ki(auftrag, zahlen_als_text(datei.name))
        except Exception as fehler:
            st.error(f"Die KI ist nicht erreichbar. Läuft `ollama serve`? ({fehler})")
            st.stop()

    st.chat_message("assistant").markdown(antwort)
    st.session_state["verlauf"].append({"role": "assistant", "content": antwort})
