import os
import json
from langchain_community.vectorstores import FAISS
from langchain_openai import AzureOpenAIEmbeddings
from langchain.docstore.document import Document
from openai import AzureOpenAI
from dotenv import load_dotenv

# Load environment variables (same logic as agents.py)
dotenv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(dotenv_path)

azure_api_key = os.getenv("AZURE_OPENAI_KEY")
azure_api_version = os.getenv("AZURE_OPENAI_API_VERSION")
azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
azure_deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT")

if not azure_api_key or not azure_api_version or not azure_endpoint or not azure_deployment:
    raise RuntimeError("Missing Azure OpenAI environment variables.")

# Path setup
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
PRODUCTS1_PATH = os.path.join(DATA_DIR, 'products1.json')
PRODUCTS0_PATH = os.path.join(DATA_DIR, 'products.json')
INDEX_PATH = os.path.join(DATA_DIR, 'faiss_index')

# 1. Load product data
def load_products():
    if os.path.exists(PRODUCTS1_PATH):
        with open(PRODUCTS1_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    elif os.path.exists(PRODUCTS0_PATH):
        with open(PRODUCTS0_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    else:
        raise FileNotFoundError('No product data found!')

# 2. Use AzureOpenAI chat client to generate a descriptive paragraph for each product
def generate_description(product, client, deployment):
    # Enhanced prompt to include all new semantic features
    prompt = (
        "Write a comprehensive and detailed description for the following product that includes all available features. "
        "Focus on: design, color, material, brand, occasion, sleeve type, neckline, fit, embellishments, rating, "
        "sizes, categories, price, discount, and other distinguishing features. "
        "Make it natural and engaging for e-commerce search. "
        "Do not include URLs or image links, and do not make up any information not provided.\n\n"
        f"Product Information: {json.dumps(product, ensure_ascii=False, indent=2)}"
    )
    messages = [
        {"role": "system", "content": "You are a professional product copywriter for a premium fashion e-commerce brand. Create detailed, searchable descriptions that highlight all product features and benefits."},
        {"role": "user", "content": prompt}
    ]
    response = client.chat.completions.create(
        model=deployment,
        messages=messages
    )
    return response.choices[0].message.content.strip()

def main():
    print('Loading products...')
    products = load_products()
    print(f'Loaded {len(products)} products.')

    print('Initializing AzureOpenAI chat client...')
    client = AzureOpenAI(
        api_key=azure_api_key,
        api_version=azure_api_version,
        azure_endpoint=azure_endpoint
    )

    print('Generating enhanced product descriptions using LLM...')
    docs = []
    for i, product in enumerate(products):
        print(f'[{i+1}/{len(products)}] Generating description for product: {product.get("title", "(no name)")}')
        description = generate_description(product, client, azure_deployment)
        docs.append(Document(page_content=description, metadata={"product_json": product}))
        print(f'[{i+1}/{len(products)}] Description generated for product: {product.get("title", "(no name)")}')
        print(f'Description: {description[:200]}...')  # Show first 200 chars

    print('Vectorizing with Azure OpenAI embeddings...')
    embeddings = AzureOpenAIEmbeddings(
        azure_endpoint=azure_endpoint,
        api_key=azure_api_key,
        api_version=azure_api_version,
        model="text-embedding-ada-002"
    )
    vectordb = FAISS.from_documents(docs, embeddings)

    print(f'Saving FAISS index to {INDEX_PATH}...')
    vectordb.save_local(INDEX_PATH)
    print('Done!')

if __name__ == '__main__':
    main() 