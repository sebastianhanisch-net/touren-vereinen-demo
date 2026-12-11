"""Kennzahlen und Verdikte. Alles rein: Zeilen und Zahlen hinein, (Art, Text) heraus; die App ruft getattr(st, Art)(Text).

Maß der Vergleiche: gepaarte Differenz (Gegner − vereint) in Prozent der Bezugstour, hier „Punkte“ genannt. Positiv = die
vereinte Tour ist kürzer. Bezug ist die kürzeste Rundreise (bewiesen), wo es sie gibt, sonst die beste bekannte Tour.
"""

import math
from dataclasses import dataclass
from statistics import median

import tvr_constants as C


# ---------------------------------------------------------------- Zahlen in deutscher Schreibweise
def zahl(x: float, stellen: int = 2) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")


def zahl_vz(x: float, stellen: int = 2) -> str:
    text = zahl(x, stellen)
    return text if text.startswith("-") else "+" + text


def ganz(x: int) -> str:
    return f"{x:,}".replace(",", ".")


def prozent_klein(x: float) -> str:
    """Positive Prozentzahl mit zwei Stellen; was darunter liegt, heißt „weniger als 0,01 %“."""
    return "weniger als 0,01 %" if 0 < x < 0.005 else f"{zahl(x)} %"


# ---------------------------------------------------------------- Kennzahlen der Messung
def luecke(wert: int, bezug: int) -> float:
    """Länge über dem Bezug in Prozent des Bezugs."""
    return 100.0 * (wert - bezug) / bezug


def luecken(zeilen, feld: str) -> list:
    return [luecke(z[feld], z["bezug"]) for z in zeilen]


def mittel(werte) -> float:
    return sum(werte) / len(werte)


def standardfehler(werte) -> float:
    m = len(werte)
    if m < 2:
        return float("nan")
    mw = mittel(werte)
    return math.sqrt(sum((x - mw) ** 2 for x in werte) / (m - 1) / m)


@dataclass(frozen=True)
class Vergleich:
    m: int           # Karten
    kuerzer: int     # vereint kürzer als der Gegner
    gleich: int
    laenger: int     # vereint länger
    median: float    # Punkte, positiv = Vereinen besser
    mittel: float
    se: float

    @property
    def lage(self) -> str:
        """„vereinen“ oder „gegner“, wenn das Mittel um mehr als zwei Standardfehler von null abweicht, sonst „offen“."""
        if self.m >= 2 and self.mittel > 2 * self.se:
            return "vereinen"
        if self.m >= 2 and self.mittel < -2 * self.se:
            return "gegner"
        return "offen"


def vergleich(zeilen, feld: str) -> Vergleich:
    """Gepaarter Vergleich Gegner (`feld`) gegen vereint über alle Zeilen; Gleichheit zählt auf ganzen Längen."""
    if not zeilen:
        raise ValueError("keine Karten")
    diff = [100.0 * (z[feld] - z["vereint"]) / z["bezug"] for z in zeilen]
    kuerzer = sum(1 for z in zeilen if z[feld] > z["vereint"])
    laenger = sum(1 for z in zeilen if z[feld] < z["vereint"])
    return Vergleich(len(zeilen), kuerzer, len(zeilen) - kuerzer - laenger, laenger, median(diff), mittel(diff),
                     standardfehler(diff))


def vorzeichentest(kuerzer: int, laenger: int) -> float:
    """Zweiseitiger Vorzeichentest ohne die Gleichstände."""
    k = kuerzer + laenger
    if k == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(k, i) for i in range(min(kuerzer, laenger) + 1)) / 2 ** k)


@dataclass(frozen=True)
class Abdeckung:
    m: int
    kanten_je_ort: float     # Kanten der Vereinigung geteilt durch n, im Mittel
    anteil: float            # Prozent der Kanten der Bezugstour, die in der Vereinigung liegen, im Mittel
    ganz: int                # Karten, auf denen die Bezugstour vollständig darin liegt


def abdeckung(zeilen, n: int) -> Abdeckung:
    return Abdeckung(len(zeilen), mittel([z["kanten"] / n for z in zeilen]), mittel([100.0 * z["ref_dabei"] / n for z in zeilen]),
                     sum(1 for z in zeilen if z["ref_dabei"] == n))


@dataclass(frozen=True)
class Zerlegung:
    """Woher der Vorsprung gegen die eine Suche kommt, im Mittel in Punkten: Neustarten (beste von k statt eine Suche) und
    Vereinen (vereint statt beste von k). Beide Teile zusammen sind der ganze Vorsprung."""

    neustarten: float
    vereinen: float


def zerlegung(zeilen, gegner_feld: str = "suche_zeit") -> Zerlegung:
    return Zerlegung(mittel([100.0 * (z[gegner_feld] - z["beste_einzel"]) / z["bezug"] for z in zeilen]),
                     mittel([100.0 * (z["beste_einzel"] - z["vereint"]) / z["bezug"] for z in zeilen]))


@dataclass(frozen=True)
class Tail:
    mittel: float
    groesste: float
    ueber_halb: int          # Karten mit mehr als 0,5 % Abstand zum Bezug


def tail(zeilen, feld: str) -> Tail:
    werte = luecken(zeilen, feld)
    return Tail(mittel(werte), max(werte), sum(1 for x in werte if x > 0.5))


# ---------------------------------------------------------------- Verdikte
def verdict_uebereinander(k: int, kanten: int, in_allen: int, vereint: int, beste_einzel: int, bewiesen: bool) -> tuple:
    """Experiment 1: eine Karte, vereinte Tour gegen die beste Einzeltour."""
    if not bewiesen:
        return "warning", "Der Löser wurde nicht fertig; gezeigt ist die beste Einzeltour. Über die Kanten der Vereinigung sagt dieser Lauf nichts."
    if vereint < beste_einzel:
        gewinn = 100.0 * (beste_einzel - vereint) / beste_einzel
        return "success", (f"Aus {k} Touren bleiben **{kanten} Kanten** ({in_allen} in allen). Die kürzeste Rundreise darauf ist "
                           f"**{prozent_klein(gewinn)} kürzer** als die beste Einzeltour. Länger kann sie nicht sein; ob sie eine "
                           "längere Suche schlägt, zeigt Experiment 3.")
    return "info", (f"**Kein Gewinn:** Die beste Einzeltour ist schon so kurz wie die beste Rundreise auf diesen {kanten} Kanten "
                    f"({in_allen} davon kommen in allen {k} Touren vor).")


def verdict_dabei(n: int, fehlen: int, vereint: int, optimum, bewiesen: bool) -> tuple:
    """Experiment 2: Liegt die kürzeste Rundreise in der Vereinigung? `bewiesen`: beide Löserläufe fertig."""
    if not bewiesen or optimum is None:
        return "warning", "**Nicht bewiesen:** Der Löser wurde nicht fertig; keine Aussage, was auf diesen Kanten möglich ist."
    if fehlen == 0:
        return "success", "**Alle Kanten der gefundenen kürzesten Tour sind dabei:** Der Löser findet auf der Vereinigung eine kürzeste Tour."
    fehlen_text = "1 Kante dieser optimalen Tour fehlt" if fehlen == 1 else f"{fehlen} Kanten dieser optimalen Tour fehlen"
    if vereint == optimum:
        return "info", f"**{fehlen_text}**, aber eine andere, gleich kurze Rundreise liegt in der Vereinigung."
    anteil = 100.0 * (n - fehlen) / n
    ueber = 100.0 * (vereint - optimum) / optimum
    rest = "1 fehlt" if fehlen == 1 else f"{fehlen} fehlen"
    return "info", (f"**{zahl(anteil, 0)} % der Kanten der gefundenen kürzesten Tour sind dabei, {rest}:** Die beste Rundreise auf "
                    f"diesen Kanten liegt {prozent_klein(ueber)} über dem Optimum.")


def verdict_gegner(v: Vergleich, gegner: str) -> tuple:
    """Experiment 3: Vereinen gegen den gewählten Gegner über alle gemessenen Karten."""
    if gegner == "einzel":
        if v.laenger:   # kann nur passieren, wenn die Daten kaputt sind: dann nicht schönreden
            return "error", f"Fehler in den Daten: Die vereinte Tour ist auf {v.laenger} Karten länger als die beste Einzeltour."
        return "success", (f"Gegen die beste Einzeltour gewinnt das Vereinen oder zieht gleich ({v.kuerzer} kürzer, {v.gleich} gleich, "
                           "0 länger): **Das ist eingebaut**, denn die beste Einzeltour liegt selbst in der Vereinigung.")
    if v.lage == "offen":
        return "info", (f"**Kein gesicherter Unterschied:** Median {zahl_vz(v.median)} Punkte; Vereinen auf {v.kuerzer} von {v.m} "
                        f"Karten kürzer, auf {v.laenger} länger.")
    if v.lage == "vereinen":
        if v.kuerzer > v.laenger and v.median > 0:
            return "success", (f"**Vereinen ist auf {v.kuerzer} von {v.m} Karten kürzer** (länger auf {v.laenger}), im Median um "
                               f"{zahl(v.median)} Punkte.")
        return "info", (f"**Im Mittel liegt das Vereinen {zahl(v.mittel)} Punkte vorn**, aber nur auf {v.kuerzer} von {v.m} Karten "
                        f"ist es kürzer ({v.gleich} gleich, {v.laenger} länger).")
    wer, er = {"zeit": ("Die eine Suche", "sie"), "zuege": ("Die eine Suche", "sie"), "drei": ("Der Gegner mit drei Suchen", "er"),
               "quad": ("Die Suche mit Quadranten-Liste", "sie")}[gegner]
    return "warning", (f"**{wer} ist auf {v.laenger} von {v.m} Karten kürzer** (länger auf {v.kuerzer}); im Mittel liegt {er} "
                       f"{zahl(-v.mittel)} Punkte vorn.")


def farbe_nach_regel(art: str, n: int, guete: str, k: int) -> str:
    """Kein grünes Urteil, wenn darunter „nicht gesichert“ steht: Unter 500 Orten bleibt Grün den Zellen vorbehalten, die die
    vorab festgelegte Regel zugunsten des Vereinens führt."""
    if art == "success" and n < 500 and C.GESICHERT.get((n, guete, k)) != "vereinen":
        return "info"
    return art


def text_regel(n: int, guete: str, k: int) -> str:
    """Was die vorab festgelegte Regel zu dieser Zelle gegen die eine Suche sagt (Experimente 3 und 5)."""
    if n >= 500:
        if guete == "lang" and k == 10:
            return ("Vorab festgelegtes Urteil für diese Auswahl: **gesichert** zugunsten des Vereinens (Mittel um mehr als zwei "
                    "Standardfehler vorn, bei gleicher Zeit und bei gleichen Zügen).")
        return "Für 500 Orte wurde vorab nur die Auswahl „10 Touren, lange Suche“ als Prüfstein festgelegt."
    seite = C.GESICHERT.get((n, guete, k))
    if seite == "vereinen":
        return ("Gegen die eine Suche **gesichert zugunsten des Vereinens**: im Mittel vorn bei gleicher Zeit und bei gleichen Zügen, "
                "in zwei Läufen mit verschiedenen Karten.")
    if seite == "gegner":
        return ("Gegen die eine Suche **gesichert zugunsten der Suche**: im Mittel vorn bei gleicher Zeit und bei gleichen Zügen, "
                "in zwei Läufen mit verschiedenen Karten.")
    return ("Gegen die eine Suche **nicht gesichert**: Dafür müsste dieselbe Seite bei gleicher Zeit und bei gleichen Zügen im Mittel "
            "klar vorn liegen, in zwei Läufen mit verschiedenen Karten.")


def verdict_karte(vereint: int, suche: int, bewiesen: bool) -> tuple:
    """Eine einzelne Karte, live: Vereinen gegen eine Suche mit gleich vielen bewerteten Zügen."""
    if not bewiesen:
        return "warning", "Der Löser wurde nicht fertig; kein Vergleich auf dieser Karte."
    if vereint < suche:
        return "info", f"Auf dieser Karte ist **Vereinen kürzer** ({ganz(vereint)} gegen {ganz(suche)}). Eine Karte, keine Regel."
    if vereint == suche:
        return "info", f"Auf dieser Karte sind beide **gleich lang** ({ganz(vereint)}). Eine Karte, keine Regel."
    return "info", f"Auf dieser Karte ist **Vereinen länger** ({ganz(vereint)} gegen {ganz(suche)}). Eine Karte, keine Regel."


def verdict_schlecht_karte(vereint: int, suche: int, bewiesen: bool) -> tuple:
    """Experiment 4, Live-Karte."""
    if not bewiesen:
        return "warning", "Der Löser wurde nicht fertig; kein Vergleich auf dieser Karte."
    wie = "kürzer als" if suche < vereint else ("gleich lang wie" if suche == vereint else "länger als")
    return "info", f"Auf dieser Karte ist die Suche **{wie}** die vereinte Tour ({ganz(suche)} gegen {ganz(vereint)}). Eine Karte, keine Regel."


def verdict_schlecht(k: int, guete: str, v: Vergleich, vereint_luecke: float, suche_luecke: float, bezug_text: str) -> tuple:
    """Experiment 4, Messung (gleiche Zeit): mittlere Abstände zum Bezug und wer vorn liegt."""
    zahlen = (f"Aus {k} {C.GUETE_MEHRZAHL[guete]}: vereint im Mittel **{zahl(vereint_luecke)} %** {bezug_text}, "
              f"die eine längere Suche **{zahl(suche_luecke)} %**")
    if v.lage == "gegner":
        return "warning", f"{zahlen}. Die Suche ist auf {v.laenger} von {v.m} Karten kürzer."
    if v.lage == "vereinen":
        return "success", f"{zahlen}: Hier gewinnt trotzdem das Vereinen (kürzer auf {v.kuerzer} von {v.m} Karten, länger auf {v.laenger})."
    return "info", f"{zahlen}. Kein gesicherter Unterschied (Vereinen kürzer auf {v.kuerzer} von {v.m} Karten, länger auf {v.laenger})."


def verdict_groesse(n: int, guete: str, v: Vergleich, z: Zerlegung, beide_am_bezug: int) -> tuple:
    """Experiment 5: Woher kommt der Vorsprung gegen die eine Suche (gleiche Zeit)? `beide_am_bezug`: Karten, auf denen
    vereinte Tour und Suche beide die Bezugslänge erreichen."""
    wenig = ""
    if n <= 100 and guete != "abstieg" and 2 * beide_am_bezug >= v.m:
        wenig = f" Auf {beide_am_bezug} von {v.m} Karten finden beide die kürzeste Tour; es gibt wenig zu gewinnen."
    if v.lage == "gegner":
        return "warning", f"**Hier gewinnt die eine Suche:** Sie liegt im Mittel {zahl(-v.mittel)} Punkte vorn.{wenig}"
    if v.lage == "offen":
        return "info", f"**Kein gesicherter Unterschied zur einen Suche** (im Mittel {zahl_vz(v.mittel)} Punkte für das Vereinen).{wenig}"
    if z.neustarten < 0:
        return "success", (f"**Die Neustarts allein liegen im Mittel {zahl(-z.neustarten)} Punkte zurück, das Vereinen holt "
                           f"{zahl(z.vereinen)}.**{wenig}")
    return "success", (f"**Im Mittel bringt das Neustarten {zahl(z.neustarten)} Punkte, das Vereinen obendrauf {zahl(z.vereinen)}.**{wenig}")
