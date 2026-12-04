# Bambara result files · 밤바라어 결과 파일

`bambara-ud/` (CC BY-SA 4.0) and `bambara-bamadaba/` (CC BY-NC-SA 3.0 FR) each hold two subfolders, `segmental/`
(segmental layer, v1.0.1) and `tone/` (tone layer, v1). The files are the computation tool's output, unchanged, except
that the local paths in `metrics.json` are reduced to file names. Tab-separated, UTF-8. Column names and some values are
in Korean; they are glossed below.
`bambara-ud/`(CC BY-SA 4.0)와 `bambara-bamadaba/`(CC BY-NC-SA 3.0 FR)에 각각 `segmental/`(분절층 v1.0.1)와 `tone/`(성조층 v1)이
있다. 계산 도구가 쓴 파일 그대로이고, `metrics.json` 의 로컬 경로만 파일 이름으로 줄였다. 탭 구분, UTF-8.

The two samples are kept in separate folders because their licenses are incompatible; do not merge them into one file.
두 표본은 라이선스가 서로 맞지 않아 따로 둔다. 한 파일로 합치지 않는다.

## `sample.tsv`

| Column · 열 | Meaning · 뜻 |
|---|---|
| `표제형` (UD) / `표제어` (Bamadaba) | Lemma or headword after normalization (NFC, lower case, `.` and `-` removed) · 정규화한 표제형(NFC · 소문자 · `.` `-` 지움) |
| `토큰` (UD only) | Occurrences in the sample · 표본 안의 토큰 수 |
| `음절 수` | Phonological syllables, syllabic nasals included · 음운 음절 수(성절 비음 포함) |
| `R0` | Official romanization: the lemma with the four tone marks removed · 공식 로마자(성조 부호 넷만 지움) |
| `N` | N'Ko at feature level, not an N'Ko string: syllables separated by spaces; each is `onset|glide|vowel|L|~`, where `L` = long and `~` = nasal; `N` = syllabic nasal; `_woloso` marks an onset n/ɲ after a nasal vowel. In `tone/`, `|T…` adds the tone mark of each mora (`H` acute, `L` grave, `HL` circumflex, `LH` caron, `0` unmarked) · 은코 자질 열(은코 문자열이 아니다). 음절은 빈칸으로 나누고 `첫소리|활음|모음|L(긴 모음)|~(비음)`, `N` 은 성절 비음. `tone/` 에서는 `|T…` 에 모라마다의 부호 값 |
| `H0` · `H1` | Hangul notations (HTML: `<small>` marks small letters). In `tone/` they carry tone dots U+302E (one dot) and U+302F (two dots) · 한글안(HTML 조각 — `<small>` 은 작은 글자). `tone/` 에는 방점(U+302E 한 점 · U+302F 두 점) |
| `H0-1` · `H1-1` | The same in layer 1 (modern Hangul only, no dots) · 1층(현대 한글만, 방점 없음) |

## `pairs-real.tsv`

One line per notation and merged pair. 표기와 합류 쌍마다 한 줄.

| Column · 열 | Meaning · 뜻 |
|---|---|
| `표기` | Notation (`R0` `N` `H0` `H1` `H0-1` `H1-1`) |
| `문자열` | The shared string (for Hangul, compared after removing the `<small>` markup) · 같아진 글자열(한글안은 `<small>` 표시를 뗀 꼴로 비교) |
| `종 1` · `종 2` | The two lemmas · 두 표제형 |
| `원인` | What the two lemmas differ in · 두 표제형이 다른 것: `성조` tone · `길이` length · `비음` nasality · `모음 음질` vowel quality · `자음` consonant (glides included) · `둘 이상` two or more of these · `구조` different number of syllables |

## Other files · 다른 파일

| File · 파일 | Columns · 열 | Meaning · 뜻 |
|---|---|---|
| `filter-steps.tsv` | `단계` step, `토큰` tokens (UD) / `줄` lines (Bamadaba) | Items removed at each filtering step; the first line is the starting count · 거르기 단계마다 뺀 수, 첫 줄은 출발 수 |
| `dedup-marks.tsv` | `LEMMA` / `표제어`, `토큰` / `줄` | Lemmas in which a repeated identical mark was reduced to one · 같은 부호가 겹쳐 하나로 줄인 표제형 |
| `dropped-content-no-tone.tsv` (UD) | `표제형`, `토큰` | Lemmas with no tone mark that are not function words, removed · 성조 부호가 없고 기능어가 아니어서 뺀 표제형 |
| `render-errors.tsv` | `표제형` / `표제어`, (`토큰`), `까닭` reason | Words the Hangul notations cannot write; removed from every notation · 한글안으로 적지 못해 모든 표기에서 뺀 낱말 |
| `metrics.json` | — | All measures (see the method page). `inputs` gives each input file's name and SHA-256 · 모든 지표. `inputs` 는 입력 파일의 이름과 SHA-256 |

Keys in `metrics.json`: `merged_types` / `merged_tokens` (lemmas and tokens in merged pairs), `merged_tokens_ci95`
(95% interval, document resampling), `pairs`, `by_cause`, `reversible_types`, `M1prime_types` / `M1prime_tokens`
(blocks = syllables), `length_types` / `length_tokens` (`글자` letters, `덩이` blocks, `낱자` jamo, `코드 포인트` code points),
`substitution` (one-feature substitutions: `pairs`, `preserved` = kept apart, `render_error`), `gzng_reliance`,
`form_variation` (`치환 전` before / `치환 후` after converting the old convention), `doc_groups`, `filter_steps`.
`tokens` and `render_error.tokens` are `null` for Bamadaba, which has no frequencies. 사전 표본은 빈도가 없어 토큰 칸이 `null` 이다.
