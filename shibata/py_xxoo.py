# -*- coding: utf-8 -*-
"""XXOO视频 TVBox/影视仓 Python 源（极简请求层）。

成熟源写法：单主 host 优先，仅失败才顺序 fallback，
无拉黑/冷却/负缓存/熔断/预取/竞速/
发现镜像/总时限截断；仅记住上次成功 host 下次排第一（全部候选
仍依次试，死镜像不每分类重付连接等待）。
timeout=(5,15) 连接/读分离：死镜像 5 秒切走，慢正文仍宽松。
连接复用：页面/封面两个类级共享 Session（init/换实例不重建丢池、
正文读完连接回池），封面不占页面连接；封面取图+解密限并发排队
（全量封面不丢弃），洪水不抢页面请求的 CPU/带宽。类级状态仅
有界封面缓存/AES 表/key/成功 host。
分类一次请求（/show/{id}/page/N，50条/页全量不削减），home 秒回静态分类；
详情 /voddetail/{id}/ 双线路，播放页 player_aaaa 明文 m3u8，
player parse:0 无探测；搜索 /s/?wd=；封面直链 jpg 直出，
仅 eracdn 加密封面走 localProxy 解密。成人站点，成年用户合法使用。
ext 示例："https://镜像" 或 {"host": "..."} / {"hosts": [...]}
"""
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

_CATEGORIES = [
    ('232', '网曝黑料'), ('2', '国产传媒'), ('163', '国产视频'),
    ('247', 'AI短剧'), ('236', '主播大秀'), ('235', '国产自偷拍'),
    ('233', 'AV解说'), ('86', '女优'), ('141', '日本番号'),
    ('1', '日本有码'), ('5', '日本无码'), ('30', '欧美'),
    ('164', '成人动漫'), ('85', '伦理电影'),
]


def _make_session():
    import requests
    from requests.adapters import HTTPAdapter
    s = requests.Session()
    # 池大小合理且 pool_block=False：池满开溢出连接不排队等池
    ad = HTTPAdapter(pool_connections=10, pool_maxsize=10,
                     max_retries=0, pool_block=False)
    s.mount('https://', ad)
    s.mount('http://', ad)
    return s


class Spider(Spider):
    # 2026-12-22 诊断卡：旧 hexi-bqal-xleq.xxxooav-108.com 与
    # xxoo360.com 在用户国内网络 /show/236/page/1/ 失败（本机出口
    # 旧域仍 200）。域名规律实测：xxxooav-{001,100,101,102,103,
    # 105,106,107,108}.com 泛域名解析同站 MacCMS（任意子域前缀
    # 可通，阿里/腾讯 DoH 解析一致干净，同 CDN 多 IP），页面内
    # 永久链 www.xxxooav-001.com；xxxooav.com 为 Cloudflare
    # 同内容异 CDN。池序：新鲜前缀+新编号打头（避旧子域 SNI/
    # DNS 封锁），编号/前缀/CDN 多样化，旧域保留不撤、靠后兜底，
    # xxoo360 原站结构最后。ext 仍可覆盖排第一（旧失效域除外，
    # 见 init）。
    host = 'https://tova-mira-kxqd.xxxooav-107.com'
    hosts = ['https://tova-mira-kxqd.xxxooav-107.com',
             'https://pqla-wzmd-hjks.xxxooav-108.com',
             'https://www.xxxooav-106.com',
             'https://sora-telu-mipq.xxxooav-105.com',
             'https://www.xxxooav-103.com',
             'https://www.xxxooav-001.com',
             'https://hexi-bqal-xleq.xxxooav-108.com',
             'https://xxxooav.com',
             'https://xxoo360.com']
    _stale_ext = 'https://hexi-bqal-xleq.xxxooav-108.com'
    headers = {'User-Agent': 'Mozilla/5.0 (Linux; Android 13; Pixel 7) '
               'AppleWebKit/537.36 (KHTML, like Gecko) '
               'Chrome/120.0.0.0 Mobile Safari/537.36',
               'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
               'Accept-Encoding': 'gzip, deflate',
               'Connection': 'keep-alive'}
    _TIMEOUT = (3.5, 12)  # (连接, 读)：死镜像快切，慢正文宽松
    _IMG_CONCURRENCY = 3  # 封面取图+解密并发上限（排队不丢弃；代理单线程排队，不洪水抢页面）
    _IMG_TIMEOUT = (3, 8)  # 封面短超时，排队时不长时间占代理
    _cls_session = None      # 类级共享页面池，换实例不丢连接
    _cls_img_session = None  # 类级共享封面池，与页面池分离
    _good_host = None        # 上次成功 host，下次排第一
    _img_sem = None
    # 类级状态有界：封面缓存上限 400 张/32MB、AES 表按 key、key/iv 一对
    _lock = threading.Lock()
    _img_cache = {}
    _img_cache_bytes = 0
    _img_inflight = {}   # url -> Event，eracdn singleflight
    _img_fail = {}       # url -> 过期时刻，失败负缓存
    _page_cache = {}     # path -> (过期时刻, html)，分类短 TTL
    _aes_tables = {}
    _img_key_iv = None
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
                    hosts = [h for h in re.split(r'[\s,;]+', hosts.strip())
                             if h] if hosts.strip() else []
                ext_hosts = list(hosts or [])
                cookie = str(cfg.get('cookie') or '')
        except Exception:
            ext_hosts, cookie = [], ''
        # 接口旧 ext 若仍填已诊断失效的 hexi 域，不许钉死排第一
        # 抵消新池序（它仍在池内靠后兜底，不撤下）；其余 ext 照常优先
        ext_hosts = [h for h in ext_hosts
                     if self._norm_host(h) != type(self)._stale_ext]
        ordered = []
        for value in ext_hosts + list(type(self).hosts):
            host = self._norm_host(value)
            if host and host not in ordered:
                ordered.append(host)
        self.hosts = ordered or list(type(self).hosts)
        self.host = self.hosts[0]
        self.headers = dict(type(self).headers)
        self.headers['Accept'] = ('text/html,application/xhtml+xml,'
                                  'application/xml;q=0.9,*/*;q=0.8')
        self.headers['Referer'] = self.host + '/'
        if cookie:
            self.headers['Cookie'] = cookie
        self._diag = []
        self.session, self.img_session = self._shared_sessions()

    def _ensure_init(self):
        if 'hosts' not in self.__dict__:
            self.init('')

    @classmethod
    def _shared_sessions(cls):
        with cls._lock:
            if cls._cls_session is None:
                cls._cls_session = _make_session()
            if cls._cls_img_session is None:
                cls._cls_img_session = _make_session()
            if cls._img_sem is None:
                cls._img_sem = threading.BoundedSemaphore(
                    cls._IMG_CONCURRENCY)
            return cls._cls_session, cls._cls_img_session

    def _cur_host(self):
        good = type(self)._good_host
        return good if good in getattr(self, 'hosts', []) else self.host

    def _ordered_hosts(self):
        # 上次成功 host 排第一，其余保持原序全部保留依次 fallback
        good = type(self)._good_host
        if good and good in self.hosts:
            return [good] + [h for h in self.hosts if h != good]
        return list(self.hosts)

    def _fetch(self, path):
        """单 host 优先顺序 fallback；timeout=(5,15)，正文读完复用连接。"""
        self._ensure_init()
        if path.startswith('http'):
            p = urlparse(path)
            path = p.path + (('?' + p.query) if p.query else '')
        if not path.startswith('/'):
            path = '/' + path
        self._diag = ['请求 %s' % path]
        # 详情/播放页一并短缓存：重复点开、切线路秒回
        cacheable = path.startswith(('/show/', '/xxoo', '/s/',
                                      '/voddetail/', '/v/', '/cn/video/'))
        if cacheable:
            with Spider._lock:
                hit = Spider._page_cache.get(path)
            if hit and hit[0] > time.monotonic():
                self._remember_img_key(hit[1])
                return hit[1]
        for host in self._ordered_hosts():
            if 'xxoo360.com' in host and path.startswith(
                    ('/show/', '/voddetail/', '/v/', '/s/')):
                # 备用站是原站结构（/cn/video/），MacCMS 路径必 404
                # （2026-12-22 实测）；跳过省 ~0.9s 无效等待，备用
                # 站保留给 /cn/ 路径，不撤下
                self._diag.append('%s 跳过 MacCMS 路径（结构不兼容）' % host)
                continue
            try:
                with self.session.get(
                        host + path,
                        headers=dict(self.headers, Referer=host + '/'),
                        timeout=self._TIMEOUT, verify=False,
                        stream=True) as rsp:
                    if rsp.status_code != 200:
                        raise ValueError('HTTP %d' % rsp.status_code)
                    chunks, size = [], 0
                    for chunk in rsp.iter_content(65536):
                        if chunk:
                            chunks.append(chunk)
                            size += len(chunk)
                        if size > 1500000:
                            break
                text = b''.join(chunks).decode('utf-8', 'ignore')
                low = text[:4000].lower()
                if not (len(text) > 500
                        and 'just a moment' not in low
                        and 'cf-challenge' not in low
                        and ('/cn/video/' in text or '/voddetail/' in text
                             or 'player_aaaa' in text or 'm3u8' in text
                             or 'xxoo' in low)):
                    raise ValueError('无效页')
                self._diag.append('%s 成功' % host)
                type(self)._good_host = host
                self._remember_img_key(text)
                if cacheable:
                    with Spider._lock:
                        Spider._page_cache[path] = (
                            time.monotonic() + 45, text)
                        while len(Spider._page_cache) > 48:
                            Spider._page_cache.pop(
                                next(iter(Spider._page_cache)), None)
                return text
            except Exception as exc:
                self._diag.append('%s 失败：%s %s' % (
                    host, type(exc).__name__, str(exc)[:100]))
        return ''

    def _diag_item(self):
        diag = getattr(self, '_diag', [])
        return {'vod_id': '__diag__',
                'vod_name': '⚠ XXOO 加载失败，点开看诊断',
                'vod_pic': '',
                'vod_remarks': (diag[-1][:40] if diag else '无响应')}

    def _diag_detail(self):
        return {'vod_id': '__diag__', 'vod_name': 'XXOO 诊断',
                'vod_pic': '', 'vod_remarks': '',
                'vod_content': '\n'.join(getattr(self, '_diag', []))
                + '\n镜像池：' + '、'.join(self.hosts),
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
        k, v = self._fallback_key_iv
        return bytes.fromhex(k), bytes.fromhex(v)

    def _fix_url(self, url):
        url = html.unescape(str(url or '')).strip()
        if url.startswith('//'):
            return 'https:' + url
        if url.startswith('/'):
            return self._cur_host() + url
        return url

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
        # 端口），siteKey 空用接口 key 'xxoo' 兜底，&v=6 破失败集。
        try:
            gen = getattr(self, 'proxyUrl', None)
            if callable(gen):
                made = gen({'type': 'img', 'url': pic})
                if isinstance(made, str) and made.startswith('http://127'):
                    return made + ('&v=6' if '?' in made else '?v=6')
        except Exception:
            pass
        site_key = getattr(self, 'siteKey', '') or 'xxoo'
        return ('proxy://do=py&siteKey=%s&type=img&url=%s&v=6'
                % (quote(str(site_key), safe=''), quote(pic, safe='')))

    def _direct_pic(self, pic):
        if (not pic or not pic.startswith('http')
                or '@Referer=' in pic or '@User-Agent=' in pic):
            return pic or ''
        return (pic + '#v=6@Referer=' + self._cur_host() + '/'
                + '@User-Agent=' + self._PIC_UA)

    def _proxy_pic(self, pic):
        # 镜像封面普通 jpg 直链直出；仅 eracdn 加密封面走 proxy 解密
        pic = self._fix_url(pic)
        if not pic.startswith('http'):
            return pic or ''
        if 'eracdn.com' not in pic:
            return self._direct_pic(pic)  # 普通 jpg 直链带头直出
        return self._proxy_img(pic)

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
        # eracdn 后端缓存+singleflight：同图并发只取图+解密一次，
        # 其余等缓存秒回；代理单线程排队时重复请求不再排队上游
        self._ensure_init()
        self._shared_sessions()
        for _ in range(2):
            with Spider._lock:
                hit = Spider._img_cache.get(url)
                if hit:
                    return hit
                if Spider._img_fail.get(url, 0) > time.monotonic():
                    return b'', ''
                ev = Spider._img_inflight.get(url)
                if ev is None:
                    ev = threading.Event()
                    Spider._img_inflight[url] = ev
                    leader = True
                else:
                    leader = False
            if not leader:
                ev.wait(15)
                continue
            try:
                with type(self)._img_sem:
                    result = self._fetch_img_inner(url)
                if not result[0]:
                    with Spider._lock:
                        Spider._img_fail[url] = time.monotonic() + 20
                return result
            finally:
                with Spider._lock:
                    Spider._img_inflight.pop(url, None)
                ev.set()
        with Spider._lock:
            return Spider._img_cache.get(url) or (b'', '')

    def _fetch_img_inner(self, url):
        with Spider._lock:
            hit = Spider._img_cache.get(url)
        if hit:
            return hit
        try:
            with self.img_session.get(
                    url,
                    headers={'User-Agent': self.headers['User-Agent'],
                             'Accept': 'image/avif,image/webp,image/*,*/*;q=0.8',
                             'Referer': self._cur_host() + '/',
                             'Origin': self._cur_host()},
                    timeout=self._IMG_TIMEOUT, verify=False,
                    stream=True) as rsp:
                if rsp.status_code != 200:
                    return b'', ''
                chunks, size = [], 0
                for chunk in rsp.iter_content(65536):
                    if chunk:
                        chunks.append(chunk)
                        size += len(chunk)
                    if size > 3000000:
                        break
            content = self._decrypt_img(b''.join(chunks)) or b''
            if not content:
                return b'', ''
            result = (content, self._img_ctype(content))
            with Spider._lock:
                old = Spider._img_cache.pop(url, None)
                if old:
                    Spider._img_cache_bytes -= len(old[0])
                Spider._img_cache[url] = result
                Spider._img_cache_bytes += len(content)
                while len(Spider._img_cache) > 400 or \
                        Spider._img_cache_bytes > 32 * 1024 * 1024:
                    _k, _v = next(iter(Spider._img_cache.items()))
                    del Spider._img_cache[_k]
                    Spider._img_cache_bytes -= len(_v[0])
            return result
        except Exception:
            return b'', ''

    def _clean(self, text):
        return re.sub(r'\s+', ' ', html.unescape(str(text or ''))).strip()

    def _parse_list(self, page):
        items, seen = [], set()
        page = page or ''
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
                          'vod_remarks': self._clean(aux.group(1)) if aux else ''})
        if items:
            return items
        for card in page.split('thumbnail group')[1:]:
            m = re.search(r'/cn/video/(\d+)', card)
            if not m:
                continue
            vid = m.group(1)
            pic_m = re.search(r'data-src="([^"]+)"', card)
            pic = html.unescape(pic_m.group(1)) if pic_m else ''
            title_m = re.search(r'alt="([^"]*)"', card)
            title = self._clean(title_m.group(1)) if title_m else ''
            if not title:
                title_m = re.search(r'/cn/video/%s"[^>]*>([^<]+)</a>' % vid, card)
                title = self._clean(title_m.group(1)) if title_m else ''
            dur_m = re.search(r'bg-gray-800/75[^>]*>([^<]+)</span>', card)
            if not title or vid in seen or _AD_RE.search(title):
                continue
            seen.add(vid)
            items.append({'vod_id': vid, 'vod_name': title,
                          'vod_pic': self._proxy_pic(pic),
                          'vod_remarks': self._clean(dur_m.group(1)) if dur_m else ''})
        if items:
            return items
        pics = re.findall(r'(?:src|data-src)="(https://img\.eracdn\.com/[^"]+)"', page)
        entries = []
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>',
                             page, re.S):
            try:
                data = json.loads(m.group(1))
            except Exception:
                continue
            for el in (data.get('mainEntity') or {}).get('itemListElement') or []:
                vid = re.search(r'/cn/video/(\d+)', el.get('url', ''))
                if vid:
                    entries.append((vid.group(1), el.get('name', '')))
        for i, (vid, title) in enumerate(entries):
            title = self._clean(title)
            if not title or vid in seen or _AD_RE.search(title):
                continue
            seen.add(vid)
            items.append({'vod_id': vid, 'vod_name': title,
                          'vod_pic': self._proxy_pic(pics[i]) if i < len(pics) else '',
                          'vod_remarks': ''})
        return items

    def homeContent(self, filter=False):
        return {'class': [{'type_id': tid, 'type_name': name}
                          for tid, name in _CATEGORIES],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        items = self._parse_list(self._fetch('/xxoo'))
        return {'list': items or [self._diag_item()]}  # 首页全量不削减

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        path = ('/show/%s/page/%d/' % (tid, pg)) if str(tid).isdigit() \
            else ('/cn/%s?page=%d' % (tid, pg))
        page = self._fetch(path)
        items = self._parse_list(page)
        if not items:
            return {'list': [self._diag_item()], 'page': pg,
                    'pagecount': pg, 'limit': 1, 'total': 0}
        m = re.search(r'第\s*\d+\s*/\s*(\d+)\s*页', page or '')
        site_pc = int(m.group(1)) if m else pg
        if str(tid).isdigit():
            pages = [int(x) for x in re.findall(
                r'/show/%s/page/(\d+)/' % tid, page or '')]
            if pages:
                site_pc = max(pages)
        site_pc = max(site_pc, pg)
        return {'list': items, 'page': pg, 'pagecount': site_pc,
                'limit': len(items), 'total': site_pc * len(items)}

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
                pic_m = re.search(r'property="og:image" content="([^"]+)"', page)
                pic = html.unescape(pic_m.group(1)) if pic_m else ''
                if not pic:
                    pic_m = re.search(r'<img[^>]+src="(https?://[^"]+\.jpg[^"]*)"', page)
                    pic = html.unescape(pic_m.group(1)) if pic_m else ''
                return {'vod_id': vid, 'vod_name': title or vid,
                        'vod_pic': self._proxy_pic(pic), 'vod_remarks': '',
                        'vod_content': '',
                        'vod_play_from': '$$$'.join('线路%d' % n for n in lines) or 'XXOO',
                        'vod_play_url': '$$$'.join('播放$%s-%d' % (vid, n) for n in lines)
                        or ('播放$' + vid)}
        page = self._fetch('/cn/video/' + vid)
        if not page:
            return self._diag_detail()
        title = ''
        m = re.search(r'property="og:title" content="([^"]+)"', page)
        if m:
            title = self._clean(m.group(1)).split(' - XXOO')[0].strip()
        if not title:
            m = re.search(r'<title>([^<]+)</title>', page)
            if m:
                title = self._clean(m.group(1)).split(' - XXOO')[0].strip()
        pic = ''
        m = re.search(r'(?:data-poster|poster)="([^"]+)"', page)
        if m:
            pic = html.unescape(m.group(1))
        if not pic:
            m = re.search(r'property="og:image" content="([^"]+)"', page)
            if m and 'video-poster' not in m.group(1):
                pic = m.group(1)
        m = re.search(r'property="og:description" content="([^"]+)"', page)
        return {'vod_id': vid, 'vod_name': title or vid,
                'vod_pic': self._proxy_pic(pic), 'vod_remarks': '',
                'vod_content': self._clean(m.group(1)) if m else '',
                'vod_play_from': 'XXOO', 'vod_play_url': '播放$' + vid}

    def detailContent(self, ids=None):
        if isinstance(ids, (list, tuple)):
            id_list = [str(i) for i in ids if str(i).strip()]
        else:
            id_list = [str(ids)] if str(ids).strip() else []
        return {'list': [self._detail_one(v) for v in id_list]}

    def searchContent(self, key, quick=False, pg='1'):
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        path = '/s/?wd=' + quote(str(key)) + \
            ('&page=%d' % pg if pg > 1 else '')
        page = self._fetch(path)
        items = self._parse_list(page)
        if not items:
            path = '/?q=' + quote(str(key)) + \
                ('&page=%d' % pg if pg > 1 else '')
            page = self._fetch(path)
            items = self._parse_list(page)
        if not items:
            return {'list': [self._diag_item()], 'page': pg,
                    'pagecount': pg, 'limit': 1, 'total': 0}
        site_pc = pg + 1 if ('page=%d' % (pg + 1)) in (page or '') else pg
        return {'list': items, 'page': pg, 'pagecount': site_pc,
                'limit': len(items), 'total': site_pc * len(items)}

    def _is_media(self, url):
        p = urlparse(str(url or ''))
        return p.scheme in ('http', 'https') and bool(
            re.search(r'\.(?:m3u8|mp4)(?:$|[?#])', p.path, re.I))

    def playerContent(self, flag, id, vipFlags=None):
        # 实时解析明文 m3u8 直接 parse:0，无播放前探测
        self._ensure_init()
        vid = str(id or '').strip()
        if vid == '__diag__':
            return {'parse': 1, 'playUrl': '', 'url': '', 'header': '{}'}
        referer = self._cur_host() + '/cn/video/' + vid
        url = vid if self._is_media(vid) else ''
        mm = re.match(r'^(\d+)-(\d+)$', vid)
        if mm and not url:
            referer = self._cur_host() + '/v/%s-%s-1/' % mm.groups()
            page = self._fetch('/v/%s-%s-1/' % mm.groups())
            pm = re.search(r'player_aaaa=(\{.*?\})\s*</script>', page or '', re.S)
            if pm:
                try:
                    url = json.loads(pm.group(1)).get('url', '')
                except Exception:
                    url = ''
            if not url:
                um = re.search(r'"url"\s*:\s*"([^"]+\.m3u8[^"]*)"', page or '')
                url = um.group(1).replace('\\/', '/') if um else ''
        if not url and not mm:
            page = self._fetch('/cn/video/' + vid)
            m = re.search(r'id="vod-player"[^>]*data-url="([^"]+)"', page or '') \
                or re.search(r'data-url="(https?://[^"]+\.m3u8[^"]*)"', page or '') \
                or re.search(r'https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*', page or '')
            url = html.unescape(m.group(1) if m and m.groups()
                                else (m.group(0) if m else ''))
        header = json.dumps({'User-Agent': self.headers['User-Agent'],
                             'Referer': referer, 'Origin': self._cur_host()})
        if url:
            return {'parse': 0, 'playUrl': '', 'url': url, 'header': header}
        return {'parse': 1, 'playUrl': '', 'url': referer, 'header': header}

    def localProxy(self, param):
        self._ensure_init()
        try:
            if isinstance(param, str):
                param = json.loads(param)
            param = dict(param or {})
            ptype, url = param.get('type', ''), str(param.get('url') or '')
            if ptype not in ('img', 'hls', 'ts', 'key') or not url:
                return [404, 'text/plain', b'', {'Cache-Control': 'no-store', 'Content-Length': '0'}]
            if ptype == 'img':
                content, ctype = self._fetch_img(url)
                if not content:
                    return [404, 'text/plain', b'', {'Cache-Control': 'no-store', 'Content-Length': '0'}]
                content = bytes(content)
                # 成功 public,max-age=86400：壳缓存后不再进单线程
                # 串行队；后端缓存+singleflight 兜底首取极速
                return [200, ctype, content,
                        {'Cache-Control': 'public, max-age=86400',
                         'Content-Length': str(len(content))}]
            with self.img_session.get(
                    url,
                    headers={'User-Agent': self.headers['User-Agent'],
                             'Referer': self.host + '/', 'Origin': self.host},
                    timeout=self._TIMEOUT, verify=False,
                    stream=True) as rsp:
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
            if status != 200 or not content:
                return [404, 'text/plain', b'', {'Cache-Control': 'no-store', 'Content-Length': '0'}]
            if ptype == 'hls':
                try:
                    proxy = self.getProxyUrl()
                except Exception:
                    proxy = ''
                if not proxy:
                    content = bytes(content)
                    return [200, 'application/vnd.apple.mpegurl', content,
                            {'Content-Length': str(len(content))}]
                site_key = getattr(self, 'siteKey', '') or ''
                if site_key and 'siteKey=' not in proxy:
                    proxy += ('&' if '?' in proxy else '?') + \
                        'siteKey=' + quote(str(site_key), safe='')
                lines = []
                for line in content.decode('utf-8', 'ignore').splitlines():
                    if line.startswith('#EXT-X-KEY') and 'URI="' in line:
                        line = re.sub(
                            r'URI="([^"]+)"',
                            lambda mm: 'URI="%s&type=key&url=%s"' % (
                                proxy, quote(urljoin(url, mm.group(1)), safe='')),
                            line)
                    elif line.strip() and not line.startswith('#'):
                        line = '%s&type=ts&url=%s' % (
                            proxy, quote(urljoin(url, line.strip()), safe=''))
                    lines.append(line)
                body = '\n'.join(lines).encode('utf-8')
                return [200, 'application/vnd.apple.mpegurl', body,
                        {'Content-Length': str(len(body))}]
            content = bytes(content)
            return [200, ctype_hdr, content,
                    {'Content-Length': str(len(content))}]
        except Exception:
            return [404, 'text/plain', b'', {'Cache-Control': 'no-store', 'Content-Length': '0'}]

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
