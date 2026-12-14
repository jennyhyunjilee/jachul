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
DEST_X, LANE_Y, FACE_X = 115, 62, 96


def bmp2(s, x, y, b):
    w, h = b[0], b[1]; bpr = (w + 7) // 8
    for j in range(h):
        for i in range(w):
            if b[2 + j * bpr + i // 8] & (0x80 >> (i & 7)):
                for dx in (0, 1):
                    for dy in (0, 1): s.px(x + i * 2 + dx, y + j * 2 + dy)
    return w * 2


def num2(s, x, y, n):
    for ch in str(n): x += bmp2(s, x, y, DIGITS[int(ch)])
    return x


def scene(mood, leave, slack, train, nowS, walk, mine_eta=None, frame_b=False, zz=True, variant=0, face=None):
    s = Screen()
    late, doomed = mood == 'late', mood == 'doomed'
    ready = mood in FACE_OF
    s.bmp(FACE_X, 0, G[face or FACE_OF.get(mood, 'FACE_0')])
    s.hline(2, 89, 0); s.hline(2, 89, 13); s.vline(0, 2, 11); s.vline(91, 2, 11)
    for p in [(1, 1), (90, 1), (1, 12), (90, 12), (92, 5), (93, 6), (92, 7)]: s.px(*p)
    ph = {'free': 'FREE', 'soon': 'SOON', 'prep': 'PREP', 'go': 'GO', 'late': 'LATE', 'doomed': 'DOOM'}
    b = G[f'M_{ph[mood]}{variant}'] if ready else G['M_NONE' if mood == 'none' else 'M_WAIT']
    s.bmp(1 + (90 - b[0]) // 2, 2, b)
    if not ready:
        s.hline(0, 127, LANE_Y); s.bmp(40, LANE_Y - 18, G['KID_A'])
        return s
    yb, yl = 17, 27
    if late or doomed:
        x = num2(s, 0, yb, abs(slack)); s.bmp(x + 2, yl, G['L_LATE'])
    elif leave <= 0:
        bmp2(s, 0, yb, G['L_GONOW'])
    else:
        m = (leave + 59) // 60
        if m >= 60:
            x = num2(s, 0, yb, m // 60); x += bmp2(s, x, yb, DIGITS[10]); x += bmp2(s, x, yb, DIGITS[m % 60 // 10]); x += bmp2(s, x, yb, DIGITS[m % 10]); s.bmp(x + 2, yl, G['L_HLEAVE'])
        else:
            x = num2(s, 0, yb, m); s.bmp(x + 2, yl, G['L_LEAVE'])
    s.hline(0, 127, LANE_Y)
    hx, hy = 0, LANE_Y - 9
    for i in range(4): s.hline(hx + 3 - i, hx + 4 + i, hy + i)
    s.vline(hx + 1, hy + 4, hy + 8); s.vline(hx + 6, hy + 4, hy + 8); s.hline(hx + 1, hx + 6, hy + 8); s.vline(hx + 3, hy + 6, hy + 8); s.vline(hx + 4, hy + 6, hy + 8)
    if mine_eta is None and train != '----':
        mine_eta = (int(train[:2]) * 3600 + int(train[2:]) * 60 - nowS)
    if mine_eta is None: mine_eta = -9999
    s.bmp(DEST_X, LANE_Y - 8, G['TRAIN'])
    if mine_eta >= -20:
        m = (mine_eta + 59) // 60; soon = mine_eta <= 30
        nw = ((5 if m // 60 >= 10 else 4) * DIGIT_W) if m >= 60 else (2 if m >= 10 else 1) * DIGIT_W + G['L_MIN'][0]
        w = G['L_ARRIVE'][0] if soon else nw
        lx = min(DEST_X + 5 - w // 2, 127 - w); ly = LANE_Y - 19
        if soon: s.bmp(lx, ly, G['L_ARRIVE'])
        else:
            xx = lx
            if m >= 60: xx = s.num(xx, ly, m // 60); xx += s.bmp(xx, ly, DIGITS[10]); xx += s.bmp(xx, ly, DIGITS[m % 60 // 10]); s.bmp(xx, ly, DIGITS[m % 10])
            else: xx = s.num(xx, ly, m); s.bmp(xx, ly, G['L_MIN'])
    CX_MAX = DEST_X - 18 - 5 * DIGIT_W - 8
    if doomed: cx = 10
    elif late or leave <= 0: cx = CX_MAX
    else: cx = 10 + (CX_MAX - 10) * (3600 - min(leave, 3600)) // 3600
    s.bmp(cx, LANE_Y - 18, G['KID_B'] if frame_b and not doomed and mood != 'free' else G['KID_A'])
    s.hhmm(cx + 20, LANE_Y - 10, nowS // 3600, nowS // 60 % 60)
    if doomed and zz: s.bmp(cx + 20, LANE_Y - 21, G['L_ZZ'])
    return s


def svg(s, inverse=False, dim=False):
    fg = '#0c0c0c' if inverse else ('#8a8a8a' if dim else '#f2f2f2')
    bg = '#f2f2f2' if inverse else '#0c0c0c'
    rects = ''.join(f'<rect x="{x}" y="{y}" width="1" height="1"/>' for x, y in sorted(s.p))
    return (f'<svg viewBox="-4 -4 136 72" width="408" height="216" shape-rendering="crispEdges">'
            f'<rect x="-4" y="-4" width="136" height="72" fill="{bg}" rx="2"/><g fill="{fg}">{rects}</g></svg>')


STATES = [
    ('여유 (1시간 넘게 남음)', dict(mood='free', leave=5400, slack=40, train='1650', nowS=14 * 3600 + 32 * 60, walk=7), {}),
    ('준비 (12분 뒤 나가, 내 열차 20분 뒤)', dict(mood='prep', leave=720, slack=6, train='1450', nowS=14 * 3600 + 30 * 60, walk=7, frame_b=True), {}),
    ('나가 (내 열차 4분 뒤 도착)', dict(mood='go', leave=-20, slack=2, train='1446', nowS=14 * 3600 + 42 * 60, walk=7, variant=1, mine_eta=240), {}),
    ('늦음 (화면 깜빡: 반전된 순간, 내 열차 곧 도착)', dict(mood='late', leave=-600, slack=-8, train='1458', nowS=14 * 3600 + 52 * 60, walk=7, mine_eta=20), {'inverse': True}),
    ('왕창 늦음 (어둡게 + 집에서 Zz)', dict(mood='doomed', leave=-3000, slack=-47, train='1530', nowS=15 * 3600 + 32 * 60, walk=7), {'dim': True}),
    ('버튼 누르면 쟈철이 깜짝', dict(mood='free', leave=5400, slack=40, train='1650', nowS=14 * 3600 + 32 * 60, walk=7, face='FACE_4', variant=1), {}),
    ('연결 전', dict(mood='wait', leave=0, slack=0, train='----', nowS=0, walk=0), {}),
]

cards = ''.join(f'<figure>{svg(scene(**a), **o)}<figcaption>{t}</figcaption></figure>' for t, a, o in STATES)
(HERE / 'preview.html').write_text(
    '<!doctype html><meta charset="utf-8"><title>쟈철 OLED 미리보기</title>'
    '<style>body{margin:0;padding:24px;background:#e9e4d8;font:14px system-ui;display:flex;flex-wrap:wrap;gap:20px}'
    'figure{margin:0;padding:14px;background:#1d3d8f;border-radius:6px}figcaption{color:#fff;margin-top:8px}'
    'svg{display:block;max-width:100%;height:auto;image-rendering:pixelated}</style>' + cards, encoding='utf-8')
print('preview.html 만듦')
