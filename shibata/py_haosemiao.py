# -*- coding: utf-8 -*-
# 好色猫 py 源：MacCMS v10，单主 host、整次请求总时限封顶、
# 列表恢复站内一页全条数（撤销虚拟页减半），封面直出。
# 无拉黑/冷却/负缓存/熔断/预取/竞速/线程。每次请求都从主 host 开始，
# 仅连接类异常才顺序试后备镜像；下次请求仍从主 host 开始。
# 封面直出（实测无 Referer 亦 200），不走 localProxy 转发积压。
import html
import json
import re
import sys
import threading
import time
from urllib.parse import quote, urlparse

sys.path.append('..')
from base.spider import Spider

_AD_RE = re.compile(r'(广告|推广|棋牌|博彩|赌场|彩票|开户|注册送|下载APP|官方网址|最新地址|防走失|点击进入|福利群|加微信|加QQ|telegram|电报群)', re.I)
_BLOCK = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生', '偷拍', '监控', '换脸', '强奸', 'AI去衣', '去衣')


class Spider(Spider):
    # 永久入口 pov.haosemao.buzz 发布的主站镜像（2026-12-22 实测）；
    # 主 host 唯一，后备仅连接失败时顺序试，不参与日常轮换
    _default_hosts = ['https://haosemao.sbs', 'https://haosemao2.sbs',
                      'https://haosemao3.sbs', 'https://haosemao4.sbs']
    classes = [('21', '网友自拍'), ('22', '酒店探花'), ('23', '野战车震'),
               ('24', '反差母狗'), ('25', '偷情少妇'), ('26', '嫩妹空姐'),
               ('27', '福利姬'), ('28', '人气主播'), ('29', '有码字幕'),
               ('30', 'JAV无码中字'), ('31', 'JAV自拍'), ('32', 'JAV无码'),
               ('33', '兄妹姐弟'), ('34', '父女乱伦'), ('35', '母子乱伦'),
               ('36', '岳父岳母'), ('37', '叔嫂乱伦'), ('38', '公媳乱伦'),
               ('39', '姐夫小姨'), ('40', '家庭乱伦'), ('41', '乱伦原创'),
               ('44', '留学生'), ('47', '欧美三级'), ('49', 'SM重口'),
               ('50', '吃瓜黑料'), ('51', 'AI短剧'), ('52', 'AI换脸'),
               ('53', 'AV解说')]

    def __init__(self):
        try:
            super().__init__()
        except Exception:
            pass
        self.hosts = list(self._default_hosts)
        self.host = self.hosts[0]
        self.headers = self._make_headers(self.host)
        self.session = None
        self.img_session = None  # 封面与页面分池，封面洪水堵不住分类
        self._diag = []
        self._img_cache = {}
        self._img_cache_bytes = 0
        self._page_cache = {}  # path -> (过期时刻, html)，仅成功页、短 TTL
        self._cache_lock = threading.Lock()

    def getName(self):
        return '好色猫'

    @staticmethod
    def _make_headers(host):
        return {'User-Agent': 'Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36',
                'Referer': host + '/', 'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate'}

    @staticmethod
    def _parse_ext_host(extend):
        try:
            ext = extend
            if isinstance(ext, dict):
                ext = ext.get('host') or ext.get('url') or ext.get('ext') or ''
            ext = str(ext or '').strip()
            if ext.startswith('{'):
                data = json.loads(ext)
                ext = str(data.get('host') or data.get('url') or data.get('ext') or '').strip() \
                    if isinstance(data, dict) else ''
            if not ext:
                return ''
            if not ext.startswith('http'):
                if not re.match(r'^[\w-]+(\.[\w-]+)+(:\d+)?(/.*)?$', ext):
                    return ''
                ext = 'https://' + ext
            p = urlparse(ext)
            if p.scheme not in ('http', 'https') or '.' not in p.netloc:
                return ''
            return p.scheme + '://' + p.netloc
        except (ValueError, TypeError, AttributeError):
            return ''

    def init(self, extend=''):
        ext = self._parse_ext_host(extend)  # ext 优先作唯一主 host
        self.hosts = ([ext] if ext else []) + \
            [h for h in self._default_hosts if h != ext]
        self.host = self.hosts[0]
        self.headers = self._make_headers(self.host)
        self._diag = []
        self._img_cache = {}
        self._img_cache_bytes = 0
        self._page_cache = {}
        for _sess in (self.session, self.img_session):
            if _sess is not None:
                try:
                    _sess.close()
                except Exception:
                    pass
        self.img_session = None
        if self.session is not None:
            try:
                self.session.close()
            except Exception:
                pass
            self.session = None
        try:
            import requests
            from requests.adapters import HTTPAdapter
            session = requests.Session()
            # pool_block=False：池满不排队等待（溢出连接用完即关），
            # 封面/localProxy 并发永远堵不住分类请求
            adapter = HTTPAdapter(pool_connections=4, pool_maxsize=16,
                                  max_retries=0, pool_block=False)
            session.mount('https://', adapter)
            session.mount('http://', adapter)
            self.session = session
            img = requests.Session()
            img_adapter = HTTPAdapter(pool_connections=4, pool_maxsize=8,
                                      max_retries=0, pool_block=False)
            img.mount('https://', img_adapter)
            img.mount('http://', img_adapter)
            self.img_session = img
        except Exception:
            self.session = None
            self.img_session = None

    def isVideoFormat(self, url):
        return '.m3u8' in str(url) or '.mp4' in str(url)

    def manualVideoCheck(self):
        return False

    def getDependence(self):
        return []

    def action(self, *args):
        return None

    def destroy(self):
        for _sess in (self.session, self.img_session):
            if _sess is not None:
                try:
                    _sess.close()
                except Exception:
                    pass
        self.session = None
        self.img_session = None

    # 总时限封顶：旧 timeout=15 是连接/读取分段计，串行镜像最坏
    # 4x(15+15)=120s、慢滴漏更久，就是转圈真因之一。现整次请求
    # 10s 封顶（连接<=3.5s），快速失败才试后备，主 host 快速
    # 5xx/连接错先原地重试一次（好域名第一重试），不拉黑不冷却。
    _FETCH_BUDGET = 10.0
    _PAGE_CACHE_TTL = 45.0
    _PAGE_CACHE_MAX = 48  # 覆盖全部类目来回切换；每页<200KB

    def _cacheable(self, path):
        return ('/category/' in path or '/vod/show/' in path
                or '/vod/search' in path or path == '/')

    def _fetch(self, path):
        self._diag = []
        if self.session is None:
            self._diag = ['requests 不可用']
            return ''
        if self._cacheable(path):
            with self._cache_lock:
                hit = self._page_cache.get(path)
            if hit and hit[0] > time.monotonic():
                return hit[1]
        deadline = time.monotonic() + self._FETCH_BUDGET
        queue = list(self.hosts)
        retried_main = False
        while queue:
            remain = deadline - time.monotonic()
            if remain <= 0.5:
                self._diag.append('总时限 %ds 用尽' % int(self._FETCH_BUDGET))
                break
            host = queue.pop(0)
            attempt_start = time.monotonic()
            # 后面还有镜像时单 host 最多占 6s，给后备留时间
            attempt_deadline = min(deadline, attempt_start + 6) \
                if queue else deadline
            fast_fail = False
            try:
                with self.session.get(
                        host + path,
                        headers=dict(self.headers, Referer=host + '/'),
                        timeout=(min(3.5, remain),
                                 max(attempt_deadline
                                     - time.monotonic(), 0.5)),
                        stream=True, verify=False) as rsp:
                    if rsp.status_code != 200:
                        self._diag.append('%s HTTP %d'
                                          % (urlparse(host).netloc,
                                             rsp.status_code))
                        if rsp.status_code in (403, 429) \
                                or rsp.status_code >= 500:
                            fast_fail = rsp.status_code >= 500
                            if fast_fail and not retried_main \
                                    and host == self.hosts[0] \
                                    and time.monotonic() - attempt_start < 2:
                                retried_main = True
                                queue.insert(0, host)
                            continue
                        return ''
                    chunks, size, over = [], 0, False
                    for chunk in rsp.iter_content(65536):
                        if not chunk:
                            continue
                        chunks.append(chunk)
                        size += len(chunk)
                        if size > 3 * 1024 * 1024:
                            over = True
                            break
                        if time.monotonic() > attempt_deadline:
                            over = True
                            self._diag.append('%s 读取超时'
                                              % urlparse(host).netloc)
                            break
                    if over:
                        continue
                    text = b''.join(chunks).decode('utf-8', 'ignore')
                    if text:
                        if self._cacheable(path):
                            with self._cache_lock:
                                self._page_cache[path] = (
                                    time.monotonic()
                                    + self._PAGE_CACHE_TTL, text)
                                while len(self._page_cache) \
                                        > self._PAGE_CACHE_MAX:
                                    self._page_cache.pop(
                                        next(iter(self._page_cache)), None)
                        return text
                    self._diag.append('%s 空响应' % urlparse(host).netloc)
            except Exception as exc:
                self._diag.append('%s %s' % (urlparse(host).netloc,
                                             type(exc).__name__))
                if not retried_main and host == self.hosts[0] \
                        and time.monotonic() - attempt_start < 2 \
                        and deadline - time.monotonic() > 6:
                    retried_main = True
                    queue.insert(0, host)
                continue
        return ''

    # 新壳（海阔/fongmi oktv5.6.0，Glide+OkHttp）封面适配：
    # proxy:// 由壳换成 http://127.0.0.1:当前端口/proxy? 自动跟随
    # 端口（写死旧端口失效）；&v=2 破壳内失败集（同串失败一次
    # 进程内永不重试）；siteKey 为空才 fallback proxyUrl()+v，
    # 绝不用无 siteKey 的 getProxyUrl()（会串话到别的源）。
    # 直链封面带 @Referer/@User-Agent 后缀（值内无 @）。
    _PIC_UA = 'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36'

    def _proxy_img(self, pic):
        site_key = getattr(self, 'siteKey', '') or ''
        if site_key:
            return ('proxy://do=py&siteKey=%s&type=img&url=%s&v=2'
                    % (quote(str(site_key), safe=''),
                       quote(pic, safe='')))
        try:
            url = self.proxyUrl({'type': 'img', 'url': pic}) or ''
        except Exception:
            url = ''
        if url:
            return url + ('&' if '?' in url else '?') + 'v=2'
        return pic  # 代理不可用也不置空，保留原址

    def _direct_pic(self, pic):
        if (not pic or not pic.startswith('http')
                or '@Referer=' in pic or '@User-Agent=' in pic):
            return pic or ''
        return (pic + '@Referer=' + self.host + '/'
                + '@User-Agent=' + self._PIC_UA)

    def _pic(self, pic):
        # 封面直出带 Referer/UA 后缀（实测 CDN 无 Referer 亦 200，
        # 带头防防盗链收紧；不走 localProxy 转发）
        pic = html.unescape((pic or '').strip())
        if pic.startswith('//'):
            pic = 'https:' + pic
        elif pic.startswith('/'):
            pic = self.host + pic
        return self._direct_pic(pic)

    def _parse_list(self, page):
        items, seen = [], set()
        pat = re.compile(r'href="/index\.php/vod/play/id/(\d+)/sid/\d+/nid/\d+\.html"[^>]*>\s*<div class="img">\s*<img src="([^"]+)" alt="([^"]*)"[\s\S]{0,600}?<div class="duration">([^<]*)</div>', re.S)
        for m in pat.finditer(page or ''):
            vid, pic, title, dur = m.group(1), m.group(2), html.unescape(m.group(3)).strip(), m.group(4).strip()
            if vid in seen or not title or _AD_RE.search(title) or any(w in title for w in _BLOCK):
                continue
            seen.add(vid)
            items.append({'vod_id': vid, 'vod_name': title[:80],
                          'vod_pic': self._pic(pic), 'vod_remarks': dur})
        return items

    def _diag_card(self):
        return [{'vod_id': 'diag',
                 'vod_name': '诊断：加载失败 ' + ';'.join(self._diag[:4]),
                 'vod_pic': '', 'vod_remarks': '诊断卡'}]

    def homeContent(self, filter=False):
        # 分类秒回静态表，不抓站
        return {'class': [{'type_id': t, 'type_name': n} for t, n in self.classes],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        items = self._parse_list(self._fetch('/'))
        return {'list': items or self._diag_card()}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        page = self._fetch('/index.php/vod/show/id/%s/page/%d.html'
                           % (tid, pg))
        items = self._parse_list(page)
        pages = [int(x) for x in re.findall(r'/page/(\d+)\.html', page or '')]
        site_pc = max(pages) if pages else pg
        if not items:
            return {'list': self._diag_card(), 'page': pg,
                    'pagecount': pg, 'limit': 1, 'total': 1}
        return {'list': items, 'page': pg,
                'pagecount': max(site_pc, pg), 'limit': len(items),
                'total': max(site_pc, pg) * len(items)}

    def _detail(self, vid):
        page = self._fetch('/index.php/vod/play/id/%s/sid/1/nid/1.html' % vid)
        m = re.search(r'player_aaaa\s*=\s*(\{.*?\})\s*</script>', page or '', re.S)
        url = ''
        if m:
            try:
                url = json.loads(m.group(1)).get('url') or ''
            except Exception:
                url = ''
        tm = re.search(r'<h1[^>]*>([^<]+)</h1>', page or '')
        title = html.unescape(tm.group(1)).strip() if tm else ''
        if not title:
            am = re.search(r'<img src="[^"]+" alt="([^"]+)"', page or '')
            title = html.unescape(am.group(1)).strip() if am else '好色猫'
        pm = re.search(r'property="og:image"\s+content="([^"]+)"', page or '') or \
            re.search(r'<img[^>]+(?:data-src|src)="(https?://[^"]+\.(?:jpg|png|webp)[^"]*)"', page or '')
        pic = html.unescape(pm.group(1)) if pm else ''
        return title, pic, url

    def detailContent(self, ids=None):
        vid = str(ids[0]) if isinstance(ids, (list, tuple)) and ids else str(ids or '')
        title, pic, url = self._detail(vid)
        # 直链直接进播放 ID，playerContent 秒出、不再回抓详情页/探测
        play = '播放$' + (url if url and '$' not in url and '#' not in url else vid) \
            if url else '诊断$diag'
        return {'list': [{'vod_id': vid, 'vod_name': title,
                           'vod_pic': self._pic(pic),
                           'vod_play_from': '好色猫', 'vod_play_url': play,
                           'vod_remarks': '' if url else
                           '诊断：无直链 ' + ';'.join(self._diag[:3])}]}

    def searchContent(self, key, quick=False, pg='1'):
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        path = '/index.php/vod/search/wd/%s.html' % quote(str(key))
        if pg > 1:
            path = '/index.php/vod/search/page/%d/wd/%s.html'                 % (pg, quote(str(key)))
        page = self._fetch(path)
        items = self._parse_list(page)
        if not items:
            return {'list': self._diag_card(), 'page': pg,
                    'pagecount': pg, 'limit': 1, 'total': 1}
        pages = [int(x) for x in re.findall(r'/page/(\d+)', page or '')]
        site_pc = max(pages) if pages else (pg + 1 if len(items) >= 30 else pg)
        return {'list': items, 'page': pg,
                'pagecount': max(site_pc, pg), 'limit': len(items),
                'total': max(site_pc, pg) * len(items)}

    def playerContent(self, flag, id, vipFlags=None):
        # parse:0 直链秒出，无探测、不回抓详情页
        play_id = str(id or '')
        header = json.dumps({'User-Agent': self.headers.get('User-Agent', ''),
                             'Referer': self.host + '/'})
        if play_id.startswith('http') and ('.m3u8' in play_id or '.mp4' in play_id):
            return {'parse': 0, 'playUrl': '', 'url': play_id, 'header': header}
        return {'parse': 1, 'playUrl': '',
                'url': self.host + '/index.php/vod/play/id/%s/sid/1/nid/1.html' % play_id,
                'header': header}

    def localProxy(self, param=None):
        # 封面直出，此处仅兼容旧缓存 proxy 地址：独立 img_session 分池，
        # 短超时，缓存按字节有界（总<=8MB、单张>2MB 不缓存只返回），
        # 旧版 40 张大图缓存可达约 200MB 是内存/转圈隐患。
        url = (param or {}).get('url', '') if isinstance(param, dict) else ''
        sess = self.img_session or self.session
        if not url or sess is None:
            return [404, 'text/plain', b'', {}]
        with self._cache_lock:
            hit = self._img_cache.get(url)
        if hit:
            body = bytes(hit[1])
            return [200, hit[0], body,
                    {'Content-Length': str(len(body))}]
        try:
            with sess.get(url, headers=self.headers,
                          timeout=(3, 6), stream=True,
                          verify=False) as rsp:
                if rsp.status_code != 200:
                    return [rsp.status_code, 'text/plain', b'', {}]
                chunks, size = [], 0
                for chunk in rsp.iter_content(65536):
                    if chunk:
                        chunks.append(chunk)
                        size += len(chunk)
                        if size > 10 * 1024 * 1024:
                            return [404, 'text/plain', b'', {}]
                content = b''.join(chunks)
                ctype = rsp.headers.get('Content-Type') or 'image/jpeg'
            if not content:
                return [404, 'text/plain', b'', {}]
            if len(content) <= 2 * 1024 * 1024:
                with self._cache_lock:
                    old = self._img_cache.pop(url, None)
                    if old:
                        self._img_cache_bytes -= len(old[1])
                    self._img_cache[url] = (ctype, content)
                    self._img_cache_bytes += len(content)
                    while self._img_cache_bytes > 8 * 1024 * 1024 \
                            and self._img_cache:
                        _k, _v = next(iter(self._img_cache.items()))
                        del self._img_cache[_k]
                        self._img_cache_bytes -= len(_v[1])
            content = bytes(content)
            return [200, ctype, content,
                    {'Content-Length': str(len(content))}]
        except Exception:
            return [404, 'text/plain', b'', {}]
