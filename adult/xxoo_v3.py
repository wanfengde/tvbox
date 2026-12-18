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
