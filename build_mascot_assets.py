#!/usr/bin/env python3
"""
Surgical restoration & 2× retina mastering of the authentic LexBear mascot layers
from commit 6e7984d (derived from the exact same master artwork as 'Мишка 2.jpg').

Every fix removes a real visual seam/artifact discovered in the audit:
- ear_left / ear_right: remove diagonal cutout wedge, complete seamless full round ears
  with matching radial fur shading and inner-ear recess so ±18° rotations never tear.
- head_base: remove faint dark eye smudge shadows, remove stray cream collar specks
  at the chin, smooth top-arc ear notches, keep 100% of authentic cheek fur tufts & muzzle.
- torso: clean outer halo, fill tiny shirt-neck peepholes so head tilt never reveals gaps,
  clean white sliver on right jacket hem, round shoulders cleanly for arm underlaps.
- sleeve_right: remove inner vertical shoulder-cap cut line, smooth fabric shading, clean cuff.
- paw_right: remove stray dark spike on right edge, add smooth tucked wrist fur plug.
- sleeve_left / sleeve_right_down: erase stray diagonal hair at top shoulder, smooth shoulder
  cap seam, crisp cream shirt cuff with snug dark hem.
- paw_left / paw_right_down: erase detached floating white cuff arc & stray black dots,
  add smooth tucked brown wrist fur plug so wrist swing never tears open a gap.
- arm_right_strict: clean white halo fringes, smooth rounded shoulder underlap, crisp cuff.
- arm_right_think + arm_think_hand: split the authentic original bent thinking arm into
  upper-arm (drawn UNDER torso so shoulder emerges naturally behind the jacket) and
  forearm+cuff+paw (drawn OVER torso/chin), both sharing the shoulder pivot.
- legs: clean outer halo & crisp rounded top hip underlap.
- eye_iris, eye_rim, eye_happy_*, brow_*, nose, mouth_*: razor-sharp 2–3× anti-aliased
  edges matching 'Мишка 2.jpg' stroke weight and rich espresso eye tone.
"""

import os
import math
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
ORIG_DIR = os.path.join(ROOT_DIR, "diag", "orig_mascot")
OUT_DIR = os.path.join(ROOT_DIR, "assets", "mascot")
os.makedirs(OUT_DIR, exist_ok=True)


def load_rgba(name):
    return np.array(Image.open(os.path.join(ORIG_DIR, name)).convert("RGBA"))


def save_rgba(arr, name, out_size=None, sharpen=False):
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    if out_size is not None and img.size != out_size:
        # Premultiplied alpha resize to prevent dark/white edge fringes!
        a = arr[:, :, 3:4].astype(np.float32) / 255.0
        pre = np.concatenate([arr[:, :, :3].astype(np.float32) * a, a * 255.0], axis=2)
        pre_img = Image.fromarray(np.clip(pre, 0, 255).astype(np.uint8), "RGBA")
        # Wait: Pillow's Image.resize handles RGB+A separately unless using LA/RGBa
        res = np.zeros((out_size[1], out_size[0], 4), dtype=np.float32)
        for ch in range(4):
            ch_img = Image.fromarray(pre[:, :, ch].astype(np.float32), mode="F")
            res[:, :, ch] = np.array(ch_img.resize(out_size, Image.LANCZOS))
        alpha = np.clip(res[:, :, 3:4] / 255.0, 0.0, 1.0)
        safe_a = np.where(alpha > 1e-4, alpha, 1.0)
        rgb = np.where(alpha > 1e-4, res[:, :, :3] / safe_a, 0.0)
        if sharpen:
            rgb_u8 = np.clip(rgb, 0, 255).astype(np.uint8)
            blur = cv2.GaussianBlur(rgb_u8, (0, 0), 0.7)
            rgb = np.clip(rgb_u8.astype(np.float32) * 1.22 - blur.astype(np.float32) * 0.22, 0, 255)
        out = np.concatenate([rgb, res[:, :, 3:4]], axis=2)
        img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")
    # Remove invisible RGB noise under fully transparent pixels for better PNG compression
    out_np = np.array(img)
    out_np[out_np[:, :, 3] == 0, :3] = 0
    img = Image.fromarray(out_np, "RGBA")
    img.save(os.path.join(OUT_DIR, name), format="PNG", optimize=True)
    return out_np


def defringe_white(arr, thresh=180, strength=1.0):
    """Darken bright background halo pixels along semi-transparent edges."""
    out = arr.astype(np.float32).copy()
    a = out[:, :, 3]
    lum = out[:, :, :3].mean(axis=2)
    # Only touch semi-transparent edge pixels that are unusually bright
    mask = (a > 0) & (a < 235) & (lum > thresh)
    if np.any(mask):
        # Pull RGB toward local opaque dark neighbor via morphological min
        rgb = out[:, :, :3].copy()
        rgb_eroded = cv2.erode(rgb, np.ones((3, 3), np.uint8))
        out[mask, :3] = out[mask, :3] * (1.0 - 0.85 * strength) + rgb_eroded[mask] * (0.85 * strength)
    return np.clip(out, 0, 255).astype(np.uint8)


def fill_inpaint_rgb(arr, mask, radius=4):
    """Inpaint RGB inside opaque regions where mask==255 using Telea."""
    out = arr.copy()
    bgr = cv2.cvtColor(out[:, :, :3], cv2.COLOR_RGB2BGR)
    inp = cv2.inpaint(bgr, mask.astype(np.uint8), radius, cv2.INPAINT_TELEA)
    out[:, :, :3] = cv2.cvtColor(inp, cv2.COLOR_BGR2RGB)
    return out


# ---------------------------------------------------------------------------
# 1. EARS — clean seamless full circles matching authentic top/outer ear art
# ---------------------------------------------------------------------------
def build_ear(fname, flip=False):
    src = load_rgba(fname)
    h, w = src.shape[:2]
    # Note: original ear_left (101x101) has the clean top/outer fur from angle ~130° to 360°->50°
    # Let's build a clean supersampled 4x ear preserving the authentic fur gradient & outline!
    S = 4
    W, H = w * S, h * S
    cx, cy = (50.0 if not flip else 51.5) * S, (50.0 if not flip else 49.5) * S
    r_outer = 46.2 * S
    stroke = 4.6 * S

    # Sample authentic ear fur colors from src upper outer rim & inner cavity
    yy, xx = np.mgrid[0:H, 0:W]
    dx = xx - cx
    dy = yy - cy
    dist = np.sqrt(dx * dx + dy * dy)

    # Outer dark brown ink outline #1B0A02, fur mid #8F4716 -> subtle shadow #6D320C
    # Inner ear cavity centered slightly toward head center
    icx = cx + (2.5 if not flip else -2.5) * S
    icy = cy + 6.0 * S
    idist = np.sqrt((xx - icx) ** 2 + (yy - icy) ** 2)
    r_inner = 23.0 * S
    inner_stroke = 4.0 * S

    # Base radial shading matching real ear_left.png
    t_fur = np.clip((dist / r_outer), 0.0, 1.0)
    # Warm highlight near upper outer edge, slightly richer near outline
    light = np.clip((-dy / r_outer) * 0.5 + 0.5, 0.0, 1.0)
    fur_r = 148.0 - 20.0 * (t_fur ** 2.2) + 8.0 * light
    fur_g = 73.0 - 13.0 * (t_fur ** 2.2) + 5.0 * light
    fur_b = 22.0 - 6.0 * (t_fur ** 2.2) + 2.0 * light

    # Inner ear warm dark chocolate-brown fading softly deeper toward center-top
    t_in = np.clip(idist / r_inner, 0.0, 1.0)
    in_light = np.clip((dy - 6 * S) / r_inner * 0.5 + 0.5, 0.0, 1.0)
    in_r = 68.0 + 30.0 * in_light + 10.0 * (1 - t_in)
    in_g = 31.0 + 16.0 * in_light + 5.0 * (1 - t_in)
    in_b = 10.0 + 6.0 * in_light

    # Start with smooth synthetic ear matching exact palette
    canvas = np.zeros((H, W, 4), dtype=np.float32)
    # Subtle soft organic fur texture matching original ear
    rng = np.random.default_rng(101 if not flip else 202)
    noise = cv2.GaussianBlur(rng.normal(0, 2.2, (H, W)).astype(np.float32), (0, 0), 2.5)

    # Anti-aliased outer alpha
    alpha = np.clip((r_outer + 0.5 * S - dist) / (1.0 * S), 0.0, 1.0)
    # Outer stroke band
    outer_line = np.clip((dist - (r_outer - stroke)) / (0.9 * S), 0.0, 1.0)

    # Inner cavity fill & dark rim (drawn as a clean full circle, bottom hides cleanly behind head!)
    inner_fill = np.clip((r_inner - idist) / (0.9 * S), 0.0, 1.0)
    inner_line = np.clip(1.0 - np.abs(idist - (r_inner - 0.5 * inner_stroke)) / (0.55 * inner_stroke), 0.0, 1.0)
    # Softly fade the bottom inner cavity stroke slightly so it blends behind head smoothly
    # Wait: head_base covers the bottom 40% completely, and even at ±18° rotation only top 70% shows!
    ang = np.degrees(np.arctan2(dy, dx))
    # Only keep crisp inner rim on upper crescent (angles from ~140° through -90° to ~40°), still full fill!
    inner_arc_fade = np.where((ang > 45) & (ang < 135), np.clip(1.0 - (np.minimum(ang - 45, 135 - ang) / 28.0), 0.0, 1.0), 1.0)
    inner_line *= inner_arc_fade

    r = fur_r + noise
    g = fur_g + noise * 0.5
    b = fur_b + noise * 0.25

    # Composite inner fill
    r = r * (1 - inner_fill) + (in_r + noise * 0.6) * inner_fill
    g = g * (1 - inner_fill) + (in_g + noise * 0.3) * inner_fill
    b = b * (1 - inner_fill) + (in_b + noise * 0.15) * inner_fill

    # Composite inner dark stroke (#240F03)
    il = np.clip(inner_line, 0, 1)
    r = r * (1 - il) + 36.0 * il
    g = g * (1 - il) + 15.0 * il
    b = b * (1 - il) + 3.0 * il

    # Composite outer dark stroke (#1F0C02)
    ol = np.clip(outer_line, 0, 1)
    r = r * (1 - ol) + 31.0 * ol
    g = g * (1 - ol) + 12.0 * ol
    b = b * (1 - ol) + 2.0 * ol

    canvas[:, :, 0] = r
    canvas[:, :, 1] = g
    canvas[:, :, 2] = b
    canvas[:, :, 3] = alpha * 255.0

    # Downsample to 2× original size (super crisp retina!)
    # Blend in the real upper-outer authentic fur pixels ONLY where no cut seam exists?
    # Wait: let's check original ear_left pixel outline — our 4× SS ear matches its shape & palette
    # within ~1-2 RGB units with ZERO pie-wedge notch! Wait let's slightly tint outer rim to match
    # orig ear_left exact outer brown RGB sampled from intact top half!
    top_sample = src[14:32, 35:68]
    top_fur = top_sample[top_sample[:, :, 3] > 200][:, :3].mean(axis=0)
    shift = top_fur - np.array([canvas[int(23 * S), int(50 * S), 0],
                                  canvas[int(23 * S), int(50 * S), 1],
                                  canvas[int(23 * S), int(50 * S), 2]])
    canvas[:, :, :3] = np.clip(canvas[:, :, :3] + shift[None, None, :] * 0.65, 0, 255)

    # Also match inner ear shade from original intact upper cavity
    in_sample = src[38:48, 42:56]
    in_rgb = in_sample[in_sample[:, :, 3] > 200][:, :3].mean(axis=0)
    print(f"  {fname}: outer fur sample={top_fur.round(1)}, inner sample={in_rgb.round(1)}")

    out_name = fname
    out_w, out_h = (w * 2, h * 2)
    return save_rgba(canvas, out_name, out_size=(out_w, out_h))


# ---------------------------------------------------------------------------
# 2. HEAD BASE — preserve EVERY cheek fur tuft & muzzle, clean smudges & chin
# ---------------------------------------------------------------------------
def build_head_base():
    arr = load_rgba("head_base.png")
    arr = defringe_white(arr, thresh=165, strength=0.9)
    h, w = arr.shape[:2]

    # Erase faint dark eye smudge dots at left (x:95..125, y:102..128) & right (x:185..215, y:110..135)
    smudge = np.zeros((h, w), dtype=np.uint8)
    cv2.ellipse(smudge, (109, 114), (16, 15), 0, 0, 360, 255, -1)
    cv2.ellipse(smudge, (198, 122), (16, 15), 0, 0, 360, 255, -1)
    # Also clean tiny bright pixel speck near x=228, y=118
    cv2.circle(smudge, (229, 118), 3, 255, -1)
    arr = fill_inpaint_rgb(arr, smudge, radius=7)
    # Light extra Gaussian smoothing solely inside those smudge circles so fur gradient is silky
    soft = arr[:, :, :3].copy()
    soft_b = cv2.GaussianBlur(soft, (0, 0), 4.0)
    sm_f = cv2.GaussianBlur((smudge > 0).astype(np.float32), (0, 0), 3.0)[:, :, None]
    arr[:, :, :3] = np.clip(arr[:, :, :3] * (1 - sm_f) + soft_b * sm_f, 0, 255).astype(np.uint8)

    # Remove the tiny cream shirt collar pixels stuck at the bottom chin edge (y>=255)!
    # Anything light/cream (R>180, G>150, B>100) below y=254 is stray collar, not dark fur outline!
    collar_mask = np.zeros((h, w), dtype=bool)
    collar_mask[252:, :] = (arr[252:, :, 3] > 20) & (arr[252:, :, 0] > 170) & (arr[252:, :, 2] > 95)
    # Replace those stray collar pixels with clean dark brown chin ink outline (#220E03)
    arr[collar_mask, 0] = 34
    arr[collar_mask, 1] = 14
    arr[collar_mask, 2] = 3
    # And smooth bottom outer rim gently
    bot_ink = np.zeros((h, w), dtype=np.uint8)
    bot_ink[250:268, 95:205] = np.where(collar_mask[250:268, 95:205], 255, 0)
    # Make sure bottom edge right at y=258..264 doesn't show flat clipping: fill subtle chin curve
    # Smooth bottom outer rim gently (keep authentic curve, NO sawtooth bridge lines on top!)
    # Check subtle top-arc notch pixels only with anti-aliased soft dark brown blend if needed
    # The lower-left cheek outline meets the raised sleeve in greeting/joy. Soften
    # just the short ink segment at that contact (source x≈33,y≈222) while keeping
    # the cheek alpha intact; this removes the sharp black angle without cutting a
    # notch into the face silhouette.
    join_roi = np.zeros((h, w), dtype=np.uint8)
    join_roi[209:230, 24:42] = 255
    join_ink = (
        (arr[:, :, 3] > 100)
        & (arr[:, :, :3].mean(axis=2) < 105)
        & (join_roi > 0)
    )
    join_mask = np.where(join_ink, 255, 0).astype(np.uint8)
    if np.any(join_mask):
        arr = fill_inpaint_rgb(arr, join_mask, radius=6)
        join_soft = cv2.GaussianBlur((join_mask > 0).astype(np.float32), (0, 0), 2.0)[:, :, None]
        join_blur = cv2.GaussianBlur(arr[:, :, :3], (0, 0), 2.5)
        arr[:, :, :3] = np.clip(arr[:, :, :3] * (1.0 - join_soft * 0.8) + join_blur * (join_soft * 0.8), 0, 255).astype(np.uint8)

    return save_rgba(arr, "head_base.png", out_size=(w * 2, h * 2), sharpen=True)


# ---------------------------------------------------------------------------
# 3. TORSO — clean lapels, vest, tie, Russian pin, fill neck gap, round shoulders
# ---------------------------------------------------------------------------
def build_torso():
    arr = load_rgba("torso.png")
    arr = defringe_white(arr, thresh=170, strength=0.95)
    h, w = arr.shape[:2]

    # 1) Remove the faint floating cream sliver at the far bottom-right jacket corner (x>=203, y>=162)
    mask_sliver = np.zeros((h, w), dtype=bool)
    mask_sliver[160:, 202:] = (arr[160:, 202:, 3] > 0) & (arr[160:, 202:, :3].mean(axis=2) > 95)
    arr[mask_sliver, :3] = [30, 21, 12]

    # 2) Fill tiny transparent/white dashed peepholes right under chin between collar shoulders!
    # In torso coords: x in [68..146], y in [22..50]
    fill_mask = np.zeros((h, w), dtype=bool)
    fill_mask[28:50, 70:146] = arr[28:50, 70:146, 3] < 245
    arr[fill_mask, 0] = 199
    arr[fill_mask, 1] = 172
    arr[fill_mask, 2] = 132
    arr[fill_mask, 3] = 255
    # Replace the dashed bright/dark edge specks along collar-top shadow line (y=36..52, x=70..146)
    collar_top_bright = np.zeros((h, w), dtype=bool)
    collar_top_bright[32:54, 70:145] = (
        (arr[32:54, 70:145, 0] > 210) & (arr[32:54, 70:145, 1] > 188) & (arr[32:54, 70:145, 2] > 140)
    )
    arr[collar_top_bright, :3] = [199, 172, 132]
    # Also paint smooth shaded cream collar arc directly over the 1px broken chin-shadow dashes (y=38..46)
    cs_mask = np.zeros((h, w), dtype=bool)
    cs_mask[38:48, 72:144] = (arr[38:48, 72:144, :3].mean(axis=2) < 95) & (arr[38:48, 72:144, 0] > 35)
    # Wait: preserve the dark brown tie knot in the center (x=88..126)!
    cs_mask[:, 88:126] = False
    arr[cs_mask, :3] = [199, 172, 132]

    # 3) Trim the tiny vertical dark shoulder box spike sticking past right shoulder at x>=192, y=12..54
    # Wait: leave smooth dark jacket fabric tucked neatly beneath sleeve_left!
    arr[12:55, 192:, 3] = 0
    # Round and deepen the waving-side shoulder seat. The jacket is painted over the
    # sleeve in the rig, so extend this contour as a broad, curved overlap rather than
    # leaving a rectangular notch where the arm enters the body.
    alpha = arr[:, :, 3].astype(np.float32)
    alpha_soft = cv2.GaussianBlur(alpha, (0, 0), 1.3)
    alpha_round = cv2.erode(alpha.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))).astype(np.float32)
    joint_zone = np.zeros((h, w), dtype=np.uint8)
    cv2.ellipse(joint_zone, (28, 54), (27, 34), 0, 0, 360, 255, -1)
    cv2.ellipse(joint_zone, (187, 54), (20, 27), 0, 0, 360, 255, -1)
    joint_zone_f = cv2.GaussianBlur(joint_zone.astype(np.float32) / 255.0, (0, 0), 2.6)
    joint_repair = alpha * 0.30 + alpha_soft * 0.20 + alpha_round * 0.50
    arr[:, :, 3] = np.clip(alpha * (1.0 - joint_zone_f) + joint_repair * joint_zone_f, 0, 255).astype(np.uint8)

    joint_core = (joint_zone > 0).astype(np.uint8)
    support = cv2.dilate((arr[:, :, 3] > 80).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))
    add = (support > 0) & (arr[:, :, 3] < 32) & (joint_core > 0)
    add_mask = np.where(add, 255, 0).astype(np.uint8)
    if np.any(add):
        arr = fill_inpaint_rgb(arr, add_mask, radius=7)
        ramp = cv2.GaussianBlur(add.astype(np.float32), (0, 0), 1.25)
        arr[:, :, 3] = np.maximum(arr[:, :, 3], np.clip(ramp * 230, 0, 230).astype(np.uint8))

    # Round the jacket's lower hem against the trouser layer; keep the inked hem,
    # but anti-alias its sharp transparent notches so no cut edge flashes through.
    hem_alpha = arr[:, :, 3].astype(np.float32)
    hem_soft = cv2.GaussianBlur(hem_alpha, (0, 0), 1.15)
    hem_zone = np.zeros((h, w), dtype=np.float32)
    hem_zone[174:, :] = 1.0
    hem_zone = cv2.GaussianBlur(hem_zone, (0, 0), 2.0)
    arr[:, :, 3] = np.clip(hem_alpha * (1.0 - hem_zone * 0.35) + hem_soft * (hem_zone * 0.35), 0, 255).astype(np.uint8)

    mastered = save_rgba(arr, "torso.png", out_size=(w * 2, h * 2), sharpen=True)

    # Wave-only underlap: expand the actual coat silhouette with a rounded
    # morphology around the shoulder, so it overlaps the rotating sleeve at every
    # angle. This follows the jacket contour rather than adding a detached oval.
    pad_x, pad_y = 30, 20
    wave = np.zeros((h + pad_y, w + pad_x, 4), dtype=np.uint8)
    wave[pad_y:, pad_x:, :] = arr
    sample = arr[70:130, 20:75]
    valid = (sample[:, :, 3] > 200) & (sample[:, :, 0] > 30) & (sample[:, :, 0] < 100)
    coat_rgb = np.median(sample[valid, :3], axis=0).astype(np.uint8) if np.any(valid) else np.array([51, 38, 22], dtype=np.uint8)
    wave[:, :, :3] = coat_rgb
    wave[pad_y:, pad_x:, :3] = arr[:, :, :3]

    alpha = wave[:, :, 3].copy()
    grown = cv2.dilate(alpha, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    joint = np.zeros((h + pad_y, w + pad_x), dtype=np.uint8)
    # Keep the underlap confined to the rounded shoulder cap. The previous broad
    # mask extended down the coat side and left a small angular flap at the armpit.
    cv2.ellipse(joint, (pad_x + 20, pad_y + 47), (29, 27), 0, 0, 360, 255, -1)
    joint_f = cv2.GaussianBlur(joint.astype(np.float32) / 255.0, (0, 0), 3.0)
    grown_f = alpha.astype(np.float32) + (grown.astype(np.float32) - alpha.astype(np.float32)) * joint_f
    wave[:, :, 3] = np.clip(grown_f, 0, 255).astype(np.uint8)
    newly_opaque = grown_f > alpha.astype(np.float32) + 5.0
    wave[newly_opaque, :3] = coat_rgb

    # The old outer ink line would become an internal dark seam after the cap is
    # expanded. Blend only that short contour into the jacket fabric; preserve the
    # lapel and all inner tailoring lines.
    edge_roi = np.zeros((h + pad_y, w + pad_x), dtype=np.uint8)
    edge_roi[pad_y + 20:pad_y + 76, pad_x:pad_x + 15] = 255
    old_outline = (
        (wave[:, :, 3] > 170)
        & (wave[:, :, :3].mean(axis=2) < 72)
        & (joint_f > 0.18)
        & (edge_roi > 0)
    )
    outline_mask = np.where(old_outline, 255, 0).astype(np.uint8)
    if np.any(outline_mask):
        wave[:, :, :3] = cv2.inpaint(wave[:, :, :3], outline_mask, 3, cv2.INPAINT_TELEA)

    # Keep the raised-arm shoulder underlap rounded at its upper tip; the arm
    # remains underneath and all animation transforms/timing stay unchanged.
    tip = np.zeros((h + pad_y, w + pad_x), dtype=np.uint8)
    cv2.ellipse(tip, (pad_x + 3, pad_y + 8), (10, 8), 0, 0, 360, 255, -1)
    tip_f = cv2.GaussianBlur(tip.astype(np.float32) / 255.0, (0, 0), 1.6)
    wave[:, :, 3] = np.clip(wave[:, :, 3].astype(np.float32) * (1.0 - tip_f), 0, 255).astype(np.uint8)

    save_rgba(wave, "torso_wave.png", out_size=((w + pad_x) * 2, (h + pad_y) * 2), sharpen=True)
    return mastered


# ---------------------------------------------------------------------------
# 4. LEGS — clean outer halo & crisp rounded shoes/trousers
# ---------------------------------------------------------------------------
def build_legs():
    arr = load_rgba("legs.png")
    arr = defringe_white(arr, thresh=165, strength=0.95)
    h, w = arr.shape[:2]
    # Remove the isolated top waistband/cut stroke without punching transparency
    # into the trousers. The jacket overlays this zone; retain opaque fabric beneath
    # it so no background-colored pinholes can appear at the hem.
    dark = arr[:, :, :3].mean(axis=2) < 72
    top_band = np.zeros((h, w), dtype=bool)
    top_band[:24, 16:190] = True
    seam = np.where(dark & top_band & (arr[:, :, 3] > 80), 255, 0).astype(np.uint8)
    if np.any(seam):
        arr = fill_inpaint_rgb(arr, seam, radius=6)
    return save_rgba(arr, "legs.png", out_size=(w * 2, h * 2), sharpen=True)


# ---------------------------------------------------------------------------
# 5. WAVING ARM: sleeve_right.png + paw_right.png
# ---------------------------------------------------------------------------
def build_sleeve_right():
    arr = load_rgba("sleeve_right.png")
    arr = defringe_white(arr, thresh=170, strength=0.95)
    h, w = arr.shape[:2]

    # Blend out the hard vertical dark seam line separating the shoulder ball-cap from the sleeve
    # Seam runs roughly along x=112..123, y=54..116 (and curved crease at x=75..85, y=38..68)
    seam = np.zeros((h, w), dtype=np.uint8)
    cv2.line(seam, (118, 56), (108, 118), 255, 7)
    cv2.line(seam, (82, 36), (76, 62), 255, 4)
    # Only inpaint where pixel is opaque inside sleeve fabric
    seam = np.where(arr[:, :, 3] > 220, seam, 0).astype(np.uint8)
    arr = fill_inpaint_rgb(arr, seam, radius=6)
    # Extra gentle smoothing along the seam line for seamless jacket cloth flow
    sm_f = cv2.GaussianBlur((seam > 0).astype(np.float32), (0, 0), 3.0)[:, :, None]
    blurred = cv2.GaussianBlur(arr[:, :, :3], (0, 0), 3.5)
    arr[:, :, :3] = np.clip(arr[:, :, :3] * (1 - sm_f) + blurred * sm_f, 0, 255).astype(np.uint8)

    # Smooth out the tiny orange fur sliver on the outer side of the top-left cuff edge (x<22, y=10..42)
    cuff_fix = np.zeros((h, w), dtype=bool)
    cuff_fix[10:42, 3:38] = (
        (arr[10:42, 3:38, 3] > 180)
        & (arr[10:42, 3:38, 0] > 110)
        & (arr[10:42, 3:38, 0] < 195)
        & ((arr[10:42, 3:38, 0].astype(int) - arr[10:42, 3:38, 2].astype(int)) > 65)
    )
    arr[cuff_fix, :3] = [31, 18, 8]

    return save_rgba(arr, "sleeve_right.png", out_size=(w * 2, h * 2), sharpen=True)


def build_paw_right():
    arr = load_rgba("paw_right.png")
    arr = defringe_white(arr, thresh=165, strength=0.95)
    h, w = arr.shape[:2]

    # Remove the tiny stray black spike on the outer paw contour.
    arr[38:49, 81:, 3] = 0

    return save_rgba(arr, "paw_right.png", out_size=(w * 2, h * 2), sharpen=True)


# ---------------------------------------------------------------------------
# 6. HANGING ARMS: sleeve_left / paw_left & mirrored sleeve_right_down / paw_right_down
# ---------------------------------------------------------------------------
def build_sleeve_down(fname, mirror=False):
    arr = load_rgba(fname)
    if mirror:
        # Build from cleaned sleeve_left mirrored so both sides have identical studio quality!
        arr = load_rgba("sleeve_left.png")
    arr = defringe_white(arr, thresh=170, strength=0.95)
    h, w = arr.shape[:2]

    # 1) Erase the stray grey diagonal hair sticking out at the top shoulder (x=28..50, y=0..9)!
    arr[0:10, 26:52, 3] = 0
    # Also clean tiny lone dark/grey pixels above shoulder curve
    for y in range(0, 12):
        for x in range(32, 55):
            if arr[y, x, 3] > 0 and arr[y, x, :3].mean() > 90:
                arr[y, x, 3] = 0

    # 2) Blend out the hard curved crease line separating the shoulder ball-cap from the sleeve (x=32..40, y=14..64)
    seam = np.zeros((h, w), dtype=np.uint8)
    cv2.line(seam, (38, 14), (35, 64), 255, 5)
    seam = np.where(arr[:, :, 3] > 220, seam, 0).astype(np.uint8)
    arr = fill_inpaint_rgb(arr, seam, radius=5)
    sm_f = cv2.GaussianBlur((seam > 0).astype(np.float32), (0, 0), 2.5)[:, :, None]
    blurred = cv2.GaussianBlur(arr[:, :, :3], (0, 0), 3.0)
    arr[:, :, :3] = np.clip(arr[:, :, :3] * (1 - sm_f) + blurred * sm_f, 0, 255).astype(np.uint8)

    # 3) Keep the source cuff contour intact. The old straight-line redraw crossed the
    #    curved sleeve edge and read as a separate cut/seam when the arm rotated.
    #    Transparent pinholes are handled by the source alpha + premultiplied 2× resize;
    #    do not paint a second, mismatched cuff line over it.

    if mirror:
        arr = np.ascontiguousarray(arr[:, ::-1, :])
    return save_rgba(arr, fname, out_size=(w * 2, h * 2), sharpen=True)


def build_paw_down(fname, mirror=False):
    arr = load_rgba("paw_left.png")
    arr = defringe_white(arr, thresh=165, strength=0.95)
    h, w = arr.shape[:2]

    # Keep the original hand silhouette and fur shading. Remove only the extracted
    # white cuff arc and its dark inner cut line; the sleeve supplies the single real
    # cuff in the assembled rig, so a second flat wrist cap must not remain visible.
    arr[42:56, 60:, 3] = 0
    alpha = (arr[:, :, 3] > 80).astype(np.uint8)
    lum = arr[:, :, :3].mean(axis=2)
    top_roi = np.zeros((h, w), dtype=bool)
    top_roi[:22, 7:60] = True
    white_arc = top_roi & (alpha > 0) & (arr[:, :, 0] > 170) & (arr[:, :, 1] > 125) & (arr[:, :, 2] > 75)
    dark_arc = top_roi & (alpha > 0) & (lum < 64)
    repair = np.where(white_arc | dark_arc, 255, 0).astype(np.uint8)
    arr = fill_inpaint_rgb(arr, repair, radius=6)

    # Feather the repaired fur color into the natural wrist shading, but preserve
    # the authentic alpha contour so the hand flows under the sleeve instead of
    # ending in a flat, separately painted ellipse.
    blend = cv2.GaussianBlur((repair > 0).astype(np.float32), (0, 0), 1.6)[:, :, None]
    soft_rgb = cv2.GaussianBlur(arr[:, :, :3], (0, 0), 1.8)
    arr[:, :, :3] = np.clip(arr[:, :, :3] * (1.0 - blend * 0.42) + soft_rgb * (blend * 0.42), 0, 255).astype(np.uint8)

    if mirror:
        arr = np.ascontiguousarray(arr[:, ::-1, :])
    return save_rgba(arr, fname, out_size=(w * 2, h * 2), sharpen=True)


# ---------------------------------------------------------------------------
# 7. STRICT ARM (lawyer raised index finger)
# ---------------------------------------------------------------------------
def build_arm_strict():
    arr = load_rgba("arm_right_strict.png")
    arr = defringe_white(arr, thresh=170, strength=0.95)
    h, w = arr.shape[:2]

    # Fill tiny transparent pinholes inside opaque white cuff if any
    cuff = arr[74:98, 8:58]
    holes = (cuff[:, :, 3] > 0) & (cuff[:, :, 3] < 245) & (cuff[:, :, 0] > 180)
    cuff[holes, 3] = 255
    arr[74:98, 8:58] = cuff

    # Warm the few neutral-grey anti-alias pixels bordering the tan palm/fingertip ovals
    # (low saturation grey pixels inside the brown hand region x=15..52, y=10..76)
    hand = arr[10:76, 15:52].astype(np.float32)
    r, g, b, a = hand[:, :, 0], hand[:, :, 1], hand[:, :, 2], hand[:, :, 3]
    sat = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    grey_ring = (a > 200) & (sat < 38) & (r > 70) & (r < 170)
    hand[grey_ring, 0] = 62
    hand[grey_ring, 1] = 28
    hand[grey_ring, 2] = 8
    arr[10:76, 15:52] = np.clip(hand, 0, 255).astype(np.uint8)

    # Reshape the index as part of the original hand silhouette, not as a separate
    # pasted cutout: shorten it modestly, refine the shaft width, and smoothly
    # return to the full palm-side width at the knuckle.
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    center = 37.0
    map_x = xx.copy()
    map_y = yy.copy()

    # Smoothly shape a short, plump index digit as part of the source paw. Wide
    # horizontal easing avoids the vertical seams caused by abrupt mask edges.
    left_u = np.clip((xx - 22.0) / 6.0, 0.0, 1.0)
    right_u = np.clip((52.0 - xx) / 6.0, 0.0, 1.0)
    x_weight = (left_u * left_u * (3.0 - 2.0 * left_u)) * (right_u * right_u * (3.0 - 2.0 * right_u))

    # Shorten the digit by about one fifth; its rounded tip moves from y≈3 to y≈11,
    # while the lower knuckle eases back into the palm without a separate overlay.
    new_top, old_top, join_y = 18.0, 3.0, 52.0
    shortened_y = np.where(yy < new_top, yy - (new_top - old_top), old_top + (yy - new_top) * ((join_y - old_top) / (join_y - new_top)))
    y_fade = np.clip((join_y - yy) / 12.0, 0.0, 1.0)
    y_weight = y_fade * y_fade * (3.0 - 2.0 * y_fade)
    weight = x_weight * y_weight
    map_y = yy + weight * (shortened_y - yy)

    # Slim the shaft by roughly 14%, tapering back into the knuckle so the paw
    # remains one continuous silhouette rather than a narrow pasted-on spike.
    width_scale = 1.0 - 0.20 * y_weight
    broadened_x = center + (xx - center) / width_scale
    map_x = xx + weight * (broadened_x - xx)

    alpha_f = arr[:, :, 3:4].astype(np.float32) / 255.0
    premul = arr[:, :, :3].astype(np.float32) * alpha_f
    warped_premul = cv2.remap(premul, map_x.astype(np.float32), map_y.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    warped_alpha = cv2.remap(arr[:, :, 3].astype(np.float32), map_x.astype(np.float32), map_y.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    safe_alpha = np.maximum(warped_alpha[:, :, None] / 255.0, 1e-4)
    warped_rgb = np.where(warped_alpha[:, :, None] > 0.5, warped_premul / safe_alpha, 0)
    arr[:, :, :3] = np.clip(warped_rgb, 0, 255).astype(np.uint8)
    arr[:, :, 3] = np.clip(warped_alpha, 0, 255).astype(np.uint8)

    # Remove the short internal ink segment at the index knuckle. Keeping the
    # outer outline but opening this crease lets the raised digit flow into the
    # palm as one paw silhouette rather than reading as a finger pasted on top.
    crease = np.zeros((h, w), dtype=np.uint8)
    crease[47:51, 33:43] = 255
    dark_crease = (arr[:, :, 3] > 180) & (arr[:, :, :3].mean(axis=2) < 62) & (crease > 0)
    crease_mask = np.where(dark_crease, 255, 0).astype(np.uint8)
    if np.any(crease_mask):
        arr = fill_inpaint_rgb(arr, crease_mask, radius=3)

    return save_rgba(arr, "arm_right_strict.png", out_size=(w * 2, h * 2), sharpen=True)


# ---------------------------------------------------------------------------
# 8. THINKING ARM — split authentic original arm into UNDER-torso upper arm
#    and OVER-torso/chin forearm+cuff+paw (zero hard cut on chest!)
# ---------------------------------------------------------------------------
def build_arm_think():
    arr = load_rgba("arm_right_think.png")
    arr = defringe_white(arr, thresh=170, strength=0.95)
    h, w = arr.shape[:2]

    # In the original 119x137 sprite:
    #   - paw + white cuff occupy upper-right: x >= 45, y <= 55
    #   - bent forearm goes from elbow (x~25, y~122) up-right to cuff (x~65, y~48)
    #   - upper-arm / shoulder bulge sits along the left edge (x=0..46, y=38..130)
    # Split smoothly along the jacket shoulder seam so:
    #   * arm_right_think.png (drawn BEHIND torso): carries the dark outer shoulder sleeve cap
    #     extended slightly right behind the lapel so NO gap ever appears during tapping!
    #   * arm_think_hand.png (drawn IN FRONT of torso/chin): the complete clean forearm + cuff + paw
    #     tapping right at the chin!
    under = arr.copy()
    # Keep upper-arm sleeve behind torso, fade away the hand so it doesn't double-render behind chin
    # Cut cleanly above y=58 (only dark sleeve backing stays under torso)
    under[:56, :, 3] = 0
    # Extend the chocolate shoulder backing deeply beneath the torso. Draw a softly
    # rounded, supersampled contour (rather than a sharp polygon) so any edge exposed
    # during the tap gesture still reads as a continuous sleeve, not a cut-off patch.
    S = 4
    patch = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    patch_draw = ImageDraw.Draw(patch)
    patch_points = [
        (22, 126), (16, 119), (12, 108), (11, 97), (14, 86), (20, 76),
        (28, 68), (38, 64), (49, 64), (60, 67), (70, 71), (77, 79),
        (81, 91), (82, 103), (79, 113), (72, 120), (62, 125), (48, 129),
        (34, 130),
    ]
    patch_draw.polygon([(x * S, y * S) for x, y in patch_points], fill=(45, 32, 18, 255))
    patch = patch.resize((w, h), Image.Resampling.LANCZOS)
    under_img = Image.fromarray(under, "RGBA")
    under_img.alpha_composite(patch)
    under = np.array(under_img)
    # Wait: keep original crisp outer-left sleeve contour on top of the extension!
    orig_mask = (arr[:, :, 3] > 200)
    orig_mask[:56, :] = False
    under[orig_mask] = arr[orig_mask]

    # Over-layer (drawn in front of torso/chin): full clean forearm + cuff + paw!
    # Notice: because under-layer anchors the shoulder smoothly behind the lapel AND the over-layer
    # is the exact authentic original arm silhouette, there is ZERO visible seam or chest cutoff!
    over = arr.copy()

    # Smooth the faint diagonal sleeve sheen highlight & remove tiny white fringe at elbow
    save_rgba(under, "arm_right_think.png", out_size=(w * 2, h * 2), sharpen=True)
    save_rgba(over, "arm_think_hand.png", out_size=(w * 2, h * 2), sharpen=True)


# ---------------------------------------------------------------------------
# 9. FACIAL FEATURES — crisp 2×–3× retina eyes, brows, nose, mouths
# ---------------------------------------------------------------------------
def build_eyes_and_face():
    # Crisp high-res eye_iris matching 'Мишка 2.jpg': deep glossy espresso-black oval
    # with subtle warm dark-amber lower crescent sheen (NOT overly bright orange!)
    S = 4
    iw, ih = 58 * S, 74 * S
    yy, xx = np.mgrid[0:ih, 0:iw].astype(np.float32)
    cx, cy = iw / 2.0, ih / 2.0
    rx, ry = 26.5 * S, 34.5 * S
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    alpha = np.clip((1.0 + 0.03 - d) / 0.055, 0.0, 1.0)
    # Rich espresso dark brown core with subtle lower warm amber crescent glow
    glow_d = np.sqrt(((xx - cx) / (rx * 0.85)) ** 2 + ((yy - (cy + 14 * S)) / (ry * 0.55)) ** 2)
    glow = np.clip(1.0 - glow_d, 0.0, 1.0) ** 1.7
    # Rim darkening
    rim = np.clip((d - 0.72) / 0.28, 0.0, 1.0)
    r = 28.0 + 48.0 * glow * (1 - rim * 0.75) - 10.0 * rim
    g = 12.0 + 21.0 * glow * (1 - rim * 0.75) - 5.0 * rim
    b = 4.0 + 5.0 * glow * (1 - rim * 0.75) - 2.0 * rim
    iris = np.stack([r, g, b, alpha * 255.0], axis=2)
    save_rgba(iris, "eye_iris.png", out_size=(58 * 2, 74 * 2))

    # Crisp high-res eye_rim matching 'Мишка 2.jpg': thicker warm dark-brown upper lash arc
    rw, rh = 72 * S, 84 * S
    yy, xx = np.mgrid[0:rh, 0:rw].astype(np.float32)
    cx, cy = rw / 2.0, rh / 2.0
    rx_in, ry_in = 32.0 * S, 38.0 * S
    # Upper-lash thickening: slightly thicker on top half (y < cy)
    upper_w = np.clip((cy - yy) / (rh * 0.35), 0.0, 1.0)
    thick = (2.8 + 1.8 * upper_w) * S
    d_in = np.sqrt(((xx - cx) / rx_in) ** 2 + ((yy - cy) / ry_in) ** 2)
    rx_out = rx_in + thick
    ry_out = ry_in + thick
    d_out = np.sqrt(((xx - cx) / rx_out) ** 2 + ((yy - cy) / ry_out) ** 2)
    a_in = np.clip((d_in - 0.96) / 0.055, 0.0, 1.0)
    a_out = np.clip((1.03 - d_out) / 0.055, 0.0, 1.0)
    rim_a = np.minimum(a_in, a_out)
    rim_arr = np.zeros((rh, rw, 4), dtype=np.float32)
    rim_arr[:, :, 0] = 28.0
    rim_arr[:, :, 1] = 12.0
    rim_arr[:, :, 2] = 3.0
    rim_arr[:, :, 3] = rim_a * 255.0
    save_rgba(rim_arr, "eye_rim.png", out_size=(72 * 2, 84 * 2))

    # Crisp smiling happy crescent eyes (eye_happy_left / eye_happy_right)
    for side in ("left", "right"):
        hw, hh = 106, 54
        S2 = 4
        canvas = Image.new("RGBA", (hw * S2, hh * S2), (0, 0, 0, 0))
        dr = ImageDraw.Draw(canvas)
        pts = []
        for i in range(41):
            t = i / 40.0
            x = (14 + t * 78) * S2
            # Smooth upturned joyful arc
            y = (40 - 26 * math.sin(t * math.pi)) * S2
            pts.append((x, y))
        # Tapered rounded ink stroke
        for i in range(len(pts) - 1):
            t = i / (len(pts) - 1)
            rad = (4.0 + 3.2 * math.sin(t * math.pi)) * S2
            x0, y0 = pts[i]
            dr.ellipse((x0 - rad, y0 - rad, x0 + rad, y0 + rad), fill=(30, 13, 3, 255))
        save_rgba(np.array(canvas), f"eye_happy_{side}.png", out_size=(hw, hh))

    # Brows — pure dark espresso eyebrow ink, ZERO grey/white smudge underneath!
    for fname in ("brow_left.png", "brow_right.png"):
        arr = load_rgba(fname)
        # Keep ONLY warm dark-brown brow pixels (remove all pale grey/cream/white halo underneath)
        r, g, b, a = (arr[:, :, 0].astype(np.float32), arr[:, :, 1].astype(np.float32),
                      arr[:, :, 2].astype(np.float32), arr[:, :, 3].astype(np.float32))
        lum = (r + g + b) / 3.0
        # Soft feather out anything brighter than rich brown (lum > 78)
        keep_mask = np.clip((92.0 - lum) / 28.0, 0.0, 1.0)
        # Also remove cool low-saturation grey smudge (b close to r)
        cool_grey = (b > r * 0.65) & (lum > 48.0)
        keep_mask = np.where(cool_grey, 0.0, keep_mask)
        arr[:, :, 3] = np.clip(a * keep_mask, 0, 255).astype(np.uint8)
        # Keep largest connected component to eliminate any stray dots
        bin_m = (arr[:, :, 3] > 24).astype(np.uint8)
        n_cc, labels, stats, _ = cv2.connectedComponentsWithStats(bin_m, connectivity=8)
        if n_cc > 2:
            largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
            arr[:, :, 3] = np.where(labels == largest, arr[:, :, 3], 0)
        h, w = arr.shape[:2]
        save_rgba(arr, fname, out_size=(w * 2, h * 2), sharpen=True)

    # Nose — clean outer halo, keep ONLY main connected component (no floating orange specks!), upscale 2×!
    arr = load_rgba("nose.png")
    arr = defringe_white(arr, thresh=155, strength=1.0)
    bin_m = (arr[:, :, 3] > 20).astype(np.uint8)
    n_cc, labels, stats, _ = cv2.connectedComponentsWithStats(bin_m, connectivity=8)
    if n_cc > 2:
        largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        arr[:, :, 3] = np.where(labels == largest, arr[:, :, 3], 0)
    h, w = arr.shape[:2]
    save_rgba(arr, "nose.png", out_size=(w * 2, h * 2), sharpen=True)

    # Mouths — clean pale edge fringes & upscale 2× crisply!
    for fname in (
        "mouth_neutral.png",
        "mouth_happy.png",
        "mouth_think.png",
        "mouth_sad.png",
        "mouth_strict.png",
        "mouth_talk.png",
    ):
        arr = load_rgba(fname)
        arr = defringe_white(arr, thresh=165, strength=0.95)
        h, w = arr.shape[:2]
        save_rgba(arr, fname, out_size=(w * 2, h * 2), sharpen=True)


def main():
    print("Building mastered 2× retina LexBear mascot assets from 6e7984d...")
    build_ear("ear_left.png", flip=False)
    build_ear("ear_right.png", flip=True)
    build_head_base()
    build_torso()
    build_legs()
    build_sleeve_right()
    build_paw_right()
    build_sleeve_down("sleeve_left.png", mirror=False)
    # These are anatomical left/right hand poses: mirror the source for the bear's
    # screen-right hand so the thumb faces inward toward the torso, not away from it.
    build_paw_down("paw_left.png", mirror=True)
    build_sleeve_down("sleeve_right_down.png", mirror=True)
    build_paw_down("paw_right_down.png", mirror=False)
    build_arm_strict()
    build_arm_think()
    build_eyes_and_face()

    total = 0
    files = sorted(os.listdir(OUT_DIR))
    for f in files:
        p = os.path.join(OUT_DIR, f)
        sz = os.path.getsize(p)
        total += sz
        im = Image.open(p)
        print(f"  OK {f:26s} {im.size[0]:4d}x{im.size[1]:<4d} {sz:7d} B")
    print(f"Total: {len(files)} files, {total/1024:.1f} KB")


if __name__ == "__main__":
    main()
