# -*- coding: utf-8 -*-
"""XVideos TVBox / 影视仓 Python 源。

接口兼容常见的 CatVod/TVBox Python Spider 约定：
init / homeContent / homeVideoContent / categoryContent /
detailContent / searchContent / playerContent。

站点为成人站点，仅供成年用户在当地法律允许的范围内使用。
ext 可直接传域名字符串（排第一优先尝试）："https://www.xvideos.com"
也可传 JSON 字符串 / dict 覆盖配置，例如：
{"host": "https://www.xvideos.com"}
或多域名自动切换（第一个能打开的会被记住）：
{"hosts": ["https://镜像域名1", "https://镜像域名2", "https://www.xvideos.com"]}
"""

import datetime
import time
import html
import json
import re
import threading
import urllib.parse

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
    _DEFAULT_HOSTS = tuple(hosts)
    _C = {}          # 类级页面缓存 path -> (ts, text)，30 分钟
    _G = ''          # 类级记住的可用域名
    _B = {}          # 类级坏域名拉黑 host -> 解封时间戳（60 秒）
    _SE = None       # 类级共享 requests Session
    _L = threading.Lock()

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
        self.hosts = list(self._DEFAULT_HOSTS)
        self.host = self.hosts[0]
        self.header = dict(type(self).header)
        # ext 解析：域名字符串 / dict / JSON 字符串，ext 域名排第一
        try:
            cfg = extend
            if isinstance(cfg, str):
                cfg = cfg.strip()
                if cfg.startswith("{"):
                    cfg = json.loads(cfg)
            ext_hosts = []
            cookie = ""
            if isinstance(cfg, dict):
                raw = (cfg.get("hosts") or cfg.get("host")
                       or cfg.get("ext") or cfg.get("url") or "")
                if isinstance(raw, str) and raw.strip().startswith("{"):
                    raw = json.loads(raw)
                    if isinstance(raw, dict):
                        raw = raw.get("hosts") or raw.get("host") or ""
                ext_hosts = raw if isinstance(raw, (list, tuple)) else [raw]
                cookie = cfg.get("cookie") or ""
            elif isinstance(cfg, str) and cfg:
                ext_hosts = [cfg]
            norm = []
            for h in ext_hosts:
                h = str(h or "").strip().rstrip("/")
                if not h:
                    continue
                if not h.startswith(("http://", "https://")):
                    h = "https://" + h
                if h not in norm:
                    norm.append(h)
            if norm:
                self.hosts = norm + [h for h in self.hosts if h not in norm]
                self.host = self.hosts[0]
            if cookie:
                self.header["Cookie"] = str(cookie)
        except Exception:
            pass
        self.header["Referer"] = self.host + "/"
        try:
            import requests
            with type(self)._L:
                if type(self)._SE is None:
                    type(self)._SE = requests.Session()
            self.session = type(self)._SE
        except Exception:
            self.session = None

    # ---------- 基础请求（照 chigua51_v12 _fetch 模式） ----------
    # 总时限 6 秒；单请求 timeout(1, 2.5) 且不超过剩余时限；
    # stream 分块读取；30 分钟类级缓存；坏域名类级拉黑 60 秒（排最后）；
    # 类级记住可用域名，后续请求排第一。
    def _fetch(self, url):
        C = type(self)
        if getattr(self, "session", None) is None:
            try:
                import requests
                with C._L:
                    if C._SE is None:
                        C._SE = requests.Session()
                self.session = C._SE
            except Exception:
                return ""
        parsed = urllib.parse.urlparse(str(url or ""))
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query
        with C._L:
            hit = C._C.get(path)
        if hit and time.time() - hit[0] < 1800:
            return hit[1]
        hs = list(getattr(self, "hosts", None) or self._DEFAULT_HOSTS)
        if C._G in hs:
            hs.remove(C._G)
            hs.insert(0, C._G)
        now = time.time()
        hs.sort(key=lambda h: 1 if C._B.get(h, 0) > now else 0)
        dl = time.time() + 6
        for host in hs:
            rem = dl - time.time()
            if rem < 1:
                break
            try:
                r = self.session.get(
                    host + path,
                    headers=dict(self.header, Referer=host + "/"),
                    timeout=(min(1, max(0.2, rem - 0.5)),
                             max(0.5, min(2.5, rem - 0.5))),
                    verify=False, stream=True)
                ch = []
                sz = 0
                for c in r.iter_content(65536):
                    if c:
                        ch.append(c)
                        sz += len(c)
                    if time.time() > dl or sz > 2500000:
                        break
                status = r.status_code
                r.close()
                tx = b"".join(ch).decode("utf-8", "ignore")
                low = tx[:4000].lower()
                if not (status == 200 and len(tx) > 500
                        and "just a moment" not in low
                        and "cf-challenge" not in low
                        and "attention required" not in low
                        and "verify you are human" not in low
                        and ("thumb-block" in tx or "setVideo" in tx
                             or "xvideos" in tx.lower())):
                    raise ValueError("unexpected page from " + host)
                with C._L:
                    C._G = host
                    C._B.pop(host, None)
                    C._C[path] = (time.time(), tx)
                self.host = host
                self.header["Referer"] = host + "/"
                return tx
            except Exception:
                with C._L:
                    C._B[host] = time.time() + 60
                    if C._G == host:
                        C._G = ""
        return hit[1] if hit else ""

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
    def homeContent(self, filter=False):
        return {'class': [{'type_name': n, 'type_id': t} for n, t in self.categories], 'filters': {}, 'list': []}
    def homeVideoContent(self):
        try:
            return {"list": self._parse_list(self._fetch(self.host + "/"))}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg, filter, extend):
        args = (tid, pg, filter, extend)
        tid = args[0] if len(args) > 0 else "new"
        pg = args[1] if len(args) > 1 else 1
        try:
            pg = int(pg)
        except Exception:
            pg = 1
        return self._list_result(self._category_url(str(tid), pg), pg)

    def searchContent(self, key, quick, pg='1'):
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

    def detailContent(self, ids):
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

    def playerContent(self, flag, id, vipFlags):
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
