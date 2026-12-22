#!/usr/bin/env python3
"""Renders the listing images for the pack (all PNG, drawn with PIL at 2× and downsampled):

  assets/cover-1600x900.png        marketplace cover (16:9)
  assets/cover-1200x800.png        preview cover (3:2)
  assets/thumbnail-1200x900.png    grid thumbnail (4:3)
  assets/workflow-map-1600x900.png diagram built from the real workflow JSON
"""
import json
import math
import pathlib
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)

FONT_DIR = "/usr/share/fonts/truetype/liberation/"
BOLD = FONT_DIR + "LiberationSans-Bold.ttf"
REG = FONT_DIR + "LiberationSans-Regular.ttf"
MONO = FONT_DIR + "LiberationMono-Regular.ttf"
MONO_B = FONT_DIR + "LiberationMono-Bold.ttf"

BG = (14, 16, 20)
CARD = (24, 27, 33)
CARD2 = (31, 35, 43)
LINE = (38, 43, 52)
BORDER = (48, 54, 64)
TEXT = (238, 241, 246)
MUTED = (152, 160, 172)
MINT = (94, 234, 176)
BLUE = (122, 162, 255)
AMBER = (245, 190, 90)
PINK = (245, 120, 170)
PURPLE = (180, 150, 255)
GREEN = (120, 220, 150)
RED = (255, 120, 120)

S = 2  # supersampling factor


class Canvas:
    """Draw in design-pixel coordinates; everything is rendered at S× and downsampled."""

    def __init__(self, W, H):
        self.img = Image.new("RGB", (W * S, H * S), BG)
        self.d = ImageDraw.Draw(self.img)

    def font(self, path, size):
        return ImageFont.truetype(path, max(1, int(round(size * S))))

    def text(self, xy, text, font, fill, anchor=None):
        if anchor:
            self.d.text((xy[0] * S, xy[1] * S), text, font=font, fill=fill, anchor=anchor)
        else:
            self.d.text((xy[0] * S, xy[1] * S), text, font=font, fill=fill)

    def textlength(self, text, font):
        return self.d.textlength(text, font=font) / S

    def rectangle(self, box, fill):
        self.d.rectangle([box[0] * S, box[1] * S, box[2] * S, box[3] * S], fill=fill)

    def rounded_rectangle(self, box, radius=0, fill=None, outline=None, width=1):
        self.d.rounded_rectangle(
            [box[0] * S, box[1] * S, box[2] * S, box[3] * S],
            radius=radius * S, fill=fill, outline=outline, width=max(1, int(round(width * S))),
        )

    def line(self, x0, y0, x1, y1, fill, width=1):
        self.d.line([x0 * S, y0 * S, x1 * S, y1 * S], fill=fill, width=max(1, int(round(width * S))))

    def polygon(self, pts, fill):
        self.d.polygon([(p[0] * S, p[1] * S) for p in pts], fill=fill)

    def finish(self, W, H, out_path):
        out = self.img.resize((W, H), Image.LANCZOS)
        out.save(out_path)
        print("wrote", out_path, out.size)


def fit(cv, text, path, size, max_w, floor=8):
    while size > floor:
        f = cv.font(path, size)
        if cv.textlength(text, f) <= max_w:
            return f
        size -= 1
    return cv.font(path, floor)


def rr(cv, box, r, fill=None, outline=None, width=1):
    cv.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def pill(cv, x, y, text, f, fg, bg=None, outline=None, padx=14, pady=7):
    tw = cv.textlength(text, f)
    w = tw + padx * 2
    h = f.size / S + pady * 2
    rr(cv, (x, y, x + w, y + h), h / 2, fill=bg, outline=outline, width=2)
    cv.text((x + padx, y + pady - h * 0.06), text, f, fg)
    return w, h


# ---------------------------------------------------------------------------
# Cover
# ---------------------------------------------------------------------------
CATEGORIES = [
    ("URGENT", AMBER, "Card declined — portal suspended today", "Mina Park"),
    ("CUSTOMER", BLUE, "Does the linen shirt come in size M?", "Daniel Cho"),
    ("FINANCE", GREEN, "Acme Billing receipt — $49.00", "Acme Billing"),
    ("ACTION", PURPLE, "Partnership agreement by Dec 30", "Grace Lim"),
    ("FYI", MUTED, "Scheduled maintenance on Sunday", "Workspace Status"),
    ("SPAM", RED, "Grow your Instagram 10x this month", "Growth Team"),
]


def render_cover(W, H, out_path):
    cv = Canvas(W, H)
    u = W / 1600.0
    m = W * 0.045

    # soft top glow band (two bands)
    for i in range(46):
        a = 1 - i / 46
        col = (int(BG[0] + 4 * a), int(BG[1] + 22 * a), int(BG[2] + 14 * a))
        cv.rectangle((0, i * (H / 900) * 2, W, (i + 1) * (H / 900) * 2 + 1), col)

    # brand
    bs = 56 * u
    bx0, by0 = m, H * 0.06
    rr(cv, (bx0, by0, bx0 + bs, by0 + bs), 12 * u, fill=MINT)
    cv.text((bx0 + bs / 2, by0 + bs / 2 - 1), "CS", cv.font(BOLD, bs * 0.42), (10, 20, 16), anchor="mm")
    cv.text((bx0 + bs + 14 * u, by0 + 6 * u), "CRISP STUDIO", cv.font(BOLD, 17 * u), TEXT)
    cv.text((bx0 + bs + 14 * u, by0 + 30 * u), "n8n workflow · v1.0.0", cv.font(REG, 13 * u), MUTED)

    # top-right badge
    fbadge = cv.font(MONO_B, 12.5 * u)
    btxt = "IMPORT-READY JSON  ·  SETUP GUIDE"
    tw = cv.textlength(btxt, fbadge)
    bx = W - m - tw - 26 * u
    rr(cv, (bx, H * 0.065, W - m, H * 0.065 + 32 * u), 16 * u, outline=BORDER, width=2)
    cv.text((bx + 13 * u, H * 0.065 + 7 * u), btxt, fbadge, MUTED)

    # eyebrow
    ey = H * 0.17
    cv.text((m, ey), "GMAIL  →  AI  →  GOOGLE SHEETS  →  SLACK", cv.font(MONO_B, 15 * u), MINT)

    # title
    cv.text((m - 2 * u, ey + 30 * u), "Gmail AI Triage", cv.font(BOLD, 80 * u), TEXT)
    cv.text((m - 2 * u, ey + 118 * u), "+ Daily Slack Digest", cv.font(BOLD, 80 * u), TEXT)

    # paragraph
    py = ey + 228 * u
    fs = 21 * u
    cv.text((m, py), "Classifies every new email, logs it to Google Sheets and pings Slack when it is urgent —", cv.font(REG, fs), MUTED)
    cv.text((m, py + fs * 1.5), "then posts one compact 08:00 digest. Read-only Gmail: nothing is ever sent or deleted.", cv.font(REG, fs), MUTED)

    # chips
    cy = py + fs * 1.5 + 40 * u
    x = m
    fchip = cv.font(BOLD, 13 * u)
    for txt, fg in [("6 categories", MINT), ("Google Sheets log", GREEN), ("Slack alerts", PINK), ("OpenAI · Groq · OpenRouter", BLUE)]:
        w, h = pill(cv, x, cy, txt, fchip, fg, bg=CARD2, outline=BORDER)
        x += w + 10 * u

    # feature bullets (fill the lower-left area)
    by = cy + 62 * u
    fbullet = cv.font(REG, 17 * u)
    bullets = [
        "Read-only Gmail — never sends, deletes, archives or labels",
        "Logged even when the AI call fails: falls back to fyi + Review manually",
        "One Config node — 6 values to edit, no code changes",
        "Runs on n8n Cloud or self-hosted 1.x, import via JSON",
    ]
    for i, b in enumerate(bullets):
        yy = by + i * 30 * u
        cv.rounded_rectangle((m, yy + 6 * u, m + 8 * u, yy + 14 * u), radius=2 * u, fill=MINT)
        cv.text((m + 20 * u, yy), b, fbullet, MUTED)

    # bottom note
    cv.text((m, H - 54 * u), "13 nodes · 2 triggers · 4 credentials · built and tested on n8n 1.123.111", cv.font(REG, 13.5 * u), MUTED)

    # ---- right: digest card ----
    cx = W * 0.655
    cw = W - cx - m
    cy0 = H * 0.15
    ch = H - cy0 - H * 0.07
    rr(cv, (cx, cy0, cx + cw, cy0 + ch), 22 * u, fill=CARD, outline=BORDER, width=2)

    pd = 24 * u
    cv.text((cx + pd, cy0 + pd), "INBOX DIGEST", cv.font(MONO_B, 12 * u), MINT)
    cv.text((cx + pd, cy0 + pd + 20 * u), "6 emails · 1 urgent", cv.font(BOLD, 26 * u), TEXT)
    cv.text((cx + pd, cy0 + pd + 56 * u), "posted to #inbox-digest at 08:00", cv.font(REG, 12.5 * u), MUTED)

    ry = cy0 + pd + 92 * u
    row_h = (ch - (ry - cy0) - pd) / len(CATEGORIES)
    for i, (cat, col, line, who) in enumerate(CATEGORIES):
        y = ry + i * row_h
        if i:
            cv.line(cx + pd, y - 6 * u, cx + cw - pd, y - 6 * u, LINE, 2)
        fpill = cv.font(MONO_B, 10 * u)
        pw = cv.textlength(cat, fpill) + 16 * u
        rr(cv, (cx + pd, y + 4 * u, cx + pd + pw, y + 24 * u), 6 * u, fill=None, outline=col, width=2)
        cv.text((cx + pd + 8 * u, y + 7 * u), cat, fpill, col)
        frow = fit(cv, line, BOLD, 15.5 * u, cw - pd * 2)
        cv.text((cx + pd, y + 30 * u), line, frow, TEXT)
        cv.text((cx + pd, y + 52 * u), who, cv.font(REG, 12 * u), MUTED)

    cv.finish(W, H, out_path)


# ---------------------------------------------------------------------------
# Workflow map — drawn from the real workflow JSON
# ---------------------------------------------------------------------------
NODE_COLOR = {
    "n8n-nodes-base.gmailTrigger": MINT,
    "n8n-nodes-base.scheduleTrigger": MINT,
    "n8n-nodes-base.set": MUTED,
    "n8n-nodes-base.if": AMBER,
    "n8n-nodes-base.code": PURPLE,
    "n8n-nodes-base.httpRequest": BLUE,
    "n8n-nodes-base.googleSheets": GREEN,
    "n8n-nodes-base.slack": PINK,
}


def render_workflow_map(W, H, out_path):
    wf = json.loads((ROOT / "workflow" / "gmail-ai-triage-daily-digest.json").read_text(encoding="utf-8"))
    cv = Canvas(W, H)
    u = W / 1600.0

    cv.text((40 * u, 32 * u), "WORKFLOW MAP", cv.font(MONO_B, 14 * u), MINT)
    cv.text((40 * u, 56 * u), "Gmail AI Triage + Daily Slack Digest", cv.font(BOLD, 30 * u), TEXT)
    cv.text((W - 40 * u, 46 * u), "13 functional nodes · 2 triggers · 4 credentials", cv.font(REG, 15 * u), MUTED, anchor="ra")

    # design coordinates: 1600 x 900
    boxes = {
        "Gmail Trigger": (40, 150, 168, 62),
        "Config": (250, 150, 120, 62),
        "Is a new email?": (410, 150, 158, 62),
        "Prepare Email": (610, 150, 150, 62),
        "AI Triage": (800, 150, 140, 62),
        "Parse AI Result": (40, 310, 160, 62),
        "Log to TriageLog": (240, 310, 170, 62),
        "Urgent?": (450, 310, 100, 62),
        "Slack: Urgent Alert": (590, 310, 180, 62),
        "Daily Digest (08:00)": (40, 560, 200, 62),
        "Read Triage Log": (300, 560, 170, 62),
        "Build Daily Digest": (520, 560, 175, 62),
        "Slack: Daily Digest": (745, 560, 180, 62),
    }
    sx, sy = W / 1600.0, H / 900.0

    def X(v): return v * sx
    def Y(v): return v * sy

    byname = {n["name"]: n for n in wf["nodes"]}

    for name, (x, y, w, h) in boxes.items():
        n = byname[name]
        x0, y0, x1, y1 = X(x), Y(y), X(x + w), Y(y + h)
        col = NODE_COLOR.get(n["type"], MUTED)
        rr(cv, (x0, y0, x1, y1), 12 * u, fill=CARD, outline=BORDER, width=2)
        rr(cv, (x0, y0, x0 + 7 * u, y1), 3 * u, fill=col)
        f1 = fit(cv, name, BOLD, 14.5 * u, (x1 - x0) - 26 * u)
        cv.text((x0 + 16 * u, y0 + 9 * u), name, f1, TEXT)
        cv.text((x0 + 16 * u, y0 + 34 * u), n["type"].replace("n8n-nodes-base.", ""), cv.font(MONO, 10.5 * u), MUTED)

    def arrow(pts, col=MUTED):
        p2 = [(X(a), Y(b)) for a, b in pts]
        for i in range(len(p2) - 1):
            cv.line(p2[i][0], p2[i][1], p2[i + 1][0], p2[i + 1][1], col, 3)
        (x0, y0), (x1, y1) = p2[-2], p2[-1]
        ang = math.atan2(y1 - y0, x1 - x0)
        L = 11 * u
        a1, a2 = ang + 2.55, ang - 2.55
        cv.polygon([(x1, y1), (x1 + L * math.cos(a1), y1 + L * math.sin(a1)), (x1 + L * math.cos(a2), y1 + L * math.sin(a2))], col)

    # section labels
    cv.text((40 * u, 118 * u), "NEW EMAIL PATH  (Gmail Trigger)", cv.font(MONO_B, 11.5 * u), MINT)
    cv.text((40 * u, 528 * u), "DAILY DIGEST PATH  (Schedule Trigger · 08:00)", cv.font(MONO_B, 11.5 * u), MINT)

    # connections
    arrow([(208, 181), (250, 181)])
    arrow([(140, 560), (140, 480), (228, 480), (228, 181), (250, 181)])
    arrow([(370, 181), (410, 181)])
    arrow([(568, 181), (610, 181)])
    arrow([(760, 181), (800, 181)])
    arrow([(870, 212), (870, 275), (120, 275), (120, 310)])
    arrow([(200, 341), (240, 341)])
    arrow([(410, 341), (450, 341)])
    arrow([(550, 341), (590, 341)])
    arrow([(420, 212), (420, 470), (385, 470), (385, 560)], AMBER)
    arrow([(230, 591), (300, 591)])
    arrow([(470, 591), (520, 591)])
    arrow([(695, 591), (745, 591)])

    cv.text((572 * sx, 152 * sy), "true", cv.font(MONO_B, 10.5 * u), AMBER)
    cv.text((426 * sx, 470 * sy), "false", cv.font(MONO_B, 10.5 * u), AMBER)
    cv.text((556 * sx, 314 * sy), "true", cv.font(MONO_B, 10.5 * u), AMBER)

    # credentials legend
    ly = 680
    cv.text((40 * u, ly * sy), "CREDENTIALS", cv.font(MONO_B, 11.5 * u), MINT)
    creds = [
        ("Gmail OAuth2", "Gmail Trigger", MINT),
        ("Google Sheets OAuth2", "Log to TriageLog · Read Triage Log", GREEN),
        ("Slack API", "Slack: Urgent Alert · Slack: Daily Digest", PINK),
        ("HTTP Header Auth", "AI Triage — Authorization: Bearer …", BLUE),
    ]
    cw_card = (W - 80 * u - 3 * 14 * u) / 4
    for i, (name, where, col) in enumerate(creds):
        cx0 = 40 * u + i * (cw_card + 14 * u)
        rr(cv, (cx0, (ly + 24) * sy, cx0 + cw_card, (ly + 92) * sy), 10 * u, fill=CARD2, outline=BORDER, width=2)
        rr(cv, (cx0, (ly + 24) * sy, cx0 + 6 * u, (ly + 92) * sy), 3 * u, fill=col)
        cv.text((cx0 + 16 * u, (ly + 33) * sy), name, cv.font(BOLD, 13 * u), TEXT)
        fw = fit(cv, where, REG, 11.5 * u, cw_card - 28 * u)
        cv.text((cx0 + 16 * u, (ly + 56) * sy), where, fw, MUTED)

    cv.text((40 * u, 828 * sy), "Read-only Gmail: no send / delete / archive / label.   AI failures fall back to fyi + \"Review manually\".   Digest reads today's rows from TriageLog.",
            cv.font(REG, 13 * u), MUTED)
    cv.text((40 * u, 856 * sy), "Validated on n8n 1.123.111: CLI import OK · node schema OK · Code nodes ran in an n8n test harness · 51 offline assertions.",
            cv.font(REG, 13 * u), MUTED)

    cv.finish(W, H, out_path)


if __name__ == "__main__":
    render_cover(1600, 900, ASSETS / "cover-1600x900.png")
    render_cover(1200, 800, ASSETS / "cover-1200x800.png")
    render_cover(1200, 900, ASSETS / "thumbnail-1200x900.png")
    render_workflow_map(1600, 900, ASSETS / "workflow-map-1600x900.png")
