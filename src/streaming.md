group: Concepts: serving
title: Streaming
lead: Sending an answer while it is being written, and what happens when the line breaks in the middle.
---
<!--use-->

**Used in cases [3](#case-chat), [5](#case-playground).** Also helpful for [1](#case-inference). Each of these cases has a short version of what you need, so this page is optional for them.

<!--/use-->

## The question behind this page
An answer with 300 tokens takes about 11 seconds when the system is busy. Nobody wants to look at an empty screen for so long. So we send each word as soon as it is written. But now the connection must stay open for the whole time, and that brings new problems.

@html
<div id="lvUI"></div>
@end

## How tokens travel {must}
The usual choice is **server-sent events (SSE)**: one ordinary HTTP response that stays open, with small text messages.

```text file="What the client receives"
HTTP/1.1 200 OK
Content-Type: text/event-stream

id: 1
data: {"id":"req_7f3a","delta":{"text":"The"}}

id: 2
data: {"id":"req_7f3a","delta":{"text":" order"}}

id: 212
data: {"id":"req_7f3a","delta":{},"finish_reason":"stop","usage":{"input_tokens":2041,"cached_tokens":1488,"output_tokens":211}}

data: [DONE]
```

| | SSE | WebSocket |
|---|---|---|
| Direction | Server to client | Both |
| Works with ordinary HTTP tools | Yes | Needs special handling |
| Resume after a break | Built in, through the `id` field | You build it |
| Choose it for | Text answers | Live audio, shared editing |

### What else can be in the stream
A stream carries more than text. An assistant that uses tools sends several kinds of messages, and the app must know what to do with each one.

```json file="Four messages of one answer, in the order they arrive"
{"n": 1,  "type": "status", "text": "Looking up your order"}
{"n": 2,  "type": "tool_call", "name": "get_order", "arguments": {"order_id": "BLR-20931"}}
{"n": 3,  "type": "text", "text": "Your order left the restaurant "}
{"n": 88, "type": "end", "finish_reason": "stop", "usage": {"input_tokens": 2310, "output_tokens": 84}}
```
Three rules make this easy to change later:

- **Every message has a type and a number.** The number makes it possible to continue after a break.
- **The app ignores types it does not know.** Then you can add a new type without breaking old apps on people's phones.
- **There is always an `end` message.** If the connection closes without it, the app knows that the answer is not complete.

@alt
- **WebSocket.** Use it if the client also sends data all the time, such as sound or changes in a shared document. You must build the "continue after a break" part yourself.
- **Asking again every second (polling).** Very easy, and works everywhere. But the text appears in jumps, and 11,000 open answers mean 11,000 extra requests per second. Fine for a report that takes minutes.
- **No streaming.** Right for programs that need the complete answer, such as JSON for the next step.
@end

## The path of one token {must}
@flow From the GPU to the screen, and what can break. Click a box.
col: e|Engine|writes a token|r|Produces one token per stream per step. It must never wait for a slow client.
col: b|Stream buffer|token + number|a|A short-lived log, for example a Redis stream, kept for a few minutes after the answer ends. Each token has a number.
col: g|Gateway|holds connections|b|Reads the buffer and writes to the client. Keeps thousands of open connections, with very little work on each.
col: c|Client|draws text|t|Remembers the last number it saw, so that it can continue after a break.
edge: e>b:append, b>g:read, g>c:SSE, c>g_:reconnect with last id
@end

Why do we need the buffer? The GPU writes fast. A phone with a bad connection reads slowly. The buffer sits between them, so the GPU never has to wait for the phone.

### Where should the buffer be?
| Place | Speed | If a gateway crashes | Use it when |
|---|---|---|---|
| In the memory of the gateway | Fastest | All its answers are lost | First version, or a plain API |
| In a shared store, such as Redis | About 1 ms more | Another gateway continues | Chat products. **Our choice** |
| In a durable log on disk | Several ms more | Nothing is lost | Long jobs, such as research that runs for an hour |

```text file="How large is the buffer?"
300,000 tokens per second x about 100 bytes each x 300 seconds = 9 GB
```
9 GB is small. The number of writes is the harder part, and that is why we group the tokens.

### How much to group?
| Send every | Messages per answer | What the user sees |
|---|---|---|
| Token | 300 | The smoothest text |
| 50 ms | About 220 | No difference |
| 100 ms | About 110 | Still smooth |
| 500 ms | About 22 | Text jumps in blocks |

Between 50 and 100 ms is a good choice. The app can also hide small gaps: it collects the text and shows it at an even speed.

## A situation: an answer on the Delhi Metro {must}
Ravi asks for a study plan and gets on the metro at Rajiv Chowk. Follow one answer of 300 tokens.

| Time | Engine | Buffer holds | Ravi's phone |
|---|---|---|---|
| 0.0 s | Reads the prompt | - | Shows "thinking" |
| 0.2 s | Writes token 1 | 1 | Shows the first word |
| 4.5 s | At token 120 | 1 to 120 | At token 118 |
| 4.6 s | Continues | 121 ... | Tunnel. The connection is dead, but the phone does not know yet |
| 14 s | Finished, token 300 | 1 to 300 | No data for 10 s, so it tries again |
| 16 s | Works for others | 1 to 300 | Back online, sends `Last-Event-ID: 118` |
| 16.1 s | - | Sends 119 to 300 | The full answer appears |

Notice two details. The phone asked for 118 and not 120: tokens 119 and 120 were sent and lost on the way. So the *client* must say what it has, because the server cannot know. And the engine never noticed anything, which is the purpose of the buffer.

@live The interviewer pushes on the buffer
I: How long do you keep the tokens?
Y: Five minutes after the last one. That covers a tunnel or a lift. After that, the finished answer is in the conversation history, and the client loads it from there.
I: 11,000 streams, a write for each token. Can Redis do that?
Y: 300,000 tokens per second is too much for one instance. I write every 50 to 100 ms per stream and group the tokens, which gives about 100,000 to 200,000 small writes per second. Then I split by request id over several instances. All tokens of one answer stay on the same one, so the order is kept.
I: One of those instances dies. What does the user lose?
Y: The ability to resume, for the answers on that instance. Live streams can continue if the gateway also gets the tokens directly. I accept that. Making the buffer fully durable would slow every token to protect a rare case.
N: The candidate found that the first idea does not scale, fixed it with grouping, and then said clearly what may be lost.
@end

## Reconnecting {must}
@steps
1. The phone loses its network at token 120.
2. The engine continues. Tokens 121 to 180 go into the buffer.
3. The phone reconnects and sends `Last-Event-ID: 120`.
4. Any gateway can answer, because the buffer is shared. It sends 121 to 180 at once, then continues live.
@end

Is the buffer worth it? For a chat product, yes: phones lose connections all the time, and writing the answer again wastes GPU time and gives a *different* answer. For a plain API, many providers skip it and let the client retry.

### When a GPU server dies in the middle
Reconnecting helps when the *phone* has a problem. But what if the *writer* disappears?

| Time | What happens |
|---|---|
| 0 s | Replica 12 writes token 140 of Ravi's answer and dies |
| 2 s | The health check fails twice. The router marks replica 12 as gone |
| 2.1 s | Replica 40 gets the prompt and the 140 tokens from the buffer. It also gets **writer number 2** |
| 2.4 s | It has read everything and writes token 141 |
| 6 s | Replica 12 was not dead, only cut off. It tries to write its own token 141, with writer number 1 |
| 6 s | The buffer refuses it, because number 2 is already active |

Without the writer number, Ravi would see two different endings mixed into one sentence. This is the same idea as the start number of a job in [GPU scheduling](#case-gpu-scheduler): **the newest writer wins, and the store enforces it.**

@live The interviewer pushes on duplicates
I: The phone reconnects and gets token 141 twice. What does the user see?
Y: Nothing strange. Every message has a number, and the app ignores numbers it already has.
I: And when the new replica continues, is it the same answer?
Y: It is the same up to token 140, because that text is fixed. After that it can use other words than the first replica would have used. The user cannot know that.
I: What if the first replica was in the middle of a tool call, such as "cancel this order"?
Y: Then I must be careful. The tool call gets an id before it runs, and the order system runs each id only once. So if the new replica sends the call again, nothing happens twice.
N: The last question was the real one. Text can be repeated without harm, an action cannot. The candidate saw the difference.
@end

## Stop means stop {must}
If a user closes the tab and nobody tells the engine, it writes the rest for nobody.

```text file="Example: the cost of ignoring disconnects"
10% of users leave halfway, average answer 300 tokens
Wasted: 10% x 150 = 15 tokens per request = 5% of all decode work
On a 660-GPU fleet where decode is half the work, that is about 17 GPUs.
```

A lost connection is not the same as "stop". Treat them differently:

| Event | What the server should do |
|---|---|
| User presses stop | Cancel at once and free the KV cache |
| Connection lost, product supports resume | Continue, but cancel if nobody returns within about 30 seconds |
| Connection lost, plain API | Cancel at once |

### How "stop" travels to the GPU
@flow The way of a stop. Click a box.
col: a|App|user presses stop|t|Sends a cancel request with the id of the answer. Closing the connection alone is not a clear signal.
col: b|Gateway|marks it cancelled|b|Writes "cancelled" for this id, so every other part can see it, even if the user reconnects to another gateway.
col: c|Router|knows the replica|a|Finds out which replica is writing this answer, and passes the cancel on.
col: d|Engine|before the next step|r|Removes the user from the batch and frees the pages. This happens between two steps, so within about 40 ms.
edge: a>b:cancel, b>c:id, c>d:cancel
@end

From the button to the free memory it takes about 100 ms. Measure this time, because the path breaks easily: each part forwards the cancel, and one forgotten part is enough to break it. A good test runs every hour. Start an answer, cancel it, and check after one second that the engine no longer has it.

**Who pays for a cancelled answer?** Usually the customer pays for the tokens written so far. So the engine must report the exact number at the moment of the stop, and the usage message must also be stored when nobody is listening any more.

## The Hindi text that showed broken squares {extra}
A team tests streaming in English, and everything works. After the launch in Hindi, users see `�` between letters.

```text file="Why: one letter is three bytes, and a token may contain only some of them"
Letter न       bytes E0 A4 A8
Token 57       bytes ... E0 A4        sent alone, this is not a valid character
Token 58       bytes A8 ...           the missing part arrives 40 ms later

Wrong      turn each token into text at once        -> � �
Right      keep the bytes until the character is complete, then send it
```
Emoji have the same problem with four bytes. The fix is a few lines in the gateway, and mentioning it shows that you have really built this.

## Checking safety while the text is moving {must}
You cannot take back a word that the user has read. So hold a small part of the text back, check it, and then release it.

| Hold back | Extra wait for the first word | What the check sees |
|---|---|---|
| Nothing | 0 | Only what is already on the screen |
| 30 tokens | about 1.2 s | A sentence or two. The usual choice where the risk is real |
| The whole answer | about 11 s | Everything, but this is no longer streaming |

Combine it: check the *question* before writing starts, since most problems are visible there. Then use a small window only for topics with higher risk. If the check fails in the middle, send an event that tells the client to replace the text, not just to stop.

```text file="An answer that goes wrong in the middle, with 30 tokens held back"
Token 1 to 80       checked, shown on the screen
Token 81 to 110     held back. The check says: this gives advice about a dangerous dose
Now                 tokens 81 to 110 never reach the user
                    the engine is stopped, and the KV cache is freed
```
```json file="The message to the app"
{"n": 81, "type": "replace", "from": 1, "text": "I can't help with doses. Please ask a doctor or a pharmacist."}
```

**How large should the window be?** It must be as long as the shortest text that can be judged. One word is too little: "kill" is harmless in "kill the process". A sentence is usually enough. Longer windows find more, but every user waits longer for the first word, also the 99.9% who asked nothing bad.

@live The interviewer pushes on safety
I: Why not check the whole answer first? Then nothing bad is ever shown.
Y: Then everybody looks at an empty screen for 11 seconds, for a problem in one of a thousand answers. For most topics I check the question first and hold back 30 tokens.
I: And for medical questions?
Y: There I would check the whole answer. A wrong dose is worse than 11 seconds of waiting. So the window depends on the topic, and the check of the question decides which window we use.
I: The check itself is a model. What if it is down?
Y: For normal topics, we continue with the simple word list and raise an alarm. For risky topics, we do not answer. I decide this before it happens, not at 3 in the morning.
N: Three different answers for three different risks. And the candidate had a plan for the failure of the protection itself.
@end

## Restarting a gateway without breaking anyone {extra}
You want to update 10 gateways, and each holds 1,100 open streams.

| Time | What happens |
|---|---|
| 0 s | Gateway 1 is told to stop. The load balancer sends it no new requests |
| 0 to 30 s | Its open streams continue. The average answer takes 11 s, so after 30 s more than 90% are finished |
| 30 s | It sends the remaining 70 or so clients an event: "please reconnect", with a random delay of 0 to 5 s |
| 30 to 35 s | They connect to other gateways and continue from their last number, out of the buffer |
| 40 s | The gateway restarts, and gateway 2 begins |

All ten take about 7 minutes, and no user loses a word. Without the buffer, 70 answers per gateway would break. Without the random delay, all of them would come back in the same instant. This works because of one decision: the gateway holds no state that exists nowhere else.

## What goes wrong in production {must}
@story An invented incident: "It was smooth yesterday"
On Monday the streaming is smooth. On Tuesday, users see nothing for five seconds, and then a whole paragraph. The GPUs are fine, and the first token leaves the engine after 0.2 seconds, as always.
@end

The team follows one answer from the GPU to the phone, and notes the time at every station:

```text file="When does token 1 pass each station?"
Station               Monday      Tuesday
Engine                0.20 s      0.20 s
Buffer                0.21 s      0.21 s
Gateway               0.25 s      0.25 s
Load balancer         0.26 s      5.10 s      <- here
Phone                 0.30 s      5.15 s
```
On Tuesday somebody had switched on compression in the load balancer, to save network traffic. Compression collects data until it has a full block. For a web page this is good. For a stream it is the end of streaming. They switched it off for this path, and everything was smooth again.

The method is more important than the cause. **Give each token a time at every station, for one answer in a thousand.** Then you see in one minute where the time is lost.

## What to measure {must}
| Number | Why | Alarm |
|---|---|---|
| First word, measured in the app | The only one the user feels | p95 above 1 second |
| Longest gap between two tokens | Shows stops that an average hides | p99 above 1 second |
| Answers that end without an `end` message | Broken streams | More than 0.5% |
| Reconnects that continue without losing text | Shows whether the buffer works | Below 99% |
| Time from "stop" to free memory | Shows whether cancel still works | Above 1 second |

The limits are starting points. Set your own after two weeks of real data.

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| How to send | Server-sent events | One direction, normal HTTP | The client sends sound or edits |
| Buffer | Shared store, 5 minutes | Any gateway can continue an answer | Jobs run for an hour |
| Group tokens | Every 50 to 100 ms | Far fewer writes, and nobody sees it | Never |
| Lost connection | Continue for 30 seconds | Phones come back quickly | It is a plain API: stop at once |
| Two writers | The newest number wins | Never two endings in one text | Never |

### Two more surprises
- **Idle limits.** A load balancer may close a connection that is silent for 60 seconds. During a long wait, send a comment line, `: ping`, every 15 seconds.
- **Errors after 200 OK.** The status was already sent, so an error in the middle must be an event: `event: error`. Clients must handle it.

@say
"I stream with server-sent events. Each token has a number and goes through a short-lived buffer, so a client can reconnect to any gateway and continue. The engine never waits for a slow client. When a user presses stop, the cancel reaches the engine and frees the KV cache, because otherwise we pay for tokens nobody reads."
@end

### Research and sources
@refs
1. WHATWG, HTML Standard, "Server-sent events". This is the official description of the message format, the `id` field and the `Last-Event-ID` header used on this page. What it means for you: continuing after a break is part of the standard, and browsers already send the last number for you. Your server only has to use it. [Standard](https://html.spec.whatwg.org/multipage/server-sent-events.html)
@end

## Spot the mistake {must}
Each statement sounds right, and is easy to say under pressure. Find the problem before you open it.

@q "The connection broke, so we stop generating to save money."
For a chat product the phone is probably back in 10 seconds, and the user expects the rest. Stop at once only when the user pressed stop, or for a plain API without resume.
@end
@q "We use WebSockets, because streaming needs a two-way connection."
Tokens flow in one direction. Server-sent events are enough, pass through ordinary HTTP tools and have resuming built in.
@end
@q "We return an HTTP 500 if something fails during the answer."
The status 200 was sent with the first token. An error in the middle must be an event inside the stream, and the client must understand it.
@end

@q "The connection closed, so the answer is complete."
Only an `end` message means complete. A connection can also close because of a tunnel, a restart or a time limit.
@end
@q "Our servers write the first token after 0.2 seconds, so users see it after 0.2 seconds."
There are at least three stations between the GPU and the screen, and each one can collect data. Measure in the app.
@end

## Check yourself {extra}
@q The gateway holds 11,000 open streams. Is that a lot?
No. A connection that sends a small message every 30 to 40 ms needs little CPU and memory, and one good server can hold tens of thousands. Run several gateways anyway, so that one crash does not drop everyone.
@end
@q A client reads slower than the model writes. What happens?
Without a buffer, the gateway's memory fills, or the engine is slowed down, which delays the whole batch. With a buffer, the tokens wait there. Set a limit per client, and close the connection if it falls too far behind. The client can reconnect and continue.
@end
