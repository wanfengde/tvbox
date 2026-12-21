# -*- coding: utf-8 -*-
# 黄色仓库2 v10 - 封面多路(2026-12-21): weserv单网关改proxyUrl链[weserv->wsrv.nl->原图],aliyun直连不变
# 黄色仓库2 v8 - OK影视+ 干净重写(2026-12-20)
# v7问题: 六层补丁(原站+羊壳垫片+v4+v5+v6+v7),v4锁内请求,每实例
# 新建Session,162分类无预取逐类握手+大页面,后面分类易超时。v8:
# http端点优先(实测0.4-0.9s)+https兜底(hscku1为地址落地页假镜像,已剔除),预取等空闲串行全分类,
# 分类剔除乱伦合集等5类(cate62-66),详情只取article-videos原字段。
# 封面v7三层补丁三重代理全挂;图床oshao octet-stream大图,改weserv w=400。
# 最优一次做全: 锁只护缓存不护网络(用户请求永不排队),类级共享Session
# 连接复用,预取等用户空闲2秒才发/串行/连败3停,快镜像优先(实测排序),
# 单域名(1.0,2.5)紧预算总封顶6秒最多3域名,坏域名熔断60秒,
# 长缓存30分钟+失败回退旧缓存,homeContent零秒只出分类,
# 封面proxyUrl带siteKey或直连/weserv镜像,播放parse:0不探活。
import html
import json
import re
import sys
import threading
import time
from urllib.parse import quote, urlparse

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    _CACHE = {}
    _GOOD = ''
    _BAD = {}
    _SESSION = None
    _LOCK = threading.Lock()
    _PREFETCHED = False
    _LAST_USER = 0.0
    _RESOLVED = ''

    HOSTS = ('http://hscku2.com', 'https://hsckf.cc', 'https://hscki.cc', 'https://hsckt.cc', 'https://hscku8.cc', 'https://hsck9.wiki')  # 同库真镜像20/20校验
    CLASSES = [
        ('cate4', '桃花朵朵开'), ('cate5', '人间水蜜桃'), ('cate6', '蜜桃心选周榜'),
        ('cate7', '蜜桃成熟时'), ('cate8', '桃之夭夭第三期'), ('cate9', '新年特辑 (ps:祝大家马年大吉）'),
        ('cate10', '女神精选'), ('cate11', '日本AV（中文字幕）'), ('cate12', '蜜液低语'),
        ('cate13', '桃色微醺夜'), ('cate14', '三级剧情（港韩经典）'), ('cate15', '探花精选'),
        ('cate17', '网黄合集'), ('cate18', '饼干姐姐'), ('cate19', '台北娜娜'),
        ('cate20', '桥本香菜'), ('cate21', '玩偶姐姐'), ('cate22', '黑猫露娜酱（小水水闺蜜）'),
        ('cate23', 'kittykum'), ('cate24', 'kitty'), ('cate25', '樱空桃桃'),
        ('cate26', 'ONLY FANS'), ('cate27', 'Naomiii'), ('cate28', '行简（抖音御姐）'),
        ('cate29', '小水水'), ('cate30', '苏畅'), ('cate31', '阿朱'),
        ('cate32', '御梦子'), ('cate33', 'hongkong doll'), ('cate34', '柚子猫'),
        ('cate35', 'cola酱'), ('cate36', '辛尤里'), ('cate37', '兔子米菲'),
        ('cate38', '米胡桃'), ('cate39', '狐不妖'), ('cate40', '鸡教练'),
        ('cate41', 'NicoLove'), ('cate42', '下面有根棒棒糖'), ('cate44', '金主调教（精盆之物）'),
        ('cate46', '骚浪反差婊'), ('cate47', 'SM调教'), ('cate48', '熟女少妇'),
        ('cate49', '绿帽/偷情'), ('cate50', '足交'), ('cate51', '肛交'),
        ('cate52', '百合女同'), ('cate54', '孕妇'), ('cate55', '自慰潮吹'),
        ('cate56', '车震/野战'), ('cate57', '黑料吃瓜'), ('cate58', '口爆吞精'),
        ('cate59', 'TS人妖'), ('cate60', '男上加男'), ('cate67', '乱交群P'),
        ('cate70', '制服诱惑'), ('cate71', '女神尤物'), ('cate73', '白虎MM'),
        ('cate77', '主播研究所（播你所愿）'), ('cate78', 'ASMR精选'), ('cate79', 'Yoonying'),
        ('cate80', '椰椰拿铁'), ('cate81', '璐璐哄睡屋'), ('cate82', 'yuuu'),
        ('cate83', 'ポメ子-波美子'), ('cate84', '高画質'), ('cate85', '阿郁的小黑猫'),
        ('cate87', '小编精选'), ('cate88', 'FC2 无码'), ('cate89', '韩国影片'),
        ('cate90', '伦理'), ('cate91', '素人'), ('cate92', '无码影片'),
        ('cate93', '中文字幕'), ('cate95', '巨乳'), ('cate96', '人妻少妇'),
        ('cate97', 'AV解说'), ('cate98', 'VR'), ('cate99', '无套内射'),
        ('cate100', '重口调教'), ('cate101', '波多野結衣'), ('cate102', '三上优雅'),
        ('cate103', '深田咏美'), ('cate104', '松本一香'), ('cate105', '河北彩花'),
        ('cate106', '瀬戸环奈'), ('cate107', '森泽佳奈'), ('cate108', '枫可怜 (田中柠檬)'),
        ('cate110', '传媒合集'), ('cate111', '蜜桃传媒'), ('cate112', '麻豆传媒'),
        ('cate113', '台湾swag'), ('cate114', '大象传媒'), ('cate115', '糖心传媒'),
        ('cate116', '91制片厂'), ('cate117', '乌托邦'), ('cate118', '爱神传媒'),
        ('cate119', '性世界传媒'), ('cate120', '精东传媒'), ('cate121', '果冻传媒'),
        ('cate122', '星空无限传媒'), ('cate123', '香蕉视频'), ('cate124', '爱豆传媒'),
        ('cate125', '天美传媒'), ('cate127', '里番'), ('cate128', '动态日漫'),
        ('cate129', '泡面番'), ('cate130', '国产同人'), ('cate131', '元神启动'),
        ('cate132', '斗破苍穹'), ('cate133', '斗罗大陆'), ('cate134', '完美世界'),
        ('cate135', '超清3D动漫'), ('cate136', 'Cosplay'), ('cate137', '其他'),
        ('cate139', '欧美精选'), ('cate140', '啄木鸟'), ('cate141', '黑人巨屌'),
        ('cate142', '洋马品鉴'), ('cate144', '调教'), ('cate145', '戶外'),
        ('cate146', '菲律宾'), ('cate147', '泰國'), ('cate148', '印度'),
        ('cate149', '肛交'), ('cate150', '群交'), ('cate151', '老北鼻'),
        ('cate152', '杂交'), ('cate153', '69式'), ('cate154', '综合'),
        ('cate157', 'SM教學頻道'), ('cate158', '中指通一下'), ('cate159', '小哥哥艾理'),
        ('cate160', 'Dr.She許藍方'), ('cate161', '1G.老濕'), ('cate162', '系统认知方法论'),
        ('cate163', '挖掘你的聊天天赋'), ('cate164', '约会黄金法则'), ('cate165', '男生恋商提升课'),
        ('cate166', '男女徵信社'), ('cate167', '薇傲的性趣'), ('cate168', '一三蜜桃說 Dr.Yishan'),
        ('cate169', 'Carrie雨千'), ('cate170', '全部'), ('cate172', '糖芯女郎'),
        ('cate173', 'JVID精选'), ('cate174', '抖阴风'), ('cate175', '嫩穴动漫'),
        ('cate176', '蜜桃甄选'), ('cate178', '熟女淫妻'), ('cate179', '独家黑料'),
        ('cate180', '网红直播'), ('cate181', '探花专家'), ('cate182', '特殊性癖'),
        ('cate184', '国产重口'), ('cate186', '高潮秘籍'), ('cate187', '欧版千人斩'),
        ('cate188', '歐美群交Party'),
    ]
    BLOCK = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生', '偷拍', '监控', '换脸', '强奸', '迷奸', '乱伦', 'AI去衣', '去衣', '私拍流出', '私密视频流出', '视频泄密')
    DIRECT_PIC = ('aliyun.cctv05.com',)
    WESERV_PIC = ()
    WESERV_ALL = True
    ANCHORS = ('href="/video/',)
    ENTRIES = ()
    KEY = 'huang28'

    def getName(self):
        return '黄色仓库2'

    def init(self, extend=''):
        self.hosts = list(self.HOSTS)
        cls = type(self)
        if cls._RESOLVED and cls._RESOLVED not in self.hosts:
            self.hosts.insert(0, cls._RESOLVED)
        self.host = self.hosts[0]
        self.UA = ('Mozilla/5.0 (Linux; Android 13; SM-S918B) '
                   'AppleWebKit/537.36 (KHTML, like Gecko) '
                   'Chrome/120.0.6099.230 Mobile Safari/537.36')
        self.headers = {'User-Agent': self.UA,
                        'Accept': 'text/html,application/json,*/*;q=0.8',
                        'Accept-Language': 'zh-CN,zh;q=0.9'}
        self.REFERER = self.host + '/'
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
            with cls._LOCK:
                if cls._SESSION is None:
                    cls._SESSION = requests.Session()
            self.session = cls._SESSION
        except Exception:
            self.session = None
        # 壳缓存里上次胜出域名排前(跨模块重载兜底)
        try:
            saved = self.getCache(self.KEY + ':host')
            if isinstance(saved, str) and saved.startswith('http'):
                saved = saved.rstrip('/')
                if saved not in self.hosts:
                    self.hosts.insert(0, saved)
                else:
                    self.hosts.remove(saved)
                    self.hosts.insert(0, saved)
                self.host = saved
                self.REFERER = saved + '/'
        except Exception:
            pass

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

    @staticmethod
    def _cache_key(kind, path, params):
        return kind + '|' + path + '|' + json.dumps(params or {}, sort_keys=True)

    def _order_hosts(self):
        cls = type(self)
        hosts = list(self.hosts)
        if cls._RESOLVED and cls._RESOLVED not in hosts:
            hosts.insert(0, cls._RESOLVED)
        good = cls._GOOD
        if good in hosts:
            hosts.remove(good)
            hosts.insert(0, good)
        now = time.time()
        hosts.sort(key=lambda h: 1 if cls._BAD.get(h, 0) > now else 0)
        return hosts

    def _mark_bad(self, host):
        cls = type(self)
        # 单域名站不熔断唯一域名,靠紧预算快速失败+旧缓存
        if len(self.hosts) <= 1:
            return
        with cls._LOCK:
            cls._BAD[host] = time.time() + 60
            if cls._GOOD == host:
                cls._GOOD = ''

    def _fetch(self, kind, path, params=None, user=True):
        """kind='api' 返回dict; kind='html' 返回str; 失败返回None/{}。
        锁只护缓存读写,网络请求全在锁外。"""
        cls = type(self)
        if user:
            cls._LAST_USER = time.time()
        if self.session is None:
            return {} if kind == 'api' else ''
        key = self._cache_key(kind, path, params)
        with cls._LOCK:
            hit = cls._CACHE.get(key)
        if hit and time.time() - hit[0] < 1800:
            return hit[1]
        deadline = time.time() + (6 if user else 3.5)
        read_cap = 2.5 if user else 1.5
        hosts = self._order_hosts()
        tried = []
        for host in hosts[:3]:
            remain = deadline - time.time()
            if remain < 1.0:
                break
            tried.append(host)
            try:
                r = self.session.get(
                    host + path, params=params,
                    headers=dict(self.headers, Referer=host + '/'),
                    timeout=(1.0, max(0.8, min(read_cap, remain - 0.4))),
                    verify=False)
                data = self._validate(kind, r)
                if data is not None:
                    with cls._LOCK:
                        cls._GOOD = host
                        cls._BAD.pop(host, None)
                        cls._CACHE[key] = (time.time(), data)
                    self.host = host
                    self.REFERER = host + '/'
                    if user:
                        try:
                            self.setCache(self.KEY + ':host', host)
                        except Exception:
                            pass
                        if kind == 'api':
                            self._shell_set(self.KEY + ':' + key, data)
                    return data
                self._mark_bad(host)
            except Exception:
                self._mark_bad(host)
                continue
        # 已知域名全败: 入口域名现解析轮换域名(黄色仓库3),预算内试一次
        if self.ENTRIES and deadline - time.time() > 1.8:
            new_host = self._resolve_entry(deadline)
            if new_host and new_host not in tried:
                try:
                    r = self.session.get(
                        new_host + path, params=params,
                        headers=dict(self.headers, Referer=new_host + '/'),
                        timeout=(1.0, max(0.8, deadline - time.time() - 0.4)),
                        verify=False)
                    data = self._validate(kind, r)
                    if data is not None:
                        with cls._LOCK:
                            cls._GOOD = new_host
                            cls._CACHE[key] = (time.time(), data)
                        self.host = new_host
                        self.REFERER = new_host + '/'
                        try:
                            self.setCache(self.KEY + ':host', new_host)
                        except Exception:
                            pass
                        return data
                except Exception:
                    pass
        elif self.ENTRIES:
            self._resolve_entry_async()
        if hit:
            return hit[1]
        if kind == 'api':
            shell = self._shell_get(self.KEY + ':' + key)
            if isinstance(shell, dict) and shell.get('list'):
                return shell
            return {}
        return ''

    def _validate(self, kind, r):
        if r is None or r.status_code != 200:
            return None
        text = r.text or ''
        if kind == 'api':
            if text.strip().startswith('err'):
                # 站方禁用该接口(如奥斯卡搜索): 有效空结果,不熔断域名
                return {'code': 1, 'list': [], 'total': 0, 'pagecount': 1}
            try:
                data = json.loads(text)
            except Exception:
                return None
            if isinstance(data, dict) and isinstance(data.get('list'), list) \
                    and str(data.get('code')) in ('1', 'None'):
                return data
            return None
        if len(text) < 500:
            return None
        low = text[:4000].lower()
        for w in ('checkpoint', 'just a moment', 'cf-challenge',
                  'verify you are human', '系统安全验证', '滑动验证'):
            if w in low:
                return None
        if self.ANCHORS and not any(a in text for a in self.ANCHORS):
            return None
        return text

    def _resolve_entry(self, deadline=None):
        cls = type(self)
        for entry in self.ENTRIES:
            remain = (deadline - time.time()) if deadline else 3
            if remain < 1.2:
                break
            try:
                r = self.session.get(
                    entry + '/', headers=self.headers,
                    timeout=(1.0, max(0.8, min(2.0, remain - 0.8))),
                    verify=False, allow_redirects=False)
                loc = r.headers.get('Location', '') or ''
                p = urlparse(loc)
                if p.scheme and p.netloc and all(
                        urlparse(e).netloc not in p.netloc for e in self.ENTRIES):
                    host = '%s://%s' % (p.scheme, p.netloc)
                    with cls._LOCK:
                        cls._RESOLVED = host
                    return host
            except Exception:
                continue
        return ''

    def _resolve_entry_async(self):
        cls = type(self)
        with cls._LOCK:
            if getattr(cls, '_RESOLVING', False):
                return
            cls._RESOLVING = True

        def run():
            try:
                self._resolve_entry(time.time() + 4)
            finally:
                with cls._LOCK:
                    cls._RESOLVING = False
        try:
            threading.Thread(target=run, daemon=True).start()
        except Exception:
            with cls._LOCK:
                cls._RESOLVING = False

    def _api(self, params, user=True):
        return self._fetch('api', '/api.php/provide/vod/', params, user=user)

    def _page(self, path, user=True):
        return self._fetch('html', path, None, user=user)

    def _blocked(self, title):
        low = (title or '').lower()
        return any(w in low for w in self.BLOCK)

    def _pic(self, pic):
        pic = html.unescape((pic or '').strip())
        if pic.startswith('//'):
            pic = 'https:' + pic
        if not pic.startswith('http'):
            return pic
        host = urlparse(pic).netloc
        if any(h in host for h in self.DIRECT_PIC):
            return pic
        # 非aliyun图床走proxyUrl候选链(weserv->wsrv.nl->原图),
        # 不再单押weserv网关直连(2026-12-21封面审计)
        try:
            return self.proxyUrl({'type': 'img', 'url': pic})
        except Exception:
            return pic

    @staticmethod
    def _pg(pg):
        try:
            return max(1, int(pg))
        except Exception:
            return 1

    def homeContent(self, filter=False):
        self._start_prefetch()
        return {'class': [{'type_id': c, 'type_name': n}
                           for c, n in self.CLASSES],
                'filters': {}, 'list': []}

    def _prefetch_jobs(self):
        return []

    def _start_prefetch(self):
        cls = type(self)
        with cls._LOCK:
            if cls._PREFETCHED or self.session is None:
                return
            cls._PREFETCHED = True
        jobs = self._prefetch_jobs()
        if not jobs:
            return

        def run():
            fails = 0
            for kind, path, params in jobs:
                if fails >= 3:
                    break
                key = self._cache_key(kind, path, params)
                with cls._LOCK:
                    hit = cls._CACHE.get(key)
                if hit and time.time() - hit[0] < 1800:
                    continue
                while time.time() - cls._LAST_USER < 2.0:
                    time.sleep(0.2)
                data = self._fetch(kind, path, params, user=False)
                fails = fails + 1 if not data else 0
                time.sleep(0.15)
        try:
            threading.Thread(target=run, daemon=True).start()
        except Exception:
            pass

    def playerContent(self, flag, id, vipFlags=None):
        url = re.sub(r'[\s\x00-\x1f]+', '', str(id or ''))
        url = url.replace('\\r', '').replace('\\n', '').replace('\\/', '/')
        return {'parse': 0, 'playUrl': '', 'url': url,
                'header': json.dumps({'User-Agent': self.UA,
                                      'Referer': self.host + '/'})}

    def _pic_candidates(self, url):
        # 封面多路: weserv网关->wsrv.nl别名网关->原图直连,单网关被墙不全灭
        out = []
        p = urlparse(url)
        src = ('ssl:' if p.scheme == 'https' else '') + p.netloc + p.path
        for domain in ('images.weserv.nl', 'wsrv.nl'):
            out.append('https://%s/?url=%s&w=400&output=jpg'
                       % (domain, quote(src, safe='')))
        out.append(url)
        return out

    def proxy(self, param):
        try:
            if isinstance(param, str):
                param = json.loads(param)
            param = param or {}
            url = param.get('url', '')
            if param.get('type') != 'img' or not url:
                return [404, 'text/plain', '', {}]
            import requests
            getter = self.session.get if self.session else requests.get
            for cand in self._pic_candidates(url):
                try:
                    r = getter(cand, headers={'User-Agent': self.UA,
                                        'Referer': self.REFERER,
                                        'Accept': 'image/jpeg,image/png,image/*'},
                               timeout=(1.2, 3.0), verify=False)
                except Exception:
                    continue
                c = r.content or b''
                if c[:3] == b'\xff\xd8\xff':
                    return [200, 'image/jpeg', c, {}]
                if c[:8] == b'\x89PNG\r\n\x1a\n':
                    return [200, 'image/png', c, {}]
                if c[:4] == b'GIF8':
                    return [200, 'image/gif', c, {}]
                if c[:4] == b'RIFF' and c[8:12] == b'WEBP':
                    return [200, 'image/webp', c, {}]
            return [404, 'text/plain', '', {}]
        except Exception:
            return [404, 'text/plain', '', {}]

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',
                              urlparse(str(url)).path, re.I))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    # ---- 黄色仓库2 HTML 站 ----
    def _parse_list(self, page):
        items, seen = [], set()
        pattern = re.compile(
            r'href="/video/(\d+)/" title="([^"]*)"[\s\S]*?data-original="([^"]+)"')
        for m in pattern.finditer(page or ''):
            vid = m.group(1)
            title = html.unescape(m.group(2)).strip()
            if vid in seen or not title or self._blocked(title):
                continue
            seen.add(vid)
            pic = html.unescape(m.group(3))
            mm = re.match(r'^(https?://[^/?#]+)([^?#]*)(.*)$', pic, re.S)
            if mm:
                pic = mm.group(1) + re.sub(r'/+', '/', mm.group(2)) + mm.group(3)
            items.append({'vod_id': vid, 'vod_name': title[:100],
                          'vod_pic': self._pic(pic), 'vod_remarks': ''})
            if len(items) >= 24:
                break
        return items

    def _prefetch_jobs(self):
        return [('html', '/category/%s/1' % tid, None)
                for tid, _ in self.CLASSES]

    def homeVideoContent(self):
        items = self._parse_list(self._page('/category/cate170/1'))
        self._start_prefetch()
        return {'list': items}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = self._pg(pg)
        tid = str(tid or '')
        mp = {n: c for c, n in self.CLASSES}
        tid = mp.get(tid, tid)
        items = self._parse_list(self._page('/category/%s/%s' % (tid, pg)))
        return {'list': items, 'page': pg,
                'pagecount': pg + 1 if len(items) >= 10 else pg,
                'limit': 24, 'total': (pg + 1) * (len(items) or 24)}

    def detailContent(self, ids):
        raw = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        m = re.search(r'(\d+)', raw)
        vid = m.group(1) if m else raw
        page = self._page('/video/%s/' % vid)
        if not page:
            return {'list': []}
        tm = re.search(r'<title>([^<]+)</title>', page)
        title = html.unescape(tm.group(1)).strip() if tm else ''
        title = re.sub(r'\s*-\s*黄色仓库\s*$', '', title)
        if self._blocked(title):
            return {'list': []}
        pm = re.search(r'property="og:image" content="([^"]+)"', page)
        # 只取article-videos原视频字段,不全页扫m3u8
        play = ''
        mm = re.search(r'id="article-videos"[\s\S]*?data-url="([^"]+)"[^>]*'
                       r'data-cdnlin[ek]="([^"]+)"', page)
        if mm:
            u = html.unescape(mm.group(1))
            play = u if u.startswith('http') else mm.group(2).rstrip('/') + u
        return {'list': [{
            'vod_id': vid, 'vod_name': title[:100],
            'vod_pic': self._pic(pm.group(1)) if pm else '',
            'type_name': '黄色仓库2', 'vod_content': '',
            'vod_play_from': '黄色仓库2',
            'vod_play_url': ('正片$' + play) if play else ''}]}

    def searchContent(self, key, quick=False, pg=1):
        pg = self._pg(pg)
        if self._blocked(str(key)):
            return {'page': pg, 'pagecount': pg, 'limit': 0,
                    'total': 0, 'list': []}
        items = self._parse_list(
            self._page('/search/%s/%s' % (quote(str(key)), pg)))
        return {'list': items, 'page': pg, 'pagecount': pg,
                'limit': 24, 'total': len(items)}
