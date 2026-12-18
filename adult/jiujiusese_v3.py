# -*- coding: utf-8 -*-
# 久久瑟瑟 - OK影视/TVBox Python 爬虫源
# 站点为 MacCMS 结构，采集 API 已关闭，走 HTML 解析：
#   分类 /vodtype/{tid}/  分页 /vodtype/{tid}-{pg}/
#   详情 /voddetail/{id}/  播放 /vodplay/{id}-{sid}-{nid}/（player_aaaa 里取 m3u8）
#   搜索 /vodsearch/{wd}----------{pg}---/
# 换域名时不用改代码：在配置的 ext 里填新域名即可，如 "ext": "https://新域名"
import base64
import html
import json
import re
import sys
import time
from urllib.parse import quote, unquote, urljoin, urlparse

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    _PAGE_CACHE = {}
    def getName(self):
        return '久久瑟瑟'

    def init(self, extend=''):
        self.hosts = ['https://iegeewiet-4mag.hscwang26y2m.xyz', 'https://www.hscwang26y2m.xyz', 'https://888hscwang10v.mom']
        self.host = self.hosts[0]
        self._good_host = ''
        # ext 可传新域名，或 {"host": "https://新域名"} 的 JSON
        try:
            ext = (extend or '').strip()
            if ext.startswith('{'):
                ext = json.loads(ext).get('host', '')
            if ext.startswith('http'):
                self.host = ext.rstrip('/')
                self.hosts = [self.host] + [h for h in self.hosts if h != self.host]
        except Exception:
            pass
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36',
            'Referer': self.host + '/',
        }
        try:
            import requests
            self.session = requests.Session()
            self.session.headers.update(self.headers)
        except Exception:
            self.session = None
        # 不收录的分类：涉及未成年暗示 / 偷拍 / 换脸 / 泄露类
        self.block_type_ids = {'57', '58', '72', '73', '517'}
        self.block_words = ('萝莉', '幼女', '未成年', '偷拍', '换脸', '童颜')
        self.fallback_classes = [
            ('63', 'AI短剧'), ('45', '视频一区'), ('49', '国产精品'),
            ('50', '日本无码'), ('52', '中文字幕'), ('53', '欧美极品'),
            ('54', '动漫精品'), ('51', '精品日韩'), ('46', '视频二区'),
            ('64', '网红主播'), ('62', '三级伦理'), ('59', '女优明星'),
            ('47', '视频三区'), ('66', '国产自拍'), ('68', '剧情解说'),
            ('69', '制服诱惑'), ('202', '麻豆传媒'), ('205', '天美传媒'),
            ('206', '果冻传媒'), ('208', '蜜桃传媒'), ('223', '星空传媒'),
        ]

    # ---------- 基础 ----------
    def isVideoFormat(self, url):
        return bool(re.search(r'\.(m3u8|mp4)(\?|$)', url or ''))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass


    def _get_session(self):
        session = getattr(self, 'session', None)
        if session is None:
            try:
                import requests
                session = requests.Session()
                session.headers.update(self.headers)
            except Exception:
                session = None
            self.session = session
        return session

    def _is_media(self, url):
        from urllib.parse import urlparse
        url = str(url or '')
        return urlparse(url).scheme in ('http', 'https') and bool(
            re.search(r'\.(?:m3u8|mp4)(?:$|[?#])', urlparse(url).path, re.I))

    def _probe_media(self, url):
        # 真直链门禁：m3u8 必须返回 #EXTM3U，mp4 必须为视频响应/ ftyp
        if not self._is_media(url):
            return ''
        session = self._get_session()
        if session is None:
            return ''
        try:
            from urllib.parse import urlparse
            rsp = session.get(
                url, headers=dict(self.headers, Range='bytes=0-4095'),
                timeout=(2, 5), verify=False, stream=True,
                proxies=session.proxies or None)
            data = next(rsp.iter_content(4096), b'')
            ctype = rsp.headers.get('Content-Type', '').lower()
            final = rsp.url
            rsp.close()
            if not rsp.ok:
                return ''
            if re.search(r'\.m3u8(?:$|[?#])', urlparse(final).path, re.I):
                return final if b'#EXTM3U' in data else ''
            return final if ('video/' in ctype or b'ftyp' in data[4:12]) else ''
        except Exception:
            return ''

    def _play_result(self, url):
        # 直链 parse:0 直给不探活：探活慢且失败改 parse:1 交壳嗅探必挂
        url = re.sub(r'[\s\x00-\x1f]+', '', str(url or '')).replace('\\r', '').replace('\\n', '').replace('\\/', '/')
        return {'parse': 0, 'playUrl': '', 'url': url,
                'header': json.dumps(self.headers)}

    def _fetch(self, url):
        # 国内可达版: 多域名顺序尝试(锁定胜出在前)、单域名短超时、总时长封顶、锚点校验防落地页
        if str(url).startswith('http'):
            _p = urlparse(url); path = _p.path or '/'
            if _p.query: path += '?' + _p.query
        else:
            path = '/' + str(url).lstrip('/')
        cached = type(self)._PAGE_CACHE.get(path)
        if cached and time.time() - cached[0] < 300:
            return cached[1]
        hosts = list(getattr(self, 'hosts', None) or [self.host])
        good = getattr(type(self), '_GOOD_HOST', '') or getattr(self, '_good_host', '')
        if good in hosts:
            hosts.remove(good); hosts.insert(0, good)
        deadline = time.time() + 12
        for host in hosts:
            if time.time() > deadline:
                break
            try:
                session = self._get_session() if hasattr(self, '_get_session') else self.session
                if session is None:
                    break
                headers = dict(self.headers, Referer=host + '/')
                if 'Origin' in headers: headers['Origin'] = host
                
                rsp = session.get(host + path, headers=headers, timeout=(2, 4),
                                  verify=False, proxies=session.proxies or None)
                rsp.encoding = 'utf-8'
                text = rsp.text or ''
                if rsp.status_code == 200 and len(text) > 500 and ('/vodtype/' in text or '/voddetail/' in text):
                    self._good_host = host; type(self)._GOOD_HOST = host; self.host = host
                    self.headers['Referer'] = host + '/'
                    if 'Origin' in self.headers: self.headers['Origin'] = host
                    type(self)._PAGE_CACHE[path] = (time.time(), text)
                    return text
            except Exception:
                continue
        return ''

    @staticmethod
    def _clean(text):
        text = re.sub(r'<[^>]+>', '', text or '')
        return html.unescape(text).strip()

    def _blocked(self, name):
        return any(w in (name or '') for w in self.block_words)

    # 封面图床响应头为 octet-stream，壳可能不显示，走 localProxy 转发改头
    def _proxy_pic(self, pic):
        # 图床响应头不规范（octet-stream/attachment 等）壳不显示，走 localProxy 转发改头；
        # 路径里任意域名后的双斜杠压成单斜杠（不动 https:// 和查询串）
        pic = (pic or '').strip()
        m = re.match(r'^(https?://[^/?#]+)([^?#]*)(.*)$', pic, re.S)
        if m:
            pic = m.group(1) + re.sub(r'/+', '/', m.group(2)) + m.group(3)
        if not pic.startswith('http'):
            return pic
        try:
            proxy = self.getProxyUrl()
        except Exception:
            proxy = ''
        if proxy:
            return proxy + '&type=img&url=' + quote(pic, safe='')
        return pic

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
        return 'image/jpeg'

    def _parse_list(self, page_html):
        """解析列表页的缩略图条目：vod_id / 标题 / 封面"""
        items, seen = [], set()
        pattern = re.compile(
            r'<a[^>]+class="thumbnail"[^>]+href="/voddetail/(\d+)/"[^>]*'
            r'(?:title="([^"]*)")?[^>]*>(.*?)</a>', re.S)
        for m in pattern.finditer(page_html):
            vid, title, inner = m.group(1), self._clean(m.group(2) or ''), m.group(3)
            if vid in seen:
                continue
            if not title:
                alt = re.search(r'alt="([^"]*)"', inner)
                title = self._clean(alt.group(1)) if alt else ''
            if not title or self._blocked(title):
                continue
            pic = ''
            pm = re.search(r'(?:data-original|src)="(https?://[^"]+)"', inner)
            if pm:
                pic = html.unescape(pm.group(1))
            seen.add(vid)
            items.append({
                'vod_id': vid,
                'vod_name': title,
                'vod_pic': self._proxy_pic(pic),
                'vod_remarks': '',
            })
        return items

    # ---------- 首页 ----------
    def homeContent(self, filter):
        # 0秒分类: 内置分类直接出,不联网抓导航(原抓取版分类与内置一致)
        return {'class': [{'type_id': t, 'type_name': n} for t, n in self.fallback_classes],
                'filters': {}}

    def homeVideoContent(self):
        items = self._parse_list(self._fetch('/jlhs/'))
        if not items:
            items = self._parse_list(self._fetch('/vodtype/63/'))
        return {'list': items[:40]}

    # ---------- 分类 ----------
    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        url = '/vodtype/%s/' % tid if pg <= 1 else '/vodtype/%s-%s/' % (tid, pg)
        page = self._fetch(url)
        items = self._parse_list(page)
        pages = [int(x) for x in re.findall(r'/vodtype/%s-(\d+)/' % tid, page)]
        pagecount = max(pages) if pages else pg
        return {
            'list': items,
            'page': pg,
            'pagecount': pagecount,
            'limit': len(items) or 20,
            'total': pagecount * (len(items) or 20),
        }

    # ---------- 详情 ----------
    def detailContent(self, ids):
        vid = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        m = re.search(r'(\d+)', vid)
        vid = m.group(1) if m else vid
        page = self._fetch('/voddetail/%s/' % vid)
        if not page:
            return {'list': []}

        title = ''
        tm = re.search(r'<title>(.*?)</title>', page, re.S)
        if tm:
            title = self._clean(tm.group(1)).split('_')[0]
        pic = ''
        pm = re.search(r'property="og:image"\s+content="([^"]+)"', page)
        if pm:
            pic = html.unescape(pm.group(1))
        text = self._clean(re.sub(r'\s+', ' ', page))
        type_name = ''
        km = re.search(r'类型[:：]\s*([^\s]+)', text)
        if km:
            type_name = km.group(1)
        remarks = ''
        rm = re.search(r'(更新至\d+集|全\d+集|已完结)', text)
        if rm:
            remarks = rm.group(1)
        year = ''
        ym = re.search(r'更新时间[:：]\s*(\d{4})', text)
        if ym:
            year = ym.group(1)
        desc = ''
        dm = re.search(r'property="og:description"\s+content="([^"]*)"', page)
        if dm:
            desc = self._clean(dm.group(1))

        # 播放集数：按线路 sid 分组，去重
        groups = {}
        for em in re.finditer(
                r'href="(/vodplay/%s-(\d+)-(\d+)/)"[^>]*>(.*?)</a>' % vid,
                page, re.S):
            path, sid, nid = em.group(1), em.group(2), int(em.group(3))
            name = self._clean(em.group(4)) or ('第%d集' % nid)
            groups.setdefault(sid, {})[nid] = '%s$%s' % (name, path)
        play_from, play_url = [], []
        for sid in sorted(groups, key=lambda s: int(s)):
            eps = [groups[sid][n] for n in sorted(groups[sid])]
            if eps:
                play_from.append('线路%s' % sid)
                play_url.append('#'.join(eps))

        vod = {
            'vod_id': vid,
            'vod_name': title,
            'vod_pic': self._proxy_pic(pic),
            'type_name': type_name,
            'vod_year': year,
            'vod_remarks': remarks,
            'vod_content': desc,
            'vod_play_from': '$$$'.join(play_from),
            'vod_play_url': '$$$'.join(play_url),
        }
        return {'list': [vod]}

    # ---------- 搜索 ----------
    def searchContent(self, key, quick, pg='1'):
        pg = int(pg or 1)
        url = '/vodsearch/%s----------%s---/' % (quote(key), pg)
        items = self._parse_list(self._fetch(url))
        return {
            'list': items,
            'page': pg,
            'pagecount': pg + 1 if len(items) >= 12 else pg,
            'limit': len(items) or 12,
            'total': len(items),
        }

    # ---------- 播放 ----------
    def playerContent(self, flag, id, vipFlags):
        play_id = str(id)
        if self._is_media(play_id):
            return self._play_result(play_id)
        page = self._fetch(play_id)
        url = ''
        m = re.search(r'player_aaaa\s*=\s*(\{.*?\})\s*</script>', page, re.S)
        if not m:
            m = re.search(r'player_aaaa\s*=\s*(\{[^<]+\})', page)
        if m:
            try:
                data = json.loads(m.group(1))
                url = data.get('url', '') or ''
                encrypt = str(data.get('encrypt', '0'))
                if encrypt == '1':
                    url = unquote(url)
                elif encrypt == '2':
                    url = unquote(base64.b64decode(url).decode('utf-8', 'ignore'))
            except Exception:
                url = ''
        if not url:  # 兜底：直接在页面里找 m3u8
            mm = re.search(r'https?:\\/\\/[^"\' ]+?\.m3u8[^"\' ]*', page)
            if mm:
                url = mm.group(0).replace('\\/', '/')
        if url:
            return self._play_result(url)
        # 解析不到直链时交给壳嗅探播放页
        return {'parse': 1, 'playUrl': '',
                'url': urljoin(self.host + '/', play_id.lstrip('/')),
                'header': json.dumps(self.headers)}

    def localProxy(self, param):
        try:
            if (param or {}).get('type') != 'img':
                return [404, 'text/plain', '', {}]
            url = (param or {}).get('url', '')
            if not url.startswith('http'):
                return [404, 'text/plain', '', {}]
            session = self._get_session()
            if session is None:
                return [404, 'text/plain', '', {}]
            headers = {'User-Agent': self.headers.get('User-Agent', ''),
                       'Referer': self.host + '/',
                       'Accept': 'image/avif,image/webp,image/*,*/*;q=0.8'}
            rsp = session.get(url, headers=headers, timeout=(2, 5),
                              verify=False, proxies=session.proxies or None)
            content = rsp.content or b''
            if not rsp.ok or not content:
                return [404, 'text/plain', '', {}]
            return [200, self._img_ctype(content), content, {}]
        except Exception:
            return [404, 'text/plain', '', {}]

# -*- coding: utf-8 -*-
# 羊壳运行时兼容垫片：规范六接口签名/返回/入参容忍，内容逻辑不动
try:
    _YK_ORIG = {}
    for _n in ('init','homeContent','homeVideoContent','categoryContent','detailContent','searchContent','playerContent'):
        if hasattr(Spider, _n):
            _YK_ORIG[_n] = getattr(Spider, _n)
    def _yk_pg(pg):
        try: return max(1, int(pg))
        except Exception: return 1
    def _yk_items(v):
        out=[]
        if isinstance(v, list):
            for it in v:
                if isinstance(it, dict):
                    it=dict(it)
                    for k in ('vod_id','vod_name','vod_pic','vod_remarks'):
                        if k in it and it[k] is not None: it[k]=str(it[k])
                    out.append(it)
        return out
    def _yk_call(fn, *argsets):
        last=None
        for a in argsets:
            try: return fn(*a)
            except TypeError as e: last=e; continue
        if last: raise last
    def _yk_init(self, extend=''):
        if isinstance(extend, dict):
            try: extend=json.dumps(extend, ensure_ascii=False)
            except Exception: extend=''
        if extend is None: extend=''
        fn=_YK_ORIG.get('init')
        if fn:
            try: return _yk_call(lambda *a: fn(self,*a), (extend,), ())
            except Exception: pass
    def _yk_home_video(self):
        fn=_YK_ORIG.get('homeVideoContent')
        if fn:
            try:
                r=_yk_call(lambda *a: fn(self,*a), (), (False,))
                if isinstance(r, dict) and r.get('list'): return {'list':_yk_items(r['list'])}
            except Exception: pass
        # 兜底：首分类
        try:
            h=_yk_home(self, False); cls=h.get('class') or []
            if h.get('list'): return {'list':h['list']}
            if cls:
                c=_yk_category(self, cls[0]['type_id'], 1, False, {})
                return {'list':c.get('list') or []}
        except Exception: pass
        return {'list': []}
    def _yk_home(self, filter=False):
        fn=_YK_ORIG.get('homeContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a), (filter,), (False,), ())
            except Exception: r=None
        if not isinstance(r, dict): r={}
        cls=[]
        for c in (r.get('class') or []):
            if isinstance(c, dict) and c.get('type_name') is not None:
                cls.append({'type_id':str(c.get('type_id', c.get('type_name'))), 'type_name':str(c['type_name'])})
            elif isinstance(c, (str,int)):
                cls.append({'type_id':str(c), 'type_name':str(c)})
        filters=r.get('filters') if isinstance(r.get('filters'), dict) else {}
        items=_yk_items(r.get('list'))
        return {'class':cls, 'filters':filters, 'list':items}
    def _yk_category(self, tid, pg=1, filter=False, extend=None):
        pg=_yk_pg(pg); tid=str(tid)
        if extend is None: extend={}
        fn=_YK_ORIG.get('categoryContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a), (tid,pg,filter,extend),(tid,str(pg),filter,extend),(tid,pg,False,{}),(tid,pg))
            except Exception: r=None
        if not isinstance(r, dict): r={}
        items=_yk_items(r.get('list'))
        return {'page':pg,'pagecount':int(r.get('pagecount') or pg),'limit':int(r.get('limit') or len(items) or 20),'total':int(r.get('total') or len(items)),'list':items}
    def _yk_search(self, key, quick=False, pg=1):
        pg=_yk_pg(pg); fn=_YK_ORIG.get('searchContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a),(key,quick,pg),(key,quick,str(pg)),(key,quick))
            except Exception: r=None
        if not isinstance(r, dict): r={}
        items=_yk_items(r.get('list'))
        return {'page':pg,'pagecount':int(r.get('pagecount') or pg),'limit':int(r.get('limit') or len(items) or 20),'total':int(r.get('total') or len(items)),'list':items}
    def _yk_detail(self, ids):
        if not isinstance(ids, (list,tuple)): ids=[ids]
        ids=[str(i) for i in ids]
        fn=_YK_ORIG.get('detailContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a),(ids,),(ids[0] if ids else '',))
            except Exception: r=None
        if not isinstance(r, dict): r={}
        items=[]
        for it in (r.get('list') or []):
            if isinstance(it, dict):
                it=dict(it)
                it.setdefault('vod_play_from','播放'); it.setdefault('vod_play_url','')
                items.append(it)
        return {'list':items}
    def _yk_player(self, flag, id, vipFlags=None):
        fn=_YK_ORIG.get('playerContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a),(flag,id,vipFlags or []),(flag,id))
            except Exception: r=None
        if not isinstance(r, dict): r={'parse':0 if str(id).startswith('http') else 1,'playUrl':'','url':str(id)}
        r.setdefault('url',str(id)); r.setdefault('playUrl','')
        r.setdefault('parse',0 if str(r.get('url') or '').startswith('http') else 1)
        return r
    Spider.init=_yk_init; Spider.homeContent=_yk_home; Spider.homeVideoContent=_yk_home_video
    Spider.categoryContent=_yk_category; Spider.searchContent=_yk_search
    Spider.detailContent=_yk_detail; Spider.playerContent=_yk_player
except Exception:
    pass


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
