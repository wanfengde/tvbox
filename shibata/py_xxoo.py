# -*- coding: utf-8 -*-
# XXOO视频 - TVBox/影视仓 Python 爬虫源（T4）
# 国内镜像优先（2026-12-21 用户提供 hexi-bqal-xleq.xxxooav-108.com/xxoo，
# MacCMS 结构实测：/show/{id}/page/N 分类 50条/页、/voddetail/{id}/ 详情、
# /v/{id}-{线路}-1/ 播放页 player_aaaa 明文 m3u8 双线路、/s/?wd= 搜索、
# 封面直链 jpg；xxoo360.com 旧结构 /cn/ 作兜底镜像）：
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
#         playerContent 点击时实时解析明文 m3u8 直接 parse:0，
#         不做播放前探测（2026-12-22 删除 _probe_media）；解析
#         不到直链才交壳嗅探播放页（parse:1），不冒充直链。
# 2026-12-21 性能修复：封面原图 160KB~1.7MB 无缩略图变体（实测
#   ?w=/thumb/cdn-cgi 等均无效），纯 Python 解密手机单张最长约 7 秒，
#   12 张并发被 GIL 串行化超壳图片超时致无封面。修复：解密表缓存 +
#   优化循环 + 原生 AES 优先（Crypto/Cryptodome/cryptography/
#   javax.crypto）、解密图类级缓存（32MB LRU）、大图 PIL 缩至 540 宽、
#   图片超时 (2,6) 流式限 3MB、页面改 gzip（原 identity 慢约 3 倍）、
#   详情缓存播放地址。
# 多镜像轮换：ext 域名 > 已验证可用 > 默认双域名 > 页面发现的
#   xxoo* 镜像（发现镜像垫底）；拉黑只降级未验证域名，可信
#   域名永不跳过。全镜像失败不静默空列表，
#   返回诊断条目（vod_id=__diag__），点详情看各镜像错误与耗时。
# 请求层：顺序请求（无后台预取/竞速线程）、总时限 8 秒、可信
# 域名 timeout(2, 4) 永远第一且永不因拉黑跳过、其余镜像
# (0.8, 1.8) 快试、stream 限 1.5MB、30 分钟缓存（2026-12-22
# 修复，详见 _fetch 注释）。2026-12-21 二次修复（用户实测只能开第一个分类且慢）：
# 原后台预取下一页与前台共用会话抢带宽，预取一失败就把唯一支持
# /show/ 的镜像拉黑并清掉可用域名，后续分类被迫先串行试不支持
# /show/ 的旧站（404 大页）才轮到镜像，6 秒时限内常轮不到。
# 现去掉全部预取线程；排序按路径分族（MacCMS 路径先镜像族、旧
# /cn/ 路径先旧站族）；404/无效页只说明该域名不支持此路径，不拉黑、
# 不清可用域名，只有超时/连接/DNS/SSL 等网络失败才拉黑；非 200
# 不读响应体直接换下一个域名。首页推荐截 50 条（原 /xxoo 页解析出
# 150 条，壳要连下 150 张封面，拖慢切分类）。
# ext 示例："https://xxoo360.com"，或 {"host": "https://镜像"} /
# {"hosts": ["https://镜像1", "https://镜像2"], "cookie": ""}
# 成人站点，仅供成年用户在当地法律允许的范围内使用。
import html
import io
import json
import re
import struct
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
    ('232', '网曝黑料'), ('2', '国产传媒'), ('163', '国产视频'),
    ('247', 'AI短剧'), ('236', '主播大秀'), ('235', '国产自偷拍'),
    ('233', 'AV解说'), ('86', '女优'), ('141', '日本番号'),
    ('1', '日本有码'), ('5', '日本无码'), ('30', '欧美'),
    ('164', '成人动漫'), ('85', '伦理电影'),
]


class Spider(Spider):
    # 类级状态（壳子每次新建实例也保留）：可用域名 / 坏域名拉黑到期 /
    # 页面缓存 / 共享会话 / 封面解密 key-iv
    _good_host = ''
    _bad_hosts = {}          # host -> 拉黑到期时间戳（两击才拉黑）
    _fail_strikes = {}       # host -> 连续失败次数
    _shared_cache = {}       # path -> (时间戳, html)，30 分钟
    _shared_session = None
    _shared_img_session = None  # 封面独立会话，不挤页面连接池
    _img_sem = threading.BoundedSemaphore(4)  # 封面并发上限
    _img_bad = {}            # 封面失败负缓存 url -> 解封时间戳
    # 未 init 时的类级兜底（壳可能对新实例直接调分类/localProxy，
    # 旧版无 hosts/headers 属性直接 AttributeError，分类全灭）
    hosts = ['https://hexi-bqal-xleq.xxxooav-108.com',
             'https://xxoo360.com', 'https://www.xxoo360.com']
    host = hosts[0]
    headers = {'User-Agent': 'Mozilla/5.0 (Linux; Android 13; Pixel 7) '
               'AppleWebKit/537.36 (KHTML, like Gecko) '
               'Chrome/120.0.0.0 Mobile Safari/537.36',
               'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
               'Accept-Encoding': 'gzip, deflate'}
    _ext_hosts = []
    _img_key_iv = None       # (key_bytes, iv_bytes)，页面 data-key/data-iv
    _img_cache = {}          # url -> (时间戳, bytes, ctype)，解密后缓存
    _img_cache_bytes = 0
    _aes_tables = {}         # key -> (Td, rk, F)，解密表只建一次
    _play_cache = {}         # vid -> m3u8，详情解析时顺带缓存
    _extra_hosts = []        # 页面发现的 xxoo* 镜像域名
    _last_diag = ''          # 最近一次全镜像失败诊断文本
    _lock = threading.Lock()  # 只护类级状态，无后台线程
    _default_hosts = ['https://hexi-bqal-xleq.xxxooav-108.com',
                      'https://xxoo360.com', 'https://www.xxoo360.com']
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
        for value in ext_hosts + list(self._default_hosts) \
                + list(Spider._extra_hosts):
            host = self._norm_host(value)
            if host and host not in ordered:
                ordered.append(host)
        self.hosts = ordered or list(self._default_hosts)
        self._ext_hosts = [h for h in
                           (self._norm_host(v) for v in ext_hosts) if h]
        self.host = self.hosts[0]
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13; Pixel 7) '
                          'AppleWebKit/537.36 (KHTML, like Gecko) '
                          'Chrome/120.0.0.0 Mobile Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;'
                      'q=0.9,image/avif,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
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

    def getDependence(self):
        return []
    def action(self, *args):
        return None
    def destroy(self):
        pass

    def _ensure_init(self):
        # 壳可能对新实例直接调 category/localProxy 而不调 init
        if 'hosts' not in self.__dict__:
            self.init('')

    def _get_session(self, img=False):
        # 页面/封面两个 Session 互不挤连接池、不淘汰对方长连接；
        # pool_block=False：池满开溢出连接，分类永不排队等池
        attr = '_shared_img_session' if img else '_shared_session'
        session = getattr(Spider, attr)
        if session is None:
            try:
                import requests
                with Spider._lock:
                    if getattr(Spider, attr) is None:
                        sess = requests.Session()
                        try:
                            adapter = requests.adapters.HTTPAdapter(
                                pool_connections=16,
                                pool_maxsize=6 if img else 8,
                                max_retries=0, pool_block=False)
                            sess.mount('http://', adapter)
                            sess.mount('https://', adapter)
                        except Exception:
                            pass
                        setattr(Spider, attr, sess)
                session = getattr(Spider, attr)
            except Exception:
                session = None
        if not img:
            self.session = session
        return session

    def _fetch(self, path):
        # 纯顺序 fetch：无后台线程、无竞速、无预取。30 分钟缓存，
        # 失败返旧缓存；全失败写 _last_diag 供诊断卡。
        #
        # 2026-12-22 根因修复（国内只能开第一个分类）：
        # 旧排序 (不兼容, 拉黑, 优先级)：唯一国内镜像一次网络
        # 抖动被拉黑 60 秒且 _good_host 被清空后，页面里发现的
        # 未验证 xxoo* 域名（未拉黑）反而排到镜像前面，后续分类
        # 把 8 秒总时限全烧在这些域名上、轮不到镜像（故障注入
        # 实测：好域名被拉黑时一次分类 8.5 秒、返回空，好域名
        # 根本没被重试）。现规则与 XVideos 源一致：
        # - 可信域名（记住的可用域名，否则 ext 首个/默认首个
        #   镜像；与路径不兼容的族除外）永远排第一、永不因拉黑
        #   被跳过，timeout(2, 4) 给足 TTFB 抖动余量；失败后
        #   其余镜像短超时 (0.8, 1.8) 快试，时限有剩余再重试
        #   可信域名一次。
        # - 拉黑只降级未验证域名（网络失败 60 秒垫底；404/无效
        #   页是路径不兼容，不拉黑）；不再清空 _good_host。
        # - 页面发现的镜像永远垫底（优先级最低），不抢可信域名。
        # - 总时限 8 秒只在全失败时用满；正常路径可信域名直连
        #   一次成功（本机分类约 0.3 秒，缓存命中约 1 毫秒）。
        self._ensure_init()
        if path.startswith('http'):
            p = urlparse(path)
            path = p.path + (('?' + p.query) if p.query else '')
        if not path.startswith('/'):
            path = '/' + path
        with Spider._lock:
            hit = Spider._shared_cache.get(path)
        if hit and time.time() - hit[0] < 1800:
            return hit[1]
        # 分类/搜索旧页 2 小时内先返旧页秒开；详情/播放页不走此路
        if hit and time.time() - hit[0] < 7200 and path.startswith(
                ('/show/', '/s/')) or (hit and time.time() - hit[0] < 7200
                and path.startswith('/cn/') and '/cn/video/' not in path):
            return hit[1]
        session = getattr(self, 'session', None) or self._get_session()
        if session is None:
            return hit[1] if hit else ''
        maccms = path.startswith(('/show/', '/voddetail/', '/v/',
                                  '/s/', '/xxoo'))
        with Spider._lock:
            good = Spider._good_host
            bad = dict(Spider._bad_hosts)
            extra = list(Spider._extra_hosts)
        hosts = list(self.hosts)
        for host in extra:
            if host not in hosts:
                hosts.append(host)
        if good and good not in hosts:
            hosts.insert(0, good)
        ext_hosts = getattr(self, '_ext_hosts', [])
        now = time.time()

        def compatible(host):
            return ('xxoo360.com' in host) != maccms

        trusted = ''
        for cand in [good] + list(ext_hosts) + hosts:
            if cand and cand in hosts and compatible(cand):
                trusted = cand
                break

        def sort_key(item):
            idx, host = item
            if host in ext_hosts:
                prio = 1 + ext_hosts.index(host)
            elif host in extra:
                prio = 20 + extra.index(host)  # 发现镜像永远垫底
            else:
                prio = 10 + idx
            return (0 if host == trusted else 1,
                    0 if compatible(host) else 1,
                    1 if bad.get(host, 0) > now else 0,
                    prio)

        queue = [h for _, h in sorted(enumerate(hosts), key=sort_key)]
        deadline = time.time() + 8
        errors = []
        trusted_retryable = False
        idx = 0
        while idx < len(queue):
            host = queue[idx]
            idx += 1
            rem = deadline - time.time()
            if rem < 0.8:
                break
            if host == trusted:
                timeout = (max(0.3, min(2.0, rem - 0.5)),
                           max(0.5, min(4.0, rem - 0.5)))
            else:
                timeout = (max(0.3, min(0.8, rem - 0.3)),
                           max(0.5, min(1.8, rem - 0.3)))
            started = time.time()
            rsp = None
            try:
                rsp = session.get(
                    host + path,
                    headers=dict(self.headers, Referer=host + '/'),
                    timeout=timeout,
                    verify=False, stream=True,
                    proxies=session.proxies or None)
                status = rsp.status_code
                if status != 200:
                    # 不读响应体：旧站 404 页有 84KB，读完纯浪费时限
                    raise ValueError('HTTP %d' % status)
                chunks, size = [], 0
                for chunk in rsp.iter_content(65536):
                    if chunk:
                        chunks.append(chunk)
                        size += len(chunk)
                    if time.time() > deadline or size > 1500000:
                        break
                text = b''.join(chunks).decode('utf-8', 'ignore')
                low = text[:4000].lower()
                if not (len(text) > 500
                        and 'just a moment' not in low
                        and 'cf-challenge' not in low
                        and 'attention required' not in low
                        and ('/cn/video/' in text or '/voddetail/' in text
                             or 'player_aaaa' in text or 'm3u8' in text
                             or 'xxoo' in low)):
                    raise ValueError('bad page')
                with Spider._lock:
                    Spider._good_host = host
                    Spider._bad_hosts.pop(host, None)
                    Spider._fail_strikes.pop(host, None)
                    Spider._shared_cache[path] = (time.time(), text)
                    if len(Spider._shared_cache) > 240:
                        for k in sorted(
                                Spider._shared_cache,
                                key=lambda k: Spider._shared_cache[k][0]
                        )[:40]:
                            Spider._shared_cache.pop(k, None)
                self.host = host
                self._remember_img_key(text)
                self._discover_mirrors(text)
                return text
            except Exception as exc:
                raw = type(exc).__name__ + ' ' + str(exc)
                incompatible = 'HTTP ' in raw or 'bad page' in raw
                if 'HTTP ' in raw:
                    reason = 'HTTP ' + raw.split('HTTP ')[1][:3] + ' 状态码'
                elif 'bad page' in raw:
                    reason = '无效页（不支持此路径）'
                elif 'Timeout' in raw or 'timed out' in raw:
                    reason = '连接超时'
                elif 'NameResolution' in raw or 'getaddrinfo' in raw:
                    reason = '域名解析失败（可能已换域名/被墙）'
                elif 'SSLError' in raw or 'SSL' in raw:
                    reason = 'SSL 握手失败'
                elif 'ProxyError' in raw or 'ConnectionError' in raw:
                    reason = '连接失败（网络不通/被墙）'
                else:
                    reason = raw[:50]
                errors.append('%s：%s（%.1f秒）' % (
                    host, reason, time.time() - started))
                if not incompatible:
                    with Spider._lock:
                        # 两击才拉黑普通镜像；可信域名永不拉黑、
                        # 永不清空 _good_host
                        strikes = Spider._fail_strikes.get(host, 0) + 1
                        Spider._fail_strikes[host] = strikes
                        if host != trusted and strikes >= 2:
                            Spider._bad_hosts[host] = time.time() + 60
                if host == trusted and not trusted_retryable \
                        and deadline - time.time() >= 2:
                    # 好域名抖动失败立即原地重试一次，不先串行
                    # 试死镜像烧时限（旧版重试排在队尾，3.7s/类）
                    queue.insert(idx, trusted)
                    trusted_retryable = True
            finally:
                if rsp is not None:
                    try:
                        rsp.close()
                    except Exception:
                        pass
            pass  # 可信域名已立即重试，不再队尾二次重试
        if errors and not hit:
            with Spider._lock:
                Spider._last_diag = (
                    '请求 %s 全部镜像失败（%s）\n' % (
                        path, time.strftime('%H:%M:%S'))
                    + '\n'.join(errors)
                    + '\n建议：换网络/开代理后重试；若站点换域名，'
                      '在接口 ext 里填最新域名。')
        return hit[1] if hit else ''

    def _discover_mirrors(self, page):
        # 页面里出现的 xxoo* 域名登记为备用镜像参与轮换（上限 6 个，
        # 只认 xxoo 前缀，避免把友链/广告域名当镜像）
        try:
            found = []
            for m in re.finditer(
                    r'https?://((?:www\.|[\w-]+\.)?(?:xxoo|xxxooav)[\w-]*\.[a-z]{2,})\b',
                    page or ''):
                host = 'https://' + m.group(1).lower()
                if host not in found:
                    found.append(host)
            if found:
                with Spider._lock:
                    for host in found:
                        if host not in Spider._extra_hosts \
                                and host not in self._default_hosts:
                            Spider._extra_hosts.append(host)
                    del Spider._extra_hosts[4:]
        except Exception:
            pass

    def _diag_item(self):
        with Spider._lock:
            diag = Spider._last_diag
        first = diag.split('\n')[1] if diag.count('\n') > 1 else '无响应'
        return {'vod_id': '__diag__',
                'vod_name': '⚠ XXOO 加载失败，点开看诊断',
                'vod_pic': '',
                'vod_remarks': first[:40]}

    def _diag_detail(self):
        with Spider._lock:
            diag = Spider._last_diag or '暂无失败记录'
            hosts = list(self.hosts) + [h for h in Spider._extra_hosts
                                        if h not in self.hosts]
        return {'vod_id': '__diag__', 'vod_name': 'XXOO 诊断',
                'vod_pic': '', 'vod_remarks': '',
                'vod_content': diag + '\n当前镜像池：' + '、'.join(hosts),
                'vod_play_from': '', 'vod_play_url': ''}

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

    def _fix_url(self, url):
        url = html.unescape(str(url or '')).strip()
        if url.startswith('//'):
            return 'https:' + url
        if url.startswith('/'):
            return self.host + url
        return url

    def _proxy_pic(self, pic):
        # 与 51吃瓜同格式：先 _fix_url 补全相对/协议相对地址，
        # 再 proxyUrl({'type': 'img', 'url': pic})（自动带 siteKey），
        # 其次 getProxyUrl 拼接（可能不带 '?'，不能盲目拼 '&'）。
        # 例外：镜像站封面是普通 jpg 直链，实测无 Referer 也 200、
        # JPEG 魔数正常，直出比走 localProxy 少一跳 Python 下载，
        # 50 张封面不挤占壳的代理线程；只有 eracdn 加密封面
        # 必须走 proxy 解密。
        pic = self._fix_url(pic)
        if not pic.startswith('http'):
            return pic or ''
        if 'eracdn.com' not in pic:
            return pic
        try:
            return self.proxyUrl({'type': 'img', 'url': pic})
        except Exception:
            pass
        try:
            proxy = self.getProxyUrl()
        except Exception:
            proxy = ''
        if proxy:
            sep = '&' if '?' in proxy else '?'
            return proxy + sep + 'type=img&url=' + quote(pic, safe='')
        return pic

    @classmethod
    def _aes_tables_for(cls, key):
        # 解密表/轮密钥按 key 缓存，整进程只建一次（旧版每图重建）
        with Spider._lock:
            tables = Spider._aes_tables.get(key)
        if tables:
            return tables
        def mul(a, b):
            r = 0
            while b:
                if b & 1:
                    r ^= a
                a = ((a << 1) ^ (0x1B if a & 0x80 else 0)) & 0xFF
                b >>= 1
            return r
        def pw(a, e):
            r = 1
            while e:
                if e & 1:
                    r = mul(r, a)
                a = mul(a, a)
                e >>= 1
            return r
        sbox = []
        for i in range(256):
            inv = 0 if i == 0 else pw(i, 254)
            v = inv
            for sh in (1, 2, 3, 4):
                v ^= ((inv << sh) | (inv >> (8 - sh))) & 0xFF
            sbox.append((v ^ 0x63) & 0xFF)
        inv_sbox = [0] * 256
        for i, v in enumerate(sbox):
            inv_sbox[v] = i
        Td = [[], [], [], []]
        for x in range(256):
            v = inv_sbox[x]
            a, b, c, d = mul(v, 14), mul(v, 9), mul(v, 13), mul(v, 11)
            Td[0].append(a << 24 | b << 16 | c << 8 | d)
            Td[1].append(d << 24 | a << 16 | b << 8 | c)
            Td[2].append(c << 24 | d << 16 | a << 8 | b)
            Td[3].append(b << 24 | c << 16 | d << 8 | a)
        w = list(key)
        rcon = 1
        for i in range(4, 44):
            t = w[(i - 1) * 4:i * 4]
            if i % 4 == 0:
                t = [sbox[t[1]] ^ rcon, sbox[t[2]], sbox[t[3]],
                     sbox[t[0]]]
                rcon = mul(rcon, 2)
            for j in range(4):
                w.append(w[(i - 4) * 4 + j] ^ t[j])
        W = [int.from_bytes(bytes(w[i * 4:i * 4 + 4]), 'big')
             for i in range(44)]
        def im(x):
            a, b, c, d = x >> 24 & 255, x >> 16 & 255, x >> 8 & 255, x & 255
            return ((mul(a, 14) ^ mul(b, 11) ^ mul(c, 13) ^ mul(d, 9)) << 24
                    | (mul(a, 9) ^ mul(b, 14) ^ mul(c, 11) ^ mul(d, 13)) << 16
                    | (mul(a, 13) ^ mul(b, 9) ^ mul(c, 14) ^ mul(d, 11)) << 8
                    | (mul(a, 11) ^ mul(b, 13) ^ mul(c, 9) ^ mul(d, 14)))
        rk = [tuple(W[40:])] + [tuple(im(x) for x in W[r * 4:r * 4 + 4])
                                for r in range(9, 0, -1)] + [tuple(W[:4])]
        F = [tuple(inv_sbox[x] << sh for x in range(256))
             for sh in (24, 16, 8, 0)]
        tables = (Td, rk, F)
        with Spider._lock:
            Spider._aes_tables[key] = tables
        return tables

    @classmethod
    def _aes_cbc_decrypt_pure(cls, data, key, iv):
        Td, rk, F = cls._aes_tables_for(key)
        T0, T1, T2, T3 = Td
        F0, F1, F2, F3 = F
        n = len(data) // 16 * 16
        if not n:
            return b''
        words = struct.unpack('>%dI' % (n // 4), data[:n])
        out = [0] * (n // 4)
        p0, p1, p2, p3 = struct.unpack('>4I', iv)
        r0, r10 = rk[0], rk[10]
        rounds = rk[1:10]
        for i in range(0, len(words), 4):
            c0, c1, c2, c3 = words[i], words[i + 1], words[i + 2], words[i + 3]
            s0 = c0 ^ r0[0]
            s1 = c1 ^ r0[1]
            s2 = c2 ^ r0[2]
            s3 = c3 ^ r0[3]
            for k in rounds:
                s0, s1, s2, s3 = (
                    T0[s0 >> 24] ^ T1[s3 >> 16 & 255] ^ T2[s2 >> 8 & 255]
                    ^ T3[s1 & 255] ^ k[0],
                    T0[s1 >> 24] ^ T1[s0 >> 16 & 255] ^ T2[s3 >> 8 & 255]
                    ^ T3[s2 & 255] ^ k[1],
                    T0[s2 >> 24] ^ T1[s1 >> 16 & 255] ^ T2[s0 >> 8 & 255]
                    ^ T3[s3 & 255] ^ k[2],
                    T0[s3 >> 24] ^ T1[s2 >> 16 & 255] ^ T2[s1 >> 8 & 255]
                    ^ T3[s0 & 255] ^ k[3])
            out[i] = (F0[s0 >> 24] ^ F1[s3 >> 16 & 255]
                      ^ F2[s2 >> 8 & 255] ^ F3[s1 & 255] ^ r10[0]) ^ p0
            out[i + 1] = (F0[s1 >> 24] ^ F1[s0 >> 16 & 255]
                          ^ F2[s3 >> 8 & 255] ^ F3[s2 & 255] ^ r10[1]) ^ p1
            out[i + 2] = (F0[s2 >> 24] ^ F1[s1 >> 16 & 255]
                          ^ F2[s0 >> 8 & 255] ^ F3[s3 & 255] ^ r10[2]) ^ p2
            out[i + 3] = (F0[s3 >> 24] ^ F1[s2 >> 16 & 255]
                          ^ F2[s1 >> 8 & 255] ^ F3[s0 & 255] ^ r10[3]) ^ p3
            p0, p1, p2, p3 = c0, c1, c2, c3
        return struct.pack('>%dI' % len(out), *out)

    @staticmethod
    def _aes_native(data, key, iv):
        # 原生 AES 优先：pycryptodome / cryptography / 壳内 javax.crypto
        # （Chaquopy 可直调 Java），全失败返回 None 走纯 Python
        for mod in ('Crypto.Cipher', 'Cryptodome.Cipher'):
            try:
                AES = __import__(mod, fromlist=['AES']).AES
                return AES.new(key, AES.MODE_CBC, iv).decrypt(data)
            except Exception:
                pass
        try:
            from cryptography.hazmat.primitives.ciphers import (
                Cipher, algorithms, modes)
            d = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
            return d.update(data) + d.finalize()
        except Exception:
            pass
        try:
            from javax.crypto import Cipher as JCipher
            from javax.crypto.spec import IvParameterSpec, SecretKeySpec
            cipher = JCipher.getInstance('AES/CBC/NoPadding')
            cipher.init(JCipher.DECRYPT_MODE,
                        SecretKeySpec(key, 'AES'), IvParameterSpec(iv))
            return bytes(cipher.doFinal(data))
        except Exception:
            return None

    @staticmethod
    def _shrink_img(content):
        # 大原图（>400KB）有 PIL 时缩至 540 宽，壳解码与缓存都快；
        # 无 PIL 原样返回，不阻塞出图
        if len(content) <= 400000 or content[:3] != b'\xff\xd8\xff':
            return content
        try:
            from PIL import Image
            img = Image.open(io.BytesIO(content))
            if img.width <= 540:
                return content
            img = img.convert('RGB')
            img.thumbnail((540, 540 * img.height // img.width))
            buf = io.BytesIO()
            img.save(buf, 'JPEG', quality=72)
            small = buf.getvalue()
            return small if 0 < len(small) < len(content) else content
        except Exception:
            return content

    def _decrypt_img(self, data):
        if not data:
            return None
        if data[:3] == b'\xff\xd8\xff' or data[:8] == b'\x89PNG\r\n\x1a\n' or data[:4] == b'GIF8' or data[:4] == b'RIFF':
            return self._shrink_img(data)
        key, iv = self._get_img_key_iv()
        try:
            dec = self._aes_native(data, key, iv)
            if dec is None or dec[:3] != b'\xff\xd8\xff':
                dec = self._aes_cbc_decrypt_pure(data, key, iv)
            if dec[:3] == b'\xff\xd8\xff':
                end = dec.rfind(b'\xff\xd9')
                return self._shrink_img(
                    dec[:end + 2] if end != -1 else dec)
            if dec[:8] == b'\x89PNG\r\n\x1a\n' or dec[:4] == b'GIF8' or (dec[:4] == b'RIFF' and dec[8:12] == b'WEBP'):
                pad = dec[-1]
                return dec[:-pad] if 0 < pad <= 16 else dec
            return None
        except Exception:
            return None

    @staticmethod
    def _img_ctype(content):
        if content[:8] == b'\x89PNG\r\n\x1a\n':
            return 'image/png'
        if content[:4] == b'GIF8':
            return 'image/gif'
        if content[:4] == b'RIFF' and content[8:12] == b'WEBP':
            return 'image/webp'
        return 'image/jpeg'

    def _fetch_img(self, url):
        # 解密图缓存 32MB LRU、2 小时过期。并发封顶 4、等待最多
        # 0.8 秒快速失败：加密封面解密吃 GIL，几十张并发会把
        # 分类请求饿死（只能开第一个分类的成因之一）；快速失败
        # 让出壳线程，封面回滚重绑时重试。失败负缓存 30 秒，
        # 不反复堵线程。镜像站普通 jpg 封面直出不走这里。
        self._ensure_init()
        with Spider._lock:
            hit = Spider._img_cache.get(url)
            bad_until = Spider._img_bad.get(url, 0)
        if hit and time.time() - hit[0] < 7200:
            return hit[1], hit[2]
        if bad_until > time.time():
            return b'', ''
        if not Spider._img_sem.acquire(timeout=0.8):
            return b'', ''
        try:
            session = self._get_session(img=True)
            if session is None:
                return b'', ''
            rsp = session.get(
                url,
                headers={'User-Agent': self.headers['User-Agent'],
                         'Accept': 'image/avif,image/webp,image/*,*/*;q=0.8',
                         'Referer': self.host + '/',
                         'Origin': self.host},
                timeout=(1.5, 4), verify=False, stream=True,
                proxies=session.proxies or None)
            chunks, size = [], 0
            dl = time.time() + 5
            try:
                if rsp.status_code != 200:
                    with Spider._lock:
                        Spider._img_bad[url] = time.time() + 30
                    return b'', ''
                for chunk in rsp.iter_content(65536):
                    if chunk:
                        chunks.append(chunk)
                        size += len(chunk)
                    if size > 3000000 or time.time() > dl:
                        break
            finally:
                rsp.close()
            content = self._decrypt_img(b''.join(chunks)) or b''
            if not content:
                with Spider._lock:
                    Spider._img_bad[url] = time.time() + 30
                return b'', ''
            ctype = self._img_ctype(content)
            with Spider._lock:
                old = Spider._img_cache.pop(url, None)
                if old:
                    Spider._img_cache_bytes -= len(old[1])
                Spider._img_cache[url] = (time.time(), content, ctype)
                Spider._img_cache_bytes += len(content)
                while Spider._img_cache_bytes > 32000000 \
                        and len(Spider._img_cache) > 1:
                    k = next(iter(Spider._img_cache))
                    Spider._img_cache_bytes -= len(
                        Spider._img_cache.pop(k)[1])
            with Spider._lock:
                Spider._img_bad.pop(url, None)
            return content, ctype
        except Exception:
            with Spider._lock:
                Spider._img_bad[url] = time.time() + 30
            return b'', ''
        finally:
            Spider._img_sem.release()

    def _clean(self, text):
        return re.sub(r'\s+', ' ', html.unescape(str(text or ''))).strip()

    def _parse_list(self, page):
        items, seen = [], set()
        page = page or ''
        # 镜像站 MacCMS 卡片：item-box 内 /voddetail/{id}/ + img + title
        for card in page.split('item-box')[1:]:
            m = re.search(r'/voddetail/(\d+)/" title="([^"]+)"', card)
            if not m:
                continue
            vid, title = m.group(1), self._clean(m.group(2))
            pic_m = re.search(r'<img[^>]+src="([^"]+)"', card)
            pic = html.unescape(pic_m.group(1)) if pic_m else ''
            aux = re.search(r'item-auxiliary.*?<small>\s*([^<]+)</small>',
                            card, re.S)
            if not title or vid in seen or _AD_RE.search(title):
                continue
            seen.add(vid)
            items.append({'vod_id': vid, 'vod_name': title,
                          'vod_pic': self._proxy_pic(pic),
                          'vod_remarks': self._clean(aux.group(1))
                          if aux else ''})
        if items:
            return items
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

    def homeContent(self, filter=False):
        # filter 参数本源不使用（无筛选配置）；秒回分类不抓网络，
        # 防壳子首页超时报无数据，推荐列表走 homeVideoContent。
        return {'class': [{'type_id': tid, 'type_name': name}
                          for tid, name in _CATEGORIES],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        page = self._fetch('/xxoo')
        items = self._parse_list(page)
        if not items:
            return {'list': [self._diag_item()]}
        # /xxoo 页含多个板块共约 150 条，截 50 条与分类页一致，
        # 免得壳连下 150 张封面拖慢切分类
        return {'list': items[:50]}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        # filter/extend 本源不使用（分类无筛选维度，排序走站点默认）
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        if str(tid).isdigit():
            path = '/show/%s/page/%d/' % (tid, pg)
        else:
            path = '/cn/%s?page=%d' % (tid, pg)
        page = self._fetch(path)
        items = self._parse_list(page)
        if not items:
            return {'list': [self._diag_item()], 'page': pg,
                    'pagecount': pg, 'limit': 12, 'total': 0}
        m = re.search(r'第\s*\d+\s*/\s*(\d+)\s*页', page or '')
        pagecount = int(m.group(1)) if m else pg
        if str(tid).isdigit():
            pages = [int(x) for x in re.findall(
                r'/show/%s/page/(\d+)/' % tid, page or '')]
            if pages:
                pagecount = max(pages)
        if items and pagecount < pg:
            pagecount = pg
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                'limit': len(items) or 12,
                'total': pagecount * (len(items) or 12) if items else 0}

    def _detail_one(self, vid):
        if vid == '__diag__':
            return self._diag_detail()
        if vid.isdigit() and len(vid) >= 5:
            page = self._fetch('/voddetail/%s/' % vid)
            if page and '/v/%s-' % vid in page:
                lines = sorted(set(int(x) for x in re.findall(
                    r'/v/%s-(\d+)-\d+/' % vid, page)))
                title_m = re.search(r'<title>([^<]+)</title>', page)
                title = self._clean(title_m.group(1)) if title_m else vid
                title = re.sub(r'^在线播放', '', title).split('|')[0].strip()
                pic_m = re.search(
                    r'property="og:image" content="([^"]+)"', page)
                pic = html.unescape(pic_m.group(1)) if pic_m else ''
                if not pic:
                    pic_m = re.search(r'<img[^>]+src="(https?://[^"]+\.jpg[^"]*)"', page)
                    pic = html.unescape(pic_m.group(1)) if pic_m else ''
                return {'vod_id': vid, 'vod_name': title or vid,
                        'vod_pic': self._proxy_pic(pic), 'vod_remarks': '',
                        'vod_content': '',
                        'vod_play_from': '$$$'.join(
                            '线路%d' % n for n in lines) or 'XXOO',
                        'vod_play_url': '$$$'.join(
                            '播放$%s-%d' % (vid, n) for n in lines)
                        or ('播放$' + vid)}
        page = self._fetch('/cn/video/' + vid)
        if not page:
            return self._diag_detail()
        m = re.search(r'id="vod-player"[^>]*data-url="([^"]+)"', page)
        if m:
            with Spider._lock:
                Spider._play_cache[vid] = html.unescape(m.group(1))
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

    def detailContent(self, ids=None):
        if isinstance(ids, (list, tuple)):
            id_list = [str(i) for i in ids if str(i).strip()]
        else:
            id_list = [str(ids)] if str(ids).strip() else []
        return {'list': [self._detail_one(vid) for vid in id_list]}

    def searchContent(self, key, quick=False, pg='1'):
        # quick 参数本源不使用（站点搜索无快速/完整之分）
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        path = '/s/?wd=' + quote(str(key))
        if pg > 1:
            path += '&page=%d' % pg
        page = self._fetch(path)
        items = self._parse_list(page)
        if not items:
            path = '/?q=' + quote(str(key))
            if pg > 1:
                path += '&page=%d' % pg
            page = self._fetch(path)
            items = self._parse_list(page)
        if not items:
            return {'list': [self._diag_item()], 'page': pg,
                    'pagecount': pg, 'limit': 12, 'total': 0}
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

    def playerContent(self, flag, id, vipFlags=None):
        self._ensure_init()
        # flag/vipFlags 本源不使用（单线路 XXOO，无 VIP 线路之分）。
        # 播放直链秒出：只解析播放页拿明文 m3u8 就 parse:0 交
        # 播放器，绝不做播放前探测/预请求清单（旧 _probe_media
        # 实测多花 0.7~1.7 秒且地区拦截时误判，已删除）。
        vid = str(id or '').strip()
        if vid == '__diag__':
            return {'parse': 1, 'playUrl': '', 'url': '', 'header': '{}'}
        referer = self.host + '/cn/video/' + vid
        url = vid if self._is_media(vid) else ''
        mm = re.match(r'^(\d+)-(\d+)$', vid)
        if mm and not url:
            referer = self.host + '/v/%s-%s-1/' % mm.groups()
            with Spider._lock:
                url = Spider._play_cache.get(vid, '')
            if not url:
                page = self._fetch('/v/%s-%s-1/' % mm.groups())
                pm = re.search(r'player_aaaa=(\{.*?\})\s*</script>',
                               page or '', re.S)
                if pm:
                    try:
                        url = json.loads(pm.group(1)).get('url', '')
                    except Exception:
                        url = ''
                if not url:
                    um = re.search(r'"url"\s*:\s*"([^"]+\.m3u8[^"]*)"',
                                   page or '')
                    url = um.group(1).replace('\\/', '/') if um else ''
                if url:
                    with Spider._lock:
                        Spider._play_cache[vid] = url
        if not url:
            with Spider._lock:
                url = Spider._play_cache.get(vid, '')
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
            if url:
                with Spider._lock:
                    Spider._play_cache[vid] = url
        header = json.dumps({
            'User-Agent': self.headers['User-Agent'],
            'Referer': referer,
            'Origin': self.host})
        if url:
            return {'parse': 0, 'playUrl': '', 'url': url,
                    'header': header}
        # 没解析到直链才交壳嗅探播放页，不冒充直链
        return {'parse': 1, 'playUrl': '', 'url': referer,
                'header': header}

    def localProxy(self, param):
        self._ensure_init()
        try:
            param = param or {}
            ptype = param.get('type', '')
            url = param.get('url', '')
            if ptype not in ('img', 'hls', 'ts', 'key') or not url:
                return [404, 'text/plain', '', {}]
            if ptype == 'img':
                content, ctype = self._fetch_img(url)
                if not content:
                    return [404, 'text/plain', '', {}]
                return [200, ctype, content,
                        {'Cache-Control': 'max-age=86400'}]
            session = self._get_session()
            if session is None:
                return [404, 'text/plain', '', {}]
            rsp = session.get(
                url,
                headers={'User-Agent': self.headers['User-Agent'],
                         'Referer': self.host + '/',
                         'Origin': self.host},
                timeout=(2, 5), verify=False, stream=True,
                proxies=session.proxies or None)
            try:
                chunks, size = [], 0
                for chunk in rsp.iter_content(65536):
                    if chunk:
                        chunks.append(chunk)
                        size += len(chunk)
                    if size > 8000000:
                        break
                content = b''.join(chunks)
                status = rsp.status_code
                ctype_hdr = rsp.headers.get('Content-Type',
                                            'application/octet-stream')
            finally:
                rsp.close()
            if status != 200 or not content:
                return [404, 'text/plain', '', {}]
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
            return [200, ctype_hdr, content, {}]
        except Exception:
            return [404, 'text/plain', '', {}]
