"""
Text Chunker
Splits long documents into overlapping chunks suitable for embedding.
Strategy: sentence-aware chunking with overlap.
"""


def chunk_text(
    text: str,
    chunk_size: int = 512,
    chunk_overlap: int = 64,
    min_chunk_size: int = 50,
) -> list[str]:
    """
    Split text into overlapping chunks, respecting sentence boundaries.

    Args:
        text: Input text to chunk
        chunk_size: Target number of characters per chunk
        chunk_overlap: Number of overlapping characters between chunks
        min_chunk_size: Minimum chunk size (discard smaller ones)

    Returns:
        List of text chunks
    """
    if not text or not text.strip():
        return []

    # Split into sentences first
    sentences = _split_sentences(text)
    if not sentences:
        return []

    chunks = []
    current_chunk: list[str] = []
    current_length = 0

    for sentence in sentences:
        sentence_len = len(sentence)

        # If single sentence exceeds chunk_size, force-split it
        if sentence_len > chunk_size:
            # Flush current chunk first
            if current_chunk:
                chunks.append(" ".join(current_chunk))
            # Force-split the long sentence
            for i in range(0, sentence_len, chunk_size - chunk_overlap):
                sub = sentence[i : i + chunk_size]
                if len(sub) >= min_chunk_size:
                    chunks.append(sub)
            current_chunk = []
            current_length = 0
            continue

        # Check if adding this sentence exceeds chunk_size
        if current_length + sentence_len + 1 > chunk_size:
            # Save current chunk
            if current_chunk:
                chunk_text_str = " ".join(current_chunk)
                if len(chunk_text_str) >= min_chunk_size:
                    chunks.append(chunk_text_str)

            # Start new chunk with overlap
            overlap_chars = 0
            overlap_sentences: list[str] = []
            for s in reversed(current_chunk):
                if overlap_chars + len(s) <= chunk_overlap:
                    overlap_sentences.insert(0, s)
                    overlap_chars += len(s) + 1
                else:
                    break

            current_chunk = overlap_sentences + [sentence]
            current_length = sum(len(s) for s in current_chunk) + len(current_chunk) - 1
        else:
            current_chunk.append(sentence)
            current_length += sentence_len + 1

    # Don't forget the last chunk
    if current_chunk:
        final = " ".join(current_chunk)
        if len(final) >= min_chunk_size:
            chunks.append(final)

    return chunks


def _split_sentences(text: str) -> list[str]:
    """
    Split text into sentences using simple heuristics.
    Handles: periods, question marks, exclamation marks, newlines.
    """
    import re

    # Split on sentence-ending punctuation followed by space/newline
    raw = re.split(r"(?<=[.!?])\s+|\n{2,}", text)
    sentences = [s.strip() for s in raw if s.strip()]
    return sentences


def chunk_with_metadata(
    text: str,
    metadata: dict,
    chunk_size: int = 512,
    chunk_overlap: int = 64,
) -> list[dict]:
    """
    Chunk text and attach metadata to each chunk.

    Args:
        text: Input text
        metadata: Dict of metadata (ticker, date, source, doc_type, etc.)
        chunk_size: Target chunk size
        chunk_overlap: Overlap between chunks

    Returns:
        List of dicts: [{"content": "...", "metadata": {..., "chunk_index": 0}}]
    """
    chunks = chunk_text(text, chunk_size, chunk_overlap)
    results = []
    for i, chunk in enumerate(chunks):
        results.append({
            "content": chunk,
            "metadata": {
                **metadata,
                "chunk_index": i,
                "total_chunks": len(chunks),
            },
        })
    return results
