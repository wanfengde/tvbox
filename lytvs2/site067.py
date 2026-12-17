# 直播电视 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import json
import functools
import urllib.parse
from urllib.parse import urlsplit

from base.spider import Spider as BaseSpider

PAGE_SIZE = 60


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


def nat_cmp(a, b):
    ax = re.findall(r"\d+|\D+", str(a))
    bx = re.findall(r"\d+|\D+", str(b))
    length = max(len(ax), len(bx))
    for i in range(length):
        if i >= len(ax):
            return -1
        if i >= len(bx):
            return 1
        an = ax[i].isdigit()
        bn = bx[i].isdigit()
        if an and bn:
            diff = int(ax[i]) - int(bx[i])
            if diff:
                return -1 if diff < 0 else 1
        elif ax[i] != bx[i]:
            return -1 if ax[i] < bx[i] else 1
    return 0


_COUNT_RE = re.compile(r"共\s*\d+\s*(?:集|首|部|个|条|话|片段)|解析汇聚")


def _summary_banned(text):
    if "导演" in text:
        return True
    return _COUNT_RE.search(text) is not None


def _fold(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


class Spider(BaseSpider):
    CATS = [
        '央视综合', '央视风云', '4K超高清', '卫视', '地方影视', '地方生活',
        '地方教育财经', '电影', '少儿动漫', '体育', '新闻资讯', '纪录探索',
        '综艺娱乐', '国外体育4K', '国外体育', 'NBC系列',
    ]
    CHANNELS = [
        ['CCTV-1', 0, 'http://198.204.228.26/live/cctv1hd.m3u8',
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
         'http://192.151.150.154/live/cctv1hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV1.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-10', 0, 'http://192.151.150.154/live/cctv10hd.m3u8',
         'http://107.150.60.122/live//cctv10hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV10.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-11', 0, 'http://107.150.60.122/live/cctv11hd.m3u8',
         'http://192.151.150.154/live/cctv11hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV11.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-12', 0, 'http://107.150.60.122/live/cctv12hd.m3u8',
         'http://107.150.60.122/live//cctv12hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV12.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-13', 0, 'http://192.151.150.154/live/cctv13hd.m3u8',
         'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=cctv13hd', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV13.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-14', 0, 'http://198.204.228.26/live/cctv14hd.m3u8',
         'http://107.150.60.122/live//cctv14hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV14.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-15', 0, 'http://198.204.228.26/live/cctv15hd.m3u8',
         'http://107.150.60.122/live/cctv15hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV15.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-16', 0, 'http://38.75.136.137:98/gslb/dsdqbv/cctv16hd.m3u8?auth=test20251009',
         'http://38.75.136.137:98/gslb/dsdqpub/cctv16hd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV16.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-17', 0, 'http://107.150.60.122/live//cctv17hd.m3u8',
         'http://198.204.228.26/live/cctv17hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV17.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-2', 0, 'http://198.204.228.26/live/cctv2hd.m3u8',
         'http://192.151.150.154/live/cctv2hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV2.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-3', 0, 'http://107.150.60.122/live/cctv3hd.m3u8',
         'http://69.30.245.50/live/cctv3.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV3.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-4', 0, 'http://107.150.60.122/live/cctv4hd.m3u8',
         'http://69.30.245.50/live/cctv4.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV4.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-4K', 2, 'http://192.151.150.154/live/cctv4k.m3u8',
         'http://198.204.228.26/live/cctv4k.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fraw.githubusercontent.com%2Fzzzz0317%2Fbeijing-unicom-iptv-playlist%2Frefs%2Fheads%2Fmain%2Fimg%2FCCTV%2FCCTV-4K.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-5', 0, 'http://38.75.136.137:98/gslb/dsdqbv/cctv5hd.m3u8?auth=test20251009',
         'http://38.75.136.137:98/gslb/dsdqpub/cctv5hd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV5.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-5+', 0, 'https://php.jdshipin.com/TVOD/iptv.php?id=cctv5p',
         'http://38.75.136.137:98/gslb/dsdqbv/cctv5p.m3u8?auth=test20251009', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV5.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-6', 0, 'http://198.204.228.26/live/cctv6hd.m3u8',
         'http://192.151.150.154/live/cctv6hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV6.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-7', 0, 'http://107.150.60.122/live/cctv7hd.m3u8',
         'http://192.151.150.154/live/cctv7hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV7.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-8', 0, 'http://107.150.60.122/live//cctv8hd.m3u8',
         'http://198.204.228.26/live/cctv8hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV8.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-8K', 2, 'http://192.151.150.154/live/cctv8k.m3u8',
         'http://198.204.228.26/live/cctv8k.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV8K.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-9', 0, 'https://xykt-fix.github.io/Y77.m3u8',
         'http://107.150.60.122/live/cctv9hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV9.png&w=400&h=600&fit=contain&bg=000'],
        ['CETV-1', 6, 'http://198.204.228.26/live/cetv1hd.m3u8',
         'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=cetv1hd', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCETV1.png&w=400&h=600&fit=contain&bg=000'],
        ['CETV-2', 6, 'http://198.204.228.26/live/cetv2.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCETV2.png&w=400&h=600&fit=contain&bg=000'],
        ['CETV-4', 6, 'http://198.204.228.26/live/cetv4.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCETV4.png&w=400&h=600&fit=contain&bg=000'],
        ['CHC动作电影', 7, 'http://107.150.60.122/live/chcdz.m3u8',
         'http://198.204.228.26/live/chcdz.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCHC%E5%8A%A8%E4%BD%9C%E7%94%B5%E5%BD%B1.png&w=400&h=600&fit=contain&bg=000'],
        ['CHC家庭影院', 7, 'http://107.150.60.122/live/chcjt.m3u8',
         'http://198.204.228.26/live/chcjt.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCHC%E5%AE%B6%E5%BA%AD%E5%BD%B1%E9%99%A2.png&w=400&h=600&fit=contain&bg=000'],
        ['CHC影迷电影', 7, 'http://107.150.60.122/live/chchd.m3u8',
         'http://198.204.228.26/live/chchd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCHC%E5%BD%B1%E8%BF%B7%E7%94%B5%E5%BD%B1.png&w=400&h=600&fit=contain&bg=000'],
        ['三沙卫视', 3, 'http://107.150.60.122/live/ssws.m3u8',
         'http://198.204.228.26/live/ssws.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E4%B8%89%E6%B2%99%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['上海都市', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=shylhd',
         'http://38.75.136.137:98/gslb/dsdqpub/shylhd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E4%B8%8A%E6%B5%B7%E9%83%BD%E5%B8%82.png&w=400&h=600&fit=contain&bg=000'],
        ['世界地理', 1, 'http://107.150.60.122/live/sjdl.m3u8',
         'http://192.151.150.154/live/sjdl.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E4%B8%96%E7%95%8C%E5%9C%B0%E7%90%86.png&w=400&h=600&fit=contain&bg=000'],
        ['东南卫视', 3, 'http://107.150.60.122/live/dnwshd.m3u8',
         'http://192.151.150.154/live/dnwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E4%B8%9C%E5%8D%97%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['东方卫视', 3, 'http://107.150.60.122/live/dfwshd.m3u8',
         'http://198.204.228.26/live/dfwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E4%B8%9C%E6%96%B9%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['东方影视', 4, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=shdsjhd',
         'http://38.75.136.137:98/gslb/dsdqpub/shdsjhd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E4%B8%9C%E6%96%B9%E5%BD%B1%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['中国教育3', 6, 'http://107.150.60.122/live/cetv3.m3u8',
         'http://198.204.228.26/live/cetv3.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCETV3.png&w=400&h=600&fit=contain&bg=000'],
        ['云南卫视', 3, 'http://192.151.150.154/live/ynwshd.m3u8',
         'http://107.150.60.122/live/ynwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E4%BA%91%E5%8D%97%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['五星体育', 9, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=wxtyhd',
         'http://38.75.136.137:98/gslb/dsdqpub/wxtyhd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E4%BA%94%E6%98%9F%E4%BD%93%E8%82%B2.png&w=400&h=600&fit=contain&bg=000'],
        ['优漫卡通', 8, 'http://198.204.228.26/live/ymkt.m3u8',
         'http://192.151.150.154/live/ymkt.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E4%BC%98%E6%BC%AB%E5%8D%A1%E9%80%9A.png&w=400&h=600&fit=contain&bg=000'],
        ['兵器科技', 1, 'http://192.151.150.154/live/gfjs.m3u8',
         'http://107.150.60.122/live/gfjs.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%85%B5%E5%99%A8%E7%A7%91%E6%8A%80.png&w=400&h=600&fit=contain&bg=000'],
        ['兵团卫视', 3, 'http://198.204.228.26/live/btws.m3u8',
         'http://192.151.150.154/live/btws.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fraw.githubusercontent.com%2Fzzzz0317%2Fbeijing-unicom-iptv-playlist%2Frefs%2Fheads%2Fmain%2Fimg%2FWeiShi%2FBingTuan.png&w=400&h=600&fit=contain&bg=000'],
        ['内蒙古卫视', 3, 'http://107.150.60.122/live/nmgws.m3u8',
         'http://198.204.228.26/live/nmgws.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%86%85%E8%92%99%E5%8F%A4%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['北京体育休闲', 9, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=btv6',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%8C%97%E4%BA%AC%E4%BD%93%E8%82%B2%E4%BC%91%E9%97%B2.png&w=400&h=600&fit=contain&bg=000'],
        ['北京卫视', 3, 'http://107.150.60.122/live/bjwshd.m3u8',
         'http://192.151.150.154/live/bjwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%8C%97%E4%BA%AC%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['北京新闻', 10, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=btv9',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fraw.githubusercontent.com%2Fzzzz0317%2Fbeijing-unicom-iptv-playlist%2Frefs%2Fheads%2Fmain%2Fimg%2FBRTV%2FBRTV_XinWen.png&w=400&h=600&fit=contain&bg=000'],
        ['北京生活', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=btv7',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fraw.githubusercontent.com%2Fzzzz0317%2Fbeijing-unicom-iptv-playlist%2Frefs%2Fheads%2Fmain%2Fimg%2FBRTV%2FBRTV_ShengHuo.png&w=400&h=600&fit=contain&bg=000'],
        ['北京纪实科教', 11, 'http://192.151.150.154/live/btv3.m3u8',
         'http://198.204.228.26/live/btv3.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%8C%97%E4%BA%AC%E7%BA%AA%E5%AE%9E%E7%A7%91%E6%95%99.png&w=400&h=600&fit=contain&bg=000'],
        ['北京财经', 6, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=btv5',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fraw.githubusercontent.com%2Fzzzz0317%2Fbeijing-unicom-iptv-playlist%2Frefs%2Fheads%2Fmain%2Fimg%2FBRTV%2FBRTV_CaiJing.png&w=400&h=600&fit=contain&bg=000'],
        ['卡酷少儿', 8, 'http://192.151.150.154/live/btvkk.m3u8',
         'http://198.204.228.26/live/btvkk.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fraw.githubusercontent.com%2Fzzzz0317%2Fbeijing-unicom-iptv-playlist%2Frefs%2Fheads%2Fmain%2Fimg%2FBRTV%2FBRTV_KakuShaoEr.png&w=400&h=600&fit=contain&bg=000'],
        ['卫生健康', 1, 'http://107.150.60.122/live/wsjk.m3u8',
         'http://192.151.150.154/live/wsjk.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%8D%AB%E7%94%9F%E5%81%A5%E5%BA%B7.png&w=400&h=600&fit=contain&bg=000'],
        ['厦门卫视', 3, 'http://192.151.150.154/live/xmws.m3u8',
         'http://107.150.60.122/live/xmws.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%8E%A6%E9%97%A8%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['发现之旅', 1, 'http://107.150.60.122/live/fxzl.m3u8',
         'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=fxzl', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%8F%91%E7%8E%B0%E4%B9%8B%E6%97%85.png&w=400&h=600&fit=contain&bg=000'],
        ['吉林卫视', 3, 'http://107.150.60.122/live/jlwshd.m3u8',
         'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=jlwshd', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%90%89%E6%9E%97%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['吉林生活', 5, 'http://198.204.228.26/live/jlsh.m3u8',
         'http://192.151.150.154/live/jlsh.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E5%90%89%E6%9E%97%E7%94%9F%E6%B4%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['吉林都市', 5, 'http://192.151.150.154/live/jlds.m3u8',
         'http://198.204.228.26/live/jlds.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E5%90%89%E6%9E%97%E9%83%BD%E5%B8%82.png&w=400&h=600&fit=contain&bg=000'],
        ['周星驰电影', 7, 'http://107.150.60.122/live/lbzxc.m3u8',
         'http://192.151.150.154/live/lbzxc.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fupload.wikimedia.org%2Fwikipedia%2Fcommons%2Fa%2Faf%2FChowKL2.JPG&w=400&h=600&fit=contain&bg=000'],
        ['周润发电影', 7, 'http://107.150.60.122/live/lbzrf.m3u8',
         'http://192.151.150.154/live/lbzrf.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fupload.wikimedia.org%2Fwikipedia%2Fcommons%2F7%2F7b%2FChow_Yun_Fat_for_wiki.jpg&w=400&h=600&fit=contain&bg=000'],
        ['哈哈炫动', 8, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=xdkthd',
         'http://38.75.136.137:98/gslb/dsdqpub/xdkthd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%93%88%E5%93%88%E7%82%AB%E5%8A%A8.png&w=400&h=600&fit=contain&bg=000'],
        ['嘉佳卡通', 8, 'http://198.204.228.26/live/gdjjkt.m3u8',
         'http://192.151.150.154/live/gdjjkt.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%98%89%E4%BD%B3%E5%8D%A1%E9%80%9A.png&w=400&h=600&fit=contain&bg=000'],
        ['四川卫视', 3, 'http://107.150.60.122/live/scwshd.m3u8',
         'http://198.204.228.26/live/scwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%9B%9B%E5%B7%9D%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['国学频道', 6, 'http://198.204.228.26/live/gxpd.m3u8',
         'http://192.151.150.154/live/gxpd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E5%9B%BD%E5%AD%A6.png&w=400&h=600&fit=contain&bg=000'],
        ['大湾区卫视', 3, 'http://198.204.228.26/live/nfws.m3u8',
         'http://107.150.60.122/live/nfws.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%A4%A7%E6%B9%BE%E5%8C%BA%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['天元围棋', 9, 'http://198.204.228.26/live/gztywq.m3u8',
         'http://192.151.150.154/live/gztywq.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%A4%A9%E5%85%83%E5%9B%B4%E6%A3%8B.png&w=400&h=600&fit=contain&bg=000'],
        ['天津体育', 9, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=tjtv5',
         'http://38.75.136.137:98/gslb/dsdqpub/tjtv5.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E5%A4%A9%E6%B4%A5%E4%BD%93%E8%82%B2.png&w=400&h=600&fit=contain&bg=000'],
        ['天津卫视', 3, 'http://107.150.60.122/live/tjwshd.m3u8',
         'http://198.204.228.26/live/tjwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%A4%A9%E6%B4%A5%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['天津文艺', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=tjtv2',
         'http://38.75.136.137:98/gslb/dsdqpub/tjtv2.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E5%A4%A9%E6%B4%A5%E6%96%87%E8%89%BA.png&w=400&h=600&fit=contain&bg=000'],
        ['天津新闻', 10, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=tjtv1',
         'http://38.75.136.137:98/gslb/dsdqpub/tjtv1.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E5%A4%A9%E6%B4%A5%E6%96%B0%E9%97%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['天津都市', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=tjtv4',
         'http://38.75.136.137:98/gslb/dsdqpub/tjtv4.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E5%A4%A9%E6%B4%A5%E9%83%BD%E5%B8%82.png&w=400&h=600&fit=contain&bg=000'],
        ['央视台球', 1, 'http://107.150.60.122/live/ystq.m3u8',
         'http://192.151.150.154/live/ystq.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%A4%AE%E8%A7%86%E5%8F%B0%E7%90%83.png&w=400&h=600&fit=contain&bg=000'],
        ['央视文化精品', 1, 'http://107.150.60.122/live/ysjp.m3u8',
         'http://192.151.150.154/live/ysjp.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E5%A4%AE%E8%A7%86%E6%96%87%E5%8C%96%E7%B2%BE%E5%93%81.png&w=400&h=600&fit=contain&bg=000'],
        ['女性时尚', 1, 'http://192.151.150.154/live/nxss.m3u8',
         'http://107.150.60.122/live/nxss.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%A5%B3%E6%80%A7%E6%97%B6%E5%B0%9A.png&w=400&h=600&fit=contain&bg=000'],
        ['宁夏卫视', 3, 'http://107.150.60.122/live/nxws.m3u8',
         'http://198.204.228.26/live/nxws.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%AE%81%E5%A4%8F%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['安徽卫视', 3, 'http://107.150.60.122/live/ahwshd.m3u8',
         'http://198.204.228.26/live/ahwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%AE%89%E5%BE%BD%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['山东卫视', 3, 'http://107.150.60.122/live/sdwshd.m3u8',
         'http://198.204.228.26/live/sdwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B1%B1%E4%B8%9C%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['山西卫视', 3, 'http://107.150.60.122/live/sxwshd.m3u8',
         'http://198.204.228.26/live/sxwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B1%B1%E8%A5%BF%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['广东体育', 9, 'http://198.204.228.26/live/gdty.m3u8',
         'http://192.151.150.154/live/gdty.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B9%BF%E4%B8%9C%E4%BD%93%E8%82%B2.png&w=400&h=600&fit=contain&bg=000'],
        ['广东卫视', 3, 'http://107.150.60.122/live/gdwshd.m3u8',
         'http://198.204.228.26/live/gdwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B9%BF%E4%B8%9C%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['广东新闻', 10, 'http://198.204.228.26/live/gdxwa.m3u8',
         'http://198.204.228.26/live/gdxw.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B9%BF%E4%B8%9C%E6%96%B0%E9%97%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['广东民生', 5, 'http://198.204.228.26/live/gdgg.m3u8',
         'http://192.151.150.154/live/gdgg.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B9%BF%E4%B8%9C%E6%B0%91%E7%94%9F.png&w=400&h=600&fit=contain&bg=000'],
        ['广东珠江', 5, 'http://198.204.228.26/live/gdzja.m3u8',
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
         'http://198.204.228.26/live/gdzj.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B9%BF%E4%B8%9C%E7%8F%A0%E6%B1%9F.png&w=400&h=600&fit=contain&bg=000'],
        ['广西卫视', 3, 'http://107.150.60.122/live/gxwshd.m3u8',
         'http://198.204.228.26/live/gxwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B9%BF%E8%A5%BF%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['广西国际', 5, 'http://198.204.228.26/live/gxgj.m3u8',
         'http://192.151.150.154/live/gxgj.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B9%BF%E8%A5%BF%E5%9B%BD%E9%99%85.png&w=400&h=600&fit=contain&bg=000'],
        ['广西新闻', 10, 'http://198.204.228.26/live/gxxw.m3u8',
         'http://107.150.60.122/live/gxxw.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B9%BF%E8%A5%BF%E6%96%B0%E9%97%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['怀旧剧场', 1, 'http://198.204.228.26/live/hjjc.m3u8',
         'http://192.151.150.154/live/hjjc.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%80%80%E6%97%A7%E5%89%A7%E5%9C%BA.png&w=400&h=600&fit=contain&bg=000'],
        ['成龙电影', 7, 'http://107.150.60.122/live/lbcl.m3u8',
         'http://192.151.150.154/live/lbcl.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fupload.wikimedia.org%2Fwikipedia%2Fcommons%2F3%2F35%2FJackie_Chan.jpg&w=400&h=600&fit=contain&bg=000'],
        ['新疆卫视', 3, 'http://107.150.60.122/live/xjws.m3u8',
         'http://198.204.228.26/live/xjws.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%96%B0%E7%96%86%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['早期教育', 8, 'http://38.75.136.137:98/gslb/dsdqpub/zqjy.m3u8?auth=testpub',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%97%A9%E6%9C%9F%E6%95%99%E8%82%B2.png&w=400&h=600&fit=contain&bg=000'],
        ['林正英影院', 7, 'http://107.150.60.122/live/lblzy.m3u8',
         'http://198.204.228.26/live/lblzy.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fupload.wikimedia.org%2Fwikipedia%2Fzh%2F1%2F13%2F%25E6%259E%2597%25E6%25AD%25A3%25E8%258B%25B1.jpg&w=400&h=600&fit=contain&bg=000'],
        ['欢笑剧场', 12, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=hxjchd',
         'http://38.75.136.137:98/gslb/dsdqpub/hxjchd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%AC%A2%E7%AC%91%E5%89%A7%E5%9C%BA.png&w=400&h=600&fit=contain&bg=000'],
        ['江苏卫视', 3, 'http://107.150.60.122/live/jswshd.m3u8',
         'http://198.204.228.26/live/jswshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B1%9F%E8%8B%8F%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['江西公共农业', 5, 'http://192.151.150.154/live/jxtv5.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E6%B1%9F%E8%A5%BF%E5%85%AC%E5%85%B1%E5%86%9C%E4%B8%9A.png&w=400&h=600&fit=contain&bg=000'],
        ['江西卫视', 3, 'http://107.150.60.122/live/jxwshd.m3u8',
         'http://198.204.228.26/live/jxwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B1%9F%E8%8B%8F%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['江西少儿家庭', 8, 'http://107.150.60.122/live/jxtv6.m3u8',
         'http://198.204.228.26/live/jxtv6.m3u8', ''],
        ['江西新闻', 10, 'http://192.151.150.154/live/jxtv7.m3u8',
         'http://107.150.60.122/live/jxtv7.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B1%9F%E8%A5%BF%E6%96%B0%E9%97%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['江西经济生活', 6, 'http://192.151.150.154/live/jxtv3.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B1%9F%E8%A5%BF%E7%BB%8F%E6%B5%8E%E7%94%9F%E6%B4%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['江西都市', 5, 'http://192.151.150.154/live/jxtv2.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E6%B1%9F%E8%A5%BF%E9%83%BD%E5%B8%82.png&w=400&h=600&fit=contain&bg=000'],
        ['河北卫视', 3, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=hewshd',
         'http://38.75.136.137:98/gslb/dsdqpub/hewshd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B2%B3%E5%8C%97%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['河南卫视', 3, 'http://107.150.60.122/live/hawshd.m3u8',
         'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=hawshd', 'https://images.weserv.nl/?url=https%3A%2F%2Fraw.githubusercontent.com%2Fzzzz0317%2Fbeijing-unicom-iptv-playlist%2Frefs%2Fheads%2Fmain%2Fimg%2FWeiShi%2FHeNan.png&w=400&h=600&fit=contain&bg=000'],
        ['浙江卫视', 3, 'http://107.150.60.122/live/zjwshd.m3u8',
         'http://192.151.150.154/live/zjwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B5%99%E6%B1%9F%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['深圳卫视', 3, 'http://107.150.60.122/live/szwshd.m3u8',
         'http://198.204.228.26/live/szwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B7%B1%E5%9C%B3%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['湖北卫视', 3, 'http://107.150.60.122/live/hbwshd.m3u8',
         'http://198.204.228.26/live/hbwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B9%96%E5%8C%97%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['湖北影视', 4, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=hbys',
         'http://38.75.136.137:98/gslb/dsdqpub/hbys.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E6%B9%96%E5%8C%97%E5%BD%B1%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['湖北生活', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=hbty',
         'http://38.75.136.137:98/gslb/dsdqpub/hbty.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E6%B9%96%E5%8C%97%E7%94%9F%E6%B4%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['湖北经视', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=hbjs',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E6%B9%96%E5%8C%97%E7%BB%8F%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['湖南卫视', 3, 'http://107.150.60.122/live/hnwshd.m3u8',
         'http://192.151.150.154/live/hnwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B9%96%E5%8D%97%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['湖南国际', 5, 'http://192.151.150.154/live/hngj.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B9%96%E5%8D%97%E5%9B%BD%E9%99%85.png&w=400&h=600&fit=contain&bg=000'],
        ['湖南娱乐', 12, 'http://198.204.228.26/live/hnyl.m3u8',
         'http://192.151.150.154/live/hnyl.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B9%96%E5%8D%97%E5%A8%B1%E4%B9%90.png&w=400&h=600&fit=contain&bg=000'],
        ['湖南教育', 6, 'http://192.151.150.154/live/hnjy.m3u8',
         'http://198.204.228.26/live/hnjy.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B9%96%E5%8D%97%E6%95%99%E8%82%B2.png&w=400&h=600&fit=contain&bg=000'],
        ['甘肃卫视', 3, 'http://107.150.60.122/live/gswshd.m3u8',
         'http://192.151.150.154/live/gswshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E7%94%98%E8%82%83%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['生活时尚', 12, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=shsshd',
         'http://38.75.136.137:98/gslb/dsdqpub/shsshd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E7%94%9F%E6%B4%BB%E6%97%B6%E5%B0%9A.png&w=400&h=600&fit=contain&bg=000'],
        ['电视指南', 1, 'http://198.204.228.26/live/dszn.m3u8',
         'http://192.151.150.154/live/dszn.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E7%94%B5%E8%A7%86%E6%8C%87%E5%8D%97.png&w=400&h=600&fit=contain&bg=000'],
        ['福建少儿', 8, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=fjse',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E7%A6%8F%E5%BB%BA%E5%B0%91%E5%84%BF.png&w=400&h=600&fit=contain&bg=000'],
        ['福建新闻', 10, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=fjxw',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E7%A6%8F%E5%BB%BA%E6%96%B0%E9%97%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['福建电视剧', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=fjds',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E7%A6%8F%E5%BB%BA%E7%94%B5%E8%A7%86%E5%89%A7.png&w=400&h=600&fit=contain&bg=000'],
        ['福建综合', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=fjzh',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E7%A6%8F%E5%BB%BA%E7%BB%BC%E5%90%88.png&w=400&h=600&fit=contain&bg=000'],
        ['第一剧场', 1, 'http://107.150.60.122/live/dyjc.m3u8',
         'http://198.204.228.26/live/dyjc.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E7%AC%AC%E4%B8%80%E5%89%A7%E5%9C%BA.png&w=400&h=600&fit=contain&bg=000'],
        ['第一财经', 6, 'http://38.75.136.137:98/gslb/dsdqpub/dycjhd.m3u8?auth=testpub',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E7%AC%AC%E4%B8%80%E8%B4%A2%E7%BB%8F.png&w=400&h=600&fit=contain&bg=000'],
        ['老故事', 11, 'http://38.75.136.137:98/gslb/dsdqpub/lgs.m3u8?auth=testpub',
         'http://204.12.221.218:8181/3m1080p/lgs.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E8%80%81%E6%95%85%E4%BA%8B.png&w=400&h=600&fit=contain&bg=000'],
        ['贵州卫视', 3, 'http://107.150.60.122/live/gzwshd.m3u8',
         'http://192.151.150.154/live/gzwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E8%B4%B5%E5%B7%9E%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['辽宁北方', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=lnbf',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E8%BE%BD%E5%AE%81%E5%8C%97%E6%96%B9.png&w=400&h=600&fit=contain&bg=000'],
        ['辽宁卫视', 3, 'http://107.150.60.122/live/lnwshd.m3u8',
         'http://198.204.228.26/live/lnwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E8%BE%BD%E5%AE%81%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['辽宁影视', 4, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=lnys',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E8%BE%BD%E5%AE%81%E5%BD%B1%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['辽宁生活', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=lnsh',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E8%BE%BD%E5%AE%81%E7%94%9F%E6%B4%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['辽宁都市', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=lnds',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E8%BE%BD%E5%AE%81%E9%83%BD%E5%B8%82.png&w=400&h=600&fit=contain&bg=000'],
        ['邵氏动作', 7, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=lbssdz',
         'http://38.75.136.137:98/gslb/dsdqpub/lbssdz.m3u8?auth=testpub', ''],
        ['邵氏喜剧', 7, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=lbssxj',
         'http://38.75.136.137:98/gslb/dsdqpub/lbssxj.m3u8?auth=testpub', ''],
        ['邵氏武侠', 7, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=lbsswx',
         'http://38.75.136.137:98/gslb/dsdqpub/lbsswx.m3u8?auth=testpub', ''],
        ['邵氏电影', 7, 'http://38.75.136.137:98/gslb/dsdqpub/lbssdy.m3u8?auth=testpub',
         '', ''],
        ['都市剧场', 4, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=dsjchd',
         'http://38.75.136.137:98/gslb/dsdqpub/dsjchd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%83%BD%E5%B8%82%E5%89%A7%E5%9C%BA.png&w=400&h=600&fit=contain&bg=000'],
        ['重庆卫视', 3, 'http://107.150.60.122/live/cqwshd.m3u8',
         'http://198.204.228.26/live/cqwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%87%8D%E5%BA%86%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['重庆新闻', 10, 'http://38.75.136.137:98/gslb/dsdqpub/cqxw.m3u8?auth=testpub',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%87%8D%E5%BA%86%E6%96%B0%E9%97%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['重庆汽摩', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=cqqm',
         'http://38.75.136.137:98/gslb/dsdqpub/cqqm.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%87%8D%E5%BA%86%E6%B1%BD%E6%91%A9.png&w=400&h=600&fit=contain&bg=000'],
        ['陈翔六点半', 12, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=hycxldb',
         '', ''],
        ['陕西卫视', 3, 'http://192.151.150.154/live/snwshd.m3u8',
         'http://107.150.60.122/live/snwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%99%95%E8%A5%BF%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['青海卫视', 3, 'http://107.150.60.122/live/qhws.m3u8',
         'http://198.204.228.26/live/qhws.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%9D%92%E6%B5%B7%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['风云剧场', 1, 'http://192.151.150.154/live/fyjc.m3u8',
         'http://198.204.228.26/live/fyjc.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%A3%8E%E4%BA%91%E5%89%A7%E5%9C%BA.png&w=400&h=600&fit=contain&bg=000'],
        ['风云足球', 1, 'http://198.204.228.26/live/fyzq.m3u8',
         'http://192.151.150.154/live/fyzq.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%A3%8E%E4%BA%91%E8%B6%B3%E7%90%83.png&w=400&h=600&fit=contain&bg=000'],
        ['风云音乐', 1, 'http://192.151.150.154/live/fyyy.m3u8',
         'http://107.150.60.122/live/fyyy.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%A3%8E%E4%BA%91%E9%9F%B3%E4%B9%90.png&w=400&h=600&fit=contain&bg=000'],
        ['高尔夫网球', 1, 'http://107.150.60.122/live/gefwq.m3u8',
         'http://198.204.228.26/live/gefwq.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%AB%98%E5%B0%94%E5%A4%AB%E7%BD%91%E7%90%83.png&w=400&h=600&fit=contain&bg=000'],
        ['黑龙江卫视', 3, 'http://107.150.60.122/live/hljwshd.m3u8',
         'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=hljwshd', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%BB%91%E9%BE%99%E6%B1%9F%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['Eurosport 4K 🇷🇸', 13, 'http://events.waastudios.dpdns.org:8877/ch/3f616e3113fc069882055c45895a0f4a/raw',
         '', 'https://i.postimg.cc/g0trnwSW/Eurosport-4K.png'],
        ['Eleven Sports 1 4K 🇵🇱', 13, 'http://events.waastudios.dpdns.org:8877/ch/79eced5a5e8d767e0feaf6cb96cba00a/raw',
         '', 'https://raw.githubusercontent.com/tv-logo/tv-logos/d32e347bb7c4c640dceec23957802ad9182f58a6/countries/international/eleven-sports-1-int.png'],
        ['V Sport UltraHD【非24小时】🇩🇰', 13, 'http://events.waastudios.dpdns.org:8877/ch/0452863f86a222f3c61b6cbc2cf08dd4/raw',
         '', 'https://i.postimg.cc/QC4VcpmZ/v-sport-ultra.png'],
        ['DIGI 4K 🇷🇴', 13, 'http://events.waastudios.dpdns.org:8877/ch/9ccb19bf327e1b35daf1bc391471defe/master.m3u8',
         '', 'https://i.postimg.cc/mgzRQZNB/DIGI-4K.jpg'],
        ['TravelXP 4K 欧洲台 🇷🇺', 13, 'http://events.waastudios.dpdns.org:8877/ch/0e33e1fff98162b2c078711135fd707c/raw',
         '', 'https://raw.githubusercontent.com/tv-logo/tv-logos/refs/heads/main/countries/india/travelxp-4k-in.png'],
        ['Love Nature 4K 🇨🇦', 13, 'http://events.waastudios.dpdns.org:8877/ch/6392c8408cf7b764278824e573ca2c7f/raw',
         '', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/0/0d/Love_Nature_logo_%282025%29.svg/3840px-Love_Nature_logo_%282025%29.svg.png?utm_source=en.wikipedia.org&utm_campaign=index&utm_content=thumbnail'],
        ['Stingray Now 4K 🇨🇦', 13, 'http://events.waastudios.dpdns.org:8877/ch/f76c48d5f16b88ebba45ca80827d50e0/raw',
         '', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/0/02/Stingray_Now_4K.svg/3840px-Stingray_Now_4K.svg.png?utm_source=en.wikipedia.org&utm_campaign=index&utm_content=thumbnail'],
        ['Eurosport 1', 14, 'http://events.waastudios.dpdns.org:8877/ch/acdd71c64721b47c9bd50509bcca822e/raw',
         '', 'https://i.postimg.cc/T1yyLxr3/Eurosport1.png'],
        ['Eurosport 2', 14, 'http://events.waastudios.dpdns.org:8877/ch/9f33b6c4806f1106e221328d8aef52f5/raw',
         '', 'https://i.postimg.cc/jC0jD7xM/Eurosport2.png'],
        ['TNT Sports 1 🇬🇧', 14, 'http://events.waastudios.dpdns.org:8877/ch/149ddddc1ab1638ee4dd7e6b102cdb77/master.m3u8',
         '', 'https://i.postimg.cc/436M6pbc/tnt-sports-1.png'],
        ['TNT Sports 2 🇬🇧', 14, 'http://events.waastudios.dpdns.org:8877/ch/cebc3076f9bb007d1f6317126828b5e0/raw',
         '', 'https://i.postimg.cc/MG7471bQ/tnt-sports-2.png'],
        ['TNT Sports 3 🇬🇧', 14, 'http://events.waastudios.dpdns.org:8877/ch/4ba827b4e510a95a90866684570f8a30/raw',
         '', 'https://i.postimg.cc/k5QZQWFt/tnt-sports-3.png'],
        ['TNT Sports 4 🇬🇧', 14, 'http://events.waastudios.dpdns.org:8877/ch/c7babfb1802fed28f814199324d5edcb/raw',
         '', 'https://i.postimg.cc/QMGwKf5c/tnt-sports-4.png'],
        ['Premier Sports 1 🇬🇧', 14, 'http://events.waastudios.dpdns.org:8877/ch/3231d8866fc70af1aad6842ae3d49e5a/raw',
         '', 'https://i.postimg.cc/N0N3xM6b/Premier-Sports-1.png'],
        ['Premier Sports 2 🇬🇧', 14, 'http://events.waastudios.dpdns.org:8877/ch/6e7635b70ca9a200f845b6f3e0db8268/raw',
         '', 'https://i.postimg.cc/RFNjpBGq/Premier-Sports-2.png'],
        ['Tennis Channel 2 🇺🇸', 14, 'http://events.waastudios.dpdns.org:8877/ch/a5c6512c93850cfef441fb97a0adf714/raw',
         '', 'https://i.postimg.cc/MTQBwKgy/TC2.jpg'],
        ['CBS Sports Golazo Network 🇺🇸', 14, 'http://events.waastudios.dpdns.org:8877/ch/acffbcfdb4697415a3c3166eb7a3330a/raw',
         '', 'https://i.postimg.cc/28427fB9/Golazo-Network.png'],
        ['beIN Sports 1 🇸🇬', 14, 'http://events.waastudios.dpdns.org:8877/ch/1eb0f28d5e281c926ca6efec957f1d50/master.m3u8',
         '', 'https://i.postimg.cc/4yKHgxtY/638_wbg_c_693ae9bf65.png'],
        ['beIN Sports 2 🇸🇬', 14, 'http://events.waastudios.dpdns.org:8877/ch/7a0b05851181d04269da85beec024feb/master.m3u8',
         '', 'https://i.postimg.cc/sxBGrgSB/639_wbg_c_c934cb40d8.png'],
        ['beIN Sports 3 🇸🇬', 14, 'http://events.waastudios.dpdns.org:8877/ch/cfe43301c980d9b50ac8abd2ac96d5c7/master.m3u8',
         '', 'https://i.postimg.cc/JnYHvkyw/643_wbg_c_5e0adf46dd.png'],
        ['NBC 4 New York', 15, 'http://events.waastudios.dpdns.org:8877/ch/9efa21f8808fe5e5331f6b10e7015f52/master.m3u8',
         '', 'https://i.postimg.cc/9FR0Tywt/WNBC-NY.png'],
        ['NBC 4 Los Angeles', 15, 'http://events.waastudios.dpdns.org:8877/ch/133fdf5a80842fc01b9e79de9c24ba00/master.m3u8',
         '', 'https://i.postimg.cc/MZrXv9HW/WNBC-LA.png'],
        ['NBC Bay Area', 15, 'http://events.waastudios.dpdns.org:8877/ch/326e0cc50aead58a34c5e86472441b96/master.m3u8',
         '', 'https://i.postimg.cc/vm6yPddn/KNTV-BAY.png'],
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        ['Telemundo 51 Miami', 15, 'http://events.waastudios.dpdns.org:8877/ch/42585ba120a9584122e07c6f200990b4/master.m3u8',
         '', 'https://i.postimg.cc/QN2qfx3Z/Telemundo-51.png'],
        ['Universo East', 15, 'http://events.waastudios.dpdns.org:8877/ch/7f82c62f0c74fdde749f8acd6087618c/master.m3u8',
         '', 'https://i.postimg.cc/GpbSGhNx/Universo.png'],
        ['NBC Sports Bay Area', 15, 'http://events.waastudios.dpdns.org:8877/ch/81b6cafe79de31526058406f2f1c442d/master.m3u8',
         '', 'https://i.postimg.cc/fLFPgTg4/NBC-Sports-Bay-Area.png'],
        ['NBC Sports Philadelphia', 15, 'http://events.waastudios.dpdns.org:8877/ch/fb38d28d4497dff6f5d49a085c225389/master.m3u8',
         '', 'https://i.postimg.cc/Z5rwFLSb/NBC-Sports-Philadelphia.png'],
        ['NBC Sports Boston', 15, 'http://events.waastudios.dpdns.org:8877/ch/2edc599212fcc48bffe4c87625836fe4/master.m3u8',
         '', 'https://i.postimg.cc/rp17skmY/NBC-Sports-Boston.png'],
        ['NBC Sports California', 15, 'http://events.waastudios.dpdns.org:8877/ch/fc5ce94ba3589c50ec40c5dc338e0c76/master.m3u8',
         '', 'https://i.postimg.cc/jjcvBdCt/NBC-Sports-California.png'],
        ['CGTN英语', 10, 'https://english-livebkali.cgtn.com/live/encgtn_0.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2FCGTN.png&w=400&h=600&fit=contain&bg=000'],
        ['CGTN纪录', 10, 'https://english-livebkali.cgtn.com/live/doccgtn_0.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2FCGTNDOC.png&w=400&h=600&fit=contain&bg=000'],
        ['CGTN西语', 10, 'https://0472.org/hls/cgtnx.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2FCGTN%25E8%25A5%25BF%25E8%25AF%25AD.png&w=400&h=600&fit=contain&bg=000'],
        ['CGTN法语', 10, 'https://0472.org/hls/cgtnf.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2FCGTN%25E6%25B3%2595%25E8%25AF%25AD.png&w=400&h=600&fit=contain&bg=000'],
        ['CGTN阿语', 10, 'https://0472.org/hls/cgtna.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2FCGTN%25E9%2598%25BF%25E8%25AF%25AD.png&w=400&h=600&fit=contain&bg=000'],
        ['CGTN俄语', 10, 'https://0472.org/hls/cgtne.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2FCGTN%25E4%25BF%2584%25E8%25AF%25AD.png&w=400&h=600&fit=contain&bg=000'],
        ['苏州4K', 2, 'https://tylive.kan0512.com/norecord/csztv4k_4k.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%25E8%258B%258F%25E5%25B7%259E4K.png&w=400&h=600&fit=contain&bg=000'],
        ['河北4K', 2, 'https://event.pull.hebtv.com:443/live/live101.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%25E6%25B2%25B3%25E5%258C%2597%25E5%258D%25AB%25E8%25A7%2586.png&w=400&h=600&fit=contain&bg=000'],
    ]
    FEEDS = [
        {"id": 'feed_cctv', "name": '🔥 央视高清·全频道连刷', "c": 0,
         "svg": ('央视综合连刷', 'CCTV · 央视全频道自动切台', '#ff0844', '#ffb199')},
        {"id": 'feed_satellite', "name": '✨ 全国卫视·高分频道连刷', "c": 3,
         "svg": ('全国卫视连刷', '卫视高清 · 精彩连播自动切台', '#6a11cb', '#2575fc')},
        {"id": 'feed_sports_4k', "name": '⚽ 体育电竞·4K海外赛事连刷', "c": 13,
         "svg": ('4K赛事连刷', '海外体育 · 4K超高清秒开切台', '#13547a', '#80d0c7')},
    ]
    UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "直播电视"
        self.siteUrl = "https://live.fanmingming.cn"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.options = {}
        self._by_name = {}
        for ch in self.CHANNELS:
            self._by_name[ch[0]] = ch

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif extend:
            text = str(extend).strip()
            if text.startswith("http"):
                self.options = {"host": text}
            else:
                try:
                    parsed = json.loads(text)
                    self.options = parsed if isinstance(parsed, dict) else {}
                except Exception:
                    self.options = {}
        host = str(self.options.get("host") or "").strip()
        if host.startswith("http"):
            self.siteUrl = host.rstrip("/")
        return None

    def isVideoFormat(self, url):
        path = urlsplit(str(url or "")).path.lower()
        return path.endswith((".m3u8", ".mpd", ".mp4", ".mkv", ".flv", ".mp3", ".m4a", ".aac"))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        return None

    def _by_cat(self, ci):
        rows = [ch for ch in self.CHANNELS if ch[1] == ci]
        rows.sort(key=functools.cmp_to_key(lambda a, b: nat_cmp(a[0], b[0])))
        return rows

    def _svg_cover(self, title, sub, c1, c2):
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="600" height="340" viewBox="0 0 600 340">'
               '<defs>'
               '<linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%">'
               '<stop offset="0%" stop-color="' + c1 + '" />'
               '<stop offset="100%" stop-color="' + c2 + '" />'
               '</linearGradient>'
               '</defs>'
               '<rect width="100%" height="100%" fill="url(#g)" />'
               '<circle cx="300" cy="130" r="46" fill="rgba(255,255,255,0.18)" />'
               '<polygon points="288,110 322,130 288,150" fill="#ffffff" />'
               '<text x="50%" y="225" font-family="-apple-system,BlinkMacSystemFont,PingFang SC,sans-serif" font-size="28" font-weight="bold" fill="#ffffff" text-anchor="middle">' + title + '</text>'
               '<text x="50%" y="265" font-family="-apple-system,BlinkMacSystemFont,PingFang SC,sans-serif" font-size="16" fill="rgba(255,255,255,0.85)" text-anchor="middle">' + sub + '</text>'
               '</svg>')
        return "data:image/svg+xml;utf8," + urllib.parse.quote(svg, safe="-_.!~*'()")

    def _feed_poster(self, feed):
        subs = self._by_cat(feed["c"])
        if subs and subs[0][4]:
            return subs[0][4]
        svg = feed["svg"]
        return self._svg_cover(svg[0], svg[1], svg[2], svg[3])

    def _feed_cards(self):
        cards = []
        for feed in self.FEEDS:
            cards.append({
                "vod_id": feed["id"],
                "vod_name": feed["name"],
                "vod_pic": self._feed_poster(feed),
                "vod_remarks": format_remarks(self.brandName, "自动切台"),
                "style": {"type": "rect", "ratio": 1.78}
            })
        return cards

    def _channel_card(self, ch):
        return {
            "vod_id": ch[0],
            "vod_name": ch[0],
            "vod_pic": ch[4],
            "vod_remarks": format_remarks(self.brandName, "直播中"),
            "style": {"type": "rect", "ratio": 1.78}
        }

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        return page

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def _rows_result(self, rows, page):
        total = len(rows)
        if not total:
            return self._empty(page)
        pagecount = -(-total // PAGE_SIZE)
        if page > pagecount:
            return self._empty(page)
        start = (page - 1) * PAGE_SIZE
        cards = [self._channel_card(ch) for ch in rows[start:start + PAGE_SIZE]]
        return {"list": cards, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": total}

    def homeContent(self, filter):
        classes = [{"type_id": "continuous_feed", "type_name": "📺 连刷模式"}]
        for i, name in enumerate(self.CATS):
            classes.append({"type_id": "c" + str(i), "type_name": name})
        return {"class": classes}

    def homeVideoContent(self):
        return {"list": self._feed_cards()}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        tid = str(tid or "")
        if tid == "continuous_feed":
            if page > 1:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                return self._empty(page)
            cards = self._feed_cards()
            return {"list": cards, "page": 1, "pagecount": 1, "limit": PAGE_SIZE, "total": len(cards)}
        ci = -1
        if tid.startswith("c"):
            try:
                ci = int(tid[1:])
            except Exception:
                ci = -1
        if ci < 0 or ci >= len(self.CATS):
            return self._empty(page)
        return self._rows_result(self._by_cat(ci), page)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._empty(page)
        lowered = keyword.lower()
        hits = [ch for ch in self.CHANNELS if lowered in ch[0].lower()]
        hits.sort(key=functools.cmp_to_key(lambda a, b: nat_cmp(a[0], b[0])))
        return self._rows_result(hits, page)

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _clean_element(self, text):
        cleaned = _fold(text).replace("导演", "导·演")
        if _COUNT_RE.search(cleaned):
            return ""
        return cleaned

    def _structured_body(self, elements):
        parts = []
        for element in elements:
            cleaned = self._clean_element(element)
            if cleaned:
                parts.append(cleaned)
        line = " · ".join(parts)
        while line and _summary_banned(line):
            segments = line.split(" · ")
            kept = [seg for seg in segments if not _summary_banned(seg)]
            if len(kept) == len(segments):
                kept = segments[:-1]
            line = " · ".join(kept)
        return line

    def _intro_body(self, intro):
        lines = []
        for raw_line in str(intro or "").splitlines():
            line = _fold(raw_line)
            if not line:
                continue
            if "导演" in line:
                continue
            if _COUNT_RE.search(line):
                continue
            lines.append(line)
        joined = _fold(" ".join(lines))
        if joined and not _summary_banned(joined):
            return joined
        return ""

    def _build_content(self, intro, elements):
        body = self._intro_body(intro)
        if not body:
            body = self._structured_body(elements)
        lines = self._brand_block()
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _ep(self, name, value):
        clean_name = str(name).replace("$", "").replace("#", "").strip()
        return "%s$%s" % (clean_name, value)

    def _detail(self, video_id):
        vid = str(video_id or "")
        if not vid:
            raise ValueError("empty video id")
        feed = None
        for candidate in self.FEEDS:
            if candidate["id"] == vid:
                feed = candidate
                break
        if vid.startswith("feed_") or feed is not None:
            if feed is None:
                raise ValueError("未找到该连刷频道")
            subs = self._by_cat(feed["c"])
            if not subs:
                raise RuntimeError("该连刷频道暂无在线频道")
            eps = []
            for i, ch in enumerate(subs):
                eps.append(self._ep("%s. %s" % (i + 1, ch[0]), ch[0]))
            poster = subs[0][4] if subs[0][4] else self._feed_poster(feed)
            elements = [
                "标题：%s" % feed["name"],
                "分类：%s" % self.CATS[feed["c"]],
                "片源：🦋 连续切台专线",
                "编号：%s" % feed["id"]
            ]
            vod = {
                "vod_id": feed["id"],
                "vod_name": feed["name"],
                "vod_pic": poster,
                "vod_bg": poster,
                "vod_background": poster,
                "vod_banner": poster,
                "vod_actor": self.brandActor,
                "vod_director": self.brandDirector,
                "vod_remarks": format_remarks(self.brandName, "自动切台"),
                "vod_content": self._build_content("", elements),
                "vod_play_from": "🦋 连续切台专线",
                "vod_play_url": "#".join(eps),
                "type_name": "电视直播",
                "vod_tag": "电视直播"
            }
            return {"list": [vod]}
        cur = self._by_name.get(vid)
        if cur is None:
            raise ValueError("未找到该频道")
        cat_name = self.CATS[cur[1]]
        sibs = self._by_cat(cur[1])
        idx = 0
        for j, sib in enumerate(sibs):
            if sib[0] == cur[0]:
                idx = j
                break
        ordered = sibs[idx:] + sibs[:idx]
        play_from = ["🦋 蝴蝶首选·" + cat_name]
        play_url = ["#".join(self._ep(ch[0], ch[0]) for ch in ordered)]
        bak = [ch for ch in ordered if ch[3]]
        if bak:
            play_from.append("🦋 备用高速线路")
            play_url.append("#".join(self._ep("%s (备线)" % ch[0], "bak:%s" % ch[0]) for ch in bak))
        elements = [
            "标题：%s" % cur[0],
            "分类：%s" % cat_name,
            "片源：%s" % play_from[0],
            "编号：%s" % cur[0]
        ]
        vod = {
            "vod_id": cur[0],
            "vod_name": cur[0],
            "vod_pic": cur[4],
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "vod_bg": cur[4],
            "vod_background": cur[4],
            "vod_banner": cur[4],
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, "正在播出"),
            "vod_content": self._build_content("", elements),
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url),
            "type_name": cat_name,
            "vod_tag": cat_name
        }
        return {"list": [vod]}

    def detailContent(self, ids):
        if isinstance(ids, str):
            ids = [ids]
        if not ids:
            return {"list": []}
        try:
            responses = [self._detail(video_id) for video_id in ids]
        except Exception as e:
            return {"list": [], "msg": str(e)}
        merged = []
        for response in responses:
            merged.extend(response.get("list", []))
        result = dict(responses[0])
        result["list"] = merged
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        text = str(id or "")
        use_bak = False
        name = text
        if text.startswith("bak:"):
            use_bak = True
            name = text[4:]
        cur = self._by_name.get(name)
        if cur is None:
            return {"parse": 0, "url": "", "msg": "未找到该频道"}
        url = (cur[3] or cur[2]) if use_bak else cur[2]
        if not url:
            return {"parse": 0, "url": "", "msg": "该频道暂无可用线路"}
        result = {"parse": 0, "url": url, "header": {"User-Agent": self.UA}}
        path = urlsplit(url).path.lower()
        if not path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            result["format"] = "hls"
        return result

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

# ===== 兼容垫片（2026-12-18）：壳不提供 self.net/proxyUrl/lxml 时用 requests 兜底，内容逻辑不动 =====
try:
    import time as _compat_time
    import json as _compat_json
    import re as _compat_re
    from concurrent.futures import ThreadPoolExecutor as _CompatPool

    class _CompatSession(object):
        def __init__(self, net):
            self._net = net
            self._cookies = {}

        def req(self, url, options=None):
            opts = dict(options or {})
            opts["_session_cookies"] = self._cookies
            resp = self._net.req(url, opts)
            try:
                for k, v in (resp.get("_cookies") or {}).items():
                    self._cookies[k] = v
            except Exception:
                pass
            return resp

        def close(self):
            self._cookies = {}

    class _CompatNet(object):
        _cache = {}

        def __init__(self):
            self._session = None
            self._cookies = {}

        def _do(self, url, options):
            import requests as _rq
            opts = dict(options or {})
            headers = dict(opts.get("headers") or {})
            timeout_ms = opts.get("timeout") or 8000
            try:
                timeout = max(1.0, float(timeout_ms) / 1000.0)
            except Exception:
                timeout = 8.0
            method = str(opts.get("method") or "GET").upper()
            data = opts.get("data", opts.get("body"))
            if data is None and method != "GET":
                data = opts.get("json")
            params = opts.get("params")
            cookies = dict(self._cookies)
            cookies.update(opts.get("_session_cookies") or {})
            if isinstance(opts.get("cookie"), dict):
                cookies.update(opts["cookie"])
            kwargs = {"headers": headers, "timeout": (3, timeout),
                      "verify": False, "allow_redirects": opts.get("redirect", True) is not False}
            if params:
                kwargs["params"] = params
            if cookies:
                kwargs["cookies"] = cookies
            if data is not None:
                if opts.get("postType") == "json" or isinstance(data, (dict, list)):
                    kwargs["json"] = data
                else:
                    kwargs["data"] = data
            sess = _rq.Session()
            try:
                sess.proxies = {}
            except Exception:
                pass
            r = sess.request(method, url, **kwargs)
            try:
                for c in r.cookies:
                    self._cookies[c.name] = c.value
            except Exception:
                pass
            hdrs = dict(r.headers)
            raw = r.content or b""
            if opts.get("buffer"):
                content = raw
            else:
                enc = opts.get("charset") or opts.get("encoding") or r.encoding or "utf-8"
                try:
                    content = raw.decode(enc, "replace")
                except Exception:
                    content = raw.decode("utf-8", "replace")
            return {"code": r.status_code, "content": content, "error": "",
                    "headers": hdrs, "url": r.url,
                    "_cookies": dict(self._cookies)}

        def req(self, url, options=None):
            try:
                return self._do(url, options)
            except Exception as e:
                return {"code": 0, "content": b"" if (options or {}).get("buffer") else "",
                        "error": str(e), "headers": {}, "url": url, "_cookies": {}}

        def json(self, url, options=None):
            resp = self.req(url, options)
            content = resp.get("content")
            if isinstance(content, bytes):
                content = content.decode("utf-8", "replace")
            return _compat_json.loads(content)

        def cached(self, key, options, fn):
            ttl_ms = (options or {}).get("ttl") or 300000
            now = _compat_time.time()
            hit = _CompatNet._cache.get(key)
            if hit and now - hit[0] < float(ttl_ms) / 1000.0:
                return hit[1]
            val = fn()
            _CompatNet._cache[key] = (now, val)
            return val

        def peek(self, key):
            hit = _CompatNet._cache.get(key)
            return hit[1] if hit else None

        def clearCache(self, key=None):
            if key is None:
                _CompatNet._cache.clear()
            else:
                _CompatNet._cache.pop(key, None)

        def sleep(self, ms):
            try:
                _compat_time.sleep(max(0.0, float(ms) / 1000.0))
            except Exception:
                pass

        def batch(self, reqs, concurrency=4):
            reqs = list(reqs or [])
            def one(item):
                if isinstance(item, dict):
                    return self.req(item.get("url", ""), item.get("options"))
                return self.req(str(item), None)
            if not reqs:
                return []
            with _CompatPool(max_workers=max(1, min(int(concurrency or 4), 8))) as pool:
                return list(pool.map(one, reqs))

        def map(self, items, fn, concurrency=4):
            items = list(items or [])
            if not items:
                return []
            def one(pair):
                i, it = pair
                try:
                    return fn(it, i)
                except Exception:
                    return None
            with _CompatPool(max_workers=max(1, min(int(concurrency or 4), 8))) as pool:
                return list(pool.map(one, list(enumerate(items))))

        def getCookie(self, url):
            return "; ".join("%s=%s" % kv for kv in self._cookies.items())

        def session(self):
            return _CompatSession(self)

    # ---- lxml etree 兜底：html.parser 建树 + 常用 xpath 子集 ----
    from html.parser import HTMLParser as _CompatHTMLParser

    class _CompatNode(object):
        _VOID = {"img", "br", "hr", "input", "meta", "link", "source", "area", "base", "col", "embed", "track", "wbr"}

        def __init__(self, tag, attrs=None, parent=None):
            self.tag = tag
            self.attrib = dict(attrs or [])
            self.parent = parent
            self.children = []
            self._texts = []
            self.tail = ""

        @property
        def text(self):
            return "".join(self._texts) if self._texts else None

        def get(self, name, default=None):
            return self.attrib.get(name, default)

        def itertext(self):
            if self._texts:
                yield "".join(self._texts)
            for c in self.children:
                for t in c.itertext():
                    yield t
                if c.tail:
                    yield c.tail

        def _descendants(self):
            for c in self.children:
                yield c
                for d in c._descendants():
                    yield d

        def xpath(self, expr):
            return _compat_xpath(self, expr)

    class _CompatTreeBuilder(_CompatHTMLParser):
        def __init__(self):
            _CompatHTMLParser.__init__(self, convert_charrefs=True)
            self.root = _CompatNode("html")
            self.stack = [self.root]

        def handle_starttag(self, tag, attrs):
            node = _CompatNode(tag, attrs, self.stack[-1])
            self.stack[-1].children.append(node)
            if tag not in _CompatNode._VOID:
                self.stack.append(node)

        def handle_startendtag(self, tag, attrs):
            self.stack[-1].children.append(_CompatNode(tag, attrs, self.stack[-1]))

        def handle_endtag(self, tag):
            for i in range(len(self.stack) - 1, 0, -1):
                if self.stack[i].tag == tag:
                    del self.stack[i:]
                    break

        def handle_data(self, data):
            if not data:
                return
            cur = self.stack[-1]
            if cur.children:
                cur.children[-1].tail += data
            else:
                cur._texts.append(data)

    def _compat_pred(node, pred):
        pred = pred.strip()
        # or / and（顶层拆分）
        for op in (" or ", " and "):
            parts, depth, last = [], 0, 0
            i = 0
            while i < len(pred):
                if pred[i] in "([":
                    depth += 1
                elif pred[i] in ")]":
                    depth -= 1
                elif depth == 0 and pred.startswith(op, i):
                    parts.append(pred[last:i]); last = i + len(op); i = last; continue
                i += 1
            if parts:
                parts.append(pred[last:])
                vals = [_compat_pred(node, p) for p in parts]
                return any(vals) if op == " or " else all(vals)
        m = _compat_re.match(r"contains\(@([\w-]+),\s*['\"](.*?)['\"]\)$", pred)
        if m:
            return m.group(2) in (node.attrib.get(m.group(1)) or "")
        m = _compat_re.match(r"starts-with\(@([\w-]+),\s*['\"](.*?)['\"]\)$", pred)
        if m:
            return (node.attrib.get(m.group(1)) or "").startswith(m.group(2))
        m = _compat_re.match(r"contains\(text\(\),\s*['\"](.*?)['\"]\)$", pred)
        if m:
            return m.group(1) in "".join(node.itertext())
        m = _compat_re.match(r"@([\w-]+)\s*=\s*['\"](.*?)['\"]$", pred)
        if m:
            return node.attrib.get(m.group(1)) == m.group(2)
        m = _compat_re.match(r"@([\w-]+)$", pred)
        if m:
            return m.group(1) in node.attrib
        if pred.startswith(".//"):
            return len(_compat_xpath(node, pred)) > 0
        if _compat_re.match(r"^[\w-]+$", pred):
            return any(c.tag == pred for c in node.children)
        return True

    def _compat_xpath(context, expr):
        expr = (expr or "").strip()
        # following::tag[n]
        m = _compat_re.match(r"following::([\w-]+)(?:\[(\d+)\])?$", expr)
        if m:
            root = context
            while root.parent is not None:
                root = root.parent
            all_nodes = list(root._descendants())
            try:
                idx = all_nodes.index(context)
            except ValueError:
                idx = -1
            found = [n for n in all_nodes[idx + 1:] if m.group(1) == "*" or n.tag == m.group(1)]
            if m.group(2):
                n = int(m.group(2)) - 1
                return found[n:n + 1]
            return found
        # 拆步骤：// 与 /
        steps = []
        i = 0
        axis = "child"
        if expr.startswith(".//"):
            axis = "desc"; i = 3
        elif expr.startswith("//"):
            axis = "desc"; i = 2
        elif expr.startswith("./"):
            i = 2
        elif expr.startswith("/"):
            i = 1
        buf, depth = "", 0
        while i < len(expr):
            ch = expr[i]
            if ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
            if ch == "/" and depth == 0:
                steps.append((axis, buf)); buf = ""
                if expr.startswith("//", i):
                    axis = "desc"; i += 2
                else:
                    axis = "child"; i += 1
                continue
            buf += ch; i += 1
        if buf:
            steps.append((axis, buf))
        current = [context]
        for axis, step in steps:
            step = step.strip()
            if not step:
                continue
            m = _compat_re.match(r"^([\w*-]+)((?:\[.*\])?)$", step, _compat_re.S)
            if not m:
                return []
            tag, preds_raw = m.group(1), m.group(2)
            preds = _compat_re.findall(r"\[([^\]]*)\]", preds_raw)
            nxt = []
            for node in current:
                cands = list(node._descendants()) if axis == "desc" else list(node.children)
                for c in cands:
                    if tag != "*" and c.tag != tag:
                        continue
                    if all(_compat_pred(c, p) for p in preds if not p.strip().isdigit()):
                        nxt.append(c)
            # 位置谓词 [n]
            for p in preds:
                if p.strip().isdigit():
                    n = int(p.strip()) - 1
                    nxt = nxt[n:n + 1]
            current = nxt
        return current

    class _CompatEtree(object):
        @staticmethod
        def HTML(text):
            if isinstance(text, bytes):
                text = text.decode("utf-8", "replace")
            parser = _CompatTreeBuilder()
            try:
                parser.feed(text or "")
                parser.close()
            except Exception:
                pass
            return parser.root

    def _compat_install(spider):
        try:
            if getattr(spider, "net", None) is None:
                spider.net = _CompatNet()
        except Exception:
            pass
        try:
            if not callable(getattr(spider, "proxyUrl", None)):
                def _proxy_url(param, _s=spider):
                    try:
                        url = param.get("url", "") if isinstance(param, dict) else str(param)
                        typ = param.get("type", "img") if isinstance(param, dict) else "img"
                        getter = getattr(_s, "getProxyUrl", None)
                        if callable(getter):
                            base = getter()
                            if base:
                                from urllib.parse import quote as _q
                                sep = "&" if "?" in base else "?"
                                return base + sep + "type=" + str(typ) + "&url=" + _q(str(url), safe="")
                        return url
                    except Exception:
                        return param.get("url", "") if isinstance(param, dict) else str(param)
                spider.proxyUrl = _proxy_url
        except Exception:
            pass

    if globals().get("etree", True) is None:
        etree = _CompatEtree

    _compat_orig_init = Spider.__init__ if "__init__" in Spider.__dict__ else None
    _compat_orig_spider_init = Spider.init if "init" in Spider.__dict__ else None

    def _compat_wrapped_init(self, *args, **kwargs):
        _compat_install(self)
        if _compat_orig_init is not None:
            _compat_orig_init(self, *args, **kwargs)
        _compat_install(self)

    def _compat_wrapped_spider_init(self, *args, **kwargs):
        _compat_install(self)
        result = None
        if _compat_orig_spider_init is not None:
            result = _compat_orig_spider_init(self, *args, **kwargs)
        _compat_install(self)
        return result

    Spider.__init__ = _compat_wrapped_init
    Spider.init = _compat_wrapped_spider_init
except Exception:
    pass
# ===== 兼容垫片结束 =====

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
