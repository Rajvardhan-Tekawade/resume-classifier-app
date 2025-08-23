"""
Test script to check available Gemini models
Run this script separately to see which models are available with your API key
"""

import os
from dotenv import load_dotenv
import google.generativeai as genai

# Load environment variables
load_dotenv()

def test_gemini_models():
    """Test different Gemini model configurations"""
    api_key = os.getenv('GEMINI_API_KEY')
    
    if not api_key:
        print("❌ GEMINI_API_KEY not found in environment variables")
        return
    
    print(f"✅ Found API key: {api_key[:10]}...")
    
    # Configure Gemini
    genai.configure(api_key=api_key)
    
    # List all available models
    try:
        print("\n🔍 Listing all available models:")
        models = genai.list_models()
        for model in models:
            print(f"   📋 {model.name} - {model.display_name}")
            if hasattr(model, 'supported_generation_methods'):
                print(f"      Supports: {model.supported_generation_methods}")
        print()
    except Exception as e:
        print(f"❌ Error listing models: {e}")
    
    # Test specific model names
    model_names_to_test = [
        'gemini-1.5-flash',
        'gemini-1.5-pro',
        'gemini-1.0-pro',
        'gemini-pro',
        'models/gemini-1.5-flash',
        'models/gemini-1.5-pro', 
        'models/gemini-1.0-pro',
        'models/gemini-pro'
    ]
    
    print("🧪 Testing model initialization:")
    working_models = []
    
    for model_name in model_names_to_test:
        try:
            model = genai.GenerativeModel(model_name)
            print(f"   ✅ {model_name} - SUCCESS")
            working_models.append(model_name)
        except Exception as e:
            print(f"   ❌ {model_name} - FAILED: {e}")
    
    # Test content generation with working models
    if working_models:
        print(f"\n🚀 Testing content generation with first working model: {working_models[0]}")
        try:
            model = genai.GenerativeModel(working_models[0])
            response = model.generate_content("Say hello in a professional manner for a job search application.")
            print(f"   ✅ Content generation successful!")
            print(f"   📝 Response: {response.text}")
        except Exception as e:
            print(f"   ❌ Content generation failed: {e}")
    else:
        print("\n❌ No working models found!")
    
    return working_models

if __name__ == "__main__":
    print("🔧 Gemini API Model Tester")
    print("=" * 40)
    working_models = test_gemini_models()
    
    if working_models:
        print(f"\n✅ Working models found: {working_models}")
        print(f"💡 Recommended model to use: {working_models[0]}")
    else:
        print("\n❌ No working models found. Please check:")
        print("   1. Your API key is valid")
        print("   2. You have access to Gemini API")
        print("   3. Your API quota is not exceeded")
        print("   4. Try visiting https://ai.google.dev/ to check your API status")