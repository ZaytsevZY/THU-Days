# THU-eats · 清华食堂账本

把清华校园卡的餐饮流水整理成一张食堂小票。选一段时间，可以看钱花在哪些食堂和档口，也可以看自己通常几点去吃饭。

下图是项目自带的样例账单。2025 年 12 月 1 日至 30 日，样例共计 **73 笔、716.22 元，涉及 7 个食堂**。左侧小票可以展开到档口，右侧两张图分别展示消费地点和时间。

![样例账单总览，左侧为食堂小票，右侧为食堂与档口矩形树图和每周小时点阵](README.assets/thu-eats-sample-report.png)

## 在本机运行

准备 Python 3.12。查询本人账单还需要在同一台电脑上安装 Google Chrome，以便打开清华统一身份认证窗口。

先获取项目。已有本地副本的读者可以直接进入项目目录安装依赖。

```sh
git clone https://github.com/ZaytsevZY/THU-eats.git
cd THU-eats
```

在 macOS 或 Linux 终端运行：

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

在 Windows PowerShell 中运行：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

保持终端运行，在浏览器打开[本机查询首页](http://127.0.0.1:8000/)。想先试用，点 **仅预览样例** 即可免登录查看上图的账单，也可以直接打开[本机样例账单](http://127.0.0.1:8000/report/example)。使用结束后，在终端按 `Ctrl+C` 停止服务。

## 查询自己的账单

1. 在首页填写本人学号，设置开始和结束日期。点 **选择今年** 会选中当年 1 月 1 日至 12 月 31 日。
2. 点 **登录并查看账单**。学号会自动带入新开的 Chrome 窗口，在清华统一身份认证页完成登录即可。
3. 查询完成后，认证窗口关闭，原标签页进入消费账单。点 **返回查询** 后，可以重新登录并更改查询时段，也可以点 **返回上次消费账单**，直接打开当前标签页内上一次成功查询的结果。

![查询首页，包含学号、日期范围、选择今年和仅预览样例入口](README.assets/thu-eats-home.png)

## 怎么读这张账单

**看食堂和档口。** 默认矩形树图用面积表示金额，同一食堂的档口放在同一个外框内。点食堂可以查看园内明细，小票和时间图也会同步切换。想比较金额高低，可以切换到柱状图；想跨食堂比较档口，可以在「统计范围」里选「全部档口」。

**看消费时间。** 时间图默认显示金额，也可以切换为笔数。三种视图使用同一查询时段和食堂范围。

| 时间视图 | 怎么读 |
| --- | --- |
| 每周小时点阵 | 七行对应周一至周日，24 列对应一天中的小时。颜色越深，该时段累计消费越多。点格子可查看数值。 |
| 24 小时累计 | 把所有日期按小时合并成 24 根柱子。例如，12 点这一柱汇总查询期内每天 12:00 至 12:59 的消费。 |
| 月度对比 | 按月合计金额或笔数，列出查询期内有消费的月份。 |

例如，在样例里选「桃李园 → 24 小时累计 → 笔数」，可以看到桃李园的 38 笔消费中，有 **20 笔**发生在中午 12 点这一小时。

![桃李园样例，24 小时累计柱状图，12 点这一柱为 20 笔](README.assets/thu-eats-sample-hours.png)

**统计口径。** 金额按分累加，展示时换算为元。商户名按“食堂_档口”拆分；未细分档口的记录仍计入所属食堂。账单统计正金额消费，排除淋浴、未知商户和已标记的非消费交易。每次刷卡计一笔，同一顿饭在多个档口消费会产生多笔记录。

## 致谢与许可

项目灵感来自 [Rose-max111](https://github.com/Rose-max111)。项目采用 [CC BY-NC-SA 4.0](LICENSE)。

首页桃李园插画参考了 Soramimi 拍摄的食堂照片，插画沿用 CC BY-SA 4.0。[原始照片](https://commons.wikimedia.org/wiki/File:Taoliyuan_Restaurant_of_Tsinghua_University.JPG) · [插画许可](https://creativecommons.org/licenses/by-sa/4.0/)

矩形树图使用 D3 Hierarchy。[D3 许可](static/d3-license.txt)
