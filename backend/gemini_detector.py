import google.generativeai as genai
import os
import json
import time
from dotenv import load_dotenv

# Load key from .env
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if api_key:
    genai.configure(api_key=api_key)

class GeminiDetector:
    def __init__(self):
        self.api_key = api_key
        # Use Gemini 1.5 Flash for speed/cost effectiveness with audio support
        self.model_name = "gemini-1.5-flash" 

    def is_configured(self):
        return bool(self.api_key)

    def detect(self, file_path):
        if not self.api_key:
            return {"error": "No API Key"}
            
        try:
            print(f"[Gemini] Uploading {file_path}...")
            # Upload file to Gemini
            audio_file = genai.upload_file(path=file_path)
            
            # Wait for processing state
            while audio_file.state.name == "PROCESSING":
                print("[Gemini] Verifying file processing...")
                time.sleep(1)
                audio_file = genai.get_file(audio_file.name)
                
            if audio_file.state.name == "FAILED":
                return {"error": "Gemini File Processing Failed"}

            print("[Gemini] generating content...")
            
            # Prompting
            model = genai.GenerativeModel(self.model_name)
            prompt = """
            Listen to this audio carefully. Identify the primary language spoken.
            Return ONLY a valid JSON object in this exact format:
            {
                "primary_language": "Language Name (in English)",
                "confidence": 0.95,
                "secondary_languages": {
                    "Language B": 0.10
                }
            }
            If the audio is music or silence or unintelligible, set primary_language to "Unknown".
            """
            
            response = model.generate_content([prompt, audio_file], 
                                            generation_config={"response_mime_type": "application/json"})
            
            # Parse result
            result_json = json.loads(response.text)
            
            # Cleanup (Optional: Gemini files expire after 2 days, but good hygiene)
            try:
                genai.delete_file(audio_file.name)
            except:
                pass
                
            return result_json
            
        except Exception as e:
            print(f"[Gemini Error]: {e}")
            return {"error": str(e)}

# Global instance
detector = GeminiDetector()
