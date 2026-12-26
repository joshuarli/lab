//! Rust reference kernels for the reduced XSH xld-cost reproductions.
//! Usage: reference MODE DATADIR
//! Modes: copy_borrowed, copy_cloning, parse_symbols_owned, parse_symbols_borrowed,
//!        parse_relocs, emit_load, emit_naive, emit_positioned
//! Prints one TSV row: kernel, mode, elapsed_ns, alloc_count, alloc_bytes,
//! peak_bytes, live_bytes, checksum.
//!
//! The counting global allocator reports allocation traffic like xsht runtime-stats.

use std::alloc::{GlobalAlloc, Layout, System};
use std::fs;
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::Instant;

struct Counting;

static ALLOC_COUNT: AtomicU64 = AtomicU64::new(0);
static ALLOC_BYTES: AtomicU64 = AtomicU64::new(0);
static LIVE_BYTES: AtomicU64 = AtomicU64::new(0);
static PEAK_BYTES: AtomicU64 = AtomicU64::new(0);

fn note_peak(live: u64) {
    let mut peak = PEAK_BYTES.load(Ordering::Relaxed);
    while live > peak {
        match PEAK_BYTES.compare_exchange_weak(peak, live, Ordering::Relaxed, Ordering::Relaxed) {
            Ok(_) => break,
            Err(current) => peak = current,
        }
    }
}

unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        let ptr = System.alloc(layout);
        if !ptr.is_null() {
            ALLOC_COUNT.fetch_add(1, Ordering::Relaxed);
            ALLOC_BYTES.fetch_add(layout.size() as u64, Ordering::Relaxed);
            let live = LIVE_BYTES.fetch_add(layout.size() as u64, Ordering::Relaxed) + layout.size() as u64;
            note_peak(live);
        }
        ptr
    }

    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        LIVE_BYTES.fetch_sub(layout.size() as u64, Ordering::Relaxed);
        System.dealloc(ptr, layout);
    }

    unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, new_size: usize) -> *mut u8 {
        let out = System.realloc(ptr, layout, new_size);
        if !out.is_null() {
            ALLOC_COUNT.fetch_add(1, Ordering::Relaxed);
            ALLOC_BYTES.fetch_add(new_size as u64, Ordering::Relaxed);
            if new_size >= layout.size() {
                let grow = (new_size - layout.size()) as u64;
                let live = LIVE_BYTES.fetch_add(grow, Ordering::Relaxed) + grow;
                note_peak(live);
            } else {
                LIVE_BYTES.fetch_sub((layout.size() - new_size) as u64, Ordering::Relaxed);
            }
        }
        out
    }
}

#[global_allocator]
static ALLOCATOR: Counting = Counting;

fn u32_le(data: &[u8], at: usize) -> u32 {
    u32::from_le_bytes([data[at], data[at + 1], data[at + 2], data[at + 3]])
}

fn u64_le(data: &[u8], at: usize) -> u64 {
    u64::from_le_bytes([
        data[at],
        data[at + 1],
        data[at + 2],
        data[at + 3],
        data[at + 4],
        data[at + 5],
        data[at + 6],
        data[at + 7],
    ])
}

// ---- copy semantics shapes (mirror repro/copy_probe2.xsh) ----

#[derive(Clone)]
enum Place {
    Undefined,
    InSection(usize),
    InObject(usize, usize),
    Else,
}

struct Row {
    id: usize,
    name: String,
    data: Vec<u8>,
}

struct Table {
    rows: Vec<Row>,
    blob: Vec<u8>,
}

#[derive(Clone)]
struct CPlace {
    section: Vec<u8>,
    symbols: Vec<Place>,
}

struct CRes {
    objects: Vec<CPlace>,
}

fn is_dead_borrowed(res: &CRes, addresses: &[Vec<Option<usize>>], site: (usize, usize)) -> bool {
    match res.objects[site.0].symbols[site.1] {
        Place::InSection(index) => addresses[site.0][index].is_none(),
        Place::InObject(owner, index) => addresses[owner][index].is_none(),
        _ => false,
    }
}

fn is_dead_cloning(res: &CRes, addresses: &[Vec<Option<usize>>], site: (usize, usize)) -> bool {
    let objects = res.objects.clone();
    let symbols = objects[site.0].symbols.clone();
    let place = match symbols[site.1] {
        Place::InSection(i) => Place::InSection(i),
        Place::InObject(o, i) => Place::InObject(o, i),
        _ => Place::Else,
    };
    let row = addresses[site.0].clone();
    match place {
        Place::InSection(index) => row[index].is_none(),
        Place::InObject(owner, index) => {
            let row2 = addresses[owner].clone();
            row2[index].is_none()
        }
        _ => false,
    }
}

fn copy_mode(cloning: bool) -> u64 {
    let mut objects = Vec::new();
    for o in 0..130usize {
        let mut symbols = Vec::new();
        for k in 0..200usize {
            symbols.push(if k % 3 == 0 {
                Place::InSection(k % 40)
            } else {
                Place::InObject(k % 130, k % 40)
            });
        }
        objects.push(CPlace { section: vec![0u8; 16], symbols });
    }
    let _table_rows: Vec<Row> = (0..2048)
        .map(|i| Row { id: i, name: format!("row{i}"), data: vec![b'0'; 16] })
        .collect();
    let _table_blob = vec![7u8; 4096];
    let _ = (&_table_rows, &_table_blob);
    let mut addresses: Vec<Vec<Option<usize>>> = Vec::new();
    for _ in 0..130 {
        let mut row = Vec::new();
        for s in 0..40usize {
            row.push(if s % 5 == 0 { None } else { Some(1000 + s * 8) });
        }
        addresses.push(row);
    }
    let res = CRes { objects };
    let site = (77usize, 11usize);
    let mut acc = 0u64;
    for _ in 0..2000 {
        let dead = if cloning {
            is_dead_cloning(&res, &addresses, site)
        } else {
            is_dead_borrowed(&res, &addresses, site)
        };
        if dead {
            acc += 1;
        }
    }
    acc
}

// ---- parse shapes ----

struct SymbolOwned {
    name: String,
    value: u64,
    size: u64,
    bind: u8,
    kind: u8,
    visibility: u8,
    section: u16,
}

struct SymbolRef<'a> {
    name: &'a [u8],
    value: u64,
    size: u64,
    bind: u8,
    kind: u8,
    visibility: u8,
    section: u16,
}

struct Reloc {
    offset: u64,
    kind: u32,
    symbol: u32,
    addend: u64,
}

fn text_name<'a>(table: &'a [u8], offset: usize) -> &'a [u8] {
    if offset == 0 || offset >= table.len() {
        return b"";
    }
    let end = table[offset..].iter().position(|&b| b == 0).map(|i| offset + i).unwrap_or(table.len());
    &table[offset..end]
}

fn parse_symbols_owned(dir: &str) -> u64 {
    let symtab = fs::read(format!("{dir}/symtab.bin")).expect("symtab.bin");
    let strtab = fs::read(format!("{dir}/strtab.bin")).expect("strtab.bin");
    let count = symtab.len() / 24;
    let mut symbols: Vec<SymbolOwned> = Vec::with_capacity(count);
    for index in 0..count {
        let at = index * 24;
        let name_off = u32_le(&symtab, at) as usize;
        let info = symtab[at + 4];
        let other = symtab[at + 5];
        let section = u16::from_le_bytes([symtab[at + 6], symtab[at + 7]]);
        let name = String::from_utf8_lossy(text_name(&strtab, name_off)).into_owned();
        symbols.push(SymbolOwned {
            name,
            value: u64_le(&symtab, at + 8),
            size: u64_le(&symtab, at + 16),
            bind: info / 16,
            kind: info % 16,
            visibility: other % 4,
            section,
        });
    }
    let mut acc = 0u64;
    for s in &symbols {
        acc = acc.wrapping_add(s.value).wrapping_add(s.size).wrapping_add(s.name.len() as u64);
    }
    acc
}

fn parse_symbols_borrowed(dir: &str) -> u64 {
    let symtab = fs::read(format!("{dir}/symtab.bin")).expect("symtab.bin");
    let strtab = fs::read(format!("{dir}/strtab.bin")).expect("strtab.bin");
    let count = symtab.len() / 24;
    let mut symbols: Vec<SymbolRef> = Vec::with_capacity(count);
    for index in 0..count {
        let at = index * 24;
        let name_off = u32_le(&symtab, at) as usize;
        let info = symtab[at + 4];
        let other = symtab[at + 5];
        let section = u16::from_le_bytes([symtab[at + 6], symtab[at + 7]]);
        symbols.push(SymbolRef {
            name: text_name(&strtab, name_off),
            value: u64_le(&symtab, at + 8),
            size: u64_le(&symtab, at + 16),
            bind: info / 16,
            kind: info % 16,
            visibility: other % 4,
            section,
        });
    }
    let mut acc = 0u64;
    for s in &symbols {
        acc = acc.wrapping_add(s.value).wrapping_add(s.size).wrapping_add(s.name.len() as u64);
    }
    acc
}

fn parse_relocs(dir: &str) -> (Vec<Vec<Reloc>>, u64) {
    let data = fs::read(format!("{dir}/relocs.bin")).expect("relocs.bin");
    let groups = u32_le(&data, 0) as usize;
    let mut at = 8usize;
    let mut all: Vec<Vec<Reloc>> = Vec::with_capacity(groups);
    for _ in 0..groups {
        let count = u32_le(&data, at + 4) as usize;
        at += 8;
        let mut entries: Vec<Reloc> = Vec::with_capacity(count);
        for _ in 0..count {
            entries.push(Reloc {
                offset: u64_le(&data, at),
                kind: u32_le(&data, at + 8),
                symbol: u32_le(&data, at + 12),
                addend: u64_le(&data, at + 16),
            });
            at += 24;
        }
        all.push(entries);
    }
    let mut acc = 0u64;
    for entries in &all {
        for e in entries {
            acc = acc.wrapping_add(e.offset).wrapping_add(e.symbol as u64).wrapping_add(e.addend);
        }
    }
    (all, acc)
}

// ---- emit shapes ----

struct Group<'a> {
    section: &'a [u8],
    entries: Vec<Reloc>,
}

fn load_groups(dir: &str) -> (Vec<u8>, Vec<Group<'static>>) {
    let sections = fs::read(format!("{dir}/emit_sections.bin")).expect("emit_sections.bin");
    let data = fs::read(format!("{dir}/emit_relocs.bin")).expect("emit_relocs.bin");
    let groups = u32_le(&data, 0) as usize;
    let mut at = 8usize;
    let mut offset = 0usize;
    let mut out: Vec<Group<'static>> = Vec::with_capacity(groups);
    // Leak the section buffer so the borrowed slices live for the run.
    let leaked: &'static [u8] = Box::leak(sections.into_boxed_slice());
    for _ in 0..groups {
        let length = u32_le(&data, at) as usize;
        let count = u32_le(&data, at + 4) as usize;
        at += 8;
        let mut entries: Vec<Reloc> = Vec::with_capacity(count);
        for _ in 0..count {
            entries.push(Reloc {
                offset: u64_le(&data, at),
                kind: u32_le(&data, at + 8),
                symbol: u32_le(&data, at + 12),
                addend: u64_le(&data, at + 16),
            });
            at += 24;
        }
        out.push(Group { section: &leaked[offset..offset + length], entries });
        offset += length;
    }
    (data, out)
}

fn emit_load(dir: &str) -> (u64, u64) {
    let (_data, groups) = load_groups(dir);
    let mut total = 0u64;
    let mut acc = 0u64;
    for g in &groups {
        total += g.section.len() as u64;
        acc += g.entries.len() as u64;
    }
    (total, acc)
}

fn emit_naive(dir: &str) -> (u64, u64) {
    let (_data, groups) = load_groups(dir);
    let mut total = 0u64;
    let mut acc = 0u64;
    for g in &groups {
        let ordered = {
            let mut v: Vec<&Reloc> = g.entries.iter().collect();
            v.sort_by_key(|e| e.offset);
            v
        };
        let fields: Vec<[u8; 8]> = ordered
            .iter()
            .map(|entry| {
                let at = entry.offset as usize;
                (entry.symbol as u64 * 8 + entry.addend + g.section[at] as u64).to_le_bytes()
            })
            .collect();
        let mut parts: Vec<&[u8]> = Vec::with_capacity(ordered.len() * 2 + 1);
        let mut cursor = 0usize;
        for (idx, entry) in ordered.iter().enumerate() {
            let at = entry.offset as usize;
            parts.push(&g.section[cursor..at]);
            parts.push(&fields[idx][..]);
            cursor = at + 8;
        }
        parts.push(&g.section[cursor..]);
        let mut out: Vec<u8> = Vec::with_capacity(g.section.len());
        for part in parts {
            out.extend_from_slice(part);
        }
        total += out.len() as u64;
        acc += out[0] as u64;
    }
    (total, acc)
}

fn emit_positioned(dir: &str) -> (u64, u64) {
    let (_data, groups) = load_groups(dir);
    let total_len: usize = groups.iter().map(|g| g.section.len()).sum();
    let mut out: Vec<u8> = vec![0u8; total_len];
    let mut total = 0u64;
    let mut acc = 0u64;
    let mut out_at = 0usize;
    for g in &groups {
        let start = out_at;
        out[out_at..out_at + g.section.len()].copy_from_slice(g.section);
        let mut ordered: Vec<&Reloc> = g.entries.iter().collect();
        ordered.sort_by_key(|e| e.offset);
        for entry in ordered {
            let at = out_at + entry.offset as usize;
            let value = entry.symbol as u64 * 8 + entry.addend + out[at] as u64;
            out[at..at + 8].copy_from_slice(&value.to_le_bytes());
        }
        out_at += g.section.len();
        total += (out_at - start) as u64;
        acc += out[start] as u64;
    }
    (total, acc)
}

fn report(mode: &str, elapsed_ns: u128, acc: u64) {
    println!(
        "rust\t{mode}\tns={elapsed_ns}\tallocs={}\tbytes={}\tpeak={}\tlive={}\tacc={acc}",
        ALLOC_COUNT.load(Ordering::Relaxed),
        ALLOC_BYTES.load(Ordering::Relaxed),
        PEAK_BYTES.load(Ordering::Relaxed),
        LIVE_BYTES.load(Ordering::Relaxed),
    );
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    if args.len() < 3 {
        eprintln!("usage: reference MODE DATADIR");
        std::process::exit(2);
    }
    let mode = args[1].as_str();
    let dir = args[2].as_str();
    let started = Instant::now();
    let acc = match mode {
        "copy_borrowed" => copy_mode(false),
        "copy_cloning" => copy_mode(true),
        "parse_symbols_owned" => parse_symbols_owned(dir),
        "parse_symbols_borrowed" => parse_symbols_borrowed(dir),
        "parse_relocs" => parse_relocs(dir).1,
        "emit_load" => {
            let (total, acc) = emit_load(dir);
            println!("rust\temit_load_detail\tsections_bytes={total}\tacc={acc}");
            acc
        }
        "emit_naive" => emit_naive(dir).1,
        "emit_positioned" => emit_positioned(dir).1,
        other => {
            eprintln!("unknown mode: {other}");
            std::process::exit(2);
        }
    };
    report(mode, started.elapsed().as_nanos(), acc);
}
