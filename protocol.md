# 3 · local.Qaur wire draft v1

One binary request and one binary response per call. Client invokes the fixed argv `qrexec-client-vm @dispvm:aur-build-dvm local.Qaur` with pipes, no PTY and no shell. No package name in the service argument. The service reads only stdin and writes protocol bytes only to stdout. The client closes request stdin after writing. Do not detach or interpret early process creation as success.

## Envelope

All lengths unsigned big-endian. Each direction starts with four ASCII bytes `QAUR`, one version byte `01` (hex), a u32 JSON header length and exactly that many UTF-8 bytes. Request ends there. A success response carries the following sequence after its header.

| Frame | Layout and meaning |
|---|---|
| DATA | byte 0x01, u16 index, u32 chunk length, raw bytes. Zero-based manifest order, one contiguous object at a time, no gaps, no interleaving. Each chunk 1–65536 bytes. Sum must equal that object's declared size. Empty recipe file uses no chunks. |
| END | single byte 0x00, then immediate EOF. Mandatory even for an empty success or error. |

The header is the manifest. An error has no objects or DATA and requires a nonzero process exit. Logs are never DATA. Capture subprocess output separately. The service can write bounded diagnostics to stderr, with no expectation that all remote stderr reaches the caller. Drain local qrexec stderr concurrently, escape and label it, cap at 1 MiB and abort on excess. Never merge streams, display raw output or use logs for any decision. Structured error codes remain on stdout. While waiting for a manifest show local elapsed time. The worker must finish and stat/hash outputs before sending it.

### Examples

JSON header examples only, shown pretty-printed. IDs, lengths and digests are synthetic. A plan for a single base:

```json
{"op":"plan","id":"0123456789abcdef0123456789abcdef","arch":"x86_64","names":["example"]}
```

A later request after the target validates the plan, computes the lock and records approval:

```json
{
  "op":"build","id":"fedcba9876543210fedcba9876543210","arch":"x86_64",
  "names":["example"],
  "pins":[{"base":"example","commit":"1111111111111111111111111111111111111111"}],
  "lock":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
}
```

Successful build manifest:

```json
{
  "op":"build","id":"fedcba9876543210fedcba9876543210","status":"ok",
  "lock":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "objects":[
    {"kind":"package","name":"example","version":"1.4-1","arch":"x86_64",
     "size":123456,"sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}
  ],
  "builtWith":{"pacman":"7.1.0-1","gcc":"15.1.1-1","zlib":"1.3.1-2"}
}
```

Failure, followed by END, EOF and nonzero exit:

```json
{"op":"build","id":"fedcba9876543210fedcba9876543210","status":"error","code":"LOCK_CHANGED","base":"example"}
```

### Schema and binding

* Accept exactly the fields illustrated for each variant. The plan success variant has op, id, status ok, lock, inputs and objects. Plan objects are records with kind recipe, base, path, mode (100644 or 100755 as strings), size and sha256. Paths are relative review labels only. Require PKGBUILD and .SRCINFO per base. Compute each tree digest over the sorted array of path, mode, size and locally verified SHA-256 records. Include empty files. Reject path collisions, dot or parent components, backslashes and control characters. Store by local index.
* Define inputs as an object containing arch, names (sorted requested outputs), bases (sorted base, commit, tree digest records), sources (base, URL, SHA-256, full fingerprint or null), edges (from output, dependency constraint, role runtime/make/check, chosen provider, origin, exact version), outputs (base, name, version, arch, role), repos (ordered name and DB SHA-256 records), tools (name to version map) and config (SHA-256 of agreed build settings). Sort unordered record arrays by canonical record bytes, reject duplicates. For v1 require deterministic resolution, no discretionary providers, static release inputs and identical repository snapshots. Hash RFC 8785 canonical JSON of inputs with SHA-256. Recompute from received records and actual tree bytes. Compare declarations with .SRCINFO, local repo data and review. Bind the resulting lock locally to the target state, approved return set and fresh request ID.
* The second disposable derives the same inputs from pins and names under the same fixed profile, recomputes the lock before executing any recipe and stops on drift. It needs no prior disposable disk, target inventory or arbitrary fetch URL in the request. A future graph version must explicitly encode provider choices and which unchanged outputs to omit. Do not infer either from the build VM's installed packages. A hash echo cannot prove compliant execution.
* Use a new random 128-bit ID per call. Require exact id, op, version and lock equality where applicable. SHA-256 fields are 64 lowercase hex characters, Git IDs here are 40 lowercase hex. Names match ASCII `[a-z0-9][a-z0-9@._+-]{0,63}`. Architecture is x86_64 for requests, x86_64 or reviewed any for outputs. Versions are bounded printable Arch version strings validated with ALPM conventions. Only plan and build are valid. Error code is one of INVALID, MISSING, CYCLE, KEY_REQUIRED, LOCK_CHANGED, LIMIT, BUILD_FAILED. Map to trusted local explanations and reject unknown variants. No free-form command or environment field.

## Resource limits and state machine

Proposed caps, to measure in the pilot. Reject unsupported jobs without automatic retries.

| Scope | Hard limit |
|---|---|
| Request / response header | 16 KiB / 256 KiB. JSON depth 10, 8192 values, string 2048 bytes, path 256 bytes. Strict UTF-8, no BOM, duplicate keys, unknown fields, floats, negative sizes, null outside specified fields or trailing JSON. |
| Work | One active job per client, 16 names, 16 bases, 256 graph edges, 128 sources. Pilot restricts to one name and base. |
| Plan | 256 files, 1 MiB each, 8 MiB total |
| Build | 16 packages, 256 MiB each, 512 MiB total, 32768 frames. Limit expanded data to 2 GiB and 100000 entries per job, 512 MiB inspection memory and 120 s inspection time. |
| Time | 30 s to send, 5 min plan or 60 min build including startup and first byte, 30 s idle after first response byte, 5 s for exit after EOF. Monotonic deadlines, no extension by log traffic. Independent worker watchdog. |

Validate lengths before allocation with checked addition and a remaining-byte budget. Reject early EOF, duplicate object identities, unexpected kinds, mismatched counts, undeclared split/debug outputs, wrong order, overrun, empty packages, digest mismatch, late bytes and missing END. Read exact lengths across arbitrary short reads. Use quota-limited storage, reserve space and fail closed on write/sync errors. Never take a filename from the builder. Never unpack an outer tar or run a command from the manifest.

Success requires all objects verified, END, EOF, drained stderr, **and** zero client exit before inspection. A nonzero exit after apparently complete bytes invalidates everything. A late worker failure after a partial manifest closes the stream with failure, never appends an error into binary data. On denial, malformed response, timeout, cancellation or transport loss, invalidate approval, close pipes, terminate/reap the local child with a short grace then kill it if necessary and delete the job directory by trusted directory handles. Check disposable disappearance in dom0 during tests. A hostile worker can outlive a broken channel. Use the [host cleanup procedure](host.md) if needed. No VM management permission in the target. On startup reap only verified abandoned pre-commit directories. Preserve the journal and quarantine ambiguous post-commit state for recovery.
