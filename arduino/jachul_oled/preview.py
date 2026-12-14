"""OLED 화면 미리보기: jachul_oled.ino의 drawScene()을 그대로 옮겨서 128x64 픽셀을 SVG로 그림.
  python3 arduino/jachul_oled/preview.py   → arduino/jachul_oled/preview.html
(실제 보드 없이 상태별 화면을 확인하는 용도. 글씨·캐릭터는 glyphs.h를 그대로 읽음)"""
import re
from pathlib import Path

HERE = Path(__file__).parent
G = {}
src = (HERE / 'glyphs.h').read_text(encoding='utf-8')
for name, body in re.findall(r'const uint8_t (\w+)\[\] PROGMEM = \{([^}]*)\};', src):
    G[name] = [int(v, 16) for v in body.split(',')]
DIGIT_W = int(re.search(r'#define DIGIT_W (\d+)', src).group(1))
DIGITS = [G[f'D_{i}'] for i in range(10)] + [G['D_COLON']]


class Screen:
    def __init__(self):
        self.p = set()

    def px(self, x, y):
        if 0 <= x < 128 and 0 <= y < 64:
            self.p.add((x, y))

    def hline(self, x0, x1, y):
        for x in range(x0, x1 + 1): self.px(x, y)

    def vline(self, x, y0, y1):
        for y in range(y0, y1 + 1): self.px(x, y)

    def fill(self, x, y, w, h):
        for j in range(y, y + h): self.hline(x, x + w - 1, j)

    def bmp(self, x, y, b):
        w, h = b[0], b[1]; bpr = (w + 7) // 8
        for j in range(h):
            for i in range(w):
                if b[2 + j * bpr + i // 8] & (0x80 >> (i & 7)): self.px(x + i, y + j)
        return w

    def num(self, x, y, n):
        for ch in str(n): x += self.bmp(x, y, DIGITS[int(ch)])
        return x

    def hhmm(self, x, y, h, m):
        for d in (h // 10, h % 10, 10, m // 10, m % 10): x += self.bmp(x, y, DIGITS[d])
        return x


FACE_OF = {'free': 'FACE_0', 'soon': 'FACE_0', 'prep': 'FACE_1', 'go': 'FACE_2', 'late': 'FACE_4', 'doomed': 'FACE_5'}
STATION_X, TRAIN_Y, PATH_Y = 120, 38, 52


def scene(mood, leave, slack, train, nowS, walk, trains=(), mine=-1, frame_b=False, zz=True, variant=0, face=None):
    s = Screen()
    late, doomed = mood == 'late', mood == 'doomed'
    ready = mood in FACE_OF
    s.bmp(0, 0, G[face or FACE_OF.get(mood, 'FACE_0')])
    s.hline(36, 125, 0); s.hline(36, 125, 13); s.vline(34, 2, 11); s.vline(127, 2, 11)
    for p in [(35, 1), (126, 1), (35, 12), (126, 12), (33, 5), (32, 6), (33, 7)]: s.px(*p)
    ph = {'free': 'FREE', 'soon': 'SOON', 'prep': 'PREP', 'go': 'GO', 'late': 'LATE', 'doomed': 'DOOM'}
    b = G[f'M_{ph[mood]}{variant}'] if ready else G['M_NONE' if mood == 'none' else 'M_WAIT']
    s.bmp(35 + (92 - b[0]) // 2, 2, b)
    y2, x2 = 16, 37
    if mood != 'wait': s.hhmm(128 - 5 * DIGIT_W, y2, nowS // 3600, nowS // 60 % 60)
    if not ready:
        s.hline(0, 127, PATH_Y); s.bmp(60, PATH_Y - 11, G['ME_A'])
        return s
    if late or doomed:
        x = s.num(x2, y2, abs(slack)); s.bmp(x + 1, y2, G['L_LATE'])
    elif leave <= 0:
        s.bmp(x2, y2, G['L_GONOW'])
    else:
        m = (leave + 59) // 60
        if m >= 60:
            x = s.num(x2, y2, m // 60); x += s.bmp(x, y2, DIGITS[10]); x += s.bmp(x, y2, DIGITS[m % 60 // 10]); x += s.bmp(x, y2, DIGITS[m % 10]); s.bmp(x + 2, y2, G['L_HLEAVE'])
        else:
            x = s.num(x2, y2, m); s.bmp(x + 1, y2, G['L_LEAVE'])
    s.vline(STATION_X, TRAIN_Y - 12, TRAIN_Y + 14); s.fill(STATION_X + 1, TRAIN_Y - 12, 6, 4)
    s.hline(0, STATION_X - 1, TRAIN_Y)
    lastX, far = 999, False
    for i, eta in enumerate(trains):
        if eta < -20 or (eta > 600 and far): continue
        if eta > 600: far = True
        e = max(0, min(600, eta)); x = STATION_X - 12 - e * (STATION_X - 12) // 600
        if i != mine and lastX - x < 12: continue
        lastX = x
        s.bmp(x, TRAIN_Y - 8, G['TRAIN'])
        if i == mine:
            m = (eta + 59) // 60; soon = eta <= 30
            w = G['L_MINE'][0] if soon else (2 if m >= 10 else 1) * DIGIT_W + G['L_MIN'][0]
            lx = x + 13
            if lx + w > STATION_X - 2: lx = x - w - 2
            lx = max(lx, 0)
            if soon: s.bmp(lx, TRAIN_Y - 10, G['L_MINE'])
            else: xx = s.num(lx, TRAIN_Y - 10, m); s.bmp(xx, TRAIN_Y - 10, G['L_MIN'])
    for x in range(0, STATION_X, 3): s.px(x, PATH_Y)
    hx, hy = 0, PATH_Y - 9
    for i in range(4): s.hline(hx + 3 - i, hx + 4 + i, hy + i)
    s.vline(hx + 1, hy + 4, hy + 8); s.vline(hx + 6, hy + 4, hy + 8); s.hline(hx + 1, hx + 6, hy + 8); s.vline(hx + 3, hy + 6, hy + 8); s.vline(hx + 4, hy + 6, hy + 8)
    if doomed: cx = 10
    elif late or leave <= 0: cx = STATION_X - 10
    else: cx = 10 + (STATION_X - 20) * (3600 - min(leave, 3600)) // 3600
    s.bmp(cx, PATH_Y - 11, G['ME_B'] if frame_b and not doomed and mood != 'free' else G['ME_A'])
    if doomed and zz: s.bmp(cx + 10, PATH_Y - 11, G['L_ZZ'])
    yb = 54
    if train != '----':
        x = s.hhmm(0, yb, int(train[:2]), int(train[2:])); s.bmp(x + 3, yb, G['L_TRAIN'])
    if walk > 0:
        w = G['L_WALK'][0] + 1 + (2 if walk >= 10 else 1) * DIGIT_W + G['L_MIN'][0]
        x = 128 - w; x += s.bmp(x, yb, G['L_WALK']) + 1; x = s.num(x, yb, walk); s.bmp(x, yb, G['L_MIN'])
    return s


def svg(s, inverse=False, dim=False):
    fg = '#0c0c0c' if inverse else ('#8a8a8a' if dim else '#f2f2f2')
    bg = '#f2f2f2' if inverse else '#0c0c0c'
    rects = ''.join(f'<rect x="{x}" y="{y}" width="1" height="1"/>' for x, y in sorted(s.p))
    return (f'<svg viewBox="-4 -4 136 72" width="408" height="216" shape-rendering="crispEdges">'
            f'<rect x="-4" y="-4" width="136" height="72" fill="{bg}" rx="2"/><g fill="{fg}">{rects}</g></svg>')


STATES = [
    ('여유 (1시간 넘게 남음)', dict(mood='free', leave=5400, slack=40, train='1650', nowS=14 * 3600 + 32 * 60, walk=7, trains=(150, 470, 1600), mine=-1), {}),
    ('준비 (12분 뒤 나가, 내 열차는 아직 멀리)', dict(mood='prep', leave=720, slack=6, train='1450', nowS=14 * 3600 + 30 * 60, walk=7, trains=(80, 1200), mine=1, frame_b=True), {}),
    ('나가 (내 열차 4분 뒤 도착)', dict(mood='go', leave=-20, slack=2, train='1446', nowS=14 * 3600 + 42 * 60, walk=7, trains=(240, 620), mine=0, variant=1), {}),
    ('늦음 (화면 깜빡: 반전된 순간)', dict(mood='late', leave=-600, slack=-8, train='1458', nowS=14 * 3600 + 52 * 60, walk=7, trains=(40, 330), mine=1), {'inverse': True}),
    ('왕창 늦음 (어둡게 + 집에서 Zz)', dict(mood='doomed', leave=-3000, slack=-47, train='1530', nowS=15 * 3600 + 32 * 60, walk=7, trains=(120, 540), mine=-1), {'dim': True}),
    ('버튼 누르면 쟈철이 깜짝', dict(mood='free', leave=5400, slack=40, train='1650', nowS=14 * 3600 + 32 * 60, walk=7, trains=(150, 470), face='FACE_4', variant=1), {}),
    ('연결 전', dict(mood='wait', leave=0, slack=0, train='----', nowS=0, walk=0), {}),
]

cards = ''.join(f'<figure>{svg(scene(**a), **o)}<figcaption>{t}</figcaption></figure>' for t, a, o in STATES)
(HERE / 'preview.html').write_text(
    '<!doctype html><meta charset="utf-8"><title>쟈철 OLED 미리보기</title>'
    '<style>body{margin:0;padding:24px;background:#e9e4d8;font:14px system-ui;display:flex;flex-wrap:wrap;gap:20px}'
    'figure{margin:0;padding:14px;background:#1d3d8f;border-radius:6px}figcaption{color:#fff;margin-top:8px}'
    'svg{display:block;max-width:100%;height:auto;image-rendering:pixelated}</style>' + cards, encoding='utf-8')
print('preview.html 만듦')
