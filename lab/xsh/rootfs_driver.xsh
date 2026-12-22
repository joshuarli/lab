##! Load the two proposed modules at their real paths and exercise all three sizing callers.

let pair = json.decode(p"/task/solution.xsh".read_text()?)?.require(List[Str])?
guard pair.len() == 2 else { exit 1 }
tempdir room {
  fp"{room}/system".mkdir()
  fp"{room}/installer".mkdir()
  fp"{room}/system/image.xsh".write(pair[0])
  fp"{room}/installer/rootfs_size.xsh".write(pair[1])
  fp"{room}/sizes.xsh".write("""use installer.rootfs_size
use system.image

for row in json.decode(args[0])?.require(List[List[Int]])? {
  print (json.encode([rootfs_size.ext4_growable_mib(row[0]), image.rootfs_size_bytes(row[1]),
    rootfs_size.image_size_mib(row[2]), rootfs_size.ext4_partition_sectors(row[3])])?)
}
""")
  cd (room) {
    run env (f"XSH_MODULE_PATH={room}") xsh sizes.xsh -- (args[0])
  }
}
