# -*- coding: utf-8 -*-
# X视频 v8 - OK影视+ 干净重写(2026-12-20)
# v7问题: yk+v4+v6+v7四层补丁叠加;核心_fetch_one每请求新建Session绕开v4包装,
# 胜出域名只存实例,壳每分类新建实例时逐类重新试首选镜像+逐类握手
# (模拟首选变慢4s:每分类都等4.7-5.1s,2请求/类);v4锁内发请求;无预取。
# v8: 锁只护缓存不护网络,类级共享Session+类级锁定域名,预取等空闲2s,
# 镜像按实测最坏延迟排序(india/xv-ru/ar,主站垫底),单域名(1.0,2.2)总封顶6s
# 最多3域名,坏域名熔断60s,长缓存30min+回退旧缓存,封面thumbs-gcore镜像
# 图床直连,home零秒只出分类,详情只取setVideo*原线路。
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

    HOSTS = ('https://www.xvideos-india.com', 'https://www.xv-ru.com', 'https://www.xvideos-ar.com', 'https://www.xvideos.com')
    CLASSES = [('new', '最新'), ('best', '最佳'), ('Asian_Woman-32', '亚洲'), ('Amateur-65', '素人'), ('Milf-19', '熟女'), ('Big_Tits-23', '巨乳'), ('Lesbian-26', '女同'), ('Anal-12', '肛交'), ('Blowjob-15', '口交'), ('Creampie-40', '中出'), ('Cumshot-18', '颜射'), ('Latina-16', '拉丁'), ('Black_Woman-30', '黑人'), ('Indian-89', '印度'), ('Arab-159', '阿拉伯'), ('ASMR-229', 'ASMR'), ('AI-239', 'AI'), ('Mature-38', '成熟'), ('Stockings-28', '丝袜'), ('Lingerie-83', '内衣')]
    BLOCK = ('萝莉', '幼女', '未成年', 'teen', 'schoolgirl', '偷拍', '强奸', '迷奸', 'incest', 'школьниц', 'старшеклассниц', 'несовершеннолетн', 'подрост', 'малолет', 'изнасилов', 'инцест', 'кровосмеш', 'скрытая камера', 'подглядыван')
    ANCHORS = ('thumb-block', 'setVideoUrl', 'setVideoHLS')
    NAME = 'X视频'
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

    def _weserv(self, pic):
        pic = html.unescape((pic or '').strip())
        if pic.startswith('//'):
            pic = 'https:' + pic
        if not pic.startswith('http') or 'images.weserv.nl' in pic:
            return pic
        host_path = pic.split('://', 1)[1].split('?', 1)[0]
        return 'https://images.weserv.nl/?url=ssl:' + host_path + '&w=480'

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
        return [url, self._weserv(url)]

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',
                              urlparse(str(url)).path, re.I))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass


    def _cat_path(self, tid, pg):
        if tid == 'new':
            return '/new/%d' % (pg - 1) if pg > 1 else '/'
        if tid == 'best':
            return '/best'
        return '/c/%s/%d' % (tid, pg - 1) if pg > 1 else '/c/%s' % tid

    def _search_path(self, key, pg):
        return '/?k=%s&p=%d' % (quote(key), pg - 1)

    def _pic(self, pic):
        pic = html.unescape((pic or '').strip())
        if pic.startswith('//'):
            pic = 'https:' + pic
        return pic.replace('thumb-cdn77.xvideos-cdn.com',
                           'thumbs-gcore.xvideos-cdn.com')

    def _pic_candidates(self, url):
        cands = [self._pic(url)]
        if 'thumbs-gcore' in cands[0]:
            cands.append(cands[0].replace('thumbs-gcore.xvideos-cdn.com',
                                          'thumb-cdn77.xvideos-cdn.com'))
        return cands

    def _parse_list(self, page_html):
        items, seen = [], set()
        pat = re.compile(
            r'<div id="video_([a-z0-9]+)"[^>]*class="frame-block '
            r'thumb-block[^"]*"[^>]*>(.*?)<p class="title">'
            r'<a href="(/video\.[^"]+)"[^>]*>(.*?)</a>', re.S)
        for eid, body, href, title in pat.findall(page_html or ''):
            if eid in seen:
                continue
            title = self._clean(title)
            if not title or self._blocked(title):
                continue
            m = re.search(r'data-src="(https://[^"]+\.jpg)"', body)
            pic = m.group(1).replace('THUMBNUM', '5') if m else ''
            m = re.search(r'video-hd-mark">([^<]+)<', body)
            seen.add(eid)
            items.append({'vod_id': href, 'vod_name': title[:80],
                          'vod_pic': self._pic(pic),
                          'vod_remarks': m.group(1).strip() if m else ''})
            if len(items) >= 24:
                break
        if items:
            return items
        pat2 = re.compile(
            r'<a class="thumb-link" href="(/video\.([a-z0-9]+)/[^"]+)"'
            r'[^>]*>(.*?)</a><div class="thumb-overlay">(.*?)</div>', re.S)
        for href, eid, body, overlay in pat2.findall(page_html or ''):
            if eid in seen:
                continue
            am = re.search(r'<img[^>]*alt="([^"]*)"', body, re.S)
            title = html.unescape(am.group(1)).strip() if am else eid
            if not title or self._blocked(title):
                continue
            m = re.search(r'data-src="(https://[^"]+\.jpg)"', body)
            pic = m.group(1) if m else ''
            m = re.search(r'video-hd-mark">([^<]+)<', overlay)
            seen.add(eid)
            items.append({'vod_id': href, 'vod_name': title[:80],
                          'vod_pic': self._pic(pic),
                          'vod_remarks': m.group(1).strip() if m else ''})
            if len(items) >= 24:
                break
        return items

    def homeVideoContent(self):
        items = self._parse_list(self._fetch('/'))
        self._start_prefetch()
        return {'list': items}

    def detailContent(self, ids):
        href = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        page = self._fetch(href)
        if not page:
            return {'list': []}
        plays = []
        for nm, label in (('setVideoHLS', 'HLS'),
                          ('setVideoUrlHigh', '高清'),
                          ('setVideoUrlLow', '标清')):
            m = re.search(nm + r"\('([^']+)'\)", page)
            if m and m.group(1).startswith('http'):
                plays.append((label, m.group(1)))
        tm = re.search(r'<title>([^<]+)</title>', page)
        title = html.unescape(tm.group(1)) \
            .replace(' - XVIDEOS.COM', '').strip() if tm else href
        if self._blocked(title):
            return {'list': []}
        m = re.search(r'<meta property="og:image" content="([^"]+)"', page)
        return {'list': [{'vod_id': href, 'vod_name': title[:100],
                          'vod_pic': self._pic(m.group(1)) if m else '',
                          'vod_play_from': '$$$'.join(
                              l for l, _ in plays) or 'X视频',
                          'vod_play_url': '$$$'.join(
                              '播放$' + u for _, u in plays)}]}
