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
