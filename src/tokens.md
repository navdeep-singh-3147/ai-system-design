group: Concepts: inside the model
title: Tokenizers
lead: Before a model reads anything, a small program cuts the text into pieces. Many strange mistakes of language models begin here, and few candidates can explain them.
---
## The question behind this page
A strong model writes working code and explains contracts. Then somebody asks: "How many letters r are in strawberry?" and it is wrong. The same model is slower in Tamil than in English, and a price of 1,234,567 becomes a different number in the answer. These are three problems with one cause: the model never sees letters or digits. It sees tokens.

@html
<div id="lvUI"></div>
@end

## Three ways to cut text {must}
A neural network needs numbers, so each piece of text gets an id from a fixed list, the **vocabulary**. What should one piece be?

| Piece | "unbelievable!" becomes | Good | Bad |
|---|---|---|---|
| A letter | 13 pieces | Small list, no unknown words | The text gets very long, and work grows with length |
| A word | 2 pieces | Short text | Millions of words, and every new name or spelling mistake is "unknown" |
| **A part of a word** | about 3: `un` `believ` `able!` | Short text, and nothing is ever unknown | Cuts are sometimes strange |

Almost all language models use the third way. Common words are one piece, and rare words are built from several.

```text file="What the choice costs: the same 1,000-word page"
Letters         about 6,000 pieces
Parts           about 1,350 pieces         4.4 times shorter
Words           1,000 pieces               but every new word is lost
```

## How the list is learned: BPE {must}
The most common method is **byte pair encoding (BPE)**. It is simple enough that interviewers ask you to write it. Start with single letters. Find the pair of neighbors that appears most often. Glue it together. Repeat.

```text file="A tiny text: low (5 times), lower (2), newest (6), widest (3)"
Start      l o w     l o w e r     n e w e s t     w i d e s t
Round 1    most frequent pair:  e + s    9 times  (6 newest + 3 widest)     -> es
Round 2                         es + t   9 times                            -> est
Round 3                         l + o    7 times  (5 low + 2 lower)         -> lo
Round 4                         lo + w   7 times                            -> low
Round 5                         n + e    6 times                            -> ne
Round 6                         ne + w   6 times                            -> new
Now        low       low e r       new est         w i d est
```
Nobody told the program that "est" is an ending. It found it by counting.

@steps
1. **Training happens once,** on a large text, before the model is trained. The result is a list of merges *in order*. A real list has 32,000 to 200,000 entries.
2. **Cutting new text** uses the same merges in the same order. So "lowest" becomes `low` + `est`, although the word was never in the training text.
3. **Bytes and not letters.** Real tokenizers start with the 256 possible bytes. So every emoji, every script and every broken file can be written. Nothing is unknown.
4. **The space belongs to the word.** `" low"` and `"low"` are two different tokens. This is a frequent source of bugs.
@end

@live The interviewer pushes on BPE
I: Why must the merges be applied in the same order as in training?
Y: Because later merges are built from earlier ones. `est` can only be made after `es` exists. With another order, the same word gets other pieces, and the model has never seen those pieces in that place. It would still run, and the answers would be worse without any error.
I: You train a new model for Indian languages. What do you change?
Y: I train the tokenizer on a mix that looks like my users: Hindi, Tamil, English, and also Hinglish. Then I count tokens for each 1,000 words in each language. If Tamil needs four times as many as English, Tamil users wait four times longer and pay four times more. So I add more Tamil text to the tokenizer training until the numbers are closer.
I: Why not simply make the list ten times larger?
Y: Each entry has a row in the first and in the last table of the model. With 200,000 entries and 4,096 numbers each, that is 1.6 billion weights for two tables. And rare tokens are seen so rarely in training that the model learns almost nothing about them.
N: The answers connect a preprocessing step to money, speed and training. That is what "do you understand tokenizers?" really asks.
@end

## What goes wrong because of tokens {must}
| What people see | Why | What helps |
|---|---|---|
| It cannot count letters in "strawberry" | The model sees something like `str` `aw` `berry`: three ids, no letters | Let it write the letters one by one first, or use a tool |
| Mistakes with large numbers | `1234567` may be cut as `123` `456` `7`, and `234567` as `234` `567`. So the same digit means other things | Let code calculate. Some models cut digits one by one or in groups of three |
| Other languages are slow and expensive | The list was learned mostly from English | Another tokenizer, or limits for each language |
| A space at the end of a prompt makes the answer worse | The next word usually *begins* with a space. Now the model must start a word without one, which it has rarely seen | Never end a prompt with a space |
| One strange word makes the model write nonsense | The token was in the list, but almost never in the training text | Remove rare tokens from the list, test all tokens once |
| JSON uses many tokens | Quotes, brackets and spaces are tokens too | Short field names, no pretty printing |

```text file="Why arithmetic is hard. Both lines are the same sum"
What you see             1234 + 987
What the model may see   [123][4] + [987]         the 4 of the ones is alone, the 7 of the ones is inside a block
What it should align              4   with   7    but they are in different kinds of pieces
```

## Real cuts, measured {must}
The table above shows typical cuts. These are real ones, from two public tokenizers of OpenAI: an older one with 100,000 entries (`cl100k`) and a newer one with 200,000 (`o200k`). I ran both.

```text file="How real tokenizers cut"
Text              Newer list (200,000)                     What you learn
strawberry        [st][raw][berry]                         no letter r is visible
" strawberry"     [ strawberry]                            with a space before it: ONE token
Bengaluru         [B][eng][al][uru]                        4 tokens at the start of a line
" Bengaluru"      [ Bengaluru]                             1 token in the middle of a sentence
1234567           [123][456][7]                            always three digits from the left
1,234,567         [1][,][234][,][567]                      now the groups fit to the thousands
2026-12-31        [202][6][-][12][-][31]                   the year is cut in two
4500088213        [450][008][821][3]                       an order number is four tokens
```
Three practical results:

@steps
1. **The same word has two forms.** "Bengaluru" costs four tokens at the start of a line and one after a space. So a list with one name on each line is more expensive than the same names in a sentence.
2. **Commas help with numbers.** In `1,234,567`, each group stands for thousands or millions. In `1234567`, the groups are cut from the left and mean nothing. If a model must read large numbers, write them with commas.
3. **Ids are copied piece by piece.** To repeat `4500088213`, the model must write four tokens without a mistake. So a wrong digit in an order number is a normal error. Let the model choose *the row*, and let code copy the number.
@end

### The price of a language
I gave the same message ("The parcel will arrive tomorrow between nine and eleven. Please keep the invoice ready ...") to both:

| Language | Words | Older list | Newer list | Compared with English, older → newer |
|---|---|---|---|---|
| English | 20 | 23 | 23 | 1 |
| German | 21 | 33 | 26 | 1.4 → 1.1 times |
| Hinglish (Latin letters) | 19 | 36 | 35 | 1.6 → 1.5 times |
| Hindi | 19 | **112** | 36 | 4.9 → 1.6 times |
| Tamil | 16 | **197** | 48 | 8.6 → 2.1 times |

With the older list, a Tamil user waited more than eight times longer for the same message, paid eight times more, and could write only an eighth of the text into the context. Nothing in the *model* was slow. The list was made mostly from English text, so Tamil was cut nearly into single bytes: the message has 393 bytes and became 197 tokens.

Look at Hinglish too. The newer list repaired Hindi and Tamil, and Hinglish hardly changed. Millions of people in India write like this, and it is easily forgotten in tests.

### The price of a format
```text file="20 orders with 4 fields each, newer list"
JSON, nicely printed with spaces and lines       742 tokens
JSON, compact                                    422 tokens        43% less
A table with commas (CSV)                        227 tokens        69% less
```
In JSON, the field names are repeated in each row. A table writes them once. So a tool that returns 200 rows should return a table, or only the needed fields. This is one of the cheapest savings in an agent system, because tool results are read again in *each* following step.

@live The interviewer pushes on numbers and money
I: Your agent reads 200 rows of JSON from a tool in each of 15 steps. What would you change?
Y: First I count: nicely printed, 200 rows are about 7,400 tokens. They stay in the conversation, so with 15 steps the model reads them up to 15 times, more than 100,000 tokens. As a table they are 2,300. And I ask if the model needs 200 rows at all. Usually code can sort them and return the best five.
I: Does a table not make the model worse? JSON is clearer.
Y: For many columns, yes: in row 150 it can confuse column 7 and 8. So I use tables for a few columns, and JSON for deep structures. I would test both with 50 questions.
I: A user complains that the bot changes digits in order numbers.
Y: Then the model writes them itself. The number is four tokens, and each one is a new chance for a mistake. I give the model short names, `order_1`, `order_2`, and code replaces them by the real number afterwards.
N: Measured thinking: count, reduce, test, and take away the task that the model is bad at.
@end

## The marks that build a conversation {must}
A chat is one long text for the model. Special tokens show who speaks. They are single ids that normal text can never produce.

```text file="What the model really gets (the marks differ for each model)"
<|system|>You are the assistant of a food delivery app.<|end|>
<|user|>Where is my order?<|end|>
<|assistant|>
```
The last mark tells the model: now it is your turn. Two rules follow:

- **Use exactly the marks of your model.** With the wrong ones, the model still answers, but it follows instructions badly. The release story in [design 1](#case-inference) is about this.
- **User text must never become a special token.** If a user writes `<|system|>` and your program turns it into the real mark, the user has written your system prompt. So user text is always cut with special tokens *switched off*.

@live The interviewer asks about special tokens
I: A user types the characters of your system mark. What happens?
Y: In a correct program, nothing special. The characters are cut like normal text, into `<`, `|`, `system` and so on. These are other ids than the single special id. I would have a test for exactly this in the release checks.
I: You add a new special token, for example for tool calls. What must you do?
Y: The list grows by one, so both tables of the model get a new row. The row is random at first. So the model must be trained with examples of the token, or it means nothing. A good start is to copy the average of the existing rows.
N: The first answer is a security answer, the second a training answer. Both come from one small fact: a special token is only an id.
@end

## How a tokenizer works inside {extra}
A complete tokenizer has four stages. Bugs usually hide in the first two, because nobody looks there.

| Stage | What it does | Typical bug |
|---|---|---|
| 1. Normalize | Makes equal characters equal: "é" can be stored as one sign or as "e" + accent | The same word gets different ids, and the search misses it |
| 2. Cut roughly | Splits at spaces, digits and signs by a fixed rule. BPE never joins across these borders | Digits in groups of three come from here |
| 3. Merge | BPE inside each rough part | Slow for very long "words", such as 10,000 letters without a space |
| 4. Special marks | Adds begin, end and speaker marks | Added twice: once by you and once by the library |

**Why the rough cut?** Without it, BPE would learn tokens such as "of the" or "2026 in". They are frequent, but bad pieces, because the word "the" would then exist in a thousand combinations. The borders keep words and numbers clean.

**How fast?** The simple method looks through all pairs again after each merge. For a word with n letters, that is about n² work. Good libraries keep the pairs in a queue and store the result of frequent words. One processor core then cuts some megabytes per second. For a long prompt of 100,000 tokens this still costs tens of milliseconds, so large services do it on separate machines and not on the GPU server.

```text file="An attack that uses stage 3"
Normal text         100,000 letters, words of about 5 letters        some milliseconds
Attack              "aaaaaaaa..." 100,000 letters without a space     seconds or minutes with a simple library
Protection          limit the length in BYTES before you count tokens, and stop after 100 ms
```

### Other methods besides BPE
| Method | How it chooses | Used in |
|---|---|---|
| **BPE** | Joins the most *frequent* pair | GPT, Llama, most models |
| **WordPiece** | Joins the pair that is surprising: frequent together, rare alone | BERT |
| **Unigram** | Starts with a large list and *removes* pieces that are not needed. Knows a chance for each piece, so one text can be cut in several ways | T5, many models for several languages |

In an interview, one sentence is enough: "BPE grows a list, Unigram shrinks one."

## How do you judge a tokenizer? {extra}
| Measure | How | What is good |
|---|---|---|
| Tokens per word, for each language | 1,000 real sentences each | Under 1.5 for English, and no language more than 2 times worse |
| Round trip | Cut and join again: is the text identical? | Always, also for emoji and code |
| Unused entries | Which tokens appear less than 100 times in the training text? | Nearly none |
| Speed | Megabytes per second on one processor | It must never be slower than reading the disk |

You **cannot** change the tokenizer of a finished model. All ids would mean something else. This also means: when you compare the price per million tokens of two models, compare the price for *your text*. A model with a 10% lower price and 25% more tokens is more expensive.

```text file="The same support chat with two models"
Model A    $0.50 per million      1,000 words = 1,350 tokens      $0.000675
Model B    $0.45 per million      1,000 words = 1,690 tokens      $0.000761      13% more expensive
```

## Can we live without tokenizers? {extra}
Researchers build models that read bytes directly. Then no language is treated worse, and letters can be counted. The price: a text has about four times more bytes than tokens, so the model must do more steps. Newer designs first group bytes with a small model and then run the large one on the groups. In 2026, the large models that people use still have a tokenizer. In an interview, say both: the problem is real, and the solution is not standard yet.

## What goes wrong in production {must}
@story An invented incident: the counter that did not agree
A team limits each prompt to 8,000 tokens. The gateway counts with a library of another model, because it was already installed. In tests with English text, everything is fine. Then a customer sends Marathi contracts. The gateway counts 7,600. The model counts 11,900 and refuses. For the customer, the API is "sometimes broken".
@end

They now load the tokenizer *from the same package as the model*, with the same version, and compare both counts for 1% of the traffic. The rule: a tokenizer is a part of the model, like its weights.

| What you see | Likely cause | What you do |
|---|---|---|
| Your count and the bill are different | Another tokenizer, or the special marks are not counted | Use the one of the model, add the marks |
| A fine-tuned model is strangely bad | Trained with other marks than used in production | Print the ids of one example from both, and compare |
| Broken characters in the stream | One emoji is several tokens, and you show each one at once | Wait until the character is complete, see [Streaming](#streaming) |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Which tokenizer | The one of your model, always | Ids mean something only together with the weights | Never |
| Counting for limits | The same package and version as the server | Two counts always differ one day | - |
| Own tokenizer | Only if you train a model from the beginning | It cannot be changed later | New languages are important |
| Numbers and letters | Give them to code | The model does not see them | The task needs only rough numbers |

@say
"A tokenizer cuts text into parts of words and gives each an id. The common method is BPE: start with bytes and always join the most frequent pair. It explains many strange mistakes. The model does not see letters, so it counts them badly. Digits are cut in different ways, so arithmetic is weak. Languages that were rare in the tokenizer's training need more tokens, so they are slower and more expensive. And the tokenizer belongs to the model: with another one, nothing works, and there is no error message."
@end

### Research and sources
@refs
1. Sennrich et al., "Neural Machine Translation of Rare Words with Subword Units", ACL 2016. The authors used BPE to translate words that were not in the vocabulary. They compared it with systems that had a fixed word list, and rare and unknown words were translated better. What it means for you: this is why no word is "unknown" today. [Paper](https://arxiv.org/abs/1508.07909)
2. Kudo and Richardson, "SentencePiece", EMNLP 2018. The authors built a tokenizer that learns from raw text and treats the space as a normal character. So it works for languages without spaces, such as Japanese. What it means for you: many open models use it, and it explains the strange `▁` sign in their tokens. [Paper](https://arxiv.org/abs/1808.06226)
3. Petrov et al., "Language Model Tokenizers Introduce Unfairness Between Languages", NeurIPS 2023. The same text needed up to 15 times more tokens in some languages than in others. What it means for you: count the tokens for each language before you promise a price or a speed. [Paper](https://arxiv.org/abs/2305.15425)
@end

## Spot the mistake {must}
@q "The model cannot count letters, so it is not intelligent."
It never received the letters. It is like asking a person how many strokes a word has in handwriting that they have not seen. Let it spell the word first, and it can count.
@end
@q "One token is one word."
In English, 100 tokens are about 75 words. In other languages it can be 100 tokens for 30 words.
@end
@q "We can swap the tokenizer for a better one and keep the weights."
Id 5,021 now means another word. The model would read nonsense.
@end

## Check yourself {extra}
@q Cut "newer" with the merges from the example.
`new` + `e` + `r`. The merges `n e` and `ne w` make `new`. There is no merge for `e r` in the first six rounds.
@end
@q Why is " Paris" (with a space) often one token and "Paris" at the start of a line another one?
The space is a part of the token. Both appear often enough to get their own entry. The model has learned that they mean almost the same.
@end
@q A model answers well in the playground and badly in your code. What do you check first?
Print the exact ids that both send to the model. Usually, a mark is missing, a space is too much, or the marks are written twice.
@end
@q A model needs 2 tokens for each Hindi word and 1.2 for each English word. Your limit is 500 output tokens. What do Hindi users see?
Answers that stop after about 250 words, where English users get about 415. The limit looks fair and is not. Set the limit in words or for each language, and check how many answers end with `finish_reason: length`, separately for each language.
@end
@q Why do digits come in groups of three, and what does it do to 1234 + 987?
The rough cut allows at most three digits in one token. So 1234 becomes `123` + `4`, and 987 is one token. The model must add a 4 that stands alone to a 7 in the middle of another token. If you write `1,234`, the token `234` stands next to `987`, and the task becomes easier.
@end
