// LAB-14 standalone active-shape mirror, not the XSH runtime.
// The only unsafe operations are std::alloc::System forwarding required by
// GlobalAlloc. No raw reads, uninitialised rows or layout reinterpretation.
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::{Arc, atomic::{AtomicUsize, Ordering::Relaxed}};
use std::{env, fs, hint::black_box, mem::size_of};

struct Counting;
static LIVE: AtomicUsize = AtomicUsize::new(0);
static PEAK: AtomicUsize = AtomicUsize::new(0);
static ALLOCS: AtomicUsize = AtomicUsize::new(0);
static TRAFFIC: AtomicUsize = AtomicUsize::new(0);
fn add(n: usize) {
    let live = LIVE.fetch_add(n, Relaxed) + n;
    PEAK.fetch_max(live, Relaxed);
    ALLOCS.fetch_add(1, Relaxed);
    TRAFFIC.fetch_add(n, Relaxed);
}
unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        let p = unsafe { System.alloc(layout) };
        if !p.is_null() { add(layout.size()); }
        p
    }
    unsafe fn dealloc(&self, p: *mut u8, layout: Layout) {
        LIVE.fetch_sub(layout.size(), Relaxed);
        unsafe { System.dealloc(p, layout) };
    }
    // Default realloc/alloc_zeroed follow alloc+dealloc; exact capacity builds
    // do not use realloc. Counters record requested bytes, not RSS/usable size.
}
#[global_allocator]
static ALLOC: Counting = Counting;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct Row { fields: [i64;4], source: Option<[i64;4]> }

// Pinned production Name wraps Symbol(u32). LoweredValue is asserted 32 bytes
// by its source layout test. This is an ACTIVE-SUBSET layout mirror of
// Int/Null/RecordVec, padded only to the real slot width. It has no evaluator.
#[derive(Clone, Debug)]
#[allow(dead_code)]
enum Value {
    Null,
    Int(i64),
    RecordVec(Arc<Vec<(Name, Value)>>),
    Width([u64;3]),
}
type Name = u32;
const SOURCE: Name = 4;
fn record4(a: [i64;4]) -> Vec<(Name,Value)> {
    let mut out = Vec::with_capacity(4);
    for (i,x) in a.into_iter().enumerate() {
        out.push((i as Name,Value::Int(x)));
    }
    out
}
fn box_row(row: Row) -> Value {
    let mut fields = Vec::with_capacity(5);
    for (i,x) in row.fields.into_iter().enumerate() {
        fields.push((i as Name,Value::Int(x)));
    }
    let src = row.source.map_or(Value::Null, |a| Value::RecordVec(Arc::new(record4(a))));
    fields.push((SOURCE,src));
    Value::RecordVec(Arc::new(fields))
}
fn exact<const N: usize>(fields: &[(Name,Value)]) -> Option<[&Value;N]> {
    if fields.len() != N { return None; }
    let mut found = [None;N];
    for (name,value) in fields {
        let slot = found.get_mut(*name as usize)?;
        if slot.replace(value).is_some() { return None; }
    }
    // len N + unique in-range keys => every field present.
    Some(found.map(|v|v.expect("exact shape")))
}
fn ints(a: [&Value;4]) -> Option<[i64;4]> {
    let mut out = [0;4];
    for (dst,v) in out.iter_mut().zip(a) {
        let Value::Int(v) = v else { return None };
        *dst = *v;
    }
    Some(out)
}
fn unbox(v: &Value) -> Option<Row> {
    let Value::RecordVec(fields) = v else { return None };
    let [a,b,c,d,src] = exact::<5>(fields)?;
    let source = match src {
        Value::Null => None,
        Value::RecordVec(src) => Some(ints(exact::<4>(src)?)?),
        _ => return None,
    };
    Some(Row { fields: ints([a,b,c,d])?,source })
}

// Same collection topology for the two arms; same Vec capacities, no flattened
// or re-ordered lists. Both are immutable Arc<Vec<T>> + COW via make_mut.
type Collection<T> = Vec<Vec<Arc<Vec<T>>>>;
type Corpus = Vec<(String, Vec<Vec<Row>>)>;
fn materialize<T,F: Fn(Row)->T>(rows: &Corpus, f: F) -> Collection<T> {
    let mut objects = Vec::with_capacity(rows.len());
    for (_,lists) in rows {
        let mut grouped = Vec::with_capacity(lists.len());
        for rows in lists {
            let mut stored = Vec::with_capacity(rows.len());
            for row in rows { stored.push(f(*row)); }
            grouped.push(Arc::new(stored));
        }
        objects.push(grouped);
    }
    objects
}
fn check<T,F:Fn(&T)->Option<Row>>(stored:&Collection<T>, rows:&Corpus, f:F) {
    assert_eq!(stored.len(),rows.len());
    for (object,(_,orig)) in stored.iter().zip(rows) {
        assert_eq!(object.len(),orig.len());
        for (list,orig) in object.iter().zip(orig) {
            assert_eq!(list.len(),orig.len());
            for (item,expected) in list.iter().zip(orig) {
                assert_eq!(f(item),Some(*expected));
            }
        }
    }
}
#[derive(Debug,PartialEq,Eq)]
struct Stats { live:usize, peak:usize, allocations:usize, traffic:usize }
fn measure<T,F:Fn(Row)->T,G:Fn(&T)->Option<Row>>(rows:&Corpus,f:F,g:G) -> Stats {
    let before = LIVE.load(Relaxed);
    let n = ALLOCS.load(Relaxed);
    let traffic = TRAFFIC.load(Relaxed);
    PEAK.store(before,Relaxed);
    let values = materialize(rows,f);
    black_box(&values);
    let result = Stats {
        live: LIVE.load(Relaxed)-before,
        peak: PEAK.load(Relaxed)-before,
        allocations: ALLOCS.load(Relaxed)-n,
        traffic: TRAFFIC.load(Relaxed)-traffic,
    };
    check(&values,rows,g);
    assert_eq!(LIVE.load(Relaxed)-before,result.live,"decode temporary escaped");
    drop(values);
    assert_eq!(LIVE.load(Relaxed),before,"allocation balance");
    result
}

fn parse_atoms(text:&str) -> Option<Corpus> {
    let mut lines = text.lines().peekable();
    let mut result = Vec::new();
    while let Some(line) = lines.next() {
        let mut tokens=line.split('\t');
        if tokens.next()? != "O" {return None}
        let name=tokens.next()?;
        if name.is_empty() || result.iter().any(|(n,_)| n==name) {return None}
        let count:usize=tokens.next()?.parse().ok()?;
        if count>1_000_000 || tokens.next().is_some() {return None}
        let mut lists=Vec::with_capacity(count);
        for i in 0..count {
            let mut tokens=lines.next()?.split('\t');
            if tokens.next()? != "L" || tokens.next()?.parse::<usize>().ok()? != i {return None}
            let count:usize=tokens.next()?.parse().ok()?;
            if count>1_000_000 || tokens.next().is_some() {return None}
            let mut rows=Vec::with_capacity(count);
            for _ in 0..count {
                let mut tokens=lines.next()?.split('\t');
                if tokens.next()? != "R" {return None}
                let fields=take4(&mut tokens)?;
                let source=match tokens.next()? {
                    "N"=>None,
                    "P"=>Some(take4(&mut tokens)?),
                    _=>return None,
                };
                if tokens.next().is_some() {return None}
                rows.push(Row{fields,source});
            }
            lists.push(rows);
        }
        result.push((name.to_owned(),lists));
    }
    if result.is_empty(){None}else{Some(result)}
}
fn take4<'a>(tokens:&mut impl Iterator<Item=&'a str>)->Option<[i64;4]> {
    let mut out=[0;4];
    for dst in &mut out {*dst=tokens.next()?.parse().ok()?;}
    Some(out)
}
fn controls() {
    let zero=Row{fields:[0;4],source:None};
    let present=Row{fields:[0;4],source:Some([0;4])};
    assert_ne!(zero,present);
    for pos in 0..4 {
        for val in [i64::MIN,i64::MAX,-1,0,1,4294967296] {
            let mut a=[0;4]; a[pos]=val;
            for row in [Row{fields:a,source:None},Row{fields:a,source:Some(a)},
                        Row{fields:[0;4],source:Some(a)}] {
                assert_eq!(unbox(&box_row(row)),Some(row));
            }
        }
    }
    let Value::RecordVec(base)=box_row(present) else {unreachable!()};
    let mut bad=(*base).clone(); bad.pop();
    assert!(unbox(&Value::RecordVec(Arc::new(bad))).is_none());
    let mut bad=(*base).clone(); bad.push((5,Value::Int(0)));
    assert!(unbox(&Value::RecordVec(Arc::new(bad))).is_none());
    let mut bad=(*base).clone(); bad[1].0=0;
    assert!(unbox(&Value::RecordVec(Arc::new(bad))).is_none());
    let mut bad=(*base).clone(); bad[1].1=Value::Null;
    assert!(unbox(&Value::RecordVec(Arc::new(bad))).is_none());
    let mut bad=(*base).clone(); bad[SOURCE as usize].1=Value::Int(0);
    assert!(unbox(&Value::RecordVec(Arc::new(bad))).is_none());
    let mut bad=(*base).clone();
    let Value::RecordVec(src)=&mut bad[SOURCE as usize].1 else {unreachable!()};
    Arc::make_mut(src).pop();
    assert!(unbox(&Value::RecordVec(Arc::new(bad))).is_none());
    let mut reorder=(*base).clone(); reorder.reverse();
    assert_eq!(unbox(&Value::RecordVec(Arc::new(reorder))),Some(present));
    let orig=Arc::new(vec![present, zero]);
    let mut copy=orig.clone();
    Arc::make_mut(&mut copy)[0].fields[2]=i64::MAX;
    Arc::make_mut(&mut copy).sort_by_key(|r|r.fields[2]);
    Arc::make_mut(&mut copy).extend_from_slice(&orig);
    assert_eq!(*orig,vec![present,zero]);
    assert_eq!(*copy,vec![zero,Row{fields:[0,0,i64::MAX,0],source:Some([0;4])},present,zero]);
    let baseline:Arc<Vec<Value>>=Arc::new(orig.iter().copied().map(box_row).collect());
    let mut alias=baseline.clone();
    Arc::make_mut(&mut alias)[0]=box_row(copy[1]);
    Arc::make_mut(&mut alias).sort_by_key(|v|unbox(v).unwrap().fields[2]);
    Arc::make_mut(&mut alias).extend_from_slice(&baseline);
    assert_eq!(baseline.iter().map(|v|unbox(v).unwrap()).collect::<Vec<_>>(),*orig);
    assert_eq!(alias.iter().map(|v|unbox(v).unwrap()).collect::<Vec<_>>(),*copy);
    for malformed in ["","O\ta\t1\nL\t1\t0\n","O\ta\t1\nL\t0\t1\n",
        "O\ta\t1\nL\t0\t1\nR\t9223372036854775808\t0\t0\t0\tN\n",
        "O\ta\t1\nL\t0\t1\nR\t0\t0\t0\t0\tP\n",
        "O\ta\t1\nL\t0\t1\nR\t0\t0\t0\t0\tN\t0\n",
        "O\ta\t0\nO\ta\t0\n"] {assert!(parse_atoms(malformed).is_none());}
    assert!(parse_atoms("O\ta\t1\nL\t0\t0\n").is_some());
}
fn run(name:&str, rows:&Corpus, expected:(usize,usize,usize,usize)) {
    let lists=rows.iter().map(|(_,l)|l.len()).sum::<usize>();
    let n=rows.iter().flat_map(|(_,l)|l).map(|r|r.len()).sum::<usize>();
    let nonnull=rows.iter().flat_map(|(_,l)|l).flatten().filter(|r|r.source.is_some()).count();
    assert_eq!((rows.len(),lists,n,nonnull),expected);
    println!("{name}: objects={} lists={lists} rows={n} nonnull={nonnull}",rows.len());
    // AB then BA, with exact same inputs, no concurrent objects and no timings.
    let a1=measure(rows,box_row,unbox);
    let b1=measure(rows,|r|r,|r|Some(*r));
    let b2=measure(rows,|r|r,|r|Some(*r));
    let a2=measure(rows,box_row,unbox);
    assert_eq!(a1,a2);assert_eq!(b1,b2);
    println!("{name}: A1 {a1:?}\n{name}: B1 {b1:?}\n{name}: B2 {b2:?}\n{name}: A2 {a2:?}");
}
fn main() {
    assert_eq!(size_of::<Value>(),32);
    assert_eq!(size_of::<Name>(),4);
    assert_eq!(size_of::<(Name,Value)>(),40);
    assert_eq!(size_of::<Row>(),72);
    println!("slot={} name={} field_pair={} row={} arc={} vec={}",size_of::<Value>(),size_of::<Name>(),size_of::<(Name,Value)>(),size_of::<Row>(),size_of::<Arc<Vec<Row>>>(),size_of::<Vec<Row>>());
    controls();
    println!("width/null/exact-shape/order/COW and malformed text controls: PASS");
    let args:Vec<_>=env::args().collect();
    assert_eq!(args.len(),3);
    let atoms=parse_atoms(&fs::read_to_string(&args[1]).expect("atom input")).expect("exact atoms");
    let source=parse_atoms(&fs::read_to_string(&args[2]).expect("source input")).expect("exact source");
    assert_eq!(source[0].1[1],vec![
        Row{fields:[4,0,1,-4],source:Some([4,19,1,-4])},
        Row{fields:[12,23,1,0],source:Some([12,4,1,-4])}]);
    run("actual-archive",&atoms,(64,13731,45828,0));
    run("actual-tls-relax",&source,(1,2,2,2));
}
