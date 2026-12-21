#!/usr/bin/env python3
"""Read-only GPU survey of a Proxmox node, for the measurements of PLAN 8.4.2 (issue #1853).

An operator runs it on a node that holds a GPU and sends back what it prints:

    python3 gpu-survey.py > gpu-survey.txt

It reads /proc, /sys, /etc and the output of read-only commands (lspci, pveversion, qm list, ...).
It writes no file, loads no module, binds no driver, starts no guest and sends nothing over the
network. Run it as root for the full report; as another user it prints what it can read.

It covers the parts of PLAN 8.4.2 that can be read from the OS: items 1, 2, 3 (what the OS shows of
the firmware settings), 4 (the reset methods the kernel offers, not a real reset), 6 and 7, plus the
kernel command line, the drivers that hold the card and what else runs on the node. The items that
need a change (a VM start, a load test, a migration) are listed at the end for a maintenance window.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

VERSION = "v1"
TIMEOUT = 20
GPU_VENDORS = {"0x10de": "NVIDIA", "0x1002": "AMD", "0x8086": "Intel"}
MODULES = re.compile(r"^(nvidia\w*|nouveau|vfio\w*|amdgpu|radeon|i915|xe|snd_hda_intel|kvm\w*)$")
MODPROBE_WORDS = re.compile(r"nvidia|nouveau|vfio|amdgpu|radeon|snd_hda_intel|kvm", re.IGNORECASE)
KERNEL_LOG = re.compile(r"DMAR|IOMMU|AMD-Vi|Interrupt remapping|x2apic|vfio|nvidia|nouveau", re.IGNORECASE)
KERNEL_NOISE = re.compile(r"Adding to iommu group")
CMDLINE_WORDS = re.compile(r"iommu|vfio|pcie_acs|nomodeset|video=|initcall_blacklist|pci=|modprobe")


class Survey:
    """Reads the node through a root prefix, so a test can point it at a fake tree."""

    def __init__(self, root="/", run_commands=True):
        self.root = Path(root)
        self.run_commands = run_commands
        self.lines = []

    def path(self, p):
        return self.root / p.lstrip("/")

    def read(self, p, default=None):
        try:
            return self.path(p).read_text(errors="replace").strip()
        except OSError:
            return default

    @staticmethod
    def text(path):
        """A file's text, or "" when it cannot be read (no root, gone, not a file)."""
        try:
            return path.read_text(errors="replace")
        except OSError:
            return ""

    def cmd(self, *argv, merge=False):
        """Run a read-only command. Returns its output, or a line saying why there is none.
        merge keeps stderr too, for commands that print their report there."""
        if not self.run_commands:
            return None
        if shutil.which(argv[0]) is None:
            return None
        try:
            done = subprocess.run(
                argv,
                capture_output=True,
                text=True,
                timeout=TIMEOUT,
                stdin=subprocess.DEVNULL,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return f"({argv[0]} timed out after {TIMEOUT}s)"
        except OSError as e:
            return f"({argv[0]} failed: {e})"
        out = (done.stdout + (done.stderr if merge else "")).strip("\n").rstrip()
        if done.returncode != 0 and not out:
            err = done.stderr.strip().splitlines()
            return f"({argv[0]} exit {done.returncode}: {err[0] if err else 'no output'})"
        return out

    def out(self, text=""):
        self.lines.append(text)

    def section(self, title):
        self.out()
        self.out(f"== {title}")

    def field(self, name, value):
        self.out(f"{name}: {value if value not in (None, '') else '(not available)'}")

    def block(self, name, text, limit=60):
        if text is None or text == "":
            self.field(name, None)
            return
        rows = text.splitlines()
        self.out(f"{name}:")
        for row in rows[:limit]:
            self.out(f"  {row}")
        if len(rows) > limit:
            self.out(f"  ... {len(rows) - limit} more lines")

    # Sections, in the order of the report.

    def host(self):
        self.section("Host (items 1 and 7)")
        self.field("hostname", self.read("/etc/hostname"))
        self.field("kernel", self.read("/proc/sys/kernel/osrelease"))
        pve = self.cmd("pveversion", "-v")
        if pve:
            keep = re.compile(
                r"^(proxmox-ve|pve-manager|proxmox-kernel|pve-kernel|pve-qemu-kvm|qemu-server|zfsutils-linux):"
            )
            pve = "\n".join(r for r in pve.splitlines() if keep.match(r)) or pve
        self.block("proxmox versions", pve)
        cpu = self.read("/proc/cpuinfo", "")
        model = re.search(r"^model name\s*:\s*(.+)$", cpu, re.MULTILINE)
        self.field("cpu", model.group(1) if model else None)
        self.field("logical cpus", len(re.findall(r"^processor\s*:", cpu, re.MULTILINE)) or None)
        flags = re.search(r"^flags\s*:\s*(.+)$", cpu, re.MULTILINE)
        if flags:
            names = flags.group(1).split()
            virt = [f for f in ("vmx", "svm") if f in names]
            self.field("cpu virtualization flag", " ".join(virt) or "none (VT-x or AMD-V is off or missing)")
        mem = self.read("/proc/meminfo", "")
        for key in ("MemTotal", "MemAvailable", "SwapTotal"):
            m = re.search(rf"^{key}:\s*(\d+) kB", mem, re.MULTILINE)
            self.field(key, f"{int(m.group(1)) // 1024} MiB" if m else None)
        self.field("load average", self.read("/proc/loadavg"))
        self.field("boot mode", "UEFI" if self.path("/sys/firmware/efi").is_dir() else "legacy BIOS")
        sb = self.cmd("mokutil", "--sb-state")
        self.field("secure boot", sb)
        for key in ("sys_vendor", "product_name", "board_vendor", "board_name", "bios_version", "bios_date"):
            self.field(f"dmi {key}", self.read(f"/sys/class/dmi/id/{key}"))

    def kernel(self):
        self.section("Kernel command line and IOMMU (item 2)")
        self.field("running cmdline", self.read("/proc/cmdline"))
        self.field("/etc/kernel/cmdline (systemd-boot)", self.read("/etc/kernel/cmdline"))
        grub = self.read("/etc/default/grub", "")
        grub_lines = [r for r in grub.splitlines() if r.startswith("GRUB_CMDLINE_LINUX")]
        for d in (
            sorted(self.path("/etc/default/grub.d").glob("*.cfg"))
            if self.path("/etc/default/grub.d").is_dir()
            else []
        ):
            grub_lines += [
                f"{d.name}: {r}" for r in self.text(d).splitlines() if r.startswith("GRUB_CMDLINE_LINUX")
            ]
        self.block("grub cmdline", "\n".join(grub_lines))
        self.block("proxmox-boot-tool status", self.cmd("proxmox-boot-tool", "status", merge=True), limit=15)
        running = self.read("/proc/cmdline", "")
        relevant = [w for w in running.split() if CMDLINE_WORDS.search(w)]
        self.field("cmdline words that matter for passthrough", " ".join(relevant) or "none")
        units = (
            sorted(p.name for p in self.path("/sys/class/iommu").glob("*"))
            if self.path("/sys/class/iommu").is_dir()
            else []
        )
        self.field(
            "iommu units (/sys/class/iommu)", " ".join(units) or "none: IOMMU is off in firmware or kernel"
        )
        groups = self.path("/sys/kernel/iommu_groups")
        count = len(list(groups.iterdir())) if groups.is_dir() else 0
        self.field("iommu groups", count)
        log = None
        for argv in (("dmesg",), ("journalctl", "-k", "-b", "--no-pager", "-o", "cat")):
            text = self.cmd(*argv)
            if text and not text.startswith("("):
                log = "\n".join(
                    r for r in text.splitlines() if KERNEL_LOG.search(r) and not KERNEL_NOISE.search(r)
                )
                if log:
                    break
        if text is not None and not log:
            log = "no matching lines (the boot messages may have rotated out)"
        self.block("kernel log lines (DMAR, IOMMU, AMD-Vi, remapping, vfio, nvidia)", log, limit=40)

    def devices(self):
        base = self.path("/sys/bus/pci/devices")
        return sorted(base.iterdir()) if base.is_dir() else []

    def gpus(self):
        """GPUs: PCI class 03 (display) from a known GPU vendor."""
        found = []
        for dev in self.devices():
            cls = self.read(str(dev.relative_to(self.root) / "class"), "")
            vendor = self.read(str(dev.relative_to(self.root) / "vendor"), "")
            if cls.startswith("0x03") and vendor in GPU_VENDORS:
                found.append(dev)
        return found

    def lspci(self, addr, *flags):
        return self.cmd("lspci", *flags, "-s", addr)

    def describe(self, dev):
        rel = str(dev.relative_to(self.root))
        addr = dev.name
        vendor = self.read(f"{rel}/vendor", "?")
        device = self.read(f"{rel}/device", "?")
        name = self.lspci(addr, "-nn")
        driver = self.path(f"{rel}/driver")
        bound = driver.resolve().name if driver.exists() else "none"
        return addr, vendor, device, name, bound

    def gpu(self, dev):
        rel = str(dev.relative_to(self.root))
        addr, vendor, device, name, bound = self.describe(dev)
        self.section(f"GPU {addr} (items 1, 2, 3, 4, 6)")
        self.field("device", name or f"{GPU_VENDORS.get(vendor, vendor)} {vendor}:{device}")
        self.field(
            "ids",
            f"{vendor}:{device} subsystem {self.read(f'{rel}/subsystem_vendor', '?')}:{self.read(f'{rel}/subsystem_device', '?')}",
        )
        self.field("driver bound now", bound)
        self.block("lspci -k", self.lspci(addr, "-k"), limit=6)
        self.field("boot_vga (1 = host console was on this card)", self.read(f"{rel}/boot_vga"))
        self.field("numa node", self.read(f"{rel}/numa_node"))
        self.field("power state", self.read(f"{rel}/power_state"))
        self.field(
            "pcie link now",
            f"{self.read(f'{rel}/current_link_speed', '?')} x{self.read(f'{rel}/current_link_width', '?')}",
        )
        self.field(
            "pcie link max",
            f"{self.read(f'{rel}/max_link_speed', '?')} x{self.read(f'{rel}/max_link_width', '?')}",
        )
        self.field(
            "reset methods the kernel offers (item 4)", self.read(f"{rel}/reset_method") or "none listed"
        )

        group = self.path(f"{rel}/iommu_group")
        if group.exists():
            gid = group.resolve().name
            members = sorted(p.name for p in (group.resolve() / "devices").iterdir())
            self.field("iommu group", gid)
            self.out("iommu group members:")
            others = []
            for m in members:
                mdev = self.path(f"/sys/bus/pci/devices/{m}")
                _, v, d, mname, mbound = self.describe(mdev)
                cls = self.read(str(mdev.relative_to(self.root) / "class"), "")
                self.out(
                    f"  {m} {v}:{d} class {cls} driver {mbound} {('| ' + mname) if mname else ''}".rstrip()
                )
                same_slot = m.rsplit(".", 1)[0] == addr.rsplit(".", 1)[0]
                if m != addr and not same_slot:
                    others.append(m)
            self.field(
                "alone in its group (only its own functions)",
                "yes" if not others else f"no, shares with {' '.join(others)}",
            )
        else:
            self.field("iommu group", "none: IOMMU is off, so passthrough is not possible yet")

        functions = sorted(p.name for p in dev.parent.glob(addr.rsplit(".", 1)[0] + ".*"))
        self.field("functions on this card", " ".join(functions))

        bars, above = [], False
        for i, row in enumerate(self.read(f"{rel}/resource", "").splitlines()[:6]):
            parts = row.split()
            if len(parts) < 2:
                continue
            start, end = int(parts[0], 16), int(parts[1], 16)
            if end > start:
                size = end - start + 1
                shown = (
                    f"{size >> 20} MiB"
                    if size >= 1 << 20
                    else f"{size >> 10} KiB"
                    if size >= 1 << 10
                    else f"{size} B"
                )
                bars.append(f"BAR{i} {shown} at {start:#x}")
                above = above or start > 0xFFFFFFFF
        self.block("BARs", "\n".join(bars))
        self.field(
            "a BAR above 4 GiB (above 4G decoding works)",
            "yes" if above else "no (above 4G decoding may be off, or the BARs are small)",
        )
        verbose = self.lspci(addr, "-vvv")
        if verbose and not verbose.startswith("("):
            keep = re.compile(
                r"Resizable BAR|BAR \d+: current size|supported:|Region \d|Expansion ROM|LnkCap:|LnkSta:|FLReset|Kernel modules"
            )
            verbose = "\n".join(r.strip() for r in verbose.splitlines() if keep.search(r))
            if not verbose:
                verbose = "(no capability lines: run as root to read the config space)"
        self.block("lspci -vvv (resizable BAR, FLR, link)", verbose, limit=30)

        mdev = self.path(f"{rel}/mdev_supported_types")
        types = sorted(p.name for p in mdev.iterdir()) if mdev.is_dir() else []
        self.field("mdev types (item 6, vGPU)", " ".join(types) or "none")
        self.field("sr-iov total vfs", self.read(f"{rel}/sriov_totalvfs") or "none")

    def holders(self):
        self.section("What holds the GPUs")
        self.block("nvidia-smi -L", self.cmd("nvidia-smi", "-L"))
        self.block(
            "nvidia-smi query",
            self.cmd(
                "nvidia-smi",
                "--query-gpu=name,pci.bus_id,memory.total,driver_version,vbios_version,power.limit,temperature.gpu",
                "--format=csv",
            ),
        )
        self.field("/proc/fb (framebuffers)", self.read("/proc/fb", "").replace("\n", "; "))
        mods = self.read("/proc/modules", "")
        loaded = []
        for row in mods.splitlines():
            parts = row.split()
            if parts and MODULES.match(parts[0]):
                users = parts[3].strip(",") if len(parts) > 3 and parts[3] != "-" else ""
                loaded.append(f"{parts[0]} used by {parts[2]}{(' (' + users + ')') if users else ''}")
        self.block("loaded modules (gpu, vfio, audio, kvm)", "\n".join(loaded) or "none of them")
        conf = []
        for d in ("/etc/modprobe.d", "/usr/lib/modprobe.d", "/etc/modules-load.d"):
            p = self.path(d)
            if not p.is_dir():
                continue
            for f in sorted(p.glob("*.conf")):
                for row in self.text(f).splitlines():
                    if MODPROBE_WORDS.search(row) and not row.lstrip().startswith("#"):
                        conf.append(f"{d}/{f.name}: {row.strip()}")
        for row in self.read("/etc/modules", "").splitlines():
            if MODPROBE_WORDS.search(row) and not row.lstrip().startswith("#"):
                conf.append(f"/etc/modules: {row.strip()}")
        self.block("module settings (blacklist, options, load at boot)", "\n".join(conf) or "none")
        opened = self.open_devices()
        self.block("processes with a GPU or vfio device open", "\n".join(opened) or "none")

    def open_devices(self):
        """Processes that hold /dev/nvidia*, /dev/dri/* or /dev/vfio/* open (reads /proc/*/fd)."""
        found = {}
        proc = self.path("/proc")
        if not proc.is_dir():
            return []
        for pid in proc.iterdir():
            if not pid.name.isdigit():
                continue
            try:
                for fd in (pid / "fd").iterdir():
                    try:
                        target = os.readlink(fd)
                    except OSError:
                        continue
                    if target.startswith(("/dev/nvidia", "/dev/dri/", "/dev/vfio/")):
                        found.setdefault(self.process(pid), set()).add(target)
            except OSError:
                continue
        return [f"{k}: {' '.join(sorted(v))}" for k, v in sorted(found.items())]

    def process(self, pid):
        """pid, command name and, for a QEMU process, the Proxmox VM id (its -id argument)."""
        comm = self.text(pid / "comm").strip()
        args = (pid / "cmdline").read_bytes().split(b"\0")
        vmid = ""
        if b"-id" in args and args.index(b"-id") + 1 < len(args):
            vmid = f" (VM {args[args.index(b'-id') + 1].decode(errors='replace')})"
        return f"{pid.name} {comm}{vmid}"

    def proxmox(self):
        self.section("Proxmox: guests, passthrough and storage (items 7 and 9)")
        hostpci = []
        for conf in (
            sorted(self.path("/etc/pve/nodes").glob("*/qemu-server/*.conf"))
            if self.path("/etc/pve/nodes").is_dir()
            else []
        ):
            for row in self.text(conf).splitlines():
                if row.startswith("["):
                    break
                if re.match(r"^hostpci\d+:", row):
                    hostpci.append(f"{conf.parent.parent.name}/{conf.stem}: {row}")
        self.block("hostpci lines in any VM of the cluster", "\n".join(hostpci) or "none")
        self.block(
            "resource mappings (/etc/pve/mapping/pci.cfg)", self.read("/etc/pve/mapping/pci.cfg") or "none"
        )
        self.block("VMs on this node (qm list)", self.cmd("qm", "list"), limit=40)
        self.block("containers on this node (pct list)", self.cmd("pct", "list"), limit=40)
        self.block("cluster nodes (pvecm nodes)", self.cmd("pvecm", "nodes"), limit=20)
        self.block("storage (pvesm status)", self.cmd("pvesm", "status"), limit=20)
        self.block(
            "zfs pools (zpool list)",
            self.cmd("zpool", "list", "-H", "-o", "name,size,alloc,free,health"),
            limit=10,
        )

    def not_measured(self):
        self.section("Not measured here (needs a maintenance window)")
        for row in (
            "item 3: whether a VM boots with the GPU at the default BAR size",
            "item 4: start and stop a VM holding the GPU 5 times without a host reboot",
            "item 5: vendor driver, nvidia-smi and a CUDA sample in a Debian 13 guest; time from qm start",
            "item 7: UDP 31300 from this node to the control plane's public address",
            "item 8: power and cooling with the GPU at full load for 30 minutes",
            "item 9: live and offline migration of a VM holding a mapped GPU",
        ):
            self.out(f"- {row}")

    def guarded(self, step, *args):
        """Run one section; a failure prints its cause and the report goes on, so one unreadable
        source does not end the report."""
        try:
            step(*args)
        except Exception as e:  # noqa: BLE001
            self.out(f"(this section stopped: {type(e).__name__}: {e})")

    def report(self):
        self.out(f"carrel gpu-survey {VERSION} (read-only, PLAN 8.4.2)")
        self.field("run as root", "yes" if os.geteuid() == 0 else "no: some fields need root")
        self.guarded(self.host)
        self.guarded(self.kernel)
        found = self.gpus()
        self.section("GPUs found")
        self.field("count", len(found))
        self.block(
            "lspci -nn of display controllers",
            "\n".join(filter(None, (self.lspci(d.name, "-nn") for d in found))),
        )
        for dev in found:
            self.guarded(self.gpu, dev)
        self.guarded(self.holders)
        self.guarded(self.proxmox)
        self.not_measured()
        return "\n".join(self.lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default="/", help=argparse.SUPPRESS)
    parser.add_argument("--no-commands", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    sys.stdout.write(Survey(args.root, run_commands=not args.no_commands).report())
    return 0


if __name__ == "__main__":
    sys.exit(main())
