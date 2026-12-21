# -*- coding: utf-8 -*-
# 123AV v2 - 封面多路(2026-12-21): proxy单候选改链[icdn.123av.me->cdn.123av.me->icdn.123av.com->http](weserv对该图床400不用)
# 123AV - OK影视+ 首版最优(2026-12-20 HTTP抓取探测,无真浏览器)
# 结构: /cn SSR列表 card__title/card__img,12条/页,?page=N分页,
# 搜索 /cn/search?keyword=&page=,详情 /cn/v/<code>,
# 播放 episodes JSON 内嵌 embed 页 -> GET <embed origin>/stream?id=<hash>
# 返回 media.stream 真 m3u8(720p实测),playerContent 只解析不探活。
# 封面 icdn.123av.me 真JPEG,走 proxyUrl带siteKey(OK影视+路由)。
# 镜像实测(开发机): 123av.com 内容完整最坏1.47s;njav.tv/123av.me
# 同路径同导航但只回壳页无卡片(内容校验拒绝,防误判成功);
# njav.org 开发机代理连不上。四域名轮换,内容校验通过才锁定,
# 用户网络若镜像出内容会自动切过去。锁只护缓存不护网络,
# 类级共享Session,预取等空闲2秒串行,单域名(1.0,2.5)总封顶6秒
# 最多3域名,坏域名熔断60秒,长缓存30分钟+失败回退旧缓存。
# 已剔除未成年/乱伦/非自愿分类(女学生/乱伦/偷窥等)+标题过滤。
import html
import json
import re
import sys
import threading
import time
from urllib.parse import quote, urlparse, parse_qs

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    _PAGE_CACHE = {}
    _GOOD = ''
    _BAD = {}
    _SESSION = None
    _LOCK = threading.Lock()
    _PREFETCHED = False
    _LAST_USER = 0.0

    def getName(self):
        return '123AV'

    HOSTS = ('https://123av.com',
             'https://njav.tv',
             'https://123av.me',
             'https://njav.org')

    CLASSES = [
        ('new', '最新'), ('hot', '热门'), ('recent', '最近更新'),
        ('all?sort=today', '今日趋势'), ('all?sort=week', '本周趋势'),
        ('all?sort=month', '本月趋势'), ('censored', '有码'),
        ('uncensored', '无码'), ('uncensored-leaked', '无码流出'),
        ('genres/creampie', '中出'), ('genres/big-tits', '巨乳'),
        ('genres/married-womanhousewife', '人妻'),
        ('genres/amateur', '素人'), ('genres/e22f5b4c15', '口交'),
        ('genres/beautiful-girl', '美女'), ('genres/slender', '苗条'),
        ('genres/slut', '荡妇'), ('genres/threesome-foursome', '3P/4P'),
        ('genres/squirting', '潮吹'), ('genres/paizuri', '乳交'),
        ('genres/cowgirl', '骑乘'), ('genres/handjob', '手交'),
        ('genres/facial', '颜射'), ('genres/anal', '肛交'),
        ('genres/f0f0e4571c', '女同'), ('genres/7889ef8307', '角色扮演'),
        ('genres/ol', 'OL'), ('genres/uniform', '制服'),
        ('genres/massage-reflex', '按摩'), ('genres/big-ass', '美臀'),
        ('genres/deep-throat', '深喉'), ('genres/bukkake', '群射'),
        ('genres/pantyhosetights', '连裤袜'),
    ]

    BLOCK = ('萝莉', '幼女', '未成年', '女学生', '学生', '校园', '乱伦',
             '偷拍', '偷窥', '强奸', '迷奸', 'incest', 'schoolgirl',
             'school girl', 'teen', 'underage', 'voyeur', 'hidden cam',
             'stepmother', 'stepsister', 'step-mother', 'step-sister',
             'mother and son', '母子', '兄妹', '姐弟', '父女')

    def init(self, extend=''):
        self.hosts = list(self.HOSTS)
        self.host = self.hosts[0]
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
        self.UA = ('Mozilla/5.0 (Linux; Android 13; SM-S918B) '
                   'AppleWebKit/537.36 (KHTML, like Gecko) '
                   'Chrome/120.0.6099.230 Mobile Safari/537.36')
        self.headers = {
            'User-Agent': self.UA,
            'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Referer': self.host + '/',
        }
        self.REFERER = self.host + '/'
        try:
            import requests
            with type(self)._LOCK:
                if type(self)._SESSION is None:
                    type(self)._SESSION = requests.Session()
            self.session = type(self)._SESSION
        except Exception:
            self.session = None

    @staticmethod
    def _valid(text):
        return bool(text) and ('card__title' in text
                               or 'player(JSON.parse' in text
                               or 'class="empty"' in text)

    def _fetch(self, path, user=True):
        cls = type(self)
        if user:
            cls._LAST_USER = time.time()
        if self.session is None:
            return ''
        with cls._LOCK:
            hit = cls._PAGE_CACHE.get(path)
        if hit and time.time() - hit[0] < 1800:
            return hit[1]
        hosts = list(self.hosts)
        good = cls._GOOD
        if good in hosts:
            hosts.remove(good)
            hosts.insert(0, good)
        now = time.time()
        hosts.sort(key=lambda h: 1 if cls._BAD.get(h, 0) > now else 0)
        deadline = time.time() + (6 if user else 3.5)
        read_cap = 2.5 if user else 1.5
        for host in hosts[:3]:
            remain = deadline - time.time()
            if remain < 1.0:
                break
            try:
                r = self.session.get(
                    host + path,
                    headers=dict(self.headers, Referer=host + '/'),
                    timeout=(1.0, max(0.8, min(read_cap, remain - 0.5))),
                    verify=False)
                r.encoding = 'utf-8'
                if r.status_code == 200 and self._valid(r.text):
                    with cls._LOCK:
                        cls._GOOD = host
                        cls._BAD.pop(host, None)
                        cls._PAGE_CACHE[path] = (time.time(), r.text)
                    self.host = host
                    self.REFERER = host + '/'
                    return r.text
                with cls._LOCK:
                    cls._BAD[host] = time.time() + 60
                    if cls._GOOD == host:
                        cls._GOOD = ''
            except Exception:
                with cls._LOCK:
                    cls._BAD[host] = time.time() + 60
                    if cls._GOOD == host:
                        cls._GOOD = ''
                continue
        return hit[1] if hit else ''

    def _blocked(self, title):
        low = (title or '').lower()
        return any(w in low for w in self.BLOCK)

    def _pic(self, pic):
        pic = html.unescape((pic or '').strip())
        if not pic.startswith('http') or 'do=py' in pic:
            return pic
        try:
            return self.proxyUrl({'type': 'img', 'url': pic})
        except Exception:
            pass
        try:
            base = self.getProxyUrl() or ''
            key = getattr(self, 'siteKey', '') or ''
            if base:
                sep = '&' if '?' in base else '?'
                return (base + sep + 'siteKey=' + quote(key, safe='')
                        + '&type=img&url=' + quote(pic, safe=''))
        except Exception:
            pass
        return pic

    def _cards(self, page):
        items, seen = [], set()
        pat = re.compile(
            r'<a class="card__cover" href="(/cn/v/[^"]+)">\s*'
            r'<img class="card__img" src="([^"]+)"[^>]*>'
            r'(?:.*?<span class="card__dur">([^<]*)</span>)?'
            r'.*?<h3 class="card__title"><a class="card__link" '
            r'href="/cn/v/[^"]+">(.*?)</a></h3>',
            re.S)
        for href, pic, dur, title in pat.findall(page or ''):
            if href in seen:
                continue
            title = html.unescape(re.sub(r'<[^>]+>', '', title)).strip()
            if not title or self._blocked(title):
                continue
            seen.add(href)
            items.append({
                'vod_id': href,
                'vod_name': title[:100],
                'vod_pic': self._pic(pic),
                'vod_remarks': (dur or '').strip(),
            })
            if len(items) >= 24:
                break
        return items

    def _list(self, path, pg):
        items = self._cards(self._fetch(path))
        return {'page': pg, 'pagecount': pg + 1 if items else pg,
                'limit': len(items), 'total': len(items), 'list': items}

    @staticmethod
    def _pg(pg):
        try:
            return max(1, int(pg))
        except Exception:
            return 1

    def homeContent(self, filter=False):
        self._start_prefetch()
        return {'class': [{'type_id': c, 'type_name': n}
                           for c, n in self.CLASSES],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        items = self._cards(self._fetch('/cn/new'))
        self._start_prefetch()
        return {'list': items}

    def _cat_path(self, tid, pg):
        sep = '&' if '?' in tid else '?'
        path = '/cn/' + tid
        if pg > 1:
            path += sep + 'page=%d' % pg
        return path

    def _start_prefetch(self):
        cls = type(self)
        with cls._LOCK:
            if cls._PREFETCHED or self.session is None:
                return
            cls._PREFETCHED = True

        def run():
            fails = 0
            for tid, _name in self.CLASSES:
                if fails >= 3:
                    break
                path = self._cat_path(tid, 1)
                with cls._LOCK:
                    hit = cls._PAGE_CACHE.get(path)
                if hit and time.time() - hit[0] < 1800:
                    continue
                while time.time() - cls._LAST_USER < 2.0:
                    time.sleep(0.2)
                page = self._fetch(path, user=False)
                fails = fails + 1 if not page else 0
                time.sleep(0.15)

        try:
            threading.Thread(target=run, daemon=True).start()
        except Exception:
            pass

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = self._pg(pg)
        if isinstance(tid, int) and 0 <= tid < len(self.CLASSES):
            tid = self.CLASSES[tid][0]
        tid = str(tid or 'new')
        if tid.isdigit() and int(tid) < len(self.CLASSES) and \
                tid not in [c for c, _ in self.CLASSES]:
            tid = self.CLASSES[int(tid)][0]
        mp = {n: c for c, n in self.CLASSES}
        if tid in mp:
            tid = mp[tid]
        tid = tid.lstrip('/')
        if tid.startswith('cn/'):
            tid = tid[3:]
        return self._list(self._cat_path(tid, pg), pg)

    def searchContent(self, key, quick=False, pg=1):
        pg = self._pg(pg)
        if self._blocked(key):
            return {'page': pg, 'pagecount': pg, 'limit': 0,
                    'total': 0, 'list': []}
        path = '/cn/search?keyword=' + quote(str(key))
        if pg > 1:
            path += '&page=%d' % pg
        return self._list(path, pg)

    def detailContent(self, ids):
        href = ids[0] if isinstance(ids, (list, tuple)) else ids
        href = str(href or '')
        path = urlparse(href).path if href.startswith('http') else href
        if not path.startswith('/cn/'):
            path = '/cn/v/' + path.strip('/').split('/')[-1]
        page = self._fetch(path)
        plays = []
        m = re.search(r"player\(JSON\.parse\('(.*?)'\)", page or '', re.S)
        if m:
            try:
                raw = bytes(m.group(1), 'utf-8').decode('unicode_escape')
                for ep in json.loads(raw):
                    url = str(ep.get('url', '')).replace('\\/', '/')
                    if url.startswith('http'):
                        name = str(ep.get('name') or ep.get('number')
                                   or len(plays) + 1)
                        plays.append(('线路' + name, url))
            except Exception:
                pass
        tm = re.search(r'<title>([^<]+)</title>', page or '')
        title = html.unescape(tm.group(1)).strip() if tm else href
        title = re.sub(r'\s*[—-]\s*123AV\s*$', '', title).strip()
        if self._blocked(title):
            return {'list': []}
        pm = re.search(r"background-image:url\('([^']+)'\)", page or '')
        vod = {
            'vod_id': href,
            'vod_name': title[:120],
            'vod_pic': self._pic(pm.group(1) if pm else ''),
            'vod_play_from': '$$$'.join(l for l, _ in plays) or '123AV',
            'vod_play_url': '$$$'.join('播放$' + u for _, u in plays),
        }
        return {'list': [vod]}

    def playerContent(self, flag, id, vipFlags=None):
        url = re.sub(r'[\s\x00-\x1f]+', '', str(id or ''))
        url = url.replace('\\/', '/')
        header = json.dumps({'User-Agent': self.UA,
                             'Referer': self.host + '/'})
        if re.search(r'\.(?:m3u8|mp4)(?:$|[?#])', urlparse(url).path, re.I):
            return {'parse': 0, 'playUrl': '', 'url': url, 'header': header}
        # embed 页 -> /stream?id=<hash> 解析真 m3u8,只解析不探活
        try:
            u = urlparse(url)
            hm = re.search(r'/e/([A-Za-z0-9_]+)', u.path)
            if hm and self.session is not None:
                api = '%s://%s/stream?id=%s' % (u.scheme, u.netloc,
                                                 hm.group(1))
                poster = parse_qs(u.query).get('poster', [''])[0]
                if poster:
                    api += '&poster=' + quote(poster, safe='')
                r = self.session.get(api, headers={
                    'User-Agent': self.UA, 'Referer': url,
                    'Accept': 'application/json',
                }, timeout=(1.5, 4), verify=False)
                stream = r.json()['media']['stream']
                if stream.startswith('http'):
                    return {'parse': 0, 'playUrl': '', 'url': stream,
                            'header': json.dumps({
                                'User-Agent': self.UA,
                                'Referer': url})}
        except Exception:
            pass
        return {'parse': 1, 'playUrl': '', 'url': url, 'header': header}

    def _pic_candidates(self, url):
        # weserv抓icdn回400(源站拦),用同图镜像域名互换(实测同图同体积)
        out = [url]
        for alt in ('cdn.123av.me', 'icdn.123av.com'):
            if 'icdn.123av.me' in url:
                out.append(url.replace('icdn.123av.me', alt))
        if url.startswith('https://'):
            out.append('http://' + url[8:])
        return out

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
                                        'Accept': 'image/jpeg,image/png,image/*;q=0.8',
                                        'Referer': self.REFERER},
                               timeout=(1.2, 3.0), verify=False)
                except Exception:
                    continue
                c = r.content or b''
                if c[:3] == b'\xff\xd8\xff':
                    return [200, 'image/jpeg', c, {}]
                if c[:8] == b'\x89PNG\r\n\x1a\n':
                    return [200, 'image/png', c, {}]
                if c[:4] == b'GIF8':
                    return [200, 'image/gif', c, {}]
                if c[:4] == b'RIFF' and c[8:12] == b'WEBP':
                    return [200, 'image/webp', c, {}]
            return [404, 'text/plain', '', {}]
        except Exception:
            return [404, 'text/plain', '', {}]

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',
                              urlparse(str(url)).path, re.I))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass
