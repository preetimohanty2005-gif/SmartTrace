
from sentence_transformers import SentenceTransformer, util

# Load the pretrained semantic model
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def calculate_similarity(requirement_text, test_case_text):

    embeddings = model.encode(
        [requirement_text, test_case_text],
        convert_to_tensor=True
    )

    score = util.cos_sim(embeddings[0], embeddings[1])

    return round(float(score) * 100, 2)
