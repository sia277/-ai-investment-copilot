"""
AI 投研 Copilot V1.0
Day21 - 研报/财报智能问答助手

功能：
1. 上传研报/财报/公告，自动生成摘要
2. 基于文档的问答检索
3. 关键信息提取（财务指标、管理讨论、风险因素）
4. 金融逻辑校验
"""

import streamlit as st
import os
import requests
import glob

# ===== API Key =====
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", st.secrets.get("DEEPSEEK_API_KEY", "") if hasattr(st, "secrets") else "")


# ===== 文档加载 =====
def load_documents(data_dir="data"):
    files = glob.glob(os.path.join(data_dir, "*.txt"))
    documents = []
    for file_path in files:
        file_name = os.path.basename(file_path)
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        documents.append((file_name, content))
    return documents


def chunk_documents(documents, chunk_size=400):
    all_chunks = []
    chunk_id = 0
    for file_name, content in documents:
        paragraphs = content.strip().split('\n\n')
        current = ""
        for para in paragraphs:
            if len(current) + len(para) < chunk_size:
                current += para + "\n"
            else:
                if current.strip():
                    all_chunks.append((chunk_id, file_name, current.strip()))
                    chunk_id += 1
                current = para + "\n"
        if current.strip():
            all_chunks.append((chunk_id, file_name, current.strip()))
            chunk_id += 1
    return all_chunks


def chunk_text_from_bytes(text, file_name, chunk_size=400):
    chunks = []
    paragraphs = text.strip().split('\n\n')
    current = ""
    chunk_id = 0
    for para in paragraphs:
        if len(current) + len(para) < chunk_size:
            current += para + "\n"
        else:
            if current.strip():
                chunks.append((chunk_id, file_name, current.strip()))
                chunk_id += 1
            current = para + "\n"
    if current.strip():
        chunks.append((chunk_id, file_name, current.strip()))
    return chunks


# ===== 检索 =====
def search_relevant(question, chunks):
    stop_words = {'的', '了', '是', '在', '有', '和', '就', '不', '都', '也',
                  '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看',
                  '自己', '这', '他', '她', '它', '们', '那', '什么', '怎么',
                  '吗', '啊', '呢', '吧', '让', '被', '把', '从', '为', '以',
                  '向', '与', '对', '但', '而', '或', '及', '比', '等'}
    words = [w for w in question if w not in stop_words and w.strip()]
    scores = []
    for chunk_id, file_name, text in chunks:
        score = sum(1 for w in words if w in text)
        if score > 0:
            scores.append((score, chunk_id, file_name, text))
    scores.sort(reverse=True, key=lambda x: x[0])
    return [(file_name, text) for score, chunk_id, file_name, text in scores[:5]]


# ===== 调用 API =====
def call_deepseek(prompt):
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "deepseek-v4-flash",
        "messages": [
            {"role": "system", "content": "你是一名专业的买方研究员。回答问题时要严谨、基于事实，严格依据提供的资料，不要杜撰信息。对财务数据要进行合理性校验。"},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.2
    }
    try:
        response = requests.post(
            "https://api.deepseek.com/v1/chat/completions",
            headers=headers, json=data, timeout=30
        )
        result = response.json()
        if 'choices' not in result:
            return f"API 异常：{result.get('error', {}).get('message', '未知错误')}"
        return result['choices'][0]['message']['content']
    except Exception as e:
        return f"API 调用失败：{str(e)}"


# ===== 金融逻辑校验 =====
def validate_financial_data(text):
    """
    对模型输出做基本的金融逻辑校验。
    返回 (校验通过?, 校验信息列表)
    """
    checks = []
    import re

    # 校验1：毛利率应在 0-100% 之间
    gross_margins = re.findall(r'毛利率[约达为]?(\d+\.?\d*)%', text)
    for gm in gross_margins:
        val = float(gm)
        if val < 0 or val > 100:
            checks.append(f"⚠️ 毛利率 {val}% 超出合理范围（0-100%）")

    # 校验2：资产负债率应在 0-100% 之间
    debt_ratios = re.findall(r'资产负债率[约达为]?(\d+\.?\d*)%', text)
    for dr in debt_ratios:
        val = float(dr)
        if val < 0 or val > 100:
            checks.append(f"⚠️ 资产负债率 {val}% 超出合理范围（0-100%）")

    # 校验3：营收和利润不能同时为负且数值异常
    revenues = re.findall(r'营收[约达为]?负?(\d+\.?\d*)亿', text)
    profits = re.findall(r'净利润[约达为]?负?(\d+\.?\d*)亿', text)
    for r, p in zip(revenues, profits):
        if abs(float(p)) > abs(float(r)):
            checks.append(f"⚠️ 净利润 |{p}亿| 超过营收 |{r}亿|，请核实")

    if not checks:
        checks.append("✅ 数据校验通过，未发现明显异常")

    return checks


# ===== 文档摘要生成 =====
def generate_summary(chunks):
    all_text = "\n\n".join([text for _, _, text in chunks])
    prompt = f"""
根据以下资料，生成一份结构化的文档摘要。不要杜撰资料中没有的信息。

资料：
{all_text}

请按以下格式输出：

## 文档摘要

**核心观点**（2-3句话）

**关键数据**（列表）
- 数据1：
- 数据2：

**风险提示**（列表，若有）

**主要结论**
"""
    return call_deepseek(prompt)


# ===== 重点提取 =====
def extract_key_points(chunks, focus):
    """按维度提取重点"""
    all_text = "\n\n".join([text for _, _, text in chunks])

    prompts = {
        "财务指标": "从以下资料中提取所有关键财务指标（营收、净利润、毛利率、增长率等），以列表形式输出，不要杜撰。",
        "管理层讨论": "从以下资料中提取管理层对经营情况的核心讨论要点，以列表形式输出，不要杜撰。",
        "风险因素": "从以下资料中提取所有风险因素和风险提示，以列表形式输出，不要杜撰。",
    }

    instruction = prompts.get(focus, f"从以下资料中提取与「{focus}」相关的信息，以列表形式输出。")

    prompt = f"""
{instruction}

资料：
{all_text}

要求：严格基于资料，每条信息标注来源文件。如果资料中没有相关信息，请明确说明。
"""
    return call_deepseek(prompt)


# ===== RAG 问答 =====
def rag_query(question, chunks):
    results = search_relevant(question, chunks)
    if not results:
        return "资料中未找到相关信息。", []

    context_lines = []
    for file_name, text in results:
        context_lines.append(f"[来源：{file_name}]\n{text}")
    context = "\n\n---\n\n".join(context_lines)

    prompt = f"""
请根据以下资料回答问题。

资料：
{context}

问题：{question}

要求：
1. 严格基于资料回答，不要添加资料中没有的信息
2. 如果涉及财务数据，注意数据合理性
3. 查不到就说"资料中未提及"
"""

    answer = call_deepseek(prompt)

    seen = set()
    sources = []
    for fn, txt in results:
        if fn not in seen:
            sources.append(fn)
            seen.add(fn)
    return answer, sources


# ===== Streamlit 页面 =====
st.set_page_config(page_title="AI 投研 Copilot", layout="wide")

st.title("📈 AI 投研 Copilot")
st.markdown("上传研报 / 财报 / 公告，AI 帮你快速理解、摘要、问答。")

# 初始化 session state
if "chunks" not in st.session_state:
    docs = load_documents("data")
    st.session_state.chunks = chunk_documents(docs)
    st.session_state.file_names = [fn for fn, _ in docs]
    st.session_state.messages = []
    st.session_state.summary = None
    st.session_state.key_points = {}

# ===== 侧边栏 =====
with st.sidebar:
    st.header("📂 文档管理")

    with st.expander("已加载的文档", expanded=True):
        for fn in st.session_state.file_names:
            icon = "📄"
            st.write(f"{icon} {fn}")

    uploaded_file = st.file_uploader("上传 .txt 文件", type=["txt"])
    if uploaded_file:
        text = uploaded_file.read().decode("utf-8")
        name = uploaded_file.name
        new_chunks = chunk_text_from_bytes(text, name)
        st.session_state.chunks.extend(new_chunks)
        st.session_state.file_names.append(name)
        st.success(f"✅ {name} 已加载")
        st.session_state.summary = None  # 新文档加入后重置摘要
        st.rerun()

    st.divider()

    # 一键摘要
    if st.button("📝 生成摘要", use_container_width=True):
        with st.spinner("正在生成摘要..."):
            st.session_state.summary = generate_summary(st.session_state.chunks)
        st.rerun()

    st.divider()
    st.markdown("**🔍 重点提取**")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("💰 财务指标", use_container_width=True):
            with st.spinner("提取中..."):
                st.session_state.key_points["财务指标"] = extract_key_points(
                    st.session_state.chunks, "财务指标")
    with col2:
        if st.button("📢 管理层讨论", use_container_width=True):
            with st.spinner("提取中..."):
                st.session_state.key_points["管理层讨论"] = extract_key_points(
                    st.session_state.chunks, "管理层讨论")
    if st.button("⚠️ 风险因素", use_container_width=True):
        with st.spinner("提取中..."):
            st.session_state.key_points["风险因素"] = extract_key_points(
                st.session_state.chunks, "风险因素")

    if st.button("🗑️ 清空对话", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# ===== 显示摘要 =====
if st.session_state.summary:
    with st.container():
        st.subheader("📋 文档摘要")
        st.markdown(st.session_state.summary)

        # 金融逻辑校验
        with st.expander("🔎 数据校验"):
            checks = validate_financial_data(st.session_state.summary)
            for c in checks:
                st.markdown(c)
        st.divider()

# ===== 显示重点提取结果 =====
for topic, content in st.session_state.key_points.items():
    if content:
        with st.expander(f"📌 {topic}", expanded=True):
            st.markdown(content)
            # 对提取结果做校验
            checks = validate_financial_data(content)
            for c in checks:
                st.caption(c)

# ===== 问答区域 =====
st.subheader("💬 投研问答")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            st.caption(f"📚 来源：{'、'.join(msg['sources'])}")
        if msg.get("validation"):
            with st.expander("🔎 数据校验"):
                for c in msg["validation"]:
                    st.caption(c)

question = st.chat_input("输入问题，AI 将基于已加载的资料回答...")

if question:
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.status("🔍 正在检索...", expanded=False) as status:
            answer, sources = rag_query(question, st.session_state.chunks)
            status.update(label="✅ 回答完成", state="complete")

        st.markdown(answer)

        # 金融逻辑校验
        validation_checks = validate_financial_data(answer)
        with st.expander("🔎 数据校验"):
            for c in validation_checks:
                st.caption(c)

        if sources:
            st.caption(f"📚 来源：{'、'.join(sources)}")

    st.session_state.messages.append({
        "role": "user", "content": question
    })
    st.session_state.messages.append({
        "role": "assistant", "content": answer,
        "sources": sources, "validation": validation_checks
    })

    if len(st.session_state.messages) > 20:
        st.session_state.messages = st.session_state.messages[-20:]

# ===== 底部 =====
with st.expander("💡 使用说明"):
    st.markdown("""
    **功能说明：**
    - 📝 生成摘要：一键生成文档核心观点、关键数据、风险提示
    - 💰 财务指标：自动提取营收、净利润、毛利率等关键财务数据
    - 📢 管理层讨论：提取管理层对经营的讨论要点
    - ⚠️ 风险因素：汇总文档中提及的所有风险
    - 🔎 数据校验：自动检查财务数据的合理性

    **示例问题：**
    - 绿的谐波2025年营收和净利润是多少？
    - 这个人形机器人报告的核心观点是什么？
    - 有哪些推荐的公司？
    - 主要风险有哪些？
    """)

st.caption("⚠️ 本产品生成的内容仅供参考，不构成投资建议。所有结论请结合专业判断确认。")
