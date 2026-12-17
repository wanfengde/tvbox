# 网易云音乐 FongMi 爬虫 v1.1.2（Roman，2026-12-04）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import base64
import hashlib
import json
import os
import re
import time
from urllib.parse import quote, unquote

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
APP_UA = "NeteaseMusic/8.10.55 /android (Linux; Android 13)"
DEFAULT_HOST = "https://music.163.com"
PAGE_SIZE = 30

CHARTS = [
    ("19723756", "飙升榜"),
    ("3778678", "热歌榜"),
    ("3779629", "新歌榜"),
    ("2884035", "原创榜"),
    ("991319590", "中文说唱榜"),
    ("1978921795", "电音榜"),
    ("71384707", "古典榜"),
    ("71385702", "ACG榜"),
    ("745956260", "韩语榜"),
    ("2809513713", "欧美热歌榜"),
    ("21845217", "KTV唛榜"),
    ("60198", "Billboard榜"),
]

DJ_CATS = [
    ("10001", "有声书"),
    ("3088097", "广播剧"),
    ("3080097", "故事"),
    ("3", "情感"),
    ("2", "音乐播客"),
    ("8", "脱口秀"),
    ("2001", "创作翻唱"),
    ("10002", "电音"),
    ("11", "知识"),
    ("3001", "二次元"),
    ("14", "明星专区"),
    ("6", "生活"),
    ("13", "亲子"),
    ("3087096", "资讯"),
    ("3080098", "人文历史"),
    ("3083097", "娱乐"),
    ("3088098", "相声曲艺"),
    ("3081098", "其他"),
    ("3148096", "文学出版"),
]

TIERS = [
    ("jymaster", "超清母带", 999000),
    ("jyeffect", "高清臻音", 999000),
    ("hires", "Hi-Res", 999000),
    ("lossless", "无损", 999000),
    ("exhigh", "极高", 320000),
    ("standard", "标准", 128000),
]
DJ_TIER_IDS = ["standard", "exhigh", "lossless", "hires"]

CAT_DAILY = "nme:daily"
CAT_RECPL = "nme:recpl"
CAT_PLAZA = "nme:plaza"
CAT_ARTISTS = "nme:artists"
CAT_DJ = "nme:dj"
CAT_LIKED = "nme:liked"
CAT_COLLECT = "nme:collect"

HINT_COOKIE_BAD = "Cookie 无效或已过期：请在模块设置里重新填写网易云 Cookie（电脑网页版 music.163.com 登录后取 MUSIC_U）。"
TRIAL_MSG = "这首歌只有试听片段，完整版要会员：在模块设置里填入网易云 Cookie（电脑网页版 music.163.com 登录后取 MUSIC_U）再试"

WEAPI_NONCE = b"0CoJUm6Qyw8W8jud"
WEAPI_IV = b"0102030405060708"
WEAPI_MOD = int(
    "00e0b509f6259df8642dbc35662901477df22677ec152b5ff68ace615bb7b725152b3ab17a876aea8a5aa76d2e417629ec4e"
    "e341f56135fccf695280104e0312ecbda92557c93870114af6c9d05c4f7f0c3685b7a46bee255932575cce10b424d813cfe4"
    "875d3e82047b97ddef52741d546b8e289dc6935b3ece0462db0a22b8e7",
    16,
)
WEAPI_EXP = 0x010001

EAPI_PATH = "/api/song/enhance/player/url/v1"
EAPI_KEY = b"e82ckenh8dichen8"
EAPI_URL = "https://interface3.music.163.com/eapi/song/enhance/player/url/v1"
EAPI_COOKIE_TAIL = "os=android; appver=8.10.55; osver=13; deviceId=pyncm!; channel=netease"

RECT_SQUARE = 1.0
RECT_ARTIST = 1.23

HOME_CARDS = [
    {
        "vod_id": "sg@@3460493895@@0@@chart@@3778678@@@@@@%E5%86%AC%E5%A4%A9%E5%8F%88%E6%9D%A5%E4%B8%B4@@%E7%BD%97%E8%A8%80@@%E5%86%AC%E5%A4%A9%E5%8F%88%E6%9D%A5%E4%B8%B4@@https%3A%2F%2Fp1.music.126.net%2FTnaPKtQVBg_kT3OOpxtH0Q%3D%3D%2F109951174269909108.jpg@@8@@Hi-Res",
        "vod_name": "冬天又来临",
        "vod_pic": "https://p1.music.126.net/TnaPKtQVBg_kT3OOpxtH0Q==/109951174269909108.jpg",
        "vod_remarks": "Hi-Res · 罗言 · 冬天又来临",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@1973665667@@1@@chart@@3778678@@@@@@%E6%B5%B7%E5%B1%BF%E4%BD%A0@@%E9%A9%AC%E4%B9%9F_Crabbit@@%E6%B5%B7%E5%B1%BF%E4%BD%A0@@https%3A%2F%2Fp1.music.126.net%2FRfguLkQJ8aMVkiIaxdy70Q%3D%3D%2F109951170483263672.jpg@@8@@Hi-Res",
        "vod_name": "海屿你",
        "vod_pic": "https://p1.music.126.net/RfguLkQJ8aMVkiIaxdy70Q==/109951170483263672.jpg",
        "vod_remarks": "Hi-Res · 马也_Crabbit · 海屿你",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@1842728629@@2@@chart@@3778678@@@@@@%E5%A6%82%E6%9E%9C%E5%91%A2@@%E9%83%91%E6%B6%A6%E6%B3%BD@@%E5%A6%82%E6%9E%9C%E5%91%A2@@https%3A%2F%2Fp1.music.126.net%2F-xMsNLpquZTmMZlIztTgHg%3D%3D%2F109951165953469081.jpg@@8@@%E6%97%A0%E6%8D%9F",
        "vod_name": "如果呢",
        "vod_pic": "https://p1.music.126.net/-xMsNLpquZTmMZlIztTgHg==/109951165953469081.jpg",
        "vod_remarks": "无损 · 郑润泽 · 如果呢",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@3448039922@@4@@chart@@3778678@@@@@@%E8%8C%89%E8%8C%89@@Nzwin%20%E9%BB%84%E8%B7%83%E6%88%90@@%E8%8C%89%E8%8C%89@@https%3A%2F%2Fp1.music.126.net%2Fx9H0NVxO5ha9wWCOvW1-eQ%3D%3D%2F109951174106566868.jpg@@8@@Hi-Res",
        "vod_name": "茉茉",
        "vod_pic": "https://p1.music.126.net/x9H0NVxO5ha9wWCOvW1-eQ==/109951174106566868.jpg",
        "vod_remarks": "Hi-Res · Nzwin 黄跃成 · 茉茉",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@3448738711@@5@@chart@@3778678@@@@@@%E6%97%A0%20%E6%84%8F@@%E5%8A%A0%E6%9C%A8%2FDemxntia@@%E6%97%A0%20%E6%84%8F@@https%3A%2F%2Fp1.music.126.net%2FucdEaYKU_dL0U2ae-wSRCQ%3D%3D%2F109951174184824841.jpg@@8@@Hi-Res",
        "vod_name": "无 意",
        "vod_pic": "https://p1.music.126.net/ucdEaYKU_dL0U2ae-wSRCQ==/109951174184824841.jpg",
        "vod_remarks": "Hi-Res · 加木/Demxntia · 无 意",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@2741144144@@7@@chart@@3778678@@@@@@99@@TizzyT@@99@@https%3A%2F%2Fp1.music.126.net%2FD-kiZM7mbHrqdB6X8Yoi8Q%3D%3D%2F109951171947326885.jpg@@8@@Hi-Res",
        "vod_name": "99",
        "vod_pic": "https://p1.music.126.net/D-kiZM7mbHrqdB6X8Yoi8Q==/109951171947326885.jpg",
        "vod_remarks": "Hi-Res · TizzyT · 99",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@488249475@@9@@chart@@3778678@@@@@@%E5%93%AA%E9%87%8C%E9%83%BD%E6%98%AF%E4%BD%A0@@%E9%98%9F%E9%95%BF@@%E5%93%AA%E9%87%8C%E9%83%BD%E6%98%AF%E4%BD%A0@@https%3A%2F%2Fp2.music.126.net%2FlnOnBbP_H-052Hv5ls-QjA%3D%3D%2F109951162964628408.jpg@@8@@%E6%97%A0%E6%8D%9F",
        "vod_name": "哪里都是你",
        "vod_pic": "https://p2.music.126.net/lnOnBbP_H-052Hv5ls-QjA==/109951162964628408.jpg",
        "vod_remarks": "无损 · 队长 · 哪里都是你",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@3456047164@@10@@chart@@3778678@@@@@@Hong%20Kong%20%28feat.%20%E7%8E%8B%E8%8F%B2%E5%AD%A3%E5%80%99%E9%A3%8E%29@@The%20Weeknd@@Hong%20Kong%20%28feat.%20%E7%8E%8B%E8%8F%B2%E5%AD%A3%E5%80%99%E9%A3%8E%29@@https%3A%2F%2Fp2.music.126.net%2F12-Tl1d-BT-_AwXMl7-MzQ%3D%3D%2F109951174206326909.jpg@@8@@Hi-Res",
        "vod_name": "Hong Kong (feat. 王菲季候风)",
        "vod_pic": "https://p2.music.126.net/12-Tl1d-BT-_AwXMl7-MzQ==/109951174206326909.jpg",
        "vod_remarks": "Hi-Res · The Weeknd · Hong Kong (feat. 王菲季候风)",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@1456890009@@12@@chart@@3778678@@@@@@%E7%BD%97%E7%94%9F%E9%97%A8%EF%BC%88Follow%EF%BC%89@@%E6%A2%A8%E5%86%BB%E7%B4%A7%2FWiz_H%E5%BC%A0%E5%AD%90%E8%B1%AA@@%E7%BD%97%E7%94%9F%E9%97%A8%EF%BC%88Follow%EF%BC%89@@https%3A%2F%2Fp1.music.126.net%2FyN1ke1xYMJ718FiHaDWtYQ%3D%3D%2F109951165076380471.jpg@@8@@Hi-Res",
        "vod_name": "罗生门（Follow）",
        "vod_pic": "https://p1.music.126.net/yN1ke1xYMJ718FiHaDWtYQ==/109951165076380471.jpg",
        "vod_remarks": "Hi-Res · 梨冻紧/Wiz_H张子豪 · 罗生门（Follow）",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@1895330088@@14@@chart@@3778678@@@@@@%E4%BA%88%E4%BD%A0@@%E9%98%9F%E9%95%BF@@%E4%BA%88%E4%BD%A0@@https%3A%2F%2Fp2.music.126.net%2FyxVm_vRFOode6yP67NmMcA%3D%3D%2F109951166625738075.jpg@@8@@Hi-Res",
        "vod_name": "予你",
        "vod_pic": "https://p2.music.126.net/yxVm_vRFOode6yP67NmMcA==/109951166625738075.jpg",
        "vod_remarks": "Hi-Res · 队长 · 予你",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@1303464858@@19@@chart@@3778678@@@@@@%E4%BA%8E%E6%98%AF@@%E9%83%91%E6%B6%A6%E6%B3%BD@@%E4%BA%8E%E6%98%AF@@https%3A%2F%2Fp1.music.126.net%2FPEGvmO3OqgGOkx4m9qxAJA%3D%3D%2F109951163478499713.jpg@@8@@%E6%97%A0%E6%8D%9F",
        "vod_name": "于是",
        "vod_pic": "https://p1.music.126.net/PEGvmO3OqgGOkx4m9qxAJA==/109951163478499713.jpg",
        "vod_remarks": "无损 · 郑润泽 · 于是",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@3342319503@@20@@chart@@3778678@@@@@@%E6%98%8E%E7%9F%A5%E6%95%85%E7%8A%AF@@Max%E6%9D%8E%E7%8E%84@@%E5%A4%B1%E6%B8%A9@@https%3A%2F%2Fp1.music.126.net%2FH2DFRdwP2y5SuCAn-Tuikw%3D%3D%2F109951172568091306.jpg@@8@@%E6%97%A0%E6%8D%9F",
        "vod_name": "明知故犯",
        "vod_pic": "https://p1.music.126.net/H2DFRdwP2y5SuCAn-Tuikw==/109951172568091306.jpg",
        "vod_remarks": "无损 · Max李玄 · 失温",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@3333988321@@22@@chart@@3778678@@@@@@%E4%B8%80%E5%8D%8A%E4%B8%80%E5%8D%8A@@Top%20Barry%2FINDEcompany@@%E4%B8%80%E5%8D%8A%E4%B8%80%E5%8D%8A@@https%3A%2F%2Fp1.music.126.net%2FEgbPD3CwVQojZ4OWse4YrA%3D%3D%2F109951172511748152.jpg@@8@@Hi-Res",
        "vod_name": "一半一半",
        "vod_pic": "https://p1.music.126.net/EgbPD3CwVQojZ4OWse4YrA==/109951172511748152.jpg",
        "vod_remarks": "Hi-Res · Top Barry/INDEcompany · 一半一半",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@1918576268@@26@@chart@@3778678@@@@@@%E7%BA%A2@@%E7%BD%97%E8%A8%80@@When%20the%20world%20is%20came%EF%BC%8Ctake%20it%EF%BC%81@@https%3A%2F%2Fp1.music.126.net%2FG-inyKjA-jO5MuOuV3g7Pg%3D%3D%2F109951167027986653.jpg@@8@@Hi-Res",
        "vod_name": "红",
        "vod_pic": "https://p1.music.126.net/G-inyKjA-jO5MuOuV3g7Pg==/109951167027986653.jpg",
        "vod_remarks": "Hi-Res · 罗言 · When the world is came，take it！",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@3461001565@@27@@chart@@3778678@@@@@@%E6%85%8C%E5%95%A5%E5%AD%90%E5%98%9B@@%E8%B5%B5%E6%9C%AC%E5%B1%B1@@%E6%85%8C%E5%95%A5%E5%AD%90%E5%98%9B%20%28%E8%B5%B5%E6%9C%AC%E5%B1%B1%E7%89%88%29@@https%3A%2F%2Fp1.music.126.net%2FUVHiS8ZOW0aGFKjmJXFDeQ%3D%3D%2F109951174276161468.jpg@@8@@Hi-Res",
        "vod_name": "慌啥子嘛",
        "vod_pic": "https://p1.music.126.net/UVHiS8ZOW0aGFKjmJXFDeQ==/109951174276161468.jpg",
        "vod_remarks": "Hi-Res · 赵本山 · 慌啥子嘛 (赵本山版)",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@1851652156@@29@@chart@@3778678@@@@@@%E5%BF%98%E4%B8%8D%E6%8E%89%E7%9A%84%E4%BD%A0@@h3R3@@%E5%BF%98%E4%B8%8D%E6%8E%89%E7%9A%84%E4%BD%A0@@https%3A%2F%2Fp1.music.126.net%2F4BCskpY6Rmm-QReHnY8W6Q%3D%3D%2F109951166071009318.jpg@@8@@Hi-Res",
        "vod_name": "忘不掉的你",
        "vod_pic": "https://p1.music.126.net/4BCskpY6Rmm-QReHnY8W6Q==/109951166071009318.jpg",
        "vod_remarks": "Hi-Res · h3R3 · 忘不掉的你",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@1391891631@@30@@chart@@3778678@@@@@@%E5%97%9C%E5%A5%BD@@%E9%A2%9C%E4%BA%BA%E4%B8%AD@@%E5%97%9C%E5%A5%BD@@https%3A%2F%2Fp1.music.126.net%2FJ6HaJjtgv-yVVjyUm-h-AA%3D%3D%2F109951164373633387.jpg@@8@@%E6%97%A0%E6%8D%9F",
        "vod_name": "嗜好",
        "vod_pic": "https://p1.music.126.net/J6HaJjtgv-yVVjyUm-h-AA==/109951164373633387.jpg",
        "vod_remarks": "无损 · 颜人中 · 嗜好",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@1827600686@@34@@chart@@3778678@@@@@@%E8%BF%98%E6%98%AF%E4%BC%9A%E6%83%B3%E4%BD%A0@@%E6%9E%97%E8%BE%BE%E6%B5%AA%2Fh3R3@@%E8%BF%98%E6%98%AF%E4%BC%9A%E6%83%B3%E4%BD%A0@@https%3A%2F%2Fp2.music.126.net%2F9FhSEQtMhP-JP3_U84YfWQ%3D%3D%2F109951165798773745.jpg@@8@@Hi-Res",
        "vod_name": "还是会想你",
        "vod_pic": "https://p2.music.126.net/9FhSEQtMhP-JP3_U84YfWQ==/109951165798773745.jpg",
        "vod_remarks": "Hi-Res · 林达浪/h3R3 · 还是会想你",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@2163210456@@35@@chart@@3778678@@@@@@%E4%B8%A4%20%E9%9A%BE@@%E5%8A%A0%E6%9C%A8@@%E4%B8%A4%20%E9%9A%BE@@https%3A%2F%2Fp1.music.126.net%2FQvenb5t_hL37b7hRfscjaw%3D%3D%2F109951169686160429.jpg@@8@@Hi-Res",
        "vod_name": "两 难",
        "vod_pic": "https://p1.music.126.net/Qvenb5t_hL37b7hRfscjaw==/109951169686160429.jpg",
        "vod_remarks": "Hi-Res · 加木 · 两 难",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@2018733994@@38@@chart@@3778678@@@@@@%E9%81%90%E6%83%B3@@%E9%83%91%E6%B6%A6%E6%B3%BD@@%E6%A2%A6%E6%B8%B8@@https%3A%2F%2Fp2.music.126.net%2FWs93IUrJGR_lK-QEsdKTWw%3D%3D%2F109951168408373477.jpg@@8@@Hi-Res",
        "vod_name": "遐想",
        "vod_pic": "https://p2.music.126.net/Ws93IUrJGR_lK-QEsdKTWw==/109951168408373477.jpg",
        "vod_remarks": "Hi-Res · 郑润泽 · 梦游",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@1403318151@@40@@chart@@3778678@@@@@@%E6%8A%8A%E5%9B%9E%E5%BF%86%E6%8B%BC%E5%A5%BD%E7%BB%99%E4%BD%A0@@%E7%8E%8B%E8%B4%B0%E6%B5%AA@@%E6%8A%8A%E5%9B%9E%E5%BF%86%E6%8B%BC%E5%A5%BD%E7%BB%99%E4%BD%A0@@https%3A%2F%2Fp1.music.126.net%2FCBx2K_jEN3SNWwYztagPPw%3D%3D%2F109951164485969446.jpg@@8@@%E6%97%A0%E6%8D%9F",
        "vod_name": "把回忆拼好给你",
        "vod_pic": "https://p1.music.126.net/CBx2K_jEN3SNWwYztagPPw==/109951164485969446.jpg",
        "vod_remarks": "无损 · 王贰浪 · 把回忆拼好给你",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@3459354604@@41@@chart@@3778678@@@@@@Kiss%20My%20Soul%20%28I%20want%20you%20kiss%20kiss%29@@Viik%E6%BD%98%E5%94%AF%E5%A5%87@@Kiss%20My%20Soul%20%28I%20want%20you%20kiss%20kiss%29@@https%3A%2F%2Fp2.music.126.net%2FW_flOjzE2YRRHr-GDenpKQ%3D%3D%2F109951174255247103.jpg@@8@@Hi-Res",
        "vod_name": "Kiss My Soul (I want you kiss kiss)",
        "vod_pic": "https://p2.music.126.net/W_flOjzE2YRRHr-GDenpKQ==/109951174255247103.jpg",
        "vod_remarks": "Hi-Res · Viik潘唯奇 · Kiss My Soul (I want you kiss kiss)",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@1359356908@@46@@chart@@3778678@@@@@@%E6%99%9A%E5%AE%89@@%E9%A2%9C%E4%BA%BA%E4%B8%AD@@%E6%99%9A%E5%AE%89@@https%3A%2F%2Fp1.music.126.net%2F-rC55JsnmEWvafJQsAZaWw%3D%3D%2F109951170473693123.jpg@@8@@%E6%97%A0%E6%8D%9F",
        "vod_name": "晚安",
        "vod_pic": "https://p1.music.126.net/-rC55JsnmEWvafJQsAZaWw==/109951170473693123.jpg",
        "vod_remarks": "无损 · 颜人中 · 晚安",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@2078101758@@48@@chart@@3778678@@@@@@%E6%97%B6%E8%BF%87%E5%A2%83%E8%BF%81@@%E8%8B%8F%E8%89%BA%E9%A6%A8Chency@@%E6%97%B6%E8%BF%87%E5%A2%83%E8%BF%81@@https%3A%2F%2Fp1.music.126.net%2FA5J9gFuJgfzqravyuj184g%3D%3D%2F109951168881933739.jpg@@8@@%E6%97%A0%E6%8D%9F",
        "vod_name": "时过境迁",
        "vod_pic": "https://p1.music.126.net/A5J9gFuJgfzqravyuj184g==/109951168881933739.jpg",
        "vod_remarks": "无损 · 苏艺馨Chency · 时过境迁",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@1398283847@@49@@chart@@3778678@@@@@@%E6%88%91%E5%8F%AA%E8%83%BD%E7%A6%BB%E5%BC%80@@%E9%A2%9C%E4%BA%BA%E4%B8%AD@@%E5%88%9D%E6%81%8B%E9%82%A3%E4%BB%B6%E5%B0%8F%E4%BA%8B%20%E7%94%B5%E8%A7%86%E5%89%A7%E5%8E%9F%E5%A3%B0%E5%B8%A6@@https%3A%2F%2Fp1.music.126.net%2F5GPFbTQU-kW57PGv_7LeBw%3D%3D%2F109951164440649436.jpg@@8@@Hi-Res",
        "vod_name": "我只能离开",
        "vod_pic": "https://p1.music.126.net/5GPFbTQU-kW57PGv_7LeBw==/109951164440649436.jpg",
        "vod_remarks": "Hi-Res · 颜人中 · 初恋那件小事 电视剧原声带",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@1927693793@@52@@chart@@3778678@@@@@@%E5%86%8D%E7%AD%89%E5%86%AC%E5%A4%A9%28Memories%29@@h3R3@@%E6%95%85%E4%BA%8B%E5%95%86%E9%93%BA%C2%B7%E4%B8%8A@@https%3A%2F%2Fp1.music.126.net%2FJBe7AwcGkYHhleOfQvY2hg%3D%3D%2F109951169798343077.jpg@@8@@Hi-Res",
        "vod_name": "再等冬天(Memories)",
        "vod_pic": "https://p1.music.126.net/JBe7AwcGkYHhleOfQvY2hg==/109951169798343077.jpg",
        "vod_remarks": "Hi-Res · h3R3 · 故事商铺·上",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@3397415408@@53@@chart@@3778678@@@@@@%E5%9B%9E%E5%88%B0%E4%BD%A0%E8%BA%AB%E8%BE%B9@@h3R3@@%E5%9B%9E%E5%93%8D@@https%3A%2F%2Fp1.music.126.net%2Fyed2hVZZwFNeSkTynWPaJQ%3D%3D%2F109951173491736376.jpg@@8@@Hi-Res",
        "vod_name": "回到你身边",
        "vod_pic": "https://p1.music.126.net/yed2hVZZwFNeSkTynWPaJQ==/109951173491736376.jpg",
        "vod_remarks": "Hi-Res · h3R3 · 回响",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@1922888354@@56@@chart@@3778678@@@@@@%E8%8B%A6%E8%8C%B6%E5%AD%90@@Starling8%2FDRODUMANA%2FFIVESTAR@@%E5%9F%8B%E6%B1%B0@@https%3A%2F%2Fp1.music.126.net%2FVjXYNoGC3lXajZDs0r35XQ%3D%3D%2F109951167852652412.jpg@@8@@Hi-Res",
        "vod_name": "苦茶子",
        "vod_pic": "https://p1.music.126.net/VjXYNoGC3lXajZDs0r35XQ==/109951167852652412.jpg",
        "vod_remarks": "Hi-Res · Starling8/DRODUMANA/FIVESTAR · 埋汰",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@3458269805@@62@@chart@@3778678@@@@@@%E7%83%82%E5%A5%87%E8%BF%B9%28%E4%B8%8D%E5%B0%8F%E5%BF%83%E6%83%B9%E4%BA%86%E4%B8%8A%E5%B8%9D%29@@%E6%9D%A8%E7%BE%8A%E7%83%8A@@%E7%83%82%E5%A5%87%E8%BF%B9%28%E4%B8%8D%E5%B0%8F%E5%BF%83%E6%83%B9%E4%BA%86%E4%B8%8A%E5%B8%9D%29@@https%3A%2F%2Fp1.music.126.net%2FamYh8UfaULDGNt-sevvHRw%3D%3D%2F109951174236856748.jpg@@8@@%E6%97%A0%E6%8D%9F",
        "vod_name": "烂奇迹(不小心惹了上帝)",
        "vod_pic": "https://p1.music.126.net/amYh8UfaULDGNt-sevvHRw==/109951174236856748.jpg",
        "vod_remarks": "无损 · 杨羊烊 · 烂奇迹(不小心惹了上帝)",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
    {
        "vod_id": "sg@@1881426227@@63@@chart@@3778678@@@@@@Violet@@%E9%83%91%E6%B6%A6%E6%B3%BD@@%E6%98%A5%E5%A4%8F%E7%A7%8B%E5%86%AC@@https%3A%2F%2Fp1.music.126.net%2FLtcw5Bn1gUIGQoskOKidUw%3D%3D%2F109951167677417759.jpg@@8@@Hi-Res",
        "vod_name": "Violet",
        "vod_pic": "https://p1.music.126.net/Ltcw5Bn1gUIGQoskOKidUw==/109951167677417759.jpg",
        "vod_remarks": "Hi-Res · 郑润泽 · 春夏秋冬",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    },
]


def _build_sbox():
    p = 1
    q = 1
    sbox = [0] * 256
    while True:
        p = p ^ ((p << 1) & 0xFF) ^ (0x1B if p & 0x80 else 0)
        q ^= (q << 1) & 0xFF
        q ^= (q << 2) & 0xFF
        q ^= (q << 4) & 0xFF
        q &= 0xFF
        if q & 0x80:
            q ^= 0x09
        x = q
        x ^= ((q << 1) | (q >> 7)) & 0xFF
        x ^= ((q << 2) | (q >> 6)) & 0xFF
        x ^= ((q << 3) | (q >> 5)) & 0xFF
        x ^= ((q << 4) | (q >> 4)) & 0xFF
        sbox[p] = (x ^ 0x63) & 0xFF
        if p == 1:
            break
    sbox[0] = 0x63
    return sbox


_SBOX = _build_sbox()
_RCON = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36]


def _expand_key(key):
    nk = len(key) // 4
    nr = nk + 6
    w = [list(key[4 * i:4 * i + 4]) for i in range(nk)]
    for i in range(nk, 4 * (nr + 1)):
        temp = list(w[i - 1])
        if i % nk == 0:
            temp = [_SBOX[temp[1]] ^ _RCON[i // nk - 1], _SBOX[temp[2]], _SBOX[temp[3]], _SBOX[temp[0]]]
        elif nk > 6 and i % nk == 4:
            temp = [_SBOX[b] for b in temp]
        w.append([w[i - nk][j] ^ temp[j] for j in range(4)])
    return w, nr


def _xtime(a):
    a <<= 1
    if a & 0x100:
        a ^= 0x11B
    return a & 0xFF


def _encrypt_block(block, w, nr):
    s = [[block[4 * c + r] for c in range(4)] for r in range(4)]

    def add_rk(rnd):
        for c in range(4):
            for r in range(4):
                s[r][c] ^= w[4 * rnd + c][r]

    def sub():
        for r in range(4):
            for c in range(4):
                s[r][c] = _SBOX[s[r][c]]

    def shift():
        for r in range(1, 4):
            row = [s[r][c] for c in range(4)]
            for c in range(4):
                s[r][c] = row[(c + r) % 4]

    def mix():
        for c in range(4):
            a = [s[r][c] for r in range(4)]
            s[0][c] = _xtime(a[0]) ^ (_xtime(a[1]) ^ a[1]) ^ a[2] ^ a[3]
            s[1][c] = a[0] ^ _xtime(a[1]) ^ (_xtime(a[2]) ^ a[2]) ^ a[3]
            s[2][c] = a[0] ^ a[1] ^ _xtime(a[2]) ^ (_xtime(a[3]) ^ a[3])
            s[3][c] = (_xtime(a[0]) ^ a[0]) ^ a[1] ^ a[2] ^ _xtime(a[3])

    add_rk(0)
    for rnd in range(1, nr):
        sub()
        shift()
        mix()
        add_rk(rnd)
    sub()
    shift()
    add_rk(nr)
    return bytes(s[r][c] for c in range(4) for r in range(4))


def _pkcs7(data):
    pad = 16 - (len(data) % 16)
    return data + bytes([pad]) * pad


def _aes_ecb_encrypt(key, data):
    data = _pkcs7(data)
    w, nr = _expand_key(key)
    return b"".join(_encrypt_block(data[i:i + 16], w, nr) for i in range(0, len(data), 16))


def _aes_cbc_encrypt(key, iv, data):
    data = _pkcs7(data)
    w, nr = _expand_key(key)
    out = []
    prev = iv
    for i in range(0, len(data), 16):
        blk = bytes(a ^ b for a, b in zip(data[i:i + 16], prev))
        enc = _encrypt_block(blk, w, nr)
        out.append(enc)
        prev = enc
    return b"".join(out)


def _aes_b64(text, key):
    return base64.b64encode(_aes_cbc_encrypt(key, WEAPI_IV, text.encode("utf-8"))).decode("ascii")


def _rsa_enc_hex(text):
    mb = text.encode("utf-8")
    klen = (WEAPI_MOD.bit_length() + 7) // 8
    ps_len = klen - len(mb) - 3
    ps = bytearray()
    while len(ps) < ps_len:
        ps.extend(x for x in os.urandom(ps_len + 16) if x != 0)
    em = b"\x00\x02" + bytes(ps[:ps_len]) + b"\x00" + mb
    c = pow(int.from_bytes(em, "big"), WEAPI_EXP, WEAPI_MOD)
    return format(c, "0{}x".format(klen * 2))


def _marks(fee, tier):
    marks = []
    if fee == 1:
        marks.append("VIP")
    elif fee == 4:
        marks.append("付费")
    if tier:
        marks.append(tier)
    return marks


def _tier_text(t):
    for key, label in (("hr", "Hi-Res"), ("sq", "无损"), ("h", "320k"), ("m", "192k"), ("l", "128k")):
        node = t.get(key)
        if isinstance(node, dict) and (node.get("br") or 0) > 0:
            return label
    return ""


def _dur_text(ms):
    s = int(round((ms or 0) / 1000.0))
    if not s:
        return ""
    h = s // 3600
    m = (s % 3600) // 60
    ss = s % 60
    if h:
        return "{}:{:02d}:{:02d}".format(h, m, ss)
    return "{}:{:02d}".format(m, ss)


def _https_pic(pic):
    pic = str(pic or "")
    if pic.startswith("http:"):
        pic = "https:" + pic[5:]
    return pic


def _ep_name(name):
    return str(name or "").replace("$", "_").replace("#", "_").replace("\n", " · ")


def _strip_sign(url):
    s = str(url or "")
    qi = s.find("?")
    if qi < 0:
        return s
    tail = s[qi + 1:]
    frag = ""
    fi = tail.find("#")
    if fi >= 0:
        frag = tail[fi:]
        tail = tail[:fi]
    parts = []
    for p in tail.split("&"):
        k = p.split("=")[0]
        if k != "authSecret" and k != "vuutv":
            parts.append(p)
    return s[:qi] + (("?" + "&".join(parts)) if parts else "") + frag


def _tier_by_id(tid):
    for t in TIERS:
        if t[0] == str(tid or ""):
            return t
    return None


def _tier_by_name(name):
    for t in TIERS:
        if t[1] == str(name or ""):
            return t
    return None


class Spider(BaseSpider):
    def __init__(self):
        try:
            super(Spider, self).__init__()
        except Exception:
            pass
        self.host = DEFAULT_HOST
        self.siteUrl = DEFAULT_HOST
        self.cookie = ""
        self._cache = {}
        self._top_cache = {}

    def init(self, extend=""):
        cfg = {}
        if isinstance(extend, dict):
            cfg = extend
        elif isinstance(extend, str) and extend:
            text = extend.strip()
            if text.startswith("{"):
                try:
                    cfg = json.loads(text)
                except Exception:
                    cfg = {}
            elif text.startswith("http"):
                cfg = {
                    "host": text,
                }
        if isinstance(cfg, dict):
            host = str(cfg.get("host", "") or "").strip()
            if host.startswith("http"):
                self.host = host.rstrip("/")
                self.siteUrl = self.host
            raw = str(cfg.get("cookie", "") or "").strip()
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            if raw:
                if "MUSIC_U=" in raw or "=" in raw:
                    self.cookie = raw
                else:
                    self.cookie = "MUSIC_U=" + raw
        return None

    def isVideoFormat(self, url):
        low = str(url or "").lower()
        return (".m3u8" in low) or (".mp4" in low) or (".flv" in low) or (".mpd" in low)

    def manualVideoCheck(self):
        return False

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [
            404,
            "text/plain; charset=utf-8",
            "Not Found",
            {},
        ]

    def action(self, action):
        return {}

    def destroy(self):
        return None

    def _logged_in(self):
        return bool(self.cookie)

    def _headers(self):
        h = {
            "User-Agent": UA,
            "Referer": self.host + "/",
        }
        if self.cookie:
            h["Cookie"] = self.cookie
        return h

    def _parse_resp(self, resp):
        if not isinstance(resp, dict):
            raise Exception("网络无响应")
        if resp.get("error"):
            raise Exception(str(resp.get("error")))
        code = resp.get("code")
        if not isinstance(code, int):
            raise Exception("网络无响应")
        if code < 200 or code >= 300:
            raise Exception("HTTP " + str(code))
        content = resp.get("content")
        if isinstance(content, bytes):
            try:
                content = content.decode("utf-8")
            except Exception:
                raise Exception("接口返回无效")
        if not isinstance(content, str):
            raise Exception("接口返回无效")
        try:
            d = json.loads(content)
        except Exception:
            raise Exception("接口返回无效")
        if not isinstance(d, dict):
            raise Exception("接口返回无效")
        return d

    def _check_code(self, d):
        code = d.get("code")
        if code is not None and code != 200:
            msg = str(d.get("msg") or d.get("message") or "").strip()
            if msg:
                raise Exception("接口错误 code=" + str(code) + " " + msg)
            raise Exception("接口错误 code=" + str(code))
        return d

    def _get(self, path):
        resp = self.net.req(self.host + path, {
            "headers": self._headers(),
            "timeout": 8000,
        })
        return self._check_code(self._parse_resp(resp))

    def _post_form(self, path, form):
        resp = self.net.req(self.host + path, {
            "method": "POST",
            "postType": "form",
            "data": form,
            "headers": self._headers(),
            "timeout": 8000,
        })
        return self._check_code(self._parse_resp(resp))

    def _csrf(self):
        m = re.search(r"(?:^|;\s*)__csrf=([^;]+)", self.cookie or "")
        return m.group(1) if m else ""

    def _weapi(self, path, obj):
        sec_key = os.urandom(8).hex()
        text = json.dumps(obj, separators=(",", ":"), ensure_ascii=False)
        params = _aes_b64(_aes_b64(text, WEAPI_NONCE), sec_key.encode("ascii"))
        enc_sec_key = _rsa_enc_hex(sec_key[::-1])
        body = "params=" + quote(params, safe="") + "&encSecKey=" + quote(enc_sec_key, safe="")
        headers = self._headers()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        resp = self.net.req(self.host + "/weapi/" + path + "?csrf_token=" + quote(self._csrf(), safe=""), {
            "method": "POST",
            "headers": headers,
            "body": body,
            "timeout": 8000,
        })
        d = self._parse_resp(resp)
        code = d.get("code")
        if code is not None and code != 200:
            msg = str(d.get("msg") or d.get("message") or "").strip()
            if msg:
                raise Exception("搜索接口错误 code=" + str(code) + " " + msg)
            raise Exception("搜索接口错误 code=" + str(code))
        return d

    def _eapi_params(self, obj):
        text = json.dumps(obj, separators=(",", ":"), ensure_ascii=False)
        digest = hashlib.md5(("nobody" + EAPI_PATH + "use" + text + "md5forencrypt").encode("utf-8")).hexdigest()
        data = EAPI_PATH + "-36cd479b6b5-" + text + "-36cd479b6b5-" + digest
        return _aes_ecb_encrypt(EAPI_KEY, data.encode("utf-8")).hex().upper()

    def _v1_data(self, ids, level):
        params = self._eapi_params({
            "ids": "[" + ",".join(str(i) for i in ids) + "]",
            "level": level,
            "encodeType": "flac",
        })
        headers = {
            "User-Agent": APP_UA,
            "Referer": "https://music.163.com/",
            "Content-Type": "application/x-www-form-urlencoded",
            "Cookie": ((self.cookie + "; ") if self.cookie else "") + EAPI_COOKIE_TAIL,
        }
        resp = self.net.req(EAPI_URL, {
            "method": "POST",
            "headers": headers,
            "body": "params=" + quote(params, safe=""),
            "timeout": 8000,
        })
        d = self._parse_resp(resp)
        if not isinstance(d.get("data"), list):
            return None
        return d["data"]

    def _cache_get(self, key):
        ent = self._cache.get(key)
        if ent is None:
            return None
        if ent[0] < time.time():
            del self._cache[key]
            return None
        return ent[1]

    def _cache_set(self, key, value, ttl):
        self._cache[key] = (time.time() + ttl, value)

    def _song_item(self, t, src="", src_id="", kw="", page="", idx=None):
        ar_arr = t.get("ar") or t.get("artists") or []
        artist = "/".join([a.get("name") for a in ar_arr if isinstance(a, dict) and a.get("name")])
        al = t.get("al") or t.get("album") or {}
        album = al.get("name") if isinstance(al, dict) else ""
        pic = _https_pic(al.get("picUrl")) if isinstance(al, dict) else ""
        return {
            "kind": "song",
            "sid": t.get("id"),
            "name": t.get("name") or str(t.get("id")),
            "artist": artist,
            "album": album or "",
            "pic": pic,
            "fee": t.get("fee") or 0,
            "q": _tier_text(t),
            "idx": idx,
            "src": src,
            "srcId": str(src_id) if src_id != "" else "",
            "kw": kw,
            "page": page,
        }

    def _pl_item(self, p):
        pic = _https_pic(p.get("coverImgUrl") or p.get("picUrl") or "")
        creator = p.get("creator") if isinstance(p.get("creator"), dict) else {}
        return {
            "kind": "pl",
            "pid": p.get("id"),
            "pname": p.get("name") or str(p.get("id")),
            "ppic": pic,
            "pcount": p.get("trackCount") if isinstance(p.get("trackCount"), int) else 0,
            "pcreator": creator.get("nickname") or "",
            "pcopy": p.get("copywriter") or "",
            "fee": 0,
        }

    def _artist_item(self, a):
        pic = _https_pic(a.get("picUrl") or a.get("img1v1Url") or "")
        return {
            "kind": "artist",
            "arid": a.get("id"),
            "aname": a.get("name") or str(a.get("id")),
            "apic": pic,
            "musicSize": a.get("musicSize"),
            "albumSize": a.get("albumSize"),
            "alias": (a.get("alias") or [None])[0] if isinstance(a.get("alias"), list) and a.get("alias") else "",
            "fee": 0,
        }

    def _dj_item(self, r):
        pic = _https_pic(r.get("picUrl") or "")
        fee_scope = r.get("feeScope") if isinstance(r.get("feeScope"), int) else 0
        paid = fee_scope > 0 or (isinstance(r.get("price"), (int, float)) and r.get("price") > 0)
        dj = r.get("dj") if isinstance(r.get("dj"), dict) else {}
        return {
            "kind": "dj",
            "djid": r.get("id"),
            "djname": r.get("name") or str(r.get("id")),
            "djpic": pic,
            "djcat": r.get("category") or "",
            "djcount": r.get("programCount") if isinstance(r.get("programCount"), int) else 0,
            "djfee": fee_scope,
            "djnick": dj.get("nickname") or "",
            "paid": paid,
            "fee": 0,
        }

    def _hint_item(self, title, msg):
        return {
            "kind": "hint",
            "title": title,
            "msg": msg,
            "fee": 0,
        }

    def _song_vod_id(self, it):
        seg = [
            str(it["sid"]),
            "" if it["idx"] is None else str(it["idx"]),
            it["src"] or "",
            it["srcId"] or "",
            quote(it["kw"] or "", safe=""),
            "" if it["page"] == "" else str(it["page"]),
            quote(str(it["name"]), safe=""),
            quote(it["artist"], safe=""),
            quote(it["album"], safe=""),
            quote(it["pic"], safe=""),
            str(it["fee"]),
            quote(it["q"], safe=""),
        ]
        return "sg@@" + "@@".join(seg)

    def _vod_id(self, it):
        kind = it["kind"]
        if kind == "song":
            return self._song_vod_id(it)
        if kind == "pl":
            return "pl@@" + "@@".join([
                str(it["pid"]),
                quote(it["pname"], safe=""),
                quote(it["ppic"], safe=""),
            ])
        if kind == "artist":
            return "ar@@" + "@@".join([
                str(it["arid"]),
                quote(it["aname"], safe=""),
                quote(it["apic"], safe=""),
            ])
        if kind == "dj":
            return "dj@@" + "@@".join([
                str(it["djid"]),
                quote(it["djname"], safe=""),
                quote(it["djpic"], safe=""),
                quote(it["djcat"], safe=""),
                str(it["djfee"]),
            ])
        return "hint@@" + quote(it["msg"], safe="")

    def _style(self, ratio):
        return {
            "type": "rect",
            "ratio": ratio,
        }

    def _card(self, it):
        kind = it["kind"]
        if kind == "song":
            parts = _marks(it["fee"], it["q"])
            tail = ((it["artist"] + " · " + it["album"]) if it["artist"] else it["album"]) if it["album"] else it["artist"]
            if tail:
                parts.append(tail)
            card = {
                "vod_id": self._vod_id(it),
                "vod_name": it["name"],
                "vod_pic": it["pic"],
                "vod_remarks": " · ".join(parts),
            }
            if it["pic"]:
                card["style"] = self._style(RECT_SQUARE)
            return card
        if kind == "pl":
            bits = []
            if it["pcount"]:
                bits.append(str(it["pcount"]) + "首")
            if it["pcreator"]:
                bits.append(it["pcreator"])
            elif it["pcopy"]:
                bits.append(it["pcopy"])
            card = {
                "vod_id": self._vod_id(it),
                "vod_name": it["pname"],
                "vod_pic": it["ppic"],
                "vod_remarks": " · ".join(bits),
            }
            if it["ppic"]:
                card["style"] = self._style(RECT_SQUARE)
            return card
        if kind == "artist":
            bits = []
            if isinstance(it["musicSize"], int) and it["musicSize"]:
                bits.append(str(it["musicSize"]) + "首歌")
            if isinstance(it["albumSize"], int) and it["albumSize"]:
                bits.append(str(it["albumSize"]) + "张专辑")
            if it["alias"]:
                bits.append(it["alias"])
            card = {
                "vod_id": self._vod_id(it),
                "vod_name": it["aname"],
                "vod_pic": it["apic"],
                "vod_remarks": " · ".join(bits),
            }
            if it["apic"]:
                card["style"] = self._style(RECT_ARTIST)
            return card
        if kind == "dj":
            bits = []
            if it["djcat"]:
                bits.append(it["djcat"])
            if it["djcount"]:
                bits.append(str(it["djcount"]) + "期")
            if it["djnick"]:
                bits.append(it["djnick"])
            if it["paid"]:
                bits.append("付费")
            card = {
                "vod_id": self._vod_id(it),
                "vod_name": it["djname"],
                "vod_pic": it["djpic"],
                "vod_remarks": " · ".join(bits),
            }
            if it["djpic"]:
                card["style"] = self._style(RECT_SQUARE)
            return card
        return {
            "vod_id": self._vod_id(it),
            "vod_name": it["title"],
            "vod_pic": "",
            "vod_remarks": it["msg"],
        }

    def _decode_id(self, raw):
        parts = str(raw or "").split("@@")
        head = parts[0]
        if head == "sg" and len(parts) == 13:
            return "song", {
                "sid": parts[1],
                "idx": int(parts[2]) if parts[2].lstrip("-").isdigit() else None,
                "src": parts[3],
                "srcId": parts[4],
                "kw": unquote(parts[5]),
                "page": int(parts[6]) if parts[6].isdigit() else "",
                "name": unquote(parts[7]),
                "artist": unquote(parts[8]),
                "album": unquote(parts[9]),
                "pic": unquote(parts[10]),
                "fee": int(parts[11]) if parts[11].lstrip("-").isdigit() else 0,
                "q": unquote(parts[12]),
            }
        if head == "pl" and len(parts) == 4:
            return "pl", {
                "pid": parts[1],
                "pname": unquote(parts[2]),
                "ppic": unquote(parts[3]),
            }
        if head == "ar" and len(parts) == 4:
            return "artist", {
                "arid": parts[1],
                "aname": unquote(parts[2]),
                "apic": unquote(parts[3]),
            }
        if head == "dj" and len(parts) == 6:
            return "dj", {
                "djid": parts[1],
                "djname": unquote(parts[2]),
                "djpic": unquote(parts[3]),
                "djcat": unquote(parts[4]),
                "djfee": int(parts[5]) if parts[5].lstrip("-").isdigit() else 0,
            }
        if head == "hint" and len(parts) == 2:
            return "hint", {
                "msg": unquote(parts[1]),
            }
        return "bad", {}

    def _filter_songs(self, items):
        if self._logged_in():
            return items
        return [it for it in items if (it.get("fee") or 0) not in (1, 4)]

    def _page_slice(self, items, page):
        start = (page - 1) * PAGE_SIZE
        if start >= len(items):
            return []
        return items[start:start + PAGE_SIZE]

    def _chart_tracks(self, chart_id):
        key = "chart3:" + str(chart_id)
        items = self._cache_get(key)
        if isinstance(items, list):
            return items
        d = self._get("/api/v6/playlist/detail?id=" + quote(str(chart_id), safe="") + "&n=100000")
        pl = d.get("playlist")
        if not isinstance(pl, dict):
            raise Exception("榜单数据无效")
        tracks = pl.get("tracks")
        if not isinstance(tracks, list):
            raise Exception("榜单数据无效")
        items = [self._song_item(t, src="chart", src_id=str(chart_id), idx=i) for i, t in enumerate(tracks)]
        self._cache_set(key, items, 3600)
        return items

    def _uid(self):
        if not self.cookie:
            return None
        key = "nme:uid:" + str(len(self.cookie)) + ":" + self.cookie[-6:]
        cached = self._cache_get(key)
        if cached is not None:
            return cached if cached else None
        uid = None
        try:
            d = self._get("/api/nuser/account/get")
            prof = d.get("profile")
            if isinstance(prof, dict) and prof.get("userId"):
                uid = prof["userId"]
            elif isinstance(d.get("account"), dict) and d["account"].get("id"):
                uid = d["account"]["id"]
        except Exception:
            uid = None
        self._cache_set(key, uid if uid else 0, 600)
        return uid

    def _user_playlists(self, uid):
        key = "nme:uplist:" + str(uid)
        cached = self._cache_get(key)
        if isinstance(cached, list):
            return cached
        all_pls = []
        offset = 0
        for _ in range(3):
            d = self._get("/api/user/playlist?uid=" + quote(str(uid), safe="") + "&limit=1000&offset=" + str(offset))
            pls = d.get("playlist")
            if not isinstance(pls, list):
                raise Exception("歌单列表无效")
            all_pls.extend(pls)
            if not d.get("more") or not pls:
                break
            offset += len(pls)
        self._cache_set(key, all_pls, 900)
        return all_pls

    def _playlist_full(self, pid):
        key = "nme:plfull:" + str(pid)
        cached = self._cache_get(key)
        if isinstance(cached, dict) and isinstance(cached.get("items"), list):
            return cached
        d = self._get("/api/v6/playlist/detail?id=" + quote(str(pid), safe="") + "&n=100000")
        pl = d.get("playlist")
        if not isinstance(pl, dict):
            raise Exception("歌单数据无效")
        if pl.get("id") is None or str(pl["id"]) != str(pid):
            raise Exception("歌单数据无效")
        if not isinstance(pl.get("tracks"), list):
            raise Exception("歌单数据无效")
        by_id = {}
        tracks = pl["tracks"]
        for t in tracks:
            if isinstance(t, dict) and t.get("id") is not None:
                by_id[str(t["id"])] = t
        ids = []
        if isinstance(pl.get("trackIds"), list) and pl["trackIds"]:
            ids = [x.get("id") for x in pl["trackIds"] if isinstance(x, dict) and x.get("id") is not None]
        if not ids:
            ids = [t.get("id") for t in tracks if isinstance(t, dict) and t.get("id") is not None]
        if len(ids) > 4000:
            ids = ids[:4000]
        missing = [i for i in ids if str(i) not in by_id]
        chunks = []
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        for i in range(0, len(missing), 200):
            chunks.append(missing[i:i + 200])
        if chunks:
            reqs = []
            for chunk in chunks:
                c_param = json.dumps([
                    {
                        "id": x,
                    }
                    for x in chunk
                ], separators=(",", ":"))
                reqs.append({
                    "url": self.host + "/api/v3/song/detail?c=" + quote(c_param, safe=""),
                    "options": {
                        "headers": self._headers(),
                        "timeout": 8000,
                    },
                })
            resps = self.net.batch(reqs, 4)
            for chunk, resp in zip(chunks, resps):
                try:
                    dd = self._check_code(self._parse_resp(resp))
                except Exception:
                    c_param = json.dumps([
                        {
                            "id": x,
                        }
                        for x in chunk
                    ], separators=(",", ":"))
                    dd = self._post_form("/api/v3/song/detail", {
                        "c": c_param,
                        "ids": json.dumps(chunk, separators=(",", ":")),
                    })
                songs = dd.get("songs") if isinstance(dd, dict) else None
                if isinstance(songs, list):
                    for s in songs:
                        if isinstance(s, dict) and s.get("id") is not None:
                            by_id[str(s["id"])] = s
        items = []
        for sid in ids:
            t = by_id.get(str(sid))
            if t is not None:
                items.append(self._song_item(t, src="pl", src_id=str(pid), idx=len(items)))
        creator = pl.get("creator") if isinstance(pl.get("creator"), dict) else {}
        full = {
            "name": pl.get("name") or "",
            "pic": _https_pic(pl.get("coverImgUrl") or ""),
            "count": pl["trackCount"] if isinstance(pl.get("trackCount"), int) else len(items),
            "desc": pl.get("description") or "",
            "creator": creator.get("nickname") or "",
            "items": items,
        }
        self._cache_set(key, full, 1800)
        return full

    def _liked_items(self):
        uid = self._uid()
        if not uid:
            return ("hint", self._hint_item("Cookie 无效或已过期", HINT_COOKIE_BAD))
        pls = self._user_playlists(uid)
        liked = None
        for p in pls:
            if isinstance(p, dict) and p.get("specialType") == 5:
                liked = p
                break
        if liked is None:
            for p in pls:
                if not isinstance(p, dict):
                    continue
                creator = p.get("creator") if isinstance(p.get("creator"), dict) else {}
                if str(creator.get("userId")) == str(uid) and "喜欢的音乐" in str(p.get("name") or ""):
                    liked = p
                    break
        if liked is None:
            return ("hint", self._hint_item("没找到「我喜欢的音乐」", "你的账号里没找到红心歌单（我喜欢的音乐），先在网易云 App 里给歌曲点个红心再回来。"))
        full = self._playlist_full(liked.get("id"))
        return ("items", full["items"])

    def _collect_items(self):
        uid = self._uid()
        if not uid:
            return ("hint", self._hint_item("Cookie 无效或已过期", HINT_COOKIE_BAD))
        pls = self._user_playlists(uid)
        favs = []
        for p in pls:
            if not isinstance(p, dict) or p.get("specialType") == 5:
                continue
            creator = p.get("creator") if isinstance(p.get("creator"), dict) else {}
            if p.get("subscribed") is True or str(creator.get("userId")) != str(uid):
                favs.append(p)
        if not favs:
            return ("hint", self._hint_item("还没有收藏的歌单", "你的账号还没有收藏任何歌单，先在网易云 App 里收藏几个歌单再回来。"))
        return ("items", [self._pl_item(p) for p in favs])

    def _daily_items(self):
        key = "nme:daily:" + ("u" if self.cookie else "a")
        cached = self._cache_get(key)
        if isinstance(cached, list):
            return cached
        d = self._get("/api/v3/discovery/recommend/songs")
        songs = (d.get("data") or {}).get("dailySongs")
        if not isinstance(songs, list):
            raise Exception("每日推荐数据无效")
        items = [self._song_item(t, src="daily", idx=i) for i, t in enumerate(songs)]
        self._cache_set(key, items, 1800)
        return items

    def _recommend_playlists(self):
        key = "nme:recpl:" + ("u" if self.cookie else "a")
        cached = self._cache_get(key)
        if isinstance(cached, list):
            return cached
        pls = None
        if self.cookie:
            try:
                d = self._get("/api/v1/discovery/recommend/resource")
                if isinstance(d.get("recommend"), list) and d["recommend"]:
                    pls = d["recommend"]
            except Exception:
                pls = None
        if pls is None:
            d2 = self._get("/api/personalized/playlist?limit=30")
            if not isinstance(d2.get("result"), list):
                raise Exception("推荐歌单数据无效")
            pls = d2["result"]
        items = [self._pl_item(p) for p in pls]
        self._cache_set(key, items, 1800)
        return items

    def _plaza_page(self, page):
        path = "/api/playlist/list?cat=" + quote("热门", safe="")
        path += "&order=hot&limit=" + str(PAGE_SIZE)
        path += "&offset=" + str((page - 1) * PAGE_SIZE)
        d = self._get(path)
        pls = d.get("playlists")
        if not isinstance(pls, list):
            raise Exception("歌单广场数据无效")
        return [self._pl_item(p) for p in pls]

    def _top_artists(self, page):
        d = self._get("/api/artist/list?type=-1&area=-1&initial=-1&offset=" + str((page - 1) * PAGE_SIZE) + "&limit=" + str(PAGE_SIZE))
        arts = d.get("artists")
        if not isinstance(arts, list):
            raise Exception("歌手列表无效")
        return [self._artist_item(a) for a in arts], bool(d.get("more"))

    def _dj_recommend_radios(self):
        cached = self._cache_get("nme:djrec")
        if isinstance(cached, list):
            return cached
        items = []
        try:
            d = self._get("/api/personalized/djprogram")
            res = d.get("result") if isinstance(d.get("result"), list) else []
            seen = set()
            for entry in res:
                radio = ((entry or {}).get("program") or {}).get("radio") if isinstance(entry, dict) else None
                if not isinstance(radio, dict) or radio.get("id") is None or str(radio["id"]) in seen:
                    continue
                seen.add(str(radio["id"]))
                items.append(self._dj_item(radio))
        except Exception:
            items = []
        self._cache_set("nme:djrec", items, 1800)
        return items

    def _dj_hot_page(self, cate_id, page, limit=None):
        lim = limit or PAGE_SIZE
        d = self._get("/api/djradio/hot?cateId=" + quote(str(cate_id), safe="") + "&limit=" + str(lim) + "&offset=" + str((page - 1) * PAGE_SIZE))
        radios = d.get("djRadios")
        if not isinstance(radios, list):
            raise Exception("电台列表无效")
        return [self._dj_item(r) for r in radios], d.get("hasMore") is True

    def _dj_recommend_page(self, page):
        if page > 1:
            return self._dj_hot_page("2", page)
        pers = self._dj_recommend_radios()
        if len(pers) >= PAGE_SIZE:
            return pers[:PAGE_SIZE], len(pers) > PAGE_SIZE
        hot = []
        has_more = False
        try:
            hot, has_more = self._dj_hot_page("2", 1, PAGE_SIZE - len(pers))
        except Exception:
            hot = []
        seen = set()
        out = []
        for it in pers + hot:
            k = str(it["djid"])
            if k in seen:
                continue
            seen.add(k)
            out.append(it)
        if not out:
            raise Exception("播客数据无效")
        return out, has_more

    def _dj_page_plain(self, djid, offset):
        d = self._get("/api/dj/program/byradio?radioId=" + quote(str(djid), safe="") + "&limit=500&offset=" + str(offset) + "&asc=true")
        if not isinstance(d.get("programs"), list):
            raise Exception("节目列表无效")
        return d

    def _dj_page_weapi(self, djid, offset):
        try:
            radio_id = int(djid)
        except Exception:
            radio_id = djid
        d = self._weapi("dj/program/byradio", {
            "radioId": radio_id,
            "asc": True,
            "limit": 500,
            "offset": offset,
        })
        if not isinstance(d.get("programs"), list):
            raise Exception("节目列表无效(weapi)")
        return d

    def _dj_full(self, djid):
        key = "nme:djfull:" + str(djid)
        cached = self._cache_get(key)
        if isinstance(cached, dict) and isinstance(cached.get("progs"), list):
            return cached
        cap = 2000
        all_progs = []
        total = 0
        offset = 0
        use_weapi = False
        for _ in range(12):
            try:
                d = self._dj_page_weapi(djid, offset) if use_weapi else self._dj_page_plain(djid, offset)
            except Exception:
                if not use_weapi and not all_progs:
                    use_weapi = True
                    d = self._dj_page_weapi(djid, offset)
                else:
                    raise
            if not use_weapi and not all_progs and not d["programs"] and d.get("more") is not False:
                use_weapi = True
                d = self._dj_page_weapi(djid, offset)
            progs = d["programs"]
            if isinstance(d.get("count"), int) and d["count"]:
                total = d["count"]
            all_progs.extend(progs)
            if not progs or d.get("more") is False:
                break
            if total and len(all_progs) >= total:
                break
            if len(all_progs) >= cap:
                break
            offset += len(progs)
        decorated = list(enumerate(all_progs))
        decorated.sort(key=lambda w: ((w[1].get("serialNum") if isinstance(w[1].get("serialNum"), int) else 0), w[0]))
        progs = []
        radio_meta = None
        for _, p in decorated:
            if not isinstance(p, dict):
                continue
            ms = p.get("mainSong")
            if not isinstance(ms, dict) or ms.get("id") is None:
                continue
            if radio_meta is None and isinstance(p.get("radio"), dict):
                radio_meta = p["radio"]
            progs.append({
                "name": p.get("name") or "",
                "sid": ms["id"],
                "fee": ms.get("fee") or 0,
                "dur": p.get("duration") or ms.get("duration") or 0,
                "cover": _https_pic(p.get("coverUrl") or ""),
            })
            if len(progs) >= cap:
                break
        full = {
            "total": total if total else len(progs),
            "progs": progs,
            "radio": radio_meta,
        }
        self._cache_set(key, full, 1800)
        return full

    def _search_page(self, kw, page):
        key = "nme:srch:" + kw + ":p" + str(page)
        cached = self._cache_get(key)
        if isinstance(cached, list):
            return cached
        try:
            d = self._weapi("cloudsearch/pc", {
                "s": kw,
                "type": 1,
                "limit": PAGE_SIZE,
                "offset": (page - 1) * PAGE_SIZE,
                "total": True,
                "csrf_token": "",
            })
            songs = (d.get("result") or {}).get("songs")
            if not isinstance(songs, list):
                raise Exception("搜索返回无效")
            if isinstance((d.get("result") or {}).get("songCount"), int):
                self._cache_set("nme:srch:" + kw + ":total", d["result"]["songCount"], 1800)
            items = [self._song_item(t, src="search", kw=kw, page=page, idx=i) for i, t in enumerate(songs)]
        except Exception as e:
            if page > 1:
                raise
            d2 = self._get("/api/search/suggest/web?s=" + quote(kw, safe=""))
            songs = (d2.get("result") or {}).get("songs")
            if not isinstance(songs, list):
                raise e
            items = [self._song_item(t, src="search", kw=kw, page=page, idx=i) for i, t in enumerate(songs)]
        self._cache_set(key, items, 1800)
        return items

    def _search_total(self, kw):
        total = self._cache_get("nme:srch:" + kw + ":total")
        return total if isinstance(total, int) else None

    def _search_queue(self, kw, start_page):
        items = []
        page = start_page or 1
        while len(items) < 100:
            try:
                page_items = self._search_page(kw, page)
            except Exception:
                break
            if not page_items:
                break
            items.extend(page_items)
            if len(page_items) < PAGE_SIZE:
                break
            total = self._search_total(kw)
            if total is not None and page * PAGE_SIZE >= total:
                break
            page += 1
        return items[:100]

    def _queue_for(self, ref):
        try:
            if ref["src"] == "chart" and ref["srcId"]:
                items = self._chart_tracks(ref["srcId"])
                name = "网易云音乐"
                for cid, cname in CHARTS:
                    if cid == str(ref["srcId"]):
                        name = cname
                return items, name
            if ref["src"] == "pl" and ref["srcId"]:
                full = self._playlist_full(ref["srcId"])
                return full["items"], full["name"] or "歌单"
            if ref["src"] == "search" and ref["kw"]:
                items = self._search_queue(ref["kw"], ref["page"] or 1)
                if items:
                    return items, "搜索：" + ref["kw"]
                return None
            if ref["src"] == "daily":
                return self._daily_items(), "每日推荐"
        except Exception:
            return None
        return None

    def _probe_top(self, sids):
        want = []
        seen = set()
        for sid in sids or []:
            if sid is None:
                continue
            k = str(sid)
            if k in seen or k in self._top_cache:
                continue
            seen.add(k)
            want.append(sid)
        for i in range(0, len(want), 50):
            chunk = want[i:i + 50]
            rest = chunk
            try:
                data = self._v1_data(chunk, "jymaster")
                by_id = {}
                if isinstance(data, list):
                    for x in data:
                        if isinstance(x, dict) and x.get("id") is not None:
                            by_id[str(x["id"])] = x
                rest = []
                for sid in chunk:
                    x = by_id.get(str(sid))
                    if x and x.get("level") == "jymaster" and isinstance(x.get("size"), (int, float)) and x["size"] > 0:
                        self._top_cache[str(sid)] = "超清母带"
                    elif x and x.get("level") == "jyeffect" and isinstance(x.get("size"), (int, float)) and x["size"] > 0:
                        self._top_cache[str(sid)] = "高清臻音"
                    else:
                        rest.append(sid)
            except Exception:
                rest = chunk
            if rest:
                try:
                    data2 = self._v1_data(rest, "jyeffect")
                    by_id2 = {}
                    if isinstance(data2, list):
                        for x in data2:
                            if isinstance(x, dict) and x.get("id") is not None:
                                by_id2[str(x["id"])] = x
                    for sid in rest:
                        x = by_id2.get(str(sid))
                        if x and x.get("level") == "jyeffect" and isinstance(x.get("size"), (int, float)) and x["size"] > 0:
                            self._top_cache[str(sid)] = "高清臻音"
                        else:
                            self._top_cache[str(sid)] = ""
                except Exception:
                    for sid in rest:
                        self._top_cache[str(sid)] = ""

    def _upgrade_items(self, items):
        if not items:
            return items
        sids = [it["sid"] for it in items if it.get("kind") == "song" and it.get("sid") is not None]
        if sids:
            try:
                self._probe_top(sids)
            except Exception:
                pass
        for it in items:
            if it.get("kind") == "song":
                top = self._top_cache.get(str(it.get("sid")))
                if top:
                    it["q"] = top
        return items

    def _sanitize_element(self, text):
        s = re.sub(r"\s+", " ", str(text or "")).strip()
        s = s.replace("导演", "导·演")
        return s

    def _is_banned_body(self, line):
        if "\r" in line or "\n" in line:
            return True
        if "导演" in line:
            return True
        if "解析汇聚" in line:
            return True
        if re.search(r"(共|合计|总共)\s*\d+", line):
            return True
        if re.search(r"\d+\s*(首歌|首|集|期|张专辑|部)", line) and re.search(r"(共|已|汇聚|解析)", line):
            return True
        return False

    def _body_line(self, elements):
        els = []
        for e in elements:
            s = self._sanitize_element(e)
            if s and not self._is_banned_body(s):
                els.append(s)
        while els:
            line = " · ".join(els)
            if not self._is_banned_body(line):
                return line
            els = els[:-1]
        return ""

    def _summary(self, elements):
        lines = [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.host,
            "".join("━" for _ in range(28)),
        ]
        body = self._body_line(elements)
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _synopsis_elements(self, synopsis, structured):
        text = self._sanitize_element(synopsis)
        if text and not self._is_banned_body(text):
            return [text]
        return structured

    def _episodes(self, items, with_artist, level, main_first=False):
        seen = {}
        out = []
        for i, it in enumerate(items):
            sid = it["sid"]
            eid = str(sid)
            if eid in seen:
                eid = eid + "-" + str(i)
            seen[eid] = True
            if main_first and i == 0:
                name = it["name"]
            else:
                artist = it["artist"] if with_artist else ""
                name = (it["name"] + "\n" + artist) if artist else it["name"]
            out.append(_ep_name(name) + "$" + str(sid) + "@@" + (level or ""))
        return out

    def _tier_sources(self, tier_ids, build):
        names = []
        urls = []
        for tid in tier_ids:
            t = _tier_by_id(tid)
            names.append(t[1])
            urls.append("#".join(build(tid)))
        return "$$$".join(names), "$$$".join(urls)

    def _empty_page(self, page):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        return {
            "page": page,
            "pagecount": 1,
            "limit": PAGE_SIZE,
            "total": 0,
            "list": [],
        }

    def _known_result(self, page, cards):
        n = len(cards)
        if n == 0:
            return self._empty_page(page)
        total = (page - 1) * PAGE_SIZE + n
        pagecount = page + 1 if n >= PAGE_SIZE else page
        return {
            "page": page,
            "pagecount": pagecount,
            "limit": PAGE_SIZE,
            "total": total,
            "list": cards,
        }

    def _exact_result(self, page, cards, total):
        if total <= 0:
            return self._empty_page(page)
        pagecount = (total + PAGE_SIZE - 1) // PAGE_SIZE
        if pagecount < 1:
            pagecount = 1
        return {
            "page": page,
            "pagecount": pagecount,
            "limit": PAGE_SIZE,
            "total": total,
            "list": cards,
        }

    def _classes(self):
        classes = [
            {
                "type_id": CAT_DAILY,
                "type_name": "每日推荐",
            },
        ]
        for cid, name in CHARTS:
            classes.append({
                "type_id": cid,
                "type_name": name,
            })
        classes.append({
            "type_id": CAT_RECPL,
            "type_name": "推荐歌单",
        })
        classes.append({
            "type_id": CAT_PLAZA,
            "type_name": "歌单广场",
        })
        classes.append({
            "type_id": CAT_ARTISTS,
            "type_name": "歌手",
        })
        classes.append({
            "type_id": CAT_DJ,
            "type_name": "播客",
        })
        if self.cookie:
            classes.append({
                "type_id": CAT_LIKED,
                "type_name": "我喜欢的",
            })
            classes.append({
                "type_id": CAT_COLLECT,
                "type_name": "收藏歌单",
            })
        return classes

    def homeContent(self, filter):
        result = {
            "class": self._classes(),
            "list": [dict(c) for c in HOME_CARDS],
        }
        if filter:
            values = [
                {
                    "n": "推荐",
                    "v": "",
                },
            ]
            for cid, name in DJ_CATS:
                values.append({
                    "n": name,
                    "v": cid,
                })
            result["filters"] = {
                CAT_DJ: [
                    {
                        "key": "djcat",
                        "name": "分类",
                        "init": "",
                        "value": values,
                    },
                ],
            }
        return result

    def homeVideoContent(self):
        return {
            "list": [dict(c) for c in HOME_CARDS],
        }

    def _hint_result(self, page, hint):
        if page != 1:
            return self._empty_page(page)
        return {
            "page": 1,
            "pagecount": 1,
            "limit": PAGE_SIZE,
            "total": 1,
            "list": [self._card(hint)],
        }

    def _fail_hint(self, page, title, prefix, e):
        return self._hint_result(page, self._hint_item(title, prefix + "（" + str(e)[:60] + "）"))

    def _page_of(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        return page

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_of(pg)
        cid = str(tid or "")
        if cid in (CAT_LIKED, CAT_COLLECT):
            if not self.cookie:
                hint = self._hint_item(
                    "还没填 Cookie",
                    "想看「我喜欢的」和收藏歌单：先在模块设置里填入网易云 Cookie（电脑网页版 music.163.com 登录后取 MUSIC_U），填好后这两类就会出现。",
                )
                return self._hint_result(page, hint)
            try:
                status, payload = self._liked_items() if cid == CAT_LIKED else self._collect_items()
            except Exception as e:
                return self._fail_hint(page, "加载失败", "个人歌单加载失败，请稍后再试。", e)
            if status == "hint":
                return self._hint_result(page, payload)
            items = self._filter_songs(payload)
            cards = [self._card(it) for it in self._upgrade_items(self._page_slice(items, page))]
            return self._exact_result(page, cards, len(items))
        if cid == CAT_DAILY:
            try:
                items = self._filter_songs(self._daily_items())
            except Exception as e:
                return self._fail_hint(page, "每日推荐加载失败", "每日推荐暂时拉不到，请稍后再试。", e)
            cards = [self._card(it) for it in self._upgrade_items(self._page_slice(items, page))]
            return self._exact_result(page, cards, len(items))
        if cid == CAT_RECPL:
            try:
                items = self._recommend_playlists()
            except Exception as e:
                return self._fail_hint(page, "推荐歌单加载失败", "推荐歌单暂时拉不到，请稍后再试。", e)
            cards = [self._card(it) for it in self._page_slice(items, page)]
            return self._exact_result(page, cards, len(items))
        if cid == CAT_PLAZA:
            try:
                items = self._plaza_page(page)
            except Exception as e:
                return self._fail_hint(page, "歌单广场加载失败", "歌单广场暂时拉不到，请稍后再试。", e)
            return self._known_result(page, [self._card(it) for it in items])
        if cid == CAT_ARTISTS:
            try:
                items, more = self._top_artists(page)
            except Exception as e:
                return self._fail_hint(page, "歌手加载失败", "歌手列表暂时拉不到，请稍后再试。", e)
            cards = [self._card(it) for it in items]
            result = self._known_result(page, cards)
            if more and cards and result["pagecount"] < page + 1:
                result["pagecount"] = page + 1
            return result
        if cid == CAT_DJ:
            fcat = ""
            if isinstance(extend, dict):
                fcat = str(extend.get("djcat") or "")
            try:
                if fcat:
                    items, has_more = self._dj_hot_page(fcat, page)
                else:
                    items, has_more = self._dj_recommend_page(page)
            except Exception as e:
                if fcat:
                    return self._fail_hint(page, "电台加载失败", "这个分类的电台暂时拉不到，请稍后再试。", e)
                return self._fail_hint(page, "播客加载失败", "播客暂时拉不到，请稍后再试。", e)
            cards = [self._card(it) for it in items]
            result = self._known_result(page, cards)
            if has_more and cards and result["pagecount"] < page + 1:
                result["pagecount"] = page + 1
            return result
        if cid.startswith("nme:djcat:"):
            cate_id = cid[len("nme:djcat:"):]
            try:
                items, has_more = self._dj_hot_page(cate_id, page)
            except Exception as e:
                return self._fail_hint(page, "电台加载失败", "这个分类的电台暂时拉不到，请稍后再试。", e)
            cards = [self._card(it) for it in items]
            result = self._known_result(page, cards)
            if has_more and cards and result["pagecount"] < page + 1:
                result["pagecount"] = page + 1
            return result
        if cid in [c[0] for c in CHARTS]:
            try:
                items = self._filter_songs(self._chart_tracks(cid))
            except Exception:
                return self._empty_page(page)
            cards = [self._card(it) for it in self._upgrade_items(self._page_slice(items, page))]
            return self._exact_result(page, cards, len(items))
        return self._empty_page(page)

    def searchContent(self, key, quick, pg="1"):
        kw = str(key or "").strip()
        page = self._page_of(pg)
        if not kw:
            return self._empty_page(page)
        served = page
        raw_full = False
        try:
            if self._logged_in():
                items = self._search_page(kw, page)
                raw_full = len(items) >= PAGE_SIZE
            else:
                items = []
                p = page
                for _ in range(11):
                    raw = self._search_page(kw, p)
                    served = p
                    raw_full = len(raw) >= PAGE_SIZE
                    items = self._filter_songs(raw)
                    if items or len(raw) < PAGE_SIZE:
                        break
                    total = self._search_total(kw)
                    if total is not None and p * PAGE_SIZE >= total:
                        break
                    p += 1
        except Exception:
            return self._empty_page(page)
        items = self._upgrade_items(items)
        cards = [self._card(it) for it in items]
        result = self._known_result(page, cards)
        song_total = self._search_total(kw)
        has_more = raw_full or (song_total is not None and song_total > served * PAGE_SIZE)
        if has_more and cards and result["pagecount"] < page + 1:
            result["pagecount"] = page + 1
        return result

    def _vod(self, raw, name, pic, content):
        return {
            "vod_id": raw,
            "vod_name": name,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_content": content,
        }

    def _dj_episodes(self, progs, level):
        out = []
        for p in progs:
            bits = []
            dt = _dur_text(p["dur"])
            if dt:
                bits.append("时长 " + dt)
            bits.extend(_marks(p["fee"] or 0, ""))
            name = (p["name"] + "\n" + " · ".join(bits)) if bits else p["name"]
            out.append(_ep_name(name) + "$" + str(p["sid"]) + "@@" + (level or ""))
        return out

    def detailContent(self, ids):
        if isinstance(ids, str):
            ids = [ids]
        if not ids:
            return {
                "list": [],
            }
        vods = []
        for raw0 in ids:
            raw = str(raw0)
            try:
                vods.append(self._detail(raw))
            except ValueError as e:
                return {
                    "list": [],
                    "msg": str(e),
                }
        return {
            "list": vods,
        }

    def _detail(self, raw):
        kind, ref = self._decode_id(raw)
        if kind == "bad":
            if raw.isdigit():
                kind = "song"
                ref = {
                    "sid": raw,
                    "idx": None,
                    "src": "",
                    "srcId": "",
                    "kw": "",
                    "page": "",
                    "name": "",
                    "artist": "",
                    "album": "",
                    "pic": "",
                    "fee": 0,
                    "q": "",
                }
            else:
                raise ValueError("歌曲条目无效")
        if kind == "hint":
            vod = self._vod(raw, "提示", "", self._summary([ref["msg"]]))
            vod["vod_play_from"] = "提示"
            vod["vod_play_url"] = "提示$hint@@" + quote(ref["msg"], safe="")
            return vod
        if kind == "pl":
            try:
                full = self._playlist_full(ref["pid"])
            except Exception as e:
                raise ValueError("歌单加载失败：" + str(e)[:80])
            pl_items = self._filter_songs(full["items"])
            name = full["name"] or ref["pname"] or "歌单"
            if not pl_items:
                structured = [
                    name,
                    "片源：超清母带",
                    "编号：" + str(ref["pid"]),
                ]
                if full.get("creator"):
                    structured.append("创建者：" + full["creator"])
                vod = self._vod(raw, name, full["pic"] or ref["ppic"], self._summary(self._synopsis_elements(full.get("desc"), structured)))
                vod["vod_play_from"] = "提示"
                vod["vod_play_url"] = "提示$hint@@" + quote("歌单暂无可播歌曲", safe="")
                return vod
            play_from, play_url = self._tier_sources([t[0] for t in TIERS], lambda lvl: self._episodes(pl_items, True, lvl))
            structured = [
                name,
                "片源：超清母带",
                "编号：" + str(ref["pid"]),
            ]
            if full.get("creator"):
                structured.append("创建者：" + full["creator"])
            vod = self._vod(raw, name, full["pic"] or ref["ppic"], self._summary(self._synopsis_elements(full.get("desc"), structured)))
            vod["vod_play_from"] = play_from
            vod["vod_play_url"] = play_url
            return vod
        if kind == "dj":
            try:
                full = self._dj_full(ref["djid"])
                if not full["progs"]:
                    raise Exception("这台电台暂时没有可播节目")
            except Exception as e:
                raise ValueError("电台加载失败：" + str(e)[:80])
            radio = full["radio"] or {}
            name = ref["djname"] or radio.get("name") or "电台"
            pic = ref["djpic"] or _https_pic(radio.get("picUrl") or "")
            if isinstance(ref.get("djfee"), int):
                fee_scope = ref["djfee"]
            elif isinstance(radio.get("feeScope"), int):
                fee_scope = radio["feeScope"]
            else:
                fee_scope = 0
            paid = fee_scope > 0 or (isinstance(radio.get("price"), (int, float)) and radio.get("price") > 0)
            dj = radio.get("dj") if isinstance(radio.get("dj"), dict) else {}
            structured = [
                name,
                "片源：标准",
                "编号：" + str(ref["djid"]),
            ]
            if dj.get("nickname"):
                structured.append("主播：" + dj["nickname"])
            cat = ref["djcat"] or radio.get("category") or ""
            if cat:
                structured.append(cat)
            if paid:
                structured.append("付费")
            play_from, play_url = self._tier_sources(DJ_TIER_IDS, lambda lvl: self._dj_episodes(full["progs"], lvl))
            vod = self._vod(raw, name, pic, self._summary(self._synopsis_elements(radio.get("desc"), structured)))
            if full["total"] > len(full["progs"]):
                vod["vod_remarks"] = "共" + str(full["total"]) + "期，已装配前" + str(len(full["progs"])) + "期"
            vod["vod_play_from"] = play_from
            vod["vod_play_url"] = play_url
            return vod
        if kind == "artist":
            try:
                return self._artist_detail(raw, ref)
            except ValueError:
                raise
            except Exception as e:
                raise ValueError("歌手加载失败：" + str(e)[:80])
        return self._song_detail(raw, ref)

    def _artist_detail(self, raw, ref):
        arid = ref["arid"]
        d_hot = self._get("/api/artist/top/song?id=" + quote(str(arid), safe=""))
        if not isinstance(d_hot.get("songs"), list):
            raise ValueError("歌手加载失败：歌手数据无效")
        hot = d_hot["songs"]
        hot_items = self._filter_songs([self._song_item(t, src="artist", src_id=str(arid), idx=i) for i, t in enumerate(hot)])
        sources = []
        if hot_items:
            sources.append(("热门歌曲", self._episodes(hot_items, True, "")))
        brief = ""
        try:
            d_al = self._get("/api/artist/albums/" + quote(str(arid), safe="") + "?limit=30")
            albums = d_al.get("hotAlbums") if isinstance(d_al.get("hotAlbums"), list) else []
            artist_obj = d_al.get("artist") if isinstance(d_al.get("artist"), dict) else {}
            brief = artist_obj.get("briefDesc") or ""
        except Exception:
            albums = []
        albums = albums[:8]
        if albums:
            reqs = []
            for al in albums:
                reqs.append({
                    "url": self.host + "/api/v1/album/" + quote(str(al.get("id")), safe=""),
                    "options": {
                        "headers": self._headers(),
                        "timeout": 8000,
                    },
                })
            resps = self.net.batch(reqs, 4)
            for al, resp in zip(albums, resps):
                try:
                    d_a = self._check_code(self._parse_resp(resp))
                except Exception:
                    continue
                songs = d_a.get("songs") if isinstance(d_a.get("songs"), list) else []
                if not songs:
                    continue
                items = self._filter_songs([self._song_item(t, src="album", src_id=str(al.get("id")), idx=i) for i, t in enumerate(songs)])
                if not items:
                    continue
                sources.append((al.get("name") or "专辑", self._episodes(items, True, "")))
        if not sources:
            raise ValueError("歌手加载失败：歌手数据无效")
        name = ref["aname"] or "歌手"
        structured = [
            name,
            "歌手",
            "编号：" + str(arid),
        ]
        vod = self._vod(raw, name, ref["apic"], self._summary(self._synopsis_elements(brief, structured)))
        vod["vod_play_from"] = "$$$".join(_ep_name(n) for n, _ in sources)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        vod["vod_play_url"] = "$$$".join("#".join(eps) for _, eps in sources)
        return vod

    def _fetch_song(self, sid):
        c_param = json.dumps([
            {
                "id": int(sid),
            },
        ], separators=(",", ":"))
        d = self._get("/api/v3/song/detail?c=" + quote(c_param, safe=""))
        songs = d.get("songs")
        if not isinstance(songs, list):
            raise ValueError("歌曲加载失败：歌曲数据无效")
        if not songs:
            raise ValueError("歌曲不存在")
        song = songs[0]
        if not isinstance(song, dict) or str(song.get("id")) != str(sid):
            raise ValueError("歌曲加载失败：歌曲数据无效")
        return song

    def _song_pic(self, sid_num):
        key = "nme:songpic:" + str(sid_num)
        cached = self._cache_get(key)
        if cached is not None:
            return cached
        try:
            song = self._fetch_song(sid_num)
            pic = self._song_item(song)["pic"]
        except Exception:
            self._cache_set(key, "", 1800)
            return ""
        self._cache_set(key, pic, 1800)
        return pic

    def _song_detail(self, raw, ref):
        sid = ref["sid"]
        try:
            sid_num = int(sid)
        except Exception:
            sid_num = 0
        if not sid_num:
            raise ValueError("歌曲条目无效")
        if not ref["name"]:
            try:
                song = self._fetch_song(sid_num)
            except ValueError:
                raise
            except Exception as e:
                raise ValueError("歌曲加载失败：" + str(e)[:80])
            try:
                fetched = self._song_item(song)
            except Exception:
                raise ValueError("歌曲加载失败：歌曲数据无效")
            ref["name"] = fetched["name"]
            ref["artist"] = fetched["artist"]
            ref["album"] = fetched["album"]
            ref["pic"] = fetched["pic"]
            ref["fee"] = fetched["fee"]
            ref["q"] = fetched["q"]
            self._cache_set("nme:songpic:" + str(sid_num), fetched["pic"], 1800)
        if not ref["pic"]:
            pic = self._song_pic(sid_num)
            if pic:
                ref["pic"] = pic
        title = ref["name"] or str(sid)
        queue_form = False
        slice_items = None
        q = self._queue_for(ref)
        if q is not None:
            q_items = self._filter_songs(q[0])
            pos = -1
            idx = ref["idx"]
            if isinstance(idx, int) and 0 <= idx < len(q_items) and str(q_items[idx]["sid"]) == str(sid):
                pos = idx
            if pos < 0:
                for i, it in enumerate(q_items):
                    if str(it["sid"]) == str(sid):
                        pos = i
                        break
            if pos >= 0:
                slice_items = q_items[pos:]
                queue_form = len(slice_items) > 1

        def build(lvl):
            if slice_items is not None:
                return self._episodes(slice_items, queue_form, lvl, main_first=True)
            return [_ep_name(title) + "$" + str(sid) + "@@" + (lvl or "")]

        play_from, play_url = self._tier_sources([t[0] for t in TIERS], build)
        try:
            self._probe_top([sid_num])
        except Exception:
            pass
        marks = _marks(ref["fee"], self._top_cache.get(str(sid)) or ref["q"])
        tail = ((ref["artist"] + " · " + ref["album"]) if ref["artist"] else ref["album"]) if ref["album"] else ref["artist"]
        elements = [
            title,
        ]
        if tail:
            elements.append(tail)
        elements.extend(marks)
        elements.append("片源：超清母带")
        elements.append("编号：" + str(sid))
        vod = self._vod(raw, title, ref["pic"], self._summary(elements))
        vod["vod_play_from"] = play_from
        vod["vod_play_url"] = play_url
        if not queue_form and ref["artist"]:
            vod["vod_actor"] = ref["artist"]
        return vod

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        eid = str(id or "")
        if eid.startswith("hint@@"):
            return {
                "parse": 0,
                "msg": unquote(eid[len("hint@@"):]),
            }
        parts = eid.split("@@")
        sid = parts[0]
        level = parts[1] if len(parts) > 1 else ""
        try:
            sid_num = int(sid)
        except Exception:
            sid_num = 0
        if not sid_num:
            return {
                "parse": 0,
                "msg": "播放单元无效",
            }
        tier = _tier_by_id(level) or _tier_by_name(flag) or TIERS[0]
        trial = None
        try:
            data = self._v1_data([sid_num], tier[0])
            x = data[0] if data else None
            if isinstance(x, dict) and x.get("url"):
                return {
                    "parse": 0,
                    "url": _strip_sign(x["url"]),
                    "header": {
                        "User-Agent": UA,
                        "Referer": self.host + "/",
                    },
                }
            if isinstance(x, dict) and x.get("freeTrialInfo"):
                trial = x
        except Exception:
            pass
        for br in (999000, 320000, 128000):
            if br > tier[2]:
                continue
            try:
                d = self._get("/api/song/enhance/player/url?ids=" + quote("[" + str(sid_num) + "]", safe="") + "&br=" + str(br))
            except Exception as e:
                return {
                    "parse": 0,
                    "msg": str(e),
                }
            x = d["data"][0] if isinstance(d.get("data"), list) and d["data"] else None
            if isinstance(x, dict) and x.get("url"):
                return {
                    "parse": 0,
                    "url": _strip_sign(x["url"]),
                    "header": {
                        "User-Agent": UA,
                        "Referer": self.host + "/",
                    },
                }
            if isinstance(x, dict) and x.get("freeTrialInfo") and trial is None:
                trial = x
        if trial is not None:
            return {
                "parse": 0,
                "msg": TRIAL_MSG,
            }
        return {
            "parse": 0,
            "msg": "没拿到播放地址：这首歌可能受版权/地区限制" + ("" if self.cookie else "，或是会员歌曲——在模块设置里填入网易云 Cookie 后可播"),
        }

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
