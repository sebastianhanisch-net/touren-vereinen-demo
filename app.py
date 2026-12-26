# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
"""Touren vereinen – aus zehn guten eine bessere? - interaktive Konzept-Demo zur Rundreise (TSP)
Sebastian Hanisch - Operations Research und Machine Learning

Mehrere Touren bauen, ihre Kanten vereinigen, darauf die kürzeste Rundreise exakt suchen; der ehrliche Gegner ist eine einzige
längere Suche.

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import tvr_basis as B
import tvr_beispiel as H
import tvr_constants as C
import tvr_daten as D
import tvr_evaluation as E
import tvr_nachbarn as N
import tvr_union as U
import tvr_visualization as V
from tvr_layout import dunkles_design, kopf_css
from tvr_presets import (
    bounds,
    guete_optionen,
    init_session_state_defaults,
    load_permalink_settings,
    normalisiere_guete,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Touren vereinen – Sebastian Hanisch", layout="wide")


# --- Rechnen (zwischengespeichert; der Schlüssel enthält alle Eingaben) ------------------------------------------------------------------

def _loeser_zeit(n: int) -> float:
    return C.LOESER_ZEIT_GROSS if n >= C.N_NUR_ILS else C.LOESER_ZEIT_KLEIN


@st.cache_data(show_spinner=False, max_entries=40)
def _lauf(familie: str, n: int, seed: int, guete: str, k: int):
    """k Touren bauen und vereinen; dazu die Kantenzählung und der unabhängige Prüfer."""
    orte = B.punkte(familie, n, seed)
    d = B.abstaende(orte)
    touren = U.zutaten(d, N.naechste(d), guete, seed, k)
    v = U.vereinen(d, [t.tour for t in touren], zeitlimit=_loeser_zeit(n))
    return {
        "orte": orte, "touren": [t.tour for t in touren], "laengen": [t.laenge for t in touren], "zuege": sum(t.bewertet for t in touren),
        "vereint": v, "zaehlung": U.zaehle_kanten([t.tour for t in touren]), "fehler": U.pruefe_vereint(d, [t.tour for t in touren], v),
    }


@st.cache_data(show_spinner=False, max_entries=40)
def _optimum(familie: str, n: int, seed: int, tour: tuple):
    d = B.abstaende(B.punkte(familie, n, seed))
    return U.optimum(d, tour, C.OPTIMUM_ZEIT)


@st.cache_data(show_spinner=False, max_entries=40)
def _suche(familie: str, n: int, seed: int, zuege: int):
    d = B.abstaende(B.punkte(familie, n, seed))
    return U.eine_suche(d, N.naechste(d), seed, zuege)


def _wahl(key: str, standard, optionen=None, ersatz=None):
    """Zustand eines Reglers im Hauptbereich vor dem Zeichnen setzen: Startwert, und ein nicht mehr angebotener Wert wird ersetzt.
    Zurückgeschrieben wird in jedem Lauf, damit der Wert den Wechsel der Auswahlliste übersteht."""
    wert = st.session_state.get(key, standard)
    if optionen is not None and wert not in optionen:
        wert = ersatz if ersatz is not None else optionen[0]
    st.session_state[key] = wert


# --- Kopf ----------------------------------------------------------------------------------------------------------------------------------

st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧵 Touren vereinen – aus zehn guten eine bessere?")

_gross = D.zeilen(500, "lang", 10)
_zeit = E.vergleich(_gross, "suche_zeit")
_zuege = E.vergleich(_gross, "suche_zuege")
_drei = E.vergleich(_gross, "drei_zuege")
_mittel = E.vergleich(D.zeilen(200, "lang", 10), "suche_zeit")
_abd = E.abdeckung(D.zeilen(200, "kurz", 10), 200)

st.markdown(
    """
Eine **Rundreise** besucht jeden Ort genau einmal und kehrt zum Start zurück; gesucht ist die kürzeste. Gute Suchverfahren finden schnell
ordentliche Touren; bei vielen Orten aber selten zweimal dieselbe. **Vereinen** (englisch *Tour Merging*) legt mehrere dieser Touren
übereinander und sucht die kürzeste Rundreise, die **nur ihre Kanten** benutzt. Eine **Kante** ist die direkte Verbindung zweier Orte.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/aus-zehn-touren-eine-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Eine Rundreise besucht jeden Ort einmal und kehrt zum Start zurück. Gute Suchverfahren finden schnell ordentliche Rundreisen, aber bei vielen Orten selten zweimal dieselbe. Statt eine auszuwählen, legt man mehrere übereinander und sucht die kürzeste Rundreise, die nur Verbindungen aus diesen Vorschlägen benutzt.

Länger als der beste Vorschlag wird das Ergebnis nie, das ist eingebaut. Der faire Gegner ist deshalb eine einzige Suche, die genauso lange rechnen darf. Bei 500 Orten und zehn guten Vorschlägen gewinnt das Zusammensetzen meist, aber nur knapp. Mit wenigen schlechten Vorschlägen verliert es. Alle Karten sind erfunden.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/aus-zehn-touren-eine-erklaert.html)
        """
    )
# erklaerseite:einfach:end
st.markdown(
    f"""
**Legt man 10 gute Rundreisen übereinander und sucht die kürzeste Rundreise nur auf ihren Kanten, ist das Ergebnis nie länger als die beste
der zehn; das ist eingebaut.** Spannend ist der Vergleich mit einer einzigen längeren Suche in derselben Zeit: **Bei 500 Orten gewinnt das
Vereinen meist (auf {_zeit.kuerzer} von {_zeit.m} Karten), aber nur knapp (im Median {E.zahl(_zeit.median)} % der Tourlänge).** Bei 200 Orten
liegt es im Mittel vorn: Auf {_mittel.gleich} von {_mittel.m} Karten sind beide gleich lang, auf {_mittel.kuerzer} ist das Vereinen kürzer,
auf {_mittel.laenger} länger. Bei 100 Orten ist kein Vorteil gesichert.

Gemessen auf erfundenen Karten, mit gründlich gesuchten Touren und einer einfachen Suche in Python. Treten bei 500 Orten drei kürzere Suchen
statt einer langen an (gleich viel Rechenarbeit), ist der Vorsprung im Mittel nur noch {E.zahl(_drei.mittel)} statt {E.zahl(_zuege.mittel)} %.
"""
)
st.markdown(
    f"""
Steckt die beste Tour in mehreren guten? **Fast alle ihre Kanten ja, die ganze Tour oft nicht:** Bei 200 Orten enthalten die Kanten von zehn
kurz gesuchten Touren im Mittel {E.zahl(_abd.anteil, 1)} % der Kanten der besten Rundreise; trotzdem fehlt auf {_abd.m - _abd.ganz} von
{_abd.m} Karten mindestens eine, dort ist genau diese Rundreise also nicht möglich.
"""
)
st.caption(
    "Ein verwandter Gedanke steckt in einer Rekordrechnung: Für eine Rundreise zu 81.998 Bars in Südkorea (gemessen in Gehzeiten) führte "
    "Keld Helsgaun 47 sehr gute Touren zusammen und erhielt die Länge 15.386.177, die später als optimal bewiesen wurde "
    "([Projektseite](https://www.math.uwaterloo.ca/tsp/korea/computation.html), in Teilen gelesen). Die Seite nennt das Verfahren "
    "LKH+MERGE; dass dort wie hier exakt auf der Vereinigung gelöst wurde, steht in den gelesenen Teilen nicht."
)

with st.expander("So funktioniert Touren vereinen", expanded=True):
    st.markdown(
        """
1. **Mehrere Touren bauen.** Jede mit einer eigenen **iterierten Lokalsuche** (Iterated Local Search): mit der Nächster-Nachbar-Tour ab
   einem zufälligen Ort starten, dann kleine Verbesserungen ausführen (**2-opt**: zwei Kanten durch zwei andere ersetzen; **Or-opt**: ein
   kurzes Stück an eine andere Stelle setzen), danach immer wieder an einer zufälligen Stelle umbauen (**Kick**) und erneut verbessern.
2. **Übereinanderlegen.** Alle Kanten aller Touren kommen in einen Topf, die **Vereinigung**. Statt aller möglichen Verbindungen bleiben nur
   die, die in mindestens einer guten Tour vorkommen.
3. **Exakt lösen.** Ein ganzzahliges Programm (Löser HiGHS) sucht die kürzeste Rundreise auf diesen Kanten. „Exakt“ heißt: die kürzeste
   **auf diesen Kanten**, nicht die kürzeste überhaupt.
"""
    )
    st.markdown("**Ein Beispiel zum Nachrechnen:** acht Orte in zwei Reihen. Tour A ist links über Kreuz, Tour B rechts.")
    d_h = H.abstaende()
    kanten_a, kanten_b = U.kanten(H.TOUR_A), U.kanten(H.TOUR_B)
    ergebnis_h = U.vereinen(d_h, [H.TOUR_A, H.TOUR_B])
    c1, c2, c3 = st.columns(3)
    with c1:
        st.plotly_chart(V.karte_tour(H.ORTE, H.TOUR_A, C.COLOR_SUCHE, "Tour A", hoehe=220, beschriften=True), width="stretch", key="hand_a")
        st.caption(f"Tour A: Länge {E.ganz(B.tourlaenge(d_h, list(H.TOUR_A)))}")
    with c2:
        st.plotly_chart(V.karte_tour(H.ORTE, H.TOUR_B, C.COLOR_EINZEL, "Tour B", hoehe=220, beschriften=True), width="stretch", key="hand_b")
        st.caption(f"Tour B: Länge {E.ganz(B.tourlaenge(d_h, list(H.TOUR_B)))}")
    with c3:
        st.plotly_chart(V.karte_tour(H.ORTE, ergebnis_h.tour, C.COLOR_TOUR, "vereint", hoehe=220, beschriften=True), width="stretch",
                        key="hand_v")
        st.caption(f"Vereint: Länge {E.ganz(ergebnis_h.wert)}")
    st.markdown(
        f"""
Beide Touren zusammen benutzen **{len(kanten_a | kanten_b)} von 28** möglichen Kanten; {len(kanten_a & kanten_b)} davon haben beide
gemeinsam. Auf diesen Kanten gibt es genau vier Rundreisen: die vier Kombinationen aus „linke Hälfte“ und „rechte Hälfte“. Die beste
nimmt links den Weg von B und rechts den von A ({E.ganz(ergebnis_h.wert)}); das ist hier die kürzeste überhaupt. So klein hätte schon
ein einziger 2-opt-Zug A oder B repariert: Das Beispiel zeigt die Mechanik, nicht den Nutzen.

**Der Gegenfall:** Fehlt allen Touren dieselbe nötige Kante, bleibt der Fehler. Tour A und eine Tour C, die an beiden Seiten über Kreuz
fährt, kennen zwei Kanten der besten Rundreise nicht; vereint kommt nur A heraus
({E.ganz(U.vereinen(d_h, [H.TOUR_A, H.TOUR_C]).wert)}).
"""
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()
normalisiere_guete()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.caption("Sie steuern die Karte von Experiment 1.")
    st.markdown("**Karte**")
    n = st.select_slider("Zahl der Orte n", options=list(C.N_WAHL), key="n_select", help="Wie viele Orte die Rundreise besucht.")
    familie = st.selectbox("Wie die Orte liegen", list(C.FAMILIEN), format_func=C.FAMILIEN_TEXT.get, key="familie_select",
                           help="Gleichverteilt, in Haufen, auf einem verrauschten Gitter oder entlang weniger Strecken.")
    seed = st.number_input("Zufalls-Seed der Karte", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neue Karte generieren", width="stretch", on_click=randomize_seed)
    st.markdown("**Zutaten-Touren**")
    k = st.slider("Zahl der Touren k", *bounds("k_slider"), key="k_slider", help="So viele Touren werden vereint.")
    optionen = list(guete_optionen(int(n)))
    guete = st.selectbox("Güte der Touren", optionen, format_func=C.GUETE_TEXT.get, key="guete_select",
                         help="Abstieg: Zufallstour, einmal mit 2-opt und Or-opt verbessert. Kurze Suche: iterierte Lokalsuche mit n Kicks. "
                              "Lange Suche: mit 5n Kicks.")
    if int(n) >= C.N_NUR_ILS:
        st.caption("Abstieg-Touren gibt es hier nur bis 100 Orte: Bei 200 Orten braucht der Löser dafür auf einzelnen Karten zu lange.")

sync_query_params({"n_select": int(n), "familie_select": familie, "k_slider": int(k), "guete_select": guete, "seed_input": int(seed)})

# --- Experiment 1 --------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🧵 Experiment 1: Touren übereinanderlegen")
with st.spinner(f"{int(k)} Touren bauen und vereinen (meist wenige Sekunden) …"):
    lauf = _lauf(familie, int(n), int(seed), guete, int(k))
ver = lauf["vereint"]
if lauf["fehler"]:
    st.error("Der Prüfer meldet: " + "; ".join(lauf["fehler"]))

m1, m2, m3, m4 = st.columns(4)
m1.metric("Beste der Einzeltouren", E.ganz(ver.beste_einzel))
diff = ver.wert - ver.beste_einzel
m2.metric("Vereinte Tour", E.ganz(ver.wert), delta=f"{E.ganz(diff)} gegen die beste Einzeltour" if diff else "gleich lang",
          delta_color="inverse" if diff else "off")
m3.metric("Kanten der Vereinigung", str(ver.kanten), delta=f"{E.zahl(ver.kanten / int(n))} je Ort", delta_color="off")
m4.metric(f"davon in allen {int(k)} Touren", str(ver.in_allen))
links, rechts = st.columns(2)
with links:
    st.markdown("**Alle Touren übereinander**")
    st.plotly_chart(V.karte_union(lauf["orte"], lauf["zaehlung"], int(k)), width="stretch", key="e1_union")
with rechts:
    st.markdown("**Die kürzeste Rundreise auf diesen Kanten**" if ver.bewiesen else "**Die beste Einzeltour** (Löser nicht fertig)")
    st.plotly_chart(V.karte_tour(lauf["orte"], ver.tour), width="stretch", key="e1_tour")
st.caption("Strichstärke links: in wie vielen der Touren die Kante vorkommt. Längen in Karteneinheiten (die Karte misst 10.000 mal 10.000), "
           "jeder Abstand aufgerundet.")
art, text = E.verdict_uebereinander(int(k), ver.kanten, ver.in_allen, ver.wert, ver.beste_einzel, ver.bewiesen)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Ist die beste Tour dabei?")
st.markdown(
    "Der Löser kann nur finden, was in der Vereinigung steckt. Hier wird die kürzeste Rundreise über **alle** Kanten gesucht (mit Beweis) "
    "und nachgesehen, welche ihrer Kanten keine der Touren kennt. Karten gleichverteilt, bis 100 Orte."
)
_wahl("e2_n", C.E2_START["n"])
_wahl("e2_k", C.E2_START["k"])
_wahl("e2_guete", C.E2_START["guete"])
_wahl("e2_seed", C.E2_START["seed"])
s1, s2, s3, s4 = st.columns(4)
e2_n = s1.select_slider("Orte", options=list(C.N_KLEIN_WAHL), key="e2_n")
e2_k = s2.slider("Touren", C.K_MIN, C.K_MAX, key="e2_k")
e2_guete = s3.selectbox("Güte", list(C.GUETEN), format_func=C.GUETE_TEXT.get, key="e2_guete")
e2_seed = s4.number_input("Zufalls-Seed", 0, C.SEED_MAX, key="e2_seed", step=1)
with st.spinner("Touren vereinen und die kürzeste Rundreise beweisen (meist wenige Sekunden) …"):
    lauf2 = _lauf(C.E2_FAMILIE, int(e2_n), int(e2_seed), e2_guete, int(e2_k))
    ver2 = lauf2["vereint"]
    opt2 = _optimum(C.E2_FAMILIE, int(e2_n), int(e2_seed), ver2.tour)
union2 = set(lauf2["zaehlung"])
fehlen = len(U.kanten(opt2.tour) - union2) if opt2.bewiesen else None
if opt2.bewiesen:
    c1, c2, c3 = st.columns(3)
    c1.metric("Kanten der kürzesten Tour dabei", f"{int(e2_n) - fehlen} von {int(e2_n)}")
    c2.metric("Fehlende Kanten", str(fehlen))
    c3.metric("Vereinte Tour über der kürzesten", E.prozent_klein(E.luecke(ver2.wert, opt2.wert)) if ver2.wert > opt2.wert else "0,00 %")
    st.plotly_chart(V.karte_fehlend(lauf2["orte"], union2, U.kanten(opt2.tour)), width="stretch", key="e2_karte")
    st.caption("Blau: Kanten einer kürzesten Rundreise, die mindestens eine der Touren benutzt. Rot gestrichelt: Kanten, die keine kennt.")
art, text = E.verdict_dabei(int(e2_n), fehlen or 0, ver2.wert, opt2.wert, opt2.bewiesen and ver2.bewiesen)
getattr(st, art)(text)
_e2 = D.lade_voreinstellungen()["e2"]
st.caption(f"Die Startkarte zeigt den Fall mit fehlenden Kanten. Bei diesen Einstellungen (100 Orte, 2 Touren aus kurzer Suche) kam er auf "
           f"{_e2['laenger']} von {_e2['karten']} Karten vor; auf den anderen {_e2['alle_dabei']} waren alle Kanten dabei.")

st.markdown("**Über viele Karten (200 Orte, vorab gemessen)**")
_tab2 = []
for g in C.GUETEN:
    for kk in C.MESS_K:
        a = E.abdeckung(D.zeilen(200, g, kk), 200)
        _tab2.append({"guete": g, "k": kk, "je_ort": a.kanten_je_ort, "anteil": a.anteil, "ganz": a.ganz, "m": a.m,
                      "ganz_prozent": 100.0 * a.ganz / a.m})
st.plotly_chart(V.kurve_abdeckung(_tab2), width="stretch", key="e2_kurve")
st.table([{"Zutaten": C.GUETE_TEXT[z["guete"]], "Touren": z["k"], "Kanten je Ort": E.zahl(z["je_ort"]),
           "Kanten der kürzesten Tour dabei": f"{E.zahl(z['anteil'], 1)} %", "ganze Tour dabei": f"{z['ganz']} von {z['m']} Karten"}
          for z in _tab2])
st.caption("„Fast alle Kanten“ ist nicht „die ganze Tour“: Schon eine fehlende Kante reicht, damit genau diese Tour nicht mehr möglich ist. "
           "Ist die kürzeste Tour ganz dabei, hat die vereinte Tour ihre Länge; umgekehrt kann die vereinte Tour auch ohne sie gleich kurz "
           "sein, wenn es mehrere kürzeste gibt.")

st.markdown("---")

# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Die Falle: der falsche Gegner")
st.markdown(
    "Gegen die beste der Zutaten gewinnt das Vereinen immer oder zieht gleich. Das sagt nichts. Die Frage ist, was man mit demselben "
    "Aufwand sonst bekommen hätte. Wählen Sie den Gegner. Gemessen wird je Karte die Differenz Gegner minus vereint in **Punkten** "
    "(Prozentpunkte der Tourlänge; positiv heißt: vereint ist kürzer)."
)
_wahl("e3_n", C.E3_START["n"])
_wahl("e3_k", C.E3_START["k"])
e3_gueten = [g for g in C.GUETEN if D.vorhanden(st.session_state["e3_n"], g, st.session_state["e3_k"])]
_wahl("e3_guete", C.E3_START["guete"], e3_gueten, "lang")
_gross_gemessen = st.session_state["e3_n"] == 500 and st.session_state["e3_k"] == 10
e3_gegnerliste = [g for g in C.GEGNER if _gross_gemessen or g not in C.GEGNER_NUR_GROSS]
_wahl("e3_gegner", C.E3_START["gegner"], e3_gegnerliste, "zuege")
s1, s2, s3 = st.columns(3)
e3_n = s1.selectbox("Orte", list(C.MESS_N), key="e3_n")
e3_k = s2.selectbox("Touren", list(C.MESS_K), key="e3_k")
e3_guete = s3.selectbox("Güte", e3_gueten, format_func=C.GUETE_TEXT.get, key="e3_guete")
e3_gegner = st.radio("Gegner", e3_gegnerliste, format_func=C.GEGNER_TEXT.get, key="e3_gegner", horizontal=True)
if not _gross_gemessen:
    st.caption("Die beiden stärkeren Gegner (drei Suchen, Quadranten-Liste) wurden nur bei 500 Orten mit 10 Touren gemessen.")
if int(e3_n) == 500:
    st.caption("Abstieg-Touren wurden bei 500 Orten nicht gemessen.")
rows3 = D.zeilen(int(e3_n), e3_guete, int(e3_k))
feld = C.GEGNER_FELD[e3_gegner]
v3 = E.vergleich(rows3, feld)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Median", f"{E.zahl_vz(v3.median)} Punkte")
c2.metric("kürzer / gleich / länger", f"{v3.kuerzer} / {v3.gleich} / {v3.laenger}")
c3.metric("Mittel ± Standardfehler", f"{E.zahl_vz(v3.mittel)} ± {E.zahl(v3.se)}")
c4.metric("Karten", str(v3.m))
st.plotly_chart(V.punkte_je_karte(rows3, feld, v3.median), width="stretch", key="e3_punkte")
st.caption("Je Punkt eine Karte, vorab gemessen. Rot gestrichelt: der Median. „kürzer“ heißt: die vereinte Tour ist kürzer als die des Gegners.")
art, text = E.verdict_gegner(v3, e3_gegner)
if e3_gegner in ("zeit", "zuege"):
    art = E.farbe_nach_regel(art, int(e3_n), e3_guete, int(e3_k))
getattr(st, art)(text)
if e3_gegner in ("zeit", "zuege"):
    st.markdown(E.text_regel(int(e3_n), e3_guete, int(e3_k)))

if int(e3_n) <= 100:
    st.markdown("**Dazu eine einzelne Karte, live** (100 Orte, gleichverteilt, Gegner: eine Suche mit gleich vielen bewerteten Zügen)")
    _wahl("e3_seed", C.E3_START["seed"])
    e3_seed = st.number_input("Zufalls-Seed der Live-Karte", 0, C.SEED_MAX, key="e3_seed", step=1)
    with st.spinner("Touren vereinen und die lange Suche laufen lassen (meist wenige Sekunden) …"):
        lauf3 = _lauf("gleich", int(e3_n), int(e3_seed), e3_guete, int(e3_k))
        suche3 = _suche("gleich", int(e3_n), int(e3_seed), lauf3["zuege"])
    art, text = E.verdict_karte(lauf3["vereint"].wert, suche3[0], lauf3["vereint"].bewiesen)
    getattr(st, art)(text)

st.markdown(
    """
| Gegner | Was er bekommt |
|---|---|
| **beste Einzeltour** | nichts zusätzlich: die kürzeste der Zutaten (also Neustarten ohne Löser) |
| **eine Suche, gleiche Zeit** | eine einzige iterierte Lokalsuche mit eigenem Zufalls-Seed, so lange wie alle Zutaten und der Löser zusammen |
| **eine Suche, gleiche Züge** | dieselbe Suche, bis sie so viele Züge bewertet hat wie alle Zutaten zusammen; der Löser ist dem Vereinen dann geschenkt |
| **drei Suchen, gleiche Züge** | drei solche Suchen mit je einem Drittel der Züge; die beste zählt |
| **Suche mit Quadranten-Liste, gleiche Züge** | eine Suche, die in jede der vier Himmelsrichtungen nach Nachbarn schaut statt nur nach den 10 nächsten |
"""
)

st.markdown("---")

# --- Experiment 4 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Schlechte Zutaten")
_s = D.zeilen(200, "abstieg", 5)
st.markdown(
    f"Aus 5 schlechten Touren (Abstieg) macht das Vereinen bei 200 Orten viel: Die beste Zutat liegt im Mittel "
    f"{E.zahl(E.tail(_s, 'beste_einzel').mittel, 1)} % {D.bezug_text(_s, kurz=True)}, die vereinte Tour nur noch "
    f"{E.zahl(E.tail(_s, 'vereint').mittel, 1)} %. Und trotzdem: Eine einzige längere Suche kommt in derselben Zeit auf "
    f"{E.zahl(E.tail(_s, 'suche_zeit').mittel, 1)} %."
)
_wahl("e4_guete", C.E4_START["guete"])
_wahl("e4_familie", C.E4_START["familie"])
_wahl("e4_k", C.E4_START["k"])
s1, s2, s3 = st.columns(3)
e4_guete = s1.selectbox("Güte der Zutaten", list(C.GUETEN), format_func=C.GUETE_TEXT.get, key="e4_guete")
e4_familie = s2.selectbox("Familie", ["alle"] + list(C.FAMILIEN), format_func=lambda f: "alle Familien" if f == "alle" else C.FAMILIEN_TEXT[f],
                          key="e4_familie")
e4_k = s3.selectbox("Touren", list(C.MESS_K), key="e4_k")
rows4 = D.zeilen(200, e4_guete, int(e4_k), e4_familie)
t_einzel, t_vereint, t_suche = E.tail(rows4, "beste_einzel"), E.tail(rows4, "vereint"), E.tail(rows4, "suche_zeit")
st.plotly_chart(V.balken_luecken(["beste Zutat", "vereint", "eine Suche, gleiche Zeit"], [t_einzel.mittel, t_vereint.mittel, t_suche.mittel],
                                 [C.COLOR_EINZEL, C.COLOR_UNION, C.COLOR_SUCHE], "im Mittel über dem Bezug (%)"),
                width="stretch", key="e4_balken")
st.caption(f"200 Orte, {len(rows4)} Karten, vorab gemessen; Länge {D.bezug_text(rows4)}.")
art, text = E.verdict_schlecht(int(e4_k), e4_guete, E.vergleich(rows4, "suche_zeit"), t_vereint.mittel, t_suche.mittel,
                               D.bezug_text(rows4, kurz=True))
getattr(st, art)(text)

st.markdown("**Eine einzelne Karte, live** (100 Orte, 2 Abstieg-Touren, Gegner: eine Suche mit gleich vielen bewerteten Zügen)")
_wahl("e4_seed", C.E4_LIVE["seed"])
e4_seed = st.number_input("Zufalls-Seed der Live-Karte", 0, C.SEED_MAX, key="e4_seed", step=1)
with st.spinner("Zwei Touren vereinen, die lange Suche und der Beweis der kürzesten Tour (meist wenige Sekunden) …"):
    lauf4 = _lauf(C.E4_LIVE["familie"], C.E4_LIVE["n"], int(e4_seed), C.E4_LIVE["guete"], C.E4_LIVE["k"])
    ver4 = lauf4["vereint"]
    suche4 = _suche(C.E4_LIVE["familie"], C.E4_LIVE["n"], int(e4_seed), lauf4["zuege"])
    opt4 = _optimum(C.E4_LIVE["familie"], C.E4_LIVE["n"], int(e4_seed), suche4[1] if suche4[0] < ver4.wert else ver4.tour)
if opt4.bewiesen:
    c1, c2, c3 = st.columns(3)
    c1.metric("beste Zutat über der kürzesten", f"{E.zahl(E.luecke(ver4.beste_einzel, opt4.wert), 1)} %")
    c2.metric("vereint", f"{E.zahl(E.luecke(ver4.wert, opt4.wert), 1)} %")
    c3.metric("eine Suche", f"{E.zahl(E.luecke(suche4[0], opt4.wert), 1)} %")
else:
    st.caption("Die kürzeste Rundreise wurde nicht in der Zeitgrenze bewiesen; deshalb keine Prozentangaben.")
art, text = E.verdict_schlecht_karte(ver4.wert, suche4[0], ver4.bewiesen)
getattr(st, art)(text)
_e4 = D.lade_voreinstellungen()["e4"]
_gleich = f", auf {_e4['gleich']} gleich lang" if _e4["gleich"] else ""
st.caption(f"Eine einzelne Karte kann auch anders ausgehen: Auf {_e4['karten']} solchen Karten (Zufalls-Seeds 1 bis {_e4['karten']}) war "
           f"die Suche auf {_e4['suche_kuerzer']} kürzer{_gleich} und auf {_e4['suche_laenger']} länger als die vereinte Tour.")

st.markdown("---")

# --- Experiment 5 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 5: Mit der Größe, und woher der Gewinn kommt")
st.markdown(
    "Vereinen besteht aus zwei Dingen: mehrmals **neu starten** (die beste der Touren nehmen) und dann ihre Kanten **vereinen**. "
    "Wie viel bringt jedes gegenüber einer einzigen Suche mit derselben Zeit?"
)
_wahl("e5_n", C.E5_START["n"])
_wahl("e5_k", C.E5_START["k"])
e5_gueten = [g for g in C.GUETEN if D.vorhanden(st.session_state["e5_n"], g, st.session_state["e5_k"])]
_wahl("e5_guete", C.E5_START["guete"], e5_gueten, "lang")
s1, s2, s3 = st.columns(3)
e5_n = s1.selectbox("Orte", list(C.MESS_N), key="e5_n")
e5_k = s2.selectbox("Touren", list(C.MESS_K), key="e5_k")
e5_guete = s3.selectbox("Güte", e5_gueten, format_func=C.GUETE_TEXT.get, key="e5_guete")
rows5 = D.zeilen(int(e5_n), e5_guete, int(e5_k))
t_s, t_e, t_v = E.tail(rows5, "suche_zeit"), E.tail(rows5, "beste_einzel"), E.tail(rows5, "vereint")
namen5 = ["eine Suche, gleiche Zeit", f"beste von {int(e5_k)} Neustarts", "vereint"]
farben5 = [C.COLOR_SUCHE, C.COLOR_EINZEL, C.COLOR_UNION]
st.plotly_chart(V.balken_luecken(namen5, [t_s.mittel, t_e.mittel, t_v.mittel], farben5, "im Mittel über dem Bezug (%)"), width="stretch",
                key="e5_balken")
st.plotly_chart(V.verteilung([(namen5[0], E.luecken(rows5, "suche_zeit"), farben5[0]), (namen5[1], E.luecken(rows5, "beste_einzel"), farben5[1]),
                              (namen5[2], E.luecken(rows5, "vereint"), farben5[2])]), width="stretch", key="e5_verteilung")
st.caption(f"{len(rows5)} Karten, vorab gemessen; Länge {D.bezug_text(rows5)}. Der **Tail** (die schlechtesten Karten): Die eine Suche "
           f"liegt auf {t_s.ueber_halb} Karten mehr als 0,5 % darüber (größte {E.zahl(t_s.groesste)} %), die vereinte Tour auf "
           f"{t_v.ueber_halb} (größte {E.zahl(t_v.groesste)} %). Ausreißer verschieben das Mittel stärker als den Median; darum steht der "
           "Median dabei.")
v5 = E.vergleich(rows5, "suche_zeit")
beide = sum(1 for z in rows5 if z["vereint"] == z["bezug"] and z["suche_zeit"] == z["bezug"])
art, text = E.verdict_groesse(int(e5_n), e5_guete, v5, E.zerlegung(rows5), beide)
getattr(st, E.farbe_nach_regel(art, int(e5_n), e5_guete, int(e5_k)))(text)
st.markdown(E.text_regel(int(e5_n), e5_guete, int(e5_k)))
_tab5 = []
for nn in C.MESS_N:
    if not D.vorhanden(nn, e5_guete, int(e5_k)):
        continue
    r = D.zeilen(nn, e5_guete, int(e5_k))
    vv = E.vergleich(r, "suche_zeit")
    _tab5.append({"Orte": nn, "Karten": vv.m, "Median (Punkte)": E.zahl_vz(vv.median), "Mittel ± SE": f"{E.zahl_vz(vv.mittel)} ± {E.zahl(vv.se)}",
                  "kürzer / gleich / länger": f"{vv.kuerzer} / {vv.gleich} / {vv.laenger}"})
st.markdown(f"**Vorsprung gegen die eine Suche (gleiche Zeit), {int(e5_k)} Touren, {C.GUETE_TEXT[e5_guete]}**")
st.table(_tab5)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie nicht gilt | Wer setzt an |
|---|---|---|
| **Die Zutaten sind gut** | Aus wenigen schlechten Touren kommt weniger als aus längerem Suchen (Experiment 4). | bessere Zutaten; Kandidatenlisten aus Regeln statt aus Touren (Demo „Welche Nachbarn muss man kennen?“) |
| **Der exakte Löser wird fertig** | Auf vielen Kanten dauert er; dann bleibt nur die beste Einzeltour. | Wie Branch and Cut beweist, zeigt die Demo „Das Optimum beweisen“. |
| **Der Gegner ist eine einfache Suche** | Stärkere Gegner holen bei gleich vielen Zügen einen Teil des Vorsprungs auf. | Verfahren wie LKH und der genetische Algorithmus mit *Edge Assembly Crossover* (EAX); beide hier nicht gemessen |
| **Suche in Python, Löser kompiliert** | Mit einer kompilierten Suche wäre der Löser im Verhältnis teurer, der Vergleich bei gleicher Zeit anders (nicht gemessen). | – |
| **Erfundene Karten, Luftlinie, beide Richtungen gleich lang** | Über echte Straßennetze mit Einbahnstraßen sagt die Messung nichts. | – |
"""
)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(
        """
**Annahmen.** Erfundene Orte in fünf Kartenfamilien; Abstände sind aufgerundete Luftlinien; die Rundreise ist in beide Richtungen gleich lang.
Alle Suchläufe außer dem Quadranten-Gegner benutzen die 10 nächsten Nachbarn je Ort; sonst gilt dieselbe Einstellung der Suche für die
Zutaten und für den Gegner.

**Grenzen.** Der Satz „bei 500 Orten gewinnt das Vereinen meist“ gilt für 10 Touren aus langer Suche gegen eine einzige Suche. Bei 200 Orten
ist ein Vorsprung im Mittel gesichert für 10 Touren (kurze oder lange Suche) und für 5 aus langer Suche, bei 100 Orten für keine Auswahl.
Über 500 Orte hinaus ist nichts gemessen. Bei 500 Orten ist der Bezug die beste bekannte Tour (oft die vereinte selbst), nicht die bewiesene
kürzeste. Mit LKH und dem genetischen Algorithmus EAX wurde nicht verglichen.

**Bekannte Probleme und Unsicherheiten.** „Gleiche Zeit“ wurde als Laufzeit auf einem Rechner gemessen, auf dem andere Arbeit lief; auf
anderer Hardware verschiebt sich diese Zahl. Die Zählung „gleiche Züge“ ist wiederholbar; ob der Löser in seiner Zeitgrenze fertig wird,
hängt aber am Rechner. Auf einem langsameren Rechner, etwa in der Cloud, kann die App länger brauchen; wird der Löser nicht fertig, sagt die
App das und zeigt die beste Einzeltour.
"""
    )

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/aus-zehn-touren-eine-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind Orte mit Abständen und mehrere fertige Rundreisen. Gesucht ist die kürzeste Rundreise, die nur Kanten benutzt, die in mindestens einer davon vorkommen.

| Symbol | Bedeutung |
|---|---|
| $V$, $n$ | Menge der Orte und ihre Anzahl |
| $d_e$ | Abstand der Kante $e$ (aufgerundete Luftlinie) |
| $T_1, \dots, T_k$ | die $k$ Zutaten-Touren |
| $E(T_i)$ | Kanten der Tour $T_i$ |
| $U$ | Vereinigung der Kanten aller Zutaten |
| $x_e$ | 1, wenn die gesuchte Rundreise die Kante $e$ benutzt, sonst 0 |
| $\delta(v)$ | Kanten aus $U$ am Ort $v$ |
| $E(S)$ | Kanten aus $U$ mit beiden Enden in der Ortsmenge $S$ |
| $\Delta$ | Vorsprung der vereinten Tour gegenüber einem Gegner in Prozentpunkten |
| $L$ | Länge einer Tour |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/aus-zehn-touren-eine-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind Orte mit Abständen und $k$ fertige Rundreisen. Gesucht ist die kürzeste Rundreise, die nur Kanten benutzt, die in
mindestens einer der $k$ Rundreisen vorkommen.

| Symbol | Bedeutung |
|---|---|
| $V$ | Menge der Orte, $n = \lvert V \rvert$ |
| $d_e$ | Abstand der Kante $e$ (aufgerundete Luftlinie) |
| $T_1, \dots, T_k$ | die $k$ Zutaten-Touren, $E(T_i)$ ihre Kanten |
| $U$ | Vereinigung ihrer Kanten |
| $x_e$ | 1, wenn die gesuchte Rundreise die Kante $e$ benutzt, sonst 0 |
| $\delta(v)$ | Kanten aus $U$ am Ort $v$ |
| $E(S)$ | Kanten aus $U$ mit beiden Enden in der Ortsmenge $S$ |
"""
    )
    st.markdown(r"$$U = E(T_1) \cup E(T_2) \cup \dots \cup E(T_k)$$")
    st.markdown(r"$$\min \sum_{e \in U} d_e \, x_e$$")
    st.markdown(r"$$\sum_{e \in \delta(v)} x_e = 2 \qquad \text{für jeden Ort } v \in V$$")
    st.markdown(r"$$\sum_{e \in E(S)} x_e \le \lvert S \rvert - 1 \qquad \text{für jede Ortsmenge } \emptyset \neq S \subsetneq V$$")
    st.markdown(r"$$x_e \in \{0, 1\} \qquad \text{für jede Kante } e \in U$$")
    st.markdown(
        r"""
Die zweite Zeile gibt jedem Ort genau zwei Kanten, die dritte verbietet Teilkreise (**Subtour-Bedingungen**). Es sind sehr viele; der Löser
lädt nur die verletzten nach und startet danach neu (die hier benutzte HiGHS-Version kann während der Suche keine Bedingungen nachladen).

**Warum nie länger:** Jede Zutat $T_i$ erfüllt alle Bedingungen und benutzt nur Kanten aus $U$. Das Minimum ist also höchstens so groß wie die
kürzeste Zutat. Und wenn eine kürzeste Rundreise ganz in $U$ liegt, hat die vereinte Tour ihre Länge.

**Maß der Vergleiche** je Karte, in Prozentpunkten:
"""
    )
    st.markdown(r"$$\Delta = 100 \cdot \frac{L_{\text{Gegner}} - L_{\text{vereint}}}{L_{\text{Bezug}}}$$")
    st.markdown(
        """
mit $L$ als Tourlänge und dem Bezug = kürzeste Rundreise, falls bewiesen, sonst beste bekannte Tour.

**Literatur.** W. Cook, P. Seymour, *Tour Merging via Branch-Decomposition*, INFORMS Journal on Computing 15(3), 2003, S. 233–248: löst
auf der Vereinigung mit dynamischer Programmierung über eine Zweigzerlegung (diese Demo mit einem ganzzahligen Programm) und vergleicht die
vereinte Tour mit der besten der Zutaten, nicht mit einer längeren Suche.
"""
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Rundreise: Start, Schranke, Beweis, Einbahn](https://sebastianhanisch.net/konzepte-rundreise.html)."
)
