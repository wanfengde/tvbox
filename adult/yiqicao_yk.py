# -*- coding: utf-8 -*-
# 一起草 - OK影视/TVBox Python 爬虫源
# 分类 /video/Categories/{id}-{pg}.html  搜索 /search/keyword/page/{pg}/wd/{wd}.html
# 详情/播放 /video/play/{id}-1-1.html（页面内直出 m3u8）
# 换域名不用改代码：配置 ext 填新域名，如 "ext": "https://新域名"
import html
import json
import re
import sys
import time
from urllib.parse import quote, urljoin, urlparse

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    _PAGE_CACHE = {}
    def getName(self):
        return '一起草'

    def init(self, extend=''):
        self.host = 'https://17ca.tv'
        try:
            ext = (extend or '').strip()
            if ext.startswith('{'):
                ext = json.loads(ext).get('host', '')
            if ext.startswith('http'):
                self.host = ext.rstrip('/')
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
        self.block_words = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生',
                            '偷拍', '监控', '门事件', '换脸', '强奸', '迷奸',
                            'AI去衣', '去衣', '私拍流出', '私密视频流出', '视频泄密')
        self.classes = [
            ('1', '国产'), ('2', '日韩'), ('3', '欧美'), ('4', '伦理'),
            ('5', '动漫'), ('6', '同性恋'), ('9', '成人AI'), ('36', 'AI短剧'),
            ('11', '国产自拍'), ('12', '吃瓜黑料'), ('13', '探花现场'),
            ('14', '乱伦系列'), ('15', '国产av'), ('16', '福利姬'),
            ('18', '成人主播'), ('19', '无码中字'), ('20', 'JAV自拍'),
            ('21', '中文字幕'), ('22', 'jav无码'), ('23', 'AV解说'),
            ('24', '欧美大片'), ('25', '黑人专区'), ('27', '港台三级'), ('28', '日韩三级'), ('29', '欧美三级'),
            ('51', '东南亚三级'), ('30', '3D动漫'), ('31', '次元动漫'),
            ('32', '男同GAY'), ('33', '女同百合'), ('34', '伪娘'),
        ]

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(m3u8|mp4)(\?|$)', url or ''))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass


    def _get_session(self):
        session = getattr(self, 'session', None)
        if session is None:
            try:
                import requests
                session = requests.Session()
                session.headers.update(self.headers)
            except Exception:
                session = None
            self.session = session
        return session

    def _is_media(self, url):
        from urllib.parse import urlparse
        url = str(url or '')
        return urlparse(url).scheme in ('http', 'https') and bool(
            re.search(r'\.(?:m3u8|mp4)(?:$|[?#])', urlparse(url).path, re.I))

    def _probe_media(self, url):
        # 真直链门禁：m3u8 必须返回 #EXTM3U，mp4 必须为视频响应/ ftyp
        if not self._is_media(url):
            return ''
        session = self._get_session()
        if session is None:
            return ''
        try:
            from urllib.parse import urlparse
            rsp = session.get(
                url, headers=dict(self.headers, Range='bytes=0-4095'),
                timeout=(5, 10), verify=False, stream=True,
                proxies=session.proxies or None)
            data = next(rsp.iter_content(4096), b'')
            ctype = rsp.headers.get('Content-Type', '').lower()
            final = rsp.url
            rsp.close()
            if not rsp.ok:
                return ''
            if re.search(r'\.m3u8(?:$|[?#])', urlparse(final).path, re.I):
                return final if b'#EXTM3U' in data else ''
            return final if ('video/' in ctype or b'ftyp' in data[4:12]) else ''
        except Exception:
            return ''

    def _play_headers(self, referer=''):
        h = dict(self.headers)
        if referer:
            h['Referer'] = referer
        h['Accept'] = '*/*'
        h['Sec-Fetch-Dest'] = 'empty'
        h['Sec-Fetch-Mode'] = 'cors'
        h['Sec-Fetch-Site'] = 'cross-site'
        return h

    def _play_result(self, url, referer=''):
        headers = self._play_headers(referer)
        verified = self._probe_media(url)
        if verified:
            return {'parse': 0, 'playUrl': '', 'url': verified,
                    'header': json.dumps(headers)}
        # 详情页直出的真 m3u8，但本机探活失败（CDN 对程序请求不友好）：
        # 优先走 localProxy 由壳内 session 带头取清单/分片，无代理时直给
        # parse:0 + 完整请求头，不再 parse:1 交嗅探（嗅探拿不到播放地址）。
        try:
            proxy = self.getProxyUrl()
        except Exception:
            proxy = ''
        if proxy:
            return {'parse': 0, 'playUrl': '',
                    'url': proxy + '&type=hls&url=' + quote(str(url), safe=''),
                    'header': json.dumps(headers)}
        return {'parse': 0, 'playUrl': '', 'url': str(url or ''),
                'header': json.dumps(headers)}

    def _fetch(self, url):
        if not url.startswith('http'):
            url = urljoin(self.host + '/', url.lstrip('/'))
        cached = type(self)._PAGE_CACHE.get(url)
        if cached and time.time() - cached[0] < 300:
            return cached[1]
        # 按模板只用 session 取页；壳 fetch 无超时会挂起，不用
        for attempt in range(3):
            try:
                session = self._get_session()
                if session is not None:
                    rsp = session.get(url, headers=self.headers, timeout=(3, 8),
                                      verify=False,
                                      proxies=session.proxies or None)
                    rsp.encoding = 'utf-8'
                    if rsp.text and len(rsp.text) > 500:
                        type(self)._PAGE_CACHE[url] = (time.time(), rsp.text)
                        return rsp.text
            except Exception:
                pass
            if attempt < 2:
                time.sleep(0.5)
        return ''


    @staticmethod
    def _clean(text):
        return html.unescape(re.sub(r'<[^>]+>', '', text or '')).strip()

    def _blocked(self, name):
        return any(w in (name or '') for w in self.block_words)

    def _parse_list(self, page_html):
        items, seen = [], set()
        pattern = re.compile(
            r'href="/video/play/(\d+)-\d+-\d+\.html"[\s\S]*?'
            r'data-src="([^"]+)"\s+alt="([^"]*)"[\s\S]*?bg-black[^>]*>([\d:]+)<')
        for m in pattern.finditer(page_html or ''):
            vid = m.group(1)
            pic = html.unescape(m.group(2))
            title = self._clean(m.group(3))
            if vid in seen or not title or self._blocked(title):
                continue
            seen.add(vid)
            items.append({'vod_id': vid, 'vod_name': title,
                          'vod_pic': pic, 'vod_remarks': m.group(4)})
        return items

    def homeContent(self, filter):
        return {'class': [{'type_id': t, 'type_name': n} for t, n in self.classes],
                'filters': {}}

    def homeVideoContent(self):
        return {'list': self._parse_list(self._fetch('/video/Categories/1-1.html'))[:40]}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        page = self._fetch('/video/Categories/%s-%s.html' % (tid, pg))
        items = self._parse_list(page)
        pages = [int(x) for x in re.findall(
            r'/video/Categories/%s-(\d+)\.html' % re.escape(str(tid)), page)]
        pagecount = max(pages) if pages else pg
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                'limit': len(items) or 20, 'total': pagecount * (len(items) or 20)}

    def detailContent(self, ids):
        vid = re.search(r'(\d+)', str(ids[0] if isinstance(ids, (list, tuple)) else ids)).group(1)
        page = self._fetch('/video/play/%s-1-1.html' % vid)
        if not page:
            return {'list': []}
        tm = re.search(r'<title>(.*?)</title>', page, re.S)
        title = self._clean(tm.group(1)).split('_')[0].strip() if tm else ''
        pm = re.search(r'property="og:image"\s+content="([^"]+)"', page)
        urls, seen = [], set()
        for m in re.finditer(r'(https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*)', page):
            u = html.unescape(m.group(1))
            if u not in seen:
                seen.add(u)
                urls.append(u)
        detail_url = self.host + '/video/play/%s-1-1.html' % vid
        eps = ['%s$%s@@%s' % ('播放' if i == 1 else '播放%d' % i, u, detail_url)
               for i, u in enumerate(urls, 1)]
        return {'list': [{
            'vod_id': vid, 'vod_name': title,
            'vod_pic': html.unescape(pm.group(1)) if pm else '',
            'type_name': '一起草', 'vod_year': '', 'vod_remarks': '',
            'vod_content': '', 'vod_play_from': '一起草',
            'vod_play_url': '#'.join(eps)}]}

    def searchContent(self, key, quick, pg='1'):
        pg = int(pg or 1)
        items = self._parse_list(self._fetch(
            '/search/keyword/page/%s/wd/%s.html' % (pg, quote(key))))
        return {'list': items, 'page': pg,
                'pagecount': pg + 1 if len(items) >= 12 else pg,
                'limit': len(items) or 12, 'total': len(items)}

    def playerContent(self, flag, id, vipFlags):
        play_id = str(id)
        referer = ''
        if '@@' in play_id:
            play_id, referer = play_id.split('@@', 1)
        if self._is_media(play_id):
            return self._play_result(play_id, referer)
        return {'parse': 1, 'playUrl': '', 'url': play_id,
                'header': json.dumps(self._play_headers(referer))}

    def localProxy(self, param):
        # type=hls: 带头取 m3u8 并把分片/key 重写为本地代理；type=ts: 带头取分片
        try:
            ptype = (param or {}).get('type', '')
            url = (param or {}).get('url', '')
            if not url:
                return None
            session = self._get_session()
            headers = self._play_headers(self.host + '/')
            rsp = session.get(url, headers=headers, timeout=(5, 10),
                              proxies=session.proxies or None)
            if ptype == 'hls':
                text = rsp.text
                proxy = ''
                try:
                    proxy = self.getProxyUrl()
                except Exception:
                    pass
                out = []
                for line in text.splitlines():
                    ls = line.strip()
                    if ls.startswith('#EXT-X-KEY') and 'URI="' in ls and proxy:
                        line = re.sub(r'URI="([^"]+)"',
                                      lambda m: 'URI="%s&type=ts&url=%s"' % (
                                          proxy, quote(urljoin(url, m.group(1)), safe='')),
                                      line)
                    elif ls and not ls.startswith('#') and proxy:
                        line = proxy + '&type=ts&url=' + quote(urljoin(url, ls), safe='')
                    out.append(line)
                return [200, 'application/vnd.apple.mpegurl', '\n'.join(out)]
            return [200, rsp.headers.get('Content-Type', 'video/mp2t'), rsp.content]
        except Exception:
            return None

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
        if not items:
            fn2=_YK_ORIG.get('homeVideoContent')
            if fn2:
                try:
                    r2=_yk_call(lambda *a: fn2(self,*a), (), (False,))
                    if isinstance(r2, dict): items=_yk_items(r2.get('list'))
                except Exception: pass
        return {'class':cls, 'filters':filters, 'list':items}
    def _yk_category(self, tid, pg=1, filter=False, extend=None):
        pg=_yk_pg(pg); tid=str(tid)
        if extend is None: extend={}
        fn=_YK_ORIG.get('categoryContent'); r=None
        if fn:
            r=_yk_call(lambda *a: fn(self,*a), (tid,pg,filter,extend),(tid,str(pg),filter,extend),(tid,pg,False,{}),(tid,pg))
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
        if not isinstance(r, dict): r={'parse':1,'playUrl':'','url':str(id)}
        r.setdefault('parse',1); r.setdefault('playUrl',''); r.setdefault('url',str(id))
        return r
    Spider.init=_yk_init; Spider.homeContent=_yk_home; Spider.homeVideoContent=_yk_home_video
    Spider.categoryContent=_yk_category; Spider.searchContent=_yk_search
    Spider.detailContent=_yk_detail; Spider.playerContent=_yk_player
except Exception:
    pass
