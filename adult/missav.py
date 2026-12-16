import html as html_lib
import json
import re
import ssl
import time
from urllib.parse import quote, unquote, urljoin
import requests
from base.spider import Spider
from requests.adapters import HTTPAdapter

_CIPHERS = "TLS_AES_128_GCM_SHA256:TLS_CHACHA20_POLY1305_SHA256:TLS_AES_256_GCM_SHA384:ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-ECDSA-AES256-SHA:ECDHE-ECDSA-AES128-SHA:ECDHE-RSA-AES128-SHA:ECDHE-RSA-AES256-SHA:DHE-RSA-AES128-SHA:DHE-RSA-AES256-SHA:AES128-SHA:AES256-SHA"


class _CFAdapter(HTTPAdapter):
    def __init__(self, *args, **kwargs):
        self.ssl_context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
        try:
            self.ssl_context.check_hostname = False
            self.ssl_context.verify_mode = ssl.CERT_NONE
        except Exception:
            pass
        try:
            self.ssl_context.set_ciphers(_CIPHERS)
        except Exception:
            pass
        try:
            self.ssl_context.set_ecdh_curve("prime256v1")
        except Exception:
            pass
        super().__init__(*args, **kwargs)

    def init_poolmanager(self, *args, **kwargs):
        kwargs["ssl_context"] = self.ssl_context
        return super().init_poolmanager(*args, **kwargs)


class Spider(Spider):
    _HOST = None
    _CACHE = {}

    def getName(self):
        return "MissAV"

    def init(self, extend=""):
        self.name = "MissAV"
        self.hosts = ["https://missav.world", "https://missav.ai", "https://missav.ws", "https://missav.live"]
        self.host = type(self)._HOST or self.hosts[0]
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Referer": self.host + "/",
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self.cf_session = requests.Session()
        self.cf_session.headers.update(self.headers)
        try:
            self.cf_session.mount("https://", _CFAdapter())
        except Exception:
            self.cf_session = self.session
        self.classes = [
            {"type_id": "new", "type_name": "最近更新"},
            {"type_id": "release", "type_name": "新作上市"},
            {"type_id": "chinese-subtitle", "type_name": "中文字幕"},
            {"type_id": "uncensored-leak", "type_name": "无码流出"},
            {"type_id": "today-hot", "type_name": "今日热门"},
            {"type_id": "actresses", "type_name": "女优"},
            {"type_id": "genres", "type_name": "类型"},
        ]

    def _get(self, path):
        cached = type(self)._CACHE.get(path)
        if cached and time.time() - cached[0] < 300:
            return cached[1]
        hosts = [self.host] + [h for h in self.hosts if h != self.host]
        for host in hosts:
            for sess in (self.session, self.cf_session):
                try:
                    r = sess.get(host + path, headers=self.headers, timeout=8,
                                 verify=False, proxies=self.session.proxies or None)
                    if r.status_code == 200 and "Just a moment" not in r.text[:600] and len(r.text) > 3000:
                        self.host = host
                        type(self)._HOST = host
                        type(self)._CACHE[path] = (time.time(), r.text)
                        return r.text
                except Exception:
                    pass
                time.sleep(0.5)
        return ""

    def _parse_list(self, page_html):
        items = []
        seen = set()
        card = re.compile(
            r'href="(?:https?://[^"/]+)?(?:/dm\d+)?/cn/([a-z0-9][a-z0-9\-]*)" alt="\1"\s*>\s*<video')
        for m in card.finditer(page_html):
            slug = m.group(1)
            if slug in seen:
                continue
            body = page_html[m.start():m.start() + 2500]
            pic = ""
            pm = re.search(r'data-src="(https://[^"]+cover[^"]*)"', body)
            if pm:
                pic = pm.group(1)
            title = slug.upper()
            am = re.search(r'<img[^>]*alt="([^"]*)"', body, re.S)
            if am and am.group(1).strip():
                title = (slug.upper() + " " + html_lib.unescape(am.group(1)).strip())[:80]
            dur = ""
            dm = re.search(r"(\d+:\d{2}(?::\d{2})?)", body)
            if dm:
                dur = dm.group(1)
            seen.add(slug)
            items.append({"vod_id": slug, "vod_name": title,
                          "vod_pic": pic, "vod_remarks": dur or slug.upper()})
        if items:
            return items
        pattern = re.compile(
            r'<a[^>]+href="(?:https?://[^"/]+)?(?:/dm\d+)?/cn/([a-z0-9][a-z0-9\-]*\d[a-z0-9\-]*)"[^>]*>(.*?)</a>',
            re.S | re.I)
        for slug, inner in pattern.findall(page_html):
            if slug in seen or slug in ("new", "release", "search", "actresses", "genres", "makers"):
                continue
            title = ""
            m = re.search(r'alt="([^"]+)"', inner) or re.search(r'title="([^"]+)"', inner)
            if m:
                title = html_lib.unescape(m.group(1)).strip()
            if not title:
                text = re.sub(r"<[^>]+>", " ", inner)
                title = html_lib.unescape(re.sub(r"\s+", " ", text)).strip()
            pic = ""
            m = re.search(r'data-src="([^"]+)"', inner) or re.search(r'<img[^>]+src="(https?://[^"]+)"', inner)
            if m:
                pic = html_lib.unescape(m.group(1))
            if not pic:
                pic = "https://d.surrit.com/" + slug + "/cover-t.jpg"
            seen.add(slug)
            items.append({"vod_id": slug, "vod_name": title or slug.upper(),
                          "vod_pic": pic, "vod_remarks": slug.upper()})
        return items

    def _pagecount(self, page_html, pg, count):
        pages = [int(x) for x in re.findall(r"[?&]page=(\d+)", page_html)]
        if pages:
            return max(pages)
        return pg + 1 if count >= 30 else pg

    def homeContent(self, filter):
        return {"class": self.classes, "list": [], "filters": {}}

    def homeVideoContent(self):
        return {"list": []}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg) if str(pg).isdigit() else 1
        tid = str(tid)
        if tid.startswith("actress:") or tid.startswith("genre:"):
            kind, name = tid.split(":", 1)
            base = "/cn/actresses/" if kind == "actress" else "/cn/genres/"
            path = base + quote(name) + ("?page=" + str(pg) if pg > 1 else "")
            page_html = self._get(path)
            items = self._parse_list(page_html)
            return {"page": pg, "pagecount": self._pagecount(page_html, pg, len(items)),
                    "limit": len(items) or 30, "total": 0, "list": items}
        if tid in ("actresses", "genres"):
            page_html = self._get("/cn/" + tid)
            items = []
            seen = set()
            kind = "actress" if tid == "actresses" else "genre"
            for name in re.findall(r'href="(?:https?://[^"/]+)?(?:/dm\d+)?/cn/' + tid + r'/([^"/]+)"', page_html):
                name = unquote(name)
                if name not in seen:
                    seen.add(name)
                    items.append({"vod_id": kind + ":" + name, "vod_name": name,
                                  "vod_pic": "", "vod_tag": "folder"})
            return {"page": 1, "pagecount": pg, "limit": len(items) or 30,
                    "total": len(items), "list": items}
        path = "/cn/" + tid + ("?page=" + str(pg) if pg > 1 else "")
        page_html = self._get(path)
        items = self._parse_list(page_html)
        return {"page": pg, "pagecount": self._pagecount(page_html, pg, len(items)),
                "limit": len(items) or 30, "total": 0, "list": items}

    def _extract_m3u8(self, page_html):
        m = re.search(r"'m3u8(.*?)video", page_html, re.S)
        if m:
            parts = m.group(1).split("|")[::-1]
            for i, part in enumerate(parts):
                if part in ("http", "https") and len(parts) >= i + 8:
                    return "%s://%s.%s/%s-%s-%s-%s-%s/playlist.m3u8" % tuple(parts[i:i + 8])
        m = re.search(r"https?://[^\s\"'<>]+\.m3u8(?:\?[^\s\"'<>]*)?", page_html.replace("\\/", "/"))
        if m:
            return html_lib.unescape(m.group(0))
        m = re.search(r"https?:[\\/]+surrit\.com[\\/]+([a-f0-9-]+)[\\/]+", page_html)
        if m:
            return "https://surrit.com/" + m.group(1) + "/playlist.m3u8"
        return ""

    def detailContent(self, ids):
        slug = str(ids[0] if isinstance(ids, list) else ids).strip("/")
        if slug.startswith("http"):
            slug = slug.rstrip("/").split("/")[-1]
        page_html = self._get("/cn/" + slug)
        title = slug.upper()
        m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', page_html)
        if m:
            title = html_lib.unescape(m.group(1)).strip()
        pic = "https://d.surrit.com/" + slug + "/cover-t.jpg"
        m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', page_html)
        if m:
            pic = html_lib.unescape(m.group(1))
        actors = []
        for name in re.findall(r'href="(?:https?://[^"/]+)?(?:/dm\d+)?/cn/actresses/([^"/]+)"', page_html):
            name = unquote(name)
            if name not in actors:
                actors.append(name)
        m3u8 = self._extract_m3u8(page_html)
        vod = {"vod_id": slug, "vod_name": title, "vod_pic": pic,
               "vod_actor": ",".join(actors[:10]), "vod_remarks": slug.upper(),
               "vod_play_from": "MissAV",
               "vod_play_url": "播放$" + m3u8 if m3u8 else ""}
        return {"list": [vod] if m3u8 else []}

    def searchContent(self, key, quick, pg="1"):
        pg = int(pg) if str(pg).isdigit() else 1
        path = "/cn/search/" + quote(str(key)) + ("?page=" + str(pg) if pg > 1 else "")
        page_html = self._get(path)
        items = self._parse_list(page_html)
        return {"page": pg, "pagecount": self._pagecount(page_html, pg, len(items)),
                "limit": len(items) or 30, "total": 0, "list": items}

    def _probe_media(self, url):
        if not str(url).startswith("http"):
            return False
        try:
            r = self.session.get(url, headers={**self.headers, "Range": "bytes=0-4095"},
                                 timeout=12, verify=False, stream=True,
                                 proxies=self.session.proxies or None)
            data = next(r.iter_content(4096), b"")
            return bool(r.ok and b"#EXTM3U" in data)
        except Exception:
            return False

    def playerContent(self, flag, id, vipFlags):
        ok = self._probe_media(id)
        return {"parse": 0 if ok else 1, "url": id, "header": json.dumps(self.headers)}


    def localProxy(self, params):
        return [404, "text/plain", "not found"]

    def isVideoFormat(self, url):
        return any(x in str(url).lower() for x in (".m3u8", ".mp4", ".ts"))
