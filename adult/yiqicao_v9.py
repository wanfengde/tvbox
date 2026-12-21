# -*- coding: utf-8 -*-
# 一起草 v9补丁 - 封面多路(2026-12-21): weserv单网关直连改proxyUrl链[weserv->wsrv.nl->原图],改版路径修复沿用
# 一起草 v9 - 站方改版适配(2026-12-21 巡检发现全分类404)
# v8失效: 站方路径全改 /cat/{id}.html->/t/{id}/(分页/t/{id}-{pg}/),
# 详情 /av/{id}-1-1.html->/v/{id}-1-1/,搜索 /so/wd/->/s/wd/,分类表重排
# (现行33类剔乱伦类=32类,2026-12-21实测)。其余最优配置沿用v8。
# v7问题: yk+v4+v6+v7四层补丁叠加;v4锁内发网络请求(封顶7s,连点排队);
# 每实例新建Session逐类握手;慢镜像17c.tw排前(实测最坏1.05s,17ca.tv最坏
# 0.53s);单域名超时(3,7)过宽;无预取;过期缓存不回退;站方已改版重排分类,
# v7的15类中6类(2/9/13/14/15/16)双域名均404(实测9/15类有数据)。
# v8: 锁只护缓存不护网络,类级共享Session,预取等空闲2s,快镜像17ca.tv排前,
# 单域名(1.0,2.2)总封顶6s,坏域名熔断60s,长缓存30min+回退旧缓存,
# 分类按站方/categories.html现行表(剔除乱伦类),封面weserv镜像直连
# (实测真图)+proxy兜底,home零秒只出分类,详情只取页面m3u8原线路(去重)。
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

    HOSTS = ('https://17ca.tv', 'https://17c.tw')
    CLASSES = [('1', '国产'), ('2', '日韩'), ('3', '欧美'), ('4', '伦理'), ('6', '另类'), ('9', '短剧'), ('11', '国产自拍'), ('13', '探花现场'), ('15', '国产av'), ('16', '福利姬'), ('12', '吃瓜黑料'), ('18', '成人主播'), ('20', 'JAV自拍'), ('21', '中文字幕'), ('19', '无码中字'), ('22', 'jav无码'), ('23', 'AV解说'), ('24', '欧美大片'), ('25', '黑人专区'), ('26', '留学生'), ('27', '港台三级'), ('28', '日韩三级'), ('29', '欧美三级'), ('51', '东南亚三级'), ('34', '伪娘'), ('32', '男同GAY'), ('33', '女同百合'), ('35', 'SM重口'), ('45', '东南亚'), ('36', 'AI短剧'), ('46', '成人漫剧'), ('37', '明星AI魔改')]
    BLOCK = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生', '偷拍', '监控', '换脸', '强奸', '迷奸', '乱伦', 'AI去衣', '去衣', '私拍流出', '视频泄密')
    ANCHORS = ('/v/', '.m3u8')
    NAME = '一起草'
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

    def _weserv(self, pic, domain='images.weserv.nl'):
        pic = html.unescape((pic or '').strip())
        if pic.startswith('//'):
            pic = 'https:' + pic
        if not pic.startswith('http') or 'images.weserv.nl' in pic:
            return pic
        host_path = pic.split('://', 1)[1].split('?', 1)[0]
        return 'https://%s/?url=ssl:' % domain + host_path + '&w=480'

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
                               timeout=(1.2, 3.0), verify=False)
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
        return [self._weserv(url), self._weserv(url, 'wsrv.nl'), url]

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',
                              urlparse(str(url)).path, re.I))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass


    def _cat_path(self, tid, pg):
        return '/t/%s/' % tid if pg <= 1 else '/t/%s-%s/' % (tid, pg)

    def _search_path(self, key, pg):
        return '/s/wd/%s/' % quote(key) if pg <= 1 \
            else '/s/wd/%s/?page=%s' % (quote(key), pg)

    def _pagecount(self, page, tid, pg, items):
        pages = [int(x) for x in re.findall(
            r'/t/%s-(\d+)/' % re.escape(tid), page)]
        return max(pages) if pages else pg

    def _pic(self, pic):
        # proxyUrl候选链[weserv->wsrv.nl->原图],不再单押weserv网关直连
        pic = html.unescape((pic or '').strip())
        if pic.startswith('//'):
            pic = 'https:' + pic
        if not pic.startswith('http') or 'do=py' in pic:
            return pic
        try:
            return self.proxyUrl({'type': 'img', 'url': pic})
        except Exception:
            return self._weserv(pic)

    def _parse_list(self, page_html):
        items, seen = [], set()
        # 新版卡片: video-card-link href=/(av|clip)/<id>... title+data-src
        pat = re.compile(
            r'href="/v/(\d+)-1-1/"[\s\S]*?'
            r'data-src="([^"]+)"\s+alt="([^"]*)"')
        for m in pat.finditer(page_html or ''):
            vid = m.group(1)
            title = self._clean(m.group(3))
            key = vid
            if key in seen or not title or self._blocked(title):
                continue
            body = page_html[m.start():m.start() + 1200]
            dur = re.search(r'badge-duration[\s\S]*?>([\d:]+)</span>', body)                 or re.search(r'bg-black[^>]*>([\d:]+)<', body)
            seen.add(key)
            items.append({'vod_id': key, 'vod_name': title[:80],
                          'vod_pic': self._pic(m.group(2)),
                          'vod_remarks': dur.group(1) if dur else ''})
            if len(items) >= 24:
                break
        return items

    def homeVideoContent(self):
        items = self._parse_list(self._fetch(self._cat_path('1', 1)))
        self._start_prefetch()
        return {'list': items}

    def detailContent(self, ids):
        raw = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        m = re.search(r'(\d+)', raw)
        if not m:
            return {'list': []}
        vid = m.group(1)
        dpath = '/v/%s-1-1/' % vid
        page = self._fetch(dpath)
        if not page:
            return {'list': []}
        tm = re.search(r'<title>(.*?)</title>', page, re.S)
        title = self._clean(tm.group(1)).split(' - ')[0] \
            .split('_')[0].strip() if tm else vid
        if self._blocked(title):
            return {'list': []}
        pm = re.search(r'property="og:image"\s+content="([^"]+)"', page)
        urls, seen = [], set()
        for um in re.finditer(r'(https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*)',
                              page):
            u = html.unescape(um.group(1))
            if u not in seen:
                seen.add(u)
                urls.append(u)
        detail_url = self.host + dpath
        eps = ['%s$%s@@%s' % ('播放' if i == 1 else '播放%d' % i, u,
                              detail_url)
               for i, u in enumerate(urls[:1], 1)]  # clip页含推荐视频m3u8,只取首条原线路
        return {'list': [{'vod_id': vid, 'vod_name': title[:100],
                          'vod_pic': self._pic(pm.group(1)) if pm else '',
                          'type_name': '一起草', 'vod_play_from': '一起草',
                          'vod_play_url': '#'.join(eps)}]}

    def playerContent(self, flag, id, vipFlags=None):
        play_id = str(id or '')
        referer = self.host + '/'
        if '@@' in play_id:
            play_id, referer = play_id.split('@@', 1)
        url = re.sub(r'[\s\x00-\x1f]+', '', play_id) \
            .replace('\\r', '').replace('\\n', '').replace('\\/', '/')
        return {'parse': 0, 'playUrl': '', 'url': url,
                'header': json.dumps({'User-Agent': self.UA,
                                      'Referer': referer,
                                      'Accept': '*/*'})}
