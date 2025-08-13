import os
from langchain_community.vectorstores import FAISS
from langchain_openai import AzureOpenAIEmbeddings
from dotenv import load_dotenv

# Load environment variables
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
INDEX_PATH = os.path.join(DATA_DIR, 'faiss_index')
dotenv_path = os.path.join(BASE_DIR, '.env')
load_dotenv(dotenv_path)

azure_api_key = os.getenv("AZURE_OPENAI_KEY")
azure_api_version = os.getenv("AZURE_OPENAI_API_VERSION")
azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
azure_deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT")

if not azure_api_key or not azure_api_version or not azure_endpoint or not azure_deployment:
    raise RuntimeError("Missing Azure OpenAI environment variables.")

# Initialize embeddings
embeddings = AzureOpenAIEmbeddings(
    azure_endpoint=azure_endpoint,
    api_key=azure_api_key,
    api_version=azure_api_version,
    model="text-embedding-ada-002"
)

# Load FAISS index
def load_faiss_index():
    print(f"Loading FAISS index from {INDEX_PATH}...")
    vectordb = FAISS.load_local(INDEX_PATH, embeddings, allow_dangerous_deserialization=True)
    print("Index loaded.")
    return vectordb

def test_queries(vectordb):
    queries = [
        "Show me a red dress under 5000",
        "What are the available sizes for men's shirts?",
        "Find a blue kurta in ready to wear collection",
        "List accessories for women",
        "Show me premium products",
        "Find embroidered cotton kurtas",
        "Show me products with discount",
        "Find formal wear for office"
    ]
    for q in queries:
        print(f"\nQuery: {q}")
        results = vectordb.similarity_search(q, k=3)
        for i, doc in enumerate(results):
            print(f"  Result {i+1}:")
            print(f"    Description: {doc.page_content}")
            print(f"    Complete Metadata: {doc.metadata}")
            print(f"    ---")

def main():
    vectordb = load_faiss_index()
    test_queries(vectordb)

if __name__ == '__main__':
    main() 