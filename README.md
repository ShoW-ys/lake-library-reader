# 湖畔图书馆 · Lake Library Reader

把已有的公开图片直链整理成 VRChat 湖畔图书馆的玩家书单。支持离线网页、Agent 命令行和 30 页黑白文字试读图。无需注册，工具不上传文件、不访问书目网址。

## 第一次使用

1. 在 GitHub 仓库首页选择 **Code → Download ZIP**，解压后用浏览器打开 **index.html**。也可以单独下载这个 HTML 文件。网页无需安装 Python。
2. 点「试填六册示例」→「合并并选中」→「复制书单码」。示例使用保留域名 example.invalid，只演示格式。实际阅读请换成自己的公开图片直链。
3. 在地图中打开 **MY LIBRARY → 玩家书单**。V42 先点「检查格式」核对册数和外链数量，再点「导入书单」。已有个人书单时请在 12 秒内点「确认替换」。V41 及更早版本中，1–6 册点「单页导入」，7–36 册点「多页导入」。
4. 对外部图包，点「下个待绑」，在网页里复制该书直链，粘贴到地图并点「绑定并继续」。核对后按 OPEN 阅读。两次确认「分享本页」只会发出当前页的书单和网址。

没有现成书单时，可用表格按**书名、分类、网址**三列录入。复制数据行（无标题行）粘贴到网页，先检查再合并。也可以用「登记一本书」逐条填写。分类依次为综合、小说、历史、科学、艺术、诗歌。见 [TSV 示例](examples/shelf.tsv) 和 [JSON 示例](examples/shelf.json)。

恢复整单时，V42 会先显示存档名称、总册数和页码。核对后再确认恢复。跨次保存会将整份书名、分类和网址同步给同房间客户端。请只保存能公开分享的内容。外部地址在下次进馆后需要重新绑定。

## 给 Agent 和终端用户

Python 3.10 或更高版本，书单命令只使用标准库。先读 [AGENTS.md](AGENTS.md)。

```sh
python -X utf8 reader.py validate examples/shelf.json
python -X utf8 reader.py encode examples/shelf.tsv --name 湖畔示例 -o playlist.txt
python -X utf8 reader.py decode playlist.txt
python -X utf8 reader.py split playlist.txt
```

命令读取 UTF-8 文件，省略路径或写 `-` 时读标准输入。默认写标准输出。用 `-o` 新建文件，已有文件不会被覆盖。校验只检查本地格式，不能确认域名可达、文件内容、访问权限或图床兼容性。详细规则见 [格式说明](FORMAT.md)。

## 制作 30 页试读图

在网页「制作试读图」选择恰好 30 张有权公开的正文图片，确认排序后生成 PNG，翻页核对。把原图托管到允许直接访问的 HTTPS 服务，关闭缩放、转码和图片优化。请使用原文件链接，避免把 GitHub 文件预览页当成图片地址。条纹状彩色图案是编码后的数据，任何重压缩都可能损坏内容。

可选的批处理工具需要 NumPy 和 Pillow，输入 PDF 还需 pypdfium2。建议单独使用虚拟环境。目录输入使用 01.png 至 30.png 这样的数字文件名。

```sh
python -m pip install numpy "Pillow>=9.1" pypdfium2
python pack30.py pages sample30.png --pages 1-30
python pack30.py book.pdf excerpt.png --pages 11-20,22-41
```

每页还原为 960 × 1408 黑白文字，合并为一张 1200 × 1408 RGB PNG。照片、彩色插画和浅色文字不适用。命令行编码后逐页回读校验。仅在可信本地文件上使用。

## 隐私与迁移

- 分享码包含所有选中条目的标题、分类和完整网址。只使用可以公开的链接，勿放入访问密钥、私人文件或未经授权的内容。图床在玩家实际下载时能收到访问请求。
- 网页书目保存在当前浏览器。移动文件、更换浏览器或从旧版升级前，请在旧工具中导出备份，再在新工具里点「合并书目」。备份含私人短评和进度，请妥善保管。网页最多保存 2000 条，单次选取最多 36 条。
- 本项目仅包含书单和图包工具。地图、真实馆藏、托管账号和游戏 SDK 均未包含。没有自动上传或自动部署。

## 测试

```sh
python -X utf8 -m unittest discover -s tests -v
```

另有可选浏览器测试。在已安装 Node.js 与 Playwright 的开发环境运行 `node tests/browser.cjs`。默认使用 Playwright Chromium，也可将环境变量 BROWSER_PATH 指向本机 Chromium 系浏览器。 浏览器交叉测试调用 python，也可用环境变量 PYTHON 指定解释器。可选的 TEST_PNG 测试要求用 pack30.py 编码 30 张 960 × 1408 的白底合成图，第 n 页在横坐标 30n 至 30n+15、纵坐标 70 至 180 处有一个黑矩形，用于逐页核对还原顺序。
