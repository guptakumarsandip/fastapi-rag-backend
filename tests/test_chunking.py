from app.services.chunking import chunk_text

def test_fixed_chunks_obey_size():
    chunks = chunk_text("abcdefghij" * 20, "fixed", 30, 5)
    assert chunks
    assert all(len(chunk) <= 30 for chunk in chunks)

def test_recursive_chunks_obey_size():
    text = "First sentence. Second sentence.\n\nA new paragraph. " * 20
    chunks = chunk_text(text, "recursive", 80, 10)
    assert chunks
    assert all(len(chunk) <= 80 for chunk in chunks)

def test_empty_text():
    assert chunk_text("   ", "fixed", 100, 10) == []
