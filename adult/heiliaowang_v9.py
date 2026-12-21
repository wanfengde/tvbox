# -*- coding: utf-8 -*-
# 黑料网 v9 - OK影视+ 干净重写(2026-12-20 主动排查同类问题)
# v7问题: 核心+v4/v5/v6/v7四层补丁叠加(约33KB);v4层 with _V4_LOCK
# 包住整个多域名请求循环锁内发请求(单次最长7秒),用户连点分类串行排队;
# 每实例新建Session逐类重新DNS+TLS+重定向握手;核心_fetch再顺序试域名
# 与v4层叠加;分类页200-330KB冷请求1.6-4秒,无预取,慢网络后面分类超时。
# v8最优一次做全: 锁只护缓存不护网络,类级共享Session连接复用,
# 镜像按实测最坏延迟排序(国内镜像在前/官方域名兜底),单域名(1.0,2.5)
# 快速切换,总封顶6秒最多3域名(流式读超封顶即弃),坏域名熔断60秒,
# 页面+分类结果长缓存30分钟/失败回退旧缓存/壳缓存存分类结果,
# 首页后预取全部分类(等用户空闲2秒,短预算3.5秒,不阻塞用户请求),
# homeContent零秒只出分类,列表限24条,分类第1页用规范路径少一次重定向。
# 封面加密图: proxyUrl(params)带siteKey生成+proxy(param)承接解密
# (Crypto优先,纯Python AES兜底);详情只取data-config的video原线路
# (广告字段哈希黑名单剔除,player.php加密播放串行紧预算),播放parse:0不探活。
import base64
import html
import json
import re
import sys
import threading
import time
from urllib.parse import quote

sys.path.append('..')
from base.spider import Spider

# ---- 纯 Python AES-128-CBC 解密兜底(壳内无 Crypto 时用) ----
_IMG_SBOX = []
_IMG_INV_SBOX = []
_IMG_TD = None
_IMG_RCON = [1, 2, 4, 8, 16, 32, 64, 128, 27, 54]


def _img_init_sbox():
    if _IMG_SBOX:
        return
    p = q = 1
    sbox = [0] * 256
    while True:
        p = p ^ ((p << 1) & 0xFF) ^ (0x1B if p & 0x80 else 0)
        q ^= (q << 1) & 0xFF
        q ^= (q << 2) & 0xFF
        q ^= (q << 4) & 0xFF
        q &= 0xFF
        if q & 0x80:
            q ^= 0x09
        x = q
        s = q
        for _ in range(4):
            s = ((s << 1) | (s >> 7)) & 0xFF
            x ^= s
        sbox[p] = (x ^ 0x63) & 0xFF
        if p == 1:
            break
    sbox[0] = 0x63
    _IMG_SBOX.extend(sbox)
    inv = [0] * 256
    for i, v in enumerate(sbox):
        inv[v] = i
    _IMG_INV_SBOX.extend(inv)


def _img_expand_key(key):
    _img_init_sbox()
    w = list(key)
    for i in range(4, 44):
        temp = w[(i - 1) * 4:i * 4]
        if i % 4 == 0:
            temp = temp[1:] + temp[:1]
            temp = [_IMG_SBOX[b] for b in temp]
            temp[0] ^= _IMG_RCON[i // 4 - 1]
        for j in range(4):
            w.append(w[(i - 4) * 4 + j] ^ temp[j])
    return w


def _img_gf(a, b):
    r = 0
    while b:
        if b & 1:
            r ^= a
        a = ((a << 1) ^ (0x1B if a & 0x80 else 0)) & 0xFF
        b >>= 1
    return r


def _img_td_tables():
    global _IMG_TD
    if _IMG_TD is not None:
        return _IMG_TD
    _img_init_sbox()
    mul = {c: [_img_gf(i, c) for i in range(256)] for c in (9, 11, 13, 14)}
    td0, td1, td2, td3 = [], [], [], []
    for x in range(256):
        v = _IMG_INV_SBOX[x]
        a, b, c, d = mul[14][v], mul[9][v], mul[13][v], mul[11][v]
        td0.append((a << 24) | (b << 16) | (c << 8) | d)
        td1.append((d << 24) | (a << 16) | (b << 8) | c)
        td2.append((c << 24) | (d << 16) | (a << 8) | b)
        td3.append((b << 24) | (c << 16) | (d << 8) | a)
    _IMG_TD = (td0, td1, td2, td3, mul)
    return _IMG_TD


def _img_aes_cbc_decrypt(data, key, iv):
    td0, td1, td2, td3, mul = _img_td_tables()
    w = _img_expand_key(key)
    words = [int.from_bytes(bytes(w[i * 4:i * 4 + 4]), 'big')
             for i in range(44)]

    def inv_mix_word(x):
        a, b, c, d = (x >> 24) & 255, (x >> 16) & 255, (x >> 8) & 255, x & 255
        return (((mul[14][a] ^ mul[11][b] ^ mul[13][c] ^ mul[9][d]) << 24)
                | ((mul[9][a] ^ mul[14][b] ^ mul[11][c] ^ mul[13][d]) << 16)
                | ((mul[13][a] ^ mul[9][b] ^ mul[14][c] ^ mul[11][d]) << 8)
                | (mul[11][a] ^ mul[13][b] ^ mul[9][c] ^ mul[14][d]))

    rk = [words[40:44]]
    for r in range(9, 0, -1):
        rk.append([inv_mix_word(x) for x in words[r * 4:r * 4 + 4]])
    rk.append(words[0:4])
    inv = _IMG_INV_SBOX
    out = bytearray()
    prev = int.from_bytes(iv, 'big')
    for i in range(0, len(data) - 15, 16):
        blk = data[i:i + 16]
        s = [int.from_bytes(blk[j * 4:j * 4 + 4], 'big') ^ rk[0][j]
             for j in range(4)]
        for r in range(1, 10):
            k = rk[r]
            s = [td0[(s[0] >> 24) & 255] ^ td1[(s[3] >> 16) & 255]
                 ^ td2[(s[2] >> 8) & 255] ^ td3[s[1] & 255] ^ k[0],
                 td0[(s[1] >> 24) & 255] ^ td1[(s[0] >> 16) & 255]
                 ^ td2[(s[3] >> 8) & 255] ^ td3[s[2] & 255] ^ k[1],
                 td0[(s[2] >> 24) & 255] ^ td1[(s[1] >> 16) & 255]
                 ^ td2[(s[0] >> 8) & 255] ^ td3[s[3] & 255] ^ k[2],
                 td0[(s[3] >> 24) & 255] ^ td1[(s[2] >> 16) & 255]
                 ^ td2[(s[1] >> 8) & 255] ^ td3[s[0] & 255] ^ k[3]]
        k = rk[10]
        plain = bytearray()
        for j in range(4):
            word = bytes([inv[(s[j] >> 24) & 255],
                          inv[(s[(j - 1) % 4] >> 16) & 255],
                          inv[(s[(j - 2) % 4] >> 8) & 255],
                          inv[s[(j - 3) % 4] & 255]])
            plain += (int.from_bytes(word, 'big') ^ k[j]).to_bytes(4, 'big')
        cur = int.from_bytes(blk, 'big')
        out += (int.from_bytes(plain, 'big') ^ prev).to_bytes(16, 'big')
        prev = cur
    return bytes(out)


class Spider(Spider):
    _CACHE = {}
    _RESULT = {}
    _GOOD = ''
    _BAD = {}
    _SESSION = None
    _LOCK = threading.Lock()
    _PREFETCHED = False
    _LAST_USER = 0.0

    NAME = '黑料网'
    CACHE_PREFIX = 'heiliaowangv8:'
    IMG_KEY = b'f5d965df75336270'
    IMG_IV = b'97b60394abc2fbe1'
    HOSTS = ['https://a1.jbkjahkk.cc', 'https://b2.jbkjahkk.cc', 'https://og4mb.jbkjahkk.cc', 'https://heiliao.com']
    CLASSES = [('hlcg', '最新黑料'), ('jrrs', '今日热瓜'), ('jqrm', '热门黑料'), ('lsdg', '经典黑料'), ('whhl', '网红黑料'), ('mxcw', '明星丑闻'), ('djbl', '独家爆料'), ('fczq', '反差专区'), ('thzq', '探花专区'), ('whhj', '网黄合集'), ('yqby', '有求必应'), ('ysdj', '成人短剧'), ('ycsq', '原创社区'), ('ttsq', '推特社区'), ('shxw', '社会新闻'), ('gchl', '官场爆料'), ('qqqw', '全球奇闻'), ('hlbg', '黑料爆改'), ('syzy', '深夜综艺'), ('mrrb', '日榜黑料'), ('zbjx', '周榜精选'), ('ybrg', '月榜热瓜')]
    HOME_SLUG = 'hlcg'
    DETAIL_SUF = '/'
    REFERER = 'https://heiliao.com/'
    CAT_STYLE = 'root'
    SEARCH_STYLE = 'index'
    BLOCK = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生', '校园', '偷拍', '偷窥', '监控', '乱伦', '强奸', '换脸', '去衣', '私拍流出', '私密视频流出', '视频泄密', '广告', '推广', '点击下载', '下载APP', '官方入口', '注册送')
    UA = ('Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 '
          '(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36')

    def getName(self):
        return self.NAME

    def init(self, extend=''):
        self.hosts = list(self.HOSTS)
        self.host = self.hosts[0]
        self.headers = {'User-Agent': self.UA,
                        'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
                        'Accept-Language': 'zh-CN,zh;q=0.9',
                        'Accept-Encoding': 'gzip'}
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

    def _shell_get(self, key):
        try:
            v = self.getCache(key)
            if isinstance(v, str) and v:
                return json.loads(v)
        except Exception:
            pass
        return None

    def _shell_set(self, key, data):
        try:
            self.setCache(key, json.dumps(data, ensure_ascii=False))
        except Exception:
            pass

    def _fetch(self, path, user=True, referer=''):
        cls = type(self)
        if user:
            cls._LAST_USER = time.time()
        if self.session is None:
            return ''
        with cls._LOCK:
            hit = cls._CACHE.get(path)
        if hit and time.time() - hit[0] < 1800:
            return hit[1]
        hosts = list(self.hosts)
        good = cls._GOOD
        if good in hosts:
            hosts.remove(good)
            hosts.insert(0, good)
        now = time.time()
        hosts.sort(key=lambda h: 1 if cls._BAD.get(h, 0) > now else 0)
        is_player = path.startswith('/player.php')
        deadline = time.time() + (6 if user else 3.5)
        read_cap = 2.5 if user else 1.5
        for host in hosts[:3]:
            remain = deadline - time.time()
            if remain < 1.0:
                break
            try:
                r = self.session.get(
                    host + path,
                    headers=dict(self.headers,
                                 Referer=referer or host + '/'),
                    timeout=(1.0, max(0.8, min(read_cap, remain - 0.5))),
                    verify=False, stream=True)
                chunks = []
                size = 0
                for chunk in r.iter_content(65536):
                    if chunk:
                        chunks.append(chunk)
                        size += len(chunk)
                    if time.time() > deadline or size > 1500000:
                        break
                r.close()
                text = b''.join(chunks).decode('utf-8', 'ignore')
                low = text[:4000].lower()
                ok = (r.status_code == 200 and len(text) > 500
                      and 'checkpoint' not in low
                      and 'just a moment' not in low
                      and ('eval(function' in text if is_player else
                           ('/archives/' in text or 'post-card' in text
                            or 'm3u8' in text)))
                if ok:
                    with cls._LOCK:
                        cls._GOOD = host
                        cls._BAD.pop(host, None)
                        cls._CACHE[path] = (time.time(), text)
                    self.host = host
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
                continue
        if hit:
            return hit[1]
        return ''

    @staticmethod
    def _clean(text):
        return html.unescape(re.sub(r'<[^>]+>', '', text or '')).strip()

    def _blocked(self, title):
        return any(w in (title or '') for w in self.BLOCK)

    def _pic_url(self, pic):
        pic = html.unescape((pic or '').strip())
        m = re.match(r'^(https?://[^/?#]+)([^?#]*)(.*)$', pic, re.S)
        if m:
            pic = m.group(1) + re.sub(r'/+', '/', m.group(2)) + m.group(3)
        if not pic.startswith('http'):
            return pic
        try:
            return self.proxyUrl({'type': 'img', 'url': pic})
        except Exception:
            pass
        try:
            base = self.getProxyUrl() or ''
            key = getattr(self, 'siteKey', '') or ''
            if base and key:
                sep = '&' if '?' in base else '?'
                return (base + sep + 'siteKey=' + quote(key, safe='')
                        + '&type=img&url=' + quote(pic, safe=''))
        except Exception:
            pass
        return pic

    def _parse_list(self, page):
        items, seen = [], set()
        pats = [
            (re.compile(r'href="(?:https?://[^"]*)?/archives/(\d+)'
                        r'(?:\.html|/)"[\s\S]{0,1500}?'
                        r'(?:[xz]-(?:bg|image)-loader-url="([^"]+)"'
                        r'|loadBannerDirect\(\'([^\']+)\')'
                        r'[\s\S]{0,3000}?post-card-(?:bottom-)?title"'
                        r'[^>]*>(?:\s*<p[^>]*>)?\s*([^<]+)<'), (2, 3, 4)),
            (re.compile(r'href="(?:https?://[^"]*)?/archives/(\d+)/"'
                        r'[\s\S]{0,1200}?z-image-loader-url="([^"]+)"'
                        r'[\s\S]{0,2500}?<h3[^>]*>([^<]+)</h3>'),
             (2, None, 3)),
        ]
        for pat, (gpic, gpic2, gtitle) in pats:
            for m in pat.finditer(page or ''):
                vid = m.group(1)
                pic = html.unescape(m.group(gpic)
                                    or (m.group(gpic2) if gpic2 else '')
                                    or '')
                title = self._clean(m.group(gtitle))
                if vid in seen or not title or self._blocked(title):
                    continue
                seen.add(vid)
                items.append({'vod_id': vid, 'vod_name': title[:80],
                              'vod_pic': self._pic_url(pic),
                              'vod_remarks': ''})
                if len(items) >= 24:
                    return items
            if len(items) >= 5:
                return items
        if len(items) < 5:
            for m in re.finditer(
                    r'href="/archives/(\d+)/"[\s\S]{0,800}?<img[^>]+'
                    r'(?:z-image-loader-url|src)="([^"]+)"[^>]*'
                    r'alt="([^"]+)"', page or ''):
                vid, title = m.group(1), self._clean(m.group(3))
                if vid in seen or not title or self._blocked(title):
                    continue
                seen.add(vid)
                items.append({'vod_id': vid, 'vod_name': title[:80],
                              'vod_pic': self._pic_url(
                                  html.unescape(m.group(2))),
                              'vod_remarks': ''})
                if len(items) >= 24:
                    break
        if len(items) < 5:
            for m in re.finditer(r'"@id":\s*"[^"]*/archives/(\d+)/?",\s*'
                                 r'"name":\s*"([^"]+)"', page or ''):
                vid, title = m.group(1), self._clean(m.group(2))
                if vid in seen or not title or self._blocked(title):
                    continue
                seen.add(vid)
                items.append({'vod_id': vid, 'vod_name': title[:80],
                              'vod_pic': '', 'vod_remarks': ''})
        return items[:24]

    @staticmethod
    def _pg(pg):
        try:
            return max(1, int(pg))
        except Exception:
            return 1

    def _slug(self, tid):
        tid = ('' if tid is None else str(tid)).strip().strip('/')
        for slug, name in self.CLASSES:
            if tid in (slug, name):
                return slug
        if tid.isdigit() and int(tid) < len(self.CLASSES):
            return self.CLASSES[int(tid)][0]
        m = re.search(r'category/([A-Za-z0-9_-]+)', tid)
        if m:
            return m.group(1)
        head = tid.split('/')[0]
        return head if head in [c[0] for c in self.CLASSES] else tid

    def _cat_path(self, slug, pg):
        if self.CAT_STYLE == 'root':
            return ('/%s/' % slug if pg == 1
                    else '/%s/page/%s/' % (slug, pg))
        return ('/category/%s/' % slug if pg == 1
                else '/category/%s/%s/' % (slug, pg))

    def _cat_result(self, slug, pg, user=True):
        cls = type(self)
        key = '%s:%s' % (slug, pg)
        with cls._LOCK:
            hit = cls._RESULT.get(key)
        if hit and time.time() - hit[0] < 1800:
            return hit[1], hit[2]
        page = self._fetch(self._cat_path(slug, pg), user=user)
        items = self._parse_list(page)
        if items:
            if self.CAT_STYLE == 'root':
                pages = [int(x) for x in re.findall(
                    r'/%s/page/(\d+)/' % re.escape(slug), page)]
            else:
                pages = [int(x) for x in re.findall(
                    r'/category/%s/(\d+)/' % re.escape(slug), page)]
            pagecount = max(pages) if pages else pg
            with cls._LOCK:
                cls._RESULT[key] = (time.time(), items, pagecount)
            if user:
                self._shell_set(self.CACHE_PREFIX + key,
                                {'items': items, 'pagecount': pagecount})
            return items, pagecount
        if hit:
            return hit[1], hit[2]
        shell = self._shell_get(self.CACHE_PREFIX + key)
        if isinstance(shell, dict) and shell.get('items'):
            return shell['items'], int(shell.get('pagecount') or pg)
        return [], pg

    def homeContent(self, filter=False):
        self._start_prefetch()
        return {'class': [{'type_id': t, 'type_name': n}
                           for t, n in self.CLASSES],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        items, _pc = self._cat_result(self.HOME_SLUG, 1)
        self._start_prefetch()
        return {'list': items[:24]}

    def _start_prefetch(self):
        cls = type(self)
        with cls._LOCK:
            if cls._PREFETCHED or self.session is None:
                return
            cls._PREFETCHED = True

        def run():
            fails = 0
            for slug, _name in self.CLASSES:
                if fails >= 3:
                    break
                key = '%s:1' % slug
                with cls._LOCK:
                    hit = cls._RESULT.get(key)
                if hit and time.time() - hit[0] < 1800:
                    continue
                while time.time() - cls._LAST_USER < 2.0:
                    time.sleep(0.2)
                items, _pc = self._cat_result(slug, 1, user=False)
                fails = fails + 1 if not items else 0
                time.sleep(0.15)

        try:
            threading.Thread(target=run, daemon=True).start()
        except Exception:
            pass

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = self._pg(pg)
        slug = self._slug(tid)
        items, pagecount = self._cat_result(slug, pg)
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                'limit': 24, 'total': pagecount * (len(items) or 20)}

    @staticmethod
    def _unpack(s):
        m = re.search(r"\}\('(.*)',(\d+),(\d+),'([^']*)'\.split\('\|'\)",
                      s or '', re.S)
        if not m:
            return ''
        p, a, c, k = (m.group(1), int(m.group(2)), int(m.group(3)),
                      m.group(4).split('|'))

        def e(n):
            return ('' if n < a else e(n // a)) + (
                chr(n % a + 29) if n % a > 35
                else '0123456789abcdefghijklmnopqrstuvwxyz'[n % a])

        d = {e(i): (k[i] or e(i)) for i in range(c)}
        return re.sub(r'\b\w+\b', lambda x: d.get(x.group(0), x.group(0)), p)

    @staticmethod
    def _cfg_lines(cfgs):
        # 只留原视频:每份 data-config 的 video 线路;广告字段哈希全剔
        ad_hashes, lines = set(), []

        def hashes(u):
            return set(re.findall(r'/videos5/([0-9a-f]{32})/', str(u or '')))

        for d in cfgs:
            for k, v in d.items():
                if 'ad' in k:
                    ad_hashes |= hashes(json.dumps(v, ensure_ascii=False))
        single = []
        for d in cfgs:
            v = d.get('video') or {}
            urls = [x.get('url') for x in (v.get('urls') or [])
                    if isinstance(x, dict)]
            if urls:
                for i, u in enumerate(urls):
                    u = html.unescape(str(u or '')).replace('\\/', '/')
                    u = re.sub(r'[\s\x00-\x1f]+', '', u).strip('"\'')
                    if not (u.startswith('http') and '.m3u8' in u):
                        continue
                    if hashes(u) & ad_hashes:
                        continue
                    while len(lines) <= i:
                        lines.append([])
                    if u not in lines[i]:
                        lines[i].append(u)
            elif v.get('url'):
                u = html.unescape(str(v['url'])).replace('\\/', '/')
                u = re.sub(r'[\s\x00-\x1f]+', '', u).strip('"\'')
                if (u.startswith('http') and '.m3u8' in u
                        and not (hashes(u) & ad_hashes)
                        and u not in single):
                    single.append(u)
        lines = [l for l in lines if l]
        if single:
            lines.append(single)
        return lines, ad_hashes

    def _play_lines(self, page, vid):
        cfgs = []
        for c in re.findall(r"(?:data-config|config)='(\{.*?\})'",
                            page or '', re.S):
            try:
                cfgs.append(json.loads(html.unescape(c)))
            except Exception:
                pass
        lines, ad_hashes = self._cfg_lines(cfgs)
        if lines:
            return lines
        # player.php 加密播放(吃瓜爆料网等):串行紧预算,不竞速
        try:
            box = re.search(r'player-box-([0-9a-f]+)', page or '')
            hexes = re.findall(r'\b[0-9a-f]{200,}\b', page or '')
            if box and hexes:
                path = ('/player.php?enc=%s&f=%s&g=%d'
                        % (max(hexes, key=len), box.group(1),
                           int(time.time() * 1000)))
                good = type(self)._GOOD or self.hosts[0]
                packed = self._fetch(
                    path, referer=good + '/archives/%s%s'
                    % (vid, self.DETAIL_SUF))
                un = self._unpack(packed)
                for tok in re.findall(r'[A-Za-z0-9+/=]{200,}', un):
                    try:
                        cfgs.append(json.loads(base64.b64decode(tok).decode(
                            'utf-8', 'ignore')))
                    except Exception:
                        continue
                lines, ad_hashes = self._cfg_lines(cfgs)
                if lines:
                    return lines
                urls, seen = [], set()
                for u in re.findall(
                        r'https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*',
                        un.replace('\\/', '/')):
                    h = set(re.findall(r'/videos5/([0-9a-f]{32})/', u))
                    if u not in seen and not (h & ad_hashes):
                        seen.add(u)
                        urls.append(u)
                if urls:
                    return [urls]
        except Exception:
            pass
        return []

    def detailContent(self, ids):
        try:
            vid = ids[0] if isinstance(ids, (list, tuple)) else ids
            m = re.search(r'(\d+)', str(vid or ''))
            vid = m.group(1) if m else str(vid or '')
            page = self._fetch('/archives/%s%s' % (vid, self.DETAIL_SUF))
            if not page:
                return {'list': []}
            tm = re.search(r'<title>(.*?)</title>', page, re.S)
            title = self._clean(tm.group(1)).split('|')[0].strip() if tm else ''
            pm = re.search(r'property="og:image"\s+content="([^"]+)"', page)
            pic = html.unescape(pm.group(1)) if pm else ''
            if not pic:
                pm = re.search(r'[xz]-(?:bg|image)-loader-url="([^"]+)"',
                               page)
                pic = html.unescape(pm.group(1)) if pm else ''
            dm = re.search(r'property="og:description"\s+content="([^"]*)"',
                           page)
            desc = self._clean(dm.group(1)) if dm else ''
            lines = self._play_lines(page, vid)
            play_from = '$$$'.join('线路%d' % (i + 1)
                                   for i in range(len(lines)))
            play_url = '$$$'.join(
                '#'.join('%s$%s' % ('播放' if j == 0 else '播放%d' % (j + 1), u)
                         for j, u in enumerate(line)) for line in lines)
            return {'list': [{'vod_id': vid, 'vod_name': title,
                               'vod_pic': self._pic_url(pic),
                               'type_name': self.NAME, 'vod_year': '',
                               'vod_remarks': '', 'vod_content': desc,
                               'vod_play_from': play_from,
                               'vod_play_url': play_url}]}
        except Exception:
            return {'list': []}

    def searchContent(self, key, quick=False, pg=1):
        pg = self._pg(pg)
        if self._blocked(str(key or '')):
            return {'list': [], 'page': pg, 'pagecount': pg,
                    'limit': 0, 'total': 0}
        try:
            if self.SEARCH_STYLE == 'index':
                path = ('/index/search?keyword=%s&page=%s'
                        % (quote(str(key or '')), pg))
            else:
                path = '/search/%s/%s/' % (quote(str(key or '')), pg)
            items = self._parse_list(self._fetch(path))
        except Exception:
            items = []
        return {'list': items, 'page': pg,
                'pagecount': pg + 1 if len(items) >= 12 else pg,
                'limit': 24, 'total': len(items)}

    def playerContent(self, flag, id, vipFlags=None):
        url = re.sub(r'[\s\x00-\x1f]+', '', str(id or ''))
        url = url.replace('\\r', '').replace('\\n', '').replace('\\/', '/')
        return {'parse': 0, 'playUrl': '', 'url': url,
                'header': json.dumps({'User-Agent': self.UA,
                                      'Referer': self.REFERER})}

    @staticmethod
    def _ctype(content):
        if content[:3] == b'\xff\xd8\xff':
            return 'image/jpeg'
        if content[:8] == b'\x89PNG\r\n\x1a\n':
            return 'image/png'
        if content[:4] == b'GIF8':
            return 'image/gif'
        if content[:4] == b'RIFF' and content[8:12] == b'WEBP':
            return 'image/webp'
        return ''

    def _decrypt_img(self, data):
        try:
            dec = None
            try:
                from Crypto.Cipher import AES
                dec = AES.new(self.IMG_KEY, AES.MODE_CBC,
                              self.IMG_IV).decrypt(data)
            except ImportError:
                dec = _img_aes_cbc_decrypt(data, self.IMG_KEY, self.IMG_IV)
            if dec[:3] == b'\xff\xd8\xff':
                end = dec.rfind(b'\xff\xd9')
                return dec[:end + 2] if end != -1 else dec
            if self._ctype(dec):
                pad = dec[-1]
                return dec[:-pad] if 0 < pad <= 16 else dec
        except Exception:
            pass
        return None

    def proxy(self, param):
        try:
            if isinstance(param, str):
                param = json.loads(param)
            param = param or {}
            url = param.get('url', '')
            if param.get('type') != 'img' or not url:
                return [404, 'text/plain', '', {}]
            cands = [url]
            # v9封面审计(2026-12-21): pic.biacea/ksfwni/utukdp.cn三图床
            # 同路径同哈希完全互换(实测),原图床被墙时proxy内换图床解密,
            # 不再单图床单点(黑料系四站共用pic.biacea.cn)。
            if re.match(r'https?://pic\.[a-z0-9]+\.cn/', url):
                for _h in ('pic.biacea.cn', 'pic.ksfwni.cn',
                           'pic.utukdp.cn'):
                    _u = re.sub(r'^(https?://)[^/]+',
                                r'\g<1>' + _h, url)
                    if _u not in cands:
                        cands.append(_u)
            if url.startswith('https://'):
                cands.append('http://' + url[8:])
            import requests
            getter = self.session.get if self.session else requests.get
            for cand in cands:
                try:
                    r = getter(cand, headers={'User-Agent': self.UA,
                                              'Referer': self.REFERER},
                               timeout=(2, 5), verify=False)
                    content = r.content or b''
                    if content and not self._ctype(content):
                        content = self._decrypt_img(content) or b''
                    if content and self._ctype(content):
                        return [200, self._ctype(content), content, {}]
                except Exception:
                    continue
            return [404, 'text/plain', '', {}]
        except Exception:
            return [404, 'text/plain', '', {}]

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',
                              str(url or ''), re.I))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass
