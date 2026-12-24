# THU-Days · 清华食堂与图书馆统计

THU-Days 在本机运行，把清华校园卡的餐饮消费整理成食堂账本，把图书馆座位预约整理成预约年历。

## 安装与启动

准备好 **Git** 和 **Google Chrome**，在终端里复制对应系统的整段命令运行。无需手动安装 Python。首次启动时，脚本会用 uv 自动准备 Python 3.12 和项目依赖，缺少的部分会联网下载。

### 让 AI Agent 帮你启动

把下面整段话发给能在你电脑上执行命令的 Agent，后面的系统命令就可以跳过了。

```text
请直接在我的电脑上下载并启动 THU-Days。
项目地址是 https://github.com/ZaytsevZY/THU-Days

先识别操作系统，检查 Git 和 Google Chrome 是否可用。
如果本地已有这个项目，请复用并保留我的修改，否则克隆到当前目录。
进入项目目录，macOS 或 Linux 运行 sh start.sh，Windows 运行 .\start.cmd。
让启动脚本自动准备 Python 和依赖。遇到报错请先排查并重试。

确认首页能正常访问后，保持服务和程序打开的 Chrome 窗口运行，
告诉我本机访问地址、下次如何启动以及如何停止服务。
清华统一身份认证由我自己完成，请不要索取或代填账号密码。
```

### macOS

```sh
git clone --depth 1 https://github.com/ZaytsevZY/THU-Days.git &&
cd THU-Days &&
sh start.sh
```

### Windows（PowerShell）

```powershell
git clone --depth 1 https://github.com/ZaytsevZY/THU-Days.git
if ($?) { .\THU-Days\start.cmd }
```

### Linux

```sh
git clone --depth 1 https://github.com/ZaytsevZY/THU-Days.git &&
cd THU-Days &&
sh start.sh
```

**再次启动**时，在 `THU-Days` 目录下运行 `sh start.sh`（macOS 和 Linux），或双击 `start.cmd`（Windows）。如果之前已用 Git 下载项目，目录里还没有启动脚本，请先在该目录运行 `git pull --ff-only`。

## 使用方法

请在程序自动打开的 Chrome 标签页里查询。使用时保持终端开启，按 `Ctrl+C` 停止服务。如果没有自动打开，请访问终端里显示的本机地址。手动打开首页时，登录会另开一个 Chrome 窗口。

1. 在首页选择 **食堂** 或 **图书馆**。默认打开食堂。
2. 选择日期，点击 **前往查询**。如需登录，请在清华统一身份认证页面完成认证。
3. 查询完成后会自动显示报告。点击 **返回查询** 可以更改日期或切换项目。想先看看效果，点击首页的 **仅预览样例**。

![食堂消费账本样例](README.assets/thu-days-dining-report.png)

![图书馆预约年历样例](README.assets/thu-days-library-report.png)

## 致谢与许可

项目灵感来自 [Rose-max111](https://github.com/Rose-max111)，采用 [CC BY-NC-SA 4.0](LICENSE)。桃李园插画改编自 Soramimi 的[照片](https://commons.wikimedia.org/wiki/File:Taoliyuan_Restaurant_of_Tsinghua_University.JPG)，沿用 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。[D3 Hierarchy 许可](static/d3-license.txt)
