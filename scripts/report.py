"""Build the illustrated report from a checked study and local figures.

Requires ReportLab. No network, TeX, browser or native observation files.
The output path must be unused. The default source is the embedded study.
"""

from __future__ import annotations

import argparse
import io
import json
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
            ]
        ):
            y = 626 + i * 35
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
            "Derived data credited to the State of Queensland and the Marine Institute under CC BY 4.0, waveTools under MIT and The Next Wave under CC0. Yura was provided by H. Tomita, Ship Research Institute, Japan, for non-commercial use. See docs/data.md for links, transformations and the 55 original inputs.",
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
            self.closure,
        ):
            chapter()
        check(self.no == 14, "missing report page")
        self.c.save()
        return self.buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "output/pdf/leviathan-report.pdf")
    args = parser.parse_args()
    raw = (ROOT / "leviathan/web/evidence.js").read_text(encoding="utf8")
    data = json.loads(raw.removeprefix("const Study = ")[:-2])
    check(
        {"startup", "survey", "policy", "redeploy"}.issubset(data["checks"]),
        "missing launch records",
    )
    blob = Book(data).build()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("xb") as file:
        file.write(blob)
    print(args.out, len(blob))


if __name__ == "__main__":
    main()
