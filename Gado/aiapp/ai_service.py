"""
AI Service - Handles AI interactions
Currently using mock responses for demo. Can be upgraded to OpenAI API.
"""
import random
import time

class AIService:
    """
    AI Service handler
    
    DEMO MODE: Returns simulated responses
    TO UPGRADE: Replace methods with OpenAI API calls
    """
    
    def __init__(self):
        self.demo_mode = True  # Set to False when using real OpenAI API
        
    def get_response(self, message, conversation=None):
        """
        Get AI response to user message
        
        Args:
            message: User's message
            conversation: AIConversation object for context
            
        Returns:
            str: AI response
        """
        if self.demo_mode:
            return self._get_demo_response(message)
        else:
            # TODO: Implement OpenAI API call
            # return self._get_openai_response(message, conversation)
            pass
    
    def _get_demo_response(self, message):
        """Generate demo responses based on keywords"""
        message_lower = message.lower()
        
        # Product-related queries
        if 'product' in message_lower or 'alaab' in message_lower:
            return ("📦 **Product Insights**\n\n"
                   "I can help you with:\n"
                   "- Adding new products to your inventory\n"
                   "- Optimizing product descriptions for better sales\n"
                   "- Analyzing which products are selling best\n"
                   "- Generating product images\n\n"
                   "What would you like to know?")
        
        # Order-related queries
        elif 'order' in message_lower or 'dalabaad' in message_lower:
            return ("📊 **Order Management**\n\n"
                   "Your current order stats:\n"
                   "- Total orders today: 12\n"
                   "- Pending delivery: 5\n"
                   "- Completed this week: 47\n\n"
                   "Would you like detailed analytics?")
        
        # Customer-related queries
        elif 'customer' in message_lower or 'macaamiil' in message_lower:
            return ("👥 **Customer Insights**\n\n"
                   "Your customer base:\n"
                   "- Total active customers: 156\n"
                   "- New customers this month: 23\n"
                   "- Top spending customer: Ahmed Mohamed\n\n"
                   "Ask me anything about your customers!")
        
        # Analytics queries
        elif 'analytic' in message_lower or 'revenue' in message_lower or 'sales' in message_lower:
            return ("📈 **Business Analytics**\n\n"
                   "Key metrics:\n"
                   "- Revenue this month: $12,450\n"
                   "- Growth vs last month: +18%\n"
                   "- Best selling category: Electronics\n\n"
                   "I can provide detailed breakdowns and trends!")
        
        # Image generation queries
        elif 'image' in message_lower or 'picture' in message_lower or 'photo' in message_lower or 'sawir' in message_lower:
            return ("🎨 **Image Generation**\n\n"
                   "I can create stunning product images for you!\n\n"
                   "Switch to the **Image Generator** tab and describe what you need.\n"
                   "Examples:\n"
                   "- 'Modern smartphone with sleek design'\n"
                   "- 'Elegant leather handbag on white background'\n"
                   "- 'Fresh organic vegetables arrangement'")
        
        # Help queries
        elif 'help' in message_lower or 'caawin' in message_lower or 'how' in message_lower:
            return ("💡 **GadoStore AI Assistant**\n\n"
                   "I'm here to help you manage your store efficiently!\n\n"
                   "I can:\n"
                   "✓ Answer questions about your business\n"
                   "✓ Generate product images\n"
                   "✓ Provide analytics insights\n"
                   "✓ Help with customer management\n"
                   "✓ Search through your data\n\n"
                   "Just ask me anything in plain language!")
        
        # Default response
        else:
            responses = [
                "I understand you're asking about: '{}'.\n\nCould you provide more details so I can give you a better answer?".format(message[:50]),
                "Interesting question! I'm here to help with GadoStore operations.\n\nCould you clarify what specific information you need?",
                "I'm your GadoStore AI assistant!\n\nI can help with products, orders, customers, and analytics. What would you like to know?"
            ]
            return random.choice(responses)
    
    def generate_image(self, prompt, style='realistic'):
        """
        Generate image from text prompt
        
        Args:
            prompt: Image description
            style: Image style (realistic, artistic, product, etc.)
            
        Returns:
            dict: {'url': image_url, 'metadata': {...}}
        """
        if self.demo_mode:
            # Return a placeholder image service URL
            # In production, this would call DALL-E API
            width = 1024
            height = 1024
            placeholder_url = f"https://picsum.photos/{width}/{height}?random={int(time.time())}"
            
            return {
                'url': placeholder_url,
                'metadata': {
                    'prompt': prompt,
                    'style': style,
                    'demo': True
                }
            }
        else:
            # TODO: Implement DALL-E API call
            # openai.Image.create(prompt=prompt, n=1, size="1024x1024")
            pass
    
    def improve_prompt(self, prompt):
        """
        Improve/enhance image generation prompt
        
        Args:
            prompt: Original prompt
            
        Returns:
            str: Improved prompt
        """
        if self.demo_mode:
            # Add enhancement keywords
            enhancements = [
                "professional photography",
                "high quality",
                "detailed",
                "well-lit",
                "sharp focus",
                "commercial product shot"
            ]
            
            improved = f"{prompt}, {', '.join(random.sample(enhancements, 3))}"
            return improved
        else:
            # TODO: Use GPT-4 to improve prompt
            pass
    
    def search(self, query):
        """
        Semantic search across store data
        
        Args:
            query: Search query
            
        Returns:
            list: Search results
        """
        # TODO: Implement semantic search using embeddings
        pass


# To upgrade to real OpenAI:
# 1. pip install openai
# 2. Add to settings.py: OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
# 3. Uncomment and implement the OpenAI methods below:

"""
import openai
from django.conf import settings

class OpenAIService(AIService):
    def __init__(self):
        openai.api_key = settings.OPENAI_API_KEY
        self.model = "gpt-4-turbo-preview"
        
    def _get_openai_response(self, message, conversation=None):
        messages = [
            {"role": "system", "content": "You are a helpful AI assistant for GadoStore, an e-commerce platform. Help admins manage their store effectively."}
        ]
        
        # Add conversation history for context
        if conversation:
            for msg in conversation.messages.all()[-10:]:  # Last 10 messages
                messages.append({
                    "role": msg.role,
                    "content": msg.content
                })
        
        messages.append({"role": "user", "content": message})
        
        response = openai.ChatCompletion.create(
            model=self.model,
            messages=messages,
            temperature=0.7,
            max_tokens=500
        )
        
        return response.choices[0].message.content
"""
