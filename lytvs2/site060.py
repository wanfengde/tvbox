# 七猫短剧 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import base64
import gzip
import hashlib
import json
import re
import time
import urllib.parse
import zlib
from urllib.parse import urlsplit

from base.spider import Spider as BaseSpider


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    REG_KEY = "d3dGiJc651gSQ8w1"
    TRACK_ID = "ec1280db127955061754851657967"
    PLAY_UA = (
        "Mozilla/5.0 (Linux; Android 12; 22021211RC Build/SP1A.210812.016) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.6099.230 Mobile Safari/537.36"
    )
    PAGE_SIZE = 20
    CHAR_MAP = {
        "+": "P", "/": "X", "0": "M", "1": "U", "2": "l", "3": "E", "4": "r",
        "5": "Y", "6": "W", "7": "b", "8": "d", "9": "J", "A": "9", "B": "s",
        "C": "a", "D": "I", "E": "0", "F": "o", "G": "y", "H": "_", "I": "H",
        "J": "G", "K": "i", "L": "t", "M": "g", "N": "A", "O": "A", "P": "8",
        "Q": "F", "R": "k", "S": "3", "T": "h", "U": "f", "V": "R", "W": "q",
        "X": "C", "Y": "4", "Z": "p", "a": "m", "b": "B", "c": "O", "d": "u",
        "e": "c", "f": "6", "g": "K", "h": "x", "i": "5", "j": "T", "k": "-",
        "l": "2", "m": "z", "n": "S", "o": "Z", "p": "1", "q": "V", "r": "v",
        "s": "j", "t": "Q", "u": "7", "v": "D", "w": "w", "x": "n", "y": "L",
        "z": "e"
    }
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "七猫短剧"
        self.siteUrl = "https://api-store.qmplaylet.com"
        self.readUrl = "https://api-read.qmplaylet.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.ua = self.PLAY_UA
        self.options = {}
        self._headers = None
        self._headers_at = 0.0
        self._home_items = None
        self._classes = []

    def init(self, extend=""):
        text = str(extend or "").strip()
        if text.startswith("http"):
            self.siteUrl = text.rstrip("/")
        try:
            d = self._api_index("0", 1)
            if isinstance(d, dict):
                self._classes = self._build_categories(d.get("tag_categories"))
                self._home_items = self._card_items(d.get("list"), self._card_item)
        except Exception:
            self._classes = []
            self._home_items = None
        return None

    def isVideoFormat(self, url):
        path = urlsplit(str(url or "")).path.lower()
        return path.endswith((".m3u8", ".mpd", ".mp4", ".mkv", ".flv", ".mp3", ".m4a", ".aac"))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        return None

    def _decode_body(self, content, headers):
        raw = content if isinstance(content, (bytes, bytearray)) else str(content or "").encode("utf-8", "ignore")
        raw = bytes(raw)
        enc = ""
        for key, value in (headers or {}).items():
            if str(key).lower() == "content-encoding":
                enc = str(value).lower()
                break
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

    def _md5(self, text):
        return hashlib.md5(text.encode("utf-8")).hexdigest()

    def _sign_params(self, params):
        s = ""
        for k in sorted(params.keys()):
            s += k + "=" + str(params[k])
        return self._md5(s + self.REG_KEY)

    def _app_headers(self, force=False):
        now = time.time()
        if not force and self._headers and (now - self._headers_at) * 1000 < 600000:
            return self._headers
        device = {
            "static_score": "0.8",
            "uuid": "00000000-7fc7-08dc-0000-000000000000",
            "device-id": "20250220125449b9b8cac84c2dd3d035c9052a2572f7dd0122edde3cc42a70",
            "mac": "",
            "sourceuid": "aa7de295aad621a6",
            "refresh-type": "0",
            "model": "22021211RC",
            "wlb-imei": "",
            "client-id": "aa7de295aad621a6",
            "brand": "Redmi",
            "oaid": "",
            "oaid-no-cache": "",
            "sys-ver": "12",
            "trusted-id": "",
            "phone-level": "H",
            "imei": "",
            "wlb-uid": "aa7de295aad621a6",
            "session-id": str(int(now * 1000))
        }
        enc = base64.b64encode(json.dumps(device, separators=(",", ":"), ensure_ascii=True).encode("utf-8")).decode("utf-8")
        qm = "".join(self.CHAR_MAP.get(ch, ch) for ch in enc)
        head_sign = self._md5(
            "AUTHORIZATION=" + "app-version=10001" + "application-id=com.duoduo.read" +
            "channel=unknown" + "is-white=" + "net-env=5" + "platform=android" +
            "qm-params=" + qm + "reg=" + self.REG_KEY)
        self._headers = {
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "net-env": "5",
            "reg": "",
            "channel": "unknown",
            "is-white": "",
            "platform": "android",
            "application-id": "com.duoduo.read",
            "authorization": "",
            "app-version": "10001",
            "user-agent": "webviewversion/0",
            "qm-params": qm,
            "sign": head_sign
        }
        self._headers_at = now
        return self._headers

    def _get_data(self, url, params):
        full = url + "?" + urllib.parse.urlencode(params)
        last = None
        for attempt in range(2):
            headers = dict(self._app_headers(attempt > 0))
            headers["Accept-Encoding"] = "gzip, deflate"
            try:
                resp = self.net.req(full, {"headers": headers, "timeout": 8000, "buffer": 3})
                code = int(resp.get("code") or 0) if isinstance(resp, dict) else 0
                text = self._decode_body(resp.get("content") if isinstance(resp, dict) else "", resp.get("headers") if isinstance(resp, dict) else {})
                if 200 <= code < 300:
                    parsed = json.loads(text)
                    if isinstance(parsed, dict) and parsed.get("data") is not None:
                        return parsed["data"]
                last = ValueError("qimao http %s" % code)
            except Exception as e:
                last = e
        raise last if last else ValueError("qimao no response")


    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _summary_field(self, value):
        text = re.sub(r"\s+", " ", str(value or "")).strip()
        return text.replace("导演", "导·演")

    def _summary_banned(self, text):
        t = str(text or "")
        if "导演" in t:
            return True
        if "已为您解析汇聚" in t:
            return True
        if re.search(r"共\s*\d+\s*(集|部|首|个)", t):
            return True
        if re.search(r"已解析\s*\d+", t):
            return True
        if re.search(r"汇聚\s*\d+\s*个", t):
            return True
        return False

    def _build_content(self, desc, title, cat_name, source_name, vid, related_names):
        lines = self._brand_block()
        body = ""
        if desc:
            kept = []
            for raw_line in str(desc).splitlines():
                clean = re.sub(r"\s+", " ", str(raw_line or "")).strip()
                if clean and not self._summary_banned(clean):
                    kept.append(clean)
            body = self._summary_field(" ".join(kept))
            if self._summary_banned(body):
                body = ""
        if not body:
            parts = []
            title_f = self._summary_field(title)
            if title_f:
                parts.append("标题：" + title_f)
            cat_f = self._summary_field(cat_name)
            if cat_f:
                parts.append("分类：" + cat_f)
            src_f = self._summary_field(source_name)
            if src_f:
                parts.append("片源：" + src_f)
            vid_f = self._summary_field(vid)
            if vid_f:
                parts.append("编号：" + vid_f)
            names = []
            for rn in (related_names or [])[:6]:
                nf = self._summary_field(rn)
                if nf:
                    names.append(nf)
            if names:
                parts.append("相关推荐：" + "、".join(names))
            while parts and self._summary_banned(" · ".join(parts)):
                parts.pop()
            body = " · ".join(parts)
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _detail_result(self, ids):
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
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        return result

    def _api_index(self, tag_id, page):
        p = {"tag_id": str(tag_id), "playlet_privacy": "1", "operation": "1"}
        if page > 1:
            p["next_id"] = str(page)
        p["sign"] = self._sign_params(p)
        return self._get_data(self.siteUrl + "/api/v1/playlet/index", p)

    def _api_search(self, keyword, page):
        p = {"extend": "", "page": str(page), "wd": keyword, "read_preference": "0", "track_id": self.TRACK_ID}
        p["sign"] = self._sign_params(p)
        return self._get_data(self.siteUrl + "/api/v1/playlet/search", p)

    def _api_info(self, did):
        p = {"playlet_id": str(did)}
        p["sign"] = self._sign_params(p)
        return self._get_data(self.readUrl + "/player/api/v1/playlet/info", p)

    def _to_int(self, v, d=0):
        try:
            return int(float(v))
        except Exception:
            return d

    def _strip_tags(self, s):
        text = re.sub(r"<[^>]+>", "", str(s if s is not None else ""))
        return re.sub(r"\s+", " ", text).strip()

    def _status_text(self, b):
        total = self._to_int(b.get("total_episode_num"), 0)
        latest = self._to_int(b.get("latest_watch_index"), 0)
        raw = ""
        if str(b.get("is_over") or "") == "1" and total > 0:
            raw = "全%s集" % total
        elif latest > 0:
            raw = "更新至%s集" % latest
        elif total > 0:
            raw = "共%s集" % total
        elif b.get("hot_value"):
            raw = str(b["hot_value"])
        return format_remarks(self.brandName, raw)

    def _card_item(self, b):
        if not isinstance(b, dict):
            return None
        pid = str(b.get("playlet_id") or b.get("id") or "")
        title = self._strip_tags(b.get("title") or b.get("name") or "")
        if not pid or not title:
            return None
        return {
            "vod_id": pid,
            "vod_name": title,
            "vod_pic": str(b.get("image_link") or b.get("cover") or ""),
            "vod_remarks": self._status_text(b),
            "style": {"type": "rect", "ratio": 0.7}
        }

    def _search_card(self, b):
        if not isinstance(b, dict):
            return None
        pid = str(b.get("id") or b.get("playlet_id") or "")
        title = self._strip_tags(b.get("title") or b.get("name") or "")
        if not pid or not title:
            return None
        raw_status = str(b.get("total_num") or b.get("hot_value") or "")
        return {
            "vod_id": pid,
            "vod_name": title,
            "vod_pic": str(b.get("image_link") or b.get("cover") or ""),
            "vod_remarks": format_remarks(self.brandName, raw_status),
            "style": {"type": "rect", "ratio": 0.7}
        }

    def _card_items(self, lst, mapper):
        out = []
        seen = set()
        for b in (lst if isinstance(lst, list) else []):
            item = mapper(b)
            if not item or item["vod_id"] in seen:
                continue
            seen.add(item["vod_id"])
            out.append(item)
        return out

    def _build_categories(self, tag_categories):
        seen = set()
        cats = []
        for g in (tag_categories if isinstance(tag_categories, list) else []):
            tags = (g or {}).get("tags") if isinstance(g, dict) else None
            for t in (tags if isinstance(tags, list) else []):
                if not isinstance(t, dict):
                    continue
                tid = str(t.get("tag_id")) if t.get("tag_id") is not None else ""
                name = str(t.get("tag_name") or "")
                if not name or tid in seen:
                    continue
                seen.add(tid)
                cats.append({"type_id": tid, "type_name": name})
        return cats

    def homeContent(self, filter):
        classes = self._classes or [{"type_id": "0", "type_name": "推荐"}]
        return {"class": classes}

    def homeVideoContent(self):
        if self._home_items is not None:
            return {"list": self._home_items}
        try:
            d = self._api_index("0", 1)
            if isinstance(d, dict):
                return {"list": self._card_items(d.get("list"), self._card_item)}
        except Exception:
            pass
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        return {"list": []}

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": self.PAGE_SIZE, "total": 0}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        try:
            d = self._api_index(str(tid or "0"), page)
        except Exception:
            return self._empty(page)
        items = self._card_items(d.get("list"), self._card_item) if isinstance(d, dict) else []
        if not items:
            return self._empty(page)
        return {"list": items, "page": page, "pagecount": page + 1, "limit": self.PAGE_SIZE, "total": 0}

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._empty(page)
        try:
            d = self._api_search(keyword, page)
        except Exception:
            return self._empty(page)
        items = self._card_items(d.get("list"), self._search_card) if isinstance(d, dict) else []
        if not items:
            return self._empty(page)
        return {"list": items, "page": page, "pagecount": page + 1, "limit": self.PAGE_SIZE, "total": 0}

    def detailContent(self, ids):
        return self._detail_result(ids)

    def _detail(self, raw_id):
        did = str(raw_id or "")
        if not did:
            raise ValueError("视频 ID 为空")
        d = self._api_info(did)
        if not isinstance(d, dict):
            raise ValueError("详情数据异常")
        raw_list = list(d.get("play_list") or [])
        eps = []
        for e in raw_list:
            if isinstance(e, dict) and (e.get("video_url") or e.get("video_h265_url")):
                eps.append(e)
        eps.sort(key=lambda e: self._to_int(e.get("sort"), 0))
        if not eps:
            raise ValueError("暂无可播放线路")
        parts = []
        for e in eps:
            s = str(e.get("sort"))
            ep_name = ("第%s集" % s).replace("$", " ").replace("#", " ").strip()
            value = json.dumps({"did": did, "ep": s}, separators=(",", ":"))
            parts.append(ep_name + "$" + value)
        total = self._to_int(d.get("total_episode_num"), 0)
        latest = self._to_int(d.get("latest_watch_index"), 0)
        status_parts = []
        if str(d.get("is_over") or "") == "1" and total > 0:
            status_parts.append("全%s集" % total)
        elif latest > 0:
            status_parts.append("更新至%s集" % latest)
        elif total > 0:
            status_parts.append("共%s集" % total)
        if total > 0 and len(eps) < total:
            status_parts.append("可播%s集" % len(eps))
        genres = []
        for t in re.split(r"[,，、/|]", str(d.get("tags") or "")):
            t = t.strip()
            if t:
                genres.append(t)
        title = self._strip_tags(d.get("title") or "") or did
        intro = str(d.get("intro") or "")
        cover = str(d.get("image_link") or "")
        vod = {
            "vod_id": did,
            "vod_name": title,
            "vod_pic": cover,
            "vod_bg": cover,
            "vod_background": cover,
            "vod_banner": cover,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, " · ".join(status_parts)),
            "vod_content": self._build_content(intro, title, "、".join(genres) if genres else "短剧", "🦋 蝴蝶专线", did, []),
            "vod_play_from": "🦋 蝴蝶专线",
            "vod_play_url": "#".join(parts),
            "type_name": "·".join(genres) if genres else "短剧",
            "vod_year": "",
            "vod_area": ""
        }
        return {"list": [vod]}

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        text = str(id or "")
        did = ""
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        ep = ""
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                did = str(parsed.get("did") or "")
                ep = str(parsed.get("ep") or "")
        except Exception:
            pass
        empty = {"parse": 0, "url": ""}
        if not did or not ep:
            return empty
        try:
            d = self._api_info(did)
        except Exception:
            return empty
        play_list = (d or {}).get("play_list") if isinstance(d, dict) else None
        hit = None
        for e in (play_list if isinstance(play_list, list) else []):
            if isinstance(e, dict) and str(e.get("sort")) == ep:
                hit = e
                break
        if not hit:
            return empty
        url = str(hit.get("video_url") or hit.get("video_h265_url") or "")
        if not url:
            return empty
        result = {"parse": 0, "url": url, "header": {"User-Agent": self.PLAY_UA}}
        path = url.split("?", 1)[0].lower()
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
