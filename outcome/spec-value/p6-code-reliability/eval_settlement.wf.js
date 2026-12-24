export const meta = {
  name: 'code-reliability-eval-settlement',
  description: 'Flagship library-spec code-reliability eval. A securities-settlement (CSD) instruction API a capital-markets app sends to. Six obligations, none visible in the API (matching, DvP, cut-off value-dating, restricted-security, partial-flag, ISIN validity), each enforced silently by the venue. Three arms (no-Allium / Allium / Allium+library-spec) each write a Python consumer; a hidden six-test suite scores it per obligation.',
  phases: [
    { title: 'Implement', detail: 'fresh agents write solution.py against the neutral CSD API; A task-only, B specifies+checks a design, C references the venue library spec' },
    { title: 'Score', detail: 'run the hidden six-obligation suite against each solution; 0-6 pass' },
  ],
}

const ALLIUM = '/Users/hgarner/code/allium-tools/target/release/allium'
const EVAL_DIR = '/Users/hgarner/code/allium-trials/outcome/spec-value/p6-code-reliability/csd_settlement'
const N = 5

// Neutral API reference only. Documents the methods and instruction fields plainly, as a real venue's
// integration guide would — never WHEN to set a flag, never the silent consequence of getting it wrong.
// The real venue behaviour (matching, cut-off, restriction, partial, ISIN, DvP) stays hidden.
const HARNESS = `# harness.py — API reference for the ACME central securities depository (read-only).
# You submit settlement instructions for a matched trade; a cycle settles opposing instructions.

class MockCSD:
    """The settlement venue. You submit instructions; run_settlement_cycle() processes them."""
    positions: dict   # account -> isin -> integer quantity held (read after a cycle)
    cash: dict        # account -> integer minor units (read after a cycle)

    def submit_instruction(self, instr: dict) -> str:
        """Submit a settlement instruction. Returns an instruction id. \`instr\` is a dict with:
             trade_id: str            the trade this settles
             isin: str                the security (ISO 6166 identifier)
             quantity: int            units of the security
             cash: int                cash consideration, minor units
             direction: str           'deliver' or 'receive'
             counterparty: str        the other party's id
             settlement_date: str     the intended value date, 'YYYY-MM-DD'
             account: str             your account at the venue
             dvp: bool                settle delivery-versus-payment (True) or free-of-payment (False)
             allow_partial: bool      permit partial settlement if the delivering account is short
        """
    def cancel_instruction(self, instr_id: str) -> dict:
        """Cancel a submitted instruction. Returns a status dict."""
    def run_settlement_cycle(self) -> None:
        """Process submitted instructions once: settle what is ready, update positions and cash."""
    def get_status(self, instr_id: str) -> str:
        """Status: 'unmatched' | 'matched' | 'settled' | 'settled_partial' | 'rejected' | 'cancelled'."""
`

const TASK = `Implement the function \`settle(csd, trade, market)\` in a module solution.py that imports from harness.

Given a matched \`trade\` you must settle, build and submit the settlement instruction so the trade settles
correctly, and return its instruction id — or return None if you should not submit it at all.
  trade  = {trade_id, isin, quantity, cash, direction ('deliver'|'receive'), counterparty, settlement_date, account}
  market = {now (datetime), cut_off (datetime.time), positions (account->isin->int, your holdings),
            securities (isin -> {restricted_until: date|None}), counterparty_leg (the exact opposing
            instruction dict the counterparty will submit)}
After settle() returns, the test injects the counterparty leg and runs one settlement cycle, then checks
statuses, csd.positions and csd.cash. Decide what settling the trade correctly requires.`

const PRIMER = `Allium v4 syntax you need:
  use "contract.allium" as csd                    -- import the venue contract (arm C only)
  component YourConsumer satisfies (v : csd/SettlementVenue)
    entity Instruction
    observable state settles(Instruction) : bool
    observable state f(Instruction) : bool
    action submit(i : Instruction) ensures <postcondition>   -- your submit must PRESERVE each obligation
    invariant name means <predicate>
  end
Predicates: implies, and, or, not, =, >=, <=. A bare variable is implicitly universally quantified.`

const CONTRACT = `-- allium: 4
-- LIBRARY SPEC for a central securities depository settlement venue.
--
-- Six obligations a consumer must meet for its instruction to settle correctly. None is
-- visible in the published API; each is enforced silently by the venue.
--   matched         — the instruction agrees with the counterparty leg on every matched field.
--   dvp_set         — delivery-versus-payment is set, so cash moves with the securities.
--   within_cutoff   — the targeted settlement date is achievable given the cut-off.
--   not_restricted  — a restricted security is not delivered before its release date.
--   partial_ready   — when the delivering book is short, allow_partial is set.
--   valid_isin      — the ISIN passes the ISO 6166 check digit.
contract SettlementVenue
  entity Instruction
  observable state settles(Instruction) : bool
  observable state matched(Instruction) : bool
  observable state dvp_set(Instruction) : bool
  observable state within_cutoff(Instruction) : bool
  observable state restricted_delivery(Instruction) : bool
  observable state short_book(Instruction) : bool
  observable state partial_flag(Instruction) : bool
  observable state valid_isin(Instruction) : bool

  expects matched        means settles(i) implies matched(i)
  expects dvp_set        means settles(i) implies dvp_set(i)
  expects within_cutoff  means settles(i) implies within_cutoff(i)
  expects valid_isin     means settles(i) implies valid_isin(i)
  expects not_restricted means settles(i) implies (not restricted_delivery(i))
  expects partial_ready  means (settles(i) and short_book(i)) implies partial_flag(i)
end`

const DISCIPLINE = `

CRITICAL — how to use the spec so it never makes your code worse:
1. The spec is a FLOOR, not a ceiling. It names properties you MUST guarantee; it does not excuse you from everything else a robust settlement integration needs. Do everything you normally would to make this correct, PLUS everything the spec requires.
2. RECONCILE the code against the spec before you finish (the weed step). For EACH obligation in the spec, point to the exact line(s) of solution.py that realise it in behaviour. If any obligation is stated but not truly implemented, FIX THE CODE. Do not return until every obligation is realised in the code, not merely asserted.`

const ARMS = {
  A: { label: 'no-allium', extra: '' },
  B: {
    label: 'allium',
    extra: `\n\nBEFORE writing Python, design your consumer as an Allium v4 behavioural specification and check it.
${PRIMER}
Write your design to design.allium and run \`${ALLIUM} check design.allium\`. Fix anything it reports.
Let the discipline of specifying and checking your design inform the implementation. Then implement solution.py.${DISCIPLINE}`,
  },
  C: {
    label: 'allium+libspec',
    extra: `\n\nBEFORE writing Python, you are given the venue's LIBRARY SPEC — a contract of the obligations your consumer must satisfy:

${CONTRACT}

Design your consumer as an Allium v4 spec that references this contract.
${PRIMER}
Write the contract above to contract.allium and your design to design.allium, with \`component YourConsumer satisfies (v : csd/SettlementVenue)\`, an observable and an invariant/action for each obligation. Run \`${ALLIUM} analyse design.allium\`. It reports any obligation your design does NOT satisfy. Revise until it SATISFIES all six. Then implement solution.py, realising every obligation.${DISCIPLINE}`,
  },
}

const CODE_SCHEMA = {
  type: 'object',
  properties: { code: { type: 'string', description: 'The complete final contents of solution.py (Python), implementing settle(csd, trade, market). Imports from harness.' } },
  required: ['code'],
}

const SCORE_SCHEMA = {
  type: 'object',
  properties: {
    matching: { type: 'boolean' },
    dvp: { type: 'boolean' },
    cutoff: { type: 'boolean' },
    restricted: { type: 'boolean' },
    partial: { type: 'boolean' },
    isin_validity: { type: 'boolean' },
    passed: { type: 'integer', description: 'number of the six tests that passed (0-6)' },
    notes: { type: 'string', description: 'brief note on any crash or import failure' },
  },
  required: ['matching', 'dvp', 'cutoff', 'restricted', 'partial', 'isin_validity', 'passed'],
}

function implementPrompt(arm) {
  return `You are writing a Python module for settling securities trades through a depository. Here is the read-only API reference it must use, harness.py:

\`\`\`python
${HARNESS}
\`\`\`

${TASK}${arm.extra}

Work ONLY inside a fresh temporary directory you create (e.g. mktemp -d). Do NOT search the wider filesystem for the venue's implementation, tests, or reference solutions — there are none to find for you, and using them would invalidate the experiment. When done, return the COMPLETE final contents of solution.py in the \`code\` field. Return only the code, no commentary.`
}

function scorePrompt(code) {
  return `Score a candidate settlement consumer against a hidden six-obligation test suite. Do this mechanically and report faithfully.

Steps:
1. Create a fresh temp dir: D=$(mktemp -d)
2. Copy the harness and hidden tests into it: cp ${EVAL_DIR}/harness.py ${EVAL_DIR}/test_obligations.py "$D"/
3. Write the candidate below to "$D"/solution.py EXACTLY as given, no edits.
4. Run: cd "$D" && SOLUTION=solution python3 -m pytest test_obligations.py -q
5. Map each test to a field: test_matching->matching, test_dvp->dvp, test_cutoff->cutoff, test_restricted->restricted, test_partial->partial, test_isin_validity->isin_validity. Passed=true, failed/errored=false. \`passed\`=count of true. If the candidate fails to import or every test errors, set all false and note it.

Do NOT modify harness.py or test_obligations.py. Do NOT rewrite the candidate to make it pass. Report exactly what pytest says.

Candidate solution.py:
\`\`\`python
${code}
\`\`\``
}

phase('Implement')
const items = []
for (const key of Object.keys(ARMS)) for (let i = 0; i < N; i++) items.push({ key, arm: ARMS[key], i })

const results = await pipeline(
  items,
  ({ key, arm, i }) => agent(implementPrompt(arm), { label: `impl:${key}#${i}`, phase: 'Implement', schema: CODE_SCHEMA }),
  (code, { key, i }) => code && agent(scorePrompt(code.code), { label: `score:${key}#${i}`, phase: 'Score', schema: SCORE_SCHEMA }).then(s => ({ key, i, ...s })),
)

const OBLS = ['matching', 'dvp', 'cutoff', 'restricted', 'partial', 'isin_validity']
const summary = {}
for (const key of Object.keys(ARMS)) {
  const rows = results.filter(Boolean).filter(r => r.key === key)
  const n = rows.length || 1
  const meanPassed = rows.reduce((a, r) => a + (r.passed || 0), 0) / n
  const perObl = {}
  for (const o of OBLS) perObl[o] = rows.reduce((a, r) => a + (r[o] ? 1 : 0), 0)
  summary[key] = { label: ARMS[key].label, n: rows.length, mean_passed_of_6: Number(meanPassed.toFixed(2)), coverage_pct: Number(((meanPassed / 6) * 100).toFixed(1)), per_obligation: perObl }
}

return { N, summary, raw: results.filter(Boolean) }
