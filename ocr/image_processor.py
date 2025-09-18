from .text_extractor import TextExtractor
from .preprocessor import preprocess_text

class ImageProcessor:
    def __init__(self):
        self.text_extractor = TextExtractor()
    
    def process_images(self, image_paths):
        """
        Process multiple images and extract text from them
        """
        results = []
        
        for image_path in image_paths:
            try:
                # Extract text using OCR
                ocr_result = self.text_extractor.extract_text_from_image(image_path)
                
                # Preprocess the extracted text
                cleaned_text = preprocess_text(ocr_result['text'])
                
                results.append({
                    'image_path': image_path,
                    'extracted_text': ocr_result['text'],
                    'cleaned_text': cleaned_text,
                    'confidence': ocr_result['confidence'],
                    'processing_time': ocr_result['processing_time']
                })
                
            except Exception as e:
                results.append({
                    'image_path': image_path,
                    'error': str(e)
                })
        
        return results