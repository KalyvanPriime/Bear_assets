import math, os, re
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_ASSETS = os.path.join(ROOT_DIR, "assets", "mascot")
S = 0.36  # 252×346 internal render -> crisp 204×280 GIF panel, 40× faster!
RIG_W, RIG_H = int(round(700 * S)), int(round(960 * S))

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
    "feet": (401, 893), "hip": (401, 703), "neck": (405, 449),
    "shoulderR": (271, 499), "shoulderRDown": (269, 507), "shoulderL": (531, 507),
}
EYES = {
    "left": dict(x=285, y=260, w=72, h=84, rot=5.0, irisX=9.5, irisY=5.0, c1=(17.5,10.5,17.5,19.0), c2=(34.0,42.0,6.8,6.8)),
    "right": dict(x=463, y=273, w=72, h=84, rot=-4.5, irisX=-0.5, irisY=5.0, c1=(15.0,10.5,17.5,19.0), c2=(31.5,42.0,6.8,6.8)),
}
LID_FUR = (141, 70, 21, 255)
LID_LASH = (27, 10, 2, 255)
SCLERA = (252, 249, 242, 255)

def snake(n): return re.sub(r"(?<!^)(?=[A-Z])", "_", n).lower()
_C = {}
for k, v in PARTS.items():
    img = Image.open(os.path.join(OUT_ASSETS, snake(k) + ".png")).convert("RGBA")
    _C[k] = img.resize((max(1, int(round(v[2]*S))), max(1, int(round(v[3]*S)))), Image.LANCZOS)
_C["eyeIris"] = Image.open(os.path.join(OUT_ASSETS, "eye_iris.png")).convert("RGBA")
_C["eyeRim"] = Image.open(os.path.join(OUT_ASSETS, "eye_rim.png")).convert("RGBA")
_C["eyeHappyLeft"] = Image.open(os.path.join(OUT_ASSETS, "eye_happy_left.png")).convert("RGBA")
_C["eyeHappyRight"] = Image.open(os.path.join(OUT_ASSETS, "eye_happy_right.png")).convert("RGBA")

FONT_B = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
FONT_Q = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 11)
FONT_S = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 12)

def rot_paste(canvas, img, dest_xy, pivot_xy, deg, ty_add=0):
    dx, dy = dest_xy[0] * S, (dest_xy[1] + ty_add) * S
    if abs(deg) < 0.08:
        canvas.alpha_composite(img, (int(round(dx)), int(round(dy))))
        return
    px, py = pivot_xy[0] * S, pivot_xy[1] * S
    # Small affine transform around world pivot! Super fast!
    a = math.radians(deg)  # CW in screen coords (y-down)
    ca, sa = math.cos(a), math.sin(a)
    # Inverse map: src = pivot + R(-deg) * (dst - world_pivot)
    wx, wy = dx + px, dy + py
    # PIL AFFINE coeffs (a,b,c,d,e,f): src_x = a*dst_x + b*dst_y + c
    c = px - ca * wx - sa * wy
    f = py + sa * wx - ca * wy
    warped = img.transform(canvas.size, Image.AFFINE, (ca, sa, c, -sa, ca, f), resample=Image.BILINEAR)
    canvas.alpha_composite(warped)

def draw_eye(side, px=0.0, py=0.0, pscale=1.0, blink=0.0, ulid=0.0, ulrot=0.0, llid=0.0, happy_arc=0.0, tear=0.0, catch2=0.22):
    cfg = EYES[side]
    w, h = max(4, int(round(cfg["w"]*S))), max(4, int(round(cfg["h"]*S)))
    out = Image.new("RGBA", (w, h), (0,0,0,0))
    if happy_arc >= 0.5:
        hp = _C["eyeHappyLeft" if side=="left" else "eyeHappyRight"].resize((max(4,int(68*S)), max(4,int(35*S))), Image.LANCZOS)
        out.alpha_composite(hp, ((w-hp.width)//2, (h-hp.height)//2 + 1))
        return out.rotate(-cfg["rot"], Image.BILINEAR)
    iw, ih = max(4, int(round((cfg["w"]-6)*S))), max(4, int(round((cfg["h"]-6)*S)))
    inner = Image.new("RGBA", (iw, ih), (0,0,0,0))
    ImageDraw.Draw(inner).ellipse((0,0,iw-1,ih-1), fill=SCLERA)
    irw, irh = max(2,int(58*pscale*S)), max(2,int(74*pscale*S))
    iris = _C["eyeIris"].resize((irw, irh), Image.BILINEAR)
    ix = int(round((cfg["irisX"]+px)*S - (irw-58*S)/2))
    iy = int(round((cfg["irisY"]+py)*S - (irh-74*S)/2))
    inner.alpha_composite(iris, (ix, iy))
    dd = ImageDraw.Draw(inner)
    c1 = cfg["c1"]; dd.ellipse((ix+c1[0]*S, iy+c1[1]*S, ix+(c1[0]+c1[2])*S, iy+(c1[1]+c1[3])*S), fill=(255,255,255,255))
    c2 = cfg["c2"]; dd.ellipse((ix+c2[0]*S, iy+c2[1]*S, ix+(c2[0]+c2[2])*S, iy+(c2[1]+c2[3])*S), fill=(255,255,255,int(255*catch2)))
    if tear > 0.05:
        te = Image.new("RGBA", (iw, ih), (0,0,0,0))
        ImageDraw.Draw(te).rounded_rectangle((iw*0.16, ih-4, iw*0.84, ih-1), radius=2, fill=(232,245,255,int(200*tear)))
        inner.alpha_composite(te)
    cover = max(blink, ulid)
    if cover > 0.02:
        lh = int(round(ih*cover))
        lid = Image.new("RGBA", (iw+20, ih+14), (0,0,0,0))
        ld = ImageDraw.Draw(lid)
        ld.rectangle((0,0,iw+20,lh+7), fill=LID_FUR)
        ld.line((0,lh+7,iw+20,lh+7), fill=LID_LASH, width=2)
        ra = ulrot*(1-blink)
        if abs(ra) > 0.3:
            lid = lid.rotate(-ra, Image.BILINEAR, center=((iw+20)/2, lh+7))
        inner.alpha_composite(lid, (-10, -7))
    if llid > 0.02:
        yt = int(round(ih*(1-llid)))
        ll = Image.new("RGBA", (iw+12, ih+8), (0,0,0,0))
        ImageDraw.Draw(ll).ellipse((0, yt, iw+12, ih+16), fill=LID_FUR, outline=LID_LASH, width=2)
        inner.alpha_composite(ll, (-6, 0))
    clip = Image.new("L", (iw, ih), 0)
    ImageDraw.Draw(clip).ellipse((0,0,iw-1,ih-1), fill=255)
    inner.putalpha(Image.composite(inner.getchannel("A"), Image.new("L",(iw,ih),0), clip))
    out.alpha_composite(inner, (int(round(3*S)), int(round(3*S))))
    out.alpha_composite(_C["eyeRim"].resize((w,h), Image.BILINEAR), (0,0))
    return out.rotate(-cfg["rot"], Image.BILINEAR)

def ease_io_sin(t): return 0.5 - 0.5*math.cos(math.pi*t)
def ease_out_cubic(t): return 1 - (1-t)**3
def ease_in_cubic(t): return t**3
def ease_out_quad(t): return 1 - (1-t)**2
def ease_in_quad(t): return t*t
def kf(t_ms, keys):
    dur = keys[-1][0]; t = t_ms % dur
    for i in range(len(keys)-1):
        t0,v0,_ = keys[i]; t1,v1,ef = keys[i+1]
        if t0 <= t <= t1:
            u = 0.0 if t1==t0 else (t-t0)/(t1-t0)
            return v0 + (v1-v0)*(ef(u) if ef else u)
    return keys[0][1]

def render(emo, t_ms):
    breath = 0.5 - 0.5*math.cos(2*math.pi*t_ms/2400)
    blink = kf(t_ms, [(0,0,None),(2000,0,None),(2075,1,ease_in_quad),(2105,1,None),(2230,0,ease_out_cubic),(4800,0,None)])
    p = dict(breath=breath, blink=blink)
    if emo == "neutral":
        p.update(
            torsoDeg=1.2*math.sin(2*math.pi*t_ms/2400),
            headDeg=2.3*math.sin(2*math.pi*(t_ms-80)/2400),
            headNodY=-2.0*breath,
            armRDeg=10.5*math.sin(2*math.pi*t_ms/960)+2.0,
            pawRDeg=13.0*math.sin(2*math.pi*(t_ms-135)/960),
            armLDeg=-2.0*breath, pawLDeg=-3.0*breath,
            pupilX=kf(t_ms, [(0,0,None),(900,0,None),(1050,3.2,ease_out_quad),(2000,3.2,None),(2160,-2.8,ease_out_quad),(3200,-2.8,None),(3360,0,ease_out_quad),(4800,0,None)]),
            earLDeg=kf(t_ms, [(0,0,None),(2800,0,None),(2910,5.2,ease_out_quad),(3030,-1.8,ease_io_sin),(3240,0,ease_out_cubic),(4800,0,None)]),
            noseWiggle=kf(t_ms, [(0,0,None),(1500,0,None),(1600,-1.5,ease_out_quad),(1760,0,ease_out_cubic),(4800,0,None)]),
        )
    elif emo == "happy":
        tt = t_ms % 1600
        jy = kf(tt, [(0,0,None),(140,7.5,ease_in_quad),(430,-30,ease_out_cubic),(680,0,ease_in_cubic),(850,-7.5,ease_out_quad),(1010,0,ease_in_quad),(1600,0,None)])
        sx = kf(tt, [(0,1.0,None),(140,1.065,ease_in_quad),(360,0.942,ease_out_quad),(430,0.99,ease_io_sin),(680,1.058,ease_in_quad),(850,0.978,ease_out_quad),(1010,1.0,ease_out_cubic),(1600,1.0,None)])
        ei = kf((tt-85)%1600, [(0,0,None),(140,-5.5,ease_in_quad),(430,9.5,ease_out_quad),(680,-7.5,ease_in_quad),(850,3.0,ease_out_quad),(1100,0,ease_out_cubic),(1600,0,None)])
        p.update(
            postureY=-2, jumpY=jy, squashX=sx, squashY=1.0/sx,
            torsoDeg=2.8*math.sin(2*math.pi*t_ms/1600), headDeg=5.2*math.sin(2*math.pi*(t_ms-60)/1600),
            earLDeg=7.5+ei, earRDeg=-7.5-ei,
            armRDeg=12+8.5*math.sin(2*math.pi*t_ms/800), pawRDeg=11*math.sin(2*math.pi*(t_ms-95)/800),
            armLDeg=-17-6.0*math.sin(2*math.pi*t_ms/800), pawLDeg=-7*math.sin(2*math.pi*(t_ms-105)/800),
            pupilY=-2.0, pupilScale=1.07, catch2=0.95, lowerLid=0.24, happyEyeArc=1.0 if (210<=tt<=640) else 0.0,
            browLDy=-10, browRDy=-10, browLDeg=-5.5, browRDeg=5.5, blush=0.42, faceY=-3.0,
            fx1Y=-8*math.sin(2*math.pi*t_ms/1600), fx1A=0.55+0.45*max(0,math.sin(2*math.pi*t_ms/1600)),
            fx2Y=-7*math.sin(2*math.pi*(t_ms+750)/1600), fx2A=0.55+0.45*max(0,math.sin(2*math.pi*(t_ms+750)/1600)),
        )
    elif emo == "thinking":
        p.update(
            postureY=1.5, torsoDeg=1.1+0.6*math.sin(2*math.pi*t_ms/2400),
            headDeg=6.4+1.5*math.sin(2*math.pi*t_ms/2400), headNodY=1.5*math.sin(2*math.pi*t_ms/1600),
            earLDeg=6.5, earRDeg=10.0,
            armThinkDeg=kf(t_ms, [(0,0,None),(900,0,None),(1080,2.8,ease_out_quad),(1240,-0.5,ease_in_quad),(1400,2.5,ease_out_quad),(1650,0,ease_out_cubic),(3200,-0.8,ease_io_sin),(4800,0,ease_io_sin)]),
            armThinkY=kf(t_ms, [(0,0,None),(900,0,None),(1080,-3.0,ease_out_quad),(1240,0.5,ease_in_quad),(1400,-2.5,ease_out_quad),(1650,0,ease_out_cubic),(4800,0,None)]),
            armLDeg=2.0, pawLDeg=1.5,
            pupilX=kf(t_ms, [(0,-6.2,None),(1400,-6.2,None),(1580,5.0,ease_out_quad),(2900,5.0,None),(3080,-3.8,ease_out_quad),(4600,-3.8,None),(4800,-6.2,ease_out_quad)]),
            pupilY=kf(t_ms, [(0,-6.4,None),(1580,-5.4,ease_io_sin),(3080,-7.0,ease_io_sin),(4800,-6.4,ease_io_sin)]),
            pupilScale=0.97, upperLidL=0.04, upperLidR=0.22, upperLidRRot=-5, lowerLid=0.14,
            browLDy=-10.4-1.6*math.sin(2*math.pi*t_ms/2400), browRDy=6, browRDx=-2, browLDeg=-7.5, browRDeg=-10.5,
            faceX=3.0, faceY=-2.2, fx1Y=-8*(0.5-0.5*math.cos(2*math.pi*t_ms/2400)),
        )
    elif emo == "sad":
        cy = 0.5-0.5*math.cos(2*math.pi*t_ms/2400)
        p.update(
            postureY=2.5+4.8*cy, torsoDeg=-1.2-0.8*cy,
            headDeg=-6.2-1.4*math.sin(2*math.pi*(t_ms-90)/2400), headNodY=2.0+2.8*cy,
            earLDeg=-13.5-2.2*cy, earRDeg=13.5+2.2*cy,
            armRDownDeg=-4.8-1.8*cy, pawRDownDeg=-1.5, armLDeg=4.8+1.8*cy, pawLDeg=1.5,
            pupilX=1.4*math.sin(2*math.pi*t_ms/4800), pupilY=3.2+2.0*math.sin(2*math.pi*t_ms/2400),
            pupilScale=1.06, catch2=0.94, tear=0.92,
            upperLidL=0.22, upperLidR=0.22, upperLidLRot=-12, upperLidRRot=12,
            browLDx=3.6, browRDx=-3.6, browLDy=-4, browRDy=-4, browLDeg=-16, browRDeg=16,
            blush=0.18, faceX=-3.0, faceY=4.4,
        )
    elif emo == "strict":
        p.update(
            postureY=-4.2, squashX=0.985, squashY=1.015,
            headDeg=kf(t_ms, [(0,-3.4,None),(1600,-3.4,None),(1820,-1.8,ease_out_quad),(2120,-3.6,ease_out_cubic),(4800,-3.4,None)]),
            headNodY=kf(t_ms, [(0,0,None),(1600,0,None),(1800,4.0,ease_out_quad),(2060,-0.8,ease_out_cubic),(2240,2.8,ease_out_quad),(2550,0,ease_out_cubic),(4800,0,None)]),
            earLDeg=5.5, earRDeg=-5.5,
            armStrictDeg=kf(t_ms, [(0,0,None),(1500,0,None),(1700,4.4,ease_out_quad),(1900,-1.5,ease_in_quad),(2100,2.8,ease_out_quad),(2420,0,ease_out_cubic),(4800,0,None)]),
            armLDeg=-1.5,
            pupilX=kf(t_ms, [(0,-1.2,None),(2400,-1.2,None),(2580,0.8,ease_out_quad),(4000,0.8,None),(4180,-1.2,ease_out_quad),(4800,-1.2,None)]),
            pupilY=0.8, pupilScale=0.94, catch2=0.15,
            upperLidL=0.30, upperLidR=0.30, upperLidLRot=8.5, upperLidRRot=-8.5, lowerLid=0.08,
            browLDx=5.5, browRDx=-5.5, browLDy=10.5, browRDy=10.5, browLDeg=15.5, browRDeg=-15.5,
            faceY=2.0, fx1Y=3.5*math.sin(2*math.pi*t_ms/2400),
        )

    ub = Image.new("RGBA", (RIG_W, RIG_H), (0,0,0,0))
    la = Image.new("RGBA", (RIG_W, RIG_H), (0,0,0,0))
    v = PARTS["pawLeft"]; rot_paste(la, _C["pawLeft"], (v[0],v[1]), (v[4],v[5]), p.get("pawLDeg",0))
    v = PARTS["sleeveLeft"]; la.alpha_composite(_C["sleeveLeft"], (int(round(v[0]*S)), int(round(v[1]*S))))
    rot_paste(ub, la, (0,0), JOINTS["shoulderL"], p.get("armLDeg",0))

    if emo in ("neutral","happy"):
        ra = Image.new("RGBA", (RIG_W, RIG_H), (0,0,0,0))
        v = PARTS["pawRight"]; rot_paste(ra, _C["pawRight"], (v[0],v[1]), (v[4],v[5]), p.get("pawRDeg",0))
        v = PARTS["sleeveRight"]; ra.alpha_composite(_C["sleeveRight"], (int(round(v[0]*S)), int(round(v[1]*S))))
        rot_paste(ub, ra, (0,0), JOINTS["shoulderR"], p.get("armRDeg",0))
    elif emo == "sad":
        ra = Image.new("RGBA", (RIG_W, RIG_H), (0,0,0,0))
        v = PARTS["pawRightDown"]; rot_paste(ra, _C["pawRightDown"], (v[0],v[1]), (v[4],v[5]), p.get("pawRDownDeg",0))
        v = PARTS["sleeveRightDown"]; ra.alpha_composite(_C["sleeveRightDown"], (int(round(v[0]*S)), int(round(v[1]*S))))
        rot_paste(ub, ra, (0,0), JOINTS["shoulderRDown"], p.get("armRDownDeg",0))
    elif emo == "thinking":
        v = PARTS["armRightThink"]; rot_paste(ub, _C["armRightThink"], (v[0],v[1]), (v[4],v[5]), p.get("armThinkDeg",0), p.get("armThinkY",0))
    elif emo == "strict":
        v = PARTS["armRightStrict"]; rot_paste(ub, _C["armRightStrict"], (v[0],v[1]), (v[4],v[5]), p.get("armStrictDeg",0))

    torso_key = "torsoWave" if emo in ("neutral", "happy") else "torso"
    v = PARTS[torso_key]; ub.alpha_composite(_C[torso_key], (int(round(v[0]*S)), int(round(v[1]*S))))

    hd = Image.new("RGBA", (RIG_W, RIG_H), (0,0,0,0))
    v = PARTS["earLeft"]; rot_paste(hd, _C["earLeft"], (v[0],v[1]), (v[4],v[5]), p.get("earLDeg",0))
    v = PARTS["earRight"]; rot_paste(hd, _C["earRight"], (v[0],v[1]), (v[4],v[5]), p.get("earRDeg",0))
    v = PARTS["headBase"]; hd.alpha_composite(_C["headBase"], (int(round(v[0]*S)), int(round(v[1]*S))))
    if p.get("blush",0) > 0.01:
        bl = Image.new("RGBA", (RIG_W, RIG_H), (0,0,0,0)); bd = ImageDraw.Draw(bl)
        a = int(255*p["blush"])
        bd.ellipse((256*S,339*S,310*S,367*S), fill=(218,92,74,a))
        bd.ellipse((484*S,351*S,538*S,379*S), fill=(218,92,74,a))
        hd.alpha_composite(bl.filter(ImageFilter.GaussianBlur(2)))
    fdx, fdy = p.get("faceX",0), p.get("faceY",0)
    hd.alpha_composite(draw_eye("left", p.get("pupilX",0), p.get("pupilY",0), p.get("pupilScale",1), blink, p.get("upperLidL",0), p.get("upperLidLRot",0), p.get("lowerLid",0), p.get("happyEyeArc",0), p.get("tear",0), p.get("catch2",0.22)), (int(round((285+fdx)*S)), int(round((260+fdy)*S))))
    hd.alpha_composite(draw_eye("right", p.get("pupilX",0), p.get("pupilY",0), p.get("pupilScale",1), blink, p.get("upperLidR",0), p.get("upperLidRRot",0), p.get("lowerLid",0), p.get("happyEyeArc",0), p.get("tear",0), p.get("catch2",0.22)), (int(round((463+fdx)*S)), int(round((273+fdy)*S))))
    v = PARTS["browLeft"]; rot_paste(hd, _C["browLeft"], (v[0]+fdx+p.get("browLDx",0), v[1]+fdy+p.get("browLDy",0)), (v[4],v[5]), p.get("browLDeg",0))
    v = PARTS["browRight"]; rot_paste(hd, _C["browRight"], (v[0]+fdx+p.get("browRDx",0), v[1]+fdy+p.get("browRDy",0)), (v[4],v[5]), p.get("browRDeg",0))
    mm = {"neutral":"mouthNeutral","happy":"mouthHappy","thinking":"mouthThink","sad":"mouthSad","strict":"mouthStrict"}[emo]
    v = PARTS[mm]; hd.alpha_composite(_C[mm], (int(round((v[0]+fdx*1.4)*S)), int(round((v[1]+fdy*1.4)*S))))
    v = PARTS["nose"]; hd.alpha_composite(_C["nose"], (int(round((v[0]+fdx*1.4)*S)), int(round((v[1]+fdy*1.4+p.get("noseWiggle",0))*S))))
    rot_paste(ub, hd, (0,0), JOINTS["neck"], p.get("headDeg",0), p.get("headNodY",0))
    if emo == "thinking":
        v = PARTS["armThinkHand"]; rot_paste(ub, _C["armThinkHand"], (v[0],v[1]), (v[4],v[5]), p.get("armThinkDeg",0), p.get("armThinkY",0))

    body = Image.new("RGBA", (RIG_W, RIG_H), (0,0,0,0))
    v = PARTS["legs"]; body.alpha_composite(_C["legs"], (int(round(v[0]*S)), int(round(v[1]*S))))
    rot_paste(body, ub, (0,0), JOINTS["hip"], p.get("torsoDeg",0), p.get("postureY",0)-2.6*breath)

    out = Image.new("RGBA", (RIG_W, RIG_H + 34), (247,240,224,255))
    PY = 24
    jy = p.get("jumpY", 0)
    sh_s = max(0.66, min(1.08, 1.0+jy*0.011))
    sw, sh = 348*sh_s*S, 36*sh_s*S
    scx = (400+p.get("torsoDeg",0)*1.4)*S
    sh_i = Image.new("RGBA", (RIG_W, RIG_H + 34), (0,0,0,0))
    ImageDraw.Draw(sh_i).ellipse((scx-sw/2, 914*S+PY-sh/2, scx+sw/2, 914*S+PY+sh/2), fill=(43,29,20,max(14,min(46,int(37+jy*0.65)))))
    out.alpha_composite(sh_i.filter(ImageFilter.GaussianBlur(2)))

    sqx, sqy = p.get("squashX",1.0), p.get("squashY",1.0)
    if abs(sqx-1)>0.002 or abs(sqy-1)>0.002 or abs(jy)>0.1:
        nw, nh = max(1,int(round(RIG_W*sqx))), max(1,int(round(RIG_H*sqy)))
        sb = body.resize((nw,nh), Image.BILINEAR)
        fx0, fy0 = JOINTS["feet"][0]*S, JOINTS["feet"][1]*S
        out.alpha_composite(sb, (int(round(fx0-fx0*sqx)), int(round(fy0-fy0*sqy+jy*S+PY))))
    else:
        out.alpha_composite(body, (0, PY))

    # FX
    if emo == "happy":
        for cx, cy, sz, col, al in [(139, 147+p.get("fx1Y",0), 42, (217,168,73), p.get("fx1A",0.9)), (643, 221+p.get("fx2Y",0), 34, (201,54,43), p.get("fx2A",0.85))]:
            ov = Image.new("RGBA", out.size, (0,0,0,0)); dd = ImageDraw.Draw(ov)
            r, t = sz*S/2, sz*S*0.17; cc = col+(int(255*al),)
            dd.rounded_rectangle((cx*S-t, cy*S+PY-r, cx*S+t, cy*S+PY+r), radius=max(1,t), fill=cc)
            dd.rounded_rectangle((cx*S-r, cy*S+PY-t, cx*S+r, cy*S+PY+t), radius=max(1,t), fill=cc)
            out.alpha_composite(ov)
    elif emo == "thinking":
        dd = ImageDraw.Draw(out); dy = p.get("fx1Y",0)
        dd.ellipse((616*S,(292+dy*0.5)*S+PY,634*S,(310+dy*0.5)*S+PY), fill=(252,248,240,255), outline=(114,152,188,255), width=1)
        dd.ellipse((636*S,(252+dy*0.8)*S+PY,664*S,(280+dy*0.8)*S+PY), fill=(252,248,240,255), outline=(114,152,188,255), width=1)
        dd.ellipse((644*S,(196+dy)*S+PY,686*S,(238+dy)*S+PY), fill=(236,242,247,255), outline=(114,152,188,255), width=2)
        dd.text((665*S,(217+dy)*S+PY), "?", font=FONT_Q, fill=(74,111,145,255), anchor="mm")
    elif emo == "strict":
        dd = ImageDraw.Draw(out); dy = p.get("fx1Y",0)
        dd.ellipse((72*S,(222+dy)*S+PY,126*S,(276+dy)*S+PY), fill=(250,241,220,255), outline=(217,168,73,255), width=2)
        dd.text((99*S,(249+dy)*S+PY), "§", font=FONT_S, fill=(201,54,43,255), anchor="mm")
    return out.resize((190, 286), Image.LANCZOS).convert("RGB")

emos = ["neutral", "happy", "thinking", "sad", "strict"]
titles = ["Приветствие", "Радость", "Раздумье", "Сочувствие", "Юрист (РФ)"]
cols = [(56,128,72), (217,168,73), (74,111,145), (130,108,138), (201,54,43)]
pw, ph = 216, 300
gw, gh = 5*pw, ph+48

raw_frames = []
for fi in range(60):  # 60 frames × 80ms = 4.8s silky smooth loop!
    t = fi * 80
    strip = Image.new("RGB", (gw, gh), (247,240,224))
    sd = ImageDraw.Draw(strip)
    sd.rectangle((0,0,gw,42), fill=(43,29,20))
    for i, (ek, ttl, col) in enumerate(zip(emos, titles, cols)):
        x = i*pw
        sd.rounded_rectangle((x+12,12,x+22,30), radius=4, fill=col)
        sd.text((x+30,12), ttl, font=FONT_B, fill=(252,248,240))
        if i>0: sd.line((x,42,x,gh), fill=(224,211,189), width=2)
        strip.paste(render(ek, t), (x+13, 50))
    raw_frames.append(strip)

# Build rich 256-color palette from jump-peak frame + vibrant swatch bar for Russian flag & pills!
pal_src = Image.new("RGB", (gw, gh + 40), (247,240,224))
pal_src.paste(raw_frames[5], (0, 0))
pd = ImageDraw.Draw(pal_src)
swatches = [(56,128,72), (217,168,73), (74,111,145), (130,108,138), (201,54,43), (0,57,166), (213,43,30), (255,255,255), (218,92,74)]
for idx, col in enumerate(swatches):
    pd.rectangle((idx * 100, gh, (idx + 1) * 100, gh + 40), fill=col)
pal = pal_src.quantize(colors=256, method=Image.MEDIANCUT)
qframes = [f.quantize(palette=pal, dither=Image.NONE) for f in raw_frames]
qframes[0].save(
    os.path.join(ROOT_DIR, "lexbear_all_5_animated.gif"),
    save_all=True, append_images=qframes[1:],
    duration=80, loop=0, optimize=True, disposal=1,
)
print(f"Saved {os.path.join(ROOT_DIR, 'lexbear_all_5_animated.gif')} ({os.path.getsize(os.path.join(ROOT_DIR, 'lexbear_all_5_animated.gif'))/1024:.1f} KB, 60 frames @ 12.5fps)")
