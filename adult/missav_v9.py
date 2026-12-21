# -*- coding: utf-8 -*-
# MissAV v9 - OK影视+ 干净重写(2026-12-20)
# v7问题: yk+v4+v6+v7四层补丁叠加;v4的RLock锁内发网络请求(封顶7s,连点排队);
# 每实例新建Session逐类握手;单域名超时(3,7)过宽;无预取;过期缓存不回退;
# 1pondo/10musume番号带下划线旧正则解析0条(实测25/27类)。
# v8: 锁只护缓存不护网络,类级共享Session,预取等空闲2s,镜像按实测最坏延迟
# 排序(world/media/surf/bar/click/mrst.one),单域名(1.0,2.2)总封顶6s最多3域名,
# 坏域名熔断60s,长缓存30min+回退旧缓存,
# v9封面审计(2026-12-21): weserv单网关单点,改proxyUrl带siteKey+proxy候选
# [images.weserv.nl, wsrv.nl(同服务第二域名实测同图), 原图床直连, http原图],
# 网关在用户网络不可达时自动换路;proxyUrl失败回退weserv直连。
# home零秒只出分类,详情只取packed uuid拼原CDN线路。
import base64
import html
import json
import re
import sys
import threading
import time
from urllib.parse import quote, unquote, urljoin, urlparse

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    _CACHE = {}
    _GOOD = ''
    _BAD = {}
    _SESSION = None
    _LOCK = threading.Lock()
    _PREFETCHED = False
    _LAST_USER = 0.0
    _BUSY = 0

    HOSTS = ('https://missav.world', 'https://missav.media', 'https://missav.surf', 'https://missav.bar', 'https://missav.click', 'https://missav.mrst.one')
    CLASSES = [('new', '最近更新'), ('release', '新作上市'), ('chinese-subtitle', '中文字幕'), ('uncensored-leak', '无码流出'), ('today-hot', '今日热门'), ('weekly-hot', '本週热门'), ('monthly-hot', '本月热门'), ('fc2', 'FC2'), ('siro', 'SIRO'), ('luxu', 'LUXU'), ('gana', 'GANA'), ('scute', 'S-CUTE'), ('ara', 'ARA'), ('heyzo', 'HEYZO'), ('tokyohot', '东京热'), ('1pondo', '一本道'), ('10musume', '10musume'), ('gachinco', 'Gachinco'), ('xxxav', 'XXX-AV'), ('marriedslash', '人妻斩'), ('naughty4610', '顽皮4610'), ('naughty0930', '顽皮0930'), ('madou', '麻豆传媒'), ('twav', 'TWAV'), ('furuke', 'Furuke'), ('klive', '韩国直播'), ('clive', '中国直播')]
    BLOCK = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生', '偷拍', '监控', '换脸', '强奸', '迷奸', '乱伦', 'AI去衣', '去衣', '私拍流出', '视频泄密')
    ANCHORS = ('MissAV',)
    NAME = 'MissAV'
    UA = 'Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.6099.230 Mobile Safari/537.36'

    def getName(self):
        return self.NAME

    def init(self, extend=''):
        self.hosts = list(self.HOSTS)
        self.host = self.hosts[0]
        self.headers = {'User-Agent': self.UA,
                        'Accept': 'text/html,*/*;q=0.8',
                        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8'}
        self.REFERER = self.host + '/'
        try:
            if isinstance(extend, dict):
                extend = extend.get('host', '')
            ext = str(extend or '').strip()
            if ext.startswith('{'):
                ext = json.loads(ext).get('host', '')
            if ext.startswith('http'):
                ext = ext.rstrip('/')
                self.hosts = [ext] + [h for h in self.hosts if h != ext]
                self.host = ext
        except Exception:
            pass
        try:
            import requests
            with type(self)._LOCK:
                if type(self)._SESSION is None:
                    type(self)._SESSION = requests.Session()
            self.session = type(self)._SESSION
        except Exception:
            self.session = None

    def _fetch(self, path, user=True, referer_path=None):
        cls = type(self)
        if user:
            with cls._LOCK:
                cls._BUSY += 1
                cls._LAST_USER = time.time()
            try:
                return self._fetch_inner(path, user, referer_path)
            finally:
                with cls._LOCK:
                    cls._BUSY = max(0, cls._BUSY - 1)
                    cls._LAST_USER = time.time()
        return self._fetch_inner(path, user, referer_path)

    def _fetch_inner(self, path, user=True, referer_path=None):
        cls = type(self)
        if self.session is None:
            return ''
        if path.startswith('http'):
            p = urlparse(path)
            path = (p.path or '/') + (('?' + p.query) if p.query else '')
        path = '/' + path.lstrip('/')
        with cls._LOCK:
            hit = cls._CACHE.get(path)
        if hit and time.time() - hit[0] < 1800:
            return hit[1]
        hosts = list(self.hosts)
        if cls._GOOD in hosts:
            hosts.remove(cls._GOOD)
            hosts.insert(0, cls._GOOD)
        now = time.time()
        hosts.sort(key=lambda h: 1 if cls._BAD.get(h, 0) > now else 0)
        deadline = time.time() + (6 if user else 3.5)
        read_cap = 2.2 if user else 1.5
        for host in hosts[:3]:
            remain = deadline - time.time()
            if remain < 1.0:
                break
            try:
                r = self.session.get(
                    host + path,
                    headers=dict(self.headers,
                                 Referer=host + (referer_path or '/'),
                                 Origin=host),
                    timeout=(1.0, max(0.8, min(read_cap, remain - 0.5))),
                    verify=False)
                r.encoding = 'utf-8'
                text = r.text or ''
                low = text[:4000].lower()
                if r.status_code == 200 and len(text) > 500 \
                        and any(a in text for a in self.ANCHORS) \
                        and 'just a moment' not in low \
                        and 'cf-challenge' not in low \
                        and 'checkpoint' not in low:
                    with cls._LOCK:
                        cls._GOOD = host
                        cls._BAD.pop(host, None)
                        cls._CACHE[path] = (time.time(), text)
                    self.host = host
                    self.REFERER = host + '/'
                    return text
                with cls._LOCK:
                    cls._BAD[host] = time.time() + 60
                    if cls._GOOD == host:
                        cls._GOOD = ''
            except Exception:
                with cls._LOCK:
                    cls._BAD[host] = time.time() + 60
                    if cls._GOOD == host:
                        cls._GOOD = ''
        return hit[1] if hit else ''

    def _blocked(self, title):
        low = (title or '').lower()
        return any(w.lower() in low for w in self.BLOCK)

    @staticmethod
    def _clean(text):
        t = re.sub(r'<[^>]+>', '', text or '')
        return re.sub(r'\s+', ' ',
                      html.unescape(html.unescape(t))).strip()

    @staticmethod
    def _pg(pg):
        try:
            return max(1, int(pg))
        except Exception:
            return 1

    def _weserv(self, pic, gw='images.weserv.nl'):
        pic = html.unescape((pic or '').strip())
        if pic.startswith('//'):
            pic = 'https:' + pic
        if not pic.startswith('http') or 'weserv.nl' in pic \
                or 'wsrv.nl' in pic:
            return pic
        host_path = pic.split('://', 1)[1].split('?', 1)[0]
        return 'https://' + gw + '/?url=ssl:' + host_path + '&w=480'

    def homeContent(self, filter=False):
        self._start_prefetch()
        return {'class': [{'type_id': c, 'type_name': n}
                           for c, n in self.CLASSES],
                'filters': {}, 'list': []}

    def _start_prefetch(self):
        cls = type(self)
        with cls._LOCK:
            if cls._PREFETCHED or self.session is None:
                return
            cls._PREFETCHED = True
            if not cls._LAST_USER:
                cls._LAST_USER = time.time()

        def run():
            fails = 0
            for tid, _name in self.CLASSES:
                if fails >= 3:
                    break
                path = self._cat_path(tid, 1)
                with cls._LOCK:
                    hit = cls._CACHE.get(path)
                if hit and time.time() - hit[0] < 1800:
                    continue
                while cls._BUSY > 0 or time.time() - cls._LAST_USER < 2.0:
                    time.sleep(0.2)
                text = self._fetch(path, user=False)
                fails = fails + 1 if not text else 0
                time.sleep(0.15)

        try:
            threading.Thread(target=run, daemon=True).start()
        except Exception:
            pass

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = self._pg(pg)
        tid = str(tid or self.CLASSES[0][0])
        mp = {n: c for c, n in self.CLASSES}
        tid = mp.get(tid, tid)
        page = self._fetch(self._cat_path(tid, pg))
        items = self._parse_list(page)
        pagecount = self._pagecount(page, tid, pg, items)
        return {'page': pg, 'pagecount': pagecount, 'limit': 24,
                'total': pagecount * (len(items) or 20), 'list': items}

    def _pagecount(self, page, tid, pg, items):
        return pg + 1 if items else pg

    def searchContent(self, key, quick=False, pg=1):
        pg = self._pg(pg)
        if self._blocked(str(key)):
            return {'page': pg, 'pagecount': pg, 'limit': 0,
                    'total': 0, 'list': []}
        items = self._parse_list(self._fetch(
            self._search_path(str(key), pg)))
        return {'page': pg, 'pagecount': pg + 1 if items else pg,
                'limit': 24, 'total': len(items), 'list': items}

    def playerContent(self, flag, id, vipFlags=None):
        url = re.sub(r'[\s\x00-\x1f]+', '', str(id or '')) \
            .replace('\\r', '').replace('\\n', '').replace('\\/', '/')
        return {'parse': 0, 'playUrl': '', 'url': url,
                'header': json.dumps({'User-Agent': self.UA,
                                      'Referer': self.host + '/'})}

    def proxy(self, param):
        try:
            if isinstance(param, str):
                param = json.loads(param)
            param = param or {}
            url = param.get('url', '')
            if param.get('type') != 'img' or not url:
                return [404, 'text/plain', '', {}]
            import requests
            getter = self.session.get if self.session else requests.get
            for cand in self._pic_candidates(url):
                try:
                    r = getter(cand, headers={'User-Agent': self.UA,
                                              'Referer': self.REFERER,
                                              'Accept': 'image/*,*/*;q=0.8'},
                               timeout=(2, 5), verify=False)
                    c = r.content or b''
                    if c[:3] == b'\xff\xd8\xff':
                        return [200, 'image/jpeg', c, {}]
                    if c[:8] == b'\x89PNG\r\n\x1a\n':
                        return [200, 'image/png', c, {}]
                    if c[:4] == b'GIF8':
                        return [200, 'image/gif', c, {}]
                    if c[:4] == b'RIFF' and c[8:12] == b'WEBP':
                        return [200, 'image/webp', c, {}]
                except Exception:
                    continue
            return [404, 'text/plain', '', {}]
        except Exception:
            return [404, 'text/plain', '', {}]

    def _pic_candidates(self, url):
        cands = [self._weserv(url), self._weserv(url, 'wsrv.nl'), url]
        if url.startswith('https://'):
            cands.append('http://' + url[8:])
        return cands

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',
                              urlparse(str(url)).path, re.I))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass


    def _cat_path(self, tid, pg):
        return '/cn/%s?page=%d' % (tid, pg)

    def _search_path(self, key, pg):
        return '/cn/search/%s?page=%d' % (quote(key), pg)

    def _pagecount(self, page, tid, pg, items):
        pages = [int(x) for x in re.findall(r'[?&]page=(\d+)', page)]
        return max(pages) if pages else pg

    def _pic(self, pic):
        pic = html.unescape((pic or '').strip())
        if pic.startswith('//'):
            pic = 'https:' + pic
        if not pic.startswith('http'):
            return pic
        try:
            return self.proxyUrl({'type': 'img', 'url': pic})
        except Exception:
            pass
        try:
            base = self.getProxyUrl() or ''
            key = getattr(self, 'siteKey', '') or ''
            if base and key:
                sep = '&' if '?' in base else '?'
                return (base + sep + 'siteKey=' + quote(key, safe='')
                        + '&type=img&url=' + quote(pic, safe=''))
        except Exception:
            pass
        return self._weserv(pic)

    def _parse_list(self, page_html):
        items, seen = [], set()
        pat = re.compile(
            r'data-src="(https://[^"]+/([a-z0-9][a-z0-9\-_]*)/cover[^"]*)"'
            r'[^>]*alt="([^"]*)"', re.S)
        for m in pat.finditer(page_html or ''):
            pic, code = m.group(1), m.group(2)
            title = html.unescape(m.group(3)).strip() or code
            if code in seen or code in ('new', 'release', 'search'):
                continue
            seen.add(code)
            if self._blocked(title):
                continue
            body = page_html[m.start():m.start() + 2000]
            dur = re.search(r'(\d+:\d{2}(?::\d{2})?)', body)
            items.append({'vod_id': code,
                          'vod_name': (code.upper() + ' ' + title)[:80],
                          'vod_pic': self._pic(pic),
                          'vod_remarks': dur.group(1) if dur else ''})
            if len(items) >= 24:
                break
        return items

    def homeVideoContent(self):
        items = self._parse_list(self._fetch('/cn/new'))
        self._start_prefetch()
        return {'list': items}

    def _play_url(self, page_html):
        pm = re.search(r"'((?:[^'|]+\|){5,}[^']*)'\.split\('\|'\)",
                       page_html)
        if pm:
            parts = pm.group(1).split('|')
            if len(parts) >= 6 and all(
                    re.fullmatch(r'[0-9a-f]+', p) for p in parts[1:6]):
                uuid = '-'.join(reversed(parts[1:6]))
                domain = parts[7] + '.' + parts[6] if len(parts) > 7 else ''
                if domain and '.' in domain:
                    return 'https://%s/%s/playlist.m3u8' % (domain, uuid)
                return 'https://surrit.mrstcdn.store/%s/playlist.m3u8' % uuid
        m2 = re.search(r'https://[a-z0-9.\-]*surrit[a-z0-9.\-]*/'
                       r'([0-9a-f\-]{36})/playlist\.m3u8', page_html)
        return m2.group(0) if m2 else ''

    def detailContent(self, ids):
        code = str(ids[0] if isinstance(ids, (list, tuple)) else ids).strip()
        page = self._fetch('/cn/%s' % code)
        if not page:
            return {'list': []}
        play = self._play_url(page)
        tm = re.search(r'<h1[^>]*>(.*?)</h1>', page, re.S)
        title = self._clean(tm.group(1)) if tm else code
        if self._blocked(title):
            return {'list': []}
        pic = re.search(r'(https://[^"]+/%s/cover[^"]*)' % re.escape(code),
                        page)
        return {'list': [{'vod_id': code, 'vod_name': title[:100],
                          'vod_pic': self._pic(pic.group(1)) if pic else '',
                          'vod_play_from': 'MissAV',
                          'vod_play_url': '播放$' + play if play else ''}]}

    def playerContent(self, flag, id, vipFlags=None):
        url = str(id or '')
        if not re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',
                         urlparse(url).path, re.I):
            url = self._play_url(self._fetch('/cn/%s' % url.strip('/')))
        url = re.sub(r'[\s\x00-\x1f]+', '', url) \
            .replace('\\r', '').replace('\\n', '').replace('\\/', '/')
        return {'parse': 0, 'playUrl': '', 'url': url,
                'header': json.dumps({'User-Agent': self.UA,
                                      'Referer': self.host + '/'})}
