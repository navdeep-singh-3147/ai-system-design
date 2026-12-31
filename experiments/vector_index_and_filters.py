"""Vector search: speed against quality, filters, and fewer bits.

Page:      Embeddings and vector search
Run:       python3 vector_index_and_filters.py    (about 15 seconds, needs faiss-cpu)

100,000 invented texts, each one a vector with 64 numbers, and 500 questions.

    1. A graph index (HNSW) looks at some candidates and not at all texts. How many are enough?
    2. How much is lost if each number has 8 bits or 1 bit, and not 32?
    3. A user may see only a part of the texts. Where do you put the filter?

All results are compared with the exact search, which looks at every text.

    Example: the exact top 10 are texts 1 to 10. The index finds 1 to 9 and text 77.
    Recall = 9 of 10 = 90%.

The times depend on your computer. The recall should be nearly the same everywhere.
"""

import time

import faiss
import numpy as np

SIZE, TEXTS, QUESTIONS, TOP = 64, 100_000, 500, 10


def make_vectors(rng, centers, count):
    """Vector = one of 300 topics + noise. All get the length 1, so only the direction counts."""
    topic = rng.randint(0, len(centers), count)
    vectors = (centers[topic] + rng.randn(count, SIZE) * 0.8).astype("float32")
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def recall(found, exact):
    """Average share of the true top 10 that was found."""
    shares = [len(set(f) & set(e)) / len(e) for f, e in zip(found, exact)]
    return np.mean(shares)


def timed_search(index, questions, count, **options):
    """Return the ids that were found, and the time for one question in milliseconds."""
    start = time.time()
    _, ids = index.search(questions, count, **options)
    return ids, (time.time() - start) / len(questions) * 1000


rng = np.random.RandomState(0)
centers = rng.randn(300, SIZE)
texts = make_vectors(rng, centers, TEXTS)
questions = make_vectors(rng, centers, QUESTIONS)

faiss.omp_set_num_threads(1)  # one processor core, so that the times can be compared
exact_index = faiss.IndexFlatIP(SIZE)
exact_index.add(texts)
exact, exact_time = timed_search(exact_index, questions, TOP)

# Building may use all cores, searching uses one.
faiss.omp_set_num_threads(16)
graph = faiss.IndexHNSWFlat(SIZE, 16, faiss.METRIC_INNER_PRODUCT)  # 16 links for each text (M)
graph.hnsw.efConstruction = 200  # care while building
graph.add(texts)
faiss.omp_set_num_threads(1)


# --- 1. How many candidates? ---------------------------------------------------------------------

print("1. Graph index: candidates against quality")
print(f"{'candidates (ef)':>18}{'recall':>9}{'time':>11}")
for candidates in (10, 20, 50, 100, 200, 400):
    graph.hnsw.efSearch = candidates
    found, milliseconds = timed_search(graph, questions, TOP)
    print(f"{candidates:>18}{recall(found, exact):>9.1%}{milliseconds:>8.2f} ms")
print(f"{'exact search':>18}{1:>9.1%}{exact_time:>8.2f} ms")


# --- 2. Fewer bits -------------------------------------------------------------------------------

print("\n2. Fewer bits for each number")
in_8_bits = faiss.IndexScalarQuantizer(
    SIZE, faiss.ScalarQuantizer.QT_8bit, faiss.METRIC_INNER_PRODUCT
)
in_8_bits.train(texts)  # finds the smallest and largest value of each column
in_8_bits.add(texts)
found, _ = timed_search(in_8_bits, questions, TOP)
print(f"   {'8 bits':<42}{recall(found, exact):>6.0%}")

# 1 bit: only keep if a number is positive. Example: (0.3, -0.1, 0.8, -0.5) becomes 1 0 1 0.
# 64 numbers become 64 bits = 8 bytes, and not 256.
in_1_bit = faiss.IndexBinaryFlat(SIZE)
in_1_bit.add(np.packbits(texts > 0, axis=1))
question_bits = np.packbits(questions > 0, axis=1)

for count in (10, 100, 400):
    _, rough = in_1_bit.search(question_bits, count)
    if count == TOP:
        found, name = rough, "1 bit, take the best 10"
    else:
        # Second look: sort the rough candidates again, now with the exact numbers.
        found = np.array(
            [
                ids[np.argsort(-(texts[ids] @ question))[:TOP]]
                for ids, question in zip(rough, questions)
            ]
        )
        name = f"1 bit, best {count}, then sort them exactly"
    print(f"   {name:<42}{recall(found, exact):>6.0%}")


# --- 3. The filter -------------------------------------------------------------------------------
#
#   After the search    Search first, then remove what the user may not see.
#                       Example: 100 found, 2% allowed -> about 2 remain, and you wanted 10.
#   Inside the graph    Walk through the graph, but only collect allowed texts.
#   Only allowed        Do not use the graph. Compare the question with every allowed text.

CANDIDATES = 100

print(f"\n3. Filter: how many of the right texts are found? ({CANDIDATES} candidates)")
print(
    f"{'user may see':>15}{'after':>9}{'(empty)':>10}{'inside':>9}{'only allowed':>16}{'time':>9}"
)
for share in (0.2, 0.02, 0.005, 0.001):
    allowed = np.sort(rng.choice(TEXTS, int(TEXTS * share), replace=False))

    # Only allowed: this is exact, so it is also the right result for the other two.
    small_index = faiss.IndexFlatIP(SIZE)
    small_index.add(texts[allowed])
    places, allowed_time = timed_search(small_index, questions, TOP)
    right = allowed[places]  # place in the small index -> id of the text

    # After the search
    graph.hnsw.efSearch = CANDIDATES
    found, _ = timed_search(graph, questions, CANDIDATES)
    allowed_set = set(allowed.tolist())
    remaining = [[i for i in ids if i in allowed_set][:TOP] for ids in found]
    empty = np.mean([len(ids) == 0 for ids in remaining])  # the user sees "nothing found"

    # Inside the graph
    options = faiss.SearchParametersHNSW(sel=faiss.IDSelectorBatch(allowed), efSearch=CANDIDATES)
    inside, _ = timed_search(graph, questions, TOP, params=options)

    print(
        f"{share:>15.1%}{recall(remaining, right):>9.0%}{empty:>10.0%}"
        f"{recall(inside, right):>9.0%}{'100%':>16}{allowed_time:>8.3f} ms"
    )
