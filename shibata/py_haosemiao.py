# -*- coding: utf-8 -*-
# 好色猫 py 源：MacCMS v10，国内镜像优先、多镜像轮换+诊断卡、无预取线程。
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
    _good_host = ''
    _bad_hosts = {}
    _fail_strikes = {}  # host -> 连续失败次数，两击才拉黑
    _cache = {}
    _img_cache = {}
    _img_cache_bytes = 0
    _img_fail = {}
    _session = None
    _img_session = None
    _lock = threading.Lock()
    _img_sem = threading.BoundedSemaphore(4)  # 封面限流，防洪流饿死分类请求
    _last_diag = []
    # 永久入口 pov.haosemao.buzz 发布的主站镜像（2026-12-22 实测）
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

    def getName(self):
        return '好色猫'

    @staticmethod
    def _make_headers(host):
        return {'User-Agent': 'Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36',
                'Referer': host + '/', 'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                'sec-ch-ua': '"Chromium";v="120", "Android WebView";v="120"',
                'sec-ch-ua-mobile': '?1', 'sec-ch-ua-platform': '"Android"',
                'Sec-Fetch-Dest': 'document', 'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'same-origin', 'Upgrade-Insecure-Requests': '1'}

    def init(self, extend=''):
        ext = extend
        try:
            if isinstance(ext, dict):
                ext = ext.get('host') or ext.get('url') or ''
            ext = str(ext or '').strip()
            if ext.startswith('{'):
                ext = str(json.loads(ext).get('host') or '')
            if ext and not ext.startswith('http'):
                ext = 'https://' + ext
            if ext:
                p = urlparse(ext)
                ext = p.scheme + '://' + p.netloc
                self.hosts = [ext] + [h for h in self._default_hosts if h != ext]
                self.host = ext
        except Exception:
            pass
        if Spider._good_host:
            self.host = Spider._good_host
        self.headers = self._make_headers(self.host)

    @staticmethod
    def _make_session(pool_maxsize):
        import requests
        from requests.adapters import HTTPAdapter
        session = requests.Session()
        adapter = HTTPAdapter(pool_connections=10, pool_maxsize=pool_maxsize,
                              max_retries=0, pool_block=False)
        session.mount('https://', adapter)
        session.mount('http://', adapter)
        return session

    def _get_session(self):
        if Spider._session is None:
            with Spider._lock:
                if Spider._session is None:
                    Spider._session = self._make_session(10)
        return Spider._session

    def _get_img_session(self):
        # 封面专用连接池，与页面请求分离
        if Spider._img_session is None:
            with Spider._lock:
                if Spider._img_session is None:
                    Spider._img_session = self._make_session(6)
        return Spider._img_session

    def _ordered_hosts(self):
        now = time.time()
        hosts = list(self.hosts)
        if Spider._good_host in hosts:
            hosts.remove(Spider._good_host)
            hosts.insert(0, Spider._good_host)
        hosts.sort(key=lambda h: 1 if Spider._bad_hosts.get(h, 0) > now else 0)
        if Spider._good_host in hosts:  # 好域名永远第一重试
            hosts.remove(Spider._good_host)
            hosts.insert(0, Spider._good_host)
        return hosts

    def _fetch(self, path):
        hit = Spider._cache.get(path)
        if hit and time.time() - hit[0] < 1800:
            return hit[1]
        if hit and time.time() - hit[0] < 7200 and '/vod/show/' in path:
            return hit[1]  # 分类旧页先返秒开
        session = self._get_session()
        # 有过期缓存兜底时短时限快试；无缓存给足国内慢链路时间
        deadline = time.time() + (4 if hit else 8)
        diag = []
        hosts = self._ordered_hosts()
        queue = list(hosts)
        retried = False
        while queue:
            host = queue.pop(0)
            rem = deadline - time.time()
            if rem < 1:
                diag.append('总时限已到')
                break
            first = host == hosts[0]
            try:
                # 连接超时 1s 对国内链路太紧（TCP+TLS 常超 1s）；首选/可用
                # 域名给 2.5/4s，后备镜像 1.5/3s 快速轮换
                r = session.get(host + path, headers=dict(self.headers, Referer=host + '/'),
                                timeout=(min(2.5 if first else 1.5, rem),
                                         max(0.8, min(4.0 if first else 3.0, rem - 0.3))),
                                verify=False, stream=True)
                chunks, size = [], 0
                for c in r.iter_content(65536):
                    if c:
                        chunks.append(c)
                        size += len(c)
                    if time.time() > deadline or size > 1500000:
                        break
                status = r.status_code
                r.close()
                text = b''.join(chunks).decode('utf-8', 'ignore')
                low = text[:4000].lower()
                if not (status == 200 and len(text) > 500 and
                        'just a moment' not in low and 'checkpoint' not in low and
                        ('/vod/play/id/' in text or 'player_aaaa' in text)):
                    raise ValueError('HTTP%s/%dB' % (status, len(text)))
                Spider._good_host = host
                Spider._bad_hosts.pop(host, None)
                Spider._fail_strikes.pop(host, None)
                Spider._cache[path] = (time.time(), text)
                if len(Spider._cache) > 240:
                    for k in sorted(Spider._cache,
                                    key=lambda k: Spider._cache[k][0])[:40]:
                        Spider._cache.pop(k, None)
                self.host = host
                return text
            except Exception as e:
                # 两击才拉黑 15s、不清可用域名：一次瞬时超时不放逐
                # 好域名，否则后续分类串行试全部镜像烧时限
                strikes = Spider._fail_strikes.get(host, 0) + 1
                Spider._fail_strikes[host] = strikes
                if strikes >= 2:
                    Spider._bad_hosts[host] = time.time() + 15
                diag.append('%s:%s' % (urlparse(host).netloc,
                                       str(e)[:40] or type(e).__name__))
            if host == hosts[0] and not retried and deadline - time.time() > 2:
                # 好域名抖动立即原地重试，不先串行试 3 个死镜像
                # （旧版每类 5 次尝试 6.6s）
                retried = True
                queue.insert(0, host)
                diag.append('立即重试好域名')
            elif not queue and not retried and hosts and deadline - time.time() > 2:
                # 全镜像一轮失败后重试最佳域名一次（瞬时抖动/陈旧连接）
                retried = True
                queue = [hosts[0]]
                diag.append('重试最佳镜像')
        Spider._last_diag = diag
        return hit[1] if hit else ''

    def _pic(self, pic):
        pic = html.unescape((pic or '').strip())
        if not pic.startswith('http'):
            return pic
        try:
            return self.proxyUrl({'type': 'img', 'url': pic})
        except Exception:
            return pic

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
        return [{'vod_id': 'diag', 'vod_name': '诊断：镜像全挂 ' + ';'.join(Spider._last_diag[:4]),
                 'vod_pic': '', 'vod_remarks': '诊断卡'}]

    def homeContent(self, filter=False):
        return {'class': [{'type_id': t, 'type_name': n} for t, n in self.classes],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        items = self._parse_list(self._fetch('/'))
        return {'list': items or self._diag_card()}

    def categoryContent(self, tid, pg, filter=False, extend=None):
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        page = self._fetch('/index.php/vod/show/id/%s/page/%d.html' % (tid, pg))
        items = self._parse_list(page)
        pages = [int(x) for x in re.findall(r'/page/(\d+)\.html', page or '')]
        pagecount = max(pages) if pages else pg
        if not items:
            items = self._diag_card()
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                'limit': len(items), 'total': pagecount * max(len(items), 1)}

    def _detail(self, vid):
        page = self._fetch('/index.php/vod/play/id/%s/sid/1/nid/1.html' % vid)
        m = re.search(r'player_aaaa\s*=\s*(\{.*?\})\s*</script>', page or '', re.S)
        url = ''
        if m:
            try:
                url = json.loads(m.group(1)).get('url') or ''
            except Exception:
                url = ''
        title = ''
        tm = re.search(r'<h1[^>]*>([^<]+)</h1>', page or '')
        if tm:
            title = html.unescape(tm.group(1)).strip()
        if not title:
            am = re.search(r'<img src="[^"]+" alt="([^"]+)"', page or '')
            title = html.unescape(am.group(1)).strip() if am else '好色猫'
        pm = re.search(r'property="og:image"\s+content="([^"]+)"', page or '') or re.search(r'<img[^>]+(?:data-src|src)="(https?://[^"]+\.(?:jpg|png|webp)[^"]*)"', page or '')
        pic = html.unescape(pm.group(1)) if pm else ''
        return title, pic, url

    def detailContent(self, ids=None):
        vid = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        title, pic, url = self._detail(vid)
        # 直链直接进播放ID，playerContent 秒出、不再回抓详情页/探测
        play = '播放$' + (url if url and '$' not in url and '#' not in url else vid) if url else '诊断$diag'
        return {'list': [{'vod_id': vid, 'vod_name': title,
                           'vod_pic': self._pic(pic),
                           'vod_play_from': '好色猫', 'vod_play_url': play,
                           'vod_remarks': '' if url else '诊断：无直链 ' + ';'.join(Spider._last_diag[:3])}]}

    def searchContent(self, key, quick=False, pg=1):
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        path = '/index.php/vod/search/wd/%s.html' % quote(str(key))
        if pg > 1:
            path = '/index.php/vod/search/page/%d/wd/%s.html' % (pg, quote(str(key)))
        items = self._parse_list(self._fetch(path))
        return {'list': items or self._diag_card(), 'page': pg,
                'pagecount': pg + (1 if items else 0), 'limit': len(items),
                'total': len(items)}

    def playerContent(self, flag, id, vipFlags=None):
        play_id = str(id or '')
        if play_id.startswith('http') and ('.m3u8' in play_id or '.mp4' in play_id):
            return {'parse': 0, 'playUrl': '', 'url': play_id,
                    'header': json.dumps(dict(self.headers, Referer=self.host + '/'))}
        title, pic, url = self._detail(play_id)
        if url:
            return {'parse': 0, 'playUrl': '', 'url': url,
                    'header': json.dumps(dict(self.headers, Referer=self.host + '/'))}
        return {'parse': 1, 'playUrl': '', 'url': self.host + '/index.php/vod/play/id/%s/sid/1/nid/1.html' % play_id,
                'header': json.dumps(self.headers)}

    def localProxy(self, param):
        if not Spider._img_sem.acquire(timeout=1):
            return [404, 'text/plain', b'', {}]
        try:
            url = param.get('url') if isinstance(param, dict) else ''
            if not url:
                return [404, 'text/plain', b'', {}]
            _p = urlparse(url)
            _key = _p.scheme + '://' + _p.netloc + _p.path
            with Spider._lock:
                _hit = Spider._img_cache.get(_key)
                if _hit and time.time() - _hit[0] < 1800:
                    return [200, _hit[1], _hit[2], {}]
                if time.time() - Spider._img_fail.get(_key, 0) < 8:
                    return [404, 'text/plain', b'', {}]
            deadline = time.time() + 6
            r = self._get_img_session().get(
                url, headers=dict(self.headers, Referer=self.host + '/'),
                timeout=(2, 4), verify=False, stream=True)
            chunks, size = [], 0
            for c in r.iter_content(65536):
                if c:
                    chunks.append(c)
                    size += len(c)
                if size > 3000000 or time.time() > deadline:
                    break
            status, ctype = r.status_code, r.headers.get('Content-Type') or 'image/jpeg'
            r.close()
            content = b''.join(chunks)
            if status == 200 and content:
                with Spider._lock:
                    _old = Spider._img_cache.pop(_key, None)
                    if _old:
                        Spider._img_cache_bytes -= len(_old[2])
                    Spider._img_cache[_key] = (time.time(), ctype, content)
                    Spider._img_cache_bytes += len(content)
                    while (len(Spider._img_cache) > 240
                           or Spider._img_cache_bytes > 32 * 1024 * 1024):
                        _k = next(iter(Spider._img_cache))
                        Spider._img_cache_bytes -= len(
                            Spider._img_cache.pop(_k)[2])
            elif status != 200:
                with Spider._lock:
                    Spider._img_fail[_key] = time.time()
            return [status, ctype, content, {}]
        except Exception:
            return [404, 'text/plain', b'', {}]
        finally:
            Spider._img_sem.release()

    def isVideoFormat(self, url):
        return '.m3u8' in str(url) or '.mp4' in str(url)

    def manualVideoCheck(self):
        return False

    def getDependence(self):
        return []
    def action(self, *args):
        return None
    def destroy(self):
        pass
