# 𒀭 RIME 楔形文字输入方案

面向亚述学（Assyriology）与古代近东研究的 RIME 输入方案：以拉丁字母转写为输入码，
输出 Unicode 楔形文字（U+12000–U+1254F），并附带一个只输出转写文本的方案。

词库由公开学术数据生成：苏美尔语取自 ORACC ePSD2，赫梯语取自 TLHdig，
埃兰语取自 ORACC ARIo 语料，符号值与阿卡德语读音取自 Enmerkar / OSL 音节表，
另含人工整理的埃兰语层。

> A Rime input schema for Sumerian, Akkadian, Elamite and Hittite cuneiform.
> Type Assyriological transliteration, get Unicode cuneiform.

方案 ID：

| schema_id | 名称 | 作用 |
|---|---|---|
| `cuneiform` | 楔形文字 | 输入转写，输出 Unicode 楔形文字 |
| `cuneiform_translit` | 楔形转写 | 输入 ASCII，输出 š/ṣ/ṭ/ŋ/ḫ/ʾ/下标数字 |

许可（详见[数据来源与许可](#数据来源与许可)）：

- **代码**（Lua、Python、schema）：MIT
- **生成词库**：CC BY-SA 4.0
- **不含** eBL 派生数据；eBL 词条仅可在本地构建，不得再分发

---

## 特性

- **转写即输入**：`lugal` → 𒈗，`an` → 𒀭，`e2` → 𒂍。
- **亚述学 ASCII 替换**：`sz`=š、`s,`=ṣ、`t,`=ṭ、`j`=ŋ、`h`=ḫ、`'`=ʾ、`0-9`=₀-₉。
- **符号名与复合符号**：`A*BAD`、`axbad`、`|A*BAD|` 均可输入 A×BAD。
- **同音索引直接可见**：输入 `lu` 依次得到 `lu`、`lu2`、`lu3` 的符号，无需先打数字。
- **楔形数字**：`n60` 等直接符号，`#123` 由 Lua 转换为六十进制楔形数字，
  另含埃兰数字与古亚述分数。
- **多语词库**：苏美尔语（ePSD2 全量）、赫梯语（TLHdig 全量）、
  埃兰语（ARIo 阿契美尼德王室铭文语料 + 人工整理词层）、
  阿卡德语与通用符号值（Enmerkar/OSL 音节表 + 常用词层）。
- **确定性候选**：默认禁用用户词典，同音符号顺序跨会话可复现。

---

## 目录结构

```text
.
├── cuneiform.schema.yaml            # 主方案
├── cuneiform.dict.yaml              # 词库（生成文件）
├── cuneiform.custom.yaml            # 建议的候选数/确定性排序设置
├── cuneiform_translit.schema.yaml   # 转写输出方案
├── lua/cuneiform/
│   ├── number.lua                   # #123 → 六十进制楔形数字
│   └── translit.lua                 # ASCII → Unicode 转写
├── tools/cuneiform/
│   └── build_cuneiform.py           # 词库生成器
├── LICENSE
└── README.md
```

---

## 安装

### 1. 取得文件

```bash
git clone https://github.com/xinglanyou/rime-cuneiform.git
```

### 2. 复制到 Rime 用户目录

Rime 用户目录（下称 `<RIME>`）：

| 平台 | 路径 |
|---|---|
| Windows（小狼毫） | `%APPDATA%\Rime` |
| macOS（鼠须管） | `~/Library/Rime` |
| Linux（ibus-rime） | `~/.config/ibus/rime` |
| Linux（fcitx5-rime） | `~/.local/share/fcitx5/rime` |

**Windows（PowerShell）**

```powershell
$rime = "$env:APPDATA\Rime"
New-Item -ItemType Directory -Force "$rime\lua\cuneiform" | Out-Null
Copy-Item .\rime-cuneiform\*.yaml $rime -Force
Copy-Item .\rime-cuneiform\lua\cuneiform\*.lua "$rime\lua\cuneiform" -Force
```

**macOS / Linux**

```bash
RIME=~/Library/Rime          # 或 ~/.config/ibus/rime
mkdir -p "$RIME/lua/cuneiform"
cp rime-cuneiform/*.yaml "$RIME/"
cp rime-cuneiform/lua/cuneiform/*.lua "$RIME/lua/cuneiform/"
```

### 3. 加入方案列表

编辑 `<RIME>/default.custom.yaml`，在 `schema_list` 中加入两项（没有该文件就新建）：

```yaml
patch:
  schema_list:
    - {schema: cuneiform}
    - {schema: cuneiform_translit}
    # 其余方案保留原样
```

如果已有 `schema_list`，只添加这两行，不要整体覆盖原有列表。

### 4. 重新部署

- Windows：托盘图标 →「重新部署」
- macOS：菜单 →「重新部署」
- Linux：`rm -rf ~/.cache/ibus/rime/build && ibus-daemon -drx`（或对应发行版的部署命令）

之后按 `F4` 或 `` Ctrl+` `` 选择「楔形文字」/「楔形转写」。

### 5. 字体

候选与上屏需要覆盖 U+12000–U+1254F 的字体：

- Windows 10/11：Segoe UI Historic（系统自带）
- macOS / Linux：Noto Sans Cuneiform

若显示为方框，安装
[Noto Sans Cuneiform](https://fonts.google.com/noto/specimen/Noto+Sans+Cuneiform)。

> `cuneiform.custom.yaml` 是可选的个人设置（每页 9 个候选、禁用用户词典、
> 关闭自动上屏）。不需要时删除即可，不影响主方案运行。

---

## 使用

输入编码后按 **空格或回车** 上屏；`↑`/`↓` 选择候选，`PageUp`/`PageDown` 翻页。

### 基本输入

| 输入 | 输出 | 说明 |
|---|---|---|
| `a` | 𒀀 | A |
| `an` | 𒀭 | AN / DINGIR |
| `lugal` | 𒈗 | 王 |
| `ki` | 𒆠 | 地 |
| `e2` | 𒂍 | 房屋 |
| `ud` | 𒌓 | 日 |
| `szar` | 𒊬 | ŠAR |
| `asz` | 𒀸 | AŠ |
| `sza` | 𒊭 | ŠA |
| `s,a` | 𒍝 | ṢA |
| `t,a` | 𒁕 | ṬA |
| `ja` | 𒂷 | ŊA（同码另有 𒈾 等候选） |
| `a2` | 𒀉 | A₂ |

### ASCII / OSL 替换

| 亚述学字符 | 可输入写法 |
|---|---|
| š | `sz`、`sh`、`c` |
| ṣ | `s,`、`f` |
| ṭ | `t,`、`v` |
| ḫ | `h`、`kh` |
| ŋ | `j`、`ng` |
| ś | `ss`、`sh` |
| ʾ | `'` |
| × | `*`、`x` |
| 下标 ₀–₉ | `0`–`9` |
| 索引 2/3 | `a2` / `a3`（也可用 `á` / `à`） |

```text
sza = sha = ca      → 𒊭
s,a = fa            → 𒍝
t,a = va            → 𒁕 / 𒋫
ja  = nga           → 𒂷（候选含 𒈾）
ha  = kha           → 𒄩
a2  = á             → 𒀉
```

也可以直接键入 Unicode 转写字符（š、ṣ、ṭ、ḫ、ŋ、ʾ、₂ 等），前提是键盘能产生它们。

### 符号名与复合符号

```text
AN          → 𒀭
DINGIR      → 𒀭
LUGAL       → 𒈗
A*BAD       → 𒀂      A × BAD
A×BAD       → 𒀂
axbad       → 𒀂
a*bad       → 𒀂
|A*BAD|     → 𒀂       OSL 复合符号写法
u12000      → 𒀀      U+12000
U+12000     → 𒀀
uni12000    → 𒀀
```

- `TIMES` 可写作 `×`、`*` 或 `x`；`PLUS` 写作 `+`。
- 复合符号请连续输入（`axbad`），**不要用空格分开**，空格会提交当前候选。
- 单独输入 `x` 时首候选是乘号 `×`；名为 X 的符号用大写 `X` 输入。

### 同音索引

带索引的读音同时挂在基本音节下，输入基本音节即可看到整个同音序列：

```text
lu   → 1 𒇻 (lu)   2 𒇽 (lu2)   3 𒈖 (lu3)   …
lu2  → 𒇽
```

索引越大权重越低；输入完整编码（`lu2`）仍然精确命中。

### 限定符

```text
{d}     → 𒀭   {ki}    → 𒆠   {m}     → 𒁹
{f}     → 𒊩   {giš}   → 𒄑   {mušen} → 𒄷
{kur}   → 𒆳   {uru}   → 𒌷   {lu2}   → 𒇽
```

### 数字

```text
n1 → 𒁹     n2 → 𒐀     n3 → 𒐁     n10 → 𒌋
n20 → 𒌋𒌋   n40 → 𒐏    n60 → 𒐕    n600 → 𒐞
n3600 → 𒊹  n216000 → 𒐲
twoash / 2ash / n2ash → 𒐀
```

`#` 开头由 Lua 转换为按位排列的六十进制数字：

```text
#0      → 𒑱              零占位
#60     → 𒁹 𒑱           1×60 + 0
#123    → 𒐀 𒐁           2×60 + 3
#3600   → 𒁹 𒑱 𒑱         1×60² + 0×60 + 0
#e40    → 𒑧            埃兰数字 40
#e50    → 𒑨            埃兰数字 50
#e1/3   → 𒑥            埃兰数字 1/3
#e2/3   → 𒑦            埃兰数字 2/3
#oa1/6  → 𒑡            古亚述数字 1/6
#oa1/4  → 𒑢            古亚述数字 1/4
```

标点与分隔符：

```text
/v                → 𒑰   古亚述词分隔符
n0 / zero         → 𒑱
diagonalcolon     → 𒑲
diagonaltricolon  → 𒑳
diagonalquadcolon → 𒑴
```

### 整词

词库按来源转写渲染为楔形文字，可直接输入整词：

```text
# 苏美尔语（ePSD2）
lugal    → 𒈗       王
dumu     → 𒌉       孩子
e2-gal   → 𒂍𒃲     宫殿
an-ki    → 𒀭𒆠     天地
lu2-gal-e → 𒇽𒃲𒂊   “王”的格形式

# 赫梯语（TLHdig）
szum / šum   → 𒋳
pe2 / pé     → 𒁉
kan2 / kán   → 𒃷
ha / ḫa      → 𒄩
wa           → 𒉿

# 埃兰语（人工整理层）
sunki        → 𒈗     王
elam         → 𒉏     埃兰
elamti       → 𒉏𒆠
nap / naphu  → 𒀭     神
puhu         → 𒌉     子
```

同一词条可能同时有词符写法与音节写法，候选按来源权重排列。
多词短语的编码用连字符连接（`lu2-gal-e`、`an-ki`）。

### 阿卡德语（可选）

默认发行词库**不包含** eBL 派生词条，原因见[数据来源与许可](#数据来源与许可)。
因此 `šarrum`、`bītum` 这类阿卡德语整词只保留少量人工整理的常用词条
（如 `szarrum`、`bitum`、`awilum`、`a-na`），完整词表不在候选内。

需要更完整的阿卡德语词表时，可以：

- 按音节逐字输入（`ša`、`ar`、`ru`、`um` 等），使用 Enmerkar 音节表与符号值；
- 或在本机用 `--with-ebl` 构建一份**仅供个人使用**的词库（见[构建词库](#构建词库)）。

### 转写方案（`cuneiform_translit`）

不输出楔形文字，而是把 ASCII 转写转换为亚述学转写文本，适合撰写论文与录文：

| 输入 | 输出 |
|---|---|
| `sza` | ša |
| `s,a` | ṣa |
| `t,a` | ṭa |
| `ja` | ŋa |
| `ha` | ḫa |
| `a2` | a₂ |
| `d30` | d₃₀ |
| `'a` | ʾa |
| `*` | × |
| `~2` | 2（转义，不转下标） |
| `#123` | 𒐀 𒐁（六十进制） |

`~` 转义下一个字符；以 `#` 开头的输入交给数字转换器。

### 选字说明

本方案字母表包含数字与 `,`、`.`、`-`、`/`、`*`、`+`，
因此这些键都是**编码字符**，不用于数字选候选。需要输入普通标点时，
切换到「西文」状态，或使用转写方案后按空格确认。

用户词典默认关闭（`translator/enable_user_dict: false`），
保证同音符号顺序确定、可复现。若希望按个人习惯调频，在
`cuneiform.custom.yaml` 中改为 `true`，重新部署后会生成
`cuneiform_user.userdb`；删除该目录即可恢复默认顺序。

---

## 数据来源与许可

### 1. 来源与许可一览

| 来源 | 使用内容 | 许可 | 义务 |
|---|---|---|---|
| [Unicode Character Database](https://www.unicode.org/Public/UCD/latest/ucd/) | 字符名、码位、数字符号 | [Unicode License v3](https://www.unicode.org/license.txt) | 保留版权与许可声明 |
| [ORACC ePSD2](https://oracc.museum.upenn.edu/epsd2/JSON/index.html) | 苏美尔语词头、形态、转写 | 数据文件标注 CC0；ORACC 站点默认 [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) | 署名、相同方式共享 |
| [ORACC Sign List (OSL)](https://oracc.museum.upenn.edu/osl/signlist/) | 符号值、复合符号名、ASCII 替换规范 | 数据文件标注 CC0；站点默认 CC BY-SA 3.0 | 署名、相同方式共享 |
| [ORACC ARIo](https://oracc.museum.upenn.edu/ario/) | 阿契美尼德王室铭文的埃兰语词形（466 个） | JSON 导出标注 CC0；单篇 edition credits 为 CC BY-SA 3.0 | 署名 ARIo 与 ORACC |
| [Enmerkar](https://github.com/eggrobin/Enmerkar) | `sign_list.csv`、阿卡德音节表 | [MIT](https://github.com/eggrobin/Enmerkar/blob/master/LICENSE)（Microsoft） | 保留版权与许可声明 |
| [TLHdig](https://zenodo.org/records/20328284)（DOI [10.5281/zenodo.20328284](https://doi.org/10.5281/zenodo.20328284)） | 赫梯语词表与符号序列 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 署名、注明出处 |
| [É.DUB.BA / cuneiform.hittites.org](https://cuneiform.hittites.org/) | 赫梯符号 HZL 编号与符号值聚合 | 数据来自 TLHdig，CC BY 4.0 | 署名 TLHdig 与 É.DUB.BA |
| [eBL](https://www.ebl.lmu.de/) | 阿卡德语词典与符号 | **不可再分发**（“Reproduction of the contents is not possible without the permission of the publisher”） | 默认构建不包含 |
| [Šašková / ZCU sign list](https://home.zcu.cz/~ksaskova/signList.html) | 仅作人工核对参考 | 未声明开放许可 | 不导入其数据 |

### 2. 本仓库的许可划分

- **代码**：`*.lua`、`build_cuneiform.py`、schema 与 custom 配置 → **MIT**（见
  [LICENSE](LICENSE)）。
- **生成词库** `cuneiform.dict.yaml`：作为上述数据的衍生作品，
  以 **CC BY-SA 4.0** 发布（ORACC 的 CC BY-SA 3.0 允许以 4.0 发布衍生作品；
  TLHdig 的 CC BY 4.0 与 BY-SA 兼容）。
- 词库中不包含 eBL 派生数据。

再次分发本词库时请：

1. 保留本 README 的“数据来源与许可”部分或等效署名；
2. 标明修改（如重新生成、裁剪、调权）；
3. 以 CC BY-SA 4.0 分发衍生词库。

### 3. 为什么没有 eBL 数据

eBL 的 [Akkadian Dictionary 说明页](https://www.ebl.lmu.de/about/dictionary) 明确写着：

> Reproduction of the contents is not possible without the permission of the publisher.

该词典还整合了 *A Concise Dictionary of Akkadian*、*Altbabylonische Glossare und Indizes*
等仍受版权保护的数字化资源。因此本仓库**不随发行词库分发** eBL 派生的词头与形态。

如需在本机使用 eBL 数据，可自行构建（见下节），但**不得再分发**构建结果，
也不要把包含 eBL 数据的词库提交回本仓库。需要公开分发请先向 eBL 项目申请许可。

### 4. 引用

发行词库规模：489,065 条编码，107,416 个唯一文本。其中 ePSD2 提供
15,888 个词头、123,842 条形态，TLHdig 提供 14,386 个词，ARIo 提供
466 个埃兰语词形。

引用本仓库：

```text
RIME-Cuneiform contributors. rime-cuneiform: A Rime input schema for
Sumerian, Akkadian, Elamite and Hittite cuneiform.
https://github.com/xinglanyou/rime-cuneiform
```

引用赫梯语数据（TLHdig）：

```text
Müller, G., Prechel, D., Rieken, E., & Schwemer, D. (2026).
Thesaurus Linguarum Hethaeorum digitalis (TLHdig) Beta Version 0.3 [Data set].
Zenodo. https://doi.org/10.5281/zenodo.20328284
```

使用苏美尔语数据时请同时引用 ORACC/ePSD2 项目页面。

---

## 构建词库

`cuneiform.dict.yaml` 是生成文件，不要手工编辑；修改生成器或数据后重新生成：

```bash
python3 tools/cuneiform/build_cuneiform.py
```

默认缓存目录为系统临时目录下的 `rime-cuneiform-sources`，缺失时会自动：

1. 下载 UnicodeData；
2. 克隆 Enmerkar；
3. 下载赫梯符号与词表；
4. 下载 ePSD2（约 213 MB）；
5. 下载 ARIo 埃兰语语料（约 3 MB，失败时跳过该层）。

也可以指定已有缓存与输出路径：

```bash
python3 tools/cuneiform/build_cuneiform.py --cache ./sources --out ./cuneiform.dict.yaml
```

首次构建需要下载数百 MB 数据；再次构建会复用缓存中的 `epsd2.zip` 等文件。
生成完成后重新部署 Rime 即可生效。生成器会打印条目数、唯一文本数与
实际使用的字母表，可用于核对 `cuneiform.schema.yaml` 的 `speller/alphabet`。

### 可选：包含 eBL 层（仅供个人使用）

```bash
python3 tools/cuneiform/build_cuneiform.py --with-ebl
```

该选项会抓取 eBL 的词头、词符与符号值，并写入输出词库。
**产物不得公开再分发**，也不应提交到本仓库或任何公开镜像。

### 环境要求

- Python 3.10+
- Git（用于克隆 Enmerkar）
- 可访问 Unicode、ORACC、cuneiform.hittites.org、eBL（仅 `--with-ebl`）

---

## 验证

改动后建议至少执行：

```bash
python3 -m py_compile tools/cuneiform/build_cuneiform.py
luac -p lua/cuneiform/*.lua      # 或 texlua -e 'assert(loadfile(...))'
```

并在 Rime 中重新部署，实际输入若干转写（`lugal`、`asz`、`s,a`、`#123`、
`axbad`）确认候选与上屏。语法检查通过不代表输入行为正确。

---

## 已知限制

- 符号值来自机器可读符号表与词典层，并非完整校勘本；少数稀有值、
  特定时期变体与复合符号可能缺失。
- 同音符号候选顺序按来源权重启发式排序，不代表学术规范。
- 阿卡德语整词默认不收录（eBL 数据不可再分发），只能按音节或符号值输入；
  需要整词时请自行构建 `--with-ebl` 私有词库。
- 长短语断词、同音符号选择可能与具体校勘本不同；严格录文请以原文为准。
- Unicode 18 新增的部分数字符号在旧字体中可能显示为方框。
- 主方案与转写方案均以空格确认候选，数字键不用于选字。

---

## 致谢

感谢 Rime 社区；感谢 ORACC/ePSD2、OSL 与 ARIo、TLHdig 与 É.DUB.BA、
Enmerkar 的维护者公开数据与工具。本方案不是上述项目的官方发布，
符号值、词条与候选排序仅供参考。

---

## 免责声明

本仓库按“现状”提供，不附带任何明示或暗示的担保。词库为研究辅助工具，
不能替代校勘本、专业符号表或出版级录文。使用各来源数据时请遵守其许可条款。
