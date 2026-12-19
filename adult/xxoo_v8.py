import html as html_lib
import json
import re
import time
from urllib.parse import quote, unquote, urljoin, urlparse
import base64
import requests
from base.spider import Spider

# 已剔除未成年指向分类（萝莉少女/国产学生/绝美少女等）与非自愿主题分类，
# 且列表/详情标题再过一遍关键词过滤。
BLOCK_WORDS = ("萝莉", "学生", "少女", "未成年", "幼女", "萝", "初中", "高中",
               "校服", "强奸", "乱伦", "迷奸", "偷拍")


class Spider(Spider):
    _CACHE = {}
    _PIC_CACHE = {}

    def getName(self):
        return "XXOO"

    def init(self, extend=""):
        self.name = "XXOO"
        self.hosts = ['https://hexi-bqal-xleq.xxxooav-108.com', 'https://xxxooav.com', 'https://www.xxxooav.com']
        self.host = self.hosts[0]
        self._good_host = ''
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": self.host + "/",
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self.classes = [
            {"type_id": "17", "type_name": "国产精品"},
            {"type_id": "18", "type_name": "国产剧情"},
            {"type_id": "47", "type_name": "国产视频"},
            {"type_id": "48", "type_name": "国产自拍"},
            {"type_id": "38", "type_name": "麻豆合集"},
            {"type_id": "247", "type_name": "AI短剧"},
            {"type_id": "1", "type_name": "日本有码"},
            {"type_id": "5", "type_name": "日本无码"},
            {"type_id": "13", "type_name": "中文字幕"},
            {"type_id": "70", "type_name": "人妻熟女"},
            {"type_id": "74", "type_name": "国产OL"},
            {"type_id": "7", "type_name": "日本巨乳"},
            {"type_id": "36", "type_name": "丝袜美腿"},
            {"type_id": "16", "type_name": "日本素人"},
        ]

    def _get(self, path):
        cached = type(self)._CACHE.get(path)
        if cached and time.time() - cached[0] < 300:
            return cached[1]
        hosts = list(getattr(self, 'hosts', None) or [self.host])
        good = getattr(type(self), '_GOOD_HOST', '') or getattr(self, '_good_host', '')
        if good in hosts:
            hosts.remove(good); hosts.insert(0, good)
        deadline = time.time() + 12
        for host in hosts:
            if time.time() > deadline:
                break
            try:
                r = self.session.get(host + path, headers=dict(self.headers, Referer=host + '/'),
                                     timeout=(2, 4), proxies=self.session.proxies or None)
                if r.status_code == 200 and len(r.text) > 3000 and ('/voddetail/' in r.text or 'og:image' in r.text):
                    self._good_host = host; type(self)._GOOD_HOST = host; self.host = host
                    self.headers['Referer'] = host + '/'
                    type(self)._CACHE[path] = (time.time(), r.text)
                    return r.text
            except Exception:
                continue
        return ""

    def _blocked(self, title):
        return any(w in title for w in BLOCK_WORDS)

    @staticmethod
    def _clean_url(url):
        url = html_lib.unescape(str(url or "")).strip().strip('"').strip("'")
        url = url.replace("\\/", "/")
        # player_aaaa 里常见字面 \r \n 残留（截图报错根因），及真实空白
        url = re.sub(r"(\\[rn])+$", "", url).strip()
        url = url.replace("\\r", "").replace("\\n", "").strip()
        if url.startswith("//"):
            url = "https:" + url
        return url

    def _extract_play_url(self, play_html):
        m = re.search(r'player_aaaa\s*=\s*(\{.*?\})\s*</script>', play_html, re.S)
        if m:
            try:
                data = json.loads(m.group(1))
                url = str(data.get("url") or "")
                enc = str(data.get("encrypt") or "0")
                if enc == "1":
                    url = unquote(url)
                elif enc == "2":
                    try:
                        url = unquote(base64.b64decode(url).decode("utf-8", "ignore"))
                    except Exception:
                        pass
                url = self._clean_url(url)
                if url.startswith("http"):
                    return url
            except Exception:
                pass
        m = re.search(r'player_aaaa=\{.*?"url"\s*:\s*"([^"]+)"', play_html, re.S)
        if m:
            url = self._clean_url(m.group(1))
            if url.startswith("http"):
                return url
        m = re.search(r'https?://[^"\'\\s<>]+?\.(?:m3u8|mp4)(?:\?[^"\'\\s<>]*)?', play_html)
        return self._clean_url(m.group(0)) if m else ""

    def _proxy_pic(self, pic):
        # 图床响应头不规范（octet-stream/attachment 等）壳不显示，走 localProxy 转发改头；
        # 路径里任意域名后的双斜杠压成单斜杠（不动 https:// 和查询串）
        pic = (pic or "").strip()
        m = re.match(r"^(https?://[^/?#]+)([^?#]*)(.*)$", pic, re.S)
        if m:
            pic = m.group(1) + re.sub(r"/+", "/", m.group(2)) + m.group(3)
        if not pic.startswith("http"):
            return pic
        try:
            proxy = self.getProxyUrl()
        except Exception:
            proxy = ""
        if proxy:
            return proxy + "&type=img&url=" + quote(pic, safe="")
        return pic

    @staticmethod
    def _img_ctype(content):
        if content[:3] == b"\xff\xd8\xff":
            return "image/jpeg"
        if content[:8] == b"\x89PNG\r\n\x1a\n":
            return "image/png"
        if content[:4] == b"GIF8":
            return "image/gif"
        if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
            return "image/webp"
        return "image/jpeg"

    def _parse_list(self, page_html):
        items = []
        seen = set()
        pattern = re.compile(
            r'<a[^>]+href="/voddetail/(\d+)/"[^>]*title="([^"]*)"[^>]*>(.*?)</a>', re.S)
        for vid, title, inner in pattern.findall(page_html):
            title = html_lib.unescape(title).strip()
            if vid in seen or not title or self._blocked(title):
                continue
            pic = ""
            m = re.search(r'<img[^>]+src="(https?://[^"]+)"', inner)
            if m:
                pic = html_lib.unescape(m.group(1))
            remarks = ""
            m = re.search(r"<small>([^<]+)</small>", inner)
            if m:
                remarks = html_lib.unescape(m.group(1)).strip()
            seen.add(vid)
            if pic:
                type(self)._PIC_CACHE[vid] = pic
            items.append({"vod_id": vid, "vod_name": title,
                          "vod_pic": self._proxy_pic(pic), "vod_remarks": remarks})
        return items

    def homeContent(self, filter):
        return {"class": self.classes, "list": [], "filters": {}}

    def homeVideoContent(self):
        return {"list": self._parse_list(self._get("/t/17/"))[:30]}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg) if str(pg).isdigit() else 1
        path = "/t/%s/" % tid if pg == 1 else "/t/%s-%d/" % (tid, pg)
        items = self._parse_list(self._get(path))
        return {"page": pg, "pagecount": pg + 1 if items else pg,
                "limit": len(items) or 30, "total": 0, "list": items}

    def detailContent(self, ids):
        vid = str(ids[0] if isinstance(ids, list) else ids).strip("/")
        page_html = self._get("/voddetail/%s/" % vid)
        title = ""
        m = re.search(r"<title>在线播放(.+?)\s*\|", page_html)
        if m:
            title = html_lib.unescape(m.group(1)).strip()
        if not title or self._blocked(title):
            return {"list": []}
        pic = ""
        m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', page_html)
        if m:
            pic = html_lib.unescape(m.group(1))
        if not pic:
            # 详情页站方不带封面图，用列表页缓存的封面兜底
            pic = type(self)._PIC_CACHE.get(vid, "")
        lines = []
        seen = set()
        for line in re.findall(r'href="(/v/%s-\d+-\d+/)"' % vid, page_html):
            if line not in seen:
                seen.add(line)
                lines.append(line)
        play_urls = []
        for idx, line in enumerate(lines[:4], 1):
            play_html = self._get(line)
            url = self._extract_play_url(play_html)
            if url.startswith("http"):
                play_urls.append("线路%d$%s" % (idx, url))
        if not play_urls:
            return {"list": []}
        vod = {"vod_id": vid, "vod_name": title, "vod_pic": self._proxy_pic(pic),
               "vod_play_from": "XXOO", "vod_play_url": "#".join(play_urls)}
        return {"list": [vod]}

    def searchContent(self, key, quick, pg="1"):
        if self._blocked(str(key)):
            pg = int(pg) if str(pg).isdigit() else 1
            return {"page": pg, "pagecount": pg, "limit": 0, "total": 0, "list": []}
        pg = int(pg) if str(pg).isdigit() else 1
        path = "/s/wd/%s/" % quote(str(key)) if pg == 1 else "/s/wd/%s-%d/" % (quote(str(key)), pg)
        items = self._parse_list(self._get(path))
        return {"page": pg, "pagecount": pg + 1 if items else pg,
                "limit": len(items) or 30, "total": 0, "list": items}

    def _probe_media(self, url):
        if not str(url).startswith("http"):
            return False
        try:
            r = self.session.get(url, headers={**self.headers, "Range": "bytes=0-4095"},
                                 timeout=(2, 5), stream=True,
                                 proxies=self.session.proxies or None)
            data = next(r.iter_content(4096), b"")
            return bool(r.ok and b"#EXTM3U" in data)
        except Exception:
            return False

    def playerContent(self, flag, id, vipFlags):
        url = self._clean_url(id)
        # 裸 id/相对播放页：在源内解析直链，不交壳嗅探
        if not url.startswith("http"):
            path = url if url.startswith("/") else ""
            if path:
                url = self._extract_play_url(self._get(path))
        elif not re.search(r"\.(m3u8|mp4)(\?|$)", url, re.I):
            # 网页地址：源内抓页提取直链
            try:
                r = self.session.get(url, headers=self.headers, timeout=(2, 5),
                                     proxies=self.session.proxies or None)
                found = self._extract_play_url(r.text)
                if found:
                    url = found
            except Exception:
                pass
        # 直链一律 parse:0 直给；探活失败改 parse:1 会让 Koreplay 报网页解析错误
        return {"parse": 0, "playUrl": "", "url": url, "header": json.dumps(self.headers)}

    def localProxy(self, params):
        try:
            if (params or {}).get("type") != "img":
                return [404, "text/plain", "", {}]
            url = (params or {}).get("url", "")
            if not url.startswith("http"):
                return [404, "text/plain", "", {}]
            headers = {"User-Agent": self.headers.get("User-Agent", ""),
                       "Referer": self.host + "/",
                       "Accept": "image/avif,image/webp,image/*,*/*;q=0.8"}
            rsp = self.session.get(url, headers=headers, timeout=(2, 5),
                                   proxies=self.session.proxies or None)
            content = rsp.content or b""
            if not rsp.ok or not content:
                return [404, "text/plain", "", {}]
            return [200, self._img_ctype(content), content, {}]
        except Exception:
            return [404, "text/plain", "", {}]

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

# ---- v5 OK影视(FongMi)封面适配: 直连真图,Glide按魔数识别,不走localProxy ----
def _v5_direct_pic(self, pic):
    return (pic or '').strip()
Spider._proxy_pic=_v5_direct_pic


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


# ---- v8 XXOO封面修复(学其他站: X换gcore直连/黄仓aliyun直连) ----
# XXOO图床为轮换海外域名(fxfexwiudsx/guzwiayz/qfwyshwxsw等),真机直连/proxy抓图不通;
# 改走图片镜像代理images.weserv.nl直连(服务端抓原图,Glide只连镜像),ssl:前缀+去查询串;
# img12345镜像解析不了,保留proxyUrl带siteKey原路。proxy抓图候选:原图->镜像->http。
_v8_orig_proxy = Spider.__dict__.get('proxy')
def _v8_raw(pic):
    pic=(pic or '').strip()
    if 'do=py' in pic and 'url=' in pic:
        try:
            from urllib.parse import urlparse as _up, parse_qs as _pq
            _u=_pq(_up(pic).query).get('url',[''])[0]
            if _u: pic=_u
        except Exception: pass
    return pic
def _v8_mirror(pic):
    raw=_v8_raw(pic)
    if not raw.startswith('http'): return ''
    if 'images.weserv.nl' in raw: return raw
    host_path=raw.split('://',1)[1].split('?',1)[0]
    if 'img12345.com' in host_path: return ''
    return 'https://images.weserv.nl/?url=ssl:'+host_path+'&w=480'
def _v8_pic_url(self, pic):
    raw=_v8_raw(pic)
    if 'images.weserv.nl' in raw: return raw
    m=_v8_mirror(pic)
    if m: return m
    return _v7_pic_url(self, pic)
Spider._proxy_pic=_v8_pic_url
def _v8_proxy(self, param):
    try:
        if isinstance(param,str):
            import json as _j; param=_j.loads(param)
        url=(param or {}).get('url','')
        if not url: return [404,'text/plain','',{}]
        cands=[url]
        m=_v8_mirror(url)
        if m: cands.append(m)
        if url.startswith('https://'): cands.append('http://'+url[8:])
        for cand in cands:
            p=dict(param); p['url']=cand
            r=_v8_orig_proxy(self,p)
            if isinstance(r,(list,tuple)) and r and r[0]==200:
                return r
    except Exception:
        pass
    return [404,'text/plain','',{}]
Spider.proxy=_v8_proxy
for _v8_m in ('homeVideoContent','categoryContent','detailContent','searchContent'):
    _v8_o=Spider.__dict__.get(_v8_m)
    if callable(_v8_o):
        def _v8_make(orig):
            def wrapped(self,*a,**k):
                r=orig(self,*a,**k)
                try:
                    if isinstance(r,dict) and isinstance(r.get('list'),list):
                        for it in r['list']:
                            if isinstance(it,dict) and it.get('vod_pic'):
                                it['vod_pic']=_v8_pic_url(self,it['vod_pic'])
                except Exception: pass
                return r
            return wrapped
        setattr(Spider,_v8_m,_v8_make(_v8_o))
