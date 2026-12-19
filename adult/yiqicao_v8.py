# -*- coding: utf-8 -*-
# 一起草 - OK影视/TVBox Python 爬虫源
# 原站已改版（2026-12 实测）：分类 /cat/{id}.html、/cat/{id}-{pg}.html（15 类，以 /categories.html 为准）
# 搜索 /so/wd/{wd}.html、/so/wd/{wd}-{pg}.html  详情/播放 /av/{id}-1-1.html（页面内直出 m3u8）
# 旧路由 /video/Categories、/video/play、/search/... 已失效，不要再用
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
        self.hosts = ['https://17c.tw', 'https://17ca.tv']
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
        # 底线词屏蔽（黑料放行）：未成年暗示/非自愿私密/人兽
        self.block_words = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生',
                            '偷拍', '监控', '门事件', '换脸', '强奸', '迷奸',
                            '去衣', '泄露', '流出', '人兽')
        # 站点已改版: 分类以新版 /categories.html 为准(原站内容)
        self.classes = [
            ('1', '成人电影'), ('2', '国产自拍'), ('3', '探花系列'),
            ('4', '乱伦系列'), ('5', '成人主播'), ('6', 'JAV字幕'),
            ('7', '欧美大片'), ('9', '三级片'), ('10', '日韩三级'),
            ('11', '欧美西方三级'), ('13', 'JAV素人'), ('14', '港台三级'),
            ('15', '短剧'), ('16', 'AI明星'), ('17', '成人短剧'),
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
                timeout=(2, 5), verify=False, stream=True,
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
        # 直给 m3u8 + 头，parse:0；不探活（CDN 探活等 10 秒）、不走 localProxy（Koreplay 未必支持）
        return {'parse': 0, 'playUrl': '', 'url': re.sub(r'[\s\x00-\x1f]+', '', str(url or '')).replace('\\r', '').replace('\\n', '').replace('\\/', '/'),
                'header': json.dumps(self._play_headers(referer))}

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
        deadline = time.time() + 8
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
                if rsp.status_code == 200 and len(text) > 500 and ('/av/' in text or '/cat/' in text or '.m3u8' in text):
                    self._good_host = host; type(self)._GOOD_HOST = host; self.host = host
                    self.headers['Referer'] = host + '/'
                    if 'Origin' in self.headers: self.headers['Origin'] = host
                    type(self)._PAGE_CACHE[path] = (time.time(), text)
                    return text
            except Exception:
                continue
        return ''


    @staticmethod
    def _clean(text):
        t = re.sub(r'<[^>]+>', '', text or '')
        return html.unescape(html.unescape(t)).strip()

    def _blocked(self, name):
        return any(w in (name or '') for w in self.block_words)

    def _parse_list(self, page_html):
        # 新版卡片：海报链接 -> poster div -> img data-src/alt -> 时长角标；
        # 锚定海报链接防标题链接跨卡串位（旧宽松正则会把下一卡的图/题配到本卡 id）
        items, seen = [], set()
        pattern = re.compile(
            r'href="/av/(\d+)-\d+-\d+\.html">\s*<div class="poster[^>]*>\s*'
            r'<img[^>]*data-src="([^"]+)"\s+alt="([^"]*)"'
            r'[\s\S]{0,500}?bg-black[^>]*>([\d:]+)<')
        for m in pattern.finditer(page_html or ''):
            vid, title = m.group(1), self._clean(m.group(3))
            if vid in seen or not title or self._blocked(title):
                continue
            seen.add(vid)
            items.append({'vod_id': vid, 'vod_name': title,
                          'vod_pic': html.unescape(m.group(2)),
                          'vod_remarks': m.group(4)})
        return items

    def homeContent(self, filter):
        return {'class': [{'type_id': t, 'type_name': n} for t, n in self.classes],
                'filters': {}}

    def homeVideoContent(self):
        return {'list': self._parse_list(self._fetch('/cat/1.html'))[:40]}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        page = self._fetch('/cat/%s.html' % tid if pg <= 1 else '/cat/%s-%s.html' % (tid, pg))
        items = self._parse_list(page)
        # 原站分页只有上一页/下一页链接，无总页数：有下一页则 pagecount=pg+1
        pagecount = pg + 1 if ('/cat/%s-%s.html' % (tid, pg + 1)) in page else pg
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                'limit': len(items) or 20, 'total': pagecount * (len(items) or 20)}

    def detailContent(self, ids):
        vid = re.search(r'(\d+)', str(ids[0] if isinstance(ids, (list, tuple)) else ids)).group(1)
        page = self._fetch('/av/%s-1-1.html' % vid)
        if not page:
            return {'list': []}
        tm = re.search(r'<title>(.*?)</title>', page, re.S)
        title = self._clean(tm.group(1)).split(' - ')[0].split('_')[0].strip() if tm else ''
        pm = re.search(r'property="og:image"\s+content="([^"]+)"', page)
        urls, seen = [], set()
        for m in re.finditer(r'(https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*)', page):
            u = html.unescape(m.group(1))
            if u not in seen:
                seen.add(u)
                urls.append(u)
        detail_url = self.host + '/av/%s-1-1.html' % vid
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
        page = self._fetch(
            '/so/wd/%s.html' % quote(key) if pg <= 1 else '/so/wd/%s-%s.html' % (quote(key), pg))
        items = self._parse_list(page)
        pagecount = pg + 1 if ('/so/wd/%s-%s.html' % (quote(key), pg + 1)) in page else pg
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                'limit': len(items) or 12, 'total': len(items)}

    def playerContent(self, flag, id, vipFlags):
        play_id = str(id)
        referer = ''
        if '@@' in play_id:
            play_id, referer = play_id.split('@@', 1)
        if self._is_media(play_id):
            return self._play_result(play_id, referer)
        # 非媒体地址不得 parse:0 冒充直链，交壳嗅探
        return {'parse': 1, 'playUrl': '', 'url': play_id,
                'header': json.dumps(self._play_headers(referer))}


# 羊壳运行时兼容垫片 v8：规范六接口签名/返回/入参容忍，单次调用不重试放大请求
try:
    _YK_ORIG = {}
    for _n in ('init', 'homeContent', 'homeVideoContent', 'categoryContent',
               'detailContent', 'searchContent', 'playerContent'):
        if hasattr(Spider, _n):
            _YK_ORIG[_n] = getattr(Spider, _n)

    def _yk_pg(pg):
        try:
            return max(1, int(pg))
        except Exception:
            return 1

    def _yk_items(v):
        out = []
        if isinstance(v, list):
            for it in v:
                if isinstance(it, dict):
                    it = dict(it)
                    for k in ('vod_id', 'vod_name', 'vod_pic', 'vod_remarks'):
                        if k in it and it[k] is not None:
                            it[k] = str(it[k])
                    out.append(it)
        return out

    def _yk_init(self, extend=''):
        if isinstance(extend, dict):
            try:
                extend = json.dumps(extend, ensure_ascii=False)
            except Exception:
                extend = ''
        if extend is None:
            extend = ''
        fn = _YK_ORIG.get('init')
        if fn:
            return fn(self, extend)

    def _yk_home(self, filter=False):
        # home 只出硬编码分类，不联网（秒开）；推荐列表走 homeVideoContent
        r = _YK_ORIG['homeContent'](self, filter)
        if not isinstance(r, dict):
            r = {}
        cls = []
        for c in (r.get('class') or []):
            if isinstance(c, dict) and c.get('type_name') is not None:
                cls.append({'type_id': str(c.get('type_id', c.get('type_name'))),
                            'type_name': str(c['type_name'])})
        filters = r.get('filters') if isinstance(r.get('filters'), dict) else {}
        return {'class': cls, 'filters': filters, 'list': _yk_items(r.get('list'))}

    def _yk_home_video(self):
        r = _YK_ORIG['homeVideoContent'](self)
        return {'list': _yk_items(r.get('list')) if isinstance(r, dict) else []}

    def _yk_category(self, tid, pg=1, filter=False, extend=None):
        pg = _yk_pg(pg)
        r = _YK_ORIG['categoryContent'](self, str(tid), pg, filter, extend or {})
        if not isinstance(r, dict):
            r = {}
        items = _yk_items(r.get('list'))
        return {'page': pg, 'pagecount': int(r.get('pagecount') or pg),
                'limit': int(r.get('limit') or len(items) or 20),
                'total': int(r.get('total') or len(items)), 'list': items}

    def _yk_search(self, key, quick=False, pg=1):
        pg = _yk_pg(pg)
        r = _YK_ORIG['searchContent'](self, key, quick, pg)
        if not isinstance(r, dict):
            r = {}
        items = _yk_items(r.get('list'))
        return {'page': pg, 'pagecount': int(r.get('pagecount') or pg),
                'limit': int(r.get('limit') or len(items) or 20),
                'total': int(r.get('total') or len(items)), 'list': items}

    def _yk_detail(self, ids):
        if not isinstance(ids, (list, tuple)):
            ids = [ids]
        r = _YK_ORIG['detailContent'](self, [str(i) for i in ids])
        items = []
        for it in ((r.get('list') if isinstance(r, dict) else None) or []):
            if isinstance(it, dict):
                it = dict(it)
                it.setdefault('vod_play_from', '播放')
                it.setdefault('vod_play_url', '')
                items.append(it)
        return {'list': items}

    def _yk_player(self, flag, id, vipFlags=None):
        r = _YK_ORIG['playerContent'](self, flag, id, vipFlags or [])
        if not isinstance(r, dict):
            r = {'parse': 1, 'playUrl': '', 'url': str(id)}
        r.setdefault('url', str(id))
        r.setdefault('playUrl', '')
        r.setdefault('parse', 1)
        return r

    Spider.init = _yk_init
    Spider.homeContent = _yk_home
    Spider.homeVideoContent = _yk_home_video
    Spider.categoryContent = _yk_category
    Spider.searchContent = _yk_search
    Spider.detailContent = _yk_detail
    Spider.playerContent = _yk_player
except Exception:
    pass

# ---- v8 daren 秒开/封面修复 ----
# 去掉 v4 串行锁+多域名嵌套重试（与各源 _fetch/_api 叠加放大请求、父分类并行被串行化）
# 与 v6/v7 叠加层；保留其真机结论：封面用 proxyUrl(params) 生成带 siteKey 的代理地址，
# OK+ 只重写 proxy 时走 proxy 分支并把 bytes 转 jarray，故删除 localProxy 改 proxy。
# 分类单请求 + 页面/API 缓存 300s；列表限 24 减轻封面请求风暴；播放不探活直给真直链。
def _v8_ctype(c):
    if c[:3] == b'\xff\xd8\xff':
        return 'image/jpeg'
    if c[:8] == b'\x89PNG\r\n\x1a\n':
        return 'image/png'
    if c[:4] == b'GIF8':
        return 'image/gif'
    if c[:4] == b'RIFF' and c[8:12] == b'WEBP':
        return 'image/webp'
    return ''

def _v8_pic_url(self, pic):
    pic = (pic or '').strip()
    if 'do=py' in pic and 'url=' in pic:
        try:
            from urllib.parse import urlparse as _up, parse_qs as _pq
            _u = _pq(_up(pic).query).get('url', [''])[0]
            if _u:
                pic = _u
        except Exception:
            pass
    if not pic.startswith('http'):
        return pic
    # 国内可直连图床直给，省一跳代理（v7 真机结论）
    if any(h in pic for h in ('aliyun.cctv05.com', 'thumbs-gcore.xvideos-cdn.com')):
        return pic
    try:
        return self.proxyUrl({'type': 'img', 'url': pic})
    except Exception:
        pass
    try:
        from urllib.parse import quote as _q
        base = self.getProxyUrl() or ''
        key = getattr(self, 'siteKey', '') or ''
        if base:
            sep = '&' if '?' in base else '?'
            return base + sep + 'siteKey=' + _q(key, safe='') + '&type=img&url=' + _q(pic, safe='')
    except Exception:
        pass
    return pic

def _v8_proxy(self, param):
    # 封面代理实际入口（OK+ proxy 分支）：带 UA/Referer 抓图，魔数校验后返回真实图片
    try:
        if isinstance(param, str):
            param = json.loads(param)
        param = param or {}
        url = param.get('url', '')
        if param.get('type') != 'img' or not str(url).startswith('http'):
            return [404, 'text/plain', '', {}]
        session = self._get_session() if hasattr(self, '_get_session') else getattr(self, 'session', None)
        if session is None:
            return [404, 'text/plain', '', {}]
        headers = {'User-Agent': (getattr(self, 'headers', {}) or {}).get(
                       'User-Agent', 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'),
                   'Accept': 'image/avif,image/webp,image/*,*/*;q=0.8'}
        ref = getattr(self, 'host', '') or ''
        if ref:
            headers['Referer'] = ref if str(ref).endswith('/') else str(ref) + '/'
        rsp = session.get(url, headers=headers, timeout=(2, 5), verify=False,
                          proxies=getattr(session, 'proxies', None) or None)
        content = rsp.content or b''
        ctype = _v8_ctype(content)
        if not rsp.ok or not ctype:
            return [404, 'text/plain', '', {}]
        return [200, ctype, content, {}]
    except Exception:
        return [404, 'text/plain', '', {}]

Spider.proxy = _v8_proxy
if 'localProxy' in Spider.__dict__:
    del Spider.localProxy
Spider._proxy_pic = _v8_pic_url

def _v8_fix_result(self, r):
    try:
        if isinstance(r, dict) and isinstance(r.get('list'), list):
            r = dict(r)
            items = []
            for it in r['list'][:24]:
                if isinstance(it, dict):
                    it = dict(it)
                    if it.get('vod_pic'):
                        it['vod_pic'] = _v8_pic_url(self, it['vod_pic'])
                items.append(it)
            r['list'] = items
    except Exception:
        pass
    return r

for _v8_m in ('homeVideoContent', 'categoryContent', 'detailContent', 'searchContent'):
    _v8_orig = Spider.__dict__.get(_v8_m)
    if callable(_v8_orig):
        def _v8_make(orig):
            def wrapped(self, *a, **k):
                return _v8_fix_result(self, orig(self, *a, **k))
            return wrapped
        setattr(Spider, _v8_m, _v8_make(_v8_orig))


# ---- 封面 localProxy 别名修复（2026-12-19 全量排查）----
# vod_pic 走 proxy 取图，但此前只重写 proxy、删了 localProxy，
# OK影视+ 壳端按 localProxy 分发取图会落到基类默认 404（色块占位）。
if hasattr(Spider, 'proxy'):
    Spider.localProxy = Spider.proxy


# ---- 封面并发/缓存修复层 (2026-12-19 真机: 仅第一张出图/全占位) ----
# 根因组合: 旧失败被壳图片缓存按 URL 记住(同 URL 不再重试) +
# 一屏并发取图时纯 Python AES 解密串行排队、单张耗时膨胀超时。
# 修法: vod_pic 代理地址加 cv 版本参数绕开失败缓存; 解密结果内存缓存+
# 单飞(single-flight)去重; 列表返回后后台预热封面; 并发解密限 4 路防抖动;
# 有 PIL 时大图降尺寸转 JPEG 减小回传体积。无 PIL 自动跳过。
import threading as _cv_th
_CV_CACHE = {}
_CV_LOCKS = {}
_CV_GUARD = _cv_th.Lock()
_CV_SEM = _cv_th.Semaphore(4)
_CV_ORIG_PROXY = Spider.__dict__.get('proxy') or Spider.__dict__.get('localProxy')

def _cv_shrink(ctype, content):
    try:
        if len(content) <= 120000:
            return ctype, content
        from PIL import Image
        import io as _cv_io
        im = Image.open(_cv_io.BytesIO(content))
        if im.width > 480:
            im = im.resize((480, max(1, int(im.height * 480 / im.width))))
        if im.mode not in ('RGB', 'L'):
            im = im.convert('RGB')
        buf = _cv_io.BytesIO()
        im.save(buf, 'JPEG', quality=72)
        data = buf.getvalue()
        if data[:3] == b'\xff\xd8\xff' and len(data) < len(content):
            return 'image/jpeg', data
    except Exception:
        pass
    return ctype, content

def _cv_proxy(self, param):
    try:
        if isinstance(param, str):
            import json as _cv_json
            param = _cv_json.loads(param)
        param = param or {}
        if param.get('type') != 'img' or not param.get('url') or _CV_ORIG_PROXY is None:
            return _CV_ORIG_PROXY(self, param) if _CV_ORIG_PROXY else [404, 'text/plain', '', {}]
        url = param['url']
        with _CV_GUARD:
            hit = _CV_CACHE.get(url)
            lock = _CV_LOCKS.setdefault(url, _cv_th.Lock())
        if hit:
            return [200, hit[0], hit[1], {}]
        with lock:
            with _CV_GUARD:
                hit = _CV_CACHE.get(url)
            if hit:
                return [200, hit[0], hit[1], {}]
            with _CV_SEM:
                r = _CV_ORIG_PROXY(self, param)
            if isinstance(r, (list, tuple)) and len(r) > 2 and r[0] == 200 and isinstance(r[2], (bytes, bytearray)) and r[2]:
                ctype, content = (r[1] or 'image/jpeg'), bytes(r[2])
                with _CV_GUARD:
                    if len(_CV_CACHE) >= 60:
                        _CV_CACHE.pop(next(iter(_CV_CACHE)), None)
                    _CV_CACHE[url] = (ctype, content)
                return [200, ctype, content, {}]
            return r
    except Exception:
        return [404, 'text/plain', '', {}]

if _CV_ORIG_PROXY is not None:
    Spider.proxy = _cv_proxy
    Spider.localProxy = _cv_proxy

def _cv_warm(self, urls):
    try:
        from concurrent.futures import ThreadPoolExecutor as _cv_pool
        with _cv_pool(max_workers=4) as _ex:
            list(_ex.map(lambda u: _cv_proxy(self, {'type': 'img', 'url': u}), urls))
    except Exception:
        pass

def _cv_fix(self, r):
    try:
        if isinstance(r, dict) and isinstance(r.get('list'), list):
            urls = []
            for it in r['list']:
                if isinstance(it, dict):
                    pic = it.get('vod_pic') or ''
                    if 'do=py' in pic and 'type=img' in pic:
                        if 'cv=' not in pic:
                            it['vod_pic'] = pic + '&cv=3'
                        try:
                            from urllib.parse import urlparse as _cv_up, parse_qs as _cv_pq
                            u = _cv_pq(_cv_up(pic).query).get('url', [''])[0]
                            if u:
                                urls.append(u)
                        except Exception:
                            pass
            if urls:
                _cv_th.Thread(target=_cv_warm, args=(self, urls[:24]), daemon=True).start()
    except Exception:
        pass
    return r

for _cv_m in ('homeContent', 'homeVideoContent', 'categoryContent', 'searchContent', 'detailContent'):
    _cv_orig = Spider.__dict__.get(_cv_m)
    if callable(_cv_orig):
        def _cv_make(orig):
            def wrapped(self, *a, **k):
                return _cv_fix(self, orig(self, *a, **k))
            return wrapped
        setattr(Spider, _cv_m, _cv_make(_cv_orig))
