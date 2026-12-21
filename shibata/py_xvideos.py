# -*- coding: utf-8 -*-
"""XVideos TVBox / 影视仓 Python 源。

接口兼容常见的 CatVod/TVBox Python Spider 约定：
init / homeContent / homeVideoContent / categoryContent /
detailContent / searchContent / playerContent。

站点为成人站点，仅供成年用户在当地法律允许的范围内使用。
国内镜像优先：www.xvideos3.top（XVIDEOS中文镜像，结构与原站一致）排第一，
www.xvideos.surf 为同一镜像的编码代理通道（POST 取 base64 HTML）排第二，
其后才是官方域名。ext 域名仍排第一优先尝试："https://www.xvideos3.top"
也可传 JSON 字符串 / dict 覆盖配置，例如 {"host": "https://www.xvideos3.top"}
或多域名自动切换（第一个能打开的会被记住）：
{"hosts": ["https://镜像域名1", "https://镜像域名2", "https://www.xvideos.com"]}
"""

import base64
import datetime
import time
import html
import json
import re
import threading
import urllib.parse

import sys
sys.path.append('..')
from base.spider import Spider


_AD_RE = re.compile(r'(广告|推广|棋牌|博彩|赌场|彩票|开户|注册送|下载APP|下载app|官方网址|最新地址|防走失|点击进入|福利群|加微信|加QQ|telegram|电报群)', re.I)


class Spider(Spider):
    name = "XVideos"
    host = "https://www.xvideos3.top"
    # 国内镜像优先，官方域名兜底；ext 域名排在最前。
    # xvideos2/3/4.com 实测 302 跳回 xvideos.com，国内无独立价值，不再列入。
    hosts = [
        "https://www.xvideos3.top",
        "https://www.xvideos.surf",
        "https://www.xvideos.com",
        "https://www.xvideos.es",
        "https://www.xv-ru.com",
        "https://www.xvideos-india.com",
    ]
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Linux; Android 13; Pixel 7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Mobile Safari/537.36"
        ),
        "Referer": "https://www.xvideos3.top/",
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
    }
    _DEFAULT_HOSTS = tuple(hosts)
    _C = {}          # 类级页面缓存 path -> (ts, text)，30 分钟
    _G = ''          # 类级记住的可用域名
    _B = {}          # 类级坏域名拉黑 host -> 解封时间戳（60 秒）
    _SE = None       # 类级共享 requests Session
    _IC = {}         # 类级封面缓存 url -> (ts, ctype, bytes)，1 小时，上限 200 张
    _IB = {}         # 封面失败负缓存 url -> 解封时间戳（60 秒），防反复堵线程
    _IH = {}         # 封面图床熔断 host -> (连续失败数, 解封时间戳)
    _DIAG = []       # 最近一次 _fetch 的镜像轮换记录（诊断卡用）
    _L = threading.Lock()
    # 封面下载并发上限：列表一页几十张封面若全部同时走 localProxy
    # 且图床在用户网络下慢/不通，每张堵 (3,8) 秒会占满壳的执行
    # 线程，后续分类请求排队等不到线程——表现为只能开第一个分类。
    # 限并发 + 快速失败 + 负缓存，分类请求不被封面拖死。
    _IMG_SEM = threading.BoundedSemaphore(8)

    # tid 直接编码列表路径，分页时在末尾追加页码（站点页码从 0 开始）
    categories = [
        ('最新', 'new'),
        ('本月最佳', 'best'),
        ('AI', 'c/AI-239'),
        ('Amateur', 'c/Amateur-65'),
        ('Anal', 'c/Anal-12'),
        ('Arab', 'c/Arab-159'),
        ('Asian', 'c/Asian_Woman-32'),
        ('ASMR', 'c/ASMR-229'),
        ('Ass', 'c/Ass-14'),
        ('BBW', 'c/bbw-51'),
        ('Bi', 'c/Bi_Sexual-62'),
        ('Big Ass', 'c/Big_Ass-24'),
        ('Big Cock', 'c/Big_Cock-34'),
        ('Big Tits', 'c/Big_Tits-23'),
        ('Black', 'c/Black_Woman-30'),
        ('Blonde', 'c/Blonde-20'),
        ('Blowjob', 'c/Blowjob-15'),
        ('Brunette', 'c/Brunette-25'),
        ('Cam Porn', 'c/Cam_Porn-58'),
        ('Creampie', 'c/Creampie-40'),
        ('Cuckold', 'c/Cuckold-237'),
        ('Cumshot', 'c/Cumshot-18'),
        ('Femdom', 'c/Femdom-235'),
        ('Fisting', 'c/Fisting-165'),
        ('Step Family', 'c/Fucked_Up_Family-81'),
        ('Gangbang', 'c/Gangbang-69'),
        ('Gapes', 'c/Gapes-167'),
        ('Indian', 'c/Indian-89'),
        ('Interracial', 'c/Interracial-27'),
        ('Latina', 'c/Latina-16'),
        ('Lesbian', 'c/Lesbian-26'),
        ('Lingerie', 'c/Lingerie-83'),
        ('Mature', 'c/Mature-38'),
        ('MILF', 'c/Milf-19'),
        ('Oiled', 'c/Oiled-22'),
        ('Redhead', 'c/Redhead-31'),
        ('Solo', 'c/Solo_and_Masturbation-33'),
        ('Squirting', 'c/Squirting-56'),
        ('Stockings', 'c/Stockings-28'),
        ('Teen 18+', 'c/Teen-13'),
        ('Japanese', 'tags/japanese'),
        ('Chinese', 'tags/chinese'),
        ('Korean', 'tags/korean'),
        ('POV', 'tags/pov'),
        ('Hardcore', 'tags/hardcore'),
        ('Threesome', 'tags/threesome'),
        ('Massage', 'tags/massage'),
        ('Public', 'tags/public'),
    ]

    def __init__(self):
        try:
            super().__init__()
        except Exception:
            pass

    def getName(self):
        return "XVideos"

    def init(self, extend=""):
        try:
            super().init(extend)
        except Exception:
            pass
        self.hosts = list(self._DEFAULT_HOSTS)
        self.host = self.hosts[0]
        self.headers = dict(type(self).headers)
        self.header = self.headers
        # ext 解析：域名字符串 / dict / JSON 字符串，ext 域名排第一
        try:
            cfg = extend
            if isinstance(cfg, str):
                cfg = cfg.strip()
                if cfg.startswith("{"):
                    cfg = json.loads(cfg)
            ext_hosts = []
            cookie = ""
            if isinstance(cfg, dict):
                raw = (cfg.get("hosts") or cfg.get("host")
                       or cfg.get("ext") or cfg.get("url") or "")
                if isinstance(raw, str) and raw.strip().startswith("{"):
                    raw = json.loads(raw)
                    if isinstance(raw, dict):
                        raw = raw.get("hosts") or raw.get("host") or ""
                ext_hosts = raw if isinstance(raw, (list, tuple)) else [raw]
                cookie = cfg.get("cookie") or ""
            elif isinstance(cfg, str) and cfg:
                ext_hosts = [cfg]
            norm = []
            for h in ext_hosts:
                h = str(h or "").strip().rstrip("/")
                if not h:
                    continue
                if not h.startswith(("http://", "https://")):
                    h = "https://" + h
                if h not in norm:
                    norm.append(h)
            if norm:
                self.hosts = norm + [h for h in self.hosts if h not in norm]
                self.host = self.hosts[0]
            if cookie:
                self.headers["Cookie"] = str(cookie)
        except Exception:
            pass
        self.headers["Referer"] = self.host + "/"
        self.session = self._get_session()

    def _get_session(self):
        C = type(self)
        if C._SE is None:
            try:
                import requests
                from requests.adapters import HTTPAdapter
                with C._L:
                    if C._SE is None:
                        s = requests.Session()
                        # 连接池放大：列表页几十张封面并发走代理时复用连接
                        ad = HTTPAdapter(pool_connections=10, pool_maxsize=30,
                                         max_retries=0)
                        s.mount("https://", ad)
                        s.mount("http://", ad)
                        C._SE = s
            except Exception:
                return None
        return C._SE

    # ---------- 基础请求 ----------
    # 纯顺序 fetch（与 51吃瓜/adult 顺序版一致）：无后台线程、
    # 无竞速、无预取。总时限 7 秒，单域名 timeout(1, 2.5)
    # （记住的可用域名放宽到 (1.2, 3.5)，慢但能开的镜像不被
    # 误杀），按剩余时间收缩。记住的可用域名排第一；坏域名
    # 拉黑 60 秒直接跳过（旧版只是排最后仍逐个试，死域名
    # 每个吃掉 1~2.5 秒，是分类慢的主因之一），全部被拉黑
    # 时才按解封先后兜底试。30 分钟类级缓存，失败返旧缓存。
    # 每次尝试记入 _DIAG，全部失败返回诊断卡而非静默空列表。
    def _fetch(self, url, force=False):
        C = type(self)
        if getattr(self, "session", None) is None:
            self.session = self._get_session()
            if self.session is None:
                return ""
        parsed = urllib.parse.urlparse(str(url or ""))
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query
        with C._L:
            hit = C._C.get(path)
        if hit and not force and time.time() - hit[0] < 1800:
            self._last_fetch_ms = 0
            return hit[1]
        hs = list(getattr(self, "hosts", None) or self._DEFAULT_HOSTS)
        now = time.time()
        good = C._G if C._G in hs else ""
        ordered = ([good] if good else []) + [h for h in hs if h != good]
        live = [h for h in ordered if C._B.get(h, 0) <= now]
        dead = [h for h in ordered if C._B.get(h, 0) > now]
        dead.sort(key=lambda h: C._B.get(h, 0))
        # 拉黑域名直接跳过；只有全部拉黑时才兜底试（记住的可用
        # 域名优先），避免唯一可达镜像被一次抖动拉黑后无路可走
        hs = live if live else dead
        start = time.time()
        dl = start + 7
        diag = []
        self._diag_path = path
        for idx, host in enumerate(hs):
            rem = dl - time.time()
            if rem < 0.6:
                diag.append("%s 未试（总时限 7 秒已到）" % host)
                continue
            t0 = time.time()
            try:
                if host == good:
                    _to = (min(1.2, max(0.2, rem - 0.5)),
                           max(0.5, min(3.5, rem - 0.5)))
                else:
                    _to = (min(1, max(0.2, rem - 0.5)),
                           max(0.5, min(2.5, rem - 0.5)))
                if host.endswith("xvideos.surf"):
                    # 编码代理通道：POST 同路径取 base64 HTML，绕关键词过滤
                    r = self.session.post(
                        host + path, json={"action": "fetch_html"},
                        headers=dict(self.headers, Referer=host + "/"),
                        timeout=_to, verify=False, stream=True)
                else:
                    r = self.session.get(
                        host + path,
                        headers=dict(self.headers, Referer=host + "/"),
                        timeout=_to, verify=False, stream=True)
                ch = []
                sz = 0
                for c in r.iter_content(65536):
                    if c:
                        ch.append(c)
                        sz += len(c)
                    if time.time() > dl or sz > 2500000:
                        break
                status = r.status_code
                r.close()
                tx = b"".join(ch).decode("utf-8", "ignore")
                if host.endswith("xvideos.surf"):
                    tx = base64.b64decode(
                        json.loads(tx).get("encodedHtml", "")
                    ).decode("utf-8", "ignore")
                low = tx[:4000].lower()
                if not (status == 200 and len(tx) > 500
                        and "just a moment" not in low
                        and "cf-challenge" not in low
                        and "attention required" not in low
                        and "verify you are human" not in low
                        and ("thumb-block" in tx or "setVideo" in tx)):
                    raise ValueError(
                        "HTTP %s，页面 %d 字节，无列表/播放标记%s"
                        % (status, len(tx),
                           "（疑似验证页）" if "just a moment" in low
                           or "cf-challenge" in low else ""))
                diag.append("%s 成功（%.1f 秒）" % (host, time.time() - t0))
                with C._L:
                    C._G = host
                    C._B.pop(host, None)
                    # 残页（列表标记过少）不入缓存，避免 1 条的坏页
                    # 被 30 分钟缓存粘住；详情页靠 setVideo 不受影响
                    if tx.count("thumb-block") >= 5 or "setVideo" in tx:
                        C._C[path] = (time.time(), tx)
                        while len(C._C) > 120:
                            C._C.pop(next(iter(C._C)))
                    C._DIAG = diag
                self.host = host
                self.headers["Referer"] = host + "/"
                self._last_fetch_ms = time.time() - start
                return tx
            except Exception as e:
                diag.append("%s 失败（%.1f 秒）：%s %s"
                            % (host, time.time() - t0, type(e).__name__,
                               str(e)[:120]))
                with C._L:
                    # 坏域名拉黑 60 秒，期间直接跳过不再逐个试；
                    # 不清 _G：记住的可用域名解封后仍排第一，且
                    # 全部拉黑时兜底优先试它，不被死域名拖住
                    C._B[host] = time.time() + 60
        with C._L:
            C._DIAG = diag
        self._last_fetch_ms = time.time() - start
        return hit[1] if hit else ""

    def _diag_text(self):
        C = type(self)
        lines = ["路径：%s" % getattr(self, "_diag_path", ""),
                 "记住的可用域名：%s" % (C._G or "无"),
                 "镜像轮换记录："]
        lines += ["· " + d for d in (C._DIAG or ["（无记录）"])]
        return "\n".join(lines)

    def _diag_card(self, what="加载"):
        # 全部镜像失败时返回诊断卡，不静默空列表；点开看轮换记录
        C = type(self)
        if C._DIAG and "成功" in C._DIAG[-1]:
            C._DIAG = C._DIAG + ["页面已取回但解析 0 条（残页或结构变化），未入缓存，重进可重试"]
        first = (C._DIAG or [""])[0]
        return {
            "vod_id": "__diag__",
            "vod_name": "⚠ %s失败：全部镜像不可用（点开看诊断）" % what,
            "vod_pic": "",
            "vod_remarks": first[:60],
        }

    def _abs(self, url):
        if not url:
            return ""
        url = html.unescape(url.strip())
        if url.startswith("//"):
            return "https:" + url
        return urllib.parse.urljoin(self.host + "/", url)

    def _proxy_pic(self, pic):
        # 与 51吃瓜 _proxy_pic 完全对齐：先补全绝对地址，优先壳
        # proxyUrl({'type':'img','url':pic})（自动带 siteKey），
        # 其次 getProxyUrl 拼接（可能不带 '?' 不能盲目拼 '&'），
        # 都不可用回退直链。封面直链 thumb-cdn77 在用户网络下
        # 不显示，走 localProxy 由源带 Referer/UA 取图。
        pic = self._abs(pic)
        if not (pic or "").startswith("http"):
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
            return proxy + sep + "type=img&url=" + urllib.parse.quote(pic, safe="")
        return pic

    # ---------- 列表解析 ----------
    def _parse_list(self, page_html):
        videos = []
        seen = set()
        # 以 thumb-block 卡片为单位切分，避免标题和封面串位
        chunks = re.split(r'class="[^"]*thumb-block', page_html or "")
        for chunk in chunks[1:]:
            block = chunk[:6000]
            # 镜像偶发不重写链接，href 可能是绝对地址或单引号；
            # 旧版只认 href="/video..."，整页解析 0 条（实测约
            # 每 7 次分类有 1 次），表现为分类打不开
            m = re.search(
                r'''href=["'](?:https?://[^"']*?)?(/video[0-9a-zA-Z._\-/]+)["']''',
                block)
            if not m:
                continue
            vod_id = m.group(1).lstrip("/")
            if vod_id in seen:
                continue
            title = ""
            tm = re.search(
                r'class="title"[^>]*>\s*<a[^>]+title="([^"]+)"', block
            ) or re.search(r'<a[^>]+href="/video[^"]*"[^>]+title="([^"]+)"', block) \
                or re.search(r'class="title"[^>]*>\s*<a[^>]*>([^<]+)</a>', block)
            if tm:
                title = html.unescape(tm.group(1)).strip()
            if not title:
                # 从 slug 兜底生成标题
                slug = vod_id.split("/", 1)[-1] if "/" in vod_id else vod_id
                title = slug.replace("_", " ").replace("-", " ").strip() or vod_id
            pic = ""
            # data-src 是 jpg 封面；data-pvv 是 preview.mp4，不能当封面
            pm = re.search(r'''data-src=["']([^"']+\.(?:jpg|png|webp)[^"']*)["']''', block) \
                or re.search(r'''data-sfwthumb=["']([^"']+)["']''', block) \
                or re.search(r'''<img[^>]+src=["'](https?://[^"']+\.(?:jpg|png|webp)[^"']*)["']''', block)
            if pm:
                pic = self._abs(pm.group(1))
            remarks = ""
            dm = re.search(
                r'class="duration"[^>]*>([^<]+)<', block
            ) or re.search(r'(\d+\s*(?:min|sec|h)\b[^<]{0,12})', block)
            if dm:
                remarks = html.unescape(dm.group(1)).strip()
            seen.add(vod_id)
            videos.append({
                "vod_id": vod_id,
                "vod_name": title,
                "vod_pic": self._proxy_pic(pic),
                "vod_remarks": remarks,
            })
        return [v for v in videos if not _AD_RE.search(v.get('vod_name',''))]

    def _list_result(self, url, pg):
        try:
            videos = self._parse_list(self._fetch(url))
        except Exception:
            videos = []
        if not videos and getattr(self, "_last_fetch_ms", 99) < 3:
            # 页面取回但解析 0 条（镜像偶发残页/未重写链接）：
            # 顺序重试一次绕缓存，不开后台线程；首取已慢则不叠加
            try:
                videos = self._parse_list(self._fetch(url, force=True))
            except Exception:
                videos = []
        videos = videos[:40]
        if not videos:
            # 全部镜像失败/解析为空：诊断卡代替静默空列表
            return {"list": [self._diag_card()], "page": pg,
                    "pagecount": pg, "limit": 1, "total": 1}
        # 站点不给总页数：满页视为还有下一页，不伪造 99/999/9999
        pagecount = pg + 1 if len(videos) >= 20 else pg
        return {
            "list": videos,
            "page": pg,
            "pagecount": pagecount,
            "limit": len(videos) or 30,
            "total": pagecount * len(videos),
        }

    def _category_url(self, tid, pg):
        page = max(int(pg or 1), 1)
        idx = page - 1  # 站点分页从 0 开始
        tid = (tid or "new").strip("/")
        if tid == "new":
            return self.host + "/" if page == 1 else "%s/new/%d" % (self.host, idx)
        if tid == "best":
            today = datetime.date.today()
            prev = today.replace(day=1) - datetime.timedelta(days=1)
            base = "%s/best/%04d-%02d" % (self.host, prev.year, prev.month)
            return base if page == 1 else "%s/%d" % (base, idx)
        if page == 1:
            return "%s/%s" % (self.host, tid)
        return "%s/%s/%d" % (self.host, tid, idx)

    # ---------- TVBox 接口 ----------
    def homeContent(self, filter=False):
        return {'class': [{'type_name': n, 'type_id': t} for n, t in self.categories], 'filters': {}, 'list': []}
    def homeVideoContent(self):
        try:
            videos = self._parse_list(self._fetch(self.host + "/"))
        except Exception:
            videos = []
        return {"list": videos or [self._diag_card("首页")]}

    def categoryContent(self, tid, pg, filter, extend):
        args = (tid, pg, filter, extend)
        tid = args[0] if len(args) > 0 else "new"
        pg = args[1] if len(args) > 1 else 1
        try:
            pg = int(pg)
        except Exception:
            pg = 1
        return self._list_result(self._category_url(str(tid), pg), pg)

    def searchContent(self, key, quick, pg='1'):
        args = (key, quick, pg)
        # 兼容 (key, quick, pg) 与 (key, pg) 两种签名
        key = str(args[0]) if args else ""
        pg = 1
        if len(args) >= 3:
            pg = args[2]
        elif len(args) == 2 and str(args[1]).isdigit():
            pg = args[1]
        try:
            pg = max(int(pg), 1)
        except Exception:
            pg = 1
        url = "%s/?k=%s&p=%d" % (
            self.host,
            urllib.parse.quote_plus(key),
            pg - 1,
        )
        return self._list_result(url, pg)

    def detailContent(self, ids):
        args = (ids,)
        ids = args[0] if args else []
        if isinstance(ids, str):
            ids = [ids]
        vod_id = str(ids[0]).lstrip("/") if ids else ""
        # 镜像站详情长路径 /video.<id>/<数字>/<数字>/<slug> 返回 404，
        # 规范化为 /video.<id>/<slug>（原站同样可达）
        vod_id = re.sub(r"^(video\.[^/]+)/\d+/\d+/", r"\1/", vod_id)
        if vod_id == "__diag__":
            return {"list": [{
                "vod_id": "__diag__",
                "vod_name": "⚠ 诊断信息",
                "vod_pic": "",
                "vod_remarks": "全部镜像轮换记录",
                "vod_content": self._diag_text(),
                "vod_play_from": "",
                "vod_play_url": "",
            }]}
        url = vod_id if vod_id.startswith("http") else "%s/%s" % (self.host, vod_id)
        try:
            page = self._fetch(url)
        except Exception:
            page = ""
        if not page:
            return {"list": [{
                "vod_id": vod_id,
                "vod_name": "⚠ 详情加载失败：全部镜像不可用",
                "vod_pic": "",
                "vod_remarks": "点开看诊断",
                "vod_content": self._diag_text(),
                "vod_play_from": "",
                "vod_play_url": "",
            }]}

        def pick(patterns):
            for pat in patterns:
                m = re.search(pat, page, re.S)
                if m:
                    return html.unescape(m.group(1)).strip()
            return ""

        title = pick([
            r'setVideoTitle\(\s*["\']([^"\']+)["\']',
            r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"',
            r"<title>(.*?)\s*-\s*XVID",
        ]) or vod_id
        pic = self._abs(pick([
            r'setThumbUrl\(\s*["\']([^"\']+)["\']',
            r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"',
        ]))
        duration = pick([
            r'<span[^>]+class="duration"[^>]*>([^<]+)<',
            r'<meta[^>]+property="og:video:duration"[^>]+content="([^"]+)"',
        ])
        tags = re.findall(r'href="/tags/[^"]+"[^>]*>([^<]+)</a>', page)
        tags = [html.unescape(t).strip() for t in tags if t.strip()]

        # 播放地址：HLS 优先，其次高清/低清 MP4
        sources = []
        hls = pick([r'setVideoHLS\(\s*["\']([^"\']+)["\']'])
        high = pick([r'setVideoUrlHigh\(\s*["\']([^"\']+)["\']'])
        low = pick([r'setVideoUrlLow\(\s*["\']([^"\']+)["\']'])
        if hls:
            sources.append(("HLS", [("播放$" + self._abs(hls))]))
        mp4 = []
        if high:
            mp4.append("高清$" + self._abs(high))
        if low:
            mp4.append("流畅$" + self._abs(low))
        if mp4:
            sources.append(("MP4", mp4))
        # 无真直链时不拿详情页冒充播放地址，线路留空

        vod = {
            "vod_id": vod_id,
            "vod_name": title,
            "vod_pic": self._proxy_pic(pic),
            "vod_remarks": duration,
            "vod_tag": ",".join(tags[:12]),
            "vod_content": title,
            "vod_play_from": "$$$".join(name for name, _ in sources),
            "vod_play_url": "$$$".join("#".join(urls) for _, urls in sources),
        }
        return {"list": [vod]}

    def playerContent(self, flag, id, vipFlags):
        args = (flag, id, vipFlags)
        # detail 里已经给出 setVideoHLS/UrlHigh 真直链，直接返回，
        # 不再探活（探活实测多花 0.7~2.5 秒，是点播慢的主因之一）
        play_id = str(args[1]) if len(args) > 1 else ""
        return {
            "parse": 0,
            "jx": 0,
            "url": play_id,
            "header": json.dumps(self.headers),
        }

    # ---------- 其余标准接口（占位，保证壳子调用不报错） ----------
    def getDependence(self):
        return ""








    def localProxy(self, param):
        # 封面代理（格式与 51吃瓜对齐）：带 Referer/UA 取图，
        # 成功缓存 1 小时（上限 200 张）。与 51 的区别只在防堵：
        # 限并发 8、超时 (2,4) 快速失败、失败负缓存 60 秒、
        # 图床连续失败 3 次熔断 30 秒——图床在用户网络下慢/不通
        # 时封面请求秒退，不占满壳线程拖死后续分类；图床正常
        # 时与 51 一样正常出图，熔断到期自动恢复重试。
        C = type(self)
        url = ""
        acquired = False
        try:
            if (param or {}).get("type") != "img":
                return [404, "text/plain", "", {}]
            url = (param or {}).get("url", "")
            if isinstance(url, (list, tuple)):
                url = url[0] if url else ""
            url = str(url or "")
            if url.startswith(("http%3A", "https%3A")):
                url = urllib.parse.unquote(url)
            if not url.startswith("http"):
                return [404, "text/plain", "", {}]
            now = time.time()
            host = urllib.parse.urlparse(url).netloc
            with C._L:
                hit = C._IC.get(url)
                bad_until = C._IB.get(url, 0)
                ih = C._IH.get(host, (0, 0))
            if hit and now - hit[0] < 3600:
                return [200, hit[1], hit[2], {}]
            if bad_until > now or ih[1] > now:
                return [404, "text/plain", "", {}]
            if not C._IMG_SEM.acquire(timeout=3):
                return [404, "text/plain", "", {}]
            acquired = True
            session = self._get_session()
            if session is None:
                raise IOError("requests 不可用")
            headers = {
                "User-Agent": self.headers.get("User-Agent", ""),
                "Referer": (C._G or self.host) + "/",
                "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            }
            dl = time.time() + 5
            rsp = session.get(url, headers=headers, timeout=(2, 4),
                              verify=False, stream=True,
                              proxies=session.proxies or None)
            chunks, size = [], 0
            for chunk in rsp.iter_content(65536):
                if chunk:
                    chunks.append(chunk)
                    size += len(chunk)
                if size > 5000000 or time.time() > dl:
                    break
            status = rsp.status_code
            rsp.close()
            content = b"".join(chunks)
            if status != 200 or not content:
                raise IOError("HTTP %s" % status)
            if content[:3] == b"\xff\xd8\xff":
                ctype = "image/jpeg"
            elif content[:8] == b"\x89PNG\r\n\x1a\n":
                ctype = "image/png"
            elif content[:4] == b"GIF8":
                ctype = "image/gif"
            elif content[:4] == b"RIFF" and content[8:12] == b"WEBP":
                ctype = "image/webp"
            else:
                raise IOError("非图片响应")
            with C._L:
                C._IC[url] = (time.time(), ctype, content)
                while len(C._IC) > 200:
                    C._IC.pop(next(iter(C._IC)))
                C._IB.pop(url, None)
                C._IH.pop(host, None)
            return [200, ctype, content, {}]
        except Exception:
            if url.startswith("http"):
                host = urllib.parse.urlparse(url).netloc
                with C._L:
                    C._IB[url] = time.time() + 60
                    fails = C._IH.get(host, (0, 0))[0] + 1
                    C._IH[host] = (fails,
                                   time.time() + 30 if fails >= 3 else 0)
            return [404, "text/plain", "", {}]
        finally:
            if acquired:
                C._IMG_SEM.release()

    def isVideoFormat(self, url):
        return bool(re.search(r"\.(m3u8|mp4)(\?|$)", str(url), re.I))

    def manualVideoCheck(self):
        return False

    def action(self, *args):
        return ""

    def destroy(self):
        pass
