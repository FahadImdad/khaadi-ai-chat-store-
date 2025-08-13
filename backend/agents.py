import ast
import os
import json
import sqlite3
import langgraph
import uuid
import asyncio
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, ValidationError
from typing import Tuple, TypedDict, Optional, List, Dict, Any, Union
from langchain_community.vectorstores import FAISS
from langchain_openai import AzureOpenAIEmbeddings, AzureChatOpenAI
from dotenv import load_dotenv
from datetime import datetime
from langgraph.graph import StateGraph, END
from langchain.tools import Tool
from langchain.agents import initialize_agent
from langchain.memory import ConversationBufferMemory
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_community.utilities import SQLDatabase
from langchain.agents.agent_toolkits import create_sql_agent
from langchain.agents import AgentExecutor
from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain.agents import tool
from langchain.output_parsers import PydanticOutputParser
from langchain.schema import AIMessage, HumanMessage
from langchain_core.messages.base import BaseMessage
from langgraph.prebuilt.chat_agent_executor import AgentState
from langmem.short_term import RunningSummary
from langmem.short_term import SummarizationNode
from langchain_core.messages.utils import count_tokens_approximately
from langgraph.prebuilt import create_react_agent
from langchain.memory import ConversationBufferMemory
from langchain.memory.chat_message_histories import ChatMessageHistory
from langchain.agents import initialize_agent
from langgraph.graph import MessagesState
from langchain.schema import SystemMessage
from rapidfuzz import fuzz, process

import re
import requests
from pathlib import Path

# --- Optional: Import guardrails if available ---
try:
    from backend.utils.guardrails import contains_forbidden_content
except ImportError:
    def contains_forbidden_content(text):
        return False

# --- Load environment variables ---
BASE_DIR = os.path.dirname(__file__)
DATA_DIR = os.path.join(BASE_DIR, 'data') if 'data' in os.listdir(BASE_DIR) else os.path.join(os.path.dirname(BASE_DIR), 'data')
INDEX_PATH = os.path.join(DATA_DIR, 'faiss_index')
DB_PATH = os.path.join(DATA_DIR, 'products.db')
dotenv_path = os.path.join(BASE_DIR, '.env') if os.path.exists(os.path.join(BASE_DIR, '.env')) else os.path.join(os.path.dirname(BASE_DIR), '.env')
load_dotenv(dotenv_path)

azure_api_key = os.getenv("AZURE_OPENAI_KEY")
azure_api_version = os.getenv("AZURE_OPENAI_API_VERSION")
azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
azure_deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT")

if not azure_api_key or not azure_api_version or not azure_endpoint or not azure_deployment:
    raise RuntimeError("Missing Azure OpenAI environment variables.")

# --- Load FAISS index and SQLite DB ---
embeddings = AzureOpenAIEmbeddings(
    azure_endpoint=azure_endpoint,
    api_key=azure_api_key,
    api_version=azure_api_version,
    model="text-embedding-ada-002"
)
vectordb = FAISS.load_local(INDEX_PATH, embeddings, allow_dangerous_deserialization=True)

# --- LLM Setup ---
llm = AzureChatOpenAI(
    azure_deployment=azure_deployment,
    azure_endpoint=azure_endpoint,
    api_key=azure_api_key,
    api_version=azure_api_version,
    temperature=0.2,
    model="gpt-4.1-mini"
)

# --- Pydantic Models ---
class ProductOut(BaseModel):
    sku: str
    name: str  # This will be mapped from 'title' in the JSON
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

class FeatureExtraction(BaseModel):
    semantic: str = Field(..., description="Semantic features for product search (e.g. color, design, type)")
    min_price: Optional[float] = Field(None, description="Minimum price if specified")
    max_price: Optional[float] = Field(None, description="Maximum price if specified")
    sizes: Optional[List[str]] = Field(None, description="List of sizes (e.g. S, M, L, XL, XXL)")
    min_rating: Optional[float] = Field(None, description="Minimum rating if specified (1-5 scale, use 4.0 for 'high rated', 4.5 for 'very high rated')")
    max_rating: Optional[float] = Field(None, description="Maximum rating if specified (1-5 scale)")
    min_discount: Optional[float] = Field(None, description="Minimum discount percentage if specified (0-100 scale, use 10 for 'discounted', 20 for 'high discount')")
    max_discount: Optional[float] = Field(None, description="Maximum discount percentage if specified (0-100 scale)")
    materials: Optional[List[str]] = Field(None, description="List of materials (e.g. Cotton, Silk, Cambric, Lawn)")
    brands: Optional[List[str]] = Field(None, description="List of brands (e.g. Khaadi)")
    occasions: Optional[List[str]] = Field(None, description="List of occasions (e.g. Casual, Festive, Office Wear, Daily Wear)")
    sleeve_types: Optional[List[str]] = Field(None, description="List of sleeve types (e.g. Full Sleeve, Sleeveless)")
    necklines: Optional[List[str]] = Field(None, description="List of neckline types (e.g. Round Neck, V-Cut)")
    fits: Optional[List[str]] = Field(None, description="List of fit types (e.g. Regular Fit, Smart Fit)")
    embellishments: Optional[List[str]] = Field(None, description="List of embellishments (e.g. Embroidered, Printed, Plain)")

# --- Output Parsers ---
product_parser = PydanticOutputParser(pydantic_object=ProductOut)
feature_parser = PydanticOutputParser(pydantic_object=FeatureExtraction)

# --- Size Normalization Mapping ---
SIZE_MAP = {
    "small": "S", "s": "S", "xs": "S", "extra small": "S",
    "medium": "M", "m": "M",
    "large": "L", "l": "L",
    "extra large": "XL", "x-large": "XL", "xl": "XL",
    "extra extra large": "XXL", "xxl": "XXL", "x x l": "XXL", "x-x-l": "XXL"
}

def normalize_sizes(sizes):
    normalized = set()
    for size in sizes:
        key = size.strip().lower()
        normalized.add(SIZE_MAP.get(key, key.upper()))
    return list(normalized)




# --- Pydantic Models for API ---
class QueryRequest(BaseModel):
    query: str
    history: Optional[List[Dict[str, Any]]] = None

# CheckoutRequest model removed - now defined in orders.py

# --- LangChain Tools ---
def vector_tool(query: str):
    """
    Retrieval Tool
    Performs a semantic similarity search in the product vector store.
    Input: A user query describing product features, style, or category.
    Output: A list of product dictionaries (from the original product JSON) that are semantically similar to the query.
    """
    print(f"[Vector Tool] Searching for: {query}")
    results = vectordb.similarity_search(query, k=10)
    return [doc.metadata.get('product_json', {}) for doc in results]

vector_search_tool = Tool.from_function(
    name="VectorSearch",
    func=vector_tool,
    description=(
        "Performs a semantic similarity search in the product vector store. "
        "Input: A user query describing product features, style, or category. "
        "Output: A list of product dictionaries (from the original product JSON) that are semantically similar to the query."
    )
)

# --- SQLDatabaseToolkit Tools ---
db = SQLDatabase.from_uri(f"sqlite:///{DB_PATH}")
# toolkit = SQLDatabaseToolkit(db=db, llm=llm)
# sql_tools = toolkit.get_tools()
# for tool in sql_tools:
#     tool.description = (
#         "Queries the product SQL database for products matching price, size, or category criteria. "
#         "Input: SQL query or structured filter. Output: List of product dictionaries from the database."
#     )
sql_agent_executor: AgentExecutor = create_sql_agent(
    llm=llm,
    db=db,
    agent_type="openai-tools",  # or zero-shot-react-description
    verbose=True,
    handle_parsing_errors=True
) 

sql_tool = Tool.from_function(
    name="ProductSQLTool",
    func=lambda q: sql_agent_executor.invoke({"input": q})["output"],
    description="Fetches product sizes, colors, materials, and availability from the product database."
)

# --- Product Info Tool (as Tool.from_function, not @tool) ---
# def product_info_tool_function(query: str) -> str:
#     """
#     Answers questions about products, product categories, or store policies. Will not answer anything else.
#     Input: A user question about products, categories, or store policies.
#     Output: A natural language answer, or a polite refusal if the question is out of scope.
#     """
#     if contains_forbidden_content(query):
#         return "Sorry, your query contains forbidden content."
#     prompt = (
#         "You are a helpful assistant for an e-commerce store. Only answer questions about products, product categories, or store policies.\n"
#         "If the query is not about these topics, politely refuse to answer.\n"
#         f"Query: {query}"
#     )
#     return llm.invoke(prompt).content

# product_info_tool = Tool.from_function(
#     name="ProductInfo",
#     func=product_info_tool_function,
#     description=(
#         "Answers questions about products, product categories, or store policies. "
#         "Input: user question as a string. Output: answer string."
#     )
# )

# --- Billing Tool ---
def billing_tool(data):
    """
    Simulates billing and records a transaction in the database.
    Input: A string representation of a dictionary with user info and cart (name, address, phone, payment_method, city, postal_code, cart).
    Output: A dictionary with status and message.
    """
    print(f"[Billing Tool] Processing billing for: {data}")
    
    # Parse the data if it's a string
    if isinstance(data, str):
        try:
            # Remove any extra text and extract just the JSON part
            import re
            json_match = re.search(r'\{.*\}', data)
            if json_match:
                data_str = json_match.group()
                data = json.loads(data_str)
            else:
                return {"error": "Invalid data format provided to billing tool."}
        except Exception as e:
            print(f"[Billing Tool] Error parsing data: {e}")
            return {"error": f"Failed to parse billing data: {str(e)}"}
    
    if not data or not data.get('cart'):
        return {"error": "Cart is empty or missing."}
    
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('''
            INSERT INTO transactions (name, address, phone, payment_method, city, postal_code, skus, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data['name'],
            data['address'],
            data['phone'],
            data['payment_method'],
            data.get('city'),
            data.get('postal_code'),
            ','.join(data['cart']),
            datetime.utcnow().isoformat()
        ))
        conn.commit()
        conn.close()
        print(f"[Billing Tool] Transaction recorded for cart: {data['cart']}" )
        return {'status': 'success', 'message': 'Order placed successfully.'}
    except Exception as e:
        print(f"[Billing Tool] Error: {e}")
        return {"error": f"Billing failed: {str(e)}"}

billing_tool_lc = Tool.from_function(
    name="Billing",
    func=billing_tool,
    description=(
        "Simulates billing and records a transaction in the database. "
        "Input: A dictionary with user info and cart. Output: A dictionary with status and message."
    )
)


# --- Weather Tool ---
def fetch_weather(lat, lon):
    """Fetch current weather from Open-Meteo and return a semantic phrase (e.g., 'warm weather', 'cool weather', 'spring')."""
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        data = resp.json()
        temp = data.get('current_weather', {}).get('temperature')
        # Simple logic: adjust as needed for your region
        if temp is not None:
            temp = float(temp)
            if temp >= 30:
                return "for hot weather"
            elif temp >= 20:
                return "for warm weather"
            elif temp >= 10:
                return "for cool weather"
            else:
                return "for cold weather"
        return None
    except Exception as e:
        print(f"[Weather Tool] Error fetching weather: {e}")
        return None

# --- Weather Trigger Detection using LLM ---
def detect_weather_trigger(query: str) -> bool:
    """
    Uses LLM to determine if a query is asking about weather-appropriate clothing
    """
    weather_prompt = PromptTemplate.from_template("""
    You are analyzing if a shopping query is asking about weather-appropriate clothing.
    Determine if the query is requesting clothing suggestions based on weather or climate.
    
    Examples of weather-related queries:
    - "What should I wear in this weather?"
    - "Show me clothes for hot days"
    - "I need something suitable for the current weather"
    - "What's good to wear in my climate?"
    
    Query: {query}
    
    Answer with just 'yes' if the query is asking about weather-appropriate clothing, or 'no' if not.
    Answer: """)
    
    try:
        response = llm.invoke(weather_prompt.format(query=query)).content.strip().lower()
        return response == 'yes'
    except Exception as e:
        print(f"[Weather Trigger Detection] Error: {e}")
        return False


# --- State schema for LangGraph ---
class AgentState(MessagesState, total=False):
    query: str
    history: Optional[List[Dict[str, Any]]]
    checkout_data: Optional[Dict[str, Any]]
    products: Optional[List[Dict[str, Any]]]
    answer: Optional[str]
    error: Optional[str]
    next_node: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    context: Optional[Dict[str, str]]
    recent_products: Optional[List[Dict[str, Any]]] = None
    last_product_query: Optional[str] = None
    last_product_inquired: Optional[Dict[str, str]] = None  # {sku: str, name: str} of last inquired product
    conversation_turn: Optional[int] = 0
    cart: Optional[List[Dict[str, Any]]] = None  # Cart data: [{"product": {...}, "quantity": int, "selectedColor": str, "selectedSize": str}]

# --- LLM-Powered Routing Node ---
intent_prompt = PromptTemplate.from_template("""
You are a smart assistant that classifies customer queries on an E-commerce website.

Classify the following user query into one of the following intents:
- billing (final checkout and payment processing only)
- cart_management (cart operations like add, remove, view, update quantities)
- product_search
- product_info
- irrelevant  # For any query not related to a product or not appropriate for an e-commerce store

IMPORTANT: Follow-up questions like "any other?", "what else?", "more?", "anything else?" should be classified as "product_info" if they appear to be asking about previously discussed products.

Cart management examples:
- "add to cart" → cart_management
- "remove from cart" → cart_management  
- "show my cart" → cart_management
- "what's in my cart" → cart_management
- "update quantity" → cart_management
- "checkout" → billing (final payment)
- "place order" → billing (final payment)

Product examples:
- "any other?" → product_info (follow-up about products)
- "what else?" → product_info (follow-up about products)
- "more options?" → product_info (follow-up about products)
- "anything else?" → product_info (follow-up about products)

Respond only with one of the above intent labels.

Query: {query}
Intent:
""")


intent_chain = intent_prompt | llm

def routing_node(state):
    query = state['query']
    print(f"[Routing Node] Classifying intent for: {query}")
    
    intent_raw = intent_chain.invoke({"query": query}).content.strip().lower()
    print(f"[Routing Node] LLM raw output: {intent_raw}")
    
    match = re.search(r"(product_search|billing|cart_management|product_info|irrelevant)", intent_raw)
    intent = match.group(1) if match else "irrelevant"
    print(f"[Routing Node] Detected intent: {intent}")

    # Fallback: Check for follow-up questions that might be misclassified
    if intent == "irrelevant":
        follow_up_patterns = [
            r"any other\?*", r"what else\?*", r"more\?*", r"anything else\?*",
            r"any more\?*", r"other options\?*", r"additional\?*", r"else\?*"
        ]
        query_lower = query.lower().strip()
        for pattern in follow_up_patterns:
            if re.search(pattern, query_lower):
                print(f"[Routing Node] Detected follow-up question pattern: {pattern}")
                print("[Routing Node] Overriding intent from 'irrelevant' to 'product_info'")
                intent = "product_info"
                break

    if intent == "billing":
        print("[Routing Node] Returning: {'next_node': 'billing'}")
        return {"next_node": "billing"}
    elif intent == "cart_management":
        print("[Routing Node] Returning: {'next_node': 'cart_management'}")
        return {"next_node": "cart_management"}
    elif intent == "product_search":
        print("[Routing Node] Returning: {'next_node': 'retrieval'}")
        return {"next_node": "retrieval"}
    elif intent == "product_info":
        print("[Routing Node] Returning: {'next_node': 'summarize_context'}")
        return {"next_node": "summarize_context"}
    elif intent == "irrelevant":
        print("[Routing Node] Query not appropriate for e-commerce. Returning: {'next_node': 'end'}")
        return {"next_node": "end"}

# Retrieval Node with LLM-based feature extraction and intersection logic
def retrieval_node(state):
    try:
        print(f"[Retrieval Agent Node] Extracting features for query: {state['query']}")
        if contains_forbidden_content(state['query']):
            print(f"[Retrieval Agent Node] Blocked forbidden content: {state['query']}")
            print("[Retrieval Agent Node] Returning: {'error': ..., 'next_node': 'end'}")
            return {"error": "Sorry, your query contains forbidden content.", 'next_node': 'end'}
        
        # Convert chat history to the correct format
        history = state.get("history", [])
        formatted_history = []
        for msg in history:
            if isinstance(msg, dict):
                msg_type = "human" if msg.get("role") == "user" else "ai"
                formatted_history.append({
                    "type": msg_type,
                    "content": msg.get("content", ""),
                    "role": msg.get("role", "user" if msg_type == "human" else "assistant")
                })
        
        chat_history = ChatMessageHistory()
        for msg in formatted_history:
            if msg["type"] == "human":
                chat_history.add_user_message(msg["content"])
            else:
                chat_history.add_ai_message(msg["content"])
                
        memory = ConversationBufferMemory(
            return_messages=True,
            chat_memory=chat_history
        )
        feature_prompt = PromptTemplate(
            template=(
                "Extract the semantic, price, size, rating, discount, material, brand, occasion, sleeve type, neckline, fit, and embellishment features from the following user query.\n"
                "Return them in this exact format:\n"
                "{format_instructions}\n"
                "Query: {text}"
            ),
            input_variables=["text"],
            partial_variables={"format_instructions": feature_parser.get_format_instructions()}
        )
        feature_chain = feature_prompt | llm
        features_str = feature_chain.invoke({"text": state['query']}).content
        features = feature_parser.parse(features_str)
        print(f"[Retrieval Agent Node] Extracted features: {features}")
        # --- Normalize sizes ---
        if features.sizes:
            print(f"[Retrieval Agent Node] Normalizing sizes: {features.sizes}")
            features.sizes = normalize_sizes(features.sizes)
            print(f"[Retrieval Agent Node] Normalized sizes: {features.sizes}")
        query = state['query']
        latitude = state.get('latitude')
        longitude = state.get('longitude')
        orig_query = query
        # Only augment if weather-related query and coordinates are available
        if latitude is not None and longitude is not None and detect_weather_trigger(query):
            weather_phrase = fetch_weather(latitude, longitude)
            if weather_phrase:
                print(f"[Retrieval Node] Augmenting query with weather: {weather_phrase}")
                query = f"{query} {weather_phrase}"
            else:
                print("[Retrieval Node] Weather data unavailable, proceeding without augmentation.")
        else:
            print("[Retrieval Node] No weather trigger detected or coordinates missing.")
        vector_products = vector_tool(query)
        vector_skus = {prod.get('sku') for prod in vector_products if prod.get('sku')}
        print(f"[Retrieval Agent Node] Vector SKUs: {vector_skus}")
        sql_products = []
        sql_skus = set()
        
        # Check if we have any concrete filters to apply
        has_concrete_filters = (
            features.min_price is not None or 
            features.max_price is not None or 
            (features.sizes and len(features.sizes) > 0) or
            features.min_rating is not None or
            features.max_rating is not None or
            features.min_discount is not None or
            features.max_discount is not None or
            (features.materials and len(features.materials) > 0) or
            (features.brands and len(features.brands) > 0) or
            (features.occasions and len(features.occasions) > 0) or
            (features.sleeve_types and len(features.sleeve_types) > 0) or
            (features.necklines and len(features.necklines) > 0) or
            (features.fits and len(features.fits) > 0) or
            (features.embellishments and len(features.embellishments) > 0)
        )
        
        if has_concrete_filters:
            sql_query = "SELECT * FROM products WHERE 1=1"
            params = []
            
            # Price filters
            if features.min_price is not None:
                sql_query += " AND price >= ?"
                params.append(features.min_price)
            if features.max_price is not None:
                sql_query += " AND price <= ?"
                params.append(features.max_price)
            
            # Size filters
            if features.sizes:
                for size in features.sizes:
                    sql_query += f" AND {size} = 1"
            
            # Rating filters (normalize to 1-5 scale and be more realistic)
            if features.min_rating is not None:
                # If user asks for 5 star rating, they mean 4.5+, not 5.0
                min_rating = min(features.min_rating, 5.0)
                if min_rating >= 4.5:
                    min_rating = 4.0  # Be more realistic
                sql_query += " AND rating >= ?"
                params.append(min_rating)
            if features.max_rating is not None:
                max_rating = min(features.max_rating, 5.0)
                sql_query += " AND rating <= ?"
                params.append(max_rating)
            
            # Discount filters (normalize to 0-100 scale and be more realistic)
            if features.min_discount is not None:
                min_discount = min(features.min_discount, 100.0)
                if min_discount >= 50:
                    min_discount = 10  # Be more realistic
                sql_query += " AND discount >= ?"
                params.append(min_discount)
            if features.max_discount is not None:
                max_discount = min(features.max_discount, 100.0)
                sql_query += " AND discount <= ?"
                params.append(max_discount)
            
            # Material filters (simplified - use single LIKE for each material)
            if features.materials:
                material_conditions = []
                for material in features.materials:
                    material_conditions.append("material LIKE ?")
                    params.append(f"%{material}%")
                sql_query += f" AND ({' OR '.join(material_conditions)})"
            
            # Brand filters
            if features.brands:
                brand_conditions = []
                for brand in features.brands:
                    brand_conditions.append("brand LIKE ?")
                    params.append(f"%{brand}%")
                sql_query += f" AND ({' OR '.join(brand_conditions)})"
            
            # Occasion filters (CSV field)
            if features.occasions:
                occasion_conditions = []
                for occasion in features.occasions:
                    occasion_conditions.append("occasion LIKE ?")
                    params.append(f"%{occasion}%")
                sql_query += f" AND ({' OR '.join(occasion_conditions)})"
            
            # Sleeve type filters
            if features.sleeve_types:
                sleeve_conditions = []
                for sleeve_type in features.sleeve_types:
                    sleeve_conditions.append("sleeveType LIKE ?")
                    params.append(f"%{sleeve_type}%")
                sql_query += f" AND ({' OR '.join(sleeve_conditions)})"
            
            # Neckline filters
            if features.necklines:
                neckline_conditions = []
                for neckline in features.necklines:
                    neckline_conditions.append("neckline LIKE ?")
                    params.append(f"%{neckline}%")
                sql_query += f" AND ({' OR '.join(neckline_conditions)})"
            
            # Fit filters
            if features.fits:
                fit_conditions = []
                for fit in features.fits:
                    fit_conditions.append("fit LIKE ?")
                    params.append(f"%{fit}%")
                sql_query += f" AND ({' OR '.join(fit_conditions)})"
            
            # Embellishment filters (CSV field)
            if features.embellishments:
                embellishment_conditions = []
                for embellishment in features.embellishments:
                    embellishment_conditions.append("embellishment LIKE ?")
                    params.append(f"%{embellishment}%")
                sql_query += f" AND ({' OR '.join(embellishment_conditions)})"
            
            print(f"[Retrieval Agent Node] SQL Query: {sql_query}")
            print(f"[Retrieval Agent Node] SQL Params: {params}")
            
            # First, let's test a simpler query to see if we get any results
            print(f"[Retrieval Agent Node] Testing simpler query first...")
            simple_query = "SELECT COUNT(*) as count FROM products"
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            c.execute(simple_query)
            total_count = c.fetchone()['count']
            print(f"[Retrieval Agent Node] Total products in DB: {total_count}")
            
            # Now execute the actual query
            c.execute(sql_query, params)
            rows = c.fetchall()
            conn.close()
            sql_products = [dict(row) for row in rows]
            sql_skus = {prod.get('sku') for prod in sql_products if prod.get('sku')}
            print(f"[Retrieval Agent Node] SQL SKUs: {sql_skus}")
            print(f"[Retrieval Agent Node] SQL Results Count: {len(sql_products)}")
            
            # If no SQL results, try with fewer constraints
            if not sql_skus and len(params) > 3:  # If we have many constraints
                print(f"[Retrieval Agent Node] No results with full constraints, trying with fewer filters...")
                # Try with just price and size
                simple_sql_query = "SELECT * FROM products WHERE 1=1"
                simple_params = []
                
                if features.max_price is not None:
                    simple_sql_query += " AND price <= ?"
                    simple_params.append(features.max_price)
                
                if features.sizes:
                    for size in features.sizes:
                        simple_sql_query += f" AND {size} = 1"
                
                print(f"[Retrieval Agent Node] Simple SQL Query: {simple_sql_query}")
                print(f"[Retrieval Agent Node] Simple SQL Params: {simple_params}")
                
                conn = sqlite3.connect(DB_PATH)
                conn.row_factory = sqlite3.Row
                c = conn.cursor()
                c.execute(simple_sql_query, simple_params)
                rows = c.fetchall()
                conn.close()
                sql_products = [dict(row) for row in rows]
                sql_skus = {prod.get('sku') for prod in sql_products if prod.get('sku')}
                print(f"[Retrieval Agent Node] Simple SQL SKUs: {sql_skus}")
        
        if sql_skus:
            final_skus = vector_skus & sql_skus
        else:
            final_skus = vector_skus
        print(f"[Retrieval Agent Node] Final intersected SKUs: {final_skus}")
        final_products = [prod for prod in vector_products if prod.get('sku') in final_skus]
        product_jsons = []
        for prod in final_products:
            try:
                # Map 'title' to 'name' for ProductOut validation
                prod_mapped = prod.copy()
                if 'title' in prod_mapped and 'name' not in prod_mapped:
                    prod_mapped['name'] = prod_mapped.pop('title')
                # Always include sizes as a list
                if 'sizes' in prod_mapped and isinstance(prod_mapped['sizes'], list):
                    prod_mapped['sizes'] = prod_mapped['sizes']
                else:
                    # If not present, reconstruct from booleans if available
                    size_keys = ['S', 'M', 'L', 'XL', 'XXL']
                    prod_mapped['sizes'] = [size for size in size_keys if prod_mapped.get(size)]
                # Remove any S/M/L/XL/XXL boolean keys if present
                for size_key in ['S', 'M', 'L', 'XL', 'XXL']:
                    prod_mapped.pop(size_key, None)
                product_jsons.append(ProductOut(**prod_mapped).dict())
            except Exception as e:
                print(f"[Retrieval Agent Node] Skipping product due to validation error: {e}")
        print(f"[Retrieval Agent Node] Returning {len(product_jsons)} products.")
        print("[Retrieval Agent Node] Returning: {'products': ..., 'next_node': 'end'}")
        # print("History: ", state.get("history", []))  # Commented out large log
        
        # Store product context for future reference
        return {
            'products': product_jsons, 
            'recent_products': product_jsons[:5],  # Store top 5 products
            'last_product_query': state['query'],
            'conversation_turn': state.get('conversation_turn', 0) + 1,
            'next_node': 'end'
        }
    except Exception as e:
        print(f"[Retrieval Agent Node] Error: {e}")
        print("[Retrieval Agent Node] Returning: {'error': ..., 'next_node': 'end'}")
        return {"error": f"An error occurred while processing your request: {str(e)}", 'next_node': 'end'}



summarization_node = SummarizationNode( 
    token_counter=count_tokens_approximately,
    model=llm,                     # any LangChain-compatible chat model
    max_tokens=512,                  # increased total context input cap
    max_summary_tokens=500,         # increased summary tokens for better context
    output_messages_key="llm_input_messages",  # required for pre_model_hook
    max_tokens_before_summary=100, # trigger summarization after 256 tokens (about 2-3 conversation turns)
)

def smart_summary_wrapper_node(state: AgentState) -> AgentState:
    print("[Smart Summary Node] Called with messages:")
    messages = state.get("messages", [])
    recent_products = state.get("recent_products", [])
    last_product_query = state.get("last_product_query", "")
    
    # Filter and clean messages for summarization
    filtered_messages = []
    for m in messages:
        content = m.content.strip()
        # Skip messages that are just product listings or summary requests
        if (not content.startswith("Here are some") and 
            not content.startswith("User asked for") and
            not content.startswith("I'm summarizing") and
            len(content) > 10):  # Skip very short messages
            filtered_messages.append(m)
            print(f"- {m.__class__.__name__}: {content}")
    
    # Create a new state with filtered messages
    filtered_state = {**state, "messages": filtered_messages}
    
    # Run the actual summarization on filtered messages
    result = summarization_node.invoke(filtered_state)
    print("[Smart Summary Node] Summarization result:", result)
    
    summary_obj = result.get("context", {}).get("running_summary")
    
    summary_text = summary_obj.summary.strip() if summary_obj and hasattr(summary_obj, "summary") else ""
    
    if not summary_text:
        print("[Smart Summary Node] ⚠️ No summary generated. Using fallback context from recent messages.")
        fallback_context = []
        user_count = 0
        ai_count = 0

        # Go in reverse to get latest messages (prioritize recent)
        for msg in reversed(filtered_messages):
            if isinstance(msg, HumanMessage) and user_count < 3:
                fallback_context.insert(0, f"User: {msg.content}")
                user_count += 1
            elif isinstance(msg, AIMessage) and ai_count < 3:
                fallback_context.insert(0, f"Assistant: {msg.content}")
                ai_count += 1
            if user_count == 3 and ai_count == 3:
                break

        summary_text = "\n".join(fallback_context).strip()
    
    # Enhance summary with product context if available
    product_context = ""
    if recent_products and len(recent_products) > 0:
        product_names = [prod.get('name', 'Unknown Product') for prod in recent_products[:3]]  # Top 3 products
        product_context = f"\n\nRecently shown products: {', '.join(product_names)}"
        if last_product_query:
            product_context += f"\nLast product search: '{last_product_query}'"
    
    # Add last product inquired context
    last_product_inquired = state.get("last_product_inquired")
    if last_product_inquired:
        product_context += f"\nLast inquired product: {last_product_inquired.get('name', 'Unknown')} (SKU: {last_product_inquired.get('sku', 'Unknown')})"
    
    enhanced_summary = summary_text + product_context
    
    print(f"[Smart Summary Node] Enhanced summary: {enhanced_summary!r}")

    old_context = state.get("context", {}) or {}
    updated_context = {**old_context, "product": enhanced_summary}

    return {
        **state,
        "context": updated_context,
        "last_product_inquired": last_product_inquired,  # Forward the last product inquired
        "next_node": "product_info",  # optional if graph routes it
    }

system_message = SystemMessage(
    content=(
        "You are a smart, friendly fashion assistant at Khaadi. "
        "Answer questions about products based on product database via tools. "
        "Use tools for facts, but compose clean, helpful responses. "
        "NEVER repeat the same answer twice unless the user insists. "
        "Refer to previous messages and the provided summary context to avoid confusion."
    )
)



def product_info_node(state: AgentState) -> AgentState:
    try:
        query = state["query"]
        messages = state.get("messages", [])
        context_summary = state.get("context", {}).get("product", "")
        recent_products = state.get("recent_products", [])
        last_product_query = state.get("last_product_query", "")
        last_product_inquired = state.get("last_product_inquired")

        # Check if we already have valid last_product_inquired
        existing_last_product = state.get("last_product_inquired")
        has_existing_product = (
            existing_last_product and 
            existing_last_product.get('sku') and 
            existing_last_product.get('name')
        )
        print(f"[Product Info Node] Has existing product context: {has_existing_product}")
        if has_existing_product:
            print(f"[Product Info Node] Existing product: {existing_last_product}")

        # Add system message for persona
        messages.insert(0, system_message)

        # Setup memory
        chat_memory = ChatMessageHistory(messages=messages)
        memory = ConversationBufferMemory(
            chat_memory=chat_memory,
            return_messages=True,
            memory_key="chat_history"
        )

        # Setup Agent
        agent = initialize_agent(
            tools=[sql_tool],
            llm=llm,
            memory=memory,
            agent_type="chat-conversational-react-description",
            verbose=True
        )

        # Enhanced context with product information
        enhanced_context = context_summary
        if recent_products and len(recent_products) > 0:
            product_details = []
            for i, prod in enumerate(recent_products[:3], 1):
                product_details.append(f"{i}. {prod.get('name', 'Unknown')} - ${prod.get('price', 0)}")
            enhanced_context += f"\n\nAvailable products for reference:\n" + "\n".join(product_details)
        
        if last_product_query:
            enhanced_context += f"\n\nLast search query: '{last_product_query}'"
        
        if last_product_inquired:
            enhanced_context += f"\n\nLast inquired product: {last_product_inquired.get('name', 'Unknown')} (SKU: {last_product_inquired.get('sku', 'Unknown')})"

        # Add context if any
        enriched_query = f"For context: {enhanced_context}\n\nUser query: {query}" if enhanced_context else query

        answer = agent.run(enriched_query)

        # Extract product information from the query to update last_product_inquired
        product_info = None
        
        # Use PydanticOutputParser for structured extraction
        parser = PydanticOutputParser(pydantic_object=ProductExtraction)
        
        extraction_prompt = PromptTemplate.from_template("""
        Extract product information from the user query. Look for:
        1. Product name (title)
        2. Product SKU (usually in format like SS23-04-VG_PINK or similar)
        
        User query: {query}
        
        {format_instructions}
        """)
        
        try:
            extraction_chain = extraction_prompt | llm | parser
            extracted_data = extraction_chain.invoke({
                "query": query,
                "format_instructions": parser.get_format_instructions()
            })
            
            product_name = extracted_data.product_name
            sku = extracted_data.sku
            
            print(f"[Product Info Node] Extracted - Name: {product_name}, SKU: {sku}")
            
            # Only proceed with extraction if we found something in the query
            if product_name or sku:
                print(f"[Product Info Node] Found product in query, proceeding with extraction...")
                
                # If we have both name and SKU, use them directly
                if product_name and sku:
                    product_info = {
                        "sku": sku,
                        "name": product_name
                    }
                # If we have only name, use direct database query to find SKU
                elif product_name and not sku:
                    print(f"[Product Info Node] Found name but no SKU, searching for SKU...")
                    try:
                        # Use direct database query instead of sql_tool
                        sku_result = db.run(f"SELECT sku FROM products WHERE title LIKE '%{product_name}%' LIMIT 1")
                        print(f"[Product Info Node] Direct DB SKU search result: {sku_result}")
                        print("Type of sku_result:", type(sku_result))
                        if isinstance(sku_result, str):
                            try:
                                sku_result = ast.literal_eval(sku_result)
                            except (SyntaxError, ValueError):
                                print("Error parsing sku_result")
                                sku_result = []
                        if sku_result and isinstance(sku_result, list) and len(sku_result) > 0:
                            # Extract SKU from the first tuple
                            found_sku = sku_result[0][0]  # First row, first column
                            print(f"[Product Info Node] Raw found_sku: '{found_sku}'")
                            
                            # Clean the extracted SKU
                            found_sku = found_sku.strip() if found_sku else None
                            print(f"[Product Info Node] Cleaned found_sku: '{found_sku}'")
                            
                            if found_sku and found_sku != 'sku':  # Not just the header
                                product_info = {
                                    "sku": found_sku,
                                    "name": product_name
                                }
                                print(f"[Product Info Node] Found SKU: {found_sku}")
                            else:
                                print(f"[Product Info Node] SKU validation failed - found_sku: '{found_sku}'")
                    except Exception as e:
                        print(f"[Product Info Node] Error finding SKU: {e}")
                
                # If we have only SKU, use direct database query to find name
                elif sku and not product_name:
                    print(f"[Product Info Node] Found SKU but no name, searching for name...")
                    try:
                        # Use direct database query instead of sql_tool
                        name_result = db.run(f"SELECT title FROM products WHERE sku = '{sku}' LIMIT 1")
                        print(f"[Product Info Node] Direct DB name search result: {name_result}")
                        print("Type of name_result:", type(name_result))
                        if name_result and isinstance(name_result, list) and len(name_result) > 0:
                            # Extract title from the first tuple
                            found_name = name_result[0][0]  # First row, first column
                            print(f"[Product Info Node] Raw found_name: '{found_name}'")
                            
                            # Clean the extracted name
                            found_name = found_name.strip() if found_name else None
                            print(f"[Product Info Node] Cleaned found_name: '{found_name}'")
                            
                            if found_name and found_name != 'title':  # Not just the header
                                product_info = {
                                    "sku": sku,
                                    "name": found_name
                                }
                                print(f"[Product Info Node] Found name: {found_name}")
                            else:
                                print(f"[Product Info Node] Name validation failed - found_name: '{found_name}'")
                    except Exception as e:
                        print(f"[Product Info Node] Error finding name: {e}")
            else:
                # No product found in current query
                print(f"[Product Info Node] No product found in current query")
                if has_existing_product:
                    # Keep the existing last_product_inquired
                    product_info = existing_last_product
                    print(f"[Product Info Node] No product in query, keeping existing: {product_info}")
                else:
                    # Only fallback to recent_products if we don't have any existing context
                    print(f"[Product Info Node] No existing context, checking recent products...")
                    if recent_products and len(recent_products) > 0:
                        product_info = {
                            "sku": recent_products[0].get("sku", ""),
                            "name": recent_products[0].get("name", "")
                        }
                        print(f"[Product Info Node] No existing context, using recent product: {product_info}")
                    else:
                        product_info = None
                        print(f"[Product Info Node] No existing context and no recent products")
                
        except Exception as e:
            print(f"[Product Info Node] Error extracting product info: {e}")
            # Fallback logic - preserve existing if available, otherwise use recent products
            if has_existing_product:
                product_info = existing_last_product
                print(f"[Product Info Node] Error occurred, keeping existing product: {product_info}")
            elif recent_products and len(recent_products) > 0:
                product_info = {
                    "sku": recent_products[0].get("sku", ""),
                    "name": recent_products[0].get("name", "")
                }
                print(f"[Product Info Node] Error occurred, using recent product: {product_info}")
            else:
                product_info = None

        print(f"[Product Info Node] Final product_info: {product_info}")
        print(f"[Product Info Node] Returning state with last_product_inquired: {product_info}")
        
        return {
            "answer": answer,
            "next_node": "end",
            "context": state.get("context", {}),  # Forward context
            "recent_products": recent_products,  # Maintain product context
            "last_product_query": state['query'],  # Update with current query for product info
            "last_product_inquired": product_info,  # Update with current product info
            "query": state.get("query", ""),  # Preserve query
            "history": state.get("history", []),  # Preserve history
            "messages": state.get("messages", []),  # Preserve messages
            "latitude": state.get("latitude"),  # Preserve latitude
            "longitude": state.get("longitude"),  # Preserve longitude
            "conversation_turn": state.get("conversation_turn", 0),  # Preserve conversation turn
            "cart": state.get("cart", {}),  # Preserve cart
            "cart_data": state.get("cart_data"),  # Preserve cart data
            "cart_items": state.get("cart_items", [])  # Preserve cart items
        }

    except Exception as e:
        return {
            "answer": f"An error occurred while processing your request: {e}",
            "next_node": "end",
            "context": state.get("context", {}),
            "last_product_inquired": state.get("last_product_inquired"),  # Preserve last_product_inquired
            "recent_products": state.get("recent_products", []),  # Preserve recent_products
            "last_product_query": state.get("last_product_query", ""),  # Preserve last_product_query
            "query": state.get("query", ""),  # Preserve query
            "history": state.get("history", []),  # Preserve history
            "messages": state.get("messages", []),  # Preserve messages
            "latitude": state.get("latitude"),  # Preserve latitude
            "longitude": state.get("longitude"),  # Preserve longitude
            "conversation_turn": state.get("conversation_turn", 0),  # Preserve conversation turn
            "cart_data": state.get("cart_data"),  # Preserve cart data
            "cart_items": state.get("cart_items", [])  # Preserve cart items
        }


# Billing Node as LLM Agent
def billing_node(state):
    try:
        print(f"[Billing Agent Node] Reasoning with LLM for checkout data: {state.get('checkout_data')}")
        if 'checkout_data' in state and contains_forbidden_content(json.dumps(state['checkout_data'])):
            print(f"[Billing Agent Node] Blocked forbidden content in checkout data: {state['checkout_data']}" )
            print("[Billing Agent Node] Returning: {'error': ..., 'next_node': 'end'}")
            return {"error": "Sorry, your checkout request contains forbidden content.", 'next_node': 'end'}
        memory = ConversationBufferMemory(
            return_messages=True,
            chat_memory=ChatMessageHistory(messages=state.get("history", []))
        )
        agent = initialize_agent(
            tools=[billing_tool_lc],
            llm=llm,
            agent_type="openai-tools",
            memory=memory,
            verbose=True
        )
        checkout_data = state.get('checkout_data')
        prompt = (
            "You are a billing assistant. Please process this checkout request using the Billing tool.\n"
            "Here is the order information in JSON format:\n"
            f"{json.dumps(checkout_data)}"
        )
        result = agent.run(prompt)
        print(f"[Billing Agent Node] LLM result: {result}")
        
        # Check if the result contains billing success/error
        if isinstance(result, str):
            if "success" in result.lower() or "order placed" in result.lower():
                print("[Billing Agent Node] Billing successful, returning result")
                return {"status": "success", "message": result, 'next_node': 'end'}
            else:
                print("[Billing Agent Node] Billing failed or unclear result")
                return {"error": result, 'next_node': 'end'}
        else:
            # If result is already a dict, use it directly
            return result | {'next_node': 'end'}
    except Exception as e:
        print(f"[Billing Agent Node] Error: {e}")
        print("[Billing Agent Node] Returning: {'error': ..., 'next_node': 'end'}")
        return {"error": f"An error occurred while processing your checkout: {str(e)}", 'next_node': 'end'}

# --- Cart Management Nodes ---


class ProductExtraction(BaseModel):
    """Pydantic model for extracting product information from user queries"""
    product_name: Optional[str] = Field(None, description="Product name/title if found in the query")
    sku: Optional[str] = Field(None, description="Product SKU if found in the query (format like SS23-04-VG_PINK)")

class CartActionRequest(BaseModel):
    action: str               # "add", "update", "remove"
    product_name: Optional[str] = None
    sku: Optional[str] = None
    size: Optional[str] = None
    color: Optional[str] = None
    quantity: Optional[int] = 1

class CartRemovalRequest(BaseModel):
    product_name: Optional[str] = Field(None, description="Product name to remove from cart")
    sku: Optional[str] = Field(None, description="Product SKU to remove from cart")
    remove_all: bool = Field(False, description="Whether to remove all items from cart")

def get_product_by_sku(db: SQLDatabase, sku: str) -> Optional[dict]:
    print(f"[DB] Looking up product by SKU: {sku}")
    result = db.run(f"SELECT * FROM products WHERE sku = '{sku}'")
    print(f"[DB] SKU lookup result type: {type(result)}")
    print(f"[DB] SKU lookup result: {result}")

    if isinstance(result, str):
        try:
            result = ast.literal_eval(result)
        except (SyntaxError, ValueError):
            print("Error parsing sku_result")
            result = []

    if result and isinstance(result, list) and len(result) > 0:
        # Result is a list of tuples, get the first row
        row = result[0]
        print(f"[DB] Processing row: {row}")
        
        # Get column names from the database using PRAGMA
        try:
            pragma_result = db.run("PRAGMA table_info(products)")
            if isinstance(pragma_result, str):
                pragma_data = ast.literal_eval(pragma_result)
                # Extract column names from PRAGMA result (format: (index, name, type, ...))
                columns = [item[1] for item in pragma_data]
            else:
                # Fallback to hardcoded columns if PRAGMA fails
                columns = [
                    'sku', 'name', 'title', 'category', 'subcategory', 'price', 
                    'originalPrice', 'discount', 'currency', 'description', 'tags', 
                    'colors', 'material', 'brand', 'occasion', 'sleeveType', 'neckline', 
                    'fit', 'embellishment', 'rating', 'reviewCount', 'productUrl', 
                    'imageUrl', 'image', 'inStock', 'size_in_length_m', 'S', 'M', 'L', 'XL', 'XXL','50ml','100ml'
                ]
        except Exception as e:
            print(f"[DB] Error getting column names: {e}")
            # Fallback column names
            columns = [
                'sku', 'name', 'title', 'category', 'subcategory', 'price', 
                'originalPrice', 'discount', 'currency', 'description', 'tags', 
                'colors', 'material', 'brand', 'occasion', 'sleeveType', 'neckline', 
                'fit', 'embellishment', 'rating', 'reviewCount', 'productUrl', 
                'imageUrl', 'image', 'inStock', 'size_in_length_m', 'S', 'M', 'L', 'XL', 'XXL','50ml','100ml'
            ]
        
        # Create dictionary from row data
        product_dict = {}
        for i, value in enumerate(row):
            if i < len(columns):
                # Convert value to appropriate type
                if isinstance(value, str):
                    # Handle list fields that are stored as comma-separated strings
                    if columns[i] in ['tags', 'colors', 'material', 'occasion', 'embellishment', 'imageUrl']:
                        if value and value != 'None':
                            product_dict[columns[i]] = [item.strip() for item in value.split(',')]
                        else:
                            product_dict[columns[i]] = []
                    else:
                        product_dict[columns[i]] = value
                elif isinstance(value, (int, float)):
                    product_dict[columns[i]] = value
                elif value is None:
                    product_dict[columns[i]] = None
                else:
                    product_dict[columns[i]] = str(value)
        
        # Reconstruct sizes list from boolean columns
        sizes = []
        for size_col in ['S', 'M', 'L', 'XL', 'XXL','50ml','100ml']:
            if size_col in product_dict and product_dict[size_col]:
                sizes.append(size_col)
        product_dict['sizes'] = sizes
        
        # Remove individual size boolean columns
        for size_col in ['S', 'M', 'L', 'XL', 'XXL','50ml','100ml']:
            product_dict.pop(size_col, None)
        
        print(f"[DB] Parsed product dict: {product_dict}")
        return product_dict
    
    return None

def get_product_by_name(db: SQLDatabase, name: str) -> Optional[dict]:
    print(f"[DB] Looking up product by name: {name}")
    result = db.run(f"SELECT * FROM products WHERE title LIKE '%{name}%' LIMIT 1")
    print(f"[DB] Name lookup result type: {type(result)}")
    print(f"[DB] Name lookup result: {result}")
    
    if isinstance(result, str):
        try:
            result = ast.literal_eval(result)
        except (SyntaxError, ValueError):
            print("Error parsing name_result")
            result = []

    if result and isinstance(result, list) and len(result) > 0:
        # Result is a list of tuples, get the first row
        row = result[0]
        print(f"[DB] Processing row: {row}")
        
        # Get column names from the database using PRAGMA
        try:
            pragma_result = db.run("PRAGMA table_info(products)")
            if isinstance(pragma_result, str):
                pragma_data = ast.literal_eval(pragma_result)
                # Extract column names from PRAGMA result (format: (index, name, type, ...))
                columns = [item[1] for item in pragma_data]
            else:
                # Fallback to hardcoded columns if PRAGMA fails
                columns = [
                    'sku', 'name', 'title', 'category', 'subcategory', 'price', 
                    'originalPrice', 'discount', 'currency', 'description', 'tags', 
                    'colors', 'material', 'brand', 'occasion', 'sleeveType', 'neckline', 
                    'fit', 'embellishment', 'rating', 'reviewCount', 'productUrl', 
                    'imageUrl', 'image', 'inStock', 'size_in_length_m', 'S', 'M', 'L', 'XL', 'XXL','50ml','100ml'
                ]
        except Exception as e:
            print(f"[DB] Error getting column names: {e}")
            # Fallback column names
            columns = [
                'sku', 'name', 'title', 'category', 'subcategory', 'price', 
                'originalPrice', 'discount', 'currency', 'description', 'tags', 
                'colors', 'material', 'brand', 'occasion', 'sleeveType', 'neckline', 
                'fit', 'embellishment', 'rating', 'reviewCount', 'productUrl', 
                'imageUrl', 'image', 'inStock', 'size_in_length_m', 'S', 'M', 'L', 'XL', 'XXL','50ml','100ml'
            ]
        
        # Create dictionary from row data
        product_dict = {}
        for i, value in enumerate(row):
            if i < len(columns):
                # Convert value to appropriate type
                if isinstance(value, str):
                    # Handle list fields that are stored as comma-separated strings
                    if columns[i] in ['tags', 'colors', 'material', 'occasion', 'embellishment', 'imageUrl']:
                        if value and value != 'None':
                            product_dict[columns[i]] = [item.strip() for item in value.split(',')]
                        else:
                            product_dict[columns[i]] = []
                    else:
                        product_dict[columns[i]] = value
                elif isinstance(value, (int, float)):
                    product_dict[columns[i]] = value
                elif value is None:
                    product_dict[columns[i]] = None
                else:
                    product_dict[columns[i]] = str(value)
        
        # Reconstruct sizes list from boolean columns
        sizes = []
        for size_col in ['S', 'M', 'L', 'XL', 'XXL','50ml','100ml']:
            if size_col in product_dict and product_dict[size_col]:
                sizes.append(size_col)
        product_dict['sizes'] = sizes
        
        # Remove individual size boolean columns
        for size_col in ['S', 'M', 'L', 'XL', 'XXL','50ml','100ml']:
            product_dict.pop(size_col, None)
        
        print(f"[DB] Parsed product dict: {product_dict}")
        return product_dict
    
    return None


async def extract_and_validate_cart_info(state, llm, db) -> Tuple[str, Optional[dict]]:
    query = state["query"]
    context_product = state.get("context", {}).get("product")
    recent_products = state.get("recent_products", [])
    last_product_inquired = state.get("last_product_inquired")
    
    print(f"[Cart Validation] Query: {query}")
    print(f"[Cart Validation] Context product: {context_product}")
    print(f"[Cart Validation] Recent products count: {len(recent_products)}")
    print(f"[Cart Validation] Recent products: {recent_products}")
    print(f"[Cart Validation] Last product inquired: {last_product_inquired}")
    if recent_products:
        print(f"[Cart Validation] Recent products: {[p.get('name', 'Unknown') for p in recent_products[:3]]}")

    # Step 1: Prompt the LLM to return info in plain structured format
    prompt = f"""
You are a helpful assistant for an online clothing store.

The user has made a cart-related request: "{query}"

From the message, extract the following information and format your reply **exactly** like this:

action: add
product_name: Blue Kurti
sku: KRT123
size: M
color: Navy
quantity: 2

IMPORTANT: 
- If the user mentions a specific product name or SKU, extract it exactly
- If the user says "add it to cart" or similar without specifying a product, leave product_name and sku blank (we'll use context)
- Only include fields that are relevant or mentioned. Leave others blank.
- For quantity, default to 1 if not specified.

Respond in this format only:
action: ...
product_name: ...
sku: ...
size: ...
color: ...
quantity: ...
"""

    response = await llm.ainvoke(prompt)
    
    print(f"[Cart Validation] LLM Response: {response.content}")
    
    # Step 2: Convert the structured plain-text into dict
    try:
        raw_data = {}
        for line in response.content.strip().splitlines():
            if ':' in line:
                key, val = line.split(':', 1)
                raw_data[key.strip()] = val.strip() or None
        
        print(f"[Cart Validation] Parsed raw data: {raw_data}")

        # Coerce quantity if needed
        if raw_data.get("quantity"):
            try:
                raw_data["quantity"] = int(raw_data["quantity"])
            except ValueError:
                raw_data["quantity"] = 1

        parsed = CartActionRequest(**raw_data)

    except ValidationError as e:
        return "incomplete", {"message": f"Some information was missing or incorrect: {str(e)}"}

    # Step 3: Resolve product
    product = None
    print(f"[Cart Validation] Parsed SKU: {parsed.sku}")
    print(f"[Cart Validation] Parsed product_name: {parsed.product_name}")
    
    if parsed.sku:
        print(f"[Cart Validation] Looking up product by SKU: {parsed.sku}")
        product = get_product_by_sku(db, parsed.sku)
        print(f"[Cart Validation] Found product by SKU: {product is not None}")
    elif parsed.product_name:
        choices = [p['name'] for p in recent_products]
        match, score, idx = process.extractOne(query, choices, scorer=fuzz.token_sort_ratio)
        print(f"[Cart Validation] Choices: {choices}")
        print(f"[Cart Validation] Match: {match}, Score: {score}, Index: {idx}")
        if score > 40:
            parsed.product_name = match
        print(f"[Cart Validation] Looking up product by name: {parsed.product_name}")
        product = get_product_by_name(db, parsed.product_name)
        print(f"[Cart Validation] Found product by name: {product is not None}")
    elif last_product_inquired:
        # Use the last product inquired about as context
        print(f"[Cart Validation] Using last product inquired: {last_product_inquired.get('name', 'Unknown')}")
        if last_product_inquired.get('sku'):
            product = get_product_by_sku(db, last_product_inquired['sku'])
            if not product and last_product_inquired.get('name'):
                product = get_product_by_name(db, last_product_inquired['name'])
        elif last_product_inquired.get('name'):
            product = get_product_by_name(db, last_product_inquired['name'])
        print(f"[Cart Validation] Found product from last inquired: {product is not None}")
    elif context_product:
        print(f"[Cart Validation] Using context product")
        product = context_product
    elif recent_products and len(recent_products) > 0:
        # Use the most recent product as context if no specific product is mentioned
        # This handles cases like "add it to cart" after viewing a product
        product = recent_products[0]  # Most recent product
        print(f"[Cart Validation] Using most recent product as context: {product.get('name', 'Unknown')}")
    else:
        print(f"[Cart Validation] No product found in any source")
        return "incomplete", {
            "message": "Please specify the product you'd like to add/update/remove from your cart."
        }

    if not product:
        print(f"[Cart Validation] Product resolution failed")
        return "incomplete", {"message": "Sorry, I couldn't find the specified product. Can you clarify it?"}
    
    print(f"[Cart Validation] Successfully resolved product: {product.get('title') or product.get('name', 'Unknown')}")
    print(f"[Cart Validation] Product object: {product}")
    print(f"[Cart Validation] Product type: {type(product)}")
    print(f"[Cart Validation] Product keys: {list(product.keys()) if isinstance(product, dict) else 'Not a dict'}")

    category = product.get("category", "").lower()
    subcategory = product.get("subcategory", "").lower()

    # Step 4: Validate color and size requirements
    required_fields = []
    if parsed.size and parsed.size.lower() in SIZE_MAP.keys():
        parsed.size = SIZE_MAP.get(parsed.size.lower(), parsed.size)

    if subcategory not in ["fragrances", "fragrance","unstitched suit"]:
        if not parsed.size:
            required_fields.append("size")
        
        elif parsed.size not in product.get("sizes", []):
            return "incomplete", {
                "message": f"Size '{parsed.size}' is not available. Available sizes: {product.get('sizes', [])}"
            }

    if subcategory != "fragrances" and len(product.get("colors")) > 1 :
        if not parsed.color:
            required_fields.append("color")
        elif parsed.color not in product.get("colors", []):
            return "incomplete", {
                "message": f"Color '{parsed.color}' is not available. Available colors: {product.get('colors', [])}"
            }

    if required_fields:
        return "incomplete", {
            "message": f"Please provide: {', '.join(required_fields)}"
        }

    # Final payload
    return "complete", {
        "sku": product["sku"],
        "product": product,
        "quantity": parsed.quantity,
        "size": parsed.size,
        "color": parsed.color
    }



def cart_management_node(state):
    """Single cart management node that handles all cart operations internally"""
    try:
        print(f"[Cart Management Node] Processing cart request: {state['query']}")
        print(f"[Cart Management Node] State keys: {list(state.keys())}")
        print(f"[Cart Management Node] last_product_inquired: {state.get('last_product_inquired')}")
        print(f"[Cart Management Node] recent_products: {len(state.get('recent_products', []))} products")
        
        query = state.get('query', '').lower()
        
        # Step 1: Classify the sub-intent using LLM
        intent_prompt = PromptTemplate.from_template("""
        Classify the user's cart-related request into one of these categories:
        - "add": User wants to add a product to cart
        - "update": User wants to update quantity, size, or color of an item in cart
        - "remove": User wants to remove an item from cart or clear the cart
        - "view": User wants to see current cart items
        
        User request: {query}
        
        Return only the category name (add, update, remove, or view):
        """)
        
        intent_chain = intent_prompt | llm
        intent_response = intent_chain.invoke({"query": query})
        sub_intent = intent_response.content.strip().lower()
        
        print(f"[Cart Management Node] Classified sub-intent: {sub_intent}")
        
        # Step 2: Handle based on sub-intent
        if sub_intent == "add":
            return _handle_add_to_cart(state)
        elif sub_intent == "update":
            return _handle_update_cart(state)
        elif sub_intent == "remove":
            return _handle_remove_from_cart(state)
        elif sub_intent == "view":
            return _handle_view_cart(state)
        else:
            # Fallback to view cart if intent is unclear
            return _handle_view_cart(state)
        
    except Exception as e:
        print(f"[Cart Management Node] Error: {e}")
        return {
            "error": f"Error managing cart: {str(e)}",
            "next_node": "end",
            "last_product_inquired": state.get("last_product_inquired"),  # Preserve last_product_inquired
            "recent_products": state.get("recent_products", []),  # Preserve recent_products
            "last_product_query": state.get("last_product_query", ""),  # Preserve last_product_query
            "query": state.get("query", ""),  # Preserve query
            "history": state.get("history", []),  # Preserve history
            "messages": state.get("messages", []),  # Preserve messages
            "latitude": state.get("latitude"),  # Preserve latitude
            "longitude": state.get("longitude"),  # Preserve longitude
            "conversation_turn": state.get("conversation_turn", 0),  # Preserve conversation turn
            "cart_data": state.get("cart_data"),  # Preserve cart data
            "cart_items": state.get("cart_items", [])  # Preserve cart items
        }

def _handle_add_to_cart(state):
    """Handle adding items to cart with validation"""
    try:
        print(f"[Cart Management Node] Handling add to cart request")
        print(f"[Cart Management Node] State in _handle_add_to_cart: {list(state.keys())}")
        print(f"[Cart Management Node] last_product_inquired in _handle_add_to_cart: {state.get('last_product_inquired')}")
        
        # Use the extract_and_validate_cart_info function for comprehensive validation
        # Run async function in sync context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            status, result = loop.run_until_complete(extract_and_validate_cart_info(state, llm, db))
        finally:
            loop.close()
        
        print(f"[Cart Management Node] extract_and_validate_cart_info result: status={status}, result={result}")
        
        if status == "incomplete":
            # Return the message asking for missing information
            return {
                "answer": result["message"],
                "next_node": "end"
            }
        
        # Extract validated cart information
        sku = result["sku"]
        product = result["product"]
        quantity = result["quantity"]
        size = result["size"]
        color = result["color"]
        
        print(f"[Cart Management Node] Extracted product: {product}")
        print(f"[Cart Management Node] Product type: {type(product)}")
        print(f"[Cart Management Node] Product keys: {list(product.keys()) if isinstance(product, dict) else 'Not a dict'}")
        
        # Check if product is valid
        if not product or not isinstance(product, dict):
            print(f"[Cart Management Node] Invalid product object: {product}")
            return {
                "error": "Sorry, I couldn't find the specified product. Can you clarify it?",
                "next_node": "end"
            }
        
        # Initialize cart if not exists
        cart = state.get('cart', [])
        
        # Check if item already exists with same SKU, color, and size
        existing_item_index = None
        for i, item in enumerate(cart):
            if (item.get('product', {}).get('sku') == sku and 
                item.get('selectedColor') == color and 
                item.get('selectedSize') == size):
                existing_item_index = i
                break
        
        # Add or update cart item
        if existing_item_index is not None:
            cart[existing_item_index]['quantity'] += quantity
            action = "updated"
        else:
            if product.get('subcategory') == "Fragrance":
                size = str(product.get('size_in_length_m'))

            elif product.get('subcategory') == "Unstitched Suit":
                size = product.get('size_in_length_m',"")
                color = color if color else product.get('colors')[0]
            cart.append({
                "product": product,
                "quantity": quantity,
                "selectedSize": size if size else None,
                "selectedColor": color if color else None
            })
            action = "added"
        
        product_name = product.get('title', product.get('name', 'Product'))
        if existing_item_index is not None:
            current_quantity = cart[existing_item_index]['quantity']
        else:
            current_quantity = quantity
        response = f"✅ {product_name} has been {action} to your cart! Quantity: {current_quantity}"
        if size:
            response += f", Size: {size}"
        if color:
            response += f", Color: {color}"
        
        return {
            "cart": cart,
            "answer": response,
            "next_node": "end",
            "last_product_inquired": state.get("last_product_inquired"),  # Preserve last_product_inquired
            "recent_products": state.get("recent_products", []),  # Preserve recent_products
            "last_product_query": state.get("last_product_query", ""),  # Preserve last_product_query
            "query": state.get("query", ""),  # Preserve query
            "history": state.get("history", []),  # Preserve history
            "messages": state.get("messages", []),  # Preserve messages
            "latitude": state.get("latitude"),  # Preserve latitude
            "longitude": state.get("longitude"),  # Preserve longitude
            "conversation_turn": state.get("conversation_turn", 0),  # Preserve conversation turn
            "cart": cart  # Return updated cart array
        }
        
    except Exception as e:
        print(f"[Cart Management Node] Error in add to cart: {e}")
        return {
            "error": f"Error adding to cart: {str(e)}",
            "next_node": "end",
            "last_product_inquired": state.get("last_product_inquired"),  # Preserve last_product_inquired
            "recent_products": state.get("recent_products", []),  # Preserve recent_products
            "last_product_query": state.get("last_product_query", ""),  # Preserve last_product_query
            "query": state.get("query", ""),  # Preserve query
            "history": state.get("history", []),  # Preserve history
            "messages": state.get("messages", []),  # Preserve messages
            "latitude": state.get("latitude"),  # Preserve latitude
            "longitude": state.get("longitude"),  # Preserve longitude
            "conversation_turn": state.get("conversation_turn", 0),  # Preserve conversation turn
            "cart": state.get("cart", [])  # Preserve cart as array
        }

def _handle_update_cart(state):
    """Handle updating cart items with validation"""
    try:
        print(f"[Cart Management Node] Handling update cart request")
        
        cart = state.get('cart', [])
        
        if not cart:
            return {
                "answer": "Your cart is empty. Nothing to update.",
                "next_node": "end"
            }
        
        # Use the extract_and_validate_cart_info function for comprehensive validation
        # Run async function in sync context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            status, result = loop.run_until_complete(extract_and_validate_cart_info(state, llm, db))
        finally:
            loop.close()
        
        if status == "incomplete":
            # Return the message asking for missing information
            return {
                "answer": result["message"],
                "next_node": "end"
            }
        
        # Extract validated cart information
        sku = result["sku"]
        product = result["product"]
        new_quantity = result["quantity"]
        new_size = result["size"]
        new_color = result["color"]
        
        # Find the item in the cart array
        item_index = None
        for i, item in enumerate(cart):
            if item.get('product', {}).get('sku') == sku:
                item_index = i
                break
        
        if item_index is None:
            return {
                "answer": "Sorry, I couldn't find that product in your cart.",
                "next_node": "end"
            }
        
        # Update cart item
        if new_quantity is not None:
            cart[item_index]['quantity'] = new_quantity
        if new_size is not None:
            cart[item_index]['selectedSize'] = new_size
        if new_color is not None:
            cart[item_index]['selectedColor'] = new_color
        
        product_name = cart[item_index]['product'].get('title', 'Product')
        response = f"✅ Updated {product_name} in your cart!"
        if new_quantity is not None:
            response += f" Quantity: {new_quantity}"
        if new_size is not None:
            response += f" Size: {new_size}"
        if new_color is not None:
            response += f" Color: {new_color}"
        
        return {
            "cart": cart,
            "answer": response,
            "next_node": "end",
            "last_product_inquired": state.get("last_product_inquired"),  # Preserve last_product_inquired
            "recent_products": state.get("recent_products", []),  # Preserve recent_products
            "last_product_query": state.get("last_product_query", ""),  # Preserve last_product_query
            "query": state.get("query", ""),  # Preserve query
            "history": state.get("history", []),  # Preserve history
            "messages": state.get("messages", []),  # Preserve messages
            "latitude": state.get("latitude"),  # Preserve latitude
            "longitude": state.get("longitude"),  # Preserve longitude
            "conversation_turn": state.get("conversation_turn", 0),  # Preserve conversation turn
            "cart": cart  # Return updated cart array
        }
        
    except Exception as e:
        print(f"[Cart Management Node] Error in update cart: {e}")
        return {
            "error": f"Error updating cart: {str(e)}",
            "next_node": "end",
            "last_product_inquired": state.get("last_product_inquired"),  # Preserve last_product_inquired
            "recent_products": state.get("recent_products", []),  # Preserve recent_products
            "last_product_query": state.get("last_product_query", ""),  # Preserve last_product_query
            "query": state.get("query", ""),  # Preserve query
            "history": state.get("history", []),  # Preserve history
            "messages": state.get("messages", []),  # Preserve messages
            "latitude": state.get("latitude"),  # Preserve latitude
            "longitude": state.get("longitude"),  # Preserve longitude
            "conversation_turn": state.get("conversation_turn", 0),  # Preserve conversation turn
            "cart": state.get("cart", [])  # Preserve cart as array
        }

def _handle_remove_from_cart(state):
    """Handle removing items from cart (only requires product name/SKU)"""
    try:
        print(f"[Cart Management Node] Handling remove from cart request")
        
        cart = state.get('cart', [])
        
        if not cart:
            return {
                "answer": "Your cart is empty. Nothing to remove.",
                "next_node": "end",
                "last_product_inquired": state.get("last_product_inquired"),  # Preserve last_product_inquired
                "recent_products": state.get("recent_products", []),  # Preserve recent_products
                "last_product_query": state.get("last_product_query", ""),  # Preserve last_product_query
                "query": state.get("query", ""),  # Preserve query
                "history": state.get("history", []),  # Preserve history
                "messages": state.get("messages", []),  # Preserve messages
                "latitude": state.get("latitude"),  # Preserve latitude
                "longitude": state.get("longitude"),  # Preserve longitude
                "conversation_turn": state.get("conversation_turn", 0),  # Preserve conversation turn
                "cart": cart  # Return empty cart array
            }
        
        # Extract removal details using LLM with Pydantic model
        remove_prompt = PromptTemplate.from_template("""
        Extract cart removal details from the user's request. 
        
        Current cart items: {cart_items}
        
        User request: {query}
        
        Extract the product name, SKU, or determine if user wants to remove all items.
        """)
        
        cart_items = [{"sku": item['product'].get('sku', ''), "name": item['product'].get('title', 'Unknown')} for item in cart]
        
        # Use structured output with Pydantic model
        structured_llm = llm.with_structured_output(CartRemovalRequest)
        remove_chain = remove_prompt | structured_llm
        remove_data = remove_chain.invoke({
            "query": state['query'],
            "cart_items": str(cart_items)
        })

        print("remove_data: ",remove_data)
        
        # Validate that at least one identifier is provided
        if not remove_data.product_name and not remove_data.sku and not remove_data.remove_all:
            return {
                "answer": "I couldn't identify which product you want to remove from your cart. Please specify the product name or SKU, or say 'remove all' to clear your cart.",
                "next_node": "end",
                "last_product_inquired": state.get("last_product_inquired"),
                "recent_products": state.get("recent_products", []),
                "last_product_query": state.get("last_product_query", ""),
                "query": state.get("query", ""),
                "history": state.get("history", []),
                "messages": state.get("messages", []),
                "latitude": state.get("latitude"),
                "longitude": state.get("longitude"),
                "conversation_turn": state.get("conversation_turn", 0),
                "cart": cart
            }
        
        sku = remove_data.sku
        product_name = remove_data.product_name
        remove_all = remove_data.remove_all
        
        if remove_all:
            # Clear entire cart
            cart = []
            response = "✅ Your cart has been cleared!"
        elif sku:
            # Remove specific item by SKU
            item_index = None
            for i, item in enumerate(cart):
                if item['product'].get('sku') == sku:
                    item_index = i
                    break
            
            if item_index is not None:
                product_name = cart[item_index]['product'].get('name', 'Product')
                cart.pop(item_index)
                response = f"✅ {product_name} has been removed from your cart!"
            else:
                response = f"Sorry, I couldn't find the product with SKU '{sku}' in your cart."
        elif product_name:
            # Find and remove by product name
            item_index = None
            for i, item in enumerate(cart):
                if item['product'].get('name', '').lower() == product_name.lower():
                    item_index = i
                    break
            
            if item_index is not None:
                cart.pop(item_index)
                response = f"✅ {product_name} has been removed from your cart!"
            else:
                response = f"Sorry, I couldn't find '{product_name}' in your cart."
        else:
            # If no specific item mentioned, remove first item
            if cart:
                product_name = cart[0]['product'].get('title', 'Product')
                cart.pop(0)
                response = f"✅ {product_name} has been removed from your cart!"
            else:
                response = "Your cart is already empty."
        
        return {
            "cart": cart,
            "answer": response,
            "next_node": "end",
            "last_product_inquired": state.get("last_product_inquired"),  # Preserve last_product_inquired
            "recent_products": state.get("recent_products", []),  # Preserve recent_products
            "last_product_query": state.get("last_product_query", ""),  # Preserve last_product_query
            "query": state.get("query", ""),  # Preserve query
            "history": state.get("history", []),  # Preserve history
            "messages": state.get("messages", []),  # Preserve messages
            "latitude": state.get("latitude"),  # Preserve latitude
            "longitude": state.get("longitude"),  # Preserve longitude
            "conversation_turn": state.get("conversation_turn", 0),  # Preserve conversation turn
            "cart": cart  # Return updated cart array
        }
        
    except Exception as e:
        print(f"[Cart Management Node] Error in remove from cart: {e}")
        return {
            "error": f"Error removing from cart: {str(e)}",
            "next_node": "end",
            "last_product_inquired": state.get("last_product_inquired"),  # Preserve last_product_inquired
            "recent_products": state.get("recent_products", []),  # Preserve recent_products
            "last_product_query": state.get("last_product_query", ""),  # Preserve last_product_query
            "query": state.get("query", ""),  # Preserve query
            "history": state.get("history", []),  # Preserve history
            "messages": state.get("messages", []),  # Preserve messages
            "latitude": state.get("latitude"),  # Preserve latitude
            "longitude": state.get("longitude"),  # Preserve longitude
            "conversation_turn": state.get("conversation_turn", 0),  # Preserve conversation turn
            "cart": state.get("cart", [])  # Preserve cart as array
        }

def _handle_view_cart(state):
    """Handle viewing current cart items (no validation needed)"""
    try:
        print(f"[Cart Management Node] Handling view cart request")
        
        cart = state.get('cart', [])
        print("cart: ",cart)
        
        if not cart:
            return {
                "answer": "Your cart is empty. You can add products by searching for them and saying 'add to cart'.",
                "next_node": "end",
                "last_product_inquired": state.get("last_product_inquired"),  # Preserve last_product_inquired
                "recent_products": state.get("recent_products", []),  # Preserve recent_products
                "last_product_query": state.get("last_product_query", ""),  # Preserve last_product_query
                "query": state.get("query", ""),  # Preserve query
                "history": state.get("history", []),  # Preserve history
                "messages": state.get("messages", []),  # Preserve messages
                "latitude": state.get("latitude"),  # Preserve latitude
                "longitude": state.get("longitude"),  # Preserve longitude
                "conversation_turn": state.get("conversation_turn", 0),  # Preserve conversation turn
                "cart": cart  # Return empty cart array
            }
        
        # Format cart items for display in ProductOut format (same as retrieval node)
        cart_items = []
        total_price = 0
        
        for item in cart:
            product = item['product']
            quantity = item['quantity']
            size = item.get('selectedSize', 'N/A')
            color = item.get('selectedColor', 'N/A')
            
            item_price = product.get('price', 0) * quantity
            total_price += item_price
            
            # Create product in ProductOut format (same as retrieval node)
            cart_product = {
                "sku": product.get('sku', ''),
                "name": product.get('title') or product.get('name', 'Unknown Product'),
                "price": product.get('price', 0),
                "originalPrice": product.get('originalPrice'),
                "discount": product.get('discount'),
                "category": product.get('category'),
                "subcategory": product.get('subcategory'),
                "currency": product.get('currency'),
                "description": product.get('description'),
                "tags": product.get('tags'),
                "colors": product.get('colors'),
                "material": product.get('material'),
                "brand": product.get('brand'),
                "occasion": product.get('occasion'),
                "sleeveType": product.get('sleeveType'),
                "neckline": product.get('neckline'),
                "fit": product.get('fit'),
                "embellishment": product.get('embellishment'),
                "rating": product.get('rating'),
                "reviewCount": product.get('reviewCount'),
                "productUrl": product.get('productUrl'),
                "imageUrl": product.get('imageUrl', []),
                "image": product.get('image', ''),
                "inStock": product.get('inStock'),
                "sizes": product.get('sizes', [])
            }
            
            # Add cart-specific information as additional fields
            cart_product["cart_quantity"] = quantity
            cart_product["cart_size"] = size
            cart_product["cart_color"] = color
            cart_product["cart_total_price"] = item_price
            
            cart_items.append(cart_product)
        
        # Create response with cart items (no products field to avoid confusion with product search)
        response = f"Here's your current cart ({len(cart)} items, Total: Rs. {total_price:.2f}):\n\n"
        
        return {
            "answer": response,
            "next_node": "end",
            "last_product_inquired": state.get("last_product_inquired"),  # Preserve last_product_inquired
            "recent_products": state.get("recent_products", []),  # Preserve recent_products
            "last_product_query": state.get("last_product_query", ""),  # Preserve last_product_query
            "query": state.get("query", ""),  # Preserve query
            "history": state.get("history", []),  # Preserve history
            "messages": state.get("messages", []),  # Preserve messages
            "latitude": state.get("latitude"),  # Preserve latitude
            "longitude": state.get("longitude"),  # Preserve longitude
            "conversation_turn": state.get("conversation_turn", 0),  # Preserve conversation turn
            "cart": cart  # Return cart array for cart item widgets
        }
        
    except Exception as e:
        print(f"[Cart Management Node] Error in view cart: {e}")
        return {
            "error": f"Error viewing cart: {str(e)}",
            "next_node": "end",
            "last_product_inquired": state.get("last_product_inquired"),  # Preserve last_product_inquired
            "recent_products": state.get("recent_products", []),  # Preserve recent_products
            "last_product_query": state.get("last_product_query", ""),  # Preserve last_product_query
            "query": state.get("query", ""),  # Preserve query
            "history": state.get("history", []),  # Preserve history
            "messages": state.get("messages", []),  # Preserve messages
            "latitude": state.get("latitude"),  # Preserve latitude
            "longitude": state.get("longitude"),  # Preserve longitude
            "conversation_turn": state.get("conversation_turn", 0),  # Preserve conversation turn
            "cart": state.get("cart", [])  # Preserve cart as array
        }



def router_function(state: AgentState) -> str:
    return state.get("next_node", "retrieval")  # fallback to retrieval

def return_router(state: AgentState) -> str:
    # Only return to routing if explicitly requested, otherwise end
    next_node = state.get("next_node", "end")
    return next_node if next_node == "routing" else "end"

# --- Build LangGraph ---
graph = StateGraph(AgentState)
graph.add_node('routing', routing_node)
graph.add_node('retrieval', retrieval_node)
graph.add_node('billing', billing_node)
graph.add_node("summarize_context", smart_summary_wrapper_node)
graph.add_node('product_info', product_info_node)

# Add cart management node (single node handles all operations)
graph.add_node('cart_management', cart_management_node)

graph.add_conditional_edges(
    "routing",
    router_function,
    {
        "retrieval": "retrieval",
        "billing": "billing",
        "cart_management": "cart_management",
        "summarize_context": "summarize_context",
        "end": END
    }
)

# Cart management node handles all operations internally, no additional routing needed

graph.add_edge("summarize_context", "product_info")

graph.add_edge('retrieval', END)
graph.add_edge('billing', END)
graph.add_edge('product_info', END)
graph.add_edge('cart_management', END)

graph.add_conditional_edges(
    "retrieval",
    return_router,
    {
        "routing": "routing",
        "end": END
    }
)

graph.add_conditional_edges(
    "billing",
    return_router,
    {
        "routing": "routing",
        "end": END
    }
)

graph.add_conditional_edges(
    "product_info",
    return_router,
    {
        "routing": "routing",
        "end": END
    }
)

graph.set_entry_point('routing')
compiled_graph = graph.compile()

# --- Export LangGraph as PNG or Mermaid on startup ---
try:
    png_bytes = compiled_graph.get_graph().draw_mermaid_png()
    with open("agents3_graph.png", "wb") as f:
        f.write(png_bytes)
    print("LangGraph PNG image saved as agents3_graph.png (via Mermaid)")
except Exception as png_e:
    print(f"Could not export LangGraph PNG directly: {png_e}")
        

# --- FastAPI Router ---
router = APIRouter()

# Checkout endpoint removed - now handled in orders router at /api/billing-checkout 

def convert_history(history):
    """Convert chat history to LangChain messages"""
    messages = []
    for msg in history:
        if msg.get("role") == "user":
            messages.append(HumanMessage(content=msg.get("content", "")))
        elif msg.get("role") == "assistant":
            messages.append(AIMessage(content=msg.get("content", "")))
    return messages

def ask_agent(message: str, agent_key: str = "product_expert", latitude: float | None = None, longitude: float | None = None, chat_history: Optional[List[Dict[str, Any]]] = None, cart_data: Optional[Dict[str, Any]] = None):
    """
    Process a user message through the agent system.
    
    Args:
        message (str): The user's message/query
        agent_key (str): The type of agent to use (default: "product_expert")
        latitude (float | None): Optional latitude for location-aware queries
        longitude (float | None): Optional longitude for location-aware queries
        chat_history (List[Dict[str, str]] | None): Optional chat history for context
        
    Returns:
        Union[str, Dict[str, Any]]: Either a string response or a dictionary containing products
    """
    try:
        print("=== Ask Agent Debug ===")
        print("Message:", message)
        print("Agent key:", agent_key)
        print("Latitude:", latitude)
        print("Longitude:", longitude)
        # print("Chat history:", chat_history)  # Commented out large log
        
        converted_messages = convert_history(chat_history or [])
        print("Converted messages count:", len(converted_messages))

        # Extract product context from recent messages
        recent_products = []
        last_product_query = ""
        
        print("=== Context Extraction Debug ===")
        print("Chat history length:", len(chat_history or []))
        
        # Look for product information in recent messages
        for i, msg in enumerate(reversed(chat_history or [])):
            print(f"Checking message {i}: role={msg.get('role')}, content={msg.get('content', '')[:50]}...")
            # print(f"Message context: {msg.get('context')}")  # Commented out large log
            
            # Check if this message has product context (either from product listing or previous answers)
            if msg.get('role') == 'assistant':
                if 'context' in msg and msg['context'] and isinstance(msg['context'], dict):
                    if 'recent_products' in msg['context'] and msg['context']['recent_products']:
                        recent_products = msg['context']['recent_products']
                        last_product_query = msg['context'].get('last_product_query', '')
                        print(f"✅ Found product context in message {i}: {len(recent_products)} products")
                        break  # Found product context, stop searching
                # Also check if this is a product listing message
                elif 'products' in msg.get('content', '').lower():
                    if 'context' in msg and msg['context'] and isinstance(msg['context'], dict):
                        if 'recent_products' in msg['context']:
                            recent_products = msg['context']['recent_products']
                            last_product_query = msg['context'].get('last_product_query', '')
                            print(f"✅ Found product context in product listing message {i}: {len(recent_products)} products")
                            break  # Found product context, stop searching
        
        print(f"Final extracted context: {len(recent_products)} products, last_query: '{last_product_query}'")
        
        # Extract last_product_inquired from previous context
        last_product_inquired = None
        for msg in reversed(chat_history or []):
            if msg.get('role') == 'assistant' and 'context' in msg and msg['context']:
                if 'last_product_inquired' in msg['context']:
                    last_product_inquired = msg['context']['last_product_inquired']
                    break
        
        # Convert frontend cart format to backend array format
        cart_array = []
        if cart_data and isinstance(cart_data.get('cart'), list):
            cart_array = cart_data.get('cart', [])
        
        state = {
            "query": message,
            "history": chat_history,
            "messages": converted_messages,  # ✅ required for SummarizationNode
            "latitude": latitude,
            "longitude": longitude,
            "conversation_turn": len(chat_history or []) // 2,  # Track conversation turns
            "recent_products": recent_products,
            "last_product_query": last_product_query,
            "last_product_inquired": last_product_inquired,
            "cart": cart_array,  # Use array format directly
        }
        # print("State:", state)  # Commented out large log
        
        result = compiled_graph.invoke(state)
        
        print("Graph result type:", type(result))
        # print("Graph result:", result)  # Commented out large log
        
        if 'products' in result:
            products = result['products']
            if not products:
                return "I couldn't find any products matching your criteria."
                
            # Ensure all required fields for widgets are present
            formatted_products = []
            for product in products:
                # Create a copy to avoid modifying the original
                prod = product.copy()
                
                # If imageUrl is empty but image exists, use image
                if (not prod.get('imageUrl') or not prod['imageUrl']) and prod.get('image'):
                    prod['imageUrl'] = [prod['image']]
                
                # Ensure all required fields have proper defaults
                prod['imageUrl'] = prod.get('imageUrl') or []
                prod['material'] = prod.get('material') or []
                prod['tags'] = prod.get('tags') or []
                prod['colors'] = prod.get('colors') or []
                prod['occasion'] = prod.get('occasion') or []
                prod['embellishment'] = prod.get('embellishment') or []
                prod['sizes'] = prod.get('sizes') or []
                
                formatted_products.append(prod)
            
            # Generate personalized response based on the query
            original_query = result.get('last_product_query', '')
            weather_phrase = ""
            
            # Check if weather was used in the query
            if latitude is not None and longitude is not None and detect_weather_trigger(original_query):
                weather_phrase = fetch_weather(latitude, longitude)
            
            # Create personalized message
            if weather_phrase:
                personalized_message = f"Perfect! Based on your location and the current weather ({weather_phrase}), here are some great options for you:"
            elif "kurta" in original_query.lower():
                personalized_message = f"Great choice! I've found some beautiful kurtas that match your preferences:"
            elif "dress" in original_query.lower():
                personalized_message = f"Lovely! Here are some stunning dresses that would be perfect for you:"
            elif "accessories" in original_query.lower():
                personalized_message = f"Excellent! I've curated some beautiful accessories for you:"
            else:
                personalized_message = f"Wonderful! I've found some amazing products that match your request:"
            
            # Return response with formatted products and context
            return {
                "message": personalized_message,
                "products": formatted_products,  # Return first 5 products with full details
                "context": {
                    "recent_products": result.get('recent_products', []),
                    "last_product_query": result.get('last_product_query', ''),
                    "conversation_turn": result.get('conversation_turn', 0),
                    "last_product_inquired": result.get('last_product_inquired')
                },
                "cart": result.get('cart', {})
            }
        
        if 'answer' in result:
            response = {
                "answer": result['answer'],
                "context": {
                    "recent_products": result.get('recent_products', []),
                    "last_product_query": result.get('last_product_query', ''),
                    "conversation_turn": result.get('conversation_turn', 0),
                    "last_product_inquired": result.get('last_product_inquired')
                },
                "cart": result.get('cart', {})
            }
            print("=== Backend Answer Response Debug ===")
            print("Returning answer response with context length:", len(response.get('context', {}).get('recent_products', [])))
            return response
            
        if 'error' in result:
            return {
                "error": f"Sorry, I encountered an error: {result['error']}",
                "context": {
                    "recent_products": result.get('recent_products', []),
                    "last_product_query": result.get('last_product_query', ''),
                    "conversation_turn": result.get('conversation_turn', 0),
                    "last_product_inquired": result.get('last_product_inquired')
                },
                "cart": result.get('cart', {})
            }
            
        return {
            "answer": "I'm not sure how to help with that. Could you please rephrase your question?",
            "context": {
                "recent_products": result.get('recent_products', []),
                "last_product_query": result.get('last_product_query', ''),
                "conversation_turn": result.get('conversation_turn', 0),
                "last_product_inquired": result.get('last_product_inquired')
            },
            "cart": result.get('cart', {})
        }
            
    except Exception as e:
        print(f"=== Error in ask_agent ===")
        print(f"Error type: {type(e)}")
        print(f"Error message: {str(e)}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        return {
            "error": f"I apologize, but I encountered an error while processing your request: {str(e)}",
            "context": {
                "recent_products": [],
                "last_product_query": "",
                "conversation_turn": 0,
                "last_product_inquired": None
            },
            "cart": {}
        }