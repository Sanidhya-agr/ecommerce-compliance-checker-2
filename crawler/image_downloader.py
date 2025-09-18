import os
import requests
import hashlib
from PIL import Image, UnidentifiedImageError
import io
from urllib.parse import urlparse
from datetime import datetime

class ImageDownloader:
    def __init__(self, max_images=10):
        self.max_images = max_images
        
    def download_images(self, driver, url, folder):
        """
        Extract and download images from the webpage
        """
        results = {
            'total_found': 0,
            'downloaded': 0,
            'files': [],
            'errors': []
        }
        
        try:
            if not os.path.exists(folder):
                os.makedirs(folder)
                
            images = driver.find_elements(By.TAG_NAME, "img")
            results['total_found'] = len(images)
            
            downloaded_urls = set()
            successful_downloads = 0
            
            for i, img in enumerate(images):
                if successful_downloads >= self.max_images:
                    break
                    
                try:
                    src = img.get_attribute("src")
                    if not src or src in downloaded_urls:
                        continue
                        
                    if src.startswith("//"):
                        src = "https:" + src
                    elif src.startswith("/"):
                        src = urljoin(url, src)
                    
                    if src.startswith("data:") or not src.startswith("http"):
                        continue
                    
                    alt_text = img.get_attribute("alt") or ""
                    
                    download_result = self.download_image(src, folder, f"image_{successful_downloads + 1}")
                    if download_result['success']:
                        downloaded_urls.add(src)
                        successful_downloads += 1
                        results['downloaded'] += 1
                        
                        image_data = {
                            'file_path': download_result['file_path'],
                            'url': src,
                            'alt_text': alt_text,
                            'download_time': datetime.now().isoformat()
                        }
                        results['files'].append(image_data)
                    else:
                        results['errors'].append(f"Failed to download image {i+1}: {src}")
                        
                except Exception as e:
                    results['errors'].append(f"Error with image {i+1}: {str(e)}")
            
        except Exception as e:
            results['errors'].append(f"Error extracting images: {str(e)}")
            
        return results
    
    def download_image(self, img_url, folder, base_name):
        """
        Download an individual image from a URL
        """
        result = {'success': False, 'file_path': None}
        
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'image/webp,image/apng,image/*,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
            }
            
            response = requests.get(img_url, headers=headers, timeout=15, stream=True)
            if response.status_code == 200:
                url_hash = hashlib.md5(img_url.encode()).hexdigest()[:8]
                
                content_type = response.headers.get('content-type', '')
                if 'jpeg' in content_type or 'jpg' in content_type:
                    ext = 'jpg'
                elif 'png' in content_type:
                    ext = 'png'
                elif 'gif' in content_type:
                    ext = 'gif'
                elif 'webp' in content_type:
                    ext = 'webp'
                else:
                    try:
                        img = Image.open(io.BytesIO(response.content))
                        ext = img.format.lower()
                    except (UnidentifiedImageError, Exception):
                        parsed_url = urlparse(img_url)
                        ext = os.path.splitext(parsed_url.path)[1][1:] or 'jpg'
                        if ext not in ['jpg', 'jpeg', 'png', 'gif', 'webp']:
                            ext = 'jpg'
                
                filename = f"{base_name}_{url_hash}.{ext}"
                filepath = os.path.join(folder, filename)
                
                with open(filepath, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                
                result['success'] = True
                result['file_path'] = filepath
                
            return result
                
        except Exception as e:
            return result
    
    def is_product_image(self, alt_text, src):
        """Identify if an image is likely a product image"""
        product_indicators = ['product', 'pack', 'package', 'item', 'main', 'zoom', 'large']
        alt_lower = alt_text.lower()
        src_lower = src.lower()
        
        for indicator in product_indicators:
            if indicator in alt_lower or indicator in src_lower:
                return True
                
        return False