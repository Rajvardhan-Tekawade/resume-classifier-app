"""
PDF Processing Utilities
Enhanced PDF text extraction with multiple fallback methods
"""

import logging
import re
from typing import Optional, List, Dict
from pathlib import Path

# PDF processing libraries with fallback options
try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False

try:
    import PyPDF2
    PYPDF2_AVAILABLE = True
except ImportError:
    PYPDF2_AVAILABLE = False

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False

logger = logging.getLogger(__name__)

class PDFProcessor:
    """
    Enhanced PDF processor with multiple extraction methods and validation
    """
    
    def __init__(self):
        """Initialize PDF processor with available libraries"""
        self.available_methods = []
        
        if PDFPLUMBER_AVAILABLE:
            self.available_methods.append('pdfplumber')
        if PYPDF2_AVAILABLE:
            self.available_methods.append('pypdf2')
        if PYMUPDF_AVAILABLE:
            self.available_methods.append('pymupdf')
        
        if not self.available_methods:
            raise ImportError(
                "No PDF processing libraries available. "
                "Please install at least one: pdfplumber, PyPDF2, or PyMuPDF"
            )
        
        logger.info(f"PDF processor initialized with methods: {self.available_methods}")
    
    def extract_text(self, pdf_path: str, method: str = 'auto') -> str:
        """
        Extract text from PDF using specified method or auto-selection
        
        Args:
            pdf_path: Path to PDF file
            method: Extraction method ('auto', 'pdfplumber', 'pypdf2', 'pymupdf')
            
        Returns:
            Extracted text string
            
        Raises:
            FileNotFoundError: If PDF file doesn't exist
            ValueError: If no text could be extracted
            Exception: For other processing errors
        """
        if not Path(pdf_path).exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        if method == 'auto':
            # Try methods in order of preference
            for method_name in ['pdfplumber', 'pymupdf', 'pypdf2']:
                if method_name in self.available_methods:
                    try:
                        text = self._extract_with_method(pdf_path, method_name)
                        if self._validate_extracted_text(text):
                            logger.info(f"Successfully extracted text using {method_name}")
                            return text
                    except Exception as e:
                        logger.warning(f"Method {method_name} failed: {e}")
                        continue
            
            # If all methods fail
            raise ValueError("Failed to extract readable text from PDF with any available method")
        else:
            # Use specific method
            if method not in self.available_methods:
                raise ValueError(f"Method {method} not available. Available: {self.available_methods}")
            
            text = self._extract_with_method(pdf_path, method)
            if not self._validate_extracted_text(text):
                raise ValueError(f"No readable text extracted using {method}")
            
            return text
    
    def _extract_with_method(self, pdf_path: str, method: str) -> str:
        """Extract text using specific method"""
        if method == 'pdfplumber':
            return self._extract_with_pdfplumber(pdf_path)
        elif method == 'pypdf2':
            return self._extract_with_pypdf2(pdf_path)
        elif method == 'pymupdf':
            return self._extract_with_pymupdf(pdf_path)
        else:
            raise ValueError(f"Unknown extraction method: {method}")
    
    def _extract_with_pdfplumber(self, pdf_path: str) -> str:
        """Extract text using pdfplumber"""
        if not PDFPLUMBER_AVAILABLE:
            raise ImportError("pdfplumber not available")
        
        text_parts = []
        
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages, 1):
                try:
                    page_text = page.extract_text()
                    if page_text:
                        # Clean up common extraction artifacts
                        page_text = self._clean_extraction_artifacts(page_text)
                        text_parts.append(page_text)
                        
                        # Also try to extract text from tables if present
                        tables = page.extract_tables()
                        for table in tables:
                            table_text = self._extract_table_text(table)
                            if table_text:
                                text_parts.append(table_text)
                
                except Exception as e:
                    logger.warning(f"Error extracting from page {page_num}: {e}")
                    continue
        
        return '\n\n'.join(text_parts)
    
    def _extract_with_pypdf2(self, pdf_path: str) -> str:
        """Extract text using PyPDF2"""
        if not PYPDF2_AVAILABLE:
            raise ImportError("PyPDF2 not available")
        
        text_parts = []
        
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            
            for page_num, page in enumerate(pdf_reader.pages, 1):
                try:
                    page_text = page.extract_text()
                    if page_text:
                        page_text = self._clean_extraction_artifacts(page_text)
                        text_parts.append(page_text)
                
                except Exception as e:
                    logger.warning(f"Error extracting from page {page_num}: {e}")
                    continue
        
        return '\n\n'.join(text_parts)
    
    def _extract_with_pymupdf(self, pdf_path: str) -> str:
        """Extract text using PyMuPDF"""
        if not PYMUPDF_AVAILABLE:
            raise ImportError("PyMuPDF not available")
        
        text_parts = []
        
        doc = fitz.open(pdf_path)
        
        for page_num in range(len(doc)):
            try:
                page = doc.load_page(page_num)
                page_text = page.get_text()
                
                if page_text:
                    page_text = self._clean_extraction_artifacts(page_text)
                    text_parts.append(page_text)
            
            except Exception as e:
                logger.warning(f"Error extracting from page {page_num + 1}: {e}")
                continue
        
        doc.close()
        return '\n\n'.join(text_parts)
    
    def _extract_table_text(self, table: List[List]) -> str:
        """Extract text from table data"""
        if not table:
            return ""
        
        table_text = []
        for row in table:
            if row:
                row_text = ' | '.join([str(cell) if cell else '' for cell in row])
                if row_text.strip():
                    table_text.append(row_text)
        
        return '\n'.join(table_text)
    
    def _clean_extraction_artifacts(self, text: str) -> str:
        """Clean common PDF extraction artifacts"""
        if not text:
            return ""
        
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove page breaks and form feeds
        text = re.sub(r'[\f\v\r]+', '\n', text)
        
        # Fix common character encoding issues
        text = text.replace('\u2019', "'")  # Right single quotation mark
        text = text.replace('\u2018', "'")  # Left single quotation mark
        text = text.replace('\u201c', '"')  # Left double quotation mark
        text = text.replace('\u201d', '"')  # Right double quotation mark
        text = text.replace('\u2013', '-')  # En dash
        text = text.replace('\u2014', '-')  # Em dash
        text = text.replace('\u2022', '•')  # Bullet point
        
        # Remove excessive newlines
        text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
        
        return text.strip()
    
    def _validate_extracted_text(self, text: str) -> bool:
        """Validate that extracted text contains meaningful content"""
        if not text or not text.strip():
            return False
        
        # Check for minimum text length
        if len(text.strip()) < 50:
            return False
        
        # Check for reasonable ratio of alphanumeric characters
        alphanumeric_chars = sum(1 for c in text if c.isalnum())
        total_chars = len(text.replace(' ', '').replace('\n', ''))
        
        if total_chars == 0:
            return False
        
        alphanumeric_ratio = alphanumeric_chars / total_chars
        if alphanumeric_ratio < 0.5:  # At least 50% should be alphanumeric
            return False
        
        # Check for common resume keywords (basic validation)
        resume_indicators = [
            'experience', 'education', 'skills', 'work', 'job', 'position',
            'university', 'college', 'degree', 'bachelor', 'master',
            'email', 'phone', 'address', 'linkedin', 'github',
            'project', 'achievement', 'responsibility', 'team', 'manage'
        ]
        
        text_lower = text.lower()
        found_indicators = sum(1 for indicator in resume_indicators if indicator in text_lower)
        
        # Should have at least 3 resume-related terms
        if found_indicators < 3:
            logger.warning("Extracted text doesn't appear to be a resume")
            return False
        
        logger.info(f"Text validation passed: {len(text)} chars, {found_indicators} resume indicators")
        return True
    
    def get_pdf_info(self, pdf_path: str) -> Dict:
        """Get basic information about the PDF"""
        if not Path(pdf_path).exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        info = {
            'file_size': Path(pdf_path).stat().st_size,
            'pages': 0,
            'method_used': None,
            'extraction_success': False
        }
        
        # Try to get page count
        for method in self.available_methods:
            try:
                if method == 'pdfplumber' and PDFPLUMBER_AVAILABLE:
                    with pdfplumber.open(pdf_path) as pdf:
                        info['pages'] = len(pdf.pages)
                        break
                elif method == 'pypdf2' and PYPDF2_AVAILABLE:
                    with open(pdf_path, 'rb') as file:
                        pdf_reader = PyPDF2.PdfReader(file)
                        info['pages'] = len(pdf_reader.pages)
                        break
                elif method == 'pymupdf' and PYMUPDF_AVAILABLE:
                    doc = fitz.open(pdf_path)
                    info['pages'] = len(doc)
                    doc.close()
                    break
            except Exception as e:
                logger.warning(f"Error getting PDF info with {method}: {e}")
                continue
        
        return info