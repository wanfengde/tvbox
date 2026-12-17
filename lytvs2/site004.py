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
