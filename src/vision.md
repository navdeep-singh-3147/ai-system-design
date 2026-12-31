group: Concepts: images
title: Vision-language models
lead: How a model that only knows tokens can look at a picture, why it misreads small numbers, and what CLIP, ViT and "patches" mean.
---
## The question behind this page
You send a photo of a bill, and the model answers: "The total is 1,284 rupees." How did pixels become language? And why does the same model say that there are five people in a photo with seven? The answer explains most limits of these systems.

How to *build a product* with images is in [design 13](#case-multimodal). Here is how the model works.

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

### One question about one picture, step by step
```text file="'What is the total on this bill?' Photo of 1,240 x 1,754 pixels"
1  Prepare      1,240 x 1,754 -> 1,232 x 1,736, so that it fits to squares of 28            a tiny change
2  Cut          88 x 124 squares of 14 pixels                                               10,912 squares
3  Eyes (ViT)   each square looks at the others. Square 9,800 now says: "digit 4, in a row with 'Total'"
4  Join         4 squares become 1                                                          2,728 tokens
5  Translate    1,152 numbers -> 4,096 numbers for each token
6  Row          [2,728 picture tokens] + "What is the total on this bill?"
7  Write        "The total" looks at the tokens near "Total" ... "1,284"
```
Now compare with the same bill made small to 448 × 630: 16 × 22.5 → about 350 tokens. It costs an eighth. A digit that was 24 pixels high is now 9 pixels: smaller than one square. Step 3 sees a grey spot. Step 7 still writes a number, because "The total is" wants a number.

**A rule for practice:** letters should be at least 12 to 16 pixels high *when the model sees them*. Measure this in your own pictures. It is one line of code, and it explains most reading errors.

### How does the model know where a square is?
The squares stand in one long row, so "above" and "below" are lost. Therefore each square gets its position in two directions: row and column. Newer models use the rotation from [Positions](#positions), with one part of the clocks for the row and one for the column, and for videos a third part for the time. Without this, a table would be a bag of numbers.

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

### Classify a picture without training, with numbers
CLIP can sort pictures into classes that it was never trained for. The classes are written as sentences:

```text file="Photo of a parcel with a torn corner. Similarity to four sentences"
"a photo of a parcel in good condition"            0.241
"a photo of a damaged parcel"                      0.268
"a photo of a torn cardboard box"                  0.287         <- a better sentence, better similarity
"a photo of a dog"                                 0.112

Divided by 0.01 and softmax over the first two:    good 6%, damaged 94%
```
Three practical points. The differences are tiny (0.241 and 0.268), so only the *comparison* counts and never a fixed limit. The sentence matters: "a photo of a ..." is better than one word, because the training texts were captions. And several sentences for the same class, with an average of their vectors, bring some points more for free.

This is a good start on day one, without any label. With 200 labeled pictures, a small classifier on the same CLIP numbers is usually clearly better. It trains in seconds.

### Which pictures of a video?
One hour at one picture per second is almost a million tokens. Most of it is the same scene. A practical way:

@steps
1. **Find cuts.** Compare neighboring pictures with CLIP vectors. A large jump means a new scene. An hour has perhaps 400 scenes.
2. **One picture for each scene,** more if something moves a lot.
3. **Use the sound.** Speech to text costs little and answers half of the questions.
4. **Search first.** For "When does she show the invoice?", find the 10 best scenes by text and vectors, and look only at these in full size.
@end

```text file="One hour of video, one question"
Everything, 1 picture per second     3,600 x 256 = 920,000 tokens
Scenes only                            400 x 256 = 102,000
Search, then 10 scenes in full size     10 x 2,650 = 26,500
```
The weak point: a thing that is visible for only one second between two cuts. If such moments matter (safety cameras), use a small detector on *every* picture and the large model only for the hits.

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

## Build it as a product: reading 50,000 bills a day {must}
The model is one box of eight. The others decide if you can trust the result:

@steps
1. **Check the photo.** Sharp? Complete? A small program measures blur and finds the four corners. Bad photo: ask for a new one *now*, while the customer still has the bill.
2. **Turn and cut.** Straighten the bill, remove the table behind it.
3. **Choose the size** by the height of the letters and not by a fixed number.
4. **Read.** The model returns fields with the *place* of each one: `{"total": 1284, "box": [410, 1502, 520, 1530]}`.
5. **Check by calculation.** Do the lines add up to the total? Is the tax 5, 12, 18 or 28%? Is the date in the past?
6. **Read again** if a check fails: only the cut-out part, in full size.
7. **Two readers for money.** A classic OCR program and the model. If both say 1,284, it is right in nearly all cases.
8. **A person** gets what is left, with the picture part already on the screen.
@end

```text file="What each step brings (example, 1,000 bills, total amount)"
Only the model                               94.1% right        59 wrong, and nobody knows which
+ better photos and size                     96.8%
+ calculation check, read again              98.4%
+ second reader, disagreement to a person    99.7%               3 wrong, 41 bills seen by a person
```
The last line is not only better. The important change is that the system **knows where it is unsure**. 94% without this knowledge means that a person must check all 1,000.

@live The interviewer pushes on trust
I: Why do you need the place of each field?
Y: For three reasons. A person can check in one second, because the screen shows the part. I can cut it out and read it again in full size. And it finds invented values: if the model says "date: 12 March" and the box shows an empty area, it made it up.
I: Models are not exact with boxes.
Y: Right, they are often some pixels off. So I make the box larger before I cut. And in the test I measure how often the right text is inside.
I: The bill is in Tamil, written by hand.
Y: Then I expect much worse results and measure this group alone. If it is 70%, these bills go to people from the start, and the model only prepares the form. I would not hide this in an average of 97%.
N: The place as a tool for people, for a second look and against invention. And honesty about a weak group.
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
@q A photo has 3,000 x 4,000 pixels, and the service makes the longer side 1,568 pixels. The letters were 30 pixels high. Can the model read them?
The factor is 1,568 / 4,000 = 0.39. The letters are now 12 pixels high: just at the border. Cut the photo into parts before you send it, then each part keeps its full size.
@end
@q In a test, your model finds 98 of 100 damaged parcels, and it also calls 300 of 9,900 good ones damaged. Is it good?
It finds 98%. But of 398 alarms, only 98 are right: 25%. If a person looks at each alarm for ten seconds, that is about an hour a day, and it can be fine. If the parcel is stopped automatically, it is not.
@end
