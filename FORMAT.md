# 书单格式

UTF-8 单行文本，可有文件末尾换行。字符长度按 UTF-16 代码单元计算。书单名和书名去首尾空白后不可为空，分别最多 24 和 48 个单位。保留字符有竖线、波浪号、尖括号、ASCII 控制字符。

| 版本 | 册数 | 全码最大长度 | 导入方式 |
| --- | ---: | ---: | --- |
| LW18 | 1–6 | 1700 | 单页导入 |
| LW34 | 7–36 | 8700 | 多页导入 |

```text
LW18|沿湖选读|山间短诗~5~https://example.invalid/poems.png
```

管道符分隔版本、书单名和各册条目。每个条目依次是书名、单个分类数字和完整图片网址，以波浪号分隔。0 综合、1 小说、2 历史、3 科学、4 艺术、5 诗歌。每页 6 册，拆分后每页均为 LW18。

使用小写 https:// 开头的公开域名和非空路径。域名包含点，最多 92 字符，最后一位是字母。不使用本机地址、裸 IP、端口、凭据、参数、片段、空白、反斜杠、相对路径段或保留分隔符。域名转小写，中文路径以 UTF-8 百分号编码。规范化后完整 URL 最多 180 字符，同一书单内不可重复。拒绝以 .htm、.html 或 .pdf 结尾的路径及 github.com 的 /blob/ 预览页。校验不做 DNS、网络或内容检查。

## 命令行输入输出

- `--format auto` 默认按前缀自动识别。也可显式指定 code、json、tsv。TSV 每行三列，无标题行，分类可用中文或数字。
- JSON 顶层含 name 和 books 数组，条目含 title、topic、url。兼容 version 为 1 的本机备份。缺省名称为「我的选读」。接受最多 8 MB 输入。额外字段如 review 和 page 不会进入分享码或解码结果。
- validate 输出 JSON，含 ok、version、count、pages、units、exampleRows 和 networkChecked。exampleRows 只列出以 .invalid 为域名后缀的示例条目的序号，从 1 起算。networkChecked 始终为 false。encode 默认返回单行分享码，加 --json 返回带 code 的校验结果。decode 输出规范化的 name 和 books。split 输出带 codes 数组的校验结果。
- 示例中的 example.invalid 不能下载。更换为有权分享的图包地址后再用于阅读。
