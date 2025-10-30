# 🎨 Storyblok AI Asset Enrichment Webhook

**Automatically enrich your Storyblok assets with AI-generated multilingual metadata, smart tags, and intelligent focus points.**

Transform your Storyblok asset workflow with this intelligent webhook that processes uploaded images and automatically generates:
- **Multilingual titles and alt text** in all your space languages
- **Contextual tags** for better asset organization  
- **Smart focus points** for responsive image cropping
- **Complete asset metadata** following Storyblok best practices

## 🎯 Perfect for Storyblok Users

### **🚀 Instant Asset Enhancement**
When you upload an image to Storyblok, this webhook automatically:
1. **Detects the upload** via Storyblok webhook
2. **Analyzes the image** using advanced AI models
3. **Generates metadata** in all your space languages
4. **Updates the asset** with complete information
5. **Creates/assigns tags** for better organization

### **🌍 Multilingual by Design**
- **Respects your Storyblok space languages** - Generates content for every configured language
- **Always includes English** - Ensures international accessibility
- **Proper i18n format** - Uses Storyblok's `__i18n__` field structure
- **Snake case conversion** - Handles language codes correctly (es-ES → es_es)

### **🎯 Smart Focus Points for Responsive Images**
- **Intelligent cropping** - AI detects faces, people, and important objects
- **Storyblok format** - Uses exact coordinate format Storyblok expects
- **Multi-tier detection** - YOLOv8 → Rekognition → Claude → Center fallback
- **Perfect for responsive design** - Ensures important content stays visible

### **🏷️ Contextual Tagging System**
- **Analyzes image content** - AI understands what's in your images
- **Reuses existing tags** - Maintains consistency across your space
- **Creates new tags** - When existing ones don't fit the content
- **5 tags per image** - Optimal for organization without clutter

## 🛠️ Storyblok Integration Setup

### **Step 1: Get Your Storyblok Management Token**
1. Go to your Storyblok space → **Settings** → **Access Tokens**
2. Create a new **Management Token** with these permissions:
   - `read:assets` - Read asset information
   - `write:assets` - Update assets with metadata
   - `read:internal_tags` - Read existing tags
   - `write:internal_tags` - Create new tags
3. Copy the token for configuration

### **Step 2: Configure AWS Bedrock**
```bash
# Set your AWS credentials
export AWS_ACCESS_KEY_ID="your-access-key"
export AWS_SECRET_ACCESS_KEY="your-secret-key"
export AWS_REGION="us-east-1"

# Ensure Claude 3 Haiku is enabled in your AWS Bedrock console
```

### **Step 3: Install and Configure**
```bash
# Clone and install
git clone <repository>
cd storyblok-ai-webhook
pip install -r requirements.txt

# Update webhook_server.py with your Storyblok token
STORYBLOK_MANAGEMENT_TOKEN = "your-management-token-here"

# Start the webhook server
python webhook_server.py
```

### **Step 4: Set Up Storyblok Webhook**
1. In Storyblok, go to **Settings** → **Webhooks**
2. Create a new webhook with:
   - **Story published**: ❌ (not needed)
   - **Story unpublished**: ❌ (not needed)  
   - **Story deleted**: ❌ (not needed)
   - **Asset uploaded**: ✅ **Enable this**
   - **Asset replaced**: ✅ **Enable this**
   - **Asset deleted**: ❌ (not needed)
3. **Endpoint URL**: `https://your-domain.com/webhook` (use ngrok for local testing)
4. **Secret**: Optional but recommended for security

### **Step 5: Test with ngrok (Local Development)**
```bash
# Install ngrok for local testing
npm install -g ngrok

# Expose your local webhook
ngrok http 5300

# Use the ngrok URL in your Storyblok webhook settings
# Example: https://abc123.ngrok.io/webhook
```

## 🎬 How It Works

### **Automatic Storyblok Integration**
When you upload an image to Storyblok, the webhook automatically receives:

```json
{
  "text": "User created Asset image.webp\nhttps://a.storyblok.com/f/288165435543187/840x477/abc123/image.webp",
  "action": "created", 
  "asset_id": 107075142255574,
  "space_id": 288165435543187
}
```

The webhook then:
1. **Extracts image dimensions** from the Storyblok URL (`840x477`)
2. **Fetches space languages** from Storyblok Management API
3. **Analyzes the image** using AI models
4. **Generates multilingual content** for all space languages + English
5. **Creates contextual tags** (reusing existing ones when possible)
6. **Calculates smart focus point** for responsive cropping
7. **Updates the Storyblok asset** with all metadata

### **Result: Fully Enriched Asset**
Your Storyblok asset gets updated with:

```json
{
  "title": "Young Woman Smiles at Phone",
  "alt": "A young woman with long dark hair smiles at her phone, wearing a bright yellow sweater.",
  "focus": "300x150:301x151",
  "internal_tag_ids": [107087610312257, 107087610619458, 107087610938947],
  "meta_data": {
    "title": "Young Woman Smiles at Phone",
    "alt": "A young woman with long dark hair smiles at her phone, wearing a bright yellow sweater.",
    "title__i18n__es_es": "Una sonrisa alegre",
    "alt__i18n__es_es": "Mujer con cabello oscuro y ropa amarilla sonriendo mientras mira su teléfono móvil.",
    "title__i18n__de_de": "Lächelnde Frau mit Telefon",
    "alt__i18n__de_de": "Eine junge Frau mit langen dunklen Haaren lächelt auf ihr Telefon und trägt einen gelben Pullover."
  },
  "internal_tags_list": [
    {"id": 107087610312257, "name": "smiling-woman"},
    {"id": 107087610619458, "name": "yellow-sweater"}, 
    {"id": 107087610938947, "name": "mobile-phone"}
  ]
}
```

### **Testing Your Setup**
```bash
# Test Storyblok integration
python test_multilingual.py

# Test focus detection accuracy  
python test_focus_accuracy.py

# Test tag generation
python test_yolo_priorities.py

# Health check
curl http://localhost:5300/health
```

## 🎯 Storyblok Focus Points

### **Perfect Responsive Images**
The webhook generates precise focus points that work seamlessly with Storyblok's image service:

```
Original: https://a.storyblok.com/f/123/840x477/abc/image.webp
Cropped:  https://a.storyblok.com/f/123/400x300/abc/image.webp/m/300x150:301x151
```

### **AI Detection Priority**
1. **YOLOv8 Object Detection** - Detects people, animals, vehicles with smart prioritization
2. **AWS Rekognition** - Industry-leading face detection for portraits  
3. **Claude 3 Haiku** - Contextual analysis for artistic and complex compositions
4. **Center Fallback** - Geometric center when no objects detected

### **Priority System**
```
Priority 10: People (faces, humans)
Priority 8:  Pets (cats, dogs, birds)  
Priority 7:  Farm animals (horses, cows)
Priority 6:  Vehicles & wild animals
Priority 5:  Sports & recreation
Priority 4:  Food & interactive objects
Priority 3:  Furniture
Priority 2:  Electronics & household items
```

## 🏷️ Smart Storyblok Tagging

### **Intelligent Tag Management**
- **Analyzes existing tags** in your Storyblok space
- **Reuses relevant tags** for consistency
- **Creates new tags** only when needed
- **5 tags per image** - optimal for organization
- **English language** - consistent across all spaces

### **Tag Examples**
```
Portrait → "smiling-woman", "yellow-sweater", "mobile-phone", "casual-fashion", "outdoor-setting"
Pet Photo → "golden-retriever", "dog-portrait", "outdoor", "natural-light", "pet-photography"  
Food → "pizza", "italian-food", "restaurant", "dining", "food-photography"
```

## 🌍 Multilingual Content for Global Brands

### **Automatic Language Detection**
- **Reads your Storyblok space languages** automatically
- **Generates native content** for each language
- **Cultural adaptation** - not just translation
- **Always includes English** for international reach

### **Storyblok i18n Format**
```json
{
  "title": "English Title",
  "alt": "English Alt Text",
  "meta_data": {
    "title__i18n__es_es": "Título en Español",
    "alt__i18n__es_es": "Texto alternativo en español",
    "title__i18n__de_de": "Deutscher Titel", 
    "alt__i18n__de_de": "Deutscher Alt-Text"
  }
}
```

## 📋 Requirements & Compatibility

### **Storyblok Requirements**
- **Management API Token** with asset read/write permissions
- **Webhook configuration** for asset upload events
- **Space with configured languages** (optional - English always included)

### **AWS Requirements** 
- **AWS Bedrock access** with Claude 3 Haiku enabled
- **IAM permissions** for `bedrock:InvokeModel`
- **Optional**: Rekognition permissions for enhanced face detection

### **Optional Enhancements**
- **YOLOv8**: `pip install ultralytics opencv-python torch torchvision`
- **Enhanced face detection**: Add `rekognition:DetectFaces` IAM permission

### **Supported Storyblok Assets**
- **Image formats**: JPEG, PNG, GIF, WebP
- **Storyblok CDN URLs** - Optimized dimension extraction
- **Any public image URL** - Fallback support
- **File size**: Up to 5MB (AWS Bedrock limit)

## 🚀 Production Deployment

### **Recommended Architecture**
```
Storyblok → Webhook → Your Server → AWS Bedrock → Storyblok Management API
```

### **Deployment Options**
- **AWS Lambda** - Serverless, scales automatically
- **Docker Container** - Easy deployment anywhere
- **Traditional Server** - VPS, dedicated server
- **Vercel/Netlify** - Serverless functions

### **Security Best Practices**
- **Use HTTPS** for webhook endpoints
- **Validate webhook signatures** (Storyblok secret)
- **Rotate API tokens** regularly
- **Monitor usage** and set up alerts
- **Use environment variables** for sensitive data

---

**Ready to supercharge your Storyblok assets with AI? 🚀**

This webhook transforms your asset management workflow, automatically enriching every uploaded image with professional-quality metadata in multiple languages. Perfect for global brands, e-commerce, and content-heavy applications.