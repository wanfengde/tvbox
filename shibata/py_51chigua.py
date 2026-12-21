# -*- coding: utf-8 -*-
"""51吃瓜TVBox / 影视仓 Python 源。

该品牌没有长期稳定的公开域名，域名经常更换，所以本源做成自适应：
- ext 里填 hosts（当前能打开的域名，可填多个），自动逐个试并记住能用的
- 自动探测 MacCMS 接口（api.php/provide/vod）与普通 HTML 列表两种结构
- 分类齐全：能读到站点分类就用站点分类，读不到用内置关键词分类兜底
- 真浏览器请求头 + 验证页识别换域名 + 5 分钟缓存 + 8 秒短超时

ext 示例：
{"hosts": ["https://当前域名1", "https://当前域名2"], "cookie": ""}
成人站点，仅供成年用户在当地法律允许的范围内使用。
"""

import html
import json
import re
import time
import urllib.parse
import urllib.request

try:
    from base.spider import Spider as _BaseSpider
except Exception:
    class _BaseSpider(object):
        def init(self, extend=""):
            pass


class Spider(_BaseSpider):
    name = "51吃瓜"
    host = ""
    hosts = ["https://51cgf39.com", "https://51cg1.com", "https://chigua.com", "https://cgicg25.com"]
    host = hosts[0]
    header = {
        "User-Agent": (
            "Mozilla/5.0 (Linux; Android 13; Pixel 7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Mobile Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "identity",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "same-origin",
        "Sec-Fetch-User": "?1",
        "sec-ch-ua": '"Chromium";v="120", "Google Chrome";v="120", "Android WebView";v="120"',
        "sec-ch-ua-mobile": "?1",
        "sec-ch-ua-platform": '"Android"',
    }
    _cache = {}
    _cache_ttl = 300
    _api = None  # 探测到的 MacCMS 接口路径

    keyword_categories = ['今日吃瓜', '热门大瓜', '必看大瓜', '网红黑料', '明星爆料', '海外吃瓜', '人人吃瓜', '吃瓜新闻', '成人视频', '探花精选', '网黄合集', 'AI成人短剧', '51原创短剧', '精品动漫', '原创博主', '吃瓜榜单', '瓜友点播', '每日大赛', '伦理道德', '骚男骚女', '领导干部', '软萌甜妹', '竞技吃瓜', '吃瓜看戏', '擦边撩骚', '性爱技巧', '往期活动']

    def getName(self):
        return self.name

    def init(self, extend=""):
        try:
            super().init(extend)
        except Exception:
            pass
        if extend:
            try:
                cfg = json.loads(extend) if isinstance(extend, str) else extend
                if isinstance(cfg, dict):
                    hosts = cfg.get("hosts") or (
                        [cfg["host"]] if cfg.get("host") else None)
                    if hosts:
                        self.hosts = [str(h).rstrip("/") for h in hosts
                                      if str(h).strip()]
                        self.host = self.hosts[0]
                        self.header["Referer"] = self.host + "/"
                    if cfg.get("cookie"):
                        self.header["Cookie"] = str(cfg["cookie"])
            except Exception:
                pass

    # ---------- 请求 ----------
    def _fetch_once(self, url, _depth=0):
        # 用 requests 会话（带超时），不用壳 fetch（无超时会转圈挂起）
        text = None
        try:
            import requests
            sess = getattr(self, "_sess", None)
            if sess is None:
                sess = requests.Session()
                self._sess = sess
            rsp = sess.get(url, headers=self.header, timeout=(4, 8),
                           verify=False)
            rsp.encoding = rsp.apparent_encoding or "utf-8"
            text = rsp.text
        except Exception:
            req = urllib.request.Request(url, headers=self.header)
            with urllib.request.urlopen(req, timeout=8) as resp:
                charset = resp.headers.get_content_charset() or "utf-8"
                raw = resp.read()
                if resp.headers.get("Content-Encoding", "").lower() == "gzip":
                    import gzip as _gzip
                    raw = _gzip.decompress(raw)
                text = raw.decode(charset, "ignore")
        # 国内域名常是 JS 跳转页（加载中...），跟随跳转到真实域名
        if text and _depth < 3 and len(text) < 2000:
            m = re.search(r'href="(https?://[^"]+)"', text)
            if m and ("加载" in text or "location" in text.lower()):
                target = html.unescape(m.group(1))
                parsed = urllib.parse.urlparse(target)
                self.host = parsed.scheme + "://" + parsed.netloc
                if self.host not in self.hosts:
                    self.hosts.insert(0, self.host)
                self.header["Referer"] = self.host + "/"
                return self._fetch_once(target, _depth + 1)
        return text

    # ---------- 自动发现新域名 ----------
    slug_categories = [('wpcz', '今日吃瓜'), ('rdsj', '热门大瓜'), ('bkdg', '必看大瓜'), ('whhl', '网红黑料'), ('whmx', '明星爆料'), ('hwcg', '海外吃瓜'), ('rrcg', '人人吃瓜'), ('cgxw', '吃瓜新闻'), ('ysyl', '成人视频'), ('thjx', '探花精选'), ('whhj', '网黄合集'), ('cbdj', 'AI成人短剧'), ('51djc', '51原创短剧'), ('jpdm', '精品动漫'), ('yczq', '原创博主'), ('mrdg', '吃瓜榜单'), ('qghj', '瓜友点播'), ('mrds', '每日大赛'), ('lldd', '伦理道德'), ('snsn', '骚男骚女'), ('ldcg', '领导干部'), ('jpll', '软萌甜妹'), ('sjb', '竞技吃瓜'), ('qubk', '吃瓜看戏'), ('dcbq', '擦边撩骚'), ('zzs', '性爱技巧'), ('51hd', '往期活动')]
    _discover_urls = ['https://chigua.com/', 'https://cgicg25.com/', 'https://51cg1.com/', 'https://html.duckduckgo.com/html/?q=51%E5%90%83%E7%93%9C+%E6%9C%80%E6%96%B0%E5%9C%B0%E5%9D%80']
    _discover_pattern = '(?:51cg[a-z0-9]*|cgicg\\d+|chigua)\\.com'
    _discover_keywords = ['51吃瓜', '吃瓜']
    _last_discover = 0

    def _discover_hosts(self):
        """现有域名全挂时自动找新域名：抓永久域名/公告页/搜索结果，
        提取候选域名，逐个打开首页验证像本站才采用，并记住。
        每小时最多自动找一次，避免反复重试拖慢加载。"""
        now = time.time()
        if now - getattr(self, "_last_discover", 0) < 3600:
            return []
        self._last_discover = now
        known = set()
        for h in list(self.hosts) + [self.host]:
            if h:
                known.add(urllib.parse.urlparse(h).netloc.lower())
        found = []
        for url in self._discover_urls:
            try:
                page = self._fetch_once(url)
            except Exception:
                continue
            for domain in re.findall(self._discover_pattern, page or "", re.I):
                domain = domain.lower().strip(".")
                if domain in known or domain in found:
                    continue
                found.append(domain)
            if found:
                break
        adopted = []
        for domain in found[:8]:
            for scheme in ("https://", "http://"):
                candidate = scheme + domain
                try:
                    page = self._fetch_once(candidate + "/")
                except Exception:
                    continue
                low = (page or "").lower()
                if page and len(page) > 500 and any(
                        k.lower() in low for k in self._discover_keywords):
                    adopted.append(candidate)
                    break
            if len(adopted) >= 3:
                break
        if adopted:
            self.hosts = adopted + [h for h in self.hosts
                                    if h not in adopted]
            self.host = adopted[0]
            self.header["Referer"] = self.host + "/"
            self._cache.clear()
        return adopted

    def _fetch(self, path, _retry=True):
        cached = self._cache.get(path)
        if cached and time.time() - cached[0] < self._cache_ttl:
            return cached[1]
        candidates = []
        for h in [self.host] + list(self.hosts):
            if h and h not in candidates:
                candidates.append(h)
        last_err = None
        for host in candidates:
            try:
                text = self._fetch_once(host + path)
            except Exception as e:
                last_err = e
                continue
            low = text.lower() if text else ""
            if any(k in low for k in ("just a moment", "cf-challenge",
                                      "attention required",
                                      "verify you are human")):
                last_err = IOError("browser verification page from " + host)
                continue
            looks_like_site = bool(text) and (
                text.lstrip().startswith("{")
                or any(k in text for k in self._discover_keywords)
                or "archives/" in text or "detail" in low)
            if text and len(text) > 200 and looks_like_site:
                if host != self.host:
                    self.host = host
                    self.header["Referer"] = host + "/"
                self._cache[path] = (time.time(), text)
                return text
            last_err = IOError("unexpected page from " + host)
        if _retry and self._discover_hosts():
            return self._fetch(path, _retry=False)
        raise last_err or IOError("no host configured")

    def _abs(self, url):
        if not url:
            return ""
        url = html.unescape(str(url).strip())
        if url.startswith("//"):
            return "https:" + url
        return urllib.parse.urljoin((self.host or "") + "/", url)

    # ---------- MacCMS 接口探测 ----------
    def _probe_api(self):
        if self._api is not None:
            return self._api
        for api in ("/api.php/provide/vod/", "/api.php/provide/vod",
                    "/index.php/api.php/provide/vod/"):
            try:
                data = json.loads(self._fetch(api + "?ac=list"))
                if isinstance(data, dict) and ("list" in data
                                               or "class" in data):
                    self._api = api
                    return api
            except Exception:
                continue
        self._api = ""
        return ""

    def _api_get(self, params):
        api = self._probe_api()
        if not api:
            return None
        try:
            return json.loads(self._fetch(
                api + "?" + urllib.parse.urlencode(params)))
        except Exception:
            return None

    # ---------- 列表解析（JSON 与 HTML 双路） ----------
    def _videos_from_json(self, data):
        videos = []
        for item in (data or {}).get("list") or []:
            if not isinstance(item, dict):
                continue
            videos.append({
                "vod_id": str(item.get("vod_id", "")),
                "vod_name": str(item.get("vod_name", "")),
                "vod_pic": self._abs(item.get("vod_pic", "")),
                "vod_remarks": str(item.get("vod_remarks")
                                   or item.get("vod_duration") or ""),
            })
        return [v for v in videos if v["vod_id"] and v["vod_name"]]

    def _videos_from_html(self, page_html):
        videos, seen = [], set()
        for m in re.finditer(
                r'href="/archives/(\d+)/"\s*>\s*<div class="post-card" id="post-card-\1"[\s\S]*?[xz]-bg-loader-url="([^"]+)"'
                r'[\s\S]*?post-card-title"[^>]*>([^<]+)<', page_html or ""):
            vid, pic, title = m.group(1), html.unescape(m.group(2)), html.unescape(m.group(3)).strip()
            if vid in seen or not title:
                continue
            seen.add(vid)
            videos.append({"vod_id": "/archives/%s/" % vid, "vod_name": title,
                           "vod_pic": self._abs(pic), "vod_remarks": ""})
        if videos:
            return videos
        return self._videos_from_html_generic(page_html)

    def _videos_from_html_generic(self, page_html):
        videos, seen = [], set()
        for m in re.finditer(
                r'href="([^"]*(?:archives|detail|video|play|vod)/[^"]*)"', page_html or ""):
            href = html.unescape(m.group(1))
            if href in seen or href.startswith(("javascript:", "#")):
                continue
            block = page_html[m.start():m.start() + 1800]
            tm = re.search(r'title="([^"]{2,})"', block) or re.search(
                r'alt="([^"]{2,})"', block) or re.search(
                r'>([^<>]{4,80})</a>', block)
            pm = re.search(r'<img[^>]+(?:data-src|data-original|src)="([^"]+)"',
                           block)
            if not tm or not pm:
                continue
            seen.add(href)
            dm = re.search(r'(\d{1,2}:\d{2}(?::\d{2})?)', block)
            videos.append({
                "vod_id": href,
                "vod_name": html.unescape(tm.group(1)).strip(),
                "vod_pic": self._abs(pm.group(1)),
                "vod_remarks": dm.group(1) if dm else "",
            })
            if len(videos) >= 60:
                break
        return videos

    def _list_result(self, videos, pg):
        return {
            "list": videos,
            "page": pg,
            "pagecount": 9999 if videos else pg,
            "limit": len(videos) or 30,
            "total": 999999 if videos else 0,
        }

    def _search_videos(self, key, pg):
        data = self._api_get({"ac": "videolist", "wd": key, "pg": pg})
        videos = self._videos_from_json(data)
        if videos:
            return videos
        for path in ("/?s=%s&paged=%d" % (urllib.parse.quote_plus(key), pg),
                     "/page/%d/?s=%s" % (pg, urllib.parse.quote_plus(key)),
                     "/search/%s/%d" % (urllib.parse.quote(key), pg)):
            try:
                videos = self._videos_from_html(self._fetch(path))
            except Exception:
                videos = []
            if videos:
                return videos
        return []

    # ---------- TVBox 接口 ----------
    def homeContent(self, *args):
        return {"class": [{"type_name": n, "type_id": t}
                          for t, n in self.slug_categories],
                "filters": {}, "list": []}

    def homeVideoContent(self, *args):
        try:
            return {"list": self._videos_from_html(
                self._fetch("/category/wpcz/"))}
        except Exception:
            return {"list": []}

    def categoryContent(self, *args):
        tid = str(args[0]) if args else "wpcz"
        try:
            pg = max(int(args[1]), 1) if len(args) > 1 else 1
        except Exception:
            pg = 1
        path = "/category/%s/" % tid if pg == 1 else "/category/%s/%d/" % (tid, pg)
        try:
            videos = self._videos_from_html(self._fetch(path))
        except Exception:
            videos = []
        return self._list_result(videos, pg)

    def searchContent(self, *args):
        key = str(args[0]) if args else ""
        pg = 1
        if len(args) >= 3:
            pg = args[2]
        try:
            pg = max(int(pg), 1)
        except Exception:
            pg = 1
        try:
            videos = self._videos_from_html(self._fetch(
                "/search/%s/%d/" % (urllib.parse.quote(key), pg)))
        except Exception:
            videos = []
        return self._list_result(videos, pg)

    def detailContent(self, *args):
        ids = args[0] if args else []
        if isinstance(ids, str):
            ids = [ids]
        vod_id = str(ids[0]) if ids else ""
        # MacCMS 详情
        if vod_id.isdigit():
            data = self._api_get({"ac": "videolist", "ids": vod_id})
            items = (data or {}).get("list") or []
            if items:
                item = items[0]
                return {"list": [{
                    "vod_id": vod_id,
                    "vod_name": str(item.get("vod_name", vod_id)),
                    "vod_pic": self._abs(item.get("vod_pic", "")),
                    "vod_remarks": str(item.get("vod_remarks", "")),
                    "vod_content": re.sub(
                        r"<[^>]+>", "", str(item.get("vod_content", ""))),
                    "vod_play_from": str(item.get("vod_play_from", "51吃瓜")),
                    "vod_play_url": str(item.get("vod_play_url", "")),
                }]}
        # HTML 详情：抓 m3u8/mp4 直链
        path = vod_id if vod_id.startswith("/") else "/" + vod_id.lstrip("/")
        if vod_id.startswith("http"):
            parsed = urllib.parse.urlparse(vod_id)
            path = parsed.path + ("?" + parsed.query if parsed.query else "")
        try:
            page = self._fetch(path)
        except Exception:
            page = ""

        def pick(patterns):
            for pat in patterns:
                mm = re.search(pat, page, re.S)
                if mm:
                    return html.unescape(mm.group(1)).strip()
            return ""

        title = pick([
            r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"',
            r"<title>([^<]+)</title>",
        ]) or vod_id
        title = re.sub(r"\s*[-|].*$", "", title).strip() or vod_id
        pic = self._abs(pick([
            r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"',
            r'<video[^>]+poster="([^"]+)"',
        ]))
        urls = []
        for src in re.findall(
                r'https?://[^\s"\'<>\\]+\.(?:m3u8|mp4)(?:\?[^\s"\'<>\\]*)?',
                page.replace("\\/", "/")):
            u = html.unescape(src)
            if u not in urls:
                urls.append(u)
        urls.sort(key=lambda u: 0 if ".m3u8" in u else 1)
        episodes = "#".join(
            "%s$%s" % ("HLS" if ".m3u8" in u else "MP4", u)
            for u in urls[:4]) or ("播放$" + self._abs(path))
        return {"list": [{
            "vod_id": vod_id,
            "vod_name": title,
            "vod_pic": pic,
            "vod_remarks": "",
            "vod_content": title,
            "vod_play_from": "51吃瓜",
            "vod_play_url": episodes,
        }]}

    def playerContent(self, *args):
        play_id = str(args[1]) if len(args) > 1 else ""
        return {"parse": 0, "jx": 0, "url": play_id,
                "header": dict(self.header)}

    def getDependence(self):
        return ""

    def localProxy(self, *args):
        return [404, "text/plain", ""]

    def isVideoFormat(self, url):
        return bool(re.search(r"\.(m3u8|mp4)(\?|$)", str(url), re.I))

    def manualVideoCheck(self):
        return False

    def action(self, *args):
        return ""

    def destroy(self):
        pass
