# -*- coding: utf-8 -*-
# 91 v10 - 封面多路(2026-12-21): weserv单网关直连改proxyUrl链[weserv->wsrv.nl->原图]
# 91 v9 - sp2026镜像修复(2026-12-20)
# v8问题: hosts[:3]截断,sp2026双域名在用户网络失效时各烧(1.0,2.2)预算,
# 第3个91porn常因deadline remain<1根本试不到;且无备用真镜像。
# v9: 穷举787候选同库校验新增真镜像91porn.space/91porn.video(与主站同
# viewkey集),轮换交错排序sp2026/91porn/space/sp2026裸域/video/www.91porn,
# hosts[:5]单层顺序试+熔断60s,单域名(0.8,2.0)总封顶6s。91porna系
# (91porn.gold/.fun/91p.io发布页)为异库已排除,9p234/9p52/9p9/btc620已失效。
# v7问题: yk+v4+v6+v7四层补丁叠加;v4锁内发网络请求(封顶7s,连点排队);
# 每实例新建Session逐类握手;单域名超时(3,7)过宽;无预取;过期缓存不回退;
# 高清分类走view_video_hd.php旧正则解析0条;详情抽验0/8:最新约10天内视频
# 游客仅限登录(站方规则,rf第12页起可播)。91porn主站偶发6s超时排末位。
# v8: 锁只护缓存不护网络,类级共享Session,预取等空闲2s,镜像按实测最坏延迟
# 排序(sp2026 www/裸域,91porn垫底),单域名(1.0,2.2)总封顶6s最多3域名,
# 坏域名熔断60s,长缓存30min+回退旧缓存,封面weserv镜像直连(实测真图)
# +proxy兜底,home零秒只出分类,详情只取strencode2/source原线路,
# 无播放时备注登录限制。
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

    HOSTS = ('https://www.sp2026.com', 'https://91porn.com',
             'https://91porn.space', 'https://sp2026.com',
             'https://91porn.video', 'https://www.91porn.com')
    CLASSES = [('rf', '最新'), ('hot', '当前最热'), ('top', '本月最热'), ('ori', '91原创'), ('hd', '高清'), ('long', '长视频'), ('mf', '本月收藏'), ('md', '收藏最多'), ('rp', '最近加精'), ('tf', '每月最热')]
    BLOCK = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生', '偷拍', '监控', '换脸', '强奸', '迷奸', '乱伦', 'AI去衣', '去衣', '私拍流出', '视频泄密')
    ANCHORS = ('view_video', 'strencode2')
    NAME = '91'
    UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36'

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
        read_cap = 2.0 if user else 1.5
        for host in hosts[:5]:
            remain = deadline - time.time()
            if remain < 1.0:
                break
            try:
                r = self.session.get(
                    host + path,
                    headers=dict(self.headers,
                                 Referer=host + (referer_path or '/'),
                                 Origin=host),
                    timeout=(0.8, max(0.8, min(read_cap, remain - 0.5))),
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
        return '/v.php?category=%s&viewtype=basic&page=%s' % (tid, pg)

    def _search_path(self, key, pg):
        return '/search_result.php?search_id=%s&page=%s' % (quote(key), pg)

    def _pagecount(self, page, tid, pg, items):
        pages = [int(x) for x in re.findall(
            r'category=%s(?:&amp;|&)viewtype=basic(?:&amp;|&)page=(\d+)'
            % re.escape(tid), page)]
        pc = max(pages) if pages else pg
        if pc <= pg and len(items) >= 20:
            pc = pg + 1
        return pc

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
        pat = re.compile(
            r'href="((?:https?://[^"/]+)?/?view_video(?:_hd)?\.php\?'
            r'[^"]*?viewkey=([a-zA-Z0-9]+)[^"]*)"'
            r'[\s\S]*?<img[^>]+src="([^"]+)"'
            r'[\s\S]*?<span class="duration">([^<]*)</span>'
            r'[\s\S]*?(?:<bdi>([\s\S]*?)</bdi>'
            r'|<span class="video-title[^"]*">([\s\S]*?)</span>)')
        for m in pat.finditer(page_html or ''):
            href, vid = html.unescape(m.group(1)), m.group(2)
            title = self._clean(m.group(5) or m.group(6))
            if vid in seen or not title or self._blocked(title):
                continue
            seen.add(vid)
            if href.startswith('/'):
                href = self.host + '/' + href.lstrip('/')
            items.append({'vod_id': href, 'vod_name': title[:80],
                          'vod_pic': self._pic(m.group(3)),
                          'vod_remarks': m.group(4).strip()})
            if len(items) >= 24:
                break
        return items

    def homeVideoContent(self):
        items = self._parse_list(self._fetch(self._cat_path('top', 1)))
        self._start_prefetch()
        return {'list': items}

    def detailContent(self, ids):
        vid = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        if vid.startswith('http'):
            url = vid
        else:
            m = re.search(r'([a-f0-9]{16,})', vid)
            url = '%s/view_video.php?viewkey=%s' % (
                self.host, m.group(1) if m else vid)
        page = self._fetch(
            url, referer_path='/v.php?category=rf&viewtype=basic&page=1')
        if not page:
            return {'list': []}
        title = ''
        tm = re.search(r'<h4[^>]*class="login_register_header"[^>]*>'
                       r'(.*?)</h4>', page, re.S)
        if tm:
            title = self._clean(tm.group(1))
        if not title or title.startswith('视频信息'):
            tm = re.search(r'property="og:title"\s+content="([^"]+)"', page)
            title = self._clean(tm.group(1)) if tm else ''
        if not title:
            tm = re.search(r'<title>(.*?)</title>', page, re.S)
            title = self._clean(tm.group(1)) if tm else '91'
            if title in ('91porn', ''):
                title = '91'
        if self._blocked(title):
            return {'list': []}
        pm = re.search(r'poster="([^"]+)"', page) or \
            re.search(r'property="og:image"\s+content="([^"]+)"', page)
        urls, seen = [], set()
        for m in re.finditer(r'strencode2\("([^"]+)"\)', page):
            try:
                dec = unquote(m.group(1))
            except Exception:
                continue
            sm = re.search(r"src='([^']+)'", dec)
            if sm and sm.group(1) not in seen:
                seen.add(sm.group(1))
                urls.append(sm.group(1))
        if not urls:
            for m in re.finditer(r'<source[^>]+src="([^"]+)"', page):
                u = html.unescape(m.group(1))
                if u not in seen:
                    seen.add(u)
                    urls.append(u)
        eps = ['%s$%s' % ('播放' if i == 1 else '播放%d' % i, u)
               for i, u in enumerate(urls, 1)]
        remarks = ''
        if not eps:
            if '仅限登录' in page:
                remarks = '最新视频需登录，游客可看10天前视频'
            elif 'view_video_hd' in url:
                remarks = '高清视频游客无播放，需登录'
            else:
                remarks = '游客暂无播放'
        return {'list': [{'vod_id': url, 'vod_name': title[:100],
                          'vod_pic': self._pic(pm.group(1)) if pm else '',
                          'type_name': '91', 'vod_remarks': remarks,
                          'vod_play_from': '91',
                          'vod_play_url': '#'.join(eps)}]}
