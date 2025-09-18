import os
import time
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from urllib.parse import urljoin, urlparse
import hashlib
from PIL import Image, UnidentifiedImageError
import io
import json
from datetime import datetime

class WebCrawler:
    def __init__(self, headless=True):
        self.headless = headless
        self.driver = None
        
    def setup_driver(self):
        if self.driver:
            self.driver.quit()
            
        chrome_options = Options()
        if self.headless:
            chrome_options.add_argument('--headless')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        service = Service()
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        return self.driver
    
    def extract_page_content(self, url, max_text_length=500):
        """
        Extract metadata and text content from a webpage with text length limit
        """
        results = {
            'url': url,
            'timestamp': datetime.now().isoformat(),
            'metadata': {
                'title': '',
                'description': '',
                'domain': ''
            },
            'text': {
                'content': '',
                'sections': [],
                'error': None
            },
            'errors': []
        }
        
        try:
            driver = self.setup_driver()
            driver.get(url)
            
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            results['metadata']['domain'] = urlparse(url).netloc
            
            try:
                results['metadata']['title'] = driver.title
            except:
                pass
                
            try:
                meta_desc = driver.find_element(By.XPATH, "//meta[@name='description']")
                results['metadata']['description'] = meta_desc.get_attribute("content")
            except:
                try:
                    meta_desc = driver.find_element(By.XPATH, "//meta[@property='og:description']")
                    results['metadata']['description'] = meta_desc.get_attribute("content")
                except:
                    pass
            
            text_results = self.extract_text(driver, max_text_length)
            results['text'].update(text_results)
            
        except Exception as e:
            error_msg = f"Error accessing website: {str(e)}"
            results['errors'].append(error_msg)
        finally:
            if self.driver:
                self.driver.quit()
                self.driver = None
                
        return results
    
    def extract_text(self, driver, max_length=500):
        """
        Extract meaningful text content from the webpage with length limit
        """
        results = {
            'content': '',
            'sections': [],
            'error': None
        }
        
        try:
            # Extract text from important sections
            text_sections = []
            
            # Try to get main content areas
            selectors = [
                'main', 'article', 'section', 
                '[role="main"]', '.content', '.main-content',
                'div:not(header):not(footer):not(nav):not(aside)'
            ]
            
            for selector in selectors:
                try:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                    for elem in elements:
                        text = elem.text.strip()
                        if text and len(text) > 100:  # Only consider substantial text blocks
                            text_sections.append({
                                'selector': selector,
                                'text': text,
                                'length': len(text)
                            })
                except:
                    continue
            
            # If no specific sections found, get all paragraph text
            if not text_sections:
                try:
                    paragraphs = driver.find_elements(By.TAG_NAME, "p")
                    for p in paragraphs:
                        text = p.text.strip()
                        if text:
                            text_sections.append({
                                'selector': 'p',
                                'text': text,
                                'length': len(text)
                            })
                except:
                    pass
            
            # Combine all text content
            all_text = "\n\n".join([section['text'] for section in text_sections])
            
            # Limit text length if necessary
            if len(all_text) > max_length:
                all_text = all_text[:max_length] + "... [text truncated]"
            
            results['content'] = all_text
            results['sections'] = text_sections
            
        except Exception as e:
            results['error'] = f"Error extracting text: {str(e)}"
            
        return results