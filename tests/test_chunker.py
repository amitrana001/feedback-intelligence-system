from app.ingestion.chunker import chunk_text


def test_chunker_overlap():
    text = "A" * 1200
    chunks = chunk_text(text, max_size=500, overlap=50)
    assert len(chunks) > 1
    assert chunks[1].startswith(chunks[0][-50:])
