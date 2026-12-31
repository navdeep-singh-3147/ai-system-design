"""Training a search model: is a larger batch better, or are harder examples?

Page:      Training embedding models
Run:       python3 hard_negatives.py    (about 30 seconds)

A search model turns a question and a text into vectors. It learns from pairs: the right text must
be closer to the question than the other texts in the batch. These others are the "negatives".

    Example question:      "How long does a refund to a card take?"
    Right text:            "Refunds to a card take 5 to 7 days."
    Easy negative:         "How to reset your password."             another topic
    HARD negative:         "Refunds to the wallet take 2 hours."     same topic, wrong detail

The invented world here: 50 topics with 20 texts each. Texts of one topic differ only in details.

What to look for: with a batch of 8, the model finds the right topic (100%), but the right text
only in 25%. Four hard negatives for each question lift this to 66%. And the training loss
tells you nothing about it: 0.07 can mean 25% or 74%.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F

TOPICS, TEXTS_PER_TOPIC, SIZE = 50, 20, 64
TEXTS = TOPICS * TEXTS_PER_TOPIC
HARD_PER_QUESTION = 4
TEMPERATURE = 0.05  # a small value makes the model look closely at texts that are nearly equal
STEPS = 600

torch.set_num_threads(8)


def make_world():
    """Text = topic + small detail. A question is the same text "in other words"."""
    torch.manual_seed(7)
    topics = torch.randn(TOPICS, SIZE)
    details = torch.randn(TOPICS, TEXTS_PER_TOPIC, SIZE) * 0.35  # details are small on purpose
    texts = (topics[:, None] + details).reshape(-1, SIZE)
    other_words = torch.linalg.qr(torch.randn(SIZE, SIZE))[0]  # a fixed rotation
    return texts, other_words


def make_questions(texts, other_words, ids):
    """Rotate the text (other words) and add noise (people write inexactly)."""
    return texts[ids] @ other_words + 0.35 * torch.randn(len(ids), SIZE)


def make_encoder():
    return nn.Sequential(nn.Linear(SIZE, 128), nn.GELU(), nn.Linear(128, 48))


def pick_hard_negatives(ids):
    """For each right text, take 4 others from the SAME topic.

    Example: text 47 is in topic 2 (texts 40 to 59). Possible hard negatives: 41, 44, 52, 58.
    """
    first_of_topic = (ids // TEXTS_PER_TOPIC)[:, None] * TEXTS_PER_TOPIC
    chosen = first_of_topic + torch.randint(0, TEXTS_PER_TOPIC, (len(ids), HARD_PER_QUESTION))
    next_in_topic = first_of_topic + (chosen + 1) % TEXTS_PER_TOPIC
    is_right_text = chosen == ids[:, None]
    return torch.where(is_right_text, next_in_topic, chosen).flatten()


def train(batch, hard):
    """Train both encoders. Return them with the last loss."""
    texts, other_words = make_world()
    torch.manual_seed(0)
    question_encoder, text_encoder = make_encoder(), make_encoder()
    weights = [*question_encoder.parameters(), *text_encoder.parameters()]
    optimizer = torch.optim.AdamW(weights, lr=2e-3)

    for _ in range(STEPS):
        ids = torch.randperm(TEXTS)[:batch]
        questions = F.normalize(question_encoder(make_questions(texts, other_words, ids)), dim=-1)

        # Column 0 is the right text of question 0, column 1 of question 1, and so on.
        # Hard negatives are added as more columns on the right.
        columns = torch.cat([ids, pick_hard_negatives(ids)]) if hard else ids
        candidates = F.normalize(text_encoder(texts[columns]), dim=-1)
        scores = questions @ candidates.T / TEMPERATURE

        # The right text can appear twice (as a hard negative of another question).
        # Then it must not be punished, so hide the second one.
        right_place = torch.arange(batch)
        duplicate = columns[None] == ids[:, None]
        duplicate[right_place, right_place] = False
        scores = scores.masked_fill(duplicate, -1e9)

        loss = F.cross_entropy(scores, right_place)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

    return question_encoder, text_encoder, texts, other_words, loss.item()


@torch.no_grad()
def test(question_encoder, text_encoder, texts, other_words):
    """Ask three questions for each text, and search in all 1,000 texts."""
    ids = torch.arange(TEXTS).repeat(3)
    questions = F.normalize(question_encoder(make_questions(texts, other_words, ids)), dim=-1)
    found = (questions @ F.normalize(text_encoder(texts), dim=-1).T).topk(5).indices

    text_first = (found[:, 0] == ids).float().mean().item()
    text_in_5 = (found == ids[:, None]).any(1).float().mean().item()
    same_topic = found[:, 0] // TEXTS_PER_TOPIC == ids // TEXTS_PER_TOPIC
    return text_first, text_in_5, same_topic.float().mean().item()


print(f"{'':<30}{'text on':>9}{'text in':>9}{'topic on':>10}{'last':>7}")
print(f"{'':<30}{'place 1':>9}{'first 5':>9}{'place 1':>10}{'loss':>7}")
for batch, hard in ((8, False), (32, False), (128, False), (512, False), (8, True), (32, True)):
    *model_and_world, loss = train(batch, hard)
    first, in_5, topic = test(*model_and_world)
    name = f"batch {batch}" + (f" + {HARD_PER_QUESTION} hard negatives" if hard else "")
    print(f"{name:<30}{first:>9.0%}{in_5:>9.0%}{topic:>10.0%}{loss:>7.2f}")
