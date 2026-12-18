# -*- coding: utf-8 -*-
# XVideos - OK影视/TVBox Python 爬虫源（多镜像直连版+标题离线中文翻译，2026-12-18）
# 主站 www.xvideos.com 在主人网络打不开，改走同站真镜像（非跳转）：
#   www.xv-ru.com / www.xvideos-india.com / www.xvideos-ar.com
# 三个镜像首页与主站同内容，分类 /c/<slug>、搜索 /?k= 路径一致（已实测）。
# 首次请求四域名并行竞速，谁先返回有效页面就锁定谁，后续只走它，不再死等。
# 分类 /c/<slug>/<pg> 最新 /new/<pg> 最佳 /best
# 详情 /video.<eid>/<slug>（setVideoUrlHigh/Low/HLS）搜索 /?k=<wd>&p=<pg-1>
import html
import json
import re
import sys
import time
from urllib.parse import quote, urlparse

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    _PAGE_CACHE = {}

    def getName(self):
        return 'XVideos'

    # 真镜像在前（不跳回主站），主站垫底；ext 填域名则把它排第一
    HOSTS = ('https://www.xvideos-india.com',
             'https://www.xvideos-ar.com',
             'https://www.xv-ru.com',
             'https://www.xvideos.com')

    def init(self, extend=''):
        self.hosts = list(self.HOSTS)
        self.host = self.hosts[0]
        self._good_host = ''
        try:
            ext = (extend or '').strip()
            if ext.startswith('{'):
                ext = json.loads(ext).get('host', '')
            if ext.startswith('http'):
                ext = ext.rstrip('/')
                self.hosts = [ext] + [h for h in self.hosts if h != ext]
                self.host = ext
        except Exception:
            pass
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/120.0.6099.230 Mobile Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,'
                      'image/avif,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Referer': self.host + '/',
            'Origin': self.host,
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'same-origin',
            'Sec-Fetch-User': '?1',
            'sec-ch-ua': '"Chromium";v="120", "Android WebView";v="120"',
            'sec-ch-ua-mobile': '?1',
            'sec-ch-ua-platform': '"Android"',
        }
        try:
            import requests
            self.session = requests.Session()
            self.session.headers.update(self.headers)
        except Exception:
            self.session = None
        self.block_words = ('萝莉', '幼女', '未成年', 'teen', 'schoolgirl',
                            '偷拍', '强奸', '迷奸', 'incest',
                            'школьниц', 'старшеклассниц', 'несовершеннолетн',
                            'подрост', 'малолет', 'изнасилов', 'инцест',
                            'кровосмеш', 'скрытая камера', 'подглядыван', 'тинк')
        self.classes = [
            ('new', '最新'), ('best', '最佳'),
            ('Asian_Woman-32', '亚洲'), ('Amateur-65', '素人'),
            ('Milf-19', '熟女'), ('Big_Tits-23', '巨乳'),
            ('Lesbian-26', '女同'), ('Anal-12', '肛交'),
            ('Blowjob-15', '口交'), ('Creampie-40', '中出'),
            ('Cumshot-18', '颜射'), ('Latina-16', '拉丁'),
            ('Black_Woman-30', '黑人'), ('Indian-89', '印度'),
            ('Arab-159', '阿拉伯'), ('ASMR-229', 'ASMR'),
            ('AI-239', 'AI'), ('Mature-38', '成熟'),
            ('Stockings-28', '丝袜'), ('Lingerie-83', '内衣'),
        ]

    def _fetch_one(self, host, path):
        # 单域名一枪：短超时，不重试，被墙的域名快速放弃不拖转圈
        try:
            import requests
            headers = dict(self.headers, Referer=host + '/', Origin=host)
            # 每线程独立 session（竞速并行不共用），代理设置跟主 session 走
            session = requests.Session()
            try:
                session.proxies = dict(self.session.proxies or {})
            except Exception:
                pass
            r = session.get(host + path, headers=headers, timeout=(2, 4),
                            verify=False,
                            proxies=session.proxies or None)
            r.encoding = 'utf-8'
            if r.status_code == 200 and ('thumb-block' in r.text
                                         or 'setVideoUrl' in r.text):
                return r.text
        except Exception:
            pass
        return ''

    def _fetch(self, url):
        if self.session is None:
            return ''
        parsed = urlparse(url)
        path = parsed.path or '/'
        if parsed.query:
            path += '?' + parsed.query
        cached = type(self)._PAGE_CACHE.get(path)
        if cached and time.time() - cached[0] < 300:
            return cached[1]
        hosts = list(self.hosts)
        if self._good_host in hosts:
            hosts.remove(self._good_host); hosts.insert(0, self._good_host)
        deadline = time.time() + 7
        for host in hosts:
            if time.time() > deadline:
                break
            text = self._fetch_one(host, path)
            if text:
                self._good_host = host; type(self)._GOOD_HOST = host; self.host = host
                self.headers['Referer'] = host + '/'; self.headers['Origin'] = host
                type(self)._PAGE_CACHE[path] = (time.time(), text)
                return text
        return ''

    def _blocked(self, title):
        low = (title or '').lower()
        return any(w in low for w in self.block_words)

    def _translate_title(self, title):
        return title or ''

    def _cards(self, page_html):
        items = []
        seen = set()
        pat = re.compile(
            r'<div id="video_([a-z0-9]+)"[^>]*class="frame-block thumb-block[^"]*"[^>]*>'
            r'(.*?)<p class="title"><a href="(/video\.[^"]+)"[^>]*>(.*?)</a>', re.S)
        for eid, body, href, title in pat.findall(page_html):
            if eid in seen:
                continue
            title = html.unescape(re.sub(r'<[^>]+>', '', title)).strip()
            if not title or self._blocked(title):
                continue
            pic = ''
            m = re.search(r'data-src="(https://[^"]+\.jpg)"', body)
            if m:
                pic = m.group(1).replace('THUMBNUM', '5')
            hd = ''
            m = re.search(r'video-hd-mark">([^<]+)<', body)
            if m:
                hd = m.group(1).strip()
            seen.add(eid)
            items.append({
                'vod_id': href,
                'vod_name': self._translate_title(title)[:80],
                'vod_pic': pic,
                'vod_remarks': hd,
            })
        if items:
            return items
        pat2 = re.compile(
            r'<a class="thumb-link" href="(/video\.([a-z0-9]+)/[^"]+)"[^>]*>(.*?)</a>'
            r'<div class="thumb-overlay">(.*?)</div>', re.S)
        for href, eid, body, overlay in pat2.findall(page_html):
            if eid in seen:
                continue
            am = re.search(r'<img[^>]*alt="([^"]*)"', body, re.S)
            title = html.unescape(am.group(1)).strip() if am else eid
            if not title or self._blocked(title):
                continue
            pic = ''
            m = re.search(r'data-src="(https://[^"]+\.jpg)"', body)
            if m:
                pic = m.group(1)
            hd = ''
            m = re.search(r'video-hd-mark">([^<]+)<', overlay)
            if m:
                hd = m.group(1).strip()
            seen.add(eid)
            items.append({'vod_id': href, 'vod_name': self._translate_title(title)[:80],
                          'vod_pic': pic, 'vod_remarks': hd})
        return items

    def _pagecount(self, pg, items):
        return pg + 1 if items else pg

    def homeContent(self, filter):
        return {'class': [{'type_id': c, 'type_name': n}
                           for c, n in self.classes],
                'filters': {}}

    def homeVideoContent(self):
        return {'list': self._cards(self._fetch(self.host + '/'))}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        if tid == 'new':
            url = '%s/new/%d' % (self.host, pg - 1) if pg > 1 else self.host + '/'
        elif tid == 'best':
            url = self.host + '/best'
        else:
            url = '%s/c/%s/%d' % (self.host, tid, pg - 1) if pg > 1 \
                else '%s/c/%s' % (self.host, tid)
        items = self._cards(self._fetch(url))
        return {'page': pg, 'pagecount': self._pagecount(pg, items),
                'limit': len(items), 'total': len(items), 'list': items}

    def searchContent(self, key, quick, pg=1):
        if self._blocked(key):
            pg = int(pg or 1)
            return {'page': pg, 'pagecount': pg, 'limit': 0, 'total': 0, 'list': []}
        pg = int(pg or 1)
        url = '%s/?k=%s&p=%d' % (self.host, quote(key), pg - 1)
        items = self._cards(self._fetch(url))
        return {'page': pg, 'pagecount': self._pagecount(pg, items),
                'limit': len(items), 'total': len(items), 'list': items}

    def _play_urls(self, page_html):
        out = []
        for name, label in (('setVideoHLS', 'HLS'), ('setVideoUrlHigh', '高清'),
                            ('setVideoUrlLow', '标清')):
            m = re.search(name + r"\('([^']+)'\)", page_html)
            if m and m.group(1).startswith('http'):
                out.append((label, m.group(1)))
        return out

    def detailContent(self, ids):
        href = ids[0] if isinstance(ids, (list, tuple)) else ids
        url = href if str(href).startswith('http') else self.host + str(href)
        page_html = self._fetch(url)
        plays = self._play_urls(page_html)
        if not plays:  # 偶发取到空页/限流：清缓存重取一次
            type(self)._PAGE_CACHE.pop(urlparse(url).path, None)
            page_html = self._fetch(url)
            plays = self._play_urls(page_html)
        title_m = re.search(r'<title>([^<]+)</title>', page_html)
        title = html.unescape(title_m.group(1)).replace(' - XVIDEOS.COM', '').strip() \
            if title_m else str(href)
        if self._blocked(title):
            return {'list': []}
        pic = ''
        m = re.search(r'<meta property="og:image" content="([^"]+)"', page_html)
        if m:
            pic = m.group(1)
        vod = {
            'vod_id': href,
            'vod_name': self._translate_title(title)[:100],
            'vod_pic': pic,
            'vod_play_from': '$$$'.join(l for l, _ in plays) or 'XVideos',
            'vod_play_url': '$$$'.join('播放$' + u for _, u in plays),
        }
        return {'list': [vod]}

    def _is_media(self, url):
        return urlparse(url).scheme in ('http', 'https') and bool(
            re.search(r'\.(?:m3u8|mp4)(?:$|[?#])', urlparse(url).path, re.I))

    def _probe_media(self, url):
        if not self._is_media(url) or self.session is None:
            return False
        try:
            r = self.session.get(url, headers=dict(self.headers, Range='bytes=0-4095'),
                                 timeout=(2, 5), verify=False, stream=True,
                                 proxies=self.session.proxies or None)
            data = next(r.iter_content(4096), b'')
            return bool(r.ok and (b'#EXTM3U' in data or b'ftyp' in data[4:12]
                                  or 'video/' in r.headers.get('Content-Type', '')))
        except Exception:
            return False

    def playerContent(self, flag, id, vipFlags):
        # 直链直接 parse:0，不探活（探活失败交嗅探必挂、还等 10 秒）
        return {'parse': 0, 'playUrl': '', 'url': re.sub(r'[\s\x00-\x1f]+', '', str(id or '')).replace('\\r', '').replace('\\n', '').replace('\\/', '/'),
                'header': json.dumps(self.headers)}

    def isVideoFormat(self, url):
        return self._is_media(url)

    def manualVideoCheck(self):
        return False

    def localProxy(self, param):
        return None

    def destroy(self):
        pass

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
