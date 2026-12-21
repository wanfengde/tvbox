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
        # 官方区域域（Cloudflare前置，结构一致；国内可达未验证，
        # 仅作多一次机会）：本机详情0.35-0.75s快于镜像；.com用户
        # 手机已证ConnectTimeout，排最后不白烧时限
        "https://www.xvideos-ar.com",
        "https://www.xvideos-india.com",
        "https://www.xv-ru.com",
        "https://www.xvideos.es",
        "https://www.xvideos.com",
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
    _B = {}          # 类级坏域名拉黑 host -> 解封时间戳
    _SE = None       # 类级页面 Session（与封面会话分离，互不挤连接池）
    _ISE = None      # 类级封面 Session
    _IC = {}         # 类级封面缓存 url -> (ts, ctype, bytes)，1 小时，上限 200 张
    _IB = {}         # 封面失败负缓存 url -> 解封时间戳（60 秒），防反复堵线程
    _IH = {}         # 封面图床熔断 host -> (连续失败数, 解封时间戳)
    _DIAG = []       # 最近一次 _fetch 的镜像轮换记录（诊断卡用）
    _L = threading.Lock()
    # 封面下载并发上限：列表一页几十张封面若全部同时走 localProxy，
    # 等信号量的封面任务本身就占着壳的执行线程，后续分类请求排在
    # 它们后面等不到线程——表现为只能开第一个分类（本机模拟：27 张
    # 封面占满 8 线程池时，排队的分类 6.35 秒才完成）。限并发 4 +
    # 等待最多 0.8 秒就快速失败让出线程（封面回滚重绑时会重试，
    # 已缓存的秒回）+ 快速失败 + 负缓存，分类优先于封面。
    _IMG_SEM = threading.BoundedSemaphore(4)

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
        self._ext_hosts = []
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
            self._ext_hosts = norm
            if norm:
                self.hosts = norm + [h for h in self.hosts if h not in norm]
                self.host = self.hosts[0]
            if cookie:
                self.headers["Cookie"] = str(cookie)
        except Exception:
            pass
        self.headers["Referer"] = self.host + "/"
        self.session = self._get_session()

    def _ensure_init(self):
        # 壳可能对新实例直接调 category/localProxy 而不调 init：
        # 补默认配置（不抓网络），避免用到类级 headers 被改写
        if "hosts" not in self.__dict__:
            self.init("")

    def _get_session(self, img=False):
        # 页面与封面用两个 Session：封面几十个并发连接不挤页面
        # 连接池、不淘汰页面长连接（冷连接 TLS 握手在国内更慢，
        # 还可能超 connect 超时误拉黑镜像）。pool_block=False：
        # 池满时开溢出连接而不是排队等，分类永不被池堵住。
        C = type(self)
        attr = "_ISE" if img else "_SE"
        if getattr(C, attr) is None:
            try:
                import requests
                from requests.adapters import HTTPAdapter
                with C._L:
                    if getattr(C, attr) is None:
                        s = requests.Session()
                        ad = HTTPAdapter(
                            pool_connections=16,
                            pool_maxsize=16 if img else 8,
                            max_retries=0, pool_block=False)
                        s.mount("https://", ad)
                        s.mount("http://", ad)
                        setattr(C, attr, s)
            except Exception:
                return None
        return getattr(C, attr)

    # ---------- 基础请求 ----------
    # 纯顺序 fetch：无后台线程、无竞速、无预取。30 分钟类级缓存，
    # 失败返旧缓存；每次尝试记入 _DIAG，全部失败返回诊断卡。
    #
    # 2026-12-22 根因修复（国内只能开第一个分类）：
    # 镜像 TTFB 抖动大（本机实测约 1.0~1.3 秒、偶发近 9 秒），
    # 旧版好域名读超时只有 3.5 秒，一次抖动就把唯一国内可达的
    # 镜像拉黑 60 秒并直接跳过，后续分类把 7 秒总时限全烧在
    # 国内不通的境外域名上、轮不到镜像（故障注入实测：好域名
    # 被拉黑时一次分类 7.0 秒、返回空，好域名根本没被重试）。
    # 残页/验证页（ValueError）旧版同样拉黑好域名 60 秒。
    # 现规则：
    # - 可信域名（记住的可用域名，否则 ext 首个/默认首个镜像）
    #   永远排第一、永不因拉黑被跳过，timeout(2, 4.5) 给足
    #   TTFB 抖动余量；它失败后其余镜像短超时 (0.8, 1.8) 快试，
    #   时限还有剩余时再重试可信域名一次（抖动多为一次性的）。
    # - 拉黑只降级未验证域名：网络失败拉黑 60 秒垫底，残页/
    #   验证页拉黑 20 秒垫底；可信域名不因残页拉黑，网络失败
    #   只记 12 秒（且仍排第一，不跳过）。
    # - 总时限 9 秒只在全失败时才用满；正常路径可信域名直连
    #   一次成功（本机分类约 1.1 秒，缓存命中约 2 毫秒）。
    def _fetch(self, url, force=False, kind='list'):
        C = type(self)
        self._ensure_init()
        if getattr(self, "session", None) is None:
            self.session = self._get_session()
            if self.session is None:
                return ""
        parsed = urllib.parse.urlparse(str(url or ""))
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query
        with C._L:
            # 类级状态累积清理：负缓存/熔断表只增不减时，后面
            # 分类封面全被旧负缓存挡、字典膨胀；过期即清
            _now = time.time()
            for _d in (C._IB, C._B):
                for _k in [k for k, v in _d.items() if v <= _now]:
                    _d.pop(_k, None)
            for _k in [k for k, v in C._IH.items() if v[1] and v[1] <= _now]:
                C._IH.pop(_k, None)
            hit = C._C.get(path)
        if hit and not force and time.time() - hit[0] < 1800:
            self._last_fetch_ms = 0
            return hit[1]
        hs = list(getattr(self, "hosts", None) or self._DEFAULT_HOSTS)
        ext = [h for h in getattr(self, "_ext_hosts", []) if h in hs]
        good = C._G if C._G in hs else ""
        trusted = good or (ext[0] if ext else hs[0])
        now = time.time()
        with C._L:
            bad = dict(C._B)
        rest = [h for h in hs if h != trusted]
        # 未拉黑的先试（保持 ext/默认顺序），拉黑的垫底快试
        queue = [trusted] \
            + [h for h in rest if bad.get(h, 0) <= now] \
            + [h for h in rest if bad.get(h, 0) > now]
        start = time.time()
        # 2026-12-22 用户国内截图：详情 trusted 读超时4.5s+surf2.9s+
        # .com连接超时，总时限9s烧光、后面镜像未试。根因是预算分配：
        # 唯一国内镜像TTFB抖动>4.5s时被误杀，时限烧在境外死域名。
        # 学成熟源宽松单host：可信镜像给足读超时（详情8s/分类6s），
        # surf次之，境外域名只快试(0.6,1.5)不烧时限，剩余时限重试
        # 可信镜像。正常路径仍一次成功约1-2s，只有抖动时才多等，
        # 多等换成功优于9s后诊断卡失败。
        total = 15 if kind == 'detail' else 11
        dl = start + total
        diag = []
        self._diag_path = path
        trusted_retryable = False
        idx = 0
        while idx < len(queue):
            host = queue[idx]
            idx += 1
            rem = dl - time.time()
            if rem < 0.8:
                diag.append("%s 未试（总时限 %d 秒已到）" % (host, total))
                continue
            if host == trusted:
                _to = (max(0.3, min(2.5, rem - 0.5)),
                       max(0.5, min(8.0 if kind == 'detail' else 6.0,
                                    rem - 0.5)))
            elif host.endswith("xvideos.surf"):
                _to = (max(0.3, min(1.0, rem - 0.3)),
                       max(0.5, min(3.0, rem - 0.3)))
            else:
                # 境外官方域名国内多为连接超时，只快试不烧时限
                _to = (max(0.3, min(0.6, rem - 0.3)),
                       max(0.5, min(1.5, rem - 0.3)))
            t0 = time.time()
            r = None
            try:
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
                for c in r.iter_content(16384):
                    if c:
                        ch.append(c)
                        sz += len(c)
                    if time.time() > dl or sz > 2500000:
                        break
                    # 流式早停：详情读到setVideoHLS即够（其后是
                    # 推荐/脚本尾巴）；列表读满31个thumb-block即够
                    # 截30条，不等整页传完，国内慢网少传尾巴
                    if sz > 30000:
                        tail = b"".join(ch[-4:])
                        if kind == 'detail' and b"setVideoHLS" in tail:
                            break
                        if kind == 'list' and \
                                b"".join(ch).count(b"thumb-block") >= 32:
                            break
                status = r.status_code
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
                # 残页/验证页/HTTP 状态是页面问题不是域名死了：
                # 可信域名不拉黑，未验证域名只降级 20 秒；网络
                # 失败未验证域名拉黑 60 秒，可信域名记 12 秒但
                # 仍排第一不跳过（见上根因）。
                page_bad = isinstance(e, ValueError)
                with C._L:
                    if host == trusted:
                        if not page_bad:
                            C._B[host] = time.time() + 12
                    else:
                        C._B[host] = time.time() + (20 if page_bad else 60)
                if host == trusted and queue.count(trusted) == 1:
                    # 可信域名一次抖动（读超时/残页）值得在其它
                    # 镜像快试完后、时限还有剩余时再试一次
                    trusted_retryable = True
            finally:
                if r is not None:
                    try:
                        r.close()
                    except Exception:
                        pass
            if idx >= len(queue) and trusted_retryable \
                    and dl - time.time() >= 2.5:
                queue.append(trusted)
                trusted_retryable = False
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
        # 截 30 条：分类页天然约 27 条，首页 48 条全出会让壳
        # 连下 48 张封面堵住后续分类（见 _IMG_SEM 说明）
        videos = videos[:30]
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
        return {"list": videos[:30] or [self._diag_card("首页")]}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        args = (tid, pg, filter, extend)
        tid = args[0] if len(args) > 0 else "new"
        pg = args[1] if len(args) > 1 else 1
        try:
            pg = int(pg)
        except Exception:
            pg = 1
        return self._list_result(self._category_url(str(tid), pg), pg)

    def searchContent(self, key, quick=False, pg='1'):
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

    def detailContent(self, ids=None):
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
        # 详情提速：embedframe页约59KB（详情页115KB一半），含
        # setVideoTitle/Thumb/HLS/UrlHigh/Low全部所需字段，国内
        # 慢网少传一半；embed失败再回退完整详情页
        page = ""
        _m = re.search(r"video\.([0-9a-zA-Z]+)", vod_id)
        if _m and not vod_id.startswith("http"):
            try:
                page = self._fetch("%s/embedframe/%s" % (self.host, _m.group(1)),
                                   kind='detail')
            except Exception:
                page = ""
            if page and "setVideoHLS" not in page and "setVideoUrl" not in page:
                page = ""
        if not page:
            url = vod_id if vod_id.startswith("http") else "%s/%s" % (self.host, vod_id)
            try:
                page = self._fetch(url, kind='detail')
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

    def playerContent(self, flag, id, vipFlags=None):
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
        # 限并发 6、等待封顶 0.3 秒、超时 (1.5,3) 快速失败、
        # 失败负缓存 60 秒、图床连续失败 4 次熔断 15 秒——图床在用户网络下慢/不通
        # 时封面请求秒退，不占满壳线程拖死后续分类；图床正常
        # 时与 51 一样正常出图，熔断到期自动恢复重试。
        C = type(self)
        self._ensure_init()
        url = ""
        acquired = False
        rsp = None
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
            # 等待封顶 0.8 秒：等信号量的封面任务占着壳线程，
            # 久等会把排队的分类请求堵到超时；快速失败让出
            # 线程，封面在列表回滚重绑时重试（缓存命中秒回）
            if not C._IMG_SEM.acquire(timeout=0.3):
                return [404, "text/plain", "", {}]
            acquired = True
            session = self._get_session(img=True)
            if session is None:
                raise IOError("requests 不可用")
            headers = {
                "User-Agent": self.headers.get("User-Agent", ""),
                "Referer": (C._G or self.host) + "/",
                "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            }
            dl = time.time() + 4
            rsp = session.get(url, headers=headers, timeout=(1.5, 3),
                              verify=False, stream=True,
                              proxies=session.proxies or None)
            chunks, size = [], 0
            try:
                for chunk in rsp.iter_content(65536):
                    if chunk:
                        chunks.append(chunk)
                        size += len(chunk)
                    if size > 5000000 or time.time() > dl:
                        break
            finally:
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
                                   time.time() + 15 if fails >= 4 else 0)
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
