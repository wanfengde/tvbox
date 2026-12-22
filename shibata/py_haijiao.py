# -*- coding: utf-8 -*-
# 海角社区 py 源：单主 host、整次请求总时限封顶、无拉黑/冷却。
# 列表恢复站内一页全条数（撤销虚拟页减半），封面直链并行加载。
# 每次请求都从主 host 开始，仅连接类异常才顺序试后备；下次请求仍从主 host 开始。
# 封面直链+头后缀 Glide 并行（proxy 单线程串行队装不下 5MB/张）。
import html
import json
import re
import sys
import threading
import time
from urllib.parse import quote, urlparse

sys.path.append('..')
from base.spider import Spider

_AD_RE = re.compile(r'(广告|推广|棋牌|博彩|赌场|彩票|开户|注册送|下载APP|下载app|官方网址|最新地址|防走失|点击进入|福利群|加微信|加QQ|telegram|电报群)', re.I)


class Spider(Spider):
    # 唯一内容镜像；入口 SEO 域名不参与内容请求（已删除，不再串行烧时限）
    _default_hosts = ['https://haijiaohd.wiki']
    block_words = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生',
                   '偷拍', '监控', '门事件', '换脸', '强奸',
                   'AI去衣', '去衣', '私拍流出', '私密视频流出', '视频泄密')
    classes = [
        ('newUpdate', '今日吃瓜'), ('rmdg', '热门大瓜'), ('hwcg', '海外吃瓜'),
        ('hjll', '海角乱伦'), ('whmx', '网红明星'), ('xsxy', '学生校园'),
        ('fcmg', '反差母狗'), ('snsn', '骚男骚女'), ('tqzj', '偷情抓奸'),
        ('shsj', '社会事件'), ('flkp', '福利看片'), ('qqbk', '奇趣百科'),
    ]

    _cls_lock = threading.Lock()
    _cls_img_cache = {}       # url -> (ctype, bytes)，缩图后有界
    _cls_img_inflight = {}    # url -> Event，singleflight
    _cls_img_fail = {}        # url -> 过期时刻，失败负缓存防反复占队列
    _cls_page_cache = {}      # path -> (过期时刻, html)，短 TTL
    _cls_session = None
    _cls_img_session = None
    _good_host = None         # 上次成功 host，Referer 跟随

    def _cur_host(self):
        good = type(self)._good_host
        return good if good in getattr(self, 'hosts', []) else self.host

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
        # 类级共享缓存/锁：壳换实例/re-init 不丢封面与页面缓存
        self._img_cache = type(self)._cls_img_cache
        self._img_inflight = type(self)._cls_img_inflight
        self._img_fail = type(self)._cls_img_fail
        self._page_cache = type(self)._cls_page_cache
        self._cache_lock = type(self)._cls_lock

    def getName(self):
        return '海角社区'

    @staticmethod
    def _make_headers(host):
        return {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36',
            'Referer': host + '/',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
        }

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
        if type(self)._cls_session is not None:
            self.session = type(self)._cls_session
            self.img_session = type(self)._cls_img_session
            return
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
            type(self)._cls_session = session
            img = requests.Session()
            img_adapter = HTTPAdapter(pool_connections=4, pool_maxsize=8,
                                      max_retries=0, pool_block=False)
            img.mount('https://', img_adapter)
            img.mount('http://', img_adapter)
            self.img_session = img
            type(self)._cls_img_session = img
        except Exception:
            self.session = None
            self.img_session = None

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(m3u8|mp4)(\?|$)', url or ''))

    def manualVideoCheck(self):
        return False

    def getDependence(self):
        return []

    def action(self, *args):
        return None

    def destroy(self):
        pass  # 类级共享连接池不随实例销毁

    # 总时限封顶：旧 timeout=15 是连接/读取分段计，串行镜像最坏
    # 4x(15+15)=120s、慢滴漏更久，就是转圈真因之一。现整次请求
    # 10s 封顶（连接<=3.5s），快速失败才试后备，主 host 快速
    # 5xx/连接错先原地重试一次（好域名第一重试），不拉黑不冷却。
    _FETCH_BUDGET = 10.0
    _PAGE_CACHE_TTL = 45.0
    _PAGE_CACHE_MAX = 48  # 覆盖全部类目来回切换；每页<200KB

    def _cacheable(self, path):
        # 详情页一并短缓存：重复点开/返回秒回（45s，m3u8 无签名过期）
        return ('/category/' in path or '/vod/show/' in path
                or '/vod/search' in path or '/archives/' in path
                or '/search/' in path or path == '/')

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
                    low = text[:4000].lower()
                    if text and ('just a moment' in low
                                 or 'cf-challenge' in low
                                 or 'checkpoint' in low
                                 or not any(k in text for k in (
                                     'post-card', '/archives/',
                                     'data-config', '.m3u8'))):
                        # 验证页/无效页不缓存、不当成功：快速重试一次
                        self._diag.append('%s 无效页' % urlparse(host).netloc)
                        if not retried_main and host == self.hosts[0] \
                                and time.monotonic() - attempt_start < 2:
                            retried_main = True
                            queue.insert(0, host)
                        continue
                    if text:
                        type(self)._good_host = host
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

    def _fix_url(self, url):
        url = html.unescape(str(url or '')).strip()
        if url.startswith('//'):
            return 'https:' + url
        if url.startswith('/'):
            return self.host + url
        return url

    @staticmethod
    def _clean(text):
        return html.unescape(re.sub(r'<[^>]+>', '', text or '')).strip()

    def _blocked(self, name):
        name = name or ''
        return any(w in name for w in self.block_words) or bool(_AD_RE.search(name))

    def _diag_item(self):
        summary = '；'.join(self._diag) or '无可用镜像'
        return {'vod_id': 'diag',
                'vod_name': '⚠ 海角社区加载失败（点开看诊断）',
                'vod_pic': '',
                'vod_remarks': summary[:140]}

    def _diag_vod(self):
        lines = ['本次请求诊断（主 host %s）：' % urlparse(self.host).netloc]
        lines.extend('· ' + d for d in self._diag) if self._diag else \
            lines.append('暂无失败记录。')
        lines.append('建议：换网络/Wi-Fi 后重试，或稍后再开。')
        return {'vod_id': 'diag', 'vod_name': '⚠ 海角社区诊断', 'vod_pic': '',
                'type_name': '海角社区', 'vod_year': '',
                'vod_remarks': ('；'.join(self._diag) or '镜像正常')[:140],
                'vod_content': '\n'.join(lines),
                'vod_play_from': '', 'vod_play_url': ''}

    # 新壳（海阔/fongmi oktv5.6.0，Glide+OkHttp）封面适配：
    # proxy:// 由壳换成 http://127.0.0.1:当前端口/proxy? 自动跟随
    # 端口（写死旧端口失效）；&v=6 破壳内失败集（同串失败一次
    # 进程内永不重试）；proxyUrl() 优先，手拼 proxy:// 兜底，
    # 绝不用无 siteKey 的 getProxyUrl()（会串话到别的源）。
    # 直链封面带 @Referer/@User-Agent 后缀（值内无 @）。
    _PIC_UA = 'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36'

    def _proxy_img(self, pic):
        # 三壳适配：GoodBoy 有 proxyUrl 且返回 http://127 开头
        # 时直接用壳生成串+&v=6；oktv/碎光无 proxyUrl/异常/
        # 非 http://127 返回时手拼 proxy://（壳加载时改写当前
        # 端口），siteKey 空用接口 key 'haijiao' 兜底，&v=6 破失败集。
        try:
            gen = getattr(self, 'proxyUrl', None)
            if callable(gen):
                made = gen({'type': 'img', 'url': pic})
                if isinstance(made, str) and made.startswith('http://127'):
                    return made + ('&v=6' if '?' in made else '?v=6')
        except Exception:
            pass
        site_key = getattr(self, 'siteKey', '') or 'haijiao'
        return ('proxy://do=py&siteKey=%s&type=img&url=%s&v=6'
                % (quote(str(site_key), safe=''), quote(pic, safe='')))

    def _direct_pic(self, pic):
        if (not pic or not pic.startswith('http')
                or '@Referer=' in pic or '@User-Agent=' in pic):
            return pic or ''
        return (pic + '#v=6@Referer=' + self._cur_host() + '/'
                + '@User-Agent=' + self._PIC_UA)

    def _pic(self, pic):
        # 壳 localProxy 单线程串行队 60s 含排队：原图约 5MB/张走 proxy
        # 串行必爆队尾（队尾超时进失败集）。改直链+@Referer/@User-Agent
        # 后缀由 Glide 并行加载；已探缩略图变体（?w/?width/imageView2/
        # x-oss-process 等参数全被上游忽略、_540/.jpg 后缀 403），无缩略
        # 图可用，故原图直链，条数不削减。v=6 破旧失败集。
        pic = self._fix_url(pic)
        return self._direct_pic(pic) if pic.startswith('http') else (pic or '')

    def _parse_list(self, page_html):
        page_html = page_html or ''
        items, seen = [], set()
        patterns = [
            re.compile(
                r'href="/archives/(\d+)/"\s*>\s*<div class="post-card" id="post-card-\1"[\s\S]*?(?:[xz]-bg-loader-url|data-banner)="([^"]+)"'
                r'[\s\S]*?post-card-title"[^>]*>([^<]+)<'),
            re.compile(
                r'href="/archives/(\d+)/"[\s\S]{0,600}?(?:[xz]-bg-loader-url|data-banner)="([^"]+)"'
                r'[\s\S]{0,600}?post-card-title"[^>]*>([^<]+)<'),
            re.compile(
                r'href="/archives/(\d+)/"[^>]*title="([^"]+)"[\s\S]{0,600}?(?:[xz]-bg-loader-url|data-banner)="([^"]+)"'),
        ]
        for level, pattern in enumerate(patterns):
            for m in pattern.finditer(page_html):
                try:
                    if level < 2:
                        vid, pic, title = m.group(1), m.group(2), self._clean(m.group(3))
                    else:
                        vid, title, pic = m.group(1), self._clean(m.group(2)), m.group(3)
                    if vid in seen or not title or self._blocked(title):
                        continue
                    seen.add(vid)
                    items.append({'vod_id': vid, 'vod_name': title,
                                  'vod_pic': self._pic(pic),  # 封面直出带头
                                  'vod_remarks': ''})
                except Exception:
                    continue
            if len(items) >= 5:
                break
        return items

    def homeContent(self, filter=False):
        # 分类秒回静态表，不抓站
        return {'class': [{'type_id': t, 'type_name': n} for t, n in self.classes],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        items = self._parse_list(self._fetch('/category/newUpdate/'))
        return {'list': items or [self._diag_item()]}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = max(1, int(pg or 1))
        page = self._fetch('/category/%s/' % tid if pg == 1
                           else '/category/%s/%s/' % (tid, pg))
        items = self._parse_list(page)
        pages = [int(x) for x in re.findall(
            r'/category/%s/(\d+)/' % re.escape(str(tid)), page)]
        site_pc = max(pages) if pages else pg
        if not items:
            return {'list': [self._diag_item()], 'page': pg,
                    'pagecount': pg, 'limit': 1, 'total': 1}
        return {'list': items, 'page': pg,
                'pagecount': max(site_pc, pg), 'limit': len(items),
                'total': max(site_pc, pg) * len(items)}

    def _detail_m3u8(self, page):
        urls, seen = [], set()
        for pat in (r'"video"\s*:\s*\{\s*"url"\s*:\s*"([^"]+\.m3u8[^"]*)"',
                    r'(https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*)'):
            for m in re.finditer(pat, page or ''):
                u = html.unescape(m.group(1)).replace('\\/', '/').split('"')[0].rstrip('\\]')
                if u not in seen:
                    seen.add(u)
                    urls.append(u)
            if urls:
                break
        return urls

    def detailContent(self, ids=None):
        vid = str(ids[0]) if isinstance(ids, (list, tuple)) and ids else str(ids or '')
        if vid == 'diag' or not re.search(r'\d', vid):
            return {'list': [self._diag_vod()]}
        vid = re.search(r'(\d+)', vid).group(1)
        page = self._fetch('/archives/%s/' % vid)
        if not page:
            return {'list': [self._diag_vod()]}
        tm = re.search(r'itemprop="headline"\s+content="([^"]+)"', page) or \
            re.search(r'<title>(.*?)</title>', page, re.S)
        title = self._clean(tm.group(1)).split('|')[0].strip() if tm else ''
        pm = re.search(r'itemprop="image"\s+content="([^"]+)"', page)
        pic = html.unescape(pm.group(1)) if pm else ''
        if not pic:
            pm = re.search(r'property="og:image"\s+content="([^"]+)"', page)
            if pm and 'social-default' not in pm.group(1):
                pic = html.unescape(pm.group(1))
        dm = re.search(r'property="og:description"\s+content="([^"]*)"', page)
        urls = self._detail_m3u8(page)
        eps = ['%s$%s' % ('播放' if i == 1 else '播放%d' % i, u)
               for i, u in enumerate(urls, 1)]
        return {'list': [{
            'vod_id': vid, 'vod_name': title or '海角社区',
            'vod_pic': self._pic(pic), 'type_name': '海角社区',
            'vod_year': '', 'vod_remarks': '' if eps else '暂无播放源',
            'vod_content': self._clean(dm.group(1)) if dm else '',
            'vod_play_from': '海角社区' if eps else '',
            'vod_play_url': '#'.join(eps)}]}

    def searchContent(self, key, quick=False, pg='1'):
        pg = max(1, int(pg or 1))
        page = self._fetch('/search/%s/%s/' % (quote(str(key)), pg))
        items = self._parse_list(page)
        if not items:
            return {'list': [self._diag_item()], 'page': pg,
                    'pagecount': pg, 'limit': 1, 'total': 1}
        pages = [int(x) for x in re.findall(r"/search/[^\"']*/(\d+)/", page)]
        site_pc = max(pages) if pages else (pg + 1 if len(items) >= 15 else pg)
        return {'list': items, 'page': pg,
                'pagecount': max(site_pc, pg), 'limit': len(items),
                'total': max(site_pc, pg) * len(items)}

    def _play_header(self):
        return json.dumps({'User-Agent': self.headers.get('User-Agent', ''),
                           'Referer': self._cur_host() + '/'})

    def playerContent(self, flag, id, vipFlags=None):
        # parse:0 直链秒出，无探测、不回抓详情页
        play_id = str(id or '')
        if self.isVideoFormat(play_id):
            return {'parse': 0, 'playUrl': '', 'url': play_id,
                    'header': self._play_header()}
        return {'parse': 1, 'playUrl': '',
                'url': self.host + '/archives/%s/' % play_id,
                'header': self._play_header()}

    @staticmethod
    def _img_ctype(content):
        # 按魔数修正 MIME：上游谎报（如 text/base64.jpg）会让 Glide 拒图
        if content[:3] == b'\xff\xd8\xff':
            return 'image/jpeg'
        if content[:8] == b'\x89PNG\r\n\x1a\n':
            return 'image/png'
        if content[:4] == b'GIF8':
            return 'image/gif'
        if content[:4] == b'RIFF' and content[8:12] == b'WEBP':
            return 'image/webp'
        return ''

    @staticmethod
    def _shrink_img(content):
        # 大图缩至 540 宽（draft 半解码快）；无 PIL/小图/非 JPEG 原样
        if len(content) <= 120000 or content[:3] != b'\xff\xd8\xff':
            return content
        try:
            import io
            from PIL import Image
            img = Image.open(io.BytesIO(content))
            if img.width <= 540:
                return content
            img.draft('RGB', (540, 540))
            img = img.convert('RGB')
            if img.width > 540:
                img.thumbnail((540, max(1, 540 * img.height // img.width)))
            buf = io.BytesIO()
            img.save(buf, 'JPEG', quality=72)
            small = buf.getvalue()
            return small if 0 < len(small) < len(content) else content
        except Exception:
            return content

    def _fetch_img(self, url):
        # 后端缓存+singleflight：同图并发只上游取一次，其余等缓存；
        # localProxy 单线程排队时重复请求命中缓存秒回、不再排队取图
        for _ in range(2):
            with self._cache_lock:
                hit = self._img_cache.get(url)
                if hit:
                    return hit
                if self._img_fail.get(url, 0) > time.monotonic():
                    return None  # 负缓存内快失败，不再排队上游
                ev = self._img_inflight.get(url)
                if ev is None:
                    ev = threading.Event()
                    self._img_inflight[url] = ev
                    leader = True
                else:
                    leader = False
            if not leader:
                ev.wait(15)
                continue
            try:
                result = self._fetch_img_inner(url)
                if not result:
                    with self._cache_lock:
                        self._img_fail[url] = time.monotonic() + 20
                if result:
                    with self._cache_lock:
                        self._img_cache[url] = result
                        while len(self._img_cache) > 160 or sum(
                                len(v[1]) for v in self._img_cache.values()
                        ) > 16 * 1024 * 1024:
                            self._img_cache.pop(
                                next(iter(self._img_cache)), None)
                return result
            finally:
                with self._cache_lock:
                    self._img_inflight.pop(url, None)
                ev.set()
        with self._cache_lock:
            return self._img_cache.get(url)

    def _fetch_img_inner(self, url):
        sess = self.img_session or self.session
        if sess is None:
            return None
        try:
            with sess.get(url, headers=dict(
                    self.headers, Referer=self._cur_host() + '/',
                    Accept='image/avif,image/webp,image/*,*/*;q=0.8'),
                    timeout=(3, 10), stream=True, verify=False) as rsp:
                if rsp.status_code != 200:
                    return None
                chunks, size = [], 0
                for chunk in rsp.iter_content(65536):
                    if chunk:
                        chunks.append(chunk)
                        size += len(chunk)
                    if size > 12 * 1024 * 1024:
                        return None
            content = self._shrink_img(b''.join(chunks))
            ctype = self._img_ctype(content)
            if not content or not ctype:
                return None
            return (ctype, bytes(content))
        except Exception:
            return None

    def localProxy(self, param=None):
        # 四元组 [状态, MIME, bytes, 头]；no-store 防壳缓存失败/旧图，
        # 重复出图靠后端缓存+singleflight 秒回（单线程排队不堵）
        try:
            if isinstance(param, str):
                param = json.loads(param)
            param = dict(param or {})
        except Exception:
            param = {}
        url = str(param.get('url') or '')
        if param.get('type') not in (None, '', 'img') or not url:
            return [404, 'text/plain', b'', {'Cache-Control': 'no-store',
                                             'Content-Length': '0'}]
        hit = self._fetch_img(url)
        if not hit:
            return [404, 'text/plain', b'', {'Cache-Control': 'no-store',
                                             'Content-Length': '0'}]
        ctype, body = hit[0], bytes(hit[1])
        return [200, ctype, body, {'Cache-Control': 'public, max-age=86400',
                                   'Content-Length': str(len(body))}]
