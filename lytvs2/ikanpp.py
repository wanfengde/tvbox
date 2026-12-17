# iKanPP FongMi 爬虫 v1.0.0（Pax，2026-12-07）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import gzip
import json
import re
import urllib.parse
import zlib
try:
    from lxml import etree
except Exception:
    etree = None

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

DEFAULT_HOST = "https://www.ikanpp.com"
USER_AGENT = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
TIMEOUT_MS = 8000
RETRY_CODES = (429, 500, 502, 503, 504)
ASPECT = 0.67
PAGE_SIZE = 20
BAR28 = chr(0x2501) * 28
BRAND_DIRECTOR = "🦋 蝴蝶影视"
BRAND_ACTOR = "🦋 TG群: @tvshare23"

CLASSES = [
    {"type_id": "movie", "type_name": "电影"},
    {"type_id": "tv", "type_name": "电视剧"},
    {"type_id": "anime", "type_name": "动漫"},
    {"type_id": "variety", "type_name": "综艺"},
    {"type_id": "documentary", "type_name": "纪录片"},
    {"type_id": "short", "type_name": "短剧"},
    {"type_id": "ranking", "type_name": "风云榜"},
]

GENRES = [
    ("全部", ""),
    ("动作", "action"),
    ("冒险", "adventure"),
    ("动画", "animation"),
    ("喜剧", "comedy"),
    ("古装", "costume"),
    ("犯罪", "crime"),
    ("纪录片", "documentary"),
    ("剧情", "drama"),
    ("奇幻", "fantasy"),
    ("爱情", "romance"),
    ("科幻", "scifi"),
    ("短剧", "short"),
    ("悬疑", "thriller"),
    ("综艺", "variety"),
    ("战争", "war"),
    ("武侠", "wuxia"),
]

GENRE_NAMES = {}
for _n, _v in GENRES:
    if _v:
        GENRE_NAMES[_n] = _v
        GENRE_NAMES[_v] = _v

FILTERABLE = ("movie", "tv", "anime", "variety", "documentary", "short")
TYPE_NAMES = {
    "movie": "电影",
    "tv": "电视剧",
    "anime": "动漫",
    "variety": "综艺",
    "documentary": "纪录片",
    "short": "短剧",
    "ranking": "风云榜",
}
CLEAN_TYPES = ("电影", "电视剧", "动漫", "综艺", "纪录片", "短剧", "风云榜")


def _text(value):
    if value is None:
        return ""
    text = str(value)
    text = re.sub(r"<[^>]*>", " ", text)
    text = text.replace("&amp;", "&")
    text = text.replace("&lt;", "<")
    text = text.replace("&gt;", ">")
    text = text.replace("&quot;", '"')
    text = text.replace("&#39;", "'")
    text = text.replace("&nbsp;", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍


def _clean_ep_name(name):
    cleaned = _text(name)
    cleaned = cleaned.replace("$", "").replace("#", "")
    return cleaned.strip()


def _img_mime(head):
    if not head:
        return ""
    if head[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if head[:4] == b"GIF8":
        return "image/gif"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    if head[:4] == b"RIFF" and head[8:12] == b"AVIF":
        return "image/avif"
    return ""


def _opt_list(pairs):
    out = []
    for name, val in pairs:
        out.append({"n": name, "v": val})
    return out


def _dedup_names(names):
    seen = set()
    out = []
    for name in names or []:
        name = _text(name)
        if not name:
            continue
        if name in seen:
            continue
        seen.add(name)
        out.append(name)
    return out


def _year4(value):
    text = str(value or "")
    m = re.search(r"((?:19|20)\d{2})", text)
    if m:
        return m.group(1)
    return ""


class Spider(BaseSpider):
    def __init__(self):
        try:
            super(Spider, self).__init__()
        except Exception:
            pass
        self.host = DEFAULT_HOST
        self.proxy_url = ""

    def init(self, extend=""):
        ext = (extend or "").strip()
        if not ext:
            return
        host = ""
        if ext.startswith("{"):
            try:
                data = json.loads(ext)
                if isinstance(data, dict):
                    host = str(data.get("host") or "").strip()
            except Exception:
                host = ""
        elif ext.startswith("http"):
            host = ext
        if host:
            self.host = host.rstrip("/")
        return

    def isVideoFormat(self, url):
        url = (url or "").lower()
        for suffix in (".m3u8", ".mp4", ".m4v", ".mov", ".mkv", ".avi", ".flv", ".ts", ".webm"):
            if suffix in url:
                return True
        return False

    def _pic(self, url):
        if not url or not str(url).startswith("http"):
            return ""
        return self.proxyUrl({"type": "img", "url": str(url)})

    def _abs(self, url):
        if not url:
            return ""
        url = str(url).strip()
        if url.startswith("http"):
            return url
        if url.startswith("/"):
            return self.host + url
        return url

    def _html_headers(self, referer=""):
        ref = referer or (self.host + "/")
        return {
            "User-Agent": USER_AGENT,
            "Referer": ref,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
        }

    def _api_headers(self, referer=""):
        ref = referer or (self.host + "/")
        return {
            "User-Agent": USER_AGENT,
            "Referer": ref,
            "Accept": "*/*",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-Mode": "cors",
        }

    def _request(self, url, headers, timeout=TIMEOUT_MS, retries=2):
        options = {
            "headers": headers,
            "timeout": timeout,
            "buffer": 3,
        }
        last_err = ""
        for attempt in range(retries + 1):
            try:
                resp = self.net.req(url, options)
            except Exception as e:
                last_err = str(e)
                if attempt < retries:
                    continue
                raise ValueError("fetch failed: %s" % last_err[:80])
            if resp.get("error"):
                last_err = str(resp.get("error"))
                if attempt < retries:
                    continue
                raise ValueError("fetch failed: %s" % last_err[:80])
            code = int(resp.get("code", 0) or 0)
            raw = resp.get("content", b"")
            if isinstance(raw, str):
                raw = raw.encode("utf-8", "ignore")
            if code == 200:
                headers_out = resp.get("headers") or {}
                enc = ""
                if isinstance(headers_out, dict):
                    enc = headers_out.get("Content-Encoding", "") or ""
                    if isinstance(enc, list):
                        enc = enc[0] if enc else ""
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
                return raw
            if code in RETRY_CODES and attempt < retries:
                continue
            raise ValueError("HTTP %d" % code)
        raise ValueError("fetch failed: %s" % last_err[:80])

    def _fetch_html(self, url, referer="", timeout=TIMEOUT_MS):
        raw = self._request(url, self._html_headers(referer), timeout=timeout)
        return raw.decode("utf-8", "ignore")

    def _fetch_json(self, url, referer="", timeout=TIMEOUT_MS):
        raw = self._request(url, self._api_headers(referer), timeout=timeout)
        try:
            data = json.loads(raw.decode("utf-8", "ignore"))
        except Exception:
            raise ValueError("bad json")
        if not isinstance(data, dict):
            raise ValueError("bad json")
        return data

    def _fetch_bytes(self, url, referer="", timeout=TIMEOUT_MS):
        ref = referer or (self.host + "/")
        headers = {
            "User-Agent": USER_AGENT,
            "Referer": ref,
            "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
        }
        return self._request(url, headers, timeout=timeout)

    def _to_page(self, pg):
        try:
            value = int(pg)
        except Exception:
            return 1
        if value < 1:
            return 1
        return value

    def _ext(self, value):
        if not value:
            return {}
        if isinstance(value, dict):
            return value
        try:
            data = json.loads(value)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
        return {}

    def _genre_slug(self, ext):
        g = ext.get("genre") or ext.get("type") or ext.get("类型") or ""
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        g = str(g).strip()
        if not g:
            return ""
        if g in GENRE_NAMES:
            return GENRE_NAMES[g]
        return g

    def _parse_cards(self, html):
        if not html:
            return []
        try:
            tree = etree.HTML(html)
        except Exception:
            return []
        if tree is None:
            return []
        merged = {}
        order = []
        links = tree.xpath('//a[starts-with(@href, "/title/ik") or starts-with(@href, "/short/kp")]')
        for a in links:
            href = a.get("href") or ""
            if not href:
                continue
            path = href.split("#", 1)[0].split("?", 1)[0]
            parts = path.lstrip("/").split("/", 1)
            if len(parts) < 2:
                continue
            vid = parts[1]
            if not vid:
                continue
            key = vid.split("-")[0]
            if not key:
                continue
            if not re.match(r"^(ik|kp)\d+$", key):
                continue
            name = ""
            pic = ""
            year = ""
            remarks = ""
            imgs = a.xpath(".//img")
            if imgs:
                pic = imgs[0].get("src") or ""
            h3s = a.xpath(".//h3")
            if h3s:
                name = _text("".join(h3s[0].itertext()))
            if not name and imgs:
                name = _text(imgs[0].get("alt") or "")
            if not name:
                slug = vid[len(key) + 1:]
                slug = urllib.parse.unquote(slug)
                slug = re.sub(r"-\d{4}$", "", slug)
                name = _text(slug)
            card_text = _text("".join(a.itertext()))
            ym = re.search(r"((?:19|20)\d{2})", card_text)
            if ym:
                year = ym.group(1)
            rm = re.search(r"★\s*([\d.]+)", card_text)
            if rm:
                remarks = "★" + rm.group(1)
            if year:
                remarks = (year + " " + remarks).strip()
            if key not in merged:
                merged[key] = {
                    "vod_id": vid,
                    "vod_name": name,
                    "vod_pic": pic,
                    "vod_remarks": remarks,
                }
                order.append(key)
            else:
                cur = merged[key]
                if pic and not cur["vod_pic"]:
                    cur["vod_pic"] = pic
                if name and (not cur["vod_name"] or len(name) > len(cur["vod_name"])):
                    cur["vod_name"] = name
                if remarks and not cur["vod_remarks"]:
                    cur["vod_remarks"] = remarks
        out = []
        for key in order:
            e = merged[key]
            if not e["vod_name"]:
                continue
            out.append({
                "vod_id": e["vod_id"],
                "vod_name": e["vod_name"],
                "vod_pic": self._pic(self._abs(e["vod_pic"])),
                "vod_remarks": e["vod_remarks"],
                "style": {
                    "type": "rect",
                    "ratio": ASPECT,
                },
            })
        return out

    def _filters(self):
        row = {
            "key": "genre",
            "name": "类型",
            "init": "",
            "value": _opt_list(GENRES),
        }
        filters = {}
        for tid in FILTERABLE:
            filters[tid] = [row]
        return filters

    def homeContent(self, filter):
        result = {
            "class": CLASSES,
        }
        if filter:
            result["filters"] = self._filters()
        return result

    def categoryContent(self, tid, pg, filter, extend):
        page = self._to_page(pg)
        ext = self._ext(extend)
        if not ext:
            ext = self._ext(filter)
        genre = self._genre_slug(ext)
        if genre:
            path = "/genre/" + genre
        else:
            path = "/" + str(tid or "movie")
        html = self._fetch_html(self.host + path)
        items = self._parse_cards(html)
        total = len(items)
        if total == 0:
            return {
                "page": page,
                "pagecount": 1,
                "limit": 20,
                "total": 0,
                "list": [],
            }
        pagecount = (total + PAGE_SIZE - 1) // PAGE_SIZE
        start = (page - 1) * PAGE_SIZE
        end = start + PAGE_SIZE
        page_items = items[start:end]
        return {
            "page": page,
            "pagecount": pagecount,
            "limit": len(page_items) if page_items else 20,
            "total": total,
            "list": page_items,
        }

    def searchContent(self, key, quick, pg="1"):
        page = self._to_page(pg)
        out = []
        if page == 1 and key:
            url = self.host + "/api/suggest?q=" + urllib.parse.quote(str(key)) + "&limit=20"
            data = self._fetch_json(url, referer=self.host + "/")
            items = data.get("items")
            if isinstance(items, list):
                for it in items:
                    if not isinstance(it, dict):
                        continue
                    slug = it.get("canonicalSlug") or it.get("id") or ""
                    if not slug:
                        continue
                    title = _text(it.get("title") or "")
                    if not title:
                        continue
                    rem = str(it.get("year") or "")
                    if it.get("typeLabel"):
                        rem = (rem + " " + str(it.get("typeLabel"))).strip()
                    if it.get("status"):
                        rem = (rem + " " + str(it.get("status"))).strip()
                    out.append({
                        "vod_id": str(slug),
                        "vod_name": title,
                        "vod_pic": self._pic(self._abs(it.get("poster") or "")),
                        "vod_remarks": rem,
                        "style": {
                            "type": "rect",
                            "ratio": ASPECT,
                        },
                    })
        if not out and page == 1 and key:
            html = self._fetch_html(self.host + "/search?q=" + urllib.parse.quote(str(key)))
            out = self._parse_cards(html)
        return {
            "list": out,
            "page": page,
            "pagecount": 1,
            "limit": len(out) if out else 20,
            "total": len(out),
        }

    def _detail_key(self, vid):
        vid = (vid or "").strip()
        return vid.split("-")[0]

    def _detail_path(self, vid):
        vid = (vid or "").strip()
        if vid.startswith("kp"):
            return "/short/" + vid
        return "/title/" + vid

    def _lines_from_preview(self, html):
        lines = []
        if not html:
            return lines
        for m in re.finditer(
            r'\\"sourceId\\":\\"([^"\\]+)\\",\\"sourceName\\":\\"([^"\\]*)\\",\\"adIntro\\":(true|false)(?:,\\"preferred\\":(true|false))?',
            html,
        ):
            sid = m.group(1)
            sname = m.group(2)
            ad = m.group(3) == "true"
            pref = m.group(4) == "true"
            tail = html[m.end():m.end() + 400]
            cm = re.search(r'\\"count\\":(\d+)', tail)
            fm = re.search(r'\\"first\\":\\"([^"\\]*)\\"', tail)
            count = 1
            first = "正片"
            try:
                if cm:
                    count = int(cm.group(1))
            except Exception:
                count = 1
            if fm:
                first = fm.group(1) or "正片"
            lines.append({
                "sourceId": sid,
                "sourceName": sname,
                "adIntro": ad,
                "preferred": pref,
                "count": count,
                "first": first,
            })
        seen = set()
        uniq = []
        for ln in lines:
            if ln["sourceId"] in seen:
                continue
            seen.add(ln["sourceId"])
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            uniq.append(ln)
        return uniq

    def _order_lines(self, lines):
        def rank(ln):
            ad = ln.get("adIntro")
            pref = ln.get("preferred")
            if pref and not ad:
                return 0
            if not ad:
                return 1
            return 2
        return sorted(lines, key=rank)

    def _related(self, tree, is_short):
        related = []
        if tree is None:
            return related
        if is_short:
            links = tree.xpath('//a[starts-with(@href, "/short/kp") and contains(@href, "#play")]')
        else:
            links = tree.xpath('//*[contains(@class, "below-fold-section")]//a[starts-with(@href, "/title/ik")]')
            if not links:
                links = tree.xpath('//a[starts-with(@href, "/title/ik") and .//img]')
        seen = set()
        for a in links:
            href = a.get("href") or ""
            m = re.search(r"/(?:title|short)/((?:ik|kp)\d+)", href)
            if not m:
                continue
            key = m.group(1)
            if key in seen:
                continue
            title = ""
            h3s = a.xpath(".//h3")
            if h3s:
                title = _text("".join(h3s[0].itertext()))
            if not title:
                imgs = a.xpath(".//img")
                if imgs:
                    title = _text(imgs[0].get("alt") or "")
            if not title:
                continue
            seen.add(key)
            related.append({"key": key, "title": title})
        return related

    def _json_ld(self, html):
        if not html:
            return {}
        m = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
        if not m:
            return {}
        try:
            data = json.loads(m.group(1))
        except Exception:
            return {}
        graph = data.get("@graph")
        if not isinstance(graph, list):
            return {}
        for node in graph:
            if not isinstance(node, dict):
                continue
            if node.get("@type") in ("TVSeries", "Movie", "VideoObject"):
                return node
        return {}

    def _build_summary(self, title, category, line_name, vid, related, synopsis):
        lines = []
        lines.append("🦋 蝴蝶影视交流群: @tvshare23")
        lines.append("当前主站: " + self.host)
        lines.append(BAR28)
        if synopsis:
            lines.append(synopsis)
        else:
            lines.append("标题：" + title)
            lines.append("分类：" + category)
            lines.append("片源：" + line_name)
            lines.append("编号：" + vid)
            if related:
                shown = related[:6]
                names = []
                for r in shown:
                    names.append(r["title"])
                if names:
                    lines.append("相关推荐：" + "、".join(names))
        return "\n".join(lines)

    def _detail_one(self, vid):
        key = self._detail_key(vid)
        if not key:
            raise ValueError("未找到该影片")
        detail_url = self.host + self._detail_path(vid)
        try:
            html = self._fetch_html(detail_url)
        except Exception as e:
            msg = str(e)
            if "404" in msg:
                raise ValueError("未找到该影片")
            raise
        if not html:
            raise ValueError("未找到该影片")
        try:
            tree = etree.HTML(html)
        except Exception:
            tree = None
        name = ""
        tm = re.search(r'<meta property="og:title" content="([^"]+)"', html)
        if tm:
            name = _text(tm.group(1))
            name = name.split("|")[0].strip()
            name = re.sub(r"\s*\(?\d{4}\)?\s*在线观看.*$", "", name)
            name = re.sub(r"\s*在线观看.*$", "", name)
            name = re.sub(r"\s*-\s*高清竖屏短剧\s*$", "", name)
            name = re.sub(r"\s*[（(]\d{4}[）)]\s*全\d+集\s*$", "", name)
            name = name.strip()
        if not name:
            tm2 = re.search(r"<title>(.*?)</title>", html, re.S)
            if tm2:
                name = _text(tm2.group(1))
                name = name.split("|")[0].strip()
                name = re.sub(r"\s*在线观看.*$", "", name)
                name = re.sub(r"\s*-\s*高清竖屏短剧\s*$", "", name)
                name = name.strip()
        ld = self._json_ld(html)
        year = _year4(ld.get("datePublished"))
        if not year and tm:
            year = _year4(tm.group(1))
        vtype = ""
        if tm:
            vm = re.search(r"在线观看\s*-\s*([^|]+?)\s*\|", tm.group(1))
            if vm:
                cand = _text(vm.group(1))
                if "短剧" in cand:
                    vtype = "短剧"
                elif cand in CLEAN_TYPES:
                    vtype = cand
        if not vtype and key.startswith("kp"):
            vtype = "短剧"
        area = ""
        am = re.search(r'\\"region\\":\\"([^"\\]+)\\"', html)
        if am:
            area = _text(am.group(1))
        synopsis = ""
        if tree is not None:
            h2s = tree.xpath('//h2[contains(text(), "剧情梗概")]')
            for h2 in h2s:
                ps = h2.xpath("following::p[1]")
                if ps:
                    synopsis = _text("".join(ps[0].itertext()))
                    if synopsis:
                        break
        if not synopsis:
            synopsis = _text(ld.get("description") or "")
        actors = []
        cm = re.search(r'\\"label\\":\\"主演\\",\\"value\\":\\"([^"\\]+)\\"', html)
        if cm:
            raw = cm.group(1).replace(" / ", ",")
            actors = _dedup_names(raw.split(","))
        if not actors:
            am2 = re.search(r"主演\s*[:：]\s*([^<\n]{2,120})", html)
            if am2:
                raw = _text(am2.group(1)).replace(" / ", ",")
                actors = _dedup_names(raw.split(","))
        actor_list = list(actors)
        actor_list.append(BRAND_ACTOR)
        vod_actor = "，".join(actor_list)
        rating = ""
        rm = re.search(r'\\"rating\\":\\"([\d.]+)\\"', html)
        if rm:
            rating = rm.group(1)
        if not rating:
            rm2 = re.search(r"★\s*([\d.]+)", html)
            if rm2:
                rating = rm2.group(1)
        status = ""
        if "完结" in html:
            status = "完结"
        else:
            sm = re.search(r"更新至第?(\d+)集", html)
            if sm:
                status = "更新至" + sm.group(1) + "集"
            else:
                sm2 = re.search(r"全(\d+)集", html)
                if sm2:
                    status = "全" + sm2.group(1) + "集"
        cover = ""
        backdrop = ""
        imgs = ld.get("image")
        if isinstance(imgs, list):
            for u in imgs:
                u = str(u or "")
                if not u:
                    continue
                if "/w1280/" in u:
                    backdrop = u
                elif "/w500/" in u or "/w342/" in u or "/w185/" in u or "/img/src/" in u:
                    cover = u
        elif isinstance(imgs, str) and imgs:
            cover = str(imgs)
            backdrop = str(imgs)
        if not cover:
            pm = re.search(r'<meta property="og:image" content="([^"]+)"', html)
            if pm:
                cover = pm.group(1)
                backdrop = pm.group(1)
        if not backdrop:
            backdrop = cover
        lines_url = self.host + "/api/lines?title=" + urllib.parse.quote(key)
        ldata = None
        try:
            ldata = self._fetch_json(lines_url, referer=detail_url)
        except Exception:
            ldata = None
        if ldata and ldata.get("pending"):
            try:
                ldata2 = self._fetch_json(lines_url + "&wait=1", referer=detail_url)
                if ldata2 and isinstance(ldata2.get("lines"), list):
                    ldata = ldata2
            except Exception:
                pass
        lines = []
        episodes_by_line = {}
        if ldata and isinstance(ldata.get("lines"), list):
            for ln in ldata["lines"]:
                if not isinstance(ln, dict):
                    continue
                eps = []
                for ep in ln.get("episodes") or []:
                    if not isinstance(ep, dict):
                        continue
                    ep_url = ep.get("url") or ""
                    em = re.search(r"[?&]ep=(\d+)", ep_url)
                    epnum = em.group(1) if em else str(len(eps) + 1)
                    eps.append((ep.get("name") or ("第" + epnum + "集"), epnum))
                episodes_by_line[ln.get("sourceId")] = eps
                lines.append({
                    "sourceId": ln.get("sourceId"),
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                    "sourceName": ln.get("sourceName") or ln.get("sourceId"),
                    "adIntro": bool(ln.get("adIntro")),
                    "preferred": bool(ln.get("preferred")),
                    "count": len(eps),
                })
        if not lines:
            lines = self._lines_from_preview(html)
            for ln in lines:
                eps = []
                if ln["count"] <= 1:
                    eps.append((ln["first"], "1"))
                else:
                    for i in range(1, ln["count"] + 1):
                        eps.append(("第" + str(i) + "集", str(i)))
                episodes_by_line[ln["sourceId"]] = eps
        lines = self._order_lines(lines)
        related = self._related(tree, key.startswith("kp"))
        max_eps = 0
        for ln in lines:
            eps = episodes_by_line.get(ln["sourceId"]) or []
            if len(eps) > max_eps:
                max_eps = len(eps)
        single = max_eps <= 1
        play_from = []
        play_url = []
        rel_added = False
        for ln in lines:
            sid = ln["sourceId"]
            sname = ln["sourceName"] or sid
            eps = episodes_by_line.get(sid) or []
            if not eps:
                continue
            play_from.append(sname)
            parts = []
            for ename, epnum in eps:
                ename = _clean_ep_name(ename)
                if not ename:
                    ename = "第" + epnum + "集"
                parts.append(ename + "$" + key + "|" + sid + "|" + epnum)
            if single and not rel_added and related:
                for r in related:
                    rname = _clean_ep_name(r["title"])
                    if not rname:
                        continue
                    parts.append(rname + "$rel:" + r["key"])
                rel_added = True
            play_url.append("#".join(parts))
        if not single and related:
            rel_parts = []
            for r in related:
                rname = _clean_ep_name(r["title"])
                if not rname:
                    continue
                rel_parts.append(rname + "$rel:" + r["key"])
            if rel_parts:
                play_from.append("相关推荐")
                play_url.append("#".join(rel_parts))
        if not play_from:
            raise ValueError("该影片暂无可用线路")
        line_name = play_from[0] if play_from else ""
        rem_parts = []
        if year:
            rem_parts.append(year)
        if status:
            rem_parts.append(status)
        if rating:
            rem_parts.append("★" + rating)
        if rem_parts:
            remarks = "蝴蝶影视 | " + " ".join(rem_parts)
        else:
            remarks = "蝴蝶影视"
        summary = self._build_summary(name or key, vtype, line_name, vid, related, synopsis)
        item = {
            "vod_id": vid,
            "vod_name": name or key,
            "vod_pic": self._pic(self._abs(cover)),
            "vod_bg": self._abs(backdrop),
            "vod_background": self._abs(backdrop),
            "vod_banner": self._abs(backdrop),
            "vod_actor": vod_actor,
            "vod_director": BRAND_DIRECTOR,
            "vod_remarks": remarks,
            "vod_content": summary,
            "type_name": vtype,
            "vod_type": vtype,
            "vod_year": year,
            "vod_area": area,
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url),
        }
        return item

    def detailContent(self, ids):
        if not ids:
            return {
                "list": [],
            }
        items = []
        for vid in ids:
            try:
                item = self._detail_one(str(vid))
            except Exception as e:
                return {
                    "list": [],
                    "msg": str(e)[:120] or "详情加载失败",
                }
            items.append(item)
        return {
            "list": items,
        }

    def _lines_for_play(self, key, referer):
        url = self.host + "/api/lines?title=" + urllib.parse.quote(key)
        data = self._fetch_json(url, referer=referer)
        raw_lines = data.get("lines")
        if not isinstance(raw_lines, list):
            return []
        lines = []
        for ln in raw_lines:
            if not isinstance(ln, dict):
                continue
            sid = ln.get("sourceId")
            if not sid:
                continue
            lines.append({
                "sourceId": sid,
                "preferred": bool(ln.get("preferred")),
                "adIntro": bool(ln.get("adIntro")),
            })
        return self._order_lines(lines)

    def _stream_for(self, key, line, ep, referer):
        url = self.host + "/api/lines?title=" + urllib.parse.quote(key)
        url = url + "&play=1&ws=" + urllib.parse.quote(line)
        url = url + "&wep=" + urllib.parse.quote(str(ep))
        url = url + "&wline=" + urllib.parse.quote(line)
        data = self._fetch_json(url, referer=referer)
        st = data.get("stream") or {}
        if not isinstance(st, dict):
            return ("", "")
        stream_url = str(st.get("url") or "").strip()
        kind = str(st.get("kind") or "").strip()
        if not stream_url.startswith("https://"):
            return ("", "")
        return (stream_url, kind)

    def _resolve_related(self, vid):
        key = self._detail_key(vid)
        if not key:
            return {
                "parse": 0,
                "url": "",
                "msg": "相关视频编号无效",
            }
        referer = self.host + self._detail_path(key + "-x")
        header = {
            "User-Agent": USER_AGENT,
            "Referer": self.host + "/",
        }
        try:
            ordered = self._lines_for_play(key, referer)
        except Exception:
            return {
                "parse": 0,
                "url": "",
                "msg": "相关视频加载失败",
            }
        if not ordered:
            return {
                "parse": 0,
                "url": "",
                "msg": "相关视频暂无可用线路",
            }
        first = ordered[0].get("sourceId") or ""
        if not first:
            return {
                "parse": 0,
                "url": "",
                "msg": "相关视频暂无可用线路",
            }
        try:
            stream_url, kind = self._stream_for(key, first, "1", referer)
        except Exception:
            return {
                "parse": 0,
                "url": "",
                "msg": "相关视频加载失败",
            }
        if not stream_url:
            return {
                "parse": 0,
                "url": "",
                "msg": "相关视频暂无可用线路",
            }
        result = {
            "parse": 0,
            "url": stream_url,
            "header": header,
        }
        if kind == "hls" and ".m3u8" not in stream_url:
            result["format"] = "hls"
        return result

    def playerContent(self, flag, id, vipFlags=None):
        if not isinstance(vipFlags, list):
            vipFlags = []
        value = str(id or "").strip()
        if not value:
            return {
                "parse": 0,
                "url": "",
                "msg": "缺少播放地址",
            }
        if value.startswith("rel:"):
            vid = value[4:].strip()
            if not vid:
                return {
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                    "parse": 0,
                    "url": "",
                    "msg": "相关视频编号无效",
                }
            return self._resolve_related(vid)
        parts = value.split("|")
        if len(parts) < 3:
            return {
                "parse": 0,
                "url": "",
                "msg": "播放地址无效",
            }
        key = parts[0].strip()
        line = parts[1].strip()
        ep = parts[2].strip() or "1"
        if not key or not line:
            return {
                "parse": 0,
                "url": "",
                "msg": "播放地址无效",
            }
        referer = self.host + self._detail_path(key + "-x")
        header = {
            "User-Agent": USER_AGENT,
            "Referer": self.host + "/",
        }
        ordered = []
        try:
            ordered = self._lines_for_play(key, referer)
        except Exception:
            ordered = []
        tries = []
        if line:
            tries.append(line)
        for ln in ordered:
            sid = ln.get("sourceId")
            if sid and sid not in tries:
                tries.append(sid)
                break
        for sid in tries:
            try:
                stream_url, kind = self._stream_for(key, sid, ep, referer)
            except Exception:
                continue
            if not stream_url:
                continue
            result = {
                "parse": 0,
                "url": stream_url,
                "header": header,
            }
            if kind == "hls" and ".m3u8" not in stream_url:
                result["format"] = "hls"
            return result
        return {
            "parse": 0,
            "url": "",
            "msg": "暂无可用线路",
        }

    def liveContent(self, url):
        return ""

    def proxy(self, params):
        if not isinstance(params, dict):
            return [404, "text/plain", b""]
        url = str(params.get("url") or "")
        if not url.startswith("http"):
            return [404, "text/plain", b""]
        try:
            raw = self._fetch_bytes(url, referer=self.host + "/")
        except Exception:
            return [404, "text/plain", b""]
        if len(raw) > 20971520:
            return [413, "text/plain", b""]
        mime = _img_mime(raw[:16])
        if not mime:
            return [404, "text/plain", b""]
        return [200, mime, raw]

    def action(self, action):
        return {}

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
