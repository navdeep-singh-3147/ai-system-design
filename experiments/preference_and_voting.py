"""Small calculations about DPO, GRPO and voting.

Pages:     RLHF, DPO and GRPO; Reasoning models
Run:       python3 preference_and_voting.py    (a few seconds)
"""

import math
import random
from collections import Counter

# --- 1. DPO: how much does the model still learn from a pair? ------------------------------------
#
# A pair has a good answer and a bad one. The "lead" says how much more the model prefers the good
# one now, compared with the model at the start.
#
#   Example: lead 0  -> the model has learned nothing yet: the pair pulls with 0.50
#            lead 40 -> it is already very sure: the pair pulls with 0.02, almost nothing
#
# So pairs that are learned stop by themselves, and difficult pairs get the attention.

BETA = 0.1  # how strongly the lead counts

print("1. DPO")
print("   lead     loss     pull")
for lead in (0, 2, 4, 10, 40):
    loss = math.log(1 + math.exp(-BETA * lead))
    pull = 1 / (1 + math.exp(BETA * lead))
    print(f"   {lead:>4}{loss:>9.3f}{pull:>9.2f}")


# --- 2. GRPO: which tasks teach something? -------------------------------------------------------
#
# The model tries each task 8 times. It learns from the DIFFERENCE between right and wrong tries.
#
#   Example: 8 of 8 right -> no difference, nothing to learn. 0 of 8 right -> the same.
#            4 of 8 right -> clear difference: "more like these four".
#
# "Mixed" is the chance that a group of 8 has at least one right AND one wrong try.

TRIES = 8

print("\n2. GRPO: tasks that are too easy or too hard teach little")
print("   one try is right in    mixed group    right x wrong")
for chance in (0.01, 0.05, 0.10, 0.25, 0.50, 0.75, 0.95):
    all_right, all_wrong = chance**TRIES, (1 - chance) ** TRIES
    mixed = 1 - all_right - all_wrong
    print(f"   {chance:>18.0%}{mixed:>15.0%}{chance * (1 - chance):>17.2f}")


# --- 3. Voting: ask several times, take the most frequent answer ---------------------------------
#
# The right answer is always the same. The wrong ones can all be different.
#
#   Example, 5 tries: 42, 42, 17, 90, 8  -> 42 wins with only 2 of 5 votes
#   For a yes-or-no question there is only ONE wrong answer. All mistakes vote for the same one:
#   yes, yes, no, no, no  -> the wrong answer wins

QUESTIONS = 20_000
RIGHT = 0  # the right answer has the number 0, the wrong ones 1, 2, 3 ...


def share_right_after_vote(chance_right, wrong_kinds, votes):
    """Play 20,000 questions. Return the share in which the vote gives the right answer."""
    wins = 0
    for _ in range(QUESTIONS):
        answers = [
            RIGHT if random.random() < chance_right else 1 + random.randrange(wrong_kinds)
            for _ in range(votes)
        ]
        counts = Counter(sorted(answers))  # sorted, so that equal results come in a fixed order
        most = max(counts.values())
        winners = [answer for answer, count in counts.items() if count == most]
        wins += random.choice(winners) == RIGHT  # if two are equal, chance decides
    return wins / QUESTIONS


random.seed(0)
print("\n3. Voting")
print("   one try is right in    kinds of wrong answers    vote over 5    vote over 15")
for chance_right, wrong_kinds in ((0.4, 1), (0.4, 3), (0.4, 10), (0.3, 10)):
    five = share_right_after_vote(chance_right, wrong_kinds, votes=5)
    fifteen = share_right_after_vote(chance_right, wrong_kinds, votes=15)
    print(f"   {chance_right:>18.0%}{wrong_kinds:>26}{five:>15.0%}{fifteen:>16.0%}")
