# 聚合音乐 FongMi 爬虫 v1.1.2（Roman，2026-12-04）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import base64
import hashlib
import json
import math
import os
import re
import secrets
import time
from urllib.parse import quote, unquote

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
PAGE = 30
MG_SEARCH_PAGE = 20
MG_RANK_PAGE = 50
MG_PLIST_RAW = 31
KW_PLIST_LIMIT = 11
KW_PLIST_FULL_MIN = 9
AGG_SEARCH_LIMIT = 110
HYW_KEY_DEF = "6C1F-53W0-GRKI-EVFG"
PLATS = [
    "wy",
    "tx",
    "kw",
    "mg",
]
PLAT_NAME = {
    "wy": "网易云",
    "tx": "QQ",
    "kw": "酷我",
    "mg": "咪咕",
}
DEFAULT_HOST = "https://music.163.com"
MEDIA_SUFFIXES = (
    ".m3u8",
    ".mp4",
    ".flv",
    ".ts",
    ".mkv",
    ".webm",
    ".mov",
    ".mpd",
    ".mp3",
    ".m4a",
    ".aac",
    ".ogg",
    ".flac",
    ".wav",
)
RECT_SONG = 1.0
RECT_PLIST = 1.0
RECT_CHART = 1.0

WY_TIERS = [
    ("jymaster", "超清母带"),
    ("jyeffect", "高清臻音"),
    ("hires", "Hi-Res"),
    ("lossless", "无损"),
    ("exhigh", "极高 320k"),
    ("standard", "标准 128k"),
]
TIER_RANK = {
    "jymaster": 6,
    "jyeffect": 5,
    "hires": 4,
    "lossless": 3,
    "exhigh": 2,
    "standard": 1,
}

NME_CHARTS = [
    ("19723756", "飙升榜"),
    ("3778678", "热歌榜"),
    ("3779629", "新歌榜"),
    ("2884035", "原创榜"),
    ("991319590", "中文说唱榜"),
    ("1978921795", "电音榜"),
    ("71384707", "古典榜"),
    ("71385702", "ACG榜"),
    ("745956260", "韩语榜"),
    ("2809513713", "欧美热歌榜"),
    ("21845217", "KTV唛榜"),
    ("60198", "Billboard榜"),
]
ATX_STATIC_CHARTS = [
    ("26", "热歌榜"),
    ("4", "流行指数榜"),
    ("62", "飙升榜"),
    ("427", "新歌榜"),
    ("135", "巅峰潮流榜"),
]

KW_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
KW_PLAY_UA = "Mozilla/5.0 (Linux; Android 10)"
KW_HM_NAME = "Hm_Iuvt_cdb524f42f23cer9b268564v7y735ewrq2324"
KW_BANGS = [
    (16, "热歌榜"),
    (17, "新歌榜"),
    (93, "飙升榜"),
    (22, "欧美榜"),
    (23, "日韩榜"),
    (26, "经典榜"),
    (145, "畅销榜"),
    (158, "短视频热歌"),
    (176, "DJ嗨歌榜"),
    (187, "流行趋势榜"),
    (12, "Billboard"),
    (13, "UK榜"),
    (14, "韩国榜"),
    (15, "日本榜"),
]
KW_SAMPLE_SIZE = 181521
KW_TIERS = [
    ("2000", "无损", "2000", "flac"),
    ("320", "高品质", "320", "mp3"),
    ("128", "标准", "128", "mp3"),
]

MG_APP = "https://app.c.nf.migu.cn"
MG_CMU = "https://c.musicapp.migu.cn"
MG_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
MG_UA_M = "Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"
MG_DECODE_KEY = "Jk8qzuePiJ1qE3mDYhLQ3T73DtDoAhLP"
MG_TIER_ORDER = [
    "ZQ",
    "SQ",
    "HQ",
    "PQ",
]
MG_TONE_PATH = {
    "PQ": ("标清高清/MP3_128_16_Stero", ".mp3"),
    "HQ": ("标清高清/MP3_320_16_Stero", ".mp3"),
    "SQ": ("歌曲下载/flac", ".flac"),
    "ZQ": ("歌曲下载/flac_24bit", ".flac"),
}
MG_CHARTS_FALLBACK = [
    ("83048887", "全网热歌榜"),
    ("27186466", "热歌榜"),
    ("27553319", "新歌榜"),
    ("27553408", "原创榜"),
    ("23189399", "内地榜"),
    ("23189800", "港台榜"),
    ("19190036", "欧美榜"),
    ("83176390", "国风热歌榜"),
]
MG_TAGS_SNAPSHOT = [
    ("1003449963", "精选"),
    ("1003449976", "官方"),
    ("1000001675", "国风"),
    ("1003449727", "厂牌"),
    ("1003449975", "达人"),
    ("1000001672", "流行"),
    ("1000001635", "经典老歌"),
    ("1000001795", "伤感"),
    ("1001076080", "电影"),
]

# ---------------- pure Python AES (encrypt only) ----------------
_SBOX = []
_INV_SBOX = []
_RCON = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1b, 0x36]


def _aes_init():
    return [
        0x63, 0x7c, 0x77, 0x7b, 0xf2, 0x6b, 0x6f, 0xc5, 0x30, 0x01, 0x67, 0x2b, 0xfe, 0xd7, 0xab, 0x76,
        0xca, 0x82, 0xc9, 0x7d, 0xfa, 0x59, 0x47, 0xf0, 0xad, 0xd4, 0xa2, 0xaf, 0x9c, 0xa4, 0x72, 0xc0,
        0xb7, 0xfd, 0x93, 0x26, 0x36, 0x3f, 0xf7, 0xcc, 0x34, 0xa5, 0xe5, 0xf1, 0x71, 0xd8, 0x31, 0x15,
        0x04, 0xc7, 0x23, 0xc3, 0x18, 0x96, 0x05, 0x9a, 0x07, 0x12, 0x80, 0xe2, 0xeb, 0x27, 0xb2, 0x75,
        0x09, 0x83, 0x2c, 0x1a, 0x1b, 0x6e, 0x5a, 0xa0, 0x52, 0x3b, 0xd6, 0xb3, 0x29, 0xe3, 0x2f, 0x84,
        0x53, 0xd1, 0x00, 0xed, 0x20, 0xfc, 0xb1, 0x5b, 0x6a, 0xcb, 0xbe, 0x39, 0x4a, 0x4c, 0x58, 0xcf,
        0xd0, 0xef, 0xaa, 0xfb, 0x43, 0x4d, 0x33, 0x85, 0x45, 0xf9, 0x02, 0x7f, 0x50, 0x3c, 0x9f, 0xa8,
        0x51, 0xa3, 0x40, 0x8f, 0x92, 0x9d, 0x38, 0xf5, 0xbc, 0xb6, 0xda, 0x21, 0x10, 0xff, 0xf3, 0xd2,
        0xcd, 0x0c, 0x13, 0xec, 0x5f, 0x97, 0x44, 0x17, 0xc4, 0xa7, 0x7e, 0x3d, 0x64, 0x5d, 0x19, 0x73,
        0x60, 0x81, 0x4f, 0xdc, 0x22, 0x2a, 0x90, 0x88, 0x46, 0xee, 0xb8, 0x14, 0xde, 0x5e, 0x0b, 0xdb,
        0xe0, 0x32, 0x3a, 0x0a, 0x49, 0x06, 0x24, 0x5c, 0xc2, 0xd3, 0xac, 0x62, 0x91, 0x95, 0xe4, 0x79,
        0xe7, 0xc8, 0x37, 0x6d, 0x8d, 0xd5, 0x4e, 0xa9, 0x6c, 0x56, 0xf4, 0xea, 0x65, 0x7a, 0xae, 0x08,
        0xba, 0x78, 0x25, 0x2e, 0x1c, 0xa6, 0xb4, 0xc6, 0xe8, 0xdd, 0x74, 0x1f, 0x4b, 0xbd, 0x8b, 0x8a,
        0x70, 0x3e, 0xb5, 0x66, 0x48, 0x03, 0xf6, 0x0e, 0x61, 0x35, 0x57, 0xb9, 0x86, 0xc1, 0x1d, 0x9e,
        0xe1, 0xf8, 0x98, 0x11, 0x69, 0xd9, 0x8e, 0x94, 0x9b, 0x1e, 0x87, 0xe9, 0xce, 0x55, 0x28, 0xdf,
        0x8c, 0xa1, 0x89, 0x0d, 0xbf, 0xe6, 0x42, 0x68, 0x41, 0x99, 0x2d, 0x0f, 0xb0, 0x54, 0xbb, 0x16,
    ]


_SBOX = _aes_init()


def _aes_expand(key):
    nk = len(key) // 4
    nr = nk + 6
    w = list(key)
    for i in range(nk, 4 * (nr + 1)):
        t = w[4 * (i - 1):4 * i]
        if i % nk == 0:
            t = [
                _SBOX[t[1]] ^ _RCON[i // nk - 1],
                _SBOX[t[2]],
                _SBOX[t[3]],
                _SBOX[t[0]],
            ]
        elif nk > 6 and i % nk == 4:
            t = [_SBOX[b] for b in t]
        base = w[4 * (i - nk):4 * (i - nk) + 4]
        w.extend([base[j] ^ t[j] for j in range(4)])
    return w, nr


def _xtime(a):
    return ((a << 1) & 0xff) ^ (0x1b if a & 0x80 else 0)


def _aes_encrypt_block(block, w, nr):
    s = [block[i] ^ w[i] for i in range(16)]
    for rnd in range(1, nr + 1):
        s = [_SBOX[b] for b in s]
        t = [0] * 16
        for c in range(4):
            for r in range(4):
                t[r + 4 * c] = s[r + 4 * ((c + r) % 4)]
        s = t
        if rnd < nr:
            t = [0] * 16
            for c in range(4):
                col = s[4 * c:4 * c + 4]
                t[4 * c + 0] = _xtime(col[0]) ^ (_xtime(col[1]) ^ col[1]) ^ col[2] ^ col[3]
                t[4 * c + 1] = col[0] ^ _xtime(col[1]) ^ (_xtime(col[2]) ^ col[2]) ^ col[3]
                t[4 * c + 2] = col[0] ^ col[1] ^ _xtime(col[2]) ^ (_xtime(col[3]) ^ col[3])
                t[4 * c + 3] = (_xtime(col[0]) ^ col[0]) ^ col[1] ^ col[2] ^ _xtime(col[3])
            s = t
        s = [s[i] ^ w[16 * rnd + i] for i in range(16)]
    return bytes(s)


def aes_encrypt(data, key, mode, iv=None):
    pad = 16 - (len(data) % 16)
    data = data + bytes([pad]) * pad
    w, nr = _aes_expand(key)
    out = bytearray()
    prev = iv
    for i in range(0, len(data), 16):
        blk = data[i:i + 16]
        if mode == "CBC":
            blk = bytes([blk[j] ^ prev[j] for j in range(16)])
        enc = _aes_encrypt_block(blk, w, nr)
        out.extend(enc)
        if mode == "CBC":
            prev = enc
    return bytes(out)


def _rsa_pkcs1_encrypt(msg, mod_hex, exp_hex):
    n = int(mod_hex, 16)
    e = int(exp_hex, 16)
    k = (n.bit_length() + 7) // 8
    ps_len = k - len(msg) - 3
    ps = bytearray()
    while len(ps) < ps_len:
        b = os.urandom(ps_len - len(ps) + 8)
        ps.extend([x for x in b if x != 0])
    em = b"\x00\x02" + bytes(ps[:ps_len]) + b"\x00" + msg
    c = pow(int.from_bytes(em, "big"), e, n)
    return c.to_bytes(k, "big").hex()


class Spider(BaseSpider):
    def init(self, extend=""):
        cfg = {}
        if extend:
            try:
                cfg = json.loads(extend) if isinstance(extend, str) else dict(extend)
            except Exception:
                cfg = {}
        self.cfg = cfg if isinstance(cfg, dict) else {}
        host = str(self.cfg.get("host") or "").strip()
        self.host = host.rstrip("/") if host.startswith("http") else DEFAULT_HOST
        self.siteUrl = self.host
        self._tx_periods = {}
        self._last_logs = []
        return None

    # ---------- config ----------
    def _cfg(self, key, dflt):
        v = self.cfg.get(key)
        return dflt if v is None else v

    def _ch_on(self, key):
        v = self._cfg(key, True)
        return not (v is False or v == 0 or v == "false")

    def _quality_pref(self):
        v = str(self._cfg("qualityPref", "无损优先"))
        if v in ("仅限无损", "lossless-only"):
            return "lossless-only"
        if v in ("有损即可", "lossy-ok"):
            return "lossy-ok"
        return "lossless-first"

    def _hyw_key(self):
        if "hywKey" in self.cfg:
            return str(self.cfg.get("hywKey") or "").strip()
        return HYW_KEY_DEF

    def _wy_cookie_raw(self):
        env = self.cfg.get("netease")
        if env is not None and str(env).strip():
            return str(env).strip()
        c = self.cfg.get("cookie")
        return str(c).strip() if c else ""

    def _wy_cookie(self):
        raw = self._wy_cookie_raw()
        if not raw:
            return ""
        return raw if "=" in raw else "MUSIC_U=" + raw

    def _wy_logged_in(self):
        return bool(self._wy_cookie())

    # ---------- cache (net.cached, TTL seconds at call sites) ----------
    def _cache_miss(self):
        raise Exception("cache miss")

    def _cget(self, key, dflt=None):
        try:
            return self.net.cached(
                key,
                {
                    "ttl": 60000,
                    "stale": False,
                },
                self._cache_miss,
            )
        except Exception:
            return dflt

    def _cset(self, key, val, ttl=0):
        ttl_ms = int(ttl * 1000) if ttl else 2592000000

        def loader():
            return val

        try:
            self.net.clearCache(key)
        except Exception:
            pass
        self.net.cached(
            key,
            {
                "ttl": ttl_ms,
                "stale": False,
            },
            loader,
        )

    # ---------- http ----------
    def _req(self, url, headers=None, body=None, buffer=0):
        opts = {
            "headers": headers or {},
            "timeout": 8000,
        }
        if buffer:
            opts["buffer"] = buffer
        if body is not None:
            opts["method"] = "POST"
            opts["body"] = body
        try:
            resp = self.net.req(url, opts)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        except Exception as e:
            raise Exception(str(e) or "网络请求失败")
        if not isinstance(resp, dict):
            raise Exception("网络无响应")
        if resp.get("error"):
            raise Exception(str(resp["error"]))
        return resp

    def _resp_text(self, resp):
        content = resp.get("content") if isinstance(resp, dict) else None
        if isinstance(content, bytes):
            return content.decode("utf-8", "replace")
        return str(content or "")

    def _header_get(self, headers, name):
        if not isinstance(headers, dict):
            return ""
        for k, v in headers.items():
            if str(k).lower() == name.lower():
                if isinstance(v, list):
                    return str(v[0]) if v else ""
                return str(v or "")
        return ""

    def _parse_resp(self, resp):
        code = resp.get("code") if isinstance(resp, dict) else None
        if not isinstance(code, int):
            raise Exception("网络无响应")
        if code < 200 or code >= 300:
            raise Exception("HTTP " + str(code))
        text = self._resp_text(resp).strip()
        if not text:
            raise Exception("接口返回空")
        try:
            d = json.loads(text)
        except Exception:
            raise Exception("接口返回非 JSON")
        if not isinstance(d, (dict, list)):
            raise Exception("接口返回无效")
        return d

    def _get_json(self, url, headers=None):
        resp = self._req(url, headers)
        return self._parse_resp(resp)

    def _probe_size(self, url, headers=None):
        try:
            h = dict(headers or {})
            h["Range"] = "bytes=0-0"
            resp = self._req(url, h, buffer=3)
            if resp.get("code") not in (200, 206):
                return None
            cr = self._header_get(resp.get("headers"), "Content-Range")
            m = re.search(r"/(\d+)\s*$", cr)
            if m:
                return int(m.group(1))
            cl = self._header_get(resp.get("headers"), "Content-Length")
            try:
                cln = int(cl)
            except Exception:
                cln = -1
            return cln if cln > 1 else None
        except Exception:
            return None

    def _media_format(self, url):
        path = str(url or "")
        for sep in ("?", "#"):
            i = path.find(sep)
            if i >= 0:
                path = path[:i]
        low = path.lower()
        for suf in MEDIA_SUFFIXES:
            if low.endswith(suf):
                return ""
        return "hls"

    # ---------- common helpers ----------
    def _err_short(self, e):
        return str(e)[:40]

    def _plat_headers(self, plat):
        if plat == "wy":
            return {
                "User-Agent": UA,
                "Referer": "https://music.163.com/",
            }
        if plat == "tx":
            return {
                "User-Agent": UA,
                "Referer": "https://y.qq.com/",
            }
        if plat == "kw":
            return {
                "User-Agent": KW_UA,
            }
        if plat == "mg":
            return {
                "User-Agent": MG_UA,
            }
        return {
            "User-Agent": "Mozilla/5.0",
        }

    def _strip_sign(self, url):
        s = str(url or "")
        qi = s.find("?")
        if qi < 0:
            return s
        base = s[:qi]
        parts = [p for p in s[qi + 1:].split("&") if p.split("=")[0] not in ("authSecret", "vuutv")]
        return base + "?" + "&".join(parts) if parts else base

    def _id_of(self, ref):
        if not ref:
            return ""
        if ref.get("plat") == "wy":
            return str(ref.get("sid") if ref.get("sid") is not None else "")
        if ref.get("plat") == "tx":
            return str(ref.get("mid") or "")
        if ref.get("plat") == "kw":
            return str(ref.get("rid") or "")
        if ref.get("plat") == "mg":
            return str(ref.get("cid") or "")
        return ""

    def _id_key(self, ref):
        return (ref.get("plat") if ref else "?") + ":" + self._id_of(ref)

    def _sub_ref(self, ref, plat):
        if not ref:
            return None
        if ref.get("plat") == plat:
            return ref
        return (ref.get("ids") or {}).get(plat)

    def _fold_str(self, s):
        out = []
        for ch in str(s or ""):
            c = ord(ch)
            if c == 0x3000:
                c = 0x20
            elif 0xFF01 <= c <= 0xFF5E:
                c -= 0xFEE0
            out.append(chr(c))
        return "".join(out).lower()

    def _alpha_num(self, s):
        f = self._fold_str(s)
        out = []
        for ch in f:
            c = ord(ch)
            if (
                (48 <= c <= 57)
                or (97 <= c <= 122)
                or (0x3400 <= c <= 0x9FFF)
                or (0xF900 <= c <= 0xFAFF)
                or (0x3040 <= c <= 0x30FF)
                or (0xAC00 <= c <= 0xD7AF)
            ):
                out.append(ch)
        return "".join(out)

    def _title_split(self, name):
        segs = []

        def _rep(m):
            for g in m.groups():
                if g:
                    segs.append(g)
                    break
            else:
                segs.append("")
            return " "

        base = re.sub(r"\(([^()]*)\)|（([^（）]*)）|\[([^\[\]]*)\]|【([^【】]*)】|\{([^{}]*)\}|｛([^｛｝]*)｝", _rep, str(name or ""))
        parts = re.split(r"\s+[-–—]\s+", base)
        base = parts[0]
        for i in range(1, len(parts)):
            segs.append(parts[i])
        return {
            "base": base,
            "segs": segs,
        }

    def _base_title(self, name):
        return self._alpha_num(self._title_split(name)["base"])

    def _seg_tags(self, seg):
        t = self._fold_str(seg)
        tags = []
        if re.search(r"live|现场|演唱会|音乐会|concert", t):
            tags.append("live")
        if re.search(r"伴奏|纯音乐|instrumental|karaoke|无人声|off?vocal", t):
            tags.append("inst")
        if re.search(r"remix|dj|加速|减速|sped|slowed|混音", t):
            tags.append("remix")
        if re.search(r"翻唱|cover|男声版|女声版|男生版|女生版", t):
            tags.append("cover")
        if re.search(r"重录|re-?record", t):
            tags.append("rerec")
        if re.search(r"不插电|acoustic|unplugged|钢琴|吉他|piano|guitar", t):
            tags.append("acoustic")
        if re.search(r"demo|小样", t):
            tags.append("demo")
        if not tags and (re.search(r"版", t) or re.search(r"version|ver\.", t)):
            tags.append("ver")
        return tags

    def _tag_set(self, name):
        split = self._title_split(name)
        s = set()
        for seg in split["segs"]:
            for tg in self._seg_tags(seg):
                s.add(tg)
        return ",".join(sorted(s))

    def _artist_tokens(self, artist):
        f = self._fold_str(artist or "")
        parts = re.split(r"/|、|,|，|&|×|\+|feat\.?|ft\.?", f)
        out = []
        for p in parts:
            a = self._alpha_num(p)
            if a:
                out.append(a)
        return out

    def _same_song(self, a, b):
        if not a or not b:
            return False
        ba = self._base_title(a.get("name"))
        bb = self._base_title(b.get("name"))
        if not ba or ba != bb:
            return False
        if self._tag_set(a.get("name")) != self._tag_set(b.get("name")):
            return False
        ta = self._artist_tokens(a.get("artist"))
        tb = self._artist_tokens(b.get("artist"))
        overlap = any(x in tb for x in ta)
        if not overlap:
            return False
        da = a.get("dt") or 0
        db = b.get("dt") or 0
        if da and db:
            return abs(da - db) <= max(3, da * 0.02)
        aa = self._alpha_num(a.get("album") or "")
        ab = self._alpha_num(b.get("album") or "")
        return bool(aa) and aa == ab

    def _judge(self, cand, meta_sec):
        if not cand or not cand.get("url"):
            return "trial"
        if cand.get("trialFlag"):
            return "trial"
        if meta_sec > 0:
            if (cand.get("size") or 0) > 0 and (cand.get("brBps") or 0) > 0:
                est = cand["size"] * 8 / cand["brBps"]
                if meta_sec - est > max(3, meta_sec * 0.02):
                    return "trial"
                return "full"
            if (cand.get("size") or 0) > 0 and cand["size"] < meta_sec * 6000:
                return "trial"
        return "unknown"

    def _pick_best(self, cands):
        best = None
        for c in cands:
            if best is None or (c.get("brBps") or 0) > (best.get("brBps") or 0):
                best = c
        return best

    def _quality_label(self, c):
        u = str((c or {}).get("url") or "")
        if re.search(r"\.flac\b", u, re.I):
            ext = "FLAC"
        elif re.search(r"\.m4a\b", u, re.I):
            ext = "M4A"
        elif re.search(r"\.mp3\b", u, re.I):
            ext = "MP3"
        else:
            ext = "音频"
        if c and c.get("brBps"):
            return ext + " · 约" + str(int(round(c["brBps"] / 1000))) + "kbps"
        return ext

    def _gate_pick(self, fulls, unknowns, pref):
        allc = fulls + unknowns
        if not allc:
            return {
                "win": None,
                "bestLossy": None,
            }
        lossy = [c for c in allc if not c.get("lossless")]
        best_lossy = self._pick_best(lossy) if lossy else None
        if pref == "lossy-ok":
            return {
                "win": fulls[0] if fulls else unknowns[0],
                "bestLossy": best_lossy,
            }
        lf = [c for c in fulls if c.get("lossless")]
        if lf:
            return {
                "win": self._pick_best(lf),
                "bestLossy": best_lossy,
            }
        if pref == "lossless-only":
            lu = [c for c in unknowns if c.get("lossless")]
            return {
                "win": lu[0] if lu else None,
                "bestLossy": best_lossy,
            }
        if fulls:
            w = self._pick_best(fulls)
            w["lossyWin"] = True
            return {
                "win": w,
                "bestLossy": best_lossy,
            }
        lu2 = [c for c in unknowns if c.get("lossless")]
        if lu2:
            return {
                "win": lu2[0],
                "bestLossy": best_lossy,
            }
        w2 = unknowns[0] if unknowns else None
        if w2:
            w2["lossyWin"] = True
        return {
            "win": w2,
            "bestLossy": best_lossy,
        }

    def _finish_cands(self, cands, dt):
        fulls = []
        unknowns = []
        for c in cands:
            j = self._judge(c, dt)
            if j == "full":
                fulls.append(c)
            elif j == "unknown":
                unknowns.append(c)
        return self._gate_pick(fulls, unknowns, self._quality_pref())

    def _has_lossless_full(self, cands, dt):
        for c in cands:
            if c.get("lossless") and self._judge(c, dt) == "full":
                return True
        return False

    def _fold_text(self, s):
        return re.sub(r"\s+", " ", str(s or "")).strip()

    def _sanitize_elem(self, s):
        return self._fold_text(s).replace("导演", "导·演")

    def _is_banned_body(self, text):
        if "\r" in text or "\n" in text:
            return True
        if "导演" in text:
            return True
        if "已为您解析汇聚" in text or "专线直连" in text:
            return True
        if "━" in text:
            return True
        if re.search(r"共\s*\d+\s*(集|首|期|部|曲)", text):
            return True
        if re.search(r"已装配前\s*\d+", text):
            return True
        return False

    def _summary(self, real_body, elements):
        sep = ""
        for _ in range(28):
            sep += "━"
        body = ""
        if real_body:
            cleaned = self._sanitize_elem(real_body)
            if cleaned and not self._is_banned_body(cleaned):
                body = cleaned
        if not body:
            parts = []
            for text in (elements or []):
                value = self._sanitize_elem(text)
                if value and not self._is_banned_body(value):
                    parts.append(value)
            body = " · ".join(parts)
            while body and self._is_banned_body(body) and len(parts) > 1:
                parts.pop()
                body = " · ".join(parts)
            if self._is_banned_body(body):
                body = ""
        lines = [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.siteUrl,
            sep,
        ]
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _song_remarks(self, ref):
        plat = ref.get("plat")
        if plat == "wy":
            if ref.get("fee") == 1:
                return "VIP 会员歌曲"
            if ref.get("fee") == 4:
                return "付费歌曲"
            return str(ref.get("q") or "")
        if plat == "tx":
            return "VIP 会员歌曲" if ref.get("vip") else ""
        if plat == "kw":
            if ref.get("fee"):
                return "VIP 会员歌曲" if ref.get("vip") else "付费歌曲"
            return str(ref.get("q") or "")
        if plat == "mg":
            return "付费歌曲" if ref.get("pqVip") else ""
        return ""

    def _card_ratio(self, item):
        ref = item.get("ref") or {}
        if ref.get("chartPlat"):
            return RECT_CHART
        if ref.get("plPlat"):
            return RECT_PLIST
        if ref.get("plat"):
            return RECT_SONG
        return None

    def _song_url(self, ref):
        if not ref:
            return ""
        if ref.get("plat") == "wy" and ref.get("sid") is not None and ref.get("sid") != "":
            return self.host + "/song?id=" + quote(str(ref["sid"]), safe="")
        if ref.get("plat") == "tx" and ref.get("mid"):
            return "https://y.qq.com/n/ryqq/songDetail/" + quote(str(ref["mid"]), safe="")
        if ref.get("plat") == "kw" and ref.get("rid"):
            return "https://www.kuwo.cn/play_detail/" + quote(str(ref["rid"]), safe="")
        if ref.get("plat") == "mg" and ref.get("cid"):
            return "https://music.migu.cn/v5/"
        return ""

    def _playlist_url(self, plat, pid):
        if plat == "wy":
            return self.host + "/playlist?id=" + quote(str(pid), safe="")
        if plat == "tx":
            return "https://y.qq.com/n/ryqq/playlistDetail/" + quote(str(pid), safe="")
        if plat == "kw":
            return "https://www.kuwo.cn/playlist_detail/" + quote(str(pid), safe="")
        if plat == "mg":
            return "https://music.migu.cn/v5/"
        return ""

    def _chart_url(self, plat, chart_id):
        if plat == "wy":
            return self.host + "/playlist?id=" + quote(str(chart_id), safe="")
        if plat == "tx":
            return "https://y.qq.com/n/ryqq/toplist/" + quote(str(chart_id), safe="")
        if plat == "kw":
            return "https://www.kuwo.cn/rankList"
        if plat == "mg":
            return "https://music.migu.cn/v5/"
        return ""

    # ---------- vod_id / episode value encoding ----------
    def _enc_ref(self, item_id, ref):
        raw = json.dumps(ref, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        return item_id + "@@" + base64.urlsafe_b64encode(raw).decode("ascii")

    def _dec_ref(self, vod_id):
        s = str(vod_id or "")
        if "@@" in s:
            try:
                raw = base64.urlsafe_b64decode(s.split("@@", 1)[1].encode("ascii"))
                return json.loads(raw.decode("utf-8"))
            except Exception:
                return {}
        return {}

    def _enc_ep(self, ref):
        raw = json.dumps(ref, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        return base64.urlsafe_b64encode(raw).decode("ascii")

    def _dec_ep(self, val):
        try:
            raw = base64.urlsafe_b64decode(str(val).encode("ascii"))
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def _card(self, item):
        pic = item.get("poster") or ""
        remarks = item.get("summary") or item.get("status") or ""
        card = {
            "vod_id": self._enc_ref(item["id"], item["ref"]),
            "vod_name": item.get("title") or "",
            "vod_pic": pic,
            "vod_remarks": remarks,
        }
        ratio = self._card_ratio(item)
        if ratio and pic:
            card["style"] = {
                "type": "rect",
                "ratio": ratio,
            }
        return card

    def _cards(self, items):
        return [self._card(it) for it in items if it and it.get("ref") is not None]

    # ================= NetEase (wy) =================
    _W_NONCE = "0CoJUm6Qyw8W8jud"
    _W_IV = "0102030405060708"
    _W_MOD = (
        "00e0b509f6259df8642dbc35662901477df22677ec152b5ff68ace615bb7b725152b3ab17a876aea8a5aa76d2e417629"
        "ec4ee341f56135fccf695280104e0312ecbda92557c93870114af6c9d05c4f7f0c3685b7a46bee255932575cce10b424"
        "d813cfe4875d3e82047b97ddef52741d546b8e289dc6935b3ece0462db0a22b8e7"
    )
    _W_EXP = "010001"
    _EAPI_PATH = "/api/song/enhance/player/url/v1"
    _EAPI_KEY = "e82ckenh8dichen8"

    def _wy_headers(self):
        h = {
            "User-Agent": UA,
            "Referer": self.host + "/",
        }
        ck = self._wy_cookie()
        if ck:
            h["Cookie"] = ck
        return h

    def _nme_parse(self, resp):
        code = resp.get("code") if isinstance(resp, dict) else None
        if not isinstance(code, int):
            raise Exception("网络无响应")
        if code < 200 or code >= 300:
            raise Exception("HTTP " + str(code))
        try:
            d = json.loads(self._resp_text(resp))
        except Exception:
            d = None
        if not isinstance(d, dict):
            raise Exception("接口返回无效")
        return d

    def _form_body(self, form):
        parts = []
        for k, v in (form or {}).items():
            parts.append(quote(str(k), safe="") + "=" + quote(str(v), safe=""))
        return "&".join(parts)

    def _nme_get(self, path):
        resp = self._req(self.host + path, self._wy_headers())
        d = self._nme_parse(resp)
        if d.get("code") is not None and d.get("code") != 200:
            raise Exception("接口错误 code=" + str(d.get("code")))
        return d

    def _nme_post_form(self, path, form):
        headers = dict(self._wy_headers())
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        resp = self._req(self.host + path, headers, body=self._form_body(form))
        d = self._nme_parse(resp)
        if d.get("code") is not None and d.get("code") != 200:
            raise Exception("接口错误 code=" + str(d.get("code")))
        return d

    def _nme_aes_b64(self, text, key_text):
        enc = aes_encrypt(text.encode("utf-8"), key_text.encode("utf-8"), "CBC", self._W_IV.encode("utf-8"))
        return base64.b64encode(enc).decode("ascii")

    def _nme_weapi(self, path, obj):
        sec_key = secrets.token_hex(8)
        params = self._nme_aes_b64(self._nme_aes_b64(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), self._W_NONCE), sec_key)
        enc_sec_key = _rsa_pkcs1_encrypt(sec_key[::-1].encode("utf-8"), self._W_MOD, self._W_EXP)
        csrf = ""
        m = re.search(r"(?:^|;\s*)__csrf=([^;]+)", self._wy_cookie())
        if m:
            csrf = m.group(1)
        body = "params=" + quote(params, safe="") + "&encSecKey=" + quote(enc_sec_key, safe="")
        headers = dict(self._wy_headers())
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        resp = self._req(self.host + "/weapi/" + path + "?csrf_token=" + quote(csrf, safe=""), headers, body=body)
        d = self._nme_parse(resp)
        if d.get("code") is not None and d.get("code") != 200:
            raise Exception("搜索接口错误 code=" + str(d.get("code")))
        return d

    def _nme_eapi_params(self, obj):
        text = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
        digest = hashlib.md5(("nobody" + self._EAPI_PATH + "use" + text + "md5forencrypt").encode("utf-8")).hexdigest()
        data = self._EAPI_PATH + "-36cd479b6b5-" + text + "-36cd479b6b5-" + digest
        hexv = aes_encrypt(data.encode("utf-8"), self._EAPI_KEY.encode("utf-8"), "ECB").hex()
        return hexv.upper()

    def _nme_v1_data(self, ids, level):
        params = self._nme_eapi_params({
            "ids": "[" + ",".join(str(i) for i in ids) + "]",
            "level": level,
            "encodeType": "flac",
        })
        ck = self._wy_cookie()
        headers = {
            "User-Agent": "NeteaseMusic/8.10.55 /android (Linux; Android 13)",
            "Referer": "https://music.163.com/",
            "Content-Type": "application/x-www-form-urlencoded",
            "Cookie": ((ck + "; ") if ck else "") + "os=android; appver=8.10.55; osver=13; deviceId=pyncm!; channel=netease",
        }
        resp = self._req(
            "https://interface3.music.163.com/eapi/song/enhance/player/url/v1",
            headers,
            body="params=" + quote(params, safe=""),
        )
        d = self._nme_parse(resp)
        if not isinstance(d.get("data"), list):
            return None
        return d["data"]

    def _nme_v1_url(self, sid, level):
        data = self._nme_v1_data([sid], level)
        if not data:
            return None
        return data[0]

    def _nme_v1_url_retry(self, sid, level, logs):
        vx = None
        try:
            vx = self._nme_v1_url(sid, level)
        except Exception as e:
            if logs is not None:
                logs.append("wy-v1(" + level + ")=" + self._err_short(e))
        if not vx and level in ("jymaster", "jyeffect"):
            self.net.sleep(600)
            try:
                vx = self._nme_v1_url(sid, level)
                if logs is not None:
                    logs.append("wy-v1(" + level + ")=重试" + ("拿到回包" if vx else "仍无回包"))
            except Exception as e:
                if logs is not None:
                    logs.append("wy-v1(" + level + ")重试=" + self._err_short(e))
        return vx

    def _wy_top_cache(self):
        return self._cget("agg:topcache", None) or {}

    def _wy_probe_top(self, sids):
        cache = self._wy_top_cache()
        want = []
        seen = set()
        for sid in sids or []:
            if sid is None:
                continue
            k = str(sid)
            if k in seen or k in cache:
                continue
            seen.add(k)
            want.append(sid)
        for i in range(0, len(want), 50):
            chunk = want[i:i + 50]
            rest = chunk
            try:
                data = self._nme_v1_data(chunk, "jymaster")
                by_id = {}
                if isinstance(data, list):
                    for x in data:
                        if x and x.get("id") is not None:
                            by_id[str(x["id"])] = x
                rest = []
                for sid in chunk:
                    x = by_id.get(str(sid))
                    if x and x.get("level") == "jymaster" and isinstance(x.get("size"), (int, float)) and x["size"] > 0:
                        cache[str(sid)] = "超清母带"
                    elif x and x.get("level") == "jyeffect" and isinstance(x.get("size"), (int, float)) and x["size"] > 0:
                        cache[str(sid)] = "高清臻音"
                    else:
                        rest.append(sid)
            except Exception:
                pass
            if rest:
                try:
                    data2 = self._nme_v1_data(rest, "jyeffect")
                    by_id2 = {}
                    if isinstance(data2, list):
                        for x in data2:
                            if x and x.get("id") is not None:
                                by_id2[str(x["id"])] = x
                    for sid in rest:
                        x = by_id2.get(str(sid))
                        is_jyeffect = (
                            x
                            and x.get("level") == "jyeffect"
                            and isinstance(x.get("size"), (int, float))
                            and x["size"] > 0
                        )
                        cache[str(sid)] = "高清臻音" if is_jyeffect else ""
                except Exception:
                    for sid in rest:
                        cache[str(sid)] = ""
        self._cset("agg:topcache", cache, 0)

    def _wy_apply_top(self, item):
        ref = item.get("ref") if item else None
        if not ref or ref.get("plat") != "wy" or ref.get("sid") is None:
            return
        top = self._wy_top_cache().get(str(ref["sid"]))
        if not top:
            return
        ref["q"] = top
        parts = []
        if ref.get("fee") == 1:
            parts.append("VIP")
        elif ref.get("fee") == 4:
            parts.append("付费")
        parts.append(top)
        tail = (ref["artist"] + " · " + ref["album"]) if ref.get("album") else (ref.get("artist") or "")
        if tail:
            parts.append(tail)
        if parts:
            item["summary"] = " · ".join(parts)
        else:
            item.pop("summary", None)

    def _wy_upgrade_items(self, items):
        if not isinstance(items, list) or not items:
            return items
        if not self._wy_logged_in():
            return items
        sids = [it["ref"]["sid"] for it in items if it and it.get("ref") and it["ref"].get("plat") == "wy" and it["ref"].get("sid") is not None]
        if sids:
            try:
                self._wy_probe_top(sids)
            except Exception:
                pass
            for it in items:
                self._wy_apply_top(it)
        return items

    def _nme_artists(self, t):
        arr = t.get("ar") or t.get("artists") or []
        return "/".join([a.get("name") for a in arr if a and a.get("name")])

    def _nme_tier(self, t):
        if (t.get("hr") or {}).get("br", 0) > 0:
            return "Hi-Res"
        if (t.get("sq") or {}).get("br", 0) > 0:
            return "无损"
        if (t.get("h") or {}).get("br", 0) > 0:
            return "320k"
        if (t.get("m") or {}).get("br", 0) > 0:
            return "192k"
        if (t.get("l") or {}).get("br", 0) > 0:
            return "128k"
        return ""

    def _wy_item(self, t, ctx=None):
        sid = t.get("id")
        artist = self._nme_artists(t)
        al = t.get("al") or t.get("album") or {}
        album = al.get("name") if isinstance(al, dict) and al.get("name") else ""
        pic = str(al.get("picUrl")) if isinstance(al, dict) and al.get("picUrl") else ""
        if pic.startswith("http:"):
            pic = "https:" + pic[5:]
        tier = self._nme_tier(t)
        fee = t.get("fee") or 0
        ref = {
            "plat": "wy",
            "sid": sid,
            "name": t.get("name") or "",
            "artist": artist,
            "album": album,
            "pic": pic,
            "dt": int(round((t.get("dt") or t.get("duration") or 0) / 1000)),
            "fee": fee,
            "q": tier,
            "ids": {},
        }
        if ctx:
            if ctx.get("src"):
                ref["src"] = ctx["src"]
            if ctx.get("srcId") is not None:
                ref["srcId"] = str(ctx["srcId"])
            if ctx.get("kw"):
                ref["kw"] = ctx["kw"]
            if ctx.get("page"):
                ref["page"] = ctx["page"]
            if isinstance(ctx.get("idx"), int):
                ref["idx"] = ctx["idx"]
        item = {
            "id": "wy:" + str(sid),
            "title": t.get("name") or str(sid),
            "ref": ref,
        }
        if pic:
            item["poster"] = pic
        parts = []
        if fee == 1:
            parts.append("VIP")
        elif fee == 4:
            parts.append("付费")
        if tier:
            parts.append(tier)
        tail = (artist + " · " + album) if album else artist
        if tail:
            parts.append(tail)
        if parts:
            item["summary"] = " · ".join(parts)
        if fee == 1:
            item["status"] = "VIP 会员歌曲"
        elif fee == 4:
            item["status"] = "付费歌曲"
        return item

    def _wy_pl_item(self, p):
        pic = str(p.get("coverImgUrl") or p.get("picUrl") or "")
        if pic.startswith("http:"):
            pic = "https:" + pic[5:]
        count = p.get("trackCount") if isinstance(p.get("trackCount"), (int, float)) else 0
        item = {
            "id": "wy:pl:" + str(p.get("id")),
            "title": p.get("name") or str(p.get("id")),
            "ref": {
                "plPlat": "wy",
                "pid": str(p.get("id")),
                "pname": p.get("name") or "",
                "ppic": pic,
                "pcount": int(count),
            },
        }
        if pic:
            item["poster"] = pic
        bits = []
        if count:
            bits.append(str(int(count)) + "首")
        if (p.get("creator") or {}).get("nickname"):
            bits.append(p["creator"]["nickname"])
        elif p.get("copywriter"):
            bits.append(p["copywriter"])
        if bits:
            item["summary"] = " · ".join(bits)
        return item

    def _wy_chart_tracks(self, chart_id):
        key = "agg:wy:chart:" + str(chart_id)
        items = self._cget(key, None)
        if not isinstance(items, list):
            tracks = None
            for attempt in range(2):
                d = self._nme_get("/api/v6/playlist/detail?id=" + quote(str(chart_id), safe="") + "&n=100000")
                tracks = (d.get("playlist") or {}).get("tracks")
                if isinstance(tracks, list) and tracks:
                    break
                tracks = None
            if tracks is None:
                raise ValueError("榜单数据无效")
            items = [self._wy_item(t, {
                "src": "chart",
                "srcId": chart_id,
                "idx": i,
            }) for i, t in enumerate(tracks)]
            self._cset(key, items, 3600)
        return self._wy_upgrade_items(items)

    def _wy_plaza_page(self, page):
        d = self._nme_get("/api/playlist/list?cat=" + quote("热门", safe="") + "&order=hot&limit=" + str(PAGE) + "&offset=" + str((page - 1) * PAGE))
        pls = d.get("playlists")
        if not isinstance(pls, list):
            raise Exception("歌单广场数据无效")
        items = [self._wy_pl_item(p) for p in pls]
        return items, len(pls), bool(d.get("more"))

    def _wy_playlist_full(self, pid):
        key = "agg:wy:plfull:" + str(pid)
        full = self._cget(key, None)
        if full and isinstance(full.get("items"), list):
            return full
        pl = None
        for attempt in range(2):
            d = self._nme_get("/api/v6/playlist/detail?id=" + quote(str(pid), safe="") + "&n=100000")
            pl = d.get("playlist")
            if isinstance(pl, dict):
                break
            pl = None
        if pl is None:
            raise ValueError("歌单数据无效")
        by_id = {}
        tracks = pl.get("tracks") if isinstance(pl.get("tracks"), list) else []
        for t in tracks:
            if t and t.get("id") is not None:
                by_id[str(t["id"])] = t
        ids = []
        if isinstance(pl.get("trackIds"), list) and pl["trackIds"]:
            ids = [x.get("id") for x in pl["trackIds"] if x and x.get("id") is not None]
        if not ids:
            ids = [t.get("id") for t in tracks]
        if len(ids) > 1000:
            ids = ids[:1000]
        missing = [i for i in ids if str(i) not in by_id]
        for i in range(0, len(missing), 200):
            chunk = missing[i:i + 200]
            c_param = json.dumps([{
                "id": x,
            } for x in chunk], separators=(",", ":"))
            try:
                dd = self._nme_get("/api/v3/song/detail?c=" + quote(c_param, safe=""))
            except Exception:
                dd = self._nme_post_form("/api/v3/song/detail", {
                    "c": c_param,
                    "ids": json.dumps(chunk, separators=(",", ":")),
                })
            songs = dd.get("songs") if dd else None
            if isinstance(songs, list):
                for s in songs:
                    if s and s.get("id") is not None:
                        by_id[str(s["id"])] = s
        items = []
        for i in ids:
            t = by_id.get(str(i))
            if t:
                items.append(self._wy_item(t, {
                    "src": "pl",
                    "srcId": pid,
                    "idx": len(items),
                }))
        count = pl["trackCount"] if isinstance(pl.get("trackCount"), (int, float)) else len(items)
        if not items and count:
            raise ValueError("歌单数据无效")
        pic = str(pl.get("coverImgUrl") or "")
        if pic.startswith("http:"):
            pic = "https:" + pic[5:]
        full = {
            "name": pl.get("name") or "",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "pic": pic,
            "desc": str(pl.get("description") or ""),
            "count": count,
            "items": items,
        }
        self._cset(key, full, 1800)
        return full

    def _wy_search_page(self, kw, page):
        key = "agg:wy:srch:" + kw + ":p" + str(page)
        cached = self._cget(key, None)
        if isinstance(cached, dict) and isinstance(cached.get("items"), list):
            return self._wy_upgrade_items(cached["items"]), cached.get("raw") or 0, cached.get("total") or 0
        items = None
        raw_n = 0
        song_count = 0
        last_err = None
        try:
            d = self._nme_weapi("cloudsearch/pc", {
                "s": kw,
                "type": 1,
                "limit": PAGE,
                "offset": (page - 1) * PAGE,
                "total": True,
                "csrf_token": "",
            })
            songs = (d.get("result") or {}).get("songs")
            if not isinstance(songs, list):
                raise Exception("搜索返回无效")
            if isinstance((d.get("result") or {}).get("songCount"), (int, float)):
                song_count = d["result"]["songCount"]
            raw_n = len(songs)
            items = [self._wy_item(t, {
                "src": "search",
                "kw": kw,
                "page": page,
                "idx": i,
            }) for i, t in enumerate(songs)]
        except Exception as e:
            last_err = e
        if items is None:
            try:
                d2 = self._nme_post_form("/api/cloudsearch/pc", {
                    "s": kw,
                    "type": 1,
                    "limit": PAGE,
                    "offset": (page - 1) * PAGE,
                    "total": True,
                })
                songs = (d2.get("result") or {}).get("songs")
                if not isinstance(songs, list):
                    raise Exception("搜索返回无效")
                if isinstance((d2.get("result") or {}).get("songCount"), (int, float)):
                    song_count = d2["result"]["songCount"]
                raw_n = len(songs)
                items = [self._wy_item(t, {
                    "src": "search",
                    "kw": kw,
                    "page": page,
                    "idx": i,
                }) for i, t in enumerate(songs)]
            except Exception as e:
                last_err = e
        if items is None and page == 1:
            d3 = self._nme_get("/api/search/suggest/web?s=" + quote(kw, safe=""))
            songs = (d3.get("result") or {}).get("songs")
            if not isinstance(songs, list):
                raise last_err or Exception("搜索不可用")
            raw_n = len(songs)
            items = [self._wy_item(t, {
                "src": "search",
                "kw": kw,
                "page": page,
                "idx": i,
            }) for i, t in enumerate(songs)]
        if items is None:
            raise last_err or Exception("搜索不可用")
        self._cset(key, {
            "items": items,
            "raw": raw_n,
            "total": song_count,
        }, 1800)
        return self._wy_upgrade_items(items), raw_n, song_count

    def _wy_search_queue_items(self, kw, start_page):
        items = []
        page = start_page or 1
        while len(items) < 100:
            try:
                page_items, raw_n, song_count = self._wy_search_page(kw, page)
            except Exception:
                break
            if not isinstance(page_items, list) or not page_items:
                break
            items = items + page_items
            if raw_n < PAGE:
                break
            if isinstance(song_count, (int, float)) and song_count and page * PAGE >= song_count:
                break
            page += 1
        return items[:100]

    def _wy_queue_for(self, ref):
        try:
            if ref.get("src") == "chart" and ref.get("srcId"):
                return self._wy_chart_tracks(ref["srcId"])
            if ref.get("src") == "pl" and ref.get("srcId"):
                return self._wy_playlist_full(ref["srcId"])["items"]
            if ref.get("src") == "search" and ref.get("kw"):
                return self._wy_search_queue_items(ref["kw"], ref.get("page") or 1)
        except Exception:
            return None
        return None

    def _wy_uid(self):
        ck = self._wy_cookie()
        if not ck:
            return None
        key = "agg:wy:uid:" + str(len(ck)) + ":" + ck[-6:]
        uid = self._cget(key, None)
        if uid is not None:
            return uid if uid else None
        uid = None
        try:
            d = self._nme_get("/api/nuser/account/get")
            prof = d.get("profile") if d else None
            if prof and prof.get("userId"):
                uid = prof["userId"]
            elif d and (d.get("account") or {}).get("id"):
                uid = d["account"]["id"]
        except Exception:
            uid = None
        self._cset(key, uid or 0, 600)
        return uid

    def _wy_user_playlists(self, uid):
        key = "agg:wy:uplist:" + str(uid)
        allp = self._cget(key, None)
        if isinstance(allp, list):
            return allp
        allp = []
        offset = 0
        for _ in range(3):
            d = self._nme_get("/api/user/playlist?uid=" + quote(str(uid), safe="") + "&limit=1000&offset=" + str(offset))
            pls = d.get("playlist") if d else None
            if not isinstance(pls, list):
                raise Exception("歌单列表无效")
            allp.extend(pls)
            if not d.get("more") or not pls:
                break
            offset += len(pls)
        self._cset(key, allp, 900)
        return allp

    def _wy_liked_items(self):
        uid = self._wy_uid()
        if not uid:
            return None
        pls = self._wy_user_playlists(uid)
        liked = None
        for p in pls:
            if p and p.get("specialType") == 5:
                liked = p
                break
        if not liked:
            for p in pls:
                creator_id = (p.get("creator") or {}).get("userId") if p else None
                if (
                    p
                    and creator_id is not None
                    and str(p["creator"]["userId"]) == str(uid)
                    and "喜欢的音乐" in str(p.get("name") or "")
                ):
                    liked = p
                    break
        if not liked:
            return None
        return self._wy_playlist_full(liked.get("id"))["items"]

    def _wy_charts(self):
        key = "agg:wy:charts"
        cached = self._cget(key, None)
        if isinstance(cached, list) and cached:
            return cached
        try:
            d = self._nme_get("/api/toplist")
            lst = d.get("list") if isinstance(d.get("list"), list) else []
            out = []
            for it in lst:
                if it and it.get("id") is not None and it.get("name"):
                    pic = str(it.get("coverImgUrl") or "")
                    if pic.startswith("http:"):
                        pic = "https:" + pic[5:]
                    out.append({
                        "id": str(it["id"]),
                        "name": str(it["name"]),
                        "pic": pic,
                    })
            if len(out) >= 5:
                self._cset(key, out, 21600)
                return out
        except Exception:
            pass
        return [{
            "id": i,
            "name": n,
            "pic": "",
        } for i, n in NME_CHARTS]

    # ================= QQ (tx) =================
    def _tx_call(self, module, method, param):
        body = json.dumps({
            "comm": {
                "ct": 11,
                "cv": "1003006",
                "uin": "0",
            },
            "req": {
                "module": module,
                "method": method,
                "param": param or {},
            },
        },
                          ensure_ascii=False, separators=(",", ":"))
        resp = self._req(
            "https://u.y.qq.com/cgi-bin/musicu.fcg",
            {
                "User-Agent": UA,
                "Referer": "https://y.qq.com/",
                "Content-Type": "application/json",
            },
            body=body.encode("utf-8"),
        )
        d = self._parse_resp(resp)
        if d.get("code") is not None and d.get("code") != 0:
            raise Exception("QQ 接口错误 code=" + str(d.get("code")))
        req = d.get("req") or {}
        if req.get("code") is not None and req.get("code") != 0:
            raise Exception("QQ 接口错误 code=" + str(req.get("code")))
        return req.get("data") or {}

    def _tx_pic(self, album_mid):
        return "https://y.gtimg.cn/music/photo_new/T002R300x300M000" + album_mid + ".jpg" if album_mid else ""

    def _tx_item(self, s, ctx=None):
        if not s:
            return None
        mid = str(s.get("mid") or s.get("songmid") or s.get("songMid") or "")
        if not mid:
            return None
        name = str(s.get("name") or s.get("title") or s.get("songname") or s.get("songName") or "")
        artist = ""
        if isinstance(s.get("singer"), list):
            artist = "/".join([(a.get("name") or a.get("title")) for a in s["singer"] if a and (a.get("name") or a.get("title"))])
        elif isinstance(s.get("singer"), str):
            artist = s["singer"]
        alb = s.get("album") or {}
        if isinstance(alb, dict):
            album_mid = str(alb.get("mid") or s.get("albummid") or s.get("albumMid") or "")
            album = str(alb.get("name") or s.get("albumname") or s.get("albumName") or "")
        else:
            album_mid = str(s.get("albummid") or s.get("albumMid") or "")
            album = str(s.get("albumname") or s.get("albumName") or "")
        pic = self._tx_pic(album_mid)
        pay = s.get("pay") or {}
        vip_flags = (
            pay.get("pay_play"),
            pay.get("payplay"),
            pay.get("payPlay"),
            s.get("payplay"),
            s.get("pay_play"),
        )
        vip = 1 if 1 in vip_flags else 0
        try:
            dt = int(s.get("interval") or s.get("duration") or 0)
        except Exception:
            dt = 0
        ref = {
            "plat": "tx",
            "mid": mid,
            "sid": s.get("id") or s.get("songid") or s.get("songId") or "",
            "name": name,
            "artist": artist,
            "album": album,
            "pic": pic,
            "dt": dt,
            "vip": vip,
            "ids": {},
        }
        if ctx:
            if ctx.get("src"):
                ref["src"] = ctx["src"]
            if ctx.get("srcId") is not None:
                ref["srcId"] = str(ctx["srcId"])
            if ctx.get("kw"):
                ref["kw"] = ctx["kw"]
            if ctx.get("page"):
                ref["page"] = ctx["page"]
            if isinstance(ctx.get("idx"), int):
                ref["idx"] = ctx["idx"]
        item = {
            "id": "tx:" + mid,
            "title": name or mid,
            "ref": ref,
        }
        if pic:
            item["poster"] = pic
        parts = []
        if vip:
            parts.append("VIP")
        tail = (artist + " · " + album) if album else artist
        if tail:
            parts.append(tail)
        if parts:
            item["summary"] = " · ".join(parts)
        if vip:
            item["status"] = "VIP 会员歌曲"
        return item

    def _tx_charts(self):
        key = "agg:tx:charts4"
        cached = self._cget(key, None)
        if isinstance(cached, list) and cached:
            for c in cached:
                if c and c.get("period"):
                    self._tx_periods[str(c["id"])] = str(c["period"])
            return cached
        try:
            data = self._tx_call("music.musicToplist.Toplist", "GetAll", {})
            out = []
            seen = set()
            groups = data.get("group") if isinstance(data.get("group"), list) else []
            for g in groups:
                lst = (g.get("toplist") or g.get("list")) if isinstance(g, dict) else []
                for it in lst or []:
                    if not it or it.get("topId") is None:
                        continue
                    cid = str(it["topId"])
                    if cid == "506" or cid in seen:
                        continue
                    seen.add(cid)
                    pic = str(
                        it.get("headPicUrl")
                        or it.get("frontPicUrl")
                        or it.get("mbHeadPicUrl")
                        or it.get("picUrl")
                        or it.get("pic_v12")
                        or it.get("headPic")
                        or it.get("pic")
                        or ""
                    )
                    if pic.startswith("http:"):
                        pic = "https:" + pic[5:]
                    period = str(it.get("period") or "")
                    if period:
                        self._tx_periods[cid] = period
                    out.append({
                        "id": cid,
                        "name": str(it.get("title") or it.get("topTitle") or "榜单"),
                        "pic": pic,
                        "period": period,
                    })
            if out:
                self._tx_chart_pics(out)
                self._cset(key, out, 21600)
                return out
        except Exception:
            pass
        stat = [{
            "id": i,
            "name": n,
            "pic": "",
            "period": "",
        } for i, n in ATX_STATIC_CHARTS]
        self._tx_chart_pics(stat)
        return stat

    def _tx_chart_pic_one(self, c):
        try:
            url = ("https://c.y.qq.com/v8/fcg-bin/fcg_v8_toplist_cp.fcg?topid=" + quote(str(c["id"]), safe="")
                   + "&song_begin=0&song_num=1&format=json&g_tk=5381&inCharset=utf-8&outCharset=utf-8&notice=0")
            d = self._get_json(url, {
                "User-Agent": UA,
                "Referer": "https://y.qq.com/",
            })
            pic = str(((d.get("topinfo") or {}).get("pic_v12") or (d.get("topinfo") or {}).get("pic")) or "")
            if pic.startswith("http:"):
                pic = "https:" + pic[5:]
            if pic:
                c["pic"] = pic
        except Exception:
            pass

    def _tx_chart_pics(self, out):
        miss = [c for c in out if not c.get("pic")]
        if not miss:
            return
        for c in miss:
            self._tx_chart_pic_one(c)
        for c in out:
            if not c.get("pic"):
                self._tx_chart_pic_one(c)

    def _tx_chart_tracks(self, top_id):
        key = "agg:tx:chart3:" + str(top_id)
        items = self._cget(key, None)
        if not isinstance(items, list):
            items = []
            leg_code = [None]

            def fetch_detail(period):
                param = {
                    "topId": int(top_id) if str(top_id).isdigit() else 26,
                    "offset": 0,
                    "num": 300,
                }
                if period:
                    param["period"] = period
                data = self._tx_call("music.musicToplist.Toplist", "GetDetail", param)
                songs = data.get("songInfoList") if isinstance(data.get("songInfoList"), list) else (
                    data.get("songlist") if isinstance(data.get("songlist"), list) else (
                        data.get("song") if isinstance(data.get("song"), list) else []))
                out = []
                for i, s in enumerate(songs):
                    it = self._tx_item(s, {
                        "src": "chart",
                        "srcId": top_id,
                        "idx": i,
                    })
                    if it:
                        out.append(it)
                return out

            period = self._tx_periods.get(str(top_id), "")
            try:
                items = fetch_detail(period)
            except Exception as e:
                items = []
                leg_code[0] = str(e)
            if not items and not period:
                try:
                    self._tx_charts()
                    period = self._tx_periods.get(str(top_id), "")
                    if period:
                        items = fetch_detail(period)
                except Exception as e:
                    if leg_code[0] is None:
                        leg_code[0] = str(e)
            if not items:
                try:
                    url = ("https://c.y.qq.com/v8/fcg-bin/fcg_v8_toplist_cp.fcg?topid=" + quote(str(top_id), safe="")
                           + "&song_begin=0&song_num=300&format=json&g_tk=5381&inCharset=utf-8&outCharset=utf-8&notice=0")
                    d = self._get_json(url, {
                        "User-Agent": UA,
                        "Referer": "https://y.qq.com/",
                    })
                    if d.get("code") is not None and d.get("code") != 0:
                        raise Exception("QQ 榜单错误 code=" + str(d.get("code")))
                    lst = d.get("songlist") if isinstance(d.get("songlist"), list) else []
                    for i, e in enumerate(lst):
                        it = self._tx_item(e.get("data") if isinstance(e, dict) else None, {
                            "src": "chart",
                            "srcId": top_id,
                            "idx": i,
                        })
                        if it:
                            items.append(it)
                except Exception as e:
                    if leg_code[0] is None:
                        leg_code[0] = str(e)
            if not items:
                if leg_code[0]:
                    raise ValueError("QQ 榜单不存在或数据无效：" + leg_code[0])
                raise ValueError("QQ 榜单数据无效")
            self._cset(key, items, 1800)
        return items

    def _tx_pl_item(self, p):
        tid = str(p.get("tid") or p.get("dissid") or p.get("id") or "")
        if not tid:
            return None
        pic = str(p.get("cover_url_medium") or p.get("cover_url") or p.get("imgurl") or p.get("logo") or "")
        if pic.startswith("http:"):
            pic = "https:" + pic[5:]
        try:
            count = int(p.get("song_count") or p.get("songnum") or 0)
        except Exception:
            count = len(p["song_ids"]) if isinstance(p.get("song_ids"), list) else 0
        item = {
            "id": "tx:pl:" + tid,
            "title": str(p.get("title") or p.get("dissname") or "歌单"),
            "ref": {
                "plPlat": "tx",
                "pid": tid,
                "pname": str(p.get("title") or p.get("dissname") or ""),
                "ppic": pic,
                "pcount": count,
            },
        }
        if pic:
            item["poster"] = pic
        bits = []
        if count:
            bits.append(str(count) + "首")
        if (p.get("creator") or {}).get("name"):
            bits.append(p["creator"]["name"])
        elif (p.get("creator_info") or {}).get("nick") or (p.get("creator_info") or {}).get("name"):
            bits.append((p.get("creator_info") or {}).get("nick") or (p.get("creator_info") or {}).get("name"))
        elif p.get("nickname"):
            bits.append(p["nickname"])
        if bits:
            item["summary"] = " · ".join(bits)
        return item

    def _tx_plaza_page(self, page):
        size = 30
        try:
            data = self._tx_call("playlist.PlaylistCategory", "get_playlist_by_tag",
                                 {
                                     "id": 10000000,
                                     "sin": (page - 1) * size,
                                     "size": size,
                                     "order": 5,
                                 })
            lst = data.get("v_playlist") if isinstance(data.get("v_playlist"), list) else (
                data.get("playlists") if isinstance(data.get("playlists"), list) else (
                    data.get("list") if isinstance(data.get("list"), list) else []))
            out = []
            for p in lst:
                it = self._tx_pl_item(p)
                if it:
                    out.append(it)
            if out:
                return out, len(lst)
        except Exception:
            pass
        sin = (page - 1) * size
        url = (
            "https://c.y.qq.com/splcloud/fcgi-bin/fcg_get_diss_by_tag.fcg?picmid=1&g_tk=5381&format=json"
            "&inCharset=utf8&outCharset=utf-8&notice=0&platform=yqq.json&needNewCode=0&categoryId=10000000&sortId=5&sin="
               + str(sin) + "&ein=" + str(sin + size - 1))
        d = self._get_json(url, {
            "User-Agent": UA,
            "Referer": "https://y.qq.com/",
        })
        lst = (d.get("data") or {}).get("list") or []
        out = []
        for p in lst:
            it = self._tx_pl_item(p)
            if it:
                out.append(it)
        return out, len(lst)

    def _tx_diss_tracks(self, tid):
        key = "agg:tx:plfull:" + str(tid)
        full = self._cget(key, None)
        if full and isinstance(full.get("items"), list):
            return full
        items = []
        name = ""
        pic = ""
        desc = ""
        count = 0
        leg_code = None
        primary_ok = False
        try:
            data = self._tx_call("music.srfDissInfo.aiDissInfo", "uniform_get_Dissinfo",
                                 {
                                     "disstid": int(tid) if str(tid).isdigit() else tid,
                                     "song_begin": 0,
                                     "song_num": 300,
                                 })
            if data.get("code") is not None and data.get("code") != 0:
                raise Exception("QQ 歌单错误 code=" + str(data.get("code")))
            primary_ok = True
            dirinfo = data.get("dirinfo") if isinstance(data.get("dirinfo"), dict) else {}
            name = str(dirinfo.get("title") or data.get("dissname") or data.get("title") or "")
            pic = str(dirinfo.get("picurl") or "")
            if pic.startswith("http:"):
                pic = "https:" + pic[5:]
            desc = str(dirinfo.get("desc") or "")
            count = data["total_song_num"] if isinstance(data.get("total_song_num"), (int, float)) else 0
            songs = data.get("songlist") if isinstance(data.get("songlist"), list) else []
            for i, s in enumerate(songs):
                it = self._tx_item(s, {
                    "src": "pl",
                    "srcId": tid,
                    "idx": i,
                })
                if it:
                    items.append(it)
        except Exception as e:
            leg_code = str(e)
            items = []
        if not items and not primary_ok:
            url = ("https://c.y.qq.com/qzone/fcg-bin/fcg_ucc_getcdinfo_byids_cp.fcg?type=1&disstid=" + quote(str(tid), safe="")
                   + "&utf8=1&loginUin=0&format=json&g_tk=5381&inCharset=utf-8&outCharset=utf-8")
            d = self._get_json(url, {
                "User-Agent": UA,
                "Referer": "https://y.qq.com/",
            })
            cd = (d.get("cdlist") or [
                {},
            ])[0] if isinstance(d.get("cdlist"), list) and d.get("cdlist") else None
            if cd is None:
                if leg_code:
                    raise ValueError("QQ 歌单不存在或已失效：" + leg_code)
                raise ValueError("QQ 歌单数据无效")
            songs = cd.get("songlist") if isinstance(cd.get("songlist"), list) else []
            for i, s in enumerate(songs):
                it = self._tx_item(s, {
                    "src": "pl",
                    "srcId": tid,
                    "idx": i,
                })
                if it:
                    items.append(it)
            name = str(cd.get("dissname") or name or "")
            desc = str(cd.get("desc") or desc or "")
            count = len(items)
        if not items and count:
            raise ValueError("QQ 歌单数据无效")
        full = {
            "name": name,
            "pic": pic,
            "desc": desc,
            "count": count or len(items),
            "items": items,
        }
        self._cset(key, full, 1800)
        return full

    def _tx_search_page(self, kw, page):
        key = "agg:tx:srch:" + kw + ":p" + str(page)
        cached = self._cget(key, None)
        if isinstance(cached, dict) and isinstance(cached.get("items"), list):
            return cached["items"], cached.get("raw") or 0, cached.get("total") or 0
        url = "https://c.y.qq.com/soso/fcgi-bin/client_search_cp?p=" + str(page) + "&n=30&w=" + quote(kw, safe="") + "&format=json&cr=1"
        d = self._get_json(url, {
            "User-Agent": UA,
            "Referer": "https://y.qq.com/",
        })
        if d.get("code") is not None and d.get("code") != 0:
            raise Exception("QQ 搜索错误 code=" + str(d.get("code")))
        song = (d.get("data") or {}).get("song") or {}
        lst = song.get("list") or []
        totalnum = song["totalnum"] if isinstance(song.get("totalnum"), (int, float)) else 0
        items = []
        for i, s in enumerate(lst):
            it = self._tx_item(s, {
                "src": "search",
                "kw": kw,
                "page": page,
                "idx": i,
            })
            if it:
                items.append(it)
        self._cset(key, {
            "items": items,
            "raw": len(lst),
            "total": totalnum,
        }, 1800)
        return items, len(lst), totalnum

    def _tx_search_queue_items(self, kw, start_page):
        items = []
        page = start_page or 1
        start = start_page or 1
        while len(items) < 100 and page < start + 4:
            try:
                part, raw_n, totalnum = self._tx_search_page(kw, page)
            except Exception:
                break
            if not part:
                break
            items = items + part
            if raw_n < 30:
                break
            if totalnum and page * 30 >= totalnum:
                break
            page += 1
        return items[:100]

    def _tx_queue_for(self, ref):
        try:
            if ref.get("src") == "chart" and ref.get("srcId"):
                return self._tx_chart_tracks(ref["srcId"])
            if ref.get("src") == "pl" and ref.get("srcId"):
                return self._tx_diss_tracks(ref["srcId"])["items"]
            if ref.get("src") == "search" and ref.get("kw"):
                return self._tx_search_queue_items(ref["kw"], ref.get("page") or 1)
        except Exception:
            return None
        return None

    # ================= Kuwo (kw) =================
    def _kw_qs(self, obj):
        parts = []
        for k, v in obj.items():
            if v is None:
                continue
            parts.append(quote(str(k), safe="") + "=" + quote(str(v), safe=""))
        return "&".join(parts)

    def _kw_req_id(self):
        def b36(n):
            if n == 0:
                return "0"
            digits = "0123456789abcdefghijklmnopqrstuvwxyz"
            out = ""
            while n:
                out = digits[n % 36] + out
                n //= 36
            return out

        return "kw" + b36(int(time.time() * 1000)) + b36(secrets.randbelow(1000000))

    def _kw_secret(self, t, e):
        if not e:
            return None

        def char_at(s, i):
            return s[i] if 0 <= i < len(s) else ""

        n = ""
        for i in range(len(e)):
            n += str(ord(e[i]))
        o = len(n) // 5
        rtxt = char_at(n, o) + char_at(n, 2 * o) + char_at(n, 3 * o) + char_at(n, 4 * o) + char_at(n, 5 * o)
        r = int(rtxt) if rtxt else 0
        c = math.ceil(len(e) / 2)
        l = 2 ** 31 - 1
        if r < 2:
            return None
        d = int(round(1e9 * (secrets.randbelow(10 ** 9) / 10 ** 9))) % 10 ** 8
        n = n + str(d)
        while len(n) > 10:
            a = self._js_parse_int(n[:10])
            b = self._js_parse_int(n[10:])
            n = self._js_num_str(a + b)
        nv = (r * int(n) + c) % l
        h = ""
        for i in range(len(t)):
            g = ord(t[i]) ^ math.floor(nv / l * 255)
            h += ("0" + format(g, "x")) if g < 16 else format(g, "x")
            nv = (r * nv + c) % l
        dh = format(d, "x")
        while len(dh) < 8:
            dh = "0" + dh
        return h + dh

    def _js_parse_int(self, s):
        m = re.match(r"\s*[+-]?\d+", str(s))
        if not m:
            return float("nan")
        txt = m.group(0).strip()
        try:
            return float(int(txt))
        except OverflowError:
            return math.inf if not txt.startswith("-") else -math.inf

    def _js_num_str(self, x):
        if x == x and abs(x) < 1e21 and x == int(x):
            return str(int(x))
        return repr(float(x))

    def _kw_pick_cookie(self, headers, name):
        if not headers:
            return ""
        raw = None
        for k in headers.keys():
            if str(k).lower() == "set-cookie":
                raw = headers[k]
                break
        if raw is None:
            return ""
        arr = raw if isinstance(raw, list) else [raw]
        for v in arr:
            m = re.search(re.escape(name) + r"=([^;]+)", str(v))
            if m:
                return m.group(1)
        return ""

    def _kw_token(self, force=False):
        if not force:
            cached = self._cget("agg:kw:token", None)
            if isinstance(cached, str) and cached:
                return cached
        r = self._req("https://www.kuwo.cn/", {
            "User-Agent": KW_UA,
        })
        v = self._kw_pick_cookie(r.get("headers"), KW_HM_NAME)
        if not v:
            raise Exception("酷我令牌获取失败")
        self._cset("agg:kw:token", v, 43200)
        return v

    def _kw_api(self, path, params, is_retry=False):
        token = self._kw_token(is_retry)
        p = {
            "httpsStatus": 1,
            "plat": "web_www",
            "reqId": self._kw_req_id(),
            "from": "",
        }
        for k, v in params.items():
            p[k] = v
        r = self._req(
            "https://www.kuwo.cn" + path + "?" + self._kw_qs(p),
            {
                "User-Agent": KW_UA,
                "Referer": "https://www.kuwo.cn/",
                "Secret": self._kw_secret(token, KW_HM_NAME) or "",
                "Cookie": KW_HM_NAME + "=" + token,
            },
        )
        code = r.get("code")
        try:
            d = json.loads(self._resp_text(r))
        except Exception:
            d = None
        if (not isinstance(d, dict) or (isinstance(code, int) and code >= 500)) and not is_retry:
            return self._kw_api(path, params, True)
        if not isinstance(d, dict):
            raise Exception("酷我接口返回异常")
        if d.get("success") is False and re.search(r"illegal", str(d.get("message") or ""), re.I) and not is_retry:
            self._cset("agg:kw:token", "", 1)
            return self._kw_api(path, params, True)
        return d

    def _kw_fee_info(self, s):
        pi = s.get("payInfo") or {}
        fee = False
        if s.get("isListenFee") is not None:
            fee = s.get("isListenFee") is True or str(s.get("isListenFee")) == "true"
        elif pi and str(pi.get("limitfree")) != "1":
            fee = str(pi.get("listen_fragment")) == "1" or str(s.get("tpay")) == "1"
        ft = pi.get("feeType") or {}
        vip = fee and str(ft.get("vip")) == "1"
        return {
            "fee": fee,
            "vip": vip,
        }

    def _kw_tier_label(self, s):
        if s.get("hasLossless") is not None:
            return "无损" if s.get("hasLossless") else "320k"
        mm = str(s.get("MINFO") or "")
        nn = str(s.get("N_MINFO") or "")
        if re.search(r"level:(zply|zpga)", nn):
            return "Hi-Res"
        if re.search(r"format:flac", mm):
            return "无损"
        if re.search(r"bitrate:320,format:mp3", mm):
            return "320k"
        if re.search(r"bitrate:128", mm):
            return "128k"
        return ""

    def _kw_cover(self, pic):
        p = str(pic or "")
        if "/albumcover/120/" in p:
            p = p.replace("/albumcover/120/", "/albumcover/500/")
        if "/starheads/120/" in p:
            p = p.replace("/starheads/120/", "/starheads/500/")
        return p

    def _kw_item(self, row, ctx=None):
        ref = {
            "plat": "kw",
            "rid": row.get("rid"),
            "name": row.get("name") or "",
            "artist": row.get("artist") or "",
            "album": row.get("album") or "",
            "pic": row.get("pic") or "",
            "dt": row.get("duration") or 0,
            "fee": 1 if row.get("fee") else 0,
            "vip": 1 if row.get("vip") else 0,
            "q": row.get("q") or "",
            "ids": {},
        }
        if ctx:
            if ctx.get("src"):
                ref["src"] = ctx["src"]
            if ctx.get("srcId") is not None:
                ref["srcId"] = str(ctx["srcId"])
            if ctx.get("kw"):
                ref["kw"] = ctx["kw"]
            if ctx.get("page"):
                ref["page"] = ctx["page"]
            if isinstance(ctx.get("idx"), int):
                ref["idx"] = ctx["idx"]
        item = {
            "id": "kw:" + str(row.get("rid")),
            "title": row.get("name") or row.get("rid"),
            "ref": ref,
        }
        if row.get("pic"):
            item["poster"] = row["pic"]
        parts = []
        if row.get("fee"):
            parts.append("VIP" if row.get("vip") else "付费")
        if row.get("q"):
            parts.append(row["q"])
        tail = (row.get("artist") or "") + (" · " + row["album"] if row.get("album") else "")
        if tail:
            parts.append(tail)
        if parts:
            item["summary"] = " · ".join(parts)
        if row.get("fee"):
            item["status"] = "VIP 会员歌曲" if row.get("vip") else "付费歌曲"
        return item

    def _kw_row_site(self, s):
        fi = self._kw_fee_info(s)
        return {
            "rid": str(s["rid"]) if s.get("rid") is not None else str(s.get("musicrid") or "").replace("MUSIC_", ""),
            "name": s.get("name") or "",
            "artist": s.get("artist") or "",
            "album": s.get("album") or "",
            "pic": self._kw_cover(s.get("pic") or ""),
            "duration": int(s["duration"]) if str(s.get("duration") or "").lstrip("-").isdigit() else 0,
            "fee": fi["fee"],
            "vip": fi["vip"],
            "q": self._kw_tier_label(s),
        }

    def _kw_row_search(self, s):
        pic = ""
        short = s.get("web_albumpic_short") or ""
        if short:
            pic = "https://img1.kuwo.cn/star/albumcover/500/" + "/".join(short.split("/")[1:])
        row = {
            "rid": str(s.get("MUSICRID") or "").replace("MUSIC_", ""),
            "name": s.get("NAME") or s.get("SONGNAME") or "",
            "artist": s.get("ARTIST") or "",
            "album": s.get("ALBUM") or "",
            "pic": pic,
            "duration": int(s["DURATION"]) if str(s.get("DURATION") or "").lstrip("-").isdigit() else 0,
            "payInfo": s.get("payInfo"),
            "tpay": s.get("tpay"),
            "MINFO": s.get("MINFO"),
            "N_MINFO": s.get("N_MINFO"),
            "isListenFee": None,
        }
        fi = self._kw_fee_info(row)
        row["fee"] = fi["fee"]
        row["vip"] = fi["vip"]
        row["q"] = self._kw_tier_label(row)
        return row

    def _kw_bang_page(self, bang_id, page):
        key = "agg:kw:bang:" + str(bang_id) + ":" + str(page)
        cached = self._cget(key, None)
        if isinstance(cached, dict) and isinstance(cached.get("items"), list):
            return cached["items"], cached.get("raw") or 0
        d = self._kw_api("/api/www/bang/bang/musicList", {
            "bangId": bang_id,
            "pn": page,
            "rn": PAGE,
        })
        if d.get("code") != 200:
            raise Exception("酷我榜单接口异常：" + str(d.get("msg") or d.get("message") or d.get("code")))
        lst = (d.get("data") or {}).get("musicList") or []
        items = [self._kw_item(self._kw_row_site(s), {
            "src": "bang",
            "srcId": bang_id,
            "page": page,
            "idx": i,
        }) for i, s in enumerate(lst)]
        self._cset(key, {
            "items": items,
            "raw": len(lst),
        }, 600)
        return items, len(lst)

    def _kw_search_page(self, keyword, page):
        key = "agg:kw:srch:" + keyword + ":" + str(page)
        cached = self._cget(key, None)
        if isinstance(cached, dict) and isinstance(cached.get("items"), list):
            return cached["items"], cached.get("raw") or 0, cached.get("total") or 0
        qs = self._kw_qs({
            "client": "kt",
            "all": keyword,
            "pn": page - 1,
            "rn": PAGE,
            "uid": "794762570",
            "ver": "kwpro_9.5.0.0",
            "vipver": 1,
            "show_copyright_off": 1,
            "newver": 1,
            "ft": "music",
            "cluster": 0,
            "strategy": 2012,
            "encoding": "utf8",
            "rformat": "json",
            "vermerge": 1,
            "mobi": 1,
            "issubtitle": 1,
        })
        r = self._req("http://search.kuwo.cn/r.s?" + qs, {
            "User-Agent": KW_UA,
        })
        try:
            d = json.loads(self._resp_text(r))
        except Exception:
            d = None
        if not isinstance(d, dict):
            raise Exception("酷我搜索接口返回异常")
        lst = d.get("abslist") or []
        try:
            total = int(d.get("TOTAL") or 0)
        except Exception:
            total = 0
        items = [self._kw_item(self._kw_row_search(s), {
            "src": "search",
            "kw": keyword,
            "page": page,
            "idx": i,
        }) for i, s in enumerate(lst)]
        self._cset(key, {
            "items": items,
            "raw": len(lst),
            "total": total,
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        }, 600)
        return items, len(lst), total

    def _kw_pl_item(self, p):
        pid = str(p.get("id")) if p.get("id") is not None else ""
        if not pid:
            return None
        pic = p.get("img500") or p.get("img") or ""
        try:
            total = int(p.get("total") if p.get("total") is not None else p.get("musicnum") or 0)
        except Exception:
            total = 0
        item = {
            "id": "kw:pl:" + pid,
            "title": p.get("name") or p.get("title") or "",
            "ref": {
                "plPlat": "kw",
                "pid": pid,
                "pname": p.get("name") or p.get("title") or "",
                "ppic": pic,
                "pcount": total,
            },
        }
        if pic:
            item["poster"] = pic
        bits = []
        if total:
            bits.append(str(total) + " 首")
        uname = p.get("uname") or p.get("userName") or ""
        if uname:
            bits.append(uname)
        if bits:
            item["summary"] = " · ".join(bits)
        return item

    def _kw_plaza_page(self, page):
        key = "agg:kw:plrcm:" + str(page)
        cached = self._cget(key, None)
        if isinstance(cached, dict) and isinstance(cached.get("items"), list):
            return cached["items"], cached.get("raw") or 0
        d = self._kw_api("/api/www/rcm/index/playlist", {
            "id": "rcm",
            "pn": page,
            "rn": PAGE,
        })
        if d.get("code") != 200:
            raise Exception("酷我推荐歌单接口异常：" + str(d.get("msg") or d.get("message") or d.get("code")))
        lst = (d.get("data") or {}).get("list") or []
        items = []
        for p in lst:
            it = self._kw_pl_item(p)
            if it:
                items.append(it)
        self._cset(key, {
            "items": items,
            "raw": len(lst),
        }, 600)
        return items, len(lst)

    def _kw_playlist_full(self, pid):
        key = "agg:kw:plfull:" + str(pid)
        hit = self._cget(key, None)
        if hit and isinstance(hit.get("items"), list):
            return hit
        rows = []
        total = 0
        name = ""
        pic = ""
        desc = ""
        for pn in range(1, 11):
            d = self._kw_api("/api/www/playlist/playListInfo", {
                "pid": pid,
                "pn": pn,
                "rn": PAGE,
            })
            if d.get("code") != 200:
                if pn == 1:
                    raise Exception("酷我歌单详情接口异常：" + str(d.get("msg") or d.get("message") or d.get("code")))
                break
            data = d.get("data") or {}
            if pn == 1:
                if str(data.get("id")) != str(pid):
                    raise ValueError("酷我歌单不存在")
                name = str(data.get("name") or "")
                pic = str(data.get("img500") or data.get("img") or "")
                desc = str(data.get("desc") or "")
            try:
                total = int(data.get("total") or 0) or total
            except Exception:
                pass
            lst = data.get("musicList") or []
            rows.extend(lst)
            if not lst or len(rows) >= total or len(rows) >= 300:
                break
        rows = rows[:300]
        items = [self._kw_item(self._kw_row_site(s), {
            "src": "plist",
            "srcId": pid,
            "page": i // PAGE + 1,
            "idx": i,
        }) for i, s in enumerate(rows)]
        if not items and total:
            raise ValueError("酷我歌单数据无效")
        out = {
            "items": items,
            "name": name,
            "pic": pic,
            "desc": desc,
            "count": total or len(rows),
        }
        self._cset(key, out, 600)
        return out

    def _kw_queue_for(self, ref):
        try:
            if ref.get("src") == "bang" and ref.get("srcId"):
                page = ref.get("page") or 1
                items, raw_n = self._kw_bang_page(ref["srcId"], page)
                if items and (not isinstance(ref.get("idx"), int) or len(items) - (ref["idx"] % PAGE) < 30):
                    try:
                        more, _raw2 = self._kw_bang_page(ref["srcId"], page + 1)
                        items = items + more
                    except Exception:
                        pass
                return items
            if ref.get("src") == "search" and ref.get("kw"):
                items = []
                start_page = ref.get("page") or 1
                p = start_page
                while p < start_page + 3 and len(items) < 100:
                    part, raw_n, total = self._kw_search_page(ref["kw"], p)
                    if not part:
                        break
                    items = items + part
                    if raw_n < PAGE:
                        break
                    p += 1
                return items
            if ref.get("src") == "plist" and ref.get("srcId"):
                return self._kw_playlist_full(ref["srcId"])["items"]
        except Exception:
            return None
        return None

    def _kw_nmobi_url(self, rid, tier):
        url = "https://nmobi.kuwo.cn/mobi.s?" + self._kw_qs({
            "f": "web",
            "user": "0",
            "source": "kwplayer_ar_4.4.2.7_B_nuoweida_vh.apk",
            "type": "convert_url_with_sign",
            "rid": rid,
            "bitrate": tier[2],
            "format": tier[3],
        })
        r = self._req(url, {
            "User-Agent": KW_PLAY_UA,
        })
        try:
            d = json.loads(self._resp_text(r))
        except Exception:
            d = None
        if isinstance(d, dict) and d.get("code") == 200 and (d.get("data") or {}).get("url") and str(d["data"]["url"]) != "None":
            return str(d["data"]["url"])
        return ""

    def _kw_anti_url(self, rid):
        path = "/anti.s?type=convert_url&format=mp3&response=url&rid=MUSIC_" + quote(str(rid), safe="")
        for base in ("https://antiserver.kuwo.cn", "http://antiserver.kuwo.cn"):
            try:
                r = self._req(base + path, {
                    "User-Agent": KW_UA,
                })
                t = self._resp_text(r).strip()
                if re.match(r"https?://", t, re.I):
                    return t.split()[0]
            except Exception:
                pass
        return ""

    def _kw_bangs(self):
        pics = self._cget("agg:kw:bangpics2", None)
        if not isinstance(pics, dict):
            pics = {}
            try:
                d = self._kw_api("/api/www/bang/index/bangList", {})
                lst = d.get("data") if isinstance(d.get("data"), list) else []
                for b in lst:
                    if b and b.get("id") is not None and b.get("pic"):
                        pics[str(b["id"])] = self._kw_cover(str(b["pic"]))
            except Exception:
                pass
            miss = [b for b in KW_BANGS if not pics.get(str(b[0]))]
            for bid, _n in miss:
                try:
                    d = self._kw_api("/api/www/bang/bang/musicList", {
                        "bangId": bid,
                        "pn": 1,
                        "rn": 1,
                    })
                    row = (d.get("data") or {}).get("musicList") if isinstance((d.get("data") or {}).get("musicList"), list) else []
                    row = row[0] if row else None
                    p = row.get("pic") or row.get("albumpic") if row else None
                    if p:
                        pics[str(bid)] = self._kw_cover(str(p))
                except Exception:
                    pass
            if pics:
                self._cset("agg:kw:bangpics2", pics, 21600)
        return [{
            "id": str(b[0]),
            "name": b[1],
            "pic": pics.get(str(b[0]), ""),
        } for b in KW_BANGS]

    # ================= Migu (mg) =================
    def _mg_parse(self, resp):
        code = resp.get("code") if isinstance(resp, dict) else None
        if not isinstance(code, int):
            raise Exception("网络无响应")
        if code < 200 or code >= 300:
            raise Exception("HTTP " + str(code))
        try:
            d = json.loads(self._resp_text(resp))
        except Exception:
            d = None
        if not isinstance(d, dict):
            raise Exception("接口返回无效")
        return d

    def _mg_get(self, url, ua=None):
        resp = self._req(url, {
            "User-Agent": ua or MG_UA,
        })
        d = self._mg_parse(resp)
        if d.get("code") is not None and d.get("code") != "000000":
            raise Exception("接口错误 code=" + str(d.get("code")))
        return d

    def _mg_decrypt(self, raw):
        b = raw if isinstance(raw, bytes) else base64.b64decode(str(raw))
        if len(b) < 5 or b[0] != 171 or b[1] != 205 or b[2] != 1:
            raise Exception("取链回包格式异常")
        r = b[3]
        key = MG_DECODE_KEY
        out = bytearray(len(b) - 4)
        for i in range(4, len(b)):
            out[i - 4] = (b[i] + r - ord(key[(i - 4) % len(key)])) & 255
        return json.loads(out.decode("utf-8", "replace"))

    def _mg_uuid(self):
        chars = "0123456789ABCDEF"
        s = ""
        for i in range(36):
            if i in (8, 13, 18, 23):
                s += "-"
                continue
            if i == 14:
                s += "4"
                continue
            v = secrets.randbelow(16)
            s += chars[(v & 3) | 8] if i == 19 else chars[v]
        return s

    def _mg_listen_headers(self):
        return {
            "channel": "014X031",
            "subchannel": "014X031",
            "pacmtoken": "",
            "deviceId": self._mg_uuid(),
            "ua": "Android_migu",
            "version": "6.8.8",
            "activityId": "MUSIC-WWW",
            "birth": "h5page",
            "signature": "1",
            "timestamp": str(int(time.time() * 1000)),
            "referer": "https://music.migu.cn/",
            "User-Agent": MG_UA,
        }

    def _mg_listen_outcome(self, d):
        if not isinstance(d, dict):
            raise Exception("取链返回无效")
        if d.get("code") != "000000":
            return {
                "err": "接口错误 code=" + str(d.get("code")),
            }
        data = d.get("data") or {}
        if data.get("url"):
            return {
                "url": str(data["url"]),
            }
        cc = str(data.get("cannotCode") or "")
        if cc == "440001":
            return {
                "err": "咪咕按地区限制这首歌的播放（版权方要求）",
                "region": True,
            }
        dlg = (data.get("dialogInfo") or {}).get("text") if isinstance(data.get("dialogInfo"), dict) else ""
        if dlg:
            return {
                "err": str(dlg),
                "paid": True,
            }
        if cc:
            return {
                "err": "这首歌暂时不能播放（" + cc + "）",
                "paid": True,
            }
        return {
            "err": "没拿到播放地址",
        }

    def _mg_listen_pc(self, cid, cp, tone_flag):
        url = (MG_APP + "/strategy/pc/listen/v2.0?contentId=" + quote(str(cid), safe="")
               + "&copyrightId=" + quote(str(cp), safe="") + "&scene=&netType=01&resourceType=2&toneFlag=" + tone_flag)
        resp = self._req(url, self._mg_listen_headers(), buffer=3)
        code = resp.get("code")
        if not isinstance(code, int) or code < 200 or code >= 300:
            raise Exception("HTTP " + str(code if isinstance(code, int) else ""))
        d = self._mg_decrypt(resp.get("content"))
        return self._mg_listen_outcome(d)

    def _mg_change_quality(self, url, target):
        t = MG_TONE_PATH.get(target)
        if not t:
            return url
        base = str(url)
        query = ""
        qi = base.find("?")
        if qi >= 0:
            query = ""
            base = base[:qi]
        dec = base
        try:
            dec = unquote(base)
        except Exception:
            pass
        src_key = None
        for k in MG_TIER_ORDER:
            if MG_TONE_PATH[k][0] in dec:
                src_key = k
                break
        if not src_key or src_key == target:
            return base + query
        dec = dec.replace(MG_TONE_PATH[src_key][0], t[0])
        ext = MG_TONE_PATH[src_key][1]
        if dec.endswith(ext):
            dec = dec[:-len(ext)] + t[1]
        return quote(dec, safe=":/?#[]@!$&'()*+,;=%~") + query

    def _mg_listen_h5(self, cid, cp, tone_flag):
        url = (MG_CMU + "/strategy/listen-url/h5/v2.4?contentId=" + quote(str(cid), safe="")
               + "&copyrightId=" + quote(str(cp), safe="")
               + "&resourceType=2&netType=01&toneFlag=PQ&scene=&lowerQualityContentId=" + quote(str(cid), safe=""))
        headers = {
            "birth": "h5page",
            "channel": "014X031",
            "Referer": "https://y.migu.cn/",
            "location-data": "30.6698676660,104.1229614820",
            "location-info": "",
            "User-Agent": MG_UA_M,
        }
        resp = self._req(url, headers, buffer=3)
        code = resp.get("code")
        if not isinstance(code, int) or code < 200 or code >= 300:
            raise Exception("HTTP " + str(code if isinstance(code, int) else ""))
        d = self._mg_decrypt(resp.get("content"))
        out = self._mg_listen_outcome(d)
        if out.get("url") and tone_flag != "PQ":
            out["url"] = self._mg_change_quality(out["url"], tone_flag)
        return out

    def _mg_is_trial_url(self, url):
        dec = str(url or "")
        try:
            dec = unquote(dec)
        except Exception:
            pass
        return "全曲试听" in dec

    def _mg_tags_have_vip(self, tags):
        if not isinstance(tags, list):
            return False
        return any(str(t).lower() == "vip" for t in tags)

    def _mg_formats(self, raw_list):
        seen = {}
        vip_seen = {}
        free_seen = {}
        pq_vip = False
        if isinstance(raw_list, list):
            for f in raw_list:
                if not isinstance(f, dict):
                    continue
                ft = str(f.get("formatType") or "").upper()
                if ft.startswith("ZQ"):
                    ft = "ZQ"
                if ft not in MG_TIER_ORDER:
                    continue
                seen[ft] = True
                vip = (self._mg_tags_have_vip(f.get("showTags")) or self._mg_tags_have_vip(f.get("showTag"))
                       or self._mg_tags_have_vip(f.get("showTagsNew")) or self._mg_tags_have_vip(f.get("showTagNew")))
                if vip:
                    vip_seen[ft] = True
                else:
                    free_seen[ft] = True
                if ft == "PQ" and vip:
                    pq_vip = True
        return {
            "fmts": [t for t in MG_TIER_ORDER if seen.get(t)],
            "pqVip": pq_vip,
            "vipFmts": [t for t in MG_TIER_ORDER if seen.get(t) and vip_seen.get(t) and not free_seen.get(t)],
        }

    def _mg_artists(self, lst, single=None):
        names = []
        if isinstance(lst, list):
            for a in lst:
                if a is None:
                    continue
                n = a if isinstance(a, str) else (a.get("name") or a.get("singerName") or "")
                if n:
                    names.append(str(n))
        if not names and single:
            names.append(str(single))
        return "、".join(names)

    def _mg_pick_img(self, *args):
        for v in args:
            if not isinstance(v, str) or not v:
                continue
            if v.startswith("http:"):
                return "https:" + v[5:]
            if v.startswith("https:"):
                return v
            if v.startswith("//"):
                return "https:" + v
            return "https://d.musicapp.migu.cn" + (v if v.startswith("/") else "/" + v)
        return ""

    def _mg_norm_full(self, r):
        if not isinstance(r, dict):
            return None
        cid = str(r.get("contentId") or "")
        if not cid:
            return None
        fmt = self._mg_formats(r.get("audioFormats") or r.get("newRateFormats"))
        pic = self._mg_pick_img(r.get("img3"), r.get("img2"), r.get("img1"))
        if not pic and isinstance(r.get("albumImgs"), list) and r["albumImgs"]:
            srt = sorted(r["albumImgs"], key=lambda a: str((a or {}).get("imgSizeType") or ""), reverse=True)
            pic = self._mg_pick_img((srt[0] or {}).get("img") if srt else None)
        if not pic and isinstance(r.get("imgItems"), list) and r["imgItems"]:
            pic = self._mg_pick_img(r["imgItems"][-1].get("img"))
        return {
            "cid": cid,
            "cp": str(r.get("copyrightId") or r.get("ringCopyrightId") or ""),
            "sid": str(r.get("songId") or r.get("id") or ""),
            "name": str(r.get("songName") or r.get("name") or cid),
            "artist": self._mg_artists(r.get("singerList") or r.get("artists") or r.get("singers"), r.get("singer")),
            "album": str(r.get("album") or r.get("albumName") or ""),
            "pic": pic,
            "dur": r["duration"] if isinstance(r.get("duration"), (int, float)) else 0,
            "fmts": fmt["fmts"],
            "pqVip": fmt["pqVip"],
            "vipFmts": fmt["vipFmts"],
        }

    def _mg_norm_rank(self, it):
        if not isinstance(it, dict):
            return None
        cid = str(it.get("resId") or "")
        if not cid:
            return None
        inner = None
        if isinstance(it.get("songData"), str) and it["songData"]:
            try:
                inner = json.loads(it["songData"])
            except Exception:
                inner = None
        if inner:
            inner["contentId"] = inner.get("contentId") or cid
            inner["copyrightId"] = inner.get("copyrightId") or it.get("copyrightId") or ""
            inner["songId"] = inner.get("songId") or it.get("songId") or ""
            song = self._mg_norm_full(inner)
            if song:
                if not song["pic"]:
                    song["pic"] = self._mg_pick_img(it.get("img"))
                if not song["name"] or song["name"] == cid:
                    song["name"] = str(it.get("txt") or song["name"])
                if not song["artist"]:
                    song["artist"] = str(it.get("txt2") or "")
                if not song["album"]:
                    song["album"] = str(it.get("txt3") or "")
                return song
        seen = {}
        if isinstance(it.get("qualities"), list):
            for q in it["qualities"]:
                s = str(q).lower()
                if s == "pq":
                    seen["PQ"] = True
                elif s == "hq":
                    seen["HQ"] = True
                elif s in ("asq", "isq"):
                    seen["SQ"] = True
                elif s in ("azq24", "izq24"):
                    seen["ZQ"] = True
        rank_fmts = [t for t in MG_TIER_ORDER if seen.get(t)]
        rank_pq_vip = str(it.get("vip") or "") == "1"
        return {
            "cid": cid,
            "cp": str(it.get("copyrightId") or ""),
            "sid": str(it.get("songId") or ""),
            "name": str(it.get("txt") or cid),
            "artist": str(it.get("txt2") or ""),
            "album": str(it.get("txt3") or ""),
            "pic": self._mg_pick_img(it.get("img")),
            "dur": 0,
            "fmts": rank_fmts,
            "pqVip": rank_pq_vip,
            "vipFmts": list(rank_fmts) if rank_pq_vip else [],
        }

    def _mg_norm_search_all(self, it):
        if not isinstance(it, dict):
            return None
        cid = str(it.get("contentId") or "")
        if not cid:
            return None
        pic = ""
        if isinstance(it.get("imgItems"), list) and it["imgItems"]:
            pic = self._mg_pick_img(it["imgItems"][-1].get("img"))
        fmt = self._mg_formats(it.get("tones"))
        album = ""
        if isinstance(it.get("albums"), list) and it["albums"]:
            album = str(it["albums"][0].get("albumName") or it["albums"][0].get("name") or "")
        else:
            album = str(it.get("album") or "")
        return {
            "cid": cid,
            "cp": str(it.get("copyrightId") or ""),
            "sid": str(it.get("id") or ""),
            "name": str(it.get("songName") or it.get("name") or cid),
            "artist": self._mg_artists(it.get("singers") or it.get("singerList")),
            "album": album,
            "pic": pic,
            "dur": 0,
            "fmts": fmt["fmts"] if fmt["fmts"] else list(MG_TIER_ORDER),
            "pqVip": fmt["pqVip"],
            "vipFmts": fmt["vipFmts"],
        }

    def _mg_item(self, song, ctx=None):
        ref = {
            "plat": "mg",
            "cid": song["cid"],
            "cp": song["cp"],
            "msid": song["sid"],
            "name": song["name"],
            "artist": song["artist"],
            "album": song["album"],
            "pic": song["pic"],
            "dt": song.get("dur") or 0,
            "fmts": song.get("fmts") or [],
            "pqVip": bool(song.get("pqVip")),
            "ids": {},
        }
        if ctx:
            if ctx.get("src"):
                ref["src"] = ctx["src"]
            if ctx.get("srcId") is not None:
                ref["srcId"] = str(ctx["srcId"])
            if ctx.get("kw"):
                ref["kw"] = ctx["kw"]
            if ctx.get("page"):
                ref["page"] = ctx["page"]
            if isinstance(ctx.get("idx"), int):
                ref["idx"] = ctx["idx"]
        item = {
            "id": "mg:" + song["cid"],
            "title": song["name"],
            "ref": ref,
        }
        if song.get("pic"):
            item["poster"] = song["pic"]
        parts = []
        if song.get("pqVip"):
            parts.append("付费")
        top = song["fmts"][0] if song.get("fmts") else ""
        if top == "ZQ":
            parts.append("24bit")
        elif top == "SQ":
            parts.append("无损")
        elif top == "HQ":
            parts.append("320k")
        parts.insert(0, "咪咕")
        tail = (song["artist"] + " · " + song["album"]) if song.get("album") else song.get("artist", "")
        if tail:
            parts.append(tail)
        item["summary"] = " · ".join(parts)
        if song.get("pqVip"):
            item["status"] = "付费歌曲"
        return item

    def _mg_charts(self):
        cached = self._cget("agg:mg:charts", None)
        if isinstance(cached, list) and cached:
            return cached
        try:
            d = self._mg_get(MG_APP + "/pc/bmw/rank/rank-index/v1.0")
            out = []
            seen = set()
            sections = (d.get("data") or {}).get("contents") or []
            for sec in sections:
                lst = (sec or {}).get("contents") or []
                for it in lst:
                    if not it or not it.get("rankId") or not it.get("rankName"):
                        continue
                    cid = str(it["rankId"])
                    if cid in seen:
                        continue
                    seen.add(cid)
                    out.append({
                        "id": cid,
                        "name": str(it["rankName"]),
                        "pic": self._mg_pick_img(it.get("imageUrl")),
                    })
            if out:
                self._cset("agg:mg:charts", out, 3600)
                return out
        except Exception:
            pass
        return [{
            "id": i,
            "name": n,
            "pic": "",
        } for i, n in MG_CHARTS_FALLBACK]

    def _mg_rank_page(self, rank_id, page):
        d = self._mg_get(MG_APP + "/bmw/rank/rank-info/v1.0?pageNo=" + str(page) + "&rankId=" + quote(str(rank_id), safe=""))
        data = d.get("data") or {}
        lst = data.get("contents") or []
        songs = []
        for it in lst:
            s = self._mg_norm_rank(it)
            if s:
                songs.append(s)
        return songs, len(lst), bool(data.get("hasNextPage"))

    def _mg_rank_items(self, rank_id, page):
        songs, raw_n, has_next = self._mg_rank_page(rank_id, page)
        items = [self._mg_item(s, {
            "src": "rank",
            "srcId": rank_id,
            "page": page,
            "idx": i,
        }) for i, s in enumerate(songs)]
        return items, raw_n, has_next

    def _mg_playlists_by_tag(self, tag_id, page):
        url = (
            MG_APP
            + "/MIGUM3.0/v1.0/template/musiclistplaza-listbytag?templateVersion=1&tagId="
            + quote(str(tag_id), safe="")
            + "&pageNumber="
            + str(page)
        )
        d = self._mg_get(url)
        item_list = (((d.get("data") or {}).get("contentItemList") or {}).get("itemList")) or []
        out = []
        for it in item_list:
            if not it or not it.get("actionUrl"):
                continue
            m = re.search(r"song-list-info\?id=(\d+)", str(it["actionUrl"]))
            if not m:
                continue
            pid = m.group(1)
            pic = self._mg_pick_img(it.get("imageUrl"))
            item = {
                "id": "mg:pl:" + pid,
                "title": str(it.get("title") or "歌单"),
                "ref": {
                    "plPlat": "mg",
                    "pid": pid,
                    "pname": str(it.get("title") or ""),
                    "ppic": pic,
                    "pcount": 0,
                },
            }
            if pic:
                item["poster"] = pic
            parts = []
            if it.get("playNum"):
                parts.append("播放 " + str(it["playNum"]))
            if it.get("subTitle"):
                parts.append(str(it["subTitle"]))
            if parts:
                item["summary"] = " · ".join(parts)
            out.append(item)
        return out, len(item_list)

    def _mg_playlist_songs(self, pid):
        songs = []
        total = 0
        for attempt in range(2):
            songs = []
            total = 0
            for page in range(1, 4):
                url = (
                    MG_APP
                    + "/MIGUM3.0/resource/playlist/song/v2.0?pageNo="
                    + str(page)
                    + "&pageSize=100&playlistId="
                    + quote(str(pid), safe="")
                )
                d = self._mg_get(url)
                lst = (d.get("data") or {}).get("songList") or []
                for r in lst:
                    s = self._mg_norm_full(r)
                    if s:
                        songs.append(s)
                total = (d.get("data") or {}).get("totalCount")
                total = total if isinstance(total, (int, float)) else 0
                if not lst or (total and len(songs) >= total):
                    break
            if songs or not total:
                break
        if not songs and total:
            raise ValueError("咪咕歌单数据无效")
        return songs, total

    def _mg_playlist_info(self, pid):
        d = self._mg_get(MG_APP + "/resource/playlist/v2.0?playlistId=" + quote(str(pid), safe=""))
        data = d.get("data") or {}
        return {
            "name": str(data.get("title") or ""),
            "pic": self._mg_pick_img(
                (data.get("imgItem") or {}).get("img") if isinstance(data.get("imgItem"), dict) else None,
                data.get("originalImgUrl"),
            ),
            "summary": str(data.get("summary") or ""),
            "count": data["musicNum"] if isinstance(data.get("musicNum"), (int, float)) else 0,
        }

    def _mg_search_songs(self, kw, page):
        try:
            d = self._mg_get(MG_APP + "/bmw/search/song/v1.0?pageNo=" + str(page) + "&text=" + quote(kw, safe=""))
            data = d.get("data") or {}
            items = data.get("items") or []
            songs = []
            for it in items:
                s = self._mg_norm_full(it["song"]) if it and isinstance(it.get("song"), dict) else None
                if s:
                    songs.append(s)
            if songs or page > 1:
                return songs, len(items), bool(data.get("hasNext"))
            raise Exception("主路无结果")
        except Exception:
            sw = quote(json.dumps({
                "song": 1,
                "album": 0,
                "singer": 0,
                "tagSong": 0,
                "mvSong": 0,
                "songlist": 0,
                "bestShow": 1,
            }, separators=(",", ":")), safe="")
            d = self._mg_get(MG_APP + "/MIGUM2.0/v1.0/content/search_all.do?isCorrect=1&searchSwitch=" + sw
                             + "&sort=0&userId=0&pageSize=20&text=" + quote(kw, safe="") + "&pageNo=" + str(page), MG_UA_M)
            groups = (d.get("songResultData") or {}).get("resultList") or []
            songs = []
            raw_n = 0
            for g in groups:
                arr = g if isinstance(g, list) else [g]
                for it in arr:
                    raw_n += 1
                    if not isinstance(it, dict):
                        continue
                    s = self._mg_norm_search_all(it)
                    if s:
                        songs.append(s)
            return songs, raw_n, raw_n >= MG_SEARCH_PAGE

    def _mg_search_page(self, kw, page):
        songs, raw_n, has_next = self._mg_search_songs(kw, page)
        items = [self._mg_item(s, {
            "src": "search",
            "kw": kw,
            "page": page,
            "idx": i,
        }) for i, s in enumerate(songs)]
        return items, raw_n, has_next

    def _mg_queue_for(self, ref):
        try:
            if ref.get("src") == "rank" and ref.get("srcId"):
                page = ref.get("page") or 1
                items, raw_n, has_next = self._mg_rank_items(ref["srcId"], page)
                if has_next:
                    try:
                        more, _raw2, _next2 = self._mg_rank_items(ref["srcId"], page + 1)
                        items = items + more
                    except Exception:
                        pass
                return items
            if ref.get("src") == "search" and ref.get("kw"):
                items = []
                start_page = ref.get("page") or 1
                p = start_page
                while p < start_page + 3 and len(items) < 60:
                    part, raw_n, has_next = self._mg_search_page(ref["kw"], p)
                    if not part:
                        break
                    items = items + part
                    if not has_next and raw_n < MG_SEARCH_PAGE:
                        break
                    p += 1
                return items
            if ref.get("src") == "pl" and ref.get("srcId"):
                songs, _total = self._mg_playlist_songs(ref["srcId"])
                return [self._mg_item(s, None) for s in songs]
        except Exception:
            return None
        return None

    # ================= resolve legs =================
    def _lx_url(self, source, songmid, name):
        hosts = [
            "https://yy1.zddyr.top",
            "https://yy.zddyr.top",
        ]
        last_err = None
        for h in hosts:
            try:
                url = (h + "/lx/api/?source=" + quote(str(source), safe="") + "&name=" + quote(str(name or ""), safe="")
                       + "&songmid=" + quote(str(songmid), safe="") + "&quality=lossless")
                d = self._get_json(url, {
                    "User-Agent": "Mozilla/5.0",
                    "X-Client": "XingHaiMusicSource",
                })
                if d and d.get("code") == 200:
                    dd = d.get("data") if isinstance(d, dict) else None
                    u = ""
                    key = ""
                    if isinstance(dd, dict) and (dd.get("url") or dd.get("stream_url")):
                        u = str(dd.get("url") or dd.get("stream_url"))
                        key = str(dd.get("key") or "")
                    elif d.get("url"):
                        u = str(d["url"])
                        key = str(d.get("ekey") or "")
                    if u:
                        if key and "key=" not in u:
                            u += ("&" if "?" in u else "?") + "key=" + key
                        return u
                last_err = Exception("星海回 code=" + str(d.get("code") if isinstance(d, dict) else None))
            except Exception as e:
                last_err = e
        raise last_err or Exception("星海无响应")

    def _nianxin_url(self, file, nid):
        url = "https://mcp.nianxinxz.com/share/ceshi/" + file + "?id=" + quote(str(nid), safe="") + "&level=lossless"
        resp = self._req(url, {
            "User-Agent": UA,
        })
        code = resp.get("code")
        if not isinstance(code, int) or code < 200 or code >= 300:
            raise Exception("HTTP " + str(code if isinstance(code, int) else ""))
        raw = self._resp_text(resp)
        try:
            d = json.loads(raw)
            cand = ""
            if isinstance(d, dict):
                data_url = (d.get("data") or {}).get("url") if isinstance(d.get("data"), dict) else None
                data_str = d.get("data") if isinstance(d.get("data"), str) else ""
                cand = d.get("url") or data_url or data_str or ""
            if isinstance(cand, str) and re.match(r"https?://", cand):
                return cand
        except Exception:
            pass
        m = re.search(r"https?://[^\s\"']+", raw)
        if m:
            return m.group(0)
        raise Exception("念心未回播放地址")

    def _resolve_wy_own(self, sub, meta, logs):
        sid = sub.get("sid")
        dt = meta.get("dt") or sub.get("dt") or 0
        cands = []
        if self._wy_logged_in():
            tiers = [
                "jymaster",
                "jyeffect",
                "hires",
                "lossless",
                "exhigh",
                "standard",
            ]
            trial_seen = False
            for lv in tiers:
                vx = self._nme_v1_url_retry(sid, lv, logs)
                if not vx:
                    logs.append("wy-v1(" + lv + ")=无链")
                    continue
                if vx.get("url") and not vx.get("freeTrialInfo"):
                    cands.append({
                        "url": vx["url"],
                        "leg": "wy-v1",
                        "lossless": str(vx.get("type") or "").lower() == "flac",
                        "brBps": vx.get("br") or 0,
                        "size": vx.get("size") or 0,
                        "trialFlag": False,
                        "tier": vx.get("level") or lv,
                        "headers": {
                            "User-Agent": UA,
                            "Referer": "https://music.163.com/",
                        },
                    })
                    break
                if vx.get("freeTrialInfo"):
                    trial_seen = True
                    logs.append("wy-v1(" + lv + ")=只有试听片段")
                    continue
                logs.append("wy-v1(" + lv + ")=无链")
            if not cands and trial_seen:
                cands.append({
                    "url": "trial",
                    "leg": "wy-v1",
                    "trialFlag": True,
                })
        else:
            try:
                vx = self._nme_v1_url(sid, "hires")
                if vx and vx.get("url"):
                    cands.append({
                        "url": vx["url"],
                        "leg": "wy-v1",
                        "lossless": str(vx.get("type") or "").lower() == "flac",
                        "brBps": vx.get("br") or 0,
                        "size": vx.get("size") or 0,
                        "trialFlag": bool(vx.get("freeTrialInfo")),
                        "tier": vx.get("level") or "hires",
                        "headers": {
                            "User-Agent": UA,
                            "Referer": "https://music.163.com/",
                        },
                    })
                    if vx.get("freeTrialInfo"):
                        logs.append("wy-v1=只有试听片段")
                elif vx and vx.get("freeTrialInfo"):
                    cands.append({
                        "url": "trial",
                        "leg": "wy-v1",
                        "trialFlag": True,
                    })
                    logs.append("wy-v1=只有试听片段")
                else:
                    logs.append("wy-v1=无链")
            except Exception as e:
                logs.append("wy-v1=" + self._err_short(e))
        if self._ch_on("chGd"):
            gd_done = False
            attempt = 0
            while attempt < 2 and not gd_done:
                attempt += 1
                try:
                    d = self._get_json("https://music-api.gdstudio.xyz/api.php?types=url&source=netease&id=" + quote(str(sid), safe="") + "&br=999",
                                       {
                                           "User-Agent": UA,
                                       })
                    gd_done = True
                    if d and d.get("url"):
                        cands.append({
                            "url": str(d["url"]),
                            "leg": "gd",
                            "lossless": bool(re.search(r"\.flac(\?|#|$)", str(d["url"]), re.I)) or (d.get("br") or 0) >= 600,
                            "brBps": (d.get("br") or 0) * 1000,
                            "size": d.get("size") or 0,
                            "headers": {
                                "User-Agent": UA,
                            },
                        })
                    else:
                        logs.append("gd=无链")
                except Exception as e:
                    if attempt == 1 and re.search(r"503|502", str(e)):
                        continue
                    logs.append("gd=" + self._err_short(e))
                    gd_done = True
        else:
            logs.append("gd=通道已关")
        if self._has_lossless_full(cands, dt):
            return self._finish_cands(cands, dt)
        for br in (999000, 320000, 128000):
            try:
                d = self._nme_get("/api/song/enhance/player/url?ids=[" + str(sid) + "]&br=" + str(br))
                x = d["data"][0] if isinstance(d.get("data"), list) and d["data"] else None
                if x and x.get("url"):
                    cands.append({
                        "url": x["url"],
                        "leg": "wy-br",
                        "lossless": False,
                        "brBps": x.get("br") or br,
                        "size": x.get("size") or 0,
                        "trialFlag": bool(x.get("freeTrialInfo")),
                        "headers": {
                            "User-Agent": UA,
                            "Referer": "https://music.163.com/",
                        },
                    })
                    if x.get("freeTrialInfo"):
                        logs.append("wy-br=只有试听片段")
                    break
                if x and x.get("freeTrialInfo"):
                    logs.append("wy-br=只有试听片段")
            except Exception as e:
                logs.append("wy-br=" + self._err_short(e))
                break
        if self._ch_on("chNianxin"):
            try:
                u = self._nianxin_url("wy.php", sid)
                cands.append({
                    "url": u,
                    "leg": "nianxin",
                    "lossless": bool(re.search(r"\.flac(\?|#|$)", u, re.I)),
                    "headers": {
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                        "User-Agent": UA,
                    },
                })
            except Exception as e:
                logs.append("nianxin=" + self._err_short(e))
        else:
            logs.append("nianxin=通道已关")
        if self._ch_on("chXinghai"):
            try:
                u = self._lx_url("netease", sid, meta.get("name"))
                cands.append({
                    "url": u,
                    "leg": "xinghai",
                    "lossless": bool(re.search(r"\.flac(\?|#|$)", u, re.I)),
                    "headers": {
                        "User-Agent": "Mozilla/5.0",
                    },
                })
            except Exception as e:
                logs.append("xinghai=" + self._err_short(e))
        else:
            logs.append("xinghai=通道已关")
        if not cands:
            logs.append("wy=全部腿无果")
        return self._finish_cands(cands, dt)

    def _resolve_tx_own(self, sub, meta, logs):
        dt = meta.get("dt") or sub.get("dt") or 0
        cands = []
        if self._ch_on("chVkeys"):
            try:
                d = self._get_json("https://api.vkeys.cn/music/tencent/song/link?mid=" + quote(str(sub.get("mid")), safe="") + "&quality=10",
                                   {
                                       "User-Agent": UA,
                                   })
                dd = (d.get("data") if isinstance(d, dict) else None) or {}
                u = str(dd.get("url") or (d.get("url") if isinstance(d, dict) else "") or "")
                if d and d.get("code") in (200, 0) and u:
                    size = self._probe_size(u, self._plat_headers("tx"))
                    cands.append({
                        "url": u,
                        "leg": "vkeys",
                        "lossless": bool(re.search(r"\.flac(\?|#|$)", u, re.I)),
                        "size": size or 0,
                        "headers": self._plat_headers("tx"),
                    })
                else:
                    vkeys_msg = (d.get("message") or d.get("msg")) if isinstance(d, dict) else None
                    if vkeys_msg is None:
                        vkeys_msg = "code=" + str(d.get("code") if isinstance(d, dict) else None)
                    logs.append("vkeys=" + str(vkeys_msg)[:40])
            except Exception as e:
                logs.append("vkeys=" + self._err_short(e))
        else:
            logs.append("vkeys=通道已关")
        if self._ch_on("chHyw"):
            key = self._hyw_key()
            if not key:
                logs.append("hyw=停用（密钥已清空）")
            else:
                try:
                    url = ("http://103.79.184.97/api/music/url?platform=tx&source=tx&songmid=" + quote(str(sub.get("mid")), safe="")
                           + "&songId=" + quote(str(sub.get("sid") or ""), safe="") + "&quality=flac&key=" + quote(key, safe=""))
                    d = self._get_json(url, {
                        "User-Agent": UA,
                        "X-Card-Key": key,
                    })
                    dd = (d.get("data") if isinstance(d, dict) else None) or {}
                    u = str(dd.get("url") or "")
                    if d and d.get("code") == 200 and u:
                        size = self._probe_size(u, self._plat_headers("tx"))
                        cands.append({
                            "url": u,
                            "leg": "hyw",
                            "kernel": "ffmpeg",
                            "lossless": (
                                bool(re.search(r"\.flac(\?|#|$)", u, re.I))
                                or bool(re.search(r"flac", str(dd.get("actualQuality") or dd.get("quality") or ""), re.I))
                                      ),
                            "size": size or 0,
                            "headers": self._plat_headers("tx"),
                        })
                    else:
                        hyw_msg = (d.get("message") or d.get("msg")) if isinstance(d, dict) else None
                        if hyw_msg is None:
                            hyw_msg = "code=" + str(d.get("code") if isinstance(d, dict) else None)
                        logs.append("hyw=" + str(hyw_msg)[:40])
                except Exception as e:
                    logs.append("hyw=" + self._err_short(e))
        else:
            logs.append("hyw=通道已关")
        if not self._ch_on("chVkeys") and not self._ch_on("chHyw"):
            logs.append("tx=可用通道全关（VKeys 与 HYW 都关了）")
        if not cands:
            logs.append("tx=全部腿无果")
        return self._finish_cands(cands, dt)

    def _resolve_kw_own(self, sub, meta, logs):
        rid = sub.get("rid")
        dt = meta.get("dt") or sub.get("dt") or 0
        cands = []
        if self._ch_on("chKw"):
            for tier in KW_TIERS:
                try:
                    u = self._kw_nmobi_url(rid, tier)
                    if u:
                        size = self._probe_size(u, {
                            "User-Agent": KW_PLAY_UA,
                        })
                        cands.append({
                            "url": u,
                            "leg": "kw-nmobi-" + tier[0],
                            "lossless": tier[3] == "flac",
                            "brBps": int(tier[2]) * 1000,
                            "size": size or 0,
                            "headers": {
                                "User-Agent": KW_PLAY_UA,
                                "Referer": "http://www.kuwo.cn/",
                            },
                        })
                        break
                except Exception:
                    pass
            if not cands:
                logs.append("kw-nmobi=无链")
            if not cands:
                try:
                    au = self._kw_anti_url(rid)
                    if au:
                        size = self._probe_size(au, {
                            "User-Agent": KW_UA,
                        }) or 0
                        trial = size == KW_SAMPLE_SIZE or (size > 0 and dt > 0 and size < dt * 8000)
                        paid_unknown = size == 0 and bool(sub.get("fee"))
                        if not paid_unknown:
                            cands.append({
                                "url": au,
                                "leg": "kw-anti",
                                "lossless": False,
                                "brBps": 320000,
                                "size": size or 0,
                                "trialFlag": trial,
                                "headers": {
                                    "User-Agent": KW_UA,
                                },
                            })
                        if trial:
                            logs.append("kw-anti=付费试听样本")
                        elif paid_unknown:
                            logs.append("kw-anti=付费歌且探不到大小，按试听处理")
                    else:
                        logs.append("kw-anti=无链")
                except Exception as e:
                    logs.append("kw-anti=" + self._err_short(e))
            if not cands:
                try:
                    d = self._kw_api("/api/v1/www/music/playUrl", {
                        "mid": rid,
                        "type": "music",
                    })
                    if d and (d.get("data") or {}).get("url"):
                        size = self._probe_size(str(d["data"]["url"]), {
                            "User-Agent": KW_UA,
                        })
                        cands.append({
                            "url": str(d["data"]["url"]),
                            "leg": "kw-playurl",
                            "lossless": False,
                            "size": size or 0,
                            "headers": {
                                "User-Agent": KW_UA,
                                "Referer": "https://www.kuwo.cn/",
                            },
                        })
                    else:
                        logs.append("kw-playurl=无链")
                except Exception as e:
                    logs.append("kw-playurl=" + self._err_short(e))
        else:
            logs.append("kw=官方通道已关")
        if self._ch_on("chNianxin"):
            try:
                u = self._nianxin_url("kw.php", rid)
                cands.append({
                    "url": u,
                    "leg": "kw-nianxin",
                    "lossless": bool(re.search(r"\.flac(\?|#|$)", u, re.I)),
                    "headers": {
                        "User-Agent": UA,
                    },
                })
            except Exception as e:
                logs.append("kw-nianxin=" + self._err_short(e))
        if self._ch_on("chXinghai"):
            try:
                u = self._lx_url("kw", rid, meta.get("name"))
                cands.append({
                    "url": u,
                    "leg": "kw-xinghai",
                    "lossless": bool(re.search(r"\.flac(\?|#|$)", u, re.I)),
                    "headers": {
                        "User-Agent": "Mozilla/5.0",
                    },
                })
            except Exception as e:
                logs.append("kw-xinghai=" + self._err_short(e))
        if not cands:
            logs.append("kw=全部腿无果")
        return self._finish_cands(cands, dt)

    def _resolve_mg_own(self, sub, meta, logs):
        dt = meta.get("dt") or sub.get("dt") or 0
        if not self._ch_on("chMg"):
            logs.append("mg=官方通道已关")
            return None
        cands = []
        br_map = {
            "ZQ": 1400000,
            "SQ": 1000000,
            "HQ": 320000,
            "PQ": 128000,
        }
        region = False
        saw_url = False
        for tone in MG_TIER_ORDER:
            try:
                out = self._mg_listen_pc(sub.get("cid"), sub.get("cp"), tone)
                if out.get("url"):
                    saw_url = True
                    trial = self._mg_is_trial_url(out["url"])
                    size = 0 if trial else (self._probe_size(out["url"], {
                        "User-Agent": MG_UA,
                    }) or 0)
                    cands.append({
                        "url": out["url"],
                        "leg": "mg-pc-" + tone.lower(),
                        "lossless": tone in ("ZQ", "SQ"),
                        "brBps": br_map[tone],
                        "size": size,
                        "trialFlag": trial,
                        "headers": {
                            "User-Agent": MG_UA,
                        },
                    })
                    if not trial:
                        break
                    logs.append("mg-pc-" + tone.lower() + "=试听地址")
                elif out.get("region"):
                    region = True
                    logs.append("mg=地区限制（440001，沙盒未验/待真机）")
                    break
                else:
                    logs.append("mg-pc-" + tone.lower() + "=" + str(out.get("err") or "无链")[:30])
            except Exception as e:
                logs.append("mg-pc-" + tone.lower() + "=" + self._err_short(e))
        if not saw_url and not region:
            for tone in ("SQ", "HQ", "PQ"):
                try:
                    out = self._mg_listen_h5(sub.get("cid"), sub.get("cp"), tone)
                    if out.get("url"):
                        saw_url = True
                        trial = self._mg_is_trial_url(out["url"])
                        size = 0 if trial else (self._probe_size(out["url"], {
                            "User-Agent": MG_UA,
                        }) or 0)
                        cands.append({
                            "url": out["url"],
                            "leg": "mg-h5-" + tone.lower(),
                            "lossless": tone == "SQ",
                            "brBps": br_map[tone],
                            "size": size,
                            "trialFlag": trial,
                            "headers": {
                                "User-Agent": MG_UA,
                            },
                        })
                        if not trial:
                            break
                        logs.append("mg-h5-" + tone.lower() + "=试听地址")
                    elif out.get("region"):
                        region = True
                        logs.append("mg=地区限制（440001，沙盒未验/待真机）")
                        break
                    else:
                        logs.append("mg-h5-" + tone.lower() + "=" + str(out.get("err") or "无链")[:30])
                except Exception as e:
                    logs.append("mg-h5-" + tone.lower() + "=" + self._err_short(e))
        if region and not cands:
            return {
                "region": True,
                "win": None,
                "bestLossy": None,
            }
        if not cands:
            logs.append("mg=全部腿无果")
        return self._finish_cands(cands, dt)

    def _resolve_own(self, plat, sub, meta, logs):
        if plat == "wy":
            return self._resolve_wy_own(sub, meta, logs)
        if plat == "tx":
            return self._resolve_tx_own(sub, meta, logs)
        if plat == "kw":
            return self._resolve_kw_own(sub, meta, logs)
        if plat == "mg":
            return self._resolve_mg_own(sub, meta, logs)
        return None

    def _plat_search_page(self, plat, kw, page):
        if plat == "wy":
            items, raw_n, total = self._wy_search_page(kw, page)
            full = raw_n >= PAGE or bool(total and page * PAGE < total)
            return items, raw_n, full
        if plat == "tx":
            items, raw_n, total = self._tx_search_page(kw, page)
            full = raw_n >= PAGE or bool(total and page * PAGE < total)
            return items, raw_n, full
        if plat == "kw":
            items, raw_n, total = self._kw_search_page(kw, page)
            full = raw_n >= PAGE or bool(total and page * PAGE < total)
            return items, raw_n, full
        if plat == "mg":
            items, raw_n, has_next = self._mg_search_page(kw, page)
            full = has_next or raw_n >= MG_SEARCH_PAGE
            return items, raw_n, full
        return (
            [],
            0,
            False,
        )

    def _find_on_plat(self, plat, meta, logs):
        cache_key = "agg:alt:" + plat + ":" + self._base_title(meta.get("name")) + "|" + ",".join(self._artist_tokens(meta.get("artist")))
        cached = self._cget(cache_key, None)
        if cached is not None:
            return cached.get("found") if isinstance(cached, dict) else None
        found = None
        try:
            q = ((meta.get("name") or "") + " " + (meta.get("artist") or "")).strip()
            items, _raw_n, _full = self._plat_search_page(plat, q, 1)
            for it in items:
                if it and it.get("ref") and self._same_song(meta, it["ref"]):
                    found = it["ref"]
                    break
        except Exception as e:
            logs.append(PLAT_NAME[plat] + "现搜=" + self._err_short(e))
        self._cset(cache_key, {
            "found": found,
        }, 1800 if found else 300)
        return found

    def _deliver(self, win, play_plat, ref):
        url = self._strip_sign(win["url"])
        headers = win.get("headers") or self._plat_headers(play_plat)
        out = {
            "parse": 0,
            "url": url,
            "header": headers,
        }
        fmt = self._media_format(url)
        if fmt:
            out["format"] = fmt
        if win.get("kernel"):
            out["kernel"] = win["kernel"]
        main_key = self._id_key(ref)
        self._cset("agg:hit:" + main_key, {
            "url": url,
            "headers": headers,
            "kernel": win.get("kernel") or "",
            "leg": win.get("leg") or "",
            "playPlat": play_plat,
            "tier": win.get("tier") or "",
        }, 900)
        self._cset("agg:lastplay:" + main_key, {
            "playPlat": play_plat,
            "leg": win.get("leg") or "",
        }, 3600)
        q_label = ""
        if win.get("tier"):
            tn = dict(WY_TIERS).get(win["tier"], "")
            q_label = ((tn + " · ") if tn else "") + self._quality_label(win)
        elif win.get("lossyWin"):
            q_label = self._quality_label(win)
        if q_label:
            self._cset("agg:q:" + main_key, {
                "label": q_label,
                "lossy": bool(win.get("lossyWin")),
            }, 86400)
        if self._last_logs:
            self._cset("agg:lastlog:" + main_key, {
                "text": "；".join(self._last_logs)[:220],
            }, 86400)
        return out

    def _resolve_main(self, ref, source_id=""):
        if not ref or not ref.get("plat") or ref.get("plPlat") or ref.get("chartPlat"):
            raise Exception("播放单元无效")
        main_key = self._id_key(ref)
        logs0 = []
        src_lv = source_id if source_id in dict(WY_TIERS) else ""
        eff_level = ref.get("level") or src_lv or ""
        hit = None
        if not eff_level:
            hit = self._cget("agg:hit:" + main_key, None)
        if hit and hit.get("url") and not eff_level and ref.get("plat") == "wy" and self._wy_logged_in():
            top_name = ref.get("q") or (self._wy_top_cache().get(str(ref.get("sid"))) if ref.get("sid") is not None else "") or ""
            top_rank = 6 if top_name == "超清母带" else (5 if top_name == "高清臻音" else 0)
            hit_rank = TIER_RANK.get(hit.get("tier"), 0)
            if top_rank > 0 and hit_rank > 0 and hit_rank < top_rank:
                logs0.append("hit守卫:存档" + str(hit.get("tier")) + "<顶档" + top_name + ",不吃缓存")
                hit = None
        if hit and hit.get("url"):
            o = {
                "parse": 0,
                "url": hit["url"],
                "header": hit.get("headers") or self._plat_headers(hit.get("playPlat") or ref.get("plat")),
            }
            fmt = self._media_format(hit["url"])
            if fmt:
                o["format"] = fmt
            if hit.get("kernel"):
                o["kernel"] = hit["kernel"]
            self._cset("agg:lastplay:" + main_key, {
                "playPlat": hit.get("playPlat") or ref.get("plat"),
                "leg": hit.get("leg") or "",
            }, 3600)
            return o
        pref = self._quality_pref()
        logs = logs0
        self._last_logs = logs
        meta = {
            "name": ref.get("name") or "",
            "artist": ref.get("artist") or "",
            "dt": ref.get("dt") or 0,
            "album": ref.get("album") or "",
        }
        if ref.get("plat") == "wy" and eff_level and self._wy_logged_in():
            try:
                vx = self._nme_v1_url_retry(ref.get("sid"), eff_level, logs)
                if vx and vx.get("url") and not vx.get("freeTrialInfo"):
                    cand = {
                        "url": vx["url"],
                        "leg": "wy-v1-" + eff_level,
                        "lossless": str(vx.get("type") or "").lower() == "flac",
                        "brBps": vx.get("br") or 0,
                        "size": vx.get("size") or 0,
                        "tier": vx.get("level") or eff_level,
                        "headers": {
                            "User-Agent": UA,
                            "Referer": "https://music.163.com/",
                        },
                    }
                    if self._judge(cand, meta["dt"]) != "trial":
                        return self._deliver(cand, "wy", ref)
                logs.append("wy-v1-" + eff_level + "=选线没拿到全长，回落轮换")
            except Exception as e:
                logs.append("wy-v1-" + eff_level + "=" + self._err_short(e))
        best_lossy = [None]

        def try_plat(p, sub):
            r = self._resolve_own(p, sub, meta, logs)
            if r and r.get("bestLossy") and (not best_lossy[0] or (r["bestLossy"].get("brBps") or 0) > (best_lossy[0].get("brBps") or 0)):
                best_lossy[0] = r["bestLossy"]
            if r and r.get("win"):
                return self._deliver(r["win"], p, ref)
            return None

        tried = []
        stage_plats = [ref["plat"]]
        for p in PLATS:
            if p != ref["plat"] and self._sub_ref(ref, p):
                stage_plats.append(p)
        for p in stage_plats:
            sub = self._sub_ref(ref, p)
            if not sub:
                continue
            tried.append(p)
            got = try_plat(p, sub)
            if got:
                return got
        for p in PLATS:
            if p in tried:
                continue
            found = self._find_on_plat(p, meta, logs)
            if not found:
                logs.append(PLAT_NAME[p] + "=目录里没找到同曲")
                continue
            got = try_plat(p, found)
            if got:
                return got
        log_str = "；".join(logs)[:300]
        if pref == "lossless-only" and best_lossy[0]:
            raise Exception("这首歌在四家都没有无损版本（最高只有有损：" + self._quality_label(best_lossy[0]) + "）；当前音质偏好是「仅限无损」，没有降级凑数。找源记录：" + log_str)
        raise Exception("已经在网易云、QQ、酷我、咪咕四家平台轮换找过，都没有能播的版本。找源记录：" + log_str)

    # ================= aggregation =================
    def _all_chart_items(self):
        key = "agg:charts:all"
        cached = self._cget(key, None)
        if isinstance(cached, list) and cached:
            return cached
        per_plat = []
        for plat, getter in (
            (
                "wy",
                self._wy_charts,
            ),
            (
                "tx",
                self._tx_charts,
            ),
            (
                "kw",
                self._kw_bangs,
            ),
            (
                "mg",
                self._mg_charts,
            ),
        ):
            try:
                lst = getter()
                per_plat.append((plat, lst if isinstance(lst, list) else []))
            except Exception:
                per_plat.append((
                    plat,
                    [],
                ))
        queues = []
        for plat, lst in per_plat:
            q = []
            for c in lst:
                item = {
                    "id": "agg:chart:" + plat + ":" + str(c["id"]),
                    "title": c["name"],
                    "summary": PLAT_NAME[plat],
                    "ref": {
                        "chartPlat": plat,
                        "chartId": str(c["id"]),
                        "chartName": c["name"],
                        "chartPic": c.get("pic") or "",
                    },
                }
                if c.get("pic"):
                    item["poster"] = c["pic"]
                q.append(item)
            queues.append(q)
        out = []
        more = True
        while more:
            more = False
            for q in queues:
                if q:
                    out.append(q.pop(0))
                    more = True
        self._cset(key, out, 3600)
        return out

    def _chart_tracks(self, plat, chart_id):
        if plat == "wy":
            return self._wy_chart_tracks(chart_id)
        if plat == "tx":
            return self._tx_chart_tracks(chart_id)
        if plat == "kw":
            items = []
            p = 1
            while p <= 10 and len(items) < 300:
                part, raw_n = self._kw_bang_page(chart_id, p)
                if p == 1 and not part:
                    try:
                        self.net.clearCache("agg:kw:bang:" + str(chart_id) + ":1")
                    except Exception:
                        pass
                    part, raw_n = self._kw_bang_page(chart_id, p)
                    if not part:
                        raise ValueError("酷我榜单数据无效")
                if not part:
                    break
                items = items + part
                if raw_n < PAGE:
                    break
                p += 1
            return items
        if plat == "mg":
            items = []
            p = 1
            while p <= 5 and len(items) < 300:
                part, raw_n, has_next = self._mg_rank_items(chart_id, p)
                if p == 1 and not part:
                    part, raw_n, has_next = self._mg_rank_items(chart_id, p)
                    if not part:
                        raise ValueError("咪咕榜单数据无效")
                if not part:
                    break
                items = items + part
                if not has_next and raw_n < MG_RANK_PAGE:
                    break
                p += 1
            return items
        return []

    def _sub_of(self, ref):
        c = {}
        for k, v in ref.items():
            if k in ("ids", "src", "srcId", "kw", "page", "idx", "plats"):
                continue
            c[k] = v
        return c

    def _merge_items(self, items):
        out = []
        for it in items:
            if not it or not it.get("ref"):
                continue
            hit = None
            for m in out:
                if self._same_song(it["ref"], m["ref"]):
                    hit = m
                    break
            if not hit:
                c = {
                    "id": it["id"],
                    "title": it["title"],
                    "ref": json.loads(json.dumps(it["ref"], ensure_ascii=False)),
                    "_plats": [it["ref"].get("plat")],
                    "_summary": it.get("summary") or "",
                }
                if it.get("poster"):
                    c["poster"] = it["poster"]
                if it.get("status"):
                    c["status"] = it["status"]
                out.append(c)
                continue
            p = it["ref"].get("plat")
            if p != hit["ref"].get("plat") and not (hit["ref"].get("ids") or {}).get(p):
                hit["ref"]["ids"] = hit["ref"].get("ids") or {}
                hit["ref"]["ids"][p] = self._sub_of(it["ref"])
            if p not in hit["_plats"]:
                hit["_plats"].append(p)
            if not hit["ref"].get("pic") and it["ref"].get("pic"):
                hit["ref"]["pic"] = it["ref"]["pic"]
                hit["poster"] = it["ref"]["pic"]
            if not hit["ref"].get("album") and it["ref"].get("album"):
                hit["ref"]["album"] = it["ref"]["album"]
            if not hit["ref"].get("dt") and it["ref"].get("dt"):
                hit["ref"]["dt"] = it["ref"]["dt"]
            if not hit.get("status") and it.get("status"):
                hit["status"] = it["status"]
        for m in out:
            m["ref"]["plats"] = m["_plats"]
            label = "/".join([PLAT_NAME.get(p, str(p)) for p in m["_plats"]])
            m["summary"] = label + (" · " + m["_summary"] if m["_summary"] else "")
            m.pop("_plats", None)
            m.pop("_summary", None)
        return out

    def _search_score(self, item, q):
        ref = item["ref"]
        s = 0
        b = self._base_title(ref.get("name"))
        if q["base"] and b:
            if b == q["base"]:
                s += 50
            elif q["base"] in b or b in q["base"]:
                s += 25
        toks = self._artist_tokens(ref.get("artist"))
        for t in toks:
            if t and t in q["fold"]:
                s += 20
                break
        it_tags = self._tag_set(ref.get("name"))
        if q["tags"]:
            if it_tags == q["tags"]:
                s += 15
            else:
                s -= 15
        elif it_tags:
            s -= 10
        np_ = 1 + (len(ref["ids"]) if ref.get("ids") else 0)
        s += (np_ - 1) * 10
        return s

    def _ep_name(self, item):
        name = self._fold_text(item.get("title") or "")
        if not name:
            name = self._id_key(item.get("ref") or {})
        name = name.replace("$", "_").replace("#", "_")
        return name or "歌曲"

    def _episodes(self, items, level=None):
        seen = set()
        out = []
        for it in items:
            ref = dict(it["ref"], level=level) if level else it["ref"]
            ep = {
                "id": self._id_key(it["ref"]),
                "name": self._ep_name(it),
                "ref": ref,
            }
            pic = it.get("poster") or (it["ref"].get("pic") if it.get("ref") else "") or ""
            if pic:
                ep["still"] = pic
            if ep["id"] in seen:
                continue
            seen.add(ep["id"])
            out.append(ep)
        return out

    def _queue_for(self, ref):
        if ref.get("plat") == "wy":
            return self._wy_queue_for(ref)
        if ref.get("plat") == "tx":
            return self._tx_queue_for(ref)
        if ref.get("plat") == "kw":
            return self._kw_queue_for(ref)
        if ref.get("plat") == "mg":
            return self._mg_queue_for(ref)
        return None

    def _self_item(self, ref):
        item = {
            "id": self._id_key(ref),
            "title": ref.get("name") or self._id_key(ref),
            "ref": ref,
        }
        if ref.get("pic"):
            item["poster"] = ref["pic"]
        return item

    def _detail_queue(self, ref):
        queue = None
        try:
            queue = self._queue_for(ref)
        except Exception:
            queue = None
        if not isinstance(queue, list) or not queue:
            return None
        key = self._id_key(ref)
        for i, qi in enumerate(queue):
            if qi.get("ref") and self._id_key(qi["ref"]) == key:
                return queue[i:i + 100]
        return None

    def _sources_for(self, ref, slice_items):
        if ref.get("plat") == "wy" and self._wy_logged_in():
            top = self._wy_top_cache().get(str(ref.get("sid"))) if ref.get("sid") is not None else None
            srcs = []
            for tid, tname in WY_TIERS:
                nm = tname
                if top is not None:
                    if tid == "jymaster" and top != "超清母带":
                        nm = tname + "（无）"
                    elif tid == "jyeffect" and top == "":
                        nm = tname + "（无）"
                srcs.append({
                    "id": tid,
                    "name": nm,
                    "episodes": self._episodes(slice_items, tid),
                })
            return srcs
        return [
            {
                "id": "auto",
                "name": "正片",
                "episodes": self._episodes(slice_items),
            },
        ]

    def _eps_to_line(self, eps):
        parts = []
        for ep in eps:
            name = self._fold_text(ep["name"]).replace("$", "_").replace("#", "_")
            parts.append(name + "$" + self._enc_ep(ep["ref"]))
        return "#".join(parts)

    def _notice_eps(self, msg):
        return [
            {
                "id": "notice",
                "name": "暂无可播歌曲",
                "ref": {
                    "notice": msg,
                },
            },
        ]

    # ================= container =================
    def _to_page(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _page_result(self, cards, page, limit, raw_full):
        n = len(cards)
        return {
            "list": cards,
            "page": page,
            "pagecount": page + 1 if raw_full else page,
            "limit": limit,
            "total": (page - 1) * limit + n,
        }

    def _empty_page(self, page, limit):
        return {
            "list": [],
            "page": page,
            "pagecount": 1,
            "limit": limit,
            "total": 0,
        }

    def homeContent(self, filter=False):
        classes = [
            {
                "type_id": "agg:charts",
                "type_name": "排行榜",
            },
            {
                "type_id": "wy:plist",
                "type_name": "网易云歌单",
            },
            {
                "type_id": "tx:plist",
                "type_name": "QQ歌单",
            },
            {
                "type_id": "kw:plist",
                "type_name": "酷我歌单",
            },
            {
                "type_id": "mg:plist",
                "type_name": "咪咕歌单",
            },
        ]
        if self._wy_logged_in():
            classes.append({
                "type_id": "wy:liked",
                "type_name": "我喜欢的",
            })
            classes.append({
                "type_id": "wy:mypl",
                "type_name": "我的歌单",
            })
        result = {
            "class": classes,
        }
        if filter:
            values = []
            for tag_id, tag_name in MG_TAGS_SNAPSHOT:
                values.append({
                    "n": tag_name,
                    "v": tag_id,
                })
            result["filters"] = {
                "mg:plist": [
                    {
                        "key": "tag",
                        "name": "标签",
                        "init": MG_TAGS_SNAPSHOT[0][0],
                        "value": values,
                    },
                ],
            }
        return result

    def homeVideoContent(self):
        items = None
        seq = [
            lambda: self._wy_chart_tracks("3778678")[:PAGE],
            lambda: self._tx_chart_tracks("26")[:PAGE],
            lambda: self._kw_bang_page(16, 1)[0],
            lambda: self._mg_rank_items(self._mg_charts()[0]["id"], 1)[0],
        ]
        for fn in seq:
            try:
                got = fn()
                if got:
                    items = got
                    break
            except Exception:
                continue
        return {
            "list": self._cards(items or []),
        }

    def categoryContent(self, tid, pg, filter, extend):
        page = self._to_page(pg)
        extend = extend or {}
        limit = PAGE
        if tid == "mg:plist":
            limit = MG_PLIST_RAW
        elif tid == "kw:plist":
            limit = KW_PLIST_LIMIT
        try:
            if tid == "agg:charts":
                allc = self._all_chart_items()
                start = (page - 1) * PAGE
                items = allc[start:start + PAGE] if start < len(allc) else []
                return {
                    "list": self._cards(items),
                    "page": page,
                    "pagecount": (len(allc) + PAGE - 1) // PAGE or 1,
                    "limit": PAGE,
                    "total": len(allc),
                }
            if tid == "wy:plist":
                items, raw_n, more = self._wy_plaza_page(page)
                return self._page_result(self._cards(items), page, PAGE, raw_n >= PAGE or more)
            if tid == "tx:plist":
                items, raw_n = self._tx_plaza_page(page)
                return self._page_result(self._cards(items), page, PAGE, raw_n >= PAGE)
            if tid == "kw:plist":
                items, raw_n = self._kw_plaza_page(page)
                return self._page_result(self._cards(items), page, KW_PLIST_LIMIT, raw_n >= KW_PLIST_FULL_MIN)
            if tid == "mg:plist":
                tag = str(extend.get("tag") or "")
                if not tag:
                    tag = MG_TAGS_SNAPSHOT[0][0]
                items, raw_n = self._mg_playlists_by_tag(tag, page)
                return self._page_result(self._cards(items), page, MG_PLIST_RAW, raw_n >= MG_PLIST_RAW)
            if tid == "wy:liked":
                if self._wy_logged_in():
                    allc = self._wy_liked_items()
                    if isinstance(allc, list):
                        start = (page - 1) * PAGE
                        items = allc[start:start + PAGE] if start < len(allc) else []
                        items = self._wy_upgrade_items(items)
                        return {
                            "list": self._cards(items),
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                            "page": page,
                            "pagecount": (len(allc) + PAGE - 1) // PAGE or 1,
                            "limit": PAGE,
                            "total": len(allc),
                        }
                return self._empty_page(page, PAGE)
            if tid == "wy:mypl":
                items = []
                if self._wy_logged_in() and page == 1:
                    uid = self._wy_uid()
                    if uid:
                        pls = self._wy_user_playlists(uid)
                        items = [self._wy_pl_item(p) for p in pls]
                cards = self._cards(items)
                return {
                    "list": cards,
                    "page": page,
                    "pagecount": 1,
                    "limit": PAGE,
                    "total": len(cards),
                }
        except Exception:
            return self._empty_page(page, limit)
        return {
            "list": [],
            "page": page,
            "pagecount": 1,
            "limit": PAGE,
            "total": 0,
            "msg": "未知分类：" + str(tid),
        }

    def searchContent(self, key, quick, pg="1"):
        page = self._to_page(pg)
        kw = str(key or "").strip()
        if not kw:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": AGG_SEARCH_LIMIT,
                "total": 0,
                "msg": "搜索词为空",
            }
        all_items = []
        any_ok = False
        any_full = False
        for plat in PLATS:
            try:
                got, raw_n, full = self._plat_search_page(plat, kw, page)
                any_ok = True
                if full:
                    any_full = True
                all_items = all_items + got
            except Exception:
                pass
        if not any_ok:
            return self._empty_page(page, AGG_SEARCH_LIMIT)
        merged = self._merge_items(all_items)
        q = {
            "base": self._base_title(kw),
            "tags": self._tag_set(kw),
            "fold": self._fold_str(kw),
        }
        scored = [(it, self._search_score(it, q), i) for i, it in enumerate(merged)]
        scored.sort(key=lambda x: (-x[1], x[2]))
        items = [x[0] for x in scored]
        return self._page_result(self._cards(items), page, AGG_SEARCH_LIMIT, any_full)

    def _validate_ref(self, vod_id):
        s = str(vod_id or "")
        if "@@" not in s:
            raise ValueError("条目无效")
        item_id = s.split("@@", 1)[0]
        ref = self._dec_ref(s)
        if not isinstance(ref, dict) or not ref:
            raise ValueError("条目无效")
        if ref.get("chartPlat"):
            plat = ref["chartPlat"]
            cid = str(ref.get("chartId") or "")
            if plat not in PLATS or not cid.isdigit():
                raise ValueError("条目无效")
            if item_id != "agg:chart:" + plat + ":" + cid:
                raise ValueError("条目无效")
            return ref
        if ref.get("plPlat"):
            plat = ref["plPlat"]
            pid = str(ref.get("pid") or "")
            if plat not in PLATS or not pid.isdigit():
                raise ValueError("条目无效")
            if item_id != plat + ":pl:" + pid:
                raise ValueError("条目无效")
            return ref
        plat = ref.get("plat")
        if plat not in PLATS:
            raise ValueError("条目无效")
        idv = str(self._id_of(ref) or "")
        if plat == "tx":
            if not re.fullmatch(r"[A-Za-z0-9]+", idv):
                raise ValueError("条目无效")
        elif not idv.isdigit():
            raise ValueError("条目无效")
        if item_id != plat + ":" + idv:
            raise ValueError("条目无效")
        return ref

    def _detail(self, vod_id, ref):
        if ref.get("chartPlat"):
            plat = ref["chartPlat"]
            chart_name = ref.get("chartName") or "排行榜"
            tracks = self._chart_tracks(plat, ref["chartId"])
            eps = self._episodes(tracks[:300])
            pic = str(ref.get("chartPic") or "")
            if not pic and tracks:
                first = tracks[0]
                pic = str(first.get("poster") or (first["ref"].get("pic") if first.get("ref") else "") or "")
            vod = {
                "vod_id": vod_id,
                "vod_name": chart_name,
                "vod_pic": pic,
                "vod_bg": pic,
                "vod_background": pic,
                "vod_banner": pic,
                "vod_remarks": "",
                "vod_actor": "",
                "vod_director": "",
                "vod_year": "",
                "vod_area": "",
                "vod_type_name": "",
                "vod_content": self._summary("", [
                    chart_name,
                    PLAT_NAME[plat] + "排行榜",
                    "片源：正片",
                ]),
                "vod_play_from": "正片",
                "vod_play_url": self._eps_to_line(eps),
            }
            if pic:
                vod["style"] = {
                    "type": "rect",
                    "ratio": RECT_CHART,
                }
            return vod
        if ref.get("plPlat"):
            plat = ref["plPlat"]
            pid = str(ref.get("pid") or "")
            items = []
            name = ref.get("pname") or ""
            pic = ref.get("ppic") or ""
            count = ref.get("pcount") or 0
            desc = ""
            if plat == "wy":
                full = self._wy_playlist_full(pid)
                items = full["items"]
                name = full["name"] or name
                pic = full["pic"] or pic
                desc = full.get("desc") or ""
                count = full["count"] or count
            elif plat == "tx":
                full = self._tx_diss_tracks(pid)
                items = full["items"]
                name = full["name"] or name
                pic = full.get("pic") or pic
                desc = full.get("desc") or ""
                count = full["count"] or count
            elif plat == "kw":
                full = self._kw_playlist_full(pid)
                items = full["items"]
                name = full.get("name") or name
                pic = full.get("pic") or pic
                desc = full.get("desc") or ""
                count = full["count"] or count
            elif plat == "mg":
                songs, total = self._mg_playlist_songs(pid)
                items = [self._mg_item(s, {
                    "src": "pl",
                    "srcId": pid,
                }) for s in songs]
                count = total or len(items)
                try:
                    info = self._mg_playlist_info(pid)
                    name = info["name"] or name
                    pic = info["pic"] or pic
                    desc = info.get("summary") or ""
                    count = info["count"] or count
                except Exception:
                    if not items:
                        raise
            try:
                self._wy_upgrade_items(items[:120])
            except Exception:
                pass
            eps = self._episodes(items[:500])
            if not eps:
                eps = self._notice_eps("歌单暂无可播歌曲")
            vod = {
                "vod_id": vod_id,
                "vod_name": name or "歌单",
                "vod_pic": pic,
                "vod_bg": pic,
                "vod_background": pic,
                "vod_banner": pic,
                "vod_remarks": (str(int(count)) + "首") if count else "",
                "vod_actor": "",
                "vod_director": "",
                "vod_year": "",
                "vod_area": "",
                "vod_type_name": "",
                "vod_content": self._summary(desc, [
                    name or "歌单",
                    PLAT_NAME[plat] + "歌单",
                    "片源：正片",
                ]),
                "vod_play_from": "正片",
                "vod_play_url": self._eps_to_line(eps),
            }
            if pic:
                vod["style"] = {
                    "type": "rect",
                    "ratio": RECT_PLIST,
                }
            return vod
        wy_top = None
        if ref.get("plat") == "wy" and ref.get("sid") is not None and self._wy_logged_in():
            try:
                self._wy_probe_top([ref["sid"]])
                wy_top = self._wy_top_cache().get(str(ref["sid"]))
            except Exception:
                pass
        dq = self._detail_queue(ref)
        items = dq if dq else [self._self_item(ref)]
        if self._wy_logged_in():
            try:
                self._wy_upgrade_items(items)
            except Exception:
                pass
        srcs = self._sources_for(ref, items)
        play_from = "$$$".join([s["name"] for s in srcs])
        top_label = ""
        if wy_top == "超清母带":
            top_label = "超清母带可播"
        elif wy_top == "高清臻音":
            top_label = "高清臻音可播"
        elif wy_top == "":
            top_label = "母带/臻音暂无"
        src_label = ""
        if isinstance(ref.get("plats"), list) and len(ref["plats"]) > 1:
            src_label = "来源：" + "/".join([PLAT_NAME.get(p, str(p)) for p in ref["plats"]])
        q_label = ""
        log_label = ""
        qv = self._cget("agg:q:" + self._id_key(ref), None)
        qlabel = qv.get("label") if isinstance(qv, dict) else qv
        if qlabel:
            q_label = "实际音质：" + str(qlabel) + ("（无损优先下拿到的最佳有损）" if isinstance(qv, dict) and qv.get("lossy") else "")
            if wy_top and str(qlabel).find(wy_top) != 0:
                lg = self._cget("agg:lastlog:" + self._id_key(ref), None)
                lt = lg.get("text") if isinstance(lg, dict) else lg
                if lt:
                    log_label = "上次取链：" + str(lt)
        elements = [
            ref.get("name") or self._id_key(ref),
            ref.get("artist") or "",
            ref.get("album") or "",
            src_label,
            top_label,
            q_label,
            log_label,
            "片源：" + play_from,
        ]
        pic = ref.get("pic") or ""
        vod = {
            "vod_id": vod_id,
            "vod_name": ref.get("name") or self._id_key(ref),
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_remarks": self._song_remarks(ref),
            "vod_actor": ref.get("artist") or "",
            "vod_director": "",
            "vod_year": "",
            "vod_area": "",
            "vod_type_name": "",
            "vod_content": self._summary("", elements),
            "vod_play_from": play_from,
            "vod_play_url": "$$$".join([self._eps_to_line(s["episodes"]) for s in srcs]),
        }
        if pic:
            vod["style"] = {
                "type": "rect",
                "ratio": RECT_SONG,
            }
        return vod

    def detailContent(self, ids):
        if isinstance(ids, str):
            id_list = [ids]
        elif isinstance(ids, (list, tuple)):
            id_list = list(ids)
        else:
            id_list = []
        if not id_list:
            return {
                "list": [],
            }
        refs = []
        for vod_id in id_list:
            try:
                refs.append(self._validate_ref(vod_id))
            except ValueError as e:
                return {
                    "list": [],
                    "msg": str(e),
                }
        out = []
        for vod_id, ref in zip(id_list, refs):
            try:
                out.append(self._detail(vod_id, ref))
            except ValueError as e:
                return {
                    "list": [],
                    "msg": str(e),
                }
            except Exception as e:
                return {
                    "list": [],
                    "msg": str(e),
                }
        return {
            "list": out,
        }

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        ref = self._dec_ep(id)
        if isinstance(ref, dict) and ref.get("notice"):
            return {
                "parse": 0,
                "msg": str(ref["notice"]),
            }
        if not ref or not ref.get("plat"):
            return {
                "parse": 0,
                "msg": "播放单元无效",
            }
        name_to_id = {}
        for tid, tname in WY_TIERS:
            name_to_id[tname] = tid
        src = name_to_id.get(flag) or (flag if flag in dict(WY_TIERS) else "")
        try:
            return self._resolve_main(ref, src)
        except Exception as e:
            return {
                "parse": 0,
                "msg": str(e),
            }

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [
            404,
            "text/plain",
            b"",
            {},
        ]

    def destroy(self):
        return None

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

# ===== 兼容垫片（2026-12-18）：壳不提供 self.net/proxyUrl/lxml 时用 requests 兜底，内容逻辑不动 =====
try:
    import time as _compat_time
    import json as _compat_json
    import re as _compat_re
    from concurrent.futures import ThreadPoolExecutor as _CompatPool

    class _CompatSession(object):
        def __init__(self, net):
            self._net = net
            self._cookies = {}

        def req(self, url, options=None):
            opts = dict(options or {})
            opts["_session_cookies"] = self._cookies
            resp = self._net.req(url, opts)
            try:
                for k, v in (resp.get("_cookies") or {}).items():
                    self._cookies[k] = v
            except Exception:
                pass
            return resp

        def close(self):
            self._cookies = {}

    class _CompatNet(object):
        _cache = {}

        def __init__(self):
            self._session = None
            self._cookies = {}

        def _do(self, url, options):
            import requests as _rq
            opts = dict(options or {})
            headers = dict(opts.get("headers") or {})
            timeout_ms = opts.get("timeout") or 8000
            try:
                timeout = max(1.0, float(timeout_ms) / 1000.0)
            except Exception:
                timeout = 8.0
            method = str(opts.get("method") or "GET").upper()
            data = opts.get("data", opts.get("body"))
            if data is None and method != "GET":
                data = opts.get("json")
            params = opts.get("params")
            cookies = dict(self._cookies)
            cookies.update(opts.get("_session_cookies") or {})
            if isinstance(opts.get("cookie"), dict):
                cookies.update(opts["cookie"])
            kwargs = {"headers": headers, "timeout": (3, timeout),
                      "verify": False, "allow_redirects": opts.get("redirect", True) is not False}
            if params:
                kwargs["params"] = params
            if cookies:
                kwargs["cookies"] = cookies
            if data is not None:
                if opts.get("postType") == "json" or isinstance(data, (dict, list)):
                    kwargs["json"] = data
                else:
                    kwargs["data"] = data
            sess = _rq.Session()
            try:
                sess.proxies = {}
            except Exception:
                pass
            r = sess.request(method, url, **kwargs)
            try:
                for c in r.cookies:
                    self._cookies[c.name] = c.value
            except Exception:
                pass
            hdrs = dict(r.headers)
            raw = r.content or b""
            if opts.get("buffer"):
                content = raw
            else:
                enc = opts.get("charset") or opts.get("encoding") or r.encoding or "utf-8"
                try:
                    content = raw.decode(enc, "replace")
                except Exception:
                    content = raw.decode("utf-8", "replace")
            return {"code": r.status_code, "content": content, "error": "",
                    "headers": hdrs, "url": r.url,
                    "_cookies": dict(self._cookies)}

        def req(self, url, options=None):
            try:
                return self._do(url, options)
            except Exception as e:
                return {"code": 0, "content": b"" if (options or {}).get("buffer") else "",
                        "error": str(e), "headers": {}, "url": url, "_cookies": {}}

        def json(self, url, options=None):
            resp = self.req(url, options)
            content = resp.get("content")
            if isinstance(content, bytes):
                content = content.decode("utf-8", "replace")
            return _compat_json.loads(content)

        def cached(self, key, options, fn):
            ttl_ms = (options or {}).get("ttl") or 300000
            now = _compat_time.time()
            hit = _CompatNet._cache.get(key)
            if hit and now - hit[0] < float(ttl_ms) / 1000.0:
                return hit[1]
            val = fn()
            _CompatNet._cache[key] = (now, val)
            return val

        def peek(self, key):
            hit = _CompatNet._cache.get(key)
            return hit[1] if hit else None

        def clearCache(self, key=None):
            if key is None:
                _CompatNet._cache.clear()
            else:
                _CompatNet._cache.pop(key, None)

        def sleep(self, ms):
            try:
                _compat_time.sleep(max(0.0, float(ms) / 1000.0))
            except Exception:
                pass

        def batch(self, reqs, concurrency=4):
            reqs = list(reqs or [])
            def one(item):
                if isinstance(item, dict):
                    return self.req(item.get("url", ""), item.get("options"))
                return self.req(str(item), None)
            if not reqs:
                return []
            with _CompatPool(max_workers=max(1, min(int(concurrency or 4), 8))) as pool:
                return list(pool.map(one, reqs))

        def map(self, items, fn, concurrency=4):
            items = list(items or [])
            if not items:
                return []
            def one(pair):
                i, it = pair
                try:
                    return fn(it, i)
                except Exception:
                    return None
            with _CompatPool(max_workers=max(1, min(int(concurrency or 4), 8))) as pool:
                return list(pool.map(one, list(enumerate(items))))

        def getCookie(self, url):
            return "; ".join("%s=%s" % kv for kv in self._cookies.items())

        def session(self):
            return _CompatSession(self)

    # ---- lxml etree 兜底：html.parser 建树 + 常用 xpath 子集 ----
    from html.parser import HTMLParser as _CompatHTMLParser

    class _CompatNode(object):
        _VOID = {"img", "br", "hr", "input", "meta", "link", "source", "area", "base", "col", "embed", "track", "wbr"}

        def __init__(self, tag, attrs=None, parent=None):
            self.tag = tag
            self.attrib = dict(attrs or [])
            self.parent = parent
            self.children = []
            self._texts = []
            self.tail = ""

        @property
        def text(self):
            return "".join(self._texts) if self._texts else None

        def get(self, name, default=None):
            return self.attrib.get(name, default)

        def itertext(self):
            if self._texts:
                yield "".join(self._texts)
            for c in self.children:
                for t in c.itertext():
                    yield t
                if c.tail:
                    yield c.tail

        def _descendants(self):
            for c in self.children:
                yield c
                for d in c._descendants():
                    yield d

        def xpath(self, expr):
            return _compat_xpath(self, expr)

    class _CompatTreeBuilder(_CompatHTMLParser):
        def __init__(self):
            _CompatHTMLParser.__init__(self, convert_charrefs=True)
            self.root = _CompatNode("html")
            self.stack = [self.root]

        def handle_starttag(self, tag, attrs):
            node = _CompatNode(tag, attrs, self.stack[-1])
            self.stack[-1].children.append(node)
            if tag not in _CompatNode._VOID:
                self.stack.append(node)

        def handle_startendtag(self, tag, attrs):
            self.stack[-1].children.append(_CompatNode(tag, attrs, self.stack[-1]))

        def handle_endtag(self, tag):
            for i in range(len(self.stack) - 1, 0, -1):
                if self.stack[i].tag == tag:
                    del self.stack[i:]
                    break

        def handle_data(self, data):
            if not data:
                return
            cur = self.stack[-1]
            if cur.children:
                cur.children[-1].tail += data
            else:
                cur._texts.append(data)

    def _compat_pred(node, pred):
        pred = pred.strip()
        # or / and（顶层拆分）
        for op in (" or ", " and "):
            parts, depth, last = [], 0, 0
            i = 0
            while i < len(pred):
                if pred[i] in "([":
                    depth += 1
                elif pred[i] in ")]":
                    depth -= 1
                elif depth == 0 and pred.startswith(op, i):
                    parts.append(pred[last:i]); last = i + len(op); i = last; continue
                i += 1
            if parts:
                parts.append(pred[last:])
                vals = [_compat_pred(node, p) for p in parts]
                return any(vals) if op == " or " else all(vals)
        m = _compat_re.match(r"contains\(@([\w-]+),\s*['\"](.*?)['\"]\)$", pred)
        if m:
            return m.group(2) in (node.attrib.get(m.group(1)) or "")
        m = _compat_re.match(r"starts-with\(@([\w-]+),\s*['\"](.*?)['\"]\)$", pred)
        if m:
            return (node.attrib.get(m.group(1)) or "").startswith(m.group(2))
        m = _compat_re.match(r"contains\(text\(\),\s*['\"](.*?)['\"]\)$", pred)
        if m:
            return m.group(1) in "".join(node.itertext())
        m = _compat_re.match(r"@([\w-]+)\s*=\s*['\"](.*?)['\"]$", pred)
        if m:
            return node.attrib.get(m.group(1)) == m.group(2)
        m = _compat_re.match(r"@([\w-]+)$", pred)
        if m:
            return m.group(1) in node.attrib
        if pred.startswith(".//"):
            return len(_compat_xpath(node, pred)) > 0
        if _compat_re.match(r"^[\w-]+$", pred):
            return any(c.tag == pred for c in node.children)
        return True

    def _compat_xpath(context, expr):
        expr = (expr or "").strip()
        # following::tag[n]
        m = _compat_re.match(r"following::([\w-]+)(?:\[(\d+)\])?$", expr)
        if m:
            root = context
            while root.parent is not None:
                root = root.parent
            all_nodes = list(root._descendants())
            try:
                idx = all_nodes.index(context)
            except ValueError:
                idx = -1
            found = [n for n in all_nodes[idx + 1:] if m.group(1) == "*" or n.tag == m.group(1)]
            if m.group(2):
                n = int(m.group(2)) - 1
                return found[n:n + 1]
            return found
        # 拆步骤：// 与 /
        steps = []
        i = 0
        axis = "child"
        if expr.startswith(".//"):
            axis = "desc"; i = 3
        elif expr.startswith("//"):
            axis = "desc"; i = 2
        elif expr.startswith("./"):
            i = 2
        elif expr.startswith("/"):
            i = 1
        buf, depth = "", 0
        while i < len(expr):
            ch = expr[i]
            if ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
            if ch == "/" and depth == 0:
                steps.append((axis, buf)); buf = ""
                if expr.startswith("//", i):
                    axis = "desc"; i += 2
                else:
                    axis = "child"; i += 1
                continue
            buf += ch; i += 1
        if buf:
            steps.append((axis, buf))
        current = [context]
        for axis, step in steps:
            step = step.strip()
            if not step:
                continue
            m = _compat_re.match(r"^([\w*-]+)((?:\[.*\])?)$", step, _compat_re.S)
            if not m:
                return []
            tag, preds_raw = m.group(1), m.group(2)
            preds = _compat_re.findall(r"\[([^\]]*)\]", preds_raw)
            nxt = []
            for node in current:
                cands = list(node._descendants()) if axis == "desc" else list(node.children)
                for c in cands:
                    if tag != "*" and c.tag != tag:
                        continue
                    if all(_compat_pred(c, p) for p in preds if not p.strip().isdigit()):
                        nxt.append(c)
            # 位置谓词 [n]
            for p in preds:
                if p.strip().isdigit():
                    n = int(p.strip()) - 1
                    nxt = nxt[n:n + 1]
            current = nxt
        return current

    class _CompatEtree(object):
        @staticmethod
        def HTML(text):
            if isinstance(text, bytes):
                text = text.decode("utf-8", "replace")
            parser = _CompatTreeBuilder()
            try:
                parser.feed(text or "")
                parser.close()
            except Exception:
                pass
            return parser.root

    def _compat_install(spider):
        try:
            if getattr(spider, "net", None) is None:
                spider.net = _CompatNet()
        except Exception:
            pass
        try:
            if not callable(getattr(spider, "proxyUrl", None)):
                def _proxy_url(param, _s=spider):
                    try:
                        url = param.get("url", "") if isinstance(param, dict) else str(param)
                        typ = param.get("type", "img") if isinstance(param, dict) else "img"
                        getter = getattr(_s, "getProxyUrl", None)
                        if callable(getter):
                            base = getter()
                            if base:
                                from urllib.parse import quote as _q
                                sep = "&" if "?" in base else "?"
                                return base + sep + "type=" + str(typ) + "&url=" + _q(str(url), safe="")
                        return url
                    except Exception:
                        return param.get("url", "") if isinstance(param, dict) else str(param)
                spider.proxyUrl = _proxy_url
        except Exception:
            pass

    if globals().get("etree", True) is None:
        etree = _CompatEtree

    _compat_orig_init = Spider.__init__ if "__init__" in Spider.__dict__ else None
    _compat_orig_spider_init = Spider.init if "init" in Spider.__dict__ else None

    def _compat_wrapped_init(self, *args, **kwargs):
        _compat_install(self)
        if _compat_orig_init is not None:
            _compat_orig_init(self, *args, **kwargs)
        _compat_install(self)

    def _compat_wrapped_spider_init(self, *args, **kwargs):
        _compat_install(self)
        result = None
        if _compat_orig_spider_init is not None:
            result = _compat_orig_spider_init(self, *args, **kwargs)
        _compat_install(self)
        return result

    Spider.__init__ = _compat_wrapped_init
    Spider.init = _compat_wrapped_spider_init
except Exception:
    pass
# ===== 兼容垫片结束 =====

# -*- coding: utf-8 -*-
# 羊壳运行时兼容垫片：规范六接口签名/返回/入参容忍，内容逻辑不动
try:
    _YK_ORIG = {}
    for _n in ('init','homeContent','homeVideoContent','categoryContent','detailContent','searchContent','playerContent'):
        if hasattr(Spider, _n):
            _YK_ORIG[_n] = getattr(Spider, _n)
    def _yk_pg(pg):
        try: return max(1, int(pg))
        except Exception: return 1
    def _yk_items(v):
        out=[]
        if isinstance(v, list):
            for it in v:
                if isinstance(it, dict):
                    it=dict(it)
                    for k in ('vod_id','vod_name','vod_pic','vod_remarks'):
                        if k in it and it[k] is not None: it[k]=str(it[k])
                    out.append(it)
        return out
    def _yk_call(fn, *argsets):
        last=None
        for a in argsets:
            try: return fn(*a)
            except TypeError as e: last=e; continue
        if last: raise last
    def _yk_init(self, extend=''):
        if isinstance(extend, dict):
            try: extend=json.dumps(extend, ensure_ascii=False)
            except Exception: extend=''
        if extend is None: extend=''
        fn=_YK_ORIG.get('init')
        if fn:
            try: return _yk_call(lambda *a: fn(self,*a), (extend,), ())
            except Exception: pass
    def _yk_home_video(self):
        fn=_YK_ORIG.get('homeVideoContent')
        if fn:
            try:
                r=_yk_call(lambda *a: fn(self,*a), (), (False,))
                if isinstance(r, dict) and r.get('list'): return {'list':_yk_items(r['list'])}
            except Exception: pass
        # 兜底：首分类
        try:
            h=_yk_home(self, False); cls=h.get('class') or []
            if h.get('list'): return {'list':h['list']}
            if cls:
                c=_yk_category(self, cls[0]['type_id'], 1, False, {})
                return {'list':c.get('list') or []}
        except Exception: pass
        return {'list': []}
    def _yk_home(self, filter=False):
        fn=_YK_ORIG.get('homeContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a), (filter,), (False,), ())
            except Exception: r=None
        if not isinstance(r, dict): r={}
        cls=[]
        for c in (r.get('class') or []):
            if isinstance(c, dict) and c.get('type_name') is not None:
                cls.append({'type_id':str(c.get('type_id', c.get('type_name'))), 'type_name':str(c['type_name'])})
            elif isinstance(c, (str,int)):
                cls.append({'type_id':str(c), 'type_name':str(c)})
        filters=r.get('filters') if isinstance(r.get('filters'), dict) else {}
        items=_yk_items(r.get('list'))
        if not items:
            fn2=_YK_ORIG.get('homeVideoContent')
            if fn2:
                try:
                    r2=_yk_call(lambda *a: fn2(self,*a), (), (False,))
                    if isinstance(r2, dict): items=_yk_items(r2.get('list'))
                except Exception: pass
        return {'class':cls, 'filters':filters, 'list':items}
    def _yk_category(self, tid, pg=1, filter=False, extend=None):
        pg=_yk_pg(pg); tid=str(tid)
        if extend is None: extend={}
        fn=_YK_ORIG.get('categoryContent'); r=None
        if fn:
            r=_yk_call(lambda *a: fn(self,*a), (tid,pg,filter,extend),(tid,str(pg),filter,extend),(tid,pg,False,{}),(tid,pg))
        if not isinstance(r, dict): r={}
        items=_yk_items(r.get('list'))
        return {'page':pg,'pagecount':int(r.get('pagecount') or pg),'limit':int(r.get('limit') or len(items) or 20),'total':int(r.get('total') or len(items)),'list':items}
    def _yk_search(self, key, quick=False, pg=1):
        pg=_yk_pg(pg); fn=_YK_ORIG.get('searchContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a),(key,quick,pg),(key,quick,str(pg)),(key,quick))
            except Exception: r=None
        if not isinstance(r, dict): r={}
        items=_yk_items(r.get('list'))
        return {'page':pg,'pagecount':int(r.get('pagecount') or pg),'limit':int(r.get('limit') or len(items) or 20),'total':int(r.get('total') or len(items)),'list':items}
    def _yk_detail(self, ids):
        if not isinstance(ids, (list,tuple)): ids=[ids]
        ids=[str(i) for i in ids]
        fn=_YK_ORIG.get('detailContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a),(ids,),(ids[0] if ids else '',))
            except Exception: r=None
        if not isinstance(r, dict): r={}
        items=[]
        for it in (r.get('list') or []):
            if isinstance(it, dict):
                it=dict(it)
                it.setdefault('vod_play_from','播放'); it.setdefault('vod_play_url','')
                items.append(it)
        return {'list':items}
    def _yk_player(self, flag, id, vipFlags=None):
        fn=_YK_ORIG.get('playerContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a),(flag,id,vipFlags or []),(flag,id))
            except Exception: r=None
        if not isinstance(r, dict): r={'parse':1,'playUrl':'','url':str(id)}
        r.setdefault('parse',1); r.setdefault('playUrl',''); r.setdefault('url',str(id))
        return r
    Spider.init=_yk_init; Spider.homeContent=_yk_home; Spider.homeVideoContent=_yk_home_video
    Spider.categoryContent=_yk_category; Spider.searchContent=_yk_search
    Spider.detailContent=_yk_detail; Spider.playerContent=_yk_player
except Exception:
    pass
