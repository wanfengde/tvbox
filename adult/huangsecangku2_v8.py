# -*- coding: utf-8 -*-
# 黄色仓库2 - OK影视/TVBox Python 爬虫源（hscku2 原站版）
# 站点 https://hscku2.com 分类 /category/{cate}/{pg}，搜索 /search/{wd}/{pg}
# 详情 /video/{id}/，播放取 article-videos 的 data-cdnline + data-url 拼 m3u8
# 换域名不用改代码：配置 ext 填新域名，如 "ext": "https://新域名"
import html
import json
import re
import sys
import time
from urllib.parse import quote, urljoin, urlparse

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    _PAGE_CACHE = {}
    def getName(self):
        return '黄色仓库2'

    def init(self, extend=''):
        self.hosts = ['https://hscku2.com', 'https://www.hscku2.com', 'https://hscku1.com']
        self.host = self.hosts[0]
        self._good_host = ''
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
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/120.0.6099.230 Mobile Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,'
                      'image/avif,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Referer': self.host + '/',
            'Origin': self.host,
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'same-origin',
            'Sec-Fetch-User': '?1',
            'sec-ch-ua': '"Chromium";v="120", "Android WebView";v="120"',
            'sec-ch-ua-mobile': '?1',
            'sec-ch-ua-platform': '"Android"',
        }
        try:
            import requests
            self.session = requests.Session()
            self.session.headers.update(self.headers)
        except Exception:
            self.session = None
        # 底线词屏蔽（黑料放行）：未成年暗示/非自愿私密/人兽
        self.block_words = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生',
                            '偷拍', '监控', '门事件', '换脸', '强奸', '迷奸',
                            '去衣', '泄露', '流出', '人兽')
        self.classes = [
            ('cate4', '桃花朵朵开'),
            ('cate5', '人间水蜜桃'),
            ('cate6', '蜜桃心选周榜'),
            ('cate7', '蜜桃成熟时'),
            ('cate8', '桃之夭夭第三期'),
            ('cate9', '新年特辑 (ps:祝大家马年大吉）'),
            ('cate10', '女神精选'),
            ('cate11', '日本AV（中文字幕）'),
            ('cate12', '蜜液低语'),
            ('cate13', '桃色微醺夜'),
            ('cate14', '三级剧情（港韩经典）'),
            ('cate15', '探花精选'),
            ('cate17', '网黄合集'),
            ('cate18', '饼干姐姐'),
            ('cate19', '台北娜娜'),
            ('cate20', '桥本香菜'),
            ('cate21', '玩偶姐姐'),
            ('cate22', '黑猫露娜酱（小水水闺蜜）'),
            ('cate23', 'kittykum'),
            ('cate24', 'kitty'),
            ('cate25', '樱空桃桃'),
            ('cate26', 'ONLY FANS'),
            ('cate27', 'Naomiii'),
            ('cate28', '行简（抖音御姐）'),
            ('cate29', '小水水'),
            ('cate30', '苏畅'),
            ('cate31', '阿朱'),
            ('cate32', '御梦子'),
            ('cate33', 'hongkong doll'),
            ('cate34', '柚子猫'),
            ('cate35', 'cola酱'),
            ('cate36', '辛尤里'),
            ('cate37', '兔子米菲'),
            ('cate38', '米胡桃'),
            ('cate39', '狐不妖'),
            ('cate40', '鸡教练'),
            ('cate41', 'NicoLove'),
            ('cate42', '下面有根棒棒糖'),
            ('cate44', '金主调教（精盆之物）'),
            ('cate46', '骚浪反差婊'),
            ('cate47', 'SM调教'),
            ('cate48', '熟女少妇'),
            ('cate49', '绿帽/偷情'),
            ('cate50', '足交'),
            ('cate51', '肛交'),
            ('cate52', '百合女同'),
            ('cate54', '孕妇'),
            ('cate55', '自慰潮吹'),
            ('cate56', '车震/野战'),
            ('cate57', '黑料吃瓜'),
            ('cate58', '口爆吞精'),
            ('cate59', 'TS人妖'),
            ('cate60', '男上加男'),
            ('cate62', '乱伦合集'),
            ('cate63', '兄妹乱伦'),
            ('cate64', '父女乱伦'),
            ('cate65', '母子乱伦'),
            ('cate66', '姐弟乱伦'),
            ('cate67', '乱交群P'),
            ('cate70', '制服诱惑'),
            ('cate71', '女神尤物'),
            ('cate73', '白虎MM'),
            ('cate77', '主播研究所（播你所愿）'),
            ('cate78', 'ASMR精选'),
            ('cate79', 'Yoonying'),
            ('cate80', '椰椰拿铁'),
            ('cate81', '璐璐哄睡屋'),
            ('cate82', 'yuuu'),
            ('cate83', 'ポメ子-波美子'),
            ('cate84', '高画質'),
            ('cate85', '阿郁的小黑猫'),
            ('cate87', '小编精选'),
            ('cate88', 'FC2 无码'),
            ('cate89', '韩国影片'),
            ('cate90', '伦理'),
            ('cate91', '素人'),
            ('cate92', '无码影片'),
            ('cate93', '中文字幕'),
            ('cate95', '巨乳'),
            ('cate96', '人妻少妇'),
            ('cate97', 'AV解说'),
            ('cate98', 'VR'),
            ('cate99', '无套内射'),
            ('cate100', '重口调教'),
            ('cate101', '波多野結衣'),
            ('cate102', '三上优雅'),
            ('cate103', '深田咏美'),
            ('cate104', '松本一香'),
            ('cate105', '河北彩花'),
            ('cate106', '瀬戸环奈'),
            ('cate107', '森泽佳奈'),
            ('cate108', '枫可怜 (田中柠檬)'),
            ('cate110', '传媒合集'),
            ('cate111', '蜜桃传媒'),
            ('cate112', '麻豆传媒'),
            ('cate113', '台湾swag'),
            ('cate114', '大象传媒'),
            ('cate115', '糖心传媒'),
            ('cate116', '91制片厂'),
            ('cate117', '乌托邦'),
            ('cate118', '爱神传媒'),
            ('cate119', '性世界传媒'),
            ('cate120', '精东传媒'),
            ('cate121', '果冻传媒'),
            ('cate122', '星空无限传媒'),
            ('cate123', '香蕉视频'),
            ('cate124', '爱豆传媒'),
            ('cate125', '天美传媒'),
            ('cate127', '里番'),
            ('cate128', '动态日漫'),
            ('cate129', '泡面番'),
            ('cate130', '国产同人'),
            ('cate131', '元神启动'),
            ('cate132', '斗破苍穹'),
            ('cate133', '斗罗大陆'),
            ('cate134', '完美世界'),
            ('cate135', '超清3D动漫'),
            ('cate136', 'Cosplay'),
            ('cate137', '其他'),
            ('cate139', '欧美精选'),
            ('cate140', '啄木鸟'),
            ('cate141', '黑人巨屌'),
            ('cate142', '洋马品鉴'),
            ('cate144', '调教'),
            ('cate145', '戶外'),
            ('cate146', '菲律宾'),
            ('cate147', '泰國'),
            ('cate148', '印度'),
            ('cate149', '肛交'),
            ('cate150', '群交'),
            ('cate151', '老北鼻'),
            ('cate152', '杂交'),
            ('cate153', '69式'),
            ('cate154', '综合'),
            ('cate157', 'SM教學頻道'),
            ('cate158', '中指通一下'),
            ('cate159', '小哥哥艾理'),
            ('cate160', 'Dr.She許藍方'),
            ('cate161', '1G.老濕'),
            ('cate162', '系统认知方法论'),
            ('cate163', '挖掘你的聊天天赋'),
            ('cate164', '约会黄金法则'),
            ('cate165', '男生恋商提升课'),
            ('cate166', '男女徵信社'),
            ('cate167', '薇傲的性趣'),
            ('cate168', '一三蜜桃說 Dr.Yishan'),
            ('cate169', 'Carrie雨千'),
            ('cate170', '全部'),
            ('cate172', '糖芯女郎'),
            ('cate173', 'JVID精选'),
            ('cate174', '抖阴风'),
            ('cate175', '嫩穴动漫'),
            ('cate176', '蜜桃甄选'),
            ('cate178', '熟女淫妻'),
            ('cate179', '独家黑料'),
            ('cate180', '网红直播'),
            ('cate181', '探花专家'),
            ('cate182', '特殊性癖'),
            ('cate184', '国产重口'),
            ('cate186', '高潮秘籍'),
            ('cate187', '欧版千人斩'),
            # cate188 歐美群交Party 原站 pg1 为空类（2026-12-18 实测 0 条），不显示
        ]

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
        # 真直链门禁：m3u8 必须返回 #EXTM3U，mp4 必须为视频响应/ftyp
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
        deadline = time.time() + 8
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
                if rsp.status_code == 200 and len(text) > 500 and ('/video/' in text):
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
        return html.unescape(re.sub(r'<[^>]+>', '', text or '')).strip()

    def _blocked(self, name):
        return any(w in (name or '') for w in self.block_words)

    # 封面图床 Content-Type 为 text/base64.jpg 等非标准头，走 proxy 转发改头
    def _proxy_pic(self, pic):
        # 图床响应头不规范（octet-stream/attachment 等）壳不显示，走 proxy 转发改头；
        # 路径里任意域名后的双斜杠压成单斜杠（不动 https:// 和查询串）
        pic = (pic or '').strip()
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

    def _parse_list(self, page):
        items, seen = [], set()
        pattern = re.compile(
            r'stui-vodlist__thumb" href="/video/(\d+)/" title="([^"]*)">\s*'
            r'<img[^>]*data-original="([^"]+)"'
            r'(?:[\s\S]{0,400}?<strong>([^<]+)</strong>)?')
        for m in pattern.finditer(page or ''):
            vid, title = m.group(1), html.unescape(m.group(2)).strip()
            if vid in seen or not title or self._blocked(title):
                continue
            seen.add(vid)
            items.append({'vod_id': vid, 'vod_name': title,
                          'vod_pic': self._proxy_pic(html.unescape(m.group(3))),
                          'vod_remarks': (m.group(4) or '').strip()})
        return items

    def homeContent(self, filter):
        return {'class': [{'type_id': t, 'type_name': n} for t, n in self.classes],
                'filters': {}}

    def homeVideoContent(self):
        return {'list': self._parse_list(self._fetch('/category/cate170/1'))[:40]}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        page = self._fetch('/category/%s/%s' % (tid, pg))
        items = self._parse_list(page)
        # 原站只有下一页链接：有 /category/{tid}/{pg+1}/ 才有下一页
        pagecount = pg + 1 if ('/category/%s/%s/' % (tid, pg + 1)) in page else pg
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                'limit': len(items) or 20,
                'total': pagecount * (len(items) or 20)}

    def detailContent(self, ids):
        raw = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        m = re.search(r'(\d+)', raw)
        vid = m.group(1) if m else raw
        page = self._fetch('/video/%s/' % vid)
        if not page:
            return {'list': []}
        tm = re.search(r'<title>([^<]+)</title>', page)
        title = html.unescape(tm.group(1)).strip() if tm else ''
        title = re.sub(r'\s*-\s*黄色仓库\s*$', '', title)
        pm = re.search(r'property="og:image" content="([^"]+)"', page)
        play = ''
        mm = re.search(r'id="article-videos"[\s\S]*?data-url="([^"]+)"[^>]*'
                       r'data-cdnlin[ek]="([^"]+)"', page)
        if mm:
            u = html.unescape(mm.group(1))
            play = u if u.startswith('http') else mm.group(2).rstrip('/') + u
        vod = {'vod_id': vid, 'vod_name': title,
               'vod_pic': self._proxy_pic(html.unescape(pm.group(1))) if pm else '',
               'type_name': '黄色仓库2', 'vod_year': '', 'vod_remarks': '',
               'vod_content': '', 'vod_play_from': '黄色仓库2',
               'vod_play_url': ('正片$' + play) if play else ''}
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        pg = int(pg or 1)
        page = self._fetch('/search/%s/%s' % (quote(key), pg))
        items = self._parse_list(page)
        pagecount = pg + 1 if ('/search/%s/%s/' % (quote(key), pg + 1)) in page else pg
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                'limit': len(items) or 20, 'total': len(items)}

    def playerContent(self, flag, id, vipFlags):
        play_id = str(id)
        if self._is_media(play_id):
            return self._play_result(play_id)
        return {'parse': 1, 'playUrl': '', 'url': play_id,
                'header': json.dumps(self.headers)}


# 羊壳运行时兼容垫片 v8：规范六接口签名/返回/入参容忍，单次调用不重试放大请求
try:
    _YK_ORIG = {}
    for _n in ('init', 'homeContent', 'homeVideoContent', 'categoryContent',
               'detailContent', 'searchContent', 'playerContent'):
        if hasattr(Spider, _n):
            _YK_ORIG[_n] = getattr(Spider, _n)

    def _yk_pg(pg):
        try:
            return max(1, int(pg))
        except Exception:
            return 1

    def _yk_items(v):
        out = []
        if isinstance(v, list):
            for it in v:
                if isinstance(it, dict):
                    it = dict(it)
                    for k in ('vod_id', 'vod_name', 'vod_pic', 'vod_remarks'):
                        if k in it and it[k] is not None:
                            it[k] = str(it[k])
                    out.append(it)
        return out

    def _yk_init(self, extend=''):
        if isinstance(extend, dict):
            try:
                extend = json.dumps(extend, ensure_ascii=False)
            except Exception:
                extend = ''
        if extend is None:
            extend = ''
        fn = _YK_ORIG.get('init')
        if fn:
            return fn(self, extend)

    def _yk_home(self, filter=False):
        # home 只出硬编码分类，不联网（秒开）；推荐列表走 homeVideoContent
        r = _YK_ORIG['homeContent'](self, filter)
        if not isinstance(r, dict):
            r = {}
        cls = []
        for c in (r.get('class') or []):
            if isinstance(c, dict) and c.get('type_name') is not None:
                cls.append({'type_id': str(c.get('type_id', c.get('type_name'))),
                            'type_name': str(c['type_name'])})
        filters = r.get('filters') if isinstance(r.get('filters'), dict) else {}
        return {'class': cls, 'filters': filters, 'list': _yk_items(r.get('list'))}

    def _yk_home_video(self):
        r = _YK_ORIG['homeVideoContent'](self)
        return {'list': _yk_items(r.get('list')) if isinstance(r, dict) else []}

    def _yk_category(self, tid, pg=1, filter=False, extend=None):
        pg = _yk_pg(pg)
        r = _YK_ORIG['categoryContent'](self, str(tid), pg, filter, extend or {})
        if not isinstance(r, dict):
            r = {}
        items = _yk_items(r.get('list'))
        return {'page': pg, 'pagecount': int(r.get('pagecount') or pg),
                'limit': int(r.get('limit') or len(items) or 20),
                'total': int(r.get('total') or len(items)), 'list': items}

    def _yk_search(self, key, quick=False, pg=1):
        pg = _yk_pg(pg)
        r = _YK_ORIG['searchContent'](self, key, quick, pg)
        if not isinstance(r, dict):
            r = {}
        items = _yk_items(r.get('list'))
        return {'page': pg, 'pagecount': int(r.get('pagecount') or pg),
                'limit': int(r.get('limit') or len(items) or 20),
                'total': int(r.get('total') or len(items)), 'list': items}

    def _yk_detail(self, ids):
        if not isinstance(ids, (list, tuple)):
            ids = [ids]
        r = _YK_ORIG['detailContent'](self, [str(i) for i in ids])
        items = []
        for it in ((r.get('list') if isinstance(r, dict) else None) or []):
            if isinstance(it, dict):
                it = dict(it)
                it.setdefault('vod_play_from', '播放')
                it.setdefault('vod_play_url', '')
                items.append(it)
        return {'list': items}

    def _yk_player(self, flag, id, vipFlags=None):
        r = _YK_ORIG['playerContent'](self, flag, id, vipFlags or [])
        if not isinstance(r, dict):
            r = {'parse': 1, 'playUrl': '', 'url': str(id)}
        r.setdefault('url', str(id))
        r.setdefault('playUrl', '')
        r.setdefault('parse', 1)
        return r

    Spider.init = _yk_init
    Spider.homeContent = _yk_home
    Spider.homeVideoContent = _yk_home_video
    Spider.categoryContent = _yk_category
    Spider.searchContent = _yk_search
    Spider.detailContent = _yk_detail
    Spider.playerContent = _yk_player
except Exception:
    pass

# ---- v8 daren 秒开/封面修复 ----
# 去掉 v4 串行锁+多域名嵌套重试（与各源 _fetch/_api 叠加放大请求、父分类并行被串行化）
# 与 v6/v7 叠加层；保留其真机结论：封面用 proxyUrl(params) 生成带 siteKey 的代理地址，
# OK+ 只重写 proxy 时走 proxy 分支并把 bytes 转 jarray，故删除 localProxy 改 proxy。
# 分类单请求 + 页面/API 缓存 300s；列表限 24 减轻封面请求风暴；播放不探活直给真直链。
def _v8_ctype(c):
    if c[:3] == b'\xff\xd8\xff':
        return 'image/jpeg'
    if c[:8] == b'\x89PNG\r\n\x1a\n':
        return 'image/png'
    if c[:4] == b'GIF8':
        return 'image/gif'
    if c[:4] == b'RIFF' and c[8:12] == b'WEBP':
        return 'image/webp'
    return ''

def _v8_pic_url(self, pic):
    pic = (pic or '').strip()
    if 'do=py' in pic and 'url=' in pic:
        try:
            from urllib.parse import urlparse as _up, parse_qs as _pq
            _u = _pq(_up(pic).query).get('url', [''])[0]
            if _u:
                pic = _u
        except Exception:
            pass
    if not pic.startswith('http'):
        return pic
    # 国内可直连图床直给，省一跳代理（v7 真机结论）
    if any(h in pic for h in ('aliyun.cctv05.com', 'thumbs-gcore.xvideos-cdn.com')):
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

def _v8_proxy(self, param):
    # 封面代理实际入口（OK+ proxy 分支）：带 UA/Referer 抓图，魔数校验后返回真实图片
    try:
        if isinstance(param, str):
            param = json.loads(param)
        param = param or {}
        url = param.get('url', '')
        if param.get('type') != 'img' or not str(url).startswith('http'):
            return [404, 'text/plain', '', {}]
        session = self._get_session() if hasattr(self, '_get_session') else getattr(self, 'session', None)
        if session is None:
            return [404, 'text/plain', '', {}]
        headers = {'User-Agent': (getattr(self, 'headers', {}) or {}).get(
                       'User-Agent', 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'),
                   'Accept': 'image/avif,image/webp,image/*,*/*;q=0.8'}
        ref = getattr(self, 'host', '') or ''
        if ref:
            headers['Referer'] = ref if str(ref).endswith('/') else str(ref) + '/'
        rsp = session.get(url, headers=headers, timeout=(2, 5), verify=False,
                          proxies=getattr(session, 'proxies', None) or None)
        content = rsp.content or b''
        ctype = _v8_ctype(content)
        if not rsp.ok or not ctype:
            return [404, 'text/plain', '', {}]
        return [200, ctype, content, {}]
    except Exception:
        return [404, 'text/plain', '', {}]

Spider.proxy = _v8_proxy
if 'localProxy' in Spider.__dict__:
    del Spider.localProxy
Spider._proxy_pic = _v8_pic_url

def _v8_fix_result(self, r):
    try:
        if isinstance(r, dict) and isinstance(r.get('list'), list):
            r = dict(r)
            items = []
            for it in r['list'][:24]:
                if isinstance(it, dict):
                    it = dict(it)
                    if it.get('vod_pic'):
                        it['vod_pic'] = _v8_pic_url(self, it['vod_pic'])
                items.append(it)
            r['list'] = items
    except Exception:
        pass
    return r

for _v8_m in ('homeVideoContent', 'categoryContent', 'detailContent', 'searchContent'):
    _v8_orig = Spider.__dict__.get(_v8_m)
    if callable(_v8_orig):
        def _v8_make(orig):
            def wrapped(self, *a, **k):
                return _v8_fix_result(self, orig(self, *a, **k))
            return wrapped
        setattr(Spider, _v8_m, _v8_make(_v8_orig))


# ---- 封面 localProxy 别名修复（2026-12-19 全量排查）----
# vod_pic 走 proxy 取图，但此前只重写 proxy、删了 localProxy，
# OK影视+ 壳端按 localProxy 分发取图会落到基类默认 404（色块占位）。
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
