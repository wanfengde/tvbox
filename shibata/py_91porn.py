# -*- coding: utf-8 -*-
"""91porn TVBox / 影视仓 Python 源（国内镜像版）。

不再靠 91porn.com 原站出数据，改按 91porna 国内镜像站 /comic/ 结构解析
（2026-12-21 真站实测，镜像站分类与 91porn 原分类一一对应）：
- 国内镜像优先：thu.taxjmxznkl.cc / pku.mpivzdvwqk.cc /
  fdu.usjbnjokx.cc（2026-12-21 发布页 dizhi8.pages.dev publish.js
  当期大陆 .cc 后缀 taxjmxznkl/mpivzdvwqk/usjbnjokx + 子域表拼成，
  阿里/腾讯 DoH 均正常解析到 CloudFront、未见污染；会 302 到当期
  随机子域，源会记住跳转后的可用域名），其次旧镜像
  core.zfkdappyks.cc（仍可达但已不在发布页当期名单），最后
  91porna.com 海外主域；
  镜像全挂时自动从永久发布页 dizhi8.pages.dev（publish.js 域名后缀+
  子域表）与主域页脚「最新地址」发现新镜像（每小时最多一次；
  旧入口 91pornd.com 实测已停放，不再使用）
- 分类：/comic/index/video?category=play|now_hot|new_update|original|
        now_month_hot|month_hot|now_month_collect|max_collect|
        now_month_comment|hd|ten_minutes|twenty_minutes，及日本AV
        /comic/index/av；搜索 /comic/index/search?keyword=&page=
- 详情：/comic/index/detail?video_key=数字、/comic/index/avdetail?video_key=字母
- 播放：POST /api/videos/{videoId}/playback 空 JSON ->
        data.streams.main（m3u8）+ data.cdn 鉴权头 x-cdn-auth / x-cdn-app；
        playerContent 对 m3u8 做真直链门禁（拉取验证 #EXTM3U）才 parse:0
- 请求层照 adult fetch 模式：总时限 6 秒、单请求 timeout(1, 2.5) 按剩余
  收缩、stream 限流读取、30 分钟类级缓存、坏域名 60 秒类级拉黑、
  类级记住可用域名、共享 Session、全套 Chrome 头、广告标题过滤

ext 示例：字符串域名 "https://thu.taxjmxznkl.cc"（排第一），或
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
from base.spider import Spider


_AD_RE = re.compile(
    r'(广告|推广|棋牌|博彩|赌场|彩票|开户|注册送|下载APP|下载app|官方网址'
    r'|最新地址|防走失|点击进入|福利群|加微信|加QQ|telegram|电报群)', re.I)

# 分类：(type_id, type_name)，贴合 91porn 原有分类语义，
# 映射到 91porna 镜像站真实分类（站内标签实测一致）
_CATEGORIES = [
    ("v:play", "正在播放"),
    ("v:original", "91原创"),
    ("v:now_hot", "当前最热"),
    ("v:now_month_hot", "本月最热"),
    ("v:month_hot", "上月最热"),
    ("v:new_update", "最近更新"),
    ("v:now_month_collect", "本月收藏"),
    ("v:max_collect", "收藏最多"),
    ("v:now_month_comment", "本月讨论"),
    ("v:hd", "高清"),
    ("v:ten_minutes", "10分钟以上"),
    ("v:twenty_minutes", "20分钟以上"),
    ("av", "日本AV"),
]

# 旧版（原站）type_id 兼容映射，老收藏/历史记录点进来不至于空白；
# 最近加精(rf)/非付费(nonpaid) 镜像站无对应，分别落到最近更新/正在播放
_LEGACY_TID = {
    "index": "v:play",
    "ori": "v:original",
    "hot": "v:now_hot",
    "top": "v:now_month_hot",
    "top_m1": "v:month_hot",
    "rf": "v:new_update",
    "tf": "v:now_month_collect",
    "mf": "v:max_collect",
    "md": "v:now_month_comment",
    "hd": "v:hd",
    "nonpaid": "v:play",
    "long": "v:ten_minutes",
    "longer": "v:twenty_minutes",
}


class Spider(Spider):
    name = "91porn"
    # 国内镜像排第一，原站 91porn.com 不入列（国内打不开，不靠它出数据）
    _default_hosts = ["https://thu.taxjmxznkl.cc",
                      "https://pku.mpivzdvwqk.cc",
                      "https://fdu.usjbnjokx.cc",
                      "https://core.zfkdappyks.cc",
                      "https://91porna.com"]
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
    # 类级状态：壳重建实例也不丢
    _cache = {}            # path -> (时间戳, 页面文本)，30 分钟
    _cache_ttl = 1800
    _bad_hosts = {}        # 域名 -> 拉黑到期时间戳（60 秒）
    _good_host = ""        # 最近验证可用的域名，优先试
    _last_discover = 0
    _session_obj = None
    _lock = threading.Lock()
    _play_headers = {}
    _probed = {}           # m3u8 url -> 验证通过时间戳（真直链门禁缓存）
    # 封面图 AES-CBC 加密（与 51吃瓜同方案，2026-12-21 实测可解出 JPEG）
    IMG_KEY = b'f5d965df75336270'
    IMG_IV = b'97b60394abc2fbe1'

    def __init__(self):
        try:
            super().__init__()
        except Exception:
            pass

    def getName(self):
        return "91porn"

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
        # 实例副本，避免改类级默认 hosts/headers 串到其他实例
        self.hosts = list(type(self)._default_hosts)
        self.host = self.hosts[0]
        self.headers = dict(type(self).headers)
        self.header = self.headers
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
                raw = cfg  # 字符串域名，如 https://thu.taxjmxznkl.cc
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
        self.headers["Referer"] = self.host + "/"
        if cookie:
            base = self.headers.get("Cookie", "")
            self.headers["Cookie"] = (
                base + "; " + cookie if base else cookie)

    # ---------- 请求（adult fetch 模式） ----------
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
        if getattr(self, "headers", None) is not None:
            self.headers["Referer"] = host + "/"

    def _mark_bad(self, host):
        cls = type(self)
        with cls._lock:
            cls._bad_hosts[host] = time.time() + 60
            if cls._good_host == host:
                cls._good_host = ""

    def _fetch_once(self, url, deadline, referer=""):
        """单请求 timeout(1, 2.5)（临近总时限时收紧读超时），stream 读取。
        返回 (状态码, 文本, 跳转后域名)。不用壳 fetch（无超时会转圈挂起）。"""
        rem = deadline - time.time()
        read = max(0.8, min(2.5, rem - 0.5))
        headers = dict(self.headers)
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
            final = ""
            m = re.match(r"(https?://[^/]+)", rsp.url or "")
            if m:
                final = m.group(1)
            return (rsp.status_code,
                    b"".join(chunks).decode("utf-8", "ignore"), final)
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
        # 必须是镜像站 /comic/ 结构页，防止无关 200 页污染缓存
        return ("video_key=" in text or "videoId" in text
                or "_detail_" in text
                or ("91porn" in low and "/comic/" in text))

    @staticmethod
    def _adoptable(host):
        """跳转后域名只收镜像系（随机 .cc / 91porna 主域），防劫持跳转。"""
        return bool(re.match(r"https://[a-z0-9.-]+\.cc$", host or "")
                    or re.match(r"https://(www\.)?91porna\.(com|io|tv)$",
                                host or ""))

    def _discover_hosts(self, deadline):
        """现有域名全挂时发现新国内镜像：永久发布页 dizhi8.pages.dev 的
        publish.js 给出当期 .cc 后缀与子域表，拼候选逐个验证像本站才
        采用；发布页不可达再看 91porna.com 页脚「最新地址」。
        每小时最多自动找一次，且必须在本次总时限内完成。"""
        cls = type(self)
        now = time.time()
        if now - cls._last_discover < 3600 or deadline - now < 1.5:
            return []
        cls._last_discover = now
        candidates = []
        try:
            _, js, _ = self._fetch_once(
                "https://dizhi8.pages.dev/publish.js", deadline)
        except Exception:
            js = ""
        if js:
            suffixes = []
            m = re.search(r"var urls=\[(.*?)\]", js, re.S)
            if m:
                suffixes = re.findall(r"'([a-z0-9.-]+\.cc)'", m.group(1))
            subs = []
            m = re.search(r"var subdomains = \[(.*?)\]", js, re.S)
            if m:
                subs = re.findall(r"'([a-z]+)'", m.group(1))
            for sub in (subs[:3] or ["thu", "pku", "fdu"]):
                for suf in suffixes:
                    cand = "https://%s.%s" % (sub, suf)
                    if cand not in candidates and cand not in self.hosts:
                        candidates.append(cand)
            # 发布页的永久域名兜底（主域别名，同样要验证结构）
            for cand in re.findall(
                    r"'(https://91porna\.(?:io|tv))'", js):
                if cand not in candidates and cand not in self.hosts:
                    candidates.append(cand)
        if not candidates and deadline - time.time() >= 2:
            try:
                _, page, _ = self._fetch_once(
                    "https://91porna.com/", deadline)
            except Exception:
                page = ""
            for m in re.finditer(
                    r"91porn最新地址.{0,200}?https://([a-z0-9.-]+\.cc)",
                    page or "", re.S):
                cand = "https://" + m.group(1)
                if cand not in candidates and cand not in self.hosts:
                    candidates.append(cand)
        for cand in candidates[:4]:
            if deadline - time.time() < 1:
                break
            try:
                status, page, final = self._fetch_once(
                    cand + "/comic/index/video?category=play",
                    deadline, referer=cand + "/")
            except Exception:
                self._mark_bad(cand)
                continue
            if self._valid_page(status, page) and "video_key=" in page:
                good = final if self._adoptable(final) else cand
                self.hosts = [good] + [h for h in self.hosts if h != good]
                self._mark_good(good)
                # 验证页就是正在播放第1页，入缓存免得时限耗尽后二次请求
                with cls._lock:
                    cls._cache["/comic/index/video?category=play"] = (
                        time.time(), page)
                    cls._cache["/comic/index/video?category=play&page=1"] = (
                        time.time(), page)
                return [good]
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
                    status, text, final = self._fetch_once(
                        host + path, deadline, referer=host + "/")
                except Exception:
                    self._mark_bad(host)
                    continue
                if self._valid_page(status, text):
                    # 镜像入口常 302 到当期随机子域：记住它，下次直连
                    good = host
                    if final and final != host and self._adoptable(final):
                        good = final
                        if good not in self.hosts:
                            self.hosts = [good] + list(self.hosts)
                    self._mark_good(good)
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

    # ---------- 封面代理（加密图解密） ----------
    def _fix_url(self, url):
        url = html.unescape(str(url or "").strip())
        if url.startswith("//"):
            return "https:" + url
        if url.startswith("/"):
            return self.host + url
        return url

    def _proxy_pic(self, pic):
        pic = self._fix_url(pic)
        if not (pic or '').startswith('http'):
            return pic or ''
        # 优先壳的 proxyUrl（自动带 siteKey），其次 getProxyUrl 拼接；
        # getProxyUrl 可能不带 '?'，不能盲目拼 '&'
        try:
            return self.proxyUrl({'type': 'img', 'url': pic})
        except Exception:
            pass
        try:
            proxy = self.getProxyUrl()
        except Exception:
            proxy = ''
        if proxy:
            sep = '&' if '?' in proxy else '?'
            return proxy + sep + 'type=img&url=' + urllib.parse.quote(pic, safe='')
        return pic

    @staticmethod
    def _aes_cbc_decrypt_pure(data, key, iv):
        def mul(a,b):
            r=0
            while b:
                if b&1:r^=a
                a=((a<<1)^(0x1B if a&0x80 else 0))&0xFF;b>>=1
            return r
        def pw(a,e):
            r=1
            while e:
                if e&1:r=mul(r,a)
                a=mul(a,a);e>>=1
            return r
        sbox=[]
        for i in range(256):
            inv=0 if i==0 else pw(i,254);s=inv
            for sh in (1,2,3,4):s^=((inv<<sh)|(inv>>(8-sh)))&0xFF
            sbox.append((s^0x63)&0xFF)
        inv_sbox=[0]*256
        for i,v in enumerate(sbox):inv_sbox[v]=i
        Td=[[],[],[],[]]
        for x in range(256):
            v=inv_sbox[x]
            a,b,c,d=mul(v,14),mul(v,9),mul(v,13),mul(v,11)
            Td[0].append(a<<24|b<<16|c<<8|d)
            Td[1].append(d<<24|a<<16|b<<8|c)
            Td[2].append(c<<24|d<<16|a<<8|b)
            Td[3].append(b<<24|c<<16|d<<8|a)
        w=list(key);rcon=1
        for i in range(4,44):
            t=w[(i-1)*4:i*4]
            if i%4==0:
                t=[sbox[t[1]]^rcon,sbox[t[2]],sbox[t[3]],sbox[t[0]]];rcon=mul(rcon,2)
            for j in range(4):w.append(w[(i-4)*4+j]^t[j])
        W=[int.from_bytes(bytes(w[i*4:i*4+4]),'big') for i in range(44)]
        def im(x):
            a,b,c,d=x>>24&255,x>>16&255,x>>8&255,x&255
            return (mul(a,14)^mul(b,11)^mul(c,13)^mul(d,9))<<24|(mul(a,9)^mul(b,14)^mul(c,11)^mul(d,13))<<16|(mul(a,13)^mul(b,9)^mul(c,14)^mul(d,11))<<8|(mul(a,11)^mul(b,13)^mul(c,9)^mul(d,14))
        rk=[W[40:]]+[[im(x) for x in W[r*4:r*4+4]] for r in range(9,0,-1)]+[W[:4]]
        out=bytearray();prev=int.from_bytes(iv,'big')
        T0,T1,T2,T3=Td
        for off in range(0,len(data)-15,16):
            blk=data[off:off+16]
            s=[int.from_bytes(blk[j*4:j*4+4],'big')^rk[0][j] for j in range(4)]
            for rnd in range(1,10):
                k=rk[rnd]
                s=[T0[s[j]>>24&255]^T1[s[(j-1)%4]>>16&255]^T2[s[(j-2)%4]>>8&255]^T3[s[(j-3)%4]&255]^k[j] for j in range(4)]
            k=rk[10];pl=bytearray()
            for j in range(4):
                word=bytes((inv_sbox[s[j]>>24&255],inv_sbox[s[(j-1)%4]>>16&255],inv_sbox[s[(j-2)%4]>>8&255],inv_sbox[s[(j-3)%4]&255]))
                pl+=(int.from_bytes(word,'big')^k[j]).to_bytes(4,'big')
            cur=int.from_bytes(blk,'big')
            out+=(int.from_bytes(pl,'big')^prev).to_bytes(16,'big');prev=cur
        return bytes(out)

    def _decrypt_img(self, data):
        try:
            try:
                from Crypto.Cipher import AES
                dec = AES.new(self.IMG_KEY, AES.MODE_CBC, self.IMG_IV).decrypt(data)
            except ImportError:
                try:
                    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
                    d = Cipher(algorithms.AES(self.IMG_KEY), modes.CBC(self.IMG_IV)).decryptor()
                    dec = d.update(data) + d.finalize()
                except ImportError:
                    # 壳内无 Crypto/cryptography 时纯 Python 兜底，
                    # 否则加密封面在壳端全部不显示
                    dec = self._aes_cbc_decrypt_pure(data, self.IMG_KEY, self.IMG_IV)
            if dec[:3] == b'\xff\xd8\xff':
                end = dec.rfind(b'\xff\xd9')
                return dec[:end + 2] if end != -1 else dec
            if dec[:8] == b'\x89PNG\r\n\x1a\n' or dec[:4] == b'GIF8' or (dec[:4] == b'RIFF' and dec[8:12] == b'WEBP'):
                pad = dec[-1]
                return dec[:-pad] if 0 < pad <= 16 else dec
            return None
        except Exception:
            return None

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
            try:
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
                    "vod_pic": self._proxy_pic(pic),
                    "vod_remarks": dm.group(1) if dm else "",
                })
            except Exception:
                continue
        if videos:
            return videos
        # 兜底：卡片结构变化时以详情链接为锚就近取标题/封面
        for m in re.finditer(
                r'href="/comic/index/(detail|avdetail)\?video_key=([A-Za-z0-9]+)"',
                page or ""):
            try:
                kind, key = m.groups()
                vod_id = key if kind == "detail" else "av:" + key
                if vod_id in seen:
                    continue
                block = page[m.start():m.start() + 1500]
                tm = (re.search(r'alt="([^"]{2,})"', block)
                      or re.search(r'<h3[^>]*>([^<]+)</h3>', block)
                      or re.search(r'title="([^"]{2,})"', block))
                pm = re.search(r'<img[^>]+(?:data-src|src)="([^"]+)"', block)
                title = html.unescape(tm.group(1)).strip() if tm else ""
                if not title or _AD_RE.search(title):
                    continue
                seen.add(vod_id)
                dm = re.search(r'(\d{1,2}:\d{2}(?::\d{2})?)', block)
                videos.append({
                    "vod_id": vod_id,
                    "vod_name": title,
                    "vod_pic": self._proxy_pic(pm.group(1)) if pm else "",
                    "vod_remarks": dm.group(1) if dm else "",
                })
            except Exception:
                continue
        return videos

    def _list_result(self, videos, pg, page=""):
        """真实分页：页面分页器带 data-rec-total 与最大 page=，不伪造。"""
        pagecount, total = pg, 0
        m = re.search(r'data-rec-total="(\d+)"', page or "")
        if m:
            total = int(m.group(1))
        pages = [int(x) for x in re.findall(r'page=(\d+)', page or "")]
        if pages:
            pagecount = max(max(pages), pg)
        limit = len(videos)
        if not limit and total and pagecount:
            limit = -(-total // pagecount)
        if not total:
            total = (pagecount - 1) * limit + len(videos) if videos else 0
        return {
            "list": videos,
            "page": pg,
            "pagecount": pagecount,
            "limit": limit or 30,
            "total": total,
        }

    def _category_path(self, tid, pg):
        tid = _LEGACY_TID.get(tid, tid)
        if tid == "av":
            # /comic/index/av 是聚合页不翻页，cate 列表才有真实分页
            return "/comic/av/cate?type=play&page=%d" % pg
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
    def homeContent(self, filter):
        # filter 未用：无筛选配置，秒回分类+空列表，推荐走 homeVideoContent
        return {'class': [{'type_id': t, 'type_name': n} for t, n in _CATEGORIES], 'filters': {}, 'list': []}

    def homeVideoContent(self):
        try:
            return {"list": self._parse_cards(
                self._fetch("/comic/index/video?category=play&page=1"))}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg, filter, extend):
        # filter/extend 未用：本站分类无筛选维度
        try:
            pg = max(int(pg), 1)
        except Exception:
            pg = 1
        try:
            page = self._fetch(self._category_path(str(tid), pg))
            videos = self._parse_cards(page)
        except Exception:
            page, videos = "", []
        return self._list_result(videos, pg, page)

    def searchContent(self, key, quick, pg='1'):
        # quick 未用：快速搜索与普通搜索同接口
        try:
            pg = max(int(pg), 1)
        except Exception:
            pg = 1
        path = ("/comic/index/search?keyword=%s&page=%d"
                % (urllib.parse.quote(str(key)), pg))
        try:
            page = self._fetch(path)
            videos = self._parse_cards(page)
        except Exception:
            page, videos = "", []
        return self._list_result(videos, pg, page)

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
                    headers=dict(self.headers, Referer=host + referer_path),
                    timeout=(1, max(0.8, min(2.5, rem - 0.5))),
                    verify=False)
                data = (rsp.json() or {}).get("data") or {}
            except Exception:
                continue
            streams = data.get("streams") or {}
            url = streams.get("main") or streams.get("hevc") or ""
            if url:
                headers = {"User-Agent": self.headers["User-Agent"],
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
        return {"list": [self._detail_one(str(i)) for i in (ids or [])]}

    def _detail_one(self, vod_id):
        # 旧版原站 viewkey 收藏无法在镜像站定位，如实保留 id 走详情页兜底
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
        return {
            "vod_id": vod_id,
            "vod_name": title,
            "vod_pic": self._proxy_pic(pic),
            "vod_remarks": "",
            "vod_content": title,
            "vod_play_from": "91porn",
            "vod_play_url": play_url,
        }

    def _probe_media(self, url, headers):
        """真直链门禁：m3u8 必须实拉到 #EXTM3U、mp4 必须像媒体响应，
        才允许 parse:0；验证通过的 URL 类级缓存 5 分钟免重复拉。"""
        cls = type(self)
        with cls._lock:
            ts = cls._probed.get(url, 0)
        if time.time() - ts < 300:
            return True
        chunk, ctype = b"", ""
        deadline = time.time() + 6
        for _ in range(2):
            rem = deadline - time.time()
            if rem < 1:
                break
            try:
                rsp = self._session().get(
                    url, headers=headers,
                    timeout=(1, max(0.8, min(2.5, rem - 0.5))),
                    verify=False, stream=True)
                try:
                    if rsp.status_code != 200:
                        continue
                    chunk = next(rsp.iter_content(8192), b"") or b""
                    ctype = (rsp.headers.get("Content-Type") or "").lower()
                finally:
                    rsp.close()
            except Exception:
                continue
            if chunk:
                break
        if ".m3u8" in url:
            ok = b"#EXTM3U" in chunk[:1024]
        else:
            ok = ("video" in ctype or b"ftyp" in chunk[:16]
                  or b"#EXTM3U" in chunk[:1024])
        if ok:
            with cls._lock:
                cls._probed[url] = time.time()
        return ok

    def playerContent(self, flag, id, vipFlags):
        play_id = str(id or "")
        if ".m3u8" in play_id or ".mp4" in play_id:
            # flag 为线路名，本源只有 91porn 一条线，CDN 鉴权头随线走
            headers = (self._play_headers
                       if flag in ("", "91porn") and self._play_headers
                       else None) or {
                "User-Agent": self.headers["User-Agent"],
                "Referer": self.host + "/"}
            if self._probe_media(play_id, headers):
                return {"parse": 0, "jx": 0, "url": play_id,
                        "header": json.dumps(headers)}
            # 门禁没过不冒充直链，交壳端解析
            return {"parse": 1, "jx": 0, "url": play_id,
                    "header": json.dumps(headers)}
        return {"parse": 1, "jx": 0, "url": play_id,
                "header": json.dumps(self.headers)}

    def getDependence(self):
        return ""

    def localProxy(self, param):
        try:
            if (param or {}).get("type") != "img":
                return [404, "text/plain", "", {}]
            url = (param or {}).get("url", "")
            if not url:
                return [404, "text/plain", "", {}]
            rsp = self._session().get(
                url, headers=dict(self.headers, Referer=self.host + "/"),
                timeout=(1, 2.5), verify=False, stream=True)
            try:
                chunks, size = [], 0
                for chunk in rsp.iter_content(65536):
                    if chunk:
                        chunks.append(chunk)
                        size += len(chunk)
                    if size > 5000000:
                        break
                content = b"".join(chunks)
            finally:
                rsp.close()
            if not content:
                return [404, "text/plain", "", {}]
            if (content[:3] != b'\xff\xd8\xff'
                    and content[:8] != b'\x89PNG\r\n\x1a\n'):
                content = self._decrypt_img(content) or b""
            if not content:
                return [404, "text/plain", "", {}]
            ctype = "image/jpeg"
            if content[:8] == b'\x89PNG\r\n\x1a\n':
                ctype = "image/png"
            elif content[:4] == b'GIF8':
                ctype = "image/gif"
            elif content[:4] == b'RIFF' and content[8:12] == b'WEBP':
                ctype = "image/webp"
            return [200, ctype, content, {}]
        except Exception:
            return [404, "text/plain", "", {}]

    def isVideoFormat(self, url):
        video_exts = ['.m3u8', '.mp4', '.flv', '.mkv', '.avi', '.ts', '.mpg']
        path = str(url or "").lower().split("?")[0]
        return any(ext in path for ext in video_exts)

    def manualVideoCheck(self):
        return False

    def action(self, *args):
        return ""

    def destroy(self):
        pass
