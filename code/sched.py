from dataclasses import dataclass, field

@dataclass
class Job:
    id: str; team: str; gpus: int; priority: int; submitted: int
    can_preempt: bool = True
    placed: dict = field(default_factory=dict)      # node -> GPUs taken

class Scheduler:
    def __init__(self, nodes, quota):
        self.free, self.quota = dict(nodes), quota
        self.queue, self.running = [], []

    def used(self, team): return sum(j.gpus for j in self.running if j.team == team)
    def share(self, team): return self.used(team) / self.quota[team]

    def place(self, job, free):
        """All GPUs or nothing. Best fit: use the fullest node that still fits."""
        if job.gpus < 8:
            fits = [n for n in free if free[n] >= job.gpus]
            return {min(fits, key=lambda n: (free[n], n)): job.gpus} if fits else None
        whole = [n for n in sorted(free) if free[n] == 8][: job.gpus // 8]
        return {n: 8 for n in whole} if len(whole) == job.gpus // 8 else None

    def start(self, job, plan):
        for n, g in plan.items(): self.free[n] -= g
        job.placed = plan; self.running.append(job); self.queue.remove(job)
        print(f"  start   {job.id:9} {job.team:9} {job.gpus:3} GPUs on {sorted(plan)}")

    def victims(self, job):
        """Only a team inside its quota may preempt, and only from teams above theirs."""
        if self.used(job.team) + job.gpus > self.quota[job.team]: return None
        free, chosen, used = dict(self.free), [], {t: self.used(t) for t in self.quota}
        for v in sorted(self.running, key=lambda j: (j.priority, -j.submitted)):   # cheapest first
            if not v.can_preempt or used[v.team] <= self.quota[v.team]: continue
            for n, g in v.placed.items(): free[n] += g
            used[v.team] -= v.gpus; chosen.append(v)
            if self.place(job, free): return chosen
        return None

    def tick(self):
        # highest priority first, then the team furthest below its quota, then oldest
        for job in sorted(self.queue, key=lambda j: (-j.priority, self.share(j.team), j.submitted)):
            plan = self.place(job, self.free)
            if not plan and (vs := self.victims(job)):
                for v in vs:
                    for n, g in v.placed.items(): self.free[n] += g
                    v.placed = {}; self.running.remove(v); self.queue.append(v)
                    print(f"  preempt {v.id:9} {v.team:9} {v.gpus:3} GPUs returned to {job.team}")
                plan = self.place(job, self.free)
            if plan: self.start(job, plan)
            else: print(f"  wait    {job.id:9} {job.team:9} {job.gpus:3} GPUs")

s = Scheduler({f"n{i}": 8 for i in range(4)}, {"research": 16, "video": 16})
print("t=0  video fills the idle cluster")
s.queue += [Job(f"video-{i}", "video", 8, 1, i) for i in range(4)]; s.tick()
print("t=1  research asks for its 16 GPUs back")
s.queue += [Job("train-1", "research", 16, 1, 10)]; s.tick()
print("t=2  research wants 8 more than its quota")
s.queue += [Job("train-2", "research", 8, 1, 11)]; s.tick()
print("     shares:", {t: f"{s.share(t):.0%}" for t in s.quota})
