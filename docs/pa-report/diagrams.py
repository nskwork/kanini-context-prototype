"""Builds the report's diagrams as SVG files in ./diagrams.

Run:  python3 diagrams.py
Needs the Poppins and Open Sans fonts installed (used to measure and wrap text).

Every diagram uses the same visual language as the deck:
  blue fill       = an agent (what KANINI would build)
  June bud fill   = a person decides
  white, grey line = staff, working by hand
  light grey fill = the payer, or another outside system
and carries its own colour key and a "Terms in this diagram" box.
All facts come from docs/pa-end-to-end/PA_END_TO_END.md and
docs/pa-integration/CONNECTORS_RESEARCH.md.
"""
import os
from html import escape
from PIL import ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "diagrams")
FONT_DIR = os.path.expanduser("~/.fonts")

INK, BLUE, BUD, MIST, GREY, MUTED, LINE, WHITE = "#231F20", "#0072B4", "#C5DD6F", "#F0F1F2", "#A9B4BE", "#6B7780", "#8A96A0", "#FFFFFF"
STYLE = {
    "agent": (BLUE, BLUE, WHITE),
    "person": (BUD, BUD, INK),
    "staff": (WHITE, GREY, INK),
    "payer": (MIST, "#D9DEE2", INK),
    "note": (WHITE, BLUE, INK),
    "plain": (WHITE, "#D9DEE2", INK),
    "data": ("#E3EEF6", BLUE, INK),
}
KEY_TEXT = {"agent": "Agent", "person": "A person decides", "staff": "Staff, by hand", "payer": "Payer or outside system", "note": "Route", "data": "The client's own data"}

_fonts = {}
def font(bold, size, head=False):
    k = (bold, size, head)
    if k not in _fonts:
        name = ("Poppins-Bold.ttf" if bold else "Poppins-Regular.ttf") if head else ("OpenSans-Bold.ttf" if bold else "OpenSans-Regular.ttf")
        _fonts[k] = ImageFont.truetype(os.path.join(FONT_DIR, name), size)
    return _fonts[k]

def wrap(text, width, size, bold=False, head=False):
    f = font(bold, size, head)
    lines = []
    for para in text.split("\n"):
        words, cur = para.split(" "), ""
        for w in words:
            t = (cur + " " + w).strip()
            if f.getlength(t) <= width or not cur:
                cur = t
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


class Diagram:
    def __init__(self, w, h, title):
        self.w, self.h, self.title, self.parts = w, h, title, []

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, t, size=18, bold=False, head=False, color=INK, anchor="start", width=None):
        lines = wrap(t, width, size, bold, head) if width else [t]
        fam = "Poppins" if head else "Open Sans"
        lh = size * 1.3
        for i, ln in enumerate(lines):
            self.add(f'<text x="{x}" y="{y + i * lh}" font-family="{fam}" font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}" text-anchor="{anchor}">{escape(ln)}</text>')
        return len(lines) * lh

    def rect(self, x, y, w, h, fill, stroke=None, rx=10, dash=False, sw=2):
        st = f'stroke="{stroke}" stroke-width="{sw}"' if stroke else 'stroke="none"'
        d = ' stroke-dasharray="8 6"' if dash else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" {st}{d}/>')

    def box(self, x, y, w, h, kind, title, body=None, tsize=19, bsize=16, align="center", dash=False):
        fill, stroke, color = STYLE[kind]
        self.rect(x, y, w, h, fill, stroke, dash=dash)
        pad = 14
        tl = wrap(title, w - 2 * pad, tsize, True, True)
        bl = wrap(body, w - 2 * pad, bsize) if body else []
        total = len(tl) * tsize * 1.25 + (8 + len(bl) * bsize * 1.3 if bl else 0)
        cy = y + (h - total) / 2 + tsize * 0.95
        ax = x + w / 2 if align == "center" else x + pad
        anc = "middle" if align == "center" else "start"
        for ln in tl:
            self.add(f'<text x="{ax}" y="{cy}" font-family="Poppins" font-size="{tsize}" font-weight="700" fill="{color}" text-anchor="{anc}">{escape(ln)}</text>')
            cy += tsize * 1.25
        cy += 8 - tsize * 0.25 + bsize * 0.95 if bl else 0
        for ln in bl:
            self.add(f'<text x="{ax}" y="{cy}" font-family="Open Sans" font-size="{bsize}" fill="{color}" text-anchor="{anc}">{escape(ln)}</text>')
            cy += bsize * 1.3

    def arrow(self, pts, label=None, color=LINE, dash=False, lpos=None, lsize=15, lcolor=None, lwidth=None, head=True):
        d = "M " + " L ".join(f"{x} {y}" for x, y in pts)
        mk = f' marker-end="url(#ah-{color[1:]})"' if head else ""
        da = ' stroke-dasharray="9 7"' if dash else ""
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2.4"{da}{mk}/>')
        if label:
            if lpos:
                lx, ly, anc = lpos
            else:
                (x1, y1), (x2, y2) = pts[0], pts[-1]
                lx, ly, anc = (x1 + x2) / 2, (y1 + y2) / 2 - 10, "middle"
            fam_color = lcolor or MUTED
            lines = wrap(label, lwidth, lsize) if lwidth else [label]
            for i, ln in enumerate(lines):
                self.add(f'<text x="{lx}" y="{ly + i * lsize * 1.25}" font-family="Open Sans" font-size="{lsize}" font-style="italic" fill="{fam_color}" text-anchor="{anc}" paint-order="stroke" stroke="{WHITE}" stroke-width="5">{escape(ln)}</text>')

    def badge(self, cx, cy, n, color=BLUE):
        self.add(f'<circle cx="{cx}" cy="{cy}" r="16" fill="{color}"/>')
        self.add(f'<text x="{cx}" y="{cy + 6}" font-family="Poppins" font-size="17" font-weight="700" fill="{WHITE if color == BLUE else INK}" text-anchor="middle">{n}</text>')

    def key(self, x, y, kinds=("agent", "person", "staff", "payer")):
        for k in kinds:
            fill, stroke, _ = STYLE[k]
            self.rect(x, y, 30, 20, fill, stroke, rx=4)
            self.text(x + 40, y + 16, KEY_TEXT[k], size=16, color=MUTED)
            x += 40 + font(False, 16).getlength(KEY_TEXT[k]) + 34

    def terms(self, x, y, w, items, cols=2):
        """'Terms in this diagram' box. Returns its height."""
        colw = (w - 40 - (cols - 1) * 30) / cols
        per = -(-len(items) // cols)
        heights = []
        for c in range(cols):
            hh = 0
            for t, d in items[c * per:(c + 1) * per]:
                hh += len(wrap(f"{t}: {d}", colw, 16)) * 16 * 1.35 + 8
            heights.append(hh)
        h = max(heights) + 58
        self.rect(x, y, w, h, MIST, None, rx=8)
        self.text(x + 20, y + 30, "Terms in this diagram", size=16, bold=True, head=True, color=MUTED)
        for c in range(cols):
            cy = y + 58
            for t, d in items[c * per:(c + 1) * per]:
                lines = wrap(f"{t}: {d}", colw, 16)
                tx = x + 20 + c * (colw + 30)
                for i, ln in enumerate(lines):
                    if i == 0 and ln.startswith(t + ":"):
                        rest = ln[len(t) + 1:]
                        self.add(f'<text x="{tx}" y="{cy}" font-family="Open Sans" font-size="16" fill="{INK}"><tspan font-weight="700" fill="{BLUE}">{escape(t)}:</tspan>{escape(rest)}</text>')
                    else:
                        self.add(f'<text x="{tx}" y="{cy}" font-family="Open Sans" font-size="16" fill="{INK}">{escape(ln)}</text>')
                    cy += 16 * 1.35
                cy += 8
        return h

    def save(self, name, h=None):
        h = h or self.h
        colors = {LINE, BLUE, INK, MUTED}
        defs = "".join(f'<marker id="ah-{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{c}"/></marker>' for c in colors)
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {h}" width="{self.w}" height="{h}"><title>{escape(self.title)}</title><defs>{defs}</defs><rect width="{self.w}" height="{h}" fill="{WHITE}"/>' + "".join(self.parts) + "</svg>"
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, name + ".svg"), "w") as f:
            f.write(svg)


W = 1600


def d1_journey():
    d = Diagram(W, 0, "The prior authorization journey")
    d.key(40, 24)
    y = 90
    # Before step 1
    d.box(40, y, 300, 150, "staff", "Before step 1", "Confirm the patient's coverage, and whether an outside company or medical group handles PA for the plan", tsize=18, bsize=15)
    steps = [
        ("1  Check", "Is PA needed for this service and this plan? What must be sent?"),
        ("2  Gather", "Collect the evidence from the chart: notes, test results, earlier treatments"),
    ]
    xs = [400, 700]
    for (t, b), x in zip(steps, xs):
        d.box(x, y, 250, 150, "agent", t, b, bsize=15)
    d.arrow([(340, y + 75), (398, y + 75)])
    d.arrow([(650, y + 75), (698, y + 75)])
    d.box(1000, y, 220, 150, "person", "A person approves", "The clinician signs the answers; staff approve sending", bsize=15)
    d.arrow([(950, y + 75), (998, y + 75)])
    d.box(1280, y, 280, 150, "agent", "3  Submit", "Send the request by the channel this payer accepts", bsize=15)
    d.arrow([(1220, y + 75), (1278, y + 75)])
    # no PA needed exit
    d.box(400, y + 230, 250, 90, "payer", "No PA needed", "The order goes ahead", tsize=17, bsize=15)
    d.arrow([(525, y + 150), (525, y + 228)], "If PA is not needed", lpos=(515, y + 200, "end"))
    # Response
    ry = y + 300
    d.box(1280, ry, 280, 130, "payer", "4  Response", "The payer approves, partly approves, denies, or asks for more", bsize=15)
    d.arrow([(1420, y + 150), (1420, ry - 2)], "The payer reviews", lpos=(1430, y + 230, "start"))
    # outcomes on one bus
    oy = ry + 230
    bus = oy - 50
    d.arrow([(1420, ry + 130), (1420, bus)], head=False)
    d.arrow([(825, bus), (1420, bus)], head=False)
    d.box(690, oy, 270, 150, "payer", "More information", "The payer asks for more documents", tsize=18, bsize=15)
    d.box(1000, oy, 240, 150, "person", "Denied", "A person decides: send again, a call with the payer's reviewer (peer-to-peer), or appeal", tsize=18, bsize=15)
    d.box(1280, oy, 280, 150, "agent", "Approved", "The authorization number is recorded for the order and must go on the claim", tsize=18, bsize=15)
    for cx in (825, 1120, 1420):
        d.arrow([(cx, bus), (cx, oy - 2)])
    # loop back to Gather
    d.arrow([(690, oy + 75), (665, oy + 75), (665, y + 175), (760, y + 175), (760, y + 152)], color=BLUE, dash=True)
    d.text(690, y + 260, "Back to step 2:", size=15, color=BLUE, bold=True)
    d.text(690, y + 282, "the agent gathers the documents,", size=15, color=BLUE)
    d.text(690, y + 302, "and a person approves them again", size=15, color=BLUE)
    oy = oy + 150 - 140
    # follow-up band
    fy = oy + 200
    d.box(40, fy, 1520, 110, "agent", "5  Follow-up, all the way through", "Track the payer's deadline (for example 72 hours if urgent, 7 days otherwise), chase the status, and prepare appeals for a person to decide", bsize=16)
    th = d.terms(40, fy + 140, 1520, [
        ("PA", "prior authorization: the payer's approval, before care, that it will pay"),
        ("Payer", "the health plan or insurer that pays for care"),
        ("Clinician", "the doctor or other professional who ordered the care"),
        ("Peer-to-peer", "a call between the ordering clinician and the payer's reviewer"),
        ("Authorization number", "the payer's reference for an approval; it goes on the bill (claim)"),
        ("Claim", "the bill the clinic sends the payer after care"),
    ])
    d.h = fy + 140 + th + 30
    d.save("d01_journey")


def d2_which_route():
    d = Diagram(W, 0, "Which route is the patient's plan?")
    d.key(40, 24, ("payer", "note"))
    d.text(40, 84, "Start from the patient's plan. The route depends on who runs the plan, not on the program's name.", size=19, color=INK)
    cols = [(40, 300, "The patient's plan"), (380, 400, "Who runs it"), (820, 330, "Route today"), (1190, 370, "From 2027")]
    hy = 130
    for x, w, t in cols:
        d.text(x, hy, t, size=17, bold=True, head=True, color=MUTED)
    rows = [
        ("Medicare Advantage", "A private insurer, providing Medicare benefits", "A", "Federal deadlines already apply", "A", "Electronic PA required"),
        ("Exchange plan (healthcare.gov)", "A private insurer", "A", "Federal deadlines do not apply", "A", "Electronic PA required"),
        ("Medicaid or CHIP managed care", "A health plan, under contract to the state", "A", "Federal deadlines already apply", "A", "Electronic PA, by contract year"),
        ("State-run Medicaid or CHIP", "The state itself", "C", "State portal or paper form", "A", "Electronic PA required"),
        ("Original Medicare", "The federal government, through regional contractors (MACs)", "C", "Medicare's own process", "C", "No change"),
        ("Employer or commercial plan", "A private insurer, or the employer", "B", "Each insurer's own process", "B", "Only state rules change"),
    ]
    y0, rh, gap = 150, 100, 18
    for i, (plan, who, rt, rtn, r27, r27n) in enumerate(rows):
        y = y0 + i * (rh + gap)
        d.box(40, y, 300, rh, "payer", plan, tsize=18)
        d.box(380, y, 400, rh, "plain", who, tsize=16)
        d.box(820, y, 330, rh, "note", f"Route {rt}", rtn, tsize=19, bsize=15)
        d.box(1190, y, 370, rh, "note", f"Route {r27}", r27n, tsize=19, bsize=15)
        d.arrow([(340, y + rh / 2), (378, y + rh / 2)])
        d.arrow([(780, y + rh / 2), (818, y + rh / 2)])
        d.arrow([(1150, y + rh / 2), (1188, y + rh / 2)])
    cy = y0 + 6 * (rh + gap) + 20
    d.text(40, cy, "How a request travels on each route (the format each payer accepts)", size=19, bold=True, head=True)
    cards = [
        ("Route A: plans under the federal ePA rule", "From 2027: the payer's own electronic system (CRD, DTR, PAS), reached from the EHR. Until a payer is ready: its website, fax, or an X12 278 request."),
        ("Route B: employer and commercial plans", "No single format. Mostly the payer's own website form; also an X12 278 request through a clearinghouse, fax or phone. Each payer asks for its own documents."),
        ("Route C: government programs run directly", "Original Medicare: upload to esMD through an approved handler, a contractor portal, fax or mail. State Medicaid: the state's portal or a paper form."),
    ]
    cw = (1520 - 40) / 3
    for i, (t, b) in enumerate(cards):
        d.box(40 + i * (cw + 20), cy + 20, cw, 190, "note", t, b, tsize=18, bsize=16, align="left")
    th = d.terms(40, cy + 240, 1520, [
        ("Route", "how a request travels to the payer"),
        ("Medicare Advantage", "private plans that provide Medicare benefits"),
        ("Original Medicare", "Medicare run directly by the federal government"),
        ("MAC", "Medicare Administrative Contractor, Medicare's regional reviewer"),
        ("Managed care", "a private health plan that runs Medicaid or CHIP for a state"),
        ("CHIP", "the Children's Health Insurance Program"),
        ("ePA", "electronic prior authorization, sent from system to system"),
        ("Federal deadlines", "decide within 72 hours if urgent, 7 days otherwise (CMS-0057-F)"),
        ("X12 278", "the standard electronic PA request, sent through a clearinghouse"),
        ("esMD", "Medicare's system for receiving requests and records"),
    ])
    d.h = cy + 240 + th + 30
    d.save("d02_which_route")


def d3_requirements():
    d = Diagram(W, 0, "How the clinic knows what each payer needs")
    d.key(40, 24, ("agent", "person", "payer", "data"))
    d.text(40, 84, "Each payer asks for different documents. Where that information comes from depends on the route.", size=19)
    cw, gap = 480, 40
    xs = [40 + i * (cw + gap) for i in range(3)]
    heads = ["Route A: the payer says so itself", "Route B: each payer publishes its own rules", "Route C: Medicare publishes fixed lists"]
    for x, t in zip(xs, heads):
        d.text(x, 140, t, size=19, bold=True, head=True, color=BLUE)
    y1, y2, y3, h = 170, 380, 590, 150
    d.box(xs[0], y1, cw, h, "payer", "The payer's check service (CRD)", "When the order is signed, it answers: is PA needed, and which documents are required")
    d.box(xs[0], y2, cw, h, "payer", "The payer's form (DTR)", "The payer's own questions for this service, sent to the EHR")
    d.box(xs[1], y1, cw, h, "payer", "Payer documents", "Lists of services that need PA, medical policies, and licensed criteria such as InterQual or MCG")
    d.box(xs[1], y2, cw, h, "data", "The client's rule store", "A reviewed copy of each payer's rules, with sources, kept up to date")
    d.box(xs[2], y1, cw, h, "payer", "Medicare's published rules", "Program lists of services that need PA, and regional coverage rules (LCDs)")
    d.box(xs[2], y2, cw, h, "data", "The client's rule store", "Holds every Medicare PA program; the prototype already does this")
    labels = [("The form follows the answer", None), ("Reviewed and loaded", None), ("Reviewed and loaded", None)]
    for x, (l, _) in zip(xs, labels):
        d.arrow([(x + cw / 2, y1 + h + 2), (x + cw / 2, y2 - 4)], l, lpos=(x + cw / 2 + 12, y1 + h + 35, "start"))
    for i, x in enumerate(xs):
        d.arrow([(x + cw / 2, y2 + h + 2), (x + cw / 2, y3 - 4)])
    d.box(40, y3, 1520, 120, "agent", "Check and Gather agent", "Uses whichever source applies, then matches the patient's chart against the list of required documents and flags what is missing")
    d.box(40, y3 + 150, 1520, 100, "person", "When the payer's answer and the rule store disagree", "The payer's answer decides. The difference is flagged to a person and to whoever keeps the rules, for example after a payer changes its policy", tsize=18, bsize=16)
    th = d.terms(40, y3 + 280, 1520, [
        ("CRD", "Coverage Requirements Discovery: the payer's service that says whether PA is needed"),
        ("DTR", "Documentation Templates and Rules: the payer's questions, filled in from the chart"),
        ("Rule store", "the client's own reviewed copy of payer rules, with the source of each rule"),
        ("InterQual, MCG", "licensed sets of clinical criteria that many payers use"),
        ("LCD", "Local Coverage Determination: a regional Medicare coverage rule"),
        ("Chart", "the patient's record in the EHR: notes, results, earlier treatments"),
    ])
    d.h = y3 + 280 + th + 30
    d.save("d03_requirements")


def route_diagram(name, title, intro, today, cols, terms, extra=None):
    """Today row, then three lanes (clinic, agents, payer) across the five steps."""
    d = Diagram(W, 0, title)
    d.key(40, 24)
    d.text(40, 84, intro, size=19, width=1520)
    lab, x0 = 200, 240
    cw = (1560 - x0) / 5
    bw = cw - 24
    steps = ["1  Check", "2  Gather", "3  Submit", "4  Response", "5  Follow-up"]
    y = 150
    for i, s in enumerate(steps):
        d.rect(x0 + i * cw, y, cw - 6, 40, MIST, None, rx=6)
        d.text(x0 + i * cw + (cw - 6) / 2, y + 27, s, size=18, bold=True, head=True, anchor="middle")
    ty = y + 60
    d.text(40, ty + 40, "Today", size=20, bold=True, head=True)
    d.text(40, ty + 66, "staff do the work", size=16, color=MUTED)
    for i, (kind, t, b) in enumerate(today):
        d.box(x0 + i * cw, ty, bw, 120, kind, t, b, tsize=16, bsize=15)
    ay = ty + 170
    d.text(40, ay, "With the agents", size=20, bold=True, head=True, color=BLUE)
    lanes = [("Clinic", "clinician and staff"), ("Agents", ""), ("Payer", "")]
    lh, ly0 = 190, ay + 20
    for j, (ln, sub) in enumerate(lanes):
        yy = ly0 + j * lh
        d.rect(40, yy, 1520, lh - 10, MIST if j != 1 else "#E3EEF6", None, rx=6)
        d.text(56, yy + lh / 2 - 8, ln, size=19, bold=True, head=True, color=BLUE if j == 1 else INK)
        if sub:
            d.text(56, yy + lh / 2 + 16, sub, size=15, color=MUTED)
    bh = 120
    def lane_y(j):
        return ly0 + j * lh + (lh - 10 - bh) / 2
    for i, col in enumerate(cols):
        x = x0 + i * cw
        for j, key in enumerate(("clinic", "agent", "payer")):
            if key in col:
                kind, t, b = col[key]
                d.box(x, lane_y(j), bw, bh, kind, t, b, tsize=16, bsize=14)
        for (a, bkey, label) in col.get("arrows", []):
            ja, jb = ("clinic", "agent", "payer").index(a), ("clinic", "agent", "payer").index(bkey)
            ax = x + bw / 2 + (-30 if ja < jb else 30)
            y1 = lane_y(ja) + (bh if ja < jb else 0)
            y2 = lane_y(jb) + (0 if ja < jb else bh)
            if abs(ja - jb) == 2:
                if ja < jb:
                    d.add(f'<line x1="{ax}" y1="{y1 + 2}" x2="{ax}" y2="{lane_y(1)}" stroke="{BLUE}" stroke-width="2.4"/>')
                    d.arrow([(ax, lane_y(1) + bh), (ax, y2 - 3)], color=BLUE)
                else:
                    d.add(f'<line x1="{ax}" y1="{y1 - 2}" x2="{ax}" y2="{lane_y(1) + bh}" stroke="{BLUE}" stroke-width="2.4"/>')
                    d.arrow([(ax, lane_y(1)), (ax, y2 + 3)], color=BLUE)
            else:
                d.arrow([(ax, y1 + (2 if ja < jb else -2)), (ax, y2 + (-3 if ja < jb else 3))], color=BLUE)
            if abs(ja - jb) == 2:
                gy1 = lane_y(1) + bh if ja < jb else lane_y(0) + bh
                gy2 = lane_y(2) if ja < jb else lane_y(1)
                mid = (gy1 + gy2) / 2 + 5
            else:
                mid = (y1 + y2) / 2 + 5
            d.add(f'<text x="{ax + (-8 if ja < jb else 8)}" y="{mid}" font-family="Open Sans" font-size="14" font-style="italic" fill="{BLUE}" text-anchor="{"end" if ja < jb else "start"}" paint-order="stroke" stroke="#FFFFFF" stroke-width="4">{escape(label)}</text>')
        if i < 4:
            d.arrow([(x + bw + 2, lane_y(1) + bh / 2), (x + cw - 3, lane_y(1) + bh / 2)], color=BLUE)
    yend = ly0 + 3 * lh
    if extra:
        yend = extra(d, yend + 10, x0, cw, bw)
    th = d.terms(40, yend + 20, 1520, terms)
    d.h = yend + 20 + th + 30
    d.save(name)


def d4_route_a():
    route_diagram("d04_route_a", "Route A: plans under the federal ePA rule",
        "Medicare Advantage, exchange plans and Medicaid managed care plans, and from 2027 state-run Medicaid and CHIP. From 1 January 2027 the EHR and the payer's system talk directly, though not every payer will be ready on day one. Drugs are not covered yet.",
        [("staff", "Staff, by hand", "Look up the payer's PA list online"),
         ("staff", "Staff, by hand", "Copy chart notes into the payer's form"),
         ("staff", "Staff, by hand", "Send by website, fax or X12 278"),
         ("payer", "The payer", "Replies by letter or website, with a reason"),
         ("staff", "Staff, by hand", "Watch the 72-hour and 7-day deadlines")],
        [
            {"clinic": ("staff", "Order signed", "in the EHR"),
             "agent": ("agent", "Asks the payer", "whether PA is needed"),
             "payer": ("payer", "Check service (CRD)", "Answers: PA needed? Which documents?"),
             "arrows": [("clinic", "agent", "order"), ("agent", "payer", "question"), ("payer", "agent", "answer")]},
            {"clinic": ("person", "Clinician", "checks and signs the answers"),
             "agent": ("agent", "Fills the form", "from the chart; flags gaps"),
             "payer": ("payer", "Payer's form (DTR)", "The questions for this service"),
             "arrows": [("payer", "agent", "form"), ("agent", "clinic", "draft answers")]},
            {"clinic": ("person", "Staff approve", "sending the request"),
             "agent": ("agent", "Sends the request", "to the payer's system"),
             "payer": ("payer", "Request system (PAS)", "Receives the request"),
             "arrows": [("clinic", "agent", "approval"), ("agent", "payer", "request")]},
            {"clinic": ("staff", "Decision shown", "in the EHR, or a work list"),
             "agent": ("agent", "Records the decision", "and any reason"),
             "payer": ("payer", "Decides", "within 72 hours or 7 days; not required for exchange plans"),
             "arrows": [("payer", "agent", "decision"), ("agent", "clinic", "result")]},
            {"clinic": ("person", "A person decides", "on any denial or request"),
             "agent": ("agent", "Tracks deadlines", "answers requests; drafts appeals"),
             "payer": ("payer", "May ask for more", "documents (CDex)"),
             "arrows": [("payer", "agent", "request"), ("agent", "clinic", "draft")]},
        ],
        [("CRD", "the payer's check service: is PA needed, and what must be sent"),
         ("DTR", "the payer's form, filled in from the chart"),
         ("PAS", "the payer's system that receives the request and returns the decision"),
         ("CDex", "the standard a payer uses to ask for, and receive, more documents"),
         ("X12 278", "the standard electronic PA request, used until a payer's ePA is live"),
         ("Work list", "the agent's own list, used where the EHR does not accept the decision")])


def d5_route_b():
    route_diagram("d05_route_b", "Route B: employer and commercial plans",
        "No federal ePA rule covers these plans, so each insurer sets its own process. Most requests go through payer websites, fax and phone. Federal law for employer plans (ERISA) and state laws set the deadlines.",
        [("staff", "Staff, by hand", "Read each payer's own rules"),
         ("staff", "Staff, by hand", "Collect the evidence each payer wants"),
         ("staff", "Staff, by hand", "Type into payer websites (16 min each)"),
         ("payer", "The payer", "Replies by website, letter or call"),
         ("staff", "Staff, by hand", "Chase status and watch deadlines")],
        [
            {"clinic": ("staff", "Order signed", "in the EHR"),
             "agent": ("agent", "Checks the rule store", "is PA needed for this payer?"),
             "payer": ("payer", "Payer's rules", "lists and policies, loaded in advance"),
             "arrows": [("clinic", "agent", "order"), ("payer", "agent", "rules")]},
            {"clinic": ("person", "Clinician", "checks the evidence"),
             "agent": ("agent", "Matches the chart", "to the payer's document list"),
             "arrows": [("agent", "clinic", "evidence found")]},
            {"clinic": ("person", "Staff approve", "and send any website or fax package"),
             "agent": ("agent", "Sends X12 278", "or builds a package for staff"),
             "payer": ("payer", "Clearinghouse", "relays it; or website, fax"),
             "arrows": [("clinic", "agent", "approval"), ("agent", "payer", "request")]},
            {"clinic": ("staff", "Status shown", "in a work list"),
             "agent": ("agent", "Reads the reply", "routes requests for more"),
             "payer": ("payer", "Replies", "by the same channel"),
             "arrows": [("payer", "agent", "reply"), ("agent", "clinic", "result")]},
            {"clinic": ("person", "A person decides", "on any denial"),
             "agent": ("agent", "Tracks deadlines", "ERISA or state; drafts appeals"),
             "payer": ("payer", "Appeals", "internal, then outside review"),
             "arrows": [("agent", "clinic", "draft"), ("clinic", "payer", "appeal")]},
        ],
        [("ERISA", "federal law for employer plans: 72 hours if urgent, 15 days otherwise"),
         ("Clearinghouse", "a company that relays electronic requests between clinics and payers"),
         ("Package", "a finished request that staff upload to a website or fax; no bots are used"),
         ("Rule store", "the client's reviewed copy of each payer's rules, with sources"),
         ("Document list", "the evidence a payer's policy asks for, for this service"),
         ("Outside review", "an independent review after the plan's own appeal")])


def d6_route_c():
    def medicaid(d, y, x0, cw, bw):
        d.text(40, y + 30, "State-run Medicaid, until it moves to Route A in 2027", size=19, bold=True, head=True)
        d.box(x0, y + 50, 2 * cw - 24, 100, "staff", "Staff, by hand", "Use the state's portal or a paper form (California calls it a TAR)", tsize=16, bsize=15, align="left")
        d.box(x0 + 2 * cw, y + 50, cw - 24, 100, "agent", "Agent", "Prepares the package for staff", tsize=16, bsize=15)
        d.box(x0 + 3 * cw, y + 50, 2 * cw - 24, 100, "payer", "The state", "Decides within 72 hours or 7 days; a denial can go to a state fair hearing", tsize=16, bsize=15, align="left")
        return y + 160
    route_diagram("d06_route_c", "Route C: government programs run directly",
        "Original Medicare uses PA only for listed services. Requests go to Medicare's upload system (esMD) through an approved handler, outside the EHR. State-run Medicaid follows its own process until 2027.",
        [("staff", "Staff, by hand", "Check Medicare's PA lists and rules"),
         ("staff", "Staff, by hand", "Collect the records the checklist needs"),
         ("staff", "Staff, online", "Upload through an esMD handler or portal"),
         ("payer", "Contractor (MAC)", "Sends a decision and tracking number"),
         ("staff", "Staff, by hand", "Resend if not approved")],
        [
            {"clinic": ("staff", "Order signed", "in the EHR"),
             "agent": ("agent", "Checks every program", "for this service, state and date"),
             "payer": ("payer", "Medicare's lists", "programs and coverage rules (LCDs)"),
             "arrows": [("clinic", "agent", "order"), ("payer", "agent", "rules")]},
            {"clinic": ("person", "Clinician", "checks the evidence"),
             "agent": ("agent", "Matches the chart", "to the program checklist"),
             "arrows": [("agent", "clinic", "evidence found")]},
            {"clinic": ("person", "Staff approve", "sending the request"),
             "agent": ("agent", "Sends through esMD", "via an approved handler"),
             "payer": ("payer", "Contractor (MAC)", "receives the request"),
             "arrows": [("clinic", "agent", "approval"), ("agent", "payer", "request")]},
            {"clinic": ("staff", "Number added", "to the claim"),
             "agent": ("agent", "Saves the number", "the tracking number"),
             "payer": ("payer", "Decides", "mostly within 7 days"),
             "arrows": [("payer", "agent", "decision"), ("agent", "clinic", "number")]},
            {"clinic": ("person", "A person decides", "whether to send again"),
             "agent": ("agent", "Drafts a resubmission", "and tracks validity"),
             "payer": ("payer", "No appeal yet", "only after a claim is denied"),
             "arrows": [("agent", "clinic", "draft"), ("clinic", "payer", "resend")]},
        ],
        [("esMD", "Medicare's system for receiving requests and records"),
         ("Handler", "an approved company that connects a provider to esMD (CMS lists 18)"),
         ("MAC", "Medicare Administrative Contractor, Medicare's regional reviewer"),
         ("LCD", "Local Coverage Determination, a regional Medicare coverage rule"),
         ("Tracking number", "the number on Medicare's decision; it must go on the claim"),
         ("TAR", "Treatment Authorization Request, California Medicaid's PA form")],
        extra=medicaid)



def d7_full_flow():
    d = Diagram(W, 0, "One request from start to finish")
    d.key(40, 24)
    d.text(40, 84, "Which agent does each step, what passes between them, and the three points where a person decides.", size=19)
    lanes = [("Clinic", "clinician and staff"), ("Agents", ""), ("Payer", "")]
    ly0, lh = 120, 200
    for j, (n, sub) in enumerate(lanes):
        yy = ly0 + j * lh
        d.rect(40, yy, 1520, lh - 10, MIST if j != 1 else "#E3EEF6", None, rx=6)
        d.text(56, yy + 90, n, size=19, bold=True, head=True, color=BLUE if j == 1 else INK)
        if sub:
            d.text(56, yy + 114, sub, size=15, color=MUTED)
    bh, bw = 120, 205
    def ly(j):
        return ly0 + j * lh + (lh - 10 - bh) / 2
    xs = [210, 435, 660, 885, 1110, 1335]
    d.box(xs[0], ly(1), bw, bh, "agent", "1  Check", "Check and Gather agent", tsize=17, bsize=14)
    d.box(xs[1], ly(1), bw, bh, "agent", "2  Gather", "Check and Gather agent", tsize=17, bsize=14)
    d.box(xs[2], ly(0), bw, bh, "person", "A person approves", "Clinician signs; staff approve sending", tsize=16, bsize=14)
    d.box(xs[3], ly(1), bw, bh, "agent", "3  Submit", "Submit agent", tsize=17, bsize=14)
    d.box(xs[4], ly(2), bw, bh, "payer", "4  Response", "The payer decides", tsize=17, bsize=14)
    d.box(xs[5], ly(1), 225, bh, "agent", "5  Follow-up", "Response and Follow-up agent", tsize=17, bsize=14)
    d.badge(xs[2] + 14, ly(0) + 14, 1, BLUE)
    d.arrow([(xs[0] + bw + 2, ly(1) + 60), (xs[1] - 3, ly(1) + 60)], color=BLUE)
    d.arrow([(xs[1] + bw / 2, ly(1)), (xs[1] + bw / 2, ly(0) + 60), (xs[2] - 3, ly(0) + 60)], "evidence and draft answers", color=BLUE, lpos=(xs[1] + bw / 2 + 8, ly(1) - 30, "start"), lcolor=BLUE)
    d.arrow([(xs[2] + bw + 2, ly(0) + 60), (xs[3] + bw / 2, ly(0) + 60), (xs[3] + bw / 2, ly(1) - 3)], "approval", color=BLUE, lpos=(xs[3] + bw / 2 + 8, ly(0) + 150, "start"), lcolor=BLUE)
    d.arrow([(xs[3] + bw / 2, ly(1) + bh), (xs[3] + bw / 2, ly(2) + 60), (xs[4] - 3, ly(2) + 60)], "request", color=BLUE, lpos=(xs[3] + bw / 2 + 8, ly(2) + 40, "start"), lcolor=BLUE)
    d.arrow([(xs[4] + bw + 2, ly(2) + 60), (xs[5] + 112, ly(2) + 60), (xs[5] + 112, ly(1) + bh + 3)], "the answer", color=BLUE, lpos=(xs[4] + bw + 66, ly(2) + 46, "middle"), lcolor=BLUE)
    # outcomes
    oy = ly0 + 3 * lh + 40
    d.text(40, oy, "What happens next, by the payer's answer", size=19, bold=True, head=True)
    cw = (1520 - 40) / 3
    outs = [
        ("agent", "Approved", "The Response and Follow-up agent records the authorization number for the order, so it goes on the claim."),
        ("payer", "More information", "The payer asks for more documents. The work goes back to step 2, and a person approves what is sent."),
        ("person", "Denied", "A person decides: send again, a call with the payer's reviewer (peer-to-peer), or an appeal. The agent drafts; the person chooses."),
    ]
    for i, (k, t, b) in enumerate(outs):
        d.box(40 + i * (cw + 20), oy + 20, cw, 150, k, t, b, tsize=18, bsize=15, align="left")
    d.badge(40 + cw + 20 + cw - 20, oy + 40, 2, BLUE)
    d.badge(40 + 2 * (cw + 20) + cw - 20, oy + 40, 3, BLUE)
    py = oy + 200
    d.box(40, py, 1520, 90, "plain", "The three points where a person decides", "1  Before anything is sent.   2  Before more documents are sent.   3  On every denial. No adverse decision is fully automated.", tsize=17, bsize=16)
    th = d.terms(40, py + 120, 1520, [
        ("Check and Gather agent", "finds out if PA is needed and collects the evidence"),
        ("Submit agent", "sends the request by the channel this payer accepts"),
        ("Response and Follow-up agent", "reads the answer, tracks deadlines, drafts appeals"),
        ("Peer-to-peer", "a call between the ordering clinician and the payer's reviewer"),
        ("Authorization number", "the payer's reference for an approval"),
        ("Claim", "the bill the clinic sends the payer after care"),
    ])
    d.h = py + 120 + th + 30
    d.save("d07_full_flow")


def d8_agents():
    d = Diagram(W, 0, "A set of agents on one platform")
    d.key(40, 24, ("agent", "person", "staff", "payer", "data"))
    d.text(40, 84, "Each agent has one job and can be offered on its own. An orchestrator runs them in order; a person approves before anything is sent.", size=19, width=1520)
    y0 = 150
    d.text(40, y0, "Ways in", size=18, bold=True, head=True, color=MUTED)
    d.text(380, y0, "What runs the steps", size=18, bold=True, head=True, color=MUTED)
    d.text(720, y0, "The agents", size=18, bold=True, head=True, color=MUTED)
    d.text(1290, y0, "Payer channels", size=18, bold=True, head=True, color=MUTED)
    ys = [y0 + 20 + i * 150 for i in range(4)]
    plugs = [("An app in the EHR", "SMART app; CDS Hooks where the EHR offers it"), ("An EHR with its own ePA", "FHIR API"), ("Billing or front desk", "REST API"), ("An AI assistant", "MCP server")]
    for (t, b), y in zip(plugs, ys):
        d.box(40, y, 290, 120, "payer", t, b, tsize=17, bsize=15)
        d.arrow([(330, y + 60), (378, y + 60)])
    oh = ys[-1] + 120 - ys[0]
    d.rect(380, ys[0], 290, oh, BLUE, BLUE)
    d.text(525, ys[0] + 45, "Orchestrator", size=22, bold=True, head=True, color=WHITE, anchor="middle")
    d.text(525, ys[0] + 80, "Runs the agents in order", size=16, color=WHITE, anchor="middle")
    d.text(525, ys[0] + 102, "for each request, on one", size=16, color=WHITE, anchor="middle")
    d.text(525, ys[0] + 124, "case record", size=16, color=WHITE, anchor="middle")
    d.box(400, ys[0] + oh - 150, 250, 130, "person", "A person approves", "before anything is sent, and on every denial", tsize=17, bsize=15)
    agents = [
        ("agent", "Check and Gather", "Takes in: the order, the chart, the payer's rules. Gives back: is PA needed, the evidence, the payer's form filled in"),
        ("agent", "Submit", "ePA when the payer offers it; otherwise X12 278, a portal package, fax, or esMD for Original Medicare"),
        ("agent", "Response and Follow-up", "Reads the decision, tracks deadlines, answers requests for more documents, drafts appeals"),
        ("agent", "Review (health plans only)", "Approves clear cases and sends the rest to a clinician. Never denies on its own"),
    ]
    for (k, t, b), y in zip(agents, ys):
        d.box(720, y, 520, 120, k, t, b, tsize=17, bsize=14, align="left", dash=(t.startswith("Review")))
        d.arrow([(670, y + 60), (718, y + 60)])
    chans = [("Payer's ePA system", "CRD, DTR and PAS"), ("Clearinghouse", "X12 278 request"), ("Medicare esMD", "through an approved handler"), ("Website or fax", "a package staff send")]
    for i, (t, b) in enumerate(chans):
        y = ys[0] + i * 150
        d.box(1290, y, 270, 120, "payer", t, b, tsize=17, bsize=15)
    d.arrow([(1240, ys[1] + 60), (1265, ys[1] + 60), (1265, ys[0] + 60), (1288, ys[0] + 60)], color=BLUE)
    for i in range(1, 4):
        d.arrow([(1265, ys[1] + 60), (1265, ys[0] + i * 150 + 60), (1288, ys[0] + i * 150 + 60)], color=BLUE)
    by = ys[-1] + 160
    d.rect(380, by, 1180, 150, "#E3EEF6", BLUE)
    d.text(400, by + 34, "Shared by all agents", size=18, bold=True, head=True, color=BLUE)
    base = [("Payer settings and rules", "routes, the rule store, payer connection points"), ("Audit log", "every step, every approval, kept at least six years"), ("Add-ons", "such as reading faxed or scanned documents; a person checks the result")]
    for i, (t, b) in enumerate(base):
        x = 400 + i * 390
        d.text(x, by + 72, t, size=16, bold=True)
        d.text(x, by + 96, b, size=15, width=360)
    th = d.terms(40, by + 180, 1520, [
        ("Orchestrator", "the part that runs the agents in order for each request"),
        ("SMART app", "an app that opens inside the EHR, with the patient already selected"),
        ("CDS Hooks", "lets the EHR call the agent at the moment an order is signed"),
        ("FHIR API, REST API", "ways for other systems to call the agents"),
        ("MCP server", "an interface that AI assistants can call"),
        ("Rule store", "the client's reviewed copy of payer rules, with sources"),
        ("Audit log", "a permanent record of what each agent did and who approved it"),
        ("Portal package", "a finished request that staff upload to a payer's website"),
    ])
    d.h = by + 180 + th + 30
    d.save("d08_agents")


def d9_connections():
    d = Diagram(W, 0, "How the agents connect today")
    d.key(40, 24, ("agent", "payer", "data"))
    d.text(40, 84, "What exists today on each side, from the separate connectors research (status 2 December 2026).", size=19)
    lx, lw, mx, mw, rx, rw = 40, 560, 650, 300, 1000, 560
    top = 140
    d.text(lx, top, "EHR side", size=20, bold=True, head=True, color=BLUE)
    d.text(rx, top, "Payer side", size=20, bold=True, head=True, color=BLUE)
    ehr = [
        ("An app inside the EHR (SMART)", "Offered in some form by all seven major EHRs checked"),
        ("Order-time check (CDS Hooks)", "Confirmed only for Epic so far; not verified for the others"),
        ("Switched on per client", "Registered with each EHR vendor, then switched on by each hospital or practice; some charge fees or need a contract"),
        ("Writing the decision back", "Possible through FHIR on some EHRs; others are read-only, so the agents keep a work list"),
    ]
    pay = [
        ("Payer ePA systems", "Arriving around 1 January 2027, unevenly; no central list of connection points yet"),
        ("Clearinghouses (X12 278)", "Working today; they already reach many payers"),
        ("Medicare esMD", "Through one of 18 CMS-listed handlers; CMS no longer runs its own"),
        ("Testing", "Free ONC Inferno test kits, and WEDI's directory of payer test points"),
    ]
    rh, gap = 130, 20
    for i, (t, b) in enumerate(ehr):
        d.box(lx, top + 20 + i * (rh + gap), lw, rh, "payer", t, b, tsize=17, bsize=15, align="left")
    for i, (t, b) in enumerate(pay):
        d.box(rx, top + 20 + i * (rh + gap), rw, rh, "payer", t, b, tsize=17, bsize=15, align="left")
    th_ = 4 * rh + 3 * gap
    d.rect(mx, top + 20, mw, th_, BLUE, BLUE)
    d.text(mx + mw / 2, top + 20 + th_ / 2 - 20, "PA agents", size=24, bold=True, head=True, color=WHITE, anchor="middle")
    d.text(mx + mw / 2, top + 20 + th_ / 2 + 12, "the same agents,", size=16, color=WHITE, anchor="middle")
    d.text(mx + mw / 2, top + 20 + th_ / 2 + 34, "whichever way in", size=16, color=WHITE, anchor="middle")
    for i in range(4):
        cy = top + 20 + i * (rh + gap) + rh / 2
        d.arrow([(lx + lw + 2, cy), (mx - 3, cy)], color=BLUE)
        d.arrow([(mx + mw + 2, cy), (rx - 3, cy)], color=BLUE)
    y = top + 20 + th_ + 30
    d.box(40, y, 1520, 100, "data", "What this means for a pilot", "Start with a SMART app, add order-time checks where the EHR supports them, reach payers through a clearinghouse until their ePA systems are live, and test against Inferno and WEDI now", tsize=17, bsize=16)
    th = d.terms(40, y + 130, 1520, [
        ("SMART", "the standard for apps that open inside the EHR"),
        ("CDS Hooks", "lets the EHR call a service when an order is signed"),
        ("FHIR", "the standard for exchanging health data between systems"),
        ("Clearinghouse", "a company that relays electronic requests to payers"),
        ("esMD handler", "an approved company that connects providers to Medicare's esMD"),
        ("Inferno", "free test kits from ONC, the federal health IT office"),
        ("WEDI", "an industry group that publishes a directory of payer test points"),
        ("Work list", "the agents' own list, used where the EHR will not take the decision"),
    ])
    d.h = y + 130 + th + 30
    d.save("d09_connections")


def d10_build_run():
    d = Diagram(W, 0, "Build time and run time")
    d.key(40, 24, ("agent", "staff", "payer", "data"))
    d.text(40, 84, "KANINI Context tells the team what a PA agent must do. Once released, the agents run only on the client's own data.", size=19)
    top = 140
    d.rect(40, top, 620, 560, MIST, None)
    d.text(70, top + 40, "Build time", size=21, bold=True, head=True, color=BLUE)
    d.box(70, top + 70, 560, 190, "payer", "KANINI Context", "Regulations (for example the federal PA rule), standards (CRD, DTR, PAS), patterns and quality gates. It tells the team: a PA agent must implement CRD, DTR and PAS, keep an audit log, and let a person approve", tsize=19, bsize=15)
    d.arrow([(350, top + 262), (350, top + 318)], "guides", lpos=(362, top + 296, "start"))
    d.box(70, top + 320, 560, 180, "staff", "The team that builds the agents", "Designs, builds and tests the agents against what KANINI Context requires", tsize=19, bsize=15)
    rx = 820
    d.rect(rx, top, 740, 560, MIST, None)
    d.text(rx + 30, top + 40, "Run time, in the client's own environment", size=21, bold=True, head=True, color=BLUE)
    d.rect(rx + 30, top + 70, 300, 450, BLUE, BLUE)
    d.text(rx + 180, top + 110, "PA agents", size=20, bold=True, head=True, color=WHITE, anchor="middle")
    for i, t in enumerate(["Check and Gather", "Submit", "Response and Follow-up", "Review (health plans)"]):
        d.box(rx + 50, top + 140 + i * 92, 260, 76, "note", t, tsize=16)
    res = [("data", "Client's rule store", "or a search index (RAG): the client's own ground truth"), ("payer", "The EHR", "orders and the chart"), ("payer", "Payer systems", "ePA, X12 278 and esMD")]
    for i, (k, t, b) in enumerate(res):
        y = top + 80 + i * 150
        d.box(rx + 400, y, 310, 120, k, t, b, tsize=17, bsize=15)
        d.arrow([(rx + 332, y + 60), (rx + 398, y + 60)], color=BLUE)
    d.arrow([(632, top + 380), (rx + 28, top + 380)], "release", color=BLUE, lpos=(740, top + 365, "middle"), lcolor=BLUE, lsize=18)
    for k, t in enumerate(["Nothing flows back.", "The agents never", "call KANINI Context,", "and no patient data", "goes to KANINI."]):
        d.text(740, top + 420 + k * 22, t, size=14, bold=(k == 0), anchor="middle", color=INK)
    th = d.terms(40, top + 590, 1520, [
        ("KANINI Context", "KANINI's build-time library of rules, standards, patterns and quality gates"),
        ("Build time", "when the agents are designed, built and tested"),
        ("Run time", "when the deployed agents handle real requests"),
        ("Rule store", "the client's reviewed copy of payer rules, with sources"),
        ("RAG", "a search index the agents can look things up in"),
        ("Release", "the tested agents, handed to the client to run"),
    ])
    d.h = top + 590 + th + 30
    d.save("d10_build_run")


def d11_personas():
    d = Diagram(W, 0, "The same agents for a clinic or a health plan")
    d.key(40, 24, ("agent", "person", "payer"))
    d.text(40, 84, "A setting chooses whose side the agents work for. The clinic side comes first; the health-plan side can follow on the same platform.", size=19, width=1520)
    top = 150
    d.text(330, top, "For a clinic (provider)", size=19, bold=True, head=True, color=BLUE)
    d.text(970, top, "For a health plan (payer)", size=19, bold=True, head=True, color=BLUE)
    rows = [
        ("Check and Gather", "Finds out if PA is needed and collects the evidence from the chart", "Tells clinics whether PA is needed and which documents to send (its CRD and DTR services)"),
        ("Submit", "Sends the request by each payer's channel", "Receives requests through the plan's own ePA system (PAS)"),
        ("Response and Follow-up", "Tracks deadlines, answers requests for more, drafts appeals", "Asks clinics for more documents (CDex) and tracks its own decision deadlines"),
        ("Review", "Not used", "Approves clear cases and sends the rest to a clinician"),
    ]
    rh, gap = 120, 18
    for i, (a, c, p) in enumerate(rows):
        y = top + 20 + i * (rh + gap)
        d.box(40, y, 250, rh, "agent", a, tsize=17)
        d.box(330, y, 600, rh, "payer" if c != "Not used" else "plain", c, tsize=16)
        d.box(970, y, 590, rh, "payer", p, tsize=16)
    y = top + 20 + 4 * (rh + gap) + 10
    d.box(40, y, 1520, 150, "person", "Limits on the Review agent", "It may approve, but it never denies on medical necessity. For Medicare Advantage, a physician or other qualified professional must review such a denial (42 CFR 422.566(d)), and each decision must rest on the patient's own case. California, Maryland and Nebraska also limit the use of AI in these decisions, and Arizona requires a medical director to review each such denial personally.", tsize=18, bsize=16, align="left")
    th = d.terms(40, y + 180, 1520, [
        ("Provider", "the clinic or hospital that gives the care"),
        ("Payer", "the health plan that pays for it"),
        ("Medical necessity", "whether a service is needed for the patient's condition"),
        ("CRD, DTR, PAS", "the payer's check service, form, and request system"),
        ("CDex", "the standard a payer uses to ask for more documents"),
        ("42 CFR 422.566(d)", "the federal rule on who must review Medicare Advantage denials"),
    ])
    d.h = y + 180 + th + 30
    d.save("d11_personas")


if __name__ == "__main__":
    for fn in (d1_journey, d2_which_route, d3_requirements, d4_route_a, d5_route_b, d6_route_c, d7_full_flow, d8_agents, d9_connections, d10_build_run, d11_personas):
        fn()
    print("Diagrams written to", OUT)
