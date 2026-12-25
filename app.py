from campus_session import query_browser
from card_transport import read_card_page
from library_seats import library_report, sample_report
from fastapi import FastAPI, Request, Form, Query
from fastapi.concurrency import run_in_threadpool
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
from playwright.async_api import Error as PlaywrightError, TimeoutError as PlaywrightTimeout
import asyncio
import base64
import json
import re
import requests
from typing import Dict, List
from datetime import date, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

app = FastAPI(title="THU-Days · 清华食堂与图书馆统计", description="食堂消费与图书馆预约统计")

BASE_DIR = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
CAMPUS_CARD_ORIGIN = "https://card.tsinghua.edu.cn"
CAMPUS_LOGIN_ORIGIN = "https://id.tsinghua.edu.cn"
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}

def decrypt_aes_ecb(encrypted_data: str) -> str:
    """AES ECB模式解密"""
    key = encrypted_data[:16].encode('utf-8')
    encrypted_data = encrypted_data[16:]
    encrypted_data_bytes = base64.b64decode(encrypted_data)

    cipher = AES.new(key, AES.MODE_ECB)
    decrypted_data = unpad(cipher.decrypt(encrypted_data_bytes), AES.block_size)

    return decrypted_data.decode('utf-8')

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """主页"""
    return templates.TemplateResponse("index.html", {"request": request, "library": request.query_params.get("module") == "library"})

@app.get("/report", response_class=HTMLResponse)
async def report_page(request: Request):
    return templates.TemplateResponse("report.html", {"request": request, "example": None})


@app.get("/report/example", response_class=HTMLResponse)
async def example_page(request: Request):
    path = Path(__file__).with_name("sample_dining.json")
    records = json.loads(path.read_text(encoding="utf-8"))
    dates = sorted(str(row["txdate"])[:10] for row in records)
    example = dining_report(records, dates[0], dates[-1])
    return templates.TemplateResponse("report.html", {"request": request, "example": example})


@app.get("/library", response_class=HTMLResponse)
@app.get("/library/example", response_class=HTMLResponse)
async def library_page(request: Request):
    example = sample_report() if request.url.path.endswith("/example") else None
    return templates.TemplateResponse("library.html", {"request": request, "example": example})


@app.get("/.well-known/appspecific/com.chrome.devtools.json")
async def chrome_devtools():
    """处理Chrome开发者工具请求"""
    return {"status": "ok", "message": "Chrome devtools endpoint"}

@app.post("/api/analyze")
@app.post("/api/library")
async def analyze_consumption(
    request: Request,
    idserial: str = Form(default=""),
    servicehall: str = Form(default=""),
    start_date: str = Form(default="2025-01-01"),
    session_key: str = Form(default=""),
    reauthenticate: bool = Form(default=False),
    end_date: str = Form(default="2025-12-31")
) -> Dict:
    library = request.url.path == "/api/library"
    if servicehall and not library:
        if not idserial.strip():
            return {"success": False, "error": "服务代码查询需要学号"}
        return await analyze_with_service_code(idserial, servicehall, start_date, end_date)

    origin = request.headers.get("origin")
    if (
        request.client is None
        or request.client.host not in LOOPBACK_HOSTS
        or request.url.hostname not in LOOPBACK_HOSTS
        or origin != f"{request.url.scheme}://{request.url.netloc}"
    ):
        return {"success": False, "error": "请从本机首页发起登录查询"}

    return await query_report(library, start_date, end_date, session_key, reauthenticate)


async def query_report(library, start_date, end_date, session_key, reauthenticate=False, *, desktop=None):
    try:
        if date.fromisoformat(start_date) > date.fromisoformat(end_date):
            return {"success": False, "error": "请检查查询日期"}
        if desktop is not None:
            return await collect_report(desktop.page, desktop, library, start_date, end_date, True)

        host = "seat.lib.tsinghua.edu.cn" if library else "card.tsinghua.edu.cn"
        async with query_browser(session_key, host, reauthenticate) as (context, session):
            page = await context.new_page()
            return await collect_report(page, session, library, start_date, end_date, bool(session_key))
    except CardQueryRejected as exc:
        return {"success": False, "error": str(exc)}
    except CardAccountUnavailable:
        return {"success": False, "error": "校园卡未显示当前账户信息，请重新打开查询。"}
    except PlaywrightTimeout:
        return {"success": False, "error": "学校页面加载或登录超时，请重试"}
    except PlaywrightError:
        return {"success": False, "error": "Chrome 无法启动、窗口已关闭，或学校网站连接失败"}
    except (ValueError, KeyError, TypeError):
        return {"success": False, "error": "未能读取完整记录，请检查查询日期后重试"}


async def collect_report(page, session, library, start_date, end_date, reuse_login):
    async def on_login(page):
        if await prepare_campus_login(page, reuse_login=reuse_login):
            session.signed_in_again()

    if library:
        report = await library_report(page, start_date, end_date, on_login)
        result = {"success": True, "report": report}
    else:
        records = await fetch_using_browser(page, start_date, end_date, on_login)
        result = analyze_records(records, start_date, end_date)
    return {**result, "report_scope": session.report_scope}


@app.get("/api/analyze")
async def analyze_consumption_get(
    idserial: str,
    servicehall: str,
    start_date: str = Query("2024-01-01", alias="startDate"),
    end_date: str = Query("2024-12-31", alias="endDate")
) -> Dict:
    return await analyze_with_service_code(idserial, servicehall, start_date, end_date)


class CardQueryRejected(ValueError):
    pass


async def fetch_all_records(fetch_page, idserial, start_date, end_date):
    all_records = []
    page_number = 0
    page_size = 5000

    while True:
        query = urlencode({
            "pageNumber": page_number,
            "pageSize": page_size,
            "starttime": start_date,
            "endtime": end_date,
            "idserial": idserial,
            "tradetype": -1,
        })
        url = f"{CAMPUS_CARD_ORIGIN}/business/querySelfTradeList?{query}"
        payload = await fetch_page(url)
        if isinstance(payload, dict) and payload.get("success") is False:
            message = payload.get("message")
            # Never echo a free-form portal response, which could contain account details.
            detail = f"（{message}）" if isinstance(message, str) and re.fullmatch(r"CORE[0-9]{5}", message) else ""
            raise CardQueryRejected(f"校园卡系统返回查询失败{detail}，未返回账单。")
        if not isinstance(payload, dict) or not isinstance(payload.get("data"), str) or not payload["data"]:
            raise CardQueryRejected("校园卡系统没有返回可读取的流水数据。")
        result = json.loads(decrypt_aes_ecb(payload["data"]))["resultData"]
        records = result["rows"]
        if not isinstance(records, list):
            raise ValueError("Invalid campus card records")
        all_records.extend(records)
        total = result.get("total")
        if type(total) is int or (isinstance(total, str) and total.isdecimal()):
            expected = int(total)
            if len(all_records) == expected:
                return all_records
            if len(records) < page_size or len(all_records) > expected:
                raise CardQueryRejected("校园卡返回的流水条数与总数不一致，请重试。")
        if len(records) < page_size:
            return all_records
        page_number += 1


async def analyze_with_service_code(idserial, servicehall, start_date, end_date):
    def fetch_page(url):
        response = requests.post(url, cookies={"servicehall": servicehall}, timeout=30)
        response.raise_for_status()
        return response.json()

    async def fetch_page_in_thread(url):
        return await run_in_threadpool(fetch_page, url)

    try:
        records = await fetch_all_records(fetch_page_in_thread, idserial, start_date, end_date)
    except (requests.RequestException, ValueError, KeyError, TypeError):
        return {"success": False, "error": "查询校园卡流水失败，请检查学号和服务代码"}

    return analyze_records(records, start_date, end_date)


def is_campus_card_account_page(url):
    address = urlsplit(url)
    return (
        f"{address.scheme}://{address.netloc}" == CAMPUS_CARD_ORIGIN
        and address.path.rstrip("/") in {"/userindex", "/userselftrade"}
    )


async def prepare_campus_login(page, *, reuse_login):
    # Only toggle the university SSO option. Credentials are entered by the user.
    return await page.evaluate(
        """({ origin, reuse }) => {
            if (location.origin !== origin) return false;
            const options = document.querySelectorAll('input[type="checkbox"][name="singleLogin"]');
            if (reuse) {
                for (const option of options) {
                    if (!option.disabled && !option.checked) option.click();
                }
            }
            return !!document.querySelector('form input[name="i_user"], form input[name="username"]');
        }""",
        {"origin": CAMPUS_LOGIN_ORIGIN, "reuse": reuse_login},
    )


class CardAccountUnavailable(ValueError):
    pass


def own_trade_account(request):
    """Identify the account used by the campus card page's own trade-list query."""
    url = urlsplit(request.url)
    if (url.scheme, url.netloc, url.path) != ("https", "card.tsinghua.edu.cn", "/business/querySelfTradeList"):
        return None
    account = parse_qs(url.query).get("idserial", [""])[0]
    if not account and request.post_data:
        try:
            fields = request.post_data_json
        except (ValueError, PlaywrightError):
            fields = {}
        if isinstance(fields, dict):
            account = fields.get("idserial")
    return str(account).strip() if account else None


async def fetch_using_browser(page, start_date, end_date, on_login):
    account = asyncio.get_running_loop().create_future()

    def observe(request):
        if not account.done():
            value = own_trade_account(request)
            if value:
                account.set_result(value)

    page.on("request", observe)
    trade_url = f"{CAMPUS_CARD_ORIGIN}/userselftrade"
    try:
        await page.goto(trade_url, wait_until="domcontentloaded")
        if page.url.startswith(CAMPUS_LOGIN_ORIGIN + "/"):
            try:
                await on_login(page)
            except PlaywrightError:
                if page.is_closed():
                    raise
        await page.wait_for_url(is_campus_card_account_page, timeout=180_000, wait_until="domcontentloaded")
        if urlsplit(page.url).path.rstrip("/") != "/userselftrade":
            await page.goto(trade_url, wait_until="domcontentloaded")
        if not account.done():
            search = page.get_by_role("button", name="查询", exact=True)
            if await search.count() and await search.first.is_visible():
                await search.first.click()
        try:
            idserial = await asyncio.wait_for(account, timeout=5)
        except asyncio.TimeoutError:
            # Some portal versions disclose the student number only on the profile.
            await page.goto(f"{CAMPUS_CARD_ORIGIN}/userInfo", wait_until="domcontentloaded")
            try:
                value = await page.wait_for_function(
                    r"""origin => {
                        if (location.origin !== origin) return false;
                        const field = document.querySelector('[name="idserial"], #idserial');
                        const id = (field?.value || field?.textContent || '').trim();
                        if (/^[a-z0-9-]+$/i.test(id)) return id;
                        return document.body.innerText.match(
                            /(?:学工号|学号|工号)[\s：:]*([A-Za-z0-9-]{5,})(?=\s|$)/
                        )?.[1] || false;
                    }""", arg=CAMPUS_CARD_ORIGIN, timeout=8000)
                idserial = await value.json_value()
            except PlaywrightTimeout as error:
                raise CardAccountUnavailable() from error
    finally:
        page.remove_listener("request", observe)
        account.cancel()

    async def fetch_page(url):
        # A separate API client can get CORE70235 even when the browser is signed in.
        response = await read_card_page(page, url)
        kind = response["kind"]
        if kind == "navigation":
            raise CardQueryRejected("已离开校园卡页面，请重新登录查询。")
        if kind == "timeout":
            raise CardQueryRejected("校园卡查询超时，请稍后重试。")
        if kind != "json":
            raise CardQueryRejected("校园卡页面未返回有效数据，请检查登录状态和网络。")
        return response["payload"]

    return await fetch_all_records(fetch_page, idserial, start_date, end_date)


def analyze_monthly_stall_trends(records):
    """
    分析月度档口消费趋势
    """
    monthly_stall_data = {}
    monthly_stall_totals = {}

    for record in records:
        try:
            # 提取时间和商户信息
            txdate = record.get("txdate", "")
            mername = record.get("mername", "")
            txamt = record.get("txamt", 0) / 100  # 转换为元

            # 跳过未知档口和位置商户
            if not mername or mername.strip() in ["未知档口", "未知商户", "", "位置商户"]:
                continue

            if txdate:
                # 解析月份
                try:
                    # 处理时间格式
                    date_str = str(txdate)

                    # 提取年月信息
                    if " " in date_str:
                        date_part = date_str.split(" ")[0]
                    else:
                        date_part = date_str

                    # 标准化月份格式 - 统一使用YYYY-MM格式
                    if len(date_part) == 8:  # YYYYMMDD
                        month_key = f"{date_part[:4]}-{date_part[4:6]}"
                    elif len(date_part) == 10 and date_part.count("-") == 2:  # YYYY-MM-DD
                        month_key = date_part[:7]
                    else:
                        # 尝试其他格式
                        try:
                            dt = datetime.strptime(date_part[:10], "%Y%m%d" if len(date_part) >= 8 else "%Y-%m-%d")
                            month_key = dt.strftime("%Y-%m")
                        except:
                            continue

                    # 累积月度档口数据
                    if month_key not in monthly_stall_data:
                        monthly_stall_data[month_key] = {}
                        monthly_stall_totals[month_key] = 0.0

                    if mername not in monthly_stall_data[month_key]:
                        monthly_stall_data[month_key][mername] = 0.0

                    monthly_stall_data[month_key][mername] += round(txamt, 2)
                    monthly_stall_totals[month_key] = round(monthly_stall_totals[month_key] + txamt, 2)

                except Exception as e:
                    print(f"解析时间失败: {txdate}, 错误: {e}")
                    continue

        except Exception as e:
            print(f"处理记录失败: {e}")
            continue

    # 格式化月度趋势数据
    monthly_trends = {}
    all_stalls = set()

    # 收集所有档口
    for month_data in monthly_stall_data.values():
        all_stalls.update(month_data.keys())

    # 计算每个档口的总消费金额，用于筛选TOP3
    stall_totals = {}
    for stall in all_stalls:
        total = sum(monthly_stall_data[month_key].get(stall, 0) for month_key in monthly_stall_data.keys())
        stall_totals[stall] = total

    # 获取TOP3档口
    top3_stalls = sorted(stall_totals.items(), key=lambda x: x[1], reverse=True)[:3]
    top3_stall_names = {stall for stall, _ in top3_stalls}

    # 为每个月准备数据
    for month_key in sorted(monthly_stall_data.keys()):
        stall_data = monthly_stall_data[month_key]

        # 只包含TOP3档口的数据，但显示所有月份的实际金额
        top3_month_data = []
        for stall_name in top3_stall_names:
            amount = stall_data.get(stall_name, 0)
            top3_month_data.append({"stall": stall_name, "amount": round(amount, 2)})

        monthly_trends[month_key] = {
            "total": round(monthly_stall_totals[month_key], 2),
            "top3": top3_month_data,
            "all_stalls": {stall: round(amount, 2) for stall, amount in stall_data.items()}
        }

    return monthly_trends

def dining_report(records, start_date, end_date):
    """Group positive card purchases by the restaurant and stall in the merchant name."""
    vendors = {}
    time_slots = {}
    monthly = {}
    for row in records:
        merchant = (row.get("mername") or "").strip()
        if row.get("txname") not in (None, "", "持卡人消费") or not merchant:
            continue
        if merchant in {"未知档口", "未知商户", "位置商户"}:
            continue
        hall, _, stall = merchant.partition("_")
        cents = row.get("txamt")
        if not isinstance(cents, (int, float)) or cents <= 0 or not float(cents).is_integer():
            continue
        if stall.strip() == "淋浴" or merchant == "淋浴":
            continue
        hall = hall.strip() or "未标明食堂"
        stall = stall.strip() or "未细分档口"
        item = vendors.setdefault(hall, {}).setdefault(stall, {"name": stall, "amount": 0, "count": 0})
        item["amount"] += int(cents)
        item["count"] += 1
        stamp = str(row.get("txdate") or "").strip()
        compact = stamp.replace("-", "")
        if len(compact) < 8 or not compact[:8].isdigit():
            continue
        try:
            day = date(int(compact[:4]), int(compact[4:6]), int(compact[6:8]))
        except ValueError:
            continue
        month = day.isoformat()[:7]
        monthly[month] = monthly.get(month, 0) + int(cents)
        clock = compact[8:].lstrip(" T")
        hour = clock[:2]
        key = day.isoformat()
        if len(hour) == 2 and hour.isdigit() and int(hour) < 24:
            key += "T" + hour
        # A date without an hour contributes to day/month totals only.
        slot = time_slots.setdefault(hall, {}).setdefault(key, [0, 0])
        slot[0] += 1
        slot[1] += int(cents)

    groups = []
    for name, entries in vendors.items():
        stalls = sorted(entries.values(), key=lambda entry: (-entry["amount"], entry["name"]))
        groups.append({"name": name, "stalls": stalls, "time_slots": time_slots.get(name, {}),
                       "amount": sum(x["amount"] for x in stalls),
                       "count": sum(x["count"] for x in stalls)})
    groups.sort(key=lambda group: (-group["amount"], group["name"]))
    return {"start": start_date, "end": end_date, "groups": groups, "monthly": dict(sorted(monthly.items())),
            "total": sum(g["amount"] for g in groups), "count": sum(g["count"] for g in groups)}


def analyze_records(records, start_date, end_date) -> Dict:
    """分析消费数据"""
    try:
        if not records:
            return {"success": False, "error": "没有获取到任何消费记录"}

        # 分析总体消费数据
        all_data = {}
        for record in records:
            try:
                merchant = record.get("mername", "")
                amount = record.get("txamt", 0)

                # 跳过未知档口和位置商户
                if not merchant or merchant.strip() in ["未知档口", "未知商户", "", "位置商户"]:
                    continue

                if merchant in all_data:
                    all_data[merchant] += amount
                else:
                    all_data[merchant] = amount
            except Exception:
                continue

        # 转换为元并排序
        all_data = {k: round(v / 100, 2) for k, v in all_data.items()}
        sorted_data = dict(sorted(all_data.items(), key=lambda x: x[1], reverse=True))

        # 计算统计信息
        total_amount = sum(all_data.values())
        avg_amount = total_amount / len(all_data) if all_data else 0

        # 准备总体消费数据
        result = []
        for merchant, amount in sorted_data.items():
            result.append({
                "merchant": merchant,
                "amount": amount,
                "percentage": round((amount / total_amount) * 100, 2) if total_amount > 0 else 0
            })

        # 分析月度档口数据
        monthly_trends = analyze_monthly_stall_trends(records)

        return {
            "success": True,
            "data": result,
            "total": total_amount,
            "count": len(result),
            "average": round(avg_amount, 2),
            "start_date": start_date,
            "end_date": end_date,
            "report": dining_report(records, start_date, end_date),
            "monthly_trends": monthly_trends
        }

    except Exception as e:
        return {"success": False, "error": str(e)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
