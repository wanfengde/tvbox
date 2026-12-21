# -*- coding: utf-8 -*-
"""91视频（91porna 系）TVBox / 影视仓 Python 源。

按 91porna 真实结构解析（2026-12-21 真站实测）：
- 国内镜像优先：core.zfkdappyks.cc（大陆随机 .cc 镜像，实测最快），
  其次 91porna.com 主域；镜像挂了自动从 91pornd.com 入口页发现新镜像
- 列表：/comic/index/video?category=play|new_update|original|now_month_hot
        /comic/index/av、/comic/av/relvideo?model=&type=theme|tag
        搜索 /comic/index/search?keyword=&page=
- 详情：/comic/index/detail?video_key=数字、/comic/index/avdetail?video_key=字母
- 播放：POST /api/videos/{videoId}/playback -> data.streams.main（m3u8，
  auth_key 已带在 URL 里）+ data.cdn 鉴权头（x-cdn-auth / x-cdn-app）
- 真浏览器请求头 + 验证页换域名 + 30 分钟缓存（类级）+ 广告标题过滤
- 请求层照 51吃瓜 _fetch 模式：总时限 6 秒、单请求 timeout(1, 2.5)、
  stream 读取、坏域名类级拉黑 60 秒、类级记住可用域名优先

ext 示例：字符串域名 "https://core.zfkdappyks.cc"（排第一），或
{"host": "https://镜像"} / {"hosts": ["https://镜像1"], "cookie": ""}
成人站点，仅供成年用户在当地法律允许的范围内使用。
"""

import html
import json
import re
import sys
import threading
import time
import urllib.parse

sys.path.append('..')
try:
    from base.spider import Spider as _BaseSpider
except Exception:
    class _BaseSpider(object):
        def init(self, extend=""):
            pass


_AD_RE = re.compile(
    r'(广告|推广|棋牌|博彩|赌场|彩票|开户|注册送|下载APP|下载app|官方网址'
    r'|最新地址|防走失|点击进入|福利群|加微信|加QQ|telegram|电报群)', re.I)

# 分类：(type_id, type_name)；v=站点分类 av=日本AV r=AV主题 k=关键词搜索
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


class Spider(_BaseSpider):
    name = "91视频"
    # 国内镜像排第一（实测播放接口 0.8 秒，主域 9.5 秒）
    _default_hosts = ["https://core.zfkdappyks.cc", "https://91porna.com"]
    hosts = list(_default_hosts)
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
        "Referer": hosts[0] + "/",
    }
    # 类级状态：壳重建实例也不丢（照 51吃瓜 _C/_B/_G/_SE/_L）
    _cache = {}            # path -> (时间戳, 页面文本)，30 分钟
    _cache_ttl = 1800
    _bad_hosts = {}        # 域名 -> 拉黑到期时间戳（60 秒）
    _good_host = ""        # 最近验证可用的域名，优先试
    _last_discover = 0
    _session_obj = None
    _lock = threading.Lock()
    _play_headers = {}

    def getName(self):
        return self.name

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
        # 实例副本，避免改类级默认 hosts/header 串到其他实例
        self.hosts = list(type(self)._default_hosts)
        self.host = self.hosts[0]
        self.header = dict(type(self).header)
        ext_hosts, cookie = [], ""
        try:
            cfg = extend
            if isinstance(cfg, str):
                cfg = cfg.strip()
                if cfg.startswith(("{", "[")):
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
                raw = cfg  # 字符串域名，如 https://core.zfkdappyks.cc
            if isinstance(raw, str):
                raw = re.split(r'[\s,;]+', raw.strip()) if raw.strip() else []
            for h in raw or []:
                h = self._norm_host(h)
                if h and h not in ext_hosts:
                    ext_hosts.append(h)
        except Exception:
            ext_hosts, cookie = [], ""
        if ext_hosts:
            # ext 域名排第一，其后跟默认域名（去重）
            self.hosts = ext_hosts + [h for h in self.hosts
                                      if h not in ext_hosts]
            self.host = self.hosts[0]
            # ext 未被拉黑时记为类级可用域名，确保 _fetch 也先试它；
            # 若它刚失败被拉黑 60 秒，则保留上次可用域名优先，不硬撞
            with type(self)._lock:
                if type(self)._bad_hosts.get(ext_hosts[0], 0) <= time.time():
                    type(self)._good_host = ext_hosts[0]
        self.header["Referer"] = self.host + "/"
        if cookie:
            self.header["Cookie"] = cookie

    # ---------- 请求（照 51吃瓜 _fetch 模式） ----------
    def _session(self):
        cls = type(self)
        if cls._session_obj is None:
            import requests
            with cls._lock:
                if cls._session_obj is None:
                    cls._session_obj = requests.Session()
        return cls._session_obj

    def _ordered_hosts(self):
        """ext/默认顺序为底，类级可用域名排第一，拉黑中的域名排最后。"""
        cls = type(self)
        hs = []
        for h in list(getattr(self, "hosts", None) or cls._default_hosts):
            if h and h not in hs:
                hs.append(h)
        good = cls._good_host
        if good:
            if good in hs:
                hs.remove(good)
            hs.insert(0, good)
        now = time.time()
        hs.sort(key=lambda h: 1 if cls._bad_hosts.get(h, 0) > now else 0)
        return hs

    def _mark_good(self, host):
        cls = type(self)
        with cls._lock:
            cls._good_host = host
            cls._bad_hosts.pop(host, None)
        self.host = host
        self.header["Referer"] = host + "/"

    def _mark_bad(self, host):
        cls = type(self)
        with cls._lock:
            cls._bad_hosts[host] = time.time() + 60
            if cls._good_host == host:
                cls._good_host = ""

    def _fetch_once(self, url, deadline, referer=""):
        """单请求 timeout(1, 2.5)（临近总时限时收紧读超时），stream 读取。
        返回 (状态码, 文本)。不用壳 fetch（无超时会转圈挂起）。"""
        rem = deadline - time.time()
        read = max(0.8, min(2.5, rem - 0.5))
        headers = dict(self.header)
        if referer:
            headers["Referer"] = referer
        rsp = self._session().get(url, headers=headers,
                                  timeout=(1, read), verify=False,
                                  stream=True)
        try:
            chunks, size = [], 0
            for chunk in rsp.iter_content(65536):
                if chunk:
                    chunks.append(chunk)
                    size += len(chunk)
                if size > 1500000 or time.time() > deadline:
                    break
            return rsp.status_code, b"".join(chunks).decode("utf-8", "ignore")
        finally:
            rsp.close()

    @staticmethod
    def _valid_page(status, text):
        if status != 200 or not text or len(text) <= 5000:
            return False
        low = text.lower()
        if any(k in low for k in ("just a moment", "cf-challenge",
                                  "attention required",
                                  "verify you are human")):
            return False
        return "video_key=" in text or "91porn" in low

    def _discover_hosts(self, deadline):
        """现有域名全挂时，从永久入口 91pornd.com 抓最新国内镜像。
        每小时最多自动找一次，且必须在本次总时限内完成。"""
        cls = type(self)
        now = time.time()
        if now - cls._last_discover < 3600 or deadline - now < 1.5:
            return []
        cls._last_discover = now
        try:
            _, page = self._fetch_once("https://91pornd.com/", deadline)
        except Exception:
            return []
        found = []
        for m in re.finditer(
                r'https://([a-z0-9.-]+\.cc)(?:/comic/index/(?:av|video))',
                page or ""):
            cand = "https://" + m.group(1)
            if cand not in found and cand not in self.hosts:
                found.append(cand)
        for cand in found[:4]:
            if deadline - time.time() < 1:
                break
            try:
                status, page = self._fetch_once(
                    cand + "/comic/index/video?category=play",
                    deadline, referer=cand + "/")
            except Exception:
                self._mark_bad(cand)
                continue
            if self._valid_page(status, page) and "video_key=" in page:
                self.hosts = [cand] + [h for h in self.hosts if h != cand]
                self._mark_good(cand)
                return [cand]
            self._mark_bad(cand)
        return []

    def _fetch(self, path):
        """总时限 6 秒：缓存(30分钟) -> 可用域名优先 -> 逐域名试，
        坏域名拉黑 60 秒排最后；全挂且时限内有余量才发现新镜像。
        全失败时返回过期缓存（有的话），否则空串，不抛错挂起。"""
        cls = type(self)
        with cls._lock:
            hit = cls._cache.get(path)
        if hit and time.time() - hit[0] < cls._cache_ttl:
            return hit[1]
        deadline = time.time() + 6

        def attempt(hosts):
            for host in hosts:
                if deadline - time.time() < 1:
                    break
                try:
                    status, text = self._fetch_once(
                        host + path, deadline, referer=host + "/")
                except Exception:
                    self._mark_bad(host)
                    continue
                if self._valid_page(status, text):
                    self._mark_good(host)
                    with cls._lock:
                        cls._cache[path] = (time.time(), text)
                    return text
                self._mark_bad(host)
            return None

        hosts = self._ordered_hosts()
        # 域名全在拉黑中：先给发现新镜像一个机会，别把时限耗在重试坏域名上
        if hosts and all(cls._bad_hosts.get(h, 0) > time.time()
                         for h in hosts):
            adopted = self._discover_hosts(deadline)
            if adopted:
                hosts = self._ordered_hosts()
        text = attempt(hosts)
        if text is None and deadline - time.time() >= 1.5:
            adopted = self._discover_hosts(deadline)
            if adopted:
                text = attempt(adopted)
        if text is not None:
            return text
        return hit[1] if hit else ""

    # ---------- 列表解析 ----------
    def _parse_cards(self, page):
        """卡片结构：<a href="/comic/index/detail?video_key=ID">
        <img data-src="封面" alt="标题"> 时长 </a> <h3>标题</h3>"""
        videos, seen = [], set()
        pattern = re.compile(
            r'href="/comic/index/(detail|avdetail)\?video_key=([A-Za-z0-9]+)"'
            r'[^>]*>\s*(?:<[^>]+>\s*)*?'
            r'<img[^>]+data-src="([^"]+)"[^>]*alt="([^"]*)"',
            re.S)
        for m in pattern.finditer(page or ""):
            kind, key, pic, title = m.groups()
            vod_id = key if kind == "detail" else "av:" + key
            title = html.unescape(title).strip()
            if vod_id in seen or not title or _AD_RE.search(title):
                continue
            seen.add(vod_id)
            block = page[m.end():m.end() + 600]
            dm = re.search(r'(\d{1,2}:\d{2}(?::\d{2})?)', block)
            videos.append({
                "vod_id": vod_id,
                "vod_name": title,
                "vod_pic": html.unescape(pic),
                "vod_remarks": dm.group(1) if dm else "",
            })
        return videos

    def _list_result(self, videos, pg):
        return {
            "list": videos,
            "page": pg,
            "pagecount": 9999 if videos else pg,
            "limit": len(videos) or 30,
            "total": 999999 if videos else 0,
        }

    def _category_path(self, tid, pg):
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
        return {'class': [{'type_id': t, 'type_name': n} for t, n in _CATEGORIES], 'filters': {}, 'list': []}
    def homeVideoContent(self):
        try:
            return {"list": self._parse_cards(
                self._fetch("/comic/index/video?category=play&page=1"))}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            pg = max(int(pg), 1)
        except Exception:
            pg = 1
        try:
            videos = self._parse_cards(
                self._fetch(self._category_path(str(tid), pg)))
        except Exception:
            videos = []
        return self._list_result(videos, pg)

    def searchContent(self, key, quick, pg='1'):
        try:
            pg = max(int(pg), 1)
        except Exception:
            pg = 1
        path = ("/comic/index/search?keyword=%s&page=%d"
                % (urllib.parse.quote(str(key)), pg))
        try:
            videos = self._parse_cards(self._fetch(path))
        except Exception:
            videos = []
        return self._list_result(videos, pg)

    def _playback(self, video_id, referer_path):
        """POST /api/videos/{id}/playback 取 m3u8 直链 + CDN 鉴权头。
        同 _fetch：总时限 6 秒、单请求 timeout(1, 2.5)、可用域名优先。
        播放接口失败不拉黑域名（页面可能仍可用）。"""
        deadline = time.time() + 6
        for host in self._ordered_hosts():
            rem = deadline - time.time()
            if rem < 1:
                break
            try:
                rsp = self._session().post(
                    host + "/api/videos/%s/playback" % video_id,
                    json={},
                    headers=dict(self.header, Referer=host + referer_path),
                    timeout=(1, max(0.8, min(2.5, rem - 0.5))),
                    verify=False)
                data = (rsp.json() or {}).get("data") or {}
            except Exception:
                continue
            streams = data.get("streams") or {}
            url = streams.get("main") or streams.get("hevc") or ""
            if url:
                headers = {"User-Agent": self.header["User-Agent"],
                           "Referer": host + "/"}
                cdn = data.get("cdn") or {}
                if cdn.get("authKey") and cdn.get("authValue"):
                    headers[cdn["authKey"]] = cdn["authValue"]
                    if cdn.get("app"):
                        headers["x-cdn-app"] = cdn["app"]
                self._play_headers = headers
                self._mark_good(host)
                return url, headers
        return "", {}

    def detailContent(self, ids):
        if isinstance(ids, str):
            ids = [ids]
        vod_id = str(ids[0]) if ids else ""
        if vod_id.startswith("av:"):
            path = "/comic/index/avdetail?video_key=" + vod_id[3:]
        else:
            path = "/comic/index/detail?video_key=" + vod_id
        title, pic, video_id = vod_id, "", vod_id if vod_id.isdigit() else ""
        try:
            page = self._fetch(path)
        except Exception:
            page = ""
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
                r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', page)
            if m:
                title = html.unescape(m.group(1)).strip()
        if not pic:
            m = re.search(
                r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', page)
            if m:
                pic = html.unescape(m.group(1))
        play_url = ""
        if video_id:
            url, _ = self._playback(video_id, path)
            if url:
                play_url = "HLS$" + url
        if not play_url:
            play_url = "播放$" + (self.host + path)
        return {"list": [{
            "vod_id": vod_id,
            "vod_name": title,
            "vod_pic": pic,
            "vod_remarks": "",
            "vod_content": title,
            "vod_play_from": "91视频",
            "vod_play_url": play_url,
        }]}

    def playerContent(self, flag, id, vipFlags):
        play_id = str(id or "")
        if ".m3u8" in play_id or ".mp4" in play_id:
            headers = self._play_headers or {
                "User-Agent": self.header["User-Agent"],
                "Referer": self.host + "/"}
            return {"parse": 0, "jx": 0, "url": play_id,
                    "header": json.dumps(headers)}
        return {"parse": 1, "jx": 0, "url": play_id,
                "header": json.dumps(self.header)}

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
