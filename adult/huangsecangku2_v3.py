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
from urllib.parse import quote, urljoin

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
        self.block_words = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生',
                            '偷拍', '监控', '门事件', '换脸', '强奸', '迷奸',
                            'AI去衣', '去衣', '私拍流出', '私密视频流出', '视频泄密')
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
            ('cate188', '歐美群交Party'),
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

    # 封面图床 Content-Type 为 text/base64.jpg 等非标准头，走 localProxy 转发改头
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

    def _parse_list(self, page):
        items, seen = [], set()
        pattern = re.compile(
            r'href="/video/(\d+)/" title="([^"]*)"[\s\S]*?data-original="([^"]+)"')
        for m in pattern.finditer(page or ''):
            vid, title = m.group(1), html.unescape(m.group(2)).strip()
            if vid in seen or not title or self._blocked(title):
                continue
            seen.add(vid)
            items.append({'vod_id': vid, 'vod_name': title,
                          'vod_pic': self._proxy_pic(html.unescape(m.group(3))), 'vod_remarks': ''})
        return items

    def homeContent(self, filter):
        return {'class': [{'type_id': t, 'type_name': n} for t, n in self.classes],
                'filters': {}}

    def homeVideoContent(self):
        return {'list': self._parse_list(self._fetch('/category/cate170/1'))[:40]}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        items = self._parse_list(self._fetch('/category/%s/%s' % (tid, pg)))
        return {'list': items, 'page': pg,
                'pagecount': pg + 1 if len(items) >= 10 else pg,
                'limit': len(items) or 20,
                'total': (pg + 1) * (len(items) or 20)}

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
        items = self._parse_list(self._fetch('/search/%s/%s' % (quote(key), pg)))
        return {'list': items, 'page': pg,
                'pagecount': pg + 1 if len(items) >= 10 else pg,
                'limit': len(items) or 20, 'total': len(items)}

    def playerContent(self, flag, id, vipFlags):
        play_id = str(id)
        if self._is_media(play_id):
            return self._play_result(play_id)
        return {'parse': 0, 'playUrl': '', 'url': re.sub(r'[\s\x00-\x1f]+', '', str(play_id or '')).replace('\\r', '').replace('\\n', '').replace('\\/', '/'),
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
