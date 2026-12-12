# QNX 8 Environment Record

**Status:** SDK installed; x86-64 QEMU smoke checks passed at two source
revisions (2026-11-30 and 2026-12-07, see below); six fixed scenarios plus the
invalid-identifier case are byte-for-byte identical between host and QNX
(2026-12-12, see below); AArch64 runtime image still blocked by a missing
startup binary.
**Recorded:** 2026-11-30; reverified against the current source revision on
2026-12-07; host/QNX output compared byte-for-byte on 2026-12-12.

This note records the QNX setup, cross-compilation, and first target-runtime
smoke checks for the Recovery Witness native bench. The SIFT VM runs Ubuntu and
contains the QNX Software Development Platform (SDP); an x86-64 QNX 8 image
was generated and booted under QEMU. The results below distinguish those smoke
checks from full backend conformance.

## 2026-12-07 reverification against the current source revision

The 2026-11-30 run below recorded source SHA-256 `28b3f2fb...`. The repository
source changed the same day in a later commit
(`0b66011`, "security: mitigate quarantined red-team findings", part of the
symlink-safe `O_EXCL` write hardening), replacing a portable `std::ofstream`
write in `write_oracle()` with raw `::open`/`::write`/`::close`/`::unlink`
calls. That change was never re-verified on QNX. This section closes that gap
against `src/ecu_bench.cpp` as it stood before this section's fix
(SHA-256 `3a14b662027bf55c7704312ad757b5653dd84ff678af55b441f1539f76332e41`).

**Compile failure found and fixed.** That revision failed to cross-compile
with the exact 2026-11-30 command (`q++ -Vgcc_ntox86_64_gpp -std=c++17 -Wall
-Wextra -Wpedantic -Werror`): QNX's `<unistd.h>` hides the `fork()` prototype
under strict ISO C++17 (`__STRICT_ANSI__`), which breaks its own
`<sys/process.h>` (`vfork()` calls `fork()` without a visible declaration).
This is a QNX header interaction exposed by the new raw POSIX calls, not a bug
in the hardening commit itself.

`-std=gnu++17` (GNU extensions on) compiles cleanly but conflicts with this
project's `CMAKE_CXX_EXTENSIONS OFF` policy. `-D_QNX_SOURCE` (QNX's own
documented macro for exposing POSIX extensions under strict ANSI mode) is the
fix kept, but only works defined before the *first* transitive inclusion of
`<unistd.h>` — `<filesystem>`, already first in this file, drags it in before
the macro would have taken effect if placed next to the other POSIX includes.
`src/ecu_bench.cpp` now opens with:

```cpp
#ifdef __QNX__
#define _QNX_SOURCE
#endif

#include <filesystem>
...
```

so the fix travels with the source and no out-of-band compiler flag has to be
remembered on a future QNX build. Current source SHA-256:
`60519d5cb97ab9a82b36da1c9d0b77cb71afc4ff6abae97dbca62f0c3d4c2d3b`.

**QEMU image recovery.** The VM's root filesystem was separately found
corrupted (unrelated to this source change; fixed with a manual `fsck -y`
during this session) and the retained image's `output/disk-qemu.vmdk`
descriptor was left as 512 bytes of blank content after that disk damage, so
QEMU could no longer parse it. The underlying raw disk
(`output/disk-qemu`, a valid DOS/MBR image) was intact; booting now requires
pointing at it directly with an explicit format:

```sh
-drive file=output/disk-qemu,if=ide,id=drv0,format=raw
```

The host bridge `br0` also did not survive the VM reboot and was recreated
with `brctl addbr br0 && ip addr add 172.31.1.1/24 dev br0 && ip link set br0
up` before relaunching QEMU. The guest network interface is named `vtnet0`
(the 2026-11-30 note below says `vtnic0`; that name does not exist on this
guest, and the correct interface was found at this session).

**Results at the current revision**, from a target run with case ID
`qnx-smoke-20261207` (all exit statuses observed on the QNX serial console):

| Check | Exit status |
| --- | --- |
| `--help` | 0 |
| `power_drop` | 0 |
| `message_loss` | 0 |
| `recovery_incomplete` | 0 |
| `nominal_exchange` | 0 |
| `partial_capture` | 0 |
| `divergent_trace` | 0 |
| invalid case-id rejection | 1, with the expected stderr message |

The fetched guest binary's SHA-256
(`b9dcd39b207a28d55cf4e85b05344cd7bc3f1f510e4c10e393f03b093c3e1cde`) was
recorded on the host immediately after compilation, before transfer. It was
compiled once from the pre-fix source with the external `-D_QNX_SOURCE` flag
to confirm the diagnosis, then independently reproduced byte-for-byte from the
final source with the fix moved into the file and no external flag — the same
artifact either way, now tied to the committed, self-contained source above.
This reverification used the same manual QEMU/curl smoke procedure as
2026-11-30, documented below; it was not compared byte-for-byte with host
fixture output, and the same unresolved items in "What remains unverified"
still apply.

## VM and SDK

| Item | Observed value |
| --- | --- |
| Virtual machine | `siftworkstation` |
| Guest OS | Ubuntu 24.04.4 LTS, x86-64 |
| QNX SDP | 8.0, installed at `~/qnx800` |
| Environment script | `~/qnx800/qnxsdp-env.sh` |
| Host tools | `~/qnx800/host/linux/x86_64` |
| Target root | `~/qnx800/target/qnx` |
| C++ driver | `q++` |
| QNX CMake | Not installed in the VM at the time of this check |

The Ubuntu SIFT VM is reachable from the development host through VirtualBox
NAT forwarding on `127.0.0.1:2222` to guest SSH port 22. Connect with:

```sh
ssh -tt -p 2222 sansforensics@127.0.0.1
```

The login user is `sansforensics`. The maintainer identifies the SIFT lab VM
password as the public training value `forensics`; it is for the Ubuntu VM only,
not the QNX guest. Enter it at the SSH prompt rather than embedding it in a
command. QNX guest TCP port 22 refused connections during this session.

Load the SDK environment in a VM shell before using its compiler:

```sh
source ~/qnx800/qnxsdp-env.sh
```

The observed compiler targets include:

- `gcc_ntox86_64_gpp`
- `gcc_ntoaarch64le_gpp`

The same installation also reports the corresponding C and C++ ABI variants.

## Installation history

The first Software Center install attempts failed. The transcript recorded an
empty/corrupt cached package and an unactivated Education Developer license.
Seventeen zero-byte `.qpkg` files were moved out of the active package cache;
the cache was later moved aside after a retry failed on a missing package.
After license activation and a clean cache fetch, Software Center reported
installation complete. The installed SDK environment then exposed `qcc` and
`q++` for both x86-64 and AArch64.

The temporary `~/.qnx-clt.opts` file containing Software Center login options
was removed after installation. The VM retains `~/qnx-cache-vacios`,
`~/qnx-cache-backup`, and `~/qnx-install.log` as local installation artifacts.
No QNX license key, activation email, or QNX account identifier is recorded
here. Do not copy the raw local installation transcript into this repository;
it contains a license activation value.

## Cross-compilation evidence

The current repository source `src/ecu_bench.cpp` was copied to
`~/qnx-smoke/ecu_bench.cpp` inside the VM. Its SHA-256 matched the repository
source at transfer time:

```text
28b3f2fbf694991d5158a1de0b2e4ad7a4493ded8b5e5a895ed9b031df53ba37
```

Both builds completed without compiler or linker diagnostics using C++17 and
warnings as errors:

```sh
q++ -Vgcc_ntox86_64_gpp -std=c++17 -Wall -Wextra -Wpedantic -Werror \
  ecu_bench.cpp -o ecu_bench-x86_64
q++ -Vgcc_ntoaarch64le_gpp -std=c++17 -Wall -Wextra -Wpedantic -Werror \
  ecu_bench.cpp -o ecu_bench-aarch64
```

`file` identified the results as 64-bit QNX ELF binaries for x86-64 and
AArch64, both dynamically linked with `/usr/lib/ldqnx-64.so.2` as the
interpreter. A separate minimal `hello.c` smoke source also compiled for both
targets.

## QEMU runtime smoke check

The image in `~/qnx-qemu-x86_64` was generated and started with:

```sh
source ~/qnx800/qnxsdp-env.sh
mkqnximage --force --type=qemu --arch=x86_64 --ssh-ident=none --noprompt
mkqnximage --run=-h
```

The serial log reached `Startup complete` and reported `QNX 8.0.0 x86pc
x86_64`. Immediately after `---> Starting sshd`, the boot logged
`Memory fault (core dumped)`. The QNX data partition contains
`/data/var/dumper/sshd.core`, and `pidin ar` showed no live `sshd`; this
identifies the process that faulted, but not the cause. The guest shell and
`qconn` were available on the serial console. The guest received
`172.31.1.136` and answered ping; TCP port 22 refused connections. The core
file remains on the guest and has not been analyzed.

For an interactive shell, I started the same disk and IFS directly with QEMU,
using its serial port for the console:

```sh
qemu-system-x86_64 -smp 2 --cpu max -m 1G \
  -drive file=output/disk-qemu.vmdk,if=ide,id=drv0 \
  -netdev bridge,br=br0,id=net0 \
  -device virtio-net-pci,netdev=net0,mac=52:54:00:ca:8d:f7 \
  -display none -kernel output/ifs.bin -serial stdio -monitor none \
  -object rng-random,filename=/dev/urandom,id=rng0 \
  -device virtio-rng-pci,rng=rng0
```

The first launch failed with `Cannot find brctl`. After `apt-get update`,
`bridge-utils` was installed. The update fetched Ubuntu package indexes but
reported several unreachable preconfigured PPA endpoints; those were not needed
for these Ubuntu packages. `mkqnximage` then configured
`/usr/lib/qemu/qemu-bridge-helper` as setuid root and added `br0`/`virbr0` to
`/etc/qemu/bridge.conf`. `iputils-ping` was installed after `mkqnximage --getip`
reported `Cannot find ping command`. QEMU warned that KVM was not loaded, so it
ran under slower emulation. These are local SIFT VM changes, not repository
requirements.

The x86-64 bench executable was temporarily served from the SIFT VM and fetched
with QNX `curl` into the guest at `/data/ecu_bench`. The temporary server was
started on the bridge address `172.31.1.1`:

```sh
nohup python3 -m http.server 8000 --bind 172.31.1.1 \
  --directory /home/sansforensics/qnx-smoke \
  >/tmp/ecu-qnx-http.log 2>&1 &
```

From the QNX serial shell, the binary was fetched and made executable:

```sh
curl -f -o /data/ecu_bench http://172.31.1.1:8000/ecu_bench-x86_64
chmod 755 /data/ecu_bench
```

The temporary server was stopped after the checks. The headless boot log was
saved at `output/qemu.out`. For interactive commands, the QNX shell accepted
`pidin ar`, which showed `ksh` and `qconn` running and no live `sshd` process.

The help check `/data/ecu_bench --help` returned status 0. All six fixed
scenarios returned status 0 and wrote events plus oracle JSON:

```sh
for fault in power_drop message_loss recovery_incomplete nominal_exchange partial_capture divergent_trace; do
  /data/ecu_bench --fault "$fault" --case-id qnx-smoke --run-id "$fault" \
    --oracle-file "/data/$fault.oracle.json" > "/data/$fault.events"
  echo "$fault exit=$?"
done
```

The invalid-identifier check was:

```sh
/data/ecu_bench --fault message_loss --case-id 'invalid space' --run-id valid \
  --oracle-file /data/should-not-exist.json > /data/invalid.stdout 2> /data/invalid.stderr
```

It returned status 1, left `invalid.stdout` empty, created no oracle file, and
wrote `ecu_bench: case-id contains an unsupported character` to stderr.

Interactive `message_loss` accepted four `NEXT` requests (one per event and one
for completion), emitted three events followed by `END`, and wrote its oracle.
The `power_drop` `CHECK_RESTART` query returned `YES` only for
`module_restart`; `recovery_incomplete` `CHECK_RECOVERY` returned `YES` only for
`recovery_started`; other queried events returned `NO`. These were manual QNX
smoke checks; their output was not compared byte-for-byte with a host run.

## AArch64 image attempt

The AArch64 executable cross-compiles, but the QEMU image build did not
complete. In the separate `~/qnx-qemu-aarch64` directory, this command failed:

```sh
mkqnximage --force --type=qemu --arch=aarch64le --ssh-ident=none --noprompt
```

`mkqnximage` reported `output/build/ifs.build:23 Host file
'startup-qemu-virt' not available` and `Failed to create ifs boot image`.
Searching `~/qnx800` found no file named `startup-qemu-virt`; the QNX target
root search found `startup-apic` and `startup-x86` under `x86_64/boot/sys`, but
no AArch64 startup executable. This is an image/BSP availability gap; it does
not invalidate the successful AArch64 cross-compilation. QNX documents
board-specific startup programs as BSP-supplied inputs in its
[board-specific build information](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.building/topic/buildfiles/specific.html).
The compatible package or BSP has not yet been identified.

### What this establishes

- The installed QNX 8 C++ toolchain accepts the current bench source as C++17
  for both configured target architectures.
- Linking succeeds for both targets, including the source's C++ standard
  library and `std::filesystem` usage.
- The copied source was byte-identical to the repository source according to
  the recorded SHA-256.
- The x86-64 QNX image booted to startup completion and executed the x86-64
  bench for help, all fixed scenarios, invalid identifier rejection, and a
  basic interactive exchange.

### What remains unverified

- The cause of the `sshd.core` fault and refused port 22 remains unknown; access
  was through the QEMU serial console.
- The AArch64 QNX binary has not been executed because image construction is
  blocked by the missing `startup-qemu-virt` input. Compilation remains verified.
- CMake-based cross-compilation and the repository's CTest suite were not run
  in the QNX SDK VM. The source was compiled directly with `q++`.
- QNX IPC, persistence, interruption, timing, and kernel/user trace behavior
  remain untested. A boot and these smoke checks do not establish full backend
  conformance or semantic equivalence with the host fixtures.

## 2026-12-12 byte-for-byte comparison, host vs. QNX

This closes "Next QNX checks" item 3 below. Source SHA-256
`60519d5cb97ab9a82b36da1c9d0b77cb71afc4ff6abae97dbca62f0c3d4c2d3b` (current
repository `src/ecu_bench.cpp`, unchanged since 2026-12-07) was recompiled in
the SIFT VM with the same documented command
(`q++ -Vgcc_ntox86_64_gpp -std=c++17 -Wall -Wextra -Wpedantic -Werror`),
producing the same artifact SHA-256
`b9dcd39b207a28d55cf4e85b05344cd7bc3f1f510e4c10e393f03b093c3e1cde` already
recorded on 2026-12-07. The binary transferred to the booted x86-64 QEMU guest
matched its host copy by MD5 (`ec94e580650ff4633d1a55b8f8d0b626`) and file size
(61872 bytes).

The same six fixed scenarios plus the invalid-identifier case were run twice
with identical `--case-id qnx-smoke-20261207` and matching `--run-id`/
`--oracle-file` arguments: once on this Linux host (same source, built with
the project's own CMake, not `q++`), once on the QNX x86-64 guest. All 13
captured artifacts — six `*.events` streams, six `*.oracle.json` files, and
the invalid-case-id stderr message — are **byte-for-byte identical** between
host and QNX, after stripping a `\r` that the QEMU serial console adds to
every line (confirmed to be a transport artifact of the `cat`-over-serial
capture method, not program output: the host run was captured from a direct
pipe with no TTY in between, so it never had a `\r` to strip). No event
ordering, field, or oracle verdict differs between the two runs.

This establishes byte-for-byte output equivalence for the six fixed
scenarios and the one error path exercised. It does not cover the
interactive protocol (`NEXT`/`CHECK_*` queries), QNX IPC, persistence,
interruption, or timing semantics, which remain open per "What remains
unverified" above.

## Next QNX checks

1. Identify a compatible AArch64 QNX BSP/startup package, install it, and retry
   image construction before claiming AArch64 runtime support.
2. Investigate the `sshd.core` fault and keep the serial-console path available
   for target commands.
3. ~~Compare fixed-scenario and interactive outputs from QNX with host output.~~
   Done for the six fixed scenarios and the invalid-case-id path on
   2026-12-12 (see above). The interactive protocol is still unverified.
4. Characterize QNX IPC, persistence, interruption, and tracing semantics and
   map them to the common evidence contract.
5. Add a reproducible CMake cross-build path after choosing where CMake will
   run and how it will reach the QNX SDK toolchain. `cmake/qnx-x86_64.toolchain.cmake`
   and `cmake/qnx-aarch64.toolchain.cmake` were written on 2026-12-12 against
   the compiler targets and environment layout recorded above
   (`q++ -Vgcc_ntox86_64_gpp` / `-Vgcc_ntoaarch64le_gpp`, `QNX_HOST`/`QNX_TARGET`
   from `qnxsdp-env.sh`). They were sanity-checked on this host only: with no
   QNX environment sourced, `cmake --toolchain` fails with the intended
   explanatory error instead of a generic compiler-detection failure. They
   have not yet been run inside the SIFT VM against the real QNX SDK — that
   is still open.
