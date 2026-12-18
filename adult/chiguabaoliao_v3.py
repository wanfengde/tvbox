# -*- coding: utf-8 -*-
# 吃瓜爆料网 极简版：requests+re，国内镜像多域名短超时，失败返回空结构
import base64
import html
import json
import re
import sys
import time
from urllib.parse import quote

sys.path.append('..')
from base.spider import Spider

# ---- 纯 Python AES-128-CBC 解密兜底（壳内无 Crypto/cryptography 时用）----
# S 盒生成与密钥扩展取自瓜子源；解密用逆 T 表，200KB 图约 0.3 秒量级。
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
    words = [int.from_bytes(bytes(w[i * 4:i * 4 + 4]), 'big') for i in range(44)]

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
        s = [int.from_bytes(blk[j * 4:j * 4 + 4], 'big') ^ rk[0][j] for j in range(4)]
        for r in range(1, 10):
            k = rk[r]
            s = [td0[(s[0] >> 24) & 255] ^ td1[(s[3] >> 16) & 255] ^ td2[(s[2] >> 8) & 255] ^ td3[s[1] & 255] ^ k[0],
                 td0[(s[1] >> 24) & 255] ^ td1[(s[0] >> 16) & 255] ^ td2[(s[3] >> 8) & 255] ^ td3[s[2] & 255] ^ k[1],
                 td0[(s[2] >> 24) & 255] ^ td1[(s[1] >> 16) & 255] ^ td2[(s[0] >> 8) & 255] ^ td3[s[3] & 255] ^ k[2],
                 td0[(s[3] >> 24) & 255] ^ td1[(s[2] >> 16) & 255] ^ td2[(s[1] >> 8) & 255] ^ td3[s[0] & 255] ^ k[3]]
        k = rk[10]
        plain = bytearray()
        for j in range(4):
            word = bytes([inv[(s[j] >> 24) & 255], inv[(s[(j - 1) % 4] >> 16) & 255],
                          inv[(s[(j - 2) % 4] >> 8) & 255], inv[s[(j - 3) % 4] & 255]])
            plain += (int.from_bytes(word, 'big') ^ k[j]).to_bytes(4, 'big')
        cur = int.from_bytes(blk, 'big')
        out += (int.from_bytes(plain, 'big') ^ prev).to_bytes(16, 'big')
        prev = cur
    return bytes(out)



class Spider(Spider):
    _CACHE = {}
    _GOOD = ''
    IMG_KEY = b'f5d965df75336270'
    IMG_IV = b'97b60394abc2fbe1'
    HOSTS = ['https://a1.lcqvzvee.cc', 'https://b2.lcqvzvee.cc', 'https://attempt.gygpfoxkz.cc', 'https://barrier.gygpfoxkz.cc', 'https://cgbl66.com', 'https://hlcgw.com']
    CLASSES = [('zxcg', '最新吃瓜'), ('bkdg', '吃瓜必看'), ('meir-dasai', '每日大赛'), ('dywh', '网黄专区'), ('mxhl', '明星网红'), ('fcb', '反差女神'), ('cgsd', '吃瓜速递'), ('91sp', '探花看片'), ('cgzy', '名人合集')]
    HOME_SLUG = 'zxcg'
    DETAIL_SUF = '/'
    REFERER = 'https://hlcgw.com/'
    BLOCK = ('萝莉','幼女','未成年','童颜','少女','学生','校园','偷拍','偷窥','监控','乱伦','强奸','换脸','去衣','私拍流出','私密视频流出','视频泄密','广告','推广','点击下载','下载APP','官方入口','注册送')
    UA = ('Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 '
          '(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36')

    def getName(self):
        return '吃瓜爆料网'

    def init(self, extend=''):
        self.hosts = list(self.HOSTS)
        self.session = None

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(m3u8|mp4)(\?|$)', str(url or '')))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    def _sess(self):
        if getattr(self, 'session', None) is None:
            try:
                import requests
                self.session = requests.Session()
            except Exception:
                self.session = False
        return self.session or None

    def _fetch(self, path, referer=''):
        try:
            hit = type(self)._CACHE.get(path)
            if hit and time.time() - hit[0] < 300:
                return hit[1]
            sess = self._sess()
            if sess is None:
                return ''
            hosts = list(getattr(self, 'hosts', self.HOSTS))
            good = type(self)._GOOD
            if good in hosts:
                hosts.remove(good); hosts.insert(0, good)
            is_player = path.startswith('/player.php')
            if is_player:
                # player.php 响应极不稳定（5-15秒+），多主机并行竞速，首个成功即返回
                from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
                def one(host):
                    try:
                        rsp = sess.get(host + path, headers={'User-Agent': self.UA,
                            'Referer': referer or host + '/',
                            'Accept': '*/*', 'Accept-Language': 'zh-CN,zh;q=0.9'},
                            timeout=(2, 13), verify=False)
                        rsp.encoding = 'utf-8'
                        text = rsp.text or ''
                        if rsp.status_code == 200 and len(text) > 500 and 'eval(function' in text:
                            return host, text
                    except Exception:
                        pass
                    return None
                end = time.time() + 16
                ex = ThreadPoolExecutor(max_workers=4)
                futs = [ex.submit(one, h) for h in hosts[:4]]
                try:
                    done, _ = wait(futs, timeout=max(1, end - time.time()), return_when=FIRST_COMPLETED)
                    # 首批完成里可能全失败，再等剩余
                    while True:
                        for f in done:
                            r = f.result()
                            if r:
                                type(self)._GOOD = r[0]
                                type(self)._CACHE[path] = (time.time(), r[1])
                                return r[1]
                        pending = [f for f in futs if not f.done()]
                        if not pending:
                            break
                        done, _ = wait(pending, timeout=max(1, end - time.time()), return_when=FIRST_COMPLETED)
                        if not done:
                            break
                finally:
                    ex.shutdown(wait=False)
                return ''
            deadline = time.time() + 8
            for host in hosts:
                left = deadline - time.time()
                if left < 1:
                    break
                try:
                    read_to = min(6, max(1, left - 1))
                    rsp = sess.get(host + path, headers={'User-Agent': self.UA,
                        'Referer': referer or host + '/',
                        'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
                        'Accept-Language': 'zh-CN,zh;q=0.9'},
                        timeout=(2, read_to), verify=False)
                    rsp.encoding = 'utf-8'
                    text = rsp.text or ''
                    if rsp.status_code == 200 and len(text) > 500 and ('/archives/' in text or 'm3u8' in text or 'eval(function' in text):
                        m = re.match(r'(https?://[^/]+)', rsp.url or '')
                        type(self)._GOOD = m.group(1) if m else host
                        type(self)._CACHE[path] = (time.time(), text)
                        return text
                except Exception:
                    continue
        except Exception:
            pass
        return ''

    @staticmethod
    def _clean(text):
        return html.unescape(re.sub(r'<[^>]+>', '', text or '')).strip()

    def _proxy_pic(self, pic):
        pic = (pic or '').strip()
        if not pic.startswith('http'):
            return pic
        try:
            proxy = self.getProxyUrl()
        except Exception:
            proxy = ''
        return proxy + '&type=img&url=' + quote(pic, safe='') if proxy else pic

    def _parse_list(self, page):
        items, seen = [], set()
        pat = re.compile(r'href="(?:https?://[^"]*)?/archives/(\d+)(?:\.html|/)"[\s\S]{0,1500}?'
                         r'(?:[xz]-(?:bg|image)-loader-url="([^"]+)"|loadBannerDirect\(\'([^\']+)\')'
                         r'[\s\S]{0,3000}?post-card-(?:bottom-)?title"[^>]*>(?:\s*<p[^>]*>)?\s*([^<]+)<')
        for m in pat.finditer(page or ''):
            vid = m.group(1)
            pic = html.unescape(m.group(2) or m.group(3) or '')
            title = self._clean(m.group(4))
            if vid in seen or not title or any(w in title for w in self.BLOCK):
                continue
            seen.add(vid)
            items.append({'vod_id': vid, 'vod_name': title,
                           'vod_pic': self._proxy_pic(pic), 'vod_remarks': ''})
        if len(items) < 5:
            for m in re.finditer(r'"@id":\s*"[^"]*/archives/(\d+)/?",\s*"name":\s*"([^"]+)"', page or ''):
                vid, title = m.group(1), self._clean(m.group(2))
                if vid in seen or not title or any(w in title for w in self.BLOCK):
                    continue
                seen.add(vid)
                items.append({'vod_id': vid, 'vod_name': title, 'vod_pic': '', 'vod_remarks': ''})
        return items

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
        return m.group(1) if m else tid.split('/')[0]

    def homeContent(self, filter=False):
        return {'class': [{'type_id': t, 'type_name': n} for t, n in self.CLASSES],
                 'filters': {}, 'list': []}

    def homeVideoContent(self):
        try:
            return {'list': self._parse_list(self._fetch('/category/%s/1/' % self.HOME_SLUG))[:24]}
        except Exception:
            return {'list': []}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = self._pg(pg); slug = self._slug(tid)
        try:
            page = self._fetch('/category/%s/%s/' % (slug, pg))
            items = self._parse_list(page)
            pages = [int(x) for x in re.findall(r'/category/%s/(\d+)/' % re.escape(slug), page)]
            pagecount = max(pages) if pages else pg
        except Exception:
            items, pagecount = [], pg
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                 'limit': len(items) or 20, 'total': pagecount * (len(items) or 20)}

    @staticmethod
    def _unpack(s):
        m = re.search(r"\}\('(.*)',(\d+),(\d+),'([^']*)'\.split\('\|'\)", s or '', re.S)
        if not m:
            return ''
        p, a, c, k = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4).split('|')
        def e(n):
            return ('' if n < a else e(n // a)) + (chr(n % a + 29) if n % a > 35 else '0123456789abcdefghijklmnopqrstuvwxyz'[n % a])
        d = {e(i): (k[i] or e(i)) for i in range(c)}
        return re.sub(r'\b\w+\b', lambda x: d.get(x.group(0), x.group(0)), p)

    @staticmethod
    def _cfg_lines(cfgs):
        # 只留原视频：每份 data-config 的 video.urls 线路；广告字段全剔
        ad_hashes, lines = set(), []
        def hashes(u):
            return set(re.findall(r'/videos5/([0-9a-f]{32})/', str(u or '')))
        for d in cfgs:
            for k, v in d.items():
                if 'ad' in k:
                    ad_hashes |= hashes(json.dumps(v, ensure_ascii=False))
        for d in cfgs:
            v = d.get('video') or {}
            urls = [x.get('url') for x in (v.get('urls') or []) if isinstance(x, dict)]
            if not urls and v.get('url'):
                urls = [v['url']]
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
        return [l for l in lines if l], ad_hashes

    def _play_lines(self, page, vid):
        cfgs = []
        for c in re.findall(r"data-config='(\{.*?\})'", page or '', re.S):
            try:
                cfgs.append(json.loads(html.unescape(c)))
            except Exception:
                pass
        lines, ad_hashes = self._cfg_lines(cfgs)
        if lines:
            return lines
        # player.php 加密播放（吃瓜爆料网）
        try:
            box = re.search(r'player-box-([0-9a-f]+)', page or '')
            hexes = re.findall(r'\b[0-9a-f]{200,}\b', page or '')
            if box and hexes:
                path = '/player.php?enc=%s&f=%s&g=%d' % (max(hexes, key=len), box.group(1), int(time.time() * 1000))
                good = type(self)._GOOD or self.HOSTS[0]
                packed = self._fetch(path, referer=good + '/archives/%s%s' % (vid, self.DETAIL_SUF))
                un = self._unpack(packed)
                for tok in re.findall(r'[A-Za-z0-9+/=]{200,}', un):
                    try:
                        cfgs.append(json.loads(base64.b64decode(tok).decode('utf-8', 'ignore')))
                    except Exception:
                        continue
                lines, ad_hashes = self._cfg_lines(cfgs)
                if lines:
                    return lines
                urls, seen = [], set()
                for u in re.findall(r'https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*', un.replace('\\/', '/')):
                    h = set(re.findall(r'/videos5/([0-9a-f]{32})/', u))
                    if u not in seen and not (h & ad_hashes):
                        seen.add(u); urls.append(u)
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
                pm = re.search(r'[xz]-(?:bg|image)-loader-url="([^"]+)"', page)
                pic = html.unescape(pm.group(1)) if pm else ''
            dm = re.search(r'property="og:description"\s+content="([^"]*)"', page)
            desc = self._clean(dm.group(1)) if dm else ''
            lines = self._play_lines(page, vid)
            play_from = '$$$'.join('线路%d' % (i + 1) for i in range(len(lines)))
            play_url = '$$$'.join('#'.join('%s$%s' % ('播放' if j == 0 else '播放%d' % (j + 1), u)
                                              for j, u in enumerate(line)) for line in lines)
            return {'list': [{'vod_id': vid, 'vod_name': title,
                               'vod_pic': self._proxy_pic(pic), 'type_name': '吃瓜爆料网',
                               'vod_year': '', 'vod_remarks': '', 'vod_content': desc,
                               'vod_play_from': play_from, 'vod_play_url': play_url}]}
        except Exception:
            return {'list': []}

    def searchContent(self, key, quick=False, pg=1):
        pg = self._pg(pg)
        try:
            items = self._parse_list(self._fetch('/search/%s/%s/' % (quote(str(key or '')), pg)))
        except Exception:
            items = []
        return {'list': items, 'page': pg,
                 'pagecount': pg + 1 if len(items) >= 12 else pg,
                 'limit': len(items) or 12, 'total': len(items)}

    def playerContent(self, flag, id, vipFlags=None):
        url = re.sub(r'[\s\x00-\x1f]+', '', str(id or ''))
        url = url.replace('\\r', '').replace('\\n', '').replace('\/', '/')
        return {'parse': 0, 'playUrl': '', 'url': url,
                 'header': json.dumps({'User-Agent': self.UA, 'Referer': self.REFERER})}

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
            try:
                from Crypto.Cipher import AES
                dec = AES.new(self.IMG_KEY, AES.MODE_CBC, self.IMG_IV).decrypt(data)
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

    def localProxy(self, param):
        try:
            param = param or {}
            if param.get('type') != 'img' or not param.get('url'):
                return [404, 'text/plain', '', {}]
            sess = self._sess()
            if sess is None:
                return [404, 'text/plain', '', {}]
            rsp = sess.get(param['url'], headers={'User-Agent': self.UA, 'Referer': self.REFERER},
                           timeout=(3, 6), verify=False)
            content = rsp.content or b''
            if content and not self._ctype(content):
                content = self._decrypt_img(content) or b''
            if not content:
                return [404, 'text/plain', '', {}]
            return [200, self._ctype(content) or 'image/jpeg', content, {}]
        except Exception:
            return [404, 'text/plain', '', {}]


# ---- v3: 多域名并行竞速 + 接口8秒封顶(前几项能开后面打不开的系统性修复) ----
# 根因: 顺序试域名时慢/墙域名逐个吃满超时叠加,未缓存的后面分类超壳等待被放弃。
# 修法: 同路径多域名并行请求,首个200有效响应即返回不等慢域名;接口总封顶8秒快速返回。
import threading as _v3th
import time as _v3time
try:
    import requests as _v3rq
except Exception:
    _v3rq = None

def _v3_hosts(self):
    hs = getattr(self, 'hosts', None) or getattr(self, 'HOSTS', None) or getattr(self, 'fallbacks', None) or []
    hs = [str(h).rstrip('/') for h in hs if h]
    h = getattr(self, 'host', '')
    if h and str(h).rstrip('/') not in hs:
        hs.append(str(h).rstrip('/'))
    return hs

def _v3_race(self, sess, orig_get, url, kwargs):
    try:
        m = re.match(r'^(https?://[^/]+)(/.*)?$', str(url), re.S)
        if not m or _v3rq is None:
            return orig_get(url, **kwargs)
        base, path = m.group(1), m.group(2) or '/'
        hosts = _v3_hosts(self)
        if base not in hosts or len(hosts) < 2:
            kw = dict(kwargs); kw['timeout'] = (2, 6)
            return orig_get(url, **kw)
        # 已锁定胜出域名时只打它(快),失败再竞速全部
        good = getattr(type(self), '_GOOD_HOST', '') or getattr(type(self), '_GOOD', '') or getattr(self, '_good_host', '')
        order = ([good] if good in hosts else []) + [h for h in hosts if h != good]
        headers0 = dict(kwargs.get('headers') or {})
        proxies = kwargs.get('proxies')
        stream = kwargs.get('stream', False)
        results = []
        lock = _v3th.Lock()
        def one(host):
            try:
                hd = dict(headers0)
                if 'Referer' in hd: hd['Referer'] = host + '/'
                if 'Origin' in hd: hd['Origin'] = host
                cs = _v3rq.Session()
                try:
                    cs.cookies.update(sess.cookies); cs.headers.update(sess.headers)
                    cs.proxies = dict(sess.proxies or {})
                except Exception:
                    pass
                r = cs.get(host + path, headers=hd, timeout=(2, 4),
                           verify=False, proxies=proxies, stream=stream)
                ok = (r.status_code == 200 and (stream or len(r.content or b'') > 500))
                with lock:
                    results.append((ok, host, r))
            except Exception:
                with lock:
                    results.append((False, host, None))
        # 先用原session打首选域名(保留cookie,读超时封顶3秒),不行再并行竞速其余
        try:
            kw = dict(kwargs); kw['timeout'] = (2, 3)
            r0 = orig_get(order[0] + path, **kw)
            if r0.status_code == 200 and (stream or len(r0.content or b'') > 500):
                return r0
        except Exception:
            pass
        threads = []
        for host in order[:6]:
            t = _v3th.Thread(target=one, args=(host,)); t.daemon = True; t.start(); threads.append(t)
        deadline = _v3time.time() + 4.5
        while _v3time.time() < deadline:
            with lock:
                got = [x for x in results if x[0]]
                done = len(results)
            if got:
                return got[0][2]
            if done >= len(order[:6]):
                break
            _v3time.sleep(0.05)
        with lock:
            got = [x for x in results if x[0]]
            anyr = [x for x in results if x[2] is not None]
        if got:
            return got[0][2]
        if anyr:
            return anyr[0][2]
        raise Exception('v3 race all hosts failed')
    except Exception:
        # 竞速失败时不再顺序重试叠加,直接抛给上层返回空结构
        raise

def _v3_wrap_session(self, sess):
    try:
        if sess and not getattr(sess, '_v3_wrapped', False):
            orig_get = sess.get
            def get(url, **kwargs):
                return _v3_race(self, sess, orig_get, url, kwargs)
            sess.get = get
            sess._v3_wrapped = True
    except Exception:
        pass
    return sess

_v3_orig_init = Spider.init
def _v3_init(self, extend=''):
    try:
        r = _v3_orig_init(self, extend)
    except TypeError:
        r = _v3_orig_init(self)
    _v3_wrap_session(self, getattr(self, 'session', None))
    return r
Spider.init = _v3_init

for _v3_mname in ('_sess', '_get_session'):
    if hasattr(Spider, _v3_mname):
        _v3_orig_m = getattr(Spider, _v3_mname)
        def _v3_make(orig):
            def wrapped(self, *a, **k):
                return _v3_wrap_session(self, orig(self, *a, **k))
            return wrapped
        setattr(Spider, _v3_mname, _v3_make(_v3_orig_m))

def _v3_deadline(orig, empty):
    def wrapped(self, *a, **k):
        box = {}
        def run():
            try:
                box['r'] = orig(self, *a, **k)
            except Exception:
                box['r'] = None
        t = _v3th.Thread(target=run); t.daemon = True; t.start(); t.join(8)
        r = box.get('r')
        if not isinstance(r, dict):
            return dict(empty)
        if isinstance(r.get('list'), list) and len(r['list']) > 30:
            r = dict(r); r['list'] = r['list'][:30]
        return r
    return wrapped

Spider.categoryContent = _v3_deadline(Spider.categoryContent,
    {'page': 1, 'pagecount': 1, 'limit': 30, 'total': 0, 'list': []})
Spider.homeVideoContent = _v3_deadline(Spider.homeVideoContent, {'list': []})
Spider.searchContent = _v3_deadline(Spider.searchContent, {'list': []})
Spider.detailContent = _v3_deadline(Spider.detailContent, {'list': []})
