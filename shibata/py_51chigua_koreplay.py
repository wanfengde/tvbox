# -*- coding: utf-8 -*-
# 51吃瓜 TVBox py 源（全量恢复版：列表不削减、封面 AES 解密恢复）
# 列表返回站内整页全部条目（仅屏蔽词/广告过滤）；加密封面
# proxyUrl({'type':'img','url':pic}) 返回 http://127 用生成串
# (GoodBoy)，否则手拼 proxy:// (oktv/碎光) + localProxy 解密，优化见 _pic/_fetch_img。请求层：好 host 钉首位第一重试、失败顺序
# fallback，页面/封面分池，无预取/竞速后台线程。
import html
import json
import re
import struct
import sys
import threading
import time
from collections import OrderedDict
from urllib.parse import quote, unquote, urlparse

sys.path.append('..')
from base.spider import Spider

_AD_RE = re.compile(r'(广告|推广|棋牌|博彩|赌场|彩票|开户|注册送|下载APP|下载app|官方网址|最新地址|防走失|点击进入|福利群|加微信|加QQ|telegram|电报群)', re.I)


class Spider(Spider):
    # 候选 host：真实内容镜像在前，入口/海外垫底。仅作顺序 fallback
    # 列表，每次请求从第一个（或 ext）开始试，不做任何状态记忆。
    _mirror_hosts = [
            'https://yropxbil.ixsjqnkg.cc', 'https://wflpdlvgj.ptsmgqtok.cc',
            'https://ensf0.ptsmgqtok.cc', 'https://c9kjq.ptsmgqtok.cc',
            'https://o0bf9.ptsmgqtok.cc',
        ]
    _entry_hosts = [
            'https://51cgf39.com', 'https://51cge39.com',
            'https://51cgo38.com', 'https://51cgf38.com',
            'https://cgicg24.com', 'https://cgicg25.com',
        ]
    _alias_hosts = [
            'https://gffyscvv.adsvdxesk.cc', 'https://c9kjq.lbppurfvw.cc',
            'https://o0bf9.adsvdxesk.cc', 'https://awzqmld.lbppurfvw.cc',
        ]
    # 2026-12 当前可访问主站优先，旧镜像保留作回退。
    _current_hosts = ['https://51cg1.com', 'https://affair.fsdzaemse.cc']
    _overseas_hosts = ['https://chigua.com']
    _hosts = _current_hosts + _mirror_hosts + _entry_hosts + _alias_hosts + _overseas_hosts
    _good_host = None  # 上次成功 host（类级，跨 init/换实例钉首位第一重试）
    block_words = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生',
                       '偷拍', '监控', '门事件', '换脸', '强奸',
                       'AI去衣', '去衣', '私拍流出', '私密视频流出', '视频泄密')
    classes = [
            ('wpcz', '今日吃瓜'), ('rdsj', '热门大瓜'), ('bkdg', '必看大瓜'),
            ('whhl', '网红黑料'), ('whmx', '明星爆料'), ('hwcg', '海外吃瓜'),
            ('rrcg', '人人吃瓜'), ('cgxw', '吃瓜新闻'), ('ysyl', '成人视频'),
            ('thjx', '探花精选'), ('whhj', '网黄合集'), ('cbdj', 'AI成人短剧'),
            ('51djc', '51原创短剧'), ('jpdm', '精品动漫'), ('yczq', '原创博主'),
            ('mrdg', '吃瓜榜单'), ('qghj', '瓜友点播'), ('mrds', '每日大赛'),
            ('lldd', '伦理道德'), ('snsn', '骚男骚女'), ('ldcg', '领导干部'),
            ('jpll', '软萌甜妹'), ('sjb', '竞技吃瓜'), ('qubk', '吃瓜看戏'),
            ('dcbq', '擦边撩骚'), ('zzs', '性爱技巧'), ('51hd', '往期活动'),
        ]

    def __init__(self):
        try:
            super().__init__()
        except Exception:
            pass
        self.hosts = list(self._hosts)
        self.host = self.hosts[0]
        self._capture_proxies()
        self.session = None
        self.img_session = None
        # 分页路由只需首页中的 pager 标记；实例内短缓存避免每次翻页
        # 都再次读取第一页。内容页本身仍由 _fetch 的共享缓存负责。
        self._category_first_pages = {}
        self.headers = self._make_headers(self.host)

    def getName(self):
        return '51吃瓜'

    @staticmethod
    def _make_headers(host):
        return {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13; Mobile) '
                          'AppleWebKit/537.36 (KHTML, like Gecko) '
                          'Chrome/120.0 Mobile Safari/537.36',
            'Referer': host + '/',
            'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9',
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
                ext = str(data.get('host') or data.get('url')
                          or data.get('ext') or '').strip() \
                    if isinstance(data, dict) else str(data or '').strip()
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
        except Exception:
            return ''

    def init(self, extend=''):
        self._capture_proxies()
        ext = self._parse_ext_host(extend)
        self.hosts = list(self._hosts)
        # ext 是真实域名时作主 host；ext 是入口跳转域名时不抢首位
        # （只返回跳转页），仍留在候选列表原位作 fallback。
        if ext and ext not in self._entry_hosts:
            self.hosts = [ext] + [h for h in self.hosts if h != ext]
        # 好域名钉首位：壳重 init/换实例也不再先撞跳转镜像；
        # ext 显式指定真实镜像时 ext 第一、好域名第二，候选全保留
        good = type(self)._good_host
        if good:
            rest = [h for h in self.hosts if h != good]
            if ext and ext not in self._entry_hosts and ext != good:
                self.hosts = [ext, good] + [h for h in rest if h != ext]
            else:
                self.hosts = [good] + rest
        self.host = self.hosts[0]
        self.headers = self._make_headers(self.host)
        # 类级共享连接池：init 不重建 Session/连接池，壳反复
        # init/重建实例也复用 keep-alive 连接（页面/封面分池）
        self.session = self._ensure_page_session()
        self.img_session = self._ensure_img_session()
        self._sync_proxies()

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(m3u8|mp4)(\?|$)', url or ''))

    def manualVideoCheck(self):
        return False

    def getDependence(self):
        return []

    def action(self, *args):
        return None

    def destroy(self):
        return None

    def _fetch(self, path):
        """一次请求出页面：从主 host 开始，连接失败/非 200/无效页
        才顺序试下一个候选。页面回退有一个尽力而为的总预算，避免
        坏镜像把所有候选串成长等待；requests 的 connect/read timeout
        仍不是绝对的墙钟总时限（DNS、底层 socket 等可能额外耗时）。"""
        if self.session is None:
            self.init()
        if self.session is None:
            return ''
        if path.startswith('http'):
            p = urlparse(path)
            path = p.path + (('?' + p.query) if p.query else '')
        if not path.startswith('/'):
            path = '/' + path
        _cacheable = path.startswith('/category/')
        if _cacheable:
            with type(self)._page_cache_lock:
                _hit = type(self)._page_cache.get(path)
            if _hit and _hit[0] > time.time():
                return _hit[1]
        queue = list(self.hosts)
        tried = set()
        retried_good = False
        # 预算是本次页面回退的软上限；每次请求按剩余时间收紧参数，
        # 同时给慢网保留足够的读取时间。候选顺序和全部候选均保留。
        deadline = time.time() + 20.0
        while queue:
            remaining = deadline - time.time()
            if remaining <= 0.25:
                break
            host = queue.pop(0)
            if host in tried:
                continue
            tried.add(host)
            try:
                connect_timeout = min(4.0, max(0.25, remaining))
                read_timeout = min(10.0, max(0.25, remaining))
                with self.session.get(
                        host + path,
                        headers=dict(self.headers, Referer=host + '/'),
                        timeout=(connect_timeout, read_timeout), verify=False,
                        proxies=self.session.proxies or None) as rsp:
                    if rsp.status_code != 200:
                        # 好 host 遇 502/503/429 抖动原地重试一次，
                        # 超时/连接失败不重试（不烧时限）直接 fallback
                        if (rsp.status_code in (429, 502, 503, 504)
                                and host == self.hosts[0]
                                and not retried_good):
                            retried_good = True
                            tried.discard(host)
                            queue.insert(0, host)
                        continue
                    text = rsp.text or ''
                    final = rsp.url or ''
            except Exception:
                continue
            low = text[:4000].lower()
            if (len(text) > 500 and 'checkpoint' not in low
                    and 'just a moment' not in low
                    and any(k in text for k in (
                        '/archives/', 'post-card', 'data-config',
                        'm3u8', '/category/', '/search/'))):
                fp = urlparse(final)
                if fp.netloc:
                    self.host = fp.scheme + '://' + fp.netloc
                    # 好域名钉首位：下次请求第一重试，不再先撞死镜像；
                    # 类级记住，壳重 init/换实例仍第一重试
                    type(self)._good_host = self.host
                    if self.host in self.hosts:
                        self.hosts.remove(self.host)
                    self.hosts.insert(0, self.host)
                if _cacheable:
                    with type(self)._page_cache_lock:
                        type(self)._page_cache[path] = (time.time()+45, text)
                        while len(type(self)._page_cache) > 48:
                            type(self)._page_cache.pop(next(iter(type(self)._page_cache)), None)
                return text
            # 入口跳转页（小页面带外链）：本请求内跟跳一次，不记状态
            if len(text) < 2000:
                m = re.search(r'href="(https?://[^"]+)"', text)
                if m:
                    tp = urlparse(html.unescape(m.group(1)))
                    target = tp.scheme + '://' + tp.netloc
                    if tp.netloc and target not in tried:
                        queue.insert(0, target)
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
        return any(w in name for w in self.block_words) \
            or bool(_AD_RE.search(name))

    # ---------- 封面：AES 解密恢复 + 不占壳线程优化 ----------
    # 图床 pic.* /upload 为 AES-128-CBC 密文（key/iv 与 51吃瓜/每日
    # 大赛/同系站共用一套，真站实测解出 JPEG）。vod_pic 一律
    # proxyUrl({'type':'img','url':pic})，绝不置空丢封面；明文/social-default 亦全走 proxy。
    # localProxy 极速（壳每源单线程执行器，分类与封面同队串行，
    # 60s 含排队超时 cancel）：无信号量/无 singleflight 等待，
    # 短超时 (2,4)、单图总时限 6s、仅快速失败(抖动)同址重试
    # 一次、原生 AES 优先（javax/Crypto/cryptography，后端只
    # 解析一次）→ 纯 Python T 表；封面独立 Session 连接池与
    # 页面池分离；有界 LRU 缓存 120 张/24MB；不缩图（本地
    # 回环传输，Glide 自行采样，省串行队列 CPU）；失败统一
    # 404 no-store 快速让位下一张，不写负缓存、不丢封面。
    _IMG_KEY = b'f5d965df75336270'
    _IMG_IV = b'97b60394abc2fbe1'
    _img_lock = threading.Lock()
    _page_cache = {}  # path->(exp,html) 分类短TTL,学jar源静态/缓存秒开
    _page_cache_lock = threading.Lock()
    _img_cache = OrderedDict()
    _img_cache_bytes = 0
    _page_session = None
    _session_lock = threading.Lock()
    _proxies = None
    _img_session = None
    _aes_tables = None
    _aes_backend = 'unset'

    # 新壳（海阔/fongmi oktv5.6.0）封面形态，APK 实证：
    # vod_pic 加载走 Lm22.e（Glide 模型构建），其首行调
    # Lw24.j 把 proxy:// 改写为 http://127.0.0.1:<当前端口>
    # /proxy? 再交 Glide；ImgUtil（海阔浏览器模块）不参与
    # vod_pic 加载。三壳适配：优先基类 self.proxyUrl(
    # {'type':'img','url':pic})，返回 http://127 开头（GoodBoy）
    # 直接用生成串+&v=6；无 proxyUrl/异常/非 http://127
    # （oktv/碎光）手拼 proxy:// 由壳加载时改写当前端口。
    # 末尾 &v=6 破壳内失败集（同串失败一次进程内钉死永不
    # 重试，url 参数已编码，追加整串末尾不污染 url 值）。
    _PIC_UA = 'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36'

    def _proxy_img(self, pic):
        # 三壳适配：GoodBoy 有 proxyUrl 且返回 http://127 开头
        # 时直接用壳生成串+&v=6；oktv/碎光无 proxyUrl/异常/
        # 非 http://127 返回时手拼 proxy://（壳加载时改写当前
        # 端口），siteKey 空用接口 key '51chigua' 兜底，&v=6 破失败集。
        try:
            gen = getattr(self, 'proxyUrl', None)
            if callable(gen):
                made = gen({'type': 'img', 'url': pic})
                if isinstance(made, str) and made.startswith('http://127'):
                    return made + ('&v=6' if '?' in made else '?v=6')
        except Exception:
            pass
        site_key = getattr(self, 'siteKey', '') or '51chigua'
        return ('proxy://do=py&siteKey=%s&type=img&url=%s&v=6'
                % (quote(str(site_key), safe=''), quote(pic, safe='')))

    def _direct_pic(self, pic):
        if (not pic or not pic.startswith('http')
                or '@Referer=' in pic or '@User-Agent=' in pic):
            return pic or ''
        # #v=6 只改串破失败集，fragment 不发往图床
        return (pic + '#v=6@Referer=' + self.host + '/'
                + '@User-Agent=' + self._PIC_UA)

    def _pic(self, pic):
        pic = self._fix_url(pic)
        if not pic:
            return ''
        if not pic.startswith('http'):
            pic = self.host + '/' + pic.lstrip('/')
        # 不分流、不置空：加密图/明文图/social-default 全走 proxy，
        # localProxy 内明文直出、密文解密，避免漏放直链进失败集
        return self._proxy_img(pic)

    def _capture_proxies(self):
        # 壳注入的 proxies/session.proxies 在覆盖 self.session 前捕获
        for cand in (getattr(self, 'proxies', None),
                     getattr(getattr(self, 'session', None),
                             'proxies', None)):
            if cand:
                try:
                    type(self)._proxies = dict(cand)
                except Exception:
                    pass
                break
        return type(self)._proxies

    def _sync_proxies(self):
        proxies = type(self)._proxies
        if proxies:
            for sess in (getattr(self, 'session', None),
                         getattr(self, 'img_session', None)):
                if sess is not None:
                    try:
                        sess.proxies = dict(proxies)
                    except Exception:
                        pass

    @classmethod
    def _ensure_page_session(cls):
        with cls._session_lock:
            if cls._page_session is not None:
                return cls._page_session
            try:
                import requests
                from requests.adapters import HTTPAdapter
                s = requests.Session()
                adapter = HTTPAdapter(pool_connections=8, pool_maxsize=16,
                                      max_retries=0, pool_block=False)
                s.mount('https://', adapter)
                s.mount('http://', adapter)
                if cls._proxies:
                    s.proxies = dict(cls._proxies)
                cls._page_session = s
            except Exception:
                cls._page_session = None
            return cls._page_session

    @classmethod
    def _ensure_img_session(cls):
        with cls._img_lock:
            if cls._img_session is not None:
                return cls._img_session
            try:
                import requests
                from requests.adapters import HTTPAdapter
                s = requests.Session()
                adapter = HTTPAdapter(pool_connections=16, pool_maxsize=32,
                                      max_retries=0, pool_block=False)
                s.mount('https://', adapter)
                s.mount('http://', adapter)
                if cls._proxies:
                    s.proxies = dict(cls._proxies)
                cls._img_session = s
            except Exception:
                cls._img_session = None
            return cls._img_session

    @classmethod
    def _aes_native(cls):
        # 原生 AES 后端只解析一次并缓存 callable；壳内 javax
        # (Java 原生) 优先，其次 Crypto/cryptography，全无才
        # 走纯 Python T 表
        with cls._img_lock:
            if cls._aes_backend != 'unset':
                return cls._aes_backend
        backend = None
        try:
            from javax.crypto import Cipher as JCipher
            from javax.crypto.spec import IvParameterSpec, SecretKeySpec
            def backend(d):
                cipher = JCipher.getInstance('AES/CBC/NoPadding')
                cipher.init(JCipher.DECRYPT_MODE,
                            SecretKeySpec(cls._IMG_KEY, 'AES'),
                            IvParameterSpec(cls._IMG_IV))
                return bytes(cipher.doFinal(d))
        except Exception:
            backend = None
        if backend is None:
            for mod in ('Crypto.Cipher', 'Cryptodome.Cipher'):
                try:
                    AES = __import__(mod, fromlist=['AES']).AES
                    backend = lambda d, AES=AES: AES.new(
                        cls._IMG_KEY, AES.MODE_CBC, cls._IMG_IV).decrypt(d)
                    break
                except Exception:
                    pass
        if backend is None:
            try:
                from cryptography.hazmat.primitives.ciphers import (
                    Cipher, algorithms, modes)
                def backend(d):
                    dec = Cipher(algorithms.AES(cls._IMG_KEY),
                                 modes.CBC(cls._IMG_IV)).decryptor()
                    return dec.update(d) + dec.finalize()
            except Exception:
                backend = None
        with cls._img_lock:
            cls._aes_backend = backend
        return backend

    @classmethod
    def _aes_tables_build(cls):
        with cls._img_lock:
            if cls._aes_tables is not None:
                return cls._aes_tables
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
        w = list(cls._IMG_KEY)
        rcon = 1
        for i in range(4, 44):
            t = w[(i - 1) * 4:i * 4]
            if i % 4 == 0:
                t = [sbox[t[1]] ^ rcon, sbox[t[2]], sbox[t[3]], sbox[t[0]]]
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
        with cls._img_lock:
            cls._aes_tables = tables
        return tables

    @classmethod
    def _aes_pure(cls, data):
        Td, rk, F = cls._aes_tables_build()
        T0, T1, T2, T3 = Td
        F0, F1, F2, F3 = F
        n = len(data) // 16 * 16
        if not n:
            return b''
        words = struct.unpack('>%dI' % (n // 4), data[:n])
        out = [0] * (n // 4)
        p0, p1, p2, p3 = struct.unpack('>4I', cls._IMG_IV)
        r0, r10, rounds = rk[0], rk[10], rk[1:10]
        for i in range(0, len(words), 4):
            c0, c1, c2, c3 = words[i], words[i + 1], words[i + 2], words[i + 3]
            s0, s1, s2, s3 = c0 ^ r0[0], c1 ^ r0[1], c2 ^ r0[2], c3 ^ r0[3]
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
    def _img_ctype(content):
        if content[:3] == b'\xff\xd8\xff':
            return 'image/jpeg'
        if content[:8] == b'\x89PNG\r\n\x1a\n':
            return 'image/png'
        if content[:4] == b'GIF8':
            return 'image/gif'
        if content[:4] == b'RIFF' and content[8:12] == b'WEBP':
            return 'image/webp'
        return ''

    @classmethod
    def _decrypt_img(cls, data):
        if not data:
            return b''
        if cls._img_ctype(data):
            return data  # 明文图不解密、不缩图
        dec = b''
        backend = cls._aes_native()
        if backend is not None:
            try:
                dec = backend(data[:len(data) // 16 * 16]) or b''
            except Exception:
                dec = b''
        if not cls._img_ctype(dec):
            try:
                dec = cls._aes_pure(data)
            except Exception:
                return b''
        if dec[:3] == b'\xff\xd8\xff':
            end = dec.rfind(b'\xff\xd9')
            return dec[:end + 2] if end != -1 else dec
        if cls._img_ctype(dec):
            pad = dec[-1] if dec else 0
            return dec[:-pad] if 0 < pad <= 16 else dec
        return b''

    def _fetch_img(self, url):
        """返回 (status, ctype, content)。壳单线程串行队列下
        极速出图：LRU 命中直出；无信号量/singleflight 等待；
        短超时 (2,4)、单图总时限 6s；仅快速失败（<1.5s 的
        502/503/429/连接抖动）同址重试一次，超时不重试快速
        让位下一张；失败统一 404、不写负缓存、不丢封面。"""
        cls = type(self)
        with cls._img_lock:
            hit = cls._img_cache.get(url)
            if hit:
                cls._img_cache.move_to_end(url)
                return 200, hit[0], hit[1]
        session = cls._ensure_img_session()
        if session is None:
            return 404, 'text/plain', b''
        start = time.time()
        deadline = start + 6
        for try_no in range(2):
            try:
                with session.get(
                        url,
                        headers={
                            'User-Agent': self.headers.get(
                                'User-Agent', ''),
                            'Accept': 'image/avif,image/webp,'
                                      'image/*,*/*;q=0.8',
                            'Referer': self.host + '/'},
                        timeout=(2, 4), verify=False,
                        stream=True,
                        proxies=session.proxies or None) as rsp:
                    if rsp.status_code != 200:
                        if rsp.status_code in (429, 502, 503, 504) \
                                and try_no == 0 \
                                and time.time() - start < 1.5:
                            continue
                        return 404, 'text/plain', b''
                    chunks, size = [], 0
                    for chunk in rsp.iter_content(65536):
                        if chunk:
                            chunks.append(chunk)
                            size += len(chunk)
                        if size > 6000000 or time.time() > deadline:
                            break
                content = cls._decrypt_img(b''.join(chunks))
                if not content:
                    return 404, 'text/plain', b''
                ctype = cls._img_ctype(content) or 'image/jpeg'
                with cls._img_lock:
                    old = cls._img_cache.pop(url, None)
                    if old:
                        cls._img_cache_bytes -= len(old[1])
                    cls._img_cache[url] = (ctype, content)
                    cls._img_cache_bytes += len(content)
                    while len(cls._img_cache) > 120 or \
                            cls._img_cache_bytes > 24 * 1024 * 1024:
                        _k, _v = cls._img_cache.popitem(last=False)
                        cls._img_cache_bytes -= len(_v[1])
                return 200, ctype, content
            except Exception:
                if try_no == 0 and time.time() - start < 1.5:
                    continue
                return 404, 'text/plain', b''
        return 404, 'text/plain', b''

    @staticmethod
    def _fail_item(where=''):
        return {'vod_id': 'diag', 'vod_pic': '',
                 'vod_name': '⚠ 51吃瓜加载失败（%s，下拉重试）' % (where or '分类')}

    def _parse_list(self, page_html):
            page_html = page_html or ''
            items, seen = [], set()
            patterns = [
                re.compile(
                    r'href="/archives/(\d+)/"\s*>\s*<div class="post-card" id="post-card-\1"[\s\S]*?[xz]-bg-loader-url="([^"]+)"'
                    r'[\s\S]*?post-card-title"[^>]*>([^<]+)<'),
                re.compile(
                    r'href="/archives/(\d+)/"[\s\S]{0,600}?[xz]-bg-loader-url="([^"]+)"'
                    r'[\s\S]{0,600}?post-card-title"[^>]*>([^<]+)<'),
                re.compile(
                    r'href="/archives/(\d+)/"[^>]*title="([^"]+)"[\s\S]{0,600}?[xz]-bg-loader-url="([^"]+)"'),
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
                        items.append({
                            'vod_id': vid,
                            'vod_name': title,
                            'vod_pic': self._pic(pic),
                        })
                    except Exception:
                        continue
                if len(items) >= 5:
                    break
            return items
    def homeContent(self, filter=False):
        # 秒回静态分类，不抓站
        return {'class': [{'type_id': t, 'type_name': n}
                           for t, n in self.classes],
                'filters': {}}

    def homeVideoContent(self):
        items = self._parse_list(self._fetch('/category/wpcz/'))
        return {'list': items or [self._fail_item('首页')]}

    @staticmethod
    def _category_page_routes(tid, pg, first_page=''):
        """Follow the pager links when available, and support both URL styles."""
        base = '/category/%s/' % tid
        if pg <= 1:
            return [base]
        pattern = re.compile(
            r'/category/%s/(?:page/)?(\d+)/?$' % re.escape(str(tid)), re.I)
        preferred = []
        links = re.findall(r"""href\s*=\s*['\"]([^'\"]+)['\"]""",
                           first_page or '', re.I)
        for href in links:
            path = urlparse(html.unescape(href)).path
            match = pattern.search(path)
            if match and int(match.group(1)) == pg:
                if re.search(r'/page/\d+/?$', path):
                    route = '/category/%s/page/%s/' % (tid, pg)
                else:
                    route = '/category/%s/%s/' % (tid, pg)
                if route not in preferred:
                    preferred.append(route)
        fallback = ['/category/%s/%s/' % (tid, pg),
                    '/category/%s/page/%s/' % (tid, pg)]
        return preferred + [route for route in fallback if route not in preferred]

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = max(1, int(pg or 1))
        base = '/category/%s/' % tid
        if pg == 1:
            page = self._fetch(base)
            items = self._parse_list(page)
        else:
            # Page-one pager markup determines the preferred route; when absent,
            # try the legacy /{page}/ route and then the /page/{page}/ route.
            # Keep the pager source per instance for a short time: callers that
            # request pages 2, 3, ... should not re-read page one each time.
            now = time.time()
            first_hit = self._category_first_pages.get(tid)
            if first_hit and first_hit[0] > now:
                first_page = first_hit[1]
            else:
                first_page = self._fetch(base)
                self._category_first_pages[tid] = (now + 45, first_page or '')
            page, items = '', []
            for route in self._category_page_routes(tid, pg, first_page):
                candidate = self._fetch(route)
                candidate_items = self._parse_list(candidate)
                if candidate_items:
                    page, items = candidate, candidate_items
                    break
                page = candidate or page
        pages = [int(x) for x in re.findall(
            r'/category/%s/(?:page/)?(\d+)/' % re.escape(str(tid)), page)]
        pagecount = max(pages) if pages else pg
        if not items:
            return {'list': [self._fail_item('分类' + str(tid))],
                     'page': pg, 'pagecount': pg, 'limit': 1, 'total': 1}
        limit = len(items)
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                'limit': limit,
                'total': (pagecount - 1) * limit + limit}

    def _detail_m3u8(self, page):
            """详情页 data-config 单引号 JSON 里取 video.url 直链，
            本地解析秒出，不发任何播放前探测请求。"""
            urls, seen = [], set()

            def add(u):
                u = html.unescape(str(u or '')).replace('\\/', '/').strip()
                if ('.m3u8' in u or '.mp4' in u) and u not in seen:
                    seen.add(u)
                    urls.append(u)

            for m in re.finditer(r"data-config='(\{.*?\})'\s*(?:>|/>)",
                                 page or '', re.S):
                try:
                    cfg = json.loads(html.unescape(m.group(1)))
                except Exception:
                    continue
                video = cfg.get('video') if isinstance(cfg, dict) else None
                if isinstance(video, dict):
                    add(video.get('url'))
                elif isinstance(video, list):
                    for v in video:
                        if isinstance(v, dict):
                            add(v.get('url'))
            if not urls:
                text = (page or '').replace('\\/', '/')
                for m in re.finditer(r'"url"\s*:\s*"([^"]+\.(?:m3u8|mp4)[^"]*)"', text):
                    add(m.group(1))
                if not urls:
                    for m in re.finditer(r'(https?://[^\s"\'<>]+\.(?:m3u8|mp4)[^\s"\'<>]*)',
                                         text):
                        add(m.group(1))
            return urls

    def _related_eps(self, page, self_vid=''):
        # 榜单/合集/求瓜帖页内无 m3u8，正文内嵌关联详情帖链接：
        # 取 post-content 区域内 /archives/ID/ 链接作分集
        # （archive:ID），点播时 playerContent 再取该帖直链。
        # 不过滤榜单帖，关联帖全保留；排除导航招募/自链/页脚。
        page = page or ''
        start = page.find('post-content')
        body = page[start:] if start >= 0 else page
        # 正文结束标记：页脚「吃瓜爆料」分类链或猜你喜欢
        for mark in ('猜你喜欢',):
            end = body.find(mark)
            if end > 0:
                body = body[:end]
        eps, seen = [], {str(self_vid), '187826', '144493', '241349'}
        for m in re.finditer(
                r'href="/archives/(\d+)/"[^>]*>([^<]{2,120})', body):
            vid, text = m.group(1), self._clean(m.group(2))
            if vid in seen:
                continue
            if '相关文章' in text or text in ('原创招募', '百万现金扶持',
                                               '吃瓜爆料'):
                continue
            seen.add(vid)
            name = re.sub(r'^[👉\s]*点我查看详情帖\s*', '', text)
            name = re.sub(r'[$#]', ' ', name).strip()[:40] \
                or '第%d集' % (len(eps) + 1)
            eps.append('%s$archive:%s' % (name, vid))
        return eps

    def detailContent(self, ids=None):
        vid = str(ids[0]) if isinstance(ids, (list, tuple)) and ids \
            else str(ids or '')
        m = re.search(r'(\d+)', vid)
        if not m:
            return {'list': [{'vod_id': 'diag', 'vod_name': '⚠ 51吃瓜诊断',
                               'vod_pic': '', 'vod_remarks': '下拉重试',
                               'vod_content': '镜像暂时不可用，换网络或稍后再试。',
                               'vod_play_from': '', 'vod_play_url': ''}]}
        vid = m.group(1)
        # 一次请求取详情页，内嵌 data-config 直链优先；不请求
        # 带 enc 参数的播放器地址（会弹系统共享确认卡），不探活。
        page = self._fetch('/archives/%s/' % vid)
        if not page:
            return {'list': [self._fail_item('详情')]}
        title = ''
        tm = re.search(r'itemprop="headline"\s+content="([^"]+)"', page)
        if tm:
            title = self._clean(tm.group(1))
        if not title:
            tm = re.search(r'<title>(.*?)</title>', page, re.S)
            if tm:
                title = self._clean(tm.group(1)).split('|')[0].strip()
        pic = ''
        pm = re.search(r'itemprop="image"\s+content="([^"]+)"', page)
        if pm:
            pic = html.unescape(pm.group(1))
        if not pic:
            pm = re.search(r'property="og:image"\s+content="([^"]+)"', page)
            if pm:
                pic = html.unescape(pm.group(1))
        dm = re.search(r'property="og:description"\s+content="([^"]*)"', page)
        desc = self._clean(dm.group(1)) if dm else ''
        urls = self._detail_m3u8(page)
        eps = ['%s$%s' % ('播放' if i == 1 else '播放%d' % i, u)
               for i, u in enumerate(urls, 1)]
        if not eps:
            # 榜单/合集帖不滤：关联详情帖作分集找播放源
            eps = self._related_eps(page, vid)
        return {'list': [{
            'vod_id': vid,
            'vod_name': title or '51吃瓜',
            'vod_pic': self._pic(pic),
            'vod_remarks': '' if eps else '暂无播放源',
            'vod_content': desc,
            'vod_play_from': '51吃瓜' if eps else '',
            'vod_play_url': '#'.join(eps),
        }]}

    def searchContent(self, key, quick=False, pg='1'):
        pg = int(pg or 1)
        page = self._fetch('/search/%s/%s/' % (quote(str(key)), pg))
        items = self._parse_list(page)
        if not items:
            return {'list': [self._fail_item('搜索')], 'page': pg,
                     'pagecount': pg, 'limit': 1, 'total': 1}
        pages = [int(x) for x in re.findall(r'/search/[^"\']*/(\d+)/', page)]
        pagecount = max(pages) if pages else (pg + 1 if len(items) >= 12 else pg)
        limit = len(items)
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                'limit': limit, 'total': (pagecount - 1) * limit + limit}

    def playerContent(self, flag, id, vipFlags=None):
        # 直链直接 parse:0 交播放器，无任何探测请求
        play_id = str(id)
        header = json.dumps({'User-Agent': self.headers.get('User-Agent', ''),
                              'Referer': self.host + '/'})
        if play_id.startswith('archive:'):
            # 榜单/合集分集：点播时取关联帖内嵌 m3u8 直链；
            # 关联帖本身也是合集时再进一层取其首个关联帖
            vid = play_id.split(':', 1)[1]
            for _ in range(2):
                page = self._fetch('/archives/%s/' % vid)
                urls = self._detail_m3u8(page)
                if urls:
                    return {'parse': 0, 'playUrl': '', 'url': urls[0],
                            'header': header}
                eps = self._related_eps(page, vid)
                if not eps:
                    break
                vid = eps[0].rsplit('archive:', 1)[1]
            return {'parse': 1, 'playUrl': '',
                    'url': self.host + '/archives/%s/' % vid,
                    'header': header}
        if re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',
                     urlparse(play_id).path, re.I):
            return {'parse': 0, 'playUrl': '', 'url': play_id,
                     'header': header}
        return {'parse': 1, 'playUrl': '', 'url': play_id, 'header': header}

    def proxy(self, param=None):
        return self.localProxy(param)

    def localProxy(self, param=None):
        self._capture_proxies()
        fail = [404, 'text/plain', b'',
                {'Cache-Control': 'no-store', 'Content-Length': '0'}]
        try:
            if isinstance(param, str):
                param = json.loads(param)
            param = dict(param or {})
        except Exception:
            return fail
        url = str(param.get('url') or '')
        if param.get('type') not in (None, '', 'img') or not url:
            return fail
        # url 二次(乃至三次)编码还原：壳解一层后仍是
        # https%3A%2F%2F... 时 unquote 至 http 开头；已是
        # http 的不解，避免误伤路径/签名里合法的 %XX
        for _ in range(3):
            if url.startswith(('http://', 'https://')) or '%' not in url:
                break
            url = unquote(url)
        if not url.startswith(('http://', 'https://')):
            return fail
        status, ctype, content = self._fetch_img(url)
        if status == 200 and content:
            content = bytes(content)
            return [200, ctype, content,
                    {'Cache-Control': 'max-age=86400',
                     'Content-Length': str(len(content))}]
        return fail
