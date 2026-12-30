#!/usr/bin/env python3
"""Open3A-v2: a parametric TPU case for the Nothing Phone (3a).

Examples
    python open3a.py                          # slots, dots and the fit test
    python open3a.py --style slots --back 4.4 # thicker back for more camera clearance
    python open3a.py --clearance 0.1          # tighter fit

All dimensions are in millimetres.

Coordinates
    Phone features are given as seen from the BACK of the phone:
    x to the right, y up, origin at the centre of the phone.
    In the model, z = 0 is the outer back (the print bed) and +z points
    towards the screen, so model X is the mirrored back-view x.
"""
import argparse
import math
from pathlib import Path

import cadquery as cq
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

# --------------------------------------------------------------------------
# Phone (3a) reference dimensions, see docs/phone-3a-dimensions.md
# --------------------------------------------------------------------------
PHONE_W, PHONE_H, PHONE_T = 77.50, 163.52, 8.35
PHONE_CORNER_R = 9.2

CAMERA_CENTRE = (0.17, 44.77)          # raised camera island
CAMERA_W, CAMERA_H = 50.30, 24.15
FLASH = (-6.50, 64.27)
REAR_MIC = (25.90, 68.00)

STRIP_W = 2.5                          # width of the light strips
STRIPS = [
    dict(kind="arc", c=(-0.06, 44.87), r=31.50, a0=121.4, a1=161.6, dots=10),  # top left
    dict(kind="arc", c=(0.10, 44.83), r=31.48, a0=-30.7, a1=13.7, dots=11),    # right
    dict(kind="line", c=(-25.23, 25.85), half=5.05, angle=-53.0, dots=5),      # bottom left
]

# Button spans along y. side: +1 = right in back view, -1 = left in back view.
# proud: how far the pad stands out from the case wall.
BUTTONS = [
    dict(name="volume up", side=1, y=(12.90, 25.30), proud=0.6),
    dict(name="volume down", side=1, y=(-1.90, 10.35), proud=0.6),
    dict(name="power", side=-1, y=(4.20, 18.95), proud=0.6),
    dict(name="essential key", side=-1, y=(-16.70, -6.85), proud=-0.2),
]


def rad(a):
    return math.radians(a)


# --------------------------------------------------------------------------
# Basic solids
# --------------------------------------------------------------------------
def rounded_rect(size):
    w, h, r = size
    return cq.Sketch().rect(w, h).vertices().fillet(r)


def prism(size, z0, z1):
    return cq.Workplane("XY", origin=(0, 0, z0)).placeSketch(rounded_rect(size)).extrude(z1 - z0)


def loft_rects(size0, z0, size1, z1):
    top = rounded_rect(size1).moved(cq.Location(cq.Vector(0, 0, z1 - z0)))
    return cq.Workplane("XY", origin=(0, 0, z0)).placeSketch(rounded_rect(size0), top).loft(ruled=True)


def cylinder(p, d, z0, z1):
    return cq.Workplane("XY", origin=(-p[0], p[1], z0)).circle(d / 2).extrude(z1 - z0)


def cone(p, d0, z0, d1, z1):
    return cq.Workplane(obj=cq.Solid.makeCone(
        d0 / 2, d1 / 2, z1 - z0, cq.Vector(-p[0], p[1], z0), cq.Vector(0, 0, 1)))


def camera_pill(grow0, z0, grow1, z1):
    """Camera island outline, grown by grow0/grow1 per side at z0/z1."""
    def outline(g):
        return cq.Sketch().slot(CAMERA_W - CAMERA_H, CAMERA_H + 2 * g)
    wp = cq.Workplane("XY", origin=(-CAMERA_CENTRE[0], CAMERA_CENTRE[1], z0))
    if grow0 == grow1:
        return wp.placeSketch(outline(grow0)).extrude(z1 - z0)
    top = outline(grow1).moved(cq.Location(cq.Vector(0, 0, z1 - z0)))
    return wp.placeSketch(outline(grow0), top).loft(ruled=True)


# --------------------------------------------------------------------------
# Light strips
# --------------------------------------------------------------------------
def strip_wire(s, half_w, z):
    """Closed outline of a strip with round ends, in model coordinates."""
    cx, cy = -s["c"][0], s["c"][1]
    wp = cq.Workplane("XY", origin=(0, 0, z))
    if s["kind"] == "arc":
        r, a0, a1 = s["r"], 180 - s["a1"], 180 - s["a0"]
        am = (a0 + a1) / 2

        def p(rr, a):
            return cx + rr * math.cos(rad(a)), cy + rr * math.sin(rad(a))

        def end(a, sign):
            x, y = p(r, a)
            return x - sign * half_w * math.sin(rad(a)), y + sign * half_w * math.cos(rad(a))

        return (wp.moveTo(*p(r + half_w, a0))
                .threePointArc(p(r + half_w, am), p(r + half_w, a1))
                .threePointArc(end(a1, 1), p(r - half_w, a1))
                .threePointArc(p(r - half_w, am), p(r - half_w, a0))
                .threePointArc(end(a0, -1), p(r + half_w, a0))
                .close().wire().val())

    a, h = 180 - s["angle"], s["half"]
    ux, uy = math.cos(rad(a)), math.sin(rad(a))

    def q(t, n):
        return cx + ux * t - uy * n, cy + uy * t + ux * n

    return (wp.moveTo(*q(-h, half_w)).lineTo(*q(h, half_w))
            .threePointArc(q(h + half_w, 0), q(h, -half_w))
            .lineTo(*q(-h, -half_w))
            .threePointArc(q(-h - half_w, 0), q(-h, half_w))
            .close().wire().val())


def strip_solid(s, half_w0, z0, half_w1, z1):
    return cq.Workplane(obj=cq.Solid.makeLoft(
        [strip_wire(s, half_w0, z0), strip_wire(s, half_w1, z1)], True))


def strip_centreline(s):
    """Strip centreline in back-view coordinates."""
    cx, cy = s["c"]
    if s["kind"] == "arc":
        angles = [s["a0"] + (s["a1"] - s["a0"]) * i / 60 for i in range(61)]
        return LineString([(cx + s["r"] * math.cos(rad(a)), cy + s["r"] * math.sin(rad(a))) for a in angles])
    dx, dy = s["half"] * math.cos(rad(s["angle"])), s["half"] * math.sin(rad(s["angle"]))
    return LineString([(cx - dx, cy - dy), (cx + dx, cy + dy)])


def strip_dots(s):
    """Evenly spaced hole centres along a strip, in back-view coordinates."""
    line, n = strip_centreline(s), s["dots"]
    step = (line.length + STRIP_W) / n
    at = [min(max(step * (k + 0.5) - STRIP_W / 2, 0), line.length) for k in range(n)]
    return [line.interpolate(d).coords[0] for d in at]


# --------------------------------------------------------------------------
# The case
# --------------------------------------------------------------------------
class Case:
    def __init__(self, back=3.6, skin=1.6, wall=2.4, clearance=0.2):
        self.back = back                # total back thickness
        self.skin = skin                # solid outer layer; the rest is honeycomb
        self.wall = wall                # side wall thickness
        self.outer_r = 9.0              # squarer than the cavity, so the corners are thicker
        self.lip_in = 1.6               # how far the screen lip reaches inwards
        self.lip_rise = 0.95            # height over which the lip slopes in
        self.lip_z = back + PHONE_T - 0.35
        self.top = back + PHONE_T + 1.25
        self.camera_gap = 0.5
        self.slot_in, self.slot_out = 3.2, 4.8   # slot width at the phone / outside
        self.dot_d, self.dot_skin = 1.8, 1.2
        self.hex_size, self.hex_web = 8.0, 1.2
        self.mid = back + PHONE_T / 2   # height of the middle of the phone frame

        self.cw = PHONE_W + 2 * clearance
        self.ch = PHONE_H + 2 * clearance
        self.cr = PHONE_CORNER_R + clearance

    # -- parts -------------------------------------------------------------
    def shell(self):
        w, h, r = self.cw + 2 * self.wall, self.ch + 2 * self.wall, self.outer_r
        c, f = 1.2, 0.9                 # bed-side chamfer, screen-side chamfer
        return (loft_rects((w - 2 * c, h - 2 * c, r - c), 0, (w, h, r), c)
                .union(prism((w, h, r), c, self.top - f))
                .union(loft_rects((w, h, r), self.top - f,
                                  (w - 1.6 * f, h - 1.6 * f, r - 0.8 * f), self.top)))

    def cavity(self):
        w, h, r, i = self.cw, self.ch, self.cr, self.lip_in
        lip = (w - 2 * i, h - 2 * i, r - i)
        z = self.lip_z + self.lip_rise
        return (loft_rects((w - 1.6, h - 1.6, r - 0.8), self.back, (w, h, r), self.back + 0.8)
                .union(prism((w, h, r), self.back + 0.8, self.lip_z))
                .union(loft_rects((w, h, r), self.lip_z, lip, z))
                .union(prism(lip, z, self.top + 1)))

    def corner_channels(self):
        """Vertical air channels in the inner corners, with cone tops so they print unsupported."""
        r, z1 = 1.6, self.lip_z - 1.7
        for sx in (1, -1):
            for sy in (1, -1):
                for a in (18, 45, 72):
                    d = self.cr - 0.6
                    x = sx * (self.cw / 2 - self.cr + d * math.cos(rad(a)))
                    y = sy * (self.ch / 2 - self.cr + d * math.sin(rad(a)))
                    yield (cylinder((-x, y), 2 * r, self.back, z1)
                           .union(cone((-x, y), 2 * r, z1, 0.1, z1 + r)))

    def honeycomb_cells(self):
        """2D cell outlines in back-view coordinates, kept clear of every opening."""
        half = (CAMERA_W - CAMERA_H) / 2
        cx, cy = CAMERA_CENTRE
        camera = LineString([(cx - half, cy), (cx + half, cy)]).buffer(CAMERA_H / 2 + self.camera_gap + 2.4, 32)
        solid = [camera, Point(FLASH).buffer(5.7, 32), Point(REAR_MIC).buffer(3.2, 32)]
        solid += [strip_centreline(s).buffer(self.slot_in / 2 + 1.6, 16) for s in STRIPS]
        x, y = self.cw / 2 - 3, self.ch / 2 - 3
        region = box(-x, -y, x, y).buffer(-6.4).buffer(6.4, 16).difference(unary_union(solid))

        pitch, r = self.hex_size + self.hex_web, self.hex_size / math.sqrt(3)
        for j in range(-14, 15):
            for i in range(-8, 9):
                ox, oy = i * pitch + (pitch / 2 if j % 2 else 0), j * pitch * math.sqrt(3) / 2
                cell = Polygon([(ox + r * math.sin(rad(60 * k)), oy + r * math.cos(rad(60 * k)))
                                for k in range(6)]).intersection(region)
                cell = cell.buffer(-0.9).buffer(0.9, 3)       # drop slivers, round tight corners
                for part in getattr(cell, "geoms", [cell]):
                    if part.geom_type == "Polygon" and part.area > 10:
                        yield part.simplify(0.02)

    def honeycomb(self):
        solids = []
        for cell in self.honeycomb_cells():
            pts = [(-x, y) for x, y in list(cell.exterior.coords)[:-1]]
            solids.append(cq.Workplane("XY", origin=(0, 0, self.skin)).polyline(pts).close()
                          .extrude(self.back - self.skin + 0.5).val())
        return cq.Workplane(obj=cq.Compound.makeCompound(solids))

    def button(self, b):
        """Covered button: returns (relief, groove, pad)."""
        side, (y0, y1) = -b["side"], b["y"]
        yc, length = (y0 + y1) / 2, y1 - y0

        def slab(d0, s0, d1, s1):       # d = depth into the wall from the cavity face
            plane = cq.Plane(origin=(side * (self.cw / 2 + d0), yc, self.mid),
                             xDir=(0, 1, 0), normal=(side, 0, 0))
            top = rounded_rect(s1).moved(cq.Location(cq.Vector(0, 0, d1 - d0)))
            return cq.Workplane(plane).placeSketch(rounded_rect(s0), top).loft(ruled=True)

        # inner pocket, so the case never presses the phone's button by itself
        relief = slab(-0.5, (length + 1.6, 5.0, 1.2), 0.5, (length + 1.6, 5.0, 1.2))
        # outer groove, leaving a 0.8 mm membrane around the pad
        groove = slab(1.3, (length + 2.0, 6.0, 2.0), self.wall + 0.1, (length + 4.2, 8.2, 3.0))
        out = self.wall + b["proud"]
        pad = slab(1.2, (length + 0.2, 4.8, 1.6), out, (length - 1.8, 4.8 - 1.5 * (out - 1.2), 1.0))
        return relief, groove, pad

    def bottom_slot(self, x0, x1, height):
        return (cq.Workplane("XZ", origin=(0, -self.ch / 2 + 0.5, 0)).center((x0 + x1) / 2, self.mid)
                .placeSketch(cq.Sketch().slot((x1 - x0) - height, height)).extrude(self.wall + 3))

    # -- assembly ----------------------------------------------------------
    def build(self, style="slots"):
        t = self.back
        body = self.shell().cut(self.cavity())
        for channel in self.corner_channels():
            body = body.cut(channel)
        body = body.cut(self.honeycomb())

        # camera window with an outward flare
        g = self.camera_gap
        body = body.cut(camera_pill(g, 0.9, g, t + 0.5)).cut(camera_pill(g + 0.9, 0, g, 0.9))
        # flash (conical, so the case stays out of the light) and rear microphone
        body = body.cut(cone(FLASH, 9.4, 0, 5.5, t)).cut(cylinder(FLASH, 5.5, t, t + 0.5))
        body = body.cut(cone(REAR_MIC, 5.4, 0, 2.4, 1.8)).cut(cylinder(REAR_MIC, 2.4, 1.8, t + 0.5))

        # light strips
        wi, wo = self.slot_in / 2, self.slot_out / 2
        for s in STRIPS:
            if style == "slots":
                body = body.cut(strip_solid(s, wo, 0, wi, t)).cut(strip_solid(s, wi, t - 0.01, wi, t + 0.5))
            else:
                body = body.cut(strip_solid(s, wi, self.dot_skin, wi, t + 0.5))
                for p in strip_dots(s):
                    body = body.cut(cylinder(p, self.dot_d, -0.5, self.dot_skin + 0.3))

        # buttons
        parts = [self.button(b) for b in BUTTONS]
        for relief, groove, _ in parts:
            body = body.cut(relief).cut(groove)
        for _, _, pad in parts:
            body = body.union(pad)

        # open the lip at the top centre so the earpiece is not covered
        y = self.ch / 2
        notch = [(-15, y - self.lip_in - 0.6), (15, y - self.lip_in - 0.6), (12.8, y + 0.01), (-12.8, y + 0.01)]
        body = body.cut(cq.Workplane("XY", origin=(0, 0, self.lip_z)).polyline(notch).close().extrude(5))

        # USB-C, plus matching slots on both sides for the speaker and microphone
        body = body.cut(self.bottom_slot(-6.7, 6.7, 7.2))
        body = body.cut(self.bottom_slot(9.4, 25.4, 2.8)).cut(self.bottom_slot(-25.4, -9.4, 2.8))

        # top microphone: an inner sound channel feeding five small ports
        m = self.mid
        channel = [(y - 0.3, m - 1.4), (y + 0.8, m - 1.4), (y + 0.8, m + 0.6), (y - 0.3, m + 1.7)]
        body = body.cut(cq.Workplane("YZ", origin=(-27, 0, 0)).polyline(channel).close().extrude(54))
        for x in (-24, -12, 0, 12, 24):
            body = body.cut(cq.Workplane("XZ", origin=(x, y + self.wall + 1, 0))
                            .center(0, m - 0.4).circle(0.9).extrude(self.wall + 1.2))
        return body

    def fit_test(self, body):
        """Top part of the back with low walls: checks the strips and the camera height."""
        z = self.back + 3.4
        return body.intersect(cq.Workplane("XY", origin=(0, 53.5, z / 2)).box(120, 73, z))


# --------------------------------------------------------------------------
def export(body, name, out, step):
    solids = body.solids().vals()
    if len(solids) != 1 or not solids[0].isValid():
        raise SystemExit(f"{name}: expected one valid solid, got {len(solids)}. Check your parameters.")
    b, v = solids[0].BoundingBox(), solids[0].Volume() / 1000   # measure before meshing
    cq.exporters.export(body, str(out / f"{name}.stl"), tolerance=0.02, angularTolerance=0.12)
    if step:
        cq.exporters.export(body, str(out / f"{name}.step"))
    print(f"{name}: {b.xlen:.1f} x {b.ylen:.1f} x {b.zlen:.1f} mm, {v:.1f} cm3, about {v * 1.21:.0f} g of TPU")


def main():
    ap = argparse.ArgumentParser(description="Build the Open3A-v2 case (all values in mm).")
    ap.add_argument("--style", choices=["slots", "dots", "fit-test", "all"], default="all")
    ap.add_argument("--back", type=float, default=3.6, help="total back thickness (default 3.6)")
    ap.add_argument("--skin", type=float, default=1.6, help="solid outer layer of the back (default 1.6)")
    ap.add_argument("--clearance", type=float, default=0.2, help="gap around the phone per side (default 0.2)")
    ap.add_argument("--no-step", action="store_true", help="only write STL files")
    ap.add_argument("--out", type=Path, default=Path("build"), help="output folder (default ./build)")
    a = ap.parse_args()
    if a.back < 2.4 or not 1.2 < a.skin <= a.back - 0.8:
        ap.error("use --back of at least 2.4, and --skin above 1.2 and at least 0.8 below --back")

    a.out.mkdir(parents=True, exist_ok=True)
    case = Case(back=a.back, skin=a.skin, clearance=a.clearance)
    if a.style in ("slots", "fit-test", "all"):
        body = case.build("slots")
        if a.style != "fit-test":
            export(body, "Open3A-v2-slots", a.out, not a.no_step)
        if a.style != "slots":
            export(case.fit_test(body), "Open3A-v2-fit-test", a.out, False)
    if a.style in ("dots", "all"):
        export(case.build("dots"), "Open3A-v2-dots", a.out, not a.no_step)


if __name__ == "__main__":
    main()
