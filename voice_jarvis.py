import asyncio
import datetime
import glob
import io
import json
import os
import queue
import re
import shutil
import subprocess
import tempfile
import threading
import time
import traceback
import urllib.error
import urllib.request
import webbrowser
import xml.etree.ElementTree as ET

import edge_tts
from faster_whisper import WhisperModel
import pygame
import speech_recognition as sr

VOICE = "ko-KR-SunHiNeural"
TTS_RATE = "+8%"
WAKE_WORDS = ["자비스의", "자비스에", "자비스야", "헤이 자비스", "자비스"]
ALARM_TIME = "07:45"
FOLLOW_UP_SECONDS = 15.0
APP_FOLLOW_UP_SECONDS = 30.0
YOUTUBE_CHANNEL_URL = "https://www.youtube.com/@천사와춤을/playlists"

OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "gemma4:e4b"
OLLAMA_KEEP_ALIVE = "60m"
OLLAMA_OPTIONS = {"num_predict": 80, "num_ctx": 2048, "temperature": 0.3}
WHISPER_MODEL_SIZE = "small"
WHISPER_INITIAL_PROMPT = "자비스"
HALLUCINATION_PHRASES = ("보셨어요", "수고하셨습니다", "이리 오죠", "좋아요, 참", "좋아요 참")
STT_CORRECTIONS = [
    ("엔퇴그래비티", "앤티그래비티"),
    ("앤퇴그래비티", "앤티그래비티"),
    ("안퇴그래비티", "앤티그래비티"),
    ("엔특그래비티", "앤티그래비티"),
    ("앤특그래비티", "앤티그래비티"),
    ("안특그래비티", "앤티그래비티"),
    ("엔티그래비티", "앤티그래비티"),
    ("안티그래비티", "앤티그래비티"),
    ("엔트리그레피티", "앤티그래비티 2.0"),
    ("엔트리그래비티", "앤티그래비티 2.0"),
    ("엔트리 랩 티슈", "앤티그래비티 2.0"),
    ("엔터엘에 뒤에", "앤티그래비티 2.0"),
    ("이점영", "2.0"),
    ("이쩜영", "2.0"),
    ("투점영", "2.0"),
    ("아이디이", "ide"),
    ("아이디", "ide"),
    ("이디이", "ide"),
    ("네이버 마이버", "네이버 마이박스"),
    ("마이버", "네이버 마이박스"),
    ("화이팅", "파이참"),
    ("파이팅", "파이참"),
    ("하이템", "파이참"),
    ("파이터", "파이참"),
    ("파이첨", "파이참"),
    ("발참", "파이참"),
    ("팔참", "파이참"),
    ("바이참", "파이참"),
    ("파이창", "파이참"),
    ("발창", "파이참"),
    ("파이 잠시", "파이참"),
    ("파이잠시", "파이참"),
    ("하이찬", "파이참"),
    ("화이터", "파이참"),
    ("좋아요, 참", "파이참"),
    ("좋아요 참", "파이참"),
    ("탈차", "파이참"),
    ("발찬", "파이참"),
    ("파이찬", "파이참"),
    ("팔찬", "파이참"),
    ("다이참", "파이참"),
    ("다이창", "파이참"),
    ("다이찬", "파이참"),
    ("발 참", "파이참"),
    ("팔 참", "파이참"),
    ("다이 참", "파이참"),
    ("파이 참", "파이참"),
    ("발 창", "파이참"),
    ("파이 창", "파이참"),
    ("파이썬", "파이참"),
    ("파이선", "파이참"),
    ("파이스탄", "파이참"),
    ("파이슨", "파이참"),
    ("바이썬", "파이참"),
    ("타이선", "파이참"),
    ("타이썬", "파이참"),
    ("타이참", "파이참"),
    ("아이 참", "파이참"),
    ("아이참", "파이참"),
    ("拍창", "파이참"),
    ("拍참", "파이참"),
    ("박창", "파이참"),
    ("박참", "파이참"),
    ("하이창", "파이참"),
    ("띄어져", "띄워줘"),
    ("띄워져", "띄워줘"),
    ("튀어줘", "띄워줘"),
    ("튀어", "띄워줘"),
    ("참 프로레인", "파이참 프로그램"),
    ("프로레인", "프로그램"),
    ("시렌시켜", "실행시켜"),
    ("렌시켜", "실행시켜"),
    ("시행시켜", "실행시켜"),
    ("시링시켜", "실행시켜"),
    ("실낸 스케줄", "실행시켜줘"),
    ("실행 스케줄", "실행시켜줘"),
    ("신체적으로", "실행시켜줘"),
    ("실행시켜줄", "실행"),
    ("시킹해줘", "실행시켜줘"),
    ("시간시켜줘", "실행시켜줘"),
    ("신인 시켜줘", "실행시켜줘"),
    ("시딩 스페셜", "실행시켜줘"),
    ("실험시켜주세요", "실행시켜줘"),
    ("실험시켜줘", "실행시켜줘"),
    ("랭시켜줘", "실행시켜줘"),
    ("점령시장시켜줘", "앤티그래비티 2.0 실행시켜줘"),
    ("점령 실행시켜줘", "앤티그래비티 2.0 실행시켜줘"),
    ("음룡 실행시켜줘", "앤티그래비티 2.0 실행시켜줘"),
    ("엔티라비티 ide", "앤티그래비티 ide"),
    ("엔티라비티 id", "앤티그래비티 ide"),
    ("엔티라비티", "앤티그래비티 ide"),
    ("이제 시간 지켜줘", "앤티그래비티 ide 실행시켜줘"),
    ("시간 지켜줘", "실행시켜줘"),
    ("신혜주", "실행시켜줘"),
    ("파일 탐색 기어로 조", "파일 탐색기 열어줘"),
    ("파일 탐색 기어", "파일 탐색기"),
    ("파일 탐색기어", "파일 탐색기"),
    ("파일 관리", "파일 탐색기"),
    ("어로 조", "열어줘"),
    ("웹페이지", "웹사이트"),
    ("홈페이지", "웹사이트"),
    ("내 페이지", "웹사이트"),
    ("페이지", "웹사이트"),
    ("열줘", "열어줘"),
    ("눌러줘", "열어줘"),
    ("연우죠", "열어줘"),
    ("제발 웹사이트", "재벌 웹사이트"),
    ("제발 웹", "재벌 웹"),
    ("제발 사이트", "재벌 사이트"),
    ("스목토", "수목토"),
    ("투목톡", "수목토"),
]
PRICE_CONTEXT_HINTS = ("비트코인", "폴리곤", "시세", "환율", "가격", "달러", "코인", "업비트")
IDE_TRIGGER_HINTS = ("실행", "시행", "열어", "켜", "띄워", "띄어", "종료", "닫아", "꺼")
LAUNCH_VERBS = ("실행", "시행", "시링", "열어", "켜", "띄워", "띄어", "시작")
CLOSE_VERBS = ("종료", "닫아", "꺼", "끄", "끝내", "중지")
CLOSE_STT_ERRORS = ("조묘", "조유", "조뇨", "종뇨", "종류", "중료", "조여", "조요", "종여")
CLOSE_CONTEXT_HINTS = ("시켜", "해줘", "줘", "하", "프로그램")
last_launched_app: str | None = None
DEBUG_LOG_PATH = (
    r"C:\Users\user\PycharmProjects\jarvis-Female Secretary-Creator\jarvis_debug.log"
)
_log_lock = threading.Lock()


def log_event(level: str, msg: str) -> None:
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    line = f"[{ts}][{level}] {msg}"
    with _log_lock:
        try:
            with open(DEBUG_LOG_PATH, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass
        print(line, flush=True)
SYSTEM_PROMPT = (
    "당신은 상훈님을 모시는 똑똑한 AI 비서 자비스입니다. "
    "반드시 한국어 존댓말로, 기호·마크다운·이모지 없이 음성으로 읽기 자연스럽게 "
    "2문장 이내로 질문한 핵심만 답하세요."
)

WEATHER_LAT = 36.3504
WEATHER_LON = 127.3845
WMO_WEATHER_KO = {
    0: "맑음",
    1: "대체로 맑음",
    2: "구름 조금",
    3: "흐림",
    45: "안개",
    48: "짙은 안개",
    51: "약한 이슬비",
    53: "이슬비",
    55: "강한 이슬비",
    56: "약한 어는 이슬비",
    57: "강한 어는 이슬비",
    61: "약한 비",
    63: "비",
    65: "강한 비",
    66: "약한 어는 비",
    67: "강한 어는 비",
    71: "약한 눈",
    73: "눈",
    75: "강한 눈",
    77: "싸락눈",
    80: "약한 소나기",
    81: "소나기",
    82: "강한 소나기",
    85: "약한 눈 소나기",
    86: "강한 눈 소나기",
    95: "뇌우",
    96: "약한 우박을 동반한 뇌우",
    99: "강한 우박을 동반한 뇌우",
}

pygame.mixer.init()
_tts_queue: queue.Queue[str] = queue.Queue()


async def _save_tts(text: str, out_path: str) -> None:
    await edge_tts.Communicate(text, VOICE, rate=TTS_RATE).save(out_path)


def _play_tts(clean: str) -> None:
    log_event("INFO", f"TTS 합성 시작: {clean}")
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
    tmp.close()
    try:
        asyncio.run(_save_tts(clean, tmp.name))
        log_event("INFO", "TTS 재생 시작")
        pygame.mixer.music.load(tmp.name)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            time.sleep(0.05)
        pygame.mixer.music.unload()
        log_event("INFO", "TTS 재생 완료")
    except Exception:
        log_event("ERROR", f"TTS 오류:\n{traceback.format_exc()}")
    finally:
        if os.path.exists(tmp.name):
            try:
                os.remove(tmp.name)
            except OSError:
                pass


def _tts_worker() -> None:
    while True:
        text = _tts_queue.get()
        try:
            if text:
                _play_tts(text)
        finally:
            _tts_queue.task_done()


threading.Thread(target=_tts_worker, daemon=True).start()


def enqueue_speak(text: str) -> None:
    clean = re.sub(r"[*#_`~\[\]\(\)<>|/\\]", "", text).strip()
    if clean:
        _tts_queue.put(clean)


def speak(text: str) -> None:
    enqueue_speak(text)
    _tts_queue.join()


def get_weather() -> str:
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={WEATHER_LAT}&longitude={WEATHER_LON}"
        f"&current=temperature_2m,apparent_temperature,weather_code"
        f"&daily=temperature_2m_max,temperature_2m_min"
        f"&timezone=Asia%2FSeoul&forecast_days=1"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        cur = data["current"]
        daily = data["daily"]
        temp = round(cur["temperature_2m"], 1)
        feels = round(cur["apparent_temperature"], 1)
        desc = WMO_WEATHER_KO.get(cur["weather_code"], "알 수 없음")
        tmax = round(daily["temperature_2m_max"][0], 1)
        tmin = round(daily["temperature_2m_min"][0], 1)
        return (
            f"현재 대전 서구 날씨는 {desc}이며, 기온은 {temp}도, 체감온도는 {feels}도입니다. "
            f"오늘 최저 기온은 {tmin}도, 최고 기온은 {tmax}도입니다."
        )
    except Exception:
        return "대전 날씨 정보를 잠시 가져오지 못했습니다."


def number_to_korean_won(amount: int | float) -> str:
    digits = ("", "일", "이", "삼", "사", "오", "육", "칠", "팔", "구")
    small_units = ("", "십", "백", "천")
    large_units = ("", "만", "억", "조", "경")

    if amount == 0:
        return "영원"

    int_part = int(amount)
    frac_str = ""
    if isinstance(amount, float) and not amount.is_integer():
        dec_digits = f"{amount:.2f}".split(".")[1].rstrip("0")
        if dec_digits:
            digit_map = ("영", "일", "이", "삼", "사", "오", "육", "칠", "팔", "구")
            frac_str = " 점 " + "".join(digit_map[int(ch)] for ch in dec_digits)

    if int_part == 0:
        return f"영{frac_str}원"

    chunks: list[int] = []
    n = int_part
    while n > 0:
        chunks.append(n % 10000)
        n //= 10000

    parts: list[str] = []
    for large_idx in range(len(chunks) - 1, -1, -1):
        chunk = chunks[large_idx]
        if chunk == 0:
            continue
        if chunk == 1 and large_idx == 1 and len(chunks) == 2:
            parts.append("만")
            continue
        chunk_parts: list[str] = []
        for pos in range(3, -1, -1):
            d = (chunk // (10**pos)) % 10
            if d == 0:
                continue
            if d == 1 and pos > 0:
                chunk_parts.append(small_units[pos])
            else:
                chunk_parts.append(digits[d] + small_units[pos])
        parts.append("".join(chunk_parts) + large_units[large_idx])

    return "".join(parts) + frac_str + "원"


def get_upbit_prices() -> str:
    try:
        req = urllib.request.Request(
            "https://api.upbit.com/v1/ticker?markets=KRW-BTC,KRW-POL",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        out = []
        for it in data:
            nm = "비트코인" if it["market"] == "KRW-BTC" else "폴리곤"
            raw_pr = float(it["trade_price"])
            pr: int | float = int(raw_pr) if raw_pr.is_integer() else round(raw_pr, 2)
            won_ko = number_to_korean_won(pr)
            rt = round(it["signed_change_rate"] * 100, 2)
            log_event("INFO", f"업비트 시세 조회: {nm} raw={pr}, korean={won_ko}, rate={rt}%")
            if rt > 0:
                out.append(f"현재 {nm} 시세는 {won_ko}입니다. 전일 대비 {rt}퍼센트 상승 중입니다.")
            elif rt < 0:
                out.append(f"현재 {nm} 시세는 {won_ko}입니다. 전일 대비 {abs(rt)}퍼센트 하락 중입니다.")
            else:
                out.append(f"현재 {nm} 시세는 {won_ko}입니다. 전일 대비 보합입니다.")
        return " ".join(out)
    except Exception:
        log_event("ERROR", f"업비트 시세 조회 실패:\n{traceback.format_exc()}")
        return "업비트 시세 정보를 잠시 가져오지 못했습니다."


def get_top_news() -> str:
    try:
        req = urllib.request.Request(
            "https://www.yna.co.kr/rss/news.xml",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            root = ET.fromstring(resp.read())
        titles = []
        for el in root.findall(".//item")[:3]:
            title_el = el.find("title")
            if title_el is not None and title_el.text:
                titles.append(title_el.text.strip())
        if not titles:
            return "주요 뉴스를 잠시 불러오지 못했습니다."
        return "현재 주요 뉴스입니다. " + ". ".join(titles) + "."
    except Exception:
        return "주요 뉴스를 잠시 불러오지 못했습니다."


def ask_jarvis(prompt: str) -> None:
    payload = json.dumps(
        {
            "model": OLLAMA_MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "options": OLLAMA_OPTIONS,
            "keep_alive": OLLAMA_KEEP_ALIVE,
            "stream": True,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    enqueued = False
    buf = ""
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            for raw_line in resp:
                line = raw_line.decode("utf-8").strip()
                if not line:
                    continue
                chunk = json.loads(line)
                token = chunk.get("message", {}).get("content", "")
                if token:
                    buf += token
                    while True:
                        m = re.search(r"([.!?])(?:\s|$)", buf)
                        if not m:
                            break
                        end = m.end()
                        sentence = buf[:end].strip()
                        buf = buf[end:]
                        if sentence:
                            enqueue_speak(sentence)
                            enqueued = True
                if chunk.get("done"):
                    break
        if buf.strip():
            enqueue_speak(buf.strip())
            enqueued = True
        if not enqueued:
            enqueue_speak("죄송해요 상훈님, 잠시 후 다시 말씀해 주세요.")
        _tts_queue.join()
    except urllib.error.HTTPError as e:
        log_event(
            "ERROR",
            f"Ollama HTTP 오류: model={OLLAMA_MODEL}, status={e.code}, reason={e.reason}",
        )
        if not enqueued:
            speak("죄송해요 상훈님, 로컬 AI 서버와 연결하지 못했습니다.")
        else:
            _tts_queue.join()
    except Exception as e:
        log_event(
            "ERROR",
            f"Ollama 호출 실패: model={OLLAMA_MODEL}, error={e!r}\n{traceback.format_exc()}",
        )
        if not enqueued:
            speak("죄송해요 상훈님, 로컬 AI 서버와 연결하지 못했습니다.")
        else:
            _tts_queue.join()


def get_greetings(hour: int) -> tuple[str, str]:
    if 5 <= hour < 12:
        return "좋은 아침입니다 상훈님.", "오늘도 좋은 하루 보내세요."
    if 12 <= hour < 18:
        return "좋은 오후입니다 상훈님.", "남은 오후도 활기차게 보내세요."
    if 18 <= hour < 22:
        return "좋은 저녁입니다 상훈님.", "편안한 저녁 시간 보내세요."
    return "늦은 밤까지 고생이 많으십니다 상훈님.", "오늘 하루도 수고 많으셨습니다."


def briefing() -> None:
    dt = datetime.datetime.now()
    gs, ge = get_greetings(dt.hour)
    speak(
        f"{gs} 현재 시각 {dt.strftime('%m월 %d일 %H시 %M분')}입니다. "
        f"{get_weather()} {get_upbit_prices()} {get_top_news()} {ge}"
    )


def open_youtube_playlist() -> None:
    speak("네 상훈님, 천사와춤을 채널 플레이리스트를 열어드릴게요.")
    webbrowser.open(YOUTUBE_CHANNEL_URL)


INTENT_RULES = [
    (("브리핑", "전체 현황", "아침 조회"), briefing),
    (
        ("시세", "비트코인", "폴리곤", "업비트", "가격", "얼마", "코인", "상승", "하락"),
        lambda: speak(get_upbit_prices()),
    ),
    (
        ("날씨", "기온", "추워", "춥냐", "더워", "덥냐", "비 와", "눈 와", "우산", "바깥"),
        lambda: speak(get_weather()),
    ),
    (("뉴스", "속보", "기사", "헤드라인"), lambda: speak(get_top_news())),
    (
        ("천사와춤을", "케이팝", "k-pop", "유튜브", "노래", "음악", "플레이리스트", "틀어"),
        open_youtube_playlist,
    ),
]


START_MENU_DIRS = [
    r"%APPDATA%\Microsoft\Windows\Start Menu",
    r"%ProgramData%\Microsoft\Windows\Start Menu",
]


def _find_first_file(candidates: list[str]) -> str | None:
    for raw in candidates:
        path = os.path.expandvars(raw)
        if os.path.isfile(path):
            return path
    return None


def _find_first_glob(patterns: list[str], checked: list[str] | None = None) -> str | None:
    for raw_pat in patterns:
        pat = os.path.expandvars(raw_pat)
        if checked is not None:
            checked.append(pat)
        for match in sorted(glob.glob(pat)):
            if os.path.isfile(match):
                return match
    return None


def _find_shortcut(
    keywords: tuple[str, ...],
    exclude: tuple[str, ...] = (),
    checked: list[str] | None = None,
) -> str | None:
    for raw_root in START_MENU_DIRS:
        root = os.path.expandvars(raw_root)
        if checked is not None:
            checked.append(root)
        if not os.path.isdir(root):
            continue
        for dirpath, _, filenames in os.walk(root):
            for fn in filenames:
                if not fn.lower().endswith(".lnk"):
                    continue
                stem = os.path.splitext(fn)[0].lower()
                if any(k in stem for k in keywords) and not any(
                    ex in stem for ex in exclude
                ):
                    return os.path.join(dirpath, fn)
    return None


def _is_process_running(image_name: str) -> bool:
    try:
        res = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {image_name}", "/NH"],
            capture_output=True,
            text=True,
            errors="ignore",
            timeout=3,
        )
        return image_name.lower() in res.stdout.lower()
    except Exception:
        return False


def _run_schtasks(tr_cmd: str) -> None:
    task_name = "JarvisAppLaunch"
    steps = [
        (
            "Create",
            ["schtasks", "/Create", "/TN", task_name, "/TR", tr_cmd, "/SC", "ONCE", "/ST", "00:00", "/F"],
        ),
        ("Run", ["schtasks", "/Run", "/TN", task_name]),
    ]
    for step_name, cmd in steps:
        res = subprocess.run(cmd, capture_output=True, text=True, errors="ignore", timeout=5)
        log_event(
            "INFO" if res.returncode == 0 else "WARNING",
            f"schtasks {step_name} (rc={res.returncode}): stdout={res.stdout.strip()!r}, stderr={res.stderr.strip()!r}",
        )
    time.sleep(2.0)
    res_del = subprocess.run(
        ["schtasks", "/Delete", "/TN", task_name, "/F"],
        capture_output=True,
        text=True,
        errors="ignore",
        timeout=5,
    )
    log_event(
        "INFO" if res_del.returncode == 0 else "WARNING",
        f"schtasks Delete (rc={res_del.returncode}): stdout={res_del.stdout.strip()!r}, stderr={res_del.stderr.strip()!r}",
    )


def _spawn_paint() -> None:
    try:
        os.startfile("ms-paint:")
        log_event("INFO", "그림판 os.startfile('ms-paint:') 실행 완료")
        time.sleep(2.0)
        if _is_process_running("mspaint.exe"):
            return
        log_event("WARNING", "ms-paint: 실행 후 mspaint.exe 미확인, WindowsApps 경로 폴백 시도")
    except Exception:
        log_event(
            "WARNING",
            f"os.startfile('ms-paint:') 실패, WindowsApps 경로 폴백 시도:\n{traceback.format_exc()}",
        )
    fallback_exe = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WindowsApps\mspaint.exe")
    if not os.path.isfile(fallback_exe):
        fallback_exe = "mspaint.exe"
    _run_schtasks(f'"{fallback_exe}"')


def _spawn_target(target: str, args: list[str] | None = None) -> None:
    if target == "ms-paint:":
        _spawn_paint()
        return
    if target == "explorer.exe" and args:
        tr_cmd = f'explorer.exe "{args[0]}"'
    elif target.lower().endswith(".lnk"):
        tr_cmd = f'cmd.exe /c start "" "{target}"'
    else:
        arg_str = " ".join(f'"{a}"' for a in (args or []))
        tr_cmd = f'"{target}" {arg_str}'.strip()
    _run_schtasks(tr_cmd)


def _resolve_antigravity_ide() -> tuple[str, list[str]] | None:
    candidates = [
        r"%LOCALAPPDATA%\Programs\Antigravity IDE\Antigravity IDE.exe",
        r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\Antigravity IDE\Antigravity IDE.lnk",
        r"%USERPROFILE%\Desktop\Antigravity IDE.lnk",
        r"%LOCALAPPDATA%\agy\bin\agy.exe",
    ]
    target = (
        _find_first_file(candidates)
        or _find_shortcut(("antigravity ide",))
        or shutil.which("agy.exe")
    )
    log_event("INFO", f"경로 탐색[앤티그래비티 IDE]: target={target}")
    return (target, []) if target else None


def _resolve_antigravity() -> tuple[str, list[str]] | None:
    candidates = [
        r"%LOCALAPPDATA%\Programs\antigravity\Antigravity.exe",
        r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\Antigravity.lnk",
        r"%USERPROFILE%\Desktop\Antigravity.lnk",
    ]
    target = _find_first_file(candidates) or _find_shortcut(
        ("antigravity",), exclude=("ide",)
    )
    log_event("INFO", f"경로 탐색[앤티그래비티 2.0]: target={target}")
    return (target, []) if target else None


def _resolve_pycharm() -> tuple[str, list[str]] | None:
    checked: list[str] = []
    patterns = [
        r"C:\Program Files\JetBrains\PyCharm*\bin\pycharm64.exe",
        r"C:\Program Files\JetBrains\PyCharm*\bin\pycharm.exe",
        r"C:\Program Files (x86)\JetBrains\PyCharm*\bin\pycharm64.exe",
        r"%LOCALAPPDATA%\JetBrains\Toolbox\apps\PyCharm*\*\bin\pycharm64.exe",
        r"%LOCALAPPDATA%\Programs\PyCharm*\bin\pycharm64.exe",
    ]
    target = (
        _find_first_glob(patterns, checked)
        or shutil.which("pycharm64.exe")
        or _find_shortcut(("pycharm", "파이참"), checked=checked)
    )
    log_event("INFO", f"경로 탐색[파이참]: target={target}, checked={checked}")
    return (target, []) if target else None


def _resolve_chrome() -> tuple[str, list[str]] | None:
    target = _find_first_file(
        [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe",
        ]
    ) or shutil.which("chrome.exe")
    log_event("INFO", f"경로 탐색[구글 크롬]: target={target}")
    return (target, []) if target else None


def _resolve_mybox() -> tuple[str, list[str]]:
    if not (_is_process_running("NDrive.exe") or _is_process_running("NDSync.exe")):
        target = _find_first_file(
            [
                r"C:\Program Files\Naver\Naver MYBOX\NDrive.exe",
                r"C:\Program Files\Naver\Naver MYBOX\NDSync.exe",
                r"C:\Program Files (x86)\Naver\Naver MYBOX\NDrive.exe",
                r"C:\Program Files (x86)\Naver\Naver MYBOX\NDSync.exe",
            ]
        ) or _find_shortcut(("네이버 mybox 탐색기", "naver mybox", "mybox"))
        if target:
            log_event("INFO", f"경로 탐색[네이버 마이박스]: target={target}")
            return (target, [])
    fallback = ("explorer.exe", ["N:\\"]) if os.path.exists("N:\\") else ("explorer.exe", [])
    log_event("INFO", f"경로 탐색[네이버 마이박스]: fallback={fallback}")
    return fallback


APP_SPECS = [
    (
        "파이참",
        ("파이참", "pycharm"),
        _resolve_pycharm,
        ("pycharm64.exe", "pycharm.exe"),
        "상훈님, 파이참 프로그램을 찾지 못했습니다. 로그를 확인해 주세요.",
    ),
    (
        "앤티그래비티 IDE",
        ("앤티그래비티 ide", "antigravity ide", "ide"),
        _resolve_antigravity_ide,
        ("Antigravity IDE.exe", "agy.exe"),
        None,
    ),
    (
        "앤티그래비티 2.0",
        ("앤티그래비티 2.0", "앤티그래비티"),
        _resolve_antigravity,
        ("Antigravity.exe",),
        None,
    ),
    (
        "구글 크롬",
        ("구글 브라우저", "크롬", "chrome", "구글"),
        _resolve_chrome,
        ("chrome.exe",),
        None,
    ),
    (
        "네이버 마이박스",
        ("네이버 마이박스", "마이박스", "mybox"),
        _resolve_mybox,
        ("NDrive.exe", "NDSync.exe", "explorer.exe"),
        None,
    ),
    (
        "파일 탐색기",
        ("파일 탐색기", "탐색기"),
        lambda: ("explorer.exe", ["shell:MyComputerFolder"]),
        ("explorer.exe",),
        None,
    ),
    (
        "메모장",
        ("메모장",),
        lambda: ("notepad.exe", []),
        ("notepad.exe",),
        None,
    ),
    (
        "그림판",
        ("그림판",),
        lambda: ("ms-paint:", []),
        ("mspaint.exe",),
        None,
    ),
]


IDE_TOKENS = ("ide", "아이디이", "아이디")


def _match_apps(cmd: str) -> list[tuple]:
    remaining = cmd.lower()
    matched: list[tuple[int, tuple]] = []

    for spec in APP_SPECS:
        name, keywords, *_ = spec
        if name == "앤티그래비티 IDE":
            m_ide = re.search(r"(?<![a-z])ide(?![a-z])", remaining)
            if (
                "앤티그래비티 ide" in remaining
                or "antigravity ide" in remaining
                or m_ide is not None
            ):
                pos = (
                    remaining.find("앤티그래비티")
                    if "앤티그래비티" in remaining
                    else (
                        remaining.find("antigravity")
                        if "antigravity" in remaining
                        else m_ide.start()
                    )
                )
                matched.append((pos, spec))
                for tok in ("앤티그래비티 ide", "antigravity ide", "앤티그래비티", "antigravity"):
                    remaining = remaining.replace(tok, " ")
                remaining = re.sub(r"(?<![a-z])ide(?![a-z])", " ", remaining)
            continue

        positions = [remaining.find(k) for k in keywords if k in remaining]
        if positions:
            matched.append((min(positions), spec))
            for k in keywords:
                remaining = remaining.replace(k, " ")

    matched.sort(key=lambda item: item[0])
    return [spec for _, spec in matched]


def launch_app(cmd: str) -> bool:
    global last_launched_app
    apps = _match_apps(cmd)
    if not apps:
        return False
    target_apps = apps if ("모두 실행" in cmd or "전부 실행" in cmd) else apps[:1]
    for name, _, resolver, proc_names, fail_msg in target_apps:
        log_event("INFO", f"의도 분류: APP={name} (cmd={cmd!r})")
        resolved = resolver()
        if resolved is None:
            log_event("WARNING", f"프로그램 경로 미발견: {name}")
            speak(fail_msg or f"상훈님, {name} 설치 경로를 찾지 못했습니다.")
            continue
        target, args = resolved
        try:
            _spawn_target(target, args)
            running = [p for p in proc_names if _is_process_running(p)]
            log_event(
                "INFO",
                f"tasklist 확인 결과: {name}, target={target}, expected={proc_names}, running={running}",
            )
            if running:
                last_launched_app = name
                log_event("INFO", f"최근 실행 프로그램 기록: last_launched_app={last_launched_app}")
                speak(f"알겠습니다. {name} 프로그램 실행합니다.")
            else:
                log_event(
                    "WARNING",
                    f"프로세스 미확인: {name}, expected={proc_names}, target={target}",
                )
                speak(f"상훈님, {name} 실행 후 프로세스가 확인되지 않았습니다.")
        except Exception:
            log_event("ERROR", f"프로그램 실행 실패: {name}\n{traceback.format_exc()}")
            speak(fail_msg or f"상훈님, {name} 설치 경로를 찾지 못했습니다.")
    return True


def _close_explorer_windows() -> bool:
    ps_script = (
        "$wins = @((New-Object -ComObject Shell.Application).Windows()); "
        "if ($wins.Count -eq 0) { exit 2 }; "
        "$wins | ForEach-Object { $_.Quit() }"
    )
    res = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", ps_script],
        capture_output=True,
        text=True,
        errors="ignore",
        timeout=5,
    )
    log_event(
        "INFO",
        f"파일 탐색기 창 닫기 (rc={res.returncode}): stdout={res.stdout.strip()!r}, stderr={res.stderr.strip()!r}",
    )
    return res.returncode == 0


def close_app(cmd: str, in_followup: bool = False) -> bool:
    apps = _match_apps(cmd)
    if not apps and in_followup and last_launched_app:
        apps = [spec for spec in APP_SPECS if spec[0] == last_launched_app]
        if apps:
            log_event(
                "INFO",
                f"생략형 종료 대상 매핑: last_launched_app={last_launched_app} (cmd={cmd!r})",
            )
    if not apps:
        return False
    force = "강제 종료" in cmd
    target_apps = apps if ("모두 종료" in cmd or "전부 종료" in cmd) else apps[:1]
    for name, _, _, proc_names, _ in target_apps:
        log_event("INFO", f"의도 분류: CLOSE_APP={name}, force={force} (cmd={cmd!r})")
        if name == "파일 탐색기":
            try:
                if _close_explorer_windows():
                    speak("알겠습니다. 파일 탐색기 프로그램 종료합니다.")
                else:
                    speak("상훈님, 파일 탐색기 프로그램은 현재 실행 중이 아닙니다.")
            except Exception:
                log_event("ERROR", f"파일 탐색기 종료 실패:\n{traceback.format_exc()}")
                speak("상훈님, 파일 탐색기 프로그램은 현재 실행 중이 아닙니다.")
            continue

        kill_targets = [p for p in proc_names if p.lower() != "explorer.exe"]
        running = [p for p in kill_targets if _is_process_running(p)]
        if not running:
            log_event("INFO", f"종료 대상 미실행: {name}, checked={kill_targets}")
            speak(f"상훈님, {name} 프로그램은 현재 실행 중이 아닙니다.")
            continue

        for proc in running:
            tk_cmd = ["taskkill", *(["/F"] if force else []), "/IM", proc]
            res = subprocess.run(
                tk_cmd, capture_output=True, text=True, errors="ignore", timeout=5
            )
            log_event(
                "INFO" if res.returncode == 0 else "WARNING",
                f"taskkill {proc} (force={force}, rc={res.returncode}): stdout={res.stdout.strip()!r}, stderr={res.stderr.strip()!r}",
            )
        speak(f"알겠습니다. {name} 프로그램 종료합니다.")
    return True


X_URL = "https://x.com"
X_LAUNCH_VERBS = ("실행", "열어", "켜", "띄워", "띄어")
JAEBEOL_URL = "https://sumokto-agent-5plu.netlify.app"
JAEBEOL_DIRECT_PHRASES = (
    "재벌",
    "제벌",
    "재벌이",
    "수목토",
)
JAEBEOL_KEYWORDS = ("재벌", "제벌", "재벌이", "수목토")
JAEBEOL_ACTION_HINTS = ("웹사이트", "웹", "사이트", "실행", "열어", "켜", "띄워", "띄어")
CHEONSA_KPOP_URL = "https://www.youtube.com/watch?v=hqpJ9JUgZ2U&list=PLeurASsidfyw"
CHEONSA_TOPICS = ("k-pop", "k pop", "케이팝", "케이 팝", "팝", "음악", "노래", "춤")
CHEONSA_PLAY_VERBS = ("들려", "틀어", "재생", "켜", "열어")


def is_open_x_command(cmd: str) -> bool:
    cmd_lower = cmd.lower()
    has_x = ("엑스" in cmd_lower) or (
        re.search(r"(?<![a-z])x(?![a-z])", cmd_lower) is not None
    )
    has_verb = any(v in cmd_lower for v in X_LAUNCH_VERBS)
    return has_x and has_verb


def is_open_jaebeol_command(cmd: str) -> bool:
    cmd_lower = cmd.lower()
    if any(p in cmd_lower for p in JAEBEOL_DIRECT_PHRASES):
        return True
    if "제발" in cmd_lower and cmd_lower.strip(" \t\r\n,.!?…~") != "제발":
        return True
    has_name = any(k in cmd_lower for k in JAEBEOL_KEYWORDS)
    has_action = any(h in cmd_lower for h in JAEBEOL_ACTION_HINTS)
    return has_name and has_action


def is_play_cheonsa_kpop_command(cmd: str) -> bool:
    cmd_lower = cmd.lower()
    has_cheonsa = (
        ("천사" in cmd_lower and any(k in cmd_lower for k in CHEONSA_TOPICS))
        or ("천사와춤을" in cmd_lower)
    )
    has_play = any(v in cmd_lower for v in CHEONSA_PLAY_VERBS)
    return has_cheonsa and has_play


def is_open_url_command(cmd: str) -> bool:
    return (
        is_open_x_command(cmd)
        or is_open_jaebeol_command(cmd)
        or is_play_cheonsa_kpop_command(cmd)
    )


def _open_url_in_chrome(url: str, label: str, speak_msg: str, cmd: str) -> bool:
    global last_launched_app
    log_event("INFO", f'의도 분류: OPEN_URL(label={label}, url="{url}") (cmd={cmd!r})')
    resolved = _resolve_chrome()
    if resolved is None:
        log_event("WARNING", f"크롬 경로 미발견, 기본 브라우저로 URL 열기: {url}")
        webbrowser.open(url)
        speak(speak_msg)
        return True
    chrome_path, _ = resolved
    try:
        _spawn_target(chrome_path, [url])
        last_launched_app = "구글 크롬"
        log_event("INFO", f'URL 실행 완료: target={chrome_path}, url="{url}"')
        speak(speak_msg)
    except Exception:
        log_event("ERROR", f"{label} URL 실행 실패:\n{traceback.format_exc()}")
        speak(f"상훈님, 구글 크롬으로 {label}을 여는 중 오류가 발생했습니다.")
    return True


def open_url_command(cmd: str) -> bool:
    if is_open_x_command(cmd):
        return _open_url_in_chrome(
            X_URL, "엑스", "알겠습니다. 상훈님, 구글 크롬으로 엑스를 열겠습니다.", cmd
        )
    if is_open_jaebeol_command(cmd):
        return _open_url_in_chrome(
            JAEBEOL_URL,
            "재벌 웹사이트",
            "알겠습니다. 상훈님, 구글 크롬으로 재벌 웹사이트를 열겠습니다.",
            cmd,
        )
    if is_play_cheonsa_kpop_command(cmd):
        return _open_url_in_chrome(
            CHEONSA_KPOP_URL,
            "천사 K-Pop",
            "알겠습니다. 상훈님, 천사 K-Pop 음악을 재생하겠습니다.",
            cmd,
        )
    return False


def classify_and_run(cmd: str, in_followup: bool = False) -> bool:
    cmd_lower = cmd.lower()
    if any(k in cmd_lower for k in CLOSE_VERBS) and close_app(
        cmd, in_followup=in_followup
    ):
        return True
    if open_url_command(cmd):
        return True
    if launch_app(cmd):
        return True
    for keywords, action in INTENT_RULES:
        if any(k in cmd_lower for k in keywords):
            log_event("INFO", f"의도 분류: INTENT={keywords[0]} (cmd={cmd!r})")
            action()
            return False
    log_event("INFO", f"의도 분류: LLM(Ollama) (cmd={cmd!r})")
    ask_jarvis(cmd)
    return False


def alarm_worker() -> None:
    done_day = ""
    while True:
        now = datetime.datetime.now()
        today = now.strftime("%Y-%m-%d")
        if now.strftime("%H:%M") == ALARM_TIME and done_day != today:
            done_day = today
            briefing()
        time.sleep(20)


def warmup_ollama() -> None:
    payload = json.dumps(
        {
            "model": OLLAMA_MODEL,
            "messages": [{"role": "user", "content": "안녕"}],
            "options": {"num_predict": 1, "num_ctx": 2048},
            "keep_alive": OLLAMA_KEEP_ALIVE,
            "stream": False,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            resp.read()
        log_event("INFO", f"Ollama 워밍업 완료 ({time.perf_counter() - t0:.2f}s)")
    except Exception:
        log_event("WARNING", f"Ollama 워밍업 실패:\n{traceback.format_exc()}")


def normalize_stt_text(text: str) -> str:
    normalized = text
    for bad, good in STT_CORRECTIONS:
        if bad in normalized:
            normalized = normalized.replace(bad, good)
    normalized = re.sub(r"(?<!파이)참 프로", "파이참", normalized)
    if not any(p in normalized for p in PRICE_CONTEXT_HINTS):
        if re.fullmatch(r"\s*(?:8,?000|3,?000|1,?000)\s*[,.!?…~]*\s*", normalized):
            normalized = "파이참"
        else:
            normalized = re.sub(
                r"(?:8,?000|3,?000|1,?000)\s*%",
                "파이참",
                normalized,
            )
            normalized = re.sub(
                r"(?:8,?000|3,?000|1,?000)(?=\s*(?:프로그램|실행|종료|켜|꺼|닫아))",
                "파이참",
                normalized,
            )
    normalized = re.sub(r"(?<![a-z])ide(?![a-z])", "ide", normalized, flags=re.IGNORECASE)
    normalized = re.sub(
        r"(?<![a-z])(?:penti|ent|ant|nt|mt|at|앤티|엔티|텐티|덴티|안티)\s*(?:ide|id)(?![a-z])|(?<![a-z])(?:t\.i\.d|tid)(?![a-z])",
        "앤티그래비티 ide",
        normalized,
        flags=re.IGNORECASE,
    )
    normalized = re.sub(
        r"(?<![a-z])(?:ntgraft(?:\s*2\.0)?|mtlft(?:\s*2\.0)?|nt\.2\.0|nt\.010|nt\.0|mt-2\.0|(?:nt|mt|엔트|텐티|덴티|앤티|엔티|안티)\s*(?:2\.0|투))",
        "앤티그래비티 2.0",
        normalized,
        flags=re.IGNORECASE,
    )
    if not any(p in normalized for p in PRICE_CONTEXT_HINTS):
        if re.fullmatch(r"\s*2\.0\s*[,.!?…~]*\s*", normalized):
            normalized = "앤티그래비티 2.0"
        elif "2.0" in normalized and "앤티그래비티 2.0" not in normalized and (
            any(w in normalized for w in WAKE_WORDS)
            or any(h in normalized for h in IDE_TRIGGER_HINTS)
        ):
            normalized = re.sub(r"(?<!앤티그래비티 )2\.0", "앤티그래비티 2.0", normalized)
    normalized = re.sub(
        r"(?<![a-z])id(?![a-z])",
        "앤티그래비티 ide",
        normalized,
        flags=re.IGNORECASE,
    )
    normalized = re.sub(
        r"(?<!앤티그래비티 )(?<![a-z])ide(?![a-z])",
        "앤티그래비티 ide",
        normalized,
        flags=re.IGNORECASE,
    )
    normalized = re.sub(r"파일\s*탐색(?!기)", "파일 탐색기", normalized)
    if "파일 탐색기" in normalized and "사용" in normalized:
        normalized = normalized.replace("사용", "실행시켜줘")
    if any(h in normalized for h in CLOSE_CONTEXT_HINTS) or _match_apps(normalized):
        if _match_apps(normalized):
            if "뇌조" in normalized:
                normalized = normalized.replace("뇌조", "띄워줘")
            if "렌즈오" in normalized:
                normalized = normalized.replace("렌즈오", "실행시켜줘")
        for bad in CLOSE_STT_ERRORS:
            if bad in normalized:
                normalized = normalized.replace(bad, "종료")
    if normalized != text:
        log_event("INFO", f"STT 교정: {text!r} -> {normalized!r}")
    return normalized


def is_direct_app_command(text: str) -> bool:
    return is_open_url_command(text) or bool(_match_apps(text))


def transcribe_audio(
    rec: sr.Recognizer, aud: sr.AudioData, whisper_model: WhisperModel | None
) -> str:
    if whisper_model is not None:
        t0 = time.perf_counter()
        try:
            wav_io = io.BytesIO(aud.get_wav_data(convert_rate=16000, convert_width=2))
            segments, _ = whisper_model.transcribe(
                wav_io,
                language="ko",
                task="transcribe",
                vad_filter=True,
                beam_size=5,
                condition_on_previous_text=False,
                initial_prompt=WHISPER_INITIAL_PROMPT,
            )
            text = " ".join(seg.text.strip() for seg in segments if seg.text).strip()
            elapsed = time.perf_counter() - t0
            log_event("INFO", f"STT[faster-whisper] ({elapsed:.2f}s): {text!r}")
            if len(text) >= 2:
                return text
        except Exception:
            log_event("WARNING", f"STT[faster-whisper] 실패:\n{traceback.format_exc()}")
    t1 = time.perf_counter()
    text = rec.recognize_google(aud, language="ko-KR")
    log_event("INFO", f"STT[recognize_google] ({time.perf_counter() - t1:.2f}s): {text!r}")
    return text


def strip_wake_words(text: str, wake_words_sorted: list[str]) -> str:
    q = text
    for w in wake_words_sorted:
        q = q.replace(w, "")
    q = re.sub(r"^(?:의|에|아|야|요|어)(?=[\s,.!?…~]|$)", "", q)
    while True:
        prev = q
        q = q.strip(" \t\r\n,.!?…~")
        q = re.sub(
            r"^(?:네|예|응|음|의|에|아|야|요|어|이|그|저)(?:[\s,.!?…~]+|$)", "", q
        )
        if q == prev:
            break
    q = q.strip(" \t\r\n,.!?…~")
    if len(q) == 1 and "가" <= q <= "힣":
        return ""
    return q


def main() -> None:
    log_event("INFO", "자비스 음성 비서 시작")
    threading.Thread(target=alarm_worker, daemon=True).start()
    threading.Thread(target=warmup_ollama, daemon=True).start()
    try:
        whisper_model: WhisperModel | None = WhisperModel(
            WHISPER_MODEL_SIZE, device="cpu", compute_type="int8"
        )
        log_event("INFO", f"WhisperModel 로드 완료: {WHISPER_MODEL_SIZE}")
    except Exception:
        log_event("ERROR", f"WhisperModel 로드 실패:\n{traceback.format_exc()}")
        whisper_model = None

    mic_names = sr.Microphone.list_microphone_names()
    log_event("INFO", f"마이크 장치 목록({len(mic_names)}): {mic_names}")
    rec = sr.Recognizer()
    rec.dynamic_energy_threshold = True
    rec.energy_threshold = 300
    rec.pause_threshold = 0.5
    rec.non_speaking_duration = 0.3
    mic = sr.Microphone()
    log_event("INFO", f"기본 마이크 인덱스: {mic.device_index}, 초기 energy_threshold={rec.energy_threshold}")

    active_until = 0.0
    wake_words_sorted = sorted(WAKE_WORDS, key=len, reverse=True)

    speak("상훈님, 자비스 음성 비서가 준비되었습니다. 필요하실 때 자비스라고 불러주세요.")
    time.sleep(0.3)
    with mic as src:
        rec.adjust_for_ambient_noise(src, duration=0.5)
    log_event("INFO", f"소음 기준값 측정 완료: energy_threshold={rec.energy_threshold:.2f}")

    while True:
        try:
            with mic as src:
                aud = rec.listen(src, timeout=5, phrase_time_limit=7)
            raw_heard = transcribe_audio(rec, aud, whisper_model)
            if not raw_heard:
                continue
            if (
                raw_heard.strip(" \t\r\n,.!?…~") in HALLUCINATION_PHRASES
                and not any(w in raw_heard for w in WAKE_WORDS)
            ):
                log_event("DEBUG", f"환각/무의미 발화 무시: {raw_heard!r}")
                continue
            heard = normalize_stt_text(raw_heard)
            now_ts = time.time()
            has_wake = any(w in heard for w in WAKE_WORDS)
            in_followup = now_ts < active_until
            direct_app = is_direct_app_command(heard)
            if has_wake or in_followup or direct_app:
                q = strip_wake_words(heard, wake_words_sorted)
                log_event(
                    "INFO",
                    f"호출어 판별: wake={has_wake}, followup={in_followup}, direct_app={direct_app}, cmd={q!r}",
                )
                ran_app = False
                if q:
                    ran_app = classify_and_run(q, in_followup=in_followup)
                else:
                    speak("네 상훈님, 말씀하세요.")
                active_until = time.time() + (
                    APP_FOLLOW_UP_SECONDS if ran_app else FOLLOW_UP_SECONDS
                )
            else:
                log_event("DEBUG", f"비활성 발화 무시: {heard!r}")
        except sr.WaitTimeoutError:
            log_event("DEBUG", "음성 수신 타임아웃 (5s)")
        except sr.UnknownValueError:
            log_event("DEBUG", "음성 인식 불가 (무음 또는 잡음)")
        except Exception:
            log_event("ERROR", f"메인 루프 예외:\n{traceback.format_exc()}")
            time.sleep(1)


if __name__ == "__main__":
    main()
