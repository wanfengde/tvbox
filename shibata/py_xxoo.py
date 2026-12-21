# -*- coding: utf-8 -*-
# XXOO视频 - TVBox/影视仓 Python 爬虫源（T4）
# 真站实测（2026-12-21，xxoo360.com，地址发布页 /cn/home 永久地址同此域，
# 未发现国内镜像域名；www 子域同站可用，作备用域名）：
#   分类 /cn/{slug}?page=N（每页 12 条，页内「第 X / Y 页」为真实总页数）
#   详情 /cn/video/{id}（#vod-player 的 data-url 为明文 m3u8，无 token；
#         poster 属性为真实封面，og:image 是通用占位图不可用）
#   搜索 /?q=关键词（&page=N 翻页，只有下一页链接，无总页数）
#   封面 img.eracdn.com 为 AES-CBC 加密 JPEG（魔数非 ffd8），
#         key/iv 在页面 image-loader.js 标签的 data-key/data-iv（hex），
#         必须走 localProxy 解密后直出不显示。
#   播放 CDN 多家轮换：jpxm3u8.com / senlin2026.com 本机实测主清单、
#         子清单、AES-128 key、ts 分片均 200；bf4.qrtuv.com 对本机
#         美国机房出口 403（8 种请求头、bf3/bf4、http/https 全 403，
#         openresty，疑似按 IP/地区拦截），国内网络未验证。
#         playerContent 点击时实时解析 + 真直链门禁探测，探测过才
#         parse:0，未过交壳嗅探（parse:1），不冒充直链。
# 请求层照 adult fetch 模式：总时限 6 秒、单请求 timeout(1, 2.5)、
# stream 读取限 1.5MB、30 分钟缓存、坏域名类级拉黑 60 秒降序后试、
# 类级记住可用域名优先；ext 域名排第一。
# ext 示例："https://xxoo360.com"，或 {"host": "https://镜像"} /
# {"hosts": ["https://镜像1", "https://镜像2"], "cookie": ""}
# 成人站点，仅供成年用户在当地法律允许的范围内使用。
import html
import json
import re
import sys
import threading
import time
from urllib.parse import quote, urljoin, urlparse

sys.path.append('..')
from base.spider import Spider


_AD_RE = re.compile(
    r'(广告|推广|棋牌|博彩|赌场|彩票|开户|注册送|下载APP|下载app|官方网址'
    r'|最新地址|防走失|点击进入|福利群|加微信|加QQ|telegram|电报群)', re.I)

# 导航分类全量（2026-12-21 逐类实测：以下 57 类均有数据；
# HEYZO/SIRO/LUXU/GANA/PRESTIGE PREMIUM/S-CUTE/ARA 实测为空，已剔除）
_CATEGORIES = [
    ('guochan', '国产AV'), ('guochantanhua', '国产探花'),
    ('guochanluanlun', '国产乱伦'), ('guochanzhubo', '国产主播'),
    ('chiguaheiliao', '吃瓜黑料'), ('xueshengxiaoyuan', '学生校园'),
    ('guochanzipai', '国产自拍'), ('guochantoupai', '国产偷拍'),
    ('guochanwanghong', '国产网红'), ('guochanhuwai', '国产户外'),
    ('ntr', 'NTR绿帽'), ('sm', 'SM虐待'),
    ('mijianqiangjian', '迷奸强奸'), ('chuanmeijigou', '传媒机构'),
    ('madouchuanmei', '麻豆传媒'), ('tangxinchuanmei', '糖心传媒'),
    ('jingdongyingye', '精东影业'), ('mitaochuanmei', '蜜桃传媒'),
    ('guodongchuanmei', '果冻传媒'), ('xingkongwuxian', '星空无限'),
    ('SAguojichuanmei', 'SA国际传媒'), ('xingshijie', '性世界'),
    ('tianmeichuanmei', '天美传媒'), ('huangjiahuaren', '皇家华人'),
    ('koukouchuanmei', '扣扣传媒'), ('91chuanmei', '91传媒'),
    ('xingbachuanmei', '杏吧传媒'), ('qidianchuanmei', '起点传媒'),
    ('huluyingye', '葫芦影业'), ('dubianchuanmei', '渡边传媒'),
    ('lebochuanmei', '乐播传媒'), ('qitapianshang', '其他片商'),
    ('riben', '日本AV'), ('luolishaonv', '萝莉少女'),
    ('zhifusiwa', '制服丝袜'), ('koujiaoyanshe', '口交颜射'),
    ('jurumeiru', '巨乳美乳'), ('renqishunv', '人妻熟女'),
    ('qiangjianluanlun', '强奸乱伦'), ('qirulingru', '欺辱凌辱'),
    ('ribenjingpin', '日本精品'), ('ribenyouma', '日本有码'),
    ('gaoqingyouma', '高清有码'), ('oumei', '欧美'),
    ('zhongwenzimu', '中文字幕'), ('chinese-subtitle', '中文字幕大全'),
    ('gaoqingwuma', '高清无码'), ('dongman', '动漫'),
    ('lifanzhongzi', '里番中字'), ('juqingdongman', '剧情动漫'),
    ('3Ddongman', '3D动漫'), ('wuma', '无码'),
    ('FC2', 'FC2'), ('tokyohot', '东京热'),
    ('1pondo', '一本道'), ('uncensored-leak', '无码流出'),
    ('suren', '素人'),
]


class Spider(Spider):
    # 类级状态（壳子每次新建实例也保留）：可用域名 / 坏域名拉黑到期 /
    # 页面缓存 / 共享会话 / 封面解密 key-iv
    _good_host = ''
    _bad_hosts = {}          # host -> 拉黑到期时间戳（60 秒）
    _shared_cache = {}       # path -> (时间戳, html)，30 分钟
    _shared_session = None
    _img_key_iv = None       # (key_bytes, iv_bytes)，页面 data-key/data-iv
    _lock = threading.Lock()
    _default_hosts = ['https://xxoo360.com', 'https://www.xxoo360.com']
    # 实测兜底 key/iv（hex）；页面里能解析到新的以页面为准
    _fallback_key_iv = ('f8156c827d7157bac470d6b620eb7211',
                        'ea30d1e7ec9b32f1c3393d2e1cb9e02f')

    def getName(self):
        return 'XXOO'

    @staticmethod
    def _norm_host(value):
        host = str(value or '').strip().rstrip('/')
        if not host or ' ' in host:
            return ''
        if not host.startswith(('http://', 'https://')):
            if '.' not in host.split('/')[0]:
                return ''
            host = 'https://' + host
        p = urlparse(host)
        if p.scheme not in ('http', 'https') or '.' not in p.netloc:
            return ''
        return p.scheme + '://' + p.netloc

    def init(self, extend=''):
        ext_hosts, cookie = [], ''
        try:
            cfg = None
            if isinstance(extend, dict):
                cfg = extend
            elif isinstance(extend, (list, tuple)):
                ext_hosts = list(extend)
            elif isinstance(extend, str):
                text = extend.strip()
                if text.startswith('{'):
                    cfg = json.loads(text)
                elif text.startswith('['):
                    ext_hosts = json.loads(text)
                elif text:
                    ext_hosts = [text]
            if isinstance(cfg, dict):
                hosts = cfg.get('hosts') or cfg.get('host') \
                    or cfg.get('url') or cfg.get('ext') or ''
                if isinstance(hosts, str):
                    hosts = hosts.strip()
                    if hosts.startswith('['):
                        hosts = json.loads(hosts)
                    elif hosts:
                        hosts = [h for h in re.split(r'[\s,;]+', hosts) if h]
                    else:
                        hosts = []
                ext_hosts = list(hosts or [])
                cookie = str(cfg.get('cookie') or '')
        except Exception:
            ext_hosts, cookie = [], ''
        # ext 域名排第一，默认域名在后兜底（去重保序）
        ordered = []
        for value in ext_hosts + list(self._default_hosts):
            host = self._norm_host(value)
            if host and host not in ordered:
                ordered.append(host)
        self.hosts = ordered or list(self._default_hosts)
        self.host = self.hosts[0]
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13; Pixel 7) '
                          'AppleWebKit/537.36 (KHTML, like Gecko) '
                          'Chrome/120.0.0.0 Mobile Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;'
                      'q=0.9,image/avif,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'identity',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'same-origin',
            'Sec-Fetch-User': '?1',
            'sec-ch-ua': '"Chromium";v="120", "Google Chrome";v="120", '
                         '"Android WebView";v="120"',
            'sec-ch-ua-mobile': '?1',
            'sec-ch-ua-platform': '"Android"',
            'Referer': self.host + '/',
        }
        if cookie:
            self.headers['Cookie'] = cookie
        self.session = self._get_session()

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(m3u8|mp4)(\?|$)', str(url or ''), re.I))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    def _get_session(self):
        session = getattr(self, 'session', None)
        if session is None:
            try:
                import requests
                with Spider._lock:
                    if Spider._shared_session is None:
                        Spider._shared_session = requests.Session()
                session = Spider._shared_session
            except Exception:
                session = None
            self.session = session
        return session

    def _fetch(self, path):
        # adult fetch 模式：总时限 6 秒、timeout(1, 2.5)、stream 限
        # 1.5MB、30 分钟缓存、坏域名 60 秒拉黑（降序后试）、类级记住
        # 可用域名优先（ext 在 init 已排第一，此处不覆盖 ext 顺序时
        # 仍允许已验证可用域名提前，避免 ext 域名已死时反复超时）。
        if path.startswith('http'):
            p = urlparse(path)
            path = p.path + (('?' + p.query) if p.query else '')
        if not path.startswith('/'):
            path = '/' + path
        with Spider._lock:
            hit = Spider._shared_cache.get(path)
        if hit and time.time() - hit[0] < 1800:
            return hit[1]
        session = self._get_session()
        if session is None:
            return hit[1] if hit else ''
        hosts = list(self.hosts)
        with Spider._lock:
            good = Spider._good_host
            bad = dict(Spider._bad_hosts)
        if good in hosts:
            hosts.remove(good)
            hosts.insert(0, good)
        now = time.time()
        hosts.sort(key=lambda h: 1 if bad.get(h, 0) > now else 0)
        deadline = time.time() + 6
        for host in hosts:
            rem = deadline - time.time()
            if rem < 1:
                break
            try:
                rsp = session.get(
                    host + path,
                    headers=dict(self.headers, Referer=host + '/'),
                    timeout=(1, max(0.8, min(2.5, rem - 0.5))),
                    verify=False, stream=True,
                    proxies=session.proxies or None)
                chunks, size = [], 0
                try:
                    for chunk in rsp.iter_content(65536):
                        if chunk:
                            chunks.append(chunk)
                            size += len(chunk)
                        if time.time() > deadline or size > 1500000:
                            break
                finally:
                    rsp.close()
                text = b''.join(chunks).decode('utf-8', 'ignore')
                low = text[:4000].lower()
                if not (rsp.status_code == 200 and len(text) > 500
                        and 'just a moment' not in low
                        and 'cf-challenge' not in low
                        and 'attention required' not in low
                        and ('/cn/video/' in text or 'm3u8' in text
                             or 'xxoo' in low)):
                    raise ValueError('bad page')
                with Spider._lock:
                    Spider._good_host = host
                    Spider._bad_hosts.pop(host, None)
                    Spider._shared_cache[path] = (time.time(), text)
                self.host = host
                self._remember_img_key(text)
                return text
            except Exception:
                with Spider._lock:
                    Spider._bad_hosts[host] = time.time() + 60
                    if Spider._good_host == host:
                        Spider._good_host = ''
        return hit[1] if hit else ''

    def _remember_img_key(self, page):
        m = re.search(r'data-key="([0-9a-fA-F]{32})"\s+'
                      r'data-iv="([0-9a-fA-F]{32})"', page or '')
        if m:
            with Spider._lock:
                Spider._img_key_iv = (bytes.fromhex(m.group(1)),
                                      bytes.fromhex(m.group(2)))

    def _get_img_key_iv(self):
        with Spider._lock:
            pair = Spider._img_key_iv
        if pair:
            return pair
        key_hex, iv_hex = self._fallback_key_iv
        return bytes.fromhex(key_hex), bytes.fromhex(iv_hex)

    def _proxy_pic(self, pic):
        # 封面为 AES-CBC 加密内容，直出不显示，走 localProxy 解密
        if not (pic or '').startswith('http'):
            return pic or ''
        try:
            proxy = self.getProxyUrl()
        except Exception:
            proxy = ''
        if proxy:
            return proxy + '&type=img&url=' + quote(pic, safe='')
        return pic

    def _decrypt_img(self, data):
        if not data:
            return None
        if data[:3] == b'\xff\xd8\xff' or data[:8] == b'\x89PNG\r\n\x1a\n' \
                or data[:4] == b'GIF8' or data[:4] == b'RIFF':
            return data
        key, iv = self._get_img_key_iv()
        try:
            try:
                from Crypto.Cipher import AES
                dec = AES.new(key, AES.MODE_CBC, iv).decrypt(data)
            except ImportError:
                try:
                    from cryptography.hazmat.primitives.ciphers import (
                        Cipher, algorithms, modes)
                    d = Cipher(algorithms.AES(key),
                               modes.CBC(iv)).decryptor()
                    dec = d.update(data) + d.finalize()
                except ImportError:
                    return None
        except Exception:
            return None
        if dec[:3] == b'\xff\xd8\xff':
            end = dec.rfind(b'\xff\xd9')
            return dec[:end + 2] if end != -1 else dec
        if dec[:8] == b'\x89PNG\r\n\x1a\n' or dec[:4] == b'GIF8' \
                or dec[:4] == b'RIFF':
            pad = dec[-1]
            return dec[:-pad] if 0 < pad <= 16 else dec
        return None

    def _clean(self, text):
        return re.sub(r'\s+', ' ', html.unescape(str(text or ''))).strip()

    def _parse_list(self, page):
        items, seen = [], set()
        page = page or ''
        # 一级：卡片结构（id/封面/标题/时长同卡片配对，不按序号猜；
        # 个别卡片无时长 span、无封面图，逐字段容错不丢整条）
        for card in page.split('thumbnail group')[1:]:
            try:
                m = re.search(r'/cn/video/(\d+)', card)
                if not m:
                    continue
                vid = m.group(1)
                pic_m = re.search(r'data-src="([^"]+)"', card)
                pic = html.unescape(pic_m.group(1)) if pic_m else ''
                title_m = re.search(r'alt="([^"]*)"', card)
                title = self._clean(title_m.group(1)) if title_m else ''
                if not title:
                    title_m = re.search(
                        r'/cn/video/%s"[^>]*>([^<]+)</a>' % vid, card)
                    title = self._clean(title_m.group(1)) if title_m else ''
                dur_m = re.search(
                    r'bg-gray-800/75[^>]*>([^<]+)</span>', card)
                duration = self._clean(dur_m.group(1)) if dur_m else ''
            except Exception:
                continue
            if not title or vid in seen or _AD_RE.search(title):
                continue
            seen.add(vid)
            items.append({
                'vod_id': vid,
                'vod_name': title,
                'vod_pic': self._proxy_pic(pic),
                'vod_remarks': duration,
            })
        if items:
            return items
        # 二级：JSON-LD ItemList（封面按 eracdn 出现顺序配对）
        pics = re.findall(
            r'(?:src|data-src)="(https://img\.eracdn\.com/[^"]+)"', page)
        entries = []
        for m in re.finditer(
                r'<script type="application/ld\+json">(.*?)</script>',
                page, re.S):
            try:
                data = json.loads(m.group(1))
            except Exception:
                continue
            main = data.get('mainEntity') or {}
            for el in main.get('itemListElement') or []:
                vid = re.search(r'/cn/video/(\d+)', el.get('url', ''))
                if vid:
                    entries.append((vid.group(1), el.get('name', '')))
        for i, (vid, title) in enumerate(entries):
            title = self._clean(title)
            if not title or vid in seen or _AD_RE.search(title):
                continue
            seen.add(vid)
            items.append({
                'vod_id': vid,
                'vod_name': title,
                'vod_pic': self._proxy_pic(pics[i]) if i < len(pics) else '',
                'vod_remarks': '',
            })
        return items

    def homeContent(self, filter):
        # filter 参数本源不使用（无筛选配置）；秒回分类不抓网络，
        # 防壳子首页超时报无数据，推荐列表走 homeVideoContent。
        return {'class': [{'type_id': tid, 'type_name': name}
                          for tid, name in _CATEGORIES],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        return {'list': self._parse_list(self._fetch('/cn/guochan?page=1'))}

    def categoryContent(self, tid, pg, filter, extend):
        # filter/extend 本源不使用（分类无筛选维度，排序走站点默认）
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        page = self._fetch('/cn/%s?page=%d' % (tid, pg))
        items = self._parse_list(page)
        m = re.search(r'第\s*\d+\s*/\s*(\d+)\s*页', page or '')
        pagecount = int(m.group(1)) if m else pg
        if items and pagecount < pg:
            pagecount = pg
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                'limit': len(items) or 12,
                'total': pagecount * (len(items) or 12) if items else 0}

    def _detail_one(self, vid):
        page = self._fetch('/cn/video/' + vid)
        title = ''
        m = re.search(r'property="og:title" content="([^"]+)"', page or '')
        if m:
            title = self._clean(m.group(1)).split(' - XXOO')[0].strip()
        if not title:
            m = re.search(r'<title>([^<]+)</title>', page or '')
            if m:
                title = self._clean(m.group(1)).split(' - XXOO')[0].strip()
        # poster 为真实封面；og:image 是通用占位图，只作最后兜底
        pic = ''
        m = re.search(r'(?:data-poster|poster)="([^"]+)"', page or '')
        if m:
            pic = html.unescape(m.group(1))
        if not pic:
            m = re.search(r'property="og:image" content="([^"]+)"',
                          page or '')
            if m and 'video-poster' not in m.group(1):
                pic = m.group(1)
        desc = ''
        m = re.search(r'property="og:description" content="([^"]+)"',
                      page or '')
        if m:
            desc = self._clean(m.group(1))
        return {
            'vod_id': vid,
            'vod_name': title or vid,
            'vod_pic': self._proxy_pic(pic),
            'vod_remarks': '',
            'vod_content': desc,
            'vod_play_from': 'XXOO',
            'vod_play_url': '播放$' + vid,
        }

    def detailContent(self, ids):
        if isinstance(ids, (list, tuple)):
            id_list = [str(i) for i in ids if str(i).strip()]
        else:
            id_list = [str(ids)] if str(ids).strip() else []
        return {'list': [self._detail_one(vid) for vid in id_list]}

    def searchContent(self, key, quick, pg=1):
        # quick 参数本源不使用（站点搜索无快速/完整之分）
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        path = '/?q=' + quote(str(key))
        if pg > 1:
            path += '&page=%d' % pg
        page = self._fetch(path)
        items = self._parse_list(page)
        # 搜索页只有下一页链接、无总页数：有 page=pg+1 才报还有下一页
        has_next = bool(items) and ('page=%d' % (pg + 1)) in (page or '')
        pagecount = pg + 1 if has_next else pg
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                'limit': len(items) or 12,
                'total': pagecount * (len(items) or 12) if items else 0}

    def _is_media(self, url):
        p = urlparse(str(url or ''))
        return p.scheme in ('http', 'https') and bool(
            re.search(r'\.(?:m3u8|mp4)(?:$|[?#])', p.path, re.I))

    def _probe_media(self, url, referer):
        # 真直链门禁：m3u8 必须返回 #EXTM3U，mp4 必须为视频响应/ftyp
        if not self._is_media(url):
            return ''
        session = self._get_session()
        if session is None:
            return ''
        try:
            rsp = session.get(
                url,
                headers={'User-Agent': self.headers['User-Agent'],
                         'Referer': referer,
                         'Origin': self.host,
                         'Accept': '*/*',
                         'Range': 'bytes=0-4095'},
                timeout=(2, 2), verify=False, stream=True,
                proxies=session.proxies or None)
            data = next(rsp.iter_content(4096), b'')
            ctype = rsp.headers.get('Content-Type', '').lower()
            final = rsp.url
            rsp.close()
            if not rsp.ok:
                return ''
            if re.search(r'\.m3u8(?:$|[?#])', urlparse(final).path, re.I):
                return final if b'#EXTM3U' in data else ''
            return final if ('video/' in ctype or b'ftyp' in data[4:12]) \
                else ''
        except Exception:
            return ''

    def playerContent(self, flag, id, vipFlags):
        # flag/vipFlags 本源不使用（单线路 XXOO，无 VIP 线路之分）；
        # 点击时实时解析详情页 data-url，不预缓存播放地址。
        vid = str(id or '').strip()
        referer = self.host + '/cn/video/' + vid
        url = vid if self._is_media(vid) else ''
        if not url:
            page = self._fetch('/cn/video/' + vid)
            m = re.search(r'id="vod-player"[^>]*data-url="([^"]+)"',
                          page or '')
            if not m:
                m = re.search(r'data-url="(https?://[^"]+\.m3u8[^"]*)"',
                              page or '')
            if not m:
                m = re.search(r'https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*',
                              page or '')
            url = html.unescape(m.group(1) if m and m.groups()
                                else (m.group(0) if m else ''))
        header = json.dumps({
            'User-Agent': self.headers['User-Agent'],
            'Referer': referer,
            'Origin': self.host})
        verified = self._probe_media(url, referer) if url else ''
        if verified:
            return {'parse': 0, 'playUrl': '', 'url': verified,
                    'header': header}
        # 未通过真直链门禁（如 CDN 按地区拦截探测请求）：不冒充直链，
        # 交壳嗅探同一地址；localProxy 与播放器同出口 IP，绕不过地区
        # 拦截，故此处不走代理改写。
        return {'parse': 1, 'playUrl': '', 'url': url, 'header': header}

    def localProxy(self, param):
        try:
            param = param or {}
            ptype = param.get('type', '')
            url = param.get('url', '')
            if ptype not in ('img', 'hls', 'ts', 'key') or not url:
                return [404, 'text/plain', '', {}]
            session = self._get_session()
            if session is None:
                return [404, 'text/plain', '', {}]
            rsp = session.get(
                url,
                headers={'User-Agent': self.headers['User-Agent'],
                         'Referer': self.host + '/',
                         'Origin': self.host},
                timeout=(5, 15), verify=False,
                proxies=session.proxies or None)
            content = rsp.content or b''
            if rsp.status_code != 200 or not content:
                return [404, 'text/plain', '', {}]
            if ptype == 'img':
                content = self._decrypt_img(content) or b''
                if not content:
                    return [404, 'text/plain', '', {}]
                ctype = 'image/jpeg'
                if content[:8] == b'\x89PNG\r\n\x1a\n':
                    ctype = 'image/png'
                elif content[:4] == b'GIF8':
                    ctype = 'image/gif'
                elif content[:4] == b'RIFF' and content[8:12] == b'WEBP':
                    ctype = 'image/webp'
                return [200, ctype, content, {}]
            if ptype == 'hls':
                # 重写清单：KEY URI 与分片行包回 localProxy，其余行不动
                try:
                    proxy = self.getProxyUrl()
                except Exception:
                    proxy = ''
                if not proxy:
                    return [200, 'application/vnd.apple.mpegurl',
                            content, {}]
                lines = []
                for line in content.decode('utf-8', 'ignore').splitlines():
                    if line.startswith('#EXT-X-KEY') and 'URI="' in line:
                        line = re.sub(
                            r'URI="([^"]+)"',
                            lambda mm: 'URI="%s&type=key&url=%s"' % (
                                proxy,
                                quote(urljoin(url, mm.group(1)), safe='')),
                            line)
                    elif line.strip() and not line.startswith('#'):
                        line = '%s&type=ts&url=%s' % (
                            proxy, quote(urljoin(url, line.strip()),
                                         safe=''))
                    lines.append(line)
                return [200, 'application/vnd.apple.mpegurl',
                        '\n'.join(lines).encode('utf-8'), {}]
            ctype = rsp.headers.get('Content-Type',
                                    'application/octet-stream')
            return [200, ctype, content, {}]
        except Exception:
            return [404, 'text/plain', '', {}]
