"""Generates every SVG illustration used by FitNova (exercise figures, equipment icons, backgrounds).

Run:  python scripts/generate_assets.py
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fitnova.services.exercise_data import EQUIPMENT, EXERCISES  # noqa: E402

STATIC = os.path.join(ROOT, "fitnova", "static", "img")
W = H = 240
FLOOR = 214
L_TORSO, L_UARM, L_FARM, L_THIGH, L_SHIN, L_FOOT, L_HEAD = 52, 30, 28, 42, 42, 12, 15


def vec(angle, length):
    r = math.radians(angle)
    return length * math.cos(r), length * math.sin(r)


def add(p, v):
    return p[0] + v[0], p[1] + v[1]


def skeleton(pose):
    hip = (0.0, 0.0)
    neck = add(hip, vec(pose["t"], L_TORSO))
    head = add(neck, vec(pose["t"], L_HEAD))

    def arm(a, f):
        elbow = add(neck, vec(a, L_UARM))
        return elbow, add(elbow, vec(f, L_FARM))

    def leg(th, sh):
        knee = add(hip, vec(th, L_THIGH))
        ankle = add(knee, vec(sh, L_SHIN))
        return knee, ankle, add(ankle, vec(pose.get("ft", 0), L_FOOT))

    return {"hip": hip, "neck": neck, "head": head,
            "arm": arm(pose["a"], pose["f"]), "arm2": arm(pose.get("a2", pose["a"]), pose.get("f2", pose["f"])),
            "leg": leg(pose["th"], pose["sh"]), "leg2": leg(pose.get("th2", pose["th"]), pose.get("sh2", pose["sh"]))}


def all_points(sk):
    pts = [sk["hip"], sk["neck"], sk["head"], *sk["arm"], *sk["arm2"], *sk["leg"], *sk["leg2"]]
    return pts


def line(p, q, color, w, op=1):
    return (f'<line x1="{p[0]:.1f}" y1="{p[1]:.1f}" x2="{q[0]:.1f}" y2="{q[1]:.1f}" stroke="{color}" '
            f'stroke-width="{w}" stroke-linecap="round" stroke-opacity="{op}"/>')


def circle(c, r, fill, stroke="none", sw=0):
    return f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def hand_prop(kind, p):
    x, y = p
    if kind == "dumbbell":
        return (f'<rect x="{x-3}" y="{y-3}" width="6" height="6" fill="#cbd5e1"/>'
                f'<rect x="{x-14}" y="{y-6}" width="8" height="12" rx="2" fill="#f43f5e"/>'
                f'<rect x="{x+6}" y="{y-6}" width="8" height="12" rx="2" fill="#f43f5e"/>'
                f'<rect x="{x-6}" y="{y-2}" width="12" height="4" fill="#94a3b8"/>')
    if kind == "plate":
        return circle(p, 14, "#f43f5e", "#fb7185", 2) + circle(p, 5, "#0f172a") + circle(p, 2, "#cbd5e1")
    if kind == "kettlebell":
        return (f'<path d="M{x-8},{y-4} a8,9 0 0 1 16,0" fill="none" stroke="#94a3b8" stroke-width="3.5"/>'
                f'<circle cx="{x}" cy="{y+8}" r="12" fill="#f59e0b" stroke="#fbbf24" stroke-width="2"/>')
    if kind == "grip":
        return f'<rect x="{x-12}" y="{y-2.5}" width="24" height="5" rx="2.5" fill="#cbd5e1"/>'
    return ""


def scene_back(name, pts, ctx):
    """Scenery drawn behind the figure."""
    out = []
    fl = ctx["floor"]
    hip, neck = pts["hip"], pts["neck"]
    if name == "bench":
        top = hip[1] + 5
        out.append(f'<rect x="{neck[0]-34:.1f}" y="{top:.1f}" width="{hip[0]-neck[0]+58:.1f}" height="9" rx="3" fill="#475569"/>')
        for bx in (neck[0] - 20, hip[0] + 14):
            out.append(f'<rect x="{bx:.1f}" y="{top+9:.1f}" width="5" height="{fl-top-9:.1f}" fill="#334155"/>')
        out.append(f'<rect x="{neck[0]+10:.1f}" y="{top-70:.1f}" width="5" height="70" fill="#334155"/>'
                   f'<rect x="{neck[0]+2:.1f}" y="{top-70:.1f}" width="21" height="5" rx="2" fill="#64748b"/>')
    elif name == "dipbench":
        hand = pts["arm"][1]
        out.append(f'<rect x="{hand[0]-48:.1f}" y="{hand[1]+4:.1f}" width="60" height="9" rx="3" fill="#475569"/>')
        for bx in (hand[0] - 42, hand[0] + 4):
            out.append(f'<rect x="{bx:.1f}" y="{hand[1]+13:.1f}" width="5" height="{fl-hand[1]-13:.1f}" fill="#334155"/>')
    elif name == "pullup":
        hand = pts["arm"][1]
        out.append(f'<rect x="{hand[0]-50:.1f}" y="{hand[1]-8:.1f}" width="6" height="{fl-hand[1]+8:.1f}" fill="#334155"/>'
                   f'<rect x="{hand[0]+44:.1f}" y="{hand[1]-8:.1f}" width="6" height="{fl-hand[1]+8:.1f}" fill="#334155"/>'
                   f'<rect x="{hand[0]-52:.1f}" y="{hand[1]-6:.1f}" width="104" height="6" rx="3" fill="#94a3b8"/>')
    elif name in ("cable", "lat"):
        hand = pts["arm"][1]
        px = hand[0] + (24 if name == "cable" else 6)
        out.append(f'<rect x="{px+34:.1f}" y="10" width="14" height="{fl-10:.1f}" rx="4" fill="#334155"/>'
                   f'<rect x="{px+40:.1f}" y="40" width="30" height="{fl-60:.1f}" rx="3" fill="#1e293b" stroke="#475569"/>')
        out.append(f'<line x1="{px+34:.1f}" y1="24" x2="{px:.1f}" y2="24" stroke="#64748b" stroke-width="5" stroke-linecap="round"/>')
        out.append(circle((px, 24), 6, "#94a3b8"))
        out.append(f'<line x1="{px:.1f}" y1="24" x2="{hand[0]:.1f}" y2="{hand[1]:.1f}" stroke="#e2e8f0" stroke-width="1.6"/>')
        if name == "lat":
            hip = pts["hip"]
            out.append(f'<rect x="{hip[0]-20:.1f}" y="{hip[1]+6:.1f}" width="40" height="7" rx="3" fill="#475569"/>'
                       f'<rect x="{hip[0]-4:.1f}" y="{hip[1]+13:.1f}" width="6" height="{fl-hip[1]-13:.1f}" fill="#334155"/>')
    elif name == "treadmill":
        out.append(f'<rect x="20" y="{fl-4}" width="200" height="10" rx="5" fill="#334155"/>'
                   f'<rect x="222" y="40" width="6" height="{fl-36}" fill="#475569"/>'
                   f'<rect x="182" y="28" width="52" height="16" rx="4" fill="#0f172a" stroke="#22d3ee"/>'
                   f'<text x="208" y="40" font-size="9" fill="#22d3ee" text-anchor="middle" font-family="monospace">10.0 km/h</text>')
    return "".join(out)


def render_pose(ex, pose, idx):
    opts = ex["opts"]
    zoom = opts.get("zoom", 1.0)
    vw, vh = W / zoom, H / zoom
    floor = FLOOR / zoom
    sk = skeleton(pose)
    pts = all_points(sk)
    mode = opts.get("ground", "all")
    align = opts.get("align", "foot")
    # vertical placement
    if pose.get("anchor"):
        dy = 40 / zoom - sk["arm"][1][1] if False else (vh * 0.2) - sk["arm"][1][1]
    else:
        if mode == "foot":
            ground_y = max(sk["leg"][2][1], sk["leg"][1][1], sk["leg2"][2][1], sk["leg2"][1][1])
        else:
            ground_y = max(p[1] for p in pts)
            if "hand" in str(mode):
                ground_y = sk["arm"][1][1]
        dy = floor - ground_y - pose.get("lift", 0)
    # horizontal placement
    if align == "anchor":
        dx = vw / 2 - sk["arm"][1][0]
    elif align == "center":
        xs = [p[0] for p in pts]
        dx = vw / 2 - (min(xs) + max(xs)) / 2
    else:
        dx = vw * 0.42 - sk["leg"][1][0]

    def S(p):
        return (p[0] + dx, p[1] + dy)

    pts2 = {k: (S(v) if isinstance(v[0], float) or isinstance(v[0], int) else v) for k, v in sk.items() if k in ("hip", "neck", "head")}
    for k in ("arm", "arm2", "leg", "leg2"):
        pts2[k] = tuple(S(p) for p in sk[k])

    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vw:.1f} {vh:.1f}" width="{W}" height="{H}">',
           '<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0f172a"/><stop offset="1" stop-color="#1e1b4b"/></linearGradient>'
           '<pattern id="gr" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="#ffffff" stroke-opacity=".04"/></pattern></defs>',
           f'<rect width="{vw:.1f}" height="{vh:.1f}" rx="18" fill="url(#bg)"/><rect width="{vw:.1f}" height="{vh:.1f}" rx="18" fill="url(#gr)"/>',
           f'<rect x="0" y="{floor:.1f}" width="{vw:.1f}" height="{vh-floor:.1f}" fill="#0b1226"/>',
           f'<line x1="0" y1="{floor:.1f}" x2="{vw:.1f}" y2="{floor:.1f}" stroke="#34d399" stroke-opacity=".55" stroke-width="2"/>']
    svg.append(scene_back(opts.get("scene", ""), pts2, {"floor": floor}))

    hip, neck, head = pts2["hip"], pts2["neck"], pts2["head"]
    far = "#059669"
    # far limbs
    svg.append(line(neck, pts2["arm2"][0], far, 6, .8) + line(pts2["arm2"][0], pts2["arm2"][1], far, 6, .8))
    svg.append(line(hip, pts2["leg2"][0], far, 7, .8) + line(pts2["leg2"][0], pts2["leg2"][1], far, 7, .8) + line(pts2["leg2"][1], pts2["leg2"][2], far, 5, .8))
    # torso
    svg.append(line(hip, neck, "#6366f1", 12))
    # near legs / arms
    svg.append(line(hip, pts2["leg"][0], "#34d399", 8) + line(pts2["leg"][0], pts2["leg"][1], "#34d399", 8) + line(pts2["leg"][1], pts2["leg"][2], "#a7f3d0", 5))
    svg.append(line(neck, pts2["arm"][0], "#34d399", 7) + line(pts2["arm"][0], pts2["arm"][1], "#34d399", 7))
    svg.append(circle(pts2["arm"][1], 4.5, "#fde68a"))
    # props
    ctx_hand = pts2["arm"][1]
    if pose.get("band"):
        foot = pts2["leg"][2] if pose["band"] == "foot" else pts2["leg"][1]
        svg.append(f'<path d="M{ctx_hand[0]:.1f},{ctx_hand[1]:.1f} L{foot[0]:.1f},{foot[1]:.1f}" stroke="#f59e0b" stroke-width="3" stroke-dasharray="2 3" fill="none"/>')
    if pose.get("hand"):
        svg.append(hand_prop(pose["hand"], ctx_hand))
    if pose.get("neck_plate"):
        svg.append(circle((neck[0] - 9, neck[1] + 7), 14, "#f43f5e", "#fb7185", 2) + circle((neck[0] - 9, neck[1] + 7), 4, "#0f172a"))
    if pose.get("rope") == "over":
        svg.append(f'<path d="M{ctx_hand[0]:.1f},{ctx_hand[1]:.1f} C{ctx_hand[0]-10:.1f},{head[1]-40:.1f} {ctx_hand[0]+60:.1f},{head[1]-40:.1f} {ctx_hand[0]+40:.1f},{ctx_hand[1]+30:.1f}" stroke="#f59e0b" stroke-width="2.5" fill="none"/>')
    if pose.get("rope") == "under":
        foot = pts2["leg"][2]
        svg.append(f'<path d="M{ctx_hand[0]:.1f},{ctx_hand[1]:.1f} C{ctx_hand[0]-30:.1f},{floor+10:.1f} {ctx_hand[0]+60:.1f},{floor+10:.1f} {foot[0]+25:.1f},{ctx_hand[1]-10:.1f}" stroke="#f59e0b" stroke-width="2.5" fill="none"/>')
    # head
    svg.append(circle(head, 10.5, "#fde68a", "#fbbf24", 2))
    svg.append(circle((head[0] + 4, head[1] - 1), 1.5, "#1f2937"))
    svg.append(f'<text x="{vw-12:.1f}" y="22" text-anchor="end" font-family="Inter,Arial,sans-serif" font-size="13" font-weight="700" fill="#a7f3d0">{ex["labels"][idx]}</text>')
    svg.append("</svg>")
    return "\n".join(svg)


# ---------------------------------------------------------------- equipment icons
def icon_wrap(inner, c1, c2):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96" width="96" height="96"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient></defs>'
            f'<rect width="96" height="96" rx="24" fill="url(#g)"/>{inner}</svg>')


ICONS = {
    "bodyweight": ('<circle cx="48" cy="24" r="9" fill="#fff"/><path d="M48 34v26M48 42l-18 10M48 42l18 10M48 60l-14 22M48 60l14 22" stroke="#fff" stroke-width="7" stroke-linecap="round" fill="none"/>', "#10b981", "#047857"),
    "dumbbells": ('<g fill="#fff"><rect x="14" y="34" width="10" height="28" rx="3"/><rect x="24" y="28" width="10" height="40" rx="3"/><rect x="62" y="28" width="10" height="40" rx="3"/><rect x="72" y="34" width="10" height="28" rx="3"/><rect x="34" y="44" width="28" height="8"/></g>', "#6366f1", "#4338ca"),
    "barbell": ('<g fill="#fff"><rect x="8" y="46" width="80" height="5" rx="2"/><rect x="14" y="24" width="9" height="49" rx="3"/><rect x="25" y="30" width="7" height="37" rx="3"/><rect x="64" y="30" width="7" height="37" rx="3"/><rect x="73" y="24" width="9" height="49" rx="3"/></g>', "#f43f5e", "#be123c"),
    "kettlebell": ('<path d="M33 38a15 15 0 0 1 30 0" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round"/><circle cx="48" cy="58" r="22" fill="#fff"/><circle cx="48" cy="58" r="9" fill="#f59e0b"/>', "#f59e0b", "#b45309"),
    "bands": ('<path d="M20 60c0-30 56-30 56 0s-56 30-56 0z" stroke="#fff" stroke-width="7" fill="none"/><path d="M30 60c0-16 36-16 36 0" stroke="#fde68a" stroke-width="4" fill="none"/>', "#ec4899", "#9d174d"),
    "pullup_bar": ('<g fill="#fff"><rect x="12" y="24" width="72" height="8" rx="4"/><rect x="16" y="24" width="7" height="52" rx="2"/><rect x="73" y="24" width="7" height="52" rx="2"/></g><path d="M48 32v22M40 54h16" stroke="#fde68a" stroke-width="5" stroke-linecap="round"/>', "#0ea5e9", "#0369a1"),
    "bench": ('<g fill="#fff"><rect x="14" y="40" width="68" height="14" rx="5"/><rect x="22" y="54" width="8" height="22"/><rect x="66" y="54" width="8" height="22"/></g>', "#8b5cf6", "#5b21b6"),
    "cable": ('<g fill="#fff"><rect x="62" y="14" width="14" height="70" rx="4"/><circle cx="40" cy="22" r="8"/></g><path d="M40 30v36" stroke="#fde68a" stroke-width="3"/><rect x="30" y="66" width="20" height="6" rx="3" fill="#fff"/><path d="M62 22H44" stroke="#fff" stroke-width="5"/>', "#14b8a6", "#0f766e"),
    "jump_rope": ('<path d="M30 22c-14 30 0 52 18 52s32-22 18-52" stroke="#fff" stroke-width="5" fill="none"/><rect x="24" y="14" width="10" height="18" rx="4" fill="#fde68a"/><rect x="62" y="14" width="10" height="18" rx="4" fill="#fde68a"/>', "#f97316", "#c2410c"),
    "mat": ('<rect x="14" y="38" width="68" height="24" rx="12" fill="#fff"/><circle cx="26" cy="50" r="12" fill="#a7f3d0"/><circle cx="26" cy="50" r="5" fill="#fff"/>', "#22c55e", "#15803d"),
    "treadmill": ('<rect x="14" y="62" width="62" height="10" rx="5" fill="#fff"/><path d="M70 62L78 22M70 22h14" stroke="#fff" stroke-width="6" stroke-linecap="round" fill="none"/><circle cx="34" cy="38" r="6" fill="#fde68a"/><path d="M34 44v10M34 48l-8 6M34 48l8 4" stroke="#fde68a" stroke-width="4" stroke-linecap="round" fill="none"/>', "#06b6d4", "#0e7490"),
}


# ---------------------------------------------------------------- backgrounds
def dumbbell(x, y, s=1, c="#1e293b", plate="#334155"):
    return (f'<g transform="translate({x},{y}) scale({s})"><rect x="-34" y="-3" width="68" height="6" fill="#64748b"/>'
            f'<rect x="-42" y="-14" width="10" height="28" rx="3" fill="{plate}"/><rect x="-32" y="-10" width="7" height="20" rx="2" fill="{c}"/>'
            f'<rect x="32" y="-14" width="10" height="28" rx="3" fill="{plate}"/><rect x="25" y="-10" width="7" height="20" rx="2" fill="{c}"/></g>')


def plate(cx, cy, r, color):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}"/><circle cx="{cx}" cy="{cy}" r="{r*.82:.0f}" fill="none" stroke="#000" stroke-opacity=".25" stroke-width="{r*.05:.1f}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r*.55:.0f}" fill="none" stroke="#fff" stroke-opacity=".12" stroke-width="{r*.03:.1f}"/><circle cx="{cx}" cy="{cy}" r="{r*.16:.0f}" fill="#0b1020"/>')


def kettle(x, y, s, color):
    return (f'<g transform="translate({x},{y}) scale({s})"><path d="M-30,-46 a30,34 0 0 1 60,0" fill="none" stroke="{color}" stroke-width="13"/>'
            f'<circle cx="0" cy="0" r="52" fill="{color}"/><ellipse cx="-16" cy="-18" rx="12" ry="18" fill="#fff" opacity=".1"/></g>')


def bg_hero():
    p = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice">',
         '<defs><linearGradient id="s" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#070b1a"/><stop offset=".55" stop-color="#1b1546"/><stop offset="1" stop-color="#053b3a"/></linearGradient>'
         '<linearGradient id="fl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0f172a"/><stop offset="1" stop-color="#020617"/></linearGradient>'
         '<linearGradient id="bm" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#34d399" stop-opacity=".35"/><stop offset="1" stop-color="#34d399" stop-opacity="0"/></linearGradient>'
         '<radialGradient id="gl" cx=".7" cy=".35" r=".6"><stop offset="0" stop-color="#6366f1" stop-opacity=".45"/><stop offset="1" stop-color="#6366f1" stop-opacity="0"/></radialGradient></defs>',
         '<rect width="1600" height="900" fill="url(#s)"/><rect width="1600" height="900" fill="url(#gl)"/>']
    for x in (250, 620, 990, 1360):  # window light beams
        p.append(f'<polygon points="{x},0 {x+90},0 {x+330},700 {x-170},700" fill="url(#bm)" opacity=".5"/>')
    for i in range(10):  # wall panels
        p.append(f'<rect x="{i*165}" y="120" width="2" height="520" fill="#fff" opacity=".04"/>')
    p.append('<rect x="0" y="640" width="1600" height="260" fill="url(#fl)"/><rect x="0" y="640" width="1600" height="3" fill="#34d399" opacity=".6"/>')
    # rack with dumbbells (left)
    p.append('<g opacity=".95"><rect x="60" y="430" width="470" height="12" fill="#1e293b"/><rect x="60" y="560" width="470" height="12" fill="#1e293b"/>'
             '<rect x="70" y="430" width="12" height="210" fill="#0f172a"/><rect x="505" y="430" width="12" height="210" fill="#0f172a"/><rect x="285" y="430" width="12" height="210" fill="#0f172a"/></g>')
    for i in range(6):
        s = .55 + i * .08
        p.append(dumbbell(120 + i * 68, 415 - 2, s, "#475569", "#64748b"))
        p.append(dumbbell(120 + i * 68, 545 - 2, s, "#475569", "#64748b"))
    # kettlebells row
    for i, (c, sc) in enumerate([("#6366f1", .6), ("#10b981", .75), ("#f43f5e", .9), ("#f59e0b", 1.0)]):
        p.append(kettle(640 + i * 150, 610 - sc * 10, sc, c))
    # big barbell (right)
    p.append('<rect x="900" y="560" width="660" height="14" rx="6" fill="#94a3b8"/>')
    p.append(plate(1140, 567, 115, "#e11d48") + plate(1180, 567, 98, "#2563eb") + plate(1215, 567, 80, "#16a34a"))
    p.append(plate(1440, 567, 80, "#16a34a") + plate(1475, 567, 98, "#2563eb") + plate(1515, 567, 115, "#e11d48"))
    p.append('<rect x="1255" y="552" width="160" height="30" rx="6" fill="#cbd5e1"/>')
    # floor reflections
    p.append('<ellipse cx="1330" cy="690" rx="380" ry="26" fill="#000" opacity=".35"/><ellipse cx="400" cy="660" rx="300" ry="16" fill="#000" opacity=".3"/>')
    # neon heartbeat line
    p.append('<polyline points="0,800 300,800 340,760 380,840 430,730 480,800 1600,800" fill="none" stroke="#22d3ee" stroke-width="3" opacity=".55"/>')
    p.append('<polyline points="0,800 300,800 340,760 380,840 430,730 480,800 1600,800" fill="none" stroke="#22d3ee" stroke-width="10" opacity=".1"/>')
    p.append("</svg>")
    return "".join(p)


def bg_auth():
    p = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 1200" preserveAspectRatio="xMidYMid slice"><defs>'
         '<linearGradient id="a" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b1020"/><stop offset=".6" stop-color="#2a1a6e"/><stop offset="1" stop-color="#064e3b"/></linearGradient></defs>'
         '<rect width="900" height="1200" fill="url(#a)"/>']
    for i in range(18):
        p.append(f'<circle cx="{(i*173)%900}" cy="{(i*251)%1200}" r="{20+(i*13)%50}" fill="#fff" opacity=".03"/>')
    p.append(plate(250, 380, 230, "#e11d48") + plate(330, 420, 190, "#2563eb") + plate(640, 800, 260, "#16a34a") + plate(540, 880, 150, "#f59e0b"))
    p.append(kettle(220, 980, 1.4, "#6366f1"))
    p.append('<rect x="-20" y="1040" width="940" height="14" fill="#34d399" opacity=".35"/>')
    p.append("</svg>")
    return "".join(p)


def bg_pattern():
    s = "#8b95b5"
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="260" height="260" viewBox="0 0 260 260" fill="none" stroke="' + s + '" stroke-opacity=".13" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">'
            '<g transform="translate(30,40)"><rect x="0" y="-8" width="6" height="16"/><rect x="6" y="-12" width="6" height="24"/><rect x="36" y="-12" width="6" height="24"/><rect x="42" y="-8" width="6" height="16"/><line x1="12" y1="0" x2="36" y2="0"/></g>'
            '<g transform="translate(150,40)"><path d="M0 14C-12 4-12-10 0-10c6 0 9 4 12 8 3-4 6-8 12-8 12 0 12 14 0 24l-12 12z" transform="scale(.8)"/></g>'
            '<g transform="translate(40,140)"><path d="M0 0l10-20 10 40 10-30 8 14h14"/></g>'
            '<g transform="translate(160,150)"><path d="M0-14a14 16 0 0 1 28 0"/><circle cx="14" cy="6" r="16"/></g>'
            '<g transform="translate(110,220)"><path d="M0-12l-8 14h10l-4 14 14-18h-10l6-10z"/></g>'
            '<g transform="translate(222,224)"><path d="M0-12C-8 0-10 4-10 8a10 10 0 0 0 20 0c0-4-2-8-10-20z"/></g></svg>')


def bg_banner():
    p = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 260" preserveAspectRatio="xMidYMid slice"><defs><linearGradient id="b" x1="0" y1="0" x2="1" y2="0">'
         '<stop offset="0" stop-color="#0b1020"/><stop offset=".6" stop-color="#2a1a6e"/><stop offset="1" stop-color="#065f46"/></linearGradient></defs><rect width="1200" height="260" fill="url(#b)"/>']
    p.append(plate(1060, 150, 150, "#e11d48") + plate(1110, 150, 120, "#2563eb") + plate(1150, 150, 92, "#16a34a"))
    p.append('<rect x="760" y="143" width="440" height="14" rx="6" fill="#94a3b8"/>')
    for i in range(7):
        p.append(dumbbell(90 + i * 62, 220, .5 + i * .06, "#475569", "#64748b"))
    p.append('<polyline points="0,60 260,60 290,30 320,90 360,20 400,60 700,60" fill="none" stroke="#22d3ee" stroke-width="2.5" opacity=".6"/></svg>')
    return "".join(p)


def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def main():
    for ex in EXERCISES:
        for i, pose in enumerate(ex["frames"]):
            write(os.path.join(STATIC, "exercises", f"{ex['id']}-{i+1}.svg"), render_pose(ex, pose, i))
    for k, (inner, c1, c2) in ICONS.items():
        write(os.path.join(STATIC, "equipment", f"{k}.svg"), icon_wrap(inner, c1, c2))
    write(os.path.join(STATIC, "bg", "hero.svg"), bg_hero())
    write(os.path.join(STATIC, "bg", "auth.svg"), bg_auth())
    write(os.path.join(STATIC, "bg", "pattern.svg"), bg_pattern())
    write(os.path.join(STATIC, "bg", "banner.svg"), bg_banner())
    print(f"Generated {sum(len(e['frames']) for e in EXERCISES)} exercise frames, {len(ICONS)} icons, 4 backgrounds")


if __name__ == "__main__":
    main()
