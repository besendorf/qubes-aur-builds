# 5 · Prototype and acceptance plan

**Completed for this RFC:** read-only AppVM observations and pinned source comparison in [baseline](baseline.md), plus the isolated parser fixture below. No target, RPC service, pacman transaction, recovery exercise or live policy test has been performed. All remaining rows are planned tests. Treat failure of an isolation, review or recovery gate as a release blocker.

## Smallest useful experiment

1. **P0, portable.** Freeze one fixture called example. Before the host trial replace it with a named, manually reviewed AUR release and record the actual 40-hex commit, full tree digest, immutable upstream digest, verified keys if signed, version and expected files. Require one output, only official dependencies, no hooks, install scripts, VCS or build-time downloads. The synthetic protocol examples are never valid pins for deployment. Start with a fake worker, byte-stream reader, inert renderer and receipt state machine. No sudo or package installation.
2. **H0, host prerequisite.** Establish the no-NetVM baseline. Demonstrate a manual disposable build of that same pin and one-off transfer only if policy permits. Preinstall compilation dependencies solely in the clean builder image and choose an already satisfied target runtime set. Capture package lists before and after.
3. **H1, host pilot.** Implement only the fixed plan/build service, protected copy, sandboxed inspection and interactive local pacman path. Check pins against an independently prepared fixture. First return inert data, then the real package. Install once on the clone, repeat unchanged, cancel a changed revision, then exercise a controlled interruption and restore. Verify no hidden persistent state.
4. **P2/H2, expansion.** Only after H1 passes, add graph resolution, split selection, AUR dependencies, official runtime resolution, ABI checks and locked upgrades. Version the protocol before encoding new choices. Test a new official runtime package fetched through the proxy. Re-run gates after changes to agent, pacman, paru, qrexec or templates.
5. **Later.** Evaluate independent reproduction, offline builds and optional Salt provisioning. Measure review time, cold-start and build duration, transferred bytes, drift aborts and maintenance cost against the manual baseline before expanding.

## Reproduce the portable policy check

Use an isolated development environment with Python 3 and the upstream parser's dependencies. Point PYTHONPATH to a trusted checkout of [qubes-core-qrexec v4.3.15](https://github.com/QubesOS/qubes-core-qrexec/tree/v4.3.15) at commit `205db68abd6d89dff1bc03bce8ce0c88749b7248`. From this repository run with Python assertions enabled:

```sh
PYTHONPATH=/path/to/qubes-core-qrexec python3 tests/policy.py
```

Measured result **13/13** with synthetic domains, two allows for the same base by name and UUID and eleven denials. This loads only [the draft](drafts/30-qaur.policy). It cannot verify host ordering, package patches, service dispatch, VM creation, network rules or teardown.

## Portable matrix

| ID | Stimulus | Pass condition |
|---|---|---|
| P1 | Parser fixture, default disposable deliberately set to approved base | Only the intended fresh selector and its equivalent UUID pass. Bare selector, wrong base, direct VM, sibling VM, existing disposable, extra argument and reverse call fail. |
| P2 | Replay complete response at every possible short-read boundary, then cut after each byte | Valid bytes reconstruct identically. Every truncation, including missing END, fails with zero installer invocations. |
| P3 | Invalid UTF-8, nested duplicate keys, overflow, oversized header, excessive frames, duplicate index/name, wrong ID, wrong lock, extra byte, early END, nonzero exit after END | Fail before commit, bounded memory and disk, no incomplete stage or receipt. |
| P4 | Flood stderr, hang before/after header, slow drip, fail disk write, cancel during review or receipt | No deadlock, deadlines hold, child reaped. Pre-commit cancellation deletes pending data. Post-commit uncertainty preserves recovery journal. |
| P5 | ANSI/OSC, bidi and malicious paths, recipe with a shell side effect, binary patch | Safe display or explicit rejection. No target sourcing, terminal effects, path creation from labels or silent truncation. |
| P6 | Duplicate entries, link traversal, expansion bomb, wrong arch/base/version, extra debug output, hook, unexpected replacement, new dependency | Inspector rejects and never executes payload. Demonstrate that plausible malicious bytes with matching metadata can still pass structural checks. |
| P7 | Dependency diamond, make/check-only branch, split siblings, shared runtime, epoch, provider tie, cycle, official name collision | Correct closure and reasons or stop with affected edge and required decision. No silent replacement. |
| P8 | Changed tree at same version, stale .SRCINFO, missing key, floating VCS, moved source, divergent DB or ABI | No stale approval. Name affected input, require authenticated key or pinned release, full update and replan as appropriate. |
| P9 | Mock external requests with unrelated foreign packages, manual removals and unavailable AUR | Only explicitly requested/adopted names and necessary dependency queries leave. API failure never implies removal. |

## Real Qubes 4.3 and Arch host matrix

Use unique test names and disposable fixtures. Record redacted policy decisions, distinct VM identities, resource usage, local transaction output, before/after inventories, exit status, receipt and cleanup results. Do not send inventories to an external service.

| ID | Trial | Pass condition |
|---|---|---|
| H0 | Clone NetVM none, cold boot, forced HTTPS, uncached official downloads, normal pacman and Qubes Updater | Proxy path and signatures verified, no temporary NetVM, global proxy export or updater regression. On failure record the first broken boundary and stop. |
| H1 | Exercise each P1 case with actual calls, including bare selector with matching and different defaults, UUID aliases and empty vs nonempty suffix | Only designated caller to fresh approved base succeeds. Direct base and running VM never execute. Verify actual guest UID and effective first rule. |
| H2 | Unrelated qube requests build. Builder requests local.Qaur, an installer, shell, Filecopy or proxy toward unauthorized targets | Denied without execution. Audit other policies separately. No installer endpoint exists. Test private IPv4/IPv6, LAN, DNS, metadata and public egress using controlled endpoints. |
| H3 | Install single pinned release then run upgrade unchanged | Two distinct disposables on install, one planner on no-op. One reviewed transaction total. No second build, no network change and no worker files on next boot. |
| H4 | Change upstream tip after approval, alter DB snapshot, change installed state, replace staged file or race a second updater | Abort on observed drift or prevent replacement. No changed bytes installed. Review anew after resynchronization. |
| H5 | Force failed build, oversized/truncated response, bad hash, stderr flood, user refusal, caller crash or stuck worker | No install. Check incomplete staging removed, all children gone and resource limits respected. A leaked worker fails the gate. |
| H6 | Valid and invalid official signatures, local Optional versus Required, new/expired source key, floating VCS or cycle | No trust bypass. Reject unsigned output under Required. Stop unsupported cases with specific remediation before install. |
| H7 | Later graph version with AUR runtime dependency, new official runtime, official build tool and unselected split output | Only selected and required runtime packages persist. Verify official download via proxy, dependency reasons and no debug/build-only residue. |
| H8 | Simulate ABI break, deleted AUR entry, same-version edit and migration to official repo | Rebuild prompt, orphan warning, fresh review and explicit transition respectively. Never auto-remove or downgrade. |
| H9 | On a sacrificial clone simulate a failing post-transaction hook, interrupted commit and failed reason write separately | Capture actual package DB, files and hook state even on misleading exit codes. No blind retry. Demonstrate [restore](host.md) by booting a stopped test dependent on the good clone and verifying known versions and service health. |
| H10 | Remove pilot and reboot | No new grants, handlers, children or staging left. Known-good dependents run. Standard no-NetVM updates still work. |

**Unverified assumptions to close.** Actual template cause, dom0 parser version and policy precedence, updater command path, disposable account startup, inherited firewall and storage behavior, lossless binary and exit propagation, cleanup after disconnect, practical limits, compatibility of strict snapshot matching and native pacman preview versus final transaction. The pilot cannot be promoted on portable results alone.
