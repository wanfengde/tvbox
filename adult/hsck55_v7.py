# -*- coding: utf-8 -*-
# 黄色仓库3（55ck.net 入口）- TVBox Python 爬虫源（2026-12-17）
# 55ck.net 是入口域名，302 跳到轮换的实际域名；源先解析重定向再调
# 实际域名的 MacCMS 采集 API /api.php/provide/vod/。
# 父分类（1/2/3/4）API 直查为空，合并其子分类列表返回。
import json
import re
import time
from urllib.parse import quote, urlparse

import requests
from base.spider import Spider

BLOCK_WORDS = ("萝莉", "学生", "少女", "未成年", "幼女", "萝", "初中", "高中",
               "校服", "强奸", "乱伦", "迷奸", "偷拍")


class Spider(Spider):
    _HOST_CACHE = ""
    _API_CACHE = {}

    def getName(self):
        return "黄色仓库3"

    def init(self, extend=""):
        self.name = "黄色仓库3"
        self.entries = ["https://55ck.net", "https://hsck.pw"]
        self.entry = self.entries[0]
        # 入口现解析到 333.016hsck.cc(API实测通);旧444已只跳首页,垫底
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
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 13; SM-S918B) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.6099.230 Mobile Safari/537.36",
            "Accept": "application/json,text/html,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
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
                                     timeout=(2, 4), allow_redirects=False,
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

    def _api(self, params):
        cached = type(self)._API_CACHE.get(params)
        if cached and time.time() - cached[0] < 300:
            return cached[1]
        # 已知实际域名直连优先(省入口解析);都失败才去入口现抓最新域名
        hosts = list(getattr(self, 'fallbacks', [self.fallback]))
        deadline = time.time() + 12
        for _i, host in enumerate(hosts):
            if time.time() > deadline:
                break
            try:
                r = self.session.get(host + "/api.php/provide/vod/?" + params,
                                     headers=self.headers, timeout=(2, 4) if _i == 0 else (2, 3),
                                     proxies=self.session.proxies or None)
                if r.status_code == 200:
                    data = r.json()
                    if isinstance(data, dict) and "list" in data:
                        self.host = host
                        type(self)._HOST_CACHE = host
                        type(self)._API_CACHE[params] = (time.time(), data)
                        return data
            except Exception:
                continue
        try:
            host = self._resolve_host()
            if host and host not in hosts:
                r = self.session.get(host + "/api.php/provide/vod/?" + params,
                                     headers=self.headers, timeout=(2, 4),
                                     proxies=self.session.proxies or None)
                data = r.json()
                if isinstance(data, dict) and "list" in data:
                    self.host = host
                    type(self)._HOST_CACHE = host
                    type(self)._API_CACHE[params] = (time.time(), data)
                    return data
        except Exception:
            pass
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
        play_from = str(v.get("vod_play_from") or "播放")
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
                                 timeout=(3, 8), stream=True,
                                 proxies=self.session.proxies or None)
            data = next(r.iter_content(4096), b"")
            return bool(r.ok and b"#EXTM3U" in data)
        except Exception:
            return False

    def playerContent(self, flag, id, vipFlags):
        # 直链 parse:0 直给不探活（探活慢、失败 parse:1 交壳嗅探必挂）
        url = re.sub(r'[\s\x00-\x1f]+', '', str(id or '')).replace('\\r', '').replace('\\n', '').replace('\\/', '/')
        return {"parse": 0, "playUrl": "", "url": url,
                "header": json.dumps(self.headers)}

    def isVideoFormat(self, url):
        return any(x in str(url).lower() for x in (".m3u8", ".mp4", ".ts"))

# -*- coding: utf-8 -*-
# 羊壳运行时兼容垫片：规范六接口签名/返回/入参容忍，内容逻辑不动
try:
    _YK_ORIG = {}
    for _n in ('init','homeContent','homeVideoContent','categoryContent','detailContent','searchContent','playerContent'):
        if hasattr(Spider, _n):
            _YK_ORIG[_n] = getattr(Spider, _n)
    def _yk_pg(pg):
        try: return max(1, int(pg))
        except Exception: return 1
    def _yk_items(v):
        out=[]
        if isinstance(v, list):
            for it in v:
                if isinstance(it, dict):
                    it=dict(it)
                    for k in ('vod_id','vod_name','vod_pic','vod_remarks'):
                        if k in it and it[k] is not None: it[k]=str(it[k])
                    out.append(it)
        return out
    def _yk_call(fn, *argsets):
        last=None
        for a in argsets:
            try: return fn(*a)
            except TypeError as e: last=e; continue
        if last: raise last
    def _yk_init(self, extend=''):
        if isinstance(extend, dict):
            try: extend=json.dumps(extend, ensure_ascii=False)
            except Exception: extend=''
        if extend is None: extend=''
        fn=_YK_ORIG.get('init')
        if fn:
            try: return _yk_call(lambda *a: fn(self,*a), (extend,), ())
            except Exception: pass
    def _yk_home_video(self):
        fn=_YK_ORIG.get('homeVideoContent')
        if fn:
            try:
                r=_yk_call(lambda *a: fn(self,*a), (), (False,))
                if isinstance(r, dict) and r.get('list'): return {'list':_yk_items(r['list'])}
            except Exception: pass
        # 兜底：首分类
        try:
            h=_yk_home(self, False); cls=h.get('class') or []
            if h.get('list'): return {'list':h['list']}
            if cls:
                c=_yk_category(self, cls[0]['type_id'], 1, False, {})
                return {'list':c.get('list') or []}
        except Exception: pass
        return {'list': []}
    def _yk_home(self, filter=False):
        fn=_YK_ORIG.get('homeContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a), (filter,), (False,), ())
            except Exception: r=None
        if not isinstance(r, dict): r={}
        cls=[]
        for c in (r.get('class') or []):
            if isinstance(c, dict) and c.get('type_name') is not None:
                cls.append({'type_id':str(c.get('type_id', c.get('type_name'))), 'type_name':str(c['type_name'])})
            elif isinstance(c, (str,int)):
                cls.append({'type_id':str(c), 'type_name':str(c)})
        filters=r.get('filters') if isinstance(r.get('filters'), dict) else {}
        items=_yk_items(r.get('list'))
        return {'class':cls, 'filters':filters, 'list':items}
    def _yk_category(self, tid, pg=1, filter=False, extend=None):
        pg=_yk_pg(pg); tid=str(tid)
        if extend is None: extend={}
        fn=_YK_ORIG.get('categoryContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a), (tid,pg,filter,extend),(tid,str(pg),filter,extend),(tid,pg,False,{}),(tid,pg))
            except Exception: r=None
        if not isinstance(r, dict): r={}
        items=_yk_items(r.get('list'))
        return {'page':pg,'pagecount':int(r.get('pagecount') or pg),'limit':int(r.get('limit') or len(items) or 20),'total':int(r.get('total') or len(items)),'list':items}
    def _yk_search(self, key, quick=False, pg=1):
        pg=_yk_pg(pg); fn=_YK_ORIG.get('searchContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a),(key,quick,pg),(key,quick,str(pg)),(key,quick))
            except Exception: r=None
        if not isinstance(r, dict): r={}
        items=_yk_items(r.get('list'))
        return {'page':pg,'pagecount':int(r.get('pagecount') or pg),'limit':int(r.get('limit') or len(items) or 20),'total':int(r.get('total') or len(items)),'list':items}
    def _yk_detail(self, ids):
        if not isinstance(ids, (list,tuple)): ids=[ids]
        ids=[str(i) for i in ids]
        fn=_YK_ORIG.get('detailContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a),(ids,),(ids[0] if ids else '',))
            except Exception: r=None
        if not isinstance(r, dict): r={}
        items=[]
        for it in (r.get('list') or []):
            if isinstance(it, dict):
                it=dict(it)
                it.setdefault('vod_play_from','播放'); it.setdefault('vod_play_url','')
                items.append(it)
        return {'list':items}
    def _yk_player(self, flag, id, vipFlags=None):
        fn=_YK_ORIG.get('playerContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a),(flag,id,vipFlags or []),(flag,id))
            except Exception: r=None
        if not isinstance(r, dict): r={'parse':0 if str(id).startswith('http') else 1,'playUrl':'','url':str(id)}
        r.setdefault('url',str(id)); r.setdefault('playUrl','')
        r.setdefault('parse',0 if str(r.get('url') or '').startswith('http') else 1)
        return r
    Spider.init=_yk_init; Spider.homeContent=_yk_home; Spider.homeVideoContent=_yk_home_video
    Spider.categoryContent=_yk_category; Spider.searchContent=_yk_search
    Spider.detailContent=_yk_detail; Spider.playerContent=_yk_player
except Exception:
    pass


# ---- v4: 单请求锁定胜出域名 + 路径缓存去重 + 分类结果长缓存 ----
# 真因: v3竞速层与各源原顺序试域名叠加成请求风暴(单分类最多几十请求),
# 竞速忽略请求域名永远先打首选域名,WAF/checkpoint页(len>500)被误判成功,
# 8秒deadline线程被放弃后仍在后台下载大页面抢带宽,胜出域名从不锁定。
# 前几项有缓存能开,后面分类在风暴+限流+带宽竞争下逐个超时。
# 修法: 无竞速无废弃线程;同路径30分钟缓存去重(外层循环不再放大);
# 只打锁定胜出域名,失败才顺序换下一个(最多3个,总封顶9秒);
# 内容校验剔除WAF页;分类结果非空长缓存;同源请求串行防并发风暴。
import threading as _v4th
import time as _v4time
try:
    import requests as _v4rq
except Exception:
    _v4rq = None
Spider._V4_LOCK = _v4th.RLock()
Spider._V4_CACHE = {}
Spider._V4_FAIL = {}
Spider._V4_RESULT = {}
Spider._V4_GOOD = ''
Spider._V4_BADHOST = {}

def _v4_hosts(self):
    hs = getattr(self, 'hosts', None) or getattr(self, 'HOSTS', None) or getattr(self, 'fallbacks', None) or []
    hs = [str(h).rstrip('/') for h in hs if h]
    h = getattr(self, 'host', '')
    if h and str(h).rstrip('/') not in hs:
        hs.append(str(h).rstrip('/'))
    return hs

def _v4_valid(r):
    try:
        if r is None or r.status_code != 200:
            return False
        c = r.content or b''
        if len(c) < 500:
            return False
        low = c[:4000].lower()
        for w in (b'checkpoint', b'just a moment', b'cf-challenge', b'verify you are human'):
            if w in low:
                return False
        return True
    except Exception:
        return False

def _v4_clone(cached):
    r = _v4rq.Response()
    r.status_code, r._content, r.url = cached[1], cached[2], cached[3]
    r.headers.update(cached[4]); r.encoding = cached[5] or 'utf-8'
    return r

def _v4_get(self, sess, orig_get, url, kwargs):
    m = re.match(r'^(https?://[^/]+)(/.*)?$', str(url), re.S)
    hosts = _v4_hosts(self)
    if not m or _v4rq is None or kwargs.get('stream') or m.group(1) not in hosts:
        kw = dict(kwargs); kw.setdefault('timeout', (3, 8))
        return orig_get(url, **kw)
    path = m.group(2) or '/'
    with Spider._V4_LOCK:
        hit = Spider._V4_CACHE.get(path)
        if hit and _v4time.time() - hit[0] < 1800:
            return _v4_clone(hit)
        if _v4time.time() - Spider._V4_FAIL.get(path, 0) < 20:
            raise Exception('v4 recent fail cached')
        good = Spider._V4_GOOD
        order = ([good] if good in hosts else []) + [h for h in hosts if h != good]
        headers0 = dict(kwargs.get('headers') or {})
        deadline = _v4time.time() + 7
        last_exc, last_r = None, None
        order = [h for h in order if _v4time.time() - Spider._V4_BADHOST.get(h, 0) > 60] or order[:1]
        for host in order[:3]:
            left = deadline - _v4time.time()
            if left < 1.5:
                break
            try:
                hd = dict(headers0)
                if 'Referer' in hd: hd['Referer'] = host + '/'
                if 'Origin' in hd: hd['Origin'] = host
                kw = dict(kwargs); kw['headers'] = hd
                kw['timeout'] = (3, max(2, min(7, left - 1)))
                r = orig_get(host + path, **kw)
                if _v4_valid(r):
                    Spider._V4_GOOD = host
                    try:
                        Spider._V4_CACHE[path] = (_v4time.time(), r.status_code, r.content, r.url, dict(r.headers), r.encoding)
                    except Exception:
                        pass
                    return r
                last_r = r
                Spider._V4_BADHOST[host] = _v4time.time()
            except Exception as e:
                last_exc = e
                Spider._V4_BADHOST[host] = _v4time.time()
        Spider._V4_FAIL[path] = _v4time.time()
        if last_r is not None:
            return last_r
        raise last_exc or Exception('v4 all hosts failed')

def _v4_wrap_session(self, sess):
    try:
        if sess and not getattr(sess, '_v4_wrapped', False):
            orig_get = sess.get
            def get(url, **kwargs):
                return _v4_get(self, sess, orig_get, url, kwargs)
            sess.get = get
            sess._v4_wrapped = True
    except Exception:
        pass
    return sess

_v4_orig_init = Spider.init
def _v4_init(self, extend=''):
    try:
        r = _v4_orig_init(self, extend)
    except TypeError:
        r = _v4_orig_init(self)
    _v4_wrap_session(self, getattr(self, 'session', None))
    return r
Spider.init = _v4_init

for _v4_mname in ('_sess', '_get_session'):
    if hasattr(Spider, _v4_mname):
        _v4_orig_m = getattr(Spider, _v4_mname)
        def _v4_make(orig):
            def wrapped(self, *a, **k):
                return _v4_wrap_session(self, orig(self, *a, **k))
            return wrapped
        setattr(Spider, _v4_mname, _v4_make(_v4_orig_m))

def _v4_cached_category(orig):
    def wrapped(self, tid, pg=1, *a, **k):
        key = (str(tid), str(pg))
        hit = Spider._V4_RESULT.get(key)
        if hit and _v4time.time() - hit[0] < 1800:
            return hit[1]
        r = orig(self, tid, pg, *a, **k)
        if isinstance(r, dict) and r.get('list'):
            if len(r['list']) > 30:
                r = dict(r); r['list'] = r['list'][:30]
            Spider._V4_RESULT[key] = (_v4time.time(), r)
        return r
    return wrapped
Spider.categoryContent = _v4_cached_category(Spider.categoryContent)


# ---- v6 OK影视+真因修复 ----
# APK实证: getProxyUrl()只给 ?do=py 不带siteKey,Java Proxy按siteKey路由,
# 缺siteKey则localProxy不被调用->封面占位字。须用proxyUrl(params)生成。
# app.localProxy分发: 只重写proxy时走proxy分支并把bytes转jarray;故删localProxy改proxy。
# 全站封面统一走代理(带UA/Referer抓图+加密解密),直连图床防盗链一并解决。
_v6_orig_local = Spider.__dict__.get('localProxy')
def _v6_pic_url(self, pic):
    pic = (pic or '').strip()
    if not pic.startswith('http') or 'do=py' in pic:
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
def _v6_ctype(c):
    if c[:3] == b'\xff\xd8\xff': return 'image/jpeg'
    if c[:8] == b'\x89PNG\r\n\x1a\n': return 'image/png'
    if c[:4] == b'GIF8': return 'image/gif'
    if c[:4] == b'RIFF' and c[8:12] == b'WEBP': return 'image/webp'
    return ''
def _v6_proxy(self, param):
    try:
        param = param or {}
        if isinstance(param, str):
            import json as _j; param = _j.loads(param)
        if param.get('type') != 'img' or not param.get('url'):
            return [404, 'text/plain', '', {}]
        # 先用原站localProxy(加密解密逻辑)
        if _v6_orig_local is not None:
            try:
                r = _v6_orig_local(self, param)
                if isinstance(r, (list, tuple)) and len(r) > 2 and r[0] == 200 and isinstance(r[2], (bytes, bytearray)) and _v6_ctype(bytes(r[2])):
                    return [200, r[1] or _v6_ctype(bytes(r[2])), bytes(r[2]), {}]
            except Exception:
                pass
        import requests as _rq
        headers = {'User-Agent': getattr(self, 'UA', '') or 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36',
                   'Accept': 'image/avif,image/webp,image/*,*/*;q=0.8'}
        ref = getattr(self, 'REFERER', '') or getattr(self, 'host', '') or ''
        if ref:
            headers['Referer'] = ref if str(ref).endswith('/') else str(ref) + '/'
        sess = None
        for attr in ('session', '_sess'):
            v = getattr(self, attr, None)
            try:
                sess = v() if callable(v) else v
            except Exception:
                sess = None
            if sess is not None:
                break
        getter = sess.get if sess is not None else _rq.get
        rsp = getter(param['url'], headers=headers, timeout=(3, 6), verify=False)
        content = rsp.content or b''
        if content and not _v6_ctype(content):
            for mname in ('_decrypt_img', '_decrypt', 'decrypt_img'):
                m = getattr(self, mname, None)
                if callable(m):
                    try:
                        dec = m(content)
                        if dec and _v6_ctype(dec):
                            content = dec; break
                    except Exception:
                        pass
        if not content or not _v6_ctype(content):
            return [404, 'text/plain', '', {}]
        return [200, _v6_ctype(content), content, {}]
    except Exception:
        return [404, 'text/plain', '', {}]
Spider.proxy = _v6_proxy
if 'localProxy' in Spider.__dict__:
    del Spider.localProxy
Spider._proxy_pic = _v6_pic_url
def _v6_fix_result(self, r):
    try:
        if isinstance(r, dict) and isinstance(r.get('list'), list):
            for it in r['list']:
                if isinstance(it, dict) and it.get('vod_pic'):
                    it['vod_pic'] = _v6_pic_url(self, it['vod_pic'])
    except Exception:
        pass
    return r
for _v6_m in ('homeVideoContent', 'categoryContent', 'detailContent', 'searchContent'):
    _v6_orig = Spider.__dict__.get(_v6_m)
    if callable(_v6_orig):
        def _v6_make(orig):
            def wrapped(self, *a, **k):
                return _v6_fix_result(self, orig(self, *a, **k))
            return wrapped
        setattr(Spider, _v6_m, _v6_make(_v6_orig))
_v6_orig_home = Spider.__dict__.get('homeContent')
if callable(_v6_orig_home):
    def _v6_home(self, *a, **k):
        r = _v6_orig_home(self, *a, **k)
        try:
            if isinstance(r, dict) and not r.get('list'):
                hv = self.homeVideoContent()
                if isinstance(hv, dict) and hv.get('list'):
                    r = dict(r); r['list'] = hv['list']
                elif r.get('class'):
                    cat = self.categoryContent(r['class'][0].get('type_id'), 1, False, {})
                    if isinstance(cat, dict) and cat.get('list'):
                        r = dict(r); r['list'] = cat['list']
        except Exception:
            pass
        return _v6_fix_result(self, r)
    Spider.homeContent = _v6_home


# ---- v7 真机封面/加载修复 ----
# 真机证据: VM全通但真机占位字/空白。proxy在手机本地抓图,图床被墙则代理也失败;
# X图床thumb-cdn77换thumbs-gcore(同路径同图,gcore国内可达)并直连;
# homeContent去掉v6联网填充(真机超时致全空白),只出分类,列表走homeVideoContent;
# 代理抓图快速失败+候选域名,列表限24减轻封面请求风暴。
_v7_orig_proxy = Spider.__dict__.get('proxy')
def _v7_candidates(url):
    c=[url]
    swaps=[('thumb-cdn77.xvideos-cdn.com','thumbs-gcore.xvideos-cdn.com'),
           ('thumbs-gcore.xvideos-cdn.com','thumb-cdn77.xvideos-cdn.com')]
    for a,b in swaps:
        if a in url: c.insert(0,url.replace(a,b))
    return c[:2]
def _v7_pic_url(self, pic):
    pic=(pic or '').strip()
    if 'do=py' in pic and 'url=' in pic:
        try:
            from urllib.parse import urlparse as _up, parse_qs as _pq
            _u=_pq(_up(pic).query).get('url',[''])[0]
            if _u: pic=_u
        except Exception: pass
    if 'thumb-cdn77.xvideos-cdn.com' in pic:
        pic=pic.replace('thumb-cdn77.xvideos-cdn.com','thumbs-gcore.xvideos-cdn.com')
    if any(h in pic for h in ('thumbs-gcore.xvideos-cdn.com','aliyun.cctv05.com')):
        return pic
    return _v6_pic_url(self, pic)
Spider._proxy_pic=_v7_pic_url
def _v7_proxy(self, param):
    try:
        if isinstance(param,str):
            import json as _j; param=_j.loads(param)
        url=(param or {}).get('url','')
        if not url: return [404,'text/plain','',{}]
        for cand in _v7_candidates(url):
            p=dict(param); p['url']=cand
            r=_v7_orig_proxy(self,p)
            if isinstance(r,(list,tuple)) and r and r[0]==200:
                return r
    except Exception:
        pass
    return [404,'text/plain','',{}]
Spider.proxy=_v7_proxy
_v7_orig_home = Spider.__dict__.get('homeContent')
def _v7_home(self,*a,**k):
    # 屏蔽v6联网填充: home只出分类,秒开不空白
    saved={}
    for m in ('homeVideoContent','categoryContent'):
        if m in self.__dict__: saved[m]=self.__dict__[m]
        self.__dict__[m]=lambda *x,**y: {'list':[]}
    try:
        r=_v7_orig_home(self,*a,**k)
    finally:
        for m in ('homeVideoContent','categoryContent'):
            if m in saved: self.__dict__[m]=saved[m]
            else: self.__dict__.pop(m,None)
    if isinstance(r,dict):
        r=dict(r); r['list']=[]
    return r
Spider.homeContent=_v7_home
for _v7_m in ('homeVideoContent','categoryContent','detailContent','searchContent'):
    _v7_o=Spider.__dict__.get(_v7_m)
    if callable(_v7_o):
        def _v7_make(orig):
            def wrapped(self,*a,**k):
                r=orig(self,*a,**k)
                try:
                    if isinstance(r,dict) and isinstance(r.get('list'),list):
                        r=dict(r); r['list']=r['list'][:24]
                        for it in r['list']:
                            if isinstance(it,dict) and it.get('vod_pic'):
                                it['vod_pic']=_v7_pic_url(self,it['vod_pic'])
                except Exception: pass
                return r
            return wrapped
        setattr(Spider,_v7_m,_v7_make(_v7_o))
