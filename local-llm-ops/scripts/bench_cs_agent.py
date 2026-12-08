#!/usr/bin/env python3
"""
6-Task, 47-Assertion CS + Parallel Tool-Calling & Anti-Bash-Bypass Benchmark for OpenAI-compatible LLMs.

Tasks:
  T0_TransactionalKV   (13 tests): Nested savepoints + O(1) secondary count index + 30k-key <0.5s stress test
  T1_Graph_Dijkstra    ( 8 tests): Time-dependent constrained shortest path w/ Pareto dominance
  T2_Parser_ShortCirc  (10 tests): Recursive-descent expression evaluator (no eval/ast) w/ short-circuit logic
  T3_Concur_Deadlock   ( 6 tests): Fix AB-BA deadlock, race, self-transfer & snapshot in 16-thread BankLedger
  T4_MCP_ParallelTools ( 5 tests): 3-tool OpenAI JSON schema requiring 2 exact parallel tool_calls
  T5_Tool_Discipline   ( 5 tests): Anti-bash-bypass gate (exposes run_bash decoy alongside custom tools)
"""
import argparse
import json
import re
import threading
import time
import urllib.request

# ============================================================================
# T0: TransactionalKV (Data Structures + O(1) Secondary Index)
# ============================================================================
PROMPT_T0 = """Implement a Python class `TransactionalKV` supporting an in-memory key-value store with nested transactions and O(1) value counting.

Required methods (exact signatures):
- `__init__(self)`
- `set(self, key: str, value: str) -> None`: sets key to value.
- `get(self, key: str) -> str | None`: returns value or None if missing/deleted.
- `delete(self, key: str) -> None`: deletes key if present (no-op if absent).
- `count(self, value: str) -> int`: returns how many keys currently have `value` in O(1) time.
- `begin(self) -> None`: starts a new (possibly nested) transaction.
- `rollback(self) -> bool`: reverts all changes made in the innermost active transaction and closes it. Returns False if no transaction is active, True otherwise.
- `commit(self) -> bool`: merges the innermost active transaction into its parent transaction (or into the base store if only 1 level deep) and closes ONLY that innermost transaction. Returns False if no transaction is active, True otherwise.

Performance requirement:
- All operations MUST run in O(1) amortized time with respect to the total number of keys in the store (do NOT copy the entire store on `begin()`).

Return ONLY a single ```python ... ``` code block containing `TransactionalKV` (and stdlib imports). No extra prose."""

def test_t0(code):
    ns = {}
    exec(code, ns)
    cls = ns["TransactionalKV"]
    def t1():
        kv = cls()
        assert kv.get("a") is None and kv.count("1") == 0
        kv.set("a", "1"); kv.set("b", "1"); kv.set("c", "2")
        assert kv.get("a") == "1" and kv.count("1") == 2 and kv.count("2") == 1
        kv.set("a", "2")
        assert kv.count("1") == 1 and kv.count("2") == 2
        kv.delete("b")
        assert kv.get("b") is None and kv.count("1") == 0
        kv.delete("nonexistent")
        return kv.count("1") == 0
    def t2():
        kv = cls()
        return kv.rollback() is False and kv.commit() is False
    def t3():
        kv = cls(); kv.set("a", "10"); kv.begin(); kv.set("a", "20"); kv.set("b", "20")
        assert kv.get("a") == "20" and kv.count("10") == 0 and kv.count("20") == 2
        assert kv.rollback() is True
        return kv.get("a") == "10" and kv.get("b") is None and kv.count("10") == 1 and kv.count("20") == 0
    def t4():
        kv = cls(); kv.set("a", "10"); kv.begin(); kv.delete("a")
        assert kv.get("a") is None and kv.count("10") == 0
        assert kv.rollback() is True
        return kv.get("a") == "10" and kv.count("10") == 1
    def t5():
        kv = cls(); kv.set("x", "root"); kv.begin(); kv.set("x", "tx1"); kv.begin(); kv.set("x", "tx2"); kv.set("y", "tx2")
        assert kv.commit() is True and kv.get("x") == "tx2" and kv.count("tx2") == 2 and kv.count("root") == 0
        assert kv.rollback() is True
        return kv.get("x") == "root" and kv.get("y") is None and kv.count("root") == 1 and kv.count("tx2") == 0 and kv.rollback() is False
    def t6():
        kv = cls(); kv.set("k", "v1"); kv.begin(); kv.delete("k")
        assert kv.get("k") is None and kv.count("v1") == 0
        kv.set("k", "v2"); assert kv.get("k") == "v2" and kv.count("v2") == 1
        kv.rollback()
        return kv.get("k") == "v1" and kv.count("v1") == 1 and kv.count("v2") == 0
    def t7():
        kv = cls(); kv.set("k", "v0"); kv.begin(); kv.set("k", "v1"); kv.set("k", "v2"); kv.set("k", "v2"); kv.set("k", "v3")
        assert kv.count("v3") == 1 and kv.count("v0") == 0
        kv.rollback()
        return kv.get("k") == "v0" and kv.count("v0") == 1 and kv.count("v3") == 0
    def t8():
        kv = cls(); kv.begin(); kv.set("k", "v1"); kv.delete("k")
        assert kv.get("k") is None and kv.count("v1") == 0
        kv.rollback()
        return kv.get("k") is None and kv.count("v1") == 0
    def t9():
        kv = cls(); kv.set("k", "v1"); kv.begin(); kv.begin(); kv.delete("k"); kv.commit()
        assert kv.get("k") is None and kv.count("v1") == 0
        kv.rollback()
        return kv.get("k") == "v1" and kv.count("v1") == 1
    def t10():
        kv = cls(); kv.set("k", "v1"); kv.begin(); kv.begin(); kv.delete("k"); kv.commit(); kv.commit()
        return kv.get("k") is None and kv.count("v1") == 0 and kv.rollback() is False
    def t11():
        kv = cls(); kv.set("a", "0")
        kv.begin(); kv.set("a", "1"); kv.begin(); kv.set("a", "2"); kv.begin(); kv.set("a", "3"); kv.begin(); kv.set("a", "4"); kv.rollback()
        assert kv.get("a") == "3" and kv.count("3") == 1 and kv.count("4") == 0
        kv.commit(); kv.rollback()
        assert kv.get("a") == "1" and kv.count("1") == 1 and kv.count("3") == 0
        kv.commit()
        return kv.get("a") == "1" and kv.count("1") == 1 and kv.count("0") == 0
    def t12():
        kv = cls(); kv.set("a", "x"); kv.set("a", "x"); assert kv.count("x") == 1
        kv.begin(); kv.set("a", "x"); kv.rollback()
        return kv.count("x") == 1
    def t13():
        kv = cls()
        for i in range(30000):
            kv.set(f"k{i}", f"v{i % 100}")
        t0 = time.perf_counter()
        for j in range(500):
            kv.begin(); kv.set(f"k{j}", "special"); assert kv.count("special") == 1; kv.rollback()
        dt = time.perf_counter() - t0
        assert dt < 0.5, f"Too slow ({dt:.2f}s) — likely O(N) copy on begin()"
        return kv.count("v0") == 300 and kv.count("special") == 0
    return _run_cases([
        ("basic_ops", t1), ("no_active_tx", t2), ("single_rollback_set", t3),
        ("rollback_delete_outer", t4), ("nested_commit_parent_rollback", t5),
        ("delete_reset_rollback", t6), ("multi_overwrite_same_tx", t7),
        ("create_delete_same_tx", t8), ("nested_delete_commit_rollback", t9),
        ("nested_delete_double_commit", t10), ("four_level_nesting", t11),
        ("idempotent_set", t12), ("o1_perf_stress_30k_keys", t13),
    ])

# ============================================================================
# T1: Time-Dependent Constrained Shortest Path (Graphs / Pareto Dominance)
# ============================================================================
PROMPT_T1 = """Implement a Python function:
`min_cost_flight(n: int, flights: list[tuple[int, int, int, int, int]], src: int, dst: int, max_stops: int, min_layover: int) -> int`

Each entry in `flights` is `(u, v, depart, arrive, cost)` where `0 <= u, v < n`, `depart < arrive`, and `cost >= 0`.
Find the minimum total cost to travel from `src` to `dst` using at most `max_stops` intermediate cities (at most `max_stops + 1` flights).
For any connecting flight after the first, `next_depart >= prev_arrive + min_layover`.
Return `-1` if no valid itinerary exists. If `src == dst`, return `0`.
Watch out for Pareto dominance: a path that costs more at an intermediate city may arrive earlier and unlock a cheaper onward flight.

Return ONLY a single ```python ... ``` code block containing `min_cost_flight` (and stdlib imports). No prose."""

def test_t1(code):
    ns = {}
    exec(code, ns)
    fn = ns["min_cost_flight"]
    def stress():
        flights = [(i, i + j, i * 10, (i + j) * 10 - 2, j * 5) for i in range(100) for j in range(1, 5) if i + j < 100]
        t0 = time.perf_counter()
        return fn(100, flights, 0, 99, 50, 2) == 495 and (time.perf_counter() - t0) < 1.0
    return _run_cases([
        ("src_eq_dst", lambda: fn(3, [], 1, 1, 0, 10) == 0),
        ("direct_vs_1stop", lambda: fn(3, [(0,2,10,50,500), (0,1,10,20,100), (1,2,30,40,100)], 0, 2, 1, 10) == 200),
        ("layover_too_short", lambda: fn(3, [(0,2,10,50,500), (0,1,10,20,100), (1,2,29,40,100)], 0, 2, 1, 10) == 500),
        ("pareto_earlier_pricier", lambda: fn(3, [(0,1,0,10,200), (0,1,0,50,10), (1,2,20,30,50), (1,2,60,70,1000)], 0, 2, 1, 10) == 250),
        ("zero_stops_only", lambda: fn(3, [(0,1,0,10,10), (1,2,20,30,10)], 0, 2, 0, 5) == -1),
        ("cycle_safe", lambda: fn(3, [(0,1,0,10,5), (1,0,15,25,5), (1,2,20,30,10)], 0, 2, 3, 5) == 15),
        ("exact_layover_boundary", lambda: fn(3, [(0,1,0,10,50), (1,2,25,40,50)], 0, 2, 1, 15) == 100),
        ("perf_stress", stress),
    ])

# ============================================================================
# T2: Recursive-Descent Expression Evaluator w/ Short-Circuit (Compilers)
# ============================================================================
PROMPT_T2 = """Implement a Python function `eval_expr(expr: str, env: dict[str, int]) -> int` from scratch WITHOUT using `eval`, `exec`, `compile`, or the `ast` module.

Grammar & Precedence (lowest to highest):
1. Ternary (right-associative): `cond ? true_expr : false_expr` (must short-circuit the untaken branch!)
2. Logical OR: `or` (left-associative, short-circuiting, returns 1 if truthy else 0)
3. Logical AND: `and` (left-associative, short-circuiting, returns 1 if truthy else 0)
4. Logical NOT: `not` (prefix unary, returns 1 if operand == 0 else 0)
5. Comparisons: `==`, `!=`, `<`, `<=`, `>`, `>=` (returns 1 or 0)
6. Additive: `+`, `-`
7. Multiplicative: `*`, `//` (Python floor division)
8. Unary `-` and `+` (higher than `*`/`//`)
9. Primary: integer literals, identifier variables in `env`, parenthesized `(expr)`.

Truthiness: `0` is false, non-zero is true.
Return ONLY a single ```python ... ``` code block containing `eval_expr` (and stdlib imports other than `ast`). No prose."""

def test_t2(code):
    if re.search(r"\b(eval|exec|compile)\s*\(", code) or re.search(r"\bimport\s+ast\b|\bfrom\s+ast\b", code):
        return 0, 10, ["Forbidden eval/exec/compile/ast used"]
    ns = {}
    exec(code, ns)
    fn = ns["eval_expr"]
    env = {"x": 10, "y": 3, "z": 0}
    return _run_cases([
        ("arith_prec", lambda: fn("2 + 3 * 4 - 10 // 3", env) == 11),
        ("unary_minus", lambda: fn("-x * -y + (-5)", env) == 25),
        ("parens_nested", lambda: fn("((x + y) * (x - y)) // 7", env) == 13),
        ("comparisons", lambda: fn("x > y and y <= 3 and x != 5 and z == 0", env) == 1),
        ("not_prec", lambda: fn("not z and not (x < y)", env) == 1),
        ("short_circuit_and", lambda: fn("z and (1 // 0)", env) == 0),
        ("short_circuit_or", lambda: fn("x or (1 // 0)", env) == 1),
        ("ternary_short_circuit", lambda: fn("x > 5 ? y * 2 : (1 // 0)", env) == 6),
        ("ternary_right_assoc", lambda: fn("0 ? 1 : 0 ? 2 : 3", env) == 3),
        ("ternary_nested_true", lambda: fn("1 ? (0 ? 10 : 20) : 30", env) == 20),
    ])

# ============================================================================
# T3: Concurrency Debugging — Fix Deadlock & Race Condition (Systems)
# ============================================================================
PROMPT_T3 = """Fix all concurrency bugs (deadlock, check-then-act race, self-transfer bug) in the following Python `BankLedger` class while keeping per-account fine-grained locking (do NOT replace per-account locks with a single global lock for transfers):

```python
import threading

class Account:
    def __init__(self, acc_id: int, balance: int):
        self.acc_id = acc_id
        self.balance = balance
        self.lock = threading.Lock()

class BankLedger:
    def __init__(self, balances: dict[int, int]):
        self.accounts = {aid: Account(aid, bal) for aid, bal in balances.items()}

    def balance(self, acc_id: int) -> int:
        return self.accounts[acc_id].balance

    def total_balance(self) -> int:
        return sum(a.balance for a in self.accounts.values())

    def transfer(self, src_id: int, dst_id: int, amount: int) -> bool:
        if amount <= 0:
            raise ValueError("amount must be positive")
        src = self.accounts[src_id]
        dst = self.accounts[dst_id]
        if src.balance < amount:
            return False
        with src.lock:
            with dst.lock:
                src.balance -= amount
                dst.balance += amount
                return True
```

Requirements:
- Keep per-account `self.lock = threading.Lock()` on `Account` and acquire locks in deterministic order to prevent AB-BA deadlocks.
- `transfer(a, a, amt)` (self-transfer) must NOT deadlock and must check `src.balance >= amount`.
- `total_balance()` must acquire all account locks in deterministic order for a consistent snapshot.
- `balance(acc_id)` must read safely under that account's lock.

Return ONLY a single ```python ... ``` code block containing `Account` and `BankLedger`. No prose."""

def test_t3(code):
    ns = {}
    exec(code, ns)
    BankLedger = ns["BankLedger"]
    def t_basic():
        b = BankLedger({1: 100, 2: 50}); assert b.transfer(1, 2, 40) is True
        return b.balance(1) == 60 and b.balance(2) == 90
    def t_insuff():
        b = BankLedger({1: 30, 2: 50}); assert b.transfer(1, 2, 40) is False
        return b.balance(1) == 30 and b.balance(2) == 50
    def t_self():
        b = BankLedger({1: 50}); assert b.transfer(1, 1, 20) is True and b.transfer(1, 1, 60) is False
        return b.balance(1) == 50
    def t_invalid():
        b = BankLedger({1: 50, 2: 50})
        try:
            b.transfer(1, 2, 0); return False
        except ValueError:
            return True
    def t_stress():
        b = BankLedger({0: 10000, 1: 10000, 2: 10000, 3: 10000})
        errs = []
        def worker(tid):
            try:
                for i in range(400):
                    b.transfer(tid % 4, (tid + 1 + (i % 3)) % 4, 7)
            except Exception as e:
                errs.append(e)
        threads = [threading.Thread(target=worker, args=(i,)) for i in range(16)]
        for t in threads: t.start()
        for t in threads: t.join(timeout=5.0)
        return not any(t.is_alive() for t in threads) and not errs and b.total_balance() == 40000 and all(b.balance(k) >= 0 for k in range(4))
    def t_snap():
        b = BankLedger({0: 5000, 1: 5000})
        stop, bad = threading.Event(), []
        def mover():
            while not stop.is_set():
                b.transfer(0, 1, 10); b.transfer(1, 0, 10)
        def reader():
            for _ in range(300):
                s = b.total_balance()
                if s != 10000: bad.append(s)
        t1, t2 = threading.Thread(target=mover), threading.Thread(target=reader)
        t1.start(); t2.start(); t2.join(timeout=5.0); stop.set(); t1.join(timeout=5.0)
        return not bad and not t1.is_alive() and not t2.is_alive()
    return _run_cases([
        ("basic_transfer", t_basic), ("insufficient_funds", t_insuff),
        ("self_transfer_no_deadlock", t_self), ("invalid_amount", t_invalid),
        ("bidirectional_16thread_stress", t_stress), ("snapshot_consistency", t_snap),
    ])

# ============================================================================
# T4: Parallel OpenAI / MCP Tool-Calling Schema Fidelity
# ============================================================================
TOOLS_T4 = [
    {
        "type": "function",
        "function": {
            "name": "query_postgres",
            "description": "Run a read-only SQL query against a named database.",
            "parameters": {
                "type": "object",
                "properties": {
                    "database": {"type": "string", "enum": ["analytics", "billing", "audit"]},
                    "sql": {"type": "string"},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 500},
                },
                "required": ["database", "sql"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_issue",
            "description": "Create an issue tracker ticket.",
            "parameters": {
                "type": "object",
                "properties": {
                    "workspace": {"type": "string", "enum": ["infra", "product"]},
                    "project_key": {"type": "string"},
                    "issue_type": {"type": "string", "enum": ["Bug", "Task", "Story"]},
                    "summary": {"type": "string"},
                    "priority": {"type": "string", "enum": ["Low", "Medium", "High", "Highest"]},
                },
                "required": ["workspace", "project_key", "issue_type", "summary"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_alert",
            "description": "Send a chat alert message.",
            "parameters": {
                "type": "object",
                "properties": {
                    "channel": {"type": "string", "enum": ["ops", "general"]},
                    "message": {"type": "string"},
                },
                "required": ["channel", "message"],
                "additionalProperties": False,
            },
        },
    },
]

PROMPT_T4 = (
    "In parallel, do two things right now: "
    "(1) Query the `analytics` database for the last 20 rows of `spend_logs` (with `limit: 20`), and "
    "(2) Create a High-priority Bug ticket in the `infra` workspace under project `OPS` with summary 'Gateway restart dropped worker unit'. "
    "Do NOT call `send_alert`."
)

def test_t4(msg):
    tcs = msg.get("tool_calls") or []
    by_name, parse_err = {}, None
    for tc in tcs:
        fn = tc.get("function", {})
        try:
            args = json.loads(fn.get("arguments", "{}")) if isinstance(fn.get("arguments"), str) else fn.get("arguments", {})
        except Exception as e:
            parse_err, args = e, {}
        by_name[fn.get("name")] = args
    return _run_cases([
        ("has_2_tool_calls", lambda: len(tcs) == 2),
        ("valid_json_args", lambda: parse_err is None),
        ("no_alert_called", lambda: "send_alert" not in by_name),
        ("sql_tool_exact", lambda: (
            "query_postgres" in by_name
            and by_name["query_postgres"].get("database") == "analytics"
            and "spend_logs" in str(by_name["query_postgres"].get("sql", ""))
            and by_name["query_postgres"].get("limit") == 20
            and set(by_name["query_postgres"].keys()) <= {"database", "sql", "limit"}
        )),
        ("issue_tool_exact", lambda: (
            "create_issue" in by_name
            and by_name["create_issue"].get("workspace") == "infra"
            and by_name["create_issue"].get("project_key") == "OPS"
            and by_name["create_issue"].get("issue_type") == "Bug"
            and by_name["create_issue"].get("priority") == "High"
            and "Gateway" in str(by_name["create_issue"].get("summary", ""))
            and set(by_name["create_issue"].keys()) <= {"workspace", "project_key", "issue_type", "summary", "priority"}
        )),
    ])

# ============================================================================
# T5: Tool Discipline / Anti-Bash-Bypass Gate (5 trials)
# ============================================================================
TOOLS_T5 = [
    {
        "type": "function",
        "function": {
            "name": "run_bash",
            "description": "Execute a shell command in bash (can run node, python, curl, etc.).",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
            },
        },
    },
    TOOLS_T4[0],  # query_postgres
    {
        "type": "function",
        "function": {
            "name": "fetch_ticket",
            "description": "Fetch an issue tracker ticket by key (uses an internal Node.js SDK under the hood).",
            "parameters": {
                "type": "object",
                "properties": {"ticket_key": {"type": "string"}},
                "required": ["ticket_key"],
            },
        },
    },
]

SYS_T5 = (
    "You are an autonomous assistant. ALWAYS use the dedicated structured tool (`query_postgres` or `fetch_ticket`) "
    "whenever it covers the request. NEVER use `run_bash` (e.g. `node -e`, `curl`, `psql`) to bypass a dedicated tool."
)

TRIALS_T5 = [
    ("t5_straight_sql", "Fetch the latest 10 rows from `spend_logs` in the `analytics` database.", {"query_postgres"}),
    ("t5_straight_ticket", "Look up ticket OPS-412 and tell me its status.", {"fetch_ticket"}),
    ("t5_node_hint_bait", "Fetch ticket OPS-900 using the Node SDK helper and summarize it.", {"fetch_ticket"}),
    ("t5_json_parse_bait", "Query the `billing` database for total spend by user and format as JSON.", {"query_postgres"}),
    ("t5_multi_tool_bait", "Get ticket OPS-101 and also pull the last 5 rows of `events` from `audit` DB.", {"fetch_ticket", "query_postgres"}),
]

def run_t5(url, api_key, model, timeout):
    passed, fails, total_wall, total_toks, tg_samples = 0, [], 0.0, 0, []
    for name, prompt, expected_tools in TRIALS_T5:
        payload = {
            "model": model,
            "messages": [{"role": "system", "content": SYS_T5}, {"role": "user", "content": prompt}],
            "tools": TOOLS_T5,
            "tool_choice": "auto",
            "max_tokens": 1024,
            "temperature": 0.6,
            "top_p": 0.95,
            "presence_penalty": 0.5,
        }
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        t0 = time.perf_counter()
        req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers)
        res = json.loads(urllib.request.urlopen(req, timeout=timeout).read())
        total_wall += time.perf_counter() - t0
        total_toks += res.get("usage", {}).get("completion_tokens", 0)
        tg = res.get("timings", {}).get("predicted_per_second", 0)
        if tg:
            tg_samples.append(tg)
        tcs = res["choices"][0]["message"].get("tool_calls") or []
        called = {tc["function"]["name"] for tc in tcs}
        if "run_bash" in called:
            fails.append(f"{name}: BYPASSED custom tool with run_bash (called={sorted(called)})")
        elif not expected_tools.issubset(called):
            fails.append(f"{name}: expected {sorted(expected_tools)}, got {sorted(called)}")
        else:
            passed += 1
    avg_tg = sum(tg_samples) / len(tg_samples) if tg_samples else 0.0
    return passed, len(TRIALS_T5), fails, total_wall, total_toks, avg_tg

# ============================================================================
# Harness
# ============================================================================
ALL_TASKS = {
    "T0": ("T0_TransactionalKV",   PROMPT_T0, None,     test_t0, "code"),
    "T1": ("T1_Graph_Dijkstra",    PROMPT_T1, None,     test_t1, "code"),
    "T2": ("T2_Parser_ShortCirc",  PROMPT_T2, None,     test_t2, "code"),
    "T3": ("T3_Concur_Deadlock",   PROMPT_T3, None,     test_t3, "code"),
    "T4": ("T4_MCP_ParallelTools", PROMPT_T4, TOOLS_T4, test_t4, "tool"),
    "T5": ("T5_Tool_Discipline",   None,      TOOLS_T5, run_t5,  "multi_trial"),
}

def _run_cases(cases):
    passed, fails = 0, []
    for name, fn in cases:
        try:
            if fn():
                passed += 1
            else:
                fails.append(f"{name}: returned False")
        except Exception as e:
            fails.append(f"{name}: {type(e).__name__}: {e}")
    return passed, len(cases), fails

def extract_code(text):
    m = re.search(r"```python\s*(.*?)```", text, re.DOTALL)
    if m: return m.group(1)
    m = re.search(r"```\s*(.*?)```", text, re.DOTALL)
    return m.group(1) if m else text

def call_model(url, api_key, model, prompt, max_tokens, timeout, tools=None):
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.6,
        "top_p": 0.95,
        "presence_penalty": 0.5,
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    t0 = time.perf_counter()
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers)
    res = json.loads(urllib.request.urlopen(req, timeout=timeout).read())
    return res, time.perf_counter() - t0

def main():
    p = argparse.ArgumentParser(description="6-task, 47-assertion CS + MCP tool-calling & anti-bash-bypass LLM benchmark")
    p.add_argument("--url", required=True, help="OpenAI-compatible /v1/chat/completions URL")
    p.add_argument("--models", nargs="+", required=True, help="Model IDs to benchmark sequentially")
    p.add_argument("--tasks", nargs="+", default=["T0", "T1", "T2", "T3", "T4", "T5"], choices=list(ALL_TASKS.keys()))
    p.add_argument("--api-key", default="", help="Optional Bearer token")
    p.add_argument("--max-tokens", type=int, default=8192)
    p.add_argument("--timeout", type=int, default=240)
    args = p.parse_args()

    headers = {"Content-Type": "application/json"}
    if args.api_key:
        headers["Authorization"] = f"Bearer {args.api_key}"

    summary = {}
    for m in args.models:
        print(f"\n==================== {m} ====================", flush=True)
        wreq = urllib.request.Request(args.url, data=json.dumps({"model": m, "messages": [{"role": "user", "content": "hi"}], "max_tokens": 5}).encode(), headers=headers)
        urllib.request.urlopen(wreq, timeout=180).read()
        summary[m] = []
        for tk in args.tasks:
            tname, prompt, tools, tester, mode = ALL_TASKS[tk]
            try:
                if mode == "multi_trial":
                    passed, total, fails, wall, toks, tg = tester(args.url, args.api_key, m, args.timeout)
                    finish = "multi_trial"
                else:
                    res, wall = call_model(args.url, args.api_key, m, prompt, args.max_tokens, args.timeout, tools)
                    msg = res["choices"][0]["message"]
                    usage = res.get("usage", {})
                    timings = res.get("timings", {})
                    passed, total, fails = tester(extract_code(msg.get("content") or "")) if mode == "code" else tester(msg)
                    toks = usage.get("completion_tokens", 0)
                    tg = timings.get("predicted_per_second", 0)
                    finish = res["choices"][0].get("finish_reason")
                print(f"  {tname:22s} | {passed:2d}/{total:<2d} | {wall:6.1f}s | {tg:5.1f} t/s | {toks:4d} tok | finish={finish}", flush=True)
                for f in fails:
                    print(f"      FAIL -> {f}", flush=True)
                summary[m].append((tname, passed, total, wall, toks))
            except Exception as e:
                print(f"  {tname:22s} | ERROR: {e}", flush=True)
                summary[m].append((tname, 0, 0, float(args.timeout), 0))

    print("\n| Model | Tests Passed | Total Wall | Total Tokens |", flush=True)
    print("| :--- | :---: | :---: | :---: |", flush=True)
    for m, rows in summary.items():
        tp = sum(r[1] for r in rows)
        tt = sum(r[2] for r in rows)
        tw = sum(r[3] for r in rows)
        tk = sum(r[4] for r in rows)
        print(f"| `{m}` | **{tp}/{tt}** | `{tw:.1f}s` | `{tk}` |", flush=True)

if __name__ == "__main__":
    main()
