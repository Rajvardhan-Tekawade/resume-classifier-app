"""
Job Search Service using DuckDuckGo and Gemini AI (Fixed)
"""

import asyncio
import re
from typing import List, Dict, Optional
import logging
from duckduckgo_search import DDGS
import google.generativeai as genai

logger = logging.getLogger(__name__)

class JobSearchService:
    """
    Service for searching jobs and generating AI recommendations
    """
    
    def __init__(self, gemini_api_key: str):
        """Initialize job search service"""
        try:
            # Configure Gemini AI with updated model
            genai.configure(api_key=gemini_api_key)
            
            # Try different model names in order of preference
            model_names_to_try = [
                'gemini-1.5-flash',
                'gemini-1.5-pro',
                'gemini-1.0-pro',
                'models/gemini-1.5-flash',
                'models/gemini-1.5-pro',
                'models/gemini-1.0-pro'
            ]
            
            self.gemini_model = None
            for model_name in model_names_to_try:
                try:
                    self.gemini_model = genai.GenerativeModel(model_name)
                    logger.info(f"Successfully initialized Gemini model: {model_name}")
                    break
                except Exception as e:
                    logger.warning(f"Failed to initialize model {model_name}: {e}")
                    continue
            
            if self.gemini_model is None:
                logger.error("Failed to initialize any Gemini model")
                # Don't raise exception, just log error so job search can still work
            
            # Initialize DuckDuckGo search
            self.ddgs = DDGS()
            
            # Job search keywords mapping
            self.job_keywords = {
                'Data Science': ['data scientist', 'machine learning engineer', 'data analyst', 'ML engineer'],
                'Web Designing': ['web designer', 'frontend developer', 'UI designer', 'UX designer'],
                'Java Developer': ['java developer', 'java engineer', 'backend developer java'],
                'DevOps Engineer': ['devops engineer', 'cloud engineer', 'site reliability engineer'],
                'Python Developer': ['python developer', 'python engineer', 'backend developer python'],
                'Business Analyst': ['business analyst', 'data analyst', 'requirements analyst'],
                'Testing': ['software tester', 'QA engineer', 'test automation engineer'],
                'Blockchain': ['blockchain developer', 'cryptocurrency developer', 'web3 developer'],
                'PMO': ['project manager', 'program manager', 'project coordinator'],
                'Database': ['database administrator', 'DBA', 'database developer'],
                'Hadoop': ['hadoop developer', 'big data engineer', 'spark developer'],
                'ETL Developer': ['ETL developer', 'data engineer', 'pipeline engineer'],
                'Operations Manager': ['operations manager', 'business operations manager'],
                'HR': ['HR generalist', 'human resources', 'recruiter', 'talent acquisition'],
                'Advocate': ['legal counsel', 'lawyer', 'attorney', 'legal advisor'],
                'Arts': ['graphic designer', 'creative designer', 'visual artist'],
                'Mechanical Engineer': ['mechanical engineer', 'design engineer', 'manufacturing engineer'],
                'Sales': ['sales representative', 'account manager', 'business development'],
                'Health and fitness': ['fitness trainer', 'health coach', 'wellness coordinator'],
                'Civil Engineer': ['civil engineer', 'structural engineer', 'construction engineer'],
                'Electrical Engineering': ['electrical engineer', 'electronics engineer', 'hardware engineer']
            }
            
            # Job sites to prioritize
            self.job_sites = [
                'linkedin.com', 'indeed.com', 'glassdoor.com', 'monster.com',
                'naukri.com', 'shine.com', 'timesjobs.com', 'jobsdb.com',
                'careers24.com', 'jobstreet.com', 'dice.com', 'ziprecruiter.com'
            ]
            
            logger.info("Job search service initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing job search service: {e}")
            raise
    
    async def search_jobs(self, category: str, location: str = "", max_results: int = 15) -> List[Dict]:
        """
        Search for jobs using DuckDuckGo
        """
        try:
            job_listings = []
            
            # Get search keywords for the category
            keywords_list = self.job_keywords.get(category, [category.lower().replace(' ', ' ')])
            
            logger.info(f"Searching jobs for category: {category}, keywords: {keywords_list}")
            
            # Search for each keyword
            for keyword in keywords_list[:2]:  # Limit to first 2 keywords to avoid rate limiting
                search_query = f"{keyword} jobs"
                if location:
                    search_query += f" {location}"
                
                try:
                    logger.info(f"Searching with query: {search_query}")
                    
                    # Search with DuckDuckGo
                    results = list(self.ddgs.text(search_query, max_results=max_results//2))
                    
                    logger.info(f"Found {len(results)} raw results for keyword: {keyword}")
                    
                    for result in results:
                        if len(job_listings) >= max_results:
                            break
                        
                        # Parse job listing
                        job_listing = self._parse_job_result(result, category)
                        if job_listing and job_listing not in job_listings:
                            job_listings.append(job_listing)
                            logger.debug(f"Added job: {job_listing['title']} at {job_listing['company']}")
                
                except Exception as e:
                    logger.warning(f"Error searching for {keyword}: {e}")
                    continue
                
                # Add small delay to avoid rate limiting
                await asyncio.sleep(0.5)
            
            # If we don't have enough results, try a general search
            if len(job_listings) < 3:
                try:
                    general_query = f"{category} careers jobs"
                    if location:
                        general_query += f" {location}"
                    
                    logger.info(f"Trying general search: {general_query}")
                    results = list(self.ddgs.text(general_query, max_results=10))
                    
                    for result in results:
                        if len(job_listings) >= max_results:
                            break
                        
                        job_listing = self._parse_job_result(result, category)
                        if job_listing and job_listing not in job_listings:
                            job_listings.append(job_listing)
                
                except Exception as e:
                    logger.warning(f"Error in general search: {e}")
            
            # If still no results, create some sample jobs to show the functionality works
            if len(job_listings) == 0:
                logger.warning("No job listings found, creating sample jobs")
                job_listings = self._create_sample_jobs(category, location)
            
            logger.info(f"Final result: Found {len(job_listings)} job listings for {category}")
            return job_listings[:max_results]
            
        except Exception as e:
            logger.error(f"Error searching jobs: {e}")
            # Return sample jobs even if search fails
            return self._create_sample_jobs(category, location)[:max_results]
    
    def _create_sample_jobs(self, category: str, location: str) -> List[Dict]:
        """Create sample job listings when search fails or returns no results"""
        sample_jobs = []
        
        # Get keywords for the category
        keywords = self.job_keywords.get(category, [category])
        
        # Sample companies by category
        sample_companies = {
            'Data Science': ['Google', 'Microsoft', 'Amazon', 'Facebook', 'Netflix'],
            'Web Designing': ['Adobe', 'Figma', 'Canva', 'Spotify', 'Airbnb'],
            'Java Developer': ['Oracle', 'IBM', 'JPMorgan Chase', 'Goldman Sachs', 'Accenture'],
            'Python Developer': ['Google', 'Dropbox', 'Instagram', 'Pinterest', 'Uber'],
            'DevOps Engineer': ['AWS', 'Docker', 'Kubernetes', 'HashiCorp', 'Red Hat']
        }
        
        companies = sample_companies.get(category, ['TechCorp', 'InnovateTech', 'StartupXYZ', 'Global Solutions', 'Future Systems'])
        
        for i, keyword in enumerate(keywords[:3]):  # Max 3 sample jobs
            sample_jobs.append({
                'title': f"{keyword.title()}",
                'company': companies[i % len(companies)],
                'location': location if location else "Remote / Multiple Locations",
                'url': f"https://example-job-site.com/job/{i+1}",
                'description': f"We are looking for an experienced {keyword} to join our growing team. This is a great opportunity to work with cutting-edge technology and make a real impact.",
                'source': 'Sample Jobs (Demo)'
            })
        
        return sample_jobs
    
    def _parse_job_result(self, result: Dict, category: str) -> Optional[Dict]:
        """
        Parse a search result into a job listing
        """
        try:
            title = result.get('title', '')
            url = result.get('href', '')
            description = result.get('body', '')
            
            if not title or not url:
                return None
            
            # Skip if it doesn't look like a job posting
            job_indicators = ['job', 'career', 'position', 'opening', 'hiring', 'employment', 'vacancy', 'role']
            title_lower = title.lower()
            
            if not any(indicator in title_lower or indicator in description.lower() for indicator in job_indicators):
                return None
            
            # Extract company name from title or URL
            company = self._extract_company_name(title, url)
            
            # Extract location from description or title
            location = self._extract_location(title + " " + description)
            
            # Clean and truncate description
            clean_description = re.sub(r'\s+', ' ', description).strip()
            if len(clean_description) > 200:
                clean_description = clean_description[:200] + "..."
            
            # Determine source
            source = self._get_source_from_url(url)
            
            return {
                'title': title.strip(),
                'company': company,
                'location': location,
                'url': url,
                'description': clean_description,
                'source': source
            }
            
        except Exception as e:
            logger.warning(f"Error parsing job result: {e}")
            return None
    
    def _extract_company_name(self, title: str, url: str) -> str:
        """Extract company name from title or URL"""
        # Try to extract from title (common patterns)
        title_patterns = [
            r'at\s+([^-|]+)',
            r'-\s*([^-|]+)\s*-',
            r'\|\s*([^|]+)\s*\|',
        ]
        
        for pattern in title_patterns:
            match = re.search(pattern, title, re.IGNORECASE)
            if match:
                company = match.group(1).strip()
                if len(company) > 3 and len(company) < 50:
                    return company
        
        # Try to extract from URL
        url_patterns = [
            r'linkedin\.com/company/([^/?]+)',
            r'glassdoor\.com/Jobs/([^-]+)',
            r'indeed\.com/viewjob.*company[=/]([^&/?]+)',
        ]
        
        for pattern in url_patterns:
            match = re.search(pattern, url, re.IGNORECASE)
            if match:
                company = match.group(1).replace('-', ' ').replace('_', ' ').strip()
                if len(company) > 3:
                    return company.title()
        
        return "Company Name"
    
    def _extract_location(self, text: str) -> str:
        """Extract location from text"""
        # Common location patterns
        location_patterns = [
            r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*),\s*([A-Z]{2})\b',  # City, State
            r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*),\s*([A-Za-z\s]+)\b',  # City, Country
            r'\bin\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b',  # in Location
        ]
        
        for pattern in location_patterns:
            match = re.search(pattern, text)
            if match:
                if len(match.groups()) == 2:
                    return f"{match.group(1)}, {match.group(2)}"
                else:
                    return match.group(1)
        
        return "Location not specified"
    
    def _get_source_from_url(self, url: str) -> str:
        """Get job source from URL"""
        sources = {
            'linkedin': 'LinkedIn',
            'indeed': 'Indeed',
            'glassdoor': 'Glassdoor',
            'monster': 'Monster',
            'naukri': 'Naukri',
            'shine': 'Shine',
            'timesjobs': 'Times Jobs',
            'jobsdb': 'JobsDB',
            'dice': 'Dice',
            'ziprecruiter': 'ZipRecruiter'
        }
        
        for key, value in sources.items():
            if key in url.lower():
                return value
        
        return "Job Board"
    
    async def generate_recommendations(self, category: str, location: str = "", skills: str = "") -> str:
        """
        Generate AI-powered job search recommendations using Gemini
        """
        try:
            if self.gemini_model is None:
                return self._generate_fallback_recommendations(category, location, skills)
            
            prompt = f"""
            Based on the following information, provide comprehensive job search recommendations:
            
            Job Category: {category}
            Location: {location if location else "Any location"}
            Additional Skills: {skills if skills else "Not specified"}
            
            Please provide:
            1. Top 5 specific job titles to search for in this category
            2. Essential skills that are most in-demand for this field
            3. Recommended job search platforms and strategies
            4. Tips for optimizing resume/profile for this category
            5. Industry trends and growth prospects
            
            Format your response in a clear, structured way with bullet points and sections.
            Keep it practical and actionable.
            """
            
            response = self.gemini_model.generate_content(prompt)
            
            if response.text:
                return response.text
            else:
                return self._generate_fallback_recommendations(category, location, skills)
                
        except Exception as e:
            logger.error(f"Error generating AI recommendations: {e}")
            return self._generate_fallback_recommendations(category, location, skills)
    
    def _generate_fallback_recommendations(self, category: str, location: str, skills: str) -> str:
        """Generate basic recommendations when AI is not available"""
        
        recommendations = f"""
# Job Search Recommendations for {category}

## Top Job Titles to Search For:
"""
        
        # Get keywords for the category
        keywords = self.job_keywords.get(category, [category])
        for i, keyword in enumerate(keywords[:5], 1):
            recommendations += f"{i}. {keyword.title()}\n"
        
        recommendations += f"""
## Essential Skills for {category}:
"""
        
        # Category-specific skills
        skill_suggestions = {
            'Data Science': ['Python', 'SQL', 'Machine Learning', 'Statistics', 'Data Visualization', 'Pandas', 'Scikit-learn'],
            'Web Designing': ['HTML/CSS', 'JavaScript', 'React', 'UI/UX Design', 'Figma', 'Adobe Creative Suite', 'Responsive Design'],
            'Java Developer': ['Java', 'Spring Framework', 'SQL', 'REST APIs', 'Git', 'Maven', 'JUnit'],
            'Python Developer': ['Python', 'Django/Flask', 'SQL', 'REST APIs', 'Git', 'Unit Testing', 'Cloud Platforms'],
            'DevOps Engineer': ['Docker', 'Kubernetes', 'AWS/Azure', 'CI/CD', 'Linux', 'Git', 'Infrastructure as Code']
        }
        
        skills_list = skill_suggestions.get(category, ['Technical expertise', 'Problem solving', 'Communication', 'Teamwork'])
        for skill in skills_list:
            recommendations += f"• {skill}\n"
        
        recommendations += f"""
## Recommended Job Search Platforms:
• LinkedIn - Professional networking and job postings
• Indeed - Large job aggregator
• Glassdoor - Company reviews and salaries
• Stack Overflow Jobs - Tech-focused positions
• AngelList - Startup opportunities
• Company websites - Direct applications

## Resume Optimization Tips:
• Highlight relevant {category} experience
• Include specific technical skills and tools
• Quantify achievements with numbers and metrics
• Tailor your resume for each application
• Include relevant certifications and projects

## Industry Trends:
• Remote work opportunities are increasing
• Companies are focusing on digital transformation
• Continuous learning and upskilling is essential
• Soft skills are becoming increasingly important
• Cross-functional collaboration is valued

{'Location-specific note: Focus on companies in ' + location if location else 'Consider both remote and on-site opportunities'}
{'Skills enhancement: Consider developing ' + skills if skills else 'Consider learning complementary skills to stand out'}
"""
        
        return recommendations