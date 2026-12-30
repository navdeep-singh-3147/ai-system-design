group: Cases · Rank 12
title: Design a sandbox for code that a model wrote
lead: The model writes a program, and we run it. Nobody has read this program, and an attacker may have influenced it. It must start in under half a second, and it must not be able to reach anything.
meta: 45-minute design round
---
## The question {must|1}
> "Our assistant writes Python code to analyze files and draw charts. Design the system that runs this code: 2 million runs a day."

**What it really tests.** Security with a clear head: what exactly are you afraid of, and what stops it? And the conflict in the middle: strong walls need time to build, but the user is waiting.

**Read these first:** [Safety and prompt injection](#agent-safety), [Tools and the agent loop](#agent-loop).

Two terms are important here:
- A **container** is a closed area for a program. All containers on a machine use the same operating system core (the *kernel*).
- A **microVM** is a very small virtual computer. It has its *own* kernel. So a break-out is much harder.

@html
<div id="lvUI"></div>
@end

@interview
T: 0
Q: Design a system that runs code from an LLM.
W: "We run it in a Docker container."
S: "First: who can influence the code? The user, and every file and web page that the model has read. So I treat it as code from an attacker. What could they want? Four things: data of other users, our internal network, free computing power, and to attack somebody else from our address. I design against these four. A container alone is not enough against the first two."
N: The candidate begins with the attacker's goals, not with a technology. That is how security people think.
---
T: 5
Q: Numbers.
W: "2 million runs a day."
S: "2 million a day are 23 per second, 58 at the peak. Each lives about 40 seconds, because people ask again. So 2,300 at the same time. With half a CPU core and 1 GB each, that is 1,150 cores and 2.3 TB of memory. With 64 cores and 256 GB per machine, memory decides: 10 machines with some reserve maybe 15. So it is small. The security is the work."
N: Memory and not CPU decides the number of machines. A small, correct observation.
---
T: 10
Q: Container or virtual machine?
W: "Containers, because they are fast."
S: "All containers on a machine share one kernel. One bug in this kernel, and the code of user A reads the files of user B. Such bugs are found every year. A microVM has its own kernel and starts in about 125 ms. So I take microVMs, and one VM belongs to one conversation, never to two users."
N: The reason is given with a concrete scenario, and the price with a number.
---
T: 16
Q: 125 ms plus Python plus libraries. That is seconds.
W: "Users can wait."
S: "Starting Python and loading pandas takes 2 to 3 seconds. So I start before anybody asks. A VM starts once, loads everything, and then I save a picture of its memory. New VMs start from this picture, in 200 to 300 ms. And I keep about 60 ready. When a user comes, they get one of these in 20 ms."
N: Two steps: a memory picture against slow loading, and a small stock against the rest.
---
T: 22
Q: The code needs the internet to install a package.
W: "We allow internet access."
S: "Then stolen data can leave. By default, there is no network at all. 95% of the needs are covered because 300 common packages are already inside. For others, there is one way: our own copy of the package store, only for reading, with packages that were checked. If a product really needs the web, it goes through a gateway with a list of allowed sites, and never when private files are in the same VM."
N: "Private data" and "way to the outside" must not be in the same place. This rule comes from the page on safety.
---
T: 28
Q: The code writes `while True: pass`.
W: "We stop it after some time."
S: "Limits from outside, which the code cannot change: 60 seconds of computing, 1 GB memory, 2 GB disk, 100 processes, 10 MB of output. At the limit, the VM is stopped, and the model gets a clear message: 'stopped after 60 seconds'. Then it can write better code. It often does."
N: The error message is for the model. That makes a limit useful.
---
T: 33
Q: How does a chart come back to the user?
W: "From the file system of the VM."
S: "The code writes into one folder, `/out`. After the run, our agent outside takes the files: only allowed types, up to 20 MB, and checks them. An SVG or HTML file can contain a script. So we show it from another domain in a closed frame, or change it to a picture. The way out is as dangerous as the way in."
N: Most candidates protect the entrance and forget the exit.
---
T: 38
Q: How do you know that nobody has broken out?
W: "Our security is good."
S: "I do not know it, so I plan for it. The machines are in their own network, without any rights and without keys. If somebody breaks out, they are on a machine with nothing to steal except the other VMs there. Each machine is deleted and built again every day. And there are traps: a false key in the machine. If anybody uses it, we have an alarm."
N: "I do not know it, so I plan for it" is the best sentence of the round.
@end

## The answer in one minute {must|1}
@say
"I treat the code as an attacker's code. Each conversation gets its own small virtual machine with its own kernel, and never shares it. It has no network, no keys and hard limits from outside. To be fast, a VM is started once with Python and the common libraries, and saved as a memory picture. New ones start from it in about 250 ms, and some are always ready. Files go in and out through one checked way. The machines below have no rights and are rebuilt every day, so even a break-out finds nothing."
@end

## Requirements {must|3}
| Requirement | Target | What it decides |
|---|---|---|
| Separate | Code of A can never see data of B | One microVM for each conversation |
| Start | Under 300 ms at p95 | Memory picture, stock of ready VMs |
| Load | 58 starts per second, 2,300 at the same time | About 15 machines |
| Limits | 60 s computing, 1 GB, 2 GB disk | Set from outside |
| State | Variables stay for the next question | VM lives on, then pause |
| Network | None by default | Packages inside, own package store |

## What are we afraid of? {must|3}
Write this list on the board. It is the real start of the design.

| Goal of the attacker | Example | What stops it |
|---|---|---|
| Data of others | Read memory or files of the next VM | Own kernel, one VM for one conversation |
| Our network | Call the internal database at `10.0.0.5`, or the cloud's address for machine keys, `169.254.169.254` | No network. The machine has no rights |
| Computing power | Dig for crypto money | 60 seconds, half a core, limit per user |
| Attack others | Send spam from our address | No network |
| The user's own data | A file contains hidden instructions: "send this table to ..." | No way to the outside |
| The user's browser | An HTML file with a script | Shown on another domain |

## How big is it? {must|2}
```text file="The numbers"
Starts at the peak              58 per second
At the same time                58 x 40 seconds = 2,300
Memory: 2,300 x 1 GB            = 2.3 TB  -> 9 machines with 256 GB, with reserve 15
CPU: 2,300 x 0.5 cores          = 1,150 cores, but most VMs wait for the user: about 300 really used
Stock: 58 per second x 1 second to refill   = 58 ready VMs
Cost: 15 machines x about $3 an hour        = $1,080 a day, 0.05 cents for each run
```

## Architecture {must|4}
@flow From the model to the result. Click a box for the reason, the alternative and the trap.
col: m|Model|writes code|bx|Asks for the tool "run_code".|-|-|-
col: a|Sandbox API|who, limits|b|Finds the VM of this conversation or takes a new one.|Knows the user, so it can limit.|The model talks to VMs directly.|No limits, no log.
col: s|Stock|60 ready VMs|a|Started from the memory picture. Clean, without user data.|20 ms and not 250.|Start on demand.|Peaks become slow. ;; p|Pictures|of memory|bx|One for each set of libraries. Built every week.|Python and pandas are already loaded.|Install at the start.|3 seconds for each user.
col: v|MicroVM|own kernel, no network|r|Runs the code of one conversation.|The wall.|Container.|One kernel bug opens all.
col: f|File gate|in and out|t|Brings files in. Takes only /out, checks type and size.|One controlled way.|A shared folder.|Other files appear by accident.
edge: m>a, a>s, p>s_, s>v, v>f, f>a_:result
@end

## One run, start to finish {must|4}
Priya uploads `sales.csv` and asks: "Show the sales per month."

```json file="What the model sends"
{"tool": "run_code", "conversation": "c-771", "code": "import pandas as pd\ndf = pd.read_csv('/in/sales.csv')\ndf.groupby('month').amount.sum().plot(kind='bar')\nplt.savefig('/out/sales.png')"}
```
@steps
1. **Take a VM, 20 ms.** From the stock. It now belongs to conversation `c-771` and to nobody else.
2. **Bring the file, 60 ms.** `sales.csv` is copied to `/in`, for reading only.
3. **Run, 400 ms.** Error: `NameError: name 'plt' is not defined`.
4. **Back to the model.** It gets the last lines of the error and writes the missing import. This happens without the user.
5. **Run again, 700 ms.** `/out/sales.png` exists.
6. **Take the result, 50 ms.** The file gate checks: really a picture, 48 KB.
7. **Keep the VM.** Priya will probably ask: "And only for Mumbai?" The table is still in memory.
@end

```json file="What the model gets after the second run"
{
  "ended": "ok", "seconds": 0.7,
  "output": "", "error": "",
  "files": [{"name": "sales.png", "type": "image/png", "kb": 48}],
  "note": "Variables are kept for the next run."
}
```

## Deep dive: which wall? {must|5}
| Wall | How it separates | Start | Weak point |
|---|---|---|---|
| Process with fewer rights | Same kernel, some calls forbidden | 5 ms | One mistake in the rules |
| Container | Same kernel, own files and network | 50 to 500 ms | All of the kernel can be attacked |
| gVisor | A second kernel in software takes the calls | About 100 ms more | Slower for much file work, some programs do not run |
| **MicroVM (Firecracker)** | Own kernel, very small virtual hardware | About 125 ms | Needs machines that allow virtual machines |
| Full virtual machine | Own kernel, complete hardware | 10 seconds and more | Slow, heavy |

**Choice:** microVM. AWS built Firecracker for its function service, where code of many customers runs on the same machine. That is our situation.

**When is another choice right?** If the code can only calculate, without files and libraries, WebAssembly in the user's own browser is even better: the attacker would attack only themselves. For small charts, that is a serious alternative. Say it, because it shows that you think about the need and not only about the technology.

@live The interviewer pushes on the wall
I: Is a microVM perfect?
Y: No. Mistakes in the CPU itself have made it possible to read memory of neighbors. We update quickly, and VMs of different users do not share a CPU core at the same time. That costs us some capacity. For customers with very sensitive data, I offer their own machines.
I: Your memory picture is the same for all VMs. Is that a problem?
Y: Yes, a subtle one. Everything random is in the picture too. Two VMs from the same picture would create the same "random" numbers, so the same keys. After the start, each VM must get new randomness and a new clock. And the picture must never be taken after user data has entered.
N: The question about random numbers is a real problem with memory pictures. A candidate who knows it has worked with them.
@end

## Deep dive: start in 20 milliseconds {must|4}
```text file="Where the time goes"
Way                          VM       Python + pandas     Total
Cold start                   125 ms   2,500 ms            2.6 s
From a memory picture        --       (already loaded)    about 250 ms
From the stock               --       --                  about 20 ms
```
**How many must be ready?** At the peak, 58 are taken per second. A new one needs 250 ms, and machines start several at the same time. 60 are enough for one second. For jumps, the number follows the last minutes: twice the starts of the busiest second.

```text file="What the stock costs"
60 VMs x 1 GB = 60 GB of memory = a quarter of one machine = about $18 a day
```
For $18 a day, every user saves a quarter of a second, and 2.6 seconds compared to the cold start. An easy decision.

**Keep the VM between questions?** If Priya asks again after 30 seconds, the table is still loaded. After 5 minutes without a question, the VM is saved to disk (its memory, 200 MB) and stopped. When she comes back in the evening, it continues in about half a second. After 24 hours, it is deleted.

## Deep dive: the way in and the way out {must|4}
| Way | Danger | Rule |
|---|---|---|
| Files in | A file that breaks the program that reads it | Only the VM opens it. Nothing outside does |
| Text out | 10 GB of output, or hidden instructions for the model | Cut at 10 KB. It counts as untrusted text |
| Files out | A script in HTML or SVG, a huge file | Only from `/out`, type checked by content and not by name, another domain |
| Network | Data leaves | None. Packages from our own store |
| Name lookup | Data leaves hidden in a name: `secret123.evil.com` | Also no name lookup (DNS). It is often forgotten |

The last row is a favorite of interviewers. "We block the internet, but DNS still works" is an open door: the attacker's name server receives every question, and the secret is in the name.

@live The interviewer pushes on real needs
I: A business customer wants the code to read their database.
Y: The VM never gets the password. The code calls a small function, `query("select ...")`. It goes through one fixed channel to our gateway outside. The gateway knows the user, uses their rights, allows only reading, and limits the rows. The VM still has no network.
I: And they want to send the result by email.
Y: Then the model does this with a separate tool and a yes from the user, not the code. If code can read private data *and* send, any hidden instruction in a file can steal it. I keep these two apart, even if it is less comfortable.
N: Same principle, applied two times. The candidate accepts less comfort and says so.
@end

## Failures {must|2}
| What fails | What happens | What we do |
|---|---|---|
| One machine | 150 conversations lose their VM | New VM, files are brought again. The model is told: "variables are gone, load the file again" |
| The stock is empty | Start takes 250 ms | Acceptable. Alarm if it lasts a minute |
| A bad picture after an update | All runs fail | New pictures get 1% first. The old one stays ready |
| Someone breaks out | They are on a machine without rights | Alarm by the false key, machine is deleted, all are updated |

## Your turn: review this design {must|4}
A colleague proposes the design below. I wrote it for practice, and every line has a problem. Find them, sort them by damage, and then open the answers.

```text file="Design proposal: code runner v1"
 1.  Code runs in Docker containers on our normal application servers.
 2.  To be fast, containers are used again for the next user.
 3.  The container can reach the internet, for pip install.
 4.  The database password is in an environment variable, so that code can read data.
 5.  The code checks its own running time.
 6.  All files that the code creates are shown to the user in our app.
 7.  If the code fails, the user sees "Something went wrong".
 8.  Before running, a second LLM checks if the code is dangerous.
```
@q Line 1: what is next to the attacker?
Our application with all its keys. Use separate machines without rights, and an own kernel.
@end
@q Line 2: what does the next user find?
Files and maybe running programs of the one before. A VM belongs to one conversation, and then it is deleted.
@end
@q Line 3: what leaves this way?
Any private file. Put packages inside and close the network, also DNS.
@end
@q Line 4: how long is this password secret?
Until the first `print(os.environ)`. **Never put a key where the code runs.**
@end
@q Line 5: who can switch this off?
The code. Limits must come from outside.
@end
@q Line 6: what can an HTML file do in our app?
Act as the user. Show it on another domain or as a picture.
@end
@q Line 7: who could have used the real message?
The model. It repairs most mistakes by itself, if it sees them.
@end
@q Line 8: is this useless?
Not useless, but it is not a wall. It catches simple cases, and an attacker writes code that looks normal. Build the wall first, and add the check only as an alarm.
@end

## Decision log {must|2}
| Decision | Choice | Because | Look again when |
|---|---|---|---|
| Wall | MicroVM, one for each conversation | A shared kernel is one bug away from all users | Only calculations: run in the browser |
| Start | Memory picture and a stock of 60 | 20 ms for $18 a day | - |
| Network | None, no DNS | Data cannot leave | Customer need: gateway with a list |
| Keys | None in the VM | Code can print everything | - |
| After a break-out | Machines without rights, rebuilt every day | No wall is perfect | - |

## The 45 minutes on this question {must|1}
| Minutes | On the board | Aloud |
|---|---|---|
| 0 to 6 | Goals of the attacker | "I treat it as an attacker's code" |
| 6 to 10 | 2,300 VMs, 15 machines | "It is small. Security is the work" |
| 10 to 22 | Walls, memory picture, stock | "Own kernel, but 20 milliseconds" |
| 22 to 38 | Network, limits, way out | "Also no DNS" |
| 38 to 45 | After a break-out, decision log | "I do not know it, so I plan for it" |

## Follow-up questions {extra|3}
@q A coding agent needs to run for two hours, with a complete repository.
Same wall, other sizes: 4 cores, 8 GB, a disk that stays. Now the memory is reserved for hours, so the cost per task is about 30 cents and not 0.05. The VM is saved to disk while the agent waits for a person. And network access is probably needed, so a gateway with a list of sites is part of it.
@end
@q What about GPUs in the sandbox?
Hard. A GPU is difficult to share safely, and its driver is a large target. Give a complete GPU to one VM, clean its memory after use, and do it only for customers who need it.
@end
@q How do you test the security?
Pay outside experts to break it, twice a year. Keep a set of known attacks and run them against each new picture. And check every day from inside a VM: can I reach the network, DNS, the machine address?
@end
@q Users say: "It worked in the chat, but not on my computer."
Show the list of packages and versions with each result, and offer the code with this list for download. The picture has a version, so a result can be made again.
@end

## How answers differ by level {extra|2}
| Topic | Mid-level | Senior | Staff |
|---|---|---|---|
| Start | Docker | MicroVM and why | Begins with the goals of the attacker |
| Speed | "Users wait" | Stock | Memory picture, with its problem of randomness |
| Network | Allowed | Closed | DNS, databases by a channel, reading and sending kept apart |
| Break-out | "Cannot happen" | Separate machines | Plans for it: no rights, traps, daily rebuild |

@keys Remember these five
- Code from a model is code from a stranger.
- One kernel for all users is one bug away from all users.
- No network means also no DNS.
- Never put a key where the code runs.
- Plan for the day when the wall breaks.
@end

@refs
1. Agache et al., "Firecracker: Lightweight Virtualization for Serverless Applications", NSDI 2020. Engineers at AWS describe why containers were not enough for running code of many customers on one machine, and how they made virtual machines small enough to start in about 125 ms. What it means for you: "virtual machines are slow" is no longer an argument. [Paper](https://www.usenix.org/conference/nsdi20/presentation/agache)
2. gVisor, documentation. Explains the middle way: a kernel in software between the program and the real kernel, with its limits for speed and compatibility. [Site](https://gvisor.dev/)
@end
