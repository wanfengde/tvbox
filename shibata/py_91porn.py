# -*- coding: utf-8 -*-
"""91porn TVBox / 影视仓 Python 源。

按用户规矩做：真浏览器请求头 + 验证页识别换域名、分类齐全、
页面缓存 + 记住可用域名 + 短超时，加载尽量快。

ext 可传域名串（排第一，如 "https://91porna.com"），或 JSON / dict：
{"host": "https://91porna.com"} / {"hosts": ["https://你的镜像域名"], "cookie": "..."}
站点为成人站点，仅供成年用户在当地法律允许的范围内使用。
游客每天有观看次数上限，源里不做绕过；带自己账号的 cookie 可提高上限。
"""

import html
import json
import re
import threading
import time
import urllib.parse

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
    hosts = ["https://91porna.com", "https://91pornd.com", "https://91porn.com", "https://www.91porn.com"]
    header = {
        "User-Agent": (
            "Mozilla/5.0 (Linux; Android 13; Pixel 7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Mobile Safari/537.36"
        ),
        "Referer": "https://91porn.com/",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate",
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
    # 类级状态（照 chigua51_v12）：_C 页面缓存 / _B 坏域名拉黑至 / _G 可用域名 / _SE 共享 session
    _C = {}
    _B = {}
    _G = ""
    _SE = None
    _L = threading.Lock()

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
        # 实例副本，避免改动类级 hosts/header
        self.hosts = list(type(self).hosts)
        self.host = self.hosts[0]
        self.header = dict(type(self).header)
        # extend 三种形态：域名串 / dict / JSON 串；ext 域名排第一
        cfg = {}
        try:
            if isinstance(extend, dict):
                cfg = extend
            elif isinstance(extend, str) and extend.strip().startswith("{"):
                cfg = json.loads(extend)
            elif isinstance(extend, str) and extend.strip():
                cfg = {"host": extend.strip()}
        except Exception:
            cfg = {}
        if isinstance(cfg, dict):
            hosts = cfg.get("hosts") or (
                [cfg["host"]] if cfg.get("host") else [])
            if isinstance(hosts, str):
                hosts = [hosts]
            norm = []
            for h in hosts or []:
                h = str(h).strip().rstrip("/")
                if not h:
                    continue
                if not h.startswith(("http://", "https://")):
                    h = "https://" + h
                if h not in norm:
                    norm.append(h)
            if norm:
                self.hosts = norm + [h for h in self.hosts if h not in norm]
                self.host = self.hosts[0]
                self.header["Referer"] = self.host + "/"
            if cfg.get("cookie"):
                base = self.header.get("Cookie", "")
                self.header["Cookie"] = (
                    base + "; " + str(cfg["cookie"]) if base
                    else str(cfg["cookie"]))
        # 类级共享 session（照 chigua51_v12）
        try:
            import requests
            with type(self)._L:
                if type(self)._SE is None:
                    type(self)._SE = requests.Session()
            self.session = type(self)._SE
        except Exception:
            self.session = None

    # ---------- 请求：照 chigua51_v12 的 _fetch 模式 ----------
    # 总时限 6 秒、单请求 timeout(1, ≤2.5)、stream 读取、
    # 30 分钟缓存、坏域名 60 秒拉黑(类级)、类级记住可用域名。
    def _fetch(self, path):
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
        with C._L:
            hit = C._C.get(path)
        if hit and time.time() - hit[0] < 1800:
            return hit[1]
        hs = list(self.hosts)
        if C._G in hs:
            hs.remove(C._G)
            hs.insert(0, C._G)
        now = time.time()
        hs.sort(key=lambda h: 1 if C._B.get(h, 0) > now else 0)
        dl = time.time() + 6
        tried = set()
        i = 0
        while i < len(hs) and len(tried) < 8:
            host = hs[i]
            i += 1
            if host in tried:
                continue
            tried.add(host)
            rem = dl - time.time()
            if rem < 1:
                break
            try:
                r = self.session.get(
                    host + path,
                    headers=dict(self.header, Referer=host + "/"),
                    timeout=(1, max(.8, min(2.5, rem - .5))),
                    verify=False, stream=True)
                try:
                    if r.status_code != 200:
                        raise ValueError("status %s" % r.status_code)
                    ch = []
                    sz = 0
                    for c in r.iter_content(65536):
                        if c:
                            ch.append(c)
                            sz += len(c)
                        if time.time() > dl or sz > 1500000:
                            break
                    final = r.url or ""
                finally:
                    r.close()
                tx = b"".join(ch).decode("utf-8", "ignore")
                low = tx.lower()
                # 国内域名常是 JS 跳转小页：把目标域名提到下一个试，
                # 跳转页本身拉黑 60 秒（成功后目标域名会被 _G 记住）
                if (len(tx) < 2000 and "viewkey" not in low
                        and ("加载" in tx or "location" in low)):
                    m = re.search(
                        r"""(?:href\s*=|location(?:\.href)?\s*=)\s*["']"""
                        r"""(https?://[^"'/]+)""", tx)
                    if m:
                        target = m.group(1).rstrip("/")
                        if target not in tried:
                            if target in hs:
                                hs.remove(target)
                            hs.insert(i, target)
                            if target not in self.hosts:
                                if "hosts" not in self.__dict__:
                                    self.hosts = list(self.hosts)
                                self.hosts.insert(0, target)
                        raise ValueError("redirect page from " + host)
                if not (len(tx) > 500
                        and "just a moment" not in low[:4000]
                        and "cf-challenge" not in low[:4000]
                        and "attention required" not in low[:4000]
                        and "verify you are human" not in low[:4000]
                        and ("viewkey" in low or "strencode" in low)):
                    raise ValueError("unexpected page from " + host)
                good = host
                m = re.match(r"(https?://[^/]+)", final)
                if m:
                    good = m.group(1)
                with C._L:
                    C._G = good
                    C._B.pop(host, None)
                    C._B.pop(good, None)
                    C._C[path] = (time.time(), tx)
                if good not in self.hosts:
                    if "hosts" not in self.__dict__:
                        self.hosts = list(self.hosts)
                    self.hosts.insert(0, good)
                self.host = good
                if "header" not in self.__dict__:
                    self.header = dict(self.header)
                self.header["Referer"] = good + "/"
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
    def homeContent(self, filter=False):
        return {'class': [{'type_name': n, 'type_id': t} for n, t in self.categories], 'filters': {}, 'list': []}
    def homeVideoContent(self):
        try:
            return {"list": self._parse_list(self._fetch("/index.php"))}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg, filter, extend):
        args = (tid, pg, filter, extend)
        tid = str(args[0]) if args else "ori"
        try:
            pg = max(int(args[1]), 1) if len(args) > 1 else 1
        except Exception:
            pg = 1
        return self._list_result(self._category_path(tid, pg), pg)

    def searchContent(self, key, quick, pg='1'):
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

    def detailContent(self, ids):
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

    def playerContent(self, flag, id, vipFlags):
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
