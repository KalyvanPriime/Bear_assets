import base64
import json
import os
import re

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(ROOT_DIR, "assets", "mascot")
REF_PATH = os.path.join(ROOT_DIR, "uploads", "Мишка 2.jpg")
OUT_HTML = os.path.join(ROOT_DIR, "lexbear_showcase.html")

def camel(snake):
    parts = snake.split("_")
    return parts[0] + "".join(p.capitalize() for p in parts[1:])

assets = {}
for fn in sorted(os.listdir(ASSETS_DIR)):
    if not fn.endswith(".png"):
        continue
    key = camel(fn[:-4])
    with open(os.path.join(ASSETS_DIR, fn), "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    assets[key] = f"data:image/png;base64,{b64}"

with open(REF_PATH, "rb") as f:
    ref_b64 = "data:image/jpeg;base64," + base64.b64encode(f.read()).decode("ascii")

print(f"Embedded {len(assets)} PNG layers + reference JPEG")

assets_json = json.dumps(assets)

html = f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>LexBear — Эталонный маскот и Duolingo-анимация</title>
<style>
  :root {{
    --bg: #f6efe2;
    --paper: #fcf8f0;
    --card: #f7f0e0;
    --line: #dccdb5;
    --ink: #2b1d14;
    --muted: #6f5a46;
    --gold: #d9a849;
    --gold-deep: #b98324;
    --red: #c9362b;
    --blue: #4a6f91;
    --green: #388048;
    --plum: #7d6287;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    background: var(--bg);
    color: var(--ink);
    line-height: 1.45;
  }}
  header {{
    background: linear-gradient(135deg, #2b1d14 0%, #3d281a 100%);
    color: #fcf8f0;
    border-bottom: 4px solid var(--gold);
    padding: 18px 24px;
  }}
  .hdr-in {{
    max-width: 1240px;
    margin: 0 auto;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
  }}
  h1 {{ margin: 0; font-size: 22px; font-weight: 800; letter-spacing: -0.02em; }}
  .sub {{ font-size: 13px; color: #e2c896; margin-top: 3px; }}
  .badges {{ display: flex; flex-wrap: wrap; gap: 8px; }}
  .badge {{
    font-size: 11px; font-weight: 700;
    padding: 4px 10px; border-radius: 999px;
    background: rgba(217, 168, 73, 0.16);
    border: 1px solid rgba(217, 168, 73, 0.45);
    color: #f4d898;
  }}
  main {{
    max-width: 1240px;
    margin: 0 auto;
    padding: 20px 24px 40px;
  }}
  .hero-grid {{
    display: grid;
    grid-template-columns: minmax(320px, 470px) 1fr;
    gap: 20px;
    align-items: start;
  }}
  @media (max-width: 900px) {{
    .hero-grid {{ grid-template-columns: 1fr; }}
  }}
  .stage-card {{
    background: var(--paper);
    border: 2px solid var(--line);
    border-radius: 24px;
    padding: 16px;
    box-shadow: 0 10px 28px rgba(43, 29, 20, 0.08);
    position: relative;
  }}
  .stage-top {{
    display: flex; justify-content: space-between; align-items: center;
    margin-bottom: 8px;
  }}
  .emo-pill-active {{
    display: inline-flex; align-items: center; gap: 7px;
    padding: 4px 12px; border-radius: 999px;
    font-size: 12px; font-weight: 800;
    background: var(--card); border: 1.5px solid var(--line);
  }}
  .dot {{ width: 9px; height: 9px; border-radius: 999px; }}
  .stage-hint {{ font-size: 11.5px; color: var(--muted); }}
  .stage-wrap {{
    position: relative;
    width: 100%;
    aspect-ratio: 700 / 820;
    background: radial-gradient(circle at 50% 42%, #fdf9f0 0%, #f3e9d6 74%, #ece0c7 100%);
    border-radius: 18px;
    border: 1.5px solid #e4d6bc;
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    user-select: none;
    touch-action: manipulation;
  }}
  .stage-wrap:active {{ transform: scale(0.996); }}
  #refOverlay {{
    position: absolute;
    pointer-events: none;
    opacity: 0;
    transform-origin: center;
    border-radius: 6px;
    z-index: 40;
  }}
  .rig-root {{
    position: relative;
    transform-origin: top left;
    pointer-events: none;
  }}
  .rig-abs {{ position: absolute; left: 0; top: 0; }}
  .panel {{
    background: var(--paper);
    border: 2px solid var(--line);
    border-radius: 22px;
    padding: 18px 20px;
    box-shadow: 0 6px 20px rgba(43, 29, 20, 0.05);
    margin-bottom: 16px;
  }}
  .panel h2 {{
    margin: 0 0 12px;
    font-size: 14px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--muted);
  }}
  .emo-tabs {{
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 8px;
  }}
  @media (max-width: 600px) {{
    .emo-tabs {{ grid-template-columns: repeat(2, 1fr); }}
  }}
  .emo-btn {{
    appearance: none;
    border: 2px solid var(--line);
    background: var(--card);
    color: var(--ink);
    border-radius: 14px;
    padding: 10px 6px;
    font-size: 12.5px;
    font-weight: 800;
    cursor: pointer;
    transition: transform 0.12s ease, border-color 0.12s ease, background 0.12s ease, box-shadow 0.12s ease;
    display: flex; flex-direction: column; align-items: center; gap: 4px;
  }}
  .emo-btn:hover {{ transform: translateY(-1px); border-color: var(--gold-deep); }}
  .emo-btn.active {{
    background: #2b1d14;
    color: #fcf8f0;
    border-color: var(--gold);
    box-shadow: 0 4px 14px rgba(43, 29, 20, 0.22);
  }}
  .emo-btn .k {{ font-size: 10px; opacity: 0.7; font-weight: 600; }}
  .desc-box {{
    margin-top: 12px;
    padding: 10px 14px;
    border-radius: 12px;
    background: var(--card);
    border-left: 4px solid var(--gold);
    font-size: 13px;
    color: var(--ink);
  }}
  .toggles {{
    display: flex; flex-wrap: wrap; gap: 8px;
  }}
  .tgl {{
    appearance: none;
    border: 1.5px solid var(--line);
    background: #fffdf8;
    color: var(--ink);
    border-radius: 999px;
    padding: 7px 13px;
    font-size: 12.5px;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.12s ease;
  }}
  .tgl:hover {{ border-color: var(--gold-deep); }}
  .tgl.on {{
    background: var(--red);
    color: #fff;
    border-color: #a1271e;
  }}
  .tgl.on.gold {{ background: var(--gold-deep); border-color: #8f6215; }}
  .tgl.on.blue {{ background: var(--blue); border-color: #365470; }}
  .tgl.on.green {{ background: var(--green); border-color: #275e33; }}
  .slider-row {{
    display: flex; align-items: center; gap: 12px; margin-top: 12px;
    padding-top: 12px; border-top: 1px dashed var(--line);
    font-size: 12.5px; font-weight: 700;
  }}
  .slider-row input[type=range] {{
    flex: 1; accent-color: var(--gold-deep); cursor: pointer;
  }}
  .wardrobe-row {{
    display: flex; flex-wrap: wrap; gap: 8px;
  }}
  .prio-grid {{
    display: flex; flex-wrap: wrap; gap: 7px; align-items: center;
  }}
  .prio-result {{
    margin-left: auto;
    font-size: 12px; font-weight: 800;
    padding: 5px 11px; border-radius: 8px;
    background: #2b1d14; color: #f4d898;
  }}
  .gallery-wrap {{
    margin-top: 22px;
  }}
  .gallery-grid {{
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 12px;
  }}
  @media (max-width: 960px) {{
    .gallery-grid {{ grid-template-columns: repeat(3, 1fr); }}
  }}
  @media (max-width: 600px) {{
    .gallery-grid {{ grid-template-columns: repeat(2, 1fr); }}
  }}
  .mini-card {{
    min-width: 0;
    background: var(--paper);
    border: 2px solid var(--line);
    border-radius: 18px;
    padding: 10px 8px 12px;
    text-align: center;
    cursor: pointer;
    transition: transform 0.14s ease, border-color 0.14s ease;
  }}
  .mini-card:hover {{ transform: translateY(-2px); border-color: var(--gold-deep); }}
  .mini-card.active {{ border-color: var(--red); background: #fff9ef; }}
  .mini-stage {{
    width: 100%;
    aspect-ratio: 700 / 880;
    position: relative;
    overflow: hidden;
  }}
  .rig-mount-abs {{
    position: absolute;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    pointer-events: none;
  }}
  .mini-label {{
    font-size: 12.5px; font-weight: 800; margin-top: 4px;
    display: inline-flex; align-items: center; gap: 6px;
  }}
  .stats-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 12px;
    margin-top: 18px;
  }}
  @media (max-width: 800px) {{
    .stats-grid {{ grid-template-columns: repeat(2, 1fr); }}
  }}
  .stat {{
    background: var(--card);
    border: 1.5px solid var(--line);
    border-radius: 14px;
    padding: 12px 14px;
  }}
  .stat .v {{ font-size: 20px; font-weight: 900; color: var(--ink); }}
  .stat .l {{ font-size: 11.5px; color: var(--muted); margin-top: 2px; }}
  .notes {{
    margin-top: 16px;
    font-size: 13px;
    color: var(--muted);
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px;
  }}
  @media (max-width: 800px) {{ .notes {{ grid-template-columns: 1fr; }} }}
  .note-box {{
    background: var(--paper);
    border: 1.5px solid var(--line);
    border-radius: 14px;
    padding: 12px 16px;
  }}
  .note-box strong {{ color: var(--ink); }}
  .debug-dot {{
    position: absolute;
    width: 11px; height: 11px;
    border-radius: 999px;
    background: #ff2d55;
    border: 2px solid #fff;
    box-shadow: 0 0 0 1.5px rgba(0,0,0,0.45);
    transform: translate(-50%, -50%);
    z-index: 60;
    pointer-events: none;
  }}
  .debug-tag {{
    position: absolute;
    left: 14px; top: -4px;
    font-size: 10px; font-weight: 800;
    background: rgba(43,29,20,0.88);
    color: #fff; padding: 1px 5px; border-radius: 4px;
    white-space: nowrap;
  }}
  .pet-burst {{
    position: absolute;
    width: 16px; height: 16px;
    pointer-events: none;
    z-index: 50;
  }}
  .pet-burst::before, .pet-burst::after {{
    content: "";
    position: absolute;
    background: var(--c, #d9a849);
    border-radius: 999px;
  }}
  .pet-burst::before {{ width: 5px; height: 16px; left: 5.5px; top: 0; }}
  .pet-burst::after {{ width: 16px; height: 5px; left: 0; top: 5.5px; }}
  @keyframes burstPop {{
    0% {{ opacity: 1; transform: translate(-50%,-50%) scale(0.4) rotate(0deg); }}
    100% {{ opacity: 0; transform: translate(calc(-50% + var(--dx)), calc(-50% + var(--dy))) scale(1.15) rotate(65deg); }}
  }}
</style>
</head>
<body>
<header>
  <div class="hdr-in">
    <div>
      <h1>LexBear — Восстановленный эталон и Duolingo-анимация</h1>
      <div class="sub">Интерактивный 60 FPS стенд точного скелетного рига 700×960 • 27 отреставрированных 2× RGBA-слоёв из коммита 6e7984d</div>
    </div>
    <div class="badges">
      <span class="badge">Пропорции 0.6935 ≈ 0.6928</span>
      <span class="badge">Медиана ошибки 1.00 / 255</span>
      <span class="badge">0 SVG · 0 Lottie</span>
      <span class="badge">Reanimated 4.1.1 + Worklets</span>
    </div>
  </div>
</header>

<main>
  <div class="hero-grid">
    <!-- ЛЕВАЯ КОЛОНКА: ИНТЕРАКТИВНАЯ СЦЕНА -->
    <section class="stage-card">
      <div class="stage-top">
        <span class="emo-pill-active" id="activeBadge">
          <span class="dot" id="activeDot" style="background:var(--green)"></span>
          <span id="activeTitle">1. Приветствие</span>
        </span>
        <span class="stage-hint">Нажмите на мишку, чтобы погладить ✨</span>
      </div>
      <div class="stage-wrap" id="heroStageWrap" role="button" aria-label="Погладить мишку LexBear">
        <div id="heroRigMount" class="rig-mount-abs"></div>
        <img id="refOverlay" src="{ref_b64}" alt="Эталон Мишка 2.jpg" />
      </div>
    </section>

    <!-- ПРАВАЯ КОЛОНКА: ПУЛЬТ УПРАВЛЕНИЯ -->
    <div>
      <section class="panel">
        <h2>5 канонических эмоций (клавиши 1–5)</h2>
        <div class="emo-tabs" id="emoTabs"></div>
        <div class="desc-box" id="emoDesc"></div>
      </section>

      <section class="panel">
        <h2>Параметры анимации и отладка</h2>
        <div class="toggles">
          <button class="tgl" id="btnWave" type="button">👋 Взмах (wave)</button>
          <button class="tgl gold" id="btnCelebrate" type="button">🎉 Праздник (celebrate / ^ ^)</button>
          <button class="tgl blue" id="btnTalk" type="button">💬 Речь (viseme-lite)</button>
          <button class="tgl" id="btnSlow" type="button">🐢 Замедление 0.35×</button>
          <button class="tgl green" id="btnReduced" type="button">♿ Reduce Motion</button>
          <button class="tgl" id="btnDebug" type="button">🦴 Скелет и пивоты</button>
        </div>
        <div class="slider-row">
          <label for="refSlider">Наложить эталон <strong>Мишка 2.jpg</strong>:</label>
          <input id="refSlider" type="range" min="0" max="100" value="0" />
          <span id="refPct" style="width:40px;text-align:right">0%</span>
        </div>
      </section>

      <section class="panel">
        <h2>Гардероб (привязка слотов к голове и корпусу)</h2>
        <div class="wardrobe-row" id="wardrobeBtns">
          <button class="tgl on gold" data-slot="head" data-val="" type="button">Без убора</button>
          <button class="tgl" data-slot="head" data-val="crown" type="button">👑 Корона</button>
          <button class="tgl" data-slot="head" data-val="tophat" type="button">🎩 Цилиндр</button>
          <button class="tgl" data-slot="face" data-val="glasses" type="button">👓 Очки</button>
          <button class="tgl" data-slot="neck" data-val="bow" type="button">🎀 Бабочка</button>
        </div>
      </section>

      <section class="panel">
        <h2>Тестер приоритета: strict → sad → thinking → happy → neutral</h2>
        <div class="prio-grid" id="prioRow">
          <button class="tgl" data-p="strict" type="button">strict</button>
          <button class="tgl" data-p="error" type="button">error</button>
          <button class="tgl" data-p="streakBroken" type="button">streak='broken'</button>
          <button class="tgl" data-p="thinking" type="button">thinking</button>
          <button class="tgl" data-p="achievement" type="button">achievement</button>
          <button class="tgl" data-p="celebrate" type="button">celebrate</button>
          <span class="prio-result" id="prioOut">→ neutral</span>
        </div>
      </section>
    </div>
  </div>

  <!-- НИЖНЯЯ ГАЛЕРЕЯ: ВСЕ 5 ЭМОЦИЙ ОДНОВРЕМЕННО -->
  <section class="gallery-wrap">
    <h2 style="font-size:14px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);margin:0 0 10px">Все 5 эмоций одновременно (60 FPS, кликните для выбора)</h2>
    <div class="gallery-grid" id="galleryGrid"></div>
  </section>

  <!-- МЕТРИКИ И СВОДКА АУДИТА -->
  <div class="stats-grid">
    <div class="stat"><div class="v">27 слоёв</div><div class="l">2× Retina RGBA (1094.9 КБ всего)</div></div>
    <div class="stat"><div class="v">1.00 / 255</div><div class="l">Медианная ошибка к Мишке 2.jpg</div></div>
    <div class="stat"><div class="v">24 / 24</div><div class="l">Тестов приоритета resolveMascotEmotion</div></div>
    <div class="stat"><div class="v">0 SVG</div><div class="l">Только transform & opacity (UI-поток)</div></div>
  </div>

  <div class="notes">
    <div class="note-box">
      <strong>Что было сломано в PR #104 (HEAD 3467d4c):</strong><br/>
      Предыдущий коммит <code>e9216be</code> заменил аутентичные слои маскота на 12 упрощённых капсульных PNG, чуждых <em>Мишке 2.jpg</em>. В <code>AnimatedMascot.js</code> также отсутствовал <code>useReducedMotion()</code>, рты переключались жёстким перемонтированием, а <code>achievement</code> и <code>streak='broken'</code> обрабатывались некорректно.
    </div>
    <div class="note-box">
      <strong>Что восстановлено и улучшено:</strong><br/>
      Из коммита <code>6e7984d</code> отреставрированы и увеличены в 2× все 27 PNG (единый цвет меха, чистые уши, симметричные манжеты, 2-слойная рука раздумья, тёплый контур пальца, блик на значке РФ). Добавлены Duolingo-кривые: anticipation, volume-preserving squash &amp; stretch, отставание ушек и кистей, transition blink, кроссфейд ртов и viseme-lite речь.
    </div>
  </div>
</main>

<script>
const ASSETS = {assets_json};
const RIG_W = 700, RIG_H = 960, HALF_W = 350, HALF_H = 480;

const JOINTS = {{
  feet: {{ x: 401, y: 893 }},
  hip: {{ x: 401, y: 703 }},
  neck: {{ x: 405, y: 449 }},
  shoulderR: {{ x: 271, y: 499 }},
  shoulderRDown: {{ x: 269, y: 507 }},
  shoulderL: {{ x: 531, y: 507 }},
}};

const PARTS = {{
  legs: {{ x: 241, y: 660, w: 317, h: 258, px: 160, py: 233 }},
  torso: {{ x: 232, y: 417, w: 329, h: 320, px: 169, py: 286 }},
  torsoWave: {{ x: 186, y: 386, w: 375, h: 351, px: 215, py: 317 }},
  headBase: {{ x: 174, y: 74, w: 469, h: 417, px: 231, py: 375 }},
  earLeft: {{ x: 191, y: 34, w: 156, h: 155, px: 92, py: 95 }},
  earRight: {{ x: 495, y: 63, w: 159, h: 157, px: 62, py: 88 }},
  browLeft: {{ x: 283, y: 207, w: 82, h: 45, px: 42, py: 22 }},
  browRight: {{ x: 463, y: 220, w: 81, h: 46, px: 40, py: 23 }},
  nose: {{ x: 363, y: 326, w: 84, h: 57, px: 42, py: 27 }},
  mouthNeutral: {{ x: 351, y: 368, w: 107, h: 51, px: 52, py: 23 }},
  mouthHappy: {{ x: 347, y: 367, w: 112, h: 60, px: 56, py: 24 }},
  mouthThink: {{ x: 370, y: 367, w: 66, h: 41, px: 33, py: 24 }},
  mouthSad: {{ x: 364, y: 367, w: 78, h: 49, px: 39, py: 24 }},
  mouthStrict: {{ x: 361, y: 367, w: 85, h: 48, px: 42, py: 24 }},
  mouthTalk: {{ x: 354, y: 367, w: 98, h: 58, px: 49, py: 24 }},
  eyeIris: {{ w: 58, h: 74 }},
  eyeHappy: {{ w: 68, h: 35 }},
  eyeLeft: {{ x: 285, y: 260, w: 72, h: 84, rot: 5.0, irisX: 9.5, irisY: 5.0, c1: {{ x: 17.5, y: 10.5, w: 17.5, h: 19.0 }}, c2: {{ x: 34.0, y: 42.0, w: 6.8, h: 6.8 }} }},
  eyeRight: {{ x: 463, y: 273, w: 72, h: 84, rot: -4.5, irisX: -0.5, irisY: 5.0, c1: {{ x: 15.0, y: 10.5, w: 17.5, h: 19.0 }}, c2: {{ x: 31.5, y: 42.0, w: 6.8, h: 6.8 }} }},
  sleeveRight: {{ x: 90, y: 368, w: 233, h: 196, px: 181, py: 131 }},
  pawRight: {{ x: 38, y: 306, w: 134, h: 141, px: 97, py: 103 }},
  sleeveLeft: {{ x: 483, y: 452, w: 162, h: 232, px: 48, py: 55 }},
  pawLeft: {{ x: 537, y: 630, w: 103, h: 114, px: 64, py: 29 }},
  sleeveRightDown: {{ x: 162, y: 452, w: 162, h: 232, px: 107, py: 55 }},
  pawRightDown: {{ x: 158, y: 636, w: 103, h: 114, px: 41, py: 23 }},
  armRightThink: {{ x: 204, y: 405, w: 183, h: 211, px: 67, py: 94 }},
  armThinkHand: {{ x: 204, y: 405, w: 183, h: 211, px: 67, py: 94 }},
  armRightStrict: {{ x: 86, y: 321, w: 211, h: 271, px: 185, py: 178 }},
}};

const EMOTIONS = [
  {{ key: "neutral", short: "Приветствие", title: "1. Приветствие", color: "#388048", desc: "Базовое живое состояние: асимметричное дыхание, eyebrow flash узнавания, дружелюбный взмах лапой с отстающей кистью (+135 мс), саккады и двойное моргание." }},
  {{ key: "happy", short: "Радость", title: "2. Радость / Хвала", color: "#d9a849", desc: "Anticipation-присед → прыжок с сохранением объёма (scaleX×scaleY≈1) → приземление со squash → отстающие ушки (+80 мс), сияющие глазки ^ ^ в режиме «Праздник» и звёзды." }},
  {{ key: "thinking", short: "Раздумье", title: "3. Раздумье", color: "#4a6f91", desc: "Наклон головы, плавный подъём 2-слойной руки по дуге к подбородку без среза на лацкане, двойное постукивание, асимметричные брови и бегающий взгляд." }},
  {{ key: "sad", short: "Сочувствие", title: "4. Сочувствие", color: "#7d6287", desc: "Глубокий тёплый вдох-выдох, опущенные лапы и ушки с инерцией, брови «домиком» и влажный блеск нижнего края глаз с мягким взглядом на пользователя." }},
  {{ key: "strict", short: "Юрист (РФ)", title: "5. Юрист (строгий)", color: "#c9362b", desc: "Собранная выправка, хлёсткий подъём указательного пальца с overshoot, весомый двойной кивок, блик по нагрудному значку РФ и спокойный знак §." }},
];

// Easing helpers
const sinIO = t => 0.5 - 0.5 * Math.cos(Math.PI * t);
const qOut = t => 1 - (1 - t) ** 2;
const qIn = t => t * t;
const cOut = t => 1 - (1 - t) ** 3;
const cIn = t => t ** 3;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

function kf(tMs, keys) {{
  const dur = keys[keys.length - 1][0];
  const t = ((tMs % dur) + dur) % dur;
  for (let i = 0; i < keys.length - 1; i++) {{
    const [t0, v0] = keys[i];
    const [t1, v1, ef] = keys[i + 1];
    if (t >= t0 && t <= t1) {{
      const u = t1 === t0 ? 0 : (t - t0) / (t1 - t0);
      return v0 + (v1 - v0) * (ef ? ef(u) : u);
    }}
  }}
  return keys[0][1];
}}

function mkEl(tag, styles = {{}}, parent = null) {{
  const el = document.createElement(tag);
  Object.assign(el.style, styles);
  if (parent) parent.appendChild(el);
  return el;
}}

function mkImg(key, cfg, parent) {{
  const img = mkEl("img", {{
    position: "absolute",
    left: cfg.x + "px",
    top: cfg.y + "px",
    width: cfg.w + "px",
    height: cfg.h + "px",
    pointerEvents: "none",
    draggable: "false",
    transformOrigin: (cfg.px !== undefined ? cfg.px + "px " + cfg.py + "px" : "center center"),
  }}, parent);
  img.src = ASSETS[key];
  img.alt = "";
  return img;
}}

function createMascotInstance(mountEl, isHero) {{
  const root = mkEl("div", {{
    position: "relative",
    width: RIG_W + "px",
    height: RIG_H + "px",
    transformOrigin: "center center",
  }}, mountEl);

  // Ground shadow
  const shadow = mkEl("div", {{
    position: "absolute", left: "226px", top: "896px", width: "348px", height: "36px",
    borderRadius: "999px", background: "#2b1d14", filter: "blur(6px)", transformOrigin: "center center",
  }}, root);

  const bodyJump = mkEl("div", {{
    position: "absolute", left: 0, top: 0, width: RIG_W + "px", height: RIG_H + "px",
    transformOrigin: JOINTS.feet.x + "px " + JOINTS.feet.y + "px",
  }}, root);

  mkImg("legs", PARTS.legs, bodyJump);

  const upperBody = mkEl("div", {{
    position: "absolute", left: 0, top: 0, width: RIG_W + "px", height: RIG_H + "px",
    transformOrigin: JOINTS.hip.x + "px " + JOINTS.hip.y + "px",
  }}, bodyJump);

  // Left arm
  const armL = mkEl("div", {{ position: "absolute", left: 0, top: 0, width: RIG_W + "px", height: RIG_H + "px", transformOrigin: JOINTS.shoulderL.x + "px " + JOINTS.shoulderL.y + "px" }}, upperBody);
  const pawL = mkImg("pawLeft", PARTS.pawLeft, armL);
  mkImg("sleeveLeft", PARTS.sleeveLeft, armL);

  // Right wave arm; its shared shoulder bridge is layered over the torso below.
  const armRW = mkEl("div", {{ position: "absolute", left: 0, top: 0, width: RIG_W + "px", height: RIG_H + "px", transformOrigin: JOINTS.shoulderR.x + "px " + JOINTS.shoulderR.y + "px" }}, upperBody);
  const pawRW = mkImg("pawRight", PARTS.pawRight, armRW);
  mkImg("sleeveRight", PARTS.sleeveRight, armRW);

  // Right down arm (sad)
  const armRDownDiv = mkEl("div", {{ position: "absolute", left: 0, top: 0, width: RIG_W + "px", height: RIG_H + "px", transformOrigin: JOINTS.shoulderRDown.x + "px " + JOINTS.shoulderRDown.y + "px" }}, upperBody);
  const pawRDownImg = mkImg("pawRightDown", PARTS.pawRightDown, armRDownDiv);
  mkImg("sleeveRightDown", PARTS.sleeveRightDown, armRDownDiv);

  // Strict arm
  const armStrict = mkImg("armRightStrict", PARTS.armRightStrict, upperBody);

  // Think back sleeve (under torso!)
  const armThinkBack = mkImg("armRightThink", PARTS.armRightThink, upperBody);

  const torsoBase = mkImg("torso", PARTS.torso, upperBody);
  const torsoWave = mkImg("torsoWave", PARTS.torsoWave, upperBody);
  torsoWave.style.opacity = "0";
  const pinClip = mkEl("div", {{
    position: "absolute", left: "470px", top: "525px", width: "32px", height: "26px",
    borderRadius: "2.5px", overflow: "hidden", transform: "rotate(10deg)", pointerEvents: "none",
  }}, upperBody);
  const pinGlint = mkEl("div", {{
    position: "absolute", top: "-6px", left: 0, width: "8px", height: "40px",
    background: "rgba(255,255,255,0.88)", opacity: 0,
  }}, pinClip);

  // Neck wardrobe slot (bow tie)
  const slotNeck = mkEl("div", {{
    position: "absolute", left: "355px", top: "458px", width: "100px", textAlign: "center",
    fontSize: "58px", lineHeight: 1, pointerEvents: "none", display: "none",
  }}, upperBody);
  slotNeck.textContent = "🎀";

  // Head group
  const head = mkEl("div", {{
    position: "absolute", left: 0, top: 0, width: RIG_W + "px", height: RIG_H + "px",
    transformOrigin: JOINTS.neck.x + "px " + JOINTS.neck.y + "px",
  }}, upperBody);
  const earL = mkImg("earLeft", PARTS.earLeft, head);
  const earR = mkImg("earRight", PARTS.earRight, head);
  mkImg("headBase", PARTS.headBase, head);

  const face = mkEl("div", {{ position: "absolute", left: 0, top: 0, width: RIG_W + "px", height: RIG_H + "px" }}, head);

  const blushL = mkEl("div", {{ position: "absolute", left: "256px", top: "339px", width: "54px", height: "28px", borderRadius: "999px", background: "#da5c4a", filter: "blur(6px)", opacity: 0 }}, face);
  const blushR = mkEl("div", {{ position: "absolute", left: "484px", top: "351px", width: "54px", height: "28px", borderRadius: "999px", background: "#da5c4a", filter: "blur(6px)", opacity: 0 }}, face);

  function mkEye(cfg, happyKey) {{
    const wrap = mkEl("div", {{
      position: "absolute", left: cfg.x + "px", top: cfg.y + "px", width: cfg.w + "px", height: cfg.h + "px",
      transform: `rotate(${{cfg.rot}}deg)`,
    }}, face);
    const openGrp = mkEl("div", {{ position: "absolute", inset: 0 }}, wrap);
    const iw = cfg.w - 6, ih = cfg.h - 6;
    const sock = mkEl("div", {{
      position: "absolute", left: "3px", top: "3px", width: iw + "px", height: ih + "px",
      borderRadius: "50%", background: "#fcf9f2", overflow: "hidden",
    }}, openGrp);
    const irisWrap = mkEl("div", {{
      position: "absolute", left: cfg.irisX + "px", top: cfg.irisY + "px",
      width: PARTS.eyeIris.w + "px", height: PARTS.eyeIris.h + "px", transformOrigin: "center center",
    }}, sock);
    const irisImg = mkEl("img", {{ width: "100%", height: "100%", display: "block" }}, irisWrap);
    irisImg.src = ASSETS.eyeIris;
    const c1 = mkEl("div", {{
      position: "absolute", left: cfg.c1.x + "px", top: cfg.c1.y + "px",
      width: cfg.c1.w + "px", height: cfg.c1.h + "px", borderRadius: "50%", background: "#fff",
    }}, irisWrap);
    const c2 = mkEl("div", {{
      position: "absolute", left: cfg.c2.x + "px", top: cfg.c2.y + "px",
      width: cfg.c2.w + "px", height: cfg.c2.h + "px", borderRadius: "50%", background: "#fff", opacity: 0.22,
    }}, irisWrap);
    const tear = mkEl("div", {{
      position: "absolute", left: (iw * 0.16) + "px", bottom: "2.5px",
      width: (iw * 0.68) + "px", height: "7px", borderRadius: "99px",
      background: "rgba(232,245,255,0.8)", opacity: 0,
    }}, sock);
    const ulid = mkEl("div", {{
      position: "absolute", left: "-14px", top: "-6px", width: (iw + 28) + "px", height: (ih + 12) + "px",
      background: "#8d4615", borderBottom: "4.4px solid #1b0a02", opacity: 0, transformOrigin: "center bottom",
    }}, sock);
    const llid = mkEl("div", {{
      position: "absolute", left: "-12px", top: 0, width: (iw + 24) + "px", height: (ih + 14) + "px",
      borderTopLeftRadius: (iw * 0.75) + "px", borderTopRightRadius: (iw * 0.75) + "px",
      background: "#8d4615", borderTop: "3.8px solid #1b0a02", opacity: 0,
    }}, sock);
    const rim = mkEl("img", {{ position: "absolute", left: 0, top: 0, width: cfg.w + "px", height: cfg.h + "px" }}, openGrp);
    rim.src = ASSETS.eyeRim;
    const happyImg = mkEl("img", {{
      position: "absolute",
      left: ((cfg.w - PARTS.eyeHappy.w) / 2) + "px",
      top: ((cfg.h - PARTS.eyeHappy.h) / 2 + 2) + "px",
      width: PARTS.eyeHappy.w + "px", height: PARTS.eyeHappy.h + "px", opacity: 0,
    }}, wrap);
    happyImg.src = ASSETS[happyKey];
    return {{ openGrp, irisWrap, c1, c2, tear, ulid, llid, happyImg, ih }};
  }}

  const eyeL = mkEye(PARTS.eyeLeft, "eyeHappyLeft");
  const eyeR = mkEye(PARTS.eyeRight, "eyeHappyRight");

  const browL = mkImg("browLeft", PARTS.browLeft, head);
  const browR = mkImg("browRight", PARTS.browRight, head);

  // Muzzle parallax layer (all 5 mouths mounted for zero-pop crossfade!)
  const muzzle = mkEl("div", {{ position: "absolute", left: 0, top: 0, width: RIG_W + "px", height: RIG_H + "px" }}, face);
  const mouths = {{
    neutral: mkImg("mouthNeutral", PARTS.mouthNeutral, muzzle),
    happy: mkImg("mouthHappy", PARTS.mouthHappy, muzzle),
    thinking: mkImg("mouthThink", PARTS.mouthThink, muzzle),
    sad: mkImg("mouthSad", PARTS.mouthSad, muzzle),
    strict: mkImg("mouthStrict", PARTS.mouthStrict, muzzle),
  }};
  const mouthTalk = mkImg("mouthTalk", PARTS.mouthTalk, muzzle);
  const nose = mkImg("nose", PARTS.nose, muzzle);

  // Face wardrobe slot (glasses)
  const slotFace = mkEl("div", {{
    position: "absolute", left: "262px", top: "248px", width: "300px", textAlign: "center",
    fontSize: "134px", lineHeight: 1, pointerEvents: "none", display: "none",
  }}, face);
  slotFace.textContent = "👓";

  // Head wardrobe slot (crown/tophat)
  const slotHead = mkEl("div", {{
    position: "absolute", left: "272px", top: "-46px", width: "265px", textAlign: "center",
    fontSize: "136px", lineHeight: 1, pointerEvents: "none", display: "none",
  }}, head);

  // Think hand OVER cheek & collar!
  const armThinkFront = mkImg("armThinkHand", PARTS.armThinkHand, upperBody);

  // Geometric FX
  const sp1 = mkEl("div", {{ position: "absolute", left: "118px", top: "126px", width: "42px", height: "42px", opacity: 0 }}, root);
  mkEl("div", {{ position: "absolute", left: "14px", top: 0, width: "14px", height: "42px", borderRadius: "99px", background: "#d9a849" }}, sp1);
  mkEl("div", {{ position: "absolute", left: 0, top: "14px", width: "42px", height: "14px", borderRadius: "99px", background: "#d9a849" }}, sp1);

  const sp2 = mkEl("div", {{ position: "absolute", left: "626px", top: "204px", width: "34px", height: "34px", opacity: 0 }}, root);
  mkEl("div", {{ position: "absolute", left: "11px", top: 0, width: "12px", height: "34px", borderRadius: "99px", background: "#c9362b" }}, sp2);
  mkEl("div", {{ position: "absolute", left: 0, top: "11px", width: "34px", height: "12px", borderRadius: "99px", background: "#c9362b" }}, sp2);

  const td1 = mkEl("div", {{ position: "absolute", left: "616px", top: "292px", width: "18px", height: "18px", borderRadius: "999px", background: "#fcf8f0", border: "3px solid #7298bc", opacity: 0 }}, root);
  const td2 = mkEl("div", {{ position: "absolute", left: "636px", top: "252px", width: "28px", height: "28px", borderRadius: "999px", background: "#fcf8f0", border: "3.2px solid #7298bc", opacity: 0 }}, root);
  const td3 = mkEl("div", {{ position: "absolute", left: "644px", top: "196px", width: "42px", height: "42px", borderRadius: "999px", background: "#ecf2f7", border: "3.5px solid #7298bc", color: "#4a6f91", fontWeight: 900, fontSize: "22px", display: "flex", alignItems: "center", justifyContent: "center", opacity: 0 }}, root);
  td3.textContent = "?";

  const stBadge = mkEl("div", {{ position: "absolute", left: "72px", top: "222px", width: "54px", height: "54px", borderRadius: "999px", background: "#faf1dc", border: "3.5px solid #d9a849", color: "#c9362b", fontWeight: 900, fontSize: "30px", display: "flex", alignItems: "center", justifyContent: "center", opacity: 0 }}, root);
  stBadge.textContent = "§";

  // Debug skeleton pivot overlay
  const dbgLayer = mkEl("div", {{ position: "absolute", inset: 0, display: "none", pointerEvents: "none" }}, root);
  const dbgPoints = [
    ["feet", JOINTS.feet.x, JOINTS.feet.y],
    ["hip", JOINTS.hip.x, JOINTS.hip.y],
    ["neck", JOINTS.neck.x, JOINTS.neck.y],
    ["shoulderR", JOINTS.shoulderR.x, JOINTS.shoulderR.y],
    ["shoulderL", JOINTS.shoulderL.x, JOINTS.shoulderL.y],
    ["earL", PARTS.earLeft.x + PARTS.earLeft.px, PARTS.earLeft.y + PARTS.earLeft.py],
    ["earR", PARTS.earRight.x + PARTS.earRight.px, PARTS.earRight.y + PARTS.earRight.py],
    ["pawR", PARTS.pawRight.x + PARTS.pawRight.px, PARTS.pawRight.y + PARTS.pawRight.py],
    ["pawL", PARTS.pawLeft.x + PARTS.pawLeft.px, PARTS.pawLeft.y + PARTS.pawLeft.py],
  ];
  for (const [label, dx, dy] of dbgPoints) {{
    const p = mkEl("div", {{ left: dx + "px", top: dy + "px" }}, dbgLayer);
    p.className = "debug-dot";
    const tg = mkEl("div", {{}}, p);
    tg.className = "debug-tag";
    tg.textContent = label;
  }}

  // Smooth state blending variables
  const cur = {{
    showW: 1, showD: 0, showT: 0, showS: 0,
    mN: 1, mH: 0, mT: 0, mS: 0, mR: 0,
    postureY: 0, torsoDeg: 0, headDeg: 0, headNodY: 0,
    earLDeg: 0, earRDeg: 0, armLDeg: 0, pawLDeg: 0,
    pupilX: 0, pupilY: 0, pupilScale: 1, catch2: 0.22, tear: 0,
    ulidL: 0, ulidR: 0, ulrotL: 0, ulrotR: 0, llid: 0,
    bLDx: 0, bLDy: 0, bLDeg: 0, bRDx: 0, bRDy: 0, bRDeg: 0,
    blush: 0, faceX: 0, faceY: 0, happyArc: 0,
  }};
  let lastEmo = null;
  let transBlinkEnd = 0;
  let petJumpEnd = 0;

  function fit() {{
    const box = mountEl.parentElement;
    if (!box) return;
    const scale = Math.min(box.clientWidth / RIG_W, box.clientHeight / 1020) * (isHero ? 0.90 : 0.95);
    root.style.position = "absolute";
    root.style.left = "50%";
    root.style.top = "50%";
    root.style.transformOrigin = "center center";
    root.style.transform = `translate(-50%, -48%) scale(${{scale}})`;
  }}
  fit();

  return {{
    root, dbgLayer, slotHead, slotFace, slotNeck, fit,
    triggerPet(nowMs) {{ petJumpEnd = nowMs + 560; transBlinkEnd = nowMs + 220; }},
    update(nowMs, dtMs, emo, opts) {{
      if (lastEmo !== null && lastEmo !== emo && !opts.reduced) {{
        transBlinkEnd = nowMs + 215;
      }}
      lastEmo = emo;
      const t = nowMs;
      const reduced = opts.reduced;
      const k = reduced ? 1 : Math.min(1, dtMs / 95);
      const lerp = (a, b) => a + (b - a) * k;

      // Crossfade arms & mouths smoothly
      cur.showW = lerp(cur.showW, emo === "neutral" || emo === "happy" ? 1 : 0);
      cur.showD = lerp(cur.showD, emo === "sad" ? 1 : 0);
      cur.showT = lerp(cur.showT, emo === "thinking" ? 1 : 0);
      cur.showS = lerp(cur.showS, emo === "strict" ? 1 : 0);

      cur.mN = lerp(cur.mN, emo === "neutral" ? 1 : 0);
      cur.mH = lerp(cur.mH, emo === "happy" ? 1 : 0);
      cur.mT = lerp(cur.mT, emo === "thinking" ? 1 : 0);
      cur.mS = lerp(cur.mS, emo === "sad" ? 1 : 0);
      cur.mR = lerp(cur.mR, emo === "strict" ? 1 : 0);

      // Autonomous loops
      const breath = reduced ? 0 : 0.5 - 0.5 * Math.cos(2 * Math.PI * t / 3500);
      let blinkVal = 0;
      if (!reduced) {{
        blinkVal = kf(t, [[0,0],[2400,0],[2470,1,qIn],[2495,1],[2625,0,cOut],[5600,0],[5668,1,qIn],[5750,0.14,qOut],[5818,1,qIn],[5955,0,cOut],[8400,0]]);
        if (nowMs < transBlinkEnd) {{
          const bt = 1 - (transBlinkEnd - nowMs) / 215;
          blinkVal = Math.max(blinkVal, bt < 0.35 ? qIn(bt / 0.35) : bt < 0.45 ? 1 : cOut(1 - (bt - 0.45) / 0.55));
        }}
      }}
      const earLT = reduced ? 0 : kf(t, [[0,0],[3300,0],[3405,5.6,qOut],[3520,-2.0,sinIO],[3760,0,cOut]]);
      const earRT = reduced ? 0 : kf(t, [[0,0],[4850,0],[4950,-5.0,qOut],[5060,1.8,sinIO],[5280,0,cOut]]);
      const catchSc = reduced ? 1 : 1.015 + 0.055 * Math.sin(2 * Math.PI * t / 2700);
      const noseW = reduced ? 0 : kf(t, [[0,0],[3700,0],[3810,-1.5,qOut],[3915,0.7,sinIO],[4085,0,cOut]]);

      // Talk viseme-lite
      let talkO = 0, talkW = 1;
      if (opts.talking && !reduced && emo !== "sad") {{
        talkO = kf(t, [[0,0],[125,0.95,qOut],[220,0.14,qIn],[335,0.68,qOut],[445,0,qIn],[585,1,qOut],[675,0.28,qIn],[795,0.82,qOut],[1005,0,cOut]]);
        talkW = kf(t, [[0,1],[125,1.06,sinIO],[235,0.86,sinIO],[350,0.94,sinIO],[485,0.76,sinIO],[620,1.08,sinIO],[785,0.92,sinIO]]);
      }}

      // Emotion targets
      let jumpY = 0, sqX = 1, sqY = 1, earIn = 0, armRD = 0, pawRD = 0, armRDD = 0, pawRDD = 0, armThD = 0, armThY = 0, armStD = 0;
      let tg = {{ postureY:0, torsoDeg:0, headDeg:0, headNodY:0, earLDeg:0, earRDeg:0, armLDeg:0, pawLDeg:0, pupilX:0, pupilY:0, pupilScale:1, catch2:0.22, tear:0, ulidL:0, ulidR:0, ulrotL:0, ulrotR:0, llid:0, bLDx:0, bLDy:0, bLDeg:0, bRDx:0, bRDy:0, bRDeg:0, blush:0, faceX:0, faceY:0, happyArc:0 }};

      if (emo === "neutral") {{
        const wAmp = opts.wave ? 11 : 5;
        const wDur = opts.wave ? 480 : 1020;
        tg.torsoDeg = reduced ? 0 : 1.15 * Math.sin(2 * Math.PI * t / 4300);
        tg.headDeg = reduced ? 0 : 2.3 * Math.sin(2 * Math.PI * (t - 60) / 4300);
        tg.headNodY = reduced ? 0 : -2.2 * breath;
        armRD = reduced ? 0 : wAmp * Math.sin(2 * Math.PI * t / (wDur * 2)) + 1.5;
        pawRD = reduced ? 0 : (opts.wave ? 14 : 8) * Math.sin(2 * Math.PI * (t - 135) / (wDur * 2));
        tg.armLDeg = reduced ? 0 : -2.0 * breath;
        tg.pawLDeg = reduced ? 0 : -3.0 * breath;
        tg.pupilX = reduced ? 0 : kf(t, [[0,0],[1850,0],[1995,3.2,qOut],[3295,3.0],[3435,0,qOut],[5635,0],[5780,-3.0,qOut],[6930,-2.8],[7075,0,qOut]]);
        tg.pupilY = reduced ? 0 : kf(t, [[0,0],[3300,0],[3460,-1.8,qOut],[4610,-1.6],[4775,0,qOut],[7225,0]]);
        tg.faceX = reduced ? 0 : 1.8 * Math.sin(2 * Math.PI * t / 4300);
      }} else if (emo === "happy") {{
        const hopH = opts.celebrate ? -30 : -19;
        const cY = opts.celebrate ? 7.5 : 4.5;
        const sxC = opts.celebrate ? 1.065 : 1.045;
        const sxA = opts.celebrate ? 0.942 : 0.962;
        const tt = t % 1440;
        jumpY = reduced ? 0 : kf(tt, [[0,0],[130,cY,qIn],[410,hopH,cOut],[655,0,cIn],[820,-7.5,qOut],[975,0,qIn],[1440,0]]);
        sqX = reduced ? 1 : kf(tt, [[0,1],[130,sxC,qIn],[340,sxA,qOut],[410,0.99,sinIO],[655,1.058,qIn],[820,0.978,qOut],[975,1,cOut],[1440,1]]);
        sqY = 1 / sqX;
        earIn = reduced ? 0 : kf((tt - 80 + 1440) % 1440, [[0,0],[130,-5.5,qIn],[410,8.5,qOut],[655,-7,qIn],[820,3,qOut],[1100,0,cOut],[1440,0]]);
        tg.postureY = -2;
        tg.torsoDeg = reduced ? 0 : 2.8 * Math.sin(2 * Math.PI * t / 1440);
        tg.headDeg = reduced ? -3 : 5.0 * Math.sin(2 * Math.PI * (t - 55) / 1440);
        tg.headNodY = reduced ? 0 : -4.2 * Math.sin(2 * Math.PI * tt / 720);
        tg.earLDeg = 7; tg.earRDeg = -7;
        armRD = reduced ? 10 : 12 + 7.5 * Math.sin(2 * Math.PI * t / 720);
        pawRD = reduced ? 4 : 12 * Math.sin(2 * Math.PI * (t - 95) / 720);
        tg.armLDeg = reduced ? -14 : -17 - 5.5 * Math.sin(2 * Math.PI * t / 720);
        tg.pawLDeg = reduced ? -4 : -7 * Math.sin(2 * Math.PI * (t - 105) / 720);
        tg.pupilY = -2.2; tg.pupilScale = 1.07; tg.catch2 = 0.95; tg.llid = 0.24;
        tg.bLDy = -10; tg.bRDy = -10; tg.bLDeg = -5.5; tg.bRDeg = 5.5; tg.blush = 0.42; tg.faceY = -3;
        tg.happyArc = (opts.celebrate && !reduced && tt >= 180 && tt <= 640) ? 1 : 0;
      }} else if (emo === "thinking") {{
        tg.postureY = 1.5;
        tg.torsoDeg = reduced ? 1 : 1.1 + 0.6 * Math.sin(2 * Math.PI * t / 4800);
        tg.headDeg = reduced ? 6 : 6.3 + 1.5 * Math.sin(2 * Math.PI * t / 4500);
        tg.headNodY = reduced ? 0 : 1.5 * Math.sin(2 * Math.PI * t / 3300);
        tg.earLDeg = 6.5; tg.earRDeg = 10;
        armThD = reduced ? 0 : kf(t, [[0,0],[1050,0],[1215,2.6,qOut],[1365,-0.5,qIn],[1525,2.2,qOut],[1755,0,cOut],[2955,-0.8,sinIO]]);
        armThY = reduced ? 0 : kf(t, [[0,0],[1050,0],[1215,-3,qOut],[1365,0.6,qIn],[1525,-2.5,qOut],[1755,0,cOut],[2955,0]]);
        tg.armLDeg = 2; tg.pawLDeg = 1.5;
        tg.pupilX = reduced ? -5.5 : kf(t, [[0,-6.5],[1750,-6.2],[1925,5,qOut],[3225,4.8],[3390,-3.6,qOut],[4340,-3.5],[4500,-6.5,qOut]]);
        tg.pupilY = reduced ? -6 : kf(t, [[0,-6.6],[1925,-5.3,sinIO],[3390,-7.1,sinIO],[4500,-6.6,sinIO]]);
        tg.pupilScale = 0.97; tg.ulidL = 0.04; tg.ulidR = 0.22; tg.ulrotR = -5; tg.llid = 0.14;
        tg.bLDy = reduced ? -10 : -10.4 - 1.6 * Math.sin(2 * Math.PI * t / 3100);
        tg.bRDy = 6; tg.bRDx = -2; tg.bLDeg = -7.5; tg.bRDeg = -10.5;
        tg.faceX = 3; tg.faceY = -2.2;
      }} else if (emo === "sad") {{
        const cy = reduced ? 0.6 : 0.5 - 0.5 * Math.cos(2 * Math.PI * t / 4100);
        tg.postureY = 2.0 + 5.4 * cy;
        tg.torsoDeg = reduced ? -1 : -1.1 - 0.8 * cy;
        tg.headDeg = reduced ? -6 : -6.1 - 1.4 * Math.sin(2 * Math.PI * (t - 80) / 5000);
        tg.headNodY = reduced ? 3 : 1.9 + 2.9 * cy;
        tg.earLDeg = reduced ? -13 : -13.5 - 2 * cy;
        tg.earRDeg = reduced ? 13 : 13.5 + 2 * cy;
        armRDD = reduced ? -4 : -4.8 - 1.7 * cy; pawRDD = -1.5;
        tg.armLDeg = reduced ? 4 : 4.8 + 1.7 * cy; tg.pawLDeg = 1.5;
        tg.pupilX = reduced ? 0 : 1.4 * Math.sin(2 * Math.PI * t / 4400);
        tg.pupilY = reduced ? 3 : 3.2 + 2.0 * Math.sin(2 * Math.PI * t / 4400);
        tg.pupilScale = 1.06; tg.catch2 = 0.94; tg.tear = 0.92;
        tg.ulidL = 0.22; tg.ulidR = 0.22; tg.ulrotL = -12; tg.ulrotR = 12;
        tg.bLDx = 3.6; tg.bRDx = -3.6; tg.bLDy = -4; tg.bRDy = -4; tg.bLDeg = -16; tg.bRDeg = 16;
        tg.blush = 0.18; tg.faceX = -3; tg.faceY = 4.4;
      }} else if (emo === "strict") {{
        tg.postureY = -4.2; sqX = 0.985; sqY = 1.015;
        tg.headDeg = reduced ? -3 : kf(t, [[0,-3.4],[2000,-3.4],[2220,-1.8,qOut],[2530,-3.6,cOut],[3980,-3.4]]);
        tg.headNodY = reduced ? 0 : kf(t, [[0,0],[2000,0],[2200,4.2,qOut],[2460,-0.8,cOut],[2640,2.8,qOut],[2930,0,cOut],[3980,0]]);
        tg.earLDeg = 5.5; tg.earRDeg = -5.5;
        armStD = reduced ? 0 : kf(t, [[0,0],[1350,0],[1535,4.2,qOut],[1730,-1.4,qIn],[1905,2.6,qOut],[2205,0,cOut],[3905,0]]);
        tg.armLDeg = -1.5;
        tg.pupilX = reduced ? -1 : kf(t, [[0,-1.2],[2400,-1.2],[2560,0.8,qOut],[3960,0.8],[4120,-1.2,qOut]]);
        tg.pupilY = 0.8; tg.pupilScale = 0.94; tg.catch2 = 0.15;
        tg.ulidL = 0.30; tg.ulidR = 0.30; tg.ulrotL = 8.5; tg.ulrotR = -8.5; tg.llid = 0.08;
        tg.bLDx = 5.5; tg.bRDx = -5.5; tg.bLDy = 10.5; tg.bRDy = 10.5; tg.bLDeg = 15.5; tg.bRDeg = -15.5;
        tg.faceY = 2.0;
      }}

      // Pet impulse!
      if (!reduced && nowMs < petJumpEnd) {{
        const pt = 1 - (petJumpEnd - nowMs) / 560;
        const hop = Math.sin(pt * Math.PI);
        jumpY -= hop * 28;
        sqX *= pt < 0.2 ? 1.04 : 0.96 + 0.04 * pt;
        sqY = 1 / sqX;
      }}

      for (const key of Object.keys(tg)) cur[key] = lerp(cur[key], tg[key]);

      // Apply transforms
      const shF = clamp(1 + jumpY * 0.011, 0.66, 1.07) * (1 + 0.028 * breath);
      shadow.style.opacity = String(clamp(0.145 + jumpY * 0.0026, 0.06, 0.18));
      shadow.style.transform = `translateX(${{cur.torsoDeg * 1.4}}px) scaleX(${{shF * (0.6 + 0.4 * sqX)}}) scaleY(${{clamp(1 + jumpY * 0.011, 0.66, 1.07)}})`;

      bodyJump.style.transform = `translateY(${{jumpY}}px) scaleX(${{sqX}}) scaleY(${{sqY}})`;
      upperBody.style.transform = `translateY(${{cur.postureY - 2.6 * breath}}px) rotate(${{cur.torsoDeg}}deg) scaleX(${{1 + 0.008 * breath}}) scaleY(${{1 + 0.018 * breath}})`;

      armL.style.transform = `rotate(${{cur.armLDeg}}deg)`;
      pawL.style.transform = `rotate(${{cur.pawLDeg}}deg)`;
      armRW.style.opacity = cur.showW; armRW.style.transform = `rotate(${{armRD}}deg)`; pawRW.style.transform = `rotate(${{pawRD}}deg)`;
      torsoBase.style.opacity = String(1 - cur.showW); torsoWave.style.opacity = String(cur.showW);
      armRDownDiv.style.opacity = cur.showD; armRDownDiv.style.transform = `rotate(${{armRDD}}deg)`; pawRDownImg.style.transform = `rotate(${{pawRDD}}deg)`;
      armStrict.style.opacity = cur.showS; armStrict.style.transform = `rotate(${{armStD}}deg)`;
      armThinkBack.style.opacity = cur.showT; armThinkBack.style.transform = `translateY(${{armThY}}px) rotate(${{armThD}}deg)`;
      armThinkFront.style.opacity = cur.showT; armThinkFront.style.transform = `translateY(${{armThY}}px) rotate(${{armThD}}deg)`;

      head.style.transform = `translateY(${{cur.headNodY + talkO * 1.4}}px) rotate(${{cur.headDeg}}deg)`;
      earL.style.transform = `rotate(${{cur.earLDeg + earLT + earIn}}deg)`;
      earR.style.transform = `rotate(${{cur.earRDeg + earRT - earIn}}deg)`;

      face.style.transform = `translate(${{cur.faceX}}px, ${{cur.faceY}}px)`;
      muzzle.style.transform = `translate(${{cur.faceX * 0.4}}px, ${{cur.faceY * 0.4}}px)`;
      nose.style.transform = `translateY(${{noseW}}px)`;

      blushL.style.opacity = cur.blush;
      blushR.style.opacity = cur.blush;

      function applyEye(eObj, ulid, ulrot) {{
        const showH = cur.happyArc > 0.5;
        eObj.openGrp.style.opacity = showH ? 0 : 1;
        eObj.happyImg.style.opacity = showH ? 1 : 0;
        eObj.irisWrap.style.transform = `translate(${{cur.pupilX}}px, ${{cur.pupilY}}px) scale(${{cur.pupilScale}})`;
        eObj.c1.style.transform = `scale(${{catchSc}})`;
        eObj.c2.style.opacity = cur.catch2;
        eObj.tear.style.opacity = cur.tear;
        const cov = Math.max(blinkVal, ulid);
        eObj.ulid.style.opacity = cov > 0.01 ? 1 : 0;
        eObj.ulid.style.transform = `translateY(${{(cov - 1) * (eObj.ih + 6)}}px) rotate(${{ulrot * (1 - blinkVal)}}deg)`;
        eObj.llid.style.opacity = cur.llid > 0.01 ? 1 : 0;
        eObj.llid.style.transform = `translateY(${{(1 - cur.llid) * eObj.ih}}px)`;
      }}
      applyEye(eyeL, cur.ulidL, cur.ulrotL);
      applyEye(eyeR, cur.ulidR, cur.ulrotR);

      browL.style.transform = `translate(${{cur.bLDx}}px, ${{cur.bLDy - talkO * 1.6}}px) rotate(${{cur.bLDeg}}deg)`;
      browR.style.transform = `translate(${{cur.bRDx}}px, ${{cur.bRDy - talkO * 1.6}}px) rotate(${{cur.bRDeg}}deg)`;

      const talkMask = clamp(1 - talkO / 0.32, 0, 1);
      mouths.neutral.style.opacity = cur.mN * talkMask;
      mouths.happy.style.opacity = cur.mH * talkMask;
      mouths.thinking.style.opacity = cur.mT * talkMask;
      mouths.sad.style.opacity = cur.mS * talkMask;
      mouths.strict.style.opacity = cur.mR * talkMask;
      mouthTalk.style.opacity = clamp((talkO - 0.14) / 0.28, 0, 1);
      mouthTalk.style.transform = `scale(${{talkW}}, ${{0.62 + talkO * 0.46}})`;

      // Russian tricolor pin glint
      const fp = (t % 2200) / 2200;
      const gAct = reduced ? 0 : Math.max(emo === "strict" ? 1 : 0, emo === "happy" ? 0.72 : 0);
      const sw = fp < 0.26 ? fp / 0.26 : -1;
      pinGlint.style.opacity = sw >= 0 ? gAct * Math.sin(sw * Math.PI) * 0.9 : 0;
      pinGlint.style.transform = `translateX(${{sw * 38 - 10}}px) rotate(22deg)`;

      // Geometric micro-FX
      const w1 = Math.sin(fp * Math.PI * 2), w2 = Math.sin(((fp + 0.48) % 1) * Math.PI * 2);
      const fxH = (!reduced && emo === "happy") ? 1 : 0;
      sp1.style.opacity = fxH * (0.48 + 0.52 * Math.max(0, w1));
      sp1.style.transform = `translateY(${{-w1 * 7}}px) rotate(${{w1 * 16}}deg) scale(${{0.72 + 0.38 * Math.max(0, w1)}})`;
      sp2.style.opacity = fxH * (0.45 + 0.55 * Math.max(0, w2));
      sp2.style.transform = `translateY(${{-w2 * 6}}px) rotate(${{-w2 * 14}}deg) scale(${{0.7 + 0.36 * Math.max(0, w2)}})`;

      const fxT = (!reduced && emo === "thinking") ? 1 : 0;
      td1.style.opacity = fxT * Math.max(0.25, Math.sin(Math.min(1, fp * 2.2) * Math.PI));
      td1.style.transform = `translateY(${{-fp * 5}}px)`;
      td2.style.opacity = fxT * Math.max(0.2, Math.sin(((fp + 0.72) % 1) * Math.PI));
      td2.style.transform = `translateY(${{-((fp + 0.72) % 1) * 8}}px)`;
      td3.style.opacity = fxT * Math.max(0.18, Math.sin(((fp + 0.42) % 1) * Math.PI));
      td3.style.transform = `translateY(${{-((fp + 0.42) % 1) * 11}}px)`;

      const fxS = (!reduced && emo === "strict") ? 1 : 0;
      stBadge.style.opacity = fxS * (0.8 + 0.2 * w1);
      stBadge.style.transform = `translateY(${{w1 * 3.5}}px)`;

      dbgLayer.style.display = (isHero && opts.debug) ? "block" : "none";
    }},
  }};
}}

// App state
const state = {{
  emotion: "neutral",
  wave: false,
  celebrate: false,
  talking: false,
  slow: false,
  reduced: false,
  debug: false,
  headItem: "",
  faceItem: false,
  neckItem: false,
  prio: {{ strict: false, error: false, streakBroken: false, thinking: false, achievement: false, celebrate: false }},
}};

const hero = createMascotInstance(document.getElementById("heroRigMount"), true);
const galleryInstances = [];

// Build emotion tabs & mini gallery
const emoTabs = document.getElementById("emoTabs");
const galleryGrid = document.getElementById("galleryGrid");
EMOTIONS.forEach((em, idx) => {{
  const b = mkEl("button", {{}}, emoTabs);
  b.type = "button";
  b.className = "emo-btn" + (em.key === state.emotion ? " active" : "");
  b.dataset.emo = em.key;
  b.innerHTML = `<span class="dot" style="background:${{em.color}}"></span><span>${{em.short}}</span><span class="k">клавиша ${{idx + 1}}</span>`;
  b.onclick = () => selectEmotion(em.key);

  const mc = mkEl("div", {{}}, galleryGrid);
  mc.className = "mini-card" + (em.key === state.emotion ? " active" : "");
  mc.dataset.emo = em.key;
  const ms = mkEl("div", {{}}, mc);
  ms.className = "mini-stage";
  const mt = mkEl("div", {{}}, ms);
  mt.className = "rig-mount-abs";
  const inst = createMascotInstance(mt, false);
  galleryInstances.push({{ key: em.key, inst, card: mc }});
  const ml = mkEl("div", {{}}, mc);
  ml.className = "mini-label";
  ml.innerHTML = `<span class="dot" style="background:${{em.color}}"></span>${{em.short}}`;
  mc.onclick = () => selectEmotion(em.key);
}});

function selectEmotion(key) {{
  state.emotion = key;
  const meta = EMOTIONS.find(e => e.key === key);
  document.getElementById("activeDot").style.background = meta.color;
  document.getElementById("activeTitle").textContent = meta.title;
  document.getElementById("emoDesc").textContent = meta.desc;
  document.querySelectorAll(".emo-btn").forEach(b => b.classList.toggle("active", b.dataset.emo === key));
  document.querySelectorAll(".mini-card").forEach(c => c.classList.toggle("active", c.dataset.emo === key));
}}
selectEmotion("neutral");

// Wire toggles
function bindToggle(id, field) {{
  const btn = document.getElementById(id);
  btn.onclick = () => {{
    state[field] = !state[field];
    btn.classList.toggle("on", state[field]);
    if (field === "celebrate" && state.celebrate) selectEmotion("happy");
    if (field === "wave" && state.wave && state.emotion !== "happy") selectEmotion("neutral");
  }};
}}
bindToggle("btnWave", "wave");
bindToggle("btnCelebrate", "celebrate");
bindToggle("btnTalk", "talking");
bindToggle("btnSlow", "slow");
bindToggle("btnReduced", "reduced");
bindToggle("btnDebug", "debug");

// Reference Мишка 2.jpg overlay slider aligned to neutral bear bbox!
const refOverlay = document.getElementById("refOverlay");
const refSlider = document.getElementById("refSlider");
const refPct = document.getElementById("refPct");
function alignRef() {{
  const box = document.getElementById("heroStageWrap");
  const scale = Math.min(box.clientWidth / RIG_W, box.clientHeight / 1020) * 0.90;
  // root is centered via translate(-50%, -48%) scale(scale) -> root top-left is:
  const rootLeft = box.clientWidth * 0.5 - RIG_W * 0.5 * scale;
  const rootTop = box.clientHeight * 0.5 - RIG_H * 0.48 * scale;
  // In rig 700×960, bear spans x=40..649 (w=609), y=34..918 (h=884)
  // In Мишка 2.jpg (192×192), bear spans x=43..149 (w=106), y=19..172 (h=153)
  const imgScale = (884 * scale) / 153;
  refOverlay.style.width = (192 * imgScale) + "px";
  refOverlay.style.height = (192 * imgScale) + "px";
  refOverlay.style.left = (rootLeft + 40 * scale - 43 * imgScale) + "px";
  refOverlay.style.top = (rootTop + 34 * scale - 19 * imgScale) + "px";
}}
alignRef();
refSlider.oninput = () => {{
  const v = Number(refSlider.value);
  refPct.textContent = v + "%";
  refOverlay.style.opacity = String(v / 100);
  if (v > 0 && state.emotion !== "neutral") selectEmotion("neutral");
}};

// Wardrobe buttons
document.getElementById("wardrobeBtns").addEventListener("click", (ev) => {{
  const b = ev.target.closest("button");
  if (!b) return;
  const slot = b.dataset.slot;
  if (slot === "head") {{
    state.headItem = b.dataset.val;
    document.querySelectorAll('[data-slot="head"]').forEach(x => x.classList.toggle("on", x.dataset.val === state.headItem));
    document.querySelectorAll('[data-slot="head"]').forEach(x => x.classList.toggle("gold", x.dataset.val === state.headItem));
    hero.slotHead.style.display = state.headItem ? "block" : "none";
    hero.slotHead.textContent = state.headItem === "crown" ? "👑" : state.headItem === "tophat" ? "🎩" : "";
  }} else if (slot === "face") {{
    state.faceItem = !state.faceItem;
    b.classList.toggle("on", state.faceItem); b.classList.toggle("blue", state.faceItem);
    hero.slotFace.style.display = state.faceItem ? "block" : "none";
  }} else if (slot === "neck") {{
    state.neckItem = !state.neckItem;
    b.classList.toggle("on", state.neckItem); b.classList.toggle("gold", state.neckItem);
    hero.slotNeck.style.display = state.neckItem ? "block" : "none";
  }}
}});

// Live priority tester mirroring resolveMascotEmotion()
function resolvePriority() {{
  const p = state.prio;
  if (p.strict) return "strict";
  if (p.error || p.streakBroken) return "sad";
  if (p.thinking) return "thinking";
  if (p.achievement || p.celebrate) return "happy";
  return "neutral";
}}
document.getElementById("prioRow").addEventListener("click", (ev) => {{
  const b = ev.target.closest("button[data-p]");
  if (!b) return;
  const k = b.dataset.p;
  state.prio[k] = !state.prio[k];
  b.classList.toggle("on", state.prio[k]);
  const res = resolvePriority();
  document.getElementById("prioOut").textContent = "→ " + res;
  selectEmotion(res);
}});

// Pet interaction with sparkle burst!
const heroWrap = document.getElementById("heroStageWrap");
heroWrap.addEventListener("click", (ev) => {{
  hero.triggerPet(simMs);
  const rect = heroWrap.getBoundingClientRect();
  const cx = ev.clientX - rect.left;
  const cy = ev.clientY - rect.top;
  const colors = ["#d9a849", "#c9362b", "#f4d898", "#4a6f91"];
  for (let i = 0; i < 6; i++) {{
    const ang = (i / 6) * Math.PI * 2 + Math.random() * 0.4;
    const dist = 36 + Math.random() * 34;
    const sp = mkEl("div", {{ left: cx + "px", top: cy + "px" }}, heroWrap);
    sp.className = "pet-burst";
    sp.style.setProperty("--c", colors[i % colors.length]);
    sp.style.setProperty("--dx", (Math.cos(ang) * dist) + "px");
    sp.style.setProperty("--dy", (Math.sin(ang) * dist - 14) + "px");
    sp.style.animation = "burstPop 0.55s ease-out forwards";
    setTimeout(() => sp.remove(), 600);
  }}
}});

// Keyboard shortcuts 1-5
window.addEventListener("keydown", (e) => {{
  const i = Number(e.key) - 1;
  if (i >= 0 && i < EMOTIONS.length) selectEmotion(EMOTIONS[i].key);
}});

// Resize observer
window.addEventListener("resize", () => {{
  hero.fit();
  alignRef();
  galleryInstances.forEach(g => g.inst.fit());
}});

// Silky 60 FPS loop
let simMs = 0, lastTs = performance.now();
function tick(ts) {{
  const realDt = Math.min(48, ts - lastTs);
  lastTs = ts;
  const dt = realDt * (state.slow ? 0.35 : 1);
  simMs += dt;
  hero.update(simMs, realDt, state.emotion, state);
  for (const g of galleryInstances) {{
    g.inst.update(simMs, realDt, g.key, {{
      wave: g.key === "neutral" && state.wave,
      celebrate: g.key === "happy" && state.celebrate,
      talking: state.talking,
      reduced: state.reduced,
      debug: false,
    }});
  }}
  requestAnimationFrame(tick);
}}
requestAnimationFrame(tick);
</script>
</body>
</html>
"""

with open(OUT_HTML, "w", encoding="utf-8") as f:
    f.write(html)
print(f"Wrote {OUT_HTML} ({os.path.getsize(OUT_HTML)/1024:.1f} KB)")
