# -*- coding: utf-8 -*-
"""XVideos TVBox / 影视仓 Python 源（极简请求层）。

成熟源写法：单主 host 优先（www.xvideos3.top，ext 可覆盖排第一），
仅失败才顺序 fallback 到下一候选（surf 编码代理、官方 .com 垫底），
每次请求都从主 host 开始，无跨请求状态机：无拉黑/冷却/负缓存/熔断/
预取/竞速/线程/总时限截断。timeout=15 宽松，抖动时多等换成功。
分类一次请求；home 秒回静态分类；列表/详情流式读到够即停。
封面走 proxyUrl({'type':'img','url':pic}) + localProxy 同步转发
（封面 CDN 直出国内可能连不上），简单有界缓存，无闸无队列。
player parse:0 无探测。成人站点，仅供成年用户合法范围内使用。
ext 示例："https://www.xvideos3.top" 或 {"host": "..."} / {"hosts": [...]}
"""
import base64
import datetime
import html
import json
import re
import sys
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
    }
    _img_cache = {}  # url -> (ctype, bytes)，上限 200 张简单有界缓存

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
        import requests
        from requests.adapters import HTTPAdapter
        def _sess():
            s = requests.Session()
            ad = HTTPAdapter(pool_connections=10, pool_maxsize=10,
                             max_retries=0, pool_block=False)
            s.mount("https://", ad); s.mount("http://", ad)
            return s
        self.session = _sess()       # 页面连接池
        self.img_session = _sess()   # 封面独立池，不占页面连接

    def _ensure_init(self):
        if "hosts" not in self.__dict__:
            self.init("")

    def _fetch(self, path, kind='list'):
        """单 host 优先顺序 fallback；timeout=15，无总时限/拉黑/缓存。"""
        self._ensure_init()
        if not path.startswith("/"):
            p = urllib.parse.urlparse(path)
            path = p.path + (("?" + p.query) if p.query else "")
        self._diag = ["路径：" + path]
        for host in self.hosts:
            try:
                headers = dict(self.headers, Referer=host + "/")
                if host.endswith("xvideos.surf"):
                    req = self.session.post(
                        host + path, json={"action": "fetch_html"},
                        headers=headers, timeout=15, verify=False, stream=True)
                else:
                    req = self.session.get(
                        host + path, headers=headers, timeout=15,
                        verify=False, stream=True)
                with req as rsp:  # 响应必关闭，不占连接池
                    chunks, size = [], 0
                    for c in rsp.iter_content(16384):
                        if c:
                            chunks.append(c)
                            size += len(c)
                        if size > 2500000:
                            break
                        if size > 30000:  # 流式早停：够解析即停，不等尾巴
                            if kind == 'detail' and b"setVideoHLS" in b"".join(chunks[-4:]):
                                break
                            if kind == 'list' and b"".join(chunks).count(b"thumb-block") >= 32:
                                break
                    status = rsp.status_code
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
        return urllib.parse.urljoin(self.host + "/", url)

    def _proxy_pic(self, pic):
        pic = self._abs(pic)
        if not pic.startswith("http"):
            return pic or ""
        try:
            return self.proxyUrl({'type': 'img', 'url': pic})
        except Exception:
            pass
        try:
            proxy = self.getProxyUrl()
        except Exception:
            proxy = ""
        if proxy:
            sep = "&" if "?" in proxy else "?"
            return proxy + sep + "type=img&url=" + urllib.parse.quote(pic, safe="")
        return pic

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
            seen.add(vod_id)
            videos.append({"vod_id": vod_id, "vod_name": title,
                           "vod_pic": self._proxy_pic(pic),
                           "vod_remarks": html.unescape(dm.group(1)).strip() if dm else ""})
        return [v for v in videos if not _AD_RE.search(v.get('vod_name', ''))]

    def _list_result(self, path, pg):
        videos = self._parse_list(self._fetch(path))[:30]
        if not videos:
            return {"list": [self._diag_card()], "page": pg,
                    "pagecount": pg, "limit": 1, "total": 1}
        pagecount = pg + 1 if len(videos) >= 20 else pg
        return {"list": videos, "page": pg, "pagecount": pagecount,
                "limit": len(videos), "total": pagecount * len(videos)}

    def homeContent(self, filter=False):
        return {'class': [{'type_name': n, 'type_id': t}
                          for n, t in self.categories],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        self._ensure_init()
        videos = self._parse_list(self._fetch("/"))[:30]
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
            "vod_pic": self._proxy_pic(pic), "vod_remarks": duration,
            "vod_tag": ",".join(tags[:12]), "vod_content": title,
            "vod_play_from": "$$$".join(n for n, _ in sources),
            "vod_play_url": "$$$".join("#".join(u) for _, u in sources)}]}

    def playerContent(self, flag, id, vipFlags=None):
        self._ensure_init()
        return {"parse": 0, "jx": 0, "url": str(id or ""),
                "header": json.dumps(self.headers)}

    def getDependence(self):
        return ""

    def localProxy(self, param):
        # 封面同步转发：无闸无队列无负缓存，简单有界缓存
        self._ensure_init()
        try:
            if (param or {}).get("type") != "img":
                return [404, "text/plain", "", {}]
            url = (param or {}).get("url", "")
            if isinstance(url, (list, tuple)):
                url = url[0] if url else ""
            url = str(url or "")
            if url.startswith(("http%3A", "https%3A")):
                url = urllib.parse.unquote(url)
            if not url.startswith("http"):
                return [404, "text/plain", "", {}]
            hit = type(self)._img_cache.get(url)
            if hit:
                return [200, hit[0], hit[1], {}]
            with self.img_session.get(
                    url, headers={"User-Agent": self.headers.get("User-Agent", ""),
                                  "Referer": self.host + "/",
                                  "Accept": "image/avif,image/webp,image/*,*/*;q=0.8"},
                    timeout=15, verify=False) as rsp:
                content = rsp.content
                status = rsp.status_code
            if status != 200 or not content:
                return [404, "text/plain", "", {}]
            if content[:3] == b"\xff\xd8\xff":
                ctype = "image/jpeg"
            elif content[:8] == b"\x89PNG\r\n\x1a\n":
                ctype = "image/png"
            elif content[:4] == b"GIF8":
                ctype = "image/gif"
            elif content[:4] == b"RIFF" and content[8:12] == b"WEBP":
                ctype = "image/webp"
            else:
                return [404, "text/plain", "", {}]
            cache = type(self)._img_cache
            cache[url] = (ctype, content)
            while len(cache) > 200:
                cache.pop(next(iter(cache)))
            return [200, ctype, content, {}]
        except Exception:
            return [404, "text/plain", "", {}]

    def isVideoFormat(self, url):
        return bool(re.search(r"\.(m3u8|mp4)(\?|$)", str(url), re.I))

    def manualVideoCheck(self):
        return False

    def action(self, *args):
        return ""

    def destroy(self):
        pass
