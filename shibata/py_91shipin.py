# -*- coding: utf-8 -*-
"""91视频（91porna 系） TVBox / 影视仓 Python 源（91porna 国内镜像 /comic/ 结构）。

极简请求层（照 GitHub 成熟 py 源的单 host 写法）：
- 单 host 优先：ext 或默认大陆 .cc 镜像为唯一主 host；本次请求失败
  才顺序试下一个候选。仅记住上次成功 host（含跳转终点）下次排
  第一重试，全部候选保留依次 fallback；无拉黑/冷却/负缓存/熔断，
  无预取/竞速/后台线程/封面闸。好 host 遇 502/503/429 抖动原地
  重试一次再 fallback，超时/连接失败不重试直接切下一候选。
- timeout=(5,15) 连接/读分离：死镜像 5 秒切走不串行烧 15 秒，
  慢正文仍宽松；无总时限 deadline；分类一次请求出列表，
  homeContent 秒回静态分类不抓站，playerContent 直接 parse:0 不探测。
- 不削减内容：列表全量（站内一页约 23 条，不截断）、分类全量、
  封面全量解密，不减条数、不置空封面。
- 每次响应必关闭（with），页面/封面分 Session 分连接池且
  pool_block=False，封面并发不占页面连接、不排队等池；Session
  双重检查加锁只建一次，连接复用（封面池 32）。
- 封面 AES-128-CBC 加密：proxyUrl({'type': 'img', 'url': pic}) 整串
  传递（与 51吃瓜对齐），localProxy 抓取解密，JPEG 原图优先、
  WebP 仅兜底（部分壳不渲染 WebP）；auth_key 等查询串整串传递，
  被壳拆成独立参数时拼回。详情 og:image 明文（expose+auth）亦走 proxy，
  localProxy 用爬虫 UA 取图。
- 解密不占壳线程的优化：原生 AES 优先（壳内 javax.crypto /
  OpenSSL ctypes / pycryptodome / cryptography，探测一次缓存并
  向量自检），无原生才纯 Python
  （表只建一次、struct 整包解包）；解密结果 LRU 缓存（240 张 /
  48MB，逐出最旧不整清，命中即回并带 Cache-Control 让壳也缓存）；
  无单飞等待（壳单线程串行队，等待即堵队）；锁只护字典、
  绝不护网络/解密；封面短超时 (2, 4)、单图总时限 6s 封顶
  单张占用，故障快速 404 让位下一张（分池）。
- 播放 POST /api/videos/{id}/playback 取 data.streams.main（m3u8）
  + data.cdn 鉴权头；详情数字 id 有卡片信息时免抓详情页直调播放接口。

ext 示例：字符串域名 "https://thu.taxjmxznkl.cc"，或
{"host": "https://镜像"} / {"hosts": ["https://镜像1"], "cookie": ""}
成人站点，仅供成年用户在当地法律允许的范围内使用。
"""

import html
import json
import re
import struct
import sys
import threading
import time
import urllib.parse
from collections import OrderedDict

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
    # 封面 AES-128-CBC（前端 lazyload.js，ASCII 16 字节 key/iv）
    IMG_KEY = b"f5d965df75336270"
    IMG_IV = b"97b60394abc2fbe1"
    _WEBP_BASE = "https://new2.hfdqcn.cn"
    _WEBP_HOSTS = ("pic.hfdqcn.cn", "new.hfdqcn.cn", "image.hfdqcn.cn")
    # 类级状态仅此几项且全部有界 LRU（逐出最旧、不整清），
    # 不记失败；仅记上次成功 host 钉首位；锁只护字典，不护网络/解密
    _good_host = None  # 页面上次成功 host/跳转终点，下次第一重试
    _play_host = None  # 播放接口上次成功原始镜像（跳转终点 POST 会挂）
    _lock = threading.Lock()
    _sess = None           # 页面 Session（与封面分池）
    _img_sess = None       # 封面 Session
    _img_cache = OrderedDict()  # 去查询串路径 -> (类型, 字节)
    _img_cache_bytes = 0
    _cards = OrderedDict()  # vod_id -> (标题, 原始封面)，上限 300
    _play_headers = {}     # 最近一次播放的 CDN 鉴权头
    _play_by_url = {}      # m3u8 url -> 鉴权头，上限 16
    _aes_tables = None     # 纯 Python AES 解密表，只建一次
    _crypto_aes = False    # False=未探测，None=无原生 AES
    _proxies = None        # 壳注入的代理，类级共享 session 共用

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
        self._capture_proxies()
        # 本次实例 host 顺序：默认候选全保留，好 host 在 init
        # 末尾钉首位（见下），壳重建实例/重 init 仍第一重试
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
        # 好域名钉首位：主镜像每次 302 跳转终点/上次成功镜像
        # 第一重试，省每分类一次跳转；死时 5 秒切回 ext/候选，
        # 成功后更新好 host。候选一个不删、不拉黑
        self._base_hosts = list(self.hosts)  # 原始镜像，播放接口只走这些
        good = type(self)._good_host
        if good:
            self.hosts = [good] + [h for h in self.hosts if h != good]
        self.host = self.hosts[0]
        self.headers["Referer"] = self.host + "/"
        if cookie:
            self.headers["Cookie"] = cookie

    # ---------- 请求：单 host 优先，失败顺序试下一个 ----------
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
        proxies = self._capture_proxies()
        if proxies:
            try:
                sess.proxies = dict(proxies)
            except Exception:
                pass
        return sess

    def _capture_proxies(self):
        # 壳注入的 proxies/session.proxies，类级共享 session 共用；
        # init 不重建连接池，仅同步代理到已有池
        for cand in (getattr(self, "proxies", None),
                     getattr(getattr(self, "session", None),
                             "proxies", None)):
            if cand:
                try:
                    type(self)._proxies = dict(cand)
                except Exception:
                    pass
                break
        return type(self)._proxies

    def _sync_proxies(self, sess):
        proxies = self._capture_proxies()
        if sess is not None and proxies:
            try:
                if sess.proxies != proxies:
                    sess.proxies = dict(proxies)
            except Exception:
                pass
        return sess

    def _page_session(self):
        cls = type(self)
        if cls._sess is None:
            with cls._lock:
                if cls._sess is None:
                    cls._sess = self._make_session(4)
        return self._sync_proxies(cls._sess)

    def _img_session(self):
        cls = type(self)
        if cls._img_sess is None:
            with cls._lock:
                if cls._img_sess is None:
                    # 池 32 >= 一页 23 张全并发，pool_block=False
                    # 溢出新建不排队；keep-alive 复用连接
                    cls._img_sess = self._make_session(32)
        return self._sync_proxies(cls._img_sess)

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
        """一次请求出页面：好/主 host 失败才试下一个候选，
        timeout=(5,15) 死镜像快切；好 host 502/503/429 抖动
        原地重试一次；成功记好 host（含跳转终点）钉首位。"""
        sess = self._page_session()
        queue = list(self.hosts)
        tried, retried_good = set(), False
        while queue:
            host = queue.pop(0)
            if host in tried:
                continue
            tried.add(host)
            try:
                with sess.get(host + path,
                              headers=dict(self.headers,
                                           Referer=host + "/"),
                              timeout=(5, 15), verify=False,
                              proxies=sess.proxies or None) as rsp:
                    status = rsp.status_code
                    final = rsp.url or ""
                    text = (rsp.content.decode("utf-8", "ignore")
                            if status == 200 else "")
            except Exception:
                continue
            if status != 200:
                if (status in (429, 502, 503, 504)
                        and host == self.hosts[0]
                        and not retried_good):
                    retried_good = True
                    tried.discard(host)
                    queue.insert(0, host)
                continue
            if self._valid_page(text):
                fp = urllib.parse.urlparse(final)
                good = (fp.scheme + "://" + fp.netloc
                        if fp.netloc else host)
                type(self)._good_host = good
                self.host = good
                if good in self.hosts:
                    self.hosts.remove(good)
                self.hosts.insert(0, good)
                return text
        return ""

    def _playback(self, video_id, referer_path):
        """POST /api/videos/{id}/playback 取 m3u8 + CDN 鉴权头，
        好/主 host 失败顺序试下一个，timeout=(5,15) 死镜像快切。
        只走原始镜像：页面跳转终点（如 box.*）POST 播放接口
        实测挂满读超时，绝不拿页面好 host 打播放。"""
        sess = self._page_session()
        base = list(getattr(self, "_base_hosts", None) or self.hosts)
        play_good = type(self)._play_host
        if play_good in base:
            base = [play_good] + [h for h in base if h != play_good]
        for host in base:
            try:
                with sess.post(
                        host + "/api/videos/%s/playback" % video_id,
                        json={},
                        headers=dict(self.headers,
                                     Referer=host + referer_path),
                        timeout=(5, 15), verify=False,
                        proxies=sess.proxies or None) as rsp:
                    data = (json.loads(rsp.content.decode(
                        "utf-8", "ignore")) or {}).get("data") or {}
            except Exception:
                continue
            streams = data.get("streams") or {}
            url = streams.get("main") or streams.get("hevc") or ""
            if not url.startswith("http"):
                continue
            type(self)._play_host = host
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

    # ---------- 封面：proxy 全量解密，缓存/单飞/分池优化 ----------
    def _fix_url(self, url):
        url = html.unescape(str(url or "")).strip()
        if url.startswith("//"):
            return "https:" + url
        if url.startswith("/"):
            return self.host + url
        return url

    # 新壳（海阔/fongmi oktv5.6.0）封面形态，APK 实证：
    # vod_pic 加载走 Lm22.e（Glide 模型构建，日志标签 ImgUtil），
    # 其首行调 Lw24.j 把 proxy:// 改写为 http://127.0.0.1:
    # <当前端口>/proxy? 再交 Glide；海阔浏览器模块的 ImgUtil
    # 类不参与 vod_pic 加载。三壳适配：优先基类
    # self.proxyUrl({'type':'img','url':pic})，返回 http://127
    # 开头（GoodBoy）直接用生成串+&v=6；无 proxyUrl/异常/
    # 非 http://127（oktv/碎光）手拼 proxy:// 由壳加载时
    # 改写当前端口。末尾 &v=6 破壳内失败集（同串失败一次
    # 进程内钉死永不重试，url 已编码，追加末尾不污染 url）。
    _PIC_UA = "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"

    def _proxy_img(self, pic):
        # 三壳适配：GoodBoy 有 proxyUrl 且返回 http://127 开头
        # 时直接用壳生成串+&v=6；oktv/碎光无 proxyUrl/异常/
        # 非 http://127 返回时手拼 proxy://（壳加载时改写当前
        # 端口），siteKey 空用接口 key '91shipin' 兜底，&v=6 破失败集。
        try:
            gen = getattr(self, 'proxyUrl', None)
            if callable(gen):
                made = gen({'type': 'img', 'url': pic})
                if isinstance(made, str) and made.startswith('http://127'):
                    return made + ('&v=6' if '?' in made else '?v=6')
        except Exception:
            pass
        site_key = getattr(self, 'siteKey', '') or '91shipin'
        return ('proxy://do=py&siteKey=%s&type=img&url=%s&v=6'
                % (urllib.parse.quote(str(site_key), safe=''), urllib.parse.quote(pic, safe='')))

    def _direct_pic(self, pic):
        if (not pic or not pic.startswith("http")
                or "@Referer=" in pic or "@User-Agent=" in pic):
            return pic or ""
        # #v=6 只改串破失败集，fragment 不发往图床
        return (pic + "#v=6@Referer=" + self.host + "/"
                + "@User-Agent=" + self._PIC_UA)

    def _proxy_pic(self, pic):
        pic = self._fix_url(pic)
        if not pic:
            return ""
        if not pic.startswith("http"):
            pic = self.host + "/" + pic.lstrip("/")
        # 不分流：加密图/详情 og 明文（expose+auth）全走 proxy，
        # localProxy 内 expose 用爬虫 UA 取明文、密文解密，
        # 避免直链漏放进壳失败集
        return self._proxy_img(pic)

    @classmethod
    def _aes_tables_build(cls, key):
        if cls._aes_tables is not None:
            return cls._aes_tables
        with cls._lock:
            if cls._aes_tables is not None:
                return cls._aes_tables
            return cls._aes_tables_build_locked(key)

    @classmethod
    def _aes_tables_build_locked(cls, key):
        def mul(a, b):
            r = 0
            while b:
                if b & 1:
                    r ^= a
                a = ((a << 1) ^ (0x1B if a & 0x80 else 0)) & 0xFF
                b >>= 1
            return r
        def pw(a, e):
            r = 1
            while e:
                if e & 1:
                    r = mul(r, a)
                a = mul(a, a)
                e >>= 1
            return r
        sbox = []
        for i in range(256):
            inv = 0 if i == 0 else pw(i, 254)
            s = inv
            for sh in (1, 2, 3, 4):
                s ^= ((inv << sh) | (inv >> (8 - sh))) & 0xFF
            sbox.append((s ^ 0x63) & 0xFF)
        inv_sbox = [0] * 256
        for i, v in enumerate(sbox):
            inv_sbox[v] = i
        Td = [[], [], [], []]
        for x in range(256):
            v = inv_sbox[x]
            a, b, c, d = mul(v, 14), mul(v, 9), mul(v, 13), mul(v, 11)
            Td[0].append(a << 24 | b << 16 | c << 8 | d)
            Td[1].append(d << 24 | a << 16 | b << 8 | c)
            Td[2].append(c << 24 | d << 16 | a << 8 | b)
            Td[3].append(b << 24 | c << 16 | d << 8 | a)
        w = list(key)
        rcon = 1
        for i in range(4, 44):
            t = w[(i - 1) * 4:i * 4]
            if i % 4 == 0:
                t = [sbox[t[1]] ^ rcon, sbox[t[2]], sbox[t[3]],
                     sbox[t[0]]]
                rcon = mul(rcon, 2)
            for j in range(4):
                w.append(w[(i - 4) * 4 + j] ^ t[j])
        W = [int.from_bytes(bytes(w[i * 4:i * 4 + 4]), 'big')
             for i in range(44)]
        def im(x):
            a, b, c, d = x >> 24 & 255, x >> 16 & 255, x >> 8 & 255, x & 255
            return ((mul(a, 14) ^ mul(b, 11) ^ mul(c, 13) ^ mul(d, 9)) << 24
                    | (mul(a, 9) ^ mul(b, 14) ^ mul(c, 11) ^ mul(d, 13)) << 16
                    | (mul(a, 13) ^ mul(b, 9) ^ mul(c, 14) ^ mul(d, 11)) << 8
                    | (mul(a, 11) ^ mul(b, 13) ^ mul(c, 9) ^ mul(d, 14)))
        rk = ([W[40:]]
              + [[im(x) for x in W[r * 4:r * 4 + 4]]
                 for r in range(9, 0, -1)]
              + [W[:4]])
        F = [tuple(inv_sbox[x] << sh for x in range(256))
             for sh in (24, 16, 8, 0)]
        cls._aes_tables = (Td, rk, F)
        return cls._aes_tables

    @classmethod
    def _aes_cbc_decrypt_pure(cls, data, key, iv):
        Td, rk, F = cls._aes_tables_build(key)
        T0, T1, T2, T3 = Td
        F0, F1, F2, F3 = F
        n = len(data) // 16 * 16
        if not n:
            return b""
        words = struct.unpack(">%dI" % (n // 4), data[:n])
        out = [0] * (n // 4)
        p0, p1, p2, p3 = struct.unpack(">4I", iv)
        r0, r10 = rk[0], rk[10]
        rounds = rk[1:10]
        for i in range(0, len(words), 4):
            c0, c1, c2, c3 = words[i], words[i + 1], words[i + 2], words[i + 3]
            s0 = c0 ^ r0[0]
            s1 = c1 ^ r0[1]
            s2 = c2 ^ r0[2]
            s3 = c3 ^ r0[3]
            for k in rounds:
                s0, s1, s2, s3 = (
                    T0[s0 >> 24] ^ T1[s3 >> 16 & 255] ^ T2[s2 >> 8 & 255]
                    ^ T3[s1 & 255] ^ k[0],
                    T0[s1 >> 24] ^ T1[s0 >> 16 & 255] ^ T2[s3 >> 8 & 255]
                    ^ T3[s2 & 255] ^ k[1],
                    T0[s2 >> 24] ^ T1[s1 >> 16 & 255] ^ T2[s0 >> 8 & 255]
                    ^ T3[s3 & 255] ^ k[2],
                    T0[s3 >> 24] ^ T1[s2 >> 16 & 255] ^ T2[s1 >> 8 & 255]
                    ^ T3[s0 & 255] ^ k[3])
            out[i] = (F0[s0 >> 24] ^ F1[s3 >> 16 & 255]
                      ^ F2[s2 >> 8 & 255] ^ F3[s1 & 255] ^ r10[0]) ^ p0
            out[i + 1] = (F0[s1 >> 24] ^ F1[s0 >> 16 & 255]
                          ^ F2[s3 >> 8 & 255] ^ F3[s2 & 255] ^ r10[1]) ^ p1
            out[i + 2] = (F0[s2 >> 24] ^ F1[s1 >> 16 & 255]
                          ^ F2[s0 >> 8 & 255] ^ F3[s3 & 255] ^ r10[2]) ^ p2
            out[i + 3] = (F0[s3 >> 24] ^ F1[s2 >> 16 & 255]
                          ^ F2[s1 >> 8 & 255] ^ F3[s0 & 255] ^ r10[3]) ^ p3
            p0, p1, p2, p3 = c0, c1, c2, c3
        return struct.pack(">%dI" % len(out), *out)

    @classmethod
    def _native_aes(cls):
        """探测原生 AES 一次并缓存：壳内 javax.crypto（Chaquopy
        直调 Java，毫秒级）优先，其次 pycryptodome/cryptography；
        全无返回 None 走纯 Python。"""
        if cls._crypto_aes is not False:
            return cls._crypto_aes
        with cls._lock:
            if cls._crypto_aes is not False:
                return cls._crypto_aes
            found = None
            try:
                from javax.crypto import Cipher as JCipher
                from javax.crypto.spec import IvParameterSpec, SecretKeySpec
                found = ("javax", (JCipher, SecretKeySpec, IvParameterSpec))
            except Exception:
                found = cls._probe_openssl()
                for mod in (("Crypto.Cipher", "Cryptodome.Cipher")
                            if found is None else ()):
                    try:
                        AES = __import__(mod, fromlist=["AES"]).AES
                        found = ("pycryptodome", AES)
                        break
                    except Exception:
                        pass
                if found is None:
                    try:
                        from cryptography.hazmat.primitives.ciphers import (
                            Cipher, algorithms, modes)
                        found = ("cryptography", (Cipher, algorithms, modes))
                    except Exception:
                        found = None
            cls._crypto_aes = found
            return found

    @classmethod
    def _probe_openssl(cls):
        """ctypes 调 libcrypto EVP（原生速度、释放 GIL 的 C 调用）；
        已知向量自检通过才采用，加载不了返回 None。"""
        try:
            import ctypes
            import ctypes.util
            names = [ctypes.util.find_library("crypto"),
                     "libcrypto.so", "libcrypto.so.3",
                     "libcrypto.so.1.1"]
            lib = None
            for n in names:
                if not n:
                    continue
                try:
                    lib = ctypes.CDLL(n)
                    break
                except Exception:
                    continue
            if lib is None:
                return None
            lib.EVP_CIPHER_CTX_new.restype = ctypes.c_void_p
            lib.EVP_aes_128_cbc.restype = ctypes.c_void_p
            # 向量自检：AES-128 CBC iv=0 解已知密文应得已知明文
            out = cls._openssl_decrypt(
                lib, bytes.fromhex("69c4e0d86a7b0430d8cdb78070b4c55a"),
                bytes(range(16)), bytes(16))
            if out != bytes.fromhex("00112233445566778899aabbccddeeff"):
                return None
            return ("openssl", lib)
        except Exception:
            return None

    @staticmethod
    def _openssl_decrypt(lib, data, key, iv):
        import ctypes
        ctx = lib.EVP_CIPHER_CTX_new()
        if not ctx:
            return None
        try:
            if lib.EVP_DecryptInit_ex(
                    ctypes.c_void_p(ctx),
                    ctypes.c_void_p(lib.EVP_aes_128_cbc()), None,
                    bytes(key), bytes(iv)) != 1:
                return None
            lib.EVP_CIPHER_CTX_set_padding(ctypes.c_void_p(ctx), 0)
            buf = ctypes.create_string_buffer(len(data) + 16)
            out_len = ctypes.c_int(0)
            if lib.EVP_DecryptUpdate(
                    ctypes.c_void_p(ctx), buf, ctypes.byref(out_len),
                    bytes(data), len(data)) != 1:
                return None
            total = out_len.value
            fin_len = ctypes.c_int(0)
            if lib.EVP_DecryptFinal_ex(
                    ctypes.c_void_p(ctx),
                    ctypes.byref(buf, total),
                    ctypes.byref(fin_len)) != 1:
                return None
            return buf.raw[:total + fin_len.value]
        finally:
            lib.EVP_CIPHER_CTX_free(ctypes.c_void_p(ctx))

    def _decrypt_img(self, data):
        try:
            if not data:
                return None
            if self._img_type(data):
                return data
            data = data[:len(data) // 16 * 16]
            if not data:
                return None
            dec = None
            native = type(self)._native_aes()
            try:
                if native and native[0] == "javax":
                    JCipher, SecretKeySpec, IvParameterSpec = native[1]
                    cipher = JCipher.getInstance("AES/CBC/NoPadding")
                    cipher.init(JCipher.DECRYPT_MODE,
                                SecretKeySpec(self.IMG_KEY, "AES"),
                                IvParameterSpec(self.IMG_IV))
                    dec = bytes(cipher.doFinal(data))
                elif native and native[0] == "openssl":
                    dec = self._openssl_decrypt(
                        native[1], data, self.IMG_KEY, self.IMG_IV)
                elif native and native[0] == "pycryptodome":
                    AES = native[1]
                    dec = AES.new(self.IMG_KEY, AES.MODE_CBC,
                                  self.IMG_IV).decrypt(data)
                elif native:
                    Cipher, algorithms, modes = native[1]
                    d = Cipher(algorithms.AES(self.IMG_KEY),
                               modes.CBC(self.IMG_IV)).decryptor()
                    dec = d.update(data) + d.finalize()
            except Exception:
                dec = None
            if not dec or not self._img_type(dec):
                dec = self._aes_cbc_decrypt_pure(data, self.IMG_KEY,
                                                 self.IMG_IV)
            if dec[:3] == b"\xff\xd8\xff":
                end = dec.rfind(b"\xff\xd9")
                return dec[:end + 2] if end != -1 else dec
            if (dec[:8] == b"\x89PNG\r\n\x1a\n" or dec[:4] == b"GIF8"
                    or (dec[:4] == b"RIFF" and dec[8:12] == b"WEBP")):
                pad = dec[-1]
                return dec[:-pad] if 0 < pad <= 16 else dec
            return None
        except Exception:
            return None

    @staticmethod
    def _img_type(content):
        if content[:3] == b"\xff\xd8\xff":
            return "image/jpeg"
        if content[:8] == b"\x89PNG\r\n\x1a\n":
            return "image/png"
        if content[:4] == b"GIF8":
            return "image/gif"
        if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
            return "image/webp"
        return ""

    @staticmethod
    def _proxy_param_url(param):
        """取 param['url'] 还原封面 URL：auth_key 等查询串被壳拆成
        独立参数时拼回，二次编码时 unquote 还原。"""
        url = str((param or {}).get("url") or "")
        for _ in range(3):
            if url.startswith(("http://", "https://")) or "%" not in url:
                break
            url = urllib.parse.unquote(url)
        if not url.startswith("http"):
            return url
        extra = [(k, v) for k, v in (param or {}).items()
                 if k not in ("type", "url", "siteKey", "do", "v")
                 and v not in ("", None)]
        have = set(re.findall(r"[?&]([^=&]+)=", url))
        extra = [(k, v) for k, v in extra if k not in have]
        if extra:
            sep = "" if url.endswith(("?", "&")) else (
                "&" if "?" in url else "?")
            url += sep + "&".join(
                "%s=%s" % (k, urllib.parse.quote(str(v), safe=""))
                for k, v in extra)
        return url

    def localProxy(self, param):
        # 壳每源单线程串行队（分类与封面同队，60s 含排队超时）：
        # 无单飞/信号量等待，缓存命中直出，短超时 (2,4)、单图
        # 总时限 6s，失败统一 404 no-store 快速让位下一张，
        # 不写负缓存、不丢封面；成功四元组 bytes + Content-Length
        # + max-age=86400 让壳也缓存。auth_key 等被壳拆开的
        # 查询参数由 _proxy_param_url 拼回保留。
        fail = [404, "text/plain", b"",
                {"Cache-Control": "no-store", "Content-Length": "0"}]
        try:
            if isinstance(param, str):
                param = dict(urllib.parse.parse_qsl(param))
            param = param or {}
            if param.get("type") != "img":
                return fail
            url = self._proxy_param_url(param)
            if not url.startswith("http"):
                return fail
            cls = type(self)
            p = urllib.parse.urlparse(url)
            # 缓存键去查询串：auth_key 轮换仍命中同一封面
            key = p.scheme + "://" + p.netloc + p.path
            with cls._lock:
                hit = cls._img_cache.get(key)
                if hit:
                    cls._img_cache.move_to_end(key)
                    body = bytes(hit[1])
                    return [200, hit[0], body,
                            {"Cache-Control": "max-age=86400",
                             "Content-Length": str(len(body))}]
            # JPEG 原图优先，WebP 版（同路径 .webp）仅原图
            # 快速失败且总时限内有余量时兜底，超时不叠加等待
            candidates = [url]
            if (p.netloc in self._WEBP_HOSTS
                    and re.search(r"\.(?:jpe?g|png|bmp)$", p.path, re.I)):
                candidates.append(self._WEBP_BASE + p.path + ".webp")
            sess = self._img_session()
            deadline = time.time() + 6
            for cand in candidates:
                remain = deadline - time.time()
                if remain <= 0.5:
                    break
                # expose 明文图需爬虫 UA 才回 JPEG，其余正常 UA
                headers = {
                    "User-Agent": (
                        "facebookexternalhit/1.1"
                        if urllib.parse.urlparse(cand).netloc
                        == "expose.eisees.com"
                        else self.headers["User-Agent"]),
                    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
                    "Referer": self.host + "/",
                }
                try:
                    with sess.get(cand, headers=headers,
                                  timeout=(min(2, remain),
                                           min(4, remain)),
                                  verify=False, stream=True,
                                  proxies=sess.proxies or None) as rsp:
                        if rsp.status_code != 200:
                            continue
                        chunks, size = [], 0
                        for chunk in rsp.iter_content(65536):
                            if chunk:
                                chunks.append(chunk)
                                size += len(chunk)
                            if size > 4000000 or time.time() > deadline:
                                break
                        content = b"".join(chunks)
                except Exception:
                    continue
                if content and not self._img_type(content):
                    content = self._decrypt_img(content) or b""
                ctype = self._img_type(content)
                if content and ctype:
                    with cls._lock:
                        old = cls._img_cache.pop(key, None)
                        if old:
                            cls._img_cache_bytes -= len(old[1])
                        cls._img_cache[key] = (ctype, content)
                        cls._img_cache_bytes += len(content)
                        while (len(cls._img_cache) > 240
                               or cls._img_cache_bytes > 48 * 1024 * 1024):
                            _, evicted = cls._img_cache.popitem(last=False)
                            cls._img_cache_bytes -= len(evicted[1])
                    content = bytes(content)
                    return [200, ctype, content,
                            {"Cache-Control": "max-age=86400",
                             "Content-Length": str(len(content))}]
            return fail
        except Exception:
            return fail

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
                with type(self)._lock:
                    if vod_id in cards:
                        cards.move_to_end(vod_id)
                    cards[vod_id] = (title, self._fix_url(pic))
                    while len(cards) > 300:
                        cards.popitem(last=False)
                dm = re.search(r'(\d{1,2}:\d{2}(?::\d{2})?)',
                               page[m.end():m.end() + 600])
                videos.append({
                    "vod_id": vod_id,
                    "vod_name": title,
                    "vod_pic": self._proxy_pic(pic),
                    "vod_remarks": dm.group(1) if dm else "",
                })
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
                               "vod_pic": "", "vod_remarks": ""})
        return videos

    def _diag_card(self):
        return {
            "vod_id": "diag",
            "vod_name": "⚠ 91视频 加载失败，点开看说明",
            "vod_pic": "",
            "vod_remarks": "网络连不上镜像",
            "vod_content": ("本次请求主镜像与候选镜像都未返回页面。"
                            "返回重新进入分类即会从主镜像重试；"
                            "持续失败多为当前网络拦截镜像域名或"
                            "镜像已更换，可换网络或更新接口 ext。"),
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
        limit = len(videos) or 23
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
                          for t, n in _CATEGORIES],
                "filters": {}, "list": []}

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
                    "limit": 23, "total": 23}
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
                        "vod_pic": self._proxy_pic(pic) if pic else "",
                        "vod_remarks": "", "vod_content": title,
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
            # og 明文（expose+auth）优先于加密 poster，走 proxy
            if "auth=" in og or not pic:
                pic = og
        url, _ = self._playback(video_id, path) if video_id else ("", {})
        remarks = "" if url else "播放接口未返回直链"
        return {
            "vod_id": vod_id,
            "vod_name": title,
            "vod_pic": self._proxy_pic(pic) if pic else "",
            "vod_remarks": remarks,
            "vod_content": (title + "\n" + remarks) if remarks else title,
            "vod_play_from": "91视频",
            "vod_play_url": ("HLS$" + url) if url
                            else ("播放$" + self.host + path),
        }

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
            return {"parse": 0, "jx": 0, "playUrl": "", "url": play_id,
                    "header": json.dumps(headers)}
        return {"parse": 1, "jx": 0, "playUrl": "", "url": play_id,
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
