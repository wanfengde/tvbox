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
    _host_latency = {}      # host -> 最近成功耗时秒（EWMA），慢镜像自动靠后轮换
    _discovered = []        # 入口页新发现的 .cc 内容镜像
    _last_diag = []         # 最近一次前台失败的逐域名诊断
    _last_ok_at = 0
    _last_fail_at = 0
    _inflight = {}          # path -> Event，同路径并发请求合并
    _prefetching = set()
    _CACHE_FRESH = 1800
    _CACHE_STALE = 7200
    # 直连真实内容镜像优先（2026-12-21 实测：入口域名只返回 326B 跳转页，
    # 旧顺序冷启动要串行走 入口跳转页->官方入口页->.cc镜像 三跳；
    # .cc 镜像直连一跳出分类页）。入口域名仅作镜像全挂时的发现通道垫底，
    # 海外主站/永久域名（官方标注需 VPN）最后。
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
    _overseas_hosts = ['https://51cg1.com', 'https://chigua.com']
    _default_hosts = _mirror_hosts + _entry_hosts + _alias_hosts + _overseas_hosts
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
        self._diag = []
        with Spider._lock:
            good = Spider._good_host
            effective_ext = Spider._redirect_hosts.get(self._ext_host, self._ext_host)
        # ext 若是入口跳转域名（如接口里填的 51cgf39.com）不抢首位：
        # 它只会多走两跳；直连 .cc 镜像，入口仅作发现通道。
        # ext 是未知真实域名/已知镜像时尊重配置放首位。
        if effective_ext and effective_ext not in self._entry_hosts:
            self.hosts = [effective_ext] + [h for h in self._default_hosts if h != effective_ext]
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
                        try:
                            from requests.adapters import HTTPAdapter
                            adapter = HTTPAdapter(pool_connections=10,
                                                  pool_maxsize=20, max_retries=0)
                            Spider._shared_session.mount('https://', adapter)
                            Spider._shared_session.mount('http://', adapter)
                        except Exception:
                            pass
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

    def _play_header(self):
        return json.dumps({
            'User-Agent': self.headers.get('User-Agent', ''),
            'Referer': self.host + '/',
        })

    def _play_result(self, url):
        # 详情页已提取真 m3u8 直链，直接 parse:0 交播放器。
        # 旧版先 _probe_media 串行请求一遍清单（冷连接实测 +1.76s），
        # 播放器随后还要再请求同一清单，纯属重复等待，已去掉。
        return {'parse': 0, 'playUrl': '', 'url': str(url or ''),
                'header': self._play_header()}

    # ---------- 诊断 ----------
    @staticmethod
    def _short_host(host):
        return urlparse(host or '').netloc or str(host or '')

    def _diag_text(self):
        diag = getattr(self, '_diag', None) or Spider._last_diag
        return '\n'.join(diag)

    def _diag_item(self):
        """失败时返回可诊断的占位项，不静默空列表。"""
        diag = getattr(self, '_diag', None) or Spider._last_diag
        summary = '；'.join(diag) if diag else '无可用镜像'
        if len(summary) > 140:
            summary = summary[:140] + '…'
        return {
            'vod_id': 'diag',
            'vod_name': '⚠ 51吃瓜加载失败（点开看诊断）',
            'vod_pic': '',
            'vod_remarks': '镜像轮换全失败：' + summary,
            'diag': self._diag_text(),
        }

    def _diag_vod(self):
        diag = getattr(self, '_diag', None) or Spider._last_diag
        with Spider._lock:
            good = Spider._good_host
            latency = dict(Spider._host_latency)
        lines = []
        if diag:
            lines.append('本次失败逐域名诊断（已自动轮换全部镜像）：')
            lines.extend('· ' + d for d in diag)
            lines.append('建议：换网络/Wi-Fi 后重试，或稍后再开（镜像可能临时被墙）。')
        else:
            lines.append('暂无失败记录，镜像轮换正常。')
        if good:
            lines.append('当前可用镜像：%s（最近耗时 %.2fs）'
                         % (self._short_host(good), latency.get(good, 0)))
        summary = '；'.join(diag) if diag else '镜像正常'
        return {
            'vod_id': 'diag',
            'vod_name': '⚠ 51吃瓜诊断',
            'vod_pic': '',
            'type_name': '51吃瓜',
            'vod_year': '',
            'vod_remarks': summary[:140],
            'vod_content': '\n'.join(lines),
            'vod_play_from': '',
            'vod_play_url': '',
            'diag': self._diag_text(),
        }

    # ---------- 镜像轮换排序 ----------
    def _ordered_hosts(self):
        now = time.time()
        with Spider._lock:
            good = Spider._good_host
            bad = dict(Spider._bad_hosts)
            latency = dict(Spider._host_latency)
            redirect = dict(Spider._redirect_hosts)
            discovered = list(Spider._discovered)
        ext = redirect.get(self._ext_host, self._ext_host)
        mirrors = list(self._mirror_hosts)
        for d in discovered:
            if d not in mirrors:
                mirrors.append(d)

        def key(base):
            def _k(item):
                i, h = item
                est = latency.get(h, base + 0.15 * i)
                if h == good:
                    est *= 0.7
                return (1 if bad.get(h, 0) > now else 0, est)
            return _k

        ordered = []
        if ext and ext not in self._entry_hosts:
            ordered.append(ext)
        ordered += [h for _, h in sorted(enumerate(mirrors), key=key(0.6))]
        entry = list(self._entry_hosts)
        if ext in entry:
            entry.remove(ext)
            entry.insert(0, ext)
        ordered += [h for _, h in sorted(enumerate(entry), key=key(2.0))]
        ordered += [h for _, h in sorted(enumerate(self._alias_hosts), key=key(3.0))]
        ordered += [h for _, h in sorted(enumerate(self._overseas_hosts), key=key(4.0))]
        # 已知跳转关系直接替换成真实域名，省一跳
        ordered = [redirect.get(h, h) for h in ordered]
        return list(dict.fromkeys(ordered))

    def _record_ok(self, host, real_host, path, text, ms, source=''):
        now = time.time()
        with Spider._lock:
            Spider._good_host = real_host
            Spider._bad_hosts.pop(host, None)
            Spider._bad_hosts.pop(real_host, None)
            for h in {host, real_host}:
                old = Spider._host_latency.get(h)
                Spider._host_latency[h] = ms if old is None else old * 0.5 + ms * 0.5
            if real_host != host:
                Spider._redirect_hosts[host] = real_host
            if source and source != real_host:
                Spider._redirect_hosts[source] = real_host
            Spider._shared_cache[path] = (now, text)
            if len(Spider._shared_cache) > 240:
                for k in sorted(Spider._shared_cache,
                                key=lambda k: Spider._shared_cache[k][0])[:40]:
                    Spider._shared_cache.pop(k, None)
            Spider._last_ok_at = now
        self.host = real_host
        self.headers['Referer'] = real_host + '/'

    def _record_fail(self, host, ms):
        with Spider._lock:
            Spider._bad_hosts[host] = time.time() + 45
            Spider._host_latency[host] = max(Spider._host_latency.get(host, 0), ms, 2.0)
            if Spider._good_host == host:
                Spider._good_host = ''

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

    def _attempt(self, session, host, path, deadline):
        """单域名尝试。返回 dict: kind=ok/jump/fail, text/real/target/reason, ms。"""
        t0 = time.time()
        rem = deadline - t0
        if rem < 0.5:
            return {'kind': 'fail', 'reason': '总时限已到', 'ms': 0}
        try:
            rsp = session.get(
                host + path,
                headers=dict(self.headers, Referer=host + '/'),
                timeout=(min(1.0, rem), max(0.8, min(3.0, rem - 0.3))),
                verify=False, stream=True,
                proxies=session.proxies or None)
            status = rsp.status_code
            if status != 200:
                rsp.close()
                return {'kind': 'fail', 'reason': 'HTTP %d' % status,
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
                    and ('/archives/' in text or 'post-card' in text or 'm3u8' in text)):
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
            return {'kind': 'fail', 'reason': '无效页(%dB)' % len(text), 'ms': ms}
        except Exception as exc:
            return {'kind': 'fail', 'reason': self._err_reason(exc),
                    'ms': time.time() - t0}

    def _entry_mirrors(self, session, entry_host, deadline, diag):
        """抓官方入口页首页，提取 .cc 内容镜像（页面靠后的“最新地址”优先）。"""
        rem = deadline - time.time()
        if rem < 1:
            diag.append('%s 入口页无时间抓取' % self._short_host(entry_host))
            return []
        try:
            rsp = session.get(
                entry_host + '/',
                headers=dict(self.headers, Referer=entry_host + '/'),
                timeout=(1, max(0.8, min(2.5, rem - 0.5))),
                verify=False, proxies=session.proxies or None)
            text = rsp.text or ''
            rsp.close()
        except Exception as exc:
            diag.append('%s 入口页%s' % (self._short_host(entry_host),
                                         self._err_reason(exc)))
            return []
        if '官方入口' not in text:
            diag.append('%s 入口页无镜像信息' % self._short_host(entry_host))
            return []
        mirrors = []
        for m in re.finditer(r'https?://([\w-]+\.[\w-]+\.cc)\b', text):
            mirror = 'https://' + m.group(1)
            if mirror != entry_host and mirror not in mirrors:
                mirrors.append(mirror)
        mirrors.reverse()
        with Spider._lock:
            for mirror in mirrors:
                if mirror not in Spider._discovered:
                    Spider._discovered.append(mirror)
        return mirrors

    def _race(self, hosts, path, diag):
        """冷启动多镜像并行竞速：先出有效页者胜，其余后台收尾只记耗时。"""
        state = {'decided': False, 'text': '', 'done': 0, 'jumps': []}
        lock = threading.Lock()
        finished = threading.Event()
        deadline = time.time() + 6

        def worker(host):
            session = None
            try:
                import requests
                session = requests.Session()
                r = self._attempt(session, host, path, deadline)
            except Exception as exc:
                r = {'kind': 'fail', 'reason': self._err_reason(exc), 'ms': 0}
            finally:
                if session is not None:
                    try:
                        session.close()
                    except Exception:
                        pass
            with lock:
                if r['kind'] == 'ok' and not state['decided']:
                    state['decided'] = True
                    state['text'] = r['text']
                    self._record_ok(host, r['real'], path, r['text'], r['ms'])
                elif r['kind'] == 'ok':
                    with Spider._lock:
                        Spider._host_latency[host] = r['ms']
                else:
                    diag.append('%s %s(%.1fs)' % (self._short_host(host),
                                                  r.get('reason', '失败'), r['ms']))
                    if r['kind'] == 'jump':
                        state['jumps'].append((host, r['target']))
                    self._record_fail(host, r['ms'])
                state['done'] += 1
                if state['decided'] or state['done'] >= len(hosts):
                    finished.set()

        for host in hosts:
            threading.Thread(target=worker, args=(host,), daemon=True).start()
        finished.wait(6.5)
        return state['text'], state['jumps']

    # ---------- 预取 ----------
    def _prefetch(self, paths):
        todo = []
        now = time.time()
        with Spider._lock:
            if Spider._last_fail_at > Spider._last_ok_at and now - Spider._last_fail_at < 30:
                return
            for path in paths:
                hit = Spider._shared_cache.get(path)
                if hit and now - hit[0] < self._CACHE_FRESH:
                    continue
                if path in Spider._prefetching or path in Spider._inflight:
                    continue
                Spider._prefetching.add(path)
                todo.append(path)
        if not todo:
            return
        queue = list(todo)
        qlock = threading.Lock()

        def worker():
            clone = Spider()
            clone.init(self._ext_host)
            while True:
                with qlock:
                    if not queue:
                        return
                    path = queue.pop(0)
                try:
                    clone._fetch(path, foreground=False)
                except Exception:
                    pass
                finally:
                    with Spider._lock:
                        Spider._prefetching.discard(path)

        for _ in range(min(3, len(todo))):
            threading.Thread(target=worker, daemon=True).start()

    def _schedule_refresh(self, path):
        with Spider._lock:
            if path in Spider._prefetching:
                return
            Spider._prefetching.add(path)

        def worker():
            try:
                clone = Spider()
                clone.init(self._ext_host)
                clone._fetch(path, force=True, foreground=False)
            except Exception:
                pass
            finally:
                with Spider._lock:
                    Spider._prefetching.discard(path)

        threading.Thread(target=worker, daemon=True).start()

    def _fetch(self, url, force=False, foreground=True):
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
        # 缓存：新鲜直返；分类/搜索过期先返旧页后台刷新（stale-while-revalidate）
        with Spider._lock:
            hit = Spider._shared_cache.get(path)
        if hit and not force:
            age = time.time() - hit[0]
            if age < self._CACHE_FRESH:
                return hit[1]
            if age < self._CACHE_STALE and path.startswith(('/category/', '/search/')):
                self._schedule_refresh(path)
                return hit[1]
        # 同路径并发合并：预取在跑时前台等它，不重复请求
        event = None
        for _ in range(2):
            with Spider._lock:
                existing = Spider._inflight.get(path)
                if existing is None:
                    event = threading.Event()
                    Spider._inflight[path] = event
                    break
            if force:
                break
            existing.wait(9)
            with Spider._lock:
                hit = Spider._shared_cache.get(path)
            if hit and time.time() - hit[0] < self._CACHE_FRESH:
                return hit[1]
        try:
            return self._fetch_inner(path, session, hit, foreground)
        finally:
            if event is not None:
                with Spider._lock:
                    if Spider._inflight.get(path) is event:
                        Spider._inflight.pop(path, None)
                event.set()

    def _fetch_inner(self, path, session, hit, foreground):
        diag = []
        start = time.time()
        hosts = self._ordered_hosts()
        with Spider._lock:
            cold = not Spider._good_host
        tried = set()
        pending_redirect = {}
        # 冷启动：前 3 个真实镜像并行竞速，避开逐个超时串行等待
        if cold:
            race_hosts = [h for h in hosts if h not in self._entry_hosts][:3]
            if len(race_hosts) >= 2:
                text, jumps = self._race(race_hosts, path, diag)
                tried.update(race_hosts)
                if text:
                    self._diag = diag
                    return text
                for src, target in jumps:
                    pending_redirect[target] = src
                    if target not in tried and target not in hosts:
                        hosts.insert(0, target)
        deadline = max(start + 8, time.time() + 4)
        queue = [h for h in hosts if h not in tried]
        entry_seen = set()
        while queue:
            host = queue.pop(0)
            if host in tried:
                continue
            tried.add(host)
            if deadline - time.time() < 0.5:
                diag.append('总时限已到，未试：' + ','.join(
                    self._short_host(h) for h in queue[:4]))
                break
            r = self._attempt(session, host, path, deadline)
            if r['kind'] == 'ok':
                self._record_ok(host, r['real'], path, r['text'], r['ms'],
                                source=pending_redirect.get(host, ''))
                self._diag = diag
                return r['text']
            diag.append('%s %s(%.1fs)' % (self._short_host(host),
                                          r.get('reason', '失败'), r['ms']))
            if r['kind'] == 'jump':
                target = r['target']
                # 入口常跳 www.*.cc 官方入口页（无分类页），
                # 抓其首页提取最新 .cc 内容镜像排队首
                if urlparse(target).netloc.startswith('www.'):
                    if target in entry_seen:
                        continue
                    entry_seen.add(target)
                    mirrors = self._entry_mirrors(session, target, deadline, diag)
                    for mirror in reversed(mirrors):
                        pending_redirect[mirror] = host
                        if mirror in tried:
                            continue
                        if mirror in queue:
                            queue.remove(mirror)
                        queue.insert(0, mirror)
                    if mirrors:
                        continue
                    self._record_fail(host, r['ms'])
                    continue
                pending_redirect[target] = host
                if target not in tried:
                    queue.insert(0, target)
                continue
            self._record_fail(host, r['ms'])
        self._diag = diag
        if foreground:
            with Spider._lock:
                Spider._last_diag = diag
                Spider._last_fail_at = time.time()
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
        # 后台预取前 10 个分类，用户点分类时直接命中缓存
        self._prefetch(['/category/%s/' % t for t, _ in self.classes[:10]])
        return {'class': [{'type_id': t, 'type_name': n} for t, n in self.classes],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        items = self._parse_list(self._fetch('/category/wpcz/'))
        if not items:
            return {'list': [self._diag_item()]}
        self._prefetch(['/category/%s/' % t for t, _ in self.classes[1:10]]
                       + ['/archives/%s/' % it['vod_id'] for it in items[:4]])
        return {'list': items[:40]}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        page = self._fetch('/category/%s/' % tid if pg == 1
                           else '/category/%s/%s/' % (tid, pg))
        items = self._parse_list(page)
        pages = [int(x) for x in re.findall(r'/category/%s/(\d+)/' % re.escape(str(tid)), page)]
        pagecount = max(pages) if pages else pg
        if not items:
            return {'list': [self._diag_item()], 'page': pg,
                    'pagecount': pg, 'limit': 1, 'total': 1}
        # 预取：下一页 + 前 4 条详情（点视频秒开）+ 后续 3 个分类
        todo = ['/archives/%s/' % it['vod_id'] for it in items[:4]]
        if pg < pagecount:
            todo.insert(0, '/category/%s/%s/' % (tid, pg + 1))
        if pg == 1:
            tids = [t for t, _ in self.classes]
            if tid in tids:
                i = tids.index(tid)
                todo += ['/category/%s/' % t for t in tids[i + 1:i + 4]]
        self._prefetch(todo)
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
        if vid == 'diag' or not re.search(r'\d', vid):
            return {'list': [self._diag_vod()]}
        m = re.search(r'(\d+)', vid)
        vid = m.group(1) if m else vid
        page = self._fetch('/archives/%s/' % vid)
        if not page:
            return {'list': [self._diag_vod()]}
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
        if not items:
            return {'list': [self._diag_item()], 'page': pg,
                    'pagecount': pg, 'limit': 1, 'total': 1}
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
                'header': self._play_header()}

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
