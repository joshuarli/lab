// Rust parity kernels for the XSH native code-quality investigation: the same algorithms,
// representations and inputs as kernels.xsh (i64 values in a Vec<Vec> for List[Int], &[u8] for
// Bytes). Built with `rustc -O parity.rs -o parity`.
// Usage: parity <search|adler|wordmix|listsum> [COUNT]

use std::env;

#[inline(never)]
fn locate(starts: &[i64], size: i64, value: i64) -> i64 {
    if value < 0 || value >= size {
        return -1;
    }
    let mut low: usize = 0;
    let mut high: usize = starts.len();
    while high - low > 1 {
        let middle = (low + high) / 2;
        if starts[middle] <= value {
            low = middle;
        } else {
            high = middle;
        }
    }
    low as i64
}

#[inline(never)]
fn search(starts: &[i64], count: i64) -> i64 {
    let mut total: i64 = 0;
    let mut n: i64 = 0;
    while n < count {
        total += locate(starts, 4096, (n * 37) % 4096);
        n += 1;
    }
    total
}

const MODULUS: i64 = 65521;
const NMAX: i64 = 5552;

#[inline(never)]
fn adler(data: &[u8]) -> i64 {
    let mut low: i64 = 1;
    let mut high: i64 = 0;
    let mut since: i64 = 0;
    for byte in data {
        low += *byte as i64;
        high += low;
        since += 1;
        if since == NMAX {
            low %= MODULUS;
            high %= MODULUS;
            since = 0;
        }
    }
    low %= MODULUS;
    high %= MODULUS;
    high * 65536 + low
}

#[inline(never)]
fn adler_loop(data: &[u8], count: i64) -> i64 {
    let mut total: i64 = 0;
    let mut n: i64 = 0;
    while n < count {
        total += adler(data);
        n += 1;
    }
    total
}

#[inline(never)]
fn wordmix(seed: i64, count: i64) -> i64 {
    let mut x = seed as u64;
    let mut n: i64 = 0;
    while n < count {
        x ^= x << 13;
        x ^= x >> 7;
        x ^= x << 17;
        n += 1;
    }
    x as i64
}

#[inline(never)]
fn listsum(values: &[i64], count: i64) -> i64 {
    let mut total: i64 = 0;
    let mut n: i64 = 0;
    while n < count {
        let mut i: usize = 0;
        while i < values.len() {
            total += values[i] * 3 - i as i64;
            i += 1;
        }
        n += 1;
    }
    total
}

#[inline(never)]
fn u64_at(data: &[u8], at: usize) -> i64 {
    if at >= data.len() || data.len() - at < 8 {
        -1
    } else {
        let mut buf = [0u8; 8];
        buf.copy_from_slice(&data[at..at + 8]);
        i64::from_le_bytes(buf)
    }
}

#[inline(never)]
fn elfread(data: &[u8], count: i64) -> i64 {
    let mut total: i64 = 0;
    let mut n: i64 = 0;
    let span = (data.len() - 8) as i64;
    while n < count {
        let at = ((n * 37) % span) as usize;
        total += u64_at(data, at) & 0xffff;
        n += 1;
    }
    total
}

#[inline(never)]
fn merge(a: &[i64], b: &[i64], count: i64) -> i64 {
    let mut total: i64 = 0;
    let mut n: i64 = 0;
    while n < count {
        let mut i: usize = 0;
        let mut j: usize = 0;
        let mut last: i64 = -1;
        while i < a.len() || j < b.len() {
            let value: i64;
            if j >= b.len() || (i < a.len() && a[i] <= b[j]) {
                value = a[i];
                i += 1;
            } else {
                value = b[j];
                j += 1;
            }
            if value != last {
                total += value;
                last = value;
            }
        }
        n += 1;
    }
    total
}

// Semantic-only wrapper, not a timing driver.
fn variant_data(j: i64) -> Vec<u8> {
    (0..65536).map(|i| ((31*i+7+j)%251) as u8).collect()
}

fn variant(kernel: &str, j: i64) -> i64 {
    match kernel {
        "search" => {
            let starts: Vec<i64> = (0..256).map(|i| i*(12+j%4)+j/4).collect();
            search(&starts,1024)
        }
        "adler" => adler_loop(&variant_data(j),1),
        "wordmix" => wordmix(2685821657736338717+j,1024),
        "listsum" => {
            let values: Vec<i64>=(0..256).map(|i|16*i+j).collect();
            listsum(&values,1)
        }
        "elfread" => elfread(&variant_data(j),1024),
        "merge" => {
            let a: Vec<i64>=(0..256).map(|i|16*i+j).collect();
            let b: Vec<i64>=(0..256).map(|i|16*i+j+j%8).collect();
            merge(&a,&b,1)
        }
        _ => unreachable!("validated kernel"),
    }
}

fn fold_variants(kernel: &str, count: i64, start: i64, step: i64) -> i64 {
    let mut index=start;
    let mut k=0;
    let mut acc=0;
    while k<count {
        let mut residue=variant(kernel,index)%1000003;
        if residue<0 { residue+=1000003; }
        acc=(acc*257+residue)%1000003;
        index=(index+step)%64;
        k+=1;
    }
    acc
}

fn main() {
    let args: Vec<String>=env::args().collect();
    let mode=&args[1];
    if mode=="bounds" {
        let data=vec![0,1,2,3,4,5,6,128];
        let starts:Vec<i64>=(0..256).map(|i|i*12).collect();
        println!("u64_at_0\t{}",u64_at(&data,0));
        println!("u64_at_1\t{}",u64_at(&data,1));
        println!("locate_negative\t{}",locate(&starts,4096,-1));
        println!("locate_upper\t{}",locate(&starts,4096,4096));
        println!("merge_duplicate\t{}",variant("merge",0));
        println!("wordmix_zero_count\t{}",wordmix(2685821657736338717,0));
        println!("search_zero_count\t{}",search(&starts,0));
        println!("adler_zero_count\t{}",adler_loop(&data,0));
        println!("listsum_zero_count\t{}",listsum(&starts,0));
        println!("elfread_zero_count\t{}",elfread(&data,0));
        println!("merge_zero_count\t{}",merge(&starts,&starts,0));
        return;
    }
    let kernel=&args[2];
    if !["search","adler","wordmix","listsum","elfread","merge"].contains(&kernel.as_str()) {
        eprintln!("unknown kernel");
        std::process::exit(3);
    }
    if mode=="units" {
        for j in 0..64 { println!("{}\t{}",j,variant(kernel,j)); }
        return;
    }
    if mode=="fold" {
        let count:i64=args[3].parse().unwrap();
        let start:i64=args[4].parse().unwrap();
        let step:i64=args[5].parse().unwrap();
        if count<1 || count>65 || start<0 || start>=64 || step<1 || step>=64 || step%2!=1 {
            eprintln!("invalid semantic schedule");
            std::process::exit(3);
        }
        println!("{}\t{}",count,fold_variants(kernel,count,start,step));
        return;
    }
    eprintln!("unknown mode");
    std::process::exit(3);
}
