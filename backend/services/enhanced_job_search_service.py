"""
Enhanced Job Search Service using Puppeteer for Live Web Scraping
"""
import tempfile
import asyncio
import re
import logging
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse
import json
import time
from datetime import datetime

# Note: For Windows, we'll use a different approach since Puppeteer is Node.js
# We'll use requests + BeautifulSoup for Python-based scraping

try:
    import requests
    from bs4 import BeautifulSoup
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from webdriver_manager.chrome import ChromeDriverManager
    SCRAPING_AVAILABLE = True
except ImportError:
    SCRAPING_AVAILABLE = False
    logging.warning("Selenium/BeautifulSoup not available. Install with: pip install selenium beautifulsoup4 webdriver-manager")

logger = logging.getLogger(__name__)

class EnhancedJobSearchService:
    """
    Enhanced job search service with live web scraping capabilities
    """
    
    def __init__(self, gemini_api_key: str = ""):
        """Initialize enhanced job search service"""
        self.gemini_api_key = gemini_api_key
        self.scraping_available = SCRAPING_AVAILABLE
        
        # Job sites configuration with updated selectors
        self.job_sites = {
            'linkedin': {
                'base_url': 'https://www.linkedin.com/jobs/search/',
                'search_params': ['keywords', 'location'],
                'selectors': {
                    'job_cards': '.job-search-card, .job-card-container, [data-job-id], .job-card, .job-search__result',
                    'title': '.job-search-card__title, .job-card-list__title, h3, .job-title, .job-card__title, .job-search__result__title',
                    'company': '.job-search-card__subtitle, .job-card-container__company-name, .company-name, .job-card__company, .job-search__result__company',
                    'location': '.job-search-card__location, .job-card-container__metadata-item, .job-location, .job-card__location, .job-search__result__location',
                    'description': '.job-search-card__description, .job-snippet, .job-description, .job-card__description, .job-search__result__description'
                }
            },
            'indeed': {
                'base_url': 'https://www.indeed.com/jobs',
                'search_params': ['q', 'l'],
                'selectors': {
                    'job_cards': '.job_seen_beacon, .tapItem, [data-jk], .job_seen_beacon, .jobsearch-ResultsList .job_seen_beacon',
                    'title': '.jobTitle, h2, .title, .job-title, .jobTitle a, .jobTitle span',
                    'company': '.companyName, .company, .companyLink, .company-name, .companyName a, .companyName span',
                    'location': '.companyLocation, .location, .locationText, .job-location, .companyLocation span',
                    'description': '.job-snippet, .job-description, .summary, .job-snippet span'
                }
            },
            'naukri': {
                'base_url': 'https://www.naukri.com/jobs-in-',
                'search_params': ['location', 'keyword'],
                'selectors': {
                    'job_cards': '.jobTuple, .job-card, .job-item, [data-job-id], .jobTuple, .tuple, .jobTupleHeader',
                    'title': '.title, h2, .job-title, .job-title-text, .title a, .title span, .jobTupleHeader a',
                    'company': '.companyInfo .company, .company-name, .company, .company-info, .companyInfo a, .companyInfo span',
                    'location': '.location, .job-location, .location-text, .job-location-text, .location span',
                    'description': '.job-desc, .job-description, .summary, .job-summary, .job-desc span'
                }
            }
        }
        
        # Initialize web driver if available
        self.driver = None
        if self.scraping_available:
            self._init_webdriver()
        
        logger.info(f"Enhanced job search service initialized. Scraping available: {self.scraping_available}")
    
    def _init_webdriver(self):
        """Initialize Chrome webdriver with headless options"""
        try:
            
            chrome_options = Options() 
                # Required flags to fix "DevToolsActivePort file doesn't exist"
            chrome_options.add_argument("--headless=new")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")

            # ✅ Fix for Windows headless: use temp user data + disable first run
            user_data_dir = tempfile.mkdtemp()
            chrome_options.add_argument(f"--user-data-dir={user_data_dir}")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_argument("--remote-debugging-port=9222")
            chrome_options.add_argument("--disable-software-rasterizer")
            chrome_options.add_argument("--disable-extensions")
            chrome_options.add_argument("--disable-background-networking")
            chrome_options.add_argument("--disable-sync")
            chrome_options.add_argument("--disable-translate")
            chrome_options.add_argument("--metrics-recording-only")
            chrome_options.add_argument("--safebrowsing-disable-auto-update")
            user_data_dir = tempfile.mkdtemp()
            chrome_options.add_argument(f"--user-data-dir={user_data_dir}")
            
            # Auto-download ChromeDriver
            service = Service(ChromeDriverManager(driver_version="140.0.7339.81").install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            logger.info("Chrome webdriver initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize webdriver: {e}")
            self.driver = None
            self.scraping_available = False
    
    async def search_jobs_live(self, category: str, location: str = "", max_results: int = 15) -> List[Dict]:
        """
        Search for jobs using live web scraping
        """
        if not self.scraping_available:
            logger.warning("Live scraping not available, falling back to demo jobs")
            return self._create_sample_jobs(category, location)
        
        try:
            job_listings = []
            
            # Search on multiple job sites
            sites_to_search = ['linkedin', 'indeed', 'naukri']
            
            for site in sites_to_search:
                if len(job_listings) >= max_results:
                    break
                
                try:
                    site_jobs = await self._scrape_job_site(site, category, location, max_results//len(sites_to_search))
                    job_listings.extend(site_jobs)
                    logger.info(f"Scraped {len(site_jobs)} jobs from {site}")
                    
                    # Add delay between sites to avoid detection
                    await asyncio.sleep(2)
                    
                except Exception as e:
                    logger.warning(f"Failed to scrape {site}: {e}")
                    continue
            
            # If we got some real jobs, return them
            if job_listings:
                logger.info(f"Successfully scraped {len(job_listings)} real job listings")
                return job_listings[:max_results]
            
            # If no real jobs found, try alternative methods
            logger.warning("No real jobs found via scraping, trying alternative methods")
            return await self._try_alternative_search(category, location, max_results)
            
        except Exception as e:
            logger.error(f"Error in live job search: {e}")
            return self._create_sample_jobs(category, location)
    
    async def _scrape_job_site(self, site: str, category: str, location: str, max_results: int) -> List[Dict]:
        """Scrape jobs from a specific job site"""
        try:
            site_config = self.job_sites[site]
            
            # Build search URL
            search_url = self._build_search_url(site, category, location)
            logger.info(f"Scraping {site} with URL: {search_url}")
            
            # Navigate to the page
            self.driver.get(search_url)
            
            # Wait for page to load
            await asyncio.sleep(5)  # Increased wait time
            
            # Scroll to load more jobs
            self._scroll_page()
            
            # Wait for content to load after scrolling
            await asyncio.sleep(3)
            
            # Extract job listings
            job_listings = []
            job_cards = self.driver.find_elements(By.CSS_SELECTOR, site_config['selectors']['job_cards'])
            
            logger.info(f"Found {len(job_cards)} job cards on {site}")
            
            for card in job_cards[:max_results]:
                try:
                    job_data = self._extract_job_from_card(card, site_config['selectors'], site, location)
                    if job_data:
                        job_listings.append(job_data)
                except Exception as e:
                    logger.debug(f"Error extracting job from card: {e}")
                    continue
            
            if not job_listings:
                logger.warning(f"No jobs extracted from {site}, trying alternative selectors")
                job_listings = await self._try_alternative_selectors(site, category, location, max_results)
            
            return job_listings
            
        except Exception as e:
            logger.error(f"Error scraping {site}: {e}")
            return []
    
    async def _try_alternative_selectors(self, site: str, category: str, location: str, max_results: int) -> List[Dict]:
        """Try alternative CSS selectors when primary ones fail"""
        try:
            # Alternative selectors for different job sites
            alternative_selectors = {
                'linkedin': {
                    'job_cards': '[data-job-id], .job-card-container, .job-search-card',
                    'title': 'h3, .job-card-list__title, .job-search-card__title',
                    'company': '.job-card-container__company-name, .job-search-card__subtitle',
                    'location': '.job-card-container__metadata-item, .job-search-card__location'
                },
                'indeed': {
                    'job_cards': '.job_seen_beacon, .tapItem, [data-jk]',
                    'title': '.jobTitle, h2, .title',
                    'company': '.companyName, .company, .companyLink',
                    'location': '.companyLocation, .location, .locationText'
                },
                'naukri': {
                    'job_cards': '.jobTuple, .job-card, .job-item',
                    'title': '.title, h2, .job-title',
                    'company': '.company, .company-name, .companyInfo',
                    'location': '.location, .job-location, .location-text'
                }
            }
            
            if site not in alternative_selectors:
                return []
            
            alt_selectors = alternative_selectors[site]
            logger.info(f"Trying alternative selectors for {site}")
            
            # Try to find job cards with alternative selectors
            for selector in alt_selectors['job_cards'].split(', '):
                try:
                    job_cards = self.driver.find_elements(By.CSS_SELECTOR, selector.strip())
                    if job_cards:
                        logger.info(f"Found {len(job_cards)} cards with selector: {selector}")
                        break
                except:
                    continue
            
            if not job_cards:
                return []
            
            # Extract jobs with alternative selectors
            job_listings = []
            for card in job_cards[:max_results]:
                try:
                    # Try to extract with alternative selectors
                    title = self._extract_text_with_selectors(card, alt_selectors['title'])
                    company = self._extract_text_with_selectors(card, alt_selectors['company'])
                    location = self._extract_text_with_selectors(card, alt_selectors['location'])
                    
                    if title and title != "Job Title":
                        job_listings.append({
                            'title': title,
                            'company': company or "Company",
                            'location': location or "Location",
                            'url': self._extract_job_url(card, site),
                            'description': f"Job opportunity for {title} position",
                            'source': site.title(),
                            'scraped_at': datetime.now().isoformat(),
                            'is_real_job': True
                        })
                        
                except Exception as e:
                    logger.debug(f"Error with alternative selector: {e}")
                    continue
            
            return job_listings
            
        except Exception as e:
            logger.error(f"Alternative selectors failed for {site}: {e}")
            return []
    
    def _extract_text_with_selectors(self, element, selectors: str) -> str:
        """Extract text using multiple selectors with better fallback"""
        for selector in selectors.split(', '):
            try:
                # Try to find the element
                elem = element.find_element(By.CSS_SELECTOR, selector.strip())
                
                # Get text content
                text = elem.text.strip()
                
                # If no text, try to get text from child elements
                if not text:
                    # Try to find text in child elements
                    child_texts = []
                    for child in elem.find_elements(By.XPATH, ".//text()"):
                        if child.text.strip():
                            child_texts.append(child.text.strip())
                    
                    if child_texts:
                        text = ' '.join(child_texts)
                
                # If still no text, try to get text from parent elements
                if not text:
                    parent = elem.find_element(By.XPATH, "..")
                    text = parent.text.strip()
                
                if text and len(text) > 2:
                    return text
                    
            except Exception as e:
                logger.debug(f"Selector '{selector}' failed: {e}")
                continue
        
        # Final fallback: try to get any text from the element
        try:
            text = element.text.strip()
            if text and len(text) > 2:
                return text
        except:
            pass
            
        return ""
    
    def _extract_job_url(self, element, site: str) -> str:
        """Extract job URL from element"""
        try:
            # Try different attributes for job URL
            url_attrs = ['href', 'data-job-id', 'data-entity-urn', 'data-jk']
            
            for attr in url_attrs:
                try:
                    url = element.get_attribute(attr)
                    if url:
                        if not url.startswith('http'):
                            if site == 'linkedin':
                                return f"https://www.linkedin.com/jobs/view/{url}"
                            elif site == 'indeed':
                                return f"https://www.indeed.com/viewjob?jk={url}"
                            elif site == 'naukri':
                                return f"https://www.naukri.com/job-listings-{url}"
                        return url
                except:
                    continue
            
            # Fallback to site-specific URLs
            return f"https://{site}.com/jobs"
            
        except Exception as e:
            logger.debug(f"Error extracting job URL: {e}")
            return f"https://{site}.com/jobs"
    
    def _build_search_url(self, site: str, category: str, location: str) -> str:
        """Build search URL for different job sites"""
        if site == 'linkedin':
            keywords = category.replace(' ', '%20')
            loc = location.replace(' ', '%20') if location else ''
            return f"https://www.linkedin.com/jobs/search/?keywords={keywords}&location={loc}"
        
        elif site == 'indeed':
            keywords = category.replace(' ', '+')
            loc = location.replace(' ', '+') if location else ''
            return f"https://www.indeed.com/jobs?q={keywords}&l={loc}"
        
        elif site == 'naukri':
            keywords = category.replace(' ', '-')
            loc = location.replace(' ', '-') if location else 'india'
            return f"https://www.naukri.com/{keywords}-jobs-in-{loc}"
        
        return ""
    
    def _scroll_page(self):
        """Scroll the page to load more content"""
        try:
            # Scroll down multiple times to load more jobs
            for i in range(3):
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(1)
        except Exception as e:
            logger.debug(f"Error scrolling page: {e}")
    
    def _extract_job_from_card(self, card, selectors: Dict, site: str, user_location: str = "") -> Optional[Dict]:
        """Extract job information from a job card element"""
        try:
            # First, try to get the entire card text to see what we're working with
            full_card_text = card.text.strip()
            logger.debug(f"Full card text length: {len(full_card_text)}")
            
            # Try to extract individual fields with CSS selectors first
            title = self._extract_text_with_selectors(card, selectors['title'])
            company = self._extract_text_with_selectors(card, selectors['company'])
            location = self._extract_text_with_selectors(card, selectors['location'])
            description = self._extract_text_with_selectors(card, selectors['description'])
            
            # If any field got the entire card text, we need to parse it intelligently
            if (title and len(title) > 100) or (company and len(company) > 100) or (location and len(location) > 100):
                logger.debug("Detected full card text in fields, applying smart parsing")
                parsed_data = self._parse_job_card_text(full_card_text, site, user_location)
                
                # Use parsed data only if CSS selectors failed or returned full text
                if not title or len(title) > 100:
                    title = parsed_data.get('title', title)
                if not company or len(company) > 100:
                    company = parsed_data.get('company', company)
                if not location or len(location) > 100:
                    location = parsed_data.get('location', location)
                if not description or len(description) > 100:
                    description = parsed_data.get('description', description)
            
            # Validate that we have at least a title
            if not title or title == "Job Title" or len(title.strip()) < 3:
                return None
            
            # Get job URL
            job_url = self._extract_job_url(card, site)
            
            # Clean and validate data - ensure fields are different
            title = title.strip()[:100]  # Limit title length
            
            # Ensure company and location are different from title
            if company and company.strip():
                company = company.strip()[:50]
                if company.lower() in title.lower() or title.lower() in company.lower():
                    company = self._extract_company_from_text(full_card_text)
            else:
                company = self._extract_company_from_text(full_card_text)
            
            if location and location.strip():
                location = location.strip()[:50]
                if location.lower() in title.lower() or title.lower() in location.lower():
                    logger.debug(f"Location overlaps with title, re-extracting with user location: {user_location}")
                    location = self._extract_location_from_text(full_card_text, user_location)
            else:
                logger.debug(f"No location found, extracting with user location: {user_location}")
                location = self._extract_location_from_text(full_card_text, user_location)
            
            # Ensure description is different from other fields
            if description and description.strip():
                description = description.strip()[:200]
                # Remove title, company, and location from description
                for field in [title, company, location]:
                    if field and field not in ['Company', 'Location']:
                        description = description.replace(field, '')
                description = re.sub(r'\s+', ' ', description).strip()
                if len(description) < 20:
                    description = "Job description available at the link"
            else:
                description = "Job description available at the link"
            
            # Final validation - ensure we have distinct fields
            if company == location or company == title or location == title:
                logger.debug("Fields are not distinct, re-parsing")
                parsed_data = self._parse_job_card_text(full_card_text, site, user_location)
                title = parsed_data.get('title', title)
                company = parsed_data.get('company', company)
                location = parsed_data.get('location', location)
                description = parsed_data.get('description', description)
            
            logger.debug(f"Final extracted job: {title} at {company} in {location}")
            
            return {
                'title': title,
                'company': company,
                'location': location,
                'url': job_url,
                'description': description,
                'source': site.title(),
                'scraped_at': datetime.now().isoformat(),
                'is_real_job': True
            }
            
        except Exception as e:
            logger.debug(f"Error extracting job data: {e}")
            return None
    
    def _parse_job_card_text(self, full_text: str, site: str, user_location: str = "") -> Dict[str, str]:
        """Intelligently parse job card text to extract specific fields"""
        try:
            # Clean the text
            text = full_text.strip()
            
            # Extract title (usually first line or first meaningful text)
            title = self._extract_title_from_text(text)
            
            # Extract company (look for company patterns)
            company = self._extract_company_from_text(text)
            
            # Extract location (look for location patterns)
            location = self._extract_location_from_text(text, user_location)
            
            # Extract description (remaining text after removing title, company, location)
            description = self._extract_description_from_text(text, title, company, location)
            
            return {
                'title': title,
                'company': company,
                'location': location,
                'description': description
            }
            
        except Exception as e:
            logger.debug(f"Error parsing job card text: {e}")
            return {
                'title': full_text[:100],
                'company': 'Company',
                'location': 'Location',
                'description': 'Job description available at the link'
            }
    
    def _extract_title_from_text(self, text: str) -> str:
        """Extract job title from text"""
        try:
            # Split by lines and find the first meaningful line
            lines = text.split('\n')
            for line in lines:
                line = line.strip()
                if line and len(line) > 3 and len(line) < 100:
                    # Skip lines that are likely not titles
                    if not any(skip in line.lower() for skip in ['reviews', 'hybrid', 'remote', 'full-time', 'part-time', 'contract']):
                        return line
            return text[:100]  # Fallback to first 100 chars
        except:
            return text[:100]
    
    def _extract_company_from_text(self, text: str) -> str:
        """Extract company name from text"""
        try:
            # Look for company patterns - more specific to avoid duplicates
            company_patterns = [
                r'at\s+([A-Z][a-zA-Z\s&]+?)(?:\s|$|,|\.|\(|Reviews|Hybrid|Remote|Mountain View|CA|jobs)',
                r'([A-Z][a-zA-Z\s&]+?)\s+(?:Reviews|Hybrid|Remote|Full-time|Part-time|Mountain View|CA|jobs)',
                r'([A-Z][a-zA-Z\s&]+?)\s+[0-9]+\s+Reviews',
                r'([A-Z][a-zA-Z\s&]+?)\s+Hybrid\s+work',
                r'([A-Z][a-zA-Z\s&]+?)\s+Remote\s+work',
                r'([A-Z][a-zA-Z\s&]+?)\s+Inc\.',
                r'([A-Z][a-zA-Z\s&]+?)\s+LLC',
                r'([A-Z][a-zA-Z\s&]+?)\s+Corp',
                r'([A-Z][a-zA-Z\s&]+?)\s+Ltd'
            ]
            
            for pattern in company_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    company = match.group(1).strip()
                    if len(company) > 2 and len(company) < 50:
                        # Additional validation - ensure it's not a location or job title
                        if not any(loc in company.lower() for loc in ['mountain view', 'pune', 'mumbai', 'delhi', 'bangalore', 'hyderabad', 'chennai', 'kolkata']):
                            if not any(title in company.lower() for title in ['java developer', 'data scientist', 'python developer', 'web designer']):
                                return company
            
            # If no pattern found, try to find company in the middle section
            lines = text.split('\n')
            for i, line in enumerate(lines):
                line = line.strip()
                if line and len(line) > 3 and len(line) < 50:
                    # Skip first line (likely title) and look for company indicators
                    if i > 0 and not any(skip in line.lower() for skip in ['reviews', 'hybrid', 'remote', 'full-time', 'part-time', 'contract', 'years', 'experience', 'mountain view', 'pune', 'mumbai', 'delhi']):
                        if re.match(r'^[A-Z][a-zA-Z\s&]+$', line):
                            return line
            
            return "Company"
            
        except Exception as e:
            logger.debug(f"Error extracting company: {e}")
            return "Company"
    
    def _extract_location_from_text(self, text: str, user_location: str = "") -> str:
        """Extract location from text with user location priority"""
        try:
            # ALWAYS prioritize user location if provided
            if user_location and user_location.strip():
                user_loc = user_location.strip()
                logger.debug(f"Using user location: {user_loc}")
                return user_loc
            location_patterns = [
                r'in\s+([A-Z][a-zA-Z\s,]+?)(?:\s|$|\.|\(|Reviews|Hybrid|Remote|jobs|Salary)',
                r'([A-Z][a-zA-Z\s,]+?),\s*[A-Z]{2}',  # City, State
                r'([A-Z][a-zA-Z\s,]+?),\s*[A-Za-z\s]+',  # City, Country
                r'Hybrid\s+work\s+in\s+([A-Z][a-zA-Z\s,]+)',
                r'Remote\s+work\s+in\s+([A-Z][a-zA-Z\s,]+)',
                r'([A-Z][a-zA-Z\s,]+?)\s+Hybrid\s+work',
                r'([A-Z][a-zA-Z\s,]+?)\s+Remote\s+work',
                r'([A-Z][a-zA-Z\s,]+?)\s+CA\s+[0-9]{5}',  # City, CA ZIP
                r'([A-Z][a-zA-Z\s,]+?)\s+[0-9]{5}',  # City ZIP
                r'([A-Z][a-zA-Z\s,]+?)\s+jobs',  # City jobs
                r'([A-Z][a-zA-Z\s,]+?)\s+Salary\s+Search'  # City Salary Search
            ]
            
            for pattern in location_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    location = match.group(1).strip()
                    if len(location) > 2 and len(location) < 50:
                        # Additional validation - ensure it's not a company name or generic word
                        if not any(company in location.lower() for company in ['innova software services', 'inc', 'llc', 'corp', 'ltd']):
                            # Avoid generic words that are not locations
                            if not any(generic in location.lower() for generic in ['data', 'skills', 'qualifications', 'bachelors', 'masters', 'science', 'statistics', 'required']):
                                return location
            
            # If no pattern found, look for location keywords
            location_keywords = ['Pune', 'Mumbai', 'Delhi', 'Bangalore', 'Hyderabad', 'Chennai', 'Kolkata', 'Noida', 'Gurgaon', 'Mountain View', 'Remote', 'Hybrid']
            for keyword in location_keywords:
                if keyword in text:
                    # Extract the full location context
                    start = text.find(keyword)
                    end = start + len(keyword)
                    # Extend to include nearby context
                    while end < len(text) and text[end] in ' ,.-':
                        end += 1
                    location = text[start:end].strip()
                    if len(location) > 2 and len(location) < 50:
                        return location
            
            # User location should already be returned above, but just in case
            if user_location and user_location.strip():
                return user_location.strip()
            
            return "Location"
            
        except Exception as e:
            logger.debug(f"Error extracting location: {e}")
            # Always fallback to user location if available
            if user_location and user_location.strip():
                return user_location.strip()
            return "Location"
    
    def _extract_description_from_text(self, text: str, title: str, company: str, location: str) -> str:
        """Extract description from text by removing title, company, and location"""
        try:
            # Remove the extracted fields from the text
            description = text
            for field in [title, company, location]:
                if field and field not in ['Company', 'Location']:
                    description = description.replace(field, '')
            
            # Clean up the description
            description = re.sub(r'\s+', ' ', description).strip()
            description = re.sub(r'[^\w\s,.-]', '', description)  # Remove special chars
            
            if len(description) > 200:
                description = description[:200] + "..."
            
            if not description or len(description) < 10:
                description = "Job description available at the link"
            
            return description
            
        except Exception as e:
            logger.debug(f"Error extracting description: {e}")
            return "Job description available at the link"
    
    async def _try_alternative_search(self, category: str, location: str, max_results: int) -> List[Dict]:
        """Try alternative search methods when scraping fails"""
        try:
            # Try using requests + BeautifulSoup for simpler sites
            job_listings = []
            
            # Search for job aggregator sites
            search_queries = [
                f"{category} jobs {location}",
                f"{category} careers {location}",
                f"{category} employment {location}"
            ]
            
            for query in search_queries:
                try:
                    results = await self._search_with_requests(query)
                    job_listings.extend(results)
                    
                    if len(job_listings) >= max_results:
                        break
                        
                except Exception as e:
                    logger.debug(f"Alternative search failed for '{query}': {e}")
                    continue
            
            if job_listings:
                return job_listings[:max_results]
            
        except Exception as e:
            logger.warning(f"Alternative search methods failed: {e}")
        
        # Final fallback to demo jobs
        logger.warning("All search methods failed, using demo jobs")
        return self._create_sample_jobs(category, location)
    
    async def _search_with_requests(self, query: str) -> List[Dict]:
        """Search using requests and BeautifulSoup"""
        try:
            # Try multiple search approaches
            search_queries = [
                f"{query} site:linkedin.com",
                f"{query} site:indeed.com", 
                f"{query} site:naukri.com",
                f"{query} site:glassdoor.com"
            ]
            
            job_listings = []
            
            for search_query in search_queries:
                try:
                    search_url = f"https://www.google.com/search?q={search_query.replace(' ', '+')}"
                    
                    headers = {
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                        'Accept-Language': 'en-US,en;q=0.5',
                        'Accept-Encoding': 'gzip, deflate',
                        'DNT': '1',
                        'Connection': 'keep-alive',
                        'Upgrade-Insecure-Requests': '1'
                    }
                    
                    response = requests.get(search_url, headers=headers, timeout=15)
                    response.raise_for_status()
                    
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # Look for job-related links
                    job_links = []
                    
                    # Try different selectors for Google search results
                    selectors = [
                        'div.g a[href]',
                        'div.rc a[href]',
                        'h3 a[href]',
                        'a[href*="linkedin.com/jobs"]',
                        'a[href*="indeed.com/viewjob"]',
                        'a[href*="naukri.com/job-listings"]'
                    ]
                    
                    for selector in selectors:
                        links = soup.select(selector)
                        if links:
                            job_links.extend(links)
                            break
                    
                    # Process found links
                    for link in job_links[:3]:  # Limit per query
                        href = link.get('href', '')
                        title = link.get_text(strip=True)
                        
                        if href and title and any(site in href for site in ['linkedin.com', 'indeed.com', 'naukri.com', 'glassdoor.com']):
                            # Extract company and location from title
                            company, location = self._extract_company_location_from_title(title, query)
                            
                            job_listings.append({
                                'title': title[:100],  # Limit title length
                                'company': company,
                                'location': location,
                                'url': href,
                                'description': f"Job opportunity for {query} position. Click to view full details.",
                                'source': self._get_source_from_url(href),
                                'scraped_at': datetime.now().isoformat(),
                                'is_real_job': True
                            })
                    
                    # Add delay between searches
                    await asyncio.sleep(1)
                    
                except Exception as e:
                    logger.debug(f"Search query '{search_query}' failed: {e}")
                    continue
            
            return job_listings
            
        except Exception as e:
            logger.debug(f"Requests search failed: {e}")
            return []
    
    def _get_source_from_url(self, url: str) -> str:
         """Extract source name from job URL"""
         try:
             if 'linkedin.com' in url:
                 return 'LinkedIn'
             elif 'indeed.com' in url:
                 return 'Indeed'
             elif 'naukri.com' in url:
                 return 'Naukri'
             elif 'glassdoor.com' in url:
                 return 'Glassdoor'
             else:
                 return 'Job Site'
         except:
             return 'Job Site'
    
    def _extract_company_location_from_title(self, title: str, query: str) -> tuple:
        """Extract company and location from job title"""
        try:
            # Common patterns in job titles
            title_lower = title.lower()
            
            # Extract company (look for patterns like "at Company" or "Company -")
            company_patterns = [
                r'at\s+([^-|]+?)(?:\s*[-|]|\s*in\s|$)',
                r'([^-|]+?)\s*[-|]\s*',
                r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s*[-|]'
            ]
            
            company = "Company"
            for pattern in company_patterns:
                match = re.search(pattern, title, re.IGNORECASE)
                if match:
                    potential_company = match.group(1).strip()
                    if len(potential_company) > 2 and len(potential_company) < 50:
                        company = potential_company
                        break
            
            # Extract location
            location_patterns = [
                r'in\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
                r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*),\s*[A-Z]{2}',
                r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*),\s*[A-Za-z\s]+'
            ]
            
            location = "Location"
            for pattern in location_patterns:
                match = re.search(pattern, title)
                if match:
                    potential_location = match.group(1).strip()
                    if len(potential_location) > 2 and len(potential_location) < 30:
                        location = potential_location
                        break
            
            return company, location
            
        except Exception as e:
            logger.debug(f"Error extracting company/location: {e}")
            return "Company", "Location"
    
    async def generate_recommendations(self, category: str, location: str = "", skills: str = "") -> str:
        """Generate AI-powered job search recommendations using Gemini"""
        try:
            if not self.gemini_api_key:
                return self._generate_fallback_recommendations(category, location, skills)
            
            # For now, return fallback recommendations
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
        keywords = [category] if category else ['Software Engineer']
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

    def _create_sample_jobs(self, category: str, location: str) -> List[Dict]:
        """Create sample job listings as final fallback"""
        sample_jobs = []
        
        # Get keywords for the category
        keywords = [category] if category else ['Software Engineer']
        
        # Sample companies by category
        sample_companies = {
            'Data Science': ['Google', 'Microsoft', 'Amazon', 'Facebook', 'Netflix'],
            'Web Designing': ['Adobe', 'Figma', 'Canva', 'Spotify', 'Airbnb'],
            'Java Developer': ['Oracle', 'IBM', 'JPMorgan Chase', 'Goldman Sachs', 'Accenture'],
            'Python Developer': ['Google', 'Dropbox', 'Instagram', 'Pinterest', 'Uber'],
            'DevOps Engineer': ['AWS', 'Docker', 'Kubernetes', 'HashiCorp', 'Red Hat']
        }
        
        companies = sample_companies.get(category, ['TechCorp', 'InnovateTech', 'StartupXYZ', 'Global Solutions', 'Future Systems'])
        
        for i, keyword in enumerate(keywords[:3]):
            sample_jobs.append({
                'title': f"{keyword.title()}",
                'company': companies[i % len(companies)],
                'location': location if location else "Remote / Multiple Locations",
                'url': f"https://example-job-site.com/job/{i+1}",
                'description': f"We are looking for an experienced {keyword} to join our growing team. This is a great opportunity to work with cutting-edge technology and make a real impact.",
                'source': 'Sample Jobs (Demo)',
                'scraped_at': datetime.now().isoformat(),
                'is_real_job': False
            })
        
        return sample_jobs
    
    def cleanup(self):
        """Clean up resources"""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("Webdriver closed successfully")
            except Exception as e:
                logger.error(f"Error closing webdriver: {e}")
    
    def __del__(self):
        """Destructor to ensure cleanup"""
        self.cleanup()
