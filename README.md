# Disposable AUR builds on Qubes OS 4.3

**RFC · design only · proposed for one Arch template.** No installer, Salt state or RPC executable is shipped. Commands using `qaur` illustrate a proposed interface. All qube names, packages and transaction data are examples.

**Decision.** First locate the official update failure on a clone with no NetVM. Keep Qubes Updater and its per-pacman proxy setup. For occasional builds use manual transfer. For regular use prototype a small, target-initiated client with two human decisions per changed job. Review the inputs, then approve the bytes and transaction. Start with one pinned, single-output release with only official dependencies. Defer a repository and Salt automation until repetition justifies them.

**Security boundary.** A disposable limits what a recipe can read or leave behind during compilation. Installing its output grants the package effective root authority over the template and its descendants. Someone unwilling to trust that result should stop before installation or use independently verified builds. A clean builder cannot repair a previously compromised template.

| Read in order | Decision or evidence |
|---|---|
| [1. Establish the baseline](baseline.md) | Installed versions, failure isolation, migration, reusable tools |
| [2. Design and workflows](design.md) | Trust, dependency resolution, review, build, install and maintenance |
| [3. Wire protocol](protocol.md) | Bounded framing, examples, validation and cleanup |
| [4. Host runbook](host.md) | Provisioning, policy, verification, rollback and removal |
| [5. Prototype and test matrix](tests.md) | Portable checks, host gates and acceptance criteria |

## Architecture

```mermaid
flowchart LR
  subgraph T["arch-aur-test · TemplateVM · NetVM none"]
    C["qaur client + local review"] --> I["protected staging + pacman"]
    U["Qubes Updater"] --> P["Qubes pacman wrapper"]
    I --> P
    C --> L["local approvals + receipts"]
  end
  P --> F["127.0.0.1:8082"] -->|qubes.UpdatesProxy| X["configured update proxy qube"]
  C -->|"local.Qaur request"| D["fresh DispVM per call"]
  D -->|"same stream · untrusted bytes"| C
  B["arch-build-clean · TemplateVM"] -->|backs| A["aur-build-dvm · AppVM"]
  A -->|disposable template| D
  D --> N["restricted Internet · AUR and upstreams"]
  M["dom0 · policy and lifecycle"] -.-> D
```

The two paths are independent. Builder package downloads use the disposable's restricted network. Official packages for the target always use the existing Qubes path. There is no package processing in dom0.

## What is worth maintaining?

| Option | Benefit | Cost and decision |
|---|---|---|
| Manual fresh disposable + `qvm-copy` | No custom protocol. Good baseline for validating the build and inspecting a single result. | Initiate a one-off, prompted copy in the builder only if existing policy permits that specific transfer. Treat everything in QubesIncoming as hostile. Recheck bytes, review and install locally. No blanket Filecopy grant. Manual pins, tracking and repeated transfers are error-prone. |
| Fixed disposable RPC | One command, repeatable reviews, local upgrade history, no inbound installer. | Own a hostile-stream parser, dependency checks and version compatibility. Recommended for regular single-user use if the prototype passes. Keep manual fallback. |
| Signed local pacman repository | Reuse builds and dependency resolution across many templates. | Needs an isolated reviewer/publisher, protected signing key, signed packages and database, freshness/rollback controls, client key distribution, repository priority and a reachable distribution path. Publish only verified artifacts. Do not silently enable a new repo in the Updater. Defer for one template. |

**Salt** can converge VM properties, service files and policy across hosts and make drift and removal testable. It adds privileged state, ordering across templates and dom0, version compatibility and a larger review surface. Start with the short manual runbook. If adopted later, use reviewed, versioned states, narrowly targeted test mode and idempotent removal. Keep package names, recipes, approvals and artifacts out of pillars, command strings and dom0. Leave existing Qubes update states alone.
