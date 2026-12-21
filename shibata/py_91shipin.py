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
- 真浏览器请求头 + 验证页换域名 + 5 分钟缓存 + 短超时 + 广告标题过滤

ext 示例：{"hosts": ["https://镜像1", "https://镜像2"], "cookie": ""}
成人站点，仅供成年用户在当地法律允许的范围内使用。
"""

import html
import json
import re
import sys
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
    hosts = ["https://core.zfkdappyks.cc", "https://91porna.com"]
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
    _cache = {}
    _cache_ttl = 300
    _last_discover = 0
    _play_headers = {}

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
    def _session(self):
        sess = getattr(self, "_sess", None)
        if sess is None:
            import requests
            sess = requests.Session()
            self._sess = sess
        return sess

    def _fetch_once(self, url):
        # requests 会话带超时，不用壳 fetch（无超时会转圈挂起）
        rsp = self._session().get(url, headers=self.header,
                                  timeout=(3, 8), verify=False)
        rsp.encoding = "utf-8"
        return rsp.text or ""

    def _discover_hosts(self):
        """现有域名全挂时，从永久入口 91pornd.com 抓最新国内镜像。
        每小时最多自动找一次。"""
        now = time.time()
        if now - self._last_discover < 3600:
            return []
        self._last_discover = now
        found = []
        try:
            page = self._fetch_once("https://91pornd.com/")
        except Exception:
            return []
        for m in re.finditer(
                r'https://([a-z0-9.-]+\.cc)(?:/comic/index/(?:av|video))',
                page or ""):
            cand = "https://" + m.group(1)
            if cand not in found and cand not in self.hosts:
                found.append(cand)
        adopted = []
        for cand in found[:4]:
            try:
                page = self._fetch_once(cand + "/comic/index/video?category=play")
            except Exception:
                continue
            if page and "video_key=" in page and len(page) > 5000:
                adopted.append(cand)
                break
        if adopted:
            self.hosts = adopted + self.hosts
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
            low = text.lower()
            if any(k in low for k in ("just a moment", "cf-challenge",
                                      "attention required",
                                      "verify you are human")):
                last_err = IOError("browser verification page from " + host)
                continue
            if text and len(text) > 5000 and (
                    "video_key=" in text or "91porn" in low):
                if host != self.host:
                    self.host = host
                    self.header["Referer"] = host + "/"
                self._cache[path] = (time.time(), text)
                return text
            last_err = IOError("unexpected page from " + host)
        if _retry and self._discover_hosts():
            return self._fetch(path, _retry=False)
        raise last_err or IOError("no host configured")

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
        result = {"class": [{"type_id": t, "type_name": n}
                            for t, n in _CATEGORIES],
                  "filters": {}, "list": []}
        try:
            result["list"] = self._parse_cards(
                self._fetch("/comic/index/video?category=play&page=1"))
        except Exception:
            pass
        return result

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
        """POST /api/videos/{id}/playback 取 m3u8 直链 + CDN 鉴权头。"""
        candidates = []
        for h in [self.host] + list(self.hosts):
            if h and h not in candidates:
                candidates.append(h)
        for host in candidates:
            try:
                rsp = self._session().post(
                    host + "/api/videos/%s/playback" % video_id,
                    json={},
                    headers=dict(self.header, Referer=host + referer_path),
                    timeout=(3, 8), verify=False)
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
                if host != self.host:
                    self.host = host
                    self.header["Referer"] = host + "/"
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
