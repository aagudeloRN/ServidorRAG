import asyncio
import json
import os
import requests
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import faithfulness, answer_relevancy, context_precision
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

# Configuration
API_URL = "http://localhost:8100/query"
DATASET_PATH = os.path.join(os.path.dirname(__file__), "test_dataset.json")
OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "evaluation_results.json")

# Initialize OpenAI metrics provider (RAGAS uses this as "Judge")
# Requires OPENAI_API_KEY environment variable
llm_judge = ChatOpenAI(model="gpt-3.5-turbo")
embeddings_judge = OpenAIEmbeddings()

async def get_rag_response(question: str):
    """
    Query the local RAG API.
    Expected API Response:
    {
        "answer": "...",
        "generated_at": "...",
        "context_sources": [
            {"content": "...", "source": "doc1.pdf"}, ...
        ]
    }
    """
    try:
        payload = {
            "question": question,
            "mode": "hybrid",
            "enable_rerank": True,
            "enable_decomposition": False
        }
        # Note: Adjust payload structure based on your specific API definition
        response = requests.post(API_URL, json=payload, timeout=300)
        response.raise_for_status()
        data = response.json()
        
        answer = data.get("answer", "")
        # Extract contexts list of strings
        contexts = [src.get("content", "") for src in data.get("context_sources", [])]
        
        return answer, contexts
    except Exception as e:
        print(f"Error querying API for '{question}': {e}")
        return None, []

async def main():
    print(f"Loading dataset from {DATASET_PATH}...")
    with open(DATASET_PATH, "r") as f:
        data = json.load(f)

    questions = []
    ground_truths = []
    answers = []
    contexts_list = []

    print(f"Running evaluation on {len(data)} questions...")
    
    for item in data:
        q = item["question"]
        gt = item["ground_truth"]
        
        print(f"Querying: {q}")
        ans, ctx = await get_rag_response(q)
        
        if ans:
            questions.append(q)
            ground_truths.append(gt)
            answers.append(ans)
            contexts_list.append(ctx)
        else:
            print(f"Skipping '{q}' due to API error.")

    if not questions:
        print("No successful queries. Exiting.")
        return

    # Prepare dataset for RAGAS
    # RAGAS expects: question, answer, contexts, ground_truth
    # contexts should be list[list[str]]
    # ground_truth should be list[str] (or list[list[str]] in newer versions, checking docs...)
    # Standard format: 'ground_truth' (string) wrapping in list is safer for some versions
    
    eval_data = {
        "question": questions,
        "answer": answers,
        "contexts": contexts_list,
        "ground_truth": ground_truths
    }
    
    dataset = Dataset.from_dict(eval_data)

    print("Calculating RAGAS metrics (this may take a moment using OpenAI)...")
    
    # Run evaluation
    results = evaluate(
        dataset=dataset,
        metrics=[
            faithfulness,
            answer_relevancy,
            context_precision
        ],
        llm=llm_judge,
        embeddings=embeddings_judge
    )

    print("\n=== Evaluation Results ===")
    print(results)
    
    # Save results
    df = results.to_pandas()
    df.to_json(OUTPUT_PATH, orient="records", indent=2)
    print(f"Detailed results saved to {OUTPUT_PATH}")

if __name__ == "__main__":
    asyncio.run(main())
