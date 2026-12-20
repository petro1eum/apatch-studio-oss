# Changelog

## 0.1.10

- Preserve signed work receipts for bound assignments when a local runner cannot write its home directory. Requires APatch 0.8.58.
- Explain missing and invalid receipts before file sharing. Check the installed receipt and evidence modules before native delivery.

## 0.1.9

- Close runner input reliably if a child exits during startup. Skip dispatch when cancellation already stopped the child.
- Keep the signed JSON key `schema` and the stored journal format while avoiding conflicts with Pydantic's model methods.
- Support Core 0.8.57 with its exact attestation implementation and the existing signed delivery checks.

## 0.1.8

- Review signed reward terms in the Inbox before accepting a CoWork assignment.
- Authorize delivery of agreed files after checking them against the signed result.
- Refresh rotated signing keys through the enrolled trust profile and verify the original reply.
- Require APatch Core 0.8.56 for signed reward validation.

## 0.1.7 (release candidate)

- A connected Inbox run requires both the current signed work-item acceptance
  and the distinct signed project-source binding for the same change and performer.
  A missing receipt leaves the assignment retryable without starting the agent.
- Source installs use a pinned public Core revision; incompatible installations
  can still open CLI help and receive repair instructions before accessing a workspace.
- Publication checks open the installed browser client, preserve the historical
  0.1.6 wheel check, and verify the exact distribution archives before upload.

## 0.1.5 — 2026-10-06

- Add native fixed-ID contract preparation, read-only review and explicit owner
  confirmation inside the current OSS application's HTTP security boundary.
- Preserve the current Cowork journeys, recovery, signed result delivery and
  incremental journal read model; no historical unsupported authoring route opens.
- Require APatch 0.8.50 or newer so ordinary installs include the portable intake
  SDK without private migration modules or developer checkout paths.
- Package, API health and OpenAPI metadata consistently report 0.1.5.
- The three runtime files bind to their exact public transfer commit; source,
  built-artifact and installed-pair qualification remain separate from publication.

## 0.1.4 — 2026-10-05

- Studio opens without waiting for the full local history scan; Plans and Admin
  remain available while the read model is building or history is unavailable.
- The process-local read index reuses unchanged history objects and observes
  appended, replaced and removed objects without publishing a partial generation.
- Invalid history is shown explicitly, with bounded diagnostics and no fabricated
  contract coverage. Local documents and configuration remain accessible.
- Preserve existing signed Cowork import and result-delivery boundaries.
- Package, API health and OpenAPI metadata consistently report 0.1.4.

## 0.1.3

- Long or multiline change requests use a concise heading. The complete original
  request remains available under the “Original request” disclosure.
- Short change titles keep their existing wording. Both local Studio runs and
  imported changes use the same presentation.
- Change headings and request text use clearer sizing, normal body weight and
  wrapping on desktop and mobile layouts.
- Package, API health and OpenAPI version metadata consistently report 0.1.3.

## 0.1.2

See the [published release notes](https://github.com/petro1eum/apatch-studio-oss/releases/tag/v0.1.2).
