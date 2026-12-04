"""Comparing notations of Bambara — computation tool.
밤바라어 표기 비교 — 계산 도구.

Reads the UD_Bambara-CRB test file (CoNLL-U), the Bamadaba dictionary (bamadaba.txt) and the mapping table of
Sejong notation edition 3.2 (mapping.csv), and writes, for each sample, the filtering steps, the sample with its
six notations, the merged pairs and the metrics (see the site's "Bambara — method and record" page).

  python hangul_bambara.py run --ud bm_crb-ud-test.conllu --bamadaba bamadaba.txt --mapping mapping.csv --out OUT_SEG --layer seg
  python hangul_bambara.py run --ud bm_crb-ud-test.conllu --bamadaba bamadaba.txt --mapping mapping.csv --out OUT_TONE --layer tone
  python hangul_bambara.py selftest --mapping mapping.csv

--layer seg = segmental layer (v1.0.1), --layer tone = tone layer (v1). Comments cite the sections of the rule
documents that were frozen before the computation (segmental layer 0-7, tone layer T1-T9); those documents are not
published, and the site's method page describes the rules. Comments and output labels are in Korean.
Standard library only.
"""
import argparse
import collections
import csv
import hashlib
import itertools
import json
import pathlib
import random
import re
import sys
import unicodedata

VERSION = "v1.0.1-seg"   # 분절층 v1 의 코드 오류 셋을 고친 판 — 규칙은 v1 그대로
TONE = False             # --layer tone 이면 True: 성조층
DOT1, DOT2 = "\u302e", "\u302f"
SEED, BOOT = 20261117, 2000                     # 지표 정의 「불확실성」
MAPPING_SHA = "58ff621d01355b4d4534790b04ca402a920642a9d5ee0abf6e61261485f924ca"   # 판 3.2 mapping.csv (분절층 5절)

# ── 글자 ──────────────────────────────────────────────────────────────
GRAVE, ACUTE, CIRC, CARON = "̀", "́", "̂", "̌"
TONE_MARKS = {GRAVE, ACUTE, CIRC, CARON}        # 분절층 1-2 의 3 · 3절
TV = {ACUTE: "H", GRAVE: "L", CIRC: "HL", CARON: "LH"}   # 성조층 T1: 모라의 부호 값(무표 = "0")


def tv(ms):
    vals = [TV[m] for m in ms if m in TV]
    return vals[0] if vals else "0"
VOWELS = set("aeɛioɔu")
CONS = {  # 분절층 2-1. 값 = 음소(mapping.csv 의 ipa 열 표기)
    "p": "p", "b": "b", "t": "t", "d": "d", "k": "k", "g": "ɡ", "f": "f", "s": "s", "z": "z", "h": "h",
    "m": "m", "n": "n", "ɲ": "ɲ", "ŋ": "ŋ", "l": "l", "c": "tʃ", "j": "dʒ", "r": "ɾ",
}
GLIDES = {"y": "j", "w": "w"}                   # 분절층 2-1 · 2-2 의 4
ALLOWED = set("abcdefghijklmnopqrstuvwxyz") | set("ɛɔɲŋ") | TONE_MARKS | {".", "-"}   # 1-2 의 3
FUNC_UPOS = {"ADP", "AUX", "PART", "CCONJ", "SCONJ", "DET", "PRON"}                   # 1-3


class RenderError(Exception):
    """규칙이 없어 렌더하지 못한 꼴(분절층 2-2 의 4 · 6, 5-3 의 2, 0절 구현 세부)."""


# ── 1-1 정규화 ──────────────────────────────────────────────────────────
def norm_lemma(lemma):
    """NFC · 소문자 · `.` 와 `-` 를 지운다. `-` 자리는 성조층(보류)에서만 쓰므로 v1 은 위치만 돌려준다."""
    s = unicodedata.normalize("NFC", lemma).lower()
    s = s.replace(".", "")
    hyph = [i for i, ch in enumerate(s.replace("-", "\x00")) if ch == "\x00"]
    return s.replace("-", ""), hyph


def units(s):
    """NFD 로 풀어 (기본 글자, 결합 부호 목록) 열로. 부호 없는 기본 글자 앞의 부호는 RenderError."""
    out = []
    for ch in unicodedata.normalize("NFD", s):
        if unicodedata.combining(ch):
            if not out:
                raise RenderError("첫 글자가 결합 부호")
            out[-1][1].append(ch)
        else:
            out.append([ch, []])
    return out


def dedupe_marks(us):
    """1-2 의 5: 같은 부호가 겹친 것은 하나로 줄인다. 줄였으면 True."""
    changed = False
    for u in us:
        if len(u[1]) != len(set(u[1])):
            seen = []
            for m in u[1]:
                if m not in seen:
                    seen.append(m)
            u[1][:] = seen
            changed = True
    return changed


def has_triple_vowel(us):          # 1-2 의 4 (정규화한 문자열 위에서 — 분절층 0절 ㉠)
    base = [u[0] for u in us]
    return any(base[i] in VOWELS and base[i] == base[i + 1] == base[i + 2] for i in range(len(base) - 2))


def two_tones_one_vowel(us):        # 1-2 의 5
    return any(len({m for m in u[1] if m in TONE_MARKS}) >= 2 for u in us)


def no_tone_at_all(us):             # 1-3: 모음과 성절 n 어디에도 성조 부호가 없음(0절 ㉡ — ń 의 부호도 성조 부호)
    return not any(m in TONE_MARKS for u in us for m in u[1])


# ── 2-2 음절 나누기(분절층) ─────────────────────────────────────────────
# 음절 = dict(on=자음 음소|None, gl='j'|'w'|None, v=모음, long=bool, nas=bool, N=False)  또는  dict(N=True)
def syllabify(norm):
    us = units(norm)
    for u in us:
        b, ms = u
        if b not in VOWELS and b not in CONS and b not in GLIDES:
            raise RenderError(f"2-1 표 밖 글자 {b!r}")
        if ms and b not in VOWELS and b != "n":
            raise RenderError(f"모음 · n 밖의 글자에 부호 {b!r}")     # 0절 ㉢
    base = [u[0] for u in us]
    n = len(base)
    isv = lambda i: 0 <= i < n and base[i] in VOWELS
    syl, i = [], 0
    # 2-2 의 3: 성절 비음 N
    if base == ["n"]:
        return [dict(N=True, t=(tv(us[0][1]),))]
    while i < n:
        b = base[i]
        if b == "n" and i == 0 and i + 1 < n and not isv(i + 1):
            syl.append(dict(N=True, t=(tv(us[i][1]),))); i += 1; continue
        # 첫소리
        on = gl = None
        if b in CONS:
            on = CONS[b]; i += 1
            if i < n and base[i] in GLIDES:
                gl = GLIDES[base[i]]; i += 1
        elif b in GLIDES:
            gl = GLIDES[b]; i += 1
        if not isv(i):
            # 자음 뒤에 모음이 없다: 비모음 n 은 앞 모음에서 이미 먹었으므로, 여기 오는 것은 규칙 밖의 잇달음
            raise RenderError("자음 잇달음 또는 모음 없는 자음: " + norm)       # 2-2 의 4 · 6, 0절 ㉣
        v = base[i]; tt = [tv(us[i][1])]; i += 1
        long = False
        if i < n and base[i] == v:                      # 2-2 의 1
            long = True; tt.append(tv(us[i][1])); i += 1
        nas = False
        cn = "0"
        if i < n and base[i] == "n" and not isv(i + 1):  # 2-2 의 2 (y · w 도 자음 — 0절 ㉤)
            nas = True; cn = tv(us[i][1]); i += 1        # 성조층 T9: 비모음 n 위 부호는 그 음절 부호 열의 덧칸
        if i < n and base[i] == "m" and not isv(i + 1):  # 2-2 의 6
            raise RenderError("모음 뒤 m + 자음/끝: " + norm)
        syl.append(dict(on=on, gl=gl, v=v, long=long, nas=nas, N=False, t=tuple(tt), cn=cn))
    return syl


def rep_key(syl):
    """분절 표상(성조 없음)의 비교 열쇠."""
    return tuple(("N",) if s["N"] else (s["on"], s["gl"], s["v"], s["long"], s["nas"]) for s in syl)


def tone_of(s):
    """성조층: 음절의 CRB 부호 열(모라마다, 비모음 n 덧칸 포함). 풀지 않는다."""
    return s["t"] if s["N"] else s["t"] + (("n" + s["cn"],) if s["cn"] != "0" else ())


def key_of(syl):
    """비교 열쇠: 분절층은 rep_key, 성조층은 음절마다 (분절, 부호 열)."""
    if not TONE:
        return rep_key(syl)
    return tuple((seg, tone_of(s)) for seg, s in zip(rep_key(syl), syl))


def dot_of(s):
    """성조층 T2 — 방점 부호 옮김. 같은 음절 안에서, 첫 모라에 부호가 있고 둘째 모라가 무표이면 둘째가 첫 모라의 끝값을 잇는다.
    첫 값이 H 면 1점, H 를 품고 첫 값이 H 가 아니면 2점, 그 밖 무점. 성절 N · 비모음 n 덧칸은 방점 없음."""
    if s["N"]:
        return ""
    t = list(s["t"])
    end = {"H": "H", "L": "L", "HL": "L", "LH": "H"}
    if len(t) == 2 and t[1] == "0" and t[0] != "0":
        t[1] = end[t[0]]
    ex = {"H": ["H"], "L": ["L"], "HL": ["H", "L"], "LH": ["L", "H"], "0": ["0"]}
    seq = [x for m in t for x in ex[m]]
    if seq[0] == "H":
        return DOT1
    if "H" in seq:
        return DOT2
    return ""


# ── 3절 공식 로마자 R0 ──────────────────────────────────────────────────
def r0_from_norm(norm):
    s = unicodedata.normalize("NFD", norm)
    return unicodedata.normalize("NFC", "".join(c for c in s if c not in TONE_MARKS))


INV_CONS = {v: k for k, v in CONS.items()}
INV_GL = {v: k for k, v in GLIDES.items()}


def r0_from_rep(syl):
    """표상 → R0(치환쌍용). 실제 종에서는 r0_from_norm 과 같아야 한다(실행 중 검사)."""
    out = []
    for s in syl:
        if s["N"]:
            out.append("n"); continue
        out.append((INV_CONS[s["on"]] if s["on"] else "") + (INV_GL[s["gl"]] if s["gl"] else "")
                   + s["v"] * (2 if s["long"] else 1) + ("n" if s["nas"] else ""))
    return "".join(out)


# ── 5 · 6절 한글안 H0 · H1 (판 3.2 의 조합 — hangul_core.py 와 같은 함수) ────────────
MOD_I = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
MOD_M = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
MOD_F = " ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ"
CJ_I = {c: chr(0x1100 + i) for i, c in enumerate(MOD_I)}
CJ_M = {c: chr(0x1161 + i) for i, c in enumerate(MOD_M)}
CJ_M["ㆍ"] = "ᆞ"
CJ_F = {"ㄱ": "ᆨ", "ㄴ": "ᆫ", "ㄹ": "ᆯ", "ㅁ": "ᆷ", "ㅂ": "ᆸ", "ㅅ": "ᆺ", "ㅇ": "ᆼ"}
FILLER_V = "ᅠ"
COMPAT = {"ᄫ": "ㅸ", "ᅗ": "ㆄ", "ᅀ": "ㅿ", "ᅌ": "ㆁ", "ᅙ": "ㆆ"}
Y_SERIES = {"ㅏ": "ㅑ", "ㅔ": "ㅖ", "ㅐ": "ㅒ", "ㅗ": "ㅛ", "ㅜ": "ㅠ", "ㅣ": "ㅣ"}   # 5-3 의 1
W_SERIES = {"ㅏ": "ㅘ", "ㅔ": "ㅞ", "ㅐ": "ㅙ", "ㅣ": "ㅟ", "ㅗ": "ㅝ", "ㅜ": "ㅜ"}   # 5-3 의 2


def compose(i, m, f=""):
    if i in MOD_I and m in MOD_M and (not f or f in MOD_F):
        return chr(0xAC00 + (MOD_I.index(i) * 21 + MOD_M.index(m)) * 28 + (MOD_F.index(f) if f else 0))
    return CJ_I.get(i, i) + CJ_M.get(m, m) + (CJ_F.get(f, f) if f else "")


def small_letter(c):
    if c in MOD_I:
        return c
    if c in COMPAT:
        return COMPAT[c]
    return c + FILLER_V


class Glyphs:
    """mapping.csv: lang 행이 공통 행보다 앞선다(rules.md 0-1). 밤바라어 행은 없으므로 공통 행 + 빌린 vi 행 하나."""

    def __init__(self, path):
        raw = pathlib.Path(path).read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        if sha != MAPPING_SHA:
            raise SystemExit(f"mapping.csv 해시가 다르다: {sha}")
        rows = list(csv.DictReader(raw.decode("utf-8").splitlines()))
        self.t = {(r["ipa"], r["context"]): r for r in rows if r["lang"] == "*"}
        self.vi_open_after_palatal = next(r for r in rows if r["lang"] == "vi" and r["ipa"] == "ɔ" and r["context"] == "ɲ 뒤")

    def get(self, ipa, layer, context="*"):
        if ipa == "dʒ":                                  # 분절층 5-1: 표 밖 — 2층 · 1층 모두 ㅈ
            return "ㅈ"
        r = self.t.get((ipa, context)) or self.t.get((ipa, "*"))
        if r is None:
            raise RenderError(f"mapping 에 행 없음 {ipa}")
        return r["l2"] if layer == 2 else r["l1"]

    def open_o_y(self, layer):                         # yɔ · ɲɔ 에 vi 행(ᆝ / 1층 ㅛ)을 빌린다
        r = self.vi_open_after_palatal
        return r["l2"] if layer == 2 else r["l1"]


def render(syl, G, layer=2, h1=False, tone=False):
    """한글안 문자열(HTML 조각). 분절층은 방점 없음. tone=True(성조층 · 2층만)면 핵 음절 뒤에 방점(T2)."""
    blocks = []   # 음절마다 [main 초, main 중, main 종, small 초, small 중, small 종] 또는 ("N",)
    for k, s in enumerate(syl):
        if s["N"]:
            blocks.append(("N",)); continue
        # 첫소리
        if s["on"] is None:
            I = "ㅇ"
        elif s["on"] == "l":
            I = "ㄹ"                                       # 어두 · 모음 사이 모두 첫소리 ㄹ (mapping l 행)
            prev = blocks[-1] if blocks else None
            if prev and prev[0] != "N":                    # 모음 사이 l → 앞 음절 받침 ㄹ (5-1 · rules 1-3)
                tgt = 5 if prev[3] else 2                  # H1 긴 모음이면 작은 모음에(6-1)
                if not prev[tgt]:
                    prev[tgt] = "ㄹ"
        elif s["on"] == "ŋ":
            I = G.get("ŋ", layer, "음절 첫")
        else:
            I = G.get(s["on"], layer)
        # 가운데
        V0 = G.get(s["v"], layer)
        V = V0
        ylike = s["gl"] == "j" or s["on"] == "ɲ"
        if ylike and s["gl"] == "w":
            raise RenderError("ɲ + w")                    # 0절 ㉥
        if ylike:
            if s["v"] == "ɔ":
                V = G.open_o_y(layer)                    
            else:
                V = Y_SERIES[V0]
        elif s["gl"] == "w":
            if s["v"] == "ɔ":
                raise RenderError("wɔ")                    # 5-3 의 2 — 선례 없음(1층도 같게, 0절 ㉦)
            V = W_SERIES[V0]
        main_f = ""
        sm = ["", "", ""]
        if h1 and s["long"]:                               # 6-1: 같은 모음을 작게 — 초성 ㅇ + 그 모음의 기본 값(0절 ㉧)
            sm = ["ㅇ", V0, "ㅇ" if s["nas"] else ""]
        elif h1 and s["nas"]:                              # 6-2: 받침 ㅇ
            main_f = "ㅇ"
        blocks.append([I, V, main_f] + sm + [dot_of(s) if tone else ""])
    out = []
    for b in blocks:
        if b[0] == "N":
            out.append("<small>" + small_letter("ㄴ") + "</small>")   # 5-3 의 4
            continue
        out.append(compose(b[0], b[1], b[2]) + b[6])          # 판 3.2 3-3: 초 · 중 · 종 + 방점 + 덧글자
        if b[3]:
            out.append("<small>" + compose(b[3], b[4], b[5]) + "</small>")
    return unicodedata.normalize("NFC", "".join(out))


# ── rules.md 0-7 · 5-1 · 5-2 ─────────────────────────────────────────────
_OLD_T = "[ᇃ-ᇿퟋ-ퟻ]"
TAG_S = re.compile(r"<small>(.*?)</small>")


def malformed(html):
    raw = re.sub(r"<[^>]+>", "", html)
    s = unicodedata.normalize("NFC", raw)
    out = [m.group(0) for m in re.finditer("[가-힣]" + _OLD_T, s)]
    out += [m.group(0) for m in re.finditer("[ᄀ-ᄒ][ᅡ-ᅵ](?:[ᆨ-ᇂ]|(?![ᆨ-ᇿퟋ-ퟻ]))", raw)]
    return out


def flat(html):
    s = TAG_S.sub(lambda m: "₍" + m.group(1) + "₎", html)
    return unicodedata.normalize("NFC", re.sub(r"<[^>]+>", "", s))


def m1_count(html):
    s = unicodedata.normalize("NFC", re.sub(r"<[^>]+>", "", TAG_S.sub("", html)))
    return sum(1 for c in s if 0xAC00 <= ord(c) <= 0xD7A3) + len(re.findall(r"[ᄀ-ᅟꥠ-ꥼ][ᅠ-ᆧힰ-ퟆ]", s))


def blocks_and_jamo(html):
    """L 의 덩이 수(작은 것 포함 — 0절 ㉨)와 낱자 수."""
    s = unicodedata.normalize("NFC", re.sub(r"<[^>]+>", "", html))
    blocks = jamo = 0
    i = 0
    while i < len(s):
        c = s[i]
        if 0xAC00 <= ord(c) <= 0xD7A3:
            blocks += 1
            jamo += 2 + (1 if (ord(c) - 0xAC00) % 28 else 0)
            i += 1
        elif "ᄀ" <= c <= "ᅟ" or "ꥠ" <= c <= "ꥼ":
            blocks += 1; jamo += 1; i += 1
            while i < len(s) and ("ᅠ" <= s[i] <= "ᇿ" or "ힰ" <= s[i] <= "ퟻ"):
                if s[i] != FILLER_V:
                    jamo += 1
                i += 1
        elif c in (DOT1, DOT2):                        # 방점은 덩이 · 낱자에 넣지 않는다(성조층 T5)
            i += 1
        else:                                          # 호환 자모 낱자(작은 ㄴ 등)
            blocks += 1; jamo += 1; i += 1
    return blocks, jamo


# ── 4-1 은코 N(자질 수준, 분절층) ────────────────────────────────────────
def nko_feature(syl):
    """은코가 서로 다른 꼴로 적는 자질만 남긴 추상 열. g · ŋ · z 는 서로 다른 글자로 가정(4-1).
    wóloso(비모음 바로 뒤 n · ɲ)는 표지만 단다. gbàralí 는 성조가 같아야 하므로 성조층(보류)."""
    out = []
    for k, s in enumerate(syl):
        if s["N"]:
            out.append("N"); continue
        on = s["on"] or ""
        if on in ("n", "ɲ") and k > 0 and not syl[k - 1]["N"] and syl[k - 1]["nas"]:
            on += "_woloso"
        out.append(f"{on}|{s['gl'] or ''}|{s['v']}|{'L' if s['long'] else ''}|{'~' if s['nas'] else ''}"
                   + (f"|T{','.join(tone_of(s))}" if TONE else ""))
    if TONE:                                           # 은코는 성조를 다 적는다(4-1) — 자질 수준
        out = [o + (f"|T{','.join(tone_of(s))}" if s["N"] else "") for o, s in zip(out, syl)]
    return " ".join(out)


# ── 표기 묶음 ───────────────────────────────────────────────────────────
NOTATIONS = ["R0", "N", "H0", "H1", "H0-1", "H1-1"]


def notate(syl, norm, G):
    r = {"R0": r0_from_norm(norm) if norm is not None else r0_from_rep(syl), "N": nko_feature(syl)}
    r["H0"] = render(syl, G, 2, False, TONE)
    r["H1"] = render(syl, G, 2, True, TONE)
    r["H0-1"] = render(syl, G, 1, False)
    r["H1-1"] = render(syl, G, 1, True)
    return r


def cmp_key(notation, s):
    """비교는 rules.md 5-1 의 평문화 문자열로(한글안), 나머지는 그대로."""
    return flat(s) if notation.startswith("H") else s


# ── 원인 분류 ───────────────────────────────────────
def cause(a, b):
    if len(a) != len(b):
        return "구조"
    diff = set()
    for x, y in zip(a, b):
        if x == y:
            continue
        if x[0] == "N" or y[0] == "N":
            diff.add("구조"); continue
        if x[0] != y[0] or x[1] != y[1]:
            diff.add("자음")
        if x[2] != y[2]:
            diff.add("모음 음질")
        if x[3] != y[3]:
            diff.add("길이")
        if x[4] != y[4]:
            diff.add("비음")
    return diff.pop() if len(diff) == 1 else "둘 이상"


def cause_t(a, b):
    """성조층 T4: 분절 차이(cause 와 같음) + 「성조」. 성조는 같은 꼴의 음절끼리 첫 모라(긴 모음끼리면 둘째도),
    성절 N 끼리면 그 부호, 그리고 비모음 n 덧칸을 견준다. 원인이 둘 이상이면 「둘 이상」."""
    if len(a) != len(b):
        return "구조"
    diff = set()
    for (sx, tx), (sy, ty) in zip(a, b):
        if sx[0] == "N" or sy[0] == "N":
            if sx != sy:
                diff.add("구조")
            elif tx != ty:
                diff.add("성조")
            continue
        if (sx[0], sx[1]) != (sy[0], sy[1]):
            diff.add("자음")
        if sx[2] != sy[2]:
            diff.add("모음 음질")
        if sx[3] != sy[3]:
            diff.add("길이")
        if sx[4] != sy[4]:
            diff.add("비음")
        nx = [m for m in tx if not m.startswith("n")]; ny = [m for m in ty if not m.startswith("n")]
        cx = [m for m in tx if m.startswith("n")]; cy = [m for m in ty if m.startswith("n")]
        if nx[0] != ny[0] or (len(nx) == 2 and len(ny) == 2 and nx[1] != ny[1]) or cx != cy:
            diff.add("성조")
    return diff.pop() if len(diff) == 1 else "둘 이상"


# ── UD 읽기 · 거르기(1-2 · 1-3 · 1-4) ─────────────────────────────────────
def read_ud(path):
    doc = None
    rows = []
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if line.startswith("# sent_id"):
            sid = line.split("=", 1)[1].strip()
            doc = sid.rsplit(":", 1)[0] if ":" in sid else sid.rsplit(".", 1)[0]   # 1-4 문서 열쇠
            continue
        if not line or line.startswith("#"):
            continue
        f = line.split("\t")
        if not f[0].isdigit():
            continue
        rows.append(dict(doc=doc, form=f[1], lemma=f[2], upos=f[3]))
    return rows


def filter_ud(rows):
    steps = collections.OrderedDict((k, 0) for k in ["0 토큰", "1 PUNCT · LEMMA _", "2 PROPN · 대문자", "3 표 밖 글자",
                                                     "4 같은 모음 셋 이상", "5 한 모음에 다른 성조 부호 둘", "6 실사 ∅"])
    steps["0 토큰"] = len(rows)
    kept, dedup_list, dropped6 = [], collections.Counter(), collections.Counter()
    for r in rows:
        lem = r["lemma"]
        if r["upos"] == "PUNCT" or lem == "_":
            steps["1 PUNCT · LEMMA _"] += 1; continue
        if r["upos"] == "PROPN" or any(c.isupper() for c in lem):
            steps["2 PROPN · 대문자"] += 1; continue
        if any(c not in ALLOWED for c in unicodedata.normalize("NFD", lem)):
            steps["3 표 밖 글자"] += 1; continue
        norm, _ = norm_lemma(lem)
        us = units(norm)
        if has_triple_vowel(us):
            steps["4 같은 모음 셋 이상"] += 1; continue
        if two_tones_one_vowel(us):
            steps["5 한 모음에 다른 성조 부호 둘"] += 1; continue
        if dedupe_marks(us):
            dedup_list[lem] += 1
            norm = unicodedata.normalize("NFC", "".join(b + "".join(ms) for b, ms in us))
        if no_tone_at_all(us) and r["upos"] not in FUNC_UPOS:
            steps["6 실사 ∅"] += 1; dropped6[norm] += 1; continue
        kept.append(dict(r, norm=norm))
    return kept, steps, dedup_list, dropped6


def read_bamadaba(path):
    out = []
    for line in open(path, encoding="utf-8"):
        if line.startswith("\\lx "):
            out.append(line[4:].strip())
    return out


def filter_bamadaba(lxs):
    steps = collections.OrderedDict((k, 0) for k in ["0 \\lx 줄", "a 띄어 쓴 표제어", "b 줄표로 시작 · 끝나는 접사",
                                                     "2 대문자", "3 표 밖 글자", "4 같은 모음 셋 이상",
                                                     "5 한 모음에 다른 성조 부호 둘", "c 성조 부호 없음"])
    steps["0 \\lx 줄"] = len(lxs)
    kept, dedup_list = [], collections.Counter()
    for lx in lxs:
        if " " in lx:
            steps["a 띄어 쓴 표제어"] += 1; continue
        if lx.startswith("-") or lx.endswith("-"):
            steps["b 줄표로 시작 · 끝나는 접사"] += 1; continue
        if any(c.isupper() for c in lx):
            steps["2 대문자"] += 1; continue
        if any(c not in ALLOWED for c in unicodedata.normalize("NFD", lx)):
            steps["3 표 밖 글자"] += 1; continue
        norm, _ = norm_lemma(lx)
        us = units(norm)
        if has_triple_vowel(us):
            steps["4 같은 모음 셋 이상"] += 1; continue
        if two_tones_one_vowel(us):
            steps["5 한 모음에 다른 성조 부호 둘"] += 1; continue
        if dedupe_marks(us):
            dedup_list[lx] += 1
            norm = unicodedata.normalize("NFC", "".join(b + "".join(ms) for b, ms in us))
        if no_tone_at_all(us):
            steps["c 성조 부호 없음"] += 1; continue
        kept.append(norm)
    return kept, steps, dedup_list


# ── 지표 ───────────────────────────────────────────────────────────────
def build_types(norm_freq, G):
    """종 = 정규화한 표제형 문자열(1-1). 렌더 오류 종은 따로."""
    types, errors = {}, {}
    for norm, fq in norm_freq.items():
        try:
            syl = syllabify(norm)
            nt = notate(syl, norm, G)
            if r0_from_rep(syl) != nt["R0"]:
                raise RenderError("R0 왕복 불일치")
            types[norm] = dict(syl=syl, key=key_of(syl), nt=nt, freq=fq, null=no_tone_at_all(units(norm)))
        except RenderError as e:
            errors[norm] = dict(freq=fq, why=str(e))
    return types, errors


def underdiff(types, notation):
    """실제 쌍. 반환: 합류 종 집합, 원인별 쌍 수 · 종 집합, 쌍 목록."""
    groups = collections.defaultdict(list)
    for t, d in types.items():
        groups[cmp_key(notation, d["nt"][notation])].append(t)
    merged, pairs = set(), []
    by_cause = collections.defaultdict(set)
    pair_cause = collections.Counter()
    for s, ts in groups.items():
        if len({types[t]["key"] for t in ts}) < 2:
            continue
        for a, b in itertools.combinations(sorted(ts), 2):
            ka, kb = types[a]["key"], types[b]["key"]
            if ka == kb:
                continue
            if notation == "N" and (types[a]["null"] or types[b]["null"]):
                continue                                   # N 은 ∅ 가 낀 쌍을 뺀다(v1.0.1 고침)
            c = cause_t(ka, kb) if TONE else cause(ka, kb)
            merged.update((a, b)); by_cause[c].update((a, b)); pair_cause[c] += 1
            pairs.append((notation, s, a, b, c))
    return merged, by_cause, pair_cause, pairs, groups


def reversibility(types, notation, groups):
    ok = [t for t, d in types.items()
          if len({types[u]["key"] for u in groups[cmp_key(notation, d["nt"][notation])]}) == 1]
    return len(ok)


SUB_CONS = ["p", "b", "t", "d", "k", "ɡ", "tʃ", "dʒ", "f", "s", "z", "h", "m", "n", "ɲ", "ŋ", "ɾ", "l"]   # 2-1 의 자음 18


def substitutions(syl):
    """치환쌍(분절층 0절 ㉩). 성조 치환은 성조층(보류)."""
    for k, s in enumerate(syl):
        if s["N"]:
            continue
        for v in sorted(VOWELS - {s["v"]}):
            yield "모음 음질", [dict(x, v=v) if j == k else x for j, x in enumerate(syl)]
        yield "길이", [(dict(x, long=not x["long"], t=(x["t"][:1] if x["long"] else x["t"] + ("0",))) if TONE
                       else dict(x, long=not x["long"])) if j == k else x for j, x in enumerate(syl)]
        yield "비음", [dict(x, nas=not x["nas"]) if j == k else x for j, x in enumerate(syl)]
        if s["on"] is not None:
            for c in SUB_CONS:
                if c != s["on"]:
                    yield "자음", [dict(x, on=c) if j == k else x for j, x in enumerate(syl)]


def tone_substitutions(syl):
    """성조층 T3: 모라(성절 N 포함) 하나의 부호를 {H, L, 무표} 가운데 다른 값으로. 비모음 n 덧칸은 바꾸지 않는다."""
    for k, s in enumerate(syl):
        for j in range(len(s["t"])):
            for v in ("H", "L", "0"):
                if v != s["t"][j]:
                    nt = s["t"][:j] + (v,) + s["t"][j + 1:]
                    yield "성조", [dict(x, t=nt) if i == k else x for i, x in enumerate(syl)]


def sub_metrics(types, G):
    res = {n: collections.defaultdict(lambda: [0, 0, 0]) for n in NOTATIONS}   # [쌍, 보존, 렌더 오류]
    for t, d in types.items():
        base = {n: cmp_key(n, d["nt"][n]) for n in NOTATIONS}
        ns = [n for n in NOTATIONS if not (n == "N" and d["null"])]   # N 은 ∅ 종의 치환쌍을 뺀다(v1.0.1 고침)
        gen = itertools.chain(substitutions(d["syl"]), tone_substitutions(d["syl"])) if TONE else substitutions(d["syl"])
        for feat, syl2 in gen:
            try:
                nt2 = notate(syl2, None, G)
            except RenderError:
                for n in ns:
                    res[n][feat][2] += 1
                continue
            for n in ns:
                res[n][feat][0] += 1
                if cmp_key(n, nt2[n]) != base[n]:
                    res[n][feat][1] += 1
    return {n: {f: dict(pairs=v[0], preserved=v[1], render_error=v[2]) for f, v in sorted(fs.items())}
            for n, fs in res.items()}


GZN = {"ɡ", "ŋ", "z"}


def gz_reliance(types, G):
    """규칙 4-1: 은코에서 g · ŋ · z 를 서로 다른 글자로 둔 가정에 기대는 쌍(v1.0.1 더함).
    실제 쌍 = 표본의 두 종(∅ 아님)이 첫소리 하나만 다르고 그 둘 가운데 하나 이상이 g · ŋ · z.
    치환쌍 = ∅ 아닌 종의 자음 치환 가운데 원래 · 바꾼 첫소리 하나 이상이 g · ŋ · z 이고 렌더 오류가 아닌 것."""
    real = 0
    buckets = collections.defaultdict(set)          # 첫소리 하나를 비운 열쇠 → 그 자리의 첫소리들
    for k in {d["key"] for d in types.values() if not d["null"]}:
        for i, s in enumerate(k):
            if s[0] != "N" and s[0] is not None:
                buckets[(k[:i], s[1:], k[i + 1:])].add(s[0])
    for ons in buckets.values():
        for x, y in itertools.combinations(sorted(ons), 2):
            if {x, y} & GZN:
                real += 1
    sub = 0
    for d in types.values():
        if d["null"]:
            continue
        for feat, s2 in substitutions(d["syl"]):
            if feat != "자음":
                continue
            k = next(i for i, (a, b) in enumerate(zip(d["syl"], s2)) if a != b)
            if {d["syl"][k]["on"], s2[k]["on"]} & GZN:
                try:
                    notate(s2, None, G)
                except RenderError:
                    continue
                sub += 1
    return dict(real_pairs=real, substitution_pairs=sub)


def length_cost(types, notation, weight):
    tot_w = sum(weight(d) for d in types.values())
    acc = collections.Counter()
    for d in types.values():
        s = d["nt"][notation]
        w = weight(d)
        if notation.startswith("H"):
            plain = unicodedata.normalize("NFC", re.sub(r"<[^>]+>", "", s))
            b, j = blocks_and_jamo(s)
            acc["덩이"] += w * b; acc["낱자"] += w * j; acc["코드 포인트"] += w * len(plain)
        elif notation == "R0":
            acc["글자"] += w * len(s); acc["코드 포인트"] += w * len(unicodedata.normalize("NFC", s))
    return {k: round(v / tot_w, 4) for k, v in acc.items()} if tot_w else {}


def m1prime(types, notation, weight):
    tot = sum(weight(d) for d in types.values())
    ok = sum(weight(d) for d in types.values() if m1_count(d["nt"][notation]) == len(d["syl"]))
    return ok, tot


def form_variation(kept, types, rows):
    """지표 2. 표본(거른 뒤) 토큰의 FORM. 생략 부호 FORM 은 뺀다. 소문자 · NFC(0절 ㉪).
    문서 묶음은 규칙 1-4 대로 문서의 모든 토큰 행 FORM 으로 정한다(v1 은 거른 토큰만 봤다 — v1.0.1 고침)."""
    docs_forms = collections.defaultdict(list)
    for r in rows:
        docs_forms[r["doc"]].append(unicodedata.normalize("NFC", r["form"]).lower())
    group = {}
    for doc, fs in docs_forms.items():
        nfd = unicodedata.normalize("NFD", " ".join(fs))
        if "e" + GRAVE in nfd or "o" + GRAVE in nfd:
            group[doc] = "O"
        elif any(c in nfd for c in "ɛɔɲ"):
            group[doc] = "N"
        else:
            group[doc] = "U"

    def subst(f):
        s = unicodedata.normalize("NFD", f).replace("e" + GRAVE, "ɛ").replace("o" + GRAVE, "ɔ")
        s = re.sub(r"ny(?=[aeɛioɔu])", "ɲ", s)
        return unicodedata.normalize("NFC", s)

    out = {}
    for g in ["O", "N", "U", "전체"]:
        for mode in ["치환 전", "치환 후"]:
            forms = collections.defaultdict(set)
            tok = collections.Counter()
            for r in kept:
                if r["norm"] not in types:
                    continue
                if g != "전체" and group[r["doc"]] != g:
                    continue
                f = unicodedata.normalize("NFC", r["form"]).lower()
                if "'" in f:
                    continue
                if mode == "치환 후" and group[r["doc"]] == "O":
                    f = subst(f)
                forms[r["norm"]].add(f); tok[r["norm"]] += 1
            var = [t for t, s in forms.items() if len(s) >= 2]
            out[f"{g} · {mode}"] = dict(types=len(forms), var_types=len(var),
                                        tokens=sum(tok.values()), var_tokens=sum(tok[t] for t in var))
    docs = collections.Counter(group.values())
    return out, dict(docs)


def bootstrap(kept, types, flagged, seed=SEED, reps=BOOT):
    """문서 단위 재표집. 합류 여부는 전체 표본에서 정한 값으로 고정(0절 ㉫)."""
    by_doc = collections.defaultdict(lambda: [0, 0])
    for r in kept:
        if r["norm"] in types:
            by_doc[r["doc"]][0] += 1
            by_doc[r["doc"]][1] += r["norm"] in flagged
    docs = sorted(by_doc)
    rng = random.Random(seed)
    vals = []
    for _ in range(reps):
        tot = hit = 0
        for _ in docs:
            a, b = by_doc[docs[rng.randrange(len(docs))]]
            tot += a; hit += b
        vals.append(hit / tot if tot else 0.0)
    vals.sort()
    return [round(vals[int(0.025 * reps)], 4), round(vals[int(0.975 * reps) - 1], 4)]


def analyse(types, errors, G, token_level, kept=None):
    w = (lambda d: d["freq"]) if token_level else (lambda d: 1)
    T_types = len(types)
    T_tok = sum(d["freq"] for d in types.values())
    m = dict(types=T_types, tokens=T_tok if token_level else None,
             render_error=dict(types=len(errors), tokens=sum(e["freq"] for e in errors.values()) if token_level else None))
    allpairs = []
    for n in NOTATIONS:
        merged, by_cause, pair_cause, pairs, groups = underdiff(types, n)
        allpairs += pairs
        e = dict(merged_types=len(merged), pairs=len(pairs),
                 by_cause={c: dict(pairs=pair_cause[c], types=len(ts),
                                   tokens=sum(types[t]["freq"] for t in ts) if token_level else None)
                           for c, ts in sorted(by_cause.items())},
                 reversible_types=reversibility(types, n, groups))
        if token_level:
            e["merged_tokens"] = sum(types[t]["freq"] for t in merged)
            e["merged_tokens_ci95"] = bootstrap(kept, types, merged)
        if n.startswith("H"):
            ok, tot = m1prime(types, n, lambda d: 1)
            e["M1prime_types"] = [ok, tot]
            if token_level:
                ok, tot = m1prime(types, n, lambda d: d["freq"])
                e["M1prime_tokens"] = [ok, tot]
            bad = [t for t, d in types.items() if malformed(d["nt"][n])]
            nfc = [t for t, d in types.items() if unicodedata.normalize("NFC", d["nt"][n]) != d["nt"][n]]
            e["format_violations"] = len(bad); e["nfc_not_idempotent"] = len(nfc)
        if n in ("R0", "H0", "H1", "H0-1", "H1-1"):
            e["length_types"] = length_cost(types, n, lambda d: 1)
            if token_level:
                e["length_tokens"] = length_cost(types, n, lambda d: d["freq"])
        m[n] = e
    m["substitution"] = sub_metrics(types, G)
    if not TONE:
        m["N"]["gzng_reliance"] = gz_reliance(types, G)
    return m, allpairs


# ── 예측 판정 ─────────────────────────────────────────────
def evaluate(ud, bd):
    def r(x, y):
        return x / y if y else None
    H = "보류(성조층)"
    out = {}
    r0c = ud["R0"]["by_cause"]
    out["C1(분절 부분)"] = dict(value=sum(v["pairs"] for v in r0c.values()), hit=all(v["pairs"] == 0 for v in r0c.values()),
                              note="R0 의 길이 · 비음 · 음질 · 자음 원인 쌍 수. 성조 부분은 보류")
    h1c = ud["H1"]["by_cause"]
    out["C2"] = dict(value={k: h1c.get(k, {}).get("pairs", 0) for k in ("길이", "비음")},
                     hit=all(h1c.get(k, {}).get("pairs", 0) == 0 for k in ("길이", "비음")))
    out["C3"] = dict(value=[ud["H0"]["M1prime_types"], ud["H1"]["M1prime_types"]],
                     hit=ud["H0"]["M1prime_types"] == ud["H1"]["M1prime_types"])
    fv = sum(ud[n]["format_violations"] + ud[n]["nfc_not_idempotent"] for n in NOTATIONS if n.startswith("H"))
    fv += sum(bd[n]["format_violations"] + bd[n]["nfc_not_idempotent"] for n in NOTATIONS if n.startswith("H"))
    out["C4"] = dict(value=fv, hit=fv == 0)
    for p in ("PB1", "PB2", "PB3", "PB4", "PB8"):
        out[p] = dict(value=None, hit=H)
    rt = r(ud["render_error"]["tokens"], ud["render_error"]["tokens"] + ud["tokens"])
    out["PB5"] = dict(value=rt, hit=rt is not None and rt < 0.02,
                      note="H0 렌더 오류 토큰 / (표본 토큰 + 렌더 오류 토큰). 한글안 네 열은 오류 종이 같다")
    a, b = ud["H0"]["M1prime_types"]
    out["PB6"] = dict(value=r(a, b), hit=b > 0 and a / b >= 0.95)
    out["PB9"] = None   # main() 에서 채운다
    return out


def evaluate_tone(ud, bd):
    """성조층 예측. C1 성조 부분 · PB1~PB4. PB8 은 판정 불능."""
    def r(x, y):
        return x / y if y else None
    out = {}
    r0c = ud["R0"]["by_cause"]
    non = {k: v["pairs"] for k, v in r0c.items() if k != "성조"}
    out["C1(성조 부분)"] = dict(value=dict(성조=r0c.get("성조", {}).get("pairs", 0), 그밖=non),
                              hit=sum(non.values()) == 0, note="R0 과소 구별 쌍의 원인이 성조뿐")
    T = ud["tokens"]
    p1 = r(ud["R0"]["merged_tokens"], T)
    out["PB1"] = dict(value=p1, ci95=ud["R0"]["merged_tokens_ci95"], hit=p1 is not None and p1 >= 0.40)
    out["PB2"] = dict(value=[ud["H0"]["merged_tokens"], ud["R0"]["merged_tokens"]],
                      hit=ud["H0"]["merged_tokens"] < ud["R0"]["merged_tokens"])
    h0t = ud["H0"]["by_cause"].get("성조", {}).get("pairs", 0)
    out["PB3"] = dict(value=h0t, hit=h0t > 0, note="H0 에서 원인이 성조 단독인 쌍 수")
    out["PB4"] = dict(value=[ud["H1"]["merged_tokens"], ud["H0"]["merged_tokens"]],
                      hit=ud["H1"]["merged_tokens"] <= ud["H0"]["merged_tokens"] / 2)
    out["PB8"] = dict(value=None, hit="판정 불능(은코 코드 포인트 · gbàralí 보류)")
    return out


def pb7(var):
    b, a = var["전체 · 치환 전"]["var_tokens"], var["전체 · 치환 후"]["var_tokens"]
    share = (b - a) / b if b else None
    return dict(value=dict(before=b, after=a, share_removed=share), hit=share is not None and share >= 0.5)


def pb9(ud, bd):
    def ln(m):
        bc = m["H0"]["by_cause"]
        return sum(bc.get(k, {}).get("types", 0) for k in ("길이", "비음"))
    a, b = ln(bd), ln(ud)
    return dict(value=dict(bamadaba=a, ud=b, ratio=a / b if b else None), hit=b > 0 and a >= 5 * b,
                note="H0 에서 길이 원인 또는 비음 원인(단독) 합류에 든 종 수의 합 — 0절 ㉬")


# ── 실행 ────────────────────────────────────────────────────────────────
def write_tsv(path, header, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def run(a):
    G = Glyphs(a.mapping)
    out = pathlib.Path(a.out)
    (out / "results-ud").mkdir(parents=True, exist_ok=True)
    (out / "results-bamadaba").mkdir(parents=True, exist_ok=True)
    inputs = {"ud": [a.ud, sha(a.ud)], "bamadaba": [a.bamadaba, sha(a.bamadaba)], "mapping": [a.mapping, sha(a.mapping)],
              "tool": [__file__, sha(__file__)]}

    # UD
    rows = read_ud(a.ud)
    kept, steps, dedup, dropped6 = filter_ud(rows)
    freq = collections.Counter(r["norm"] for r in kept)
    types, errors = build_types(freq, G)
    ud, pairs = analyse(types, errors, G, True, kept)
    var, docs = form_variation(kept, types, rows)
    ud["form_variation"] = var; ud["doc_groups"] = docs; ud["filter_steps"] = steps
    d = out / "results-ud"
    write_tsv(d / "filter-steps.tsv", ["단계", "토큰"], steps.items())
    write_tsv(d / "dedup-marks.tsv", ["LEMMA", "토큰"], sorted(dedup.items()))
    write_tsv(d / "dropped-content-no-tone.tsv", ["표제형", "토큰"], sorted(dropped6.items()))
    write_tsv(d / "render-errors.tsv", ["표제형", "토큰", "까닭"], [(t, e["freq"], e["why"]) for t, e in sorted(errors.items())])
    write_tsv(d / "sample.tsv", ["표제형", "토큰", "음절 수"] + NOTATIONS,
              [(t, x["freq"], len(x["syl"])) + tuple(x["nt"][n] for n in NOTATIONS) for t, x in sorted(types.items())])
    write_tsv(d / "pairs-real.tsv", ["표기", "문자열", "종 1", "종 2", "원인"], pairs)
    (d / "LICENSE.txt").write_text("이 폴더의 파일은 UD_Bambara-CRB(CC BY-SA 4.0)에서 만든 파생 자료이며 CC BY-SA 4.0 을 따른다.\n", encoding="utf-8")

    # Bamadaba
    lxs = read_bamadaba(a.bamadaba)
    bkept, bsteps, bdedup = filter_bamadaba(lxs)
    bfreq = collections.Counter({t: 1 for t in bkept})
    btypes, berrors = build_types(bfreq, G)
    bd, bpairs = analyse(btypes, berrors, G, False)
    bd["filter_steps"] = bsteps; bd["distinct_after_filter"] = len(bfreq)
    d = out / "results-bamadaba"
    write_tsv(d / "filter-steps.tsv", ["단계", "줄"], bsteps.items())
    write_tsv(d / "dedup-marks.tsv", ["표제어", "줄"], sorted(bdedup.items()))
    write_tsv(d / "render-errors.tsv", ["표제어", "까닭"], [(t, e["why"]) for t, e in sorted(berrors.items())])
    write_tsv(d / "sample.tsv", ["표제어", "음절 수"] + NOTATIONS,
              [(t, len(x["syl"])) + tuple(x["nt"][n] for n in NOTATIONS) for t, x in sorted(btypes.items())])
    write_tsv(d / "pairs-real.tsv", ["표기", "문자열", "종 1", "종 2", "원인"], bpairs)
    (d / "LICENSE.txt").write_text("이 폴더의 파일은 Bamadaba(CC BY-NC-SA 3.0 FR)에서 만든 파생 자료이며 CC BY-NC-SA 3.0 FR 을 따른다.\n", encoding="utf-8")

    if TONE:
        ev = evaluate_tone(ud, bd)
    else:
        ev = evaluate(ud, bd)
        ev["PB7"] = pb7(var)
        ev["PB9"] = pb9(ud, bd)
    (out / "results-ud" / "metrics.json").write_text(json.dumps(dict(version=VERSION, inputs=inputs, metrics=ud), ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "results-bamadaba" / "metrics.json").write_text(json.dumps(dict(version=VERSION, inputs=inputs, metrics=bd), ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "predictions.json").write_text(json.dumps(dict(version=VERSION, inputs=inputs, predictions=ev), ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(ev, ensure_ascii=False, indent=1, default=str))


# ── 자체 시험(자료를 읽지 않는다 — 규칙 문서의 보기만) ────────────────────
def selftest(mapping):
    G = Glyphs(mapping)
    cases = [
        ("bán", "바", "방", "ban"),
        ("bàla", "발라", "발라", "bala"),
        ("báala", "발라", "바<small>알</small>라", "baala"),
        ("báan", "바", "바<small>앙</small>", "baan"),
        ("bànna", "바나", "방나", "banna"),
        ("nsíiri", "<small>ㄴ</small>시리", "<small>ㄴ</small>시<small>이</small>리", "nsiiri"),
        ("ɲɔ́", "ᄂᆝ", "ᄂᆝ", "ɲɔ"),
        ("yɔ́rɔ", "ᄋᆝᄅᆞ", "ᄋᆝᄅᆞ", "yɔrɔ"),
        ("syɛ̀fan", "섀ᅗᅡ", "섀ᅗᅡᆼ", "syɛfan"),
        ("fàamà", "ᅗᅡ마", "ᅗᅡ<small>아</small>마", "faama"),
        ("kɔ́ɔri", "ᄁᆞ리", "ᄁᆞ<small>ᄋᆞ</small>리", "kɔɔri"),
        ("ŋúnuma", "ᅌᅮ누마", "ᅌᅮ누마", "ŋunuma"),
        ("zá", "ᅀᅡ", "ᅀᅡ", "za"),
        ("ń", "<small>ㄴ</small>", "<small>ㄴ</small>", "n"),
        ("wá", "와", "와", "wa"),
    ]
    bad = 0
    for lem, h0, h1, r0 in cases:
        norm, _ = norm_lemma(lem)
        syl = syllabify(norm)
        nt = notate(syl, norm, G)
        got = (nt["H0"], nt["H1"], nt["R0"], r0_from_rep(syl))
        exp = (unicodedata.normalize("NFC", h0), unicodedata.normalize("NFC", h1), r0, r0)
        flag = "OK " if got == exp else "XX "
        bad += got != exp
        print(flag, lem, "|", " | ".join(got), "|| 기대:", " | ".join(exp), "| 형식:", malformed(nt["H0"]) + malformed(nt["H1"]),
              "| M1:", m1_count(nt["H0"]), m1_count(nt["H1"]), "음절", len(syl))
    for lem in ["wɔ́ɔrɔ", "bɛm", "tak", "kn", "baw"]:
        try:
            syllabify_and = notate(syllabify(norm_lemma(lem)[0]), norm_lemma(lem)[0], G)
            print("XX 오류가 나야 함:", lem, syllabify_and["H0"]); bad += 1
        except RenderError as e:
            print("OK 렌더 오류:", lem, e)
    print("cause:", cause(rep_key(syllabify("baa")), rep_key(syllabify("ba"))), cause(rep_key(syllabify("ban")), rep_key(syllabify("ba"))),
          cause(rep_key(syllabify("ɲi")), rep_key(syllabify("ni"))))
    # 성조층(T1~T5, T9) — 규칙 문서의 보기
    global TONE
    TONE = True
    D1, D2 = DOT1, DOT2
    tcases = [
        ("bán", "바" + D1, "방" + D1),
        ("bàla", "발라", "발라"),
        ("bámànan", "바" + D1 + "마나", "바" + D1 + "마낭"),
        ("táara", "따" + D1 + "라", "따" + D1 + "<small>아</small>라"),
        ("mɔ̀ɔ́", "ᄆᆞ" + D2, "ᄆᆞ" + D2 + "<small>ᄋᆞ</small>"),
        ("kúnùn", "꾸" + D1 + "누", "꾸" + D1 + "눙"),
        ("ń", "<small>ㄴ</small>", "<small>ㄴ</small>"),
        ("báala", "발" + D1 + "라", "바" + D1 + "<small>알</small>라"),
        ("bìlańkɔ́", "빌라" + "ᄁᆞ" + D1, "빌랑" + "ᄁᆞ" + D1),
    ]
    for lem, h0, h1 in tcases:
        norm, _ = norm_lemma(lem)
        syl = syllabify(norm)
        nt = notate(syl, norm, G)
        got = (nt["H0"], nt["H1"]); exp = (unicodedata.normalize("NFC", h0), unicodedata.normalize("NFC", h1))
        flag = "OK " if got == exp else "XX "
        bad += got != exp
        print(flag, "성조", lem, "|", " | ".join(got), "|| 기대:", " | ".join(exp), "| 형식:", malformed(nt["H0"]) + malformed(nt["H1"]), "| N:", nt["N"])
    k = lambda w: key_of(syllabify(norm_lemma(w)[0]))
    print("cause_t:", cause_t(k("bá"), k("bà")), cause_t(k("bá"), k("bàn")), cause_t(k("bá"), k("ban")), cause_t(k("ye"), k("yé")),
          cause_t(k("bìlańkɔ́"), k("bìlankɔ́")))
    TONE = False
    print("실패", bad)
    return bad


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    s1 = sp.add_parser("selftest"); s1.add_argument("--mapping", required=True)
    s2 = sp.add_parser("run")
    for k in ("--ud", "--bamadaba", "--mapping", "--out"):
        s2.add_argument(k, required=True)
    s2.add_argument("--layer", choices=["seg", "tone"], default="seg")
    a = p.parse_args()
    global TONE, VERSION
    if getattr(a, "layer", "seg") == "tone":
        TONE = True
        VERSION = "v1-tone"
    if a.cmd == "selftest":
        sys.exit(1 if selftest(a.mapping) else 0)
    run(a)


if __name__ == "__main__":
    main()
