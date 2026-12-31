group: Cases · Rank 6
title: Send model weights to many GPUs
lead: A new model, as large as 100 films, must reach a thousand machines in about a minute, without one wrong letter. Reported many times at Anthropic.
meta: 45-minute design round
---
## 1. The question {must|1}
> "We release a new model of 500 GB. It must get onto 1,000 GPU servers. How fast can that be in theory, and how do you get close?"

A smaller version asks for one machine:

> "Design a downloader for very large model files. It must be parallel, and it must continue after a crash."

**What it really tests.** Three things. Do you first work out the best possible time, the **lower bound**, before you design? Do you see that the servers can help each other? And do you also think about correct files and a safe release, not only about speed?

<!--pre-->

### Before you start: what you need to know
You need no concept page. It is a design about moving a large file, and everything else is explained here.

**Helpful for deeper questions, not required:** [GPU and capacity math](#capacity), [Queues, retries and failures](#queues-failures).

<!--/pre-->

@html
<div id="lvUI"></div>
@end

@interview
T: 0
Q: We have a new model, 500 GB. It has to get onto 1,000 GPU servers. Design it.
W: "I would put it in S3 with a CDN in front, and every server downloads it."
S: "Two questions first. Is this a planned release, where an hour is fine, or do we need servers quickly during a spike? And do the servers answer users while they copy? I will assume both cases exist and that they are live. For the numbers: 100 gigabits per server, 25 racks of 40, a rack uplink of 125 gigabytes a second, and 100 gigabytes a second from storage."
N: Two questions, and both change the design. Then the numbers are on the board.
---
T: 4
Q: What is the best possible time?
W: "With enough parallel downloads, maybe a few minutes?"
S: "Every server must receive 500 GB through its own link of 12.5 gigabytes a second. That is 40 seconds, and no design can beat it. Now the obvious design: 1,000 servers pull 500 terabytes from storage at 100 gigabytes a second. That is 83 minutes. So we are 125 times away from the limit, and the reason is the source, not the receivers."
N: This is the heart of the question. Without the 40 seconds, you cannot say whether any design is good.
---
T: 8
Q: Good. How do you get closer to 40?
W: "I would add more cache servers."
S: "The receivers have upload capacity that nobody uses: 1,000 times 12.5, which is 125 times more than storage. So servers should pass the data on. If each passes on the whole file, the number of copies doubles every 40 seconds, so ten rounds, about 7 minutes. If I cut the file into 64 MB pieces, a server can help after 5 milliseconds, and the total comes close to 45 seconds."
N: Each step is worked out from the one before. The interviewer can follow the thinking.
---
T: 14
Q: So a chain: each server passes pieces to the next. 45 seconds. Are we done?
W: "Yes, that is close to optimal."
S: "Only if all 1,000 servers are healthy. If server 300 is slow, 700 servers behind it are slow. If it dies, they are cut off. With 1,000 servers, something will be slow in every release. So I let each server trade pieces with about eight others. If one is slow, they ask someone else. On paper it is as fast as the chain, and it keeps its speed when things break."
N: "Are we done?" is a trap. It invites you to stop at a design that only works on paper.
---
T: 19
Q: Everyone starts at the same moment and asks for piece 1. What happens?
W: "They get piece 1 and then piece 2."
S: "Then all have the same pieces and nobody has anything to offer. The upload links are idle again. So each server asks for the piece that the fewest of its neighbors have. I have simulated this for 200 servers: in file order it takes 4.7 times the ideal, and with rarest first 1.05 times. Only the order changed."
N: If you quote a result, say where it comes from. If you have not simulated it, explain only the reason.
---
T: 24
Q: The network team calls. Your copy fills the links between racks, and other services suffer.
W: "I would limit the speed of each server."
S: "A limit helps, but the cause is the choice of partners. With random partners, 96% of the traffic leaves the rack: 19 terabytes for each rack through a 125 gigabyte uplink, which takes 154 seconds. If the tracker offers mostly partners in the same rack, each piece enters the rack once or twice, so about 1 terabyte, 8 seconds. Then I also set a limit, because the servers are answering users."
N: The weak answer treats the symptom. The strong one finds the cause and then still adds the safety limit.
---
T: 29
Q: A server crashes at 80%. What happens when it comes back?
W: "It starts the download again."
S: "The file on disk is the truth. The server compares the hash of each piece with the signed list, keeps those that match and fetches the other 20%. Pieces are checked before they are written. At the end the file gets its final name in one step, so no program can ever open a half-finished model. To avoid reading 400 gigabytes again after a restart, I keep a small journal of finished pieces and check again only the last few."
N: Continue, verify, publish in one step. These are the three things on the interviewer's list.
---
T: 34
Q: All 1,000 servers have the model. You switch them on. Twenty minutes later, users complain about strange answers.
W: "I would roll back."
S: "I would not be in that position, because having the model and using it are separate. First 10 servers use it for 30 minutes, and I compare answers with the old version. Then 100, then groups of 50. If it still happens, the old version is on every disk. Going back means loading it from the local disk. That takes about two minutes per group. I would do several groups at once, because a wrong answer is worse than a slow one."
N: The best answer prevents the scene, and still knows what to do if it happens.
---
T: 38
Q: Your tracker knows which server has which chunk. How many messages is that?
W: "Not many, they are small."
S: "If each server reports each chunk, it is 1,000 times 7,800 in about 45 seconds, 170,000 messages a second. That would be the new bottleneck. So servers tell their own eight partners about each new chunk directly, and send the tracker only a summary every five seconds: one bit per chunk, about one kilobyte. That is 200 messages a second."
N: Check your own helper parts with the same calculation as the main path. Few candidates do.
---
T: 42
Q: We also have a test cluster with 20 servers. Same system?
W: "Yes, for consistency."
S: "No. 20 times 500 gigabytes is 10 terabytes, which storage delivers in 100 seconds. A direct download with hashes and retries is enough, and it is much easier to run. I would use the same manifest and the same way to switch, so both clusters are equally safe. The swarm is worth the effort from roughly 100 servers."
N: Knowing when *not* to use your own design is a staff-level signal.
@end

## The answer in one minute {must|1}
@say
"Each server must receive 500 GB over a 100-gigabit connection. So nothing can be faster than 40 seconds. If all servers download from storage, it takes 83 minutes, because the storage is too slow for all of them. So I cut the model into chunks of 64 MB, and the servers copy chunks from each other, mostly inside the same rack. That comes close to 40 seconds. Every chunk is checked by its hash, and the list of hashes is signed. Copying and switching are two separate steps. I copy to all servers first. Then I switch in small groups, and keep the old version on disk, so that I can go back."
@end

## Requirements {must|4}
### What to ask
1. How big is the model, and in how many files?
2. How many servers, and how fast is each network link, also between racks?
3. Is this a planned release, or must new servers join quickly during a spike?
4. Do the servers answer users while they copy?
5. How fast must we be able to go back?

### Targets, and what each one decides
| Requirement | Target | Why this number | What it decides |
|---|---|---|---|
| Size | 500 GB to 1,000 servers, 25 racks of 40 | Given or assumed | Storage alone cannot do it |
| Network | 100 Gb/s per server, 125 GB/s per rack uplink, 100 GB/s from storage | Given or assumed | The lower bound, and who talks to whom |
| Copy, urgent | p95 of servers under 2 minutes | New capacity is needed now | Swarm with chunks |
| Copy, planned release | Under 1 hour | Nobody waits for it | A speed limit that protects users |
| Correctness | No server ever runs a damaged model | Wrong answers without an error message | A hash per chunk, a test after loading |
| Going back | Under 10 minutes for all servers | A bad model harms users every minute | Keep the old version on disk |
| Live traffic | First-token p95 rises by under 5% | The old model is still serving | Bandwidth limit, network priority |

**Out of scope:** training and the details of the file format.

## 3. The lower bound {must|4}
No design can beat the slowest thing that every server must do for itself.

```text file="Per server: 500 GB must pass through each of these"
Network in       500 GB / 12.5 GB/s   = 40 s    <- the floor for copying
Disk write       500 GB / 10 GB/s     = 50 s    (several fast disks together, assumed)
Into GPU memory  500 GB / 200 GB/s    = 2.5 s   (8 GPUs in parallel, assumed 25 GB/s each)
```

Two useful conclusions:

- The copy cannot finish in under **40 seconds**, whatever the design.
- The disk is slower than the network. So put the data into memory first, and write it to the disk afterwards. For this, the server needs enough memory. With 1 to 2 TB, 500 GB is possible.

Now compare with the simple design, where every server downloads from storage:

```text file="All servers download from storage"
1,000 x 500 GB = 500 TB in total
500 TB / 100 GB/s = 5,000 s = 83 minutes, or 125 times the floor
```

**So what?** The storage is the problem, not the servers. Together, the servers can *send* 12,500 GB per second. That is 125 times more than the storage. So let them send to each other.

## 4. Four ways to copy {must|6}
@flow Four shapes for the copy, with the time for 500 GB to 1,000 servers. Click a box.
col: o|Original|500 GB|bx|One copy in object storage.
col: a|Star|83 minutes|r|Everyone downloads from storage. Simple, and limited by the source. ;; b|Tree of whole files|about 7 minutes|a|Each server that has the file sends it to another. The number of copies doubles every 40 s: 2, 4, 8 up to 1,024 needs 10 rounds. ;; c|Chain of chunks|about 45 seconds|b|Servers stand in a line. Each passes a chunk on while it receives the next. ;; d|Swarm of chunks|about 45 seconds|t|Every server trades chunks with several others. No fixed shape.
edge: o>a, o>b, o>c, o>d
@end

### A picture you already know
@story One film, forty students
In a college hostel, one student has a 40 GB film on a laptop, and forty want it.

**Star:** all forty copy from that laptop. It is slow, and the laptop is blocked for hours. **Whole files:** the first copies it to a second, then both to two more. Better, but nobody can help until they have the entire film. **Pieces:** the owner gives part 1 to one friend, part 2 to another, part 3 to a third. A minute later they trade with each other, and the owner can go to sleep.
@end
The third way is a swarm. Two things from the hostel are also true in a data center. It works best with friends on the same floor. Here, that is the same rack. And if everybody first asks for part 1, only one person can help.

### Why chunks change everything
In the tree, a server must hold the *whole* file before it can help. With chunks it can help after the first 5 milliseconds.

```text file="Example: the chain, with 64 MB chunks"
One chunk takes 64 MB / 12.5 GB/s        = 5.1 ms
The last server gets its first chunk after 999 hops x 5.1 ms = 5.1 s
Then the rest arrives at full speed                          = 40 s
Total                                                        = 45 s
```
On paper, a chain is almost perfect. In reality, one slow server makes all servers behind it slow. And if one crashes, the chain is cut.

| | Speed | One server fails | Slow server |
|---|---|---|---|
| Star | Bad | No effect on others | No effect on others |
| Tree | Medium | Its branch must be moved | Its branch is slow |
| Chain | Near the best | Line is cut | Everyone behind is slow |
| **Swarm** | Near the best | Others take over | Others avoid it |

**Choice:** the swarm. BitTorrent works the same way. **What we give up:** it is harder to predict how long it takes, and harder to find errors, than with a fixed tree.

@why
With 1,000 servers, at least one will almost certainly be slow or fail during the copy. A chain or a tree is only fast when all servers are healthy. A swarm stays fast when some are not. Plan for that case.
@end

### The chain and the swarm on a bad day
I simulated 200 servers and 200 chunks. The table shows how many rounds a *healthy* server needs until it has everything. The best possible result is 200.

| Situation | Chain: half are done | Chain: 95% | Swarm: half | Swarm: 95% |
|---|---|---|---|---|
| All healthy | 300 | 390 | 209 | 209 |
| 10 servers four times slower | **913** | **1,015** | 209 | 210 |
| 4 servers die | 307 | 397 | 209 | 209 |

With ten slow servers, the chain is three times slower for almost everybody, although 95% of the servers are fine. The swarm does not notice them. Slow servers are worse than dead ones: a dead server is found and skipped, but a slow one looks healthy. You will see this again in many designs.

(In this small test, the chain is slow even when all servers are healthy, because it has as many servers as chunks. With 7,800 chunks and 1,000 servers, this effect is only about 13%.)

### Build or reuse?
| Option | Good at | Choose it when |
|---|---|---|
| Direct download with retries | Simple | Total size / storage speed is a few minutes |
| Cache servers in each rack | Easy to understand, protects storage | Up to about 100 servers |
| Dragonfly or Kraken | Ready-made swarm for container images and files | **Start here for 1,000 servers** |
| Own agent | Loads straight into GPU memory, knows your racks | Seconds are worth money, as in fast scaling |

## 5. Architecture {must|4}
@flow The parts of the system. Click a box.
col: r|Registry|versions, manifest|b|Says which versions exist, who may use them, and lists every chunk with its hash. Signed when the model is published.|Everyone must agree on what version 42 is, byte for byte.|Use file names and dates. Sooner or later two servers run different files with the same name.|If an attacker can change the manifest, correct hashes prove nothing. So it is signed.
col: s|Object storage|the original|a|Holds the chunks. Only a few seeds read from it.|The durable original, and the fallback if the swarm has problems.|A shared network disk for all servers. Fine for a small group, a bottleneck for a large one.|If all agents fall back to it at the same time, it is overloaded. Limit the fallback. ;; t|Tracker|who has what|t|Tells an agent which peers have the chunks it needs, preferring its own rack. Carries no file data.|A peer list that knows the racks keeps traffic off the uplinks.|Peers find each other without a tracker. No central part, but no knowledge of racks and harder to debug.|It can be down. Agents then continue with the peers they already know.
col: d1|Seed agents|first copies|r|One or two servers per rack download different parts from storage.|The first full copy must enter the swarm quickly.|Let every agent read a little from storage. Simple, but harder to keep within the storage limit.|Seeds that all fetch the same part first. Then the swarm has nothing to trade. ;; d2|Agents|on every server|r|Ask the tracker for peers, trade chunks, check each hash, store the result.|1,000 upload links together are 125 times faster than storage.|A fixed tree or chain. Easy to predict, but one slow server delays all below it.|An agent that takes the full network and slows live answers. It needs a limit.
col: c|Controller|the rollout|bx|Decides which servers fetch, load and switch, and in which order. Watches quality and goes back if needed.|Copying is mechanical. Switching needs judgement and a way back.|Restart all servers when the copy is complete. Fast, and a bad model then reaches every user at once.|Switching too many servers together, so the rest are overloaded.
edge: r>s, r>t, s>d1:chunks, t>d2:peer list, d1>d2:chunks, d2>c:ready
@end

In words:

@steps
1. A release job cuts the model into 64 MB chunks, hashes each one and stores a signed **manifest**.
2. The controller tells all agents: "fetch version 42". Nothing is switched yet.
3. Seed agents read from storage, each a different part, so the swarm quickly holds a full copy.
4. Agents ask the tracker for peers and trade chunks. Each chunk is checked before it is passed on.
5. An agent that has everything reports "ready".
6. The controller switches servers to the new version in small groups.
@end

**Copying and switching are two separate steps.** After chunks, this is the most important decision. You can copy slowly, stop and try again, and nothing can go wrong. Switching is short, and you do it carefully.

## 6. The manifest {extra|2}
```json file="manifest for version 42 (shortened)"
{
  "model": "assistant-large", "version": 42,
  "total_bytes": 500000000000, "chunk_bytes": 64000000,
  "files": [
    {
      "path": "model-00001-of-00100.safetensors",
      "bytes": 5000000000,
      "chunks": [
        {"i": 0, "sha256": "9b1c40e2..."},
        {"i": 1, "sha256": "e77a03bd..."}
      ]
    }
  ],
  "signature": {"key_id": "release-2026", "value": "MEUCIQDx..."}
}
```

### Why 64 MB?
| Chunk size | Number | Problem |
|---|---|---|
| 1 MB | 500,000 | Much bookkeeping, many small requests |
| **64 MB** | about 7,800 | Good balance: 5 ms each, cheap to repeat |
| 5 GB | 100 | A server helps late, and one error repeats 5 GB |

## 7. One server, start to finish {must|3}
@steps
1. The agent checks free disk space: 500 GB needed, 900 GB free. If it is too little, it deletes the oldest version that is not in use.
2. It checks the signature of the manifest, then the chunks it already has.
3. It asks the tracker for peers and receives the list below.
4. It opens connections to about 8 peers and asks for **the rarest chunks first**.
5. Each chunk is checked with its hash. If the hash is wrong, the agent throws the chunk away, remembers that this peer sent bad data, and asks another one.
6. After the last chunk it reports "ready".
7. When the controller says "switch", the server takes no new requests and finishes the open ones. It loads the new weights and runs a test prompt. Then it takes traffic again.
@end

```json file="GET /v1/peers?version=42&server=rack07-s13"
{
  "version": 42,
  "peers": [
    {"server": "rack07-s02", "same_rack": true,  "chunks_have": 5120},
    {"server": "rack07-s31", "same_rack": true,  "chunks_have": 4470},
    {"server": "rack19-s08", "same_rack": false, "chunks_have": 7813}
  ],
  "ask_again_after_s": 5
}
```

### Who tells whom which chunks exist?
A detail that breaks many first designs. If every agent reports every finished chunk to the tracker:

```text file="The tracker drowns"
1,000 servers x 7,800 chunks = 7.8 million messages in about 45 seconds = 170,000 per second
```
Instead, each agent keeps a **bitmap**: one bit per chunk, 1 if it has it. That is 7,800 bits, about 1 KB.

- **To the tracker:** the whole bitmap every 5 seconds. 200 small messages per second, which is nothing.
- **To its 8 partners:** each new chunk immediately, over the open connection. They need fresh news, the tracker does not.

The tracker only introduces servers to each other. What they trade, they settle between themselves.

## 8. Deep dive: which chunk first? {must|4}
**The problem.** Suppose all servers start with piece 1, then piece 2, then piece 3. Soon they all have the same pieces, and they all need the same next one. Nobody has something that the others want.

**Rarest first**: ask for the chunk that the fewest peers have. Copies spread evenly, so everybody always has something to trade.

A simulation with 200 servers and 200 chunks shows the difference. In each round a server receives one chunk and sends one.

| Method | Rounds | Compared with perfect |
|---|---|---|
| Everything from one source | 40,000 | 200 times |
| Swarm, chunks in file order | 935 | 4.7 times |
| **Swarm, rarest first** | **210** | **1.05 times** |
| Perfect | 200 | 1 |

Here is why, with four servers and four chunks:

```text file="In file order"
Round 1    the source gives chunk 1 to A
Round 2    source: 1 to B.    A: 1 to C.          D gets nothing useful
Round 3    source: 2 to A.    everyone else still trades chunk 1
           after 3 rounds the servers together know only chunks 1 and 2
```
```text file="Rarest first"
Round 1    source: 1 to A
Round 2    source: 2 to B.    A: 1 to C
Round 3    source: 3 to A.    B: 2 to C.    C: 1 to B      three transfers at once
Round 4    source: 4 to B.    A: 3 to D.    ...            all chunks exist, everybody can trade
```
In file order the source keeps repeating what others could already do. Rarest first makes it hand out something new each time.

Rarest first needs only 5% more than the best possible time. In file order it takes more than four times longer, on the same network. Only the order is different.

Without a global view, an agent estimates rarity from its own peers. That is good enough in practice.

**Be careful at the end.** The last few chunks may come from one slow peer. So for the last chunks, ask two peers for the same one, and cancel the slower one.

@live The interviewer pushes on the order
I: Your simulation has 200 servers that are all equally fast. Real servers are not.
Y: Right. With 10% slow servers, the fast ones finish almost as before, because they trade with each other. The slow ones finish later. So I measure two numbers: when are 95% ready, and when is the last one ready? The release can begin with the 95%.
I: What if one server gives nothing to others, only takes?
Y: In public networks, there are rules against that. Here, all servers are ours, so it is a fault and not a cheat, for example a wrong firewall rule. The agent reports how much it gave and took. "0 GB given" is on the list of the next morning.
I: Why chunks of 64 MB and not 1 MB?
Y: 500 GB in 1 MB chunks are 500,000 pieces. Each agent must tell its peers what it has, and with so many pieces, the lists become large and the hashes many. With 64 MB there are 8,000. A chunk takes 5 ms on the network, so a lost one costs nothing. At 1 GB, a slow peer would block a large piece, and there would be too few pieces to trade.
N: Two limits, one from each side, and 64 MB between them. That is how a size should be explained.
@end

## 9. Deep dive: the network between racks {must|4}
**The problem.** There are 25 racks with 40 servers each. The network is fast inside a rack and slow between racks. If each server copies from random others, 96% of the data must go between racks.

```text file="Example: one rack of 40 servers, uplink 125 GB/s"
Random peers      40 x 500 GB x 96% = 19.2 TB through the uplink   -> 154 s
Rack-aware        about 2 copies = 1 TB through the uplink         ->   8 s
```
With random peers the uplink becomes the new floor, almost four times above the 40 seconds.

@live The interviewer pushes on racks
I: Why does an agent need any partner outside the rack?
Y: Because every chunk must come into the rack from outside at least once. If all partners were inside, a chunk that nobody in the rack has would never arrive.
I: So one partner outside is enough?
Y: For the rack as a whole, yes. I let each of the 40 servers have a different partner outside. Then each needs only a few connections, and it does not matter if one fails. There is one more rule: before a server gets a chunk from outside, it asks if somebody in the rack is already getting it. If not, forty servers may bring in the same chunk at the same time.
I: What does that save?
Y: In the worst case it is the difference between 1 and 40 copies of a chunk over the uplink.
N: The second answer has a detail that you only see when you imagine the real system: many servers do the same right thing at the same moment.
@end

**Choice:** the tracker gives each agent mostly peers from its own rack, and one or two from outside. So each chunk comes into the rack once or twice, and then spreads inside.

**Protect the users.** The servers are still answering requests. So let the copy use only a part of the network, for example 60%. Then it takes about 70 seconds and not 40. For a planned release this does not matter. If you need new servers quickly, it does. So choose the limit for each case.

## 10. Deep dive: a downloader that survives crashes {must|5}
This is the single-machine version of the question. The rules:

@steps
1. Reserve the full file size first, so a full disk is found at the start and not at 99%.
2. Fetch chunks in parallel with HTTP range requests.
3. Check the hash **before** writing.
4. After a crash, check what is on disk and fetch only what is missing.
5. Rename the finished file in one step. Readers see the whole file or none.
@end

```text file="What to write on the board"
missing = chunks whose hash on disk does not match the manifest
fetch the missing chunks, 8 at a time:
    wrong hash?  throw away, try again, at most 3 times
    right hash?  write it at its place in the file
all correct: flush to disk, then rename the file in one step
```

```text file="Example: a crash in the middle"
First start     16 chunks missing, the process dies after 10
Second start     6 chunks missing. Chunk 12 arrives damaged, is fetched again. Complete.
```
This version is also asked in coding rounds. The full program is on [Systems coding practice](#coding-practice).

### Where can it crash?
Interviewers like to move the crash. Go through the positions before they do.

| The process dies | What is on disk | What the next start does |
|---|---|---|
| While receiving a chunk | Nothing of that chunk | Fetches it |
| In the middle of writing a chunk | A chunk that is half old, half new | Its hash is wrong, so it is fetched again |
| After the last chunk, before the rename | A complete file with the temporary name | All hashes match. Only the rename is left |
| During the rename | Either the old or the new name | The file system does it in one step, there is no half state |
| Power fails just after the rename | Possibly a file with the right name and *missing data* | The dangerous case. Avoid it by flushing the data to disk **before** the rename |

The last line is the one that people forget, and the only one in which a wrong model could be used.

**Improvements to mention.** After each restart, checking all 500 GB takes minutes. So keep a small list of finished chunks, and check again only the last ones before the crash. And write everything to the disk *before* you rename the file. If the power fails at the wrong moment, you could otherwise have a file with the right name and missing data.

**How many downloads at the same time?** One connection to storage gives only a few hundred MB per second. Start with 8. Add more as long as the total speed grows, and stop when it does not. If the storage answers "slow down" (503), use half as many and wait for a random time.

## 11. Deep dive: from disk to a working model {extra|2}
Copying is only the first half. A server is useful when the weights are in GPU memory.

```text file="Loading 500 GB from local disk"
Read from disk           500 GB / 20 GB/s (several disks, assumed)  = 25 s
Copy to the GPUs         in parallel with reading                   = +0 s
Start engine, warm up    first runs are slow                        = 20 to 60 s
```

Ways to make it faster:

- **Use a format that can be read directly**, such as safetensors. Older formats rebuild each tensor on the CPU first.
- **Let each GPU read only its part.** With the model split over 8 GPUs, each needs 62.5 GB, not 500.
- **Stream from memory.** If the chunks are still in RAM after the copy, skip the disk.
- **Copy from a server that is already running.** Its GPUs hold the weights in exactly the right form. Over a fast network, this can be quicker than the local disk.

@live The interviewer pushes on the start
I: Your copy takes 40 seconds and then the start takes 80. Was the clever copy worth it?
Y: For a planned release, the start does not matter, because the old model still answers. For a spike, the 80 seconds are now the larger part, so I work on them next. The engine prepares its calculations for each GPU type at every start. I store the result of this preparation once per version, and the 60 seconds become about 10.
I: And the 25 seconds from disk?
Y: If the chunks go directly into memory and from there to the GPU, while a copy goes to the disk in the background, I do not wait for the disk at all. Then the network is the limit again: 40 seconds for the copy, and the GPU is ready some seconds later. The price is 500 GB of free memory on the server, and these machines usually have 1 to 2 TB.
N: After each improvement, the candidate looks for the new largest part. That is how a system really gets fast.
@end

## Deep dive: capacity in two minutes {must|4}
The same question from the other side: "Traffic is rising. How fast can 50 empty servers help?" The copy is only one part.

| Step | First idea | Better | How |
|---|---|---|---|
| Get a server | minutes | 0 s | Keep spare servers running |
| Copy 500 GB | 45 s | 0 s | The current version is already on the disks of all spares |
| Load into the GPUs | 25 s | 10 s | Read from RAM, or from a neighbor's GPUs over the fast network |
| Start and warm up | 60 s | 15 s | Save the prepared engine state and reuse it |
| Test prompt, join the router | 5 s | 5 s | Never skip this one |
| **Total** | **over 2 minutes** | **about 30 s** | |

The better times are goals that you must test. They are not promises. But the order is important: first remove whole steps, then make the others faster. A faster swarm would not help here at all. The best copy is the one that was made yesterday.

@live The interviewer pushes on the spares
I: Spare GPU servers that do nothing? That is very expensive.
Y: They are not idle. They do batch work or training that can stop within seconds. Only 500 GB on the disk is reserved. Compared with the GPUs, that costs almost nothing.
I: And if I have 10 models?
Y: Then each spare server needs 5 TB to be ready for all of them. Normal server disks have that. If not, I would put the 3 models with the most sudden traffic on all spare servers, and the others on only a few.
N: The first objection was about money, and the answer changed what "spare" means.
@end

## 12. Deep dive: switching safely {must|5}
**The problem.** A perfect copy of a bad model is still a disaster, and now it is on 1,000 servers.

@flow The rollout. Click a box.
col: a|Everywhere, unused|fetched, checked|bx|All servers have version 42 on disk. All still serve 41.
col: b|1%|10 servers|b|Real traffic, for 30 minutes. Compare errors, speed, and answers to a fixed set of prompts with version 41.
col: c|10%|100 servers|a|Long enough to see the busy hour.
col: d|100%|in groups of 5%|t|Each group finishes its open requests before switching, so capacity falls by 5% at most.
col: e|Keep 41|on disk, 7 days|r|Going back means loading from the local disk, about two minutes per group, with no copying.
edge: a>b, b>c, c>d, d>e, b>a_:any check fails, return to 41
@end

### A release that went wrong, and what each protection did
@story Version 42 answers in the wrong language
The new model is better in all English tests. In production it sometimes answers Hindi questions in English.
@end

| Time | What happens |
|---|---|
| 09:00 | All 1,000 servers have version 42 on disk. All of them still use 41 |
| 10:00 | 10 servers switch. Speed and error rate are normal |
| 10:20 | The fixed test prompts look fine. They are all in English, which is the real mistake |
| 10:30 | 100 servers switch |
| 11:15 | An online measure moves: users repeat their question 3 times more often, but only in Hindi |
| 11:20 | The controller stops the release and sends these 110 servers back to 41 |
| 11:26 | All servers use 41 again. About 11% of the users saw the problem, for less than an hour |

Three lessons. The slow release kept the damage small. The measure *per language* showed the problem, because the total average hardly changed. And now the test prompts get a Hindi part, so this mistake cannot pass again.

### How long does a switch of all servers take?
```text file="Groups of 5%, 50 servers each"
Finish open requests    up to 60 s       (long answers are still being written)
Load from disk          25 s
Warm up, test prompt    40 s
One group               about 2 minutes
20 groups, one by one   about 40 minutes
```
During the switch, 5% of the capacity is missing. So do it when there is less traffic. In an emergency, go back in groups of 20%. That takes about 10 minutes and costs more capacity. But when the answers are wrong, that is acceptable.

- **Never change the meaning of a name.** Version 42 always means the same bytes. "Latest" is only a pointer.
- **Keep conversations on one version.** A user who changes version in the middle of a chat may notice a change in style. The router sends a conversation to one version until it ends.
- **Plan the disk.** Two versions are 1 TB. Delete a version only when no server uses it and the time to go back has passed.

**Can we send only the changes?** After a new training run, no. Almost every number is different. For a LoRA adapter, yes: you send only the adapter, often under 1 GB, and you do not need any of this. For a small change in the settings, most chunks stay the same. They have the same hash, so they are skipped automatically.

@live The interviewer pushes on the switch
I: During the switch, some servers have 41 and others 42. A user sends two requests and gets two different answers.
Y: Within one conversation, the router keeps the version. Between conversations, it can happen for 40 minutes. For a chat, that is fine. For a customer who uses the API with a fixed version, it must never happen: they ask for "model-41" by name and get it until they change it themselves.
I: Version 42 needs a new engine too.
Y: Then I change one thing at a time. First the new engine with the old model, for a week. Then the new model. If I change both together and something is wrong, I do not know which one it was, and going back is twice as difficult.
I: The controller of the release crashes at 35%.
Y: Nothing happens, and that is important. The state is in the database: 35% have 42, the rest 41. Each server knows its own target. A new controller reads the state and continues, or waits for a person. A release must be able to stop at any place and stay there safely.
N: "Can it stop at any place?" is the test for every rollout. The candidate asked it before the interviewer.
@end

## 13. Failures and security {extra|2}
| What fails | What happens |
|---|---|
| A server crashes in the middle | Others take over. After the restart it continues with the missing chunks |
| The tracker is down | Agents keep the peers they know. New agents fall back to storage, with a limit so that they do not overload it |
| A peer sends damaged data | The hash finds it. After 3 bad chunks the peer is avoided and reported |
| 5% of the servers are very slow | Switch the other 95%. Do not wait for the last server |
| Storage is down | The swarm continues if one full copy exists among the servers. So let seeds finish first |

**The weights are among the most valuable files of an AI lab.** Encrypt the traffic between servers. Only servers that can prove who they are may join the swarm. Sign the manifest, and check the signature on every server. Hashes alone are not enough, because an attacker could change the manifest too. Record who reads which version, and raise an alarm if an unknown machine asks for chunks.

## Deep dive: small changes and many versions {extra|3}
Not every release is 500 new gigabytes.

| What changed | What to send | How |
|---|---|---|
| New training run | Everything | Almost every number differs, so comparing helps nothing |
| A fine-tuned add-on (LoRA adapter) | The adapter, often under 1 GB | Direct download, no swarm. Load it beside the running model |
| Tokenizer or settings | A few MB | New manifest. All old chunks have the same hash and are kept |
| Same model in 8 bits | 250 GB | It is a new model for this system, with its own version and its own quality test |

**When the disk is full.** A server holds the current version, the last one, and maybe the next one. That is 1.5 TB. Before a new copy, the agent deletes versions that nobody needs: not running, not the last good one, not planned. If there is nothing to delete, it does not copy, and says why. It must never delete the last good version to make room.

```text file="A normal month in numbers"
2 new trainings         2 x 500 GB x 1,000 servers      = 1,000 TB     swarm
40 LoRA adapters       40 x 0.8 GB x 60 servers         =     2 TB     direct from storage
9 changes of settings   9 x 3 MB x 1,000 servers        =  0.03 TB     direct, but with the same steps for switching
```
Look at the last line. The smallest change in size is one of the most dangerous. A wrong setting, such as a missing end token, makes every answer endless, and it reaches 1,000 servers in a second. So small files need the *same* careful switch as large ones: 1%, look, then more. Many real failures come from the file that was "only a setting".

## Deep dive: protecting the weights {extra|3}
For a lab, this file is worth more than the building it sits in. Think like a thief:

| Attack | Defence |
|---|---|
| Join the swarm with a foreign machine and collect chunks | Each agent proves its identity with a short-lived certificate. Partners reject everyone else |
| Listen on the network | Encrypt between servers. It costs some CPU time, so check it at full speed |
| Take a disk out of a server | Encrypt the disk. The key comes from a central service after the start and is not on the machine |
| An employee copies the model from storage | Reading needs a reason and a second person. Every read is recorded, and an unusual amount raises an alarm |
| Change the model | Signed manifest. The signing key is in special hardware, and only the release job may use it |
| Send it out slowly | GPU servers have no way to the internet. Outgoing traffic is limited and watched |

Mention one disadvantage. In a swarm, 1,000 machines can give away the weights, not just one. So the servers must check each other's identity from the first day. You cannot add this later.

@live The interviewer pushes on theft
I: An administrator has access to every server. How do you protect the weights from them?
Y: Not completely, and I say that honestly. I make it hard and visible. No single person can log in to a GPU server alone: a second one must agree, and the session is recorded. The weights are encrypted on the disk, and the key is given only to the engine and not to people. And 500 GB cannot leave quietly, because outgoing traffic is limited to some megabytes per second. At 5 MB per second, it would take more than a day, and the alarm comes after minutes.
I: What does this cost you?
Y: Work in every emergency. At three in the morning, two people must be awake. For a public model, I would never do this. For a model that cost $16 million or more, it is right.
N: The size of the file is a protection by itself, if you limit the way out. Good use of a number.
@end

## Your turn: review this design {must|10}
I wrote the proposal below for practice, with eight problems in it. Find them, sort them by damage, then open the answers.

```text file="Design proposal: model distribution v1"
 1.  The new model is uploaded to  s3://models/assistant/latest/ .
 2.  All 1,000 servers check this path every minute and download when it changes.
 3.  Each server downloads the 100 files one after another.
 4.  If a download fails, the server deletes the file and starts again.
 5.  After the download, the size of each file is checked.
 6.  Files are written directly to the folder from which the engine loads.
 7.  When a server is finished, it restarts its engine with the new model.
 8.  The old model is deleted first, to make room.
```

@q Line 1: what is wrong with "latest"?
The same name means different files on different days. Two servers that download one minute apart can have different models. If an answer is strange, nobody can say which model wrote it. And during the upload, a server may even get a mixture of old and new files. Use a version number that never changes its meaning, and a signed list of the files.
@end
@q Line 2: what happens in the first minute?
All 1,000 servers start at the same time and want 500 TB. The storage gives 100 GB per second. So it takes at least 83 minutes. There is a second problem: nobody *decided* to release this model. Everybody who can write to this path controls all servers.
@end
@q Line 3: why is this slow even with free storage?
A single connection gives perhaps a few hundred MB per second, far below the 12.5 GB/s of the network card. Fetch many parts in parallel.
@end
@q Line 4: how likely is it that 500 GB arrive without one error?
Not likely. If one connection breaks, a file of 5 GB starts again from the beginning. On a bad network it may never finish. Continue from the last good chunk.
@end
@q Line 5: what does the size not tell you?
If the content is right. A damaged file can have the correct size. Then the model loads and writes nonsense, or worse, answers that are almost right. Compare hashes.
@end
@q Line 6: when does the engine load half a model?
When it restarts for any other reason during the download. Write to a temporary name, flush to disk, and rename at the end.
@end
@q Line 7: what do the users see?
All servers finish at about the same time, so most of them restart together. Then almost nobody is left to answer. And all users get the new model without any test. **This is the worst line.** Copy first, and switch later in small groups.
@end
@q Line 8: when will you regret this?
When the new model is bad. To go back, you must download again, and that takes another 83 minutes. Keep the old version until you are sure about the new one.
@end

@say How to give this review
"For a few servers, a download from storage is a good first version. Before we use it for all servers, I would change three things. Line 7 restarts all servers at once with a model that nobody has tested. Line 8 deletes the old model, so we cannot go back. And line 5 does not find a damaged file. After that, we can talk about speed. With 1,000 servers, line 2 needs at least 83 minutes. The servers could help each other."
@end

## Decision log {must|2}
| Decision | Choice | Because | Look again when |
|---|---|---|---|
| Way to copy | Swarm of chunks | Uses the servers' own upload speed, survives failures | Under about 100 servers: rack caches |
| Chunk size | 64 MB | Helps others after 5 ms, few enough to track | Very small or very slow networks |
| Order | Rarest first, last chunks asked twice | Every server always has something to offer | - |
| Peers | Mostly the same rack | The uplink would add almost 2 minutes | A network without weak uplinks |
| Checks | Hash per chunk, signed manifest, test after loading | Finds damage, attack and wrong settings | - |
| Release | Copy everywhere, then switch in groups of 5% | Risk only in the short step | - |
| Going back | Old version stays 7 days | About two minutes per group, no copying | Disks too small for two versions |

## Rolling it out {extra|1}
@steps
1. **Correct first.** Signed manifest, hashes, continue after a crash, direct download. This is already useful.
2. **Then the controlled switch**, with going back tested every month.
3. **Then the swarm**, first on 40 servers in one rack, with a speed limit.
4. **Then speed.** Rack-aware peers, loading from memory, weights ready on spare servers.
@end
The order is on purpose. A slow correct release is an inconvenience. A fast wrong one is an incident.

## The 45 minutes on this question {must|1}
| Minutes | On the board | Aloud |
|---|---|---|
| 0 to 5 | Sizes and speeds | "Is this a planned release or a spike?" |
| 5 to 10 | 40 s, 83 min | "The source is the problem, and the receivers have spare upload" |
| 10 to 18 | Star, tree, chain, swarm with times | "Chunks let a server help after 5 milliseconds" |
| 18 to 33 | Chunk order, racks, crash recovery | Numbers for the rack uplink |
| 33 to 40 | Copy, 1%, 10%, all, back | "Copying is not releasing" |
| 40 to 45 | Decision log | "For 20 servers I would build none of this" |

## 14. Follow-up questions {extra|6}
@q 500 GB in 40 seconds needs a full 100 Gb/s. What if you measure only 40?
Test each step alone to find the slow one: the network between two servers, writing to disk, and hashing. Hashing is often a surprise. One CPU core can hash about 1 to 2 GB per second, so for 12.5 GB per second you need about 10 cores. Then check the number of connections. One TCP connection rarely fills a 100-gigabit network.
@end
@q Would you use this for a 5 GB model and 20 servers?
No. That is only 100 GB in total. The storage needs one second for it, or 20 seconds if it is much slower. A direct download with a second try is enough. The swarm is only worth the effort when the total is very large, here from tens of terabytes.
@end
@q Why not a shared network disk that all servers mount?
It only moves the problem. Now 1,000 servers read 500 TB from one system. And if this system fails, all servers fail. For a small group it is a good and simple choice. For a large one, use local disks and let the servers share.
@end
@q New servers join all day during automatic scaling. Does the design still work?
Yes, and this case is easier. A new server finds many others in its rack that already have everything. So it copies at full speed, in about 40 seconds. Even better: keep the current version on the disks of all spare servers. Then a new one only has to load it.
@end
@q How do you know that all 1,000 servers run the right version?
Each server reports which version it has really *loaded*, not only downloaded. The controller compares this with the plan every minute. Also, every hour each server answers a few fixed prompts at temperature 0, and we compare the answers. This finds broken memory and wrong settings. A file hash cannot find those.
@end
@q Servers are in three regions, with slow links between them. What changes?
Treat each region like one very large rack. Send each chunk to a region once or twice, and copy it there from server to server. Copy to all regions first. Then switch one region after the other. So a bad version never reaches all users at once.
@end

## 15. How answers differ by level {extra|2}
| Topic | Mid-level | Senior | Staff |
|---|---|---|---|
| Start | Goes straight to a design | Works out 40 s first and measures every idea against it | Also finds the disk and the uplink as next limits |
| Copying | A cache in front of storage, or a tree | Swarm with chunks, rarest first | Rack-aware, protects live traffic, knows when it is too much |
| Correctness | A hash at the end | A hash per chunk, continue after a crash, atomic rename | Signed manifest, checks on the loaded model |
| Rollout | Restart all servers | Fetch apart from switch, small groups | Going back in minutes, conversations stay on one version |

@keys Remember these five
- State the lower bound first: file size divided by one server's network speed.
- Chunks let a server help others after milliseconds, not after the whole file.
- Rarest first keeps everyone useful to everyone.
- Fetch early and everywhere. Switch late and slowly.
- A copy is finished when the *loaded* model gives the right answers.
@end

@refs
1. Uber, "Kraken", an open-source system that shares container images between servers in the same way as BitTorrent. In production since 2018, Uber reports a peak of 20,000 files of 100 MB to 1 GB distributed in under 30 seconds. The lesson: swarms work inside data centers and not only for home users. [Repository](https://github.com/uber/kraken)
2. Fu et al., "ServerlessLLM", OSDI 2024. The authors studied how to start a model quickly from local storage. They designed a file format that is read in order, in large chunks, straight into GPU memory. For a 70B model, loading was 8.2 times faster than PyTorch and 4.7 times faster than safetensors as normally used. The lesson: loading speed depends on the reading method, not only on the disk. [Paper](https://arxiv.org/abs/2401.14351)
@end
