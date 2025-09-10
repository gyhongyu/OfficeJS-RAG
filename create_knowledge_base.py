# -*- coding: utf-8 -*-
"""
文件名: create_knowledge_base.py
作者: Gemini
创建日期: 2025-09-10
修改日期: 2025-09-10
描述: 解析Office JS API的YML文档，创建并填充一个干净的ChromaDB向量知识库。
"""

import os
import re
import json
import yaml
import requests
from tqdm import tqdm
import chromadb
from pathlib import Path

# --- 1. 配置 (Configuration) ---
# 设置文档的根目录
DOCS_PATH = Path("./official_docs/excel_1_1/excel")
# 中间件，保存解析后的文本
EXTRACTED_DATA_FILE = Path("./extracted_data.json")
# ChromaDB服务器的地址和端口
CHROMA_HOST = "localhost"
CHROMA_PORT = 8013
# ChromaDB集合的名称
CHROMA_COLLECTION_NAME = "office_js_api"
# Ollama API的地址
OLLAMA_API_URL = "http://localhost:11434/api/embeddings"
# 使用的嵌入模型
OLLAMA_EMBED_MODEL = "bge-m3:latest"
# 批处理大小，一次性向ChromaDB添加多少条数据
BATCH_SIZE = 50

def parse_and_format_yml(file_path: Path) -> dict | None:
    """
    解析单个YML文件，提取关键信息，并格式化为单行文本。
    同时返回API名称和文件路径作为元数据。
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 移除YML文件顶部的注释头
        content = re.sub(r'^###.*\n', '', content)
        data = yaml.safe_load(content)

        if not data or 'name' not in data:
            return None

        api_name = data.get('name', 'N/A')
        summary = (data.get('summary', '') or '').replace('\n', ' ').strip()
        properties_list = [prop.get('name', '') for prop in data.get('properties', []) if prop.get('name')]
        all_properties_str = ",".join(properties_list)

        methods_list = []
        for method in data.get('methods', []):
            method_name = method.get('fullName', method.get('name', ''))
            method_summary = re.sub(r'\s+', ' ', (method.get('summary', '') or '')).strip()
            if method_name:
                methods_list.append(f"{method_name}:-{method_summary}")
        all_methods_str = "; ".join(methods_list)
        
        knowledge_text = (
            f"API Name: {api_name}. "
            f"Summary: {summary}. "
            f"Properties: [{all_properties_str}]. "
            f"Methods: [{all_methods_str}]."
        )
        
        return {
            "text": knowledge_text,
            "metadata": {
                "api_name": api_name,
                "source_file": str(file_path)
            }
        }
    except Exception as e:
        print(f"  - Error parsing {file_path.name}: {e}")
        return None

def extract_all_documents():
    """
    遍历文档目录，解析所有YML文件，并将结果保存到JSON文件中。
    """
    if EXTRACTED_DATA_FILE.exists():
        print(f"'{EXTRACTED_DATA_FILE}' 已存在。跳过提取步骤。")
        with open(EXTRACTED_DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)

    print(f"从 '{DOCS_PATH}' 开始提取文档...")
    all_files = list(DOCS_PATH.glob("*.yml"))
    extracted_data = []
    for file_path in tqdm(all_files, desc="解析YML文件"):
        parsed_data = parse_and_format_yml(file_path)
        if parsed_data:
            extracted_data.append(parsed_data)
            
    with open(EXTRACTED_DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(extracted_data, f, indent=2, ensure_ascii=False)
        
    print(f"提取完成。 {len(extracted_data)} 个文档已保存至 '{EXTRACTED_DATA_FILE}'.")
    return extracted_data

def get_ollama_embedding(text: str) -> list[float]:
    """
    调用Ollama API为单段文本生成嵌入向量。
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


def build_vector_database(documents: list[dict]):
    """
    连接到ChromaDB服务器，清空旧集合，为文档生成嵌入向量并构建新的数据库集合。
    """
    print("正在初始化 ChromaDB 客户端...")
    try:
        client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
        # 检查与服务器的连接
        client.heartbeat() 
        print(f"成功连接到 ChromaDB 服务器 at {CHROMA_HOST}:{CHROMA_PORT}")
    except Exception as e:
        print(f"\n错误: 无法连接到 ChromaDB 服务器 at {CHROMA_HOST}:{CHROMA_PORT}")
        print("请确保ChromaDB服务正在另一个终端中运行。")
        print(f"启动命令参考: chroma run --path ./office_js_kb --port {CHROMA_PORT}")
        print(f"原始错误: {e}")
        return

    # --- 清空旧数据 ---
    try:
        print(f"正在检查并删除旧的集合 '{CHROMA_COLLECTION_NAME}'...")
        client.delete_collection(name=CHROMA_COLLECTION_NAME)
        print(f"旧集合 '{CHROMA_COLLECTION_NAME}' 已成功删除。")
    except Exception:
        # 如果集合不存在，会抛出异常，这是预期的，所以静默处理
        print(f"旧集合 '{CHROMA_COLLECTION_NAME}' 不存在，无需删除。")

    # --- 创建新集合 ---
    print(f"正在创建新的集合 '{CHROMA_COLLECTION_NAME}'...")
    collection = client.get_or_create_collection(name=CHROMA_COLLECTION_NAME)
    
    print("正在生成嵌入向量并索引文档...")
    for i in tqdm(range(0, len(documents), BATCH_SIZE), desc="索引批处理"):
        batch = documents[i:i + BATCH_SIZE]
        
        texts = [doc["text"] for doc in batch]
        metadatas = [doc["metadata"] for doc in batch]
        ids = [doc["metadata"]["source_file"] for doc in batch]

        # 在这个新的、干净的集合中，我们不需要检查ID是否存在
        embeddings = [get_ollama_embedding(text) for text in tqdm(texts, desc="生成嵌入向量", leave=False)]
        
        collection.add(
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
            ids=ids
        )
    
    print("\n向量数据库构建完成!")
    print(f"集合 '{CHROMA_COLLECTION_NAME}' 中的文档总数: {collection.count()}")

if __name__ == "__main__":
    all_docs = extract_all_documents()
    if all_docs:
        build_vector_database(all_docs)
    else:
        print("没有提取到任何文档。进程中止。")
