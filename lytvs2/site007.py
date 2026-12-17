# 独播库 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import json
import gzip
import zlib
import time
import base64
import random
import string
import urllib.parse
from urllib.parse import quote, urlsplit, urlencode

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 48
COUNT_RE = re.compile(r"共\s*\d+\s*(?:集|首|部|个|条|话|片段)")


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    CLASSES = [
        ("1", "电影"), ("2", "连续剧"), ("3", "综艺"), ("4", "动漫")
    ]
    FILTERS = {
        "1": [
            (
                "area",
                "地区",
                [
                    "", "大陆", "香港", "台湾", "韩国", "日本", "欧美", "泰国"
                ]
            ),
            (
                "order",
                "排序",
                [
                    "", "人气", "评分"
                ]
            ),
            (
                "class",
                "剧情",
                [
                    "", "喜剧", "爱情", "动作", "科幻", "悬疑", "惊悚", "恐怖", "战争", "犯罪", "纪录片", "剧情",
                    "歌舞", "家庭", "历史", "奇幻", "冒险", "传记", "动画", "短片"
                ]
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            ),
            (
                "lang",
                "语言",
                [
                    "", "国语", "粤语", "英语", "韩语", "日语", "泰语"
                ]
            ),
            (
                "year",
                "年份",
                [
                    "", "2026", "2025", "2024", "2023", "2022", "2021", "2020", "更早"
                ]
            ),
        ],
        "2": [
            (
                "area",
                "地区",
                [
                    "", "大陆", "香港", "台湾", "韩国", "日本", "新加坡", "泰国"
                ]
            ),
            (
                "order",
                "排序",
                [
                    "", "人气", "评分"
                ]
            ),
            (
                "class",
                "剧情",
                [
                    "", "悬疑", "武侠", "科幻", "都市", "爱情", "古装", "战争", "青春", "偶像", "喜剧", "家庭",
                    "奇幻", "剧情", "乡村", "年代", "警匪", "谍战", "历险", "罪案", "宫廷", "经典", "动作", "惊悚",
                    "历史", "穿越", "同性"
                ]
            ),
            (
                "lang",
                "语言",
                [
                    "", "国语", "粤语", "韩语", "泰语", "日语"
                ]
            ),
            (
                "year",
                "年份",
                [
                    "", "2026", "2025", "2024", "2023", "2022", "2021", "2020", "更早"
                ]
            ),
        ],
        "3": [
            (
                "area",
                "地区",
                [
                    "", "大陆", "香港", "台湾", "韩国", "日本", "欧美"
                ]
            ),
            (
                "order",
                "排序",
                [
                    "", "人气", "评分"
                ]
            ),
            (
                "year",
                "年份",
                [
                    "", "2026", "2025", "2024", "2023", "2022", "2021", "更早"
                ]
            ),
        ],
        "4": [
            (
                "area",
                "地区",
                [
                    "", "大陆", "日本", "欧美", "韩国"
                ]
            ),
            (
                "order",
                "排序",
                [
                    "", "人气", "评分"
                ]
            ),
            (
                "year",
                "年份",
                [
                    "", "2026", "2025", "2024", "2023", "2022", "2021", "更早"
                ]
            ),
        ],
    }

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "独播库"
        self.siteUrl = "https://api.dbokutv.com"
        self.referer = "https://www.dbku.tv/"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶专线"
        self.ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        self.playUa = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
        self.playHeaders = {
            "User-Agent": self.playUa,
            "origin": "https://w.duboku.io",
            "referer": "https://w.duboku.io/",
            "priority": "u=1, i"
        }
        self.posterRatio = 1.78
        self.options = {}

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif extend:
            text = str(extend).strip()
            if text.startswith("http"):
                self.options = {"host": text}
            else:
                try:
                    parsed = json.loads(text)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                    self.options = parsed if isinstance(parsed, dict) else {}
                except Exception:
                    self.options = {}
        host = str(self.options.get("host") or "").strip()
        if host.startswith("http"):
            self.siteUrl = host.rstrip("/")
        return None

    def isVideoFormat(self, url):
        path = urlsplit(str(url or "")).path.lower()
        return path.endswith((".m3u8", ".mpd", ".mp4", ".mkv", ".flv", ".mp3", ".m4a", ".aac"))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        return None

    def _enc(self, value):
        return quote(str(value if value is not None else ""), safe="")

    def _decode_body(self, raw, resp_headers):
        enc = ""
        if isinstance(resp_headers, dict):
            enc = resp_headers.get("Content-Encoding") or resp_headers.get("content-encoding") or ""
        if raw.startswith(b"\x1f\x8b") or enc == "gzip":
            try:
                raw = gzip.decompress(raw)
            except Exception:
                pass
        elif enc == "deflate":
            try:
                raw = zlib.decompress(raw)
            except Exception:
                try:
                    raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                except Exception:
                    pass
        return raw.decode("utf-8", errors="ignore")

    def _fetch(self, url):
        headers = {
            "User-Agent": self.ua,
            "Referer": self.referer,
            "Accept": "application/json",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive"
        }
        last = ""
        for attempt in range(2):
            code = 0
            text = ""
            try:
                resp = self.net.req(url, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3})
            except Exception:
                resp = None
            if resp is not None and not resp.get("error"):
                code = resp.get("code", 0) or 0
                raw = resp.get("content") or b""
                if isinstance(raw, str):
                    raw = raw.encode("utf-8", "ignore")
                text = self._decode_body(raw, resp.get("headers") or {})
                if code != 429 and code < 500:
                    return code, text
                last = text
            if attempt == 0:
                self.net.sleep(500)
        return 0, last

    def _decode(self, value):
        if not isinstance(value, str):
            return ""
        stripped = value.strip("'\"")
        if not stripped:
            return ""
        b64 = ""
        for i in range(0, len(stripped), 10):
            b64 += stripped[i:i + 10][::-1]
        b64 = b64.replace(".", "=")
        b64 += "=" * ((4 - len(b64) % 4) % 4)
        try:
            return base64.b64decode(b64).decode("utf-8")
        except Exception:
            return ""

    def _decode_required(self, value, field):
        result = self._decode(value)
        if not result:
            raise ValueError("decode failed: " + field)
        return result

    def _rand_str(self, length):
        alphabet = string.ascii_letters + string.digits
        return "".join(random.choice(alphabet) for _ in range(length))

    def _sign(self, url):
        number = random.randint(0, 800000000)
        pair = str(number + 100000000) + str(900000000 - number)
        timestamp = str(int(time.time()))
        interleaved = ""
        count = min(len(pair), len(timestamp))
        for i in range(count):
            interleaved += pair[i] + timestamp[i]
        interleaved += pair[count:] + timestamp[count:]
        ssid = base64.b64encode(interleaved.encode("utf-8")).decode("utf-8").replace("=", ".")
        params = {"sign": self._rand_str(60), "token": self._rand_str(38), "ssid": ssid}
        sep = "&" if "?" in url else "?"
        return url + sep + urlencode(params)

    def _request(self, path, query=None):
        url = self._sign(self.siteUrl + path)
        if query:
            url += "&" + urlencode(query)
        code, text = self._fetch(url)
        if code < 200 or code >= 300:
            raise ValueError("HTTP %s" % code)
        data = json.loads(text)
        if not isinstance(data, (dict, list)):
            raise ValueError("bad json")
        return data

    def _clean(self, value):
        text = str(value if value is not None else "")
        text = re.sub(r"<[^>]+>", "", text)
        text = text.replace("&amp;", "&").replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">")
        return re.sub(r"\s+", " ", text).strip()

    def _api_path(self, value):
        if not isinstance(value, str) or not value.startswith("/") or value.startswith("//") or "?" in value or "#" in value:
            raise ValueError("bad resource path")
        return value

    def _parse_names(self, value):
        if isinstance(value, list):
            parts = value
        else:
            parts = re.split(r"[,，/、\s]+", str(value or ""))
        out = []
        seen = set()
        for raw in parts:
            name = self._clean(raw)
            if name and name not in seen:
                seen.add(name)
                out.append(name)
        return out
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

    def _card(self, row):
        if not isinstance(row, dict):
            return None
        raw_id = row.get("DId") if row.get("DId") is not None else row.get("DuId")
        vid = self._decode(raw_id)
        if not vid:
            return None
        title = self._clean(row.get("Name") or "")
        if not title:
            title = "作品 " + vid
        poster = self._decode(row.get("TnId")) or ""
        tag = self._clean(row.get("Tag") or "")
        return {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": poster,
            "vod_remarks": format_remarks(self.brandName, tag),
            "style": {"type": "rect", "ratio": self.posterRatio}
        }

    def _cards(self, rows):
        out = []
        seen = set()
        for row in rows or []:
            card = self._card(row)
            if card and card["vod_id"] not in seen:
                seen.add(card["vod_id"])
                out.append(card)
        return out

    def _total_pages(self, data):
        if not isinstance(data, dict) or not isinstance(data.get("PaginationList"), list):
            return None
        total = None
        for entry in data.get("PaginationList"):
            if not isinstance(entry, dict):
                continue
            candidate = None
            if entry.get("Type") == "StartEnd":
                raw_pid = entry.get("PId") if entry.get("PId") is not None else entry.get("PuId")
                parts = self._decode(raw_pid).split("-")
                if len(parts) > 8:
                    try:
                        candidate = int(parts[8])
                    except Exception:
                        candidate = None
            elif entry.get("Type") == "ShortPage":
                name_parts = self._clean(entry.get("Name") or "").split("/")
                if len(name_parts) > 1:
                    try:
                        candidate = int(name_parts[1])
                    except Exception:
                        candidate = None
            if isinstance(candidate, int) and candidate > 0:
                total = max(total or 0, candidate)
        return total

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def _result(self, data, page):
        cards = self._cards(data.get("VodList") or [])
        total_pages = self._total_pages(data)
        if total_pages is not None and page > total_pages:
            return self._empty(page)
        if not cards:
            return self._empty(page)
        pagecount = total_pages or page
        return {"list": cards, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": 0}

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _filter_rows(self, tid):
        rows = []
        for key, name, values in self.FILTERS.get(str(tid), []):
            rows.append({
                "key": key,
                "name": name,
                "init": "",
                "value": [{"n": "全部" if v == "" else v, "v": v} for v in values]
            })
        return rows

    def homeContent(self, filter):
        classes = [{"type_id": tid, "type_name": name} for tid, name in self.CLASSES]
        result = {"class": classes}
        if filter:
            result["filters"] = {}
            for tid, name in self.CLASSES:
                result["filters"][tid] = self._filter_rows(tid)
        return result

    def _home_data(self):
        data = self._request("/home")
        if not isinstance(data, list):
            raise ValueError("bad home data")
        all_vods = []
        for sec in data:
            if isinstance(sec, dict) and isinstance(sec.get("VodList"), list):
                all_vods.extend(sec["VodList"])
        return all_vods

    def homeVideoContent(self):
        try:
            return {"list": self._cards(self._home_data())}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        tid = str(tid or "1")
        if tid not in self.FILTERS:
            return self._empty(page)
        ext = extend if isinstance(extend, dict) else {}

        def pick(key):
            allowed = None
            for k, n, values in self.FILTERS[tid]:
                if k == key:
                    allowed = values
                    break
            cand = str(ext.get(key) or "")
            if allowed is not None and cand in allowed:
                return cand
            return ""

        area = self._enc(pick("area"))
        order = self._enc(pick("order"))
        cl = self._enc(pick("class"))
        lang = self._enc(pick("lang"))
        year = self._enc(pick("year"))
        page_str = "" if page == 1 else str(page)
        path = "/vodshow/" + tid + "-" + area + "-" + order + "-" + cl + "-" + lang + "----" + page_str + "---" + year
        try:
            data = self._request(path)
        except Exception:
            return self._empty(page)
        if not isinstance(data, dict):
            return self._empty(page)
        return self._result(data, page)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        if page > 1:
            return self._empty(page)
        keyword = self._clean(key or "")
        if not keyword:
            return self._empty(page)
        try:
            data = self._request("/vodsearch", {"wd": keyword})
        except Exception:
            return self._empty(page)
        if not isinstance(data, list):
            return self._empty(page)
        cards = self._cards(data)
        if not cards:
            return self._empty(page)
        return {"list": cards, "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _banned(self, text):
        if "导演" in text or "解析汇聚" in text:
            return True
        return COUNT_RE.search(text) is not None

    def _summary_body(self, desc_raw, title, genres, vid):
        kept = []
        for raw_line in str(desc_raw or "").split("\n"):
            line = self._clean(raw_line)
            if not line:
                continue
            if line in ("暂无剧情简介", "暂无简介，敬请期待", "暂无简介"):
                continue
            if self._banned(line):
                continue
            kept.append(line)
        joined = " ".join(kept)
        joined = re.sub(r"\s+", " ", joined).strip()
        if joined and not self._banned(joined):
            return joined
        parts = ["标题：%s" % title]
        if genres:
            parts.append("分类：%s" % "、".join(genres))
        parts.append("片源：%s" % self.lineName)
        parts.append("编号：%s" % vid)
        cleaned_parts = []
        for part in parts:
            seg = re.sub(r"\s+", " ", part).strip()
            seg = seg.replace("导演", "导·演")
            if not seg:
                continue
            if COUNT_RE.search(seg) or "解析汇聚" in seg or "导演" in seg:
                continue
            cleaned_parts.append(seg)
        return " · ".join(cleaned_parts)

    def _detail(self, video_id):
        try:
            vid = self._api_path(str(video_id or ""))
        except Exception:
            raise ValueError("视频编号无效")
        try:
            data = self._request(vid)
        except ValueError as e:
            if str(e) == "HTTP 404":
                raise ValueError("未找到该视频")
            raise RuntimeError("详情请求失败")
        except Exception:
            raise RuntimeError("详情请求失败")
        if not isinstance(data, dict) or not isinstance(data.get("Playlist"), list):
            raise RuntimeError("详情数据异常")
        episodes = []
        seen = set()
        for entry in data.get("Playlist"):
            if not isinstance(entry, dict):
                continue
            try:
                ep_path = self._api_path(self._decode_required(entry.get("VId"), "episode path"))
            except Exception:
                continue
            if ep_path in seen:
                continue
            seen.add(ep_path)
            ep_name = self._clean(entry.get("EpisodeName") or "") or "播放"
            ep_name = ep_name.replace("$", "").replace("#", "").strip() or "播放"
            episodes.append((ep_name, ep_path))
        title = self._clean(data.get("Name") or "")
        if not title:
            raise RuntimeError("详情数据异常")
        if not episodes:
            raise RuntimeError("该视频暂无可播放线路")
        parts = []
        for ep_name, ep_path in episodes:
            value = json.dumps({"path": ep_path}, separators=(",", ":"))
            parts.append("%s$%s" % (ep_name, value))
        genres = []
        seen_g = set()
        for raw in self._parse_names(data.get("Genre")) + self._parse_names(data.get("Scenario")) + self._parse_names(data.get("Language")):
            if raw not in seen_g:
                seen_g.add(raw)
                genres.append(raw)
        lines = self._brand_block()
        body = self._summary_body(data.get("Description") or "", title, genres, vid)
        if body:
            lines.append(body)
        poster = self._decode(data.get("TnId")) or ""
        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, "正片"),
            "vod_content": "\n".join(lines),
            "vod_play_from": self.lineName,
            "vod_play_url": "#".join(parts)
        }
        if genres:
            vod["type_name"] = "、".join(genres)
        if data.get("ReleaseYear"):
            vod["vod_year"] = str(data.get("ReleaseYear"))
        return {"list": [vod]}
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        try:
            responses = [self._detail(video_id) for video_id in ids]
        except Exception as e:
            return {"list": [], "msg": str(e)}
        merged = []
        for response in responses:
            merged.extend(response.get("list", []))
        result = dict(responses[0])
        result["list"] = merged
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        text = str(id or "").strip()
        ref = {}
        if text.startswith("{"):
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    ref = parsed
            except Exception:
                ref = {}
        ep_path = str(ref.get("path") or "")
        if not ep_path and text and not text.startswith("{"):
            ep_path = text
        try:
            ep_path = self._api_path(ep_path)
            data = self._request(ep_path)
            url = self._decode_required(data.get("HId"), "play url")
        except Exception:
            return {"parse": 0, "url": "", "msg": "播放地址获取失败"}
        if not re.match(r"^https?://[^/\s]+", url, re.I):
            return {"parse": 0, "url": "", "msg": "播放地址获取失败"}
        result = {"parse": 0, "url": url, "header": dict(self.playHeaders)}
        path = urlsplit(url).path.lower()
        if not path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            result["format"] = "hls"
        return result

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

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
