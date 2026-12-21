# -*- coding: utf-8 -*-
"""XXOO视频 TVBox / 影视仓 Python 源。

真实结构（2026-12-21 真站实测 xxoo360.com，导航站 18rukou.com
「XXOO视频」指向此域）：
- 分类：/cn/{slug}?page=N，列表卡片在 JSON-LD ItemList（url/name）
  + img.eracdn.com 封面图，顺序对应
- 详情：/cn/video/{id}，页内明文 m3u8 直链
- 搜索：/?q=关键词（表单 action 为根路径，参数 q）
- 请求层照 chigua51_v12 的 _fetch 模式：总时限 6 秒、单请求
  timeout(1, 2.5)、stream 读取、30 分钟缓存、坏域名 60 秒
  拉黑（类级，降序后试）、类级记住可用域名优先
- 真浏览器请求头 + 验证页换域名 + 广告过滤
- homeContent 秒回 class+空 list，不抓网络（防壳子超时报无数据）

ext 示例："https://xxoo360.com"（纯字符串域名，排第一），或
{"host": "https://镜像1"} / {"hosts": ["https://镜像1"], "cookie": ""}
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
    _good_host = ""
    _bad_hosts = {}          # host -> 拉黑到期时间戳（类级，60 秒）
    _cache = {}              # path -> (时间戳, 文本)，30 分钟
    _cache_ttl = 1800
    _shared_session = None
    _lock = threading.Lock()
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

    @staticmethod
    def _norm_host(value):
        host = str(value or "").strip().rstrip("/")
        if not host or " " in host:
            return ""
        if not host.startswith(("http://", "https://")):
            if "." not in host.split("/")[0]:
                return ""
            host = "https://" + host
        return host

    def init(self, extend=""):
        try:
            super().init(extend)
        except Exception:
            pass
        self.hosts = list(Spider.hosts)
        self.header = dict(Spider.header)
        ext_hosts, cookie = [], ""
        try:
            cfg = None
            if isinstance(extend, dict):
                cfg = extend
            elif isinstance(extend, (list, tuple)):
                ext_hosts = list(extend)
            elif isinstance(extend, str):
                text = extend.strip()
                if text.startswith("{"):
                    cfg = json.loads(text)
                elif text.startswith("["):
                    ext_hosts = json.loads(text)
                elif text:
                    ext_hosts = [text]
            if isinstance(cfg, dict):
                hosts = cfg.get("hosts") or cfg.get("host") or ""
                if isinstance(hosts, str):
                    hosts = hosts.strip()
                    if hosts.startswith("["):
                        hosts = json.loads(hosts)
                    elif hosts:
                        hosts = [h for h in re.split(r"[\s,;]+", hosts) if h]
                    else:
                        hosts = []
                ext_hosts = list(hosts or [])
                cookie = str(cfg.get("cookie") or "")
        except Exception:
            ext_hosts, cookie = [], ""
        # ext 域名排第一，默认域名在后兜底（去重保序）
        ordered = []
        for value in ext_hosts + self.hosts:
            host = self._norm_host(value)
            if host and host not in ordered:
                ordered.append(host)
        if ordered:
            self.hosts = ordered
        self.host = self.hosts[0]
        self.header["Referer"] = self.host + "/"
        if cookie:
            self.header["Cookie"] = cookie

    def _session(self):
        with Spider._lock:
            if Spider._shared_session is None:
                try:
                    import requests
                    Spider._shared_session = requests.Session()
                except Exception:
                    return None
            return Spider._shared_session

    def _fetch(self, path):
        # 照 chigua51_v12._fetch：总时限 6 秒、timeout(1, 2.5)、
        # stream 读取、30 分钟缓存、坏域名 60 秒拉黑（降序）、
        # 类级记住可用域名排第一。
        with Spider._lock:
            hit = Spider._cache.get(path)
        if hit and time.time() - hit[0] < self._cache_ttl:
            return hit[1]
        session = self._session()
        if session is None:
            return hit[1] if hit else ""
        hosts = list(self.hosts)
        if Spider._good_host in hosts:
            hosts.remove(Spider._good_host)
            hosts.insert(0, Spider._good_host)
        now = time.time()
        hosts.sort(key=lambda h: 1 if Spider._bad_hosts.get(h, 0) > now
                   else 0)
        deadline = time.time() + 6
        for host in hosts:
            rem = deadline - time.time()
            if rem < 1:
                break
            try:
                rsp = session.get(
                    host + path,
                    headers=dict(self.header, Referer=host + "/"),
                    timeout=(1, max(0.8, min(2.5, rem - 0.5))),
                    verify=False, stream=True)
                chunks, size = [], 0
                try:
                    for chunk in rsp.iter_content(65536):
                        if chunk:
                            chunks.append(chunk)
                            size += len(chunk)
                        if time.time() > deadline or size > 1500000:
                            break
                finally:
                    rsp.close()
                text = b"".join(chunks).decode("utf-8", "ignore")
                low = text[:4000].lower()
                if not (rsp.status_code == 200 and len(text) > 500
                        and "just a moment" not in low
                        and "cf-challenge" not in low
                        and "attention required" not in low
                        and ("/cn/video/" in text or "m3u8" in text
                             or "xxoo" in low)):
                    raise ValueError("bad page")
                with Spider._lock:
                    Spider._good_host = host
                    Spider._bad_hosts.pop(host, None)
                    Spider._cache[path] = (time.time(), text)
                self.host = host
                return text
            except Exception:
                with Spider._lock:
                    Spider._bad_hosts[host] = time.time() + 60
                    if Spider._good_host == host:
                        Spider._good_host = ""
        return hit[1] if hit else ""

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
