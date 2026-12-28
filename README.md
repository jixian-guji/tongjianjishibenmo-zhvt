# 通鉴纪事本末 · 竖排句读本

> 本仓库属 **[集贤古籍工程](https://github.com/jixian-guji)**（`jixian-guji` 组织）的成员工程之一。
> 参与排版 / 验收 / 提交规范见 [CONTRIBUTING.md](CONTRIBUTING.md) 与 [工程总览](工程总览.md)（组织通用件）。

用 XeLaTeX + `xeCJK` + `flowfram`（`zhvt-classic`）排版的宋·袁枢《通鉴纪事本末》竖排本，42 卷、3,682 段、约 174.29 万字，分三册（每册 14 卷）+ 独立封面总目录。成品为筒子页（双半叶）装帧风格：竖排右起、棕色版框与书口、书口钤印与章题、圆圈句读、卷名独占列。

## 成品（均在 `成品/`）

| 文件 | 内容 | 页数 |
|---|---|---:|
| `通鉴纪事本末.pdf` | 全书正文（三册合订） | 4316 页 |
| `通鉴纪事本末_封面总目录.pdf` | 封面 + 42 卷总目 | 4 页 |

另附 `预览_封面.png`、`预览_目录页.png`、`预览_正文页.png`、`预览_末页.png`。

## 目录结构

```
成品/       正文 PDF + 封面总目录 PDF + 预览图
源码/       三册 LaTeX 源文件 + 封面总目录 tex + 钤印图
模板/       zhvt-classic.cls（已修章题重复）+ yshs.png（书口朱印）
生成脚本/   compile_tongjian.py（底本解析→分册编译→合并）+ verify_tongjian.py（三层守恒验收）
```

## 底本与整理

- 底本取自 vRain 抓取的《通鉴纪事本末》原文（42 卷，清乾隆四十六年《四库全书》本，卷首御制题辞与提要跳过）。
- 底本含 197 种 OCR 私有区造字（约 3,200 处），GenRyuMin2TW 字体无对应字形，统一转 □ 消除缺字框；组合附加符一并清除。
- 标点改为传统圆圈句读：`。：！？` → 圆圈（悬挂，`\ju`），`，；` → 顿点（悬挂，`\dou`），现代引号/书名号/括号删去。
- 三册封面分别标「通鉴纪事本末　冊一 / 冊二 / 冊三」，书口章题随卷次同步。

## 版式与验收

- 棕色 `sealbrown` `#874434` 版框；书口钤印用 class 原生 `title` 框随鱼尾走；18pt 章题 / 16pt 页码居中；卷名独占列。
- 全量验收：底本→tex 汉字守恒零差（1,742,852 字）、段落 3,682 全等、三册 42 卷齐全；Error 0 / Missing character 0 / 缺字框 0 / 空白页 0；列内相位左 +0.45mm / 右 +0.40mm。

## 重编方法

```bash
"C:/Users/Administrator/.workbuddy/binaries/python/envs/default/Scripts/python.exe" 生成脚本/compile_tongjian.py
```

需本机安装 XeLaTeX、`zhvt-classic.cls`（随本仓库 `模板/` 提供）、GenRyuMin2TW 字体及 Python 依赖 `pymupdf`、`pypdf`；底本 `C:/git/core-books/杂史/通鉴纪事本末.txt` 不入库（版权口径），换机重编需自备底本放入该路径。

## 底本与版权

- 《通鉴纪事本末》原文属公有领域；仓库源码与成品 PDF 以 CC BY-NC-SA 4.0 授权发布，详见 [LICENSE](LICENSE)。
- `zhvt-classic.cls` 版权归原作者所有，按其自有声明授权。
- 底本 `.txt` 一律不入库。
