"""Read the signed-in user's data from the campus-card page itself."""
from urllib.parse import parse_qs, urlsplit

async def read_card_page(page, url):
    target = urlsplit(url)
    if (target.scheme, target.netloc, target.path) != (
        "https", "card.tsinghua.edu.cn", "/business/querySelfTradeList"
    ):
        raise ValueError("Unexpected campus card endpoint")
    query = parse_qs(target.query, strict_parsing=True)
    number = int(query["pageNumber"][0])
    body = {
        "currPage": number + 1, "pageNumber": number, "pageSize": int(query["pageSize"][0]),
        "starttime": query["starttime"][0], "endtime": query["endtime"][0],
        "idserial": query["idserial"][0], "tradetype": query["tradetype"][0],
        "total": 0, "totalPage": 1,
    }
    return await page.evaluate("""async body => {
        if (location.origin !== 'https://card.tsinghua.edu.cn' ||
            !['/userselftrade','/userInfo'].includes(location.pathname.replace(/\\/$/, ''))) {
            return {status: 0, kind: 'navigation'};
        }
        try {
            const response = await fetch('https://card.tsinghua.edu.cn/business/querySelfTradeList', {
                method: 'POST', mode: 'same-origin', credentials: 'same-origin', redirect: 'error',
                headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body),
                signal: AbortSignal.timeout(30000)
            });
            if (!response.ok) return {status:response.status, kind:'http'};
            try {
                return {status:response.status, kind:'json', payload:await response.json()};
            } catch {
                return {status:response.status, kind:'unexpected'};
            }
        } catch (e) {
            return {status:0, kind:e.name==='TimeoutError' ? 'timeout' : 'network'};
        }
    }""", body)
