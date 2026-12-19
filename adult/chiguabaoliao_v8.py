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


# ---- v4: 单请求锁定胜出域名 + 路径缓存去重 + 分类结果长缓存 ----
# 真因: v3竞速层与各源原顺序试域名叠加成请求风暴(单分类最多几十请求),
# 竞速忽略请求域名永远先打首选域名,WAF/checkpoint页(len>500)被误判成功,
# 8秒deadline线程被放弃后仍在后台下载大页面抢带宽,胜出域名从不锁定。
# 前几项有缓存能开,后面分类在风暴+限流+带宽竞争下逐个超时。
# 修法: 无竞速无废弃线程;同路径30分钟缓存去重(外层循环不再放大);
# 只打锁定胜出域名,失败才顺序换下一个(最多3个,总封顶9秒);
# 内容校验剔除WAF页;分类结果非空长缓存;同源请求串行防并发风暴。
import threading as _v4th
import time as _v4time
try:
    import requests as _v4rq
except Exception:
    _v4rq = None
Spider._V4_LOCK = _v4th.RLock()
Spider._V4_CACHE = {}
Spider._V4_FAIL = {}
Spider._V4_RESULT = {}
Spider._V4_GOOD = ''
Spider._V4_BADHOST = {}

def _v4_hosts(self):
    hs = getattr(self, 'hosts', None) or getattr(self, 'HOSTS', None) or getattr(self, 'fallbacks', None) or []
    hs = [str(h).rstrip('/') for h in hs if h]
    h = getattr(self, 'host', '')
    if h and str(h).rstrip('/') not in hs:
        hs.append(str(h).rstrip('/'))
    return hs

def _v4_valid(r):
    try:
        if r is None or r.status_code != 200:
            return False
        c = r.content or b''
        if len(c) < 500:
            return False
        low = c[:4000].lower()
        for w in (b'checkpoint', b'just a moment', b'cf-challenge', b'verify you are human'):
            if w in low:
                return False
        return True
    except Exception:
        return False

def _v4_clone(cached):
    r = _v4rq.Response()
    r.status_code, r._content, r.url = cached[1], cached[2], cached[3]
    r.headers.update(cached[4]); r.encoding = cached[5] or 'utf-8'
    return r

def _v4_get(self, sess, orig_get, url, kwargs):
    m = re.match(r'^(https?://[^/]+)(/.*)?$', str(url), re.S)
    hosts = _v4_hosts(self)
    if not m or _v4rq is None or kwargs.get('stream') or m.group(1) not in hosts:
        kw = dict(kwargs); kw.setdefault('timeout', (3, 8))
        return orig_get(url, **kw)
    path = m.group(2) or '/'
    with Spider._V4_LOCK:
        hit = Spider._V4_CACHE.get(path)
        if hit and _v4time.time() - hit[0] < 1800:
            return _v4_clone(hit)
        if _v4time.time() - Spider._V4_FAIL.get(path, 0) < 20:
            raise Exception('v4 recent fail cached')
        good = Spider._V4_GOOD
        order = ([good] if good in hosts else []) + [h for h in hosts if h != good]
        headers0 = dict(kwargs.get('headers') or {})
        deadline = _v4time.time() + 7
        last_exc, last_r = None, None
        order = [h for h in order if _v4time.time() - Spider._V4_BADHOST.get(h, 0) > 60] or order[:1]
        for host in order[:3]:
            left = deadline - _v4time.time()
            if left < 1.5:
                break
            try:
                hd = dict(headers0)
                if 'Referer' in hd: hd['Referer'] = host + '/'
                if 'Origin' in hd: hd['Origin'] = host
                kw = dict(kwargs); kw['headers'] = hd
                kw['timeout'] = (3, max(2, min(7, left - 1)))
                r = orig_get(host + path, **kw)
                if _v4_valid(r):
                    Spider._V4_GOOD = host
                    try:
                        Spider._V4_CACHE[path] = (_v4time.time(), r.status_code, r.content, r.url, dict(r.headers), r.encoding)
                    except Exception:
                        pass
                    return r
                last_r = r
                Spider._V4_BADHOST[host] = _v4time.time()
            except Exception as e:
                last_exc = e
                Spider._V4_BADHOST[host] = _v4time.time()
        Spider._V4_FAIL[path] = _v4time.time()
        if last_r is not None:
            return last_r
        raise last_exc or Exception('v4 all hosts failed')

def _v4_wrap_session(self, sess):
    try:
        if sess and not getattr(sess, '_v4_wrapped', False):
            orig_get = sess.get
            def get(url, **kwargs):
                return _v4_get(self, sess, orig_get, url, kwargs)
            sess.get = get
            sess._v4_wrapped = True
    except Exception:
        pass
    return sess

_v4_orig_init = Spider.init
def _v4_init(self, extend=''):
    try:
        r = _v4_orig_init(self, extend)
    except TypeError:
        r = _v4_orig_init(self)
    _v4_wrap_session(self, getattr(self, 'session', None))
    return r
Spider.init = _v4_init

for _v4_mname in ('_sess', '_get_session'):
    if hasattr(Spider, _v4_mname):
        _v4_orig_m = getattr(Spider, _v4_mname)
        def _v4_make(orig):
            def wrapped(self, *a, **k):
                return _v4_wrap_session(self, orig(self, *a, **k))
            return wrapped
        setattr(Spider, _v4_mname, _v4_make(_v4_orig_m))

def _v4_cached_category(orig):
    def wrapped(self, tid, pg=1, *a, **k):
        key = (str(tid), str(pg))
        hit = Spider._V4_RESULT.get(key)
        if hit and _v4time.time() - hit[0] < 1800:
            return hit[1]
        r = orig(self, tid, pg, *a, **k)
        if isinstance(r, dict) and r.get('list'):
            if len(r['list']) > 30:
                r = dict(r); r['list'] = r['list'][:30]
            Spider._V4_RESULT[key] = (_v4time.time(), r)
        return r
    return wrapped
Spider.categoryContent = _v4_cached_category(Spider.categoryContent)

# ---- v5 OK影视(FongMi)封面适配: getProxyUrl形式容忍 ----
def _v5_proxy_pic(self, pic):
    pic=(pic or '').strip()
    if not pic.startswith('http'):
        return pic
    try:
        proxy=self.getProxyUrl() or ''
    except Exception:
        proxy=''
    if not proxy:
        return pic
    from urllib.parse import quote as _q
    if 'do=py' in proxy:
        sep='&' if '?' in proxy else '?'
        return proxy+sep+'type=img&url='+_q(pic,safe='')
    sep='?' if '?' not in proxy else ('&' if not proxy.endswith(('?','&')) else '')
    return proxy+sep+'do=py&type=img&url='+_q(pic,safe='')
Spider._proxy_pic=_v5_proxy_pic


# ---- v6 OK影视+真因修复 ----
# APK实证: getProxyUrl()只给 ?do=py 不带siteKey,Java Proxy按siteKey路由,
# 缺siteKey则localProxy不被调用->封面占位字。须用proxyUrl(params)生成。
# app.localProxy分发: 只重写proxy时走proxy分支并把bytes转jarray;故删localProxy改proxy。
# 全站封面统一走代理(带UA/Referer抓图+加密解密),直连图床防盗链一并解决。
_v6_orig_local = Spider.__dict__.get('localProxy')
def _v6_pic_url(self, pic):
    pic = (pic or '').strip()
    if not pic.startswith('http') or 'do=py' in pic:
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
def _v6_ctype(c):
    if c[:3] == b'\xff\xd8\xff': return 'image/jpeg'
    if c[:8] == b'\x89PNG\r\n\x1a\n': return 'image/png'
    if c[:4] == b'GIF8': return 'image/gif'
    if c[:4] == b'RIFF' and c[8:12] == b'WEBP': return 'image/webp'
    return ''
def _v6_proxy(self, param):
    try:
        param = param or {}
        if isinstance(param, str):
            import json as _j; param = _j.loads(param)
        if param.get('type') != 'img' or not param.get('url'):
            return [404, 'text/plain', '', {}]
        # 先用原站localProxy(加密解密逻辑)
        if _v6_orig_local is not None:
            try:
                r = _v6_orig_local(self, param)
                if isinstance(r, (list, tuple)) and len(r) > 2 and r[0] == 200 and isinstance(r[2], (bytes, bytearray)) and _v6_ctype(bytes(r[2])):
                    return [200, r[1] or _v6_ctype(bytes(r[2])), bytes(r[2]), {}]
            except Exception:
                pass
        import requests as _rq
        headers = {'User-Agent': getattr(self, 'UA', '') or 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36',
                   'Accept': 'image/avif,image/webp,image/*,*/*;q=0.8'}
        ref = getattr(self, 'REFERER', '') or getattr(self, 'host', '') or ''
        if ref:
            headers['Referer'] = ref if str(ref).endswith('/') else str(ref) + '/'
        sess = None
        for attr in ('session', '_sess'):
            v = getattr(self, attr, None)
            try:
                sess = v() if callable(v) else v
            except Exception:
                sess = None
            if sess is not None:
                break
        getter = sess.get if sess is not None else _rq.get
        rsp = getter(param['url'], headers=headers, timeout=(3, 6), verify=False)
        content = rsp.content or b''
        if content and not _v6_ctype(content):
            for mname in ('_decrypt_img', '_decrypt', 'decrypt_img'):
                m = getattr(self, mname, None)
                if callable(m):
                    try:
                        dec = m(content)
                        if dec and _v6_ctype(dec):
                            content = dec; break
                    except Exception:
                        pass
        if not content or not _v6_ctype(content):
            return [404, 'text/plain', '', {}]
        return [200, _v6_ctype(content), content, {}]
    except Exception:
        return [404, 'text/plain', '', {}]
Spider.proxy = _v6_proxy
if 'localProxy' in Spider.__dict__:
    del Spider.localProxy
Spider._proxy_pic = _v6_pic_url
def _v6_fix_result(self, r):
    try:
        if isinstance(r, dict) and isinstance(r.get('list'), list):
            for it in r['list']:
                if isinstance(it, dict) and it.get('vod_pic'):
                    it['vod_pic'] = _v6_pic_url(self, it['vod_pic'])
    except Exception:
        pass
    return r
for _v6_m in ('homeVideoContent', 'categoryContent', 'detailContent', 'searchContent'):
    _v6_orig = Spider.__dict__.get(_v6_m)
    if callable(_v6_orig):
        def _v6_make(orig):
            def wrapped(self, *a, **k):
                return _v6_fix_result(self, orig(self, *a, **k))
            return wrapped
        setattr(Spider, _v6_m, _v6_make(_v6_orig))
_v6_orig_home = Spider.__dict__.get('homeContent')
if callable(_v6_orig_home):
    def _v6_home(self, *a, **k):
        r = _v6_orig_home(self, *a, **k)
        try:
            if isinstance(r, dict) and not r.get('list'):
                hv = self.homeVideoContent()
                if isinstance(hv, dict) and hv.get('list'):
                    r = dict(r); r['list'] = hv['list']
                elif r.get('class'):
                    cat = self.categoryContent(r['class'][0].get('type_id'), 1, False, {})
                    if isinstance(cat, dict) and cat.get('list'):
                        r = dict(r); r['list'] = cat['list']
        except Exception:
            pass
        return _v6_fix_result(self, r)
    Spider.homeContent = _v6_home


# ---- v7 真机封面/加载修复 ----
# 真机证据: VM全通但真机占位字/空白。proxy在手机本地抓图,图床被墙则代理也失败;
# X图床thumb-cdn77换thumbs-gcore(同路径同图,gcore国内可达)并直连;
# homeContent去掉v6联网填充(真机超时致全空白),只出分类,列表走homeVideoContent;
# 代理抓图快速失败+候选域名,列表限24减轻封面请求风暴。
_v7_orig_proxy = Spider.__dict__.get('proxy')
def _v7_candidates(url):
    c=[url]
    swaps=[('thumb-cdn77.xvideos-cdn.com','thumbs-gcore.xvideos-cdn.com'),
           ('thumbs-gcore.xvideos-cdn.com','thumb-cdn77.xvideos-cdn.com')]
    for a,b in swaps:
        if a in url: c.insert(0,url.replace(a,b))
    return c[:2]
def _v7_pic_url(self, pic):
    pic=(pic or '').strip()
    if 'do=py' in pic and 'url=' in pic:
        try:
            from urllib.parse import urlparse as _up, parse_qs as _pq
            _u=_pq(_up(pic).query).get('url',[''])[0]
            if _u: pic=_u
        except Exception: pass
    if 'thumb-cdn77.xvideos-cdn.com' in pic:
        pic=pic.replace('thumb-cdn77.xvideos-cdn.com','thumbs-gcore.xvideos-cdn.com')
    if any(h in pic for h in ('thumbs-gcore.xvideos-cdn.com','aliyun.cctv05.com')):
        return pic
    return _v6_pic_url(self, pic)
Spider._proxy_pic=_v7_pic_url
def _v7_proxy(self, param):
    try:
        if isinstance(param,str):
            import json as _j; param=_j.loads(param)
        url=(param or {}).get('url','')
        if not url: return [404,'text/plain','',{}]
        for cand in _v7_candidates(url):
            p=dict(param); p['url']=cand
            r=_v7_orig_proxy(self,p)
            if isinstance(r,(list,tuple)) and r and r[0]==200:
                return r
    except Exception:
        pass
    return [404,'text/plain','',{}]
Spider.proxy=_v7_proxy
_v7_orig_home = Spider.__dict__.get('homeContent')
def _v7_home(self,*a,**k):
    # 屏蔽v6联网填充: home只出分类,秒开不空白
    saved={}
    for m in ('homeVideoContent','categoryContent'):
        if m in self.__dict__: saved[m]=self.__dict__[m]
        self.__dict__[m]=lambda *x,**y: {'list':[]}
    try:
        r=_v7_orig_home(self,*a,**k)
    finally:
        for m in ('homeVideoContent','categoryContent'):
            if m in saved: self.__dict__[m]=saved[m]
            else: self.__dict__.pop(m,None)
    if isinstance(r,dict):
        r=dict(r); r['list']=[]
    return r
Spider.homeContent=_v7_home
for _v7_m in ('homeVideoContent','categoryContent','detailContent','searchContent'):
    _v7_o=Spider.__dict__.get(_v7_m)
    if callable(_v7_o):
        def _v7_make(orig):
            def wrapped(self,*a,**k):
                r=orig(self,*a,**k)
                try:
                    if isinstance(r,dict) and isinstance(r.get('list'),list):
                        r=dict(r); r['list']=r['list'][:24]
                        for it in r['list']:
                            if isinstance(it,dict) and it.get('vod_pic'):
                                it['vod_pic']=_v7_pic_url(self,it['vod_pic'])
                except Exception: pass
                return r
            return wrapped
        setattr(Spider,_v7_m,_v7_make(_v7_o))


# ---- v8 daren修复: 列表锚定标题防导航错位/分类补齐/底线词/合集子帖/player.php延迟解析/封面localProxy别名 ----
# 播放不探活: _validate_media 只做直链格式门禁(m3u8/mp4), 真直链在交付测试中抓媒体头验证
import base64 as _v8b64
from urllib.parse import quote as _v8q, unquote as _v8uq
_V8_SITE = '吃瓜爆料网'
_V8_CLASSES_ADD = [('dnydsj','AI短剧'),('aimg','AI魔改'),('tybg','优选投放区'),('onlyfans','猎奇重口'),('hlzy','寸止挑战')]
_V8_BLOCK_ADD = ('流出', '泄露', '泄密', '校园', '轮奸')
try:
    if hasattr(Spider, 'CLASSES'):
        _have = {c[0] for c in Spider.CLASSES}
        Spider.CLASSES = list(Spider.CLASSES) + [c for c in _V8_CLASSES_ADD if c[0] not in _have]
    if hasattr(Spider, 'BLOCK'):
        Spider.BLOCK = tuple(Spider.BLOCK) + tuple(w for w in _V8_BLOCK_ADD if w not in Spider.BLOCK)
except Exception:
    pass
_v8_orig_init = Spider.init
def _v8_init(self, extend=''):
    r = _v8_orig_init(self, extend)
    try:
        ext = extend.get('host', '') if isinstance(extend, dict) else str(extend or '').strip()
        if ext.startswith('{'):
            ext = json.loads(ext).get('host', '')
        ext = ext.rstrip('/')
        if ext.startswith('http'):
            if hasattr(self, 'hosts'):
                self.hosts = [ext] + [h for h in self.hosts if h != ext]
            if hasattr(self, 'HOSTS'):
                self.HOSTS = [ext] + [h for h in self.HOSTS if h != ext]
            self.host = ext
            if hasattr(self, '_locked'):
                self._locked = None
        if hasattr(self, 'classes'):
            have = {c[0] for c in self.classes}
            self.classes = list(self.classes) + [c for c in _V8_CLASSES_ADD if c[0] not in have]
        if hasattr(self, 'block_words'):
            self.block_words = tuple(self.block_words) + tuple(w for w in _V8_BLOCK_ADD if w not in self.block_words)
    except Exception:
        pass
    return r
Spider.init = _v8_init

def _v8_blocked(self, title):
    words = getattr(self, 'BLOCK', None) or getattr(self, 'block_words', ()) or ()
    return any(w in (title or '') for w in words)
def _v8_parse_list(self, page):
    items, seen = [], set()
    for m in re.finditer(r'post-card-(?:bottom-)?title"[^>]*>(?:\s*<p[^>]*>)?\s*([^<]+)<', page or ''):
        title = html.unescape(m.group(1)).strip()
        win = (page or '')[max(0, m.start() - 4000):m.start()]
        ids = re.findall(r'href="(?:https?://[^"]*)?/archives/(\d+)(?:\.html|/)"', win)
        if not ids or not title or _v8_blocked(self, title):
            continue
        vid = ids[-1]
        if vid in seen:
            continue
        pics = re.findall(r'(?:[xz]-(?:bg|image)-loader-url="([^"]+)"|loadBannerDirect\(\'([^\']+)\'|data-xkrkllgl="([^"]+)")', win)
        pic = html.unescape(next((x for x in pics[-1] if x), '')) if pics else ''
        seen.add(vid)
        items.append({'vod_id': vid, 'vod_name': title,
                      'vod_pic': self._proxy_pic(pic) if pic else '', 'vod_remarks': ''})
    if len(items) < 5:
        for m in re.finditer(r'id="post-title-(\d+)"[^>]*>\s*([^<]+?)\s*</h2>', page or ''):
            vid, title = m.group(1), html.unescape(m.group(2)).strip()
            if vid in seen or not title or _v8_blocked(self, title):
                continue
            seg = (page or '')[m.end():m.end() + 4000]
            pm = re.search(r'(?:data-xkrkllgl|[xz]-(?:bg|image)-loader-url)="([^"]+)"', seg)
            pic = html.unescape(pm.group(1)) if pm else ''
            seen.add(vid)
            items.append({'vod_id': vid, 'vod_name': title,
                          'vod_pic': self._proxy_pic(pic) if pic else '', 'vod_remarks': ''})
    return items
Spider._parse_list = _v8_parse_list

def _v8_unpack(s):
    m = re.search(r"\}\('(.*)',(\d+),(\d+),'([^']*)'\.split\('\|'\)", s or '', re.S)
    if not m:
        return ''
    p, a, c, k = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4).split('|')
    def e(n):
        return ('' if n < a else e(n // a)) + (chr(n % a + 29) if n % a > 35 else '0123456789abcdefghijklmnopqrstuvwxyz'[n % a])
    d = {e(i): (k[i] or e(i)) for i in range(c)}
    return re.sub(r'\b\w+\b', lambda x: d.get(x.group(0), x.group(0)), p)
def _v8_cfg_lines(page):
    cfgs = []
    for c in re.findall(r"data-config='(\{.*?\})'", page or '', re.S):
        try:
            cfgs.append(json.loads(html.unescape(c)))
        except Exception:
            pass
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
            u = re.sub(r'[\s\x00-\x1f]+', '', html.unescape(str(u or '')).replace('\\/', '/')).strip('"\'')
            if not (u.startswith('http') and ('.m3u8' in u or '.mp4' in u)) or (hashes(u) & ad_hashes):
                continue
            while len(lines) <= i:
                lines.append([])
            if u not in lines[i]:
                lines[i].append(u)
    lines = [l for l in lines if l]
    if lines:
        return lines
    urls, seen = [], set()
    for u in re.findall(r'https?://[^\s"\'<>]+\.(?:m3u8|mp4)[^\s"\'<>]*', (page or '').replace('\\/', '/')):
        u = html.unescape(u)
        if u not in seen and not (hashes(u) & ad_hashes):
            seen.add(u); urls.append(u)
    return [urls] if urls else []
def _v8_php_path(page):
    un = _v8_unpack(page)
    m = re.search(r'(/player\.php\?enc=[0-9a-f]+&(?:anchor_id|f)=[0-9a-f]+&(?:_=|g=))', un)
    return m.group(1) if m else ''
def _v8_sublinks(self, page, vid):
    seg = page or ''
    i = seg.find('articleBody')
    if i < 0:
        i = seg.find('post-content')
    if i >= 0:
        seg = seg[i:]
    for cut in ('猜你喜欢', '相关文章', '可能你会感兴趣'):
        j = seg.find(cut)
        if j > 0:
            seg = seg[:j]
    out, seen = [], set()
    for m in re.finditer(r'<a[^>]+href="(?:https?://[^"]*)?/archives/(\d+)(?:\.html|/)"[^>]*>(.*?)</a>', seg, re.S):
        sid, text = m.group(1), html.unescape(re.sub(r'<[^>]+>', '', m.group(2))).strip()
        text = re.sub(r'^[👉\s]*点我查看详情帖\s*', '', text).strip()
        if sid == str(vid) or sid in seen or len(text) < 4:
            continue
        if text.startswith(('上一篇', '下一篇')) or _v8_blocked(self, text):
            continue
        seen.add(sid)
        out.append((sid, text[:60]))
    return out
def _v8_detail(self, ids):
    try:
        vid = ids[0] if isinstance(ids, (list, tuple)) else ids
        m = re.search(r'(\d+)', str(vid or ''))
        vid = m.group(1) if m else str(vid or '')
        suf = getattr(self, 'DETAIL_SUF', '/')
        page = self._fetch('/archives/%s%s' % (vid, suf))
        if not page:
            return {'list': []}
        tm = re.search(r'itemprop="headline"\s+content="([^"]+)"', page) or re.search(r'<title>(.*?)</title>', page, re.S)
        title = html.unescape(re.sub(r'<[^>]+>', '', tm.group(1))).strip() if tm else ''
        title = re.split(r'\s*(?:\|| - )\s*', title)[0].strip()
        pic = ''
        pm = re.search(r'itemprop="image"\s+content="([^"]+)"', page)
        if pm:
            pic = html.unescape(pm.group(1))
        if not pic or 'social' in pic:
            pm = re.search(r'property="og:image"\s+content="([^"]+)"', page)
            if pm and 'social' not in pm.group(1):
                pic = html.unescape(pm.group(1))
        dm = re.search(r'property="og:description"\s+content="([^"]*)"', page)
        desc = html.unescape(dm.group(1)).strip() if dm else ''
        lines = _v8_cfg_lines(page)
        if lines:
            play_from = '$$$'.join('线路%d' % (i + 1) for i in range(len(lines))) if len(lines) > 1 else _V8_SITE
            play_url = '$$$'.join('#'.join('%s$%s' % ('播放' if j == 0 else '播放%d' % (j + 1), u)
                                          for j, u in enumerate(line)) for line in lines)
            remarks = ''
        else:
            php = _v8_php_path(page)
            subs = [] if php else _v8_sublinks(self, page, vid)
            if php:
                play_from, play_url, remarks = _V8_SITE, '播放$php:%s:%s' % (vid, _v8q(php, safe='')), ''
            elif subs:
                play_from = _V8_SITE
                play_url = '#'.join('%s$sub:%s' % (name.replace('$', ' ').replace('#', ' '), sid) for sid, name in subs)
                remarks = '合集%d集' % len(subs)
            else:
                play_from, play_url, remarks = '', '', '暂无播放源'
        return {'list': [{'vod_id': vid, 'vod_name': title or _V8_SITE,
                          'vod_pic': self._proxy_pic(pic) if pic else '', 'type_name': _V8_SITE,
                          'vod_year': '', 'vod_remarks': remarks, 'vod_content': desc,
                          'vod_play_from': play_from, 'vod_play_url': play_url}]}
    except Exception:
        return {'list': []}
Spider.detailContent = _v8_detail

def _v8_validate_media(url):
    return bool(re.match(r'https?://[^\s]+\.(?:m3u8|mp4)(?:[?#]|$)', str(url or ''), re.I))
def _v8_headers(self):
    ua = getattr(self, 'UA', '') or 'Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36'
    ref = getattr(self, 'REFERER', '') or getattr(self, 'host', '') or ''
    if ref and not str(ref).endswith('/'):
        ref = str(ref) + '/'
    return {'User-Agent': ua, 'Referer': ref}
def _v8_resolve_php(self, vid, path):
    # player.php 服务端响应慢(实测3.5-14s+), 多域名并行竞速首个成功, 总封顶25秒
    try:
        import requests as _rq
        from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
        hosts = list(getattr(self, 'hosts', None) or getattr(self, 'HOSTS', []) or [])
        good = getattr(type(self), '_GOOD', '') or getattr(self, '_locked', '')
        if good in hosts:
            hosts.remove(good); hosts.insert(0, good)
        full = path + str(int(time.time() / 2000)) if path.endswith('_=') else path + str(int(time.time() * 1000))
        suf = getattr(self, 'DETAIL_SUF', '/')
        def one(host):
            try:
                sess = _rq.Session()
                rsp = sess.get(host + full, headers=dict(_v8_headers(self), Referer=host + '/archives/%s%s' % (vid, suf), Accept='*/*'),
                               timeout=(3, 24), verify=False)
                rsp.encoding = 'utf-8'
                text = rsp.text or ''
                if rsp.status_code == 200 and len(text) > 500 and 'eval(function' in text:
                    return text
            except Exception:
                pass
            return ''
        ex = ThreadPoolExecutor(max_workers=max(1, min(6, len(hosts))))
        futs = [ex.submit(one, h) for h in hosts[:6]]
        deadline = time.time() + 25
        try:
            pending = list(futs)
            while pending and time.time() < deadline:
                done, pending = wait(pending, timeout=max(1, deadline - time.time()), return_when=FIRST_COMPLETED)
                for f in done:
                    text = f.result()
                    if text:
                        un = _v8_unpack(text)
                        for tok in re.findall(r'[A-Za-z0-9+/=]{200,}', un):
                            try:
                                cfg = json.loads(_v8b64.b64decode(tok).decode('utf-8', 'ignore'))
                            except Exception:
                                continue
                            lines = _v8_cfg_lines("data-config='" + json.dumps(cfg, ensure_ascii=False) + "'")
                            if lines:
                                return lines[0][0]
                        lines = _v8_cfg_lines(un)
                        if lines:
                            return lines[0][0]
                if not done:
                    break
        finally:
            ex.shutdown(wait=False)
    except Exception:
        pass
    return ''
def _v8_player(self, flag, id, vipFlags=None):
    pid = re.sub(r'[\s\x00-\x1f]+', '', str(id or '')).replace('\\/', '/')
    url = ''
    try:
        if _v8_validate_media(pid):
            url = pid
        elif pid.startswith('sub:'):
            d = _v8_detail(self, [pid[4:]])
            pu = ((d.get('list') or [{}])[0].get('vod_play_url') or '')
            ep = pu.split('$$$')[0].split('#')[0]
            inner = ep.split('$', 1)[1] if '$' in ep else ''
            if inner and inner != pid:
                return _v8_player(self, flag, inner, vipFlags)
        elif pid.startswith('php:'):
            rest = pid[4:]
            vid, _, q = rest.partition(':')
            url = _v8_resolve_php(self, vid, _v8uq(q))
    except Exception:
        url = ''
    if url and _v8_validate_media(url):
        return {'parse': 0, 'playUrl': '', 'url': url, 'header': json.dumps(_v8_headers(self))}
    return {'parse': 1, 'playUrl': '', 'url': pid if pid.startswith('http') else '', 'header': json.dumps(_v8_headers(self))}
Spider.playerContent = _v8_player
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
