"""
Text Cleaning Utilities
Enhanced text preprocessing for resume classification
"""

import re
import string
import logging
from typing import List, Optional, Set, Dict
from collections import Counter

# NLTK imports with fallback
try:
    import nltk
    from nltk.corpus import stopwords
    from nltk.tokenize import word_tokenize
    from nltk.stem import PorterStemmer, WordNetLemmatizer
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False

logger = logging.getLogger(__name__)

class TextCleaner:
    """
    Enhanced text cleaner with multiple preprocessing options
    """
    
    def __init__(self, use_nltk: bool = True):
        """
        Initialize text cleaner
        
        Args:
            use_nltk: Whether to use NLTK features (requires NLTK installation)
        """
        self.use_nltk = use_nltk and NLTK_AVAILABLE
        self.stop_words = set()
        self.stemmer = None
        self.lemmatizer = None
        
        if self.use_nltk:
            self._initialize_nltk_components()
        else:
            # Fallback stop words if NLTK not available
            self.stop_words = self._get_basic_stop_words()
        
        # Common resume sections and patterns
        self.resume_sections = {
            'contact_info': [
                'email', 'phone', 'address', 'linkedin', 'github',
                'portfolio', 'website', 'mobile', 'tel', 'mail'
            ],
            'sections': [
                'experience', 'education', 'skills', 'projects', 'achievements',
                'certifications', 'awards', 'publications', 'languages',
                'interests', 'hobbies', 'references', 'objective', 'summary'
            ],
            'job_titles': [
                'developer', 'engineer', 'analyst', 'manager', 'specialist',
                'coordinator', 'assistant', 'lead', 'senior', 'junior',
                'intern', 'consultant', 'architect', 'designer'
            ]
        }
        
        logger.info(f"Text cleaner initialized with NLTK: {self.use_nltk}")
    
    def _initialize_nltk_components(self):
        """Initialize NLTK components with error handling"""
        try:
            # Download required NLTK data
            nltk_data_items = [
                'stopwords',
                'punkt',
                'wordnet',
                'averaged_perceptron_tagger'
            ]
            
            for item in nltk_data_items:
                try:
                    nltk.data.find(f'tokenizers/{item}') if item == 'punkt' else nltk.data.find(f'corpora/{item}')
                except LookupError:
                    logger.info(f"Downloading NLTK data: {item}")
                    nltk.download(item, quiet=True)
            
            # Initialize NLTK components
            self.stop_words = set(stopwords.words('english'))
            self.stemmer = PorterStemmer()
            self.lemmatizer = WordNetLemmatizer()
            
            logger.info("NLTK components initialized successfully")
            
        except Exception as e:
            logger.warning(f"Error initializing NLTK components: {e}")
            self.use_nltk = False
            self.stop_words = self._get_basic_stop_words()
    
    def _get_basic_stop_words(self) -> Set[str]:
        """Get basic stop words without NLTK"""
        return {
            'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'for', 'from',
            'has', 'he', 'in', 'is', 'it', 'its', 'of', 'on', 'that', 'the',
            'to', 'was', 'will', 'with', 'i', 'me', 'my', 'myself', 'we', 'our',
            'ours', 'ourselves', 'you', 'your', 'yours', 'yourself', 'yourselves',
            'he', 'him', 'his', 'himself', 'she', 'her', 'hers', 'herself',
            'it', 'its', 'itself', 'they', 'them', 'their', 'theirs', 'themselves'
        }
    
    def clean_resume_text(self, text: str, level: str = 'standard') -> str:
        """
        Clean resume text with different levels of processing
        
        Args:
            text: Raw text to clean
            level: Cleaning level ('basic', 'standard', 'aggressive')
            
        Returns:
            Cleaned text
        """
        if not text or not isinstance(text, str):
            return ""
        
        # Basic cleaning (always applied)
        cleaned_text = self._basic_clean(text)
        
        if level in ['standard', 'aggressive']:
            cleaned_text = self._standard_clean(cleaned_text)
        
        if level == 'aggressive':
            cleaned_text = self._aggressive_clean(cleaned_text)
        
        return cleaned_text
    
    def _basic_clean(self, text: str) -> str:
        """Basic text cleaning"""
        # Remove null bytes and control characters
        text = text.replace('\x00', '').replace('\ufffd', '')
        text = ''.join(char for char in text if ord(char) >= 32 or char in '\n\t\r')
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        return text
    
    def _standard_clean(self, text: str) -> str:
        """Standard text cleaning"""
        # Remove URLs
        text = re.sub(r'https?://\S+|www\.\S+', '', text)
        
        # Remove email addresses (but keep the domain info)
        text = re.sub(r'\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Z|a-z]{2,})\b', 
                     r'email_at_\1', text)
        
        # Remove phone numbers but keep the format info
        phone_patterns = [
            r'\b\d{3}-\d{3}-\d{4}\b',  # XXX-XXX-XXXX
            r'\b\(\d{3}\)\s*\d{3}-\d{4}\b',  # (XXX) XXX-XXXX
            r'\b\d{3}\.\d{3}\.\d{4}\b',  # XXX.XXX.XXXX
            r'\b\+\d{1,3}\s*\d{3,4}\s*\d{3,4}\s*\d{3,4}\b'  # International
        ]
        
        for pattern in phone_patterns:
            text = re.sub(pattern, 'phone_number', text)
        
        # Clean up extra punctuation
        text = re.sub(r'[^\w\s\-\.\,\;\:\!\?\(\)]', ' ', text)
        
        # Remove excessive punctuation
        text = re.sub(r'[\.\,\;\:\!\?]{2,}', '.', text)
        
        # Normalize spacing around punctuation
        text = re.sub(r'\s*([^\w\s])\s*', r' \1 ', text)
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip()
    
    def _aggressive_clean(self, text: str) -> str:
        """Aggressive text cleaning for ML preprocessing"""
        # Convert to lowercase
        text = text.lower()
        
        # Remove all punctuation
        text = text.translate(str.maketrans('', '', string.punctuation))
        
        # Remove numbers (but keep version numbers and years in context)
        text = re.sub(r'\b\d{4,}\b', '', text)  # Remove long numbers
        text = re.sub(r'\b\d{1,2}\b(?!\s*(years?|months?))', '', text)  # Keep years/months
        
        # Remove stop words
        if self.use_nltk:
            tokens = word_tokenize(text)
            tokens = [token for token in tokens if token not in self.stop_words]
            text = ' '.join(tokens)
        else:
            words = text.split()
            words = [word for word in words if word not in self.stop_words]
            text = ' '.join(words)
        
        # Remove short words (less than 3 characters)
        words = text.split()
        words = [word for word in words if len(word) >= 3]
        text = ' '.join(words)
        
        return text.strip()
    
    def extract_skills(self, text: str) -> List[str]:
        """Extract potential skills from text"""
        # Common technical skills patterns
        skill_patterns = {
            'programming_languages': [
                'python', 'java', 'javascript', 'c++', 'c#', 'php', 'ruby', 'go',
                'swift', 'kotlin', 'scala', 'r', 'matlab', 'perl', 'rust'
            ],
            'frameworks': [
                'react', 'angular', 'vue', 'django', 'flask', 'spring', 'express',
                'laravel', 'rails', 'tensorflow', 'pytorch', 'keras'
            ],
            'databases': [
                'mysql', 'postgresql', 'mongodb', 'sqlite', 'oracle', 'sql server',
                'redis', 'cassandra', 'elasticsearch'
            ],
            'tools': [
                'git', 'docker', 'kubernetes', 'jenkins', 'ansible', 'terraform',
                'aws', 'azure', 'gcp', 'linux', 'windows', 'macos'
            ],
            'soft_skills': [
                'leadership', 'communication', 'teamwork', 'problem solving',
                'project management', 'analytical', 'creative', 'adaptable'
            ]
        }
        
        text_lower = text.lower()
        found_skills = []
        
        for category, skills in skill_patterns.items():
            for skill in skills:
                if skill in text_lower:
                    found_skills.append(skill)
        
        # Remove duplicates while preserving order
        return list(dict.fromkeys(found_skills))
    
    def extract_education(self, text: str) -> List[str]:
        """Extract education information"""
        education_patterns = [
            r'\b(bachelor|master|phd|doctorate|diploma|certificate)[\s\w]*(?:in|of)[\s\w]+',
            r'\b(b\.?[as]\.?|m\.?[as]\.?|ph\.?d\.?|mba)\b[\s\w]*',
            r'\buniversity\s+of\s+\w+',
            r'\w+\s+university',
            r'\w+\s+college',
            r'\w+\s+institute'
        ]
        
        education_info = []
        text_lower = text.lower()
        
        for pattern in education_patterns:
            matches = re.findall(pattern, text_lower, re.IGNORECASE)
            education_info.extend(matches)
        
        return list(set(education_info))
    
    def get_text_statistics(self, text: str) -> Dict:
        """Get statistics about the text"""
        if not text:
            return {}
        
        words = text.split()
        word_count = len(words)
        char_count = len(text)
        
        # Count different types of content
        email_count = len(re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text))
        phone_count = len(re.findall(r'\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b', text))
        url_count = len(re.findall(r'https?://\S+|www\.\S+', text))
        
        # Estimate reading level (simple approximation)
        sentences = len(re.findall(r'[.!?]+', text))
        avg_words_per_sentence = word_count / max(sentences, 1)
        
        return {
            'word_count': word_count,
            'char_count': char_count,
            'sentence_count': sentences,
            'avg_words_per_sentence': round(avg_words_per_sentence, 2),
            'email_count': email_count,
            'phone_count': phone_count,
            'url_count': url_count,
            'unique_words': len(set(word.lower() for word in words))
        }
    
    def is_resume_text(self, text: str) -> bool:
        """Check if text appears to be from a resume"""
        if not text or len(text.strip()) < 100:
            return False
        
        text_lower = text.lower()
        
        # Check for resume indicators
        resume_indicators = 0
        
        # Contact information
        if any(indicator in text_lower for indicator in self.resume_sections['contact_info']):
            resume_indicators += 1
        
        # Resume sections
        section_count = sum(1 for section in self.resume_sections['sections'] 
                          if section in text_lower)
        if section_count >= 2:
            resume_indicators += 1
        
        # Job titles or professional terms
        if any(title in text_lower for title in self.resume_sections['job_titles']):
            resume_indicators += 1
        
        # Education indicators
        education_keywords = ['university', 'college', 'degree', 'bachelor', 'master', 'phd']
        if any(keyword in text_lower for keyword in education_keywords):
            resume_indicators += 1
        
        # Professional experience indicators
        experience_keywords = ['worked', 'experience', 'responsible', 'managed', 'developed', 'achieved']
        if any(keyword in text_lower for keyword in experience_keywords):
            resume_indicators += 1
        
        # Should have at least 3 resume indicators
        return resume_indicators >= 3
    
    def preprocess_for_classification(self, text: str) -> str:
        """Preprocess text specifically for ML classification"""
        # Use standard cleaning first
        cleaned_text = self.clean_resume_text(text, level='standard')
        
        # Additional preprocessing for classification
        # Keep important resume terms but clean noise
        text_lower = cleaned_text.lower()
        
        # Normalize common variations
        normalizations = {
            r'\bc\+\+': 'cplusplus',
            r'\bc#': 'csharp',
            r'\bf#': 'fsharp',
            r'\bnode\.js': 'nodejs',
            r'\breact\.js': 'reactjs',
            r'\bvue\.js': 'vuejs',
            r'\bangular\.js': 'angularjs',
        }
        
        for pattern, replacement in normalizations.items():
            text_lower = re.sub(pattern, replacement, text_lower)
        
        # Remove excessive whitespace
        text_lower = re.sub(r'\s+', ' ', text_lower).strip()
        
        return text_lower