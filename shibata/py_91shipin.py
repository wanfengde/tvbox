# -*- coding: utf-8 -*-
"""91视频（91porna 系） TVBox / 影视仓 Python 源（91porna 国内镜像 /comic/ 结构）。

极简请求层（照 GitHub 成熟 py 源的单 host 写法）：
- 单 host 优先：ext 或默认大陆 .cc 镜像为唯一主 host；本次请求失败
  才顺序试下一个候选，下次请求仍从主 host 开始。无拉黑/冷却/负缓存/
  好域名/熔断等跨请求状态机，无预取/竞速/后台线程/封面闸。
- timeout=15 宽松，无总时限 deadline、无镜像预算；分类一次请求出列表，
  homeContent 秒回静态分类不抓站，playerContent 直接 parse:0 不探测。
- 每次响应必关闭（with），页面/封面分 Session 分连接池且
  pool_block=False，封面并发不占页面连接、不排队等池；类级状态只有
  有界小 dict（封面 120 / 卡片 300，满则清空），无无限增长。
- 封面 AES-128-CBC 加密：proxyUrl({'type': 'img', 'url': pic}) 整串
  传递（与 51吃瓜对齐），localProxy 同步抓取解密，JPEG 原图优先、
  WebP 仅兜底（部分壳不渲染 WebP）；auth_key 等查询串整串传递，
  被壳拆成独立参数时拼回。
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
    # 封面 AES-128-CBC（前端 lazyload.js，ASCII 16 字节 key/iv）
    IMG_KEY = b"f5d965df75336270"
    IMG_IV = b"97b60394abc2fbe1"
    _WEBP_BASE = "https://new2.hfdqcn.cn"
    _WEBP_HOSTS = ("pic.hfdqcn.cn", "new.hfdqcn.cn", "image.hfdqcn.cn")
    # 类级状态仅此几项且全部有界：满则清空，不记失败、不记域名状态
    _sess = None           # 页面 Session（与封面分池）
    _img_sess = None       # 封面 Session
    _img_cache = {}        # 去查询串路径 -> (类型, 字节)，上限 120
    _cards = {}            # vod_id -> (标题, 原始封面)，上限 300
    _play_headers = {}     # 最近一次播放的 CDN 鉴权头
    _play_by_url = {}      # m3u8 url -> 鉴权头，上限 16
    _aes_tables = None     # 纯 Python AES 解密表，只建一次
    _crypto_aes = False    # False=未探测，None=无 Crypto/cryptography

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

    def _img_session(self):
        cls = type(self)
        if cls._img_sess is None:
            cls._img_sess = self._make_session(20)
        return cls._img_sess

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

    # ---------- 封面：简单 proxy + 同步解密，无闸无队列 ----------
    def _fix_url(self, url):
        url = html.unescape(str(url or "")).strip()
        if url.startswith("//"):
            return "https:" + url
        if url.startswith("/"):
            return self.host + url
        return url

    def _proxy_pic(self, pic):
        pic = self._fix_url(pic)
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
            return (proxy + sep + "type=img&url="
                    + urllib.parse.quote(pic, safe=""))
        return pic

    @classmethod
    def _aes_tables_build(cls, key):
        if cls._aes_tables is not None:
            return cls._aes_tables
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
        cls._aes_tables = (Td, inv_sbox, rk)
        return cls._aes_tables

    @classmethod
    def _aes_cbc_decrypt_pure(cls, data, key, iv):
        Td, inv_sbox, rk = cls._aes_tables_build(key)
        T0, T1, T2, T3 = Td
        sb = inv_sbox
        out = bytearray()
        prev = int.from_bytes(iv, 'big')
        r0, rounds, r10 = rk[0], rk[1:10], rk[10]
        for off in range(0, len(data) - 15, 16):
            blk = data[off:off + 16]
            s0 = int.from_bytes(blk[0:4], 'big') ^ r0[0]
            s1 = int.from_bytes(blk[4:8], 'big') ^ r0[1]
            s2 = int.from_bytes(blk[8:12], 'big') ^ r0[2]
            s3 = int.from_bytes(blk[12:16], 'big') ^ r0[3]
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
            pl = ((((sb[s0 >> 24] << 24) | (sb[s3 >> 16 & 255] << 16)
                    | (sb[s2 >> 8 & 255] << 8) | sb[s1 & 255]) ^ r10[0]) << 96
                  | (((sb[s1 >> 24] << 24) | (sb[s0 >> 16 & 255] << 16)
                      | (sb[s3 >> 8 & 255] << 8) | sb[s2 & 255]) ^ r10[1]) << 64
                  | (((sb[s2 >> 24] << 24) | (sb[s1 >> 16 & 255] << 16)
                      | (sb[s0 >> 8 & 255] << 8) | sb[s3 & 255]) ^ r10[2]) << 32
                  | ((sb[s3 >> 24] << 24) | (sb[s2 >> 16 & 255] << 16)
                     | (sb[s1 >> 8 & 255] << 8) | sb[s0 & 255]) ^ r10[3])
            cur = int.from_bytes(blk, 'big')
            out += (pl ^ prev).to_bytes(16, 'big')
            prev = cur
        return bytes(out)

    def _decrypt_img(self, data):
        try:
            cls = type(self)
            if cls._crypto_aes is False:
                try:
                    from Crypto.Cipher import AES
                    cls._crypto_aes = ('pycryptodome', AES)
                except ImportError:
                    try:
                        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
                        cls._crypto_aes = ('cryptography',
                                           (Cipher, algorithms, modes))
                    except ImportError:
                        cls._crypto_aes = None
            if cls._crypto_aes and cls._crypto_aes[0] == 'pycryptodome':
                AES = cls._crypto_aes[1]
                dec = AES.new(self.IMG_KEY, AES.MODE_CBC,
                              self.IMG_IV).decrypt(data)
            elif cls._crypto_aes:
                Cipher, algorithms, modes = cls._crypto_aes[1]
                d = Cipher(algorithms.AES(self.IMG_KEY),
                           modes.CBC(self.IMG_IV)).decryptor()
                dec = d.update(data) + d.finalize()
            else:
                dec = self._aes_cbc_decrypt_pure(data, self.IMG_KEY,
                                                 self.IMG_IV)
            if dec[:3] == b'\xff\xd8\xff':
                end = dec.rfind(b'\xff\xd9')
                return dec[:end + 2] if end != -1 else dec
            if (dec[:8] == b'\x89PNG\r\n\x1a\n' or dec[:4] == b'GIF8'
                    or (dec[:4] == b'RIFF' and dec[8:12] == b'WEBP')):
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
                 if k not in ("type", "url", "siteKey", "do")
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
        try:
            if isinstance(param, str):
                param = dict(urllib.parse.parse_qsl(param))
            param = param or {}
            if param.get("type") != "img":
                return [404, "text/plain", "", {}]
            url = self._proxy_param_url(param)
            if not url.startswith("http"):
                return [404, "text/plain", "", {}]
            cls = type(self)
            p = urllib.parse.urlparse(url)
            # 缓存键去查询串：auth_key 轮换仍命中同一封面
            key = p.scheme + "://" + p.netloc + p.path
            hit = cls._img_cache.get(key)
            if hit:
                return [200, hit[0], hit[1], {}]
            # JPEG 原图优先，WebP 版（同路径 .webp）仅原图失败时兜底
            candidates = [url]
            if (p.netloc in self._WEBP_HOSTS
                    and re.search(r"\.(?:jpe?g|png|bmp)$", p.path, re.I)):
                candidates.append(self._WEBP_BASE + p.path + ".webp")
            headers = dict(self.headers)
            headers["Accept"] = "image/avif,image/webp,image/apng,image/*,*/*;q=0.8"
            headers["Sec-Fetch-Dest"] = "image"
            headers["Sec-Fetch-Mode"] = "no-cors"
            headers["Sec-Fetch-Site"] = "cross-site"
            headers.pop("Sec-Fetch-User", None)
            headers.pop("Upgrade-Insecure-Requests", None)
            sess = self._img_session()
            for cand in candidates:
                try:
                    with sess.get(cand, headers=headers, timeout=15,
                                  verify=False,
                                  proxies=sess.proxies or None) as rsp:
                        content = rsp.content if rsp.status_code == 200 else b""
                except Exception:
                    continue
                if content and not self._img_type(content):
                    content = self._decrypt_img(content) or b""
                ctype = self._img_type(content)
                if content and ctype:
                    if len(cls._img_cache) >= 120:
                        cls._img_cache.clear()
                    cls._img_cache[key] = (ctype, content)
                    return [200, ctype, content, {}]
            return [404, "text/plain", "", {}]
        except Exception:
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
                if len(cards) >= 300:
                    cards.clear()
                cards[vod_id] = (title, self._fix_url(pic))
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
        limit = len(videos) or 24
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
                    "limit": 24, "total": 24}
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
        if not pic:
            m = re.search(
                r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"',
                page)
            if m:
                pic = html.unescape(m.group(1))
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
