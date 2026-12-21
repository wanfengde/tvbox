# -*- coding: utf-8 -*-
"""XVideos TVBox / 影视仓 Python 源。

接口兼容常见的 CatVod/TVBox Python Spider 约定：
init / homeContent / homeVideoContent / categoryContent /
detailContent / searchContent / playerContent。

站点为成人站点，仅供成年用户在当地法律允许的范围内使用。
ext 可传 JSON 字符串覆盖配置，例如：
{"host": "https://www.xvideos.com"}
或多域名自动切换（第一个能打开的会被记住）：
{"hosts": ["https://镜像域名1", "https://镜像域名2", "https://www.xvideos.com"]}
"""

import datetime
import time
import html
import json
import re
import urllib.parse
import urllib.request

import sys
sys.path.append('..')
try:
    from base.spider import Spider as _BaseSpider
except Exception:  # 本地调试时没有 TVBox 的 base 包
    class _BaseSpider(object):
        def init(self, extend=""):
            pass


_AD_RE = re.compile(r'(广告|推广|棋牌|博彩|赌场|彩票|开户|注册送|下载APP|下载app|官方网址|最新地址|防走失|点击进入|福利群|加微信|加QQ|telegram|电报群)', re.I)


class Spider(_BaseSpider):
    name = "XVideos"
    host = "https://www.xvideos.com"
    # 官方同站域名，自动逐个尝试；也可在 ext 里用 hosts 覆盖成自己的镜像列表
    hosts = [
        "https://www.xvideos.com",
        "https://www.xvideos2.com",
        "https://www.xvideos3.com",
        "https://www.xvideos.es",
    ]
    header = {
        "User-Agent": (
            "Mozilla/5.0 (Linux; Android 13; Pixel 7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Mobile Safari/537.36"
        ),
        "Referer": "https://www.xvideos.com/",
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

    # tid 直接编码列表路径，分页时在末尾追加页码（站点页码从 0 开始）
    categories = [
        ('最新', 'new'),
        ('本月最佳', 'best'),
        ('AI', 'c/AI-239'),
        ('Amateur', 'c/Amateur-65'),
        ('Anal', 'c/Anal-12'),
        ('Arab', 'c/Arab-159'),
        ('Asian', 'c/Asian_Woman-32'),
        ('ASMR', 'c/ASMR-229'),
        ('Ass', 'c/Ass-14'),
        ('BBW', 'c/bbw-51'),
        ('Bi', 'c/Bi_Sexual-62'),
        ('Big Ass', 'c/Big_Ass-24'),
        ('Big Cock', 'c/Big_Cock-34'),
        ('Big Tits', 'c/Big_Tits-23'),
        ('Black', 'c/Black_Woman-30'),
        ('Blonde', 'c/Blonde-20'),
        ('Blowjob', 'c/Blowjob-15'),
        ('Brunette', 'c/Brunette-25'),
        ('Cam Porn', 'c/Cam_Porn-58'),
        ('Creampie', 'c/Creampie-40'),
        ('Cuckold', 'c/Cuckold-237'),
        ('Cumshot', 'c/Cumshot-18'),
        ('Femdom', 'c/Femdom-235'),
        ('Fisting', 'c/Fisting-165'),
        ('Step Family', 'c/Fucked_Up_Family-81'),
        ('Gangbang', 'c/Gangbang-69'),
        ('Gapes', 'c/Gapes-167'),
        ('Indian', 'c/Indian-89'),
        ('Interracial', 'c/Interracial-27'),
        ('Latina', 'c/Latina-16'),
        ('Lesbian', 'c/Lesbian-26'),
        ('Lingerie', 'c/Lingerie-83'),
        ('Mature', 'c/Mature-38'),
        ('MILF', 'c/Milf-19'),
        ('Oiled', 'c/Oiled-22'),
        ('Redhead', 'c/Redhead-31'),
        ('Solo', 'c/Solo_and_Masturbation-33'),
        ('Squirting', 'c/Squirting-56'),
        ('Stockings', 'c/Stockings-28'),
        ('Teen 18+', 'c/Teen-13'),
        ('Japanese', 'tags/japanese'),
        ('Chinese', 'tags/chinese'),
        ('Korean', 'tags/korean'),
        ('POV', 'tags/pov'),
        ('Hardcore', 'tags/hardcore'),
        ('Threesome', 'tags/threesome'),
        ('Massage', 'tags/massage'),
        ('Public', 'tags/public'),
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
                        self.header["Cookie"] = str(cfg["cookie"])
            except Exception:
                pass

    # ---------- 基础请求 ----------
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
    _discover_urls = ['https://www.xvideos.com/', 'https://html.duckduckgo.com/html/?q=xvideos+official+mirror+domain']
    _discover_pattern = '(?:www\\.)?xvideos\\d*\\.(?:com|es|net|org)'
    _discover_keywords = ['xvideos']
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

    def _fetch(self, url, _retry=True):
        # 多域名自动切换：把 URL 的域名依次换成 hosts 里的每个，
        # 第一个成功且像本站页面的域名会被记住，后续请求直接用它。
        parsed = urllib.parse.urlparse(url)
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query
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
                                      "attention required", "verify you are human")):
                last_err = IOError("browser verification page from " + host)
                continue
            if text and ("thumb-block" in text or "setVideo" in text
                         or "xvideos" in low):
                if host != self.host:
                    self.host = host
                    self.header["Referer"] = host + "/"
                self._cache[path] = (time.time(), text)
                return text
            last_err = IOError("unexpected page from " + host)
        if _retry and self._discover_hosts():
            return self._fetch(url, _retry=False)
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
        videos = []
        seen = set()
        # 以 thumb-block 卡片为单位切分，避免标题和封面串位
        chunks = re.split(r'class="[^"]*thumb-block', page_html or "")
        for chunk in chunks[1:]:
            block = chunk[:6000]
            m = re.search(r'href="(/video[0-9a-zA-Z._\-/]+)"', block)
            if not m:
                continue
            vod_id = m.group(1).lstrip("/")
            if vod_id in seen:
                continue
            title = ""
            tm = re.search(
                r'class="title"[^>]*>\s*<a[^>]+title="([^"]+)"', block
            ) or re.search(r'<a[^>]+href="/video[^"]*"[^>]+title="([^"]+)"', block) \
                or re.search(r'class="title"[^>]*>\s*<a[^>]*>([^<]+)</a>', block)
            if tm:
                title = html.unescape(tm.group(1)).strip()
            if not title:
                # 从 slug 兜底生成标题
                slug = vod_id.split("/", 1)[-1] if "/" in vod_id else vod_id
                title = slug.replace("_", " ").replace("-", " ").strip() or vod_id
            pic = ""
            pm = re.search(
                r'<img[^>]+(?:data-src|data-pvv|src)="([^"]+)"', block
            )
            if pm:
                pic = self._abs(pm.group(1))
            remarks = ""
            dm = re.search(
                r'class="duration"[^>]*>([^<]+)<', block
            ) or re.search(r'(\d+\s*(?:min|sec|h)\b[^<]{0,12})', block)
            if dm:
                remarks = html.unescape(dm.group(1)).strip()
            seen.add(vod_id)
            videos.append({
                "vod_id": vod_id,
                "vod_name": title,
                "vod_pic": pic,
                "vod_remarks": remarks,
            })
        return [v for v in videos if not _AD_RE.search(v.get('vod_name',''))]

    def _list_result(self, url, pg):
        try:
            videos = self._parse_list(self._fetch(url))
        except Exception:
            videos = []
        return {
            "list": videos,
            "page": pg,
            "pagecount": 9999 if videos else pg,
            "limit": len(videos) or 30,
            "total": 999999 if videos else 0,
        }

    def _category_url(self, tid, pg):
        page = max(int(pg or 1), 1)
        idx = page - 1  # 站点分页从 0 开始
        tid = (tid or "new").strip("/")
        if tid == "new":
            return self.host + "/" if page == 1 else "%s/new/%d" % (self.host, idx)
        if tid == "best":
            today = datetime.date.today()
            prev = today.replace(day=1) - datetime.timedelta(days=1)
            base = "%s/best/%04d-%02d" % (self.host, prev.year, prev.month)
            return base if page == 1 else "%s/%d" % (base, idx)
        if page == 1:
            return "%s/%s" % (self.host, tid)
        return "%s/%s/%d" % (self.host, tid, idx)

    # ---------- TVBox 接口 ----------
    def _homeContent_impl(self, filter=False):
        result = {
            "class": [
                {"type_name": name, "type_id": tid}
                for name, tid in self.categories
            ],
            "filters": {},
        }
        result["list"] = []
        return result

    def _homeVideoContent_impl(self):
        try:
            return {"list": self._parse_list(self._fetch(self.host + "/"))}
        except Exception:
            return {"list": []}

    def _categoryContent_impl(self, tid, pg, filter, extend):
        args = (tid, pg, filter, extend)
        tid = args[0] if len(args) > 0 else "new"
        pg = args[1] if len(args) > 1 else 1
        try:
            pg = int(pg)
        except Exception:
            pg = 1
        return self._list_result(self._category_url(str(tid), pg), pg)

    def _searchContent_impl(self, key, quick, pg='1'):
        args = (key, quick, pg)
        # 兼容 (key, quick, pg) 与 (key, pg) 两种签名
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
        url = "%s/?k=%s&p=%d" % (
            self.host,
            urllib.parse.quote_plus(key),
            pg - 1,
        )
        return self._list_result(url, pg)

    def _detailContent_impl(self, ids):
        args = (ids,)
        ids = args[0] if args else []
        if isinstance(ids, str):
            ids = [ids]
        vod_id = str(ids[0]).lstrip("/") if ids else ""
        url = vod_id if vod_id.startswith("http") else "%s/%s" % (self.host, vod_id)
        try:
            page = self._fetch(url)
        except Exception:
            page = ""

        def pick(patterns):
            for pat in patterns:
                m = re.search(pat, page, re.S)
                if m:
                    return html.unescape(m.group(1)).strip()
            return ""

        title = pick([
            r'setVideoTitle\(\s*["\']([^"\']+)["\']',
            r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"',
            r"<title>(.*?)\s*-\s*XVID",
        ]) or vod_id
        pic = self._abs(pick([
            r'setThumbUrl\(\s*["\']([^"\']+)["\']',
            r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"',
        ]))
        duration = pick([
            r'<span[^>]+class="duration"[^>]*>([^<]+)<',
            r'<meta[^>]+property="og:video:duration"[^>]+content="([^"]+)"',
        ])
        tags = re.findall(r'href="/tags/[^"]+"[^>]*>([^<]+)</a>', page)
        tags = [html.unescape(t).strip() for t in tags if t.strip()]

        # 播放地址：HLS 优先，其次高清/低清 MP4
        sources = []
        hls = pick([r'setVideoHLS\(\s*["\']([^"\']+)["\']'])
        high = pick([r'setVideoUrlHigh\(\s*["\']([^"\']+)["\']'])
        low = pick([r'setVideoUrlLow\(\s*["\']([^"\']+)["\']'])
        if hls:
            sources.append(("HLS", [("播放$" + self._abs(hls))]))
        mp4 = []
        if high:
            mp4.append("高清$" + self._abs(high))
        if low:
            mp4.append("流畅$" + self._abs(low))
        if mp4:
            sources.append(("MP4", mp4))
        if not sources:
            sources.append(("XVideos", ["播放$" + url]))

        vod = {
            "vod_id": vod_id,
            "vod_name": title,
            "vod_pic": pic,
            "vod_remarks": duration,
            "vod_tag": ",".join(tags[:12]),
            "vod_content": title,
            "vod_play_from": "$$$".join(name for name, _ in sources),
            "vod_play_url": "$$$".join("#".join(urls) for _, urls in sources),
        }
        return {"list": [vod]}

    def _playerContent_impl(self, flag, id, vipFlags):
        args = (flag, id, vipFlags)
        # detail 里已经给出直链，这里原样返回并带上 Referer/UA
        play_id = str(args[1]) if len(args) > 1 else ""
        return {
            "parse": 0,
            "jx": 0,
            "url": play_id,
            "header": json.dumps(self.header),
        }

    # ---------- 其余标准接口（占位，保证壳子调用不报错） ----------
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
