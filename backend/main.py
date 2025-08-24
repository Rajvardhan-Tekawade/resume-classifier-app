# backend/main.py
"""
FastAPI Backend for Resume Classification and Job Search
"""

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
import tempfile
from typing import Optional, List
import logging

from backend.services.classification_service import ResumeClassificationService
from backend.services.enhanced_job_search_service import EnhancedJobSearchService
from backend.config import settings


# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Resume Classification & Job Search API",
    description="Upload resume, get category prediction and relevant job listings",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files and templates
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")
templates = Jinja2Templates(directory="frontend/templates")

# Initialize services
try:
    classification_service = ResumeClassificationService(
        model_path=settings.MODEL_PATH,
        vectorizer_path=settings.VECTORIZER_PATH,
        encoder_path=settings.ENCODER_PATH
    )
    job_search_service = EnhancedJobSearchService(gemini_api_key=settings.GEMINI_API_KEY)
    logger.info("Services initialized successfully")
except Exception as e:
    logger.error(f"Error initializing services: {e}")
    raise

# Pydantic models for API responses
class ClassificationResult(BaseModel):
    category: str
    confidence: Optional[float]
    all_categories: List[str]

class JobListing(BaseModel):
    title: str
    company: str
    location: str
    url: str
    description: str
    source: str

class ProcessingResult(BaseModel):
    success: bool
    classification: Optional[ClassificationResult] = None
    job_listings: Optional[List[JobListing]] = None
    ai_recommendations: Optional[str] = None
    error: Optional[str] = None

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Serve the main application page"""
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/api/classify-resume", response_model=ProcessingResult)
async def classify_resume(
    file: UploadFile = File(...),
    location: Optional[str] = Form(""),
    additional_skills: Optional[str] = Form("")
):
    """
    Main endpoint to process resume upload, classify it, and return job listings
    """
    try:
        # Validate file type
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are supported")
        
        # Create temporary file to store upload
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        try:
            # Extract text from PDF
            logger.info(f"Processing file: {file.filename}")
            resume_text = classification_service.extract_text_from_pdf(temp_file_path)
            
            if not resume_text.strip():
                raise HTTPException(status_code=400, detail="Could not extract text from PDF")
            
            # Classify resume
            classification_result = classification_service.classify_resume(resume_text)
            logger.info(f"Classification result: {classification_result['category']}")
            
            # Search for jobs using enhanced service
            job_listings = await job_search_service.search_jobs_live(
                category=classification_result['category'],
                location=location or "",
                max_results=15
            )
            
            # Generate AI recommendations
            ai_recommendations = await job_search_service.generate_recommendations(
                category=classification_result['category'],
                location=location or "",
                skills=additional_skills or ""
            )
            
            return ProcessingResult(
                success=True,
                classification=ClassificationResult(**classification_result),
                job_listings=[JobListing(**job) for job in job_listings],
                ai_recommendations=ai_recommendations
            )
            
        finally:
            # Clean up temporary file
            os.unlink(temp_file_path)
            
    except Exception as e:
        logger.error(f"Error processing resume: {str(e)}")
        return ProcessingResult(
            success=False,
            error=str(e)
        )

@app.get("/api/categories")
async def get_categories():
    """Get all available job categories"""
    try:
        categories = classification_service.get_all_categories()
        return {"categories": categories}
    except Exception as e:
        logger.error(f"Error getting categories: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/search-jobs")
async def search_jobs_by_category(
    category: str = Form(...),
    location: Optional[str] = Form(""),
    max_results: Optional[int] = Form(10)
):
    """Search jobs by category without resume upload"""
    try:
        job_listings = await job_search_service.search_jobs_live(
            category=category,
            location=location,
            max_results=max_results
        )
        
        return {
            "success": True,
            "job_listings": job_listings
        }
        
    except Exception as e:
        logger.error(f"Error searching jobs: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "models_loaded": classification_service.is_ready(),
        "services": ["classification", "job_search"]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)

# Add these endpoints to your main.py file

@app.get("/api/debug/service-info")
async def get_service_info():
    """Debug endpoint to check service status"""
    try:
        classification_info = classification_service.get_service_info()
        
        # Test job search service
        job_search_info = {
            'gemini_configured': bool(job_search_service.gemini_api_key),
            'scraping_available': job_search_service.scraping_available,
            'webdriver_ready': job_search_service.driver is not None,
            'job_sites_count': len(job_search_service.job_sites)
        }
        
        return {
            "classification_service": classification_info,
            "job_search_service": job_search_info,
            "overall_status": "operational" if classification_service.is_ready() else "issues_detected"
        }
        
    except Exception as e:
        logger.error(f"Error in service info: {str(e)}")
        return {"error": str(e)}

@app.post("/api/debug/test-classification")
async def test_classification(
    file: UploadFile = File(...),
    debug: bool = Form(False)
):
    """Debug endpoint to test just the classification part"""
    try:
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are supported")
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        try:
            # Extract text
            logger.info(f"Debug: Processing file {file.filename}")
            resume_text = classification_service.extract_text_from_pdf(temp_file_path)
            
            if debug:
                logger.info(f"Debug: Extracted text length: {len(resume_text)}")
                logger.info(f"Debug: First 200 chars: {resume_text[:200]}")
            
            # Classify
            classification_result = classification_service.classify_resume(resume_text)
            
            response = {
                "success": True,
                "filename": file.filename,
                "text_length": len(resume_text),
                "classification": classification_result
            }
            
            if debug:
                response["text_preview"] = resume_text[:500]
            
            return response
            
        finally:
            os.unlink(temp_file_path)
            
    except Exception as e:
        logger.error(f"Debug classification error: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/debug/test-job-search")
async def test_job_search(
    category: str = Form(...),
    location: str = Form(""),
    max_results: int = Form(5)
):
    """Debug endpoint to test just the job search part"""
    try:
        logger.info(f"Debug: Testing job search for category: {category}")
        
        # Test job search
        job_listings = await job_search_service.search_jobs_live(
            category=category,
            location=location,
            max_results=max_results
        )
        
        logger.info(f"Debug: Found {len(job_listings)} job listings")
        
        # Test AI recommendations
        try:
            ai_recommendations = await job_search_service.generate_recommendations(
                category=category,
                location=location
            )
            recommendations_success = True
        except Exception as e:
            logger.error(f"Debug: AI recommendations failed: {e}")
            ai_recommendations = f"AI recommendations failed: {str(e)}"
            recommendations_success = False
        
        return {
            "success": True,
            "category": category,
            "location": location,
            "job_listings_count": len(job_listings),
            "job_listings": job_listings,
            "ai_recommendations_success": recommendations_success,
            "ai_recommendations": ai_recommendations
        }
        
    except Exception as e:
        logger.error(f"Debug job search error: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }

@app.get("/api/debug/logs")
async def get_recent_logs():
    """Get recent log entries for debugging"""
    # This is a simple implementation - you might want to use a proper log handler
    try:
        # Return some system info instead of logs for security
        import sys
        import platform
        
        return {
            "system_info": {
                "python_version": sys.version,
                "platform": platform.platform(),
                "working_directory": os.getcwd()
            },
            "service_status": {
                "classification_ready": classification_service.is_ready(),
                "available_categories": classification_service.get_all_categories()
            }
        }
    except Exception as e:
        return {"error": str(e)}
    
# Add this route to your main.py file (after the home route)

@app.get("/debug", response_class=HTMLResponse)
async def debug_page(request: Request):
    """Serve the debug page"""
    return templates.TemplateResponse("debug.html", {"request": request})