# -*- coding: utf-8 -*-
"""91porn TVBox / 影视仓 Python 源。

按用户规矩做：真浏览器请求头 + 验证页识别换域名、分类齐全、
页面缓存 + 记住可用域名 + 短超时，加载尽量快。

ext 可传 JSON：
{"hosts": ["https://你的镜像域名", "https://91porn.com"], "cookie": "..."}
站点为成人站点，仅供成年用户在当地法律允许的范围内使用。
游客每天有观看次数上限，源里不做绕过；带自己账号的 cookie 可提高上限。
"""

import html
import json
import re
import time
import urllib.parse
import urllib.request

import sys
sys.path.append('..')
try:
    from base.spider import Spider as _BaseSpider
except Exception:
    class _BaseSpider(object):
        def init(self, extend=""):
            pass


_AD_RE = re.compile(r'(广告|推广|棋牌|博彩|赌场|彩票|开户|注册送|下载APP|下载app|官方网址|最新地址|防走失|点击进入|福利群|加微信|加QQ|telegram|电报群)', re.I)


class Spider(_BaseSpider):
    name = "91porn"
    host = "https://91porn.com"
    hosts = ["https://91porn.com", "https://www.91porn.com"]
    header = {
        "User-Agent": (
            "Mozilla/5.0 (Linux; Android 13; Pixel 7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Mobile Safari/537.36"
        ),
        "Referer": "https://91porn.com/",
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
        "Cookie": "language=cn_CN; over18=1",
    }
    _cache = {}
    _cache_ttl = 300

    # v.php?category= 的全部常用分类
    categories = [
        ("主页", "index"),
        ("91原创", "ori"),
        ("当前最热", "hot"),
        ("本月最热", "top"),
        ("上月最热", "top_m1"),
        ("最近加精", "rf"),
        ("本月收藏", "tf"),
        ("收藏最多", "mf"),
        ("本月讨论", "md"),
        ("高清", "hd"),
        ("非付费", "nonpaid"),
        ("10分钟以上", "long"),
        ("20分钟以上", "longer"),
    ]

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
                        [cfg["host"]] if cfg.get("host") else None
                    )
                    if hosts:
                        self.hosts = [
                            str(h).rstrip("/") for h in hosts if str(h).strip()
                        ]
                        self.host = self.hosts[0]
                        self.header["Referer"] = self.host + "/"
                    if cfg.get("cookie"):
                        base = self.header.get("Cookie", "")
                        self.header["Cookie"] = (
                            base + "; " + str(cfg["cookie"]) if base
                            else str(cfg["cookie"])
                        )
            except Exception:
                pass

    # ---------- 请求：多域名切换 + 缓存 + 验证页识别 ----------
    def _fetch_once(self, url, _depth=0):
        # 用 requests 会话（带超时），不用壳 fetch（无超时会转圈挂起）
        text = None
        try:
            import requests
            sess = getattr(self, "_sess", None)
            if sess is None:
                sess = requests.Session()
                self._sess = sess
            rsp = sess.get(url, headers=self.header, timeout=(3, 6),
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
    _discover_urls = ['https://91porn.com/', 'https://html.duckduckgo.com/html/?q=91porn+%E6%9C%80%E6%96%B0%E5%9C%B0%E5%9D%80']
    _discover_pattern = '(?:www\\.)?91porn[a-z0-9]*\\.(?:com|net|org|cc|me)'
    _discover_keywords = ['91porn', '91原创']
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
            if h not in candidates:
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
            if text and ("viewkey" in low or "91porn" in low
                         or "strencode" in low):
                if host != self.host:
                    self.host = host
                    self.header["Referer"] = host + "/"
                self._cache[path] = (time.time(), text)
                return text
            last_err = IOError("unexpected page from " + host)
        if _retry and self._discover_hosts():
            return self._fetch(path, _retry=False)
        raise last_err or IOError("all hosts failed")

    def _abs(self, url):
        if not url:
            return ""
        url = html.unescape(url.strip())
        if url.startswith("//"):
            return "https:" + url
        return urllib.parse.urljoin(self.host + "/", url)

    # ---------- 列表解析 ----------
    def _parse_list(self, page_html):
        videos, seen = [], set()
        # 以每个 viewkey 链接为锚，向后取一小段找标题/封面/时长
        for m in re.finditer(
                r'href="[^"]*view_video\.php\?[^"]*viewkey=([0-9a-zA-Z]+)[^"]*"',
                page_html or ""):
            viewkey = m.group(1)
            if viewkey in seen:
                continue
            block = page_html[m.start():m.start() + 2500]
            title = ""
            tm = re.search(r'title="([^"]{2,})"', block) or re.search(
                r'class="video-title[^"]*"[^>]*>([^<]+)<', block) or re.search(
                r'>([^<>]{4,80})</a>', block)
            if tm:
                title = html.unescape(tm.group(1)).strip()
            pic = ""
            pm = re.search(r'<img[^>]+(?:data-src|src)="([^"]+)"', block)
            if pm:
                pic = self._abs(pm.group(1))
            remarks = ""
            dm = re.search(r'(\d{1,2}:\d{2}(?::\d{2})?)', block)
            if dm:
                remarks = dm.group(1)
            if not title and not pic:
                continue
            seen.add(viewkey)
            videos.append({
                "vod_id": viewkey,
                "vod_name": title or viewkey,
                "vod_pic": pic,
                "vod_remarks": remarks,
            })
        return [v for v in videos if not _AD_RE.search(v.get('vod_name',''))]

    def _list_result(self, path, pg):
        try:
            videos = self._parse_list(self._fetch(path))
        except Exception:
            videos = []
        return {
            "list": videos,
            "page": pg,
            "pagecount": 9999 if videos else pg,
            "limit": len(videos) or 30,
            "total": 999999 if videos else 0,
        }

    def _category_path(self, tid, pg):
        if tid == "index":
            return "/index.php"
        if tid == "top_m1":
            return "/v.php?category=top&m=-1&viewtype=basic&page=%d" % pg
        return "/v.php?category=%s&viewtype=basic&page=%d" % (tid, pg)

    # ---------- TVBox 接口 ----------
    def _homeContent_impl(self, filter=False):
        result = {
            "class": [{"type_name": n, "type_id": t}
                      for n, t in self.categories],
            "filters": {},
        }
        result["list"] = []
        return result

    def _homeVideoContent_impl(self):
        try:
            return {"list": self._parse_list(self._fetch("/index.php"))}
        except Exception:
            return {"list": []}

    def _categoryContent_impl(self, tid, pg, filter, extend):
        args = (tid, pg, filter, extend)
        tid = str(args[0]) if args else "ori"
        try:
            pg = max(int(args[1]), 1) if len(args) > 1 else 1
        except Exception:
            pg = 1
        return self._list_result(self._category_path(tid, pg), pg)

    def _searchContent_impl(self, key, quick, pg='1'):
        args = (key, quick, pg)
        key = str(args[0]) if args else ""
        pg = 1
        if len(args) >= 3:
            pg = args[2]
        elif len(args) == 2 and str(args[1]).isdigit():
            pg = args[1]
        try:
            pg = max(int(pg), 1)
        except Exception:
            pg = 1
        path = ("/search_result.php?search_id=%s"
                "&search_type=search_videos&page=%d"
                % (urllib.parse.quote_plus(key), pg))
        return self._list_result(path, pg)

    def _detailContent_impl(self, ids):
        args = (ids,)
        ids = args[0] if args else []
        if isinstance(ids, str):
            ids = [ids]
        viewkey = str(ids[0]) if ids else ""
        m = re.search(r"viewkey=([0-9a-zA-Z]+)", viewkey)
        if m:
            viewkey = m.group(1)
        path = "/view_video.php?viewkey=%s" % viewkey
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
        ])
        title = re.sub(r"\s*[-|].*$", "", title).strip() or viewkey
        pic = self._abs(pick([
            r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"',
            r'<video[^>]+poster="([^"]+)"',
        ]))
        duration = pick([r"时长:\s*</span>\s*(\d+:\d+)",
                         r"时长[：:]\s*(\d+:\d+)"])
        limited = "每天只可观看" in page or "Daily limit" in page

        play_urls = []
        # 1) strencode2 混淆的播放器代码，解码后取 src
        sm = re.search(
            r'document\.write\(\s*strencode2\s*\(\s*'
            r'((?:"[^"]+")|(?:\'[^\']+\'))', page)
        if sm:
            decoded = urllib.parse.unquote(sm.group(1).strip("\"'"))
            for src in re.findall(r'src=["\']([^"\']+)["\']', decoded):
                play_urls.append(self._abs(src))
        # 2) 直链兜底：source/video 标签与 m3u8/mp4 地址
        for src in re.findall(
                r'<(?:source|video)[^>]+src=["\']([^"\']+)["\']', page):
            play_urls.append(self._abs(src))
        for src in re.findall(
                r'https?://[^\s"\'<>]+\.(?:m3u8|mp4)(?:\?[^\s"\'<>]*)?',
                page):
            play_urls.append(html.unescape(src))
        # 去重并把 m3u8 排前面
        uniq = []
        for u in play_urls:
            if u and u not in uniq:
                uniq.append(u)
        uniq.sort(key=lambda u: 0 if ".m3u8" in u else 1)

        if uniq:
            episodes = "#".join(
                "%s$%s" % ("HLS" if ".m3u8" in u else "MP4", u)
                for u in uniq[:4])
            play_from = "91porn"
        else:
            episodes = "播放$%s%s" % (self.host, path)
            play_from = "91porn"
            if limited:
                title += "（游客今日次数已用完，带 cookie 或明天再看）"

        return {"list": [{
            "vod_id": viewkey,
            "vod_name": title,
            "vod_pic": pic,
            "vod_remarks": duration,
            "vod_content": title,
            "vod_play_from": play_from,
            "vod_play_url": episodes,
        }]}

    def _playerContent_impl(self, flag, id, vipFlags):
        args = (flag, id, vipFlags)
        play_id = str(args[1]) if len(args) > 1 else ""
        return {
            "parse": 0,
            "jx": 0,
            "url": play_id,
            "header": json.dumps(self.header),
        }

    def getDependence(self):
        return ""


    def homeContent(self, filter):
        return json.dumps(self._homeContent_impl(filter), ensure_ascii=False)

    def homeVideoContent(self):
        return json.dumps(self._homeVideoContent_impl(), ensure_ascii=False)

    def categoryContent(self, tid, pg, filter, extend):
        return json.dumps(self._categoryContent_impl(tid, pg, filter, extend), ensure_ascii=False)

    def detailContent(self, ids):
        return json.dumps(self._detailContent_impl(ids), ensure_ascii=False)

    def searchContent(self, key, quick, pg='1'):
        return json.dumps(self._searchContent_impl(key, quick, pg), ensure_ascii=False)

    def playerContent(self, flag, id, vipFlags):
        return json.dumps(self._playerContent_impl(flag, id, vipFlags), ensure_ascii=False)

    def localProxy(self, param):
        return [404, "text/plain", "", {}]

    def isVideoFormat(self, url):
        return bool(re.search(r"\.(m3u8|mp4)(\?|$)", str(url), re.I))

    def manualVideoCheck(self):
        return False

    def action(self, *args):
        return ""

    def destroy(self):
        pass
