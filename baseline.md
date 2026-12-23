# 1 · Establish the baseline

## Evidence and limits

The accessible Arch environment identified itself via `qubesdb-read /qubes-vm-type` as **AppVM**. Neither the affected TemplateVM nor dom0 was available here. The reported failure with NetVM none remains **unconfirmed**. No live package transaction, service change or host policy edit was made.

| Local read-only check | Result in that AppVM |
|---|---|
| Installed packages | qubes-vm-core and qubes-vm-networking 4.3.48-1, qubes-vm-qrexec 4.3.15-1, pacman 7.1.0.r9.g54d9411-4, paru 2.1.0-2 reporting libalpm 16.0.1 |
| Agent comparison | Byte matches to upstream v4.3.48 for qubes-sysinit.sh, misc-post.sh, update-proxy-configs, forwarder socket and service template. The sudo drop-in was unreadable directly. Effective defaults from sudo -nl included the expected final secure_path. |
| Boot and lookup | No updates-proxy-setup marker, inactive socket, no generated wrapper or profile snippet. Shell resolved /usr/bin/pacman. Last sudo path started /run/qubes/bin. Forced proxy HTTPS failed with curl exit 7 at loopback, before qrexec or TLS. Consistent with AppVM defaults. |
| Local configuration | No active XferCommand. Qubes options and current repo includes, multilib enabled, .pacnew present. LocalFileSigLevel resolved to PackageOptional and PackageTrustedOnly. Package names from the local inventory were not sent to any lookup service. |

[Agent defaults](https://github.com/QubesOS/qubes-core-agent-linux/blob/v4.3.48/vm-systemd/qubes-sysinit.sh) enable setup by default for TemplateVMs. A missing explicit feature alone proves nothing. [misc-post](https://github.com/QubesOS/qubes-core-agent-linux/blob/v4.3.48/vm-systemd/misc-post.sh) invokes [the generator](https://github.com/QubesOS/qubes-core-agent-linux/blob/v4.3.48/network/update-proxy-configs#L76-L138). It also recognizes legacy yum-proxy-setup. For Arch it writes a profile PATH snippet and a wrapper that defaults ALL_PROXY and NO_PROXY for the real pacman process. Existing values can win. [Arch sudo defaults](https://github.com/QubesOS/qubes-core-agent-linux/blob/v4.3.48/archlinux/PKGBUILD.qubes-secure-path.sudo) prepend the same directory. The [socket](https://github.com/QubesOS/qubes-core-agent-linux/blob/v4.3.48/vm-systemd/qubes-updates-proxy-forwarder.socket) requires the setup marker and absence of the server marker. Its [service](https://github.com/QubesOS/qubes-core-agent-linux/blob/v4.3.48/vm-systemd/qubes-updates-proxy-forwarder%40.service) calls qubes.UpdatesProxy with an empty target.

## Diagnose in order

Record timestamps, exit status, first failing boundary and redacted errors locally. Discover example names in dom0 with `qvm-ls --fields NAME,CLASS,TEMPLATE,NETVM`, `qvm-prefs arch-original`, `qvm-service arch-original`, `qvm-features arch-original` and `qubes-prefs`. Check the actual template of each dependent AppVM. Look up updatevm and default_dispvm separately. The effective proxy redirect decides the server. Compare original and [clone](host.md) properties, tags and policy because a name-specific rule may behave differently. Capture read-only observations before changing anything. Run active trials only on the isolated clone.

**Template shell, same login and privilege path that failed**

```sh
qubesdb-read /qubes-vm-type
pacman -Q qubes-vm-core qubes-vm-networking qubes-vm-qrexec pacman paru
pacman -Qo /usr/lib/qubes/update-proxy-configs
pacman -Qkk qubes-vm-core qubes-vm-networking
ls -l /run/qubes-service/{updates-proxy-setup,qubes-updates-proxy}
systemctl status qubes-misc-post.service qubes-updates-proxy-forwarder.socket
systemctl cat qubes-updates-proxy-forwarder.socket qubes-updates-proxy-forwarder@.service
ss -ltn 'sport = :8082'
ls -l /run/qubes/bin/pacman /etc/profile.d/qubes-proxy.sh
cat /run/qubes/bin/pacman /etc/profile.d/qubes-proxy.sh
printf '%s\n' "$PATH"
type -a pacman paru
sudo -l
sudo sh -c 'printf "%s\n" "$PATH"; command -v pacman'
pacman-conf --repo-list
pacman-conf XferCommand SigLevel LocalFileSigLevel
journalctl -b -u qubes-misc-post.service -u 'qubes-updates-proxy-forwarder*'
```

Compare installed files with the matching agent tag (strip the Arch pkgrel, verify the packaging source and downstream patches). Compare sudoers includes and effective defaults, aliases, stale shell command hashes, non-login updater PATH, absolute pacman paths, paru PacmanBin/config, proxy variable **names** in both environments, package hooks, systemd overrides, mirror lists, nested Include files, IgnorePkg, custom downloaders, .pacnew and local repositories. Never publish credentials or raw configuration. Check that the generated wrapper is trusted and executable before using it.

**Separate transport from package management**

```sh
curl -q --noproxy '' --proxy http://127.0.0.1:8082 --max-time 20 -fsSI https://archlinux.org/
```

Repeat for an actual configured HTTPS mirror and the Qubes repository, using a small GET if HEAD fails. Keep TLS validation on. In dom0 inspect the ordered policy and includes under /etc/qubes/policy.d and /run/qubes/policy.d, including compatibility rules. Check `qrexec-policy-exec --just-evaluate arch-aur-test @default qubes.UpdatesProxy` against installed help. Correlate a live request with policy daemon logs, the selected destination, its qubes-updates-proxy service, listener, DNS and outbound access. An evaluation alone does not test the server.

| First failure | Next action on the clone |
|---|---|
| Marker or wrapper missing | Check VM class, disabled service, conflicting server marker, generator ownership and boot journal. Restore only a confirmed deviation from the packaged defaults and reboot. Never maintain generated files by hand. |
| Loopback refused | Check socket enablement, both conditions, bind errors and competing listeners. |
| Listener accepts but proxy fails | Separate qrexec denial/wrong redirect from proxy refusal, blocked host, DNS, clock, CA or mirror failure using correlated logs. Preserve routing and anonymity policy. |
| HTTPS works | On a restorable clone compare explicit `sudo /run/qubes/bin/pacman -Syu`, normal `sudo pacman -Syu` and normal Qubes Updater on equivalent starting states. Confirm actual downloads, signature checks and logs. A cached or query-only result is insufficient. Compare wrapper selection, downloader, DB locks, keyring and mirror errors. |
| Official updates pass, paru fails | Identify AUR RPC, Git, source download, key retrieval or makepkg stage separately from pacman. The wrapper does not automatically proxy those programs. |

Do not run a standalone database refresh followed by selective upgrades. Do not set global proxy variables, replace /usr/bin/pacman, disable signatures or grant temporary networking. Stop the prototype if either normal official update route still fails. [Qubes software installation and proxy model](https://doc.qubes-os.org/en/r4.3/user/how-to-guides/how-to-install-software.html)

## Migration

On the clone keep `pacman -Qm`, `pacman -Qqe`, `pacman -Qqd`, local package metadata, logs and previous recipe checkouts private. Foreign means absent from current sync databases. It includes local builds, dropped packages and disabled repos. Cross-check package bases, origin, history, versions and install reasons. Query externally only names individually selected for investigation. Proposed `qaur adopt example` shows the candidate base, split name, installed version and reason, asks permission to disclose that name, then requires full review and a rebuild before recording a trusted baseline. Until then label it pending. Never automatically adopt, remove or upload the list. If past root installs are suspect, start from a verified clean template, reselect packages from a reviewed list and audit dependent private volumes separately. Do not migrate old binaries, home directories or helper caches blindly.

## Reuse and version limits

Checked the installed paru version and help against [v2.1.0 dispatch](https://github.com/Morganamilo/paru/blob/v2.1.0/src/lib.rs), [order](https://github.com/Morganamilo/paru/blob/v2.1.0/src/order.rs), [download](https://github.com/Morganamilo/paru/blob/v2.1.0/src/download.rs), [installer](https://github.com/Morganamilo/paru/blob/v2.1.0/src/install.rs) and [argument parsing](https://github.com/Morganamilo/paru/blob/v2.1.0/src/command_line.rs). This is source inspection, not an end-to-end execution trace. Recheck package patches, `paru -V`, help, config and trace child processes in a throwaway VM after each version change.

| Controlled disposable operation | Scope |
|---|---|
| `paru -Ss --aur example`, `paru -Si --aur example` | Search/info via metadata. No install or recipe evaluation in these ordinary paths. |
| `paru -Po example` | Resolver order, missing edges and conflicts using that VM's ALPM state and AUR metadata. Advisory only. It can omit dependencies satisfied there. |
| `paru -G --aur example`, `paru -Gp --aur example` | Fetch a checkout or print the current PKGBUILD. Neither ordinary path builds or installs. Print omits companion files. Neither pins review to a future checkout. |
| `paru -B dir` without -i, `paru -S --noinstall example` | Can skip target installation, still evaluate recipes and may install dependencies. The latter flag is source-visible in this release. `-Sw` rejects AUR builds. Plain paru, -Syu and -S are installation paths. |

Assume clean config, no custom PKGBUILD repos, hooks, pager, Git filters or inherited helper settings. [Local repos](https://github.com/Morganamilo/paru/blob/v2.1.0/src/pkgbuild.rs) may generate .SRCINFO via makepkg. Avoid broad upgrade queries such as paru -Qua on the target. Prefer narrowly scoped [AUR RPC](https://aur.archlinux.org/rpc) plus pinned Git and static .SRCINFO parsing in the worker. Use libalpm/vercmp locally. [makepkg](https://man.archlinux.org/man/makepkg.8.en) and [devtools](https://man.archlinux.org/man/makechrootpkg.1.en) provide build and clean chroot primitives. A chroot inside the disposable improves dependency hygiene at extra setup cost.

[Qubes Builder v2](https://github.com/QubesOS/qubes-builderv2/tree/main/qubesbuilder) has Qubes executors and Arch build, chroot, signing and publication plugins. Reuse its separation of roles. Its release pipeline and broader executor permissions exceed this job. [Qubes update Salt states](https://github.com/QubesOS/qubes-mgmt-salt-dom0-update/tree/main/update) address normal updates. The [AUR guidance](https://wiki.archlinux.org/title/Arch_User_Repository) is background reading. No reviewed component alone supplies this approval and transfer contract.
