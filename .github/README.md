# APatch Studio OSS

**Review the plan before an agent edits your project.** Studio brings the approved scope, tests, local changes and delivery review into a browser on your machine.

[Install 0.1.10](https://pypi.org/project/apatch-studio/0.1.10/) · [Release notes](https://github.com/petro1eum/apatch-studio-oss/releases/tag/v0.1.10) · [Getting started](https://github.com/petro1eum/apatch-studio-oss/blob/main/docs/GETTING-STARTED.md) · [По-русски](https://github.com/petro1eum/apatch-studio-oss/blob/main/docs/START-RU.md)

![Studio Home for a local sample project with verification status, protection mode and the first plan form](./images/studio-home.png)

## Open a project

Use Python 3.11+ and Git. From a local Git repository you trust, run these commands on macOS or Linux.

```bash
python3 -m venv ~/.venvs/apatch-studio
source ~/.venvs/apatch-studio/bin/activate
python -m pip install "apatch-studio==0.1.10" "apatch[mcp]==0.8.58"
python -m pip check
apatch-studio serve --workspace "$(git rev-parse --show-toplevel)"
```

Open the `127.0.0.1` address Studio prints. Add `--no-open` to choose the browser yourself. The wheel includes the web client. You can inspect a project without Node.js, a CoWork account or a configured agent. To run an agent, set up Codex or Claude Code and check **Admin**.

## Your first change

| Where | What to check |
| --- | --- |
| **Home** | Confirm the repository, branch and protection mode. Describe a concrete outcome and select **Prepare plan**. |
| **Plans** | Inspect the allowed files, limits and tests. Select **Approve scope & tests** only when they match your intent. |
| **Home** | Select the approved requirement and run it. Review the diff and the evidence for that run. |
| **Library** | Inspect reusable methods, verification history and evidence. |
| **Admin** | Diagnose the runtime, workspace and protection settings. |

**Example request** — “Keep the last row when a CSV file has no final newline. Test the same two-row file with and without that newline. Limit changes to the exporter.”

## Working with a customer in CoWork

A connected workspace can receive a signed assignment in **Inbox**. Review the criteria, agreed files, amount and currency before accepting. A reward marked **XTS** has no cash value.

When files are required, inspect the recipient and the exact versions under `deliverables/`. Studio shares the selected files only after confirmation. The customer can then download those versions and make a separate acceptance decision. A digest alone cannot supply the file contents.

[Connect a trusted issuer](https://github.com/petro1eum/apatch-studio-oss/blob/main/docs/GETTING-STARTED.md#optional-trustchain-cowork-connection) · [Deliver files](https://github.com/petro1eum/apatch-studio-oss/blob/main/docs/GETTING-STARTED.md#delivering-files-to-a-customer) · [Troubleshooting](https://github.com/petro1eum/apatch-studio-oss/blob/main/docs/GETTING-STARTED.md#troubleshooting)

## What runs where

- [APatch Core](https://github.com/petro1eum/apatch-oss) runs local checks under the workspace policy. Studio installs Core automatically. The install example pins the tested pair.
- [TrustChain](https://github.com/petro1eum/trust_chain) supplies signing and verification. Reviewers decide whether evidence satisfies the task.
- Studio serves the UI on loopback. A configured agent can contact its model provider. CoWork handles project roles, customer review and settlement when connected.

[Build from source](https://github.com/petro1eum/apatch-studio-oss/blob/main/docs/GETTING-STARTED.md#develop-from-source) · [Release snapshot](https://github.com/petro1eum/apatch-studio-oss/blob/v0.1.10/README.md) · [Security reporting](https://github.com/petro1eum/apatch-studio-oss/security) · [MIT license](https://github.com/petro1eum/apatch-studio-oss/blob/main/LICENSE)
