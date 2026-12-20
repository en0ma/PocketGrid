"""Pure task admission policy. Trusted coordinator owns state transitions."""
class Scheduler:
    def __init__(self, tasks):
        self.tasks = {}
        for task in tasks:
            key=task["id"]
            deps=task["depends"]
            if not isinstance(key,str) or not key or key in self.tasks or not isinstance(deps,list) or any(not isinstance(d,str) for d in deps):
                raise ValueError("invalid task")
            self.tasks[key]=tuple(deps)
        visited=set()
        visiting=set()
        def visit(key):
            if key in visiting or key not in self.tasks:
                raise ValueError("cyclic or missing dependency")
            if key in visited:
                return
            visiting.add(key)
            for dep in self.tasks[key]:
                visit(dep)
            visiting.remove(key)
            visited.add(key)
        for key in self.tasks:
            visit(key)

    def ready(self, states, capacity):
        if type(capacity) is not int or not 0 <= capacity <= 10:
            raise ValueError("invalid capacity")
        if set(states)-set(self.tasks) or any(v not in ("pending","active","review","verified","blocked") for v in states.values()):
            raise ValueError("invalid task state")
        for key in self.tasks:
            if states.get(key) == "verified" and any(states.get(dep)!="verified" for dep in self.tasks[key]):
                raise ValueError("inconsistent verified dependency")
        available=max(0,min(capacity,10-sum(v in ("active","review") for v in states.values())))
        return [key for key,deps in self.tasks.items() if states.get(key,"pending")=="pending" and all(states.get(dep)=="verified" for dep in deps)][:available]
