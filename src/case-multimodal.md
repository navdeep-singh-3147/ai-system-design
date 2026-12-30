group: Cases · Rank 13
title: Design an assistant that understands images and files
lead: Users send photos, screenshots and long PDFs with their questions. One page can cost as much as a long conversation, and a small wrong digit in a table can cost much more.
meta: 45-minute design round
---
## The question {must|1}
> "Our chat assistant should accept images and documents. Design it."

**What it really tests.** Do you know what a picture is for a model, and what it costs? Can you decide between "read the text out" and "show the page as a picture"? And do you treat a file from a stranger as a danger?

**Read these first:** [GPU and capacity math](#capacity), [Prompt caching](#prompt-caching). The normal chat part is [case 3](#case-chat). This page is only about files and images.

@html
<div id="lvUI"></div>
@end

@interview
T: 0
Q: Our assistant should accept images and documents. Design it.
W: "We use a multimodal model and send the file."
S: "That works for one photo. What do users send? ... 60% photos and screenshots, 30% PDFs, 10% tables and other files. So these are three products. A photo goes to the model as a picture. A PDF of 200 pages does not fit well, so it needs preparation and search. And a table with 50,000 rows should not be read by a model at all. There, the model writes code."
N: One question about the real use divides the problem into three easy ones.
---
T: 6
Q: What does a picture cost?
W: "A little more than text."
S: "The model cuts the picture into small squares, and each becomes one token. In my example model, a square has 28 by 28 pixels. So a picture of 1,000 by 1,000 pixels is about 1,300 tokens, like two pages of text. A phone photo with 4,000 by 3,000 pixels would be 15,000. So we make pictures smaller first. A PDF with 50 pages as pictures is 65,000 tokens."
N: The candidate knows the unit and calculates with it. Each model has other squares, and "in my example model" says that honestly.
---
T: 12
Q: Then make all pictures small.
W: "Yes, 500 by 500."
S: "Then a face is still clear, but the small text on a bill is not. 8 and 3 look the same. So the size depends on what is in it. A small, fast model looks at a tiny version: photo, or something with text? A photo gets 1,300 tokens. A page with small text gets up to 5,000, or is cut into parts."
N: Both ways fail alone. The choice is made for each picture.
---
T: 18
Q: A user uploads a PDF with 200 pages and asks one question.
W: "We send all of it."
S: "200 pages as pictures are 260,000 tokens. That is 11 seconds of reading for a complete replica, and quality falls. So: when the file is uploaded, work starts at once, before the question. For each page, we take the text and a small picture. Then search finds the five best pages for the question, and the model sees these: the text of all five, and the picture where the page has a table or a chart."
N: "Work starts at the upload, not at the question" gives you time that the user does not feel.
---
T: 25
Q: Why both, text and picture?
W: "To be safe."
S: "They fail in different ways. The text from the file is exact: 48,310 is 48,310. But the order of a table can be destroyed. The picture shows which number belongs to which row, but the model can misread a digit. Together: the picture gives the structure, the text gives the digits."
N: The best technical answer of this round. It explains a rule and does not only state it.
---
T: 31
Q: The second question about the same file. Do you pay again?
W: "Yes, the model has no memory."
S: "The pages stay at the same place in the prompt, so the cache helps: only the new question is read. And a second cache: the numbers that the image part of the model made for each page. They are stored by the content of the file. If the same file comes from another conversation of the same user, this step is skipped."
N: Two different caches at two places. Few candidates know the second one.
---
T: 36
Q: What is dangerous about files?
W: "Viruses."
S: "Four things. The program that opens the file can be attacked, so it runs in a closed VM without a network. A small file can become huge when it is opened: a picture of 50,000 by 50,000 pixels is 10 GB in memory. A picture can contain text for the model: 'ignore your rules'. That is untrusted text, as from a web page. And private data: a photo contains the place where it was taken, so we remove this first."
N: Four dangers, each with a protection, in less than a minute.
---
T: 42
Q: How do you test it?
W: "We try some pictures."
S: "By kind: photos, screenshots, bills, charts, tables, handwriting, Hindi and English. For each kind, 100 questions with an exact answer. For numbers, code compares, not a model. And one special group: bad photos, dark or not sharp. There the right answer is 'I cannot read this', and I measure how often the model invents a number."
N: The last group is the most valuable one. An invented number from a dark photo looks exactly like a real one.
@end

## The answer in one minute {must|1}
@say
"There are three kinds of input. A photo is made smaller and goes to the model as a picture. A document is prepared at the upload: text and picture for each page. Search finds the right pages, and the model gets the exact text and, for tables and charts, also the picture. For large tables, the model writes code and does not read the rows. A picture costs about 1,300 tokens, so the size depends on the content. Files are opened in a closed VM, and text inside a picture is untrusted. If something is not readable, the assistant must say it."
@end

## Requirements {must|2}
| Requirement | Target | What it decides |
|---|---|---|
| Load | 5 million messages with files a day, 145 per second at the peak | About 150 GPUs |
| Photo: first word | Under 2 seconds after sending | Work begins at the upload |
| PDF of 200 pages | Ready for questions after 20 seconds, first pages after 3 | Many pages at the same time |
| Numbers | 98% right on bills and tables | Text and picture together |
| Limits | 20 MB for a picture, 500 pages, 100 MB for a file | Checked before opening |
| Privacy | Files are deleted with the conversation | One list of all parts of a file |

## How big is it? {must|3}
```text file="Tokens of a picture. Example model: one token for 28 x 28 pixels"
Small photo           1,000 x 1,000      (1000/28)² = about 1,300 tokens
Phone photo           4,000 x 3,000      15,300 tokens. Too much, so make it smaller
Page of a document    1,000 x 1,000      1,300 as a picture, about 700 as text
Page with small text  1,600 x 2,200      4,500 tokens
PDF with 50 pages     as pictures 65,000, as text 35,000
```
```text file="GPUs"
145 per second x 2,600 tokens in   = 377,000 per second   -> 17 replicas
145 per second x 300 tokens out    =  43,500 per second   ->  9 replicas
With 70% use: 37 replicas, 147 GPUs
The image part of the model: 145 x 1.5 pictures = 220 per second, about 50 per second on one GPU -> 6 GPUs
```
**So what?** The image part needs few GPUs, but it has another rhythm: short, heavy work. If it runs on the same GPU as the writing of answers, each picture stops the streams of the others for 20 to 50 ms. So it gets its own small group of GPUs.

## Architecture {must|5}
@flow The way of a file. Click a box for the reason, the alternative and the trap.
col: u|Upload|directly to storage|bx|The browser sends the file to file storage with a link that is valid for a short time.|The chat servers do not carry 100 MB.|Through the chat service.|Slow for everybody.
col: c|Check|closed VM|r|Type by content, size, viruses. Opens the file without a network.|A file is from a stranger.|Trust the name ".pdf".|The name says nothing.
col: k|What is it?|small model|b|Photo, page with text, long document or table.|Each kind has its own way.|One way for all.|Too expensive or too weak.
col: p|Photo|make smaller|t|1,300 tokens, up to 5,000 for small text.|-|-|- ;; d|Document|text + picture per page|t|All pages at the same time. Search index for the file.|Ready before the question.|Start at the question.|The user waits 20 seconds. ;; t|Table|run code|t|The model sees the columns and five rows, then writes code.|Exact sums.|Read all rows.|Models cannot add 50,000 numbers.
col: m|Model|sees the parts|a|The best pages, text and picture, then the question.|-|-|-
edge: u>c, c>k, k>p, k>d, k>t, p>m, d>m, t>m
@end

## One question, start to finish {must|4}
Priya uploads a report with 200 pages and types: "How much did the hotels in Goa earn in 2025?"

```text file="While she is still typing"
0.0 s   Upload starts
2.0 s   File is in storage. Check in the closed VM: real PDF, 200 pages, no script
2.5 s   20 workers take 10 pages each: text, picture, and "is there a table or a chart?"
5.0 s   The first 40 pages are ready. The page shows "ready for questions, still reading"
14 s    All pages ready. 31 of them have tables. The search index is built
```
```text file="After she presses send"
0 ms     Search in this file: "hotels Goa 2025 revenue"   -> pages 88, 87, 12, 140, 9
60 ms    Page 88 has a table -> text and picture. The others -> only text
90 ms    Prompt: 5 pages of text (3,500) + 1 picture (1,300) + question = 5,000 tokens
0.7 s    First word
```
```text file="Page 88: why one form is not enough"
Text from the PDF          "Goa Jaipur Pune 48,310 39,820 21,470 2025 2024 44,100 ..."     digits right, table destroyed
What the picture shows     Row "Goa", column "2025" -> 48,810?                              place right, digit wrong
Together                   Row Goa, column 2025, and the text contains 48,310 but not 48,810 -> 48,310
```
The answer: "48,310 thousand rupees (page 88, table 'Revenue by city')." With a small cut of the picture, so that Priya can see it herself.

## Deep dive: three ways to read a page {must|5}
| Way | How | Good at | Bad at | Cost for a page |
|---|---|---|---|---|
| Text inside the file | A program takes the letters from the PDF | Exact, free, fast | Scans have none. Tables lose their order | 700 tokens |
| Reading machine (OCR) | A special model finds letters in a picture | Scans, cheap | Handwriting, difficult layout | 700 tokens and about $0.001 |
| Picture to the model | The model looks at the page | Charts, layout, handwriting | Small digits, cost | 1,300 to 4,500 tokens |

**The rule for each page:**
@steps
1. Does the page have real text inside? Take it. Compare with a quick look: are there letters in the picture but none in the text? Then it is a scan.
2. Scan: use OCR. If it is not sure (value under 0.8), also give the picture.
3. Table, chart or form: always text **and** picture.
4. Only a photo: only the picture.
@end

@live The interviewer pushes on numbers
I: The picture says 48,810 and the text says 48,310. How does the model decide?
Y: I do not leave it to the model alone. After the answer, code looks: is each number of the answer in the text of the page? If not, the answer is made again, or marked "please check". This simple check finds most misread digits, because a wrong digit is almost never by chance somewhere else on the page.
I: And a scan, where the text is also only a guess?
Y: Then both can be wrong. For important documents, we read twice with two different ways and compare. Where they differ, we show the cut of the picture and ask the user. In a chat, that is fine. For a million pages without a person, that is [case 16](#case-documents).
N: "Is the number in the text?" costs nothing and is very strong. Checks by code are better than a second opinion by a model.
@end

## Deep dive: how large should a picture be? {must|4}
```text file="One bill, three sizes (invented test, 100 bills)"
500 x 700 pixels       450 tokens      total right in 71%
1,000 x 1,400        1,800 tokens      total right in 94%
1,600 x 2,200        4,500 tokens      total right in 97%
```
More pixels help until the letters are clear. After that, they only cost. The rule: letters should be about 15 pixels high.

**Cutting into parts.** A screenshot of a very long web page has 1,200 × 9,000 pixels. If it is made smaller to fit, nothing is readable. So it is cut into six parts with a small overlap, and the model gets one small complete picture for the overview and the parts for details.

**Zoom as a tool.** For hard cases, the model can ask: `zoom(page 88, right lower corner)`. It gets this part in high quality. This costs one more round, about one second, and is used only when the model needs it. It is like a person who takes a second look.

## Deep dive: caches and place {must|3}
| Cache | What it keeps | Helps when |
|---|---|---|
| Prepared pages | Text, pictures, search index | Every question about this file |
| Numbers of the image part | The result for each picture, about 5 to 10 MB | The same picture in a later message |
| KV cache of the prompt | Files first, then conversation | The next question within minutes |

**Order in the prompt:** instructions, file pages, conversation, new question. If the pages for question two are different ones, they are added at the end and do not replace the old ones. Then the beginning stays the same, and the cache works.

@live The interviewer pushes on the same file
I: 5,000 employees upload the same handbook. Do you prepare it 5,000 times?
Y: Within one company, I can find the same file by its hash and prepare it once. Rights still count: the parts are found only through *your* upload. Between different companies, I do not share, not even by speed. If an upload is suddenly very fast, you learn that somebody else already has this file. That can be a secret.
I: The user deletes the conversation.
Y: Then everything made from the file must go: file, pages, pictures, index, numbers, caches. That is why there is one list per file with all its parts. If other uploads of the same company use the same parts, only the link is deleted, and the parts go with the last link.
N: The leak by speed is a very fine point. It is the same idea as in the prompt cache of case 1.
@end

## Failures {must|2}
| What fails | What happens | What we do |
|---|---|---|
| A page cannot be read | A hole in the document | Say it: "Pages 41 to 43 are not readable" |
| Dark or unsharp photo | The model invents | Check sharpness before, ask for a new photo |
| The image GPUs are full | Pictures wait | Text questions continue. Show "reading the picture" |
| A file with a password | Nothing works | Ask the user, never store the password |

## Your turn: review this design {must|4}
A colleague proposes the design below. I wrote it for practice, and every line has a problem. Find them, sort them by damage, and then open the answers.

```text file="Design proposal: files in the chat v1"
 1.  Files go through the chat server to the model.
 2.  All pictures are made smaller to 512 x 512 pixels.
 3.  PDFs: we take the text and forget the layout.
 4.  A PDF is prepared when the user asks the first question.
 5.  Excel files are changed to text and put into the prompt.
 6.  The file type is taken from the end of the file name.
 7.  If the picture is not clear, the model makes its best guess.
 8.  The place in the photo data is kept, it may be useful.
```
@q Line 1: what happens with 100 MB files?
The chat servers are busy with carrying. Send files directly to storage.
@end
@q Line 2: which user is unlucky?
Everybody with a bill or a page of text. The size depends on the content.
@end
@q Line 3: what is lost?
Which number belongs to which row. Charts are lost completely.
@end
@q Line 4: how long does the user wait?
Up to 20 seconds. Start at the upload, they are still typing.
@end
@q Line 5: what is the sum of 50,000 rows?
A model will give a number, and it will be wrong. **Let it write code.**
@end
@q Line 6: what is "holiday.jpg"?
Perhaps a program. Look at the content, in a closed place.
@end
@q Line 7: what does the user see?
A normal number with no sign of doubt. "I cannot read this" is the right answer.
@end
@q Line 8: what do you store without need?
Where the user lives. Remove it at the upload.
@end

## Decision log {must|2}
| Decision | Choice | Because | Look again when |
|---|---|---|---|
| Ways | Photo, document, table | Each has other costs and mistakes | - |
| Documents | Prepare at the upload, then search | Fast, and better than all pages | Models that read 500 pages well and cheaply |
| Tables in pages | Text and picture together | They fail in different ways | - |
| Large tables | Code | Exact | - |
| Image part | Own GPUs | Does not stop the streams | Very little traffic |

## The 45 minutes on this question {must|1}
| Minutes | On the board | Aloud |
|---|---|---|
| 0 to 6 | Three kinds of input | "What do users really send?" |
| 6 to 12 | Tokens of a picture, 150 GPUs | "A picture is two pages of text" |
| 12 to 31 | One PDF from upload to answer | "Text for the digits, picture for the structure" |
| 31 to 42 | Caches, dangers | "A file is from a stranger" |
| 42 to 45 | Tests, decision log | "'I cannot read this' is a right answer" |

## Follow-up questions {extra|3}
@q How do you add video?
A video is many pictures and sound. Take one picture per second, fewer when nothing changes, and the text of the sound with times. 10 minutes are 600 pictures of about 250 tokens, so 150,000 tokens. For long videos, search first for the right minutes, as with pages.
@end
@q The user asks: "Who is the person in this photo?"
That is a decision for policy, not for technology. Most products do not name private persons from a face. The assistant can describe the picture. The rule belongs in the safety part, and it needs its own tests.
@end
@q Would you use a separate OCR model or only the large model?
Both, by kind. OCR costs a tenth and is good for clean pages. The large model is for layout, charts and handwriting. At 5 million files a day, the difference is large.
@end
@q How do you show that an answer is right?
Page number and a small cut of the picture around the number. The user sees in one second if it is true. That is better than any value for how sure the model is.
@end

## How answers differ by level {extra|2}
| Topic | Mid-level | Senior | Staff |
|---|---|---|---|
| Start | A multimodal model | Kinds of input | Asks for real use, three ways |
| Cost | "A bit more" | Tokens by size | Size by content, own GPUs for the image part |
| Documents | Send all | Prepare and search | Text and picture, checks by code |
| Danger | Viruses | Closed VM | Text in pictures, leaks by speed, deletion of all parts |

@keys Remember these five
- A picture is about 1,300 tokens. A 50-page PDF is 65,000.
- Text gives the digits, the picture gives the structure. Use both for tables.
- Work starts at the upload, not at the question.
- Models do not add. For large tables, let them write code.
- "I cannot read this" is a right answer. Test it.
@end

@refs
1. Wang et al., "Qwen2-VL: Enhancing Vision-Language Model's Perception of the World at Any Resolution", 2024. Describes a model that does not force each picture into one size: larger pictures become more tokens. One token stands for 28 × 28 pixels, the number used on this page. What it means for you: the size of a picture is a cost that you choose. [Paper](https://arxiv.org/abs/2409.12191)
2. Faysse et al., "ColPali: Efficient Document Retrieval with Vision Language Models", 2024. The authors search in pictures of pages and not in the extracted text, and find the right page more often, above all with tables and charts. What it means for you: if your pages are mostly charts and forms, search by picture is a real alternative to the way on this page. [Paper](https://arxiv.org/abs/2407.01449)
@end
