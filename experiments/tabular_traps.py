"""Five classic mistakes with tables of data, each one measured.

Page:      Machine learning basics for AI interviews
Run:       python3 tabular_traps.py    (about 1 minute)

The invented data: 30,000 payments, about 1.7% are fraud. 20 columns, 8 of them are useful.

    1. Four models on the same data
    2. Copying the rare cases BEFORE the split: the test becomes worthless
    3. Choosing columns with all data: a model that "predicts" pure noise
    4. L1 and L2: which one removes useless columns?
    5. Too many trees: when does a model learn by heart?

The numbers in the tables:
    precision   10 alarms, 9 are really fraud                        -> 90%
    recall      100 frauds, 31 were found                            -> 31%
    PR-AUC      both together, over all limits. A model that guesses gets 0.017 here
    ROC-AUC     looks good even for weak models if frauds are rare. Do not trust it alone
"""

import warnings

import numpy as np
from sklearn.datasets import make_classification
from sklearn.ensemble import (
    GradientBoostingClassifier,
    HistGradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.feature_selection import SelectKBest
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

warnings.filterwarnings("ignore")
rng = np.random.RandomState(0)


def new_forest():
    return RandomForestClassifier(300, n_jobs=-1, random_state=0)


def copy_rare_cases(x, y, copies):
    """Add each fraud case several times. Example: 2 frauds and 3 copies = 6 more rows."""
    rare = np.repeat(np.where(y == 1)[0], copies)
    return np.vstack([x, x[rare]]), np.r_[y, y[rare]]


def print_header():
    print(f"{'':<32}{'ROC-AUC':>9}{'PR-AUC':>9}{'precision':>11}{'recall':>9}{'avg. chance':>13}")


def print_result(name, model, x, y):
    chance = model.predict_proba(x)[:, 1]  # chance of fraud for each payment
    alarm = chance > 0.5
    print(
        f"{name:<32}{roc_auc_score(y, chance):>9.2f}{average_precision_score(y, chance):>9.2f}"
        f"{precision_score(y, alarm):>11.0%}{recall_score(y, alarm):>9.0%}{chance.mean():>13.1%}"
    )


x, y = make_classification(
    30_000,
    n_features=20,
    n_informative=8,
    n_redundant=2,
    weights=[0.985],
    class_sep=0.9,
    flip_y=0.005,
    random_state=1,
)
# stratify=y: both parts get the same share of fraud
x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.3, stratify=y, random_state=0)


# --- 1. Four models ------------------------------------------------------------------------------

print(f"1. Four models ({y.mean():.1%} of the payments are fraud)")
print_header()
for name, model in (
    ("one tree", DecisionTreeClassifier(random_state=0)),
    ("logistic regression", LogisticRegression(max_iter=1000)),
    ("random forest", new_forest()),
    ("boosted trees", HistGradientBoostingClassifier(random_state=0)),
):
    print_result(name, model.fit(x_train, y_train), x_test, y_test)


# --- 2. Copies before the split ------------------------------------------------------------------
#
#   Right:  split first, then copy the frauds in the training part only.
#   Wrong:  copy first, then split. Now copies of the SAME fraud are in both parts.
#           Example: fraud 17 is now there 57 times. About 40 go to the training and 17 to the test.
#           The model has seen every "new" fraud before. The test shows 100%, and it means nothing.

copies = int((y_train == 0).sum() / (y_train == 1).sum())  # until both classes are equal

print(f"\n2. Each fraud copied {copies} times")
print_header()
x_more, y_more = copy_rare_cases(x_train, y_train, copies)
print_result("forest, copied AFTER split", new_forest().fit(x_more, y_more), x_test, y_test)
boosted = HistGradientBoostingClassifier(random_state=0).fit(x_more, y_more)
print_result("boosted, copied AFTER split", boosted, x_test, y_test)

x_all, y_all = copy_rare_cases(x, y, copies)
x_a, x_b, y_a, y_b = train_test_split(x_all, y_all, test_size=0.3, random_state=0)
print_result("forest, copied BEFORE split", new_forest().fit(x_a, y_a), x_b, y_b)


# --- 3. A model that predicts noise --------------------------------------------------------------
#
# 100 people, 5,000 random columns, and a random result. Nothing can be predicted: 50% is right.
#
#   Wrong:  choose the 20 best columns with ALL people, then test.
#           Among 5,000 random columns, some fit by luck, also for the people in the test.
#   Right:  choose the columns again in each round, with the training people only.

noise = rng.randn(100, 5000)
result = rng.randint(0, 2, 100)

chosen_with_all = SelectKBest(k=20).fit_transform(noise, result)
wrong = cross_val_score(LogisticRegression(), chosen_with_all, result, cv=5).mean()
inside = make_pipeline(SelectKBest(k=20), LogisticRegression())
right = cross_val_score(inside, noise, result, cv=5).mean()

print("\n3. Predicting pure noise (50% would be honest)")
print(f"   columns chosen with all data          {wrong:.0%}")
print(f"   columns chosen inside each round      {right:.0%}   (still luck: only 100 people)")


# --- 4. L1 and L2 --------------------------------------------------------------------------------
#
# Both keep the weights small. L1 pushes them to exactly 0, L2 only near to it.
# 100 columns: 20 real ones (8 decide the result) and 80 with pure noise.

wide = np.hstack([x[:4000], rng.randn(4000, 80)])
wide = StandardScaler().fit_transform(wide)
label = (x[:4000, :8] @ rng.randn(8) > 0).astype(int)

print("\n4. Columns that the model still uses, of 100")
for penalty in ("l1", "l2"):
    model = LogisticRegression(penalty=penalty, C=0.02, solver="liblinear").fit(wide, label)
    print(f"   {penalty.upper()}: {(abs(model.coef_) > 1e-9).sum()}")


# --- 5. Too many trees ---------------------------------------------------------------------------
#
# Boosting adds one tree after the other, and each one repairs the mistakes of the others.
# With few data, deep trees and a high learning rate, it soon learns every row by heart.
#   Look for: training PR-AUC 1.00 (perfect), test PR-AUC far below.

SMALL = 4000
boosting = GradientBoostingClassifier(
    n_estimators=600, learning_rate=0.2, max_depth=5, random_state=0
)
boosting.fit(x_train[:SMALL], y_train[:SMALL])

print(f"\n5. Boosted trees with only {SMALL:,} rows")
print(f"{'trees':>8}{'PR-AUC training':>18}{'PR-AUC test':>14}{'loss test':>12}")
stages = zip(
    boosting.staged_predict_proba(x_train[:SMALL]),
    boosting.staged_predict_proba(x_test),
)
for trees, (on_training, on_test) in enumerate(stages, start=1):
    if trees in (5, 20, 60, 200, 600):
        print(
            f"{trees:>8}{average_precision_score(y_train[:SMALL], on_training[:, 1]):>18.2f}"
            f"{average_precision_score(y_test, on_test[:, 1]):>14.2f}"
            f"{log_loss(y_test, on_test[:, 1]):>12.3f}"
        )
