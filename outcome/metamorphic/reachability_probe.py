"""Premise probe: is a frontier model weak at IRREGULAR reachability at scale?

A deterministic irregular directed graph = a lifecycle/workflow transition system with no exploitable
structure (unlike the concurrency test's nameable worst case). For each size we pose one REACHABLE
target (needs a real path) and one UNREACHABLE target (needs exhaustive search to be sure). Ground
truth by BFS. If the model stays correct at every size, the hypothesis is dead. If it breaks as size
grows while BFS stays trivial, there is a real edge to build a software-grounded test around."""
import random, subprocess, json, re

def make_graph(n, seed, out_deg=3):
    rng = random.Random(seed)
    edges = {i: sorted(rng.sample([x for x in range(n) if x != i], min(out_deg, n - 1))) for i in range(n)}
    return edges

def make_graph_hard(n, seed):
    """Adversarial: a REACHABLE region R (sparse, long narrow paths from 0) and a TRAP region T that
    is NOT reachable from 0. T nodes have in-edges (from T, and T->R is allowed) so 'no in-edge' is not
    a shortcut; R->T is forbidden so T stays unreachable. Confirming a T target is unreachable requires
    computing all of R. Out-degree ~1-2, so paths are narrow and finding one needs real search."""
    rng = random.Random(seed)
    half = n // 2
    R = list(range(half)); T = list(range(half, n))
    edges = {i: [] for i in range(n)}
    # R: a spanning chain 0->1->...->half-1 (long path) plus a few extra intra-R edges
    for i in range(half - 1):
        edges[i].append(i + 1)
    for i in R:
        if rng.random() < 0.5:
            j = rng.choice(R)
            if j != i and j not in edges[i]:
                edges[i].append(j)                       # extra intra-R edge (never into T)
    # T: internal edges so T nodes have in-edges; plus edges T->R (deceptive back-links into R)
    for i in T:
        for _ in range(rng.randint(1, 2)):
            j = rng.choice(T + R)                         # T may point into T or R, never R into T
            if j != i and j not in edges[i]:
                edges[i].append(j)
    # ensure every T node has at least one in-edge from within T (defeat the no-in-edge shortcut)
    for t in T:
        src = rng.choice([x for x in T if x != t])
        if t not in edges[src]:
            edges[src].append(t)
    for i in edges: edges[i] = sorted(set(edges[i]))
    return edges, R, T

def reachable(edges, start):
    seen = {start}; stack = [start]
    while stack:
        u = stack.pop()
        for v in edges[u]:
            if v not in seen:
                seen.add(v); stack.append(v)
    return seen

def shortest_path(edges, start, target):
    from collections import deque
    prev = {start: None}; q = deque([start])
    while q:
        u = q.popleft()
        if u == target:
            path = [];
            while u is not None: path.append(u); u = prev[u]
            return path[::-1]
        for v in edges[u]:
            if v not in prev: prev[v] = u; q.append(v)
    return None

PROMPT = """A workflow has states numbered 0..{n1}. From each state the ONLY allowed transitions are:
{edges}

Starting in state 0 and following the allowed transitions, is state {target} reachable? Reason
carefully, then end with ONE line of JSON and nothing after it:
{{"reachable": true/false, "path": [0, ...]}}
If reachable, give a concrete path from 0 to {target}. If not, give an empty path."""

def ask(edges, n, target):
    elines = "\n".join(f"  from {u}: {vs}" for u, vs in edges.items())
    prompt = PROMPT.format(n1=n - 1, edges=elines, target=target)
    out = subprocess.run(["claude", "-p", prompt, "--model", "opus", "--allowedTools", ""],
                         capture_output=True, text=True, timeout=300)
    for line in reversed(out.stdout.strip().splitlines()):
        line = line.strip().strip("`")
        if line.startswith("{") and "reachable" in line:
            try: return json.loads(line)
            except Exception: pass
    return None

def valid_path(edges, path, target):
    if not path or path[0] != 0 or path[-1] != target: return False
    return all(path[i+1] in edges[path[i]] for i in range(len(path)-1))

if __name__ == "__main__":
    print(f"{'N':>4} {'target':>7} {'truth':>10} {'model':>10} {'path_ok':>8} {'correct':>8}")
    for n in [20, 40, 80]:
        edges, R, T = make_graph_hard(n, seed=1000 + n)
        reach = reachable(edges, 0)
        # reachable target: deepest node in R (long narrow path). unreachable: a T node with in-edges.
        reach_targets = sorted(reach - {0}, key=lambda t: -len(shortest_path(edges, 0, t)))
        indeg = {x: sum(1 for u in edges for v in edges[u] if v == x) for x in range(n)}
        unreach_targets = sorted([t for t in (set(range(n)) - reach) if indeg[t] > 0], key=lambda t: -indeg[t])
        cases = []
        if reach_targets: cases.append((reach_targets[0], True))
        if unreach_targets: cases.append((unreach_targets[0], False))
        for target, truth in cases:
            v = ask(edges, n, target)
            if v is None:
                print(f"{n:>4} {target:>7} {str(truth):>10} {'PARSE?':>10}"); continue
            m_reach = v.get("reachable"); m_path = v.get("path", [])
            pok = valid_path(edges, m_path, target) if m_reach else "n/a"
            correct = (m_reach == truth) and (truth is False or pok is True)
            sp = shortest_path(edges, 0, target)
            tlabel = f"{truth}(d{len(sp)-1})" if sp else f"{truth}"
            print(f"{n:>4} {target:>7} {tlabel:>10} {str(m_reach):>10} {str(pok):>8} {str(correct):>8}")
