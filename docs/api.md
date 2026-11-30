# API

`validate_notes()`는 음표 목록을, `validate_semitones()`는 반음 이동 값을 검증합니다. `summarize_transposition()`은 변환 전후 음높이를 순서대로 짝지어 반환합니다. `create_score()`는 음표와 템포를 받아 MusicXML 문자열을 생성합니다. `save_score()`는 이 문자열을 새 `.musicxml` 파일에 저장하고 경로를 반환합니다. 나머지 함수는 호출하면 `NotImplementedError`가 발생합니다.

::: music_toolkit.core
    options:
      members:
        - validate_notes
        - load_audio
        - transcribe_notes
        - transpose_notes
        - summarize_transposition
        - create_score
        - save_score
        - validate_semitones
        - validate_audio_input
