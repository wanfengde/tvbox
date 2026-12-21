# -*- coding: utf-8 -*-
# xHamster v2 - 封面多路(2026-12-21): proxy单候选改链[https原图->http原图](weserv对xhcdn回400、无镜像图床实测)
# xHamster - OK影视+ (2026-12-20)
# 入口 xhaccess.com;真镜像(同构/同路径实测):xhamster19.com/xhamster.desi/
# xhamster1.desi/xhaccess.com/xhamster.com,按实测最坏延迟排序轮换。
# xhopen.com仅落地页无内容,17/18跳回主站假镜像,15停放,均不用。
# 列表:window.initials JSON内videoThumbProps(title/pageURL/thumbURL);
# 分类/categories/<slug>[/pg],最佳/best,最新/newest,搜索/search/<q>[/pg]。
# 详情只取preload的video-*.xhcdn.com原视频HLS(广告VAST分离不取,
# 不扫全页mp4防预告片trailer冒充)。封面ic-vt-nss.xhcdn.com走
# proxyUrl带siteKey,proxy(param)验魔数。锁只护缓存,共享Session,
# 预取等空闲,单域名(1.2,3.0)总封顶6s最多3域名,熔断60s,长缓存回退。
import html
import json
import re
import sys
import threading
import time
from urllib.parse import quote, urlparse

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
        return 'xHamster'

    HOSTS = ('https://xhamster19.com',
             'https://xhamster.desi',
             'https://xhamster1.desi',
             'https://xhaccess.com',
             'https://xhamster.com')

    CLASSES = [
        ('best', '最佳'), ('newest', '最新'), ('asian', '亚洲'),
        ('jav', '日本'), ('amateur', '素人'), ('milf', '熟女'),
        ('mature', '成熟'), ('lesbian', '女同'), ('anal', '肛交'),
        ('blowjob', '口交'), ('creampie', '中出'), ('big-tits', '巨乳'),
        ('latina', '拉丁'), ('black', '黑人'), ('indian', '印度'),
        ('arab', '阿拉伯'), ('pov', '第一视角'), ('hardcore', '硬核'),
        ('homemade', '自拍'), ('uncensored', '无码'),
        ('blonde', '金发'), ('brunette', '棕发'),
    ]

    BLOCK = ('萝莉', '幼女', '未成年', 'teen', 'schoolgirl', 'school girl',
             '偷拍', '强奸', '迷奸', 'incest', '乱伦', 'step', '学生',
             '校园', 'underage', 'hidden cam', '18-year', '18 year',
             '18yo', '18 years', 'young girl', 'little girl', 'rape',
             'forced', 'non-consensual', 'sleeping', 'drunk girl',
             'школьниц', 'подрост', 'малолет', 'изнасилов', 'инцест')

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
            'Accept-Language': 'en-US,en;q=0.9,zh-CN;q=0.8',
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
        read_cap = 3.0 if user else 1.8
        for host in hosts[:3]:
            remain = deadline - time.time()
            if remain < 1.2:
                break
            try:
                r = self.session.get(
                    host + path,
                    headers=dict(self.headers, Referer=host + '/'),
                    timeout=(1.2, max(0.8, min(read_cap, remain - 0.5))),
                    verify=False)
                r.encoding = 'utf-8'
                if r.status_code == 200 and (
                        'videoThumbProps' in r.text
                        or 'xplayerSettings' in r.text):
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

    @staticmethod
    def _initials(page):
        i = (page or '').find('window.initials=')
        if i < 0:
            return None
        try:
            return json.JSONDecoder().raw_decode(
                page[page.find('{', i):])[0]
        except Exception:
            return None

    def _thumbs(self, obj):
        if isinstance(obj, dict):
            v = obj.get('videoThumbProps')
            if isinstance(v, list) and v:
                return v
            for val in obj.values():
                got = self._thumbs(val)
                if got:
                    return got
        elif isinstance(obj, list):
            for val in obj:
                got = self._thumbs(val)
                if got:
                    return got
        return []

    def _cards(self, page):
        items, seen = [], set()
        for it in self._thumbs(self._initials(page)):
            if not isinstance(it, dict):
                continue
            title = html.unescape(str(it.get('title') or '')).strip()
            url = str(it.get('pageURL') or '')
            path = urlparse(url).path if url.startswith('http') else url
            if not title or not path.startswith('/videos/'):
                continue
            if path in seen or self._blocked(title):
                continue
            seen.add(path)
            dur = it.get('duration')
            remark = ''
            if isinstance(dur, (int, float)) and dur > 0:
                remark = '%d:%02d' % (int(dur) // 60, int(dur) % 60)
            items.append({
                'vod_id': path,
                'vod_name': title[:80],
                'vod_pic': self._pic(it.get('thumbURL')
                                     or it.get('imageURL') or ''),
                'vod_remarks': remark,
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

    def _cat_path(self, tid, pg):
        if tid in ('best', 'newest'):
            path = '/' + tid
        else:
            path = '/categories/' + quote(tid)
        if pg > 1:
            path += '/%d' % pg
        return path

    def homeContent(self, filter=False):
        self._start_prefetch()
        return {'class': [{'type_id': c, 'type_name': n}
                           for c, n in self.CLASSES],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        items = self._cards(self._fetch('/best'))
        self._start_prefetch()
        return {'list': items}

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
                time.sleep(0.3)

        try:
            threading.Thread(target=run, daemon=True).start()
        except Exception:
            pass

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = self._pg(pg)
        if isinstance(tid, int) and 0 <= tid < len(self.CLASSES):
            tid = self.CLASSES[tid][0]
        tid = str(tid or 'best')
        if tid.isdigit() and int(tid) < len(self.CLASSES) and \
                tid not in [c for c, _ in self.CLASSES]:
            tid = self.CLASSES[int(tid)][0]
        mp = {n: c for c, n in self.CLASSES}
        if tid in mp:
            tid = mp[tid]
        return self._list(self._cat_path(tid, pg), pg)

    def searchContent(self, key, quick=False, pg=1):
        pg = self._pg(pg)
        if self._blocked(key):
            return {'page': pg, 'pagecount': pg, 'limit': 0,
                    'total': 0, 'list': []}
        q = quote(str(key).strip().replace(' ', '+'), safe='+')
        path = '/search/' + q
        if pg > 1:
            path += '/%d' % pg
        return self._list(path, pg)

    def detailContent(self, ids):
        href = ids[0] if isinstance(ids, (list, tuple)) else ids
        href = str(href or '')
        path = urlparse(href).path if href.startswith('http') else href
        page = self._fetch(path)
        plays = []
        m = re.search(r'rel="preload" href="(https://video-[^"]+\.m3u8)"',
                      page)
        if m:
            plays.append(('HLS', html.unescape(m.group(1))))
        obj = self._initials(page) or {}
        title = ''
        pic = ''
        try:
            title = obj.get('videoHeading', {}).get('title', '')
            pic = obj.get('xplayerSettings', {}).get(
                'videoInfo', {}).get('thumbUrl', '')
        except Exception:
            pass
        if not title:
            tm = re.search(r'<title>([^<]+)</title>', page)
            title = html.unescape(tm.group(1)).strip() if tm else href
            title = re.sub(r'\s*[-|].*xHamster.*$', '', title,
                           flags=re.I).strip()
        if self._blocked(title):
            return {'list': []}
        vod = {
            'vod_id': href,
            'vod_name': title[:100],
            'vod_pic': self._pic(pic),
            'vod_play_from': '$$$'.join(l for l, _ in plays) or 'xHamster',
            'vod_play_url': '$$$'.join('播放$' + u for _, u in plays),
        }
        return {'list': [vod]}

    def playerContent(self, flag, id, vipFlags=None):
        url = re.sub(r'[\s\x00-\x1f]+', '', str(id or ''))
        url = url.replace('\r', '').replace('\n', '').replace('\\/', '/')
        return {'parse': 0, 'playUrl': '', 'url': url,
                'header': json.dumps({
                    'User-Agent': self.UA,
                    'Referer': self.host + '/',
                })}

    def _pic_candidates(self, url):
        # weserv抓xhcdn回400、无同图镜像域名(实测),http作第二路
        out = [url]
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
                                        'Accept': 'image/webp,image/jpeg,image/png,*/*;q=0.8',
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
