from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# Load the embedding model once
model = SentenceTransformer("all-MiniLM-L6-v2")


def semantic_similarity(text1, text2):
    """
    Returns cosine similarity between two texts (0–1).
    """
    embeddings = model.encode([text1, text2])
    score = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
    return float(score)