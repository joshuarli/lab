test test_count_ignores_partial_and_qemu_lines { |ctx|
  let guest = launch(ctx, ["hold"])?
  defer vm.stop(guest)
  guest.qemu_log.write("VMMARK state bound\nVMMARK state bound\n")
  guest.console_log.write("VMMARK state bound\nxVMMARK state bound\nVMMARK state bound now\nVMMARK state bound")
  let start = time.monotonic()?
  match vm.watch(guest, "VMMARK state bound", [], start, start + 180 * MILLISECOND, console_lines: 2) {
    Err(vm.VmError.Deadline {phase}) => assert phase == "watch"
    else => fail "a partial or repeated observation counted"
  }
}

test test_count_joins_a_marker_across_reads_once { |ctx|
  let guest = launch(ctx, ["hold"])?
  defer vm.stop(guest)
  guest.console_log.write("  READY\t\r\nRE")
  let writer = spawn process.command_argv(p"/bin/sh", [
    "sh", "-c", "sleep 0.15; printf 'ADY \\r\\n' >> \"$1\"", "sh", guest.console_log.display(),
  ])?
  let start = time.monotonic()?
  let _ = vm.watch(guest, "READY", [], start, start + 2 * SECOND, console_lines: 2)?
  assert guest.console_log.read_text()?.ends_with("ADY \r\n")
  let _ = wait writer?
}

test test_count_handles_bytes_at_the_read_boundary { |ctx|
  let guest = launch(ctx, ["hold"])?
  defer vm.stop(guest)
  guest.console_log.write(bytes.concat([
    bytes.from_ints([255])?, bytes.zero(1048576 - 5)?, b"\nREA", b"DY\n\tREADY \n",
  ]))
  let start = time.monotonic()?
  let _ = vm.watch(guest, "READY", [], start, start + 2 * SECOND, console_lines: 2)?
}

test test_count_keeps_failure_priority { |ctx|
  for on_console in [false, true] {
    let guest = launch(ctx, ["hold"])?
    defer vm.stop(guest)
    let panic = "Kernel panic - test\n"
    guest.console_log.write("bound\nbound\n" + (if on_console { panic } else { "" }))
    guest.qemu_log.write(if on_console { "" } else { panic })
    let start = time.monotonic()?
    match vm.watch(guest, "bound", ["Kernel panic"], start, start + SECOND, console_lines: 2) {
      Err(vm.VmError.GuestFailed {marker}) => assert marker == "Kernel panic"
      else => fail "failure lost to readiness"
    }
  }
}

test test_count_preserves_the_final_exit_status { |ctx|
  let guest = launch(ctx, ["print", "up", "sleep", "0.1", "print", "up", "exit", "7"])?
  defer vm.stop(guest)
  let start = time.monotonic()?
  let seen = vm.watch(guest, "up", [], start, start + 2 * SECOND, console_lines: 2)?
  let status = seen.exited ?? vm.wait_exit(guest, start + 2 * SECOND)?
  assert status.exit_code()? == 7
}

test test_count_needs_all_occurrences_before_exit { |ctx|
  let guest = launch(ctx, ["print", "up", "exit", "5"])?
  defer vm.stop(guest)
  let start = time.monotonic()?
  match vm.watch(guest, "up", [], start, start + 2 * SECOND, console_lines: 2) {
    Err(vm.VmError.Exited {phase, status}) => assert phase == "watch" and status.exit_code()? == 5
    else => fail "early exit lost"
  }
}

test test_count_requires_a_positive_goal { |ctx|
  let guest = launch(ctx, ["hold"])?
  defer vm.stop(guest)
  guest.console_log.write("bound\n")
  for count in [0, -1] {
    let start = time.monotonic()?
    match vm.watch(guest, "bound", [], start, start + 150 * MILLISECOND, console_lines: count) {
      Err(vm.VmError.Deadline) => fail "deadline instead of validation"
      Err(_) => ()
      Ok(_) => fail "invalid count accepted"
    }
  }
}
