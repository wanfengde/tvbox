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
            ('Solo_and_Masturbation-33', '自慰'), ('Interracial-27', '跨种族'),
            ('Brunette-25', '棕发'), ('Blonde-20', '金发'),
            ('Ass-14', '臀部'), ('Big_Ass-24', '大臀'), ('Big_Cock-34', '大屌'),
            ('Gangbang-69', '群交'), ('Squirting-56', '潮吹'),
            ('Oiled-22', '油光'), ('Femdom-235', '女王'), ('Cuckold-237', '绿帽'),
            ('Bi_Sexual-62', '双性'), ('bbw-51', 'BBW'), ('Gapes-167', 'Gapes'),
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
            r = session.get(host + path, headers=headers, timeout=(2, 3),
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
        deadline = time.time() + 6
        for host in hosts[:3]:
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
            if m and m.group(1).startswith('http') and m.group(1) not in [u for _, u in out]:
                out.append((label, m.group(1)))
        if not out:  # 新版播放器兜底: JSON-LD contentUrl 直链
            m = re.search(r'"contentUrl":\s*"(https://[^"]+\.(?:mp4|m3u8)[^"]*)"', page_html)
            if m:
                out.append(('播放', html.unescape(m.group(1))))
        return out

    def detailContent(self, ids):
        href = ids[0] if isinstance(ids, (list, tuple)) else ids
        url = href if str(href).startswith('http') else self.host + str(href)
        page_html = self._fetch(url)
        plays = self._play_urls(page_html)  # 不重试: 重取一轮曾拖到19秒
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
