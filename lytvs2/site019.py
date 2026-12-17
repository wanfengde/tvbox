# 华视影院 FongMi 爬虫 v1.1.1（Roman，2026-12-01）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

import hashlib
import json
import re
import time
from urllib.parse import quote

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

DEFAULT_HOST = "https://www.lwdys.com"
SITE_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
SIGN_KEY = "cb808529bae6b6be45ecfab29a4889bc"
BRAND = "蝴蝶影视"
LINE_NAME = "正片"
POSTER_RATIO = 0.67
PAGE_SIZE = 48
SEARCH_PAGE_SIZE = 12
TIMEOUT_MS = 8000
DETAIL_FAIL_TEXT = "未找到该影片"
NO_SOURCE_TEXT = "未找到可播放片源"
FILTER_ORDER = [
    "type",
    "class",
    "area",
    "year",
    "lang",
    "by",
]

CATEGORIES_DATA = [
    {
        "type_id": "1",
        "type_name": "电影",
        "filters": [
            {
                "key": "type",
                "name": "类型",
                "init": "",
                "value": [
                    {
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "喜剧",
                        "v": "/type/22",
                    },
                    {
                        "n": "动作",
                        "v": "/type/23",
                    },
                    {
                        "n": "科幻",
                        "v": "/type/30",
                    },
                    {
                        "n": "爱情",
                        "v": "/type/26",
                    },
                    {
                        "n": "悬疑",
                        "v": "/type/27",
                    },
                    {
                        "n": "奇幻",
                        "v": "/type/87",
                    },
                    {
                        "n": "剧情",
                        "v": "/type/37",
                    },
                    {
                        "n": "恐怖",
                        "v": "/type/36",
                    },
                    {
                        "n": "犯罪",
                        "v": "/type/35",
                    },
                    {
                        "n": "动画",
                        "v": "/type/33",
                    },
                    {
                        "n": "惊悚",
                        "v": "/type/34",
                    },
                    {
                        "n": "战争",
                        "v": "/type/25",
                    },
                    {
                        "n": "冒险",
                        "v": "/type/31",
                    },
                    {
                        "n": "灾难",
                        "v": "/type/81",
                    },
                    {
                        "n": "伦理",
                        "v": "/type/83",
                    },
                    {
                        "n": "其他",
                        "v": "/type/43",
                    },
                ],
            },
            {
                "key": "area",
                "name": "地区",
                "init": "",
                "value": [
                    {
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "中国大陆",
                        "v": "/area/中国大陆",
                    },
                    {
                        "n": "中国香港",
                        "v": "/area/中国香港",
                    },
                    {
                        "n": "中国台湾",
                        "v": "/area/中国台湾",
                    },
                    {
                        "n": "美国",
                        "v": "/area/美国",
                    },
                    {
                        "n": "日本",
                        "v": "/area/日本",
                    },
                    {
                        "n": "韩国",
                        "v": "/area/韩国",
                    },
                    {
                        "n": "印度",
                        "v": "/area/印度",
                    },
                    {
                        "n": "泰国",
                        "v": "/area/泰国",
                    },
                    {
                        "n": "其他",
                        "v": "/area/其他",
                    },
                ],
            },
            {
                "key": "year",
                "name": "年份",
                "init": "",
                "value": [
                    {
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "2026",
                        "v": "/year/2026",
                    },
                    {
                        "n": "2025",
                        "v": "/year/2025",
                    },
                    {
                        "n": "2024",
                        "v": "/year/2024",
                    },
                    {
                        "n": "2023",
                        "v": "/year/2023",
                    },
                    {
                        "n": "2022",
                        "v": "/year/2022",
                    },
                    {
                        "n": "2021",
                        "v": "/year/2021",
                    },
                    {
                        "n": "2020",
                        "v": "/year/2020",
                    },
                    {
                        "n": "2019",
                        "v": "/year/2019",
                    },
                    {
                        "n": "2018",
                        "v": "/year/2018",
                    },
                    {
                        "n": "2017",
                        "v": "/year/2017",
                    },
                    {
                        "n": "2016",
                        "v": "/year/2016",
                    },
                    {
                        "n": "2015",
                        "v": "/year/2015",
                    },
                    {
                        "n": "2014",
                        "v": "/year/2014",
                    },
                    {
                        "n": "2013",
                        "v": "/year/2013",
                    },
                    {
                        "n": "2012",
                        "v": "/year/2012",
                    },
                    {
                        "n": "2011",
                        "v": "/year/2011",
                    },
                    {
                        "n": "2010",
                        "v": "/year/2010",
                    },
                    {
                        "n": "2009~2000",
                        "v": "/year/2009~2000",
                    },
                ],
            },
            {
                "key": "lang",
                "name": "语言",
                "init": "",
                "value": [
                    {
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "国语",
                        "v": "/lang/国语",
                    },
                    {
                        "n": "英语",
                        "v": "/lang/英语",
                    },
                    {
                        "n": "粤语",
                        "v": "/lang/粤语",
                    },
                    {
                        "n": "韩语",
                        "v": "/lang/韩语",
                    },
                    {
                        "n": "日语",
                        "v": "/lang/日语",
                    },
                    {
                        "n": "其他",
                        "v": "/lang/其他",
                    },
                ],
            },
            {
                "key": "by",
                "name": "排序",
                "init": "/sortType/1/sortOrder/0",
                "value": [
                    {
                        "n": "上映时间",
                        "v": "/sortType/1/sortOrder/0",
                    },
                    {
                        "n": "人气高低",
                        "v": "/sortType/3/sortOrder/0",
                    },
                    {
                        "n": "评分高低",
                        "v": "/sortType/4/sortOrder/0",
                    },
                ],
            },
        ],
    },
    {
        "type_id": "2",
        "type_name": "电视剧",
        "filters": [
            {
                "key": "type",
                "name": "类型",
                "init": "",
                "value": [
                    {
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "国产剧",
                        "v": "/type/14",
                    },
                    {
                        "n": "欧美剧",
                        "v": "/type/15",
                    },
                    {
                        "n": "港台剧",
                        "v": "/type/16",
                    },
                    {
                        "n": "日韩剧",
                        "v": "/type/62",
                    },
                    {
                        "n": "其他剧",
                        "v": "/type/68",
                    },
                ],
            },
            {
                "key": "class",
                "name": "剧情",
                "init": "",
                "value": [
                    {
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "古装",
                        "v": "/class/古装",
                    },
                    {
                        "n": "战争",
                        "v": "/class/战争",
                    },
                    {
                        "n": "喜剧",
                        "v": "/class/喜剧",
                    },
                    {
                        "n": "家庭",
                        "v": "/class/家庭",
                    },
                    {
                        "n": "犯罪",
                        "v": "/class/犯罪",
                    },
                    {
                        "n": "动作",
                        "v": "/class/动作",
                    },
                    {
                        "n": "奇幻",
                        "v": "/class/奇幻",
                    },
                    {
                        "n": "剧情",
                        "v": "/class/剧情",
                    },
                    {
                        "n": "历史",
                        "v": "/class/历史",
                    },
                    {
                        "n": "短片",
                        "v": "/class/短片",
                    },
                ],
            },
            {
                "key": "area",
                "name": "地区",
                "init": "",
                "value": [
                    {
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "中国大陆",
                        "v": "/area/中国大陆",
                    },
                    {
                        "n": "中国香港",
                        "v": "/area/中国香港",
                    },
                    {
                        "n": "中国台湾",
                        "v": "/area/中国台湾",
                    },
                    {
                        "n": "日本",
                        "v": "/area/日本",
                    },
                    {
                        "n": "韩国",
                        "v": "/area/韩国",
                    },
                    {
                        "n": "美国",
                        "v": "/area/美国",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                    },
                    {
                        "n": "泰国",
                        "v": "/area/泰国",
                    },
                    {
                        "n": "其他",
                        "v": "/area/其他",
                    },
                ],
            },
            {
                "key": "year",
                "name": "时间",
                "init": "",
                "value": [
                    {
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "2026",
                        "v": "/year/2026",
                    },
                    {
                        "n": "2025",
                        "v": "/year/2025",
                    },
                    {
                        "n": "2024",
                        "v": "/year/2024",
                    },
                    {
                        "n": "2023",
                        "v": "/year/2023",
                    },
                    {
                        "n": "2022",
                        "v": "/year/2022",
                    },
                    {
                        "n": "2021",
                        "v": "/year/2021",
                    },
                    {
                        "n": "2020",
                        "v": "/year/2020",
                    },
                    {
                        "n": "2019",
                        "v": "/year/2019",
                    },
                    {
                        "n": "2018",
                        "v": "/year/2018",
                    },
                    {
                        "n": "2017",
                        "v": "/year/2017",
                    },
                    {
                        "n": "2016",
                        "v": "/year/2016",
                    },
                    {
                        "n": "2015",
                        "v": "/year/2015",
                    },
                    {
                        "n": "2014",
                        "v": "/year/2014",
                    },
                    {
                        "n": "2013",
                        "v": "/year/2013",
                    },
                    {
                        "n": "2012",
                        "v": "/year/2012",
                    },
                    {
                        "n": "2011",
                        "v": "/year/2011",
                    },
                    {
                        "n": "2010",
                        "v": "/year/2010",
                    },
                ],
            },
            {
                "key": "lang",
                "name": "语言",
                "init": "",
                "value": [
                    {
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "普通话",
                        "v": "/lang/普通话",
                    },
                    {
                        "n": "英语",
                        "v": "/lang/英语",
                    },
                    {
                        "n": "粤语",
                        "v": "/lang/粤语",
                    },
                    {
                        "n": "韩语",
                        "v": "/lang/韩语",
                    },
                    {
                        "n": "日语",
                        "v": "/lang/日语",
                    },
                    {
                        "n": "泰语",
                        "v": "/lang/泰语",
                    },
                    {
                        "n": "其他",
                        "v": "/lang/其他",
                    },
                ],
            },
            {
                "key": "by",
                "name": "排序",
                "init": "/sortType/1/sortOrder/0",
                "value": [
                    {
                        "n": "最近更新",
                        "v": "/sortType/1/sortOrder/0",
                    },
                    {
                        "n": "添加时间",
                        "v": "/sortType/2/sortOrder/0",
                    },
                    {
                        "n": "人气高低",
                        "v": "/sortType/3/sortOrder/0",
                    },
                    {
                        "n": "评分高低",
                        "v": "/sortType/4/sortOrder/0",
                    },
                ],
            },
        ],
    },
    {
        "type_id": "3",
        "type_name": "综艺",
        "filters": [
            {
                "key": "type",
                "name": "类型",
                "init": "",
                "value": [
                    {
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "国产综艺",
                        "v": "/type/69",
                    },
                    {
                        "n": "港台综艺",
                        "v": "/type/70",
                    },
                    {
                        "n": "日韩综艺",
                        "v": "/type/72",
                    },
                    {
                        "n": "欧美综艺",
                        "v": "/type/73",
                    },
                ],
            },
            {
                "key": "class",
                "name": "剧情",
                "init": "",
                "value": [
                    {
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "真人秀",
                        "v": "/class/真人秀",
                    },
                    {
                        "n": "音乐",
                        "v": "/class/音乐",
                    },
                    {
                        "n": "脱口秀",
                        "v": "/class/脱口秀",
                    },
                ],
            },
            {
                "key": "area",
                "name": "地区",
                "init": "",
                "value": [
                    {
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "中国大陆",
                        "v": "/area/中国大陆",
                    },
                    {
                        "n": "中国香港",
                        "v": "/area/中国香港",
                    },
                    {
                        "n": "中国台湾",
                        "v": "/area/中国台湾",
                    },
                    {
                        "n": "日本",
                        "v": "/area/日本",
                    },
                    {
                        "n": "韩国",
                        "v": "/area/韩国",
                    },
                    {
                        "n": "美国",
                        "v": "/area/美国",
                    },
                    {
                        "n": "其他",
                        "v": "/area/其他",
                    },
                ],
            },
            {
                "key": "year",
                "name": "时间",
                "init": "",
                "value": [
                    {
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "2026",
                        "v": "/year/2026",
                    },
                    {
                        "n": "2025",
                        "v": "/year/2025",
                    },
                    {
                        "n": "2024",
                        "v": "/year/2024",
                    },
                    {
                        "n": "2023",
                        "v": "/year/2023",
                    },
                    {
                        "n": "2022",
                        "v": "/year/2022",
                    },
                    {
                        "n": "2021",
                        "v": "/year/2021",
                    },
                    {
                        "n": "2020",
                        "v": "/year/2020",
                    },
                ],
            },
            {
                "key": "lang",
                "name": "语言",
                "init": "",
                "value": [
                    {
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "国语",
                        "v": "/lang/国语",
                    },
                    {
                        "n": "英语",
                        "v": "/lang/英语",
                    },
                    {
                        "n": "粤语",
                        "v": "/lang/粤语",
                    },
                    {
                        "n": "韩语",
                        "v": "/lang/韩语",
                    },
                    {
                        "n": "日语",
                        "v": "/lang/日语",
                    },
                    {
                        "n": "其他",
                        "v": "/lang/其他",
                    },
                ],
            },
            {
                "key": "by",
                "name": "排序",
                "init": "/sortType/1/sortOrder/0",
                "value": [
                    {
                        "n": "最近更新",
                        "v": "/sortType/1/sortOrder/0",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                    },
                    {
                        "n": "添加时间",
                        "v": "/sortType/2/sortOrder/0",
                    },
                    {
                        "n": "人气高低",
                        "v": "/sortType/3/sortOrder/0",
                    },
                    {
                        "n": "评分高低",
                        "v": "/sortType/4/sortOrder/0",
                    },
                ],
            },
        ],
    },
    {
        "type_id": "4",
        "type_name": "动漫",
        "filters": [
            {
                "key": "type",
                "name": "类型",
                "init": "",
                "value": [
                    {
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "国产动漫",
                        "v": "/type/75",
                    },
                    {
                        "n": "日韩动漫",
                        "v": "/type/76",
                    },
                    {
                        "n": "欧美动漫",
                        "v": "/type/77",
                    },
                ],
            },
            {
                "key": "class",
                "name": "剧情",
                "init": "",
                "value": [
                    {
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "喜剧",
                        "v": "/class/喜剧",
                    },
                    {
                        "n": "科幻",
                        "v": "/class/科幻",
                    },
                    {
                        "n": "热血",
                        "v": "/class/热血",
                    },
                    {
                        "n": "冒险",
                        "v": "/class/冒险",
                    },
                    {
                        "n": "动作",
                        "v": "/class/动作",
                    },
                    {
                        "n": "运动",
                        "v": "/class/运动",
                    },
                    {
                        "n": "战争",
                        "v": "/class/战争",
                    },
                    {
                        "n": "儿童",
                        "v": "/class/儿童",
                    },
                ],
            },
            {
                "key": "area",
                "name": "地区",
                "init": "",
                "value": [
                    {
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "中国大陆",
                        "v": "/area/中国大陆",
                    },
                    {
                        "n": "日本",
                        "v": "/area/日本",
                    },
                    {
                        "n": "美国",
                        "v": "/area/美国",
                    },
                    {
                        "n": "其他",
                        "v": "/area/其他",
                    },
                ],
            },
            {
                "key": "year",
                "name": "时间",
                "init": "",
                "value": [
                    {
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "2026",
                        "v": "/year/2026",
                    },
                    {
                        "n": "2025",
                        "v": "/year/2025",
                    },
                    {
                        "n": "2024",
                        "v": "/year/2024",
                    },
                    {
                        "n": "2023",
                        "v": "/year/2023",
                    },
                    {
                        "n": "2022",
                        "v": "/year/2022",
                    },
                    {
                        "n": "2021",
                        "v": "/year/2021",
                    },
                    {
                        "n": "2020",
                        "v": "/year/2020",
                    },
                    {
                        "n": "2019",
                        "v": "/year/2019",
                    },
                    {
                        "n": "2018",
                        "v": "/year/2018",
                    },
                    {
                        "n": "2017",
                        "v": "/year/2017",
                    },
                    {
                        "n": "2016",
                        "v": "/year/2016",
                    },
                    {
                        "n": "2015",
                        "v": "/year/2015",
                    },
                    {
                        "n": "2014",
                        "v": "/year/2014",
                    },
                    {
                        "n": "2013",
                        "v": "/year/2013",
                    },
                    {
                        "n": "2012",
                        "v": "/year/2012",
                    },
                    {
                        "n": "2011",
                        "v": "/year/2011",
                    },
                    {
                        "n": "2010",
                        "v": "/year/2010",
                    },
                ],
            },
            {
                "key": "lang",
                "name": "语言",
                "init": "",
                "value": [
                    {
                        "n": "全部",
                        "v": "",
                    },
                    {
                        "n": "国语",
                        "v": "/lang/国语",
                    },
                    {
                        "n": "英语",
                        "v": "/lang/英语",
                    },
                    {
                        "n": "日语",
                        "v": "/lang/日语",
                    },
                    {
                        "n": "其他",
                        "v": "/lang/其他",
                    },
                ],
            },
            {
                "key": "by",
                "name": "排序",
                "init": "/sortType/1/sortOrder/0",
                "value": [
                    {
                        "n": "最近更新",
                        "v": "/sortType/1/sortOrder/0",
                    },
                    {
                        "n": "添加时间",
                        "v": "/sortType/2/sortOrder/0",
                    },
                    {
                        "n": "人气高低",
                        "v": "/sortType/3/sortOrder/0",
                    },
                    {
                        "n": "评分高低",
                        "v": "/sortType/4/sortOrder/0",
                    },
                ],
            },
        ],
    },
]


def _md5_hex(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def _sha1_hex(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def _clean_text(raw):
    if raw is None:
        return ""
    return re.sub(r"[\r\n\t]+", " ", str(raw)).strip()


def _split_tags(raw):
    if raw is None:
        return []
    s = str(raw)
    for ch in ("，", "、", ";", "；"):
        s = s.replace(ch, ",")
    out = []
    for part in s.split(","):
        p = part.strip()
        if p:
            out.append(p)
    return out


def _format_status(meta):
    clean = _clean_text(meta)
    if clean:
        return BRAND + " | " + clean
    return BRAND


def _status_raw(row):
    try:
        is_movie = int(row.get("typeId1")) == 1
    except Exception:
        is_movie = False
    if is_movie:
        return row.get("vodVersion")
    return row.get("vodRemarks")


def _quote_path(value):
    parts = str(value).split("/")
    return "/".join(quote(part, safe="!*'()") for part in parts)


def _extract_rsc_list(html_text):
    if not html_text:
        return []
    for marker in ('\\"list\\":[', '"list":['):
        start = 0
        while True:
            idx = html_text.find(marker, start)
            if idx == -1:
                break
            bracket_pos = idx + len(marker) - 1
            depth = 0
            end_pos = -1
            limit = min(len(html_text), bracket_pos + 150000)
            for i in range(bracket_pos, limit):
                c = html_text[i]
                if c == "[":
                    depth += 1
                elif c == "]":
                    depth -= 1
                    if depth == 0:
                        end_pos = i + 1
                        break
            if end_pos != -1:
                chunk = html_text[bracket_pos:end_pos]
                if "vodId" in chunk:
                    clean = chunk.replace('\\"', '"').replace('\\\\', '\\')
                    try:
                        data = json.loads(clean)
                    except Exception:
                        data = None
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                    if isinstance(data, list) and data and isinstance(data[0], dict) and "vodId" in data[0]:
                        return data
            start = idx + len(marker)
    return []


def _episode_name(name):
    return str(name or "").replace("$", "_").replace("#", "_")


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.host = DEFAULT_HOST

    def init(self, extend=""):
        cfg = {}
        if isinstance(extend, dict):
            cfg = extend
        elif isinstance(extend, str) and extend:
            try:
                cfg = json.loads(extend)
            except Exception:
                cfg = {}
        custom = ""
        if isinstance(cfg, dict):
            custom = str(cfg.get("host", "") or "").strip()
        if custom and custom.startswith("http"):
            self.host = custom.rstrip("/")
        else:
            self.host = DEFAULT_HOST
        return None

    def isVideoFormat(self, url):
        low = str(url or "").lower()
        return (".m3u8" in low) or (".mp4" in low) or (".flv" in low) or (".mpd" in low)

    def manualVideoCheck(self):
        return False

    def destroy(self):
        return None

    def _base_headers(self):
        return {
            "User-Agent": SITE_UA,
            "Referer": self.host + "/",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }

    def _sign(self, params_str):
        t = str(int(time.time() * 1000))
        if params_str:
            data = params_str + "&key=" + SIGN_KEY + "&t=" + t
        else:
            data = "key=" + SIGN_KEY + "&t=" + t
        return t, _sha1_hex(_md5_hex(data))

    def _request(self, url, headers):
        try:
            resp = self.net.req(url, {
                "headers": headers,
                "timeout": TIMEOUT_MS,
                "buffer": 3,
            })
        except Exception:
            return None
        if not isinstance(resp, dict):
            return None
        if resp.get("error"):
            return None
        code = resp.get("code", 0)
        if not isinstance(code, int) or code < 200 or code >= 300:
            return None
        raw = resp.get("content", b"")
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        if not isinstance(raw, (bytes, bytearray)):
            return None
        return bytes(raw)

    def _fetch_json(self, path, params_str):
        headers = self._base_headers()
        t, sign = self._sign(params_str)
        headers["t"] = t
        headers["sign"] = sign
        raw = self._request(self.host + path, headers)
        if raw is None:
            return None
        try:
            return json.loads(raw.decode("utf-8", "replace"))
        except Exception:
            return None

    def _fetch_text(self, url):
        raw = self._request(url, self._base_headers())
        if raw is None:
            return ""
        return raw.decode("utf-8", "replace")

    def _to_page(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        return page

    def _card(self, row):
        card = {
            "vod_id": str(row.get("vodId")),
            "vod_name": str(row.get("vodName") or ""),
            "vod_pic": str(row.get("vodPic") or ""),
            "vod_remarks": _format_status(_status_raw(row)),
            "style": {
                "type": "rect",
                "ratio": POSTER_RATIO,
            },
        }
        genres = _split_tags(row.get("vodClass"))
        if genres:
            card["vod_class"] = ",".join(genres)
        return card

    def _rows_to_cards(self, rows):
        cards = []
        if isinstance(rows, list):
            for row in rows:
                if isinstance(row, dict) and row.get("vodId") is not None and str(row.get("vodId")) != "":
                    cards.append(self._card(row))
        return cards

    def _page_form(self, page, cards, limit):
        n = len(cards)
        if n == 0:
            return {
                "page": page,
                "pagecount": 1,
                "limit": limit,
                "total": 0,
                "list": [],
            }
        if n >= limit:
            pagecount = page + 1
        else:
            pagecount = page
        return {
            "page": page,
            "pagecount": pagecount,
            "limit": limit,
            "total": (page - 1) * limit + n,
            "list": cards,
        }

    def homeContent(self, filter):
        classes = []
        for c in CATEGORIES_DATA:
            classes.append({
                "type_id": c["type_id"],
                "type_name": c["type_name"],
            })
        result = {
            "class": classes,
        }
        if filter:
            filters = {}
            for c in CATEGORIES_DATA:
                rows = []
                for row in c["filters"]:
                    rows.append({
                        "key": row["key"],
                        "name": row["name"],
                        "init": row["init"],
                        "value": [dict(o) for o in row["value"]],
                    })
                filters[c["type_id"]] = rows
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        data = self._fetch_json("/api/mw-movie/anonymous/home/hotSearch", "")
        rows = data.get("data") if isinstance(data, dict) else None
        if not isinstance(rows, list):
            return {
                "list": [],
            }
        return {
            "list": self._rows_to_cards(rows),
        }

    def categoryContent(self, tid, pg, filter, extend):
        page = self._to_page(pg)
        category_id = str(tid or "").strip() or "1"
        ext = extend if isinstance(extend, dict) else {}
        sub = ""
        for key in FILTER_ORDER:
            val = ext.get(key)
            if val:
                sub += str(val)
        url = self.host + "/vod/show/id/" + category_id + _quote_path(sub) + "/page/" + str(page)
        html = self._fetch_text(url)
        rows = _extract_rsc_list(html)
        return self._page_form(page, self._rows_to_cards(rows), PAGE_SIZE)

    def searchContent(self, key, quick, pg="1"):
        page = self._to_page(pg)
        keyword = str(key or "")
        params_str = "keyword=" + keyword + "&pageNum=" + str(page) + "&pageSize=" + str(SEARCH_PAGE_SIZE)
        path = "/api/mw-movie/anonymous/video/searchByWord?keyword=" + quote(keyword, safe="!*'()")
        path += "&pageNum=" + str(page) + "&pageSize=" + str(SEARCH_PAGE_SIZE)
        data = self._fetch_json(path, params_str)
        rows = None
        if isinstance(data, dict):
            inner = data.get("data")
            if isinstance(inner, dict):
                result = inner.get("result")
                if isinstance(result, dict):
                    rows = result.get("list")
        if not isinstance(rows, list):
            return self._page_form(page, [], SEARCH_PAGE_SIZE)
        return self._page_form(page, self._rows_to_cards(rows), SEARCH_PAGE_SIZE)

    def _brand_block(self):
        lines = [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.host,
            "━" * 28,
        ]
        return "\n".join(lines)

    def _summary(self, data, genres, item_id):
        lines = [self._brand_block()]
        content = data.get("vodContent")
        content = "" if content is None else str(content).strip()
        if content:
            lines.append(content)
        else:
            lines.append("标题：" + str(data.get("vodName") or ""))
            cat_text = "、".join(genres) if genres else str(data.get("typeName") or "")
            lines.append("分类：" + cat_text)
            lines.append("片源：" + LINE_NAME)
            lines.append("编号：" + item_id)
        return "\n".join(lines)

    def _fetch_detail(self, raw):
        for attempt in range(2):
            data = self._fetch_json("/api/mw-movie/anonymous/video/detail?id=" + raw, "id=" + raw)
            inner = data.get("data") if isinstance(data, dict) else None
            if isinstance(inner, dict):
                return inner
            if isinstance(data, dict) and data.get("code") == 900404:
                raise ValueError(DETAIL_FAIL_TEXT)
        raise ValueError(DETAIL_FAIL_TEXT)

    def _detail(self, video_id):
        raw = str(video_id or "")
        if not raw.strip():
            raise ValueError(DETAIL_FAIL_TEXT)
        inner = self._fetch_detail(raw)
        item_id = raw
        title = str(inner.get("vodName") or "")
        genres = _split_tags(inner.get("vodClass"))
        actors = _split_tags(inner.get("vodActor"))
        director = _clean_text(inner.get("vodDirector"))
        pic = str(inner.get("vodPic") or "")
        episodes = []
        play_list = inner.get("episodeList")
        if not isinstance(play_list, list):
            play_list = []
        valid_eps = []
        for i, ep in enumerate(play_list):
            if isinstance(ep, dict) and ep.get("nid") is not None:
                valid_eps.append((i, ep))
        for i, ep in valid_eps:
            nm = ep.get("name")
            nm = "" if nm is None else str(nm)
            nm = _episode_name(nm)
            if not nm:
                sort_val = ep.get("sort")
                nm = str(sort_val) if sort_val is not None else str(i + 1)
            if len(valid_eps) == 1 and title:
                nm = _episode_name(title)
                if not nm:
                    nm = str(ep.get("sort") if ep.get("sort") is not None else i + 1)
            env = {
                "vodId": item_id,
                "nid": str(ep.get("nid")),
            }
            episodes.append(nm + "$" + json.dumps(env, ensure_ascii=False))
        content = self._summary(inner, genres, item_id)
        remarks = _format_status(_status_raw(inner))
        if episodes:
            play_url = "#".join(episodes)
        else:
            content = content + "\n" + NO_SOURCE_TEXT
            notice_env = {
                "notice": NO_SOURCE_TEXT,
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            }
            play_url = "暂无播放源$" + json.dumps(notice_env, ensure_ascii=False)
            remarks = NO_SOURCE_TEXT
        year = inner.get("vodYear")
        year_text = "" if year is None else str(year)
        vod = {
            "vod_id": raw,
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_year": year_text if (year_text and year_text != "0") else "",
            "vod_remarks": remarks,
            "vod_actor": ",".join(actors),
            "vod_director": director,
            "vod_content": content,
            "vod_play_from": LINE_NAME,
            "vod_play_url": play_url,
        }
        if genres:
            vod["vod_class"] = ",".join(genres)
        return {
            "list": [vod],
        }

    def detailContent(self, ids):
        if not ids:
            return {
                "list": [],
            }
        if not isinstance(ids, (list, tuple)):
            ids = [ids]
        vods = []
        for video_id in ids:
            try:
                resp = self._detail(video_id)
            except ValueError as e:
                return {
                    "list": [],
                    "msg": str(e),
                }
            vods.extend(resp.get("list", []))
        return {
            "list": vods,
        }

    def _play_result(self, url, headers):
        result = {
            "parse": 0,
            "url": url,
            "header": headers,
        }
        path = url.split("?", 1)[0].split("#", 1)[0].rstrip("/").lower()
        known = (".m3u8", ".mp4", ".flv", ".ts", ".mkv", ".webm", ".mov")
        if not path.endswith(known):
            result["format"] = "hls"
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        raw = str(id or "").strip()
        env = None
        if raw.startswith("{"):
            try:
                obj = json.loads(raw)
            except Exception:
                obj = None
            if isinstance(obj, dict):
                if obj.get("notice"):
                    return {
                        "parse": 0,
                        "msg": str(obj["notice"]),
                    }
                env = obj
        if env is None:
            return {
                "parse": 0,
                "msg": "缺少播放标识",
            }
        vod_id = str(env.get("vodId") or "")
        nid = str(env.get("nid") or "")
        if not vod_id or not nid:
            return {
                "parse": 0,
                "msg": "缺少播放标识",
            }
        params_str = "id=" + vod_id + "&nid=" + nid
        data = self._fetch_json("/api/mw-movie/anonymous/v2/video/episode/url?id=" + vod_id + "&nid=" + nid, params_str)
        play_url = ""
        if isinstance(data, dict):
            inner = data.get("data")
            if isinstance(inner, dict):
                lst = inner.get("list")
                if isinstance(lst, list) and lst and isinstance(lst[0], dict) and lst[0].get("url"):
                    play_url = str(lst[0]["url"])
        if not play_url:
            return {
                "parse": 0,
                "msg": "未能提取到播放地址",
            }
        headers = {
            "User-Agent": SITE_UA,
            "Referer": self.host + "/",
        }
        return self._play_result(play_url, headers)

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [
            404,
            "text/plain; charset=utf-8",
            b"Proxy not configured",
            {},
        ]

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
