# Baut die Bausteine für die Dashboard-Vorlage: Kacheln, Ring, Verlauf und Tabelle.
# Alle Zahlen kommen aus der Datenbank, die KI ist hier nicht beteiligt.
#
# "werte" ist überall ein Dictionary: (Excel-Zeile, Spalte) -> Wert

import html

FEHLT = "<mark>FEHLT</mark>"
FARBEN = ["#e0662b", "#3987e5", "#199e70"]  # Orange, Blau, Grün: auch bei Farbenblindheit unterscheidbar


def als_zahl(wert):
    """Macht aus dem Text in der Datenbank eine Zahl. Geht das nicht, kommt None zurück."""
    try:
        return float(wert)
    except (TypeError, ValueError):
        return None


def deutsch(zahl, stellen=0):
    """1234.5 -> 1.234,5"""
    return f"{zahl:,.{stellen}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def euro_spalten(werte):
    spalten = []
    for (_, spalte) in werte:
        if "€" in spalte and spalte not in spalten:
            spalten.append(spalte)
    return spalten


def kacheln(werte, zeile):
    """Eine Kachel pro Euro-Spalte, mit Veränderung zur Zeile darüber (Vormonat)."""
    teile = []
    for spalte in euro_spalten(werte):
        jetzt = als_zahl(werte.get((zeile, spalte)))
        vorher = als_zahl(werte.get((zeile - 1, spalte)))
        titel = html.escape(spalte.replace("(€)", "").strip())

        if jetzt is None:
            zahl = FEHLT
        else:
            quelle = html.escape(f"Excel-Zeile {zeile}, Spalte {spalte}", quote=True)
            zahl = f'<span title="{quelle}">{deutsch(jetzt)} €</span>'

        if jetzt is None or not vorher:
            trend = '<span class="leise">kein Vergleich möglich</span>'
        else:
            prozent = (jetzt - vorher) / abs(vorher) * 100
            # Steigende Kosten sind schlecht, steigender Umsatz oder Gewinn ist gut
            ist_gut = (jetzt <= vorher) if "kosten" in spalte.lower() else (jetzt >= vorher)
            pfeil = "▲" if jetzt > vorher else "▼" if jetzt < vorher else "="
            klasse = "gut" if ist_gut else "schlecht"
            trend = (
                f'<span class="{klasse}">{pfeil} {deutsch(abs(prozent), 1)} %</span> '
                f'<span class="leise">zum Vormonat</span>'
            )
        teile.append(f'<div class="kachel"><h3>{titel}</h3><p class="zahl">{zahl}</p><p>{trend}</p></div>')
    return "\n".join(teile)


def ring(werte, zeile, oben, unten):
    """Halbkreis mit dem Anteil oben / unten in Prozent, z. B. Gewinn / Umsatz."""
    a = als_zahl(werte.get((zeile, oben)))
    b = als_zahl(werte.get((zeile, unten)))
    bogen = 'd="M 20 110 A 90 90 0 0 1 200 110" fill="none" stroke-width="20" stroke-linecap="round" pathLength="100"'
    svg = f'<path {bogen} stroke="#3a404c"/>'
    if a is None or not b:
        text = "FEHLT"
        hinweis = "Werte fehlen oder der Vergleichswert ist 0."
    else:
        prozent = a / b * 100
        text = f"{deutsch(prozent, 1)} %"
        hinweis = f"{deutsch(a)} € von {deutsch(b)} €"
        laenge = max(0, min(100, prozent))  # der Bogen geht nur von 0 bis 100 %
        if laenge > 0:
            svg += f'<path {bogen} stroke="{FARBEN[0]}" stroke-dasharray="{laenge:.1f} 200"/>'
    return (
        f'<svg class="ring" viewBox="0 0 220 130" role="img" aria-label="{text}">{svg}'
        f'<text x="110" y="104" text-anchor="middle" font-size="28" font-weight="bold" fill="#f4f5f7">{text}</text></svg>'
        f'<p class="leise mitte">{hinweis}</p>'
    )


def verlauf(werte, zeile, spalten):
    """Liniendiagramm bis zum gewählten Monat (höchstens 12 Monate). Fehlende Werte sind Lücken."""
    vorhanden = euro_spalten(werte)
    # Jede Spalte behält ihre Farbe, auch wenn eine andere in der Excel nicht vorkommt
    farbe_von = {s: farbe for s, farbe in zip(spalten, FARBEN) if s in vorhanden}
    spalten = list(farbe_von)
    zeilen = sorted({z for z, _ in werte if z <= zeile})[-12:]
    erste_spalte = next(iter(werte))[1] if werte else ""
    zahlen = [als_zahl(werte.get((z, s))) for s in spalten for z in zeilen]
    zahlen = [z for z in zahlen if z is not None]
    if not zahlen:
        return FEHLT

    # Schöne runde Schritte für die Achse finden
    tief, hoch = min(0, min(zahlen)), max(0, max(zahlen))
    spanne = (hoch - tief) or 1
    schritt = 10 ** (len(str(int(spanne))) - 1)
    if spanne / schritt < 2:
        schritt /= 4
    elif spanne / schritt < 5:
        schritt /= 2
    unten = int(tief // schritt)
    oben = -int(-hoch // schritt)

    def x(i):
        return 80 + i * (500 / max(1, len(zeilen) - 1))

    def y(zahl):
        return 220 - (zahl / schritt - unten) / max(1, oben - unten) * 200

    svg = ""
    for n in range(unten, oben + 1):
        hoehe = y(n * schritt)
        svg += f'<line x1="80" x2="580" y1="{hoehe:.1f}" y2="{hoehe:.1f}" stroke="#3a404c"/>'
        svg += f'<text x="70" y="{hoehe + 4:.1f}" text-anchor="end">{deutsch(n * schritt)}</text>'
    for i, z in enumerate(zeilen):
        # "Oktober 2026" -> "Okt", damit die Beschriftung nicht überlappt
        name = html.escape(str(werte.get((z, erste_spalte)) or f"Zeile {z}")[:3])
        svg += f'<text x="{x(i):.1f}" y="244" text-anchor="middle">{name}</text>'

    legende = ""
    for spalte, farbe in farbe_von.items():
        titel = html.escape(spalte.replace("(€)", "").strip())
        legende += f'<span><i style="background:{farbe}"></i>{titel}</span>'
        pfad, punkte, stift_unten = "", "", False
        for i, z in enumerate(zeilen):
            zahl = als_zahl(werte.get((z, spalte)))
            if zahl is None:
                stift_unten = False  # Lücke in der Linie
                continue
            pfad += f'{"L" if stift_unten else "M"} {x(i):.1f} {y(zahl):.1f} '
            stift_unten = True
            monat = html.escape(str(werte.get((z, erste_spalte)) or f"Zeile {z}"))
            punkte += (
                f'<g><title>{titel}, {monat}: {deutsch(zahl)} €</title>'
                f'<circle cx="{x(i):.1f}" cy="{y(zahl):.1f}" r="14" fill="transparent"/>'
                f'<circle cx="{x(i):.1f}" cy="{y(zahl):.1f}" r="4" fill="{farbe}" stroke="#232730" stroke-width="2"/></g>'
            )
        svg += f'<path d="{pfad}" fill="none" stroke="{farbe}" stroke-width="2" stroke-linejoin="round"/>{punkte}'

    return (
        f'<p class="legende">{legende}</p><div class="scroll"><svg class="verlauf" viewBox="0 0 600 254" '
        f'role="img" aria-label="Verlauf in Euro, alle Werte stehen in der Tabelle">{svg}</svg></div>'
    )


def tabelle(werte, zeile):
    """Alle Spalten der Excel bis zum gewählten Monat (höchstens 12 Monate)."""
    spalten = []
    for (_, spalte) in werte:
        if spalte not in spalten:
            spalten.append(spalte)
    kopf = "".join(f'<th scope="col">{html.escape(s)}</th>' for s in spalten)
    zeilen_html = ""
    for z in sorted({z for z, _ in werte if z <= zeile})[-12:]:
        zellen = ""
        for spalte in spalten:
            wert = werte.get((z, spalte))
            zahl = als_zahl(wert)
            if wert is None:
                inhalt = FEHLT
            elif zahl is not None and "€" in spalte:
                inhalt = deutsch(zahl, 0 if zahl.is_integer() else 2)
            else:
                inhalt = html.escape(wert)
            quelle = html.escape(f"Excel-Zeile {z}, Spalte {spalte}", quote=True)
            zellen += f'<td title="{quelle}">{inhalt}</td>'
        klasse = ' class="aktuell"' if z == zeile else ""
        zeilen_html += f"<tr{klasse}>{zellen}</tr>"
    return f'<div class="scroll"><table><thead><tr>{kopf}</tr></thead><tbody>{zeilen_html}</tbody></table></div>'
