group: Concepts: images
title: Vision-language models
lead: How a model that only knows tokens can look at a picture, why it misreads small numbers, and what CLIP, ViT and "patches" mean.
---
<!--use-->

**No case requires this page.** It helps with deeper questions in cases [13](#case-multimodal), [16](#case-documents).

<!--/use-->

## The question behind this page
You send a photo of a bill, and the model answers: "The total is 1,284 rupees." How did pixels become language? And why does the same model say that there are five people in a photo with seven? The answer explains most limits of these systems.

How to *build a product* with images is in [case 13](#case-multimodal). Here is how the model works.

@html
<div id="lvUI"></div>
@end

## From pixels to tokens {must}
@flow A picture becomes a row of tokens. Click a box.
col: a|Picture|448 x 448|bx|600,000 numbers: red, green and blue for each pixel.
col: b|Cut|into patches|b|Small squares, for example 14 x 14 pixels. Here 32 x 32 = 1,024 squares.
col: c|Vision model|ViT|a|A transformer in which each square looks at all others. After it, each square knows what is around it.
col: d|Join|4 squares to 1|t|To save tokens, neighbors are joined. 256 are left.
col: e|Translate|small network|r|Changes the vectors into the size and "language" of the text model. Also called projector.
col: f|Language model|text + picture|b|Sees 256 picture tokens and then your question, all in one row.
edge: a>b, b>c, c>d, d>e, e>f
@end

The language model does not know that the first 256 tokens come from a picture. For it, they are vectors like all others. Only training taught it what they mean.

**ViT** (vision transformer) is the transformer from [this page](#transformer) with squares as words. There is no mask, because a picture has no "future": each square may look at all others.

```text file="What a square of 14 x 14 pixels can hold"
Photo of a dog at 448 x 448         one square = a part of the ear. Fine
A bill in A4, made small to 448     one square = about 6 mm of paper = three letters, blurred. Not readable
```
This explains the most frequent failure: **the picture was made too small before the model saw it.** The model cannot read what is not there. But it does not say so. It writes a number that looks like a total.

@live The interviewer asks about counting
I: Why do these models count badly?
Y: There are three reasons. The picture is cut into squares without any idea of things: one person can be in six squares, and one square can hold parts of two. Then nobody marked in the training text how many there are: captions say "a group of friends" and not "seven friends". And the answer comes in one step, while a person points at each one.
I: So what helps?
Y: Let it do the same as a person: "List each person with the position and one detail, then count the list." For a business, I would use a detector: a small model that draws a box around each thing. Counting boxes is code.
I: And reading a chart?
Y: The title and the trend are usually right. Exact values between two lines are guessed. If the numbers matter, I ask for the data behind the chart.
N: Cause, cheap repair, robust repair. And the candidate said where the model should *not* be used.
@end

## How the picture part learned to see: CLIP {must}
Take 400 million pictures with their captions from the internet. Train two models at the same time, one for pictures and one for text:

```text file="A batch of 4 pairs. Which caption belongs to which picture?"
                  "a red bus"    "two cats"    "a birthday cake"    "Marine Drive at night"
picture 1            HIGH            low             low                    low
picture 2            low             HIGH            low                    low
picture 3            low             low             HIGH                   low
picture 4            low             low             low                    HIGH
```
This is the same **contrastive learning** as for [text search](#embedding-training): pull the right pair together, push the others apart. After it, pictures and texts live in *one* space. So you can do things that nobody trained:

| Use | How |
|---|---|
| **Search pictures by text** | Vector of "red shoes with white soles", then the nearest pictures |
| **Classify without training** | Compare the picture with "a photo of a damaged parcel" and "a photo of a good parcel" |
| **Eyes for a language model** | Take the picture half and connect it |
| **Steer the drawing of pictures** | See [Image generation](#diffusion) |

**What CLIP does not see well:** relations and order. "A cup on a book" and "a book on a cup" are nearly the same for it, because a caption can usually be matched by the *things* alone. Also counting and small text. A language model that uses these eyes inherits their weakness.

## How the two parts are joined {must}
@steps
1. Take a finished vision model and a finished language model.
2. **Train only the translator** between them, with some hundred thousand pictures and captions. The two large models are frozen. This takes hours.
3. **Train with questions:** "What is broken here?", "Read the total." Now the language model is trained too, sometimes also the eyes.
4. **Preferences and reinforcement learning,** as for text.
@end

This is the idea of LLaVA, and it made it possible for small teams to build such models. Large labs today often train with pictures and text *together from the beginning* ("native"). Then the model can also learn from documents in which text and pictures are mixed.

| | Eyes added later | Trained together |
|---|---|---|
| Cost | Low: days | Very high |
| Quality for text and charts | Limited by the eyes | Better |
| You can do it yourself | Yes | No |

## Size and cost of a picture {must}
Old models had one fixed size. Today most cut a large picture into several parts or accept any size. The rule for the number of tokens is simple:

> tokens = (width / 28) × (height / 28), for a model with 28-pixel squares after joining

```text file="What you pay for"
Small photo, 448 x 448                256 tokens
Full HD screenshot, 1,920 x 1,080     about 2,650
A4 page, sharp, 1,240 x 1,754         about 2,770
Phone photo, 4,000 x 3,000            about 15,300       make it smaller, except for tiny text
Video, 1 minute, 1 picture a second, 448 x 448     60 x 256 = 15,400
```
So "analyze this video of one hour" at one picture per second is 920,000 tokens. The real question for videos is therefore: *which* pictures do you take?

@live The interviewer pushes on a design
I: Check photos of 200,000 parcels a day for damage. Large vision-language model?
Y: I calculate first. 200,000 times about 1,000 tokens are 200 million tokens a day. At 50 cents per million, that is 100 dollars. So the money is possible. But the question is a yes or no with a fixed task, and a small picture classifier does this in some milliseconds, on one GPU, and gives a real probability.
I: We have no labeled pictures.
Y: Then I use the large model as a teacher: it judges 20,000 pictures and describes the damage, people check 1,000 of them. With this I train the small one. The large one stays for the unclear 5%, because it can say *what* is broken.
I: What is your largest worry?
Y: Damage is rare, perhaps 1%. So I need a test set with enough damaged parcels, and I look at how many I miss and not at accuracy. A model that always says "good" has 99%.
N: The large model as a teacher and for the difficult cases, the small one for the mass. This pattern fits many questions.
@end

## Pictures and invented things {extra}
Vision-language models invent *things that are usually there*. In a photo of a kitchen without a sink, many say "there is a sink". The language part knows kitchens better than the eyes see this one.

```text file="A simple test for it"
"Is there a sink in the picture?"        Yes  (wrong)
"Is there an elephant in the picture?"   No   (easy)
Ask for things that are LIKELY but not there. This is what the test POPE does.
```

## What goes wrong in production {must}
@story An invented incident: the receipts of 2025
A company reads receipts. In the test: 97% right. In production, the *date* is wrong in 11%. The app of the phone made each photo smaller to 800 pixels "to save data". Totals are printed large and survived. The date is small, so the model guessed, and it liked the present year.
@end

The model was fine. The picture was damaged on its way. Now the app sends the lower part of the receipt in full size, and the model must give the place of the date in the picture. If the letters there are less than 10 pixels high, the answer is "not readable".

| What you see | Likely cause | What you do |
|---|---|---|
| Small text is wrong | Picture made smaller | Measure the height of letters, send parts in full size |
| It describes things that are not there | It follows its expectation | Ask "what do you see at this place?", test with likely missing things |
| Left and right are mixed up | Relations are weak | Use a detector with positions, calculate by code |
| Text in the picture gives orders | Hidden instruction | Treat it like a web page, see [Safety](#agent-safety) |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Fixed yes-or-no question, millions of pictures | A small classifier, taught by a large model | Cheap, real probability | The question changes often |
| Open questions, documents | Vision-language model | Reads and explains | Exact numbers: also use the text of the file |
| Size of the picture | By the smallest thing that matters | Tokens cost, but lost text is lost | - |
| Counting, positions | A detector plus code | Models are weak there | - |

@say
"A picture is cut into squares, a vision transformer gives each a vector, and a small translator brings them into the space of the language model. For the language model, they are only tokens. The vision part often comes from CLIP, which learned to match 400 million pictures and captions. That explains the limits: small text disappears if the picture is made small, and counting and positions are weak. The number of tokens grows with the area. For fixed questions with many pictures, I use the large model as a teacher for a small one."
@end

### Research and sources
@refs
1. Dosovitskiy et al., "An Image is Worth 16x16 Words" (ViT), ICLR 2021. A transformer on squares of a picture was as good as the best older networks, if it was trained with very many pictures. With few, it was worse. [Paper](https://arxiv.org/abs/2010.11929)
2. Radford et al., "Learning Transferable Visual Models From Natural Language Supervision" (CLIP), 2021. Trained with 400 million pairs, it classified pictures from a well-known test without any training for it, as well as an older network that had learned from its 1.3 million labeled pictures. [Paper](https://arxiv.org/abs/2103.00020)
3. Liu et al., "Visual Instruction Tuning" (LLaVA), NeurIPS 2023. The authors connected CLIP's eyes with a language model and trained it with questions that another language model had written. [Paper](https://arxiv.org/abs/2304.08485)
4. Li et al., "Evaluating Object Hallucination in Large Vision-Language Models" (POPE), EMNLP 2023. Models often said yes to things that were not in the picture, most of all to things that usually appear together with what was there. [Paper](https://arxiv.org/abs/2305.10355)
@end

## Spot the mistake {must}
@q "The model has an OCR program inside, so it reads all text."
No. It learned to read from pictures, like everything else. If the letters are too small, it guesses.
@end
@q "We send the picture in the largest size, then it is most exact."
Many services make it smaller without telling you. Look up the limit, and cut the picture yourself.
@end
@q "CLIP understands the sentence 'the dog bites the man'."
It understands dog, man and bite. Who bites whom is mostly lost.
@end

## Check yourself {extra}
@q How many tokens has a screenshot with 1,120 x 560 pixels, at 28 pixels for each token?
40 x 20 = 800.
@end
@q You want to find a photo with "my son with the blue bicycle". Which part of this page do you use?
CLIP-like vectors for "child with a blue bicycle". "My son" is not in the picture. For that, you need names that the user has given to faces, which is a question of privacy too.
@end
