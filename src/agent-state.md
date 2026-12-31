group: Concepts: agents
title: Saving state and recovery
lead: An agent works for 20 minutes, and in step 17 the server restarts. How it continues, and why it must not pay the same invoice twice.
---
## The question behind this page
An agent books a business trip: flight, hotel, taxi. It has paid for the flight. Then the server restarts. When it comes back, should it start from the beginning? Then it buys a second ticket. Should it continue? Then it must know exactly what was done. How do you build this?

@html
<div id="lvUI"></div>
@end

## Write down every step {must}
A normal program keeps its state in memory. If it stops, everything is lost. For a task of 20 minutes, that is not acceptable. So after each step, we write into a database what happened. This list only grows, and nothing in it is ever changed.

```text file="The list of one task"
 1  task started        "Book a trip to Delhi, 12 to 14 January"          Priya, 10:00:00
 2  tool planned        search_flights(BLR, DEL, 2027-01-12)             10:00:04
 3  tool finished       6 flights found                                  10:00:07
 4  tool planned        book_flight(AI-804)     id = t-51-step-4         10:00:15
 5  tool finished       booked, ticket 098-2231, 7,400 rupees            10:00:21
 6  tool planned        search_hotels(Delhi, 2 nights)                   10:00:26
    --- the server restarts here ---
```
When the agent comes back, it reads this list and knows: the flight is booked, the hotel search has no result yet. So it repeats only line 6. Searching twice does no harm.

@flow How a task survives a restart. Click a box.
col: a|Queue|tasks that wait|bx|A task is a row in a database, not a running program. If nobody works on it, it simply waits.
col: b|Worker|takes one task|b|Holds the task for 60 seconds and extends this while it works. If the worker dies, the time runs out and another worker can take the task.
col: c|List of steps|in the database|r|The worker writes "planned" before an action, and "finished" after it. This order is the important part.
col: d|Tools|do the work|a|Each call carries an id. The same id is executed only once.
edge: a>b:take, b>c:write, c>d:then act, d>c_:result
@end

### Why "planned" and "finished"?
Between the two lines, the dangerous thing happens. Look at a crash at each place:

| The server stops | What the list says | What really happened | What the new worker does |
|---|---|---|---|
| Before "planned" | Nothing | Nothing | Continue normally |
| After "planned", before the action | Planned | Nothing | Send it again. This is the first time |
| **After the action, before "finished"** | Planned | **The flight is booked** | Send it again, with the same id. The airline says: "already done, ticket 098-2231" |
| After "finished" | Finished | The flight is booked | Next step |

In row 2 and row 3 the list looks the same. The worker *cannot know* which one it is. That is why the action itself must be safe to repeat.

### Who owns the task? The lock that ends by itself
"The worker holds the task for 60 seconds" sounds simple. It has a famous trap:

```text file="Two workers, one task"
10:00:00   Worker A takes task 51, until 10:01:00
10:00:50   A stops for 30 seconds. The computer cleans its memory, or the network hangs. A does not notice it
10:01:00   The time is over
10:01:01   Worker B takes task 51 and books the hotel
10:01:20   A wakes up. It believes that it still owns the task, and books the hotel too
```
Longer times make it rarer and never impossible. The solution is a **number that only grows**, given with each lock:

```text file="With a number for each owner"
A gets the task with number 7.     B gets it later with number 8.
Each write says: "task 51, number 7".
The database accepts only the highest number that it has seen. A's write with 7 is refused, because 8 was there.
```
This is called a **fencing token**. In a database, it is one more condition in the UPDATE: `WHERE task = 51 AND owner_number = 7`.

How long should the time be? I calculated it for a typical mix of steps (half of them under 40 seconds, the slowest 1% over 200):

| Holding time | Steps that take longer, so a second worker starts |
|---|---|
| 60 s | 28% |
| 120 s | 6% |
| 200 s | 1% |
| 300 s | 0.2% |

So either a long time, or a worker that says "I am still here" every 20 seconds. The second way is better: a dead worker is then noticed after one minute and not after five.

## Safe to repeat {must}
An action is safe to repeat if doing it twice has the same effect as doing it once. The technical word is **idempotent**.

| Action | Safe to repeat? | How to make it safe |
|---|---|---|
| Read an order | Yes | - |
| Set the status to "cancelled" | Yes | - |
| Add 540 rupees | **No** | An id for each payment. The payment system refuses the same id |
| Send an email | **No** | An id, and a table "already sent" |
| Call an old system without ids | **No** | First look if it already happened, then act |

```text file="The id comes from the task, not from chance"
Wrong    id = random number               after a crash, the new worker creates a new one: two payments
Right    id = task 51, step 4             after a crash, it is the same: one payment
```

@live The interviewer pushes on the id
I: The hotel system is old and knows no ids. Now what?
Y: Then I look before I act. After a crash with "planned", the worker first asks: "Is there a booking for Priya, 12 to 14 January, made in the last ten minutes?" If yes, it takes that one. If no, it books.
I: And if the hotel system needs two minutes until a booking is visible?
Y: Then I wait these two minutes after a crash, before I look. It happens rarely, so the time does not matter. And if I am still not sure, a person decides. An unclear payment must never be decided by chance.
I: Can you promise that something is done exactly once?
Y: Not for the message itself. I can send it at least once, and the receiver ignores repeats. The effect is then exactly once. Without help from the receiver, nobody can promise it.
N: "Exactly once" is a favorite trap. The right answer is: send at least once, and make the effect happen once.
@end

### Two writes that must happen together
The worker must do two things: write "finished" into its own database, and send a message to another system ("tell the taxi service"). What if it dies between them?

```text file="Both orders are wrong"
First the message, then "finished"      crash between: the message goes out twice
First "finished", then the message      crash between: the message is never sent, and nobody notices
```
The solution is called **outbox**. The worker writes "finished" *and* the message into the *same* database, in one step that happens completely or not at all. A second small program reads the table of messages, sends them, and marks them as sent. If it dies, it sends one again, with the same id, and the receiver ignores it.

You will meet this pattern everywhere where a database and a queue must agree. If you name it in an interview, you show that you know the gap between two systems.

## The model is not repeatable {must}
There is a special problem with agents. A normal program does the same thing again after a restart. A model may decide differently.

```text file="Wrong: ask the model again after a crash"
Before the crash    the model chose flight AI-804, and it was booked
After the restart   the model reads the same text and chooses flight 6E-201. Now there are two flights
```
```text file="Right: the model's decision is also in the list"
 4  model decided      book_flight(AI-804)        <- stored before anything is done
After the restart, the worker does not ask the model again. It continues with the stored decision
```
So every answer of the model is written down *before* it is used. This also saves money, because long model calls are not repeated.

### The complete table, and one crash in it
```sql file="Two tables are enough for thousands of tasks a day"
CREATE TABLE task (
  id bigint PRIMARY KEY, goal text, status text,         -- queued, running, waiting, done, failed
  version text,                                          -- prompt + program of this task
  owner_number int DEFAULT 0, owned_until timestamptz,   -- who works on it
  spent_tokens int DEFAULT 0 );
CREATE TABLE step (
  task_id bigint, nr int, kind text,                     -- model, tool, person
  planned jsonb, result jsonb, finished_at timestamptz,
  PRIMARY KEY (task_id, nr) );                           -- the same step cannot be written twice
```
```sql file="Take a task: one statement, safe for 100 workers at once"
UPDATE task SET status = 'running', owner_number = owner_number + 1, owned_until = now() + interval '60 s'
WHERE id = (SELECT id FROM task
            WHERE status = 'queued' OR (status = 'running' AND owned_until < now())
            ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED)
RETURNING id, owner_number;
```
The words `SKIP LOCKED` do the magic: if another worker is just taking this row, do not wait, take the next one. And the condition `owned_until < now()` brings back the tasks of dead workers without any extra program.

Now the crash of the airline ticket, in these tables:

```text file="After the restart"
step 4   kind=model   planned: book_flight(AI-804)     finished    -> the decision is known. Do not ask the model
step 5   kind=tool    planned: id = t-51-5             NOT finished -> it is unclear if it happened
new worker: owner_number 8.   Sends book_flight again with id t-51-5
airline:   "t-51-5 exists: ticket 098-2231"            -> write the result, step 5 is finished
step 6   goes on normally
```

## Waiting for a person, for hours {must}
"The flight costs 18,000 rupees. Your limit is 15,000. Shall I ask your manager?" The manager answers tomorrow.

The wrong way is a program that waits for 20 hours. It keeps memory, and every new release would stop it. The right way: write "waiting for approval" into the list and stop. The task is now only a row in the database. When the manager presses "yes", this is a new line in the list, and the task goes back into the queue.

```json file="The waiting task"
{
  "task": 51,
  "status": "waiting_for_approval",
  "question": "Flight AI-804 on 12 January costs 18,000 rupees. The limit is 15,000. Book it?",
  "asked": "ravi.m",
  "expires": "2026-12-31T18:00:00+05:30",
  "if_expired": "cancel"
}
```
Two details show experience. **Time runs out:** what happens if nobody answers? **The world changes:** tomorrow the flight may cost 24,000. So after the "yes", check the price again. The approval was for 18,000, not for any price.

## Undoing {must}
The flight is booked. Now no hotel is free. The trip makes no sense any more. A database could take everything back in one step. But an airline is not in our database.

So each action gets a second action that takes it back:

| Step | Take back | Possible? |
|---|---|---|
| Book flight | Cancel flight | For 24 hours free, then it costs money |
| Book taxi | Cancel taxi | Free |
| Send email to the team | Send a correction | Never completely |

@steps
1. Do the steps that are easy to take back **first**.
2. Do the step that is hard to take back **last**. Send the email only when everything is booked.
3. If a step fails and cannot be repaired, run the "take back" actions in the opposite order.
4. If taking back fails too, a person gets the case with the full list.
@end

This pattern is called a **saga**. For the trip: first *reserve* flight and hotel, which is free. Then pay for both. Then write the email.

@live The interviewer pushes on undoing
I: The agent sent a wrong price to 300 customers. Undo it.
Y: That cannot be undone. So the design must prevent it: messages to many people need a yes from a person, and the first ten go out alone. Then we wait an hour.
I: Would you let the model decide how to undo something?
Y: No. For each tool that changes something, a developer writes the undo action, or marks it as "cannot be undone". The model may choose *that* we undo. How it is done is code.
I: Two agents work for the same customer at the same time.
Y: One task per customer at a time, with a lock. And each change checks the version of the order: "cancel it if it is still version 7". If somebody else changed it, the call fails, and the agent reads the order again.
N: Three problems, three tools: prevent, prepare, and check the version.
@end

## Releasing a new version while tasks are running {extra}
On Monday, tasks are running that take three days. On Tuesday, you release a new version with other steps. What happens to the old tasks?

| Way | Good | Bad |
|---|---|---|
| Old tasks finish on the old version | Safe | Two versions run for some days |
| Old tasks change to the new version | Only one version | The list of steps may not fit the new program |

**Choice:** the version is stored with each task, and old tasks finish on the old one. Only for a dangerous mistake do we move them, and then with a test on copies of real tasks.

## Do you build this yourself? {must}
| Way | Good for | You give up |
|---|---|---|
| A table in your database and a few workers | Some thousand tasks a day, simple steps | You must write waiting, repeating and versions yourself |
| A workflow system, such as Temporal | Long tasks, waiting for days, many steps | One more system, and rules for how you write code |
| The saving function of an agent framework | A quick start | Check what it really promises after a crash between two steps |

In the interview, name one, but explain the list, the two lines and the ids. The interviewer wants to see that you understand what these systems do.

## How long may what live? {must}
A task leaves traces, and each one needs an end. Teams think about this too late:

| What | Keep | Why |
|---|---|---|
| Steps of a finished task | 30 days complete, then only the numbers | To find mistakes. After that, it is only cost and private data |
| A task that waits for a person | Until its deadline, then the action from `if_expired` | Otherwise 4,000 open questions wait for ever |
| Ids of writes that were done | Longer than any possible repetition: 7 days or more | If you delete an id after an hour, a late repetition books again |
| The sandbox of a task | Until the end, at most a day | Costs money each minute |

The third row is a real trap. Payment systems often keep an id for only 24 hours. If your task waits for a person over the weekend and then repeats a payment with the same id, the system has forgotten it. So after a long pause, look first and then act.

@live The interviewer goes for the details
I: How large is this? One million tasks a day with 20 steps?
Y: 20 million rows a day, about 2 KB each: 40 GB a day. That is possible for a normal database if I cut the table by day and delete whole days. Large results go into files, and the row has only the address.
I: Each step writes twice. 40 million writes a day. Too many?
Y: 460 a second on average, perhaps 2,000 at the peak. One good server does that. If not, I divide the tasks over several databases by their id. A task never needs data of another task, so this is easy.
I: Then why do people buy a workflow system?
Y: Not for the amount. For the things that I have not written yet: waiting for three days, repeating with pauses, versions, a screen for each task. If I need three of these four, I buy.
N: Numbers for the size, a clean way to divide, and an honest reason for buying.
@end

## What goes wrong in production {must}
@story An invented incident: the update at noon
An agent pays supplier invoices. At 12:00, a new version is released, and all workers restart. 60 tasks are between "planned" and "finished". The new workers see "planned" and pay. For 41 invoices, the first payment had already gone out. The id was created with a random number, so the bank saw two different payments. Suppliers get 41 invoices paid twice.
@end

| What you see | Likely cause | What you do |
|---|---|---|
| Something was done twice after a restart | Random ids | Ids from task and step |
| Tasks that never end | The worker died and nobody took the task | Holding time with an end, and an alarm for old tasks |
| The agent does something else after a restart | The model was asked again | Store the decision before acting |
| Approved, but at the wrong price | The world changed while waiting | Check again after the yes |
| Many workers on the same task | The holding time is too short | Extend it during long steps |

### How do you test it?
Stop the worker on purpose, at every place in the table above. In a test system, run 1,000 tasks and kill a random worker every few seconds. At the end, count: is each invoice paid exactly once? This test finds almost all of these mistakes, and very few teams have it.

## Decisions to remember {must}
| Decision | Choose | Because | Look again when |
|---|---|---|---|
| Where state lives | A list in a database | Any worker can continue | The task takes seconds only |
| Order | Write "planned", act, write "finished" | You know what is unclear after a crash | Never |
| Ids | From task and step | The same after a restart | Never |
| Model answers | Store before use | A second answer can be different | Never |
| Waiting | Stop, and wake up by an event | No program waits for days | The answer comes within seconds |

@say
"A task is a list of steps in a database, not a running program. Before each action I write what I plan, and after it what happened. If a worker dies, another one reads the list and continues. An action that was planned but not confirmed is sent again with the same id, and the receiver executes each id only once. The model's decisions are stored too, because it could decide differently the second time."
@end

### Research and sources
@refs
1. Garcia-Molina and Salem, "Sagas", SIGMOD 1987. The authors looked at database operations that take hours. They split them into small steps, each with an action that takes it back. If one step fails, the earlier ones are taken back in the opposite order. What it means for you: the problem of long agents is almost 40 years old, and the solution still works. [Paper](https://www.cs.cornell.edu/andru/cs711/2002fa/reading/sagas.pdf)
2. Temporal documentation. The system stores each step of a long process as an event and rebuilds the state from this list after a crash. What it means for you: it is a good example of the ideas on this page in a real product. [Docs](https://docs.temporal.io/)
@end

## Spot the mistake {must}
Each statement sounds right, and is easy to say under pressure. Find the problem before you open it.

@q "We save the state after each action, so nothing can happen twice."
If the server stops after the action and before saving, it happens again. You need an id that the receiver checks.
@end
@q "After a crash, the agent reads the conversation and continues."
The conversation does not say if the last payment really went out. You need the list with "planned" and "finished".
@end
@q "The manager approved it, so we book."
The approval was for a price and a time. Check both again.
@end

## Check yourself {extra}
@q Is it enough to store only the last state, and not the whole list?
For continuing, often yes. But with the list you can also answer "why did the agent do this?", repeat a run for a test, and find the step where it went wrong. The list costs little, so keep it.
@end
@q A tool runs for 30 minutes. The worker holds the task for 60 seconds. What happens?
After 60 seconds, a second worker takes the task and starts the same tool again. Either the worker extends the time every 20 seconds, or, better, the tool only returns a job id and the task waits without a worker.
@end
@q Your lock lasts 60 seconds and is extended every 20 seconds. A worker hangs for 70 seconds in the middle of a payment. What protects you?
Three things together: a second worker takes the task (the lock has ended), the payment has an id from the task and step, so the bank does it only once, and the old worker's writes are refused by its lower number. Each one alone would leave a hole.
@end
@q Why is "delete the message from the queue, then do the work" a bad order?
If the worker dies in the middle, the message is gone and the work is not done. Nobody will ever know. Confirm at the end, and make the work safe to repeat.
@end
