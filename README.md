# 光伏资料问答 PV Paper QA

一个基于中文 Markdown 笔记的光伏资料检索工具。输入问题即可看到匹配段落、文件名和小节标题。配置支持 Chat Completions 的模型服务后，可在同一条命令中生成带段落编号的回答。

## 快速运行

需要 Python 3.10 或更高版本，仅使用标准库。解压或克隆项目后，在项目目录运行以下命令。

```powershell
python -X utf8 pvqa.py "晴空指数是什么" --top-k 1
python -X utf8 pvqa.py "巴斯克芝士蛋糕怎么做"
python -X utf8 evaluate.py
python -X utf8 -m unittest discover -s tests -v
```

第一条命令显示以下出处和对应原文，第二条返回“资料不足，未找到相关段落。”

```text
[1] clear-sky.md · 晴空指数的计算与解释
```

也可以用 `--notes` 指定其他 UTF-8 Markdown 目录。每篇笔记用一级标题作为文档名，二级标题划分段落。内置笔记是教学示例，相关外部资料在笔记中链接。

## 生成带引用的回答

在 PowerShell 当前会话设置模型服务地址、模型和密钥。以下地址是 OpenAI 的接口示例，模型名称请填账户可用的模型。

```powershell
$env:PVQA_API_URL = "https://api.openai.com/v1/chat/completions"
$env:PVQA_MODEL = Read-Host "输入模型名称"
$env:PVQA_API_KEY = [System.Net.NetworkCredential]::new("", (Read-Host "输入 API 密钥" -AsSecureString)).Password
python -X utf8 pvqa.py "晴空指数是什么" --answer
```

程序从环境变量读取配置。`.env.example` 可用来查看变量名。启用 `--answer` 时，问题和检索到的段落会发送给所配置的模型服务。回答中的编号对应随后打印的原文。模型调用失败时，终端仍会列出原文，便于核对。接口字段见 [Chat Completions 文档](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create)。

## 检索方法和演示结果

1. 按 Markdown 二级标题将笔记拆成可引用的小节。
2. 将连续中文拆成相邻的两个字，保留英文单词和缩写。用词项稀有程度给匹配项加权，并提高标题匹配的权重。
3. 词项匹配不足时返回“资料不足”。生成模式会检查回答是否引用了实际检索结果中的编号，引用是否支持结论仍可对照原文判读。

内置演示集有 10 道题。本地运行 `python -X utf8 evaluate.py` 的结果如下。

| 指标 | 演示结果 |
| --- | ---: |
| 首条结果来自预期文件 | 8/8 |
| 前三条结果包含预期文件 | 8/8 |
| 对无关问题返回资料不足 | 2/2 |

这些问题用于演示和回归检查。评估按文件核对检索结果，尚未衡量真实用户问题的覆盖率或生成答案的准确率。词汇差异很大的同义问题可能检索不到，例如将“晴空指数”只描述成“实际值跟理论最大值的比例”。

## 代码入口

| 路径 | 内容 |
| --- | --- |
| `pvqa.py` | Markdown 分段、词项检索、命令行入口 |
| `chat_api.py` | 可选的模型调用与引用编号检查 |
| `notes/` | 5 篇光伏笔记 |
| `examples/questions.json` | 可读的演示评估集 |
| `evaluate.py` | 检索评估命令 |
