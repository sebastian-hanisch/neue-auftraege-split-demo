"""Neue Aufträge: Neu-Split oder Einfügen - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Stück 13 der Reihe „Tourenbildung“: Wenn Aufträge nacheinander eintreffen (vor der Abfahrt), wie schreibt man den Plan fort? Die Demo vergleicht das Einfügen in die Routen, das Einfügen in die Riesentour mit Neu-Split
nach jedem Auftrag oder im Sammelfenster, die Lokalsuche und die Neuplanung von Grund auf, nach Länge des Endplans und nach Planänderungen. Eintreffen vor der Abfahrt, ohne Zeitachse.

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

import nas_constants as C
from nas_evaluation import (
    Settings,
    band_paired,
    band_stats,
    changed_stops,
    changes_word,
    de,
    instances_word,
    live_run,
    one_arrival,
    pct,
    policy_name,
    routes_text,
    routes_word,
    verdict_bands,
    verdict_live,
    verdict_one,
    verdict_window,
    window_row,
)
from nas_layout import dunkles_design, kopf_css
from nas_pdf_export import build_pdf
from nas_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from nas_visualization import build_cost_changes, build_map_changes, build_stream_curves

st.set_page_config(page_title="Neue Aufträge – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _live(settings):
    return live_run(settings)


@st.cache_data(show_spinner=False)
def _one(settings, t):
    return one_arrival(live_run(settings), t)


@st.cache_data(show_spinner=False)
def _first_difference(settings):
    """Das erste Eintreffen, bei dem die beiden Wege verschieden enden (sonst 1)."""
    live = live_run(settings)
    for t in range(1, live.streams["SPLIT"].arrivals + 1):
        a = one_arrival(live, t)
        if abs(a.split_cost - a.einf_cost) > C.TOL or a.split_changes != a.einf_changes:
            return t
    return 1


@st.cache_data(show_spinner=False)
def _window(settings, k):
    return window_row(live_run(settings), k)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in nas_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("📦 Neue Aufträge: Neu-Split oder Einfügen")
st.markdown(
    """
**Wie schreibt man einen Plan fort, wenn Aufträge nacheinander eintreffen?** Die **Riesentour** (die aneinandergehängten Routen, englisch Giant Tour) und der **Split** (Stücke 1 bis 3) geben eine zweite Möglichkeit neben dem Einfügen in die Routen:
den neuen Kunden in die Riesentour einfügen und **neu zerlegen**. Der Split verschiebt dabei nur Schnittstellen, die Reihenfolge der Folge bleibt. Die Demo zählt die **Planänderungen** (Stopps, deren Vorgänger sich ändert) und die Länge des Endplans.
Alle Aufträge treffen **vor der Abfahrt** ein; es gibt keine Zeitachse (die Zeit kommt in Stück 14).

Weiter unten: **🔬 Ein Eintreffen von Hand**, **🔬 Ein Tag mit Eintreffen**, **🔬 Kosten gegen Änderungen**, **🔬 Das Sammelfenster**, **🚧 Wo die Annahmen enden**,
der Expander **⚠️ Annahmen, Grenzen und bekannte Probleme** und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/neue-auftraege-plan-stabil-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein Teil der Kunden ist bekannt und mit Savings zu einem Plan gebaut, die übrigen **treffen nacheinander ein**, noch bevor ein Fahrzeug abfährt. Die Demo vergleicht, wie man mit jedem neuen Auftrag umgeht: einfach an die billigste Stelle einfügen, danach noch die Lokalsuche laufen lassen, **Neu-Split** (den Kunden in die Kundenliste einfügen und die Liste neu in Fahrten schneiden) oder alles von Grund auf neu planen.

Gemessen wird, wie lang der Plan am Ende ist und wie viele Stopps sich unterwegs ändern: ein Stopp zählt als geändert, wenn sich der Stopp davor ändert. Der Neu-Split halbiert in den Messungen die Lücke des einfachen Einfügens ungefähr (bei 12 Kunden bleibt weit weniger davon) und ändert dabei im Mittel weniger als einen Stopp je neuem Auftrag, weil er nur verschiebt, wo eine Fahrt endet und die nächste beginnt.

Das **Sammelfenster** sammelt k Aufträge und plant dann: dasselbe Endergebnis, weniger Zwischenänderungen, aber der Kunde erfährt später, ob er im Plan ist. Diese Wartezeit bepreist die Demo nicht.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/neue-auftraege-plan-stabil-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So wird fortgeschrieben", expanded=True):
    st.markdown(
        """
1. **Ein Teil der Kunden ist bekannt** und mit Savings (das Beste von 9 λ, Rundreise je Route) zu einem Plan gebaut; die übrigen **treffen nacheinander ein**.
2. **Einfügen:** der neue Kunde an die billigste zulässige Stelle einer Route (sonst eine neue Route). **Neu-Split:** der neue Kunde an die Stelle der Riesentour, an der der Split am kürzesten wird, dann neu zerlegen. **Sammelfenster:** wie Neu-Split, aber erst alle k Aufträge.
3. **Lokalsuche:** 2-opt, Verschieben, Tauschen nach jedem Auftrag. **Neuplanung von Grund auf:** Savings mit Rundreise über alle bekannten Kunden nach jedem Auftrag.
4. **Planänderung:** ein Stopp, der schon im Plan steht, hat nach dem Auftrag einen anderen Vorgänger (das Depot zählt als Vorgänger 0). Der neue Kunde und seine Rolle als Vorgänger zählen nicht.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Eintreffen**")
    known = st.select_slider("Anteil der von Anfang an bekannten Kunden (%)", list(C.KNOWN_SHARES), key="known_select", help="Die ersten Kunden einer Zufallsreihenfolge sind bekannt und stehen im Plan, die übrigen treffen nacheinander ein.")
    policy = st.selectbox("Politik (Karte und Kennzahlen)", list(range(len(C.LIVE_POLICIES))), key="policy_select", format_func=lambda i: C.LIVE_NAMES[C.LIVE_POLICIES[i]],
                          help="Alle Politiken laufen auf derselben Eintreffensreihenfolge; die Auswahl bestimmt die Karte des Endplans und die Kennzahlen oben.")
    window = st.slider("Fensterbreite k des Sammelfensters", *bounds("window_slider"), key="window_slider", help="Das Sammelfenster fügt alle k Aufträge ein und zerlegt dann neu. k = 1 ist der Neu-Split nach jedem Auftrag.")
    st.markdown("**Instanz**")
    family = st.selectbox("Art der Karte", list(range(len(C.FAMILIES))), key="family_select", format_func=lambda i: C.FAMILIES[i],
                          help="„Handinstanz“: die Instanz der Stücke 1 bis 4 (6 Kunden, Kapazität 7). „Kleine Karte“: ganze Koordinaten 0 bis 16, Nachfragen 1 bis 4. Die beiden anderen: Karte 0 bis 100, Nachfragen 1 bis 10; „In Gruppen“: drei Häufungen von Kunden.")
    hand = int(family) == C.HAND_FAMILY
    if hand:
        st.caption("Bei der Handinstanz gelten Kunden, Depot, Zielroutenzahl und Auslastung nicht (n = 6); der Seed legt nur die Eintreffensreihenfolge fest.")
    n = st.slider("Kunden n", *bounds("n_slider"), key="n_slider", help=f"Live gerechnet wird bis n = {C.LIVE_N_MAX}; darüber zeigt die App die vorberechneten Bänder. Bei der Handinstanz gilt n = 6.")
    depot = st.selectbox("Lage des Depots", list(range(len(C.DEPOTS))), key="depot_select", format_func=lambda i: C.DEPOTS[i])
    routes = st.slider("Zielroutenzahl", *bounds("routes_slider"), key="routes_slider", help="Legt zusammen mit der Auslastung die Kapazität fest.")
    fill = st.slider("Auslastung (%)", *bounds("fill_slider"), step=C.FILL_STEP, key="fill_slider", help="Kapazität = aufgerundet Gesamtnachfrage geteilt durch (Zielroutenzahl mal Auslastung).")
    seed = st.number_input("Zufalls-Seed der Instanz und der Eintreffensreihenfolge", *bounds("seed_input"), key="seed_input", step=1, help="Der Seed legt die Instanz fest (außer bei der Handinstanz) und die Reihenfolge, in der die Kunden eintreffen.")
    st.button("🎲 Neue Instanz generieren", width="stretch", on_click=randomize_seed)

sync_query_params({"n_slider": int(n), "family_select": int(family), "depot_select": int(depot), "routes_slider": int(routes), "fill_slider": int(fill), "seed_input": int(seed),
                   "known_select": int(known), "policy_select": int(policy), "window_slider": int(window)})

settings = Settings(int(n), int(family), int(depot), int(routes), int(fill), int(seed), int(known), int(policy), int(window))
n_inst = 6 if hand else int(n)
live_ok = n_inst <= C.LIVE_N_MAX
live = _live(settings) if live_ok else None
sel = C.LIVE_POLICIES[int(policy)]

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis: ein Tag mit eintreffenden Aufträgen")
if live is not None:
    s_sel = live.streams[sel]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Referenz" + (" (exakt)" if live.inst.n <= C.EXACT_MAX else " (beste Lösung der Seite)"), de(live.reference), delta="Referenz", delta_color="off")
    m2.metric(policy_name(sel) + (f" (k = {int(window)})" if sel == "SPLITK" else ""), de(s_sel.cost), delta=f"{round(s_sel.cost, 2) - round(live.reference, 2):+.2f} gegen Referenz".replace(".", ","), delta_color="inverse")
    m3.metric("Planänderungen", str(s_sel.total_changes), delta=f"{de(s_sel.total_changes / s_sel.arrivals, 1) if s_sel.arrivals else '0,0'} je Eintreffen", delta_color="off")
    m4.metric("Routen am Ende", str(len(s_sel.routes)), delta=f"Offline-Plan {de(live.offline)}", delta_color="off")
    st.caption(f"{live.inst.n} Kunden, Kapazität {live.inst.capacity}, Gesamtnachfrage {sum(live.inst.demand)}; {live.n0} bekannt, {s_sel.arrivals} treffen ein (Seed {int(seed)}). Alle Aufträge treffen vor der Abfahrt ein, ohne Zeitachse.")
else:
    st.info(f"Live gerechnet wird nur bis {C.LIVE_N_MAX} Kunden. Für {n_inst} Kunden zeigt die App die vorberechneten Bänder (Experiment „Kosten gegen Änderungen“).")
st.download_button("📄 Ergebnis als PDF", data=build_pdf(settings, live), file_name="neue-auftraege.pdf", mime="application/pdf", key="pdf_download")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Neu-Split nach jedem Auftrag oder im Sammelfenster?")
if live is not None:
    kind, text = verdict_live(live)
    getattr(st, kind)(text)

st.markdown("---")

# --- Experiment 1 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Ein Eintreffen von Hand")
st.caption("Derselbe alte Plan (der des Neu-Split-Laufs nach den vorigen Eintreffen), der neue Kunde einmal in die Routen eingefügt, einmal in die Riesentour mit Neu-Split. Rot umrandet: Stopps, deren Vorgänger sich ändert; orange: der neue Kunde. "
           "Die Voreinstellung ist das erste Eintreffen, bei dem die beiden Wege verschieden enden.")
if live is None or live.streams["SPLIT"].arrivals == 0:
    st.info("Für dieses Experiment braucht die App eine Instanz bis 25 Kunden, bei der mindestens ein Auftrag eintrifft.")
else:
    n_arr = live.streams["SPLIT"].arrivals
    t = int(st.slider("Eintreffen Nummer", 1, n_arr, _first_difference(settings), key=f"arrival_{n_arr}_{n_inst}_{int(seed)}_{int(known)}", help="Voreinstellung: das erste Eintreffen, bei dem die beiden Wege verschieden enden.")) if n_arr > 1 else 1
    a = _one(settings, t)
    inst = live.inst
    c0, c1, c2 = st.columns(3)
    for col, title, rts, ch_, cost in ((c0, "Alter Plan", a.old, [], a.old_cost), (c1, "Einfügen in die Routen", a.einf, changed_stops(a.old, a.einf, [a.customer]), a.einf_cost),
                                       (c2, "Einfügen in die Riesentour + Neu-Split", a.split, changed_stops(a.old, a.split, [a.customer]), a.split_cost)):
        with col:
            st.markdown(f"**{title}:** {de(cost)} ({routes_word(len(rts))}): {routes_text(rts)}")
            st.plotly_chart(build_map_changes(inst, rts, ch_, a.customer if title != "Alter Plan" else None), width="stretch", key=f"map_one_{title}")
    kind, text = verdict_one(a)
    getattr(st, kind)(text)

st.markdown("---")

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Ein Tag mit Eintreffen")
st.caption("Alle Politiken auf derselben Eintreffensreihenfolge. Oben die Länge des Plans nach jedem Eintreffen (beim Sammelfenster bleibt der Plan bis zum Fensterende stehen), unten die kumulierten Planänderungen.")
if live is None:
    st.info(f"Live nur bis {C.LIVE_N_MAX} Kunden.")
else:
    st.plotly_chart(build_stream_curves(live.streams, live.reference, C.LIVE_NAMES, C.LIVE_COLORS), width="stretch", key="curves")
    tab = ["| Politik | Endlänge | Lücke zur Referenz | Planänderungen | je Eintreffen | Routen am Ende | Routen mit geänderter Stoppmenge |", "|---|---|---|---|---|---|---|"]
    for k in C.LIVE_POLICIES:
        s_ = live.streams[k]
        mark = "**" if k == sel else ""
        name = policy_name(k) + (f" (k = {int(window)})" if k == "SPLITK" else "")
        tab.append(f"| {mark}{name}{mark} | {de(s_.cost)} | {pct(live.gap(k))} | {s_.total_changes} | {de(s_.total_changes / s_.arrivals, 2) if s_.arrivals else '–'} | {len(s_.routes)} | {s_.total_route_changes} |")
    st.markdown("\n".join(tab))
    st.caption(f"Referenz: {live.reference_label}, {de(live.reference)}; Offline-Plan (alle Kunden von Anfang an bekannt): {de(live.offline)}.")
    st.markdown(f"**Endplan: {policy_name(sel)}** ({routes_word(len(live.streams[sel].routes))}): {routes_text(live.streams[sel].routes)}")
    st.plotly_chart(build_map_changes(live.inst, live.streams[sel].routes, legend=False), width="stretch", key="map_final")

st.markdown("---")

# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Kosten gegen Änderungen")
st.caption("Feste Instanzen der Stücke 4 bis 11 und frische Instanzen (Seeds ab 200000), vorberechnet (generate_precomputed.py): ein Tag je Instanz und Eintreffensreihenfolge, ein Lauf je Politik; bis 12 Kunden gegen das exakte Optimum, darüber gegen PyVRP (5 Sekunden). "
           "Die Linien zeigen die mittlere Endlücke gegen die mittleren Planänderungen je Tag.")
b1, b2, b3 = st.columns(3)
with b1:
    band_n = int(st.radio("Kunden n", list(C.BAND_SIZES), index=1, horizontal=True, key="band_n"))
with b2:
    band_set = st.radio("Instanzen", list(C.BAND_SETS), horizontal=True, key="band_set", format_func=lambda k: {"fest": "fest (Stücke 4 bis 11)", "frisch": "frisch (Seeds ab 200000)"}[k], help="Frische Instanzen gibt es für 25 und 50 Kunden.")
with b3:
    band_share = int(st.radio("Von Anfang an bekannt (%)", list(C.KNOWN_SHARES), index=1, horizontal=True, key="band_share", help="25 und 75 % gibt es nur für die festen Instanzen mit 25 und 50 Kunden."))
stats = band_stats(band_n, band_set, band_share)
if not stats:
    st.info("Für diese Auswahl gibt es keine Bänder (frische Instanzen nur bei 25 und 50 Kunden, 25 und 75 % nur bei den festen Instanzen mit 25 und 50 Kunden).")
else:
    p = stats["policies"]
    st.plotly_chart(build_cost_changes({k: (p[k]["changes"], p[k]["mean"]) for k in C.POLICY_KEYS}), width="stretch", key="cost_changes")
    tab = ["| Politik | Endlücke: Mittel | Median | Planänderungen je Tag | je Eintreffen | Anteil am Gewinn der Neuplanung | Routen am Ende |", "|---|---|---|---|---|---|---|"]
    for k in C.POLICY_KEYS:
        q = p[k]
        tab.append(f"| **{C.POLICIES[k][0]}** | {pct(q['mean'])} | {pct(q['median'])} | {de(q['changes'], 1)} | {de(q['per_arrival'], 2)} | {pct(q['share'], 0) if q['share'] is not None else '–'} | {de(q['routes'], 1)} |")
    st.markdown("\n".join(tab))
    st.caption(f"{instances_word(stats['count'])}, im Mittel {de(stats['arrivals'], 0)} Eintreffen je Tag; Offline-Plan (alle Kunden bekannt): {pct(stats['offline'])} über der Referenz. Anteil am Gewinn: (Lücke des Einfügens − Lücke der Politik) / (Lücke des Einfügens − Lücke der Neuplanung).")
    pair = ["| Vergleich | Länge billiger / gleich / teurer | Änderungen weniger / gleich / mehr |", "|---|---|---|"]
    for a_, b_, label in (("SPLIT", "EINF", "Neu-Split gegen Einfügen"), ("SPLIT+LS", "EINF+LS", "Neu-Split + Lokalsuche gegen Einfügen + Lokalsuche"), ("SPLIT_5", "SPLIT", "Sammelfenster k = 5 gegen Neu-Split"), ("NEU", "SPLIT+LS", "Neuplanung gegen Neu-Split + Lokalsuche")):
        v = band_paired(band_n, a_, b_, band_set, band_share)
        pair.append(f"| {label} | {v['cost'][0]} / {v['cost'][1]} / {v['cost'][2]} | {v['changes'][0]} / {v['changes'][1]} / {v['changes'][2]} |")
    st.markdown("\n".join(pair))
kind, text = verdict_bands(band_n, band_set, band_share)
getattr(st, kind)(text)

st.markdown("---")

# --- Experiment 4 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Das Sammelfenster")
st.caption("Das Sammelfenster fügt alle k Aufträge ein und zerlegt dann neu. Es spart Zwischenänderungen (nach der Zählregel dieser Demo: Kunden desselben Fensters zählen nicht als geänderte Stopps), aber der Kunde erfährt erst am Fensterende, ob und wo sein Auftrag im Plan steht. **Diese Wartezeit ist hier nicht bepreist**: ohne Zeitachse bleibt die Endlänge dieselbe.")
if live is None:
    st.info(f"Live nur bis {C.LIVE_N_MAX} Kunden; für größere Instanzen zeigt die Tabelle im Experiment „Kosten gegen Änderungen“ die Fenster k = 5 und k = 10.")
else:
    ks = sorted({1, 2, 3, 5, 10, int(window)})
    rows_w = [_window(settings, k) for k in ks]
    tab = ["| Fensterbreite k | Endlänge | Planänderungen | mittlere Wartezeit bis zur Zusage (in Eintreffen) | Routen am Ende |", "|---|---|---|---|---|"]
    for r in rows_w:
        mark = "**" if r["k"] == int(window) else ""
        tab.append(f"| {mark}{r['k']}{mark} | {de(r['cost'])} | {r['changes']} | {de(r['wait'], 1)} | {r['routes']} |")
    st.markdown("\n".join(tab))
    kind, text = verdict_window(rows_w)
    getattr(st, kind)(text)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Eintreffen vor der Abfahrt, keine Zeitachse** | Die Antwortzeit des Sammelfensters ist nicht bepreist, der Endplan von Neu-Split und Sammelfenster ist derselbe; mit Fahrzeugen, die abfahren, und Fristen kann ein Fenster teuer werden | Stück 14 |
| **Keine Flottengrenze** | Der Neu-Split erhöht die Routenzahl (seine kürzere Strecke geht mit mehr Routen einher, gemessen ist nur das gemeinsame Auftreten); eine Vorrechnung mit knapper Flotte (Auslastung 98 %) zeigte keinen Unterschied in den Annahmen | Stück 3 |
| **Eine einfache Lokalsuche** | Wie sich der Gewinn je Änderung mit reicheren Nachbarschaften ändert, ist nicht gemessen | Trajektorien-Linie |
| **Ein Lauf je Politik, wenige Instanzen** | Bei 100 Kunden nur 8 Instanzen; die Eintreffensreihenfolge ist ein Zufall je Instanz | mehr Läufe |
| **Eigene Instanzen** | Eigene Karten bis 100 Kunden, nicht die EURO-NeurIPS-Instanzen | EURO Meets NeurIPS (Literatur) |
"""
)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(C.ASSUMPTIONS_MARKDOWN)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/neue-auftraege-plan-stabil-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Ein Depot $0$, Kunden $1, \dots, n$ mit Nachfragen $q_i$, Kapazität $Q$, euklidische Entfernungen $d_{ij}$. Ein Plan ist eine Menge von Routen; seine Riesentour $\sigma$ ist die Aneinanderreihung der Routen. $\operatorname{Split}(\sigma)$ ist die Länge des kürzesten Wegs im Hilfsgraphen mit den Bögen $(i, j)$, falls $\sum_{k=i+1}^{j} q_{\sigma_k} \le Q$, und den Kosten der Route $\sigma_{i+1}, \dots, \sigma_j$ (Stück 1).

| Symbol | Bedeutung |
|---|---|
| $0$, $1, \dots, n$ | Depot und Kunden |
| $q_i$, $Q$ | Nachfrage von Kunde $i$, Fahrzeugkapazität |
| $d_{ij}$ | Entfernung zwischen $i$ und $j$ (euklidisch) |
| $\sigma$ | Riesentour: die aneinandergereihten Routen des Plans |
| $u$ | der neu eintreffende Kunde |
| $p$ | Platz in der Riesentour, an den $u$ probeweise eingefügt wird |
| $\pi_x$ | Vorgänger von Stopp $x$ im Plan ($0$ für das Depot) |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/neue-auftraege-plan-stabil-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Einfügen in die Riesentour.** Trifft Kunde $u$ ein, wird $\sigma^{(p)} = (\sigma_1, \dots, \sigma_p, u, \sigma_{p+1}, \dots)$ für alle Plätze $p$ gebildet und das $p$ mit dem kleinsten $\operatorname{Split}(\sigma^{(p)})$ gewählt (Gleichstand: das kleinste $p$);
der neue Plan ist die Zerlegung dieses Splits. Die Reihenfolge von $\sigma$ ohne $u$ bleibt unverändert; nur die Schnittstellen wandern.

**Sammelfenster.** Die in einem Fenster gesammelten Aufträge werden nacheinander wie oben eingefügt; der Endplan nach einem Fenster ist der des Neu-Splits nach jedem Auftrag desselben Fensters, weil dieselben Schritte in derselben Folge laufen.

**Planänderung.** Sei $\pi_x$ der Vorgänger von Stopp $x$ in einem Plan ($0$ für das Depot). Die Planänderung zwischen altem und neuem Plan ist $\#\{x \text{ steht im Plan} :\pi^{\text{neu}}_x \ne \pi^{\text{alt}}_x\}$, ohne den neuen Kunden und ohne die Stopps, deren neuer Vorgänger der neue Kunde ist.

**Literatur.** Riesentour und Split: J. E. Beasley, „Route first–cluster second methods for vehicle routing“, Omega 11(4), 403–408 (1983): die Zerlegung einer Riesentour als kürzester Weg; Prins (2004) hat sie nach Vidal (2016, arXiv 1508.02759) als Dekodierung in einem genetischen Algorithmus benutzt.
Dynamische Tourenplanung: Pillac, Gendreau, Guéret und Medaglia, „A Review of Dynamic Vehicle Routing Problems“, CIRRELT-2011-62 (2011); Szenarioplanung: Bent und Van Hentenryck (2004), nach Pillac u. a.
EURO Meets NeurIPS: Kool u. a., „The EURO Meets NeurIPS 2022 Vehicle Routing Competition“, PMLR 220, 35–49 (2023): Tourenplanung mit Zeitfenstern, statisch und mit Aufträgen, die im Lauf des Tages eintreffen (Daten von ORTEC).
Die Demo übernimmt keine Zahl daraus.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
