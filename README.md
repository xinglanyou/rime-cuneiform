# 𒀭 RIME 楔形文字输入方案

面向亚述学（Assyriology）与古代近东研究的 RIME 输入方案：以拉丁字母转写为输入码，
输出 Unicode 楔形文字，并配套一个只输出转写文本的方案。

覆盖苏美尔语、阿卡德语、埃兰语与赫梯语，词库由 ePSD2、eBL、TLHdig 等公开学术
数据生成，共约 61.8 万条编码。

> A Rime input schema for Sumerian, Akkadian, Elamite and Hittite cuneiform.
> Type Assyriological transliteration, get Unicode cuneiform (U+12000–U+1254F).

方案 ID：

| schema_id | 名称 | 作用 |
|---|---|---|
| `cuneiform` | 楔形文字 | 输入转写，输出 Unicode 楔形文字 |
| `cuneiform_translit` | 楔形转写 | 输入 ASCII，输出 š/ṣ/ṭ/ŋ/ḫ/ʾ/下标数字 |

---

## 特性

- **转写即输入**：`lugal` → 𒈗，`an` → 𒀭，`e2` → 𒂍。
- **亚述学 ASCII 替换**：`sz`=š、`s,`=ṣ、`t,`=ṭ、`j`=ŋ、`h`=ḫ、`'`=ʾ、`0-9`=₀-₉。
- **符号名与复合符号**：`A*BAD`、`axbad`、`|A*BAD|` 均可输入 A×BAD。
- **同音索引直接可见**：输入 `lu` 依次得到 `lu`、`lu2`、`lu3` 的符号，无需先打数字。
- **楔形数字**：`n60` 等直接符号，`#123` 由 Lua 转换为六十进制楔形数字，
  另含埃兰数字与古亚述分数。
- **四语词库**：苏美尔语（ePSD2）、阿卡德语（eBL）、赫梯语（TLHdig）、
  埃兰语（人工整理的常用层）。
- **确定性候选**：默认禁用用户词典，同音符号顺序跨会话可复现。

---

## 目录结构

```text
.
├── cuneiform.schema.yaml            # 主方案
├── cuneiform.dict.yaml              # 词库（生成文件，约 61.8 万条）
├── cuneiform.custom.yaml            # 建议的候选数/确定性排序设置
├── cuneiform_translit.schema.yaml   # 转写输出方案
├── lua/cuneiform/
│   ├── number.lua                   # #123 → 六十进制楔形数字
│   └── translit.lua                 # ASCII → Unicode 转写
└── tools/cuneiform/
    └── build_cuneiform.py           # 词库生成器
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
- Linux：`rm -rf ~/.cache/ibus/rime/build && ibus-daemon -drx`（或重新部署命令）

之后按 `F4` 或 `` Ctrl+` `` 选择「楔形文字」/「楔形转写」。

### 5. 字体

候选与上屏需要覆盖 U+12000–U+1254F 的字体：

- Windows 10/11：Segoe UI Historic（系统自带）
- macOS：Noto Sans Cuneiform
- Linux：`fonts-noto` / Noto Sans Cuneiform

若显示为方框，安装 [Noto Sans Cuneiform](https://fonts.google.com/noto/specimen/Noto+Sans+Cuneiform)。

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
lu   → 1 𒇻 (lu)   2 𒇽 (lu2)   3 𒈖 (lu3)   4 𒈑 (lu2) …
lu2  → 𒇽
a    → 1 𒀀 (a)    2 𒀉 (a2)    …
```

索引越大权重越低；输入完整编码（`lu2`）仍然精确命中。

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

### 限定符

```text
{d}     → 𒀭   {ki}    → 𒆠   {m}     → 𒁹
{f}     → 𒊩   {giš}   → 𒄑   {mušen} → 𒄷
{kur}   → 𒆳   {uru}   → 𒌷   {lu2}   → 𒇽
```

### 整词与词符

词库按来源转写渲染为楔形文字，可直接输入整词：

```text
lugal    → 𒈗       王
dumu     → 𒌉       孩子
e2-gal   → 𒂍𒃲     宫殿
an-ki    → 𒀭𒆠     天地
lu2-gal-e → 𒇽𒃲𒂊   “王”的格形式

szarrum  → 𒈗       国王（阿卡德语，词符写法）
bitum    → 𒁉𒌈     房屋（音节写法）
awilum   → 𒇽       人
samum    → 𒊓       红色
```

同一词条可能同时有词符写法与音节写法，候选按来源权重排列。
多词短语的编码用连字符连接（`lu2-gal-e`、`an-ki`）。

### 埃兰语 / 赫梯语

```text
# 赫梯语
szum / šum   → 𒋳
pe2 / pé     → 𒁉
kan2 / kán   → 𒃷
ha / ḫa      → 𒄩
wa           → 𒉿

# 埃兰语
sunki        → 𒈗     王
elam         → 𒉏     埃兰
elamti       → 𒉏𒆠
nap / naphu  → 𒀭     神
puhu         → 𒌉     子
```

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

## 数据来源

| 来源 | 用途 |
|---|---|
| [Unicode Character Database](https://www.unicode.org/Public/UCD/latest/ucd/) | 字符名、码位、数字符号 |
| [ORACC ePSD2](https://oracc.museum.upenn.edu/epsd2/JSON/index.html) | 苏美尔语词头、形态、转写 |
| [ORACC Sign List (OSL)](https://oracc.museum.upenn.edu/osl/signlist/) | 符号值、复合符号名、ASCII 替换规范 |
| [eBL](https://www.ebl.lmu.de/)（[signs](https://www.ebl.lmu.de/tools/signs)、[dictionary](https://www.ebl.lmu.de/tools/dictionary)） | 阿卡德语词头、词符、形态、符号 Unicode |
| [Enmerkar](https://github.com/eggrobin/Enmerkar) | 符号表 `sign_list.csv` 与阿卡德音节表 |
| [Hittite cuneiform signs](https://cuneiform.hittites.org/signs#/signs) | 赫梯符号 HZL 编号与符号值、频率 |
| [TLHdig](https://zenodo.org/records/20328284) | 赫梯语词表与符号序列 |
| [Šašková sign list](https://home.zcu.cz/~ksaskova/signList.html) | 符号索引与 MesZL/Labat 对照 |

导入规模：

| 来源 | 规模 |
|---|---|
| ePSD2 | 15,890 个词头，123,510 条形态 |
| eBL | 19,092 个词头，13,151 条形态编码 |
| TLHdig | 14,386 个词 |
| 最终词库 | 617,811 条编码，116,046 个唯一文本 |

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
4. 下载 ePSD2（约 213 MB）与 eBL 词条、符号数据。

也可以指定已有缓存与输出路径：

```bash
python3 tools/cuneiform/build_cuneiform.py --cache ./sources --out ./cuneiform.dict.yaml
```

首次构建需要下载数百 MB 数据、耗时较长；再次构建会复用缓存中的
`epsd2.zip`、`ebl_words_details.json`、`ebl_signs_details.json`。
生成完成后重新部署 Rime 即可生效。

生成器结束时会打印条目数、唯一文本数与实际使用的字母表，
可用于核对 `cuneiform.schema.yaml` 中的 `speller/alphabet`。

### 环境要求

- Python 3.10+（使用 `dict[str, int]` 等类型标注）
- Git（用于克隆 Enmerkar）
- 能访问 Unicode、ORACC、eBL、cuneiform.hittites.org；GitHub 可通过任意镜像

---

## 许可

- **代码**（`*.lua`、`build_cuneiform.py`、schema 定义）以 [MIT](LICENSE) 许可发布。
- **词库数据**由上述学术项目派生，**不改变其原始许可**。
  ePSD2、eBL、TLHdig、Enmerkar、OSL 等数据的使用与再分发请遵循各项目页面的
  许可条款，并保留出处。若需商用或大规模再分发，请先核对来源许可。
- 本仓库不是任何来源项目的官方发布，符号值与候选排序仅供参考，
  不能替代校勘本或专业符号表。

---

## 已知限制

- 符号值来自机器可读符号表与词典层，并非完整校勘本；少数稀有值、
  特定时期变体与复合符号可能缺失。
- 同音符号候选顺序按来源权重启发式排序，不代表学术规范。
- 长短语断词、同音符号选择可能与具体校勘本不同；严格录文请以原文为准。
- Unicode 18 新增的部分数字符号在旧字体中可能显示为方框。
- 主方案与转写方案均以空格确认候选，数字键不用于选字。

---

## 致谢

感谢 Rime 社区、ORACC/ePSD2、eBL、TLHdig、Enmerkar 与 OSL 的维护者
公开数据与工具。没有这些开放数据，本方案无法实现。
