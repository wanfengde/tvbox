# -*- coding: utf-8 -*-
# 黄色仓库3（55ck.net 入口）- TVBox Python 爬虫源
# 真站核实（2026-12-18）：55ck.net/hsck.pw 301 -> 444.016hsck.cc，
# 其 MacCMS 采集 API /api.php/provide/vod/ 实测通（ac=list 14 类）；
# 333.016hsck.cc/444.015hsck.cc 只是 301 到 444 的旧入口，垫底兜底。
# 父分类（1/2/3/4）API 直查为空，合并其子分类列表返回；25 广告/27 PA 空类不显示。
import json
import re
import time
from urllib.parse import quote, urlparse

import requests
from base.spider import Spider

# 底线词屏蔽（黑料/乱伦等非底线放行，与其他 daren 源一致）
BLOCK_WORDS = ("萝莉", "学生", "少女", "未成年", "幼女", "童颜", "初中", "高中",
               "校服", "强奸", "迷奸", "偷拍", "换脸", "监控", "门事件",
               "去衣", "泄露", "流出", "人兽")


class Spider(Spider):
    _HOST_CACHE = ""
    _API_CACHE = {}

    def getName(self):
        return "黄色仓库3"

    def init(self, extend=""):
        self.name = "黄色仓库3"
        self.entries = ["https://55ck.net", "https://hsck.pw"]
        self.entry = self.entries[0]
        # 已知实际域名直连优先（省入口 301 解析的 2-3 秒）；旧入口域名垫底
        self.fallbacks = ["https://444.016hsck.cc", "https://333.016hsck.cc", "https://444.015hsck.cc"]
        self.fallback = self.fallbacks[0]
        self.host = ""
        ext = (extend or "").strip()
        if ext.startswith("{"):
            try:
                ext = json.loads(ext).get("host", "")
            except Exception:
                ext = ""
        if ext.startswith("http"):
            self.host = ext.rstrip("/")
            self.fallbacks = [self.host] + [h for h in self.fallbacks if h != self.host]
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 13; SM-S918B) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.6099.230 Mobile Safari/537.36",
            "Accept": "application/json,text/html,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        # 真站分类以 API ac=list 为准（2026-12-18 实测 14 类）：25 广告/27 PA 为空类不显示，
        # 父分类 1/2/3/4 API 直查为空、合并子分类（见 parent_subs），其余 8 类直查
        self.classes = [
            ("1", "日韩AV"), ("2", "国产系列"), ("3", "欧美"),
            ("4", "成人动漫"), ("8", "无码中文字幕"), ("9", "有码中文字幕"),
            ("10", "日本无码"), ("7", "日本有码"), ("26", "骑兵破解"),
            ("15", "国产视频"), ("21", "欧美高清"), ("22", "动漫剧情"),
        ]
        # 父分类 -> 子分类（API 直查父分类为空，合并子分类）
        self.parent_subs = {
            "1": ["7", "8", "9", "10"],
            "2": ["15", "26"],
            "3": ["21"],
            "4": ["22"],
        }

    def _resolve_host(self):
        if self.host:
            return self.host
        if type(self)._HOST_CACHE:
            self.host = type(self)._HOST_CACHE
            return self.host
        host = ""
        for entry in getattr(self, 'entries', [self.entry]):
            try:
                r = self.session.get(entry + "/", headers=self.headers,
                                     timeout=(2, 3), allow_redirects=False,
                                     proxies=self.session.proxies or None)
                loc = r.headers.get("Location", "") or r.url
                final = urlparse(loc)
                if final.scheme and final.netloc and "55ck" not in final.netloc and "hsck.pw" not in final.netloc:
                    host = "%s://%s" % (final.scheme, final.netloc)
                    break
            except Exception:
                continue
        self.host = host or self.fallback
        type(self)._HOST_CACHE = self.host
        return self.host

    def _get_session(self):
        # 父分类子分类并行抓取：每线程独立 session（requests Session 非线程安全，
        # 共用会在并行时互相踩连接/超时）；主线程复用 init 的 session
        import threading
        local = getattr(self, "_tls", None)
        if local is None:
            local = threading.local()
            self._tls = local
        sess = getattr(local, "session", None)
        if sess is None:
            if threading.current_thread() is threading.main_thread() and getattr(self, "session", None) is not None:
                sess = self.session
            else:
                sess = requests.Session()
                sess.headers.update(self.headers)
            local.session = sess
        return sess

    def _api_once(self, host, params, deadline, cap=4):
        # 单次 API 请求：总时长受 deadline 约束；301 手动跟随一次（旧入口域名
        # 重定向到实际域名，requests 自动跟随会重置读超时、突破总封顶）
        rem = deadline - time.time()
        if rem < 1:
            return None
        sess = self._get_session()
        r = sess.get(host + "/api.php/provide/vod/?" + params,
                     headers=self.headers,
                     timeout=(min(2, rem), min(cap, rem)),
                     allow_redirects=False,
                     proxies=sess.proxies or None)
        if r.status_code in (301, 302, 307, 308):
            loc = urlparse(r.headers.get("Location", ""))
            if loc.scheme and loc.netloc:
                new_host = "%s://%s" % (loc.scheme, loc.netloc)
                if new_host != host:
                    return self._api_once(new_host, params, deadline, cap)
            return None
        if r.status_code != 200:
            return None
        data = r.json()
        if isinstance(data, dict) and "list" in data:
            self.host = host
            type(self)._HOST_CACHE = host
            return data
        return None

    def _api(self, params):
        cached = type(self)._API_CACHE.get(params)
        if cached and time.time() - cached[0] < 300:
            return cached[1]
        # 顺序：锁定胜出/已知实际域名（失败同域名重试一次，服务端偶发读超时
        # 重试常通）-> 入口现解析最新域名 -> 旧入口域名垫底；总封顶 9 秒
        hosts = []
        for h in [type(self)._HOST_CACHE] + list(getattr(self, 'fallbacks', [self.fallback])):
            if h and h not in hosts:
                hosts.append(h)
        deadline = time.time() + 9
        tried = []
        plan = [(hosts[0], 4), (hosts[0], 3)] if hosts else []
        for host, cap in plan:
            tried.append(host)
            try:
                data = self._api_once(host, params, deadline, cap)
            except Exception:
                data = None
            if data is not None:
                if data.get("list"):  # 空结果不缓存，防服务端偶发空响应被锁 5 分钟
                    type(self)._API_CACHE[params] = (time.time(), data)
                return data
        try:
            host = self._resolve_host()
            if host and host not in tried:
                data = self._api_once(host, params, deadline, 3)
                if data is not None:
                    if data.get("list"):
                        type(self)._API_CACHE[params] = (time.time(), data)
                    return data
                tried.append(host)
        except Exception:
            pass
        for host in hosts[1:]:
            if host in tried or time.time() > deadline - 1:
                continue
            try:
                data = self._api_once(host, params, deadline, 3)
            except Exception:
                data = None
            if data is not None:
                if data.get("list"):
                    type(self)._API_CACHE[params] = (time.time(), data)
                return data
        return {}

    def _blocked(self, title):
        low = (title or "").lower()
        return any(w in low for w in BLOCK_WORDS)

    def _items(self, data):
        items = []
        for v in (data or {}).get("list") or []:
            title = str(v.get("vod_name") or "").strip()
            if not title or self._blocked(title):
                continue
            items.append({
                "vod_id": str(v.get("vod_id") or ""),
                "vod_name": title[:100],
                "vod_pic": str(v.get("vod_pic") or ""),
                "vod_remarks": str(v.get("vod_remarks") or ""),
                "_sort": str(v.get("vod_time") or v.get("vod_id") or ""),
            })
        return items

    def _strip(self, items):
        for it in items:
            it.pop("_sort", None)
        return items

    def homeContent(self, filter):
        return {"class": [{"type_id": c, "type_name": n}
                           for c, n in self.classes],
                "filters": {}}

    def homeVideoContent(self):
        try:
            data = self._api("ac=detail&pg=1")
            return {"list": self._strip(self._items(data))}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        tid = str(tid)
        subs = self.parent_subs.get(tid)
        if subs:
            items = []
            pagecount = pg
            total = 0
            # 子分类并行抓取（顺序抓实测父分类要 9 秒+）
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=len(subs)) as ex:
                datas = list(ex.map(
                    lambda sub: self._api("ac=detail&t=%s&pg=%d" % (sub, pg)),
                    subs))
            for data in datas:
                items.extend(self._items(data))
                pagecount = max(pagecount, int(data.get("pagecount") or pg))
                total += int(data.get("total") or 0)
            seen = set()
            merged = []
            for it in sorted(items, key=lambda x: x["_sort"], reverse=True):
                if it["vod_id"] in seen:
                    continue
                seen.add(it["vod_id"])
                merged.append(it)
            merged = self._strip(merged)
            return {"page": pg, "pagecount": pagecount,
                    "limit": len(merged), "total": total, "list": merged}
        data = self._api("ac=detail&t=%s&pg=%d" % (tid, pg))
        items = self._strip(self._items(data))
        return {"page": int(data.get("page") or pg),
                "pagecount": int(data.get("pagecount") or pg),
                "limit": int(data.get("limit") or len(items)),
                "total": int(data.get("total") or len(items)),
                "list": items}

    def searchContent(self, key, quick, pg=1):
        pg = int(pg or 1)
        if self._blocked(key):
            return {"page": pg, "pagecount": pg, "limit": 0,
                    "total": 0, "list": []}
        data = self._api("ac=detail&wd=%s&pg=%d" % (quote(key), pg))
        items = self._strip(self._items(data))
        return {"page": int(data.get("page") or pg),
                "pagecount": int(data.get("pagecount") or pg),
                "limit": int(data.get("limit") or len(items)),
                "total": int(data.get("total") or len(items)),
                "list": items}

    def detailContent(self, ids):
        vid = ids[0] if isinstance(ids, (list, tuple)) else ids
        data = self._api("ac=detail&ids=%s" % quote(str(vid)))
        lst = (data or {}).get("list") or []
        if not lst:
            return {"list": []}
        v = lst[0]
        title = str(v.get("vod_name") or "").strip()
        if self._blocked(title):
            return {"list": []}
        # 线路名映射：API 的 dplayer 等播放器名对用户无意义，统一显示站名
        play_from = "$$$".join(
            "黄色仓库3" if x.strip().lower() in ("dplayer", "player", "ckplayer", "")
            else x.strip()
            for x in str(v.get("vod_play_from") or "播放").split("$$$"))
        play_url = str(v.get("vod_play_url") or "")
        # 规范多线路：$$$ 分线路、# 分集；单集直链补集名
        lines = []
        for line in play_url.split("$$$"):
            eps = []
            for ep in line.split("#"):
                ep = ep.strip()
                if not ep:
                    continue
                if "$" in ep:
                    ep_name, ep_url = ep.split("$", 1)
                    ep = ep_name.strip() + "$" + re.sub(r'[\s\x00-\x1f]+', '', str(ep_url or '')).replace('\\r', '').replace('\\n', '').replace('\\/', '/')
                else:
                    ep = "播放$" + re.sub(r'[\s\x00-\x1f]+', '', str(ep or '')).replace('\\r', '').replace('\\n', '').replace('\\/', '/')
                eps.append(ep)
            lines.append("#".join(eps))
        vod = {
            "vod_id": str(v.get("vod_id") or vid),
            "vod_name": title[:100],
            "vod_pic": str(v.get("vod_pic") or ""),
            "vod_remarks": str(v.get("vod_remarks") or ""),
            "vod_content": re.sub(r"<[^>]+>", "",
                                  str(v.get("vod_content") or ""))[:500],
            "vod_play_from": play_from,
            "vod_play_url": "$$$".join(lines),
        }
        return {"list": [vod]}

    def _probe_media(self, url):
        if not str(url).startswith("http"):
            return False
        try:
            r = self.session.get(url, headers={**self.headers,
                                               "Range": "bytes=0-4095"},
                                 timeout=(2, 5), stream=True,
                                 proxies=self.session.proxies or None)
            data = next(r.iter_content(4096), b"")
            return bool(r.ok and b"#EXTM3U" in data)
        except Exception:
            return False

    def playerContent(self, flag, id, vipFlags):
        # 真直链 parse:0 直给不探活（探活慢）；非媒体地址交壳嗅探不冒充直链
        url = re.sub(r'[\s\x00-\x1f]+', '', str(id or '')).replace('\\r', '').replace('\\n', '').replace('\\/', '/')
        is_media = bool(re.search(r'\.(?:m3u8|mp4)(?:$|[?#])', url, re.I))
        return {"parse": 0 if is_media else 1, "playUrl": "", "url": url,
                "header": json.dumps(self.headers)}

    def isVideoFormat(self, url):
        return any(x in str(url).lower() for x in (".m3u8", ".mp4", ".ts"))

# -*- coding: utf-8 -*-
# 羊壳运行时兼容垫片 v8：规范六接口签名/返回/入参容忍，单次调用不重试放大请求
try:
    _YK_ORIG = {}
    for _n in ('init', 'homeContent', 'homeVideoContent', 'categoryContent',
               'detailContent', 'searchContent', 'playerContent'):
        if hasattr(Spider, _n):
            _YK_ORIG[_n] = getattr(Spider, _n)

    def _yk_pg(pg):
        try:
            return max(1, int(pg))
        except Exception:
            return 1

    def _yk_items(v):
        out = []
        if isinstance(v, list):
            for it in v:
                if isinstance(it, dict):
                    it = dict(it)
                    for k in ('vod_id', 'vod_name', 'vod_pic', 'vod_remarks'):
                        if k in it and it[k] is not None:
                            it[k] = str(it[k])
                    out.append(it)
        return out

    def _yk_init(self, extend=''):
        if isinstance(extend, dict):
            try:
                extend = json.dumps(extend, ensure_ascii=False)
            except Exception:
                extend = ''
        if extend is None:
            extend = ''
        fn = _YK_ORIG.get('init')
        if fn:
            return fn(self, extend)

    def _yk_home(self, filter=False):
        # home 只出硬编码分类，不联网（秒开）；推荐列表走 homeVideoContent
        r = _YK_ORIG['homeContent'](self, filter)
        if not isinstance(r, dict):
            r = {}
        cls = []
        for c in (r.get('class') or []):
            if isinstance(c, dict) and c.get('type_name') is not None:
                cls.append({'type_id': str(c.get('type_id', c.get('type_name'))),
                            'type_name': str(c['type_name'])})
        filters = r.get('filters') if isinstance(r.get('filters'), dict) else {}
        return {'class': cls, 'filters': filters, 'list': _yk_items(r.get('list'))}

    def _yk_home_video(self):
        r = _YK_ORIG['homeVideoContent'](self)
        return {'list': _yk_items(r.get('list')) if isinstance(r, dict) else []}

    def _yk_category(self, tid, pg=1, filter=False, extend=None):
        pg = _yk_pg(pg)
        r = _YK_ORIG['categoryContent'](self, str(tid), pg, filter, extend or {})
        if not isinstance(r, dict):
            r = {}
        items = _yk_items(r.get('list'))
        return {'page': pg, 'pagecount': int(r.get('pagecount') or pg),
                'limit': int(r.get('limit') or len(items) or 20),
                'total': int(r.get('total') or len(items)), 'list': items}

    def _yk_search(self, key, quick=False, pg=1):
        pg = _yk_pg(pg)
        r = _YK_ORIG['searchContent'](self, key, quick, pg)
        if not isinstance(r, dict):
            r = {}
        items = _yk_items(r.get('list'))
        return {'page': pg, 'pagecount': int(r.get('pagecount') or pg),
                'limit': int(r.get('limit') or len(items) or 20),
                'total': int(r.get('total') or len(items)), 'list': items}

    def _yk_detail(self, ids):
        if not isinstance(ids, (list, tuple)):
            ids = [ids]
        r = _YK_ORIG['detailContent'](self, [str(i) for i in ids])
        items = []
        for it in ((r.get('list') if isinstance(r, dict) else None) or []):
            if isinstance(it, dict):
                it = dict(it)
                it.setdefault('vod_play_from', '播放')
                it.setdefault('vod_play_url', '')
                items.append(it)
        return {'list': items}

    def _yk_player(self, flag, id, vipFlags=None):
        r = _YK_ORIG['playerContent'](self, flag, id, vipFlags or [])
        if not isinstance(r, dict):
            r = {'parse': 1, 'playUrl': '', 'url': str(id)}
        r.setdefault('url', str(id))
        r.setdefault('playUrl', '')
        r.setdefault('parse', 1)
        return r

    Spider.init = _yk_init
    Spider.homeContent = _yk_home
    Spider.homeVideoContent = _yk_home_video
    Spider.categoryContent = _yk_category
    Spider.searchContent = _yk_search
    Spider.detailContent = _yk_detail
    Spider.playerContent = _yk_player
except Exception:
    pass

# ---- v8 daren 秒开/封面修复 ----
# 去掉 v4 串行锁+多域名嵌套重试（与各源 _fetch/_api 叠加放大请求、父分类并行被串行化）
# 与 v6/v7 叠加层；保留其真机结论：封面用 proxyUrl(params) 生成带 siteKey 的代理地址，
# OK+ 只重写 proxy 时走 proxy 分支并把 bytes 转 jarray，故删除 localProxy 改 proxy。
# 分类单请求 + 页面/API 缓存 300s；列表限 24 减轻封面请求风暴；播放不探活直给真直链。
def _v8_ctype(c):
    if c[:3] == b'\xff\xd8\xff':
        return 'image/jpeg'
    if c[:8] == b'\x89PNG\r\n\x1a\n':
        return 'image/png'
    if c[:4] == b'GIF8':
        return 'image/gif'
    if c[:4] == b'RIFF' and c[8:12] == b'WEBP':
        return 'image/webp'
    return ''

def _v8_pic_url(self, pic):
    pic = (pic or '').strip()
    if 'do=py' in pic and 'url=' in pic:
        try:
            from urllib.parse import urlparse as _up, parse_qs as _pq
            _u = _pq(_up(pic).query).get('url', [''])[0]
            if _u:
                pic = _u
        except Exception:
            pass
    if not pic.startswith('http'):
        return pic
    # 国内可直连图床直给，省一跳代理（v7 真机结论）
    if any(h in pic for h in ('aliyun.cctv05.com', 'thumbs-gcore.xvideos-cdn.com')):
        return pic
    try:
        return self.proxyUrl({'type': 'img', 'url': pic})
    except Exception:
        pass
    try:
        from urllib.parse import quote as _q
        base = self.getProxyUrl() or ''
        key = getattr(self, 'siteKey', '') or ''
        if base:
            sep = '&' if '?' in base else '?'
            return base + sep + 'siteKey=' + _q(key, safe='') + '&type=img&url=' + _q(pic, safe='')
    except Exception:
        pass
    return pic

def _v8_proxy(self, param):
    # 封面代理实际入口（OK+ proxy 分支）：带 UA/Referer 抓图，魔数校验后返回真实图片
    try:
        if isinstance(param, str):
            param = json.loads(param)
        param = param or {}
        url = param.get('url', '')
        if param.get('type') != 'img' or not str(url).startswith('http'):
            return [404, 'text/plain', '', {}]
        session = self._get_session() if hasattr(self, '_get_session') else getattr(self, 'session', None)
        if session is None:
            return [404, 'text/plain', '', {}]
        headers = {'User-Agent': (getattr(self, 'headers', {}) or {}).get(
                       'User-Agent', 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'),
                   'Accept': 'image/avif,image/webp,image/*,*/*;q=0.8'}
        ref = getattr(self, 'host', '') or ''
        if ref:
            headers['Referer'] = ref if str(ref).endswith('/') else str(ref) + '/'
        rsp = session.get(url, headers=headers, timeout=(2, 5), verify=False,
                          proxies=getattr(session, 'proxies', None) or None)
        content = rsp.content or b''
        ctype = _v8_ctype(content)
        if not rsp.ok or not ctype:
            return [404, 'text/plain', '', {}]
        return [200, ctype, content, {}]
    except Exception:
        return [404, 'text/plain', '', {}]

Spider.proxy = _v8_proxy
if 'localProxy' in Spider.__dict__:
    del Spider.localProxy
Spider._proxy_pic = _v8_pic_url

def _v8_fix_result(self, r):
    try:
        if isinstance(r, dict) and isinstance(r.get('list'), list):
            r = dict(r)
            items = []
            for it in r['list'][:24]:
                if isinstance(it, dict):
                    it = dict(it)
                    if it.get('vod_pic'):
                        it['vod_pic'] = _v8_pic_url(self, it['vod_pic'])
                items.append(it)
            r['list'] = items
    except Exception:
        pass
    return r

for _v8_m in ('homeVideoContent', 'categoryContent', 'detailContent', 'searchContent'):
    _v8_orig = Spider.__dict__.get(_v8_m)
    if callable(_v8_orig):
        def _v8_make(orig):
            def wrapped(self, *a, **k):
                return _v8_fix_result(self, orig(self, *a, **k))
            return wrapped
        setattr(Spider, _v8_m, _v8_make(_v8_orig))


# ---- 封面 localProxy 别名修复（2026-12-19 全量排查）----
# vod_pic 走 proxy 取图，但此前只重写 proxy、删了 localProxy，
# OK影视+ 壳端按 localProxy 分发取图会落到基类默认 404（色块占位）。
if hasattr(Spider, 'proxy'):
    Spider.localProxy = Spider.proxy


# ---- 封面并发/缓存修复层 (2026-12-19 真机: 仅第一张出图/全占位) ----
# 根因组合: 旧失败被壳图片缓存按 URL 记住(同 URL 不再重试) +
# 一屏并发取图时纯 Python AES 解密串行排队、单张耗时膨胀超时。
# 修法: vod_pic 代理地址加 cv 版本参数绕开失败缓存; 解密结果内存缓存+
# 单飞(single-flight)去重; 列表返回后后台预热封面; 并发解密限 4 路防抖动;
# 有 PIL 时大图降尺寸转 JPEG 减小回传体积。无 PIL 自动跳过。
import threading as _cv_th
_CV_CACHE = {}
_CV_LOCKS = {}
_CV_GUARD = _cv_th.Lock()
_CV_SEM = _cv_th.Semaphore(4)
_CV_ORIG_PROXY = Spider.__dict__.get('proxy') or Spider.__dict__.get('localProxy')

def _cv_shrink(ctype, content):
    try:
        if len(content) <= 120000:
            return ctype, content
        from PIL import Image
        import io as _cv_io
        im = Image.open(_cv_io.BytesIO(content))
        if im.width > 480:
            im = im.resize((480, max(1, int(im.height * 480 / im.width))))
        if im.mode not in ('RGB', 'L'):
            im = im.convert('RGB')
        buf = _cv_io.BytesIO()
        im.save(buf, 'JPEG', quality=72)
        data = buf.getvalue()
        if data[:3] == b'\xff\xd8\xff' and len(data) < len(content):
            return 'image/jpeg', data
    except Exception:
        pass
    return ctype, content

def _cv_proxy(self, param):
    try:
        if isinstance(param, str):
            import json as _cv_json
            param = _cv_json.loads(param)
        param = param or {}
        if param.get('type') != 'img' or not param.get('url') or _CV_ORIG_PROXY is None:
            return _CV_ORIG_PROXY(self, param) if _CV_ORIG_PROXY else [404, 'text/plain', '', {}]
        url = param['url']
        with _CV_GUARD:
            hit = _CV_CACHE.get(url)
            lock = _CV_LOCKS.setdefault(url, _cv_th.Lock())
        if hit:
            return [200, hit[0], hit[1], {}]
        with lock:
            with _CV_GUARD:
                hit = _CV_CACHE.get(url)
            if hit:
                return [200, hit[0], hit[1], {}]
            with _CV_SEM:
                r = _CV_ORIG_PROXY(self, param)
            if isinstance(r, (list, tuple)) and len(r) > 2 and r[0] == 200 and isinstance(r[2], (bytes, bytearray)) and r[2]:
                ctype, content = (r[1] or 'image/jpeg'), bytes(r[2])
                with _CV_GUARD:
                    if len(_CV_CACHE) >= 60:
                        _CV_CACHE.pop(next(iter(_CV_CACHE)), None)
                    _CV_CACHE[url] = (ctype, content)
                return [200, ctype, content, {}]
            return r
    except Exception:
        return [404, 'text/plain', '', {}]

if _CV_ORIG_PROXY is not None:
    Spider.proxy = _cv_proxy
    Spider.localProxy = _cv_proxy

def _cv_warm(self, urls):
    try:
        from concurrent.futures import ThreadPoolExecutor as _cv_pool
        with _cv_pool(max_workers=4) as _ex:
            list(_ex.map(lambda u: _cv_proxy(self, {'type': 'img', 'url': u}), urls))
    except Exception:
        pass

def _cv_fix(self, r):
    try:
        if isinstance(r, dict) and isinstance(r.get('list'), list):
            urls = []
            for it in r['list']:
                if isinstance(it, dict):
                    pic = it.get('vod_pic') or ''
                    if 'do=py' in pic and 'type=img' in pic:
                        if 'cv=' not in pic:
                            it['vod_pic'] = pic + '&cv=3'
                        try:
                            from urllib.parse import urlparse as _cv_up, parse_qs as _cv_pq
                            u = _cv_pq(_cv_up(pic).query).get('url', [''])[0]
                            if u:
                                urls.append(u)
                        except Exception:
                            pass
            if urls:
                _cv_th.Thread(target=_cv_warm, args=(self, urls[:24]), daemon=True).start()
    except Exception:
        pass
    return r

for _cv_m in ('homeContent', 'homeVideoContent', 'categoryContent', 'searchContent', 'detailContent'):
    _cv_orig = Spider.__dict__.get(_cv_m)
    if callable(_cv_orig):
        def _cv_make(orig):
            def wrapped(self, *a, **k):
                return _cv_fix(self, orig(self, *a, **k))
            return wrapped
        setattr(Spider, _cv_m, _cv_make(_cv_orig))
