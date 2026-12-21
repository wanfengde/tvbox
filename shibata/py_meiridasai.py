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


_AD_RE = re.compile(r'(广告|推广|棋牌|博彩|赌场|彩票|开户|注册送|下载APP|下载app|APP下载|官网导航|榜单TOP|发送邮件|获取最新地址|官方网址|最新地址|防走失|点击进入|福利群|加微信|加QQ|telegram|电报群)', re.I)


class Spider(Spider):
    _good_host = ''
    _bad_hosts = {}         # host -> 拉黑到期时间（连续 2 次传输失败才拉黑 20s）
    _fail_strikes = {}      # host -> 连续传输失败次数，成功清零
    _shared_cache = {}
    _redirect_hosts = {}    # host -> (真实域名, 记录时间)，10 分钟过期
    _shared_session = None
    _img_session = None     # 封面代理独立连接池，不与分类页抢连接
    _img_sem = threading.BoundedSemaphore(4)  # 封面并发闸：解密吃 GIL，无闸时 24 张积压饿死后续分类
    _img_cache = {}         # 去查询串封面键 -> (时间, 类型, 字节)，有界 LRU
    _img_cache_bytes = 0
    _img_fail = {}          # 封面键 -> 失败时间，负缓存防反复堵线程
    _aes_tables_cache = None  # AES 解密表只建一次，旧版每张封面重建
    _lock = threading.Lock()
    _host_latency = {}      # host -> 最近成功耗时秒（EWMA），慢镜像自动靠后
    _discovered = []        # 入口页新发现的 .cc 内容镜像
    _last_diag = []         # 最近一次前台失败的逐域名诊断
    _no_source_at = {}      # vid -> (已换镜像仍无源的确认时间, 试过的镜像数)，240s 内不重复轮换
    _CACHE_FRESH = 1800
    _CACHE_DETAIL = 240     # 详情页 m3u8 带 auth_key 时效，短缓存
    # 直连真实内容镜像优先（2026-12-21 实测：入口域名只返回 316B 跳转页，
    # 旧顺序每个分类都要串行走 入口跳转页->www入口页->www分类404->镜像，
    # 国内入口慢/被墙时 8s 总时限耗尽、根本轮不到镜像，只有首页缓存的
    # 第一个分类能开；.cc 镜像直连一跳出分类页）。入口仅作发现通道垫底。
    _mirror_hosts = [
        'https://lv3y2.vidbwpqjp.cc', 'https://barrier.vidbwpqjp.cc',
        'https://3recl.vidbwpqjp.cc', 'https://bottle.vidbwpqjp.cc',
        'https://angry.vidbwpqjp.cc', 'https://aid.vidbwpqjp.cc',
        'https://brush.mvoluxyv.cc', 'https://basket.pvaedlce.cc',
        'https://chain.pvaedlce.cc', 'https://car.mvoluxyv.cc',
        'https://appear.mvoluxyv.cc', 'https://action.pvaedlce.cc',
        'https://breath.ehgqjcwz.cc', 'https://annual.ehgqjcwz.cc',
        'https://bad.ehgqjcwz.cc',
    ]
    _entry_hosts = ['https://mrdsa5.com', 'https://mrdst3.com']
    _overseas_hosts = ['https://www.mrds66.com', 'https://mrds.com']
    _default_hosts = _mirror_hosts + _entry_hosts + _overseas_hosts
    IMG_KEY = b'f5d965df75336270'
    IMG_IV = b'97b60394abc2fbe1'
    block_words = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生',
                   '偷拍', '监控', '门事件', '换脸', '强奸',
                   'AI去衣', '去衣', '私拍流出', '私密视频流出', '视频泄密')
    classes = [
        ('mrds', '每日大赛'), ('ztds', '主题大赛'), ('rstt', '热搜吃瓜'),
        ('xazd', '校园学生'), ('blyp', '必撸大赛'), ('fctg', '反差泄密'),
        ('mhds', '网红黑料'), ('lqdp', '猎奇重口'), ('jdsj', 'AV看片'),
        ('mxwh', '明星大赛'), ('smdh', '动漫之家'), ('dypd', '影视国漫'),
        ('mtds', 'cos写真'), ('ysds', '声控ASMR'), ('czds', '寸止挑战'),
        ('hjds', '混剪PMV'), ('tgds', '原创投稿'), ('omjp', '欧美精品'),
        ('qwcs', '全网参赛'), ('aijc', 'AI剧场'),
    ]

    def __init__(self):
        try:
            super().__init__()
        except Exception:
            self._init_super_failed = True
        self._ext_host = ''
        self._diag = []
        self.hosts = list(self._default_hosts)
        self.host = self.hosts[0]
        self.session = None
        self.headers = self._make_headers(self.host)

    def getName(self):
        return '每日大赛'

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
        self._diag = []
        # ext 若是入口跳转域名不抢首位（只会多走两跳）；记住的可用镜像
        # 永远排第一，ext 是未知真实域名时排第二作备选。
        self.hosts = self._ordered_hosts()
        self.host = self.hosts[0]
        self._page_cache = Spider._shared_cache
        self.headers = self._make_headers(self.host)
        self.session = self._get_session()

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

    def _get_session(self, img=False):
        # 页面与封面分开两个 Session/连接池：壳并发拉几十张封面时
        # 不占用分类页连接，分类直连好域名秒回。
        attr = '_img_session' if img else '_shared_session'
        with Spider._lock:
            session = getattr(Spider, attr)
            if session is None:
                try:
                    import requests
                    from requests.adapters import HTTPAdapter
                    session = requests.Session()
                    adapter = HTTPAdapter(
                        pool_connections=10 if img else 6,
                        pool_maxsize=6 if img else 8, max_retries=0,
                        pool_block=False)
                    session.mount('https://', adapter)
                    session.mount('http://', adapter)
                    setattr(Spider, attr, session)
                except ImportError:
                    session = None
        if not img:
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

    def _play_header(self):
        return json.dumps({
            'User-Agent': self.headers.get('User-Agent', ''),
            'Referer': self.host + '/',
        })

    def _play_result(self, url):
        # 详情页已提取真 m3u8 直链，直接 parse:0 交播放器，不再串行探测。
        return {'parse': 0, 'playUrl': '', 'url': str(url or ''),
                'header': self._play_header()}

    # ---------- 诊断 ----------
    @staticmethod
    def _short_host(host):
        return urlparse(host or '').netloc or str(host or '')

    def _diag_item(self, where=''):
        diag = getattr(self, '_diag', None) or Spider._last_diag
        summary = '；'.join(diag) if diag else '无可用镜像'
        if len(summary) > 140:
            summary = summary[:140] + '…'
        return {'vod_id': 'diag',
                'vod_name': '⚠ 每日大赛加载失败（%s）' % (where or '分类'),
                'vod_pic': '',
                'vod_remarks': '镜像轮换全失败：' + summary,
                'diag': '\n'.join(diag)}

    # ---------- 镜像轮换排序（顺序 fetch，无后台线程） ----------
    @staticmethod
    def _redirect_target(host, redirect=None):
        if redirect is None:
            with Spider._lock:
                redirect = dict(Spider._redirect_hosts)
        item = redirect.get(host)
        if item and time.time() - item[1] < 600:
            return item[0]
        return ''

    def _ordered_hosts(self):
        now = time.time()
        with Spider._lock:
            good = Spider._good_host
            bad = dict(Spider._bad_hosts)
            latency = dict(Spider._host_latency)
            redirect = dict(Spider._redirect_hosts)
            discovered = list(Spider._discovered)
        ext = self._ext_host
        mirrors = list(self._mirror_hosts)
        for d in discovered:
            if d not in mirrors:
                mirrors.append(d)

        def key(base):
            def _k(item):
                i, h = item
                return latency.get(h, base + 0.15 * i)
            return _k

        ordered = []
        # 记住的可用域名第一（拉黑期内除外）；ext 非入口时第二
        for front in (good, ext if ext not in self._entry_hosts else ''):
            if front and front not in ordered and bad.get(front, 0) <= now:
                ordered.append(front)
        ordered += [h for _, h in sorted(enumerate(mirrors), key=key(0.6))]
        entry = list(self._entry_hosts)
        if self._ext_host in entry:
            entry.remove(self._ext_host)
            entry.insert(0, self._ext_host)
        ordered += [h for _, h in sorted(enumerate(entry), key=key(2.0))]
        ordered += [h for _, h in sorted(enumerate(self._overseas_hosts),
                                          key=key(4.0))]
        # 已知跳转：真实域名排在原域名前面省一跳，但原域名保留作兜底，
        # 不整体替换（旧版替换后候选塌缩、真实域名一死全灭）。
        expanded = []
        for h in ordered:
            target = Spider._redirect_target(h, redirect)
            if target and target != h:
                expanded.append(target)
            expanded.append(h)
        ordered = list(dict.fromkeys(expanded))
        # 拉黑期内的普通域名沉底；好域名永远第一重试（抖动误拉黑
        # 也不放逐，否则后续分类串行试死镜像烧时限）
        ordered = ([h for h in ordered if bad.get(h, 0) <= now]
                   + [h for h in ordered if bad.get(h, 0) > now])
        if good and good in ordered:
            ordered.remove(good)
            ordered.insert(0, good)
        elif good:
            ordered.insert(0, good)
        return ordered

    def _record_ok(self, host, real_host, path, text, ms, source=''):
        now = time.time()
        with Spider._lock:
            Spider._good_host = real_host
            for h in {host, real_host}:
                Spider._bad_hosts.pop(h, None)
                Spider._fail_strikes.pop(h, None)
                old = Spider._host_latency.get(h)
                Spider._host_latency[h] = ms if old is None else old * 0.5 + ms * 0.5
            if real_host != host:
                Spider._redirect_hosts[host] = (real_host, now)
            if source and source != real_host:
                Spider._redirect_hosts[source] = (real_host, now)
            Spider._shared_cache[path] = (now, text)
            if len(Spider._shared_cache) > 240:
                for k in sorted(Spider._shared_cache,
                                key=lambda k: Spider._shared_cache[k][0])[:40]:
                    Spider._shared_cache.pop(k, None)
        self.host = real_host
        self.headers['Referer'] = real_host + '/'

    def _record_fail(self, host):
        """仅传输层失败（连接/读取超时、TLS、5xx）计一击；连续 2 击
        才拉黑 20s 并清好域名。旧版一击拉黑 60s+清好域名，国内网络
        一次抖动就丢掉唯一可用镜像，后续分类逐个轮换死镜像烧完
        总时限——「只有首个分类能开」的根因。无效页/4xx 是域名已
        响应，不计击、不拉黑。"""
        with Spider._lock:
            strikes = Spider._fail_strikes.get(host, 0) + 1
            Spider._fail_strikes[host] = strikes
            if strikes >= 2:
                # 拉黑只沉底普通镜像；不清好域名、好域名仍排第一重试
                Spider._bad_hosts[host] = time.time() + 20

    @staticmethod
    def _err_reason(exc):
        name = type(exc).__name__
        if 'ConnectTimeout' in name:
            return '连接超时'
        if 'ReadTimeout' in name:
            return '读取超时'
        if 'SSLError' in name or 'Certificate' in name:
            return 'TLS失败'
        if 'ConnectionError' in name or 'NewConnection' in name:
            return '连接失败'
        if 'Timeout' in name:
            return '超时'
        return name

    def _attempt(self, session, host, path, deadline, budget=(0.8, 2.0)):
        """单域名尝试。kind=ok/jump/invalid/fail；只有 fail（传输层）
        计击拉黑，invalid（域名已响应但页面不对）不计击。"""
        t0 = time.time()
        rem = deadline - t0
        if rem < 0.4:
            return {'kind': 'invalid', 'reason': '总时限已到', 'ms': 0}
        try:
            rsp = session.get(
                host + path,
                headers=dict(self.headers, Referer=host + '/'),
                timeout=(min(budget[0], rem),
                         max(0.6, min(budget[1], rem - 0.2))),
                verify=False, stream=True)
            status = rsp.status_code
            if status != 200:
                rsp.close()
                return {'kind': 'fail' if status >= 500 else 'invalid',
                        'reason': 'HTTP %d' % status,
                        'ms': time.time() - t0}
            chunks, size = [], 0
            for chunk in rsp.iter_content(65536):
                if chunk:
                    chunks.append(chunk)
                    size += len(chunk)
                if time.time() > deadline or size > 1500000:
                    break
            final_url = rsp.url or ''
            rsp.close()
            text = b''.join(chunks).decode('utf-8', 'ignore')
            ms = time.time() - t0
            low = text[:4000].lower()
            if (len(text) > 500 and 'checkpoint' not in low
                    and 'just a moment' not in low
                    and any(k in text for k in ('/archives/', 'post-card',
                                                'data-config', 'm3u8',
                                                '/category/', '/search/'))):
                fp = urlparse(final_url)
                real = fp.scheme + '://' + fp.netloc if fp.netloc else host
                return {'kind': 'ok', 'text': text, 'real': real, 'ms': ms}
            if len(text) < 2000:
                m = re.search(r'href="(https?://[^"]+)"', text)
                if m:
                    tp = urlparse(html.unescape(m.group(1)))
                    target = tp.scheme + '://' + tp.netloc
                    if target and target != host and '.' in tp.netloc:
                        return {'kind': 'jump', 'target': target, 'ms': ms,
                                'reason': '跳转页→' + tp.netloc}
            return {'kind': 'invalid', 'reason': '无效页(%dB)' % len(text),
                    'ms': ms}
        except Exception as exc:
            return {'kind': 'fail', 'reason': self._err_reason(exc),
                    'ms': time.time() - t0}

    def _entry_mirrors(self, session, entry_host, deadline, diag):
        """抓官方入口页首页，提取 .cc 内容镜像（页面靠后的优先）。

        旧版要求页面含「官方入口」四字，入口页改版后该字样已消失，
        提取恒为空、每分类白走一趟 www 入口+404。改为按镜像数量判定。
        """
        rem = deadline - time.time()
        if rem < 1:
            diag.append('%s 入口页无时间抓取' % self._short_host(entry_host))
            return []
        try:
            rsp = session.get(
                entry_host + '/',
                headers=dict(self.headers, Referer=entry_host + '/'),
                timeout=(1, max(0.8, min(2.5, rem - 0.5))),
                verify=False)
            text = rsp.text or ''
            rsp.close()
        except Exception as exc:
            diag.append('%s 入口页%s' % (self._short_host(entry_host),
                                         self._err_reason(exc)))
            return []
        mirrors = []
        for m in re.finditer(r'https?://([\w-]+\.[\w-]+\.cc)\b', text):
            if m.group(1).startswith('www.'):
                continue
            mirror = 'https://' + m.group(1)
            if mirror != entry_host and mirror not in mirrors:
                mirrors.append(mirror)
        if len(mirrors) < 2:
            diag.append('%s 入口页无镜像信息' % self._short_host(entry_host))
            return []
        mirrors.reverse()
        with Spider._lock:
            for mirror in mirrors:
                if mirror not in Spider._discovered:
                    Spider._discovered.append(mirror)
            del Spider._discovered[:-12]
        return mirrors

    def _fetch(self, url):
        """顺序 fetch，无后台线程：缓存秒回→记住的可用域名直连
        （传输失败原地重试一次）→其余镜像短超时轮换→入口发现→
        海外。总时限 8s；全失败时有旧缓存先返旧页。"""
        path = str(url or '')
        if path.startswith('http'):
            p = urlparse(path)
            path = p.path + (('?' + p.query) if p.query else '')
        if not path.startswith('/'):
            path = '/' + path
        session = self._get_session()
        if session is None:
            self._diag = ['requests 不可用']
            return ''
        with Spider._lock:
            hit = Spider._shared_cache.get(path)
            good = Spider._good_host
        ttl = self._CACHE_DETAIL if path.startswith('/archives/') \
            else self._CACHE_FRESH
        if hit and time.time() - hit[0] < ttl:
            return hit[1]
        # 分类/搜索旧页 2 小时内先返旧页秒开，不阻塞等刷新（详情不走此路）
        if hit and time.time() - hit[0] < 7200 and path.startswith(
                ('/category/', '/search/')):
            return hit[1]
        diag = []
        deadline = time.time() + 8
        queue = self._ordered_hosts()
        tried = set()
        pending_redirect = {}
        entry_seen = set()
        while queue:
            host = queue.pop(0)
            if host in tried:
                continue
            tried.add(host)
            if deadline - time.time() < 0.4:
                diag.append('总时限已到，未试：' + ','.join(
                    self._short_host(h) for h in queue[:4]))
                break
            # 好域名给足预算；轮换镜像短超时快速跳过死域名
            budget = (1.5, 4.0) if host == good else (1.2, 2.5)
            r = self._attempt(session, host, path, deadline, budget)
            if r['kind'] == 'fail' and host == good \
                    and deadline - time.time() > 2:
                diag.append('%s %s(%.1fs)，原地重试' % (
                    self._short_host(host), r.get('reason', '失败'), r['ms']))
                r = self._attempt(session, host, path, deadline, budget)
            if r['kind'] == 'ok':
                self._record_ok(host, r['real'], path, r['text'], r['ms'],
                                source=pending_redirect.get(host, ''))
                self._diag = diag
                return r['text']
            diag.append('%s %s(%.1fs)' % (self._short_host(host),
                                          r.get('reason', '失败'), r['ms']))
            if r['kind'] == 'jump':
                target = r['target']
                # 入口跳 www.*.cc 官方入口页（无分类页，直接试分类必 404）：
                # 抓其首页提取最新 .cc 镜像排队首，不试 www 本身。
                if urlparse(target).netloc.startswith('www.'):
                    if target not in entry_seen:
                        entry_seen.add(target)
                        mirrors = self._entry_mirrors(
                            session, target, deadline, diag)
                        for mirror in reversed(mirrors):
                            pending_redirect[mirror] = host
                            if mirror in tried:
                                continue
                            if mirror in queue:
                                queue.remove(mirror)
                            queue.insert(0, mirror)
                    continue
                pending_redirect[target] = host
                if target not in tried:
                    queue.insert(0, target)
                continue
            if r['kind'] == 'fail':
                self._record_fail(host)
        self._diag = diag
        with Spider._lock:
            Spider._last_diag = diag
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
        cached = Spider._aes_tables_cache
        if cached is None:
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
            Spider._aes_tables_cache=(sbox,inv_sbox,Td)
        else:
            sbox,inv_sbox,Td=cached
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
                r'href="/archives/(\d+)/"\s*>\s*<div class="post-card" id="post-card-\1"[\s\S]*?loadBannerDirect\(\'([^\']+)\''
                r'[\s\S]*?post-card-title"[^>]*>([^<]+)<'),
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
        items = self._parse_list(self._fetch('/category/mrds/'))
        if not items:
            return {'list': [self._diag_item('首页')]}
        return {'list': items[:40]}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = int(pg or 1)
        page = self._fetch('/category/%s/' % tid if pg == 1
                           else '/category/%s/%s/' % (tid, pg))
        items = self._parse_list(page) or [self._diag_item('分类'+str(tid))]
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
        """详情页提取播放直链，本地解析秒出，不发播放前探测请求。
        主路 data-config 单/双引号 JSON 的 video.url；兜底扫
        "url"/"src" 字段与裸 m3u8/mp4 链接（含斜杠转义）。
        只有 video_h265 时也收（聊胜于无播放源）。"""
        urls, seen = [], set()

        def add(u):
            u = html.unescape(str(u or '')).replace('\\/', '/')
            u = u.replace('\\u002f', '/').replace('\\u002F', '/').strip()
            if re.search(r'\.(?:m3u8|mp4)(?:$|[?#])', u, re.I) \
                    and u not in seen:
                seen.add(u)
                urls.append(u)

        text = page or ''
        for pat in (r"data-config='(\{.*?\})'\s*(?:>|/>)",
                    r'data-config="(\{.*?\})"\s*(?:>|/>)'):
            for m in re.finditer(pat, text, re.S):
                try:
                    cfg = json.loads(html.unescape(m.group(1)))
                except Exception:
                    continue
                if not isinstance(cfg, dict):
                    continue
                for key in ('video', 'video_h265'):
                    video = cfg.get(key)
                    if isinstance(video, dict):
                        add(video.get('url') or video.get('src'))
                    elif isinstance(video, list):
                        for v in video:
                            if isinstance(v, dict):
                                add(v.get('url') or v.get('src'))
                    if urls:
                        break
                if urls:
                    break
            if urls:
                break
        if not urls:
            flat = text.replace('\\/', '/').replace('\\u002f', '/') \
                .replace('\\u002F', '/')
            for m in re.finditer(
                    r'"(?:url|src)"\s*:\s*"([^"]+\.(?:m3u8|mp4)[^"]*)"',
                    flat, re.I):
                add(m.group(1))
            if not urls:
                for m in re.finditer(
                        r'(https?://[^\s"\'<>]+\.(?:m3u8|mp4)[^\s"\'<>]*)',
                        flat, re.I):
                    add(m.group(1))
        return urls

    def _fetch_detail_page(self, vid):
        """详情页取页+提源。首镜像页面能开但提不到播放源时，不直接
        诊断卡：绕过缓存换其他镜像（不同主域优先，含海外站）逐个
        重试提取，最多再试 4 个、总时限 6s，任一镜像提到源即采用
        并记住该域名、覆盖无源缓存。全部镜像都无源才返回无源，
        并记 240s 负缓存，免得图文/公告帖每次点击都轮换一遍。
        无源是域名已正常响应，不计击、不拉黑。返回 (page, urls, 已换镜像数)。"""
        path = '/archives/%s/' % vid
        page = self._fetch(path)
        urls = self._detail_m3u8(page)
        if urls or not page:
            return page, urls, 0
        now = time.time()
        with Spider._lock:
            hit = Spider._no_source_at.get(vid)
        if hit and now - hit[0] < self._CACHE_DETAIL:
            return page, [], hit[1]
        session = self._get_session()
        if session is None:
            return page, [], 0
        with Spider._lock:
            good = Spider._good_host
        tried = {self.host, good}
        # 不同主域优先：同后端跳转的镜像内容相同，换主域才有新机会；
        # 海外站独立部署，排在前几个镜像之后作异构兜底。
        ordered, seen_suffix = [], set()
        for host in self._ordered_hosts():
            suffix = '.'.join(self._short_host(host).split('.')[-2:])
            if suffix not in seen_suffix:
                seen_suffix.add(suffix)
                ordered.append(host)
        for host in self._ordered_hosts():
            if host not in ordered:
                ordered.append(host)
        candidates = [h for h in ordered if h not in tried]
        overseas = [h for h in self._overseas_hosts if h in candidates]
        candidates = candidates[:1] + overseas[:1] + \
            [h for h in candidates[1:] if h not in overseas]
        deadline = time.time() + 6
        retried = 0
        queue = list(candidates)
        while queue and retried < 4 and deadline - time.time() > 0.5:
            host = queue.pop(0)
            if host in tried:
                continue
            tried.add(host)
            retried += 1
            r = self._attempt(session, host, path, deadline,
                              budget=(0.8, 2.0))
            if r['kind'] == 'jump':
                target = r.get('target', '')
                if target and target not in tried \
                        and not urlparse(target).netloc.startswith('www.'):
                    queue.insert(0, target)
                continue
            if r['kind'] == 'fail':
                self._record_fail(host)
                continue
            if r['kind'] == 'ok':
                urls2 = self._detail_m3u8(r['text'])
                if urls2:
                    self._record_ok(host, r['real'], path, r['text'],
                                    r['ms'])
                    with Spider._lock:
                        Spider._no_source_at.pop(vid, None)
                    return r['text'], urls2, retried
                # 该镜像也无源：不覆盖缓存、不改好域名，继续换下一个
        with Spider._lock:
            Spider._no_source_at[vid] = (time.time(), retried)
        return page, [], retried

    def detailContent(self, ids=None):
        if isinstance(ids, (list, tuple)):
            vid = str(ids[0]) if ids else ''
        else:
            vid = str(ids or '')
        m = re.search(r'(\d+)', vid)
        vid = m.group(1) if m else vid
        if not vid:
            return {'list': []}
        page, urls, retried = self._fetch_detail_page(vid)
        if not page:
            return {'list': [self._diag_item('详情')]}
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
        eps = []
        for i, u in enumerate(urls, 1):
            eps.append('%s$%s' % ('播放' if i == 1 else '播放%d' % i, u))
        vod = {
            'vod_id': vid,
            'vod_name': title or '每日大赛',
            'vod_pic': self._proxy_pic(pic),
            'type_name': '每日大赛',
            'vod_year': '',
            'vod_remarks': '' if eps else '⚠已换%d个镜像仍无播放源（疑图文/公告帖）' % retried,
            'vod_content': desc,
            'vod_play_from': '每日大赛' if eps else '',
            'vod_play_url': '#'.join(eps),
        }
        return {'list': [vod]}

    def searchContent(self, key, quick=False, pg='1'):
        pg = int(pg or 1)
        page = self._fetch('/search/%s/%s/' % (quote(str(key)), pg))
        items = self._parse_list(page) or [self._diag_item('搜索')]
        pages = [int(x) for x in re.findall(r'/search/[^"\']*/(\d+)/', page)]
        pagecount = max(pages) if pages else (pg + 1 if len(items) >= 12 else pg)
        return {
            'list': items,
            'page': pg,
            'pagecount': pagecount,
            'limit': len(items) or 12,
            'total': pagecount * (len(items) or 12),
        }

    def playerContent(self, flag, id, vipFlags=None):
        play_id = str(id)
        if self._is_media(play_id):
            return self._play_result(play_id)
        return {'parse': 1, 'playUrl': '', 'url': play_id,
                'header': self._play_header()}

    def localProxy(self, param):
        # 封面闸 4 并发+1s 快失败+解密后缓存：旧版无闸无缓存，
        # 一屏 24 张并发下载/纯 Python 解密抢 GIL 与带宽，
        # 后续分类被饿死（首类能开、后面慢/空的共同根因）。
        try:
            if (param or {}).get('type') != 'img':
                return [404, 'text/plain', '', {}]
            url = (param or {}).get('url', '')
            if not url:
                return [404, 'text/plain', '', {}]
            p = urlparse(url)
            key = p.scheme + '://' + p.netloc + p.path
            with Spider._lock:
                hit = Spider._img_cache.get(key)
                if hit and time.time() - hit[0] < 1800:
                    return [200, hit[1], hit[2], {}]
                if time.time() - Spider._img_fail.get(key, 0) < 8:
                    return [404, 'text/plain', '', {}]
            if not Spider._img_sem.acquire(timeout=1):
                return [404, 'text/plain', '', {}]
            try:
                session = self._get_session(img=True)
                if session is None:
                    return [404, 'text/plain', '', {}]
                deadline = time.time() + 6
                rsp = session.get(url, headers=dict(self.headers),
                                  timeout=(2, 4), verify=False, stream=True)
                chunks, size = [], 0
                for chunk in rsp.iter_content(65536):
                    if chunk:
                        chunks.append(chunk)
                        size += len(chunk)
                    if size > 5000000 or time.time() > deadline:
                        break
                rsp.close()
                content = b''.join(chunks)
                if content and content[:3] != b'\xff\xd8\xff' and content[:8] != b'\x89PNG\r\n\x1a\n':
                    content = self._decrypt_img(content) or b''
                if not content:
                    with Spider._lock:
                        Spider._img_fail[key] = time.time()
                        if len(Spider._img_fail) > 240:
                            for k in list(Spider._img_fail)[:80]:
                                Spider._img_fail.pop(k, None)
                    return [404, 'text/plain', '', {}]
                ctype = 'image/jpeg'
                if content[:8] == b'\x89PNG\r\n\x1a\n':
                    ctype = 'image/png'
                elif content[:4] == b'GIF8':
                    ctype = 'image/gif'
                elif content[:4] == b'RIFF' and content[8:12] == b'WEBP':
                    ctype = 'image/webp'
                with Spider._lock:
                    old = Spider._img_cache.pop(key, None)
                    if old:
                        Spider._img_cache_bytes -= len(old[2])
                    Spider._img_cache[key] = (time.time(), ctype, content)
                    Spider._img_cache_bytes += len(content)
                    while (len(Spider._img_cache) > 240
                           or Spider._img_cache_bytes > 32 * 1024 * 1024):
                        k = next(iter(Spider._img_cache))
                        Spider._img_cache_bytes -= len(
                            Spider._img_cache.pop(k)[2])
                return [200, ctype, content, {}]
            finally:
                Spider._img_sem.release()
        except Exception:
            return [404, 'text/plain', '', {}]
