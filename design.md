# 2 · From request to installed package

## Trust and data flow

Trust the Qubes host, target before installation, local client, human decisions, package manager, configured repository keys and chosen verification sources. Treat every byte from **both** disposables as hostile, including metadata, filenames, logs, success and hashes. The builder can claim a reviewed commit while delivering a malicious executable with the expected name, version and a perfectly matching digest. A compromised planner can also lie about upstream. For important packages compare the commit and tree with a separately obtained trusted checkout or authenticated upstream release in a different review qube. AUR metadata and a commit ID alone do not authenticate the maintainer.

Review can expose changed URLs, unexpected code, privileged hooks and dependency expansion. It rarely establishes what a compiled program does. Checksums bind bytes across steps. A key that blindly signs builder output merely authenticates the act of signing. For higher assurance rebuild the same frozen inputs in independently administered environments, compare byte digests before installation and investigate differences in a disposable with diffoscope. Fail closed if independent agreement is required. Identical malicious sources or shared compromised tools remain possible. A non-reproducible result needs explanation, never automatic approval.

```mermaid
sequenceDiagram
    actor H as User
    participant T as Target client
    participant P as Fresh planner
    participant B as Fresh builder
    participant A as Local pacman
    H->>T: install example or upgrade adopted names
    T->>P: local.Qaur / plan
    P-->>T: pinned tree, graph, inputs, EOF
    Note over P: Qubes disposes P
    T->>T: reconcile local state and check drift
    alt unchanged and ABI compatible
        T-->>H: no changes
    else changed
        T-->>H: render full review or diff
        H->>T: approve exact lock
        T->>B: local.Qaur / build with pins
        B->>B: refetch and verify, build and test
        B-->>T: manifest and frames, EOF, exit
        Note over B: Qubes disposes B
        T->>T: protect bytes, inspect and compare
        T->>A: local upgrade of selected paths
        A-->>H: actual transaction and prompt
        H->>A: confirm or cancel
        A-->>T: status, reconcile installed state
    end
```

Each call has one purpose and one fresh anonymous disposable. No worker waits for review. One build job covers the approved dependency graph. Its packages share a compromise boundary. Separate builders per dependency would need their own verified artifact handoff.

## Worked install

All identifiers and versions below are illustrative. The prototype uses an existing official dependency. The multi-package example shows the later design.

| Step | Where and what the operator sees | State and cancellation |
|---|---|---|
| 1 | Target, `qaur install example`. Show “Lookup example and required dependencies in a networked disposable” before sending. The explicit command authorizes that lookup. A planner returns base example-suite, selected output example 1.4-1, unselected example-doc, AUR runtime libsample 2-1, official runtime zlib already present, and build-only cmake plus test-only check. | Local job ID and provisional bounded scratch. Cancel closes the call, discards scratch and leaves packages unchanged. The external lookup cannot be undone. |
| 2 | Target shows both full recipe trees, upstream sources, signatures, dependency choices and environment. “Build these exact inputs for example and libsample? [y/N]” | No discards the plan. Yes creates a short-lived one-use approval, never permission to install. |
| 3 | New disposable verifies inputs, installs build requirements, builds libsample first, installs it there, builds example-suite and runs checks. Target shows escaped progress and “Cancel build”. | Only temporary worker state. Cancel follows the [abort path](protocol.md). No persistent build cache. |
| 4 | Target receives two packages, checks bytes and displays independent inspection including all paths and scripts. No example-doc, debug package, cmake or check is transferred. | Protected local staging only. Any failure or refusal removes pending data before pacman. |
| 5 | Target shows planned reasons and opens the actual pacman prompt below. | No ends the job without installation. Yes starts a potentially irreversible transaction. Journal intent before commit and reconcile afterward. |

Illustrative command constructed with an argv array from local paths. Never copy a command from a response.

```text
$ qaur install example
Approved input lock 82b…   (abbreviated for display)
New explicit: example 1.4-1
New dependency: libsample 2-1
Already installed: zlib
Local execution: sudo /run/qubes/bin/pacman -U -- /var/lib/qaur/jobs/J/0.pkg.tar.zst /var/lib/qaur/jobs/J/1.pkg.tar.zst
Packages (2) libsample-2-1  example-1.4-1
Total Installed Size:  3.20 MiB
:: Proceed with installation? [Y/n] y
$ sudo /run/qubes/bin/pacman -D --asdeps -- libsample
```

The reason adjustment is a separate, journaled operation for **new dependency outputs**. Preserve prior reasons on upgrades and explicitly requested existing dependencies unless the user chooses promotion. Verify actual reasons afterward. Never mark a previously explicit package as a dependency silently.

## Planning and review rules

1. Require a completed normal full Arch upgrade on the target and current clean builder template before starting. Keep that maintenance separate from qaur. Record local architecture, repo order, effective options, sync DB hashes, installed versions relevant to the job and local DB generation. Check both Arch and Qubes repos. Block ignored required upgrades, stale databases and inconsistent state. Never refresh the live sync DB alone.
2. Send only requested or adopted names, architecture and necessary selections. Resolve against AUR RPC, Git and static .SRCINFO in the planner. Treat all as claims. Map output names to package bases. Include base-wide and per-output, architecture-specific depends, makedepends, checkdepends, provides, conflicts and replaces. Resolve version constraints with ALPM including epoch and pkgrel. Prefer satisfying official packages. Explicitly select among providers with their origins and versions or stop. Stop on official shadowing, replacement, downgrade, missing package or cycle with the path, e.g. “a → b → a, choose a reviewed bootstrap outside this job”.
3. Recompute the graph locally from bounded static metadata and the target's package databases. Follow runtime edges from selected outputs. Mark remaining compilation and test branches build-only, including their transitive runtime dependencies. Runtime wins if shared. Omit optional dependencies unless requested. Collapse split builds by base, satisfy sibling edges within that base where possible, then topologically sort bases. Never assume a builder-installed package exists on the target. Stop on inconsistencies, stale .SRCINFO or unsupported semantics.
4. Return every tracked file, including dotfiles, install scripts, patches and auxiliary code, with modes and paths. Reject symlinks, submodules, special files, unsupported binaries and incomplete trees in v1. Show all files on first use. Later show additions, changes, deletions and mode changes against the last installed approved tree, with full view available. Separately show changed source URLs, checksums, keys, dependency edges and permissions. Include every AUR dependency. Escape controls, ESC/OSC, bidi, invalid bytes and deceptive filenames. Use a plain text renderer without evaluation, markup, editor plugins or pager shell escapes. Never hide truncated review text. Reject over-limit trees.
5. Freeze a canonical lock per [protocol](protocol.md). Recompute tree hashes locally. Bind approval to the job, lock and target state, expire after 30 minutes before build start and invalidate on cancel or retry. A second worker refetches each exact commit, checks the approved tree, pins upstream source bytes and checks the current branch tip against the reviewed tip. Fail on movement, missing objects or any mismatch. No fallback to HEAD. A change after the last check cannot alter pinned bytes. Replan on any observed movement. Never run makepkg, source PKGBUILD or evaluate .install for **review** in the target.

## Building and drift

Use a fresh home and keyring for an unprivileged account without sudo. A fixed supervisor in the disposable may install only resolved, validated dependencies using pacman with required repository signatures. Keep makepkg and recipe subprocesses unprivileged, with no RPC stdin, control descriptors or inherited secrets. A Qubes VM may offer easy root escalation. Treat the whole VM as compromised regardless. Use `makepkg --verifysource`, compare `makepkg --printsrcinfo` to reviewed metadata and run `makepkg --cleanbuild` with checks enabled in the worker only. Even metadata generation executes shell. No -i, --nodeps, --nocheck or integrity bypass. Keep artifacts in a job-local PKGDEST. Select by inspected metadata, never glob into the response.

Require strong source digests and validate supplied detached signatures. For a new key stop and show the full primary fingerprint. Independently compare authenticated upstream release documentation and another established channel such as an earlier trusted signed release. Check subkey binding, expiry and revocation. Import only the verified public key into the ephemeral keyring, lock its fingerprint and reapprove. A keyserver lookup or validpgpkeys line alone is insufficient. V1 rejects unpinned VCS, SKIP, mutable inputs and undeclared network fetches. Reject detected downloads and restrict egress. A networked build cannot prove no hidden downloads took place.

Compare exact sync DB digests, repo order, architecture, toolchain, build flags, makepkg configuration and resolved versions across planning and building. A differing relevant installed official version on the target, changed local state, unavailable pinned package or mirror mismatch stops the job. A minimal builder image should already be fully updated. For runtime freshness compare a separate disposable snapshot with target DBs. If necessary fully update the clean template and target via normal tooling, shut down, recreate disposables and replan. Never force old libraries onto a newer system. Keep package signatures mandatory. Record actual build dependency versions, compiler, linker, makepkg, pacman, flags and .BUILDINFO as untrusted evidence. Strict snapshot equality can abort harmless mirror changes. Relax only after testing a compatible snapshot policy.

Later split fetching into a restricted online disposable and a NetVM-none builder with proxy and other egress denied. Pass a bounded, reviewed source set and signed dependency closure through a separately designed channel. Account for extra permissions and transfer volume. Cargo, Go, npm and similar builds may require vendoring, lockfiles, prefetching toolchains and offline flags. Fail with the missing input instead of enabling network mid-build.

## Local inspection and commit

The target's receiver first validates framing and hashes. A minimal privileged local helper copies from open descriptors into a new root-owned 0700 job directory, creating regular files exclusively with mode 0600, no symlink following or inherited writable handles. Hash while copying, close writers, fsync and compare against locally recorded digests. No builder paths or detached sidecars. Supply read-only descriptors to a sandboxed, unprivileged local inspector with no network, writes, personal data or qrexec access and strict CPU, memory and expansion bounds. The inspector parses **the actual packages** with libarchive and ALPM-compatible metadata handling. This exposes target parsers. Later pacman/libalpm parses the same archives again as root. An independent offline inspection qube would further isolate the first parse.

* Compare .PKGINFO, .BUILDINFO, .MTREE where present and actual entries. Verify name, base, epoch/version/release, architecture (native or approved any), exact runtime closure, provides, conflicts and replacements. Check installed ownership and package collisions. Reject duplicates, absolute or escaping paths, link escapes, devices, unexpected capabilities or setuid files. Bound expanded sizes and file count. Show file additions, overwrites and removals, service units, startup files, sudoers, ALPM hook paths and .INSTALL contents. Identify existing target hooks that would fire. Stop on unexpected or unreviewable behavior. V1 excludes install scripts and new hooks.
* Freeze local paths, inode identities, digests, reasons and current package state. Verify again immediately before use. Serialize qaur jobs, prohibit concurrent updates, use pacman's native lock and abort on state changes. A private directory prevents an ordinary local swap. It cannot defeat an already hostile root or a user with passwordless root.
* Require normal [pacman signature policy](https://man.archlinux.org/man/pacman.conf.5.en). For the prototype allow unsigned local artifacts only under an already effective Optional/TrustedOnly policy with explicit disclosure. Invalid signatures fail. If local signatures are required, stop until an independently trusted publisher can verify and sign. Never weaken SigLevel, add a builder key or trust a claimed signature. No arbitrary URLs, shell interpolation, --overwrite or --noconfirm.
* Preview with local [pacman](https://man.archlinux.org/man/pacman.8.en) -Up and ALPM checks. Run interactive -U for the entire local runtime set, letting pacman resolve missing official runtime dependencies from the approved sync DBs through the wrapper. Never include builder copies of official packages. Require an exact final transaction match, including any official additions. Abort unexpected provider, removal or replacement prompts. A preview is advisory. For v1 require all official dependencies already satisfied. Before expanding, test pacman resolution and use a local ALPM transaction guard if automated enforcement is needed. The human must inspect the real prompt. Keep stdin on a trusted terminal, never connected to RPC output.

Installing may execute scriptlets and hooks as root and enable later execution across every dependent qube. Package scripts and output after confirmation are untrusted. No review step makes the package safe.

## Worked upgrade and receipts

```text
$ qaur upgrade
Lookup: example, libsample (adopted only)
No changes. Installed versions, approved trees and ABI checks agree.
$ qaur upgrade
example 1.4-1 -> 1.5-1   libsample 2-1 unchanged
Changed: PKGBUILD, .SRCINFO, fix.patch removed, new source SHA-256
Build these exact inputs? [y/N] y
Fresh builder: verified libsample recipe, rebuilt build dependency locally
Target inspection: example only, no removals, reason explicit
:: Proceed with installation? [Y/n] y
Recorded example 1.5-1. libsample remains installed as a dependency.
```

The target reads only its registry. A fresh planner checks adopted names and reviewed dependencies. No-op sends no build request, writes no new approval and starts no pacman. For changes repeat the full sequence above, showing all new dependency trees. A build may need an unchanged AUR dependency internally. Do not reinstall it unless selected or required by a changed runtime closure. Cancel at review or while building discards the job. Refuse at the final prompt and keep the last installed receipt. After commit begins follow [recovery](host.md).

Maintain a root-owned registry in /var/lib/qaur, with inert content-addressed trees, approved commits, locks, independently computed artifact hashes, target before/after versions, providers, reasons, builder evidence, timestamp and transaction status. Keep no executable checkout. Atomically replace receipts only after verifying installed state. Expire temporary logs. Audit on each run for manual changes, missing outputs, version reversals and changed source at equal version. Compare recorded linked SONAME requirements and runtime versions after official updates, flag uncertain ABI compatibility, offer `qaur rebuild example` with fresh review even at equal version. Do not skip needed rebuilds on a version match. A deleted AUR entry is orphaned pending review, never automatic removal. Distinguish RPC outage from deletion. If an official package appears, stop AUR tracking pending explicit reviewed transition via a full official transaction, verify ownership and reasons, then retire the record.
