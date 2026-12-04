# Computation tool · 계산 도구

`hangul_fit.py` — standard library + numpy. MIT (see `LICENSE`).

```
python hangul_fit.py run --data DATA --out OUT --version x1c
```

`DATA` holds the source datasets as described in `../data/SOURCES.md`. `--version x1c` builds exploratory edition 1.
The tables of letter slots inside the tool are the common rows of the mapping table published by the Sejong notation site
(https://bowonkwon.github.io/Legal-Language-Handbooks/sejong/, `data/mapping.csv`, CC BY 4.0), extended by the processing
rules described on this site's Method page.

`DATA` 는 `../data/SOURCES.md` 대로 원자료를 둔 폴더다. `--version x1c` 가 탐색판 1 이다. 도구 안의 글자 칸 표는 세종 표기 사이트가
공개한 대응표(`data/mapping.csv`, CC BY 4.0)의 공통 행에, 이 사이트 「방법」 면의 처리 규칙을 더한 것이다.

Comments in the code are in Korean. 코드의 주석은 한국어다.

## `hangul_bambara.py`

Standard library only. MIT. Compares four notations of Bambara (see the site's Bambara pages).
표준 라이브러리만 쓴다. 밤바라어의 표기 넷을 견준다(사이트의 밤바라어 면).

```
python hangul_bambara.py run --ud bm_crb-ud-test.conllu --bamadaba bamadaba.txt --mapping mapping.csv --out OUT_SEG --layer seg
python hangul_bambara.py run --ud bm_crb-ud-test.conllu --bamadaba bamadaba.txt --mapping mapping.csv --out OUT_TONE --layer tone
```

The input files and their versions are listed in `../data/SOURCES.md`. On a Windows console that is not set to UTF-8, run it as
`python -X utf8 …` (the tool prints its predictions at the end).
입력 파일과 판은 `../data/SOURCES.md` 에 있다. UTF-8 이 아닌 Windows 콘솔에서는 `python -X utf8 …` 로 돌린다(끝에 예측을 화면에 찍는다).
