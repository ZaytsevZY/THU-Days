# THU-Days · 清华日常

一张小票看常去的食堂，一本年历看常坐的图书馆。THU-Days 在本机运行，用同一个首页查询清华校园卡餐饮消费和图书馆座位预约。首页默认打开食堂，点标题上方的 **图书馆** 即可切换。

| 食堂账本 | 图书馆手记 |
| --- | --- |
| ![青绿色食堂首页，桃李园前的午餐托盘](README.assets/thu-days-dining-home.png) | ![灰紫色图书馆首页，拱窗边的书桌和台灯](README.assets/thu-days-library-home.png) |

## 本机运行

准备 Python 3.12。查询个人记录还需要在这台电脑上安装 Google Chrome。

```sh
git clone https://github.com/ZaytsevZY/THU-Days.git
cd THU-Days
```

macOS 或 Linux：

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

Windows PowerShell：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

启动后打开[本机首页](http://127.0.0.1:8000/)。两项服务都有 **仅预览样例** 入口，可以免登录查看[食堂样例](http://127.0.0.1:8000/report/example)和[图书馆样例](http://127.0.0.1:8000/library/example)。使用结束后在终端按 `Ctrl+C` 停止服务。

## 查询自己的记录

1. 选择 **食堂** 或 **图书馆**，输入本人学号和起止日期。**选择今年** 会填入当年 1 月 1 日至 12 月 31 日。
2. 点 **查询消费账单** 或 **查询预约记录**。需要认证时，本机会打开 Chrome，在清华统一身份认证页面自动填写学号，并勾选「统一登录」，方便同一账号切换服务。你可以在学校登录页取消勾选。完成认证并查询成功后回到原标签页查看报告。
3. 点 **返回查询** 可以改日期、重新登录，也可以直接返回上一次成功的报告。切换服务时，学号和日期会保留，点查询后才会读取另一项服务的数据。

两个模块各自在当前标签页保存最近一份报告。查询使用同一学号时会复用学校仍有效的登录会话；会话过期或学校要求再次认证时，Chrome 会显示登录页。点 **重新登录并查询** 或更换学号会使用新的认证会话。学校会话只缓存在本机服务内存中，最后一次查询结束 30 分钟后清除，重启服务也会清除。

## 食堂账本

样例时段为 2025 年 12 月 1 日至 30 日，共 **73 笔、716.22 元、7 个食堂**。

![食堂样例，左侧是消费小票，右侧是矩形树图和每周小时点阵](README.assets/thu-days-dining-report.png)

- **食堂与档口**　小票按食堂汇总，可展开档口。默认矩形树图用面积表示金额。点食堂查看园内明细，或切到柱状图比较金额。
- **消费时间**　默认显示金额，可切换笔数。每周小时点阵按星期和小时汇总，24 小时累计图把查询期内同一小时的消费合并，月度对比展示各月合计。
- **统计口径**　按分累加正金额消费，排除淋浴、未知商户和已标记的非消费交易。每次刷卡计一笔。

## 图书馆手记

图书馆样例为模拟数据，共 **23 条已使用预约**。西馆 20 次、北馆 2 次、文科图书馆 1 次。左侧座位票展示最常去的馆、座位、楼层或区域，以及本馆平均预约跨度。较少去的馆也保留次数，点馆名可以展开位置分布。

![模拟预约的座位票、十二个月的预约日历以及按天汇总的时段覆盖图](README.assets/thu-days-library-report.png)

- **全馆预约日历**　默认一次展示一年的 12 个月。颜色深浅表示当天的预约次数，点月份或日期可查看明细。跨年有记录时可切换年份，也可以切换为每月一行的横向矩阵。
- **时段覆盖**　曲线在任一时刻的高度表示有多少天有预约覆盖该时刻。同一天的重叠区间只算一天。切到 **起止次数** 可以比较一天中各小时开始及结算的预约数量。
- **统计口径**　按预约开始日期选取时段，只计官方「我的预约」中标记为「已使用」的座位记录。平均跨度用系统结束时间减去开始时间。晚间统一结算的记录可能显示为 21:59:59，因此这项指标不能用来推断实际离馆时间。

![同一组样例切换为横向矩阵和按小时统计的开始、结算次数](README.assets/thu-days-library-matrix.png)

## 致谢与许可

项目灵感来自 [Rose-max111](https://github.com/Rose-max111)。项目采用 [CC BY-NC-SA 4.0](LICENSE)。

首页桃李园插画参考了 Soramimi 拍摄的食堂照片，插画沿用 CC BY-SA 4.0。[原始照片](https://commons.wikimedia.org/wiki/File:Taoliyuan_Restaurant_of_Tsinghua_University.JPG) · [插画许可](https://creativecommons.org/licenses/by-sa/4.0/)

矩形树图使用 D3 Hierarchy。[D3 许可](static/d3-license.txt)
