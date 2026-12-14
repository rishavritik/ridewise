
import re
from pathlib import Path
from collections import Counter


PROJECT_ROOT = Path(__file__).resolve().parent.parent
POLICY_DIR = PROJECT_ROOT / "data" / "processed" / "policies"

STOPWORDS = {
    "the", "is", "are", "a", "an", "and", "or", "to", "of",
    "in", "on", "for", "with", "what", "how", "when", "where",
    "do", "does", "can", "i", "my", "me", "if", "will", "be",
    "it", "this", "that", "you", "your", "we", "our"
}


def tokenize(text: str) -> list[str]:
    """Normalize text and extract searchable words."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [word for word in words if word not in STOPWORDS]


def load_policy_chunks() -> list[dict]:
    """Load extracted policies and preserve their page references."""
    if not POLICY_DIR.exists():
        raise FileNotFoundError(
            f"Policy directory not found: {POLICY_DIR}"
        )

    files = sorted(POLICY_DIR.glob("*.txt"))

    if not files:
        raise FileNotFoundError(
            "No extracted policy text found. "
            "Run scripts/extract_policies.py first."
        )

    chunks = []

    for file_path in files:
        content = file_path.read_text(encoding="utf-8")

        # Each extracted page starts with --- PAGE N ---
        pages = re.split(
            r"--- PAGE (\d+) ---",
            content
        )

        for index in range(1, len(pages), 2):
            page_number = int(pages[index])
            page_text = pages[index + 1].strip()

            # Split long pages into paragraph groups.
            paragraphs = [
                p.strip()
                for p in re.split(r"\n\s*\n", page_text)
                if p.strip()
            ]

            current_chunk = ""

            for paragraph in paragraphs:
                if len(current_chunk) + len(paragraph) > 1200:
                    if current_chunk.strip():
                        chunks.append({
                            "source": file_path.name,
                            "page": page_number,
                            "text": current_chunk.strip(),
                        })

                    current_chunk = paragraph
                else:
                    current_chunk += "\n\n" + paragraph

            if current_chunk.strip():
                chunks.append({
                    "source": file_path.name,
                    "page": page_number,
                    "text": current_chunk.strip(),
                })

    return chunks


def search_policies(question: str, top_k: int = 5) -> list[dict]:
    """Rank policy chunks using keyword overlap and frequency."""

    query_words = set(tokenize(question))

    if not query_words:
        return []

    chunks = load_policy_chunks()
    results = []

    for chunk in chunks:
        document_words = tokenize(chunk["text"])
        word_counts = Counter(document_words)

        score = sum(
            word_counts[word]
            for word in query_words
        )

        if score > 0:
            results.append({
                **chunk,
                "score": score,
            })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results[:top_k]


if __name__ == "__main__":
    question = input("Enter your policy question: ")

    results = search_policies(question)

    if not results:
        print("\nNo matching policy passages found.")
    else:
        print(f"\nFound {len(results)} relevant passages.")

        for index, result in enumerate(results, start=1):
            print("\n" + "=" * 60)
            print(f"RESULT {index}")
            print(f"SOURCE: {result['source']}")
            print(f"PAGE: {result['page']}")
            print(f"SCORE: {result['score']}")
            print("\nTEXT:")
            print(result["text"])
