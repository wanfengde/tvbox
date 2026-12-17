# -*- coding: utf-8 -*-
# XVideos - OK影视/TVBox Python 爬虫源（多镜像直连版+标题离线中文翻译，2026-12-18）
# 主站 www.xvideos.com 在主人网络打不开，改走同站真镜像（非跳转）：
#   www.xv-ru.com / www.xvideos-india.com / www.xvideos-ar.com
# 三个镜像首页与主站同内容，分类 /c/<slug>、搜索 /?k= 路径一致（已实测）。
# 首次请求四域名并行竞速，谁先返回有效页面就锁定谁，后续只走它，不再死等。
# 分类 /c/<slug>/<pg> 最新 /new/<pg> 最佳 /best
# 详情 /video.<eid>/<slug>（setVideoUrlHigh/Low/HLS）搜索 /?k=<wd>&p=<pg-1>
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
    _PAGE_CACHE = {}

    def getName(self):
        return 'XVideos'

    # 真镜像在前（不跳回主站），主站垫底；ext 填域名则把它排第一
    HOSTS = ('https://www.xv-ru.com',
             'https://www.xvideos-india.com',
             'https://www.xvideos-ar.com',
             'https://www.xvideos.com')

    def init(self, extend=''):
        self.hosts = list(self.HOSTS)
        self.host = self.hosts[0]
        self._good_host = ''
        try:
            ext = (extend or '').strip()
            if ext.startswith('{'):
                ext = json.loads(ext).get('host', '')
            if ext.startswith('http'):
                ext = ext.rstrip('/')
                self.hosts = [ext] + [h for h in self.hosts if h != ext]
                self.host = ext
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
        self.block_words = ('萝莉', '幼女', '未成年', 'teen', 'schoolgirl',
                            '偷拍', '强奸', '迷奸', 'incest',
                            'школьниц', 'старшеклассниц', 'несовершеннолетн',
                            'подрост', 'малолет', 'изнасилов', 'инцест',
                            'кровосмеш', 'скрытая камера', 'подглядыван', 'тинк')
        self.classes = [
            ('new', '最新'), ('best', '最佳'),
            ('Asian_Woman-32', '亚洲'), ('Amateur-65', '素人'),
            ('Milf-19', '熟女'), ('Big_Tits-23', '巨乳'),
            ('Lesbian-26', '女同'), ('Anal-12', '肛交'),
            ('Blowjob-15', '口交'), ('Creampie-40', '中出'),
            ('Cumshot-18', '颜射'), ('Latina-16', '拉丁'),
            ('Black_Woman-30', '黑人'), ('Indian-89', '印度'),
            ('Arab-159', '阿拉伯'), ('ASMR-229', 'ASMR'),
            ('AI-239', 'AI'), ('Mature-38', '成熟'),
            ('Stockings-28', '丝袜'), ('Lingerie-83', '内衣'),
        ]

    def _fetch_one(self, host, path):
        # 单域名一枪：短超时，不重试，被墙的域名快速放弃不拖转圈
        try:
            import requests
            headers = dict(self.headers, Referer=host + '/', Origin=host)
            # 每线程独立 session（竞速并行不共用），代理设置跟主 session 走
            session = requests.Session()
            try:
                session.proxies = dict(self.session.proxies or {})
            except Exception:
                pass
            r = session.get(host + path, headers=headers, timeout=(2, 6),
                            verify=False,
                            proxies=session.proxies or None)
            r.encoding = 'utf-8'
            if r.status_code == 200 and ('thumb-block' in r.text
                                         or 'setVideoUrl' in r.text):
                return r.text
        except Exception:
            pass
        return ''

    def _fetch(self, url):
        if self.session is None:
            return ''
        parsed = urlparse(url)
        path = parsed.path or '/'
        if parsed.query:
            path += '?' + parsed.query
        cached = type(self)._PAGE_CACHE.get(path)
        if cached and time.time() - cached[0] < 300:
            return cached[1]
        hosts = list(self.hosts)
        if self._good_host in hosts:
            hosts.remove(self._good_host)
            hosts.insert(0, self._good_host)
        elif len(hosts) > 1:
            # 未锁定：三镜像并行竞速，谁先出有效页锁谁（顺序死等是分类加载不出的主因）
            import concurrent.futures as _cf
            with _cf.ThreadPoolExecutor(max_workers=len(hosts)) as ex:
                futs = {ex.submit(self._fetch_one, h, path): h for h in hosts}
                for fut in _cf.as_completed(futs):
                    text = fut.result()
                    if text:
                        host = futs[fut]
                        self._good_host = host; self.host = host
                        self.headers['Referer'] = host + '/'
                        self.headers['Origin'] = host
                        type(self)._PAGE_CACHE[path] = (time.time(), text)
                        return text
            return ''
        for host in hosts:
            text = self._fetch_one(host, path)
            if text:
                self._good_host = host
                self.host = host
                self.headers['Referer'] = host + '/'
                self.headers['Origin'] = host
                type(self)._PAGE_CACHE[path] = (time.time(), text)
                return text
        return ''

    def _blocked(self, title):
        low = (title or '').lower()
        return any(w in low for w in self.block_words)

    # 离线标题翻译词典（在线翻译接口在主人网络不可靠，公式化英文标题用词典译）
    _PHRASES = (
        ('wardrobe malfunction', '走光'),
        ('fake driving school', '假驾校'),
        ('double penetration', '双插'),
        ('triple penetration', '三插'),
        ('behind the scenes', '幕后花絮'),
        ('multiple orgasms', '多次高潮'),
        ('behind the scene', '幕后花絮'),
        ('sensual massage', '情色按摩'),
        ('without panties', '没穿内裤'),
        ('beautiful girl', '漂亮女孩'),
        ('school uniform', '制服'),
        ('in the kitchen', '在厨房'),
        ('in the bedroom', '在卧室'),
        ('intense orgasm', '强烈高潮'),
        ('erotic massage', '情色按摩'),
        ('point of view', '第一视角'),
        ('step daughter', '继女'),
        ('japanese girl', '日本女孩'),
        ('nurse uniform', '护士装'),
        ('in the shower', '在浴室'),
        ('in the office', '在办公室'),
        ('pussy licking', '舔阴'),
        ('squirt orgasm', '潮吹高潮'),
        ('female orgasm', '女性高潮'),
        ('dirty talking', '淫语'),
        ('casting couch', '试镜沙发'),
        ('behind scenes', '幕后花絮'),
        ('step brother', '继兄'),
        ('cum in mouth', '口爆'),
        ('real amateur', '真实素人'),
        ('chinese girl', '中国女孩'),
        ('best friends', '闺蜜'),
        ('in the hotel', '在酒店'),
        ('at the beach', '在海滩'),
        ('face sitting', '坐脸'),
        ('eating pussy', '舔阴'),
        ('sucking cock', '口交'),
        ('sucking dick', '口交'),
        ('fucking hard', '激烈做爱'),
        ('happy ending', '特殊服务'),
        ('body massage', '全身按摩'),
        ('stay at home', '居家'),
        ('latest video', '最新视频'),
        ('step sister', '继妹'),
        ('step mother', '继母'),
        ('step father', '继父'),
        ('cum on face', '颜射'),
        ('deep throat', '深喉'),
        ('korean girl', '韩国女孩'),
        ('indian girl', '印度女孩'),
        ('blonde girl', '金发女孩'),
        ('little girl', '小女孩'),
        ('girl friend', '女友'),
        ('best friend', '闺蜜'),
        ('maid outfit', '女仆装'),
        ('office lady', '办公室女郎'),
        ('at the pool', '在泳池'),
        ('vaginal sex', '阴道性交'),
        ('lesbian sex', '女同性爱'),
        ('facesitting', '坐脸'),
        ('making love', '做爱'),
        ('male orgasm', '男性高潮'),
        ('oil massage', '精油按摩'),
        ('strip tease', '脱衣舞'),
        ('sugar daddy', '金主爸爸'),
        ('tight jeans', '紧身牛仔裤'),
        ('short skirt', '短裙'),
        ('see through', '透视'),
        ('down blouse', '衣领走光'),
        ('most viewed', '最多观看'),
        ('compilation', '合集'),
        ('cum inside', '内射'),
        ('first time', '第一次'),
        ('full video', '完整视频'),
        ('full movie', '完整影片'),
        ('asian girl', '亚洲女孩'),
        ('black girl', '黑人女孩'),
        ('white girl', '白人女孩'),
        ('young girl', '年轻女孩'),
        ('boy friend', '男友'),
        ('high heels', '高跟鞋'),
        ('panty hose', '连裤袜'),
        ('porn video', '成人视频'),
        ('big orgasm', '强烈高潮'),
        ('striptease', '脱衣舞'),
        ('pole dance', '钢管舞'),
        ('dirty talk', '淫语'),
        ('sugar baby', '金丝雀'),
        ('house wife', '家庭主妇'),
        ('yoga pants', '瑜伽裤'),
        ('mini skirt', '迷你裙'),
        ('no panties', '没穿内裤'),
        ('fake agent', '假经纪人'),
        ('best video', '最佳视频'),
        ('uncensored', '无码'),
        ('collection', '合集'),
        ('all in one', '全合集'),
        ('big boobs', '巨乳'),
        ('home made', '自拍'),
        ('sexy girl', '性感女孩'),
        ('arab girl', '阿拉伯女孩'),
        ('sexy wife', '性感人妻'),
        ('sexy milf', '性感熟女'),
        ('in public', '在公共场所'),
        ('rough sex', '粗暴性爱'),
        ('group sex', '群交'),
        ('sex video', '性爱视频'),
        ('porn star', '成人明星'),
        ('only fans', 'OnlyFans'),
        ('suck cock', '口交'),
        ('suck dick', '口交'),
        ('fuck hard', '激烈做爱'),
        ('make love', '做爱'),
        ('cum shots', '射精'),
        ('lap dance', '膝上舞'),
        ('phone sex', '电话性爱'),
        ('housewife', '家庭主妇'),
        ('miniskirt', '迷你裙'),
        ('fake taxi', '假出租车'),
        ('episode 1', '第1集'),
        ('episode 2', '第2集'),
        ('new video', '新视频'),
        ('top rated', '高评分'),
        ('exclusive', '独家'),
        ('blow job', '口交'),
        ('hand job', '手交'),
        ('foot job', '足交'),
        ('big tits', '巨乳'),
        ('big cock', '大阴茎'),
        ('big dick', '大阴茎'),
        ('step mom', '继母'),
        ('step dad', '继父'),
        ('step son', '继子'),
        ('hot girl', '火辣女孩'),
        ('hot wife', '火辣人妻'),
        ('sexy mom', '性感妈妈'),
        ('hot milf', '火辣熟女'),
        ('hard sex', '激烈性爱'),
        ('anal sex', '肛交'),
        ('oral sex', '口交'),
        ('sex tape', '性爱录像'),
        ('sex toys', '成人玩具'),
        ('pornstar', '成人明星'),
        ('onlyfans', 'OnlyFans'),
        ('live cam', '直播'),
        ('tit fuck', '乳交'),
        ('ass fuck', '肛交'),
        ('cum shot', '射精'),
        ('cam girl', '主播女孩'),
        ('work out', '健身'),
        ('up skirt', '裙底'),
        ('volume 1', '第1卷'),
        ('trending', '热门'),
        ('censored', '有码'),
        ('tit job', '乳交'),
        ('big ass', '丰臀'),
        ('hot mom', '火辣妈妈'),
        ('at home', '在家里'),
        ('hot sex', '火辣性爱'),
        ('sex toy', '成人玩具'),
        ('web cam', '摄像头'),
        ('rim job', '舔肛'),
        ('titfuck', '乳交'),
        ('assfuck', '肛交'),
        ('camgirl', '主播女孩'),
        ('workout', '健身'),
        ('upskirt', '裙底'),
        ('episode', '集'),
        ('chapter', '章'),
        ('popular', '受欢迎'),
        ('premium', '高级'),
        ('best of', '精选'),
        ('cum on', '射在'),
        ('webcam', '摄像头'),
        ('rimjob', '舔肛'),
        ('no bra', '没穿内衣'),
        ('behind', '幕后'),
        ('scenes', '花絮'),
        ('part 1', '第1部分'),
        ('part 2', '第2部分'),
        ('part 3', '第3部分'),
        ('volume', '卷'),
        ('leaked', '流出'),
        ('scene', '场景'),
        ('part1', '第1部分'),
        ('part2', '第2部分'),
        ('part3', '第3部分'),
        ('viral', '爆红'),
        ('leak', '流出'),
        ('bts', '幕后花絮'),
        ('vip', 'VIP'),
    )
    _WORDS = {
        'a': '', 'actor': '男演员', 'actress': '女演员', 'adorable': '可爱',
        'african': '非洲', 'after': '之后', 'afternoon': '下午', 'again': '再次',
        'agent': '经纪人', 'ai': 'AI', 'alien': '外星人', 'all': '全部',
        'already': '已经', 'also': '也', 'always': '总是', 'amateur': '素人',
        'amateurs': '素人们', 'amazing': '惊人', 'american': '美国', 'an': '',
        'anal': '肛交', 'and': '和', 'angel': '天使', 'angry': '生气',
        'animal': '动物', 'another': '另一个', 'answer': '回答', 'any': '任何',
        'apartment': '公寓', 'apple': '苹果', 'apron': '围裙', 'ar': 'AR',
        'arab': '阿拉伯', 'arabic': '阿拉伯', 'are': '是', 'arm': '手臂',
        'armpit': '腋下', 'arms': '手臂', 'aroused': '兴奋', 'artist': '艺术家',
        'as': '作为', 'asian': '亚洲', 'ask': '问', 'asmr': 'ASMR',
        'ass': '臀部', 'assistant': '助理', 'at': '在', 'athlete': '运动员',
        'athletic': '运动型', 'attractive': '迷人', 'aunt': '阿姨', 'autumn': '秋天',
        'babysitter': '保姆', 'back': '回来', 'bad': '坏', 'bald': '光头',
        'ballerina': '芭蕾舞者', 'balls': '睾丸', 'banana': '香蕉', 'bar': '酒吧',
        'barbie': '芭比', 'bartender': '调酒师', 'bath': '洗澡', 'bathing': '洗澡',
        'bathroom': '浴室', 'bbw': '丰满', 'bdsm': '调教', 'be': '是',
        'beach': '海滩', 'bear': '熊', 'beautiful': '漂亮', 'because': '因为',
        'bed': '床', 'bedroom': '卧室', 'bee': '蜜蜂', 'been': '是',
        'beer': '啤酒', 'before': '之前', 'begin': '开始', 'being': '是',
        'belly': '肚子', 'bending': '弯腰', 'best': '最佳', 'better': '更好',
        'between': '之间', 'big': '大', 'bike': '自行车', 'bikini': '比基尼',
        'bird': '鸟', 'birthday': '生日', 'bisexual': '双性恋', 'bitch': '婊子',
        'black': '黑人', 'blindfold': '眼罩', 'blond': '金发', 'blonde': '金发',
        'blouse': '女式衬衫', 'blowjob': '口交', 'blowjobs': '口交', 'blue': '蓝色',
        'boat': '船', 'body': '身体', 'bold': '大胆', 'bondage': '捆绑',
        'boob': '胸部', 'boobs': '胸部', 'boots': '靴子', 'booty': '臀部',
        'boss': '老板', 'bottom': '臀部', 'bottomless': '下身裸露', 'bounce': '上下动',
        'bouncing': '上下动', 'bound': '束缚', 'boy': '男孩', 'boyfriend': '男友',
        'boys': '男孩们', 'bra': '文胸', 'bracelet': '手镯', 'brave': '勇敢',
        'brazilian': '巴西', 'breast': '乳房', 'breastfeeding': '哺乳', 'breasts': '乳房',
        'bright': '明亮', 'british': '英国', 'brother': '兄弟', 'brown': '棕色',
        'brunette': '黑发', 'bunny': '兔子', 'burger': '汉堡', 'bus': '公交车',
        'busty': '丰胸', 'but': '但是', 'butt': '臀部', 'butter': '黄油',
        'butterfly': '蝴蝶', 'buttplug': '肛塞', 'by': '被', 'cafe': '咖啡馆',
        'cake': '蛋糕', 'came': '来了', 'camera': '相机', 'can': '能',
        'candle': '蜡烛', 'candy': '糖果', 'cap': '帽子', 'car': '车',
        'cat': '猫', 'celebrity': '名人', 'chain': '链子', 'chains': '链子',
        'chair': '椅子', 'cheerleader': '啦啦队员', 'cheese': '奶酪', 'chef': '厨师',
        'cherry': '樱桃', 'chest': '胸口', 'chinese': '中国', 'chocolate': '巧克力',
        'choke': '掐脖', 'choking': '掐脖', 'christmas': '圣诞节', 'chubby': '微胖',
        'classroom': '教室', 'cleaner': '清洁工', 'clinic': '诊所', 'clip': '片段',
        'clit': '阴蒂', 'close': '关上', 'closed': '关着', 'cloud': '云',
        'club': '俱乐部', 'coat': '外套', 'cock': '阴茎', 'coffee': '咖啡',
        'colombian': '哥伦比亚', 'colorful': '多彩', 'come': '来', 'comes': '来',
        'coming': '来了', 'complete': '完整', 'computer': '电脑', 'confident': '自信',
        'cookie': '饼干', 'cop': '警察', 'cosplay': '角色扮演', 'cosplayer': '角色扮演者',
        'costume': '服装', 'couch': '沙发', 'cougar': '熟女', 'could': '能',
        'couple': '情侣', 'couples': '情侣们', 'cousin': '表亲', 'cover': '覆盖',
        'covered': '覆盖', 'cowgirl': '女上位', 'crazy': '疯狂', 'cream': '奶油',
        'creampie': '中出', 'creampies': '中出', 'cry': '哭', 'crying': '哭泣',
        'cucumber': '黄瓜', 'cum': '精液', 'cumshot': '颜射', 'cumshots': '颜射',
        'curvy': '丰满', 'cute': '可爱', 'dad': '爸爸', 'daddy': '爸爸',
        'dance': '跳舞', 'dancer': '舞者', 'dancing': '跳舞', 'dark': '黑暗',
        'daughter': '女儿', 'day': '天', 'days': '天', 'deep': '深入',
        'deepthroat': '深喉', 'delivery': '外卖', 'desk': '书桌', 'devil': '恶魔',
        'dick': '阴茎', 'did': '做', 'different': '不同', 'dildo': '假阳具',
        'director': '导演', 'dirty': '下流', 'do': '做', 'doctor': '医生',
        'does': '做', 'dog': '狗', 'doggystyle': '后入', 'doll': '娃娃',
        'dominant': '支配', 'done': '做', 'door': '门', 'dream': '梦想',
        'dreaming': '做梦', 'dress': '连衣裙', 'drip': '滴', 'dripping': '滴',
        'driver': '司机', 'drool': '流口水', 'drooling': '流口水', 'dry': '干',
        'during': '期间', 'each': '每个', 'earrings': '耳环', 'earth': '大地',
        'ebony': '黑人', 'edited': '剪辑版', 'edition': '版', 'egg': '鸡蛋',
        'eggs': '鸡蛋', 'electrician': '电工', 'employee': '员工', 'end': '结束',
        'enhanced': '增强版', 'enormous': '巨大', 'entire': '整个', 'episodes': '集',
        'erotic': '情色', 'escort': '伴游', 'european': '欧洲', 'even': '甚至',
        'evening': '傍晚', 'ever': '曾经', 'every': '每个', 'excited': '兴奋',
        'extended': '加长版', 'eye': '眼睛', 'eyes': '眼睛', 'face': '脸',
        'facial': '颜射', 'facials': '颜射', 'fake': '假的', 'fall': '秋天',
        'fantasy': '幻想', 'far': '远', 'fast': '快速', 'fat': '胖',
        'father': '父亲', 'feet': '足', 'female': '女性', 'fetish': '恋物',
        'fhd': 'FHD', 'filipina': '菲律宾', 'fill': '填满', 'filled': '填满',
        'film': '影片', 'finger': '手指', 'fingered': '指交', 'fingering': '指交',
        'fingers': '手指', 'finish': '结束', 'fire': '火', 'fireman': '消防员',
        'firm': '紧实', 'first': '首次', 'fish': '鱼', 'fisting': '拳交',
        'fit': '健美', 'flat': '平胸', 'floor': '地板', 'flower': '花',
        'food': '食物', 'foot': '足', 'footjob': '足交', 'for': '给',
        'forest': '森林', 'foursome': '四人行', 'fox': '狐狸', 'free': '免费',
        'french': '法国', 'fresh': '新鲜', 'friend': '朋友', 'friends': '朋友们',
        'from': '来自', 'front': '前面', 'fruit': '水果', 'fuck': '做爱',
        'fucked': '做爱', 'fucking': '做爱', 'fucks': '做爱', 'full': '完整',
        'funny': '搞笑', 'gag': '作呕', 'gagged': '堵嘴', 'gagging': '作呕',
        'game': '游戏', 'gamer': '游戏玩家', 'games': '游戏', 'gangbang': '群交',
        'garden': '花园', 'gardener': '园丁', 'gay': '男同', 'gentle': '温柔',
        'german': '德国', 'get': '得到', 'gets': '得到', 'giant': '巨大',
        'ginger': '红发', 'girl': '女孩', 'girlfriend': '女友', 'girls': '女孩们',
        'give': '给', 'gives': '给', 'glasses': '眼镜', 'glossy': '光泽',
        'go': '去', 'goddess': '女神', 'goes': '去', 'gold': '金色',
        'good': '好', 'gorgeous': '绝美', 'got': '得到', 'grandma': '奶奶',
        'grandmother': '奶奶', 'granny': '老妇', 'grape': '葡萄', 'grass': '草',
        'gray': '灰色', 'great': '很棒', 'greek': '希腊', 'green': '绿色',
        'grey': '灰色', 'guy': '小伙', 'guys': '小伙们', 'gym': '健身房',
        'gymnast': '体操运动员', 'had': '有', 'hair': '头发', 'hairy': '多毛',
        'halloween': '万圣节', 'hand': '手', 'handcuffs': '手铐', 'handjob': '手交',
        'hands': '双手', 'happy': '开心', 'hard': '坚硬', 'hardcore': '激情',
        'harness': '束缚带', 'has': '有', 'hat': '帽子', 'have': '有',
        'having': '有', 'hd': 'HD', 'he': '他', 'heel': '高跟鞋',
        'heels': '高跟鞋', 'help': '帮助', 'helps': '帮助', 'her': '她的',
        'here': '这里', 'hidden': '隐藏', 'him': '他', 'hip': '臀部',
        'hips': '臀部', 'his': '他的', 'holiday': '假期', 'home': '家里',
        'homemade': '自拍', 'honey': '蜂蜜', 'hongkong': '香港', 'hooker': '妓女',
        'horny': '饥渴', 'horse': '马', 'hospital': '医院', 'hot': '火辣',
        'hotel': '酒店', 'hour': '小时', 'hours': '小时', 'house': '房子',
        'housekeeper': '管家', 'how': '如何', 'hrs': '小时', 'huge': '巨大',
        'husband': '老公', 'i': '我', 'ice': '冰', 'icecream': '冰淇淋',
        'ideal': '理想', 'idol': '偶像', 'if': '如果', 'in': '在',
        'incredible': '不可思议', 'indian': '印度', 'indonesian': '印尼', 'indoor': '室内',
        'indoors': '室内', 'influencer': '网红', 'inlaw': '姻亲', 'innocent': '清纯',
        'insane': '疯狂', 'insert': '插入', 'insertion': '插入', 'inside': '里面',
        'into': '进入', 'is': '是', 'island': '岛', 'it': '它',
        'italian': '意大利', 'its': '它的', 'jacket': '夹克', 'japanese': '日本',
        'jeans': '牛仔裤', 'jewelry': '首饰', 'just': '只是', 'keep': '保持',
        'keeps': '保持', 'kinky': '重口', 'kiss': '亲吻', 'kisses': '亲吻',
        'kissing': '亲吻', 'kitchen': '厨房', 'kitty': '小猫', 'kneeling': '跪着',
        'korean': '韩国', 'lactating': '哺乳', 'ladies': '女士们', 'lady': '女士',
        'lake': '湖', 'laptop': '笔记本电脑', 'last': '最后', 'latest': '最新',
        'latex': '乳胶', 'latin': '拉丁', 'latina': '拉丁', 'latino': '拉丁',
        'laugh': '笑', 'laughing': '大笑', 'learn': '学习', 'leather': '皮革',
        'leave': '离开', 'leg': '腿', 'leggings': '紧身裤', 'legs': '双腿',
        'lemon': '柠檬', 'lesbian': '女同', 'lesbians': '女同们', 'less': '更少',
        'let': '让', 'lets': '让', 'level': '等级', 'lick': '舔',
        'licking': '舔', 'licks': '舔', 'life': '生活', 'light': '光',
        'like': '喜欢', 'likes': '喜欢', 'lingerie': '内衣', 'lion': '狮子',
        'lips': '嘴唇', 'little': '小', 'living': '客厅', 'lonely': '孤单',
        'long': '长', 'look': '看', 'looking': '看', 'loose': '松弛',
        'lotion': '乳液', 'love': '爱', 'lovely': '可爱', 'lover': '情人',
        'lovers': '情人们', 'loves': '爱', 'loving': '爱', 'lying': '躺着',
        'made': '做', 'magic': '魔法', 'magical': '神奇', 'maid': '女仆',
        'make': '做', 'makes': '做', 'malaysian': '马来西亚', 'male': '男性',
        'mall': '商场', 'mama': '妈妈', 'man': '男人', 'mango': '芒果',
        'many': '很多', 'marathon': '马拉松', 'market': '市场', 'mask': '面具',
        'massage': '按摩', 'massaging': '按摩', 'massive': '巨大', 'masturbate': '自慰',
        'masturbating': '自慰', 'masturbation': '自慰', 'mature': '成熟', 'may': '可能',
        'me': '我', 'mechanic': '修理工', 'meet': '遇见', 'meeting': '见面',
        'meets': '遇见', 'melon': '瓜', 'men': '男人们', 'metal': '金属',
        'mexican': '墨西哥', 'midnight': '午夜', 'might': '可能', 'milf': '熟女',
        'milfs': '熟女们', 'milk': '牛奶', 'mins': '分钟', 'minute': '分钟',
        'minutes': '分钟', 'mirror': '镜子', 'missionary': '正常位', 'mistress': '情妇',
        'moan': '呻吟', 'moaning': '呻吟', 'moans': '呻吟', 'model': '模特',
        'models': '模特们', 'mom': '妈妈', 'moment': '时刻', 'mommy': '妈妈',
        'moon': '月亮', 'more': '更多', 'morning': '早上', 'most': '最',
        'mother': '母亲', 'motherinlaw': '岳母', 'motorcycle': '摩托车', 'mountain': '山',
        'mouth': '嘴', 'move': '动', 'moves': '动', 'movie': '影片',
        'movies': '影片', 'moving': '动', 'much': '很多', 'muscular': '肌肉',
        'must': '必须', 'my': '我的', 'naked': '裸体', 'nanny': '保姆',
        'nasty': '下流', 'natural': '天然', 'nature': '自然', 'naughty': '调皮',
        'navel': '肚脐', 'near': '附近', 'neck': '脖子', 'necklace': '项链',
        'need': '需要', 'needs': '需要', 'neighbor': '邻居', 'neighbour': '邻居',
        'never': '从不', 'new': '新', 'next': '下一个', 'night': '夜晚',
        'nipple': '乳头', 'nipples': '乳头', 'noodles': '面条', 'now': '现在',
        'nude': '裸体', 'nun': '修女', 'nurse': '护士', 'obedient': '听话',
        'ocean': '海洋', 'of': '的', 'office': '办公室', 'officer': '警官',
        'often': '经常', 'oil': '精油', 'oiled': '涂油', 'oily': '油亮',
        'old': '年长', 'older': '年长', 'on': '在', 'only': '只有',
        'onto': '到', 'open': '打开', 'opens': '打开', 'or': '或',
        'orange': '橙色', 'orgasm': '高潮', 'orgasms': '高潮', 'orgy': '群交',
        'other': '其他', 'our': '我们的', 'outdoor': '户外', 'outdoors': '户外',
        'outfit': '装扮', 'outside': '外面', 'over': '超过', 'paddle': '拍子',
        'panties': '内裤', 'pants': '裤子', 'panty': '内裤', 'pantyhose': '连裤袜',
        'park': '公园', 'partner': '伴侣', 'parts': '部分', 'patient': '病人',
        'peach': '桃子', 'penetrate': '插入', 'penetration': '插入', 'penis': '阴茎',
        'perfect': '完美', 'perky': '挺拔', 'persian': '波斯', 'petite': '娇小',
        'phone': '手机', 'photographer': '摄影师', 'pierced': '穿环', 'piercing': '穿环',
        'pineapple': '菠萝', 'pink': '粉色', 'pizza': '披萨', 'plane': '飞机',
        'plastic': '塑料', 'play': '玩', 'player': '玩家', 'playful': '俏皮',
        'playing': '玩', 'plays': '玩', 'plug': '肛塞', 'plumber': '水管工',
        'police': '警察', 'pool': '泳池', 'porn': '成人', 'pound': '猛干',
        'pounding': '猛干', 'pov': '第一视角', 'pregnant': '孕妇', 'pretty': '漂亮',
        'priest': '神父', 'princess': '公主', 'private': '私密', 'prostitute': '妓女',
        'public': '公开', 'pulse': '脉动', 'pulsing': '脉动', 'puppy': '小狗',
        'pure': '纯洁', 'purple': '紫色', 'pussy': '下体', 'put': '放',
        'puts': '放', 'queen': '女王', 'quick': '快速', 'quickie': '速战速决',
        'rain': '雨', 'ramen': '拉面', 'rare': '罕见', 'real': '真实',
        'really': '真的', 'recent': '最近', 'red': '红色', 'redhead': '红发',
        'remastered': '修复版', 'restaurant': '餐厅', 'restored': '修复版', 'return': '回来',
        'reverse': '反向', 'ride': '骑乘', 'rides': '骑乘', 'riding': '骑乘',
        'ring': '戒指', 'river': '河', 'robot': '机器人', 'roleplay': '角色扮演',
        'room': '房间', 'roommate': '室友', 'rope': '绳子', 'rose': '玫瑰',
        'rough': '粗暴', 'round': '回合', 'rounds': '回合', 'rub': '摩擦',
        'rubber': '橡胶', 'rubbing': '摩擦', 'russian': '俄罗斯', 'sad': '伤心',
        'saggy': '下垂', 'same': '相同', 'sauna': '桑拿', 'say': '说',
        'says': '说', 'school': '学校', 'scream': '尖叫', 'screaming': '尖叫',
        'sea': '海', 'season': '季', 'second': '秒', 'seconds': '秒',
        'secret': '秘密', 'secretary': '秘书', 'seductive': '诱惑', 'see': '看',
        'sensual': '性感', 'series': '系列', 'session': '场次', 'set': '设置',
        'sex': '性爱', 'sexy': '性感', 'shadow': '影子', 'shake': '抖动',
        'shaking': '抖动', 'shallow': '浅', 'shaved': '光滑', 'she': '她',
        'shiny': '闪亮', 'shirt': '衬衫', 'shoes': '鞋子', 'shop': '商店',
        'short': '矮小', 'shorts': '短裤', 'should': '应该', 'shoulder': '肩膀',
        'show': '展示', 'shower': '淋浴', 'showering': '淋浴', 'showing': '展示',
        'shows': '展示', 'shy': '害羞', 'silky': '丝滑', 'silver': '银色',
        'since': '自从', 'sing': '唱歌', 'singapore': '新加坡', 'singer': '歌手',
        'singing': '唱歌', 'sister': '姐妹', 'sisterinlaw': '小姨子', 'sisters': '姐妹们',
        'sitting': '坐着', 'skin': '皮肤', 'skinny': '苗条', 'skirt': '裙子',
        'sky': '天空', 'slap': '拍打', 'slapping': '拍打', 'sleep': '睡觉',
        'sleeping': '睡觉', 'slim': '苗条', 'slow': '缓慢', 'slut': '荡妇',
        'small': '小', 'smile': '微笑', 'smiling': '微笑', 'smooth': '光滑',
        'snake': '蛇', 'snow': '雪', 'so': '这么', 'soak': '浸湿',
        'soaked': '浸湿', 'sock': '袜子', 'socks': '袜子', 'sofa': '沙发',
        'soft': '柔软', 'soldier': '士兵', 'some': '一些', 'sometimes': '有时',
        'son': '儿子', 'spa': '水疗', 'spanish': '西班牙', 'spank': '打屁股',
        'spanking': '打屁股', 'speak': '说话', 'speaking': '说话', 'special': '特别',
        'sperm': '精液', 'spit': '吐口水', 'spitting': '吐口水', 'spring': '春天',
        'squirt': '潮吹', 'squirting': '潮吹', 'squirts': '潮吹', 'stage': '阶段',
        'standing': '站立', 'star': '明星', 'stars': '明星们', 'start': '开始',
        'starts': '开始', 'stay': '停留', 'staying': '停留', 'step': '继',
        'stepbrother': '继兄', 'stepdad': '继父', 'stepdaughter': '继女', 'stepfather': '继父',
        'stepmom': '继母', 'stepmoms': '继母们', 'stepmother': '继母', 'stepsister': '继妹',
        'stepsisters': '继妹们', 'stepson': '继子', 'still': '仍然', 'stocking': '丝袜',
        'stockings': '丝袜', 'stomach': '肚子', 'stop': '停', 'store': '商店',
        'strap': '绑带', 'strapon': '穿戴式假阳具', 'strawberry': '草莓', 'streamer': '主播',
        'street': '街道', 'strip': '脱衣', 'stripper': '脱衣舞娘', 'stripping': '脱衣',
        'stroke': '抚弄', 'stroking': '抚弄', 'student': '学生', 'study': '学习',
        'stunning': '惊艳', 'submissive': '顺从', 'suck': '吸吮', 'sucking': '吸吮',
        'sucks': '吸吮', 'summer': '夏天', 'sun': '太阳', 'sushi': '寿司',
        'swallow': '吞咽', 'swallowing': '吞咽', 'swallows': '吞咽', 'sweater': '毛衣',
        'sweet': '甜美', 'swim': '游泳', 'swimming': '游泳', 'swimsuit': '泳装',
        'swimwear': '泳装', 'table': '桌子', 'taiwan': '台湾', 'take': '拿',
        'takes': '拿', 'talk': '说话', 'talking': '说话', 'tall': '高挑',
        'tattoo': '纹身', 'tattooed': '有纹身', 'taxi': '出租车', 'tea': '茶',
        'teach': '教', 'teacher': '老师', 'teaching': '教', 'tell': '告诉',
        'thai': '泰国', 'than': '比', 'that': '那个', 'the': '',
        'their': '他们的', 'them': '他们', 'then': '然后', 'there': '那里',
        'these': '这些', 'they': '他们', 'thick': '丰满', 'thigh': '大腿',
        'thighs': '大腿', 'thin': '细', 'third': '第三', 'this': '这个',
        'thong': '丁字裤', 'those': '那些', 'threesome': '三人行', 'throat': '喉咙',
        'throb': '跳动', 'throbbing': '跳动', 'thrust': '抽插', 'thrusting': '抽插',
        'tied': '绑住', 'tiger': '老虎', 'tight': '紧致', 'time': '时间',
        'times': '次', 'timid': '胆小', 'tiny': '小巧', 'tit': '胸部',
        'tits': '胸部', 'to': '到', 'today': '今天', 'toe': '脚趾',
        'toes': '脚趾', 'tomorrow': '明天', 'tongue': '舌头', 'too': '太',
        'top': '顶级', 'topless': '上身裸露', 'touch': '抚摸', 'touches': '抚摸',
        'touching': '抚摸', 'toy': '玩具', 'toys': '玩具', 'train': '火车',
        'tree': '树', 'tremble': '颤抖', 'trembling': '颤抖', 'tries': '尝试',
        'true': '真实', 'try': '尝试', 'trying': '尝试', 'tshirt': 'T恤',
        'turkish': '土耳其', 'turn': '转', 'turns': '转', 'tv': '电视',
        'uhd': 'UHD', 'ukrainian': '乌克兰', 'uncle': '叔叔', 'uncut': '未删减',
        'under': '在下面', 'underwear': '内衣裤', 'undress': '脱衣', 'undressing': '脱衣',
        'uniform': '制服', 'unique': '独特', 'until': '直到', 'upon': '在',
        'upscaled': '高清修复', 'us': '我们', 'usually': '通常', 'vacation': '假期',
        'vagina': '阴道', 'valentine': '情人节', 'vampire': '吸血鬼', 'velvet': '天鹅绒',
        'version': '版本', 'very': '非常', 'vibrator': '按摩棒', 'vibrators': '按摩棒',
        'video': '视频', 'videos': '视频', 'vietnamese': '越南', 'visit': '拜访',
        'visiting': '拜访', 'vr': 'VR', 'waist': '腰', 'wait': '等',
        'waiter': '服务员', 'waiting': '等待', 'waitress': '女服务员', 'wake': '醒来',
        'waking': '醒来', 'wall': '墙', 'wand': '按摩棒', 'want': '想要',
        'wants': '想要', 'was': '是', 'watch': '看', 'watching': '看',
        'water': '水', 'wax': '蜡', 'we': '我们', 'weekend': '周末',
        'were': '是', 'wet': '湿润', 'what': '什么', 'when': '当',
        'where': '哪里', 'which': '哪个', 'while': '当', 'whip': '鞭子',
        'white': '白人', 'who': '谁', 'whore': '妓女', 'whose': '谁的',
        'why': '为什么', 'wide': '宽', 'wife': '人妻', 'wig': '假发',
        'wild': '狂野', 'will': '会', 'wind': '风', 'window': '窗户',
        'wine': '葡萄酒', 'winter': '冬天', 'witch': '女巫', 'with': '与',
        'without': '没有', 'wives': '人妻们', 'wolf': '狼', 'woman': '女人',
        'women': '女人们', 'work': '工作', 'working': '工作', 'worst': '最差',
        'would': '会', 'yacht': '游艇', 'yellow': '黄色', 'yesterday': '昨天',
        'yet': '还', 'you': '你', 'young': '年轻', 'younger': '更年轻',
        'your': '你的', 'zombie': '僵尸',
    }

    # 俄语标题词典（锁定镜像 xv-ru.com 返回俄语标题，同样离线译）
    _RU_PHRASES = (
        ('двойным проникновением', '双插'),
        ('двойное проникновение', '双插'),
        ('потерянной навигации', '迷路'),
        ('вечер воссоединения', '重聚之夜'),
        ('сексуальная девушка', '性感女孩'),
        ('сексуальная женщина', '性感女人'),
        ('режиссерская версия', '导演剪辑版'),
        ('режиссёрская версия', '导演剪辑版'),
        ('огромными сиськами', '巨乳'),
        ('эротический массаж', '情色按摩'),
        ('чувственный массаж', '情色按摩'),
        ('расширенная версия', '加长版'),
        ('занимается сексом', '做爱'),
        ('занимаются сексом', '做爱'),
        ('занималась сексом', '做爱'),
        ('заниматься сексом', '做爱'),
        ('любительский секс', '素人性爱'),
        ('большими сиськами', '巨乳'),
        ('офисная работница', '办公室女职员'),
        ('домашняя фантазия', '居家幻想'),
        ('азиатская девушка', '亚洲女孩'),
        ('корейская девушка', '韩国女孩'),
        ('китайская девушка', '中国女孩'),
        ('индийская девушка', '印度女孩'),
        ('сексуальная милфа', '性感熟女'),
        ('грязные разговоры', '淫语'),
        ('сгенерировано ии', 'AI生成'),
        ('семьи художников', '艺术家家庭'),
        ('красивая девушка', '漂亮女孩'),
        ('японская девушка', '日本女孩'),
        ('арабская девушка', '阿拉伯女孩'),
        ('сексуальная жена', '性感人妻'),
        ('сексуальная мама', '性感妈妈'),
        ('красивая женщина', '漂亮女人'),
        ('танец на коленях', '膝上舞'),
        ('высокое качество', '高清'),
        ('лесбийский секс', '女同性爱'),
        ('огромные сиськи', '巨乳'),
        ('большая задница', '丰臀'),
        ('кончает на лицо', '颜射'),
        ('горячая девушка', '火辣女孩'),
        ('молодая девушка', '年轻女孩'),
        ('русская девушка', '俄罗斯女孩'),
        ('молодая женщина', '年轻女人'),
        ('телефонный секс', '电话性爱'),
        ('сводная сестра', '继妹'),
        ('сводной сестры', '继妹'),
        ('сводную сестру', '继妹'),
        ('страстный секс', '激情性爱'),
        ('групповой секс', '群交'),
        ('большие сиськи', '巨乳'),
        ('кончает внутрь', '内射'),
        ('кончил на лицо', '颜射'),
        ('глубокий минет', '深喉'),
        ('зрелая женщина', '成熟女人'),
        ('анальный секс', '肛交'),
        ('оральный секс', '口交'),
        ('домашний секс', '居家性爱'),
        ('большая грудь', '巨乳'),
        ('пышной грудью', '丰满胸部'),
        ('огромный член', '巨大阴茎'),
        ('кончает в рот', '口爆'),
        ('кончил внутрь', '内射'),
        ('сделала минет', '口交'),
        ('история любви', '爱情故事'),
        ('горячая милфа', '火辣熟女'),
        ('массаж маслом', '精油按摩'),
        ('полная версия', '完整版'),
        ('сводный брат', '继兄'),
        ('жесткий секс', '激烈性爱'),
        ('жёсткий секс', '激烈性爱'),
        ('горячий секс', '火辣性爱'),
        ('пышная грудь', '丰满胸部'),
        ('большой член', '大阴茎'),
        ('кончил в рот', '口爆'),
        ('сперму в рот', '口爆'),
        ('сперма в рот', '口爆'),
        ('делает минет', '口交'),
        ('в первый раз', '第一次'),
        ('офисная леди', '办公室女郎'),
        ('полное видео', '完整视频'),
        ('лучшее видео', '最佳视频'),
        ('горячая жена', '火辣人妻'),
        ('горячая мама', '火辣妈妈'),
        ('без цензуры', '无码'),
        ('перекресток', '十字路口'),
        ('перекрёсток', '十字路口'),
        ('прямо рядом', '就在旁边'),
        ('без цензуры', '无码'),
        ('новое видео', '新视频'),
        ('в гостинице', '在酒店'),
        ('в спортзале', '在健身房'),
        ('прямой эфир', '直播'),
        ('hd качество', '高清'),
        ('4k качество', '4K'),
        ('за кулисами', '幕后花絮'),
        ('все в одном', '全合集'),
        ('всё в одном', '全合集'),
        ('первый раз', '第一次'),
        ('с цензурой', '有码'),
        ('в бассейне', '在泳池'),
        ('в самолете', '在飞机上'),
        ('в самолёте', '在飞机上'),
        ('в больнице', '在医院'),
        ('на массаже', '按摩时'),
        ('веб камера', '摄像头'),
        ('веб-камера', '摄像头'),
        ('компиляция', '合集'),
        ('вчетвером', '四人行'),
        ('в спальне', '在卧室'),
        ('коллекция', '合集'),
        ('лучшее из', '精选'),
        ('в начале', '开头'),
        ('в ванной', '在浴室'),
        ('на кухне', '在厨房'),
        ('на пляже', '在海滩'),
        ('на улице', '在街上'),
        ('в машине', '在车里'),
        ('в поезде', '在火车上'),
        ('стриптиз', '脱衣舞'),
        ('эпизод 1', '第1集'),
        ('эпизод 2', '第2集'),
        ('эпизод 3', '第3集'),
        ('в итоге', '最终'),
        ('в конце', '结尾'),
        ('к концу', '到结尾'),
        ('в офисе', '在办公室'),
        ('в отеле', '在酒店'),
        ('в парке', '在公园'),
        ('в школе', '在学校'),
        ('в клубе', '在俱乐部'),
        ('сборник', '合集'),
        ('часть 1', '第1部分'),
        ('часть 2', '第2部分'),
        ('часть 3', '第3部分'),
        ('серия 1', '第1集'),
        ('серия 2', '第2集'),
        ('втроем', '三人行'),
        ('втроём', '三人行'),
        ('в душе', '在浴室'),
        ('в лесу', '在森林'),
        ('в саду', '在花园'),
        ('в баре', '在酒吧'),
        ('онлайн', '在线'),
        ('дома', '在家里'),
        ('в hd', 'HD'),
    )
    _RU_WORDS = {
        'а': '而', 'ааа': '啊', 'автобус': '公交车', 'агент': '经纪人',
        'азиатка': '亚洲女孩', 'азиатки': '亚洲女孩', 'азиатская': '亚洲', 'азиатский': '亚洲',
        'актер': '男演员', 'актриса': '女演员', 'актёр': '男演员', 'американка': '美国女孩',
        'американская': '美国', 'анал': '肛交', 'анальная': '肛交', 'анальный': '肛交',
        'ангел': '天使', 'анимация': '动画', 'аниме': '动漫', 'арабка': '阿拉伯女孩',
        'арабская': '阿拉伯', 'африканка': '非洲女孩', 'африканская': '非洲', 'ах': '啊',
        'бабочка': '蝴蝶', 'бабушка': '奶奶', 'бабушки': '奶奶', 'балерина': '芭蕾舞者',
        'банан': '香蕉', 'бар': '酒吧', 'баре': '酒吧', 'бармен': '调酒师',
        'бассейн': '泳池', 'бассейне': '泳池', 'бдсм': '调教', 'бег': '跑步',
        'бедра': '大腿', 'бедрами': '大腿', 'бедро': '大腿', 'без': '没有',
        'безумная': '疯狂', 'белая': '白人', 'белый': '白人', 'белье': '内衣',
        'бельё': '内衣', 'беременная': '孕妇', 'беременные': '孕妇', 'беседа': '谈话',
        'бесплатная': '免费', 'бесплатно': '免费', 'бесплатный': '免费', 'бикини': '比基尼',
        'бисексуальная': '双性恋', 'близко': '近', 'блогер': '博主', 'блогерша': '女博主',
        'блонд': '金发', 'блондинка': '金发', 'блондинки': '金发', 'блузка': '女式衬衫',
        'богиня': '女神', 'больница': '医院', 'больнице': '医院', 'большая': '大',
        'больше': '更多', 'большие': '大', 'большими': '大', 'большого': '大',
        'большой': '大', 'большую': '大', 'бондаж': '捆绑', 'босс': '老板',
        'бразильская': '巴西', 'бразильянка': '巴西女孩', 'браслет': '手镯', 'брат': '兄弟',
        'брата': '兄弟', 'британская': '英国', 'бритая': '光滑', 'бритый': '光滑',
        'брюнетка': '黑发', 'будет': '会', 'будут': '会', 'бургер': '汉堡',
        'был': '是', 'была': '是', 'были': '是', 'было': '是',
        'быстро': '快速', 'быстрый': '快速', 'бюстгальтер': '文胸', 'в': '在',
        'вагина': '阴道', 'вагинальный': '阴道', 'вагину': '阴道', 'вагины': '阴道',
        'вагон': '车厢', 'вагона': '车厢', 'вам': '你们', 'вампир': '吸血鬼',
        'ванна': '洗澡', 'ванная': '浴室', 'ванной': '浴室', 'вас': '你们',
        'вау': '哇', 'ваш': '你们的', 'вдвоем': '两人', 'вдвоём': '两人',
        'ведьма': '女巫', 'везде': '到处', 'великолепная': '绝美', 'велосипед': '自行车',
        'веревка': '绳子', 'вернулась': '回来', 'вернулся': '回来', 'верёвка': '绳子',
        'веселая': '开心', 'весна': '春天', 'весь': '整个', 'весёлая': '开心',
        'ветер': '风', 'вечер': '傍晚', 'вечером': '傍晚', 'вещи': '东西',
        'вещь': '东西', 'вибратор': '按摩棒', 'вибраторы': '按摩棒', 'видео': '视频',
        'видеоролик': '视频', 'видеоролика': '视频', 'видит': '看', 'вино': '葡萄酒',
        'виртуальная': '虚拟', 'виртуальный': '虚拟', 'вместе': '一起', 'вместо': '代替',
        'внимание': '注意', 'внимания': '注意', 'внутри': '里面', 'во': '在',
        'во время': '期间', 'вода': '水', 'водитель': '司机', 'воды': '水',
        'возбужденная': '兴奋', 'возбужденный': '兴奋', 'возбуждённая': '兴奋', 'возвращается': '回来',
        'волк': '狼', 'волосами': '头发', 'волосатая': '多毛', 'волосатый': '多毛',
        'волосы': '头发', 'вопрос': '问题', 'вопросы': '问题', 'воск': '蜡',
        'врач': '医生', 'времени': '时间', 'время': '时间', 'все': '全部',
        'всегда': '总是', 'встретил': '遇见', 'встретила': '遇见', 'встречает': '遇见',
        'вся': '全部', 'всё': '全部', 'вторая': '第二', 'второй': '第二',
        'вчера': '昨天', 'вы': '你们', 'выебал': '做爱', 'выебала': '做爱',
        'высокая': '高挑', 'высокий': '高挑', 'выходные': '周末', 'вьетнамская': '越南',
        'где': '哪里', 'гей': '男同', 'гигантский': '巨大', 'гимнастка': '体操运动员',
        'гладит': '抚摸', 'гладкая': '光滑', 'гладкий': '光滑', 'глаз': '眼睛',
        'глаза': '眼睛', 'глотает': '吞咽', 'глотание': '吞咽', 'глотать': '吞咽',
        'глубокая': '深', 'глубокий': '深', 'глубокое': '深', 'говорит': '说',
        'год': '年', 'года': '年', 'голая': '裸体', 'голые': '裸体',
        'голый': '裸体', 'гора': '山', 'горло': '喉咙', 'горничная': '女仆',
        'горничной': '女仆', 'город': '城市', 'города': '城市', 'горы': '山',
        'горячая': '火辣', 'горячие': '火辣', 'горячий': '火辣', 'гостиная': '客厅',
        'гостиница': '酒店', 'греческая': '希腊', 'грубая': '粗暴', 'грубый': '粗暴',
        'грудастая': '丰胸', 'груди': '胸部', 'грудь': '胸部', 'грудью': '胸部',
        'групповой': '群交', 'грустная': '伤心', 'губы': '嘴唇', 'да': '是',
        'давай': '来吧', 'давайте': '来吧', 'даже': '甚至', 'далеко': '远',
        'дама': '女士', 'два': '二', 'две': '二', 'двери': '门',
        'дверь': '门', 'девушек': '女孩们', 'девушка': '女孩', 'девушки': '女孩',
        'девушку': '女孩', 'действительно': '真的', 'дела': '事情', 'делает': '做',
        'делают': '做', 'дело': '事情', 'день': '天', 'день рождения': '生日',
        'деревня': '村庄', 'дерево': '树', 'джинсы': '牛仔裤', 'диван': '沙发',
        'диване': '沙发', 'дикая': '狂野', 'дилдо': '假阳具', 'длинная': '长',
        'длинные': '长', 'длинный': '长', 'для': '给', 'дня': '天',
        'до': '到', 'дождь': '雨', 'доктор': '医生', 'должен': '应该',
        'должна': '应该', 'дом': '房子', 'домашнее': '居家', 'домашние': '居家',
        'домашний': '居家', 'домашняя': '居家', 'доминирующая': '支配', 'домохозяйка': '家庭主妇',
        'домохозяйки': '家庭主妇', 'дорога': '路', 'дороги': '路', 'дочери': '女儿',
        'дочь': '女儿', 'дрочит': '自慰', 'дрочка': '自慰', 'друг': '朋友',
        'другая': '其他', 'другие': '其他', 'другим': '其他', 'другой': '其他',
        'друзей': '朋友们', 'друзья': '朋友们', 'душ': '淋浴', 'душе': '淋浴',
        'дьявол': '恶魔', 'дядя': '叔叔', 'ебать': '做爱', 'ебет': '做爱',
        'ебут': '做爱', 'ебёт': '做爱', 'европейская': '欧洲', 'его': '他的',
        'еда': '食物', 'единственная': '唯一的', 'единственный': '唯一的', 'единственным': '唯一的',
        'ее': '她的', 'ей': '她', 'ему': '他', 'если': '如果',
        'есть': '有', 'еще': '还', 'ещё': '还', 'её': '她的',
        'жаждущая': '渴望', 'жаждущий': '渴望', 'ждет': '等', 'ждут': '等',
        'ждёт': '等', 'желтый': '黄色', 'жена': '人妻', 'жених': '新郎',
        'жену': '人妻', 'женщин': '女人们', 'женщина': '女人', 'женщину': '女人',
        'женщины': '女人', 'жены': '人妻', 'жесткая': '激烈', 'жесткий': '激烈',
        'жестко': '激烈', 'живот': '肚子', 'животное': '动物', 'жизни': '生活',
        'жизнь': '生活', 'жопа': '臀部', 'жёлтый': '黄色', 'жёсткий': '激烈',
        'жёстко': '激烈', 'за': '在后面', 'завтра': '明天', 'задница': '臀部',
        'задницей': '臀部', 'задницу': '臀部', 'зайка': '兔子', 'заканчивается': '结束',
        'заканчиваются': '结束', 'закрывает': '关上', 'закрыла': '关上', 'занимается': '做',
        'занималась': '做', 'занимался': '做', 'занимаются': '做', 'запер': '锁住',
        'заперла': '锁住', 'записи': '录像', 'запись': '录像', 'запретная': '禁忌',
        'запретный': '禁忌', 'заслугам': '应得', 'застенчивая': '害羞', 'звезда': '明星',
        'звезды': '明星们', 'здесь': '这里', 'здорово': '太棒了', 'зеленый': '绿色',
        'зелёный': '绿色', 'земля': '大地', 'зеркало': '镜子', 'зима': '冬天',
        'змея': '蛇', 'знакомится': '结识', 'знаменитость': '名人', 'золотой': '金色',
        'зомби': '僵尸', 'зрелая': '成熟', 'зрелые': '成熟', 'зрелый': '成熟',
        'и': '和', 'игр': '游戏', 'игра': '游戏', 'играет': '玩',
        'играют': '玩', 'игривая': '俏皮', 'игрок': '玩家', 'игру': '游戏',
        'игрушка': '玩具', 'игрушки': '玩具', 'игры': '游戏', 'идеальная': '完美',
        'идеальный': '完美', 'идет': '去', 'идут': '去', 'идёт': '去',
        'из': '从', 'измена': '出轨', 'изменил': '出轨', 'изменила': '出轨',
        'изменяет': '出轨', 'ии': 'AI', 'или': '或', 'индианка': '印度女孩',
        'индийская': '印度', 'иногда': '有时', 'интеллект': '智能', 'интервью': '采访',
        'искусственный': '人工', 'испанская': '西班牙', 'истина': '真相', 'истории': '故事',
        'история': '故事', 'итальянская': '意大利', 'итог': '结果', 'итоге': '结果',
        'их': '他们的', 'йога': '瑜伽', 'к': '到', 'каблуках': '高跟鞋',
        'каблуки': '高跟鞋', 'каждая': '每个', 'каждый': '每个', 'как': '如何',
        'какая': '什么样的', 'какой': '什么样的', 'камера': '相机', 'камеры': '相机',
        'камшот': '颜射', 'камшота': '颜射', 'камшотом': '颜射', 'картина': '画',
        'кастинг': '试镜', 'кафе': '咖啡馆', 'квартира': '公寓', 'кепка': '帽子',
        'киска': '下体', 'киску': '下体', 'китайская': '中国', 'китайский': '中国',
        'китаянка': '中国女孩', 'китаянки': '中国女孩', 'класс': '教室', 'клиника': '诊所',
        'клип': '片段', 'клуб': '俱乐部', 'клубе': '俱乐部', 'клубника': '草莓',
        'ко': '到', 'когда': '当', 'кожа': '皮肤', 'кожи': '皮肤',
        'колготки': '连裤袜', 'коллега': '同事', 'коллеги': '同事', 'кольцо': '戒指',
        'комикс': '漫画', 'комната': '房间', 'комнаты': '房间', 'компьютер': '电脑',
        'кондуктор': '列车员', 'конец': '结尾', 'конфета': '糖果', 'концу': '结尾',
        'кончает': '射精', 'кончают': '射精', 'кончил': '射精', 'кончила': '高潮',
        'коп': '警察', 'корейская': '韩国', 'корейский': '韩国', 'кореянка': '韩国女孩',
        'коричневый': '棕色', 'кормящая': '哺乳', 'королева': '女王', 'костюм': '服装',
        'кот': '猫', 'котенок': '小猫', 'которая': '哪个', 'которой': '哪个',
        'которые': '哪些', 'который': '哪个', 'котёнок': '小猫', 'кофе': '咖啡',
        'кошка': '猫', 'красивая': '漂亮', 'красивый': '漂亮', 'красная': '红色',
        'красный': '红色', 'красотка': '美女', 'красотки': '美女', 'крем': '奶油',
        'кремпаем': '中出', 'кремпай': '中出', 'кровати': '床', 'кровать': '床',
        'кролик': '兔子', 'круглая': '圆润', 'круглый': '圆润', 'круто': '酷',
        'кто': '谁', 'куда': '去哪里', 'кукла': '娃娃', 'купальник': '泳装',
        'купание': '洗澡', 'куртка': '夹克', 'курьер': '快递员', 'кухне': '厨房',
        'кухня': '厨房', 'лактация': '哺乳', 'латина': '拉丁', 'латино': '拉丁',
        'лев': '狮子', 'леггинсы': '紧身裤', 'лед': '冰', 'леди': '女士',
        'лес': '森林', 'лесби': '女同', 'лесбиянка': '女同', 'лесбиянки': '女同',
        'лесу': '森林', 'лет': '年', 'лето': '夏天', 'лижет': '舔',
        'лижут': '舔', 'лизать': '舔', 'лиса': '狐狸', 'лифчик': '文胸',
        'лица': '脸', 'лицо': '脸', 'лишь': '只有', 'лодка': '船',
        'ложь': '谎言', 'лосьон': '乳液', 'лошадь': '马', 'луна': '月亮',
        'лучшая': '最佳', 'лучшие': '最佳', 'лучший': '最佳', 'лысый': '光头',
        'любая': '任何', 'любви': '爱', 'любит': '喜欢', 'любитель': '素人',
        'любительская': '素人', 'любительские': '素人', 'любительский': '素人', 'любительском': '素人',
        'любовь': '爱', 'любой': '任何', 'любят': '喜欢', 'лёд': '冰',
        'магазин': '商店', 'магазине': '商店', 'маленькая': '小', 'маленькие': '小',
        'маленький': '小', 'мальчик': '男孩', 'мальчики': '男孩们', 'мама': '妈妈',
        'мамой': '妈妈', 'маму': '妈妈', 'мамы': '妈妈', 'манга': '漫画',
        'маска': '面具', 'масло': '精油', 'маслом': '精油', 'массаж': '按摩',
        'массажа': '按摩', 'массажистка': '按摩师', 'мастурбация': '自慰', 'мастурбирует': '自慰',
        'матери': '母亲', 'мать': '母亲', 'мачеха': '继母', 'мачехи': '继母',
        'мачеху': '继母', 'машина': '车', 'машине': '车', 'машину': '车',
        'мед': '蜂蜜', 'медведь': '熊', 'медленно': '缓慢', 'медленный': '缓慢',
        'медовый': '蜜月', 'медсестра': '护士', 'медсестры': '护士', 'между': '之间',
        'мексиканская': '墨西哥', 'мелкая': '浅', 'меньше': '更少', 'меня': '我',
        'места': '地方', 'место': '地方', 'месяц': '月', 'месяца': '月',
        'месяцев': '月', 'метод': '方法', 'механик': '修理工', 'мечта': '梦想',
        'милая': '可爱', 'милф': '熟女', 'милфа': '熟女', 'милфы': '熟女们',
        'милый': '可爱', 'мин': '分钟', 'минет': '口交', 'минета': '口交',
        'миниатюрная': '娇小', 'миниатюрный': '娇小', 'минут': '分钟', 'минута': '分钟',
        'минуты': '分钟', 'мир': '世界', 'мира': '世界', 'ммм': '嗯',
        'мне': '我', 'многие': '很多', 'много': '很多', 'мог': '能',
        'могла': '能', 'могут': '能', 'модели': '模特', 'модель': '模特',
        'моей': '我的', 'может': '能', 'можно': '可以', 'мои': '我的',
        'мой': '我的', 'мокрая': '湿润', 'мокрый': '湿润', 'молодая': '年轻',
        'молодой': '年轻', 'молодые': '年轻', 'молоко': '牛奶', 'момент': '时刻',
        'монахиня': '修女', 'море': '海', 'мороженое': '冰淇淋', 'мотоцикл': '摩托车',
        'мою': '我的', 'моя': '我的', 'муж': '老公', 'мужа': '老公',
        'мужского': '男性', 'мужской': '男性', 'мужчина': '男人', 'мужчинами': '男人们',
        'мужчины': '男人', 'мультфильм': '动画', 'мускулистый': '肌肉', 'мы': '我们',
        'мягкая': '柔软', 'мягкий': '柔软', 'мёд': '蜂蜜', 'на': '在',
        'навигации': '导航', 'навигация': '导航', 'над': '在上面', 'надо': '需要',
        'нам': '我们', 'наполнила': '填满', 'наполнили': '填满', 'наручники': '手铐',
        'наряд': '装扮', 'нас': '我们', 'настоящая': '真实', 'настоящий': '真实',
        'натуральная': '天然', 'натуральные': '天然', 'натуральными': '天然', 'находит': '找到',
        'началась': '开始', 'начале': '开头', 'начало': '开头', 'начался': '开始',
        'начальник': '老板', 'начинает': '开始', 'наш': '我们的', 'наша': '我们的',
        'нашел': '找到', 'нашла': '找到', 'нашёл': '找到', 'не': '不',
        'небо': '天空', 'невероятная': '不可思议', 'невеста': '新娘', 'невинная': '清纯',
        'недели': '周', 'неделя': '周', 'нежная': '温柔', 'нежный': '温柔',
        'нейросеть': 'AI', 'некоторые': '一些', 'нельзя': '不可以', 'немецкая': '德国',
        'нет': '没有', 'нигде': ' nowhere', 'низкая': '矮小', 'никогда': '从不',
        'но': '但是', 'новая': '新', 'новые': '新', 'новый': '新',
        'нога': '腿', 'ноги': '双腿', 'ногу': '腿', 'ножки': '小脚',
        'носки': '袜子', 'ноутбук': '笔记本电脑', 'ночи': '夜晚', 'ночь': '夜晚',
        'нравится': '喜欢', 'нуждается': '需要', 'нуждаются': '需要', 'нужно': '需要',
        'няня': '保姆', 'о': '关于', 'об': '关于', 'облако': '云',
        'область': '地区', 'обнаженная': '裸体', 'обнаженный': '裸体', 'обнажённая': '裸体',
        'обожает': '热爱', 'обучение': '教学', 'обычно': '通常', 'огонь': '火',
        'огромная': '巨大', 'огромного': '巨大', 'огромные': '巨大', 'огромный': '巨大',
        'огромными': '巨大', 'огурец': '黄瓜', 'один': '一个', 'одинокая': '孤单',
        'одна': '一个', 'одно': '一个', 'одного': '一个', 'одной': '一个',
        'одному': '一个', 'ожерелье': '项链', 'озеро': '湖', 'ой': '哎呀',
        'ок': '好', 'океан': '海洋', 'окна': '窗户', 'окно': '窗户',
        'около': '附近', 'он': '他', 'она': '她', 'они': '他们',
        'опыт': '经验', 'опыта': '经验', 'опять': '再次', 'оральный': '口交',
        'оранжевый': '橙色', 'оргазм': '高潮', 'оргазма': '高潮', 'оргазмов': '高潮',
        'оргазмы': '高潮', 'оргии': '群交', 'оргия': '群交', 'осень': '秋天',
        'особенная': '特别', 'остается': '保持', 'осталась': '留下', 'остался': '留下',
        'остаётся': '保持', 'остров': '岛', 'от': '来自', 'ответ': '回答',
        'ответы': '回答', 'отвечает': '回答', 'отель': '酒店', 'отеля': '酒店',
        'отец': '父亲', 'открывает': '打开', 'открыла': '打开', 'откуда': '从哪里',
        'отличная': '很棒', 'отлично': '太棒了', 'отпуск': '假期', 'отца': '父亲',
        'отчим': '继父', 'офис': '办公室', 'офисе': '办公室', 'офисная': '办公室',
        'офисный': '办公室', 'официант': '服务员', 'официантка': '女服务员', 'ох': '哦',
        'очаровательная': '迷人', 'очень': '非常', 'очки': '眼镜', 'ошибка': '错误',
        'ошибки': '错误', 'падчерица': '继女', 'палец': '手指', 'пальто': '外套',
        'пальцы': '手指', 'папа': '爸爸', 'папы': '爸爸', 'парень': '男友',
        'парик': '假发', 'парк': '公园', 'парке': '公园', 'парни': '男友们',
        'парня': '男友', 'пассажир': '乘客', 'пассажиром': '乘客', 'пасынок': '继子',
        'певец': '歌手', 'певица': '歌手', 'первая': '首次', 'первое': '首次',
        'первый': '首次', 'перед': '前面', 'передумал': '改变主意', 'передумала': '改变主意',
        'песня': '歌', 'печенье': '饼干', 'пиво': '啤酒', 'пизда': '下体',
        'пирожное': '蛋糕', 'пирожные': '蛋糕', 'пирсинг': '穿环', 'пицца': '披萨',
        'плавает': '游泳', 'плавание': '游泳', 'платье': '连衣裙', 'платья': '连衣裙',
        'плетка': '鞭子', 'плечи': '肩膀', 'плохая': '坏', 'плохо': '坏',
        'плохой': '坏', 'пляж': '海滩', 'пляже': '海滩', 'плётка': '鞭子',
        'по': '沿', 'победа': '胜利', 'повар': '厨师', 'повязка': '眼罩',
        'под': '在下面', 'подруга': '女友', 'подруги': '女友', 'подругой': '女友',
        'поезд': '火车', 'поезде': '火车', 'поет': '唱歌', 'пожилая': '年长的',
        'пожилого': '年长的', 'пожилой': '年长的', 'позволила': '允许', 'позволяет': '允许',
        'познакомилась': '结识', 'познакомился': '结识', 'пока': '当', 'показала': '展示',
        'показывает': '展示', 'покорная': '顺从', 'пол': '地板', 'полицейский': '警察',
        'полная': '完整', 'полностью': '完全', 'полный': '完整', 'получает': '得到',
        'получают': '得到', 'получил': '得到', 'получила': '得到', 'помогает': '帮助',
        'помогла': '帮助', 'попа': '臀部', 'попой': '臀部', 'попу': '臀部',
        'поражение': '失败', 'порно': '成人', 'посещает': '拜访', 'после': '之后',
        'последние': '最新', 'последний': '最后', 'последняя': '最新', 'послушная': '听话',
        'потерялась': '迷路', 'потерялся': '迷路', 'потерянная': '迷失的', 'потерянной': '迷失的',
        'потом': '然后', 'потому': '因为', 'потрясающая': '惊艳', 'похотливая': '饥渴',
        'похотливый': '饥渴', 'поцелуй': '亲吻', 'почему': '为什么', 'поэтому': '所以',
        'поёт': '唱歌', 'правда': '真相', 'праздник': '节日', 'прекрасная': '绝美',
        'принцесса': '公主', 'природа': '自然', 'приходит': '来', 'пришел': '来了',
        'пришла': '来了', 'пришёл': '来了', 'про': '关于', 'пробка': '肛塞',
        'проблема': '问题', 'проблемы': '问题', 'пробы': '试镜', 'проснулась': '醒来',
        'проснулся': '醒来', 'проститутка': '妓女', 'против': '反对', 'птица': '鸟',
        'публичная': '公开', 'публичный': '公开', 'пусть': '让', 'путь': '路',
        'пухлая': '丰满', 'пущу': '让', 'пчела': '蜜蜂', 'пытается': '尝试',
        'пыталась': '尝试', 'пышная': '丰满', 'пышногрудая': '丰胸', 'пышной': '丰满',
        'пять': '五', 'работает': '工作', 'работают': '工作', 'разговор': '谈话',
        'разговоры': '谈话', 'разные': '不同', 'разный': '不同', 'район': '地区',
        'реальная': '真实', 'ревность': '嫉妒', 'редкая': '罕见', 'результат': '结果',
        'результаты': '结果', 'река': '河', 'реки': '河', 'ресторан': '餐厅',
        'рисунок': '绘画', 'рождество': '圣诞节', 'роза': '玫瑰', 'розовая': '粉色',
        'розовый': '粉色', 'ролевая': '角色扮演', 'ролевые': '角色扮演', 'рот': '嘴',
        'рта': '嘴', 'ртом': '嘴', 'рубашка': '衬衫', 'рука': '手',
        'руки': '双手', 'руку': '手', 'русская': '俄罗斯', 'русский': '俄罗斯',
        'рыба': '鱼', 'рыжая': '红发', 'рыжеволосая': '红发', 'рынок': '市场',
        'рядом': '旁边', 'с': '与', 'сад': '花园', 'садовник': '园丁',
        'саду': '花园', 'самолет': '飞机', 'самолёт': '飞机', 'сантехник': '水管工',
        'сапоги': '靴子', 'сауна': '桑拿', 'свадьба': '婚礼', 'свадьбы': '婚礼',
        'свежая': '新鲜', 'свет': '光', 'свеча': '蜡烛', 'свитер': '毛衣',
        'своей': '自己的', 'свои': '自己的', 'своим': '自己的', 'свой': '自己的',
        'свою': '自己的', 'своя': '自己的', 'связанная': '绑住', 'связанный': '绑住',
        'сгенерировано': 'AI生成', 'сделал': '做了', 'сделала': '做了', 'сегодня': '今天',
        'сезон': '季', 'сезона': '季', 'сейчас': '现在', 'сек': '秒',
        'секрет': '秘密', 'секретарша': '女秘书', 'секретарь': '秘书', 'секретная': '秘密',
        'секс': '性爱', 'секса': '性爱', 'сексом': '性爱', 'сексу': '性爱',
        'сексуальная': '性感', 'сексуальные': '性感', 'сексуальный': '性感', 'секунд': '秒',
        'селфи': '自拍', 'серебряный': '银色', 'серии': '集', 'серия': '集',
        'серый': '灰色', 'серьги': '耳环', 'сестра': '姐妹', 'сестру': '姐妹',
        'сестры': '姐妹', 'синий': '蓝色', 'синяя': '蓝色', 'сисек': '胸部',
        'сиськами': '胸部', 'сиськи': '胸部', 'ситуация': '情况', 'сказал': '说',
        'сказала': '说', 'сквирт': '潮吹', 'сколько': '多少', 'скрытая': '隐藏',
        'скрытый': '隐藏', 'следующая': '下一个', 'следующий': '下一个', 'сливочные': '奶油',
        'сливочный': '奶油', 'слишком': '太', 'случай': '情况', 'смелая': '大胆',
        'смотреть': '看', 'смотрит': '看', 'смотрят': '看', 'снаружи': '外面',
        'снег': '雪', 'снова': '再次', 'сны': '梦', 'со': '与',
        'собака': '狗', 'собаки': '狗', 'соблазнительная': '诱惑', 'совершенная': '完美',
        'совет': '建议', 'советы': '建议', 'солдат': '士兵', 'солнце': '太阳',
        'сон': '梦', 'сосать': '吸吮', 'сосед': '邻居', 'соседа': '邻居',
        'соседка': '女邻居', 'соседки': '女邻居', 'соседку': '女邻居', 'сосет': '吸吮',
        'соски': '乳头', 'сосок': '乳头', 'сосут': '吸吮', 'сосёт': '吸吮',
        'спа': '水疗', 'спальне': '卧室', 'спальня': '卧室', 'сперма': '精液',
        'спермой': '精液', 'сперму': '精液', 'спермы': '精液', 'спина': '背部',
        'спит': '睡觉', 'спорт': '运动', 'спортзал': '健身房', 'спортзале': '健身房',
        'спортивная': '运动型', 'спортивный': '运动型', 'спортсменка': '女运动员', 'способ': '方法',
        'спрашивает': '问', 'спросила': '问', 'спящая': '睡觉', 'спящий': '睡觉',
        'стал': '变得', 'стала': '变得', 'становится': '变得', 'старик': '老头',
        'старуха': '老妇', 'стена': '墙', 'стены': '墙', 'стол': '桌子',
        'столе': '桌子', 'страна': '国家', 'страпон': '穿戴式假阳具', 'стрим': '直播',
        'стример': '主播', 'стримерша': '女主播', 'стринги': '丁字裤', 'стриптизерша': '脱衣舞娘',
        'стройная': '苗条', 'стройный': '苗条', 'струя': '潮吹', 'студент': '大学生',
        'студентка': '女大学生', 'стул': '椅子', 'ступни': '足', 'сука': '婊子',
        'сумасшедшая': '疯狂', 'сухая': '干', 'суши': '寿司', 'сцена': '场景',
        'сцены': '场景', 'счастливая': '开心', 'сын': '儿子', 'сына': '儿子',
        'сюда': '来这里', 'та': '那个', 'табу': '禁忌', 'тайна': '秘密',
        'тайская': '泰国', 'так': '这么', 'такая': '这样的', 'также': '也',
        'такие': '这样的', 'такой': '这样的', 'такси': '出租车', 'таксист': '出租车司机',
        'талия': '腰', 'там': '那里', 'танец': '跳舞', 'танцовщица': '舞者',
        'танцует': '跳舞', 'танцы': '跳舞', 'тату': '纹身', 'татуировка': '纹身',
        'твердый': '坚硬', 'твой': '你的', 'твою': '你的', 'твоя': '你的',
        'твёрдый': '坚硬', 'те': '那些', 'тебе': '你', 'тебя': '你',
        'тела': '身体', 'телевизор': '电视', 'телефон': '手机', 'телефона': '手机',
        'тело': '身体', 'телом': '身体', 'темная': '黑暗', 'темный': '黑暗',
        'тень': '影子', 'теперь': '现在', 'тесная': '紧致', 'тетя': '阿姨',
        'тигр': '老虎', 'то': '那个', 'тоже': '也', 'толстая': '胖',
        'толстый': '粗', 'только': '只有', 'тонкая': '细', 'тонкий': '细',
        'топ': '顶级', 'топлесс': '上身裸露', 'торт': '蛋糕', 'тот': '那个',
        'трава': '草', 'трансляция': '直播', 'трах': '做爱', 'трахает': '做爱',
        'трахается': '做爱', 'трахал': '做爱', 'трахала': '做爱', 'трахать': '做爱',
        'трахают': '做爱', 'трахаются': '做爱', 'трахнул': '做爱', 'трахнула': '做爱',
        'трахнули': '做爱', 'тренировка': '训练', 'тренировки': '训练', 'третий': '第三',
        'третья': '第三', 'три': '三', 'трогает': '抚摸', 'трусики': '内裤',
        'трусы': '内裤', 'туда': '去那里', 'турецкая': '土耳其', 'туфли': '鞋子',
        'ты': '你', 'тёмный': '黑暗', 'тётя': '阿姨', 'у': '在',
        'уверенная': '自信', 'уже': '已经', 'узкая': '紧致', 'узкий': '紧致',
        'узкой': '紧致', 'уйти': '离开', 'украинская': '乌克兰', 'улица': '街道',
        'улице': '街道', 'уличный': '户外', 'уникальная': '独特', 'упругая': '紧实',
        'урок': '课程', 'уроки': '课程', 'успех': '成功', 'успеха': '成功',
        'утро': '早上', 'утром': '早上', 'уходит': '离开', 'ученица': '女学生',
        'учит': '教', 'учитель': '老师', 'учительница': '女老师', 'учится': '学习',
        'факт': '事实', 'факты': '事实', 'фальшивая': '假的', 'фальшивый': '假的',
        'фантазии': '幻想', 'фантазия': '幻想', 'фартук': '围裙', 'фациал': '颜射',
        'фестивале': '节日', 'фестиваль': '节日', 'фетиш': '恋物', 'фигура': '身材',
        'фигуры': '身材', 'филиппинка': '菲律宾女孩', 'фильм': '影片', 'фильма': '影片',
        'фиолетовый': '紫色', 'фитнес': '健身', 'форма': '制服', 'фото': '照片',
        'фотограф': '摄影师', 'фотография': '照片', 'французская': '法国', 'футболка': 'T恤',
        'хардкор': '激情', 'хардкорный': '激情', 'хардкорным': '激情', 'хардкорном': '激情', 'хентай': '成人动漫',
        'хорошая': '好', 'хороший': '好', 'хорошо': '好', 'хотел': '想要',
        'хотела': '想要', 'хотят': '想要', 'хочет': '想要', 'худая': '苗条',
        'художник': '艺术家', 'художников': '艺术家们', 'художница': '女艺术家', 'хуй': '阴茎',
        'хэллоуин': '万圣节', 'цветок': '花', 'цветы': '花', 'целая': '整个',
        'целует': '亲吻', 'целуются': '亲吻', 'целый': '整个', 'цензура': '审查',
        'цензуры': '审查', 'цепи': '链子', 'цепь': '链子', 'чай': '茶',
        'час': '小时', 'часа': '小时', 'часов': '小时', 'части': '部分',
        'частная': '私密', 'частный': '私密', 'часто': '经常', 'часть': '部分',
        'часы': '手表', 'чем': '比', 'через': '通过', 'черлидерша': '啦啦队员',
        'черная': '黑人', 'чернокожая': '黑人', 'чернокожего': '黑人', 'чернокожих': '黑人',
        'черный': '黑色', 'четыре': '四', 'чистая': '纯洁', 'член': '阴茎',
        'члена': '阴茎', 'членом': '阴茎', 'что': '什么', 'чтобы': '为了',
        'чувственная': '性感', 'чулки': '丝袜', 'чёрная': '黑人', 'чёрный': '黑色',
        'шелковистая': '丝滑', 'шея': '脖子', 'широкая': '宽', 'широкий': '宽',
        'широкими': '宽', 'школа': '学校', 'школы': '学校', 'шла': '去',
        'шлюха': '妓女', 'шляпа': '帽子', 'шоколад': '巧克力', 'шорты': '短裤',
        'штаны': '裤子', 'штука': '东西', 'шёлковистая': '丝滑', 'щенок': '小狗',
        'электрик': '电工', 'эпизод': '集', 'эпизода': '集', 'эротическая': '情色',
        'эротический': '情色', 'эта': '这个', 'эти': '这些', 'это': '这个',
        'этот': '这个', 'юбка': '裙子', 'юбке': '裙子', 'юбку': '裙子',
        'юная': '年轻', 'юный': '年轻', 'я': '我', 'язык': '舌头',
        'языком': '舌头', 'японка': '日本女孩', 'японская': '日本', 'японские': '日本',
        'японский': '日本', 'яркая': '明亮', 'яркий': '明亮', 'яхта': '游艇',
    }

    _RU_WORDS.update({
        'августа': '8月', 'азиатской': '亚洲', 'азиатскую': '亚洲', 'аккаунт': '账号',
        'аккаунта': '账号', 'аккуратная': '整齐', 'аккуратно': '整齐', 'акции': '促销',
        'акция': '促销', 'апреля': '4月', 'беременной': '孕妇', 'бизнес': '生意',
        'бизнеса': '生意', 'больших': '大', 'ботаник': '书呆子', 'буккаке': '颜射群交',
        'введите': '输入', 'ввести': '输入', 'верховая': '骑乘', 'вечеринка': '派对',
        'вечеринке': '派对', 'вечеринки': '派对', 'вздыхает': '叹息', 'внимательно': '仔细',
        'внутренний': '内部', 'внутренняя': '内部', 'воду': '水', 'возбужден': '兴奋',
        'возбуждена': '兴奋', 'войдите': '登录', 'всю': '整个', 'голодная': '饥饿',
        'горячей': '火辣', 'горячем': '火辣', 'горячую': '火辣', 'господин': '主人',
        'госпожа': '女王', 'готов': '准备好', 'готова': '准备好', 'групповуха': '群交',
        'групповухи': '群交', 'грязная': '下流', 'грязной': '下流', 'грязный': '下流',
        'двое': '两人', 'девственная': '处女', 'девственный': '处女', 'девчонка': '女孩',
        'девчонки': '女孩们', 'декабря': '12月', 'денег': '钱', 'деньги': '钱',
        'длина': '时长', 'длительность': '时长', 'дневник': '日记', 'дневника': '日记',
        'долларов': '美元', 'доставщик': '外卖员', 'доставщиком': '外卖员', 'доступ': '访问',
        'доступа': '访问', 'друга': '朋友', 'душа': '灵魂', 'души': '灵魂',
        'дыхание': '呼吸', 'дышит': '呼吸', 'евро': '欧元', 'езда': '骑乘',
        'жаркий': '火辣', 'жарким': '火辣', 'забралась': '钻进', 'загрузить': '上传',
        'задача': '任务', 'задачи': '任务', 'занимаюсь': '做', 'занимающуюся': '做',
        'запретные': '禁忌', 'запретных': '禁忌', 'зарегистрируйтесь': '注册', 'знает': '知道',
        'знают': '知道', 'игрушке': '玩具', 'идеи': '想法', 'идея': '想法',
        'изучает': '学习', 'изучать': '学习', 'исследовать': '探索', 'исследует': '探索',
        'июля': '7月', 'июня': '6月', 'кабинет': '办公室', 'кабинете': '办公室',
        'капризничает': '撒娇', 'качества': '画质', 'качество': '画质', 'класс': '教室',
        'классе': '教室', 'кликните': '点击', 'коварная': '狡猾', 'код': '代码',
        'кода': '代码', 'команда': '队', 'команду': '队', 'комментарии': '评论',
        'комментарий': '评论', 'комнате': '房间', 'комнату': '房间', 'кому': '谁',
        'комфортно': '舒服', 'кончи': '射精', 'кончу': '射精', 'корчится': '扭动',
        'косичками': '辫子', 'косички': '辫子', 'крадет': '偷', 'крадёт': '偷',
        'кричащая': '尖叫', 'лайк': '点赞', 'лайки': '点赞', 'латиноамериканка': '拉丁女孩',
        'латиноамериканкой': '拉丁女孩', 'лесбийская': '女同', 'лесбийские': '女同', 'лесбийский': '女同',
        'лесбийским': '女同', 'лесбо': '女同', 'летний': '夏日', 'летняя': '夏日',
        'лучшей': '最好的', 'лучшую': '最好的', 'любительское': '素人', 'любовью': '爱',
        'мамочка': '妈妈', 'мамочки': '妈妈们', 'мамочкой': '妈妈', 'марта': '3月',
        'мастурбируют': '自慰', 'мая': '5月', 'межрасовая': '跨种族', 'межрасовый': '跨种族',
        'мной': '我', 'могу': '能', 'молодую': '年轻', 'молодых': '年轻',
        'мужем': '老公', 'мужчин': '男人们', 'муках': '痛苦', 'мысли': '想法',
        'мысль': '想法', 'наездница': '女上位', 'наездницы': '女上位', 'нажмите': '点击',
        'напряженная': '紧张', 'напряжённая': '紧张', 'наслаждается': '享受', 'наслаждаются': '享受',
        'наслаждение': '享受', 'начальница': '女老板', 'начальницы': '女老板', 'него': '他',
        'нежной': '温柔', 'ней': '她', 'неё': '她', 'никто': '没人',
        'ним': '他', 'нимфоманка': '性瘾女', 'ноября': '11月', 'обильная': '大量',
        'обильный': '大量', 'обнаженной': '裸体', 'обнажённой': '裸体', 'обновление': '更新',
        'обновления': '更新', 'обратная': '反向', 'обратный': '反向', 'общественная': '公共',
        'общественный': '公共', 'огромным': '巨大', 'одеяло': '被子', 'одеялом': '被子',
        'октября': '10月', 'осторожно': '小心', 'отзыв': '评价', 'отзывы': '评价',
        'официальная': '官方', 'официальном': '官方', 'официальный': '官方', 'оценка': '评分',
        'оценки': '评分', 'очереди': '排队', 'очередь': '排队', 'пальцами': '手指',
        'пара': '情侣', 'парнем': '男友', 'пароль': '密码', 'пароля': '密码',
        'пару': '情侣', 'пары': '情侣', 'пасынка': '继子', 'пасынком': '继子',
        'перейдите': '前往', 'переспал': '睡了', 'переспала': '睡了', 'пиццы': '披萨',
        'план': '计划', 'планы': '计划', 'платная': '付费', 'платный': '付费',
        'плачущая': '哭泣', 'плохие': '坏', 'подборка': '精选合集', 'подборки': '精选合集',
        'поделиться': '分享', 'подписка': '订阅', 'подписки': '订阅', 'подписчики': '粉丝',
        'подписчиков': '粉丝', 'подпишитесь': '订阅', 'подрочить': '自慰', 'подругу': '女友',
        'подстриженная': '修剪', 'подстриженную': '修剪', 'поездка': '旅行', 'поездки': '旅行',
        'поза': '姿势', 'позах': '姿势', 'позе': '姿势', 'позы': '姿势',
        'получение': '获得', 'получения': '获得', 'пользуемся': '使用', 'пользуется': '使用',
        'понравилась': '喜欢', 'понравился': '喜欢', 'посетите': '访问', 'постели': '床',
        'постель': '床', 'потрясающим': '惊艳', 'похотливой': '饥渴', 'похотливые': '饥渴',
        'предварительный': '预览', 'предложение': '优惠', 'предложения': '优惠', 'привел': '带来',
        'привела': '带来', 'привёл': '带来', 'приятная': '愉快', 'приятно': '愉快',
        'приятный': '愉快', 'продолжительность': '时长', 'просмотр': '预览', 'просмотров': '观看量',
        'просмотры': '观看量', 'профессор': '教授', 'профессоров': '教授', 'профиль': '主页',
        'профиля': '主页', 'работа': '工作', 'работой': '工作', 'работу': '工作',
        'работы': '工作', 'разбрызгивает': '喷洒', 'развитие': '发展', 'развитием': '发展',
        'размер': '大小', 'размера': '大小', 'разрешение': '分辨率', 'разум': '理智',
        'расслабленная': '放松', 'расслабленный': '放松', 'рейтинг': '评分', 'рейтинга': '评分',
        'рождественская': '圣诞', 'розовой': '粉色', 'рублей': '卢布', 'садится': '坐下',
        'сайт': '网站', 'сайта': '网站', 'салон': '沙龙', 'салоне': '沙龙',
        'самая': '最', 'самое': '最', 'самый': '最', 'сантиметров': '厘米',
        'сантиметровым': '厘米', 'секретов': '秘密', 'сентября': '9月', 'сердца': '心',
        'сердце': '心', 'скачать': '下载', 'скидка': '折扣', 'скидки': '折扣',
        'скидку': '折扣', 'сливками': '奶油', 'сливки': '奶油', 'смеющаяся': '大笑',
        'смотрите': '观看', 'смотровом': '检查', 'соблазнила': '诱惑', 'соблазняет': '诱惑',
        'событий': '事件', 'сонная': '困倦', 'ссылка': '链接', 'ссылки': '链接',
        'стон': '呻吟', 'стонет': '呻吟', 'стоны': '呻吟', 'страдающая': '痛苦',
        'страница': '页面', 'страницы': '页面', 'страстная': '激情', 'страстно': '激情',
        'страстные': '激情', 'страстный': '激情', 'сумасшедшая': '疯狂', 'сумасшедшие': '疯狂',
        'сумасшедший': '疯狂', 'тайно': '偷偷', 'тем': '那个', 'токио': '东京',
        'трахаю': '做爱', 'трахнуть': '做爱', 'трахом': '做爱', 'удобная': '舒服',
        'удобно': '舒服', 'удовольствие': '快感', 'удовольствия': '快感', 'узнать': '了解',
        'улыбающаяся': '微笑', 'уставшая': '疲惫', 'уставший': '疲惫', 'участие': '参与',
        'участием': '参与', 'февраля': '2月', 'финиширует': '结束', 'футбольная': '足球',
        'футбольную': '足球', 'хозяин': '男主人', 'хозяйка': '女主人', 'хозяйки': '女主人',
        'хорошенько': '好好', 'хочешь': '想要', 'хочу': '想要', 'цели': '目标',
        'цель': '目标', 'цена': '价格', 'цене': '价格', 'чернокожий': '黑人',
        'черным': '黑人', 'члене': '阴茎', 'чёрным': '黑人', 'широкой': '宽',
        'широкую': '宽', 'шлюшка': '荡妇', 'шлюшки': '荡妇', 'энциклопедия': '百科',
        'этого': '这个', 'этой': '这个', 'этому': '这个', 'эякуляции': '射精',
        'эякуляция': '射精', 'юношеская': '青春', 'юношеской': '青春', 'января': '1月',
        'японском': '日本',
    })

    def _translate_title(self, title):
        # 已含中文不处理；词组优先（长词组在前），再单词映射，未知词保留原文
        if not title or re.search(r'[\u4e00-\u9fff]', title):
            return title
        text = title
        for en, zh in self._PHRASES + self._RU_PHRASES:
            text = re.sub(r'\b' + re.escape(en) + r'\b', zh, text, flags=re.I)
        def _word(m):
            w = m.group(0)
            return self._WORDS.get(w.lower()) or self._RU_WORDS.get(w.lower(), w)
        text = re.sub(r"[A-Za-z\u0400-\u04ff]+(?:'[a-z]+)?", _word, text)
        text = re.sub(r'\s+([，。！？、；：,.!?;:])', r'\1', text)
        text = re.sub(r'([\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])', r'\1', text)
        text = re.sub(r'\s{2,}', ' ', text).strip(' -|')
        return text or title

    def _cards(self, page_html):
        items = []
        seen = set()
        pat = re.compile(
            r'<div id="video_([a-z0-9]+)"[^>]*class="frame-block thumb-block[^"]*"[^>]*>'
            r'(.*?)<p class="title"><a href="(/video\.[^"]+)"[^>]*>(.*?)</a>', re.S)
        for eid, body, href, title in pat.findall(page_html):
            if eid in seen:
                continue
            title = html.unescape(re.sub(r'<[^>]+>', '', title)).strip()
            if not title or self._blocked(title):
                continue
            pic = ''
            m = re.search(r'data-src="(https://[^"]+\.jpg)"', body)
            if m:
                pic = m.group(1).replace('THUMBNUM', '5')
            hd = ''
            m = re.search(r'video-hd-mark">([^<]+)<', body)
            if m:
                hd = m.group(1).strip()
            seen.add(eid)
            items.append({
                'vod_id': href,
                'vod_name': self._translate_title(title)[:80],
                'vod_pic': pic,
                'vod_remarks': hd,
            })
        if items:
            return items
        pat2 = re.compile(
            r'<a class="thumb-link" href="(/video\.([a-z0-9]+)/[^"]+)"[^>]*>(.*?)</a>'
            r'<div class="thumb-overlay">(.*?)</div>', re.S)
        for href, eid, body, overlay in pat2.findall(page_html):
            if eid in seen:
                continue
            am = re.search(r'<img[^>]*alt="([^"]*)"', body, re.S)
            title = html.unescape(am.group(1)).strip() if am else eid
            if not title or self._blocked(title):
                continue
            pic = ''
            m = re.search(r'data-src="(https://[^"]+\.jpg)"', body)
            if m:
                pic = m.group(1)
            hd = ''
            m = re.search(r'video-hd-mark">([^<]+)<', overlay)
            if m:
                hd = m.group(1).strip()
            seen.add(eid)
            items.append({'vod_id': href, 'vod_name': self._translate_title(title)[:80],
                          'vod_pic': pic, 'vod_remarks': hd})
        return items

    def _pagecount(self, pg, items):
        return pg + 1 if items else pg

    def homeContent(self, filter):
        return {'class': [{'type_id': c, 'type_name': n}
                           for c, n in self.classes],
                'filters': {}}

    def homeVideoContent(self):
        return {'list': self._cards(self._fetch(self.host + '/'))}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        if tid == 'new':
            url = '%s/new/%d' % (self.host, pg - 1) if pg > 1 else self.host + '/'
        elif tid == 'best':
            url = self.host + '/best'
        else:
            url = '%s/c/%s/%d' % (self.host, tid, pg - 1) if pg > 1 \
                else '%s/c/%s' % (self.host, tid)
        items = self._cards(self._fetch(url))
        return {'page': pg, 'pagecount': self._pagecount(pg, items),
                'limit': len(items), 'total': len(items), 'list': items}

    def searchContent(self, key, quick, pg=1):
        if self._blocked(key):
            pg = int(pg or 1)
            return {'page': pg, 'pagecount': pg, 'limit': 0, 'total': 0, 'list': []}
        pg = int(pg or 1)
        url = '%s/?k=%s&p=%d' % (self.host, quote(key), pg - 1)
        items = self._cards(self._fetch(url))
        return {'page': pg, 'pagecount': self._pagecount(pg, items),
                'limit': len(items), 'total': len(items), 'list': items}

    def _play_urls(self, page_html):
        out = []
        for name, label in (('setVideoHLS', 'HLS'), ('setVideoUrlHigh', '高清'),
                            ('setVideoUrlLow', '标清')):
            m = re.search(name + r"\('([^']+)'\)", page_html)
            if m and m.group(1).startswith('http'):
                out.append((label, m.group(1)))
        return out

    def detailContent(self, ids):
        href = ids[0] if isinstance(ids, (list, tuple)) else ids
        url = href if str(href).startswith('http') else self.host + str(href)
        page_html = self._fetch(url)
        plays = self._play_urls(page_html)
        if not plays:  # 偶发取到空页/限流：清缓存重取一次
            type(self)._PAGE_CACHE.pop(urlparse(url).path, None)
            page_html = self._fetch(url)
            plays = self._play_urls(page_html)
        title_m = re.search(r'<title>([^<]+)</title>', page_html)
        title = html.unescape(title_m.group(1)).replace(' - XVIDEOS.COM', '').strip() \
            if title_m else str(href)
        if self._blocked(title):
            return {'list': []}
        pic = ''
        m = re.search(r'<meta property="og:image" content="([^"]+)"', page_html)
        if m:
            pic = m.group(1)
        vod = {
            'vod_id': href,
            'vod_name': self._translate_title(title)[:100],
            'vod_pic': pic,
            'vod_play_from': '$$$'.join(l for l, _ in plays) or 'XVideos',
            'vod_play_url': '$$$'.join('播放$' + u for _, u in plays),
        }
        return {'list': [vod]}

    def _is_media(self, url):
        return urlparse(url).scheme in ('http', 'https') and bool(
            re.search(r'\.(?:m3u8|mp4)(?:$|[?#])', urlparse(url).path, re.I))

    def _probe_media(self, url):
        if not self._is_media(url) or self.session is None:
            return False
        try:
            r = self.session.get(url, headers=dict(self.headers, Range='bytes=0-4095'),
                                 timeout=(5, 10), verify=False, stream=True,
                                 proxies=self.session.proxies or None)
            data = next(r.iter_content(4096), b'')
            return bool(r.ok and (b'#EXTM3U' in data or b'ftyp' in data[4:12]
                                  or 'video/' in r.headers.get('Content-Type', '')))
        except Exception:
            return False

    def playerContent(self, flag, id, vipFlags):
        # 直链直接 parse:0，不探活（探活失败交嗅探必挂、还等 10 秒）
        return {'parse': 0, 'playUrl': '', 'url': id,
                'header': json.dumps(self.headers)}

    def isVideoFormat(self, url):
        return self._is_media(url)

    def manualVideoCheck(self):
        return False

    def localProxy(self, param):
        return None

    def destroy(self):
        pass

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
        if not items:
            fn2=_YK_ORIG.get('homeVideoContent')
            if fn2:
                try:
                    r2=_yk_call(lambda *a: fn2(self,*a), (), (False,))
                    if isinstance(r2, dict): items=_yk_items(r2.get('list'))
                except Exception: pass
        return {'class':cls, 'filters':filters, 'list':items}
    def _yk_category(self, tid, pg=1, filter=False, extend=None):
        pg=_yk_pg(pg); tid=str(tid)
        if extend is None: extend={}
        fn=_YK_ORIG.get('categoryContent'); r=None
        if fn:
            r=_yk_call(lambda *a: fn(self,*a), (tid,pg,filter,extend),(tid,str(pg),filter,extend),(tid,pg,False,{}),(tid,pg))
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
        if not isinstance(r, dict): r={'parse':1,'playUrl':'','url':str(id)}
        r.setdefault('parse',1); r.setdefault('playUrl',''); r.setdefault('url',str(id))
        return r
    Spider.init=_yk_init; Spider.homeContent=_yk_home; Spider.homeVideoContent=_yk_home_video
    Spider.categoryContent=_yk_category; Spider.searchContent=_yk_search
    Spider.detailContent=_yk_detail; Spider.playerContent=_yk_player
except Exception:
    pass
