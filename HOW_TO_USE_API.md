# 快速上手：在你的项目中使用OfficeJS-RAG知识库

## 1. 概述

本指南将引导你如何在一个全新的项目中，连接并使用已经构建好的OfficeJS-RAG知识库。

目标是让你的应用程序能够：
1.  连接到正在运行的知识库服务。
2.  提交一个自然语言问题（例如：“如何给单元格上色？”）。
3.  从知识库中获取最相关的API文档片段。
4.  （可选）将这些信息喂给一个大型语言模型（LLM）来生成最终代码。

---

## 2. 环境准备 (Prerequisites)

在你的新项目中开始编码前，请确保你的本地环境满足以下条件：

1.  **知识库服务已启动**：
    *   回到 `C:\Program1\OfficeJS-RAG` 目录。
    *   双击运行 `start_db.bat` 文件。
    *   **必须保持这个黑色的命令窗口持续运行**，它为所有其他项目提供数据库服务。

2.  **Ollama服务已启动**：
    *   确保你本地的Ollama应用正在运行。
    *   并且已经通过 `ollama pull bge-m3:latest` 下载了所需的模型。

3.  **Python项目依赖**：
    *   在你的**新项目**的Python环境中，安装必要的库：
        ```bash
        pip install chromadb requests
        ```

---

## 3. 核心代码：如何连接和查询

这部分是关键。你**不需要**复制 `query_knowledge_base.py` 文件，而是应该将下面的核心逻辑和代码集成到你的新项目中。

以下是一个完整的Python示例，展示了如何连接、查询并获取结果：

```python
import chromadb
import requests

# --- 1. 配置：定义如何连接到知识库 ---
# 这些配置指向你正在运行的服务
CHROMA_HOST = "localhost"
CHROMA_PORT = 8013
CHROMA_COLLECTION_NAME = "office_js_api"
OLLAMA_API_URL = "http://localhost:11434/api/embeddings"
OLLAMA_EMBED_MODEL = "bge-m3:latest"


# --- 2. 辅助函数：用于为你的问题生成向量 ---
def get_embedding(text: str):
    """调用Ollama服务，将文本问题转换为向量。"""
    try:
        response = requests.post(
            OLLAMA_API_URL,
            json={"model": OLLAMA_EMBED_MODEL, "prompt": text}
        )
        response.raise_for_status()
        return response.json()["embedding"]
    except requests.exceptions.RequestException as e:
        print(f"Error: Could not connect to Ollama API at {OLLAMA_API_URL}")
        print("Please ensure Ollama is running and the model is available.")
        raise e


# --- 3. 主函数：执行查询并返回API文档 ---
def retrieve_api_docs(query_text: str, n_results: int = 3):
    """
    连接到ChromaDB，查询知识库，并返回最相关的API文档列表。
    """
    try:
        # 初始化ChromaDB客户端，指向正在运行的服务
        client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
        collection = client.get_collection(name=CHROMA_COLLECTION_NAME)
        
        # 1. 将你的文本问题向量化
        query_embedding = get_embedding(query_text)
        
        # 2. 在数据库中进行向量相似度查询
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results
        )
        
        # 3. 返回最相关的文档内容列表
        return results['documents'][0]
        
    except Exception as e:
        print(f"Error: Could not connect to or query ChromaDB at {CHROMA_HOST}:{CHROMA_PORT}")
        print("Please ensure the start_db.bat script is running in its own terminal.")
        raise e


# --- 4. 如何使用 ---
if __name__ == "__main__":
    user_question = "how to change chart title"
    
    print(f"正在为问题查询知识库: '{user_question}'")
    
    # 这就是你从知识库中检索到的、最相关的API信息
    retrieved_docs = retrieve_api_docs(user_question)
    
    print("\n--- 从知识库检索到的原始API文档 ---")
    for i, doc in enumerate(retrieved_docs):
        print(f"\n[相关文档 {i+1}]\n{doc}")
    print("\n------------------------------------")
    
    # 下一步，你可以将这些文档和原始问题一起交给LLM处理
    # (参考下一章节)

```

---

## 4. 后续步骤：将检索到的文档用于代码生成

现在你已经从知识库拿到了最相关的API文档（一个Python列表 `retrieved_docs`），你可以用它来构造一个高质量的LLM提示，让AI为你写代码。

### 构造LLM提示的示例

```
你是一位精通 Office.js 的专家级程序员。请根据下面提供的API文档上下文，为用户的请求编写一个完整的、可直接运行的 Office.js 代码片段。

**API文档上下文:**
---
[这里放入从 retrieve_api_docs 函数返回的文档内容]
---

**用户的请求:**
---
how to change chart title
---

**你的任务:**
---
根据以上信息，生成对应的 Office.js 代码。
```

将上面这个模板和 `retrieved_docs` 的内容结合，发送给LLM，就能得到准确的代码。

## 总结

*   知识库通过 `start_db.bat` **作为服务独立运行**。
*   任何新项目只需**使用本指南中的代码**即可连接和查询，**无需**复制数据库或 `query_knowledge_base.py` 文件。
*   你的新项目负责**查询**和**与LLM交互**，而知识库服务则专心负责**存储和检索**。
