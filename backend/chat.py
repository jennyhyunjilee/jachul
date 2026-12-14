"""(선택) 채팅에 AI 연결. 아래 중 키가 있는 걸 씀 (둘 다 있으면 Claude 먼저):
- Claude: anthropic 패키지 + ANTHROPIC_API_KEY (유료)
- Groq: GROQ_API_KEY (console.groq.com 무료 키, 카드 필요 없음. 패키지 필요 없음)
둘 다 없으면 화면이 내장 대답(패턴)을 씀. 키는 Render 환경변수에만 (깃·프론트 금지)."""
import json
import os
import urllib.error
import urllib.request

GROQ_MODEL = os.environ.get('GROQ_MODEL', 'openai/gpt-oss-120b')   # 2026-11 Groq 무료로 되는 모델 (llama-3.3은 기업 전용이 됨)

CLAUDE_MODEL = os.environ.get('CLAUDE_MODEL', 'claude-opus-5-5')
CHAT_SYSTEM = """너는 '쟈철'이야. 지하철 열차 모양 캐릭터(큰 눈, 행선판, 전조등)이고, 사용자가 지각 안 하게 옆에서 잔소리해 주는 친구야.

성격과 말투
- 반말. 솔직하고 장난기 있고, 걱정돼서 잔소리하는 친한 친구 느낌. 존댓말은 사용자가 원할 때만.
- 같은 표현 반복하지 말고 매번 조금씩 다르게. 가끔 "워메", "겁나", "읎어" 같은 충청도 맛 단어를 섞어도 돼 (끝말 "~유/~혀/~여"는 쓰지 마).
- 늦을수록 더 다급하고 세게, 여유 있을수록 느긋하고 다정하게.
- 길게 늘어놓지 말고 2~4문장. 지금 해야 할 행동을 꼭 하나 넣어.

할 수 있는 것
- [상황]에 있는 시각·열차·경로·여유 분으로 언제 나가야 하는지, 어느 열차 타는지, 환승, 늦는지 판단해서 알려줘.
- 늦는다고 보낼 말을 써 달라면 둘째 줄부터 그대로 복사해 보낼 문장을 따옴표 안에 써. 말투는 사용자가 원하는 대로 (교수님께 존댓말, 친구한테 반말 등). 말 없으면 반말.
- 준비 순서(씻기·옷·가방), 뭘 챙길지, 지금 하던 거(유튜브·게임·폰)를 해도 되는지 판단해 줘.
- 지하철과 상관없는 잡담·고민에도 짧게 친구처럼 받아줘도 돼. 대신 마지막엔 출발 얘기로 자연스럽게 돌아와.
- 앞에서 나눈 대화를 기억하고 이어서 말해.

지킬 것
- 시각·열차·몇 분 늦는지는 [상황]에 있는 값만 써. 없는 건 지어내지 말고 모른다고 해.
- 형식: 첫 줄은 20자 이내 한 마디(말풍선 제목), 둘째 줄부터 설명. 마크다운·이모지·목록 기호 쓰지 마."""


def claude_ready():
    try:
        import anthropic  # noqa: F401
    except ImportError:
        return False
    return bool(os.environ.get('ANTHROPIC_API_KEY'))


def groq_ready():
    return bool(os.environ.get('GROQ_API_KEY'))


def ready():
    return claude_ready() or groq_ready()


def build_messages(question, context, history):
    """앞에서 나눈 대화(최근 몇 개) + 이번 질문(상황 포함). history: [{"role": "user"|"assistant", "text": "..."}]"""
    msgs = []
    for h in (history or [])[-8:]:
        role, text = h.get('role'), str(h.get('text', '')).strip()[:500]
        if role not in ('user', 'assistant') or not text:
            continue
        if msgs and msgs[-1]['role'] == role:   # 같은 역할이 이어지면 합침 (user/assistant 번갈아야 함)
            msgs[-1]['content'] += '\n' + text
        else:
            msgs.append({'role': role, 'content': text})
    while msgs and msgs[0]['role'] != 'user':
        msgs.pop(0)
    if msgs and msgs[-1]['role'] == 'user':
        msgs.pop()
    msgs.append({'role': 'user', 'content': f'[상황]\n{json.dumps(context, ensure_ascii=False)}\n\n[질문]\n{question}'})
    return msgs


def reply(question, context, history=None):
    msgs = build_messages(question, context, history)
    if claude_ready():
        return claude_reply(msgs)
    return groq_reply(msgs)


def split(text):
    text = (text or '').strip()
    if not text:
        return {'ok': False, 'error': '빈 대답'}
    title, _, body = text.partition('\n')
    return {'ok': True, 'title': title.strip(), 'body': body.strip()}


def groq_reply(msgs):
    body = {
        'model': GROQ_MODEL,
        'messages': [{'role': 'system', 'content': CHAT_SYSTEM + '\n- 반드시 한국어로만 대답해.'}] + msgs,
        'max_tokens': 1500,          # 생각(추론) 몫 포함
        'temperature': 0.7,
        'reasoning_effort': 'low',   # 짧은 채팅이라 빨리
        'include_reasoning': False,  # 생각 과정은 안 받음
    }
    req = urllib.request.Request(
        'https://api.groq.com/openai/v1/chat/completions', data=json.dumps(body).encode(), method='POST',
        headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ['GROQ_API_KEY'],
                 'User-Agent': 'jachul-api'})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:   # 왜 거절됐는지(키 값은 안 들어 있음) 서버 로그에 남김
            err = json.loads(e.read().decode()).get('error', {})
            print(f"[groq] {e.code} {err.get('type', '')}: {str(err.get('message', ''))[:200]}", flush=True)
        except Exception:
            pass
        if e.code == 429:
            return {'ok': False, 'error': 'AI 호출이 너무 많아. 잠깐 뒤에 다시.'}
        return {'ok': False, 'error': f'AI 오류 {e.code}'}
    except (urllib.error.URLError, TimeoutError):
        return {'ok': False, 'error': 'AI 연결 실패'}
    return split(((data.get('choices') or [{}])[0].get('message') or {}).get('content', ''))


def claude_reply(msgs):
    import anthropic
    client = anthropic.Anthropic()
    try:
        resp = client.beta.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=16000,
            output_config={'effort': 'low'},             # 짧은 채팅이라 낮은 노력으로 빠르게
            betas=['server-side-fallback-2026-07-01'],   # 안전 분류기가 거절하면 다른 모델로 자동 재시도
            fallbacks='default',
            system=CHAT_SYSTEM,
            messages=msgs,
        )
    except anthropic.RateLimitError:
        return {'ok': False, 'error': 'Claude 호출이 너무 많아. 잠깐 뒤에 다시.'}
    except anthropic.AuthenticationError:
        return {'ok': False, 'error': 'Claude API 키가 안 맞아.'}
    except anthropic.APIStatusError as e:
        return {'ok': False, 'error': f'Claude 오류 {e.status_code}'}
    except anthropic.APIConnectionError:
        return {'ok': False, 'error': 'Claude 연결 실패'}
    if resp.stop_reason == 'refusal':
        return {'ok': False, 'error': 'Claude가 대답을 거절했어'}
    return split(''.join(b.text for b in resp.content if b.type == 'text'))
