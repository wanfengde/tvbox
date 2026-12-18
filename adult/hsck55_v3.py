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
        self.fallbacks = ["https://333.016hsck.cc", "https://444.015hsck.cc"]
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


# ---- v3: 多域名并行竞速 + 接口8秒封顶(前几项能开后面打不开的系统性修复) ----
# 根因: 顺序试域名时慢/墙域名逐个吃满超时叠加,未缓存的后面分类超壳等待被放弃。
# 修法: 同路径多域名并行请求,首个200有效响应即返回不等慢域名;接口总封顶8秒快速返回。
import threading as _v3th
import time as _v3time
try:
    import requests as _v3rq
except Exception:
    _v3rq = None

def _v3_hosts(self):
    hs = getattr(self, 'hosts', None) or getattr(self, 'HOSTS', None) or getattr(self, 'fallbacks', None) or []
    hs = [str(h).rstrip('/') for h in hs if h]
    h = getattr(self, 'host', '')
    if h and str(h).rstrip('/') not in hs:
        hs.append(str(h).rstrip('/'))
    return hs

def _v3_race(self, sess, orig_get, url, kwargs):
    try:
        m = re.match(r'^(https?://[^/]+)(/.*)?$', str(url), re.S)
        if not m or _v3rq is None:
            return orig_get(url, **kwargs)
        base, path = m.group(1), m.group(2) or '/'
        hosts = _v3_hosts(self)
        if base not in hosts or len(hosts) < 2:
            kw = dict(kwargs); kw['timeout'] = (2, 6)
            return orig_get(url, **kw)
        # 已锁定胜出域名时只打它(快),失败再竞速全部
        good = getattr(type(self), '_GOOD_HOST', '') or getattr(type(self), '_GOOD', '') or getattr(self, '_good_host', '')
        order = ([good] if good in hosts else []) + [h for h in hosts if h != good]
        headers0 = dict(kwargs.get('headers') or {})
        proxies = kwargs.get('proxies')
        stream = kwargs.get('stream', False)
        results = []
        lock = _v3th.Lock()
        def one(host):
            try:
                hd = dict(headers0)
                if 'Referer' in hd: hd['Referer'] = host + '/'
                if 'Origin' in hd: hd['Origin'] = host
                cs = _v3rq.Session()
                try:
                    cs.cookies.update(sess.cookies); cs.headers.update(sess.headers)
                    cs.proxies = dict(sess.proxies or {})
                except Exception:
                    pass
                r = cs.get(host + path, headers=hd, timeout=(2, 4),
                           verify=False, proxies=proxies, stream=stream)
                ok = (r.status_code == 200 and (stream or len(r.content or b'') > 500))
                with lock:
                    results.append((ok, host, r))
            except Exception:
                with lock:
                    results.append((False, host, None))
        # 先用原session打首选域名(保留cookie,读超时封顶3秒),不行再并行竞速其余
        try:
            kw = dict(kwargs); kw['timeout'] = (2, 3)
            r0 = orig_get(order[0] + path, **kw)
            if r0.status_code == 200 and (stream or len(r0.content or b'') > 500):
                return r0
        except Exception:
            pass
        threads = []
        for host in order[:6]:
            t = _v3th.Thread(target=one, args=(host,)); t.daemon = True; t.start(); threads.append(t)
        deadline = _v3time.time() + 4.5
        while _v3time.time() < deadline:
            with lock:
                got = [x for x in results if x[0]]
                done = len(results)
            if got:
                return got[0][2]
            if done >= len(order[:6]):
                break
            _v3time.sleep(0.05)
        with lock:
            got = [x for x in results if x[0]]
            anyr = [x for x in results if x[2] is not None]
        if got:
            return got[0][2]
        if anyr:
            return anyr[0][2]
        raise Exception('v3 race all hosts failed')
    except Exception:
        # 竞速失败时不再顺序重试叠加,直接抛给上层返回空结构
        raise

def _v3_wrap_session(self, sess):
    try:
        if sess and not getattr(sess, '_v3_wrapped', False):
            orig_get = sess.get
            def get(url, **kwargs):
                return _v3_race(self, sess, orig_get, url, kwargs)
            sess.get = get
            sess._v3_wrapped = True
    except Exception:
        pass
    return sess

_v3_orig_init = Spider.init
def _v3_init(self, extend=''):
    try:
        r = _v3_orig_init(self, extend)
    except TypeError:
        r = _v3_orig_init(self)
    _v3_wrap_session(self, getattr(self, 'session', None))
    return r
Spider.init = _v3_init

for _v3_mname in ('_sess', '_get_session'):
    if hasattr(Spider, _v3_mname):
        _v3_orig_m = getattr(Spider, _v3_mname)
        def _v3_make(orig):
            def wrapped(self, *a, **k):
                return _v3_wrap_session(self, orig(self, *a, **k))
            return wrapped
        setattr(Spider, _v3_mname, _v3_make(_v3_orig_m))

def _v3_deadline(orig, empty):
    def wrapped(self, *a, **k):
        box = {}
        def run():
            try:
                box['r'] = orig(self, *a, **k)
            except Exception:
                box['r'] = None
        t = _v3th.Thread(target=run); t.daemon = True; t.start(); t.join(8)
        r = box.get('r')
        if not isinstance(r, dict):
            return dict(empty)
        if isinstance(r.get('list'), list) and len(r['list']) > 30:
            r = dict(r); r['list'] = r['list'][:30]
        return r
    return wrapped

Spider.categoryContent = _v3_deadline(Spider.categoryContent,
    {'page': 1, 'pagecount': 1, 'limit': 30, 'total': 0, 'list': []})
Spider.homeVideoContent = _v3_deadline(Spider.homeVideoContent, {'list': []})
Spider.searchContent = _v3_deadline(Spider.searchContent, {'list': []})
Spider.detailContent = _v3_deadline(Spider.detailContent, {'list': []})
