import csv
from pathlib import Path

from detector import detect_bug
from retriever import MCPRetriever
from explainer import build_explanation


def rerank_with_retrieval(candidates, context, retriever):
    """
    Rerank candidate bug lines using MCP retrieval scores.
    """
    ranked = []

    for cand in candidates:

        line_no = cand["line_no"]
        line_text = cand["line_text"]
        bug_type = cand["bug_type"]
        base_score = cand["score"]

        docs = retriever.search(
            context=context,
            line_text=line_text,
            bug_type=bug_type
        )

        retrieval_score = 0

        if docs:
            top_doc = docs[0]
            retrieval_score = int(top_doc.get("score", 0) * 100)

        total_score = base_score + retrieval_score

        ranked.append({
            "line_no": line_no,
            "line_text": line_text,
            "bug_type": bug_type,
            "score": total_score,
            "docs": docs
        })

    ranked.sort(key=lambda x: x["score"], reverse=True)

    return ranked


def main():

    # project root
    base_dir = Path(__file__).resolve().parent.parent

    input_csv = base_dir / "samples.csv"
    output_csv = base_dir / "output.csv"

    retriever = MCPRetriever()

    results = []

    with open(input_csv, "r", encoding="utf-8") as f:

        reader = csv.DictReader(f)

        for row in reader:

            sample_id = row.get("ID", "").strip()
            context = row.get("Context", "")
            code = row.get("Code", "")

            print(f"\nProcessing ID={sample_id}")

            # 1️⃣ detector returns candidate lines
            detection = detect_bug(code, context)

            candidates = detection.get("candidates", [])

            # fallback if detector returned only one line
            if not candidates:
                candidates = [{
                    "line_no": detection.get("bug_lines", [1])[0],
                    "line_text": detection.get("line_text", ""),
                    "bug_type": detection.get("bug_type", "generic_api_misuse"),
                    "score": detection.get("score", 0)
                }]

            # 2️⃣ rerank using MCP retrieval
            ranked = rerank_with_retrieval(candidates, context, retriever)

            best = ranked[0]

            line_text = best["line_text"]
            bug_type = best["bug_type"]
            retrieved_docs = best["docs"]

            # choose top suspicious lines
            top_lines = sorted({item["line_no"] for item in ranked[:3]})

            bug_line_str = ",".join(str(x) for x in top_lines)

            print("Detected bug type:", bug_type)
            print("Top suspicious lines:", top_lines)

            # 3️⃣ generate explanation
            explanation = build_explanation(
                bug_type=bug_type,
                line_text=line_text,
                retrieved_docs=retrieved_docs
            )

            results.append({
                "ID": sample_id,
                "Bug Line": bug_line_str,
                "Explanation": explanation
            })

    # write output
    with open(output_csv, "w", newline="", encoding="utf-8") as f:

        writer = csv.DictWriter(
            f,
            fieldnames=["ID", "Bug Line", "Explanation"]
        )

        writer.writeheader()
        writer.writerows(results)

    print("\n✅ Finished")
    print(f"Output saved to: {output_csv}")


if __name__ == "__main__":
    main()