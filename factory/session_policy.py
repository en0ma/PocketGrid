"""Pure scheduling policy; process supervision and durable publishing are separate."""
from dataclasses import dataclass
from math import isfinite

@dataclass(frozen=True)
class SessionPolicy:
    duration: int = 7200
    checkpoint_interval: int = 600
    shutdown_reserve: int = 900
    max_agents: int = 10

    def __post_init__(self):
        values = (self.duration, self.checkpoint_interval, self.shutdown_reserve, self.max_agents)
        if any(type(v) is not int or v <= 0 for v in values):
            raise ValueError("positive integer policy required")
        if self.shutdown_reserve >= self.duration or self.checkpoint_interval >= self.duration:
            raise ValueError("invalid timing")
        if self.max_agents > 10 or self.duration > 7200:
            raise ValueError("configured ceiling exceeded")

    def decide(self, elapsed, last_checkpoint, active_agents, budget_stopped=False, stop_requested=False):
        if not all(type(v) in (int,float) and isfinite(v) for v in (elapsed,last_checkpoint)):
            raise ValueError("invalid monotonic clock")
        if not 0 <= last_checkpoint <= elapsed or type(active_agents) is not int or active_agents < 0:
            raise ValueError("invalid session state")
        if elapsed >= self.duration:
            return {"phase":"stop","admit":0,"checkpoint":True}
        draining = budget_stopped or stop_requested or elapsed >= self.duration-self.shutdown_reserve or active_agents > self.max_agents
        if draining:
            return {"phase":"drain","admit":0,"checkpoint":True}
        return {"phase":"run","admit":self.max_agents-active_agents,"checkpoint":elapsed-last_checkpoint >= self.checkpoint_interval}
