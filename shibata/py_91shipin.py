# -*- coding: utf-8 -*-
"""91视频（91porna 系） TVBox / 影视仓 Python 源（91porna 国内镜像 /comic/ 结构）。

极简请求层（照 GitHub 成熟 py 源的单 host 写法）：
- 单 host 优先：ext 或默认大陆 .cc 镜像为唯一主 host；本次请求失败
  才顺序试下一个候选，下次请求仍从主 host 开始。无拉黑/冷却/负缓存/
  好域名/熔断等跨请求状态机，无预取/竞速/后台线程/封面闸。
- timeout=15 宽松，无总时限 deadline、无镜像预算；分类一次请求出列表，
  homeContent 秒回静态分类不抓站，playerContent 直接 parse:0 不探测。
- 每次响应必关闭（with），页面 Session 连接池 pool_block=False；
  类级状态只有有界小 dict（卡片 150，满则清空），无无限增长。
- 封面直出不进 Python：列表封面全在 pic.hfdqcn.cn，为 AES 密文
  （octet-stream），明文变体逐一实测皆无（同路径 new/image 密文、
  .webp 密文、expose.eisees.com 无 auth 返回空、缩略图参数仍密文）；
  唯一明文是详情页 og:image 的 expose 带 auth= 签名 + 爬虫 UA，
  列表页不下发该签名且不可推导。故列表加密封面 vod_pic 置空占位，
  详情抓到 og 明文时直链直出（@User-Agent 后缀），绝不 localProxy
  解密占壳线程（旧版每分类 23 张 proxy 封面洪水把分类拖慢 3-7 倍）。
- 列表减半至 12 条/页；分类/列表/详情只留必要字段。
- 播放 POST /api/videos/{id}/playback 取 data.streams.main（m3u8）
  + data.cdn 鉴权头；详情数字 id 有卡片信息时免抓详情页直调播放接口。

ext 示例：字符串域名 "https://thu.taxjmxznkl.cc"，或
{"host": "https://镜像"} / {"hosts": ["https://镜像1"], "cookie": ""}
成人站点，仅供成年用户在当地法律允许的范围内使用。
"""

import html
import json
import re
import sys
import urllib.parse

sys.path.append('..')
from base.spider import Spider

try:
    import urllib3
    urllib3.disable_warnings()
except Exception:
    pass

_AD_RE = re.compile(
    r'(广告|推广|棋牌|博彩|赌场|彩票|开户|注册送|下载APP|下载app|官方网址'
    r'|最新地址|防走失|点击进入|福利群|加微信|加QQ|telegram|电报群)', re.I)

_CATEGORIES = [
    ("v:play", "91视频"),
    ("v:new_update", "最新更新"),
    ("v:now_month_hot", "热门排行榜"),
    ("v:original", "国产原创"),
    ("av", "日本AV"),
    ("r:1:theme", "多P群交"),
    ("r:12:theme", "无码解放"),
    ("r:5:theme", "中文字幕"),
    ("r:6:theme", "制服诱惑"),
    ("r:107:tag", "黑人专区"),
    ("r:7:theme", "SM调教"),
    ("k:国产", "国产"),
    ("k:自拍", "自拍"),
    ("k:探花", "探花"),
    ("k:传媒", "传媒"),
    ("k:主播", "主播"),
    ("k:网红", "网红"),
    ("k:学生", "学生"),
    ("k:人妻", "人妻"),
    ("k:熟女", "熟女"),
    ("k:丝袜", "丝袜"),
    ("k:巨乳", "巨乳"),
    ("k:户外", "户外"),
    ("k:偷拍", "偷拍"),
    ("k:情侣", "情侣"),
    ("k:少妇", "少妇"),
    ("k:御姐", "御姐"),
    ("k:女仆", "女仆"),
    ("k:剧情", "剧情"),
]

_LEGACY_TID = {}


class Spider(Spider):
    name = "91视频"
    # 大陆 .cc 镜像：第一个是主 host，其余仅本次请求失败时顺序试
    _default_hosts = ["https://thu.taxjmxznkl.cc",
                      "https://thu.mpivzdvwqk.cc",
                      "https://thu.usjbnjokx.cc"]
    hosts = list(_default_hosts)
    host = hosts[0]
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Linux; Android 13; Pixel 7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Mobile Safari/537.36"
        ),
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
        "Referer": hosts[0] + "/",
    }
    header = headers
    # 类级状态仅此几项且全部有界：满则清空，不记失败、不记域名状态
    _sess = None           # 页面 Session
    _cards = {}            # vod_id -> (标题, 原始封面)，上限 150
    _play_headers = {}     # 最近一次播放的 CDN 鉴权头
    _play_by_url = {}      # m3u8 url -> 鉴权头，上限 16

    def getName(self):
        return "91视频"

    @staticmethod
    def _norm_host(h):
        h = str(h or "").strip().rstrip("/")
        if h and not h.startswith(("http://", "https://")):
            if re.match(r'^[A-Za-z0-9.-]+(?::\d+)?(?:/.*)?$', h):
                h = "https://" + h
            else:
                return ""
        return h

    def init(self, extend=""):
        try:
            super().init(extend)
        except Exception:
            pass
        # 只定本次实例的 host 顺序，不读写任何类级域名状态：
        # 壳每请求重建实例/重 init 也不会把顺序改乱
        self.hosts = list(type(self)._default_hosts)
        self.headers = dict(type(self).headers)
        self.header = self.headers
        ext_hosts, cookie = [], ""
        try:
            cfg = extend
            if isinstance(cfg, str) and cfg.strip().startswith(("{", "[")):
                try:
                    cfg = json.loads(cfg)
                except Exception:
                    pass
            if isinstance(cfg, dict):
                raw = (cfg.get("hosts") or cfg.get("host")
                       or cfg.get("ext") or cfg.get("url") or "")
                cookie = str(cfg.get("cookie") or "")
            elif isinstance(cfg, (list, tuple)):
                raw = list(cfg)
            else:
                raw = cfg
            if isinstance(raw, str):
                raw = re.split(r'[\s,;]+', raw.strip()) if raw.strip() else []
            for h in raw or []:
                h = self._norm_host(h)
                if h and h not in ext_hosts:
                    ext_hosts.append(h)
        except Exception:
            ext_hosts, cookie = [], ""
        if ext_hosts:
            self.hosts = ext_hosts + [h for h in self.hosts
                                      if h not in ext_hosts]
        self.host = self.hosts[0]
        self.headers["Referer"] = self.host + "/"
        if cookie:
            self.headers["Cookie"] = cookie

    # ---------- 请求：单 host 优先，失败顺序试下一个，无状态 ----------
    def _make_session(self, maxsize):
        import requests
        sess = requests.Session()
        try:
            from requests.adapters import HTTPAdapter
            # pool_block=False：池满直接新建连接，永不排队等池
            adapter = HTTPAdapter(pool_connections=maxsize,
                                  pool_maxsize=maxsize,
                                  max_retries=0, pool_block=False)
            sess.mount("https://", adapter)
            sess.mount("http://", adapter)
        except Exception:
            pass
        shell = getattr(self, "session", None)
        try:
            if shell is not None and getattr(shell, "proxies", None):
                sess.proxies = dict(shell.proxies)
        except Exception:
            pass
        return sess

    def _page_session(self):
        cls = type(self)
        if cls._sess is None:
            cls._sess = self._make_session(4)
        return cls._sess


    @staticmethod
    def _valid_page(text):
        if not text or len(text) <= 5000:
            return False
        low = text.lower()
        if "just a moment" in low or "cf-challenge" in low:
            return False
        return ("video_key=" in text or "videoId" in text
                or "_detail_" in text or "/comic/" in text)

    def _fetch(self, path):
        """一次请求出页面：主 host 失败才试下一个候选，timeout=15，
        无总时限；失败不记录，下次仍从主 host 开始。"""
        sess = self._page_session()
        for host in self.hosts:
            try:
                with sess.get(host + path,
                              headers=dict(self.headers,
                                           Referer=host + "/"),
                              timeout=15, verify=False,
                              proxies=sess.proxies or None) as rsp:
                    text = (rsp.content.decode("utf-8", "ignore")
                            if rsp.status_code == 200 else "")
            except Exception:
                continue
            if self._valid_page(text):
                return text
        return ""

    def _playback(self, video_id, referer_path):
        """POST /api/videos/{id}/playback 取 m3u8 + CDN 鉴权头，
        主 host 失败顺序试下一个，timeout=15，无总时限。"""
        sess = self._page_session()
        for host in self.hosts:
            try:
                with sess.post(
                        host + "/api/videos/%s/playback" % video_id,
                        json={},
                        headers=dict(self.headers,
                                     Referer=host + referer_path),
                        timeout=15, verify=False,
                        proxies=sess.proxies or None) as rsp:
                    data = (json.loads(rsp.content.decode(
                        "utf-8", "ignore")) or {}).get("data") or {}
            except Exception:
                continue
            streams = data.get("streams") or {}
            url = streams.get("main") or streams.get("hevc") or ""
            if not url.startswith("http"):
                continue
            headers = {"User-Agent": self.headers["User-Agent"],
                       "Referer": host + "/"}
            cdn = data.get("cdn") or {}
            if cdn.get("authKey") and cdn.get("authValue"):
                headers[cdn["authKey"]] = cdn["authValue"]
                if cdn.get("app"):
                    headers["x-cdn-app"] = cdn["app"]
            cls = type(self)
            cls._play_headers = headers
            if len(cls._play_by_url) >= 16:
                cls._play_by_url.clear()
            cls._play_by_url[url] = headers
            return url, headers
        return "", {}

    # ---------- 封面：直出不进 Python，绝不 localProxy 解密 ----------
    def _fix_url(self, url):
        url = html.unescape(str(url or "")).strip()
        if url.startswith("//"):
            return "https:" + url
        if url.startswith("/"):
            return self.host + url
        return url

    def _direct_pic(self, pic):
        """明文图直链直出让壳加载；加密图床（*.hfdqcn.cn 密文、
        expose 无 auth 返回空）无明文变体，置空占位，不让壳白抓
        55KB 密文、更不进 Python 解密。详情 og:image 的 expose
        带 auth= 签名时配爬虫 UA 后缀即明文 JPEG，直出。"""
        pic = self._fix_url(pic)
        if not pic.startswith("http"):
            return ""
        p = urllib.parse.urlparse(pic)
        if p.netloc.endswith("hfdqcn.cn"):
            return ""
        if p.netloc == "expose.eisees.com":
            if "auth=" in p.query:
                return pic + "@User-Agent=facebookexternalhit/1.1"
            return ""
        return pic

    def localProxy(self, param):
        # 封面已直出/占位，Python 不再代理解密任何图片
        return [404, "text/plain", "", {}]

    # ---------- 列表解析 ----------
    def _parse_cards(self, page):
        """卡片：<a href="/comic/index/detail?video_key=ID">
        <img data-src="封面" alt="标题"> 时长 </a> <h3>标题</h3>"""
        videos, seen = [], set()
        levels = [
            re.compile(
                r'href="/comic/index/(detail|avdetail)\?video_key=([A-Za-z0-9]+)"'
                r'[^>]*>\s*(?:<[^>]+>\s*)*?'
                r'<img[^>]+data-src="([^"]+)"[^>]*alt="([^"]*)"', re.S),
            re.compile(
                r'href="/comic/index/(detail|avdetail)\?video_key=([A-Za-z0-9]+)"'
                r'[^>]*>\s*(?:<[^>]+>\s*)*?'
                r'<img[^>]+src="(https?://[^"]+)"[^>]*alt="([^"]*)"', re.S),
        ]
        for pattern in levels:
            for m in pattern.finditer(page or ""):
                kind, key, pic, title = m.groups()
                vod_id = key if kind == "detail" else "av:" + key
                title = html.unescape(title).strip()
                if vod_id in seen or not title or _AD_RE.search(title):
                    continue
                seen.add(vod_id)
                cards = type(self)._cards
                if len(cards) >= 150:
                    cards.clear()
                cards[vod_id] = (title, self._fix_url(pic))
                dm = re.search(r'(\d{1,2}:\d{2}(?::\d{2})?)',
                               page[m.end():m.end() + 600])
                item = {"vod_id": vod_id, "vod_name": title,
                        "vod_pic": self._direct_pic(pic)}
                if dm:
                    item["vod_remarks"] = dm.group(1)
                videos.append(item)
                if len(videos) >= 12:  # 列表减半：23/24 -> 12
                    return videos
            if len(videos) >= 5:
                return videos
        if not videos:
            for m in re.finditer(
                    r'href="/comic/index/(detail|avdetail)\?video_key='
                    r'([A-Za-z0-9]+)"[^>]*>.*?<h3[^>]*>([^<]+)</h3>',
                    page or "", re.S):
                kind, key, title = m.groups()
                vod_id = key if kind == "detail" else "av:" + key
                title = html.unescape(title).strip()
                if vod_id in seen or not title or _AD_RE.search(title):
                    continue
                seen.add(vod_id)
                videos.append({"vod_id": vod_id, "vod_name": title,
                               "vod_pic": ""})
                if len(videos) >= 12:
                    break
        return videos

    def _diag_card(self):
        return {
            "vod_id": "diag",
            "vod_name": "⚠ 91视频 加载失败，点开看说明",
            "vod_pic": "",
            "vod_remarks": "网络连不上镜像",
        }

    def _list_result(self, videos, pg, page=""):
        pagecount, total = pg, 0
        m = re.search(r'data-rec-total="(\d+)"', page or "")
        if m:
            total = int(m.group(1))
        pages = [int(x) for x in re.findall(
            r'href="[^"]*(?:[?&]|&amp;)page=(\d+)', page or "")]
        if pages:
            pagecount = max(max(pages), pg)
        limit = len(videos) or 12
        if not total:
            total = (pagecount - 1) * limit + len(videos) if videos else 0
        return {"list": videos, "page": pg, "pagecount": pagecount,
                "limit": limit, "total": total}

    def _category_path(self, tid, pg):
        tid = _LEGACY_TID.get(tid, tid)
        if tid == "av":
            return "/comic/index/av" + ("?page=%d" % pg if pg > 1 else "")
        if tid.startswith("v:"):
            return ("/comic/index/video?category=%s&page=%d"
                    % (tid[2:], pg))
        if tid.startswith("r:"):
            parts = tid.split(":")
            return ("/comic/av/relvideo?model=%s&type=%s&order=week&page=%d"
                    % (parts[1], parts[2], pg))
        key = tid[2:] if tid.startswith("k:") else tid
        return ("/comic/index/search?keyword=%s&page=%d"
                % (urllib.parse.quote(key), pg))

    # ---------- TVBox 接口 ----------
    def homeContent(self, filter=False):
        # 静态分类秒回不抓站，推荐走 homeVideoContent
        return {"class": [{"type_id": t, "type_name": n}
                          for t, n in _CATEGORIES]}

    def homeVideoContent(self):
        page = self._fetch("/comic/index/video?category=play&page=1")
        videos = self._parse_cards(page)
        return {"list": videos or [self._diag_card()]}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        try:
            pg = max(int(pg), 1)
        except Exception:
            pg = 1
        if str(tid) == "av" and pg > 1:
            # /comic/index/av 为聚合页无分页，翻页走各 AV 主题分类
            return {"list": [], "page": pg, "pagecount": pg - 1,
                    "limit": 12, "total": 12}
        page = self._fetch(self._category_path(str(tid), pg))
        videos = self._parse_cards(page)
        if not videos:
            return self._list_result([self._diag_card()], pg, page)
        return self._list_result(videos, pg, page)

    def searchContent(self, key, quick=False, pg='1'):
        try:
            pg = max(int(pg), 1)
        except Exception:
            pg = 1
        page = self._fetch("/comic/index/search?keyword=%s&page=%d"
                           % (urllib.parse.quote(str(key)), pg))
        videos = self._parse_cards(page)
        if not videos and not page:
            return self._list_result([self._diag_card()], pg, page)
        return self._list_result(videos, pg, page)

    def _detail_one(self, vod_id):
        if vod_id.startswith("diag"):
            card = self._diag_card()
            card.update({"vod_play_from": "",
                         "vod_content": ("本次请求主镜像与候选镜像都未"
                                         "返回页面。返回重新进入分类即会"
                                         "从主镜像重试；持续失败多为当前"
                                         "网络拦截镜像域名或镜像已更换，"
                                         "可换网络或更新接口 ext。"),
                         "vod_play_url": "打开镜像首页$" + self.host + "/"})
            return card
        if vod_id.startswith("av:"):
            path = "/comic/index/avdetail?video_key=" + vod_id[3:]
        else:
            path = "/comic/index/detail?video_key=" + vod_id
        title, pic = vod_id, ""
        video_id = vod_id if vod_id.isdigit() else ""
        # 数字 id 且卡片信息足够：video_key==videoId，免抓详情页
        # 直调播放接口；失败再落到下面抓详情页确认后重试
        card = type(self)._cards.get(vod_id) if video_id else None
        if card:
            title, pic = card
            url, _ = self._playback(video_id, path)
            if url:
                return {"vod_id": vod_id, "vod_name": title,
                        "vod_pic": self._direct_pic(pic),
                        "vod_play_from": "91视频",
                        "vod_play_url": "HLS$" + url}
        page = self._fetch(path)
        m = re.search(r"videoId\s*=\s*'(\d+)'", page)
        if m:
            video_id = m.group(1)
        m = re.search(r"const _detail_ = (\{.*?\})\s*\n", page, re.S)
        if m:
            try:
                detail = json.loads(m.group(1))
                title = detail.get("title") or title
                pic = detail.get("poster") or pic
            except Exception:
                pass
        if title == vod_id:
            m = re.search(
                r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"',
                page)
            if m:
                title = html.unescape(m.group(1)).strip()
        m = re.search(
            r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"',
            page)
        if m:
            og = html.unescape(m.group(1))
            # og 明文（expose+auth）优先于加密 poster
            if "auth=" in og or not pic:
                pic = og
        url, _ = self._playback(video_id, path) if video_id else ("", {})
        remarks = "" if url else "播放接口未返回直链"
        item = {
            "vod_id": vod_id,
            "vod_name": title,
            "vod_pic": self._direct_pic(pic),
            "vod_play_from": "91视频",
            "vod_play_url": ("HLS$" + url) if url
                            else ("播放$" + self.host + path),
        }
        if remarks:
            item["vod_remarks"] = remarks
            item["vod_content"] = remarks
        return item

    def detailContent(self, ids=None):
        if isinstance(ids, str):
            ids = [ids]
        return {"list": [self._detail_one(str(i)) for i in (ids or [])
                         if str(i)]}

    def playerContent(self, flag, id, vipFlags=None):
        # 直链已由播放接口带鉴权下发，不探测 m3u8，直接 parse:0
        play_id = str(id or "")
        if ".m3u8" in play_id or ".mp4" in play_id:
            headers = (type(self)._play_by_url.get(play_id)
                       or type(self)._play_headers
                       or {"User-Agent": self.headers["User-Agent"],
                           "Referer": self.host + "/"})
            return {"parse": 0, "playUrl": "", "url": play_id,
                    "header": json.dumps(headers)}
        return {"parse": 1, "playUrl": "", "url": play_id,
                "header": json.dumps(self.headers)}

    def getDependence(self):
        return ""

    def isVideoFormat(self, url):
        return bool(re.search(r"\.(m3u8|mp4|flv|mkv|avi|ts|mpg)(\?|$)",
                              str(url), re.I))

    def manualVideoCheck(self):
        return False

    def action(self, *args):
        return ""

    def destroy(self):
        pass
