from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.agents import ask_agent
from typing import List, Dict, Optional, Any, Union

class ChatHistoryItem(BaseModel):
    role: str
    content: str
    context: Optional[Dict[str, Any]] = None

class ChatRequest(BaseModel):
    message: str
    agent: str = "product_expert"  # Optional, default to product_expert
    latitude: float | None = None
    longitude: float | None = None
    chat_history: Optional[List[ChatHistoryItem]] = None
    cart_data: Optional[Dict[str, Any]] = None

class Product(BaseModel):
    sku: str
    name: str
    price: float
    originalPrice: Optional[float] = None
    discount: Optional[float] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    currency: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    colors: Optional[List[str]] = None
    material: Optional[List[str]] = None
    brand: Optional[str] = None
    occasion: Optional[List[str]] = None
    sleeveType: Optional[str] = None
    neckline: Optional[str] = None
    fit: Optional[str] = None
    embellishment: Optional[List[str]] = None
    rating: Optional[float] = None
    reviewCount: Optional[int] = None
    productUrl: Optional[str] = None
    imageUrl: Optional[List[str]] = None
    image: Optional[str] = None
    inStock: Optional[bool] = None
    sizes: Optional[List[str]] = None

class CartItem(BaseModel):
    product: Product
    quantity: int
    selectedColor: Optional[str] = None
    selectedSize: Optional[str] = None

class ChatContext(BaseModel):
    recent_products: List[Product] = []
    last_product_query: str = ""
    conversation_turn: int = 0
    last_product_inquired: Optional[Dict[str, str]] = None

class ProductResponse(BaseModel):
    message: str
    products: List[Product]
    context: Optional[ChatContext] = None
    cart: Optional[List[CartItem]] = None

class TextResponse(BaseModel):
    text: str
    context: Optional[ChatContext] = None
    cart: Optional[List[CartItem]] = None

class ChatResponse(BaseModel):
    reply: Union[str, ProductResponse, TextResponse]

router = APIRouter()

@router.post("/", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    try:
        print("=== Chat Endpoint Debug ===")
        print("Request message:", request.message)
        print("Request agent:", request.agent)
        print("Request latitude:", request.latitude)
        print("Request longitude:", request.longitude)
        print("Request chat_history type:", type(request.chat_history))
        print("Request cart_data:", request.cart_data)
        # print("Request chat_history:", request.chat_history)  # Commented out large log
        
        # Convert ChatHistoryItem objects to dict format for ask_agent
        chat_history_dict = []
        if request.chat_history:
            for item in request.chat_history:
                chat_history_dict.append({
                    "role": item.role,
                    "content": item.content,
                    "context": item.context
                })
        print("Converted chat_history length:", len(chat_history_dict))
        
        print("Type of Request cart_data:", type(request.cart_data))

        result = ask_agent(
            message=request.message,
            chat_history=chat_history_dict,
            latitude=request.latitude,
            longitude=request.longitude,
            cart_data=request.cart_data
        )
        
        print("Agent response type:", type(result))
        print("Agent response:", result)  # Debug log
        
        # If result is a dictionary with products
        if isinstance(result, dict) and 'products' in result:
            # First ensure all products have required fields
            for product in result['products']:
                # Initialize optional lists if they're None
                product['tags'] = product.get('tags') or []
                product['colors'] = product.get('colors') or []
                product['material'] = product.get('material') or []
                product['occasion'] = product.get('occasion') or []
                product['embellishment'] = product.get('embellishment') or []
                product['sizes'] = product.get('sizes') or []
                product['imageUrl'] = product.get('imageUrl') or []
                product['sku'] = product.get('sku') or ''
            
            # Create context if available
            context = None
            if 'context' in result and result['context']:
                context = ChatContext(
                    recent_products=result['context'].get('recent_products', []),
                    last_product_query=result['context'].get('last_product_query', ''),
                    conversation_turn=result['context'].get('conversation_turn', 0),
                    last_product_inquired=result['context'].get('last_product_inquired')
                )
            
            
            # Create ProductResponse
            response = ProductResponse(
                message=result.get('message', 'Here are some products that match your request:'),
                products=result['products'],
                context=context,
                cart=result.get('cart', {})
            )
            
            print("Formatted response:", response)  # Debug log
            return ChatResponse(reply=response)
        
        # If result is a dictionary with answer (text response)
        if isinstance(result, dict) and 'answer' in result:
            # Create context if available
            context = None
            if 'context' in result and result['context']:
                context = ChatContext(
                    recent_products=result['context'].get('recent_products', []),
                    last_product_query=result['context'].get('last_product_query', ''),
                    conversation_turn=result['context'].get('conversation_turn', 0),
                    last_product_inquired=result['context'].get('last_product_inquired')
                )
            
            # Create TextResponse with context
            text_response = TextResponse(
                text=result['answer'],
                context=context,
                cart=result.get('cart', {})
            )
            
            return ChatResponse(reply=text_response)
        
        # If result is a string (fallback for backward compatibility)
        if isinstance(result, str):
            return ChatResponse(reply=result)
            
        # If result is None or unknown format
        return ChatResponse(reply="I'm sorry, I couldn't process your request properly.")

    except Exception as e:
        print(f"=== Error in chat_endpoint ===")
        print(f"Error type: {type(e)}")
        print(f"Error message: {str(e)}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))
