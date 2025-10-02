"""文档处理工具"""

import re
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path

from app.core.config import settings
from app.models.schemas import DocumentMetadata


class DocumentProcessor:
    """文档处理器"""
    
    def __init__(self):
        self.chunk_size = settings.CHUNK_SIZE
        self.chunk_overlap = settings.CHUNK_OVERLAP
    
    def process_markdown_file(self, file_path: str) -> List[Dict[str, Any]]:
        """处理 Markdown 文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 提取元数据
            metadata = self._extract_markdown_metadata(content, file_path)
            
            # 按标题分割
            sections = self._split_by_headers(content)
            
            documents = []
            for i, section in enumerate(sections):
                if section.strip():
                    doc = {
                        "doc_id": f"{metadata['doc_id']}_section_{i}",
                        "content": section.strip(),
                        "source": metadata["source"],
                        "category": metadata["category"],
                        "title": metadata["title"],
                        "metadata": json.dumps({
                            "section_index": i,
                            "file_path": file_path,
                            "processed_at": datetime.now().isoformat()
                        })
                    }
                    documents.append(doc)
            
            return documents
            
        except Exception as e:
            raise Exception(f"Failed to process markdown file {file_path}: {str(e)}")
    
    def process_text_file(self, file_path: str) -> List[Dict[str, Any]]:
        """处理普通文本文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 提取元数据
            metadata = self._extract_text_metadata(content, file_path)
            
            # 分块
            chunks = self._chunk_text(content)
            
            documents = []
            for i, chunk in enumerate(chunks):
                if chunk.strip():
                    doc = {
                        "doc_id": f"{metadata['doc_id']}_chunk_{i}",
                        "content": chunk.strip(),
                        "source": metadata["source"],
                        "category": metadata["category"],
                        "title": metadata["title"],
                        "metadata": json.dumps({
                            "chunk_index": i,
                            "file_path": file_path,
                            "processed_at": datetime.now().isoformat()
                        })
                    }
                    documents.append(doc)
            
            return documents
            
        except Exception as e:
            raise Exception(f"Failed to process text file {file_path}: {str(e)}")
    
    def _extract_markdown_metadata(self, content: str, file_path: str) -> Dict[str, str]:
        """从 Markdown 提取元数据"""
        path_obj = Path(file_path)
        
        # 尝试提取 frontmatter
        title = path_obj.stem
        category = "documentation"
        
        # 检查是否有 YAML frontmatter
        if content.startswith('---'):
            try:
                end_pos = content.find('---', 3)
                if end_pos > 0:
                    frontmatter = content[3:end_pos]
                    # 简单解析 YAML (这里可以使用 PyYAML 库)
                    for line in frontmatter.split('\n'):
                        if ':' in line:
                            key, value = line.split(':', 1)
                            key = key.strip()
                            value = value.strip().strip('"\'')
                            if key == 'title':
                                title = value
                            elif key == 'category':
                                category = value
            except:
                pass
        
        # 如果没有 frontmatter，尝试提取第一个 H1 标题
        if title == path_obj.stem:
            h1_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
            if h1_match:
                title = h1_match.group(1).strip()
        
        # 根据文件路径推断类别
        if not category or category == "documentation":
            if "api" in file_path.lower():
                category = "api_reference"
            elif "tutorial" in file_path.lower():
                category = "tutorial"
            elif "guide" in file_path.lower():
                category = "guide"
            elif "example" in file_path.lower():
                category = "example"
        
        return {
            "doc_id": f"doc_{path_obj.stem}_{abs(hash(file_path)) % 100000}",
            "source": path_obj.name,
            "category": category,
            "title": title
        }
    
    def _extract_text_metadata(self, content: str, file_path: str) -> Dict[str, str]:
        """从文本文件提取元数据"""
        path_obj = Path(file_path)
        
        # 尝试从内容中提取标题
        title = path_obj.stem
        lines = content.split('\n')[:10]  # 只检查前10行
        
        for line in lines:
            line = line.strip()
            if line and not line.startswith('#'):
                # 如果是较短的行，可能是标题
                if len(line) < 100 and not line.endswith('.'):
                    title = line
                    break
        
        # 根据文件扩展名和路径推断类别
        category = "documentation"
        ext = path_obj.suffix.lower()
        
        if ext in ['.py', '.js', '.java', '.cpp', '.c', '.go', '.rs']:
            category = "code_example"
        elif ext in ['.json', '.yaml', '.yml', '.xml']:
            category = "configuration"
        elif "readme" in path_obj.name.lower():
            category = "readme"
        
        return {
            "doc_id": f"doc_{path_obj.stem}_{abs(hash(file_path)) % 100000}",
            "source": path_obj.name,
            "category": category,
            "title": title
        }
    
    def _split_by_headers(self, content: str) -> List[str]:
        """按 Markdown 标题分割内容"""
        # 匹配 Markdown 标题 (# ## ### 等)
        header_pattern = r'^(#{1,6})\s+(.+)$'
        
        sections = []
        current_section = []
        
        for line in content.split('\n'):
            if re.match(header_pattern, line):
                # 保存前一个 section
                if current_section:
                    sections.append('\n'.join(current_section))
                # 开始新的 section
                current_section = [line]
            else:
                current_section.append(line)
        
        # 添加最后一个 section
        if current_section:
            sections.append('\n'.join(current_section))
        
        return sections
    
    def _chunk_text(self, text: str) -> List[str]:
        """将文本分块"""
        if len(text) <= self.chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + self.chunk_size
            
            if end >= len(text):
                chunks.append(text[start:])
                break
            
            # 尝试在句子边界分割
            chunk = text[start:end]
            
            # 寻找句号、换行符等自然分割点
            split_points = [
                chunk.rfind('.'),
                chunk.rfind('\n'),
                chunk.rfind('!'),
                chunk.rfind('?'),
                chunk.rfind(';')
            ]
            
            best_split = max([p for p in split_points if p > self.chunk_size * 0.7])
            
            if best_split > 0:
                end = start + best_split + 1
                chunks.append(text[start:end])
                start = end - self.chunk_overlap
            else:
                # 在单词边界分割
                last_space = chunk.rfind(' ')
                if last_space > self.chunk_size * 0.7:
                    end = start + last_space
                    chunks.append(text[start:end])
                    start = end - self.chunk_overlap
                else:
                    chunks.append(chunk)
                    start = end - self.chunk_overlap
        
        return chunks
    
    def clean_text(self, text: str) -> str:
        """清理文本"""
        # 移除多余的空白字符
        text = re.sub(r'\s+', ' ', text)
        
        # 移除 Markdown 语法
        text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)  # 粗体
        text = re.sub(r'\*(.*?)\*', r'\1', text)      # 斜体
        text = re.sub(r'`(.*?)`', r'\1', text)        # 行内代码
        text = re.sub(r'^\s*#+\s*', '', text, flags=re.MULTILINE)  # 标题
        
        # 移除链接但保留文本
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
        
        return text.strip()


def batch_process_documents(directory_path: str) -> List[Dict[str, Any]]:
    """批量处理目录中的文档"""
    processor = DocumentProcessor()
    all_documents = []
    
    directory = Path(directory_path)
    if not directory.exists():
        raise Exception(f"Directory not found: {directory_path}")
    
    # 支持的文件类型
    supported_extensions = {'.md', '.txt', '.rst', '.py', '.js', '.java', '.cpp', '.c', '.go', '.rs'}
    
    for file_path in directory.rglob('*'):
        if file_path.is_file() and file_path.suffix.lower() in supported_extensions:
            try:
                if file_path.suffix.lower() == '.md':
                    docs = processor.process_markdown_file(str(file_path))
                else:
                    docs = processor.process_text_file(str(file_path))
                
                all_documents.extend(docs)
                print(f"Processed: {file_path} ({len(docs)} documents)")
                
            except Exception as e:
                print(f"Error processing {file_path}: {str(e)}")
    
    return all_documents