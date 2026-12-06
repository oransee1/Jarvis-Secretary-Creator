<div align="center">

<img src="imsges/icon.png" alt="Jarvis Secretary Icon" width="140" />

# 🎙️ Jarvis Secretary Creator

**한국어 초고속 로컬 음성 비서 & PyQt6 데스크톱 콘트롤 위젯**

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![PyQt6](https://img.shields.io/badge/GUI-PyQt6-41CD52?style=flat-square&logo=qt&logoColor=white)](https://www.riverbankcomputing.com/software/pyqt/)
[![Faster-Whisper](https://img.shields.io/badge/STT-faster--whisper%20small-0EA5E9?style=flat-square)](https://github.com/SYSTRAN/faster-whisper)
[![Ollama](https://img.shields.io/badge/LLM-Ollama%20gemma4%3Ae4b-111827?style=flat-square)](https://ollama.com/)
[![Edge-TTS](https://img.shields.io/badge/TTS-edge--tts%20SunHiNeural-8B5CF6?style=flat-square)](https://github.com/rany2/edge-tts)

</div>

---

## ✨ 개요

**Jarvis Secretary Creator**는 Windows 환경에서 **완전 로컬 음성 인식(`faster-whisper`)**, **로컬 LLM 스트리밍 대화(`Ollama gemma4:e4b`)**, **자연스러운 한국어 음성 합성(`edge-tts`)**, 그리고 **PC 프로그램·웹사이트 제어**를 하나로 통합한 한국어 AI 음성 비서 프로젝트입니다.

콘솔 창 없이 바탕화면에서 `ON / OFF`로 즉시 제어할 수 있는 **초경량 PyQt6 미니 위젯(`jarvis_control.pyw`)**을 함께 제공합니다.

---

## 🏗️ 동작 아키텍처

```mermaid
flowchart LR
    A["🎤 마이크 입력<br/>SpeechRecognition"] --> B["🗣️ 로컬 STT<br/>faster-whisper (small / int8)<br/>실패 시 Google STT 폴백"]
    B --> C["🧹 오인식 교정<br/>normalize_stt_text<br/>strip_wake_words"]
    C --> D{"🧭 의도 분류<br/>classify_and_run"}
    D -->|"종료 / 실행"| E["🖥️ PC 앱 8종 제어<br/>schtasks / os.startfile / taskkill"]
    D -->|"URL / 음악"| F["🌐 Chrome 원클릭 실행<br/>X · 재벌 웹사이트 · 천사 K-Pop"]
    D -->|"날씨 · 시세 · 뉴스"| G["📡 실시간 API<br/>Open-Meteo · Upbit · 연합뉴스 RSS"]
    D -->|"일반 대화"| H["🧠 Ollama 스트리밍<br/>gemma4:e4b (keep_alive 60m)"]
    E & F & G & H --> I["🔊 문장 단위 큐 TTS<br/>edge-tts (ko-KR-SunHiNeural, +8%)"]
```

---

## 🚀 핵심 기능

### 1. 초고속 로컬 음성 인식 및 한국어 오인식 교정
- **`faster-whisper` (`small`, `device="cpu"`, `compute_type="int8"`)**: `vad_filter=True`, `beam_size=5`, `condition_on_previous_text=False`, `language="ko"` 설정으로 무음·잡음 환각을 억제하고 빠른 한국어 인식을 제공합니다.
- **호출어 및 연속 대화**: `"자비스"`, `"자비스야"`, `"자비스에"`, `"자비스의"`, `"헤이 자비스"` 감지 후 15초(앱 실행 시 30초) 동안 후속 대화를 연속 유지합니다.
- **구어체·발음 오인식 정규화 (`normalize_stt_text`)**: 실제 음성 인식 로그에서 자주 발생하는 발음 오인식(`파이참`, `앤티그래비티 2.0`, `앤티그래비티 IDE`, `파일 탐색기`, `재벌/수목토 웹사이트`, `종료` 등)을 사전 교정합니다.

### 2. PC 프로그램 8종 음성 실행 & 안전 종료
호출어 유효시간이 지났더라도 등록된 프로그램명과 실행/종료 의도가 감지되면 즉시 동작합니다.

| 프로그램 | 실행 방식 | 종료 방식 |
| :--- | :--- | :--- |
| **파이참 (PyCharm)** | `pycharm64.exe` / `pycharm.exe` / 시작 메뉴 `.lnk` 탐색 후 `schtasks` 실행 | `taskkill /IM pycharm64.exe` (강제 종료 시 `/F`) |
| **앤티그래비티 IDE** | `Antigravity IDE.exe` / 시작 메뉴·바탕화면 `.lnk` / `agy.exe` 전용 실행 | `taskkill /IM "Antigravity IDE.exe"` |
| **앤티그래비티 2.0** | `Antigravity.exe` / 전용 `.lnk` 실행 (`IDE`와 엄격 분리) | `taskkill /IM Antigravity.exe` |
| **구글 크롬** | `chrome.exe` 실행 | `taskkill /IM chrome.exe` |
| **네이버 마이박스** | `NDrive.exe` / `NDSync.exe` 실행 (실행 중이면 `N:\` 탐색기 오픈) | `taskkill /IM NDrive.exe` / `NDSync.exe` |
| **파일 탐색기** | `explorer.exe "shell:MyComputerFolder"` (내 PC 창 오픈) | PowerShell `Shell.Application` COM으로 열린 창만 닫기 (`explorer.exe` 프로세스 보호) |
| **메모장** | `notepad.exe` 실행 | `taskkill /IM notepad.exe` |
| **그림판** | Windows 11 `os.startfile("ms-paint:")` 우선 + `WindowsApps` 폴백 | `taskkill /IM mspaint.exe` |

> 💡 **생략형 종료 지원**: 직전에 실행한 프로그램(`last_launched_app`)을 기억해 후속 대화에서 `"종료해줘"`, `"닫아줘"`, `"꺼줘"`만 말해도 해당 프로그램을 바로 종료합니다.

### 3. 실시간 생활 정보, 브리핑 & 원클릭 웹 실행
- **대전 서구 날씨**: Open-Meteo 무료 API(위도 `36.3504`, 경도 `127.3845`) 기반 현재 기온·체감온도·날씨 상태·최저/최고 기온 안내.
- **업비트 시세 + 한국어 금액 독음**: `KRW-BTC`, `KRW-POL` 현재가를 `number_to_korean_won()`으로 변환해 `"육천오십일만육천원"`처럼 자연스럽게 읽어줍니다.
- **연합뉴스 RSS**: 주요 헤드라인 상위 3건 요약 안내.
- **07:45 모닝 브리핑**: 매일 오전 7시 45분 자동 알람(또는 `"브리핑"` 명령) 시 시간대별 인사 + 시각 + 날씨 + 시세 + 뉴스를 종합 안내합니다.
- **원클릭 웹 & 유튜브**:
  - `"엑스 열어줘"` → Chrome으로 `https://x.com`
  - `"재벌 웹사이트 열어줘"` / `"수목토 웹사이트 열어줘"` → Chrome으로 `https://sumokto-agent-5plu.netlify.app`
  - `"깃허브 열어줘"` → Chrome으로 `https://github.com`
  - `"천사 K-Pop 들려줘"` → Chrome으로 K-Pop 유튜브 플레이리스트 재생
  - `"천사 비지엠 틀어줘"` → Chrome으로 비지엠(BGM) 유튜브 플레이리스트 재생
  - `"천사 발라드 틀어줘"` → Chrome으로 발라드 유튜브 플레이리스트 재생

### 4. PyQt6 미니 데스크톱 위젯 (`jarvis_control.pyw`)
- **220 × 115px 다크 모던 카드**: 타이틀 바 없는 둥근 모서리(`#1E222A`), 드래그 이동 및 마지막 위치 저장(`jarvis_control_pos.json`), 단일 인스턴스(`QLocalServer`) 보장.
- **안전한 초기 `OFF` 시작**: 위젯을 실행해도 음성 비서가 자동으로 켜지지 않으며, **전원 켜기 / 끄기** 버튼으로 `voice_jarvis.py` 프로세스 트리를 콘솔 창 없이(`CREATE_NO_WINDOW`) 즉시 시작·종료합니다.

---

## 📁 프로젝트 구조

```text
Jarvis-Secretary-Creator/
├── voice_jarvis.py          # 음성 비서 메인 엔진 (STT · 의도 분류 · Ollama 스트리밍 · TTS · 앱 제어)
├── jarvis_control.pyw       # PyQt6 초경량 데스크톱 ON/OFF 콘트롤 위젯
├── docs/
│   └── 자비스 음성 비서 환경 설정 및 구축 매뉴얼.pdf
├── imsges/
│   └── icon.png             # 위젯 및 프로젝트 아이콘
└── .gitignore
```

---

## ⚡ 빠른 시작

### 사전 요구 사항
- Windows 10 / 11 + Python 3.10+
- [Ollama](https://ollama.com/) 로컬 실행 및 모델 준비:
  ```bash
  ollama pull gemma4:e4b
  ```
- 필수 Python 패키지:
  ```bash
  pip install PyQt6 faster-whisper edge-tts pygame SpeechRecognition pyaudio
  ```

### 실행 방법
- **위젯으로 실행 (권장 — 콘솔 창 없음):**
  ```powershell
  pythonw.exe jarvis_control.pyw
  ```
- **콘솔 모드로 직접 실행:**
  ```powershell
  python.exe -u voice_jarvis.py
  ```

---

## 📖 상세 매뉴얼

환경 구축 및 세부 설정 가이드는 [자비스 음성 비서 환경 설정 및 구축 매뉴얼.pdf](docs/자비스%20음성%20비서%20환경%20설정%20및%20구축%20매뉴얼.pdf)에서 확인할 수 있습니다.
