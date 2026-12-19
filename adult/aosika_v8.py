# -*- coding: utf-8 -*-
# 奥斯卡 MacCMS 采集API py包装: ac=videolist 带 vod_pic/vod_play_url, 适配 OK影视
# 分类为 API 全量非底线类(底线类已剔除, 父分类 videolist 为空不显示); home 硬编码秒开
import html, json, re, time
import requests
from base.spider import Spider
BLOCK=("萝莉","童颜","少女","学生","幼女","未成年","强奸","偷拍","换脸","监控","门事件","去衣","泄露","流出","人兽")
def _s(v):
    return "" if v is None else str(v).strip()
class Spider(Spider):
    def getName(self): return "奥斯卡"
    def init(self, extend=""):
        self.api="https://aosikazy.com/api.php/provide/vod/"
        try:
            ext=(extend or "").strip()
            if ext.startswith("{"):
                ext=json.loads(ext).get("api","") or json.loads(ext).get("host","")
            if ext.startswith("http") and "api.php" in ext:
                self.api=ext.rstrip("/")+"/"
        except Exception:
            pass
        self.classes=[[20, '国产视频'], [21, '中文字幕'], [22, '国产传媒'], [23, '日本有码'], [24, '日本无码'], [25, '欧美无码'], [27, '制服诱惑'], [28, '国产主播'], [29, '激情动漫'], [31, '抖阴视频'], [32, '女优明星'], [35, '网曝黑料'], [37, '伦理三级'], [38, 'AV解说'], [39, 'SM调教'], [41, '极品媚黑'], [42, '女同性恋'], [43, '网红头条'], [45, '人妖系列'], [46, '韩国主播'], [47, 'VR视角']]
        self.headers={"User-Agent":"Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"}
        self.session=requests.Session()
        self.session.headers.update(self.headers)
        self._cache={}
    def _get(self, params):
        key=json.dumps(params,sort_keys=True)
        now=time.time()
        hit=self._cache.get(key)
        if hit and now-hit[0]<300: return hit[1]
        try:
            r=self.session.get(self.api,params=params,headers=self.headers,timeout=(3,8),verify=False)
            j=r.json()
            if not isinstance(j,dict): return {}
        except Exception:
            return {}
        self._cache[key]=(now,j); return j
    def _items(self, lst):
        out=[]
        for v in lst or []:
            name=re.sub(r'\s*">\s*$',"",html.unescape(re.sub(r"<[^>]+>","",_s(v.get("vod_name")))).strip())
            if not name or any(b in name for b in BLOCK): continue
            out.append({"vod_id":_s(v.get("vod_id")),"vod_name":name,
                        "vod_pic":_s(v.get("vod_pic")),"vod_remarks":_s(v.get("vod_remarks"))})
        return out
    def homeContent(self, filter):
        return {"class":[{"type_id":str(i),"type_name":c} for i,c in self.classes],"filters":{},"list":[]}
    def homeVideoContent(self):
        j=self._get({"ac":"videolist","pg":1})
        return {"list":self._items(j.get("list"))[:30]}
    def categoryContent(self, tid, pg, filter, extend):
        try: pg=max(1,int(pg))
        except Exception: pg=1
        t=str(tid)
        if not t.isdigit():
            for i,c in self.classes:
                if c==t: t=str(i); break
        j=self._get({"ac":"videolist","t":t,"pg":pg})
        lst=self._items(j.get("list"))
        return {"page":pg,"pagecount":int(j.get("pagecount") or pg),"limit":len(lst) or 30,
                "total":int(j.get("total") or len(lst)),"list":lst}
    def detailContent(self, ids):
        vid=ids[0] if isinstance(ids,list) and ids else str(ids)
        j=self._get({"ac":"detail","ids":vid})
        lst=j.get("list") or []
        if not lst: return {"list":[]}
        v=lst[0]
        return {"list":[{"vod_id":_s(v.get("vod_id")) or str(vid),
            "vod_name":html.unescape(re.sub(r"<[^>]+>","",_s(v.get("vod_name")))).strip(),
            "vod_pic":_s(v.get("vod_pic")),"type_name":_s(v.get("type_name")),
            "vod_remarks":_s(v.get("vod_remarks")),
            "vod_content":re.sub(r"<[^>]+>","",_s(v.get("vod_content"))),
            "vod_play_from":_s(v.get("vod_play_from")) or "播放",
            "vod_play_url":_s(v.get("vod_play_url"))}]}
    def searchContent(self, key, quick, pg="1"):
        try: pg=max(1,int(pg))
        except Exception: pg=1
        j=self._get({"ac":"videolist","wd":key,"pg":pg})
        lst=self._items(j.get("list"))
        return {"page":pg,"pagecount":int(j.get("pagecount") or pg),"limit":len(lst) or 30,
                "total":int(j.get("total") or len(lst)),"list":lst}
    def _is_media(self, url):
        return bool(re.match(r"https?://",url or "")) and bool(re.search(r"\.(?:m3u8|mp4)(?:$|[?#])",url or "",re.I))
    def _probe_media(self, url):
        # 真直链门禁(实测用): m3u8 须返回 #EXTM3U, mp4 须视频响应; 播放去探活不调用
        if not self._is_media(url): return ""
        try:
            rsp=self.session.get(url,headers=dict(self.headers,Range="bytes=0-4095"),
                                 timeout=(2,3),verify=False,stream=True)
            data=next(rsp.iter_content(4096),b"")
            ctype=rsp.headers.get("Content-Type","").lower(); final=rsp.url; rsp.close()
            if not rsp.ok: return ""
            if re.search(r"\.m3u8(?:$|[?#])",final,re.I):
                return final if b"#EXTM3U" in data else ""
            return final if ("video/" in ctype or b"ftyp" in data[4:12]) else ""
        except Exception:
            return ""
    def playerContent(self, flag, id, vipFlags):
        url=re.sub(r"[\s\x00-\x1f]+","",str(id or "")).replace("\\/","/")
        # API 直链已实测为真 m3u8, parse:0 直给去探活; 非媒体地址交壳嗅探
        return {"parse":0 if self._is_media(url) else 1,"playUrl":"","url":url,
                "header":json.dumps(self.headers)}
    def localProxy(self, param):
        return [404,"text/plain","",{}]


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
