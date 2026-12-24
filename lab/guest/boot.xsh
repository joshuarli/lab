##! Run one role task in a diskless Buildlib guest. Use only from a directory that role_guest.py prepared.

use vm

guard args.len() == 1 or args.len() == 3 else {
  eprint "expected INFERENCE_SOCKET [MEGABYTES SECONDS]"
  exit 2
}
let memory = if args.len() == 3 { args[1] } else { "1536" }
let seconds = if args.len() == 3 { args[2].parse_int()? } else { 900 }
let config = vm.qemu_config(vm.host_target()?)?
let target = config.target
let kit = process.script_path()?.resolve()?.parent()
let socket = vm.qemu_option_value(args[0])
let argv = [f"{config.qemu}", "-machine", target.machine, @target.machine_args, "-cpu", target.cpu,
  "-nodefaults", "-nic", "none", "-display", "none", "-monitor", "none", "-no-reboot", "-m", memory,
  "-chardev", "stdio,id=out,signal=off", "-device", "virtio-serial-pci", "-device", "virtconsole,chardev=out",
  "-chardev", f"socket,id=author,path={socket}", "-device", "virtserialport,chardev=author,name=author",
  "-kernel", f"{kit}/Image", "-initrd", "guest.cpio", "-append", "console=hvc0 panic=1"]
let image = p"image".resolve()?
run tar --format=newc --uid 0 --gid 0 -cf guest.cpio f"@{kit}/rootfs.tar" -C f"{kit}/root" . -C $image .
defer p"guest.cpio".remove()
let start = time.monotonic()?
let guest = vm.start(config.qemu, argv, p"console.log", p"qemu.log")?
defer vm.stop(guest)
let ready = vm.watch(guest, "VM-LINKED", ["Kernel panic", "VM-FAILED"], start, start + seconds * 1000000000)?
print $ready.elapsed_ms
