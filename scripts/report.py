"""Build the illustrated report from a checked study and local figures.

Requires ReportLab. No network, TeX, browser or native observation files.
The output path must be unused. The default source is the embedded study.
"""

from __future__ import annotations

import argparse
import io
import json
import math
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
W, H = A4
L, R = 44, W - 44
SPAN = R - L
DARK = "#101920"
INK = "#132936"
GREY = "#495F6E"
TEAL = "#006960"
MINT = "#88EDDC"
RUST = "#9D3D27"
GOLD = "#975618"
PAPER = "#FAFBF9"
MUTED = "#ACBFCA"
LINE = "#CDD9DA"
LIGHT = "#E7F3F0"
WHITE = "#FFFFFF"
REG = "Helvetica"
BOLD = "Helvetica-Bold"


def check(test, reason):
    if not test:
        raise ValueError(reason)


def lines(text, width, size=11, font=REG):
    return simpleSplit(text, font, size, width)


class Book:
    def __init__(self, data):
        self.data = data
        self.r = data["results"]
        self.q = data["checks"]
        self.buffer = io.BytesIO()
        self.c = canvas.Canvas(self.buffer, pagesize=A4, invariant=1, pageCompression=1)
        self.c.setTitle("LEVIATHAN | What a measurement can change")
        self.c.setAuthor("LEVIATHAN contributors")
        self.c.setSubject("Extreme waves, information limits and decisions under uncertainty")
        self.no = 0

    def rect(self, x, y, width, height, color):
        self.c.setFillColor(HexColor(color))
        self.c.rect(x, H - y - height, width, height, stroke=0, fill=1)

    def line(self, x, y, x2, y2, color=LINE, weight=0.65):
        self.c.setStrokeColor(HexColor(color))
        self.c.setLineWidth(weight)
        self.c.line(x, H - y, x2, H - y2)

    def dot(self, x, y, r, color):
        self.c.setFillColor(HexColor(color))
        self.c.circle(x, H - y, r, stroke=0, fill=1)

    def text(self, x, y, txt, size=10.5, color=INK, font=REG, align="left", width=None):
        value = str(txt)
        value.encode("cp1252")
        length = stringWidth(value, font, size)
        left = x - ({"left": 0, "right": 1, "center": 0.5}[align]) * length
        check(
            0 <= left
            and left + length < W + 0.5
            and y < H - 5
            and y > 0
            and (width is None or length <= width + 1),
            f"Page {self.no} text {value} exceeds {width} at {x, y}. Width {length:.1f}",
        )
        self.c.setFont(font, size)
        self.c.setFillColor(HexColor(color))
        self.c.drawString(left, H - y, value)

    def paragraph(
        self, y, txt, width=SPAN, x=L, size=11, color=GREY, leading=15.5, font=REG, until=770
    ):
        for row in lines(txt, width, size, font):
            check(y <= until, f"Page {self.no} overrun {y} > {until} at {row}")
            self.text(x, y, row, size, color, font, width=width)
            y += leading
        return y

    def picture(self, file, x, y, width, ratio):
        self.c.drawImage(
            str(ROOT / "docs" / "figures" / file),
            x,
            H - y - width * ratio,
            width,
            width * ratio,
            mask="auto",
        )

    def chapter(self, topic, title, deck, source):
        self.no += 1
        self.c.bookmarkPage("p" + str(self.no))
        self.c.addOutlineEntry(title, "p" + str(self.no))
        self.rect(0, 0, W, H, PAPER)
        self.line(L, 36, L + 18, 36, TEAL, 3)
        self.text(L + 28, 39, "LEVIATHAN", 10, INK, BOLD)
        self.text(R, 39, topic.upper(), 9, TEAL, BOLD, "right")
        self.line(L, 55, R, 55)
        self.text(L, 100, title, 25, INK, BOLD, width=SPAN)
        self.paragraph(126, deck, size=12, leading=16.5, until=161)
        self.line(L, 785, R, 785)
        self.text(L, 805, source, 8.4, GREY, width=SPAN - 52)
        self.text(R, 806, f"{self.no:02d}", 10, INK, BOLD, "right")

    def head(self, y, txt):
        self.text(L, y, txt, 14, INK, BOLD, width=SPAN)

    def note(self, y, title, body, max_y=767):
        rows = lines(body, SPAN - 34, 10.6)
        ht = 48 + 14.5 * len(rows)
        check(y + ht <= max_y, f"Page {self.no} note ends at {y + ht}")
        self.rect(L, y, SPAN, ht, LIGHT)
        self.rect(L, y, 2.5, ht, TEAL)
        self.text(L + 16, y + 21, title, 11, TEAL, BOLD, width=SPAN - 34)
        self.paragraph(
            y + 40, body, width=SPAN - 34, x=L + 16, size=10.6, leading=14.5, until=max_y - 6
        )

    def table(self, y, headers, rows, widths, dy=29, size=10.2, highlight=None):
        check(abs(sum(widths) - 1) < 1e-6, "column fractions must sum to 1")
        check(y + dy * (len(rows) + 1) < 775, "table extends into footer")
        for i, values in enumerate([headers, *rows]):
            row = y + i * dy
            if i == 0:
                self.rect(L, row, SPAN, dy, DARK)
            elif i == highlight:
                self.rect(L, row, SPAN, dy, LIGHT)
            else:
                self.line(L, row + dy, R, row + dy, LINE, 0.55)
            cursor = L
            for j, (v, w) in enumerate(zip(values, widths, strict=True)):
                width = SPAN * w
                color = WHITE if i == 0 else TEAL if i == highlight else INK
                font = BOLD if i == 0 or j == 0 or i == highlight else REG
                self.text(
                    cursor + 9 if j == 0 else cursor + width - 9,
                    row + dy / 2 + 3.5,
                    v,
                    9.2 if i == 0 else size,
                    color,
                    font,
                    "left" if j == 0 else "right",
                    width - 16,
                )
                cursor += width

    def hero(self):
        self.no += 1
        self.c.bookmarkPage("p1")
        self.c.addOutlineEntry("What a measurement can change", "p1")
        self.rect(0, 0, W, H, DARK)
        self.line(L, 51, L + 20, 51, MINT, 3)
        self.text(L + 31, 55, "LEVIATHAN", 13, WHITE, BOLD)
        self.text(
            R, 55, "RESEARCH REPORT    /    " + self.data["version"], 9, MINT, BOLD, "right"
        )
        self.text(L, 134, "What a measurement", 39, WHITE, BOLD)
        self.text(L, 178, "can change", 39, WHITE, BOLD)
        self.paragraph(
            216,
            "Two seas give the same forecast inputs. One contains a wave almost ten metres high. How much information do we need to choose a useful action?",
            size=13.5,
            color=MUTED,
            leading=19,
            until=265,
        )
        self.picture("focus.png", 0, 280, W, 0.47)
        self.text(
            L,
            582,
            "Simulated directional waves at focus. Vertical scale exaggerated tenfold.",
            9,
            MUTED,
        )
        for i, (head, label, page) in enumerate(
            [
                ("01", "The wave a line of gauges cannot identify", "02"),
                ("02", "One bit, two commands and an unexpected consequence", "03"),
                ("03", "Design a measurement for an unfamiliar system", "07"),
                ("04", "What real observations did to the forecast", "10"),
                ("05", "The missed crest and the recording clock", "14"),
                ("06", "What a timing change costs under uncertainty", "18"),
                ("07", "When a sensor move creates a new conflict", "23"),
            ]
        ):
            y = 620 + i * 25
            self.line(L, y - 20, R, y - 20, "#2A3D45")
            self.text(L, y, head, 9, MINT, BOLD)
            self.text(L + 34, y, label, 11, WHITE, BOLD)
            self.text(R, y, page, 10, MUTED, BOLD, "right")
            self.c.linkRect(
                "", "p" + str(int(page)), (L, H - y - 7, R, H - y + 14), relative=0, thickness=0
            )
        self.text(
            L,
            802,
            "Open research software    /    Experimental results    /    No live warnings",
            10,
            MUTED,
        )
        self.c.showPage()

    def twins(self):
        t = self.r["twins"]
        self.chapter(
            "Observation",
            "Two seas, one line of gauges",
            "The same surface history can conceal different futures. The counterexample holds even for a perfect, infinitely long record of elevation along a straight line.",
            "Linear construction   /   docs/phase-twins.md   /   verification/certify.py",
        )
        self.picture("phase-twins.png", L, 173, SPAN, 688 / 1360)
        self.paragraph(
            450,
            "Same time, same coordinates and unchanged amplitudes in all 96 travelling components. The outlined point is 72 m from the gauge line. The shaded intervals contain the largest complete waves.",
            size=9.6,
            leading=13,
            until=494,
        )
        self.head(518, "What the line loses")
        self.paragraph(
            541,
            "Each direction has a partner pointing to the other side of the gauge line. Exchanging their phases changes how they add at the target. Along the line the two contributions still have exactly the same sum. In the two illustrated assignments the largest target waves measure "
            + f"{t['a']['height']:.3f} and {t['b']['height']:.3f} m.",
            until=614,
        )
        self.note(
            644,
            "The definition matters",
            "Here wave height is a crest-to-trough difference between successive upward crossings of zero. The event threshold is twice a fixed spatial reference of 4 m. A deliberate construction can refute a guarantee. It says nothing about ocean frequency.",
        )
        self.c.showPage()

    def sign(self):
        d = self.q["sign"]
        self.chapter(
            "A repeatable launch",
            "A sign can be enough to act",
            "Measure once at the start of a pilot. In a repeat of that launch, use program A for positive elevation and B for negative. At zero either works.",
            "Integer enclosure   /   docs/startup.md   /   verification/sign.py   /   verification/decision.py",
        )
        self.head(186, "Two worlds set the limit of the sensor")
        self.paragraph(
            208,
            "Each bar spans every possible report with 55 cm of error. The point is the true elevation. The cut at zero separates the two incompatible choices.",
            size=10.5,
            until=251,
        )

        def x(v):
            return L + 8 + (v + 1.25) * (SPAN - 16) / 2.5

        self.rect(L, 258, SPAN / 2, 122, "#F5E8E4")
        self.rect(W / 2, 258, SPAN / 2, 122, LIGHT)
        self.line(W / 2, 253, W / 2, 380, INK, 1.1)
        for word, act, y, color in [(1, "B", 309, RUST), (16, "A", 351, TEAL)]:
            value = sum(d["levels_um"][word]) / 2e6
            self.line(x(value - 0.55), y, x(value + 0.55), y, color, 4.5)
            self.dot(x(value), y, 5, color)
            self.text(
                x(value),
                y - 14,
                f"World {word}   /   {act} required",
                10.5,
                color,
                BOLD,
                "center",
            )
        for v in [-1, -0.5, 0, 0.5, 1]:
            self.line(x(v), 378, x(v), 385, GREY)
            self.text(x(v), 400, f"{v:g} m", 9, GREY, REG, "center")
        self.table(
            426,
            ["What must be checked", "Bound"],
            [
                [
                    "One fixed program, worst case",
                    "At least " + self.q["decision"]["floor_m_at_260ms"] + " m",
                ],
                [
                    f"Sign rule, {d['zero']['checked']:,} combinations",
                    f"At most {d['zero']['upper_um'] / 1e6:.6f} m",
                ],
                ["Joint error allowance", "At most " + d["continuous"]["upper_m"] + " m"],
            ],
            [0.65, 0.35],
            highlight=2,
        )
        self.paragraph(
            565,
            "The probe is at (336, 408) m, at time -75 s. Each program shifts the timing of 48 mode pairs by at most 260 ms. The bound covers the full temporal range at every location in a 24 m square over 36 s. A common program cannot meet this requirement.",
            until=636,
        )
        self.note(
            650,
            "Why an event forecast is harder",
            "A reading of 0.630110 m fits worlds 0 and 30 to within a millimetre. In one, an untreated wave exceeds 9.81 m. In the other the entire range stays below 6.27 m. Both permit A. This proof requires a repeated linear launch.",
        )
        self.c.showPage()

    def libraries(self):
        a, b = self.r["catalogue"], self.r["resolution"]
        self.chapter(
            "Model uncertainty",
            "Right phases, wrong outcome",
            "One extra gauge recovers every hidden assignment against a linear library. When evolution changes, the same phase labels lead to eleven wrong calls in 1,024 constructed cases.",
            "Cubic simulations   /   docs/catalogue.md   /   leviathan/resolution.py",
        )
        self.head(186, "How much error can a single gauge tolerate?")
        self.paragraph(
            208,
            "The open radius is half the closest separation between opposite outcomes. The gauge position is optimized separately for each library.",
            size=10.3,
            until=245,
        )
        all_geo = {**a["geometry"], **b["geometry"]}
        for i, (key, label) in enumerate(
            [
                ("linear", "Linear"),
                ("nonlinear", "Cubic, 64 grid"),
                ("fine", "Cubic, 96 grid"),
                ("mixed_fine", "Linear and cubic 96"),
                ("all", "All three libraries"),
            ]
        ):
            y = 268 + i * 34
            v = 100 * all_geo[key]["max_margin"]
            self.text(L, y, label, 10.2, INK, BOLD)
            self.rect(182, y - 11, 264, 13, LINE)
            self.rect(182, y - 11, 264 * v / 30, 13, TEAL if i < 3 else RUST)
            self.text(R, y, f"{v:.2f} cm", 11, INK, BOLD, "right")
        self.head(475, "When can more sensors help?")
        self.paragraph(
            499,
            "The 25 gauges observe once per second, ending 12 s before the target window opens. Under linear evolution a pair matches the full array at a radius of 34.85 cm. Adding uncertainty about evolution and resolution reduces the full-array radius to 8.11 cm. One limiting pair is the very same assignment on two grids.",
            until=585,
        )
        self.paragraph(
            594,
            "The third-order free-surface simulations use 512 mirror pairs per grid. Three labels switch from the 64 to the 96 grid. No label changes in a further 20 selected cases on the 144 grid. That last check is targeted and cannot prove convergence.",
            until=646,
        )
        self.note(
            662,
            "What this measures",
            "The radius belongs to a fixed menu of model histories and a particular sensor geometry. The small radius for mixed grids can arise from numerical uncertainty. It is not a fundamental bound on forecasting in nature.",
        )
        self.c.showPage()

    def survey(self):
        self.chapter(
            "Intervention stress",
            "Where does the wave go?",
            "A protected square is only part of the domain. Compare the same incident field before and after a change to its launch. Each cell is the tallest complete wave at one surveyed point.",
            "Matched cubic replays   /   docs/policy-stress.md   /   leviathan/spillover.py",
        )
        survey = self.q["survey"]
        case = next(
            p for p in survey["pairs"] if p["after"]["grid"] == 96 and p["after"]["word"] == 152
        )
        palette = [
            "#EAEEEA",
            "#D8E7E4",
            "#AECDC9",
            "#74B3B0",
            "#489694",
            "#237478",
            "#0B5358",
            "#183846",
            "#C86249",
            "#8B312D",
        ]
        for x, key, name in [
            (L, "before", "Untreated"),
            (W / 2 + 13, "after", "Program " + case["after"]["command"]),
        ]:
            p = case[key]
            self.text(x, 185, name, 12, INK, BOLD)
            self.text(x + 238, 185, f"{p['maximum']:.3f} m", 12, TEAL, BOLD, "right")
            for i, row in enumerate(p["height"]):
                for j, z in enumerate(row):
                    self.rect(
                        x + 9.5 * j, 201 + 9.5 * (24 - i), 9.6, 9.6, palette[min(9, int(z))]
                    )
            # The point at (168,72) is column 19, row 15 on the 24 m grid.
            self.c.setLineWidth(1.1)
            self.c.setStrokeColor(HexColor(DARK))
            self.c.rect(x + 19 * 9.5 - 1, H - 201 - 10 * 9.5 - 1, 11.5, 11.5, fill=0, stroke=1)
        for i, color in enumerate(palette):
            self.rect(L + i * 17, 458, 17, 10, color)
        self.text(L + 182, 467, "One-metre bins from 0 to 9+ m. Red starts at 8 m.", 9.5, GREY)
        self.paragraph(
            496,
            f"World 152, 96 grid. At the outlined point (168, 72) m, the largest wave rises from {case['before']['height'][15][19]:.3f} to {case['after']['height'][15][19]:.3f} m. None of the 625 surveyed points reached 8 m before the change. This point did afterward.",
            until=549,
        )
        self.head(573, "Two different ways a policy can fail")
        self.paragraph(
            596,
            "The earlier pilot could admit an unsafe command because a new law changed its reading. The initial sign avoids that particular ambiguity. In the 117 selected 96-grid tests of the sign rule, no inner sample reached 8 m. Nine runs still had a wave at least that high in the wider survey.",
            until=656,
        )
        self.note(
            672,
            "Limits of this comparison",
            "The simulations test selected cases and sampled points. A changed exceedance does not track a travelling crest. Unchecked combinations and the space between points remain unresolved.",
        )
        self.c.showPage()

    def placement(self):
        data = self.q["redeploy"]
        self.chapter(
            "Design after failure",
            "The cost of keeping the first sensor",
            "Keep the inner guarantee. Also forbid commands that created a new wider exceedance in five selected worlds. Leave the launch unchanged when both commands would make matters worse.",
            "Continuous position proof   /   docs/secondary-risk.md   /   verification/redeploy.py",
        )
        self.head(192, "Which layout can meet both requirements?")
        rows = []
        for label, k, count in [
            ("Original plus two", "retained", 3),
            ("Two relocated probes", "relocated", 2),
        ]:
            radius = data[k]["twice_radius_um"] / 20000
            rows.append([label, count, f"{radius:.5f} cm"])
        self.table(
            212,
            ["Fixed layout at startup", "Sensors", "Open error radius"],
            rows,
            [0.48, 0.2, 0.32],
            33,
            highlight=2,
        )
        self.paragraph(
            340,
            "The error allowance is 55 cm per reading. Both designs work. Every single probe misses at least one conflict. If the original probe stays, no single additional point anywhere in the tank can resolve all remaining conflicts.",
            until=395,
        )
        self.head(426, "Why searching a grid was not enough")
        self.paragraph(
            450,
            "The calculation covers the space between grid points over 294,912 cells. In every cell the checker identifies worlds that share a possible reading and cannot share an action. For the original probe plus one more, the largest required second-reading spread is at most "
            + data["primary"]["additional_gap_upper_m"]
            + " m. The two error allowances together cover 1.10 m.",
            until=534,
        )
        self.head(568, "When the correct action is to do nothing")
        self.paragraph(
            592,
            "In world 399, program A introduced two surveyed exceedances and B introduced one. The revised design therefore has to admit an unchanged launch. It cannot remove the hazards that were already there.",
            until=644,
        )
        self.note(
            659,
            "A limited claim",
            "The sensor counts are exact for the stored commands and these six exclusions. The numerical survey that motivated the exclusions covers particular places and simulated cases. It cannot establish maritime safety.",
        )
        self.c.showPage()

    def conflicts(self):
        self.chapter(
            "Design for a decision",
            "Why pairs can miss the danger",
            "A structure can be tuned to three natural frequencies. A periodic force can make each setting resonate. The task is to keep steady displacement amplitude below one.",
            "Steady forced oscillator   /   docs/structure.md   /   verification/resonance.py",
        )
        data = self.q["oscillator"]["witnesses"]
        for j, n in enumerate(["Low", "Mid", "High"]):
            self.text(230 + j * 125, 196, n, 10.5, INK, BOLD, "center")
        for i, row in enumerate(data):
            y = 212 + i * 61
            self.text(L, y + 23, "Drive " + str(i + 1), 12, INK, BOLD)
            self.text(L, y + 40, row["parameters"][0] + " rad / unit time", 9.4, GREY)
            for j, s in enumerate(row["loss"]):
                z = float(s.split("..")[0])
                x = 170 + j * 125
                self.rect(x, y, 120, 55, "#F5E8E4" if z >= 1 else LIGHT)
                self.text(
                    x + 60, y + 34, f"{z:.3f}", 17, RUST if z >= 1 else TEAL, BOLD, "center"
                )
        self.paragraph(
            421,
            "Lower bounds rounded for display. Each drive rules out one setting. Every pair shares an acceptable third setting, yet the three drives together have no common action.",
            size=10,
            until=473,
        )
        self.head(505, "An actual shared report")
        self.paragraph(
            528,
            "Force measurements of 0.90, -0.575 and -0.73 can come from all three drives at the first three offered sample times. The absolute error allowance is 0.25 per reading. No decision rule can guarantee success using these three values. A later sample resolves the conflict.",
            until=602,
        )
        self.note(
            629,
            "The general test",
            "List each smallest group of worlds with no acceptable common action. At least one selected measurement must separate every such group. If one sensor can be lost, each group needs two distinct separators. The designer searches for the cheapest panel meeting those conditions.",
        )
        self.c.showPage()

    def refine(self):
        self.chapter(
            "Unfamiliar cases",
            "What a clean score can hide",
            "Three designs face the same 1,000 new simulated drives. Each uses the least expensive reading by tick six. Count abstentions and broken bounds alongside failures.",
            "Controlled transfer   /   docs/structure.md   /   scripts/transfer.py   /   verification/continuum.py",
        )
        models = self.q["transfer"]["results"]
        rows = []
        for key, label in [
            ("resonance", "Three drives"),
            ("bands", "Continuous, fixed phase"),
            ("drift", "Continuous, variable phase"),
        ]:
            s = models[key]["test"]
            rows.append(
                [
                    label,
                    s["totals"]["passed"],
                    s["totals"]["outside"],
                    s["totals"]["failed"],
                    s["escaped"],
                ]
            )
        self.table(
            188,
            ["Model", "Pass", "Outside", "Fail", "Escaped"],
            rows,
            [0.435, 0.13, 0.15, 0.115, 0.17],
            35,
            highlight=3,
        )
        self.paragraph(
            356,
            "An escaped bound means even the observed lower loss exceeded the predicted upper loss. This count can overlap a pass. The fixed-phase model appeared to succeed in every case, yet broke its own bounds 19 times.",
            until=420,
        )
        self.head(446, "Can an earlier reading suffice?")
        self.paragraph(
            470,
            "A coarse representation split drive frequency into 100 bands. It appeared to require a cost-three instrument by tick three. However, sensor value and response depend on the same force amplitude. The coarse boxes allowed impossible combinations.",
            until=537,
        )
        self.paragraph(
            552,
            "The algorithm examined only cells in a counterexample. Eight subdivisions recovered the cheaper cost-two sensor. A second calculation verified every band and a direct threshold proof confirmed the result at zero phase.",
            until=615,
        )
        s = self.q["refinement"]["transfer"]["totals"]
        self.note(
            638,
            "A falsification outside that assumption",
            f"With the initial phase allowed to vary, the early design passed {s['passed']} trials, made {s['failed']} wrong choices and abstained {s['outside']} times. The later measurement works across the whole bounded family. The oscillator is idealized and has no switching transient.",
        )
        self.c.showPage()

    def laws(self):
        q = self.q
        self.chapter(
            "Mechanism search",
            "A test to separate rival laws",
            "One power comparison leaves four laws tied. A repeated measurement at the same two powers cannot distinguish them. The useful next step is to change the launch.",
            "Synthetic intensities   /   docs/mechanisms.md   /   docs/response.md   /   docs/phase-masks.md",
        )
        self.head(189, "Which rule survives a second test?")
        seq = [
            (
                "80",
                "Candidate terms",
                "Combine intensity powers, spatial derivatives and scaling with input power.",
            ),
            (
                "4",
                "Tied descriptions",
                "Fit a single pair of powers and retain nearly indistinguishable responses.",
            ),
            (
                "1",
                "Selected term",
                "Rank new launches by predicted separation, noise amplification and cost. Measure the response before fitting again.",
            ),
        ]
        for i, (n, name, description) in enumerate(seq):
            y = 227 + i * 81
            self.text(L, y + 23, n, 28, TEAL, BOLD)
            self.text(L + 78, y + 2, name, 12, INK, BOLD)
            self.paragraph(
                y + 20,
                description,
                width=SPAN - 78,
                x=L + 78,
                size=10.5,
                leading=14,
                until=y + 60,
            )
            if i < 2:
                self.line(L + 78, y + 62, R, y + 62)
        self.head(487, "A deceptive change of phase")
        self.paragraph(
            511,
            "Switching media defeats the simple fit. A more general comparison reconstructs response intervals at 21 intensity levels using "
            + str(q["response"]["selected"]["pairs"])
            + " pairs of powers, even with one arbitrary bad pair under the stated error contract. But an error in launch phase can impersonate another response law.",
            until=592,
        )
        self.paragraph(
            610,
            "Four controlled phase settings are necessary and sufficient in the local measurement model. The arithmetic check ranks "
            + str(q["mask_check"]["full_rank"])
            + " full-rank choices. Slight changes in the prepared phase can still destroy the guarantee.",
            until=668,
        )
        self.note(
            680,
            "What the learner discovered",
            "These experiments recover and challenge laws in controlled synthetic media. They do not identify a previously unknown mechanism in the observed ocean.",
        )
        self.c.showPage()

    def crest(self):
        case = self.r["cases"]["cases"][1]
        self.chapter(
            "Observed displacement",
            "The crest the model missed",
            "The only qualifying wave in three Australian test days was recorded at Tweed. A five-second rolling forecast almost completely missed its crest.",
            "Datawell via waveTools, MIT   /   Derived pair means   /   docs/field-instruments.md",
        )
        self.head(186, "Vertical motion near the measured crest")

        def x(t):
            return L + 34 + (t + 18) * (SPAN - 49) / 36

        def y(z):
            return 324 - z * 54

        for v in [-2, -1, 0, 1, 2]:
            self.line(x(-18), y(v), x(18), y(v), LINE, 0.6 if v else 1.2)
            self.text(L + 20, y(v) + 3, f"{v:g}", 9, GREY, REG, "right")
        for v in (-18, -9, 0, 9, 18):
            self.text(x(v), 453, f"{v:+} s" if v else "0 s", 9, GREY, REG, "center")
        for row, color in [
            (case["predictions_mean"]["raw_vector"][3], RUST),
            (case["heave_mean"], TEAL),
        ]:
            pts = [
                (x(t), y(h))
                for i, h in enumerate(row)
                if abs(t := (i + case["offset"]) / case["display_rate"]) <= 18
            ]
            for a, b in zip(pts, pts[1:], strict=False):
                self.line(*a, *b, color, 1.7)
        self.text(L, 480, "Observed pair means (m)", 10, TEAL, BOLD)
        self.text(R, 480, "Rolling 5.08 s prediction (m)", 10, RUST, BOLD, "right")
        self.paragraph(
            509,
            "The graph averages adjacent observations for display. At the native crest time, the elevation was "
            + f"{case['stats']['peak']:.3f} m. The three-channel forecast gave {case['crest_predictions']['raw_vector'][3]:.3f} m at 5.08 s and {case['crest_predictions']['raw_vector'][0]:.3f} m at 1.17 s. A sequence of rolling predictions uses a new history for each point.",
            until=574,
        )
        self.paragraph(
            591,
            "The complete wave measured 3.379 m, or 2.20 times the preceding 30-minute reference. In a separate Yura gauge trial, two extra instruments reduced overall five-second error from 0.736 to 0.586 m. The improvement disappeared by 30 seconds.",
            until=659,
        )
        self.note(
            680,
            "Two different questions",
            "A reduction in average displacement error can coexist with a missed rare crest. This selected event cannot estimate a warning rate.",
        )
        self.c.showPage()

    def clocks(self):
        self.chapter(
            "Instrument timing",
            "A forecast can arrive too late",
            "Two examples contain four moving buoys with different clocks. A nominal five-second prediction can refer to a time before the newest input sample.",
            "The Next Wave examples, CC0   /   docs/array-clocks.md   /   verification/clocks.py",
        )
        self.head(196, "Targets earlier than the newest input")
        for j, (label, n, m) in enumerate([("Example 1", 132, 176), ("Example 2", 174, 232)]):
            y = 244 + 73 * j
            self.text(L, y, label, 11, INK, BOLD)
            self.rect(L + 95, y - 14, 281, 18, LINE)
            self.rect(L + 95, y - 14, 281 * n / m, 18, RUST)
            self.text(R, y, f"{n} of {m}", 12, INK, BOLD, "right")
        timing = self.r["timing"]
        self.text(L, 406, f"{timing['negative']} of {timing['rows']}", 38, INK, BOLD)
        self.paragraph(
            434,
            "The count concerns targets in these two recordings under the checked clock interpretation. It does not establish that a particular model used future information in other experiments.",
            until=488,
        )
        self.head(517, "Reconstruct a common issue time")
        self.paragraph(
            542,
            "Match the processed heave to the original instrument samples. Recover acquisition times using each device counter and its GPS observations. Identify the last available input across all devices before computing the target lead. Compare methods on exactly the same eligible origins.",
            until=618,
        )
        self.note(
            640,
            "What still has to be measured",
            "Acquisition time is only the beginning. A deployed system also needs the end of its averaging window, reception and processing times, failure handling and the time needed to act. Archive labels do not supply those guarantees.",
        )
        self.c.showPage()

    def alerts(self):
        methods = self.r["primary"]["tests"]["transfer"]["methods"]
        self.chapter(
            "Unseen stations",
            "Too few events caught",
            "Three held-out Queensland stations provide 81,237 half-hour opportunities. The target is a future report with maximum height at least twice its significant height.",
            "Queensland Coastal Data System, CC BY 4.0   /   docs/forecast-trials.md   /   verification/alerts.py",
        )
        rows = []
        for k, name in [
            ("equation", "Discovered equation"),
            ("logistic", "Logistic model"),
            ("boosted", "Boosted trees"),
            ("rayleigh", "Rayleigh control"),
            ("persistence", "Persistence"),
        ]:
            score = methods[k]
            a = score["alerts"]["7"]
            rows.append(
                [
                    name,
                    f"{score['log_loss']:.5f}",
                    f"{100 * score['average_precision']:.2f}%",
                    f"{a['hits']:,}",
                    f"{a['false']:,}",
                ]
            )
        self.table(
            189,
            ["Method", "Log loss", "Avg. precision", "Hits", "False"],
            rows,
            [0.335, 0.165, 0.22, 0.125, 0.155],
            32,
            highlight=1,
        )
        self.paragraph(
            410,
            "Lower log loss and higher average precision are better. Each method has its own cutoff fitted on an earlier period for a target budget of one false alert per 336 eligible opportunities. Actual false calls vary substantially after transfer.",
            until=475,
        )
        self.head(510, "What the selected equation missed")
        self.text(L, 565, "23 / 4,261", 34, RUST, BOLD)
        self.text(R, 565, "223 false calls", 17, INK, BOLD, "right")
        self.paragraph(
            593,
            "The equation detected about 0.54% of positive windows. It missed 4,238. A better probability score than the historical base rate is insufficient for useful alerts. The simple logistic model and boosted trees obtained lower losses.",
            until=646,
        )
        self.note(
            668,
            "Window labels are not storm counts",
            "Neighboring reports can describe the same weather system. The nominal one-hour offset between report labels does not establish an hour of warning before the first high wave.",
        )
        self.c.showPage()

    def field(self):
        self.chapter(
            "Information and delay",
            "When is waiting useful?",
            "Two paired-station experiments predict reported significant height one hour later. A third test asks whether the earlier records are a reliable catalogue of later decisions.",
            "Queensland and Marine Institute, CC BY 4.0   /   docs/coast.md   /   docs/amets.md   /   docs/panel-trial.md",
        )
        self.head(185, "Root mean square error in centimetres")
        self.table(
            202,
            ["Comparison", "Reference", "With update"],
            [
                ["Caloundra, local vs directional pair", "6.774", "6.527"],
                ["AMETS B, immediate vs wait 5 min", "17.020", "16.764"],
                ["AMETS B, 3 min transmission delay", "17.020", "17.013"],
            ],
            [0.57, 0.2, 0.23],
            33,
        )
        self.paragraph(
            366,
            "A simpler paired model came close at Caloundra. At the Irish site, waiting helped chiefly when it delivered a newer observation. The clocks at the other berth allowed no such improvement. The reporting delays in this analysis are scenarios.",
            until=429,
        )
        self.head(461, "Can a table of earlier cases guide later decisions?")
        rows = []
        for k, name in [
            ("amets_a", "A, three-report mean"),
            ("amets_b", "B, all four readings"),
        ]:
            t = self.q["panel"]["sites"][k]["scores"]
            p = t["planned"]
            b = t["planned_matched_persistence"]
            rows.append(
                [
                    name,
                    f"{p['issued']:,}",
                    f"{p['outside']:,}",
                    p["missed"] + p["unnecessary"],
                    b["missed"] + b["unnecessary"],
                ]
            )
        self.table(
            480,
            ["Berth and rule", "Issued", "Outside", "Errors", "Persistence"],
            rows,
            [0.34, 0.15, 0.16, 0.15, 0.2],
            31,
        )
        self.paragraph(
            600,
            "The comparison counts a miss at 4 m or higher or an unnecessary precaution at 3 m or lower. Persistence uses the same issued cases. At B even the design period could not be fully separated, so the four-reading result is a fallback.",
            until=655,
        )
        self.note(
            671,
            "Later months are a real challenge",
            "Many reports fell outside the historical intervals. Both rules made more errors than persistence. No operational decision threshold follows.",
        )
        self.c.showPage()

    def hidden_crest(self):
        from math import cos, pi, sin

        self.chapter(
            "Sampling",
            "The crest between readings",
            "Three sample rates agree. A wave in the prepared sea still crosses 8 m. One extra measurement settles the question for a class of smooth signals.",
            "Simulated histories   /   docs/between-samples.md   /   verification/between.py",
        )
        series = self.q["trace"]
        check(series["hz"] == 512, "unexpected trace cadence")
        levels = series["elevation_nm"]
        trough = levels[236 * 64]
        q = self.q["between"]
        self.text(L, 190, "CREST RELATIVE TO 8 M ABOVE THE 11.5 S TROUGH", 9, TEAL, BOLD)
        self.text(R, 190, "Micrometres", 9, GREY, REG, "right")
        x0 = L + 42
        x1 = R - 13
        start = 198 * 64
        indices = range(start - 2, start + 12)

        def x(i):
            return x0 + (i - start + 2) * (x1 - x0) / 13

        def height(i, other):
            u = (i - start) / 512
            return (levels[i] - trough - 8000000000) / 1000 - (
                500 * sin(8 * pi * u) * cos(4 * pi * u / 19) if other else 0
            )

        def y(h):
            return 220 + (100 - h) * 162 / 500

        for t in [-400, -300, -200, -100, 0, 100]:
            self.line(x0, y(t), x1, y(t), INK if t == 0 else LINE, 1 if t == 0 else 0.6)
            self.text(x0 - 9, y(t) + 3, str(t), 9, GREY, REG, "right")
        for i in list(indices)[::3]:
            self.text(x(i), 399, f"{1000 * (i - start) / 512:.2f}", 9, GREY, REG, "center")
        for other, col in [(True, RUST), (False, TEAL)]:
            for i in list(indices)[1:]:
                self.line(
                    x(i - 1), y(height(i - 1, other)), x(i), y(height(i, other)), col, 1.8
                )
                self.dot(x(i), y(height(i, other)), 1.8, col)
        ix = q["extra_index"]
        self.dot(x(start), y(height(start, False)), 4, INK)
        self.dot(x(ix), y(height(ix, False)), 4, TEAL)
        self.text(x(start) + 8, y(height(start, False)) + 17, "Same reading", 9, INK, BOLD)
        self.text(x(ix), y(height(ix, False)) - 10, "One extra read", 9, TEAL, BOLD, "center")
        self.text(x1, 415, "Milliseconds after 6.75 s", 9, GREY, REG, "right")
        self.dot(L + 4, 435, 3, TEAL)
        self.text(L + 14, 438, "Prepared wave", 9, INK, BOLD)
        self.dot(L + 119, 435, 3, RUST)
        self.text(L + 129, 438, "Alternative with identical 8 Hz observations", 9, INK, BOLD)
        self.paragraph(
            461,
            "The dots use a 512 Hz grid to illustrate the profiles. A separate proof bounds the full wave over continuous time. The threshold line uses one fixed trough reading in both profiles.",
            size=10.2,
            leading=14.2,
            until=505,
        )
        self.table(
            513,
            ["Sampling", "Measured maximum", "Conclusion from samples"],
            [
                ["8, 16 and 32 Hz", "7.999935 m", "Below 8 m on these grids"],
                ["64 Hz", "8.000021 m", "Above 8 m"],
                ["8 Hz plus one reading", "8.000040 m or more", "Exceedance proved"],
            ],
            [0.29, 0.29, 0.42],
            highlight=3,
        )
        self.note(
            650,
            "A conditional result",
            "The two smooth histories fit all 289 initial observations and the same 4.2 m/s² acceleration bound. One extra level at 6.76171875 s rules out every below-limit history in this example. The assumed one-nanometre uncertainty belongs to the calculation, far beyond a buoy’s precision.",
        )
        self.c.showPage()

    def recovery(self):
        self.chapter(
            "Recorded waves",
            "Spend four more measurements",
            "Start with 26 of the 101 readings in a short record. Ask for four more. How closely can the observed maximum recover the result using all 101?",
            "Archive experiment   /   docs/sampling-trial.md   /   verification/retrieval.json",
        )
        cases = self.q["retrieval"]["files"]
        names = [
            ("spotter-2021-flt.csv", "Spotter 2021"),
            ("spotter-2024-flt.csv", "Spotter 2024"),
            ("brisbane_4183_2020-06-01.csv", "Brisbane"),
            ("tweed_2487_2020-06-01.csv", "Tweed"),
            ("tweedheads_4225_2020-06-01.csv", "Tweed Heads"),
        ]
        self.head(193, "Mean absolute error on the recorded grid")
        for j, (name, col) in enumerate(
            [("Uniform", GREY), ("Turning points", RUST), ("Natural spline", TEAL)]
        ):
            self.rect(L + 145 * j, 211, 9, 9, col)
            self.text(L + 145 * j + 15, 219, name, 9, INK, BOLD)
        self.text(R, 219, "cm", 9, GREY, REG, "right")
        for i, (key, label) in enumerate(names):
            top = 243 + 61 * i
            row = cases[key]
            self.text(L, top + 12, label, 10.5, INK, BOLD)
            self.text(L, top + 27, f"{row['eligible']:,} blocks", 9.3, GREY)
            for j, (method, col) in enumerate(
                [("uniform", GREY), ("turning", RUST), ("spline", TEAL)]
            ):
                value = row["methods"][method]["mae_m"] * 100
                self.rect(L + 112, top + 13 * j, 324 * value / 20, 8, col)
                self.text(R, top + 8 + 13 * j, f"{value:.2f}", 9.4, col, BOLD, "right")
            self.line(L, top + 47, R, top + 47)
        self.paragraph(
            560,
            "A cubic spline selected the most informative readings on average in each file. It beat a fourth comparison, bisection, too. None of its estimated values entered the measured wave. The score uses only the recovered readings.",
            until=616,
        )
        self.note(
            640,
            "Where the strong example failed",
            "Turning points found the hidden crest in one step on page 14. On these 8,700 blocks, a local curvature check with the same assumed acceleration and 5 mm error left 8,693 cases open. Seven contradicted the assumptions. The complete recorded grid is still a sample of the water.",
        )
        self.c.showPage()

    def selection(self):
        self.chapter(
            "Learning where to look",
            "Can a learned rule beat a spline?",
            "On one Brisbane day we learned how consecutive elevations vary together. Six rules competed to choose the next reading. The winner balances estimated gain and uncertainty.",
            "Sampling transfer   /   docs/record-check.md   /   verification/acquisition.json",
        )
        self.head(193, "How four requests change the measured maximum")
        steps = [
            (
                "01",
                "Predict missing values",
                "Use the lag correlations and the 26 starting readings to estimate a mean and uncertainty at each unknown row.",
            ),
            (
                "02",
                "Choose an extremum",
                "Locate possible complete waves. Favor readings that might extend their range beyond the largest wave already measured.",
            ),
            (
                "03",
                "Use the answer",
                "Reveal the chosen row and update the model. After four requests, recompute the height from the 30 measurements alone.",
            ),
        ]
        for i, (number, label, explanation) in enumerate(steps):
            y = 222 + 48 * i
            self.text(L, y, number, 10, TEAL, BOLD)
            self.text(L + 27, y, label, 10.3, INK, BOLD)
            self.paragraph(
                y,
                explanation,
                width=SPAN - 173,
                x=L + 173,
                size=10.1,
                leading=13.4,
                until=y + 28,
            )
        self.line(L, 362, R, 362)
        self.head(394, "Mean absolute error in centimetres")
        archive = self.q["acquisition"]["reports"]
        external = self.q["laser"]["results"]
        records = [
            ("Spotter, 2.5 Hz", archive["ewdm"]),
            ("Yura, centered", archive["yura_centered"]),
            ("Gullfaks C", external["gfaks89.dat"]),
            ("WAT, 4 Hz", external["sea.dat"]),
        ]
        rows = []
        for name, r in records:
            a = r["scores"]["both"]
            b = r["scores"]["spline"]
            lo, hi = a["interval_m"]
            rows.append(
                [
                    name,
                    str(r["eligible"]),
                    f"{100 * a['mae_m']:.2f}",
                    f"{100 * b['mae_m']:.2f}",
                    f"{100 * lo:+.2f} to {100 * hi:+.2f}",
                ]
            )
        self.table(
            415,
            ["Record", "Blocks", "Learned", "Spline", "Paired interval"],
            rows,
            [0.265, 0.14, 0.165, 0.15, 0.28],
            dy=26,
        )
        self.paragraph(
            570,
            "The intervals resample groups of adjacent blocks. Negative differences favor the learned rule. The initial Yura measurements never crossed the stored zero. That test had no eligible cases. Centering on the starting readings was an exploratory follow-up.",
            size=10.5,
            leading=14.4,
            until=628,
        )
        self.note(
            648,
            "The answer depends on the question",
            "On the Spotter record the learned rule caught 348 of 383 increases of at least 5%, compared with 336 for the spline. Both made two false calls. The learned rule had a larger 95th percentile error, and its mean advantage was uncertain. At 4 Hz it lost to both cubic splines.",
        )
        self.c.showPage()

    def clock_pattern(self):
        self.chapter(
            "Recording integrity",
            "A peak on the recording clock",
            "On the original Gullfaks C laser record the learned rule seemed to win. Its worst error exceeded 25 m. Investigating that error changed the interpretation.",
            "Gullfaks C   /   Dr S. Haver, STATOIL   /   verification/clock_pattern.py",
        )
        r = self.q["clock_study"]["cases"]["gfaks89.dat"]
        high = r["clock"]["high"]
        self.head(192, "Six runs at one recorded maximum")
        self.text(L, 215, "Numbered 20-minute intervals from the first sample", 10, GREY)
        self.text(R, 215, "Amber marks a run end", 10, GOLD, BOLD, "right")
        w = SPAN / 13
        ends = {k // 3000 for k in high["first_ends"]}
        gaps = self.q["clock_raw"]["gfaks89.dat"]["gaps"]
        for k in range(13):
            x = L + k * w
            missing = any(lo <= k * 3000 and 3000 * (k + 1) <= hi for lo, hi in gaps)
            if missing:
                self.text(x + w / 2, 252, "Gap", 9, GREY, REG, "center")
                continue
            active = k in ends
            self.rect(x, 229, w - 2, 35, "#F5E9D2" if active else LIGHT)
            if active:
                self.rect(x + w - 4, 229, 2, 35, GOLD)
            self.text(
                x + w / 2 - 1, 252, str(k + 1), 10, GOLD if active else GREY, BOLD, "center"
            )
        self.paragraph(
            289,
            "All five recorded waves of at least 13.6 m touched this maximum. Seven identical readings form six runs, each ending one sample before a boundary. Removing the unfinished run at the end leaves the same 20-minute spacing.",
            size=10.6,
            leading=14.5,
            until=345,
        )
        self.head(378, "How few blocks can reverse the ranking?")
        rows = []
        for key, label in (
            ("all", "All eligible"),
            ("without_high", "Set the high aside"),
            ("without_low", "Set the low aside"),
        ):
            q = r["comparison"][key]
            rows.append(
                [
                    label,
                    str(q["blocks"]),
                    f"{100 * float(q['learned_m']):.2f}",
                    f"{100 * float(q['spline_m']):.2f}",
                    str(q["reverse_blocks"]),
                ]
            )
        self.table(
            400,
            ["Comparison", "Blocks", "Learned (cm)", "Spline (cm)", "To reverse"],
            rows,
            [0.29, 0.13, 0.21, 0.19, 0.18],
            dy=27,
            highlight=2,
        )
        self.paragraph(
            530,
            "Each exclusion removes whole 101-row blocks after the comparison. The last column gives the smallest further number of blocks whose removal can reverse that row. The largest paired differences favoring the winner are enough to check the minimum.",
            until=597,
        )
        self.note(
            622,
            "A reason to inspect the instrument",
            "A triple touching the maximum would require at least 358 m/s² of elevation acceleration if the clock and readings were exact. The archive reports calibration issues. The specific cause remains open. A raw device log or a second synchronized sensor could distinguish explanations.",
        )
        self.c.showPage()

    def joint(self):
        self.chapter(
            "Control under uncertainty",
            "The price of imperfect information",
            "The same six probes can guide either solution. One revision of 413 ms works. Allowing two revisions brings the largest one down to 162 ms.",
            "Analytical bounds   /   docs/combined-design.md   /   verification/authority.py",
        )
        self.head(192, "Minimum change in a stored delay")
        self.text(
            L,
            213,
            "628 surveyed sites   /   1,024 prepared seas   /   whole milliseconds",
            10,
            GREY,
        )
        for i, (title, ms, col) in enumerate(
            [
                ("One pair, exact knowledge", 258, GREY),
                ("One pair, 55 cm error", 413, RUST),
                ("Two pairs, exact knowledge", 133, GREY),
                ("Two pairs, 55 cm error", 162, TEAL),
            ]
        ):
            row = 251 + 37 * i
            self.text(L, row, title, 10.2, INK, BOLD)
            self.rect(L + 154, row - 11, 273, 13, LINE)
            self.rect(L + 154, row - 11, 273 * ms / 425, 13, col)
            self.text(R, row, f"{ms} ms", 11, col, BOLD, "right")
        self.paragraph(
            397,
            "Each revision is added to the same pair in both launch programs. The final delay remains within ±260 ms. For example, a change of -413 ms moves one setting from +260 ms to -153 ms. A second prepared launch is required.",
            size=10.6,
            until=455,
        )
        self.head(479, "Which action works in both worlds?")
        self.table(
            499,
            ["Correction", "World 128", "World 384", "Shared choice"],
            [
                ["258 ms", "B", "Keep", "None"],
                ["2 × 133 ms", "B", "Keep", "None"],
                ["413 ms", "A or B", "A, B or keep", "A or B"],
                ["2 × 162 ms", "A or B", "B or keep", "B"],
            ],
            [0.26, 0.23, 0.25, 0.26],
            dy=25,
            highlight=4,
        )
        self.note(
            647,
            "Why every elevation gauge can fail",
            "These two seas differ by less than 1.072 m everywhere and at every time in the linear pilot. Even an adaptive sensor can receive the same midpoint report at ±55 cm error. The revised programs remove the need to distinguish the seas. Keep means no change.",
        )
        self.c.showPage()

    def exposure(self):
        self.chapter(
            "Spatial resolution",
            "Move the comparison point",
            "In world 296, program A with a 68 ms timing correction introduces no new 8 m wave at any of the 625 sites. Move one comparison point two centimetres south and that changes.",
            "Continuous linear time   /   docs/combined-design.md   /   verification/sites.py",
        )
        self.head(197, "World 296, east coordinate 288 m")
        a = self.q["sites"]["extra"]
        names = [
            ("untreated", "Unchanged"),
            ("A68", "A + 68 ms"),
            ("A200", "A + 200 ms"),
            ("A258", "A + 258 ms"),
        ]
        rows = []
        for code, label in names:
            at = self.q["position"]["south_mm"][code]["0"]
            rows.append(
                [
                    label,
                    f"{float(at[1]):.6f}",
                    *[f"{q['height_um'][1] / 1e6:.6f}" for q in a[code][:2]],
                ]
            )
        self.table(
            220,
            ["Timing", "-240 m", "-240.02 m", "-246 m"],
            rows,
            [0.34, 0.22, 0.22, 0.22],
            highlight=2,
        )
        self.paragraph(
            386,
            "The columns show upper endpoints in metres, shown to one micrometre. Each printed value above 8 also has a lower bound above 8. At 12 mm south A68 stays below 8 m. At 13 mm south the height exceeds it.",
            size=10.5,
            until=445,
        )
        self.head(474, "The second challenge is changing the physics")
        self.paragraph(
            498,
            "The cubic solver reverses part of the story. In world 296 the original command A had no new sampled exceedance on either grid. In world 5, B with a 68 ms correction still introduced an 8 m wave at (-48,72) m. The critical point in the linear experiment was 24 m farther west.",
            until=578,
        )
        self.note(
            612,
            "The scope of the guarantee",
            "The inner calculation covers the continuous square and time interval. Outside, the proof covers a finite list of positions. Pre-existing high waves may remain. The added points were selected after exploring failures. The intervention does not establish a safe area at sea.",
        )
        self.c.showPage()

    def transfer_control(self):
        self.chapter(
            "Nonlinear transfer",
            "A smaller wave can still shift risk",
            "Change the linear model to a third-order free surface. Check the inner range at 169 points and compare each of 628 wider sites with its own untreated history.",
            "Numerical comparison   /   docs/transfer-control.md   /   verification/transfer.py",
        )
        values = self.q["control_check"]
        self.head(192, "The permitted actions on a different model")
        rows = []
        for phase, n in (("coarse", 96), ("fine", 144)):
            for k, label in (("2", "Two pairs"), ("1", "One pair")):
                q = values[phase][k]
                rows.append(
                    [
                        f"{n} × {n}",
                        label,
                        str(q["count"]),
                        str(q["inner"]),
                        str(q["added"]),
                        str(q["passed"]),
                    ]
                )
        self.table(
            213,
            ["Grid", "Design", "Tested", "Inner fail", "New site", "Passed"],
            rows,
            [0.16, 0.22, 0.14, 0.16, 0.17, 0.15],
            dy=26,
        )
        self.paragraph(
            365,
            "The 96-grid tests cover 98 selected seas for the two-pair design and seven anchors for one pair. The 144-grid repeats include those anchors and selected stress cases. These counts cannot estimate the relative risk of the two designs.",
            size=10.5,
            leading=14.6,
            until=418,
        )
        self.head(447, "Where an intervention changed the classification")
        cases = [r for r in self.q["guarded"]["coarse"] if r["worst"]]
        changes = []
        for r in cases:
            j, low, high = r["worst"]
            check(j < 625, "Location outside main grid")
            coord = f"({j % 25 * 24 - 288}, {j // 25 * 24 - 288})"
            changes.append([str(r["word"]), r["command"], coord, f"{low:.4f}", f"{high:.4f}"])
        self.table(
            466,
            ["World", "Action", "Site (m)", "Before (m)", "After (m)"],
            changes,
            [0.16, 0.16, 0.26, 0.21, 0.21],
            dy=25,
        )
        self.paragraph(
            616,
            "All four coarse failures occurred outside the inner square. Each action had kept the sampled inner range below 8 m. The original wider-site test used linear evolution.",
            size=10.4,
            leading=14,
            until=658,
        )
        self.note(
            674,
            "Exclude the observed failures and try again",
            "World 5 needs B1, so no sensor can rescue the one-pair menu. The two-pair menu still admits a rule using the same six sensors. This checks the linear table with observed exclusions. Most nonlinear cases remain untested.",
        )
        self.c.showPage()

    def triggers(self):
        self.chapter(
            "Design the next experiment",
            "Test every sea the gauges permit",
            "A proposed replacement must also work when the sensors cannot tell two seas apart. Compare all reports consistent with world 4 or 846 at ±55 cm error per reading.",
            "Follow-up comparison   /   docs/ambiguity.md   /   verification/ambiguity.py",
        )
        data = self.q["ambiguity"]
        extension = self.q["ambiguity_check"]["extension"]
        self.head(192, "A single alternative across two sets of reports")
        self.paragraph(
            216,
            "Intersect the six intervals of each possible pilot with those of either trigger. Thirteen worlds can share a report. A2 is the only action common to both entire sets in the updated coarse table. For the second set alone the launch can also remain unchanged.",
            size=10.4,
            leading=14.3,
            until=268,
        )
        self.text(L, 294, "World", 9, GREY, BOLD)
        self.text(L + 64, 294, "Trigger", 9, GREY, BOLD)
        self.text(L + 142, 294, "Inner range at 144 × 144", 9, GREY, BOLD)
        self.text(R - 58, 294, "Before", 9, GREY, BOLD, "right")
        self.text(R, 294, "A2 (m)", 9, TEAL, BOLD, "right")
        self.line(L, 304, R, 304)
        fine = {(row["word"], row["command"]): row for row in data["fine"]}
        max_val = max(r["inner"] for r in data["fine"])
        scale = 230 / max(max_val, 8)
        left = L + 141
        self.line(left + 8 * scale, 307, left + 8 * scale, 578, RUST, 1)
        for n, name in enumerate(data["design"]["worlds"]):
            w = int(name)
            trigger = next(
                key for key, ids in data["design"]["neighborhoods"].items() if name in ids
            )
            a = fine[w, "untreated"]["inner"]
            b = fine[w, "A2"]["inner"]
            y = 319 + n * 21
            self.text(L, y + 3, name + (" *" if w in extension else ""), 9.7, INK, BOLD)
            self.text(L + 74, y + 3, trigger, 9.7, GREY)
            self.line(left, y, left + 230, y, LINE, 0.4)
            self.line(left + a * scale, y, left + b * scale, y, GREY, 1.4)
            self.dot(left + a * scale, y, 3.3, GREY)
            self.dot(left + b * scale, y, 2.7, TEAL)
            self.text(R - 58, y + 3, f"{a:.3f}", 9.8, GREY, REG, "right")
            self.text(R, y + 3, f"{b:.3f}", 9.8, TEAL, BOLD, "right")
        self.text(
            L,
            600,
            "* Nine additional cases. The red line marks 8 m. An inner reduction is only one test.",
            9.6,
            GREY,
        )
        totals = self.q["ambiguity_check"]
        low = totals["coarse"]["all"]["2"]["passed"]
        high = totals["fine"]["all"]["2"]["passed"]
        self.note(
            631,
            "What the repeated simulations establish",
            f"A2 passed both sampled tests in {low} of 13 coarse and {high} of 13 finer cases. The trigger sets use the same prepared pilot. The comparison does not cover arbitrary seas, continuous nonlinear time, breaking or the dynamics of an ocean actuator.",
        )
        self.c.showPage()

    def ask(self):
        self.chapter(
            "Sequential decisions",
            "Five readings from six gauges",
            "For this inventory and the two-pair menu, a fixed list needs all six gauges. If each answer can guide the next request, five suffice in the worst case. Four cannot guarantee a decision.",
            "Conditional query strategy   /   docs/adaptive.md   /   verification/adaptive.py",
        )
        proof = self.q["strategy_veto2"]
        check(
            proof["conservative"]["cost"] == 5 and proof["status"] == "guaranteed",
            "Incorrect query result",
        )
        self.head(193, "One sequence that forces the full cost")
        self.paragraph(
            215,
            "Two timing revisions, with the observed cubic failures excluded. Each request costs one unit. All six readings are available at startup with up to 0.55 m error. The adversary keeps at least one state consistent with every answer.",
            size=10.5,
            leading=14.5,
            until=259,
        )
        self.text(L, 281, "Gauge", 9, GREY, BOLD)
        self.text(L + 100, 281, "Reply (m)", 9, GREY, BOLD, "right")
        self.text(
            L + 122, 281, "Fraction still possible, on a square-root scale", 9, GREY, BOLD
        )
        self.text(R, 281, "Worlds", 9, GREY, BOLD, "right")
        self.line(L, 291, R, 291)
        trace = self.interrogate(4, True)
        sample = self.interrogate(846, False)
        check(
            trace["actions"] == ["A2"] and len(trace["history"]) == 5,
            "Unexpected worst response",
        )
        check(
            sample["actions"] == ["Unchanged"]
            and sample["history"][-1]["compatible"] == 28
            and [r["sensor"] for r in sample["history"]] == ["P1", "P3", "P2"],
            "Unexpected alternate branch",
        )
        data = [("Start", "-", 1024)] + [
            (item["sensor"], item["value"], item["compatible"]) for item in trace["history"]
        ]
        for i, (sensor, value, n) in enumerate(data):
            y = 313 + i * 28
            self.text(L, y, sensor, 10.5, INK, BOLD)
            self.text(L + 100, y, value, 10.3, INK, REG, "right")
            self.rect(L + 122, y - 9, 305, 9, LIGHT)
            self.rect(L + 122, y - 9, 305 * (n / 1024) ** 0.5, 9, TEAL if i else GREY)
            self.text(R, y, f"{n:,}", 10.5, INK, BOLD, "right")
        self.paragraph(
            489,
            "The remaining world permits A2. A different first reply changes the path. On a sample from world 846 the same strategy stops after P1, P3 and P2. It can leave the launch unchanged even with 28 worlds still possible.",
            size=10.7,
            leading=14.5,
            until=538,
        )
        self.head(565, "How to check the minimum")
        self.paragraph(
            588,
            "For an upper bound, check every possible answer at each requested sensor. A closed interval endpoint always covers at least the cases explained by an interior reading. For the lower bound, at one unit less a possible reply defeats every affordable next choice. The two branching records can be checked without repeating the optimization.",
            size=10.5,
            leading=14.3,
            until=649,
        )
        self.note(
            673,
            "A limit on questions, with a fixed inventory",
            "The proof assumes the instruments are already there. It prices access to each reading. The same method accepts different prices and lost replies. It does not model the elapsed time for adaptive communication.",
        )
        self.c.showPage()

    def interrogate(self, world, hard):
        """Reconstruct two routes from the checked loss and reply tables."""
        proof = self.q["strategy_veto2"]["conservative"]
        pilot = self.q["joint"]["levels_um"]
        original = self.q["continuous"]["hits"]["untreated"]
        extra = self.q["sites"]["extra"]["untreated"]
        forbidden = {tuple(x) for x in self.q["control_check"]["vetoes"]}
        commands = ("A2", "B2", "untreated")

        def choices(i):
            old = set(original.get(str(i), []))
            old.update(j for j, r in enumerate(extra, 625) if i in r["exposed"])
            result = set()
            for k in commands:
                item = (
                    self.q["menus"]["loss"]
                    if k == "untreated"
                    else self.q["co_design"]["inner_um"]
                )
                if item[k][i][1] >= 8000000 or (i, k) in forbidden:
                    continue
                if (
                    k == "untreated"
                    or set(self.q["co_design"]["hits"][k].get(str(i), [])) <= old
                ):
                    result.add(k)
            return result

        allowed = list(map(choices, range(1024)))
        rows = set(range(1024))
        support = {i for i in rows if len(allowed[i]) < 3}
        history = []
        up = down = 0

        def compatible(selected, j, x):
            return {
                i for i in selected if pilot[j][i][0] - 550000 <= x <= pilot[j][i][1] + 550000
            }

        def action():
            return [
                key if key != "untreated" else "Unchanged"
                for key in commands
                if all(key in allowed[i] for i in rows)
            ]

        while not action():
            j, steps = proof["upper"][up]
            if hard and len(history) + 1 < proof["cost"]:
                _, x, down = next(r for r in proof["lower"][down] if r[0] == j)
            elif hard:
                x = pilot[j][min(rows)][0]
            else:
                x = sum(pilot[j][world]) // 2
            rows = compatible(rows, j, x)
            check(rows, "Missing branch")
            history.append(
                dict(sensor=f"P{j + 1}", value=f"{x / 1e6:.6f}", compatible=len(rows))
            )
            if not action():
                needed = compatible(support, j, x)
                v, up = next(
                    (v, target) for v, target in steps if needed <= compatible(support, j, v)
                )
                support = compatible(support, j, v)
        return dict(history=history, actions=action())

    def five_fixed(self):
        self.chapter(
            "Continuous sensor placement",
            "Exactly five fixed gauges",
            "Place gauges anywhere. Read the linear pilot 75 seconds before focus. On the repeat launch, choose from both families of programs (A1, B1, A2, B2) or make no change.",
            "Linear pilot and repeated launch   /   docs/placement.md   /   verification/placement.py",
        )
        q = self.q
        lower = q["placement"]["lower"]
        initial = q["five"]["surveys"]["excluded"]["conservative"]["initial"]
        revised = q["five"]["surveys"]["excluded"]["conservative"]["revised"]
        check(
            lower["excluded"] == 4
            and lower["error_um"] == 530000
            and q["five"]["error_um"] == 550000
            and not revised["blocked"]
            and len(initial["blocked"]) == 7
            and all(len(g) == 3 for g in initial["blocked"]),
            "Unexpected fixed gauge bounds",
        )
        self.head(190, "Why four fail, even at ±53 cm")
        self.paragraph(
            212,
            f"Select {lower['pairs']} pairs from the 1,024 prepared seas. Each pair has no common action. Divide half the periodic tank into {lower['cells']:,} cells. Give each gauge every distinction achievable anywhere in its cell. Even this generous test rules out every four-gauge layout in {lower['nodes']:,} search steps.",
            size=10.6,
            leading=14.3,
            until=261,
        )
        self.head(288, "Why five work, even at ±55 cm")
        self.paragraph(
            310,
            "The first five-gauge layout works in the linear model. Exclude the earlier cubic failures on page 20 and it still separates every incompatible pair. Yet seven triples can each share a report with no common action. A redesigned panel separates every conflict by more than 1.10 m at some gauge. Its smallest certified margin is just "
            f"{revised['minimum_um'] - 1100000} micrometres.",
            size=10.6,
            leading=14.3,
            until=373,
        )
        self.head(404, "If the first five are already installed")
        trial, stress = q["site_choices"]["trials"]
        self.paragraph(
            426,
            "No single move repairs the layout. To add a sixth gauge, rank "
            f"{q['site_choices']['points']:,} centres of 3 m cells at ±55 cm. The new error must be less than half the smallest spread across the seven triples.",
            size=10.6,
            leading=14.3,
            until=467,
        )
        rows = []
        for key, label in [
            ("variance", "Largest level variance"),
            ("logdet", "Smallest error volume"),
            ("trace", "Least total variance"),
            ("separation", "Widest minimum spread"),
        ]:
            choice = trial["choices"][key]
            x, y = choice["site_m"]
            rows.append(
                [
                    label,
                    f"{x:g}, {y:g}",
                    f"{choice['scores']['separation']:.4f}",
                    choice["remaining"],
                ]
            )
        self.table(
            480,
            ["Placement objective", "East, north (m)", "Radius (m)", "Triples left"],
            rows,
            [0.365, 0.25, 0.195, 0.19],
            dy=25,
            highlight=4,
        )
        self.paragraph(
            623,
            "The middle two objectives reduce error in a linear estimate of ten signs. Each sign is equally likely to be positive or negative. Both leave four triples unresolved here.",
            size=10.1,
            leading=13.6,
            until=643,
        )
        extra = q["placement"]["extra"]
        check(
            trial["accepted"] == 9951 and stress["accepted"] == 0 and stress["error_m"] == 1.46,
            "Grid comparison changed",
        )
        self.note(
            662,
            "A grid can miss every working position",
            f"At ±55 cm, {trial['accepted']:,} centres work. At ±1.46 m, none do. Between the centres, "
            f"({extra['site_mm'][0] / 1000:.3f}, {extra['site_mm'][1] / 1000:.3f}) m works at ±1.46 m. The best possible radius anywhere lies between "
            f"{extra['minimum_um'] / 2e6:.7f} and {extra['maximum_um'] / 2e6:.6f} m under the stated model.",
        )
        self.c.showPage()

    def outside(self):
        self.chapter(
            "A forced choice",
            "The target improves, three sites fail",
            "One of five reports admits states 26, 114 and 312. Only A1 works for all three in the linear table. Across 16 tests, A1 in state 114 is the sole failure on both cubic grids.",
            "Sampled free surface   /   docs/repair-test.md   /   verification/outside_check.py",
        )
        q = self.q
        for grid in ("coarse", "fine"):
            cases = q["obligations"][grid]["cases"]
            fail = [(r["word"], r["command"], r["new"]) for r in cases if not r["passed"]]
            check(
                len(cases) == 16 and fail == [(114, "A1", 3)], "Different compulsory failures"
            )
        records = [
            r
            for r in q["outside_wave"]["records"]
            if (r["order"], r["grid"], r["hz"]) == (3, 144, 8)
        ]
        check([r["command"] for r in records] == ["untreated", "A1"], "Changed traces")
        self.head(184, "The middle site, 192 m east and 72 m south")
        self.text(
            L,
            205,
            "Surface elevation (m)    /    cubic model, 144 × 144    /    8 samples per second",
            9.5,
            GREY,
        )

        def x(t):
            return L + 26 + (t + 12) * (SPAN - 36) / 14

        def y(h):
            return 288 - 13.5 * h

        wave = records[1]["waves"][1]
        start, end = [wave[k] / 8 - 18 for k in ("start", "stop")]
        self.rect(x(start), y(5), x(end) - x(start), y(-5) - y(5), LIGHT)
        for h in (-4, -2, 0, 2, 4):
            self.line(x(-12), y(h), x(2), y(h), GREY if h == 0 else LINE, 0.6)
            self.text(L + 15, y(h) + 3, str(h), 9, GREY, REG, "right")
        for t in range(-12, 3, 2):
            self.text(x(t), 369, str(t), 9, GREY, REG, "center")
        for record, color in zip(records, (GREY, RUST), strict=True):
            if color == GREY:
                self.c.setDash(3, 2)
            curve = self.c.beginPath()
            levels = record["levels"][1]
            for index in range(48, 161):
                draw = curve.moveTo if index == 48 else curve.lineTo
                draw(x(index / 8 - 18), H - y(levels[index]))
            self.c.setLineWidth(1.55)
            self.c.setStrokeColor(HexColor(color))
            self.c.drawPath(curve, stroke=1, fill=0)
            self.c.setDash()
        for name in ("crest", "trough"):
            k = wave[name]
            self.dot(x(k / 8 - 18), y(records[1]["levels"][1][k]), 3.2, RUST)
        self.dot(L + 4, 386, 3, RUST)
        self.text(L + 14, 389, "A1", 9.3, RUST, BOLD)
        self.dot(L + 49, 386, 3, GREY)
        self.text(L + 59, 389, "Unchanged", 9.3, GREY, BOLD)
        self.text(
            R,
            389,
            "Time from focus (s)   /   shading marks the complete A1 wave",
            9.3,
            GREY,
            REG,
            "right",
        )
        inner = [v["inner"] for v in q["forced"]["fine"] if v["word"] == 114]
        self.paragraph(
            414,
            f"A1 lowers the sampled inner range from {inner[0]:.3f} to {inner[1]:.3f} m. Outside, waves newly reach 8 m at east coordinates 168, 192 and 216 m. The table gives crest-to-trough height at the middle site and counts new exceedances across all three.",
            size=10.4,
            leading=14.3,
            until=449,
        )
        heights = q["outside_check"]["heights"]
        rows = []
        for key, label in [
            ("linear", "Linear"),
            ("quadratic", "Quadratic"),
            ("coarse", "Cubic, 96 grid"),
            ("cubic", "Cubic, 144 grid"),
            ("step", "Half step, record at 8 Hz"),
            ("dense", "Half step, record at 16 Hz"),
        ]:
            a, b = heights[key][1]
            rows.append(
                [
                    label,
                    f"{a:.4f}",
                    f"{b:.4f}",
                    f"{b - a:+.4f}",
                    sum(u < 8 <= v for u, v in heights[key]),
                ]
            )
        self.table(
            462,
            ["Model", "Before (m)", "A1 (m)", "Change (m)", "New sites"],
            rows,
            [0.332, 0.176, 0.144, 0.184, 0.164],
            dy=24,
            highlight=4,
        )
        self.paragraph(
            647,
            "The final two rows halve the step on the 144 grid. The first four use 8 Hz. At 144 the spatial cutoff is fixed.",
            size=9.4,
            leading=12.5,
            until=662,
        )
        a, b = heights["linear"][1]
        u, v = heights["cubic"][1]
        self.note(
            673,
            "What pushed the middle wave over 8 m?",
            f"The linear calculation already predicts a {b - a:.3f} m rise. Cubic propagation raises the untreated height by {u - a:.3f} m and adds only {v - u - (b - a):.3f} m to that rise. The quadratic model already crosses 8 m here. This comparison followed the failure and cannot isolate a particular interaction.",
        )
        self.c.showPage()

    def move(self):
        self.chapter(
            "Repair after a failure",
            "Fix one conflict and create another",
            "Exclude A1 in state 114. Now 114 and 312 can share a report with no common action. Only the first gauge, G1, can restore the decision in a single move.",
            "Linear pilot, then sampled cubic test   /   docs/relocation-plan.md   /   verification/after_check.py",
        )
        q = self.q
        move = q["relocation"]
        first = q["five"]["layouts"]["revised"]["sites_mm"][0]
        last = move["sites_mm"]["demonstration"][0]
        distance = math.sqrt(move["distance_squared_mm"]["demonstration"]) / 1000
        sea = self.r["twins"]["sea"]
        pair, triple = [114, 312], [129, 261, 518]
        groups = q["repair_groups"]["groups"]
        check(
            pair in groups and triple in groups and len(groups) == 434,
            "Unexpected conflict groups",
        )

        # Cancel the wave terms common to all states. Only differences enter the spreads.
        def spreads(d):
            x, y = [
                (a + (b - a) * d / distance) / 1000 for a, b in zip(first, last, strict=True)
            ]
            parts = [0.0] * 10
            for j, g in enumerate(sea["group"]):
                angle = sea["kx"][j] * x + 75 * sea["omega"][j] + sea["phase"][j]
                parts[g] += (
                    4
                    * sea["amplitude"][j]
                    * math.cos(angle)
                    * math.sin(sea["ky"][j] * y)
                    * math.sin(sea["split"][j])
                )
            levels = {
                w: sum(v for k, v in enumerate(parts) if w >> k & 1) for w in (*pair, *triple)
            }

            def gap(ids):
                z = [levels[w] for w in ids]
                return max(z) - min(z)

            return gap(pair), gap(triple)

        self.head(185, "Two of the 434 groups left unresolved by the other gauges")
        self.text(
            L,
            205,
            "Spread at G1 (m)   /   numerical preview along the straight path to the test location",
            9.4,
            GREY,
        )

        def x(d):
            return L + 32 + d * (SPAN - 46) / distance

        def y(z):
            return 353 - (z - 1.03) * 840

        self.rect(x(0), y(1.19), x(distance) - x(0), y(1.10) - y(1.19), LIGHT)
        for z in (1.04, 1.10, 1.16):
            self.text(L + 23, y(z) + 3, f"{z:.2f}", 9, GREY, REG, "right")
            self.line(x(0), y(z), x(distance), y(z), GREY if z == 1.10 else LINE)
        for d in range(7):
            self.text(x(d), 368, str(d), 9, GREY, REG, "center")
        series = [(i * distance / 200, *spreads(i * distance / 200)) for i in range(201)]
        colors = [TEAL, RUST]
        self.line(x(3), y(1.19), x(3), y(1.03), GREY, 0.65)
        for j, color in enumerate(colors, 1):
            curve = self.c.beginPath()
            for i, row in enumerate(series):
                draw = curve.moveTo if i == 0 else curve.lineTo
                draw(x(row[0]), H - y(row[j]))
            if j == 1:
                self.c.setDash(6, 3)
            self.c.setLineWidth(1.8)
            self.c.setStrokeColor(HexColor(color))
            self.c.drawPath(curve, stroke=1, fill=0)
            self.c.setDash()
            self.dot(x(3), y(spreads(3)[j - 1]), 3.5, color)
        self.c.setDash(5, 2)
        self.line(L, 386, L + 15, 386, TEAL, 1.8)
        self.c.setDash()
        self.text(L + 20, 389, "114 and 312", 9.4, TEAL, BOLD)
        self.line(L + 94, 386, L + 109, 386, RUST, 1.8)
        self.text(L + 114, 389, "129, 261 and 518", 9.4, RUST, BOLD)
        self.text(
            R,
            389,
            "Distance moved (m)    /    shaded region clears 1.10 m",
            9.3,
            GREY,
            REG,
            "right",
        )
        a, b = spreads(3)
        check(a > 1.1 > b and min(spreads(distance)) > 1.1, "Move preview changed")
        self.paragraph(
            414,
            f"At 3 m the pair clears the threshold ({a:.3f} m), but the triple can now share a report ({b:.3f} m). A separate proof rules out any single move of {move['lower_mm'] / 1000:.3f} m or less. A specific {math.sqrt(move['distance_squared_mm']['near']) / 1000:.6f} m move works with just four micrometres of certified margin.",
            size=10.5,
            leading=14.2,
            until=456,
        )
        self.head(485, "Test the 6.182 m move with a larger margin")
        self.paragraph(
            506,
            "Move G1 to (-289.500, 441.000) m. If the report could come from 114, keep the launch. If it could come from 312, use A2. The two triggers cannot share a report. Test every compatible state under each rule. Four states can activate either rule through different reports.",
            size=10.4,
            leading=14,
            until=549,
        )
        summary = q["after_check"]
        rows = []
        for a, b in zip(summary["coarse"], summary["fine"], strict=True):
            check(
                a["trigger"] == b["trigger"]
                and a["count"] == b["count"]
                and not (a["failed"] or b["failed"]),
                "Branch failures changed",
            )
            rows.append(
                [
                    str(a["trigger"]),
                    "Keep" if a["command"] == "untreated" else a["command"],
                    a["count"],
                    f"{a['inner']:.3f}",
                    f"{b['inner']:.3f}",
                    f"{a['added']} / {b['added']}",
                ]
            )
        self.table(
            557,
            ["Trigger", "Action", "Tests", "Inner 96 (m)", "Inner 144 (m)", "New 96 / 144"],
            rows,
            [0.125, 0.13, 0.12, 0.205, 0.21, 0.21],
            dy=25,
        )
        self.paragraph(
            649,
            f"Inner columns show maximum sampled range. New counts cover the 628 sites. Of {summary['fields']} fields, {summary['overlap']} repeat earlier runs.",
            size=9.4,
            leading=12.5,
            until=666,
        )
        self.note(
            673,
            "The 628 sites leave gaps",
            f"Both rules passed the original tests across {summary['distinct']} states. A later 1 m survey in state 112 found 24 new exceedances under A2 on the 96 grid. At (156, -69) m the wave grew from 7.495 to 8.017 m. See the follow-up in docs/repair-test.md.",
        )
        self.c.showPage()

    def patch(self):
        self.chapter(
            "Spatial resolution",
            "What passed between the gauges?",
            "At the closest survey point, A2 kept state 112 below 8 m on both original grids. A closer look at the surrounding 24 m square reveals the cost of that apparent success.",
            "docs/repair-test.md   /   verification/patch.json   /   matched cubic simulations",
        )
        data = self.q["patch"]["records"]
        for j, name in enumerate(("Unchanged", "A1   /   alternative", "A2   /   selected")):
            x = L + j * 175
            z = data[6 + j]["height"]
            self.text(x, 187, name, 11, INK, BOLD)
            for i, h in enumerate(z):
                v = min(1, max(0, (h - 7.30) / 0.70))
                rgb = [round(28 + 76 * v), round(50 + 145 * v), round(64 + 124 * v)]
                col = "#DD6932" if h >= 8 else "#{:02x}{:02x}{:02x}".format(*rgb)
                self.rect(x + i % 25 * 6.2, 201 + (24 - i // 25) * 6.2, 6.3, 6.3, col)
            self.dot(x + 77.5, 278.5, 4.3, WHITE)
            self.dot(x + 77.5, 278.5, 2.6, DARK)
            self.text(x, 375, f"Centre   {z[312]:.4f} m", 10, GREY)
            self.text(
                x, 392, f"Peak      {max(z):.4f} m", 10, RUST if max(z) >= 8 else INK, BOLD
            )
        self.paragraph(
            417,
            "Grid 192 at 8 Hz. Each square represents one sample, 1 m apart. North is up. The dot marks the original survey point. Teal brightens toward 8 m. Orange marks heights of 8 m or more.",
            size=10.2,
            leading=14,
            until=447,
        )
        rows = []
        for key, i in [
            ("96", 0),
            ("144", 3),
            ("192", 6),
            ("192, half rate", 9),
            ("192, 16 Hz", 9),
        ]:
            field = "thinned" if key.endswith("half rate") else "height"
            base, alt, chosen = (data[k][field] for k in range(i, i + 3))
            hits = sum(a < 8 <= b for a, b in zip(base, chosen, strict=True))
            rows.append(
                [key, f"{chosen[312]:.4f}", f"{max(chosen):.4f}", str(hits), f"{max(alt):.4f}"]
            )
        self.table(
            456,
            ["Grid", "A2 centre (m)", "A2 peak (m)", "New A2 sites", "A1 peak (m)"],
            rows,
            [0.22, 0.2, 0.19, 0.2, 0.19],
            dy=24,
            highlight=3,
        )
        self.paragraph(
            622,
            "Half rate retains alternate samples of the 16 Hz run. All other rows use 8 Hz except the last. Each comparison uses the same positions, phases and unchanged baseline within that run.",
            size=9.6,
            leading=13.3,
            until=658,
        )
        self.note(
            671,
            "A counterexample survives refinement",
            "The same 24 sites cross the threshold under A2 in every view, including 18 strictly inside the square. A1 adds none here. The patch was selected after seeing the closest call. This test cannot establish performance elsewhere.",
        )
        self.c.showPage()

    def setup(self):
        self.chapter(
            "Instrument tolerances",
            "When millimetres change the decision",
            "Even with a perfect repeat launch, a gauge may be slightly misplaced or sample the pilot at the wrong instant. What would it take for a single rule to cover every permitted setup?",
            "docs/installation.md   /   verification/setup_error.py   /   bounded pilot error only",
        )
        self.head(190, "A different sensor now sets the limit")
        self.paragraph(
            215,
            "After moving G1, displacing G2 just 4 mm west lets states 48 and 824 produce the same report. A common clock delay of 0.25 ms does the same. At 55 cm reading error their acceptable actions are disjoint even under optimistic loss bounds.",
            until=267,
        )
        self.head(307, "Three designs before the next simulation")
        rows = []
        for label in ("precise", "balanced", "extended"):
            r = self.q["setup"]["layouts"][label]
            rows.append(
                [
                    str(len(r["sites_mm"])),
                    f"{r['error_um'] // 10000} cm",
                    f"{r['mm'] // 10} cm",
                    f"{r['us'] // 1000} ms",
                    f"{r['minimum_um'] / 1e6:.6f}",
                    f"{r['error_um'] / 5e5:.2f}",
                ]
            )
        self.table(
            328,
            ["Gauges", "Reading", "Per axis", "Clock", "Spread (m)", "Must beat (m)"],
            rows,
            [0.14, 0.15, 0.15, 0.15, 0.2, 0.21],
            dy=30,
            highlight=2,
        )
        self.paragraph(
            471,
            "Each tolerance applies in both directions, independently at every gauge. Spread is the certified lower bound for the weakest conflict after position and time uncertainty. It must exceed twice the reading error. These tables disallow A1 in 114 and A2 in 112 in addition to the earlier exclusions.",
            size=10.4,
            leading=14.5,
            until=530,
        )
        self.head(565, "Why a single addition cannot cover the gap")
        self.paragraph(
            589,
            "The five retained sites can confuse five conflicting pairs and one triple under permitted setup errors. Even with perfect positioning, no single extra gauge can split all six. Two extra sites work, at (-126, 468) m and (468, 66) m.",
            size=10.6,
            leading=15,
            until=647,
        )
        self.note(
            663,
            "One centimetre saves two instruments here",
            "Hold position errors to 5 cm per axis and clock errors to 5 ms. Improving reading accuracy from 55 to 54 cm lets the original five moved-layout sites suffice. This count assumes those sites stay installed and the repeated launch follows the linear model with the stated exclusions.",
        )
        self.c.showPage()

    def calibration(self):
        self.chapter(
            "Test selection",
            "The experiment nobody picked by hand",
            "Vetoing A2 in state 112 left the decision table workable. It also made A1 compulsory for many more possible reports. Adding uncertainty to the pilot uncovered another vulnerable case.",
            "docs/installation.md   /   verification/calibration.py   /   state 920, survey site 394",
        )
        self.head(187, "Which states could force the use of A1?")
        results = self.q["retest_check"]
        for i, (key, title) in enumerate(
            [
                ("patch-five", "After the patch"),
                ("balanced-five", "Reading error 54 cm"),
                ("precise-five", "Reading error 53 cm"),
                ("extended-seven", "Seven gauges"),
            ]
        ):
            row = results["coarse"][key]
            y = 219 + 26 * i
            self.text(L, y, title, 10.6, INK, BOLD)
            self.rect(L + 136, y - 9, row["count"] * 13, 10, TEAL)
            self.text(L + 145 + row["count"] * 13, y, str(row["count"]), 10.6, TEAL, BOLD)
            if 920 in row["failed"]:
                self.text(R, y, "920 fails", 10.4, RUST, BOLD, "right")
        self.paragraph(
            337,
            "The lists overlap. Grid 96 introduces a new high wave under A1 in state 920. The common report with state 144 makes that particular command essential under two of the installation assumptions. These two states were never paired in the original five-report test.",
            size=10.5,
            leading=14.4,
            until=390,
        )
        self.head(415, "At the same point, two resolutions disagree")
        rows = []
        for grid, tag in ((96, "coarse"), (144, "fine")):
            runs = [r for r in self.q["retest"][tag] if r["word"] == 920]
            control, action = runs
            before = action["worst"][1] if action["added"] else control["wide_max"]
            check(
                action["peak"] == 394 and (action["added"] == [394] or control["peak"] == 394),
                "Unexpected 920 result",
            )
            rows.append(
                [
                    str(grid),
                    f"{before:.6f}",
                    f"{action['wide_max']:.6f}",
                    "Yes" if action["added"] else "No",
                ]
            )
        self.table(
            434,
            ["Grid", "Unchanged (m)", "A1 (m)", "New crossing"],
            rows,
            [0.15, 0.29, 0.25, 0.31],
            dy=25,
        )
        self.paragraph(
            534,
            "The test only vetoes a newly high site. An already high wave can still get worse. We exclude a choice if either grid rejects it, then ask how tightly G2 must be positioned.",
            size=10.5,
            leading=14.4,
            until=577,
        )
        rows = []
        for key in ("balanced", "precise"):
            data = self.q["setup"]["layouts"][key]
            r = self.q["calibration"]["layouts"][key]
            rows.append(
                [
                    str(data["error_um"] // 10000) + " cm",
                    str(data["us"] // 1000) + " ms",
                    str(r["pass_mm"]) + " mm",
                    str(r["fail_mm"]) + " mm",
                    str(data["mm"]) + " mm",
                ]
            )
        self.table(
            584,
            ["Reading", "Clock", "G2 passes", "G2 fails", "Other gauges"],
            rows,
            [0.18, 0.16, 0.22, 0.2, 0.24],
            dy=24,
        )
        self.note(
            675,
            "One calibration is enough for the updated table",
            "The two adjacent whole-millimetre tolerances have different proof witnesses. One covers all allowed reports. The next admits a shared report with no action. This conclusion covers the stated errors and exclusions only.",
        )
        self.c.showPage()

    def field_addition(self):
        self.chapter(
            "Irish buoy records",
            "Five conflicts solved, 31 highs missed",
            "Keep the latest local reading. Would one additional measurement resolve every conflict in earlier reports and improve decisions later? The first question has a clear answer at berth A.",
            "Marine Institute, CC BY 4.0   /   docs/augmentation.md   /   verification/field_augmentation.py",
        )
        sites = self.q["field_addition"]["sites"]
        self.head(189, "January and February 2022   /   design")
        self.paragraph(
            211,
            "The target is reported significant wave height about an hour later. A normal call at 4 m or above misses a high. A precaution at 3 m or below is unnecessary. Allow ±5 cm error in each reading and compare two Irish AMETS berths.",
            size=10.5,
            leading=14.2,
            until=252,
        )
        rows = []
        for name, key in [("A", "amets_a"), ("B", "amets_b")]:
            t = sites[key]["design"]
            mean = next(v for v in t["candidates"] if v["sensor"] == "Mean")
            rows.append(
                [
                    name,
                    f"{t['worlds']:,}",
                    t["residual"],
                    f"< {50 * float(mean['twice_open_radius']):g} cm",
                    t["recommended"] or "None",
                ]
            )
        self.table(
            265,
            [
                "Berth",
                "Reports",
                "Pairs left by local",
                "Error on mean",
                "Cheapest addition",
            ],
            rows,
            [0.12, 0.15, 0.235, 0.245, 0.25],
            dy=26,
        )
        self.paragraph(
            365,
            "The mean uses the three latest local reports. It resolves every training conflict at A. Neither the mean nor a partner reading available now or five minutes later suffices at B. This extends the earlier study on page 13 using the same archives.",
            size=10.5,
            leading=14.2,
            until=402,
        )
        self.head(431, "March through August   /   outcomes at A")
        t = sites["amets_a"]["scores"]["Mean"]
        rule, reference = t["rule"], t["matched"]
        check(
            rule["issued"] == reference["issued"]
            and rule["high"] == rule["correct_high"] + rule["missed"] + rule["abstained_high"],
            "Different later denominators",
        )
        self.paragraph(
            453,
            f"Of {rule['scored']:,} eligible reports, {rule['outside']:,} fell outside every training interval. The rule made {rule['issued']:,} decisions. Compare persistence at a 3.5 m threshold on precisely those same occasions.",
            size=10.5,
            leading=14.2,
            until=488,
        )
        self.table(
            496,
            ["Same issued reports", "Highs caught", "Highs missed", "Unneeded precautions"],
            [
                [label, f"{data['correct_high']:,}", data["missed"], data["unnecessary"]]
                for label, data in [("Local + mean", rule), ("Persistence", reference)]
            ],
            [0.30, 0.20, 0.19, 0.31],
            dy=26,
        )
        self.text(L, 616, f"{rule['abstained_high']} more highs", 24, RUST, BOLD)
        self.text(
            R,
            615,
            f"among the {rule['outside']:,} cases with no decision",
            11,
            INK,
            BOLD,
            "right",
        )
        self.paragraph(
            640,
            f"The full set contained {rule['high']} highs. Only {reference['high']} entered the matched comparison. Adjacent reports can describe the same weather system. These are counts of reports.",
            size=10.5,
            leading=14.2,
            until=663,
        )
        self.note(
            673,
            "The tradeoff on later data",
            "On matched reports, the rule avoided four unnecessary precautions at the cost of 28 more missed highs. Resolving every conflict within a finite archive does not guarantee coverage of another season. This retrospective test offers no operational warning threshold.",
        )
        self.c.showPage()

    def closure(self):
        self.chapter(
            "Reproduction",
            "Challenge a result",
            "The offline laboratory, equations, plans, source manifests and independent readers are part of the same research release. Select a result and try to make it fail.",
            "LEVIATHAN   /   Research use only   /   MIT for original code and documentation",
        )
        steps = [
            (
                "01",
                "Check the wave construction",
                "python3 -B verification/certify.py",
                "Recompute an enclosure of the largest sampled complete wave for 48 independent phase signs. The integer bounds apply to exact decimal inputs.",
            ),
            (
                "02",
                "Verify the published study",
                "leviathan verify --proofs",
                "Install the source package first. This recomputes the interval checks, validates numerical records and compares the supplied measurements and results.",
            ),
            (
                "03",
                "Bring another physical model",
                "leviathan example table.csv --scenario drift",
                "Use Decide in the offline lab to load a table. Record the selected panel and challenge it with a separate CSV. Withhold a decision outside its support.",
            ),
        ]
        for i, (n, head, cmd, desc) in enumerate(steps):
            y = 192 + i * 116
            self.text(L, y, n, 10, TEAL, BOLD)
            self.text(L + 34, y, head, 13, INK, BOLD)
            self.text(L + 34, y + 22, cmd, 10, TEAL, "Courier")
            self.paragraph(
                y + 43, desc, x=L + 34, width=SPAN - 34, size=10.4, leading=14.5, until=y + 80
            )
        self.line(L, 536, R, 536)
        self.head(571, "Limits and credits")
        self.paragraph(
            594,
            "Research calculations only. No field intervention, reliable warning service or new universal mechanism is established. Internal plans and computational checks do not constitute peer review. Use the complete technical notes when reproducing or extending a result.",
            until=656,
        )
        self.paragraph(
            673,
            "The State of Queensland and Marine Institute provide data under CC BY 4.0, waveTools under MIT and The Next Wave under CC0. The Yura and Gullfaks C files are for non-commercial use, courtesy of H. Tomita, Ship Research Institute, Japan, and Dr S. Haver, STATOIL, Norway. See docs/data.md for all 59 inputs including the Sofar Ocean examples.",
            size=9.7,
            leading=13.5,
            until=744,
        )
        url = "https://github.com/nazeeh111/LEVIATHAN"
        self.text(L, 760, url, 11, TEAL, BOLD)
        self.c.linkURL(url, (L, H - 764, L + 248, H - 745), relative=0, thickness=0)
        self.c.showPage()

    def build(self):
        for chapter in (
            self.hero,
            self.twins,
            self.sign,
            self.libraries,
            self.survey,
            self.placement,
            self.conflicts,
            self.refine,
            self.laws,
            self.crest,
            self.clocks,
            self.alerts,
            self.field,
            self.hidden_crest,
            self.recovery,
            self.selection,
            self.clock_pattern,
            self.joint,
            self.exposure,
            self.transfer_control,
            self.triggers,
            self.ask,
            self.five_fixed,
            self.outside,
            self.move,
            self.patch,
            self.setup,
            self.calibration,
            self.field_addition,
            self.closure,
        ):
            chapter()
        check(self.no == 30, "missing report page")
        self.c.save()
        return self.buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "output/pdf/leviathan-report.pdf")
    args = parser.parse_args()
    raw = (ROOT / "leviathan/web/evidence.js").read_text(encoding="utf8")
    data = json.loads(raw.removeprefix("const Study = ")[:-2])
    check(
        {
            "startup",
            "survey",
            "policy",
            "redeploy",
            "five",
            "placement",
            "outside_wave",
            "field_addition",
            "after_check",
            "patch",
            "setup",
            "calibration",
            "retest_check",
        }.issubset(data["checks"]),
        "missing launch records",
    )
    blob = Book(data).build()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("xb") as file:
        file.write(blob)
    print(args.out, len(blob))


if __name__ == "__main__":
    main()
