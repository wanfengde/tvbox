# -*- coding: utf-8 -*-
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
    _good_host = ''
    _bad_hosts = {}
    _shared_cache = {}
    _redirect_hosts = {}
    _shared_session = None
    _lock = threading.Lock()
    # 顺序按国内可达优先（2026-12-20 官方公告 + 站内标注核对）：
    # 1) 国内最新/备用入口域名：返回跳转页，指向官方入口页或最新 .cc 内容镜像；
    # 2) 入口页公布的最新 .cc 内容镜像；3) 旧 .cc 镜像；
    # 4) 海外主站与永久域名（官方标注需 VPN）垫底。
    _default_hosts = [
        'https://51cgf39.com', 'https://51cge39.com',
        'https://51cgo38.com', 'https://51cgf38.com',
        'https://cgicg24.com', 'https://cgicg25.com',
        'https://yropxbil.ixsjqnkg.cc', 'https://wflpdlvgj.ptsmgqtok.cc',
        'https://ensf0.ptsmgqtok.cc',
        'https://c9kjq.lbppurfvw.cc', 'https://o0bf9.adsvdxesk.cc',
        'https://gffyscvv.adsvdxesk.cc', 'https://awzqmld.lbppurfvw.cc',
        'https://51cg1.com', 'https://chigua.com',
    ]
    IMG_KEY = b'f5d965df75336270'
    IMG_IV = b'97b60394abc2fbe1'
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
            self._init_super_failed = True
        self._ext_host = ''
        self.hosts = list(self._default_hosts)
        self.host = self.hosts[0]
        self.session = None
        self.headers = self._make_headers(self.host)

    def getName(self):
        return '51吃瓜'

    @staticmethod
    def _make_headers(host):
        return {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36',
            'Referer': host + '/',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'sec-ch-ua': '"Chromium";v="120", "Android WebView";v="120"',
            'sec-ch-ua-mobile': '?1',
            'sec-ch-ua-platform': '"Android"',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'same-origin',
            'Upgrade-Insecure-Requests': '1',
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
                if isinstance(data, dict):
                    ext = str(data.get('host') or data.get('url') or data.get('ext') or '').strip()
                else:
                    ext = str(data or '').strip()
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
        self._ext_host = self._parse_ext_host(extend)
        with Spider._lock:
            good = Spider._good_host
            effective_ext = Spider._redirect_hosts.get(self._ext_host, self._ext_host)
        if effective_ext:
            self.hosts = [effective_ext] + [h for h in self._default_hosts if h != effective_ext]
            self.host = effective_ext
        else:
            self.hosts = list(self._default_hosts)
            if good:
                if good in self.hosts:
                    self.hosts.remove(good)
                self.hosts.insert(0, good)
            self.host = self.hosts[0]
        self._page_cache = Spider._shared_cache
        self.headers = self._make_headers(self.host)
        self.session = self._get_session()

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(m3u8|mp4)(\?|$)', url or ''))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        return None

    def _get_session(self):
        session = getattr(self, 'session', None)
        if session is None:
            try:
                import requests
                with Spider._lock:
                    if Spider._shared_session is None:
                        Spider._shared_session = requests.Session()
                session = Spider._shared_session
            except ImportError:
                session = None
            self.session = session
        return session

    def _fix_url(self, url):
        url = html.unescape(str(url or '')).strip()
        if url.startswith('//'):
            return 'https:' + url
        if url.startswith('/'):
            return self.host + url
        return url

    def _is_media(self, url):
        url = str(url or '')
        return urlparse(url).scheme in ('http', 'https') and bool(
            re.search(r'\.(?:m3u8|mp4)(?:$|[?#])', urlparse(url).path, re.I))

    def _probe_media(self, url):
        if not self._is_media(url):
            return ''
        session = self._get_session()
        if session is None:
            return ''
        for attempt in range(2):
            try:
                rsp = session.get(
                    url, headers=self.headers,
                    timeout=(3, 4), verify=False, stream=True,
                    proxies=session.proxies or None)
                data = next(rsp.iter_content(4096), b'')
                ctype = rsp.headers.get('Content-Type', '').lower()
                final = rsp.url
                ok = rsp.ok
                rsp.close()
                if not ok:
                    return ''
                if re.search(r'\.m3u8(?:$|[?#])', urlparse(final).path, re.I):
                    return final if b'#EXTM3U' in data else ''
                return final if ('video/' in ctype or b'ftyp' in data[4:12]) else ''
            except Exception:
                if attempt == 1:
                    return ''
        return ''

    def _play_result(self, url):
        verified = self._probe_media(url)
        if verified:
            return {'parse': 0, 'playUrl': '', 'url': verified,
                    'header': json.dumps(self.headers)}
        return {'parse': 1, 'playUrl': '', 'url': str(url or ''),
                'header': json.dumps(self.headers)}

    def _entry_mirrors(self, session, entry_host, deadline):
        """抓官方入口页首页，提取 .cc 内容镜像（页面靠后的“最新地址”优先）。"""
        rem = deadline - time.time()
        if rem < 1:
            return []
        try:
            rsp = session.get(
                entry_host + '/',
                headers=dict(self.headers, Referer=entry_host + '/'),
                timeout=(1, max(0.8, min(2.5, rem - 0.5))),
                verify=False, proxies=session.proxies or None)
            text = rsp.text or ''
            rsp.close()
        except Exception:
            return []
        if '官方入口' not in text:
            return []
        mirrors = []
        for m in re.finditer(r'https?://([\w-]+\.[\w-]+\.cc)\b', text):
            mirror = 'https://' + m.group(1)
            if mirror != entry_host and mirror not in mirrors:
                mirrors.append(mirror)
        mirrors.reverse()
        return mirrors

    def _fetch(self, url):
        path = str(url or '')
        if path.startswith('http'):
            p = urlparse(path)
            path = p.path + (('?' + p.query) if p.query else '')
        if not path.startswith('/'):
            path = '/' + path
        session = self._get_session()
        if session is None:
            return ''
        with Spider._lock:
            hit = Spider._shared_cache.get(path)
        if hit and time.time() - hit[0] < 1800:
            return hit[1]
        hosts = list(self.hosts)
        with Spider._lock:
            good = Spider._good_host
            bad = dict(Spider._bad_hosts)
            redirect = dict(Spider._redirect_hosts)
        if not self._ext_host and good:
            if good in hosts:
                hosts.remove(good)
            hosts.insert(0, good)
        hosts = [redirect.get(h, h) for h in hosts]
        hosts = list(dict.fromkeys(hosts))
        now = time.time()
        hosts.sort(key=lambda h: 1 if bad.get(h, 0) > now else 0)
        deadline = time.time() + 8
        tried = set()
        queue = list(hosts)
        pending_redirect = {}
        entry_seen = set()
        while queue:
            host = queue.pop(0)
            if host in tried:
                continue
            tried.add(host)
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
                for chunk in rsp.iter_content(65536):
                    if chunk:
                        chunks.append(chunk)
                        size += len(chunk)
                    if time.time() > deadline or size > 1500000:
                        break
                status = rsp.status_code
                final_url = rsp.url or ''
                rsp.close()
                text = b''.join(chunks).decode('utf-8', 'ignore')
                low = text[:4000].lower()
                if (status == 200 and len(text) > 500
                        and 'checkpoint' not in low and 'just a moment' not in low
                        and ('/archives/' in text or 'post-card' in text or 'm3u8' in text)):
                    fp = urlparse(final_url)
                    real_host = fp.scheme + '://' + fp.netloc if fp.netloc else host
                    with Spider._lock:
                        Spider._good_host = real_host
                        Spider._bad_hosts.pop(host, None)
                        Spider._bad_hosts.pop(real_host, None)
                        Spider._shared_cache[path] = (time.time(), text)
                        if real_host != host:
                            Spider._redirect_hosts[host] = real_host
                        if host in pending_redirect:
                            Spider._redirect_hosts[pending_redirect[host]] = real_host
                    self.host = real_host
                    self.headers['Referer'] = real_host + '/'
                    return text
                if len(text) < 2000:
                    m = re.search(r'href="(https?://[^"]+)"', text)
                    if m:
                        tp = urlparse(html.unescape(m.group(1)))
                        real = tp.scheme + '://' + tp.netloc
                        if real and real != host and '.' in tp.netloc:
                            # 国内入口常跳到 www.*.cc 官方入口页（无分类页），
                            # 需抓其首页提取最新 .cc 内容镜像再排到队首。
                            if tp.netloc.startswith('www.'):
                                if real in entry_seen:
                                    continue
                                entry_seen.add(real)
                                mirrors = self._entry_mirrors(
                                    session, real, deadline)
                                for mirror in reversed(mirrors):
                                    pending_redirect[mirror] = host
                                    if mirror in tried:
                                        continue
                                    if mirror in queue:
                                        queue.remove(mirror)
                                    queue.insert(0, mirror)
                                if mirrors:
                                    continue
                            pending_redirect[real] = host
                            if real not in tried:
                                queue.insert(0, real)
                            continue
                raise ValueError('invalid page from %s' % host)
            except Exception:
                with Spider._lock:
                    Spider._bad_hosts[host] = time.time() + 60
                    if Spider._good_host == host:
                        Spider._good_host = ''
        return hit[1] if hit else ''

    @staticmethod
    def _clean(text):
        text = re.sub(r'<[^>]+>', '', text or '')
        return html.unescape(text).strip()

    def _blocked(self, name):
        name = name or ''
        return any(w in name for w in self.block_words) or bool(_AD_RE.search(name))

    def _proxy_pic(self, pic):
        pic = self._fix_url(pic)
        if not (pic or '').startswith('http'):
            return pic or ''
        # 优先壳的 proxyUrl（自动带 siteKey），其次 getProxyUrl 拼接；
        # getProxyUrl 可能不带 '?'，不能盲目拼 '&'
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

    @staticmethod
    def _aes_cbc_decrypt_pure(data, key, iv):
        def mul(a,b):
            r=0
            while b:
                if b&1:r^=a
                a=((a<<1)^(0x1B if a&0x80 else 0))&0xFF;b>>=1
            return r
        def pw(a,e):
            r=1
            while e:
                if e&1:r=mul(r,a)
                a=mul(a,a);e>>=1
            return r
        sbox=[]
        for i in range(256):
            inv=0 if i==0 else pw(i,254);s=inv
            for sh in (1,2,3,4):s^=((inv<<sh)|(inv>>(8-sh)))&0xFF
            sbox.append((s^0x63)&0xFF)
        inv_sbox=[0]*256
        for i,v in enumerate(sbox):inv_sbox[v]=i
        Td=[[],[],[],[]]
        for x in range(256):
            v=inv_sbox[x]
            a,b,c,d=mul(v,14),mul(v,9),mul(v,13),mul(v,11)
            Td[0].append(a<<24|b<<16|c<<8|d)
            Td[1].append(d<<24|a<<16|b<<8|c)
            Td[2].append(c<<24|d<<16|a<<8|b)
            Td[3].append(b<<24|c<<16|d<<8|a)
        w=list(key);rcon=1
        for i in range(4,44):
            t=w[(i-1)*4:i*4]
            if i%4==0:
                t=[sbox[t[1]]^rcon,sbox[t[2]],sbox[t[3]],sbox[t[0]]];rcon=mul(rcon,2)
            for j in range(4):w.append(w[(i-4)*4+j]^t[j])
        W=[int.from_bytes(bytes(w[i*4:i*4+4]),'big') for i in range(44)]
        def im(x):
            a,b,c,d=x>>24&255,x>>16&255,x>>8&255,x&255
            return (mul(a,14)^mul(b,11)^mul(c,13)^mul(d,9))<<24|(mul(a,9)^mul(b,14)^mul(c,11)^mul(d,13))<<16|(mul(a,13)^mul(b,9)^mul(c,14)^mul(d,11))<<8|(mul(a,11)^mul(b,13)^mul(c,9)^mul(d,14))
        rk=[W[40:]]+[[im(x) for x in W[r*4:r*4+4]] for r in range(9,0,-1)]+[W[:4]]
        out=bytearray();prev=int.from_bytes(iv,'big')
        T0,T1,T2,T3=Td
        for off in range(0,len(data)-15,16):
            blk=data[off:off+16]
            s=[int.from_bytes(blk[j*4:j*4+4],'big')^rk[0][j] for j in range(4)]
            for rnd in range(1,10):
                k=rk[rnd]
                s=[T0[s[j]>>24&255]^T1[s[(j-1)%4]>>16&255]^T2[s[(j-2)%4]>>8&255]^T3[s[(j-3)%4]&255]^k[j] for j in range(4)]
            k=rk[10];pl=bytearray()
            for j in range(4):
                word=bytes((inv_sbox[s[j]>>24&255],inv_sbox[s[(j-1)%4]>>16&255],inv_sbox[s[(j-2)%4]>>8&255],inv_sbox[s[(j-3)%4]&255]))
                pl+=(int.from_bytes(word,'big')^k[j]).to_bytes(4,'big')
            cur=int.from_bytes(blk,'big')
            out+=(int.from_bytes(pl,'big')^prev).to_bytes(16,'big');prev=cur
        return bytes(out)

    def _decrypt_img(self, data):
        try:
            try:
                from Crypto.Cipher import AES
                dec = AES.new(self.IMG_KEY, AES.MODE_CBC, self.IMG_IV).decrypt(data)
            except ImportError:
                try:
                    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
                    d = Cipher(algorithms.AES(self.IMG_KEY), modes.CBC(self.IMG_IV)).decryptor()
                    dec = d.update(data) + d.finalize()
                except ImportError:
                    # 壳内无 Crypto/cryptography 时纯 Python 兜底，
                    # 否则加密封面在壳端全部不显示
                    dec = self._aes_cbc_decrypt_pure(data, self.IMG_KEY, self.IMG_IV)
            if dec[:3] == b'\xff\xd8\xff':
                end = dec.rfind(b'\xff\xd9')
                return dec[:end + 2] if end != -1 else dec
            if dec[:8] == b'\x89PNG\r\n\x1a\n' or dec[:4] == b'GIF8' or (dec[:4] == b'RIFF' and dec[8:12] == b'WEBP'):
                pad = dec[-1]
                return dec[:-pad] if 0 < pad <= 16 else dec
            return None
        except Exception:
            return None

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
                        'vod_pic': self._proxy_pic(pic),
                        'vod_remarks': '',
                    })
                except Exception:
                    continue
            if len(items) >= 5:
                break
        return items

    def homeContent(self, filter=False):
        return {'class': [{'type_id': t, 'type_name': n} for t, n in self.classes],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        items = self._parse_list(self._fetch('/category/wpcz/'))
        return {'list': items[:40]}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        page = self._fetch('/category/%s/' % tid if pg == 1
                           else '/category/%s/%s/' % (tid, pg))
        items = self._parse_list(page)
        pages = [int(x) for x in re.findall(r'/category/%s/(\d+)/' % re.escape(str(tid)), page)]
        pagecount = max(pages) if pages else pg
        return {
            'list': items,
            'page': pg,
            'pagecount': pagecount,
            'limit': len(items) or 20,
            'total': pagecount * (len(items) or 20),
        }

    def _detail_m3u8(self, page):
        urls, seen = [], set()
        for m in re.finditer(r'"video"\s*:\s*\{\s*"url"\s*:\s*"([^"]+\.m3u8[^"]*)"', page or ''):
            u = html.unescape(m.group(1)).replace('\\/', '/')
            if u not in seen:
                seen.add(u)
                urls.append(u)
        if not urls:
            for m in re.finditer(r'(https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*)', page or ''):
                u = html.unescape(m.group(1)).replace('\\/', '/')
                if u not in seen:
                    seen.add(u)
                    urls.append(u)
        return urls

    def detailContent(self, ids):
        if isinstance(ids, (list, tuple)):
            vid = str(ids[0]) if ids else ''
        else:
            vid = str(ids or '')
        m = re.search(r'(\d+)', vid)
        vid = m.group(1) if m else vid
        if not vid:
            return {'list': []}
        page = self._fetch('/archives/%s/' % vid)
        if not page:
            return {'list': []}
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
            if pm and 'social-default' not in pm.group(1):
                pic = html.unescape(pm.group(1))
        desc = ''
        dm = re.search(r'property="og:description"\s+content="([^"]*)"', page)
        if dm:
            desc = self._clean(dm.group(1))
        urls = self._detail_m3u8(page)
        eps = []
        for i, u in enumerate(urls, 1):
            eps.append('%s$%s' % ('播放' if i == 1 else '播放%d' % i, u))
        vod = {
            'vod_id': vid,
            'vod_name': title or '51吃瓜',
            'vod_pic': self._proxy_pic(pic),
            'type_name': '51吃瓜',
            'vod_year': '',
            'vod_remarks': '' if eps else '暂无播放源',
            'vod_content': desc,
            'vod_play_from': '51吃瓜' if eps else '',
            'vod_play_url': '#'.join(eps),
        }
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        pg = int(pg or 1)
        page = self._fetch('/search/%s/%s/' % (quote(str(key)), pg))
        items = self._parse_list(page)
        pages = [int(x) for x in re.findall(r'/search/[^"\']*/(\d+)/', page)]
        pagecount = max(pages) if pages else (pg + 1 if len(items) >= 12 else pg)
        return {
            'list': items,
            'page': pg,
            'pagecount': pagecount,
            'limit': len(items) or 12,
            'total': pagecount * (len(items) or 12),
        }

    def playerContent(self, flag, id, vipFlags):
        play_id = str(id)
        if self._is_media(play_id):
            return self._play_result(play_id)
        return {'parse': 1, 'playUrl': '', 'url': play_id,
                'header': json.dumps(self.headers)}

    def localProxy(self, param):
        try:
            if (param or {}).get('type') != 'img':
                return [404, 'text/plain', '', {}]
            url = (param or {}).get('url', '')
            if not url:
                return [404, 'text/plain', '', {}]
            session = self._get_session()
            if session is None:
                return [404, 'text/plain', '', {}]
            rsp = session.get(url, headers=self.headers, timeout=(3, 8),
                              verify=False, stream=True,
                              proxies=session.proxies or None)
            chunks, size = [], 0
            for chunk in rsp.iter_content(65536):
                if chunk:
                    chunks.append(chunk)
                    size += len(chunk)
                if size > 5000000:
                    break
            rsp.close()
            content = b''.join(chunks)
            if not content:
                return [404, 'text/plain', '', {}]
            if content[:3] != b'\xff\xd8\xff' and content[:8] != b'\x89PNG\r\n\x1a\n':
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
        except Exception:
            return [404, 'text/plain', '', {}]
