"""연결 방법 페이지 만들기: python3 arduino/jachul_oled/guide/make_guide.py → arduino/jachul_oled/연결방법.html
그림은 전부 SVG로 그림 (우노 핀 위치는 실제 보드 배치대로). OLED 사진은 guide/oled_front.jpg."""
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE.parent / '연결방법.html'

C = {'red': '#e23b3b', 'black': '#222', 'yellow': '#f2c200', 'green': '#22a55a', 'white': '#f4f4f4',
     'blue': '#2d6be4', 'purple': '#8b4fd8', 'orange': '#f08a24', 'gray': '#8a8a8a', 'sky': '#38b6e8'}

# ---- 우노 (USB 왼쪽, 위쪽 디지털 핀, 아래쪽 전원·아날로그) ----
UX, UY, UW, UH = 30, 300, 400, 220
TOP = ['SCL', 'SDA', 'AREF', 'GND', '13', '12', '~11', '~10', '~9', '8', '7', '~6', '~5', '4', '~3', '2', 'TX→1', 'RX←0']
TOPX = [150 + i * 17 for i in range(10)] + [325 + i * 13.5 for i in range(8)]
BOT = ['IOREF', 'RESET', '3.3V', '5V', 'GND', 'GND', 'Vin', 'A0', 'A1', 'A2', 'A3', 'A4', 'A5']
BOTX = [170 + i * 17 for i in range(7)] + [305 + i * 17 for i in range(6)]
PIN_TOP_Y, PIN_BOT_Y = UY + 14, UY + UH - 14


def pin(name):
    """'D13' / '5V' / 'GND'(아래) → (x, y)"""
    if name.startswith('D'):
        n = name[1:]
        i = [t.strip('~').split('→')[-1].split('←')[-1] for t in TOP].index(n)
        return TOPX[i], PIN_TOP_Y
    return BOTX[BOT.index(name)], PIN_BOT_Y


def uno(hl=()):
    s = [f'<rect x="{UX}" y="{UY}" width="{UW}" height="{UH}" rx="14" fill="#1f5fae" stroke="#163f74" stroke-width="3"/>',
         f'<rect x="{UX - 22}" y="{UY + 40}" width="62" height="58" rx="4" fill="#b9bcc2" stroke="#7d8087" stroke-width="2"/>',
         f'<text x="{UX + 9}" y="{UY + 74}" font-size="11" text-anchor="middle" fill="#333">USB</text>',
         f'<rect x="{UX - 16}" y="{UY + 140}" width="50" height="52" rx="4" fill="#222"/>',
         f'<rect x="{UX + 150}" y="{UY + 70}" width="200" height="34" rx="3" fill="#111"/>',
         f'<text x="{UX + 250}" y="{UY + 150}" font-size="30" font-weight="800" fill="#fff" text-anchor="middle" opacity=".9">UNO</text>',
         f'<rect x="{TOPX[0] - 9}" y="{PIN_TOP_Y - 9}" width="{TOPX[9] - TOPX[0] + 18}" height="18" fill="#111" rx="2"/>',
         f'<rect x="{TOPX[10] - 9}" y="{PIN_TOP_Y - 9}" width="{TOPX[17] - TOPX[10] + 18}" height="18" fill="#111" rx="2"/>',
         f'<rect x="{BOTX[0] - 9}" y="{PIN_BOT_Y - 9}" width="{BOTX[6] - BOTX[0] + 18}" height="18" fill="#111" rx="2"/>',
         f'<rect x="{BOTX[7] - 9}" y="{PIN_BOT_Y - 9}" width="{BOTX[12] - BOTX[7] + 18}" height="18" fill="#111" rx="2"/>',
         f'<text x="{(TOPX[0] + TOPX[17]) / 2}" y="{UY + 62}" font-size="10" fill="#cfe0ff" text-anchor="middle">DIGITAL (PWM~)</text>',
         f'<text x="{(BOTX[0] + BOTX[6]) / 2}" y="{UY + UH - 44}" font-size="10" fill="#cfe0ff" text-anchor="middle">POWER</text>',
         f'<text x="{(BOTX[7] + BOTX[12]) / 2}" y="{UY + UH - 44}" font-size="10" fill="#cfe0ff" text-anchor="middle">ANALOG IN</text>']
    for t, x in zip(TOP, TOPX):
        on = t != 'GND' and (t.strip('~').split('→')[-1].split('←')[-1] in hl or t in hl)   # 위쪽 GND는 안 씀 (전원은 아래쪽)
        s.append(f'<circle cx="{x}" cy="{PIN_TOP_Y}" r="{5 if on else 3.5}" fill="{"#ffe14a" if on else "#555"}"/>')
        s.append(f'<text transform="translate({x + 3.5} {PIN_TOP_Y + 14}) rotate(90)" font-size="{10 if on else 8.5}" '
                 f'font-weight="{800 if on else 400}" fill="{"#ffe14a" if on else "#dfe9ff"}">{t}</text>')
    for t, x in zip(BOT, BOTX):
        on = t in hl
        s.append(f'<circle cx="{x}" cy="{PIN_BOT_Y}" r="{5 if on else 3.5}" fill="{"#ffe14a" if on else "#555"}"/>')
        s.append(f'<text transform="translate({x + 3.5} {PIN_BOT_Y - 14}) rotate(-90)" font-size="{10 if on else 8.5}" '
                 f'font-weight="{800 if on else 400}" fill="{"#ffe14a" if on else "#dfe9ff"}">{t}</text>')
    return ''.join(s)


def wire(points, color, label=None):
    d = ' '.join(f'{"M" if i == 0 else "L"}{x},{y}' for i, (x, y) in enumerate(points))
    out = (f'<path d="{d}" fill="none" stroke="#fff" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"/>'
           f'<path d="{d}" fill="none" stroke="{color}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/>')
    if label:
        x, y, txt = label
        out += f'<text x="{x}" y="{y}" font-size="13" font-weight="700" fill="{color}" stroke="#fff" stroke-width="4" paint-order="stroke">{txt}</text>'
    return out


def rails(x0=470, x1=900, y=560):
    return (f'<rect x="{x0}" y="{y - 18}" width="{x1 - x0}" height="40" rx="4" fill="#f3f1ea" stroke="#cfcac0"/>'
            f'<line x1="{x0 + 8}" y1="{y - 8}" x2="{x1 - 8}" y2="{y - 8}" stroke="{C["red"]}" stroke-width="2"/>'
            f'<line x1="{x0 + 8}" y1="{y + 12}" x2="{x1 - 8}" y2="{y + 12}" stroke="{C["blue"]}" stroke-width="2"/>'
            + ''.join(f'<circle cx="{x}" cy="{y - 2}" r="2" fill="#9a958b"/><circle cx="{x}" cy="{y + 6}" r="2" fill="#9a958b"/>' for x in range(x0 + 16, x1 - 8, 14))
            + f'<text x="{x0 - 6}" y="{y + 1}" font-size="15" font-weight="800" fill="{C["red"]}" text-anchor="end">+</text>'
            + f'<text x="{x0 - 6}" y="{y + 16}" font-size="15" font-weight="800" fill="{C["blue"]}" text-anchor="end">−</text>'
            + f'<text x="{x1 - 4}" y="{y - 24}" font-size="11" fill="#777" text-anchor="end">브레드보드 맨 아래 긴 줄 (+ 빨강 / − 파랑)</text>')


RAIL_P, RAIL_N = 552, 572   # + 줄, − 줄 높이


def to_rail(x, y, neg=True):
    return [(x, y), (x, RAIL_N if neg else RAIL_P)]


def power_wires():
    x5, y5 = pin('5V'); xg, yg = pin('GND')
    return (wire([(x5, y5), (x5, 590), (480, 590), (480, RAIL_P)], C['red'], (x5 - 30, 608, '5V → + 줄'))
            + wire([(xg + 17, y5), (xg + 17, 600), (500, 600), (500, RAIL_N)], C['black'], (xg + 22, 616, 'GND → − 줄')))


def svg(body, y0=0):   # y0: 위쪽 빈 곳 잘라내기
    return f'<svg viewBox="0 {y0} 920 {640 - y0}" role="img">{body}</svg>'


# ---- OLED ----
OLED_PINS = ['CS', 'DC', 'RES', 'MOSI', 'CLK', 'VCC', 'GND']   # 화면을 내 쪽으로 봤을 때 왼쪽부터 (사진 그대로)
OPX = [585 + i * 42 for i in range(7)]
OPY = 196


def oled():
    s = [f'<rect x="555" y="20" width="310" height="170" rx="8" fill="#1d4fa8" stroke="#163f74" stroke-width="3"/>',
         f'<rect x="578" y="38" width="264" height="112" rx="3" fill="#0b0b0b"/>',
         f'<text x="710" y="80" font-size="15" fill="#e8e8e8" text-anchor="middle">준비해. 지금.</text>',
         f'<text x="710" y="104" font-size="12" fill="#bbb" text-anchor="middle">12분 뒤 나가</text>',
         f'<text x="710" y="134" font-size="11" fill="#888" text-anchor="middle">(OLED 1.3" SH1106)</text>']
    for t, x in zip(OLED_PINS, OPX):
        s.append(f'<text x="{x}" y="172" font-size="12" font-weight="700" fill="#fff" text-anchor="middle">{t}</text>')
        s.append(f'<rect x="{x - 3}" y="182" width="6" height="22" fill="#d4d4d4"/><rect x="{x - 6}" y="186" width="12" height="8" fill="#f2c200"/>')
    return ''.join(s)


def oled_wiring():
    m = {'CLK': ('D13', C['yellow'], 205), 'MOSI': ('D11', C['green'], 222), 'CS': ('D10', C['purple'], 239),
         'DC': ('D9', C['blue'], 256), 'RES': ('D8', C['white'], 273)}
    out = ''
    for name, (d, col, lane) in m.items():
        x = OPX[OLED_PINS.index(name)]; ux, uy = pin(d)
        stroke = '#bbb' if col == C['white'] else col
        out += wire([(ux, uy), (ux, lane), (x, lane), (x, OPY + 8)], stroke)
    vx, gx = OPX[5], OPX[6]
    out += wire([(vx, OPY + 8), (vx, RAIL_P)], C['red'])
    out += wire([(gx, OPY + 8), (gx, RAIL_N)], C['black'])
    return out


def button():
    x, y = 520, 420
    s = (f'<rect x="{x}" y="{y}" width="44" height="44" rx="4" fill="#333"/><circle cx="{x + 22}" cy="{y + 22}" r="13" fill="#111" stroke="#555" stroke-width="2"/>'
         + ''.join(f'<rect x="{px - 2}" y="{py - 2}" width="4" height="10" fill="#bbb" transform="rotate({r} {px} {py})"/>'
                   for px, py, r in [(x + 4, y - 6, 0), (x + 40, y - 6, 0), (x + 4, y + 44, 0), (x + 40, y + 44, 0)])
         + f'<text x="{x + 22}" y="{y - 14}" font-size="12" text-anchor="middle" fill="#333">버튼</text>')
    return s, (x + 4, y - 6), (x + 40, y + 52)


def buzzer():
    x, y = 640, 440
    s = (f'<circle cx="{x}" cy="{y}" r="24" fill="#1b1b1b"/><circle cx="{x}" cy="{y}" r="5" fill="#444"/>'
         f'<text x="{x}" y="{y - 32}" font-size="12" text-anchor="middle" fill="#333">부저</text>'
         f'<text x="{x - 14}" y="{y + 4}" font-size="12" fill="#fff" text-anchor="middle">+</text>'
         f'<rect x="{x - 9}" y="{y + 22}" width="3" height="26" fill="#bbb"/><rect x="{x + 7}" y="{y + 22}" width="3" height="18" fill="#bbb"/>')
    return s, (x - 8, y + 48), (x + 8, y + 40)


def led(x, y, color, name):
    """LED: 둥근 머리 위, 다리 아래 (긴 다리 = + 왼쪽). 저항은 짧은 다리 쪽."""
    s = (f'<path d="M{x - 11},{y + 22} L{x - 11},{y} A11,11 0 0 1 {x + 11},{y} L{x + 11},{y + 22} Z" fill="{color}" opacity=".9" stroke="#0003"/>'
         f'<rect x="{x - 13}" y="{y + 22}" width="26" height="4" fill="{color}" opacity=".9"/>'
         f'<rect x="{x - 6}" y="{y + 26}" width="3" height="34" fill="#bbb"/><rect x="{x + 4}" y="{y + 26}" width="3" height="24" fill="#bbb"/>'
         f'<text x="{x}" y="{y - 16}" font-size="12" text-anchor="middle" fill="#333">{name}</text>'
         f'<text x="{x - 14}" y="{y + 66}" font-size="10" fill="#666">긴+</text>')
    return s, (x - 5, y + 60), (x + 5, y + 50)


def resistor(x, y0, y1):
    mid = (y0 + y1) / 2
    return (f'<line x1="{x}" y1="{y0}" x2="{x}" y2="{mid - 14}" stroke="#bbb" stroke-width="3"/>'
            f'<rect x="{x - 6}" y="{mid - 14}" width="12" height="28" rx="5" fill="#e9d3a5" stroke="#a88a52"/>'
            f'<rect x="{x - 6}" y="{mid - 8}" width="12" height="3" fill="#c33"/><rect x="{x - 6}" y="{mid - 2}" width="12" height="3" fill="#c33"/><rect x="{x - 6}" y="{mid + 4}" width="12" height="3" fill="#663"/>'
            f'<line x1="{x}" y1="{mid + 14}" x2="{x}" y2="{y1}" stroke="#bbb" stroke-width="3"/>')


def step_power():
    return svg(uno(hl=('5V', 'GND')) + rails() + power_wires(), 280)


def step_oled():
    return svg(uno(hl=('13', '11', '10', '9', '8', '5V', 'GND')) + rails() + power_wires() + oled() + oled_wiring())


def step_button_buzzer():
    b, b_top, b_bot = button(); z, z_plus, z_minus = buzzer()
    x2, y2 = pin('D2'); x4, y4 = pin('D4')
    return svg(uno(hl=('2', '4', '5V', 'GND')) + rails() + power_wires() + b + z
               + wire([(x2, y2), (x2, 250), (b_top[0], 250), b_top], C['orange'], (b_top[0] - 70, 244, 'D2 → 버튼'))
               + wire([b_bot, (b_bot[0], RAIL_N)], C['black'])
               + wire([(x4, y4), (x4, 230), (z_plus[0], 230), (z_plus[0], z_plus[1] + 4)], C['sky'], (z_plus[0] + 8, 224, 'D4 → 부저 +'))
               + wire([(z_minus[0], z_minus[1]), (z_minus[0], RAIL_N)], C['black']), 190)


def step_leds():
    body = uno(hl=('5', '6', '7', '3', '5V', 'GND')) + rails() + power_wires()
    specs = [('D5', '#2fbf5a', '초록 (여유)', 560, 200), ('D6', '#f2c200', '노랑 (준비)', 640, 215),
             ('D7', '#e23b3b', '빨강 (늦음)', 720, 230), ('D3', '#2d6be4', '파랑 (내 열차 곧)', 820, 245)]
    for d, col, name, x, lane in specs:
        s, plus, minus = led(x, 420, col, name)
        ux, uy = pin(d)
        body += s
        body += wire([(ux, uy), (ux, lane), (plus[0], lane), (plus[0], 395)], col)
        body += f'<line x1="{plus[0]}" y1="395" x2="{plus[0]}" y2="{plus[1]}" stroke="{col}" stroke-width="5"/>'
        body += resistor(minus[0], minus[1], RAIL_N - 4)
    return svg(body, 170)



# ---- 내 우노 사진 위에 꽂을 자리 표시 (사진 750x1000, 왼쪽·오른쪽에 글씨 칸 여백) ----
UNO_PIN_Y = {'5V': 557, 'GND': 585, '13': 455, '11': 509, '10': 536, '9': 562, '8': 590,
             '7': 634, '6': 662, '5': 690, '4': 717, '3': 746, '2': 774}
UNO_MARKS = [  # (핀, 글씨, 색, 쪽)
    ('5V', '5V → 브레드보드 + 줄', 'red', 'L'), ('GND', 'GND → 브레드보드 − 줄', 'black', 'L'),
    ('13', 'D13 ← OLED CLK', 'yellow', 'R'), ('11', 'D11 ← OLED MOSI', 'green', 'R'), ('10', 'D10 ← OLED CS', 'purple', 'R'),
    ('9', 'D9 ← OLED DC', 'blue', 'R'), ('8', 'D8 ← OLED RES', 'white', 'R'),
    ('7', 'D7 ← LED 빨강 (선택)', 'red', 'R'), ('6', 'D6 ← LED 노랑 (선택)', 'yellow', 'R'), ('5', 'D5 ← LED 초록 (선택)', 'green', 'R'),
    ('4', 'D4 ← 부저 + (선택)', 'sky', 'R'), ('3', 'D3 ← LED 파랑 (선택)', 'blue', 'R'), ('2', 'D2 ← 버튼', 'orange', 'R'),
]


def uno_photo():
    OX = 300   # 사진 왼쪽 여백 (왼쪽 글씨 칸)
    out = [f'<image href="guide/uno_photo.jpg" x="{OX}" y="0" width="750" height="1000"/>']
    for pinname, label, col, side in UNO_MARKS:
        y = UNO_PIN_Y[pinname]
        c = C[col] if col != 'white' else '#9a9a9a'
        tc = '#111' if col in ('yellow', 'white', 'sky') else '#fff'
        bg = C[col] if col != 'white' else '#eee'
        if side == 'R':
            px_ = OX + 652
            out.append(f'<circle cx="{px_}" cy="{y}" r="9" fill="none" stroke="{c}" stroke-width="4"/>'
                       f'<line x1="{px_ + 9}" y1="{y}" x2="{OX + 765}" y2="{y}" stroke="{c}" stroke-width="4"/>'
                       f'<rect x="{OX + 765}" y="{y - 12}" width="245" height="24" rx="4" fill="{bg}"/>'
                       f'<text x="{OX + 773}" y="{y + 6}" font-size="17" font-weight="800" fill="{tc}">{label}</text>')
        else:
            px_ = OX + 107
            out.append(f'<circle cx="{px_}" cy="{y}" r="9" fill="none" stroke="{c}" stroke-width="4"/>'
                       f'<line x1="{px_ - 9}" y1="{y}" x2="{OX - 10}" y2="{y}" stroke="{c}" stroke-width="4"/>'
                       f'<rect x="{OX - 290}" y="{y - 12}" width="280" height="24" rx="4" fill="{bg}"/>'
                       f'<text x="{OX - 282}" y="{y + 6}" font-size="17" font-weight="800" fill="{tc}">{label}</text>')
    return f'<svg viewBox="0 0 1320 1000" role="img" style="background:#f6f3ec">{"".join(out)}</svg>'


PIN_TABLE = [('GND', 'GND (− 줄)', 'black'), ('VCC', '5V (+ 줄)', 'red'), ('CLK', 'D13', 'yellow'), ('MOSI', 'D11', 'green'),
             ('RES', 'D8', 'white'), ('DC', 'D9', 'blue'), ('CS', 'D10', 'purple')]

rows = ''.join(f'<tr><td><b>{a}</b></td><td>→</td><td><b>{b}</b></td><td><span class="sw" style="background:{C[c]}"></span>{ {"black":"검정","red":"빨강","yellow":"노랑","green":"초록","white":"흰색","blue":"파랑","purple":"보라"}[c] }</td></tr>'
               for a, b, c in PIN_TABLE)

photo_marks = ''.join(
    f'<g><line x1="{x}" y1="470" x2="{x}" y2="{560 + (i % 2) * 26}" stroke="{C[col] if col != "white" else "#bbb"}" stroke-width="3"/>'
    f'<rect x="{x - 34}" y="{560 + (i % 2) * 26}" width="68" height="22" rx="4" fill="{C[col] if col != "white" else "#eee"}"/>'
    f'<text x="{x}" y="{576 + (i % 2) * 26}" font-size="13" font-weight="800" text-anchor="middle" fill="{"#111" if col in ("yellow", "white") else "#fff"}">{to}</text></g>'
    for i, (x, to, col) in enumerate([(283, 'D10', 'purple'), (333, 'D9', 'blue'), (385, 'D8', 'white'), (437, 'D11', 'green'),
                                      (489, 'D13', 'yellow'), (540, '5V', 'red'), (590, 'GND', 'black')]))

html = f'''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>쟈철 OLED 연결</title>
<style>
:root{{--bg:#f4f1ea;--ink:#1d1d1d;--muted:#6b665c;--card:#fff;--line:#1d1d1d;--accent:#d4f56b}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.65 system-ui,-apple-system,"Apple SD Gothic Neo",sans-serif}}
main{{max-width:980px;margin:0 auto;padding:28px max(16px,env(safe-area-inset-left)) 60px}}
h1{{font-size:28px;margin:0 0 4px}} h2{{font-size:21px;margin:0 0 6px}} .sub{{color:var(--muted);margin:0 0 22px}}
section{{background:var(--card);border:3px solid var(--line);box-shadow:5px 5px 0 var(--line);padding:20px;margin:0 0 26px}}
.no{{display:inline-block;background:var(--accent);border:2px solid var(--line);padding:0 9px;margin-right:8px;font-weight:800}}
svg{{width:100%;height:auto;display:block;background:#faf9f5;border:1px solid #ddd;margin:12px 0}}
ol,ul{{padding-left:22px}} li{{margin:4px 0}} code{{background:#eee;padding:1px 5px;border-radius:3px}}
table{{border-collapse:collapse;margin:8px 0}} td{{padding:5px 10px;border-bottom:1px solid #e3ded3}}
.sw{{display:inline-block;width:14px;height:14px;border:1px solid #0004;vertical-align:-2px;margin-right:6px}}
.photo{{position:relative}} .photo img{{width:100%;display:block}} .photo svg{{position:absolute;inset:0;background:none;border:0;margin:0}}
.tip{{background:#fff7d6;border-left:5px solid #f2c200;padding:10px 14px;margin:12px 0}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px}}
.part{{border:2px solid #ddd;padding:10px 12px}} .part b{{display:block}}
</style>
<main>
<h1>쟈철 OLED 잔소리 알리미 — 연결 방법</h1>
<p class="sub">아두이노 우노 + 1.3" SPI OLED (SH1106, 핀 7개). 그림 속 노란 점이 이번 단계에 쓰는 우노 핀이야. 선 색은 추천일 뿐, 어떤 색이든 돼.</p>

<section><h2><span class="no">0</span>준비물</h2>
<div class="grid">
<div class="part"><b>꼭 필요</b>아두이노 우노 + USB 케이블, 브레드보드, OLED, 수-수 점퍼선 약 9개</div>
<div class="part"><b>있으면 좋음</b>버튼 1개 (누르면 웹 알람 창 + 쟈철 깜짝), 부저 1개 (왕창 늦을 때 삑삑)</div>
<div class="part"><b>선택</b>5mm LED 4개(초록·노랑·빨강·파랑) + 220Ω 저항 4개: 멀리서도 상태가 보이는 신호등</div>
<div class="part"><b>이번엔 안 씀</b>온도센서 — 쓰고 싶으면 "추우면 겉옷 챙겨" 잔소리로 붙일 수 있어 (센서 이름 알려줘)</div>
</div>
<p class="tip">선 꽂는 동안은 <b>USB를 뽑아 둬.</b> 다 꽂고 확인한 다음 꽂아.</p></section>

<section><h2><span class="no">★</span>내 우노에서 꽂을 자리 한눈에</h2>
<p>네 우노 사진이야. 동그라미 친 구멍에 점퍼선을 꽂으면 돼. 오른쪽 긴 줄이 <b>디지털 핀</b>(위에서부터 AREF, GND, 13, 12, ~11, ~10, ~9, 8 / 7, ~6, ~5, 4, ~3, 2, 1, 0), 왼쪽이 <b>전원 핀</b>(IOREF, RESET, 3.3V, <b>5V</b>, <b>GND</b>, GND, Vin)이야. <b>12번은 비워 둬.</b> (선택)이라고 적힌 건 안 꽂아도 돼.</p>
{uno_photo()}
</section>

<section><h2><span class="no">1</span>전원 줄 만들기</h2>
<p>우노의 <b>5V</b>를 브레드보드 맨 아래 <b>+ 줄(빨강 선)</b>에, <b>GND</b>를 <b>− 줄(파랑 선)</b>에 이어. 이제 OLED·버튼·부저·LED의 전원은 전부 이 두 줄에서 가져와.</p>
{step_power()}
<ul><li>5V·GND는 우노 <b>아래쪽 POWER</b> 핀 줄에 있어 (3.3V 옆이 5V, 그 옆 두 개가 GND).</li>
<li>브레드보드 + / − 줄은 가로로 쭉 이어져 있어서 아무 구멍에나 꽂으면 돼.</li></ul></section>

<section><h2><span class="no">2</span>OLED 7개 핀 연결</h2>
<p>OLED 화면을 내 쪽으로 보고 핀이 아래로 오게 들면, 왼쪽부터 <b>CS · DC · RES · MOSI · CLK · VCC · GND</b> 순서야 (네 사진 그대로). 핀을 브레드보드 위쪽에 꽂고, 같은 세로줄 구멍에서 점퍼선을 빼서 연결해.</p>
<div class="photo"><img src="guide/oled_front.jpg" alt="내 OLED 핀 사진">
<svg viewBox="0 0 820 620" aria-hidden="true">{photo_marks}</svg></div>
<table>{rows}</table>
{step_oled()}
<p class="tip">D13·D11·D10·D9·D8은 우노 <b>위쪽 디지털 핀 줄 오른쪽</b>에 몰려 있어 (GND 옆 13부터 12, ~11, ~10, ~9, 8). <b>12번은 비워 둬.</b></p></section>

<section><h2><span class="no">3</span>버튼 · 부저 (버튼만 있어도 돼)</h2>
{step_button_buzzer()}
<ul>
<li><b>버튼</b>: 다리 4개 중 <b>대각선으로 마주 보는 두 다리</b>를 써. 한 다리 → <b>D2</b>, 반대 대각선 다리 → <b>− 줄(GND)</b>. 저항 필요 없어 (우노 안 풀업 저항 씀). 브레드보드 가운데 홈을 가로질러 꽂으면 안정적이야.</li>
<li><b>부저</b>: <b>+</b> 표시(또는 긴 다리) → <b>D4</b>, 다른 다리 → <b>− 줄</b>. 왕창 늦어지는 순간·알람 때 삑삑.</li>
</ul></section>

<section><h2><span class="no">4</span>LED 신호등 (선택)</h2>
{step_leds()}
<ul>
<li>LED는 방향이 있어: <b>긴 다리(+)</b>를 우노 핀으로, <b>짧은 다리(−)</b>는 <b>220Ω 저항</b> 거쳐서 <b>− 줄</b>로. 거꾸로 꽂으면 안 켜질 뿐 고장은 안 나.</li>
<li>초록 <b>D5</b> 여유 · 노랑 <b>D6</b> 준비 (나갈 때 깜빡) · 빨강 <b>D7</b> 늦음 (왕창 늦으면 깜빡) · 파랑 <b>D3</b> 내 열차 1분 안에 도착 (깜빡깜빡).</li>
<li>LED가 5색이면 흰색은 남겨 둬도 돼.</li>
</ul></section>

<section><h2><span class="no">5</span>코드 올리기</h2>
<ol>
<li>USB로 우노를 컴퓨터에 꽂아.</li>
<li>Arduino IDE → 파일 → 열기 → <code>arduino/jachul_oled/jachul_oled.ino</code>. 같은 폴더의 <code>glyphs.h</code> 탭도 같이 열리면 정상 (폴더째로 두기). <b>라이브러리 설치는 필요 없어.</b></li>
<li>위쪽 보드 고르는 칸에서 <b>Arduino Uno</b> + 포트 <code>/dev/cu.usbmodem…</code> 선택.</li>
<li>→ (업로드) 버튼. "업로드 완료" 후 OLED에 쟈철 얼굴과 <b>연결 기다리는 중</b>이 뜨면 배선 성공.</li>
<li><b>시리얼 모니터 창은 닫아.</b> 열려 있으면 웹이 보드에 못 붙어.</li>
</ol></section>

<section><h2><span class="no">6</span>쟈철 웹이랑 연결</h2>
<ol>
<li><b>크롬</b>(또는 엣지)에서 <code>jachul.vercel.app</code> 열기. 사파리는 안 돼.</li>
<li>목표(어디서 타서 어디서 내리는지, 몇 시까지)를 정하고 <b>세팅</b>.</li>
<li>⚙ 설정 → <b>아두이노 연결</b> → 목록에서 <code>usbmodem…</code> 고르고 <b>연결</b>.</li>
<li>1초 안에 OLED가 잔소리 화면으로 바뀌어. 오른쪽 위 쟈철이 말풍선으로 잔소리하고, 말풍선 둘째 줄에 <b>몇 분 뒤 나가야 하는지</b>(지금 나가! / 몇 분 지각) 떠. 그 밑엔 <b>내 열차가 몇 시에 도착하는지</b>("14:50 도착 열차", 실시간 반영). 아래 길에선 내가(옆에 지금 시각) 집에서 열차 쪽으로 달려가.</li>
<li>웹 탭은 켜 둬. 닫으면 15초 뒤 "연결 기다리는 중"으로 돌아가.</li>
</ol></section>

<section><h2><span class="no">?</span>안 될 때</h2>
<ul>
<li><b>OLED가 까맣기만 함</b>: VCC(+)·GND(−)가 바뀌지 않았는지, CS·DC·RES가 10·9·8인지. OLED 뒷면 <code>4W-SPI: R6</code> 자리에 저항이 붙어 있어야 SPI 모드 (네 사진상 붙어 있음).</li>
<li><b>화면이 옆으로 2칸쯤 밀리거나 오른쪽 끝에 지저분한 세로줄</b>: <code>jachul_oled.ino</code>에서 <code>cmd(0x02)</code>를 <code>cmd(0x00)</code>으로 바꿔 다시 업로드.</li>
<li><b>위아래가 뒤집혀 보임</b>: 초기화 줄의 <code>0xA1, 0xC8</code>을 <code>0xA0, 0xC0</code>으로.</li>
<li><b>웹에서 포트가 안 보임</b>: 시리얼 모니터 닫기 → USB 뽑았다 꽂기 → 크롬인지 확인.</li>
<li><b>버튼을 안 눌렀는데 알람이 계속 뜸</b>: 버튼이 같은 쪽 두 다리에 꽂혔을 수 있어. 대각선 다리로 바꿔.</li>
</ul></section>
</main></html>'''

OUT.write_text(html, encoding='utf-8')
print(OUT.name, '만듦')
