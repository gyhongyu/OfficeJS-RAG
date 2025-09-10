# -*- coding: utf-8 -*-
"""
文件名: query_knowledge_base.py
作者: Gemini
创建日期: 2025-09-10
修改日期: 2025-09-10
描述: 查询本地Office JS API RAG知识库，验证其有效性。
"""

import requests
import chromadb
from pathlib import Path

# --- 1. 配置 (与创建脚本保持一致) ---
# ChromaDB服务器的地址和端口
CHROMA_HOST = "localhost"
CHROMA_PORT = 8013
# ChromaDB集合的名称
CHROMA_COLLECTION_NAME = "office_js_api"
# Ollama API的地址
OLLAMA_API_URL = "http://localhost:11434/api/embeddings"
# 使用的嵌入模型
OLLAMA_EMBED_MODEL = "bge-m3:latest"

def get_ollama_embedding(text: str) -> list[float]:
    """
    调用Ollama API为查询文本生成嵌入向量。
    """
    try:
        response = requests.post(
            OLLAMA_API_URL,
            json={"model": OLLAMA_EMBED_MODEL, "prompt": text}
        )
        response.raise_for_status()
        return response.json()["embedding"]
    except requests.exceptions.RequestException as e:
        print(f"\n错误: 无法连接到 Ollama API at {OLLAMA_API_URL}")
        print("请确保 Ollama 服务正在运行，并且 bge-m3 模型已下载。")
        raise e

def query_vector_db(query_text: str, n_results: int = 5):
    """
    查询向量数据库并返回最相关的结果。
    """
    print(f"\n正在查询: '{query_text}'")
    
    try:
        client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
        client.heartbeat()
    except Exception as e:
        print(f"\n错误: 无法连接到 ChromaDB 服务器 at {CHROMA_HOST}:{CHROMA_PORT}")
        print("请确保ChromaDB服务正在另一个终端中运行。")
        print(f"原始错误: {e}")
        return
        
    collection = client.get_collection(name=CHROMA_COLLECTION_NAME)

    query_embedding = get_ollama_embedding(query_text)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results
    )
    
    print("\n找到最相关的API文档如下:\n")
    for i, (doc, dist, meta) in enumerate(zip(results['documents'][0], results['distances'][0], results['metadatas'][0])):
        print(f"--- 结果 {i+1} (相似度距离: {dist:.4f}) ---")
        print(f"    API 名称: {meta['api_name']}")
        print(f"    源文件: {meta['source_file']}")
        print(f"    内容预览: {doc[:250]}...")
        print("-" * (17 + len(str(i+1))))
        
if __name__ == "__main__":
    test_query_1 = "how to delete a column from a table"
    query_vector_db(test_query_1)

    test_query_2 = "get the value of a single cell"
    query_vector_db(test_query_2)
    
    test_query_3 = "change chart title"
    query_vector_db(test_query_3)
