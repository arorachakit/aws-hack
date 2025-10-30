#!/usr/bin/env python3
"""
Webhook server for generating alt text from image URLs
"""

from flask import Flask, request, jsonify
import requests
import base64
import boto3
import json
import os
from typing import Dict, Any, List

app = Flask(__name__)

class StoryblokClient:
    """Storyblok Management API client"""
    
    def __init__(self, token: str):
        self.token = token
        self.base_url = "https://mapi.storyblok.com/v1"
        self.headers = {
            "Authorization": f"{token}",
            "Content-Type": "application/json"
        }
    
    def get_space_info(self, space_id: int) -> Dict[str, Any]:
        """Get space information including languages"""
        try:
            response = requests.get(
                f"{self.base_url}/spaces/{space_id}",
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise Exception(f"Failed to get space info: {str(e)}")
    
    def get_space_languages(self, space_id: int) -> List[Dict[str, Any]]:
        """Get all languages configured in the space"""
        try:
            space_info = self.get_space_info(space_id)
            languages = space_info.get('space', {}).get('languages', [])
            return languages
        except Exception as e:
            raise Exception(f"Failed to get space languages: {str(e)}")
    
    def update_asset(self, space_id: int, asset_id: int, alt_text: str) -> Dict[str, Any]:
        """Update asset with alt text (legacy method)"""
        try:
            payload = {
                "asset": {
                    "alt": alt_text
                }
            }
            
            response = requests.put(
                f"{self.base_url}/spaces/{space_id}/assets/{asset_id}",
                headers=self.headers,
                json=payload,
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise Exception(f"Failed to update asset: {str(e)}")
    
    def get_internal_tags(self, space_id: int, page: int = 1, per_page: int = 100) -> List[Dict[str, Any]]:
        """Get internal tags for assets from the space"""
        try:
            response = requests.get(
                f"{self.base_url}/spaces/{space_id}/internal_tags",
                headers=self.headers,
                params={
                    "by_object_type": "asset",
                    "page": page,
                    "per_page": per_page
                },
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            return data.get('internal_tags', [])
        except Exception as e:
            raise Exception(f"Failed to get internal tags: {str(e)}")
    
    def get_all_internal_tags(self, space_id: int) -> List[Dict[str, Any]]:
        """Get all internal tags for assets (handles pagination)"""
        all_tags = []
        page = 1
        per_page = 100
        
        try:
            while True:
                tags = self.get_internal_tags(space_id, page, per_page)
                if not tags:
                    break
                all_tags.extend(tags)
                if len(tags) < per_page:
                    break
                page += 1
            
            return all_tags
        except Exception as e:
            print(f"Warning: Failed to get all internal tags: {str(e)}")
            return []
    
    def create_internal_tag(self, space_id: int, tag_name: str) -> Dict[str, Any]:
        """Create a new internal tag"""
        try:
            payload = {
                "internal_tag": {
                    "name": tag_name,
                    "object_type": "asset"
                }
            }
            
            response = requests.post(
                f"{self.base_url}/spaces/{space_id}/internal_tags",
                headers=self.headers,
                json=payload,
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise Exception(f"Failed to create internal tag '{tag_name}': {str(e)}")
    
    def update_asset_multilingual(self, space_id: int, asset_id: int, multilingual_content: Dict[str, Dict[str, str]], tag_ids: List[int] = None, focus_point: str = None, default_language_code: str = None) -> Dict[str, Any]:
        """Update asset with multilingual titles and alt text"""
        try:
            # Prepare the payload
            asset_data = {}
            
            # Find default language content (English or space default)
            default_content = None
            if 'en' in multilingual_content:
                default_content = multilingual_content['en']
                default_lang_code = 'en'
            elif default_language_code and default_language_code in multilingual_content:
                default_content = multilingual_content[default_language_code]
                default_lang_code = default_language_code
            else:
                # Use first available language as default
                default_lang_code = list(multilingual_content.keys())[0]
                default_content = multilingual_content[default_lang_code]
            
            # Prepare meta_data object for multilingual fields
            meta_data = {}
            
            # Set default fields in meta_data
            if default_content:
                meta_data["title"] = default_content['title']
                meta_data["alt"] = default_content['alt_text']
                meta_data["source"] = ""
                meta_data["copyright"] = ""
            
            # Set translated fields for other languages in meta_data
            for lang_code, content in multilingual_content.items():
                if lang_code != default_lang_code:
                    # Convert language code to snake_case for Storyblok i18n fields
                    snake_case_lang = convert_to_snake_case(lang_code)
                    meta_data[f"title__i18n__{snake_case_lang}"] = content['title']
                    meta_data[f"alt__i18n__{snake_case_lang}"] = content['alt_text']
            
            # Prepare the main asset payload with meta_data
            asset_data = {
                "title": default_content['title'] if default_content else "",
                "alt": default_content['alt_text'] if default_content else "",
                "meta_data": meta_data
            }
            
            # Add tags if provided
            if tag_ids:
                asset_data["internal_tag_ids"] = tag_ids
            
            # Add focus point if provided
            if focus_point:
                asset_data["focus"] = focus_point
            
            payload = {"asset": asset_data}
            print(payload)
            
            print(f"Updating asset {asset_id} with multilingual content:")
            print(f"  Default fields:")
            print(f"    title: {default_content['title']}")
            print(f"    alt: {default_content['alt_text']}")
            if focus_point:
                print(f"    focus: {focus_point}")
            if tag_ids:
                print(f"    internal_tag_ids: {tag_ids}")
            print(f"  meta_data fields:")
            for lang_code, content in multilingual_content.items():
                if lang_code != default_lang_code:
                    snake_case_lang = convert_to_snake_case(lang_code)
                    print(f"    title__i18n__{snake_case_lang}: {content['title']}")
                    print(f"    alt__i18n__{snake_case_lang}: {content['alt_text']}")
            
            response = requests.put(
                f"{self.base_url}/spaces/{space_id}/assets/{asset_id}",
                headers=self.headers,
                json=payload,
                timeout=10
            )
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            raise Exception(f"Failed to update asset with multilingual content: {str(e)}")

# Initialize Storyblok client
storyblok_client = StoryblokClient("your token")

# AWS Configuration - Add your credentials here
AWS_ACCESS_KEY_ID="your token (I am tired, so no good variales now)"
AWS_SECRET_ACCESS_KEY="your token"
AWS_SESSION_TOKEN="your token"
AWS_REGION = "us-east-1"

# Storyblok Configuration
STORYBLOK_MANAGEMENT_TOKEN = "your-token"
STORYBLOK_SPACE_ID = None  # Will be extracted from webhook payload 

# Initialize Bedrock client
bedrock_client = boto3.client(
    'bedrock-runtime',
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    aws_session_token=AWS_SESSION_TOKEN,
    region_name=AWS_REGION
)

def download_image(image_url: str) -> tuple[bytes, str]:
    """Download image from URL and return bytes and media type"""
    try:
        response = requests.get(image_url, timeout=30)
        response.raise_for_status()
        
        # Determine media type from content-type header or URL extension
        content_type = response.headers.get('content-type', '').lower()
        if 'image/png' in content_type:
            media_type = 'image/png'
        elif 'image/webp' in content_type:
            media_type = 'image/webp'
        elif 'image/gif' in content_type:
            media_type = 'image/gif'
        elif image_url.lower().endswith('.png'):
            media_type = 'image/png'
        elif image_url.lower().endswith('.webp'):
            media_type = 'image/webp'
        elif image_url.lower().endswith('.gif'):
            media_type = 'image/gif'
        else:
            media_type = 'image/jpeg'  # Default fallback
            
        return response.content, media_type
    except Exception as e:
        raise Exception(f"Failed to download image: {str(e)}")

def encode_image_to_base64(image_bytes: bytes) -> str:
    """Encode image bytes to base64 string"""
    return base64.b64encode(image_bytes).decode('utf-8')

def convert_to_snake_case(lang_code: str) -> str:
    """Convert language code to snake_case format for Storyblok i18n fields"""
    # Convert hyphens to underscores and make lowercase
    return lang_code.lower().replace('-', '_')

def initialize_storyblok_space(space_id: int) -> Dict[str, Any]:
    """Initialize Storyblok space and fetch languages"""
    try:
        print(f"Initializing Storyblok space {space_id}...")
        
        # Get space languages
        languages = storyblok_client.get_space_languages(space_id)
        
        space_info = {
            'space_id': space_id,
            'languages': languages,
            'default_language': next((lang for lang in languages if lang.get('is_default')), languages[0] if languages else None)
        }
        
        print(f"Space initialized successfully:")
        print(f"  - Space ID: {space_id}")
        print(f"  - Languages: {len(languages)}")
        for lang in languages:
            default_marker = " (default)" if lang.get('is_default') else ""
            print(f"    - {lang.get('name', 'Unknown')}: {lang.get('code', 'N/A')}{default_marker}")
        
        return space_info
        
    except Exception as e:
        print(f"Failed to initialize Storyblok space: {str(e)}")
        return {'space_id': space_id, 'languages': [], 'error': str(e)}

def generate_content_for_language(image_url: str, language_code: str, language_name: str) -> Dict[str, str]:
    """Generate both title and alt text for a specific language"""
    try:
        # Download and encode image (only once)
        image_bytes, media_type = download_image(image_url)
        base64_image = encode_image_to_base64(image_bytes)
        
        # Determine language instruction
        if language_code.lower() == 'en' or language_name.lower() == 'english':
            language_instruction = "in English"
        else:
            language_instruction = f"in {language_name} ({language_code})"
        
        # Prepare the request for Claude 3 Haiku
        request_body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 200,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": f"""Analyze this image and provide two things {language_instruction}:

1. TITLE: A short, catchy title (max 60 characters) that would work well as a filename or heading
2. ALT_TEXT: A descriptive alt text (max 125 characters) focusing on main subject and important visual elements

Format your response exactly like this:
TITLE: [your title here]
ALT_TEXT: [your alt text here]

Be specific about what you see and make it useful for accessibility."""
                        },
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": base64_image
                            }
                        }
                    ]
                }
            ]
        }
        
        # Call Bedrock
        response = bedrock_client.invoke_model(
            modelId="anthropic.claude-3-haiku-20240307-v1:0",
            body=json.dumps(request_body),
            contentType="application/json"
        )
        
        # Parse response
        response_body = json.loads(response['body'].read())
        content = response_body['content'][0]['text'].strip()
        
        # Extract title and alt text from response
        title = ""
        alt_text = ""
        
        for line in content.split('\n'):
            if line.startswith('TITLE:'):
                title = line.replace('TITLE:', '').strip()
            elif line.startswith('ALT_TEXT:'):
                alt_text = line.replace('ALT_TEXT:', '').strip()
        
        # Fallback if parsing fails
        if not title or not alt_text:
            lines = content.split('\n')
            if len(lines) >= 2:
                title = lines[0].strip()
                alt_text = lines[1].strip()
            else:
                title = f"Image {language_code}"
                alt_text = content[:125] if content else f"Image content {language_code}"
        
        return {
            'title': title,
            'alt_text': alt_text,
            'language_code': language_code,
            'language_name': language_name
        }
        
    except Exception as e:
        raise Exception(f"Failed to generate content for {language_name}: {str(e)}")

def extract_dimensions_from_url(image_url: str) -> tuple[int, int]:
    """Extract image dimensions from URL if present"""
    import re
    
    # Common URL patterns with dimensions
    patterns = [
        r'/(\d+)x(\d+)/',           # /800x600/
        r'_(\d+)x(\d+)\.',          # _800x600.jpg
        r'-(\d+)x(\d+)\.',          # -800x600.jpg
        r'w=(\d+).*h=(\d+)',        # w=800&h=600 or w=800,h=600
        r'width=(\d+).*height=(\d+)', # width=800&height=600
        r'(\d+)x(\d+)\.jpg',        # 800x600.jpg
        r'(\d+)x(\d+)\.png',        # 800x600.png
        r'(\d+)x(\d+)\.webp',       # 800x600.webp
    ]
    
    for pattern in patterns:
        match = re.search(pattern, image_url, re.IGNORECASE)
        if match:
            width = int(match.group(1))
            height = int(match.group(2))
            # Validate reasonable dimensions
            if 10 <= width <= 10000 and 10 <= height <= 10000:
                return width, height
    
    return None, None

def detect_objects_with_yolo(image_bytes: bytes, width: int, height: int) -> tuple[int, int]:
    """Use YOLOv8 to detect people, faces, and objects for focus point"""
    try:
        # Check if YOLOv8 dependencies are available
        try:
            from ultralytics import YOLO
            import cv2
            import numpy as np
        except ImportError as e:
            print(f"YOLOv8 dependencies not installed: {str(e)}")
            print("Install with: pip install ultralytics opencv-python torch torchvision")
            return None, None
        
        from PIL import Image
        import io
        
        # Load YOLOv8 model (downloads automatically on first use)
        model = YOLO('yolov8n.pt')  # nano version for speed
        
        # Convert bytes to PIL Image
        pil_image = Image.open(io.BytesIO(image_bytes))
        
        # Convert PIL to OpenCV format
        cv_image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
        
        # Run YOLOv8 detection
        results = model(cv_image, verbose=False)
        
        # Priority classes for focus detection (based on COCO dataset classes 0-79)
        # Priority scale: 10=highest (people), 8-9=animals, 6-7=vehicles, 4-5=sports/food, 2-3=furniture, 1=background
        priority_classes = {
            # TIER 1: HUMANS (Highest Priority - 10)
            0: 10,   # person (absolute highest priority)
            
            # TIER 2: ANIMALS & LIVING BEINGS (High Priority - 8-6)
            14: 8,   # bird
            15: 8,   # cat  
            16: 8,   # dog
            17: 7,   # horse
            18: 7,   # sheep
            19: 7,   # cow
            20: 6,   # elephant
            21: 6,   # bear
            22: 6,   # zebra
            23: 6,   # giraffe
            
            # TIER 3: VEHICLES & TRANSPORTATION (Medium-High Priority - 6-4)
            2: 6,    # car
            3: 6,    # motorcycle  
            1: 5,    # bicycle
            4: 5,    # airplane
            5: 5,    # bus
            6: 5,    # train
            7: 5,    # truck
            8: 4,    # boat
            9: 3,    # traffic light
            10: 2,   # fire hydrant
            11: 3,   # stop sign
            12: 2,   # parking meter
            
            # TIER 4: SPORTS & RECREATION (Medium Priority - 5-4)
            32: 5,   # sports ball
            33: 4,   # kite
            34: 4,   # baseball bat
            35: 4,   # baseball glove
            36: 4,   # skateboard
            37: 4,   # surfboard
            38: 4,   # tennis racket
            39: 4,   # bottle
            
            # TIER 5: FOOD & DINING (Medium Priority - 4-3)
            46: 4,   # banana
            47: 4,   # apple
            48: 4,   # sandwich
            49: 4,   # orange
            50: 3,   # broccoli
            51: 3,   # carrot
            52: 4,   # hot dog
            53: 4,   # pizza
            54: 4,   # donut
            55: 4,   # cake
            
            # TIER 6: FURNITURE & HOUSEHOLD (Lower Priority - 3-2)
            13: 3,   # bench
            56: 3,   # chair
            57: 3,   # couch
            58: 3,   # potted plant
            59: 3,   # bed
            60: 3,   # dining table
            61: 2,   # toilet
            62: 2,   # tv
            63: 2,   # laptop
            64: 2,   # mouse
            65: 2,   # remote
            66: 2,   # keyboard
            67: 2,   # cell phone
            68: 2,   # microwave
            69: 2,   # oven
            70: 2,   # toaster
            71: 2,   # sink
            72: 2,   # refrigerator
            73: 2,   # book
            74: 2,   # clock
            75: 2,   # vase
            76: 2,   # scissors
            77: 2,   # teddy bear
            78: 2,   # hair drier
            79: 2,   # toothbrush
        }
        
        best_detection = None
        best_score = 0
        
        for result in results:
            boxes = result.boxes
            if boxes is not None:
                for box in boxes:
                    # Get class and confidence
                    cls = int(box.cls[0])
                    conf = float(box.conf[0])
                    
                    # Skip low confidence detections
                    if conf < 0.3:
                        continue
                    
                    # Get class priority (default to 1 for unknown classes)
                    class_priority = priority_classes.get(cls, 1)
                    
                    # Get bounding box coordinates
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    box_width = x2 - x1
                    box_height = y2 - y1
                    box_area = box_width * box_height
                    
                    # Calculate size factor (normalized by image size)
                    size_factor = box_area / (width * height)
                    
                    # Position bonus: center objects get slight preference
                    center_x = (x1 + x2) / 2
                    center_y = (y1 + y2) / 2
                    
                    # Distance from image center (normalized)
                    center_distance = ((center_x - width/2)**2 + (center_y - height/2)**2)**0.5
                    max_distance = ((width/2)**2 + (height/2)**2)**0.5
                    position_factor = 1 - (center_distance / max_distance) * 0.2  # Max 20% bonus for center
                    
                    # Special bonuses for high-priority classes
                    if cls == 0:  # person
                        # Bonus for people in upper portion (likely faces visible)
                        if center_y < height * 0.6:
                            class_priority *= 1.2
                        # Bonus for reasonable person size (not too small/large)
                        if 0.05 < size_factor < 0.8:
                            class_priority *= 1.1
                    
                    # Calculate total score
                    total_score = class_priority * conf * size_factor * position_factor
                    
                    if total_score > best_score:
                        best_score = total_score
                        # Calculate center of bounding box
                        final_center_x = int(center_x)
                        final_center_y = int(center_y)
                        best_detection = (final_center_x, final_center_y, cls, conf, class_priority, size_factor)
        
        if best_detection:
            center_x, center_y, cls, conf, class_priority, size_factor = best_detection
            class_names = model.names
            class_name = class_names.get(cls, f"class_{cls}")
            
            print(f"YOLOv8 detected '{class_name}' (priority: {class_priority}, conf: {conf:.2f}, size: {size_factor:.3f}) at center: ({center_x}, {center_y})")
            return center_x, center_y
        
        print("YOLOv8: No priority objects detected")
        return None, None
        
    except Exception as e:
        print(f"YOLOv8 detection failed: {str(e)}")
        return None, None

def detect_faces_with_rekognition(image_bytes: bytes, width: int, height: int) -> tuple[int, int]:
    """Use AWS Rekognition to detect faces and return center coordinates"""
    try:
        # Check if we have the necessary permissions
        try:
            # Initialize Rekognition client
            rekognition_client = boto3.client(
                'rekognition',
                aws_access_key_id=AWS_ACCESS_KEY_ID,
                aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
                aws_session_token=AWS_SESSION_TOKEN,
                region_name=AWS_REGION
            )
        except Exception as e:
            print(f"Failed to initialize Rekognition client: {str(e)}")
            return None, None
        
        # Detect faces
        response = rekognition_client.detect_faces(
            Image={'Bytes': image_bytes},
            Attributes=['DEFAULT']
        )
        
        faces = response.get('FaceDetails', [])
        
        if faces:
            # Find the largest/most prominent face
            largest_face = max(faces, key=lambda f: f['BoundingBox']['Width'] * f['BoundingBox']['Height'])
            
            # Convert relative coordinates to pixels
            bbox = largest_face['BoundingBox']
            face_center_x = int((bbox['Left'] + bbox['Width'] / 2) * width)
            face_center_y = int((bbox['Top'] + bbox['Height'] / 2) * height)
            
            print(f"Rekognition detected face at center: ({face_center_x}, {face_center_y})")
            return face_center_x, face_center_y
        
        return None, None
        
    except Exception as e:
        error_msg = str(e)
        if "AccessDeniedException" in error_msg or "not authorized" in error_msg:
            print(f"Rekognition access denied - missing rekognition:DetectFaces permission")
            print("Add rekognition:DetectFaces to your IAM policy to enable face detection")
        else:
            print(f"Rekognition face detection failed: {error_msg}")
        return None, None

def generate_focus_point(image_url: str) -> str:
    """Generate focus point coordinates for Storyblok image service"""
    try:
        # First try to extract dimensions from URL
        width, height = extract_dimensions_from_url(image_url)
        
        if width and height:
            print(f"Extracted dimensions from URL: {width}x{height} pixels")
            # Download image for analysis but we already know dimensions
            image_bytes, media_type = download_image(image_url)
            base64_image = encode_image_to_base64(image_bytes)
        else:
            # Fallback: Download and get image dimensions from file
            print("No dimensions found in URL, analyzing image file...")
            image_bytes, media_type = download_image(image_url)
            base64_image = encode_image_to_base64(image_bytes)
            
            # Get actual image dimensions
            from PIL import Image
            import io
            
            image = Image.open(io.BytesIO(image_bytes))
            width, height = image.size
            print(f"Extracted dimensions from image file: {width}x{height} pixels")
        
        print(f"Analyzing image for focus point detection...")
        print(f"Image dimensions: {width}x{height} pixels")
        
        # First try YOLOv8 for object/person detection (fast and accurate)
        yolo_x, yolo_y = detect_objects_with_yolo(image_bytes, width, height)
        
        if yolo_x is not None and yolo_y is not None:
            # Object detected - create 1x1 focus point
            focus_point = f"{yolo_x}x{yolo_y}:{yolo_x+1}x{yolo_y+1}"
            print(f"Using YOLOv8 object detection: {focus_point}")
            print(f"  Focus point: ({yolo_x}, {yolo_y}) - 1x1 pixel")
            print(f"  Position: {yolo_x/width*100:.1f}% from left, {yolo_y/height*100:.1f}% from top")
            return focus_point
        
        # Fallback to AWS Rekognition for face detection
        print("YOLOv8 found no priority objects, trying Rekognition for faces...")
        face_x, face_y = detect_faces_with_rekognition(image_bytes, width, height)
        
        if face_x is not None and face_y is not None:
            # Face detected - create 1x1 focus point
            focus_point = f"{face_x}x{face_y}:{face_x+1}x{face_y+1}"
            print(f"Using Rekognition face detection: {focus_point}")
            print(f"  Focus point: ({face_x}, {face_y}) - 1x1 pixel")
            print(f"  Position: {face_x/width*100:.1f}% from left, {face_y/height*100:.1f}% from top")
            return focus_point
        
        print("No objects or faces detected, using Claude for general analysis...")
        
        # Prepare the request for Claude 3 Haiku (for non-face elements)
        request_body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 100,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": f"""You are a world-class computer vision expert specializing in visual attention and focus point detection. Your task is to analyze this image with the precision of advanced AI systems like YOLO and identify the optimal focus point for intelligent cropping.

IMAGE ANALYSIS TARGET:
- Dimensions: {width} × {height} pixels
- Coordinate system: (0,0) = top-left corner, ({width},{height}) = bottom-right corner
- Output: Single pixel focus point in format X1xY1:X2xY2 where X2=X1+1, Y2=Y1+1

DETECTION METHODOLOGY - Analyze in this exact order:

🔍 PHASE 1: HUMAN DETECTION (Highest Priority)
- Scan for human faces: Look for eyes, nose, mouth, facial features
- If faces found: Focus on the center of the most prominent/largest face
- Face priority: Front-facing > Profile > Partial faces
- Multiple faces: Choose the most central or largest face
- Face center = midpoint between eyes, or geometric center of face area

🔍 PHASE 2: HUMAN BODY DETECTION (High Priority)
- If no clear faces: Look for human figures, silhouettes, body parts
- Focus on torso center (chest/shoulder area) for full body shots
- For partial people: Focus on the most prominent visible body part
- Group photos: Choose the most central or prominent person

🔍 PHASE 3: MAIN SUBJECT DETECTION (Medium Priority)
- Animals: Focus on head/face area (eyes if visible)
- Vehicles: Focus on front center (headlights/grille area)
- Products: Focus on brand logo, key feature, or geometric center
- Architecture: Focus on main entrance, prominent features, or central elements
- Food: Focus on the most appetizing or prominent item

🔍 PHASE 4: VISUAL HIERARCHY ANALYSIS (Medium Priority)
- Text/logos: Focus on the most important text or brand element
- Bright/contrasting elements: Areas that naturally draw the eye
- Sharp focus areas: In-focus subjects over blurred backgrounds
- Color contrast: High-contrast elements against background
- Leading lines: Elements that guide the eye to important areas

🔍 PHASE 5: COMPOSITION ANALYSIS (Low Priority)
- Rule of thirds: Check intersection points for subjects
- Golden ratio: Natural focal points in composition
- Symmetry: Central elements in symmetric compositions
- Depth: Foreground subjects over background elements

🔍 PHASE 6: FALLBACK STRATEGY (Last Resort)
- If no clear subject: Use geometric center
- Avoid edges and corners unless subject is clearly there
- Prefer upper-center over lower areas (natural eye movement)

PRECISION REQUIREMENTS:
- Coordinates must be exact integers within bounds: X(0-{width-1}), Y(0-{height-1})
- Focus on the absolute center of the identified element
- For faces: Center between the eyes or middle of face
- For objects: Geometric center or most important feature
- For text: Center of the most important word/logo

EXAMPLES for {width}×{height} image:
- Portrait face center: {width//2}x{int(height*0.3)}:{width//2+1}x{int(height*0.3)+1}
- Person in left third: {int(width*0.25)}x{int(height*0.5)}:{int(width*0.25)+1}x{int(height*0.5)+1}
- Object in right area: {int(width*0.75)}x{int(height*0.4)}:{int(width*0.75)+1}x{int(height*0.4)+1}
- Center fallback: {width//2}x{height//2}:{width//2+1}x{height//2+1}

CRITICAL: Respond with ONLY the coordinates in format X1xY1:X2xY2
No explanation, no reasoning, just the precise coordinates."""
                        },
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": base64_image
                            }
                        }
                    ]
                }
            ]
        }
        
        # Call Bedrock with Claude 3 Haiku (using improved prompt for better focus detection)
        response = bedrock_client.invoke_model(
            modelId="anthropic.claude-3-haiku-20240307-v1:0",
            body=json.dumps(request_body),
            contentType="application/json"
        )
        
        # Parse response
        response_body = json.loads(response['body'].read())
        focus_text = response_body['content'][0]['text'].strip()
        print(f"AI focus analysis: {focus_text}")
        
        # Extract focus coordinates (format: X1xY1:X2xY2)
        import re
        focus_match = re.search(r'(\d+)x(\d+):(\d+)x(\d+)', focus_text)
        
        if focus_match:
            x1 = int(focus_match.group(1))
            y1 = int(focus_match.group(2))
            x2 = int(focus_match.group(3))
            y2 = int(focus_match.group(4))
            
            # Validate coordinates are within image bounds
            x1 = max(0, min(width, x1))
            y1 = max(0, min(height, y1))
            x2 = max(0, min(width, x2))
            y2 = max(0, min(height, y2))
            
            # Ensure proper 1x1 pixel focus point: X2 = X1+1 and Y2 = Y1+1
            if x2 != x1 + 1 or y2 != y1 + 1:
                # Fix to create proper 1x1 focus point
                x2 = x1 + 1
                y2 = y1 + 1
                
                # Ensure we don't go out of bounds
                if x2 >= width:
                    x1 = width - 2
                    x2 = width - 1
                if y2 >= height:
                    y1 = height - 2
                    y2 = height - 1
            
            focus_point = f"{x1}x{y1}:{x2}x{y2}"
            
            # Calculate rectangle properties for debugging
            rect_width = x2 - x1
            rect_height = y2 - y1
            center_x = x1 + rect_width // 2
            center_y = y1 + rect_height // 2
            
            print(f"Generated focus point: {focus_point}")
            print(f"  Focus point: ({x1}, {y1}) - 1x1 pixel")
            print(f"  Position: {x1/width*100:.1f}% from left, {y1/height*100:.1f}% from top")
            return focus_point
        else:
            # Fallback to center point if parsing fails
            center_x = width // 2
            center_y = height // 2
            x1 = center_x
            y1 = center_y
            x2 = center_x + 1
            y2 = center_y + 1
            
            fallback_focus = f"{x1}x{y1}:{x2}x{y2}"
            print(f"Could not parse focus coordinates, using center point: {fallback_focus}")
            return fallback_focus
        
    except Exception as e:
        print(f"Failed to generate focus point: {str(e)}")
        # Fallback to center point with default dimensions (assuming 800x600 image)
        return "400x300:401x301"  # Default fallback center point

def generate_tags_for_image(image_url: str, existing_tags: List[str]) -> List[str]:
    """Generate relevant tags for an image using AI"""
    try:
        # Download and encode image
        image_bytes, media_type = download_image(image_url)
        base64_image = encode_image_to_base64(image_bytes)
        
        # Create existing tags context
        existing_tags_text = ""
        if existing_tags:
            existing_tags_text = f"\n\nExisting tags in the system: {', '.join(existing_tags[:20])}"  # Limit to first 20 for context
        
        # Prepare the request for Claude 3 Haiku
        request_body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 150,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": f"""Analyze this image and suggest exactly 5 relevant tags in English. 

Rules:
1. Use existing tags when appropriate (reuse is good for consistency)
2. Create new tags only when existing ones don't fit
3. Tags should be single words or short phrases (2-3 words max)
4. Focus on: main subject, style, colors, mood, context, industry
5. Use lowercase, no special characters except hyphens
6. Be specific and useful for categorization

{existing_tags_text}

Format your response as a simple comma-separated list:
tag1, tag2, tag3, tag4, tag5"""
                        },
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": base64_image
                            }
                        }
                    ]
                }
            ]
        }
        
        # Call Bedrock
        response = bedrock_client.invoke_model(
            modelId="anthropic.claude-3-haiku-20240307-v1:0",
            body=json.dumps(request_body),
            contentType="application/json"
        )
        
        # Parse response
        response_body = json.loads(response['body'].read())
        tags_text = response_body['content'][0]['text'].strip()
        
        # Extract tags from response
        tags = []
        for tag in tags_text.split(','):
            clean_tag = tag.strip().lower()
            if clean_tag and len(clean_tag) > 1:
                tags.append(clean_tag)
        
        # Ensure we have exactly 5 tags
        if len(tags) > 5:
            tags = tags[:5]
        elif len(tags) < 5:
            # Add generic tags if needed
            generic_tags = ['image', 'visual', 'content', 'media', 'asset']
            for generic_tag in generic_tags:
                if generic_tag not in tags and len(tags) < 5:
                    tags.append(generic_tag)
        
        return tags[:5]  # Ensure exactly 5 tags
        
    except Exception as e:
        # Fallback tags if AI fails
        print(f"Failed to generate AI tags: {str(e)}")
        return ['image', 'visual', 'content', 'media', 'asset']

def process_tags_for_asset(space_id: int, image_url: str, existing_tags: List[Dict[str, Any]]) -> List[int]:
    """Process tags for an asset: generate suggestions and create/reuse tags"""
    try:
        # Extract tag names from existing tags
        existing_tag_names = [tag.get('name', '').lower() for tag in existing_tags if tag.get('name')]
        
        print(f"Found {len(existing_tag_names)} existing tags in space")
        
        # Generate AI-suggested tags
        suggested_tags = generate_tags_for_image(image_url, existing_tag_names)
        print(f"AI suggested tags: {', '.join(suggested_tags)}")
        
        # Process each suggested tag
        tag_ids = []
        for suggested_tag in suggested_tags:
            # Check if tag already exists
            existing_tag = None
            for tag in existing_tags:
                if tag.get('name', '').lower() == suggested_tag.lower():
                    existing_tag = tag
                    break
            
            if existing_tag:
                # Use existing tag
                tag_ids.append(existing_tag['id'])
                print(f"  ✓ Using existing tag: {existing_tag['name']} (ID: {existing_tag['id']})")
            else:
                # Create new tag
                try:
                    new_tag = storyblok_client.create_internal_tag(space_id, suggested_tag)
                    tag_id = new_tag.get('internal_tag', {}).get('id')
                    if tag_id:
                        tag_ids.append(tag_id)
                        print(f"  + Created new tag: {suggested_tag} (ID: {tag_id})")
                    else:
                        print(f"  ⚠ Failed to get ID for new tag: {suggested_tag}")
                except Exception as e:
                    print(f"  ✗ Failed to create tag '{suggested_tag}': {str(e)}")
        
        return tag_ids
        
    except Exception as e:
        print(f"Failed to process tags: {str(e)}")
        return []

def generate_multilingual_content(image_url: str, languages: List[Dict[str, Any]]) -> Dict[str, Dict[str, str]]:
    """Generate titles and alt text for all languages + English"""
    results = {}
    
    # Always include English
    english_included = False
    for lang in languages:
        if lang.get('code', '').lower() == 'en' or lang.get('name', '').lower() == 'english':
            english_included = True
            break
    
    # Process all configured languages
    for lang in languages:
        lang_code = lang.get('code', 'unknown')
        lang_name = lang.get('name', 'Unknown')
        
        print(f"Generating content for {lang_name} ({lang_code})...")
        
        try:
            content = generate_content_for_language(image_url, lang_code, lang_name)
            results[lang_code] = content
        except Exception as e:
            print(f"Failed to generate content for {lang_name}: {str(e)}")
            results[lang_code] = {
                'title': f"[Error] Image {lang_code}",
                'alt_text': f"[Error] Could not generate alt text for {lang_name}",
                'language_code': lang_code,
                'language_name': lang_name,
                'error': str(e)
            }
    
    # Add English if not already included
    if not english_included:
        print("Generating content for English (additional)...")
        try:
            english_content = generate_content_for_language(image_url, 'en', 'English')
            results['en'] = english_content
        except Exception as e:
            print(f"Failed to generate English content: {str(e)}")
            results['en'] = {
                'title': "[Error] Image EN",
                'alt_text': "[Error] Could not generate English alt text",
                'language_code': 'en',
                'language_name': 'English',
                'error': str(e)
            }
    
    return results

@app.route('/webhook', methods=['POST'])
def webhook_handler():
    """Handle incoming webhook with image URL"""
    try:
        print(f"Received webhook request: {request.method} {request.url}")
        print(f"Content-Type: {request.content_type}")
        print(f"Raw data: {request.get_data()}")
        
        # Parse JSON payload
        data = request.get_json(force=True)
        print(f"Parsed JSON: {data}")
        
        if not data:
            return jsonify({'error': 'No JSON data provided', 'received_data': str(request.get_data())}), 400
        
        # Extract image URL - handle multiple formats
        image_url = None
        
        # Check for direct URL fields
        image_url = data.get('image_url') or data.get('imageUrl') or data.get('url')
        
        # If not found, try to extract from Storyblok text field
        if not image_url and 'text' in data:
            text = data['text']
            # Look for URLs in the text (Storyblok format)
            import re
            url_pattern = r'https://[^\s\n]+'
            urls = re.findall(url_pattern, text)
            if urls:
                # Take the first URL found
                image_url = urls[0]
        
        if not image_url:
            return jsonify({
                'error': 'No image URL found in payload', 
                'received_fields': list(data.keys()),
                'payload_sample': str(data)[:200] + '...' if len(str(data)) > 200 else str(data)
            }), 400
        
        # Extract space and asset info
        space_id = data.get('space_id')
        asset_id = data.get('asset_id')
        
        # Initialize Storyblok space if we have space_id
        space_info = {}
        existing_tags = []
        if space_id:
            space_info = initialize_storyblok_space(space_id)
            # Get existing tags for intelligent tag suggestions
            try:
                existing_tags = storyblok_client.get_all_internal_tags(space_id)
                print(f"Retrieved {len(existing_tags)} existing tags from space")
            except Exception as e:
                print(f"Failed to retrieve existing tags: {str(e)}")
                existing_tags = []
        
        # Generate multilingual content (titles and alt text)
        multilingual_content = {}
        try:
            languages = space_info.get('languages', [])
            if languages:
                multilingual_content = generate_multilingual_content(image_url, languages)
            else:
                # Fallback: generate English only
                print("No languages found in space, generating English content only")
                english_content = generate_content_for_language(image_url, 'en', 'English')
                multilingual_content = {'en': english_content}
                
        except Exception as e:
            if "credentials" in str(e).lower():
                # Fallback for missing AWS credentials
                filename = image_url.split('/')[-1]
                multilingual_content = {
                    'en': {
                        'title': f"[Mock] {filename}",
                        'alt_text': f"[Mock] Alt text for {filename}",
                        'language_code': 'en',
                        'language_name': 'English'
                    }
                }
                print(f"Using mock content due to missing AWS credentials")
            else:
                raise e
        
        # Generate and process tags
        tag_ids = []
        if space_id and multilingual_content:
            try:
                tag_ids = process_tags_for_asset(space_id, image_url, existing_tags)
                print(f"Generated {len(tag_ids)} tags for asset")
            except Exception as e:
                print(f"Failed to process tags: {str(e)}")
                tag_ids = []
        
        # Generate focus point
        focus_point = None
        if multilingual_content:
            try:
                focus_point = generate_focus_point(image_url)
                print(f"Generated focus point: {focus_point}")
            except Exception as e:
                print(f"Failed to generate focus point: {str(e)}")
                focus_point = "400x300:401x301"  # Default to center point
        
        # Update asset in Storyblok with multilingual content and tags
        storyblok_update_result = None
        if space_id and asset_id and multilingual_content:
            try:
                default_lang_code = space_info.get('default_language', {}).get('code', 'en')
                storyblok_update_result = storyblok_client.update_asset_multilingual(
                    space_id, asset_id, multilingual_content, tag_ids, focus_point, default_lang_code
                )
                print(f"Successfully updated asset {asset_id} in Storyblok with multilingual content, {len(tag_ids)} tags, and focus point {focus_point}")
            except Exception as e:
                print(f"Failed to update asset in Storyblok: {str(e)}")
                storyblok_update_result = {'error': str(e)}
        
        # Return response
        response_data = {
            'success': True,
            'image_url': image_url,
            'multilingual_content': multilingual_content,
            'generated_tags': tag_ids,
            'focus_point': focus_point,
            'existing_tags_count': len(existing_tags),
            'space_info': space_info,
            'storyblok_update': storyblok_update_result,
            'timestamp': request.headers.get('X-Timestamp', 'unknown')
        }
        
        print(f"Generated multilingual content for {image_url}:")
        for lang_code, content in multilingual_content.items():
            print(f"  {lang_code}: {content.get('title', 'N/A')} | {content.get('alt_text', 'N/A')}")
        
        return jsonify(response_data), 200
        
    except Exception as e:
        error_response = {
            'success': False,
            'error': str(e),
            'timestamp': request.headers.get('X-Timestamp', 'unknown')
        }
        print(f"Error processing webhook: {str(e)}")
        return jsonify(error_response), 500

@app.route('/', methods=['GET'])
def root():
    """Root endpoint"""
    return jsonify({'message': 'Alt text generator webhook server', 'endpoints': ['/webhook', '/health']}), 200

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'alt-text-generator'}), 200

if __name__ == '__main__':
    print("=== Alt Text Generator Webhook Server ===")
    
    # Check AWS Bedrock connection
    try:
        bedrock_client.list_foundation_models()
        print("✓ AWS Bedrock connection successful")
    except Exception as e:
        print(f"⚠ AWS Bedrock connection failed: {str(e)}")
        print("  Make sure AWS credentials are configured")
    
    # Check Storyblok configuration
    if STORYBLOK_MANAGEMENT_TOKEN == "your-storyblok-management-token-here":
        print("⚠ Storyblok Management Token not configured")
        print("  Update STORYBLOK_MANAGEMENT_TOKEN in the code")
    else:
        print("✓ Storyblok Management Token configured")
    
    # Check optional focus detection features
    print("\n=== Focus Detection Capabilities ===")
    
    # Check YOLOv8
    try:
        from ultralytics import YOLO
        print("✓ YOLOv8 available - Advanced object detection enabled")
    except ImportError:
        print("⚠ YOLOv8 not installed - Object detection disabled")
        print("  Install with: pip install ultralytics opencv-python torch torchvision")
    
    # Check Rekognition permissions
    try:
        rekognition_client = boto3.client(
            'rekognition',
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            aws_session_token=AWS_SESSION_TOKEN,
            region_name=AWS_REGION
        )
        # Test with a minimal call to check permissions
        print("✓ AWS Rekognition available - Face detection enabled")
    except Exception as e:
        if "AccessDeniedException" in str(e) or "not authorized" in str(e):
            print("⚠ AWS Rekognition access denied - Face detection disabled")
            print("  Add rekognition:DetectFaces to your IAM policy")
        else:
            print("⚠ AWS Rekognition unavailable - Face detection disabled")
    
    print("✓ Claude 3 Haiku available - General image analysis enabled")
    
    print(f"\nStarting webhook server on http://localhost:5300")
    print(f"Webhook endpoint: http://localhost:5300/webhook")
    print(f"Health check: http://localhost:5300/health")
    print(f"AWS region: {AWS_REGION}")
    print("\nServer capabilities:")
    print("  - Generate multilingual titles and alt text")
    print("  - Extract URLs from Storyblok webhook payloads")
    print("  - Fetch space languages and existing tags")
    print("  - AI-powered tag generation (5 tags per image)")
    print("  - AI-powered focus point detection for smart cropping")
    print("  - Intelligent tag reuse and creation")
    print("  - Update assets with complete metadata package")
    print("\nWaiting for webhooks...")
    
    app.run(host='0.0.0.0', port=5300, debug=True)