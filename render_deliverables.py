import math
import os
import re
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_ASSETS = os.path.join(ROOT_DIR, "assets", "mascot")
PR104_ASSETS = os.path.join(ROOT_DIR, "diag", "orig_mascot")
REF_PATH = os.path.join(ROOT_DIR, "uploads", "Мишка 2.jpg")
RIG_W, RIG_H = 700, 960

PARTS = {
    "legs": (241, 660, 317, 258, 160, 233),
    "torso": (232, 417, 329, 320, 169, 286),
    "torsoWave": (186, 386, 375, 351, 215, 317),
    "headBase": (174, 74, 469, 417, 231, 375),
    "earLeft": (191, 34, 156, 155, 92, 95),
    "earRight": (495, 63, 159, 157, 62, 88),
    "browLeft": (283, 207, 82, 45, 42, 22),
    "browRight": (463, 220, 81, 46, 40, 23),
    "nose": (363, 326, 84, 57, 42, 27),
    "mouthNeutral": (351, 368, 107, 51, 52, 23),
    "mouthHappy": (347, 367, 112, 60, 56, 24),
    "mouthThink": (370, 367, 66, 41, 33, 24),
    "mouthSad": (364, 367, 78, 49, 39, 24),
    "mouthStrict": (361, 367, 85, 48, 42, 24),
    "mouthTalk": (354, 367, 98, 58, 49, 24),
    "sleeveRight": (90, 368, 233, 196, 181, 131),
    "pawRight": (38, 306, 134, 141, 97, 103),
    "sleeveLeft": (483, 452, 162, 232, 48, 55),
    "pawLeft": (537, 630, 103, 114, 64, 29),
    "sleeveRightDown": (162, 452, 162, 232, 107, 55),
    "pawRightDown": (158, 636, 103, 114, 41, 23),
    "armRightThink": (204, 405, 183, 211, 67, 94),
    "armThinkHand": (204, 405, 183, 211, 67, 94),
    "armRightStrict": (86, 321, 211, 271, 185, 178),
}

JOINTS = {
    "feet": (401, 893),
    "hip": (401, 703),
    "neck": (405, 449),
    "shoulderR": (271, 499),
    "shoulderRDown": (269, 507),
    "shoulderL": (531, 507),
}

EYES = {
    "left": dict(x=285, y=260, w=72, h=84, rot=5.0, irisX=9.5, irisY=5.0, c1=(17.5, 10.5, 17.5, 19.0), c2=(34.0, 42.0, 6.8, 6.8)),
    "right": dict(x=463, y=273, w=72, h=84, rot=-4.5, irisX=-0.5, irisY=5.0, c1=(15.0, 10.5, 17.5, 19.0), c2=(31.5, 42.0, 6.8, 6.8)),
}

LID_FUR = (141, 70, 21, 255)
LID_LASH = (27, 10, 2, 255)
SCLERA = (252, 249, 242, 255)

def snake(n):
    return re.sub(r"(?<!^)(?=[A-Z])", "_", n).lower()

_CACHE = {}
def load_part(name, scale=1.0):
    key = (name, round(scale, 3))
    if key not in _CACHE:
        p = os.path.join(OUT_ASSETS, snake(name) + ".png")
        img = Image.open(p).convert("RGBA")
        if name in PARTS:
            _, _, w, h, _, _ = PARTS[name]
            img = img.resize((max(1, int(round(w * scale))), max(1, int(round(h * scale)))), Image.LANCZOS)
        _CACHE[key] = img
    return _CACHE[key]

def get_font(sz, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for c in candidates:
        if os.path.exists(c):
            return ImageFont.truetype(c, sz)
    return ImageFont.load_default()

def rotate_around(canvas, img, dest_xy, pivot_xy, deg, ty_add=0):
    """Paste img with top-left at dest_xy rotated clockwise by deg around pivot_xy inside img."""
    if abs(deg) < 0.01:
        canvas.alpha_composite(img, (int(round(dest_xy[0])), int(round(dest_xy[1] + ty_add))))
        return
    pad = max(img.size) + 20
    tmp = Image.new("RGBA", (pad * 2, pad * 2), (0, 0, 0, 0))
    px, py = pivot_xy
    ox = int(round(pad - px))
    oy = int(round(pad - py))
    tmp.alpha_composite(img, (ox, oy))
    # PIL rotates CCW for positive deg; CSS rotates CW for positive deg
    rot = tmp.rotate(-deg, resample=Image.BICUBIC, center=(pad, pad))
    world_px = dest_xy[0] + px
    world_py = dest_xy[1] + py + ty_add
    canvas.alpha_composite(rot, (int(round(world_px - pad)), int(round(world_py - pad))))

def render_eye_img(side, px=0.0, py=0.0, pscale=1.0, blink=0.0, ulid=0.0, ulrot=0.0, llid=0.0, happy_arc=0.0, tear=0.0, catch2=0.22):
    cfg = EYES[side]
    w, h = cfg["w"], cfg["h"]
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if happy_arc >= 0.55:
        hp = load_part("eyeHappyLeft" if side == "left" else "eyeHappyRight")
        hp = hp.resize((68, 35), Image.LANCZOS)
        out.alpha_composite(hp, ((w - 68) // 2, (h - 35) // 2 + 2))
        return out.rotate(-cfg["rot"], resample=Image.BICUBIC, expand=False)

    iw, ih = w - 6, h - 6
    inner = Image.new("RGBA", (iw, ih), (0, 0, 0, 0))
    ImageDraw.Draw(inner).ellipse((0, 0, iw - 1, ih - 1), fill=SCLERA)
    iris = Image.open(os.path.join(OUT_ASSETS, "eye_iris.png")).convert("RGBA")
    irw, irh = max(1, int(round(58 * pscale))), max(1, int(round(74 * pscale)))
    iris = iris.resize((irw, irh), Image.LANCZOS)
    ix = int(round(cfg["irisX"] + px - (irw - 58) / 2))
    iy = int(round(cfg["irisY"] + py - (irh - 74) / 2))
    inner.alpha_composite(iris, (ix, iy))
    d = ImageDraw.Draw(inner)
    c1x, c1y, c1w, c1h = cfg["c1"]
    d.ellipse((ix + c1x, iy + c1y, ix + c1x + c1w, iy + c1y + c1h), fill=(255, 255, 255, 255))
    c2x, c2y, c2w, c2h = cfg["c2"]
    d.ellipse((ix + c2x, iy + c2y, ix + c2x + c2w, iy + c2y + c2h), fill=(255, 255, 255, int(255 * catch2)))

    if tear > 0.05:
        te = Image.new("RGBA", (iw, ih), (0, 0, 0, 0))
        ImageDraw.Draw(te).rounded_rectangle(
            (iw * 0.16, ih - 9, iw * 0.84, ih - 2), radius=4, fill=(232, 245, 255, int(200 * tear))
        )
        inner.alpha_composite(te)

    cover = max(blink, ulid)
    if cover > 0.01:
        lid_h = int(round(ih * cover))
        lid = Image.new("RGBA", (iw + 40, ih + 24), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lid)
        ld.rectangle((0, 0, iw + 40, lid_h + 12), fill=LID_FUR)
        ld.line((0, lid_h + 12, iw + 40, lid_h + 12), fill=LID_LASH, width=4)
        rot_ang = ulrot * (1 - blink)
        if abs(rot_ang) > 0.2:
            lid = lid.rotate(-rot_ang, resample=Image.BICUBIC, center=((iw + 40) / 2, lid_h + 12))
        inner.alpha_composite(lid, (-20, -12))

    if llid > 0.01:
        y_top = int(round(ih * (1 - llid)))
        ll = Image.new("RGBA", (iw + 24, ih + 16), (0, 0, 0, 0))
        ImageDraw.Draw(ll).ellipse((0, y_top, iw + 24, ih + 34), fill=LID_FUR, outline=LID_LASH, width=4)
        inner.alpha_composite(ll, (-12, 0))

    clip = Image.new("L", (iw, ih), 0)
    ImageDraw.Draw(clip).ellipse((0, 0, iw - 1, ih - 1), fill=255)
    inner.putalpha(Image.composite(inner.getchannel("A"), Image.new("L", (iw, ih), 0), clip))
    out.alpha_composite(inner, (3, 3))
    rim = Image.open(os.path.join(OUT_ASSETS, "eye_rim.png")).convert("RGBA").resize((w, h), Image.LANCZOS)
    out.alpha_composite(rim, (0, 0))
    return out.rotate(-cfg["rot"], resample=Image.BICUBIC, expand=False)

def draw_sparkle(canvas, cx, cy, sz, color, alpha):
    if alpha <= 0.02:
        return
    ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    c = color + (int(255 * alpha),)
    r = sz / 2
    t = sz * 0.17
    d.rounded_rectangle((cx - t, cy - r, cx + t, cy + r), radius=t, fill=c)
    d.rounded_rectangle((cx - r, cy - t, cx + r, cy + t), radius=t, fill=c)
    canvas.alpha_composite(ov)

def render_pose(emo="neutral", p=None, bg=(247, 240, 224, 255), out_size=None, fx=True):
    """Render full 700×960 hierarchical pose matching AnimatedMascot.js exactly."""
    p = p or {}
    c = Image.new("RGBA", (RIG_W, RIG_H), (0, 0, 0, 0))
    # Shadow
    jump_y = p.get("jumpY", 0.0)
    sq_x = p.get("squashX", 1.0)
    sq_y = p.get("squashY", 1.0)
    breath = p.get("breath", 0.0)
    posture_y = p.get("postureY", 0.0)
    torso_deg = p.get("torsoDeg", 0.0)
    head_deg = p.get("headDeg", 0.0)
    head_nod_y = p.get("headNodY", 0.0)
    ear_l_deg = p.get("earLDeg", 0.0)
    ear_r_deg = p.get("earRDeg", 0.0)
    arm_r_deg = p.get("armRDeg", 0.0)
    paw_r_deg = p.get("pawRDeg", 0.0)
    arm_l_deg = p.get("armLDeg", 0.0)
    paw_l_deg = p.get("pawLDeg", 0.0)
    arm_r_down_deg = p.get("armRDownDeg", 0.0)
    paw_r_down_deg = p.get("pawRDownDeg", 0.0)
    arm_think_deg = p.get("armThinkDeg", 0.0)
    arm_think_y = p.get("armThinkY", 0.0)
    arm_strict_deg = p.get("armStrictDeg", 0.0)

    # Upper body layer
    ub = Image.new("RGBA", (RIG_W, RIG_H), (0, 0, 0, 0))

    # Left arm
    la = Image.new("RGBA", (RIG_W, RIG_H), (0, 0, 0, 0))
    x, y, w, h, px, py = PARTS["pawLeft"]
    rotate_around(la, load_part("pawLeft"), (x, y), (px, py), paw_l_deg)
    x, y, w, h, px, py = PARTS["sleeveLeft"]
    la.alpha_composite(load_part("sleeveLeft"), (x, y))
    rotate_around(ub, la, (0, 0), JOINTS["shoulderL"], arm_l_deg)

    # Right arm variant
    if emo in ("neutral", "happy"):
        ra = Image.new("RGBA", (RIG_W, RIG_H), (0, 0, 0, 0))
        x, y, w, h, px, py = PARTS["pawRight"]
        rotate_around(ra, load_part("pawRight"), (x, y), (px, py), paw_r_deg)
        x, y, w, h, px, py = PARTS["sleeveRight"]
        ra.alpha_composite(load_part("sleeveRight"), (x, y))
        rotate_around(ub, ra, (0, 0), JOINTS["shoulderR"], arm_r_deg)
    elif emo == "sad":
        ra = Image.new("RGBA", (RIG_W, RIG_H), (0, 0, 0, 0))
        x, y, w, h, px, py = PARTS["pawRightDown"]
        rotate_around(ra, load_part("pawRightDown"), (x, y), (px, py), paw_r_down_deg)
        x, y, w, h, px, py = PARTS["sleeveRightDown"]
        ra.alpha_composite(load_part("sleeveRightDown"), (x, y))
        rotate_around(ub, ra, (0, 0), JOINTS["shoulderRDown"], arm_r_down_deg)
    elif emo == "thinking":
        x, y, w, h, px, py = PARTS["armRightThink"]
        rotate_around(ub, load_part("armRightThink"), (x, y), (px, py), arm_think_deg, arm_think_y)
    elif emo == "strict":
        x, y, w, h, px, py = PARTS["armRightStrict"]
        rotate_around(ub, load_part("armRightStrict"), (x, y), (px, py), arm_strict_deg)

    torso_key = "torsoWave" if emo in ("neutral", "happy") else "torso"
    tx, ty, *_ = PARTS[torso_key]
    ub.alpha_composite(load_part(torso_key), (tx, ty))

    # Head layer
    hd = Image.new("RGBA", (RIG_W, RIG_H), (0, 0, 0, 0))
    x, y, w, h, px, py = PARTS["earLeft"]
    rotate_around(hd, load_part("earLeft"), (x, y), (px, py), ear_l_deg)
    x, y, w, h, px, py = PARTS["earRight"]
    rotate_around(hd, load_part("earRight"), (x, y), (px, py), ear_r_deg)
    hx, hy, *_ = PARTS["headBase"]
    hd.alpha_composite(load_part("headBase"), (hx, hy))

    # Face plane
    blush = p.get("blush", 0.0)
    if blush > 0.01:
        bl = Image.new("RGBA", (RIG_W, RIG_H), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bl)
        bd.ellipse((256, 339, 310, 367), fill=(218, 92, 74, int(255 * blush)))
        bd.ellipse((484, 351, 538, 379), fill=(218, 92, 74, int(255 * blush)))
        hd.alpha_composite(bl.filter(ImageFilter.GaussianBlur(7)))

    face_dx = p.get("faceX", 0.0)
    face_dy = p.get("faceY", 0.0)
    eye_l = render_eye_img(
        "left", p.get("pupilX", 0.0), p.get("pupilY", 0.0), p.get("pupilScale", 1.0),
        p.get("blink", 0.0), p.get("upperLidL", 0.0), p.get("upperLidLRot", 0.0),
        p.get("lowerLid", 0.0), p.get("happyEyeArc", 0.0), p.get("tear", 0.0), p.get("catch2", 0.22)
    )
    eye_r = render_eye_img(
        "right", p.get("pupilX", 0.0), p.get("pupilY", 0.0), p.get("pupilScale", 1.0),
        p.get("blink", 0.0), p.get("upperLidR", 0.0), p.get("upperLidRRot", 0.0),
        p.get("lowerLid", 0.0), p.get("happyEyeArc", 0.0), p.get("tear", 0.0), p.get("catch2", 0.22)
    )
    hd.alpha_composite(eye_l, (int(round(285 + face_dx)), int(round(260 + face_dy))))
    hd.alpha_composite(eye_r, (int(round(463 + face_dx)), int(round(273 + face_dy))))

    # Brows
    x, y, w, h, px, py = PARTS["browLeft"]
    rotate_around(hd, load_part("browLeft"), (x + face_dx + p.get("browLDx", 0), y + face_dy + p.get("browLDy", 0)), (px, py), p.get("browLDeg", 0))
    x, y, w, h, px, py = PARTS["browRight"]
    rotate_around(hd, load_part("browRight"), (x + face_dx + p.get("browRDx", 0), y + face_dy + p.get("browRDy", 0)), (px, py), p.get("browRDeg", 0))

    # Mouth + nose (muzzle parallax)
    mm = {"neutral": "mouthNeutral", "happy": "mouthHappy", "thinking": "mouthThink", "sad": "mouthSad", "strict": "mouthStrict"}[emo]
    mx, my, *_ = PARTS[mm]
    hd.alpha_composite(load_part(mm), (int(round(mx + face_dx * 1.4)), int(round(my + face_dy * 1.4))))
    nx, ny, *_ = PARTS["nose"]
    hd.alpha_composite(load_part("nose"), (int(round(nx + face_dx * 1.4)), int(round(ny + face_dy * 1.4 + p.get("noseWiggle", 0)))))

    rotate_around(ub, hd, (0, 0), JOINTS["neck"], head_deg, head_nod_y)

    # Think hand on top of torso/head!
    if emo == "thinking":
        x, y, w, h, px, py = PARTS["armThinkHand"]
        rotate_around(ub, load_part("armThinkHand"), (x, y), (px, py), arm_think_deg, arm_think_y)

    # Assemble body (legs + upper body scaled for breathing)
    body = Image.new("RGBA", (RIG_W, RIG_H), (0, 0, 0, 0))
    lx, ly, *_ = PARTS["legs"]
    body.alpha_composite(load_part("legs"), (lx, ly))
    b_lift = -2.6 * breath
    rotate_around(body, ub, (0, 0), JOINTS["hip"], torso_deg, posture_y + b_lift)

    # Apply squash/stretch around feet + jumpY
    if abs(sq_x - 1.0) > 0.002 or abs(sq_y - 1.0) > 0.002 or abs(jump_y) > 0.1:
        nw = max(1, int(round(RIG_W * sq_x)))
        nh = max(1, int(round(RIG_H * sq_y)))
        sb = body.resize((nw, nh), Image.BICUBIC)
        fx_old, fy_old = JOINTS["feet"]
        fx_new, fy_new = fx_old * sq_x, fy_old * sq_y
        paste_x = int(round(fx_old - fx_new))
        paste_y = int(round(fy_old - fy_new + jump_y))
        c.alpha_composite(sb, (paste_x, paste_y))
    else:
        c.alpha_composite(body, (0, 0))

    # Ground shadow
    sh_scale = max(0.66, min(1.08, 1.0 + jump_y * 0.011))
    sh_op = max(14, min(46, int(round(37 + jump_y * 0.65))))
    sw, sh = 348 * sh_scale, 36 * sh_scale
    scx = 400 + torso_deg * 1.4
    sh_img = Image.new("RGBA", (RIG_W, RIG_H), (0, 0, 0, 0))
    ImageDraw.Draw(sh_img).ellipse((scx - sw / 2, 914 - sh / 2, scx + sw / 2, 914 + sh / 2), fill=(43, 29, 20, sh_op))
    sh_img = sh_img.filter(ImageFilter.GaussianBlur(7))

    out = Image.new("RGBA", (RIG_W, RIG_H), bg)
    out.alpha_composite(sh_img)
    out.alpha_composite(c)

    # Geometric micro-FX
    if fx:
        if emo == "happy":
            draw_sparkle(out, 139, 147 + p.get("fx1Y", 0), 42 * p.get("fx1S", 1.0), (217, 168, 73), p.get("fx1A", 0.92))
            draw_sparkle(out, 643, 221 + p.get("fx2Y", 0), 34 * p.get("fx2S", 1.0), (201, 54, 43), p.get("fx2A", 0.85))
        elif emo == "thinking":
            d = ImageDraw.Draw(out)
            dy = p.get("fx1Y", 0)
            d.ellipse((616, 292 + dy * 0.5, 634, 310 + dy * 0.5), fill=(252, 248, 240, 255), outline=(114, 152, 188, 255), width=3)
            d.ellipse((636, 252 + dy * 0.8, 664, 280 + dy * 0.8), fill=(252, 248, 240, 255), outline=(114, 152, 188, 255), width=3)
            d.ellipse((644, 196 + dy, 686, 238 + dy), fill=(236, 242, 247, 255), outline=(114, 152, 188, 255), width=4)
            f = get_font(24, True)
            d.text((665, 217 + dy), "?", font=f, fill=(74, 111, 145, 255), anchor="mm")
        elif emo == "strict":
            d = ImageDraw.Draw(out)
            dy = p.get("fx1Y", 0)
            d.ellipse((72, 222 + dy, 126, 276 + dy), fill=(250, 241, 220, 255), outline=(217, 168, 73, 255), width=4)
            f = get_font(30, True)
            d.text((99, 249 + dy), "§", font=f, fill=(201, 54, 43, 255), anchor="mm")

    if out_size:
        out = out.resize(out_size, Image.LANCZOS)
    return out


# Static canonical showcase poses
EMO_STATIC = {
    "neutral": dict(),
    "happy": dict(
        jumpY=-18, squashX=0.96, squashY=1.042, postureY=-2, torsoDeg=-1.6, headDeg=-4.0,
        earLDeg=9.5, earRDeg=-9.5, armRDeg=19, pawRDeg=10, armLDeg=-22, pawLDeg=-7,
        pupilY=-2.0, pupilScale=1.07, catch2=0.95, lowerLid=0.22,
        browLDy=-10, browRDy=-10, browLDeg=-5.5, browRDeg=5.5, blush=0.42, faceY=-3.0,
        happyEyeArc=0.0,
    ),
    "thinking": dict(
        postureY=1.5, torsoDeg=1.2, headDeg=6.8, earLDeg=6.5, earRDeg=10.0,
        armLDeg=2.0, pawLDeg=1.5, pupilX=-6.2, pupilY=-6.2, pupilScale=0.97,
        upperLidL=0.04, upperLidR=0.22, upperLidRRot=-5, lowerLid=0.14,
        browLDy=-11.0, browRDy=6.0, browLDx=0, browRDx=-2, browLDeg=-7.5, browRDeg=-10.5,
        faceX=3.0, faceY=-2.2,
    ),
    "sad": dict(
        postureY=6.8, torsoDeg=-1.3, headDeg=-6.4, headNodY=3.8,
        earLDeg=-14.0, earRDeg=14.0, armRDownDeg=-5.2, pawRDownDeg=-1.5, armLDeg=5.2, pawLDeg=1.5,
        pupilY=3.6, pupilScale=1.06, catch2=0.94, tear=0.92,
        upperLidL=0.22, upperLidR=0.22, upperLidLRot=-12, upperLidRRot=12,
        browLDx=3.6, browRDx=-3.6, browLDy=-4, browRDy=-4, browLDeg=-16, browRDeg=16,
        blush=0.18, faceX=-3.0, faceY=4.4,
    ),
    "strict": dict(
        postureY=-4.2, squashX=0.985, squashY=1.015, headDeg=-3.4,
        earLDeg=5.5, earRDeg=-5.5, armStrictDeg=1.0, armLDeg=-1.5,
        pupilX=-1.0, pupilY=0.8, pupilScale=0.94, catch2=0.15,
        upperLidL=0.30, upperLidR=0.30, upperLidLRot=8.5, upperLidRRot=-8.5, lowerLid=0.08,
        browLDx=5.5, browRDx=-5.5, browLDy=10.5, browRDy=10.5, browLDeg=15.5, browRDeg=-15.5,
        faceY=2.0,
    ),
}

# =========================================================================
# 1) Measure exact pixel match vs Мишка 2.jpg!
# =========================================================================
ref = Image.open(REF_PATH).convert("RGB")
ref_np = np.array(ref)
# Find bear bbox in ref
diff_bg = np.abs(ref_np.astype(np.float32) - np.array([247, 240, 224], dtype=np.float32)).mean(axis=2)
ys, xs = np.where(diff_bg > 15)
rx0, ry0, rx1, ry1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
ref_crop = ref.crop((rx0, ry0, rx1, ry1))

neutral_full = render_pose("neutral", {}, bg=(247, 240, 224, 255), fx=False).convert("RGB")
n_np = np.array(neutral_full)
diff_n = np.abs(n_np.astype(np.float32) - np.array([247, 240, 224], dtype=np.float32)).mean(axis=2)
nys, nxs = np.where(diff_n > 15)
nx0, ny0, nx1, ny1 = nxs.min(), nys.min(), nxs.max() + 1, nys.max() + 1
n_crop = neutral_full.crop((nx0, ny0, nx1, ny1)).resize(ref_crop.size, Image.LANCZOS)
abs_err = np.abs(np.array(ref_crop).astype(np.float32) - np.array(n_crop).astype(np.float32))
mae = float(abs_err.mean())
med = float(np.median(abs_err.mean(axis=2)))
aspect_ref = (rx1 - rx0) / (ry1 - ry0)
aspect_new = (nx1 - nx0) / (ny1 - ny0)
print(f"Fidelity vs Мишка 2.jpg: aspect ref={aspect_ref:.4f} vs restored={aspect_new:.4f}, MAE={mae:.2f}/255, median={med:.2f}/255")

# =========================================================================
# 2) Build PR #104 broken contact render for honest BEFORE / AFTER comparison
# =========================================================================
def load_pr104_contact():
    # Use already-captured current_contact.png if available, crop neutral bear panel!
    p = os.path.join(ROOT_DIR, "diag", "current_contact.png")
    if os.path.exists(p):
        img = Image.open(p).convert("RGB")
        # 5 panels across width! Neutral is panel 0
        pw = img.width // 5
        return img.crop((0, 0, pw, img.height))
    return None

# =========================================================================
# 3) Compose executive /home/user/lexbear_comparison.png (1800 × 1540)
# =========================================================================
W, H = 1800, 1520
sheet = Image.new("RGB", (W, H), (250, 245, 235))
d = ImageDraw.Draw(sheet)

# Header banner
d.rectangle((0, 0, W, 94), fill=(43, 29, 20))
d.rectangle((0, 90, W, 94), fill=(217, 168, 73))
d.text((40, 28), "LexBear — Восстановление эталона и Duolingo-анимация", font=get_font(30, True), fill=(252, 248, 240))
d.text((40, 62), f"27 отреставрированных 2× RGBA-слоёв  •  Пропорции: {aspect_new:.4f} vs эталон {aspect_ref:.4f}  •  Медианное расхождение: {med:.2f}/255  •  0 SVG, Reanimated 4.1.1", font=get_font(16), fill=(224, 198, 150))

def card(x, y, w, h, title, sub="", badge_color=None):
    d.rounded_rectangle((x, y, x + w, y + h), radius=16, fill=(247, 240, 224), outline=(218, 204, 179), width=2)
    if badge_color:
        d.rounded_rectangle((x + 14, y + 12, x + 14 + 10, y + 32), radius=4, fill=badge_color)
        tx = x + 32
    else:
        tx = x + 16
    d.text((tx, y + 12), title, font=get_font(17, True), fill=(43, 29, 20))
    if sub:
        d.text((x + 16, y + 36), sub, font=get_font(13), fill=(116, 94, 72))

# Row 1: 4 cards (Reference, PR#104 Broken, Restored 2x, Diff Heatmap)
r1_y, r1_h = 114, 420
cw4 = (W - 80 - 3 * 18) // 4
labels_r1 = [
    ("Эталон: Мишка 2.jpg", "Оригинальный 192×192 JPEG", (74, 111, 145)),
    ("Было в HEAD (PR #104)", "Чужие капсульные слои", (201, 54, 43)),
    ("Стало: Restored 2×", "27 чистых слоёв из 6e7984d", (56, 128, 72)),
    ("Карта разницы (×3)", f"MAE {mae:.2f}/255 · медиана {med:.2f}", (217, 168, 73)),
]
for i, (ttl, sub, bc) in enumerate(labels_r1):
    cx = 40 + i * (cw4 + 18)
    card(cx, r1_y, cw4, r1_h, ttl, sub, bc)
    box_y, box_h = r1_y + 62, r1_h - 74
    if i == 0:
        im = ref_crop.resize((int(round(box_h * aspect_ref)), box_h), Image.NEAREST)
    elif i == 1:
        pr = load_pr104_contact()
        if pr:
            pr_asp = pr.width / pr.height
            tw = min(cw4 - 24, int(round(box_h * pr_asp)))
            th = int(round(tw / pr_asp))
            im = pr.resize((tw, th), Image.LANCZOS)
        else:
            im = Image.new("RGB", (240, 320), (235, 225, 210))
    elif i == 2:
        im = n_crop.resize((int(round(box_h * aspect_new)), box_h), Image.LANCZOS)
    else:
        hm = np.clip(abs_err.mean(axis=2) * 3.0, 0, 255).astype(np.uint8)
        # Warm heatmap palette
        rgb_hm = np.stack([
            np.clip(247 - hm * 0.25, 0, 255),
            np.clip(240 - hm * 1.15, 0, 255),
            np.clip(224 - hm * 1.35, 0, 255),
        ], axis=2).astype(np.uint8)
        im = Image.fromarray(rgb_hm).resize((int(round(box_h * aspect_ref)), box_h), Image.BILINEAR)
    px = cx + (cw4 - im.width) // 2
    py = box_y + (box_h - im.height) // 2
    sheet.paste(im, (px, py))

# Row 2: 5 canonical emotions
r2_y, r2_h = 556, 460
cw5 = (W - 80 - 4 * 16) // 5
emo_meta = [
    ("neutral", "1. Приветствие", "wave · eyebrow flash", (56, 128, 72)),
    ("happy", "2. Радость", "squash/stretch · ^ ^", (217, 168, 73)),
    ("thinking", "3. Раздумье", "лапа у щеки · саккады", (74, 111, 145)),
    ("sad", "4. Сочувствие", "вздох · влажный блеск", (130, 108, 138)),
    ("strict", "5. Юрист (РФ)", "указат. палец · блик §", (201, 54, 43)),
]
for i, (ek, ttl, sub, bc) in enumerate(emo_meta):
    cx = 40 + i * (cw5 + 16)
    card(cx, r2_y, cw5, r2_h, ttl, sub, bc)
    im = render_pose(ek, EMO_STATIC[ek], bg=(247, 240, 224, 255), out_size=(276, 378), fx=True).convert("RGB")
    sheet.paste(im, (cx + (cw5 - im.width) // 2, r2_y + 66))

# Row 3: 4× zoomed joint & detail crops
r3_y, r3_h = 1038, 444
cw4z = (W - 80 - 3 * 18) // 4
zooms = [
    ("Голова, уши, глаза", "Чистый контур и мех", render_pose("neutral", {}, fx=False).crop((150, 20, 670, 490))),
    ("Костюм, значок, манжеты", "Симметричные запястья", render_pose("sad", EMO_STATIC["sad"], fx=False).crop((130, 430, 665, 760))),
    ("Раздумье: рука над щекой", "2-слойный рукав без среза", render_pose("thinking", EMO_STATIC["thinking"], fx=False).crop((150, 280, 560, 640))),
    ("Юрист: указательный палец", "Тёплый контур ладони", render_pose("strict", EMO_STATIC["strict"], fx=False).crop((65, 285, 420, 635))),
]
for i, (ttl, sub, crop) in enumerate(zooms):
    cx = 40 + i * (cw4z + 18)
    card(cx, r3_y, cw4z, r3_h, ttl, sub, (43, 29, 20))
    box_w, box_h = cw4z - 28, r3_h - 82
    asp = crop.width / crop.height
    tw = min(box_w, int(round(box_h * asp)))
    th = int(round(tw / asp))
    im = crop.convert("RGB").resize((tw, th), Image.LANCZOS)
    sheet.paste(im, (cx + (cw4z - tw) // 2, r3_y + 68 + (box_h - th) // 2))

sheet.save(os.path.join(ROOT_DIR, "lexbear_comparison.png"), optimize=True)
print(f"Saved {os.path.join(ROOT_DIR, 'lexbear_comparison.png')}")

# =========================================================================
# 4) Build smooth animated 5-emotion strip GIF (/home/user/lexbear_all_5_animated.gif)
# =========================================================================
def ease_io_sin(t): return 0.5 - 0.5 * math.cos(math.pi * t)
def ease_out_cubic(t): return 1 - (1 - t) ** 3
def ease_in_cubic(t): return t ** 3
def ease_out_quad(t): return 1 - (1 - t) ** 2
def ease_in_quad(t): return t * t

def kf_sample(t_ms, keys):
    """keys: [(ms, val, ease_fn), ...], loops seamlessly over last ms."""
    dur = keys[-1][0]
    t = t_ms % dur
    for i in range(len(keys) - 1):
        t0, v0, _ = keys[i]
        t1, v1, ef = keys[i + 1]
        if t0 <= t <= t1:
            u = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
            e = ef(u) if ef else u
            return v0 + (v1 - v0) * e
    return keys[0][1]

def pose_at(emo, t_ms):
    # Global living breath + blink (period 2400ms fits cleanly inside 4800ms GIF!)
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t_ms / 2400)
    blink = kf_sample(t_ms, [(0, 0, None), (2000, 0, None), (2075, 1, ease_in_quad), (2105, 1, None), (2230, 0, ease_out_cubic), (4800, 0, None)])
    p = {"breath": breath, "blink": blink}
    if emo == "neutral":
        p.update(
            torsoDeg=1.2 * math.sin(2 * math.pi * t_ms / 2400),
            headDeg=2.2 * math.sin(2 * math.pi * (t_ms - 80) / 2400),
            headNodY=-2.0 * breath,
            armRDeg=9.5 * math.sin(2 * math.pi * t_ms / 960) + 2.5,
            pawRDeg=12.0 * math.sin(2 * math.pi * (t_ms - 135) / 960),
            armLDeg=-2.0 * breath,
            pawLDeg=-2.8 * breath,
            pupilX=kf_sample(t_ms, [(0, 0, None), (900, 0, None), (1050, 3.0, ease_out_quad), (2000, 3.0, None), (2150, -2.5, ease_out_quad), (3200, -2.5, None), (3360, 0, ease_out_quad), (4800, 0, None)]),
            earLDeg=kf_sample(t_ms, [(0, 0, None), (2800, 0, None), (2910, 5.2, ease_out_quad), (3030, -1.8, ease_io_sin), (3240, 0, ease_out_cubic), (4800, 0, None)]),
            noseWiggle=kf_sample(t_ms, [(0, 0, None), (1500, 0, None), (1600, -1.4, ease_out_quad), (1760, 0, ease_out_cubic), (4800, 0, None)]),
        )
    elif emo == "happy":
        # 1600ms Duolingo jump cycle (3 crisp jumps in 4800ms!)
        tt = t_ms % 1600
        jy = kf_sample(tt, [(0, 0, None), (140, 7.5, ease_in_quad), (430, -30, ease_out_cubic), (680, 0, ease_in_cubic), (850, -7.5, ease_out_quad), (1010, 0, ease_in_quad), (1600, 0, None)])
        sx = kf_sample(tt, [(0, 1.0, None), (140, 1.065, ease_in_quad), (360, 0.942, ease_out_quad), (430, 0.99, ease_io_sin), (680, 1.058, ease_in_quad), (850, 0.978, ease_out_quad), (1010, 1.0, ease_out_cubic), (1600, 1.0, None)])
        ear_in = kf_sample((tt - 85) % 1600, [(0, 0, None), (140, -5.5, ease_in_quad), (430, 9.0, ease_out_quad), (680, -7.5, ease_in_quad), (850, 3.0, ease_out_quad), (1100, 0, ease_out_cubic), (1600, 0, None)])
        happy_arc = 1.0 if (210 <= tt <= 640) else 0.0
        p.update(
            postureY=-2, jumpY=jy, squashX=sx, squashY=1.0 / sx,
            torsoDeg=2.8 * math.sin(2 * math.pi * t_ms / 1600),
            headDeg=5.2 * math.sin(2 * math.pi * (t_ms - 60) / 1600),
            earLDeg=7.5 + ear_in, earRDeg=-7.5 - ear_in,
            armRDeg=12 + 8.5 * math.sin(2 * math.pi * t_ms / 800),
            pawRDeg=11.0 * math.sin(2 * math.pi * (t_ms - 95) / 800),
            armLDeg=-17 - 6.0 * math.sin(2 * math.pi * t_ms / 800),
            pawLDeg=-7.0 * math.sin(2 * math.pi * (t_ms - 105) / 800),
            pupilY=-2.0, pupilScale=1.07, catch2=0.95, lowerLid=0.24, happyEyeArc=happy_arc,
            browLDy=-10, browRDy=-10, browLDeg=-5.5, browRDeg=5.5, blush=0.42, faceY=-3.0,
            fx1Y=-8 * math.sin(2 * math.pi * t_ms / 1600), fx1S=0.82 + 0.28 * max(0, math.sin(2 * math.pi * t_ms / 1600)), fx1A=0.55 + 0.45 * max(0, math.sin(2 * math.pi * t_ms / 1600)),
            fx2Y=-7 * math.sin(2 * math.pi * (t_ms + 750) / 1600), fx2S=0.82 + 0.28 * max(0, math.sin(2 * math.pi * (t_ms + 750) / 1600)), fx2A=0.55 + 0.45 * max(0, math.sin(2 * math.pi * (t_ms + 750) / 1600)),
        )
    elif emo == "thinking":
        p.update(
            postureY=1.5, torsoDeg=1.1 + 0.6 * math.sin(2 * math.pi * t_ms / 2400),
            headDeg=6.4 + 1.5 * math.sin(2 * math.pi * t_ms / 2400),
            headNodY=1.5 * math.sin(2 * math.pi * t_ms / 1600),
            earLDeg=6.5, earRDeg=10.0,
            armThinkDeg=kf_sample(t_ms, [(0, 0, None), (900, 0, None), (1080, 2.8, ease_out_quad), (1240, -0.5, ease_in_quad), (1400, 2.5, ease_out_quad), (1650, 0, ease_out_cubic), (3200, -0.8, ease_io_sin), (4800, 0, ease_io_sin)]),
            armThinkY=kf_sample(t_ms, [(0, 0, None), (900, 0, None), (1080, -3.0, ease_out_quad), (1240, 0.5, ease_in_quad), (1400, -2.5, ease_out_quad), (1650, 0, ease_out_cubic), (4800, 0, None)]),
            armLDeg=2.0, pawLDeg=1.5,
            pupilX=kf_sample(t_ms, [(0, -6.2, None), (1400, -6.2, None), (1580, 5.0, ease_out_quad), (2900, 5.0, None), (3080, -3.8, ease_out_quad), (4600, -3.8, None), (4800, -6.2, ease_out_quad)]),
            pupilY=kf_sample(t_ms, [(0, -6.4, None), (1580, -5.4, ease_io_sin), (3080, -7.0, ease_io_sin), (4800, -6.4, ease_io_sin)]),
            pupilScale=0.97, upperLidL=0.04, upperLidR=0.22, upperLidRRot=-5, lowerLid=0.14,
            browLDy=-10.4 - 1.6 * math.sin(2 * math.pi * t_ms / 2400), browRDy=6, browRDx=-2, browLDeg=-7.5, browRDeg=-10.5,
            faceX=3.0, faceY=-2.2, fx1Y=-9 * (0.5 - 0.5 * math.cos(2 * math.pi * t_ms / 2400)),
        )
    elif emo == "sad":
        cy = 0.5 - 0.5 * math.cos(2 * math.pi * t_ms / 2400)
        p.update(
            postureY=2.5 + 4.8 * cy, torsoDeg=-1.2 - 0.8 * cy,
            headDeg=-6.2 - 1.4 * math.sin(2 * math.pi * (t_ms - 90) / 2400),
            headNodY=2.0 + 2.8 * cy,
            earLDeg=-13.5 - 2.2 * cy, earRDeg=13.5 + 2.2 * cy,
            armRDownDeg=-4.8 - 1.8 * cy, pawRDownDeg=-1.5, armLDeg=4.8 + 1.8 * cy, pawLDeg=1.5,
            pupilX=1.4 * math.sin(2 * math.pi * t_ms / 4800),
            pupilY=3.2 + 2.0 * math.sin(2 * math.pi * t_ms / 2400),
            pupilScale=1.06, catch2=0.94, tear=0.92,
            upperLidL=0.22, upperLidR=0.22, upperLidLRot=-12, upperLidRRot=12,
            browLDx=3.6, browRDx=-3.6, browLDy=-4, browRDy=-4, browLDeg=-16, browRDeg=16,
            blush=0.18, faceX=-3.0, faceY=4.4,
        )
    elif emo == "strict":
        p.update(
            postureY=-4.2, squashX=0.985, squashY=1.015,
            headDeg=kf_sample(t_ms, [(0, -3.4, None), (1600, -3.4, None), (1820, -1.8, ease_out_quad), (2120, -3.6, ease_out_cubic), (4800, -3.4, None)]),
            headNodY=kf_sample(t_ms, [(0, 0, None), (1600, 0, None), (1800, 4.0, ease_out_quad), (2060, -0.8, ease_out_cubic), (2240, 2.8, ease_out_quad), (2550, 0, ease_out_cubic), (4800, 0, None)]),
            earLDeg=5.5, earRDeg=-5.5,
            armStrictDeg=kf_sample(t_ms, [(0, 0, None), (1500, 0, None), (1700, 4.4, ease_out_quad), (1900, -1.5, ease_in_quad), (2100, 2.8, ease_out_quad), (2420, 0, ease_out_cubic), (4800, 0, None)]),
            armLDeg=-1.5,
            pupilX=kf_sample(t_ms, [(0, -1.2, None), (2400, -1.2, None), (2580, 0.8, ease_out_quad), (4000, 0.8, None), (4180, -1.2, ease_out_quad), (4800, -1.2, None)]),
            pupilY=0.8, pupilScale=0.94, catch2=0.15,
            upperLidL=0.30, upperLidR=0.30, upperLidLRot=8.5, upperLidRRot=-8.5, lowerLid=0.08,
            browLDx=5.5, browRDx=-5.5, browLDy=10.5, browRDy=10.5, browLDeg=15.5, browRDeg=-15.5,
            faceY=2.0, fx1Y=3.5 * math.sin(2 * math.pi * t_ms / 2400),
        )
    return p

# Render 60 frames over 4800ms (80ms = 12.5 fps, silky small GIF!)
emos = ["neutral", "happy", "thinking", "sad", "strict"]
titles = ["Приветствие", "Радость", "Раздумье", "Сочувствие", "Юрист (РФ)"]
colors = [(56, 128, 72), (217, 168, 73), (74, 111, 145), (130, 108, 138), (201, 54, 43)]
panel_w, panel_h = 220, 316
gw, gh = 5 * panel_w, panel_h + 44
frames = []
for f_idx in range(48):  # 48 frames × 100ms = 4.8s seamless loop!
    t_ms = f_idx * 100
    strip = Image.new("RGB", (gw, gh), (247, 240, 224))
    sd = ImageDraw.Draw(strip)
    sd.rectangle((0, 0, gw, 42), fill=(43, 29, 20))
    for i, (ek, ttl, col) in enumerate(zip(emos, titles, colors)):
        px = i * panel_w
        sd.rounded_rectangle((px + 14, 12, px + 24, 30), radius=4, fill=col)
        sd.text((px + 32, 11), ttl, font=get_font(16, True), fill=(252, 248, 240))
        if i > 0:
            sd.line((px, 44, px, gh), fill=(224, 211, 189), width=2)
        im = render_pose(ek, pose_at(ek, t_ms), bg=(247, 240, 224, 255), out_size=(204, 280), fx=True).convert("RGB")
        strip.paste(im, (px + (panel_w - im.width) // 2, 54))
    frames.append(strip.convert("P", palette=Image.ADAPTIVE, colors=192))

frames[0].save(
    os.path.join(ROOT_DIR, "lexbear_all_5_animated.gif"),
    save_all=True,
    append_images=frames[1:],
    duration=100,
    loop=0,
    optimize=True,
    disposal=2,
)
print(f"Saved {os.path.join(ROOT_DIR, 'lexbear_all_5_animated.gif')} ({os.path.getsize(os.path.join(ROOT_DIR, 'lexbear_all_5_animated.gif'))/1024:.1f} KB, 48 frames)")
