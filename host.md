# 4 · Host runbook for a future prototype

**Unexecuted host instructions.** Use a test host, a known-good backup and non-sensitive clones. The client and service described here still need implementation. Do not copy the repository to dom0. Review and enter only the policy there. Keep original template, normal Qubes updater, proxy policy and upstream repositories unchanged.

## Prepare and discover

1. Follow [baseline discovery](baseline.md). In dom0 check the installed qrexec policy package version with `rpm -qa | grep qrexec`, installed command help, available labels, NetVMs, template provenance, storage headroom and effective rules. The guest version does not establish the dom0 version. Confirm no existing local.Qaur service or policy overlaps. Save dependent qube names and their template assignments locally. Shut down the original cleanly before cloning.
2. With example names in dom0, run the following **only in a future pilot**. Confirm that arch-clean is a separate verified Arch template with equivalent repos and architecture. Never derive the trusted builder from the suspect target.

```sh
qvm-clone arch-original arch-aur-test
qvm-prefs arch-aur-test netvm none
qvm-prefs arch-aur-test netvm
qvm-clone arch-clean arch-build-clean
qvm-prefs arch-build-clean netvm none
```

3. Complete diagnostics and migration on arch-aur-test. If untrusted, substitute a clone of arch-clean for the target. Fully update both templates independently via Qubes tooling. On arch-build-clean install base-devel, git, required public keyrings and audited worker dependencies via the standard proxy in a full upgrade. Keep repo priority, target architecture and the approved build profile compatible. Leave the template shut down after provisioning.
4. Future package layout in arch-build-clean: a root-owned executable /etc/qubes-rpc/local.Qaur, immutable to the worker user, a fixed worker binary under /usr/lib/qaur and dedicated unprivileged user aurbuild. Give it a fresh disposable working directory, no sudo, admin groups or inherited credentials. Prefer preinstalled official dependencies in phase one, so no privileged worker helper is needed. A later dependency installer adds a local privilege boundary **inside the disposable only**. It must validate package identities, input paths and fixed pacman operations. Never grant a shell. Ensure a no-login account setting does not break service startup on this agent version.
5. On arch-aur-test alone, install the future reviewed client and a minimal root-owned staging helper via a trusted local package. Use existing interactive administration for that helper and pacman. No new passwordless sudo rule. Create /var/lib/qaur with mode 0700 owned by root. Keep the unprivileged front end separate from the helper. Install no inbound service on this template.
6. In dom0 create the disposable template while stopped. sys-aur-egress represents an existing separately verified restricted firewall path. Substitute the actual name. Do not boot with permissive defaults.

```sh
qvm-create --class AppVM --template arch-build-clean --label red aur-build-dvm
qvm-prefs aur-build-dvm netvm sys-aur-egress
qvm-prefs aur-build-dvm template_for_dispvms True
qvm-prefs aur-build-dvm
qvm-firewall aur-build-dvm list
```

Keep the AppVM's inherited private state clean. Never use it interactively for builds. No persistent writable caches, personal data, SSH/GPG agents, release signing keys, mounted devices, GUI automation or shared workspaces. Audit actual child properties and egress, including DNS and IPv6. Enforce upstream in a trusted network qube. Default deny, allow necessary resolver and public HTTPS destinations where practical. Block private, link-local, metadata, LAN, VPN, management and organization ranges including public infrastructure addresses. Check redirects and DNS rebinding at connection time. Static IP rules need maintenance with CDNs. A dedicated filtering gateway may be necessary. Block alternate RPC routes to proxy, file, credential and shell services for this builder where existing policy permits them. Set CPU, RAM, disk and time budgets and verify disposal. Do not change the target's default disposable.

## Exact policy draft

[30-qaur.policy](drafts/30-qaur.policy) for /etc/qubes/policy.d in dom0, after adapting names and checking ordering:

```text
local.Qaur * * @dispvm deny
local.Qaur + arch-aur-test @dispvm:aur-build-dvm allow user=aurbuild
local.Qaur * * * deny
```

Rules are first match. Inspect earlier wildcard rules, includes, runtime overrides, same-name files and compatibility policy. Choose a free filename that precedes any rule that could allow the service. Validate with the host's policy tooling before enabling. The first line deliberately rejects bare @dispvm even when the caller's default resolves to the same base. The second matches an empty argument, represented by +, and the explicit disposable selector. The last denies all other arguments, callers and destinations for this service. A name and its UUID can designate the **same** base. Protect the base against renaming, replacement or unauthorized reconfiguration. Revalidate identity after lifecycle changes.

The [4.3.15 parser](https://github.com/QubesOS/qubes-core-qrexec/blob/v4.3.15/qrexec/policy/parser.py) distinguishes a disposable selector from an existing VM. A literal aur-build-dvm, a running disp1234, another base, @default and @adminvm do not match the allow. The prefix is not a wildcard for all DispVMs. No caller-supplied redirect, target chooser or service suffix. Verify QREXEC_REMOTE_DOMAIN against the configured caller and require QREXEC_SERVICE_ARGUMENT absent or empty, reject extra nonempty argv and full-name variants. Accept only the fixed service with implicit or explicit empty argument. Install no argument-specific handlers. Never pass arguments through a shell. See [agent execution](https://github.com/QubesOS/qubes-core-qrexec/blob/v4.3.15/libqrexec/exec.c) and [Qubes RPC policy](https://doc.qubes-os.org/en/r4.3/developer/services/qrexec.html).

**Permission delta.** Any process able to use qrexec in arch-aur-test can request this one service and consume a fresh worker's capacity. The worker has restricted Internet access and returns bytes on that call. No Filecopy, RunCommand, VM management, reverse installation, key access or new UpdatesProxy grant. The rules govern only local.Qaur. Existing permissions for other services still matter. dom0 is trusted and not confined by guest policy. Audit any existing permissive Filecopy, shell, custom admin or installer rules and refuse deployment if reverse access is possible. No local.QaurInstall service exists.

No NetVM does not imply no egress. A proxy-aware application may reach external sites using the pre-existing Updates Proxy. The new service adds a channel via names, pins, timing and repeated calls. Bound and validate requests on both ends, derive AUR hosts from configuration, disallow caller-provided URLs, files, shell fragments and environment, minimize logs and limit concurrency. A compromised caller can encode data even in legal names and a compromised worker can ignore its checks. Per-worker limits cannot stop concurrent fresh calls from a hostile template. Require host resource controls or change allow to a separately tested fixed-destination ask policy if this risk is unacceptable.

## Verify and operate

In dom0 first evaluate without launching services, using installed syntax. Check status and effective rule. These are sample cases, not a substitute for [the matrix](tests.md).

```sh
qrexec-policy-exec --just-evaluate arch-aur-test @dispvm:aur-build-dvm local.Qaur
qrexec-policy-exec --just-evaluate arch-aur-test aur-build-dvm local.Qaur
qrexec-policy-exec --just-evaluate arch-aur-test @dispvm:aur-build-dvm local.Qaur+install
qrexec-policy-exec --just-evaluate personal @dispvm:aur-build-dvm local.Qaur
```

Only the first may succeed. Confirm with real calls and harmless fixtures from actual guest contexts. Verify the guest user, argument handling, distinct child identities, actual template chain, exit propagation and disappearance in dom0. Test success, EOF, timeouts, hung service, caller death and failed start. Normal [disposable creation](https://github.com/QubesOS/qubes-core-qrexec/blob/v4.3.15/qrexec/tools/qrexec_policy_exec.py) and cleanup belong to Qubes. If a job survives disconnect, identify its precise child by lifecycle records and stop that child from dom0. Never kill all disposables or the base. Treat a leaked child as a failed test. See [customization](https://doc.qubes-os.org/en/r4.3/user/advanced-topics/disposable-customization.html) and [lifecycle](https://doc.qubes-os.org/en/r4.3/user/how-to-guides/how-to-use-disposables.html).

## Recovery and removal

Before a real install shut down the known-good target, clone it to arch-aur-good, verify the clone and test a non-sensitive dependent. Do not rely on an untrusted pre-migration clone for recovery. Keep production dependents off the pilot. After a successful maintenance window shut down the updated template and restart dependent qubes to take the new root filesystem. Restart disposable bases as appropriate and recreate children.

**After pacman starts** a failure can leave installed files, executed hooks or changed reasons even on a nonzero exit. Do not automatically retry, roll back files individually or report “nothing changed”. Prevent new dependent starts, preserve the intent journal, pacman log, stderr and status. Check active transactions before touching any lock. Compare `pacman -Q`, `pacman -Qqe`, `pacman -Qqd`, `pacman -Dk` and targeted `pacman -Qkk example` against the pre-state. Check hook outcomes separately. Record installed, missing, changed and unknown items even if only the reason update failed. An uncertain or hostile target cannot attest to its own integrity.

Prefer restore for interrupted writes, suspected compromise or inconsistent databases. Shut down affected dependents and failed template. In dom0 repoint each stopped dependent, e.g. `qvm-prefs work-test template arch-aur-good`, verify the property, restart it and check package versions and services. Quarantine the failed template. Changes to private volumes, secrets or outside systems survive a template rollback. Restore or rebuild affected qubes separately and rotate exposed credentials if needed.

**Remove** the new allow first, keeping a deny while checking for broader fall-through. Drain calls and verify no remaining children. Remove the client/helper and registry only after preserving necessary receipts and resolving incomplete installs. Removing qaur does not uninstall managed packages. Review those separately or switch back to a clean template. Check no dependents or defaults reference the pilot qubes. Retire the stopped disposable base, then the dedicated builder template and unused test clone through Qubes Manager. Remove pilot-only network rules and the policy file once safe. Recheck denials and normal Qubes updates with NetVM none. Keep the known-good backup until recovery is validated.
