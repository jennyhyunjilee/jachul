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


FACE_OF = {'free': 0, 'soon': 0, 'prep': 1, 'go': 2, 'late': 3, 'doomed': 5}


def scene(mood, leave, slack, train, nowS, walk, frame_b=False, zz=True, variant=0, face=None):
    s = Screen()
    late, doomed = mood == 'late', mood == 'doomed'
    ready = mood in FACE_OF
    s.bmp(0, 2, G[face] if face else G[f'FACE_{FACE_OF.get(mood, 0)}'])
    s.hline(34, 125, 0); s.hline(34, 125, 28); s.vline(32, 2, 26); s.vline(127, 2, 26)
    for p in [(33, 1), (126, 1), (33, 27), (126, 27), (31, 7), (30, 8), (31, 9)]: s.px(*p)
    ph = {'free': 'FREE', 'soon': 'SOON', 'prep': 'PREP', 'go': 'GO', 'late': 'LATE', 'doomed': 'DOOM'}
    b = G[f'M_{ph[mood]}{variant}'] if ready else G['M_NONE' if mood == 'none' else 'M_WAIT']
    s.bmp(34 + (93 - b[0]) // 2, 2, b)
    if not ready:
        s.bmp(55, 31, G['KID_A']); s.hline(0, 127, 49)
        return s
    y2, x2 = 15, 38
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
    x0, y0 = 0, 40
    for i in range(4): s.hline(x0 + 3 - i, x0 + 4 + i, y0 + i)
    s.vline(1, 44, 48); s.vline(6, 44, 48); s.hline(1, 6, 48); s.vline(3, 46, 48); s.vline(4, 46, 48)
    s.vline(119, 34, 48); s.fill(120, 34, 7, 5)
    for x in range(0, 128, 3): s.px(x, 49)
    s.hline(0, 9, 49); s.hline(116, 127, 49)
    if doomed: cx = 10
    elif late or leave <= 0: cx = 98
    else: cx = 10 + 88 * (3600 - min(leave, 3600)) // 3600
    s.bmp(cx, 31, G['KID_B'] if frame_b and not doomed and mood != 'free' else G['KID_A'])
    if doomed and zz: s.bmp(cx + 20, 33, G['L_ZZ'])
    if train != '----':
        x = s.hhmm(0, 52, int(train[:2]), int(train[2:])); s.bmp(x + 3, 52, G['L_TRAIN'])
    s.hhmm(128 - 5 * DIGIT_W, 52, nowS // 3600, nowS // 60 % 60)
    return s


def svg(s, inverse=False, dim=False):
    fg = '#0c0c0c' if inverse else ('#8a8a8a' if dim else '#f2f2f2')
    bg = '#f2f2f2' if inverse else '#0c0c0c'
    rects = ''.join(f'<rect x="{x}" y="{y}" width="1" height="1"/>' for x, y in sorted(s.p))
    return (f'<svg viewBox="-4 -4 136 72" width="408" height="216" shape-rendering="crispEdges">'
            f'<rect x="-4" y="-4" width="136" height="72" fill="{bg}" rx="2"/><g fill="{fg}">{rects}</g></svg>')


STATES = [
    ('여유 (1시간 넘게 남음)', dict(mood='free', leave=5400, slack=40, train='1650', nowS=14 * 3600 + 32 * 60, walk=7), {}),
    ('준비 (12분 뒤 나가)', dict(mood='prep', leave=720, slack=6, train='1450', nowS=14 * 3600 + 30 * 60, walk=7, frame_b=True), {}),
    ('나가 (지금!)', dict(mood='go', leave=-20, slack=2, train='1450', nowS=14 * 3600 + 42 * 60, walk=7, variant=1), {}),
    ('늦음 (화면이 깜빡깜빡: 반전된 순간, 쟈철 비명)', dict(mood='late', leave=-600, slack=-8, train='1458', nowS=14 * 3600 + 52 * 60, walk=7, face='FACE_4'), {'inverse': True}),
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
