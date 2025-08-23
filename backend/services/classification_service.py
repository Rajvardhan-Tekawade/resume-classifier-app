"""
Resume Classification Service (Enhanced)
"""

import joblib
import logging
from typing import Dict, List, Optional
from pathlib import Path

from backend.utils.pdf_processor import PDFProcessor
from backend.utils.text_cleaner import TextCleaner

logger = logging.getLogger(__name__)

class ResumeClassificationService:
    """
    Enhanced service for classifying resumes using pre-trained ML models
    """
    
    def __init__(self, model_path: str, vectorizer_path: str, encoder_path: str):
        """Initialize the service with model components"""
        try:
            # Initialize utilities
            self.pdf_processor = PDFProcessor()
            self.text_cleaner = TextCleaner(use_nltk=True)
            
            # Validate model files exist
            if not Path(model_path).exists():
                raise FileNotFoundError(f"Model file not found: {model_path}")
            if not Path(vectorizer_path).exists():
                raise FileNotFoundError(f"Vectorizer file not found: {vectorizer_path}")
            if not Path(encoder_path).exists():
                raise FileNotFoundError(f"Encoder file not found: {encoder_path}")
            
            # Load model components
            self.model = joblib.load(model_path)
            self.tfidf_vectorizer = joblib.load(vectorizer_path)
            self.label_encoder = joblib.load(encoder_path)
            
            logger.info("Enhanced classification service initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing classification service: {e}")
            raise
    
    def is_ready(self) -> bool:
        """Check if the service is ready to make predictions"""
        return all([
            self.model is not None,
            self.tfidf_vectorizer is not None,
            self.label_encoder is not None,
            self.pdf_processor is not None,
            self.text_cleaner is not None
        ])
    
    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extract text from PDF file using enhanced processor"""
        try:
            logger.info(f"Extracting text from PDF: {pdf_path}")
            
            # Get PDF info for debugging
            pdf_info = self.pdf_processor.get_pdf_info(pdf_path)
            logger.info(f"PDF info: {pdf_info}")
            
            # Extract text using enhanced processor
            extracted_text = self.pdf_processor.extract_text(pdf_path, method='auto')
            
            # Validate that it's resume text
            if not self.text_cleaner.is_resume_text(extracted_text):
                logger.warning("Extracted text doesn't appear to be a resume")
            
            # Get text statistics
            text_stats = self.text_cleaner.get_text_statistics(extracted_text)
            logger.info(f"Extracted text stats: {text_stats}")
            
            return extracted_text
            
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {e}")
            raise
    
    def classify_resume(self, resume_text: str) -> Dict:
        """
        Classify resume text and return prediction with confidence
        """
        try:
            if not self.is_ready():
                raise ValueError("Service not properly initialized")
            
            logger.info(f"Starting classification of text ({len(resume_text)} chars)")
            
            # Preprocess text for classification
            cleaned_text = self.text_cleaner.preprocess_for_classification(resume_text)
            
            if not cleaned_text.strip():
                raise ValueError("Resume text is empty after preprocessing")
            
            logger.info(f"Text after preprocessing: {len(cleaned_text)} chars")
            
            # Vectorize the text
            text_tfidf = self.tfidf_vectorizer.transform([cleaned_text])
            
            # Make prediction
            predicted_encoded = self.model.predict(text_tfidf)[0]
            predicted_category = self.label_encoder.inverse_transform([predicted_encoded])[0]
            
            # Get confidence score if available
            confidence = None
            all_probabilities = None
            if hasattr(self.model, 'predict_proba'):
                probabilities = self.model.predict_proba(text_tfidf)[0]
                confidence = float(max(probabilities))
                
                # Get all category probabilities for debugging
                all_probabilities = {}
                for i, prob in enumerate(probabilities):
                    category = self.label_encoder.inverse_transform([i])[0]
                    all_probabilities[category] = float(prob)
            
            # Extract additional information
            extracted_skills = self.text_cleaner.extract_skills(resume_text)
            extracted_education = self.text_cleaner.extract_education(resume_text)
            
            result = {
                'category': predicted_category,
                'confidence': confidence,
                'all_categories': list(self.label_encoder.classes_),
                'extracted_skills': extracted_skills[:10],  # Limit to top 10
                'extracted_education': extracted_education[:5],  # Limit to top 5
                'all_probabilities': all_probabilities
            }
            
            logger.info(f"Classification completed: {predicted_category} (confidence: {confidence:.3f})")
            return result
            
        except Exception as e:
            logger.error(f"Error in classification: {e}")
            raise
    
    def get_all_categories(self) -> List[str]:
        """Get all available job categories"""
        try:
            return list(self.label_encoder.classes_)
        except Exception as e:
            logger.error(f"Error getting categories: {e}")
            return []
    
    def get_service_info(self) -> Dict:
        """Get information about the service and its components"""
        try:
            info = {
                'service_ready': self.is_ready(),
                'available_categories': len(self.get_all_categories()) if self.label_encoder else 0,
                'pdf_methods': self.pdf_processor.available_methods if self.pdf_processor else [],
                'nltk_available': self.text_cleaner.use_nltk if self.text_cleaner else False,
                'model_type': type(self.model).__name__ if self.model else None
            }
            
            if hasattr(self.tfidf_vectorizer, 'get_feature_names_out'):
                info['vocabulary_size'] = len(self.tfidf_vectorizer.get_feature_names_out())
            
            return info
        except Exception as e:
            logger.error(f"Error getting service info: {e}")
            return {'error': str(e)}