# 酷我音乐 FongMi 爬虫 v1.1.1（Roman，2026-12-03）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

import re
import json
import math
import time
import random
from urllib.parse import quote

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
PLAY_UA = "Mozilla/5.0 (Linux; Android 10)"
HM_NAME = "Hm_Iuvt_cdb524f42f23cer9b268564v7y735ewrq2324"
DEFAULT_HOST = "https://www.kuwo.cn"
TIERS = [
    ("2000", "无损", "2000", "flac"),
    ("320", "高品质", "320", "mp3"),
    ("128", "标准", "128", "mp3"),
]
PAGE_SIZE = 30
SAMPLE_SIZE = 181521
ALBUM_LINES = 8
MEDIA_SUFFIXES = (
    ".mp3",
    ".flac",
    ".m4a",
    ".aac",
    ".ogg",
    ".wav",
    ".m3u8",
    ".mp4",
    ".flv",
    ".ts",
    ".mkv",
    ".webm",
    ".mov",
    ".mpd",
)
HINT_CARD = (
    "想看「我喜欢听」和你建的歌单：在本站点的扩展参数 ext 中填入 "
    "{\"kuwo\": \"整串Cookie\"}（电脑浏览器登录 www.kuwo.cn 后按 F12→应用→Cookie 复制整串 Cookie），"
    "填好后「我的歌单」会出现在首页分类里。"
)
HINT_DETAIL = (
    "想看「我喜欢听」和你建的歌单：在本站点的扩展参数 ext 中填入 "
    "{\"kuwo\": \"整串Cookie\"}（电脑浏览器登录 www.kuwo.cn 后按 F12→应用→Cookie 复制整串 Cookie）。"
    "填好后回到首页，「我的歌单」会自动出现在分类里。"
)
HINT_NOTICE = "还没填登录凭据：请先在扩展参数 ext 中填入 {\"kuwo\": \"整串Cookie\"}"

BANGS = [
    ("bang-16", "热歌榜", 16),
    ("bang-17", "新歌榜", 17),
    ("bang-93", "飙升榜", 93),
    ("bang-22", "欧美榜", 22),
    ("bang-23", "日韩榜", 23),
    ("bang-26", "经典榜", 26),
    ("bang-145", "畅销榜", 145),
    ("bang-158", "短视频热歌", 158),
    ("bang-176", "DJ嗨歌榜", 176),
    ("bang-187", "流行趋势榜", 187),
    ("bang-12", "Billboard", 12),
    ("bang-13", "UK榜", 13),
    ("bang-14", "韩国榜", 14),
    ("bang-15", "日本榜", 15),
]
ACATS = [
    ("ac-1", "华语男", 1),
    ("ac-2", "华语女", 2),
    ("ac-3", "华语组合", 3),
    ("ac-4", "日韩男", 4),
    ("ac-5", "日韩女", 5),
    ("ac-6", "日韩组合", 6),
    ("ac-7", "欧美男", 7),
    ("ac-8", "欧美女", 8),
    ("ac-9", "欧美组合", 9),
    ("ac-0", "其他歌手", 0),
]
PLTAGS = [
    ("短视频", "2189"),
    ("经典", "1265"),
    ("情歌", "2200"),
    ("BGM", "2199"),
    ("演唱会", "2212"),
    ("游戏", "1877"),
    ("怀旧", "155"),
    ("合唱", "2201"),
    ("网络", "621"),
    ("儿童", "171"),
    ("ACG", "181"),
    ("影视", "180"),
    ("网红", "1879"),
    ("春节", "2190"),
    ("翻唱", "1848"),
    ("伤感", "146"),
    ("解压", "62"),
    ("励志", "58"),
    ("开心", "143"),
    ("甜蜜", "137"),
    ("兴奋", "139"),
    ("安静", "67"),
    ("思念", "160"),
    ("开车", "376"),
    ("运动", "366"),
    ("睡眠", "354"),
    ("跳舞", "378"),
    ("学习", "1876"),
    ("清晨", "353"),
    ("KTV", "361"),
    ("店铺专用", "263"),
    ("校园", "382"),
    ("旅行", "375"),
    ("工作", "386"),
    ("广场舞", "334"),
    ("通勤", "2202"),
    ("宅家", "2203"),
    ("Citywalk", "2214"),
    ("露营", "2213"),
    ("70后", "637"),
    ("80后", "638"),
    ("90后", "639"),
    ("00后", "640"),
    ("流行", "393"),
    ("DJ", "168"),
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
    ("古风", "127"),
    ("佛乐", "220"),
    ("轻音乐", "173"),
    ("纯音乐", "577"),
    ("电子", "391"),
    ("喊麦", "216"),
    ("3D", "1366"),
    ("器乐", "578"),
    ("摇滚", "389"),
    ("民歌", "1921"),
    ("民谣", "392"),
    ("古典", "390"),
    ("嘻哈", "387"),
    ("乡村", "399"),
    ("爵士", "397"),
    ("R&B", "394"),
    ("华语", "37"),
    ("欧美", "35"),
    ("韩语", "1093"),
    ("粤语", "13"),
    ("日语", "1091"),
    ("小语种", "12"),
]


def _base36(n):
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    n = int(n)
    if n <= 0:
        return "0"
    out = ""
    while n > 0:
        out = digits[n % 36] + out
        n //= 36
    return out


def _js_str(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float) and v == int(v):
        return str(int(v))
    return str(v)


def _qs(obj):
    parts = []
    for k in obj:
        v = obj[k]
        if v is None:
            continue
        parts.append(quote(str(k), safe="-_.!~*'()") + "=" + quote(_js_str(v), safe="-_.!~*'()"))
    return "&".join(parts)


def _to_int(v, default=0):
    if isinstance(v, bool):
        return default
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        return int(v)
    m = re.match(r"^\s*[+-]?\d+", str(v if v is not None else ""))
    if m:
        try:
            return int(m.group(0))
        except Exception:
            return default
    return default


def _js_num_str(x):
    if x != x:
        return "NaN"
    if x == 0:
        return "0"
    if abs(x) >= 1e21:
        return repr(x)
    if x == int(x):
        return str(int(x))
    return repr(x)


def _js_parse_int(s):
    s = str(s).lstrip()
    sign = 1
    if s[:1] in ("+", "-"):
        if s[0] == "-":
            sign = -1
        s = s[1:]
    digs = ""
    for ch in s:
        if ch.isdigit():
            digs += ch
        else:
            break
    if not digs:
        return float("nan")
    return sign * float(int(digs))


def _kw_secret(t, e):
    if not e:
        return None
    n = "".join(str(ord(ch)) for ch in e)
    o = len(n) // 5

    def charat(s, i):
        return s[i] if 0 <= i < len(s) else ""

    rs = charat(n, o) + charat(n, 2 * o) + charat(n, 3 * o) + charat(n, 4 * o) + charat(n, 5 * o)
    r = _js_parse_int(rs)
    c = -(-len(e) // 2)
    l = 2 ** 31 - 1
    if r < 2:
        return None
    d = math.floor(1e9 * random.random() + 0.5) % 100000000
    n = n + str(int(d))
    while len(n) > 10:
        n = _js_num_str(_js_parse_int(n[:10]) + _js_parse_int(n[10:]))
    n = (r * float(n) + c) % l
    out = []
    for ch in str(t):
        g = ord(ch) ^ math.floor(n / l * 255)
        out.append(("0" + format(int(g), "x")) if g < 16 else format(int(g), "x"))
        n = (r * n + c) % l
    dh = format(int(d), "x")
    while len(dh) < 8:
        dh = "0" + dh
    return "".join(out) + dh


def _fee_info(s):
    pi = s.get("payInfo") or {}
    fee = False
    if s.get("isListenFee") is not None:
        fee = (s.get("isListenFee") is True) or (str(s.get("isListenFee")) == "true")
    elif str(pi.get("limitfree")) != "1":
        fee = (str(pi.get("listen_fragment")) == "1") or (str(s.get("tpay")) == "1")
    ft = pi.get("feeType") or {}
    vip = fee and str(ft.get("vip")) == "1"
    return {
        "fee": fee,
        "vip": vip,
    }


def _tier_label(s):
    if s.get("hasLossless") is not None:
        return "无损" if s.get("hasLossless") else "320k"
    m = str(s.get("MINFO") or "")
    n = str(s.get("N_MINFO") or "")
    if re.search(r"level:(zply|zpga)", n):
        return "Hi-Res"
    if re.search(r"format:flac", m):
        return "无损"
    if re.search(r"bitrate:320,format:mp3", m):
        return "320k"
    if re.search(r"bitrate:128", m):
        return "128k"
    return ""


def _mark_parts(fee, vip, q):
    parts = []
    if fee:
        parts.append("VIP" if vip else "付费")
    if q:
        parts.append(q)
    return parts


def _cover(pic):
    p = str(pic or "")
    if "/albumcover/120/" in p:
        p = p.replace("/albumcover/120/", "/albumcover/500/")
    if "/starheads/120/" in p:
        p = p.replace("/starheads/120/", "/starheads/500/")
    return p


def _ep_name(name):
    return str(name or "").replace("$", "_").replace("#", "_")


def _cookie_pick(raw, name):
    parts = str(raw or "").split(";")
    for part in parts:
        eq = part.find("=")
        if eq <= 0:
            continue
        if part[:eq].strip() == name:
            return part[eq + 1:].strip()
    return ""


def _bang_name(bang_id):
    for _cid, name, bid in BANGS:
        if str(bid) == str(bang_id):
            return name
    return "榜单"


def _fold(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _sanitize_element(text):
    out = _fold(text)
    out = out.replace("导演", "导·演")
    return out


def _is_banned_body(line):
    if "\r" in line or "\n" in line:
        return True
    if "导演" in line:
        return True
    if "已为您解析汇聚" in line:
        return True
    if "━" in line:
        return True
    if re.search(r"共\s*\d+\s*(首|集|张|部|曲)", line):
        return True
    if re.search(r"已装配前\s*\d+", line):
        return True
    return False


def _body_line(elements):
    cleaned = []
    for item in elements:
        value = _sanitize_element(item)
        if value and not _is_banned_body(value):
            cleaned.append(value)
    while cleaned:
        line = " · ".join(cleaned)
        if not _is_banned_body(line):
            return line
        cleaned = cleaned[:-1]
    return ""


def _header_get(headers, name):
    if not isinstance(headers, dict):
        return ""
    for key in headers:
        if str(key).lower() == name.lower():
            value = headers[key]
            if isinstance(value, (list, tuple)):
                return "; ".join(str(v) for v in value)
            return str(value or "")
    return ""


def _suffix_known(url):
    path = str(url or "").split("?")[0].split("#")[0].lower()
    for suffix in MEDIA_SUFFIXES:
        if path.endswith(suffix):
            return True
    return False



class Spider(BaseSpider):
    def __init__(self):
        super().__init__()
        self.siteUrl = DEFAULT_HOST
        self._login = {
            "uid": "",
            "sid": "",
        }

    def init(self, extend=""):
        host = ""
        kuwo_raw = ""
        if isinstance(extend, dict):
            host = str(extend.get("host") or "")
            kuwo_raw = str(extend.get("kuwo") or "")
        elif isinstance(extend, str) and extend.strip():
            try:
                parsed = json.loads(extend)
                if isinstance(parsed, dict):
                    host = str(parsed.get("host") or "")
                    kuwo_raw = str(parsed.get("kuwo") or "")
                elif extend.strip().startswith("http"):
                    host = extend.strip()
            except Exception:
                if extend.strip().startswith("http"):
                    host = extend.strip()
        host = host.strip()
        if host and host.startswith("http"):
            self.siteUrl = host.rstrip("/")
        uid = _cookie_pick(kuwo_raw, "userid")
        if uid.isdigit():
            self._login = {
                "uid": uid,
                "sid": _cookie_pick(kuwo_raw, "sid"),
            }
        return None

    def isVideoFormat(self, url):
        low = str(url or "").lower()
        return (
            (".m3u8" in low)
            or (".mp4" in low)
            or (".flv" in low)
            or (".mpd" in low)
            or (".mp3" in low)
            or (".flac" in low)
            or (".m4a" in low)
            or (".aac" in low)
        )

    def manualVideoCheck(self):
        return False

    def _req_id(self):
        return "kw" + _base36(int(time.time() * 1000)) + _base36(int(random.random() * 1000000))

    def _get_json(self, url, headers):
        resp = self.net.req(url, {
            "headers": headers,
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "timeout": 8000,
        })
        if resp.get("error"):
            raise Exception(str(resp["error"]))
        content = resp.get("content")
        parsed = None
        if isinstance(content, dict):
            parsed = content
        else:
            try:
                parsed = json.loads(content)
            except Exception:
                parsed = None
        return resp.get("code"), parsed

    def _fetch_token(self):
        resp = self.net.req(self.siteUrl + "/", {
            "headers": {
                "User-Agent": UA,
            },
            "timeout": 8000,
        })
        if resp.get("error"):
            raise Exception(str(resp["error"]))
        cookie = _header_get(resp.get("headers"), "Set-Cookie")
        m = re.search(re.escape(HM_NAME) + r"=([^;]+)", cookie)
        value = m.group(1) if m else ""
        if not value:
            raise Exception("酷我令牌获取失败")
        return value

    def _token(self, force=False):
        if force:
            self.net.clearCache("kw_hm_token_v1")
        return self.net.cached("kw_hm_token_v1", {
            "ttl": 43200000,
            "stale": False,
        }, self._fetch_token)

    def _api_request(self, path, params):
        token = self._token()
        p = {
            "httpsStatus": 1,
            "plat": "web_www",
            "reqId": self._req_id(),
            "from": "",
        }
        p.update(params)
        return {
            "url": self.siteUrl + path + "?" + _qs(p),
            "options": {
                "headers": {
                    "User-Agent": UA,
                    "Referer": self.siteUrl + "/",
                    "Secret": _kw_secret(token, HM_NAME),
                    "Cookie": HM_NAME + "=" + token,
                },
                "timeout": 8000,
            },
        }

    def _api(self, path, params, is_retry=False):
        req = self._api_request(path, params)
        _code, d = self._get_json(req["url"], req["options"]["headers"])
        if not isinstance(d, dict):
            raise Exception("酷我接口返回异常")
        if d.get("success") is False and re.search("illegal", str(d.get("message") or ""), re.I) and not is_retry:
            self._token(True)
            return self._api(path, params, True)
        return d

    def _artist_api(self, path, params):
        try:
            d = self._api(path, params)
            if d and d.get("code") == 200:
                return d
        except Exception:
            pass
        _code, d2 = self._get_json("http://wapi.kuwo.cn" + path + "?" + _qs(params), {
            "User-Agent": UA,
        })
        if not isinstance(d2, dict) or d2.get("code") != 200:
            raise Exception("酷我歌手接口异常")
        return d2

    def _login_params(self):
        if not self._login["uid"]:
            return {}
        return {
            "loginUid": self._login["uid"],
            "loginSid": self._login["sid"] or "",
        }

    def _data_list(self, d, key):
        data = d.get("data") if isinstance(d, dict) else None
        if not isinstance(data, dict):
            raise ValueError("酷我接口数据缺失")
        value = data.get(key)
        if not isinstance(value, list):
            raise ValueError("酷我接口数据缺失")
        return value

    def _mk_ref(self, s, ctx):
        fi = _fee_info(s)
        rid = s.get("rid")
        if rid is None:
            rid = str(s.get("musicrid") or "").replace("MUSIC_", "")
        ref = {
            "rid": str(rid),
            "name": s.get("name") or "",
            "artist": s.get("artist") or "",
            "album": s.get("album") or "",
            "pic": _cover(s.get("pic") or ""),
            "duration": _to_int(s.get("duration")),
            "fee": 1 if fi["fee"] else 0,
            "vip": 1 if fi["vip"] else 0,
            "q": _tier_label(s),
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
        return ref

    def _entry(self, s, ctx):
        ref = self._mk_ref(s, ctx)
        return {
            "ref": ref,
            "title": s.get("name") or "",
            "pic": ref["pic"],
        }

    def _song_card(self, entry, genre):
        ref = entry["ref"]
        parts = _mark_parts(bool(ref["fee"]), bool(ref["vip"]), ref["q"])
        tail = (ref["artist"] or "") + ((" · " + ref["album"]) if ref["album"] else "")
        if tail:
            parts.append(tail)
        return {
            "vod_id": json.dumps(ref, ensure_ascii=False),
            "vod_name": entry["title"],
            "vod_pic": ref["pic"],
            "vod_remarks": " · ".join(parts),
            "vod_class": genre or "",
            "style": {
                "type": "rect",
                "ratio": 1,
            },
        }

    def _artist_card(self, a, cat_name):
        aid = str(a.get("id") or "")
        pic = a.get("pic300") or a.get("pic") or ""
        ref = {
            "aid": aid,
            "aname": a.get("name") or "",
            "apic": pic,
            "anum": _to_int(a.get("musicNum")),
        }
        bits = []
        if a.get("musicNum"):
            bits.append(str(a.get("musicNum")) + " 首歌曲")
        if a.get("albumNum"):
            bits.append(str(a.get("albumNum")) + " 张专辑")
        return {
            "vod_id": json.dumps(ref, ensure_ascii=False),
            "vod_name": a.get("name") or "",
            "vod_pic": pic,
            "vod_remarks": " · ".join(bits),
            "vod_class": cat_name or "",
            "style": {
                "type": "rect",
                "ratio": 1,
            },
        }

    def _playlist_card(self, p, mine):
        pid = str(p.get("id")) if p.get("id") is not None else ""
        pic = p.get("img500") or p.get("img") or ""
        total = _to_int(p.get("total") if p.get("total") is not None else p.get("musicnum"))
        ref = {
            "pid": pid,
            "pname": p.get("name") or p.get("title") or "",
            "ptotal": total,
            "ppic": pic,
        }
        if mine:
            ref["mine"] = 1
        bits = []
        if total:
            bits.append(str(total) + " 首")
        uname = p.get("uname") or p.get("userName") or ""
        if uname:
            bits.append(uname)
        return {
            "vod_id": json.dumps(ref, ensure_ascii=False),
            "vod_name": p.get("name") or p.get("title") or "",
            "vod_pic": pic,
            "vod_remarks": " · ".join(bits),
            "vod_class": "",
            "style": {
                "type": "rect",
                "ratio": 1,
            },
        }

    def _load_bang_entries(self, bang_id, page):
        last_error = None
        for _attempt in range(2):
            d = self._api("/api/www/bang/bang/musicList", {
                "bangId": bang_id,
                "pn": page,
                "rn": PAGE_SIZE,
            })
            if d.get("code") != 200:
                raise Exception("酷我榜单接口异常：" + str(d.get("msg") or d.get("message") or d.get("code")))
            try:
                lst = self._data_list(d, "musicList")
            except ValueError as e:
                last_error = e
                continue
            return [
                self._entry(s, {
                    "src": "bang",
                    "srcId": bang_id,
                    "page": page,
                    "idx": i,
                })
                for i, s in enumerate(lst)
            ]
        raise last_error

    def _bang_entries(self, bang_id, page):
        return self.net.cached("kw:bang:" + str(bang_id) + ":" + str(page), {
            "ttl": 600000,
            "stale": False,
        }, lambda: self._load_bang_entries(bang_id, page))

    def _load_search_entries(self, keyword, page):
        qs = _qs({
            "client": "kt",
            "all": keyword,
            "pn": page - 1,
            "rn": PAGE_SIZE,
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
        d = None
        for _attempt in range(2):
            _code, d = self._get_json("http://search.kuwo.cn/r.s?" + qs, {
                "User-Agent": UA,
            })
            if isinstance(d, dict) and isinstance(d.get("abslist"), list):
                break
            d = None
        if not isinstance(d, dict):
            raise Exception("酷我搜索接口返回异常")
        entries = []
        for i, s in enumerate(d.get("abslist") or []):
            short = s.get("web_albumpic_short") or ""
            pic = ""
            if short:
                pic = "https://img1.kuwo.cn/star/albumcover/500/" + "/".join(short.split("/")[1:])
            row = {
                "rid": str(s.get("MUSICRID") or "").replace("MUSIC_", ""),
                "name": s.get("NAME") or s.get("SONGNAME") or "",
                "artist": s.get("ARTIST") or "",
                "album": s.get("ALBUM") or "",
                "pic": pic,
                "duration": _to_int(s.get("DURATION")),
                "payInfo": s.get("payInfo"),
                "tpay": s.get("tpay"),
                "MINFO": s.get("MINFO"),
                "N_MINFO": s.get("N_MINFO"),
            }
            entries.append(self._entry(row, {
                "src": "search",
                "kw": keyword,
                "page": page,
                "idx": i,
            }))
        return entries

    def _search_entries(self, keyword, page):
        return self.net.cached("kw:search:" + keyword + ":" + str(page), {
            "ttl": 600000,
            "stale": False,
        }, lambda: self._load_search_entries(keyword, page))

    def _artist_music_rows(self, aid, page):
        d = self._artist_api("/api/www/artist/artistMusic", {
            "artistid": aid,
            "pn": page,
            "rn": PAGE_SIZE,
        })
        rows = self._data_list(d, "list")
        total = _to_int((d.get("data") or {}).get("total"))
        return rows, total

    def _load_artist_entries(self, aid):
        rows, total = self._artist_music_rows(aid, 1)
        if total == 0 and not rows:
            rows, total = self._artist_music_rows(aid, 1)
            if total == 0 and not rows:
                raise ValueError("酷我未返回歌手歌曲")
        rows = list(rows)
        pages = min(10, -(-total // PAGE_SIZE))
        if not rows:
            pages = 1
        if pages > 1:
            batch_reqs = []
            for p in range(2, pages + 1):
                batch_reqs.append(self._api_request("/api/www/artist/artistMusic", {
                    "artistid": aid,
                    "pn": p,
                    "rn": PAGE_SIZE,
                }))
            results = self.net.batch(batch_reqs, 4)
            for offset, resp in enumerate(results):
                page = offset + 2
                page_rows = None
                try:
                    if resp.get("error"):
                        raise Exception(str(resp["error"]))
                    d = json.loads(resp.get("content"))
                    if isinstance(d, dict) and d.get("code") == 200:
                        page_rows = self._data_list(d, "list")
                except Exception:
                    page_rows = None
                if page_rows is None:
                    try:
                        page_rows, _total = self._artist_music_rows(aid, page)
                    except Exception:
                        page_rows = []
                rows.extend(page_rows)
        rows = rows[:300]
        return [
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            self._entry(s, {
                "src": "artist",
                "srcId": aid,
                "idx": i,
            })
            for i, s in enumerate(rows)
        ]

    def _artist_entries(self, aid):
        return self.net.cached("kw:artist:" + str(aid), {
            "ttl": 1800000,
            "stale": False,
        }, lambda: self._load_artist_entries(aid))

    def _artist_cards(self, cat, page):
        last_error = None
        for _attempt in range(2):
            d = self._artist_api("/api/www/artist/artistInfo", {
                "category": cat,
                "prefix": "",
                "pn": page,
                "rn": PAGE_SIZE,
            })
            try:
                lst = self._data_list(d, "artistList")
            except ValueError as e:
                last_error = e
                continue
            name = ""
            for _cid, cname, c in ACATS:
                if c == cat:
                    name = cname
            return [self._artist_card(a, name) for a in lst]
        raise last_error

    def _load_artist_albums(self, aid):
        d = self._artist_api("/api/www/artist/artistAlbum", {
            "artistid": aid,
            "pn": 1,
            "rn": 50,
        })
        albums = []
        for a in self._data_list(d, "albumList"):
            row = {
                "albumid": str(a.get("albumid") or ""),
                "name": a.get("album") or "",
                "pic": a.get("pic") or "",
                "releaseDate": a.get("releaseDate") or "",
            }
            if row["albumid"]:
                albums.append(row)
        return albums

    def _artist_albums(self, aid):
        return self.net.cached("kw:albums:" + str(aid), {
            "ttl": 1800000,
            "stale": False,
        }, lambda: self._load_artist_albums(aid))

    def _load_album_entries(self, album_id):
        d = self._artist_api("/api/www/album/albumInfo", {
            "albumId": album_id,
        })
        lst = self._data_list(d, "musicList")
        return [
            self._entry(s, {
                "src": "album",
                "srcId": album_id,
                "idx": i,
            })
            for i, s in enumerate(lst)
        ]

    def _album_entries(self, album_id):
        return self.net.cached("kw:album:" + str(album_id), {
            "ttl": 1800000,
            "stale": False,
        }, lambda: self._load_album_entries(album_id))

    def _load_rcm_cards(self, page):
        p = {
            "id": "rcm",
            "pn": page,
            "rn": PAGE_SIZE,
        }
        p.update(self._login_params())
        last_error = None
        for _attempt in range(2):
            d = self._api("/api/www/rcm/index/playlist", p)
            if d.get("code") != 200:
                raise Exception("酷我推荐歌单接口异常：" + str(d.get("msg") or d.get("message") or d.get("code")))
            try:
                lst = self._data_list(d, "list")
            except ValueError as e:
                last_error = e
                continue
            return [self._playlist_card(pl, False) for pl in lst]
        raise last_error

    def _rcm_cards(self, page):
        return self.net.cached("kw:plrcm:" + (self._login["uid"] or "0") + ":" + str(page), {
            "ttl": 600000,
            "stale": False,
        }, lambda: self._load_rcm_cards(page))

    def _load_tag_cards(self, tag_id, page):
        p = {
            "id": tag_id,
            "pn": page,
            "rn": PAGE_SIZE,
            "order": "new",
        }
        p.update(self._login_params())
        last_error = None
        for _attempt in range(2):
            d = self._api("/api/www/classify/playlist/getTagPlayList", p)
            if d.get("code") != 200:
                raise Exception("酷我标签歌单接口异常：" + str(d.get("msg") or d.get("message") or d.get("code")))
            try:
                lst = self._data_list(d, "data")
            except ValueError as e:
                last_error = e
                continue
            return [self._playlist_card(pl, False) for pl in lst]
        raise last_error

    def _tag_cards(self, tag_id, page):
        return self.net.cached("kw:pltag:" + str(tag_id) + ":" + str(page), {
            "ttl": 600000,
            "stale": False,
        }, lambda: self._load_tag_cards(tag_id, page))

    def _playlist_page(self, pid, pn):
        p = {
            "pid": pid,
            "pn": pn,
            "rn": PAGE_SIZE,
        }
        p.update(self._login_params())
        return self._api("/api/www/playlist/playListInfo", p)

    def _load_playlist_entries(self, pid):
        d = None
        lst = None
        last_error = None
        for _attempt in range(2):
            d = self._playlist_page(pid, 1)
            if d.get("code") != 200:
                raise Exception("酷我歌单详情接口异常：" + str(d.get("msg") or d.get("message") or d.get("code")))
            try:
                lst = self._data_list(d, "musicList")
            except ValueError as e:
                last_error = e
                continue
            break
        if lst is None:
            raise last_error
        total = _to_int((d.get("data") or {}).get("total"))
        rows = list(lst)
        pages = min(10, -(-total // PAGE_SIZE)) if total > 0 else 1
        if pages > 1 and len(rows) < 300:
            batch_reqs = []
            for pn in range(2, pages + 1):
                p = {
                    "pid": pid,
                    "pn": pn,
                    "rn": PAGE_SIZE,
                }
                p.update(self._login_params())
                batch_reqs.append(self._api_request("/api/www/playlist/playListInfo", p))
            results = self.net.batch(batch_reqs, 4)
            for offset, resp in enumerate(results):
                pn = offset + 2
                page_rows = None
                try:
                    if resp.get("error"):
                        raise Exception(str(resp["error"]))
                    pd = json.loads(resp.get("content"))
                    if isinstance(pd, dict) and pd.get("code") == 200:
                        page_rows = self._data_list(pd, "musicList")
                except Exception:
                    page_rows = None
                if page_rows is None:
                    try:
                        pd = self._playlist_page(pid, pn)
                        if pd.get("code") == 200:
                            page_rows = self._data_list(pd, "musicList")
                    except Exception:
                        page_rows = None
                if page_rows is None:
                    break
                rows.extend(page_rows)
                if not page_rows or len(rows) >= total or len(rows) >= 300:
                    break
        rows = rows[:300]
        entries = [
            self._entry(s, {
                "src": "plist",
                "srcId": pid,
                "page": i // PAGE_SIZE + 1,
                "idx": i,
            })
            for i, s in enumerate(rows)
        ]
        return {
            "items": entries,
            "total": total or len(rows),
        }

    def _playlist_entries(self, pid):
        hit = self.net.cached("kw:plist:" + str(pid), {
            "ttl": 600000,
            "stale": False,
        }, lambda: self._load_playlist_entries(pid))
        return hit["items"], hit["total"]

    def _load_my_cards(self, uid):
        url = "http://nplserver.kuwo.cn/pl.svc?" + _qs({
            "op": "getlistbyuid",
            "uid": uid,
            "encode": "utf-8",
        })
        _code, d = self._get_json(url, {
            "User-Agent": UA,
        })
        if not isinstance(d, dict) or d.get("result") != "ok":
            raise Exception("酷我我的歌单接口异常")
        lst = list(d.get("plist") or [])
        lst.sort(key=lambda pl: 0 if pl.get("type") == "MYFAVORITE" else 1)
        return [
            self._playlist_card({
                "id": pl.get("id"),
                "title": pl.get("title"),
                "total": pl.get("musicnum"),
                "img": pl.get("pic") or "",
            }, True)
            for pl in lst
        ]

    def _my_cards(self, uid):
        return self.net.cached("kw:mypl:" + str(uid), {
            "ttl": 1800000,
            "stale": False,
        }, lambda: self._load_my_cards(uid))

    def _queue_for(self, ref):
        try:
            src = ref.get("src")
            src_id = ref.get("srcId")
            if src == "plist" and src_id:
                entries, _t = self._playlist_entries(src_id)
                return entries
            if src == "album" and src_id:
                return self._album_entries(src_id)
            if src == "bang" and src_id:
                pg = ref.get("page") or 1
                first = self._bang_entries(src_id, pg)
                items = list(first)
                if len(first) >= PAGE_SIZE:
                    try:
                        items.extend(self._bang_entries(src_id, pg + 1))
                    except Exception:
                        pass
                return items
            if src == "search" and ref.get("kw"):
                pg = ref.get("page") or 1
                first = self._search_entries(ref["kw"], pg)
                items = list(first)
                if len(first) >= PAGE_SIZE:
                    try:
                        items.extend(self._search_entries(ref["kw"], pg + 1))
                    except Exception:
                        pass
                return items
            if src == "artist" and src_id:
                return self._artist_entries(src_id)
        except Exception:
            return None
        return None

    def _episodes(self, entries, tier_id, with_artist_line):
        eps = []
        for e in entries:
            ref = e["ref"]
            nm = e["title"]
            ar = ref.get("artist") or ""
            if with_artist_line and ar:
                nm = nm + " - " + ar
            eps.append(_ep_name(nm) + "$" + str(ref["rid"]) + "@@" + str(tier_id) + "@@" + str(ref.get("duration") or 0))
        return eps

    def _tier_lines(self, entries, with_artist_line):
        froms = []
        urls = []
        for tier_id, tier_name, _br, _fmt in TIERS:
            froms.append(tier_name)
            urls.append("#".join(self._episodes(entries, tier_id, with_artist_line)))
        return froms, urls

    def _brand_block(self):
        sep = ""
        for _i in range(28):
            sep += "━"
        lines = [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.siteUrl,
            sep,
        ]
        return "\n".join(lines)

    def _summary(self, elements):
        out = self._brand_block()
        body = _body_line(elements)
        if body:
            out += "\n" + body
        return out

    def _to_page(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        return page

    def _page_form(self, page, cards, limit, total=None):
        if total is not None:
            pagecount = -(-total // limit)
            if pagecount < 1:
                pagecount = 1
            return {
                "page": page,
                "pagecount": pagecount,
                "limit": limit,
                "total": total,
                "list": cards,
            }
        n = len(cards)
        if n == 0:
            return {
                "page": page,
                "pagecount": 1,
                "limit": limit,
                "total": 0,
                "list": [],
            }
        if n < limit:
            return {
                "page": page,
                "pagecount": page,
                "limit": limit,
                "total": (page - 1) * limit + n,
                "list": cards,
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            }
        return {
            "page": page,
            "pagecount": page + 1,
            "limit": limit,
            "total": page * limit,
            "list": cards,
        }

    def _empty_form(self, page):
        return {
            "page": page,
            "pagecount": 1,
            "limit": PAGE_SIZE,
            "total": 0,
            "list": [],
        }


    def homeContent(self, filter):
        classes = []
        for cid, name, _bid in BANGS:
            classes.append({
                "type_id": cid,
                "type_name": name,
            })
        for cid, name, _cat in ACATS:
            classes.append({
                "type_id": cid,
                "type_name": name,
            })
        classes.append({
            "type_id": "pl-rcm",
            "type_name": "推荐歌单",
        })
        for name, tag_id in PLTAGS:
            classes.append({
                "type_id": "pl-tag-" + tag_id,
                "type_name": name,
            })
        if self._login["uid"]:
            classes.append({
                "type_id": "pl-mine",
                "type_name": "我的歌单",
            })
        return {
            "class": classes,
        }

    def homeVideoContent(self):
        try:
            entries = self._bang_entries(16, 1)
            return {
                "list": [self._song_card(e, "热歌榜") for e in entries],
            }
        except Exception:
            return {
                "list": [],
            }

    def categoryContent(self, tid, pg, filter, extend):
        tid = str(tid or "")
        page = self._to_page(pg)
        try:
            if tid == "pl-rcm":
                return self._page_form(page, self._rcm_cards(page), PAGE_SIZE)
            if tid.startswith("pl-tag-"):
                return self._page_form(page, self._tag_cards(tid[len("pl-tag-"):], page), PAGE_SIZE)
            if tid == "pl-mine":
                if not self._login["uid"]:
                    if page != 1:
                        return self._empty_form(page)
                    hint = {
                        "vod_id": json.dumps({
                            "hint": 1,
                        }, ensure_ascii=False),
                        "vod_name": "还没填登录凭据",
                        "vod_pic": "",
                        "vod_remarks": HINT_CARD,
                        "vod_class": "",
                        "style": {
                            "type": "rect",
                            "ratio": 1,
                        },
                    }
                    return self._page_form(page, [hint], PAGE_SIZE)
                all_cards = self._my_cards(self._login["uid"])
                return self._page_form(page, all_cards[(page - 1) * PAGE_SIZE: page * PAGE_SIZE], PAGE_SIZE, total=len(all_cards))
            for cid, name, bid in BANGS:
                if cid == tid:
                    entries = self._bang_entries(bid, page)
                    return self._page_form(page, [self._song_card(e, name) for e in entries], PAGE_SIZE)
            for cid, name, cat in ACATS:
                if cid == tid:
                    return self._page_form(page, self._artist_cards(cat, page), PAGE_SIZE)
        except Exception:
            return self._empty_form(page)
        return self._empty_form(page)

    def searchContent(self, key, quick, pg="1"):
        keyword = str(key or "").strip()
        page = self._to_page(pg)
        if not keyword:
            return self._empty_form(page)
        try:
            entries = self._search_entries(keyword, page)
            return self._page_form(page, [self._song_card(e, "") for e in entries], PAGE_SIZE)
        except Exception:
            return self._empty_form(page)

    def _pic_fields(self, pic):
        return {
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
        }

    def _detail(self, raw):
        text = str(raw or "").strip()
        ref = {}
        parsed_ref = False
        if text.startswith("{"):
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    ref = parsed
                    parsed_ref = True
            except Exception:
                ref = {}
        if ref.get("hint"):
            vod = {
                "vod_id": raw,
                "vod_name": "还没填登录凭据",
                "vod_content": self._summary([HINT_DETAIL]),
                "vod_play_from": "提示",
                "vod_play_url": "暂无可播放内容$kwnotice",
            }
            vod.update(self._pic_fields(""))
            return vod
        if ref.get("pid"):
            entries, total = self._playlist_entries(ref["pid"])
            poster = ref.get("ppic") or (entries[0]["pic"] if entries else "")
            froms, urls = self._tier_lines(entries, len(entries) >= 2)
            first_titles = "、".join(e["title"] for e in entries[:6])
            elements = [
                ref.get("pname") or "歌单",
                "歌单",
                "片源：" + "$$$".join(froms),
                "编号：" + str(ref["pid"]),
                first_titles,
            ]
            vod = {
                "vod_id": raw,
                "vod_name": ref.get("pname") or "歌单",
                "vod_content": self._summary(elements),
                "vod_play_from": "$$$".join(froms),
                "vod_play_url": "$$$".join(urls),
            }
            if len(entries) < total:
                vod["vod_remarks"] = "已装配前 " + str(len(entries)) + " 首"
            vod.update(self._pic_fields(poster))
            return vod
        if ref.get("aid"):
            entries = self._artist_entries(ref["aid"])
            lines = [("热门歌曲", entries)]
            album_lines = 0
            try:
                albums = self._artist_albums(ref["aid"])
                for al in albums:
                    if album_lines >= ALBUM_LINES:
                        break
                    try:
                        a_entries = self._album_entries(al["albumid"])
                    except Exception:
                        continue
                    if not a_entries:
                        continue
                    lines.append((_ep_name(al["name"] or "专辑"), a_entries))
                    album_lines += 1
            except Exception:
                pass
            froms = []
            urls = []
            for line_name, line_entries in lines:
                froms.append(line_name)
                urls.append("#".join(self._episodes(line_entries, TIERS[0][0], len(line_entries) >= 2)))
            first_titles = "、".join(e["title"] for e in entries[:6])
            elements = [
                ref.get("aname") or "歌手",
                "歌手",
                "片源：" + "$$$".join(froms),
                "编号：" + str(ref["aid"]),
                first_titles,
            ]
            vod = {
                "vod_id": raw,
                "vod_name": ref.get("aname") or "歌手",
                "vod_actor": ref.get("aname") or "",
                "vod_content": self._summary(elements),
                "vod_play_from": "$$$".join(froms),
                "vod_play_url": "$$$".join(urls),
            }
            vod.update(self._pic_fields(ref.get("apic") or ""))
            return vod
        rid = str(ref.get("rid") or "")
        if not rid and not parsed_ref:
            rid = text.replace("MUSIC_", "", 1)
            rid = re.sub(r"^ar", "", rid)
        if not rid.isdigit():
            raise ValueError("缺少歌曲标识")
        title = ref.get("name") or ("歌曲 " + rid)
        artist = ref.get("artist") or ""
        album = ref.get("album") or ""
        dur = _to_int(ref.get("duration"))
        queue = self._queue_for(ref)
        sliced = None
        if queue:
            pos = -1
            idx = ref.get("idx")
            if isinstance(idx, int) and 0 <= idx < len(queue) and str(queue[idx]["ref"].get("rid")) == rid:
                pos = idx
            if pos < 0:
                for i, e in enumerate(queue):
                    if str(e["ref"].get("rid")) == rid:
                        pos = i
                        break
            if pos >= 0:
                sliced = queue[pos:]
        if sliced:
            ep_entries = sliced
        else:
            single_ref = {
                "rid": rid,
                "name": title,
                "artist": artist,
                "album": album,
                "pic": ref.get("pic") or "",
                "duration": dur,
                "fee": ref.get("fee") or 0,
                "vip": ref.get("vip") or 0,
                "q": ref.get("q") or "",
            }
            ep_entries = [{
                "ref": single_ref,
                "title": title,
                "pic": ref.get("pic") or "",
            }]
        queue_form = bool(sliced and len(sliced) >= 2)
        froms, urls = self._tier_lines(ep_entries, queue_form)
        parts = _mark_parts(bool(ref.get("fee")), bool(ref.get("vip")), ref.get("q") or "")
        if artist:
            parts.append(artist)
        if album:
            parts.append("专辑《" + album + "》")
        if dur:
            parts.append("时长 " + str(dur // 60) + ":" + ("0" + str(dur % 60))[-2:])
        remarks = ""
        if ref.get("fee"):
            remarks = "VIP 会员歌曲" if ref.get("vip") else "付费歌曲"
        vod = {
            "vod_id": raw,
            "vod_name": title,
            "vod_actor": artist,
            "vod_remarks": remarks,
            "vod_content": self._summary(parts),
            "vod_play_from": "$$$".join(froms),
            "vod_play_url": "$$$".join(urls),
        }
        vod.update(self._pic_fields(ref.get("pic") or ""))
        return vod

    def detailContent(self, ids):
        if isinstance(ids, str):
            id_list = [ids] if ids else []
        elif isinstance(ids, (list, tuple)):
            id_list = list(ids)
        elif ids:
            id_list = [ids]
        else:
            id_list = []
        if not id_list:
            return {
                "list": [],
            }
        try:
            vods = [self._detail(str(video_id)) for video_id in id_list]
        except Exception as e:
            return {
                "list": [],
                "msg": str(e),
            }
        return {
            "list": vods,
        }

    def _nmobi_url(self, rid, tier):
        url = "https://nmobi.kuwo.cn/mobi.s?" + _qs({
            "f": "web",
            "user": "0",
            "source": "kwplayer_ar_4.4.2.7_B_nuoweida_vh.apk",
            "type": "convert_url_with_sign",
            "rid": rid,
            "bitrate": tier[2],
            "format": tier[3],
        })
        try:
            _code, d = self._get_json(url, {
                "User-Agent": PLAY_UA,
            })
        except Exception:
            return ""
        if isinstance(d, dict) and d.get("code") == 200:
            u = (d.get("data") or {}).get("url")
            if u and str(u) != "None":
                return str(u)
        return ""

    def _anti_url(self, rid):
        path = "/anti.s?type=convert_url&format=mp3&response=url&rid=MUSIC_" + quote(str(rid), safe="")
        for base in ("https://antiserver.kuwo.cn", "http://antiserver.kuwo.cn"):
            try:
                resp = self.net.req(base + path, {
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                    "headers": {
                        "User-Agent": UA,
                    },
                    "timeout": 8000,
                })
                if resp.get("error"):
                    continue
                t = str(resp.get("content") or "").strip()
                if re.match(r"^https?://", t):
                    return re.split(r"\s", t)[0]
            except Exception:
                continue
        return ""

    def _probe_size(self, url):
        try:
            resp = self.net.req(url, {
                "headers": {
                    "User-Agent": UA,
                    "Range": "bytes=0-0",
                },
                "timeout": 8000,
                "buffer": 3,
            })
            if resp.get("error"):
                return 0
            cr = _header_get(resp.get("headers"), "Content-Range")
            m = re.search(r"/(\d+)\s*$", cr)
            if m:
                return int(m.group(1))
            cl = _header_get(resp.get("headers"), "Content-Length")
            n = int(cl) if str(cl).isdigit() else 0
            return n if n > 1 else 0
        except Exception:
            return 0

    def _play_result(self, url, header):
        result = {
            "parse": 0,
            "url": url,
            "header": header,
        }
        if not _suffix_known(url):
            result["format"] = "hls"
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        raw = str(id or "").strip()
        if raw == "kwnotice":
            return {
                "parse": 0,
                "msg": HINT_NOTICE,
            }
        parts = raw.split("@@")
        rid = parts[0].strip() if parts else ""
        if not rid:
            return {
                "parse": 0,
                "msg": "缺少歌曲标识",
            }
        quality = parts[1] if len(parts) > 1 else ""
        dur = _to_int(parts[2]) if len(parts) > 2 else 0
        start = 0
        found = False
        for i, tier in enumerate(TIERS):
            if tier[0] == str(quality):
                start = i
                found = True
                break
        if not found and quality:
            for i, tier in enumerate(TIERS):
                if tier[1] == str(flag):
                    start = i
                    break
        for ti in range(start, len(TIERS)):
            nurl = self._nmobi_url(rid, TIERS[ti])
            if nurl:
                return self._play_result(nurl, {
                    "User-Agent": PLAY_UA,
                    "Referer": "http://www.kuwo.cn/",
                })
        aurl = self._anti_url(rid)
        if aurl:
            total = self._probe_size(aurl)
            if total == SAMPLE_SIZE or (total > 0 and dur > 0 and total < dur * 8000):
                return {
                    "parse": 0,
                    "msg": "该歌曲为付费内容，公开接口仅提供试听，无法完整播放",
                }
            return self._play_result(aurl, {
                "User-Agent": UA,
            })
        try:
            d = self._api("/api/v1/www/music/playUrl", {
                "mid": rid,
                "type": "music",
            })
        except Exception as e:
            return {
                "parse": 0,
                "msg": str(e),
            }
        if d and (d.get("data") or {}).get("url"):
            return self._play_result(d["data"]["url"], {
                "User-Agent": UA,
                "Referer": self.siteUrl + "/",
            })
        return {
            "parse": 0,
            "msg": str((d or {}).get("msg") or (d or {}).get("message") or "酷我未返回播放地址"),
        }

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [
            404,
            "text/plain; charset=utf-8",
            "Not Found",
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
