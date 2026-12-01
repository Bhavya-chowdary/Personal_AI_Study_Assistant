
import json
import re
from pathlib import Path

from backend.rag.retriever import search_documents
from backend.rag.chain import generate_rag_answer
from backend.core.llm import get_llm


# Configuration
DATASET_PATH = Path("evaluation/test_dataset.json")
OUTPUT_PATH = Path("evaluation/evaluation_results.json")

TOP_K = 5


# --------------------------------------------------
# 1. RETRIEVAL METRICS
# --------------------------------------------------

def calculate_retrieval_metrics(results, relevant_pages, k):

    retrieved = results[:k]

    if not relevant_pages:
        return {
            "precision_at_k": None,
            "recall_at_k": None,
            "mrr": None
        }

    relevant_set = set(relevant_pages)

    # Unique pages retrieved within top K chunks
    retrieved_pages = list(dict.fromkeys(
        item["page_number"] for item in retrieved
    ))

    relevant_retrieved = [
        page for page in retrieved_pages
        if page in relevant_set
    ]

    # Page-level precision
    precision = (
        len(relevant_retrieved) / len(retrieved_pages)
        if retrieved_pages else 0
    )

    # Page-level recall
    recall = (
        len(set(relevant_retrieved)) / len(relevant_set)
    )

    # Reciprocal rank of first relevant chunk
    reciprocal_rank = 0

    for rank, item in enumerate(retrieved, start=1):

        if item["page_number"] in relevant_set:
            reciprocal_rank = 1 / rank
            break

    return {
        "precision_at_k": precision,
        "recall_at_k": recall,
        "mrr": reciprocal_rank
    }


# --------------------------------------------------
# 2. LLM-BASED ANSWER EVALUATION
# --------------------------------------------------

def judge_answer(
    question,
    expected_answer,
    generated_answer,
    context
):

    llm = get_llm()

    prompt = f"""
You are an evaluator for an academic RAG application.

Evaluate the generated answer using the expected answer
and the retrieved study material.

QUESTION:
{question}

EXPECTED ANSWER:
{expected_answer}

RETRIEVED CONTEXT:
{context}

GENERATED ANSWER:
{generated_answer}

Score the answer using these rubrics.

CORRECTNESS:
1 = Completely incorrect or does not answer the question.
2 = Mostly incorrect, with major missing information.
3 = Partially correct.
4 = Mostly correct, with minor omissions.
5 = Fully correct and sufficiently complete.

FAITHFULNESS:
1 = Contains major unsupported claims.
2 = Contains several unsupported claims.
3 = Partially supported by the retrieved context.
4 = Mostly supported by the retrieved context.
5 = Fully supported by the retrieved context.

Important:
- Do not reward an answer merely because it sounds convincing.
- Check the actual retrieved context.
- Do not use outside knowledge.
- If the context does not support the answer, score faithfulness low.
- If the answer refuses because the information is absent,
  compare that refusal with the expected answer.

Return ONLY valid JSON:

{{
    "correctness": 1,
    "faithfulness": 1,
    "reason": "Brief explanation"
}}
"""

    response = llm.invoke(prompt)

    content = str(response.content).strip()

    # Handle Markdown code fences
    content = content.replace("```json", "")
    content = content.replace("```", "").strip()

    # Extract JSON object
    match = re.search(r"\{.*\}", content, re.DOTALL)

    if not match:
        raise ValueError(
            f"Invalid judge response: {content}"
        )

    scores = json.loads(match.group())

    correctness = int(scores["correctness"])
    faithfulness = int(scores["faithfulness"])

    if not 1 <= correctness <= 5:
        raise ValueError("Invalid correctness score")

    if not 1 <= faithfulness <= 5:
        raise ValueError("Invalid faithfulness score")

    return {
        "correctness": correctness,
        "faithfulness": faithfulness,
        "reason": scores.get("reason", "")
    }


# --------------------------------------------------
# 3. DEBUG RETRIEVED CHUNKS
# --------------------------------------------------

def print_retrieval_debug(
    question,
    relevant_pages,
    retrieved
):

    print("\nExpected relevant pages:")
    print(relevant_pages)

    print("\nRetrieved chunks:")

    if not retrieved:
        print("No chunks retrieved.")
        return

    for rank, chunk in enumerate(retrieved, start=1):

        print({
            "rank": rank,
            "page": chunk["page_number"],
            "filename": chunk["filename"],
            "chunk_index": chunk["chunk_index"],
            "text_preview": chunk["text"][:150]
        })


# --------------------------------------------------
# 4. MAIN EVALUATION
# --------------------------------------------------

def main():

    with open(
        DATASET_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        test_cases = json.load(file)

    all_results = []

    for index, test in enumerate(test_cases, start=1):

        question = test["question"]
        document_id = test["document_id"]
        expected_answer = test["expected_answer"]
        relevant_pages = test["relevant_pages"]

        print("\n" + "=" * 60)
        print(f"EVALUATING QUESTION {index}/{len(test_cases)}")
        print("=" * 60)

        print("\nQuestion:", question)

        # ------------------------------------------
        # A. RETRIEVAL
        # ------------------------------------------

        retrieved = search_documents(
            question=question,
            top_k=TOP_K,
            document_id=document_id
        )

        # Print debugging information
        print_retrieval_debug(
            question,
            relevant_pages,
            retrieved
        )

        # Calculate retrieval metrics
        retrieval_metrics = calculate_retrieval_metrics(
            retrieved,
            relevant_pages,
            TOP_K
        )

        # ------------------------------------------
        # B. GENERATE ANSWER
        # ------------------------------------------

        rag_result = generate_rag_answer(
            question=question,
            top_k=TOP_K,
            document_id=document_id
        )

        generated_answer = rag_result["answer"]

        print("\nGenerated answer:")
        print(generated_answer)

        print("\nReturned sources:")
        print(json.dumps(
            rag_result["sources"],
            indent=4
        ))

        # ------------------------------------------
        # C. PREPARE CONTEXT FOR JUDGE
        # ------------------------------------------

        context = "\n\n".join(
            chunk["text"] for chunk in retrieved
        )

        # ------------------------------------------
        # D. ANSWER EVALUATION
        # ------------------------------------------

        answer_metrics = judge_answer(
            question=question,
            expected_answer=expected_answer,
            generated_answer=generated_answer,
            context=context
        )

        # ------------------------------------------
        # E. FALLBACK EVALUATION
        # ------------------------------------------

        fallback_correct = None

        if not relevant_pages:

            fallback_correct = (
                len(rag_result["sources"]) == 0
            )

        # ------------------------------------------
        # F. STORE RESULTS
        # ------------------------------------------

        result = {

            "question": question,

            "document_id": document_id,

            "expected_answer": expected_answer,

            "relevant_pages": relevant_pages,

            "retrieved_pages": [
                chunk["page_number"]
                for chunk in retrieved
            ],

            "retrieved_chunks": [
                {
                    "page_number": chunk["page_number"],
                    "chunk_index": chunk["chunk_index"],
                    "text": chunk["text"],
                    "rerank_score": chunk.get("rerank_score")
                }
                for chunk in retrieved
            ],

            "retrieval_metrics": retrieval_metrics,

            "generated_answer": generated_answer,

            "returned_sources": rag_result["sources"],

            "answer_metrics": answer_metrics,

            "unanswerable_fallback_correct": fallback_correct
        }

        all_results.append(result)

        print("\nRetrieval metrics:")
        print(retrieval_metrics)

        print("\nAnswer metrics:")
        print(answer_metrics)


    # --------------------------------------------------
    # 5. CALCULATE SUMMARY
    # --------------------------------------------------

    def average_metric(metric_name, section):

        values = [
            item[section][metric_name]
            for item in all_results
            if item[section][metric_name] is not None
        ]

        return (
            sum(values) / len(values)
            if values else None
        )


    fallback_results = [
        item["unanswerable_fallback_correct"]
        for item in all_results
        if item["unanswerable_fallback_correct"] is not None
    ]

    fallback_accuracy = (
        sum(fallback_results) / len(fallback_results)
        if fallback_results else None
    )


    summary = {

        "total_questions": len(all_results),

        "precision_at_k": average_metric(
            "precision_at_k",
            "retrieval_metrics"
        ),

        "recall_at_k": average_metric(
            "recall_at_k",
            "retrieval_metrics"
        ),

        "mrr": average_metric(
            "mrr",
            "retrieval_metrics"
        ),

        "average_correctness": average_metric(
            "correctness",
            "answer_metrics"
        ),

        "average_faithfulness": average_metric(
            "faithfulness",
            "answer_metrics"
        ),

        "unanswerable_fallback_accuracy": fallback_accuracy
    }


    # --------------------------------------------------
    # 6. SAVE RESULTS
    # --------------------------------------------------

    output = {

        "evaluation_configuration": {
            "top_k": TOP_K,
            "dataset": str(DATASET_PATH)
        },

        "summary": summary,

        "details": all_results
    }

    with open(
        OUTPUT_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            output,
            file,
            indent=4,
            ensure_ascii=False
        )


    print("\n" + "=" * 60)
    print("FINAL EVALUATION SUMMARY")
    print("=" * 60)

    print(json.dumps(summary, indent=4))

    print("\nDetailed results saved to:")
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()
