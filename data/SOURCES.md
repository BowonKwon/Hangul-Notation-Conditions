# Source data · 원자료

The source data are not redistributed here. Obtain them at the versions below and place the files in one folder with the
subfolders shown; pass that folder to the tool as `--data`.
원자료는 이 저장소에 싣지 않는다. 아래 판으로 받아 한 폴더 아래에 표의 하위 폴더 이름으로 두고, 그 폴더를 도구의 `--data` 로 준다.

All five are CC BY 4.0. 다섯 모두 CC BY 4.0.

| Subfolder | Dataset | Version | Files used · SHA-256 |
|---|---|---|---|
| `phoible/` | PHOIBLE as CLDF — https://github.com/cldf-datasets/phoible (`cldf/`) | commit `5c477f1934f57b3c1a16168fadc08e83dbc03362` (2025-04-10) | `inventories.csv` `998cc5b434a44c898fbe0abf0b217f061da7f7b42c7bd0c007a0690f4ac7ccb2` · `parameters.csv` `dfb9564d9272bcdddbde29f5fe2f2188aa2a132d16d9f728f6401baf41bcc620` · `values.csv` `5557f4fcf52aaebe32c18cc2569b8d9daa75636ff8ddfa188c746db2c57855c3` |
| `wals/` | WALS as CLDF — https://github.com/cldf-datasets/wals (`cldf/`) | tag `v2020.6` | `languages.csv` `10e0742f158dadd4ef9484797ef7606a337306ee49a110a58c8e658826d3290e` · `values.csv` `2d672f80dbe8cf1839061af0301650bde60c326bbb486835c93ab7304b5b06cd` |
| `lexibank/` | Lexibank Analysed — https://github.com/lexibank/lexibank-analysed (`cldf/`) | tag `v2.2` | `languages.csv` `324471478232de35c6d2840abd1e56fa602ea3fa5038b7da9e9e272678b19e42` · `forms.csv.zip` `ec63a2ac7ea5da96c4b7ff3b1b75b0c5b5f181de9c153843d747b8b9ba2522df` |
| `glottolog/` | Glottolog as CLDF — https://github.com/glottolog/glottolog-cldf (`cldf/`) | tag `v5.4` | `languages.csv` `ecadbfd440f3d0c28182f676b7e49c6e38fd3d40774c7ae3d90bf28ca137fe90` · `values.csv` `f7f39813ed2ff80f71172a1f962b7ac19fb5306ac8aea55af168ad1219e330d7` |
| `abvd/` | ABVD as CLDF — https://github.com/lexibank/abvd (`cldf/`) | tag `v0.3` | `forms.csv` `d9fd41f1fef9d7dd5e68a388b94b623d369a3e465033c389ee1724d052080dcd` |

Citations are on the site's Sources page. The READMEs of WALS, Lexibank, Glottolog and ABVD ask that the release used also be cited by its DOI; this edition does not give those DOIs, so please check the release page of each repository.
인용은 사이트의 「출처」 면에 있다. WALS · Lexibank · Glottolog · ABVD 의 안내문은 쓴 판의 DOI 로도 인용해 달라고 요청한다. 이 판에는 그 DOI 를 싣지 않았으니 각 저장소의 릴리스 면에서 확인해 주기 바란다.

The versions above record how the files were obtained; that the files received are identical to those releases cannot be proven from this repository alone. The files actually used are fixed by the hashes.
위의 판은 받은 경로의 기록이다. 받은 파일이 그 판과 같다는 것은 이 저장소의 자료만으로 증명되지 않는다. 실제로 쓴 파일은 해시로 고정했다.

## This edition · 이 판

| File | SHA-256 |
|---|---|
| `hangul-conditions-ed1.tsv` | `3e50c67be1d41840df289564f8f987ef064c5d622a71d6443625519135d9f61d` |
| `summary.json` | `c94deab0e8aa245e10b26f392774c84b2fafda7d228bba4b0a0e61e855a9bf52` |
| `map-points.tsv` | `9f87c792ce384f49d8979a71fd37f6e13743be903d23531566e3b5a7a75fc674` |
| `code/hangul_fit.py` | `86a1cf089484acc932640e7c147cf0b57c5d05d93fa6830cd65338c827176a66` |

`python code/hangul_fit.py run --data DATA --out OUT --version x1c` writes `explore-axes.tsv` and `explore-summary.json`,
byte-identical to the two data files above. 위 명령이 만드는 두 파일은 위의 두 데이터 파일과 바이트 단위로 같다.

`map-points.tsv` (the coordinates behind the site's map) is written by the site generator, not by this command: for each row of the table it copies
`Latitude` and `Longitude` from Glottolog's `languages.csv` unchanged. 지도의 좌표 표 `map-points.tsv` 는 위 명령이 아니라 사이트 생성기가
만든다 — 표의 행마다 Glottolog `languages.csv` 의 `Latitude` · `Longitude` 를 바꾸지 않고 옮긴 것이다.

The repository's `.gitattributes` (`* -text`) keeps every file byte for byte, so these hashes also hold for a fresh clone.
저장소의 `.gitattributes`(`* -text`)가 모든 파일을 줄 끝 변환 없이 두므로, 새로 내려받은 사본에서도 위 해시가 맞는다.

## Bambara · 밤바라어 (site version 1.1.0)

| Dataset | Version | File · SHA-256 | License |
|---|---|---|---|
| UD_Bambara-CRB — https://github.com/UniversalDependencies/UD_Bambara-CRB | commit `5e3767b89003c3c6c4fc4acbb90fc11dcaed830d` | `bm_crb-ud-test.conllu` `2ddaf8eafa8adf310820f7f6438600a2d2d7f8747430f7796c479d40658ddb1d` | CC BY-SA 4.0 |
| Bamadaba — https://github.com/maslinych/bamadaba | commit `0e950f4ea9f23f4c138fe7958d14d6eb6e88f07d` (2019-12-06) | `bamadaba.txt` `ffbd273fb7f739838948754283f8c33f64ce5d1e38629c600f4da21e0284496b` | CC BY-NC-SA 3.0 FR (stated on https://cormand.huma-num.fr/bamadaba.html; the repository carries no license file) |
| Sejong notation edition 3.2 — https://github.com/BowonKwon/Legal-Language-Handbooks (`sejong/data/`) | last changed in commit `4d712be` | `mapping.csv` `58ff621d01355b4d4534790b04ca402a920642a9d5ee0abf6e61261485f924ca` | CC BY 4.0 |

`python code/hangul_bambara.py run --ud … --bamadaba … --mapping … --out OUT_SEG --layer seg` (and `--out OUT_TONE
--layer tone`) writes `results-ud/` and `results-bamadaba/`. Their TSV files are byte-identical to those in
`data/bambara-ud/` and `data/bambara-bamadaba/` (`segmental/` and `tone/`). `metrics.json` has the same values; only its
`inputs` field differs, since it records the input paths as given and the hash of the tool file as run (the repository
copies keep file names only, and the hash of the tool that produced them — see the table below). On Windows the tool
writes `metrics.json` with CRLF line endings; the repository copies use LF. The tool's one-line `LICENSE.txt` is not the
bilingual notice kept in each data folder of this repository. The tool also writes a `predictions.json` for each layer
(the segmental one holds values from both samples); neither is included, and the method page gives the judgments and summary values in its prediction table.
위 명령이 쓰는 TSV 파일은 `data/bambara-ud/` · `data/bambara-bamadaba/` 의 파일과 바이트 단위로 같다. `metrics.json` 은 값이
같고 `inputs` 칸만 다르다. 그 칸에는 넘겨준 입력 경로와 실제로 돌린 도구 파일의 해시가 적히는데, 저장소 사본은 파일 이름만
남겼고 해시는 그 사본을 만든 도구의 것이다(아래 표). Windows 에서는 `metrics.json` 의 줄 끝이 CRLF 로 나오고, 저장소 사본은
LF 다. 도구가 쓰는 한 줄짜리 `LICENSE.txt` 는 이 저장소의 자료 폴더마다 둔 두 언어 고지와 다르다. 도구는 층마다
`predictions.json` 을 쓰고 분절층의 것에는 두 표본의 값이 들어간다. 두 파일은 싣지 않았고, 판정과 요약값은 방법 면의 예측 표에 있다.

| File | SHA-256 |
|---|---|
| `code/hangul_bambara.py` (this repository) | `9db91d0d95890e5c8a55e2cbbc8ccbe1de473a2d6f7ec07804b727aef05af216` |
| tool as run for `segmental/` (hash in its `metrics.json`) | `f8e18505db6f7880f3c98a585c39c95c932e3547ed5d14f619af592cd19dace7` |
| tool as run for `tone/` (hash in its `metrics.json`) | `ab7e819ba325c5147b61844cb3aa82b0ec7e3feb0888fea68bc3c933f6338234` |

The published tool differs from the file that was run in its header description, in comments that named internal
documents or work labels, and in the wording of a few prediction notes written to `predictions.json`; the computation
is unchanged. The tool that produced `segmental/` is an earlier state of the same file; the published tool reproduces
the TSV files of both layers byte for byte, and the values of `metrics.json` (checked when this version was built).
공개한 도구는 실제로 돌린 파일과 머리 설명, 내부 문서 · 작업 표시를 가리키던 주석, `predictions.json` 에 쓰는 판정 설명 문구
몇 곳만 다르고 계산은 같다. `segmental/` 을 만든 도구는 같은 파일의 앞 상태이며, 공개한 도구가 두 층의 TSV 파일을 바이트
단위로, `metrics.json` 의 값을 그대로 다시 만든다(이 판을 만들 때 확인했다).
