# -*- coding: utf-8 -*-
"""XVideos TVBox / 影视仓 Python 源（极简请求层）。

成熟源写法：单主 host 优先（www.xvideos3.top，ext 可覆盖排第一），
仅失败才顺序 fallback 到下一候选（surf 编码代理、官方 .com 垫底），
无拉黑/冷却/负缓存/熔断/预取/竞速/线程/总时限截断；仅记住上次
成功 host 下次排第一（全部候选仍依次试，死镜像不每分类重付连接
等待）。timeout=(5,15) 连接/读分离：死镜像 5 秒切走，慢正文仍宽松。
分类一次请求；home 秒回静态分类；列表每页 30 条全量不削减。
连接复用：类级共享 Session（init/换实例不重建丢池）+ 正文读完
（不流式早停断连），后续分类复用同一 TLS 连接，不与封面洪水抢
握手。封面全部 CDN 直链直出（vod_pic 即 thumb-cdn 原址，实测无
Referer 亦 200 JPEG），不经本地代理、不进 Python，封面洪水与
页面请求彻底隔离。
player parse:0 无探测。成人站点，仅供成年用户合法范围内使用。
ext 示例："https://www.xvideos3.top" 或 {"host": "..."} / {"hosts": [...]}
"""
import base64
import datetime
import html
import json
import re
import sys
import threading
import time
import urllib.parse

sys.path.append('..')
from base.spider import Spider

_AD_RE = re.compile(r'(广告|推广|棋牌|博彩|赌场|彩票|开户|注册送|下载APP|下载app|官方网址|最新地址|防走失|点击进入|福利群|加微信|加QQ|telegram|电报群)', re.I)


class Spider(Spider):
    name = "XVideos"
    host = "https://www.xvideos3.top"
    hosts = ["https://www.xvideos3.top",
             "https://www.xvideos.surf",
             "https://www.xvideos.com"]
    headers = {
        "User-Agent": "Mozilla/5.0 (Linux; Android 13; Pixel 7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/120.0.0.0 Mobile Safari/537.36",
        "Referer": "https://www.xvideos3.top/",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
    }
    _LIST_LIMIT = 30  # 每页条数全量，不削减
    _TIMEOUT = (5, 15)  # (连接, 读)：死镜像快切，慢正文宽松
    # 类级共享连接池：壳换实例/重复 init 也不丢已建 TLS 连接
    _cls_lock = threading.Lock()
    _cls_session = None
    _cls_img_session = None
    _good_host = None  # 上次成功 host，下次排第一（不拉黑其余候选）
    _page_cache = {}   # path -> (过期时刻, html)，分类短 TTL
    _img_cache = {}    # url -> (ctype, bytes)，代理兜底后端缓存
    _img_inflight = {}  # url -> Event，singleflight

    categories = [
        ('最新', 'new'), ('本月最佳', 'best'), ('AI', 'c/AI-239'),
        ('Amateur', 'c/Amateur-65'), ('Anal', 'c/Anal-12'),
        ('Arab', 'c/Arab-159'), ('Asian', 'c/Asian_Woman-32'),
        ('ASMR', 'c/ASMR-229'), ('Ass', 'c/Ass-14'), ('BBW', 'c/bbw-51'),
        ('Bi', 'c/Bi_Sexual-62'), ('Big Ass', 'c/Big_Ass-24'),
        ('Big Cock', 'c/Big_Cock-34'), ('Big Tits', 'c/Big_Tits-23'),
        ('Black', 'c/Black_Woman-30'), ('Blonde', 'c/Blonde-20'),
        ('Blowjob', 'c/Blowjob-15'), ('Brunette', 'c/Brunette-25'),
        ('Cam Porn', 'c/Cam_Porn-58'), ('Creampie', 'c/Creampie-40'),
        ('Cuckold', 'c/Cuckold-237'), ('Cumshot', 'c/Cumshot-18'),
        ('Femdom', 'c/Femdom-235'), ('Fisting', 'c/Fisting-165'),
        ('Step Family', 'c/Fucked_Up_Family-81'),
        ('Gangbang', 'c/Gangbang-69'), ('Gapes', 'c/Gapes-167'),
        ('Indian', 'c/Indian-89'), ('Interracial', 'c/Interracial-27'),
        ('Latina', 'c/Latina-16'), ('Lesbian', 'c/Lesbian-26'),
        ('Lingerie', 'c/Lingerie-83'), ('Mature', 'c/Mature-38'),
        ('MILF', 'c/Milf-19'), ('Oiled', 'c/Oiled-22'),
        ('Redhead', 'c/Redhead-31'),
        ('Solo', 'c/Solo_and_Masturbation-33'),
        ('Squirting', 'c/Squirting-56'), ('Stockings', 'c/Stockings-28'),
        ('Teen 18+', 'c/Teen-13'), ('Japanese', 'tags/japanese'),
        ('Chinese', 'tags/chinese'), ('Korean', 'tags/korean'),
        ('POV', 'tags/pov'), ('Hardcore', 'tags/hardcore'),
        ('Threesome', 'tags/threesome'), ('Massage', 'tags/massage'),
        ('Public', 'tags/public'),
    ]

    def getName(self):
        return "XVideos"

    def init(self, extend=""):
        try:
            super().init(extend)
        except Exception:
            pass
        self.hosts = list(type(self).hosts)
        self.headers = dict(type(self).headers)
        self._diag = []
        try:
            cfg = extend
            if isinstance(cfg, str) and cfg.strip().startswith("{"):
                cfg = json.loads(cfg)
            raw = []
            if isinstance(cfg, dict):
                raw = cfg.get("hosts") or cfg.get("host") or cfg.get("ext") or ""
                if cfg.get("cookie"):
                    self.headers["Cookie"] = str(cfg["cookie"])
            elif isinstance(cfg, str) and cfg.strip():
                raw = [cfg]
            if isinstance(raw, str):
                raw = [raw]
            ext = []
            for h in raw or []:
                h = str(h or "").strip().rstrip("/")
                if h and not h.startswith(("http://", "https://")):
                    h = "https://" + h
                if h and h not in ext:
                    ext.append(h)
            if ext:  # ext 排第一，其余默认候选顺序兜底
                self.hosts = ext + [h for h in self.hosts if h not in ext]
        except Exception:
            pass
        self.host = self.hosts[0]
        self.header = self.headers
        self.headers["Referer"] = self.host + "/"
        self.session = self._shared_session()  # 仅页面池；封面直出不进 Python

    def _ensure_init(self):
        if "hosts" not in self.__dict__:
            self.init("")

    @classmethod
    def _shared_session(cls):
        with cls._cls_lock:
            if cls._cls_session is None:
                import requests
                from requests.adapters import HTTPAdapter
                sess = requests.Session()
                ad = HTTPAdapter(pool_connections=10, pool_maxsize=10,
                                 max_retries=0, pool_block=False)
                sess.mount("https://", ad)
                sess.mount("http://", ad)
                cls._cls_session = sess
            return cls._cls_session

    def _cur_host(self):
        good = type(self)._good_host
        return good if good in getattr(self, 'hosts', []) else self.host

    def _ordered_hosts(self):
        # 上次成功 host 排第一，其余保持原序全部保留依次 fallback
        good = type(self)._good_host
        if good and good in self.hosts:
            return [good] + [h for h in self.hosts if h != good]
        return list(self.hosts)

    def _fetch(self, path, kind='list'):
        """单 host 优先顺序 fallback；timeout=(5,15)，正文读完复用连接。"""
        self._ensure_init()
        if not path.startswith("/"):
            p = urllib.parse.urlparse(path)
            path = p.path + (("?" + p.query) if p.query else "")
        self._diag = ["路径：" + path]
        # 分类/首页/搜索短 TTL 缓存（详情不缓存，HLS token 不过期）：
        # 来回切分类秒回，不重复占连接；45s 后自动回源不 stale
        cacheable = (path == "/" or path.startswith(
            ("/new", "/best", "/c/", "/tags/", "/?k=")))
        if cacheable:
            with type(self)._cls_lock:
                hit = type(self)._page_cache.get(path)
            if hit and hit[0] > time.monotonic():
                return hit[1]
        queue = self._ordered_hosts()
        first_host = queue[0] if queue else ""
        tried, retried_good = set(), False
        while queue:
            host = queue.pop(0)
            if host in tried:
                continue
            tried.add(host)
            try:
                headers = dict(self.headers, Referer=host + "/")
                if host.endswith("xvideos.surf"):
                    req = self.session.post(
                        host + path, json={"action": "fetch_html"},
                        headers=headers, timeout=self._TIMEOUT,
                        verify=False, stream=True)
                else:
                    req = self.session.get(
                        host + path, headers=headers,
                        timeout=self._TIMEOUT, verify=False, stream=True)
                with req as rsp:
                    # 正文读完连接才回池复用；早停断连会让下一分类
                    # 重做 TLS 握手（抖动时即转圈）。仅超大正文才截断。
                    chunks, size = [], 0
                    for c in rsp.iter_content(65536):
                        if c:
                            chunks.append(c)
                            size += len(c)
                        if size > 2500000:
                            break
                    status = rsp.status_code
                if (status in (429, 502, 503, 504)
                        and host == first_host and not retried_good):
                    # 好 host 抖动原地重试一次，不先落 surf 编码
                    # 代理/海外 .com 烧时限；超时/连接失败不重试
                    retried_good = True
                    tried.discard(host)
                    queue.insert(0, host)
                    continue
                text = b"".join(chunks).decode("utf-8", "ignore")
                if host.endswith("xvideos.surf"):
                    text = base64.b64decode(
                        json.loads(text).get("encodedHtml", "")
                    ).decode("utf-8", "ignore")
                low = text[:4000].lower()
                if not (status == 200 and len(text) > 500
                        and "just a moment" not in low
                        and "cf-challenge" not in low
                        and ("thumb-block" in text or "setVideo" in text)):
                    raise ValueError("HTTP %s，%d 字节，无列表/播放标记"
                                     % (status, len(text)))
                self._diag.append("%s 成功" % host)
                type(self)._good_host = host
                if cacheable:
                    with type(self)._cls_lock:
                        type(self)._page_cache[path] = (
                            time.monotonic() + 45, text)
                        while len(type(self)._page_cache) > 48:
                            type(self)._page_cache.pop(
                                next(iter(type(self)._page_cache)), None)
                return text
            except Exception as e:
                self._diag.append("%s 失败：%s %s"
                                  % (host, type(e).__name__, str(e)[:100]))
        return ""

    def _diag_card(self, what="加载"):
        return {"vod_id": "__diag__",
                "vod_name": "⚠ %s失败：全部镜像不可用（点开看诊断）" % what,
                "vod_pic": "",
                "vod_remarks": (self._diag[-1][:60] if getattr(self, "_diag", None) else "")}

    def _abs(self, url):
        if not url:
            return ""
        url = html.unescape(url.strip())
        if url.startswith("//"):
            return "https:" + url
        return urllib.parse.urljoin(self._cur_host() + "/", url)

    # 新壳（海阔/fongmi oktv5.6.0，Glide+OkHttp）封面适配：
    # proxy:// 由壳换成 http://127.0.0.1:当前端口/proxy? 自动跟随
    # 端口（写死旧端口失效）；&v=6 破壳内失败集（同串失败一次
    # 进程内永不重试）；proxyUrl() 优先，手拼 proxy:// 兜底，
    # 绝不用无 siteKey 的 getProxyUrl()（会串话到别的源）。
    # 直链封面带 @Referer/@User-Agent 后缀（值内无 @）。
    _PIC_UA = "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"

    def _proxy_img(self, pic):
        # 三壳适配：GoodBoy 有 proxyUrl 且返回 http://127 开头
        # 时直接用壳生成串+&v=6；oktv/碎光无 proxyUrl/异常/
        # 非 http://127 返回时手拼 proxy://（壳加载时改写当前
        # 端口），siteKey 空用接口 key 'xvideos' 兜底，&v=6 破失败集。
        try:
            gen = getattr(self, 'proxyUrl', None)
            if callable(gen):
                made = gen({'type': 'img', 'url': pic})
                if isinstance(made, str) and made.startswith('http://127'):
                    return made + ('&v=6' if '?' in made else '?v=6')
        except Exception:
            pass
        site_key = getattr(self, 'siteKey', '') or 'xvideos'
        return ('proxy://do=py&siteKey=%s&type=img&url=%s&v=6'
                % (urllib.parse.quote(str(site_key), safe=''), urllib.parse.quote(pic, safe='')))

    def _direct_pic(self, pic):
        if (not pic or not pic.startswith("http")
                or "@Referer=" in pic or "@User-Agent=" in pic):
            return pic or ""
        return (pic + "#v=6@Referer=" + self._cur_host() + "/"
                + "@User-Agent=" + self._PIC_UA)

    def _pic(self, pic):
        # CDN 直链带 Referer（跟随成功 host）/UA 后缀直出，不进
        # Python、不占单线程代理队列；THUMBNUM 占位符换 1 防 404
        return self._direct_pic((pic or "").replace("THUMBNUM", "1"))

    def _parse_list(self, page_html):
        videos, seen = [], set()
        for chunk in re.split(r'class="[^"]*thumb-block', page_html or "")[1:]:
            block = chunk[:6000]
            m = re.search(r'''href=["'](?:https?://[^"']*?)?(/video[0-9a-zA-Z._\-/]+)["']''', block)
            if not m:
                continue
            vod_id = m.group(1).lstrip("/")
            if vod_id in seen:
                continue
            tm = re.search(r'class="title"[^>]*>\s*<a[^>]+title="([^"]+)"', block) \
                or re.search(r'<a[^>]+href="/video[^"]*"[^>]+title="([^"]+)"', block) \
                or re.search(r'class="title"[^>]*>\s*<a[^>]*>([^<]+)</a>', block)
            title = html.unescape(tm.group(1)).strip() if tm else ""
            if not title:
                slug = vod_id.split("/", 1)[-1] if "/" in vod_id else vod_id
                title = slug.replace("_", " ").replace("-", " ").strip() or vod_id
            pm = re.search(r'''data-src=["']([^"']+\.(?:jpg|png|webp)[^"']*)["']''', block) \
                or re.search(r'''data-sfwthumb=["']([^"']+)["']''', block) \
                or re.search(r'''<img[^>]+src=["'](https?://[^"']+\.(?:jpg|png|webp)[^"']*)["']''', block)
            pic = self._abs(pm.group(1)) if pm else ""
            dm = re.search(r'class="duration"[^>]*>([^<]+)<', block) \
                or re.search(r'(\d+\s*(?:min|sec|h)\b[^<]{0,12})', block)
            if _AD_RE.search(title):
                continue
            seen.add(vod_id)
            videos.append({"vod_id": vod_id, "vod_name": title[:60],
                           "vod_pic": self._pic(pic),  # CDN 直链带头直出，不进 Python
                           "vod_remarks": (html.unescape(dm.group(1)).strip()[:20]
                                           if dm else "")})
            if len(videos) >= self._LIST_LIMIT:
                break
        return videos

    def _list_result(self, path, pg):
        videos = self._parse_list(self._fetch(path))[:self._LIST_LIMIT]
        if not videos:
            return {"list": [self._diag_card()], "page": pg,
                    "pagecount": pg, "limit": 1, "total": 1}
        pagecount = pg + 1 if len(videos) >= self._LIST_LIMIT else pg
        return {"list": videos, "page": pg, "pagecount": pagecount,
                "limit": len(videos), "total": pagecount * len(videos)}

    def homeContent(self, filter=False):
        return {'class': [{'type_name': n, 'type_id': t}
                          for n, t in self.categories],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        self._ensure_init()
        videos = self._parse_list(self._fetch("/"))[:self._LIST_LIMIT]
        return {"list": videos or [self._diag_card("首页")]}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        self._ensure_init()
        try:
            pg = max(int(pg), 1)
        except Exception:
            pg = 1
        tid = str(tid or "new").strip("/")
        idx = pg - 1  # 站点分页从 0 开始
        if tid == "new":
            path = "/" if pg == 1 else "/new/%d" % idx
        elif tid == "best":
            today = datetime.date.today()
            prev = today.replace(day=1) - datetime.timedelta(days=1)
            path = "/best/%04d-%02d" % (prev.year, prev.month)
            if pg > 1:
                path += "/%d" % idx
        else:
            path = "/" + tid if pg == 1 else "/%s/%d" % (tid, idx)
        return self._list_result(path, pg)

    def searchContent(self, key, quick=False, pg='1'):
        self._ensure_init()
        if isinstance(quick, (int, str)) and str(quick).isdigit() and str(pg) == '1':
            pg = quick
        try:
            pg = max(int(pg), 1)
        except Exception:
            pg = 1
        path = "/?k=%s&p=%d" % (urllib.parse.quote_plus(str(key)), pg - 1)
        return self._list_result(path, pg)

    def detailContent(self, ids=None):
        self._ensure_init()
        if isinstance(ids, str):
            ids = [ids]
        vod_id = str(ids[0]).lstrip("/") if ids else ""
        vod_id = re.sub(r"^(video\.[^/]+)/\d+/\d+/", r"\1/", vod_id)
        if vod_id == "__diag__":
            return {"list": [{"vod_id": "__diag__", "vod_name": "⚠ 诊断信息",
                              "vod_pic": "", "vod_remarks": "全部镜像轮换记录",
                              "vod_content": "\n".join(getattr(self, "_diag", [])),
                              "vod_play_from": "", "vod_play_url": ""}]}
        page = self._fetch("/" + vod_id, kind='detail')
        if not page:
            return {"list": [{"vod_id": vod_id,
                              "vod_name": "⚠ 详情加载失败：全部镜像不可用",
                              "vod_pic": "", "vod_remarks": "点开看诊断",
                              "vod_content": "\n".join(self._diag),
                              "vod_play_from": "", "vod_play_url": ""}]}

        def pick(patterns):
            for pat in patterns:
                m = re.search(pat, page, re.S)
                if m:
                    return html.unescape(m.group(1)).strip()
            return ""

        title = pick([r'setVideoTitle\(\s*["\']([^"\']+)["\']',
                      r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"',
                      r"<title>(.*?)\s*-\s*XVID"]) or vod_id
        pic = self._abs(pick([r'setThumbUrl\(\s*["\']([^"\']+)["\']',
                              r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"']))
        duration = pick([r'<span[^>]+class="duration"[^>]*>([^<]+)<',
                         r'<meta[^>]+property="og:video:duration"[^>]+content="([^"]+)"'])
        tags = [html.unescape(t).strip()
                for t in re.findall(r'href="/tags/[^"]+"[^>]*>([^<]+)</a>', page)
                if t.strip()]
        sources = []
        hls = pick([r'setVideoHLS\(\s*["\']([^"\']+)["\']'])
        high = pick([r'setVideoUrlHigh\(\s*["\']([^"\']+)["\']'])
        low = pick([r'setVideoUrlLow\(\s*["\']([^"\']+)["\']'])
        if hls:
            sources.append(("HLS", ["播放$" + self._abs(hls)]))
        mp4 = (["高清$" + self._abs(high)] if high else []) + \
              (["流畅$" + self._abs(low)] if low else [])
        if mp4:
            sources.append(("MP4", mp4))
        return {"list": [{
            "vod_id": vod_id, "vod_name": title,
            "vod_pic": self._pic(pic), "vod_remarks": duration,  # 详情封面同样 CDN 直出带头
            "vod_tag": ",".join(tags[:12]), "vod_content": title,
            "vod_play_from": "$$$".join(n for n, _ in sources),
            "vod_play_url": "$$$".join("#".join(u) for _, u in sources)}]}

    def playerContent(self, flag, id, vipFlags=None):
        self._ensure_init()
        headers = dict(self.headers, Referer=self._cur_host() + "/")
        return {"parse": 0, "jx": 0, "url": str(id or ""),
                "header": json.dumps(headers)}

    def getDependence(self):
        return ""

    def localProxy(self, param=None):
        # 封面主路 CDN 直出；代理仅兜底旧地址：后端缓存+singleflight、
        # 魔数修正 MIME、四元组，成功 public,max-age=86400 壳可缓存
        # 不再回队，失败 no-store+Content-Length:0 头补齐
        self._ensure_init()
        url = (param or {}).get("url", "") if isinstance(param, dict) else ""
        if not url or not url.startswith("http"):
            return [404, "text/plain", b"",
                    {"Cache-Control": "no-store", "Content-Length": "0"}]
        for _ in range(2):
            with type(self)._cls_lock:
                hit = type(self)._img_cache.get(url)
                if hit:
                    body = bytes(hit[1])
                    return [200, hit[0], body,
                            {"Cache-Control": "public, max-age=86400",
                             "Content-Length": str(len(body))}]
                ev = type(self)._img_inflight.get(url)
                if ev is None:
                    ev = threading.Event()
                    type(self)._img_inflight[url] = ev
                    leader = True
                else:
                    leader = False
            if not leader:
                ev.wait(12)
                continue
            try:
                return self._proxy_fetch_img(url)
            finally:
                with type(self)._cls_lock:
                    type(self)._img_inflight.pop(url, None)
                ev.set()
        return [404, "text/plain", b"",
                {"Cache-Control": "no-store", "Content-Length": "0"}]

    def _proxy_fetch_img(self, url):
        try:
            with type(self)._cls_lock:
                if type(self)._cls_img_session is None:
                    import requests
                    from requests.adapters import HTTPAdapter
                    sess = requests.Session()
                    ad = HTTPAdapter(pool_connections=4, pool_maxsize=8,
                                     max_retries=0, pool_block=False)
                    sess.mount("https://", ad)
                    sess.mount("http://", ad)
                    type(self)._cls_img_session = sess
                sess = type(self)._cls_img_session
            with sess.get(url, headers={
                    "User-Agent": self._PIC_UA,
                    "Referer": self._cur_host() + "/",
                    "Accept": "image/avif,image/webp,image/*,*/*;q=0.8"},
                    timeout=(3, 8), stream=True, verify=False) as rsp:
                if rsp.status_code != 200:
                    return [404, "text/plain", b"",
                            {"Cache-Control": "no-store",
                             "Content-Length": "0"}]
                chunks, size = [], 0
                for c in rsp.iter_content(65536):
                    if c:
                        chunks.append(c)
                        size += len(c)
                    if size > 3000000:
                        break
            content = b"".join(chunks)
            ctype = ("image/jpeg" if content[:3] == b"\xff\xd8\xff" else
                     "image/png" if content[:8] == b"\x89PNG\r\n\x1a\n" else
                     "image/webp" if content[:4] == b"RIFF"
                     and content[8:12] == b"WEBP" else "")
            if not content or not ctype:
                return [404, "text/plain", b"",
                        {"Cache-Control": "no-store", "Content-Length": "0"}]
            with type(self)._cls_lock:
                type(self)._img_cache[url] = (ctype, content)
                while len(type(self)._img_cache) > 300 or sum(
                        len(v[1]) for v in type(self)._img_cache.values()
                ) > 24 * 1024 * 1024:
                    type(self)._img_cache.pop(
                        next(iter(type(self)._img_cache)), None)
            return [200, ctype, bytes(content),
                    {"Cache-Control": "public, max-age=86400",
                     "Content-Length": str(len(content))}]
        except Exception:
            return [404, "text/plain", b"",
                    {"Cache-Control": "no-store", "Content-Length": "0"}]

    def isVideoFormat(self, url):
        return bool(re.search(r"\.(m3u8|mp4)(\?|$)", str(url), re.I))

    def manualVideoCheck(self):
        return False

    def action(self, *args):
        return ""

    def destroy(self):
        pass
