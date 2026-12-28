from pathlib import Path
import json
p=Path(__file__).parent
f=p.parent/'frozen/evaluation/native/quality'
x=(f/'kernels.xsh').read_text()
x=x[:x.index('proc main()')]
x += '''## Runtime-selected amplified driver; unchanged owner kernel definitions above.
proc main() {
  let kernel = args[0]
  let blocks = args[1] as Int
  let seed = args[2] as Int
  var lists: List[List[Int]] = []
  var rights: List[List[Int]] = []
  for j in range(4) {
    let shift = (seed + j) % 8
    lists += [[16 * i + shift for i in range(256)]]
    rights += [[16 * i + shift + 8 for i in range(256)]]
  }
  var total = 0
  for b in range(blocks) {
    let j = (seed + b) % 4
    if kernel == "search" {
      total += search(lists[j], 4096)
    } else if kernel == "listsum" {
      total += listsum(lists[j], 64)
    } else if kernel == "merge" {
      total += merge(lists[j], rights[j], 64)
    } else {
      fail f"unknown kernel: {kernel}"
    }
  }
  print f"{total}"
}
main()
'''
(p/'varying.xsh').write_text(x)
r=(f/'parity.rs').read_text()
r=r[:r.index('fn main()')].replace('#[inline(never)]\n','')
r += '''// Runtime-selected amplified driver, same input arrays/call counts as varying.xsh.
// Build -O -C overflow-checks=yes, same target and target-cpu as native arm.
fn main() {
    let args: Vec<String> = env::args().collect();
    let kernel = args[1].as_str();
    let blocks: i64 = args[2].parse().unwrap();
    let seed: i64 = args[3].parse().unwrap();
    let lists: Vec<Vec<i64>> = (0..4).map(|j| {
        let shift = (seed + j) % 8;
        (0..256).map(|i| 16*i + shift).collect()
    }).collect();
    let rights: Vec<Vec<i64>> = (0..4).map(|j| {
        let shift = (seed + j) % 8;
        (0..256).map(|i| 16*i + shift + 8).collect()
    }).collect();
    let mut total: i64 = 0;
    for b in 0..blocks {
        let j = ((seed + b) % 4) as usize;
        total += match kernel {
            "search" => search(&lists[j], 4096),
            "listsum" => listsum(&lists[j], 64),
            "merge" => merge(&lists[j], &rights[j], 64),
            _ => panic!("unknown kernel"),
        };
    }
    println!("{}", total);
}
'''
(p/'varying.rs').write_text(r)
# Independently derive the mathematical output (no product code or compiler execution).
import bisect
rows=[]
for seed in (1,6):
    shifts=[(seed+j)%8 for j in range(4)]
    values=[[16*i+s for i in range(256)] for s in shifts]
    rights=[[a+8 for a in v] for v in values]
    per={
      'search':[sum(max(0,bisect.bisect_right(v,(n*37)%4096)-1) for n in range(4096)) for v in values],
      'listsum':[64*sum(a*3-i for i,a in enumerate(v)) for v in values],
      'merge':[64*sum(set(a+b)) for a,b in zip(values,rights)],
    }
    for blocks in (4,256,2048):
      for kernel, results in per.items():
        total=sum(results[(seed+b)%4] for b in range(blocks))
        rows.append(dict(kernel=kernel,blocks=blocks,seed=seed,expected_stdout=str(total)+'\n',logical_visits=blocks*{'search':4096,'listsum':64*256,'merge':64*512}[kernel]))
(p/'VARYING-ORACLE.json').write_text(json.dumps(rows,indent=2)+'\n')
