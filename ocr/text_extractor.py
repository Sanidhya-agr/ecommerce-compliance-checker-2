import easyocr
import time

class TextExtractor:
    def __init__(self, languages=['en'], gpu=True):
        self.reader = easyocr.Reader(languages, gpu=gpu)
    
    def extract_text_from_image(self, image_path):
        """
        Extract text from an image using OCR
        """
        print(f"Processing image with OCR: {image_path}")
        
        start_time = time.time()
        result = self.reader.readtext(image_path)
        end_time = time.time()
        
        extracted_text = ""
        confidence_scores = []
        
        for (bbox, text, prob) in result:
            extracted_text += text + " "
            confidence_scores.append(prob)
        
        avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0
        
        return {
            'text': extracted_text.strip(),
            'confidence': avg_confidence,
            'processing_time': end_time - start_time,
            'raw_result': result
        }