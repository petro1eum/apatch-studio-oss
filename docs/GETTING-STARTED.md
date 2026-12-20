# Getting started with APatch Studio OSS

[По-русски](START-RU.md) · [Studio 0.1.10](https://pypi.org/project/apatch-studio/0.1.10/) · [Core 0.8.58](https://pypi.org/project/apatch/0.8.58/)

Studio opens a Git project in a local browser. You review the plan, choose the permitted scope and tests, then inspect the changes and evidence before delivery.

## Install

Start **inside a trusted local Git repository** with Python 3.11+ on macOS or Linux. The published wheel includes the UI. Studio resolves `apatch[mcp]>=0.8.58` automatically. These commands pin both packages to reproduce the tested setup.

```bash
python3 -m venv ~/.venvs/apatch-studio
source ~/.venvs/apatch-studio/bin/activate
python -m pip install "apatch-studio==0.1.10" "apatch[mcp]==0.8.58"
python -m pip check
apatch --version
apatch-studio serve --workspace "$(git rev-parse --show-toplevel)"
```

Check **Home** for the selected project, Git branch and protection mode. Studio prints and opens a `127.0.0.1` URL. Use `--no-open` to open that address manually. Stop the local server with `Ctrl+C`. Next time, activate the same environment and run the last command inside the project.

To run an agent, install and authenticate Codex or Claude Code. The selected agent may contact its model provider. Review the agent's data policy before sharing workspace context.

## Your first governed change

1. On **Home**, describe the outcome and a meaningful success check, then choose a
   local agent and select **Prepare plan**.
2. Open the result in **Plans**. Review the exact allowed scope, forbidden areas,
   budgets and tests. Nothing may be implemented before you approve them.
3. Select **Approve scope & tests**. The implementation agent cannot change that
   verification contract. An amendment needs another explicit decision.
4. Return to **Home**, select the approved requirement and run it. Studio records
   the governed mutations, verification and evidence.
5. Review the local diff and delivery pack. Retry or recover a failed run. Commit or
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

Use this path when your project issues signed assignments. Obtain the public authority pins from the project administrator through a trusted channel. Confirm the intended project and issuer independently. The pins are public verification material. Keep private keys and credentials out of the command line.

Restart Studio with the trust file and the actual paths for this workspace.

```bash
apatch-studio serve --workspace /path/to/repository \
  --execution-intent-trust-file /path/to/public-authority-pins.json
```

1. In **Inbox**, open the task or use **Import signed task** for the signed envelope provided by the project. Only configured workspaces expose this channel.
2. Check the objective, expiry, acceptance criteria, agreed output paths and any reward. Check both amount and currency. **XTS** means a test reward with no cash value. An assignment can also have no reward.
3. For a CoWork-bound task, select the intended workspace and runner, enter the **Existing SPEC** and choose **Accept in Cowork & run** only after review. Studio checks the acceptance and the separate source binding before execution. Import alone starts no run.
4. If confirmation is pending, inspect the connection and trust configuration. Preserve the signed request. A replay cannot authorize a second run.

The separate `--exact-contract-trust-file` option is for exact contracts with their own issuer pins and enrolled server binding. Keep the two trust documents separate.

### Delivering files to a customer

When creating a work item, the customer can list up to eight output names in
**Files from Studio**, one per line. Enter names such as `result.json` and
`README.md`. The workspace folder is always `deliverables/`. File names and
acceptance criteria together may occupy at most twelve lines. The signed
assignment includes each path as a versioned criterion.

Use the imported assignment and its bound local run. Produce the requested files
as verified outputs. For example, the agreed name `result.json` maps to `deliverables/result.json`. Each must be nonempty and the entire set must fit within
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

### After submission

Keep the acknowledgement with the run. It records the submitted version. The customer checks the contents and decides whether to accept the work. Check closure and any reward separately in CoWork. Retrying a local run is not a payment operation.

A completed exact delivery can still be exported after its execution time budget expires. Studio rechecks current authority, the original acknowledgement, the successful run, source binding and frozen tests. The original execution budget remains in force.

A run can include unchanged files together with a real mutation. The signed verification snapshot must cover their exact bytes. Each referenced mutation must belong to that native session and source binding, carry its pinned signature and precede the attestation. For reuse with no mutation, agree on a fresh revision and verify it again.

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

| Symptom | Next check |
| --- | --- |
| Wrong Core, import error or a Pydantic warning | In the active environment run `python -m pip show apatch-studio apatch pydantic` and `python -m pip check`. Studio 0.1.10 requires `pydantic>=2.11,<3`. Reproduce in a fresh environment before changing the project. |
| Agent unavailable | Check that the selected CLI is authenticated and visible to the Studio process. Restart Studio. |
| Runtime needs attention | Open **Admin → Runtime** and review the reported action. |
| A plan stops | Inspect the failed step and any partial work before retrying. |
| No Inbox or unrecognized issuer | Confirm the enabled integration, workspace and public trust file with the project administrator. Local review remains available. |
| File preview is stale | Check the paths and changes since verification. Verify changed outputs again and review the new preview. |
| Customer received only a hash | Inspect the original agreed file list. An evidence-only task requires a new agreement before sending files. |

Keep secrets, private paths and signed task contents out of public issues.
