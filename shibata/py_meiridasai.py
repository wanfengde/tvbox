# -*- coding: utf-8 -*-
# 每日大赛 TVBox py 源（极简请求层版）
# 请求层原则（对齐 GitHub 成熟源写法）：单主 host 优先、失败才顺序
# fallback 到下一个候选；timeout=(5,15) 宽松；无总时限、无拉黑/冷却/
# 负缓存/熔断/预取/竞速/后台线程；每次请求都从主 host 开始，不记
# 跨请求状态（旧版类级状态机+8s 总时限+短超时轮换，国内抖动时
# 后续分类把时限烧在死镜像串行试错上、直转圈）。响应一律 with 关闭；
# 页面与封面两个独立 Session，封面不占页面连接；封面无闸无队列，
# 同步解密+有界 dict 缓存（200 条）。
import html
import json
import re
import sys
from urllib.parse import quote, urlparse

sys.path.append('..')
from base.spider import Spider

_AD_RE = re.compile(r'(广告|推广|棋牌|博彩|赌场|彩票|开户|注册送|下载APP|下载app|APP下载|官网导航|榜单TOP|发送邮件|获取最新地址|官方网址|最新地址|防走失|点击进入|福利群|加微信|加QQ|telegram|电报群)', re.I)


class Spider(Spider):
    # 候选 host：真实内容镜像在前，入口/海外垫底。仅作顺序 fallback
    # 列表，每次请求从第一个（或 ext）开始试，不做任何状态记忆。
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
    _hosts = _mirror_hosts + _entry_hosts + _overseas_hosts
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
    _img_cache = {}        # 封面解密缓存（有界 200 条，超限删最旧）
    _aes_tables = None       # 纯 Python AES 表只建一次

    def __init__(self):
        try:
            super().__init__()
        except Exception:
            pass
        self.hosts = list(self._hosts)
        self.host = self.hosts[0]
        self.session = None
        self.img_session = None
        self.headers = self._make_headers(self.host)

    def getName(self):
        return '每日大赛'

    @staticmethod
    def _make_headers(host):
        return {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13; Mobile) '
                          'AppleWebKit/537.36 (KHTML, like Gecko) '
                          'Chrome/120.0 Mobile Safari/537.36',
            'Referer': host + '/',
            'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9',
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
                ext = str(data.get('host') or data.get('url')
                          or data.get('ext') or '').strip() \
                    if isinstance(data, dict) else str(data or '').strip()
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
        except Exception:
            return ''

    def init(self, extend=''):
        ext = self._parse_ext_host(extend)
        self.hosts = list(self._hosts)
        # ext 是真实域名时作主 host；ext 是入口跳转域名时不抢首位
        # （只返回跳转页），仍留在候选列表原位作 fallback。
        if ext and ext not in self._entry_hosts:
            self.hosts = [ext] + [h for h in self.hosts if h != ext]
        self.host = self.hosts[0]
        self.headers = self._make_headers(self.host)
        try:
            import requests
            from requests.adapters import HTTPAdapter
            self.session = requests.Session()
            self.img_session = requests.Session()
            for sess, size in ((self.session, 10), (self.img_session, 20)):
                adapter = HTTPAdapter(pool_connections=4, pool_maxsize=size,
                                      max_retries=0)
                sess.mount('https://', adapter)
                sess.mount('http://', adapter)
        except ImportError:
            self.session = self.img_session = None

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

    def _fetch(self, path):
        """一次请求出页面：从主 host 开始，连接失败/非 200/无效页
        才顺序试下一个候选。无总时限、无状态记忆；下次请求仍从
        主 host 开始，抖动恢复后同 host 直接重试成功。"""
        if self.session is None:
            self.init()
        if self.session is None:
            return ''
        if path.startswith('http'):
            p = urlparse(path)
            path = p.path + (('?' + p.query) if p.query else '')
        if not path.startswith('/'):
            path = '/' + path
        queue = list(self.hosts)
        tried = set()
        while queue:
            host = queue.pop(0)
            if host in tried:
                continue
            tried.add(host)
            try:
                with self.session.get(
                        host + path,
                        headers=dict(self.headers, Referer=host + '/'),
                        timeout=(5, 15), verify=False) as rsp:
                    if rsp.status_code != 200:
                        continue
                    text = rsp.text or ''
                    final = rsp.url or ''
            except Exception:
                continue
            low = text[:4000].lower()
            if (len(text) > 500 and 'checkpoint' not in low
                    and 'just a moment' not in low
                    and any(k in text for k in (
                        '/archives/', 'post-card', 'data-config',
                        'm3u8', '/category/', '/search/'))):
                fp = urlparse(final)
                if fp.netloc:
                    self.host = fp.scheme + '://' + fp.netloc
                return text
            # 入口跳转页（小页面带外链）：本请求内跟跳一次，不记状态
            if len(text) < 2000:
                m = re.search(r'href="(https?://[^"]+)"', text)
                if m:
                    tp = urlparse(html.unescape(m.group(1)))
                    target = tp.scheme + '://' + tp.netloc
                    if tp.netloc and target not in tried:
                        queue.insert(0, target)
        return ''

    def _fix_url(self, url):
        url = html.unescape(str(url or '')).strip()
        if url.startswith('//'):
            return 'https:' + url
        if url.startswith('/'):
            return self.host + url
        return url

    @staticmethod
    def _clean(text):
        return html.unescape(re.sub(r'<[^>]+>', '', text or '')).strip()

    def _blocked(self, name):
        name = name or ''
        return any(w in name for w in self.block_words) \
            or bool(_AD_RE.search(name))

    def _proxy_pic(self, pic):
        pic = self._fix_url(pic)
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
            sep = '&' if '?' in proxy else '?'
            return proxy + sep + 'type=img&url=' + quote(pic, safe='')
        return pic

    @staticmethod
    def _fail_item(where=''):
        return {'vod_id': 'diag',
                 'vod_name': '⚠ 每日大赛加载失败（%s，下拉重试）' % (where or '分类'),
                 'vod_pic': '', 'vod_remarks': '网络或镜像暂时不可用'}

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
            cached = Spider._aes_tables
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
                Spider._aes_tables=(sbox,inv_sbox,Td)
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
        # 秒回静态分类，不抓站
        return {'class': [{'type_id': t, 'type_name': n}
                           for t, n in self.classes],
                 'filters': {}, 'list': []}

    def homeVideoContent(self):
        items = self._parse_list(self._fetch('/category/mrds/'))
        return {'list': items[:40] or [self._fail_item('首页')]}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = int(pg or 1)
        page = self._fetch('/category/%s/' % tid if pg == 1
                           else '/category/%s/%s/' % (tid, pg))
        items = self._parse_list(page)
        pages = [int(x) for x in re.findall(
            r'/category/%s/(\d+)/' % re.escape(str(tid)), page)]
        pagecount = max(pages) if pages else pg
        if not items:
            return {'list': [self._fail_item('分类' + str(tid))],
                     'page': pg, 'pagecount': pg, 'limit': 1, 'total': 1}
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                 'limit': len(items), 'total': pagecount * len(items)}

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
    def detailContent(self, ids=None):
        vid = str(ids[0]) if isinstance(ids, (list, tuple)) and ids \
            else str(ids or '')
        m = re.search(r'(\d+)', vid)
        if not m:
            return {'list': [{'vod_id': 'diag', 'vod_name': '⚠ 每日大赛诊断',
                               'vod_pic': '', 'type_name': '每日大赛',
                               'vod_year': '', 'vod_remarks': '下拉重试',
                               'vod_content': '镜像暂时不可用，换网络或稍后再试。',
                               'vod_play_from': '', 'vod_play_url': ''}]}
        vid = m.group(1)
        # 一次请求取详情页，内嵌 data-config 直链优先；不请求
        # player.php?enc= 类地址（会弹系统共享确认卡），不探活。
        page = self._fetch('/archives/%s/' % vid)
        if not page:
            return {'list': [self._fail_item('详情')]}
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
        dm = re.search(r'property="og:description"\s+content="([^"]*)"', page)
        desc = self._clean(dm.group(1)) if dm else ''
        urls = self._detail_m3u8(page)
        eps = ['%s$%s' % ('播放' if i == 1 else '播放%d' % i, u)
               for i, u in enumerate(urls, 1)]
        return {'list': [{
            'vod_id': vid,
            'vod_name': title or '每日大赛',
            'vod_pic': self._proxy_pic(pic),
            'type_name': '每日大赛',
            'vod_year': '',
            'vod_remarks': '' if eps else '暂无播放源',
            'vod_content': desc,
            'vod_play_from': '每日大赛' if eps else '',
            'vod_play_url': '#'.join(eps),
        }]}

    def searchContent(self, key, quick=False, pg='1'):
        pg = int(pg or 1)
        page = self._fetch('/search/%s/%s/' % (quote(str(key)), pg))
        items = self._parse_list(page)
        if not items:
            return {'list': [self._fail_item('搜索')], 'page': pg,
                     'pagecount': pg, 'limit': 1, 'total': 1}
        pages = [int(x) for x in re.findall(r'/search/[^"\']*/(\d+)/', page)]
        pagecount = max(pages) if pages else (pg + 1 if len(items) >= 12 else pg)
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                 'limit': len(items), 'total': pagecount * len(items)}

    def playerContent(self, flag, id, vipFlags=None):
        # 直链直接 parse:0 交播放器，无任何探测请求
        play_id = str(id)
        header = json.dumps({'User-Agent': self.headers.get('User-Agent', ''),
                              'Referer': self.host + '/'})
        if re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',
                     urlparse(play_id).path, re.I):
            return {'parse': 0, 'playUrl': '', 'url': play_id,
                     'header': header}
        return {'parse': 1, 'playUrl': '', 'url': play_id, 'header': header}

    def localProxy(self, param):
        # 封面：无闸无队列无等待，同步取图+解密；明文图直出，
        # 加密图 AES 解密；结果有界 dict 缓存。独立 img_session，
        # 不占页面连接；响应 with 关闭。
        try:
            if (param or {}).get('type') != 'img':
                return [404, 'text/plain', '', {}]
            url = (param or {}).get('url', '')
            if not url:
                return [404, 'text/plain', '', {}]
            hit = Spider._img_cache.get(url)
            if hit:
                return [200, hit[0], hit[1], {}]
            if self.img_session is None:
                self.init()
            with self.img_session.get(url, headers=dict(self.headers),
                                      timeout=(5, 15),
                                      verify=False) as rsp:
                if rsp.status_code != 200:
                    return [404, 'text/plain', '', {}]
                content = rsp.content or b''
            if content and content[:3] != b'\xff\xd8\xff' \
                    and content[:8] != b'\x89PNG\r\n\x1a\n' \
                    and content[:4] not in (b'GIF8', b'RIFF'):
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
            Spider._img_cache[url] = (ctype, content)
            while len(Spider._img_cache) > 200:
                Spider._img_cache.pop(next(iter(Spider._img_cache)))
            return [200, ctype, content, {}]
        except Exception:
            return [404, 'text/plain', '', {}]
