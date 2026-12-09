# NiTu-GA – KI-Berichtsgenerator
# Excel hochladen (#19), in SQLite speichern, Bericht per Chat mit Ollama (#22),
# Quellen zu jeder Zahl (#23), fehlende Werte melden (#24), Vorlagen (#17, #18),
# Freigabe (#26), HTML-Export (#27), Löschen nach 24 Stunden (#28) und Text mit festen Zahlen (#25)

from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from bericht import baue_bericht, markiere_entwurf
from datenbank import lade_zahlen, loesche_alte_daten, monate, speichere_excel, zahlen_als_text
from pruefung import fehlende_werte, quellen_zum_bericht
from fakten import fakten_saetze, pruefe_ki_text
from ki import OLLAMA_HOST_NAME, OLLAMA_MODEL, frage_ki, frage_ki_text
from vorlagen import lade_vorlage, speichere_vorlage, vorlagen_namen

st.set_page_config(page_title="NiTu-GA Berichtsgenerator", page_icon="📊", layout="wide")
st.title("📊 Finanzbericht-Generator")

loesche_alte_daten()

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

# Fehlende Werte sofort melden (Issue #24)
for zeile, spalte in fehlende_werte(datei.name):
    st.warning(f"Fehlender Wert: „{spalte}“ in Zeile {zeile} ist leer. Bitte in der Excel nachtragen.")


def zeige_pruefung(bericht):
    """Zeigt unter dem Bericht, woher jede Zahl kommt (Issue #23)."""
    with st.expander("Quellen der Zahlen prüfen"):
        quellen = quellen_zum_bericht(bericht, datei.name)
        if not quellen:
            st.write("Im Bericht wurden keine Zahlen gefunden.")
        for zahl, quelle in quellen:
            if quelle:
                st.write(f"✅ {zahl} → {quelle}")
            else:
                st.write(f"⚠️ {zahl} → steht nicht in den Daten (berechnet oder erfunden?), bitte prüfen")


# 4. Vorlage speichern und auswählen, Monat wählen (Issues #17 und #18)
st.subheader("Vorlage und Monat")
# Die Dashboard-Vorlage ist immer da und als Standard ausgewählt
STANDARD_VORLAGE = "vorlage_dashboard.html"
speichere_vorlage(STANDARD_VORLAGE, (Path(__file__).parent / "beispieldaten" / STANDARD_VORLAGE).read_text("utf-8"))

neue_vorlage = st.file_uploader("Neue HTML-Vorlage speichern", type=["html"])
if neue_vorlage is not None:
    try:
        speichere_vorlage(neue_vorlage.name, neue_vorlage.getvalue().decode("utf-8"))
    except UnicodeDecodeError:
        st.error("Die Vorlage konnte nicht gelesen werden. Bitte als UTF-8 speichern und neu hochladen.")

namen = vorlagen_namen()
vorlage_name = st.selectbox("Vorlage", namen, index=namen.index(STANDARD_VORLAGE))
monatsliste = monate(datei.name)
zeile = st.selectbox(
    "Monat", list(monatsliste), index=len(monatsliste) - 1, format_func=lambda z: monatsliste[z]
)

# 5. Chat mit der KI (Issue #22)
st.subheader("Auftrag an die KI")
st.caption(f"Modell: {OLLAMA_MODEL} auf {OLLAMA_HOST_NAME}")

# Bisherigen Chatverlauf merken, damit er nach jedem Klick erhalten bleibt
if "verlauf" not in st.session_state:
    st.session_state["verlauf"] = []

for nachricht in st.session_state["verlauf"]:
    st.chat_message(nachricht["role"]).markdown(nachricht["content"])
    if nachricht["role"] == "assistant":
        zeige_pruefung(nachricht["content"])

auftrag = st.chat_input("z. B. Baue mir den Finanzbericht für diesen Monat")

if auftrag:
    st.chat_message("user").markdown(auftrag)
    st.session_state["verlauf"].append({"role": "user", "content": auftrag})

    with st.spinner("Die KI schreibt den Bericht ..."):
        try:
            # Die KI bekommt die Zahlen per SQL-Abfrage aus der Datenbank
            if vorlage_name:
                # Der Code schreibt die Sätze mit den Zahlen, die KI formuliert sie nur um (#25)
                werte = {(z, spalte): wert for z, spalte, wert in lade_zahlen(datei.name)}
                fakten = fakten_saetze(werte, zeile, monatsliste[zeile])
                antwort = frage_ki_text(auftrag, fakten)
            else:
                antwort = frage_ki(auftrag, zahlen_als_text(datei.name, list(monatsliste)))
        except Exception as fehler:
            st.error(f"Die KI ist nicht erreichbar. Läuft `ollama serve`? ({fehler})")
            st.stop()

    bericht_text = antwort
    if vorlage_name:
        probleme = pruefe_ki_text(antwort, fakten)
        if probleme:
            # Die KI hat Zahlen verändert: Dann kommen lieber die sicheren Sätze aus den Daten in den Bericht
            bericht_text = fakten
            antwort += (
                "\n\n**Nicht übernommen:** " + " ".join(probleme[:2])
                + (f" (und {len(probleme) - 2} weitere Probleme)" if len(probleme) > 2 else "")
                + " Im Bericht stehen deshalb die Sätze direkt aus den Daten."
            )

    st.chat_message("assistant").markdown(antwort)
    zeige_pruefung(antwort)
    st.session_state["verlauf"].append({"role": "assistant", "content": antwort})
    # Merken, zu welcher Datei und welchem Monat der Text gehört
    st.session_state["ki_text"] = (datei.name, zeile, bericht_text)

# 6. Bericht aus Vorlage, Zahlen und KI-Text bauen
st.subheader("Bericht")
if not vorlage_name:
    st.info("Speichere oben eine HTML-Vorlage, dann erscheint hier der Bericht.")
    st.stop()

text_datei, text_zeile, ki_text = st.session_state.get("ki_text", (None, None, ""))
if (text_datei, text_zeile) != (datei.name, zeile):
    st.info("Für diesen Monat gibt es noch keinen Text. Gib der KI unten einen Auftrag.")
    st.stop()

bericht = baue_bericht(lade_vorlage(vorlage_name), datei.name, zeile, ki_text)

# 7. Freigabe (Issue #26): Sie gilt nur für genau diesen Bericht.
# Ändert sich Text, Monat, Vorlage oder Zahl, ist er wieder ein Entwurf.
freigegeben = st.session_state.get("freigegebener_bericht") == bericht
if not freigegeben:
    st.warning("Entwurf: Bitte Zahlen und Text prüfen.")
    if st.button("Bericht freigeben"):
        st.session_state["freigegebener_bericht"] = bericht
        st.rerun()
else:
    st.success("Der Bericht ist freigegeben.")

ausgabe = bericht if freigegeben else markiere_entwurf(bericht)
components.html(ausgabe, height=1000, scrolling=True)

# 8. HTML-Export (Issue #27)
st.download_button(
    "Bericht herunterladen" if freigegeben else "Entwurf herunterladen",
    ausgabe,
    file_name="bericht.html" if freigegeben else "bericht_entwurf.html",
    mime="text/html",
)
