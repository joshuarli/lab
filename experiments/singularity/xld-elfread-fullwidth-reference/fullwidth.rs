fn u64_at_checked(data: &[u8], at: i64) -> i64 {
    let Ok(offset) = usize::try_from(at) else { return -1; };
    let Some(end) = offset.checked_add(8) else { return -1; };
    let Some(slice) = data.get(offset..end) else { return -1; };
    let Ok(raw): Result<[u8; 8], _> = slice.try_into() else { return -1; };
    i64::from_le_bytes(raw)
}

fn main() {
    let seed: i64 = std::env::args().nth(1).unwrap().parse().unwrap();
    println!("empty {}", u64_at_checked(&[], 0i64));
    println!("short {}", u64_at_checked(&[1, 2, 3, 4, 5, 6, 7], 0i64));
    println!("zero {}", u64_at_checked(&[0, 0, 0, 0, 0, 0, 0, 0], 0i64));
    println!("ff {}", u64_at_checked(&[255, 255, 255, 255, 255, 255, 255, 255], 0i64));
    println!("highbit {}", u64_at_checked(&[0, 0, 0, 0, 0, 0, 0, 128], 0i64));
    println!("max {}", u64_at_checked(&[255, 255, 255, 255, 255, 255, 255, 127], 0i64));
    println!("lowbit {}", u64_at_checked(&[1, 0, 0, 0, 0, 0, 0, 0], 0i64));
    println!("endian {}", u64_at_checked(&[1, 2, 3, 4, 5, 6, 7, 8], 0i64));
    println!("endian-reversed {}", u64_at_checked(&[8, 7, 6, 5, 4, 3, 2, 1], 0i64));
    println!("negative {}", u64_at_checked(&[1, 2, 3, 4, 5, 6, 7, 8], -1i64));
    println!("min {}", u64_at_checked(&[1, 2, 3, 4, 5, 6, 7, 8], -9223372036854775808i64));
    println!("max-offset {}", u64_at_checked(&[1, 2, 3, 4, 5, 6, 7, 8], 9223372036854775807i64));
    println!("len {}", u64_at_checked(&[1, 2, 3, 4, 5, 6, 7, 8], 8i64));
    println!("beyond {}", u64_at_checked(&[1, 2, 3, 4, 5, 6, 7, 8], 9i64));
    println!("one-short {}", u64_at_checked(&[1, 2, 3, 4, 5, 6, 7, 8], 1i64));
    println!("unaligned {}", u64_at_checked(&[17, 1, 2, 3, 4, 5, 6, 7, 8, 19], 1i64));
    println!("last-valid {}", u64_at_checked(&[17, 19, 1, 2, 3, 4, 5, 6, 7, 8], 2i64));
    println!("last-too-late {}", u64_at_checked(&[17, 19, 1, 2, 3, 4, 5, 6, 7, 8], 3i64));
    println!("sentinel-valid {}", u64_at_checked(&[11, 255, 255, 255, 255, 255, 255, 255, 255, 22], 1i64));
    println!("sentinel-invalid {}", u64_at_checked(&[11, 255, 255, 255, 255, 255, 255, 255, 255, 22], 3i64));
    let varying: Vec<u8> = (0..23).map(|i| u8::try_from((i * 37 + seed * 11) % 256).unwrap()).collect();
    for at in -1..25 {
        println!("vary-{at} {}", u64_at_checked(&varying, at));
    }
}
