"""
文件解析工具模块
支持从PDF和DOCX文件中提取文本内容
"""

import io
from typing import Optional
from loguru import logger


class DocumentParser:
    """文档解析器"""
    
    def __init__(self):
        self._pdf_available = False
        self._docx_available = False
        
        # 尝试导入PDF解析库
        try:
            import PyPDF2
            self._pdf_available = True
            logger.info("PyPDF2 library available for PDF parsing")
        except ImportError:
            try:
                import pdfplumber
                self._pdf_available = True
                logger.info("pdfplumber library available for PDF parsing")
            except ImportError:
                logger.warning("No PDF parsing library available (PyPDF2 or pdfplumber)")
        
        # 尝试导入DOCX解析库
        try:
            import docx
            self._docx_available = True
            logger.info("python-docx library available for DOCX parsing")
        except ImportError:
            logger.warning("python-docx library not available")
    
    async def extract_text_from_pdf(self, content: bytes) -> str:
        """从PDF文件中提取文本"""
        if not self._pdf_available:
            raise RuntimeError("PDF解析库未安装，请安装 PyPDF2 或 pdfplumber")
        
        try:
            # 优先使用 pdfplumber（更好的文本提取质量）
            try:
                import pdfplumber
                return await self._extract_with_pdfplumber(content)
            except ImportError:
                pass
            
            # 回退到 PyPDF2
            try:
                import PyPDF2
                return await self._extract_with_pypdf2(content)
            except ImportError:
                pass
            
            raise RuntimeError("没有可用的PDF解析库")
            
        except Exception as e:
            logger.error(f"PDF文本提取失败: {e}")
            raise RuntimeError(f"PDF文件解析失败: {str(e)}")
    
    async def _extract_with_pdfplumber(self, content: bytes) -> str:
        """使用pdfplumber提取PDF文本"""
        import pdfplumber
        
        text_parts = []
        
        try:
            with pdfplumber.open(io.BytesIO(content)) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    try:
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(page_text.strip())
                        logger.debug(f"Extracted text from PDF page {page_num}")
                    except Exception as e:
                        logger.warning(f"Failed to extract text from PDF page {page_num}: {e}")
                        continue
        
        except Exception as e:
            logger.error(f"pdfplumber extraction failed: {e}")
            raise
        
        if not text_parts:
            raise RuntimeError("PDF文件中没有找到可提取的文本内容")
        
        full_text = "\n\n".join(text_parts)
        logger.info(f"Successfully extracted {len(full_text)} characters from PDF")
        
        return full_text
    
    async def _extract_with_pypdf2(self, content: bytes) -> str:
        """使用PyPDF2提取PDF文本"""
        import PyPDF2
        
        text_parts = []
        
        try:
            pdf_reader = PyPDF2.PdfReader(io.BytesIO(content))
            
            for page_num, page in enumerate(pdf_reader.pages, 1):
                try:
                    page_text = page.extract_text()
                    if page_text and page_text.strip():
                        text_parts.append(page_text.strip())
                    logger.debug(f"Extracted text from PDF page {page_num}")
                except Exception as e:
                    logger.warning(f"Failed to extract text from PDF page {page_num}: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"PyPDF2 extraction failed: {e}")
            raise
        
        if not text_parts:
            raise RuntimeError("PDF文件中没有找到可提取的文本内容")
        
        full_text = "\n\n".join(text_parts)
        logger.info(f"Successfully extracted {len(full_text)} characters from PDF using PyPDF2")
        
        return full_text
    
    async def extract_text_from_docx(self, content: bytes) -> str:
        """从DOCX文件中提取文本"""
        if not self._docx_available:
            raise RuntimeError("DOCX解析库未安装，请安装 python-docx")
        
        try:
            import docx
            
            # 创建文档对象
            doc = docx.Document(io.BytesIO(content))
            
            text_parts = []
            
            # 提取段落文本
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text.strip())
            
            # 提取表格文本
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text.strip())
                    if row_text:
                        text_parts.append(" | ".join(row_text))
            
            if not text_parts:
                raise RuntimeError("DOCX文件中没有找到可提取的文本内容")
            
            full_text = "\n".join(text_parts)
            logger.info(f"Successfully extracted {len(full_text)} characters from DOCX")
            
            return full_text
            
        except Exception as e:
            logger.error(f"DOCX文本提取失败: {e}")
            raise RuntimeError(f"DOCX文件解析失败: {str(e)}")
    
    async def extract_text_from_doc(self, content: bytes) -> str:
        """从DOC文件中提取文本"""
        # DOC格式比较复杂，需要特殊的库
        try:
            import textract
            
            # 使用textract提取文本（需要额外依赖）
            text = textract.process(content, extension='doc').decode('utf-8')
            
            if not text or not text.strip():
                raise RuntimeError("DOC文件中没有找到可提取的文本内容")
            
            logger.info(f"Successfully extracted {len(text)} characters from DOC")
            return text.strip()
            
        except ImportError:
            logger.warning("textract library not available for DOC parsing")
            raise RuntimeError("DOC格式解析需要安装 textract 库")
        
        except Exception as e:
            logger.error(f"DOC文本提取失败: {e}")
            raise RuntimeError(f"DOC文件解析失败: {str(e)}")
    
    def get_supported_formats(self) -> dict:
        """获取支持的文件格式"""
        return {
            "pdf": self._pdf_available,
            "docx": self._docx_available,
            "doc": False  # DOC格式需要额外配置
        }
    
    def is_format_supported(self, file_extension: str) -> bool:
        """检查文件格式是否支持"""
        formats = self.get_supported_formats()
        return formats.get(file_extension.lower(), False)


# 全局文档解析器实例
document_parser = DocumentParser()