// 쟈철 잔소리 알리미 (아두이노 우노 + 1.3인치 SPI OLED SH1106 128x64)
//
// 쟈철 웹(크롬·엣지)에서 ⚙ 설정 > '아두이노 연결'을 누르고 이 보드 포트를 고르면,
// 웹이 1초마다 지금 상황을 보내주고 OLED가 잔소리를 그린다. 라이브러리 설치 필요 없음 (SPI만 씀).
//
//  ┌──────────────────────────┬──────┐
//  │ 준비해. 지금.             │ 쟈철 │  ← 오른쪽 위 쟈철 열차 캐릭터가 말풍선으로 잔소리 (표정도 바뀜)
//  │ 12분 뒤 나가              │ 얼굴 │     말풍선 둘째 줄: 몇 분 뒤 나가 / 지금 나가! / 몇 분 지각
//  ├──────────────────────────┘      │
//  │ 14:50 도착 열차                  │  ← 내가 탈 열차가 몇 시에 오는지 (실시간 반영)
//  │ ⌂  (나) 14:30 →              ▣  │  ← 집에서 내 열차로 달려가는 나 + 옆에 지금 시각
//  │ ─────────────────────────────── │
//  └──────────────────────────────────┘
//  늦으면 "N분 지각" 글씨가 깜빡, 왕창 늦으면 어둡게 + 캐릭터가 집에서 잠 (Zz)
//
// 배선 (우노 하드웨어 SPI):
//   OLED GND → GND     OLED VCC → 5V
//   OLED CLK → D13     OLED MOSI → D11
//   OLED RES → D8      OLED DC  → D9      OLED CS → D10
//   (선택) 버튼 D2 ↔ GND : 누르면 웹에 알람 창 + 쟈철이 깜짝 놀람
//   (선택) 부저 D4, 흰색 LED 하나 D5 (긴 다리 → D5, 짧은 다리 → 220Ω 저항 → GND)
//          여유: 숨쉬듯 은은하게 · 준비: 켜짐 · 나가: 천천히 깜빡 · 늦음: 빠르게 깜빡 · 왕창 늦음: 꺼짐
//          내 열차 1분 안에 도착: 두 번씩 톡톡 (다른 상태보다 먼저)
//
// 웹 → 아두이노 (한 줄씩, 9600):
//   OLED:<상태>,<나갈 때까지 초>,<여유 분(지각이면 -)>,<열차 HHMM>,<지금 하루 중 초>,<도보 분>,<들어오는 열차들>
//     들어오는 열차들: 역 도착까지 남은 초를 / 로 이음, 내가 탈 열차 뒤엔 * (예: 95/420*/780)
//     상태: free soon prep go late doomed none
//   MOOD:<상태>   ALARM:<상태>   (예전 방식도 그대로 받음)
// 아두이노 → 웹: ALARM (버튼)

#include <SPI.h>
#include "glyphs.h"

const uint8_t PIN_CS = 10, PIN_DC = 9, PIN_RST = 8;
const uint8_t BTN = 2, BUZZ = 4, LED = 5;   // LED는 밝기 조절되는 ~5번

// ---- 받은 상황 ----
char mood[8] = "none";
long leaveBase = 0, nowBase = 0;   // 받은 순간의 값 (초)
int slackMin = 0, walkMin = 0;
char train[5] = "----";
unsigned long gotAt = 0;           // 마지막으로 받은 millis
bool everGot = false;
int etaBase[4]; uint8_t nTrains = 0; int8_t mineIdx = -1;   // 역으로 들어오는 열차 (받은 순간 기준 초)

// ---- SH1106 (SPI) ----
uint8_t buf[128];
uint8_t curPage;

void cmd(uint8_t c) { digitalWrite(PIN_DC, LOW); digitalWrite(PIN_CS, LOW); SPI.transfer(c); digitalWrite(PIN_CS, HIGH); }

void oledInit() {
  pinMode(PIN_CS, OUTPUT); pinMode(PIN_DC, OUTPUT); pinMode(PIN_RST, OUTPUT);
  digitalWrite(PIN_CS, HIGH);
  SPI.begin();
  SPI.beginTransaction(SPISettings(1000000, MSBFIRST, SPI_MODE0));   // 브레드보드 점퍼선이라 느리게 (빠르면 신호가 깨져서 화면이 꺼질 수 있음)
  digitalWrite(PIN_RST, LOW); delay(10); digitalWrite(PIN_RST, HIGH); delay(10);
  const uint8_t init[] = {0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0xAD, 0x8B, 0xA1, 0xC8,
                          0xDA, 0x12, 0x81, 0xCF, 0xD9, 0x22, 0xDB, 0x40, 0x32, 0xA4, 0xA6, 0xAF};
  for (uint8_t c : init) cmd(c);
}
// 선이 살짝 흔들려 OLED가 혼자 꺼져도 다시 켜지게: 깜빡임 없는 명령만 (방향·화면 켜기)
void oledWake() {
  const uint8_t w[] = {0xA1, 0xC8, 0xA4, 0xA6, 0xAF};
  for (uint8_t c : w) cmd(c);
}

// ---- 그리기 (한 페이지 = 8줄씩 그려서 보냄: 우노 메모리 아끼려고) ----
void px(int x, int y) {
  if (x < 0 || x > 127 || y < 0 || y > 63 || (y >> 3) != curPage) return;
  buf[x] |= 1 << (y & 7);
}
void hline(int x0, int x1, int y) { for (int x = x0; x <= x1; x++) px(x, y); }
void vline(int x, int y0, int y1) { for (int y = y0; y <= y1; y++) px(x, y); }
void fillRect(int x, int y, int w, int h) { for (int j = y; j < y + h; j++) hline(x, x + w - 1, j); }

// PROGMEM 비트맵 {w, h, 비트...}. 반환: 폭
int bmp(int x, int y, const uint8_t* b) {
  int w = pgm_read_byte(b), h = pgm_read_byte(b + 1), bpr = (w + 7) / 8;
  int pageTop = curPage * 8;
  if (y + h <= pageTop || y >= pageTop + 8) return w;   // 이 페이지에 안 걸치면 건너뜀
  for (int j = 0; j < h; j++) {
    int yy = y + j;
    if ((yy >> 3) != curPage) continue;
    for (int i = 0; i < w; i++)
      if (pgm_read_byte(b + 2 + j * bpr + i / 8) & (0x80 >> (i & 7))) px(x + i, yy);
  }
  return w;
}
int bmpW(const uint8_t* b) { return pgm_read_byte(b); }

// 숫자 (0-9, ':' 은 10)
int num(int x, int y, long n) {
  char s[8]; ltoa(n, s, 10);
  for (char* p = s; *p; p++) x += bmp(x, y, DIGITS[*p - '0']);
  return x;
}
int hhmm(int x, int y, int h, int m) {
  x = bmp(x, y, DIGITS[h / 10]) + x; x += bmp(x, y, DIGITS[h % 10]);
  x += bmp(x, y, DIGITS[10]);
  x += bmp(x, y, DIGITS[m / 10]); x += bmp(x, y, DIGITS[m % 10]);
  return x;
}

void bubble() {   // 오른쪽 쟈철 얼굴을 향한 두 줄 말풍선 (모서리 깎은 픽셀 상자 + 오른쪽 꼬리)
  hline(2, 89, 0); hline(2, 89, 26); vline(0, 2, 24); vline(91, 2, 24);
  px(1, 1); px(90, 1); px(1, 25); px(90, 25);
  px(92, 5); px(93, 6); px(92, 7);   // 꼬리
}
int digitsW(long n) { int k = 1; while (n >= 10) { n /= 10; k++; } return k * DIGIT_W; }
void house(int x, int y) {   // 집 (8x9)
  for (int i = 0; i < 4; i++) hline(x + 3 - i, x + 4 + i, y + i);
  vline(x + 1, y + 4, y + 8); vline(x + 6, y + 4, y + 8); hline(x + 1, x + 6, y + 8);
  vline(x + 3, y + 6, y + 8); vline(x + 4, y + 6, y + 8);
}

// ---- 지금 상태 계산 ----
long secsSince() { return (millis() - gotAt) / 1000; }
bool stale() { return !everGot || millis() - gotAt > 15000UL; }
bool is(const char* m) { return strcmp(mood, m) == 0; }

const uint8_t* phrase(uint8_t v) {
  if (stale()) return M_WAIT;
  if (is("free")) return v ? M_FREE1 : M_FREE0;
  if (is("soon")) return v ? M_SOON1 : M_SOON0;
  if (is("prep")) return v ? M_PREP1 : M_PREP0;
  if (is("go"))   return v ? M_GO1 : M_GO0;
  if (is("late")) return v ? M_LATE1 : M_LATE0;
  if (is("doomed")) return v ? M_DOOM1 : M_DOOM0;
  return M_NONE;
}

unsigned long pokedAt = 0;   // 버튼 누른 시각 (잠깐 놀란 얼굴)

const uint8_t* face(unsigned long ms, bool ready) {
  // 쟈철 열차 얼굴 (웹 그림 그대로): 여유 웃음 → 준비 → 나가 → 늦음 비명(입 벌렸다 오므렸다) → 왕창 늦음 눈 감고 불 꺼짐
  if (ready && is("doomed")) return FACES[5];
  if (ms - pokedAt < 2500) return FACES[(ms / 150) % 2 ? 3 : 4];
  if (ready && is("late")) return FACES[(ms / 300) % 2 ? 3 : 4];
  if (ms % 4000 < 160) return FACE_BLINK;   // 4초마다 눈 깜빡
  if (ready && is("go")) return FACES[2];
  if (ready && is("prep")) return FACES[1];
  return FACES[0];
}

// 마리오처럼 제자리 통통 점프: period마다 한 번, 최고 h픽셀 (포물선), 착지하면 1픽셀 움찔
int hop(unsigned long ms, unsigned int period, int h) {
  unsigned int air = period * 3 / 10, ph = ms % period;
  if (ph < air) return -(int)((long)ph * (air - ph) * 4 * h / ((long)air * air));
  if (ph < air + 80) return 1;
  return 0;
}
bool inAir(unsigned long ms, unsigned int period) { return ms % period < period * 3 / 10; }

const int DEST_X = 115, LANE_Y = 62, FACE_X = 96;   // 길 끝 내 열차, 길 높이, 쟈철 얼굴 위치

void drawScene() {
  unsigned long ms = millis();
  long el = secsSince();
  long leave = leaveBase - el;
  long nowS = (nowBase + el) % 86400L;
  uint8_t variant = ((nowS / 8) + (ms - pokedAt < 2500)) % 2;
  bool late = is("late"), doomed = is("doomed"), ready = !stale() && !is("none");

  // 1) 오른쪽 위 쟈철 얼굴 + 왼쪽 말풍선 잔소리
  bmp(FACE_X, (!doomed && (ms / 500) % 2), face(ms, ready));   // 살짝 둥실둥실
  bubble();
  const uint8_t* ph = phrase(variant);
  bmp(1 + (90 - bmpW(ph)) / 2, 2, ph);

  if (!ready) {   // 연결 전·목표 없음: 길 위에서 제자리 통통 점프
    hline(0, 127, LANE_Y);
    int dy = hop(ms, 1400, 8);
    bmp(40, LANE_Y - 18 + dy, inAir(ms, 1400) ? KID_A : KID_B);
    if (inAir(ms, 1400)) hline(44, 52, LANE_Y + 1);   // 뜬 동안 발밑 그림자
    return;
  }

  // 2) 말풍선 둘째 줄: 몇 분 뒤 나가 / 지금 나가! / 몇 분 지각 (가운데 정렬)
  int y2 = 14;
  if (late && (ms / 500) % 2) {
    // 늦으면 "N분 지각"만 깜빡 (꺼진 순간)
  } else if (late || doomed) {
    long n = slackMin < 0 ? -slackMin : slackMin;
    int x = 1 + (90 - (digitsW(n) + 1 + bmpW(L_LATE))) / 2;
    x = num(x, y2, n); bmp(x + 1, y2, L_LATE);
  } else if (leave <= 0) {
    bmp(1 + (90 - bmpW(L_GONOW)) / 2, y2, L_GONOW);
  } else {
    long m = (leave + 59) / 60;
    if (m >= 60) {   // "1:30 뒤 나가"
      int x = 1 + (90 - (digitsW(m / 60) + 3 * DIGIT_W + 2 + bmpW(L_HLEAVE))) / 2;
      x = num(x, y2, m / 60); x += bmp(x, y2, DIGITS[10]);
      x += bmp(x, y2, DIGITS[m % 60 / 10]); x += bmp(x, y2, DIGITS[m % 10]);
      bmp(x + 2, y2, L_HLEAVE);
    } else {
      int x = 1 + (90 - (digitsW(m) + 1 + bmpW(L_LEAVE))) / 2;
      x = num(x, y2, m); bmp(x + 1, y2, L_LEAVE);
    }
  }

  // 3) 길: 집 → 나(옆에 지금 시각) → 길 끝 내 열차 (위에 몇 분 뒤 오는지)
  hline(0, 127, LANE_Y);
  house(0, LANE_Y - 9);
  long mineEta;   // 내 열차 도착까지 (실시간 있으면 그걸로, 없으면 탈 열차 시각으로)
  if (mineIdx >= 0) mineEta = etaBase[mineIdx] - el;
  else if (train[0] != '-') {
    mineEta = ((train[0] - '0') * 10L + train[1] - '0') * 3600 + ((train[2] - '0') * 10L + train[3] - '0') * 60 - nowS;
    if (mineEta < -43200) mineEta += 86400;
  } else mineEta = -9999;
  if (mineEta < -20)   // 그 열차를 이미 놓쳤으면 다음에 오는 열차로
    for (uint8_t i = 0; i < nTrains; i++) if (etaBase[i] - el >= 0) { mineEta = etaBase[i] - el; break; }
  bool arriving = mineEta >= -20 && mineEta <= 60;
  if (!arriving || (ms / 300) % 2) bmp(DEST_X, LANE_Y - 8, TRAIN);   // 내 열차 (1분 안이면 깜빡)
  if (mineEta >= -20) {   // 말풍선 밑: "14:50 도착 열차" (내 열차 1분 안이면 깜빡)
    long at = (nowS + mineEta + 86400L) % 86400L;
    if (!arriving || (ms / 400) % 2) { int x = hhmm(1, 31, at / 3600, (at / 60) % 60); bmp(x + 3, 31, L_ARRTRAIN); }
  }
  const int CX_MAX = DEST_X - 18 - 5 * DIGIT_W - 4;   // 나 + 시각 태그가 열차랑 안 겹치게
  int cx;
  if (doomed) cx = 10;                                          // 집에서 안 나감
  else if (late || leave <= 0) cx = CX_MAX;                     // 열차 바로 앞
  else { long l = leave > 3600 ? 3600 : leave; cx = 10 + (long)(CX_MAX - 10) * (3600 - l) / 3600; }   // 1시간 전부터 열차 쪽으로
  bool running = !doomed && !is("free");
  bool frameB = running && (ms / (late || is("go") ? 180 : 350)) % 2;
  // 통통: 여유일 땐 느긋하게 점프, 달릴 땐 발 바꿀 때마다 콩콩, 왕창 늦으면 자면서 둥실
  int dy;
  if (doomed) dy = (ms / 900) % 2 ? -1 : 0;
  else if (late || is("go")) dy = frameB ? -3 : 0;
  else if (running) dy = frameB ? -2 : 0;
  else dy = hop(ms, 1600, 3);   // 위 "도착 열차" 글씨에 안 닿게 3픽셀만
  bmp(cx, LANE_Y - 18 + dy, frameB ? KID_B : KID_A);
  if (dy < -1) hline(cx + 4, cx + 12, LANE_Y + 1);   // 뜬 동안 발밑 그림자
  int tx = cx + 20;
  hhmm(tx, LANE_Y - 10, nowS / 3600, (nowS / 60) % 60);   // 내 옆에 지금 시각
  if (doomed && (ms / 700) % 2) bmp(cx + 20, LANE_Y - 21, L_ZZ);   // 쿨쿨
}

void render() {
  bool late = is("late") && !stale();
  bool doomed = is("doomed") && !stale();
  static int8_t lastInv = -1, lastDim = -1;
  static unsigned long wokeAt = 0;
  if (millis() - wokeAt > 3000) { oledWake(); lastDim = -1; wokeAt = millis(); }   // 3초마다 다시 깨움 (깜빡임 없음)
  (void)late; (void)lastInv;   // 화면 전체 반전은 너무 눈 아파서 안 씀 (늦으면 "N분 지각" 글씨만 깜빡)
  int8_t dim = doomed;                              // 왕창 늦으면 어둡게
  if (dim != lastDim) { cmd(0x81); cmd(dim ? 0x40 : 0xCF); lastDim = dim; }
  for (curPage = 0; curPage < 8; curPage++) {
    memset(buf, 0, sizeof buf);
    drawScene();
    cmd(0xB0 | curPage); cmd(0x02); cmd(0x10);      // SH1106은 132칸이라 2칸 밀어서 씀
    digitalWrite(PIN_DC, HIGH); digitalWrite(PIN_CS, LOW);
    for (uint8_t i = 0; i < 128; i++) SPI.transfer(buf[i]);
    digitalWrite(PIN_CS, HIGH);
  }
}

// ---- 웹에서 온 줄 읽기 ----
char line[96]; uint8_t len = 0;

void beep(int times) { for (int i = 0; i < times; i++) { tone(BUZZ, 880, 90); delay(130); } }

void handleLine() {
  line[len] = 0;
  if (strncmp(line, "OLED:", 5) == 0) {
    char* f[7]; int n = 0; char* p = line + 5;
    f[n++] = p;
    while (*p && n < 7) { if (*p == ',') { *p = 0; f[n++] = p + 1; } p++; }
    if (n >= 6) {
      bool newDoom = strcmp(f[0], "doomed") == 0 && strcmp(mood, "doomed") != 0;
      strncpy(mood, f[0], 7); mood[7] = 0;
      leaveBase = atol(f[1]); slackMin = atoi(f[2]);
      strncpy(train, f[3], 4); train[4] = 0;
      nowBase = atol(f[4]); walkMin = atoi(f[5]);
      nTrains = 0; mineIdx = -1;
      if (n == 7) {   // 95/420*/780
        char* q = f[6];
        while (*q && nTrains < 4) {
          etaBase[nTrains] = atoi(q);
          while (*q && *q != '/') { if (*q == '*') mineIdx = nTrains; q++; }
          nTrains++;
          if (*q == '/') q++;
        }
      }
      gotAt = millis(); everGot = true;
      if (newDoom) beep(3);
    }
  } else if (strncmp(line, "MOOD:", 5) == 0) {
    strncpy(mood, line + 5, 7); mood[7] = 0;
  } else if (strncmp(line, "ALARM:", 6) == 0) {
    beep(is("late") || is("doomed") ? 3 : 1);
  }
  len = 0;
}

void leds() {   // 흰색 LED 하나로 상태 표시 (밝기 0~255)
  unsigned long ms = millis();
  uint8_t v = 0;
  if (stale()) {   // 웹 연결 전에도 배선 확인되게: 아주 은은하게 천천히 숨쉬기
    int p = ms % 2000; p = p < 1000 ? p : 2000 - p; v = p / 5;   // 0 ↔ 200, 2초에 한 번 (눈에 확 보이게)
  } else {
    long mineEta = mineIdx >= 0 ? etaBase[mineIdx] - secsSince() : 9999;
    if (mineEta >= -10 && mineEta <= 60) v = (ms % 1000 < 90 || (ms % 1000 > 200 && ms % 1000 < 290)) ? 255 : 0;   // 내 열차 곧: 톡톡
    else if (is("free") || is("soon")) { int p = ms % 3000; p = p < 1500 ? p : 3000 - p; v = p / 6; }   // 숨쉬기 0 ↔ 250
    else if (is("prep")) v = 200;                              // 켜짐
    else if (is("go")) v = (ms / 500) % 2 ? 255 : 0;           // 천천히 깜빡
    else if (is("late")) v = (ms / 120) % 2 ? 255 : 0;         // 빠르게 깜빡
    else v = 0;                                                // 왕창 늦음: 꺼짐 (포기)
  }
  analogWrite(LED, v);
}

bool lastBtn = HIGH; unsigned long lastPress = 0, lastDraw = 0;

void setup() {
  Serial.begin(9600);
  pinMode(BTN, INPUT_PULLUP); pinMode(BUZZ, OUTPUT);
  pinMode(LED, OUTPUT);
  oledInit();
  for (uint8_t i = 0; i < 3; i++) { analogWrite(LED, 255); delay(120); analogWrite(LED, 0); delay(120); }   // 켜질 때 LED 세 번 깜빡 (배선 확인용)
}

void loop() {
  bool b = digitalRead(BTN);
  if (b == LOW && lastBtn == HIGH && millis() - lastPress > 250) {   // 버튼: 웹에 알람 창 + 쟈철이 깜짝
    Serial.println("ALARM"); lastPress = pokedAt = millis();
  }
  lastBtn = b;

  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') handleLine();
    else if (c != '\r' && len < sizeof line - 1) line[len++] = c;
  }
  leds();
  if (millis() - lastDraw > 90) { render(); lastDraw = millis(); }
}
