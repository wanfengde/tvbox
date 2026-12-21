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
        playerContent 不再探测 m3u8（探测实测要多花约 2 秒），接口给的
        直链直接 parse:0，CDN 鉴权头类级保存（壳重建实例也不丢）
- 请求层照 adult fetch 模式：总时限 6 秒、单请求 timeout(1, 2.5) 按剩余
  收缩、stream 限流读取、30 分钟类级缓存、共享 Session（优先壳注入的
  session 并带 proxies，与 51吃瓜一致）、全套 Chrome 头、广告标题过滤
- 多镜像轮换：用户点击的页面前 3 个未拉黑镜像并行竞速，先返回有效页
  的胜出并记为可用域名；失败域名按连续失败次数退避拉黑（60/180/600
  秒）自动轮换到下一个；全挂时自动发现新镜像。后台预取只试可用域名
  一个，不抢用户点击与封面的带宽
- 分类预取：首页/分类返回后后台预取其余分类第 1 页与下一页（延迟
  2 秒让封面先走、3 并发），同页请求单飞合并，点击时多为缓存命中
- 封面：localProxy 超时 (3, 8) 与 51吃瓜一致（旧版 (1, 2.5) 在国内
  连不上图床就全灭）；类级图片缓存（按图床路径、30 分钟）+ 单飞；
  列表返回后后台预热前 12 张封面；pic 的 auth_key 等参数完整传递，
  壳把参数拆成同级字段时在 localProxy 内拼回
- 诊断卡：镜像全挂时列表不静默空白，返回一张「连接失败，点开看
  诊断」卡片，详情里有各镜像尝试结果/耗时/拉黑状态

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
    _bad_hosts = {}        # 域名 -> 拉黑到期时间戳（退避 60/180/600 秒）
    _host_fails = {}       # 域名 -> 连续失败次数（退避计数，成功清零）
    _good_host = ""        # 最近验证可用的域名，优先试
    _last_discover = 0
    _session_obj = None
    _lock = threading.Lock()
    _play_headers = {}     # 最近一次播放的 CDN 鉴权头
    _play_headers_by_url = {}  # m3u8 url -> 鉴权头（壳重建实例也不丢）
    _fetch_inflight = {}   # path -> Event，同页并发请求单飞合并
    _img_cache = {}        # 图床路径 -> (时间戳, ctype, bytes)，30 分钟
    _img_cache_bytes = 0
    _img_inflight = {}     # 图床路径 -> Event，封面单飞合并
    _card_cache = {}       # vod_id -> (时间戳, 标题, 原始封面)，详情免抓页
    _prefetch_queued = {}  # path -> 入队时间戳，预取去重
    _diag = []             # 最近尝试记录（诊断卡用），最多 30 条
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
        # 优先壳注入的 session（带壳端代理设置，与 51吃瓜一致）；
        # 没有才用类级共享 session，连接池放大供竞速/预取/封面并发
        sess = getattr(self, "session", None)
        if sess is not None and hasattr(sess, "get"):
            return sess
        cls = type(self)
        if cls._session_obj is None:
            import requests
            with cls._lock:
                if cls._session_obj is None:
                    s = requests.Session()
                    try:
                        from requests.adapters import HTTPAdapter
                        ad = HTTPAdapter(pool_connections=20,
                                         pool_maxsize=20)
                        s.mount("https://", ad)
                        s.mount("http://", ad)
                    except Exception:
                        pass
                    cls._session_obj = s
        return cls._session_obj

    @staticmethod
    def _proxies(sess):
        try:
            return sess.proxies or None
        except Exception:
            return None

    def _record_diag(self, kind, target, result, elapsed):
        """记录一次尝试结果供诊断卡展示；target 不带查询参数防签名外泄。"""
        cls = type(self)
        entry = (time.time(), kind, str(target)[:120],
                 str(result)[:80], round(elapsed, 2))
        with cls._lock:
            cls._diag.append(entry)
            del cls._diag[:-30]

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
            cls._host_fails.pop(host, None)
        self.host = host
        if getattr(self, "headers", None) is not None:
            self.headers["Referer"] = host + "/"

    def _mark_bad(self, host):
        """连续失败退避拉黑 60/180/600 秒，自动轮换到下一个镜像；
        成功一次即清零（见 _mark_good）。"""
        cls = type(self)
        with cls._lock:
            fails = cls._host_fails.get(host, 0) + 1
            cls._host_fails[host] = fails
            cls._bad_hosts[host] = time.time() + (60, 180, 600)[
                min(fails, 3) - 1]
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
        sess = self._session()
        rsp = sess.get(url, headers=headers,
                       timeout=(1, read), verify=False,
                       stream=True, proxies=self._proxies(sess))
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

    def _attempt_one(self, host, path, deadline, done=None):
        """单镜像尝试：成功记可用域名+入缓存返回文本，失败退避拉黑
        并记录诊断，返回 None。竞速中已有胜者（done 已置位）时
        不再改拉黑/可用状态，免得慢的落败者误伤好镜像。"""
        cls = type(self)
        t0 = time.time()
        try:
            status, text, final = self._fetch_once(
                host + path, deadline, referer=host + "/")
        except Exception as e:
            if not (done is not None and done.is_set()):
                self._mark_bad(host)
                self._record_diag("页面", host + path.split("?")[0],
                                  type(e).__name__, time.time() - t0)
            return None
        if self._valid_page(status, text):
            if done is not None and done.is_set():
                return None
            # 镜像入口常 302 到当期随机子域：记住它，下次直连
            good = host
            if final and final != host and self._adoptable(final):
                good = final
                if good not in self.hosts:
                    self.hosts = [good] + list(self.hosts)
            self._mark_good(good)
            with cls._lock:
                cls._cache[path] = (time.time(), text)
            self._record_diag("页面", good + path.split("?")[0],
                              "OK %d" % status, time.time() - t0)
            return text
        if not (done is not None and done.is_set()):
            self._mark_bad(host)
            self._record_diag("页面", host + path.split("?")[0],
                              "无效页 status=%s len=%d" % (status, len(text)),
                              time.time() - t0)
        return None

    def _fetch(self, path, race=True, max_hosts=0):
        """总时限 6 秒：缓存(30分钟) -> 多镜像轮换 -> 发现新镜像。
        race=True（用户点击）：前 3 个未拉黑镜像并行竞速，先出有效
        页者胜，其余镜像随后顺序兜底；race=False（后台预取）：
        只顺序试 max_hosts 个（默认 1 个可用域名），不抢带宽。
        同页并发单飞合并（预取进行中点击直接等预取结果）。
        全失败时返回过期缓存（有的话），否则空串，诊断见 _diag。"""
        cls = type(self)
        with cls._lock:
            hit = cls._cache.get(path)
        if hit and time.time() - hit[0] < cls._cache_ttl:
            return hit[1]
        # 单飞：已有同页请求在飞就等它（最多等满一个总时限）
        with cls._lock:
            ev = cls._fetch_inflight.get(path)
            if ev is None:
                ev = threading.Event()
                cls._fetch_inflight[path] = ev
                leader = True
            else:
                leader = False
        if not leader:
            ev.wait(6.5)
            with cls._lock:
                hit2 = cls._cache.get(path)
            if hit2 and time.time() - hit2[0] < cls._cache_ttl:
                return hit2[1]
            if hit2:
                return hit2[1]
            if not race:
                return ""
            # 等的预取失败了，用户点击自己再走一遍竞速流程
            return self._fetch(path, race=race, max_hosts=max_hosts)
        try:
            deadline = time.time() + 6
            hosts = self._ordered_hosts()
            now = time.time()
            # 域名全在拉黑中：先给发现新镜像一个机会，别把时限耗在坏域名上
            if hosts and all(cls._bad_hosts.get(h, 0) > now for h in hosts):
                if self._discover_hosts(deadline):
                    hosts = self._ordered_hosts()
                    now = time.time()
            text = None
            if race:
                cand = [h for h in hosts
                        if cls._bad_hosts.get(h, 0) <= now][:3]
                rest = [h for h in hosts if h not in cand
                        and cls._bad_hosts.get(h, 0) <= now]
                if not cand and not rest and hosts:
                    # 全在拉黑中且发现新镜像失败：只探冷却最早结束的
                    # 一个，网络恢复能自愈，又不顺序重试全部坏域名
                    rest = [min(hosts,
                                key=lambda h: cls._bad_hosts.get(h, 0))]
                if len(cand) > 1:
                    text = self._race_hosts(cand, path, deadline)
                elif cand:
                    text = self._attempt_one(cand[0], path, deadline)
                if text is None:
                    for host in rest:
                        if deadline - time.time() < 1:
                            break
                        text = self._attempt_one(host, path, deadline)
                        if text is not None:
                            break
            else:
                for host in hosts[:max_hosts or 1]:
                    if deadline - time.time() < 1:
                        break
                    text = self._attempt_one(host, path, deadline)
                    if text is not None:
                        break
            if text is None and race and deadline - time.time() >= 1.5:
                adopted = self._discover_hosts(deadline)
                for host in adopted:
                    if deadline - time.time() < 1:
                        break
                    text = self._attempt_one(host, path, deadline)
                    if text is not None:
                        break
            if text is not None:
                return text
            return hit[1] if hit else ""
        finally:
            with cls._lock:
                if cls._fetch_inflight.get(path) is ev:
                    del cls._fetch_inflight[path]
            ev.set()

    def _race_hosts(self, cand, path, deadline):
        """多镜像并行竞速：先返回有效页者胜并置 done，落败线程
        自行收尾不再改状态。全败返回 None。"""
        done = threading.Event()
        results = []
        lock = threading.Lock()

        def worker(host):
            text = self._attempt_one(host, path, deadline, done=done)
            if text is not None:
                with lock:
                    if not results:
                        results.append(text)
                done.set()

        threads = [threading.Thread(target=worker, args=(h,),
                                     daemon=True) for h in cand]
        for t in threads:
            t.start()
        # 等胜者或全部结束，不超过总时限
        while time.time() < deadline:
            if done.wait(0.05):
                break
            if not any(t.is_alive() for t in threads):
                break
        return results[0] if results else None

    # ---------- 后台预取（分类页 + 封面） ----------
    def _prefetch(self, paths, delay=2.0):
        """后台预取页面：去重（已缓存/10 分钟内入队过跳过）、延迟
        启动让封面先走、3 并发、只试可用域名一个。失败不重试，
        用户真正点击时走竞速流程。"""
        cls = type(self)
        now = time.time()
        todo = []
        with cls._lock:
            for p in paths:
                hit = cls._cache.get(p)
                if hit and now - hit[0] < cls._cache_ttl:
                    continue
                if now - cls._prefetch_queued.get(p, 0) < 600:
                    continue
                cls._prefetch_queued[p] = now
                todo.append(p)
        if not todo:
            return
        sem = threading.Semaphore(3)

        def run():
            if delay > 0:
                time.sleep(delay)
            def one(p):
                with sem:
                    try:
                        self._fetch(p, race=False, max_hosts=1)
                    except Exception:
                        pass
            ts = [threading.Thread(target=one, args=(p,), daemon=True)
                  for p in todo]
            for t in ts:
                t.start()
            for t in ts:
                t.join()
        threading.Thread(target=run, daemon=True).start()

    def _prefetch_categories(self, extra=()):
        paths = [self._category_path(t, 1) for t, _ in _CATEGORIES]
        self._prefetch(paths + list(extra), delay=2.0)

    def _warm_pics(self, videos, limit=12):
        """列表返回后后台预热前 limit 张封面进图片缓存（4 并发），
        与壳端请求单飞合并，不重复下载；点进详情封面也是缓存命中。"""
        cls = type(self)
        urls = []
        for v in (videos or [])[:limit]:
            raw = ""
            with cls._lock:
                card = cls._card_cache.get(v.get("vod_id"))
            if card:
                raw = card[2]
            if raw and self._img_key(raw) not in cls._img_cache:
                urls.append(raw)
        if not urls:
            return
        sem = threading.Semaphore(4)

        def one(u):
            with sem:
                try:
                    self._fetch_img(u)
                except Exception:
                    pass
        for u in urls:
            threading.Thread(target=one, args=(u,), daemon=True).start()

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

    def _remember_card(self, vod_id, title, raw_pic):
        """缓存列表卡片的标题/原始封面：数字 id 详情可免抓详情页，
        直接调播放接口（video_key 与 videoId 实测相等）。"""
        cls = type(self)
        with cls._lock:
            cls._card_cache[vod_id] = (time.time(), title,
                                       self._fix_url(raw_pic))
            if len(cls._card_cache) > 500:
                for k in list(cls._card_cache)[:100]:
                    del cls._card_cache[k]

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
                self._remember_card(vod_id, title, pic)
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
                if pm:
                    self._remember_card(vod_id, title, pm.group(1))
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

    # ---------- 诊断卡（失败不静默空白） ----------
    def _diag_summary(self):
        cls = type(self)
        with cls._lock:
            last = cls._diag[-1] if cls._diag else None
            bad = sum(1 for v in cls._bad_hosts.values()
                      if v > time.time())
        if last:
            return "最近失败：%s %s（%.1fs）· 拉黑中镜像 %d 个" % (
                last[2].split("/")[2] if "://" in last[2] else last[2],
                last[3], last[4], bad)
        return "尚无尝试记录"

    def _diag_card(self):
        return {
            "vod_id": "diag:91porn",
            "vod_name": "⚠ 91porn 镜像连接失败，点开看诊断",
            "vod_pic": "",
            "vod_remarks": self._diag_summary(),
        }

    def _diag_detail(self):
        cls = type(self)
        now = time.time()
        lines = ["91porn 诊断（%s）" % time.strftime(
            "%H:%M:%S", time.localtime(now)),
            "可用域名：" + (cls._good_host or "无"),
            "镜像列表（按尝试顺序）："]
        for h in self._ordered_hosts():
            remain = cls._bad_hosts.get(h, 0) - now
            state = ("拉黑中，还剩 %d 秒（连续失败 %d 次）"
                     % (remain, cls._host_fails.get(h, 0))
                     if remain > 0 else "可尝试")
            lines.append("· %s — %s" % (h, state))
        lines.append("最近尝试（新→旧）：")
        with cls._lock:
            diag = list(cls._diag)
        for ts, kind, target, result, elapsed in reversed(diag[-15:]):
            lines.append("· %s [%s] %s → %s（%.2fs）" % (
                time.strftime("%H:%M:%S", time.localtime(ts)),
                kind, target, result, elapsed))
        if not diag:
            lines.append("· 无记录")
        lines.append("说明：失败镜像会自动退避轮换，全挂时自动从发布页"
                     "发现新镜像（每小时最多一次）。若持续失败，多为"
                     "当前网络拦截镜像域名，可换网络或稍后再试；"
                     "返回上一页重新进入即会重试。")
        return {
            "vod_id": "diag:91porn",
            "vod_name": "⚠ 91porn 诊断",
            "vod_pic": "",
            "vod_remarks": self._diag_summary(),
            "vod_content": "\n".join(lines),
            "vod_play_from": "诊断",
            "vod_play_url": "打开镜像首页$" + self.host + "/",
        }

    # ---------- TVBox 接口 ----------
    def homeContent(self, filter):
        # filter 未用：无筛选配置，秒回分类+空列表，推荐走 homeVideoContent；
        # 同时后台预取各分类第 1 页，点分类时多为缓存命中
        try:
            self._prefetch_categories()
        except Exception:
            pass
        return {'class': [{'type_id': t, 'type_name': n} for t, n in _CATEGORIES], 'filters': {}, 'list': []}

    def homeVideoContent(self):
        try:
            page = self._fetch("/comic/index/video?category=play&page=1")
            videos = self._parse_cards(page)
        except Exception:
            page, videos = "", []
        if not videos:
            # 页面抓到了但没卡片是结构变化，抓不到是镜像全挂，都给诊断卡
            return {"list": [self._diag_card()]}
        self._warm_pics(videos)
        self._prefetch_categories()
        return {"list": videos}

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
        if not videos:
            return self._list_result([self._diag_card()], pg, page)
        self._warm_pics(videos)
        # 预取下一页；第 1 页再顺带预取其余分类第 1 页
        nxt = [self._category_path(str(tid), pg + 1)]
        if pg == 1:
            self._prefetch_categories(extra=nxt)
        else:
            self._prefetch(nxt, delay=1.0)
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
        if not videos and not page:
            # 抓取失败给诊断卡；页面正常但无结果是真没搜到，保持空
            return self._list_result([self._diag_card()], pg, page)
        self._warm_pics(videos)
        if videos:
            self._prefetch(["/comic/index/search?keyword=%s&page=%d"
                            % (urllib.parse.quote(str(key)), pg + 1)],
                           delay=1.0)
        return self._list_result(videos, pg, page)

    def _playback_one(self, host, video_id, referer_path, deadline,
                      done=None):
        t0 = time.time()
        rem = deadline - time.time()
        if rem < 1:
            return "", {}
        try:
            sess = self._session()
            rsp = sess.post(
                host + "/api/videos/%s/playback" % video_id,
                json={},
                headers=dict(self.headers, Referer=host + referer_path),
                timeout=(1, max(0.8, min(2.5, rem - 0.5))),
                verify=False, proxies=self._proxies(sess))
            data = (rsp.json() or {}).get("data") or {}
            status = rsp.status_code
        except Exception as e:
            if not (done is not None and done.is_set()):
                self._record_diag("播放接口", host + "/api/videos/playback",
                                  type(e).__name__, time.time() - t0)
            return "", {}
        streams = data.get("streams") or {}
        url = streams.get("main") or streams.get("hevc") or ""
        if not url:
            if not (done is not None and done.is_set()):
                self._record_diag("播放接口", host + "/api/videos/playback",
                                  "无直链 status=%s" % status,
                                  time.time() - t0)
            return "", {}
        headers = {"User-Agent": self.headers["User-Agent"],
                   "Referer": host + "/"}
        cdn = data.get("cdn") or {}
        if cdn.get("authKey") and cdn.get("authValue"):
            headers[cdn["authKey"]] = cdn["authValue"]
            if cdn.get("app"):
                headers["x-cdn-app"] = cdn["app"]
        cls = type(self)
        with cls._lock:
            cls._play_headers = headers
            cls._play_headers_by_url[url] = headers
            if len(cls._play_headers_by_url) > 32:
                for k in list(cls._play_headers_by_url)[:16]:
                    del cls._play_headers_by_url[k]
        self._play_headers = headers
        if not (done is not None and done.is_set()):
            self._mark_good(host)
            self._record_diag("播放接口", host + "/api/videos/playback",
                              "OK", time.time() - t0)
        return url, headers

    def _playback(self, video_id, referer_path):
        """POST /api/videos/{id}/playback 取 m3u8 直链 + CDN 鉴权头。
        前 2 个未拉黑镜像并行竞速先到先得，其余顺序轮换兜底；
        总时限 6 秒。播放接口失败不拉黑域名（页面可能仍可用），
        但记录诊断。"""
        cls = type(self)
        deadline = time.time() + 6
        hosts = self._ordered_hosts()
        now = time.time()
        cand = [h for h in hosts if cls._bad_hosts.get(h, 0) <= now][:2]
        rest = [h for h in hosts if h not in cand
                and (not cand or cls._bad_hosts.get(h, 0) <= now)]
        if len(cand) > 1:
            done = threading.Event()
            results = []
            lock = threading.Lock()

            def worker(host):
                url, headers = self._playback_one(
                    host, video_id, referer_path, deadline, done=done)
                if url:
                    with lock:
                        if not results:
                            results.append((url, headers))
                    done.set()

            threads = [threading.Thread(target=worker, args=(h,),
                                         daemon=True) for h in cand]
            for t in threads:
                t.start()
            while time.time() < deadline:
                if done.wait(0.05):
                    break
                if not any(t.is_alive() for t in threads):
                    break
            if results:
                return results[0]
        elif cand:
            url, headers = self._playback_one(
                cand[0], video_id, referer_path, deadline)
            if url:
                return url, headers
        for host in rest:
            if deadline - time.time() < 1:
                break
            url, headers = self._playback_one(
                host, video_id, referer_path, deadline)
            if url:
                return url, headers
        return "", {}

    def detailContent(self, ids):
        if isinstance(ids, str):
            ids = [ids]
        return {"list": [self._detail_one(str(i)) for i in (ids or [])]}

    def _detail_one(self, vod_id):
        if vod_id.startswith("diag:"):
            return self._diag_detail()
        # 旧版原站 viewkey 收藏无法在镜像站定位，如实保留 id 走详情页兜底
        if vod_id.startswith("av:"):
            path = "/comic/index/avdetail?video_key=" + vod_id[3:]
        else:
            path = "/comic/index/detail?video_key=" + vod_id
        title, pic, video_id = vod_id, "", vod_id if vod_id.isdigit() else ""
        # 数字 id 且列表卡片在缓存：video_key==videoId（实测），
        # 标题/封面用卡片的，跳过详情页直接调播放接口，少一次抓页
        cls = type(self)
        card = None
        if video_id:
            with cls._lock:
                card = cls._card_cache.get(vod_id)
            if card and time.time() - card[0] < cls._cache_ttl:
                title, pic = card[1], card[2]
            else:
                card = None
        play_url, remarks = "", ""
        if card:
            t0 = time.time()
            url, _ = self._playback(video_id, path)
            if url:
                play_url = "HLS$" + url
            elif time.time() - t0 >= 3:
                remarks = "播放接口失败：" + self._diag_summary()
            # 快速失败时落到下面抓详情页确认 videoId 再重试一次
        if not play_url and not remarks:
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
            if video_id:
                url, _ = self._playback(video_id, path)
                if url:
                    play_url = "HLS$" + url
            if not play_url:
                remarks = "播放接口失败：" + self._diag_summary()
        if not play_url:
            play_url = "播放$" + (self.host + path)
        return {
            "vod_id": vod_id,
            "vod_name": title,
            "vod_pic": self._proxy_pic(pic),
            "vod_remarks": remarks,
            "vod_content": (title + "\n" + remarks) if remarks else title,
            "vod_play_from": "91porn",
            "vod_play_url": play_url,
        }

    def playerContent(self, flag, id, vipFlags):
        play_id = str(id or "")
        if ".m3u8" in play_id or ".mp4" in play_id:
            # 去探测：直链来自播放接口，不再实拉 m3u8 验证（实测多花
            # 约 2 秒），直接 parse:0；CDN 鉴权头按 URL 类级取回，
            # 壳重建实例也不丢。flag 为线路名，本源只有 91porn 一条线
            cls = type(self)
            with cls._lock:
                headers = (cls._play_headers_by_url.get(play_id)
                           or cls._play_headers)
            if not headers or flag not in ("", "91porn"):
                headers = {"User-Agent": self.headers["User-Agent"],
                           "Referer": self.host + "/"}
            return {"parse": 0, "jx": 0, "url": play_id,
                    "header": json.dumps(headers)}
        return {"parse": 1, "jx": 0, "url": play_id,
                "header": json.dumps(self.headers)}

    def getDependence(self):
        return ""

    @staticmethod
    def _img_key(url):
        """图片缓存键：只用图床域名+路径，auth_key 每次刷新都变，
        同一张图换签名也命中缓存。"""
        p = urllib.parse.urlparse(str(url or ""))
        return p.netloc + p.path

    def _fetch_img(self, url):
        """取封面并解密，返回 (ctype, bytes)；失败 (None, 诊断文本)。
        类级缓存 30 分钟（上限 96 张/约 24MB，超了淘汰最旧）；
        同图并发单飞合并（壳端请求与后台预热不重复下载）；
        超时 (3, 8) 与 51吃瓜一致，快速失败重试一次。"""
        cls = type(self)
        key = self._img_key(url)
        for _ in range(3):
            with cls._lock:
                hit = cls._img_cache.get(key)
                if hit and time.time() - hit[0] < cls._cache_ttl:
                    return hit[1], hit[2]
                ev = cls._img_inflight.get(key)
                if ev is None:
                    ev = threading.Event()
                    cls._img_inflight[key] = ev
                    leader = True
                else:
                    leader = False
            if leader:
                break
            ev.wait(12)
        else:
            return None, "等待同图请求超时"
        try:
            headers = dict(self.headers)
            headers.update({
                "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
                "Referer": self.host + "/",
                "Sec-Fetch-Dest": "image",
                "Sec-Fetch-Mode": "no-cors",
                "Sec-Fetch-Site": "cross-site",
            })
            headers.pop("Upgrade-Insecure-Requests", None)
            headers.pop("Sec-Fetch-User", None)
            last = ""
            for attempt in range(2):
                t0 = time.time()
                try:
                    sess = self._session()
                    rsp = sess.get(url, headers=headers, timeout=(3, 8),
                                   verify=False, stream=True,
                                   proxies=self._proxies(sess))
                    try:
                        status = rsp.status_code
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
                except Exception as e:
                    last = type(e).__name__
                    self._record_diag("封面", key, last, time.time() - t0)
                    # 快速失败（连接被拒等）重试一次；慢超时不重试，
                    # 免得壳端图片加载器等太久直接放弃
                    if attempt == 0 and time.time() - t0 < 2:
                        continue
                    return None, last
                if status != 200 or not content:
                    last = "status=%s len=%d" % (status, len(content))
                    self._record_diag("封面", key, last, time.time() - t0)
                    if attempt == 0 and status >= 500:
                        continue
                    return None, last
                if (content[:3] != b'\xff\xd8\xff'
                        and content[:8] != b'\x89PNG\r\n\x1a\n'):
                    content = self._decrypt_img(content) or b""
                if not content:
                    last = "解密失败"
                    self._record_diag("封面", key, last, time.time() - t0)
                    return None, last
                ctype = "image/jpeg"
                if content[:8] == b'\x89PNG\r\n\x1a\n':
                    ctype = "image/png"
                elif content[:4] == b'GIF8':
                    ctype = "image/gif"
                elif content[:4] == b'RIFF' and content[8:12] == b'WEBP':
                    ctype = "image/webp"
                with cls._lock:
                    old = cls._img_cache.pop(key, None)
                    if old:
                        cls._img_cache_bytes -= len(old[2])
                    cls._img_cache[key] = (time.time(), ctype, content)
                    cls._img_cache_bytes += len(content)
                    while (len(cls._img_cache) > 96
                           or cls._img_cache_bytes > 24 * 1024 * 1024):
                        k0 = next(iter(cls._img_cache))
                        cls._img_cache_bytes -= len(
                            cls._img_cache.pop(k0)[2])
                return ctype, content
            return None, last or "未知错误"
        finally:
            with cls._lock:
                if cls._img_inflight.get(key) is ev:
                    del cls._img_inflight[key]
            ev.set()

    def localProxy(self, param):
        try:
            param = param or {}
            if param.get("type") != "img":
                return [404, "text/plain", "", {}]
            url = str(param.get("url", "") or "")
            # 参数完整传递：壳若未编码 url，pic 自带的 auth_key 等
            # 参数会被拆成同级字段，逐个拼回；已编码的先解码
            if url.startswith(("http%3A", "https%3A")):
                url = urllib.parse.unquote(url)
            url = html.unescape(url)
            extra = [(k, v) for k, v in param.items()
                     if k not in ("type", "url", "siteKey", "do")
                     and v not in (None, "")]
            if extra and url.startswith("http"):
                sep = "&" if "?" in url else "?"
                url += sep + urllib.parse.urlencode(extra)
            if not url.startswith("http"):
                return [404, "text/plain", "bad img url", {}]
            ctype, content = self._fetch_img(url)
            if content is None or isinstance(content, str):
                return [502, "text/plain",
                        "91porn 封面获取失败：%s（%s）" % (
                            content, self._img_key(url)), {}]
            return [200, ctype, content,
                    {"Cache-Control": "public, max-age=1800"}]
        except Exception as e:
            return [502, "text/plain",
                    "91porn 封面代理异常：" + type(e).__name__, {}]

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
