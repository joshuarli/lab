proc wait_for_count(guest: vm.Guest, needle: Str, count: Int, timeout_ms: Int) -> Result[Int] {
  let began = time.monotonic()?
  let _ = vm.watch(guest, needle, ["Kernel panic"], began, began + timeout_ms * 1000000, console_lines: count)?
  clock_ms()
}
