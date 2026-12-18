# -*- coding: utf-8 -*-
# MissAV - OK影视/TVBox Python 爬虫源
# 站点 https://missav.world/cn（missav.ws/ai 被 Cloudflare 403，此镜像可达）
# 分类 /cn/<cat>?page=<pg>  详情 /cn/<code>（packed 脚本含 uuid，拼 surrit CDN playlist.m3u8）
# 搜索 /cn/search/<wd>?page=<pg>
# 换域名不用改代码：配置 ext 填新域名，如 "ext": "https://新域名"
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
        return 'MissAV'

    def init(self, extend=''):
        self.hosts = ['https://missav.world', 'https://missav.bar', 'https://missav.fans', 'https://missav.media', 'https://missav.click', 'https://missav.surf']
        self.host = self.hosts[0]
        self._good_host = ''
        try:
            ext = (extend or '').strip()
            if ext.startswith('{'):
                ext = json.loads(ext).get('host', '')
            if ext.startswith('http'):
                self.host = ext.rstrip('/')
                self.hosts = [self.host] + [h for h in self.hosts if h != self.host]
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
            ('new', '最近更新'), ('release', '新作上市'),
            ('chinese-subtitle', '中文字幕'), ('uncensored-leak', '无码流出'),
            ('today-hot', '今日热门'), ('weekly-hot', '本週热门'),
            ('monthly-hot', '本月热门'), ('fc2', 'FC2'),
            ('siro', 'SIRO'), ('luxu', 'LUXU'), ('gana', 'GANA'),
            ('scute', 'S-CUTE'), ('ara', 'ARA'), ('heyzo', 'HEYZO'),
            ('tokyohot', '东京热'), ('1pondo', '一本道'),
            ('10musume', '10musume'), ('gachinco', 'Gachinco'),
            ('xxxav', 'XXX-AV'), ('marriedslash', '人妻斩'),
            ('naughty4610', '顽皮4610'), ('naughty0930', '顽皮0930'),
            ('madou', '麻豆传媒'), ('twav', 'TWAV'), ('furuke', 'Furuke'),
            ('klive', '韩国直播'), ('clive', '中国直播'),
        ]

    def _fetch(self, url):
        # 国内可达版: 多域名顺序尝试(锁定胜出在前)、单域名短超时、总时长封顶、锚点校验防落地页
        if str(url).startswith('http'):
            _p = urlparse(url); path = _p.path or '/'
            if _p.query: path += '?' + _p.query
        else:
            path = '/' + str(url).lstrip('/')
        cached = type(self)._PAGE_CACHE.get(path)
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
                session = self._get_session() if hasattr(self, '_get_session') else self.session
                if session is None:
                    break
                headers = dict(self.headers, Referer=host + '/')
                if 'Origin' in headers: headers['Origin'] = host
                
                rsp = session.get(host + path, headers=headers, timeout=(2, 4),
                                  verify=False, proxies=session.proxies or None)
                rsp.encoding = 'utf-8'
                text = rsp.text or ''
                if rsp.status_code == 200 and len(text) > 500 and ('MissAV' in text and '/cn/' in text):
                    self._good_host = host; type(self)._GOOD_HOST = host; self.host = host
                    self.headers['Referer'] = host + '/'
                    if 'Origin' in self.headers: self.headers['Origin'] = host
                    type(self)._PAGE_CACHE[path] = (time.time(), text)
                    return text
            except Exception:
                continue
        return ''

    def _blocked(self, title):
        return any(w in (title or '') for w in self.block_words)

    def _cards(self, page_html):
        items = []
        seen = set()
        pat = re.compile(
            r'href="(?:https?://[^"/]+)?/cn/([a-z0-9][a-z0-9\-]*)" alt="\1"\s*>'
            r'\s*<video')
        for m in pat.finditer(page_html):
            code = m.group(1)
            body = page_html[m.start():m.start() + 2500]
            if code in seen or code in ('new', 'release', 'search'):
                continue
            seen.add(code)
            pic = re.search(r'data-src="(https://[^"]+cover[^"]*)"', body)
            alt = re.search(r'<img[^>]*alt="([^"]*)"', body, re.S)
            dur = re.search(r'(\d+:\d{2}(?::\d{2})?)', body)
            title = html.unescape(alt.group(1)).strip() if alt else code
            if self._blocked(title):
                continue
            items.append({
                'vod_id': code,
                'vod_name': (code.upper() + ' ' + title)[:80],
                'vod_pic': pic.group(1) if pic else '',
                'vod_remarks': dur.group(1) if dur else '',
            })
        return items

    def _pagecount(self, page_html, pg):
        pages = [int(x) for x in re.findall(r'[?&]page=(\d+)', page_html)]
        return max(pages) if pages else pg

    def homeContent(self, filter):
        return {'class': [{'type_id': c, 'type_name': n}
                           for c, n in self.classes],
                'filters': {}}

    def homeVideoContent(self):
        items = self._cards(self._fetch(self.host + '/cn/new'))
        return {'list': items}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        url = '%s/cn/%s?page=%d' % (self.host, tid, pg)
        page_html = self._fetch(url)
        items = self._cards(page_html)
        return {'page': pg, 'pagecount': self._pagecount(page_html, pg),
                'limit': len(items), 'total': len(items), 'list': items}

    def searchContent(self, key, quick, pg=1):
        pg = int(pg or 1)
        url = '%s/cn/search/%s?page=%d' % (self.host, quote(key), pg)
        page_html = self._fetch(url)
        items = self._cards(page_html)
        return {'page': pg, 'pagecount': self._pagecount(page_html, pg),
                'limit': len(items), 'total': len(items), 'list': items}

    def _play_url(self, page_html):
        m = re.search(r"'((?:[0-9a-f]+\|){4}[0-9a-f]+)\|", page_html)
        uuid = None
        pm = re.search(r"'((?:[^'|]+\|){5,}[^']*)'\.split\('\|'\)", page_html)
        if pm:
            if True:
                parts = pm.group(1).split('|')
                # words: m3u8|u5|u4|u3|u2|u1|domain|surrit|https|...
                if len(parts) >= 6 and all(
                        re.fullmatch(r'[0-9a-f]+', p) for p in parts[1:6]):
                    uuid = '-'.join(reversed(parts[1:6]))
                    domain = parts[7] + '.' + parts[6] if len(parts) > 7 else ''
                    if domain and '.' in domain:
                        return 'https://%s/%s/playlist.m3u8' % (domain, uuid)
        m2 = re.search(r'https://[a-z0-9.\-]*surrit[a-z0-9.\-]*/'
                       r'([0-9a-f\-]{36})/playlist\.m3u8', page_html)
        if m2:
            return m2.group(0)
        if uuid:
            return 'https://surrit.mrstcdn.store/%s/playlist.m3u8' % uuid
        return ''

    def detailContent(self, ids):
        code = ids[0] if isinstance(ids, (list, tuple)) else ids
        page_html = self._fetch('%s/cn/%s' % (self.host, code))
        play = self._play_url(page_html)
        title_m = re.search(r'<h1[^>]*>(.*?)</h1>', page_html, re.S)
        title = re.sub(r'<[^>]+>', '', title_m.group(1)).strip() \
            if title_m else code
        pic = re.search(r'(https://[^"]+/%s/cover-n\.jpg)' % re.escape(code),
                        page_html)
        vod = {
            'vod_id': code,
            'vod_name': html.unescape(title)[:100],
            'vod_pic': pic.group(1) if pic else '',
            'vod_play_from': 'MissAV',
            'vod_play_url': '播放$' + play if play else '',
        }
        return {'list': [vod]}

    def _is_media(self, url):
        return urlparse(url).scheme in ('http', 'https') and bool(
            re.search(r'\.(?:m3u8|mp4)(?:$|[?#])', urlparse(url).path, re.I))

    def _probe_media(self, url):
        if not self._is_media(url) or self.session is None:
            return ''
        try:
            r = self.session.get(
                url, headers=dict(self.headers, Range='bytes=0-4095'),
                timeout=(2, 5), verify=False, stream=True,
                proxies=self.session.proxies or None)
            data = next(r.iter_content(4096), b'')
            if not r.ok:
                return ''
            if '.m3u8' in urlparse(r.url).path:
                return r.url if b'#EXTM3U' in data else ''
            ctype = r.headers.get('Content-Type', '').lower()
            return r.url if 'video/' in ctype or b'ftyp' in data[4:12] else ''
        except Exception:
            return ''

    def playerContent(self, flag, id, vipFlags):
        url = id
        if not self._is_media(url):
            page_html = self._fetch('%s/cn/%s' % (self.host, id))
            url = self._play_url(page_html)
        # 不探活：CDN 探活超时白等数秒，m3u8 直给 parse:0+请求头
        url = re.sub(r'[\s\x00-\x1f]+', '', str(url or '')).replace('\\r', '').replace('\\n', '').replace('\\/', '/')
        return {'parse': 0, 'playUrl': '', 'url': url,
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
