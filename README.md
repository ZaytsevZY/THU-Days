# THU-Days · 清华食堂与图书馆统计

THU-Days 在本机运行，把清华校园卡的餐饮消费整理成食堂账本，把图书馆座位预约整理成预约年历。

## 安装与启动

先安装 Git、Python 3.12 和 Google Chrome。在想要存放项目的目录打开终端，复制对应系统的整段命令运行。

启动后，默认浏览器会自动打开首页。如果没有弹出页面，请点击[本机首页](http://127.0.0.1:8000/)。使用时请保持终端开启，按 `Ctrl+C` 停止服务。

下次启动时，在 `THU-Days` 目录下运行对应代码块中含有 `run.py --open` 的那一行即可。

### macOS

```sh
git clone https://github.com/ZaytsevZY/THU-Days.git &&
cd THU-Days &&
python3.12 -m venv .venv &&
.venv/bin/python -m pip install -r requirements.txt &&
.venv/bin/python run.py --open
```

### Windows（PowerShell）

```powershell
& {
    git clone https://github.com/ZaytsevZY/THU-Days.git
    if (!$?) { return }
    Set-Location THU-Days -ErrorAction Stop
    py -3.12 -m venv .venv
    if (!$?) { return }
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    if (!$?) { return }
    .\.venv\Scripts\python.exe run.py --open
}
```

### Linux

```sh
git clone https://github.com/ZaytsevZY/THU-Days.git &&
cd THU-Days &&
python3.12 -m venv .venv &&
.venv/bin/python -m pip install -r requirements.txt &&
.venv/bin/python run.py --open
```

## 使用方法

1. 在首页选择 **食堂** 或 **图书馆**。默认打开食堂。
2. 选择日期，点击 **前往查询**。首次使用时，在打开的清华统一身份认证页面输入学号和密码。
3. 完成登录后，回到原标签页查看报告。点击 **返回查询** 可以更改日期或切换项目。想先看看效果，点击首页的 **仅预览样例**。

![食堂消费账本样例](README.assets/thu-days-dining-report.png)

![图书馆预约年历样例](README.assets/thu-days-library-report.png)

## 致谢与许可

项目灵感来自 [Rose-max111](https://github.com/Rose-max111)，采用 [CC BY-NC-SA 4.0](LICENSE)。桃李园插画改编自 Soramimi 的[照片](https://commons.wikimedia.org/wiki/File:Taoliyuan_Restaurant_of_Tsinghua_University.JPG)，沿用 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。[D3 Hierarchy 许可](static/d3-license.txt)
