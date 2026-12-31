group: Concepts: images
title: Image generation
lead: How a model draws a picture from noise, what "guidance" and "latent" mean, and why drawing scales so differently from writing.
---
## The question behind this page
"Explain diffusion to me" is asked for every role near images and video, and often as a general question for GenAI roles. You do not need the mathematics. You need the idea, the three tricks that made it usable, and what it means for servers.

@html
<div id="lvUI"></div>
@end

## The idea: learn to remove noise {must}
Drawing a picture in one step is very hard. Removing a little noise from a picture is easy. So make many small easy steps out of one hard one.

@steps
1. **Destroy (only in training).** Take a real picture and add noise in many steps, until only noise is left. This needs no model.
2. **Learn to repair.** Show the network a noisy picture and the step number. It must say: *which part of this is noise?* The right answer is known, because we have added the noise ourselves.
3. **Draw.** Start with pure random noise. Ask the network for the noise in it, remove a part. Repeat 20 to 50 times. A picture appears that never existed.
@end

```text file="Drawing: the large things come first"
Step  1    noise
Step 10    "something dark below, something light above"
Step 20    a beach, a person
Step 35    face, waves, shadows
Step 50    hair, sand, small light
```

**Why does noise become a picture, and not always the same one?** Each start noise is different, and each leads to another picture. The same start number (**seed**) gives the same picture again.

@live The interviewer checks if you have understood it
I: Why not train a network that draws the picture in one step?
Y: For one description, "a dog", there are millions of right pictures. A network that must give one answer learns the *average* of all of them, and that is a grey, blurred spot. In small steps, there is not much to choose in each one, so the average is harmless. The choice is made slowly, step by step.
I: The network is trained to find the noise and not the picture. Is that different?
Y: It is the same information: if I know the noise, I get the picture by subtracting. But for the training it is useful, because noise always has the same size, at each step. Newer methods let the network say the *direction* from noise to picture. The idea is the same.
N: "The average of all dogs is a blurred spot" is the sentence that shows real understanding.
@end

### Measured: why one step gives a blurred average
You can see this with the smallest "picture" of the world: one number. The real data has only two values, **−2** and **+2**, each in half of the cases (think of "dog looks left" and "dog looks right"). I trained two models to draw such numbers from noise.

```text file="Drawing one number. Right would be: near -2 or near +2 (measured)"
Direct, in one step                     always 0.00           never a real value. The average of both
In small steps:      1 step               0% near a real value
                     2 steps             60%
                     4 steps             93%
                     8 steps             97%
                    20 steps             99%,  and half of them left, half right
```
The direct model is not stupid. For its training, "0" is the *best* answer, because it has the smallest average error to −2 and +2. For pictures, this 0 is the grey spot.

And here is the way of two numbers in ten steps:

```text file="Two starting points and their way (measured)"
Start  0.30 ->  0.27  0.25  0.25  0.30  0.44  0.71  1.02  1.33  1.60   1.84
Start -0.80 -> -0.73 -0.70 -0.73 -0.84 -1.02 -1.23 -1.43 -1.63 -1.82  -2.02
```
Look at the first four steps: almost nothing happens. Then the number "decides" for a side and runs to it. In pictures it is the same: early steps decide the large things (is there a dog, where does it look?), late steps draw the hair. This has a practical use: if you want to change the *content*, change something early. For a better *finish*, only the last steps matter.

## Trick 1: draw in a small space {must}
A picture with 1,024 × 1,024 pixels has 3 million numbers. To calculate 50 steps on it is very expensive. Most of these numbers are details that the eye hardly sees.

So a second network first learns to pack a picture into a small form, and to unpack it. This small form is called **latent**. All steps happen there.

```text file="How much smaller?"
Pixels      512 x 512 x 3     = 786,432 numbers
Latent       64 x  64 x 4     =  16,384 numbers       48 times less
```
This made it possible to draw pictures on a normal graphics card. The price: what is lost in packing cannot be drawn. That is one reason why small text and small faces were bad for a long time. Newer models keep more numbers for each place.

## Trick 2: listen to the text {must}
A text model turns "a red bus in the rain" into vectors. In each step, the drawing network looks at them, with the same attention as in a [transformer](#transformer): each place in the picture asks "which word matters for me?"

## Trick 3: guidance {must}
With the text alone, the pictures follow it only loosely. **Classifier-free guidance** makes it stronger. In each step, ask the network twice:

```text file="One step, twice"
A    with the text          "remove noise so that it becomes a red bus"
B    without any text       "remove noise so that it becomes some picture"
Step = B + 5 x (A - B)      go in the direction that the text adds, but five times as far
```

| Guidance | Result |
|---|---|
| 1 | Varied, natural, often ignores your text |
| 3 to 7 | Usual |
| 15 | Follows each word, but hard colors, all pictures look similar |

It costs double, because the network runs twice in each step. This is important for your calculation of GPUs.

## Which network does the work? {extra}
| Network | Idea | Used |
|---|---|---|
| **U-Net** | Makes the picture smaller, then larger again, with connections between equal sizes | First generation |
| **DiT** (diffusion transformer) | The latent is cut into squares, and a transformer works on them | Most new models, also for video |

With DiT, the known rule came back: larger models with more calculation become better in a regular way. For video, the squares get a third direction: time.

### The complete machine for one picture
```text file="'A red bus in the rain', 1,024 x 1,024, 20 steps, guidance 5"
1  Text model        text -> 77 to 512 vectors                                   20 ms, once
2  Start noise       128 x 128 x 16 random numbers, from the seed
3  20 times:
     network with the text                                                       50 ms
     network without the text                                                    50 ms
     mix both with the guidance, take one step                                   ~0
4  Unpack            latent -> 1,024 x 1,024 pixels                              80 ms
5  Checks            is the picture allowed? add a hidden mark                   40 ms
Together             about 2.1 seconds
```
A trick for servers: the two runs in step 3 can be put into one batch of 2. And after the first steps, the difference between "with text" and "without text" becomes small, so some systems leave out the second run in the last third.

**Editing a part (inpainting).** Keep the seed and the picture, mark an area, and in each step replace everything *outside* of the area with the original picture plus the right amount of noise. So the network always sees the correct surroundings, and only the marked part is new. A soft border avoids a visible edge.

**Control by a sketch (ControlNet).** A second, small network reads a drawing, a pose or the edges of a photo, and adds its result to the large one. The large network stays frozen. So "the same pose, another person" is possible without a new training.

## Faster: from 50 steps to 4 {must}
| Way | How | Price |
|---|---|---|
| Better step rules (samplers) | Same network, 20 steps and not 50 | Nearly nothing |
| **Flow matching** | Train the way from noise to picture as a nearly *straight* line. On a straight road you can take large steps | A new training. Standard for many new models |
| **Distillation** | A student learns to do 10 steps of the teacher in one. 1 to 4 steps | Less variety, a little quality |

```text file="What it means for one GPU (example: 0.05 s for each run of the network)"
50 steps, with guidance       50 x 2 x 0.05 = 5.0 s        720 pictures an hour
20 steps, with guidance       20 x 2 x 0.05 = 2.0 s      1,800
4 steps, guidance built in     4 x 1 x 0.05 = 0.2 s     18,000
```

## Writing and drawing need different servers {must}
| | Language model | Drawing model |
|---|---|---|
| Length of the work | Unknown | **Known before:** steps × time |
| Limited by | Memory speed | Calculation |
| Batch | Requests join and leave | All start and end together |
| Many users on one GPU | Helps very much | Helps little, the GPU is already full |
| Can be shown early | Yes, word by word | Only a rough preview |
| Memory for each user | Grows (KV cache) | Small and fixed |

So the clever parts of [LLM serving](#kv-batching) do not help here. A simple queue with one job for each GPU is good, and you can tell users the waiting time exactly. The scheduler in [design 4](#case-gpu-scheduler) has a section about video.

@live The interviewer gives you a product
I: Design the backend for an app: four pictures for each text, one million users a day.
Y: Each user makes perhaps three requests a day: 3 million, times 4 pictures, are 12 million pictures. With 0.2 seconds each, that is 2.4 million GPU-seconds a day, 28 GPUs on average, about 70 at the peak, 100 with reserve. With the 5-second version, it would be 25 times more. So the first decision is the fast model.
I: The fast one is less good.
Y: So I show four quick ones, and the user chooses one. Only this one is made again in high quality, 5 seconds, perhaps for one of three requests. That costs 1 million times 5 seconds, another 58 GPUs on average. Still much less than everything in high quality.
I: Users enter names of real people.
Y: Three checks: the text before, the picture after, and a mark in the picture that says it was made by a machine. For real people I would refuse realistic pictures. And I keep the request with the picture, so that a complaint can be followed.
N: Preview fast, final slow. It saves more than each optimization of the GPU.
@end

## How do you measure a picture? {extra}
| Measure | Question | Weakness |
|---|---|---|
| **FID** | Do 10,000 drawn pictures look like real ones, as a group? | Says nothing about one picture |
| **CLIP score** | Does the picture fit the text? | Weak for numbers and positions |
| **People compare** | Which one is better? | Expensive, taste |
| **Checked by a question** | "Are there three cats?" asked to a vision model | Its own mistakes |

## Can language models draw too? {extra}
Yes. A picture can be packed into *tokens*, and a language model writes them one after another. Several large assistants draw in this or in a mixed way. Its advantage: it understands the conversation, follows long instructions, and writes text in pictures better. Its disadvantage: it is slower. Often both are joined: the language model plans, and a diffusion part draws the details.

## From a demo to a service {must}
| Question | Answer | Why |
|---|---|---|
| How are requests queued? | One queue for each size and number of steps | Only equal jobs fit into one batch |
| What does the user see? | A place in the queue and a time that is really kept | The time is known: steps × time |
| What if a GPU dies? | Do the job again from the start | A picture takes 2 seconds, saving steps is not worth it. For video: save every 10 steps |
| Popular requests? | A cache by text + seed + settings | Only for exact repetition. Another seed is another picture |
| Which files are kept? | Text, seed, model version, result | You can make the same picture again, and answer complaints |

```text file="Capacity: 100,000 pictures an hour at the peak, 2.1 seconds each"
100,000 x 2.1 s = 210,000 GPU-seconds in 3,600 seconds   = 58 GPUs
At 80% use, because jobs do not fit exactly              = 73 GPUs
With a 4-step model (0.35 s with text model and unpacking)   = 12 GPUs
```
Look at the last line. The steps fell by five, and guidance is built in, so the network work fell by ten. But the total fell only by six, because the text model, unpacking and checks stay. When the main part gets fast, the small parts become important.

@live The interviewer goes to video
I: Now five seconds of video, 24 pictures a second.
Y: Not 120 single pictures, because the bus would change its form in each one. The latent has a third direction for the time, packed too, so perhaps 30 layers and not 120. The transformer looks over space and time together.
I: What does it cost?
Y: The number of squares is about 30 times larger, and attention between all of them grows even faster. So it is minutes and not seconds, often on several GPUs for one video. I would give the user a small, quick preview with few steps, and draw the final version only after a yes.
I: Users want one minute.
Y: Then I make parts of five seconds, and each part begins with the last pictures of the one before. The danger is that small mistakes add up: the color of the bus drifts. So each part also gets the first picture as a reminder.
N: Time as a third direction, preview before the expensive work, and the drift of long videos. Three points that show an understanding of the machine.
@end

## What goes wrong in production {must}
@story An invented incident: the same face
A shop lets a fast model draw people for its product photos. After a month, a customer writes: "Why do all your models have the same face?" The fast student had lost variety, and the guidance was set to 12. For the prompt "a professional woman", it had one answer.
@end

They reduced the guidance to 4, used the slower model for people, and added variety to the text itself: age, light, place. They also began to look at *100 pictures for one prompt* side by side, because no single picture shows this problem.

| What you see | Likely cause | What you do |
|---|---|---|
| Wrong colors for things ("red car, blue house" exchanged) | Words are assigned to wrong places | A newer model, or draw parts one after another |
| Burned, hard colors | Guidance too high | 3 to 7 |
| All pictures look alike | Student model, high guidance | More steps, vary the text |
| Text in the picture is wrong | Latent too small | Put text on it by code |

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Interactive app | A 4-step model for previews | 25 times cheaper | Quality for the final one |
| Guidance | About 5 | Balance | Variety is more important: lower |
| Text in pictures | By code, over the picture | Always right | The model can do it in your test |
| Your own style or product | A small LoRA with 20 to 50 pictures | Hours, not weeks | - |

@say
"A diffusion model learns to remove noise. To draw, it starts with random noise and removes a little in each of 20 to 50 steps. Three tricks made it practical: it works in a small packed space and not on pixels, it looks at the text by attention, and guidance runs the network twice to follow the text more strongly. Newer models learn a nearly straight way, so a few steps are enough. For servers it is simpler than a language model: the time is known, calculation is the limit, and batches bring little."
@end

### Research and sources
@refs
1. Ho et al., "Denoising Diffusion Probabilistic Models", NeurIPS 2020. The paper that made the idea work well for pictures, with a very simple learning task: predict the noise. [Paper](https://arxiv.org/abs/2006.11239)
2. Rombach et al., "High-Resolution Image Synthesis with Latent Diffusion Models", CVPR 2022. Drawing in the packed space cut the cost strongly at nearly the same quality. This is the base of Stable Diffusion. [Paper](https://arxiv.org/abs/2112.10752)
3. Ho and Salimans, "Classifier-Free Diffusion Guidance", 2022. The trick with two runs, and the trade between quality and variety. [Paper](https://arxiv.org/abs/2207.12598)
4. Peebles and Xie, "Scalable Diffusion Models with Transformers" (DiT), ICCV 2023. A transformer in place of the U-Net, and larger models were regularly better. [Paper](https://arxiv.org/abs/2212.09748)
5. Lipman et al., "Flow Matching for Generative Modeling", ICLR 2023. A simpler way to train, with straighter ways from noise to picture. [Paper](https://arxiv.org/abs/2210.02747)
@end

## Spot the mistake {must}
@q "The model searches for a similar picture and changes it."
It has no pictures inside. It has weights. But very frequent training pictures can be drawn nearly the same, and that is a legal question.
@end
@q "Batching gives ten times more pictures per GPU, as with language models."
No. One picture already uses most of the calculation. Expect a small gain.
@end
@q "More steps are always better."
After about 30, almost nobody sees a difference. You only pay more.
@end

## Check yourself {extra}
@q 30 steps, guidance, 0.04 seconds for each run. How many pictures in an hour?
30 x 2 x 0.04 = 2.4 seconds. 3,600 / 2.4 = 1,500.
@end
@q A user wants the same picture again, only with a green bus. What do you keep, and what do you change?
Keep the seed, the size, the steps and the guidance. Change only the word. The picture is similar but not equal. For an exact change of one part, the rest is masked and only the bus is drawn again.
@end
@q In the small experiment, one step gives 0% good results and four steps 93%. Why do real models with one step exist?
They are *students*. They do not learn from "noise and any real picture" but from "this noise and the picture that the teacher made from exactly this noise". Now there is only one right answer for each start, so there is nothing to average.
@end
@q A customer wants 500 product photos with *exactly* the same bottle. Which way?
Do not draw the bottle. Photograph it, cut it out, and let the model draw only the surroundings (inpainting). A trained LoRA makes a similar bottle, but the label will have small mistakes, and customers notice them.
@end
