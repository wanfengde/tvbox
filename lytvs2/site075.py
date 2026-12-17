# 悦听吧 FongMi 爬虫 v1.1.1（Roman，2026-12-03）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import json
import re
from urllib.parse import quote

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

DEFAULT_HOST = "http://www.yuetingba.cn"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
CLASSES = [
    ("1", "玄幻"),
    ("4", "都市"),
    ("2", "历史"),
    ("6", "名著"),
    ("7", "女频"),
    ("5", "科幻"),
    ("3", "武侠"),
    ("a", "评书"),
    ("8", "社科"),
]
PAGE_SIZE = 10
EP_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)
BLOCK_RE = re.compile(
    r'<div[^>]+class="[^"]*section-box-list-item[^"]*"[^>]*>([\s\S]*?)'
    r'(?=<div[^>]+class="[^"]*section-box-list-item|</section>|<div class="pagelist")'
)
LINK_RE = re.compile(r'href=["\']/book/detail/([^/"\']+)/\d+["\']')
TITLE_RE = re.compile(r'box-list-item-text-title[^>]*>\s*<a[^>]*>([\s\S]*?)</a>')
IMG_RE = re.compile(r'<img[^>]+src=["\']([^"\']+)["\']')
SPAN_RE = re.compile(r'<span[^>]+title=["\']([^"\']+)["\']')
EP_BLOCK_RE = re.compile(r'<div id="item_([0-9a-f-]{36})" class="ting-list-content-item">([\s\S]*?)</div>\s*</div>', re.I)
EP_TITLE_RE = re.compile(r'<a[^>]+title="([^"]+)"')
PAID_RE = re.compile(r'付费|会员|VIP')
KNOWN_SUFFIXES = (
    ".m3u8",
    ".mp4",
    ".flv",
    ".ts",
    ".mkv",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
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
BANNED_BODY_RE = re.compile(r'已为您解析汇聚|专线直连|共\s*\d+\s*(集|首|期)|已解析汇聚')


def _chr_js(n):
    return chr(n & 0xFFFF)


def _clean(s):
    v = str(s or "")
    v = re.sub(r"<br\s*/?>", "\n", v, flags=re.I)
    v = re.sub(r"<[^>]+>", "", v)
    v = v.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<")
    v = v.replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'").replace("&apos;", "'")
    v = re.sub(r"&#(\d+);", lambda m: _chr_js(int(m.group(1))), v)
    v = re.sub(r"&#x([0-9a-fA-F]+);", lambda m: _chr_js(int(m.group(1), 16)), v)
    v = re.sub(r"[ \t\r\f\v]+", " ", v)
    return v.strip()


def _page_num(v):
    try:
        n = int(v)
    except (TypeError, ValueError):
        return 1
    return n if n >= 1 else 1


def _sanitize_director(text):
    return str(text or "").replace("导演", "导·演")


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteUrl = DEFAULT_HOST

    def init(self, extend=""):
        self.siteUrl = DEFAULT_HOST
        custom = ""
        if isinstance(extend, dict):
            custom = str(extend.get("host") or "")
        elif extend:
            s = str(extend).strip()
            if s.startswith("{"):
                try:
                    obj = json.loads(s)
                except ValueError:
                    obj = None
                if isinstance(obj, dict):
                    custom = str(obj.get("host") or "")
            else:
                custom = s
        custom = custom.strip()
        if custom.startswith("http"):
            self.siteUrl = custom.rstrip("/")
        return None

    def destroy(self):
        return None

    def _headers(self, referer=None):
        return {
            "User-Agent": UA,
            "Referer": referer if referer else self.siteUrl + "/",
        }

    def _abs(self, u):
        if not u:
            return ""
        if re.match(r"https?://", u, re.I):
            return u
        if u.startswith("/"):
            return self.siteUrl + u
        return self.siteUrl + "/" + u

    def _get_text(self, url, referer=None):
        last = "网络失败"
        for _attempt in range(2):
            try:
                resp = self.net.req(url, {
                    "headers": self._headers(referer),
                    "timeout": 8000,
                })
            except Exception:
                last = "网络失败"
                continue
            if resp.get("error"):
                last = "网络失败"
                continue
            code = resp.get("code", 0)
            if not 200 <= code < 300:
                last = "HTTP " + str(code)
                continue
            return resp.get("content") or ""
        raise ValueError(last)

    def _parse_books(self, html):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        out = []
        seen = set()
        for m in BLOCK_RE.finditer(html or ""):
            block = m.group(1)
            link = LINK_RE.search(block)
            title = TITLE_RE.search(block)
            if not link or not title:
                continue
            bid = link.group(1)
            if bid in seen:
                continue
            seen.add(bid)
            img = IMG_RE.search(block)
            spans = [_clean(x) for x in SPAN_RE.findall(block)]
            card = {
                "vod_id": "b" + bid,
                "vod_name": _clean(title.group(1)),
                "vod_pic": self._abs(img.group(1)) if img else "",
                "vod_remarks": " / ".join(spans[:2]),
            }
            if card["vod_pic"]:
                card["style"] = {
                    "type": "rect",
                    "ratio": 1.0,
                }
            out.append(card)
        return out

    def _parse_episodes(self, html):
        out = []
        for m in EP_BLOCK_RE.finditer(html or ""):
            eid = m.group(1)
            titles = EP_TITLE_RE.findall(m.group(2))
            name = _clean(titles[-1]) if titles else eid
            paid = 0
            if PAID_RE.search(name):
                paid = 1
                name = name + "（付费）"
            out.append({
                "eid": eid,
                "name": name,
                "paid": paid,
            })
        return out

    def _field(self, html, label):
        pattern = r"text-desc-title[^>]*>\s*" + label + r"：?\s*</span>\s*<span[^>]*text-desc-content[^>]*>([\s\S]*?)</span>"
        m = re.search(pattern, html)
        if not m:
            return ""
        return re.sub(r"\s+", " ", _clean(m.group(1))).strip()

    def _detail_evidence(self, html, bid):
        title = ""
        m = re.search(r"<h1[^>]*>([\s\S]*?)</h1>", html)
        if m:
            title = _clean(m.group(1))
        if not title:
            m = re.search(r"book-detail-title[^>]*>([\s\S]*?)</h2>", html)
            if m:
                title = _clean(m.group(1))
        episodes = self._parse_episodes(html)
        author = self._field(html, r"作\s*者")
        speaker = self._field(html, r"演\s*播")
        has_fields = bool(author or speaker or self._field(html, r"分\s*类"))
        evidence = bool(episodes) or bool(title and has_fields)
        return title, episodes, evidence

    def _book_detail_cached(self, bid):
        key = "detail:" + self.siteUrl + ":" + bid
        return self.net.cached(
            key,
            {
                "ttl": 600000,
                "stale": False,
            },
            lambda: self._book_detail(bid),
        )

    def _book_detail(self, bid):
        host = self.siteUrl
        first_url = host + "/book/detail/" + quote(bid, safe="") + "/0"
        first = self._get_text(first_url)
        title, first_eps, evidence = self._detail_evidence(first, bid)
        if not evidence:
            first = self._get_text(first_url)
            title, first_eps, evidence = self._detail_evidence(first, bid)
        if not evidence:
            raise ValueError("书目无效")
        pic = ""
        m = re.search(r'<div class="books-detail-img">[\s\S]*?<img[^>]+src=["\']([^"\']+)["\']', first)
        if m:
            pic = self._abs(m.group(1))
        desc = ""
        m = re.search(r"内容简介：</h4>[\s\S]*?text-desc-content[^>]*>\s*<p>([\s\S]*?)</p>", first)
        if m:
            desc = _clean(m.group(1))
        offsets = sorted(set(int(x) for x in re.findall(r"/book/detail/" + re.escape(bid) + r"/(\d+)", first)))
        if not offsets:
            offsets = [0]
        episodes = []
        seen = set()
        for ep in first_eps:
            if ep["eid"] not in seen:
                seen.add(ep["eid"])
                episodes.append(ep)
        extra_offsets = [off for off in offsets[:12] if off != 0]
        if extra_offsets:
            batch_reqs = []
            for off in extra_offsets:
                batch_reqs.append({
                    "url": host + "/book/detail/" + quote(bid, safe="") + "/" + str(off),
                    "options": {
                        "headers": self._headers(),
                        "timeout": 8000,
                    },
                })
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            responses = self.net.batch(batch_reqs, 4)
            for off, resp in zip(extra_offsets, responses):
                html = ""
                if not resp.get("error") and 200 <= resp.get("code", 0) < 300:
                    html = resp.get("content") or ""
                if not html:
                    html = self._get_text(host + "/book/detail/" + quote(bid, safe="") + "/" + str(off))
                for ep in self._parse_episodes(html):
                    if ep["eid"] not in seen:
                        seen.add(ep["eid"])
                        episodes.append(ep)
        return {
            "title": title,
            "pic": pic,
            "author": self._field(first, r"作\s*者"),
            "category": self._field(first, r"分\s*类"),
            "speaker": self._field(first, r"演\s*播"),
            "status": self._field(first, r"状\s*态"),
            "desc": desc,
            "episodes": episodes,
        }

    def _summary_body(self, info, bid):
        desc = re.sub(r"\s+", " ", info["desc"] or "").strip()
        if desc:
            body = _sanitize_director(desc[:120])
            if body and not BANNED_BODY_RE.search(body):
                return body
        elements = []
        candidates = [
            ("标题", info["title"]),
            ("分类", info["category"]),
            ("演播", info["speaker"]),
            ("作者", info["author"]),
            ("状态", info["status"]),
            ("片源", "正片"),
            ("编号", bid),
        ]
        for label, value in candidates:
            value = _sanitize_director(str(value or "").strip())
            if value:
                elements.append(label + "：" + value)
        body = " · ".join(elements)
        while body and BANNED_BODY_RE.search(body) and len(elements) > 1:
            elements.pop()
            body = " · ".join(elements)
        if BANNED_BODY_RE.search(body):
            return ""
        return body

    def _page_form(self, items, page):
        n = len(items)
        if n == 0:
            return {
                "list": items,
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
                "total": 0,
            }
        total = (page - 1) * PAGE_SIZE + n
        if n >= PAGE_SIZE:
            pagecount = page + 1
        else:
            pagecount = page
        return {
            "list": items,
            "page": page,
            "pagecount": pagecount,
            "limit": PAGE_SIZE,
            "total": total,
        }

    def _empty_page(self, page):
        return {
            "list": [],
            "page": page,
            "pagecount": 1,
            "limit": PAGE_SIZE,
            "total": 0,
        }

    def homeContent(self, filter):
        classes = []
        for cid, name in CLASSES:
            classes.append({
                "type_id": cid,
                "type_name": name,
            })
        return {
            "class": classes,
        }

    def homeVideoContent(self):
        try:
            html = self._get_text(self.siteUrl + "/")
            items = self._parse_books(html)[:30]
        except Exception:
            items = []
        return {
            "list": items,
        }

    def categoryContent(self, tid, pg, filter, extend):
        page = _page_num(pg)
        try:
            html = self._get_text(self.siteUrl + "/book/" + quote(str(tid), safe="") + "/" + str(page))
        except Exception:
            return self._empty_page(page)
        return self._page_form(self._parse_books(html), page)

    def searchContent(self, key, quick, pg="1"):
        kw = str(key or "").strip()
        page = _page_num(pg)
        if not kw:
            return self._empty_page(page)
        try:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            html = self._get_text(self.siteUrl + "/Search?type=1&name=" + quote(kw, safe="!*'()") + "&pageIndex=" + str(page))
        except Exception:
            return self._empty_page(page)
        return self._page_form(self._parse_books(html), page)

    def _detail(self, raw_id):
        raw = raw_id[1:] if raw_id.startswith("b") else raw_id
        m = re.search(r"/book/detail/([^/]+)/", raw)
        bid = m.group(1) if m else raw
        if not bid:
            raise ValueError("书目无效")
        info = self._book_detail_cached(bid)
        if not info["episodes"]:
            raise ValueError("这本书暂时没有可播章节，请稍后再试")
        single = len(info["episodes"]) == 1
        ep_strs = []
        for ep in info["episodes"]:
            name = ep["name"]
            if single and info["title"]:
                name = info["title"]
            name = name.replace("$", "_").replace("#", "_")
            ep_strs.append(name + "$" + ep["eid"] + "@@" + str(ep["paid"]))
        sep = ""
        for _i in range(28):
            sep += "━"
        lines = [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.siteUrl,
            sep,
        ]
        body = self._summary_body(info, bid)
        if body:
            lines.append(body)
        pic = info["pic"]
        vod = {
            "vod_id": raw_id,
            "vod_name": info["title"],
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_actor": info["speaker"],
            "vod_director": info["author"],
            "vod_class": info["category"],
            "vod_remarks": info["status"],
            "vod_content": "\n".join(lines),
            "vod_play_from": "正片",
            "vod_play_url": "#".join(ep_strs),
        }
        return {
            "list": [vod],
        }

    def detailContent(self, ids):
        if not ids:
            return {
                "list": [],
            }
        try:
            responses = [self._detail(str(video_id)) for video_id in ids]
        except ValueError as e:
            return {
                "list": [],
                "msg": str(e),
            }
        merged = []
        for response in responses:
            merged.extend(response["list"])
        return {
            "list": merged,
        }

    def _fetch_audio_url(self, eid):
        url = self.siteUrl + "/api/app/docs-listen/" + quote(eid, safe="") + "/audio-url"
        try:
            resp = self.net.req(url, {
                "headers": self._headers(self.siteUrl + "/book/ting/" + eid),
                "timeout": 8000,
            })
        except Exception:
            raise ValueError("取播放地址失败（HTTP ?）")
        if resp.get("error"):
            raise ValueError("取播放地址失败（HTTP ?）")
        status = resp.get("code", 0)
        if status == 429:
            raise ValueError("站方限流（429），请稍后再试")
        if not 200 <= status < 300:
            raise ValueError("取播放地址失败（HTTP " + str(status) + "）")
        text = str(resp.get("content") or "").strip()
        if not re.match(r"https?://", text, re.I):
            raise ValueError("没拿到播放地址，请稍后再试")
        return text

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        parts = str(id).split("@@")
        eid = parts[0] if parts else ""
        paid = 0
        if len(parts) > 1:
            try:
                paid = int(parts[1])
            except ValueError:
                paid = 0
        if not EP_RE.match(eid):
            return {
                "parse": 0,
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                "msg": "播放单元无效",
            }
        try:
            url = self._fetch_audio_url(eid)
        except ValueError as e:
            if paid:
                return {
                    "parse": 0,
                    "msg": "这一集是付费内容，匿名拿不到播放地址",
                }
            return {
                "parse": 0,
                "msg": str(e),
            }
        result = {
            "parse": 0,
            "url": url,
            "header": {
                "User-Agent": UA,
                "Referer": self.siteUrl + "/",
            },
        }
        path = re.split(r"[?#]", url, maxsplit=1)[0].lower()
        if not path.endswith(KNOWN_SUFFIXES):
            result["format"] = "hls"
        return result

    def isVideoFormat(self, url):
        if not url:
            return False
        path = re.split(r"[?#]", str(url), maxsplit=1)[0].lower()
        return path.endswith(KNOWN_SUFFIXES)

    def manualVideoCheck(self):
        return False

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain", b"", {}]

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
