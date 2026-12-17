# Getting started with APatch Studio OSS

APatch Studio OSS is a local browser workspace for contract-driven work with AI
agents. APatch supplies the governed runtime; Studio lets a person prepare, approve,
run, inspect, recover and deliver that work.

## Install

You need Python 3.11 or newer and a local Git repository. To run an agent,
install and authenticate Codex or Claude Code. You can open Studio before that.
On macOS or Linux, install the published Studio and its matching Core together:

```bash
python3 -m venv ~/.venvs/apatch-studio
source ~/.venvs/apatch-studio/bin/activate
python -m pip install apatch-studio
apatch-studio serve --workspace /path/to/your/git/repository
```

Studio prints and opens a `127.0.0.1` URL. It does not expose the workspace on the
network. The selected agent CLI may still contact its own configured model provider.

## Your first governed change

1. On **Home**, describe the outcome and a meaningful success check, then choose a
   local agent and select **Prepare plan**.
2. Open the result in **Plans**. Review the exact allowed scope, forbidden areas,
   budgets and tests. Nothing may be implemented before you approve them.
3. Select **Approve scope & tests**. The implementation agent cannot change that
   judge; an amendment needs another explicit decision.
4. Return to **Home**, select the approved requirement and run it. Studio records
   the governed mutations, verification and evidence.
5. Review the local diff and delivery pack. Retry or recover a failed run; commit or
   push only after your explicit confirmation.

For a retry, enter the feedback in **Reviewer note** and select **Save note**
before **Retry**. Studio copies that saved note into the new attempt and sends
it to the agent, including after restarting Studio. The original request,
frozen contract, task envelope, checks, budgets and current authority checks
remain unchanged. A reviewer note supplies context; it cannot approve a contract
amendment or grant additional access.

## Library and time

**Library** exposes proven reusable methods, verification history, exported evidence
and factual time drafts derived from signed APatch activity. Draft time is not an
invoice, payroll decision or automatic acceptance.

## Optional TrustChain Cowork connection

Start Studio with an execution-intent trust document only when you want to receive
signed Cowork assignments:

```bash
apatch-studio serve --workspace /path/to/repository \
  --execution-intent-trust-file /path/to/public-authority-pins.json
```

An imported assignment remains inert. You must bind it to an existing local SPEC
and confirm it. When Cowork is connected, Studio waits for exact acceptance and
source-binding acknowledgements before starting one local run. A replay cannot start
another run.

### Delivering files to a customer

When creating a work item, the customer can list up to eight output names in
**Files from Studio**, one per line. Enter names such as `result.json` and
`README.md`. The workspace folder is always `deliverables/`. File names and
acceptance criteria together may occupy at most twelve lines. The signed
assignment includes each path as a versioned criterion.

Use the imported assignment and its bound local run. Produce the requested files
as verified outputs. Each must be nonempty and the entire set must fit within
512 KiB. Links, hidden names, extra paths and outputs from other runs are
ineligible. Keep credentials, prompts, source code and any other private material
out of the agreed files. Studio sends their complete contents.

In the Inbox, choose **Review files before sending**. Check the recipient, paths,
sizes and SHA-256 digests, then select **Share these exact file versions** and
**Submit files for review**. A change to the files invalidates the preview.
The package includes the agreed outputs and evidence of the work. Other workspace
files stay local. The owner or a project reviewer can inspect and download the
submitted version in CoWork before recording a separate decision.

Tasks without an agreed file list retain the original evidence-only flow.
A past hash cannot be turned into a download. Agree on a new version with the
customer before sharing files. Technical contracts retain their own execution
and verification requirements.

## Develop from source

Start in a clean Studio checkout with Git and Node.js available. Keep this
environment separate from any published installation. Source development uses
the exact public Core revision in `requirements/source.txt`, even when the
corresponding Core release is not on PyPI yet.

```bash
python3 -m venv .venv
npm --prefix frontend ci
npm --prefix frontend run build
.venv/bin/python -m pip install -r requirements/source.txt -e ".[dev]"
.venv/bin/python -m pip check
.venv/bin/pytest -q
.venv/bin/apatch-studio serve --workspace /path/to/your/git/repository
```

Node is needed only to build the UI from source. Published wheels contain the web
client.

## Troubleshooting

- **No agent is available:** install/authenticate Codex or Claude Code and restart.
- **Core cannot be imported or pip cannot find the required version:** check
  `python -m pip show apatch apatch-studio` in the environment you launch.
  For the published edition use the Install steps above; for a checkout use
  its source installation steps. Neither requires changing the system Python
  or deleting your workspace.
- **Runtime needs attention:** open **Admin → Runtime** and follow the reported
  update or cleanup step.
- **A plan stops:** open the run card; Studio records the bounded failure and offers
  retry instead of leaving silent partial work.
- **Cowork is unavailable:** local work, review, recovery and export remain usable.


A completed exact delivery can be exported after its execution time budget expires. Studio still rechecks the current server authority, original acknowledgement, successful run, source binding and frozen test bytes. Starting or continuing execution keeps the original budget; export neither resets it nor creates another run.

Unchanged delivery files may share a run with a real mutation. Their bytes must appear in the signed native verification snapshot for the exact contract and envelope. Every mutation named by that proof must also exist in the same native session, have its pinned signature, precede the attestation and carry the exact project source binding. An invented mutation, foreign source, later record or modified file still blocks delivery.

The same mixed-file delivery applies to a first contract when a genuine verified mutation exists. Reusing unchanged outputs without any mutation continues to require a fresh agreed revision and complete native verification.
