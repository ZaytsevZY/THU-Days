"""Read the authenticated seat reservation history and its displayed column names."""
import re
from datetime import datetime
from urllib.parse import urljoin, urlsplit

from playwright.async_api import Error as PlaywrightError

ORIGIN = "https://seat.lib.tsinghua.edu.cn"
BOOKINGS = ORIGIN + "/user/index/book"
COLUMNS = ("预约号", "预约空间", "开始时间", "结束时间", "当前状态")


def parse_place(value):
    location, colon, seat = re.sub(r"\s+", " ", value.strip()).replace("：", ":").rpartition(":")
    if not colon:
        location, seat = seat, "未标注座位"
    hall, _, room = location.partition("-")
    return hall.strip() or "未标注场馆", room.strip().replace("-", " · ") or "未标注区域", seat.strip() or "未标注座位"


def reservation_rows(headers, rows, start_date, end_date, seen):
    indexes = [headers.index(name) for name in COLUMNS]
    result = []
    for cells in rows:
        if not cells or (len(cells) == 1 and re.search(r"暂无|没有|无记录|无数据", cells[0])):
            continue
        if len(cells) <= max(indexes):
            raise ValueError("Unexpected reservation table")
        number, place, start, end, status = (cells[i].strip() for i in indexes)
        if status != "已使用":
            continue
        begin, finish = datetime.fromisoformat(start), datetime.fromisoformat(end)
        day = begin.date().isoformat()
        key = number or (place, start, end)
        if not start_date <= day <= end_date or key in seen:
            continue
        if finish < begin:
            raise ValueError("Invalid reservation interval")
        seen.add(key)
        hall, room, seat = parse_place(place)
        result.append([day, begin.strftime("%H:%M:%S"), seat, finish.strftime("%H:%M:%S"),
                       hall, room, finish.date().isoformat()])
    return result


async def library_report(context, student, start_date, end_date, prefill):
    page = await context.new_page()
    await page.goto(BOOKINGS, wait_until="domcontentloaded")
    if urlsplit(page.url).path.rstrip("/") != "/user/index/book":
        if page.url.startswith(ORIGIN + "/"):
            await page.get_by_role("link", name="登录", exact=True).first.click()
        try:
            await prefill(page, student)
        except PlaywrightError:
            # An existing SSO session may finish its redirect while the form is being inspected.
            if page.is_closed():
                raise
        await page.wait_for_url(lambda url: url.startswith(ORIGIN + "/") and "/cas/" not in url,
                                timeout=180_000, wait_until="domcontentloaded")
        if urlsplit(page.url).path.rstrip("/") != "/user/index/book":
            await page.get_by_role("link", name="我的中心", exact=True).first.wait_for()
            await page.goto(BOOKINGS, wait_until="domcontentloaded")

    seen, visited, result = set(), set(), []
    while True:
        if not page.url.startswith(ORIGIN + "/user/") or page.url in visited:
            raise ValueError("Unable to read all pages")
        visited.add(page.url)
        table = page.locator("table").filter(has_text="预约空间").first
        await table.wait_for()
        values = await table.evaluate("(table) => Array.from(table.rows, row => Array.from(row.cells, c => c.innerText.trim()))")
        result.extend(reservation_rows(values[0], values[1:], start_date, end_date, seen))
        next_link = page.locator('a[rel=next]:visible').or_(
            page.get_by_role("link", name=re.compile(r"^(下一页|下页|[>›»]+)$"))
        ).first
        # Some pagers offer only numbered links. Prefer the immediate successor
        # to a double arrow, which can be a shortcut to the last page.
        pager = page.locator(".pagination, .pages, .pager").filter(
            has=page.locator(".active, .current, [aria-current=page]")
        ).first
        if await pager.count():
            current = await pager.locator(".active, .current, [aria-current=page]").first.inner_text()
            if current.strip().isdigit():
                successor = pager.get_by_role("link", name=str(int(current.strip()) + 1), exact=True)
                if await successor.count():
                    next_link = successor.first
        if not await next_link.count() or not await next_link.is_enabled():
            break
        href = await next_link.get_attribute("href")
        if not href or href == "#" or await next_link.evaluate("a => !!a.closest('.disabled,[aria-disabled=true]')"):
            break
        next_url = urljoin(page.url, href)
        if not next_url.startswith(ORIGIN + "/user/"):
            raise ValueError("Unrecognized reservation pagination")
        await page.goto(next_url, wait_until="domcontentloaded")
    return {"start": start_date, "end": end_date, "rows": sorted(result)}


def sample_report():
    halls = ["西馆 · 逸夫馆", "北馆 · 李文正馆", "文科图书馆"]
    dates = "01-08 01-17 03-03 03-25 04-14 05-11 05-19 05-19 06-09 06-09 06-09 06-18 07-02 09-08 09-27 10-12 10-23 11-05 11-13 11-26 12-04 12-16 12-22".split()
    slots = [("09:15:00", "12:20:00"), ("13:30:00", "18:10:00"), ("15:05:00", "21:59:59")]
    places = [(0, "二层 · 阅览区", "W2-022"), (0, "二层 · 阅览区", "W2-038"),
              (0, "三层 · 阅览区", "W3-027"), (1, "三层 · 阅览区", "N3-018"), (2, "二层 · 阅览区", "H2-006")]
    rows = []
    for i, day in enumerate(dates):
        place = 4 if i == 21 else 3 if i in (8, 17) else (0, 0, 1, 2)[i % 4]
        hall, room, seat = places[place]
        start, end = slots[i % 3]
        day = "2026-" + day
        rows.append([day, start, seat, end, halls[hall], room, day])
    return {"start": "2026-01-01", "end": "2026-12-31", "rows": rows}
