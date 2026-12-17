# 瓜子影视 FongMi 蜘蛛 v1.0.0（Butterfly，2026-12-04）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import json
import urllib.parse

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass


TIMEOUT_MS = 8000
PAGE_SIZE = 30
EP_PAGE_SIZE = 200
POSTER_RATIO = 0.71


CATEGORIES = [
    (
        "0",
        "全部",
    ),
    (
        "1",
        "电影",
    ),
    (
        "74",
        "AI漫剧",
    ),
    (
        "2",
        "连续剧",
    ),
    (
        "3",
        "综艺",
    ),
    (
        "4",
        "动漫",
    ),
    (
        "39",
        "短剧解说",
    ),
    (
        "73",
        "电影解说",
    ),
    (
        "64",
        "短剧",
    ),
    (
        "70",
        "电竞解说",
    ),
    (
        "71",
        "体育解说",
    ),
    (
        "72",
        "音乐",
    ),
]


SORT_OPTIONS = [
    (
        "综合",
        "d_id",
    ),
    (
        "最新",
        "d_addtime",
    ),
    (
        "高分",
        "d_score",
    ),
]


AREA_OPTIONS = [
    (
        "地区",
        "0",
    ),
    (
        "大陆",
        "大陆",
    ),
    (
        "香港",
        "香港",
    ),
    (
        "台湾",
        "台湾",
    ),
    (
        "欧美",
        "俄罗斯,加拿大,德国,意大利,法国,欧美,美国,英国,西班牙",
    ),
    (
        "日本",
        "日本",
    ),
    (
        "韩国",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        "韩国",
    ),
    (
        "泰国",
        "泰国",
    ),
    (
        "其他",
        "其他,印度,新加坡,马来西亚",
    ),
]


YEAR_OPTIONS = [
    (
        "年份",
        "0",
    ),
    (
        "2026",
        "2026",
    ),
    (
        "2025",
        "2025",
    ),
    (
        "2024",
        "2024",
    ),
    (
        "2023",
        "2023",
    ),
    (
        "2022",
        "2022",
    ),
    (
        "2021",
        "2021",
    ),
    (
        "2020",
        "2020",
    ),
    (
        "2019",
        "2019",
    ),
    (
        "2018",
        "2018",
    ),
    (
        "2017",
        "2017",
    ),
    (
        "2016",
        "2016",
    ),
    (
        "10-15年",
        "2015,2014,2013,2012,2011,2010",
    ),
    (
        "00年代",
        "2000,2001,2002,2003,2004,2005,2006,2007,2008,2009",
    ),
    (
        "90年代",
        "1990,1991,1992,1993,1994,1995,1996,1997,1998,1999",
    ),
    (
        "80年代",
        "1980,1981,1982,1983,1984,1985,1986,1987,1988,1989",
    ),
    (
        "更早",
        "2",
    ),
]


CLASS_OPTIONS = {
    "1": [
        (
            "全部",
            "0",
        ),
        (
            "惊悚",
            "1",
        ),
        (
            "悬疑",
            "2",
        ),
        (
            "科幻",
            "3",
        ),
        (
            "罪案",
            "4",
        ),
        (
            "灾难",
            "5",
        ),
        (
            "动画",
            "6",
        ),
        (
            "古装",
            "7",
        ),
        (
            "青春",
            "8",
        ),
        (
            "恐怖",
            "9",
        ),
        (
            "文艺",
            "10",
        ),
        (
            "生活",
            "11",
        ),
        (
            "历史",
            "12",
        ),
        (
            "励志",
            "13",
        ),
        (
            "预告片",
            "14",
        ),
        (
            "情色",
            "67",
        ),
        (
            "喜剧",
            "66",
        ),
        (
            "冒险",
            "68",
        ),
        (
            "纪录片",
            "69",
        ),
        (
            "音乐",
            "70",
        ),
        (
            "爱情",
            "71",
        ),
        (
            "传记",
            "72",
        ),
        (
            "西部",
            "73",
        ),
        (
            "犯罪",
            "77",
        ),
        (
            "剧情",
            "82",
        ),
        (
            "家庭",
            "83",
        ),
        (
            "动作",
            "84",
        ),
        (
            "奇幻",
            "86",
        ),
        (
            "战争",
            "87",
        ),
        (
            "同性",
            "88",
        ),
        (
            "预告片",
            "89",
        ),
        (
            "运动",
            "90",
        ),
        (
            "武侠",
            "93",
        ),
    ],
    "2": [
        (
            "全部",
            "0",
        ),
        (
            "爱情",
            "15",
        ),
        (
            "都市",
            "16",
        ),
        (
            "家庭",
            "17",
        ),
        (
            "生活",
            "18",
        ),
        (
            "偶像",
            "19",
        ),
        (
            "喜剧",
            "20",
        ),
        (
            "历史",
            "21",
        ),
        (
            "古装",
            "22",
        ),
        (
            "武侠",
            "23",
        ),
        (
            "刑侦",
            "24",
        ),
        (
            "战争",
            "25",
        ),
        (
            "神话",
            "26",
        ),
        (
            "军旅",
            "27",
        ),
        (
            "谍战",
            "28",
        ),
        (
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "商战",
            "29",
        ),
        (
            "校园",
            "30",
        ),
        (
            "惊悚",
            "76",
        ),
        (
            "穿越",
            "31",
        ),
        (
            "悬疑",
            "32",
        ),
        (
            "犯罪",
            "33",
        ),
        (
            "科幻",
            "34",
        ),
        (
            "预告片",
            "35",
        ),
        (
            "纪录片",
            "74",
        ),
        (
            "同性",
            "75",
        ),
        (
            "奇幻",
            "78",
        ),
        (
            "冒险",
            "79",
        ),
        (
            "动作",
            "80",
        ),
        (
            "剧情",
            "81",
        ),
        (
            "动画",
            "91",
        ),
        (
            "西部",
            "92",
        ),
        (
            "运动",
            "99",
        ),
        (
            "恐怖",
            "100",
        ),
        (
            "传记",
            "102",
        ),
        (
            "音乐",
            "105",
        ),
    ],
    "3": [
        (
            "全部",
            "0",
        ),
        (
            "脱口秀",
            "36",
        ),
        (
            "真人秀",
            "37",
        ),
        (
            "选秀",
            "38",
        ),
        (
            "情感",
            "39",
        ),
        (
            "访谈",
            "40",
        ),
        (
            "时尚",
            "41",
        ),
        (
            "晚会",
            "42",
        ),
        (
            "财经",
            "43",
        ),
        (
            "益智",
            "44",
        ),
        (
            "音乐",
            "45",
        ),
        (
            "游戏",
            "46",
        ),
        (
            "职场",
            "47",
        ),
        (
            "美食",
            "48",
        ),
        (
            "旅游",
            "49",
        ),
        (
            "韩国真人秀",
            "59",
        ),
    ],
    "4": [
        (
            "全部",
            "0",
        ),
        (
            "冒险",
            "50",
        ),
        (
            "热血",
            "51",
        ),
        (
            "搞笑",
            "52",
        ),
        (
            "爱情",
            "53",
        ),
        (
            "推理",
            "54",
        ),
        (
            "竞技",
            "55",
        ),
        (
            "益智",
            "56",
        ),
        (
            "童话",
            "57",
        ),
        (
            "经典",
            "58",
        ),
        (
            "奇幻",
            "60",
        ),
        (
            "校园",
            "61",
        ),
        (
            "励志",
            "62",
        ),
        (
            "剧情",
            "63",
        ),
        (
            "后宫",
            "64",
        ),
        (
            "青春",
            "65",
        ),
        (
            "动作",
            "94",
        ),
        (
            "喜剧",
            "95",
        ),
        (
            "科幻",
            "96",
        ),
        (
            "悬疑",
            "97",
        ),
        (
            "动画",
            "98",
        ),
    ],
}


def format_remarks(brand, meta):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(
        r"[\r\n\t]+",
        " ",
        clean_meta
    ).strip()
    if clean_meta:
        return "%s | %s" % (
            brand,
            clean_meta
        )
    return brand


def _filter_options(pairs):
    options = []
    for name, value in pairs:
        options.append(
            {
                "n": name,
                "v": value,
            }
        )
    return options


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteUrl = "https://gz360.tv/home"
        self.siteOrigin = "https://gz360.tv"
        self.apiBase = "https://haiwaiapi.1fc8ab0.com"
        self.tgGroup = "https://t.me/tvshare23"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self._ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
        self.options = {}

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif extend:
            try:
                self.options = json.loads(extend)
            except Exception:
                self.options = {}
        return None

    def isVideoFormat(self, url):
        if not url:
            return False
        low = url.lower()
        return any(
            key in low for key in (
                ".m3u8",
                ".mp4",
                ".flv",
                ".mkv",
                ".avi",
                ".ts",
                ".mpd",
                "index.png",
            )
        )

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}

    def _api(self, endpoint, payload):
        body = self.net.json(
            self.apiBase + endpoint,
            {
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                "method": "POST",
                "postType": "json",
                "data": payload,
                "headers": {
                    "Content-Type": "application/json",
                    "User-Agent": self._ua,
                },
                "timeout": TIMEOUT_MS,
            },
        )
        if not isinstance(body, dict):
            raise RuntimeError("接口返回异常")
        if body.get("code") != 200:
            raise RuntimeError(
                str(body.get("msg") or body.get("code") or "接口返回异常")
            )
        data = body.get("data")
        if not isinstance(data, dict):
            raise RuntimeError("接口返回异常")
        return data

    def _pic(self, url):
        raw = str(url or "").strip()
        if not raw:
            return ""
        return self.proxyUrl(
            {
                "type": "img",
                "url": raw,
            }
        )

    def _meta_text(self, value):
        text = str(value or "").strip()
        if text in ("0", ""):
            return ""
        return text

    def _type_name(self, type_id):
        wanted = str(type_id or "").strip()
        for type_id_value, type_name in CATEGORIES:
            if type_id_value == wanted:
                return type_name
        return ""

    def _card(self, item):
        vod_id = str(item.get("vod_id") or "").strip()
        vod_name = str(item.get("vod_name") or "").strip()
        meta = self._meta_text(item.get("new_continue"))
        if not meta:
            meta = self._meta_text(item.get("vod_continu"))
        if not meta:
            score = self._meta_text(item.get("vod_scroe"))
            if score:
                meta = "评分 " + score
        if not meta:
            meta = self._meta_text(item.get("vod_year"))
        return {
            "vod_id": vod_id,
            "vod_name": vod_name,
            "vod_pic": self._pic(item.get("vod_pic")),
            "vod_remarks": format_remarks(
                "蝴蝶影视",
                meta
            ),
            "style": {
                "type": "rect",
                "ratio": POSTER_RATIO,
            },
        }

    def _filters(self):
        filters = {}
        for type_id, type_name in CATEGORIES:
            rows = [
                {
                    "key": "sort",
                    "name": "排序",
                    "init": "d_id",
                    "value": _filter_options(SORT_OPTIONS),
                },
                {
                    "key": "area",
                    "name": "地区",
                    "init": "0",
                    "value": _filter_options(AREA_OPTIONS),
                },
                {
                    "key": "year",
                    "name": "年份",
                    "init": "0",
                    "value": _filter_options(YEAR_OPTIONS),
                },
            ]
            classes = CLASS_OPTIONS.get(type_id)
            if classes:
                rows.append(
                    {
                        "key": "class",
                        "name": "类型",
                        "init": "0",
                        "value": _filter_options(classes),
                    }
                )
            filters[type_id] = rows
        return filters

    def homeContent(self, filter):
        classes = []
        for type_id, type_name in CATEGORIES:
            classes.append(
                {
                    "type_id": type_id,
                    "type_name": type_name,
                }
            )
        result = {
            "class": classes,
        }
        if filter:
            result["filters"] = self._filters()
        return result

    def homeVideoContent(self):
        try:
            data = self._api(
                "/Pc/Index/CategoryList",
                {
                    "phone_type": 3,
                }
            )
        except Exception:
            return {"list": []}
        modules = data.get("list") or []
        items = []
        if modules and isinstance(modules[0], dict):
            items = modules[0].get("list") or []
        cards = []
        for item in items:
            if not isinstance(item, dict):
                continue
            vod_id = str(item.get("vod_id") or "").strip()
            vod_name = str(item.get("c_name") or "").strip()
            if not vod_id or not vod_name:
                continue
            meta = self._meta_text(item.get("vod_continu"))
            if not meta:
                score = self._meta_text(item.get("vod_douban_score"))
                if score:
                    meta = "评分 " + score
            cards.append(
                {
                    "vod_id": vod_id,
                    "vod_name": vod_name,
                    "vod_pic": self._pic(item.get("c_pic")),
                    "vod_remarks": format_remarks(
                        "蝴蝶影视",
                        meta
                    ),
                    "style": {
                        "type": "rect",
                        "ratio": POSTER_RATIO,
                    },
                }
            )
            if len(cards) >= 12:
                break
        return {"list": cards}

    def _tid_int(self, tid):
        try:
            return int(str(tid).strip())
        except Exception:
            return 0

    def _apply_filters(self, payload, extend):
        sort = str(extend.get("sort") or "").strip()
        if sort in ("d_id", "d_addtime", "d_score"):
            payload["sort"] = sort
        area = str(extend.get("area") or "").strip()
        if area and area != "0":
            payload["area"] = area
        year = str(extend.get("year") or "").strip()
        if year and year != "0":
            payload["year"] = year
        cls = str(extend.get("class") or "").strip()
        if cls and cls != "0":
            payload["class"] = cls

    def _page_result(self, data, page):
        items = data.get("list") or []
        total = data.get("total")
        if not isinstance(total, int):
            try:
                total = int(total)
            except Exception:
                total = 0
        cards = []
        for item in items:
            if not isinstance(item, dict):
                continue
            cards.append(self._card(item))
        if not cards:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
                "total": 0,
            }
        pagecount = (total + PAGE_SIZE - 1) // PAGE_SIZE
        if pagecount < 1:
            pagecount = 1
        return {
            "list": cards,
            "page": page,
            "pagecount": pagecount,
            "limit": PAGE_SIZE,
            "total": total,
        }

    def categoryContent(self, tid, pg, filter, extend):
        page = 1
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        payload = {
            "phone_type": 3,
            "tid": self._tid_int(tid),
            "page": page,
            "pageSize": PAGE_SIZE,
        }
        if isinstance(extend, dict):
            self._apply_filters(payload, extend)
        data = self._api(
            "/Pc/Search/GetConditionList",
            payload
        )
        return self._page_result(data, page)

    def searchContent(self, key, quick, pg="1"):
        page = 1
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        keyword = str(key or "").strip()
        if not keyword:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
                "total": 0,
            }
        payload = {
            "phone_type": 3,
            "tid": 0,
            "area": 0,
            "year": 0,
            "sort": "d_id",
            "keywords": keyword,
            "page": page,
            "pageSize": PAGE_SIZE,
        }
        data = self._api(
            "/Pc/Search/GetConditionList",
            payload
        )
        return self._page_result(data, page)

    def _episodes(self, vid, vod):
        episodes = []
        page = 1
        total = 0
        while True:
            data = self._api(
                "/Pc/Resource/GetOnePlayList",
                {
                    "phone_type": 3,
                    "vod_id": vid,
                    "page": page,
                    "pageSize": EP_PAGE_SIZE,
                }
            )
            if page == 1:
                try:
                    total = int(data.get("total_vod_vurl"))
                except Exception:
                    total = 0
            urls = data.get("urls") or []
            if not urls:
                break
            for entry in urls:
                if not isinstance(entry, dict):
                    continue
                name = str(entry.get("name") or "").strip()
                vurl_id = str(entry.get("vurl_id") or "").strip()
                sort = entry.get("sort")
                try:
                    sort_int = int(sort)
                except Exception:
                    continue
                if not name or not vurl_id or sort_int < 0:
                    continue
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                clean_name = re.sub(
                    r"[$#]",
                    "",
                    name
                ).strip()
                if not clean_name:
                    continue
                value = "%s:%s:%s" % (
                    vid,
                    vurl_id,
                    sort_int
                )
                episodes.append(
                    "%s$%s" % (
                        clean_name,
                        value
                    )
                )
            if len(urls) < EP_PAGE_SIZE:
                break
            if total and len(episodes) >= total:
                break
            page += 1
            if page > 10:
                break
        if not episodes:
            play_url = str(vod.get("play_url") or "").strip()
            if play_url.startswith("http"):
                episodes.append(
                    "正片$%s" % play_url
                )
        return episodes

    def _detail(self, video_id):
        raw_id = str(video_id or "").strip()
        if not raw_id:
            raise RuntimeError("未找到该影片")
        data = self._api(
            "/Pc/Resource/GetVodInfo",
            {
                "phone_type": 3,
                "vod_id": raw_id,
            }
        )
        vod = data.get("vodInfo") or {}
        if not isinstance(vod, dict):
            raise RuntimeError("未找到该影片")
        vid = str(vod.get("vod_id") or "").strip()
        if not vid:
            raise RuntimeError("未找到该影片")
        vod_name = str(vod.get("vod_name") or "").strip()
        pic = self._pic(vod.get("pic"))
        episodes = self._episodes(vid, vod)
        if not episodes:
            raise RuntimeError("未找到可播放剧集")
        recs = data.get("recommendVod") or []
        rec_episodes = []
        rec_titles = []
        for rec in recs:
            if not isinstance(rec, dict):
                continue
            rec_id = str(rec.get("vod_id") or "").strip()
            rec_name = str(rec.get("vod_name") or "").strip()
            if not rec_id or not rec_name:
                continue
            if rec_id == vid:
                continue
            clean_name = re.sub(
                r"[$#]",
                "",
                rec_name
            ).strip()
            if not clean_name:
                continue
            rec_episodes.append(
                "REC@@@%s@@@%s" % (
                    rec_id,
                    urllib.parse.quote(clean_name),
                )
            )
            rec_titles.append(clean_name)
            if len(rec_episodes) >= 6:
                break
        play_from_items = []
        play_url_items = []
        play_from_items.append("蝴蝶专线")
        play_url_items.append("#".join(episodes))
        if rec_episodes:
            play_from_items.append("猜你喜欢")
            play_url_items.append("#".join(rec_episodes))
        actor_raw = str(vod.get("vod_actor") or "").strip()
        names = []
        for name in actor_raw.split(","):
            clean = name.strip()
            if clean:
                names.append(clean)
        if names:
            actor = "，".join(names) + "，🦋 TG群: @tvshare23"
        else:
            actor = self.brandActor
        meta = self._meta_text(vod.get("vod_continu"))
        if not meta:
            total_text = self._meta_text(vod.get("vod_total"))
            if total_text:
                meta = "全" + total_text + "集"
        if not meta:
            score = self._meta_text(vod.get("vod_scroe"))
            if score:
                meta = "评分 " + score
        brand_lines = [
            "🦋 蝴蝶影视官方交流群：@tvshare23",
            "当前主站：" + self.siteUrl,
            "━" * 28,
            "━" * 7,
        ]
        intro = str(vod.get("vod_use_content") or "").strip()
        if intro:
            body = intro
        else:
            lines = []
            lines.append("标题：" + vod_name)
            lines.append("分类：" + self._type_name(vod.get("t_id")))
            lines.append("片源：" + self.siteUrl)
            lines.append("编号：" + vid)
            if rec_titles:
                lines.append("相关推荐：")
                for index, title in enumerate(rec_titles):
                    lines.append(
                        "%s. %s" % (
                            index + 1,
                            title
                        )
                    )
            body = "\n".join(lines)
        full = "\n".join(brand_lines) + "\n" + body
        vod_content = full
        for old, new in (
            (
                "&",
                "&amp;",
            ),
            (
                "<",
                "&lt;",
            ),
            (
                ">",
                "&gt;",
            ),
        ):
            vod_content = vod_content.replace(old, new)
        return {
            "list": [
                {
                    "vod_id": vid,
                    "vod_name": vod_name,
                    "vod_pic": pic,
                    "vod_bg": pic,
                    "vod_background": pic,
                    "vod_banner": pic,
                    "vod_actor": actor,
                    "vod_director": self.brandDirector,
                    "vod_remarks": format_remarks(
                        "蝴蝶影视",
                        meta
                    ),
                    "vod_content": vod_content,
                    "vod_play_from": "$$$".join(play_from_items),
                    "vod_play_url": "$$$".join(play_url_items),
                },
            ],
        }

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        responses = []
        for video_id in ids:
            try:
                response = self._detail(video_id)
            except Exception as e:
                return {
                    "list": [],
                    "msg": str(e) or "未找到该影片",
                }
            if not response.get("list"):
                return {
                    "list": [],
                    "msg": response.get("msg") or "未找到该影片",
                }
            responses.append(response)
        merged = []
        for response in responses:
            for item in response["list"]:
                merged.append(item)
        result = dict(responses[0])
        result["list"] = merged
        return result

    def playerContent(self, flag, id, vipFlags=None):
        if not isinstance(vipFlags, list):
            vipFlags = []
        raw = str(id or "").strip()
        if raw.startswith("REC@@@"):
            parts = raw.split("@@@")
            if len(parts) < 2 or not parts[1]:
                return {
                    "parse": 0,
                    "msg": "播放地址无效",
                }
            rec_id = parts[1]
            try:
                data = self._api(
                    "/Pc/Resource/GetVodInfo",
                    {
                        "phone_type": 3,
                        "vod_id": rec_id,
                    }
                )
            except Exception as e:
                return {
                    "parse": 0,
                    "msg": str(e) or "播放解析失败",
                }
            vod = data.get("vodInfo") or {}
            play_url = str(vod.get("play_url") or "").strip()
            if not play_url.startswith("http"):
                return {
                    "parse": 0,
                    "msg": "播放解析失败：未能取得直链",
                }
            return {
                "parse": 0,
                "url": play_url,
                "header": {
                    "User-Agent": self._ua,
                },
            }
        if raw.startswith("http"):
            low = raw.lower()
            if ".m3u8" in low or ".mp4" in low:
                return {
                    "parse": 0,
                    "url": raw,
                    "header": {
                        "User-Agent": self._ua,
                    },
                }
            return {
                "parse": 0,
                "msg": "播放地址无效",
            }
        parts = raw.split(":")
        if len(parts) != 3:
            return {
                "parse": 0,
                "msg": "播放地址无效",
            }
        vid = parts[0]
        vurl_id = parts[1]
        try:
            sort_int = int(parts[2])
        except Exception:
            return {
                "parse": 0,
                "msg": "播放地址无效",
            }
        if sort_int < 0:
            return {
                "parse": 0,
                "msg": "播放地址无效",
            }
        page = (max(sort_int, 1) - 1) // EP_PAGE_SIZE + 1
        try:
            data = self._api(
                "/Pc/Resource/GetOnePlayList",
                {
                    "phone_type": 3,
                    "vod_id": vid,
                    "page": page,
                    "pageSize": EP_PAGE_SIZE,
                }
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            )
        except Exception as e:
            return {
                "parse": 0,
                "msg": str(e) or "播放解析失败",
            }
        urls = data.get("urls") or []
        for entry in urls:
            if not isinstance(entry, dict):
                continue
            if str(entry.get("vurl_id") or "") != vurl_id:
                continue
            play_url = str(entry.get("url") or "").strip()
            if not play_url.startswith("http"):
                continue
            return {
                "parse": 0,
                "url": play_url,
                "header": {
                    "User-Agent": self._ua,
                },
            }
        return {
            "parse": 0,
            "msg": "播放解析失败：未能取得直链",
        }

    def liveContent(self, url=""):
        return ""

    def action(self, action):
        return {"msg": "ok"}

    def proxy(self, params):
        if not isinstance(params, dict):
            return [
                400,
                "text/plain",
                b"",
            ]
        target = str(params.get("url") or "").strip()
        if not target.startswith("http"):
            return [
                400,
                "text/plain",
                b"",
            ]
        try:
            resp = self.net.req(
                target,
                {
                    "headers": {
                        "User-Agent": self._ua,
                        "Referer": self.siteOrigin + "/",
                    },
                    "timeout": TIMEOUT_MS,
                    "buffer": 3,
                },
            )
        except Exception:
            return [
                502,
                "text/plain",
                b"",
            ]
        if resp.get("error"):
            return [
                502,
                "text/plain",
                b"",
            ]
        code = resp.get("code", 0)
        if not 200 <= code < 300:
            return [
                code,
                "text/plain",
                b"",
            ]
        body = resp.get("content", b"")
        if isinstance(body, str):
            body = body.encode("utf-8")
        if len(body) > 20 * 1024 * 1024:
            return [
                413,
                "text/plain",
                b"",
            ]
        mime = self._image_mime(body)
        if not mime:
            return [
                502,
                "text/plain",
                b"",
            ]
        return [
            200,
            mime,
            body,
        ]

    def _image_mime(self, body):
        if body[:3] == b"\xff\xd8\xff":
            return "image/jpeg"
        if body[:8] == b"\x89PNG\r\n\x1a\n":
            return "image/png"
        if body[:6] in (b"GIF87a", b"GIF89a"):
            return "image/gif"
        if len(body) > 12 and body[:4] == b"RIFF":
            if body[8:12] == b"WEBP":
                return "image/webp"
        return ""

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
