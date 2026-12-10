# MelodifyAI

짧은 악기 연주의 음표 추출과 조 변환을 목표로 개발 중인 Python 라이브러리입니다.

> 개발 중인 프로젝트입니다.

## 1. What it does

MelodifyAI는 악기를 배우는 학생과 취미 연주자가 짧은 연주를 채보하고 원하는 음높이로 옮기는 데 사용하는 Python 라이브러리입니다. 단일 악기의 모노 WAV에서 음표를 추출해 반음 단위로 옮기고 MusicXML로 저장합니다.

### 핵심 기능과 처리 순서

1. **음원 입력 및 검증:** 사용자가 제공하는 30초 이내의 단일 악기 모노 WAV 파일을 읽고 입력 조건을 확인합니다. 원본 파일은 변경하지 않습니다.
2. **음표 추출:** 연주에서 음의 높이와 시작·종료 시간을 추정합니다. 한 악기에서 동시에 연주된 화음도 추정합니다.
3. **음표와 반음 값 검증:** 음표의 MIDI 음높이와 시간을 확인하고, 조 변환에 사용할 반음 이동 값이 올바른지 검사합니다.
4. **조 변환:** 모든 음표를 사용자가 지정한 반음 수만큼 이동합니다. 예를 들어 도·미·솔 화음을 두 반음 올리면 레·파♯·라가 됩니다. 이 기능은 음원에서 원래 조를 자동 판별하는 기능과 구분됩니다.
5. **악보 생성과 저장:** 변환된 음표를 템포에 맞춰 8분음표 단위로 정리하고 MusicXML 파일로 저장합니다. 기존 파일과 이름이 겹치면 `FileExistsError`가 발생합니다.
6. **샘플 웹:** 별도 저장소에서 라이브러리를 설치해 호출하고, WAV 업로드·반음 선택·결과 다운로드 흐름을 제공합니다.

### 사용 예시

[샘플 웹](https://melodifyai-web.vercel.app/)에서 피아노 화음 예제를 선택하고 `+2`로 변환하면 레4·파♯4·라4가 담긴 MusicXML 파일을 내려받을 수 있습니다.

### 지원 범위와 한계

- 첫 버전은 단일 악기 모노 WAV와 30초 이내의 음원을 대상으로 합니다. 여러 악기가 섞인 음원에서 악기를 분리하는 기능, 영상 링크 입력과 악보 이미지 인식은 범위 밖입니다.
- 녹음 상태와 겹친 음에 따라 채보 오류가 발생할 수 있습니다. 8분음표 단위로 정리할 때 원래 연주 시점과 차이가 생길 수 있으므로 사용자가 결과를 직접 확인해야 합니다.
- Python 3.12의 Ubuntu·macOS·Windows 환경에서 WAV→MusicXML 변환을 검증했습니다.

## 2. Installation

Python 3.12 가상환경을 활성화한 뒤, 최신 소스를 복제하고 채보 의존성과 함께 설치합니다.

```bash
git clone https://github.com/subin-tech/pink.git
cd pink
python -m pip install -e ".[transcription]"
```

[TestPyPI 0.1.0](https://test.pypi.org/project/music-toolkit/0.1.0/)은 초기 시험 배포본입니다. 아래 전체 예제는 이 저장소에서 설치한 버전을 사용합니다.

## 3. Quick start

저장소 루트에서 Python을 열고 다음 예제를 실행합니다. 예제는 피아노 화음을 두 반음 올려 새 파일에 저장합니다.

```python
from music_toolkit.core import (
    create_score,
    load_audio,
    save_score,
    transcribe_notes,
    transpose_notes,
)

samples, sample_rate = load_audio("tests/fixtures/piano-c-major.wav")
notes = transcribe_notes(samples, sample_rate)
transposed = transpose_notes(notes, 2)
print(save_score(create_score(transposed), "transposed.musicxml"))
```

출력된 `transposed.musicxml`을 악보 편집기에서 열 수 있습니다. 같은 이름의 파일이 이미 있으면 다른 경로를 지정합니다. 변환 전후의 MIDI 음높이를 비교하려면 `summarize_transposition(notes, transposed)`를 호출합니다.


## 4. Dependencies

`validate_notes()`, `summarize_transposition()`, `create_score()`는 Python 표준 라이브러리만 사용합니다. `transcribe_notes()`는 NumPy(BSD-3-Clause), SciPy(BSD-3-Clause), ONNX Runtime(MIT)과 Spotify의 [Basic Pitch 모델](https://github.com/spotify/basic-pitch/tree/v0.4.0)(Apache-2.0)을 사용합니다. 모델은 패키지에 포함됩니다. 저장소 루트에서 `python -m pip install -e ".[transcription]"`을 실행하면 채보 의존성이 설치됩니다. macOS의 Python 3.10과 3.12에서 채보를 검증했습니다.

## 5. Tests

가상환경을 활성화한 뒤 저장소 루트에서 아래 명령을 실행합니다.

```bash
python -m pip install -e ".[transcription]" pytest
python -m pytest
```

음원 입력과 오류 처리, 음표·반음 값 검증, 단음·화음 채보, 조옮김과 요약, MusicXML 생성·저장을 검증합니다. 통합 테스트는 CC0 피아노 WAV를 두 반음 올려 저장한 MusicXML과 원본 WAV를 확인합니다. GitHub Actions는 Ubuntu·macOS·Windows에서 Python 3.12로 같은 테스트를 실행하도록 설정돼 있습니다.


## 6. Documentation

- [문서 사이트](https://subin-tech.github.io/pink/)
- [API 문서](https://subin-tech.github.io/pink/api/)
- [프로젝트 제안서](docs/proposal.md)
- [샘플 웹](https://melodifyai-web.vercel.app/) · [샘플 웹 소스](https://github.com/gosu1/melodifyai-web) (팀원용)

## 7. Release

- 공개 시험 배포본은 [TestPyPI 0.1.0](https://test.pypi.org/project/music-toolkit/0.1.0/)입니다.
- `0.2.0`은 WAV 채보·조옮김·MusicXML 저장 기능을 담은 배포 준비 버전입니다. PR의 [Package and release](https://github.com/subin-tech/pink/actions/workflows/release.yml) 실행에서 검증한 wheel과 소스 배포본을 받을 수 있습니다.
- 병합 후 Actions의 **Package and release → Run workflow**에서 `main`과 배포 대상을 선택합니다. `github`는 [GitHub Releases](https://github.com/subin-tech/pink/releases)에 파일을 올리고, `testpypi`와 `pypi`는 각 패키지 저장소에 올립니다.
- TestPyPI와 PyPI에는 각각 Trusted Publisher를 등록합니다. 배포 이름은 `melodifyai-music-toolkit`이고 Python에서 가져올 때는 `music_toolkit`을 사용합니다. GitHub 소유자는 `subin-tech`, 저장소는 `pink`, 워크플로 파일은 `release.yml`, 환경 이름은 각각 `testpypi`와 `pypi`입니다. 저장소의 두 환경에서 배포 브랜치를 `main`으로 제한합니다.
- TestPyPI 배포 후 새 가상환경에서 `python -m pip install --index-url https://test.pypi.org/simple/ --no-deps "melodifyai-music-toolkit==0.2.0"`으로 배포본을 설치합니다. 이어 `python -m pip install --index-url https://pypi.org/simple/ numpy scipy onnxruntime`으로 채보 의존성을 설치하고 Quick start 예제를 실행합니다.
- PyPI 배포 후 별도의 새 가상환경에서 `python -m pip install "melodifyai-music-toolkit[transcription]==0.2.0"`으로 설치하고 같은 예제를 실행합니다.


## 8. Team

- 박수빈 — [@subin-tech](https://github.com/subin-tech)
- 박서준 — [@gosu1](https://github.com/gosu1)
- 최라엘 — [@lael0805-ctrl](https://github.com/lael0805-ctrl)
- 김은민 — [@kimmmon2](https://github.com/kimmmon2)
- 오준혁 — [@ojh2465](https://github.com/ojh2465)

이 README의 결정사항은 팀원들과 논의한 후 정했습니다.

협업 방법은 [팀 규칙](docs/team-rules.md)을 따릅니다. 팀원들은 Codex를 사용하며, PR마다 AI 사용 내역과 직접 확인한 내용을 기록합니다.

PR 하나에는 함수 하나 또는 변경 목적 하나를 담고, 변경 규모는 약 100줄을 기준으로 합니다. 코드 변경이 1,000줄을 넘을 정도로 크면 각 변경을 따로 검토할 수 있도록 여러 PR로 나눕니다.

## 9. License

[MIT License](LICENSE)를 사용합니다.
