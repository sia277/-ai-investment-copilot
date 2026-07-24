# AI 投研 Copilot

一款基于 RAG（检索增强生成）的投研辅助工具，帮助研究员和投资经理快速理解研报、财报和公告，自动生成摘要、提取关键信息和财务数据校验。
在线体验：https://ai-investment-copilot-axdeqneyx8ixmhwmpw4x8k.streamlit.app/
## 背景

在投研工作中，研究员每天需要阅读大量研报、财报和公告。材料信息密度高、篇幅长，快速提炼核心观点和数据是刚需。

本产品通过 RAG 技术，让用户上传文档后自动生成结构化摘要，支持按维度提取重点（财务指标、管理讨论、风险因素），并对财务数据进行合理性校验。

## 目标用户

- 研究员
- 投资经理
- 金融分析人员

## 核心功能

- **文档摘要**：一键生成核心观点、关键数据、风险提示
- **重点提取**：按维度提取财务指标、管理层讨论、风险因素
- **智能问答**：基于已加载文档回答问题，附引用来源
- **金融逻辑校验**：自动检查毛利率、资产负债率等数据的合理性

## 技术栈

- **语言**：Python 3.10+
- **Web 框架**：Streamlit
- **模型**：DeepSeek API
- **检索方式**：关键词匹配
- **数据校验**：正则表达式 + 逻辑规则

## 快速开始

### 环境要求
- Python 3.10+
- pip

### 安装依赖

```bash
pip install streamlit requests
```

### 配置 API Key

打开 `streamlit_app.py`，将 `DEEPSEEK_API_KEY` 替换为你的 DeepSeek API Key。

### 运行

```bash
cd AI投研Copilot
streamlit run streamlit_app.py
```

### 使用示例

1. 启动后浏览器自动打开 http://localhost:8501
2. 点击「生成摘要」自动输出文档核心信息
3. 点击「财务指标」「管理层讨论」「风险因素」提取专项信息
4. 在输入框提问，例如：
   - "绿的谐波2025年营收和净利润是多少？"
   - "这篇研报的核心观点是什么？"
   - "有哪些推荐的公司？"

## 项目结构

```
AI投研Copilot/
  streamlit_app.py      # Web 主程序
  requirements.txt      # 依赖清单
  data/
    sample_report.txt            # 人形机器人产业链研报
    sample_financials.txt        # 绿的谐波财报摘要
```

## 免责声明

本产品生成的内容仅供参考，不构成投资建议。所有结论请结合专业判断确认。
