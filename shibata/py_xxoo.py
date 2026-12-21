# -*- coding: utf-8 -*-
"""XXOO视频 TVBox / 影视仓 Python 源。

真实结构（2026-12-21 真站实测 xxoo360.com，导航站 18rukou.com
「XXOO视频」指向此域）：
- 分类：/cn/{slug}?page=N，列表卡片在 JSON-LD ItemList（url/name）
  + img.eracdn.com 封面图，顺序对应
- 详情：/cn/video/{id}，页内明文 m3u8 直链
- 搜索：/?q=关键词（表单 action 为根路径，参数 q）
- 多域名自动切换记住可用域名，坏域名拉黑；全挂时从搜索结果
  自动发现 xxooNNN.com 新域名（验证含 /cn/video/ 才采用，每小时一次）
- 真浏览器请求头 + 验证页换域名 + 5 分钟缓存 + 短超时 + 广告过滤
- homeContent 秒回 class+空 list，不抓网络（防壳子超时报无数据）

ext 示例：{"hosts": ["https://镜像1"], "cookie": ""}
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

_CATEGORIES = [
    ("guochan", "国产AV"), ("guochantanhua", "国产探花"),
    ("guochanzipai", "国产自拍"), ("guochantoupai", "国产偷拍"),
    ("guochanwanghong", "国产网红"), ("guochanzhubo", "国产主播"),
    ("xueshengxiaoyuan", "学生校园"), ("chiguaheiliao", "吃瓜黑料"),
    ("madouchuanmei", "麻豆传媒"), ("tangxinchuanmei", "糖心传媒"),
    ("mitaochuanmei", "蜜桃传媒"), ("xingbachuanmei", "杏吧传媒"),
    ("91chuanmei", "91传媒"), ("riben", "日本AV"),
    ("zhongwenzimu", "中文字幕"), ("gaoqingwuma", "高清无码"),
    ("wuma", "无码"), ("uncensored-leak", "无码流出"),
    ("renqishunv", "人妻熟女"), ("zhifusiwa", "制服丝袜"),
    ("jurumeiru", "巨乳美乳"), ("oumei", "欧美"),
    ("dongman", "动漫"), ("lifanzhongzi", "里番中字"),
    ("suren", "素人"), ("tokyohot", "东京热"), ("1pondo", "一本道"),
]


class Spider(_BaseSpider):
    name = "XXOO"
    hosts = ["https://xxoo360.com"]
    host = hosts[0]
    _good_host = None
    _dead_hosts = set()
    _cache = {}
    _cache_ttl = 300
    _last_discover = 0
    header = {
        "User-Agent": ("Mozilla/5.0 (Linux; Android 13; Pixel 7) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/120.0.0.0 Mobile Safari/537.36"),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "identity",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document", "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "same-origin", "Sec-Fetch-User": "?1",
        "sec-ch-ua": '"Chromium";v="120", "Google Chrome";v="120", "Android WebView";v="120"',
        "sec-ch-ua-mobile": "?1", "sec-ch-ua-platform": '"Android"',
        "Referer": hosts[0] + "/",
    }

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
                    if cfg.get("cookie"):
                        self.header["Cookie"] = str(cfg["cookie"])
            except Exception:
                pass
        if Spider._good_host:
            self.host = Spider._good_host

    def _session(self):
        sess = getattr(self, "_sess", None)
        if sess is None:
            import requests
            sess = requests.Session()
            self._sess = sess
        return sess

    def _fetch_once(self, url):
        rsp = self._session().get(url, headers=self.header,
                                  timeout=(3, 8), verify=False)
        rsp.encoding = "utf-8"
        return rsp.text or ""

    def _discover_hosts(self):
        now = time.time()
        if now - Spider._last_discover < 3600:
            return []
        Spider._last_discover = now
        try:
            page = self._fetch_once(
                "https://html.duckduckgo.com/html/?q=xxoo%E8%A7%86%E9%A2%91")
        except Exception:
            return []
        found = []
        for m in re.finditer(r'(xxoo\d+\.com)', page or ""):
            cand = "https://" + m.group(1)
            if cand not in found and cand not in self.hosts:
                found.append(cand)
        for cand in found[:4]:
            try:
                page = self._fetch_once(cand + "/cn/guochan")
            except Exception:
                continue
            if page and "/cn/video/" in page and len(page) > 5000:
                self.hosts = [cand] + self.hosts
                self.host = Spider._good_host = cand
                Spider._dead_hosts.discard(cand)
                return [cand]
        return []

    def _fetch(self, path, _retry=True):
        cached = Spider._cache.get(path)
        if cached and time.time() - cached[0] < self._cache_ttl:
            return cached[1]
        order = ([Spider._good_host] if Spider._good_host else []) \
            + [self.host] + list(self.hosts)
        for host in [h for h in dict.fromkeys(order)
                     if h and h not in Spider._dead_hosts]:
            try:
                text = self._fetch_once(host + path)
            except Exception:
                Spider._dead_hosts.add(host)
                continue
            low = text.lower()
            if any(k in low for k in ("just a moment", "cf-challenge",
                                      "attention required")):
                Spider._dead_hosts.add(host)
                continue
            if text and len(text) > 5000 and (
                    "/cn/video/" in text or "xxoo" in low):
                self.host = Spider._good_host = host
                self.header["Referer"] = host + "/"
                Spider._cache[path] = (time.time(), text)
                return text
            Spider._dead_hosts.add(host)
        if _retry:
            if self._discover_hosts():
                return self._fetch(path, _retry=False)
            Spider._dead_hosts.clear()  # 唯一域名不永久拉黑，下次重试
            return self._fetch(path, _retry=False)
        return ""

    def _parse_list(self, page):
        items, seen = [], set()
        pics = re.findall(
            r'(?:src|data-src)="(https://img\.eracdn\.com/[^"]+)"', page)
        entries = []
        for m in re.finditer(
                r'<script type="application/ld\+json">(.*?)</script>',
                page, re.S):
            try:
                data = json.loads(m.group(1))
            except Exception:
                continue
            main = data.get("mainEntity") or {}
            for el in main.get("itemListElement") or []:
                vid = re.search(r'/cn/video/(\d+)', el.get("url", ""))
                if vid:
                    entries.append((vid.group(1), el.get("name", "")))
        if not entries:  # 搜索页卡片：链接 + img alt 标题
            for vid, pic, title in re.findall(
                    r'href="[^"]*/cn/video/(\d+)"[^>]*>\s*<img[^>]*'
                    r'data-src="([^"]+)"[^>]*alt="([^"]+)"', page):
                entries.append((vid, title))
                if pic not in pics:
                    pics.insert(len(entries) - 1, pic)
        for i, (vid, title) in enumerate(entries):
            title = html.unescape(title).strip()
            if not title or vid in seen or _AD_RE.search(title):
                continue
            seen.add(vid)
            items.append({
                "vod_id": vid, "vod_name": title,
                "vod_pic": pics[i] if i < len(pics) else "",
                "vod_remarks": "",
            })
        return items

    def homeContent(self, filter):
        return {"class": [{"type_id": tid, "type_name": name}
                          for tid, name in _CATEGORIES],
                "filters": {}, "list": []}

    def homeVideoContent(self):
        return {"list": self._parse_list(self._fetch("/cn/guochan"))}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        items = self._parse_list(
            self._fetch("/cn/%s?page=%d" % (tid, pg)))
        return {"list": items, "page": pg,
                "pagecount": pg + 1 if items else pg,
                "limit": len(items), "total": 9999 if items else 0}

    def detailContent(self, ids):
        vid = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        page = self._fetch("/cn/video/" + vid)
        title = ""
        m = re.search(r'<title>([^<]+)</title>', page)
        if m:
            title = html.unescape(m.group(1)).split(" - XXOO")[0].strip()
        pic = ""
        m = re.search(r'property="og:image" content="([^"]+)"', page)
        if m:
            pic = m.group(1)
        play = ""
        m = re.search(r'https?://[^"\' ]+\.m3u8[^"\' ]*', page)
        if m:
            play = m.group(0)
        return {"list": [{
            "vod_id": vid, "vod_name": title or vid, "vod_pic": pic,
            "vod_play_from": "XXOO",
            "vod_play_url": "播放$" + vid,
        }]}

    def searchContent(self, key, quick, pg=1):
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        path = "/?q=" + urllib.parse.quote(str(key))
        if pg > 1:
            path += "&page=%d" % pg
        items = self._parse_list(self._fetch(path))
        return {"list": items, "page": pg,
                "pagecount": pg + 1 if items else pg,
                "limit": len(items), "total": 9999 if items else 0}

    def playerContent(self, flag, id, vipFlags):
        url = str(id or "")
        if not url.startswith("http"):
            page = self._fetch("/cn/video/" + url)
            m = re.search(r'https?://[^"\' ]+\.m3u8[^"\' ]*', page)
            url = m.group(0) if m else url
        return {"parse": 0 if ".m3u8" in url else 1, "playUrl": "",
                "url": url,
                "header": json.dumps({
                    "User-Agent": self.header["User-Agent"],
                    "Referer": self.host + "/cn/video/" + str(id),
                    "Origin": self.host})}

    def isVideoFormat(self, url):
        return any(x in str(url) for x in (".m3u8", ".mp4"))

    def manualVideoCheck(self):
        return False

    def localProxy(self, param):
        return [404, "text/plain", "", ""]

    def destroy(self):
        pass
