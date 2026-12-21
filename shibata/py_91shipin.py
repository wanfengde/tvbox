# -*- coding: utf-8 -*-
"""91视频（91porna 系）TVBox / 影视仓 Python 源。

2026-12-21 真站实测结构：
- 国内镜像以发布页 dizhi8.pages.dev/publish.js 当期 .cc 后缀为准
  （2026-12-21 复查：taxjmxznkl.cc / mpivzdvwqk.cc / usjbnjokx.cc，
  默认 thu.* 三条排前；旧 core.zfkdappyks.cc 已不在发布页名单、
  仅作后备）。镜像每请求 301 到随机子域 *.acdkrxsaba.cc；
  必须记住跳转后的真实域名直连复用，否则每个分类都重新 DNS+TLS，
  connect 超时 1 秒在国内极易失败（表现为只有首分类/推荐能加载，
  因为它与 homeVideoContent 同路径命中缓存）。最后 91porna.com
  海外主域（发布页明示大陆用户对永久地址建议 VPN/代理）；
  全挂时从永久发布页 dizhi8.pages.dev 的 publish.js 解析当期 .cc
  后缀+子域表拼候选，验证含 video_key= 才采用（旧入口 91pornd.com
  已停放为 GoDaddy lander，不再使用）；发布页不可达再看主域页脚
  「最新地址」。
- 列表 /comic/index/video?category=play|new_update|original|now_month_hot
  /comic/index/av、/comic/av/relvideo?model=&type=theme|tag
  搜索 /comic/index/search?keyword=&page=
- 详情 /comic/index/detail?video_key=数字、/comic/index/avdetail?video_key=字母
- 播放 POST /api/videos/{videoId}/playback -> data.streams.main（m3u8，
  auth_key 在 URL 里）+ data.cdn 鉴权头；playerContent 实拉验证
  #EXTM3U 后才 parse:0，验证不过回退 parse:1 嗅探。
- 封面为 AES-128-CBC 加密二进制（binary/octet-stream、无图片魔数），
  前端 lazyload.js 解密：key/iv 为 16 字节 ASCII；原图 JPEG 解密
  优先（部分壳不渲染 WebP，曾致封面不显示），WebP 版仅兜底，
  经 localProxy 返回真实 JPEG；壳内无 Crypto 时纯 Python AES 兜底
  （解密表类级缓存、只建一次）。封面 URL 带 ?auth_key= 查询串，
  裸拼进 proxyUrl 易被壳端参数解析截断/二次编码（51吃瓜封面无
  查询串故不受影响），故整串 base64url 编码成单参数 u 传递，
  localProxy 解码还原，auth_key 完整无损。解密后图片类级缓存
  30 分钟（按去查询串路径键，auth_key 轮换也命中）+ 在途请求
  合并 + 列表解析后后台预热首屏封面，图片超时 (3, 10)。
- 请求层：总时限 6 秒、单请求 timeout(2, 2.5)、stream 读取、
  30 分钟类级缓存、坏域名拉黑 60 秒、类级记住可用/跳转真实域名、
  ext 域名排第一、真浏览器请求头、广告标题过滤、真实分页解析。
  homeContent 后后台预取主要分类第 1 页、分类页后预取下一页，
  点分类/翻页多为缓存命中。播放不再探测 m3u8（详情已从播放
  接口拿到带鉴权的直链，探测只加延迟），playerContent 直接
  parse:0；详情页与播放接口并行请求。多镜像自动轮换（好域名
  优先、失败拉黑 60 秒轮换下一个、全挂发布页发现新镜像），
  失败不静默空列表：返回诊断卡，点开可见逐镜像尝试记录。

ext 示例：字符串域名 "https://thu.taxjmxznkl.cc"（排第一；勿再填
已过期的 core.zfkdappyks.cc，否则 ext 优先会盖过新默认顺序），或
{"host": "https://镜像"} / {"hosts": ["https://镜像1"], "cookie": ""}
成人站点，仅供成年用户在当地法律允许的范围内使用。
"""

import base64
import html
import json
import re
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


class Spider(Spider):
    # 发布页当期大陆 .cc 镜像排前（2026-12-21 publish.js 三后缀），
    # 旧 core.* 后备、海外主域最后；镜像会 301 到随机子域，
    # 真实域名记住后直连
    _default_hosts = ["https://thu.taxjmxznkl.cc",
                      "https://thu.mpivzdvwqk.cc",
                      "https://thu.usjbnjokx.cc",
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
        "Referer": "https://thu.taxjmxznkl.cc/",
    }
    header = headers
    # 封面 AES-128-CBC（前端 lazyload.js CRYPTO_CONFIG，ASCII 16 字节）
    IMG_KEY = b"f5d965df75336270"
    IMG_IV = b"97b60394abc2fbe1"
    _WEBP_BASE = "https://new2.hfdqcn.cn"
    _WEBP_HOSTS = ("pic.hfdqcn.cn", "new.hfdqcn.cn", "image.hfdqcn.cn")
    # 类级状态：壳重建实例也不丢
    _cache = {}            # path -> (时间戳, 页面文本)，30 分钟
    _cache_ttl = 1800
    _bad_hosts = {}        # 域名 -> 拉黑到期时间戳（60 秒）
    _good_host = ""        # 最近验证可用的真实域名，优先直连
    _redirect_hosts = {}   # 跳转域名 -> 已验证的真实域名
    _last_discover = 0
    _session_obj = None
    _lock = threading.Lock()
    _play_headers = {}
    # 解密后封面缓存：去查询串路径 -> (时间戳, 类型, 字节)，30 分钟，
    # 上限 240 张 / 32MB，超限淘汰最旧；auth_key 轮换仍命中
    _img_cache = OrderedDict()
    _img_cache_bytes = 0
    _img_inflight = {}     # 缓存键 -> Event，同图并发只抓一次
    _img_fail = {}         # 缓存键 -> 失败时间戳，8 秒内不重抓防并发踩踏
    _img_sem = threading.BoundedSemaphore(4)  # 封面并发上限，防挤爆连接池/CDN/GIL
    _prefetching = set()   # 已排入预取队列的页面路径
    _prefetch_active = set()  # 正在实际抓取的预取路径
    _last_diag = {}        # 最近一次用户请求抓取诊断（镜像轮换记录）
    _last_play_diag = {}   # 最近一次播放接口诊断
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
            # ext 排第一；若它已知跳转到真实域名，直接用真实域名优先，
            # 避免每请求再走 301+新 DNS/TLS。ext 刚被拉黑时保留旧可用域名。
            cls = type(self)
            with cls._lock:
                effective = cls._redirect_hosts.get(ext_hosts[0],
                                                    ext_hosts[0])
                if cls._bad_hosts.get(effective, 0) <= time.time():
                    cls._good_host = effective
        self.headers["Referer"] = self.host + "/"
        if cookie:
            self.headers["Cookie"] = cookie

    # ---------- 请求 ----------
    def _session(self):
        cls = type(self)
        if cls._session_obj is None:
            import requests
            with cls._lock:
                if cls._session_obj is None:
                    sess = requests.Session()
                    try:
                        # 默认连接池 10，一屏 23 张封面并发会排队；
                        # 放大池子（封面并发另有信号量限 4）
                        from requests.adapters import HTTPAdapter
                        adapter = HTTPAdapter(pool_connections=16,
                                              pool_maxsize=32,
                                              max_retries=0)
                        sess.mount("https://", adapter)
                        sess.mount("http://", adapter)
                    except Exception:
                        pass
                    cls._session_obj = sess
        return cls._session_obj

    def _ordered_hosts(self):
        """可用真实域名第一，ext/默认顺序为底，跳转域名换成真实域名，
        拉黑中的域名排最后。"""
        cls = type(self)
        with cls._lock:
            good = cls._good_host
            redirect = dict(cls._redirect_hosts)
            bad = dict(cls._bad_hosts)
        hs = []
        for h in list(getattr(self, "hosts", None) or cls._default_hosts):
            h = redirect.get(h, h)
            if h and h not in hs:
                hs.append(h)
        if good:
            if good in hs:
                hs.remove(good)
            hs.insert(0, good)
        now = time.time()
        hs.sort(key=lambda h: 1 if bad.get(h, 0) > now else 0)
        return hs

    def _mark_good(self, host, origin=""):
        cls = type(self)
        with cls._lock:
            cls._good_host = host
            cls._bad_hosts.pop(host, None)
            if origin and origin != host:
                cls._redirect_hosts[origin] = host
                cls._bad_hosts.pop(origin, None)
        self.host = host
        self.headers["Referer"] = host + "/"

    def _mark_bad(self, host):
        cls = type(self)
        with cls._lock:
            cls._bad_hosts[host] = time.time() + 60
            if cls._good_host == host:
                cls._good_host = ""

    @staticmethod
    def _host_of(url):
        p = urllib.parse.urlparse(str(url or ""))
        return p.scheme + "://" + p.netloc if p.netloc else ""

    def _fetch_once(self, url, deadline, referer=""):
        """单请求 timeout(2, 2.5)，stream 读取。连接超时 1 秒在国内
        易误杀好域名、再逐个试其余域名反而更慢，故放宽到 2 秒
        （总时限 6 秒不变）。返回 (状态码, 文本, 跳转后真实域名)。"""
        rem = deadline - time.time()
        read = max(0.8, min(2.5, rem - 0.5))
        headers = dict(self.headers)
        if referer:
            headers["Referer"] = referer
        sess = self._session()
        rsp = sess.get(url, headers=headers, timeout=(2, read),
                       verify=False, stream=True,
                       proxies=sess.proxies or None)
        try:
            chunks, size = [], 0
            for chunk in rsp.iter_content(65536):
                if chunk:
                    chunks.append(chunk)
                    size += len(chunk)
                if size > 1500000 or time.time() > deadline:
                    break
            return (rsp.status_code,
                    b"".join(chunks).decode("utf-8", "ignore"),
                    self._host_of(rsp.url))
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
        return ("video_key=" in text or "videoid" in low
                or "91porn" in low)

    @staticmethod
    def _adoptable(host):
        """跳转后域名只收镜像系（随机 .cc / 91porna 主域），防劫持跳转。"""
        return bool(re.match(r"https://[a-z0-9.-]+\.cc$", host or "")
                    or re.match(r"https://(www\.)?91porna\.(com|io|tv)$",
                                host or ""))

    def _discover_hosts(self, deadline):
        """现有域名全挂时发现新国内镜像：永久发布页 dizhi8.pages.dev 的
        publish.js 给出当期 .cc 后缀与子域表，拼候选逐个验证含
        video_key= 才采用；发布页不可达再看 91porna.com 页脚「最新地址」。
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
                self.hosts = [good] + [h for h in self.hosts
                                       if h != good]
                self._mark_good(good, origin=cand)
                with cls._lock:
                    cls._cache["/comic/index/video?category=play"] = (
                        time.time(), page)
                    cls._cache["/comic/index/video?category=play&page=1"] = (
                        time.time(), page)
                return [good]
            self._mark_bad(cand)
        return []

    def _fetch(self, path, diag=True):
        """多镜像轮换，总时限 6 秒：缓存(30分钟) -> 已验证真实
        域名直连 -> 逐镜像试（失败拉黑 60 秒、自动轮换下一个），
        全挂且有时限余量从发布页发现新镜像再试。全失败返回过期
        缓存（有的话），否则空串；每次尝试记入诊断，空结果时
        由诊断卡呈现，不静默空列表。预取调用 diag=False，不
        覆盖用户请求的诊断。"""
        cls = type(self)
        with cls._lock:
            hit = cls._cache.get(path)
        if hit and time.time() - hit[0] < cls._cache_ttl:
            return hit[1]
        if diag:
            # 该页正在后台预取：等它落缓存（最多 3 秒），
            # 不与预取线程重复抓同一页
            wait_until = time.time() + 3
            while time.time() < wait_until:
                with cls._lock:
                    if path not in cls._prefetch_active:
                        break
                    hit = cls._cache.get(path)
                if hit and time.time() - hit[0] < cls._cache_ttl:
                    return hit[1]
                time.sleep(0.05)
            with cls._lock:
                hit = cls._cache.get(path)
            if hit and time.time() - hit[0] < cls._cache_ttl:
                return hit[1]
        deadline = time.time() + 6
        attempts = []

        def attempt(hosts):
            for host in hosts:
                if deadline - time.time() < 1:
                    attempts.append("%s → 总时限到，未试" % host)
                    break
                t0 = time.time()
                try:
                    status, text, real = self._fetch_once(
                        host + path, deadline, referer=host + "/")
                except Exception as e:
                    attempts.append("%s → %s（%dms）" % (
                        host, type(e).__name__,
                        (time.time() - t0) * 1000))
                    self._mark_bad(host)
                    continue
                if self._valid_page(status, text):
                    good = real if (real and real != host
                                    and self._adoptable(real)) else host
                    attempts.append("%s → OK HTTP %d（%dms）" % (
                        host, status, (time.time() - t0) * 1000))
                    self._mark_good(good, origin=host)
                    with cls._lock:
                        cls._cache[path] = (time.time(), text)
                    return text
                attempts.append(
                    "%s → HTTP %d，页面不像本站（%d 字节，%dms）" % (
                        host, status, len(text or ""),
                        (time.time() - t0) * 1000))
                self._mark_bad(host)
            return None

        hosts = self._ordered_hosts()
        if hosts and all(cls._bad_hosts.get(h, 0) > time.time()
                         for h in hosts):
            adopted = self._discover_hosts(deadline)
            attempts.append("全部镜像拉黑中，发布页发现新镜像：%s"
                            % (adopted or "无"))
            if adopted:
                hosts = self._ordered_hosts()
        text = attempt(hosts)
        if text is None and deadline - time.time() >= 1.5:
            adopted = self._discover_hosts(deadline)
            attempts.append("镜像全失败，发布页发现新镜像：%s"
                            % (adopted or "无（或 1 小时内已找过）"))
            if adopted:
                text = attempt(adopted)
        if diag:
            with cls._lock:
                cls._last_diag = {
                    "path": path, "ts": time.time(),
                    "ok": text is not None, "attempts": attempts,
                    "stale_cache": bool(text is None and hit),
                }
        if text is not None:
            return text
        return hit[1] if hit else ""

    def _diag_text(self, context=""):
        """诊断卡正文：镜像轮换记录 + 当前状态，供失败时呈现，
        不静默空列表。"""
        cls = type(self)
        with cls._lock:
            diag = dict(cls._last_diag)
            play = dict(cls._last_play_diag)
            good = cls._good_host
            bad = {h: int(v - time.time())
                   for h, v in cls._bad_hosts.items()
                   if v > time.time()}
        lines = ["91视频加载诊断" + ("（%s）" % context if context else "")]
        if diag:
            lines.append("请求路径：%s" % diag.get("path", ""))
            lines.append("结果：%s" % (
                "成功" if diag.get("ok") else
                "失败" + ("，已回退过期缓存" if diag.get("stale_cache")
                          else "，无缓存可用")))
            lines.append("镜像轮换记录：")
            lines += ["· " + a for a in diag.get("attempts") or []]
        else:
            lines.append("尚无抓取记录（可能页面已缓存但解析为空，"
                         "站点结构可能已变化）")
        if play and not play.get("ok"):
            lines.append("播放接口记录：")
            lines += ["· " + a for a in play.get("attempts") or []]
        lines.append("当前可用域名：%s" % (good or "无"))
        if bad:
            lines.append("拉黑中（剩余秒）：%s" % "，".join(
                "%s %ds" % kv for kv in bad.items()))
        lines.append("镜像顺序：%s" % " → ".join(self._ordered_hosts()))
        lines.append("处理：稍后重试会自动轮换镜像/发现新镜像；"
                     "持续失败多为当前网络连不上镜像或镜像已更换，"
                     "可更新接口或换网络再试。")
        return "\n".join(lines)

    def _diag_card(self, context=""):
        cls = type(self)
        with cls._lock:
            diag = dict(cls._last_diag)
        attempts = diag.get("attempts") or []
        remarks = ("已轮换 %d 个镜像仍失败·点开看诊断" % len(attempts)
                   if attempts and not diag.get("ok")
                   else "点开看诊断")
        return {
            "vod_id": "diag",
            "vod_name": "⚠ 91视频加载失败（诊断卡）",
            "vod_pic": "",
            "vod_remarks": remarks,
            "vod_content": self._diag_text(context),
        }

    # ---------- 封面 ----------
    def _fix_url(self, url):
        url = html.unescape(str(url or "")).strip()
        if url.startswith("//"):
            return "https:" + url
        if url.startswith("/"):
            return self.host + url
        return url

    def _proxy_pic(self, pic):
        pic = self._fix_url(pic)
        if not (pic or '').startswith('http'):
            return pic or ''
        # 封面 URL 带 ?auth_key= 查询串：裸拼进 proxyUrl 时，壳端
        # 若不编码参数，auth_key 会被当成独立参数截断；若编码，
        # 又可能二次编码。整串 base64url 编成单参数 u（字母表
        # A-Za-z0-9-_、无填充 '='），任何解析方式下都完整无损，
        # localProxy 解码还原。51吃瓜封面无查询串，故裸拼无碍。
        token = base64.urlsafe_b64encode(
            pic.encode('utf-8')).decode('ascii').rstrip('=')
        try:
            return self.proxyUrl({'type': 'img', 'u': token})
        except Exception:
            pass
        try:
            proxy = self.getProxyUrl()
        except Exception:
            proxy = ''
        if proxy:
            sep = '&' if '?' in proxy else '?'
            return proxy + sep + 'type=img&u=' + token
        return pic

    @classmethod
    def _aes_tables_build(cls, key):
        """纯 Python AES 解密表（Td + 轮密钥），类级缓存只建一次；
        此前每张封面都重建一遍，一屏 23 张白耗数秒。"""
        if cls._aes_tables is not None:
            return cls._aes_tables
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
        cls._aes_tables = (Td, inv_sbox, rk)
        return cls._aes_tables

    @classmethod
    def _aes_cbc_decrypt_pure(cls, data, key, iv):
        Td, inv_sbox, rk = cls._aes_tables_build(key)
        T0, T1, T2, T3 = Td
        sb = inv_sbox
        out = bytearray()
        prev = int.from_bytes(iv, 'big')
        r0 = rk[0]
        rounds = rk[1:10]
        r10 = rk[10]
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
                # Crypto/cryptography 只探测一次，别每张封面都走
                # 一遍失败的 import 搜索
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
                # 壳内无 Crypto/cryptography 时纯 Python 兜底，
                # 否则加密封面在壳端全部不显示
                dec = self._aes_cbc_decrypt_pure(data, self.IMG_KEY,
                                                 self.IMG_IV)
            if dec[:3] == b'\xff\xd8\xff':
                end = dec.rfind(b'\xff\xd9')
                return dec[:end + 2] if end != -1 else dec
            if dec[:8] == b'\x89PNG\r\n\x1a\n' or dec[:4] == b'GIF8' or (dec[:4] == b'RIFF' and dec[8:12] == b'WEBP'):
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

    def _fetch_img(self, url):
        # 图片专用头（浏览器 <img> 形态）；超时 (3, 10)：此前
        # (2, 5) 比 51吃瓜的 (3, 8) 还紧，国内连 pic CDN 慢时
        # 连接/首包超时即整屏无封面
        headers = dict(self.headers)
        headers["Accept"] = "image/avif,image/webp,image/apng,image/*,*/*;q=0.8"
        headers["Sec-Fetch-Dest"] = "image"
        headers["Sec-Fetch-Mode"] = "no-cors"
        headers["Sec-Fetch-Site"] = "cross-site"
        headers.pop("Sec-Fetch-User", None)
        headers.pop("Upgrade-Insecure-Requests", None)
        sess = self._session()
        rsp = sess.get(url, headers=headers, timeout=(3, 10),
                       verify=False, stream=True,
                       proxies=sess.proxies or None)
        try:
            if rsp.status_code != 200:
                return b""
            chunks, size = [], 0
            for chunk in rsp.iter_content(65536):
                if chunk:
                    chunks.append(chunk)
                    size += len(chunk)
                if size > 5000000:
                    break
            return b"".join(chunks)
        finally:
            rsp.close()

    @staticmethod
    def _img_key(url):
        """缓存键去查询串：同一封面 auth_key 每次页面刷新都轮换，
        按完整 URL 缓存永远命中不了。"""
        p = urllib.parse.urlparse(url or "")
        return p.scheme + "://" + p.netloc + p.path

    def _img_cache_get(self, key):
        cls = type(self)
        with cls._lock:
            hit = cls._img_cache.get(key)
            if hit and time.time() - hit[0] < cls._cache_ttl:
                cls._img_cache.move_to_end(key)
                return hit[1], hit[2]
            if hit:
                cls._img_cache_bytes -= len(hit[2])
                del cls._img_cache[key]
        return None

    def _img_cache_put(self, key, ctype, content):
        cls = type(self)
        with cls._lock:
            old = cls._img_cache.pop(key, None)
            if old:
                cls._img_cache_bytes -= len(old[2])
            cls._img_cache[key] = (time.time(), ctype, content)
            cls._img_cache_bytes += len(content)
            while (len(cls._img_cache) > 240
                   or cls._img_cache_bytes > 32 * 1024 * 1024):
                _, evicted = cls._img_cache.popitem(last=False)
                cls._img_cache_bytes -= len(evicted[2])

    def _get_img(self, url):
        """取解密后封面 (类型, 字节) 或 None：类级缓存 -> 在途
        合并（预热线程与壳图片加载器同图只抓一次）-> 实抓解密。
        原图 JPEG 优先：部分壳图片加载器不渲染 WebP，WebP 版
        （同路径 .webp、无签名）仅作原图失败时的兜底。"""
        cls = type(self)
        key = self._img_key(url)
        hit = self._img_cache_get(key)
        if hit:
            return hit
        with cls._lock:
            if time.time() - cls._img_fail.get(key, 0) < 8:
                return None
            event = cls._img_inflight.get(key)
            if event is None:
                event = threading.Event()
                cls._img_inflight[key] = event
                leader = True
            else:
                leader = False
        if not leader:
            event.wait(15)
            hit = self._img_cache_get(key)
            if hit:
                return hit
            return self._get_img(url) if event.is_set() else None
        try:
            candidates = [url]
            p = urllib.parse.urlparse(url)
            if (p.netloc in self._WEBP_HOSTS
                    and re.search(r"\.(?:jpe?g|png|bmp)$", p.path, re.I)):
                candidates.append(self._WEBP_BASE + p.path + ".webp")
            with cls._img_sem:
                for cand in candidates:
                    try:
                        content = self._fetch_img(cand)
                    except Exception:
                        continue
                    if not content:
                        continue
                    if not self._img_type(content):
                        content = self._decrypt_img(content) or b""
                    ctype = self._img_type(content)
                    if content and ctype:
                        self._img_cache_put(key, ctype, content)
                        return ctype, content
            with cls._lock:
                cls._img_fail[key] = time.time()
            return None
        finally:
            with cls._lock:
                cls._img_inflight.pop(key, None)
            event.set()

    def _prefetch_covers(self, pics):
        """列表解析后后台预热首屏封面（前 9 张，约一屏）：壳图片
        加载器随后请求时多为缓存命中或在途合并。只预热一屏，
        纯 Python 解密抢 GIL，预热太多会拖慢分类/详情。"""
        todo = []
        for pic in pics[:9]:
            pic = self._fix_url(pic)
            if pic.startswith("http") and not self._img_cache_get(
                    self._img_key(pic)):
                todo.append(pic)
        if not todo:
            return
        def work():
            threads = []
            for pic in todo:
                t = threading.Thread(target=self._get_img, args=(pic,),
                                     daemon=True)
                t.start()
                threads.append(t)
            for t in threads:
                t.join()
        threading.Thread(target=work, daemon=True).start()

    @staticmethod
    def _proxy_param_url(param):
        """从 localProxy 参数还原封面 URL：优先 base64url 的 u；
        兼容旧版 url 参数（反复 unquote 解二次编码；auth_key 被
        壳端拆成独立参数时拼回去，不让签名丢失）。"""
        token = str(param.get("u") or "")
        if token:
            try:
                token = urllib.parse.unquote(token)
                pad = "=" * (-len(token) % 4)
                url = base64.urlsafe_b64decode(
                    token + pad).decode("utf-8", "ignore")
                if url.startswith("http"):
                    return url
            except Exception:
                pass
        url = str(param.get("url") or "")
        for _ in range(3):
            if url.startswith(("http://", "https://")) or "%" not in url:
                break
            url = urllib.parse.unquote(url)
        extra = [(k, v) for k, v in param.items()
                 if k not in ("type", "url", "u", "siteKey", "do")
                 and v not in ("", None)]
        if url.startswith("http") and extra:
            sep = "&" if "?" in url else "?"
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
            got = self._get_img(url)
            if got:
                return [200, got[0], got[1], {}]
            return [404, "text/plain", "", {}]
        except Exception:
            return [404, "text/plain", "", {}]

    # ---------- 列表解析 ----------
    def _parse_cards(self, page):
        """三级兜底：data-src+alt -> src+alt/title -> href+h3 文本。
        卡片：<a href="/comic/index/detail?video_key=ID"><img data-src
        alt="标题"> 时长 </a> <h3>标题</h3>"""
        videos, seen, pics = [], set(), []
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
                try:
                    kind, key, pic, title = m.groups()
                    vod_id = key if kind == "detail" else "av:" + key
                    title = html.unescape(title).strip()
                    if vod_id in seen or not title or _AD_RE.search(title):
                        continue
                    seen.add(vod_id)
                    block = page[m.end():m.end() + 600]
                    dm = re.search(r'(\d{1,2}:\d{2}(?::\d{2})?)', block)
                    pics.append(pic)
                    videos.append({
                        "vod_id": vod_id,
                        "vod_name": title,
                        "vod_pic": self._proxy_pic(pic),
                        "vod_remarks": dm.group(1) if dm else "",
                    })
                except Exception:
                    continue
            if len(videos) >= 5:
                self._prefetch_covers(pics)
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
        if pics:
            self._prefetch_covers(pics)
        return videos

    def _prefetch_paths(self, paths):
        """后台预取页面进缓存（分类第 1 页 / 下一页）：单线程
        顺序抓，不与用户请求抢带宽；已缓存/正在预取的跳过。"""
        cls = type(self)
        todo = []
        with cls._lock:
            for path in paths:
                hit = cls._cache.get(path)
                fresh = hit and time.time() - hit[0] < cls._cache_ttl
                if not fresh and path not in cls._prefetching:
                    cls._prefetching.add(path)
                    todo.append(path)
        if not todo:
            return
        def work():
            for path in todo:
                with cls._lock:
                    cls._prefetch_active.add(path)
                try:
                    self._fetch(path, diag=False)
                except Exception:
                    pass
                finally:
                    with cls._lock:
                        cls._prefetching.discard(path)
                        cls._prefetch_active.discard(path)
        threading.Thread(target=work, daemon=True).start()

    def _list_result(self, page, videos, pg, context=""):
        if not videos:
            # 失败不静默空列表：返回诊断卡（镜像轮换记录可点开看）
            return {"list": [self._diag_card(context)], "page": pg,
                    "pagecount": pg, "limit": 1, "total": 1}
        pages = [int(x) for x in re.findall(
            r'href="[^"]*(?:[?&]|&amp;)page=(\d+)', page or "")]
        pagecount = max(pages) if pages else pg
        if pagecount < pg:
            pagecount = pg
        limit = len(videos) or 24
        return {
            "list": videos,
            "page": pg,
            "pagecount": pagecount,
            "limit": limit,
            "total": pagecount * limit if videos else 0,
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
    def _prefetch_main_categories(self):
        # 后台预取主要分类第 1 页，点分类时多为缓存命中
        self._prefetch_paths([
            self._category_path(tid, 1)
            for tid in ("v:new_update", "v:now_month_hot",
                        "v:original", "av")])

    def homeContent(self, filter=False):
        # list 与 homeVideoContent 同路径，顺带预热真实域名+缓存；
        # 失败时 list 放诊断卡，不静默空列表
        try:
            videos = self._parse_cards(
                self._fetch("/comic/index/video?category=play&page=1"))
        except Exception:
            videos = []
        if videos:
            self._prefetch_main_categories()
        else:
            videos = [self._diag_card("首页推荐")]
        return {
            "class": [{"type_id": t, "type_name": n}
                      for t, n in _CATEGORIES],
            "filters": {},
            "list": videos,
        }

    def homeVideoContent(self):
        try:
            videos = self._parse_cards(
                self._fetch("/comic/index/video?category=play&page=1"))
        except Exception:
            videos = []
        if videos:
            self._prefetch_main_categories()
            return {"list": videos}
        return {"list": [self._diag_card("首页推荐")]}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            pg = max(int(pg), 1)
        except Exception:
            pg = 1
        if str(tid) == "av" and pg > 1:
            # /comic/index/av 为聚合页，实测 page 参数被站点忽略、
            # 无分页链接，只有 1 页；翻页走各 AV 主题分类
            return {"list": [], "page": pg, "pagecount": pg - 1,
                    "limit": 24, "total": 24}
        try:
            page = self._fetch(self._category_path(str(tid), pg))
            videos = self._parse_cards(page)
        except Exception:
            page, videos = "", []
        if videos and str(tid) != "av":
            # 后台预取下一页，翻页多为缓存命中
            self._prefetch_paths(
                [self._category_path(str(tid), pg + 1)])
        return self._list_result(page, videos, pg,
                                 context="分类 %s 第%d页" % (tid, pg))

    def searchContent(self, key, quick, pg="1"):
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
        return self._list_result(page, videos, pg,
                                 context="搜索 %s 第%d页" % (key, pg))

    def _playback(self, video_id, referer_path):
        """POST /api/videos/{id}/playback 取 m3u8 + CDN 鉴权头。
        多镜像轮换：总时限 6 秒、timeout(2, 2.5)、真实域名优先，
        失败自动试下一个镜像；播放接口失败不拉黑域名（页面可能
        仍可用）。尝试记录入诊断。"""
        deadline = time.time() + 6
        sess = self._session()
        attempts = []
        for host in self._ordered_hosts():
            rem = deadline - time.time()
            if rem < 1:
                attempts.append("%s → 总时限到，未试" % host)
                break
            t0 = time.time()
            try:
                rsp = sess.post(
                    host + "/api/videos/%s/playback" % video_id,
                    json={},
                    headers=dict(self.headers, Referer=host + referer_path),
                    timeout=(2, max(0.8, min(2.5, rem - 0.5))),
                    verify=False, proxies=sess.proxies or None)
                data = (rsp.json() or {}).get("data") or {}
                real = self._host_of(rsp.url) or host
                status = rsp.status_code
            except Exception as e:
                attempts.append("%s → %s（%dms）" % (
                    host, type(e).__name__, (time.time() - t0) * 1000))
                continue
            streams = data.get("streams") or {}
            url = streams.get("main") or streams.get("hevc") or ""
            if url and url.startswith("http"):
                attempts.append("%s → OK HTTP %d（%dms）" % (
                    host, status, (time.time() - t0) * 1000))
                headers = {"User-Agent": self.headers["User-Agent"],
                           "Referer": real + "/"}
                cdn = data.get("cdn") or {}
                if cdn.get("authKey") and cdn.get("authValue"):
                    headers[cdn["authKey"]] = cdn["authValue"]
                    if cdn.get("app"):
                        headers["x-cdn-app"] = cdn["app"]
                cls = type(self)
                with cls._lock:
                    cls._play_headers = headers
                    cls._last_play_diag = {"ok": True,
                                           "attempts": attempts}
                good = real if self._adoptable(real) else host
                self._mark_good(good, origin=host)
                return url, headers
            attempts.append("%s → HTTP %d，无播放流（%dms）" % (
                host, status, (time.time() - t0) * 1000))
        cls = type(self)
        with cls._lock:
            cls._last_play_diag = {"ok": False, "attempts": attempts}
        return "", {}

    def _detail_one(self, vod_id):
        if vod_id == "diag":
            return {
                "vod_id": "diag",
                "vod_name": "⚠ 91视频加载失败（诊断卡）",
                "vod_pic": "",
                "vod_remarks": "诊断信息",
                "vod_content": self._diag_text("诊断卡"),
                "vod_play_from": "",
                "vod_play_url": "",
            }
        if vod_id.startswith("av:"):
            path = "/comic/index/avdetail?video_key=" + vod_id[3:]
        else:
            path = "/comic/index/detail?video_key=" + vod_id
        title, pic = vod_id, ""
        video_id = vod_id if vod_id.isdigit() else ""
        # 数字 ID 时播放接口与详情页并行请求，不再串行等两轮
        play_box = {}
        play_thread = None
        if video_id:
            def fetch_play():
                play_box["url"] = self._playback(video_id, path)[0]
            play_thread = threading.Thread(target=fetch_play,
                                           daemon=True)
            play_thread.start()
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
        play_url = ""
        if play_thread is not None:
            play_thread.join(7)
            url = play_box.get("url") or ""
        elif video_id:
            url, _ = self._playback(video_id, path)
        else:
            url = ""
        if url:
            play_url = "HLS$" + url
        if not play_url:
            play_url = "播放$" + (self.host + path)
        failed = not page and not url
        return {
            "vod_id": vod_id,
            "vod_name": title if not failed else "⚠ 加载失败（诊断）",
            "vod_pic": self._proxy_pic(pic) if pic else "",
            "vod_remarks": "点开看诊断" if failed else "",
            "vod_content": (self._diag_text("详情 %s" % vod_id)
                            if failed else title),
            "vod_play_from": "91视频",
            "vod_play_url": play_url,
        }

    def detailContent(self, ids):
        if isinstance(ids, str):
            ids = [ids]
        return {"list": [self._detail_one(str(i)) for i in (ids or [])
                         if str(i)]}

    def playerContent(self, flag, id, vipFlags):
        # 不再探测 m3u8：直链已由详情的播放接口带鉴权下发，
        # 此前实拉验证 #EXTM3U（失败重试两次）纯加播放延迟
        # （本机实测 1.73s，国内更久），直接 parse:0 交播放器
        play_id = str(id or "")
        if ".m3u8" in play_id or ".mp4" in play_id:
            headers = type(self)._play_headers or {
                "User-Agent": self.headers["User-Agent"],
                "Referer": self.host + "/"}
            return {"parse": 0, "jx": 0, "playUrl": "",
                    "url": play_id,
                    "header": json.dumps(headers)}
        return {"parse": 1, "jx": 0, "playUrl": "", "url": play_id,
                "header": json.dumps(self.headers)}

    def getDependence(self):
        return ""

    def isVideoFormat(self, url):
        return bool(re.search(r"\.(m3u8|mp4)(\?|$)", str(url), re.I))

    def manualVideoCheck(self):
        return False

    def action(self, *args):
        return ""

    def destroy(self):
        pass
