"""PDF-Export des aktuellen Tages (fpdf2). Kernschriften sind latin-1: Umlaute gehen, Sonderzeichen werden ersetzt."""

from __future__ import annotations

from fpdf import FPDF

import nas_constants as C
from nas_evaluation import Settings, build_instance, changes_word, de, pct, policy_name

_REPLACE = {"→": "->", "–": "-", "—": "-", "−": "-", "≤": "<=", "≥": ">=", "·": "*", "×": "x", "„": '"', "“": '"', "²": "2", "λ": "lambda", "‖": "|", "←": "<-", "✔": "x"}


def _s(text) -> str:
    out = str(text).replace("**", "").replace("`", "")
    for old, new in _REPLACE.items():
        out = out.replace(old, new)
    return out.encode("latin-1", "replace").decode("latin-1")


def build_pdf(s: Settings, live) -> bytes:
    inst = build_instance(s)
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 9, _s("Neue Aufträge: Neu-Split oder Einfügen"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    where = "Handinstanz (6 Kunden)" if s.family == C.HAND_FAMILY else f"{s.n} Kunden, Karte: {C.FAMILIES[s.family]}, Depot: {C.DEPOTS[s.depot].lower()}, Zielroutenzahl {s.routes}, Auslastung {s.fill} %"
    pdf.multi_cell(0, 5, _s(f"{where}, Seed {s.seed}. Kapazität {inst.capacity}, Gesamtnachfrage {sum(inst.demand)}. Alles simuliert. Eintreffen vor der Abfahrt, ohne Zeitachse."), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    if live is not None:
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 7, _s(f"{live.n0} von {inst.n} Kunden bekannt, {len(live.order) - live.n0} treffen ein"), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(0, 5, _s(f"Referenz: {live.reference_label}, {de(live.reference)}. Offline-Plan (alle bekannt): {de(live.offline)}."), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)
        widths = (80, 28, 28, 24)
        pdf.set_font("Helvetica", "B", 9)
        for w, h in zip(widths, ("Politik", "Endlänge", "Lücke", "Änderungen")):
            pdf.cell(w, 6, _s(h), border=1)
        pdf.ln()
        pdf.set_font("Helvetica", "", 9)
        for k in C.LIVE_POLICIES:
            sm = live.streams[k]
            name = policy_name(k) + (f" (k = {s.window})" if k == "SPLITK" else "")
            for w, v in zip(widths, (name, de(sm.cost), pct(live.gap(k)), str(sm.total_changes))):
                pdf.cell(w, 5.5, _s(v), border=1)
            pdf.ln()
    else:
        pdf.multi_cell(0, 5, _s(f"Über {C.LIVE_N_MAX} Kunden zeigt die App nur die vorberechneten Bänder."), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.set_font("Helvetica", "I", 8)
    pdf.multi_cell(0, 4, _s("Änderung: Zahl der schon geplanten Stopps, deren Vorgänger sich ändert. Das Sammelfenster bepreist die Antwortzeit nicht. Quelle: neue-auftraege-split-demo, Sebastian Hanisch."), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
